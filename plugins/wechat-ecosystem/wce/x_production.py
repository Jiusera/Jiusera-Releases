"""Continue one authorized X production occurrence with its original receipts."""
from hashlib import sha256
import re
from pathlib import Path

from .contracts import WCEError
from .own_account_metadata import read_metadata
from .own_connection_policy import atomic_write, locked
from .x_media import source_bytes
from .x_platform import fingerprint, require

TOOL = 'own.x.production'
REQUEST_PATTERN = r'x-(?:production|scheduled)-[a-f0-9]{32}'


def _keys(request):
    return [request+'-media', *(request+f'-media-{i}' for i in range(1, 5))]


def _receipt(x, cid, kind, attempt, binding, **options):
    return x.status(cid, kind, attempt, binding_revision=binding, **options)


def _safe(row):
    public = {key:row[key] for key in ('attempt_id','state','phase','error','readback_state',
                                    'native_readback','check_after_secs','next_check_at') if key in row}
    if row.get('result',{}).get('post_id'):
        public['post_id'] = row['result']['post_id']
    if row.get('readback_state')=='MATCHED' and row.get('native_readback')=='MATCHED' and row.get('url'):
        public['url'] = row['url']
    return public


def _file_digest(source):
    digest = sha256()
    try:
        for chunk in source_bytes(Path(source)):
            digest.update(chunk)
    except OSError:
        raise WCEError('X_ORIGINAL_MEDIA_UNAVAILABLE') from None
    return digest.hexdigest()


def _finish(x, cid, attempt, binding, prior):
    if prior['state']=='REJECTED':
        return {'state':'PLATFORM_REJECTED','stage':'post','post':_safe(prior)}
    try:
        observed = _receipt(x,cid,'post',attempt,binding,readback=True)
    except WCEError as error:
        previous = _safe(prior)
        previous.pop('url', None)
        state = 'RESULT_UNKNOWN' if prior['state']=='RESULT_UNKNOWN' else 'READBACK_UNCONFIRMED'
        return {'state':state,'stage':'readback','previous_post':previous,'error':error.code}
    current = _safe(observed)
    if current.get('url'):
        return {'state':'MATCHED','stage':'readback','post':current,'url':current['url']}
    if observed['state']=='RESULT_UNKNOWN':
        return {'state':'RESULT_UNKNOWN','stage':'post','post':current}
    return {'state':'READBACK_UNCONFIRMED','stage':'readback','post':current}


