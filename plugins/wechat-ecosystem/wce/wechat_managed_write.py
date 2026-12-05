"""Fixed, generation-bound WeChat maintenance operations for scanned accounts."""
import base64
import binascii
from datetime import date, datetime
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request

from . import wechat_saved_audience as saved_audience
from . import wechat_default_broadcast as default_push
from . import wechat_managed_statistics as statistics
from . import wechat_operator_tools as operator
from . import wechat_managed_service_reads as service_reads
from . import wechat_managed_tag_change as tags
from . import wechat_managed_reader_selection as readers
from .bounded_file import FileSource
from .contracts import WCEError
from .publication_contract import strict_json
from .service import canonical
from .tools import schema
from .wechat_authorized_drafts import CONNECTION, HOST, PUBLISHED_ID, REF, SHA
from .wechat_managed_campaign import TASK, task_id
from .domestic_network import open_for
from .wechat_component_binding import WECHAT, _NoRedirect

TOOL = 'own.wechat.authorized_write'
KEY = {'type':'string','pattern':r'^[A-Za-z0-9_-]{8,120}$'}
REF_SPEC = {'type':'string','pattern':r'^[0-9a-f]{48}$'}
SHA_SPEC = {'type':'string','pattern':r'^[0-9a-f]{64}$'}
MIME = {'type':'string','enum':['image/jpeg','image/png','video/mp4']}
TITLE = {'type':'string','minLength':1,'maxLength':64}
CONTENT = {'type':'string','minLength':1,'maxLength':40000}
SHORT = {'type':'string','maxLength':120}
URL = {'type':'string','maxLength':2048}
ACK = {'type':'boolean','const':True}
DESCRIPTION = schema({'title':TITLE,'introduction':{'type':'string','minLength':1,'maxLength':120}})
EDITORIAL = {'author':{'type':'string','maxLength':16}, 'digest':SHORT, 'content_source_url':URL}
ARTICLE = schema({'title':{'type':'string','minLength':1,'maxLength':32,'x-wce-maxUtf8Bytes':128},'content':CONTENT,'cover_ref':REF_SPEC}, EDITORIAL | {
    'inline_refs':{'type':'array','maxItems':64,'items':REF_SPEC},
    'need_open_comment':{'type':'integer','enum':[0,1]},
    'only_fans_can_comment':{'type':'integer','enum':[0,1]},
})
PUBLISH = {'request_key':KEY,'confirm':ACK,'draft_ref':REF_SPEC,
           'expected_projection_sha256':SHA_SPEC,
           'article_count':{'type':'integer','minimum':1,'maximum':8}}
CHANGES = dict(schema({}, EDITORIAL | {'title':TITLE,'content':CONTENT,
    'inline_refs':{'type':'array','maxItems':64,'uniqueItems':True,'items':REF_SPEC}}), minProperties=1)


def _action(name, fields=None, options=None):
    return schema({'connection_id':CONNECTION,'action':{'type':'string','const':name}} | (fields or {}), options or {})


