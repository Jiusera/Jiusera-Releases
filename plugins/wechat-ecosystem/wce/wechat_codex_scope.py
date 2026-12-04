"""Account-local source scope. The calling chat comes exclusively from MCP transport metadata."""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from .codex_project_directory import local_directory, valid_id
from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_optional, read_registry, registry_path, resolve
from .prepared_contracts import ID, strict_validate
from .service import digest
from .tools import schema

TOOL = 'wce.ui.wechat.context'
HOST = 'local'
caller = ContextVar('wechat_codex_thread', default=None)
held = ContextVar('wechat_scope_locks', default=())
LIMIT = 256 * 1024
DIRECTORY_ERRORS = frozenset({'CODEX_DIRECTORY_UNAVAILABLE','CODEX_DIRECTORY_INCOMPLETE'})
UUID = {'type':'string','pattern':'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'}
SPEC = schema({'action':{'type':'string','enum':['read','save','remove','choose_target','recover_current']},'connection_id':ID},
              {'production_id':ID,'project_id':UUID,'thread_ids':{'type':'array','items':UUID,'minItems':1,'uniqueItems':True},
               'expected_revision':{'type':'integer','minimum':0},
               'mode':{'type':'string','enum':['project','threads','current']}})
DESCRIPTOR = {'name':TOOL,'title':'Codex 项目与对话','description':'Manage the selected account’s chat scope in its settings.',
              'inputSchema':SPEC,'_meta':{'ui':{'visibility':['app']}},'annotations':{'openWorldHint':False}}


@contextmanager
def host_call(metadata):
    tid = metadata.get('threadId') if type(metadata) is dict and metadata.get('hostId',HOST)==HOST else None
    token = caller.set(tid if valid_id(tid) else None)
    try:
        yield
    finally:
        caller.reset(token)


def workspace_descriptor(registry):
    registry = Path(registry or registry_path()).absolute()
    data = read_registry(registry)
    return registry, data, digest([str(registry),data.get('owner_digest')])


def account_context(registry,cid):
    from .wechat_component_binding import ComponentBinding, _cid
    registry,data,workspace = workspace_descriptor(registry)
    if cid in data['connections']:
        policy = resolve(cid,registry,readonly=True)
        appid = policy.data['appid']
        authority = digest(['direct',cid,policy.fingerprint])
    else:
        rows = (ComponentBinding(registry)._cache() or {}).get('rows',[])
        row = next((item for item in rows if _cid(item['appid'])==cid and item['state']=='ACTIVE'),None)
        if row is None:
            raise WCEError('CONNECTION_NOT_BOUND')
        appid = row['appid']
        authority = digest(['managed',cid,row.get('originalId'),row['generation'],sorted(row['funcInfo'])])
    path = registry.parent / ('wechat-codex-scope-'+digest([workspace,appid])+'.json')
    return path,workspace,authority


def stored(path):
    value = read_optional(path,LIMIT)
    if value is None:
        return {'revision':0,'rule':None}
    if (type(value) is not dict or type(value.get('revision')) is not int or value['revision']<0
            or 'rule' not in value):
        raise WCEError('CODEX_ACCOUNT_SCOPE_UNAVAILABLE')
    rule = value['rule']
    if rule is not None:
        if type(rule) is not dict or rule.get('mode') not in ('current','threads','project'):
            raise WCEError('CODEX_ACCOUNT_SCOPE_UNAVAILABLE')
        thread_rows = rule.get('threads')
        if (type(thread_rows) is not list or any(type(row) is not dict or not valid_id(row.get('id'))
                or type(row.get('name')) is not str for row in thread_rows)):
            raise WCEError('CODEX_ACCOUNT_SCOPE_UNAVAILABLE')
        mode = rule['mode']
        if (mode=='current' and (rule.get('project_id') is not None or len(thread_rows)!=1)
                or mode!='current' and not valid_id(rule.get('project_id'))
                or mode=='project' and thread_rows or mode=='threads' and not thread_rows):
            raise WCEError('CODEX_ACCOUNT_SCOPE_UNAVAILABLE')
    return value


def catalog(tid, project):
    if not tid:
        return [],[],None,False
    try:
        with local_directory() as directory:
            me = directory.threads(ids=[tid])
            if len(me)!=1 or not me[0]['project']:
                return [],[],me[0] if me else None,False
            projects = directory.projects()
            if not any(row['id']==me[0]['project'] for row in projects):
                return [],[],me[0],False
            rows = directory.threads(project) if any(p['id']==project for p in projects) else []
            return projects,rows,me[0],True
    except WCEError:
        return [],[],None,False


