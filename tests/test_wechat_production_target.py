"""Normal MCP target and source authorization with an isolated WeChat workspace."""
from contextlib import nullcontext
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from wce import wechat_codex_scope as scope, wechat_managed_write as writes
from wce.contracts import WCEError
from wce.own_connection_policy import atomic_write, read_optional
from wce.own_connection_tools import ConnectionRouter
from wce.own_plugin import PersonalStdioServer
from wce.wechat_component_binding import _cid
from wce.wechat_daily_cards import SETUP, SETUP_CLICK
from wce.wechat_document_origin import Origins
from wce.wechat_production_target import TOOL, _paths


THREAD = '11111111-1111-4111-8111-111111111111'
OTHER = '22222222-2222-4222-8222-222222222222'
PROJECT = '33333333-3333-4333-8333-333333333333'
APPS = ('wx1234567890abcdef','wxfedcba0987654321')
A,B = map(_cid,APPS)
MANAGED = writes.TOOL


class DirectoryFixture:
    def projects(self):
        return [{'id':PROJECT,'name':'Fixture project'}]

    def threads(self, project=None, ids=None):
        if project not in (None,PROJECT):
            return []
        return [{'id':tid,'name':'Fixture thread','project':PROJECT}
                for tid in (THREAD,OTHER) if ids is None or tid in ids]


class WechatTargetTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory(prefix='wechat-target-'))).resolve()
        self.registry = self.root/'connections.json'
        self.bindings = [{'appid':app,'originalId':f'gh_fixture{i}','state':'ACTIVE','generation':5,
                          'verifiedAt':1785900000,'expiresAt':1999999999,'refreshState':'CURRENT',
                          'funcInfo':[7,11]} for i,app in enumerate(APPS)]
        self.calls = []
        self.serial = 0
        self.unknown = set()
        self.saved = {}
        self.previews = self.enterContext(patch.object(writes,'_request',side_effect=self.receiver))
        self.open_server()
        self.write_bindings()

    def open_server(self):
        self.server = PersonalStdioServer(ConnectionRouter(registry=self.registry))
        self.addCleanup(self.server._close_services)
        self.rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},
                               'clientInfo':{'name':'isolated-target','version':'1'}})
        self.server.dispatch({'jsonrpc':'2.0','method':'notifications/initialized'})

    def write_bindings(self):
        root = self.server._daily_cards.binding.root
        root.mkdir(mode=0o700,exist_ok=True)
        atomic_write(root/'workspace-bindings.json',{'schema':1,'checked_at':1785900000,
                                                     'bindings':self.bindings})

    def rpc(self, method, params):
        self.serial += 1
        reply = self.server.dispatch({'jsonrpc':'2.0','id':self.serial,'method':method,'params':params})
        self.assertIn('result',reply,reply)
        return reply['result']

    def tool(self, name, args, thread=THREAD, *, error=None):
        value = self.rpc('tools/call',{'name':name,'arguments':args,
                                     **({'_meta':{'threadId':thread}} if thread else {})})
        actual = value['structuredContent']
        if error:
            self.assertTrue(value['isError'],value)
            self.assertEqual(actual['error'],error,actual)
        else:
            self.assertFalse(value.get('isError'),value)
        return actual

    def target(self, production, thread=THREAD, *, error=None, **flags):
        return self.tool(TOOL,{'production_id':production,**flags},thread,error=error)

    def view(self, connection, thread=THREAD):
        return self.tool(scope.TOOL,{'action':'read','connection_id':connection},thread)

    def save(self, connection, thread=THREAD, **fields):
        revision = self.view(connection,thread)['revision']
        return self.tool(scope.TOOL,{'action':'save','connection_id':connection,
                                    'expected_revision':revision,**(fields or {'mode':'current'})},thread)

    def choose(self, connection, production, *, error=None):
        revision = self.view(connection)['revision']
        return self.tool(scope.TOOL,{'action':'choose_target','connection_id':connection,'expected_revision':revision,
                                    'production_id':production},error=error)

    def receiver(self,binding,linked,path,*,method='GET',data=None,**options):
        url = urlsplit(path)
        key = parse_qs(url.query).get('request_key',[None])[0]
        if data:
            key = json.loads(data)['request_key']
        identity = (linked['appid'],key)
        self.calls.append((method,url.path,*identity))
        if url.path=='/capabilities' and method=='GET':
            return 200,{'state':'OBSERVED','generation':linked['generation'],
                        'actions':{'draft_create':{'enabled':True},'ordinary_publish':{'enabled':True}},'media_limits_bytes':{}}
        if url.path=='/media/'+('b'*48) and method=='GET':
            return 200,{'state':'VERIFIED','media_ref':'b'*48,'kind':'cover','source_sha256':'c'*64,
                        'mime_type':'image/png','size_bytes':100}
        if url.path=='/publications' and method=='POST':
            return 200,{'state':'ACCEPTED','mode':'publish','request_key':key,'attempt_id':'f'*48,
                        'appid':linked['appid'],'generation':linked['generation'],'publish_id':'9911'}
        if url.path=='/drafts':
            if method=='POST':
                self.assertNotIn(identity,self.unknown | self.saved.keys())
                if key.startswith('fixture-pending-original'):
                    self.unknown.add(identity)
                    return 503,{}
                receipt = {'state':'CREATED','request_key':key,'draft_ref':'a'*48,'document_version':'d'*64}
                self.saved[identity] = receipt
                return 200,receipt
            if identity in self.saved:
                return 200,self.saved[identity]
            return (503,{}) if identity in self.unknown else (404,{'state':'REJECTED'})
        raise AssertionError((method,path))

    def test_current_chat_card_binds_once_even_with_known_directory(self):
        no_link = self.target('before-link')
        self.assertEqual(no_link['state'],'TARGET_SELECTION_REQUIRED')
        with patch.object(scope,'local_directory',return_value=nullcontext(DirectoryFixture())):
            result = self.rpc('tools/call',{'name':SETUP,'arguments':{'connection_id':A},
                                            '_meta':{'threadId':THREAD}})
            before = result['structuredContent']
            saved = self.tool(SETUP_CLICK,{'handle':result['_meta']['panel_handle'],'action':'associate',
                                           'expected_revision':before['revision']})
            self.assertTrue(saved['associated'])
            self.assertEqual(self.view(A)['rule']['mode'],'current')
        self.assertEqual(self.view(A)['membership'],'CURRENT')
        for pid in ('ordinary-first','ordinary-next','scheduled-10','scheduled-13'):
            self.assertEqual(self.target(pid)['connection_id'],A)
        self.open_server()
        for pid in ('scheduled-10','scheduled-16'):
            self.assertEqual(self.target(pid)['connection_id'],A)
        self.assertEqual(self.target('scheduled-16',OTHER)['state'],'TARGET_SELECTION_REQUIRED')
        self.target('scheduled-16',None,error='CODEX_CURRENT_CHAT_REQUIRED')
        self.save(B,thread=OTHER)
        self.assertEqual(self.target('scheduled-16',OTHER)['connection_id'],B)
        self.assertEqual(self.target('scheduled-16')['connection_id'],A)
        self.assertEqual(self.calls,[])

        for pid in ('ordinary-first','ordinary-next','scheduled-10','scheduled-13'):
            key=pid+'--draft'
            draft=self.tool(MANAGED,{'action':'create','connection_id':A,'request_key':key,'confirm':True,
                                   'articles':[{'title':'Isolated original','content':'<p>Fixture</p>',
                                                'cover_ref':'b'*48}]})
            self.assertEqual(draft['state'],'CREATED')
            ready=self.tool(MANAGED,{'action':'create_status','connection_id':A,'request_key':key})
            self.assertEqual((ready['state'],ready['request_key']),('CREATED',key))
        self.assertEqual([call[3] for call in self.calls if call[0]=='POST'],
                         [name+'--draft' for name in ('ordinary-first','ordinary-next','scheduled-10','scheduled-13')])

    def test_single_account_no_window_configuration_create_and_publish(self):
        self.bindings = self.bindings[:1]
        self.write_bindings()
        for thread,work in [(OTHER,'isolated-one'),(THREAD,'isolated-two')]:
            self.assertEqual(self.target(work,thread)['connection_id'],A)
            self.assertIsNone(self.view(A,thread)['rule'])
        with patch.object(writes,'_capability_view',return_value={'state':'WECHAT_READ_UNAVAILABLE'}):
            before=self.tool(MANAGED,{'action':'create','connection_id':A,'request_key':'isolated-two--draft',
                                 'confirm':True,'articles':[{'title':'Fixture','cover_ref':'b'*48,'content':'<p>fixture</p>'}]})
            self.assertEqual(before['state'],'WECHAT_READ_UNAVAILABLE')
            self.assertFalse(any(call[0]=='POST' for call in self.calls))
        draft=self.tool(MANAGED,{'action':'create','connection_id':A,'request_key':'isolated-two--draft',
                                 'confirm':True,'articles':[{'title':'Fixture','cover_ref':'b'*48,'content':'<p>fixture</p>'}]})
        self.assertEqual(draft['state'],'CREATED')
        result=self.tool(MANAGED,{'action':'publish_ordinary','connection_id':A,'confirm':True,
            'request_key':'isolated-two--publish','draft_ref':draft['draft_ref'],'expected_projection_sha256':'d'*64,
            'article_count':1})
        self.assertEqual(result['state'],'ACCEPTED',result)
        self.assertEqual([call[1] for call in self.calls if call[0]=='POST'],['/drafts','/publications'])

    def test_old_unassigned_jobs_after_resave_use_the_named_account(self):
        self.save(A)
        path,_,_ = scope.account_context(self.registry,B)
        original = scope.stored
        def offline(other):
            if other==path:
                raise WCEError('CONNECTION_METADATA_LIMIT')
            return original(other)
        jobs = ['scheduled-'+hour for hour in ('01','04','07','10')]
        self.assertEqual(self.target('old-selected-no-dispatch')['connection_id'],A)
        with patch.object(scope,'stored',side_effect=offline):
            for job in jobs:
                self.assertEqual(self.target(job)['state'],'TARGET_CANDIDATES_UNVERIFIED')
            self.tool(scope.TOOL,{'connection_id':A,'action':'remove','expected_revision':1})
            self.save(A)
            info=self.tool(SETUP,{'connection_id':A})
            self.assertTrue(info['associated'] and info['existing_rule'])
            self.assertEqual((info['revision'],info['pending']),(3,[]))
            self.assertEqual(self.target('old-selected-no-dispatch')['connection_id'],A)
            for job in [*jobs,'new-16','new-19']:
                self.assertEqual(self.target(job,connection_id=A)['connection_id'],A)
            self.open_server()
            for job in jobs:
                self.assertEqual(self.target(job)['connection_id'],A)
                self.target(job,connection_id=B,error='WECHAT_DRAFT_TARGET_CHANGED')
        self.assertEqual(self.calls,[])

    def test_outage_unlinked_and_unknown_candidate_are_distinct(self):
        with patch.object(scope,'local_directory',return_value=nullcontext(DirectoryFixture())):
            self.save(B,mode='project',project_id=PROJECT)
        unavailable = self.target('fixture-outage',error='CODEX_DIRECTORY_UNAVAILABLE')
        self.assertIn('无法核对 Codex 项目目录',unavailable['recovery'])
        self.assertFalse(self.view(B)['project_directory_verified'])
        self.save(A)
        self.assertEqual(self.target('fixture-a-known')['connection_id'],A)
        with patch.object(scope,'local_directory',return_value=nullcontext(DirectoryFixture())):
            self.assertEqual(self.target('fixture-a-known')['connection_id'],A)
            self.assertEqual(self.target('fixture-ambiguous')['state'],'TARGET_SELECTION_REQUIRED')
        self.assertEqual(self.target('fixture-ambiguous')['connection_id'],A)
        self.assertEqual(self.view(A)['pending_productions'],[])
        self.target('fixture-unlinked',None,error='CODEX_CURRENT_CHAT_REQUIRED')
        original = scope.account_context
        with patch.object(scope,'account_context',side_effect=lambda registry,cid:
              original(registry,cid) if cid==A else self.unavailable_candidate()):
            self.assertEqual(self.target('fixture-unrelated-unknown')['state'],'TARGET_CANDIDATES_UNVERIFIED')
        self.save(A,thread=OTHER)
        with patch.object(scope,'account_context',side_effect=lambda registry,cid:
              original(registry,cid) if cid==A else self.unavailable_candidate()):
            result = self.target('fixture-candidate-unverified')
            self.assertEqual(result['state'],'TARGET_CANDIDATES_UNVERIFIED')
            self.assertIn('部分账号',result['recovery'])
        self.assertEqual(self.calls,[])

    @staticmethod
    def unavailable_candidate():
        raise WCEError('WECHAT_COMPONENT_RESPONSE_INVALID')

    def test_saved_single_project_thread_recovers_original_source_and_key_only_by_explicit_action(self):
        pid,key = 'legacy-production', 'legacy-production--draft'
        with patch.object(scope,'local_directory',return_value=nullcontext(DirectoryFixture())):
            self.save(A,mode='threads',project_id=PROJECT,thread_ids=[THREAD])
            with scope.host_call({'threadId':THREAD}):
                original = scope.require_source(self.registry,A)
        path,_,_ = scope.account_context(self.registry,A)
        old = scope.stored(path)
        legacy = {'revision':old['revision'],'rule':old['rule']}
        atomic_write(path,legacy)
        _,choice = _paths(self.registry,original,pid)
        original_choice = {'source':original,'root':['managed_draft',key]}
        atomic_write(choice,original_choice)
        origins = Origins(self.registry,A)
        origins.put('create_key',[5,key],original)
        self.unknown.add((APPS[0],key))

        self.target(pid,error='CODEX_LEGACY_CHAT_RECOVERY_REQUIRED')
        self.target('new-before-recovery',error='CODEX_LEGACY_CHAT_RECOVERY_REQUIRED')
        view = self.view(A)
        self.assertTrue(view['can_recover_current'])
        self.assertFalse(self.view(A,OTHER)['can_recover_current'])
        recovery = {'action':'recover_current','connection_id':A,'expected_revision':old['revision']}
        self.tool(scope.TOOL,recovery,OTHER,error='CODEX_LEGACY_CHAT_RECOVERY_UNAVAILABLE')
        self.tool(scope.TOOL,recovery | {'expected_revision':0},error='CODEX_SCOPE_CHANGED_RELOAD')
        self.assertEqual(self.calls,[])
        self.tool(scope.TOOL,recovery)
        self.open_server()
        self.assertEqual(self.view(A)['membership'],'RECOVERED_CURRENT')
        self.assertEqual(self.target(pid)['connection_id'],A)
        self.assertEqual(self.target('authorized-next-work')['connection_id'],A)
        self.assertEqual(self.target('other-work',OTHER)['state'],'TARGET_SELECTION_REQUIRED')
        self.assertEqual(scope.stored(path)['revision'],legacy['revision'])
        self.assertEqual(scope.stored(path)['rule'],legacy['rule'])
        self.assertEqual({k:read_optional(choice)[k] for k in original_choice},original_choice)
        self.assertEqual(self.calls,[])
        status = self.tool(MANAGED,{'action':'create_status','connection_id':A,'request_key':key})
        self.assertEqual(status['request_key'],key)
        self.assertEqual(self.calls,[('GET','/drafts',APPS[0],key)])
        self.assertEqual(origins.get('create_key',[5,key]),original)

        departed = DirectoryFixture()
        departed.threads = lambda project=None, ids=None: []
        with patch.object(scope,'local_directory',return_value=nullcontext(departed)):
            self.target(pid,error='CODEX_CHAT_OUTSIDE_ACCOUNT_SCOPE')
        self.bindings[0]['generation'] += 1
        self.write_bindings()
        self.target(pid,error='CODEX_SCOPE_AUTHORITY_CHANGED')
        self.tool(scope.TOOL,recovery,error='CODEX_SCOPE_AUTHORITY_CHANGED')

    def test_legacy_recovery_never_converts_whole_project_or_multiple_threads(self):
        for rule in ({'mode':'project','project_id':PROJECT},
                     {'mode':'threads','project_id':PROJECT,'thread_ids':[THREAD,OTHER]}):
            with patch.object(scope,'local_directory',return_value=nullcontext(DirectoryFixture())):
                self.save(A,**rule)
            self.target('fixture-existing-scope',error='CODEX_DIRECTORY_UNAVAILABLE')
            view = self.view(A)
            self.assertFalse(view['can_recover_current'])
            self.tool(scope.TOOL,{'action':'recover_current','connection_id':A,
                                 'expected_revision':view['revision']},error='CODEX_LEGACY_CHAT_RECOVERY_UNAVAILABLE')
        self.assertEqual(self.calls,[])

    def test_unreadable_second_explicit_rule_blocks_fresh_targets_and_write_but_not_original_choice(self):
        self.save(A)
        existing = 'chosen-before-b'
        self.assertEqual(self.target(existing)['connection_id'],A)
        self.save(B)
        path_b,_,_ = scope.account_context(self.registry,B)
        read_original = scope.stored

        def stored(path):
            if path==path_b:
                raise WCEError('CONNECTION_METADATA_LIMIT')
            return read_original(path)

        with patch.object(scope,'stored',side_effect=stored):
            self.assertEqual(self.target(existing)['connection_id'],A)
            for pid in ('ambiguous-new-one','ambiguous-new-two'):
                self.assertEqual(self.target(pid)['state'],'TARGET_CANDIDATES_UNVERIFIED')
                self.tool(MANAGED,{'action':'create','connection_id':A,'request_key':pid+'--draft',
                                   'confirm':True,'articles':[{'title':'Isolated blocked draft',
                                      'content':'<p>Fixture</p>','cover_ref':'b'*48}]},
                          error='CODEX_TARGET_CANDIDATES_UNVERIFIED')
            self.assertEqual(self.calls,[])
        saved_b = read_original(path_b)
        atomic_write(path_b,{'revision':saved_b['revision'],'rule':{'mode':'project','project_id':None,'threads':[]}})
        self.assertEqual(self.target('malformed-rule')['state'],'TARGET_CANDIDATES_UNVERIFIED')
        atomic_write(path_b,saved_b)
        for pid in ('ambiguous-new-one','ambiguous-new-two'):
            self.assertEqual(self.target(pid)['state'],'TARGET_SELECTION_REQUIRED')
        self.choose(B,'ambiguous-new-one')
        self.assertEqual(self.target('ambiguous-new-one')['connection_id'],B)
        self.assertEqual(self.target('ambiguous-new-two')['state'],'TARGET_SELECTION_REQUIRED')
        self.assertEqual(self.target(existing)['connection_id'],A)
        self.assertEqual(self.calls,[])

    def test_legacy_scope_pinned_without_renumbering_and_new_authority_requires_review(self):
        self.save(A)
        path, _, _ = scope.account_context(self.registry,A)
        old = scope.stored(path)
        atomic_write(path,{field:old[field] for field in ('revision','rule')})
        first = self.target('fixture-legacy-1')
        self.assertEqual(first['connection_id'],A)
        self.assertEqual(scope.stored(path)['revision'],old['revision'])
        self.assertIn('authority',scope.stored(path))
        self.bindings[0]['generation'] += 1
        self.write_bindings()
        self.assertEqual(self.view(A)['membership'],'AUTHORITY_CHANGED')
        self.target('fixture-legacy-1',error='CODEX_SCOPE_AUTHORITY_CHANGED')
        self.target('fixture-generation-2',error='CODEX_SCOPE_AUTHORITY_CHANGED')
        self.save(A)
        self.assertEqual(self.target('fixture-generation-2')['connection_id'],A)
        self.target('fixture-legacy-1',error='WECHAT_DRAFT_TARGET_CHANGED')
        self.bindings[0]['funcInfo'] = [7]
        self.write_bindings()
        self.target('fixture-permission-reduced',error='CODEX_SCOPE_AUTHORITY_CHANGED')
        self.bindings[0]['state'] = 'REVOKED'
        self.write_bindings()
        self.assertEqual(self.target('fixture-revoked')['state'],'TARGET_SELECTION_REQUIRED')
        self.target('fixture-revoked',connection_id=A,error='CONNECTION_NOT_BOUND')
        self.target('fixture-generation-2',error='CODEX_SCOPE_AUTHORITY_CHANGED')
        self.assertEqual(self.calls,[])

    def test_opt_in_group_start_keeps_existing_once_only_behavior(self):
        from wce import own_production_rules_protocol as rules, wechat_default_broadcast as automatic
        self.save(A)
        with patch.object(rules,'production_snapshot',return_value={'broadcast_grouping':'full_eight'}), \
             patch.object(automatic,'begin_batch') as begin:
            self.target('explicit-new-group',full_eight=True)
            self.target('explicit-new-group',full_eight=True)
            self.assertEqual(begin.call_count,1)
            self.assertEqual(begin.call_args.args[2],'explicit-new-group')
            self.save(B)
            self.assertEqual(self.target('old-pending-group')['state'],'TARGET_SELECTION_REQUIRED')
            current = self.view(B)
            self.tool(scope.TOOL,{'connection_id':B,'action':'remove','expected_revision':current['revision']})
            recovered=self.target('old-pending-group',full_eight=True)
            self.assertEqual(recovered['connection_id'],A)
            self.assertEqual(begin.call_count,1)
        self.assertEqual(self.calls,[])

    def test_old_pending_and_unknown_receipt_stay_on_original_account_and_key(self):
        self.save(A)
        self.save(B)
        pid = 'fixture-pending-original'
        self.assertEqual(self.target(pid)['state'],'TARGET_SELECTION_REQUIRED')
        self.assertEqual(self.view(A)['pending_productions'],[{'production_id':pid}])
        self.choose(A,pid)
        self.choose(B,pid,error='WECHAT_DRAFT_TARGET_CHANGED')
        key = pid+'--draft'
        args = {'action':'create','connection_id':B,'request_key':key,'confirm':True,
                'articles':[{'title':'Isolated original','content':'<p>Fixture</p>','cover_ref':'b'*48}]}
        self.tool(MANAGED,args,error='WECHAT_DRAFT_TARGET_CHANGED')
        self.assertEqual(self.calls,[])
        reply = self.tool(MANAGED,args | {'connection_id':A})
        self.assertEqual(reply['state'],'RESULT_UNKNOWN',reply)
        self.open_server()
        self.assertEqual(self.target(pid)['connection_id'],A)
        duplicate = self.tool(MANAGED,args | {'connection_id':A})
        self.assertEqual(duplicate['state'],'WECHAT_READ_UNAVAILABLE')
        self.tool(MANAGED,{'action':'create_status','connection_id':A,'request_key':key})
        self.assertEqual([call for call in self.calls if call[0]=='POST'],[('POST','/drafts',APPS[0],key)])
        self.assertEqual(self.calls[-1],('GET','/drafts',APPS[0],key))
        with scope.host_call({'threadId':THREAD}):
            source = scope.require_source(self.registry,A)
        _,selection = _paths(self.registry,source,pid)
        self.assertEqual(read_optional(selection)['root'],['managed_draft',key])
