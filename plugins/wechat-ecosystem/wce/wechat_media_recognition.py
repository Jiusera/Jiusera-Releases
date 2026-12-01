"""Fixed image analysis and direct-account speech operations. No remote image URL inputs."""
import base64
import binascii
from hashlib import sha256
import math
import re
import secrets
from urllib.parse import urlencode

from .contracts import WCEError
from .draft_group_wire import digest
from .http_transport import HTTPRequest, HTTPResponse
from .import_images import decode_import_png, jpeg
from .publication_contract import strict_json
from .publication_lock import draft_writer
from .tools import schema
from .upload_wire import contains_secret, secret_value
from .wechat_content import ASSET, INLINE_IMAGE_MAX, _asset, _at_send, _finish, _operation, _reserve, public

VISION = {
    'crop': '/cv/img/aicrop', 'codes': '/cv/img/qrcode', 'text': '/cv/ocr/comm',
    'menu': '/cv/ocr/menu', 'id_card': '/cv/ocr/idcard', 'bank_card': '/cv/ocr/bankcard',
    'business_license': '/cv/ocr/bizlicense', 'driver_license': '/cv/ocr/drivinglicense',
    'vehicle_license': '/cv/ocr/driving',
}
WRITES = {'analyze_image', 'start_speech_recognition','translate_text'}
READS = {'speech_recognition_result'}
JOURNAL_READS = READS
LANG = {'type':'string','enum':['zh_CN','en_US']}
INLINE = {'type':'string','minLength':4,'maxLength':4*((INLINE_IMAGE_MAX+2)//3)}

def actions(action,key,handle,ack):
    confirmed = {'request_key':key,'confirm':ack}
    source = {'oneOf':[schema({'asset_ref':ASSET}),schema({
        'base64':INLINE,'mime_type':{'type':'string','enum':['image/png','image/jpeg']}})]}
    return {
        'analyze_image': action('analyze_image',{**confirmed,'kind':{'type':'string','enum':list(VISION)},
            'source':source}, {'retry_from':handle}),
        'start_speech_recognition':action('start_speech_recognition',{**confirmed,'mp3_base64':INLINE,'language':LANG}, {'retry_from':handle}),
        'speech_recognition_result':action('speech_recognition_result',{'operation_handle':handle}),
        'translate_text':action('translate_text',{**confirmed,'text':{'type':'string','minLength':1,'maxLength':600},
            'from_language':LANG,'to_language':LANG}, {'retry_from':handle}),
    }

def unverified():
    raise WCEError('WECHAT_RECOGNITION_RESULT_UNVERIFIED')

def scalar(value, maxlen=300):
    if type(value) is not str or not value.strip() or len(value)>maxlen:
        unverified()
    return value

def decode_reply(raw, secret):
    if type(raw) is not HTTPResponse or raw.status!=200 or contains_secret(raw.body,secret):
        unverified()
    val=strict_json(raw.body,128*1024)
    if type(val) is not dict or contains_secret(val,secret,max_nodes=16384):
        unverified()
    code=val.get('errcode',0)
    if type(code) is str and re.fullmatch('-?[0-9]{1,9}',code):
        code=int(code)
    if type(code) is not int:unverified()
    return val,code

def envelope(path, secret, query, body, mime):
    return HTTPRequest('POST',path+'?'+urlencode({'access_token':secret_value(secret),**query}),
                       {'Content-Type':mime},body)

def file_part(path,secret,query,name,filename,mime,data):
    if contains_secret(data,secret):raise WCEError('REQUEST_SECRET_REFLECTION')
    boundary='jiusera-'+secrets.token_hex(16)
    lead=(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
          f'Content-Type: {mime}\r\n\r\n').encode()
    return envelope(path,secret,query,lead+data+f'\r\n--{boundary}--\r\n'.encode(),
                    'multipart/form-data; boundary='+boundary)

def check_mp3(data):
    if not 0<len(data)<=1000000:
        raise WCEError('WECHAT_SPEECH_MP3_INVALID')
    end=len(data)-128 if data[-128:-125]==b'TAG' else len(data)
    pos=0
    if data.startswith(b'ID3'):
        if len(data)<10 or data[3] not in (2,3,4) or any(x>=128 for x in data[6:10]):
            raise WCEError('WECHAT_SPEECH_MP3_INVALID')
        size=0
        for x in data[6:10]: size=(size<<7)|x
        pos=10+size+(10 if data[3]==4 and data[5]&16 else 0)
    rates=(0,8,16,24,32,40,48,56,64,80,96,112,128,144,160,0)
    frames=0
    while pos+4<=end:
        a,b,c,d=data[pos:pos+4]
        bitrate=rates[c>>4]
        if (a!=255 or b&254!=242 or (c>>2)&3!=2 or d>>6!=3 or bitrate==0):
            raise WCEError('WECHAT_SPEECH_REQUIRES_MONO_16000_MP3')
        pos+=72000*bitrate//16000+((c>>1)&1)
        frames+=1
    if frames<2 or pos!=end:raise WCEError('WECHAT_SPEECH_MP3_INVALID')

def vision_result(kind,v,dimensions):
    if kind in ('crop','codes','text'):
        size=v.get('img_size')
        if (type(size) is not dict or type(size.get('w')) is not int or type(size.get('h')) is not int
                or (size['w'],size['h'])!=dimensions):
            unverified()
        key={'crop':'results','codes':'code_results','text':'items'}[kind]
        rows=v.get(key)
        if type(rows) is not list or len(rows)>500:unverified()
        items=[]
        for row in rows:
            if type(row) is not dict:unverified()
            if kind=='crop':
                vals=[row.get(k) for k in ('crop_left','crop_top','crop_right','crop_bottom')]
                if not all(type(x) is int for x in vals):unverified()
                if not (0<=vals[0]<=vals[2]<=size['w'] and 0<=vals[1]<=vals[3]<=size['h']):unverified()
                items.append(dict(zip(('left','top','right','bottom'),vals)))
            elif kind=='codes':
                # Decoded URLs or payloads may contain temporary login data.
                scalar(row.get('data'),4096)
                items.append({'kind':scalar(row.get('type_name'),50)})
            else:
                text=scalar(row.get('text'),2048)
                items.append({'text':text})
        return {'items':items,'width':size['w'],'height':size['h']}
    if kind=='menu':
        content=v.get('content')
        if type(content) is str:content=strict_json(content.encode(),65536)
        rows=content.get('menu_items') if type(content) is dict else None
        if type(rows) is not list or len(rows)>300:unverified()
        items=[]
        for row in rows:
            if type(row) is not dict or type(row.get('price')) not in (float,int) or not math.isfinite(row['price']) or row['price']<0:
                unverified()
            items.append({'name':scalar(row.get('name')),'price':row['price']})
        return {'items':items}
    if kind=='bank_card':
        num=scalar(v.get('number',v.get('id')),32)
        if len(num)<8:unverified()
        return {'last_four':num[-4:]}
    if kind=='id_card':
        side=v.get('type')
        if side not in ('Front','Back'):unverified()
        if side=='Front':
            num=scalar(v.get('id'),40)
            if len(num)<8:unverified()
            return {'side':side,'last_four':num[-4:]}
        return {'side':side,'valid_date':scalar(v.get('valid_date'),80)}
    keys={'business_license':('enterprise_name',),'driver_license':('car_class','valid_to'),
          'vehicle_license':('vehicle_type','use_character')}[kind]
    return {k:scalar(v.get(k)) for k in keys}

def execute(db,client,args,action):
    if action=='speech_recognition_result':
        row=_operation(db,client.policy,handle=args['operation_handle'])
        if row['kind']!='start_speech_recognition' or row['state'] not in ('ACCEPTED','UNKNOWN'):
            raise WCEError('WECHAT_SPEECH_SOURCE_UNAVAILABLE')
        query={'voice_id':row['intent']['voice_id'],'lang':row['intent']['language']}
        raw=client.send(envelope('/cgi-bin/media/voice/queryrecoresultfortext', client.secret,query,b'','application/json'))
        v,code=decode_reply(raw,client.secret);client.guard()
        if code:return {'state':'REJECTED','error_code':code}
        if type(v.get('result')) is not str or len(v['result'])>16000:unverified()
        return {'state':'OBSERVED','result':v['result']} if v['result'] else {'state':'RESULT_NOT_AVAILABLE'}
    kind=args.get('kind')
    if action=='analyze_image':
        mime,data=_asset(client.service,args['source'])
        if not 0<len(data)<2000000:raise WCEError('WECHAT_RECOGNITION_IMAGE_LIMIT')
        if mime=='image/png':
            img=decode_import_png(data);dimensions=(img.width,img.height);extension='png'
        elif mime=='image/jpeg':
            dimensions,_=jpeg(data,production=True);extension='jpg'
        else:raise WCEError('WECHAT_RECOGNITION_IMAGE_TYPE')
        intent={'kind':kind,'image_sha256':sha256(data).hexdigest(),'mime':mime}
        request=file_part(VISION[kind],client.secret,{},'img','selected.'+extension,mime,data)
    elif action=='translate_text':
        text=args['text']
        if args['from_language']==args['to_language'] or len(text.encode())>600:
            raise WCEError('WECHAT_TRANSLATION_INVALID')
        intent={'text_sha256':sha256(text.encode()).hexdigest(),'lfrom':args['from_language'],'lto':args['to_language']}
        # Current server-side documentation lists named field content in the request payload.
        from .draft_group_wire import canonical
        request=envelope('/cgi-bin/media/voice/translatecontent',client.secret,{'lfrom':intent['lfrom'],'lto':intent['lto']},
                         canonical({'content':text}).encode(),'application/json; charset=utf-8')
    elif action=='start_speech_recognition':
        try:data=base64.b64decode(args['mp3_base64'],validate=True)
        except (ValueError,binascii.Error):raise WCEError('WECHAT_SPEECH_MP3_INVALID') from None
        check_mp3(data)
        intent={'sound_sha256':sha256(data).hexdigest(),'language':args['language']}
        intent['voice_id']=digest([client.binding_sha,intent])[:32]
        request=file_part('/cgi-bin/media/voice/addvoicetorecofortext',client.secret,
            {'voice_id':intent['voice_id'],'format':'mp3','lang':args['language']},'media','selected.mp3','audio/mpeg',data)
    else:raise WCEError('INVALID_TOOL_ARGUMENTS')
    with draft_writer(client.policy.root,client.policy.data['appid']):
        if args.get('retry_from'):
            prior=_operation(db,client.policy,handle=args['retry_from'])
            if (prior['kind']!=action or prior['state']!='REJECTED' or
                    {k:v for k,v in prior['intent'].items() if k!='retry_from'}!=intent):
                raise WCEError('WECHAT_RECOGNITION_RETRY_SOURCE_INVALID')
            intent['retry_from']=prior['operation_handle']
        row=_reserve(db,client.policy,args['request_key'],action,intent)
        if row['state']!='PREPARED':return public(row)
        raw=client.send(request,before_http=lambda:_at_send(db,row))
        try:
            v,code=decode_reply(raw,client.secret)
            if code:return _finish(db,client,row,'REJECTED',error_code=code)
            if action=='start_speech_recognition':
                return _finish(db,client,row,'ACCEPTED') if 'errcode' in v else public(row)
            if action=='analyze_image':
                projected=vision_result(kind,v,dimensions)
            else:
                if v.get('from_content')!=args['text']:unverified()
                projected={'translated_text':scalar(v.get('to_content'),5000)}
            if contains_secret(projected,client.secret,max_nodes=16384):unverified()
        except WCEError:return public(row)
        # Source bytes and unstructured OCR/translation text do not enter the account journal.
        transient=(action=='translate_text' or kind in ('text','menu'))
        summary={'content_retained':False} if transient else projected
        result=_finish(db,client,row,'COMPLETED',result=summary)
        if transient:result['observed_content']=projected
        return result
