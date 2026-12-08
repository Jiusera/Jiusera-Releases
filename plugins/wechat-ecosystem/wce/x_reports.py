"""Daily and weekly reporting from this account's persisted publications."""
from datetime import date, datetime, timedelta
from math import isfinite
import os
from pathlib import Path
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .contracts import WCEError
from .own_account_metadata import read_metadata
from .own_connection_policy import atomic_write, locked, read_optional
from .x_api import identifier
from .x_discovery import require

TOOL = 'own.x.report'


def report(platform,cid,period,through_date=None,timezone_name='Asia/Shanghai',*,report_media=False,binding_revision=None):
    try:
        zone=ZoneInfo(timezone_name)
        now=datetime.fromtimestamp(platform.clock(),zone)
        through=date.fromisoformat(through_date) if through_date else now.date()-timedelta(days=1)
        if through >= now.date():
            raise WCEError('X_REPORT_PERIOD_NOT_COMPLETE')
        start=through-timedelta(days=6 if period=='weekly' else 0)
        from_time=datetime.combine(start,datetime.min.time(),zone).timestamp()
        to_time=datetime.combine(through+timedelta(days=1),datetime.min.time(),zone).timestamp()
    except (ValueError,OverflowError,ZoneInfoNotFoundError):
        raise WCEError('X_REPORT_PERIOD_INVALID') from None
    with locked(platform.root/'connection.lock'):
        snapshot=platform._load()
        account=platform._connection(cid,snapshot,local=True,binding_revision=binding_revision)
        rows=platform._home_post_items(snapshot,{cid:account},overview_metadata=True)
        feed=platform._bound_home_feed(cid,platform._binding_revision(account))
        cached, duplicate_ids = {}, set()
        entries = feed.get('items') if isinstance(feed, dict) else None
        for item in entries if isinstance(entries, list) else []:
            if not isinstance(item, dict):
                continue
            try:
                post_id = identifier(item.get('id'))
            except WCEError:
                continue
            if post_id in cached:
                duplicate_ids.add(post_id)
            cached[post_id] = item
        owner = account['profile']['id']
        cached = {pid:item for pid,item in cached.items() if pid not in duplicate_ids
                  and ('author_id' not in item or item['author_id'] == owner)
                  and item.get('post_kind') in ('original','quoted')}
        used_cache = False
        shown=[]
        receipt_ids = {row['id'] for row in rows}
        for raw in rows:
            item={k:raw[k] for k in ('id','recorded_at','created_at','readback_matched','public_metrics') if k in raw}
            known=cached.get(item['id'])
            if known:
                # Before author was stored, only an exact successful local receipt can
                # establish ownership of a cached ID in this connection's current feed.
                details = platform._home_overview_metadata(known)
                if 'created_at' in details:
                    item.setdefault('created_at', details['created_at'])
                metrics = details.get('public_metrics', {}) | item.get('public_metrics', {})
                if metrics:
                    item['public_metrics'] = metrics
            stamp=platform._home_overview_time(item) if 'created_at' in item else item['recorded_at']
            if stamp is not None and from_time<=stamp<to_time:
                used_cache |= bool(known and details)
                item['date_basis']='X_POST_CREATED_AT' if 'created_at' in item else 'LOCAL_PUBLICATION_RECEIPT'
                if report_media and item.get('readback_matched'):
                    item['video_keys']=[m['media_key'] for m in raw.get('display_media',[])
                                        if m.get('type') in ('video','animated_gif') and 'media_key' in m]
                item['text']=raw['text'][:500]
                item['url']='https://x.com/'+account['profile']['username']+'/status/'+item['id']
                shown.append(item)
        for post_id, known in cached.items():
            if post_id in receipt_ids or known.get('author_id') != owner:
                continue
            details = platform._home_overview_metadata(known)
            stamp = platform._home_overview_time(details)
            if stamp is not None and from_time <= stamp < to_time:
                used_cache = True
                shown.append(details | {'id':post_id,'date_basis':'CACHED_X_POST_CREATED_AT',
                    'text':str(known.get('text') or '')[:500],
                    'url':'https://x.com/'+account['profile']['username']+'/status/'+post_id})
    shown.sort(key=lambda item:platform._home_overview_time(item) or item.get('recorded_at',0),reverse=True)
    totals={}
    for row in shown:
        for metric,amount in row.get('public_metrics',{}).items():
            current=totals.setdefault(metric,{'known_total':0,'posts_with_metric':0})
            current['known_total']+=amount
            current['posts_with_metric']+=1
    cached_main = sum(item['date_basis']=='CACHED_X_POST_CREATED_AT' for item in shown)
    return {'state':'OBSERVED','connection_id':cid,'period':period,'start_date':start.isoformat(),
            'through_date':through.isoformat(),'timezone':timezone_name,
            'coverage':'LOCAL_RECEIPTS_AND_CACHED_MAIN_POSTS' if cached_main else 'LOCAL_RECEIPTS_ONLY',
            'scan_outgoing_replies':False,'scan_related_users':False,'x_api_calls':0,
            'posts':shown,'metrics':totals,'receipt_inventory_limit':96,
            'cached_metrics_observed_at':feed.get('observed_at') if used_cache else None}


