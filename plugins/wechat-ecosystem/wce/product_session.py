"""App-only view of an independently verified Jiusera product session."""
import base64
import binascii
import re
from urllib.parse import urlsplit

from .prepared_contracts import strict_validate

TOOL = 'wce.ui.profile.session'
HANDLE = {'type': 'string', 'pattern': '^[a-zA-Z0-9_-]{16,96}$'}
FIELDS = {
    'session': {},
    'begin': {'mode': {'type': 'string', 'enum': ['login', 'register']}},
    'cancel': {'flow': HANDLE},
    'logout': {'revision': HANDLE},
}
SPEC = {'type': 'object', 'oneOf': [{
    'type': 'object', 'properties': {'action': {'type': 'string', 'const': action}, **fields},
    'required': ['action', *fields], 'additionalProperties': False,
} for action, fields in FIELDS.items()]}
DESCRIPTOR = {
    'name': TOOL, 'inputSchema': SPEC,
    'description': 'Jiusera workbench only. Check the current product session or perform an explicit sign-in or sign-out action.',
    '_meta': {'ui': {'visibility': ['app']}},
}
AVATAR = re.compile(r'data:image/(jpeg|png);base64,([A-Za-z0-9+/=]{1,32768})\Z')


def _avatar(value):
    match = AVATAR.fullmatch(value) if isinstance(value, str) else None
    if match:
        try:
            image = base64.b64decode(match[2], validate=True)
        except binascii.Error:
            return None
        magic = b'\xff\xd8\xff' if match[1] == 'jpeg' else b'\x89PNG\r\n\x1a\n'
        if image.startswith(magic):
            return value
    return None


def _authorization_url(value, provider):
    if not isinstance(value, str) or len(value) > 2048 or any(char.isspace() or ord(char) < 32 for char in value):
        return None
    try:
        url = urlsplit(value)
        if (url.scheme == 'https' and url.hostname and not url.username and not url.password
                and url.port in (None, 443) and not url.fragment and url.path.startswith('/')
                and '\\' not in value and 'https://' + url.netloc == provider.authorization_origin):
            return value
    except ValueError:
        pass
    return None


def read_or_act(provider, arguments):
    strict_validate(arguments, SPEC)
    if provider is None:
        return {'state': 'NOT_CONFIGURED'}
    try:
        value = provider.call(arguments)
        state = value.get('state')
        action = arguments['action']
        if state in ('GUEST', 'UNAVAILABLE', 'NOT_CONFIGURED'):
            return {'state': state}
        if state == 'AUTHENTICATED' and action == 'session':
            name, revision = value.get('display_name'), value.get('revision')
            if (isinstance(name, str) and name.strip() and len(name) <= 100
                    and isinstance(revision, str) and re.fullmatch(HANDLE['pattern'], revision)):
                public = {'state': state, 'display_name': name.strip(), 'revision': revision}
                if avatar := _avatar(value.get('avatar')):
                    public['avatar'] = avatar
                return public
        if state == 'PENDING' and action in ('session', 'begin'):
            flow, mode = value.get('flow'), value.get('mode')
            if (isinstance(flow, str) and re.fullmatch(HANDLE['pattern'], flow)
                    and mode in FIELDS['begin']['mode']['enum']):
                public = {'state': state, 'flow': flow, 'mode': mode}
                if action == 'begin':
                    url = _authorization_url(value.get('authorization_url'), provider)
                    if mode != arguments['mode'] or not url:
                        return {'state': 'UNAVAILABLE'}
                    public['authorization_url'] = url
                return public
    except (AttributeError, OSError, ValueError):
        pass
    return {'state': 'UNAVAILABLE'}
