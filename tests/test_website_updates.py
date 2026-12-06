"""The website is authoritative when it answers with signed metadata."""
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

sys.path.append(str(Path(__file__).resolve().parents[1] / 'plugins/wechat-ecosystem'))

from wce import own_updates, website_release

VERSION = '0.7.140'
PINS = website_release.WebsiteTrust(b'fixture', 'https://fixture.oss.example/releases/')
ROW = {'schema': 1, 'product': 'Jiusera', 'channel': 'stable', 'plugin': 'wechat-ecosystem',
       'platform': 'macos-arm64', 'version': VERSION, 'issued_at': 1, 'size': 32,
       'asset_url': PINS.asset(VERSION), 'sha256': 'a' * 64,
       'package_manifest_sha256': 'b' * 64, 'payload_count': 1}


def signed_fixture(row):
    payload = json.dumps(row).encode()
    envelope = {'payload': b64encode(payload).decode(), 'signature': b64encode(bytes.fromhex('3006020101020101')).decode()}
    return json.dumps(envelope).encode(), sha256(payload).hexdigest()


class WebsiteDiscovery(unittest.TestCase):
    def test_p256_der_rejects_noncanonical_and_out_of_range_scalars(self):
        parse = website_release.valid_p256_der
        self.assertTrue(parse(bytes.fromhex('3006020101020101')))
        self.assertTrue(parse(bytes.fromhex('300702020080020101')))
        for invalid in ('3006020100020101', '3006020180020101', '300702020001020101',
                        '308106020101020101', '300602010102010100', '3006020101030101'):
            with self.subTest(invalid=invalid):
                self.assertFalse(parse(bytes.fromhex(invalid)))
        too_large = bytes.fromhex('3026022100') + website_release.P256_ORDER.to_bytes(32, 'big') + bytes.fromhex('020101')
        self.assertFalse(parse(too_large))

    def test_p256_key_routing_rejects_other_spki_and_raw_signatures_before_openssl(self):
        def pem(der):
            return b'-----BEGIN PUBLIC KEY-----\n' + b64encode(der) + b'\n-----END PUBLIC KEY-----\n'
        fixture_shape = website_release.P256_SPKI + bytes(64)
        self.assertEqual(website_release.p256_spki(pem(fixture_shape)), fixture_shape)
        changed_curve_oid = fixture_shape[:22] + b'\x02' + fixture_shape[23:]
        self.assertIsNone(website_release.p256_spki(pem(changed_curve_oid)))
        with patch.object(website_release.subprocess, 'run') as invoke:
            self.assertFalse(website_release.verify_signature(pem(fixture_shape), bytes(64), b'input'))
            self.assertFalse(website_release.verify_signature(pem(changed_curve_oid),
                bytes.fromhex('3006020101020101'), b'input'))
            invoke.assert_not_called()

    def test_stable_requires_byte_identical_fixed_release(self):
        raw, revision = signed_fixture(ROW)
        changed, _ = signed_fixture(ROW | {'issued_at': 2})
        missing = HTTPError(website_release.WEBSITE, 404, 'missing', {}, BytesIO())
        with patch.object(website_release, 'verify_signature', return_value=True):
            opener = Mock()
            opener.open.side_effect = [BytesIO(raw), BytesIO(raw)]
            self.assertEqual(website_release.read(pins=PINS, open_http=opener), (ROW, revision))
            self.assertEqual([call.args[0].full_url for call in opener.open.call_args_list],
                             [website_release.WEBSITE + 'stable.json',
                              website_release.WEBSITE + 'releases/' + VERSION + '.json'])
            for fixed in (BytesIO(changed), missing):
                opener.open.side_effect = [BytesIO(raw), fixed]
                with self.assertRaises(website_release.WebsiteReleaseError) as caught:
                    website_release.read(pins=PINS, open_http=opener)
                self.assertFalse(caught.exception.unavailable)

    def test_even_signed_release_cannot_choose_origin_or_version(self):
        with patch.object(website_release, 'verify_signature', return_value=True):
            for version, row, error in [
                    (VERSION, ROW | {'asset_url': 'https://other.example/release.zip'},
                     'WEBSITE_ASSET_SOURCE_UNSAFE'),
                    ('0.7.141', ROW, 'WEBSITE_RELEASE_INVALID'),
                    (VERSION, ROW | {'size': True}, 'WEBSITE_RELEASE_INVALID')]:
                with self.subTest(row=row, version=version), self.assertRaisesRegex(
                        website_release.WebsiteReleaseError, error):
                    website_release.verify_envelope(signed_fixture(row)[0], PINS, version)
            with self.assertRaisesRegex(website_release.WebsiteReleaseError, 'WEBSITE_RELEASE_INVALID'):
                website_release.verify_envelope(b'{"payload":"QQ==","payload":"QQ==","signature":"AA=="}', PINS)

    def test_primary_success_and_hard_failures_never_read_github(self):
        with patch.object(website_release, 'trust', return_value=PINS), patch.object(
                website_release, 'read', return_value=(ROW, 'f' * 64)) as read, patch.object(
                own_updates, 'official_release') as backup:
            result = own_updates.check('0.7.139')
            self.assertEqual((result['state'], result['release_transport'], result['advertised_revision']),
                             ('UPDATE_AVAILABLE', 'website', 'f' * 64))
            for code in ('WEBSITE_SIGNATURE_INVALID', 'TLS_FAILED', 'REDIRECT_REFUSED',
                         'WEBSITE_ASSET_SOURCE_UNSAFE', 'ACCESS_UNAVAILABLE'):
                read.side_effect = website_release.WebsiteReleaseError(code)
                result = own_updates.check('0.7.139')
                self.assertEqual((result['state'], result['diagnostic']['code']),
                                 ('CHECK_UNAVAILABLE', code))
            backup.assert_not_called()

    def test_only_site_unavailability_can_use_backup_and_bootstrap_never_uses_it(self):
        unavailable = website_release.WebsiteReleaseError('WEBSITE_RELEASE_UNAVAILABLE',
                                                           unavailable=True, http_status=503)
        with patch.object(website_release, 'trust', return_value=PINS), patch.object(
                website_release, 'read', side_effect=unavailable), patch.object(
                own_updates, 'official_release', return_value=(ROW, 'a' * 40, own_updates.REPOSITORY, {})) as backup:
            stable = own_updates.check('0.7.139')
            self.assertEqual((stable['state'], stable['release_transport']), ('UPDATE_AVAILABLE', 'github'))
            backup.assert_called_once()
            backup.reset_mock()
            self.assertEqual(own_updates.check('0.7.139', website_only=True)['diagnostic'],
                             {'phase': 'WEBSITE_RELEASE', 'code': 'WEBSITE_RELEASE_UNAVAILABLE', 'http_status': 503})
            backup.assert_not_called()