def _today_schedule(schedules, account, now):
    if schedules is None:
        return 'UNAVAILABLE', None, []
    from .x_schedule import slots
    try:
        value = schedules.read(account['connection_id'])
        observed = value.get('observed') or {}
        if observed.get('binding_marker') != account.get('removal_marker'):
            return 'UNCONFIRMED', None, []
        pending = []
        if value['pending']:
            pending.append({'state': 'SCHEDULE_PENDING'})
        run = value.get('last_run') or {}
        if run.get('state') in ('RUNNING', 'UNKNOWN', 'FAILED'):
            key = run.get('post_attempt_id')
            if re.fullmatch(r'x-scheduled-[a-f0-9]{32}-post', key or ''):
                pending.append({'state': 'SCHEDULE_' + run['state'], 'attempt_id': key,
                                'upload_attempt_id': key.removesuffix('-post') + '-media'})
        active = [task for task in value['tasks'] if task['status'] == 'ACTIVE']
        if account['state'] == 'AUTHORIZATION_INVALID' or value['pending']:
            return 'UNCONFIRMED', None, pending
        if not active:
            return ('UNCONFIRMED' if value['config'] and observed.get('status') != 'PAUSED'
                    else 'NONE'), None, pending
        if (observed.get('status') not in ('ACTIVE', 'NO_CHANGE') or
                not value['applied_config'] or sorted(task['slot'] for task in active) != slots(value['applied_config'])):
            return 'UNCONFIRMED', None, pending
        times = []
        for task in active:
            moment = datetime.fromisoformat(task['next_run_at']) if task.get('next_run_at') else None
            if moment is None or moment.tzinfo is None or moment.timestamp() <= now:
                return 'UNCONFIRMED', None, pending
            times.append(moment.timestamp())
        return 'OBSERVED', min(times), pending
    except (WCEError, OSError, ValueError, TypeError, KeyError, OverflowError):
        return 'UNAVAILABLE', None, []


_OPERATIONS_ZONE = ZoneInfo('Asia/Shanghai')
_PUBLISH_KINDS = ('post', 'article-publish')
_PRIORITIES = {'RESULT_UNKNOWN': 0, 'MEDIA_RESULT_UNKNOWN': 0, 'SCHEDULE_UNKNOWN': 0,
               'SCHEDULE_PENDING': 1, 'MEDIA_PROCESSING': 2, 'MEDIA_UPLOADING': 2,
               'SCHEDULE_RUNNING': 2, 'MEDIA_EXPIRED': 3, 'REJECTED': 3, 'SCHEDULE_FAILED': 3}


