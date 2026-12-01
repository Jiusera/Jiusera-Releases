"""An opt-in editorial plan built from this account's exact saved drafts."""
from json import loads
from pathlib import Path

from . import current_draft_inventory as inventory
from .contracts import WCEError
from .own_connection_policy import registry_path, resolve
from .own_production_rules import RulesStore
from .ordinary_publication import saved_projection, guard_advanced_dispatch, _guard_advanced_attempt
from .prepared_contracts import ID, strict_validate
from .publication_contract import stable_account
from .service import digest
from .tools import schema

TOOL = 'own.production.groups.plan'
PREFIX = 'full-eight-'
SEND_PREFIX = 'full-eight-send-'
ATTEMPT = {'type':'string','pattern':'^own-step-[0-9a-f]{32}$'}
SPEC = schema({'connection_id':ID,
               'inventory_handle':{'type':'string','pattern':'^inventory-[a-f0-9]{48}$'},
               'attempt_ids':{'type':'array','minItems':1,'maxItems':80,'uniqueItems':True,'items':ATTEMPT}})


def descriptor():
    from .wechat_managed_campaign import sources
    from .wechat_managed_write import KEY
    from .wechat_authorized_drafts import CONNECTION
    managed = schema({'connection_id':CONNECTION,'sources':sources(KEY)})
    return {'name':TOOL,'title':'规划本号满八篇群推组稿','inputSchema':{'oneOf':[SPEC,managed]},
            'description':'Read-only plan for the account’s opt-in full_eight policy. Use explicit plugin save '
            'attempt IDs with independent matched reads and the account’s complete draft inventory. '
            'For scanned accounts supply ordered sources from managed draft creation and independent reads. '
            'Use returned exact selections and keys. Does not merge, publish or send.',
            'annotations':{'readOnlyHint':True,'openWorldHint':True,'idempotentHint':True},
            '_meta':{'ui':{'visibility':['model','app']}}}


def enabled(registry, cid):
    store=RulesStore(registry)
    field=store.summary(cid,'account',effective=True)['fields']['broadcast_grouping']
    return field['chunks']==1 and store.read_chunk(cid,'account',field['version_id'],
                                                  'broadcast_grouping',0)['text']=='full_eight'


def group_key(policy, attempts):
    return PREFIX+digest([stable_account(policy.data), sorted(attempts)])[:40]


def account_registry(policy):
    return Path(policy.value.get('registry_path') or registry_path())


def qualifying_source(policy, attempt):
    return saved_projection(policy,attempt,require_readback=True)


def match_articles(originals, rows):
    if any(row.get('article_type','news')!='news' for row in rows):
        raise WCEError('WX_GROUP_NEWS_ONLY')
    if len(rows)!=len(originals) or any(
            not {'title','content'}<=set(original) or any(
                current.get(key,'news' if key=='article_type' else None)!=value
                for key,value in original.items())
            for original,current in zip(originals,rows)):
        raise WCEError('WX_GROUP_SOURCE_CHANGED')


def check_source(policy, registry, reference, articles, target):
    match_articles(articles,target['projection']['response']['news_item'])
    guard_advanced_dispatch(policy,registry,reference)
    _guard_advanced_attempt(policy,reference,target['projection_sha256'])


def partitions(items):
    completed, pending, count=[],[],0
    for index,item in enumerate(items):
        if item['article_count']+count>8:
            # Whole source groups are preserved. A combined existing container
            # cannot be split or reordered as a side effect of this policy.
            remaining=pending+items[index:]
            return completed,remaining,sum(row['article_count'] for row in remaining),'SOURCE_GROUP_SPLIT_REQUIRED'
        pending.append(item)
        count+=item['article_count']
        if count==8:
            completed.append(pending)
            pending,count=[],0
    return completed,pending,count,None


def plan(args, registry):
    strict_validate(args,SPEC)
    cid=args['connection_id']
    if len(set(args['attempt_ids']))!=len(args['attempt_ids']):
        raise WCEError('WX_GROUP_DUPLICATE_SOURCE')
    if not enabled(registry,cid):
        return {'state':'POLICY_DISABLED','connection_id':cid,'groups':[]}
    if cid.startswith('wechat-authorized-'):
        raise WCEError('WX_GROUP_MANAGED_WRITE_UNAVAILABLE')
    policy=resolve(cid,registry,active=False,readonly=True)
    def guard():
        policy.check(readonly=True)
        if 'draft_read' not in policy.value['capabilities']:
            raise WCEError('OWN_ACCESS_DENIED')

    guard()
    by_ref={}
    for attempt in args['attempt_ids']:
        ref,articles=qualifying_source(policy,attempt)
        if ref in by_ref:
            raise WCEError('WX_GROUP_DUPLICATE_SOURCE')
        by_ref[ref]=(attempt,articles)
    handle=args['inventory_handle']
    checkpoint=inventory.load_complete(policy,handle,guard)
    observed={}
    for page,index,_,target in inventory.frozen_targets(policy,checkpoint,guard):
        ref=target['reference']
        if ref not in by_ref:
            continue
        attempt,articles=by_ref[ref]
        check_source(policy,registry,ref,articles,target)
        observed[attempt]={'attempt_id':attempt,'article_count':len(articles),
                           'selection':{'inventory_handle':handle,'index':page['page']*20+index,
                                        'article_count':len(articles),'expected_projection_sha256':target['projection_sha256']}}
    if len(observed)!=len(by_ref):
        raise WCEError('WX_GROUP_SOURCE_NOT_IN_CURRENT_INVENTORY')
    completed, pending, count, blocker=partitions([observed[attempt] for attempt in args['attempt_ids']])
    groups=[]
    for batch in completed:
        ids=[item['attempt_id'] for item in batch]
        selections=sorted([item['selection'] for item in batch],key=lambda selection:selection['index'])
        key=group_key(policy,ids)
        send_key=SEND_PREFIX+key.removeprefix(PREFIX)
        groups.append({'article_count':8,'request_key':key,'send_request_key':send_key,'campaign':send_key,'attempt_ids':ids,
                       'selections':selections,
                       'next_action':'MERGE_ORIGINALS' if len(selections)>1 else 'USE_EXISTING_GROUP'})
    guard()
    return {'state':'GROUP_READY' if groups else 'WAITING_FOR_EIGHT','connection_id':cid,
            'groups':groups,'remaining_articles':count,
            'remaining_attempt_ids':[item['attempt_id'] for item in pending],'blocker':blocker,
            'requires_current_send_authorization':True}


