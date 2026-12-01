"""Scoped article, customer service, template and connectivity reads."""
from datetime import date, datetime
from ipaddress import ip_network
import re

from .contracts import WCEError
from .http_transport import MAX_BODY
from .wechat_engagement import CST

ROUTES = {
    'publication_api_quota': '/cgi-bin/openapi/quota/get',
    'store_categories': '/wxa/get_merchant_category',
    'search_store_map': '/wxa/search_map_poi',
    'store_list': '/wxa/get_store_list',
    'store_info': '/wxa/get_store_info',
    'merchant_application': '/wxa/get_merchant_audit_info',
    'article_daily_readers': '/datacube/getarticleread',
    'article_daily_shares': '/datacube/getarticleshare',
    'service_waiting': '/customservice/kfsession/getwaitcase',
    'service_sessions': '/customservice/kfsession/getsessionlist',
    'template_industries': '/cgi-bin/template/get_industry',
    'account_templates': '/cgi-bin/template/get_all_private_template',
    'subscription_categories': '/wxaapi/newtmpl/getcategory',
    'subscription_titles': '/wxaapi/newtmpl/getpubtemplatetitles',
    'subscription_keywords': '/wxaapi/newtmpl/getpubtemplatekeywords',
    'subscription_templates': '/wxaapi/newtmpl/gettemplate',
    'api_server_addresses': '/cgi-bin/get_api_domain_ip',
    'check_account_callback': '/cgi-bin/callback/check',
    'callback_server_addresses': '/cgi-bin/getcallbackip',
}
TEMPLATE_FIELDS = {
    'account_templates': {'template_id': str, 'title': str},
    'subscription_templates': {'priTmplId': str, 'title': str, 'type': int},
    'subscription_categories': {'id': int, 'name': str},
    'subscription_titles': {'tid': int, 'title': str, 'type': int, 'categoryId': int},
    'subscription_keywords': {'kid': int, 'name': str},
}


def specs(action):
    positive = {'type': 'integer', 'minimum': 1}
    inputs = {
        'publication_api_quota': {'operation': {'type': 'string', 'enum': ['draft_read','publish','poll']}},
        'store_list': {'offset': {'type': 'integer', 'minimum': 0}, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 50}},
        'store_info': {'poi_id': {'type': 'string', 'pattern': r'^[0-9]{1,32}$'}},
        'merchant_application': {'audit_id': positive},
        'search_store_map': {'districtid':positive, 'keyword':{'type':'string','minLength':1,'maxLength':128}},
        'service_sessions': {'kf_account': {'type': 'string', 'minLength': 1, 'maxLength': 128}},
        'subscription_keywords': {'title_id': positive},
        'subscription_titles': {
            'category_ids': {'type': 'array', 'minItems': 1, 'maxItems': 30,
                             'uniqueItems': True, 'items': positive},
            'start': {'type': 'integer', 'minimum': 0},
            'limit': {'type': 'integer', 'minimum': 1, 'maximum': 30}},
    }
    for name in ('article_daily_readers', 'article_daily_shares'):
        inputs[name] = {'data_date': {'type': 'string', 'pattern': r'^\d{4}-\d{2}-\d{2}$'}}
    return {name: action(name, inputs.get(name, {})) for name in ROUTES}


def unverified():
    raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')


def fields(row, required):
    if not isinstance(row, dict):
        unverified()
    for key, kind in required.items():
        value = row.get(key)
        if type(value) is not kind or (kind is int and value < 0) or (kind is str and not value):
            unverified()
    return {key: row[key] for key in required}


