"""Daily and weekly reporting from this account's persisted publications."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .contracts import WCEError
from .own_connection_policy import locked
from .x_api import identifier

TOOL = 'own.x.report'


def report(platform,cid,period,through_date=None,timezone_name='Asia/Shanghai'):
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
        account=platform._connection(cid,snapshot,local=True)
        rows=platform._home_post_items(snapshot,{cid:account},overview_metadata=True)
        feed=platform._bound_home_feed(cid,platform._binding_revision(account))
        cached={item.get('id'):item for item in (feed or {}).get('items',[]) if isinstance(item,dict)}
        shown=[]
        receipt_ids = {row['id'] for row in rows}
        for raw in rows:
            item={k:raw[k] for k in ('id','recorded_at','created_at','readback_matched','public_metrics') if k in raw}
            known=cached.get(item['id'])
            if known and known.get('author_id')==account['profile']['id']:
                for field,val in platform._home_overview_metadata(known).items():
                    item.setdefault(field,val)
            stamp=platform._home_overview_time(item) if 'created_at' in item else item['recorded_at']
            if stamp is not None and from_time<=stamp<to_time:
                item['date_basis']='X_POST_CREATED_AT' if 'created_at' in item else 'LOCAL_PUBLICATION_RECEIPT'
                item['text']=raw['text'][:500]
                item['url']='https://x.com/'+account['profile']['username']+'/status/'+item['id']
                shown.append(item)
        for post_id, known in cached.items():
            if (post_id in receipt_ids or known.get('author_id') != account['profile']['id']
                    or known.get('post_kind') not in ('original','quoted')):
                continue
            try:
                identifier(post_id)
            except WCEError:
                continue
            details = platform._home_overview_metadata(known)
            stamp = platform._home_overview_time(details)
            if stamp is not None and from_time <= stamp < to_time:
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
            'cached_metrics_observed_at':(feed or {}).get('observed_at')}
