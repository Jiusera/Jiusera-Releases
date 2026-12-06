"""Regress disconnect recovery at the actual HTTP response boundary."""
from contextlib import contextmanager
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
from threading import Thread
import time
from unittest import TestCase
from unittest.mock import patch
from urllib.request import ProxyHandler, Request, build_opener
from zipfile import ZipFile, ZipInfo

from wce.contracts import WCEError
from wce import own_update_install as install

VERSION = '0.7.138'
REVISION = 'b'*40
FILENAME = 'openahoy-0.7.138-macos-arm64.zip'
OFFICIAL = f'https://github.com/Jiusera/Jiusera-Releases/releases/download/v{VERSION}/{FILENAME}'
TAG = '"fixture-etag"'
CUT = 3000


def package():
    files = {'plugin.json': json.dumps({'name':'wechat-ecosystem','version':VERSION}).encode(),
             'scripts/wce_mcp.sh': b'#!/bin/sh\nexit 0\n', 'data': b'z'*(24*1024)}
    manifest = json.dumps({'schema':1,'files':{key:sha256(raw).hexdigest() for key,raw in files.items()}}).encode()
    output = BytesIO()
    with ZipFile(output, 'w') as archive:
        for name, value in (files | {'package-manifest.json':manifest}).items():
            entry = ZipInfo('wechat-ecosystem/'+name)
            entry.create_system = 3
            entry.external_attr = (0o100700 if name.endswith('.sh') else 0o100600) << 16
            archive.writestr(entry, value)
    asset = output.getvalue()
    return asset, {'size':len(asset), 'sha256':sha256(asset).hexdigest(),
                   'package_manifest_sha256':sha256(manifest).hexdigest(), 'payload_count':len(files)}


def answer(request, body, *, status=200, size=None, extent=None, etag=TAG, disconnect=False):
    request.send_response(status)
    request.send_header('Content-Length',str(len(body) if size is None else size))
    if extent is not None:
        request.send_header('Content-Range',extent)
    if etag is not None:
        request.send_header('ETag',etag)
    request.end_headers()
    request.wfile.write(body)
    request.wfile.flush()
    if disconnect:
        request.connection.shutdown(socket.SHUT_RDWR)


