"""Portable verifier shared by the official website updater and bootstrap."""
from base64 import b64decode, b64encode
from dataclasses import dataclass
from hashlib import sha256
from http.client import HTTPException
import json
import os
import re
import ssl
import subprocess
from time import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

WEBSITE = 'https://www.readysteadysound.com/jiusera/updates/'
PLUGIN = 'wechat-ecosystem'
PLATFORM = 'macos-arm64'
VERSION = re.compile(r'(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\Z')
SHA = re.compile(r'[0-9a-f]{64}\Z')
MAX_ASSET = 128 * 1024 * 1024
MAX_METADATA = 32768
# RFC 5480 SubjectPublicKeyInfo with id-ecPublicKey, secp256r1 and an
# uncompressed SEC1 point (the public form returned by Secure Enclave).
P256_SPKI = bytes.fromhex('3059301306072a8648ce3d020106082a8648ce3d03010703420004')
P256_ORDER = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
FIELDS = frozenset({'schema','product','channel','plugin','platform','version','issued_at',
    'asset_url','size','sha256','package_manifest_sha256','payload_count'})
# Populated only from the independently approved release signer and OSS
# identity. A bootstrap downloaded from the site cannot choose this trust.
PUBLIC_KEY = b"""-----BEGIN PUBLIC KEY-----
MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE46MrAaAa0Dwgo8dTQPgEAQqqpcNJ
BssCc+AgQJEg+C2ng7/6scEfuN+y8CECtOuENzXoZsnTfZPHmx/MTqsP1A==
-----END PUBLIC KEY-----
"""
ASSET_BASE = 'https://rss-ai-media.oss-cn-beijing.aliyuncs.com/jiusera/releases/'


class WebsiteReleaseError(Exception):
    def __init__(self, code, *, unavailable=False, http_status=None):
        super().__init__(code)
        self.code = code
        self.unavailable = unavailable
        self.http_status = http_status


@dataclass(frozen=True)
class WebsiteTrust:
    public_key: bytes
    asset_base: str

    def asset(self, version):
        return self.asset_base + version + '/openahoy-' + version + '-macos-arm64.zip'


def trust():
    # No environment setting or downloaded object can supply a root of trust.
    if PUBLIC_KEY is None or ASSET_BASE is None:
        return None
    return WebsiteTrust(PUBLIC_KEY, ASSET_BASE)


class NoReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise WebsiteReleaseError('REDIRECT_REFUSED', http_status=code)


def opener():
    return build_opener(NoReleaseRedirect())


def _read_http(url, open_http, limit):
    try:
        with open_http.open(Request(url, headers={'Accept': 'application/json',
                'Cache-Control': 'no-cache','User-Agent':'Jiusera Update'}),timeout=5) as response:
            return response.read(limit+1)
    except HTTPError as error:
        error.close()
        if error.code in (404,408,429,500,502,503,504):
            raise WebsiteReleaseError('WEBSITE_RELEASE_UNAVAILABLE',unavailable=True,http_status=error.code) from None
        raise WebsiteReleaseError('ACCESS_UNAVAILABLE',http_status=error.code) from None
    except (OSError, HTTPException) as error:
        reason=error.reason if isinstance(error,URLError) else error
        if isinstance(reason,ssl.SSLError):
            raise WebsiteReleaseError('TLS_FAILED') from None
        raise WebsiteReleaseError('WEBSITE_RELEASE_UNAVAILABLE',unavailable=True) from None


def object_json(raw):
    def unique(entries):
        value={}
        for key,item in entries:
            if key in value:
                raise ValueError()
            value[key]=item
        return value

    def no_constant(_):
        raise ValueError()

    if not 0<len(raw)<=MAX_METADATA:
        raise ValueError()
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=no_constant)
    if type(value) is not dict:
        raise ValueError()
    return value


def p256_spki(public_key):
    lines = public_key.splitlines()
    if not (2 < len(lines) <= 5 and lines[0] == b'-----BEGIN PUBLIC KEY-----'
            and lines[-1] == b'-----END PUBLIC KEY-----'):
        return None
    try:
        encoded = b''.join(lines[1:-1])
        der = b64decode(encoded, validate=True)
    except ValueError:
        return None
    if b64encode(der) == encoded and len(der) == 91 and der.startswith(P256_SPKI):
        return der
    return None


def valid_p256_der(signature):
    # X9.62 is SEQUENCE(INTEGER r, INTEGER s), with canonical unsigned
    # scalar encoding and one-byte lengths for the P-256 wire contract.
    end = len(signature)
    if not 8 <= end <= 72 or signature[:2] != bytes((0x30, end - 2)):
        return False
    pos = 2
    for _ in range(2):
        if pos + 2 > end or signature[pos] != 2:
            return False
        size = signature[pos + 1]
        pos += 2
        if not 1 <= size <= 33 or pos + size > end:
            return False
        scalar = signature[pos:pos + size]
        if (scalar[0] & 0x80 or size > 1 and scalar[0] == 0 and not scalar[1] & 0x80
                or not 0 < int.from_bytes(scalar, 'big') < P256_ORDER):
            return False
        pos += size
    return pos == end


