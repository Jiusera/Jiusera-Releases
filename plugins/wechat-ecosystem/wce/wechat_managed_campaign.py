"""Compose a managed eight-article draft, preview it, and send an explicitly selected campaign."""
import re
from threading import Lock
from urllib.parse import urlencode

from .service import canonical, digest
from .tools import schema
from .wechat_reader_queries import PAGE, INDEX

_policy_read = Lock()

PLAN = 'plan_broadcast_group'
COMPOSE = 'compose_broadcast_draft'
RECIPIENT = 'register_broadcast_recipient'
AUDIENCE = 'prepare_broadcast_audience'
CAMPAIGN = 'prepare_broadcast_campaign'
PREVIEW = 'preview_broadcast'
PREVIEW_STATUS = 'broadcast_preview_status'
SEND = 'send_broadcast_campaign'
POLL = 'poll_broadcast'
CAPABILITIES = {COMPOSE:'broadcast_compose',RECIPIENT:'broadcast_recipient',AUDIENCE:'broadcast_audience',
                CAMPAIGN:'broadcast_campaign',PREVIEW:'broadcast_preview',SEND:'broadcast_send'}
PERMISSIONS = {PLAN:(11,100),COMPOSE:(11,100),**dict.fromkeys((RECIPIENT,AUDIENCE,CAMPAIGN,PREVIEW,PREVIEW_STATUS,SEND,POLL),(7,))}
ROUTES = {COMPOSE:'/drafts/compose',RECIPIENT:'/operations/broadcast-recipient',AUDIENCE:'/operations/broadcast-audience',
          CAMPAIGN:'/operations/broadcast-campaign',PREVIEW:'/operations/broadcast-preview',
          PREVIEW_STATUS:'/operations/broadcast-preview',SEND:'/operations/broadcast-send'}
HANDLE = {'type':'string','pattern':'^[a-f0-9]{48}$'}
VERSION = {'type':'string','pattern':'^[a-f0-9]{64}$'}
TASK = {'type':'string','pattern':'^[1-9][0-9]{0,19}$'}


def sources(key, minimum=1, maximum=80):
    return {'type':'array','minItems':minimum,'maxItems':maximum,'uniqueItems':True,
            'items':schema({'request_key':key,'draft_ref':HANDLE,'document_version':VERSION})}


def specs(action, ref, key, confirm):
    common = {'request_key':key,'confirm':confirm}
    selection = {'page_ref':PAGE,'index':INDEX}
    return [action(PLAN,{'sources':sources(key)}),action(COMPOSE,{**common,'sources':sources(key,8,8)}),
            action(RECIPIENT,{**common,**selection}),
            action(AUDIENCE,{**common,'audience':{'type':'string','const':'ALL_FOLLOWERS'}}),
            action(AUDIENCE,{**common,'audience':{'type':'string','const':'TAG'},'tag_id':{'type':'integer','minimum':0,'maximum':2147483647}}),
            action(AUDIENCE,{**common,'audience':{'type':'string','const':'RECIPIENTS'},'selections':{
                'type':'array','minItems':2,'maxItems':10000,'uniqueItems':True,'items':schema(selection)}}),
            action(CAMPAIGN,{**common,'audience_ref':ref,'prepared_request_key':key}),
            action(PREVIEW,{**common,'recipient_ref':ref,'prepared_request_key':key}),
            action(PREVIEW_STATUS,{'request_key':key}),action(SEND,{**common,'campaign_ref':ref}),
            action(POLL,{'request_key':key,'msg_id':TASK})]


def task_id(value):
    return isinstance(value,str) and bool(re.fullmatch(TASK['pattern'],value)) and int(value)<=18446744073709551615


def _distinct(items):
    return all(len({s[field] for s in items})==len(items) for field in ('draft_ref','request_key'))


def plan(binding, linked, args, request, opener):
    from .wechat_full_eight import enabled
    from . import wechat_authorized_drafts as drafts
    # The history reader requires one local SQLite handle per inode.
    with _policy_read:
        active = enabled(binding.registry,args['connection_id'])
    if not active:
        return {'state':'POLICY_DISABLED','groups':[]}
    selected=args['sources']
    if not _distinct(selected):
        return {'state':'DUPLICATE_SOURCE','groups':[]}
    for source in selected:
        key=source['request_key']
        code,receipt=request(binding,linked,'/drafts?'+urlencode({'request_key':key}),opener=opener)
        if code!=200 or receipt.get('state')!='CREATED' or receipt.get('request_key')!=key or receipt.get('draft_ref')!=source['draft_ref']:
            return {'state':'SOURCE_UNAVAILABLE','request_key':key,'http_status':code,'groups':[]}
        current=drafts.read(binding,linked,{'action':'read','connection_id':args['connection_id'],'draft_ref':source['draft_ref']},opener)
        if current.get('state')!='OBSERVED':
            return {'state':current['state'],'groups':[]}
        if current.get('document_version')!=source['document_version'] or current.get('article_count')!=1:
            return {'state':'SOURCE_CHANGED','request_key':key,'groups':[]}
    groups=[]
    for start in range(0,len(selected)-7,8):
        group=selected[start:start+8]
        identity=[args['connection_id'],linked['generation'],group]
        groups.append({'request_key':'full-eight-'+digest(identity)[:40],'article_count':8,'sources':group,'next_action':COMPOSE})
    remaining=selected[len(groups)*8:]
    return {'state':'GROUP_READY' if groups else 'WAITING_FOR_EIGHT','groups':groups,'remaining_sources':remaining,
            'remaining_articles':len(remaining),'eligibility_checked_at_compose':True,'requires_current_send_authorization':True}


