"""Seven complete days for one X binding, with explicit source boundaries."""
from collections import Counter
from datetime import datetime, timedelta, timezone

from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_optional
from .x_cost_policy import _authorized_access, _file, settings
from .x_operations import ANALYTICS_METRICS, MEDIA_METRICS, MEDIA_KEY
from .x_reports import report
from . import x_spending
import re

EXPOSURE = {'impressions', 'media_views'}
REPORTS = {'post': ('/2/tweets/analytics', 'ids', 'analytics.fields', 'id', ANALYTICS_METRICS),
           'media': ('/2/media/analytics', 'media_keys', 'media_analytics.fields', 'media_key', MEDIA_METRICS)}


def _day(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).date()


def add_follower_sample(history, stamp, count):
    today=_day(stamp)
    return [row for row in history if today-timedelta(days=7)<=_day(row['at'])<today]+[{'at':stamp,'count':count}]


def _sample_changes(history, dates):
    # Difference between observed snapshots on adjacent UTC dates, not an event series.
    samples={_day(row['at']).isoformat():row for row in history}
    values={}
    for day in dates:
        current=samples.get(day.isoformat())
        previous=samples.get((day-timedelta(days=1)).isoformat())
        if current and previous:
            values[day.isoformat()]={'value':current['count']-previous['count'],
                                     'from_at':previous['at'],'to_at':current['at']}
    return values


def _local_daily(platform, rows, dates):
    output={date.isoformat():{'posts':0,'metrics':{}} for date in dates}
    for item in rows:
        stamp=platform._home_overview_time(item) if 'created_at' in item else item.get('recorded_at')
        if stamp is None or _day(stamp).isoformat() not in output:
            continue
        day=output[_day(stamp).isoformat()]
        day['posts']+=1
        for key,value in item.get('public_metrics',{}).items():
            cell=day['metrics'].setdefault(key,{'value':0,'contributors':0})
            cell['value']+=value
            cell['contributors']+=1
    return output


def _add_buckets(raw, requested, key, fields, dates, daily):
    if not isinstance(raw,dict) or not isinstance(raw.get('data'),list):
        return False
    partial=bool(raw.get('errors'))
    identities=Counter(row[key] for row in raw['data'] if isinstance(row,dict) and isinstance(row.get(key),str))
    seen=set()
    for row in raw['data']:
        identity=row.get(key) if isinstance(row,dict) else None
        if not isinstance(identity,str) or identity not in requested or identities[identity]!=1:
            partial=True
            continue
        seen.add(identity)
        buckets=row.get('timestamped_metrics')
        if not isinstance(buckets,list):
            partial=True
            continue
        own={}
        duplicates=set()
        for bucket in buckets:
            try:
                moment=datetime.fromisoformat(bucket['timestamp'].replace('Z','+00:00'))
                if moment.tzinfo is None or moment.utcoffset()!=timedelta(0):
                    raise ValueError()
                date=moment.date().isoformat()
                if date not in dates or moment.replace(hour=0,minute=0,second=0,microsecond=0)!=moment:
                    raise ValueError()
                if date in own:
                    duplicates.add(date)
                values=bucket.get('metrics')
                if not isinstance(values,dict):
                    raise ValueError()
                own[date]=values
            except (TypeError,KeyError,AttributeError,ValueError):
                partial=True
        if duplicates or len(own)!=len(dates):
            partial=True
        for date,values in own.items():
            if date in duplicates:
                continue
            for field in fields:
                value=values.get(field)
                if type(value) is int and 0<=value<=2**53-1:
                    cell=daily[date].setdefault(field,{'value':0,'contributors':0})
                    cell['value']+=value
                    cell['contributors']+=1
    return not partial and len(seen)==len(requested)


