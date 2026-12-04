"""Local provenance for WeChat drafts. Keys are hashed. Group relationships use account-scoped draft references; content is never stored."""
from contextvars import ContextVar
from pathlib import Path
from urllib.parse import urlsplit
import re

from . import wechat_production_target as targets

_batch_save = ContextVar("wechat_batch_save", default=None)

from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, path_check, read_optional, registry_path
from .service import digest
from .wechat_codex_scope import authorized_write, verify_source


class Origins:
    def __init__(self, registry, cid):
        self.registry = Path(registry or registry_path()).absolute()
        self.cid = cid
        self.root = self.registry.parent / ('wechat-document-origins-' + digest(str(self.registry))[:24])

    def path(self, kind, value):
        return self.root / (digest([self.cid,kind,value])+'.json')

    def get(self, kind, value):
        return read_optional(self.path(kind,value))

    def put(self, kind, value, source):
        self.root.mkdir(mode=0o700,exist_ok=True)
        path_check(self.root,True)
        path = self.path(kind,value)
        # At most one initiating source per immutable handle. Readers never reattribute it.
        with locked(self.root/'origins.lock'):
            previous = read_optional(path)
            if previous is None:
                atomic_write(path,source)
        return previous or source

    def check(self, kind, value, input_sources=None):
        source = self.get(kind,value)
        if not source:
            raise WCEError('WECHAT_DRAFT_CODEX_SOURCE_UNVERIFIED')
        parents = self.get(kind+'_sources',value) or []
        for original in [source,*parents]:
            verify_source(self.registry,self.cid,original)
            if input_sources is not None and original not in input_sources:
                input_sources.append(original)
        return source

    def pin_target(self, source, kind, value):
        # The same chat cannot move a queued batch or creation request to its other configured account.
        self.root.mkdir(mode=0o700,exist_ok=True)
        path_check(self.root,True)
        path = self.root/(digest(['target',source['workspace'],source['host'],source.get('project_id') or source['thread_id'],kind,value])+'.json')
        with locked(self.root/'origins.lock'):
            original = read_optional(path)
            if original and original.get('connection_id') != self.cid:
                raise WCEError('WECHAT_DRAFT_TARGET_CHANGED')
            if original is None:
                atomic_write(path,{'connection_id':self.cid})


MANAGED_WRITES = {'upload','create','update','publish_ordinary','publish_broadcast','compose_broadcast_draft',
                  'prepare_broadcast_news','prepare_broadcast_campaign','preview_broadcast','send_broadcast_campaign',
                  'upload_temporary_media','delete_draft'}
DIRECT_WRITES = {'own.assets.import','own.assets.receive','own.documents.prepare','own.articles.prepare',
                 'own.uploads.execute','own.drafts.save','own.publications.current.dispatch'}
CONTENT_WRITES = {'upload_image','upload_media','upload_media_file','create_news','create_picture','update_news',
                  'update_picture','prepare_broadcast_news','preview_message','send_broadcast'}


def _media_inputs(args):
    for article in [*args.get('articles',[]),args.get('changes',{})]:
        if article.get('cover_ref'):
            yield article['cover_ref']
        yield from article.get('inline_refs',())


def _check_managed_draft(origins, generation, ref):
    source = origins.check('draft', [generation, ref])
    for parent in origins.get('group_sources', [generation, ref]) or []:
        origins.check('draft', [generation, parent])
    return source


def _created(origins, generation, key, value, source):
    if source and value.get('state') == 'CREATED' and value.get('draft_ref'):
        ref = [generation, value['draft_ref']]
        parents = origins.get('group_inputs', [generation, key])
        if parents:
            origins.put('group_sources', ref, parents)
        origins.put('draft', ref, source)


