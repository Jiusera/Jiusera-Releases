"""Remove a local WeChat connection while retaining the remote grant and operation history."""
from hashlib import sha256

from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_registry, resolve
from .own_connection_registry import container, local_removal_path, locally_removed
from .project_context_protocol import DISCONNECT, SPECS, validate
from .service import digest

GENERATION = 'expected_grant_generation'
LEGACY = 'legacy_local_only'


def remove_legacy(registry, args):
    from .own_bootstrap_security import path_check

    cid, appid, revision = (args[name] for name in ('connection_id', 'account_id', 'binding_revision'))
    with locked(registry.parent / 'connections.lock'):
        entry = read_registry(registry).get('entries', {}).get(cid)
        if not entry or entry['appid'] != appid or digest(entry) != revision:
            raise WCEError('PROJECT_ACCOUNT_MISMATCH')
        fingerprint = entry['policy_digest']
        if not locally_removed(registry, cid, fingerprint):
            try:
                resolve(cid, registry, active=False, readonly=True)
            except (WCEError, OSError, EOFError):
                pass
            else:
                raise WCEError('PROJECT_ACCOUNT_MISMATCH')
            atomic_write(local_removal_path(registry, cid, fingerprint),
                         {'schema': 1, 'connection_id': cid, 'policy_digest': fingerprint},
                         expected_parent=path_check(registry.parent, True))
    return {'state': 'DISCONNECTED', 'connection_id': cid, 'remote_revocation': 'NOT_REQUESTED'}


def _direct_rows(inner, appid, cid):
    from .wechat_component_binding import OVERVIEW, WECHAT
    snapshot = inner.call(OVERVIEW, {})
    if snapshot.get('platform_reads', {}).get(WECHAT, {}).get('state') == 'FAILED':
        raise WCEError('WECHAT_LOCAL_DISCONNECT_UNCONFIRMED')
    rows = []
    for row in snapshot['connections']:
        if row.get('platform_id') != WECHAT:
            continue
        account = row.get('account_id')
        if account is None:
            # A missing policy or unreachable registry must not be mistaken
            # for evidence that the selected account is QR-only.
            registered = (row.get('recovery') or {}).get('registered_appid')
            if row.get('connection_id') == cid or registered in (None, appid):
                raise WCEError('WECHAT_LOCAL_DISCONNECT_UNCONFIRMED')
        elif account == appid:
            rows.append(row)
    return rows


def disconnect(binding, inner, args):
    from .wechat_component_binding import ACTIVE, _cid
    base = {key: value for key, value in args.items() if key not in (GENERATION, LEGACY)}
    validate(base, SPECS[DISCONNECT])
    if LEGACY in args:
        if args[LEGACY] is not True or GENERATION in args:
            raise WCEError('PROJECT_ACCOUNT_MISMATCH')
        return remove_legacy(binding.registry, base)
    generation = args.get(GENERATION)
    if GENERATION in args and (type(generation) is not int or not 0 < generation < 2**53):
        raise WCEError('PROJECT_ACCOUNT_MISMATCH')
    appid = base['account_id']
    cid = base['connection_id']
    revision = base['binding_revision']

    with binding._lock:
        container(binding.registry.parent, binding.root.name)
        with locked(binding.root / 'workspace-flow.lock'):
            flow = binding._load_flow()
            if (flow and flow['state'] in ACTIVE | {'START_RECOVERY_REQUIRED'}
                    and flow.get('expected_authorizer_appid') in (None, appid)):
                raise WCEError('WECHAT_AUTHORIZATION_IN_PROGRESS')
            records = binding._removals()
            saved = records.get(appid)
            cache = binding._cache(include_removed=True)
            grant = next((row for row in (cache or {}).get('rows', []) if row['appid'] == appid), None)
            rows = _direct_rows(inner, appid, cid)
            active = [row for row in rows if row.get('state') != 'DISCONNECTED']
            if len(active) > 1:
                raise WCEError('PROJECT_ACCOUNT_MISMATCH')
            direct = active[0] if active else None
            if direct and (direct['connection_id'] != cid or direct.get('binding_revision') != revision):
                raise WCEError('PROJECT_ACCOUNT_MISMATCH')

            # A new direct binding can reuse an old slot. Its revision must be
            # selected explicitly before its removal can replace the old record.
            matching = saved and saved['connection_id'] == cid and saved['revision'] == revision
            if saved and not matching and (saved['state'] == 'PENDING' or not direct):
                raise WCEError('PROJECT_ACCOUNT_MISMATCH')
            if matching:
                if generation is not None and saved['generation'] != generation:
                    raise WCEError('PROJECT_ACCOUNT_MISMATCH')
            else:
                visible = None if saved else grant
                expected_generation = visible['generation'] if visible else None
                if generation != expected_generation:
                    raise WCEError('PROJECT_ACCOUNT_MISMATCH')
                if not direct:
                    if not visible or cid != _cid(appid):
                        raise WCEError('PROJECT_ACCOUNT_MISMATCH')
                    expected = sha256(f"{cid}:{generation}:{visible['state']}".encode()).hexdigest()
                    if expected != revision:
                        raise WCEError('PROJECT_ACCOUNT_MISMATCH')
                saved = {'generation': grant['generation'] if grant else 0, 'connection_id': cid,
                         'revision': revision, 'state': 'PENDING', 'direct': bool(direct)}
                records[appid] = saved
                binding._write_removals(records)
            if direct:
                result = inner.call(DISCONNECT, base)
                if result.get('state') != 'DISCONNECTED' or result.get('connection_id') != cid:
                    raise WCEError('WECHAT_LOCAL_DISCONNECT_UNCONFIRMED')
            elif saved['state'] == 'PENDING' and saved['direct']:
                confirmed = any(row.get('connection_id') == cid and row['state'] == 'DISCONNECTED' for row in rows)
                if not confirmed:
                    raise WCEError('WECHAT_LOCAL_DISCONNECT_UNCONFIRMED')
            if saved['state'] != 'DISCONNECTED':
                saved['state'] = 'DISCONNECTED'
                binding._write_removals(records)
            return {'state': 'DISCONNECTED', 'connection_id': cid, 'remote_revocation': 'NOT_REQUESTED'}