def _collect(platform, account, connection_id, binding_revision, kind, ids, dates, options, collect):
    path,parameter,fieldset,identity,metrics=REPORTS[kind]
    choices=({'report_media':set(metrics)} if kind=='media' else
             {'report_exposure':EXPOSURE,'report_engagement':set(metrics)-EXPOSURE})
    allowed=set().union(*(keys for choice,keys in choices.items() if options[choice]))
    if not allowed:
        return {'state':'OFF'}
    name='account-analytics-'+kind+'-'+dates[-1].isoformat()+'-'
    file=_file(platform,account,name)
    with locked(file.with_suffix('.lock')):
        latest=settings(platform,platform._connection(connection_id,binding_revision=binding_revision,local=True))
        allowed.intersection_update(set().union(*(keys for choice,keys in choices.items() if latest['options'][choice])))
        if not allowed:
            return {'state':'OFF'}
        cached=read_optional(file)
        if cached is not None:
            if cached.get('binding_revision')!=binding_revision:
                return {'state':'BINDING_CHANGED_THIS_WINDOW'}
            visible={date:{key:cell for key,cell in cells.items() if key in allowed}
                     for date,cells in cached.get('daily',{}).items()}
            return cached|{'daily':visible,'new_fields_next_window':sorted(allowed-set(cached['fields']))}
        if not ids:
            return {'state':'NO_KNOWN_MEDIA' if kind=='media' else 'NO_KNOWN_POSTS'}
        if not collect:
            return {'state':'NOT_COLLECTED','resources':len(ids)}
        token=_authorized_access(platform,account)
        start=dates[0].isoformat()+'T00:00:00Z'
        end=(dates[-1]+timedelta(days=1)).isoformat()+'T00:00:00Z'
        fields=sorted(allowed)
        pending={'state':'RESULT_UNKNOWN','resources':len(ids),'fields':fields,'binding_revision':binding_revision,'requested_at':platform.clock()}
        atomic_write(file,pending)
        dates_iso={date.isoformat() for date in dates}
        daily={date.isoformat():{} for date in dates}
        complete=True
        for index in range(0,len(ids),100): # X accepts 1–100 resource IDs per request.
            batch=ids[index:index+100]
            current=platform._connection(connection_id,binding_revision=binding_revision,local=True)
            changed=settings(platform,current)['options']
            if any(latest['options'][choice]!=changed[choice] for choice in choices):
                complete=False
                break
            query={parameter:','.join(batch),'granularity':'daily','start_time':start,'end_time':end,
                   fieldset:','.join([identity,'timestamped_metrics',*fields])}
            try:
                with x_spending.request(platform.api,'account_analytics',(path,query)):
                    raw=platform.api.request('GET',path,token=token,query=query,operations_read=True)
            except WCEError as error:
                outcome=pending|{'state':error.code,'daily':daily,'observed_at':platform.clock()}
                atomic_write(file,outcome)
                return outcome
            complete=_add_buckets(raw,set(batch),identity,fields,dates_iso,daily) and complete
        platform._connection(connection_id,binding_revision=binding_revision,local=True)
        result=pending|{'state':'OBSERVED' if complete else 'PARTIAL','daily':daily,'observed_at':platform.clock()}
        atomic_write(file,result)
        return result


def account_report(platform,connection_id,binding_revision,collect=False):
    account=platform._connection(connection_id,binding_revision=binding_revision,local=True)
    options=settings(platform,account)['options']
    today=_day(platform.clock())
    dates=[today-timedelta(days=days) for days in range(7,0,-1)]
    paid=any(options[key] for key in ('report_exposure','report_engagement','report_media'))
    result={'dates':[date.isoformat() for date in dates],'timezone':'UTC','sources':{}}
    if options['report_local'] or paid:
        local=report(platform,connection_id,'weekly',dates[-1].isoformat(),'UTC',
                     report_media=options['report_media'],binding_revision=binding_revision)
        rows=local['posts']
        if options['report_local']:
            result['sources']['local']={'state':'OBSERVED','coverage':local['coverage'],
                'receipt_inventory_limit':local['receipt_inventory_limit'],
                'cached_metrics_observed_at':local['cached_metrics_observed_at'],
                'daily':_local_daily(platform,rows,dates)}
        ids={'post': sorted({item['id'] for item in rows}),
             'media':sorted({key for item in rows for key in item.get('video_keys',[]) if re.fullmatch(MEDIA_KEY,key)})}
    else:
        ids={'post':[],'media':[]}
    for kind in REPORTS:
        try:
            result['sources'][kind]=_collect(platform,account,connection_id,binding_revision,kind,ids[kind],dates,options,collect)
        except WCEError as error:
            result['sources'][kind]={'state':error.code}
    if options['report_local'] and options['profile_refresh']:
        history=read_optional(_file(platform,account,'profile-stats-')) or {}
        result['sources']['follower_samples']=_sample_changes(history.get('samples',[]),dates)
    return result
