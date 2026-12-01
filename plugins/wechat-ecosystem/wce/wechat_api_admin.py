"""Account-scoped quota maintenance and minimal diagnostics of an observed API rejection."""
from secrets import token_hex
import re
import time

from .contracts import WCEError
from .draft_group_wire import digest
from .http_transport import TransportFailure
from .publication_contract import strict_json
from .publication_quota import DRAFT

QUOTA_GET = '/cgi-bin/openapi/quota/get'
PRODUCT_CARD = '/channels/ec/service/product/getcardinfo'
ROUTES = {'reset_product_card_quota': '/cgi-bin/openapi/quota/clear',
          'reset_account_quotas': '/cgi-bin/clear_quota'}
READS = {'plan_quota_reset', 'request_error_details'}
CHECK = 'check_quota_reset'
RID_GET = '/cgi-bin/openapi/rid/get'
SCOPES = {'reset_product_card_quota': 'product_card', 'reset_account_quotas': 'account'}
SAMPLE = {'product_card': PRODUCT_CARD, 'account': DRAFT}


def specs(action, key, handle, confirm):
    target = {'type': 'string', 'enum': list(SAMPLE)}
    expected = {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}
    ref = {'type': 'string', 'pattern': '^[0-9a-f]{32}$'}
    return {
        'plan_quota_reset': action('plan_quota_reset', {'scope': target}),
        **{name: action(name, {'request_key': key, 'expected_target': expected,
                               'confirm': confirm}) for name in ROUTES},
        'check_quota_reset': action('check_quota_reset', {'operation_handle': handle}),
        'request_error_details': action('request_error_details', {'diagnostic_ref': ref}),
    }


def rejected(client, value, originating_action):
    result = {'state': 'REJECTED', 'error_code': value['errcode']}
    text = value.get('errmsg')
    if not isinstance(text, str):
        return result
    match = re.search(r'\brid:\s*([a-zA-Z0-9-]{6,100})(?:\s*$)', text)
    if not match:
        return result
    refs = getattr(client.service, '_wx_diagnostic_refs', {})
    now = time.monotonic()
    refs = {k: v for k, v in refs.items() if v[0] == client.binding_sha and v[1] > now}
    while len(refs) >= 16:
        refs.pop(next(iter(refs)))
    ref = token_hex(16)
    refs[ref] = (client.binding_sha, now + 7 * 86400, match.group(1),
                 originating_action, value['errcode'])
    client.service._wx_diagnostic_refs = refs
    result['diagnostic_ref'] = ref
    return result


def _diagnose(client, ref):
    from .wechat_content_ops import _post
    observed = getattr(client.service, '_wx_diagnostic_refs', {}).get(ref)
    if not observed or observed[0] != client.binding_sha or observed[1] <= time.monotonic():
        return {'state': 'ORIGINAL_DIAGNOSTIC_UNAVAILABLE'}
    # The official response can contain the original request URL, credential, IP and bodies.
    # Never pass the raw document to logs, callers or the operation journal.
    raw = _post(client, RID_GET, {'rid': observed[2]})
    client.guard()
    if isinstance(raw, TransportFailure) or raw.status != 200:
        return {'state': 'READ_UNAVAILABLE'}
    try:
        value = strict_json(raw.body, 128 * 1024)
    except (WCEError, ValueError):
        return {'state': 'READ_UNAVAILABLE'}
    if type(value) is not dict or type(value.get('errcode')) is not int:
        return {'state': 'READ_UNAVAILABLE'}
    if value['errcode']:
        return {'state': 'REJECTED', 'error_code': value['errcode']}
    request = value.get('request')
    if type(request) is not dict or not all(type(request.get(k)) is int and request[k] >= 0
                                            for k in ('invoke_time', 'cost_in_ms')):
        return {'state': 'READ_UNAVAILABLE'}
    return {'state': 'OBSERVED', 'original_action': observed[3], 'original_error_code': observed[4],
            'invoke_time': request['invoke_time'], 'cost_in_ms': request['cost_in_ms']}


def _sample(client, scope):
    from .wechat_content_ops import _post
    from .publication_quota_wire import parse
    raw = _post(client, QUOTA_GET, {'cgi_path': SAMPLE[scope]})
    client.guard()
    reply = parse(raw, client.secret)
    if reply.error_code is not None:
        return {'state': 'REJECTED', 'error_code': reply.error_code}
    if reply.data is None:
        return {'state': 'READ_UNAVAILABLE'}
    return {'state': 'OBSERVED', 'path': SAMPLE[scope], 'daily_limit': reply.data.daily_limit,
            'used': reply.data.used, 'remaining': reply.data.remaining}


def _target(client, scope):
    return digest([client.binding_sha, scope, SAMPLE[scope]])


def execute(db, client, args, action):
    from .wechat_content import _at_send, _finish, _operation, _request, _reserve, public
    from .wechat_content_ops import _delivery_value
    if action == 'request_error_details':
        return _diagnose(client, args['diagnostic_ref'])
    if action == 'plan_quota_reset':
        scope = args['scope']
        return {'state': 'PLANNED', 'scope': scope, 'expected_target': _target(client, scope),
                'monthly_reset_limit': 10 if scope == 'account' else 50, 'remaining_resets': None,
                'sample': _sample(client, scope)}
    if action == 'check_quota_reset':
        row = _operation(db, client.policy, handle=args['operation_handle'])
        if row['kind'] not in ROUTES:
            raise WCEError('WECHAT_QUOTA_OPERATION_MISMATCH')
        return {**public(row), 'sample': _sample(client, SCOPES[row['kind']])}
    client.guard('draft_save')
    scope = SCOPES[action]
    if args['confirm'] is not True or args['expected_target'] != _target(client, scope):
        return {'state': 'TARGET_CHANGED'}
    prior = db.execute('SELECT handle FROM request_keys WHERE key=?', (args['request_key'],)).fetchone()
    if prior is None:
        pending = db.execute("""SELECT handle FROM operations
            WHERE json_extract(row_json,'$.binding_sha256')=?
            AND json_extract(row_json,'$.state')='UNKNOWN'
            AND json_extract(row_json,'$.kind') IN ('reset_product_card_quota','reset_account_quotas')
            AND (?='account' OR json_extract(row_json,'$.intent.scope') IN ('account',?)) LIMIT 1""",
            (client.binding_sha, scope, scope)).fetchone()
        if pending:
            return {'state': 'PRIOR_RESET_UNKNOWN', 'original_handle': pending[0]}
    row = _reserve(db, client.policy, args['request_key'], action,
                   {'scope': scope, 'request_input': digest(args)})
    if row['state'] != 'PREPARED':
        return public(row)
    payload = {'appid': client.policy.data['appid']} if scope == 'account' else {'cgi_path': PRODUCT_CARD}
    raw = client.send(_request(ROUTES[action], payload, client.secret),
                      before_http=lambda: _at_send(db, row), capability='draft_save')
    client.guard()
    try:
        value = _delivery_value(raw, client)
    except (WCEError, ValueError):
        return public(row)
    if 'errcode' not in value:
        return public(row)
    if value['errcode']:
        return _finish(db, client, row, 'REJECTED', error_code=value['errcode'])
    return _finish(db, client, row, 'ACCEPTED', result={'scope': scope})
