"""Regional Ark Files and video-task management. Never exposes signed media."""
from hashlib import sha256
import os
import re
import time
from pathlib import Path
from urllib.parse import urlencode

from .bounded_file import FileSource
from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_optional
from .video_ark_reference_file import FILES, FILE_ID, MAX_MP4, multipart_upload
from .video_seedance import ArkSubmitRejected, MODEL_FIELD, TASK_ID, TASK_STATES, ark_error_code

REGIONS = ('cn-beijing', 'ap-southeast-1')
FILE_HOSTS = {REGIONS[0]:FILES, REGIONS[1]:'https://ark.ap-southeast.bytepluses.com/api/v3/files'}
MIME = {'.mp4':'video/mp4','.mov':'video/quicktime','.pdf':'application/pdf',
        '.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg',
        '.wav':'audio/wav','.mp3':'audio/mpeg'}
TERMINAL = {'succeeded','failed','cancelled','expired'}


def safe_file(value, *, expected=None, secret):
    if not isinstance(value,dict):
        raise WCEError('ARK_FILE_RESPONSE_INVALID')
    file_id,status,purpose = (value.get(k) for k in ('id','status','purpose'))
    if (not isinstance(file_id,str) or not FILE_ID.fullmatch(file_id) or secret in file_id
            or expected not in (None,file_id) or value.get('object')!='file'
            or status not in ('active','processing','failed','expired')
            or purpose not in ('agent','user_data')):
        raise WCEError('ARK_FILE_RESPONSE_INVALID')
    result={'file_id':file_id,'state':status.upper(),'purpose':purpose}
    filename=value.get('filename')
    if (isinstance(filename,str) and 0<len(filename)<=255 and secret not in filename
            and not any(c in filename for c in ('/','\\','?','#','\r','\n'))):
        result['filename']=filename
    mime=value.get('mime_type')
    if isinstance(mime,str) and re.fullmatch(r'[a-zA-Z0-9.+-]+/[a-zA-Z0-9.+-]+',mime) and secret not in mime:
        result['mime_type']=mime
    for name in ('bytes','created_at','expire_at'):
        field=value.get(name)
        if type(field) is int and 0<=field<=2**53-1:
            result[name]=field
    if result.get('expire_at',time.time()+1)<=time.time():
        result['state']='EXPIRED'
    return result


def safe_task(value, task, secret):
    model,state = value.get('model'),value.get('status')
    if (value.get('id')!=task or state not in TASK_STATES or not isinstance(model,str)
            or not MODEL_FIELD.fullmatch(model) or secret in model or secret in task):
        raise WCEError('ARK_TASK_RESPONSE_INVALID')
    row={'provider_task_id':task,'state':state.upper(),'model':model}
    for key in ('created_at','updated_at','duration','frames','framespersecond'):
        if type(value.get(key)) is int and 0<=value[key]<=2**53-1:
            row[key]=value[key]
    for key in ('draft','generate_audio'):
        if type(value.get(key)) is bool:
            row[key]=value[key]
    if value.get('resolution') in ('480p','720p','1080p','4k'):
        row['resolution']=value['resolution']
    from .video_jobs import provider_usage
    if usage:=provider_usage(value.get('usage')):
        row['usage']=usage
    if state=='failed' and (code:=ark_error_code(value,secret)):
        row['ark_error_code']=code
    return row


def local_source(jobs, project_id, relative):
    project=next((row for row in jobs.projects.view()['projects'] if row['id']==project_id),None)
    suffix=Path(relative).suffix.lower()
    if project is None or suffix not in MIME:
        raise WCEError('ARK_FILE_LOCAL_SOURCE_INVALID')
    with FileSource(project['root']).open_pinned(relative) as (fd,info):
        if not 0<info.st_size<=MAX_MP4:
            raise WCEError('ARK_FILE_LOCAL_SIZE_UNSUPPORTED')
        with os.fdopen(os.dup(fd),'rb') as source:
            data=source.read(MAX_MP4+1)
    if len(data)!=info.st_size:
        raise WCEError('ARK_FILE_LOCAL_SOURCE_CHANGED')
    return data, {'source_sha256':sha256(data).hexdigest(),'bytes':len(data),
                  'mime_type':MIME[suffix],'filename':Path(relative).name}


def path_for(jobs,kind,*identity):
    marker=sha256('\0'.join(identity).encode()).hexdigest()
    return jobs.root / f'ark-{kind}-{marker}.state'


def provider_read(api,key,url):
    try:
        return api._json(url,key)
    except WCEError as error:
        if error.code=='VIDEO_TASK_NOT_FOUND':
            return None
        raise


def current_file(api,key,base,file_id):
    value=provider_read(api,key,f'{base}/{file_id}')
    return (safe_file(value,expected=file_id,secret=key.reveal_for_adapter())
            if value is not None else {'state':'NOT_FOUND','file_id':file_id})


def owns_file(jobs,region,file_id,project):
    owner=read_optional(path_for(jobs,'file-owner',region,file_id))
    return bool(owner and owner['project_id']==project)


