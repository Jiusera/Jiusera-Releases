"""Explicit account-scoped reader changes; raw reader identities stay inside the broker."""
from . import wechat_reader_queries as readers
from .contracts import WCEError
from .draft_group_wire import digest
from .http_transport import MAX_BODY

ROUTES = {
    'tag_readers': '/cgi-bin/tags/members/batchtagging',
    'untag_readers': '/cgi-bin/tags/members/batchuntagging',
    'block_readers': '/cgi-bin/tags/members/batchblacklist',
    'unblock_readers': '/cgi-bin/tags/members/batchunblacklist',
    'set_reader_remark': '/cgi-bin/user/info/updateremark',
}
TAGS = {'tag_readers', 'untag_readers'}
BLOCKS = {'block_readers', 'unblock_readers'}
CHECK = 'check_reader_change'


def _indices(maximum):
    return {'type': 'array', 'minItems': 1, 'maxItems': maximum, 'items': readers.INDEX}


def specs(action, key, handle, confirm):
    write = {'request_key': key, 'confirm': confirm, 'page_ref': readers.PAGE}
    return {
        **{name: action(name, {**write, 'indices': _indices(50), 'tag_id': readers.TAG,
                               'expected_tag_name': {'type':'string','minLength':1,'maxLength':30}}) for name in TAGS},
        **{name: action(name, {**write, 'indices': _indices(20)}) for name in BLOCKS},
        'set_reader_remark': action('set_reader_remark', {**write, 'index': readers.INDEX,
                                       'remark': {'type':'string','maxLength':29}}),
        CHECK: action(CHECK, {'operation_handle': handle, 'page_ref': readers.PAGE, 'indices': _indices(50)}),
    }


def _targets(client, args):
    page = readers._page(client, args['page_ref'])
    indices = args['indices'] if 'indices' in args else [args['index']]
    if len(set(indices)) != len(indices) or any(i < 0 or i >= len(page.openids) for i in indices):
        raise WCEError('WECHAT_READER_SELECTION_INVALID')
    return sorted(page.openids[i] for i in indices)


def _matches(client, kind, ids, intent):
    from .wechat_content_ops import _get, _post, _delivery_value
    if kind in BLOCKS:
        found = set()
        seen = set()
        query = {}
        for _ in range(5):
            reply = readers.execute(client, query, 'blocked_readers_page')
            if reply['state'] == 'REJECTED':
                return 'UNAVAILABLE', reply['error_code']
            if reply['count']:
                page = readers._page(client, reply['page_ref'])
                found.update(set(page.openids).intersection(ids))
            if kind == 'block_readers' and len(found) == len(ids):
                return 'MATCH', None
            if kind == 'unblock_readers' and found:
                return 'DIFFERENT', None
            if reply['next_page'] == 'END':
                return ('MATCH' if kind == 'unblock_readers' else 'DIFFERENT'), None
            if reply['next_page'] != 'AVAILABLE' or page.next_id in seen:
                return 'UNVERIFIED', None
            seen.add(page.next_id)
            query = {'continue_from_page':reply['page_ref']}
        return 'PAGE_LIMIT', None
    if kind in TAGS:
        response = _post(client, readers.ROUTES['reader_batch_info'], {'user_list':[{'openid':i,'lang':'zh_CN'} for i in ids]})
    else:
        response = _get(client, readers.ROUTES['reader_info'], {'openid':ids[0],'lang':'zh_CN'})
    value = _delivery_value(response, client, MAX_BODY)
    client.guard()
    if value.get('errcode', 0):
        return 'UNAVAILABLE', value['errcode']
    if kind not in TAGS:
        if value.get('openid') != ids[0] or value.get('subscribe') != 1 or type(value.get('remark')) is not str:
            return 'UNVERIFIED', None
        match = digest([client.binding_sha, value['remark']]) == intent['remark_digest']
        return ('MATCH' if match else 'DIFFERENT'), None
    rows = value.get('user_info_list')
    if type(rows) is not list or len(rows) != len(ids):
        return 'UNVERIFIED', None
    observed = {}
    for row in rows:
        if (type(row) is not dict or type(row.get('openid')) is not str or row['openid'] not in ids or
                row['openid'] in observed or type(row.get('subscribe')) is not int or row['subscribe'] != 1):
            return 'UNVERIFIED', None
        observed[row['openid']] = intent['tag_id'] in readers._tag_ids(row.get('tagid_list'))
    match = all(tagged == (kind == 'tag_readers') for tagged in observed.values())
    return ('MATCH' if match else 'DIFFERENT'), None


