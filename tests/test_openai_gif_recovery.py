"""Isolated normal MCP coverage of original OpenAI Images GIF receipts."""
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from zlib import compress, crc32

from wce.contracts import Secret, WCEError
from wce.openai_gif_api import ENDPOINT, OpenAIImages
from wce.openai_gif_jobs import GifJobs
from wce.own_connection_tools import ConnectionRouter
from wce.own_plugin import PersonalStdioServer
from wce.project_context import ProjectStore

SUBMIT = 'image.openai.gif.submit'
STATUS = 'image.openai.gif.status'
REQUEST_ID = 'req_fixture_gif_59'
FIXTURE = bytes.fromhex(
    '47494638396101000100800000000000ffffff'
    '21f904000a0000002c0000000001000100000202440100'
    '21f904000a0000002c00000000010001000002024c01003b'
)


def png():
    def chunk(kind, raw):
        return pack('>I', len(raw)) + kind + raw + pack('>I', crc32(kind+raw))

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', pack('>2I5B', 1, 1, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', compress(b'\0\xff\0\0')) + chunk(b'IEND', b''))


class Response(BytesIO):
    status = 200
    headers = {'x-request-id': REQUEST_ID}


class OneImageRequest:
    def __init__(self, raw):
        self.raw = raw
        self.allow_reply = Event()
        self.sent = Event()
        self.calls = []

    def open(self, request, timeout):
        body = request.data
        self.calls.append((request.get_method(), request.full_url))
        if self.calls != [('POST', ENDPOINT)]:
            raise AssertionError(self.calls)
        assert b'name="output_format"\r\n\r\ngif' in body
        assert b'name="model"\r\n\r\ngpt-image-2.6-flare' in body
        self.sent.set()
        if not self.allow_reply.wait(5):
            raise TimeoutError('fixture did not unblock')
        if isinstance(self.raw, HTTPError):
            raise self.raw
        return Response(self.raw)


