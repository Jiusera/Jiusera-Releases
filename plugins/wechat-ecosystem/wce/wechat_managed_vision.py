"""Run the selected WeChat image analysis once for the current managed account."""
import base64
import re
from hashlib import sha256
from urllib.parse import urlencode

from .contracts import WCEError
from .import_images import decode_import_png, jpeg
from .tools import schema
from .service import canonical
from .wechat_managed_temporary_media import HASH, INLINE_LIMIT, _source
from .wechat_media_recognition import VISION, scalar, vision_result

ANALYZE = 'analyze_image'
STATUS = 'image_analysis_status'
PERMISSIONS = dict.fromkeys((ANALYZE, STATUS), (117,))
CAPABILITIES = {ANALYZE:'image_analysis'}


def specs(action, ref, key, confirm):
    mime = {'type':'string', 'enum':['image/png','image/jpeg']}
    source = {'oneOf':[
        schema({'mime_type':mime, 'base64':{'type':'string','minLength':4,'maxLength':4*((INLINE_LIMIT+2)//3)}}),
        schema({'mime_type':mime,'project_id':{'type':'string','pattern':'^[a-f0-9]{32}$'},
                'path':{'type':'string','minLength':1,'maxLength':4096}}, {'sha256':HASH}),
    ]}
    return [action(ANALYZE, {'request_key':key,'confirm':confirm,'kind':{'type':'string','enum':list(VISION)},
                              'source':source}), action(STATUS,{'request_key':key})]


def _image(binding, source):
    data = _source(binding, source, 'image')
    if len(data) >= 2_000_000:
        raise WCEError('WECHAT_RECOGNITION_IMAGE_LIMIT')
    if source['mime_type'] == 'image/png':
        picture = decode_import_png(data)
        dimensions = (picture.width, picture.height)
    else:
        dimensions, _ = jpeg(data, production=True)
    return data, dimensions


def _observed(kind, data, dimensions):
    if not isinstance(data, dict):
        raise ValueError
    if kind in ('crop','codes','text'):
        w, h = data['width'], data['height']
        if (type(w) is not int or type(h) is not int or not 0 < w <= 32768 or not 0 < h <= 32768
                or (dimensions is not None and dimensions != (w,h))):
            raise ValueError
        rows = data['items']
        if not isinstance(rows, list) or len(rows)>500 or not all(isinstance(row,dict) for row in rows):
            raise ValueError
        if kind == 'codes':
            return {'width':w,'height':h,'items':[{'kind':scalar(row['kind'],50)} for row in rows]}
        wire = {'img_size':{'w':w,'h':h}}
        if kind == 'crop':
            wire['results'] = [{'crop_'+field:row[field] for field in ('left','top','right','bottom')} for row in rows]
        else:
            wire['items'] = rows
        return vision_result(kind, wire, (w,h))
    if kind == 'menu':
        return vision_result(kind, {'content':{'menu_items':data['items']}}, None)
    if kind in ('id_card','bank_card'):
        if kind == 'id_card' and data.get('side') == 'Back':
            return {'side':'Back', 'valid_date':scalar(data['valid_date'],80)}
        tail = data['last_four']
        if type(tail) is not str or not re.fullmatch(r'[0-9]{3}[0-9Xx]',tail):
            raise ValueError
        if kind == 'id_card' and data.get('side') != 'Front':
            raise ValueError
        return {'side':'Front','last_four':tail} if kind == 'id_card' else {'last_four':tail}
    return vision_result(kind, data, None)


def _project_response(args, value, digest, dimensions, fallback):
    key = args['request_key']
    try:
        kind, checksum, state = value['kind'], value['source_sha256'], value['state']
        if (value.get('request_key') != key or kind not in VISION or not re.fullmatch(HASH['pattern'],checksum)
                or (digest is not None and (checksum != digest or kind != args['kind']))):
            raise ValueError
        out = {'request_key':key,'kind':kind,'source_sha256':checksum,'state':state}
        if state == 'UNKNOWN':
            return out
        if state == 'WECHAT_REJECTED':
            error = value['errcode']
            if type(error) is not int or not 0 < error < 1000000:
                raise ValueError
            return {**out,'errcode':error}
        if state != 'COMPLETED':
            raise ValueError
        if kind in ('crop','codes'):
            return {**out,'result':_observed(kind,value['result'],dimensions)}
        if value['result'].get('content_retained') is not False:
            raise ValueError
        out['result'] = {'content_retained':False}
        if args['action'] == ANALYZE and 'observed_content' in value:
            out['observed_content'] = _observed(kind,value['observed_content'],dimensions)
        return out
    except (KeyError,ValueError,TypeError,AttributeError,WCEError):
        return {'state':fallback,'request_key':key}


def execute(binding, linked, args, request, opener):
    from .wechat_operator_tools import _capabilities
    analyze = args['action'] == ANALYZE
    key = args['request_key']
    path = '/operations/image-analysis'
    digest = dimensions = None
    if analyze:
        capabilities = _capabilities(binding, linked, request, opener)
        if not (capabilities or {}).get(CAPABILITIES[ANALYZE], {}).get('enabled'):
            return {'request_key':key, 'state':'OPERATOR_UNAVAILABLE'}
        data, dimensions = _image(binding, args['source'])
        digest = sha256(data).hexdigest()
        payload = {'request_key':key, 'confirm':True, 'kind':args['kind'],
                   'source':{'base64':base64.b64encode(data).decode('ascii'), 'mime_type':args['source']['mime_type']}}
        http, value = request(binding, linked, path, method='POST', headers={'Content-Type':'application/json'},
                              data=canonical(payload).encode(), opener=opener)
    else:
        http, value = request(binding, linked, path+'?'+urlencode({'request_key':key}), opener=opener)
    fallback = 'RESULT_UNKNOWN' if analyze else 'WECHAT_READ_UNAVAILABLE'
    if http != 200:
        state = {400:'INVALID_TOOL_ARGUMENTS',401:'WORKSPACE_AUTH_REQUIRED',403:'WORKSPACE_ACCESS_DENIED',
                 404:'REQUEST_RECORD_NOT_VISIBLE',409:'OPERATION_CONFLICT',413:'WECHAT_MEDIA_TOO_LARGE',
                 415:'WECHAT_MEDIA_TYPE_UNVERIFIED',429:'RATE_LIMITED'}.get(http,fallback)
        return {'request_key':key, 'state':state}
    return _project_response(args, value, digest, dimensions, fallback)
