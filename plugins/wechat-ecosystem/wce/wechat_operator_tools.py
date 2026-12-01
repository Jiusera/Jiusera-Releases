"""Fixed, account-scoped operations offered by the WeChat authorization bridge."""
import re
from urllib.parse import urlencode

from .service import canonical
from .tools import schema
from .wechat_reader_queries import PAGE, INDEX
from . import wechat_managed_template_library as templates
from . import wechat_managed_temporary_media as temporary
from . import wechat_managed_service_agents as agents
from . import wechat_managed_broadcast_news as news
from . import wechat_managed_campaign as campaign
from . import wechat_managed_invoice_links as invoice
from . import wechat_managed_invoice_settings as invoice_settings
from . import wechat_managed_account_quota as account_quota
from . import wechat_managed_marketing as marketing
from . import wechat_managed_vision as vision
from . import wechat_managed_admin as admin
from . import wechat_managed_store as store

SESSION_WRITES = ('start_service_session', 'close_service_session', 'service_typing_status')
SESSION_CAPABILITIES = dict.fromkeys(SESSION_WRITES, 'service_session_change')
RULE_WRITES = ('save_channel_rule','publish_channel_rule','delete_channel_rule')
RULE_CAPABILITIES = dict.fromkeys(RULE_WRITES,'channel_rule_change')
RULE_PATH = r'(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+'
COMMENT_SWITCH = ('open_article_comments', 'close_article_comments')
COMMENT_ITEMS = ('feature_comment', 'unfeature_comment', 'remove_comment', 'remove_comment_reply')
COMMENT_CAPABILITIES = dict.fromkeys((*COMMENT_SWITCH, *COMMENT_ITEMS), 'comment_change')
MENU_CHANGES = ('add_conditional_menu', 'remove_conditional_menu', 'remove_all_menus')
REMOVALS = ('delete_published','delete_broadcast_article')
REMOVAL_CAPABILITIES = dict.fromkeys(REMOVALS, 'article_removal')
MENU_CAPABILITIES = {**dict.fromkeys(MENU_CHANGES, 'menu_set_change'), 'inspect_menu_set': 'menu_set'}
MENU_ID = r'^[1-9][0-9]{0,19}$'

