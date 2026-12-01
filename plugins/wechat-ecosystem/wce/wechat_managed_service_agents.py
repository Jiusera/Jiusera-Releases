"""Manage customer-service seats using this scanned account's observed directory."""
import base64
import binascii
import re
from urllib.parse import urlencode

from .contracts import WCEError
from .local_preparation import image_check
from .service import canonical

STATUS = 'service_agent_change_status'
BROAD = (1, 6, 19, 100, 101)
PROFILE = (1, 6, 100, 101)
CAPABILITIES = {
    **dict.fromkeys(('add_service_agent', 'remove_service_agent', 'invite_service_worker'), 'service_agent_change'),
    **dict.fromkeys(('rename_service_agent', 'set_service_avatar'), 'service_agent_profile_change'),
}
PERMISSIONS = {action:PROFILE if flag=='service_agent_profile_change' else BROAD for action,flag in CAPABILITIES.items()}
PERMISSIONS[STATUS] = BROAD
IMAGE_MAX = 700 * 1024
NICK = {'type':'string', 'minLength':1, 'maxLength':16}


def specs(action, ref, key, confirm):
    common = {'request_key':key, 'confirm':confirm}
    target = {**common, 'agent_ref':{'type':'string','pattern':'^[a-f0-9]{64}$'}, 'expected_nickname':NICK}
    return [
        action('add_service_agent', {**common, 'prefix':{'type':'string','pattern':'^[A-Za-z0-9_]{1,10}$'}, 'nickname':NICK}),
        action('remove_service_agent', target),
        action('rename_service_agent', {**target, 'nickname':NICK}),
        action('invite_service_worker', {**target, 'worker_wechat':{'type':'string','pattern':'^[A-Za-z0-9_-]{1,64}$'}}),
        action('set_service_avatar', {**target, 'mime_type':{'type':'string','enum':['image/png','image/jpeg']},
                                     'base64':{'type':'string','minLength':4,'maxLength':4*((IMAGE_MAX+2)//3)}}),
        action(STATUS, {'request_key':key}),
    ]


def execute(binding, linked, args, request, opener):
    from .wechat_operator_tools import _capabilities
    action, key = args['action'], args['request_key']
    out = {'request_key':key}
    status = action == STATUS
    path = '/operations/service-agent-change'
    fallback = 'WECHAT_READ_UNAVAILABLE' if status else 'RESULT_UNKNOWN'
    if status:
        http, value = request(binding, linked, path+'?'+urlencode(out), opener=opener)
    else:
        if action == 'set_service_avatar':
            try:
                raw = base64.b64decode(args['base64'], validate=True)
                if len(raw) > IMAGE_MAX or base64.b64encode(raw).decode('ascii') != args['base64']:
                    raise ValueError
                image_check(raw, args['mime_type'])
            except (ValueError, binascii.Error, WCEError):
                return {**out, 'state':'INVALID_LOCAL_IMAGE'}
        caps = _capabilities(binding, linked, request, opener)
        if not (caps or {}).get(CAPABILITIES[action], {}).get('enabled'):
            return {**out, 'state':'OPERATOR_UNAVAILABLE'}
        fields = {k:v for k,v in args.items() if k not in ('action','connection_id')}
        fields['operation'] = action
        http, value = request(binding, linked, path, method='POST', headers={'Content-Type':'application/json'},
                              data=canonical(fields).encode(), opener=opener)
    if http != 200:
        return {**out, 'state':{400:'INVALID_TOOL_ARGUMENTS', 401:'WORKSPACE_AUTH_REQUIRED', 403:'WORKSPACE_ACCESS_DENIED',
                404:'REQUEST_RECORD_NOT_VISIBLE' if status else 'SERVICE_AGENT_NOT_VISIBLE', 409:'OPERATION_CONFLICT',
                413:'IMAGE_TOO_LARGE', 415:'INVALID_LOCAL_IMAGE', 429:'RATE_LIMITED'}.get(http, fallback)}
    state = value.get('state')
    preflight = not status and 'request_key' not in value and state in ('WECHAT_REJECTED','SOURCE_CHANGED','SOURCE_UNAVAILABLE')
    if not preflight and value.get('request_key') != key:
        return {**out, 'state':fallback}
    if state not in ('SOURCE_UNAVAILABLE','SOURCE_CHANGED','WECHAT_REJECTED','ACCEPTED','ACCEPTED_UNVERIFIED','OBSERVED','UNKNOWN'):
        return {**out, 'state':fallback}
    if state=='ACCEPTED' and (action not in (STATUS,'invite_service_worker') or value.get('readback')!='WORKER_ACCEPTANCE_UNVERIFIED'):
        return {**out, 'state':fallback}
    if action in ('set_service_avatar','invite_service_worker') and state=='OBSERVED':
        return {**out, 'state':fallback}
    out['state'] = state
    for field, choices in (
        ('reason', ('ACCOUNT_ALIAS_UNVERIFIED','SEAT_LIMIT_REACHED','ACTIVE_CUSTOMER_SESSIONS','SEAT_BOUND_OR_INVITED')),
        ('readback', ('MATCH','DIFFERENT','UNAVAILABLE','UNVERIFIED','WORKER_ACCEPTANCE_UNVERIFIED',
                      'REFERENCE_CHANGED','REFERENCE_OBSERVED','REFERENCE_UNCHANGED')),
    ):
        if value.get(field) in choices:
            out[field] = value[field]
    if type(value.get('errcode')) is int and 0 < value['errcode'] < 1000000:
        out['errcode'] = value['errcode']
    if isinstance(value.get('agent_ref'), str) and re.fullmatch(r'[a-f0-9]{64}', value['agent_ref']):
        out['agent_ref'] = value['agent_ref']
    if value.get('image_bytes_verified') is False:
        out['image_bytes_verified'] = False
    return out