def article_rows(value, stamp, action):
    rows = value.get('list')
    if type(rows) is not list:
        unverified()
    metric = 'read_user' if action == 'article_daily_readers' else 'share_user'
    items = {}
    for row in rows:
        ident = fields(row, {'ref_date': str, 'msgid': str})
        match = re.fullmatch(r'([1-9][0-9]{0,19})_([1-8])', ident['msgid'])
        if not match or int(match[1]) >= 2**64 or ident['ref_date'] != stamp:
            unverified()
        item = {'msg_data_id': match[1], 'index': int(match[2])-1,
                **fields(row.get('detail'), {metric: int})}
        if metric == 'read_user' and 'read_user_source' in row['detail']:
            sources = row['detail']['read_user_source']
            if type(sources) is not list:
                unverified()
            item['sources'] = [fields(s, {'scene_desc': str, 'user_count': int}) for s in sources]
        if items.setdefault(ident['msgid'], item) != item:
            unverified()
    delayed = value.get('is_delay')
    if type(delayed) is str:
        delayed = {'true': True, 'false': False}.get(delayed)
    return {'data_date': stamp, 'items': list(items.values()),
            'delayed': delayed if type(delayed) is bool else None}


def execute(client, args, action):
    from .wechat_content_ops import _get, _post, _delivery_value, _observed

    route = ROUTES[action]
    if action == 'publication_api_quota':
        from . import publication_quota as quota, publication_quota_wire as wire
        path = {'draft_read': quota.DRAFT, 'publish': quota.SUBMIT, 'poll': quota.POLL}[args['operation']]
        reply = wire.parse(client.send(wire.encode(path, client.secret)), client.secret)
        client.guard()
        if reply.error_code is not None:
            return {'state': 'REJECTED', 'error_code': reply.error_code}
        if reply.data is None:
            unverified()
        return {'state': 'OBSERVED', 'operation': args['operation'], 'daily_limit': reply.data.daily_limit,
                'used': reply.data.used, 'remaining': reply.data.remaining}
    if action == 'check_account_callback':
        raw = _post(client,route,{'action':'all','check_operator':'DEFAULT'})
    elif action == 'search_store_map':
        raw = _post(client,route,{'districtid':args['districtid'],'keyword':args['keyword']})
    elif action in ('store_list','store_info'):
        keys = ('offset','limit') if action == 'store_list' else ('poi_id',)
        raw = _post(client, route, {key: args[key] for key in keys})
    elif action.startswith('article_daily_'):
        stamp = args['data_date']
        try:
            day = date.fromisoformat(stamp)
        except ValueError:
            raise WCEError('WECHAT_REPORT_DATE_INVALID') from None
        if not date(2025, 11, 1) <= day < datetime.now(CST).date():
            raise WCEError('WECHAT_REPORT_WINDOW_INVALID')
        raw = _post(client, route, {'begin_date': stamp, 'end_date': stamp})
    else:
        query = {}
        if action == 'merchant_application':
            query = {'audit_id': args['audit_id']}
        elif action == 'subscription_titles':
            query = {'ids': ','.join(map(str, args['category_ids'])),
                     'start': args['start'], 'limit': args['limit']}
        elif action == 'subscription_keywords':
            query = {'tid': str(args['title_id'])}
        elif action == 'service_sessions':
            query = {'kf_account': args['kf_account']}
        raw = _get(client, route, query)
    value = _delivery_value(raw, client, MAX_BODY)
    client.guard()
    if value.get('errcode', 0):
        from .wechat_api_admin import rejected
        return rejected(client, value, action)
    if action.startswith('article_daily_'):
        return _observed(value, **article_rows(value, stamp, action))
    if action == 'search_store_map':
        data = value.get('data')
        rows = data.get('item') if type(data) is dict else None
        if type(rows) is not list:
            unverified()
        items = [fields(row,{'branch_name':str,'address':str,'sosomap_poi_uid':str}) for row in rows]
        return _observed(value, districtid=args['districtid'], items=items)
    if action == 'store_categories':
        data = value.get('data')
        info = data.get('all_category_info') if type(data) is dict else None
        categories = info.get('categories') if type(info) is dict else None
        if type(categories) is not list:
            unverified()
        return _observed(value, items=[fields(row, {'id': int, 'name': str, 'level': int, 'sensitive_type': int})
                                       for row in categories])
    if action == 'merchant_application':
        data = fields(value.get('data'), {'audit_id': int, 'status': int})
        if data['audit_id'] != args['audit_id']:
            unverified()
        return _observed(value, **data)
    if action in ('store_list','store_info'):
        rows = value.get('business_list') if action == 'store_list' else [value.get('business')]
        if type(rows) is not list:
            unverified()
        items = []
        for row in rows:
            if type(row) is not dict:
                unverified()
            # The list parameter table uses flat fields; the official response example wraps each row.
            nested = 'base_info' in row
            source = row.get('base_info') if nested or action == 'store_info' else row
            item = fields(source, {'poi_id': str, 'business_name': str, 'status': int})
            if action == 'store_list' and nested and any(k in row and (type(row[k]) is not type(v) or row[k] != v)
                                                        for k, v in item.items()):
                unverified()
            items.append(item)
        if action == 'store_info':
            if items[0]['poi_id'] != args['poi_id']:
                unverified()
            return _observed(value, store=items[0])
        total = fields(value, {'total_count': int})['total_count']
        if len(items) > min(total, args['limit']):
            unverified()
        return _observed(value, total=total, items=items)
    if action == 'template_industries':
        industry = {'first_class': str, 'second_class': str}
        return _observed(value, **{k: fields(value.get(k), industry)
                                   for k in ('primary_industry', 'secondary_industry')})
    if action in TEMPLATE_FIELDS:
        rows = value.get('template_list' if action == 'account_templates' else 'data')
        if type(rows) is not list:
            unverified()
        if action == 'subscription_titles':
            # WeChat documents categoryId as numeric, and shows "616" on the wire.
            rows = [dict(row, categoryId=int(row['categoryId'])) if type(row) is dict and
                    type(row.get('categoryId')) is str and re.fullmatch(r'[0-9]{1,12}',row['categoryId'])
                    else row for row in rows]
        projected = [fields(row, TEMPLATE_FIELDS[action]) for row in rows]
        result = {'items': projected}
        if action in ('subscription_titles', 'subscription_keywords'):
            # The official keyword list example omits count. Preserve an unknown
            # total while still validating the returned keyword list.
            if action == 'subscription_keywords' and 'count' not in value:
                return _observed(value, total=None, **result)
            result['total'] = fields(value, {'count': int})['count']
            if len(rows) > result['total'] or (action == 'subscription_titles' and len(rows) > args['limit']):
                unverified()
        return _observed(value, **result)
    if action in ('service_waiting', 'service_sessions'):
        waiting = action == 'service_waiting'
        rows = value.get('waitcaselist' if waiting else 'sessionlist')
        if type(rows) is not list:
            unverified()
        clock = 'latest_time' if waiting else 'createtime'
        # The queue overview needs contact times, not reader IDs or message text.
        items = [{clock: fields(row, {'openid': str, clock: int})[clock]} for row in rows]
        total = fields(value, {'count': int})['count'] if waiting else len(rows)
        if total < len(rows) or (waiting and len(rows) > 100):
            unverified()
        return _observed(value, total=total, items=items)
    if action == 'check_account_callback':
        observations = {}
        for key, props in (('dns',{'ip':str,'real_operator':str}),
                           ('ping',{'ip':str,'from_operator':str,'package_loss':str})):
            rows = value.get(key)
            if type(rows) is not list:
                unverified()
            items = [fields(row,props) for row in rows]
            for item in items:
                try:
                    from ipaddress import ip_address
                    ip_address(item['ip'])
                except ValueError:
                    unverified()
                if key=='ping' and item['package_loss'] not in ('0%','100%'):
                    unverified()
            observations[key] = items
        return _observed(value, **observations)
    addresses = value.get('ip_list')
    if type(addresses) is not list or any(type(a) is not str for a in addresses):
        unverified()
    try:
        for address in addresses:
            ip_network(address, strict=False)
    except ValueError:
        unverified()
    return _observed(value, addresses=addresses)
