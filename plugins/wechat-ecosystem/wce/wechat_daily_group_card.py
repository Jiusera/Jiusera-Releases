"""Open one saved draft and preview it to this account's approved recipient."""
from urllib.parse import urlencode
import secrets

from wce import wechat_authorized_drafts as drafts
from wce import wechat_codex_scope as scope
from wce import wechat_managed_write as writes
from wce.contracts import WCEError
from wce.own_connection_policy import atomic_write, locked, read_optional
from wce.prepared_contracts import strict_validate
from wce.service import canonical, digest
from wce.tools import schema
from wce import wechat_saved_audience as audience, wechat_reader_queries as readers
from . import wechat_daily_group_status as group_status, wechat_daily_card_delivery as card_delivery
from . import wechat_daily_retraction as retraction

BATCH = 'own.wechat.daily.batch'
OPEN = 'own.wechat.daily.preview'
CLICK = 'wce.ui.daily.preview'
URI = 'ui://jiusera-wx-daily/batch-preview.html'
ROUTE = '/operations/broadcast-preview'
branch = next(s for s in writes.SPEC['oneOf'] if 'production_batch' in s['required'])
BATCH_SCHEMA = schema({k:v for k,v in branch['properties'].items() if k!='action'})
OPEN_SCHEMA = schema({'connection_id':scope.ID,'draft_ref':{'type':'string','pattern':drafts.REF.pattern}})
HANDLE = {'type':'string','minLength':32,'maxLength':100}
REVISION = {'type':'string','pattern':'^[0-9a-f]{64}$'}
FORM_FIELDS = {'document_version':REVISION, 'expected_selection_revision':REVISION}
SAVE_FIELDS = {'audience':{'type':'string','enum':['ALL_FOLLOWERS','TAG','RECIPIENTS']},
               'tag_id':readers.TAG,
               'selections':{'type':'array','minItems':2,'maxItems':10000,'uniqueItems':True,
                             'items':schema({'page_ref':readers.PAGE,'index':readers.INDEX})}}
def form(action, required=None, optional=None):
    return schema({'action':{'type':'string','const':action}, 'handle':HANDLE, **(required or {})}, optional)

FORMS = {'open':form('open'), 'preview':form('preview',{'review_revision':REVISION}),
         'audience_readers':form('audience_readers',FORM_FIELDS,{'continue_from_page':readers.PAGE}),
         'save_audience':form('save_audience',{**FORM_FIELDS,'audience':SAVE_FIELDS['audience']},
                              {k:v for k,v in SAVE_FIELDS.items() if k!='audience'})}
FORMS.update({
    'retract':form('retract',{'retraction_revision':REVISION,'confirm':{'type':'boolean','const':True}}),
    'verify':form('verify'),
    'manual_dispatch':form('manual_dispatch',{'document_version':REVISION,'delivery_revision':REVISION,
                            'confirm':{'type':'boolean','const':True}},
                            {'manual_audience':{'type':'string','enum':['ALL_FOLLOWERS','TAG']},'tag_id':readers.TAG}),
    'preview_challenge':form('preview_challenge',{'document_version':REVISION}),
    'targeted_preview':form('targeted_preview',{'document_version':REVISION,
        'challenge_id':{'type':'string','pattern':r'^[A-Za-z0-9_-]{1,128}$'},
        'recipient_envelope':{'type':'string','pattern':r'^[A-Za-z0-9_-]{200,1100}$'}}),
})
APP_FIELDS = {key:value for branch in FORMS.values() for key,value in branch['properties'].items()
              if key not in ('action','handle')}
TOOLS = [
    {'name':BATCH,'title':'保存本批图文','description':'Append an eligible article to the existing full-eight queue.','inputSchema':BATCH_SCHEMA},
    {'name':OPEN,'title':'打开公众号八篇组稿','description':'Open the exact managed account and draft as a read-only native card for the current authorized chat. The operator can preview, select recipients, or confirm sending only in that card, subject to the account and platform. Use refresh for original results.',
     'inputSchema':OPEN_SCHEMA,'_meta':{'ui':{'resourceUri':URI}}},
    {'name':CLICK,'description':'Read the bound draft, or take an explicit action on its open card.',
     'inputSchema':schema({'action':{'type':'string','enum':list(FORMS)},'handle':HANDLE},APP_FIELDS),
     '_meta':{'ui':{'visibility':['app']}}},
]


def receipt(binding, linked, key, method='GET', fields=None):
    path = ROUTE if fields else ROUTE + '?request_key=' + key
    options = {'method':method, 'data':canonical(fields).encode(), 'headers':{'Content-Type':'application/json'}} if fields else {}
    http, row = writes._request(binding, linked, path, **options)
    if http == 200 and row.get('request_key') == key and row.get('state') in ('ACCEPTED','UNKNOWN','WECHAT_REJECTED'):
        result = {'state':row['state'],'request_key':key}
        if type(row.get('errcode')) is int:
            result['error_code'] = row['errcode']
        return result
    return {'state':'PREVIEW_STATUS_UNVERIFIED','http_status':http,'request_key':key}


