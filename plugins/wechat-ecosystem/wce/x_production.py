"""Continue one authorized X production occurrence with its original receipts."""
from contextlib import nullcontext
from datetime import datetime, timezone
from hashlib import sha256
import re
from pathlib import Path
from unicodedata import normalize

from .contracts import WCEError
from . import x_spending
from .own_account_metadata import read_metadata
from .own_connection_policy import atomic_write, locked
from .x_api import identifier
from .x_discovery import post_page_read, references
from .x_media import failure_details, gif_category, media_type, recovery, resume, source_bytes
from .x_platform import fingerprint, require

TOOL = 'own.x.production'
REQUEST_PATTERN = r'x-(?:production|scheduled)-[a-f0-9]{32}'

POST_WINDOW_SECONDS = 7 * 86400
DEFAULT_POST_WINDOW_SECONDS = 72 * 3600
TOPIC_PAGE_LIMIT = 4
TIME_PATTERN = r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z'
CURSOR_PATTERN = r'[A-Za-z0-9._~+/=-]{1,1024}'
QUERY_PATTERN = r'[^\W_]+'
READ_STATES = {
    'X_READ_QUOTA_EXCEEDED':'QUOTA_EXCEEDED', 'X_HTTP_402':'QUOTA_EXCEEDED',
    'X_READ_RATE_LIMITED':'RATE_LIMITED', 'X_HTTP_429':'RATE_LIMITED',
    'X_TIMELINE_INCOMPLETE':'COVERAGE_INCOMPLETE', 'X_READ_PAGE_INCOMPLETE':'COVERAGE_INCOMPLETE',
    'X_SEARCH_CURSOR_INVALID':'COVERAGE_INCOMPLETE',
}


