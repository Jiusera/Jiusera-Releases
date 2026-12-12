"""Explicit account-scoped X identities and private OAuth credentials."""
from copy import deepcopy
from contextlib import nullcontext
from datetime import datetime, timezone
from hashlib import sha256
import json
import html
from heapq import nlargest
import math
import os
from pathlib import Path
import re
import secrets
import time

from .bounded_file import FileSource
from .contracts import Secret, WCEError
from .own_account_metadata import read_metadata
from .own_bootstrap_security import path_check
from .own_connection_policy import atomic_write, locked, read_optional, registry_path
from .own_connection_registry import mkdir
from .x_api import CALLBACK, RELATION_SCOPES, SCOPES, XHTTP, XPostForbidden, XResponseUnknown, identifier, oauth_scope_name
from .x_operations import OPTIONAL_READ_SCOPES
from .x_application import CLIENT_ID
from . import x_spending
from .x_cost_policy import post_choice, require_cost
from .x_oauth import AuthorizationAccountMismatch, OAuthFlow, OAuthIdentityError, OAuthTokenValidationError, oauth_diagnostic
from .x_discovery import (DISCOVERY_TYPES, home_feed, post_data, post_display_media, post_page_read, references, reply_matches, require,
                          search_options, single_post_read)


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def valid_client_id(value):
    return type(value) is str and re.fullmatch(r'[A-Za-z0-9._~+/=-]{1,4096}', value) is not None


def valid_application_name(value):
    return type(value) is str and 1 <= len(value) <= 80 and value.isprintable() and value == value.strip()


def valid_scopes(scopes):
    if type(scopes) is not list or any(type(scope) is not str for scope in scopes):
        return False
    optional = tuple(scope for scope in OPTIONAL_READ_SCOPES if scope in scopes)
    base = RELATION_SCOPES if 'follows.write' in scopes else SCOPES + (('follows.read',) if 'follows.read' in scopes else ())
    return scopes == list(base + optional)


def credential(value, old_refresh=None, *, scopes=SCOPES):
    if type(value) is not dict:
        raise OAuthTokenValidationError('X_AUTHORIZATION_SCOPES_INVALID','TOKEN_FORMAT_INVALID')
    token_type = value.get('token_type')
    scope = value.get('scope', ' '.join(scopes) if old_refresh else '')
    if (type(token_type) is not str or token_type.lower() != 'bearer'
            or type(value.get('access_token')) is not str or not value['access_token']
            or type(scope) is not str):
        raise OAuthTokenValidationError('X_AUTHORIZATION_SCOPES_INVALID','TOKEN_FORMAT_INVALID')
    expected = set(map(oauth_scope_name, scopes))
    granted = set(map(oauth_scope_name, scope.split()))
    if missing := expected - granted:
        raise OAuthTokenValidationError('X_AUTHORIZATION_SCOPES_INVALID','SCOPES_MISSING',missing_scopes=missing)
    if granted != expected:
        raise OAuthTokenValidationError('X_AUTHORIZATION_SCOPES_INVALID','SCOPES_UNEXPECTED')
    refresh = value.get('refresh_token', old_refresh)
    if type(refresh) is not str or not refresh:
        raise OAuthTokenValidationError('X_OFFLINE_ACCESS_MISSING','OFFLINE_TOKEN_MISSING')
    return Secret(json.dumps({'access_token': value['access_token'], 'refresh_token': refresh}, separators=(',', ':')))


def _credential_expiry(value, now):
    seconds = value.get('expires_in')
    if type(seconds) is not int or seconds <= 0:
        raise OAuthTokenValidationError('X_CREDENTIAL_EXPIRY_INVALID','TOKEN_FORMAT_INVALID')
    try:
        expiry = now + float(seconds)
    except OverflowError:
        raise OAuthTokenValidationError('X_CREDENTIAL_EXPIRY_INVALID','TOKEN_FORMAT_INVALID') from None
    if not math.isfinite(expiry) or expiry <= now:
        raise OAuthTokenValidationError('X_CREDENTIAL_EXPIRY_INVALID','TOKEN_FORMAT_INVALID')
    return expiry


def _stored_tokens(stored):
    try:
        tokens = json.loads(stored.reveal_for_adapter())
    except (TypeError, ValueError, RecursionError):
        raise WCEError('X_STORED_CREDENTIAL_INVALID') from None
    if type(tokens) is not dict or any(
            type(tokens.get(key)) is not str or not tokens[key] for key in ('access_token', 'refresh_token')):
        raise WCEError('X_STORED_CREDENTIAL_INVALID')
    return tokens


_BOUND_DISPLAY = frozenset(('BOUND', 'REFRESHING', 'REFRESH_UNKNOWN'))
_BOUND_LOCAL = _BOUND_DISPLAY | {'AUTHORIZATION_INVALID'}

