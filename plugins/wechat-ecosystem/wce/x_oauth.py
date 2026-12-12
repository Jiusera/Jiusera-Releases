"""Ephemeral, one-use loopback PKCE flow. Codes and verifier stay in memory."""
import base64
from contextlib import contextmanager
from hashlib import sha256
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import re
import secrets
import threading
import time
from urllib.parse import parse_qs, urlencode, urlsplit

from .contracts import WCEError
from . import x_spending
from .x_api import CALLBACK, SCOPES, XResponseUnknown, oauth_scope_name


def oauth_diagnostic(error, stage):
    details = {'stage':stage}
    if isinstance(error,XResponseUnknown):
        details['kind'] = error.kind
    elif isinstance(error,WCEError):
        match = re.fullmatch(r'X_HTTP_([1-5][0-9]{2})', error.code)
        if match:
            details.update(kind='HTTP_ERROR', http_status=int(match[1]))
        else:
            details['kind'] = 'RESPONSE_INVALID'
    else:
        details['kind'] = 'RESPONSE_INVALID'
    return details


def result_failure(snapshot):
    result = snapshot['result'] or {}
    diagnostic = result.get('diagnostic', {})
    stage = {'TOKEN_EXCHANGE':'换取授权令牌', 'IDENTITY_READ':'核对 X 账号身份',
             'TOKEN_VALIDATION':'校验授权令牌'}.get(diagnostic.get('stage'))
    if stage:
        reason = {'TIMEOUT':'网络超时', 'TRANSPORT_ERROR':'连接中断', 'RESPONSE_DECODE_ERROR':'响应无法解码',
                  'HTTP_ERROR':'X 返回错误', 'RESPONSE_INVALID':'响应未通过校验',
                  'SCOPES_MISSING':'缺少必需权限', 'SCOPES_UNEXPECTED':'返回权限与请求不一致',
                  'TOKEN_FORMAT_INVALID':'令牌格式异常', 'OFFLINE_TOKEN_MISSING':'缺少续期令牌'}.get(
                      diagnostic.get('kind'), '结果未确认')
        status = diagnostic.get('http_status')
        if type(status) is int and 100<=status<=599:
            reason += f' · HTTP {status}'
        return f'{stage}失败（{reason}）。本机未确认保存，请返回 Jiusera 核对。'
    return {
        'X_AUTHORIZATION_ACCOUNT_MISMATCH':'X 返回的账号与所选运营号不同，原授权已保留。',
        'X_SELECT_EXISTING_ACCOUNT':'X 返回的是已绑定账号，请从该账号处重新绑定。',
        'X_AUTHORIZATION_DENIED':'已在 X 官方页面拒绝授权，原授权未更改。',
        'X_PAYER_SELECTION_CHANGED':'当前付款方或 App 已变化，本次授权未替换原账号。',
        'X_PAYER_SELECTION_REQUIRED':'当前开发者 App 未确认，本次授权未替换原账号。',
        'X_DESKTOP_APP_REQUIRED':'当前开发者 App 已不可用，本次授权未替换原账号。',
        'X_DESKTOP_APP_AMBIGUOUS':'当前开发者 App 不唯一，本次授权未替换原账号。',
        'X_BINDING_CHANGED':'原账号的授权已变化，本次授权未覆盖新的状态。',
        'X_CONNECTION_CHANGED':'原账号已变化，本次授权未覆盖新的状态。',
        'X_AUTHORIZATION_CANCELLED_OR_EXPIRED':'本次授权已取消或过期。',
        'X_AUTHORIZATION_SCOPES_INVALID':'X 授权令牌未通过校验，本机未保存本次授权。',
        'X_KEYCHAIN_ACCESS_REQUIRED':'本机钥匙串未能完成授权保存，请返回 Jiusera 核对。',
        'X_COST_OPTION_DISABLED':'本账号的身份核对开关已关闭，本机未保存本次授权。',
    }.get(result.get('error'),'本次授权没有确认保存。请返回 Jiusera 查看原账号状态。')


