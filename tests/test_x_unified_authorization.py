"""Exercise unified X authorization through the registered MCP routes."""
from contextlib import closing, nullcontext
from functools import partial
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Event
from time import monotonic, sleep
from urllib.parse import parse_qs, urlencode, urlsplit
from unittest import TestCase
from unittest.mock import patch

import test_x_publication_spending as fixture
from wce.own_connection_policy import atomic_write
from wce.contracts import Secret, WCEError
from wce.x_api import CALLBACK, SCOPES
from wce.x_oauth import OAuthFlow
from wce.x_phone_binding import BASE, PhoneBindings, Relay
from wce.x_platform import fingerprint

A, B = fixture.A, fixture.B
TOKEN = {'access_token':'fixture-123', 'refresh_token':'synthetic-refresh', 'token_type':'bearer',
         'expires_in':7200, 'scope':' '.join(SCOPES)}
class RelayFixture(Relay):
    """Use the normal canonical URL verifier and exercise only synthetic responses."""
    def __init__(self, production=False):
        super().__init__(BASE if production else 'https://relay.invalid/jiusera/api/oauth/x')
        self.calls = []
        self.approve = Event()

    def call(self, stage, workspace, _proof, **fields):
        self.calls.append(stage)
        transaction = 'a'*32
        if stage=='start':
            params = {'client_id':fields['client_id'], 'redirect_uri':self.callback, 'response_type':'code',
                      'code_challenge':fields['code_challenge'], 'code_challenge_method':'S256',
                      'scope':' '.join(SCOPES), 'state':'b'*43}
            return {'status':'AWAITING_AUTHORIZATION','transaction':transaction,'expires_in':300,
                    'redirect_uri':self.callback,'authorization_url':'https://x.com/i/oauth2/authorize?'+urlencode(params)}
        if stage=='status':
            return {'status':'CODE_READY' if self.approve.is_set() else 'AWAITING_AUTHORIZATION'}
        if stage=='claim':
            return {'status':'CLAIMED','code':'synthetic-approval'}
        return {'status':fields.get('outcome','CANCELLED')}