def execute(binding,linked,args,request,opener):
    from .wechat_operator_tools import _capabilities
    from .wechat_managed_write import _project, _publication
    action=args['action']
    if action==PLAN:
        return plan(binding,linked,args,request,opener)
    key=args['request_key']
    out={'request_key':key}
    reading=action in (PREVIEW_STATUS,POLL)
    unknown='WECHAT_READ_UNAVAILABLE' if reading else 'RESULT_UNKNOWN'
    if action==COMPOSE and not _distinct(args['sources']):
        return {**out,'state':'DUPLICATE_SOURCE'}
    if action==POLL:
        if not task_id(args['msg_id']):
            return {**out,'state':'INVALID_TOOL_ARGUMENTS'}
        http,value=request(binding,linked,'/broadcasts/'+args['msg_id'],opener=opener)
    elif action==PREVIEW_STATUS:
        http,value=request(binding,linked,ROUTES[action]+'?'+urlencode(out),opener=opener)
    else:
        caps=_capabilities(binding,linked,request,opener)
        if caps is None:
            return {**out,'state':'CAPABILITIES_UNAVAILABLE'}
        if not caps.get(CAPABILITIES[action],{}).get('enabled'):
            return {**out,'state':'OPERATOR_UNAVAILABLE','capability':CAPABILITIES[action]}
        fields={k:v for k,v in args.items() if k not in ('connection_id','action')}
        http,value=request(binding,linked,ROUTES[action],method='POST',data=canonical(fields).encode(),
                           headers={'Content-Type':'application/json'},opener=opener)
    if http!=200:
        failure={**out,'state':{400:'INVALID_TOOL_ARGUMENTS',401:'WORKSPACE_AUTH_REQUIRED',403:'WORKSPACE_ACCESS_DENIED',
                404:'ORIGINAL_REFERENCE_UNAVAILABLE',409:'OPERATION_CONFLICT',410:'ORIGINAL_REFERENCE_EXPIRED',
                429:'RATE_LIMITED'}.get(http,unknown),'http_status':http}
        if http==403 and action in (AUDIENCE,SEND,PREVIEW,RECIPIENT):
            failure['detail']=('请核本号认证、群发权限和所选受众的资格。指定名单需要认证服务号，'
                               '测试预览还需本号获准的测试接收人。请保留原选择。')
        if http==409:
            failure['detail']='原对象、版本或请求存在冲突。按原请求键查回，再核对同号原组和受众。'
        return failure
    if action in (SEND,POLL):
        if value.get('mode')=='notify' and (action!=POLL or value.get('msg_id')==args['msg_id']):
            return _publication(linked,args,http,value)
    if action==COMPOSE:
        return _project('create',args,http,value)
    state=value.get('state')
    if value.get('request_key') not in (key,None):
        return {**out,'state':unknown}
    if state in ('WECHAT_REJECTED','SOURCE_CHANGED','SOURCE_UNAVAILABLE','UNKNOWN','EXPIRED'):
        out['state']=state
        if type(value.get('errcode')) is int:
            out['error_code']=value['errcode']
        return out
    if value.get('request_key')!=key:
        return {**out,'state':unknown}
    if action in (PREVIEW,PREVIEW_STATUS) and state=='ACCEPTED':
        answer={**out,'state':state,'mode':'preview'}
        if task_id(value.get('msg_id')):
            answer['msg_id']=value['msg_id']
        return answer
    field={RECIPIENT:'recipient_ref',AUDIENCE:'audience_ref',CAMPAIGN:'campaign_ref'}.get(action)
    if state=='OBSERVED' and field and isinstance(value.get(field),str) and re.fullmatch(HANDLE['pattern'],value[field]):
        out.update(state=state)
        out[field]=value[field]
        audience=value.get('audience')
        if field in ('audience_ref','campaign_ref') and audience in ('TAG','RECIPIENTS','ALL_FOLLOWERS'):
            if action==AUDIENCE and audience!=args['audience']:
                return {'request_key':key,'state':unknown}
            out['audience']=audience
        for name in ('article_count','ready_until','count'):
            if type(value.get(name)) is int and value[name]>=0:
                out[name]=value[name]
        return out
    return {**out,'state':unknown}
