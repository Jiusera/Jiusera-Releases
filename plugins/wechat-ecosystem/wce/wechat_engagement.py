"""Account-bound article metrics and moderation through the original WeChat broker."""
from datetime import date, datetime, timedelta, timezone
import math
import re

from .contracts import WCEError

CST = timezone(timedelta(hours=8))
DATA_ID = re.compile(r'[1-9][0-9]{0,18}')
COMMENT_ID = re.compile(r'(?:0|[1-9][0-9]{0,18})')
STATS_METRICS = ('read_user','share_user','zaikan_user','like_user','comment_count',
                 'collection_user','praise_money','read_subscribe_user','read_delivery_rate',
                 'read_finish_rate','read_avg_activetime')
MUTATIONS = {'reply_comment', 'feature_comment', 'unfeature_comment','remove_comment','remove_comment_reply'}


def fail(code):
    raise WCEError(code)


def _number(text, pattern):
    if type(text) is not str or not pattern.fullmatch(text) or int(text) >= 2**63:
        fail('WECHAT_COMMENT_ID_INVALID')
    return int(text)


def _date(text):
    try:
        value = date.fromisoformat(text)
    except (TypeError, ValueError):
        fail('WECHAT_REPORT_DATE_INVALID')
    if value.isoformat() != text:
        fail('WECHAT_REPORT_DATE_INVALID')
    return value


def _metrics(value):
    output = {}
    for name in STATS_METRICS:
        point = value.get(name)
        if name == 'praise_money':
            if type(point) is int and 0 <= point < 2**53:
                output[name] = point
        elif type(point) is int and point >= 0 or type(point) is float and math.isfinite(point) and point >= 0:
            output[name] = point
    return output


def _sources(values):
    if type(values) is not list:
        return []
    return [{'scene':value['scene_desc'][:80],'read_user':value['user_count']}
            for value in values[:64] if type(value) is dict and type(value.get('scene_desc')) is str
            and type(value.get('user_count')) is int and value['user_count']>=0]


def _article(item, start, end):
    from .publication_wire import article_url_supported

    if type(item) is not dict:
        fail('WECHAT_ARTICLE_STATS_UNVERIFIED')
    msgid = item.get('msgid')
    if type(msgid) is not str:
        fail('WECHAT_ARTICLE_STATS_UNVERIFIED')
    key = re.fullmatch(r'([1-9][0-9]{0,19})_([1-8])',msgid)
    if not key:
        fail('WECHAT_ARTICLE_STATS_UNVERIFIED')
    media = key[1]
    if int(media)>=2**64:
        fail('WECHAT_ARTICLE_STATS_UNVERIFIED')
    published = _date(item.get('ref_date'))
    if not start <= published <= end:
        fail('WECHAT_ARTICLE_STATS_SCOPE_CHANGED')
    details = item.get('detail_list')
    if type(details) is not list or len(details)>45 or any(type(d) is not dict for d in details):
        fail('WECHAT_ARTICLE_STATS_UNVERIFIED')
    snapshots = {}
    for entry in details:
        day = _date(entry.get('stat_date'))
        if not published<=day<published+timedelta(days=30):
            fail('WECHAT_ARTICLE_STATS_UNVERIFIED')
        snapshot = {'stat_date':day.isoformat(),'metrics':_metrics(entry),
                    'read_sources':_sources(entry.get('read_user_source'))}
        if snapshots.setdefault(day,snapshot) != snapshot:
            fail('WECHAT_ARTICLE_STATS_UNVERIFIED')
    latest = snapshots[max(snapshots)] if snapshots else None
    title = item.get('title')
    url = item.get('content_url')
    publish_type = item.get('publish_type')
    return {'msg_data_id':media,'index':int(key[2])-1,'published_at':published.isoformat(),
            'title':title[:128] if type(title) is str else None,
            'url':url if type(url) is str and article_url_supported(url) else None,
            'publish_type':publish_type if type(publish_type) is int and publish_type in (0,1) else None,
            'latest':latest}


