from email.message import Message
from email.utils import formatdate
from hashlib import sha256
from io import BytesIO
import json
import socket
import ssl
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from test_github_rename import VERSION, REVISION, ZIP_NAME, contents, metadata, origin
from wce import github_repository as github, own_updates as updates


class Response(BytesIO):
    def __init__(self, value, length=None):
        raw = value if isinstance(value, bytes) else json.dumps(value).encode()
        super().__init__(raw)
        self.headers = {'Content-Length': str(len(raw) if length is None else length)}


class DiscoveryTests(TestCase):
    def setUp(self):
        self.clock = 1850000000.0
        self.calls = []
        self.delays = []
        self.failures = {}
        release = metadata(github.RELEASE.preferred)
        raw = json.dumps(release).encode()
        self.endpoints = ('', '/releases/latest', '/git/ref/tags/v'+VERSION,
                          '/contents/RELEASE.json?ref='+REVISION)
        self.values = dict(zip(self.endpoints, (
            origin(github.RELEASE, github.RELEASE.preferred),
            {'tag_name': 'v'+VERSION, 'draft': False, 'prerelease': False, 'assets': [
                {'id': 43, 'state': 'uploaded', 'name': 'RELEASE.json', 'size': len(raw),
                 'digest': 'sha256:'+sha256(raw).hexdigest()},
                {'id': 41, 'state': 'uploaded', 'name': ZIP_NAME, 'size': release['size'],
                 'digest': 'sha256:'+release['sha256']}]},
            {'ref': 'refs/tags/v'+VERSION, 'object': {'type': 'commit', 'sha': REVISION}},
            contents('RELEASE.json', raw))))
        for target, name, value in (
                (github, 'build_opener', lambda *_: self),
                (updates, '_release_limit', None),
                (updates.time, 'time', lambda: self.clock),
                (updates.time, 'monotonic', lambda: self.clock),
                (updates.time, 'sleep', self.sleep)):
            mock = patch.object(target, name, value)
            mock.start()
            self.addCleanup(mock.stop)

    def sleep(self, seconds):
        self.delays.append(seconds)
        self.clock += seconds

    def open(self, request, *, timeout):
        root = 'https://api.github.com/' + github.RELEASE.endpoint
        self.assertTrue(request.full_url.startswith(root))
        path = request.full_url[len(root):]
        self.calls.append((path, timeout))
        failure = self.failures.get(path, [])
        if failure:
            outcome = failure.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        return Response(self.values[path])

    def paths(self):
        return [path for path, _ in self.calls]

    def http(self, status, **headers):
        response_headers = Message()
        for key, value in headers.items():
            response_headers[key.replace('_', '-')] = value
        return HTTPError('https://api.github.com/', status, 'private detail',
                         response_headers, BytesIO(b'private details'))

    def test_each_stage_keeps_its_own_sanitized_failure(self):
        for path, phase in zip(self.endpoints, ('SOURCE_CHECK', 'RELEASE_READ', 'TAG_READ', 'MANIFEST_READ')):
            with self.subTest(phase=phase):
                self.calls.clear()
                self.failures[path] = [self.http(403)]
                result = updates.check(VERSION)
                self.assertEqual(result['state'], 'CHECK_UNAVAILABLE')
                self.assertEqual(result['diagnostic'], {'code': 'ACCESS_UNAVAILABLE', 'phase': phase,
                                                        'http_status': 403})
                self.assertEqual(self.paths().count(path), 1)
                self.assertNotIn('private detail', json.dumps(result))

    def test_recovers_server_and_truncated_read_in_place(self):
        _, latest, tag, fixed = self.endpoints
        self.failures[latest] = [self.http(503)]
        self.failures[fixed] = [Response(b'{"partial"', length=200)]
        result = updates.check(VERSION)
        self.assertEqual(result['state'], 'UP_TO_DATE')
        self.assertEqual(result['checked_at'], int(self.clock))
        self.assertEqual(self.paths(), ['', latest, latest, tag, fixed, fixed])
        self.assertEqual(self.delays, [0.35, 0.7])
        self.assertEqual(result['retry_diagnostic'], {'code': 'NETWORK_CONNECT', 'phase': 'MANIFEST_READ'})

    def test_persistent_transient_is_bounded_and_exposes_last_status(self):
        path = self.endpoints[2]
        self.failures[path] = [self.http(502), self.http(503), self.http(504), self.http(500)]
        result = updates.check(VERSION)
        self.assertEqual(result['diagnostic'], {'code': 'RELEASE_HTTP_TRANSIENT', 'phase': 'TAG_READ',
                                                'http_status': 504})
        self.assertEqual(self.paths().count(path), 3)
        self.assertNotIn(self.endpoints[3], self.paths())
        self.assertNotIn('checked_at', result)

    def test_global_time_budget_limits_next_socket_and_stops_retry(self):
        original = self.open

        def slow(request, *, timeout):
            self.clock += min(7, timeout)
            return original(request, timeout=timeout)

        self.open = slow
        self.failures[self.endpoints[3]] = [URLError(TimeoutError())]
        start = self.clock
        result = updates.check(VERSION)
        self.assertEqual(result['diagnostic']['code'], 'NETWORK_TIMEOUT')
        self.assertEqual(self.calls[-1][1], 6)
        self.assertEqual(self.clock-start, updates.DISCOVERY_TIMEOUT)
        self.assertEqual(self.delays, [])

    def test_retry_after_supports_http_date_and_holds_new_checks(self):
        latest = self.endpoints[1]
        self.failures[latest] = [self.http(429, Retry_After=formatdate(self.clock+60, usegmt=True))]
        with patch.object(github, 'authenticated_json') as authenticated:
            first = updates.check(VERSION)
            second = updates.check(VERSION)
        authenticated.assert_not_called()
        self.assertEqual(first['diagnostic'], {'code': 'RELEASE_RATE_LIMITED', 'phase': 'RELEASE_READ',
                                               'http_status': 429, 'retry_at': int(self.clock+60)})
        self.assertEqual(second['diagnostic']['phase'], 'RATE_LIMIT_WAIT')
        self.assertEqual(self.paths(), ['', latest])
        self.clock += 60
        self.assertEqual(updates.check(VERSION)['state'], 'UP_TO_DATE')

    def test_short_retry_after_waits_and_429_without_header_does_not_spin(self):
        self.failures[''] = [self.http(429, Retry_After='2')]
        self.assertEqual(updates.check(VERSION)['state'], 'UP_TO_DATE')
        self.assertEqual(self.delays, [2])
        self.calls.clear()
        self.failures[''] = [self.http(429)]
        self.assertEqual(updates.check(VERSION)['diagnostic']['retry_at'], int(self.clock+60))
        self.assertEqual(self.paths(), [''])

    def test_certificate_refusal_permanent_dns_and_malformed_json_do_not_retry(self):
        for failure, code in (
                (URLError(ssl.SSLCertVerificationError('private path')), 'TLS_FAILED'),
                (URLError(ConnectionRefusedError()), 'NETWORK_CONNECT'),
                (URLError(socket.gaierror(socket.EAI_NONAME, 'private hostname')), 'NETWORK_DNS'),
                (github.RepositoryUnavailable('REDIRECT_REFUSED'), 'REDIRECT_REFUSED'),
                (Response(b'invalid'), 'RELEASE_CHANNEL_INVALID')):
            self.calls.clear()
            self.failures[''] = [failure]
            self.assertEqual(updates.check(VERSION)['diagnostic']['code'], code)
            self.assertEqual(self.paths(), [''])

    def test_identity_and_attachment_checks_still_reject(self):
        self.values['']['owner']['id'] += 1
        self.assertEqual(updates.check(VERSION)['diagnostic']['code'], 'RELEASE_IDENTITY_MISMATCH')
        self.assertEqual(self.paths(), [''])
        self.values['']= origin(github.RELEASE, github.RELEASE.preferred)
        self.values[self.endpoints[1]]['assets'][1]['digest'] = 'sha256:'+'0'*64
        self.calls.clear()
        self.assertEqual(updates.check(VERSION)['diagnostic'],
                         {'code': 'RELEASE_CHANNEL_CHANGED', 'phase': 'MANIFEST_READ'})
        self.assertEqual(self.paths(), list(self.endpoints))
