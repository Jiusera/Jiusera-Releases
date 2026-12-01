"""The fixed managed-WeChat routes shared by the settings, production and app card."""
import re
from urllib.parse import urlencode

from .prepared_contracts import strict_validate
from .service import canonical, digest
from .tools import schema
from .wechat_authorized_drafts import CONNECTION, REF, SHA

TOOL = 'wce.ui.wechat.daily_delivery_policy'
MODES = ('MANUAL', 'AUTOMATIC')
POLICY = '/operations/daily-broadcast-policy'
MANUAL = '/operations/daily-manual-broadcast'
AUTO = '/operations/daily-auto-broadcast'
BATCH = '/operations/daily-production-batch'
PREVIEW = '/operations/daily-targeted-preview'
INTAKE = '/operations/daily-targeted-preview-intake'
REVISION = {'type': 'string', 'pattern': r'^[A-Za-z0-9_-]{1,128}$'}


def _policy_schema():
    common = {'connection_id': CONNECTION}
    def change(action, update):
        return schema({**common, 'action': {'const': action, 'type': 'string'},
                       'expected_revision': REVISION, **update})
    from . import wechat_saved_audience as audience
    def preference(name,fields=None):
        required = fields or {}
        if name == audience.SET:
            required = {**required,'expected_selection_revision':{'type':'string','pattern':'^[a-f0-9]{64}$'}}
        return schema({**common,'action':{'const':name,'type':'string'},**required})
    return {'oneOf': [
        *audience.specs(preference),
        schema({**common, 'action': {'const': 'read', 'type': 'string'}}),
        change('mode', {'mode': {'type': 'string', 'enum': list(MODES)},
                        'confirm_automatic': {'type': 'boolean'}}),
        change('enabled', {'enabled': {'type': 'boolean'}}),
    ]}


def descriptor():
    return {'name': TOOL, 'title': '本号群发操作模式', 'inputSchema': _policy_schema(),
            'description': 'Read or explicitly change this account’s mode or push setting from its settings form.',
            '_meta': {'ui': {'visibility': ['app']}}}


def request(binding, linked, path, *, query=None, fields=None, opener=None):
    from .wechat_managed_write import _request
    if query:
        path += '?' + urlencode(query)
    if fields is None:
        return _request(binding, linked, path, opener=opener)
    return _request(binding, linked, path, method='POST', opener=opener,
                    data=canonical(fields).encode(), headers={'Content-Type': 'application/json'})


def _policy(linked, code, row):
    if code != 200 or row.get('state') != 'OBSERVED' or row.get('generation') != linked['generation']:
        return None
    if row.get('mode') not in MODES or type(row.get('enabled')) is not bool:
        return None
    revision = row.get('revision')
    if not isinstance(revision, str) or not re.fullmatch(REVISION['pattern'], revision):
        return None
    return row


def policy(binding, linked, opener=None):
    return _policy(linked,*request(binding,linked,POLICY,opener=opener))


def policy_view(row,binding,linked,opener):
    result = {name: row[name] for name in ('state', 'mode', 'enabled', 'revision')}
    if row.get('read_only') is True:
        result['read_only']=True
    if row['mode'] == 'AUTOMATIC' and row['enabled']:
        code,caps = request(binding,linked,'/capabilities',query={'audience_settings':1},opener=opener)
        current = (caps.get('broadcast_saved_audiences') or {}).get('current')
        if code==200 and caps.get('generation')==linked['generation'] and isinstance(current,dict):
            if current.get('state')=='SAVED' and current.get('availability')=='AVAILABLE':
                result['automation'] = 'ACTIVE' if current.get('audience_ref')==row.get('audience_ref') else 'REARM_REQUIRED'
            else:
                result['automation'] = 'AUDIENCE_UNAVAILABLE'
        else:
            result['automation'] = 'AUDIENCE_UNAVAILABLE'
    return result