def article_stats(client,args):
    from .http_transport import MAX_BODY
    from .wechat_content_ops import _delivery_value, _observed, _post
    start,end = _date(args['begin_date']),_date(args['end_date'])
    today = datetime.now(CST).date()
    if not date(2025,11,1)<=start==end<today:
        fail('WECHAT_REPORT_WINDOW_INVALID')
    result = _delivery_value(_post(client,'/datacube/getarticletotaldetail',
                                   {'begin_date':start.isoformat(),'end_date':end.isoformat()}),client,MAX_BODY)
    if result.get('errcode',0):
        return _observed(result)
    rows = result.get('list')
    if type(rows) is not list or len(rows)>320:
        fail('WECHAT_ARTICLE_STATS_UNVERIFIED')
    articles = {}
    for item in rows:
        row = _article(item,start,end)
        if articles.setdefault((row['msg_data_id'],row['index']),row) != row:
            fail('WECHAT_ARTICLE_STATS_UNVERIFIED')
    projected = sorted(articles.values(),key=lambda row:(row['published_at'],row['msg_data_id'],row['index']),reverse=True)
    delayed = result.get('is_delay')
    return _observed(result,items=projected,snapshot_semantics='LATEST_CUMULATIVE_PER_ARTICLE',
                     delayed=delayed if type(delayed) is bool else {'true':True,'false':False}.get(delayed) if type(delayed) is str else None)


def set_article_comments(db, client, args):
    from .publication_lock import draft_writer
    from .wechat_content import _operation, public
    from .wechat_content_ops import _record
    from .wechat_content import stable_account

    target = int(args['msg_data_id'])
    if target >= 2**63:
        fail('WECHAT_COMMENT_ID_INVALID')
    date = args['publication_date']
    payload = {'msg_data_id': target, 'index': args['index']}
    intent = {**payload, 'publication_date': date, 'enabled': args['enabled'],
              'retry_from': args.get('retry_from')}
    with draft_writer(client.policy.root, client.policy.data['appid']):
        used = db.execute('SELECT handle FROM request_keys WHERE key=?', (args['request_key'],)).fetchone()
        if used:
            original = _operation(db, client.policy, handle=used[0])
            if (original['kind'] != 'set_article_comments' or
                    original['binding_sha256'] != client.binding_sha or
                    any(original['intent'].get(k) != v for k, v in intent.items() if k != 'retry_from' or v is not None)):
                fail('WECHAT_CONTENT_REQUEST_KEY_CONFLICT')
            if original['state'] != 'PREPARED':
                return public(original)
            intent = original['intent']
        else:
            last = db.execute("""SELECT handle FROM operations
                WHERE json_extract(row_json,'$.kind')='set_article_comments'
                  AND json_extract(row_json,'$.account_key')=?
                  AND json_extract(row_json,'$.binding_sha256')=?
                  AND json_extract(row_json,'$.intent.msg_data_id')=?
                  AND json_extract(row_json,'$.intent.index')=?
                ORDER BY rowid DESC LIMIT 1""",
                (stable_account(client.policy.data), client.binding_sha, target, args['index'])).fetchone()
            prior = _operation(db, client.policy, handle=last[0]) if last else None
            if prior and prior['state'] == 'UNKNOWN':
                return public(prior)
            if args.get('retry_from') and (not prior or prior['state'] != 'REJECTED'
                                          or prior['operation_handle'] != args['retry_from']
                                          or prior['intent']['enabled'] != args['enabled']):
                fail('WECHAT_COMMENT_RETRY_SOURCE_INVALID')
            intent['previous'] = last[0] if last else None
            if prior and prior['intent']['enabled'] == args['enabled'] and not args.get('retry_from'):
                intent = prior['intent']

        observed = article_stats(client, {'begin_date': date, 'end_date': date})
        if observed['state'] == 'REJECTED':
            return observed
        if not any(row['msg_data_id'] == args['msg_data_id'] and row['index'] == args['index']
                   and row['publish_type'] == 0 for row in observed['items']):
            fail('WECHAT_COMMENT_ARTICLE_NOT_OBSERVED')
        route = '/cgi-bin/comment/open' if args['enabled'] else '/cgi-bin/comment/close'
        return _record(db, client, args, 'set_article_comments', payload, route, identity=intent)


