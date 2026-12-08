"""Account-local X publication preferences and the credentialed wire boundary."""
from contextlib import contextmanager
from contextvars import ContextVar
import re

from .contracts import WCEError
from .own_connection_policy import atomic_write, read_optional

BLOCKED = 'X_SPEND_PUBLICATION_ONLY'
DISABLED = 'X_PUBLICATION_SPEND_DISABLED'
CREDITS_UNVERIFIED = 'X_CREDITS_FREE_UNVERIFIED'
PHONE_PROFILE_FIELDS = 'id,name,username,profile_image_url,description,created_at,public_metrics'
OWN_FOLLOWER_FIELDS = 'id,name,username,verified,verified_type'
APP_USAGE_DAYS = 7
APP_USAGE_FIELDS = 'daily_project_usage,daily_client_app_usage,project_id'

# A wire grant is private to the synchronous operation, API adapter and exact
# object. Neither a tool argument nor OAuth scopes can grant a route.
_wire = ContextVar('x_publication_wire', default=None)
_media = re.compile(r'/2/media/upload(?:/initialize|/[0-9]{1,19}/(?:append|finalize))?')


def _path(platform, connection):
    return platform.root / ('publish-cost-' + connection['credential_scope'] + '.json')


def preference(platform, connection):
    row = read_optional(_path(platform, connection))
    if row is not None:
        if not isinstance(row, dict) or set(row) != {'enabled'} or type(row['enabled']) is not bool:
            raise WCEError('X_PUBLICATION_SPEND_INVALID')
        return row['enabled'], 'ACCOUNT_SETTING'
    # Before this version consent to X posting was represented by the bound
    # write grant. New grants persist off before becoming visible to callers.
    return 'tweet.write' in connection['scope'], 'EXISTING_WRITE_GRANT'


def save(platform, connection, enabled):
    atomic_write(_path(platform, connection), {'enabled': enabled})


def block_nonpublication():
    raise WCEError(BLOCKED)


def require_enabled(platform, connection):
    enabled, _ = preference(platform, connection)
    if not enabled or 'tweet.write' not in connection['scope']:
        raise WCEError(DISABLED)
    platform.phone_bindings.require_current_app(connection)


@contextmanager
def request(api, operation, target=None):
    marker = _wire.set((api, operation, target))
    try:
        yield
    finally:
        _wire.reset(marker)


def guard(api, method, path, body=None, query=None):
    permission = _wire.get()
    if permission is None or permission[0] is not api:
        raise WCEError(CREDITS_UNVERIFIED if path == '/2/usage/credits' else BLOCKED)
    _, operation, target = permission
    permitted = (
        operation == 'authorization_code' and (method, path) == ('POST', '/2/oauth2/token')
        and isinstance(body, dict) and set(body) == {'client_id','grant_type','code','code_verifier','redirect_uri'}
        and body['client_id'] == target and body['grant_type'] == 'authorization_code'
        or operation == 'phone_code' and (method, path) == ('POST', '/2/oauth2/token')
        and isinstance(body, dict) and set(body) == {'client_id','grant_type','code','code_verifier','redirect_uri'}
        and (body['client_id'],body['redirect_uri']) == target and body['grant_type'] == 'authorization_code'
        or operation == 'binding_identity' and (method, path) == ('GET', '/2/users/me')
        and query == {'user.fields':'id,name,username,profile_image_url'}
        or operation in {'phone_profile','own_profile_refresh'} and (method, path) == ('GET','/2/users/me')
        and query == {'user.fields':PHONE_PROFILE_FIELDS}
        or operation == 'own_followers' and (method,path)==('GET','/2/users/'+target[0]+'/followers')
        and query == ({'max_results':target[1],'user.fields':OWN_FOLLOWER_FIELDS}
                      | ({'pagination_token':target[2]} if target[2] is not None else {}))
        or operation == 'notification_subscription' and (method,path,body,query)==target
        or operation == 'app_balance' and (method,path)==('GET','/2/usage/credits')
        and query is None and body is None
        or operation == 'app_daily_usage' and (method,path)==('GET','/2/usage/tweets')
        and body is None and type(query) is dict and query == target
        and set(query) == {'days','usage.fields'} and type(query['days']) is int
        and query['days'] == APP_USAGE_DAYS and query['usage.fields'] == APP_USAGE_FIELDS
        or operation == 'account_analytics' and method=='GET'
        and path==target[0] and query==target[1]
        or operation == 'refresh' and (method, path) == ('POST', '/2/oauth2/token')
        and isinstance(body, dict) and body.get('grant_type') == 'refresh_token'
        or operation == 'post' and (method, path) == ('POST', '/2/tweets')
        and isinstance(body, dict) and set(body) <= {'text', 'media', 'made_with_ai'}
        or operation == 'media' and method == 'POST' and _media.fullmatch(path)
        or operation == 'media_status' and (method, path) == ('GET', '/2/media/upload')
        and query == {'media_id': target, 'command': 'STATUS'}
        or operation == 'main_posts' and method == 'GET' and path == '/2/users/' + target + '/tweets'
        and isinstance(query, dict) and query.get('exclude') == 'replies,retweets'
        and 'start_time' in query and query.get('max_results') in (5, 25)
        or operation == 'post_readback' and (method, path) == ('GET', '/2/tweets/' + target)
    )
    if not permitted:
        raise WCEError(BLOCKED)
