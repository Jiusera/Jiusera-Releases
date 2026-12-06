"""Read the published OpenAhoy stable channel and corroborate its Git tag."""
import json
from http.client import HTTPException
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import sys
from threading import Lock
import time
from urllib import request
from urllib.parse import urlsplit

from . import github_repository
from . import website_release
from .github_repository import RELEASE, RepositoryUnavailable

REPOSITORY = RELEASE.preferred
REMOTE = 'https://github.com/' + REPOSITORY + '.git'
RELEASES = 'https://github.com/' + REPOSITORY + '/releases'
LATEST_MANIFEST_URL = RELEASES + '/latest/download/RELEASE.json'
PLUGIN = 'wechat-ecosystem'
PUBLIC_MARKET = 'openahoy-distribution'
MAX_ASSET = 128 * 1024 * 1024
SHA = re.compile(r'[0-9a-f]{64}')
VERSION = re.compile(r'(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\Z')
TAG = re.compile(r'refs/tags/v((?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8}))(\^\{\})?\Z')
OID = re.compile(r'[0-9a-f]{40}(?:[0-9a-f]{24})?\Z')
DISCOVERY_TIMEOUT = 27
DISCOVERY_RETRIES = 2
_release_limit_lock = Lock()
_release_limit = None


class UpdateCheckUnavailable(Exception):
    def __init__(self, code='UNAVAILABLE'):
        self.code = code
        super().__init__(code)


def _failure(stderr):
    # Only finite categories leave this process. Raw stderr is never logged.
    text = stderr.decode('utf-8', errors='replace').lower()
    for words, code in [
        (('could not resolve host', 'name resolution'), 'NETWORK_DNS'),
        (('timed out', 'timeout'), 'NETWORK_TIMEOUT'),
        (('could not read username', 'terminal prompts disabled'), 'AUTH_REQUIRED'),
        (('repository not found', 'authentication failed', 'error: 401', 'error: 403'), 'ACCESS_UNAVAILABLE'),
        (('certificate', 'ssl peer'), 'TLS_FAILED'),
        (('redirect', 'redirection'), 'REDIRECT_REFUSED'),
        (('failed to connect', 'connection refused', 'network is unreachable'), 'NETWORK_CONNECT')]:
        if any(word in text for word in words):
            return code
    return 'GIT_FAILED'


def _git(arguments, timeout):
    # A protocol carrier bound, not an account/publication/release-count quota.
    maximum = 1024 * 1024
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith('GIT_')}
    # Finder-launched hosts need not inherit the shell's proxy variables. Git
    # does not consult macOS System Settings itself. Adopt that existing route
    # only for this child, respecting explicit proxy/direct settings and bypass.
    if sys.platform == 'darwin' and not any(
            key.lower() in {'http_proxy', 'https_proxy', 'all_proxy'}
            for key in environment):
        # getproxies() alone treats a lone no_proxy as a complete environment
        # proxy configuration, hiding macOS's static proxy. Read it explicitly.
        proxies = request.getproxies_macosx_sysconf()
        if not (request.proxy_bypass_environment('github.com') or
                request.proxy_bypass_macosx_sysconf('github.com')):
            for scheme in ('http', 'https'):
                if proxies.get(scheme):
                    environment[scheme + '_proxy'] = proxies[scheme]
    environment.update(GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='Never',
        GIT_ASKPASS='/usr/bin/false', SSH_ASKPASS='/usr/bin/false')
    command = ['/usr/bin/git', '-c', 'credential.interactive=false',
               '-c', 'credential.helper=', '-c', 'http.extraHeader=',
               '-c', 'http.extraHeader=Cache-Control: no-cache',
               '-c', 'core.askPass=/usr/bin/false', '-c', 'http.followRedirects=false',
               '-c', 'http.sslVerify=true', '-c', 'protocol.allow=never',
               '-c', 'protocol.https.allow=always',
               '-c', 'http.' + REMOTE + '.sslVerify=true',
               '-c', 'http.' + REMOTE + '.followRedirects=false',
               'ls-remote', *arguments]
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, cwd=Path(__file__).resolve().parent,
        env=environment, start_new_session=True)
    deadline = time.monotonic() + timeout
    output = bytearray()
    diagnostic = bytearray()
    reaped = False
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ, 'stdout')
            selector.register(process.stderr, selectors.EVENT_READ, 'stderr')
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise UpdateCheckUnavailable('PROCESS_TIMEOUT')
                events = selector.select(remaining)
                if not events:
                    raise UpdateCheckUnavailable('PROCESS_TIMEOUT')
                for key, _ in events:
                    block = os.read(key.fileobj.fileno(), 16384)
                    if not block:
                        selector.unregister(key.fileobj); continue
                    if key.data == 'stdout':
                        output.extend(block)
                        if len(output) > maximum:
                            raise UpdateCheckUnavailable('CARRIER_LIMIT')
                    elif len(diagnostic) < 65536:
                        diagnostic.extend(block[:65536-len(diagnostic)])
        code = process.wait(timeout=max(0.001, deadline-time.monotonic()))
        reaped = True
        if code != 0:
            raise UpdateCheckUnavailable(_failure(diagnostic))
        return bytes(output)
    finally:
        # Reap the exact new process group, including a timed-out Git helper.
        if not reaped:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.stdout.close()
        process.stderr.close()
        process.wait()