def target_of(args):
    return {'msg_data_id':_number(args['msg_data_id'], DATA_ID), 'index':args.get('index', 0),
            'user_comment_id':_number(args['comment_id'], COMMENT_ID)}


def find_comment(client,args):
    from .wechat_content_ops import _comment_page
    # This offset is a hint from the rendered page, never the comment identity.
    start = args.get('observed_offset',0)
    offsets = [start] + ([0] if start else [])
    visited = set()
    while offsets and len(visited) < 5:
        item = offsets.pop(0)
        if item in visited:
            continue
        visited.add(item)
        result = _comment_page(client,{**args,'offset':item,'count':20,'selection':0})
        if result['state'] != 'OBSERVED':
            return None,result['error_code']
        for row in result['items']:
            if row['id'] == args['comment_id']:
                return row,None
        if result['next_offset'] is not None and result['next_offset'] not in visited:
            offsets.append(result['next_offset'])
    return None,88008


def _prior_reply(db,client,identity):
    from .wechat_content import _operation
    from .publication_contract import stable_account
    result = db.execute(
        """SELECT handle FROM operations
           WHERE json_extract(row_json,'$.kind')='reply_comment'
             AND json_extract(row_json,'$.account_key')=?
             AND json_extract(row_json,'$.intent.subject')=?
             AND json_extract(row_json,'$.state') IN ('UNKNOWN','COMPLETED','ALREADY_REPLIED','OBSERVED_REPLY')
           LIMIT 1""",
        (stable_account(client.policy.data),identity)).fetchone()
    return _operation(db,client.policy,handle=result[0]) if result else None


def mutate(db,client,args,action, *, automatic=False):
    from .wechat_content import _at_send, _finish, _request, _reserve, public
    from .wechat_content_ops import _delivery_value
    from .draft_group_wire import digest
    from .http_transport import TransportFailure
    target = target_of(args)
    subject = digest(target)
    payload = {**target}
    if action == 'reply_comment':
        text = args['content'].strip()
        if not text or len(text.encode())>600:
            fail('WECHAT_COMMENT_REPLY_TEXT_INVALID')
        payload['content'] = text
        prior = _prior_reply(db,client,subject)
        if prior:
            row, _ = find_comment(client,args) if prior['state']=='UNKNOWN' else (None,None)
            if row and row.get('reply'):
                return _finish(db,client,prior,'OBSERVED_REPLY',result={'reply':row['reply']})
            return public(prior)
    operation = _reserve(db,client.policy,args['request_key'],action,
                         {'subject':subject,'target':target,'content':payload.get('content'),
                          'automatic':automatic,'key':args['request_key']})
    if operation['state']!='PREPARED':
        return public(operation)
    visible,error = find_comment(client,args)
    if error is not None:
        return _finish(db,client,operation,'REJECTED',error_code=error)
    if action=='reply_comment' and visible.get('reply'):
        return _finish(db,client,operation,'ALREADY_REPLIED',result={'reply':visible['reply']})
    if action in {'feature_comment','unfeature_comment'} and visible.get('comment_type')==int(action=='feature_comment'):
        return _finish(db,client,operation,'COMPLETED')
    if action=='remove_comment_reply' and not visible.get('reply'):
        return _finish(db,client,operation,'COMPLETED')
    route = '/cgi-bin/comment/'+{'reply_comment':'reply/add','feature_comment':'markelect',
        'unfeature_comment':'unmarkelect','remove_comment':'delete','remove_comment_reply':'reply/delete'}[action]
    raw = client.send(_request(route,payload,client.secret),capability='draft_save',
                      before_http=lambda:_at_send(db,operation))
    if isinstance(raw,TransportFailure):
        return public(operation)
    try:
        result = _delivery_value(raw,client)
    except WCEError:
        return public(operation)
    code=result.get('errcode')
    if code==88005 and action=='reply_comment':
        return _finish(db,client,operation,'ALREADY_REPLIED',error_code=code)
    if code==0:
        return _finish(db,client,operation,'COMPLETED')
    if code in {40001,40014,42001,45009,48001,61007,88000,88001,88007,88008}:
        return _finish(db,client,operation,'REJECTED',error_code=code)
    return public(operation)
