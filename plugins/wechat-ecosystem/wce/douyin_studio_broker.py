"""Client of the same-origin managed Douyin Studio. Proof stays in Keychain."""
from datetime import datetime, timedelta
from hashlib import sha256
import json
import re
import secrets
from urllib.error import HTTPError
from urllib.request import Request
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from .contracts import WCEError
from .douyin_auth import H5_VIDEO_MIME, TX

REF = re.compile(r'[a-f0-9]{32}')
STUDIO_JSON_BYTES = 8192
DRAFT_WRITE_ROUTES = {'/drafts/create', '/drafts/edit'}


def studio_json(payload):
    return json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode()
STATUS_MAP = {'AUTHORIZATION_REQUIRED':'NOT_AUTHORIZED','SCOPE_UNAVAILABLE':'NOT_AUTHORIZED',
              'MISSING':'PENDING','NOT_CONNECTED':'SOURCE_NOT_CONNECTED',
              'SERVICE_NOT_READY':'SOURCE_NOT_CONNECTED','RATE_LIMITED':'RATE_LIMITED'}


class StudioClient:
    def __init__(self, binding, *, keychain=None):
        self.binding=binding
        self.keychain=keychain

    def credential(self, connection):
        from .own_keychain import NativeKeychain
        keychain=self.keychain or NativeKeychain()
        scope=sha256(('douyin-studio:'+self.binding.root.name+':'+connection).encode()).hexdigest()
        ticket=keychain.load(scope)
        if ticket is None:
            return keychain,scope,None
        raw=ticket.reveal_for_adapter().split('.')
        if len(raw)!=2 or not all(TX.fullmatch(x) for x in raw):
            raise WCEError('DOUYIN_STUDIO_PROOF_UNAVAILABLE')
        return keychain,scope,raw

    def request(self, action, payload, proof, **headers):
        endpoint=self.binding.broker.base+'/studio'+action
        body=studio_json(payload) if type(payload)is dict else payload
        if action in DRAFT_WRITE_ROUTES and len(body)>STUDIO_JSON_BYTES:
            return {'status':'METADATA_TRANSPORT_LIMIT','max_bytes':STUDIO_JSON_BYTES}
        request=Request(endpoint,method='POST',data=body,headers={'Content-Type':'application/json',
                        'Authorization':'Bearer '+proof,'Accept':'application/json',**headers})
        try:
            with self.binding.broker.open(request,timeout=30) as response:
                data=response.read(256*1024+1)
        except HTTPError as error:
            with error:
                if 300<=error.code<400:
                    return {'status':'PROVIDER_UNAVAILABLE'}
                data=error.read(256*1024+1)
                if not data.lstrip().startswith(b'{'):
                    if error.code==404:
                        return {'status':'SERVICE_NOT_READY'}
                    if error.code==413:
                        return {'status':'TRANSPORT_BODY_LIMIT'}
                    if error.code==507:
                        return {'status':'STORAGE_EXHAUSTED'}
        except OSError:
            return {'status':'RESULT_UNKNOWN'}
        try:
            value=json.loads(data) if len(data)<=256*1024 else None
        except (ValueError,RecursionError):
            value=None
        if type(value)is not dict or type(value.get('status'))is not str:
            return {'status':'RESULT_UNKNOWN'}
        return value

    def connect(self, connection):
        if connection not in self.binding._read():
            return {'status':'ACCOUNT_MISMATCH'}
        prior=self.binding.authorized.get(connection)
        if prior is None or prior[2]<=self.binding.clock():
            return {'status':'AUTHORIZATION_REQUIRED'}
        transaction,legacy,_=prior
        try:
            keychain,scope,stored=self.credential(connection)
            if stored and stored[0]!=transaction:
                existing=self.request('/capabilities',{},stored[1])
                if existing['status']!='AUTHORIZATION_REQUIRED':
                    return existing
                stored=None
            if stored:
                proof=stored[1]
            else:
                proof=secrets.token_urlsafe(32)
                keychain.replace(scope,transaction+'.'+proof)
        except WCEError:
            return {'status':'PROOF_UNAVAILABLE'}
        return self.request('/session',{'transaction':transaction,'connection_id':connection},legacy,
                            **{'X-Studio-Proof':proof})

    def call(self, connection, action, payload, **headers):
        try:
            _,_,stored=self.credential(connection)
        except WCEError:
            return {'status':'PROOF_UNAVAILABLE'}
        if stored is None:
            return {'status':'NOT_CONNECTED'}
        return self.request(action,payload,stored[1],**headers)

    def review(self, url, asset_ref, offset, limit):
        remote=urlsplit(url)
        trusted=urlsplit(self.binding.broker.base)
        prefix=trusted.path+'/studio/review/'+asset_ref
        match=re.fullmatch(re.escape(prefix)+r'/[0-9]{1,12}/[a-f0-9]{64}\.(mp4|mov)',remote.path)
        if (remote.scheme,remote.netloc)!=(trusted.scheme,trusted.netloc) or remote.query or remote.fragment or not match:
            raise WCEError('DOUYIN_REVIEW_UNAVAILABLE')
        mime=H5_VIDEO_MIME[match[1]]
        request=Request(url,headers={'Range':f'bytes={offset}-{offset+limit-1}'})
        try:
            with self.binding.broker.open(request,timeout=20) as response:
                bounds=re.fullmatch(r'bytes ([0-9]+)-([0-9]+)/([0-9]+)',response.headers.get('Content-Range',''))
                if response.status!=206 or not bounds or response.headers.get_content_type()!=mime:
                    raise ValueError()
                first,last,total=map(int,bounds.groups())
                if first!=offset or not first<=last<total or last-first+1>limit:
                    raise ValueError()
                content=response.read(limit+1)
                if len(content)!=last-first+1:
                    raise ValueError()
                return total,content,mime
        except (OSError,ValueError):
            raise WCEError('DOUYIN_REVIEW_UNAVAILABLE') from None

    def read_home(self, connection):
        reply=self.call(connection,'/capabilities',{})
        if reply.get('status')!='ACTIVE':
            reason=STATUS_MAP.get(reply.get('status'),'UNAVAILABLE')
            return {'audience':{'status':reason},'published':{'status':reason},'remote_drafts':{'status':reason}}
        actions=reply.get('actions')
        if type(actions)is not dict:
            return {'audience':{'status':'UNAVAILABLE'},'published':{'status':'UNAVAILABLE'},'remote_drafts':{'status':'UNAVAILABLE'}}
        followers=self.read(connection,actions,'followers','/account/followers',period(self.binding.clock()))
        works=self.read(connection,actions,'list','/works/list',{'cursor':0,'count':12})
        return {'audience':audience(followers),'published':page(works),
                'remote_drafts':self.call(connection,'/drafts/list',{'count':12})}

    def read(self, connection, actions, capability, route, payload):
        current=actions.get(capability)
        status=current.get('status') if type(current)is dict else None
        if status=='READY':
            return self.call(connection,route,payload)
        return {'status':status or 'PROVIDER_UNAVAILABLE'}


def period(clock=None):
    tz=ZoneInfo('Asia/Shanghai')
    now=datetime.now(tz) if clock is None else datetime.fromtimestamp(clock,tz)
    end=now.date()-timedelta(days=1)
    return {'begin_date':(end-timedelta(days=29)).isoformat(),'end_date':end.isoformat()}


def page(reply):
    cursor=reply.get('next_cursor')
    if type(cursor)is int and 0<=cursor<2**63:
        return dict(reply,next_cursor=str(cursor))
    return reply


def audience(reply):
    if reply['status']!='OBSERVED':
        return {'status':STATUS_MAP.get(reply['status'],'UNAVAILABLE')}
    latest,growth=reply.get('latest_total'),reply.get('growth')
    latest=latest if type(latest)is dict else {}
    growth=growth if type(growth)is dict else {}
    return {'status':'OBSERVED','source':reply.get('source'),'sampled_at':reply.get('observed_at'),
            'total':latest.get('value'),'as_of_date':latest.get('as_of_date'),
            'period_start':growth.get('begin_date'),'period_end':growth.get('end_date'),
            'start_total':growth.get('begin_total'),'end_total':growth.get('end_total')}