def _version(value):
    if type(value) is not str or VERSION.fullmatch(value) is None:
        raise UpdateCheckUnavailable('INVALID_VERSION')
    return tuple(int(part) for part in value.split('.'))


def release_metadata(raw, version):
    """Validate the same public payload identity for discovery and download."""
    try:
        if len(raw) > 32768:
            raise ValueError()
        metadata = json.loads(raw)
        filename = f'openahoy-{version}-macos-arm64.zip'
        name = metadata.get('repository') if isinstance(metadata,dict) else None
        if not RELEASE.accepts(name):
            raise ValueError()
        expected = {'schema': 1, 'product': 'OpenAhoy', 'version': version, 'tag': 'v' + version,
                    'plugin': PLUGIN, 'platform': 'macos-arm64',
                    'marketplace': PUBLIC_MARKET, 'marketplace_source': f'https://github.com/{name}.git',
                    'plugin_path': './plugins/' + PLUGIN, 'asset': filename,
                    'asset_url': f'https://github.com/{name}/releases/download/v{version}/{filename}',
                    'contains_user_accounts': False}
        size = metadata.get('size') if type(metadata) is dict else None
        if (type(size) is not int or not 0 < size <= MAX_ASSET
                or type(metadata.get('schema')) is not int
                or metadata.get('contains_user_accounts') is not False
                or any(metadata.get(key) != value for key, value in expected.items())
                or any(type(metadata.get(key)) is not str or not SHA.fullmatch(metadata[key])
                       for key in ('sha256', 'package_manifest_sha256'))
                or type(metadata.get('payload_count')) is not int or metadata['payload_count'] < 1):
            raise ValueError()
        return metadata
    except (ValueError, TypeError, RecursionError):
        raise UpdateCheckUnavailable('RELEASE_CHANNEL_INVALID') from None


class StableRedirect(request.HTTPRedirectHandler):
    def __init__(self):
        self.version = None

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            target = urlsplit(newurl)
        except ValueError:
            raise UpdateCheckUnavailable('REDIRECT_REFUSED') from None
        official = f'/{REPOSITORY}/releases/download/v'
        if target.scheme == 'https' and target.netloc == 'github.com' and req.full_url == LATEST_MANIFEST_URL:
            version = target.path.removeprefix(official).removesuffix('/RELEASE.json')
            if (target.path == official + version + '/RELEASE.json'
                    and VERSION.fullmatch(version) and not target.query and not target.fragment):
                self.version = version
                return super().redirect_request(req, fp, code, msg, headers, newurl)
        if (self.version and req.full_url == f'{RELEASES}/download/v{self.version}/RELEASE.json'
                and target.scheme == 'https' and target.netloc in
                {'release-assets.githubusercontent.com', 'objects.githubusercontent.com'}):
            return super().redirect_request(req, fp, code, msg, headers, newurl)
        raise UpdateCheckUnavailable('REDIRECT_REFUSED')


def _read_release(url, redirect):
    probe = request.Request(url, headers={
        'Cache-Control': 'no-cache, max-age=0', 'Pragma': 'no-cache', 'User-Agent': 'OpenAhoy Update'})
    try:
        with request.build_opener(redirect).open(probe, timeout=5) as response:
            return response.read(32769)
    except (OSError, HTTPException):
        raise UpdateCheckUnavailable('RELEASE_CHANNEL_UNAVAILABLE') from None


def published_stable():
    redirect = StableRedirect()
    raw = _read_release(LATEST_MANIFEST_URL, redirect)
    if redirect.version is None:
        raise UpdateCheckUnavailable('RELEASE_CHANNEL_INVALID')
    return release_metadata(raw, redirect.version)


def pinned_release(version, revision, *, fetch=None):
    if type(revision) is not str or not re.fullmatch('[0-9a-f]{40}',revision):
        raise UpdateCheckUnavailable('INVALID_TAG_RESPONSE')
    try:
        return release_metadata(RELEASE.contents('RELEASE.json',revision,fetch=fetch),version)
    except RepositoryUnavailable:
        raise UpdateCheckUnavailable('RELEASE_CHANNEL_UNAVAILABLE') from None