CAPABILITIES = {
    **admin.CAPABILITIES,
    **store.CAPABILITIES,
    **agents.CAPABILITIES,
    **news.CAPABILITIES,
    **campaign.CAPABILITIES,
    **invoice.CAPABILITIES,
    **invoice_settings.CAPABILITIES,
    **account_quota.CAPABILITIES,
    **marketing.CAPABILITIES,
    **vision.CAPABILITIES,
    **REMOVAL_CAPABILITIES,
    **temporary.CAPABILITIES,
    **templates.CAPABILITIES,
    **MENU_CAPABILITIES,
    **COMMENT_CAPABILITIES,
    **SESSION_CAPABILITIES,
    **RULE_CAPABILITIES,
    'create_channel_qr': 'channel_qr',
    'delete_draft': 'draft_delete',
    'operator_comments': 'comment_read',
    'operator_comment_reply': 'comment_reply',
    'operator_inbox': 'inbox_text_read',
    'operator_customer_reply': 'customer_reply',
    'set_broadcast_speed': 'broadcast_speed_change',
    'create_short_information': 'short_information',
    'operator_menu_preview': 'menu_preview',
    'operator_menu_update': 'menu_replace',
}
CUSTOMER = (1, 6, 19, 100, 101)
PERMISSIONS = {
    **agents.PERMISSIONS,
    **news.PERMISSIONS,
    **campaign.PERMISSIONS,
    **invoice.PERMISSIONS,
    **invoice_settings.PERMISSIONS,
    **account_quota.PERMISSIONS,
    **marketing.PERMISSIONS,
    **vision.PERMISSIONS,
    **admin.PERMISSIONS,
    **store.PERMISSIONS,
    **dict.fromkeys((*REMOVALS,'article_removal_plan','article_removal_status'),(7,)),
    **temporary.PERMISSIONS,
    **templates.PERMISSIONS,
    **dict.fromkeys((*MENU_CAPABILITIES, 'menu_set_change_status'), (15,)),
    **dict.fromkeys((*COMMENT_CAPABILITIES, 'comment_change_status'), (7,)),
    **dict.fromkeys((*RULE_WRITES,'inspect_channel_rule','channel_rule_change_status'),(3,18)),
    'create_channel_qr': (3,), 'channel_qr_status': (3,),
    'delete_draft': (11,100), 'draft_delete_status': (11,100),
    **dict.fromkeys(SESSION_WRITES[:2], (1,6,100,101)),
    **dict.fromkeys(('service_typing_status','service_session_change_status','check_service_session_change'), CUSTOMER),
    'create_short_information': (3,17), 'resolve_short_information': (3,17),
    'set_broadcast_speed': (7,), 'broadcast_speed_change_status': (7,),
    'operator_capabilities': (*range(1, 32), 100, 101, 105, 117),
    **dict.fromkeys(('operator_comments', 'operator_comment_policy', 'operator_comment_policy_set',
                     'operator_comment_reply', 'operator_comment_status'), (7,)),
    **dict.fromkeys(('operator_inbox', 'operator_customer_policy', 'operator_customer_policy_set',
                     'operator_customer_reply', 'operator_customer_status'), CUSTOMER),
    **dict.fromkeys(('operator_menu_preview', 'operator_menu_update', 'operator_menu_status'), (15,)),
}
ROUTES = {
    **dict.fromkeys(REMOVALS,('article-removal','POST','article_removal')),
    'article_removal_plan': ('article-removal-plan','GET','article_removal'),
    'article_removal_status': ('article-removal','GET','article_removal'),
    **dict.fromkeys(MENU_CHANGES, ('menu-set-change', 'POST', 'menu_set_change')),
    'inspect_menu_set': ('menu-set', 'GET', 'menu_set'),
    'menu_set_change_status': ('menu-set-change', 'GET', 'menu_set_change'),
    **dict.fromkeys(COMMENT_CAPABILITIES, ('comment-change', 'POST', 'comment_change')),
    'comment_change_status': ('comment-change', 'GET', 'comment_change'),
    **dict.fromkeys(RULE_WRITES,('channel-rule-change','POST','channel_rule_change')),
    'channel_rule_change_status': ('channel-rule-change','GET','channel_rule_change'),
    'inspect_channel_rule': ('channel-rule-inspect','GET','channel_rule_change'),
    'delete_draft': ('draft-delete','POST','draft_delete'),
    'draft_delete_status': ('draft-delete','GET','draft_delete'),
    'create_channel_qr': ('channel-qr','POST','channel_qr'),
    'channel_qr_status': ('channel-qr','GET','channel_qr'),
    **dict.fromkeys(SESSION_WRITES, ('service-session-change','POST','service_session_change')),
    'service_session_change_status': ('service-session-change','GET','service_session_change'),
    'check_service_session_change': ('service-session-change-check','POST','service_session_change'),
    'create_short_information': ('short-information', 'POST', 'short_information'),
    'resolve_short_information': ('short-information', 'GET', 'short_information'),
    'set_broadcast_speed': ('broadcast-speed-change', 'POST', 'broadcast_speed_change'),
    'broadcast_speed_change_status': ('broadcast-speed-change', 'GET', 'broadcast_speed_change'),
    'operator_comments': ('comments', 'GET', 'comment_read'),
    'operator_comment_policy': ('comment-reply-policy', 'GET', 'comment_read'),
    'operator_comment_policy_set': ('comment-reply-policy', 'POST', 'comment_reply'),
    'operator_comment_reply': ('comment-reply', 'POST', 'comment_reply'),
    'operator_comment_status': ('comment-reply', 'GET', 'comment_read'),
    'operator_inbox': ('inbox', 'GET', 'inbox_text_read'),
    'operator_customer_policy': ('customer-policy', 'GET', 'inbox_text_read'),
    'operator_customer_policy_set': ('customer-policy', 'POST', 'customer_reply'),
    'operator_customer_reply': ('customer-reply', 'POST', 'customer_reply'),
    'operator_customer_status': ('customer-reply', 'GET', 'inbox_text_read'),
    'operator_menu_preview': ('menu-preview', 'POST', 'menu_preview'),
    'operator_menu_update': ('menu-update', 'POST', 'menu_replace'),
    'operator_menu_status': ('menu-update', 'GET', 'menu_preview'),
}
STATES = {'OBSERVED','ORIGINAL_BROADCAST_ID_UNAVAILABLE','WECHAT_REJECTED','PREVIEWED',
          'MENU_BASELINE_UNVERIFIED','BASELINE_CHANGED','EXPIRED','UNKNOWN','RESULT_UNKNOWN',
          'NOT_SENT','ACCEPTED_UNVERIFIED','VERIFIED','NOT_REQUESTED','REPLIED',
          'ALREADY_REPLIED','WECHAT_ACCEPTED','LOCAL_WINDOW_LIMIT'}