class OAuthIdentityError(WCEError):
    def __init__(self, error):
        super().__init__(error.code if isinstance(error,WCEError) else 'X_PROFILE_INVALID')
        self.diagnostic = oauth_diagnostic(error,'IDENTITY_READ')


class OAuthTokenValidationError(WCEError):
    def __init__(self, code, kind, *, missing_scopes=()):
        super().__init__(code)
        self.diagnostic = {'stage':'TOKEN_VALIDATION','kind':kind}
        if missing_scopes:
            self.diagnostic['missing_scopes'] = sorted(missing_scopes)


class AuthorizationAccountMismatch(WCEError):
    """Only validated public X handles may reach the panel's OAuth receipt."""
    def __init__(self, expected, returned):
        super().__init__('X_AUTHORIZATION_ACCOUNT_MISMATCH')
        self.handles = {key:value for key,value in (('expected_username',expected), ('returned_username',returned))
                        if isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_]{1,15}',value)}


class OAuthFlow:
    def __init__(self, client_id, api, finish, *, scopes=SCOPES, server_factory=ThreadingHTTPServer, clock=time.monotonic):
        self.client_id, self.api, self.finish, self.clock = client_id, api, finish, clock
        self.scopes = tuple(scopes)
        self.lock = threading.RLock()
        self.state = 'AWAITING_AUTHORIZATION'
        self.result = None
        self.expires = clock() + 300
        self._verifier = secrets.token_urlsafe(48)
        self._state = secrets.token_urlsafe(32)
        self._result_cookie = secrets.token_urlsafe(32)
        self._stop = threading.Event()
        self._terminal_at = None
        self._committed = False
        flow = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass  # request target contains the one-time authorization code.

            def do_GET(self):
                if self.headers.get('Host') != '127.0.0.1:62197':
                    self.send_error(400)
                    return
                try:
                    parsed = urlsplit(self.path)
                except ValueError:
                    self.send_error(400)
                    return
                if parsed.scheme or parsed.netloc or parsed.fragment:
                    self.send_error(400)
                    return
                if parsed.path == '/x/done' and not parsed.query:
                    from .result_surface_ui import result_page
                    expected='jiusera_x_result='+flow._result_cookie
                    cookies=(item.strip() for item in (self.headers.get('Cookie') or '').split(';'))
                    own_result=any(hmac.compare_digest(item,expected) for item in cookies if item.isascii())
                    snapshot=flow.snapshot()
                    saved=own_result and snapshot['state']=='BOUND' and flow._committed
                    nonce=secrets.token_urlsafe(18)
                    failure=result_failure(snapshot if own_result else {'result':None})
                    raw=result_page(nonce,title='Jiusera · X',saved=saved,failure=failure)
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/html; charset=utf-8')
                    self.send_header('Content-Length', str(len(raw)))
                    self.send_header('Content-Security-Policy', f"default-src 'none'; style-src 'nonce-{nonce}'; "
                                     f"script-src 'nonce-{nonce}'; img-src data:; font-src data:; frame-ancestors 'none'")
                    self.send_header('Cache-Control', 'no-store')
                    self.send_header('Referrer-Policy','no-referrer')
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                if parsed.path != '/x/callback' or len(parsed.query) > 8192:
                    self.send_error(404)
                    return
                try:
                    values = parse_qs(parsed.query, strict_parsing=True, keep_blank_values=True,
                                      max_num_fields=3)
                except ValueError:
                    self.send_error(400)
                    return
                if (set(values) not in ({'code', 'state'}, {'error', 'state'}) or
                        any(len(v) != 1 or not v[0] for v in values.values())):
                    self.send_error(400)
                    return
                if not flow.consume(values):
                    self.send_error(400)
                    return
                self.send_response(303)
                self.send_header('Location', '/x/done')
                self.send_header('Set-Cookie','jiusera_x_result='+flow._result_cookie+
                                 '; Path=/x/done; HttpOnly; SameSite=Lax; Max-Age=15')
                self.send_header('Cache-Control', 'no-store')
                self.send_header('Referrer-Policy', 'no-referrer')
                self.end_headers()

        try:
            self.server = server_factory(('127.0.0.1', 62197), Handler)
        except OSError:
            raise WCEError('X_CALLBACK_PORT_BUSY') from None
        self.server.timeout = 0.2
        self.thread = threading.Thread(target=self._serve, name='OpenAhoy-X-OAuth', daemon=True)
        self.thread.start()

    def authorization_url(self):
        challenge = base64.urlsafe_b64encode(sha256(self._verifier.encode()).digest()).rstrip(b'=').decode()
        return 'https://x.com/i/oauth2/authorize?' + urlencode({
            'response_type': 'code', 'client_id': self.client_id, 'redirect_uri': CALLBACK,
            'scope': ' '.join(map(oauth_scope_name, self.scopes)), 'state': self._state,
            'code_challenge': challenge, 'code_challenge_method': 'S256'})

    def consume(self, values):
        with self.lock:
            if (self.state != 'AWAITING_AUTHORIZATION' or self.clock() >= self.expires or
                    not hmac.compare_digest(values['state'][0], self._state)):
                return False
            self.state = 'EXCHANGING'
            verifier = self._verifier
        result, state = None, 'FAILED'
        exchange = False
        try:
            if 'error' in values:
                result, state = {'error': 'X_AUTHORIZATION_DENIED'}, 'DENIED'
            else:
                exchange = True
                with x_spending.request(self.api, 'authorization_code', self.client_id):
                    tokens = self.api.exchange(self.client_id, values['code'][0], verifier)
                exchange = False
                result = self.finish(self.client_id, tokens, self.commit_guard)
                if not self._committed:
                    raise WCEError('X_AUTHORIZATION_RESULT_UNKNOWN')
                state = 'BOUND'
        except AuthorizationAccountMismatch as error:
            result = {'error':error.code, **error.handles}
        except (OAuthIdentityError, OAuthTokenValidationError) as error:
            result = {'error':error.code,'diagnostic':error.diagnostic}
        except WCEError as error:
            result = {'error': error.code}
            if exchange:
                result['diagnostic'] = oauth_diagnostic(error,'TOKEN_EXCHANGE')
        except Exception as error:
            result = {'error': 'X_AUTHORIZATION_RESULT_UNKNOWN'}
            if exchange:
                result['diagnostic'] = oauth_diagnostic(error,'TOKEN_EXCHANGE')
        finally:
            verifier = ''
            with self.lock:
                if self.state != 'CANCELLED':
                    self.state, self.result = state, result
                self._verifier = self._state = ''
                self._terminal_at = self.clock()
        return True

    @contextmanager
    def commit_guard(self):
        with self.lock:
            if self.state != 'EXCHANGING' or self._stop.is_set() or self.clock() >= self.expires:
                raise WCEError('X_AUTHORIZATION_CANCELLED_OR_EXPIRED')
            yield
            self._committed = True

    def snapshot(self):
        with self.lock:
            if self.state == 'AWAITING_AUTHORIZATION' and self.clock() >= self.expires:
                self.state = 'EXPIRED'
                self._verifier = self._state = ''
                self._stop.set()
            return {'state': self.state, 'result': self.result}

    def _serve(self):
        try:
            while not self._stop.is_set():
                if self.clock() >= self.expires or (self._terminal_at is not None and self.clock() > self._terminal_at + 10):
                    self.snapshot()
                    break
                self.server.handle_request()
        finally:
            self.server.server_close()

    def close(self):
        # Fence only the short credential commit, not the outbound HTTP exchange.
        with self.lock:
            if not self._committed and self.state in {'AWAITING_AUTHORIZATION', 'EXCHANGING'}:
                self.state = 'CANCELLED'
            self._verifier = self._state = ''
            self._stop.set()
        if threading.current_thread() is not self.thread:
            self.thread.join(timeout=1)
        return self.snapshot()['state']