def owns_task(jobs,api,region,task_id,project):
    return any(row.get('provider_task_id')==task_id and row['request']['project_id']==project
               and row['request']['model'] in api.supported_models
               and row['request'].get('provider')==('ark_global' if region==REGIONS[1] else None)
               for row in jobs.receipts())


def upload_file(jobs,api,key,region,base,args):
    project,attempt=args['project_id'],args['operation_id']
    data,source=local_source(jobs,project,args['path'])
    if source['source_sha256']!=args['source_sha256']:
        raise WCEError('ARK_FILE_LOCAL_SOURCE_CHANGED')
    replacing=args.get('replace_expired')
    identity={'project_id':project,'region':region,'source_sha256':source['source_sha256'],
              'path':args['path'],'replace_expired':replacing}
    attempt_path=path_for(jobs,'file-upload',region,attempt)
    source_path=path_for(jobs,'file-current',region,project,source['source_sha256'])
    jobs._directory()
    with locked(attempt_path.with_suffix('.lock')), locked(source_path.with_suffix('.lock')):
        row=read_optional(attempt_path)
        if row and row['identity']!=identity:
            raise WCEError('ARK_FILE_OPERATION_CONFLICT')
        if not row:
            prior=read_optional(source_path)
            if prior:
                if not replacing:
                    return {'state':'SOURCE_ALREADY_REGISTERED','operation_id':prior['operation_id'],
                            **({'file_id':prior['file_id']} if 'file_id' in prior else {})}
                if prior.get('file_id')!=replacing:
                    raise WCEError('ARK_FILE_REPLACEMENT_UNVERIFIED')
                old=current_file(api,key,base,replacing)
                if old['state']!='EXPIRED' and not (old['state']=='NOT_FOUND'
                        and type(prior.get('expire_at')) is int and prior['expire_at']<=time.time()):
                    raise WCEError('ARK_FILE_REPLACEMENT_UNVERIFIED')
            elif replacing:
                raise WCEError('ARK_FILE_REPLACEMENT_UNVERIFIED')
            row={'state':'UPLOAD_UNKNOWN','identity':identity,'operation_id':attempt}
            atomic_write(attempt_path,row)
            atomic_write(source_path,{'operation_id':attempt})
            try:
                body,content_type=multipart_upload(data,source['mime_type'],source['filename'],'user_data')
                file=api._json(base,key,body,content_type=content_type)
                view=safe_file(file,secret=key.reveal_for_adapter())
                if view['purpose']!='user_data':
                    raise WCEError('ARK_FILE_RESPONSE_INVALID')
                row|={'state':'REGISTERED','file_id':view['file_id']}
                atomic_write(attempt_path,row)
            except ArkSubmitRejected as error:
                row|={'state':'UPLOAD_REJECTED','rejection':error.diagnostic}
                atomic_write(attempt_path,row)
            except WCEError:
                return {'state':'UPLOAD_UNKNOWN','operation_id':attempt}
        if 'file_id' not in row:
            return {k:row[k] for k in ('state','operation_id','rejection') if k in row}
        view=current_file(api,key,base,row['file_id'])
        ownership=path_for(jobs,'file-owner',region,row['file_id'])
        atomic_write(ownership,{'project_id':project,'file_id':row['file_id']})
        if (read_optional(source_path) or {}).get('operation_id')==attempt:
            atomic_write(source_path,{'operation_id':attempt,'file_id':row['file_id'],
                                     'expire_at':view.get('expire_at')})
        return view | {'operation_id':attempt,'source_sha256':source['source_sha256'],'managed_in_project':True}


