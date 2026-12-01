"""Temporary media uploaded to a scanned WeChat account and retrieved by its original request."""
import base64
import binascii
from hashlib import sha256
import re
from urllib.parse import urlencode

from .bounded_file import FileSource
from .contracts import WCEError
from .local_preparation import image_check
from .project_context import ProjectStore
from .tools import schema
from .wechat_content_ops import _mime


UPLOAD = 'upload_temporary_media'
STATUS = 'temporary_media_status'
DETAIL = 'temporary_details'
PERMISSIONS = dict.fromkeys((UPLOAD, STATUS, DETAIL), (1, 3, 8, 9, 11, 19, 30, 31, 100))
CAPABILITIES = {UPLOAD: 'temporary_media_upload'}
TYPES = {'image': ('image/jpeg', 'image/png', 'image/gif'), 'thumb': ('image/jpeg',),
         'voice': ('audio/amr', 'audio/mpeg'), 'video': ('video/mp4',)}
LIMITS = {'image': 2_000_000, 'thumb': 64_000, 'voice': 2_000_000, 'video': 10_000_000}
INLINE_LIMIT = 700 * 1024
HASH = {'type': 'string', 'pattern': '^[0-9a-f]{64}$'}


def specs(action, ref, key, confirm):
    mime = {'type': 'string', 'enum': sorted({mime for kinds in TYPES.values() for mime in kinds})}
    source = {'oneOf': [
        schema({'mime_type': mime, 'base64': {'type':'string', 'minLength':4, 'maxLength':4*((INLINE_LIMIT+2)//3)}}),
        schema({'mime_type': mime, 'project_id': {'type':'string', 'pattern':'^[0-9a-f]{32}$'},
                'path': {'type':'string', 'minLength':1, 'maxLength':4096}}, {'sha256': HASH}),
    ]}
    return [action(UPLOAD, {'request_key':key, 'confirm':confirm, 'media_type':{'type':'string','enum':list(TYPES)}, 'source':source}),
            action(STATUS, {'request_key':key}), action(DETAIL, {'request_key':key}, {'include_bytes':{'type':'boolean'}})]


def _validate(data, kind, mime):
    if not 0 < len(data) <= LIMITS[kind] or mime not in TYPES[kind] or _mime(data) != mime:
        raise WCEError('WECHAT_MEDIA_INVALID')
    if mime in ('image/jpeg', 'image/png'):
        image_check(data, mime)


def _source(binding, source, kind):
    if source['mime_type'] not in TYPES[kind]:
        raise WCEError('WECHAT_MEDIA_TYPE_UNVERIFIED')
    if 'base64' in source:
        try:
            data = base64.b64decode(source['base64'], validate=True)
        except (ValueError, binascii.Error):
            raise WCEError('WECHAT_MEDIA_INVALID') from None
        if len(data) > INLINE_LIMIT:
            raise WCEError('LOCAL_FILE_LIMIT')
    else:
        store = ProjectStore(binding.registry)
        project = next((row for row in store.view()['projects'] if row['id'] == source['project_id']), None)
        if project is None:
            raise WCEError('PROJECT_NOT_FOUND')
        files = FileSource(project['root'])
        read = files.read_wechat_video if kind == 'video' else files.read
        data = read(source['path'])
        if 'sha256' in source and sha256(data).hexdigest() != source['sha256']:
            raise WCEError('LOCAL_FILE_CHANGED')
    _validate(data, kind, source['mime_type'])
    return data


def _projection(value, args, digest):
    key, state, kind = args['request_key'], value['state'], value['media_type']
    original = value['source_sha256']
    if (value.get('request_key') != key or kind not in TYPES or not isinstance(original,str)
            or not re.fullmatch(HASH['pattern'], original)):
        raise ValueError
    if digest is not None and (digest != original or kind != args['media_type']):
        raise ValueError
    result = {'state':state, 'request_key':key, 'media_type':kind, 'source_sha256':original}
    if state == 'WECHAT_REJECTED':
        if type(value.get('errcode')) is not int or value['errcode'] <= 0:
            raise ValueError
        return {**result, 'errcode':value['errcode']}
    if state in ('EXPIRED','UNKNOWN'):
        return result
    if state not in ('ACCEPTED','OBSERVED','OBSERVED_URL_ONLY'):
        raise ValueError
    created, expires = value['created_at'], value['expires_at']
    if type(created) is not int or type(expires) is not int or not 0 < created < expires <= 2**53-1:
        raise ValueError
    result.update(created_at=created, expires_at=expires)
    if state == 'ACCEPTED':
        return result
    if args['action'] != DETAIL:
        raise ValueError
    if state == 'OBSERVED_URL_ONLY':
        if kind != 'video' or value.get('video_url_available') is not True:
            raise ValueError
        return {**result, 'video_url_available':True}
    size, observed, mime = value['bytes'], value['sha256'], value['mime_type']
    if (type(size) is not int or not 0 < size <= LIMITS[kind] or not isinstance(observed,str)
            or not re.fullmatch(HASH['pattern'], observed) or mime not in TYPES[kind]):
        raise ValueError
    result.update(bytes=size, sha256=observed, mime_type=mime, matches_source=(observed == original))
    if size <= INLINE_LIMIT:
        data = base64.b64decode(value['base64'], validate=True)
        if len(data) != size or sha256(data).hexdigest() != observed:
            raise ValueError
        _validate(data, kind, mime)
        if args.get('include_bytes') is True:
            result['base64'] = value['base64']
    elif 'base64' in value:
        raise ValueError
    return result


def execute(binding, linked, args, request, opener):
    from .wechat_operator_tools import _capabilities
    action, key = args['action'], args['request_key']
    write = action == UPLOAD
    fallback = 'RESULT_UNKNOWN' if write else 'WECHAT_READ_UNAVAILABLE'
    digest = None
    if write:
        available = _capabilities(binding, linked, request, opener) or {}
        if not available.get(CAPABILITIES[UPLOAD], {}).get('enabled'):
            return {'state':'OPERATOR_UNAVAILABLE', 'request_key':key}
        kind = args['media_type']
        data = _source(binding, args['source'], kind)
        digest = sha256(data).hexdigest()
        http, value = request(binding, linked, '/operations/temporary-media-upload-'+kind, method='POST',
                              headers={'Idempotency-Key':key, 'Content-Type':args['source']['mime_type']},
                              data=data, opener=opener)
    else:
        route = 'temporary-media-detail' if action == DETAIL else 'temporary-media'
        http, value = request(binding, linked, '/operations/'+route+'?'+urlencode({'request_key':key}), opener=opener)
    if http == 200:
        try:
            return _projection(value, args, digest)
        except (ValueError, KeyError, TypeError, binascii.Error, WCEError):
            return {'state':fallback, 'request_key':key}
    state = {400:'INVALID_TOOL_ARGUMENTS', 401:'WORKSPACE_AUTH_REQUIRED', 403:'WORKSPACE_ACCESS_DENIED',
             404:'REQUEST_RECORD_NOT_VISIBLE' if not write else 'OPERATOR_UNAVAILABLE', 409:'OPERATION_CONFLICT',
             413:'WECHAT_MEDIA_TOO_LARGE', 415:'WECHAT_MEDIA_TYPE_UNVERIFIED', 429:'RATE_LIMITED'}.get(http, fallback)
    return {'state':state, 'request_key':key}
