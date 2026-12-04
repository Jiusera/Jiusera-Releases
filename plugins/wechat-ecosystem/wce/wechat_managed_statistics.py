"""Account-scoped operational statistics from the managed WeChat website."""
from datetime import date, datetime, timedelta, timezone
import re
from urllib.parse import urlencode

from .contracts import WCEError
from .wechat_content_ops import MESSAGE_STATISTICS

ROUTES = {
    'message_statistics': 'message-statistics',
    'article_daily_readers': 'article-daily-readers',
    'article_daily_shares': 'article-daily-shares',
    'article_account_summary': 'article-account-summary',
    'reader_blacklist_count': 'reader-blacklist-count',
    'tag_reader_summary': 'tag-reader-summary',
}
ARTICLE_METRICS = {
    'article_daily_readers': ('read_user',),
    'article_daily_shares': ('share_user',),
    'article_account_summary': ('read_user','share_user','zaikan_user','like_user',
                                'comment_count','collection_user','redirect_ori_page_user','send_page_count'),
}
PERMISSIONS = {name: (7,) for name in ARTICLE_METRICS}
PERMISSIONS.update(reader_blacklist_count=(2,100), tag_reader_summary=(2,100))
# message_statistics is checked per metric in ComponentBindingRouter.call.
CST = timezone(timedelta(hours=8))
DAY = {'type':'string','pattern':r'^\d{4}-\d{2}-\d{2}$'}


def specs(action):
    return [action(name, {'begin_date':DAY, 'end_date':DAY}) for name in ARTICLE_METRICS] + [
        action('message_statistics', {'metric':{'type':'string','enum':list(MESSAGE_STATISTICS)}, 'data_date':DAY}),
        action('reader_blacklist_count'),
        action('tag_reader_summary', {'tag_id':{'type':'integer','minimum':1,'maximum':0xffffffff}}),
    ]


def query_params(name, args):
    if name == 'message_statistics':
        stamp, metric = args['data_date'], args['metric']
        try:
            day = date.fromisoformat(stamp)
        except ValueError:
            raise WCEError('INVALID_TOOL_ARGUMENTS') from None
        today = datetime.now(CST).date()
        if (day >= today or metric.endswith('_weekly') and (day.weekday() != 0 or (today-day).days < 7)
                or metric.endswith('_monthly') and (day.day != 1 or day >= today.replace(day=1))):
            raise WCEError('INVALID_TOOL_ARGUMENTS')
        return {'metric':metric, 'data_date':stamp}
    if name == 'reader_blacklist_count':
        return {}
    if name == 'tag_reader_summary':
        return {'tag_id':args['tag_id']}
    try:
        start, end = (date.fromisoformat(args[key]) for key in ('begin_date','end_date'))
    except ValueError:
        raise WCEError('INVALID_TOOL_ARGUMENTS') from None
    days = (end-start).days+1
    limit = 30 if name == 'article_account_summary' else 1
    if not 1 <= days <= limit or start < date(2025,11,1) or end >= datetime.now(CST).date():
        raise WCEError('INVALID_TOOL_ARGUMENTS')
    return {'begin_date':start.isoformat(),'end_date':end.isoformat()}


def project_articles(name, value, query, is_count):
    raw = value.get('items')
    if not isinstance(raw,list) or 'delayed' not in value or (value['delayed'] is not None and type(value['delayed']) is not bool):
        return None
    result = {}
    for row in raw:
        if not isinstance(row,dict):
            return None
        day = row.get('date')
        try:
            valid = isinstance(day,str) and date.fromisoformat(day).isoformat() == day
        except ValueError:
            valid = False
        if not valid or not query['begin_date'] <= day <= query['end_date']:
            return None
        item = {'date':day}
        identity = (day,)
        if name != 'article_account_summary':
            ref, index = row.get('article_stat_ref'), row.get('index')
            if not isinstance(ref,str) or not re.fullmatch('[0-9a-f]{64}',ref) or type(index) is not int or not 0<=index<=7:
                return None
            identity = (day,ref,index)
            item.update(article_stat_ref=ref,index=index)
        for field in ARTICLE_METRICS[name]:
            if field in row:
                if not is_count(row[field]):
                    return None
                item[field] = row[field]
        if name != 'article_daily_shares' and 'read_user_source' in row:
            sources = row['read_user_source']
            if not isinstance(sources,list) or any(not isinstance(s,dict) or
                    not isinstance(s.get('scene_desc'),str) or not is_count(s.get('user_count')) for s in sources):
                return None
            item['read_user_source'] = [{'scene_desc':s['scene_desc'],'user_count':s['user_count']} for s in sources]
        if identity in result and result[identity] != item:
            return None
        result[identity] = item
    return {'items':list(result.values()),'delayed':value['delayed']}


def execute(binding, linked, args, opener):
    from .wechat_managed_write import _request, _safe_integer, HTTP_FAILURES

    action = args['action']
    query = query_params(action, args)
    path = '/operations/'+ROUTES[action]
    if query:
        path += '?'+urlencode(query)
    http, value = _request(binding,linked,path,opener=opener)
    unavailable = {'state':'WECHAT_READ_UNAVAILABLE'}
    if http != 200:
        return {'state':HTTP_FAILURES.get(http,'WECHAT_READ_UNAVAILABLE'),**({'http_status':http} if http else {})}
    if value.get('state') == 'WECHAT_REJECTED' and type(value.get('errcode')) is int and 0<value['errcode']<1000000:
        return {'state':'WECHAT_REJECTED','error_code':value['errcode']}
    if value.get('state') != 'OBSERVED' or not _safe_integer(value.get('fetched_at')) or not value['fetched_at']:
        return unavailable
    if action == 'message_statistics':
        metric, day = query['metric'],query['data_date']
        if value.get('metric') != metric or value.get('data_date') != day or not isinstance(value.get('items'),list):
            return unavailable
        if metric.startswith('passive_reply'):
            fields = ('callback_count','fail_count','total_time_cost','max_time_cost')
        elif metric.startswith('distribution'):
            fields = ('count_interval','msg_user')
        else:
            fields = ('msg_type','msg_user','msg_count')
        if metric.endswith('_hourly'):
            fields += ('ref_hour',)
        items = []
        for row in value['items']:
            if (not isinstance(row,dict) or row.get('ref_date') != day
                    or any(not _safe_integer(row.get(k)) for k in fields)):
                return unavailable
            items.append({'ref_date':day, **{k:row[k] for k in fields}})
        projected = {**query, 'items':items}
    elif action == 'reader_blacklist_count':
        if not _safe_integer(value.get('total_count')):
            return unavailable
        projected = {'total_count':value['total_count']}
    elif action == 'tag_reader_summary':
        if (type(value.get('tag_id')) is not int or value['tag_id'] != query['tag_id'] or
                not _safe_integer(value.get('returned_count')) or type(value.get('continuation_available')) is not bool):
            return unavailable
        projected = {key:value[key] for key in ('tag_id','returned_count','continuation_available')}
    else:
        projected = project_articles(action,value,query,_safe_integer)
        if projected is None:
            return unavailable
    return {'state':'OBSERVED','fetched_at':value['fetched_at'],**projected}
