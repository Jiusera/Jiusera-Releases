"""App-only official Douyin identity with a separate H5 handoff."""
from base64 import b64decode
from binascii import Error as Base64Error
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
from time import time
from urllib.error import HTTPError, URLError
from urllib.request import Request

from .contracts import WCEError
from .douyin_h5 import H5Handoff
from .openahoy_mcp_status import _NoRedirect
from .own_bootstrap_security import path_check
from .own_connection_policy import atomic_write, locked, read_optional, registry_path
from .own_connection_registry import container, prepare_default_registry
from .prepared_contracts import strict_validate
from .tools import schema

BASE = 'https://www.readysteadysound.com/jiusera/api/oauth/douyin'
TOOL = 'wce.ui.douyin.action'
OVERVIEW = 'wce.ui.management.overview'
PLATFORM = {'id': 'douyin', 'name': '抖音', 'account_noun': '抖音账号',
            'account_id_label': 'OpenID', 'settings_supported': False, 'binding_supported': False}
CONNECTION = re.compile(r'douyin-[a-f0-9]{32}')
POST_SCOPES = ('aweme.share', 'h5.share', 'open.get.ticket')
# Legacy H5 staging and pre-capability Studio use this website upload boundary.
MAX_POST_BYTES = 128 * 1024 * 1024
H5_VIDEO_MIME = {'mp4': 'video/mp4', 'mov': 'video/quicktime'}
SPEC = schema({'operation': {'type': 'string', 'enum': ['BEGIN', 'BEGIN_PROFILE', 'STATUS', 'CANCEL', 'CHECK_POST', 'H5_PREPARE', 'H5_STATUS']}},
              {'connection_id': {'type': 'string', 'pattern': '^douyin-[a-f0-9]{32}$'},
               'receipt_id': {'type': 'string', 'pattern': '^[a-f0-9]{32}$'},
               'close_on_saved': {'type': 'boolean', 'const': True},
               'confirm': {'type': 'boolean'},
               'media': schema({'sha256': {'type': 'string', 'pattern': '^[a-f0-9]{64}$'},
                                'bytes': {'type': 'integer', 'minimum': 12, 'maximum': MAX_POST_BYTES},
                                'format': {'type': 'string', 'enum': ['mp4']}})})
TX = re.compile(r'[A-Za-z0-9_-]{43}')
BODY_LIMIT = 72 * 1024
MAX_AVATAR = 48 * 1024


class Broker:
    def __init__(self, *, base=BASE, opener=None, registry=None):
        from .domestic_network import open_for
        self.base = base
        self.open = opener or open_for(registry, 'douyin', _NoRedirect)

    def request(self, action, body, proof):
        url = self.base + '/' + action
        request = Request(url, method='POST', data=json.dumps(body).encode(), headers={
            'Content-Type': 'application/json', 'Accept': 'application/json',
            'Authorization': 'Bearer ' + proof})
        try:
            with self.open(request, timeout=20 if action.startswith('h5/') else 4) as response:
                payload = response.read(BODY_LIMIT + 1)
            if len(payload) > BODY_LIMIT:
                raise WCEError('DOUYIN_BROKER_INVALID')
            result = json.loads(payload)
        except HTTPError as exc:
            with exc:
                if action == 'start' and body == {'close_on_saved': True} and exc.code == 400:
                    try:
                        if json.loads(exc.read(256)) == {'status': 'UNAVAILABLE'}:
                            return {'status': 'CLOSE_OPTION_UNSUPPORTED'}
                    except (OSError, ValueError):
                        pass
                if action == 'confirm-saved' and exc.code in (400,404):
                    return {'status': 'CLOSE_OPTION_UNSUPPORTED'}
                if not action.startswith('h5/') or exc.code not in {403, 404, 409, 503}:
                    raise WCEError('DOUYIN_BROKER_UNAVAILABLE') from None
                try:
                    payload = exc.read(BODY_LIMIT + 1)
                except OSError:
                    raise WCEError('DOUYIN_BROKER_UNAVAILABLE') from None
                try:
                    result = json.loads(payload) if len(payload) <= BODY_LIMIT else None
                except (ValueError, RecursionError):
                    result = None
        except (OSError, URLError) as exc:
            raise WCEError('DOUYIN_BROKER_UNAVAILABLE') from None
        except (ValueError, RecursionError) as exc:
            raise WCEError('DOUYIN_BROKER_INVALID') from None
        if type(result) is not dict or type(result.get('status')) is not str:
            raise WCEError('DOUYIN_BROKER_INVALID')
        return result


def _identifier(value):
    return type(value) is str and re.fullmatch(r'[A-Za-z0-9._~+=/-]{1,160}', value) is not None