def _day_range(checked, selected):
    today = datetime.fromtimestamp(checked, _OPERATIONS_ZONE).date()
    try:
        day = today if selected in (None, 'TODAY') else date.fromisoformat(selected)
        if selected not in (None, 'TODAY') and selected != day.isoformat():
            raise ValueError
    except (TypeError, ValueError):
        raise WCEError('X_OPERATIONS_DATE_INVALID') from None
    require(day <= today, 'X_OPERATIONS_DATE_FUTURE')
    start = datetime.combine(day, datetime.min.time(), _OPERATIONS_ZONE).timestamp()
    tomorrow = datetime.combine(day + timedelta(days=1), datetime.min.time(), _OPERATIONS_ZONE).timestamp()
    return day, today, start, min(checked, tomorrow - 0.000001)


def _post_evidence(platform, account, receipt):
    result = receipt.get('result')
    copied = result.get('post_id') if isinstance(result, dict) else None
    candidate = copied or receipt.get('reconciled_post_id')
    post_id = identifier(candidate) if candidate is not None else None
    actual = receipt.get('actual')
    saved = actual.get('data') if isinstance(actual, dict) and not actual.get('errors') else None
    verified = None
    matched = False
    if receipt.get('readback_state') == 'MATCHED' and post_id:
        if isinstance(saved, dict):
            if saved.get('id') != post_id or saved.get('author_id') not in (None, account['profile']['id']):
                raise WCEError('X_ATTEMPT_MISMATCH')
            if saved.get('author_id') == account['profile']['id']:
                matched = receipt.get('native_readback') not in ('MISMATCH', 'UNCONFIRMED')
                if matched:
                    verified = platform._home_overview_time(platform._home_overview_metadata(saved))
        elif receipt['kind']=='article-publish':
            checks=receipt.get('readback_checks')
            keys={'post_id','author','article_id','title','cover','media_entities_order','body_content'}
            matched=isinstance(checks,dict) and keys<=checks.keys() and all(checks[k] is True for k in keys)
    return post_id, matched, verified


def _operations_row(platform, account, receipt, current_app):
    post_id, matched, verified = _post_evidence(platform,account,receipt)
    recorded = receipt.get('created_at')
    if type(recorded) not in (int,float) or not isfinite(recorded):
        raise WCEError('X_RECEIPT_UNAVAILABLE')
    state = receipt.get('state')
    kind = receipt['kind']
    if state=='SUCCEEDED' and not post_id:
        raise WCEError('X_RECEIPT_UNAVAILABLE')
    if receipt.get('native_readback')=='MISMATCH':
        state='RESULT_UNKNOWN'
    check = receipt.get('operations_readback')
    native=receipt.get('native_readback')
    if (not isinstance(check,dict) or check.get('post_id')!=post_id
            or check.get('application_scope')!=receipt.get('application_scope')
            or (not matched and check.get('state')=='MATCHED')):
        # A later original readback may invalidate the previous positive result
        # without replacing its stored proof or recording a new timestamp.
        check = {}
    if matched:
        status='MATCHED'
    else:
        status=check.get('state') or {'MISMATCH':'MISMATCH','UNCONFIRMED':'PARTIAL'}.get(native) or {
            'MISMATCH':'MISMATCH','INCOMPLETE':'PARTIAL','UNAVAILABLE':'UNAVAILABLE'}.get(
                receipt.get('readback_state'),'PENDING')
    recon=receipt.get('known_post_reconciliation')
    checked_at=check.get('checked_at')
    if matched and isinstance(recon,dict) and (checked_at is None or check.get('state')!='MATCHED'):
        checked_at=recon.get('at')
    if type(checked_at) not in (int,float) or not isfinite(checked_at) or checked_at<=0:
        checked_at=None
    reason=None if matched else check.get('reason')
    if not current_app and not matched:
        if status=='PENDING':
            status='UNAVAILABLE'
        reason='ORIGINAL_APP'
    elif not post_id and state!='REJECTED':
        status, reason='UNAVAILABLE','NO_POST_ID'
    content=receipt.get('input')
    excerpt=content.get('text') if isinstance(content,dict) else None
    return {'kind':kind,'attempt_id':receipt['attempt_id'],'state':state,'recorded_at':recorded,
            'published_at':verified,'post_id':post_id,'text':excerpt[:180] if isinstance(excerpt,str) else '',
            'readback_state':status,'readback_reason':reason,'checked_at':checked_at,
            'can_verify':bool(current_app and post_id and status!='MATCHED' and state!='REJECTED'
                and reason not in ('ID_CONFLICT','INSUFFICIENT_EVIDENCE','RESULT_UNKNOWN')
                and (kind=='post' or (state=='SUCCEEDED' and receipt.get('draft_attempt_id'))))}


