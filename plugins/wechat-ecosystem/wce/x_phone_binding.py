"""Phone OAuth rendezvous. The verifier and X credential remain on this desktop."""

import base64
from contextlib import contextmanager
from hashlib import sha256
import json
import re
import secrets
import subprocess
from threading import Event, RLock, Thread
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, build_opener

from .contracts import Secret, WCEError
from .douyin_h5 import QR_SCRIPT
from .own_connection_policy import atomic_write, locked, read_optional
from .x_api import NoRedirect, SCOPES
from .x_platform import fingerprint, require, valid_application_name, valid_client_id
from . import x_spending

BASE = 'https://www.readysteadysound.com/jiusera/api/oauth/x'
PILOT_ROUTE = 'c8c01dcd9f1cc3341e0abdb35900ca5a3da19a527f222ed8b3139e7a0fd8de64'
_HANDLE = re.compile(r'[a-f0-9]{32}')
_PROVIDER_TX = re.compile(r'[A-Za-z0-9._~-]{16,128}')
_PUBLIC_STATE = re.compile(r'[A-Za-z0-9_-]{32,128}')
LIVE = frozenset(('STARTING', 'AWAITING_AUTHORIZATION', 'CLAIMING', 'CHECKING_PROFILE'))
REMOTE_TERMINAL = frozenset(('BOUND','DENIED','FAILED','CANCELLED','EXPIRED'))
ROUTES = ('start','status','claim','complete','cancel')


def opaque(value):
    return type(value) is str and _HANDLE.fullmatch(value) is not None


def qr_png(target):
    text = 'const payload=' + json.dumps(target) + '; const correction="M";\n' + QR_SCRIPT
    try:
        result = subprocess.run(['/usr/bin/osascript','-l','JavaScript'],input=text.encode(),
                                stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8)
        raw = result.stdout.strip().decode('ascii')
        if not result.returncode and raw.startswith('iVBORw0KGgo') and len(raw) < 256_000:
            return 'data:image/png;base64,' + raw
    except (OSError, UnicodeError, subprocess.SubprocessError):
        pass
    raise WCEError('X_PHONE_QR_UNAVAILABLE')