def repository_tag(repository, version, *, fetch=None, discovery=False):
    _version(version)
    try:
        ref = repository.read('/git/ref/tags/v'+version,fetch=fetch)
        if ref.get('ref') != 'refs/tags/v'+version:
            raise ValueError()
        target = ref.get('object')
        for _ in range(4):
            sha = target.get('sha') if isinstance(target,dict) else None
            if type(sha) is not str or not re.fullmatch('[0-9a-f]{40}',sha):
                break
            if target.get('type') == 'commit':
                return sha
            if target.get('type') != 'tag':
                break
            tagged = repository.read('/git/tags/'+sha,fetch=fetch)
            if tagged.get('sha') != sha:
                break
            target = tagged.get('object')
    except RepositoryUnavailable:
        if discovery:
            raise
        raise UpdateCheckUnavailable('RELEASE_CHANNEL_CHANGED') from None
    except ValueError:
        raise UpdateCheckUnavailable('RELEASE_CHANNEL_CHANGED') from None
    raise UpdateCheckUnavailable('INVALID_TAG_RESPONSE')


def release_asset(release, name, size, checksum):
    rows = release.get('assets')
    matches = [row for row in rows if isinstance(row,dict) and row.get('name')==name] if isinstance(rows,list) else []
    if len(matches)!=1:
        raise UpdateCheckUnavailable('RELEASE_CHANNEL_CHANGED')
    row = matches[0]
    if (type(row.get('id')) is not int or row['id']<1 or type(row.get('size')) is not int or row['size']!=size
            or row.get('digest')!='sha256:'+checksum or row.get('state')!='uploaded'):
        raise UpdateCheckUnavailable('RELEASE_CHANNEL_CHANGED')
    return row['id']


def official_release(*, version=None, revision=None, fetch=None, observe=None):
    # The path starts with the immutable repository number. No old named URL,
    # redirect, search result, or attachment URL supplies trust.
    from hashlib import sha256
    try:
        canonical = RELEASE.resolve(fetch=fetch)
        if observe:
            observe('RELEASE_READ')
        published = RELEASE.read('/releases/latest' if version is None else '/releases/tags/v'+version,fetch=fetch)
        tag = published.get('tag_name')
        if (not isinstance(tag,str) or not tag.startswith('v') or published.get('draft') is not False
                or published.get('prerelease') is not False or (version is not None and tag!='v'+version)):
            raise UpdateCheckUnavailable('RELEASE_CHANNEL_INVALID')
        version = tag[1:]
        if observe:
            observe('TAG_READ')
        advertised = repository_tag(RELEASE,version,fetch=fetch,discovery=observe is not None)
        if revision is not None and advertised != revision:
            raise UpdateCheckUnavailable('RELEASE_CHANNEL_CHANGED')
        if observe:
            observe('MANIFEST_READ')
        raw = RELEASE.contents('RELEASE.json',advertised,fetch=fetch)
        metadata = release_metadata(raw,version)
        release_asset(published,'RELEASE.json',len(raw),sha256(raw).hexdigest())
        asset_id = release_asset(published,metadata['asset'],metadata['size'],metadata['sha256'])
        return metadata, advertised, canonical, asset_id
    except RepositoryUnavailable:
        if observe:
            raise
        raise UpdateCheckUnavailable('RELEASE_CHANNEL_UNAVAILABLE') from None


def _tag_revision(raw, version):
    if type(raw) is not bytes:
        raise UpdateCheckUnavailable('INVALID_TAG_RESPONSE')
    entries = {}
    try:
        for line in raw.decode('ascii').splitlines():
            oid, reference = line.split('\t')
            match = TAG.fullmatch(reference)
            if match is None or match[1] != version:
                continue
            if OID.fullmatch(oid) is None:
                raise UpdateCheckUnavailable('INVALID_TAG_RESPONSE')
            field = 'peeled' if match[2] else 'base'
            if field in entries and entries[field] != oid:
                raise UpdateCheckUnavailable('INVALID_TAG_RESPONSE')
            entries[field] = oid
        if not entries:
            raise UpdateCheckUnavailable('RELEASE_CHANNEL_CHANGED')
        if 'base' not in entries:
            raise UpdateCheckUnavailable('INVALID_TAG_RESPONSE')
        return entries.get('peeled', entries['base'])
    except (UnicodeError, ValueError):
        raise UpdateCheckUnavailable('INVALID_TAG_RESPONSE') from None


