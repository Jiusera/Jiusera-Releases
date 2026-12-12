"""Small official X v2 transport. No retries, credentials in URLs, or redirects."""
import base64
from http.client import HTTPException
import json
import math
import re
from socket import gaierror
import uuid
from datetime import datetime
from email.utils import parsedate_to_datetime
from time import monotonic, time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .contracts import Secret, WCEError
from .x_spending import guard, OWN_FOLLOWER_FIELDS, PHONE_PROFILE_FIELDS

# Keep the persisted grant format used by existing connections and older builds.
SCOPES = ('tweet.read', 'users.read', 'tweet.write', 'media.write', 'offline.access')
RELATION_SCOPES = SCOPES + ('follows.read', 'follows.write')
CALLBACK = 'http://127.0.0.1:62197/x/callback'
PLATFORM = {'id': 'x', 'name': 'X', 'account_noun': 'X 账号',
            'account_id_label': 'X User ID', 'settings_supported': False,
            'binding_supported': True, 'settings_help': '通过 X 官方页面授权，名称和头像从 X 读取。'}


def oauth_scope_name(scope):
    return 'media' if scope == 'media.write' else scope


def identifier(value):
    if type(value) is not str or re.fullmatch(r'[0-9]{1,19}', value) is None:
        raise WCEError('X_INVALID_PLATFORM_ID')
    return value


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


X_STREAM_PARTITIONS = {
    '/2/tweets/sample10/stream': 2,
    '/2/likes/sample10/stream': 2,
    '/2/likes/firehose/stream': 20,
    '/2/tweets/firehose/stream': 20,
    '/2/tweets/firehose/stream/lang/en': 8,
    '/2/tweets/firehose/stream/lang/ja': 2,
    '/2/tweets/firehose/stream/lang/ko': 2,
    '/2/tweets/firehose/stream/lang/pt': 2,
}
X_STREAM_PATHS = frozenset(('/2/tweets/search/stream','/2/tweets/sample/stream',
                            '/2/activity/stream','/2/tweets/label/stream',
                                *X_STREAM_PARTITIONS))


X_RESPONSE_ERROR_KINDS = frozenset({'TIMEOUT', 'TRANSPORT_ERROR', 'RESPONSE_DECODE_ERROR'})
MEDIA_SEND_BLOCK = 64 * 1024
READ_PROBLEMS = {
    'not-authorized-for-resource': 'X_READ_PERMISSION_DENIED',
    'client-forbidden': 'X_READ_PERMISSION_DENIED',
    'usage-capped': 'X_READ_QUOTA_EXCEEDED',
    'rate-limit-exceeded': 'X_READ_RATE_LIMITED',
    'resource-not-found': 'X_READ_RESOURCE_UNAVAILABLE',
    'invalid-request': 'X_READ_REQUEST_INVALID',
}
POST_FORBIDDEN_PROBLEMS = frozenset({
    'missing-scopes', 'client-forbidden', 'not-authorized-for-resource', 'unsupported-authentication',
})
READ_HTTP_CODES = {
    400: 'X_READ_REQUEST_INVALID', 401: 'X_READ_PERMISSION_DENIED',
    402: 'X_READ_QUOTA_EXCEEDED', 403: 'X_READ_PERMISSION_DENIED',
    404: 'X_READ_RESOURCE_UNAVAILABLE', 410: 'X_READ_RESOURCE_UNAVAILABLE',
    429: 'X_READ_RATE_LIMITED',
}
READ_UNKNOWN = 'X_READ_UPSTREAM_UNKNOWN'
READ_CODES = frozenset(READ_PROBLEMS.values()) | {READ_UNKNOWN,
    'X_READ_AUTHOR_INCOMPLETE', 'X_READ_CONTEXT_INCOMPLETE', 'X_READ_MEDIA_INCOMPLETE',
    'X_READ_PAGE_INCOMPLETE', 'X_SEARCH_CURSOR_INVALID'}