def _stable_articles(articles):
    """Local comparison of ordered user-visible content. The original scoped key binds the object."""
    from .own_platform_representation import _HTML
    values = []
    try:
        for article in articles:
            body = _HTML(article['content'])
            text = ''.join(body.visible)
            if not text.strip():
                return None
            images = []
            for _, attrs in body.images:
                sources = [v for k,v in attrs if k in ('src','data-src') and v]
                paths = set()
                for url in sources:
                    parsed = urlsplit(url)
                    if parsed.scheme not in ('http','https') or parsed.netloc not in ('mmbiz.qpic.cn','mmbiz.qlogo.cn'):
                        return None
                    path = re.sub(r'/(?:0|640)$','',parsed.path)
                    if not path.strip('/'):
                        return None
                    paths.add((parsed.netloc,path))
                if len(paths) != 1:
                    return None
                images.append(paths.pop())
            values.append(digest([article['title'],text,images]))
    except (ValueError, KeyError, TypeError, RecursionError):
        return None
    return values or None


def _recover_different(binding, linked, args, value, opener, origins):
    from . import wechat_authorized_drafts as drafts
    gen, key, ref = linked['generation'],args['request_key'],value.get('draft_ref')
    stamp = [gen,key]
    src = origins.get('create_key',stamp)
    if (not src or value.get('http_status') != 200 or value.get('request_key') != key or
            not ref or not value.get('document_version')):
        return {**value,'source_recovery':'ORIGINAL_UNVERIFIED'}
    with authorized_write(binding.registry,args['connection_id'],ordinary=True) as caller:
        if caller != origins.check('create_key',stamp):
            raise WCEError('WECHAT_DRAFT_CODEX_SOURCE_UNVERIFIED')
        if args.get('expected_draft_ref',ref) != ref:
            return {**value,'source_recovery':'ORIGINAL_MISMATCH'}
        if origins.get('draft',[gen,ref]):
            found = _check_managed_draft(origins,gen,ref)
            return {**value,'source_recovery':'VERIFIED' if found == src else 'ORIGINAL_MISMATCH'}
        expected = origins.get('create_fingerprints',stamp)
        if 'original_articles' in args:
            supplied = _stable_articles(args['original_articles'])
            if not supplied or (expected is not None and supplied != expected):
                return {**value,'source_recovery':'ORIGINAL_MISMATCH'}
            expected = supplied
        if not expected:
            return {**value,'source_recovery':'ORIGINAL_INPUT_REQUIRED'}
        current = drafts.read(binding, linked, {'connection_id':args['connection_id'],'action':'read','draft_ref':ref}, opener)
        if (current.get('state') != 'OBSERVED' or current.get('draft_ref') != ref or
                current.get('grant_generation') != gen or current.get('document_version') != value['document_version'] or
                current.get('article_count') != len(expected) or _stable_articles(current['articles']) != expected):
            return {**value,'source_recovery':'ORIGINAL_MISMATCH'}
        owner = origins.put('draft',[gen,ref],src)
        return {**value,'source_recovery':'VERIFIED' if owner == src else 'ORIGINAL_MISMATCH'}


def _ordinary_create(binding,linked,args,opener,call,origins,req):
    from .wechat_managed_write import HTTP_FAILURES
    path = origins.path('create_dispatch',req)
    with locked(path.with_suffix('.lock')):
        receipt = read_optional(path)
        if receipt and receipt['input']!=digest(args):
            raise WCEError('WECHAT_DRAFT_TARGET_CHANGED')
        if receipt is None or receipt['attempted']:
            # Older reservations cannot prove that their POST never left.
            return call(binding,linked,{'action':'create_status','connection_id':args['connection_id'],
                                        'request_key':args['request_key']},opener)
        atomic_write(path,{**receipt,'attempted':True})
        value = call(binding,linked,args,opener)
        # For create, these states can only come from the capability preflight.
        # Once the POST starts, the transport projects a lost reply as RESULT_UNKNOWN.
        if value.get('state') in (*HTTP_FAILURES.values(),'WECHAT_MANAGED_ACTION_UNAVAILABLE'):
            atomic_write(path,receipt)
        return value


