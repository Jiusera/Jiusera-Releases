"""Service-account QR rules for a channel code issued to the same binding."""
import re
import time

from .contracts import WCEError
from .draft_group_wire import digest
from .http_transport import TransportFailure
from .publication_lock import draft_writer
from .wechat_content import _at_send, _finish, _operation, _request, _reserve, public

READS = {'inspect_channel_rule'}
WRITES = {'save_channel_rule', 'publish_channel_rule', 'delete_channel_rule'}
PREFIX = re.compile(r'https?://weixin\.qq\.com/q/[A-Za-z0-9_-]{1,512}')
PAGE = re.compile(r'(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+')

def actions(action, key, handle, confirm):
    target = {'qr_handle': handle, 'linked_mini_appid': {'type':'string', 'pattern':'^wx[0-9a-f]{16}$'}}
    write = {**target,'request_key':key,'confirm':confirm,
             'expected_rule':{'type':'string','pattern':'^[a-f0-9]{64}$'}}
    retry = {'retry_from':handle}
    return {
        'inspect_channel_rule':action('inspect_channel_rule',target),
        'save_channel_rule':action('save_channel_rule',{**write,'page_path':{
            'type':'string','maxLength':512,'pattern':'^(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+$'}},retry),
        'publish_channel_rule':action('publish_channel_rule',write,retry),
        'delete_channel_rule':action('delete_channel_rule',write,retry),
    }

def retain_origin(row, response, expires, started):
    prefix = response.get('url')
    if type(prefix) is str and PREFIX.fullmatch(prefix):
        # Private origin fields stay outside wechat_content.public().
        row['qr_rule_origin'] = {'prefix':prefix, 'expires_at':started + expires}

def origin(db, client, args):
    old = _operation(db,client.policy,handle=args['qr_handle'])
    if (old['kind'] != 'create_channel_qr' or old['state'] != 'COMPLETED'
            or old['binding_sha256'] != client.binding_sha):
        raise WCEError('WECHAT_QR_ORIGIN_UNVERIFIED')
    saved = old.get('qr_rule_origin',{})
    prefix = saved.get('prefix')
    if type(prefix) is not str or not PREFIX.fullmatch(prefix):
        raise WCEError('WECHAT_QR_ORIGIN_UNVERIFIED')
    if type(saved.get('expires_at')) is not int or saved['expires_at'] <= time.time():
        raise WCEError('WECHAT_QR_ORIGIN_EXPIRED')
    return prefix

def inspect(db,client,args,prefix):
    from .wechat_content_ops import _post, _delivery_value, _observed
    raw = _post(client,'/cgi-bin/wxopen/qrcodejumpget',{
        'appid':args['linked_mini_appid'], 'get_type':1, 'prefix_list':[prefix]})
    v = _delivery_value(raw,client)
    client.guard()
    if v.get('errcode'):
        return _observed(v)
    items = v.get('rule_list')
    if (v.get('errcode') != 0 or type(items) is not list or len(items)>1
            or type(v.get('list_size')) is not int or v['list_size'] != len(items)):
        raise WCEError('WECHAT_QR_RULE_TARGET_UNVERIFIED')
    state, page = 'ABSENT', None
    if items:
        row = items[0]
        if (type(row) is not dict or row.get('prefix',prefix) != prefix or type(row.get('path')) is not str
                or not row['path'] or type(row.get('state')) is not int or row['state'] not in (1,2)):
            raise WCEError('WECHAT_QR_RULE_TARGET_UNVERIFIED')
        state = 'UNPUBLISHED' if row['state']==1 else 'PUBLISHED'
        page = row['path']
    # A new observed absence after an explicit delete permits creating the rule again.
    last = db.execute("""SELECT handle FROM operations WHERE
        json_extract(row_json,'$.binding_sha256')=? AND json_extract(row_json,'$.state')='COMPLETED'
        AND json_extract(row_json,'$.intent.qr_handle')=? ORDER BY rowid DESC LIMIT 1""",
        (client.binding_sha,args['qr_handle'])).fetchone()
    snap = digest([client.binding_sha,args['qr_handle'],args['linked_mini_appid'],state,page,last[0] if last else None])
    return {'state':'OBSERVED','rule_state':state,'page_path':page.split('?')[0].split('#')[0] if page else None,
            'expected_rule':snap}

