"""Stable GitHub identities for the Jiusera owner and three renamed repositories."""
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
import errno
from http.client import HTTPException, IncompleteRead
import base64
import json
import re
import shutil
import socket
import ssl
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


OWNER_ID = 355684321
OWNERS = ('Jiusera', 'OpenAhoy')


class RepositoryUnavailable(Exception):
    def __init__(self, code='RELEASE_CHANNEL_UNAVAILABLE', *, http_status=None,
                 retryable=False, retry_at=None):
        super().__init__(code)
        self.code = code
        self.http_status = http_status
        self.retryable = retryable
        self.retry_at = retry_at


@dataclass(frozen=True)
class Repository:
    id: int
    suffix: str

    @property
    def aliases(self):
        return tuple(f'{owner}/{prefix}-{self.suffix}' for owner in OWNERS for prefix in OWNERS)

    @property
    def preferred(self):
        return self.aliases[0]

    @property
    def endpoint(self):
        return f'repositories/{self.id}'

    def accepts(self, name):
        return isinstance(name,str) and name.lower() in {alias.lower() for alias in self.aliases}

    def read(self, path='', *, fetch=None):
        return (fetch or api_json)(self.endpoint+path)

    def resolve(self, *, fetch=None):
        response = self.read(fetch=fetch)
        owner = response.get('owner') if isinstance(response,dict) else None
        name = response.get('full_name') if isinstance(response,dict) else None
        if (not isinstance(owner,dict) or response.get('id') != self.id or owner.get('id') != OWNER_ID
                or not self.accepts(name) or not isinstance(owner.get('login'),str)
                or owner['login'].lower() != name.split('/',1)[0].lower()):
            raise RepositoryUnavailable('RELEASE_IDENTITY_MISMATCH')
        return name

    def contents(self, name, ref, *, fetch=None, limit=32768):
        if name not in ('RELEASE.json','package-manifest.json') or not re.fullmatch(
                r'(?:[0-9a-f]{40}|v[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9})',ref):
            raise RepositoryUnavailable('RELEASE_CHANNEL_INVALID')
        value = self.read(f'/contents/{name}?ref={ref}',fetch=fetch)
        if (not isinstance(value,dict) or value.get('path')!=name or value.get('encoding')!='base64'
                or type(value.get('size')) is not int or not 0<value['size']<=limit
                or not isinstance(value.get('content'),str)):
            raise RepositoryUnavailable('RELEASE_CHANNEL_INVALID')
        try:
            decoded = base64.b64decode(value['content'].replace('\n',''),validate=True)
        except ValueError:
            raise RepositoryUnavailable('RELEASE_CHANNEL_INVALID') from None
        if len(decoded)!=value['size']:
            raise RepositoryUnavailable('RELEASE_CHANNEL_INVALID')
        return decoded


RELEASE = Repository(1456144456,'Releases')
COMPATIBILITY = Repository(1449965686,'Distribution')
FEEDBACK = Repository(1454945188,'Feedback')


class RefuseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RepositoryUnavailable('REDIRECT_REFUSED', http_status=code)


def _check_endpoint(endpoint):
    if not isinstance(endpoint,str) or not re.fullmatch(r'repositories/[0-9]+(?:/[A-Za-z0-9._/?=+-]+)?',endpoint):
        raise RepositoryUnavailable()


def authenticated_json(endpoint):
    _check_endpoint(endpoint)
    cli = shutil.which('gh')
    if not cli:
        raise RepositoryUnavailable()
    try:
        process = subprocess.run([cli,'api','--hostname','github.com',endpoint],
                                 stdin=subprocess.DEVNULL,capture_output=True,timeout=20)
        if process.returncode or len(process.stdout)>2*1024*1024:
            raise RepositoryUnavailable()
        value=json.loads(process.stdout)
    except (OSError,subprocess.SubprocessError,ValueError,RecursionError):
        raise RepositoryUnavailable() from None
    if not isinstance(value,dict):
        raise RepositoryUnavailable()
    return value