def selection(rule):
    if rule is None:
        return None
    return (rule['mode'],rule['project_id'],frozenset(t['id'] for t in rule['threads']))


def _single_project_thread(rule,tid):
    return bool(tid and rule and rule['mode']=='threads'
                and len(rule['threads'])==1 and rule['threads'][0]['id']==tid)


def _check_project(project,tid):
    with local_directory() as directory:
        if len(directory.threads(project,[tid]))!=1:
            raise WCEError('CODEX_CHAT_OUTSIDE_ACCOUNT_SCOPE')


def _recover_current(path,authority,tid,revision):
    with locked(path.with_suffix('.lock')):
        current = stored(path)
        if current['revision']!=revision:
            raise WCEError('CODEX_SCOPE_CHANGED_RELOAD')
        if not _single_project_thread(current['rule'],tid):
            raise WCEError('CODEX_LEGACY_CHAT_RECOVERY_UNAVAILABLE')
        if current.get('authority',authority)!=authority:
            raise WCEError('CODEX_SCOPE_AUTHORITY_CHANGED')
        try:
            _check_project(current['rule']['project_id'],tid)
        except WCEError as exc:
            if exc.code not in DIRECTORY_ERRORS:
                raise
        else:
            raise WCEError('CODEX_LEGACY_CHAT_RECOVERY_UNAVAILABLE')
        # This records the user's explicit confirmation in the same chat. Keep
        # the original source revision and project for existing works and keys.
        updated = {**current,'authority':authority,'current_recovery':True}
        if updated!=current:
            atomic_write(path,updated,LIMIT)
        return {'state':'OBSERVED','revision':current['revision'],'rule':current['rule']}


def manage(registry, args):
    strict_validate(args,SPEC)
    action = args['action']
    extra = set(args)-{'action','connection_id'}
    from . import wechat_production_target as targets
    if action=='choose_target':
        if extra!={'production_id','expected_revision'}:
            raise WCEError('INVALID_TOOL_ARGUMENTS')
        return targets.choose(registry,args)
    allowed = {'read':{'project_id'},'remove':{'expected_revision'},'recover_current':{'expected_revision'},
               'save':{'expected_revision','mode','project_id','thread_ids'}}
    if not extra<=allowed[action] or (action!='read' and 'expected_revision' not in extra):
        raise WCEError('INVALID_TOOL_ARGUMENTS')
    path,_,authority = account_context(registry,args['connection_id'])
    tid = caller.get()
    if action=='recover_current':
        return _recover_current(path,authority,tid,args['expected_revision'])
    snapshot = stored(path)
    existing = snapshot['rule'] or {}
    project = args.get('project_id',existing.get('project_id'))
    projects,threads,me,verified = catalog(tid,project) if action!='remove' else ([],[],None,False)
    if action=='read':
        rule = snapshot['rule']
        membership = 'UNVERIFIED'
        if rule and rule['project_id'] and verified and project==rule['project_id']:
            active_project = next((p for p in projects if p['id']==project),None)
            by_id = {t['id']:t['name'] for t in threads}
            membership = 'CURRENT' if active_project and all(t['id'] in by_id for t in rule['threads']) else 'CHANGED'
            rule = {**rule,'project_name':active_project['name'] if active_project else rule['project_name'],
                    'threads':[{'id':t['id'],'name':by_id.get(t['id'],t['name'])} for t in rule['threads']]}
        if rule and rule['mode']=='current' and tid in {t['id'] for t in rule['threads']}:
            membership = 'CURRENT'
        can_recover = False
        if snapshot.get('authority',authority)!=authority:
            membership = 'AUTHORITY_CHANGED'
        elif not verified and _single_project_thread(rule,tid):
            try:
                _check_project(rule['project_id'],tid)
            except WCEError as exc:
                if exc.code in DIRECTORY_ERRORS:
                    if snapshot.get('current_recovery') is True:
                        membership = 'RECOVERED_CURRENT'
                    else:
                        can_recover = True
                elif exc.code=='CODEX_CHAT_OUTSIDE_ACCOUNT_SCOPE':
                    membership = 'CHANGED'
        return {'can_recover_current':can_recover,'revision':snapshot['revision'],'rule':rule,'state':'OBSERVED','projects':projects,'threads':threads,'current_thread':tid,
                'pending_productions':targets.pending(registry,args['connection_id']),
                'project_directory_verified':verified,'membership':membership}
    rule = None
    if action=='save':
        mode = args.get('mode')
        if mode=='current':
            if not tid or extra!={'mode','expected_revision'}:
                raise WCEError('CODEX_CURRENT_CHAT_REQUIRED')
            rule = {'mode':mode,'project_id':None,'project_name':None,
                    'threads':[{'id':tid,'name':me['name'] if me else tid}]}
        else:
            required={'mode','project_id','expected_revision'}|({'thread_ids'} if mode=='threads' else set())
            if extra!=required or mode not in ('project','threads'):
                raise WCEError('INVALID_TOOL_ARGUMENTS')
            selected = next((p for p in projects if p['id']==project),None)
            if not verified or not selected:
                raise WCEError('CODEX_PROJECT_UNVERIFIED')
            ids = args.get('thread_ids',[])
            picked = set(ids)
            matches = [{'id':t['id'],'name':t['name']} for t in threads if t['id'] in picked and t['project']==project]
            if len(matches)!=len(ids):
                raise WCEError('CODEX_THREAD_MEMBERSHIP_CHANGED')
            rule = {'mode':mode,'project_id':project,'project_name':selected['name'],'threads':matches}
    with locked(path.with_suffix('.lock')):
        current = stored(path)
        if current['revision']!=args['expected_revision']:
            raise WCEError('CODEX_SCOPE_CHANGED_RELOAD')
        pinned = authority if rule and rule['mode']!='project' else None
        changed_binding = current.get('authority') not in (None,pinned)
        changed_scope = selection(rule)!=selection(current['rule']) or changed_binding
        if rule!=current['rule'] or current.get('authority')!=pinned:
            updated = {'rule':rule,'revision':current['revision']+int(changed_scope)}
            if pinned is not None:
                updated['authority'] = pinned
            if not changed_scope and current.get('current_recovery') is True:
                updated['current_recovery'] = True
            atomic_write(path,updated,LIMIT)
            current = updated
        return {'state':'OBSERVED','revision':current['revision'],'rule':current['rule']}