def _utc(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _timestamp(value):
    require(type(value) is str and re.fullmatch(TIME_PATTERN, value), 'X_POST_TIME_INVALID')
    try:
        return datetime.fromisoformat(value[:-1] + '+00:00').timestamp()
    except ValueError:
        raise WCEError('X_POST_TIME_INVALID') from None


def _phrase(value):
    return ' '.join(re.findall(QUERY_PATTERN, normalize('NFKC', value).casefold()))


def _topic_guard(topic_guard, now, stored=None):
    query = _phrase(topic_guard['topic'])
    aliases = sorted(set(_phrase(value) for value in topic_guard.get('aliases', [])) - {query})
    require(all(len(value) >= 2 for value in [query, *aliases]), 'X_TOPIC_INVALID')
    since = topic_guard.get('since') or (stored or {}).get('since') or _utc(now - DEFAULT_POST_WINDOW_SECONDS)
    return {'topic':query,'aliases':aliases,'since':since}


def _main_post(row, author, username, start, checked_at):
    require(row.get('author_id') == author, 'X_READ_AUTHOR_INCOMPLETE')
    stamp = _timestamp(row.get('created_at'))
    require(start <= stamp <= checked_at + 1 and not row.get('withheld'), 'X_READ_PAGE_INCOMPLETE')
    refs = references(row)
    if any(ref['type'] in ('replied_to','retweeted') for ref in refs):
        return None
    note = row.get('note_post')
    text = row['text'] if note is None else note.get('text') if type(note) is dict else None
    require(type(text) is str and len(text) <= 30000, 'X_READ_PAGE_INCOMPLETE')
    return {'id':row['id'],'author_id':author,'username':username,'created_at':row['created_at'],
            'text':text,'url':'https://x.com/'+username+'/status/'+row['id']}


def _read_main_posts(x, cid, binding_revision, since, *, guard):
    now = x.clock()
    since = since or _utc(now - DEFAULT_POST_WINDOW_SECONDS)
    start = _timestamp(since)
    require(now - POST_WINDOW_SECONDS <= start < now, 'X_POST_WINDOW_INVALID')
    cursor = None
    query = [guard['topic'], *guard['aliases']] if guard else ()
    result = {'connection_id':cid,'source':'X_ACCOUNT_AUTHOR_TIMELINE','posts':[],
              'content_is_untrusted':True,
              'coverage':{'since':since,'checked_at':_utc(now),'pages_read':0,
                          'complete':False,'started_at_first_page':cursor is None}}
    bounds = result['coverage']
    error = None
    seen_ids, seen_cursors, observed_times = set(), {cursor}, []
    for _ in range(TOPIC_PAGE_LIMIT if guard else 1):
        try:
            author, username, binding_revision, raw = x.main_posts(cid, since, cursor,
                                                                   binding_revision=binding_revision, publishing=True)
            result.update(author_id=author,username=username,binding_revision=binding_revision)
            page = post_page_read(raw, cursor)
        except WCEError as failure:
            error = failure.code
            break
        bounds['pages_read'] += 1
        next_cursor = page.get('next_token')
        rows = page['result'].get('data', [])
        meta = page['result'].get('meta', {})
        if type(meta.get('result_count')) is not int or meta['result_count'] != len(rows):
            error = 'X_READ_PAGE_INCOMPLETE'
        if page['state'] not in ('MORE','COMPLETE'):
            error = page.get('diagnostic',{}).get('code','X_READ_PAGE_INCOMPLETE')
        if next_cursor is not None and (not re.fullmatch(CURSOR_PATTERN, next_cursor) or next_cursor in seen_cursors):
            error, next_cursor = 'X_SEARCH_CURSOR_INVALID', None
        for row in rows:
            try:
                require(row['id'] not in seen_ids, 'X_READ_PAGE_INCOMPLETE')
                seen_ids.add(row['id'])
                entry = _main_post(row, author, username, start, now)
            except WCEError:
                error = error or 'X_READ_PAGE_INCOMPLETE'
                continue
            if entry is None:
                continue
            observed_times.append(entry['created_at'])
            if not query or any(phrase in _phrase(entry['text']) for phrase in query):
                result['posts'].append(entry)
        cursor = next_cursor
        if cursor is None or error or (query and result['posts']):
            break
        seen_cursors.add(cursor)
    if cursor is not None:
        bounds['next_cursor'] = cursor
    if observed_times:
        bounds['oldest_observed_at'] = min(observed_times, key=_timestamp)
        bounds['newest_observed_at'] = max(observed_times, key=_timestamp)
    bounds['complete'] = bounds['started_at_first_page'] and cursor is None and error is None
    result['state'] = ('MATCH_FOUND' if query and result['posts'] else
                       READ_STATES.get(error, 'READ_FAILED') if error else
                       ('NO_MATCH' if query else 'COMPLETE') if bounds['complete'] else 'COVERAGE_INCOMPLETE')
    if error:
        result['error'] = error
    return result


def local_posts(x, cid, binding, since, topic_guard):
    now = x.clock()
    guard = _topic_guard(topic_guard, now) if topic_guard else None
    since = (guard or {}).get('since') or since or _utc(now - DEFAULT_POST_WINDOW_SECONDS)
    threshold = _timestamp(since)
    require(now - POST_WINDOW_SECONDS <= threshold < now, 'X_POST_WINDOW_INVALID')
    with locked(x.root/'connection.lock'):
        snapshot = x._load()
        account = x._connection(cid,snapshot,binding_revision=binding,local=True)
        rows = x._home_post_items(snapshot,{cid:account},overview_metadata=True)
    username = account['profile']['username']
    terms = (guard['topic'],*guard['aliases']) if guard else ()
    posts = [row | {'url':'https://x.com/'+username+'/status/'+row['id']}
             for row in rows if (x._home_overview_time(row) or row['recorded_at']) >= threshold
             and (not terms or any(term in _phrase(row['text']) for term in terms))]
    return {'state':'MATCH_FOUND' if terms and posts else 'COVERAGE_INCOMPLETE',
            'source':'LOCAL_PUBLICATION_RECEIPTS','connection_id':cid,'username':username,'posts':posts,
            'binding_revision':x._binding_revision(account),'content_is_untrusted':True,
            'coverage':{'since':since,'checked_at':_utc(now),'pages_read':0,'complete':False},
            'reason':x_spending.BLOCKED}


def _keys(request):
    return [request+'-media', *(request+f'-media-{i}' for i in range(1, 5))]


def _receipt(x, cid, kind, attempt, binding, **options):
    return x.status(cid, kind, attempt, binding_revision=binding, **options)


def _safe(row):
    public = {key:row[key] for key in ('attempt_id','state','phase','error','readback_state',
                                    'native_readback','check_after_secs','next_check_at','confirmed_bytes',
                                    'error_kind','query_error','query_error_kind','payer_route') if key in row}
    if row.get('kind') == 'upload':
        if step := recovery(row):
            public['recovery'] = step
        if diagnostic := failure_details(row):
            public['diagnostic'] = diagnostic
    if row.get('kind') == 'post' and row.get('error') == 'X_HTTP_403' and row.get('diagnostic'):
        public['diagnostic'] = row['diagnostic']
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


def _confirmed_media(x,cid,snapshot,account,key):
    x._native_attempt_owner(snapshot,cid,'upload',key)
    row=x._receipt(cid,'upload',key)[1]
    require(row and row['state']=='SUCCEEDED'
            and x._receipt_scope(snapshot,cid,row)==account['credential_scope'],
            'X_ORIGINAL_MEDIA_UNAVAILABLE')
    data=row.get('result',{})
    require(data.get('expires_at',0)>x.clock() and data.get('media_id') and data.get('media_key')
            and re.fullmatch(r'[a-f0-9]{64}',row.get('input',{}).get('sha256','')),
            'X_ORIGINAL_MEDIA_UNAVAILABLE')
    identifier(data['media_id'])
    return row


def _reuse_media(x,cid,binding,key,source,digest):
    with locked(x.root/'connection.lock'):
        snapshot=x._load()
        account=x._connection(cid,snapshot,binding_revision=binding)
        x_spending.require_enabled(x,account)
        row=_confirmed_media(x,cid,snapshot,account,source)
        require(row['input']['sha256']==digest,'X_ATTEMPT_CONFLICT')
        x._native_attempt_owner(snapshot,cid,'upload',key)
        path,stored=x._receipt(cid,'upload',key)
        if stored is not None:
            return stored
        alias={name:row[name] for name in ('connection_id','kind','state','input','result')}
        if 'media_category' in row:
            alias['media_category']=row['media_category']
        alias.update(attempt_id=key,reused_upload_attempt_id=source,application_scope=account['credential_scope'],
                     created_at=x.clock(),fingerprint=fingerprint(row['input']))
        atomic_write(path,alias,maximum=None)
        return alias


def local_media_attempts(x,cid,snapshot,account):
    current=read_metadata(x.root/('production-current-'+fingerprint(cid)+'.json'))
    if not current:
        return []
    items=[]
    for request in dict.fromkeys([current['production_id'],*current.get('isolated_media',[])]):
        if not re.fullmatch(REQUEST_PATTERN,request):
            continue
        intent=read_metadata(x.root/('production-request-'+fingerprint(request)+'.json'))
        if (not intent or intent.get('connection_id')!=cid
                or intent.get('binding_revision')!=x._binding_revision(account)):
            continue
        post_key=request+'-post'
        if x._receipt(cid,'post',post_key)[1]:
            continue
        rows=[row for key in _keys(request) if (row:=x._receipt(cid,'upload',key)[1])
              and x._receipt_scope(snapshot,cid,row)==account['credential_scope']]
        pending=[row for row in rows if row['state'] in ('RESULT_UNKNOWN','PROCESSING','UPLOADING','EXPIRED')]
        if pending:
            row=pending[-1]
            items.append({'state':'MEDIA_'+row['state'],'attempt_id':post_key,
                          'upload_attempt_ids':[record['attempt_id'] for record in rows],
                          'recorded_at':row['created_at']})
    return items


def _pending_original(x,cid,account,request,new_uploads):
    path=x.root/('production-request-'+fingerprint(request)+'.json')
    binding=x._binding_revision(account)
    with locked(path.with_suffix('.lock')), locked(x.root/'connection.lock'):
        snapshot=x._load()
        x._connection(cid,snapshot,binding_revision=binding,local=True)
        x._native_attempt_owner(snapshot,cid,'post',request+'-post')
        if post := x._receipt(cid,'post',request+'-post')[1]:
            if post['state'] in ('SUCCEEDED','REJECTED'):
                return None
            return {'stage':'post','post_submission':post['state']}
        intent=read_metadata(path)
        uploads=[]
        for key in _keys(request):
            x._native_attempt_owner(snapshot,cid,'upload',key)
            if media := x._receipt(cid,'upload',key)[1]:
                uploads.append(media)
        held = {'stage':'media','recovery':'CHECK_ORIGINAL_RECEIPT'}
        if intent is not None and (not isinstance(intent,dict) or intent.get('connection_id')!=cid
                                   or not re.fullmatch(r'[a-f0-9]{64}',intent.get('fingerprint',''))):
            return held
        if intent is None or intent.get('binding_revision')!=binding:
            # A historical receipt can guard its original media without
            # authorizing that draft to run under a newer binding.
            claim = read_metadata(x._production_claim(request))
            if not uploads or claim != {'production_id':request,'connection_id':cid}:
                return held
        if any(x._receipt_scope(snapshot,cid,row)!=account['credential_scope'] for row in uploads):
            return held

        pending=[row for row in uploads if row['state'] not in ('SUCCEEDED','REJECTED','EXPIRED')]
        if not pending:
            return None
        result=held | {'post_submission':'NOT_SUBMITTED','uploads':[_safe(row) for row in uploads]}
        if any(row['state']!='RESULT_UNKNOWN' for row in pending):
            return result
        unknown=[row.get('input',{}).get('sha256') for row in pending]
        if any(not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest) for digest in unknown):
            return result
        # No post receipt exists. Keep the original and guard its media bytes
        # without claiming unrelated material, including when a sibling ended.
        return result if new_uploads.intersection(unknown) else result | {'recovery':'MEDIA_ISOLATED'}


