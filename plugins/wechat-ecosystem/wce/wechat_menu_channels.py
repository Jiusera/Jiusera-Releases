"""Explicit account-scoped conditional menus and short information keys."""
from hashlib import sha256
import re
import time

from .contracts import WCEError
from .draft_group_wire import digest
from .http_transport import MAX_BODY, TransportFailure
from .publication_lock import draft_writer
from .wechat_admin_actions import MENU, clean_menu
from .wechat_content import _at_send, _finish, _operation, _request, _reserve, public

READS = {'inspect_menu_set', 'preview_menu_for_reader', 'resolve_short_information'}
WRITES = {'add_conditional_menu', 'remove_conditional_menu', 'remove_all_menus', 'create_short_information'}
JOURNAL_READS = {'resolve_short_information'}

def actions(action, key, handle, confirm):
    write = {'request_key': key, 'confirm': confirm}
    retry = {'retry_from': handle}
    menu_write = {**write, 'expected_menu_set': {'type': 'string', 'pattern': '^[a-f0-9]{64}$'}}
    return {
        'inspect_menu_set': action('inspect_menu_set', {}),
        'preview_menu_for_reader': action('preview_menu_for_reader', {
            'reader_id': {'type': 'string', 'minLength': 1, 'maxLength': 128}}),
        'add_conditional_menu': action('add_conditional_menu', {**menu_write, 'buttons': MENU}, {
            **retry, 'tag_id': {'type': 'integer', 'minimum': 0, 'maximum': 2**31-1},
            'platform': {'type': 'string', 'enum': ['ios', 'android', 'other']}}),
        'remove_conditional_menu': action('remove_conditional_menu', {**menu_write,
            'menu_id': {'type': 'string', 'pattern': '^[1-9][0-9]{0,19}$'}}, retry),
        'remove_all_menus': action('remove_all_menus', {**menu_write,
            'confirm_default_and_all_conditional': confirm}, retry),
        'create_short_information': action('create_short_information', {**write,
            'information': {'type': 'string', 'minLength': 1, 'maxLength': 4096},
            'expires_in': {'type': 'integer', 'minimum': 1, 'maximum': 2592000}}, {**retry, 'renew_from': handle}),
        'resolve_short_information': action('resolve_short_information', {'operation_handle': handle}),
    }

def menu_id(raw):
    if type(raw) not in (str, int) or not re.fullmatch('[1-9][0-9]{0,19}', str(raw)):
        raise WCEError('WECHAT_MENU_ID_UNVERIFIED')
    return str(raw)

def menu_snapshot(client):
    from .wechat_content_ops import _delivery_value, _get, _menu_buttons, _observed
    value = _delivery_value(_get(client, '/cgi-bin/menu/get'), client, MAX_BODY)
    client.guard()
    if value.get('errcode') == 46003:
        value = {'menu': {'button': []}}
    if value.get('errcode'):
        return _observed(value)
    default = value.get('menu')
    conditional = value.get('conditionalmenu', [])
    if type(default) is not dict or type(conditional) is not list:
        raise WCEError('WECHAT_MENU_UNVERIFIED')
    base = _menu_buttons(default.get('button'), 3)
    items = []
    seen = set()
    for m in conditional:
        if type(m) is not dict or type(m.get('matchrule')) is not dict:
            raise WCEError('WECHAT_MENU_UNVERIFIED')
        ident = menu_id(m.get('menuid'))
        if ident in seen:
            raise WCEError('WECHAT_MENU_ID_UNVERIFIED')
        seen.add(ident)
        rules = {k: str(m['matchrule'][k]) for k in ('tag_id', 'client_platform_type')
                 if type(m['matchrule'].get(k)) in (int,str)}
        items.append({'menu_id': ident, 'items': _menu_buttons(m.get('button'), 3),
                      'active_rule_fields': rules})
    if conditional and not base:
        raise WCEError('WECHAT_MENU_UNVERIFIED')
    return _observed(value, items=base, conditional=items,
                     expected_menu_set=digest([client.binding_sha, default, conditional]))