def source_at(path,workspace,cid,tid,*,snapshot=None,authority=None,ordinary=False):
    current = stored(path) if snapshot is None else snapshot
    rule = current['rule']
    outside_threads = rule and rule['mode']!='project' and tid not in {t['id'] for t in rule['threads']}
    if ordinary and tid and authority and (current['revision']==0 and rule is None or outside_threads):
        if current.get('authority',authority)!=authority:
            raise WCEError('CODEX_SCOPE_AUTHORITY_CHANGED')
        # The account grant supplies the authority. Keep the actual originating
        # chat on its receipt without creating a chat membership rule.
        return {'host':HOST,'thread_id':tid,'project_id':None,'revision':current['revision'],
                'connection_id':cid,'workspace':workspace,'account_authority':authority}
    if not rule:
        raise WCEError('CODEX_ACCOUNT_SCOPE_NOT_SET')
    if not tid:
        raise WCEError('CODEX_CURRENT_CHAT_REQUIRED')
    if rule['mode']!='project' and tid not in {t['id'] for t in rule['threads']}:
        raise WCEError('CODEX_CHAT_OUTSIDE_ACCOUNT_SCOPE')
    if authority is not None and current.get('authority',authority)!=authority:
        raise WCEError('CODEX_SCOPE_AUTHORITY_CHANGED')
    project = rule['project_id']
    if project:
        try:
            _check_project(project,tid)
        except WCEError as exc:
            if exc.code not in DIRECTORY_ERRORS or not _single_project_thread(rule,tid):
                raise
            if current.get('current_recovery') is not True or not authority or current.get('authority')!=authority:
                raise WCEError('CODEX_LEGACY_CHAT_RECOVERY_REQUIRED') from None
    return {'host':HOST,'thread_id':tid,'project_id':project,'revision':current['revision'],
            'connection_id':cid,'workspace':workspace}


def require_source(registry,connection_id,*,ordinary=False):
    path,workspace,authority=account_context(registry,connection_id)
    return source_at(path,workspace,connection_id,caller.get(),authority=authority,ordinary=ordinary)


