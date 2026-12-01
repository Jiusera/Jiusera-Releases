"""Generate Seedream results into the existing work canvas and image archive."""
from base64 import b64decode,b64encode
from contextlib import closing
from hashlib import sha256
from http.client import HTTPException
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import ProxyHandler,Request,build_opener

from . import ark_creative
from .contracts import WCEError
from .own_connection_policy import locked,read_optional
from .service import digest
from .video_director import canvas_state,lookup,require
from .video_director_media import IMAGE_CHUNK,import_image_chunk,source_image
from .video_relay import PublicHTTPSHandler,https_url
from .video_seedance import ArkSubmitRejected,NoRedirect,ark_error_code

TOOL='image.ark.canvas'
MAX_IMAGE=12*1024*1024
STREAM_MODELS={
    ark_creative.CN: frozenset({'doubao-seedream-4-0-260415'}),
    ark_creative.SG: frozenset({'seedream-5-0-260128','seedream-4-5-251128','seedream-4-0-250828'}),
}
TOS_HOST={
    ark_creative.CN: re.compile(r'[a-z0-9][a-z0-9-]{0,62}\.tos-cn-beijing\.volces\.com\Z'),
    ark_creative.SG: re.compile(r'[a-z0-9][a-z0-9-]{0,62}\.tos-ap-southeast-1\.volces\.com\Z'),
}


def download_opener():
    return build_opener(ProxyHandler({}),NoRedirect(),PublicHTTPSHandler())


def download_image(region,url):
    parts=https_url(url,'ARK_IMAGE_URL_INVALID')
    require(TOS_HOST[region].fullmatch(parts.netloc) is not None and parts.path not in ('','/'),
            'ARK_IMAGE_URL_INVALID')
    try:
        with download_opener().open(Request(url,headers={'Accept':'image/png, image/jpeg'}),timeout=20) as response:
            data=response.read(MAX_IMAGE+1)
            length=response.headers.get('Content-Length')
            require(0<len(data)<=MAX_IMAGE and (length is None or length==str(len(data))),
                    'ARK_IMAGE_DOWNLOAD_INCOMPLETE')
            return data
    except HTTPError as error:
        code=error.code
        error.close()
        if code in (401,403,404,410):
            raise WCEError('ARK_IMAGE_URL_UNAVAILABLE') from None
        raise WCEError('ARK_IMAGE_DOWNLOAD_INCOMPLETE') from None
    except (OSError,HTTPException,ValueError):
        raise WCEError('ARK_IMAGE_DOWNLOAD_INCOMPLETE') from None


def work_context(router,args):
    project=args['project_id']
    director=router.director
    root,pin=director.project(project)
    location=director.storage(root,pin)
    require(location.is_dir(),'DIRECTOR_WORK_NOT_FOUND')
    work=lookup(director.load(project,location)['works'],args['work_id'],'DIRECTOR_WORK_NOT_FOUND')
    return root,location,canvas_state(work)


def inputs(root,location,canvas,references):
    images=[]
    sources=[]
    with TemporaryDirectory(prefix='.ark-reference-',dir=location) as scratch:
        for identifier in references:
            node=lookup(canvas['nodes'],identifier,'DIRECTOR_CANVAS_NODE_NOT_FOUND')
            require(node['kind']=='image','ARK_IMAGE_REFERENCE_NOT_IMAGE')
            mime,data=source_image(root,node['file'],Path(scratch))
            require(mime in ('image/png','image/jpeg') and len(data)<=MAX_IMAGE,'ARK_IMAGE_REFERENCE_INVALID')
            images.append(f'data:{mime};base64,'+b64encode(data).decode())
            sources.append({'node_id':identifier,'sha256':node['file']['sha256']})
    return images,sources


def archive(router,args,root,raw,index):
    require(0<len(raw)<=MAX_IMAGE,'ARK_IMAGE_RESULT_INVALID')
    checksum=sha256(raw).hexdigest()
    for offset in range(0,len(raw),IMAGE_CHUNK):
        part=raw[offset:offset+IMAGE_CHUNK]
        result=import_image_chunk(router.director,{
            'project_id':args['project_id'],'work_id':args['work_id'],'offset':offset,'total':len(raw),
            'sha256':checksum,'data':b64encode(part).decode()})
    file=result['file']
    try:
        measured=subprocess.run(['/usr/bin/sips','-g','pixelWidth','-g','pixelHeight',str(root/file['path'])],
            capture_output=True,text=True,timeout=12,check=True).stdout
    except (OSError,subprocess.SubprocessError):
        raise WCEError('ARK_IMAGE_RESULT_INVALID') from None
    facts={name:int(value) for name,value in re.findall(r'^\s*(pixelWidth|pixelHeight):\s*(\d+)$',measured,re.MULTILINE)}
    require(all(0<facts.get(n,0)<=6000 for n in ('pixelWidth','pixelHeight')),'ARK_IMAGE_RESULT_INVALID')
    return {'index':index,'state':'ARCHIVED','file':file,'width':facts['pixelWidth'],'height':facts['pixelHeight']}


