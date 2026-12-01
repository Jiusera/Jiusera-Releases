"""Account-scoped tag changes and read-only recovery of the original operation."""
from urllib.parse import urlencode

from . import wechat_reader_changes
from .service import canonical
from .wechat_admin_actions import LABEL

TAG_LABEL = {**LABEL, "x-wce-maxUtf8Bytes": 90}

CHANGES = ('create_tag', 'rename_tag', 'delete_tag')
MEMBERSHIP = tuple(wechat_reader_changes.ROUTES)
WRITE_CAPABILITIES = {**dict.fromkeys(CHANGES, 'reader_tag_change'),
                      **dict.fromkeys(MEMBERSHIP, 'reader_membership_change')}
ROUTES = {**dict.fromkeys((*CHANGES, 'tag_change_status'), 'reader-tag-change'),
          'check_tag_change': 'reader-tag-change-check',
          **dict.fromkeys((*MEMBERSHIP, 'membership_change_status'), 'reader-membership-change'),
          'check_membership_change': 'reader-membership-change-check'}


def specs(action, key, confirm):
    result = [action('tag_change_status', {'request_key': key})]
    for operation in CHANGES:
        fields = {'request_key': key, 'confirm': confirm}
        if operation != 'delete_tag':
            fields['name'] = TAG_LABEL
        if operation != 'create_tag':
            fields.update(tag_id={'type': 'integer', 'minimum': 3, 'maximum': 2147483647}, expected_name=TAG_LABEL)
        result.append(action(operation, fields))
        result.append(action('check_tag_change', {**fields, 'operation': {'const': operation, 'type': 'string'}}))
    fields_by_action = wechat_reader_changes.specs(lambda name, fields: fields, key, {}, confirm)
    result.append(action('membership_change_status', {'request_key': key}))
    for operation in MEMBERSHIP:
        fields = fields_by_action[operation]
        if 'expected_tag_name' in fields:
            fields['expected_tag_name'] = {**fields['expected_tag_name'], 'x-wce-maxUtf8Bytes': 120}
        result.append(action(operation, fields))
        result.append(action('check_membership_change', {**fields,
                              'operation': {'const': operation, 'type': 'string'}}))
    return result


def execute(binding, linked, args, request, opener):
    action = args['action']
    key = args['request_key']
    path = '/operations/' + ROUTES[action]
    fields = {k: v for k, v in args.items() if k not in ('action', 'connection_id')}
    for field in ('name', 'expected_name'):
        if field in fields and fields[field].strip() != fields[field]:
            return {'request_key': key, 'state': 'INVALID_TOOL_ARGUMENTS'}
    if 'name' in fields and fields['name'] == fields.get('expected_name'):
        return {'request_key': key, 'state': 'INVALID_TOOL_ARGUMENTS'}
    if 'indices' in fields and len(set(fields['indices'])) != len(fields['indices']):
        return {'request_key': key, 'state': 'READER_SELECTION_INVALID'}
    if action in ('tag_change_status', 'membership_change_status'):
        http, value = request(binding, linked, path + '?' + urlencode({'request_key': key}), opener=opener)
    else:
        if action in WRITE_CAPABILITIES:
            fields['operation'] = action
        http, value = request(binding, linked, path, method='POST', headers={'Content-Type': 'application/json'},
                              data=canonical(fields).encode(), opener=opener)
    fallback = 'RESULT_UNKNOWN' if action in WRITE_CAPABILITIES else 'WECHAT_READ_UNAVAILABLE'
    out = {'request_key': key}
    if http == 404 and action in (*MEMBERSHIP, 'check_membership_change'):
        return {**out, 'state': 'READER_PAGE_OR_REQUEST_UNAVAILABLE',
                'recovery': 'CHECK_ORIGINAL_KEY_AND_RESELECT_SAME_READERS'}
    if http not in (200, 201):
        return {**out, 'state': {400: 'INVALID_TOOL_ARGUMENTS', 401: 'WORKSPACE_AUTH_REQUIRED',
                403: 'WORKSPACE_ACCESS_DENIED', 404: 'REQUEST_RECORD_NOT_VISIBLE',
                409: 'OPERATION_CONFLICT', 429: 'RATE_LIMITED'}.get(http, fallback)}
    state = value.get('state')
    if not isinstance(state, str):
        return {**out, 'state': fallback}
    preflight = action in WRITE_CAPABILITIES and 'request_key' not in value and state in (
        'SOURCE_CHANGED', 'TARGET_EXISTS', 'WECHAT_REJECTED')
    if not preflight and (value.get('request_key') != key or state not in (
            'OBSERVED', 'ACCEPTED_UNVERIFIED', 'UNKNOWN', 'WECHAT_REJECTED')):
        return {**out, 'state': fallback}
    out['state'] = state
    for field in ('errcode', 'readback_errcode', 'tag_id'):
        if type(value.get(field)) is int and 0 <= value[field] < 2**32:
            out[field] = value[field]
    if value.get('readback') in ('MATCH', 'DIFFERENT', 'UNAVAILABLE', 'PAGE_LIMIT', 'UNVERIFIED'):
        out['readback'] = value['readback']
    return out