def execute(db,client,args,action):
    from .wechat_content_ops import _delivery_value
    prefix = origin(db,client,args)
    if action=='inspect_channel_rule':
        return inspect(db,client,args,prefix)
    target = {'qr_handle':args['qr_handle'],'linked_mini_appid':args['linked_mini_appid']}
    intent = {**target,'expected_rule':args['expected_rule']}
    if action=='save_channel_rule':
        page = args['page_path']
        if not PAGE.fullmatch(page):
            raise WCEError('WECHAT_QR_RULE_PATH_INVALID')
        intent['page_path'] = page
    with draft_writer(client.policy.root,client.policy.data['appid']):
        if args.get('retry_from'):
            prior = _operation(db,client.policy,handle=args['retry_from'])
            old = {k:v for k,v in prior['intent'].items() if k!='retry_from'}
            if (prior['binding_sha256'] != client.binding_sha or prior['kind'] != action
                    or prior['state'] != 'REJECTED' or old != intent):
                raise WCEError('WECHAT_QR_RULE_RETRY_UNAVAILABLE')
            intent['retry_from'] = prior['operation_handle']
        entry = db.execute('SELECT handle FROM request_keys WHERE key=?',(args['request_key'],)).fetchone()
        if not entry:
            # A lost reply fences the channel itself, even if the caller changes appid or action.
            outstanding = db.execute("""SELECT handle FROM operations WHERE
                json_extract(row_json,'$.binding_sha256')=? AND
                json_extract(row_json,'$.state')='UNKNOWN' AND
                json_extract(row_json,'$.intent.qr_handle')=? LIMIT 1""",
                (client.binding_sha,args['qr_handle'])).fetchone()
            if outstanding:
                return public(_operation(db,client.policy,handle=outstanding[0]))
        row = _reserve(db,client.policy,args['request_key'],action,intent)
        if row['state']!='PREPARED':
            return public(row)
        observed = inspect(db,client,args,prefix)
        if observed['state']=='REJECTED':
            return _finish(db,client,row,'REJECTED',error_code=observed['error_code'])
        state = observed['rule_state']
        eligible = {'save_channel_rule':{'ABSENT','UNPUBLISHED'},'publish_channel_rule':{'UNPUBLISHED'},
                    'delete_channel_rule':{'UNPUBLISHED','PUBLISHED'}}
        if observed['expected_rule'] != args['expected_rule'] or state not in eligible[action]:
            return _finish(db,client,row,'SOURCE_CHANGED')
        payload = {'prefix':prefix}
        if action=='save_channel_rule':
            route = '/cgi-bin/wxopen/qrcodejumpadd'
            payload.update(appid=args['linked_mini_appid'],path=args['page_path'],is_edit=int(state=='UNPUBLISHED'))
        elif action=='delete_channel_rule':
            route = '/cgi-bin/wxopen/qrcodejumpdelete'
            payload['appid'] = args['linked_mini_appid']
        else:
            route = '/cgi-bin/wxopen/qrcodejumppublish'
        result = client.send(_request(route,payload,client.secret),
                             before_http=lambda:_at_send(db,row),capability='draft_save')
        if isinstance(result,TransportFailure):
            return public(row)
        try:
            v = _delivery_value(result,client)
        except WCEError:
            return public(row)
        if v.get('errcode'):
            return _finish(db,client,row,'REJECTED',error_code=v['errcode'])
        if v.get('errcode')!=0:
            return public(row)
        return _finish(db,client,row,'COMPLETED')
