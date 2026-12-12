"""Exercise the installed normal MCP router and real XHTTP with only an isolated opener."""
from contextlib import closing
from datetime import datetime, timezone
from email.message import Message
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit

from wce.contracts import Secret, WCEError
from wce.own_connection_policy import atomic_write
from wce.own_connection_tools import ConnectionRouter
from wce.own_plugin import PersonalStdioServer
from wce.x_api import SCOPES, XHTTP
from wce.x_platform import XPlatform, fingerprint
from wce.x_spending import BLOCKED, DISABLED

NOW = datetime(2026, 12, 3, 2, tzinfo=timezone.utc).timestamp()
A, B = 'x-123', 'x-456'
PROFILE = {'id':'123','username':'fixture_a','name':'Fixture A'}


class Keychain:
    def __init__(self):
        self.values = {}
    def put(self, scope, token):
        self.values[scope] = token
    def load(self, scope):
        return self.values.get(scope)


class Opener:
    def __init__(self):
        self.pending, self.calls = [], []
    def queue(self, verb, path, reply, status=200, headers=None):
        self.pending.append((verb,path,reply,status,headers))
    def open(self, request, timeout):
        url = urlsplit(request.full_url)
        assert url.netloc == 'api.x.com'
        verb = request.get_method()
        query = parse_qs(url.query)
        owner = request.get_header('Authorization')
        assert owner in (None,*('Bearer fixture-'+prefix+uid for prefix in ('','shared-') for uid in ('123','456','789')))
        self.calls.append((verb,url.path,query,owner))
        if not self.pending:
            raise AssertionError(f'Unexpected X request: {verb} {url.path}')
        expected_verb,path,reply,status,headers = self.pending.pop(0)
        assert (verb,url.path) == (expected_verb,path)
        if isinstance(reply, Exception):
            raise reply
        file = BytesIO(reply if isinstance(reply, bytes) else json.dumps(reply).encode())
        if status != 200:
            raise HTTPError(request.full_url,status,'Fixture',headers or {},file)
        return file


