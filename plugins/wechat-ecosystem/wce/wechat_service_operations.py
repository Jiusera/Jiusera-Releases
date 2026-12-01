"""Scoped customer service sessions, redacted activity and explicit account changes."""
from . import wechat_reader_queries as readers
from .contracts import WCEError
from .draft_group_wire import digest
from .http_transport import MAX_BODY
import secrets
import time


ROUTES = {
    'service_directory': '/cgi-bin/customservice/getkflist',
    'reader_service_session': '/customservice/kfsession/getsession',
    'reader_service_history': '/customservice/msgrecord/getmsglist',
    'start_service_session': '/customservice/kfsession/create',
    'close_service_session': '/customservice/kfsession/close',
    'service_typing_status': '/cgi-bin/message/custom/typing',
    'rename_service_agent': '/customservice/kfaccount/update',
}
READS = {'service_directory','reader_service_session','reader_service_history'}
AGENT = {'type':'string','minLength':3,'maxLength':128}
NICK = {'type':'string','minLength':1,'maxLength':64}
TS = {'type':'integer','minimum':0}
CURSOR = {'type':'string','pattern':'^wx-history-[0-9a-f]{32}$'}


def specs(action, key, confirm):
    target = {'page_ref':readers.PAGE,'index':readers.INDEX}
    write = {'request_key':key,'confirm':confirm}
    return {
        'service_directory':action('service_directory',{}),
        'reader_service_session':action('reader_service_session',target),
        'reader_service_history':action('reader_service_history',{
            **target,'start':TS,'end':TS},{'history_cursor':CURSOR}),
        **{k:action(k,{**write,**target,'agent':AGENT}) for k in ('start_service_session','close_service_session')},
        'service_typing_status':action('service_typing_status',{**target,**write,'typing':{'type':'boolean'}}),
        'rename_service_agent':action('rename_service_agent',{
            **write,'agent':AGENT,'expected_nickname':NICK,'nickname':NICK}),
    }


def _invalid():
    raise WCEError('WECHAT_SERVICE_RESPONSE_UNVERIFIED')


def _read(client, action, fields, *, post=False):
    from .wechat_content_ops import _get, _post, _delivery_value
    wire = (_post if post else _get)(client, ROUTES[action], fields)
    val = _delivery_value(wire,client,MAX_BODY)
    client.guard()
    return val


def _directory(client):
    from .wechat_content_ops import _observed
    val = _read(client,'service_directory',{})
    if val.get('errcode',0): return _observed(val)
    rows=val.get('kf_list')
    if type(rows) is not list: _invalid()
    out={}
    for row in rows:
        if type(row) is not dict: _invalid()
        name,nick=row.get('kf_account'),row.get('kf_nick')
        if type(name) is not str or not name or type(nick) is not str or name in out: _invalid()
        out[name]={'agent':name,'nickname':nick,'bound_to_worker':type(row.get('kf_wx')) is str and bool(row['kf_wx'])}
    return _observed(val,items=list(out.values()))


def _session(client, reader):
    from .wechat_content_ops import _observed
    val = _read(client,'reader_service_session',{'openid':reader})
    if val.get('errcode',0):return _observed(val)
    owner=val.get('kf_account')
    if type(owner) is not str: _invalid()
    if not owner:return _observed(val,agent=None)
    stamp=val.get('createtime')
    if type(stamp) is not int or stamp<0:_invalid()
    return _observed(val,agent=owner,started_at=stamp)


def _activity(client,reader,start,end,after):
    from .wechat_content_ops import _observed
    if not 0 < end-start <= 86400:raise WCEError('WECHAT_SERVICE_HISTORY_WINDOW_INVALID')
    limit=100
    val=_read(client,'reader_service_history',{'starttime':start,'endtime':end,'msgid':after,'number':limit},post=True)
    if val.get('errcode',0):return _observed(val),None
    rows=val.get('recordlist')
    count, cursor=val.get('number'),val.get('msgid')
    if type(rows) is not list or len(rows)>limit or type(count) is not int or not 0<=count<=limit:_invalid()
    items=[]
    for row in rows:
        if type(row) is not dict or type(row.get('openid')) is not str: _invalid()
        if row['openid']!=reader:continue
        op,stamp,worker=row.get('opercode'),row.get('time'),row.get('worker')
        if type(op) is not int or type(stamp) is not int or not start<=stamp<=end or type(worker) is not str:_invalid()
        items.append({'time':stamp,'operator_code':op,'agent':worker})
    # The official example returns number=requested limit even though the
    # displayed list is abbreviated. A continuation always needs a new msgid.
    if count==limit and (type(cursor) is not int or cursor<=after):_invalid()
    return _observed(val,items=items),cursor if count==limit else None


def _history(client,reader,args):
    start,end=args['start'],args['end']
    bound=digest([client.binding_sha,reader,start,end])
    now=time.monotonic()
    cache=getattr(client.service,'wechat_service_cursors',None)
    if cache is None:cache=client.service.wechat_service_cursors={}
    for k,v in list(cache.items()):
        if v[0]<=now:del cache[k]
    after=1
    if 'history_cursor' in args:
        state=cache.get(args['history_cursor'])
        if state is None or state[1]!=bound:raise WCEError('WECHAT_SERVICE_HISTORY_CURSOR_EXPIRED_RELOAD')
        after=state[2]
    result,next_id=_activity(client,reader,start,end,after)
    if next_id is not None:
        if len(cache)>=8:del cache[next(iter(cache))]
        ref='wx-history-'+secrets.token_hex(16)
        cache[ref]=(now+300,bound,next_id);result['history_cursor']=ref
    return result