def _check(db, client, row, ids):
    from .wechat_content import _finish, public
    if row['state'] not in ('UNKNOWN','ACCEPTED_UNVERIFIED','COMPLETED'):
        return public(row)
    try:
        observation, error_code = _matches(client, row['kind'], ids, row['intent'])
    except WCEError as error:
        client.guard()  # Late responses from another grant must not change this row.
        observation, error_code = 'UNAVAILABLE', error.code
    readback = {'state':observation, 'count':len(ids)}
    if error_code is not None:
        readback['reason'] = error_code
    state = row['state']
    if state != 'UNKNOWN':
        state = 'COMPLETED' if observation == 'MATCH' else 'ACCEPTED_UNVERIFIED'
    return _finish(db, client, row, state, readback=readback)


def execute(db, client, args, kind):
    from .wechat_content import _at_send, _finish, _operation, _request, _reserve, public
    from .wechat_content_ops import _delivery_value
    from .wechat_admin_actions import execute as admin

    if kind == CHECK:
        row = _operation(db, client.policy, handle=args['operation_handle'])
        ids = _targets(client, args)
        if row['kind'] not in ROUTES or digest([client.binding_sha, ids]) != row['intent']['targets']:
            raise WCEError('WECHAT_READER_CHANGE_TARGET_MISMATCH')
        return _check(db, client, row, ids)

    client.guard('draft_save')
    signature = digest([client.binding_sha, args])
    prior = db.execute('SELECT handle FROM request_keys WHERE key=?',(args['request_key'],)).fetchone()
    if prior:
        row = _operation(db,client.policy,handle=prior[0])
        if row.get('intent',{}).get('selection_signature') != signature:
            raise WCEError('WECHAT_CONTENT_REQUEST_KEY_CONFLICT')
        if row['state'] != 'PREPARED':
            return public(row)
    ids = _targets(client, args)
    intent = {'targets':digest([client.binding_sha, ids]), 'selection_signature':signature}
    if kind in TAGS:
        intent.update(tag_id=args['tag_id'], tag_name_digest=digest(args['expected_tag_name']))
        payload = {'openid_list':ids,'tagid':args['tag_id']}
    elif kind in BLOCKS:
        page = readers._page(client,args['page_ref'])
        if (page.source[0] == 'blocked_readers_page') != (kind == 'unblock_readers'):
            raise WCEError('WECHAT_READER_CHANGE_LIST_MISMATCH')
        payload = {'openid_list':ids}
    else:
        if len(args['remark'].encode('utf-8')) >= 30:
            raise WCEError('WECHAT_READER_REMARK_TOO_LONG')
        intent['remark_digest'] = digest([client.binding_sha, args['remark']])
        payload = {'openid':ids[0],'remark':args['remark']}
    # If a receipt disappeared, selecting the same people again must not replay
    # the same change under a new key. Resumption uses the original handle.
    effect = digest([client.binding_sha, kind, {k:v for k,v in intent.items() if k not in ('selection_signature','tag_name_digest')}])
    pending = db.execute("""SELECT handle FROM operations WHERE json_extract(row_json,'$.intent.effect')=?
                           AND json_extract(row_json,'$.state') IN ('UNKNOWN','ACCEPTED_UNVERIFIED') LIMIT 1""", (effect,)).fetchone()
    if pending:
        return public(_operation(db,client.policy,handle=pending[0]))
    intent['effect'] = effect
    row = _reserve(db,client.policy,args['request_key'],kind,intent)
    if row['state'] != 'PREPARED':
        return public(row)
    if kind in TAGS:
        tags = admin(db,client,{},'list_tags')
        if tags['state'] == 'REJECTED':
            return _finish(db,client,row,'REJECTED',error_code=tags['error_code'])
        if [x['name'] for x in tags['items'] if x['id']==args['tag_id']] != [args['expected_tag_name']]:
            return _finish(db,client,row,'SOURCE_CHANGED')
    raw = client.send(_request(ROUTES[kind], payload, client.secret), before_http=lambda:_at_send(db,row),capability='draft_save')
    try:
        value = _delivery_value(raw,client)
    except WCEError:
        client.guard()
        return public(row)
    client.guard()
    if 'errcode' not in value:
        return public(row)
    if value['errcode']:
        return _finish(db,client,row,'REJECTED',error_code=value['errcode'])
    _finish(db,client,row,'ACCEPTED_UNVERIFIED')
    return _check(db,client,row,ids)
