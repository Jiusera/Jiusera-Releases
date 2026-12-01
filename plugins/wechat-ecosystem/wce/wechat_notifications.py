"""Explicit service notices, blocked-message observations and service seat invitations."""
import re

from .contracts import WCEError
from .draft_group_wire import digest
from .publication_lock import draft_writer
from .tools import schema
from . import wechat_reader_queries as readers
from .wechat_content import public, _operation, _reserve, _request, _at_send, _finish

ROUTES = {
    'blocked_template_records':'/wxa/sec/queryblocktmplmsg',
    'send_service_template':'/cgi-bin/message/template/send',
    'send_subscription_notice':'/cgi-bin/message/subscribe/bizsend',
    'send_one_time_notice':'/cgi-bin/message/template/subscribe',
    'invite_service_worker':'/customservice/kfaccount/inviteworker',
}
READS = {'blocked_template_records'}
ID = {'type':'string','pattern':'^[A-Za-z0-9_-]{1,128}$'}
DATA = {'type':'array','minItems':1,'maxItems':30,'items':schema({
    'field':{'type':'string','pattern':'^[a-zA-Z][a-zA-Z0-9_]{0,31}$'},
    'value':{'type':'string','minLength':1,'maxLength':200,'x-wce-maxUtf8Bytes':800}})}


def specs(action, key, handle, ack):
    from .wechat_service_operations import AGENT, NICK
    common={'request_key':key,'confirm':ack}
    target={**common,'page_ref':readers.PAGE,'index':readers.INDEX,'template_id':ID,'service_event':ID}
    return {
        'blocked_template_records':action('blocked_template_records',{
            'blocked_id':ID,'largest_id':{'type':'integer','minimum':0,'maximum':2**53-1},
            'limit':{'type':'integer','minimum':1,'maximum':100}}),
        'send_service_template':action('send_service_template',{
            **target,'data':DATA},{'retry_from':handle}),
        'send_subscription_notice':action('send_subscription_notice',{**target,'data':DATA},{'retry_from':handle}),
        'send_one_time_notice':action('send_one_time_notice',{**target,
            'scene':{'type':'string','pattern':'^[0-9]{1,10}$'},
            'title':{'type':'string','minLength':1,'maxLength':15,'x-wce-maxUtf8Bytes':60},
            'content':{'type':'string','minLength':1,'maxLength':200,'x-wce-maxUtf8Bytes':800}},{'retry_from':handle}),
        'invite_service_worker':action('invite_service_worker',{
            **common,'agent':AGENT,'expected_nickname':NICK,'worker_wechat':{
                'type':'string','minLength':1,'maxLength':64,'pattern':'^[A-Za-z0-9_.-]+$'}},{'retry_from':handle}),
    }


def blocked(client,args):
    from .wechat_content_ops import _post, _delivery_value, _observed
    cursor=args['largest_id']
    reply=_delivery_value(_post(client,ROUTES['blocked_template_records'],{
        'tmpl_msg_id':args['blocked_id'],'largest_id':cursor,'limit':args['limit']}),client)
    client.guard()
    if reply.get('errcode',0):
        return _observed(reply)
    rows=reply.get('msginfo')
    if isinstance(rows,dict):
        rows=[rows]
    if not isinstance(rows,list) or len(rows)>args['limit']:
        raise WCEError('BLOCKED_TEMPLATE_PAGE_UNVERIFIED')
    result=[]
    for row in rows:
        if not isinstance(row,dict):
            raise WCEError('BLOCKED_TEMPLATE_PAGE_UNVERIFIED')
        index=row.get('id')
        if isinstance(index,str) and re.fullmatch('[0-9]{1,16}',index):
            index=int(index)
        if (type(index) is not int or not cursor<index<=2**53-1 or row.get('tmpl_msg_id')!=args['blocked_id']
                or type(row.get('send_timestamp')) is not int or row['send_timestamp']<0):
            raise WCEError('BLOCKED_TEMPLATE_PAGE_UNVERIFIED')
        cursor=index
        result.append({'id':index,'sent_at':row['send_timestamp']})
    return _observed(reply,items=result,continue_after=cursor if result else None)