class GifRecoveryTests(TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.registry = self.root/'connections.json'
        self.project = self.root/'project'
        self.project.mkdir(mode=0o700)
        image = self.project/'reference.png'
        image.write_bytes(png())
        self.project_id = ProjectStore(self.registry).sync(str(self.project), [], 'project-'+'a'*32, 0)['project_id']
        self.intent = {'generation_attempt_id':'gif-operator-original', 'project_id':self.project_id}
        self.inputs = {'reference_image':{'path':image.name,'sha256':sha256(image.read_bytes()).hexdigest()},
                       'prompt':'Animate a red square in a two-frame loop'}

    def open_server(self, transport):
        def inject(videos):
            self.jobs = GifJobs(videos, api=OpenAIImages(transport), credential=lambda:Secret('synthetic-only'))
            return self.jobs

        router = ConnectionRouter(launcher=Path(__file__), registry=self.registry)
        with patch('wce.video_protocol.GifJobs', side_effect=inject):
            self.server = PersonalStdioServer(router)
        self.server.dispatch({'jsonrpc':'2.0','id':1,'method':'initialize','params':{
            'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'gif-fixture','version':'1'}}})
        self.server.dispatch({'jsonrpc':'2.0','method':'notifications/initialized'})

    def call(self, tool, **args):
        result = self.server.dispatch({'jsonrpc':'2.0','id':2,'method':'tools/call',
                                      'params':{'name':tool,'arguments':self.intent | args}})['result']
        self.assertFalse(result['isError'], result)
        return result['structuredContent']

    def start(self, transport):
        self.addCleanup(transport.allow_reply.set)
        self.assertEqual(self.call(SUBMIT, **self.inputs)['state'], 'PROCESSING')
        self.assertTrue(transport.sent.wait(3))
        self.assertEqual(self.call(STATUS)['state'], 'PROCESSING')
        transport.allow_reply.set()

    def wait_status(self, desired):
        end = monotonic()+5
        while monotonic() < end:
            result = self.call(STATUS)
            if result['state'] == desired:
                return result
            sleep(.025)
        self.fail(result)

    def test_invalid_base64_field_stays_original_and_reports_safe_check(self):
        transport = OneImageRequest(b'{"data":[{"url":"https://example.invalid/do-not-copy-fixture"}]}')
        self.open_server(transport)
        self.start(transport)
        row = self.wait_status('SUBMIT_UNKNOWN')
        self.assertEqual(row['diagnostic'], {'code':'GIF_RESPONSE_INVALID','http_status':200,
                                            'operation_phase':'CHECK_RESPONSE_BASE64_FIELD'})
        self.assertEqual(row['provider_request_id'], REQUEST_ID)
        self.assertEqual(row['recovery'], {'action':'KEEP_ORIGINAL_CONTACT_SUPPORT','billing':'UNKNOWN'})
        self.assertNotIn('asset', row)
        self.open_server(transport)
        self.assertEqual(self.call(SUBMIT, **self.inputs), row)
        self.assertEqual(self.call(STATUS), row)
        unknown = self.call(STATUS, project_id='b'*32)
        self.assertEqual(unknown, {'state':'NOT_FOUND'})
        self.assertEqual(transport.calls, [('POST', ENDPOINT)])
        self.assertNotIn('do-not-copy-fixture', json.dumps(row))
        exported = [entry.read_text() for entry in (self.root/'diagnostics').rglob('*.jsonl')]
        self.assertTrue(any('CHECK_RESPONSE_BASE64_FIELD' in log for log in exported))
        self.assertFalse(any('do-not-copy-fixture' in log or REQUEST_ID in log for log in exported))

    def test_valid_original_resumes_local_copy_only_after_worker_restart(self):
        response = json.dumps({'data':[{'b64_json':b64encode(FIXTURE).decode()}]}).encode()
        transport = OneImageRequest(response)
        self.open_server(transport)
        with patch.object(self.jobs,'finish_copy',side_effect=WCEError('GIF_PROJECT_CHANGED')):
            self.start(transport)
            row = self.wait_status('SAVE_PENDING')
        self.assertEqual(row['recovery'], {'action':'FINISH_LOCAL_COPY_SAME_INPUT'})
        self.assertEqual(row['asset']['sha256'], sha256(FIXTURE).hexdigest())
        self.open_server(transport)
        self.assertEqual(self.call(STATUS)['state'],'SAVE_PENDING')
        saved = self.call(SUBMIT, **self.inputs)
        self.assertEqual((saved['state'], saved['project_file']), ('ASSET_READY','SAVED'))
        self.assertEqual(Path(saved['path']).read_bytes(), FIXTURE)
        self.assertEqual(self.call(STATUS), saved)
        self.assertEqual(transport.calls, [('POST', ENDPOINT)])

    def test_definite_provider_rejection_is_not_a_success_or_unknown(self):
        failure = HTTPError(ENDPOINT,403,'fixture denied',{'x-request-id':REQUEST_ID},BytesIO(b'{}'))
        transport = OneImageRequest(failure)
        self.open_server(transport)
        self.start(transport)
        row = self.wait_status('SUBMIT_REJECTED')
        self.assertEqual(row['diagnostic'], {'code':'GIF_ACCESS_REQUIRED','http_status':403})
        self.assertEqual(row['provider_request_id'],REQUEST_ID)
        self.assertNotIn('recovery',row)
        self.assertEqual(self.call(SUBMIT, **self.inputs),row)
        self.assertEqual(transport.calls,[('POST',ENDPOINT)])

    def test_claim_without_receipt_remains_unknown_and_does_not_submit(self):
        transport = OneImageRequest(b'not application/json')
        self.open_server(transport)
        self.start(transport)
        row = self.wait_status('SUBMIT_UNKNOWN')
        self.assertEqual(row['diagnostic']['operation_phase'],'CHECK_RESPONSE_JSON')
        path, _, _ = self.jobs.paths(self.intent['generation_attempt_id'])
        path.rename(self.root/'isolated-receipt-before-recovery.json')
        self.open_server(transport)
        claimed = self.call(STATUS)
        self.assertEqual(claimed['state'], 'SUBMIT_UNKNOWN')
        self.assertNotIn('provider_request_id', claimed)
        self.assertEqual(self.call(SUBMIT, **self.inputs), claimed)
        self.assertEqual(transport.calls, [('POST', ENDPOINT)])
