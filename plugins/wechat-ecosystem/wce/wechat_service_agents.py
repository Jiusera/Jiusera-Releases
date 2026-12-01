"""Manage regular service seats using the authenticated account's observed directory."""
from .contracts import WCEError
from .draft_group_wire import digest
from .wechat_service_operations import AGENT, NICK, _directory
import re


ROUTES = {'add_service_agent':'/customservice/kfaccount/add','remove_service_agent':'/customservice/kfaccount/del'}
PREFIX = re.compile(r'[a-zA-Z0-9_]{1,10}')


def specs(action,key,confirm):
    common={'request_key':key,'confirm':confirm}
    return {
        'add_service_agent':action('add_service_agent', {
            **common,'prefix':{'type':'string','pattern':'^[a-zA-Z0-9_]{1,10}$'},'nickname':NICK}),
        'remove_service_agent':action('remove_service_agent', {
            **common,'agent':AGENT,'expected_nickname':NICK}),
    }


def execute(db, client, args, action):
    from .wechat_content import _operation, _reserve, _request, _at_send, _finish, public
    from .wechat_content_ops import _get,_delivery_value
    client.guard('draft_save')
    command=digest([client.binding_sha,action,args.get('agent'),args.get('prefix'),args.get('nickname')])
    prior=db.execute('SELECT handle FROM request_keys WHERE key=?',(args['request_key'],)).fetchone()
    if prior is None:
        unresolved=db.execute("""SELECT handle FROM operations WHERE json_extract(row_json,'$.intent.seat_change')=?
            AND json_extract(row_json,'$.state') IN ('UNKNOWN','ACCEPTED_UNVERIFIED') LIMIT 1""",(command,)).fetchone()
        if unresolved:return public(_operation(db,client.policy,handle=unresolved[0]))
    row=_reserve(db,client.policy,args['request_key'],action,{'seat_change':command,'input':digest(args)})
    if row['state']!='PREPARED':return public(row)
    directory=_directory(client)
    if directory['state']=='REJECTED':return _finish(db,client,row,'REJECTED',error_code=directory['error_code'])
    items=directory['items']
    by_agent={item['agent']:item for item in items}
    if action=='add_service_agent':
        if not 1<=len(args['nickname'])<=16:raise WCEError('WECHAT_SERVICE_NICKNAME_INVALID')
        # A human-entered suffix is not evidence of the account's WeChat alias.
        # With no established seat, direct users can create the first via WeChat.
        suffixes={name.rsplit('@',1)[1] for name in by_agent if name.count('@')==1}
        if len(suffixes)!=1:return _finish(db,client,row,'SOURCE_UNAVAILABLE',result={'reason':'ACCOUNT_ALIAS_UNVERIFIED'})
        suffix=suffixes.pop()
        if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,30}',suffix):return _finish(db,client,row,'SOURCE_UNAVAILABLE')
        if len(items)>=100:return _finish(db,client,row,'SOURCE_UNAVAILABLE',result={'reason':'SEAT_LIMIT_REACHED'})
        agent=args['prefix']+'@'+suffix
        if agent in by_agent:return _finish(db,client,row,'SOURCE_CHANGED')
        payload={'kf_account':agent,'nickname':args['nickname']}
    else:
        agent=args['agent']
        if by_agent.get(agent,{}).get('nickname')!=args['expected_nickname']:return _finish(db,client,row,'SOURCE_CHANGED')
        active=_delivery_value(_get(client,'/customservice/kfsession/getsessionlist',{'kf_account':agent}),client)
        client.guard()
        if active.get('errcode',0):return _finish(db,client,row,'REJECTED',error_code=active['errcode'])
        if type(active.get('sessionlist')) is not list:raise WCEError('WECHAT_SERVICE_RESPONSE_UNVERIFIED')
        if active['sessionlist']:return _finish(db,client,row,'SOURCE_UNAVAILABLE',result={'reason':'ACTIVE_CUSTOMER_SESSIONS'})
        payload={'kf_account':agent}
    raw=client.send(_request(ROUTES[action],payload,client.secret),before_http=lambda:_at_send(db,row),capability='draft_save')
    try:val=_delivery_value(raw,client)
    except WCEError:
        client.guard();return public(row)
    client.guard()
    if 'errcode' not in val:return public(row)
    if val['errcode']:return _finish(db,client,row,'REJECTED',error_code=val['errcode'])
    _finish(db,client,row,'ACCEPTED_UNVERIFIED')
    try:after=_directory(client)
    except WCEError:
        client.guard();return public(row)
    if after['state']=='REJECTED':return public(row)
    nicknames=[i['nickname'] for i in after['items'] if i['agent']==agent]
    retained=nicknames==([args['nickname']] if action=='add_service_agent' else [])
    return _finish(db,client,row,'COMPLETED' if retained else 'ACCEPTED_UNVERIFIED',
                   readback={'state':'MATCH' if retained else 'DIFFERENT','agent':agent})
