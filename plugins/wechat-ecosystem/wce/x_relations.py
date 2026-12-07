"""Official X relationship pages and one explicitly selected unfollow."""
import re

from .contracts import WCEError
from .own_connection_policy import locked
from .x_api import XResponseUnknown, identifier, read_problem_codes, READ_UNKNOWN

from .x_spending import OWN_FOLLOWER_FIELDS as USER_FIELDS
BADGE_TYPES = ('blue', 'business', 'government')
CONNECTION_STATES = ('blocking', 'follow_request_received', 'follow_request_sent', 'followed_by', 'following', 'muting')


def _user(row):
    if (not isinstance(row, dict) or not isinstance(row.get('id'), str)
            or not re.fullmatch(r'[0-9]{1,19}', row['id'])
            or not isinstance(row.get('username'), str)
            or not re.fullmatch(r'[A-Za-z0-9_]{1,15}', row['username'])
            or not isinstance(row.get('name'), str)):
        raise WCEError('X_RELATIONS_USER_INVALID')
    verified = row.get('verified')
    kind = row.get('verified_type')
    if kind in BADGE_TYPES and (verified is True or 'verified' not in row):
        badge = kind
    elif verified is False and ('verified_type' not in row or kind == 'none'):
        badge = 'none'
    else:
        badge = 'unknown'
    return {'id': row['id'], 'username': row['username'], 'name': row['name'], 'badge': badge}


def _page_result(value, max_results, requested_token):
    if not isinstance(value, dict):
        raise WCEError('X_RELATIONS_PAGE_INVALID')
    meta = value.get('meta')
    errors = value.get('errors', [])
    # An all-error payload or malformed response is not evidence of an empty list.
    if errors and not value.get('data'):
        codes = read_problem_codes(errors)
        raise WCEError(next(iter(codes)) if len(codes) == 1 else READ_UNKNOWN)
    if not isinstance(meta, dict) or type(meta.get('result_count')) is not int or meta['result_count'] < 0:
        raise WCEError('X_RELATIONS_PAGE_INVALID')
    rows = value.get('data', [] if meta['result_count'] == 0 else None)
    if not isinstance(rows, list) or len(rows) > max_results:
        raise WCEError('X_RELATIONS_PAGE_INVALID')
    partial = bool(errors) or not isinstance(errors, list) or meta['result_count'] != len(rows)
    cursor = meta.get('next_token')
    if ('next_token' in meta and (not isinstance(cursor, str) or len(cursor) > 4096
                                 or not re.fullmatch('[!-~]+', cursor) or cursor == requested_token)):
        cursor = None
        partial = True
    users = []
    seen = set()
    for row in rows:
        try:
            user = _user(row)
        except WCEError:
            partial = True
            continue
        if user['id'] in seen:
            partial = True
            continue
        seen.add(user['id'])
        users.append(user)
    return {'users': users, 'next_token': cursor, 'partial': partial, 'received_count': len(rows)}


def _access(platform, connection_id, permission):
    state = platform._load()
    connection = platform._connection(connection_id, state)
    if permission not in connection['scope']:
        raise WCEError('X_RELATIONS_SCOPE_REQUIRED')
    return connection['profile']['id'], platform._access(state, connection_id)


def page(platform, connection_id, direction, max_results, pagination_token=None):
    if direction not in ('following', 'followers') or type(max_results) is not int or not 1 <= max_results <= 1000:
        raise WCEError('X_RELATIONS_REQUEST_INVALID')
    query = {'user.fields': USER_FIELDS, 'max_results': max_results}
    if pagination_token is not None:
        if (not isinstance(pagination_token, str) or len(pagination_token) > 4096
                or not re.fullmatch('[!-~]+', pagination_token)):
            raise WCEError('X_RELATIONS_REQUEST_INVALID')
        query['pagination_token'] = pagination_token
    platform._connection(connection_id)
    with locked(platform.root / 'connection.lock'):
        owner, token = _access(platform, connection_id, 'follows.read')
        value = platform.api.request('GET', '/2/users/' + owner + '/' + direction, token=token, query=query)
    return {'connection_id': connection_id, 'direction': direction, **_page_result(value, max_results, pagination_token)}


def unfollow(platform, connection_id, target_id):
    identifier(target_id)
    platform._connection(connection_id)
    with locked(platform.root / 'connection.lock'):
        owner, token = _access(platform, connection_id, 'follows.write')
        if target_id == owner:
            raise WCEError('X_RELATIONS_SELF_TARGET')
        # The badge in a previously scanned list can have changed before the click.
        latest = platform.api.request('GET', '/2/users/' + target_id, token=token,
                                      query={'user.fields': USER_FIELDS + ',connection_status'})
        profile = latest.get('data') if isinstance(latest, dict) and not latest.get('errors') else None
        target = _user(profile)
        if target['id'] != target_id:
            raise WCEError('X_RELATIONS_TARGET_MISMATCH')
        if target['badge'] != 'none':
            raise WCEError('X_RELATIONS_BADGE_CHANGED')
        if 'connection_status' in profile:
            states = profile['connection_status']
            if not isinstance(states, list) or any(state not in CONNECTION_STATES for state in states):
                raise WCEError('X_RELATIONS_STATUS_UNKNOWN')
            if 'following' not in states:
                raise WCEError('X_RELATIONS_NO_LONGER_FOLLOWING')
        try:
            response = platform.api.request('DELETE', '/2/users/' + owner + '/following/' + target_id, token=token)
        except WCEError as error:
            if (isinstance(error, XResponseUnknown) or error.code == 'X_RESPONSE_INCOMPLETE'
                    or error.code == 'X_HTTP_408' or error.code.startswith('X_HTTP_5')):
                raise WCEError('X_RELATIONS_UNFOLLOW_UNKNOWN') from None
            raise
        if (not isinstance(response, dict) or response.get('errors') or not isinstance(response.get('data'), dict)
                or response['data'].get('following') is not False):
            raise WCEError('X_RELATIONS_UNFOLLOW_UNKNOWN')
        return {'connection_id': connection_id, 'target_id': target_id, 'following': False}
