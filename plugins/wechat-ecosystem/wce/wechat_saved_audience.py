"""Persist the selected recipient scope alongside the account's existing push switch."""
import re
from secrets import token_hex
from urllib.parse import urlencode

from .own_connection_policy import atomic_write, locked, read_optional
from .service import canonical, digest
from .tools import schema
from .wechat_default_broadcast import account_path
from .wechat_reader_queries import INDEX, PAGE, TAG

STATUS = 'broadcast_audience_status'
SET = 'set_broadcast_audience'
ALL = 'ALL_FOLLOWERS'
REFERENCE = re.compile(r'[0-9a-f]{48}')


def specs(action):
    def select(kind, fields):
        return action(SET, {'audience': {'type': 'string', 'const': kind}, **fields})
    return [action(STATUS), select(ALL, {}), select('TAG', {'tag_id': TAG}),
            select('RECIPIENTS', {'selections': {'type': 'array', 'minItems': 2, 'maxItems': 10000,
                    'uniqueItems': True, 'items': schema({'page_ref': PAGE, 'index': INDEX})}})]


def saved(path):
    document = read_optional(path.with_suffix('.audience.json'))
    if document is None:
        return {'kind': ALL}
    return document


def public(record):
    return {key: record[key] for key in ('kind', 'tag_id', 'name', 'count', 'selection_revision')
            if key in record}


def availability(record, linked, options, items):
    kind = record.get('kind')
    if 'generation' in record and record['generation'] != linked['generation']:
        return 'INVALID'
    if kind == ALL:
        return 'AVAILABLE' if options['all'] else 'UNAVAILABLE'
    item = next((row for row in items if row.get('audience_ref') == record.get('ref')
                 and row.get('audience') == kind), None)
    if item is None or item.get('state') == 'INVALID':
        return 'INVALID'
    if item.get('state') != 'AVAILABLE':
        return 'UNAVAILABLE'
    if kind == 'TAG' and any(tag['id'] == record.get('tag_id') for tag in options['tags']):
        return 'AVAILABLE'
    if kind == 'RECIPIENTS' and options['recipients']:
        return 'AVAILABLE'
    return 'UNAVAILABLE'


def eligible_modes(linked, caps, *, preference_only=False):
    settings = caps.get('broadcast_saved_audiences')
    allowed = 7 in linked['funcInfo'] and caps.get('actions', {}).get('broadcast', {}).get('enabled') is True
    if preference_only:
        flags = caps.get('operator_actions')
        pref = flags.get('broadcast_audience_settings') if isinstance(flags, dict) else None
        allowed = (7 in linked['funcInfo'] and isinstance(pref, dict)
                   and pref.get('enabled') is True and pref.get('permission') is True
                   and isinstance(settings, dict))
    if settings is None:
        info = linked.get('authorizerInfo') or {}
        verified = (type(info.get('verifyTypeId')) is int and info['verifyTypeId'] == 0
                    and type(info.get('serviceTypeId')) is int and info['serviceTypeId'] in (0, 1, 2))
        return {ALL: allowed and verified, 'TAG': False, 'RECIPIENTS': False}
    settings = settings if isinstance(settings, dict) else {}
    qualification = settings.get('qualification') or {}
    modes = settings.get('modes') or {}
    def enabled(kind):
        flag = modes.get(kind) if isinstance(modes, dict) else None
        return isinstance(flag, dict) and flag.get('enabled') is True and flag.get('permission') is True
    certified = (isinstance(qualification, dict) and qualification.get('state') == 'ELIGIBLE'
                 and qualification.get('wechat_certified') is True
                 and qualification.get('account_type') in ('SUBSCRIPTION', 'SERVICE'))
    all_enabled = allowed and certified and enabled(ALL)
    readers = all_enabled and bool({2, 100}.intersection(linked['funcInfo']))
    return {ALL: all_enabled, 'TAG': readers and enabled('TAG'),
            'RECIPIENTS': readers and enabled('RECIPIENTS') and qualification.get('account_type') == 'SERVICE'}


def load_options(binding, linked, request, opener):
    code, caps = request(binding, linked, '/capabilities', opener=opener)
    return options_from_caps(binding, linked, request, opener, code, caps)


def options_from_caps(binding, linked, request, opener, code, caps, *, preference_only=False):
    if (code != 200 or caps.get('state') != 'OBSERVED' or type(caps.get('generation')) is not int
            or caps['generation'] != linked['generation'] or not isinstance(caps.get('actions'), dict)):
        return None
    modes = eligible_modes(linked, caps, preference_only=preference_only)
    options = {'all': modes[ALL], 'tags': [], 'recipients': modes['RECIPIENTS']}
    settings = caps.get('broadcast_saved_audiences')
    if settings is None:
        return options, [], 'UNAVAILABLE'
    if not isinstance(settings, dict):
        return None
    items = settings.get('items')
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        return None
    if modes['TAG']:
        http, result = request(binding, linked, '/operations/tags', opener=opener)
        if http == 200 and result.get('state') == 'OBSERVED' and isinstance(result.get('items'), list):
            options['tags'] = [{'id': row['id'], 'name': row['name']} for row in result['items']
                               if isinstance(row, dict) and type(row.get('id')) is int
                               and isinstance(row.get('name'), str)]
    qualification = settings.get('qualification') or {}
    return options, items, qualification.get('state', 'UNAVAILABLE')