def specs(action, ref, key, confirm):
    text = lambda maximum: {'type':'string','minLength':1,'maxLength':maximum}
    integer = lambda minimum,maximum: {'type':'integer','minimum':minimum,'maximum':maximum}
    message = {'type':'string','pattern':r'^[a-f0-9]{64}$'}
    leaf = [
        schema({'name':text(60),'type':{'type':'string','const':kind},field:text(maximum)})
        for kind,field,maximum in (('view','url',1024),('click','key',128))]
    buttons = {'type':'array','minItems':1,'maxItems':3,'items':{'oneOf':leaf+[
        schema({'name':text(16),'sub_button':{'type':'array','minItems':1,'maxItems':5,
                                             'items':{'oneOf':leaf}}})]}}
    enabled = {'enabled':{'type':'boolean'}}
    removal_target = {'attempt':ref,'index':integer(1,8)}
    menu_change = {'request_key':key, 'confirm':confirm, 'expected_menu_set':message}
    platform = {'type':'string', 'enum':['ios','android','other']}
    tag = integer(1, 2147483647)
    article={'attempt':ref,'index':integer(0,7),'request_key':key,'confirm':confirm}
    rule_target={'qr_request_key':key,'linked_mini_appid':{'type':'string','pattern':'^wx[0-9a-f]{16}$'}}
    rule_change={**rule_target,'request_key':key,'expected_rule':message,'confirm':confirm}
    sessions=[]
    for name in SESSION_WRITES:
        target={'typing':{'type':'boolean'}} if name=='service_typing_status' else {'agent_ref':message}
        fields={'page_ref':PAGE,'index':INDEX,'request_key':key,'confirm':confirm,**target}
        sessions.append(action(name,fields))
        sessions.append(action('check_service_session_change',{**fields,'operation':{'type':'string','const':name}}))
    return [
        *agents.specs(action, ref, key, confirm),
        *news.specs(action, ref, key, confirm),
        *campaign.specs(action, ref, key, confirm),
        *invoice.specs(action, ref, key, confirm),
        *invoice_settings.specs(action, ref, key, confirm),
        *account_quota.specs(action, ref, key, confirm),
        *marketing.specs(action, ref, key, confirm),
        *vision.specs(action, ref, key, confirm),
        *admin.specs(action, ref, key, confirm),
        *store.specs(action, ref, key, confirm),
        action('article_removal_plan',removal_target),
        *(action(name,{**removal_target,'expected_removal':message,'request_key':key,'confirm':confirm}) for name in REMOVALS),
        action('article_removal_status',{'request_key':key}),
        *temporary.specs(action, ref, key, confirm),
        *templates.specs(action, ref, key, confirm),
        action('inspect_menu_set'),
        action('add_conditional_menu', {**menu_change,'buttons':buttons,'platform':platform}, {'tag_id':tag}),
        action('add_conditional_menu', {**menu_change,'buttons':buttons,'tag_id':tag}),
        action('remove_conditional_menu', {**menu_change,'menu_id':{'type':'string','pattern':MENU_ID}}),
        action('remove_all_menus', {**menu_change,'confirm_default_and_all_conditional':confirm}),
        action('menu_set_change_status', {'request_key':key}),
        *(action(name,article) for name in COMMENT_SWITCH),
        *(action(name,{**article,'comment_ref':ref}) for name in COMMENT_ITEMS),
        action('comment_change_status',{'request_key':key}),
        action('inspect_channel_rule',rule_target),
        action('save_channel_rule',{**rule_change,'page_path':{'type':'string','maxLength':512,'pattern':'^'+RULE_PATH+'$'}}),
        *(action(name,rule_change) for name in RULE_WRITES[1:]),
        action('channel_rule_change_status',{'request_key':key}),
        *sessions,action('service_session_change_status',{'request_key':key}),
        action('delete_draft',{'request_key':key,'confirm':confirm,'draft_ref':ref,'expected_version':message}),
        action('draft_delete_status',{'request_key':key}),
        action('create_channel_qr',{'request_key':key,'confirm':confirm,'scene':text(64),'expires_in':integer(60,2592000)}),
        action('channel_qr_status',{'request_key':key}),
        action('create_short_information',{'request_key':key,'confirm':confirm,'information':text(4096),
                                           'expires_in':integer(1,2592000)}, {'renew_from':key}),
        action('resolve_short_information',{'request_key':key}),
        action('set_broadcast_speed',{'request_key':key,'confirm':confirm,
                                     'expected_speed':integer(0,4),'speed':integer(0,4)}),
        action('broadcast_speed_change_status',{'request_key':key}),
        action('operator_capabilities'),
        action('operator_comments',{'attempt':ref,'index':integer(0,7)},
               {'begin':integer(0,999999999),'count':integer(1,20)}),
        action('operator_comment_policy'),
        action('operator_comment_policy_set', enabled),
        action('operator_comment_reply',{'comment_ref':ref,'revision':ref,'text':text(600),'confirm_send':confirm}),
        action('operator_comment_status',{'comment_ref':ref}),
        action('operator_inbox',options={'after':message}),
        action('operator_customer_policy'),
        action('operator_customer_policy_set',enabled),
        action('operator_customer_reply',{'message_ref':message,'revision':ref,'text':text(2000),'confirm_send':confirm}),
        action('operator_customer_status',{'message_ref':message}),
        action('operator_menu_preview',{'request_key':key,'buttons':buttons}),
        action('operator_menu_update',{'request_key':key,'preview_ref':ref,'confirm_replace':confirm}),
        action('operator_menu_status',{'request_key':key}),
    ]