def problem_type(row):
    kind = row.get('type') if type(row) is dict else None
    if type(kind) is str:
        match = re.fullmatch(r'https://api\.(?:x|twitter)\.com/2/problems/([a-z-]+)', kind)
        return match[1] if match else None
    return None


def read_problem(row):
    if type(row) is not dict:
        return READ_UNKNOWN
    if (kind := problem_type(row)) in READ_PROBLEMS:
        return READ_PROBLEMS[kind]
    status = row.get('status')
    return READ_HTTP_CODES.get(status, READ_UNKNOWN) if type(status) is int else READ_UNKNOWN


def read_problem_codes(errors):
    if type(errors) is not list:
        return {READ_UNKNOWN}
    return {read_problem(row) for row in errors}


def _http_error_object(error):
    try:
        raw = error.read(32769)
        value = json.loads(raw) if len(raw) <= 32768 else None
    except (ValueError, OSError, HTTPException, RecursionError):
        value = None
    return value if type(value) is dict else {}


def read_http_error(error):
    # Free-form details never become diagnostic evidence.
    value = _http_error_object(error)
    codes = read_problem_codes(value.get('errors', [value]))
    known = codes - {READ_UNKNOWN}
    if len(known) == 1:
        return known.pop()
    return READ_HTTP_CODES.get(error.code, READ_UNKNOWN)


class XPostForbidden(WCEError):
    def __init__(self, error):
        value = _http_error_object(error)
        kind = problem_type(value)
        errors = value.get('errors')
        if kind not in POST_FORBIDDEN_PROBLEMS and type(errors) is list:
            kinds = {problem_type(row) for row in errors} & POST_FORBIDDEN_PROBLEMS
            kind = kinds.pop() if len(kinds) == 1 else None
        self.diagnostic = {}
        if kind in POST_FORBIDDEN_PROBLEMS:
            self.diagnostic['problem_type'] = kind
        headers = error.headers or {}
        ids = [header for key, header in headers.items() if key.lower() == 'x-request-id']
        if len(ids) == 1 and type(ids[0]) is str and re.fullmatch(r'[0-9a-fA-F]{16}', ids[0]):
            self.diagnostic['x_request_id'] = ids[0]
        super().__init__('X_HTTP_403')


class XResponseUnknown(WCEError):
    def __init__(self, kind, media_transport=None):
        if kind not in X_RESPONSE_ERROR_KINDS:
            raise ValueError('Invalid X response error kind')
        self.kind = kind
        self.media_transport = media_transport
        super().__init__('X_RESPONSE_UNKNOWN')


class XMediaHTTPError(WCEError):
    def __init__(self, code, media_transport):
        super().__init__(code)
        self.media_transport = media_transport


def media_transport_fields(value):
    """Only persist correlation fields and local timings, never raw headers."""
    result = {}
    for name, pattern in (
            ('cf_ray', r'[0-9a-fA-F]{16}-[A-Z]{3}'),
            ('x_request_id', r'(?:[0-9a-fA-F]{16,64}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})')):
        item = value.get(name)
        if isinstance(item, str) and re.fullmatch(pattern, item):
            result[name] = item
    for name in ('observed_at', 'elapsed_ms'):
        item = value.get(name)
        if type(item) is int and 0 <= item <= 2**53-1:
            result[name] = item
    return result


class XCreditRateLimit(WCEError):
    def __init__(self, headers):
        super().__init__('X_HTTP_429')
        now = int(time())
        retry = headers.get('Retry-After', '') if headers else ''
        reset = headers.get('X-Rate-Limit-Reset', '') if headers else ''
        self.retry_at = int(reset) if re.fullmatch(r'[0-9]{1,12}', reset) else 0
        if re.fullmatch(r'[0-9]{1,9}', retry):
            self.retry_at = max(self.retry_at, now + int(retry))
        elif retry:
            try:
                deadline = parsedate_to_datetime(retry)
                if deadline.tzinfo is not None:
                    self.retry_at = max(self.retry_at, int(deadline.timestamp()))
            except (ValueError, OverflowError, OSError):
                pass
        if self.retry_at <= now:
            self.retry_at = None


