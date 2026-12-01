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
UUID = {'type':'string','pattern':'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'}
SPEC = schema({'action':{'type':'string','enum':['read','save','remove','choose_target']},'connection_id':ID},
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


def account_file(registry, cid):
    from .wechat_component_binding import ComponentBinding, _cid
    registry = Path(registry or registry_path()).absolute()
    data = read_registry(registry)
    workspace = digest([str(registry),data.get('owner_digest')])
    if cid in data['connections']:
        appid = resolve(cid,registry,readonly=True).data['appid']
    else:
        rows = (ComponentBinding(registry)._cache() or {}).get('rows',[])
        appid = next((row['appid'] for row in rows if _cid(row['appid'])==cid and row['state']=='ACTIVE'),None)
    if not appid:
        raise WCEError('CODEX_ACCOUNT_UNAVAILABLE')
    path = registry.parent / ('wechat-codex-scope-'+digest([workspace,appid])+'.json')
    return path,workspace


def stored(path):
    return read_optional(path,LIMIT) or {'revision':0,'rule':None}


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


def manage(registry, args):
    strict_validate(args,SPEC)
    action = args['action']
    extra = set(args)-{'action','connection_id'}
    from . import wechat_production_target as targets
    if action=='choose_target':
        if extra!={'production_id','expected_revision'}:
            raise WCEError('INVALID_TOOL_ARGUMENTS')
        return targets.choose(registry,args)
    allowed = {'read':{'project_id'},'remove':{'expected_revision'},
               'save':{'expected_revision','mode','project_id','thread_ids'}}
    if not extra<=allowed[action] or (action!='read' and 'expected_revision' not in extra):
        raise WCEError('INVALID_TOOL_ARGUMENTS')
    path,_ = account_file(registry,args['connection_id'])
    snapshot = stored(path)
    tid = caller.get()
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
        return {**snapshot,'rule':rule,'state':'OBSERVED','projects':projects,'threads':threads,'current_thread':tid,
                'pending_productions':targets.pending(registry,args['connection_id']),
                'project_directory_verified':verified,'membership':membership}
    rule = None
    if action=='save':
        mode = args.get('mode')
        if mode=='current':
            if not tid or verified or extra!={'mode','expected_revision'}:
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
        if rule!=current['rule']:
            current = {'rule':rule,'revision':current['revision']+int(selection(rule)!=selection(current['rule']))}
            atomic_write(path,current,LIMIT)
        return {'state':'OBSERVED',**current}


def source_at(path,workspace,cid,tid):
    current = stored(path)
    rule = current['rule']
    if not rule:
        raise WCEError('CODEX_ACCOUNT_SCOPE_NOT_SET')
    if not tid:
        raise WCEError('CODEX_CURRENT_CHAT_REQUIRED')
    if rule['mode']!='project' and tid not in {t['id'] for t in rule['threads']}:
        raise WCEError('CODEX_CHAT_OUTSIDE_ACCOUNT_SCOPE')
    project = rule['project_id']
    if project:
        with local_directory() as directory:
            if len(directory.threads(project,[tid]))!=1:
                raise WCEError('CODEX_CHAT_OUTSIDE_ACCOUNT_SCOPE')
    return {'host':HOST,'thread_id':tid,'project_id':project,'revision':current['revision'],
            'connection_id':cid,'workspace':workspace}


def require_source(registry,connection_id):
    path,workspace=account_file(registry,connection_id)
    return source_at(path,workspace,connection_id,caller.get())


def verify_source(registry,connection_id,source):
    path,workspace = account_file(registry,connection_id)
    current = source_at(path,workspace,connection_id,caller.get())
    if not isinstance(source,dict) or not valid_id(source.get('thread_id')):
        raise WCEError('CODEX_DRAFT_SOURCE_UNVERIFIED')
    original = current if source['thread_id']==current['thread_id'] else source_at(path,workspace,connection_id,source['thread_id'])
    if original!=source:
        raise WCEError('CODEX_DRAFT_SOURCE_CHANGED')
    return current


@contextmanager
def authorized_write(registry,connection_id):
    path,workspace=account_file(registry,connection_id)
    if path in held.get():
        yield source_at(path,workspace,connection_id,caller.get())
        return
    with locked(path.with_suffix('.lock'),shared=True):
        token=held.set((*held.get(),path))
        try:
            yield source_at(path,workspace,connection_id,caller.get())
        finally:
            held.reset(token)


def recovery_hint(result):
    if result.get('isError') is not True:
        return
    code = (result.get('structuredContent') or {}).get('error')
    if code=='WECHAT_PRODUCTION_TARGET_REQUIRED':
        hint = '当前对话可为多个公众号制作。请在「公众号 → 目标号配置 → Codex 项目与对话」找到本制作单，点「用本号制作」，再沿原制作单继续。'
    elif code in {'WECHAT_DRAFT_TARGET_CHANGED','WECHAT_PRODUCTION_ALREADY_ASSIGNED'}:
        hint = '本制作单已有目标。请回原号继续；另一份新稿使用独立制作单。'
    elif code in {'CODEX_ACCOUNT_SCOPE_NOT_SET','CODEX_CURRENT_CHAT_REQUIRED','CODEX_DIRECTORY_UNAVAILABLE',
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