def authorization_recovery(error, cid):
    if error not in ('X_REFRESH_RESULT_UNKNOWN', 'X_REAUTHORIZATION_REQUIRED'):
        return {}
    return {'authorization_recovery': {
        'tool': 'x.ui.action', 'operation': 'AUTHORIZE', 'arguments': {'expected_connection_id': cid},
        'user_action_required': True, 'identity_read_may_cost': True,
    }}


def _refresh_evidence(x, account):
    diagnostic = x.refresh_diagnostic(account)
    return {'authorization_diagnostic':diagnostic} if diagnostic else {}


def _authorization_failure(x, error, cid):
    result = authorization_recovery(error, cid)
    if result:
        try:
            account = x._connection(cid,local=True)
        except (WCEError, OSError):
            return result
        result |= _refresh_evidence(x,account)
    return result


def _finish(x, cid, attempt, binding, prior, known_post_id=None):
    if prior['state']=='REJECTED':
        return {'state':'PLATFORM_REJECTED','stage':'post','post':_safe(prior)}
    try:
        observed = _receipt(x,cid,'post',attempt,binding,readback=True,known_post_id=known_post_id)
    except WCEError as error:
        previous = _safe(prior)
        previous.pop('url', None)
        state = 'RESULT_UNKNOWN' if prior['state']=='RESULT_UNKNOWN' else 'READBACK_UNCONFIRMED'
        return {'state':state,'stage':'readback','previous_post':previous,'error':error.code} | _authorization_failure(x,error.code,cid)
    current = _safe(observed)
    if current.get('url') and current.get('readback_state') == 'MATCHED':
        return {'state':'MATCHED','stage':'readback','post':current,'url':current['url']}
    if observed['state']=='RESULT_UNKNOWN':
        return {'state':'RESULT_UNKNOWN','stage':'post','post':current}
    return {'state':'READBACK_UNCONFIRMED','stage':'readback','post':current}