def _today_post_receipts(platform, snapshot, accounts, start, now, *, dated):
    posts = {cid: {} for cid in accounts}
    pending = {cid: {} for cid in accounts}
    partial = set()
    # The six-card/96-receipt overview is a sample across accounts. A day total
    # and an unresolved original cannot be derived from that sample.
    with os.scandir(platform.root) as entries:
        for entry in entries:
            if not re.fullmatch(r'[a-f0-9]{64}\.json', entry.name):
                continue
            cid = None
            try:
                receipt = read_metadata(Path(entry.path))
                if receipt is None:
                    continue
                if not isinstance(receipt,dict):
                    raise WCEError('X_RECEIPT_UNAVAILABLE')
                kind=receipt.get('kind')
                if kind not in _PUBLISH_KINDS and not (dated and kind=='upload'):
                    continue
                cid=receipt.get('connection_id')
                if not isinstance(cid,str):
                    cid=None
                    raise WCEError('X_ATTEMPT_MISMATCH')
                account=accounts.get(cid)
                if not account or cid!='x-'+account['profile']['id']:
                    continue
                current_app=platform._receipt_scope(snapshot,cid,receipt)==account['credential_scope']
                if not current_app and not dated:
                    continue
                attempt=receipt.get('attempt_id')
                if platform._attempt_path(cid,kind,attempt)!=Path(entry.path):
                    raise WCEError('X_ATTEMPT_MISMATCH')
                if kind=='upload':
                    state='MEDIA_'+str(receipt.get('state'))
                    when=receipt.get('created_at')
                    if (state in _PRIORITIES and type(when) in (int,float) and isfinite(when)
                            and start<=when<=now):
                        pending[cid][attempt]={'state':state,'attempt_id':attempt,'upload_attempt_id':attempt,
                                               'kind':kind,'recorded_at':when,'readback_state':'UNAVAILABLE',
                                               'readback_reason':'NO_POST_ID'}
                    continue
                row=_operations_row(platform,account,receipt,current_app)
                state, stamp=row['state'],row['recorded_at']
                if state!='SUCCEEDED':
                    if ((kind=='post' or dated) and state in ('RESULT_UNKNOWN','REJECTED')
                            and (start<=stamp<=now or (not dated and state=='RESULT_UNKNOWN'))):
                        pending[cid][attempt]=row
                    continue
                moment=row['published_at'] if row['published_at'] is not None else stamp
                priority=(row['published_at'] is None,row['readback_state']!='MATCHED',moment,attempt)
                before=posts[cid].get(row['post_id'])
                if before is None or priority<before[0]:
                    posts[cid][row['post_id']]=(priority,row)
                # A later verified receipt supersedes an older scheduling projection for this original.
                pending[cid].setdefault(attempt,None)
            except (WCEError,OSError,ValueError,TypeError,KeyError,OverflowError):
                partial.update([cid] if cid in accounts else accounts)
    return posts,pending,partial


def _account_home_schedule(platform, snapshot, account):
    if platform.schedules is None:
        return None
    cid = account['connection_id']
    try:
        schedule = platform.schedules.read(cid)
    except (WCEError, OSError, ValueError, TypeError, KeyError):
        return None
    run = schedule.get('last_run') or {}
    key = run.get('post_attempt_id')
    if run.get('state') in ('RUNNING', 'UNKNOWN', 'FAILED') and re.fullmatch(r'x-scheduled-[a-f0-9]{32}-post', key or ''):
        try:
            _, post = platform._receipt(cid, 'post', key)
            if (post and platform._receipt_scope(snapshot, cid, post) == account['credential_scope']
                    and post['state'] == 'SUCCEEDED' and post.get('native_readback') != 'MISMATCH'):
                identifier(post['result']['post_id'])
                # Keep the stored schedule record intact. A confirmed post receipt
                # supersedes the older unresolved scheduling projection here only.
                schedule['last_run'] = None
        except (WCEError, OSError, ValueError, TypeError, KeyError):
            pass
    return schedule