class Relay:
    def __init__(self, base=BASE, opener=None):
        address=urlsplit(base)
        if (address.scheme!='https' or not address.hostname or address.username or address.password
                or address.query or address.fragment or address.path!='/jiusera/api/oauth/x'):
            raise ValueError('Invalid fixed HTTPS X relay')
        self.base=base
        self.callback=base+'/callback'
        self.opener=opener or build_opener(NoRedirect())

    @property
    def rollout_ready(self):
        # The signed desktop release does not yet have a live X callback or
        # Activity receiver. Isolated relays exercise the full contract.
        return self.base != BASE

    def pilot_app(self, route_id):
        return self.base==BASE and PILOT_ROUTE is not None and route_id==PILOT_ROUTE

    def call(self, route, workspace, proof, **fields):
        if route not in ROUTES:
            raise ValueError('Invalid X relay route')
        url=self.base+'/'+route
        request=Request(url,data=json.dumps({'workspace_id':workspace,**fields}).encode(),method='POST',
                        headers={'Content-Type':'application/json','Accept':'application/json',
                                 'Authorization':'Bearer '+proof.reveal_for_adapter()})
        try:
            with self.opener.open(request,timeout=5) as reply:
                require(reply.status==200 and reply.geturl()==url,'X_PHONE_RELAY_UNAVAILABLE')
                raw=reply.read(8193)
        except HTTPError as error:
            try:
                code={404:'X_PHONE_SESSION_UNAVAILABLE',409:'X_PHONE_RELAY_STATE_CHANGED',
                      429:'X_PHONE_RELAY_BUSY',503:'X_PHONE_RELAY_NOT_READY'}.get(error.code,'X_PHONE_RELAY_UNAVAILABLE')
            finally:
                error.close()
            raise WCEError(code) from None
        except (OSError,URLError):
            raise WCEError('X_PHONE_RELAY_UNAVAILABLE') from None
        try:
            result=json.loads(raw) if len(raw)<=8192 else None
        except (ValueError,UnicodeError,RecursionError):
            result=None
        require(type(result) is dict and type(result.get('status')) is str,'X_PHONE_RELAY_INVALID')
        if route!='start':
            require(result.get('transaction')==fields['transaction'],'X_PHONE_RELAY_INVALID')
        return result

    def authorization(self, result, client, challenge):
        url=result.get('authorization_url')
        require(type(url) is str and len(url)<2300,'X_PHONE_RELAY_INVALID')
        try:
            parsed=urlsplit(url)
            values=parse_qs(parsed.query,strict_parsing=True,max_num_fields=8)
        except ValueError:
            raise WCEError('X_PHONE_RELAY_INVALID') from None
        expected={'client_id':[client],'redirect_uri':[self.callback],'code_challenge':[challenge],
                  'code_challenge_method':['S256'],'response_type':['code'],'scope':[' '.join(SCOPES)]}
        state=values.pop('state',[])
        require((parsed.scheme,parsed.netloc,parsed.path,parsed.fragment)==('https','x.com','/i/oauth2/authorize','')
                and values==expected and len(state)==1 and _PUBLIC_STATE.fullmatch(state[0])
                and result.get('redirect_uri')==self.callback
                and type(result.get('transaction')) is str and _PROVIDER_TX.fullmatch(result['transaction'])
                and result['status']=='AWAITING_AUTHORIZATION'
                and type(result.get('expires_in')) is int and 0<result['expires_in']<=300,'X_PHONE_RELAY_INVALID')
        return url


