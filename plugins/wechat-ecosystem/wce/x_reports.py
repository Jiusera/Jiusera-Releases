"""Daily and weekly reporting from this account's persisted publications."""
from datetime import date, datetime, timedelta
from math import isfinite
import os
from pathlib import Path
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .contracts import WCEError
from .own_account_metadata import read_metadata
from .own_connection_policy import locked
from .x_api import identifier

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


def _today_post_receipts(platform, snapshot, accounts, start, now):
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
                if not isinstance(receipt, dict):
                    raise WCEError('X_RECEIPT_UNAVAILABLE')
                if receipt.get('kind') not in ('post', 'article-publish'):
                    continue
                cid = receipt.get('connection_id')
                if not isinstance(cid, str):
                    cid = None
                    raise WCEError('X_ATTEMPT_MISMATCH')
                account = accounts.get(cid)
                if not account or platform._receipt_scope(snapshot, cid, receipt) != account['credential_scope']:
                    continue
                attempt, kind = receipt.get('attempt_id'), receipt['kind']
                if platform._attempt_path(cid, kind, attempt) != Path(entry.path):
                    raise WCEError('X_ATTEMPT_MISMATCH')
                state = receipt.get('state')
                stamp = receipt.get('created_at')
                if type(stamp) not in (int, float) or not isfinite(stamp):
                    raise WCEError('X_RECEIPT_UNAVAILABLE')
                if receipt.get('native_readback') == 'MISMATCH':
                    state = 'RESULT_UNKNOWN'
                if state != 'SUCCEEDED':
                    if kind == 'post' and (state == 'RESULT_UNKNOWN' or (state == 'REJECTED' and start <= stamp <= now)):
                        pending[cid][attempt] = {'attempt_id': attempt, 'state': state, 'recorded_at': stamp}
                    continue
                post_id = identifier(receipt['result']['post_id'])
                actual = receipt.get('actual')
                saved = actual.get('data') if isinstance(actual, dict) and not actual.get('errors') else None
                verified = None
                if receipt.get('readback_state') == 'MATCHED' and isinstance(saved, dict):
                    if saved.get('author_id') not in (None, account['profile']['id']) or saved.get('id') != post_id:
                        raise WCEError('X_ATTEMPT_MISMATCH')
                    if saved.get('author_id') == account['profile']['id']:
                        metadata = platform._home_overview_metadata(saved)
                        verified = platform._home_overview_time(metadata)
                evidence = (verified is None, verified if verified is not None else stamp)
                posts[cid][post_id] = min(evidence, posts[cid].get(post_id, evidence))
                # A later verified receipt supersedes an older scheduling projection for this original.
                pending[cid].setdefault(attempt, None)
            except (WCEError, OSError, ValueError, TypeError, KeyError, OverflowError):
                partial.update([cid] if cid in accounts else accounts)
    return posts, pending, partial


def today_operations(platform):
    """Current-account, local-only operation summary, including incomplete records."""
    from .x_platform import _BOUND_LOCAL
    from .x_production import local_media_attempts
    zone = ZoneInfo('Asia/Shanghai')
    checked = platform.clock()
    day = datetime.fromtimestamp(checked, zone).date()
    start = datetime.combine(day, datetime.min.time(), zone).timestamp()
    snapshot = platform._load()
    accounts = {cid: account for cid, account in snapshot['connections'].items()
                if account['state'] in _BOUND_LOCAL}
    result = {'state': 'OBSERVED', 'timezone': zone.key, 'date': day.isoformat(), 'accounts': []}
    if not accounts:
        return result
    posts, attempts, partial = _today_post_receipts(platform, snapshot, accounts, start, checked)
    priorities = {'RESULT_UNKNOWN': 0, 'MEDIA_RESULT_UNKNOWN': 0, 'SCHEDULE_UNKNOWN': 0,
                  'SCHEDULE_PENDING': 1, 'MEDIA_PROCESSING': 2, 'MEDIA_UPLOADING': 2, 'SCHEDULE_RUNNING': 2,
                  'MEDIA_EXPIRED': 3, 'REJECTED': 3, 'SCHEDULE_FAILED': 3}
    for cid, account in accounts.items():
        schedule_state, next_run, scheduled = _today_schedule(platform.schedules, account, checked)
        original = {key: dict(row) if row else None for key, row in attempts[cid].items()}
        pending_unavailable = cid in partial or schedule_state == 'UNAVAILABLE'
        try:
            media = local_media_attempts(platform, cid, snapshot, account)
        except (WCEError, OSError, KeyError, TypeError, ValueError):
            media = []
            pending_unavailable = True
        for item in [*media, *scheduled]:
            key = item.get('attempt_id', '')
            original.setdefault(key, item)
        pending = sorted((item for item in original.values() if item and item['state'] in priorities),
                         key=lambda item: (priorities[item['state']], -item.get('recorded_at', 0), item.get('attempt_id', '')))
        result['accounts'].append({'connection_id': cid, 'binding_revision': platform._binding_revision(account),
            'posted': sum(start <= stamp <= checked for _, stamp in posts[cid].values()),
            'receipt_state': 'PARTIAL' if cid in partial else 'OBSERVED',
            'schedule_state': schedule_state, 'next_run_at': next_run,
            'pending_state': 'PARTIAL' if pending_unavailable else 'OBSERVED', 'pending': pending})
    # Local stores commit atomically. Read without the exclusive publishing lock,
    # then discard rows whose binding changed before this snapshot was returned.
    current = platform._load()['connections']
    result['accounts'] = [row for row in result['accounts']
        if (live := current.get(row['connection_id'])) and live['state'] in _BOUND_LOCAL
        and live['state'] == accounts[row['connection_id']]['state']
        and platform._binding_revision(live) == row['binding_revision']]
    return result
