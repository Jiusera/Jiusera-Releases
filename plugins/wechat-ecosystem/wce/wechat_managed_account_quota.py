"""Reset the active scanned account's quotas and query the original request."""
from urllib.parse import urlencode

from .service import canonical

RESET = 'reset_account_quotas'
STATUS = 'check_account_quota_reset'
CAPABILITIES = {RESET: 'account_quota_reset'}
PERMISSIONS = dict.fromkeys((RESET, STATUS))


def specs(action, ref, key, confirm):
    return [action(RESET, {'target': {'type':'string','const':'THIS_ACCOUNT'}, 'request_key':key, 'confirm':confirm}),
            action(STATUS, {'request_key':key})]


def execute(binding, linked, args, request, opener):
    from .wechat_operator_tools import _capabilities
    writing = args['action'] == RESET
    key = args['request_key']
    path = '/operations/account-quota-reset'
    result = {'request_key': key}
    if writing:
        flags = _capabilities(binding, linked, request, opener)
        if not (flags or {}).get('account_quota_reset', {}).get('enabled'):
            return {**result, 'state':'OPERATOR_UNAVAILABLE'}
        body = canonical({k:args[k] for k in ('target','confirm','request_key')})
        http, value = request(binding,linked,path,method='POST',data=body.encode(),
                              headers={'Content-Type':'application/json'},opener=opener)
    else:
        http, value = request(binding,linked,path+'?'+urlencode(result),opener=opener)
    fallback = 'RESULT_UNKNOWN' if writing else 'WECHAT_READ_UNAVAILABLE'
    if http != 200:
        return {**result, 'state':{400:'INVALID_TOOL_ARGUMENTS', 401:'WORKSPACE_AUTH_REQUIRED',
                403:'WORKSPACE_ACCESS_DENIED',404:'REQUEST_RECORD_NOT_VISIBLE',409:'OPERATION_CONFLICT',
                429:'RATE_LIMITED'}.get(http,fallback)}
    state = value.get('state')
    if (value.get('request_key') != key or state not in ('ACCEPTED','UNKNOWN','WECHAT_REJECTED')
            or value.get('verification') != 'ACCOUNT_WIDE_UNMEASURED'):
        return {**result,'state':fallback}
    result.update(state=state, verification='ACCOUNT_WIDE_UNMEASURED')
    if state == 'WECHAT_REJECTED' and type(value.get('errcode')) is int and value['errcode']:
        result['errcode'] = value['errcode']
    if 'ordinary_publication_quota' in value:
        result['ordinary_publication_quota'] = _publication_quota(value['ordinary_publication_quota'])
    return result


def _publication_quota(sample):
    unavailable = {'state':'WECHAT_READ_UNAVAILABLE'}
    if not isinstance(sample,dict):
        return unavailable
    if sample.get('state') == 'UNAVAILABLE' and sample.get('http_status') in (429,503):
        return {'state':'RATE_LIMITED' if sample['http_status']==429 else 'WECHAT_READ_UNAVAILABLE',
                'http_status':sample['http_status']}
    if sample.get('state') == 'WECHAT_REJECTED' and type(sample.get('errcode')) is int and sample['errcode']:
        return {'state':'WECHAT_REJECTED','errcode':sample['errcode']}
    fields = ('daily_limit','used','remaining','fetched_at')
    if (sample.get('state') != 'OBSERVED' or sample.get('operation') != 'publish'
            or any(type(sample.get(k)) is not int or not 0 <= sample[k] < 2**53 for k in fields)
            or sample['used'] + sample['remaining'] > sample['daily_limit']):
        return unavailable
    return {'state':'OBSERVED','operation':'publish',**{k:sample[k] for k in fields}}
