"""Official first-party H5 handoff. This broker contract has no publication readback."""
from hashlib import sha256
import json
import re
import subprocess
from urllib.parse import parse_qs, urlsplit

from .contracts import WCEError

CLAIM = re.compile(r'([A-Za-z0-9_-]{43})\.([A-Za-z0-9_-]{43})')
QR_SCRIPT = """
ObjC.import('AppKit');
ObjC.import('CoreImage');
const qr=$.CIFilter.filterWithName('CIQRCodeGenerator');
qr.setDefaults;
qr.setValueForKey($(payload).dataUsingEncoding($.NSUTF8StringEncoding),'inputMessage');
qr.setValueForKey(correction,'inputCorrectionLevel');
const source=qr.outputImage;
const scale=Math.max(2,Math.floor(640/source.extent.size.width));
const scaled=source.imageByApplyingTransform($.CGAffineTransformMakeScale(scale,scale));
const image=$.CIContext.contextWithOptions($.NSDictionary.dictionary).createCGImageFromRect(scaled,scaled.extent);
const png=$.NSBitmapImageRep.alloc.initWithCGImage(image).representationUsingTypeProperties($.NSBitmapImageFileTypePNG,$.NSDictionary.dictionary);
ObjC.unwrap(png.base64EncodedStringWithOptions(0));
"""


def scan_image(schema, base, application, media_prefix='/h5/media/'):
    try:
        target = urlsplit(schema)
        fields = parse_qs(target.query, strict_parsing=True, max_num_fields=16)
        (video,) = fields['video_path']
        staged = urlsplit(video)
        provider = urlsplit(base)
        if (target.scheme, target.netloc, target.path, target.fragment) != ('snssdk1128', 'openplatform', '/share', ''):
            raise ValueError
        if ((staged.scheme, staged.netloc) != (provider.scheme, provider.netloc)
                or not staged.path.startswith(provider.path + media_prefix)
                or fields.get('client_key') != [application] or fields.get('share_type') != ['h5']
                or fields.get('share_to_type') != ['0']):
            raise ValueError
        size=len(schema.encode('utf-8'))
        # QR Code version 40 in byte mode holds 2,331 bytes at M or 2,953 at L.
        if size > 2953:
            raise WCEError('DOUYIN_QR_PAYLOAD_TOO_LARGE')
        correction='M' if size<=2331 else 'L'
        script = 'const payload=' + json.dumps(schema) + ';const correction=' + json.dumps(correction) + ';\n' + QR_SCRIPT
        completed = subprocess.run(['/usr/bin/osascript', '-l', 'JavaScript'], input=script.encode(),
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=8)
        image = completed.stdout.strip().decode('ascii')
        if completed.returncode or len(image) > 256_000 or not image.startswith('iVBORw0KGgo'):
            raise ValueError
        return 'data:image/png;base64,' + image
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError):
        raise WCEError('DOUYIN_QR_UNAVAILABLE') from None


class H5Handoff:
    def __init__(self, binding, *, keychain=None, qr=scan_image):
        self.binding = binding
        self.keychain = keychain
        self.qr = qr

    def operate(self, operation, connection, media):
        from .own_keychain import NativeKeychain

        account = self.binding._read().get(connection)
        if not account:
            return {'status': 'ACCOUNT_MISMATCH'}
        if not self.binding.enabled:
            return {'status': 'NOT_CONFIGURED'}
        digest = media['sha256']
        key = 'jiu-h5-' + sha256((connection + ':' + digest).encode()).hexdigest()
        scope = sha256(('douyin-h5:' + self.binding.root.name + ':' + key).encode()).hexdigest()
        try:
            keychain = self.keychain or NativeKeychain()
            claim = keychain.load(scope)
            if not claim:
                if operation == 'H5_STATUS':
                    return {'status': 'NOT_PREPARED'}
                authorized = self.binding.authorized.get(connection)
                if not authorized or authorized[2] <= self.binding.clock():
                    return {'status': 'AUTHORIZATION_REQUIRED'}
                tx, proof, _ = authorized
                # An ambiguous broker response is always recovered from this original claim.
                keychain.store(scope, tx + '.' + proof)
                is_prepare = True
            else:
                match = CLAIM.fullmatch(claim.reveal_for_adapter())
                if not match:
                    return {'status': 'PROOF_UNAVAILABLE'}
                tx, proof = match.groups()
                is_prepare = False
        except WCEError:
            return {'status': 'PROOF_UNAVAILABLE'}
        payload = {'transaction': tx, 'request_key': key, 'connection_id': connection, 'sha256': digest}
        if is_prepare:
            payload['confirm'] = True
        try:
            reply = self.binding.broker.request('h5/prepare' if is_prepare else 'h5/status', payload, proof)
        except WCEError:
            return {'status': 'RESULT_UNKNOWN'}
        status = reply['status']
        if status in {'SCAN_READY', 'EXPIRED'}:
            if reply.get('request_key') != key:
                return {'status': 'RESULT_UNKNOWN'}
            expires = reply.get('expires_at')
            if type(expires) is not int:
                return {'status': 'RESULT_UNKNOWN'}
            if status == 'EXPIRED' or expires <= self.binding.clock():
                return {'status': 'EXPIRED'}
            try:
                png = self.qr(reply.get('schema'), self.binding.broker.base, account['application'])
            except WCEError:
                return {'status': 'QR_UNAVAILABLE'}
            return {'status': 'SCAN_READY', 'publication': 'UNVERIFIED',
                    'qr_image': png, 'expires_at': expires}
        if status in {'AUTHORIZATION_REQUIRED', 'STAGE_OCCUPIED', 'STAGE_CHANGED', 'PROVIDER_UNAVAILABLE'}:
            return {'status': status}
        return {'status': 'STAGE_UNAVAILABLE' if status == 'UNAVAILABLE' and is_prepare else 'RESULT_UNKNOWN'}