def _capabilities(binding, linked, request, opener):
    http,value=request(binding,linked,'/capabilities',opener=opener)
    advertised=value.get('operator_actions')
    if (http!=200 or value.get('state')!='OBSERVED' or value.get('generation')!=linked['generation']
            or type(advertised) is not dict):
        return None
    if 'broadcast_compose' not in advertised and isinstance(advertised.get('compose_broadcast_draft'),dict):
        # The daily-only site advertises the original compose action name.
        advertised={**advertised,'broadcast_compose':advertised['compose_broadcast_draft']}
    return {name:{'enabled':advertised.get(name,{}).get('enabled') is True,
                  'permission':advertised.get(name,{}).get('permission') is True}
            for name in CAPABILITIES.values() if type(advertised.get(name)) is dict}


def _hex(value, size):
    return type(value) is str and re.fullmatch(f'[a-f0-9]{{{size}}}',value) is not None


def _number(value):
    return type(value) is int and 0<=value<2**53


def _menu(rows):
    result=[]
    for row in rows[:5] if type(rows) is list else []:
        if type(row) is not dict or type(row.get('name')) is not str:
            continue
        name=row['name'][:60]
        if type(row.get('sub_button')) is list:
            result.append({'name':name,'sub_button':_menu_leaves(row['sub_button'])})
        else:
            result.extend(_menu_leaves([row]))
    return result


def _menu_leaves(rows):
    result=[]
    for row in rows[:5]:
        if type(row) is not dict or type(row.get('name')) is not str:
            continue
        field={'view':'url','click':'key'}.get(row.get('type'))
        if field and type(row.get(field)) is str:
            result.append({'name':row['name'][:60],'type':row['type'],field:row[field][:1024]})
    return result