def _discovery_fetch(fetch, on_retry):
    deadline = time.monotonic() + DISCOVERY_TIMEOUT
    retries = DISCOVERY_RETRIES

    def read(endpoint):
        global _release_limit
        nonlocal retries
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise UpdateCheckUnavailable('PROCESS_TIMEOUT')
            try:
                if fetch is not None:
                    return fetch(endpoint)
                return github_repository.api_json(endpoint, timeout=min(8, remaining),
                                                   authenticated_fallback=False)
            except RepositoryUnavailable as error:
                if fetch is None and error.code == 'RELEASE_RATE_LIMITED':
                    with _release_limit_lock:
                        if _release_limit is None or error.retry_at >= _release_limit[0]:
                            _release_limit = error.retry_at, error.http_status
                delay = max(0.35 * (2 ** (DISCOVERY_RETRIES - retries)),
                            (error.retry_at or 0) - time.time())
                if not error.retryable or not retries or delay >= deadline - time.monotonic():
                    raise
                retries -= 1
                on_retry(error)
                time.sleep(delay)

    return read


def _discovery_diagnostic(error, phase, code):
    diagnostic = {'code': code, 'phase': phase}
    if isinstance(error, RepositoryUnavailable):
        if error.http_status is not None:
            diagnostic['http_status'] = error.http_status
        if error.retry_at is not None and error.retry_at > time.time():
            diagnostic['retry_at'] = int(error.retry_at + 0.999)
    return diagnostic


def _latest_result(base,installed,metadata,advertised,canonical,transport):
    latest=metadata['version']
    remote_version=_version(latest)
    state=('UPDATE_AVAILABLE' if remote_version>installed else
           'UP_TO_DATE' if remote_version==installed else 'DEVELOPMENT_AHEAD')
    return dict(base,state=state,latest_version=latest,tag='v'+latest,
                advertised_revision=advertised,package_manifest_sha256=metadata['package_manifest_sha256'],
                verified_repository=canonical,release_transport=transport,checked_at=int(time.time()))


def check(installed_version, *, runner=None, publisher=None, pinned=None, fetch=None, website_only=False):
    base = {'installed_version': installed_version, 'repository': REPOSITORY}
    phase = 'SOURCE_CHECK'
    recovered = None

    def observe(step):
        nonlocal phase
        phase = step

    def on_retry(error):
        nonlocal recovered
        recovered = _discovery_diagnostic(error, phase, error.code)

    try:
        installed = _version(installed_version)
        if website_only or (website_release.trust() and all(
                adapter is None for adapter in (runner,publisher,pinned,fetch))):
            try:
                meta, revision = website_release.read()
                return _latest_result(base,installed,meta,revision,REPOSITORY,'website')
            except website_release.WebsiteReleaseError as error:
                if website_only or not error.unavailable:
                    diagnostic={'phase':'WEBSITE_RELEASE','code':error.code}
                    if error.http_status is not None:
                        diagnostic['http_status']=error.http_status
                    return dict(base,state='CHECK_UNAVAILABLE',diagnostic=diagnostic)
        if runner is None and publisher is None and pinned is None:
            if fetch is None:
                with _release_limit_lock:
                    limit = _release_limit
                if limit is not None and limit[0] > time.time():
                    phase = 'RATE_LIMIT_WAIT'
                    raise RepositoryUnavailable('RELEASE_RATE_LIMITED', http_status=limit[1], retry_at=limit[0])
            metadata, advertised, canonical, _ = official_release(
                fetch=_discovery_fetch(fetch, on_retry), observe=observe)
        else:
            run = runner or _git
            # Git's insteadOf may rewrite even a fixed argv URL. Do not connect
            # unless Git reports the same exact source selected by this product.
            if run(['--get-url', REMOTE], 3).strip() != REMOTE.encode('ascii'):
                raise UpdateCheckUnavailable('SOURCE_REWRITTEN')
            phase = 'RELEASE_READ'
            metadata = (publisher or published_stable)()
            latest = metadata['version']
            _version(latest)
            phase = 'TAG_READ'
            tag_ref = 'refs/tags/v' + latest
            advertised = _tag_revision(run(['--tags', REMOTE, tag_ref, tag_ref + '^{}'], 12), latest)
            phase = 'RELEASE_READ'
            if (pinned or pinned_release)(latest, advertised) != metadata:
                raise UpdateCheckUnavailable('RELEASE_CHANNEL_CHANGED')
            canonical = REPOSITORY
        result = _latest_result(base,installed,metadata,advertised,canonical,'github')
        if recovered:
            result['retry_diagnostic'] = recovered
        return result
    except (UpdateCheckUnavailable, RepositoryUnavailable, OSError, subprocess.SubprocessError) as error:
        from .support_diagnostics import CODES
        code = (error.code if isinstance(error, (UpdateCheckUnavailable, RepositoryUnavailable)) and error.code in CODES else
                'GIT_UNAVAILABLE' if isinstance(error, FileNotFoundError) else
                'PROCESS_TIMEOUT' if isinstance(error, subprocess.TimeoutExpired) else 'LOCAL_PROCESS_ERROR')
        return dict(base, state='CHECK_UNAVAILABLE', diagnostic=_discovery_diagnostic(error, phase, code))
