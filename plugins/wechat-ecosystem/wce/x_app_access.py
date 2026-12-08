"""App-only X credentials scoped to the registered developer app."""
import re
from threading import RLock

from .contracts import WCEError
from .own_connection_policy import locked
from .own_inline_crypto import NativeCrypto
from .x_keychain import XKeychain
from .x_platform import fingerprint


class AppBearerKeychain(XKeychain):
    service = 'com.readysteadyscience.openahoy.x.application-bearer.v1'
    label = 'Jiusera X application Bearer Token'


class AppAccess:
    def __init__(self, platform, *, crypto=NativeCrypto, keychain=AppBearerKeychain):
        self.platform = platform
        self.crypto_factory = crypto
        self.keychain_factory = keychain
        self.pending = None
        self.lock = RLock()

    @staticmethod
    def scope(account):
        if 'client_id' not in account:
            raise WCEError('X_APP_OWN_APPLICATION_REQUIRED')
        return fingerprint(['x-application-bearer', account['client_id']])

    def token(self, account):
        from .x_payer_removal import require_available
        scope = self.scope(account)
        require_available(self.platform,fingerprint(['x-phone-app',account['client_id']]))
        store = self.keychain_factory()
        with store.without_user_interaction():
            value = store.load(scope)
        if value is None:
            raise WCEError('X_APP_BEARER_REQUIRED')
        return value

    def remove(self, app):
        scope = self.scope(app)
        with self.lock:
            store = self.keychain_factory()
            with store.without_user_interaction():
                store.delete(scope)
            if self.pending is not None and self.pending[1] == scope:
                self.close()

    def close(self):
        with self.lock:
            if self.pending is not None:
                _, _, _, _, crypto, _, _, _ = self.pending
                self.pending = None
                crypto.close()

    def current_app(self, payer_route):
        selected, app = self.platform._desktop_payer_app()
        if selected != payer_route:
            raise WCEError('X_APP_BINDING_CHANGED')
        return app

    def panel(self, operation, connection_id=None, binding_revision=None, *, intent=None, envelope=None, payer_route=None):
        from .x_payer_removal import require_available, revision
        with locked(self.platform.root / 'connection.lock'), self.lock:
            owner = (connection_id, binding_revision) if connection_id is not None else (payer_route,)
            if operation == 'APP_BEARER_CANCEL':
                pending = self.pending
                if pending is None or pending[0] != owner or pending[2] != intent or pending[-1] != payer_route:
                    raise WCEError('X_APP_BEARER_CHALLENGE_MISMATCH')
                self.close()
                return {'state': 'CANCELLED'}
            if connection_id is None:
                app = self.current_app(payer_route)
            else:
                app = self.platform._connection(connection_id)
                if self.platform._binding_revision(app) != binding_revision:
                    raise WCEError('X_APP_BINDING_CHANGED')
                if payer_route is not None and self.current_app(payer_route)['client_id'] != app['client_id']:
                    raise WCEError('X_APP_BINDING_CHANGED')
            scope = self.scope(app)
            route = fingerprint(['x-phone-app',app['client_id']])
            require_available(self.platform,route)
            generation = revision(self.platform,route)
            if operation == 'APP_BEARER_STATUS':
                try:
                    self.token(app)
                except WCEError as exc:
                    if exc.code != 'X_APP_BEARER_REQUIRED':
                        raise
                    return {'state': 'NOT_CONFIGURED'}
                return {'state': 'CONFIGURED_UNVERIFIED'}
            if operation == 'APP_BEARER_BEGIN':
                self.close()
                crypto = self.crypto_factory()
                purpose = 'openahoy:x:application-bearer:v1:' + scope
                try:
                    challenge = crypto.begin(purpose)
                except Exception:
                    crypto.close()
                    raise
                self.pending = (owner, scope, challenge['intent'], self.platform.clock() + 90, crypto, purpose, generation, payer_route)
                return {'state': 'READY', 'purpose': purpose, 'challenge': challenge}
            pending = self.pending
            if pending is None or pending[:3] != (owner, scope, intent) or pending[-1] != payer_route:
                raise WCEError('X_APP_BEARER_CHALLENGE_MISMATCH')
            _, _, _, expires, crypto, purpose, original_generation, _ = pending
            try:
                if original_generation != generation:
                    raise WCEError('X_APP_BINDING_CHANGED')
                if self.platform.clock() >= expires:
                    raise WCEError('X_APP_BEARER_CHALLENGE_EXPIRED')
                actual_purpose, secret = crypto.decrypt({'intent': intent}, envelope)
                if actual_purpose != purpose or not re.fullmatch(
                        r'[A-Za-z0-9._~+%/=-]{1,4096}', secret.reveal_for_adapter()):
                    raise WCEError('X_APP_BEARER_INVALID')
                self.keychain_factory().put(scope, secret)
                return {'state': 'CONFIGURED_UNVERIFIED'}
            finally:
                self.close()
