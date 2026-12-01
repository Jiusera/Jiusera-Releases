"""Read this scan-authorized account's store catalogue and eligible merchant records."""
import re
from math import isfinite

from .service import canonical
from urllib.parse import urlencode

from .contracts import WCEError
from .wechat_operating_reads import fields

BASIC = (8, 9, 10, 13, 37)
OWN = (8, 9, 10, 13)
PERMISSIONS = {'store_categories': BASIC, 'store_district_page': BASIC,
               'store_list': OWN, 'store_info': OWN}
CAPABILITIES = {'search_store_map':'store_map_search', 'remove_store':'store_delete'}
ROUTES = {name: name.replace('_', '-') for name in PERMISSIONS}
ROUTES['store_info'] = 'store-detail'
PERMISSIONS.update({'search_store_map':BASIC, 'remove_store':OWN, 'check_store_removal':OWN})


def specs(action, ref, key, confirm):
    def number(lo, hi):
        return {'type': 'integer', 'minimum': lo, 'maximum': hi}
    return [
        action('search_store_map', {'district_id':{'type':'string','pattern':'^[1-9][0-9]{0,9}$'},
                                    'keyword':{'type':'string','minLength':1,'maxLength':128}}),
        action('remove_store', {'request_key':key,'store_ref':ref,'confirm':confirm}),
        action('check_store_removal', {'request_key':key}),
        action('store_categories', {}),
        action('store_district_page', {'level': number(1, 3), 'offset': number(0, 9999), 'limit': number(1, 100)}),
        action('store_list', {'offset': number(0, 9999), 'limit': number(1, 50)}),
        action('store_info', {'store_ref': ref}),
    ]


def _items(value, keys):
    rows = value.get('items')
    if not isinstance(rows, list):
        raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
    return [fields(row, keys) for row in rows]


def _store(row):
    selected = fields(row, {'store_ref':str, 'name':str})
    if not re.fullmatch(r'[a-f0-9]{48}', selected['store_ref']):
        raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
    optional = {'province':str, 'city':str, 'district':str, 'status':int}
    return {**selected, **fields(row, {k:t for k,t in optional.items() if k in row})}


def _category(row):
    category = fields(row, {'id':int, 'level':int})
    category.update(fields(row, {k:t for k,t in {'name':str,'sensitive_type':int}.items() if k in row}))
    if 'children' in row:
        child_ids = row['children']
        if type(child_ids) is not list or any(type(ident) is not int or ident < 0 for ident in child_ids):
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        category['children'] = child_ids
    return category


def _projection(action, value, args):
    if action == 'store_categories':
        rows = value.get('items')
        if type(rows) is not list:
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        return {'items':[_category(row) for row in rows]}
    if action == 'store_district_page':
        data = fields(value, {'level':int, 'total':int, 'data_version':str})
        if data['level'] != args['level']:
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        rows = _items(value, {'id':str, 'fullname':str})
    elif action == 'store_list':
        data = fields(value, {'total':int})
        raw = value.get('items')
        if type(raw) is not list:
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        rows = [_store(row) for row in raw]
    else:
        store = _store(value.get('item'))
        if store['store_ref'] != args['store_ref']:
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        return {'item':store}
    if len(rows) > min(args['limit'], max(0, data['total'] - args['offset'])):
        raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
    next_offset = args['offset'] + len(rows)
    expected = next_offset if rows and next_offset < data['total'] else None
    if 'next_offset' not in value or value['next_offset'] != expected or (expected is not None and type(value['next_offset']) is not int):
        raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
    return {**data, 'items':rows, 'next_offset':expected}