def account_home_operations(platform, cid, binding_revision, after_receipt_revision, after_receipt_date):
    """Seven Beijing calendar days and open work, from local receipts only."""
    from .x_production import local_media_attempts
    zone = _OPERATIONS_ZONE
    checked = platform.clock()
    today = datetime.fromtimestamp(checked, zone).date()
    start = today - timedelta(days=6)
    snapshot = platform._load()
    account = platform._connection(cid, snapshot, local=True, binding_revision=binding_revision)
    # Receipt writers replace files atomically. Check the parent generation
    # before reading so a concurrent replacement triggers another read.
    revision = str(platform.root.stat().st_mtime_ns)
    schedule = _account_home_schedule(platform, snapshot, account)
    target = {'connection_id': cid, 'binding_revision': binding_revision, 'schedule': schedule,
              'receipt_revision': revision, 'receipt_date': today.isoformat()}
    if after_receipt_revision == revision and after_receipt_date == today.isoformat():
        platform._connection(cid, local=True, binding_revision=binding_revision)
        return {'state': 'UNCHANGED', **target, 'observed_at': checked}

    posts, pending, partial = _today_post_receipts(platform, snapshot, {cid: account}, float('-inf'), checked, dated=False)
    counts = {start + timedelta(days=offset): 0 for offset in range(7)}
    from_time = datetime.combine(start, datetime.min.time(), zone).timestamp()
    for _, row in posts[cid].values():
        stamp = row['published_at'] if row['published_at'] is not None else row['recorded_at']
        if from_time <= stamp <= checked:
            counts[datetime.fromtimestamp(stamp, zone).date()] += 1
    history = {'state': 'PARTIAL' if cid in partial else 'OBSERVED', 'timezone': zone.key,
               'observed_at': checked, 'days': [] if cid in partial else [
                   {'date': day.isoformat(), 'posted': count} for day, count in counts.items()]}
    attempts = {key: item for key, item in pending[cid].items()}
    pending_partial = cid in partial
    try:
        for item in local_media_attempts(platform, cid, snapshot, account):
            attempts.setdefault(item['attempt_id'], item)
    except (WCEError, OSError, KeyError, TypeError, ValueError):
        pending_partial = True
    platform._connection(cid, local=True, binding_revision=binding_revision)
    return {'state': 'OBSERVED', **target, 'history': history,
            'pending_state': 'PARTIAL' if pending_partial else 'OBSERVED',
            'attempts': sorted((row for row in attempts.values() if row),
                               key=lambda row: (-row['recorded_at'], row['attempt_id']))}


