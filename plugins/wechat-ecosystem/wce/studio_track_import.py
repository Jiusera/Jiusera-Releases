"""Archive a browser drop through the existing project audio importer."""
from base64 import b64decode
from hashlib import sha256
import os
from pathlib import Path
import re
import stat

from .audio_jobs import inspect
from .bounded_file import FileSource
from .contracts import WCEError
from .own_connection_policy import atomic_write, locked
from .project_context import exact_path
from .studio_projects import CATALOG, StudioError, read_json, require, studio_directory

SUFFIXES = {'.wav': 'audio/wav', '.mp3': 'audio/mpeg'}
LIMIT = 128 * 1024 * 1024
CHUNK = 384 * 1024
SONG = 'studio-local-import'
VERSION = 'original'


def dispatch(router, args):
    project = args['project']
    row = next((row for row in router.registered() if row['id'] == project), None)
    require(row is not None, 'studio_project_not_registered', 404)
    root = exact_path(row['root'])
    folder = studio_directory(root, create=True)
    identifier, name, size, suffix = file_input(args)
    track_id = 'track-' + identifier
    reply = {'project': project, 'song': SONG, 'version': VERSION, 'asset': track_id}
    with locked(folder / 'state.lock'):
        catalog = read_json(root / CATALOG, {'schema': 1, 'songs': []})
        require(catalog.get('schema') == 1 and isinstance(catalog.get('songs'), list), 'studio_catalog_invalid')
        song = next((item for item in catalog['songs'] if item['id'] == SONG), None)
        require(song is None or song.get('browserImport') is True, 'track_import_conflict', 409)
        tracks = song['versions'][0]['tracks'] if song else []
        old = next((track for track in tracks if track['id'] == track_id), None)
        if old:
            require(old.get('importName') == name and old.get('importSize') == size, 'track_import_conflict', 409)
            return reply | {'offset': size, 'state': 'ready'}
        require(len(tracks) < 128 and (song is not None or len(catalog['songs']) < 500), 'track_import_full')
        path, metadata, identity = stage(folder, identifier, name, size, suffix)
        if args['action'] == 'track_import_chunk':
            return store_chunk(path, metadata, identity, args)
        asset = ingest_staged(router.production.audio, root, path, metadata, identity, identifier, project)
        title = asset['title']
        if song is None:
            song = {'id': SONG, 'name': '导入的音轨', 'browserImport': True,
                    'versions': [{'id': VERSION, 'name': '原音轨', 'tracks': tracks}]}
            catalog['songs'].append(song)
        tracks.append({'id': track_id, 'name': title, 'start': 0, 'sourceIn': 0, 'duration': asset['seconds'],
                       'file': asset['file'], 'sha256': asset['sha256'], 'importName': name, 'importSize': size})
        atomic_write(root / CATALOG, catalog, maximum=2 * 1024 * 1024)
        path.unlink(missing_ok=True)
        metadata.unlink(missing_ok=True)
        return reply | {'offset': size, 'state': 'ready'}


def file_input(args):
    identifier, name, size = args['import_id'], args['name'], args['size']
    require(re.fullmatch(r'[a-f0-9]{32}', identifier) is not None)
    suffix = Path(name).suffix.lower()
    require(suffix in SUFFIXES and 0 < len(name) <= 240 and Path(name).name == name
            and not re.search(r'[\x00-\x1f\\]', name), 'track_import_format')
    require(type(size) is int and 0 < size <= LIMIT, 'track_import_size')
    return identifier, name, size, suffix


def stage(folder, identifier, name, size, suffix):
    path = folder / ('incoming-' + identifier + suffix)
    metadata = path.with_suffix('.json')
    identity = {'name': name, 'size': size}
    require(read_json(metadata, identity) == identity, 'track_import_conflict', 409)
    return path, metadata, identity


def store_chunk(path, metadata, identity, args):
    size = identity['size']
    offset = args['offset']
    encoded = args['bytes']
    require(isinstance(encoded, str) and len(encoded) <= CHUNK * 4 // 3)
    data = b64decode(encoded, validate=True)
    require(type(offset) is int and 0 <= offset < size and 0 < len(data) <= CHUNK
            and offset + len(data) <= size)
    if not metadata.exists():
        require(offset == 0, 'track_import_conflict', 409)
        atomic_write(metadata, identity)
    with os.fdopen(os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_CREAT | os.O_NONBLOCK, 0o600), 'r+b') as handle:
        info = os.fstat(handle.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
                and not info.st_mode & 0o077, 'track_import_conflict', 409)
        if offset < info.st_size:
            handle.seek(offset)
            require(handle.read(len(data)) == data, 'track_import_conflict', 409)
        else:
            require(offset == info.st_size, 'track_import_conflict', 409)
            handle.seek(offset)
            handle.write(data)
    return {'offset': offset + len(data), 'state': 'receiving'}



def ingest_staged(audio, root, path, metadata, identity, attempt, project, *, clip=None):
    name, size = identity['name'], identity['size']
    suffix = path.suffix
    relative = str(path.relative_to(root))
    require(path.exists() and path.stat().st_size == size, 'track_import_incomplete', 409)
    checksum = sha256()
    for part in FileSource(root).iter_html(relative):
        checksum.update(part)
    title = Path(name).stem.strip() or name
    try:
        seconds, _ = inspect(path, suffix[1:])
        require(seconds <= 1200, 'track_import_duration')
        asset = audio.ingest(attempt, project, title,
            {'path': relative, 'sha256': checksum.hexdigest()},
            provider='suno' if clip else None, provider_id=clip)
    except StudioError:
        raise
    except WCEError as problem:
        # The normal local importer rejected this file; don't keep a second copy.
        path.unlink(missing_ok=True)
        metadata.unlink(missing_ok=True)
        raise StudioError('track_import_engine' if problem.code == 'AUDIO_LOCAL_ENGINE_UNAVAILABLE'
                          else 'track_import_invalid') from None
    return asset