def verify_merge(policy, args, targets):
    attempts=args.get('full_eight_attempts')
    if not attempts or len(set(attempts))!=len(attempts):
        raise WCEError('WX_GROUP_DUPLICATE_SOURCE')
    registry=account_registry(policy)
    if not enabled(registry,args['connection_id']) or args['request_key']!=group_key(policy,attempts):
        raise WCEError('WX_GROUP_POLICY_CHANGED')
    saved={}
    for attempt in attempts:
        ref,articles=qualifying_source(policy,attempt)
        saved[ref]=articles
    if len(saved)!=len(attempts) or set(saved)!={target['reference'] for target in targets}:
        raise WCEError('WX_GROUP_SOURCE_CHANGED')
    if sum(len(articles) for articles in saved.values())!=8:
        raise WCEError('WX_GROUP_REQUIRES_EIGHT')
    for target in targets:
        ref=target['reference']
        check_source(policy,registry,ref,saved[ref],target)


def verify_send(db, policy, args, target):
    """Pin the campaign to the proved exact group and its original attempt."""
    key=args['campaign']
    attempts=args.get('full_eight_attempts',[])
    grouped=key.startswith(PREFIX) or bool(attempts)
    if target is None:
        if grouped:
            raise WCEError('WX_GROUP_NEWS_ONLY')
        return
    prior=db.execute("""
        SELECT k.key FROM operations o JOIN request_keys k ON o.handle=k.handle
        WHERE json_extract(o.row_json,'$.kind')='merge'
          AND json_extract(o.row_json,'$.new_reference')=? AND k.key LIKE 'full-eight-%'
        LIMIT 1
        """,(target['reference'],)).fetchone()
    if prior is not None:
        grouped=True
    if not grouped:
        return
    merge_key=group_key(policy,attempts)
    if (not attempts or len(set(attempts))!=len(attempts) or key!=SEND_PREFIX+merge_key.removeprefix(PREFIX)
            or args['request_key']!=key):
        raise WCEError('WX_GROUP_SOURCE_CHANGED')
    rows=target['projection']['response']['news_item']
    if len(rows)!=8 or any(row.get('article_type','news')!='news' for row in rows):
        raise WCEError('WX_GROUP_REQUIRES_EIGHT')
    if prior is not None:
        operation=db.execute("""
            SELECT o.row_json FROM operations o JOIN request_keys k ON o.handle=k.handle
            WHERE k.key=? AND json_extract(o.row_json,'$.kind')='merge'
              AND json_extract(o.row_json,'$.new_reference')=?
            """,(merge_key,target['reference'])).fetchone()
        if operation is None:
            raise WCEError('WX_GROUP_SOURCE_CHANGED')
        from .current_draft_management import _check, preservation
        merged=_check(policy,loads(operation[0]))
        if merged['state']!='COMPLETED':
            raise WCEError('WX_GROUP_MERGE_NOT_COMPLETE')
        originals=[row for source in merged['targets'] for row in source['projection']['response']['news_item']]
        if preservation(originals,rows)['state'] not in {'PRESERVED','PLATFORM_REPRESENTATION_MATCHED'}:
            raise WCEError('WX_GROUP_SOURCE_CHANGED')
    else:
        if len(attempts)!=1:
            raise WCEError('WX_GROUP_MERGE_NOT_COMPLETE')
        ref,articles=qualifying_source(policy,attempts[0])
        if ref!=target['reference']:
            raise WCEError('WX_GROUP_SOURCE_CHANGED')
        match_articles(articles,rows)
    existing=db.execute("""
        SELECT json_extract(o.row_json,'$.intent.campaign') FROM operations o
        WHERE json_extract(o.row_json,'$.kind')='send_broadcast'
          AND json_extract(o.row_json,'$.draft_reference_sha256')=?
          AND json_extract(o.row_json,'$.request_count')>0
        """,(digest(target['reference']),)).fetchall()
    if any(old[0]!=key for old in existing):
        raise WCEError('WECHAT_BROADCAST_ORIGINAL_REQUEST_REQUIRED')
    if not existing and not enabled(account_registry(policy),args['connection_id']):
        raise WCEError('WX_GROUP_POLICY_CHANGED')