def execute(db,client,args,action):
    from .wechat_content_ops import _get,_delivery_value
    from .wechat_content import _reserve,_request,_at_send,_finish,public
    if action=='service_directory':return _directory(client)
    reader=None
    if 'page_ref' in args:
        page=readers._page(client,args['page_ref'])
        if args['index']>=len(page.openids):raise WCEError('WECHAT_READER_SELECTION_INVALID')
        reader=page.openids[args['index']]
    if action=='reader_service_session':return _session(client,reader)
    if action=='reader_service_history':return _history(client,reader,args)
    agent=args.get('agent')
    client.guard('draft_save')
    # The original key restores the result. No reader identifier or nickname
    # goes into the journal; the digest includes the scoped original target.
    command = digest([client.binding_sha,action,reader,agent,args.get('typing'),args.get('nickname')])
    prior = db.execute('SELECT handle FROM request_keys WHERE key=?',(args['request_key'],)).fetchone()
    if prior is None:
        pending = db.execute("""SELECT handle FROM operations
            WHERE json_extract(row_json,'$.intent.target_command')=?
            AND json_extract(row_json,'$.state') IN ('UNKNOWN','ACCEPTED_UNVERIFIED') LIMIT 1""",(command,)).fetchone()
        if pending:
            from .wechat_content import _operation
            return public(_operation(db, client.policy, handle=pending[0]))
    row=_reserve(db,client.policy,args['request_key'],action,{
        'target_command':command,'input':digest(args), 'request_key':args['request_key']})
    if row['state']!='PREPARED':return public(row)
    if action=='service_typing_status':
        now=int(time.time())
        recent,_=_activity(client,reader,now-30,now,1)
        if recent['state']=='REJECTED':return _finish(db,client,row,'REJECTED',error_code=recent['error_code'])
        if not any(item['operator_code']==2003 for item in recent['items']):
            return _finish(db,client,row,'SOURCE_UNAVAILABLE')
        body={'touser':reader,'command':'Typing' if args['typing'] else 'CancelTyping'}
    elif action=='rename_service_agent':
        if not 1<=len(args['nickname'])<=16:raise WCEError('WECHAT_SERVICE_NICKNAME_INVALID')
        directory=_directory(client)
        if directory['state']=='REJECTED':return _finish(db,client,row,'REJECTED',error_code=directory['error_code'])
        if not any(r['agent']==agent and r['nickname']==args['expected_nickname'] for r in directory['items']):
            return _finish(db,client,row,'SOURCE_CHANGED')
        body={'kf_account':agent,'nickname':args['nickname']}
    else:
        session=_session(client,reader)
        if session['state']=='REJECTED':return _finish(db,client,row,'REJECTED',error_code=session['error_code'])
        if action=='close_service_session':
            if session['agent']!=agent:return _finish(db,client,row,'SOURCE_CHANGED')
        else:
            if session['agent'] is not None:return _finish(db,client,row,'SOURCE_CHANGED')
            directory=_directory(client)
            if directory['state']=='REJECTED':return _finish(db,client,row,'REJECTED',error_code=directory['error_code'])
            if not any(item['agent']==agent and item['bound_to_worker'] for item in directory['items']):
                return _finish(db,client,row,'SOURCE_UNAVAILABLE')
            online=_get(client,'/cgi-bin/customservice/getonlinekflist')
            value=_delivery_value(online,client)
            client.guard()
            if value.get('errcode',0):return _finish(db,client,row,'REJECTED',error_code=value['errcode'])
            items=value.get('kf_online_list')
            if type(items) is not list:_invalid()
            if not any(type(i) is dict and i.get('kf_account')==agent and i.get('status')==1 for i in items):
                return _finish(db,client,row,'SOURCE_UNAVAILABLE')
        body={'openid':reader,'kf_account':agent}
    raw=client.send(_request(ROUTES[action],body,client.secret),before_http=lambda:_at_send(db,row),capability='draft_save')
    try:value=_delivery_value(raw,client)
    except WCEError:
        client.guard();return public(row)
    client.guard()
    if 'errcode' not in value:return public(row)
    if value['errcode']:return _finish(db,client,row,'REJECTED',error_code=value['errcode'])
    if action=='service_typing_status':
        return _finish(db,client,row,'ACCEPTED',readback={'state':'CLIENT_DISPLAY_UNOBSERVED'})
    _finish(db,client,row,'ACCEPTED_UNVERIFIED')
    try:
        observed=_directory(client) if action=='rename_service_agent' else _session(client,reader)
    except WCEError:
        client.guard();return public(row)
    if observed['state']=='REJECTED':return public(row)
    match=(any(i['agent']==agent and i['nickname']==args['nickname'] for i in observed['items']) if action=='rename_service_agent'
           else observed['agent']==(agent if action=='start_service_session' else None))
    return _finish(db,client,row,'COMPLETED' if match else 'ACCEPTED_UNVERIFIED',readback={'state':'MATCH' if match else 'DIFFERENT'})