def _project(action, value):
    state=value.get('state')
    if action.endswith(('_policy','_policy_set')):
        revision=value.get('revision')
        if type(value.get('enabled')) is bool and (revision is None or _hex(revision,48)):
            return {'state':'OBSERVED','enabled':value['enabled'],'revision':revision}
    if state not in STATES:
        return {'state':'WECHAT_READ_UNAVAILABLE'}
    out={'state':state}
    if action=='inspect_menu_set' and state=='OBSERVED':
        try:
            return _menu_set(value)
        except (KeyError, ValueError, TypeError):
            return {'state':'WECHAT_READ_UNAVAILABLE'}
    code=value.get('errcode')
    if type(code) is int and 0<=code<1000000:
        out['error_code']=code
    if action=='operator_comments' and state=='OBSERVED':
        source=value.get('items')
        if type(source) is not list or not _number(value.get('total')) or not _number(value.get('observed_pending_in_page')):
            return {'state':'WECHAT_READ_UNAVAILABLE'}
        out.update(total=value['total'],observed_pending_in_page=value['observed_pending_in_page'])
        out['items']=[]
        for row in source[:20]:
            if type(row) is not dict or not _hex(row.get('commentRef'),48) or type(row.get('content')) is not str:
                return {'state':'WECHAT_READ_UNAVAILABLE'}
            history=row.get('replyState')
            if not isinstance(history,str) or history not in STATES:
                history='ALREADY_REPLIED' if row.get('alreadyReplied') is True else 'NOT_REQUESTED'
            item={'comment_ref':row['commentRef'],'text':row['content'][:16384],'reply_state':history}
            for field, label in (('currentReplyPresent','current_reply_present'),('featured','featured')):
                if type(row.get(field)) is bool:
                    item[label]=row[field]
            out['items'].append(item)
    if action=='operator_inbox' and state=='OBSERVED':
        source=value.get('items')
        if type(source) is not list or value.get('source')!='SIGNED_WECHAT_TEXT_INBOX':
            return {'state':'WECHAT_READ_UNAVAILABLE'}
        out['items']=[{k:row[k] for k in ('message_ref','received_at','reply_until','text','reply_state')}
                      for row in source[:20] if type(row) is dict and _hex(row.get('message_ref'),64)
                      and _number(row.get('received_at')) and _number(row.get('reply_until'))
                      and type(row.get('text')) is str and len(row['text'])<=16384 and row.get('reply_state') in STATES]
        out['after']=value.get('after') if _hex(value.get('after'),64) else None
    if action.startswith('operator_menu_'):
        if _hex(value.get('preview_ref'),48):
            out['preview_ref']=value['preview_ref']
        if _number(value.get('expires_at')):
            out['expires_at']=value['expires_at']
        if state=='PREVIEWED' and action=='operator_menu_preview':
            out.update(current_buttons=_menu(value.get('current_buttons')),
                       proposed_buttons=_menu(value.get('proposed_buttons')))
    return out


def _menu_labels(rows, child=False):
    if type(rows) is not list or len(rows)>(5 if child else 3):
        raise ValueError('Invalid menu size')
    items=[]
    for row in rows:
        if type(row) is not dict or type(row.get('name')) is not str or not row['name'].strip():
            raise ValueError('Invalid menu name')
        item={'name':row['name']}
        if 'sub_button' in row:
            if child:
                raise ValueError('Unexpected submenu')
            item['sub_button']=_menu_labels(row['sub_button'],True)
        items.append(item)
    return items


def _menu_set(value):
    revision=value['expected_menu_set']
    rows=value['conditional']
    if not _hex(revision,64) or type(rows) is not list or len(rows)>100:
        raise ValueError('Invalid menu snapshot')
    menus=[]
    ids=set()
    for row in rows:
        ident=row['menu_id']
        if not re.fullmatch(MENU_ID,ident) or int(ident)>=2**64 or ident in ids:
            raise ValueError('Invalid menu identity')
        ids.add(ident)
        rules=row['active_rule_fields']
        if type(rules) is not dict or any(k not in ('tag_id','client_platform_type') or
                not re.fullmatch(r'[0-9]{1,10}',v) for k,v in rules.items()):
            raise ValueError('Invalid match rule')
        menus.append({'menu_id':ident,'items':_menu_labels(row['items']),'active_rule_fields':rules})
    return {'state':'OBSERVED','expected_menu_set':revision,'items':_menu_labels(value['items']),'conditional':menus}