def _account(value):
    if type(value) is not dict or set(value) != {'application', 'open_id', 'nickname', 'verified_at'}:
        raise WCEError('DOUYIN_IDENTITY_INVALID')
    if not _identifier(value['application']) or not _identifier(value['open_id']):
        raise WCEError('DOUYIN_IDENTITY_INVALID')
    name = value['nickname']
    if name is not None and (type(name) is not str or not 1 <= len(name) <= 80 or not name.isprintable()):
        raise WCEError('DOUYIN_IDENTITY_INVALID')
    if type(value['verified_at']) is not int or not 0 < value['verified_at'] < 2**40:
        raise WCEError('DOUYIN_IDENTITY_INVALID')
    return value


def _connection_id(account):
    raw = json.dumps([account['application'], account['open_id']], separators=(',', ':')).encode()
    return 'douyin-' + sha256(raw).hexdigest()[:32]


def _avatar(value):
    if type(value) is not dict or set(value) != {'mime', 'data'}:
        return None
    mime, encoded = value['mime'], value['data']
    if type(encoded) is not str or not 0 < len(encoded) <= MAX_AVATAR * 4 // 3:
        return None
    try:
        data = b64decode(encoded, validate=True)
    except (ValueError, Base64Error):
        return None
    if ((mime == 'image/png' and data.startswith(b'\x89PNG\r\n\x1a\n'))
            or (mime == 'image/jpeg' and data.startswith(b'\xff\xd8\xff'))
            or (mime == 'image/webp' and data.startswith(b'RIFF') and data[8:12] == b'WEBP')):
        return value
    return None


