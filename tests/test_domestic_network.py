from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import subprocess
import sys
from threading import Thread
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request
import tempfile

from wce.contracts import Secret, WCEError
from wce.domestic_network import _file, open_for, preference
from wce.douyin_auth import Broker
from wce.douyin_studio_broker import StudioClient
from wce.openahoy_mcp_status import NETWORK, OpenAhoyMCPStatus, _NoRedirect
from wce.own_connection_policy import atomic_write
from wce.wechat_authorized_drafts import read as read_drafts
from wce.wechat_component_binding import WECHAT, WorkspaceBroker
from wce.wechat_managed_write import _request as managed_request


class DomesticNetwork(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.registry = Path(folder.name)/'connections.json'

    def serve(self, responder):
        calls = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def route(self):
                if self.command == 'POST':
                    self.rfile.read(int(self.headers['Content-Length']))
                calls.append((self.command, self.path))
                payload = responder(self)
                self.wfile.write(payload)

            do_GET = do_POST = route

        http = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        worker = Thread(target=http.serve_forever, kwargs={'poll_interval':0.02}, daemon=True)
        worker.start()
        self.addCleanup(http.server_close)
        self.addCleanup(worker.join, 1)
        self.addCleanup(http.shutdown)
        return f'http://127.0.0.1:{http.server_port}', calls

    def test_app_routes_are_persistent_and_workspace_isolated(self):
        router = OpenAhoyMCPStatus(None, registry=self.registry)
        self.assertEqual(router.call(NETWORK, {'platform_id':WECHAT})['mode'], 'DIRECT')
        self.assertFalse(_file(self.registry).exists())
        with ThreadPoolExecutor() as pool:
            changes = [pool.submit(router.call, NETWORK, {'platform_id':lane,'mode':'DIRECT'})
                       for lane in (WECHAT,'douyin')]
            self.assertEqual([change.result()['mode'] for change in changes], ['DIRECT','DIRECT'])
        reopened = OpenAhoyMCPStatus(None, registry=self.registry)
        self.assertEqual(reopened.call(NETWORK, {'platform_id':WECHAT})['mode'], 'DIRECT')
        self.assertEqual(reopened.call(NETWORK, {'platform_id':'douyin'})['mode'], 'DIRECT')
        self.assertEqual(preference(self.registry.with_name('other.json'), WECHAT), 'DIRECT')
        self.assertEqual(reopened.call(NETWORK, {'platform_id':WECHAT, 'mode':'SYSTEM'})['mode'], 'SYSTEM')
        self.assertEqual(reopened.call(NETWORK, {'platform_id':'douyin'})['mode'], 'DIRECT')
        self.assertEqual(OpenAhoyMCPStatus(None, registry=self.registry).call(
            NETWORK, {'platform_id':WECHAT})['mode'], 'SYSTEM')
        self.assertEqual(json.loads(_file(self.registry).read_text())['modes'][WECHAT], 'SYSTEM')
        xhs = {'platform_id':'xiaohongshu'}
        self.assertEqual(reopened.call(NETWORK, xhs)['mode'], 'DIRECT')
        legacy_bytes = _file(self.registry).read_bytes()
        self.assertEqual(reopened.call(NETWORK, dict(xhs,mode='SYSTEM'))['mode'], 'SYSTEM')
        self.assertEqual(_file(self.registry).read_bytes(), legacy_bytes)
        self.assertEqual(json.loads(_file(self.registry,browser=True).read_bytes())['modes'],
                         {'xiaohongshu':'SYSTEM'})
        self.assertEqual(OpenAhoyMCPStatus(None, registry=self.registry).call(NETWORK, xhs)['mode'], 'SYSTEM')
        self.assertEqual(reopened.call(NETWORK, {'platform_id':'douyin'})['mode'], 'DIRECT')
        self.assertEqual(OpenAhoyMCPStatus(None, registry=self.registry.with_name('other.json')).call(
            NETWORK, xhs)['mode'], 'DIRECT')
        for args in ({'platform_id':'x', 'mode':'DIRECT'}, {'platform_id':WECHAT,'mode':'PROXY'},
                     {'platform_id':WECHAT,'url':'https://example.com'}):
            with self.assertRaises(WCEError):
                reopened.call(NETWORK,args)

    def test_actual_brokers_use_chosen_path_and_never_retry(self):
        def responder(path):
            def send(request):
                request.send_response(200)
                request.end_headers()
                return ('{"state":"'+path+'","status":"'+path+'"}').encode()
            return send

        target, target_calls = self.serve(responder('ORIGIN'))
        proxy, proxy_calls = self.serve(responder('PROXY'))
        wechat = WorkspaceBroker(registry=self.registry)
        douyin = Broker(base=target, registry=self.registry)
        with (patch('urllib.request.getproxies', return_value={'http':proxy}),
              patch('urllib.request.proxy_bypass', return_value=False),
              patch('wce.wechat_component_binding.BASE', target)):
            self.assertEqual(wechat.request('status', Secret('fixture'))[1]['state'], 'ORIGIN')
            self.assertEqual(douyin.request('status', {}, 'fixture')['status'], 'ORIGIN')
            preference(self.registry,'douyin','SYSTEM')
            self.assertEqual(wechat.request('status', Secret('fixture'))[1]['state'], 'ORIGIN')
            self.assertEqual(douyin.request('status', {}, 'fixture')['status'], 'PROXY')
            preference(self.registry,'douyin','DIRECT')
            self.assertEqual(douyin.request('status', {}, 'fixture')['status'], 'ORIGIN')
            preference(self.registry,WECHAT,'SYSTEM')
            self.assertEqual(wechat.request('status', Secret('fixture'))[1]['state'], 'PROXY')
        self.assertEqual(target_calls, [('GET','/status'),('POST','/status'),('GET','/status'),('POST','/status')])
        self.assertEqual(len(proxy_calls),2)
        self.assertTrue(all(address==target+'/status' for _,address in proxy_calls))

    def test_direct_keeps_redirect_refusal_and_invalid_configuration_stops_send(self):
        def redirect(request):
            request.send_response(302)
            request.send_header('Location', '/different')
            request.end_headers()
            return b''

        target, calls = self.serve(redirect)
        preference(self.registry,'douyin','DIRECT')
        opener = open_for(self.registry,'douyin',_NoRedirect)
        with self.assertRaises(HTTPError) as error:
            opener(Request(target+'/first'), timeout=2)
        self.assertEqual(error.exception.code,302)
        error.exception.close()
        atomic_write(_file(self.registry), {'schema':1,'modes':{'douyin':'BROKEN'}})
        with self.assertRaisesRegex(WCEError,'PLATFORM_NETWORK_STATE_INVALID'):
            opener(Request(target+'/second'), timeout=2)
        self.assertEqual(calls,[('GET','/first')])

    def test_wechat_account_broker_reads_and_writes_share_only_its_route(self):
        def respond(request):
            request.send_response(200)
            request.end_headers()
            return b'{"total_count":0,"item_count":0,"items":[]}'

        target, target_calls = self.serve(respond)
        proxy, proxy_calls = self.serve(respond)
        account = {'appid':'wx'+'a'*16,'generation':9}
        binding = SimpleNamespace(registry=self.registry,proof=SimpleNamespace(read=lambda:Secret('fixture')))
        arguments = {'action':'list','connection_id':'fixture-connection'}
        with (patch('urllib.request.getproxies',return_value={'http':proxy}),
              patch('urllib.request.proxy_bypass',return_value=False),
              patch('wce.wechat_authorized_drafts.HOST',target),
              patch('wce.wechat_managed_write.HOST',target)):
            preference(self.registry,WECHAT,'SYSTEM')
            self.assertEqual(read_drafts(binding,account,arguments)['state'],'OBSERVED')
            preference(self.registry,WECHAT,'DIRECT')
            self.assertEqual(read_drafts(binding,account,arguments)['state'],'OBSERVED')
            self.assertEqual(managed_request(binding,account,'/drafts',method='POST',data=b'{}')[0],200)
        self.assertEqual([method for method,_ in target_calls],['GET','POST'])
        self.assertEqual([method for method,_ in proxy_calls],['GET'])

    def test_douyin_studio_json_and_media_use_the_same_route(self):
        def responder(request):
            if request.command == 'POST':
                request.send_response(200)
                request.end_headers()
                return b'{"status":"ACTIVE"}'
            self.assertEqual(request.headers['Range'], 'bytes=0-3')
            request.send_response(206)
            request.send_header('Content-Type', 'video/quicktime')
            request.send_header('Content-Range', 'bytes 0-3/4')
            request.end_headers()
            return b'clip'

        target, origin_calls = self.serve(responder)
        proxy, proxy_calls = self.serve(responder)
        studio = StudioClient(SimpleNamespace(broker=Broker(base=target, registry=self.registry)))
        ref, digest = 'a'*32, 'b'*64
        media = f'{target}/studio/review/{ref}/42/{digest}.mov'
        with (patch('urllib.request.getproxies', return_value={'http':proxy}),
              patch('urllib.request.proxy_bypass', return_value=False)):
            for mode in (None, 'SYSTEM'):
                if mode:
                    preference(self.registry, 'douyin', mode)
                self.assertEqual(studio.request('/capabilities', {}, 'fixture')['status'], 'ACTIVE')
                self.assertEqual(studio.review(media, ref, 0, 4), (4, b'clip', 'video/quicktime'))
        self.assertEqual([m for m,_ in origin_calls], ['POST','GET'])
        self.assertEqual([m for m,_ in proxy_calls], ['POST','GET'])

    def test_subprocess_reads_workspaces_explicit_mode_without_inheriting_an_opener(self):
        def origin_reply(request):
            request.send_response(200)
            request.end_headers()
            return b'{"status":"ORIGIN"}'

        def proxy_reply(request):
            request.send_response(200)
            request.end_headers()
            return b'{"status":"PROXY"}'

        target, origin_calls = self.serve(origin_reply)
        proxy, proxy_calls = self.serve(proxy_reply)
        command = (
            'from pathlib import Path; import sys; '
            'from wce.douyin_auth import Broker; '
            'print(Broker(base=sys.argv[1],registry=Path(sys.argv[2])).request("status", {}, "fixture")["status"])'
        )
        environment = {key: value for key, value in os.environ.items() if not key.lower().endswith('_proxy')}
        environment['http_proxy'] = proxy
        outcomes = []
        for mode in ('DIRECT', 'SYSTEM'):
            preference(self.registry, 'douyin', mode)
            child = subprocess.run([sys.executable, '-B', '-c', command, target, str(self.registry)],
                                   capture_output=True, text=True, check=True, timeout=8, env=environment)
            outcomes.append(child.stdout.strip())
        self.assertEqual(outcomes, ['ORIGIN', 'PROXY'])
        self.assertEqual(origin_calls, [('POST', '/status')])
        self.assertEqual(proxy_calls, [('POST', target+'/status')])