class PhoneBindings:
    def __init__(self, platform, relay=None, qr=qr_png, poll_seconds=1):
        self.platform=platform
        self.relay=relay or Relay()
        self.qr=qr
        self.poll_seconds=poll_seconds
        self.lock=RLock()
        self.worker=None
        self.workspace='x-'+fingerprint(['x-phone-workspace',str(platform.root.resolve())])
        self.directory=platform.root

    def routes(self):
        content=read_optional(self.directory/'phone-routes.json')
        if content is None:return {}
        require(type(content) is dict,'X_PHONE_ROUTE_INVALID')
        for key,row in content.items():
            require(type(row) is dict and set(row)=={'name','payer','purpose','client_id'}
                    and valid_client_id(row['client_id']) and all(valid_application_name(row[k]) for k in ('name','payer','purpose'))
                    and key==fingerprint(['x-phone-app',row['client_id']]),'X_PHONE_ROUTE_INVALID')
        return content

    @staticmethod
    def route_view(key,row):
        return {'route_id':key,**{name:row[name] for name in ('name','payer','purpose')}}

    def current_payer(self, routes):
        names={row['payer'] for row in routes.values()}
        saved=read_optional(self.directory/'phone-current-payer.json')
        if saved is not None:
            require(type(saved) is dict and set(saved)=={'payer'} and valid_application_name(saved['payer']),
                    'X_PAYER_SELECTION_INVALID')
            return saved['payer'] if saved['payer'] in names else None
        return next(iter(names)) if len(names)==1 else None

    def activate_payer(self, payer, expected_payer=None, expected_route_id=None):
        from .x_payer_removal import require_available
        self.platform._prepare()
        with locked(self.directory/'phone-flow.lock'), locked(self.directory/'connection.lock'):
            routes=self.routes()
            require(any(row['payer']==payer for row in routes.values()),'X_PAYER_NOT_REGISTERED')
            assigned = [key for key,row in routes.items() if row['payer']==payer]
            if expected_route_id is not None:
                require(assigned==[expected_route_id], 'X_PAYER_SELECTION_CHANGED')
            current=self.current_payer(routes)
            for key,row in routes.items():
                if row['payer'] in (payer,current):
                    require_available(self.platform,key)
            if current!=payer:
                require(current==expected_payer,'X_PAYER_SELECTION_CHANGED')
                last=read_optional(self.directory/'phone-latest.json')
                if last is not None:
                    active=self._state(last['request_id'])
                    require(active['state'] not in {'CLAIMING','CHECKING_PROFILE'} and
                            (active['state'] not in LIVE or active['deadline']<=self.platform.clock()),
                            'X_PHONE_AUTHORIZATION_IN_PROGRESS')
            if current != payer or (len(assigned)==1 and not self.app_explicitly_selected(assigned[0])):
                self.platform.app_access.clear_balance_evidence()
            atomic_write(self.directory/'phone-current-payer.json',{'payer':payer})
            if len(assigned)==1:
                # Keep the older payer file byte contract for software rollback.
                atomic_write(self.directory/'phone-current-explicit-app.json',{'route_id':assigned[0]})
        return {'payer':payer}

    def app_explicitly_selected(self, route_id):
        return read_optional(self.directory/'phone-current-explicit-app.json') == {'route_id':route_id}

    def require_current_app(self, account):
        routes=self.routes()
        if not routes:
            return
        current=self.current_payer(routes)
        require(current is not None,'X_PAYER_SELECTION_REQUIRED')
        assigned=[row for row in routes.values() if row['payer']==current]
        require(len(assigned)==1,'X_DESKTOP_APP_AMBIGUOUS')
        client=account.get('client_id') or self.platform._load()['client_id']
        require(assigned[0]['client_id']==client,'X_PAYER_AUTHORIZATION_REQUIRED')

    def assigned(self, connection_id=None, switch_application=False):
        if not self.relay.rollout_ready:
            return {'apps':[], 'state':'RELAY_NOT_ENABLED'}
        routes=self.routes()
        payer=self.current_payer(routes)
        if routes and payer is None:
            return {'apps':[],'state':'PAYER_SELECTION_REQUIRED'}
        routes={key:row for key,row in routes.items() if row['payer']==payer}
        if connection_id is not None:
            value=self.platform._load()
            c=self.platform._connection(connection_id,value,local=True)
            client=c.get('client_id',value['client_id'])
            if switch_application:
                routes={key:row for key,row in routes.items() if row['client_id']!=client}
            else:
                routes={key:row for key,row in routes.items() if row['client_id']==client
                        and c.get('payer_route',key)==key}
        return {'apps':[self.route_view(key,row) for key,row in routes.items()],
                'state':'AVAILABLE' if routes else 'PAYER_AUTHORIZATION_REQUIRED'}

    def save_route(self, client_id, name, payer, purpose, new_payer=False):
        from .x_payer_removal import require_available
        require(valid_client_id(client_id) and all(valid_application_name(x) for x in (name,payer,purpose)),
                'X_PHONE_ROUTE_INVALID')
        key=fingerprint(['x-phone-app',client_id])
        row={'client_id':client_id,'name':name,'payer':payer,'purpose':purpose}
        self.platform._prepare()
        with locked(self.directory/'phone-flow.lock'):
            routes=self.routes()
            require_available(self.platform,key)
            for current_key,current_app in routes.items():
                if current_app['payer'] == payer:
                    require_available(self.platform,current_key)
            require(key not in routes or routes[key]==row,'X_PHONE_ROUTE_ALREADY_ASSIGNED')
            require(not any(k!=key and item['purpose'].casefold()==purpose.casefold()
                            for k,item in routes.items()),'X_PHONE_PURPOSE_ALREADY_ASSIGNED')
            if key not in routes:
                if new_payer:
                    require(all(item['payer'] != payer for item in routes.values()), 'X_PAYER_LABEL_ALREADY_ASSIGNED')
                current=self.current_payer(routes)
                if current is not None and payer!=current:
                    atomic_write(self.directory/'phone-current-payer.json',{'payer':current})
                atomic_write(self.directory/'phone-routes.json',routes|{key:row})
        return self.route_view(key,row)

    def path(self, request_id):
        require(opaque(request_id),'X_PHONE_SESSION_INVALID')
        return self.directory/('phone-binding-'+request_id+'.json')

    def _state(self, request_id):
        row=read_optional(self.path(request_id))
        require(row is not None and row.get('request_id')==request_id,'X_PHONE_SESSION_UNAVAILABLE')
        return row

    def recent(self):
        pointer=read_optional(self.directory/'phone-latest.json')
        if pointer is None:return {'state':'NOT_STARTED'}
        return self.status(pointer['request_id'])

    def begin(self, route_id, request_id, consent, connection_id=None, binding_revision=None, switch_application=False,
              *, current_app_only=False, pilot=False):
        require(consent is True and opaque(request_id),'X_PHONE_CONSENT_REQUIRED')
        require((connection_id is None)==(binding_revision is None),'X_BINDING_CHANGED')
        require(not switch_application or connection_id is not None,'X_BINDING_CHANGED')
        require(self.relay.rollout_ready or (pilot and current_app_only and self.relay.pilot_app(route_id)),
                'X_PHONE_RELAY_NOT_READY')
        self.platform._prepare()
        intent={'route_id':route_id,'connection_id':connection_id,'binding_revision':binding_revision}
        if switch_application:intent['switch_application']=True
        if current_app_only:intent['current_app_only']=True
        with self.lock,locked(self.directory/'phone-flow.lock'):
            path=self.path(request_id)
            prior=read_optional(path)
            if prior is not None:
                require(prior.get('intent')==intent,'X_PHONE_SESSION_MISMATCH')
                return self._public(prior)
            routes=self.routes()
            route=routes.get(route_id)
            require(route is not None,'X_PHONE_ROUTE_UNAVAILABLE')
            if current_app_only:
                require(self.platform._desktop_payer_app(explicit=True)==(route_id,route),'X_PAYER_SELECTION_CHANGED')
            require(self.current_payer(routes) is not None,'X_PAYER_SELECTION_REQUIRED')
            require(route['payer']==self.current_payer(routes),'X_PAYER_AUTHORIZATION_REQUIRED')
            latest=read_optional(self.directory/'phone-latest.json')
            if latest:
                active=self._state(latest['request_id'])
                require(active['state'] not in LIVE or active['deadline']<=self.platform.clock(),
                        'X_PHONE_AUTHORIZATION_IN_PROGRESS')
            state=self.platform._load()
            if connection_id is not None:
                c=self.platform._connection(connection_id,state,binding_revision=binding_revision,local=True)
                if current_app_only:
                    from .x_cost_policy import require_cost
                    require_cost(self.platform,c,'legacy_identity')
                if switch_application:
                    require(c.get('client_id',state['client_id'])!=route['client_id'],'X_APPLICATION_CHANGED')
                else:
                    require(c.get('client_id',state['client_id'])==route['client_id']
                            and c.get('payer_route',route_id)==route_id,'X_APPLICATION_CHANGED')
                    require(set(c['scope'])<=set(SCOPES),'X_PHONE_USE_DESKTOP_FOR_EXISTING_SCOPE')
            if self.platform.flow and self.platform.flow.snapshot()['state'] in {'AWAITING_AUTHORIZATION','EXCHANGING'}:
                raise WCEError('X_AUTHORIZATION_IN_PROGRESS')
            row={'request_id':request_id,'intent':intent,'state':'STARTING','profile_request':False,
                 'deadline':self.platform.clock()+300,'consented_at':self.platform.clock(),
                 'payer':route['payer'],'application':route['name']}
            marks={cid:c['removal_marker'] for cid,c in state['connections'].items() if 'removal_marker' in c}
            worker=PhoneFlow(self,row,route,marks)
            if pilot:
                # The official, App-scoped start also proves readiness. No QR
                # or desktop OAuth is exposed until this one start is classified.
                try:
                    row.update(state='AWAITING_AUTHORIZATION',deadline=worker.prepare())
                except WCEError:
                    worker.cancel_unshown()
                    raise WCEError('X_PHONE_PILOT_NOT_READY') from None
            atomic_write(path,row)
            atomic_write(self.directory/'phone-latest.json',{'request_id':request_id})
            self.worker=worker
            self.worker.start()
            return self._public(row)

    def _public(self,row):
        public={k:row[k] for k in ('request_id','state','profile_request','payer','application','deadline','receipt','error')
                if k in row}
        if row['intent']['connection_id'] is not None:
            public['expected_connection_id']=row['intent']['connection_id']
        flow=self.worker
        if flow and flow.id==row['request_id'] and row['state']=='AWAITING_AUTHORIZATION':
            if flow.qr_image:
                public['qr_image']=flow.qr_image
        elif row['state'] in LIVE:
            if row['deadline']<=self.platform.clock():
                public['state']='EXPIRED'
            elif not flow or flow.id!=row['request_id']:
                public['state']='SESSION_ON_ORIGINAL_PROCESS'
        return public

    def status(self,request_id):
        with self.lock:
            return self._public(self._state(request_id))

    def cancel(self,request_id):
        with self.lock:
            row=self._state(request_id)
            if row['state'] not in LIVE:return self._public(row)
            flow=self.worker
            require(flow is not None and flow.id==request_id,'X_PHONE_SESSION_UNAVAILABLE')
            flow.cancel()
        return self.status(request_id)

    def close(self):
        if self.worker:self.worker.cancel()