class DouyinBinding:
    def __init__(self, registry, *, broker=None, enabled=None, clock=time, keychain=None):
        self.registry = Path(registry or registry_path()).absolute()
        scope = sha256(os.fsencode(self.registry)).hexdigest()[:24]
        self.root = self.registry.parent / ('douyin-' + scope)
        self.broker = broker or Broker(registry=self.registry)
        self.enabled = True if enabled is None else enabled
        self.clock = clock
        self.keychain = keychain
        self.binding_scope = sha256(b'douyin-binding:' + os.fsencode(self.registry)).hexdigest()
        self.pending = None
        self.authorized = {}

    def _read(self):
        if not os.path.lexists(self.root):
            return {}
        path_check(self.root, True)
        value = read_optional(self.root / 'accounts.json', 262144)
        if value is None:
            return {}
        if type(value) is not dict or set(value) != {'schema', 'accounts'} or value['schema'] != 1:
            raise WCEError('DOUYIN_REGISTRY_INVALID')
        rows = value['accounts']
        if type(rows) is not dict or any(_connection_id(_account(row)) != cid for cid, row in rows.items()):
            raise WCEError('DOUYIN_REGISTRY_INVALID')
        return rows

    def overview(self):
        rows = []
        for cid, account in self._read().items():
            try:
                avatar = _avatar(read_optional(self.root / (cid + '-avatar.json'), BODY_LIMIT))
            except (WCEError, OSError, EOFError):
                avatar = None
            rows.append({'platform_id': 'douyin', 'connection_id': cid, 'account_id': cid,
                         'state': 'BOUND_IDLE', 'authorization': {'state': 'IDENTITY_ONLY'},
                         'presentation': {'display_name': account['nickname'], 'avatar': avatar},
                         'masked_open_id': '…' + account['open_id'][-6:],
                         'last_verified_at': account['verified_at']})
        return rows

    def _save(self, account, avatar=None):
        if self.registry == registry_path():
            prepare_default_registry()
        container(self.registry.parent, self.root.name)
        cid = _connection_id(account)
        with locked(self.root / 'accounts.lock'):
            accounts = self._read()
            existing = accounts.get(cid)
            if not existing or account['verified_at'] >= existing['verified_at']:
                if existing and account['nickname'] is None:
                    account = dict(account, nickname=existing['nickname'])
                if avatar:
                    atomic_write(self.root / (cid + '-avatar.json'), avatar, BODY_LIMIT)
                accounts[cid] = account
                atomic_write(self.root / 'accounts.json', {'schema': 1, 'accounts': accounts}, 262144)
        return cid

    def _binding_record(self, keychain):
        item = keychain.load(self.binding_scope)
        raw = item.reveal_for_adapter() if item else 'idle'
        if raw == 'idle':
            return None
        parts = raw.split('.')
        if len(parts) == 4:
            parts.append('0')
        if len(parts) != 5:
            raise WCEError('DOUYIN_BINDING_STORAGE_UNAVAILABLE')
        tx, proof, expires, target, close = parts
        if (not TX.fullmatch(tx) or not TX.fullmatch(proof) or not re.fullmatch(r'[0-9]{1,12}', expires)
                or (target and not CONNECTION.fullmatch(target)) or close not in ('0','1')):
            raise WCEError('DOUYIN_BINDING_STORAGE_UNAVAILABLE')
        return tx, proof, int(expires), target, close

    def action(self, operation, connection='', receipt_id='', close_on_saved=False):
        starting = operation in {'BEGIN', 'BEGIN_PROFILE'}
        if not self.enabled:
            return {'status': 'NOT_CONFIGURED'}
        if self.keychain is None:
            return self._action(operation, connection, receipt_id, close_on_saved)
        lock_path = self.root / 'binding.lock'
        if starting:
            if self.registry == registry_path():
                prepare_default_registry()
            container(self.registry.parent, self.root.name)
        elif not lock_path.is_file():
            return {'status': 'IDLE'}
        with locked(lock_path):
            try:
                keychain = self.keychain()
                self.pending = self._binding_record(keychain)
                if starting and self.pending is None:
                    # Check that this workspace can retain a receipt before asking the website to start.
                    keychain.replace(self.binding_scope, 'idle')
            except WCEError:
                return {'status': 'BINDING_STORAGE_UNAVAILABLE'}

            def save_pending(pending):
                try:
                    value = '.'.join(map(str, pending)) if pending else 'idle'
                    keychain.replace(self.binding_scope, value)
                except WCEError:
                    raise WCEError('DOUYIN_BINDING_STORAGE_UNAVAILABLE') from None
                self.pending = pending

            return self._action(operation, connection, receipt_id, close_on_saved, save_pending)

    def _action(self, operation, connection, receipt_id, close_on_saved, save_pending=None):
        if save_pending is None:
            def save_pending(value):
                self.pending = value
        starting = operation in {'BEGIN', 'BEGIN_PROFILE'}
        if operation == 'BEGIN_PROFILE' and (not CONNECTION.fullmatch(connection) or connection not in self._read()):
            return {'status': 'ACCOUNT_MISMATCH'}
        if receipt_id and self.pending and sha256(self.pending[0].encode()).hexdigest()[:32] != receipt_id:
            return {'status': 'RECEIPT_MISMATCH'}
        if self.pending and self.clock() >= self.pending[2]:
            save_pending(None)
            if not starting:
                return {'status': 'EXPIRED'}
        if starting and not self.pending:
            proof = secrets.token_urlsafe(32)
            close = '1' if close_on_saved else '0'
            body = {'profile': connection} if connection else {'close_on_saved': True} if close_on_saved else {}
            reply = self.broker.request('start', body, proof)
            if close_on_saved and reply['status'] == 'CLOSE_OPTION_UNSUPPORTED':
                close = '0'
                reply = self.broker.request('start', {}, proof)
            if reply['status'] in {'PROFILE_NOT_CONFIGURED', 'PROFILE_TARGET_NOT_ALLOWED', 'REQUEST_MODE_CONFLICT'}:
                return {'status': reply['status']}
            tx, expires = reply.get('transaction'), reply.get('expires_at')
            now = self.clock()
            if (reply['status'] != 'PENDING' or type(tx) is not str or TX.fullmatch(tx) is None
                    or type(expires) is not int or not now < expires <= now + 901):
                raise WCEError('DOUYIN_BROKER_INVALID')
            save_pending((tx, proof, expires, connection, close))
        if not self.pending:
            return {'status': 'IDLE'}
        tx, proof, expires, target, close = self.pending
        handle = {'receipt_id': sha256(tx.encode()).hexdigest()[:32], 'expires_at': expires,
                  'target_connection_id': target or None}
        if starting:
            if target != connection:
                return {'status': 'PENDING_OTHER'}
            return {'status': 'PENDING', **handle,
                    'authorization_url': self.broker.base + '/authorize?transaction=' + tx}
        if operation == 'CANCEL':
            save_pending(None)  # A late result may never bind here after cancellation.
            try:
                self.broker.request('cancel', {'transaction': tx}, proof)
            except WCEError:
                pass
            return {'status': 'CANCELLED'}
        try:
            reply = self.broker.request('status', {'transaction': tx}, proof)
        except WCEError as error:
            if error.code not in {'DOUYIN_BROKER_UNAVAILABLE','DOUYIN_BROKER_INVALID'}:
                raise
            return {'status': 'PENDING', **handle, 'read_unavailable': True}
        state = reply['status']
        if state in {'PENDING', 'EXCHANGING'}:
            return {'status': 'PENDING', **handle}
        if state == 'VERIFIED':
            value = reply.get('account')
            if type(value) is not dict:
                raise WCEError('DOUYIN_IDENTITY_INVALID')
            account = value.copy()
            avatar = _avatar(account.pop('avatar', None))
            _account(account)
            if target and _connection_id(account) != target:
                save_pending(None)
                return {'status': 'ACCOUNT_MISMATCH'}
            cid = self._save(account, avatar if target else None)
            self.authorized[cid] = (tx, proof, expires)
            if close == '1':
                stored = self._read().get(cid)
                if not stored or stored['verified_at'] < account['verified_at']:
                    raise WCEError('DOUYIN_BINDING_STORAGE_UNAVAILABLE')
                try:
                    ack = self.broker.request('confirm-saved', {'transaction': tx,'connection_id': cid}, proof)
                    acknowledged = ack['status'] in {'LOCAL_SAVED','CLOSE_OPTION_UNSUPPORTED'}
                except WCEError:
                    acknowledged = False
                if not acknowledged:
                    return {'status': 'SAVED_PENDING_CONFIRMATION', **handle, 'connection_id': cid}
            save_pending(None)
            if target:
                found = int(bool(account['nickname'])) + int(bool(avatar))
                return {'status': ('PROFILE_UNAVAILABLE', 'PROFILE_PARTIAL', 'PROFILE_UPDATED')[found],
                        'connection_id': cid}
            return {'status': 'BOUND', 'connection_id': cid}
        if state in {'DENIED', 'EXPIRED', 'CANCELLED', 'UNAVAILABLE', 'NOT_AUTHORIZED',
                     'SCOPE_MISSING', 'QUOTA', 'ACCOUNT_MISMATCH'}:
            save_pending(None)
            return {'status': state}
        raise WCEError('DOUYIN_BROKER_INVALID')

    def check_post(self, connection, media):
        """Check the selected local identity and media descriptor before any provider handoff."""
        account = self._read().get(connection)
        if not account:
            return {'status': 'ACCOUNT_MISMATCH', 'sent': False}
        return {
            'status': 'PREFLIGHT_OK',
            'verification': 'LOCAL_PREFLIGHT',
            'connection_id': connection,
            'media_sha256': media['sha256'],
            'required_scopes': list(POST_SCOPES),
            'sent': False,
        }