def _run(x, schedules, cid, request, action, text, media, binding_revision, *,
         post_attempt=None, upload_attempt=None, prior_submission=None, starting=False, starting_digests=None):
    legacy = request is None
    if legacy:
        require(post_attempt and not re.fullmatch(REQUEST_PATTERN+r'-(?:media(?:-[1-4])?)',post_attempt),
                'X_PRODUCTION_REQUEST_INVALID')
        media_keys = list(dict.fromkeys(([upload_attempt] if upload_attempt else []) +
                                       [item['attempt_id'] for item in media if 'attempt_id' in item]))
        path = x.root/('production-original-post-'+fingerprint(post_attempt)+'.json')
    else:
        require(re.fullmatch(REQUEST_PATTERN,request),'X_PRODUCTION_REQUEST_INVALID')
        post_attempt = request+'-post'
        media_keys = _keys(request)
        path = x.root/('production-request-'+fingerprint(request)+'.json')
    require(action!='publish' or isinstance(text,str), 'INVALID_TOOL_ARGUMENTS')
    with locked(path.with_suffix('.lock')):
        with locked(x.root/'connection.lock'):
            snapshot=x._load()
            account=x._connection(cid,snapshot,binding_revision=binding_revision,local=True)
            binding=x._binding_revision(account)
            claimed=read_metadata(x._production_claim(request)) if request else None
            if claimed is not None:
                require(claimed=={'production_id':request,'connection_id':cid},'X_ORIGINAL_ACCOUNT_MISMATCH')
            x._native_attempt_owner(snapshot,cid,'post',post_attempt)
            earlier=x._receipt(cid,'post',post_attempt)[1]
            intent=read_metadata(path)
            if intent is not None:
                require(intent.get('connection_id')==cid,'X_ORIGINAL_ACCOUNT_MISMATCH')
                if legacy:
                    stored_keys=intent['media_keys']
                    require(set(media_keys)<=set(stored_keys),'X_PRODUCTION_MEDIA_KEY_MISMATCH')
                    media_keys=stored_keys
            uploads={}
            for key in media_keys:
                x._native_attempt_owner(snapshot,cid,'upload',key)
                stored=x._receipt(cid,'upload',key)[1]
                if stored is not None:
                    uploads[key]=stored
        result={'connection_id':cid,'username':account['profile'].get('username'),
                'post_attempt_id':post_attempt,'uploads':[_safe(r) for r in uploads.values()]}
        if request is not None:
            result['production_id'] = request
        if action!='publish':
            if earlier is None:
                state = 'NO_LOCAL_RECEIPT' if legacy and intent is None else 'NOT_SUBMITTED'
                return result|{'state':state,'stage':'media' if uploads else 'post'}
            if action=='verify':
                return result|_finish(x,cid,post_attempt,binding,earlier)
            return result|{'state':earlier['state'],'stage':'post','post':_safe(earlier)}
        scheduled=bool(request and request.startswith('x-scheduled-'))
        if scheduled and earlier is None:
            schedule=schedules.read(cid)
            last=schedule.get('last_run') or {}
            require(last.get('run_id')==request and last.get('state')=='RUNNING'
                    and last.get('post_attempt_id')==post_attempt
                    and last.get('upload_attempt_id')==media_keys[0], 'X_SCHEDULE_ORIGINAL_RUN_REQUIRED')
            require(any(task.get('id')==last.get('automation_id') and task.get('status')=='ACTIVE'
                        for task in schedule['tasks']), 'SCHEDULE_TASK_NOT_ACTIVE')
            require(x.automation_binding(cid)==(schedule.get('observed') or {}).get('binding_marker'),
                    'SCHEDULE_CONNECTION_REQUIRES_RESUME')

        requested=[]
        for index, item in enumerate(media):
            if legacy:
                exact = item.get('attempt_id') or (upload_attempt if index==0 else None)
                require(exact and (index!=0 or not upload_attempt or exact==upload_attempt),
                        'X_PRODUCTION_MEDIA_KEY_MISMATCH')
            else:
                expected=media_keys[index+1] if index else media_keys[1] if media_keys[1] in uploads else media_keys[0]
                exact=item.get('attempt_id',expected)
                require(exact==expected or index==0 and exact==media_keys[1],'X_PRODUCTION_MEDIA_KEY_MISMATCH')
            if 'path' in item:
                require(Path(item['path']).is_absolute(),'INVALID_LOCAL_FILE')
            requested.append((exact,item.get('path')))
        if not requested:
            requested=[(key,None) for key in media_keys if key in uploads or legacy]
        selected=[key for key,_ in requested]
        require(len(selected)<=4 and len(selected)==len(set(selected)) and post_attempt not in selected
                and (legacy or not ({media_keys[0],media_keys[1]}<=set(selected)))
                and set(uploads)<=set(selected),'X_PRODUCTION_MEDIA_KEY_MISMATCH')
        if intent:
            require(earlier is not None or intent.get('binding_revision')==binding,'X_BINDING_CHANGED')
        if earlier is not None:
            old=earlier.get('input',{})
            require(old.get('text')==text,'X_ATTEMPT_CONFLICT')
            keys=[uploads[key].get('result',{}).get('media_key') for key in selected if key in uploads]
            require(x._media_keys(earlier)==keys,'X_ATTEMPT_CONFLICT')
            return result|_finish(x,cid,post_attempt,binding,earlier)

        if prior_submission=='UNKNOWN':
            return result|{'state':'ORIGINAL_SUBMISSION_UNCONFIRMED','stage':'post'}
        if legacy:
            if intent is None and prior_submission!='NOT_SUBMITTED':
                return result|{'state':'ORIGINAL_SUBMISSION_UNCONFIRMED','stage':'post'}
        elif not scheduled:
            require(claimed is not None or uploads or starting or prior_submission=='NOT_SUBMITTED',
                    'X_PRODUCTION_ORIGINAL_REQUIRED')
            x.claim_production(cid,request,binding)

        require(text.strip() or selected,'INVALID_TOOL_ARGUMENTS')
        digests = {}
        for index,(key, source) in enumerate(requested):
            recorded = uploads.get(key, {}).get('input', {}).get('sha256')
            if not source and not recorded:
                return result|{'state':'NOT_SUBMITTED','stage':'media','error':'X_ORIGINAL_MEDIA_PATH_REQUIRED',
                               'upload_attempt_id':key}
            digest = (starting_digests[index] if starting_digests else _file_digest(source)) if source else recorded
            require(recorded is None or recorded==digest,'X_ATTEMPT_CONFLICT')
            digests[key] = digest
        intent_fingerprint = fingerprint([text,list(digests.items())])
        if intent:
            require(intent.get('fingerprint')==intent_fingerprint,'X_ATTEMPT_CONFLICT')
        if intent is None:
            row={'connection_id':cid,'binding_revision':binding,'fingerprint':intent_fingerprint}
            if legacy:
                row['media_keys']=selected
            atomic_write(path,row)
        result['uploads']=[]
        for key, source in requested:
            row=uploads.get(key)
            try:
                if row and (row['state']=='PROCESSING' or row.get('phase')=='FINALIZE_UNKNOWN'):
                    row=_receipt(x,cid,'upload',key,binding,poll_media=True)
                elif row is None or row['state']=='UPLOADING':
                    if not source:
                        return result|{'state':'NOT_SUBMITTED','stage':'media','error':'X_ORIGINAL_MEDIA_PATH_REQUIRED',
                                       'upload_attempt_id':key}
                    row=x.upload(cid,key,source,binding_revision=binding)
            except WCEError as error:
                return result|{'state':'MEDIA_UNCONFIRMED' if row else 'NOT_SUBMITTED','stage':'media',
                               'error':error.code,'upload_attempt_id':key}
            require(row.get('input', {}).get('sha256')==digests[key],'X_ATTEMPT_CONFLICT')
            result['uploads'].append(_safe(row))
            if row['state']!='SUCCEEDED':
                return result|{'state':'PLATFORM_REJECTED' if row['state']=='REJECTED' else row['state'],'stage':'media'}
        try:
            row=x.create(cid,post_attempt,text,upload_attempt_ids=selected or None,binding_revision=binding)
        except WCEError as error:
            return result|{'state':'NOT_SUBMITTED','stage':'post','error':error.code}
        if row['state']=='RESULT_UNKNOWN':
            return result|{'state':'RESULT_UNKNOWN','stage':'post','post':_safe(row)}
        return result|_finish(x,cid,post_attempt,binding,row)