def execute(db, client, args, action):
    from .wechat_content_ops import _delivery_value, _menu_buttons, _observed, _post
    if action == 'inspect_menu_set':
        return menu_snapshot(client)
    if action == 'preview_menu_for_reader':
        value = _delivery_value(_post(client, '/cgi-bin/menu/trymatch', {'user_id': args['reader_id']}), client, MAX_BODY)
        client.guard()
        if value.get('errcode'):
            return _observed(value)
        return _observed(value, items=_menu_buttons(value.get('button'), 3))
    if action == 'resolve_short_information':
        row = _operation(db, client.policy, handle=args['operation_handle'])
        if (row['kind'] != 'create_short_information' or row['state'] != 'COMPLETED'
                or row['binding_sha256'] != client.binding_sha):
            raise WCEError('WECHAT_SHORT_INFORMATION_UNAVAILABLE')
        key = row['result']['short_key']
        v = _delivery_value(_post(client, '/cgi-bin/shorten/fetch', {'short_key': key}), client)
        client.guard()
        if v.get('errcode'):
            return _observed(v)
        text, start, ttl = v.get('long_data'), v.get('create_time'), v.get('expire_seconds')
        if (type(text) is not str or sha256(text.encode()).hexdigest() != row['intent']['information_sha256']
                or type(start) is not int or start <= 0 or type(ttl) is not int or not 0 <= ttl <= 2592000):
            raise WCEError('WECHAT_SHORT_INFORMATION_UNVERIFIED')
        return _observed(v, information=text, create_time=start, expire_seconds=ttl)
    if action == 'create_short_information':
        text = args['information']
        if len(text.encode()) > 4096:
            raise WCEError('WECHAT_SHORT_INFORMATION_TOO_LARGE')
        payload = {'long_data': text, 'expire_seconds': args['expires_in']}
        intent = {'information_sha256': sha256(text.encode()).hexdigest(), 'expires_in': args['expires_in'],
                  'renew_from': args.get('renew_from')}
        if args.get('renew_from'):
            previous = _operation(db, client.policy, handle=args['renew_from'])
            if (previous['kind'] != action or previous['state'] != 'COMPLETED'
                    or previous['binding_sha256'] != client.binding_sha
                    or previous['intent'].get('information_sha256') != intent['information_sha256']
                    or time.time() <= previous['result'].get('renew_after', float('inf'))):
                raise WCEError('WECHAT_SHORT_INFORMATION_RENEW_UNAVAILABLE')
        route = '/cgi-bin/shorten/gen'
    elif action == 'add_conditional_menu':
        rule = {}
        if 'tag_id' in args:
            rule['tag_id'] = str(args['tag_id'])
        if 'platform' in args:
            rule['client_platform_type'] = {'ios':'1', 'android':'2', 'other':'3'}[args['platform']]
        if not rule:
            raise WCEError('WECHAT_MENU_MATCH_RULE_REQUIRED')
        payload = {'button': clean_menu(args['buttons']), 'matchrule': rule}
        intent = {'payload': payload, 'expected_menu_set': args['expected_menu_set']}
        route = '/cgi-bin/menu/addconditional'
    elif action == 'remove_conditional_menu':
        payload = {'menuid': args['menu_id']}
        intent = {'payload': payload, 'expected_menu_set': args['expected_menu_set']}
        route = '/cgi-bin/menu/delconditional'
    elif action == 'remove_all_menus':
        payload = {}
        intent = {'expected_menu_set': args['expected_menu_set'], 'default_and_all_conditional': True}
        route = '/cgi-bin/menu/delete'
    else:
        raise WCEError('INVALID_TOOL_ARGUMENTS')
    with draft_writer(client.policy.root, client.policy.data['appid']):
        prior = None
        if args.get('retry_from'):
            prior = _operation(db, client.policy, handle=args['retry_from'])
            prior_intent = {k:v for k,v in prior['intent'].items() if k != 'retry_from'}
            allowed = prior['state'] == 'REJECTED' or (action == 'add_conditional_menu' and prior['state'] == 'COMPLETED')
            if not allowed or prior['kind'] != action or prior_intent != intent:
                raise WCEError('WECHAT_CHANNEL_RETRY_SOURCE_INVALID')
            intent['retry_from'] = prior['operation_handle']
        existing_key = db.execute('SELECT handle FROM request_keys WHERE key=?', (args['request_key'],)).fetchone()
        if not existing_key:
            unresolved = db.execute("""SELECT handle FROM operations
                WHERE json_extract(row_json,'$.kind')=?
                  AND json_extract(row_json,'$.binding_sha256')=?
                  AND json_extract(row_json,'$.state')='UNKNOWN'""",
                (action, client.binding_sha)).fetchall()
            for (handle,) in unresolved:
                old = _operation(db, client.policy, handle=handle)
                if all(old['intent'].get(k) == value for k,value in intent.items()
                       if k not in ('retry_from','expected_menu_set')):
                    return public(old)
        row = _reserve(db, client.policy, args['request_key'], action, intent)
        if row['state'] != 'PREPARED':
            return public(row)
        if action != 'create_short_information':
            current = menu_snapshot(client)
            if current['state'] == 'REJECTED':
                return _finish(db, client, row, 'REJECTED', error_code=current['error_code'])
            if current['expected_menu_set'] != args['expected_menu_set']:
                return _finish(db, client, row, 'SOURCE_CHANGED')
            if (prior and prior['state'] == 'COMPLETED'
                    and any(m['menu_id'] == prior['result']['menu_id'] for m in current['conditional'])):
                return _finish(db, client, row, 'SOURCE_CHANGED')
            if not current['items']:
                return _finish(db, client, row, 'SOURCE_CHANGED')
            if action == 'remove_conditional_menu' and not any(m['menu_id'] == args['menu_id'] for m in current['conditional']):
                return _finish(db, client, row, 'SOURCE_CHANGED')
        request = _request(route, payload, client.secret, method='GET' if action == 'remove_all_menus' else 'POST')
        raw = client.send(request, before_http=lambda: _at_send(db,row), capability='draft_save')
        if isinstance(raw, TransportFailure):
            return public(row)
        try:
            reply = _delivery_value(raw, client)
        except WCEError:
            return public(row)
        if reply.get('errcode'):
            return _finish(db, client, row, 'REJECTED', error_code=reply['errcode'])
        if action == 'add_conditional_menu':
            try:
                ident = menu_id(reply.get('menuid'))
            except WCEError:
                return public(row)
            result = {'menu_id': ident}
        elif action == 'create_short_information':
            short = reply.get('short_key')
            if type(short) is not str or not short or len(short) > 256 or reply.get('errcode') != 0:
                return public(row)
            result = {'short_key': short, 'renew_after': int(time.time()) + args['expires_in'] + 1}
        else:
            if reply.get('errcode') != 0:
                return public(row)
            result = {'removed': 'default_and_all_conditional' if action == 'remove_all_menus' else args['menu_id']}
        return _finish(db, client, row, 'COMPLETED', result=result)
