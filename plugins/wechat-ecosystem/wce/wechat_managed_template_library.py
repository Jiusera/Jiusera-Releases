"""Manage one scanned account's ordinary and subscription template libraries."""
import re
from urllib.parse import urlencode

from . import wechat_template_changes as direct
from .service import canonical

ORDINARY = (7, 100, 101)
SUBSCRIPTION = (18, 89)
STATUS = 'template_library_change_status'
PERMISSIONS = {
    **{name: SUBSCRIPTION if 'subscription' in name else ORDINARY for name in direct.ROUTES},
    'plan_template_industries': ORDINARY,
    'template_library_snapshot': ORDINARY + SUBSCRIPTION,
    STATUS: ORDINARY + SUBSCRIPTION,
}
CAPABILITIES = {
    name: 'template_library_subscription' if 'subscription' in name else 'template_library_ordinary'
    for name in direct.ROUTES
}


def specs(action, ref, key, confirm):
    # Keep the established ordinary and subscription template fields across both account types.
    fields = direct.specs(lambda name, required: required, key, ref, confirm)
    fields['apply_template_industries']['confirm_remove_old_templates'] = confirm
    fields['select_subscription_template']['scene'] = {'type':'string', 'minLength':1, 'maxLength':15}
    return [action(name, {'request_key':key} if name == STATUS else fields[name]) for name in PERMISSIONS]


def _items(rows, family):
    if type(rows) is not list or len(rows) > 1000:
        raise ValueError
    identifier = 'template_id' if family == 'ordinary' else 'priTmplId'
    templates = []
    seen = set()
    for row in rows:
        value = row[identifier]
        if (not isinstance(value, str) or not re.fullmatch(direct.REF['pattern'], value)
                or value in seen or type(row['title']) is not str):
            raise ValueError
        seen.add(value)
        item = {identifier:value, 'title':row['title']}
        if family == 'subscription':
            kind = row['type']
            if type(kind) is not int or kind < 0:
                raise ValueError
            item['type'] = kind
        templates.append(item)
    return templates


def _industries(rows):
    if type(rows) is not list or len(rows) != 2:
        raise ValueError
    output = []
    for row in rows:
        item = {key:row[key] for key in ('first_class','second_class')}
        if not all(type(text) is str and text for text in item.values()):
            raise ValueError
        output.append(item)
    return output


def _snapshot(action, args, value):
    revision = value['revision']
    if not isinstance(revision, str) or not re.fullmatch(direct.REV['pattern'], revision):
        raise ValueError
    out = {'state':'OBSERVED', 'revision':revision}
    if action == 'template_library_snapshot':
        if value['family'] != args['family']:
            raise ValueError
        return {**out, 'family':args['family'], 'items':_items(value['items'], args['family'])}
    current, requested = _industries(value['current']), _industries(value['requested'])
    for item, code in zip(requested, (args['primary'], args['secondary'])):
        if (item['first_class'], item['second_class']) != direct.INDUSTRIES[code]:
            raise ValueError
    if (value['impact'] != 'WECHAT_REMOVES_TEMPLATES_FROM_PREVIOUS_INDUSTRY'
            or type(value['monthly_changes_allowed']) is not int or value['monthly_changes_allowed'] != 1
            or value['remaining_changes'] is not None):
        raise ValueError
    return {**out, 'current':current, 'requested':requested,
            'templates_exposed_to_change':_items(value['templates_exposed_to_change'], 'ordinary'),
            'impact':value['impact'], 'monthly_changes_allowed':1, 'remaining_changes':None}


def execute(binding, linked, args, request, opener):
    from .wechat_operator_tools import _capabilities
    action = args['action']
    write = action in CAPABILITIES
    key = args.get('request_key')
    out = {'request_key':key} if key is not None else {}
    fallback = 'RESULT_UNKNOWN' if write else 'WECHAT_READ_UNAVAILABLE'
    fields = {k:v for k,v in args.items() if k not in ('action', 'connection_id')}
    if write:
        available = _capabilities(binding, linked, request, opener)
        if not (available or {}).get(CAPABILITIES[action], {}).get('enabled'):
            return {**out, 'state':'OPERATOR_UNAVAILABLE'}
        fields['operation'] = action
        http, value = request(binding, linked, '/operations/template-library-change', method='POST',
                              data=canonical(fields).encode(), headers={'Content-Type':'application/json'}, opener=opener)
    else:
        routes = {'template_library_snapshot':'template-library', 'plan_template_industries':'template-industry-plan',
                  STATUS:'template-library-change'}
        http, value = request(binding, linked, '/operations/'+routes[action]+'?'+urlencode(fields), opener=opener)
    if http != 200:
        return {**out, 'state':{400:'INVALID_TOOL_ARGUMENTS', 401:'WORKSPACE_AUTH_REQUIRED',
                 403:'WORKSPACE_ACCESS_DENIED', 404:'REQUEST_RECORD_NOT_VISIBLE' if action == STATUS else 'OPERATOR_UNAVAILABLE',
                 409:'OPERATION_CONFLICT', 429:'RATE_LIMITED'}.get(http, fallback)}
    state = value.get('state')
    preflight = write and 'request_key' not in value and state in ('WECHAT_REJECTED', 'SOURCE_CHANGED')
    if key is not None and not preflight and value.get('request_key') != key:
        return {**out, 'state':fallback}
    if state == 'WECHAT_REJECTED':
        code = value.get('errcode')
        if type(code) is int and code > 0:
            return {**out, 'state':state, 'errcode':code}
        return {**out, 'state':fallback}
    if action in direct.READS:
        try:
            if state == 'OBSERVED':
                return _snapshot(action, args, value)
        except (TypeError, KeyError, ValueError):
            pass
        return {'state':fallback}
    if state not in ('SOURCE_CHANGED', 'UNKNOWN', 'ACCEPTED_UNVERIFIED', 'OBSERVED'):
        return {**out, 'state':fallback}
    out['state'] = state
    if value.get('readback') in ('MATCH', 'DIFFERENT', 'UNAVAILABLE', 'UNATTRIBUTED'):
        out['readback'] = value['readback']
    identifier = value.get('template_id')
    if isinstance(identifier, str) and re.fullmatch(direct.REF['pattern'], identifier):
        out['template_id'] = identifier
    return out