def _comment_change(action, key, http, value):
    fallback='WECHAT_READ_UNAVAILABLE' if action=='comment_change_status' else 'RESULT_UNKNOWN'
    state=value.get('state')
    if http!=200:
        state={400:'INVALID_TOOL_ARGUMENTS',401:'WORKSPACE_AUTH_REQUIRED',403:'WORKSPACE_ACCESS_DENIED',
               404:'REQUEST_RECORD_NOT_VISIBLE' if action=='comment_change_status' else 'COMMENT_TARGET_NOT_VISIBLE',
               409:'OPERATION_CONFLICT',429:'RATE_LIMITED'}.get(http,fallback)
        return {'state':state,'request_key':key}
    preflight=(action in COMMENT_CAPABILITIES and 'request_key' not in value and
               state in ('SOURCE_CHANGED','ORIGINAL_BROADCAST_ID_UNAVAILABLE','WECHAT_REJECTED'))
    if not preflight and value.get('request_key')!=key:
        return {'state':fallback,'request_key':key}
    if state=='ACCEPTED':
        if action in COMMENT_ITEMS or value.get('readback')!='PROVIDER_ACK_ONLY':
            return {'state':fallback,'request_key':key}
    elif (state not in ('OBSERVED','UNKNOWN','WECHAT_REJECTED','SOURCE_CHANGED','ACCEPTED_UNVERIFIED',
                        'ORIGINAL_BROADCAST_ID_UNAVAILABLE') or (state=='OBSERVED' and action in COMMENT_SWITCH)):
        return {'state':fallback,'request_key':key}
    out={'state':state,'request_key':key}
    if value.get('readback') in ('MATCH','DIFFERENT','UNAVAILABLE','PROVIDER_ACK_ONLY'):
        out['readback']=value['readback']
    for field in ('errcode','readback_errcode'):
        if _number(value.get(field)):
            out[field]=value[field]
    return out