def remove(jobs, api, key, region, args, base):
    read_only=args['action']=='removal_status'
    kind=args['operation'] if read_only else args['action']
    file_mode=kind=='delete_file'
    if file_mode:
        identifier=args['file_id']
        project=args['project_id']
        if not owns_file(jobs,region,identifier,project):
            raise WCEError('ARK_FILE_NOT_MANAGED_HERE')
        url=base+'/'+identifier
    else:
        identifier=args['provider_task_id']
        project=args['project_id']
        if not owns_task(jobs,api,region,identifier,project):
            raise WCEError('ARK_TASK_NOT_MANAGED_HERE')
        url=api.tasks+'/'+identifier
    marker=path_for(jobs,'removal',region,identifier,kind)
    jobs._directory()
    secret=key.reveal_for_adapter()
    with locked(path_for(jobs,'remote-object',region,identifier).with_suffix('.lock')):
        prior=read_optional(marker)
        if read_only and not prior:
            return {'state':'OPERATION_NOT_REGISTERED','dispatch':'NOT_SENT'}
        current=provider_read(api,key,url)
        if prior and prior['dispatch']=='REJECTED':
            return {'state':'PROVIDER_REJECTED',**prior}
        if prior:
            if not file_mode and current is not None:
                observed=safe_task(current,identifier,secret)['state']
                if kind=='cancel_task' and observed=='CANCELLED':
                    return {'state':'CANCELLED','dispatch':prior['dispatch']}
            if current is None:
                return {'state':'RECORD_ABSENT','dispatch':prior['dispatch']}
            return {'state':'UNVERIFIED','dispatch':prior['dispatch']}
        if current is None:
            return {'state':'NOT_FOUND','dispatch':'NOT_SENT'}
        if file_mode:
            safe_file(current,expected=identifier,secret=secret)
        else:
            observed=safe_task(current,identifier,secret)['state'].lower()
            if (kind=='cancel_task' and observed!='queued' or kind=='delete_task' and observed not in TERMINAL):
                return {'state':'SOURCE_CHANGED','dispatch':'NOT_SENT','observed':observed.upper()}
            if kind=='delete_task' and observed!='cancelled':
                prior_cancel=read_optional(path_for(jobs,'removal',region,identifier,'cancel_task'))
                if prior_cancel and prior_cancel['dispatch']=='UNKNOWN':
                    return {'state':'ORIGINAL_CANCEL_UNVERIFIED','dispatch':'NOT_SENT'}
        atomic_write(marker,{'dispatch':'UNKNOWN'})
        try:
            reply=api._json(url,key,method='DELETE')
        except ArkSubmitRejected as error:
            rejected={'dispatch':'REJECTED','rejection':error.diagnostic}
            atomic_write(marker,rejected)
            return {'state':'PROVIDER_REJECTED',**rejected}
        except WCEError:
            return {'state':'UNVERIFIED','dispatch':'UNKNOWN'}
        accepted=(reply.get('object')=='file' and reply.get('id')==identifier and reply.get('deleted') is True
                  if file_mode else reply=={} or reply=={'Result':{}})
        if accepted:
            atomic_write(marker,{'dispatch':'ACCEPTED'})
        return {'state':'ACCEPTED_UNVERIFIED' if accepted else 'UNVERIFIED',
                'dispatch':'ACCEPTED' if accepted else 'UNKNOWN'}


def call(jobs,args):
    action,region=args['action'],args['region']
    if action=='inspect_local':
        _,facts=local_source(jobs,args['project_id'],args['path'])
        return {'state':'OBSERVED','region':region,**facts}
    api,key=(jobs.api,jobs._key()) if region==REGIONS[0] else jobs._byteplus_connection()
    base=FILE_HOSTS[region]
    if action=='list_files':
        query={k:args[k] for k in ('after','purpose','limit') if k in args}
        value=api._json(base+'?'+urlencode(query),key)
        data,more=value.get('data'),value.get('has_more')
        if type(data) is not list or type(more) is not bool or len(data)>query.get('limit',100):
            raise WCEError('ARK_FILE_RESPONSE_INVALID')
        rows=[safe_file(row,secret=key.reveal_for_adapter()) for row in data]
        ids=[row['file_id'] for row in rows]
        last=value.get('last_id')
        if (len(set(ids))!=len(rows) or (more and (not ids or last!=ids[-1] or last==query.get('after')))
                or any(row['purpose']!=query.get('purpose',row['purpose']) for row in rows)):
            raise WCEError('ARK_FILE_RESPONSE_INVALID')
        return {'state':'OBSERVED','region':region,'items':rows,'next_after':last if more else None}
    if action=='file_detail':
        file_id=args['file_id']
        project=args.get('project_id')
        metadata={'managed_in_project':owns_file(jobs,region,file_id,project)} if project else {}
        return current_file(api,key,base,file_id) | {'region':region} | metadata
    if action=='task_detail':
        task=args['provider_task_id']
        value=provider_read(api,key,api.tasks+'/'+task)
        project=args.get('project_id')
        metadata={'managed_in_project':owns_task(jobs,api,region,task,project)} if project else {}
        return (safe_task(value,task,key.reveal_for_adapter()) if value is not None else
                {'state':'NOT_FOUND','provider_task_id':task}) | {'region':region} | metadata
    if action=='upload_file':
        return upload_file(jobs,api,key,region,base,args) | {'region':region}
    if action=='upload_status':
        attempt=args['operation_id']
        row=read_optional(path_for(jobs,'file-upload',region,attempt))
        if not row or row['identity']['project_id']!=args['project_id']:
            return {'state':'OPERATION_NOT_REGISTERED','region':region}
        result={k:row[k] for k in ('state','operation_id','rejection') if k in row}
        if 'file_id' in row:
            current=current_file(api,key,base,row['file_id'])
            if current['state']=='NOT_FOUND':
                previous=read_optional(path_for(jobs,'file-current',region,args['project_id'],row['identity']['source_sha256']))
                if (previous and previous.get('file_id')==row['file_id'] and type(previous.get('expire_at')) is int
                        and previous['expire_at']<=time.time()):
                    current['state']='EXPIRED'
            result|=current
            result['managed_in_project']=owns_file(jobs,region,row['file_id'],args['project_id'])
        return result | {'region':region}
    return remove(jobs,api,key,region,args,base) | {'region':region}
