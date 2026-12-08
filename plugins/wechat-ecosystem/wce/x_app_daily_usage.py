"""The current developer App's UTC Post-read counts, independent of Credits."""
from datetime import date, datetime, timedelta, timezone
import os
import re
from secrets import token_hex

from . import x_spending
from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, path_check, read_optional
from .x_cost_policy import _receipt_path
from .x_discovery import require
from .x_payer_removal import revision

PATH = '/2/usage/tweets'
QUERY = {'days': x_spending.APP_USAGE_DAYS, 'usage.fields': x_spending.APP_USAGE_FIELDS}
MAX_SAMPLE = 262144
PROVIDER_ID = re.compile(r'[0-9]{1,30}')
COUNT = re.compile(r'[0-9]{1,30}')
UTC_DATE = re.compile(r'([0-9]{4}-[0-9]{2}-[0-9]{2})T00:00:00(?:\.0+)?Z')
INVALID = 'X_DAILY_USAGE_INVALID'


def _current(platform, payer_route, removal_revision):
    route, app = platform._desktop_payer_app(explicit=True)
    require(route == payer_route and revision(platform, route) == removal_revision, 'X_APP_BINDING_CHANGED')
    return app


def _credential_marker(platform, scope):
    return platform.root / ('app-daily-usage-credential-' + scope + '.json')


def invalidate_for_credential_save(platform, scope):
    # Advance before writing Keychain so an unconfirmed write cannot expose
    # counts from the previous credential. This stores no token-derived data.
    if os.path.lexists(_cache(platform, scope).with_suffix('.lock')):
        atomic_write(_credential_marker(platform, scope), {'generation':token_hex(16)})


def _credential_generation(platform, scope):
    marker = read_optional(_credential_marker(platform, scope))
    if marker is None:
        return None
    require(type(marker) is dict and type(marker.get('generation')) is str
            and re.fullmatch(r'[0-9a-f]{32}', marker['generation']), INVALID)
    return marker['generation']


def _cache(platform, scope):
    return platform.root / ('app-daily-usage-' + scope + '.json')


def _utc_day(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).date()


def _next_midnight(timestamp):
    return datetime.combine(_utc_day(timestamp) + timedelta(days=1), datetime.min.time(), timezone.utc).timestamp()


def _counts(rows, window):
    if rows is None:
        return None
    require(type(rows) is list and len(rows) <= len(window), INVALID)
    result = {}
    for row in rows:
        match = UTC_DATE.fullmatch(row['date']) if (type(row) is dict and type(row.get('date')) is str) else None
        count = row.get('usage') if match else None
        require(match and match[1] in window and match[1] not in result
                and (count is None or type(count) is str and COUNT.fullmatch(count)), INVALID)
        result[match[1]] = str(int(count)) if count is not None else None
    return result


def _identifier(value):
    require(type(value) is str and PROVIDER_ID.fullmatch(value), INVALID)
    return value


def _aggregate(response, started, observed):
    data = response.get('data')
    require(type(data) is dict, INVALID)
    days = [_utc_day(started) - timedelta(days=remaining) for remaining in range(x_spending.APP_USAGE_DAYS, -1, -1)]
    if _utc_day(observed) > days[-1]:
        days.append(_utc_day(observed))
    window = {day.isoformat() for day in days}
    partial = bool(response.get('errors'))
    project = data.get('daily_project_usage')
    if project is not None:
        try:
            require(type(project) is dict, INVALID)
            project_id = _identifier(project.get('project_id', data.get('project_id')))
            require(data.get('project_id', project_id) == project_id, INVALID)
            project = _counts(project.get('usage'), window)
        except WCEError:
            project = None
    app_groups = data.get('daily_client_app_usage')
    apps, skipped = None, 0
    if type(app_groups) is list:
        by_app, seen = {}, set()
        for app in app_groups:
            try:
                require(type(app) is dict, INVALID)
                identity = _identifier(app.get('client_app_id'))
                if identity in seen:
                    if identity in by_app:
                        by_app.pop(identity)
                        skipped += 1
                    raise WCEError(INVALID)
                seen.add(identity)
                by_app[identity] = _counts(app.get('usage'), window)
            except WCEError:
                skipped += 1
        apps = [counts for _, counts in sorted(by_app.items())]
    require(project is not None or apps is not None, INVALID)
    series = [project, *(apps or [])]
    covered = sorted({key for values in series for key in (values or {})})
    has_counts = any(any(value is not None for value in (values or {}).values()) for values in series)
    partial = (partial or skipped or project is None or apps is None
               or any(app is None for app in apps or []) or bool(covered) and not has_counts)
    return {
        'state': 'PARTIAL' if partial else 'OBSERVED' if has_counts else 'EMPTY',
        'observed_at': observed,
        'expires_at': _next_midnight(observed),
        'first_day_utc': covered[0] if covered else None,
        'last_day_utc': covered[-1] if covered else None,
        'skipped_app_groups': skipped,
        'project': project,
        'apps': apps,
    }


