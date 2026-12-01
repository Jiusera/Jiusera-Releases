"""Service-account QR rule pages and observed WeChat merchant districts."""
from urllib.parse import urlsplit, urlunsplit

from .contracts import WCEError
from .http_transport import HTTPResponse, MAX_BODY
from .publication_contract import strict_json
from .upload_wire import contains_secret

READS = {'qr_rule_page', 'store_district_page'}


def actions(action):
    return {
        'qr_rule_page': action('qr_rule_page', {
            'linked_mini_appid': {'type':'string','pattern':'^wx[0-9a-f]{16}$'},
            'page': {'type':'integer','minimum':1,'maximum':2**31-1},
            'size': {'type':'integer','minimum':1,'maximum':200}}),
        'store_district_page': action('store_district_page', {
            'level': {'type':'integer','minimum':1,'maximum':3},
            'offset': {'type':'integer','minimum':0,'maximum':9999},
            'limit': {'type':'integer','minimum':1,'maximum':100}}),
    }


def qr_page(client, args):
    from .wechat_content_ops import _delivery_value, _observed, _post
    page, size = args['page'], args['size']
    raw = _post(client, '/cgi-bin/wxopen/qrcodejumpget', {
        'appid':args['linked_mini_appid'], 'get_type':2, 'page_num':page, 'page_size':size})
    v = _delivery_value(raw, client, MAX_BODY)
    client.guard()
    if v.get('errcode'):
        return _observed(v)
    rules, count, total = v.get('rule_list'), v.get('list_size'), v.get('total_count')
    if (type(rules) is not list or type(count) is not int or count != len(rules) or len(rules) > size
            or type(total) is not int or total < count):
        raise WCEError('WECHAT_QR_RULES_UNVERIFIED')
    items = []
    for row in rules:
        if type(row) is not dict or type(row.get('state')) is not int or row['state'] not in (1,2):
            raise WCEError('WECHAT_QR_RULES_UNVERIFIED')
        path = row.get('path')
        if type(path) is not str or not path:
            raise WCEError('WECHAT_QR_RULES_UNVERIFIED')
        # Some service-account projections filter out the original prefix.
        item = {'page_path': path.split('?')[0].split('#')[0], 'state': row['state']}
        if 'prefix' in row:
            if type(row['prefix']) is not str:
                raise WCEError('WECHAT_QR_RULES_UNVERIFIED')
            try:
                prefix = urlsplit(row['prefix'])
            except ValueError:
                raise WCEError('WECHAT_QR_RULES_UNVERIFIED') from None
            if prefix.scheme in ('https','http') and prefix.hostname and not prefix.username and not prefix.password:
                item['prefix_display'] = urlunsplit((prefix.scheme,prefix.netloc,prefix.path,'',''))
        items.append(item)
    extra = {}
    for key, allowed in [('qrcodejump_open',(0,1)),('qrcodejump_pub_quota',None)]:
        if key in v:
            if type(v[key]) is not int or v[key]<0 or (allowed and v[key] not in allowed):
                raise WCEError('WECHAT_QR_RULES_UNVERIFIED')
            extra[key] = v[key]
    return _observed(v, items=items, total=total, page=page,
                     next_page=page+1 if count and page*size<total else None, **extra)


def district_page(client, args):
    from .wechat_content_ops import _get
    raw = _get(client, '/wxa/get_district')
    client.guard()
    if type(raw) is not HTTPResponse or raw.status != 200 or contains_secret(raw.body, client.secret):
        raise WCEError('WECHAT_DISTRICTS_UNVERIFIED')
    v = strict_json(raw.body, MAX_BODY)
    if type(v) is not dict:
        raise WCEError('WECHAT_DISTRICTS_UNVERIFIED')
    levels = v.pop('result', None)
    if contains_secret(v, client.secret, max_nodes=16384):
        raise WCEError('WECHAT_DISTRICTS_UNVERIFIED')
    code, status = v.get('errcode',0), v.get('status')
    if type(code) is not int or (status is not None and type(status) is not int):
        raise WCEError('WECHAT_DISTRICTS_UNVERIFIED')
    if code or status:
        return {'state':'REJECTED','error_code':code or status,'code_source':'errcode' if code else 'status'}
    if status != 0 or type(levels) is not list or len(levels)!=3:
        raise WCEError('WECHAT_DISTRICTS_UNVERIFIED')
    version = v.get('data_version')
    if type(version) is not str or not version:
        raise WCEError('WECHAT_DISTRICTS_UNVERIFIED')
    level = args['level']; start = args['offset']; end = start+args['limit']
    items = []
    for index, rows in enumerate(levels,1):
        if type(rows) is not list or len(rows)>10000:
            raise WCEError('WECHAT_DISTRICTS_UNVERIFIED')
        for n,row in enumerate(rows):
            # A national directory exceeds one reflection scan's node budget.
            # Scan every entire row, including non-displayed fields and levels.
            if type(row) is not dict or contains_secret(row,client.secret,max_nodes=16384):
                raise WCEError('WECHAT_DISTRICTS_UNVERIFIED')
            ident, name = row.get('id'), row.get('fullname')
            if type(ident) is not str or not ident or type(name) is not str or not name:
                raise WCEError('WECHAT_DISTRICTS_UNVERIFIED')
            if index==level and start<=n<end:
                items.append({'id':ident,'fullname':name})
    count = len(levels[level-1])
    return {'state':'OBSERVED','items':items,'data_version':version,'level':level,'total':count,
            'next_offset':end if end<count else None}


def execute(client, args, action):
    if action == 'qr_rule_page':
        return qr_page(client,args)
    if action == 'store_district_page':
        return district_page(client,args)
    raise WCEError('INVALID_TOOL_ARGUMENTS')
