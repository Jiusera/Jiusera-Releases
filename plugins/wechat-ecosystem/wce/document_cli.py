"""Explicit local document/image preview. Never initializes a connection."""
import argparse
import os
from pathlib import Path
import signal
import threading

from .bounded_file import FileSource, file_state
from .contracts import WCEError
from .documents import assets, normalize
from .document_preview import PreviewServer, html
from .prepared_draft_fixture import decode_json


def read_bounded(path, maximum, error_code):
    path = Path(os.path.abspath(path))
    # The existing reader rejects symlinks, non-regular files and escapes.
    source = FileSource(path.parent)
    with source.open_pinned(path.name) as (_, metadata):
        if metadata.st_size > maximum:
            raise WCEError(error_code)
        return b''.join(source.iter_html(path.name, expected_state=file_state(metadata)))


def read_document_json(path):
    """Larger decoding only for an actually validated imported group."""
    from .normal_html_limits import POLICY as NORMAL_POLICY, ENVELOPE_BYTES, ENVELOPE_NODES
    data = read_bounded(path, ENVELOPE_BYTES, 'DOCUMENT_INVALID')
    try:
        return decode_json(data, 128 * 1024)
    except WCEError:
        from .own_group_json import GROUP_BYTES, GROUP_NODES
        from .import_styles import POLICY
        value = decode_json(data, ENVELOPE_BYTES, max_nodes=ENVELOPE_NODES)
        if type(value) is not dict or value.get('format') != 3 or type(value.get('articles')) is not list:
            raise WCEError('DOCUMENT_INVALID') from None
        if value.get('policy') != NORMAL_POLICY:
            if value.get('policy') != POLICY or not 2 <= len(value['articles']) <= 8:
                raise WCEError('DOCUMENT_INVALID') from None
            decode_json(data, GROUP_BYTES, max_nodes=GROUP_NODES)
        normalize(value)
        return value


def prepare(document_path, asset_manifest_path, image_root):
    document = normalize(read_document_json(document_path))
    from .html_technical_standard import LIMITS, reject, validate_upload
    required = {}
    for _, ref, role in assets(document):
        if ref not in required or role == 'body':
            required[ref] = role
    # Each declared path is at most 4096 characters; JSON escaping uses at most
    # twelve bytes per character. Allow manifest metadata for the actual slots.
    maximum = 2 + len(required) * (4096 * 12 + 1024)
    records = decode_json(read_bounded(asset_manifest_path, maximum, 'DOCUMENT_INVALID_ASSETS'), maximum,
                          max_nodes=1 + 8 * len(required))
    if type(records) is not list or len(records) != len(required):
        raise WCEError('DOCUMENT_INVALID_ASSETS')
    source, mapping = FileSource(Path(os.path.abspath(image_root))), {}
    for item in records:
        if (type(item) is not dict or set(item) != {'asset_ref', 'declared_type', 'relative_path'}
                or item['declared_type'] not in ('image/png', 'image/jpeg')
                or type(item['asset_ref']) is not str or item['asset_ref'] not in required or item['asset_ref'] in mapping):
            raise WCEError('DOCUMENT_INVALID_ASSETS')
        role = required[item['asset_ref']]
        mime = item['declared_type']
        if role == 'body':
            purpose, maximum, field = 'article_body', LIMITS['body_image_bytes_exclusive'] - 1, 'media/uploadimg:media'
        else:
            purpose, maximum, field = 'permanent_cover', LIMITS['permanent_image_bytes'], 'material/add_material:type=image:media'
        with source.open_pinned(item['relative_path']) as (_, metadata):
            if metadata.st_size > maximum:
                reject('WCE_WIRE_BYTE_UNITS', field, metadata.st_size)
            raw = b''.join(source.iter_html(item['relative_path'], expected_state=file_state(metadata)))
        validate_upload(purpose, mime, raw)
        mapping[item['asset_ref']] = mime, raw
    images = {slot: mapping[ref] for slot, ref, _ in assets(document)}
    return html(document, images)


def main():
    parser = argparse.ArgumentParser(description='Jiusera local preview; no token or WeChat request')
    parser.add_argument('--document', required=True)
    parser.add_argument('--assets', required=True)
    parser.add_argument('--images', required=True)
    args = parser.parse_args()
    try:
        server = PreviewServer(prepare(args.document, args.assets, args.images))
    except WCEError as error:
        from .document_errors import location
        import json
        parser.exit(1, error.code + ' ' + json.dumps(location(error), sort_keys=True) + '\n')
    except MemoryError:
        parser.exit(1, 'DOCUMENT_PREVIEW_RESOURCE_UNAVAILABLE\n')
    except OSError:
        parser.exit(1, 'DOCUMENT_PREVIEW_RESOURCE_UNAVAILABLE\n')
    stop = threading.Event()
    def terminate(*_):
        stop.set()
    signal.signal(signal.SIGTERM, terminate)
    signal.signal(signal.SIGINT, terminate)
    print(server.url, flush=True)
    try:
        stop.wait(300)
    finally:
        server.close()


if __name__ == '__main__':
    main()
