"""Get a WeChat-provided invoice-title link for a specific account and intent."""
import re
from urllib.parse import parse_qsl, urlencode, urlsplit

from .service import canonical

SELECT = 'select_invoice_title_link'
FILL = 'fill_invoice_title_link'
STATUS = 'invoice_title_link_status'
CAPABILITIES = dict.fromkeys((SELECT, FILL), 'invoice_title_link')
PERMISSIONS = dict.fromkeys((SELECT, FILL, STATUS), (26,))


def specs(action, ref, key, confirm):
    required = {'request_key': key, 'confirm': confirm}
    return [
        action(SELECT, required, {'attach': {'type': 'string', 'pattern': r'^[A-Za-z0-9_.:-]{1,128}$'},
                                  'biz_name': {'type': 'string', 'minLength': 1, 'maxLength': 128}}),
        action(FILL, required),
        action(STATUS, {'request_key': key}),
    ]


def execute(binding, linked, args, request, opener):
    from .wechat_operator_tools import _capabilities
    action, key = args['action'], args['request_key']
    route = '/operations/invoice-title-link'
    result = {'request_key': key}
    writing = action != STATUS
    fallback = 'RESULT_UNKNOWN' if writing else 'WECHAT_READ_UNAVAILABLE'
    if writing:
        if 'biz_name' in args:
            name = args['biz_name']
            if not name.strip() or len(name.encode('utf-8')) > 128 or re.search(r'[\x00-\x1f\x7f]', name):
                return {**result, 'state': 'INVALID_TOOL_ARGUMENTS'}
        flags = _capabilities(binding, linked, request, opener)
        if not (flags or {}).get(CAPABILITIES[action], {}).get('enabled'):
            return {**result, 'state': 'OPERATOR_UNAVAILABLE'}
        if action == SELECT:
            fields = {k: args[k] for k in ('attach', 'biz_name') if k in args}
        else:
            fields = {}
        body = canonical({**fields, 'operation': action, 'request_key': key, 'confirm': args['confirm']})
        http, value = request(binding, linked, route, method='POST',
                              headers={'Content-Type': 'application/json'}, data=body.encode(), opener=opener)
    else:
        http, value = request(binding, linked, route + '?' + urlencode(result), opener=opener)
    if http != 200:
        return {**result, 'state': {400: 'INVALID_TOOL_ARGUMENTS', 401: 'WORKSPACE_AUTH_REQUIRED',
                403: 'WORKSPACE_ACCESS_DENIED', 404: 'REQUEST_RECORD_NOT_VISIBLE', 409: 'OPERATION_CONFLICT',
                429: 'RATE_LIMITED'}.get(http, fallback)}
    if value.get('request_key') != key:
        return {**result, 'state': fallback}
    state = value.get('state')
    if state not in ('ACCEPTED', 'UNKNOWN', 'EXPIRED', 'WECHAT_REJECTED'):
        return {**result, 'state': fallback}
    operation = value.get('operation')
    if operation not in (SELECT, FILL) or writing and action != operation:
        return {**result, 'state': fallback}
    result.update(operation=operation, state=state)
    if state == 'ACCEPTED':
        url, expires = value.get('url'), value.get('visible_until')
        if not _displayable(url) or type(expires) is not int or expires <= 0:
            return {'state': fallback, 'request_key': key}
        result.update(url=url, visible_until=expires)
    if state == 'WECHAT_REJECTED' and type(value.get('errcode')) is int and value['errcode'] > 0:
        result['errcode'] = value['errcode']
    return result


def _displayable(url):
    if (not isinstance(url, str) or len(url.encode('utf-8')) > 4096
            or any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c == '\\' for c in url)):
        return False
    try:
        parts = urlsplit(url)
        return (parts.scheme == 'https' and parts.hostname in {'mp.weixin.qq.com', 'weixin.qq.com', 'pay.weixin.qq.com'}
                and parts.username is None and parts.password is None and parts.port in (None, 443)
                and len(parts.path) > 1 and not parts.fragment
                and all(not re.search(r'access[_-]?token|app[_-]?secret|password', key, re.I)
                        for key, _ in parse_qsl(parts.query, keep_blank_values=True)))
    except ValueError:
        return False