def snapshot(platform, payer_route, removal_revision):
    with locked(platform.root / 'connection.lock', shared=True, existing=True, readonly=True):
        app = _current(platform, payer_route, removal_revision)
        scope = platform.app_access.scope(app)
        envelope = read_optional(_cache(platform, scope), MAX_SAMPLE)
        generation = _credential_generation(platform, scope)
    if envelope is None:
        return {'state': 'NOT_READ'}
    require(type(envelope) is dict, INVALID)
    if (envelope.get('generation'), envelope.get('removal_revision')) != (generation, removal_revision):
        return {'state': 'NOT_READ'}
    # Validate the locally persisted view and return only the agreed projection.
    try:
        saved = envelope['sample']
        observed, expires = (saved[key] for key in ('observed_at', 'expires_at'))
        require(type(observed) in (int, float) and type(expires) in (int, float)
                and expires == _next_midnight(observed), INVALID)
        first, last = (saved[key] for key in ('first_day_utc', 'last_day_utc'))
        window = set()
        if first is not None or last is not None:
            first, last = date.fromisoformat(first),date.fromisoformat(last)
            require(first <= last <= _utc_day(observed) and (last-first).days <= 8, INVALID)
            window = {(first + timedelta(days=n)).isoformat() for n in range((last-first).days+1)}
        def projection(series):
            if series is None:
                return None
            require(type(series) is dict and all(day in window and
                    (count is None or type(count) is str and COUNT.fullmatch(count))
                    for day, count in series.items()), INVALID)
            return series
        apps = saved['apps']
        require(apps is None or type(apps) is list, INVALID)
        require(saved['state'] in ('OBSERVED', 'PARTIAL', 'EMPTY'), INVALID)
        skipped = saved['skipped_app_groups']
        require(type(skipped) is int and skipped >= 0, INVALID)
        return {key: saved[key] for key in ('state','first_day_utc','last_day_utc','observed_at','expires_at')} | {
            'project': projection(saved['project']),
            'apps': None if apps is None else [projection(app) for app in apps],
            'skipped_app_groups': skipped,
            'open_day_utc': _utc_day(observed).isoformat(),
            'stale': platform.clock() >= expires,
        }
    except (KeyError, ValueError, TypeError, OverflowError):
        raise WCEError(INVALID) from None


def refresh(platform, payer_route, removal_revision, request_id):
    with locked(platform.root / 'connection.lock', shared=True, existing=True, readonly=True):
        scope = platform.app_access.scope(_current(platform, payer_route, removal_revision))
    path = _cache(platform, scope)
    selection = platform.root / 'phone-current-explicit-app.json'
    with locked(path.with_suffix('.lock'), nonblocking=True):
        with locked(platform.root / 'connection.lock', shared=True, existing=True, readonly=True):
            app = _current(platform, payer_route, removal_revision)
            generation = _credential_generation(platform, scope)
            receipt = _receipt_path(platform, {'credential_scope':scope}, 'daily-usage', request_id)
            owner = {'generation':generation,'removal_revision':removal_revision}
            previous = read_optional(receipt)
            if previous is not None:
                require(previous.get('owner') == owner, 'X_APP_BINDING_CHANGED')
                return previous['outcome']
            selection_witness = path_check(selection)
            started = platform.clock()
            token = platform.app_access.token(app)
            atomic_write(receipt, {'owner':owner,'outcome':{'state':'RESULT_UNKNOWN'}})
        try:
            with x_spending.request(platform.api, 'app_daily_usage', QUERY):
                raw = platform.api.request('GET', PATH, token=token, query=QUERY, operations_read=True)
            observed = platform.clock()
            result = _aggregate(raw, started, observed)
            with locked(platform.root / 'connection.lock', shared=True, existing=True, readonly=True):
                _current(platform, payer_route, removal_revision)
                require(selection_witness == path_check(selection) and
                        generation == _credential_generation(platform, scope), 'X_APP_BINDING_CHANGED')
                atomic_write(path, {'removal_revision':removal_revision,'generation':generation,'sample':result},
                             maximum=MAX_SAMPLE)
            outcome = {'state': 'SAVED'}
        except WCEError as error:
            outcome = {'state':'FAILED','code':error.code}
        atomic_write(receipt, {'owner':owner,'outcome':outcome})
        return outcome