def _retry_at(raw, now):
    if type(raw) is not str:
        return None
    if re.fullmatch('[0-9]{1,10}', raw):
        return now + int(raw)
    try:
        date = parsedate_to_datetime(raw)
        return max(now, date.timestamp()) if date.tzinfo is not None else None
    except (ValueError, OverflowError, OSError):
        return None


def _http_failure(status, headers):
    now = time.time()
    retry_at = _retry_at(headers.get('Retry-After'), now)
    exhausted = headers.get('X-RateLimit-Remaining') == '0'
    if status == 429 or (status == 403 and (exhausted or retry_at is not None)):
        reset = headers.get('X-RateLimit-Reset', '')
        if exhausted and re.fullmatch('[0-9]{1,10}', reset):
            retry_at = max(retry_at or now, int(reset))
        return RepositoryUnavailable('RELEASE_RATE_LIMITED', http_status=status,
            retryable=True, retry_at=retry_at if retry_at is not None else now + 60)
    if status in (408, 500, 502, 503, 504):
        return RepositoryUnavailable('RELEASE_HTTP_TRANSIENT', http_status=status,
                                     retryable=True, retry_at=retry_at)
    code = 'AUTH_REQUIRED' if status == 401 else 'ACCESS_UNAVAILABLE' if status in (403, 404) else 'NON_SUCCESS_HTTP'
    return RepositoryUnavailable(code, http_status=status)


def _transport_failure(error):
    reason = error.reason if isinstance(error, URLError) else error
    if isinstance(reason, ssl.SSLError):
        return RepositoryUnavailable('TLS_FAILED')
    if isinstance(reason, socket.gaierror):
        return RepositoryUnavailable('NETWORK_DNS', retryable=reason.errno == socket.EAI_AGAIN)
    if isinstance(reason, TimeoutError):
        return RepositoryUnavailable('NETWORK_TIMEOUT', retryable=True)
    transient = isinstance(reason, (ConnectionResetError, ConnectionAbortedError,
                                    BrokenPipeError, IncompleteRead)) or (
        isinstance(reason, OSError) and reason.errno in (errno.ENETUNREACH, errno.EHOSTUNREACH))
    return RepositoryUnavailable('NETWORK_CONNECT', retryable=transient)


def api_json(endpoint, *, timeout=8, authenticated_fallback=True):
    _check_endpoint(endpoint)
    request = Request('https://api.github.com/'+endpoint,headers={'Accept':'application/vnd.github+json',
        'User-Agent':'Jiusera Update','Cache-Control':'no-cache, max-age=0','Pragma':'no-cache'})
    try:
        with build_opener(RefuseRedirect()).open(request,timeout=timeout) as response:
            raw=response.read(2*1024*1024+1)
            length=response.headers.get('Content-Length', '')
        if len(raw)>2*1024*1024:
            raise RepositoryUnavailable('CARRIER_LIMIT')
        if re.fullmatch('[0-9]{1,10}', length) and len(raw)<int(length):
            raise IncompleteRead(raw)
        value=json.loads(raw)
    except HTTPError as error:
        # Same GitHub resource and identity, using the existing official CLI
        # for the authenticated quota only. A permission or redirect failure
        # is never routed to a different repository.
        headers = error.headers or {}
        exhausted = error.code in (403,429) and headers.get('X-RateLimit-Remaining') == '0'
        error.close()
        if exhausted and authenticated_fallback:
            return authenticated_json(endpoint)
        raise _http_failure(error.code, headers) from None
    except (OSError,HTTPException) as error:
        raise _transport_failure(error) from None
    except (ValueError,RecursionError):
        raise RepositoryUnavailable('RELEASE_CHANNEL_INVALID') from None
    if not isinstance(value,dict):
        raise RepositoryUnavailable('RELEASE_CHANNEL_INVALID')
    return value


def market_repository(source):
    if not isinstance(source,str):
        raise RepositoryUnavailable()
    shorthand=source.removeprefix('https://github.com/').removesuffix('.git')
    for repository in (RELEASE,COMPATIBILITY):
        if repository.accepts(shorthand):
            return repository
    raise RepositoryUnavailable()