def verify_signature(public_key, signature, body):
    """Verify Secure Enclave P-256/SHA-256 over the original input bytes."""
    if p256_spki(public_key) is None or not valid_p256_der(signature):
        return False
    key_fd, key_write = os.pipe()
    sig_fd, sig_write = os.pipe()
    try:
        os.write(key_write,public_key)
        os.write(sig_write,signature)
        os.close(key_write); key_write=None
        os.close(sig_write); sig_write=None
        result=subprocess.run(['/usr/bin/openssl','dgst','-sha256','-verify',f'/dev/fd/{key_fd}',
            '-signature',f'/dev/fd/{sig_fd}'],input=body,pass_fds=(key_fd,sig_fd),timeout=5,
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env={'PATH':'/usr/bin:/bin'},check=False)
        return result.returncode==0
    finally:
        for fd in (key_fd,sig_fd,key_write,sig_write):
            if fd is not None:
                os.close(fd)


def verify_envelope(raw, pins, version=None, *, now=time):
    try:
        envelope=object_json(raw)
        if set(envelope)!= {'payload','signature'}:
            raise ValueError()
        body=b64decode(envelope['payload'],validate=True)
        signature=b64decode(envelope['signature'],validate=True)
        if (b64encode(body).decode('ascii')!=envelope['payload']
                or b64encode(signature).decode('ascii')!=envelope['signature']):
            raise ValueError()
    except (ValueError,TypeError,RecursionError):
        raise WebsiteReleaseError('WEBSITE_RELEASE_INVALID') from None
    try:
        accepted=verify_signature(pins.public_key,signature,body)
    except (OSError,subprocess.SubprocessError):
        raise WebsiteReleaseError('WEBSITE_VERIFIER_UNAVAILABLE') from None
    if not accepted:
        raise WebsiteReleaseError('WEBSITE_SIGNATURE_INVALID')
    try:
        value=object_json(body)
        offered=value.get('version')
        if (set(value)!=FIELDS or type(value['schema']) is not int or value['schema']!=1
                or value['product']!='Jiusera' or value['channel']!='stable'
                or value['plugin']!=PLUGIN or value['platform']!=PLATFORM
                or type(offered) is not str or not VERSION.fullmatch(offered)
                or (version is not None and offered!=version)
                or type(value['issued_at']) is not int or not 1<=value['issued_at']<=now()+300
                or type(value['size']) is not int or not 0<value['size']<=MAX_ASSET
                or type(value['payload_count']) is not int or value['payload_count']<1
                or any(type(value[key]) is not str or not SHA.fullmatch(value[key])
                       for key in ('sha256','package_manifest_sha256'))):
            raise ValueError()
        url=value['asset_url']
        if type(url) is not str or url!=pins.asset(offered):
            raise WebsiteReleaseError('WEBSITE_ASSET_SOURCE_UNSAFE')
        parts=urlsplit(url)
        if parts.scheme!='https' or not parts.hostname or parts.username or parts.password or parts.port or parts.query or parts.fragment:
            raise WebsiteReleaseError('WEBSITE_ASSET_SOURCE_UNSAFE')
    except (ValueError,TypeError,RecursionError):
        raise WebsiteReleaseError('WEBSITE_RELEASE_INVALID') from None
    return value,sha256(body).hexdigest()


def read(version=None, *, pins=None, open_http=None):
    pins=pins or trust()
    if pins is None:
        raise WebsiteReleaseError('WEBSITE_RELEASE_UNAVAILABLE',unavailable=True)
    if version is not None and (type(version) is not str or not VERSION.fullmatch(version)):
        raise WebsiteReleaseError('WEBSITE_RELEASE_INVALID')
    path='stable.json' if version is None else 'releases/'+version+'.json'
    transport=open_http or opener()
    raw=_read_http(WEBSITE+path,transport,MAX_METADATA)
    result=verify_envelope(raw,pins,version)
    if version is None:
        # CMS stable and the immutable release must designate the same exact
        # signed object before we expose an actionable update.
        try:
            fixed=_read_http(WEBSITE+'releases/'+result[0]['version']+'.json',transport,MAX_METADATA)
        except WebsiteReleaseError as error:
            raise WebsiteReleaseError(error.code,http_status=error.http_status) from None
        if fixed!=raw:
            raise WebsiteReleaseError('WEBSITE_RELEASE_INVALID')
    return result
