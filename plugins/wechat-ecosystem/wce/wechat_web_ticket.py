"""Check an account's ability to obtain a JS-SDK ticket without exposing it."""
from time import time as wall_time

from .contracts import WCEError
from .http_transport import TransportFailure
from .publication_lock import draft_writer
from .wechat_content import _at_send, _finish, _operation, _reserve, public

WRITES = {'check_sdk_ticket'}
READS = set()

def actions(action,key,handle,confirm):
    return {'check_sdk_ticket':action('check_sdk_ticket',{
        'request_key':key,'confirm':confirm,'ticket_type':{'type':'string','enum':['jsapi','wx_card']}},
        {'retry_from':handle})}

def execute(db,client,args,action):
    import json
    from urllib.parse import urlencode
    from .http_transport import HTTPRequest
    from .upload_wire import secret_value
    from .wechat_content_ops import _delivery_value
    kind = args['ticket_type']
    with draft_writer(client.policy.root,client.policy.data['appid']):
        cached = db.execute("""SELECT row_json FROM operations
            WHERE json_extract(row_json,'$.kind')=? AND json_extract(row_json,'$.binding_sha256')=?
            AND json_extract(row_json,'$.intent.ticket_type')=? ORDER BY rowid DESC LIMIT 1""",
            (action,client.binding_sha,kind)).fetchone()
        latest = json.loads(cached[0]) if cached else None
        keyed = db.execute('SELECT handle FROM request_keys WHERE key=?',(args['request_key'],)).fetchone()
        if keyed:
            old = _operation(db,client.policy,handle=keyed[0])
            if (old['kind']!=action or old['intent']['ticket_type']!=kind
                    or (args.get('retry_from') and old['intent'].get('retry_from')!=args['retry_from'])):
                raise WCEError('WECHAT_CONTENT_REQUEST_KEY_CONFLICT')
            if old['state']!='PREPARED':
                return public(old)
        now = int(wall_time())
        if latest and latest['state']=='COMPLETED' and now<latest['result']['expires_at']:
            if args.get('retry_from'):raise WCEError('WECHAT_WEB_TICKET_RETRY_UNAVAILABLE')
            # Index new keys to the same observation for exact subsequent status_by_key recovery.
            db.execute('INSERT OR IGNORE INTO request_keys VALUES(?,?)',(args['request_key'],latest['operation_handle']))
            db.commit()
            return public(latest)
        intent={'ticket_type':kind}
        if args.get('retry_from'):
            old=_operation(db,client.policy,handle=args['retry_from'])
            if (not latest or old['operation_handle']!=latest['operation_handle'] or (old['state']!='REJECTED' and not (old['state']=='UNKNOWN' and now>=old.get('result',{}).get('recheck_after',float('inf'))))
                    or old['kind']!=action or old['intent']['ticket_type']!=kind):
                raise WCEError('WECHAT_WEB_TICKET_RETRY_UNAVAILABLE')
            intent['retry_from']=old['operation_handle']
        elif latest and latest['state'] in ('UNKNOWN','REJECTED'):
            db.execute('INSERT OR IGNORE INTO request_keys VALUES(?,?)',(args['request_key'],latest['operation_handle']))
            db.commit()
            return public(latest)
        elif latest and latest['state']=='COMPLETED':
            intent['expired_observation']=latest['operation_handle']
        if latest and latest['state']=='PREPARED':
            intent=latest['intent']
        row=_reserve(db,client.policy,args['request_key'],action,intent)
        if row['state']!='PREPARED':return public(row)
        secret=client.secret
        req=HTTPRequest('GET','/cgi-bin/ticket/getticket?'+urlencode({'access_token':secret_value(secret),'type':kind}),{},b'')
        row['result']={'ticket_type':kind,'recheck_after':now+7200}
        incoming=client.send(req,before_http=lambda:_at_send(db,row))
        if isinstance(incoming,TransportFailure):return public(row)
        try:
            v=_delivery_value(incoming,client)
        except WCEError:
            return public(row)
        if v.get('errcode'):
            return _finish(db,client,row,'REJECTED',error_code=v['errcode'],result={'ticket_type':kind})
        ticket,ttl=v.get('ticket'),v.get('expires_in')
        if (v.get('errcode')!=0 or type(ticket) is not str or not ticket.strip() or len(ticket)>2048
                or type(ttl) is not int or not 0<ttl<=7200):
            return public(row)
        # Only the dated observation is retained. H5 signing needs the site's own secret store and domain.
        return _finish(db,client,row,'COMPLETED',result={'ticket_type':kind,'observed_at':now,'expires_at':now+ttl,
            'observation':'TICKET_ISSUED','wx_config_verified':False})