def managed(binding, linked, args, opener, call):
    action, cid = args['action'], args['connection_id']
    origins = Origins(binding.registry,cid)
    # A lost create receipt may later supply a reference. Only the original pre-dispatch
    # reservation can attach it, and an ordinary status read never sends anything.
    if action == 'create_status':
        value = call(binding,linked,args,opener)
        if value.get('state') == 'DRAFT_READBACK_DIFFERENT':
            return _recover_different(binding,linked,args,value,opener,origins)
        src = origins.get('create_key',[linked['generation'],args['request_key']])
        _created(origins,linked['generation'],args['request_key'],value,src)
        return value
    if action not in MANAGED_WRITES:
        return call(binding,linked,args,opener)
    ordinary = action in {'upload','create','update','publish_ordinary'} and 'production_batch' not in args
    with authorized_write(binding.registry,cid,ordinary=ordinary) as caller:
        gen = linked['generation']
        key = args.get('request_key')
        source = caller
        if action == 'create' and 'production_batch' in args:
            # The nested ordinary create and compose perform their own receipt checks.
            batch = [gen,args['production_batch']]
            if not origins.get('batch',batch):
                targets.start(binding.registry,caller,args,'batch')
            origins.pin_target(caller,'batch',args['production_batch'])
            original_batch = origins.put('batch',batch,caller)
            verify_source(binding.registry,cid,original_batch)
            token = _batch_save.set((cid,gen,key))
            try:
                return call(binding,linked,args,opener)
            finally:
                _batch_save.reset(token)
        if action in ('upload','upload_temporary_media'):
            targets.start(binding.registry,caller,args,'upload')
        if action in ('create','compose_broadcast_draft'):
            for item in args.get('sources',[]):
                origins.check('draft',[gen,item['draft_ref']])
            req = [gen,key]
            old = origins.get('create_key',req)
            if old:
                source = origins.check('create_key',req)
            else:
                if action == 'create' and _batch_save.get() != (cid,gen,key):
                    targets.start(binding.registry,caller,args,'managed_draft')
                existing = call(binding,linked,{'action':'create_status','connection_id':cid,'request_key':key},opener)
                if (existing.get('http_status'),existing.get('reason')) != (404,'REQUEST_RECORD_NOT_VISIBLE'):
                    raise WCEError('WECHAT_DRAFT_CODEX_SOURCE_UNVERIFIED')
                origins.pin_target(caller,'draft_key',key)
                if action=='create' and _batch_save.get() is None:
                    origins.put('create_dispatch',req,{'input':digest(args),'attempted':False})
                source = origins.put('create_key',req,caller)
                if action == 'create':
                    stable = _stable_articles(args['articles'])
                    if stable:
                        origins.put('create_fingerprints',req,stable)
            if action == 'compose_broadcast_draft':
                refs = [item['draft_ref'] for item in args['sources']]
                if origins.put('group_inputs',req,refs) != refs:
                    raise WCEError('WECHAT_DRAFT_TARGET_CHANGED')
        draft_ref = args.get('draft_ref')
        if 'prepared_request_key' in args:
            draft_ref = origins.get('news_draft',[gen,args['prepared_request_key']])
        if 'campaign_ref' in args:
            draft_ref = origins.get('campaign_draft',[gen,args['campaign_ref']])
        if action in ('publish_broadcast','send_broadcast_campaign') and draft_ref:
            from .wechat_broadcast_review import is_protected
            if is_protected(binding,linked,draft_ref,key):
                return {'state':'OFFICIAL_PREVIEW_REQUIRED','draft_ref':draft_ref}
        if draft_ref:
            source = _check_managed_draft(origins,gen,draft_ref)
        elif 'prepared_request_key' in args or 'campaign_ref' in args:
            raise WCEError('WECHAT_DRAFT_CODEX_SOURCE_UNVERIFIED')
        for ref in set(_media_inputs(args)):
            # Existing media may be shared for this account. Independently read the exact
            # ref when no local upload receipt covers the account and grant generation.
            if not origins.get('media',[gen,ref]):
                seen = call(binding,linked,{'action':'media_read','connection_id':cid,'media_ref':ref},opener)
                if seen.get('state')!='VERIFIED' or seen.get('media_ref')!=ref:
                    raise WCEError('WECHAT_MEDIA_TARGET_UNVERIFIED')
        if 'prepared_request_key' in args:
            source = origins.check('broadcast_news',[gen,args['prepared_request_key']])
        if 'campaign_ref' in args:
            source = origins.check('campaign',[gen,args['campaign_ref']])
        verify_source(binding.registry,cid,source)
        if action=='create' and _batch_save.get() is None:
            value = _ordinary_create(binding,linked,args,opener,call,origins,req)
        else:
            value = call(binding,linked,args,opener)
        if action == 'upload' and value.get('state') == 'VERIFIED' and value.get('media_ref'):
            origins.put('media',[gen,value['media_ref']],caller)
        if action in ('create','compose_broadcast_draft'):
            _created(origins,gen,key,value,source)
        if action=='prepare_broadcast_news' and value.get('state')=='ACCEPTED':
            from .wechat_broadcast_review import remember_prepared
            remember_prepared(binding,linked,args,value)
            origins.put('news_draft',[gen,key],draft_ref)
            origins.put('broadcast_news',[gen,key],source)
        if action=='prepare_broadcast_campaign' and value.get('state')=='OBSERVED' and value.get('campaign_ref'):
            origins.put('campaign_draft',[gen,value['campaign_ref']],draft_ref)
            origins.put('campaign',[gen,value['campaign_ref']],source)
        return value