def current_recipient(binding, linked):
    http, caps = writes._request(binding, linked, '/capabilities')
    actions = caps.get('operator_actions')
    if http != 200 or caps.get('generation') != linked['generation'] or caps.get('state') != 'OBSERVED':
        return None, 'CAPABILITIES_UNAVAILABLE'
    if not isinstance(actions,dict):
        return None, 'PREVIEW_UNAVAILABLE'
    for name in ('broadcast_recipient','broadcast_preview'):
        flag = actions.get(name)
        if not isinstance(flag,dict) or flag.get('permission') is not True or flag.get('enabled') is not True:
            return None, 'PREVIEW_UNAVAILABLE'
    http, row = writes._request(binding, linked, '/operations/broadcast-recipient')
    ref = row.get('recipient_ref')
    if http == 200 and row.get('state') == 'OBSERVED' and isinstance(ref,str) and drafts.REF.fullmatch(ref):
        return ref, None
    return None, 'RECIPIENT_UNVERIFIED'


def view(host, cid, gen, ref, confirmation=None):
    binding = host.binding
    linked = drafts.account(binding, host, cid, frozenset((7,)))
    if linked['generation']!=gen:
        raise WCEError('GRANT_CHANGED')
    marker = binding.root / ('daily-owner-preview-' + digest([cid,gen,ref]) + '.json')
    with locked(marker.with_suffix('.lock')):
        previous = read_optional(marker)
        last = receipt(binding,linked,previous['key']) if previous else None
        draft = host.product.call(drafts.TOOL,{'action':'read','connection_id':cid,'draft_ref':ref})
        if draft.get('state') != 'OBSERVED':
            status=group_status.read(binding,linked,ref)
            original=status['broadcast']
            if original['state']=='REGISTERED' and any(task.get('article_count')==8 for task in original['attempts']):
                from .wechat_daily_delivery import policy
                active=policy(binding,linked)
                status['push_enabled']=active['enabled'] if active else None
                return {'state':'GROUP_STATUS_AVAILABLE','draft_ref':ref,'article_count':8,
                        'draft_readback':{'state':draft.get('state','GROUP_READBACK_UNAVAILABLE')},
                        'group_status':status,'prior_preview':last}
            return {'state':draft.get('state','GROUP_READBACK_UNAVAILABLE'),'prior_preview':last}
        if (draft.get('article_count')!=8 or not draft.get('document_version') or draft.get('draft_ref')!=ref
                or draft.get('connection_id')!=cid or draft.get('grant_generation')!=gen):
            return {'state':'EIGHT_SAVED_ARTICLES_REQUIRED','article_count':draft.get('article_count'),'prior_preview':last}
        version = draft['document_version']
        projection = draft['expected_projection_sha256']
        base = {'draft_ref':ref,'document_version':version,'article_titles':[a['title'] for a in draft['articles']]}
        if previous and (previous['version'] == version or last['state'] not in ('ACCEPTED','WECHAT_REJECTED')):
            return {**base, **last, 'preview_version':previous['version']}
        recipient, error = current_recipient(binding,linked)
        if error:
            return {**base,'state':error}
        revision = digest([cid,gen,ref,version,projection,recipient])
        if confirmation is None:
            return {**base,'state':'WAITING_FOR_OFFICIAL_PREVIEW','review_revision':revision}
        if not secrets.compare_digest(confirmation,revision):
            return {**base,'state':'PREVIEW_CHANGED_OR_EXPIRED'}
        key = 'owner-preview-' + revision[:40]
        fields = {'request_key':key,'confirm':True,'recipient_ref':recipient,'draft_ref':ref,
                  'expected_version':version,'expected_projection_sha256':projection}
        atomic_write(marker,{'key':key,'version':version})
        return {**base, **receipt(binding,linked,key,'POST',fields),'preview_version':version}


def audience_state(host,cid,gen,row):
    if not row.get('document_version') or len(row.get('article_titles',[]))!=8:
        return row
    linked=drafts.account(host.binding,host,cid,frozenset((7,)))
    if linked['generation']!=gen:
        raise WCEError('GRANT_CHANGED')
    status=audience.preferences(host.binding,linked,{'action':audience.STATUS},writes._request)
    return {**row,'audience_settings':status}


def group_state(host,cid,gen,row):
    row=audience_state(host,cid,gen,row)
    if not row.get('document_version') or len(row.get('article_titles',[]))!=8:
        return row
    linked=drafts.account(host.binding,host,cid,frozenset((7,)))
    if linked['generation']!=gen:
        raise WCEError('GRANT_CHANGED')
    return with_delivery(host,linked,cid,gen,row)