class UpdateDownload(TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name).resolve()
        self.asset,self.metadata = package()
        self.calls, self.progress = [], []

    @contextmanager
    def provider(self, handle):
        calls = self.calls
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass
            def do_GET(self):
                calls.append((self.headers.get('Range'),self.headers.get('If-Range')))
                handle(self,len(calls))
        server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
        worker = Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True)
        worker.start()
        endpoint = f'http://127.0.0.1:{server.server_port}/asset'
        http = build_opener(ProxyHandler({}))
        class TestTransport:
            def open(_, req, *, timeout):
                assert req.full_url == OFFICIAL
                assert req.get_header('Accept-encoding') == 'identity'
                return http.open(Request(endpoint,headers=dict(req.header_items())),timeout=timeout)
        try:
            with patch.object(install,'official_release',return_value=(
                    self.metadata,REVISION,'Jiusera/Jiusera-Releases',1)), \
                 patch.object(install,'build_opener',return_value=TestTransport()):
                yield
        finally:
            server.shutdown()
            server.server_close()
            worker.join(1)

    def release(self):
        return install.release(VERSION,REVISION,self.folder,
            lambda phase,**fields:self.progress.append((phase,fields)))

    def cutoff(self, request, *, poison=False):
        body = b'!'*CUT if poison else self.asset[:CUT]
        answer(request,body,size=len(self.asset),disconnect=True)

    def test_disconnected_response_resumes_using_exact_prefix_and_strong_etag(self):
        def respond(req, index):
            if index == 1:
                self.cutoff(req)
            else:
                answer(req,self.asset[CUT:],status=206,extent=f'bytes {CUT}-{len(self.asset)-1}/{len(self.asset)}')
        with self.provider(respond):
            target, manifest = self.release()
        self.assertEqual(self.calls,[(None,None),(f'bytes={CUT}-',TAG)])
        self.assertIn(('DOWNLOADING',{'downloaded':CUT,'total':len(self.asset),'recovering':True}),self.progress)
        self.assertEqual((self.folder/FILENAME).read_bytes(),self.asset)
        self.assertEqual(install.verify_package(target,VERSION,manifest).manifest,manifest)

    def test_ignored_range_restarts_body_and_hash_from_zero(self):
        def respond(req, index):
            if index == 1:
                self.cutoff(req,poison=True)
            else:
                answer(req,self.asset,etag='"changed"')
        with self.provider(respond):
            self.release()
        self.assertEqual(self.calls,[(None,None),(f'bytes={CUT}-',TAG)])
        self.assertIn(('DOWNLOADING',{'downloaded':0,'total':len(self.asset),'recovering':True}),self.progress)
        self.assertEqual((self.folder/FILENAME).read_bytes(),self.asset)

    def test_repeated_rewind_with_no_new_bytes_stops_without_extracting(self):
        with self.provider(lambda req,_:self.cutoff(req)):
            with self.assertRaisesRegex(WCEError,'UPDATE_DOWNLOAD_INCOMPLETE'):
                self.release()
        self.assertEqual(len(self.calls),3)
        self.assertFalse((self.folder/'plugins').exists())

    def test_stalled_body_uses_bounded_socket_idle_recovery(self):
        def stalled(req,_):
            req.send_response(200)
            req.send_header('Content-Length',str(len(self.asset)))
            req.end_headers()
            time.sleep(.25)
        with self.provider(stalled),patch.object(install,'DOWNLOAD_IDLE_SECONDS',.08):
            with self.assertRaisesRegex(WCEError,'UPDATE_DOWNLOAD_TIMEOUT'):
                self.release()
        self.assertEqual(self.calls,[(None,None)]*3)
        self.assertFalse((self.folder/'plugins').exists())

    def test_bad_range_is_not_appended_or_retried(self):
        def respond(req,index):
            if index==1:
                self.cutoff(req)
            else:
                answer(req,self.asset[CUT-1:],status=206,extent=f'bytes {CUT-1}-{len(self.asset)-1}/{len(self.asset)}')
        with self.provider(respond):
            with self.assertRaisesRegex(WCEError,'UPDATE_DOWNLOAD_RESPONSE_INVALID'):
                self.release()
        self.assertEqual(len(self.calls),2)
        self.assertEqual((self.folder/FILENAME).read_bytes(),self.asset[:CUT])

    def test_correct_length_corruption_stops_before_verification(self):
        payload = self.asset[:-1] + bytes([self.asset[-1]^1])
        with self.provider(lambda req,_:answer(req,payload)):
            with self.assertRaisesRegex(WCEError,'UPDATE_ASSET_HASH_MISMATCH'):
                self.release()
        self.assertEqual(len(self.calls),1)
        self.assertFalse((self.folder/'plugins').exists())

    def test_pinned_manifest_still_gates_valid_download(self):
        self.metadata['package_manifest_sha256']='0'*64
        with self.provider(lambda req,_:answer(req,self.asset)):
            with self.assertRaisesRegex(WCEError,'UPDATE_MANIFEST_MISMATCH'):
                self.release()
        self.assertFalse((self.folder/'plugins'/'wechat-ecosystem'/'plugin.json').exists())

    def test_redirect_keeps_range_only_at_the_existing_official_boundary(self):
        req = Request(OFFICIAL,headers={'Range':f'bytes={CUT}-','If-Range':TAG})
        redirect = install.ReleaseRedirect(OFFICIAL)
        to = 'https://release-assets.githubusercontent.com/synthetic'
        resumed = redirect.redirect_request(req,None,302,'Found',{},to)
        self.assertEqual((resumed.get_header('Range'),resumed.get_header('If-range')),(f'bytes={CUT}-',TAG))
        with self.assertRaisesRegex(WCEError,'UPDATE_SOURCE_UNSAFE'):
            redirect.redirect_request(req,None,302,'Found',{},'https://example.invalid/synthetic')