def settings(binding, linked, args, request, opener):
    path = account_path(binding, linked)
    with locked(path.with_suffix('.lock')):
        stored = read_optional(path.with_suffix('.audience.json'))
        record = stored if stored is not None else {'kind': ALL}
        audience_saved = stored is not None
        choices = load_options(binding, linked, request, opener)
        if choices is None:
            if args['action'] == STATUS:
                # The local selection is known even when its current eligibility cannot be read.
                return {'state':'OBSERVED', 'audience':public(record), 'audience_availability':'UNAVAILABLE',
                        'options':{'all':False,'tags':[],'recipients':False}, 'needs_reselection':False,
                        'audience_saved': audience_saved}
            return {'state':'WECHAT_READ_UNAVAILABLE','audience':public(record)}
        options, items, qualification = choices
        if args['action'] == STATUS:
            state = availability(record, linked, options, items)
            if qualification in ('INELIGIBLE', 'NOT_AUTHORIZED'):
                state = 'INVALID'
            return {'state': 'OBSERVED', 'audience': public(record), 'options': options,
                    'audience_availability': state, 'needs_reselection': state == 'INVALID',
                    'audience_saved': audience_saved}
        kind = args['audience']
        result = {'kind': kind, 'generation': linked['generation']}
        if not options['all']:
            return {'state': 'AUDIENCE_UNAVAILABLE'}
        if kind != ALL:
            fields = {'audience': kind, 'confirm': True}
            if kind == 'TAG':
                tag = next((row for row in options['tags'] if row['id'] == args['tag_id']), None)
                if tag is None:
                    return {'state': 'AUDIENCE_UNAVAILABLE'}
                fields.update(tag_id=tag['id'], label=tag['name'])
                result.update(tag_id=tag['id'], name=tag['name'])
            elif options['recipients']:
                fields.update(selections=args['selections'], label='指定读者')
            else:
                return {'state': 'AUDIENCE_UNAVAILABLE'}
            # Persist the original registration key until confirmed. Reader page references stay transient.
            signature = digest([linked['generation'], fields])
            pending_path = path.with_suffix('.audience-pending.json')
            pending = read_optional(pending_path) or {}
            if pending.get('signature') != signature or pending.get('key') == record.get('registration_key'):
                pending = {'signature': signature, 'key': 'saved-audience-' + token_hex(16)}
                atomic_write(pending_path, pending)
            fields['request_key'] = pending['key']
            http, receipt = request(binding, linked, '/operations/broadcast-saved-audience', method='POST',
                                    data=canonical(fields).encode(), headers={'Content-Type': 'application/json'}, opener=opener)
            ref = receipt.get('audience_ref')
            if (http != 200 or receipt.get('state') != 'SAVED' or receipt.get('request_key') != pending['key']
                    or receipt.get('audience') != kind or not isinstance(ref, str) or not REFERENCE.fullmatch(ref)):
                return {'state': 'AUDIENCE_UNAVAILABLE' if http in (400,403,404,409,410) else 'AUDIENCE_SAVE_UNCONFIRMED'}
            result.update(ref=ref, registration_key=pending['key'])
            if kind == 'RECIPIENTS':
                if type(receipt.get('count')) is not int or receipt['count'] != len(args['selections']):
                    return {'state': 'AUDIENCE_SAVE_UNCONFIRMED'}
                result['count'] = receipt['count']
        result['selection_revision'] = token_hex(16)
        atomic_write(path.with_suffix('.audience.json'), result)
        return {'state': 'OBSERVED', 'audience': public(result)}


