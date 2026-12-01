"""Regression coverage for the cards registered by the production MCP entry."""
from contextlib import nullcontext
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from wce import wechat_authorized_drafts as drafts, wechat_codex_scope as scope
from wce import wechat_daily_delivery as daily, wechat_managed_write as writes
from wce import wechat_saved_audience as audience
from wce.own_connection_tools import ConnectionRouter
from wce.own_plugin import PersonalStdioServer
from wce.wechat_component_binding import _cid
from wce.wechat_daily_cards import SETUP, SETUP_URI
from wce.wechat_daily_group_card import CLICK, OPEN, URI
from wce.wechat_daily_retraction import ROUTE as RETRACT


class ReleaseCards(unittest.TestCase):
    thread = '11111111-1111-4111-8111-111111111111'
    other = '22222222-2222-4222-8222-222222222222'
    version = 'b' * 64
    projection = 'c' * 64
    ref = 'a' * 48
    app = 'wx1234567890abcdef'
    app_b = 'wxfedcba0987654321'

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix='release-cards-')))
        self.launch = root / 'connections.json'
        self.server = PersonalStdioServer(ConnectionRouter(registry=self.launch))
        self.addCleanup(self.server._close_services)
        self.cards = self.server._daily_cards
        self.cid = _cid(self.app)
        self.other_account = _cid(self.app_b)
        self.cached = {'rows':[
            {'appid':app,'generation':5,'funcInfo':[2,7,11],'state':'ACTIVE'}
            for app in (self.app,self.app_b)]}
        self.writes = []
        self.serial = 0
        self.enabled = False
        self.read_only = False
        self.draft_unavailable = False
        self.delivered = False
        self.conflict = False
        self.existing_retraction = False
        self.preview_key = None
        self.send_key = None
        self.retraction_key = None
        self.enterContext(patch.object(self.cards.binding,'root',root))
        self.enterContext(patch.object(self.cards.binding,'_cache',return_value=self.cached))
        self.enterContext(patch.object(self.cards.binding,'overview',return_value=[
            {'connection_id':self.cid,'presentation':{'display_name':'隔离公众号甲'}},
            {'connection_id':self.other_account,'presentation':{'display_name':'隔离公众号乙'}}]))
        self.enterContext(patch.object(self.cards.product,'call',side_effect=self.product))
        self.enterContext(patch.object(scope,'require_source',return_value=None))
        self.enterContext(patch.object(scope,'authorized_write',side_effect=lambda *a:nullcontext()))
        self.enterContext(patch.object(scope,'manage',return_value={
            'revision':0,'rule':None,'pending_productions':[]}))
        self.enterContext(patch.object(audience,'preferences',return_value={
            'state':'OBSERVED','audience_availability':'AVAILABLE','audience_saved':True,
            'audience':{'kind':'ALL_FOLLOWERS'},'options':{'all':True,'tags':[{'id':83,'name':'课程读者'}]}}))
        self.enterContext(patch.object(writes,'_request',side_effect=self.request))
        self.rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},
                               'clientInfo':{'name':'release test','version':'1'}})
        self.server.dispatch({'jsonrpc':'2.0','method':'notifications/initialized'})

    def rpc(self, method, params=None):
        self.serial += 1
        response = self.server.dispatch({'jsonrpc':'2.0','id':self.serial,'method':method,'params':params or {}})
        self.assertIn('result',response,response)
        return response['result']

    def tool(self, name, args, thread=thread, *, error=None):
        result = self.rpc('tools/call',{'name':name,'arguments':args,
                          **({'_meta':{'threadId':thread}} if thread else {})})
        if error:
            self.assertTrue(result['isError'], result)
            self.assertIn(error,result['content'][0]['text'])
            return result
        self.assertFalse(result.get('isError'),result)
        return result

    def open(self, connection=None):
        response = self.tool(OPEN,{'connection_id':connection or self.cid,'draft_ref':self.ref})
        return response['structuredContent'], response['_meta']['panel_handle']

    def click(self, handle, action, **args):
        return self.tool(CLICK,{'handle':handle,'action':action,**args})['structuredContent']

    def product(self, tool, args):
        self.assertEqual(tool,drafts.TOOL)
        if self.draft_unavailable:
            return {'state':'WECHAT_READ_UNAVAILABLE'}
        return {'state':'OBSERVED','draft_ref':self.ref,'connection_id':args['connection_id'],
                'grant_generation':5,'document_version':self.version,'expected_projection_sha256':self.projection,
                'article_count':8,'articles':[{'title':f'第{i}篇试用标题'} for i in range(1,9)]}

    def request(self, binding, linked, path, **opts):
        route = urlsplit(path)
        keys = parse_qs(route.query)
        gen = linked['generation']
        app = linked['appid']
        payload = json.loads(opts['data']) if opts.get('method')=='POST' else None
        if payload:
            self.writes.append((app, route.path, payload))
        key = keys.get('request_key',[None])[0]
        flag = {'enabled':True,'permission':True,'read':True,'write':True}
        if route.path=='/capabilities':
            return 200,{'state':'OBSERVED','generation':gen,'operator_actions':{
                name:flag for name in ('broadcast_recipient','broadcast_preview','daily_targeted_preview',
                                       'daily_manual_broadcast','daily_broadcast_policy')} |
                {'daily_group_retraction':{**flag,'enabled':not self.existing_retraction,'write':not self.existing_retraction}}}
        if route.path==daily.POLICY:
            return 200,{'state':'OBSERVED','generation':gen,'mode':'MANUAL','enabled':self.enabled,'revision':'d'*64,
                        'read_only':self.read_only}
        if route.path=='/operations/broadcast-recipient':
            return 200,{'state':'OBSERVED','recipient_ref':'e'*48}
        if route.path=='/operations/broadcast-preview':
            if payload:
                self.preview_key=payload['request_key']
            return 200,{'state':'ACCEPTED','request_key':payload['request_key'] if payload else key}
        if route.path==daily.MANUAL:
            if payload:
                self.send_key=payload['request_key']
                return 503,{}
            if key is not None:
                return 200,{'state':'UNKNOWN','request_key':key}
            return 200,{'state':'READY','draft_ref':self.ref,'expected_version':self.version,
                        'expected_projection_sha256':self.projection,'policy_revision':'d'*64,
                        'audience':{'kind':'ALL_FOLLOWERS','label':'全部关注者','selection_revision':'9'*64}}
        if route.path=='/operations/group-status':
            job = {'request_key':'fixture-delivery','attempt_id':'7'*48,'state':'BROADCAST_SENT',
                   'msg_id':'1000000007','article_count':8,
                   'completion':{'source':'SIGNED_WECHAT_CALLBACK','conflict':self.conflict,
                                 'status':'send success','counts':[10,None,0,0]}}
            return 200,{'state':'OBSERVED','draft_ref':self.ref,'generation':gen,'registration':{
                'state':'REGISTERED' if self.delivered else 'NO_SITE_REGISTRATION','unlinked_receipts':0,
                'coverage':'SITE_DRAFT_NOTIFY_LEDGER_ONLY','attempts':[job] if self.delivered else []}}
        if route.path==RETRACT:
            if payload:
                self.retraction_key=payload['request_key']
                return 503,{}
            row={'draft_ref':self.ref,'scope':'ONE_TIME_ORIGINAL_GROUP','request_key':'fixture-retract','article_count':8}
            prior={'request_key':'fixture-retract','article_count':8,'state':'OBSERVED','readback':'MATCH',
                   'readback_source':'OFFICIAL_MASS_STATUS'}
            if key:
                return 200,prior if keys.get('verify')==['1'] else {**prior,'state':'UNKNOWN'}
            if self.existing_retraction:
                return 200,{**row,'state':'ALREADY_REQUESTED','result':prior}
            return 200,{**row,'state':'READY','expected_retraction':'8'*64}
        raise AssertionError(path)

    def test_registration_and_host_bound_panels(self):
        listed = {item['name']:item for item in self.rpc('tools/list')['tools']}
        self.assertEqual(listed[CLICK]['_meta']['ui']['visibility'],['app'])
        self.assertEqual(listed[OPEN]['_meta']['ui']['resourceUri'],URI)
        resources = {item['uri'] for item in self.rpc('resources/list')['resources']}
        self.assertTrue({URI,SETUP_URI} <= resources)
        for uri in (URI,SETUP_URI):
            self.assertIn('data-account-name',self.rpc('resources/read',{'uri':uri})['contents'][0]['text'])
        self.tool(OPEN,{'connection_id':self.cid,'draft_ref':self.ref},thread=None,
                  error='CODEX_CURRENT_CHAT_REQUIRED')
        a, handle = self.open()
        b, _ = self.open(self.other_account)
        self.assertEqual((a['account_name'],b['account_name']),('隔离公众号甲','隔离公众号乙'))
        self.assertEqual(a['article_titles'],[f'第{i}篇试用标题' for i in range(1,9)])
        self.assertEqual(a['daily_delivery']['manual']['state'],'PUSH_DISABLED')
        self.tool(SETUP,{'connection_id':self.cid})
        self.tool(CLICK,{'action':'open','handle':handle},self.other,error='OPEN_DAILY_ACCOUNT_SETTINGS')
        self.assertEqual(self.click(handle,'open')['account_name'],'隔离公众号甲')
        self.cached['rows'][0]['generation']=6
        self.tool(CLICK,{'action':'open','handle':handle},error='GRANT_CHANGED')
        self.assertEqual(self.writes,[])

    def test_preview_manual_original_key_and_unknown(self):
        self.enabled=True
        first, handle = self.open()
        self.assertEqual(first['daily_delivery']['manual']['state'],'OFFICIAL_PREVIEW_REQUIRED')
        result = self.click(handle,'manual_dispatch',document_version=self.version,delivery_revision='1'*64,confirm=True)
        self.assertEqual(result['state'],'OFFICIAL_PREVIEW_REQUIRED')
        self.assertEqual(self.writes,[])
        self.click(handle,'preview',review_revision=first['review_revision'])
        self.click(handle,'preview',review_revision=first['review_revision'])
        self.read_only=True
        result = self.click(handle,'open')
        self.assertEqual(result['daily_delivery']['manual']['state'],'PUSH_DISABLED')
        self.read_only=False
        result = self.click(handle,'open')
        rev = result['daily_delivery']['manual']['revision']
        for _ in range(2):
            result = self.click(handle,'manual_dispatch',document_version=self.version,delivery_revision=rev,
                                confirm=True,manual_audience='TAG',tag_id=83)
            self.assertIn(result['state'],('UNKNOWN','RESULT_UNKNOWN'))
        self.assertEqual([row[:2] for row in self.writes],
                         [(self.app,'/operations/broadcast-preview'),(self.app,daily.MANUAL)])
        self.assertEqual(self.writes[1][2]['audience'],'TAG')
        self.assertEqual(self.writes[1][2]['tag_id'],83)
        self.assertEqual(self.writes[1][2]['request_key'],self.send_key)

    def test_receipts_after_draft_disappears_and_retraction(self):
        self.delivered=True
        self.draft_unavailable=True
        record, handle = self.open()
        self.assertEqual(record['state'],'GROUP_STATUS_AVAILABLE')
        attempt = record['group_status']['broadcast']['attempts'][0]
        self.assertEqual(attempt['completion']['counts'],{'TotalCount':10,'SentCount':0,'ErrorCount':0})
        self.conflict=True
        record = self.click(handle,'open')
        self.assertNotIn('counts',record['group_status']['broadcast']['attempts'][0]['completion'])
        self.assertEqual(record['retraction']['state'],'UNAVAILABLE')
        self.conflict=False
        record = self.click(handle,'open')
        revision = record['retraction']['revision']
        for _ in range(2):
            result = self.click(handle,'retract',retraction_revision=revision,confirm=True)
            self.assertEqual(result['state'],'UNKNOWN')
        self.assertEqual(self.click(handle,'verify')['readback_source'],'OFFICIAL_MASS_STATUS')
        self.assertEqual([row[1] for row in self.writes],[RETRACT])

    def test_existing_retraction_is_readable_after_write_is_closed(self):
        self.delivered=True
        self.draft_unavailable=True
        self.existing_retraction=True
        record, handle = self.open()
        self.assertEqual(record['retraction']['state'],'OBSERVED')
        self.assertEqual(self.click(handle,'verify')['state'],'OBSERVED')
        self.assertEqual(self.writes,[])