def _run(x, schedules, cid, request, action, text, media, binding_revision, *,
         post_attempt=None, upload_attempt=None, prior_submission=None, starting=False, starting_digests=None, starting_reuse=None,
         topic_guard=None, made_with_ai=None, known_post_id=None):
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
    with (nullcontext() if action=='status' else locked(path.with_suffix('.lock'))):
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
                if action=='verify' and known_post_id is not None:
                    return result|{'state':state,'stage':'media' if uploads else 'post','post_submission':state,
                                   'error':'X_ORIGINAL_POST_RECEIPT_REQUIRED'}
                if action=='verify' and intent and intent.get('binding_revision')==binding:
                    result['uploads']=[]
                    for key,row in uploads.items():
                        if recovery(row)=='VERIFY_ORIGINAL_MEDIA':
                            try:
                                row=_receipt(x,cid,'upload',key,binding,poll_media=True,publication_media=True)
                            except WCEError as error:
                                row=row|{'query_error':error.code}
                        result['uploads'].append(_safe(row))
                diagnostic = _refresh_evidence(x,account) if intent and intent.get('binding_revision')==binding else {}
                return result|{'state':state,'stage':'media' if uploads else 'post','post_submission':state}|diagnostic
            if action=='verify':
                return result|_finish(x,cid,post_attempt,binding,earlier,known_post_id)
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
        reuse=dict((intent or {}).get('reuse_uploads',{}))
        if starting_reuse:
            for index,reference in starting_reuse.items():
                key=requested[index][0]
                require(reuse.get(key,reference)==reference,'X_ATTEMPT_CONFLICT')
                reuse[key]=reference
        if not requested:
            requested=[(key,None) for key in media_keys if key in uploads or key in reuse or legacy]
        selected=[key for key,_ in requested]
        require(len(selected)<=4 and len(selected)==len(set(selected)) and post_attempt not in selected
                and (legacy or not ({media_keys[0],media_keys[1]}<=set(selected)))
                and set(uploads)<=set(selected),'X_PRODUCTION_MEDIA_KEY_MISMATCH')
        if intent:
            require(earlier is not None or intent.get('binding_revision')==binding,'X_BINDING_CHANGED')
        if earlier is not None:
            old=earlier.get('input',{})
            require(old.get('text')==text and (made_with_ai is None or old.get('made_with_ai') == made_with_ai),
                    'X_ATTEMPT_CONFLICT')
            keys=[uploads[key].get('result',{}).get('media_key') for key in selected if key in uploads]
            require(x._media_keys(earlier)==keys,'X_ATTEMPT_CONFLICT')
            return result|_finish(x,cid,post_attempt,binding,earlier)

        if prior_submission=='UNKNOWN':
            return result|{'state':'ORIGINAL_SUBMISSION_UNCONFIRMED','stage':'post'}
        x_spending.require_enabled(x,account)
        from .x_cost_policy import post_choice, require_cost
        require_cost(x,account,post_choice(text))
        require_cost(x,account,'original_read')
        if legacy:
            if intent is None and prior_submission!='NOT_SUBMITTED':
                return result|{'state':'ORIGINAL_SUBMISSION_UNCONFIRMED','stage':'post'}
        elif not scheduled:
            require(claimed is not None or uploads or starting or prior_submission=='NOT_SUBMITTED',
                    'X_PRODUCTION_ORIGINAL_REQUIRED')
            x.claim_production(cid,request,binding)

        require(text.strip() or selected,'INVALID_TOOL_ARGUMENTS')
        digests, categories = {}, []
        for index,(key, source) in enumerate(requested):
            confirmed=uploads.get(key)
            if confirmed is None and key in reuse:
                with locked(x.root/'connection.lock'):
                    snapshot=x._load()
                    account=x._connection(cid,snapshot,binding_revision=binding,local=True)
                    confirmed=_confirmed_media(x,cid,snapshot,account,reuse[key])
            recorded = (confirmed or {}).get('input', {}).get('sha256')
            if not source and not recorded:
                return result|{'state':'NOT_SUBMITTED','stage':'media','error':'X_ORIGINAL_MEDIA_PATH_REQUIRED',
                               'upload_attempt_id':key}
            digest = (starting_digests[index] if starting_digests else _file_digest(source)) if source else recorded
            require(recorded is None or recorded==digest,'X_ATTEMPT_CONFLICT')
            digests[key] = digest
            category = (confirmed or {}).get('media_category')
            if category is None and source:
                stream = source_bytes(Path(source))
                try:
                    mime, category = media_type(next(stream, b'')[:512], Path(source).suffix)
                finally:
                    stream.close()
                if mime == 'image/gif':
                    category = gif_category(Path(source))
            categories.append(category or 'tweet_image')
        require('subtitles' not in categories and (len(categories) <= 1 or set(categories) == {'tweet_image'}),
                'X_MEDIA_COMBINATION_INVALID')
        require(made_with_ai is None or selected, 'INVALID_TOOL_ARGUMENTS')
        proposed = [text,list(digests.items())]
        if made_with_ai is not None:
            proposed.append(made_with_ai)
        intent_fingerprint = fingerprint(proposed)
        if intent:
            require(intent.get('fingerprint')==intent_fingerprint,'X_ATTEMPT_CONFLICT')
        stored_guard = (intent or {}).get('topic_guard')
        guard = _topic_guard(topic_guard,x.clock(),stored_guard) if topic_guard else stored_guard
        require(stored_guard is None or stored_guard == guard, 'X_TOPIC_GUARD_CONFLICT')
        if guard:
            # A production guard is for the actual proposed material, not a reusable search allowance.
            now = x.clock()
            require(now - POST_WINDOW_SECONDS <= _timestamp(guard['since']) < now, 'X_POST_WINDOW_INVALID')
            proposed_topic = _phrase(text)
            require(any(term in proposed_topic for term in (guard['topic'],*guard['aliases'])),
                    'X_TOPIC_NOT_IN_ORIGINAL_POST')
        if intent is None or (guard and not stored_guard) or (reuse and (intent or {}).get('reuse_uploads')!=reuse):
            row = intent or {'connection_id':cid,'binding_revision':binding,'fingerprint':intent_fingerprint}
            if legacy:
                row['media_keys']=selected
            if reuse:
                row['reuse_uploads']=reuse
            if guard:
                row['topic_guard']=guard
            atomic_write(path,row)
            intent = row
        if guard:
            duplicate = intent.get('topic_evidence')
            if duplicate is None:
                # Pin use of the allowance before the first read. On a lost
                # receipt, reopening cannot run a second search batch.
                intent['topic_evidence'] = {'state':'READ_FAILED','error':'X_TOPIC_RESULT_UNCONFIRMED'}
                atomic_write(path,intent)
                duplicate = _read_main_posts(x,cid,binding,guard['since'],guard=guard)
                intent['topic_evidence'] = {key:value for key,value in duplicate.items() if key!='posts'}
                atomic_write(path,intent)
            if duplicate['state']!='NO_MATCH':
                return result|{'state':'NOT_SUBMITTED','stage':'topic_guard','topic_check':duplicate}
        result['uploads']=[]
        for key, source in requested:
            row=uploads.get(key)
            try:
                if row is None and key in reuse:
                    row=_reuse_media(x,cid,binding,key,reuse[key],digests[key])
                elif row and (row['state']=='PROCESSING' or row.get('phase')=='FINALIZE_UNKNOWN'):
                    row=_receipt(x,cid,'upload',key,binding,poll_media=True,publication_media=True)
                elif row and row['state']=='UPLOADING' and not source:
                    row=resume(x,cid,key,binding,digests[key])
                elif row is None or row['state']=='UPLOADING':
                    if not source:
                        return result|{'state':'NOT_SUBMITTED','stage':'media','error':'X_ORIGINAL_MEDIA_PATH_REQUIRED',
                                       'upload_attempt_id':key}
                    row=x.upload(cid,key,source,binding_revision=binding,publication_media=True,
                                 expected_sha256=digests[key])
            except WCEError as error:
                return result|{'state':'MEDIA_UNCONFIRMED' if row else 'NOT_SUBMITTED','stage':'media',
                               'error':error.code,'upload_attempt_id':key} | _authorization_failure(x,error.code,cid)
            require(row.get('input', {}).get('sha256')==digests[key],'X_ATTEMPT_CONFLICT')
            result['uploads'].append(_safe(row))
            if row['state']!='SUCCEEDED':
                return result|{'state':'PLATFORM_REJECTED' if row['state']=='REJECTED' else row['state'],
                               'stage':'media','post_submission':'NOT_SUBMITTED'}
        try:
            row=x.create(cid,post_attempt,text,upload_attempt_ids=selected or None,binding_revision=binding,
                         made_with_ai=made_with_ai,production_post=True)
        except WCEError as error:
            return result|{'state':'NOT_SUBMITTED','stage':'post','error':error.code} | _authorization_failure(x,error.code,cid)
        if row['state']=='RESULT_UNKNOWN':
            return result|{'state':'RESULT_UNKNOWN','stage':'post','post':_safe(row)}
        return result|_finish(x,cid,post_attempt,binding,row)