def execute(db,client,args,action):
    from .wechat_content_ops import _get,_delivery_value
    if action=='blocked_template_records':
        return blocked(client,args)
    client.guard('draft_save')
    if action!='invite_service_worker':
        page=readers._page(client,args['page_ref'])
        if page.source[0]!='followers_page' or args['index']>=len(page.openids):
            raise WCEError('WECHAT_NOTICE_READER_NOT_SELECTED')
        recipient=page.openids[args['index']]
        payload={'touser':recipient,'template_id':args['template_id']}
        if action=='send_one_time_notice':
            payload.update(scene=args['scene'],title=args['title'],data={'content':{'value':args['content']}})
        else:
            data={item['field']:{'value':item['value']} for item in args['data']}
            if len(data)!=len(args['data']) or any(re.search(r'[\x00-\x1f\x7f]',v['value']) for v in data.values()):
                raise WCEError('WECHAT_NOTICE_FIELDS_INVALID')
            payload['data']=data
        if action=='send_subscription_notice':
            payload.update(lang='zh_CN',miniprogram_state='formal')
        event=args['service_event']
    else:
        payload={'kf_account':args['agent'],'invite_wx':args['worker_wechat']}
        event=args['expected_nickname']
    identity=digest([client.binding_sha,action,recipient,args['template_id'],event]) if action!='invite_service_worker' else digest([client.binding_sha,action,args['agent']])
    intent={'service_action':digest([client.binding_sha,action,payload,event]),'event_identity':identity}
    with draft_writer(client.policy.root,client.policy.data['appid']):
        if args.get('retry_from'):
            prior=_operation(db,client.policy,handle=args['retry_from'])
            if prior['kind']!=action or prior['state']!='REJECTED' or prior['intent'].get('service_action')!=intent['service_action']:
                raise WCEError('WECHAT_NOTICE_RETRY_UNAVAILABLE')
            intent['retry_from']=prior['operation_handle']
        if not db.execute('SELECT 1 FROM request_keys WHERE key=?',(args['request_key'],)).fetchone():
            pending=db.execute('''SELECT handle FROM operations WHERE
                json_extract(row_json,'$.intent.event_identity')=?
                AND json_extract(row_json,'$.state') IN ('UNKNOWN','ACCEPTED_UNVERIFIED') LIMIT 1''',(identity,)).fetchone()
            if pending:
                return public(_operation(db,client.policy,handle=pending[0]))
        row=_reserve(db,client.policy,args['request_key'],action,intent)
        if row['state']!='PREPARED':
            return public(row)
        if action=='send_service_template':
            directory=_delivery_value(_get(client,'/cgi-bin/template/get_all_private_template'),client)
            client.guard()
            if directory.get('errcode',0):
                return _finish(db,client,row,'REJECTED',error_code=directory['errcode'])
            entries=directory.get('template_list')
            if type(entries) is not list:
                raise WCEError('WECHAT_NOTICE_TEMPLATE_UNVERIFIED')
            current=[t for t in entries if isinstance(t,dict) and t.get('template_id')==args['template_id']]
            if len(current)!=1 or type(current[0].get('content')) is not str:
                return _finish(db,client,row,'SOURCE_UNAVAILABLE')
            expected=set(re.findall(r'\{\{([A-Za-z][A-Za-z0-9_]*)\.DATA\}\}',current[0]['content']))
            if not expected or expected!=set(data):
                return _finish(db,client,row,'SOURCE_CHANGED')
            payload['client_msg_id']=digest([client.binding_sha,row['operation_handle']])[:32]
        elif action=='send_subscription_notice':
            from .wechat_template_changes import _library
            library=_library(client,'subscription')
            if library['state']=='REJECTED':
                return _finish(db,client,row,'REJECTED',error_code=library['error_code'])
            if not any(item['priTmplId']==args['template_id'] for item in library['items']):
                return _finish(db,client,row,'SOURCE_UNAVAILABLE')
        elif action=='invite_service_worker':
            directory=_delivery_value(_get(client,'/cgi-bin/customservice/getkflist'),client)
            client.guard()
            if directory.get('errcode',0):
                return _finish(db,client,row,'REJECTED',error_code=directory['errcode'])
            entries=directory.get('kf_list')
            if type(entries) is not list:
                raise WCEError('WECHAT_SERVICE_RESPONSE_UNVERIFIED')
            seats=[s for s in entries if isinstance(s,dict) and s.get('kf_account')==args['agent']]
            if len(seats)!=1 or seats[0].get('kf_nick')!=args['expected_nickname']:
                return _finish(db,client,row,'SOURCE_CHANGED')
            if seats[0].get('kf_wx') or seats[0].get('invite_status')=='waiting':
                return _finish(db,client,row,'SOURCE_UNAVAILABLE')
        raw=client.send(_request(ROUTES[action],payload,client.secret),before_http=lambda:_at_send(db,row),capability='draft_save')
        try:
            value=_delivery_value(raw,client)
        except WCEError:
            client.guard()
            return public(row)
        client.guard()
        if type(value.get('errcode')) is not int:
            return public(row)
        if value['errcode']:
            return _finish(db,client,row,'REJECTED',error_code=value['errcode'])
        receipt={'delivery':'UNVERIFIED' if action!='invite_service_worker' else 'WORKER_ACCEPTANCE_UNVERIFIED'}
        if action=='send_service_template':
            ident=value.get('msgid')
            if type(ident) is not int or not 0<ident<2**64:
                return public(row)
            receipt['message_id']=str(ident)
        return _finish(db,client,row,'ACCEPTED_UNVERIFIED',result=receipt)
