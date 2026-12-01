"""Confirm removal of the exact store observed on the selected direct account."""
from .contracts import WCEError
from .draft_group_wire import digest
from .publication_lock import draft_writer
from . import wechat_operating_reads as reads

PLAN, REMOVE, CHECK = 'plan_store_removal', 'remove_store', 'check_store_removal'
POI = {'type': 'string', 'pattern': r'^[0-9]{1,32}$'}
REVISION = {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}


def specs(action, key, handle, confirm):
    return {PLAN: action(PLAN, {'poi_id': POI}),
            REMOVE: action(REMOVE, {'poi_id': POI, 'expected_revision': REVISION,
                                    'request_key': key, 'confirm': confirm}, {'retry_from': handle}),
            CHECK: action(CHECK, {'operation_handle': handle})}


def plan(client, poi):
    result = reads.execute(client, {'poi_id': poi}, 'store_info')
    if result['state'] == 'OBSERVED':
        result['expected_revision'] = digest([client.binding_sha, result['store']])
    return result


def readback(db, client, row):
    from .wechat_content import _finish, public

    if row['state'] not in ('UNKNOWN', 'ACCEPTED_UNVERIFIED'):
        return public(row)
    poi = row['intent']['poi_id']
    try:
        original = reads.execute(client, {'poi_id': poi}, 'store_info')
        if original['state'] == 'OBSERVED':
            seen = {'state': 'PRESENT', 'poi_id': poi}
        else:
            # Detail errors are not absence. Only one complete, independently read list proves it.
            listing = reads.execute(client, {'offset': 0, 'limit': 50}, 'store_list')
            seen = {'state': 'UNAVAILABLE', 'poi_id': poi, 'detail_error_code': original['error_code']}
            if listing['state'] == 'OBSERVED':
                ids = {item['poi_id'] for item in listing['items']}
                if poi in ids:
                    seen['state'] = 'PRESENT'
                elif len(ids) == len(listing['items']) == listing['total']:
                    seen['state'] = 'ABSENT_IN_COMPLETE_LIST'
            else:
                seen['list_error_code'] = listing['error_code']
    except WCEError as error:
        client.guard()
        seen = {'state': 'UNAVAILABLE', 'reason': error.code, 'poi_id': poi}
    state = row['state']
    if state == 'ACCEPTED_UNVERIFIED' and seen['state'] == 'ABSENT_IN_COMPLETE_LIST':
        state = 'COMPLETED'
    return _finish(db, client, row, state, readback=seen)


def execute(db, client, args, action):
    from .wechat_content import _at_send, _finish, _operation, _request, _reserve, public
    from .wechat_content_ops import _delivery_value

    if action == PLAN:
        return plan(client, args['poi_id'])
    with draft_writer(client.policy.root, client.policy.data['appid']):
        if action == CHECK:
            row = _operation(db, client.policy, handle=args['operation_handle'])
            if row['kind'] != REMOVE:
                raise WCEError('WECHAT_STORE_REMOVAL_SCOPE_MISMATCH')
            return readback(db, client, row)
        client.guard('draft_save')
        poi = args['poi_id']
        intent = {'poi_id': poi, 'expected_revision': args['expected_revision']}
        if 'retry_from' in args:
            prior = _operation(db, client.policy, handle=args['retry_from'])
            if (prior['kind'] != REMOVE or prior['state'] != 'REJECTED'
                    or any(prior['intent'].get(k) != val for k, val in intent.items())):
                raise WCEError('WECHAT_STORE_REMOVAL_RETRY_UNAVAILABLE')
            intent['retry_from'] = prior['operation_handle']
        has_key = db.execute('SELECT handle FROM request_keys WHERE key=?', (args['request_key'],)).fetchone()
        if not has_key:
            unsettled = db.execute("""SELECT handle FROM operations WHERE
                json_extract(row_json,'$.kind')=? AND json_extract(row_json,'$.binding_sha256')=?
                AND json_extract(row_json,'$.intent.poi_id')=?
                AND json_extract(row_json,'$.state') IN ('UNKNOWN','ACCEPTED_UNVERIFIED') LIMIT 1""",
                (REMOVE, client.binding_sha, poi)).fetchone()
            if unsettled:
                return readback(db, client, _operation(db, client.policy, handle=unsettled[0]))
        row = _reserve(db, client.policy, args['request_key'], REMOVE, intent)
        if row['state'] != 'PREPARED':
            return readback(db, client, row)
        before = plan(client, poi)
        if before['state'] == 'REJECTED':
            return _finish(db, client, row, 'REJECTED', error_code=before['error_code'])
        if before['expected_revision'] != args['expected_revision']:
            return _finish(db, client, row, 'SOURCE_CHANGED')
        response = client.send(_request('/wxa/del_store', {'poi_id': poi}, client.secret),
                               before_http=lambda: _at_send(db, row), capability='draft_save')
        try:
            result = _delivery_value(response, client)
        except WCEError:
            return public(row)
        if type(result.get('errcode')) is not int:
            return public(row)
        if result['errcode']:
            return _finish(db, client, row, 'REJECTED', error_code=result['errcode'])
        _finish(db, client, row, 'ACCEPTED_UNVERIFIED')
        return readback(db, client, row)