def with_delivery(host,linked,cid,gen,row):
    status = group_status.read(host.binding,linked,row['draft_ref'])
    delivery = card_delivery.view(host.binding,linked,row)
    if delivery['manual'].get('state')=='READY' and not preview_observed(host.binding,linked,row):
        delivery['manual']={'state':'OFFICIAL_PREVIEW_REQUIRED','mode':'MANUAL'}
    if type(delivery['push_enabled']) is bool:
        status['push_enabled'] = delivery['push_enabled']
    return {**row,'group_status':status,'daily_delivery':delivery}


def card_audience(host,cid,gen,args):
    ref=host.review_ref
    row=audience_state(host,cid,gen,view(host,cid,gen,ref))
    status=row.get('audience_settings',{})
    before=status.get('audience',{}).get('selection_revision')
    if row.get('document_version')!=args['document_version'] or len(row.get('article_titles',[]))!=8:
        return {**row,'audience_action':'ORIGINAL_GROUP_CHANGED'}
    if before!=args['expected_selection_revision']:
        return {**row,'audience_action':'AUDIENCE_CHANGED'}
    options=status.get('options',{})
    linked=drafts.account(host.binding,host,cid,frozenset((7,)))
    if args['action']=='audience_readers':
        if options.get('recipients') is not True:
            return {'audience_action':'AUDIENCE_UNAVAILABLE'}
        path='/operations/followers-page'
        if 'continue_from_page' in args:
            path+='?'+urlencode({'continue_from_page':args['continue_from_page']})
        code,page=writes._request(host.binding,linked,path)
        if code!=200 or page.get('state')!='OBSERVED':
            return {'audience_action':'READER_PAGE_UNAVAILABLE'}
        return {'audience_action':'READERS_OBSERVED', **{k:page[k] for k in
                ('page_ref','count','first_index','last_index','next_page') if k in page}}

    fields={k:args[k] for k in ('audience','tag_id','selections') if k in args}
    bound={'connection_id':cid,'action':audience.SET,**fields}
    strict_validate(bound,{'oneOf':audience.specs(writes._action)[1:]})
    response=audience.preferences(host.binding,linked,
        {**bound,'expected_selection_revision':before},writes._request)
    fresh={**row,'audience_settings':response['preferences']} if 'preferences' in response else audience_state(host,cid,gen,row)
    stored=fresh.get('audience_settings',{})
    observed=stored.get('audience',{})
    saved=(response.get('state')=='OBSERVED' and stored.get('audience_saved') is True and
           observed.get('selection_revision')==response.get('audience',{}).get('selection_revision'))
    return {**with_delivery(host,linked,cid,gen,fresh),
            'audience_action':'SAVED' if saved else response.get('state')
            if response.get('state')!='OBSERVED' else 'AUDIENCE_SAVE_UNCONFIRMED'}


def preview_observed(binding,linked,row):
    if row.get('state')=='ACCEPTED' and row.get('preview_version')==row.get('document_version'):
        return True
    marker=read_optional(card_delivery._path(binding,linked,row['draft_ref'],'targeted-preview'))
    if marker and marker.get('version')==row['document_version']:
        current=card_delivery._preview_read(binding,linked,row['draft_ref'])
        return current and current['state']=='ACCEPTED'
    return False


def card(host,cid,gen,ref,args):
    command=args['action']
    host.review_ref=ref
    if command=='open':
        row=group_state(host,cid,gen,view(host,cid,gen,ref))
        if row.get('group_status',{}).get('broadcast',{}).get('state')=='REGISTERED':
            linked=drafts.account(host.binding,host,cid,frozenset((7,)))
            if linked['generation']==gen:
                row['retraction']=retraction.call(host.binding,linked,ref)
        return row
    if command=='audience_readers':
        return card_audience(host,cid,gen,args)
    with scope.authorized_write(host.registry,cid):
        if command in ('retract','verify'):
            linked=drafts.account(host.binding,host,cid,frozenset((7,)))
            if linked['generation']!=gen:
                raise WCEError('GRANT_CHANGED')
            return retraction.call(host.binding,linked,ref,command,args.get('retraction_revision'))
        if command=='save_audience':
            return card_audience(host,cid,gen,args)
        if command in card_delivery.ACTIONS:
            if command=='manual_dispatch':
                linked=drafts.account(host.binding,host,cid,frozenset((7,)))
                row=view(host,cid,gen,ref)
                if row.get('document_version')!=args['document_version'] or not preview_observed(host.binding,linked,row):
                    return {'state':'OFFICIAL_PREVIEW_REQUIRED'}
            return card_delivery.action(host,cid,gen,args)
        return view(host,cid,gen,ref,args['review_revision'])