SPEC = {'oneOf':[
    _action('capabilities'),
    *saved_audience.specs(_action),
    _action(default_push.STATUS),
    _action(default_push.SET,{'enabled':{'type':'boolean'}}),
    _action('create',{'request_key':KEY,'confirm':ACK,'production_batch':KEY,
            'batch_index':{'type':'integer','minimum':0,'maximum':2147483647},
            'articles':{'oneOf':[{'type':'array','minItems':n,'maxItems':n,'items':ARTICLE} for n in (1,8)]}}),
    *statistics.specs(_action),
    *service_reads.specs(_action),
    *readers.specs(_action),
    *tags.specs(_action, KEY, ACK),
    _action('readers_total'),
    *(_action(name) for name in ('material_counts','draft_count','online_service_accounts')),
    _action('materials',{'media_type':{'type':'string','enum':['image','video','voice','news']}},
        {'offset':{'type':'integer','minimum':0,'maximum':999999999},
         'count':{'type':'integer','minimum':1,'maximum':20}}),
    _action('overview'),
    _action('overview', {'begin_date':statistics.DAY, 'end_date':statistics.DAY}),
    *operator.specs(_action, REF_SPEC, KEY, ACK),
    *(_action(action) for action in ('menu_current','menu_api','reader_tags','reply_config','service_accounts')),
    _action('publish_ordinary',PUBLISH,{'retry_from':REF_SPEC,'fallback_from':REF_SPEC}),
    _action('publish_broadcast',PUBLISH | {'audience':{'type':'string','const':'ALL_FOLLOWERS'}},{'retry_from':REF_SPEC}),
    _action('publication_status',{'request_key':KEY}),
    _action('publication_read',{'request_key':KEY,'publish_id':TASK,'article_count':PUBLISH['article_count']}),

    *(_action(action, {field:{'type':'string','pattern':r'^\d{4}-\d{2}-\d{2}$'}
        for field in ('begin_date','end_date')}) for action in ('reader_summary','reader_cumulative','article_summary')),
    _action('upload', {'request_key':KEY,'confirm':ACK, 'kind':{'type':'string','enum':['cover','inline','video']},
        'source':{'oneOf':[
            schema({'mime_type':MIME,'base64':{'type':'string','minLength':4,'maxLength':4*((700*1024+2)//3)}}),
            schema({'mime_type':MIME,'absolute_path':{'type':'string','minLength':1,'maxLength':4096}})]}},
        {'video_description':DESCRIPTION}),
    _action('media_status', {'request_key':KEY}),
    _action('media_read', {'media_ref':REF_SPEC}),
    _action('create', {'request_key':KEY,'confirm':ACK,'articles':{'type':'array','minItems':1,'maxItems':8,'items':ARTICLE}}),
    _action('create_status', {'request_key':KEY}),
    _action('create_status', {'request_key':KEY,'expected_draft_ref':REF_SPEC,
            'original_articles':{'type':'array','minItems':1,'maxItems':8,'items':
                {**ARTICLE,'properties':{**ARTICLE['properties'],'title':{**TITLE,'x-wce-maxUtf8Bytes':256}}}}}),
    _action('update', {'draft_ref':REF_SPEC,'request_key':KEY,'confirm':ACK,
                       'expected_version':SHA_SPEC,'index':{'type':'integer','minimum':0,'maximum':7},'changes':CHANGES}),
    _action('update_status', {'draft_ref':REF_SPEC,'request_key':KEY}),
]}

AVAILABLE = {'cover':'cover_upload','inline':'inline_upload','video':'video_upload',
             'create':'draft_create','update':'draft_save',
             'publish_ordinary':'ordinary_publish','publish_broadcast':'broadcast'}
LIMITS = {'cover':10000000,'inline':999999,'video':10000000}
HTTP_FAILURES={401:'WORKSPACE_AUTH_REQUIRED',403:'WORKSPACE_ACCESS_DENIED',404:'READ_UNAVAILABLE',
               409:'GRANT_CHANGED',413:'WECHAT_MEDIA_INVALID',415:'WECHAT_MEDIA_INVALID',
               429:'RATE_LIMITED',503:'WECHAT_READ_UNAVAILABLE'}
MAX_REPLY = 64*1024
OPERATIONS={'menu_current':'menu-current','menu_api':'menu-api','reader_tags':'tags',
            'reply_config':'reply-config','service_accounts':'service-accounts'}
OPERATING_FIELDS={
    'menu_current':('open','buttons'),'menu_api':('buttons','conditional_count'),
    'reader_tags':('items',),'reply_config':('follow_reply_enabled','auto_reply_enabled',
        'follow_reply_configured','default_reply_configured','keyword_rule_count'),
    'service_accounts':('account_count','online_count'),
}


INVENTORY_PERMISSIONS={'material_counts':(11,100),'materials':(11,100),'draft_count':(11,100),
                       'online_service_accounts':(1,6,19,100,101)}
_INVENTORY_PATHS={'material_counts':'material-counts','materials':'materials','draft_count':'draft-count',
                  'online_service_accounts':'online-service-accounts'}
_COUNT_FIELDS={'material_counts':('voice_count','video_count','image_count','news_count'),
               'draft_count':('total_count',),'online_service_accounts':('online_count','reported_count')}

def _safe_integer(value):
    return type(value) is int and 0<=value<=2**53-1

def _inventory_read(binding,linked,args,opener):
    action=args['action']
    if action=='qr_rule_page' and args['linked_mini_appid']==linked['appid']:
        raise WCEError('INVALID_TOOL_ARGUMENTS')
    route=(_INVENTORY_PATHS | service_reads.ROUTES | readers.ROUTES)[action]
    path='/operations/'+route
    projector=readers if action in readers.ROUTES else service_reads if action in service_reads.ROUTES else None
    if projector:
        path+=projector.query(args)
    if action=='materials':
        media_type=args['media_type'];offset=args.get('offset',0);count=args.get('count',20)
        path+='?'+urlencode({'media_type':media_type,'offset':offset,'count':count})
    status,value=_request(binding,linked,path,opener=opener)
    unavailable={'state':'WECHAT_READ_UNAVAILABLE'}
    if status!=200:
        if action=='reader_service_history' and status==404 and 'history_cursor' in args:
            return {'state':'HISTORY_PAGE_UNAVAILABLE','recovery':'RESELECT_READER_AND_RESTART_TIME_WINDOW'}
        if action in readers.ROUTES or action in ('preview_menu_for_reader','reader_service_session','reader_service_history'):
            if status==400:
                return {'state':'READER_SELECTION_INVALID'}
            if status==404 and ('page_ref' in args or 'continue_from_page' in args):
                return {'state':'READER_PAGE_UNAVAILABLE','recovery':'RELOAD_ACCOUNT_LIST'}
            if status==409 and 'continue_from_page' in args:
                return {'state':'READER_PAGE_OR_GRANT_CHANGED','recovery':'RELOAD_ACCOUNT_LIST'}
        if action=='service_sessions' and status==404:
            return {'state':'SERVICE_AGENT_UNAVAILABLE','recovery':'RELOAD_ACCOUNT_SERVICE_DIRECTORY'}
        return {'state':HTTP_FAILURES.get(status,'WECHAT_READ_UNAVAILABLE')}
    if 'generation' in value and (type(value['generation']) is not int or value['generation']!=linked['generation']):
        return {'state':'GRANT_CHANGED'}
    err=value.get('errcode')
    if value.get('state')=='WECHAT_REJECTED' and type(err) is int and err!=0 and -2**31<=err<2**31:
        return {'state':'WECHAT_REJECTED','error_code':err}
    stamp=value.get('fetched_at')
    if value.get('state')!='OBSERVED' or not _safe_integer(stamp) or not stamp:
        return unavailable
    result={'state':'OBSERVED','fetched_at':stamp}
    if projector:
        try:
            return result | projector.project(action,value,args)
        except WCEError:
            return unavailable
    if action in _COUNT_FIELDS:
        source=value.get('counts') if action=='material_counts' else value
        if type(source) is not dict:
            return unavailable
        counts={key:source.get(key) for key in _COUNT_FIELDS[action]}
        if not all(map(_safe_integer,counts.values())):
            return unavailable
        if action=='online_service_accounts' and counts['online_count']>counts['reported_count']:
            return unavailable
        return result | ({'counts':counts} if action=='material_counts' else counts)
    total=value.get('total_count');size=value.get('item_count');rows=value.get('items')
    if (value.get('media_type')!=media_type or not _safe_integer(value.get('count')) or value['count']!=count
            or not _safe_integer(value.get('offset')) or value['offset']!=offset
            or not _safe_integer(total) or not _safe_integer(size)
            or type(rows) is not list or len(rows)!=size or size>count or (size and offset+size>total)):
        return unavailable
    next_offset=value.get('next_offset')
    expected_next=offset+size if size and offset+size<total else None
    if ('next_offset' not in value or next_offset!=expected_next
            or (next_offset is not None and not _safe_integer(next_offset))):
        return unavailable
    items=[]
    seen=set()
    for row in rows:
        if type(row) is not dict:
            return unavailable
        ref=row.get('material_ref')
        if type(ref) is not str or not ref or len(ref)>512 or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in ref):
            return unavailable
        if ref in seen:
            return unavailable
        seen.add(ref)
        item={'material_ref':ref}
        if 'update_time' in row:
            if not _safe_integer(row['update_time']):
                return unavailable
            item['update_time']=row['update_time']
        items.append(item)
    return result | {'media_type':media_type,'offset':offset,'count':count,'total_count':total,
                     'item_count':size,'next_offset':next_offset,'items':items}


def _cumulative(binding, linked, args, opener):
    begin, end = args['begin_date'], args['end_date']
    try:
        days = (date.fromisoformat(end) - date.fromisoformat(begin)).days + 1
    except ValueError:
        days = 0
    if not 1 <= days <= 7:
        return {'state': 'INVALID_DATE_RANGE'}
    path = '/operations/reader-cumulative?' + urlencode({'begin_date': begin, 'end_date': end})
    status, value = _request(binding, linked, path, opener=opener)
    unavailable = {'state': 'WECHAT_READ_UNAVAILABLE'}
    if status == 400:
        return {'state': 'INVALID_DATE_RANGE'}
    if status != 200:
        return {'state': HTTP_FAILURES.get(status, unavailable['state'])}
    if 'generation' in value and (type(value['generation']) is not int or value['generation'] != linked['generation']):
        return {'state': 'GRANT_CHANGED'}
    if value.get('state') == 'WECHAT_REJECTED' and type(value.get('errcode')) is int and value['errcode'] != 0:
        return {'state': 'WECHAT_REJECTED', 'error_code': value['errcode']}
    if value.get('state') == 'DATE_UNAVAILABLE':
        return {'state': 'DATE_UNAVAILABLE'}
    items, stamp = value.get('items'), value.get('fetched_at')
    if (value.get('state') != 'OBSERVED' or value.get('source') != 'WECHAT_USER_CUMULATIVE_STATISTICS'
            or type(items) is not list or len(items) > days or not _safe_integer(stamp) or stamp == 0):
        return unavailable
    rows = {}
    for item in items:
        if type(item) is not dict or not _safe_integer(item.get('cumulative_users')):
            return unavailable
        observed_day = item.get('date')
        try:
            canonical_day = date.fromisoformat(observed_day).isoformat()
        except (TypeError, ValueError):
            return unavailable
        if observed_day != canonical_day or not begin <= observed_day <= end or observed_day in rows:
            return unavailable
        rows[observed_day] = {'date': observed_day, 'cumulative_users': item['cumulative_users']}
    return {'state': 'OBSERVED', 'items': list(rows.values()), 'source': value['source'], 'fetched_at': stamp}



def descriptor():
    return {'name':TOOL,'title':'管理员扫码号素材和草稿',
        'description':('Only enabled operations for the selected scanned account. Upload one selected file, '
            'create a news draft, or save an exact original draft version. Ordinary publish and broadcast are separate '
            'explicit user actions. On uncertain results query publication_status with the original key. '
            'Read an ordinary submission by its returned publish_id using publication_read, the original key and article count.'),
        'inputSchema':SPEC,'annotations':{'openWorldHint':True,'destructiveHint':True},
        '_meta':{'ui':{'visibility':['app','model']}}}


def _request(binding, linked, path, *, method='GET', data=None, headers=None, opener=None):
    proof=binding.proof.read()
    if proof is None:
        return 401,{'state':'WORKSPACE_AUTH_REQUIRED'}
    bearer=proof.reveal_for_adapter()
    if data is not None and bearer.encode() in data:
        raise WCEError('REQUEST_SECRET_REFLECTION')
    url=HOST+'/jiusera/api/wechat/accounts/'+linked['appid']+path
    request=Request(url,data=data,method=method,headers={
        'Accept':'application/json','Authorization':'Bearer '+bearer,
        'X-Jiusera-Grant-Generation':str(linked['generation']),**(headers or {})})
    network=opener or open_for(binding.registry,WECHAT,_NoRedirect)
    overview=method=='GET' and path.partition('?')[0]=='/operations/overview'
    max_bytes=256*1024 if overview or path.startswith(('/operations/article-summary?','/operations/article-daily-readers?','/operations/article-daily-shares?','/operations/article-account-summary?')) else MAX_REPLY
    # The site can return 1,000 catalogue rows or 100 selected reader profiles in one bounded read.
    if method=='GET' and path.partition('?')[0] in {
        '/capabilities','/operations/tags','/operations/service-directory','/operations/account-templates','/operations/subscription-categories','/operations/subscription-templates',
        '/operations/subscription-keywords','/operations/message-statistics','/operations/reader-batch-info',
        '/operations/template-library','/operations/template-industry-plan','/operations/store-categories',
    }:
        max_bytes=4*1024*1024
    elif method=='POST' and path=='/operations/store-map-search':
        # Up to 100 projected map results, each including a name, address and category.
        max_bytes=1024*1024
    elif path.partition('?')[0]=='/operations/image-analysis':
        # The site accepts up to 128 KiB of WeChat JSON before projecting the OCR reply.
        max_bytes=256*1024
    elif method=='POST' and path=='/operations/marketing-code-package':
        # A single encrypted range can carry 8 MiB of base64 inside the JSON response.
        max_bytes=9*1024*1024
    elif method=='GET' and path.partition('?')[0]=='/operations/temporary-media-detail':
        # Up to 700 KiB of independently retrieved media is returned as base64.
        max_bytes=1024*1024
    # The overview performs four bounded pairs of single-day reads. Leave time
    # for the website to report partial results before the host's 35s limit.
    timeout=25 if overview or path=='/capabilities' else 30 if method!='GET' else 10
    try:
        with network(request,timeout=timeout) as reply:
            status=reply.status
            if reply.geturl()!=url:
                return 0,{}
            raw=reply.read(max_bytes+1)
    except HTTPError as error:
        with error:
            status=error.code
            if error.geturl()!=url:
                return 0,{}
            raw=error.read(max_bytes+1)
    except (OSError,ValueError):
        return 0,{}
    if bearer.encode() in raw:
        return 0,{}
    try:
        value=strict_json(raw,max_bytes)
    except WCEError:
        return status,{}
    return status,value if type(value) is dict else {}


def _capability_view(binding, linked, opener):
    status,value=_request(binding,linked,'/capabilities',opener=opener)
    unavailable = {'state': 'WECHAT_READ_UNAVAILABLE'}
    if status != 200:
        return {'state': HTTP_FAILURES.get(status, 'WECHAT_READ_UNAVAILABLE')}
    if value.get('state') != 'OBSERVED' or type(value.get('generation')) is not int:
        return unavailable
    if value['generation'] != linked['generation']:
        return {'state': 'GRANT_CHANGED'}
    actions=value.get('actions')
    media=value.get('media_limits_bytes')
    if type(actions) is not dict or type(media) is not dict:
        return unavailable
    limits={kind:media[kind] for kind in LIMITS if type(media.get(kind)) is int and 0<media[kind]<=LIMITS[kind]}
    allowed={kind for kind,field in AVAILABLE.items()
             if type(actions.get(field)) is dict and actions[field].get('enabled') is True
             and (kind not in LIMITS or kind in limits)}
    result = {'state': 'OBSERVED', 'actions': sorted(allowed), 'media_limits_bytes': limits,
              'broadcast_modes': saved_audience.eligible_modes(linked, value)}
    audience_info=value.get('broadcast_saved_audiences') or {}
    if isinstance(audience_info,dict):
        qualifier=audience_info.get('qualification') or {}
        broadcast=actions.get('broadcast') or {}
        if (isinstance(qualifier,dict) and qualifier.get('state')=='ELIGIBLE'
                and qualifier.get('wechat_certified') is True and isinstance(broadcast,dict)
                and broadcast.get('permission') is True and broadcast.get('enabled') is False):
            result['broadcast_submit_disabled']=True
    permissions = {}
    unavailable_actions = []
    for field in ('draft_read', 'cover_upload', 'inline_upload', 'video_upload', 'draft_create', 'draft_save',
                  'ordinary_publish', 'broadcast', 'published_read'):
        item = actions.get(field)
        if isinstance(item, dict) and all(type(item.get(k)) is bool for k in ('enabled', 'permission')):
            permissions[field] = {'enabled': item['enabled'], 'permission': item['permission']}
        else:
            unavailable_actions.append(field)
    result['action_permissions'] = permissions
    result['action_permissions_unavailable'] = unavailable_actions
    if 'operations' in value:
        source = value['operations']
        if type(source) is not dict:
            return unavailable
        names = operator.store.ROUTES | operator.admin.ROUTES | OPERATIONS | _INVENTORY_PATHS | statistics.ROUTES | service_reads.ROUTES | readers.ROUTES | {
            'readers_total': 'reader-total', 'reader_summary': 'reader-summary',
            'reader_cumulative': 'reader-cumulative', 'article_summary': 'article-summary'}
        operations = {}
        for action, route in names.items():
            if route in source:
                item = source[route]
                if type(item) is not dict or any(type(item.get(key)) is not bool for key in ('enabled','permission')):
                    return unavailable
                operations[action] = {'enabled': item['enabled'], 'permission': item['permission']}
        result['operations'] = operations
    operator_flags = value.get('operator_actions')
    if isinstance(operator_flags, dict):
        known=set(operator.CAPABILITIES.values()) | {route[2] for route in operator.ROUTES.values()}
        known |= {'daily_manual_broadcast','daily_targeted_preview','daily_broadcast_policy','daily_group_retraction',
                  'broadcast_audience_settings','broadcast_preview','broadcast_compose'}
        result['operator_actions']={k:{field:v[field] for field in ('enabled','permission','read','write')
                                      if type(v.get(field)) is bool}
                                    for k,v in operator_flags.items() if k in known and isinstance(v,dict)}
        for tagged, field in (operator.store.CAPABILITIES | operator.admin.CAPABILITIES | tags.WRITE_CAPABILITIES | operator.SESSION_CAPABILITIES | operator.RULE_CAPABILITIES |
                operator.COMMENT_CAPABILITIES | operator.MENU_CAPABILITIES | operator.templates.CAPABILITIES |
                operator.temporary.CAPABILITIES | operator.REMOVAL_CAPABILITIES | operator.agents.CAPABILITIES | operator.news.CAPABILITIES | operator.campaign.CAPABILITIES | operator.invoice_settings.CAPABILITIES | operator.account_quota.CAPABILITIES | operator.invoice.CAPABILITIES | operator.marketing.CAPABILITIES | operator.vision.CAPABILITIES | {
                'set_broadcast_speed': 'broadcast_speed_change', 'create_short_information': 'short_information',
                'create_channel_qr': 'channel_qr', 'delete_draft': 'draft_delete'
        }).items():
            if field not in operator_flags:
                continue
            flags = operator_flags[field]
            if not isinstance(flags, dict) or any(type(flags.get(k)) is not bool for k in ('enabled', 'permission')):
                return unavailable
            result.setdefault('operations', {})[tagged] = {k: flags[k] for k in ('enabled', 'permission')}
            if tagged in operator.SESSION_CAPABILITIES and not set(operator.PERMISSIONS[tagged]).intersection(linked['funcInfo']):
                result['operations'][tagged] = {'enabled':False,'permission':False}
    return result


def _capabilities(binding, linked, opener):
    # The dedicated content host consumes this private two-value contract.
    view = _capability_view(binding, linked, opener)
    return set(view.get('actions', ())), view.get('media_limits_bytes', {})


def _media(args,limit):
    source=args['source'];kind=args['kind'];mime=source['mime_type']
    if (kind=='video')!=(mime=='video/mp4') or ('video_description' in args)!=(kind=='video'):
        raise WCEError('WECHAT_MEDIA_TYPE_UNVERIFIED')
    try:
        if 'absolute_path' in source:
            path=Path(source['absolute_path'])
            local=FileSource(path.parent)
            raw=local.read(path.name) if kind=='inline' else local.read_wechat_video(path.name)
        else:
            raw=base64.b64decode(source['base64'],validate=True)
    except (ValueError,binascii.Error):
        raise WCEError('WECHAT_MEDIA_INVALID') from None
    if not 0<len(raw)<=limit:
        raise WCEError('WECHAT_MEDIA_INVALID')
    if kind=='video':
        if len(raw)<12 or raw[4:8]!=b'ftyp':
            raise WCEError('WECHAT_MEDIA_INVALID')
    else:
        from .local_preparation import image_check
        image_check(raw,mime)
    headers={'Content-Type':mime,'Idempotency-Key':args['request_key']}
    if kind=='video':
        description=args['video_description']
        headers.update({'X-Jiusera-Video-Title':quote(description['title'],safe=''),
                        'X-Jiusera-Video-Introduction':quote(description['introduction'],safe='')})
    return raw,headers


def execute(binding,linked,args,opener=None):
    from .wechat_document_origin import managed
    return managed(binding,linked,args,opener,_execute)


def _execute(binding,linked,args,opener=None):
    action=args['action'];cid=args['connection_id']
    base={'connection_id':cid,'grant_generation':linked['generation']}
    if action in (saved_audience.STATUS, saved_audience.SET):
        return base | saved_audience.settings(binding, linked, args, _request, opener)
    if action in (default_push.STATUS,default_push.SET):
        return base|default_push.settings(binding,linked,args,opener)
    if action=='create' and 'production_batch' in args:
        return base|default_push.create(binding,linked,args,opener)
    if action in tags.ROUTES:
        return base|tags.execute(binding,linked,args,_request,opener)
    if action in statistics.ROUTES:
        return base|statistics.execute(binding,linked,args,opener)
    if action in INVENTORY_PERMISSIONS or action in service_reads.ROUTES or action in readers.ROUTES:
        return base|_inventory_read(binding,linked,args,opener)
    if action in operator.PERMISSIONS:
        return base|operator.execute(binding,linked,args,_request,opener)
    if action in OPERATIONS:
        status,value=_request(binding,linked,'/operations/'+OPERATIONS[action],opener=opener)
        if status==200 and value.get('state')=='OBSERVED':
            return base|{'state':'OBSERVED',**{field:value[field] for field in OPERATING_FIELDS[action] if field in value}}
        code=value.get('errcode')
        if value.get('state')=='WECHAT_REJECTED' and type(code) is int and 0<code<1000000:
            return base|{'state':'WECHAT_REJECTED','error_code':code}
        return base|{'state':HTTP_FAILURES.get(status,'WECHAT_READ_UNAVAILABLE'),
                     **({'error_code':code} if type(code) is int and 0<=code<1000000 else {})}
    if action=='overview':
        path='/operations/overview'
        if 'begin_date' in args:
            try:
                begin,end=(date.fromisoformat(args[key]) for key in ('begin_date','end_date'))
            except ValueError:
                return base|{'state':'INVALID_DATE_RANGE'}
            if not 1<=(end-begin).days+1<=7 or end>=datetime.now(statistics.CST).date():
                return base|{'state':'INVALID_DATE_RANGE'}
            path+='?'+urlencode({'begin_date':begin.isoformat(),'end_date':end.isoformat()})
        status,value=_request(binding,linked,path,opener=opener)
        if status==400 and 'begin_date' in args:
            return base|{'state':'INVALID_DATE_RANGE'}
        if status!=200 or value.get('state')!='OBSERVED' or value.get('generation')!=linked['generation']:
            return base|_statistics_read_failure(status,value)
        return base|_overview(value)
    if action=='reader_cumulative':
        return base | _cumulative(binding, linked, args, opener)
    if action in ('reader_summary','article_summary'):
        suffix={'reader_summary':'reader-summary','article_summary':'article-summary'}[action]
        query=urlencode({field:args[field] for field in ('begin_date','end_date')})
        status,value=_request(binding,linked,'/operations/'+suffix+'?'+query,opener=opener)
        code=value.get('errcode')
        if value.get('state')=='WECHAT_REJECTED' and type(code) is int and 0<code<1000000:
            return base|{'state':'WECHAT_REJECTED','error_code':code}
        if value.get('state')=='DATE_UNAVAILABLE':
            return base|{'state':'DATE_UNAVAILABLE'}
        items=value.get('items')
        if status==200 and value.get('state')=='OBSERVED' and type(items) is list and len(items)<=512:
            count_fields=('source','new_users','cancelled_users') if action=='reader_summary' else ()
            rows=[]
            for row in items:
                if (type(row) is not dict or type(row.get('date')) is not str
                        or not args['begin_date']<=row['date']<=args['end_date']
                        or any(type(row.get(field)) is not int or not 0<=row[field]<2**53 for field in count_fields)):
                    return base|{'state':'WECHAT_READ_UNAVAILABLE'}
                rows.append({'date':row['date'],**{field:row[field] for field in count_fields}})
            stamp=value.get('fetched_at')
            delayed=value.get('delayed')
            if action=='article_summary':
                projected=_article_summary(items)
                if projected is None:
                    return base|{'state':'WECHAT_READ_UNAVAILABLE'}
                rows,detail_available=projected
                base=base|{'detail_available':detail_available,
                           'snapshot_semantics':'LATEST_CUMULATIVE_PER_ARTICLE'}
            return base|{'state':'OBSERVED','items':rows,
                         'fetched_at':stamp if type(stamp) is int and stamp>0 else None,
                         'delayed':delayed if type(delayed) is bool else None}
        return base|{'state':HTTP_FAILURES.get(status,'WECHAT_READ_UNAVAILABLE')}
    if action=='readers_total':
        status,value=_request(binding,linked,'/operations/reader-total',opener=opener)
        total=value.get('total')
        if status==200 and value.get('state')=='OBSERVED' and type(total) is int and 0<=total<=2**53-1:
            stamp=value.get('fetched_at')
            return base|{'state':'OBSERVED','total':total,
                         'fetched_at':stamp if type(stamp) is int and stamp>0 else None,
                         'source':'WECHAT_FOLLOWER_TOTAL'}
        return base|_statistics_read_failure(status,value)
    writes={'upload':args.get('kind'),'create':'create','update':'update',
            'publish_ordinary':'publish_ordinary','publish_broadcast':'publish_broadcast'}
    if action in writes or action == 'capabilities':
        view = _capability_view(binding, linked, opener)
        if action == 'capabilities' or view['state'] != 'OBSERVED':
            return base | view
        if writes[action] not in view['actions']:
            return base | {'state':'WECHAT_MANAGED_ACTION_UNAVAILABLE'}
        if (action == 'publish_broadcast' and args.get('audience') == 'ALL_FOLLOWERS'
                and not view['broadcast_modes']['ALL_FOLLOWERS']):
            return base | {'state':'AUDIENCE_UNAVAILABLE','detail':'请在本号配置中核对认证状态和群发授权。'}
        limits = view['media_limits_bytes']
    method='GET';data=None;headers={}
    key=args.get('request_key')
    draft=args.get('draft_ref')
    if action=='upload':
        method='POST';path='/media/'+args['kind'];data,headers=_media(args,limits[args['kind']])
    elif action=='media_read':
        path='/media/'+args['media_ref']
    elif action=='media_status':
        path='/media?'+urlencode({'request_key':key})
    elif action in {'publish_ordinary','publish_broadcast','publication_status','publication_read'}:
        if action=='publication_status':
            path='/jobs?'+urlencode({'request_key':key})
        elif action=='publication_read':
            if not task_id(args['publish_id']):
                raise WCEError('INVALID_TOOL_ARGUMENTS')
            path='/publications/'+args['publish_id']
        else:
            method='POST'
            path='/publications' if action=='publish_ordinary' else '/broadcasts'
            if 'retry_from' in args and 'fallback_from' in args:
                raise WCEError('INVALID_TOOL_ARGUMENTS')
            fields = ('request_key','draft_ref','expected_projection_sha256','article_count','audience','retry_from','fallback_from')
            if args.get('audience') == 'SAVED_AUDIENCE':
                fields += ('audience_ref','expected_version','confirm')
            data=canonical({field:args[field] for field in fields if field in args}).encode()
            headers={'Content-Type':'application/json'}
        http,value=_request(binding,linked,path,method=method,data=data,headers=headers,opener=opener)
        if (action == 'publish_broadcast' and http in (409, 503) and value.get('state') == 'AUDIENCE_UNAVAILABLE'
                and value.get('dispatch') == 'PRE_OUTBOX_REJECTED'):
            return base | {'state':'AUDIENCE_UNAVAILABLE','dispatch':'PRE_OUTBOX_REJECTED','request_key':key,
                           'detail':'本批尚未发送。请到本号配置核对授权并重新选择群发受众。'}
        if action in ('publication_status','publication_read') and http == 404:
            return base | {'state':'READ_UNAVAILABLE','reason':'REQUEST_RECORD_NOT_VISIBLE','request_key':key,'http_status':404}
        return base|_publication(linked,args,http,value)
    elif action in {'create','update'}:
        method='PATCH' if action=='update' else 'POST'
        path='/drafts/'+draft if action=='update' else '/drafts'
        fields=('request_key','expected_version','index','changes') if action=='update' else ('request_key','articles')
        if action == 'create' and 'daily_batch' in args:
            args = {**args, **args['daily_batch']}
            fields += ('production_batch','batch_index')
        data=canonical({k:args[k] for k in fields}).encode()
        headers={'Content-Type':'application/json','Idempotency-Key':key}
    else:
        path=('/drafts/'+draft if action=='update_status' else '/drafts')+'?'+urlencode({'request_key':key})
    http,value=_request(binding, linked, path,method=method,data=data,headers=headers,opener=opener)
    return base|_project(action,args,http,value)


def _publication(linked,args,http,value):
    action=args['action']
    wanted=args['request_key']
    unknown={'state':'RESULT_UNKNOWN' if action not in ('publication_status','publication_read') else HTTP_FAILURES.get(http,'WECHAT_READ_UNAVAILABLE'),
             'request_key':wanted}
    state=value.get('state')
    mode=value.get('mode')
    states={'ACCEPTED','AWAITING_ADMIN','PROCESSING','UNKNOWN','NOT_SENT','PLATFORM_REJECTED','PLATFORM_FAILED',
            'PUBLISHED','PUBLISHED_URLS_INCOMPLETE','BROADCAST_SENT','BROADCAST_FAILED','BROADCAST_PENDING','BROADCAST_DELETED',
            'SENDING','SOURCE_CHANGED'}
    if (http!=200 or value.get('appid')!=linked['appid'] or value.get('generation')!=linked['generation']
            or value.get('request_key')!=wanted or state not in states or mode not in ('publish','notify')
            or action in ('publish_ordinary','publication_read') and mode!='publish' or action=='publish_broadcast' and mode!='notify'
            or action=='publication_read' and value.get('publish_id')!=args['publish_id']):
        return unknown
    ref=value.get('attempt_id')
    if type(ref) is not str or not REF.fullmatch(ref):
        return unknown
    from .publication_wire import article_url_supported
    result={'state':state,'mode':mode,'request_key':wanted,'attempt_id':ref}
    num=value.get('errcode')
    if type(num) is int and 0<=num<1000000:
        result['error_code']=num
    if mode=='publish':
        if task_id(value.get('publish_id')):
            result['publish_id']=value['publish_id']
        article=value.get('article_id')
        if state in ('PUBLISHED','PUBLISHED_URLS_INCOMPLETE') and isinstance(article,str) and PUBLISHED_ID.fullmatch(article):
            result['article_id']=article
    if mode=='notify':
        for key in ('msg_id','msg_data_id'):
            if task_id(value.get(key)):
                result[key]=value[key]
        poll=value.get('poll')
        poll_states={'OBSERVED','WECHAT_REJECTED','RATE_LIMITED','TASK_MISMATCH','RESPONSE_UNVERIFIED','UNAVAILABLE'}
        if isinstance(poll,dict) and poll.get('state') in poll_states:
            result['poll']={'state':poll['state']}
            if type(poll.get('errcode')) is int:
                result['poll']['errcode']=poll['errcode']
    completion=value.get('completion')
    if type(completion) is dict and completion.get('conflict') is True:
        result['completion']={'source':'SIGNED_WECHAT_CALLBACK','conflict':True} if completion.get('source')=='SIGNED_WECHAT_CALLBACK' else {'conflict':True}
        result['state']='RESULT_UNKNOWN'
        return result
    if (mode=='notify' and 'msg_id' in result and isinstance(completion,dict)
            and completion.get('source')=='SIGNED_WECHAT_CALLBACK' and completion.get('conflict') is False):
        result['completion']={'source':'SIGNED_WECHAT_CALLBACK','conflict':False}
        observed=result['completion']
        status=completion.get('status')
        if isinstance(status,str) and re.fullmatch(r'send (?:success|fail)|err\(\d{1,8}\)',status):
            observed['status']=status
        if type(completion.get('event_time')) is int:
            observed['event_time']=completion['event_time']
        counts=completion.get('counts')
        if isinstance(counts,list) and len(counts)==4 and all(
                n is None or type(n) is int and 0<=n<10**12 for n in counts):
            observed['counts']={name:n for name,n in zip(('TotalCount','FilterCount','SentCount','ErrorCount'),counts) if n is not None}
    if state=='PUBLISHED':
        links=value.get('article_urls')
        urls=[]
        if type(links) is list and 1<=len(links)<=8:
            for index,item in enumerate(links,1):
                if type(item) is not dict or type(item.get('idx')) is not int or item['idx']!=index or not article_url_supported(item.get('article_url')):
                    break
                urls.append(item['article_url'])
        if (not urls or len(urls)!=len(links)
                or 'article_count' in args and len(urls)!=args['article_count']):
            result['state']='PUBLISHED_URLS_INCOMPLETE'
        else:
            result['article_urls']=urls
    return result


def _article_summary(items):
    from datetime import date, timedelta
    from .publication_wire import article_url_supported
    from .wechat_engagement import STATS_METRICS

    if items and all('article_stat_ref' not in item for item in items):
        # The older broker only returned dates through this tool.
        return [{'date':item['date']} for item in items],False
    rows={}
    for item in items:
        ref,index,title=item.get('article_stat_ref'),item.get('index'),item.get('title')
        if (type(ref) is not str or not SHA.fullmatch(ref) or type(index) is not int or not 0<=index<8
                or type(title) is not str or len(title)>512 or 'latest' not in item):
            return None
        pub_day=item['date']
        latest=item['latest']
        if latest is not None:
            if type(latest) is not dict:
                return None
            stamp=latest.get('stat_date')
            try:
                published,observed=date.fromisoformat(pub_day),date.fromisoformat(stamp)
            except (ValueError,TypeError):
                return None
            if (published.isoformat()!=pub_day or observed.isoformat()!=stamp
                    or not published<=observed<published+timedelta(days=30)):
                return None
            metrics={}
            for name in STATS_METRICS:
                if name not in latest:
                    continue
                point=latest[name]
                if type(point) is not int or not 0<=point<2**53:
                    return None
                metrics[name]=point
            latest={'stat_date':stamp,'metrics':metrics}
        row={'date':pub_day,'article_stat_ref':ref,'index':index,'title':title,'latest':latest}
        url=item.get('content_url')
        if article_url_supported(url):
            row['content_url']=url
        if rows.setdefault(ref,row)!=row:
            return None
    return list(rows.values()),True


def _statistics_read_failure(status, value):
    code = value.get('errcode')
    if status == 200 and value.get('state') == 'WECHAT_REJECTED' and type(code) is int and code != 0:
        return {'state':'WECHAT_REJECTED','error_code':code,'http_status':status}
    return {'state':HTTP_FAILURES.get(status,'WECHAT_READ_UNAVAILABLE'),
            **({'http_status':status} if status else {})}


def _overview(value):
    """Project the fixed, vetted broker report. Browser actions never use supplied paths."""
    allowed_states={'OBSERVED','EMPTY','UNAUTHORIZED','UPSTREAM_FAILED','DELAYED','NOT_COVERED','PARTIAL'}
    def section(raw):
        if type(raw) is not dict:
            return {'state':'UPSTREAM_FAILED'}
        fields=('date','total','count','fetched_at','latest_observed_date','pending','links_pending','errcode',
                'result_unknown','acknowledged','received','matched')
        result={'state':raw.get('state') if raw.get('state') in allowed_states else 'UPSTREAM_FAILED'}
        for field in fields:
            item=raw.get(field)
            if type(item) is int and 0<=item<2**53 or (type(item) is str and len(item)==10
                    and field in ('date','latest_observed_date')):
                result[field]=item
        days=raw.get('days')
        if type(days) is list:
            result['days']=[]
            for day in days[:7]:
                if type(day) is not dict or day.get('state') not in allowed_states:
                    continue
                stamp=day.get('requested_date')
                if type(stamp) is str and len(stamp)==10:
                    result['days'].append({'requested_date':stamp,'state':day['state']})
        rows=raw.get('items')
        if type(rows) is list:
            result['items']=[]
            for item in rows[:512]:
                if type(item) is not dict:
                    continue
                d={k:item[k] for k in ('date','article_id','title') if type(item.get(k)) is str and len(item[k])<=512}
                if 'update_time' in item and type(item['update_time']) is int:
                    d['update_time']=item['update_time']
                for k in ('new_users','cancelled_users','source','cumulative_users'):
                    if type(item.get(k)) is int and 0<=item[k]<2**53:
                        d[k]=item[k]
                latest=item.get('latest')
                if type(latest) is dict:
                    d['latest']={k:latest[k] for k in ('read_user','share_user')
                                 if type(latest.get(k)) is int and 0<=latest[k]<2**53}
                    stamp=latest.get('stat_date')
                    if type(stamp) is str and len(stamp)==10:
                        d['latest']['stat_date']=stamp
                if type(item.get('articles')) is list:
                    d['articles']=[{k:a[k] for k in ('title','index')
                                   if type(a.get(k)) in (str,int)} for a in item['articles'][:8] if type(a) is dict]
                result['items'].append(d)
        return result
    comparison=value.get('comparison')
    windows={}
    if type(comparison) is dict:
        for name in ('current','previous'):
            source=comparison.get(name)
            if type(source) is not dict:
                continue
            requested=source.get('requested')
            windows[name]={key:section(source.get(key)) for key in ('articles','readers','cumulative_followers')}
            windows[name]['requested']={key:requested[key] for key in ('begin_date','end_date')
                if type(requested) is dict and type(requested.get(key)) is str and len(requested[key])==10}
    todo=value.get('todo')
    return {'state':'OBSERVED','comparison':windows,'followers_total':section(value.get('followers_total')),
        'recent_published':section(value.get('recent_published')),
        'todo':{key:section(todo.get(key)) for key in ('ordinary','broadcast','media','draft_create','draft_update')}
        if type(todo) is dict else {}}


def _project(action,args,http,value):
    write=action in {'upload','create','update'}
    fallback='RESULT_UNKNOWN' if write else HTTP_FAILURES.get(http,'WECHAT_READ_UNAVAILABLE')
    state=value.get('state')
    media=action in ('upload','media_read','media_status')
    wanted=args.get('request_key')
    # The managed endpoint uses REJECTED for multiple scope and reference checks.
    # Neither a rejected POST nor an invisible key settles a prior attempt.
    if state=='REJECTED' and 'request_key' not in value and (action,http) in {
            ('create',409),('update',409),('update_status',404),('create_status',404),('media_status',404),('media_read',404)}:
        result={'http_status':http}
        if wanted is not None:
            result['request_key']=wanted
        if action=='create':
            return result|{'state':'CREATE_REQUEST_REJECTED',
                'detail':'本次建稿请求被拒绝。请按原建稿键查状态，并核对本号原封面和正文图的验证状态。'}
        if action=='update':
            return result|{'state':'SAVE_REQUEST_REJECTED',
                'detail':'本次改存请求被拒绝。请按原保存键查结果，并重开同一篇草稿核对版本和两张图的引用。'}
        if action=='media_read':
            return result|{'state':'READ_UNAVAILABLE','reason':'MEDIA_REFERENCE_NOT_VISIBLE',
                'detail':'当前账号和授权代际查不到此素材引用。'}
        return result|{'state':'READ_UNAVAILABLE' if action=='media_status' else 'REQUEST_RECORD_NOT_VISIBLE',
            'reason':'REQUEST_RECORD_NOT_VISIBLE',
            'detail':'当前账号和授权代际下，服务未返回原键记录。请保留原键对账。'}
    known=({'VERIFIED','ACCEPTED_UNVERIFIED','PROCESSING'} if media else
           {'CREATED','SAVED','UNCHANGED','ACCEPTED_UNVERIFIED','DRAFT_READBACK_DIFFERENT',
            'PREVIOUS_SAVE_UNKNOWN','DRAFT_VERSION_CONFLICT','DRAFT_FIELDS_UNSAFE_TO_REWRITE'})
    known|={'NOT_SENT','UNKNOWN','OPERATION_DISABLED','DRAFT_EDIT_DISABLED'}
    if state not in known:
        output={'state':fallback,'http_status':http}
        if wanted is not None:
            output['request_key']=wanted
        return output
    synchronous=(action=='update' and 200<=http<300 and state in
                 {'UNCHANGED','PREVIOUS_SAVE_UNKNOWN','DRAFT_VERSION_CONFLICT','DRAFT_FIELDS_UNSAFE_TO_REWRITE'}
                 and 'request_key' not in value)
    if wanted is not None and value.get('request_key')!=wanted and not synchronous:
        return {'state':fallback,'http_status':http}
    output={'state':state,'http_status':http}
    if wanted is not None:
        output['request_key']=wanted
    for field,pattern in (('media_ref',REF),('draft_ref',REF),('document_version',SHA)):
        raw=value.get(field)
        if raw is not None:
            if type(raw) is not str or not pattern.fullmatch(raw) or field in args and raw!=args[field]:
                return {'state':fallback,'http_status':http}
            output[field]=raw
    if action in ('update','update_status') and state in {'SAVED','UNCHANGED'}:
        output['draft_ref']=args['draft_ref']
    if state=='UNCHANGED' and action=='update' and output.get('document_version')!=args['expected_version']:
        return {'state':fallback,'http_status':http}
    complete=state in {'VERIFIED','CREATED','SAVED','UNCHANGED'}
    if ((complete and not 200<=http<300)
            or state in {'VERIFIED','PROCESSING','ACCEPTED_UNVERIFIED'} and media and 'media_ref' not in output
            or state in {'CREATED','SAVED'} and not {'draft_ref','document_version'}<=output.keys()):
        return {'state':fallback,'http_status':http}
    from .wechat_article_safety import image_url
    supplied=value.get('url')
    normalized='https:'+supplied[5:] if isinstance(supplied,str) and supplied.startswith('http:') else supplied
    url=image_url(normalized)
    if url and media:
        # The draft endpoint matches the exact URL in its stored media receipt.
        output['url']=supplied
    observed=value.get('readback')
    if media and type(observed) is dict:
        if type(observed.get('downloadAvailable')) is bool:
            output['download_available']=observed['downloadAvailable']
        method=observed.get('method')
        if state=='VERIFIED' and method in ('GET_MATERIAL','OFFICIAL_CDN'):
            output['readback_method']=method
            observed_sha=observed.get('sha256')
            if isinstance(observed_sha,str) and SHA.fullmatch(observed_sha):
                output['readback_bytes_sha256']=observed_sha
    if media and state=='ACCEPTED_UNVERIFIED':
        output['detail']='微信已返回素材引用，独立查回尚未验证。请用原素材键或原引用查回。'
    number=value.get('provider_errcode',value.get('provider_code',value.get('error_code')))
    if type(number) is int and 0<=number<=999999:
        output['error_code']=number
    return output