class UnifiedXAuthorization(TestCase):
    def setUp(self):
        case=fixture.TestPublicationSpending()
        case.setUp()
        self.addCleanup(case.doCleanups)
        self.addCleanup(case.x.close)
        self.case,self.x,self.ui=case,case.x,case.ui
        self.x.flow_factory=partial(OAuthFlow,server_factory=lambda _addr,handler:
                                    ThreadingHTTPServer(('127.0.0.1',0),handler))
        self.a={'connection_id':A,'binding_revision':case.rev[A]}
        self.b={'connection_id':B,'binding_revision':case.rev[B]}

    def register(self, client='fixture-client-a', payer='Payer A', activate=True, expected=None):
        route=self.ui('PHONE_APP_SAVE',client_id=client,name=payer+' App',payer=payer,purpose=client,confirm=True)
        if activate:
            self.ui('PAYER_ACTIVATE',payer=payer,expected_route_id=route['route_id'],
                    confirm=True,**({'expected_payer':expected} if expected else {}))
        return route['route_id']

    def args(self, request='a', target=None, **opts):
        return {'request_id':request*32,'consent':True,**(target or {}),**opts}

    def error(self, code, operation='USER_AUTHORIZE', **args):
        self.case.error('x.ui.action',code,operation=operation,arguments=args)

    def start(self, request='a', target=None, **opts):
        return self.ui('USER_AUTHORIZE',**self.args(request,target,**opts))

    def refresh_token(self, profile=fixture.PROFILE, *, token=TOKEN):
        self.case.opener.queue('POST','/2/oauth2/token',token)
        self.case.opener.queue('GET','/2/users/me',{'data':profile})

    def callback(self, start, *, deny=False):
        parsed=urlsplit(start['authorization_url'])
        fields=parse_qs(parsed.query)
        self.assertEqual((parsed.scheme,parsed.netloc,parsed.path),('https','x.com','/i/oauth2/authorize'))
        self.assertEqual(fields['redirect_uri'],[CALLBACK])
        self.assertEqual(fields['code_challenge_method'],['S256'])
        args={'state':fields['state'][0], **({'error':'access_denied'} if deny else {'code':'synthetic-approval'})}
        with closing(HTTPConnection('127.0.0.1',self.x.flow.server.server_port,timeout=2)) as http:
            http.request('GET','/x/callback?'+urlencode(args),headers={'Host':'127.0.0.1:62197'})
            response=http.getresponse()
            self.assertEqual(response.status,303)
            cookie=response.getheader('Set-Cookie').split(';')[0]
            response.read()
            http.request('GET','/x/done',headers={'Host':'127.0.0.1:62197','Cookie':cookie})
            outcome=http.getresponse().read().decode()
            http.request('GET','/x/done',headers={'Host':'127.0.0.1:62197'})
            public=http.getresponse().read().decode()
        self.assertNotIn('synthetic-approval',outcome)
        return fields['client_id'][0],outcome,public

    def wait(self, request, target, state):
        deadline=monotonic()+3
        while monotonic()<deadline:
            result=self.start(request,target,resume=True)
            if result['state']==state:
                return result
            sleep(.015)
        self.fail(result)

    def phone(self):
        relay=RelayFixture()
        qr_seen=[]
        def render(url):
            qr_seen.append(urlsplit(url).path)
            return 'data:image/png;base64,iVBORw0KGgo='
        self.x._phone_bindings=PhoneBindings(self.x,relay,qr=render,poll_seconds=.015)
        return relay,qr_seen

    def test_configured_default_uses_one_real_desktop_callback_and_ignores_old_draft(self):
        self.error('X_DESKTOP_APP_REQUIRED',**self.args())
        self.register(activate=False)
        self.error('X_PAYER_SELECTION_REQUIRED',**self.args())
        route=self.register()
        self.ui('APP_DRAFT_SAVE',client_id='fixture-other',application_name='Unrelated old draft',expected_user_id='123')
        before=self.x._load()
        start=self.start()
        self.assertEqual(start['transport'],'desktop')
        self.assertEqual(self.start(resume=True),start)
        self.error('X_AUTHORIZATION_SESSION_MISMATCH',**self.args(target=self.a,resume=True))
        self.error('X_AUTHORIZATION_IN_PROGRESS',**self.args('b',self.b))
        self.assertEqual(self.case.opener.calls,[])
        self.refresh_token({'id':'789','name':'Fixture new','username':'fixture_new'})
        client,outcome,_=self.callback(start)
        self.assertEqual(client,'fixture-client-a')
        self.assertIn('账号已核对并保存',outcome)
        self.assertEqual(self.start(resume=True)['result']['connection_id'],'x-789')
        loaded=self.x._load()['connections']
        self.assertEqual(loaded['x-789']['payer_route'],route)
        self.assertEqual({cid:loaded[cid] for cid in (A,B)},before['connections'])
        self.assertEqual(self.ui('PHONE_APPS')['state'],'RELAY_NOT_ENABLED')

    def test_same_app_wrong_identity_cancel_and_failed_exchange_preserve_bytes(self):
        self.register()
        old=self.x.root/'connection.json'
        raw=old.read_bytes()
        wait=self.start(target=self.a)
        self.assertEqual(self.ui('USER_AUTHORIZE_CANCEL',request_id='a'*32)['state'],'CANCELLED')
        self.assertEqual(old.read_bytes(),raw)
        wait=self.start('b',self.a)
        self.refresh_token({'id':'456','name':'Fixture B','username':'fixture_b'})
        _,outcome,public=self.callback(wait)
        self.assertIn('原授权已保留',outcome)
        self.assertNotIn('原授权已保留',public)
        self.assertEqual(old.read_bytes(),raw)
        wait=self.start('c',self.a)
        self.case.opener.queue('POST','/2/oauth2/token',{},status=403)
        _,outcome,public=self.callback(wait)
        self.assertIn('HTTP 403',outcome)
        self.assertNotIn('HTTP 403',public)
        self.assertEqual(old.read_bytes(),raw)
        wait=self.start('d',self.a)
        self.refresh_token()
        self.callback(wait)
        self.assertEqual(self.start('d',self.a,resume=True)['state'],'BOUND')
        self.assertEqual(self.x._connection(A)['binding_revision'],self.a['binding_revision'])
        self.assertTrue(self.x._spending_view(self.x._connection(A))['enabled'])

    def test_payer_change_rejects_desktop_before_profile_and_held_receipts_stay_local(self):
        route_a=self.register()
        route_b=self.register('fixture-client-b','Payer B',False)
        old=self.x.root/'connection.json'
        raw=old.read_bytes()
        start=self.start(target=self.a)
        self.ui('PAYER_ACTIVATE',payer='Payer B',expected_payer='Payer A',expected_route_id=route_b,confirm=True)
        self.case.opener.queue('POST','/2/oauth2/token',TOKEN)
        _,outcome,_=self.callback(start)
        self.assertIn('App 已变化',outcome)
        self.assertEqual(old.read_bytes(),raw)
        self.assertEqual([c[:2] for c in self.case.opener.calls],[('POST','/2/oauth2/token')])
        self.case.local_receipt(A,'previous-post','post',{'text':'fixture original'},{'post_id':'901'})
        original=self.x._attempt_path(A,'post','previous-post')
        previous=original.read_bytes()
        cross=self.start('b',self.a)
        self.refresh_token()
        self.assertEqual(self.callback(cross)[0],'fixture-client-b')
        self.assertEqual(self.start('b',self.a,resume=True)['state'],'BOUND')
        current=self.x._connection(A)
        self.assertEqual((current['client_id'],current['payer_route']),('fixture-client-b',route_b))
        self.assertIn(fingerprint(['x','fixture-client-a','123']),self.x._load()['retired'][A])
        self.assertFalse(self.x._spending_view(current)['enabled'])
        self.assertEqual(original.read_bytes(),previous)
        self.assertEqual(self.ui('ATTEMPT_LOCAL_STATUS',connection_id=A,kind='post',attempt_id='previous-post')['state'],'SUCCEEDED')
        new_target={'connection_id':A,'binding_revision':current['binding_revision']}
        self.error('X_ORIGINAL_APPLICATION_UNAVAILABLE','ORIGINAL_AUTHORIZE',consent=True,
                   **new_target,kind='post',attempt_id='previous-post')
        self.case.error('x.posts.readback','X_PUBLICATION_SPEND_DISABLED',connection_id=A,attempt_id='previous-post')
        self.case.rev[A]=current['binding_revision']
        self.case.change(A,True)
        self.case.error('x.posts.readback','X_ORIGINAL_APPLICATION_UNAVAILABLE',connection_id=A,attempt_id='previous-post')
        self.case.queue_post('Fresh fixture publication',pid='93001')
        result=self.case.ok('own.x.production',connection_id=A,action='start',text='Fresh fixture publication')
        self.assertEqual(result['state'],'MATCHED')
        written=self.x._attempt_path(A,'post',result['post_attempt_id']).read_bytes()
        self.assertIn(current['credential_scope'].encode(),written)
        directory=self.ui('PAYER_DIRECTORY',period='CURRENT')
        self.assertEqual(directory['current_payer'],'Payer B')
        self.assertTrue(any(g['route_id']==route_a and g['accounts'][0]['historical'] for g in directory['groups']))
        self.assertEqual(original.read_bytes(),previous)

    def test_original_recovery_is_bound_to_receipt_account_and_original_app(self):
        self.register('fixture-client-b','Payer B')
        self.case.local_receipt(A,'original-post','post',{'text':'fixture'},{'post_id':'901'})
        old=self.x._attempt_path(A,'post','original-post')
        original=old.read_bytes()
        self.error('X_ORIGINAL_ACCOUNT_MISMATCH','ORIGINAL_AUTHORIZE',**self.b,kind='post',attempt_id='original-post',consent=True)
        begin=self.ui('ORIGINAL_AUTHORIZE',**self.a,kind='post',attempt_id='original-post',consent=True)
        self.refresh_token()
        client,outcome,_=self.callback(begin)
        self.assertEqual(client,'fixture-client-a')
        self.assertIn('账号已核对并保存',outcome)
        self.assertEqual(self.x._connection(A)['binding_revision'],self.a['binding_revision'])
        self.assertEqual(old.read_bytes(),original)
        self.assertEqual(self.ui('PAYER_DIRECTORY',period='CURRENT')['current_payer'],'Payer B')
        self.assertFalse(any(call[1]=='/2/tweets' for call in self.case.opener.calls))

    def test_unknown_post_still_holds_original_request_after_rebind(self):
        self.register()
        next_route=self.register('fixture-client-b','Payer B',False)
        self.case.opener.queue('POST','/2/tweets',OSError('synthetic response lost'))
        original=self.case.ok('own.x.production',connection_id=A,action='start',text='Fixture unknown post')
        self.assertEqual(original['state'],'RESULT_UNKNOWN')
        original_key=original['post_attempt_id']
        path=self.x._attempt_path(A,'post',original_key)
        raw=path.read_bytes()
        self.ui('PAYER_ACTIVATE',payer='Payer B',expected_payer='Payer A',expected_route_id=next_route,confirm=True)
        start=self.start(target=self.a)
        self.refresh_token()
        self.callback(start)
        self.case.rev[A]=self.x._connection(A)['binding_revision']
        self.case.change(A,True)
        pending=self.case.ok('own.x.production',connection_id=A,action='start',text='Independent fixture')
        self.assertEqual((pending['state'],pending['post_attempt_id']),('ORIGINAL_REQUEST_PENDING',original_key))
        self.assertEqual(self.ui('ATTEMPT_LOCAL_STATUS',connection_id=A,kind='post',attempt_id=original_key)['state'],
                         'RESULT_UNKNOWN')
        self.assertEqual(path.read_bytes(),raw)
        self.assertEqual([c[:2] for c in self.case.opener.calls].count(('POST','/2/tweets')),1)

    def test_billing_credential_challenge_does_not_follow_a_payer_change(self):
        class Keychain(fixture.Keychain):
            def without_user_interaction(self):
                return nullcontext()

        class Crypto:
            def begin(self,purpose):
                self.purpose=purpose
                return {'intent':'12345678-1234-1234-1234-123456789abc'}

            def decrypt(self,_challenge,_envelope):
                return self.purpose,Secret('synthetic-App-Bearer')

            def close(self):
                pass

        app_keychain=Keychain()
        self.x.app_access.keychain_factory=lambda:app_keychain
        self.x.app_access.crypto_factory=Crypto
        first=self.register()
        second=self.register('fixture-client-b','Payer B',False)
        target={'payer_route':first}
        self.assertEqual(self.ui('APP_BEARER_STATUS',**target)['state'],'NOT_CONFIGURED')
        challenge=self.ui('APP_BEARER_BEGIN',**target)
        save=target|{'intent':challenge['challenge']['intent'],'envelope':'a.b.c.d.e'}
        self.ui('PAYER_ACTIVATE',payer='Payer B',expected_payer='Payer A',expected_route_id=second,confirm=True)
        self.error('X_APP_BINDING_CHANGED','APP_BEARER_SAVE',**save)
        self.assertEqual(app_keychain.values,{})
        self.assertEqual(self.ui('APP_BEARER_CANCEL',**target,intent=save['intent'])['state'],'CANCELLED')
        self.ui('PAYER_ACTIVATE',payer='Payer A',expected_payer='Payer B',expected_route_id=first,confirm=True)
        self.ui('APP_BEARER_BEGIN',**target)
        self.assertEqual(self.ui('APP_BEARER_SAVE',**save)['state'],'CONFIGURED_UNVERIFIED')
        self.assertEqual(self.ui('APP_BEARER_STATUS',**target)['state'],'CONFIGURED_UNVERIFIED')
        self.assertEqual(len(app_keychain.values),1)
        self.assertEqual(self.case.opener.calls,[])

    def test_invalid_user_authorization_reply_diagnoses_without_replacing_grant(self):
        self.register()
        metadata=self.x.root/'connection.json'
        registry=self.x._load()
        row=registry['connections'][A]
        row['scope'].append('like.read')
        self.x._save(registry)
        before=metadata.read_bytes()
        keychain=self.case.keychain
        original=keychain.load(row['credential_scope'])
        complete=' '.join(row['scope']).replace('media.write','media')
        token=TOKEN|{'scope':complete,'access_token':'private-fixture-access',
                     'refresh_token':'private-fixture-refresh'}
        cases=(
            ({'scope':complete.replace(' media','')},'SCOPES_MISSING',['media'],'缺少必需权限'),
            ({'scope':complete.replace(' tweet.write','')},'SCOPES_MISSING',['tweet.write'],'缺少必需权限'),
            ({'scope':complete.replace(' like.read','')},'SCOPES_MISSING',['like.read'],'缺少必需权限'),
            ({'scope':complete+' private-fixture-scope'},'SCOPES_UNEXPECTED',[],'返回权限与请求不一致'),
            ({'scope':[complete]},'TOKEN_FORMAT_INVALID',[],'令牌格式异常'),
            ({'token_type':'private-fixture-token-type'},'TOKEN_FORMAT_INVALID',[],'令牌格式异常'),
            ({'access_token':111},'TOKEN_FORMAT_INVALID',[],'令牌格式异常'),
            ({'refresh_token':''},'OFFLINE_TOKEN_MISSING',[],'缺少续期令牌'),
            ({'expires_in':False},'TOKEN_FORMAT_INVALID',[],'令牌格式异常'),
        )
        for index,(override,kind,missing,message) in enumerate(cases,1):
            with self.subTest(index=index):
                started=self.start(str(index),self.a)
                fields=parse_qs(urlsplit(started['authorization_url']).query)
                self.assertEqual(fields['scope'],[complete])
                self.case.opener.queue('POST','/2/oauth2/token',token|override)
                _,owned,unowned=self.callback(started)
                finished=self.start(str(index),self.a,resume=True)
                self.assertEqual(finished['state'],'FAILED')
                expected={'stage':'TOKEN_VALIDATION','kind':kind}
                if missing:
                    expected['missing_scopes']=missing
                self.assertEqual(finished['result']['diagnostic'],expected)
                self.assertIn(message,owned)
                self.assertNotIn(message,unowned)
                self.assertNotIn('private-fixture',str(finished)+owned+unowned)
                self.assertEqual(metadata.read_bytes(),before)
                self.assertIs(keychain.load(row['credential_scope']),original)
        self.assertEqual([c[:2] for c in self.case.opener.calls],[('POST','/2/oauth2/token')]*len(cases))

    def test_existing_phone_request_can_be_cancelled_or_completed_without_restarting(self):
        relay,qr=self.phone()
        target=self.b
        route=self.register()
        self.x.phone_bindings.begin(route,'a'*32,True,**target,switch_application=True,current_app_only=True)
        start=self.start(target=target,resume=True)
        self.assertEqual(start['transport'],'phone')
        scan=self.wait('a',target,'AWAITING_AUTHORIZATION')
        self.assertTrue(scan['qr_image'].startswith('data:image/png;base64,'))
        self.assertEqual(qr,['/i/oauth2/authorize'])
        self.error('X_AUTHORIZATION_SESSION_MISMATCH',**self.args(target=self.a,resume=True))
        self.error('X_PHONE_AUTHORIZATION_IN_PROGRESS',**self.args('c'))
        self.assertEqual(self.ui('USER_AUTHORIZE_CANCEL',request_id='a'*32)['state'],'CANCELLED')
        self.assertEqual(self.wait('a',target,'CANCELLED')['state'],'CANCELLED')
        self.assertEqual(self.case.opener.calls,[])
        self.x.phone_bindings.begin(route,'b'*32,True,**target,switch_application=True,current_app_only=True)
        self.wait('b',target,'AWAITING_AUTHORIZATION')
        self.refresh_token({'id':'456','name':'Fixture B','username':'fixture_b'},
                           token=TOKEN|{'scope':' '.join(SCOPES).replace('media.write','media')})
        relay.approve.set()
        success=self.wait('b',target,'BOUND')
        self.assertEqual(success['receipt']['connection_id'],B)
        self.assertEqual(self.x._connection(B)['payer_route'],route)
        self.assertEqual(relay.calls.count('start'),2)
        self.assertEqual(relay.calls.count('claim'),1)
        self.assertEqual([call[:2] for call in self.case.opener.calls],
                         [('POST','/2/oauth2/token'),('GET','/2/users/me')])

    def test_relay_wrong_identity_and_missing_unique_app(self):
        relay,_=self.phone()
        route=self.register()
        before=(self.x.root/'connection.json').read_bytes()
        self.x.phone_bindings.begin(route,'a'*32,True,**self.a,current_app_only=True)
        self.wait('a',self.a,'AWAITING_AUTHORIZATION')
        self.refresh_token({'id':'456','name':'Fixture B','username':'fixture_b'})
        relay.approve.set()
        self.assertEqual(self.wait('a',self.a,'FAILED')['error'],'X_AUTHORIZATION_ACCOUNT_MISMATCH')
        self.assertEqual((self.x.root/'connection.json').read_bytes(),before)
        self.register('fixture-client-b','Payer A',False)
        self.error('X_DESKTOP_APP_AMBIGUOUS',**self.args('b',self.a))
        self.assertEqual(relay.calls.count('claim'),1)

    def pilot(self, qr=None):
        route=self.register()
        self.enterContext(patch('wce.x_phone_binding.PILOT_ROUTE',route))
        relay=RelayFixture(production=True)
        self.x._phone_bindings=PhoneBindings(self.x,relay,qr=qr or (lambda _: 'data:image/png;base64,iVBORw0KGgo='),
                                            poll_seconds=.015)
        return relay

    def test_ready_pilot_add_and_rebind_use_desktop_and_do_not_start_phone(self):
        relay=self.pilot()
        self.assertEqual(self.ui('PHONE_APPS')['state'],'RELAY_NOT_ENABLED')
        self.assertEqual(relay.calls,[])
        for key,target in (('a',None),('b',self.a)):
            desktop=self.start(key,target)
            self.assertEqual((desktop['transport'],desktop['state']),('desktop','AWAITING_AUTHORIZATION'))
            self.assertEqual(parse_qs(urlsplit(desktop['authorization_url']).query)['client_id'],['fixture-client-a'])
            self.assertEqual(self.start(key,target,resume=True),desktop)
            self.assertNotIn('qr_image',desktop)
            self.assertFalse(self.x.phone_bindings.path(key*32).exists())
            self.assertEqual(self.ui('USER_AUTHORIZE_CANCEL',request_id=key*32)['state'],'CANCELLED')
        self.assertEqual(relay.calls,[])
        self.assertEqual(self.case.opener.calls,[])

    def test_legacy_phone_cannot_start_even_with_relay_ready(self):
        relay,_=self.phone()
        route=self.register()
        self.error('X_PHONE_RELAY_NOT_READY','PHONE_START',route_id=route,**self.args())
        self.assertEqual(relay.calls,[])
        self.assertFalse(self.x.phone_bindings.path('a'*32).exists())

    def test_other_explicit_app_never_calls_official_pilot(self):
        relay=self.pilot()
        self.register('fixture-client-b','Payer B',expected='Payer A')
        first=self.start(target=self.b)
        self.assertEqual(first['transport'],'desktop')
        self.assertEqual(parse_qs(urlsplit(first['authorization_url']).query)['client_id'],['fixture-client-b'])
        self.assertEqual(relay.calls,[])
