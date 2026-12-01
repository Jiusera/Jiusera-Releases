"""Prepare a temporary group of news articles from a scoped, versioned draft."""
import re
from urllib.parse import urlencode

from .service import canonical

PREPARE = 'prepare_broadcast_news'
STATUS = 'broadcast_news_status'
PERMISSIONS = dict.fromkeys((PREPARE, STATUS), (1, 7, 8, 9, 11, 100))
CAPABILITIES = {PREPARE: 'broadcast_news'}


def specs(action, ref, key, confirm):
    return [
        action(PREPARE, {
            'request_key': key, 'confirm': confirm, 'draft_ref': ref,
            'expected_version': {'type': 'string', 'pattern': '^[a-f0-9]{64}$'},
            'thumb_request_keys': {'type': 'array', 'minItems': 1, 'maxItems': 8, 'items': key},
        }),
        action(STATUS, {'request_key': key}),
    ]


def execute(binding, linked, args, request, opener):
    from .wechat_operator_tools import _capabilities
    preparing = args['action'] == PREPARE
    key = args['request_key']
    out = {'request_key': key}
    route = '/operations/broadcast-news'
    fallback = 'RESULT_UNKNOWN' if preparing else 'WECHAT_READ_UNAVAILABLE'
    if preparing:
        caps = _capabilities(binding, linked, request, opener)
        if not (caps or {}).get(CAPABILITIES[PREPARE], {}).get('enabled'):
            return {**out, 'state': 'OPERATOR_UNAVAILABLE'}
        fields = {field: args[field] for field in (
            'request_key', 'confirm', 'draft_ref', 'expected_version', 'thumb_request_keys')}
        http, value = request(binding, linked, route, method='POST', headers={'Content-Type': 'application/json'},
                              data=canonical(fields).encode(), opener=opener)
    else:
        http, value = request(binding, linked, route + '?' + urlencode(out), opener=opener)
    if http != 200:
        return {**out, 'state': {
            400: 'INVALID_TOOL_ARGUMENTS', 401: 'WORKSPACE_AUTH_REQUIRED', 403: 'WORKSPACE_ACCESS_DENIED',
            404: 'REQUEST_RECORD_NOT_VISIBLE', 409: 'OPERATION_CONFLICT', 429: 'RATE_LIMITED',
        }.get(http, fallback)}
    state = value.get('state')
    preflight = preparing and 'request_key' not in value and state in (
        'SOURCE_CHANGED', 'SOURCE_UNAVAILABLE', 'WECHAT_REJECTED')
    if not preflight and value.get('request_key') != key:
        return {**out, 'state': fallback}
    if state not in ('SOURCE_CHANGED', 'SOURCE_UNAVAILABLE', 'WECHAT_REJECTED', 'UNKNOWN', 'ACCEPTED', 'EXPIRED'):
        return {**out, 'state': fallback}
    if preflight:
        if value.get('reason') in ('ORIGINAL_THUMB_UNVERIFIED', 'NEWS_FIELDS_UNVERIFIED'):
            out['reason'] = value['reason']
    else:
        version = value.get('draft_version')
        count = value.get('article_count')
        if not isinstance(version, str) or not re.fullmatch(r'[a-f0-9]{64}', version) or type(count) is not int or not 1 <= count <= 8:
            return {**out, 'state': fallback}
        if preparing and (version != args['expected_version'] or count != len(args['thumb_request_keys'])):
            return {**out, 'state': fallback}
        out.update(draft_version=version, article_count=count)
        if state == 'ACCEPTED':
            created, until = value.get('created_at'), value.get('ready_until')
            if type(created) is not int or type(until) is not int or min(created, until) <= 0:
                return {**out, 'state': fallback}
            out.update(created_at=created, ready_until=until)
    out['state'] = state
    if type(value.get('errcode')) is int and 0 < value['errcode'] < 1000000:
        out['errcode'] = value['errcode']
    return out