def place(router,args,row,version):
    root,pin=router.director.project(args['project_id'])
    location=router.director.storage(root,pin)
    stored=router.director.load(args['project_id'],location)['operations'].get(row['placement_operation'])
    if stored:
        saved=stored['receipt']
        require(saved.get('work_id')==args['work_id'] and saved.get('node_ids'),'DIRECTOR_OPERATION_CONFLICT')
        return saved
    images=[item for item in row['images'] if item['state']=='ARCHIVED']
    origin= {'provider':'ark','region':row['region'],'model':row['model'],'sources':row['sources'],
              'attempt_id':args['attempt_id']}
    position=row['position']
    items=[]
    for offset,item in enumerate(images):
        items.append({
            'node':{'kind':'image','title':f'Seedream {item["index"]+1}','file':item['file'],
                    'generation':origin|{'index':item['index'],'width':item['width'],'height':item['height']}},
            'position':{'x':min(1000000,position['x']+offset%2*246),'y':min(1000000,position['y']+offset//2*198)},
        })
    request={'action':'canvas_add_images','project_id':args['project_id'],'work_id':args['work_id'],
             'operation_id':row['placement_operation'],'expected_canvas_version':version,'items':items}
    return router.director.edit(request,None,router.verify_canvas_node,router.jobs)


def run(router,args):
    creative=router.inner.ark_creative
    action=args['action']
    if action=='catalog':
        return {'models':{region:[{'id':model,'reference_limit':limits[0],'group':limits[1],
                                     'stream':model in STREAM_MODELS[region]}
                                    for model,limits in models.items()]
                          for region,models in ark_creative.IMAGE_MODELS.items()},'account_access':'UNVERIFIED'}
    root,location,canvas=work_context(router,args)
    attempt=args['attempt_id']
    project,work=args['project_id'],args['work_id']
    path=creative.record('image:'+work,project,attempt)
    if action=='status':
        return creative.view(read_optional(path,ark_creative.MAX_RECORD) or {'state':'NOT_FOUND'})
    creative.directory()
    with locked(path.with_suffix('.lock')):
        row=read_optional(path,ark_creative.MAX_RECORD)
        if action=='place':
            if row and row['state']=='READY_TO_PLACE':
                saved=place(router,args,row,args['expected_canvas_version'])
                row|={'state':'PLACED','canvas_node_ids':saved['node_ids'],'canvas_version':saved['canvas_version']}
                row.pop('placement_error',None)
                creative.save(path,row)
            return creative.view(row or {'state':'NOT_FOUND'})
        fingerprint=digest(args)
        if row:
            require(row['identity']==fingerprint,'ARK_CREATIVE_ATTEMPT_CONFLICT')
            return creative.view(row)
        region,model=args['region'],args['model']
        profile=ark_creative.IMAGE_MODELS.get(region,{}).get(model)
        require(profile is not None,'ARK_MODEL_UNSUPPORTED_IN_REGION')
        selected=args.get('reference_node_ids',[])
        count=args['max_images']
        require(len(selected)<=profile[0] and len(selected)+count<=15,'ARK_IMAGE_LIMIT')
        require(count==1 or profile[1],'ARK_IMAGE_GROUP_UNSUPPORTED')
        streaming=args.get('stream',False)
        require(not streaming or model in STREAM_MODELS[region],'ARK_IMAGE_STREAM_UNSUPPORTED')
        response_format=args.get('response_format','b64_json')
        require(canvas['version']==args['expected_canvas_version'],'DIRECTOR_CANVAS_CHANGED')
        images,sources=inputs(root,location,canvas,selected)
        api,key=creative.connection(region)
        payload={'model':model,'prompt':args['prompt'],'size':'2048x2048','response_format':response_format,
                 'watermark':args.get('watermark',True),'stream':streaming}
        if profile[1]:
            payload['sequential_image_generation']='auto' if count>1 else 'disabled'
            if count>1:payload['sequential_image_generation_options']={'max_images':count}
        if images:
            payload['image']=images[0] if len(images)==1 else images
        encoded=json.dumps(payload,ensure_ascii=False).encode()
        require(len(encoded)<=32*1024*1024,'ARK_IMAGE_LIMIT')
        row={'state':'SUBMIT_UNKNOWN','identity':fingerprint,'project_id':project,'work_id':work,'attempt_id':attempt,
             'region':region,'model':model,'sources':sources,'images':[],'position':args['position'],
             'placement_operation':digest(['ark-image-canvas',project,work,attempt])[:32]}
        if streaming:
            row['stream_state']='WAITING'
        creative.save(path,row)
        url=ark_creative.ORIGINS[region]+'/images/generations'
        secret=key.reveal_for_adapter()

        def accept(index,item):
            asset={'index':index,'state':'IMAGE_UNAVAILABLE'}
            try:
                if isinstance(item,dict) and (code:=ark_error_code(item,secret)):
                    asset['ark_error_code']=code
                elif isinstance(item,dict) and isinstance(item.get(response_format),str):
                    value=item[response_format]
                    raw=(download_image(region,value) if response_format=='url'
                         else b64decode(value,validate=True))
                    asset=archive(router,args,root,raw,index)
            except WCEError as error:
                asset['error']=error.code
            except (ValueError,OSError):
                asset['error']='ARK_IMAGE_RESULT_INVALID'
            row['images'].append(asset)
            row['images'].sort(key=lambda image:image['index'])
            if asset['state']=='ARCHIVED':
                row['state']='READY_TO_PLACE'
            creative.save(path,row)
            if streaming and (callback:=ark_creative.PROGRESS.get()):
                note=('已保存' if asset['state']=='ARCHIVED' else '未能保存')
                callback(len(row['images']),f'第 {index+1} 张图片{note}')

        if streaming:
            try:
                with closing(ark_creative.events(api,key,url,encoded,maximum=MAX_IMAGE*2,timeout=100)) as feed:
                    for event in feed:
                        if not isinstance(event,dict):
                            break
                        kind=event.get('type')
                        if kind=='error':
                            row['stream_state']='PROVIDER_ERROR'
                            if code:=ark_error_code(event,secret):
                                row['ark_error_code']=code
                            break
                        require(event.get('model')==model,'ARK_IMAGE_RESPONSE_INVALID')
                        if kind=='image_generation.completed':
                            row['stream_state']='COMPLETED'
                            row['usage']=ark_creative.usage(event.get('usage'))
                            break
                        if kind not in ('image_generation.partial_succeeded','image_generation.partial_failed'):
                            continue
                        index=event.get('image_index')
                        require(type(index) is int and 0<=index<count
                                and all(i['index']!=index for i in row['images']),
                                'ARK_IMAGE_RESPONSE_INVALID')
                        row['stream_state']='IN_PROGRESS'
                        accept(index,event if kind.endswith('succeeded') else {'error':event.get('error')})
            except ArkSubmitRejected as error:
                row|={'state':'PROVIDER_REJECTED','stream_state':'PROVIDER_ERROR','rejection':error.diagnostic}
                creative.save(path,row)
                return creative.view(row)
            except WCEError:
                pass
            if row['stream_state'] not in ('COMPLETED','PROVIDER_ERROR'):
                row['stream_state']='INTERRUPTED'
        else:
            try:
                response=api._json(url,key,encoded,maximum=66*1024*1024,timeout=100)
            except ArkSubmitRejected as error:
                row|={'state':'PROVIDER_REJECTED','rejection':error.diagnostic}
                creative.save(path,row)
                return creative.view(row)
            except WCEError:
                return creative.view(row)
            items=response.get('data')
            if response.get('model')!=model or not isinstance(items,list) or not 0<len(items)<=count:
                return creative.view(row)
            row['usage']=ark_creative.usage(response.get('usage'))
            row['provider_id']=ark_creative.public_id(response.get('id'),secret)
            for index,item in enumerate(items):
                accept(index,item)
        if not any(item['state']=='ARCHIVED' for item in row['images']):
            if row.get('stream_state')!='INTERRUPTED':
                row['state']='FAILED'
            creative.save(path,row)
            return creative.view(row)
        row['state']='READY_TO_PLACE'
        creative.save(path,row)
        try:
            saved=place(router,args,row,args['expected_canvas_version'])
        except WCEError as error:
            row['placement_error']=error.code
        else:
            row|={'state':'PLACED','canvas_node_ids':saved['node_ids'],'canvas_version':saved['canvas_version']}
        creative.save(path,row)
        return creative.view(row)
