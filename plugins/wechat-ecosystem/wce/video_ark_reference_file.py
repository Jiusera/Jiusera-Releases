"""Private, short-lived Ark Beijing video references backed by original bytes."""
from hashlib import sha256
import os
from pathlib import Path
import re
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request
from uuid import uuid4

from .bounded_file import FileSource
from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_optional
from .video_seedance import ArkSubmitRejected

FILES = 'https://ark.cn-beijing.volces.com/api/v3/files'
FILE_ID = re.compile(r'file-[A-Za-z0-9-]{1,128}\Z')
HANDLE = re.compile(r'[a-f0-9]{64}\Z')
HOST = re.compile(r'[a-z0-9][a-z0-9-]*\.tos(?:-s3)?-cn-beijing\.volces\.com\Z')
MAX_MP4 = 16 * 1024 * 1024


def multipart_upload(raw,mime,filename,purpose):
    boundary = uuid4().hex
    filename=filename.replace('"','_').replace('\\','_').replace('\r','_').replace('\n','_')
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="purpose"\r\n\r\n{purpose}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f'Content-Type: {mime}\r\n\r\n').encode() + raw + f'\r\n--{boundary}--\r\n'.encode()
    return body,f'multipart/form-data; boundary={boundary}'


def upload(api, key, raw):
    body,content_type=multipart_upload(raw,'video/mp4','reference.mp4','agent')
    return api._json(FILES,key,body,content_type=content_type)


def locator(value):
    raw = value.get('download_url')
    if type(raw) is not str or not 0 < len(raw) <= 8192 or any(not 33 <= ord(c) <= 126 for c in raw):
        raise WCEError('ARK_REFERENCE_URL_UNAVAILABLE')
    try:
        parts = urlsplit(raw)
    except ValueError:
        raise WCEError('ARK_REFERENCE_URL_UNAVAILABLE') from None
    if (parts.scheme != 'https' or not HOST.fullmatch(parts.netloc) or not parts.path
            or not parts.query or parts.fragment or '\\' in raw):
        raise WCEError('ARK_REFERENCE_URL_UNAVAILABLE')
    return raw


def inspect(api,key,row):
    value = api._json(FILES+'/'+row['file_id'],key)
    if (value.get('object') != 'file' or value.get('id') != row['file_id']
            or value.get('purpose') != 'agent'):
        raise WCEError('ARK_REFERENCE_METADATA_MISMATCH')
    state = value.get('status')
    if state in ('processing','failed'):
        return ('PROCESSING' if state=='processing' else 'FILE_REJECTED'),None
    created,expires = value.get('created_at'),value.get('expire_at')
    if (state != 'active' or value.get('bytes') != row['bytes'] or value.get('mime_type') != 'video/mp4'
            or type(created) is not int or type(expires) is not int):
        raise WCEError('ARK_REFERENCE_METADATA_MISMATCH')
    if time.time() >= min(created+24*60*60,expires):
        return 'REFERENCE_EXPIRED',None
    return 'FILE_ACTIVE',locator(value)


def verify_bytes(api,url,row):
    # Fetch the signed original independently. No Ark Bearer or redirect is sent.
    try:
        with api.opener.open(Request(url,headers={'Accept':'video/mp4'}),timeout=20) as response:
            raw = response.read(row['bytes']+1)
    except (OSError,URLError,ValueError):
        raise WCEError('ARK_REFERENCE_BYTES_UNAVAILABLE') from None
    if len(raw) != row['bytes'] or sha256(raw).hexdigest() != row['source_sha256']:
        raise WCEError('ARK_REFERENCE_BYTES_CHANGED')


def stage(jobs,project_id,source):
    project = next((row for row in jobs.projects.view()['projects'] if row['id']==project_id),None)
    if not project or Path(source['path']).suffix.lower() != '.mp4':
        raise WCEError('ARK_REFERENCE_LOCAL_MP4_REQUIRED')
    with FileSource(project['root']).open_pinned(source['path']) as (fd,info):
        if not 0 < info.st_size <= MAX_MP4:
            raise WCEError('ARK_REFERENCE_LOCAL_MP4_REQUIRED')
        with os.fdopen(os.dup(fd),'rb') as stream:
            data = stream.read(MAX_MP4+1)
    checksum = sha256(data).hexdigest()
    if len(data) != info.st_size or data[4:8] != b'ftyp' or checksum != source['sha256']:
        raise WCEError('ARK_REFERENCE_LOCAL_BYTES_CHANGED')
    ref = sha256((project_id+':'+checksum).encode()).hexdigest()
    path = jobs.root / ('reference-'+ref+'.state')
    jobs._directory()
    key = jobs._key()
    with locked(path.with_suffix('.lock')):
        row = read_optional(path)
        if row is None:
            row = {'project_id':project_id,'reference_file':ref,'source_sha256':checksum,
                   'bytes':len(data),'state':'UPLOAD_UNKNOWN'}
            atomic_write(path,row)
            try:
                value = upload(jobs.api,key,data)
            except ArkSubmitRejected as error:
                row |= {'state':'UPLOAD_REJECTED','rejection':error.diagnostic}
                atomic_write(path,row)
                return row
            except WCEError:
                return row
            file_id = value.get('id')
            if type(file_id) is not str or not FILE_ID.fullmatch(file_id):
                return row
            row |= {'file_id':file_id,'state':'FILE_REGISTERED'}
            atomic_write(path,row)
        if 'file_id' not in row:
            return row
        state,url = inspect(jobs.api,key,row)
        if url and row['state'] != 'SOURCE_VERIFIED':
            verify_bytes(jobs.api,url,row)
            row['state'] = 'SOURCE_VERIFIED'
            atomic_write(path,row)
        return row | {'state':'SOURCE_VERIFIED' if url else state}


def resolve(jobs,key,project_id,ref):
    row = read_optional(jobs.root/('reference-'+ref+'.state')) if HANDLE.fullmatch(ref) else None
    if not row or row['project_id'] != project_id or row['state'] != 'SOURCE_VERIFIED':
        raise WCEError('ARK_REFERENCE_FILE_UNVERIFIED')
    state,url = inspect(jobs.api,key,row)
    if state != 'FILE_ACTIVE':
        raise WCEError('ARK_REFERENCE_FILE_UNAVAILABLE')
    return url