def today_operations(platform, date_value=None):
    """Current or historical local operations. Historic schedules need saved evidence."""
    from .x_platform import _BOUND_LOCAL
    from .x_production import local_media_attempts
    checked=platform.clock()
    day,today,start,end=_day_range(checked,date_value)
    dated=date_value is not None
    snapshot=platform._load()
    accounts={cid:account for cid,account in snapshot['connections'].items()
              if account['state'] in _BOUND_LOCAL}
    result={'state':'OBSERVED','timezone':_OPERATIONS_ZONE.key,'date':day.isoformat(),
            'today':today.isoformat(),'accounts':[]}
    if not accounts:
        return result
    posts,attempts,partial=_today_post_receipts(platform,snapshot,accounts,start,end,dated=dated)
    for cid,account in accounts.items():
        schedule_state,next_run,scheduled=(_today_schedule(platform.schedules,account,checked) if day==today
                                            else ('HISTORICAL_UNAVAILABLE',None,[]))
        original=attempts[cid]
        pending_unavailable=cid in partial or schedule_state=='UNAVAILABLE'
        try:
            media=local_media_attempts(platform,cid,snapshot,account)
            if dated:
                media=[item for item in media if start<=item['recorded_at']<=end]
                for item in media:
                    for key in item['upload_attempt_ids']:
                        if (entry:=original.get(key)) and entry.get('kind')=='upload':
                            del original[key]
        except (WCEError,OSError,KeyError,TypeError,ValueError):
            media=[]
            pending_unavailable=True
        for item in [*media,*scheduled]:
            key=item.get('attempt_id','')
            original.setdefault(key,item)
        pending=sorted((item for item in original.values() if item and item['state'] in _PRIORITIES),
                       key=lambda item:(_PRIORITIES[item['state']],-item.get('recorded_at',0),item.get('attempt_id','')))
        items=[row for (_,_,moment,_),row in posts[cid].values() if start<=moment<=end]
        items.sort(key=lambda row:row['published_at'] or row['recorded_at'],reverse=True)
        result['accounts'].append({'connection_id':cid,'binding_revision':platform._binding_revision(account),
            'posted':len(items),'posts':items,'receipt_state':'PARTIAL' if cid in partial else 'OBSERVED',
            'schedule_state':schedule_state,'next_run_at':next_run,
            'pending_state':'PARTIAL' if pending_unavailable else 'OBSERVED','pending':pending})
    # Local stores commit atomically. Avoid waiting on a publication or paid
    # read; discard rows whose binding changed before returning the snapshot.
    current=platform._load()['connections']
    result['accounts']=[row for row in result['accounts']
        if (live:=current.get(row['connection_id'])) and live['state'] in _BOUND_LOCAL
        and live['state']==accounts[row['connection_id']]['state']
        and platform._binding_revision(live)==row['binding_revision']]
    return result


_OPERATION_ERRORS = {
    'X_HTTP_401':'AUTHORIZATION', 'X_HTTP_403':'PERMISSION', 'X_HTTP_402':'CREDITS',
    'X_HTTP_429':'RATE_LIMITED', 'X_HTTP_404':'NOT_FOUND',
    'X_REAUTHORIZATION_REQUIRED':'AUTHORIZATION','X_REFRESH_RESULT_UNKNOWN':'AUTHORIZATION',
    'X_PAYER_AUTHORIZATION_REQUIRED':'ORIGINAL_APP','X_PAYER_SELECTION_REQUIRED':'ORIGINAL_APP',
    'X_ORIGINAL_APPLICATION_UNAVAILABLE':'ORIGINAL_APP','X_DESKTOP_APP_AMBIGUOUS':'ORIGINAL_APP',
    'X_PUBLICATION_SPEND_DISABLED':'COST_DISABLED','X_COST_OPTION_DISABLED':'COST_DISABLED',
    'X_READ_PERMISSION_DENIED':'PERMISSION','X_READ_AUTHORIZATION_REQUIRED':'AUTHORIZATION',
}


def _verify_article(platform,snapshot,account,path,receipt,post_id):
    from . import x_articles,x_spending
    from .x_cost_policy import require_cost
    _,draft=platform._receipt(receipt['connection_id'],'article-draft',receipt['draft_attempt_id'])
    require(draft and draft.get('state')=='SUCCEEDED' and draft.get('result',{}).get('article_id')==receipt.get('article_id')
            and isinstance(draft.get('media'),dict) and {'cover','body'}<=draft['media'].keys()
            and isinstance(draft.get('request'),dict) and isinstance(draft['request'].get('content_state'),dict)
            and isinstance(draft.get('input'),dict) and isinstance(draft['input'].get('title'),str)
            and platform._receipt_scope(snapshot,receipt['connection_id'],draft)==account['credential_scope'],
            'X_OPERATIONS_INSUFFICIENT_EVIDENCE')
    x_spending.require_enabled(platform,account)
    require_cost(platform,account,'original_read')
    token=platform._access(snapshot,receipt['connection_id'],receipt,publishing=True)
    with x_spending.request(platform.api,'post_readback',post_id):
        response=platform.api.article_post(token,post_id)
    proof=x_articles.check_readback(draft,receipt,account['profile'],response)
    if proof['readback_state']=='MATCHED':
        receipt=receipt|proof
        atomic_write(path,receipt,maximum=None)
    return receipt,proof['readback_state']


