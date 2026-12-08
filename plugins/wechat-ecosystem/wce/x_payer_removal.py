"""Remove a current local developer registration, preserving its billing history."""
from contextlib import contextmanager
import errno
import re
import socket

from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_optional
from .x_api import CALLBACK
from .x_app_access import AppAccess
from .x_cost_policy import _refresh_path
from .x_phone_binding import LIVE, opaque
from .x_platform import fingerprint, require, valid_application_name, valid_client_id


PREFIX = 'phone-app-removal-'
NO_REMOVAL = '0' * 32


def _path(platform, route):
    require(type(route) is str and re.fullmatch(r'[a-f0-9]{64}', route), 'X_PHONE_ROUTE_INVALID')
    return platform.root / (PREFIX + route + '.json')


def record(platform, route):
    item = read_optional(_path(platform, route))
    if item is None:
        return None
    require(type(item) is dict and set(item) == {'request_id','revision','state','app'} and
            opaque(item['request_id']) and opaque(item['revision']) and
            item['state'] in ('REMOVING','CREDENTIAL_REMOVED','REMOVED'), 'X_PAYER_REMOVAL_INVALID')
    app = item['app']
    require(type(app) is dict and set(app) == {'client_id','name','payer','purpose'} and
            valid_client_id(app['client_id']) and all(valid_application_name(app[k]) for k in ('name','payer','purpose')) and
            fingerprint(['x-phone-app',app['client_id']]) == route, 'X_PAYER_REMOVAL_INVALID')
    return item


def revision(platform, route):
    item = record(platform, route)
    return item['request_id'] if item else NO_REMOVAL


def require_available(platform, route):
    item = record(platform, route)
    require(not item or item['state'] == 'REMOVED', 'X_PAYER_REMOVAL_PENDING')


def records(platform):
    if not platform.root.exists():
        return {}
    return {path.stem[len(PREFIX):]: record(platform, path.stem[len(PREFIX):])
            for path in platform.root.glob(PREFIX + '*.json')
            if re.fullmatch(PREFIX+r'[a-f0-9]{64}\.json', path.name)}


def status(platform, payer, payer_route, request_id):
    item = record(platform, payer_route)
    if not item or item['request_id'] != request_id or item['app']['payer'] != payer:
        return {'state':'NOT_STARTED'}
    state = 'REMOVED' if item['state'] == 'REMOVED' else 'REMOVAL_PENDING'
    return {'state':state,'payer':payer,'payer_route':payer_route,'request_id':request_id,
            'removal_revision':item['revision']}


@contextmanager
def _without_active_authorization(platform):
    flow = platform.flow
    require(not flow or flow.snapshot()['state'] not in ('AWAITING_AUTHORIZATION','EXCHANGING'),
            'X_AUTHORIZATION_IN_PROGRESS')
    pointer = read_optional(platform.root/'phone-latest.json')
    if pointer is not None:
        phone = platform.phone_bindings
        row = phone._state(pointer['request_id'])
        require(row['state'] not in ('CLAIMING','CHECKING_PROFILE') and
                (row['state'] not in LIVE or row['deadline'] <= platform.clock()),
                'X_PHONE_AUTHORIZATION_IN_PROGRESS')
    # The official desktop callback is exclusive across MCP processes.
    from urllib.parse import urlsplit
    callback = urlsplit(CALLBACK)
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        try:
            listener.bind((callback.hostname,callback.port))
            listener.listen(1)
        except OSError as error:
            raise WCEError('X_AUTHORIZATION_IN_PROGRESS' if error.errno == errno.EADDRINUSE
                           else 'X_PAYER_REMOVAL_GUARD_UNAVAILABLE') from None
        yield


def remove(platform, payer, payer_route, request_id, removal_revision):
    require(opaque(request_id) and request_id != NO_REMOVAL and opaque(removal_revision),
            'X_PAYER_REMOVAL_INVALID')
    phone = platform.phone_bindings
    root = platform.root
    platform._prepare()
    path = _path(platform, payer_route)
    refresh_path = _refresh_path(platform, payer)
    with locked(refresh_path.with_suffix('.lock'),nonblocking=True):
        app = phone.routes().get(payer_route)
        previous = record(platform, payer_route)
        if previous and previous['request_id'] == request_id and previous['state'] == 'REMOVED':
            require(previous['revision'] == removal_revision and previous['app']['payer'] == payer,
                    'X_PAYER_SELECTION_CHANGED')
            return status(platform,payer,payer_route,request_id)
        if app is None:
            app = previous['app'] if previous and previous['request_id'] == request_id else None
        require(app and app['payer'] == payer, 'X_PAYER_SELECTION_CHANGED')
        cache_lock = root / ('app-balance-' + AppAccess.scope(app) + '.lock')
        with locked(cache_lock,nonblocking=True), locked(root/'phone-flow.lock'), locked(root/'connection.lock'):
            previous = record(platform,payer_route)
            same_request = previous and previous['request_id'] == request_id
            if same_request:
                require(previous['revision'] == removal_revision and previous['app'] == app,
                        'X_PAYER_SELECTION_CHANGED')
                if previous['state'] == 'REMOVED':
                    return status(platform,payer,payer_route,request_id)
            else:
                require_available(platform,payer_route)
                require(revision(platform,payer_route) == removal_revision,'X_PAYER_SELECTION_CHANGED')
            routes = phone.routes()
            if payer_route not in routes and same_request and previous['state'] == 'CREDENTIAL_REMOVED':
                atomic_write(path,previous|{'state':'REMOVED'})
                return status(platform,payer,payer_route,request_id)
            require(phone.current_payer(routes) == payer and routes.get(payer_route) == app and
                    [key for key,row in routes.items() if row['payer']==payer] == [payer_route],
                    'X_PAYER_SELECTION_CHANGED')
            with _without_active_authorization(platform):
                item = previous if same_request else {
                    'request_id':request_id,'revision':removal_revision,'state':'REMOVING','app':app}
                if item['state'] == 'REMOVING':
                    atomic_write(path,item)
                    platform.app_access.remove(app)
                    item = item|{'state':'CREDENTIAL_REMOVED'}
                    atomic_write(path,item)
                settings = read_optional(refresh_path)
                if settings is not None:
                    atomic_write(refresh_path,settings|{'enabled':False,'connection_id':None})
                # Retain an unmatched selection so another payer is not chosen.
                atomic_write(root/'phone-current-payer.json',{'payer':payer})
                atomic_write(root/'phone-current-explicit-app.json',{'route_id':'0'*64})
                atomic_write(root/'phone-routes.json',{key:row for key,row in routes.items() if key!=payer_route})
                atomic_write(path,item|{'state':'REMOVED'})
    return status(platform,payer,payer_route,request_id)
