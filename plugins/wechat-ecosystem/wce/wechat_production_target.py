"""Bind a new production to its user's account choice, separately from chat eligibility."""
from pathlib import Path

from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_optional, read_registry, registry_path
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
              'description':'Resolve the current chat’s target for one production. Multiple eligible accounts require the user’s choice. '
                            'Read the selected account’s production_rules manifest and verified field chunks before creating new content. '
                            'Set full_eight only at the start of a new production using the selected account’s full-eight preference, '
                            'never when restoring an old batch.'}


def _accounts(registry):
    from .wechat_component_binding import ComponentBinding, _cid
    cids = list(read_registry(registry)['connections'])
    cached = ComponentBinding(registry)._cache() or {}
    return cids + [_cid(r['appid']) for r in cached.get('rows', ()) if r['state'] == 'ACTIVE']


def _eligible(registry, skip=None):
    seen = {skip}
    for cid in _accounts(registry):
        try:
            path, workspace = scope.account_file(registry, cid)
            if path in seen:
                continue
            source = scope.source_at(path, workspace, cid, scope.caller.get())
        except WCEError as exc:
            if exc.code not in {'CODEX_ACCOUNT_SCOPE_NOT_SET', 'CODEX_CHAT_OUTSIDE_ACCOUNT_SCOPE',
                                'CONNECTION_DISABLED','CONNECTION_NOT_BOUND'}:
                # Unknown membership cannot establish that another account is the only one.
                yield None
            continue
        seen.add(path)
        yield source


def resolve_work(registry, args, *, on_new=None):
    strict_validate(args,SPEC)
    if not scope.caller.get():
        raise WCEError('CODEX_CURRENT_CHAT_REQUIRED')
    production = args['production_id']
    resolved = list(_eligible(registry))
    known = [s for s in resolved if s]
    if not known:
        raise WCEError('CODEX_DIRECTORY_UNAVAILABLE' if resolved else 'CODEX_ACCOUNT_SCOPE_NOT_SET')
    index, path = _paths(registry, known[0], production)
    with locked(index.with_suffix('.lock')):
        choice = read_optional(path)
        waiting = read_optional(index) or []
        if choice:
            source = choice['source']
            if source not in known:
                # Same WeChat account can be available through more than one connection.
                scope.verify_source(registry,source['connection_id'],source)
        elif len(resolved)==1 and production not in waiting:
            source = known[0]
            atomic_write(path, {'source':source})
            if on_new is not None:
                on_new(source, production)
        else:
            if production not in waiting:
                atomic_write(index,waiting+[production])
            return {'state':'TARGET_SELECTION_REQUIRED','production_id':production,
                    'recovery':'请在目标公众号配置中找到这份制作单，点「用本号制作」。'}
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
                if current['source'] != source:
                    raise WCEError('WECHAT_DRAFT_TARGET_CHANGED')
            elif production not in waiting:
                raise WCEError('WECHAT_PRODUCTION_NOT_PENDING')
            else:
                atomic_write(path, {'source':source})
            if production in waiting:
                atomic_write(index, [key for key in waiting if key != production])
        return {'state':'OBSERVED','connection_id':cid,'production_id':production}


def start(registry, source, args, kind):
    """Upload keys share the work prefix; one root creation or named batch consumes it."""
    key = args['request_key']
    batch = args.get('production_batch')
    production = batch or key.partition('--')[0] or key
    index, path = _paths(registry, source, production)
    account_path, _ = scope.account_file(registry, source['connection_id'])
    with locked(index.with_suffix('.lock')):
        choice = read_optional(path)
        if not choice:
            waiting = read_optional(index) or []
            if production not in waiting and next(_eligible(registry, skip=account_path), False) is False:
                # Existing single-account callers keep their opaque request keys and normal flow.
                return
            if production not in waiting:
                atomic_write(index, waiting + [production])
            raise WCEError('WECHAT_PRODUCTION_TARGET_REQUIRED')
        if choice['source'] != source:
            raise WCEError('WECHAT_DRAFT_TARGET_CHANGED')
        if kind == 'upload':
            return  # A later illustration for this work must still go to its chosen account.
        root = choice.get('root')
        intent = ['batch',batch] if batch else [kind,key]
        if root and root != intent:
            raise WCEError('WECHAT_PRODUCTION_ALREADY_ASSIGNED')
        if not root:
            atomic_write(path, {**choice,'root':intent})