def verify_operations_post(platform,date_value,connection_id,binding_revision,kind,attempt_id,request_id):
    """Read one exact original. This route cannot supply a new X ID or use a timeline."""
    from .x_cost_policy import _receipt_path
    with locked(platform.root/'connection.lock'):
        snapshot=platform._load()
        account=platform._connection(connection_id,snapshot,binding_revision=binding_revision,local=True)
        require(kind in _PUBLISH_KINDS and connection_id=='x-'+account['profile']['id'],'X_ATTEMPT_MISMATCH')
        platform._native_attempt_owner(snapshot,connection_id,kind,attempt_id)
        path,receipt=platform._receipt(connection_id,kind,attempt_id)
        require(receipt is not None,'X_ATTEMPT_MISMATCH')
        day,_,start,end=_day_range(platform.clock(),date_value)
        require(platform._receipt_scope(snapshot,connection_id,receipt)==account['credential_scope'],
                'X_ORIGINAL_APPLICATION_UNAVAILABLE')
        identity={'connection_id':connection_id,'binding_revision':binding_revision,'date':day.isoformat(),
                  'attempt_id':attempt_id,'kind':kind}
        cached=_receipt_path(platform,account,'operations:'+kind+':'+attempt_id,request_id)
        previous=read_optional(cached)
        if previous is not None:
            require(all(previous.get(key)==value for key,value in identity.items()),'X_COST_REQUEST_INVALID')
            return previous
        local=_operations_row(platform,account,receipt,True)
        when=local['published_at'] if local['published_at'] is not None else local['recorded_at']
        require(start<=when<=end,'X_OPERATIONS_DATE_CHANGED')
        if not local['can_verify']:
            return identity|{'state':local['readback_state'],'reason':local['readback_reason'],
                             'checked_at':local['checked_at']}
        post_id=local['post_id']
        started=identity|{'state':'UNAVAILABLE','reason':'RESULT_UNKNOWN','checked_at':platform.clock()}
        atomic_write(cached,started)
        evidence_scope={'post_id':post_id,'binding_revision':binding_revision,
                        'application_scope':receipt.get('application_scope')}
        atomic_write(path,receipt|{'operations_readback':evidence_scope|{
            key:started[key] for key in ('state','reason','checked_at')}},maximum=None)
        try:
            if kind=='post':
                observed=platform._known_post_readback(snapshot,account,path,receipt,post_id,operations=True)
                outcome=observed.get('readback_state')
                if outcome=='MATCHED':
                    receipt=observed
            else:
                receipt,outcome=_verify_article(platform,snapshot,account,path,receipt,post_id)
            state={'MATCHED':'MATCHED','MISMATCH':'MISMATCH','INCOMPLETE':'PARTIAL',
                   'INSUFFICIENT_EVIDENCE':'UNAVAILABLE','POST_ID_CONFLICT':'UNAVAILABLE'}.get(outcome,'UNAVAILABLE')
            reason={'INSUFFICIENT_EVIDENCE':'INSUFFICIENT_EVIDENCE','POST_ID_CONFLICT':'ID_CONFLICT'}.get(outcome)
        except (WCEError,OSError,KeyError,TypeError,ValueError) as error:
            code=getattr(error,'code',None)
            state='UNAVAILABLE'
            reason=_OPERATION_ERRORS.get(code,
                'INSUFFICIENT_EVIDENCE' if code=='X_OPERATIONS_INSUFFICIENT_EVIDENCE' else 'READ_FAILED')
        detail={'state':state,'reason':reason,'checked_at':platform.clock()}
        atomic_write(path,receipt|{'operations_readback':detail|evidence_scope},maximum=None)
        answer=identity|detail
        atomic_write(cached,answer)
        return answer