class PhoneFlow:
    def __init__(self,manager,row,route,marks):
        self.manager,self.row,self.route,self.marks=manager,row,route,marks
        self.id=row['request_id']
        self.verifier=Secret(secrets.token_urlsafe(48))
        self.proof=Secret(secrets.token_urlsafe(32))
        self.stop=Event()
        self.qr_image=None
        self.transaction=None
        self.committed=False

    def start(self):
        Thread(target=self.run,daemon=True,name='OpenAhoy-X-Phone').start()

    def save(self,state,**fields):
        with self.manager.lock:
            self.row.update(state=state,**fields)
            atomic_write(self.manager.path(self.id),self.row)

    def call(self,stage,**fields):
        return self.manager.relay.call(stage,self.manager.workspace,self.proof,**fields)

    @contextmanager
    def commit_guard(self):
        with self.manager.lock:
            require(not self.stop.is_set() and self.row['state']=='CHECKING_PROFILE',
                    'X_AUTHORIZATION_CANCELLED_OR_EXPIRED')
            yield
            self.committed=True

    def cancel(self):
        with self.manager.lock:
            if self.row['state'] in LIVE and not self.committed:
                self.stop.set()
                self.save('CANCELLED')

    def prepare(self):
        challenge=base64.urlsafe_b64encode(sha256(self.verifier.reveal_for_adapter().encode()).digest()).decode().rstrip('=')
        client=self.route['client_id']
        start=self.call('start',client_id=client,code_challenge=challenge)
        url=self.manager.relay.authorization(start,client,challenge)
        self.transaction=start['transaction']
        self.qr_image=self.manager.qr(url)
        return self.manager.platform.clock()+start['expires_in']

    def cancel_unshown(self):
        if self.transaction:
            try:self.call('cancel',transaction=self.transaction)
            except WCEError:pass
        self.qr_image=self.verifier=self.proof=None

    def run(self):
        platform=self.manager.platform
        try:
            if self.transaction is None:
                deadline=self.prepare()
                with self.manager.lock:
                    if self.stop.is_set():return
                    self.save('AWAITING_AUTHORIZATION',deadline=deadline)
            while not self.stop.is_set() and platform.clock()<self.row['deadline']:
                try:
                    remote=self.call('status',transaction=self.transaction)['status']
                except WCEError as error:
                    if error.code not in ('X_PHONE_RELAY_UNAVAILABLE','X_PHONE_RELAY_BUSY'):raise
                    remote='AWAITING_AUTHORIZATION'
                if remote=='CODE_READY':
                    self.bind()
                    return
                if remote in REMOTE_TERMINAL:
                    self.save(remote if remote!='BOUND' else 'FAILED')
                    return
                require(remote=='AWAITING_AUTHORIZATION','X_PHONE_RELAY_STATE_CHANGED')
                self.stop.wait(self.manager.poll_seconds)
            if not self.stop.is_set():self.save('EXPIRED')
        except WCEError as error:
            if not self.stop.is_set() and not self.committed:
                self.save('FAILED',error=error.code)
        except Exception:
            if not self.stop.is_set() and not self.committed:
                self.save('FAILED',error='X_PHONE_RESULT_UNKNOWN')
        finally:
            self.qr_image=None
            if self.stop.is_set() and self.transaction:
                try:self.call('cancel',transaction=self.transaction)
                except WCEError:pass
            self.verifier=self.proof=None

    def bind(self):
        platform=self.manager.platform
        intent=self.row['intent']
        assignment=(intent['route_id'],self.route) if intent.get('current_app_only') else None
        if assignment is not None:
            with locked(platform.root/'connection.lock'):
                require(platform._desktop_payer_app(explicit=True)==assignment,'X_PAYER_SELECTION_CHANGED')
                if intent['connection_id'] is not None:
                    platform._connection(intent['connection_id'],binding_revision=intent['binding_revision'],local=True)
        with self.manager.lock:
            require(not self.stop.is_set(),'X_AUTHORIZATION_CANCELLED_OR_EXPIRED')
            self.save('CLAIMING')
        result=self.call('claim',transaction=self.transaction)
        code=result.get('code')
        require(result.get('status')=='CLAIMED' and type(code) is str and 0<len(code)<4096
                and code.isascii() and code.isprintable(),'X_PHONE_RELAY_INVALID')
        client=self.route['client_id']
        try:
            with x_spending.request(platform.api,'phone_code',(client,self.manager.relay.callback)):
                tokens=platform.api.exchange(client,code,self.verifier.reveal_for_adapter(),
                                             redirect_uri=self.manager.relay.callback)
            del code
            from .x_platform import credential, _stored_tokens
            secret=credential(tokens,scopes=SCOPES)
            with self.manager.lock:
                require(not self.stop.is_set(),'X_AUTHORIZATION_CANCELLED_OR_EXPIRED')
                # Durable dispatch evidence precedes the only chargeable read.
                self.save('CHECKING_PROFILE',profile_request=True)
            with x_spending.request(platform.api,'phone_profile'):
                profile=platform.api.profile(Secret(_stored_tokens(secret)['access_token']),phone=True)
            receipt=platform._finish(client,tokens,self.commit_guard,expected_connection_id=intent['connection_id'],
                                     application_name=self.route['name'],expected_binding=intent['binding_revision'],
                                     removal_markers=self.marks,scopes=SCOPES,verified_profile=profile,
                                     payer_route=intent['route_id'],switch_application=intent.get('switch_application',False),
                                     current_assignment=assignment)
            self.save('BOUND',receipt=receipt)
        except Exception:
            try:self.call('complete',transaction=self.transaction,outcome='FAILED')
            except WCEError:pass
            raise
        try:
            ack=self.call('complete',transaction=self.transaction,outcome='BOUND')
            require(ack.get('status')=='BOUND','X_PHONE_RELAY_STATE_CHANGED')
        except WCEError:
            self.save('BOUND',error='X_PHONE_RETURN_CONFIRM_UNAVAILABLE')