def _start(x, schedules, cid, text, media, binding_revision):
    require(text.strip() or media,'INVALID_TOOL_ARGUMENTS')
    require(all(set(item)=={'path'} and Path(item['path']).is_absolute() for item in media),
            'X_ORIGINAL_MEDIA_PATH_REQUIRED')
    digests = [_file_digest(item['path']) for item in media]
    request = 'x-production-'+fingerprint(['natural',cid,text,digests])[:32]
    current = x.root/('production-current-'+fingerprint(cid)+'.json')
    with locked(current.with_suffix('.lock')):
        account=x._connection(cid,binding_revision=binding_revision)
        binding=x._binding_revision(account)
        saved=read_metadata(current)
        if saved and saved['production_id']!=request:
            previous=saved['production_id']
            last=_receipt(x,cid,'post',previous+'-post',binding)
            if last['state'] not in ('SUCCEEDED','REJECTED'):
                return {'state':'ORIGINAL_REQUEST_PENDING','connection_id':cid,
                        'production_id':previous,'post_attempt_id':previous+'-post'}
        # The pointer is durable before even a media upload. An unknown reply
        # cannot make a retry mint a new original by changing text or images.
        atomic_write(current,{'production_id':request})
        return _run(x,schedules,cid,request,'publish',text,media,binding,starting=True,starting_digests=digests)


def execute(x, schedules, connection_id, action, production_id=None, text=None, media=None, binding_revision=None,
            post_attempt_id=None, upload_attempt_id=None, prior_submission=None):
    try:
        if action=='start':
            return _start(x,schedules,connection_id,text,media or [],binding_revision)
        match = re.fullmatch('('+REQUEST_PATTERN+r')-post',post_attempt_id or '')
        if match:
            production_id = match[1]
            if upload_attempt_id:
                require(upload_attempt_id in _keys(production_id),'X_PRODUCTION_MEDIA_KEY_MISMATCH')
                if action=='publish':
                    media = media or [{}]
                    require(media[0].get('attempt_id',upload_attempt_id)==upload_attempt_id,
                            'X_PRODUCTION_MEDIA_KEY_MISMATCH')
                    media = [media[0]|{'attempt_id':upload_attempt_id},*media[1:]]
        return _run(x,schedules,connection_id,production_id,action,text,media or [],binding_revision,
                    post_attempt=post_attempt_id,upload_attempt=upload_attempt_id,prior_submission=prior_submission)
    except WCEError as error:
        identity = {'production_id':production_id} if production_id else {}
        if post_attempt_id:
            identity['post_attempt_id'] = post_attempt_id
        return {'state':'LOCAL_BLOCKED','connection_id':connection_id,'error':error.code}|identity