def verify_source(registry,connection_id,source):
    path,workspace,authority = account_context(registry,connection_id)
    if not isinstance(source,dict) or not valid_id(source.get('thread_id')):
        raise WCEError('CODEX_DRAFT_SOURCE_UNVERIFIED')
    ordinary = 'account_authority' in source
    if ordinary and (source['account_authority']!=authority or source['thread_id']!=caller.get()):
        raise WCEError('CODEX_DRAFT_SOURCE_CHANGED')
    current = source_at(path,workspace,connection_id,caller.get(),authority=authority,ordinary=ordinary)
    original = current if source['thread_id']==current['thread_id'] else source_at(path,workspace,connection_id,source['thread_id'],authority=authority)
    if original!=source:
        raise WCEError('CODEX_DRAFT_SOURCE_CHANGED')
    return current


@contextmanager
def authorized_write(registry,connection_id,*,ordinary=False):
    path,workspace,authority=account_context(registry,connection_id)
    if path in held.get():
        yield source_at(path,workspace,connection_id,caller.get(),authority=authority,ordinary=ordinary)
        return
    with locked(path.with_suffix('.lock'),shared=True):
        token=held.set((*held.get(),path))
        try:
            yield source_at(path,workspace,connection_id,caller.get(),authority=authority,ordinary=ordinary)
        finally:
            held.reset(token)


def recovery_hint(result):
    if result.get('isError') is not True:
        return
    code = (result.get('structuredContent') or {}).get('error')
    if code=='WECHAT_PRODUCTION_TARGET_REQUIRED':
        hint = '请指定本次使用的公众号，再沿原制作单继续。'
    elif code in {'WECHAT_DRAFT_TARGET_CHANGED','WECHAT_PRODUCTION_ALREADY_ASSIGNED'}:
        hint = '本制作单已有目标。请回原号继续；另一份新稿使用独立制作单。'
    elif code=='CODEX_LEGACY_CHAT_RECOVERY_REQUIRED':
        hint = '项目目录暂不可读。请在原对话打开「公众号 → 本号配置 → Codex 项目与对话」，点「恢复本对话的原关联」，再查原制作单。'
    elif code=='CODEX_LEGACY_CHAT_RECOVERY_UNAVAILABLE':
        hint = '请在原来唯一关联的 Codex 对话里重新读取本号。整个项目或多个对话的关联仍需项目目录核验。'
    elif code=='CODEX_DIRECTORY_UNAVAILABLE':
        hint = '当前宿主无法核对 Codex 项目目录。请在原对话打开「公众号 → 本号配置 → Codex 项目与对话」，可选「仅当前原生对话」并保存，再查原制作单。'
    elif code=='CODEX_TARGET_CANDIDATES_UNVERIFIED':
        hint = '部分候选账号无法核实。原委托已指定公众号时，请沿原制作单传该号 connection_id 重查。'
    elif code=='CODEX_SCOPE_AUTHORITY_CHANGED':
        hint = '本号连接或授权已变更。请在原对话打开「公众号 → 本号配置 → Codex 项目与对话」核对本号，已提交的操作只按原键查回。'
    elif code=='CODEX_ACCOUNT_SCOPE_NOT_SET':
        hint = '当前对话尚未关联可用公众号。请在原对话打开「公众号 → 本号配置 → Codex 项目与对话」，保存一次，再查原制作单。'
    elif code in {'CODEX_CURRENT_CHAT_REQUIRED',
                'CODEX_CHAT_OUTSIDE_ACCOUNT_SCOPE','CODEX_SCOPE_CHANGED_RELOAD','CODEX_PROJECT_UNVERIFIED',
                'CODEX_THREAD_MEMBERSHIP_CHANGED'}:
        hint = '请在 Codex 原生对话中打开「公众号 → 本号配置 → Codex 项目与对话」，核对目标公众号和已关联的对话。'
    elif code in {'CODEX_DRAFT_SOURCE_CHANGED','CODEX_DRAFT_SOURCE_UNVERIFIED','WECHAT_DRAFT_CODEX_SOURCE_UNVERIFIED',
                  'WECHAT_DRAFT_TARGET_CHANGED','WECHAT_MEDIA_TARGET_UNVERIFIED'}:
        hint = '请核对原稿、素材和目标公众号的归属。已提交的操作可在原号按原请求键查回。'
    else:
        return
    result['structuredContent']['recovery'] = hint
    result['content'].append({'type':'text','text':hint})