def execute(binding, linked, args, request, opener):
    action = args['action']
    if action not in ROUTES:
        return _store_operation(binding,linked,args,request,opener)
    query = urlencode({k:v for k,v in args.items() if k not in ('connection_id','action')})
    route = '/operations/' + ROUTES[action] + ('?' + query if query else '')
    http, value = request(binding, linked, route, opener=opener)
    unavailable = {'state':'WECHAT_READ_UNAVAILABLE'}
    if http != 200:
        if action == 'store_info' and http in (404,410):
            return {'state':'STORE_REFERENCE_EXPIRED' if http == 410 else 'STORE_REFERENCE_UNAVAILABLE',
                    'recovery':'RESELECT_FROM_THIS_ACCOUNT_STORE_LIST'}
        from .wechat_managed_write import HTTP_FAILURES
        return {'state': 'INVALID_TOOL_ARGUMENTS' if http == 400 else HTTP_FAILURES.get(http, unavailable['state'])}
    if value.get('state') == 'WECHAT_REJECTED' and type(value.get('errcode')) is int and 0 < value['errcode'] < 1000000:
        rejected = {'state':'WECHAT_REJECTED', 'error_code':value['errcode']}
        if action == 'store_district_page' and value.get('code_source') == 'status':
            rejected['code_source'] = 'status'
        return rejected
    if value.get('state') != 'OBSERVED' or type(value.get('fetched_at')) is not int or value['fetched_at'] <= 0:
        return unavailable
    try:
        return {'state':'OBSERVED', 'fetched_at':value['fetched_at'], **_projection(action,value,args)}
    except WCEError:
        return unavailable


def _map_item(row):
    result = fields(row, {'name':str, 'address':str, 'category':str})
    for key, maximum in (('latitude',90),('longitude',180)):
        value = row.get(key)
        if type(value) not in (int,float) or not isfinite(value) or abs(value)>maximum:
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        result[key] = value
    return result


def _store_operation(binding, linked, args, request, opener):
    action = args['action']
    search = action == 'search_store_map'
    checking = action == 'check_store_removal'
    key = {} if search else {'request_key':args['request_key']}
    route = '/operations/store-map-search' if search else '/operations/store-delete'
    unavailable = 'RESULT_UNKNOWN' if action == 'remove_store' else 'WECHAT_READ_UNAVAILABLE'
    if checking:
        http, value = request(binding,linked,route+'?'+urlencode(key),opener=opener)
    else:
        if search and (not args['keyword'].strip() or len(args['keyword'].encode())>128
                       or re.search(r'[\x00-\x1f\x7f]',args['keyword'])):
            return {'state':'INVALID_TOOL_ARGUMENTS'}
        from .wechat_operator_tools import _capabilities
        capabilities = _capabilities(binding,linked,request,opener)
        if not (capabilities or {}).get(CAPABILITIES[action],{}).get('enabled'):
            return {**key,'state':'OPERATOR_UNAVAILABLE'}
        params = ('district_id','keyword') if search else ('request_key','store_ref','confirm')
        body = canonical({name:args[name] for name in params}).encode()
        http, value = request(binding,linked,route,method='POST',data=body,
                              headers={'Content-Type':'application/json'},opener=opener)
    if http != 200:
        missing = ('REQUEST_RECORD_NOT_VISIBLE' if checking else
                   'DISTRICT_REFERENCE_UNAVAILABLE' if search else 'STORE_REFERENCE_UNAVAILABLE')
        return {**key,'state':{400:'INVALID_TOOL_ARGUMENTS',401:'WORKSPACE_AUTH_REQUIRED',
            403:'WORKSPACE_ACCESS_DENIED',404:missing,409:'OPERATION_CONFLICT',
            410:'DISTRICT_REFERENCE_EXPIRED' if search else 'STORE_REFERENCE_EXPIRED',
            429:'RATE_LIMITED'}.get(http,unavailable)}
    state = value.get('state')
    if state=='WECHAT_REJECTED' and 'request_key' not in value and type(value.get('errcode')) is int:
        return {**key,'state':state,'error_code':value['errcode']}
    if search:
        try:
            if state=='OBSERVED' and type(value.get('items')) is list and type(value.get('fetched_at')) is int:
                return {'state':state,'fetched_at':value['fetched_at'],'items':[_map_item(row) for row in value['items']]}
        except WCEError:
            pass
        return {'state':unavailable}
    ref = value.get('store_ref')
    if (state not in ('ACCEPTED','UNKNOWN','WECHAT_REJECTED') or value.get('request_key')!=key['request_key']
            or not isinstance(ref,str) or not re.fullmatch(r'[a-f0-9]{48}',ref)
            or (not checking and ref!=args['store_ref'])):
        return {**key,'state':unavailable}
    result = {**key,'state':state,'store_ref':ref}
    if type(value.get('errcode')) is int:
        result['error_code'] = value['errcode']
    if value.get('readback') in ('UNAVAILABLE','STILL_PRESENT','MISSING','INCOMPLETE'):
        result['readback'] = value['readback']
        if type(value.get('readback_errcode')) is int:
            result['readback_error_code'] = value['readback_errcode']
    return result