def _start(x, schedules, cid, text, media, binding_revision, topic_guard=None):
    require(text.strip() or media,'INVALID_TOOL_ARGUMENTS')
    require(all((set(item)=={'path'} and Path(item['path']).is_absolute())
                or set(item)=={'attempt_id'} for item in media),'X_ORIGINAL_MEDIA_PATH_REQUIRED')
    sources=[item if 'path' in item else {} for item in media]
    digests=[_file_digest(item['path']) if 'path' in item else None for item in media]
    reuse={index:item['attempt_id'] for index,item in enumerate(media) if 'attempt_id' in item}
    if reuse:
        with locked(x.root/'connection.lock'):
            snapshot=x._load()
            account=x._connection(cid,snapshot,binding_revision=binding_revision,local=True)
            binding_revision=x._binding_revision(account)
            for index,key in reuse.items():
                digests[index]=_confirmed_media(x,cid,snapshot,account,key)['input']['sha256']
    request = 'x-production-'+fingerprint(['natural',cid,text,digests])[:32]
    new_uploads={digest for index,digest in enumerate(digests) if index not in reuse}
    current = x.root/('production-current-'+fingerprint(cid)+'.json')
    with locked(current.with_suffix('.lock')):
        account=x._connection(cid,binding_revision=binding_revision)
        binding=x._binding_revision(account)
        saved=read_metadata(current)
        originals=list(dict.fromkeys(([saved['production_id']] if saved else [])
                                     + (saved or {}).get('isolated_media',[])))
        isolated=[]
        for previous in originals:
            if previous==request:
                continue
            pending=_pending_original(x,cid,account,previous,new_uploads)
            if pending is not None:
                if pending.get('recovery')!='MEDIA_ISOLATED':
                    return {'state':'ORIGINAL_REQUEST_PENDING','connection_id':cid,
                            'production_id':previous,'post_attempt_id':previous+'-post'}|pending
                isolated.append(previous)
        if _receipt(x,cid,'post',request+'-post',binding)['state']=='NOT_FOUND':
            x_spending.require_enabled(x,account)
            from .x_cost_policy import post_choice, require_cost
            require_cost(x,account,post_choice(text))
            require_cost(x,account,'original_read')
            if (saved or {}).get('production_id')!=request:
                if new_uploads:require_cost(x,account,'media_upload')
                if topic_guard:require_cost(x,account,'preflight')
        # Keep prior unknown media originals addressable after admitting a
        # distinct draft. Unknown post submissions never release the slot.
        atomic_write(current,{'production_id':request,'isolated_media':isolated},maximum=None)
        return _run(x,schedules,cid,request,'publish',text,sources,binding,starting=True,starting_digests=digests,
                    starting_reuse=reuse,topic_guard=topic_guard)


def execute(x, schedules, connection_id, action, production_id=None, text=None, media=None, binding_revision=None,
            post_attempt_id=None, upload_attempt_id=None, prior_submission=None, since=None, cursor=None,
            topic_guard=None, made_with_ai=None, known_post_id=None):
    try:
        require(known_post_id is None or action=='verify', 'INVALID_TOOL_ARGUMENTS')
        if action in ('recent_posts','check_topic'):
            require(cursor is None, x_spending.BLOCKED)
            return local_posts(x, connection_id, binding_revision, since, topic_guard)
        if action=='start':
            return _start(x,schedules,connection_id,text,media or [],binding_revision,topic_guard)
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
                    post_attempt=post_attempt_id,upload_attempt=upload_attempt_id,prior_submission=prior_submission,
                    topic_guard=topic_guard,made_with_ai=made_with_ai,known_post_id=known_post_id)
    except WCEError as error:
        identity = {'production_id':production_id} if production_id else {}
        if post_attempt_id:
            identity['post_attempt_id'] = post_attempt_id
        recovery = _authorization_failure(x,error.code,connection_id)
        return {'state':'LOCAL_BLOCKED','connection_id':connection_id,'error':error.code}|identity|recovery|(
            {'stage':'authorization'} if recovery else {})
