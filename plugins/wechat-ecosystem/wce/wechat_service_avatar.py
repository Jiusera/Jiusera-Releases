"""Upload an explicitly selected image to one observed service agent."""
from hashlib import sha256
from urllib.parse import urlencode

from . import upload_wire
from .contracts import WCEError
from .draft_group_wire import digest
from .http_transport import HTTPRequest
from .wechat_component_identity import _avatar
from .wechat_service_operations import AGENT,NICK
from .tools import schema

ACTION='set_service_avatar'
CHECK='check_service_avatar'
ROUTE='/customservice/kfaccount/uploadheadimg'


def specs(action,key,handle,confirm):
    from .wechat_content import ASSET,INLINE_IMAGE_MAX
    source={'oneOf':[schema({'asset_ref':ASSET}),
             schema({'mime_type':{'type':'string','enum':['image/jpeg','image/png']},
                     'base64':{'type':'string','minLength':4,'maxLength':4*((INLINE_IMAGE_MAX+2)//3)}})]}
    return {ACTION:action(ACTION,{'request_key':key,'confirm':confirm,'agent':AGENT,
                           'expected_nickname':NICK,'source':source}),
            CHECK:action(CHECK,{'operation_handle':handle})}


def _lookup(client,agent):
    from .wechat_content_ops import _get,_delivery_value
    val=_delivery_value(_get(client,'/cgi-bin/customservice/getkflist'),client)
    client.guard()
    if val.get('errcode',0):return None,None,None,val['errcode']
    items=val.get('kf_list')
    if type(items) is not list or any(type(i) is not dict for i in items):
        raise WCEError('WECHAT_SERVICE_RESPONSE_UNVERIFIED')
    rows=[i for i in items if i.get('kf_account')==agent]
    if not rows:return None,None,None,None
    if len(rows)!=1 or type(rows[0].get('kf_nick')) is not str or type(rows[0].get('kf_id')) not in (str,int) or not str(rows[0]['kf_id']).strip():
        raise WCEError('WECHAT_SERVICE_RESPONSE_UNVERIFIED')
    original=rows[0].get('kf_headimgurl')
    if type(original) is str and original.startswith('http://'):
        original='https://'+original[7:]
    safe=_avatar(original)
    return rows[0]['kf_nick'],digest(str(rows[0]['kf_id'])),digest(safe) if safe else None,None


def _check(db,client,row):
    from .wechat_content import _finish
    try:nick,identity,actual,err=_lookup(client,row['intent']['agent'])
    except WCEError:
        client.guard();nick=identity=actual=err=None
    before=row.get('previous_avatar')
    if err:observation={'state':'UNAVAILABLE','error_code':err}
    elif nick is None or identity!=row.get('seat_identity') or actual is None:observation={'state':'UNVERIFIED'}
    elif before is None:observation={'state':'REFERENCE_OBSERVED'}
    elif before!=actual:observation={'state':'REFERENCE_CHANGED'}
    else:observation={'state':'REFERENCE_UNCHANGED'}
    observation['image_bytes_verified']=False
    return _finish(db,client,row,row['state'],readback=observation)


def execute(db,client,args,action):
    from .wechat_content import _asset,_operation,_reserve,_at_send,_finish,public
    from .wechat_content_ops import _delivery_value
    from .current_draft_management import _save
    if action==CHECK:
        row=_operation(db,client.policy,handle=args['operation_handle'])
        if row['kind']!=ACTION:raise WCEError('WECHAT_SERVICE_AVATAR_OPERATION_MISMATCH')
        return _check(db,client,row) if row['state'] in ('ACCEPTED_UNVERIFIED','UNKNOWN') else public(row)
    client.guard('draft_save')
    mime,pixels=_asset(client.service,args['source'])
    secret=client.secret
    # Reuse the validated image multipart encoder; only the service endpoint and
    # original agent query differ from the standard permanent-image operation.
    form=upload_wire.build_request('permanent_cover',mime,pixels,secret)
    body_digest=sha256(pixels).hexdigest()
    effect=digest([client.binding_sha,args['agent'],body_digest])
    key=args['request_key']
    prior=db.execute('SELECT handle FROM request_keys WHERE key=?',(key,)).fetchone()
    if prior is None:
        pending=db.execute("""SELECT handle FROM operations WHERE json_extract(row_json,'$.intent.avatar_effect')=?
                              AND json_extract(row_json,'$.state') IN ('UNKNOWN','ACCEPTED_UNVERIFIED') LIMIT 1""",(effect,)).fetchone()
        if pending:return public(_operation(db,client.policy,handle=pending[0]))
    row=_reserve(db,client.policy,key,ACTION,{'agent':args['agent'],'avatar_effect':effect,
              'source_sha256':body_digest,'name_digest':digest(args['expected_nickname']),'request_key':key})
    if row['state']!='PREPARED':return public(row)
    nick,identity,before,err=_lookup(client,args['agent'])
    if err:return _finish(db,client,row,'REJECTED',error_code=err)
    if nick!=args['expected_nickname']:return _finish(db,client,row,'SOURCE_CHANGED')
    row.update(previous_avatar=before,seat_identity=identity);_save(db,row)
    path=ROUTE+'?'+urlencode({'access_token':upload_wire.secret_value(secret),'kf_account':args['agent']})
    raw=client.send(HTTPRequest('POST',path,form.headers,form.body),before_http=lambda:_at_send(db,row),capability='draft_save')
    try:value=_delivery_value(raw,client)
    except WCEError:
        client.guard();return public(row)
    client.guard()
    if 'errcode' not in value:return public(row)
    if value['errcode']:return _finish(db,client,row,'REJECTED',error_code=value['errcode'])
    _finish(db,client,row,'ACCEPTED_UNVERIFIED')
    return _check(db,client,row)