def _family(name):
    if name in ('own.articles.prepare','own.documents.prepare','own.articles.status'):
        return 'prepare'
    if name in ('own.drafts.save','own.drafts.status'):
        return 'save'
    return None


def _direct_receipt(origins, name, value, source):
    if 'bundle_id' in value and 'version' in value and _family(name)=='prepare':
        origins.put('version',[value['bundle_id'],value['version']],source)
    if _family(name)=='save' and value.get('state')=='SUCCEEDED' and value.get('attempt_id'):
        origins.put('intent',value['attempt_id'],source)
        ref = (value.get('result') or {}).get('reference')
        if isinstance(ref,str) and ref:
            origins.put('direct_draft',ref,source)


def _check_selection(origins, selection, input_sources=None):
    from .current_draft_management import selected
    from .own_connection_policy import resolve
    policy = resolve(origins.cid,origins.registry)
    target = selected(policy,selection,lambda:policy.check(readonly=True))
    return origins.check('direct_draft',target['reference'],input_sources)


def direct(registry,name,args,call):
    cid = args.get('connection_id')
    if not cid:
        return call(name,args)
    family = _family(name)
    origins = Origins(registry,cid)
    if name in ('own.articles.status','own.drafts.status'):
        value = call(name,args)
        src = origins.get(family+'_key',args['request_key'])
        if src:
            _direct_receipt(origins,name,value,src)
        return value
    if name not in DIRECT_WRITES:
        return call(name,args)
    with authorized_write(registry,cid,ordinary=True) as source:
        if name in ('own.assets.import','own.assets.receive'):
            targets.start(registry,source,args,'upload')
        if family=='prepare' and 'bundle_id' not in args and not origins.get('prepare_key',args['request_key']):
            targets.start(registry,source,args,'direct_draft')
        if 'bundle_id' in args:
            source = origins.check('version',[args['bundle_id'],args.get('version',args.get('expected_version'))])
        if 'selection' in args:
            source = _check_selection(origins,args['selection'])
        if 'intent_handle' in args:
            source = origins.check('intent',args['intent_handle'])
        if family:
            key = args['request_key']
            previous = origins.get(family+'_key',key)
            if previous:
                source = origins.check(family+'_key',key)
            else:
                status = 'own.articles.status' if family=='prepare' else 'own.drafts.status'
                try:
                    call(status,{'connection_id':cid,'request_key':key})
                except WCEError as error:
                    if error.code != ('OWN_INPUT_NOT_FOUND' if family=='prepare' else 'OWN_STEP_NOT_FOUND'):
                        raise
                else:
                    raise WCEError('WECHAT_DRAFT_CODEX_SOURCE_UNVERIFIED')
                origins.pin_target(source,family,key)
                source = origins.put(family+'_key',key,source)
        verify_source(registry,cid,source)
        result = call(name,args)
        _direct_receipt(origins,name,result,source)
        return result