def execute(binding,linked,args,request,opener):
    action=args['action']
    if action in templates.PERMISSIONS:
        return templates.execute(binding,linked,args,request,opener)
    if action in temporary.PERMISSIONS:
        return temporary.execute(binding,linked,args,request,opener)
    if action in agents.PERMISSIONS:
        return agents.execute(binding,linked,args,request,opener)
    if action in news.PERMISSIONS:
        return news.execute(binding,linked,args,request,opener)
    if action in campaign.PERMISSIONS:
        return campaign.execute(binding,linked,args,request,opener)
    if action in invoice.PERMISSIONS:
        return invoice.execute(binding,linked,args,request,opener)
    if action in invoice_settings.PERMISSIONS:
        return invoice_settings.execute(binding,linked,args,request,opener)
    if action in account_quota.PERMISSIONS:
        return account_quota.execute(binding,linked,args,request,opener)
    if action in marketing.PERMISSIONS:
        return marketing.execute(binding,linked,args,request,opener)
    if action in vision.PERMISSIONS:
        return vision.execute(binding,linked,args,request,opener)
    if action in admin.PERMISSIONS:
        return admin.execute(binding,linked,args,request,opener)
    if action in store.PERMISSIONS:
        return store.execute(binding,linked,args,request,opener)
    if action=='operator_capabilities':
        actions=_capabilities(binding,linked,request,opener)
        return {'state':'OBSERVED','actions':actions} if actions is not None else {'state':'OPERATOR_UNAVAILABLE'}
    route,method,capability=ROUTES[action]
    # Recheck before changes, even if the UI checked when the page opened. Reads of
    # an already-issued operation remain usable if a write switch is later disabled.
    if method=='POST' and action!='check_service_session_change':
        capabilities=_capabilities(binding,linked,request,opener)
        if not (capabilities or {}).get(capability,{}).get('enabled'):
            # An explicit stop should remain available at the site even if writing is disabled there.
            if not (action.endswith('_policy_set') and args.get('enabled') is False):
                return {'state':'OPERATOR_UNAVAILABLE'}
    fields={key:value for key,value in args.items() if key not in ('action','connection_id')}
    if action in (*SESSION_WRITES,*RULE_WRITES,*COMMENT_CAPABILITIES,*MENU_CHANGES,*REMOVALS):
        fields['operation']=action
    path='/operations/'+route
    if method=='GET' and fields:
        path+='?'+urlencode(fields)
    headers={'Content-Type':'application/json'} if method=='POST' else {}
    http,value=request(binding,linked,path,method=method,headers=headers,
                       data=canonical(fields).encode() if method=='POST' else None,opener=opener)
    if route=='comment-change':
        return _comment_change(action,args['request_key'],http,value)
    if action=='article_removal_plan' and http==200 and value.get('state')=='OBSERVED':
        count=value.get('article_count')
        index=value.get('index')
        if (value.get('mode') in ('publish','notify') and type(index) is int and index==args['index']
                and type(count) is int and index<=count<=8 and _hex(value.get('expected_removal'),64)):
            return {k:value[k] for k in ('state','mode','index','article_count','expected_removal')}
        return {'state':'WECHAT_READ_UNAVAILABLE'}
    if action in (*RULE_WRITES,'inspect_channel_rule') and http==410:
        return {'state':'QR_ORIGIN_EXPIRED',**({'request_key':args['request_key']} if action in RULE_WRITES else {})}
    if action=='inspect_channel_rule' and http in (404,409):
        return {'state':'QR_ORIGIN_UNAVAILABLE' if http==404 else 'QR_ORIGIN_OR_VERSION_CONFLICT'}
    if action=='inspect_channel_rule' and http==200 and value.get('state')=='OBSERVED':
        state=value.get('rule_state')
        page=value.get('page_path')
        if (_hex(value.get('expected_rule'),64) and
                ((state=='ABSENT' and page is None) or (state in ('PUBLISHED','UNPUBLISHED')
                and type(page) is str and 0<len(page.encode('utf-8'))<=2048 and not re.search(r'[?#\x00-\x1f\x7f]',page)))):
            return {'state':'OBSERVED','rule_state':state,'page_path':page,'expected_rule':value['expected_rule']}
        return {'state':'WECHAT_READ_UNAVAILABLE'}
    if action in (*REMOVALS,'article_removal_status',*MENU_CHANGES,'menu_set_change_status',*RULE_WRITES,'channel_rule_change_status','delete_draft','draft_delete_status','create_channel_qr','channel_qr_status',*SESSION_WRITES,'service_session_change_status','check_service_session_change',
                  'set_broadcast_speed','broadcast_speed_change_status','create_short_information','resolve_short_information'):
        key=args['request_key']
        out={'request_key':key}
        if http==404 and action in (*SESSION_WRITES,'check_service_session_change'):
            return {**out,'state':'SELECTION_OR_REQUEST_UNAVAILABLE','recovery':'CHECK_ORIGINAL_KEY_AND_RESELECT_SAME_SUBJECT'}
        if http==200:
            state=value.get('state')
            if action in MENU_CHANGES and state=='MENU_BASELINE_UNVERIFIED' and 'request_key' not in value:
                out['state']=state
            elif action in (*REMOVALS,*MENU_CHANGES,*RULE_WRITES,'delete_draft','set_broadcast_speed',*SESSION_WRITES) and state in ('SOURCE_CHANGED','WECHAT_REJECTED') and 'request_key' not in value:
                out['state']=state
            elif value.get('request_key')==key and state in ('OBSERVED','ACCEPTED_UNVERIFIED','UNKNOWN','WECHAT_REJECTED'):
                out['state']=state
            if action=='resolve_short_information' and value.get('request_key')==key and state=='EXPIRED':
                out['state']='EXPIRED'
            if action in ('create_channel_qr','channel_qr_status') and value.get('request_key')==key:
                if state not in ('ACCEPTED','UNKNOWN','WECHAT_REJECTED','EXPIRED'):
                    return {'request_key':key,'state':'RESULT_UNKNOWN' if method=='POST' else 'WECHAT_READ_UNAVAILABLE'}
                if state=='EXPIRED':
                    return {**out,'state':state}
                if state=='ACCEPTED':
                    url=value.get('qr_url')
                    if (isinstance(url,str) and len(url)<=4096 and re.fullmatch(
                            r'https://mp\.weixin\.qq\.com/cgi-bin/showqrcode\?ticket=(?:[A-Za-z0-9*._~-]|%[0-9A-Fa-f]{2})+',url)
                            and _number(value.get('expires_at')) and value['expires_at']>0):
                        return {**out,'state':state,'qr_url':url,'expires_at':value['expires_at']}
            if (action=='service_typing_status' or (action=='check_service_session_change' and
                    args['operation']=='service_typing_status')) and state in ('OBSERVED','ACCEPTED_UNVERIFIED'):
                return {'request_key':key,'state':'RESULT_UNKNOWN' if action=='service_typing_status' else 'WECHAT_READ_UNAVAILABLE'}
            if (action in ('service_typing_status','service_session_change_status','check_service_session_change')
                    and value.get('request_key')==key and state=='ACCEPTED'
                    and value.get('readback')=='CLIENT_DISPLAY_UNOBSERVED'):
                out.update(state=state,readback=value['readback'])
            if 'state' in out:
                if action in (*REMOVALS,'article_removal_status') and 'request_key' in value:
                    index=value.get('index')
                    if type(index) is not int or not 1<=index<=8 or index!=args.get('index',index):
                        return {**out,'state':'RESULT_UNKNOWN' if method=='POST' else 'WECHAT_READ_UNAVAILABLE'}
                    out['index']=index
                    if value.get('group_state') in ('SENDING','SEND_SUCCESS','SEND_FAIL','DELETE'):
                        out['group_state']=value['group_state']
                    if value.get('readback') in ('GROUP_STATE_ONLY','SYSTEM_BLOCKED'):
                        out['readback']=value['readback']
                if action in (*MENU_CHANGES,'menu_set_change_status'):
                    ident=value.get('menu_id')
                    if ident is not None:
                        if type(ident) is not str or not re.fullmatch(MENU_ID,ident) or int(ident)>=2**64:
                            return {**out,'state':'RESULT_UNKNOWN' if method=='POST' else 'WECHAT_READ_UNAVAILABLE'}
                        out['menu_id']=ident
                    if value.get('readback')=='UNATTRIBUTED':
                        out['readback']='UNATTRIBUTED'
                if action in ('delete_draft','draft_delete_status') and 'request_key' in value:
                    ref=value.get('draft_ref')
                    if not _hex(ref,48) or (action=='delete_draft' and ref!=args['draft_ref']):
                        return {**out,'state':'RESULT_UNKNOWN' if method=='POST' else 'WECHAT_READ_UNAVAILABLE'}
                    out['draft_ref']=ref
                    if value.get('readback') in ('MISSING','STILL_PRESENT'):
                        out['readback']=value['readback']
                if value.get('readback') in ('MATCH','DIFFERENT','UNAVAILABLE','UNVERIFIED'):
                    out['readback']=value['readback']
                for field in ('errcode','readback_errcode'):
                    if _number(value.get(field)):
                        out[field]=value[field]
                if action=='resolve_short_information' and state=='OBSERVED' and out.get('readback')!='UNAVAILABLE':
                    text=value.get('information')
                    if (type(text) is not str or not 0<len(text.encode('utf-8'))<=4096
                            or not _number(value.get('create_time')) or not _number(value.get('expire_seconds'))
                            or value['create_time']==0 or value['expire_seconds']>2592000):
                        return {'request_key':key,'state':'WECHAT_READ_UNAVAILABLE'}
                    out.update(information=text,create_time=value['create_time'],expire_seconds=value['expire_seconds'])
                return out
        return {**out,'state':{400:'INVALID_TOOL_ARGUMENTS',401:'WORKSPACE_AUTH_REQUIRED',
                403:'WORKSPACE_ACCESS_DENIED',404:'REQUEST_RECORD_NOT_VISIBLE',409:'OPERATION_CONFLICT',
                429:'RATE_LIMITED'}.get(http, 'RESULT_UNKNOWN' if method=='POST' and action!='check_service_session_change' else 'WECHAT_READ_UNAVAILABLE')}
    if http==200:
        projected=_project(action,value)
        if projected.get('state')=='WECHAT_READ_UNAVAILABLE' and method=='POST':
            return {'state':'RESULT_UNKNOWN'}
        return projected
    if method=='POST' and (not http or http>=500):
        return {'state':'RESULT_UNKNOWN'}
    return {'state':{400:'INVALID_OPERATOR_ARGUMENTS',401:'WORKSPACE_AUTH_REQUIRED',403:'WORKSPACE_ACCESS_DENIED',
        404:'OPERATOR_UNAVAILABLE',409:'OPERATOR_CONFLICT',429:'RATE_LIMITED'}.get(http,'WECHAT_READ_UNAVAILABLE')}