def preferences(binding, linked, args, request):
    """Manage the account preference using the dedicated server capability."""
    path = account_path(binding, linked)
    selection_path = path.with_suffix('.audience.json')
    pending_path = path.with_suffix('.audience-preference-pending.json')
    route = '/operations/broadcast-saved-audience'
    empty = {'all': False, 'tags': [], 'recipients': False}

    def observe():
        http, caps = request(binding, linked, '/capabilities?audience_settings=1')
        loaded = options_from_caps(binding, linked, request, None, http, caps, preference_only=True)
        pack = caps.get('broadcast_saved_audiences')
        current = pack.get('current') if isinstance(pack, dict) else None
        stored = read_optional(selection_path) or {}
        local = stored if stored.get('generation') == linked['generation'] and stored.get('kind') == ALL else {}
        if not loaded or not isinstance(current, dict) or current.get('state') not in ('DEFAULT', 'SAVED', 'STALE'):
            return {'state': 'OBSERVED', 'audience': {'kind': ALL}, 'audience_saved': False,
                    'legacy_all': bool(local), 'options': empty, 'audience_availability': 'UNAVAILABLE'}, None
        options, items, _ = loaded
        kind, ref, state = current.get('audience'), current.get('audience_ref'), current['state']
        if kind not in (ALL, 'TAG', 'RECIPIENTS') or (state == 'DEFAULT' and kind != ALL):
            return {'state': 'OBSERVED', 'audience': {'kind': ALL}, 'audience_saved': False,
                    'options': empty, 'audience_availability': 'UNAVAILABLE'}, None
        target = {'kind': kind, 'selection_revision': digest([linked['generation'], state, kind, ref, current.get('revision')])}
        item = next((x for x in items if x.get('audience_ref') == ref and x.get('audience') == kind), {})
        if kind == 'TAG':
            if isinstance(item.get('label'), str):
                target['name'] = item['label']
            tag_id = current.get('tag_id', item.get('tag_id'))
            if tag_id is None and stored.get('generation')==linked['generation'] and stored.get('ref')==ref:
                tag_id = stored.get('tag_id')
            if type(tag_id) is int:
                target['tag_id'] = tag_id
        elif kind == 'RECIPIENTS' and type(item.get('count')) is int:
            target['count'] = item['count']
        availability = current.get('availability')
        if state == 'STALE':
            availability = 'INVALID'
        if availability not in ('AVAILABLE', 'INVALID', 'UNAVAILABLE'):
            availability = 'UNAVAILABLE'
        return {'state': 'OBSERVED', 'audience': target, 'audience_saved': state != 'DEFAULT',
                'legacy_all': state == 'DEFAULT' and bool(local), 'options': options,
                'audience_availability': availability}, current

    with locked(path.with_suffix('.lock')):
        status, old = observe()
        if args['action'] == STATUS:
            return status
        before = status['audience'].get('selection_revision')
        if args['expected_selection_revision'] != before:
            return {'state': 'AUDIENCE_CHANGED'}
        mode, options = args['audience'], status['options']
        if not old or not options['all']:
            return {'state': 'AUDIENCE_UNAVAILABLE'}
        fields = {'audience': mode, 'confirm': True}
        local = {'kind': mode, 'generation': linked['generation']}
        if mode == 'TAG':
            tag = next((x for x in options['tags'] if x['id'] == args['tag_id']), None)
            if tag is None:
                return {'state': 'AUDIENCE_UNAVAILABLE'}
            fields.update(tag_id=tag['id'], label=tag['name'])
            local.update(tag_id=tag['id'], name=tag['name'])
        elif mode == 'RECIPIENTS':
            selected = args['selections']
            if not options['recipients'] or len({(x['page_ref'], x['index']) for x in selected}) != len(selected):
                return {'state': 'AUDIENCE_UNAVAILABLE'}
            fields.update(selections=selected, label='指定关注者')
            local['count'] = len(selected)
        signature = digest([linked['generation'], before, fields])
        pending = read_optional(pending_path) or {}
        resumed = pending.get('signature') == signature
        if not resumed:
            pending = {'signature': signature, 'key': 'saved-audience-' + token_hex(16)}
            atomic_write(pending_path, pending)
        key = pending['key']
        lookup = route + '?' + urlencode({'request_key': key})
        http, receipt = request(binding, linked, lookup) if resumed else (404, {})
        if http == 404:
            http, receipt = request(binding, linked, route, method='POST',
                data=canonical({**fields, 'request_key': key}).encode(), headers={'Content-Type':'application/json'})
            if http == 0 or http >= 500:
                http, receipt = request(binding, linked, lookup)
        ref = receipt.get('audience_ref')
        if (http != 200 or receipt.get('state') != 'SAVED' or receipt.get('request_key') != key
                or receipt.get('audience') != mode or (mode != ALL and (not isinstance(ref, str) or not REFERENCE.fullmatch(ref)))
                or (mode == 'RECIPIENTS' and receipt.get('count') != local['count'])):
            return {'state': 'AUDIENCE_UNAVAILABLE' if http in (400, 403, 409, 410) else 'AUDIENCE_SAVE_UNCONFIRMED'}
        fresh, current = observe()
        if (not current or current['state'] != 'SAVED' or current.get('audience') != mode
                or (mode != ALL and current.get('audience_ref') != ref)):
            return {'state': 'AUDIENCE_SAVE_UNCONFIRMED'}
        local['selection_revision'] = fresh['audience']['selection_revision']
        if mode != ALL:
            local.update(ref=ref, registration_key=key)
        atomic_write(selection_path, local)
        if mode == 'TAG':
            fresh['audience']['tag_id'] = local['tag_id']
        return {'state': 'OBSERVED', 'audience': fresh['audience'], 'preferences': fresh}
