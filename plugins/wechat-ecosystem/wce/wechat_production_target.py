"""Bind a new production to its user's account choice, separately from chat eligibility."""
from pathlib import Path
from typing import NamedTuple

from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_optional, registry_path
from .service import digest
from .prepared_contracts import ID, strict_validate
from .tools import schema
from . import wechat_codex_scope as scope


def _paths(registry, source, production):
    root = Path(registry or registry_path()).absolute().parent
    prefix = 'wechat-production-' + digest([source['workspace'], source['host'], source['thread_id']])
    return root / (prefix + '-pending.json'), root / (prefix + '-' + digest(production) + '.json')


TOOL = 'own.wechat.production.target'
SPEC = schema({'production_id':ID},{'full_eight':{'type':'boolean'}})
DESCRIPTOR = {'name':TOOL,'title':'本次公众号制作目标','inputSchema':SPEC,
              'description':'Resolve the current chat’s target for one production. Reuse its exact account binding for new work; choose only when multiple accounts qualify. '
                            'Read the selected account’s production_rules manifest and verified field chunks before creating new content. '
                            'Set full_eight only at the start of a new production using the selected account’s full-eight preference, '
                            'never when restoring an old batch.'}


class Candidate(NamedTuple):
    source: dict
    path: Path
    authority: str
    explicit: bool
    legacy: bool


_NO_MEMBERSHIP = {'CODEX_ACCOUNT_SCOPE_NOT_SET','CODEX_CHAT_OUTSIDE_ACCOUNT_SCOPE',
                  'CONNECTION_DISABLED','CONNECTION_NOT_BOUND'}
_CONFIG = '公众号 → 本号配置 → Codex 项目与对话'


def _candidates(registry):
    from .wechat_component_binding import ComponentBinding, _cid

    _,data,_ = scope.workspace_descriptor(registry)
    ids = list(data['connections'])
    unresolved = []
    try:
        cache = ComponentBinding(registry)._cache() or {}
        ids += [_cid(r['appid']) for r in cache.get('rows', ()) if r['state']=='ACTIVE']
    except (WCEError,OSError):
        unresolved.append((None,True,'CODEX_TARGET_CANDIDATES_UNVERIFIED'))

    known, seen = [], set()
    tid = scope.caller.get()
    for cid in dict.fromkeys(ids):
        path, possible_exact = None, True
        try:
            path,workspace,authority = scope.account_context(registry,cid)
            if path in seen:
                continue
            snapshot = scope.stored(path)
            rule = snapshot['rule']
            explicit = bool(rule and rule['mode']!='project' and any(thread['id']==tid for thread in rule['threads']))
            possible_exact = explicit
            source = scope.source_at(path,workspace,cid,tid,snapshot=snapshot,authority=authority)
        except (WCEError,OSError) as exc:
            code = getattr(exc,'code','CODEX_TARGET_CANDIDATES_UNVERIFIED')
            if code not in _NO_MEMBERSHIP:
                unresolved.append((path,possible_exact,code))
            continue
        seen.add(path)
        known.append(Candidate(source,path,authority,explicit,explicit and 'authority' not in snapshot))
    return known,[(possible_exact,code) for path,possible_exact,code in unresolved if path not in seen]


def _target(known, unresolved):
    if len(known)>1:
        return 'TARGET_SELECTION_REQUIRED'
    if len(known)==1:
        if not unresolved or (known[0].explicit and not any(possible_exact for possible_exact,_ in unresolved)):
            return known[0]
        return 'TARGET_CANDIDATES_UNVERIFIED'
    reasons = {code for _,code in unresolved}
    if 'CODEX_SCOPE_AUTHORITY_CHANGED' in reasons:
        raise WCEError('CODEX_SCOPE_AUTHORITY_CHANGED')
    if 'CODEX_LEGACY_CHAT_RECOVERY_REQUIRED' in reasons:
        raise WCEError('CODEX_LEGACY_CHAT_RECOVERY_REQUIRED')
    if reasons & scope.DIRECTORY_ERRORS:
        raise WCEError('CODEX_DIRECTORY_UNAVAILABLE')
    if unresolved:
        return 'TARGET_CANDIDATES_UNVERIFIED'
    raise WCEError('CODEX_ACCOUNT_SCOPE_NOT_SET')


def _verify_choice(registry, source, choice):
    if choice['source'] != source:
        raise WCEError('WECHAT_DRAFT_TARGET_CHANGED')
    _,_,authority = scope.account_context(registry,source['connection_id'])
    if choice.get('authority',authority)!=authority:
        raise WCEError('CODEX_SCOPE_AUTHORITY_CHANGED')
    return authority


def _pending_reply(state, production):
    recovery = ('请在目标公众号配置中找到这份制作单，点「用本号制作」。'
                if state=='TARGET_SELECTION_REQUIRED' else
                f'部分账号或关联暂时无法核实。请在原对话打开「{_CONFIG}」读取本号关联，再查原制作单。')
    return {'state':state,'production_id':production,'recovery':recovery}