class TestPublicationSpending(TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.api, self.opener, self.keychain = XHTTP(),Opener(),Keychain()
        self.api.opener = self.opener
        self.x = XPlatform(root=self.root/'x',api=self.api,keychain=self.keychain,clock=lambda:NOW)
        self.x._prepare()
        accounts = {}
        self.rev = {}
        for cid, application, name in ((A,'fixture-client-a','fixture_a'),(B,'fixture-client-b','fixture_b')):
            uid = cid[2:]
            scope = fingerprint(['x',application,uid])
            self.rev[cid] = fingerprint([cid,'binding'])
            accounts[cid] = {'connection_id':cid,'profile':{'id':uid,'name':name,'username':name},
                             'client_id':application,'application_name':name,'credential_scope':scope,
                             'scope':list(SCOPES),'expires_at':NOW+7200,'state':'BOUND',
                             'binding_revision':self.rev[cid]}
            self.keychain.put(scope,Secret(json.dumps({'access_token':'fixture-'+uid,'refresh_token':'fixture-refresh'})))
        atomic_write(self.x.root/'connection.json',{'schema':3,'connections':accounts,'retired':{},'client_id':''})
        self.image = self.root/'sample.png'
        self.image.write_bytes(b'\x89PNG\r\n\x1a\n'+bytes(1000))
        self.make_server()
        self.change(B,False)
    def make_server(self):
        router = ConnectionRouter(launcher=Path(__file__),registry=self.root/'connections.json')
        with patch('wce.x_protocol.XPlatform',return_value=self.x):
            self.server = PersonalStdioServer(router)
        self.server.dispatch({'jsonrpc':'2.0','id':1,'method':'initialize','params':{
            'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'synthetic','version':'1'}}})
        self.server.dispatch({'jsonrpc':'2.0','method':'notifications/initialized'})
    def call(self, name, **args):
        rpc = self.server.dispatch({'jsonrpc':'2.0','id':2,'method':'tools/call',
                                    'params':{'name':name,'arguments':args}})
        self.assertIn('result',rpc)
        return rpc['result']
    def ok(self, name, **args):
        result = self.call(name,**args)
        self.assertFalse(result['isError'],result)
        return result['structuredContent']
    def error(self,name,code,**args):
        result=self.call(name,**args)
        self.assertTrue(result['isError'],result)
        self.assertEqual(result['structuredContent']['error'],code)
    def ui(self,operation,**arguments):
        return self.ok('x.ui.action',operation=operation,arguments=arguments)
    def change(self,cid,enabled):
        known = self.ui('PUBLICATION_SPENDING',connection_id=cid,binding_revision=self.rev[cid])
        return self.ui('PUBLICATION_SPENDING_SAVE',connection_id=cid,binding_revision=self.rev[cid],
                       enabled=enabled,expected_enabled=known['enabled'],confirm=True)
    def local_receipt(self,cid,attempt,kind,content,value):
        path = self.x._attempt_path(cid,kind,attempt)
        atomic_write(path,{'attempt_id':attempt,'connection_id':cid,'kind':kind,'state':'SUCCEEDED',
                          'created_at':NOW-50000,'input':content,'result':value,
                          'application_scope':self.x._connection(cid)['credential_scope']},maximum=None)
    def queue_post(self,text,media=False,outcome=200,*,chunked=False,pid='90001'):
        if media:
            k='3_888'
            endpoint='/2/media/upload/initialize' if chunked else '/2/media/upload'
            self.opener.queue('POST',endpoint,{'data':{'id':'888','media_key':k,'expires_after_secs':900}})
            if chunked:
                self.opener.queue('POST','/2/media/upload/888/append',{})
                self.opener.queue('POST','/2/media/upload/888/finalize',{'data':{'id':'888'}})
        self.opener.queue('POST','/2/tweets',{'data':{'id':pid}},outcome)
        if outcome==200:
            data=PROFILE|{'id':pid,'author_id':'123','text':text,'created_at':'2026-12-03T01:59:42Z',
                          'public_metrics':{'like_count':0}}
            body={'data':data}
            if media:
                data['attachments']={'media_keys':[k]}
                body['includes']={'media':[{'media_key':k,'type':'photo','url':'https://pbs.twimg.com/media/fixture.jpg'}]}
            self.opener.queue('GET','/2/tweets/'+pid,body)
    def test_nonpublication_routes_block_both_accounts_with_no_dispatched_request(self):
        for cid in (A,B):
            old_search={'connection_id':cid,'discovery_type':'topics','query':'from:fixture_a is:reply','max_results':100,
                        'end_time':'2026-12-03T01:00:00Z'}
            for page in range(10):
                self.error('x.posts.search',BLOCKED,**(old_search|({'next_token':'p'+str(page)} if page else {})))
            for page in range(150):
                self.error('x.operations.read',BLOCKED,connection_id=cid,operation='home_timeline',
                           max_results=5,pagination_token='p'+str(page))
            self.error('x.posts.list',BLOCKED,connection_id=cid)
            self.error('x.profile.read',BLOCKED,connection_id=cid)
            self.error('x.posts.read',BLOCKED,connection_id=cid,post_id='900')
            self.error('x.posts.context',BLOCKED,connection_id=cid,post_id='900')
            self.error('x.users.lookup',BLOCKED,connection_id=cid,username='fixture_a')
            self.error('x.posts.reply',BLOCKED,connection_id=cid,attempt_id='reply',parent_id='900',text='Unrelated')
            self.error('x.connections.list',BLOCKED,recovery={'tool':'x.posts.search','arguments':old_search})
            self.error('x.ui.action',BLOCKED,operation='CAPABILITY_READ',arguments={
              'binding_revision':self.rev[cid],'read':{'connection_id':cid,'operation':'home_timeline'}})
            cap=self.ui('CAPABILITY_EVIDENCE',connection_id=cid,binding_revision=self.rev[cid],verify_profile=True)
            self.assertEqual(cap['profile_probe'],{'state':BLOCKED,'dispatched':False})
            self.error('x.media.upload',BLOCKED,connection_id=cid,attempt_id='standalone-media',image_path=str(self.image))
            credits=self.ui('BILLING',connection_id=cid,binding_revision=self.rev[cid],
                            expected_application=self.x._connection(cid)['credential_scope'])
            self.assertEqual(credits.get('reason'),'X_CREDITS_FREE_UNVERIFIED')
        self.assertEqual(self.opener.calls,[])
    def test_desktop_add_uses_current_payer_and_resumes_one_loopback_flow(self):
        from http.server import ThreadingHTTPServer
        from functools import partial
        from wce.x_api import CALLBACK
        from wce.x_oauth import OAuthFlow
        self.x.flow_factory = partial(OAuthFlow, server_factory=lambda address, handler:
                                      ThreadingHTTPServer(('127.0.0.1', 0), handler))
        self.addCleanup(self.x.close)
        self.ui('PHONE_APP_SAVE',client_id='fixture-client-a',name='Payer A App',payer='Payer A',
                purpose='Desk A',confirm=True)
        self.ui('PHONE_APP_SAVE',client_id='fixture-client-b',name='Payer B App',payer='Payer B',
                purpose='Desk B',confirm=True)
        before = self.x._load()
        args = {'request_id':'a'*32,'consent':True}
        started = self.ui('DESKTOP_ADD',**args)
        self.assertEqual(started['state'],'AWAITING_AUTHORIZATION')
        url = urlsplit(started['authorization_url'])
        self.assertEqual((url.scheme,url.netloc,url.path),('https','x.com','/i/oauth2/authorize'))
        query = parse_qs(url.query)
        self.assertEqual(query['client_id'],['fixture-client-a'])
        self.assertEqual(query['redirect_uri'],[CALLBACK])
        self.assertEqual(query['code_challenge_method'],['S256'])
        self.assertEqual(self.ui('DESKTOP_ADD',**args),started)
        self.assertEqual(self.ui('DESKTOP_ADD',resume=True,**args),started)
        self.error('x.ui.action','X_DESKTOP_SESSION_UNAVAILABLE',operation='DESKTOP_ADD',
                   arguments=args|{'request_id':'b'*32,'resume':True})
        self.error('x.ui.action','X_AUTHORIZATION_IN_PROGRESS',operation='DESKTOP_ADD',
                   arguments=args|{'request_id':'b'*32})
        self.assertEqual(self.opener.calls,[])
        self.assertEqual(self.x._load(),before)
        self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-123','refresh_token':'fixture-refresh',
                          'token_type':'bearer','expires_in':7200,'scope':' '.join(SCOPES)})
        self.opener.queue('GET','/2/users/me',{'data':{'id':'789','username':'fixture_new','name':'New fixture'}})
        self.assertTrue(self.x.flow.consume({'state':query['state'],'code':['synthetic-approval']}))
        self.assertFalse(self.x.flow.consume({'state':query['state'],'code':['synthetic-approval']}))
        result = self.ui('DESKTOP_ADD',resume=True,**args)
        self.assertEqual((result['state'],result['result']['connection_id']),('BOUND','x-789'))
        connected = self.x._load()['connections']
        self.assertEqual(connected[A],before['connections'][A])
        self.assertEqual(connected[B],before['connections'][B])
        self.assertEqual(connected['x-789']['payer_route'],fingerprint(['x-phone-app','fixture-client-a']))
        self.assertFalse(self.x._spending_view(connected['x-789'])['enabled'])
        self.assertEqual([(call[0],call[1]) for call in self.opener.calls],
                         [('POST','/2/oauth2/token'),('GET','/2/users/me')])

    def assigned_desktop(self, cid, request_id):
        from functools import partial
        from http.server import ThreadingHTTPServer
        from wce.x_oauth import OAuthFlow
        self.x.flow_factory = partial(OAuthFlow, server_factory=lambda address, handler:
                                      ThreadingHTTPServer(('127.0.0.1',0),handler))
        target=self.ui('DESKTOP_PAYER_TARGET',connection_id=cid,binding_revision=self.rev[cid])
        args={key:target[key] for key in ('connection_id','binding_revision','route_id')}
        args.update(request_id=request_id,consent=True)
        started=self.ui('DESKTOP_ADD',**args)
        return target,args,started

    def assigned_callback(self, started, **query):
        from http.client import HTTPConnection
        from wce.x_api import CALLBACK
        parsed=urlsplit(started['authorization_url'])
        fields=parse_qs(parsed.query)
        self.assertEqual((parsed.scheme,parsed.netloc,parsed.path),('https','x.com','/i/oauth2/authorize'))
        self.assertEqual(fields['redirect_uri'],[CALLBACK])
        self.assertEqual(fields['code_challenge_method'],['S256'])
        with closing(HTTPConnection('127.0.0.1',self.x.flow.server.server_port,timeout=2)) as http:
            http.request('GET','/x/callback?'+urlencode({'state':fields['state'][0],**query}),
                         headers={'Host':'127.0.0.1:62197'})
            reply=http.getresponse()
            self.assertEqual(reply.status,303)
            reply.read()
        return parse_qs(parsed.query)['client_id'][0]

    def queue_assigned_identity(self, uid):
        self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-shared-'+uid,
            'refresh_token':'fixture-refresh','token_type':'bearer','expires_in':7200,'scope':' '.join(SCOPES)})
        self.opener.queue('GET','/2/users/me',{'data':{'id':uid,'username':'fixture_'+uid,'name':'Fixture '+uid}})

    def test_desktop_moves_three_existing_accounts_to_one_app_without_replaying_old_work(self):
        self.addCleanup(self.x.close)
        original=self.x._load()
        C='x-789'
        third=original['connections'][A]|{'connection_id':C,'client_id':'fixture-client-c',
            'application_name':'Original C','profile':{'id':'789','name':'Fixture C','username':'fixture_c'},
            'credential_scope':fingerprint(['x','fixture-client-c','789']),
            'binding_revision':fingerprint([C,'binding'])}
        original['connections'][C]=third
        self.rev[C]=third['binding_revision']
        self.x._save(original)
        self.keychain.put(third['credential_scope'],Secret(json.dumps({'access_token':'fixture-789','refresh_token':'fixture-refresh'})))
        target_app='fixture-shared-app'
        self.ui('PHONE_APP_SAVE',client_id=target_app,name='Shared Native App',payer='Selected payer',
                purpose='Original workbench',confirm=True)
        self.ui('PAYER_ACTIVATE',payer='Selected payer',confirm=True)
        for idx,cid in enumerate((A,B,C),1):
            uid=cid[2:]
            before=self.x._load()['connections'][cid]
            posted='older-success-'+uid
            self.local_receipt(cid,posted,'post',{'text':'Previous post'}, {'post_id':'910'+uid})
            saved=self.x._attempt_path(cid,'post',posted)
            old_bytes=saved.read_bytes()
            unknown='older-unknown-'+uid
            self.local_receipt(cid,unknown,'post',{'text':'Previous unknown'}, {})
            old_path=self.x._attempt_path(cid,'post',unknown)
            old_receipt=json.loads(old_path.read_bytes())|{'state':'RESULT_UNKNOWN'}
            atomic_write(old_path,old_receipt)
            unknown_bytes=old_path.read_bytes()
            draft='older-draft-'+uid
            draft_path=self.x.root/('production-original-post-'+fingerprint(draft)+'.json')
            draft_intent={'connection_id':cid,'binding_revision':self.rev[cid],'media_keys':[],
                           'fingerprint':fingerprint(['Unsubmitted original draft',[]])}
            atomic_write(draft_path,draft_intent)
            draft_bytes=draft_path.read_bytes()
            target,args,started=self.assigned_desktop(cid,str(idx)*32)
            self.assertTrue(target['switch_application'])
            self.assertEqual(target['payer'],'Selected payer')
            self.queue_assigned_identity(uid)
            self.assertEqual(self.assigned_callback(started,code='fixture-grant'),target_app)
            result=self.ui('READ',authorization_handle=started['authorization_handle'])['authorization']
            self.assertEqual((result['state'],result['result']['connection_id']),('BOUND',cid))
            after=self.x._load()
            live=after['connections'][cid]
            self.assertEqual((live['client_id'],live['payer_route']),(target_app,target['route_id']))
            self.assertEqual(after['retired'][cid][before['credential_scope']],before)
            self.assertIsNotNone(self.keychain.load(before['credential_scope']))
            self.assertNotEqual(self.rev[cid],live['binding_revision'])
            self.rev[cid]=live['binding_revision']
            self.assertFalse(self.x._spending_view(live)['enabled'])
            for key,expected in ((posted,'SUCCEEDED'),(unknown,'RESULT_UNKNOWN')):
                read=self.ok('own.x.production',connection_id=cid,action='status',post_attempt_id=key)
                self.assertEqual(read['state'],expected)
            result=self.ok('own.x.production',connection_id=cid,action='start',text='New work '+uid)
            self.assertEqual(result['error'],DISABLED)
            self.change(cid,True)
            result=self.ok('own.x.production',connection_id=cid,action='publish',post_attempt_id=draft,
                           text='Unsubmitted original draft',prior_submission='NOT_SUBMITTED')
            self.assertEqual(result['error'],'X_BINDING_CHANGED')
            result=self.ok('own.x.production',connection_id=cid,action='verify',post_attempt_id=posted)
            self.assertEqual(result['error'],'X_ORIGINAL_APPLICATION_UNAVAILABLE')
            result=self.ok('own.x.production',connection_id=cid,action='publish',post_attempt_id=unknown,
                           text='Previous unknown',prior_submission='UNKNOWN')
            self.assertEqual(result['state'],'RESULT_UNKNOWN')
            self.assertEqual(saved.read_bytes(),old_bytes)
            self.assertEqual(old_path.read_bytes(),unknown_bytes)
            self.assertEqual(draft_path.read_bytes(),draft_bytes)
            start=len(self.opener.calls)
            text='New work '+uid
            post_id='920'+uid
            self.opener.queue('POST','/2/tweets',{'data':{'id':post_id}})
            self.opener.queue('GET','/2/tweets/'+post_id,{'data':{'id':post_id,'author_id':uid,'text':text,
                              'created_at':'2026-12-03T01:59:42Z'}})
            new=self.ok('own.x.production',connection_id=cid,action='start',text=text)
            self.assertEqual(new['state'],'MATCHED')
            receipt=self.x._receipt(cid,'post',new['post_attempt_id'])[1]
            self.assertEqual(receipt['payer_route'],target['route_id'])
            self.assertEqual(receipt['application_scope'],live['credential_scope'])
            self.assertEqual([row[3] for row in self.opener.calls[start:]],['Bearer fixture-shared-'+uid]*2)
        self.assertEqual([row[:2] for row in self.opener.calls],
             [('POST','/2/oauth2/token'),('GET','/2/users/me'),('POST','/2/tweets'),('GET','/2/tweets/920123'),
              ('POST','/2/oauth2/token'),('GET','/2/users/me'),('POST','/2/tweets'),('GET','/2/tweets/920456'),
              ('POST','/2/oauth2/token'),('GET','/2/users/me'),('POST','/2/tweets'),('GET','/2/tweets/920789')])

    def test_desktop_assigned_preserves_same_app_and_rejects_conflicting_callbacks(self):
        self.addCleanup(self.x.close)
        self.ui('PHONE_APP_SAVE',client_id='fixture-client-a',name='Original A',payer='Current payer',purpose='Same App',confirm=True)
        self.ui('PHONE_APP_SAVE',client_id='fixture-different-app',name='Different',payer='Other payer',purpose='Other App',confirm=True)
        original=self.x._load()
        app,args,started=self.assigned_desktop(A,'a'*32)
        self.assertFalse(app['switch_application'])
        self.error('x.ui.action','X_AUTHORIZATION_SESSION_MISMATCH',operation='DESKTOP_ADD',
                   arguments=args|{'connection_id':B})
        self.queue_assigned_identity('456')
        self.assigned_callback(started,code='wrong-user')
        failed=self.ui('READ',authorization_handle=started['authorization_handle'])['authorization']
        self.assertEqual(failed['result']['error'],'X_AUTHORIZATION_ACCOUNT_MISMATCH')
        self.assertEqual(self.x._load(),original)
        _,_,started=self.assigned_desktop(A,'b'*32)
        self.assigned_callback(started,error='access_denied')
        self.assertEqual(self.ui('READ',authorization_handle=started['authorization_handle'])['authorization']['state'],'DENIED')
        self.assertEqual(self.x._load(),original)
        _,_,started=self.assigned_desktop(A,'c'*32)
        self.ui('PAYER_ACTIVATE',payer='Other payer',expected_payer='Current payer',confirm=True)
        self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-shared-123',
                          'refresh_token':'fixture-refresh','scope':' '.join(SCOPES),'token_type':'bearer','expires_in':7200})
        self.assigned_callback(started,code='changed-payer')
        failed=self.ui('READ',authorization_handle=started['authorization_handle'])['authorization']
        self.assertEqual(failed['result']['error'],'X_PAYER_SELECTION_CHANGED')
        self.assertEqual(self.x._load(),original)
        self.ui('PAYER_ACTIVATE',payer='Current payer',expected_payer='Other payer',confirm=True)
        _,_,started=self.assigned_desktop(A,'d'*32)
        self.queue_assigned_identity('123')
        revision=fingerprint([A,'concurrent-change'])
        original_profile=self.api.profile
        def change_while_checking(*args,**kwargs):
            result=original_profile(*args,**kwargs)
            saved=self.x._load()
            saved['connections'][A]['binding_revision']=revision
            self.x._save(saved)
            return result
        with patch.object(self.api,'profile',side_effect=change_while_checking):
            self.assigned_callback(started,code='racing-binding')
        failed=self.ui('READ',authorization_handle=started['authorization_handle'])['authorization']
        self.assertEqual(failed['result']['error'],'X_BINDING_CHANGED')
        self.assertEqual(self.x._load()['connections'][A],original['connections'][A]|{'binding_revision':revision})
        self.rev[A]=revision
        _,_,started=self.assigned_desktop(A,'e'*32)
        self.queue_assigned_identity('123')
        self.assigned_callback(started,code='same-app')
        self.assertEqual(self.ui('READ',authorization_handle=started['authorization_handle'])['authorization']['state'],'BOUND')
        row=self.x._load()['connections'][A]
        self.assertEqual(row['binding_revision'],self.rev[A])
        self.assertTrue(self.x._spending_view(row)['enabled'])

    def test_desktop_callback_diagnostics_distinguish_exchange_and_identity_failures(self):
        self.addCleanup(self.x.close)
        self.ui('PHONE_APP_SAVE',client_id='fixture-shared-app',name='Shared App',payer='Payer',purpose='Fixture',confirm=True)
        original=self.x._load()
        _,_,started=self.assigned_desktop(A,'a'*32)
        self.opener.queue('POST','/2/oauth2/token',OSError('synthetic exchange link lost'))
        self.assigned_callback(started,code='exchange')
        self.assertEqual(self.ui('READ',authorization_handle=started['authorization_handle'])['authorization'],
             {'state':'FAILED','result':{'error':'X_RESPONSE_UNKNOWN',
                                        'diagnostic':{'stage':'TOKEN_EXCHANGE','kind':'TRANSPORT_ERROR'}}})
        _,_,started=self.assigned_desktop(A,'b'*32)
        self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-shared-123',
                          'refresh_token':'fixture-refresh','scope':' '.join(SCOPES),'token_type':'bearer','expires_in':7200})
        self.opener.queue('GET','/2/users/me',{},503)
        self.assigned_callback(started,code='identity')
        self.assertEqual(self.ui('READ',authorization_handle=started['authorization_handle'])['authorization'],
             {'state':'FAILED','result':{'error':'X_HTTP_503',
                                        'diagnostic':{'stage':'IDENTITY_READ','kind':'HTTP_ERROR','http_status':503}}})
        self.assertEqual(self.x._load(),original)

    def test_same_app_reauthorization_accepts_both_media_scope_names(self):
        self.addCleanup(self.x.close)
        self.ui('PHONE_APP_SAVE',client_id='fixture-client-a',name='Original App',payer='Payer',
                purpose='Fixture',confirm=True)
        original=self.x._load()
        for index, media in enumerate(('media','media.write','media media.write')):
            with self.subTest(media=media):
                _,args,started=self.assigned_desktop(A,str(index+1)*32)
                expected_scope=' '.join(SCOPES).replace('media.write','media')
                token={'access_token':'fixture-123','refresh_token':'fixture-refreshed-'+str(index),
                       'token_type':'bearer','expires_in':7300+index,
                       'scope':' '.join(SCOPES).replace('media.write',media)}
                self.opener.queue('POST','/2/oauth2/token',token)
                self.opener.queue('GET','/2/users/me',{'data':PROFILE})
                self.assigned_callback(started,code='synthetic-approval')
                status=self.ui('DESKTOP_ADD',resume=True,**args)
                self.assertEqual(status['state'],'BOUND',status)
                fields=parse_qs(urlsplit(started['authorization_url']).query)
                self.assertEqual(fields['scope'],[expected_scope])
                self.x.flow.close()
                reopened=XPlatform(root=self.x.root,api=self.api,keychain=self.keychain,clock=lambda:NOW)
                row=reopened._load()['connections'][A]
                self.assertEqual(row['scope'],original['connections'][A]['scope'])
                self.assertEqual(row['binding_revision'],self.rev[A])
                self.assertEqual(row['expires_at'],NOW+7300+index)
                self.assertEqual(reopened._load()['connections'][B],original['connections'][B])
                self.assertEqual(json.loads(self.keychain.load(row['credential_scope']).reveal_for_adapter())['refresh_token'],
                                 token['refresh_token'])
        self.assertEqual([c[:2] for c in self.opener.calls],
                         [('POST','/2/oauth2/token'),('GET','/2/users/me')]*3)
        self.queue_post('After reauthorization',media=True)
        post=self.ok('own.x.production',connection_id=A,action='start',text='After reauthorization',
                     media=[{'path':str(self.image)}])
        self.assertEqual((post['state'],post['uploads'][0]['state']),('MATCHED','SUCCEEDED'))

    def test_expired_legacy_grant_accepts_media_in_refresh_without_rewriting_scope(self):
        state=self.x._load()
        original=state['connections'][A]
        original['expires_at']=NOW-1
        self.x._save(state)
        self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-123','expires_in':7200,
                          'token_type':'bearer','scope':' '.join(SCOPES).replace('media.write','media')})
        self.queue_post('After refresh',media=True)
        result=self.ok('own.x.production',connection_id=A,action='start',text='After refresh',
                       media=[{'path':str(self.image)}])
        self.assertEqual(result['state'],'MATCHED')
        observed=self.x._load()['connections'][A]
        self.assertEqual(observed,original|{'expires_at':NOW+7200})
        self.assertEqual([call[:2] for call in self.opener.calls],
                         [('POST','/2/oauth2/token'),('POST','/2/media/upload'),
                          ('POST','/2/tweets'),('GET','/2/tweets/90001')])

    def test_desktop_add_checks_payer_again_before_identity_read(self):
        from http.server import ThreadingHTTPServer
        from functools import partial
        from wce.x_oauth import OAuthFlow
        self.x.flow_factory = partial(OAuthFlow, server_factory=lambda address, handler:
                                      ThreadingHTTPServer(('127.0.0.1', 0), handler))
        self.addCleanup(self.x.close)
        self.ui('PHONE_APP_SAVE',client_id='fixture-client-a',name='First App',payer='Payer A',
                purpose='Desk A',confirm=True)
        self.ui('PHONE_APP_SAVE',client_id='fixture-client-b',name='Second App',payer='Payer B',
                purpose='Desk B',confirm=True)
        args = {'request_id':'a'*32,'consent':True}
        started = self.ui('DESKTOP_ADD',**args)
        self.ui('PAYER_ACTIVATE',payer='Payer B',expected_payer='Payer A',confirm=True)
        query = parse_qs(urlsplit(started['authorization_url']).query)
        self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-123','refresh_token':'fixture-refresh',
                          'token_type':'bearer','expires_in':7200,'scope':' '.join(SCOPES)})
        self.assertTrue(self.x.flow.consume({'state':query['state'],'code':['synthetic-approval']}))
        result = self.ui('DESKTOP_ADD',resume=True,**args)
        self.assertEqual(result,{'state':'FAILED','result':{'error':'X_PAYER_SELECTION_CHANGED'}})
        self.assertEqual([(call[0],call[1]) for call in self.opener.calls],[('POST','/2/oauth2/token')])

    def test_desktop_add_rejects_unresolved_application_configuration_without_wire(self):
        args = {'request_id':'a'*32,'consent':True}
        self.error('x.ui.action','X_DESKTOP_APP_REQUIRED',operation='DESKTOP_ADD',arguments=args)
        self.ui('PHONE_APP_SAVE',client_id='fixture-client-a',name='Payer A App',payer='Payer A',
                purpose='Desk A',confirm=True)
        self.ui('APP_DRAFT_SAVE',client_id='fixture-client-other',application_name='Other draft')
        self.error('x.ui.action','X_DESKTOP_APP_DRAFT_CONFLICT',operation='DESKTOP_ADD',arguments=args)
        self.ui('PHONE_APP_SAVE',client_id='fixture-client-b',name='Second App',payer='Payer A',
                purpose='Desk B',confirm=True)
        self.error('x.ui.action','X_DESKTOP_APP_AMBIGUOUS',operation='DESKTOP_ADD',arguments=args)
        self.ui('PHONE_APP_SAVE',client_id='fixture-client-c',name='Other App',payer='Payer B',
                purpose='Desk C',confirm=True)
        (self.x.root/'phone-current-payer.json').unlink()
        self.error('x.ui.action','X_PAYER_SELECTION_REQUIRED',operation='DESKTOP_ADD',arguments=args)
        self.assertEqual(self.opener.calls,[])
        self.assertIsNone(self.x.flow)

    def test_explicit_current_app_does_not_import_the_other_saved_draft_identity(self):
        from functools import partial
        from http.server import ThreadingHTTPServer
        from wce.x_oauth import OAuthFlow
        self.addCleanup(self.x.close)
        self.x.flow_factory = partial(OAuthFlow, server_factory=lambda address,handler:
                                      ThreadingHTTPServer(('127.0.0.1',0),handler))
        self.ui('APP_DRAFT_SAVE',client_id='fixture-old-draft-app',application_name='Old draft',expected_user_id='123')
        old=self.ui('APP_DRAFT_READ')
        route=self.ui('PHONE_APP_SAVE',client_id='fixture-shared-app',name='New App',payer='New payer',
                      purpose='Current operating app',confirm=True)
        args={'request_id':'a'*32,'consent':True}
        self.error('x.ui.action','X_DESKTOP_APP_DRAFT_CONFLICT',operation='DESKTOP_ADD',arguments=args)
        self.error('x.ui.action','X_PAYER_SELECTION_CHANGED',operation='PAYER_ACTIVATE',arguments={
            'payer':'New payer','confirm':True,'expected_route_id':'f'*64})
        self.ui('PAYER_ACTIVATE',payer='New payer',confirm=True,expected_route_id=route['route_id'])
        # The public .144 reader still accepts the original-format payer file.
        self.assertEqual(json.loads((self.x.root/'phone-current-payer.json').read_bytes()),{'payer':'New payer'})
        begun=self.ui('DESKTOP_ADD',**args)
        self.queue_assigned_identity('789')
        self.assertEqual(self.assigned_callback(begun,code='correct-new-user'),'fixture-shared-app')
        read=self.ui('DESKTOP_ADD',**args,resume=True)
        self.assertEqual((read['state'],read['result']['connection_id']),('BOUND','x-789'))
        self.assertEqual(self.ui('APP_DRAFT_READ'),old)
        self.ui('APP_DRAFT_SAVE',client_id='fixture-shared-app',application_name='Same App draft',expected_user_id='123')
        args['request_id']='b'*32
        begun=self.ui('DESKTOP_ADD',**args)
        self.queue_assigned_identity('789')
        self.assigned_callback(begun,code='wrong-for-same-app-draft')
        read=self.ui('DESKTOP_ADD',**args,resume=True)
        self.assertEqual(read['result']['error'],'X_AUTHORIZATION_ACCOUNT_MISMATCH')

    def test_restore_original_application_from_unknown_renewal(self):
        from http.server import ThreadingHTTPServer
        from functools import partial
        from wce.x_oauth import OAuthFlow
        self.x.flow_factory = partial(OAuthFlow, server_factory=lambda address, handler:
                                      ThreadingHTTPServer(('127.0.0.1',0), handler))
        for args in ({'client_id':'new-fixture','application_name':'New'},
                     {'expected_connection_id':B,'client_id':'different-fixture','application_name':'Other'}):
            self.error('x.ui.action','X_BINDING_IDENTITY_FREE_UNVERIFIED',operation='AUTHORIZE',arguments=args)
        self.error('x.ui.action','X_BINDING_IDENTITY_FREE_UNVERIFIED',operation='RELATIONS_AUTHORIZE',
                   arguments={'connection_id':B})
        self.assertEqual(self.opener.calls,[])
        for returned_id, final, state in [
                ('123','FAILED','REFRESH_UNKNOWN'),('456','BOUND','REFRESH_UNKNOWN'),
                ('456','BOUND','REFRESHING'),('456','BOUND','AUTHORIZATION_INVALID')]:
            value = self.x._load()
            value['connections'][B]['state'] = state
            atomic_write(self.x.root/'connection.json',value)
            original = self.x._load()['connections'][B]
            started = self.ui('AUTHORIZE',expected_connection_id=B)
            query = parse_qs(urlsplit(started['authorization_url']).query)
            self.assertEqual(query['client_id'],[original['client_id']])
            self.assertFalse(self.x.flow.consume({'state':['wrong-state'],'code':['fixture-code']}))
            self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-456','refresh_token':'fixture-refresh',
                              'token_type':'bearer','expires_in':7200,'scope':' '.join(SCOPES)})
            self.opener.queue('GET','/2/users/me',{'data':{'id':returned_id,'username':'fixture','name':'Fixture'}})
            self.assertTrue(self.x.flow.consume({'state':query['state'],'code':['fixture-code']}))
            snapshot = self.x.flow.snapshot()
            self.assertEqual(snapshot['state'],final,snapshot)
            if final=='FAILED':
                self.assertEqual(self.x._load()['connections'][B],original)
            else:
                restored=self.x._load()['connections'][B]
                self.assertEqual(restored['binding_revision'],original['binding_revision'])
                self.assertEqual(restored['credential_scope'],original['credential_scope'])
            self.x.flow.close()
        self.assertEqual([call[1] for call in self.opener.calls],['/2/oauth2/token','/2/users/me']*4)
        self.assertEqual(self.x._load()['connections'][B]['state'],'BOUND')
        self.error('x.posts.create',DISABLED,connection_id=B,attempt_id='restored-b',text='fixture')
        self.error('x.media.upload',BLOCKED,connection_id=B,attempt_id='media-b',image_path=str(self.image))
        self.assertEqual(len(self.opener.calls),8)

    def test_unsubmitted_original_media_after_oauth_and_unknown_does_not_repost(self):
        from functools import partial
        from http.server import ThreadingHTTPServer
        from base64 import b64decode
        from wce.x_oauth import OAuthFlow
        self.x.flow_factory = partial(OAuthFlow, server_factory=lambda addr, handler:
                                      ThreadingHTTPServer(('127.0.0.1',0),handler))
        gif = self.root/'original.gif'
        gif.write_bytes(b64decode('R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=='))
        for media in (gif,self.image):
            args = dict(connection_id=A,action='publish',post_attempt_id='original-post-'+media.suffix[1:],
                        upload_attempt_id='original-media-'+media.suffix[1:],text='Fixture '+media.suffix,
                        prior_submission='NOT_SUBMITTED',media=[{'path':str(media)}])
            value=self.x._load()
            value['connections'][A]['state']='REFRESH_UNKNOWN'
            atomic_write(self.x.root/'connection.json',value)
            before=len(self.opener.calls)
            blocked=self.ok('own.x.production',**args)
            self.assertEqual((blocked['state'],blocked['error'],blocked['uploads']),
                             ('NOT_SUBMITTED','X_REFRESH_RESULT_UNKNOWN',[]))
            self.assertEqual(len(self.opener.calls),before)
            auth=self.ui('AUTHORIZE',expected_connection_id=A)
            query=parse_qs(urlsplit(auth['authorization_url']).query)
            self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-123','refresh_token':'fixture-refresh',
                              'token_type':'bearer','expires_in':7200,'scope':' '.join(SCOPES)})
            self.opener.queue('GET','/2/users/me',{'data':PROFILE})
            self.x.flow.consume({'state':query['state'],'code':['fixture']})
            self.assertEqual(self.x.flow.snapshot()['state'],'BOUND')
            self.x.flow.close()
            self.queue_post(args['text'],media=True,chunked=media==gif)
            recovered=self.ok('own.x.production',**args)
            self.assertEqual(recovered['state'],'MATCHED',(recovered,self.opener.calls[before:]))
            uploads = (['/2/media/upload/initialize','/2/media/upload/888/append','/2/media/upload/888/finalize']
                       if media==gif else ['/2/media/upload'])
            self.assertEqual([r[1] for r in self.opener.calls[before:]],
                             ['/2/oauth2/token','/2/users/me',*uploads,'/2/tweets','/2/tweets/90001'])
        count=len(self.opener.calls)
        missing=self.ok('own.x.production',connection_id=A,action='publish',post_attempt_id='absent-unknown',
                        text='Fixture',prior_submission='UNKNOWN')
        self.assertEqual(missing['state'],'ORIGINAL_SUBMISSION_UNCONFIRMED')
        self.assertEqual(len(self.opener.calls),count)
        lost = dict(connection_id=A,action='publish',text='Lost acknowledgment',post_attempt_id='lost-ack',
                    prior_submission='NOT_SUBMITTED')
        self.opener.queue('POST','/2/tweets',OSError('synthetic lost acknowledgment'))
        self.assertEqual(self.ok('own.x.production',**lost)['state'],'RESULT_UNKNOWN')
        self.assertEqual(self.ok('own.x.production',**lost)['state'],'RESULT_UNKNOWN')
        self.assertEqual([r[1] for r in self.opener.calls[count:]],['/2/tweets'])

    def test_switch_persists_and_publication_and_original_verify_use_only_a(self):
        self.assertTrue(self.ui('PUBLICATION_SPENDING',connection_id=A,binding_revision=self.rev[A])['enabled'])
        disabled=self.ok('own.x.production',connection_id=B,action='start',text='Original topic')
        self.assertEqual(disabled['error'],DISABLED)
        self.error('x.posts.create',DISABLED,connection_id=B,attempt_id='b-post',text='Original topic')
        self.assertEqual(self.opener.calls,[])
        self.queue_post('Original topic',media=True)
        done=self.ok('own.x.production',connection_id=A,action='start',text='Original topic',
                     media=[{'path':str(self.image)}])
        self.assertEqual(done['state'],'MATCHED',done)
        self.assertEqual(len(self.opener.calls),3)

        self.assertTrue(all(r[3]=='Bearer fixture-123' for r in self.opener.calls))
        self.error('x.posts.create','X_ORIGINAL_ACCOUNT_MISMATCH',connection_id=B,
                   attempt_id=done['post_attempt_id'],text='Original topic')
        self.change(A,False)
        self.x=XPlatform(root=self.x.root,api=self.api,keychain=self.keychain,clock=lambda:NOW)
        self.make_server()
        stopped=self.ok('own.x.production',connection_id=A,action='verify',production_id=done['production_id'])
        self.assertEqual(stopped['error'],DISABLED)
        status=self.ok('own.x.production',connection_id=A,action='status',production_id=done['production_id'])
        self.assertEqual(status['state'],'SUCCEEDED')
        self.assertFalse(self.ui('PUBLICATION_SPENDING',connection_id=A,binding_revision=self.rev[A])['enabled'])
        self.assertEqual(len(self.opener.calls),3)
        self.change(B,True)
        self.assertTrue(self.ui('PUBLICATION_SPENDING',connection_id=B,binding_revision=self.rev[B])['enabled'])
        self.assertFalse(self.ui('PUBLICATION_SPENDING',connection_id=A,binding_revision=self.rev[A])['enabled'])

    def test_media_unknown_keeps_exact_original_and_admits_independent_draft(self):
        for parent in ('0.7.136','0.7.138','candidate'):
            with self.subTest(parent=parent):
                text='Original workshop '+parent
                self.image.write_bytes(b'\x89PNG\r\n\x1a\n'+parent.encode())
                args={'connection_id':A,'action':'start','text':text,'media':[{'path':str(self.image)}]}
                self.opener.queue('POST','/2/media/upload',TimeoutError())
                old=self.ok('own.x.production',**args)
                original=old['production_id']
                self.assertEqual((old['state'],old['stage'],old['post_submission']),
                                 ('RESULT_UNKNOWN','media','NOT_SUBMITTED'))
                self.assertEqual(old['uploads'][0]['recovery'],'NO_VERIFIABLE_MEDIA_ID')
                receipt=self.x._attempt_path(A,'upload',old['uploads'][0]['attempt_id'])
                original_bytes=receipt.read_bytes()
                if parent!='candidate':
                    from wce.own_account_metadata import read_metadata
                    path=self.x.root/('production-request-'+fingerprint(original)+'.json')
                    intent=read_metadata(path)
                    self.assertNotIn('reuse_uploads',intent)
                    atomic_write(path,intent)
                    atomic_write(self.x.root/('production-current-'+fingerprint(A)+'.json'),{'production_id':original})
                count=len(self.opener.calls)
                self.x=XPlatform(root=self.x.root,api=self.api,keychain=self.keychain,clock=lambda:NOW)
                self.make_server()
                for action in ('status','verify'):
                    checked=self.ok('own.x.production',connection_id=A,action=action,production_id=original)
                    self.assertEqual(checked['state'],'NOT_SUBMITTED')
                    self.assertEqual(checked['uploads'][0]['state'],'RESULT_UNKNOWN')
                self.assertEqual(self.ok('own.x.production',**args)['state'],'RESULT_UNKNOWN')
                self.assertEqual(self.ok('own.x.production',**(args|{'text':text+' copy'}))['state'],
                                 'ORIGINAL_REQUEST_PENDING')
                saved=self.ok('own.x.production',connection_id=A,action='publish',post_attempt_id='moved-'+parent.replace('.',''),
                              upload_attempt_id='moved-media-'+parent.replace('.',''),text=text,
                              media=args['media'],prior_submission='NOT_SUBMITTED')
                self.assertEqual(saved['error'],'X_ORIGINAL_MEDIA_RESULT_UNKNOWN')
                replacement=self.root/('new-'+parent+'.png')
                replacement.write_bytes(b'\x89PNG\r\n\x1a\n'+b'independent'+parent.encode())
                self.assertEqual(len(self.opener.calls),count)
                # A distinct authorized edition can use the same copy.
                self.queue_post(text,media=True)
                fresh=self.ok('own.x.production',**(args|{'media':[{'path':str(replacement)}]}))
                self.assertEqual(fresh['state'],'MATCHED',fresh)
                self.assertNotEqual(fresh['production_id'],original)
                self.assertEqual(len(self.opener.calls),count+3)
                self.assertEqual(receipt.read_bytes(),original_bytes)
                home=self.ui('HOME_LOCAL_POSTS',connection_id=A,binding_revision=self.rev[A])
                self.assertIn(old['post_attempt_id'],[row['attempt_id'] for row in home['attempts']])
                cross=self.ok('own.x.production',connection_id=B,action='status',production_id=original)
                self.assertEqual(cross['error'],'X_ORIGINAL_ACCOUNT_MISMATCH')
        self.change(B,True)
        self.opener.queue('POST','/2/media/upload',TimeoutError())
        other=self.ok('own.x.production',connection_id=B,action='start',text='Distinct account',
                      media=[{'path':str(self.image)}])
        self.assertEqual(other['state'],'RESULT_UNKNOWN')
        self.assertEqual(self.opener.calls[-1][3],'Bearer fixture-456')

    def test_concurrent_retries_and_unknown_post_keep_old_gate(self):
        from concurrent.futures import ThreadPoolExecutor
        from wce.x_production import execute
        args={'connection_id':A,'action':'start','text':'Concurrent workshop','media':[{'path':str(self.image)}]}
        self.opener.queue('POST','/2/media/upload',TimeoutError())
        with ThreadPoolExecutor(max_workers=2) as pool:
            rows=list(pool.map(lambda _:execute(self.x,self.x.schedules,**args),range(2)))
        self.assertEqual([row['state'] for row in rows],['RESULT_UNKNOWN']*2)
        self.assertEqual(rows[0]['production_id'],rows[1]['production_id'])
        self.assertEqual(len(self.opener.calls),1)
        self.opener.queue('POST','/2/tweets',OSError('response closed'))
        launched=self.ok('own.x.production',connection_id=A,action='start',text='Independently authorized plain post')
        self.assertEqual((launched['state'],launched['stage']),('RESULT_UNKNOWN','post'))
        left=self.ok('own.x.production',connection_id=A,action='start',text='Another article')
        self.assertEqual((left['state'],left['stage'],left['production_id']),
                         ('ORIGINAL_REQUEST_PENDING','post',launched['production_id']))
        self.assertEqual(self.ok('own.x.production',connection_id=A,action='start',
                                 text='Independently authorized plain post')['state'],'RESULT_UNKNOWN')
        self.assertEqual([item[:2] for item in self.opener.calls],
                         [('POST','/2/media/upload'),('POST','/2/tweets')])

    def test_known_post_links_old_unknown_without_another_write(self):
        self.change(B,True)
        second=self.root/'second.png'
        second.write_bytes(b'\x89PNG\r\n\x1a\nsecond image')
        media=[{'path':str(source)} for source in (self.image,second)]
        moment='2026-12-03T02:00:00Z'
        ids={A:'90031',B:'90032'}
        originals={}
        for cid,post_id in ids.items():
            text='A full body with an X Note '+cid + ' · '*100
            keys=['3_'+cid[2:]+'1','3_'+cid[2:]+'2']
            for key in keys:
                self.opener.queue('POST','/2/media/upload',
                    {'data':{'id':key[2:],'media_key':key,'expires_after_secs':900}})
            self.opener.queue('POST','/2/tweets',OSError('fixture X created this post before returning'))
            original=self.ok('own.x.production',connection_id=cid,action='start',text=text,media=media)
            self.assertEqual((original['state'],original['stage']),('RESULT_UNKNOWN','post'))
            self.opener.queue('GET','/2/users/'+cid[2:]+'/tweets',{'data':[],'meta':{'result_count':0}})
            first=self.ok('own.x.production',connection_id=cid,action='verify',production_id=original['production_id'])
            self.assertEqual(first['post']['readback_state'],'NO_UNIQUE_MATCH')
            self.assertEqual(self.ok('own.x.production',connection_id=cid,action='start',
                text='Independent next '+cid)['state'],'ORIGINAL_REQUEST_PENDING')
            body={'data':{'id':post_id,'author_id':cid[2:],'text':text[:100],
                          'note_post':{'text':text},'created_at':moment,'attachments':{'media_keys':keys}},
                  'includes':{'media':[{'media_key':key,'type':'photo'} for key in reversed(keys)]}}
            originals[cid]=(original,body)

        a,correct=originals[A]
        route={'connection_id':A,'binding_revision':self.rev[A],'action':'verify','production_id':a['production_id']}
        before=len(self.opener.calls)
        foreign=self.ok('own.x.production',**(route|{'connection_id':B,'binding_revision':self.rev[B]}),known_post_id=ids[A])
        self.assertEqual(foreign['error'],'X_ORIGINAL_ACCOUNT_MISMATCH')
        self.change(A,False)
        self.assertEqual(self.ok('own.x.production',**route,known_post_id=ids[A])['error'],DISABLED)
        self.change(A,True)
        self.assertEqual(len(self.opener.calls),before)
        receipt=self.x._attempt_path(A,'post',a['post_attempt_id'])
        original_bytes=receipt.read_bytes()
        for invalid in (
            correct|{'data':correct['data']|{'author_id':B[2:]}},
            correct|{'data':correct['data']|{'note_post':None}},
            correct|{'data':correct['data']|{'created_at':None}},
            correct|{'data':correct['data']|{'created_at':'2026-12-02T02:00:00Z'}},
            correct|{'data':correct['data']|{'attachments':{'media_keys':correct['data']['attachments']['media_keys'][::-1]}}},
            correct|{'includes':{'media':correct['includes']['media'][:1]}},
        ):
            self.opener.queue('GET','/2/tweets/'+ids[A],invalid)
            self.assertEqual(self.ok('own.x.production',**route,known_post_id=ids[A])['state'],'RESULT_UNKNOWN')
            self.assertEqual(receipt.read_bytes(),original_bytes)
        still_blocked=self.ok('own.x.production',connection_id=A,action='start',text='Independent next '+A)
        self.assertEqual(still_blocked['production_id'],a['production_id'])

        self.opener.queue('GET','/2/tweets/'+ids[A],correct)
        read=self.ui('RECOVERY',tool='x.posts.readback',arguments={'connection_id':A,'attempt_id':a['post_attempt_id'],
                     'known_post_id':ids[A],'binding_revision':self.rev[A]})
        self.assertEqual((read['state'],read['readback_state']),('SUCCEEDED','MATCHED'))
        self.assertEqual(read['charged_timeline_check'],'NO_UNIQUE_MATCH')
        self.assertEqual(read['error_kind'],'TRANSPORT_ERROR')
        self.assertEqual(read['known_post_reconciliation']['previous']['state'],'RESULT_UNKNOWN')
        last=self.opener.calls[-1]
        self.assertEqual(last[:2],('GET','/2/tweets/'+ids[A]))
        self.assertIn('note_post',last[2]['post.fields'][0])
        self.assertEqual(last[3],'Bearer fixture-123')
        before=len(self.opener.calls)
        self.x=XPlatform(root=self.x.root,api=self.api,keychain=self.keychain,clock=lambda:NOW)
        self.make_server()
        self.assertEqual(self.ok('own.x.production',**route,known_post_id=ids[A])['state'],'MATCHED')
        self.assertEqual(self.ok('own.x.production',**route,known_post_id='90099')['post']['readback_state'],'POST_ID_CONFLICT')
        self.assertEqual(len(self.opener.calls),before)
        self.queue_post('Independent next '+A)
        self.assertEqual(self.ok('own.x.production',connection_id=A,action='start',text='Independent next '+A)['state'],'MATCHED')
        self.assertEqual(self.ok('own.x.production',connection_id=B,action='start',
            text='Independent next '+B)['state'],'ORIGINAL_REQUEST_PENDING')
        original,body=originals[B]
        self.opener.queue('GET','/2/tweets/'+ids[B],body)
        second_result=self.ok('own.x.production',connection_id=B,action='verify',
                              post_attempt_id=original['post_attempt_id'],known_post_id=ids[B])
        self.assertEqual(second_result['state'],'MATCHED')
        self.assertEqual(self.opener.calls[-1][3],'Bearer fixture-456')
        writes=[item[:2] for item in self.opener.calls if item[0]=='POST']
        self.assertEqual(writes,[('POST','/2/media/upload'),('POST','/2/media/upload'),('POST','/2/tweets')]*2
                         +[('POST','/2/tweets')])
        self.assertFalse(self.opener.pending)

    def test_142_public_x_rollout_keeps_legacy_credential_and_local_receipts(self):
        from functools import partial
        from http.server import ThreadingHTTPServer
        from wce.x_oauth import OAuthFlow

        class UnexpectedSite:
            def open(self, *_args, **_kwargs):
                raise AssertionError('Unreleased X relay called')

        self.x.phone_bindings.relay.opener=UnexpectedSite()
        self.ui('PHONE_APP_SAVE',client_id='different-app', name='Other business App',
                payer='Other payer', purpose='Independent product scope', confirm=True)
        before=(self.x.root/'connection.json').read_bytes()
        self.assertEqual(self.ui('PHONE_APPS'),{'apps':[],'state':'RELAY_NOT_ENABLED'})
        self.error('x.ui.action','X_PHONE_RELAY_NOT_READY',operation='PHONE_START',arguments={
            'route_id':fingerprint(['x-phone-app','different-app']),'request_id':'a'*32,'consent':True})
        account={'connection_id':A,'binding_revision':self.rev[A]}
        pending=self.ui('ACTIVITY_STATUS',**account)
        self.assertEqual((pending['available'],pending['enabled'],pending['subscriptions']),(False,False,{}))
        self.assertEqual(self.ui('ACTIVITY_POLL',**account),pending)
        for action in ('CONNECT','FOLLOW_ON','RECONCILE'):
            self.error('x.ui.action','X_ACTIVITY_NOT_ENABLED',operation='ACTIVITY_CONFIGURE',
                       arguments=account|{'action':action,'confirm':True})
        self.assertFalse(self.ui('COST_FOLLOWERS_QUOTE',**account)['grant_available'])
        self.error('x.ui.action','X_FOLLOWER_GRANT_NOT_ENABLED',operation='COST_FOLLOWERS_AUTHORIZE',
                   arguments=account|{'confirm':True})
        self.assertEqual(self.opener.calls,[])
        self.assertEqual((self.x.root/'connection.json').read_bytes(),before)
        self.assertFalse((self.x.root/'phone-latest.json').exists())
        value=self.x._load()
        value['connections'][A]['state']='REFRESH_UNKNOWN'
        atomic_write(self.x.root/'connection.json',value)
        self.x.flow_factory=partial(OAuthFlow,server_factory=lambda address,handler:
                                   ThreadingHTTPServer(('127.0.0.1',0),handler))
        started=self.ui('AUTHORIZE',expected_connection_id=A)
        bits=parse_qs(urlsplit(started['authorization_url']).query)
        self.assertEqual(bits['client_id'],['fixture-client-a'])
        self.assertEqual(self.opener.calls,[])
        self.x.flow.close()

    def test_known_post_refresh_uncertainty_recovers_only_after_original_application_authorization(self):
        from functools import partial
        from http.server import ThreadingHTTPServer
        from wce.x_oauth import OAuthFlow
        self.x.flow_factory = partial(OAuthFlow, server_factory=lambda address, handler:
                                      ThreadingHTTPServer(('127.0.0.1',0), handler))
        text='One original existing post'
        self.opener.queue('POST','/2/media/upload',{'data':{'id':'901','media_key':'3_901','expires_after_secs':900}})
        self.opener.queue('POST','/2/tweets',OSError('the simulated site accepted the post'))
        original=self.ok('own.x.production',connection_id=A,action='start',text=text,
            media=[{'path':str(self.image)}])
        self.assertEqual(original['state'],'RESULT_UNKNOWN')
        verify={'connection_id':A,'action':'verify','production_id':original['production_id'],'known_post_id':'90031'}
        path=self.x._attempt_path(A,'post',original['post_attempt_id'])
        original_bytes=path.read_bytes()
        value=self.x._load()
        value['connections'][A]['expires_at']=NOW-1
        atomic_write(self.x.root/'connection.json',value)
        self.opener.queue('POST','/2/oauth2/token',OSError('response lost after server consumed the token'))
        blocked=self.ok('own.x.production',**verify)
        self.assertEqual((blocked['state'],blocked['stage'],blocked['error']),
                         ('RESULT_UNKNOWN','readback','X_REFRESH_RESULT_UNKNOWN'))
        self.assertEqual(blocked['authorization_recovery']['arguments'],{'expected_connection_id':A})
        self.assertTrue(blocked['authorization_recovery']['identity_read_may_cost'])
        after_refresh=len(self.opener.calls)
        repeated=self.ok('own.x.production',**verify)
        self.assertEqual(repeated,blocked)
        new=self.ok('own.x.production',connection_id=A,action='start',text='Another independent post')
        self.assertEqual((new['state'],new['stage'],new['error']),
                         ('LOCAL_BLOCKED','authorization','X_REFRESH_RESULT_UNKNOWN'))
        self.assertNotIn('production_id',new)
        self.assertEqual(new['authorization_recovery'],blocked['authorization_recovery'])
        self.assertEqual(path.read_bytes(),original_bytes)
        self.assertEqual(len(self.opener.calls),after_refresh)
        started=self.ui('AUTHORIZE',expected_connection_id=A)
        bits=parse_qs(urlsplit(started['authorization_url']).query)
        self.assertEqual(bits['client_id'],['fixture-client-a'])
        self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-123','refresh_token':'fixture-new',
            'token_type':'bearer','expires_in':7200,'scope':' '.join(SCOPES)})
        self.opener.queue('GET','/2/users/me',{'data':PROFILE})
        self.assertTrue(self.x.flow.consume({'state':bits['state'],'code':['fixture-recovery']}))
        self.assertEqual(self.x.flow.snapshot()['state'],'BOUND')
        self.x.flow.close()
        self.assertEqual(self.x._load()['connections'][A]['binding_revision'],self.rev[A])
        self.opener.queue('GET','/2/tweets/90031',{'data':{'id':'90031','author_id':'123','text':text,
            'created_at':'2026-12-03T02:00:00Z','attachments':{'media_keys':['3_901']}},
            'includes':{'media':[{'media_key':'3_901','type':'photo'}]}})
        self.assertEqual(self.ok('own.x.production',**verify)['state'],'MATCHED')
        self.assertEqual(self.ok('own.x.production',**verify)['state'],'MATCHED')
        self.assertEqual([call[:2] for call in self.opener.calls],
            [('POST','/2/media/upload'),('POST','/2/tweets'),('POST','/2/oauth2/token'),
             ('POST','/2/oauth2/token'),('GET','/2/users/me'),('GET','/2/tweets/90031')])

    def test_later_draft_refresh_uncertainty_recovers_under_original_keys(self):
        from functools import partial
        from http.server import ThreadingHTTPServer
        from wce.x_oauth import OAuthFlow
        self.x.flow_factory = partial(OAuthFlow, server_factory=lambda address, handler:
                                      ThreadingHTTPServer(('127.0.0.1',0), handler))
        self.queue_post('Earlier verified post',pid='90000')
        earlier=self.ok('own.x.production',connection_id=A,action='start',text='Earlier verified post')
        self.assertEqual(earlier['state'],'MATCHED')
        earlier_receipt=self.x._attempt_path(A,'post',earlier['post_attempt_id'])
        earlier_bytes=earlier_receipt.read_bytes()
        value=self.x._load()
        value['connections'][A]['expires_at']=NOW-1
        value['connections'][B]['state']='REFRESH_UNKNOWN'
        other=value['connections'][B].copy()
        atomic_write(self.x.root/'connection.json',value)
        original=dict(connection_id=A,action='publish',post_attempt_id='later-original-post',
                      upload_attempt_id='later-original-media',text='Later original draft',
                      prior_submission='NOT_SUBMITTED',media=[{'path':str(self.image)}])
        query=dict(connection_id=A,post_attempt_id=original['post_attempt_id'],
                   upload_attempt_id=original['upload_attempt_id'])
        self.opener.queue('POST','/2/oauth2/token',OSError('response lost during renewal'))
        with patch.object(self.api,'refresh',wraps=self.api.refresh) as refresh:
            blocked=self.ok('own.x.production',**original)
            self.assertEqual((blocked['state'],blocked['error'],blocked['uploads']),
                             ('NOT_SUBMITTED','X_REFRESH_RESULT_UNKNOWN',[]))
            self.assertEqual(blocked['authorization_recovery']['arguments'],{'expected_connection_id':A})
            self.assertTrue(blocked['authorization_recovery']['user_action_required'])
            diagnostic={'stage':'REFRESH_REQUEST','kind':'TRANSPORT_ERROR'}
            self.assertEqual(blocked['authorization_diagnostic'],diagnostic)
            self.x=XPlatform(root=self.x.root, api=self.api, keychain=self.keychain,
                             flow_factory=self.x.flow_factory, clock=lambda:NOW)
            self.addCleanup(self.x.close)
            self.make_server()
            for action in ('status','verify'):
                observed=self.ok('own.x.production',action=action,**query)
                self.assertEqual((observed['post_submission'],observed['uploads']),('NOT_SUBMITTED',[]))
                self.assertEqual(observed['authorization_diagnostic'],diagnostic)
            self.assertEqual(self.ok('own.x.production',**original),blocked)
            self.assertEqual([call[:2] for call in self.opener.calls[2:]],[('POST','/2/oauth2/token')])
            self.assertEqual(refresh.call_count,1)
            self.assertNotIn('diagnostic',self.ok('x.connections.list')['connections'][1]['authorization'])

            args={'connection_id':A,'binding_revision':self.rev[A],'kind':'post',
                  'attempt_id':original['post_attempt_id'],'consent':True}
            self.error('x.ui.action','X_ORIGINAL_ACCOUNT_MISMATCH',operation='ORIGINAL_AUTHORIZE',
                       arguments=args|{'connection_id':B,'binding_revision':self.rev[B]})
            self.error('x.ui.action','X_RECEIPT_NOT_FOUND',operation='ORIGINAL_AUTHORIZE',
                       arguments=args|{'attempt_id':'unrelated-post'})
            self.error('x.ui.action','X_BINDING_CHANGED',operation='ORIGINAL_AUTHORIZE',
                       arguments=args|{'binding_revision':'0'*64})
            started=self.ui('ORIGINAL_AUTHORIZE',**args)
            fields=parse_qs(urlsplit(started['authorization_url']).query)
            self.assertEqual(fields['client_id'],['fixture-client-a'])
            self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-123','refresh_token':'fixture-new',
                'token_type':'bearer','expires_in':7200,'scope':' '.join(SCOPES)})
            self.opener.queue('GET','/2/users/me',{'data':PROFILE})
            self.assertTrue(self.x.flow.consume({'state':fields['state'],'code':['new-oauth-grant']}))
            self.assertEqual(self.x.flow.snapshot()['state'],'BOUND')
            self.x.flow.close()
            self.assertEqual(self.x._load()['connections'][A]['binding_revision'],self.rev[A])
            self.assertEqual(self.x._load()['connections'][B],other)
            restored=self.ok('own.x.production',action='status',**query)
            self.assertEqual(restored['post_submission'],'NOT_SUBMITTED')
            self.assertNotIn('authorization_diagnostic',restored)
            self.assertEqual([call[:2] for call in self.opener.calls[3:]],
                             [('POST','/2/oauth2/token'),('GET','/2/users/me')])
            self.queue_post(original['text'],media=True)
            self.assertEqual(self.ok('own.x.production',**original)['state'],'MATCHED')
            completed=self.ok('own.x.production',action='status',**query)
            self.assertEqual((completed['state'],completed['post']['post_id']),('SUCCEEDED','90001'))
            self.assertEqual(refresh.call_count,1)
        self.assertEqual([call[:2] for call in self.opener.calls[5:]],
                         [('POST','/2/media/upload'),('POST','/2/tweets'),('GET','/2/tweets/90001')])
        self.assertEqual(earlier_receipt.read_bytes(),earlier_bytes)

    def test_refresh_http_failure_and_keychain_failure_stay_separate_for_two_accounts(self):
        self.change(B,True)
        state=self.x._load()
        for account in state['connections'].values():
            account['expires_at']=NOW-1
        atomic_write(self.x.root/'connection.json',state)
        prior={key:secret.reveal_for_adapter() for key,secret in self.keychain.values.items()}
        cases=(
            (A, {'private_detail':'synthetic-private'}, 524,
             {'stage':'REFRESH_REQUEST','kind':'HTTP_ERROR','http_status':524}),
            (B, {'access_token':'fixture-456','refresh_token':'synthetic-new','token_type':'bearer',
                 'expires_in':7200,'scope':' '.join(SCOPES)}, 200,
             {'stage':'KEYCHAIN_SAVE','kind':'LOCAL_WRITE_FAILED'}),
        )
        for account,reply,http_status,expected in cases:
            request={'connection_id':account,'action':'start','text':'Fixture '+account}
            self.opener.queue('POST','/2/oauth2/token',reply,http_status)
            with patch.object(self.keychain,'put',side_effect=WCEError('X_KEYCHAIN_WRITE_FAILED')) as write:
                blocked=self.ok('own.x.production',**request)
                self.assertEqual(write.call_count,int(http_status==200))
            self.assertEqual((blocked['state'],blocked['error'],blocked['uploads']),
                             ('NOT_SUBMITTED','X_REFRESH_RESULT_UNKNOWN',[]))
            self.assertEqual(blocked['authorization_diagnostic'],expected)
            local=self.x._load()['connections'][account]
            self.assertEqual(local['state'],'REFRESH_UNKNOWN')
            record=self.x._refresh_result_path(local).read_text()
            self.assertNotIn('synthetic-',record)
            self.assertNotIn('fixture-',record)
            repeated=self.ok('own.x.production',**request)
            self.assertEqual(repeated['authorization_diagnostic'],expected)
        self.assertEqual({key:secret.reveal_for_adapter() for key,secret in self.keychain.values.items()},prior)
        self.assertEqual([call[:2] for call in self.opener.calls],[('POST','/2/oauth2/token')]*2)

    def test_create_post_403_keeps_only_safe_diagnostic_and_never_replays(self):
        private = 'fixture-private-upstream-data'
        request_id = '48485a3953bb6124'

        def problem(name):
            return {'type': 'https://api.x.com/2/problems/' + name,
                    'title': private, 'detail': private, 'missing_scopes': [private]}

        cases = (
            (problem('missing-scopes'), request_id, 'missing-scopes'),
            (problem('client-forbidden'), request_id, 'client-forbidden'),
            (problem('not-authorized-for-resource'), request_id, 'not-authorized-for-resource'),
            ({'errors': [problem('unsupported-authentication')]}, request_id, 'unsupported-authentication'),
            ({'type': 'about:blank', 'detail': private}, request_id, None),
            ({'type': 'https://other.invalid/2/problems/missing-scopes', 'x-request-id': request_id}, private, None),
            ({'errors': [problem('missing-scopes'), problem('client-forbidden')]}, request_id, None),
            (b'<html>gateway reply</html>', request_id, None),
            (b' ' * 32769, None, None),
            (problem('missing-scopes'), (request_id, 'ffffffffffffffff'), 'missing-scopes'),
        )
        for index, (body, header, classification) in enumerate(cases):
            with self.subTest(index=index):
                source = self.root / f'403-photo-{index}.png'
                source.write_bytes(self.image.read_bytes() + bytes([index]))
                args = {'connection_id': A, 'action': 'start', 'text': f'Synthetic draft {index}',
                        'media': [{'path': str(source)}]}
                headers = Message()
                for value in header if isinstance(header, tuple) else (header,):
                    if value is not None:
                        headers['x-request-id'] = value
                headers['X-Untrusted'] = private
                self.opener.queue('POST', '/2/media/upload', {'data': {
                    'id': '888', 'media_key': '3_888', 'expires_after_secs': 900}})
                self.opener.queue('POST', '/2/tweets', body, 403, headers)
                start = self.ok('own.x.production', **args)
                self.assertEqual((start['state'], start['stage'], start['uploads'][0]['state']),
                                 ('PLATFORM_REJECTED', 'post', 'SUCCEEDED'))
                expected = {}
                if classification is not None:
                    expected['problem_type'] = classification
                if header == request_id:
                    expected['x_request_id'] = request_id
                self.make_server()
                original = {'connection_id': A, 'production_id': start['production_id']}
                status = self.ok('own.x.production', action='status', **original)
                verify = self.ok('own.x.production', action='verify', **original)
                repeated = self.ok('own.x.production', **args)
                self.assertEqual((status['state'], verify['state'], repeated['state']),
                                 ('REJECTED', 'PLATFORM_REJECTED', 'PLATFORM_REJECTED'))
                persisted = self.x._attempt_path(A, 'post', start['post_attempt_id']).read_text()
                native = self.ok('x.attempt.status', connection_id=A, kind='post', attempt_id=start['post_attempt_id'])
                for row in (start['post'], status['post'], verify['post'], repeated['post'], native, json.loads(persisted)):
                    self.assertEqual((row['state'], row['error']), ('REJECTED', 'X_HTTP_403'))
                    self.assertEqual(row.get('diagnostic', {}), expected)
                    self.assertNotIn('post_id', row)
                    self.assertNotIn('result', row)
                    self.assertNotIn(private, json.dumps(row))
                for public in (start, status, verify, repeated):
                    self.assertNotIn(args['text'], json.dumps(public))
                self.assertEqual([call[:2] for call in self.opener.calls[2*index:]],
                                 [('POST', '/2/media/upload'), ('POST', '/2/tweets')])

    def test_missing_post_scope_and_wrong_current_app_are_local_blocks(self):
        args = {'connection_id': A, 'action': 'start', 'text': 'Synthetic draft blocked before the wire',
                'media': [{'path': str(self.image)}]}
        state = self.x._load()
        state['connections'][A]['scope'].remove('tweet.write')
        self.x._save(state)
        blocked = self.ok('own.x.production', **args)
        self.assertEqual((blocked['state'], blocked['error']), ('LOCAL_BLOCKED', 'X_CONNECTION_INVALID'))
        state['connections'][A]['scope'] = list(SCOPES)
        self.x._save(state)
        route = self.ui('PHONE_APP_SAVE', payer='Other payer', name='Other App',
                        client_id='fixture-client-b', purpose='Test current App', confirm=True)
        self.ui('PAYER_ACTIVATE', payer='Other payer', confirm=True, expected_route_id=route['route_id'])
        blocked = self.ok('own.x.production', **args)
        self.assertEqual((blocked['state'], blocked['error']), ('LOCAL_BLOCKED', 'X_PAYER_AUTHORIZATION_REQUIRED'))
        self.assertEqual(self.opener.calls, [])

    def test_two_media_524_and_no_http_keep_their_distinct_original_evidence(self):
        for index in range(3):
            source=self.root/f'image-{index}.png'
            source.write_bytes(b'\x89PNG\r\n\x1a\n'+str(index).encode())
            args={'connection_id':A,'action':'start','text':f'Workshop {index}','media':[{'path':str(source)}]}
            if index<2:
                headers={'CF-Ray':f'{index+1:016x}-NRT','X-Request-ID':'1234567890abcdef',
                         'Set-Cookie':'must not appear'}
                self.opener.queue('POST','/2/media/upload',{'private_return':'must not appear'},524,headers)
            else:
                self.opener.queue('POST','/2/media/upload',OSError('must not appear'))
            original=self.ok('own.x.production',**args)
            self.assertEqual((original['state'],original['post_submission']),('RESULT_UNKNOWN','NOT_SUBMITTED'))
            media=original['uploads'][0]
            expected={'operation_phase':'SIMPLE_UPLOAD'}
            expected.update(code='X_HTTP_524',http_status=524) if index<2 else expected.update(
                code='X_RESPONSE_UNKNOWN',error_kind='TRANSPORT_ERROR')
            details=media['diagnostic']
            self.assertGreaterEqual(details['elapsed_ms'],0)
            self.assertGreater(details['observed_at'],0)
            if index<2:
                self.assertEqual(details['cf_ray'],headers['CF-Ray'])
                self.assertEqual(details['x_request_id'],headers['X-Request-ID'])
            self.assertEqual({key:details[key] for key in expected},expected)
            self.assertNotIn('must not appear',json.dumps(original))
            count=len(self.opener.calls)
            for action in ('status','verify'):
                restored=self.ok('own.x.production',connection_id=A, action=action,
                                 production_id=original['production_id'])
                self.assertEqual((restored['post_submission'],restored['uploads'][0]['diagnostic']),
                                 ('NOT_SUBMITTED',details))
            rejected=self.ok('own.x.production',connection_id=A,action='verify',
                             production_id=original['production_id'],known_post_id='90031')
            self.assertEqual(rejected['error'],'X_ORIGINAL_POST_RECEIPT_REQUIRED')
            self.assertEqual(self.ok('own.x.production',**args)['state'],'RESULT_UNKNOWN')
            self.assertEqual(len(self.opener.calls),count)
        self.assertEqual([call[:2] for call in self.opener.calls],[('POST','/2/media/upload')]*3)

    def test_archived_524_media_keeps_claim_and_admits_only_independent_draft(self):
        original_args={'connection_id':A,'action':'start','text':'Third original with lost upload',
                       'media':[{'path':str(self.image)}]}
        self.opener.queue('POST','/2/media/upload',{},524)
        old=self.ok('own.x.production',**original_args)
        original=old['production_id']
        media=old['uploads'][0]
        state={'connection_id':A,'production_id':original}
        self.assertEqual((old['post_submission'],media['error'],media['recovery']),
                         ('NOT_SUBMITTED','X_HTTP_524','NO_VERIFIABLE_MEDIA_ID'))
        receipt=self.x._attempt_path(A,'upload',media['attempt_id'])
        original_bytes=receipt.read_bytes()
        intent=self.x.root/('production-request-'+fingerprint(original)+'.json')
        intent.rename(self.root/'preserved-old-intent.json')

        earlier=self.root/'other-column.png'
        earlier.write_bytes(b'\x89PNG\r\n\x1a\nother column')
        text='Earlier independent column'
        self.queue_post(text,media=True)
        earlier_result=self.ok('own.x.production',connection_id=A,action='publish',
                               production_id='x-production-'+'e'*32,prior_submission='NOT_SUBMITTED',
                               text=text,media=[{'path':str(earlier)}])
        self.assertEqual(earlier_result['state'],'MATCHED',earlier_result)

        self.x=XPlatform(root=self.x.root,api=self.api,keychain=self.keychain,clock=lambda:NOW)
        self.make_server()
        count=len(self.opener.calls)
        for action in ('status','verify'):
            checked=self.ok('own.x.production',action=action,**state)
            self.assertEqual((checked['post_submission'],checked['uploads'][0]['recovery']),
                             ('NOT_SUBMITTED','NO_VERIFIABLE_MEDIA_ID'))
        blocked=self.ok('own.x.production',**(original_args|{'text':'Renamed but same unresolved bytes'}))
        self.assertEqual((blocked['state'],blocked['production_id']),
                         ('ORIGINAL_REQUEST_PENDING',original),blocked)
        replacement=self.root/'independent-new.png'
        replacement.write_bytes(b'\x89PNG\r\n\x1a\nindependent new image')
        fresh=original_args|{'text':'Independently authorized new draft','media':[{'path':str(replacement)}]}

        claim=self.x._production_claim(original)
        claim.rename(self.root/'preserved-original-claim.json')
        self.assertEqual(self.ok('own.x.production',**fresh)['state'],'ORIGINAL_REQUEST_PENDING')
        self.assertEqual(len(self.opener.calls),count)
        (self.root/'preserved-original-claim.json').rename(claim)
        self.queue_post(fresh['text'],media=True)
        result=self.ok('own.x.production',**fresh)
        self.assertEqual(result['state'],'MATCHED',result)
        self.assertNotEqual(result['production_id'],original)
        self.assertEqual([call[:2] for call in self.opener.calls[count:]],
                         [('POST','/2/media/upload'),('POST','/2/tweets'),('GET','/2/tweets/90001')])
        self.assertEqual(receipt.read_bytes(),original_bytes)
        original_now=self.ok('own.x.production',action='status',**state)
        self.assertEqual(original_now['post_submission'],'NOT_SUBMITTED')

    def test_old_binding_media_524_does_not_claim_independent_draft_on_same_application(self):
        original_args={'connection_id':A,'action':'start','text':'Third column',
                       'media':[{'path':str(self.image)}]}
        self.opener.queue('POST','/2/media/upload',{},524)
        old=self.ok('own.x.production',**original_args)
        self.assertEqual((old['post_submission'],old['uploads'][0]['recovery']),
                         ('NOT_SUBMITTED','NO_VERIFIABLE_MEDIA_ID'))
        request=old['production_id']
        receipt=self.x._attempt_path(A,'upload',old['uploads'][0]['attempt_id'])
        before=receipt.read_bytes()
        # A same-account reauthorization can change the binding revision
        # while leaving the registered client and receipt application intact.
        value=self.x._load()
        account=value['connections'][A]
        account['binding_revision']=fingerprint([A,'new binding'])
        atomic_write(self.x.root/'connection.json',value)
        self.x=XPlatform(root=self.x.root,api=self.api,keychain=self.keychain,clock=lambda:NOW)
        self.make_server()
        for action in ('status','verify'):
            checked=self.ok('own.x.production',connection_id=A,action=action,production_id=request)
            self.assertEqual((checked['post_submission'],checked['uploads']),('NOT_SUBMITTED',old['uploads']))
        same=self.ok('own.x.production',**(original_args|{'text':'New label, same bytes'}))
        self.assertEqual((same['state'],same['production_id']),('ORIGINAL_REQUEST_PENDING',request))
        original=self.ok('own.x.production',**original_args)
        self.assertEqual(original['error'],'X_BINDING_CHANGED')
        other=self.root/'independent.png'
        other.write_bytes(b'\x89PNG\r\n\x1a\nother bytes')
        fresh=original_args|{'text':'Independent normal column','media':[{'path':str(other)}]}

        claim=self.x._production_claim(request)
        preserved_claim=self.root/'preserved-claim.json'
        claim.rename(preserved_claim)
        self.assertEqual(self.ok('own.x.production',**fresh)['state'],'ORIGINAL_REQUEST_PENDING')
        preserved_claim.rename(claim)
        old_scope=account['credential_scope']
        account['client_id']='fixture-replacement-app'
        account['credential_scope']=fingerprint(['x',account['client_id'],A[2:]])
        atomic_write(self.x.root/'connection.json',value)
        self.assertEqual(self.ok('own.x.production',**fresh)['state'],'ORIGINAL_REQUEST_PENDING')
        account.update(client_id='fixture-client-a',credential_scope=old_scope)
        atomic_write(self.x.root/'connection.json',value)
        self.assertEqual(len(self.opener.calls),1)

        self.queue_post(fresh['text'],media=True)
        result=self.ok('own.x.production',**fresh)
        self.assertEqual(result['state'],'MATCHED',result)
        self.assertNotEqual(result['production_id'],request)
        self.assertEqual(receipt.read_bytes(),before)
        self.assertEqual([call[:2] for call in self.opener.calls],
                         [('POST','/2/media/upload'),('POST','/2/media/upload'),
                          ('POST','/2/tweets'),('GET','/2/tweets/90001')])

    def test_finalization_unknown_does_not_claim_independent_media(self):
        from base64 import b64decode
        moving=self.root/'original-finalize.gif'
        moving.write_bytes(b64decode('R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=='))
        self.opener.queue('POST','/2/media/upload/initialize',
                          {'data':{'id':'891','media_key':'3_891','expires_after_secs':900}})
        self.opener.queue('POST','/2/media/upload/891/append',{})
        self.opener.queue('POST','/2/media/upload/891/finalize',{},524)
        old=self.ok('own.x.production',connection_id=A,action='start',text='Lost finalize with original media ID',
                    media=[{'path':str(moving)}])
        self.assertEqual((old['post_submission'],old['uploads'][0]['phase']),
                         ('NOT_SUBMITTED','FINALIZE_UNKNOWN'))
        same=self.ok('own.x.production',connection_id=A,action='start',text='Other text with the same GIF',
                     media=[{'path':str(moving)}])
        self.assertEqual(same['state'],'ORIGINAL_REQUEST_PENDING')
        count=len(self.opener.calls)
        self.queue_post('Another image after finalize',media=True)
        separate=self.ok('own.x.production',connection_id=A,action='start',text='Another image after finalize',
                         media=[{'path':str(self.image)}])
        self.assertEqual(separate['state'],'MATCHED',separate)
        self.assertEqual([call[:2] for call in self.opener.calls[count:]],
                         [('POST','/2/media/upload'),('POST','/2/tweets'),('GET','/2/tweets/90001')])

    def test_old_partial_group_allows_text_and_confirmed_media_reuse(self):
        sources=[self.image]
        for name in ('unknown','not-sent'):
            path=self.root/(name+'.png')
            path.write_bytes(b'\x89PNG\r\n\x1a\n'+name.encode())
            sources.append(path)
        self.opener.queue('POST','/2/media/upload',
                          {'data':{'id':'888','media_key':'3_888','expires_after_secs':900}})
        self.opener.queue('POST','/2/media/upload',OSError('returned response lost'))
        original=self.ok('own.x.production',connection_id=A,action='start',text='Old three-attachment article',
                         media=[{'path':str(path)} for path in sources])
        self.assertEqual([row['state'] for row in original['uploads']],['SUCCEEDED','RESULT_UNKNOWN'])
        atomic_write(self.x.root/('production-current-'+fingerprint(A)+'.json'),
                     {'production_id':original['production_id']})
        pending_path=self.x._attempt_path(A,'upload',original['uploads'][1]['attempt_id'])
        original_bytes=pending_path.read_bytes()
        text='Independently chosen text-only item'
        self.queue_post(text)
        plain=self.ok('own.x.production',connection_id=A,action='start',text=text)
        self.assertEqual(plain['state'],'MATCHED',plain)
        confirmed=original['uploads'][0]['attempt_id']
        refused=self.ok('own.x.production',connection_id=A,action='start',text='Unconfirmed reuse',
                        media=[{'attempt_id':original['uploads'][1]['attempt_id']}])
        self.assertEqual(refused['error'],'X_ORIGINAL_MEDIA_UNAVAILABLE')
        switched=self.ok('own.x.production',connection_id=B,action='start',text='Wrong owner',
                         media=[{'attempt_id':confirmed}])
        self.assertEqual(switched['error'],'X_ORIGINAL_ACCOUNT_MISMATCH')
        text='Another edition with only the confirmed photo'
        self.opener.queue('POST','/2/tweets',{'data':{'id':'90002'}})
        self.opener.queue('GET','/2/tweets/90002',{'data':{'id':'90002','author_id':'123','text':text,
                          'attachments':{'media_keys':['3_888']}},
                          'includes':{'media':[{'media_key':'3_888','type':'photo','url':'https://pbs.twimg.com/media/fixture.jpg'}]}})
        linked=self.ok('own.x.production',connection_id=A,action='start',text=text,media=[{'attempt_id':confirmed}])
        self.assertEqual(linked['state'],'MATCHED',linked)
        self.assertEqual(pending_path.read_bytes(),original_bytes)
        self.assertEqual([r[1] for r in self.opener.calls],
                         ['/2/media/upload','/2/media/upload','/2/tweets','/2/tweets/90001',
                          '/2/tweets','/2/tweets/90002'])

    def test_scheduled_original_resumes_confirmed_bytes_from_private_capture(self):
        from wce import x_media
        source=self.root/'captured.gif'
        from base64 import b64decode
        source.write_bytes(b64decode('R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=='))
        request='x-scheduled-'+'4'*32
        schedule={'last_run':{'run_id':request,'state':'RUNNING','post_attempt_id':request+'-post',
                              'upload_attempt_id':request+'-media','automation_id':'old-task'},
                  'tasks':[{'id':'old-task','status':'ACTIVE'}],
                  'observed':{'binding_marker':self.x.automation_binding(A)}}
        args={'connection_id':A,'action':'publish','production_id':request,'text':'Confirmed segment'}
        self.queue_post(args['text'],media=True,chunked=True)
        class WorkerStopped(BaseException):
            pass
        save=x_media.save
        def save_then_stop(path,row):
            save(path,row)
            if row['state']=='UPLOADING' and row.get('confirmed_bytes'):
                raise WorkerStopped()
            return row
        with patch.object(self.x.schedules,'read',return_value=schedule):
            with patch.object(x_media,'save',save_then_stop), self.assertRaises(WorkerStopped):
                self.ok('own.x.production',**args,media=[{'path':str(source)}])
            outcome=self.ok('own.x.production',connection_id=A,action='status',production_id=request)
            self.assertEqual((outcome['uploads'][0]['state'],outcome['uploads'][0]['confirmed_bytes']),
                             ('UPLOADING',source.stat().st_size))
            source.unlink()
            result=self.ok('own.x.production',**args)
        self.assertEqual(result['state'],'MATCHED',result)
        self.assertEqual([r[1] for r in self.opener.calls],
            ['/2/media/upload/initialize','/2/media/upload/888/append','/2/media/upload/888/finalize',
             '/2/tweets','/2/tweets/90001'])

    def test_known_media_finalize_is_verified_without_a_repeat_or_post(self):
        from base64 import b64decode
        image=self.root/'finalize.gif'
        image.write_bytes(b64decode('R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=='))
        for suffix,expected in [('append','SEGMENT_UNCONFIRMED'),('finalize','VERIFY_ORIGINAL_MEDIA')]:
            with self.subTest(phase=suffix):
                path=self.root/(suffix+'.gif')
                path.write_bytes(image.read_bytes()+suffix.encode())
                self.opener.queue('POST','/2/media/upload/initialize',
                                  {'data':{'id':'888','media_key':'3_888','expires_after_secs':900}})
                if suffix=='finalize':
                    self.opener.queue('POST','/2/media/upload/888/append',{})
                self.opener.queue('POST','/2/media/upload/888/'+suffix,TimeoutError())
                result=self.ok('own.x.production',connection_id=A,action='publish',text='Media '+suffix,
                               post_attempt_id='original-'+suffix,upload_attempt_id='original-media-'+suffix,
                               media=[{'path':str(path)}],prior_submission='NOT_SUBMITTED')
                self.assertEqual(result['uploads'][0]['recovery'],expected)
                before=len(self.opener.calls)
                if suffix=='finalize':
                    self.opener.queue('GET','/2/media/upload',{'data':{'id':'888','processing_info':{'state':'succeeded'}}})
                verified=self.ok('own.x.production',connection_id=A,action='verify',
                                 post_attempt_id=result['post_attempt_id'],upload_attempt_id=result['uploads'][0]['attempt_id'])
                self.assertEqual(verified['state'],'NOT_SUBMITTED')
                tail=self.opener.calls[before:]
                if suffix=='finalize':
                    self.assertEqual([r[:2] for r in tail],[('GET','/2/media/upload')])
                    self.assertEqual(tail[0][2],{'media_id':['888'],'command':['STATUS']})
                    self.assertEqual(verified['uploads'][0]['state'],'SUCCEEDED')
                else:
                    self.assertEqual(tail,[])

    def test_reporting_local_history_and_missing_vs_zero(self):
        self.local_receipt(A,'original-a','post',{'text':'Earlier post'},{'post_id':'101'})
        self.local_receipt(A,'reply-a','reply',{'text':'Reply by A'},{'post_id':'202'})
        self.local_receipt(B,'original-b','post',{'text':'Earlier B'},{'post_id':'303'})
        path=self.x._home_feed_path(A)
        atomic_write(path,{'binding_revision':self.rev[A],'feed':{'observed_at':NOW-2000,'items':[{
            'id':'101','author_id':'123','text':'Earlier post','post_kind':'original',
            'created_at':'2026-12-02T01:00:00Z','public_metrics':{'like_count':0}}]}},maximum=None)
        for period in ('daily','weekly'):
            report=self.ok('own.x.report',connection_id=A,period=period)
            self.assertEqual([row['id'] for row in report['posts']],['101'],report)
            self.assertEqual(report['metrics']['like_count'],{'known_total':0,'posts_with_metric':1})
            self.assertNotIn('reply_count',report['metrics'])
            self.assertEqual(report['coverage'],'LOCAL_RECEIPTS_ONLY')
        local=self.ok('own.x.production',connection_id=A,action='check_topic',topic_guard={'topic':'Earlier post'})
        self.assertEqual(local['state'],'MATCH_FOUND')
        self.assertFalse(local['coverage']['complete'])
        self.assertEqual(self.opener.calls,[])
    def test_overview_filters_unavailable_account_before_cutoff(self):
        self.local_receipt(A,'valid-a','post',{'text':'Visible A'},{'post_id':'101'})
        for post in range(6):
            self.local_receipt(B,f'unavailable-b-{post}','post',{'text':'Unavailable B'},{'post_id':str(300+post)})
        state = self.x._load()
        state['connections'][B]['state'] = 'AUTHORIZATION_INVALID'
        self.x._save(state)
        result = self.ui('HOME_LOCAL_OVERVIEW')
        self.assertEqual([(item['connection_id'],item['id']) for item in result['items']], [(A,'101')])
        self.assertEqual(self.opener.calls,[])

    def test_report_consumes_proven_author_feed_and_ignores_legacy_or_ambiguous_rows(self):
        from wce.x_discovery import home_feed

        self.local_receipt(A,'original-a','post',{'text':'Receipt A'},{'post_id':'101'})
        self.local_receipt(A,'legacy-a','post',{'text':'Legacy receipt A'},{'post_id':'107'})
        self.local_receipt(A,'conflicting-actor','post',{'text':'Keep own receipt only'},{'post_id':'108'})

        def item(pid,owner='123',**fields):
            return {'id':pid,'author_id':owner,'text':f'Post {pid}','created_at':'2026-12-02T01:00:00Z',
                    'public_metrics':{'like_count':0},**fields}

        rows=[item('101'),item('102'),item('103','456'),
              item('104',referenced_tweets=[{'type':'replied_to','id':'500'}]),item('105'),item('106')]
        rows[-2].pop('author_id')
        feed=home_feed({'result':{'data':rows},'state':'COMPLETE'},'123',NOW-2000)
        self.assertNotIn('author_id',next(row for row in feed['items'] if row['id']=='105'))
        feed['items'].append(next(row for row in feed['items'] if row['id']=='106').copy())
        legacy = item('107',post_kind='original',public_metrics={'reply_count':0})
        legacy.pop('author_id')
        feed['items'] += [legacy,item('108','456',post_kind='original',public_metrics={'quote_count':20})]
        path=self.x._home_feed_path(A)
        atomic_write(path,{'binding_revision':self.rev[A],'feed':feed},maximum=None)
        for period in ('daily','weekly'):
            result=self.ok('own.x.report',connection_id=A,period=period)
            self.assertEqual({row['id'] for row in result['posts']},{'101','102','107','108'},result)
            self.assertEqual(result['metrics'],{'like_count':{'known_total':0,'posts_with_metric':2},
                                                'reply_count':{'known_total':0,'posts_with_metric':1}})
            wrong = next(row for row in result['posts'] if row['id']=='108')
            self.assertNotIn('public_metrics',wrong)
            self.assertEqual(result['cached_metrics_observed_at'],NOW-2000)
        atomic_write(path,{'binding_revision':self.rev[B],'feed':feed},maximum=None)
        result=self.ok('own.x.report',connection_id=A,period='daily')
        self.assertEqual({row['id'] for row in result['posts']},{'101','107','108'})
        self.assertEqual(result['metrics'],{})
        self.assertIsNone(result['cached_metrics_observed_at'])
        self.assertEqual(self.opener.calls,[])

    def test_pinned_topic_budget_is_not_repeatable_or_transferable(self):
        original='fixture-original-topic'
        args={'connection_id':A,'action':'publish','post_attempt_id':original,'prior_submission':'NOT_SUBMITTED',
              'text':'Original topic','topic_guard':{'topic':'Original topic'}}
        for n in range(4):
            self.opener.queue('GET','/2/users/123/tweets',{'data':[],'meta':{'result_count':0,'next_token':f'p{n}'}})
        result=self.ok('own.x.production',**args)
        self.assertEqual(result['topic_check']['state'],'COVERAGE_INCOMPLETE')
        result=self.ok('own.x.production',**args)
        self.assertEqual(result['topic_check']['state'],'COVERAGE_INCOMPLETE')
        self.error('x.posts.create','X_USE_ORIGINAL_TOPIC_GUARD',connection_id=A,attempt_id=original,text='Original topic')
        self.assertEqual(len(self.opener.calls),4)
        self.assertTrue(all(row[2]['exclude']==['replies,retweets'] for row in self.opener.calls))
        result=self.ok('own.x.production',**(args|{'post_attempt_id':'another-post','topic_guard':{'topic':'Unrelated'}}))
        self.assertEqual(result['error'],'X_TOPIC_NOT_IN_ORIGINAL_POST')
        self.assertEqual(len(self.opener.calls),4)
    def test_authorized_legacy_schedule_does_not_bypass_the_switch(self):
        pid='x-scheduled-'+'1'*32
        schedule={'last_run':{'run_id':pid,'state':'RUNNING','post_attempt_id':pid+'-post',
                              'upload_attempt_id':pid+'-media','automation_id':'old-task'},
                  'tasks':[{'id':'old-task','status':'ACTIVE'}],
                  'observed':{'binding_marker':self.x.automation_binding(A)}}
        with patch.object(self.x.schedules,'read',return_value=schedule):
            self.change(A,False)
            self.error('x.media.upload',DISABLED,connection_id=A,attempt_id=pid+'-media',image_path=str(self.image))
            self.assertEqual(self.opener.calls,[])
            self.change(A,True)
            self.queue_post('Planned post',media=True)
            done=self.ok('own.x.production',connection_id=A,action='publish',production_id=pid,text='Planned post',
                         media=[{'path':str(self.image)}])
            self.assertEqual(done['state'],'MATCHED',done)
            self.assertEqual([row[:2] for row in self.opener.calls],[('POST','/2/media/upload'),
                 ('POST','/2/tweets'),('GET','/2/tweets/90001')])
    def test_publishing_off_no_renewal_and_expired_grant_renews_only_during_publish(self):
        snapshot=self.x._load()
        snapshot['connections'][A]['expires_at']=NOW-1
        self.x._save(snapshot)
        self.error('x.profile.read',BLOCKED,connection_id=A)
        self.change(A,False)
        self.error('x.posts.create',DISABLED,connection_id=A,attempt_id='due-post',text='Expired grant')
        self.assertEqual(self.opener.calls,[])
        self.change(A,True)
        self.opener.queue('POST','/2/oauth2/token',{'access_token':'fixture-123','token_type':'bearer',
                                                  'expires_in':7200})
        self.queue_post('Expired grant')
        done=self.ok('own.x.production',connection_id=A,action='start',text='Expired grant')
        self.assertEqual(done['state'],'MATCHED',done)
        self.assertEqual([r[1] for r in self.opener.calls],['/2/oauth2/token','/2/tweets','/2/tweets/90001'])
    def test_transport_default_denies_even_allowed_paths_without_wire_grant(self):
        for method,path in [('POST','/2/tweets'),('GET','/2/tweets/900'),('GET','/2/users/me'),
                            ('POST','/2/media/upload'),('GET','/2/usage/credits')]:
            with self.assertRaises(WCEError):
                self.api.request(method,path)
        with self.assertRaises(WCEError):
            self.api.stream_sample('/2/tweets/search/stream',Secret('synthetic'))
        self.assertEqual(self.opener.calls,[])


if __name__ == '__main__':
    main()
