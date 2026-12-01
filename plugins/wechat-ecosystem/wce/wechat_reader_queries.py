"""Scoped reader selections from fixed WeChat lists. OpenIDs stay inside the broker."""
from dataclasses import dataclass
import re
import secrets
import time

from .contracts import WCEError
from .http_transport import MAX_BODY

ROUTES = {
    'followers_page': '/cgi-bin/user/get',
    'blocked_readers_page': '/cgi-bin/tags/members/getblacklist',
    'tag_readers_page': '/cgi-bin/user/tag/get',
    'reader_tag_ids': '/cgi-bin/tags/getidlist',
    'reader_info': '/cgi-bin/user/info',
    'reader_batch_info': '/cgi-bin/user/info/batchget',
}
PAGE = {'type': 'string', 'pattern': '^wx-readers-[a-f0-9]{32}$'}
INDEX = {'type': 'integer', 'minimum': 0, 'maximum': 9999}
TAG = {'type': 'integer', 'minimum': 0, 'maximum': 2147483647}
LISTS = {'followers_page', 'blocked_readers_page', 'tag_readers_page'}
IDENTIFIER = re.compile(r'[A-Za-z0-9_-]{1,128}')


def specs(action):
    optional = {'continue_from_page': PAGE}
    return {
        'followers_page': action('followers_page', {}, optional),
        'blocked_readers_page': action('blocked_readers_page', {}, optional),
        'tag_readers_page': action('tag_readers_page', {'tag_id': TAG}, optional),
        'reader_tag_ids': action('reader_tag_ids', {'page_ref': PAGE, 'index': INDEX}),
        'reader_info': action('reader_info', {'page_ref': PAGE, 'index': INDEX}),
        'reader_batch_info': action('reader_batch_info', {
            'page_ref': PAGE, 'indices': {'type': 'array', 'minItems': 1, 'maxItems': 100, 'items': INDEX}}),
    }


@dataclass(frozen=True)
class Page:
    expiry: float
    binding: str
    source: tuple
    openids: tuple
    next_id: str


def _pages(client):
    client.guard()
    pages = getattr(client.service, 'wechat_reader_pages', None)
    if pages is None:
        pages = client.service.wechat_reader_pages = {}
    now = time.monotonic()
    for key, page in list(pages.items()):
        if page.expiry <= now or page.binding != client.binding_sha:
            del pages[key]
    return pages


def _page(client, ref):
    page = _pages(client).get(ref)
    if page is None:
        raise WCEError('WECHAT_READER_PAGE_EXPIRED_RELOAD_LIST')
    return page


def _invalid():
    raise WCEError('WECHAT_READER_RESPONSE_UNVERIFIED')


def _tag_ids(value):
    if type(value) is not list or any(type(i) is not int or i < 0 for i in value):
        _invalid()
    return value


def _read_page(client, args, action):
    from .wechat_content_ops import _get, _post, _delivery_value, _observed

    source = (action, args.get('tag_id'))
    cursor = ''
    if 'continue_from_page' in args:
        previous = _page(client, args['continue_from_page'])
        if previous.source != source or not previous.next_id:
            raise WCEError('WECHAT_READER_CURSOR_NOT_AVAILABLE')
        cursor = previous.next_id
    route = ROUTES[action]
    if action == 'followers_page':
        raw = _get(client, route, {'next_openid': cursor} if cursor else {})
    elif action == 'tag_readers_page':
        raw = _post(client, route, {'tagid': args['tag_id'], 'next_openid': cursor})
    else:
        raw = _post(client, route, {'begin_openid': cursor})
    value = _delivery_value(raw, client, MAX_BODY)
    client.guard()
    if value.get('errcode', 0):
        return _observed(value)
    count = value.get('count')
    data = value.get('data', {} if count == 0 else None)
    ids = data.get('openid', [] if count == 0 else None) if type(data) is dict else None
    if (type(count) is not int or not 0 <= count <= 10000 or type(ids) is not list or
            len(ids) != count or any(type(i) is not str or not IDENTIFIER.fullmatch(i) for i in ids) or
            len(set(ids)) != count):
        _invalid()
    next_id = value.get('next_openid')
    if 'next_openid' in value and (type(next_id) is not str or
            (next_id and (not IDENTIFIER.fullmatch(next_id) or next_id == cursor or not count))):
        _invalid()
    result = {'count': count, 'next_page': 'AVAILABLE' if next_id else 'END' if next_id == '' or count == 0 else 'UNVERIFIED'}
    if action != 'tag_readers_page':
        total = value.get('total')
        if type(total) is not int or total < count:
            _invalid()
        result['total'] = total
    if count:
        # Returned selections use a page and an ordinal, so even 10k followers
        # produce a small model reply. The account broker serializes these reads.
        pages = _pages(client)
        if len(pages) >= 8:
            del pages[next(iter(pages))]
        ref = 'wx-readers-' + secrets.token_hex(16)
        pages[ref] = Page(time.monotonic() + 300, client.binding_sha, source, tuple(ids), next_id or '')
        result.update(page_ref=ref, first_index=0, last_index=count-1)
    return _observed(value, **result)


def _profile(row, identifier, index):
    if (type(row) is not dict or row.get('openid') != identifier or
            type(row.get('subscribe')) is not int or row['subscribe'] not in (0, 1)):
        _invalid()
    result = {'index': index, 'subscribed': bool(row['subscribe'])}
    if row['subscribe']:
        if 'tagid_list' in row:
            result['tag_ids'] = _tag_ids(row['tagid_list'])
        if 'subscribe_time' in row:
            stamp = row['subscribe_time']
            if type(stamp) is not int or stamp < 0:
                _invalid()
            result['subscribed_at'] = stamp
    return result


def execute(client, args, action):
    from .wechat_content_ops import _get, _post, _delivery_value, _observed

    if action in LISTS:
        return _read_page(client, args, action)
    page = _page(client, args['page_ref'])
    indices = args['indices'] if action == 'reader_batch_info' else [args['index']]
    if len(set(indices)) != len(indices) or any(i < 0 or i >= len(page.openids) for i in indices):
        raise WCEError('WECHAT_READER_SELECTION_INVALID')
    ids = [page.openids[i] for i in indices]
    route = ROUTES[action]
    if action == 'reader_tag_ids':
        raw = _post(client, route, {'openid': ids[0]})
    elif action == 'reader_info':
        raw = _get(client, route, {'openid': ids[0], 'lang': 'zh_CN'})
    else:
        raw = _post(client, route, {'user_list': [{'openid': i, 'lang': 'zh_CN'} for i in ids]})
    value = _delivery_value(raw, client, MAX_BODY)
    client.guard()
    if value.get('errcode', 0):
        return _observed(value)
    if action == 'reader_tag_ids':
        return _observed(value, index=indices[0], tag_ids=_tag_ids(value.get('tagid_list')))
    if action == 'reader_info':
        return _observed(value, reader=_profile(value, ids[0], indices[0]))
    rows = value.get('user_info_list')
    if type(rows) is not list or len(rows) != len(ids):
        _invalid()
    by_id = {}
    for row in rows:
        if type(row) is not dict or type(row.get('openid')) is not str or row['openid'] in by_id:
            _invalid()
        by_id[row['openid']] = row
    return _observed(value, readers=[_profile(by_id.get(i), i, n) for i, n in zip(ids, indices)])