class XHTTP:
    def __init__(self):
        self.opener = build_opener(NoRedirect())

    def request(self, method, path, *, token=None, body=None, query=None, form=False, multipart=None,
                user_post_read=False, operations_read=False, collection_write=False):
        if collection_write:
            from .x_collections import supports
            if not supports(method,path) or query or form or multipart is not None:
                raise WCEError('X_ENDPOINT_UNSUPPORTED')
        if operations_read:
            from .x_operations import supports
            if method != 'GET' or not supports(path) or body is not None or form or multipart is not None:
                raise WCEError('X_ENDPOINT_UNSUPPORTED')
        relation_list = method == 'GET' and re.fullmatch(r'/2/users/[0-9]{1,19}/(?:followers|following)', path)
        activity = (method in ('POST','GET') and path=='/2/activity/subscriptions'
                    or method=='DELETE' and re.fullmatch(r'/2/activity/subscriptions/[0-9]{1,19}',path))
        relation_profile = method == 'GET' and re.fullmatch(r'/2/users/[0-9]{1,19}', path)
        unfollow = method == 'DELETE' and re.fullmatch(r'/2/users/[0-9]{1,19}/following/[0-9]{1,19}', path)
        article_write = method == 'POST' and re.fullmatch(r'/2/articles/(draft|[0-9]{1,19}/publish)', path)
        if user_post_read and (method != 'GET' or re.fullmatch(
                r'/2/(?:tweets/(?:[0-9]{1,19}|search/recent)|users/[0-9]{1,19}/tweets)', path) is None):
            raise WCEError('X_ENDPOINT_UNSUPPORTED')
        if not (collection_write or operations_read or relation_list or relation_profile or unfollow or article_write or activity) and (method, path) != ('GET', '/2/usage/credits') and (method not in {'GET', 'POST'} or re.fullmatch(
                r'/2/(oauth2/token|users/me|users/by/username/[A-Za-z0-9_]{1,15}|users/[0-9]{1,19}/tweets|tweets/search/recent|tweets(?:/[0-9]{1,19})?|media/upload(?:/initialize|/[0-9]{1,19}/(?:append|finalize))?)', path) is None):
            raise WCEError('X_ENDPOINT_UNSUPPORTED')
        guard(self, method, path, body, query)
        url = 'https://api.x.com' + path
        if query:
            url += '?' + urlencode(query)
        headers = {'Accept': 'application/json', 'User-Agent': 'OpenAhoy-X/1'}
        if token is not None:
            if type(token) is not Secret:
                raise WCEError('X_INVALID_CREDENTIAL')
            headers['Authorization'] = 'Bearer ' + token.reveal_for_adapter()
        raw = None
        if multipart is not None:
            if body is not None or form or not re.fullmatch(r'/2/media/upload/[0-9]{1,19}/append',path):
                raise WCEError('X_ENDPOINT_UNSUPPORTED')
            index,chunk=multipart
            if type(index)is not int or not 0<=index<=9999 or type(chunk)is not bytes:
                raise WCEError('X_MEDIA_SEGMENT_INVALID')
            boundary='OpenAhoy'+uuid.uuid4().hex
            raw=(('--'+boundary+'\r\nContent-Disposition: form-data; name="segment_index"\r\n\r\n'+str(index)+'\r\n--'+boundary+'\r\nContent-Disposition: form-data; name="media"; filename="segment"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+chunk+('\r\n--'+boundary+'--\r\n').encode())
            headers['Content-Type']='multipart/form-data; boundary='+boundary
        elif body is not None:
            raw = (urlencode(body) if form else json.dumps(body, ensure_ascii=False)).encode()
            headers['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json'
        media_request = path.startswith('/2/media/upload')
        media_body = media_request and method == 'POST' and raw is not None and (
            path == '/2/media/upload' or multipart is not None)
        if media_body:
            # HTTPConnection sends each iterable block separately. Preserve
            # the original fixed-length entity and let successful socket
            # writes advance it instead of timing one sendall for the body.
            headers['Content-Length'] = str(len(raw))
            view = memoryview(raw)
            raw = (view[offset:offset+MEDIA_SEND_BLOCK]
                   for offset in range(0, len(view), MEDIA_SEND_BLOCK))
        refreshing = path == '/2/oauth2/token' and form and isinstance(body, dict) and body.get('grant_type') == 'refresh_token'
        started = monotonic() if media_request else None

        def media_transport(headers=None):
            if started is None:
                return None
            fields = {'elapsed_ms': round((monotonic() - started)*1000), 'observed_at': int(time())}
            if headers:
                fields['cf_ray'] = headers.get('CF-Ray')
                fields['x_request_id'] = headers.get('X-Request-ID')
            return media_transport_fields(fields)

        try:
            with self.opener.open(Request(url, raw, headers, method=method),
                                  timeout=None if media_request else 30) as response:
                response_raw=response.read()
                value = {} if not response_raw and path.endswith('/append') else json.loads(response_raw)
            if type(value) is not dict or (value.get('errors') and not (collection_write or article_write or user_post_read or relation_list or operations_read)):
                raise WCEError('X_RESPONSE_INCOMPLETE')
            # Reject provider scalars that Python's JSON decoder can accept
            # but the UTF-8 MCP response cannot represent.
            json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf-8')
            return value
        except HTTPError as error:
            # Never surface the response body, request, token or callback code.
            try:
                if error.code == 429 and (method, path) == ('GET', '/2/usage/credits'):
                    raise XCreditRateLimit(error.headers) from None
                if (error.code == 403 and (method, path) == ('POST', '/2/tweets')
                        and isinstance(body, dict) and 'reply' not in body):
                    raise XPostForbidden(error) from None
                code = read_http_error(error) if user_post_read or relation_list or relation_profile or operations_read else 'X_HTTP_' + str(error.code)
                if refreshing and error.code == 400:
                    try:
                        raw_error = error.read(32769)
                        details = json.loads(raw_error) if len(raw_error) <= 32768 else {}
                    except (ValueError, OSError, HTTPException, RecursionError):
                        details = {}
                    if isinstance(details, dict) and details.get('error') == 'invalid_grant':
                        code = 'X_REAUTHORIZATION_REQUIRED'
            finally:
                error.close()
            if media_request:
                raise XMediaHTTPError(code, media_transport(error.headers)) from None
            raise WCEError(code) from None
        except WCEError:
            raise
        except URLError as error:
            if refreshing and isinstance(error.reason, (gaierror, ConnectionRefusedError)):
                raise WCEError('X_REFRESH_NOT_SENT') from None
            kind = 'TIMEOUT' if isinstance(error.reason, TimeoutError) else 'TRANSPORT_ERROR'
            raise XResponseUnknown(kind, media_transport()) from None
        except (gaierror, ConnectionRefusedError):
            if refreshing:
                raise WCEError('X_REFRESH_NOT_SENT') from None
            raise XResponseUnknown('TRANSPORT_ERROR', media_transport()) from None
        except TimeoutError:
            raise XResponseUnknown('TIMEOUT', media_transport()) from None
        except (OSError, HTTPException):
            raise XResponseUnknown('TRANSPORT_ERROR', media_transport()) from None
        except (ValueError, RecursionError):
            raise XResponseUnknown('RESPONSE_DECODE_ERROR', media_transport()) from None

    def stream_sample(self, path, token, partition=None):
        if path not in X_STREAM_PATHS:
            raise WCEError('X_ENDPOINT_UNSUPPORTED')
        maximum = X_STREAM_PARTITIONS.get(path)
        if (maximum is None and partition is not None or maximum is not None and
                (type(partition) is not int or not 1<=partition<=maximum)):
            raise WCEError('X_READ_REQUEST_INVALID')
        if type(token) is not Secret:
            raise WCEError('X_INVALID_CREDENTIAL')
        guard(self, 'GET', path)
        url = 'https://api.x.com'+path
        if maximum is not None:
            query = {'partition':partition}
            if path.startswith('/2/likes/'):
                query['like_with_tweet_author.fields'] = 'id,liked_tweet_id,created_at'
            url += '?'+urlencode(query)
        request = Request(url, method='GET', headers={'Accept':'application/json',
            'Authorization':'Bearer '+token.reveal_for_adapter(), 'User-Agent':'OpenAhoy-X/1'})
        frames = []
        remainder = b''
        total = 0
        try:
            with self.opener.open(request, timeout=8) as response:
                deadline = monotonic()+8
                while monotonic()<deadline:
                    try:
                        chunk=response.read1(8192)
                    except TimeoutError:
                        return frames,'WINDOW' if not remainder.strip() else 'INTERRUPTED'
                    except (OSError, HTTPException):
                        return frames,'INTERRUPTED'
                    if not chunk:
                        return frames,'END' if not remainder.strip() else 'INTERRUPTED'
                    total+=len(chunk)
                    if total>2**20:
                        return frames,'BYTE_LIMIT'
                    *lines,remainder=(remainder+chunk).split(b'\n')
                    if len(remainder)>65536 or any(len(line)>65536 for line in lines):
                        return frames,'BYTE_LIMIT'
                    for line in lines:
                        if not line.strip():
                            continue
                        try:
                            value=json.loads(line)
                        except (ValueError,RecursionError):
                            return frames,'MALFORMED'
                        if not isinstance(value,dict):
                            return frames,'MALFORMED'
                        frames.append(value)
                        if value.get('errors'):
                            return frames,'UPSTREAM_ERROR'
                        if len(frames)==5:
                            return frames,'LIMIT'
                return frames,'WINDOW' if not remainder.strip() else 'INTERRUPTED'
        except HTTPError as error:
            try:
                code=read_http_error(error)
            finally:
                error.close()
            raise WCEError(code) from None
        except (OSError, HTTPException):
            raise WCEError(READ_UNKNOWN) from None

    def exchange(self, client_id, code, verifier, *, redirect_uri=CALLBACK):
        return self.request('POST', '/2/oauth2/token', form=True, body={
            'grant_type': 'authorization_code', 'client_id': client_id, 'code': code,
            'code_verifier': verifier, 'redirect_uri': redirect_uri})

    def refresh(self, client_id, refresh_token):
        return self.request('POST', '/2/oauth2/token', form=True, body={
            'grant_type': 'refresh_token', 'client_id': client_id,
            'refresh_token': refresh_token.reveal_for_adapter()})

    def credits(self, token):
        value = self.request('GET', '/2/usage/credits', token=token).get('data')
        def amount(number, *, signed=False):
            if (type(number) not in {int, float} or (type(number) is float and not math.isfinite(number))
                    or (not signed and number < 0)):
                raise WCEError('X_CREDITS_RESPONSE_INVALID')
            return number
        if type(value) is not dict or type(value.get('free_grants')) is not list:
            raise WCEError('X_CREDITS_RESPONSE_INVALID')
        grants = []
        for grant in value['free_grants']:
            if type(grant) is not dict:
                raise WCEError('X_CREDITS_RESPONSE_INVALID')
            expires = grant.get('expires_at')
            try:
                if 'expires_at' in grant and (type(expires) is not str or 'T' not in expires
                        or datetime.fromisoformat(expires.replace('Z', '+00:00')).utcoffset() is None):
                    raise ValueError()
            except ValueError:
                raise WCEError('X_CREDITS_RESPONSE_INVALID') from None
            grants.append({'amount': amount(grant.get('amount')), 'expires_at': expires})
        return {'total_balance': amount(value.get('total_balance')),
                'prepaid_balance': amount(value.get('prepaid_balance'), signed=True),
                'free_balance': amount(value.get('free_balance')), 'free_grants': grants}

    def profile(self, token, *, include_metrics=False, phone=False):
        fields = 'id,name,username,profile_image_url'
        if phone:
            fields = PHONE_PROFILE_FIELDS
        elif include_metrics:
            fields += ',public_metrics'
        data = self.request('GET', '/2/users/me', token=token, query={'user.fields': fields})['data']
        identifier(data.get('id'))
        if (type(data.get('name')) is not str or not data['name'] or
                type(data.get('username')) is not str or re.fullmatch(r'[A-Za-z0-9_]{1,15}', data['username']) is None):
            raise WCEError('X_PROFILE_INVALID')
        result = {key: data[key] for key in ('id', 'name', 'username')}
        avatar = data.get('profile_image_url')
        if type(avatar) is str and re.fullmatch(r'https://pbs\.twimg\.com/profile_images/[A-Za-z0-9_./-]+', avatar):
            result['profile_image_url'] = avatar
        metrics = data.get('public_metrics')
        count = metrics.get('followers_count') if isinstance(metrics, dict) else None
        if (include_metrics or phone) and type(count) is int and 0 <= count <= 2**53 - 1:
            result['followers_count'] = count
        if phone:
            if type(data.get('description')) is str:
                result['description'] = data['description']
            stamp=data.get('created_at')
            try:
                if type(stamp) is str and datetime.fromisoformat(stamp.replace('Z','+00:00')).tzinfo:
                    result['created_at']=stamp
            except ValueError:
                pass
            if type(metrics) is dict:
                for key in ('following_count','post_count'):
                    value=metrics.get(key,metrics.get('tweet_count') if key=='post_count' else None)
                    if type(value) is int and 0<=value<=2**53-1:
                        result[key]=value
        return result

    def own_followers(self, token, owner, max_results, cursor=None):
        query={'max_results':max_results,'user.fields':OWN_FOLLOWER_FIELDS}
        if cursor is not None:query['pagination_token']=cursor
        return self.request('GET','/2/users/'+identifier(owner)+'/followers',token=token,query=query)

    @staticmethod
    def post_query():
        return {'post.fields': 'id,text,attachments,created_at,entities',
                'expansions': 'author_id,attachments.media_keys', 'media.fields': 'media_key,type,url'}

    def posts(self, token, user_id, *, cursor=None, start_time=None, user_post_read=False):
        query = self.post_query() | {'max_results': 5}
        if user_post_read:
            query['post.fields'] += ',public_metrics'
            query['media.fields'] += ',preview_image_url'
            query['expansions'] += ',referenced_posts'
        if cursor:
            query['pagination_token'] = cursor
        if start_time:
            query['start_time'] = start_time
            if not user_post_read:
                query['exclude'] = 'replies,retweets'
        return self.request('GET', '/2/users/' + identifier(user_id) + '/tweets', token=token, query=query,
                            user_post_read=user_post_read)

    def main_posts(self, token, user_id, start_time, cursor=None):
        query = {'max_results': 25, 'start_time': start_time, 'exclude': 'replies,retweets',
                 'post.fields': 'id,text,created_at,note_post,withheld,referenced_posts',
                 'expansions': 'author_id'}
        if cursor:
            query['pagination_token'] = cursor
        return self.request('GET', '/2/users/' + identifier(user_id) + '/tweets', token=token,
                            query=query, user_post_read=True)

    def post(self, token, post_id, *, user_post_read=False, include_note=False):
        query = self.post_query()
        query['post.fields'] += ',referenced_posts'
        query['media.fields'] += ',preview_image_url'
        if user_post_read or include_note:
            query['post.fields'] += ',note_post,public_metrics'
        return self.request('GET', '/2/tweets/' + identifier(post_id), token=token, query=query,
                            user_post_read=user_post_read)

    def article_draft(self, token, content):
        return self.request('POST', '/2/articles/draft', token=token, body=content)

    def article_publish(self, token, article_id):
        return self.request('POST', '/2/articles/' + identifier(article_id) + '/publish', token=token)

    def article_post(self, token, post_id):
        query = {'post.fields': 'id,article,article_title,entities',
                 'expansions': 'author_id,article.cover_media,article.media_entities',
                 'media.fields': 'media_key,type'}
        return self.request('GET', '/2/tweets/' + identifier(post_id), token=token, query=query)

    @staticmethod
    def context_query():
        # Current X docs use post.fields / referenced_posts / note_post.
        # Keep the original illustrated-post representation unchanged.
        return {'post.fields': 'id,text,created_at,entities,conversation_id,lang,public_metrics,reply_settings,note_post',
                'expansions': 'author_id,referenced_posts,entities.mentions.username',
                'user.fields': 'id,name,username,verified,verified_type'}

    def user(self, token, username):
        if type(username) is not str or re.fullmatch(r'[A-Za-z0-9_]{1,15}', username) is None:
            raise WCEError('X_USERNAME_INVALID')
        return self.request('GET', '/2/users/by/username/' + username, token=token,
                            query={'user.fields': 'id,name,username,verified,verified_type'})

    def search(self, token, query, *, user_post_read=False, **options):
        return self.request('GET', '/2/tweets/search/recent', token=token,
                            query=self.context_query() | {'query': query} | options,
                            user_post_read=user_post_read)

    def context(self, token, post_id, *, user_post_read=False):
        query = self.context_query()
        if user_post_read:
            query['post.fields'] += ',attachments'
            query['expansions'] += ',attachments.media_keys'
            query['media.fields'] = self.post_query()['media.fields']
        return self.request('GET', '/2/tweets/' + identifier(post_id), token=token, query=query,
                            user_post_read=user_post_read)

    def reply_posts(self, token, user_id, *, cursor=None, start_time=None):
        query = self.context_query() | {'max_results': 100}
        if cursor:
            query['pagination_token'] = cursor
        if start_time:
            query['start_time'] = start_time
            if not user_post_read:
                query['exclude'] = 'replies,retweets'
        return self.request('GET', '/2/users/' + identifier(user_id) + '/tweets', token=token, query=query)

    def reply(self, token, post_id, text):
        return self.request('POST', '/2/tweets', token=token,
                            body={'text': text, 'reply': {'in_reply_to_tweet_id': identifier(post_id)}})

    def upload(self, token, raw):
        return self.request('POST', '/2/media/upload', token=token, body={
            'media': base64.b64encode(raw).decode('ascii'), 'media_category': 'tweet_image'})

    def media_initialize(self, token, total_bytes, media_type, media_category):
        return self.request('POST','/2/media/upload/initialize',token=token,body={
            'total_bytes':total_bytes,'media_type':media_type,'media_category':media_category})

    def media_append(self, token, media_id, index, chunk):
        return self.request('POST','/2/media/upload/'+identifier(media_id)+'/append',token=token,multipart=(index,chunk))

    def media_finalize(self, token, media_id):
        return self.request('POST','/2/media/upload/'+identifier(media_id)+'/finalize',token=token)

    def media_status(self, token, media_id):
        return self.request('GET','/2/media/upload',token=token,query={'media_id':identifier(media_id),'command':'STATUS'})

    def create(self, token, text, media_ids, *, made_with_ai=None):
        body = {'text': text}
        if media_ids:
            body['media'] = {'media_ids': media_ids}
        if made_with_ai is not None:
            body['made_with_ai'] = made_with_ai
        return self.request('POST', '/2/tweets', token=token, body=body)