class DouyinRouter:
    def __init__(self, inner, registry, binding=None, handoff=None):
        from .own_keychain import NativeKeychain
        self.inner = inner
        self.douyin = binding or DouyinBinding(registry, keychain=NativeKeychain)
        self.handoff = handoff or H5Handoff(self.douyin)

    def __getattr__(self, name):
        return getattr(self.inner, name)

    @property
    def _inline_probe_meta(self):
        return self.inner._inline_probe_meta

    @_inline_probe_meta.setter
    def _inline_probe_meta(self, value):
        self.inner._inline_probe_meta = value

    def list_tools(self):
        return self.inner.list_tools() + [{
            'name': TOOL, 'title': '抖音账号与网页投稿',
            'description': 'App-only official Douyin account binding, media preflight and H5 scan handoff.',
            'inputSchema': SPEC, 'outputSchema': {'type': 'object'},
            'annotations': {'destructiveHint': False, 'openWorldHint': True},
            '_meta': {'ui': {'visibility': ['app']}},
        }]

    def call(self, name, args):
        if name == TOOL:
            strict_validate(args, SPEC)
            operation = args['operation']
            connection = args.get('connection_id', '')
            receipt_id = args.get('receipt_id', '')
            close = args.get('close_on_saved', False)
            if receipt_id and operation not in {'STATUS', 'CANCEL'}:
                raise WCEError('DOUYIN_IDENTITY_INVALID')
            if close and operation != 'BEGIN':
                raise WCEError('DOUYIN_IDENTITY_INVALID')
            if operation in {'CHECK_POST', 'H5_PREPARE', 'H5_STATUS'}:
                if (not connection or 'media' not in args or
                        ('confirm' in args) != (operation == 'H5_PREPARE') or
                        (operation == 'H5_PREPARE' and args['confirm'] is not True)):
                    raise WCEError('DOUYIN_POST_INPUT_REQUIRED')
                if operation == 'CHECK_POST':
                    return self.douyin.check_post(connection, args['media'])
                return self.handoff.operate(operation, connection, args['media'])
            if 'media' in args or 'confirm' in args or (connection and operation != 'BEGIN_PROFILE'):
                raise WCEError('DOUYIN_IDENTITY_INVALID')
            return self.douyin.action(operation, connection, receipt_id, close)
        value = self.inner.call(name, args)
        if name == OVERVIEW:
            from .own_settings_protocol import read_platform_overview
            rows, status = read_platform_overview(self.douyin.overview)
            value['platforms'].append(dict(PLATFORM, douyin_login_supported=self.douyin.enabled))
            value.setdefault('platform_reads', {})['douyin'] = status
            value['connections'].extend(rows or [])
        return value