class XPlatform:
    def __init__(self, *, root=None, api=None, keychain=None, flow_factory=OAuthFlow, clock=time.time):
        self.root = Path(root) if root is not None else registry_path().parent / 'x-platform'
        self.api = api or XHTTP()
        self._keychain = keychain
        self._app_access = None
        self._phone_bindings = None
        self.flow_factory, self.clock = flow_factory, clock
        self.flow = None
        self.flow_handle = None
        self.desktop_add_request = None
        self.desktop_add_target = None
        self.schedules = None
        # .141 reads the whole registry strictly and predates a read-only
        # follows grant. Keep new grants paused while .141 is the rollback.
        self.follower_scope_write_available = False

    @property
    def keychain(self):
        if self._keychain is None:
            from .x_keychain import XKeychain
            self._keychain = XKeychain()
        return self._keychain

    @property
    def app_access(self):
        if self._app_access is None:
            from .x_app_access import AppAccess
            self._app_access = AppAccess(self)
        return self._app_access

    @staticmethod
    def activity_keychain():
        from .x_activity import ActivityKeychain
        return ActivityKeychain()

    @property
    def phone_bindings(self):
        if self._phone_bindings is None:
            from .x_phone_binding import PhoneBindings
            self._phone_bindings = PhoneBindings(self)
        return self._phone_bindings

    def _prepare(self):
        if not os.path.lexists(self.root):
            path_check(self.root.parent, True)
            mkdir(self.root.parent, self.root.name)
        path_check(self.root, True)

    def _load(self):
        empty={'schema':2,'client_id':CLIENT_ID,'connections':{}}
        if not os.path.lexists(self.root):return empty
        path_check(self.root,True)
        value=read_metadata(self.root/'connection.json')
        if value is None:return empty
        if type(value)is not dict:raise WCEError('X_CONNECTION_INVALID')
        # Read-only normalization: installing/listing never rewrites old state.
        if value.get('schema')==1 and set(value)=={'schema','client_id','connection'}:
            c=value['connection']
            if c is not None and (type(c)is not dict or type(c.get('connection_id'))is not str):raise WCEError('X_CONNECTION_INVALID')
            value={'schema':2,'client_id':value['client_id'],'connections':{} if c is None else {c['connection_id']:c}}
        fields = {'schema','client_id','connections'}
        if value.get('schema') == 3:
            fields.add('retired')
        if set(value) != fields or value['schema'] not in {2, 3} or type(value['connections']) is not dict:
            raise WCEError('X_CONNECTION_INVALID')
        if value['client_id'] != '' and not valid_client_id(value['client_id']):
            raise WCEError('X_CLIENT_ID_INVALID')
        def check(cid, c):
            base = {'connection_id','profile','scope','expires_at','state','credential_scope'}
            if type(c) is not dict or set(c) - {'removal_marker','binding_revision','payer_route'} not in (base, base | {'client_id', 'application_name'}) or type(c['profile']) is not dict:
                raise WCEError('X_CONNECTION_INVALID')
            if 'binding_revision' in c and (type(c['binding_revision']) is not str
                                            or re.fullmatch('[a-f0-9]{64}',c['binding_revision']) is None):
                raise WCEError('X_CONNECTION_INVALID')
            if 'removal_marker' in c and (type(c['removal_marker']) is not str
                                          or re.fullmatch('[a-f0-9]{32}', c['removal_marker']) is None):
                raise WCEError('X_CONNECTION_INVALID')
            if 'client_id' in c and (value['schema'] != 3 or not valid_client_id(c['client_id'])
                                     or c['client_id'] == CLIENT_ID and 'payer_route' not in c
                                     or not valid_application_name(c['application_name'])):
                raise WCEError('X_CONNECTION_INVALID')
            if 'payer_route' in c and ('client_id' not in c
                                       or c['payer_route']!=fingerprint(['x-phone-app',c['client_id']])):
                raise WCEError('X_CONNECTION_INVALID')
            user=identifier(c['profile'].get('id'))
            scope=fingerprint(['x',c.get('client_id', value['client_id']),user])
            if cid!='x-'+user or c['connection_id']!=cid or c['credential_scope']!=scope or not valid_scopes(c['scope']):
                raise WCEError('X_CONNECTION_INVALID')
        for cid, c in value['connections'].items():
            check(cid, c)
        retired = value.get('retired', {})
        if type(retired) is not dict or not retired.keys() <= value['connections'].keys():
            raise WCEError('X_CONNECTION_INVALID')
        for cid, grants in retired.items():
            if type(grants) is not dict:
                raise WCEError('X_CONNECTION_INVALID')
            for scope, grant in grants.items():
                check(cid, grant)
                if scope != grant['credential_scope'] or scope == value['connections'][cid]['credential_scope']:
                    raise WCEError('X_CONNECTION_INVALID')
        return value

    def _save(self,value):
        # Called only under the existing connection lock. Preserve the complete old
        # metadata before the first necessary write; never change Keychain scope.
        path=self.root/'connection.json'
        old=read_metadata(path)
        if type(old)is dict and old.get('schema')==1:
            backup=self.root/'connection.schema1.before-multi.json'
            if not os.path.lexists(backup):atomic_write(backup,old,maximum=None)
        if type(old) is dict and old.get('schema') in {1, 2} and value['schema'] == 3:
            backup = self.root / 'connection.before-applications.json'
            if not os.path.lexists(backup):
                atomic_write(backup, old, maximum=None)
        atomic_write(path,value,maximum=None)

    def overview(self):
        try:
            rows=[]
            now=self.clock()
            snapshot=self._load()
            for c in snapshot['connections'].values():
                if c['state']=='REFRESHING':
                    refresh_active=False
                    try:
                        with locked(self._refresh_lock(c),nonblocking=True,shared=True,existing=True,readonly=True):
                            c=self._load()['connections'].get(c['connection_id'],c)
                    except FileNotFoundError:
                        pass
                    except WCEError as error:
                        if error.code!='CONNECTION_BUSY':
                            raise
                        refresh_active=True
                profile=c['profile']
                expiry=c['expires_at']
                if c['state']=='REFRESHING':
                    authorization='REFRESHING' if refresh_active else 'REFRESH_UNKNOWN'
                elif c['state']=='REFRESH_UNKNOWN':
                    authorization='REFRESH_UNKNOWN'
                elif c['state']!='BOUND':
                    authorization='ACTION_REQUIRED'
                elif type(expiry) not in (int,float) or (type(expiry) is float and not math.isfinite(expiry)):
                    authorization='UNKNOWN'
                else:
                    authorization='REFRESH_DUE' if expiry<=now else 'RECORDED'
                refresh = (self.refresh_diagnostic(c) if authorization in ('REFRESH_UNKNOWN','ACTION_REQUIRED') else None)
                rows.append({'platform_id':'x','connection_id':c['connection_id'],'account_id':profile['id'],
                    'state':'BOUND_IDLE' if c['state'] in _BOUND_DISPLAY else
                            'DISCONNECTED' if c['state']=='DISCONNECTED' else 'ACTION_REQUIRED',
                    'presentation':{'display_name':profile['name'],'avatar':None},
                    'binding_revision':self._binding_revision(c),
                    'publication_spending':self._spending_view(c),'publication_payment':self.publication_payment(c),'username':profile['username'],'profile_image_url':profile.get('profile_image_url'),
                    **({k:profile[k] for k in ('followers_count','read_at') if k in profile}),
                    'authorization':{'scopes':list(c['scope']),'state':authorization,
                                     **({'diagnostic':refresh} if refresh else {})},
                    **({'billing':{'selection':c['credential_scope'],
                                  'application_key':fingerprint(['x-credits-app',c['client_id']])}}
                      if 'client_id' in c else {}),
                    'own_application': 'CONNECTED' if 'client_id' in c and c['state'] in ('BOUND','REFRESHING')
                    else 'NEEDS_AUTHORIZATION' if 'client_id' in c else 'UNCONFIGURED'})
            return rows
        except WCEError:
            return [{'platform_id':'x','connection_id':'x-unavailable','state':'ACTION_REQUIRED',
                     'presentation':{'display_name':'X 连接需要处理','avatar':None}}]

    @staticmethod
    def _binding_revision(connection):
        return connection.get('binding_revision', fingerprint(['binding',connection['credential_scope']]))

    def publication_payment(self, connection):
        route_id=connection.get('payer_route')
        configured=None
        if route_id:
            try:
                configured=self.phone_bindings.routes().get(route_id)
            except WCEError:
                pass
        return {'app':connection.get('application_name') or (configured or {}).get('name') or '既有共享 App',
                'payer':(configured or {}).get('payer')}

    def _spending_view(self, connection):
        enabled, basis = x_spending.preference(self, connection)
        return {'enabled': enabled, 'basis': basis}

    def publication_spending(self, cid, binding_revision, *, enabled=None, expected_enabled=None):
        with locked(self.root / 'connection.lock'):
            row = self._load()['connections'].get(cid)
            require(row is not None and row['state']!='DISCONNECTED', 'X_CONNECTION_NOT_FOUND')
            require(self._binding_revision(row)==binding_revision, 'X_BINDING_CHANGED')
            previous = self._spending_view(row)
            if enabled is not None:
                require(previous['enabled'] == expected_enabled or previous['enabled'] == enabled,
                        'X_PUBLICATION_SPEND_CHANGED')
                require(not enabled or 'tweet.write' in row['scope'], 'X_READ_PERMISSION_DENIED')
                x_spending.save(self, row, enabled)
            return {'connection_id':cid,'binding_revision':binding_revision,**self._spending_view(row)}

    def scheduled_attempt(self, cid, kind, attempt):
        if self.schedules is None:
            return False
        pattern = r'(x-scheduled-[a-f0-9]{32})-' + ('post' if kind == 'post' else 'media')
        match = re.fullmatch(pattern, attempt)
        if not match:
            return False
        state = self.schedules.read(cid)
        run = state.get('last_run') or {}
        return (run.get('run_id') == match[1] and run.get('state') == 'RUNNING'
                and run.get('post_attempt_id' if kind == 'post' else 'upload_attempt_id') == attempt
                and any(task['id'] == run.get('automation_id') and task['status'] == 'ACTIVE'
                        for task in state['tasks'])
                and (state.get('observed') or {}).get('binding_marker') == self.automation_binding(cid))

    def require_upload_publication(self, cid, attempt, authorized):
        if not authorized and not self.scheduled_attempt(cid, 'upload', attempt):
            raise WCEError(x_spending.BLOCKED)

    def disconnect(self, cid, account_id, binding_revision):
        with locked(self.root / 'connection.lock', nonblocking=True):
            value = self._load()
            connection = value['connections'].get(cid)
            if connection is None or connection['profile']['id'] != account_id:
                raise WCEError('X_CONNECTION_NOT_FOUND')
            if self._binding_revision(connection) != binding_revision:
                raise WCEError('X_CONNECTION_CHANGED')
            if connection['state'] != 'DISCONNECTED':
                from .x_activity import activity_lock, requires_stop
                with locked(activity_lock(self,connection),nonblocking=True):
                    require(not requires_stop(self,connection),'X_ACTIVITY_DISABLE_REQUIRED')
                    connection['state'] = 'DISCONNECTED'
                    connection['removal_marker'] = secrets.token_hex(16)
                    for grant in value.get('retired', {}).get(cid, {}).values():
                        grant['state'] = 'DISCONNECTED'
                    self._save(value)
        return {'connection_id': cid, 'state': 'DISCONNECTED', 'remote_revocation': 'NOT_REQUESTED'}

    def automation_binding(self, cid):
        return self._connection(cid).get('removal_marker')

    def settings(self,authorization_handle=None):
        value=self._load()
        authorization=self.flow.snapshot() if self.flow and authorization_handle==self.flow_handle else {'state':'NOT_STARTED','result':None}
        connections = []
        for c in value['connections'].values():
            client = c.get('client_id', value['client_id'])
            connections.append({'connection_id': c['connection_id'], 'profile': deepcopy(c['profile']),
                'state': c['state'], 'application': {'mode': 'OWN_APP' if 'client_id' in c else 'LEGACY_APP',
                    'name': c.get('application_name'), 'client_id_suffix': client[-6:],
                    'selection': c['credential_scope']}})
        return {'callback_uri':CALLBACK,'required_scopes':list(SCOPES),
                'connections':connections,'authorization':authorization}

    def configure(self, client_id):
        if not valid_client_id(client_id):
            raise WCEError('X_CLIENT_ID_INVALID')
        self._prepare()
        if self.flow and self.flow.snapshot()['state'] in {'AWAITING_AUTHORIZATION', 'EXCHANGING'}:
            raise WCEError('X_AUTHORIZATION_IN_PROGRESS')
        with locked(self.root / 'connection.lock'):
            value = self._load()
            if value['connections'] and value['client_id'] != client_id:
                raise WCEError('X_APPLICATION_ALREADY_BOUND')
            value['client_id'] = client_id
            self._save(value)
        return {'state': 'X_APPLICATION_CONFIGURED', 'callback_uri': CALLBACK}

    def _saved_application(self, cid):
        if cid is not None and not re.fullmatch(r'x-[0-9]{1,19}', cid):
            raise WCEError('X_CONNECTION_NOT_FOUND')
        if cid is not None and cid not in self._load()['connections']:
            raise WCEError('X_CONNECTION_NOT_FOUND')
        path = self.root / ('application-draft-' + (cid or 'new') + '.json')
        draft = read_metadata(path) if self.root.exists() else None
        if draft is not None and (
            type(draft) is not dict or set(draft) != {'application_name', 'client_id', 'expected_user_id'}
            or not valid_application_name(draft['application_name']) or not valid_client_id(draft['client_id'])
            or draft['client_id'] == CLIENT_ID
            or (draft['expected_user_id'] is not None
                and (type(draft['expected_user_id']) is not str
                     or not re.fullmatch(r'[0-9]{1,19}', draft['expected_user_id'])
                     or (cid is not None and cid != 'x-' + draft['expected_user_id'])))
        ):
            raise WCEError('X_APPLICATION_DRAFT_INVALID')
        return path, draft

    def application_draft(self, cid=None):
        _, draft = self._saved_application(cid)
        return {'draft': draft, 'revision': fingerprint(draft) if draft else None}

    def save_application_draft(self, application_name, client_id, cid=None, expected_user_id=None):
        if not valid_application_name(application_name):
            raise WCEError('X_APPLICATION_NAME_INVALID')
        if not valid_client_id(client_id) or client_id == CLIENT_ID:
            raise WCEError('X_OWN_CLIENT_ID_REQUIRED')
        if expected_user_id is not None:
            identifier(expected_user_id)
            if cid is not None and cid != 'x-' + expected_user_id:
                raise WCEError('X_AUTHORIZATION_ACCOUNT_MISMATCH')
        self._prepare()
        with locked(self.root / 'connection.lock'):
            path, _ = self._saved_application(cid)
            draft = {'application_name': application_name, 'client_id': client_id, 'expected_user_id': expected_user_id}
            atomic_write(path, draft)
            result = self.application_draft(cid)
            if result['draft'] != draft:
                raise WCEError('X_APPLICATION_SAVE_UNCONFIRMED')
            return result

    def authorize_saved_application(self, revision, cid=None):
        saved = self.application_draft(cid)
        if not saved['draft'] or saved['revision'] != revision:
            raise WCEError('X_APPLICATION_DRAFT_CHANGED')
        return self.begin(cid, **saved['draft'])

    def _desktop_payer_app(self, *, explicit=False):
        from .x_payer_removal import require_available
        phone = self.phone_bindings
        routes = phone.routes()
        require(routes, 'X_DESKTOP_APP_REQUIRED')
        payer = phone.current_payer(routes)
        require(payer is not None, 'X_PAYER_SELECTION_REQUIRED')
        assigned = [(key, row) for key, row in routes.items() if row['payer'] == payer]
        require(len(assigned) == 1, 'X_DESKTOP_APP_AMBIGUOUS')
        route_id, route = assigned[0]
        require_available(self,route_id)
        require(route['client_id'] != CLIENT_ID, 'X_OWN_CLIENT_ID_REQUIRED')
        if explicit:
            require(phone.app_explicitly_selected(route_id), 'X_PAYER_SELECTION_REQUIRED')
        return route_id, route

    def _desktop_add_assignment(self):
        route_id, route = self._desktop_payer_app()
        draft = self.application_draft()['draft']
        if draft and draft['client_id'] != route['client_id']:
            require(self.phone_bindings.app_explicitly_selected(route_id), 'X_DESKTOP_APP_DRAFT_CONFLICT')
            draft = None
        return route_id, route, draft

    def desktop_payer_target(self, connection_id, binding_revision):
        with locked(self.root / 'connection.lock'):
            value = self._load()
            account = self._connection(connection_id, value, binding_revision=binding_revision, local=True)
            route_id, route = self._desktop_payer_app()
            return {'connection_id':connection_id, 'binding_revision':binding_revision,
                    'route_id':route_id, 'payer':route['payer'], 'application':route['name'],
                    'username':account['profile']['username'],
                    'switch_application':account.get('client_id',value['client_id']) != route['client_id']}

    def user_authorization(self, request_id, *, resume=False, connection_id=None, binding_revision=None):
        from .x_phone_binding import opaque
        require(opaque(request_id) and ((connection_id is None)==(binding_revision is None)),
                'X_BINDING_CHANGED')
        phone = self.phone_bindings
        with phone.lock:
            row = read_optional(phone.path(request_id))
            if row is not None:
                intent = row['intent']
                require(intent.get('current_app_only') is True
                        and (intent['connection_id'],intent['binding_revision'])==(connection_id,binding_revision),
                        'X_AUTHORIZATION_SESSION_MISMATCH')
                return phone.status(request_id) | {'transport':'phone'}
            if self.desktop_add_request == request_id:
                target = self.desktop_add_target
                require(len(target)==4 and target[:2]==(connection_id,binding_revision),
                        'X_AUTHORIZATION_SESSION_MISMATCH')
                return self.desktop_add(request_id,consent=True,resume=True,connection_id=connection_id,
                                        binding_revision=binding_revision,route_id=target[2],
                                        user_route=target[3]) | {'transport':'desktop'}
        require(not resume, 'X_DESKTOP_SESSION_UNAVAILABLE')
        route_id, _ = self._desktop_payer_app(explicit=True)
        return self.desktop_add(request_id,consent=True,connection_id=connection_id,
                                binding_revision=binding_revision,route_id=route_id if connection_id is not None else None,
                                user_route=route_id) | {'transport':'desktop'}

    def cancel_user_authorization(self, request_id):
        phone = self.phone_bindings
        with phone.lock:
            row = read_optional(phone.path(request_id))
            if row is not None:
                require(row['intent'].get('current_app_only') is True,'X_AUTHORIZATION_SESSION_MISMATCH')
                return phone.cancel(request_id) | {'transport':'phone'}
            require(self.desktop_add_request==request_id and len(self.desktop_add_target)==4,
                    'X_DESKTOP_SESSION_UNAVAILABLE')
            return self.cancel_desktop_add(request_id) | {'transport':'desktop'}

    def authorize_original(self, connection_id, binding_revision, kind, attempt_id):
        with locked(self.root / 'connection.lock'):
            state = self._load()
            account = self._connection(connection_id,state,binding_revision=binding_revision,local=True)
            self._native_attempt_owner(state,connection_id,kind,attempt_id)
            _, receipt = self._receipt(connection_id,kind,attempt_id)
            if receipt is None:
                # A refresh can stop publication after the intent was saved
                # but before the first upload or post receipt exists.
                require(kind=='post' and account['state'] in ('REFRESH_UNKNOWN','REFRESHING','AUTHORIZATION_INVALID'),
                        'X_RECEIPT_NOT_FOUND')
                intent = self._publication_intent(attempt_id)
                require(type(intent) is dict and re.fullmatch(r'[a-f0-9]{64}',str(intent.get('fingerprint',''))),
                        'X_RECEIPT_NOT_FOUND')
                require(intent.get('connection_id')==connection_id,'X_ORIGINAL_ACCOUNT_MISMATCH')
                require(intent.get('binding_revision')==binding_revision,'X_BINDING_CHANGED')
                original = account['credential_scope']
            else:
                original = self._receipt_scope(state,connection_id,receipt)
            require(original==account['credential_scope'],'X_ORIGINAL_APPLICATION_UNAVAILABLE')
        return self.begin(connection_id,original_binding=(binding_revision,original))

    def desktop_add(self, request_id, *, consent, resume=False, connection_id=None, binding_revision=None,
                    route_id=None, user_route=None):
        from .x_phone_binding import LIVE, opaque
        require(consent is True and opaque(request_id), 'X_PHONE_CONSENT_REQUIRED')
        target = (connection_id,binding_revision,route_id)
        require(all(target) or not any(target), 'X_BINDING_CHANGED')
        if user_route is not None:
            target += (user_route,)
        self._prepare()
        phone = self.phone_bindings
        with phone.lock, locked(self.root / 'phone-flow.lock'):
            if self.flow and self.desktop_add_request == request_id:
                require(self.desktop_add_target==target, 'X_AUTHORIZATION_SESSION_MISMATCH')
                with self.flow.lock:
                    result = self.flow.snapshot()
                    if result['state'] == 'AWAITING_AUTHORIZATION':
                        result['authorization_url'] = self.flow.authorization_url()
                        if connection_id is not None:
                            result['authorization_handle'] = self.flow_handle
                    return result
            require(not resume, 'X_DESKTOP_SESSION_UNAVAILABLE')
            require(phone.recent()['state'] not in LIVE | {'SESSION_ON_ORIGINAL_PROCESS'},
                    'X_PHONE_AUTHORIZATION_IN_PROGRESS')
            with locked(self.root / 'connection.lock'):
                value = self._load()
                switching = False
                if connection_id is not None:
                    original = self._connection(connection_id,value,binding_revision=binding_revision,local=True)
                    selected_route, route = self._desktop_payer_app(explicit=user_route is not None)
                    require(route_id==selected_route, 'X_PAYER_SELECTION_CHANGED')
                    require_cost(self,original,'legacy_identity')
                    assignment = (selected_route,route,None)
                    switching = original.get('client_id',value['client_id']) != route['client_id']
                    scopes = SCOPES if switching else tuple(original['scope'])
                    expected_user = original['profile']['id']
                else:
                    assignment = (self._desktop_add_assignment() if user_route is None
                                  else (*self._desktop_payer_app(explicit=True),None))
                    selected_route, route, draft = assignment
                    scopes = SCOPES
                    expected_user = (draft or {}).get('expected_user_id')
                if user_route is not None:
                    require(selected_route==user_route,'X_PAYER_SELECTION_CHANGED')
                marks = {cid: c['removal_marker'] for cid, c in value['connections'].items()
                         if 'removal_marker' in c}
            def finish(client, tokens, guard=nullcontext):
                require(self.desktop_add_request == request_id and self.flow.snapshot()['state'] == 'EXCHANGING',
                        'X_AUTHORIZATION_CANCELLED_OR_EXPIRED')
                return self._finish(client, tokens, guard, application_name=route['name'],
                                    expected_connection_id=connection_id, expected_user_id=expected_user,
                                    expected_binding=binding_revision, switch_application=switching,
                                    removal_markers=marks, payer_route=selected_route,
                                    desktop_assignment=assignment if user_route is None else None, scopes=scopes,
                                    current_assignment=(selected_route,route) if user_route is not None else None)
            started = self._start_oauth(route['client_id'], finish, scopes)
            self.desktop_add_request = request_id
            self.desktop_add_target = target
            return {'state': started['state'], 'result': None, 'authorization_url': started['authorization_url'],
                    **({'authorization_handle':self.flow_handle} if connection_id is not None else {})}

    def begin(self, expected_connection_id=None, *, client_id=None, application_name=None, expected_user_id=None,
              relations=None, read_scope=None, follower_grant_revision=None, original_binding=None):
        value = self._load()
        own_app = client_id is not None
        prior = value['connections'].get(expected_connection_id)
        if own_app and (not valid_client_id(client_id) or client_id == CLIENT_ID):
            raise WCEError('X_OWN_CLIENT_ID_REQUIRED')
        if own_app and not valid_application_name(application_name):
            raise WCEError('X_APPLICATION_NAME_INVALID')
        if not own_app and expected_connection_id is not None and prior:
            client_id = prior.get('client_id', value['client_id'])
            application_name = prior.get('application_name')
        elif not own_app:
            client_id = value['client_id']
        if not client_id:
            raise WCEError('X_APPLICATION_REQUIRED')
        if expected_connection_id is not None and (prior is None or prior['state']=='DISCONNECTED'):
            raise WCEError('X_CONNECTION_NOT_FOUND')
        if original_binding is not None:
            require((self._binding_revision(prior),prior['credential_scope'])==original_binding,'X_BINDING_CHANGED')
        if (relations is not None or read_scope is not None) and not prior:
            raise WCEError('X_CONNECTION_NOT_FOUND')
        # Reauthorizing the same application can keep permissions the owner already granted.
        same_application = prior and client_id == prior.get('client_id', value['client_id'])
        prior_scopes = prior['scope'] if same_application else ()
        if follower_grant_revision is not None:
            require(self.follower_scope_write_available, 'X_FOLLOWER_GRANT_NOT_ENABLED')
            require(expected_connection_id and same_application and client_id and relations is None and read_scope is None,
                    'X_BINDING_CHANGED')
            require(self._binding_revision(prior)==follower_grant_revision,'X_BINDING_CHANGED')
            require('follows.read' not in prior_scopes,'X_FOLLOWER_SCOPE_ALREADY_GRANTED')
            require_cost(self,prior,'followers_list')
        relation_read='follows.read' in prior_scopes or follower_grant_revision is not None
        if relations is True or (relations is None and 'follows.write' in prior_scopes):
            scopes=RELATION_SCOPES
        elif relations is None and relation_read:
            scopes=SCOPES+('follows.read',)
        else:
            scopes=SCOPES
        if read_scope is not None and read_scope not in OPTIONAL_READ_SCOPES:
            raise WCEError('X_OPERATIONS_SCOPE_REQUIRED')
        if relations is not False:
            previous = prior['scope'] if same_application else ()
            scopes += tuple(scope for scope in OPTIONAL_READ_SCOPES if scope == read_scope or scope in previous)
        if expected_user_id is not None:
            identifier(expected_user_id)
            if expected_connection_id is not None and expected_connection_id != 'x-' + expected_user_id:
                raise WCEError('X_AUTHORIZATION_ACCOUNT_MISMATCH')
        allowed=set(prior_scopes)
        if follower_grant_revision is not None:
            allowed.add('follows.read')
        if not same_application or not set(scopes).issubset(allowed):
            raise WCEError('X_BINDING_IDENTITY_FREE_UNVERIFIED')
        if follower_grant_revision is None:
            require_cost(self,prior,'legacy_identity')
        removal_markers = {cid: c['removal_marker'] for cid,c in value['connections'].items()
                           if 'removal_marker' in c}
        def finish(client, tokens, guard=nullcontext):
            if original_binding is not None:
                account = self._connection(expected_connection_id,binding_revision=original_binding[0],local=True)
                require(account['credential_scope']==original_binding[1],'X_ORIGINAL_APPLICATION_UNAVAILABLE')
            return self._finish(client, tokens, guard, expected_connection_id=expected_connection_id,
                                application_name=application_name, expected_scope=prior['credential_scope'] if prior else None,
                                expected_user_id=expected_user_id, removal_markers=removal_markers, scopes=scopes,
                                report_legacy_scopes=relations is False,
                                payer_route=prior.get('payer_route') if same_application else None,
                                expected_binding=original_binding[0] if original_binding is not None else follower_grant_revision,
                                follower_grant=follower_grant_revision is not None, restore_original=original_binding is not None)
        result = self._start_oauth(client_id, finish, scopes)
        if prior:
            result['expected_username'] = prior['profile'].get('username')
        return result

    def _start_oauth(self, client_id, finish, scopes):
        # The fixed callback listener also excludes other host processes.
        if self.flow:
            if self.flow.snapshot()['state'] in {'AWAITING_AUTHORIZATION', 'EXCHANGING'}:
                raise WCEError('X_AUTHORIZATION_IN_PROGRESS')
            self.flow.close()
        self.flow = self.flow_factory(client_id, self.api, finish, **({'scopes': scopes} if scopes != SCOPES else {}))
        self.desktop_add_request = None
        self.flow_handle='x-auth-'+secrets.token_hex(24)
        return {'state':'AWAITING_AUTHORIZATION', 'authorization_handle':self.flow_handle,
                'authorization_url':self.flow.authorization_url()}

    def billing(self, cid, expected_application, binding_revision=None):
        c = self._connection(cid, binding_revision=binding_revision, local=True)
        if 'client_id' not in c:
            return {'state':'LEGACY_APP','connection_id':cid}
        if c['credential_scope'] != expected_application:
            raise WCEError('X_APPLICATION_CHANGED')
        return {'state':'UNAVAILABLE','reason':x_spending.CREDITS_UNVERIFIED,
                'connection_id':cid,'application':expected_application,
                'binding_revision':self._binding_revision(c)}

    def _finish(self, client_id, token_value, guard=nullcontext, *, expected_connection_id=None,
                application_name=None, expected_scope=None, expected_user_id=None, removal_markers=None,
                scopes=SCOPES, report_legacy_scopes=False, verified_profile=None, payer_route=None,
                expected_binding=None, follower_grant=False, switch_application=False, desktop_assignment=None,
                current_assignment=None, restore_original=False):
        def check_desktop_assignment():
            if expected_connection_id is not None:
                self._connection(expected_connection_id,binding_revision=expected_binding,local=True)
            if current_assignment is not None:
                require(self._desktop_payer_app(explicit=True)==current_assignment,'X_PAYER_SELECTION_CHANGED')
                return
            if expected_connection_id is not None:
                current = (*self._desktop_payer_app(),None)
            else:
                current = self._desktop_add_assignment()
            require(current == desktop_assignment, 'X_PAYER_SELECTION_CHANGED')

        if desktop_assignment is not None or current_assignment is not None:
            with locked(self.root / 'connection.lock'):
                check_desktop_assignment()
        secret = credential(token_value, scopes=scopes)
        expires_at = _credential_expiry(token_value, self.clock())
        tokens = json.loads(secret.reveal_for_adapter())
        if verified_profile is None:
            if expected_connection_id is not None:
                original=self._load()['connections'].get(expected_connection_id)
                if follower_grant:
                    require(original and self._binding_revision(original)==expected_binding,'X_BINDING_CHANGED')
                if original is not None:
                    require_cost(self,original,'followers_list' if follower_grant else 'legacy_identity')
            try:
                with x_spending.request(self.api, 'phone_profile' if follower_grant else 'binding_identity'):
                    profile = self.api.profile(Secret(tokens['access_token']),phone=True) if follower_grant else self.api.profile(Secret(tokens['access_token']))
            except (WCEError, KeyError, TypeError, AttributeError) as error:
                raise OAuthIdentityError(error) from None
            if follower_grant:
                profile['read_at']=self.clock()
        else:
            profile = verified_profile | {'read_at':self.clock()}
        cid = 'x-' + identifier(profile['id'])
        if ((expected_user_id is not None and profile['id'] != expected_user_id)
                or (expected_connection_id is not None and cid != expected_connection_id)):
            original = self._load()['connections'].get(expected_connection_id, {})
            raise AuthorizationAccountMismatch(original.get('profile', {}).get('username'), profile.get('username'))
        self._prepare()
        with locked(self.root / 'connection.lock'), guard():
            if desktop_assignment is not None or current_assignment is not None:
                check_desktop_assignment()
            value = self._load()
            if application_name is None and value['client_id'] != client_id:
                raise WCEError('X_APPLICATION_CHANGED')
            if expected_connection_id is not None and expected_connection_id not in value['connections']:
                raise WCEError('X_CONNECTION_CHANGED')
            previous = value['connections'].get(cid)
            if removal_markers is not None and (previous or {}).get('removal_marker') != removal_markers.get(cid):
                raise WCEError('X_CONNECTION_CHANGED')
            if expected_scope is not None and previous['credential_scope'] != expected_scope:
                raise WCEError('X_APPLICATION_CHANGED')
            if expected_binding is not None:
                require(previous and self._binding_revision(previous)==expected_binding and
                        (previous.get('client_id',value['client_id'])!=client_id if switch_application else
                         previous.get('client_id',value['client_id'])==client_id),
                        'X_BINDING_CHANGED')
            if previous and previous['state'] != 'DISCONNECTED' and expected_connection_id is None and (application_name is not None or 'client_id' in previous):
                raise WCEError('X_SELECT_EXISTING_ACCOUNT')
            if payer_route is not None:
                require(payer_route==fingerprint(['x-phone-app',client_id]),'X_PHONE_ROUTE_INVALID')
            if application_name is not None and (not valid_client_id(client_id) or client_id == CLIENT_ID and not payer_route
                                                  or not valid_application_name(application_name)):
                raise WCEError('X_OWN_CLIENT_ID_REQUIRED')
            scope = fingerprint(['x', client_id, profile['id']])
            c = {'connection_id': 'x-' + profile['id'], 'profile': profile, 'scope': list(scopes),
                 'expires_at': expires_at,
                 'state': 'BOUND', 'credential_scope': scope, 'binding_revision': secrets.token_hex(32)}
            if (expected_connection_id==cid and previous and (restore_original or desktop_assignment is not None or current_assignment is not None or
                    previous['state'] in ('REFRESH_UNKNOWN','REFRESHING','AUTHORIZATION_INVALID'))
                    and previous['credential_scope']==scope and set(previous['scope'])==set(scopes)):
                # Same grant owner, application and permissions. Unsent work still
                # references this binding; its original attempt receipts remain authoritative.
                c['binding_revision'] = self._binding_revision(previous)
            if previous and 'removal_marker' in previous:
                c['removal_marker'] = previous['removal_marker']
            if application_name is not None:
                value['schema'] = 3
                retired = value.setdefault('retired', {}).setdefault(cid, {})
                retired.pop(scope, None)
                if previous and previous['credential_scope'] != scope:
                    retired[previous['credential_scope']] = previous
                c.update(client_id=client_id, application_name=application_name)
                if payer_route is not None:c['payer_route']=payer_route
            # A different scope can be made durable before changing its live pointer.
            # Keep the historical marker for callers of the original shared-app path.
            elif previous is None or previous['credential_scope'] == scope:
                value['connections'][cid] = c | {'state': 'CREDENTIAL_COMMIT_PENDING'}
                self._save(value)
            self.keychain.put(scope, secret)
            if previous is None or previous['credential_scope'] != scope or previous['state'] == 'DISCONNECTED':
                x_spending.save(self, c, False)
            value['connections'][cid] = c
            self._save(value)
            if verified_profile is not None:
                require(self._load()['connections'].get(cid)==c,'X_PHONE_LOCAL_READBACK_FAILED')
                stored=self.keychain.load(scope)
                require(stored is not None and _stored_tokens(stored)==tokens,'X_PHONE_LOCAL_READBACK_FAILED')
        result = {'connection_id': c['connection_id'], 'profile': profile, 'scopes': list(scopes), 'state': 'BOUND'}
        if report_legacy_scopes:
            current = sum(row['scope'] != list(SCOPES) for row in value['connections'].values())
            retired = sum(row['scope'] != list(SCOPES) for grants in value.get('retired', {}).values()
                          for row in grants.values())
            result.update(legacy_registry_ready=current == 0 and retired == 0,
                          extended_current_count=current, extended_retired_count=retired)
        return result

    def cancel(self, authorization_handle):
        if not self.flow or authorization_handle!=self.flow_handle:
            raise WCEError('X_AUTHORIZATION_SESSION_MISMATCH')
        state = self.flow.close()
        return {'state': state or 'CANCELLED'}

    def cancel_desktop_add(self, request_id):
        with self.phone_bindings.lock, locked(self.root / 'phone-flow.lock'):
            require(self.flow and self.desktop_add_request == request_id, 'X_DESKTOP_SESSION_UNAVAILABLE')
            return self.cancel(self.flow_handle)

    def close(self):
        if self._phone_bindings is not None:
            self._phone_bindings.close()
        if self._app_access is not None:
            self._app_access.close()
        if self.flow:
            self.flow.close()

    def _connection(self, cid, value=None, *, binding_revision=None, local=False):
        c = (value if value is not None else self._load())['connections'].get(cid)
        if c is None:
            raise WCEError('X_CONNECTION_NOT_FOUND')
        if not (local and c['state'] in _BOUND_LOCAL):
            if c['state']=='REFRESH_UNKNOWN':
                raise WCEError('X_REFRESH_RESULT_UNKNOWN')
            # A concurrent reader can reach this guard before taking the lock.
            # Under the lock _access always rechecks the actual credential state.
            if c['state'] not in ('BOUND','REFRESHING'):
                raise WCEError('X_REAUTHORIZATION_REQUIRED')
        if binding_revision is not None and self._binding_revision(c) != binding_revision:
            raise WCEError('X_BINDING_CHANGED')
        return c

    def _receipt_scope(self, value, cid, receipt):
        # All receipts without an application marker predate per-account grants.
        return receipt.get('application_scope', fingerprint(['x', value['client_id'], cid[2:]]))

    def _refresh_lock(self, connection):
        return self.root / ('refresh-' + connection['credential_scope'] + '.lock')

    def _refresh_result_path(self, connection):
        return self.root / ('refresh-result-' + connection['credential_scope'] + '.json')

    def _record_refresh(self, connection, diagnostic):
        try:
            atomic_write(self._refresh_result_path(connection), {
                'binding_revision':self._binding_revision(connection), 'expires_at':connection['expires_at'],
                'diagnostic':diagnostic,
            })
        except (WCEError, OSError):
            # Evidence is optional and must not change the token outcome.
            pass

    def refresh_diagnostic(self, connection):
        if connection['state'] not in ('REFRESH_UNKNOWN','REFRESHING','AUTHORIZATION_INVALID'):
            return None
        try:
            evidence = read_optional(self._refresh_result_path(connection))
        except (WCEError, OSError):
            return None
        if (type(evidence) is not dict or evidence.get('binding_revision')!=self._binding_revision(connection)
                or evidence.get('expires_at')!=connection['expires_at']):
            return None
        details = evidence.get('diagnostic')
        if type(details) is not dict:
            return None
        stage, kind = details.get('stage'), details.get('kind')
        if stage not in ('REFRESH_REQUEST','TOKEN_VALIDATION','KEYCHAIN_SAVE') or kind not in (
                'PROCESS_INTERRUPTED','TIMEOUT','TRANSPORT_ERROR','RESPONSE_DECODE_ERROR','HTTP_ERROR','RESPONSE_INVALID',
                'LOCAL_WRITE_FAILED'):
            return None
        status = details.get('http_status')
        return {'stage':stage,'kind':kind} | ({'http_status':status} if type(status) is int and 100<=status<=599 else {})

    def _access(self, value, cid, receipt=None, *, publishing=False):
        c = value['connections'].get(cid)
        if not c:
            raise WCEError('X_CONNECTION_NOT_FOUND')
        if c['state'] == 'DISCONNECTED':
            raise WCEError('X_REAUTHORIZATION_REQUIRED')
        if not publishing:
            raise WCEError(x_spending.BLOCKED)
        x_spending.require_enabled(self, c)
        if receipt is not None:
            scope = self._receipt_scope(value, cid, receipt)
            if scope != c['credential_scope']:
                raise WCEError('X_ORIGINAL_APPLICATION_UNAVAILABLE')
        if c['state']=='REFRESHING':
            # The writer lock is held here. A remaining marker came from an
            # interrupted process that might have sent the refresh request.
            c['state']='REFRESH_UNKNOWN'
            self._save(value)
        if c['state']=='REFRESH_UNKNOWN':
            raise WCEError('X_REFRESH_RESULT_UNKNOWN')
        if c['state']!='BOUND':
            raise WCEError('X_REAUTHORIZATION_REQUIRED')
        expiry = c['expires_at']
        if type(expiry) not in (int, float) or (type(expiry) is float and not math.isfinite(expiry)):
            raise WCEError('X_CONNECTION_INVALID')
        stored = self.keychain.load(c['credential_scope'])
        if stored is None:
            raise WCEError('X_REAUTHORIZATION_REQUIRED')
        tokens = _stored_tokens(stored)
        if expiry <= self.clock() + 30:
            with locked(self._refresh_lock(c)):
                stage = 'REFRESH_REQUEST'
                self._record_refresh(c, {'stage':stage,'kind':'PROCESS_INTERRUPTED'})
                c['state'] = 'REFRESHING'
                self._save(value)
                try:
                    with x_spending.request(self.api, 'refresh'):
                        updated = self.api.refresh(c.get('client_id', value['client_id']), Secret(tokens['refresh_token']))
                    stage = 'TOKEN_VALIDATION'
                    secret = credential(updated, tokens['refresh_token'], scopes=c['scope'])
                    expires_at = _credential_expiry(updated, self.clock())
                    stage = 'KEYCHAIN_SAVE'
                    self.keychain.put(c['credential_scope'], secret)
                except (WCEError, OSError) as error:
                    known = {'X_HTTP_429':'BOUND','X_REFRESH_NOT_SENT':'BOUND',
                             'X_REAUTHORIZATION_REQUIRED':'AUTHORIZATION_INVALID'}
                    c['state'] = known.get(getattr(error,'code',None), 'REFRESH_UNKNOWN')
                    if c['state'] != 'BOUND':
                        diagnostic = ({'stage':stage,'kind':'LOCAL_WRITE_FAILED'} if stage=='KEYCHAIN_SAVE'
                                      else oauth_diagnostic(error,stage))
                        self._record_refresh(c, diagnostic)
                    self._save(value)
                    if c['state']=='REFRESH_UNKNOWN':
                        raise WCEError('X_REFRESH_RESULT_UNKNOWN') from None
                    raise
                c['expires_at'], c['state'] = expires_at, 'BOUND'
                self._save(value)
                tokens = _stored_tokens(secret)
        return Secret(tokens['access_token'])

    def read(self, cid, kind, post_id=None, cursor=None, *, binding_revision=None):
        self._connection(cid)
        with locked(self.root / 'connection.lock'):
            self._connection(cid)
            value = self._load()
            if binding_revision is not None and self._binding_revision(self._connection(cid,value))!=binding_revision:
                raise WCEError('X_HOME_BINDING_CHANGED')
            token = self._access(value,cid)
            if kind == 'profile':
                result = self.api.profile(token, include_metrics=True)
                if result['id'] != value['connections'][cid]['profile']['id']:
                    raise WCEError('X_IDENTITY_CHANGED')
                result['read_at']=self.clock()
                value['connections'][cid]['profile'] = result
                self._save(value)
            elif kind == 'posts':
                result = self.api.posts(token, value['connections'][cid]['profile']['id'], cursor=cursor,
                                        user_post_read=True)
                view=post_page_read(result,cursor)
                observed_at=self.clock()
                if cursor is None and view['state'] in ('MORE','COMPLETE','PARTIAL'):
                    account=value['connections'][cid]
                    feed=home_feed(view,account['profile']['id'],observed_at)
                    atomic_write(self._home_feed_path(cid),
                                 {'binding_revision':self._binding_revision(account),'feed':feed},maximum=None)
                    view['home_feed']=feed
                return {'connection_id':cid,'source':'X_API','observed_at':observed_at}|view
            else:
                post_id = identifier(post_id)
                result = self.api.post(token, post_id, user_post_read=True)
                return {'connection_id': cid, 'source': 'X_API'} | single_post_read(result, post_id)
            return {'connection_id': cid, 'source': 'X_API', 'result': result}

    def main_posts(self, cid, start_time, cursor=None, *, binding_revision=None, publishing=False):
        with locked(self.root / 'connection.lock'):
            snapshot = self._load()
            account = self._connection(cid, snapshot, binding_revision=binding_revision)
            owner = identifier(account['profile']['id'])
            require(cid == 'x-' + owner, 'X_IDENTITY_CHANGED')
            require({'users.read', 'tweet.read'} <= set(account['scope']), 'X_READ_PERMISSION_DENIED')
            require_cost(self,account,'preflight')
            token = self._access(snapshot, cid, publishing=publishing)
            with x_spending.request(self.api, 'main_posts', owner):
                raw = self.api.main_posts(token, owner, start_time, cursor)
            return owner, account['profile']['username'], self._binding_revision(account), raw

    def _home_feed_path(self,cid):
        return self.root / ('home-feed-' + fingerprint(cid) + '.json')

    def _bound_home_feed(self, cid, binding_revision):
        try:
            saved = read_metadata(self._home_feed_path(cid))
        except WCEError:
            return None
        return saved.get('feed') if isinstance(saved,dict) and saved.get('binding_revision')==binding_revision else None

    def home_local_posts(self, cid, binding_revision, after_receipt_revision=None, pending_only=False):
        """Read the newest local receipts without accessing credentials or X."""
        with locked(self.root / 'connection.lock'):
            snapshot = self._load()
            account = self._connection(cid, snapshot, local=True)
            if self._binding_revision(account) != binding_revision:
                raise WCEError('X_HOME_BINDING_CHANGED')
            revision=str(self.root.stat().st_mtime_ns)
            if after_receipt_revision==revision:
                return {'state':'UNCHANGED','connection_id':cid,'binding_revision':binding_revision,
                        'receipt_revision':revision}
            attempts=[]
            items=self._home_post_items(snapshot,{cid:account},attempts,pending_only=pending_only)
            from .x_production import local_media_attempts
            attempts.extend(local_media_attempts(self,cid,snapshot,account))
            feed=None if pending_only else self._bound_home_feed(cid,binding_revision)
            profile={k:v for k,v in account['profile'].items() if k in ('id','name','username','profile_image_url','followers_count','read_at')}
            return {'state':'OBSERVED','connection_id':cid,'binding_revision':binding_revision,
                    'observed_at':self.clock(),'receipt_revision':revision,'profile':profile,'home_feed':feed,
                    'attempts':sorted(attempts,key=lambda row:row['recorded_at'],reverse=True)[:6],
                    'items':[{k:v for k,v in item.items() if k not in ('connection_id','binding_revision')}
                             for item in items]}

    def home_local_overview(self):
        """Order local posts by verified creation time, falling back to recording time."""
        with locked(self.root / 'connection.lock'):
            snapshot=self._load()
            accounts={cid:row for cid,row in snapshot['connections'].items() if row['state'] in _BOUND_DISPLAY}
            items=self._home_post_items(snapshot,accounts,overview_metadata=True) if accounts else []
            feeds={}
            for item in items:
                cid=item['connection_id']
                if cid not in feeds:
                    feed=self._bound_home_feed(cid,item['binding_revision'])
                    entries=feed.get('items') if isinstance(feed,dict) else None
                    posts={post['id']:post for post in entries[:6] if isinstance(post,dict)
                           and isinstance(post.get('id'),str)} if isinstance(entries,list) else {}
                    feeds[cid]=(posts,feed)
                posts,feed=feeds[cid]
                saved=posts.get(item['id'])
                if saved:
                    details=self._home_overview_metadata(saved)
                    if 'created_at' in details:
                        item.setdefault('created_at',details['created_at'])
                    metrics=details.get('public_metrics',{})|item.get('public_metrics',{})
                    if metrics:
                        item['public_metrics']=metrics
                    attachments=saved.get('attachments')
                    keys=attachments.get('media_keys') if isinstance(attachments,dict) else None
                    if isinstance(keys,list) and 0<len(keys)<=4 and all(isinstance(key,str) for key in keys):
                        media=post_display_media(feed,keys)
                        known={part['media_key']:part for part in item.get('display_media',[])}
                        for key in keys:
                            if key in media:
                                known.setdefault(key,media[key])
                        if known:
                            item['display_media']=list(known.values())[:4]
                            item['thumbnail_urls']=[part.get('url') or part['preview_image_url'] for part in item['display_media']]
            items.sort(key=lambda item:(self._home_overview_time(item) if 'created_at' in item else item['recorded_at'],
                                       item['recorded_at']),reverse=True)
            return {'state':'OBSERVED','items':items[:6]}

    @staticmethod
    def _home_overview_time(item):
        try:
            return datetime.fromisoformat(item.get('created_at','')).timestamp()
        except (ValueError,OverflowError,OSError):
            return None

    @staticmethod
    def _home_overview_metadata(post):
        data={}
        stamp=post.get('created_at')
        if (isinstance(stamp,str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,9})?(?:Z|[+-]\d\d:\d\d)',stamp)
                and XPlatform._home_overview_time(post) is not None):
            data['created_at']=stamp
        counts=post.get('public_metrics')
        if isinstance(counts,dict):
            metrics={key:value for key,value in counts.items()
                     if key in ('like_count','repost_count','retweet_count','reply_count','quote_count','bookmark_count','impression_count')
                     and type(value) is int and 0<=value<=2**53-1}
            if 'retweet_count' in metrics:
                metrics.setdefault('repost_count',metrics.pop('retweet_count'))
            if metrics:
                data['public_metrics']=metrics
        return data

    def _recent_receipt_paths(self):
        candidates = []
        with os.scandir(self.root) as entries:
            for entry in entries:
                if re.fullmatch(r'[a-f0-9]{64}\.json', entry.name) and entry.is_file(follow_symlinks=False):
                    try:
                        candidates.append((entry.stat(follow_symlinks=False).st_mtime_ns, entry.name))
                    except FileNotFoundError:
                        continue
        return tuple(self.root / filename for _, filename in nlargest(96, candidates))

    def capability_evidence(self, connection_id, binding_revision, verify_profile=False, check_application=False):
        # Accept no arbitrary remote operation. The caller explicitly chooses
        # the single X API profile read after seeing its potential charge.
        with locked(self.root / 'connection.lock', nonblocking=True):
            snapshot=self._load()
            account=self._connection(connection_id,snapshot)
            if self._binding_revision(account)!=binding_revision:
                raise WCEError('X_HOME_BINDING_CHANGED')
            credentials_current=account['expires_at']>self.clock()
            receipts={}
            for path in self._recent_receipt_paths():
                try:
                    row=read_metadata(path)
                    if (not isinstance(row,dict) or row.get('connection_id')!=connection_id
                            or self._receipt_scope(snapshot,connection_id,row)!=account['credential_scope']
                            or self._attempt_path(connection_id,row.get('kind'),row.get('attempt_id'))!=path
                            or row.get('state')!='SUCCEEDED'):
                        continue
                    when=row.get('created_at')
                    if type(when) not in (int,float) or not math.isfinite(when) or when<=0:
                        continue
                    kind=row.get('kind')
                    result=row.get('result')
                    if not isinstance(result,dict):
                        continue
                    key={'post':'write:post','reply':'write:reply','upload':'write:upload',
                         'article-draft':'write:article-draft','article-publish':'write:article-publish'}.get(kind)
                    if kind=='collection':
                        from .x_collections import MUTATIONS
                        operation=row.get('operation')
                        if operation in MUTATIONS:key='change:'+operation
                    matched=(row.get('readback_state')=='MATCHED' or result.get('readback_state')=='MATCHED')
                    if key:
                        receipts.setdefault(key,{'basis':'VERIFIED' if matched else 'ACK','at':when})
                    if matched and kind in ('post','reply'):
                        receipts.setdefault('verified:'+kind,{'basis':'VERIFIED','at':when})
                except (FileNotFoundError,OSError,WCEError,ValueError,TypeError):
                    continue
            result={'state':'OBSERVED','connection_id':connection_id,'binding_revision':binding_revision,
                    'scopes':list(account['scope']),'credentials_current':credentials_current,'receipts':receipts,
                    'network_policy':'PUBLICATION_ONLY'}
            if check_application:
                try:
                    self.app_access.token(account)
                    result['application_probe']={'state':'CONFIGURED_UNVERIFIED'}
                except WCEError as error:
                    result['application_probe']={'state':error.code}
            if verify_profile:
                result['profile_probe']={'state':x_spending.BLOCKED,'dispatched':False}
            return result

    def _home_post_items(self,snapshot,accounts,attempts=None,*,overview_metadata=False,pending_only=False):
        posts = {}
        for path in self._recent_receipt_paths():
            try:
                receipt = read_metadata(path)
            except (OSError, WCEError, ValueError):
                continue
            if (not isinstance(receipt, dict) or receipt.get('kind') not in ('post','article-publish')
                    or not isinstance(receipt.get('connection_id'), str)):
                continue
            cid=receipt['connection_id']
            account=accounts.get(cid)
            if not account or self._receipt_scope(snapshot,cid,receipt) != account['credential_scope']:
                continue
            try:
                if self._attempt_path(cid, receipt['kind'], receipt.get('attempt_id')) != path:
                    continue
                stamp=receipt.get('created_at')
                if type(stamp) not in (int,float) or not math.isfinite(stamp) or stamp < 0:
                    continue
                if receipt.get('state')!='SUCCEEDED':
                    if attempts is not None and receipt.get('kind')=='post' and receipt['state'] in ('REJECTED','RESULT_UNKNOWN'):
                        code=receipt.get('error')
                        attempts.append({'attempt_id':receipt['attempt_id'],'recorded_at':stamp,'state':receipt['state'],
                                         **({'error':code} if isinstance(code,str) and re.fullmatch(r'X_[A-Z0-9_]{1,80}',code) else {})})
                    continue
                if pending_only:
                    continue
                result = receipt.get('result')
                post_id = identifier(result.get('post_id')) if isinstance(result,dict) else None
            except WCEError:
                continue
            if not post_id:
                continue
            fields = receipt.get('input')
            text = fields.get('text',fields.get('title','')) if isinstance(fields,dict) else ''
            matched = receipt.get('native_readback',receipt.get('readback_state',result.get('readback_state'))) == 'MATCHED'
            item = {'id':post_id,'recorded_at':stamp,'text':text[:25000 if overview_metadata else 500] if isinstance(text,str) else '',
                    'readback_matched':matched}
            if matched and receipt['kind']=='post':
                media = self._receipt_display_media(receipt, account, post_id)
                if media:
                    item['thumbnail_urls'] = [part.get('url') or part['preview_image_url'] for part in media]
                    if overview_metadata:
                        item['display_media'] = media
                if overview_metadata:
                    actual=receipt.get('actual')
                    post=actual.get('data') if isinstance(actual,dict) and not actual.get('errors') else None
                    if isinstance(post,dict) and post.get('id')==post_id and post.get('author_id')==account['profile']['id']:
                        item.update(self._home_overview_metadata(post))
            key=(cid,post_id)
            if key not in posts or posts[key]['recorded_at']<stamp:
                posts[key]=item | {'connection_id':cid,'binding_revision':self._binding_revision(account)}
        if overview_metadata:
            return list(posts.values())
        return sorted(posts.values(),key=lambda row:row['recorded_at'],reverse=True)[:6]

    def _receipt_display_media(self, receipt, account, post_id):
        actual = receipt.get('actual')
        if not isinstance(actual, dict) or actual.get('errors'):
            return []
        post = actual.get('data')
        try:
            keys = self._media_keys(receipt)
            if (not isinstance(keys, list) or not 0 < len(keys) <= 4
                    or any(not isinstance(key, str) or not re.fullmatch(r'[0-9]+_[0-9]+', key) for key in keys)
                    or len(set(keys)) != len(keys)
                    or not isinstance(post, dict) or post.get('id') != post_id
                    or not self._matches(post, account, receipt, known_post=True)):
                return []
        except (KeyError, TypeError):
            return []
        media = post_display_media(actual.get('includes'), keys)
        return [media[key] for key in keys if key in media]

    def _attempt_path(self, cid, kind, attempt_id):
        if type(attempt_id) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,128}', attempt_id) is None:
            raise WCEError('X_INVALID_ATTEMPT_ID')
        return self.root / (fingerprint([cid, kind, attempt_id]) + '.json')

    def search(self, cid, query, *, discovery_type, **options):
        require(discovery_type in DISCOVERY_TYPES, 'X_DISCOVERY_TYPE_INVALID')
        options = search_options(query, options, self.clock())
        self._connection(cid)
        with locked(self.root / 'connection.lock'):
            self._connection(cid)
            result = self.api.search(self._access(self._load(),cid), query, user_post_read=True, **options)
            page = post_page_read(result, options.get('next_token') or options.get('pagination_token'), search=True)
            # No persistent high-water mark is advanced by a partial page.
            return {'connection_id': cid, 'source': 'X_API', 'discovery_type': discovery_type,
                    'request': {'query': query} | options, 'high_water_committed': False} | page

    def user(self, cid, username):
        self._connection(cid)
        with locked(self.root / 'connection.lock'):
            self._connection(cid)
            result = self.api.user(self._access(self._load(),cid), username)
            user = result.get('data')
            require(type(user) is dict, 'X_RESPONSE_INCOMPLETE')
            identifier(user.get('id'))
            require(type(user.get('username')) is str and user['username'].lower() == username.lower(),
                    'X_USER_MISMATCH')
            return {'connection_id': cid, 'source': 'X_API', 'result': result}

    def context(self, cid, post_id):
        post_id = identifier(post_id)
        self._connection(cid)
        with locked(self.root / 'connection.lock'):
            self._connection(cid)
            result = self.api.context(self._access(self._load(),cid), post_id, user_post_read=True)
            return {'connection_id': cid, 'source': 'X_API'} | single_post_read(result, post_id)

    def _receipt(self, cid, kind, attempt_id):
        path = self._attempt_path(cid, kind, attempt_id)
        value = read_metadata(path)
        if value is not None and (value.get('connection_id') != cid or value.get('kind') != kind or value.get('attempt_id') != attempt_id):
            raise WCEError('X_ATTEMPT_MISMATCH')
        return path, value

    def _production_claim(self, request):
        return self.root / ('production-owner-' + fingerprint(request) + '.json')

    def claim_production(self, cid, request, binding_revision):
        with locked(self.root / 'connection.lock'):
            state = self._load()
            self._connection(cid,state,binding_revision=binding_revision)
            path = self._production_claim(request)
            original = read_metadata(path)
            requested = {'connection_id':cid, 'production_id':request}
            if original is not None:
                require(original == requested, 'X_ORIGINAL_ACCOUNT_MISMATCH')
            else:
                self._native_attempt_owner(state,cid,'post',request+'-post')
                self._native_attempt_owner(state,cid,'upload',request+'-media')
                atomic_write(path,requested)
            return requested | {'state':'RECORDED'}

    def _native_attempt_owner(self, state, cid, kind, attempt_id):
        production = re.fullmatch(r'(x-production-[a-f0-9]{32})-(?:post|media(?:-[1-4])?)',attempt_id)
        if production:
            request = production[1]
            original = read_metadata(self._production_claim(request))
            if original is not None:
                require(original == {'connection_id':cid, 'production_id':request}, 'X_ORIGINAL_ACCOUNT_MISMATCH')
        if any(other != cid and self._receipt(other, kind, attempt_id)[1] is not None
               for other in state['connections']):
            raise WCEError('X_ORIGINAL_ACCOUNT_MISMATCH')

    def _publication_intent(self, attempt_id):
        match = re.fullmatch(r'(x-(?:production|scheduled)-[a-f0-9]{32})-post', attempt_id)
        if match:
            path = self.root / ('production-request-' + fingerprint(match[1]) + '.json')
        else:
            path = self.root / ('production-original-post-' + fingerprint(attempt_id) + '.json')
        return read_metadata(path)

    def require_publication_intent(self, cid, attempt_id, internal):
        intent = self._publication_intent(attempt_id)
        if intent is not None:
            require(intent.get('connection_id') == cid, 'X_ORIGINAL_ACCOUNT_MISMATCH')
            require(not intent.get('topic_guard') or internal, 'X_USE_ORIGINAL_TOPIC_GUARD')

    def _write_once(self, cid, kind, attempt_id, content, send, *, binding_revision=None,
                    publication_media=False, production_post=False):
        self._connection(cid)
        with locked(self.root / 'connection.lock'):
            state = self._load()
            self._connection(cid,state,binding_revision=binding_revision)
            self._native_attempt_owner(state,cid,kind,attempt_id)
            path, old = self._receipt(cid, kind, attempt_id)
            digest = fingerprint(content)
            if old is not None:
                if old['fingerprint'] != digest:
                    raise WCEError('X_ATTEMPT_CONFLICT')
                return old
            if kind == 'upload':
                self.require_upload_publication(cid, attempt_id, publication_media)
                from .x_media import require_no_unknown_copy
                require_no_unknown_copy(self,cid,attempt_id,content['sha256'])
            else:
                self.require_publication_intent(cid, attempt_id, production_post)
                if re.fullmatch(r'x-scheduled-[a-f0-9]{32}-post', attempt_id):
                    require(self.scheduled_attempt(cid, 'post', attempt_id), 'X_SCHEDULE_ORIGINAL_RUN_REQUIRED')
            account=state['connections'][cid]
            if kind=='upload':
                require_cost(self,account,'media_upload')
            else:
                require_cost(self,account,post_choice(content['text']))
                require_cost(self,account,'original_read')
            token = self._access(state,cid,publishing=True)
            receipt = {'connection_id': cid, 'kind': kind, 'attempt_id': attempt_id, 'fingerprint': digest,
                       'state': 'RESULT_UNKNOWN', 'created_at': self.clock(), 'input': content,
                       'application_scope': account['credential_scope']}
            if 'payer_route' in account:receipt['payer_route']=account['payer_route']
            atomic_write(path, receipt, maximum=None)
            if kind != 'upload':
                with x_spending.request(self.api, 'post'):
                    return self._send_receipt(path, receipt, send, token)
        # This upload attempt is already reserved. Remote socket I/O must
        # not hold the account registry lock or prevent reading its receipt.
        with x_spending.request(self.api, 'media'):
            return self._send_receipt(path, receipt, send, token)

    @staticmethod
    def _send_receipt(path, receipt, send, token, *, result_state=None):
        try:
            receipt['result'] = send(token)
            receipt['state'] = result_state(receipt['result']) if result_state else 'SUCCEEDED'
        except WCEError as error:
            receipt['error'] = error.code
            if isinstance(error, XResponseUnknown):
                receipt['error_kind'] = error.kind
            if receipt['kind']=='post' and isinstance(error, XPostForbidden) and error.diagnostic:
                receipt['diagnostic'] = error.diagnostic
            if receipt['kind']=='upload' and getattr(error, 'media_transport', None):
                receipt['media_transport'] = error.media_transport
            if re.fullmatch(r'X_HTTP_4[0-9]{2}', error.code) and error.code != 'X_HTTP_408':
                receipt['state'] = 'REJECTED'
        except Exception:
            receipt['error'] = 'X_RESPONSE_UNKNOWN'
        atomic_write(path, receipt, maximum=None)
        return receipt

    def reply(self, cid, attempt_id, parent_id, text):
        parent_id = identifier(parent_id)
        require(type(text) is str and bool(text.strip()), 'X_REPLY_TEXT_INVALID')
        content = {'parent_id': parent_id, 'text': text}
        self._connection(cid)
        with locked(self.root / 'connection.lock'):
            c = self._connection(cid)
            path, old = self._receipt(cid, 'reply', attempt_id)
            digest = fingerprint(content)
            if old is not None:
                require(old['fingerprint'] == digest, 'X_ATTEMPT_CONFLICT')
                if old['state'] != 'NOT_SUBMITTED':
                    return old
            # This index is independent of discovery category and attempt alias.
            # Persist it before POST; even a crash before the receipt cannot
            # make another category/key silently submit the same parent twice.
            intent_path = self.root / (fingerprint([cid, 'reply-parent', parent_id]) + '.json')
            intent = read_metadata(intent_path)
            if intent is not None:
                require(intent.get('connection_id') == cid and intent.get('parent_id') == parent_id,
                        'X_REPLY_INTENT_MISMATCH')
                if old is None or intent['attempt_id'] != attempt_id:
                    _, original = self._receipt(cid, 'reply', intent['attempt_id'])
                    return {'state': 'ALREADY_HANDLED', 'connection_id': cid, 'parent_id': parent_id,
                            'original_attempt_id': intent['attempt_id'],
                            'original': original or {'state': 'RESULT_UNKNOWN', 'error': 'X_REPLY_RECEIPT_MISSING'}}
            value = self._load()
            if old and self._receipt_scope(value, cid, old) != c['credential_scope']:
                raise WCEError('X_ORIGINAL_APPLICATION_CHANGED')
            token = self._access(value, cid)
            parent_result = self.api.context(token, parent_id)
            parent = post_data(parent_result, parent_id)
            refs = references(parent)
            require(parent['author_id'] != c['profile']['id'], 'X_REPLY_SELF_TARGET')
            mention_sources = [parent, parent.get('note_post', {})]
            summoned = any(type(source) is dict and any(type(row) is dict and row.get('id') == c['profile']['id']
                for row in source.get('entities', {}).get('mentions', [])) for source in mention_sources)
            evidence = {'type': 'mention', 'parent_id': parent_id} if summoned else None
            if not summoned:
                for ref in refs:
                    if ref['type'] == 'quoted':
                        quoted = post_data(self.api.context(token, ref['id']), ref['id'])
                        if quoted['author_id'] == c['profile']['id']:
                            evidence = {'type': 'quote', 'parent_id': parent_id, 'quoted_id': ref['id']}
                            break
            if evidence is None:
                return {'state': 'NOT_EXECUTED', 'reason': 'X_SELF_SERVE_REPLY_REQUIRES_SUMMON',
                        'connection_id': cid, 'parent_id': parent_id, 'attempt_id': attempt_id}
            identity = self.api.profile(token)
            require(identity['id'] == c['profile']['id'], 'X_IDENTITY_CHANGED')
            receipt = {'connection_id': cid, 'kind': 'reply', 'attempt_id': attempt_id,
                       'fingerprint': digest, 'state': 'NOT_SUBMITTED', 'created_at': self.clock(),
                       'input': content, 'summon_evidence': evidence, 'application_scope': c['credential_scope']}
            # A pre-POST crash must remain queryable through the original
            # attempt. NOT_SUBMITTED is persisted before claiming the parent;
            # POST is impossible until the subsequent UNKNOWN write succeeds.
            atomic_write(path, receipt, maximum=None)
            atomic_write(intent_path, {'connection_id': cid, 'parent_id': parent_id,
                                      'attempt_id': attempt_id}, maximum=None)
            receipt['state'] = 'RESULT_UNKNOWN'
            atomic_write(path, receipt, maximum=None)
            def send(access):
                data = self.api.reply(access, parent_id, text).get('data', {})
                return {'post_id': identifier(data.get('id')), 'parent_id': parent_id}
            return self._send_receipt(path, receipt, send, token)

    def reply_status(self, cid, attempt_id, *, readback=False):
        if cid not in self._load()['connections']:
            raise WCEError('X_CONNECTION_NOT_FOUND')
        with locked(self.root / 'connection.lock'):
            value = self._load()
            c = value['connections'][cid]
            path, receipt = self._receipt(cid, 'reply', attempt_id)
            if receipt is None:
                return {'state': 'NOT_FOUND', 'attempt_id': attempt_id, 'connection_id': cid}
            if receipt['state'] == 'NOT_SUBMITTED':
                return receipt | {'state': 'NOT_EXECUTED', 'reason': 'X_REPLY_NOT_SUBMITTED'}
            if not readback or receipt['state'] == 'REJECTED':
                return receipt
            token = self._access(value, cid, receipt)
            if receipt['state'] == 'RESULT_UNKNOWN':
                start = datetime.fromtimestamp(receipt['created_at'] - 10, timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
                cursor, seen, matches = None, set(), {}
                while True:
                    page = self.api.reply_posts(token, c['profile']['id'], cursor=cursor, start_time=start)
                    require(type(page) is dict and not page.get('errors') and type(page.get('data', [])) is list,
                            'X_TIMELINE_INCOMPLETE')
                    for row in page.get('data', []):
                        require(type(row) is dict, 'X_TIMELINE_INCOMPLETE')
                        if reply_matches(row, c['profile']['id'], receipt['input'], self._text):
                            matches[identifier(row.get('id'))] = row
                    cursor = page.get('meta', {}).get('next_token')
                    if not cursor: break
                    require(type(cursor) is str and cursor not in seen, 'X_TIMELINE_INCOMPLETE')
                    seen.add(cursor)
                if len(matches) != 1:
                    return receipt | {'readback_state': 'NO_UNIQUE_MATCH'}
                receipt['result'] = {'post_id': next(iter(matches)), 'parent_id': receipt['input']['parent_id']}
            pid = receipt['result']['post_id']
            result = self.api.context(token, pid)
            post = post_data(result, pid)
            if not reply_matches(post, c['profile']['id'], receipt['input'], self._text):
                return receipt | {'readback_state': 'MISMATCH', 'actual': result}
            receipt.update(state='SUCCEEDED', readback_state='MATCHED', actual=result,
                           url='https://x.com/i/web/status/' + pid,
                           text_comparison='EXACT_RAW_OR_EVIDENCED_X_URL_AND_HTML_REPRESENTATION')
            atomic_write(path, receipt, maximum=None)
            return receipt

    def upload(self, cid, attempt_id, path, *, binding_revision=None, publication_media=False, expected_sha256=None):
        from .x_media import upload
        return upload(self,cid,attempt_id,path,binding_revision=binding_revision,
                      publication_media=publication_media,expected_sha256=expected_sha256)

    def create(self, cid, attempt_id, text, upload_attempt=None, *, upload_attempt_ids=None,
               made_with_ai=None, binding_revision=None, production_post=False):
        require(made_with_ai is None or type(made_with_ai) is bool, 'INVALID_TOOL_ARGUMENTS')
        if upload_attempt is None and upload_attempt_ids is None:
            require(made_with_ai is None and type(text) is str and bool(text.strip()), 'INVALID_TOOL_ARGUMENTS')

            def send_text(access):
                data = self.api.create(access, text, [])['data']
                return {'post_id': identifier(data.get('id'))}

            return self._write_once(cid, 'post', attempt_id, {'text': text}, send_text,
                                    binding_revision=binding_revision, production_post=production_post)
        require((upload_attempt is None) != (upload_attempt_ids is None), 'INVALID_TOOL_ARGUMENTS')
        attempts = [upload_attempt] if upload_attempt_ids is None else upload_attempt_ids
        require(type(attempts) is list and 1 <= len(attempts) <= 4
                and all(type(item) is str for item in attempts)
                and len(set(attempts)) == len(attempts), 'INVALID_TOOL_ARGUMENTS')
        self._connection(cid)
        with locked(self.root / 'connection.lock'):
            value = self._load()
            c = self._connection(cid, value, binding_revision=binding_revision)
            self._native_attempt_owner(value,cid,'post',attempt_id)
            for original_media in attempts:
                self._native_attempt_owner(value,cid,'upload',original_media)
            uploads = [self._receipt(cid, 'upload', item)[1] for item in attempts]
            require(all(row and row['state'] == 'SUCCEEDED' for row in uploads), 'X_MEDIA_NOT_AVAILABLE')
            require(all(row.get('media_category')!='subtitles' for row in uploads), 'X_MEDIA_COMBINATION_INVALID')
            require(len(uploads) == 1 or all(row.get('media_category', 'tweet_image') == 'tweet_image'
                                             for row in uploads), 'X_MEDIA_COMBINATION_INVALID')
            media_ids = [row['result']['media_id'] for row in uploads]
            media_keys = [row['result']['media_key'] for row in uploads]
            require(len(set(media_ids)) == len(uploads) and len(set(media_keys)) == len(uploads),
                    'X_MEDIA_COMBINATION_INVALID')
            if len(uploads) == 1:
                # Preserve the original persisted input and its fingerprint.
                content = {'text': text, 'media_id': media_ids[0], 'media_key': media_keys[0]}
            else:
                content = {'text': text, 'media_ids': media_ids, 'media_keys': media_keys}
            if made_with_ai is not None:
                content['made_with_ai'] = made_with_ai
            path, original = self._receipt(cid, 'post', attempt_id)
            digest = fingerprint(content)
            if original:
                require(original['fingerprint'] == digest, 'X_ATTEMPT_CONFLICT')
                return original
            require(all(self._receipt_scope(value, cid, row) == c['credential_scope'] for row in uploads),
                    'X_MEDIA_APPLICATION_MISMATCH')
            require(all(row['result']['expires_at'] > self.clock() for row in uploads),
                    'X_MEDIA_NOT_AVAILABLE')
            self.require_publication_intent(cid, attempt_id, production_post)
            if re.fullmatch(r'x-scheduled-[a-f0-9]{32}-post', attempt_id):
                require(self.scheduled_attempt(cid, 'post', attempt_id), 'X_SCHEDULE_ORIGINAL_RUN_REQUIRED')
            require_cost(self,c,post_choice(text))
            require_cost(self,c,'original_read')
            token = self._access(value, cid, publishing=True)
            receipt = {'connection_id': cid, 'kind': 'post', 'attempt_id': attempt_id,
                       'fingerprint': digest, 'state': 'RESULT_UNKNOWN', 'created_at': self.clock(),
                       'input': content, 'application_scope': c['credential_scope']}
            if 'payer_route' in c:receipt['payer_route']=c['payer_route']
            atomic_write(path, receipt, maximum=None)

            def send(access):
                options = {} if made_with_ai is None else {'made_with_ai': made_with_ai}
                data = self.api.create(access, text, media_ids, **options)['data']
                return {'post_id': identifier(data.get('id'))}

            with x_spending.request(self.api, 'post'):
                return self._send_receipt(path, receipt, send, token)

    @staticmethod
    def _text(post):
        """Reconstruct evidenced X URL representations, never guess shortened URLs."""
        text = post.get('text')
        if type(text) is not str:
            return None
        entities = post.get('entities', {})
        urls = entities.get('urls', []) if type(entities) is dict else []
        if type(urls) is not list or any(type(entity) is not dict for entity in urls):
            return None
        for entity in urls:
            url, expanded = entity.get('url'), entity.get('expanded_url')
            if (type(url) is str and re.fullmatch(r'https://t\.co/[A-Za-z0-9]+', url)
                    and type(expanded) is str and re.fullmatch(
                        r'https://(?:x\.com|twitter\.com)/[A-Za-z0-9_]+/status/' + re.escape(str(post.get('id'))) + r'/(?:photo|video)/1', expanded)
                    and text.endswith(' ' + url)):
                text = text[:-len(url)-1]
        for entity in urls:
            url, expanded = entity.get('url'), entity.get('expanded_url')
            if (type(url) is str and re.fullmatch(r'https://t\.co/[A-Za-z0-9]+', url)
                    and type(expanded) is str and re.fullmatch(r'https?://[^\s]+', expanded)):
                text = text.replace(url, expanded)
        return text

    @staticmethod
    def _plain_text_with_expanded_urls(post):
        text = post.get('text')
        entities = post.get('entities', {})
        urls = entities.get('urls', []) if type(entities) is dict else None
        if type(text) is not str or type(urls) is not list:
            return None
        replacements = []
        for entity in urls:
            if type(entity) is not dict:
                return None
            url, expanded = entity.get('url'), entity.get('expanded_url')
            start, end = entity.get('start'), entity.get('end')
            if (type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text)
                    or type(url) is not str or not re.fullmatch(r'https://t\.co/[A-Za-z0-9]+', url)
                    or text[start:end] != url or type(expanded) is not str
                    or not re.fullmatch(r'https?://[^\s]+', expanded)):
                return None
            replacements.append((start, end, expanded))
        boundary = len(text)
        for start, end, expanded in sorted(replacements, reverse=True):
            if end > boundary:
                return None
            text = text[:start] + expanded + text[end:]
            boundary = start
        return text

    @staticmethod
    def _media_keys(receipt):
        content = receipt['input']
        if set(content) == {'text'}:
            return []
        return content['media_keys'] if 'media_keys' in content else [content['media_key']]

    @staticmethod
    def _matches(post, c, receipt, *, known_post=False):
        if type(post) is not dict or post.get('author_id') != c['profile']['id']:
            return False
        content = receipt['input']
        keys = XPlatform._media_keys(receipt)
        attachments = post.get('attachments', {})
        if type(attachments) is not dict:
            return False
        if known_post and set(attachments) - {'media_keys'}:
            return False
        if keys:
            if attachments.get('media_keys') != keys:
                return False
        elif (set(attachments) - {'media_keys'} or attachments.get('media_keys', []) != []
                or post.get('referenced_posts', []) != []):
            return False
        body = post
        if known_post:
            if type(post.get('text')) is not str:
                return False
            if 'note_post' in post:
                note = post['note_post']
                if (type(note) is not dict or type(note.get('text')) is not str
                        or not note['text'].strip() or type(note.get('entities', {})) is not dict):
                    return False
                # The preview uses its own text and URL offsets. A Note has
                # a separate authoritative body and entity coordinate space.
                body = {'id': post.get('id'), 'text': note['text'], 'entities': note.get('entities', {})}
        normalized = XPlatform._text(body) if keys else XPlatform._plain_text_with_expanded_urls(body)
        representations = [body.get('text'), normalized]
        if keys:
            representations += [html.unescape(text) for text in representations if type(text) is str]
        return content['text'] in representations

    @staticmethod
    def _matches_media_expansion(result, keys, *, exact=False):
        includes = result.get('includes', {})
        media = includes.get('media', []) if type(includes) is dict else None
        expanded_keys = [row.get('media_key') for row in media if type(row) is dict] if type(media) is list else []
        if exact and (type(media) is not list or len(media) != len(keys) or len(expanded_keys) != len(keys)):
            return False
        # Attachment order lives in data.attachments. The expansion supplies
        # a distinct record for every attachment, independent of its order.
        return all(expanded_keys.count(key) == 1 for key in keys)

    @staticmethod
    def _upload_failure_details(receipt):
        from .x_media import failure_details
        return failure_details(receipt)

    def _post_has_other_receipt(self, original_path, post_id):
        with os.scandir(self.root) as entries:
            for entry in entries:
                if not re.fullmatch(r'[a-f0-9]{64}\.json', entry.name):
                    continue
                path = Path(entry.path)
                if path == original_path:
                    continue
                row = read_metadata(path)
                if (isinstance(row, dict) and row.get('kind') in ('post', 'reply', 'article-publish')
                        and row.get('state') == 'SUCCEEDED'
                        and (row.get('result') or {}).get('post_id') == post_id
                        and self._attempt_path(row.get('connection_id'), row['kind'], row.get('attempt_id')) == path):
                    return True
        return False

    def _known_post_readback(self, value, c, path, receipt, post_id, *, operations=False):
        cid = receipt['connection_id']
        x_spending.require_enabled(self, c)
        require(self._receipt_scope(value, cid, receipt) == c['credential_scope'],
                'X_ORIGINAL_APPLICATION_UNAVAILABLE')
        require(cid == 'x-' + c['profile']['id'], 'X_ORIGINAL_ACCOUNT_MISMATCH')
        recorded = (receipt.get('result') or {}).get('post_id')
        if recorded and recorded != post_id:
            return receipt | {'readback_state': 'POST_ID_CONFLICT'}
        if (receipt.get('known_post_reconciliation') and recorded == post_id
                and receipt.get('readback_state') == 'MATCHED'
                and receipt.get('native_readback') == 'MATCHED'):
            return receipt

        old_input = receipt.get('input')
        if type(old_input) is not dict or type(old_input.get('text')) is not str:
            return receipt | {'readback_state': 'INSUFFICIENT_EVIDENCE'}
        try:
            keys = self._media_keys(receipt)
        except KeyError:
            return receipt | {'readback_state': 'INSUFFICIENT_EVIDENCE'}
        if (type(keys) is not list or any(type(key) is not str or not key for key in keys)
                or len(set(keys)) != len(keys)):
            return receipt | {'readback_state': 'INSUFFICIENT_EVIDENCE'}
        # A manually supplied ID alone cannot identify an unknown text-only
        # write. Original uploaded media keys are the additional binding proof.
        if (receipt['state'] not in ('RESULT_UNKNOWN', 'SUCCEEDED')
                or receipt['state'] == 'RESULT_UNKNOWN' and (
                    not keys or fingerprint(old_input) != receipt.get('fingerprint'))):
            return receipt | {'readback_state': 'INSUFFICIENT_EVIDENCE'}
        if self._post_has_other_receipt(path, post_id):
            return receipt | {'readback_state': 'POST_ID_CONFLICT'}
        require_cost(self,c,'original_read')
        token = self._access(value, cid, receipt, publishing=True)
        with x_spending.request(self.api, 'post_readback', post_id):
            result = self.api.post(token, post_id, include_note=True)
        post = result.get('data') if type(result) is dict else None
        if operations:
            if (type(post) is not dict or result.get('errors') or
                    not {'id', 'author_id', 'text'} <= post.keys()):
                return receipt | {'readback_state': 'INCOMPLETE'}
            if keys and post.get('id') == post_id and post.get('author_id') == c['profile']['id']:
                attachments = post.get('attachments')
                includes = result.get('includes')
                if (type(attachments) is not dict or 'media_keys' not in attachments or
                        (attachments['media_keys'] == keys and
                         (type(includes) is not dict or 'media' not in includes))):
                    return receipt | {'readback_state': 'INCOMPLETE'}
        if (type(post) is not dict or result.get('errors', []) != []
                or post.get('id') != post_id or post.get('referenced_posts', []) != []
                or not self._matches(post, c, receipt, known_post=True)
                or not self._matches_media_expansion(result, keys, exact=True)):
            return receipt | {'readback_state': 'MISMATCH'}
        if receipt['state'] == 'RESULT_UNKNOWN':
            stamp = post.get('created_at')
            try:
                published = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
                earliest = receipt['created_at'] - 10
                if published.tzinfo is None or not earliest <= published.timestamp() <= self.clock() + 10:
                    return receipt | {'readback_state': 'MISMATCH'}
            except (AttributeError, KeyError, OSError, OverflowError, TypeError, ValueError):
                return receipt | {'readback_state': 'INSUFFICIENT_EVIDENCE'}

        previous = {name: receipt[name] for name in ('state', 'readback_state', 'native_readback')
                    if name in receipt}
        if 'known_post_reconciliation' not in receipt:
            receipt['known_post_reconciliation'] = {'version': 1, 'at': self.clock(), 'previous': previous}
        receipt.update(state='SUCCEEDED', readback_state='MATCHED', native_readback='MATCHED',
                       result={'post_id': post_id}, actual=result,
                       url='https://x.com/' + c['profile']['username'] + '/status/' + post_id,
                       text_comparison=('EXACT_RAW_OR_EVIDENCED_X_URL_AND_HTML_REPRESENTATION'
                                        if keys else 'EXACT_RAW_OR_EVIDENCED_X_URL_REPRESENTATION'))
        atomic_write(path, receipt, maximum=None)
        return receipt

    def status(self, cid, kind, attempt_id, *, readback=False, poll_media=False, binding_revision=None,
               publication_media=False, known_post_id=None):
        if known_post_id is not None:
            require(kind == 'post' and readback, 'INVALID_TOOL_ARGUMENTS')
            known_post_id = identifier(known_post_id)
        if kind=='upload' and poll_media:
            with locked(self.root / 'connection.lock'):
                snapshot=self._load()
                account=self._connection(cid,snapshot,binding_revision=binding_revision,local=True)
                self._native_attempt_owner(snapshot,cid,kind,attempt_id)
                _,receipt=self._receipt(cid,kind,attempt_id)
                binding_revision=self._binding_revision(account)
            if receipt and receipt.get('media_protocol')=='X_V2_CHUNKED':
                from .x_media import poll_original
                return poll_original(self,cid,attempt_id,binding_revision=binding_revision,
                                     publication_media=publication_media)
        if cid not in self._load()['connections']:
            raise WCEError('X_CONNECTION_NOT_FOUND')
        with locked(self.root / 'connection.lock'):
            value = self._load()
            c = value['connections'][cid]
            if binding_revision is not None or known_post_id is not None:
                self._connection(cid,value,binding_revision=binding_revision,local=True)
                self._native_attempt_owner(value,cid,kind,attempt_id)
            path, receipt = self._receipt(cid, kind, attempt_id)
            if receipt is None:
                return {'state': 'NOT_FOUND', 'attempt_id': attempt_id, 'connection_id': cid}
            if kind == 'upload' and (diagnostic := self._upload_failure_details(receipt)):
                return receipt | {'diagnostic': diagnostic}
            if kind != 'post' or not readback or receipt['state'] == 'REJECTED':
                return receipt
            if known_post_id is not None:
                return self._known_post_readback(value, c, path, receipt, known_post_id)
            native = binding_revision is not None
            keys = self._media_keys(receipt)
            text_only = not keys
            reconciled = receipt.get('reconciled_post_id')
            known_post = receipt['state'] == 'SUCCEEDED' or reconciled is not None
            if receipt['state'] == 'RESULT_UNKNOWN' and text_only:
                # An identical timeline post can belong to another client or attempt.
                return receipt | {'readback_state': 'NO_UNIQUE_MATCH'}
            if receipt['state'] == 'RESULT_UNKNOWN' and receipt.get('charged_timeline_check') and reconciled is None:
                return receipt | {'readback_state':receipt['charged_timeline_check']}
            require_cost(self,c,'original_read')
            token = self._access(value, cid, receipt, publishing=True)
            if native:
                # On an interrupted GET, the last known match remains historical.
                receipt['native_readback'] = 'UNCONFIRMED'
                atomic_write(path,receipt,maximum=None)
            if receipt['state'] == 'RESULT_UNKNOWN' and reconciled is None:
                receipt['charged_timeline_check'] = 'COVERAGE_INCOMPLETE'
                atomic_write(path,receipt,maximum=None)
                start = datetime.fromtimestamp(receipt['created_at'] - 10, timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
                cursor, seen, matches, other = None, set(), set(), set()
                owner = c['profile']['id']
                for _ in range(4):
                    with x_spending.request(self.api, 'main_posts', owner):
                        page = self.api.posts(token, owner, cursor=cursor, start_time=start)
                    if (type(page) is not dict or page.get('errors') or type(page.get('data', [])) is not list
                            or any(type(row) is not dict for row in page.get('data', []))):
                        raise WCEError('X_TIMELINE_INCOMPLETE')
                    for row in page.get('data', []):
                        target=matches if self._matches(row,c,receipt) else other
                        target.add(identifier(row.get('id')))
                    cursor = page.get('meta', {}).get('next_token')
                    if not cursor:
                        break
                    if type(cursor) is not str or cursor in seen:
                        raise WCEError('X_TIMELINE_INCOMPLETE')
                    seen.add(cursor)
                if cursor or matches & other or len(matches) != 1:
                    reason = ('COVERAGE_INCOMPLETE' if cursor else
                              'CONFLICTING_TIMELINE_ROWS' if matches & other else 'NO_UNIQUE_MATCH')
                    receipt['charged_timeline_check'] = reason
                    atomic_write(path,receipt,maximum=None)
                    return receipt | {'readback_state': reason}
                reconciled = next(iter(matches))
                receipt['reconciled_post_id'] = reconciled
                atomic_write(path,receipt,maximum=None)
            post_id = receipt['result']['post_id'] if receipt['state'] == 'SUCCEEDED' else reconciled
            with x_spending.request(self.api, 'post_readback', post_id):
                result = self.api.post(token, post_id, include_note=True) if known_post else self.api.post(token, post_id)
            post = result.get('data') if type(result) is dict else None
            if (type(result) is not dict or result.get('errors')
                    or (known_post and result.get('errors', []) != [])
                    or not self._matches(post, c, receipt, known_post=known_post)
                    or post.get('id') != post_id
                    or not self._matches_media_expansion(result, keys, exact=known_post)):
                if native:
                    receipt['native_readback'] = 'MISMATCH'
                    atomic_write(path,receipt,maximum=None)
                return receipt | {'readback_state': 'MISMATCH', 'actual': result}
            if native:
                receipt['native_readback'] = 'MATCHED'
            receipt['result'] = {'post_id': post_id}
            receipt['state'], receipt['readback_state'] = 'SUCCEEDED', 'MATCHED'
            receipt['text_comparison'] = ('EXACT_RAW_OR_EVIDENCED_X_URL_REPRESENTATION' if text_only else
                                          'EXACT_RAW_OR_EVIDENCED_X_URL_AND_HTML_REPRESENTATION')
            receipt['actual'] = result
            receipt['url'] = 'https://x.com/' + c['profile']['username'] + '/status/' + identifier(post['id'])
            atomic_write(path, receipt, maximum=None)
            return receipt