def call_policy(binding, linked, args, opener=None):
    strict_validate(args, _policy_schema())
    code, row = request(binding,linked,POLICY,opener=opener)
    current = _policy(linked,code,row)
    if current is None:
        return {'state': 'LEGACY_POLICY_UNAVAILABLE' if code == 404 else 'POLICY_UNAVAILABLE'}
    action = args['action']
    from . import wechat_saved_audience as audience
    if current.get('read_only') is True and action not in ('read',audience.STATUS):
        return {'state':'POLICY_READ_ONLY'}
    if action in (audience.STATUS,audience.SET):
        from .wechat_managed_write import _request
        def site(bound,account,path,**options):
            options.setdefault('opener',opener)
            return _request(bound,account,path,**options)
        return audience.preferences(binding,linked,args,site)
    observed = policy_view(current,binding,linked,opener)
    if action == 'read':
        return observed
    if args['expected_revision'] != current['revision']:
        return {**observed, 'state': 'POLICY_CHANGED'}
    if action == 'mode' and args['mode'] == 'AUTOMATIC' and not args['confirm_automatic']:
        return {'state': 'AUTOMATIC_CONFIRMATION_REQUIRED'}
    value = args[action]
    rearm = action=='mode' and value=='AUTOMATIC' and observed.get('automation')=='REARM_REQUIRED'
    if value == current[action] and not rearm:
        return observed
    key = 'daily-policy-' + digest([linked['generation'], current['revision'], action, value])[:40]
    _, result = request(binding, linked, POLICY, fields={'request_key': key, 'confirm': True,
                        'expected_revision': current['revision'], action: value}, opener=opener)
    fresh = policy(binding, linked, opener)
    if fresh is not None and fresh[action] == value and (not rearm or fresh['revision']!=current['revision']):
        return policy_view(fresh,binding,linked,opener)
    state = result.get('state')
    return {'state': state if state in ('AUDIENCE_UNAVAILABLE', 'POLICY_CHANGED', 'AUTOMATIC_UNAVAILABLE')
            else 'POLICY_WRITE_UNVERIFIED'}


def draft_fields(draft):
    ref = draft.get('draft_ref')
    version = draft.get('document_version')
    projection = draft.get('expected_projection_sha256')
    if (draft.get('state') != 'OBSERVED' or draft.get('article_count') != 8
            or not isinstance(ref, str) or not REF.fullmatch(ref)
            or not isinstance(version, str) or not SHA.fullmatch(version)
            or not isinstance(projection, str) or not SHA.fullmatch(projection)):
        return None
    return {'draft_ref': ref, 'expected_version': version, 'expected_projection_sha256': projection}


def dispatch_receipt(code, row, key):
    if row.get('request_key') != key or row.get('state') not in (
            'ACCEPTED', 'UNKNOWN', 'RESULT_UNKNOWN', 'WECHAT_REJECTED', 'NOT_SENT', 'AWAITING_ADMIN', 'PROCESSING',
            'PLATFORM_REJECTED', 'PLATFORM_FAILED', 'BROADCAST_PENDING', 'SENDING',
            'BROADCAST_SENT', 'BROADCAST_FAILED', 'BROADCAST_DELETED', 'AUDIENCE_UNAVAILABLE',
            'AUDIENCE_CHANGED', 'SOURCE_CHANGED', 'POLICY_CHANGED', 'ALREADY_REQUESTED'):
        return {'state': 'RESULT_UNKNOWN', 'request_key': key}
    result = {'state': row['state'], 'request_key': key}
    for field in ('attempt_id', 'msg_id'):
        value = row.get(field)
        if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,128}', value):
            result[field] = value
    if type(row.get('error_code', row.get('errcode'))) is int:
        result['error_code'] = row.get('error_code', row.get('errcode'))
    if row.get('dispatch') == 'PRE_OUTBOX_REJECTED' and code in (200, 409, 422):
        result['dispatch'] = 'PRE_OUTBOX_REJECTED'
    return result