def _pin_legacy(registry,candidate):
    if not candidate.legacy:
        return
    # An existing exact-chat rule is already a user decision. Record the first
    # verified authority for it without changing its scope or revision.
    with locked(candidate.path.with_suffix('.lock')):
        source = candidate.source
        path,workspace,authority = scope.account_context(registry,source['connection_id'])
        snapshot = scope.stored(path)
        if (path!=candidate.path or authority!=candidate.authority or
                scope.source_at(path,workspace,source['connection_id'],scope.caller.get(),
                                snapshot=snapshot,authority=authority)!=source):
            raise WCEError('CODEX_SCOPE_CHANGED_RELOAD')
        if 'authority' not in snapshot:
            atomic_write(path,{**snapshot,'authority':authority},scope.LIMIT)


def resolve_work(registry, args, *, on_new=None):
    strict_validate(args,SPEC)
    tid = scope.caller.get()
    if not tid:
        raise WCEError('CODEX_CURRENT_CHAT_REQUIRED')
    production = args['production_id']
    _,_,workspace = scope.workspace_descriptor(registry)
    index,path = _paths(registry,{'workspace':workspace,'host':scope.HOST,'thread_id':tid},production)
    # Look up the original assignment before consulting unrelated accounts.
    choice = read_optional(path)
    candidate = None
    if not choice:
        candidate = _target(*_candidates(registry))
        if isinstance(candidate,Candidate):
            _pin_legacy(registry,candidate)
    with locked(index.with_suffix('.lock')):
        choice = read_optional(path)
        waiting = read_optional(index) or []
        if choice:
            try:
                source = scope.require_source(registry,choice['source']['connection_id'])
            except WCEError as exc:
                if exc.code in {'CONNECTION_NOT_BOUND','CONNECTION_DISABLED'}:
                    raise WCEError('CODEX_SCOPE_AUTHORITY_CHANGED') from None
                raise
            authority = _verify_choice(registry,source,choice)
            if 'authority' not in choice:
                atomic_write(path,{**choice,'authority':authority})
        elif isinstance(candidate,Candidate):
            source = scope.require_source(registry,candidate.source['connection_id'])
            _verify_choice(registry,source,{'source':candidate.source,'authority':candidate.authority})
            atomic_write(path,{'source':source,'authority':candidate.authority})
            if production in waiting:
                atomic_write(index,[key for key in waiting if key!=production])
            elif on_new is not None:
                on_new(source,production)
        else:
            if candidate=='TARGET_SELECTION_REQUIRED' and production not in waiting:
                atomic_write(index,waiting+[production])
            return _pending_reply(candidate,production)
    return {'state':'TARGET_SELECTED','connection_id':source['connection_id'],'production_id':production}


def pending(registry, cid):
    if not scope.caller.get():
        return []
    try:
        source = scope.require_source(registry, cid)
    except WCEError:
        return []
    index, _ = _paths(registry, source, '')
    return [{'production_id':key} for key in read_optional(index) or []
            if not read_optional(_paths(registry, source, key)[1])]


def choose(registry, args):
    cid, production = args['connection_id'], args['production_id']
    with scope.authorized_write(registry, cid) as source:
        if source['revision'] != args['expected_revision']:
            raise WCEError('CODEX_SCOPE_CHANGED_RELOAD')
        index, path = _paths(registry, source, production)
        with locked(index.with_suffix('.lock')):
            waiting = read_optional(index) or []
            current = read_optional(path)
            if current:
                _verify_choice(registry,source,current)
            elif production not in waiting:
                raise WCEError('WECHAT_PRODUCTION_NOT_PENDING')
            else:
                _,_,authority = scope.account_context(registry,cid)
                atomic_write(path, {'source':source,'authority':authority})
            if production in waiting:
                atomic_write(index, [key for key in waiting if key != production])
        return {'state':'OBSERVED','connection_id':cid,'production_id':production}


def start(registry, source, args, kind):
    """Upload keys share the work prefix; one root creation or named batch consumes it."""
    key = args['request_key']
    batch = args.get('production_batch')
    production = batch or key.partition('--')[0] or key
    index, path = _paths(registry, source, production)
    with locked(index.with_suffix('.lock')):
        choice = read_optional(path)
        if not choice:
            waiting = read_optional(index) or []
            target = _target(*_candidates(registry))
            if isinstance(target,Candidate):
                _verify_choice(registry,source,{'source':target.source,'authority':target.authority})
                if production not in waiting:
                    # Existing unambiguous callers can keep opaque request keys.
                    return
                choice = {'source':source,'authority':target.authority}
                atomic_write(path,choice)
                atomic_write(index,[item for item in waiting if item!=production])
            elif target=='TARGET_SELECTION_REQUIRED':
                if production not in waiting:
                    atomic_write(index,waiting+[production])
                raise WCEError('WECHAT_PRODUCTION_TARGET_REQUIRED')
            else:
                raise WCEError('CODEX_TARGET_CANDIDATES_UNVERIFIED')
        authority = _verify_choice(registry,source,choice)
        if kind == 'upload':
            return  # A later illustration for this work must still go to its chosen account.
        root = choice.get('root')
        intent = ['batch',batch] if batch else [kind,key]
        if root and root != intent:
            raise WCEError('WECHAT_PRODUCTION_ALREADY_ASSIGNED')
        if not root:
            atomic_write(path, {**choice,'authority':authority,'root':intent})