def _nested_handles(value):
    if isinstance(value,list):
        for item in value:
            yield from _nested_handles(item)
    elif isinstance(value,dict):
        for key,item in value.items():
            if key in ('image_handles','full_eight_attempts'):
                yield from item
            elif key in ('cover_handle','media_handle','operation_handle'):
                yield item
            else:
                yield from _nested_handles(item)


def manual(registry,name,args,call):
    from . import current_draft_management as management
    cid = args['connection_id']
    action = args.get('action',name.removeprefix(management.PREFIX))
    managed_tool = name.startswith(management.PREFIX)
    if not (managed_tool and action in ('delete','merge','resume')
            or name=='own.wechat.content' and action in CONTENT_WRITES):
        return call(name,args)
    origins = Origins(registry,cid)
    ordinary = name=='own.wechat.content' and action in {'upload_image','upload_media','upload_media_file','create_news','create_picture','update_news','update_picture'}
    with authorized_write(registry,cid,ordinary=ordinary) as source:
        if action in ('upload_image','upload_media','upload_media_file','create_news','create_picture') and not origins.get('manual_key',args['request_key']):
            targets.start(registry,source,args, 'upload' if action.startswith('upload') else action)
        input_sources = []
        if 'music_media_id' in args.get('message',{}):
            raise WCEError('WECHAT_MEDIA_TARGET_UNVERIFIED')
        selections = list(args.get('selections',[]))
        if 'selection' in args:
            selections.append(args['selection'])
        selection = args.get('message',{}).get('media',{}).get('draft_selection')
        if selection:
            selections.append(selection)
        for selection in selections:
            _check_selection(origins,selection,input_sources)
        for handle in _nested_handles(args):
            intent_source = origins.check('intent',handle,input_sources)
            if handle == args.get('operation_handle'):
                source = intent_source
        key = args.get('request_key')
        if key:
            prior = origins.get('manual_key',key)
            if prior:
                origins.check('manual_key',key)
            else:
                query = management.PREFIX+'status' if managed_tool else 'own.wechat.content'
                params = {'connection_id':cid,'request_key':key}
                if not managed_tool:
                    params['action'] = 'status_by_key'
                try:
                    call(query,params)
                except WCEError as error:
                    if error.code!='CURRENT_DRAFT_OPERATION_NOT_FOUND':
                        raise
                else:
                    raise WCEError('WECHAT_DRAFT_CODEX_SOURCE_UNVERIFIED')
                if action in ('create_news','create_picture','merge'):
                    origins.pin_target(source,'direct_draft_key',key)
                origins.put('manual_key',key,source)
        verify_source(registry,cid,source)
        result = call(name,args)
        handle = result.get('operation_handle')
        if handle:
            from .own_connection_policy import resolve
            policy = resolve(cid,registry)
            if key:
                key_parts = [management.stable_account(policy.data)]
                if not managed_tool:
                    key_parts.append('wechat-content')
                expected = 'managed-draft-' + management.wire.digest(key_parts+[key])[:48]
                if handle != expected:
                    source = origins.check('intent',handle)
            if input_sources:
                origins.put('intent_sources',handle,input_sources)
            origins.put('intent',handle,source)
            if (action in ('create_news','create_picture','update_news','update_picture','merge','resume')
                    and result.get('state') in ('VERIFIED','SAVED','UNCHANGED','COMPLETED')):
                with management.journal(policy) as db:
                    row = management._load(db,policy,handle=handle)
                if row.get('new_reference'):
                    if action in ('merge','resume') and row['kind']=='merge' and input_sources:
                        origins.put('direct_draft_sources',row['new_reference'],input_sources)
                    origins.put('direct_draft',row['new_reference'],source)
        return result
