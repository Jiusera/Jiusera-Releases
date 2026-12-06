"""Local routing preferences for domestic-platform clients."""
from hashlib import sha256
import os
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_optional, registry_path
from .own_connection_registry import container

HTTP_PLATFORMS = ('wechat_official_account', 'douyin')
BROWSER_PLATFORM = 'xiaohongshu'
PLATFORMS = (*HTTP_PLATFORMS, BROWSER_PLATFORM)
MODES = ('SYSTEM', 'DIRECT')
DEFAULT_MODE = 'DIRECT'


def _file(registry, *, browser=False):
    registry = Path(registry or registry_path()).absolute()
    scope = sha256(os.fsencode(registry)).hexdigest()[:24]
    # The old release validates all keys in its HTTP preferences. Keep that file rollback-compatible.
    suffix = '-xiaohongshu' if browser else ''
    return registry.parent / f'platform-network-{scope}{suffix}.json'


def _modes(path, platforms):
    saved = read_optional(path)
    if saved is None:
        return {}
    if (type(saved) is not dict or set(saved) != {'schema', 'modes'}
            or type(saved['schema']) is not int or saved['schema'] != 1
            or type(saved['modes']) is not dict
            or any(platform not in platforms or mode not in MODES for platform, mode in saved['modes'].items())):
        raise WCEError('PLATFORM_NETWORK_STATE_INVALID')
    return saved['modes']


def preference(registry, platform, mode=None):
    if platform not in PLATFORMS or mode is not None and mode not in MODES:
        raise WCEError('PLATFORM_NETWORK_OPTION_INVALID')
    browser = platform == BROWSER_PLATFORM
    platforms = (BROWSER_PLATFORM,) if browser else HTTP_PLATFORMS
    path = _file(registry, browser=browser)
    if mode is None:
        return _modes(path, platforms).get(platform, DEFAULT_MODE)
    if not os.path.lexists(path.parent):
        container(path.parent.parent, path.parent.name)
    with locked(path.with_suffix('.lock')):
        modes = _modes(path, platforms)
        if modes.get(platform) != mode:
            modes[platform] = mode
            atomic_write(path, {'schema': 1, 'modes': modes})
        return modes[platform]


def open_for(registry, platform, redirect_handler):
    """Resolve the saved mode before sending, without retrying on another route."""
    def open_request(request, *, timeout):
        direct = preference(registry, platform) == 'DIRECT'
        proxy = ProxyHandler({}) if direct else ProxyHandler()
        return build_opener(proxy, redirect_handler()).open(request, timeout=timeout)
    return open_request
