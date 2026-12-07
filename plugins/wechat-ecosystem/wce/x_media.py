"""X v2 chunked media within the original account/attempt, no worker or retries.

4 MiB is a transport buffer, not a content quota. Original media is captured
without conversion in the account's existing private attempt directory. A
confirmed offset can continue; an UNKNOWN write cannot be silently replayed.
"""
from hashlib import sha256
from pathlib import Path
import math
import os
import re
import uuid

from .bounded_file import FileSource, file_state
from .contracts import WCEError
from .own_account_metadata import read_metadata
from .own_connection_policy import atomic_write
from .own_connection_policy import locked
from .x_api import XResponseUnknown, identifier, media_transport_fields
from . import x_spending

SEGMENT_BYTES=4*1024*1024  # below official 8 MB multipart maximum
SIMPLE_IMAGE_BYTES = 5_000_000  # route larger inputs to the streaming endpoint


def media_type(head, suffix=''):
    subtitle_head=head.removeprefix(b'\xef\xbb\xbf')
    if suffix.lower()=='.vtt' and re.match(rb'WEBVTT(?:[ \t][^\r\n]*)?(?:\r?\n|$)',subtitle_head):
        return 'text/vtt','subtitles'
    if suffix.lower()=='.srt' and re.match(
            rb'[0-9]+[ \t]*\r?\n[0-9]{2}:[0-9]{2}:[0-9]{2},[0-9]{3} +--> +[0-9]{2}:[0-9]{2}:[0-9]{2},[0-9]{3}',subtitle_head):
        return 'text/srt','subtitles'
    if head.startswith(b'\x89PNG\r\n\x1a\n'):return 'image/png','tweet_image'
    if head.startswith(b'\xff\xd8\xff'):return 'image/jpeg','tweet_image'
    if head[:4] == b'RIFF' and head[8:12] == b'WEBP':return 'image/webp','tweet_image'
    if head.startswith((b'GIF87a',b'GIF89a')):return 'image/gif','tweet_gif'
    if len(head)>=12 and head[4:8]==b'ftyp':
        return ('video/quicktime'if head[8:12]==b'qt  'else 'video/mp4'),'tweet_video'
    if head.startswith(b'\x1aE\xdf\xa3'):return 'video/webm','tweet_video'
    if len(head)>376 and head[0]==head[188]==head[376]==0x47:return 'video/mp2t','tweet_video'
    # Legacy QuickTime without ftyp. Codec validity remains X's decision.
    if len(head)>=8 and head[4:8]in (b'moov',b'mdat',b'wide'):return 'video/quicktime','tweet_video'
    raise WCEError('X_IMAGE_TYPE_UNSUPPORTED') # preserve legacy unsupported-file error


def source_bytes(source):
    if not source.is_absolute():raise WCEError('X_IMAGE_PATH_INVALID')
    return FileSource(source.parent).iter_html(source.name)


def gif_category(artifact):
    """Distinguish one image frame from animation without decoding the pixels."""
    with artifact.open('rb') as source:
        header = source.read(13)
        if len(header) != 13:
            return 'tweet_gif'
        if header[10] & 0x80:
            source.seek(3 * (2 << (header[10] & 7)), os.SEEK_CUR)
        frames = 0
        while True:
            marker = source.read(1)
            if marker == b';':
                return 'tweet_image' if frames == 1 else 'tweet_gif'
            if marker == b',':
                frames += 1
                descriptor = source.read(9)
                if frames > 1 or len(descriptor) != 9:
                    return 'tweet_gif'
                if descriptor[8] & 0x80:
                    source.seek(3 * (2 << (descriptor[8] & 7)), os.SEEK_CUR)
                if not source.read(1):
                    return 'tweet_gif'
            elif marker != b'!' or not source.read(1):
                return 'tweet_gif'
            while length := source.read(1):
                if not length[0]:
                    break
                source.seek(length[0], os.SEEK_CUR)


def require_no_unknown_copy(x,cid,attempt_id,digest):
    # Run under connection.lock just before a new upload is recorded. The
    # display's recent-history window cannot prove the absence of an older
    # unknown upload for these bytes, including receipts from .136/.138.
    with os.scandir(x.root) as entries:
        for entry in entries:
            if not re.fullmatch(r'[a-f0-9]{64}\.json',entry.name):
                continue
            path=Path(entry.path)
            row=read_metadata(path)
            if (row is not None and row.get('connection_id')==cid and row.get('kind')=='upload'
                    and row.get('state')=='RESULT_UNKNOWN' and row.get('attempt_id')!=attempt_id
                    and row.get('input',{}).get('sha256')==digest
                    and x._attempt_path(cid,'upload',row.get('attempt_id'))==path):
                raise WCEError('X_ORIGINAL_MEDIA_RESULT_UNKNOWN')


def capture(x,path,source,*,expected_sha256=None,check_duplicate=None):
    """Atomically retain exact stable bytes; never overwrite an older capture."""
    artifact=path.with_suffix('.media')
    temporary=x.root/('.media-capture-'+uuid.uuid4().hex)
    fd=None
    try:
        original_pin = file_state(source.stat(follow_symlinks=False))
        digest=sha256();size=0;head=b''
        fd=os.open(temporary,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        for chunk in FileSource(source.parent).iter_html(source.name, expected_state=original_pin):
            if len(head)<512:head=(head+chunk)[:512]
            digest.update(chunk);size+=len(chunk)
            view=memoryview(chunk)
            while view:
                written=os.write(fd,view)
                if written<=0:raise OSError('capture write failed')
                view=view[written:]
        os.fsync(fd);os.close(fd);fd=None
        mime,category=media_type(head,source.suffix)
        if mime == 'image/gif':
            category = gif_category(temporary)
        content={'sha256':digest.hexdigest(),'bytes':size}
        if expected_sha256 is not None and content['sha256'] != expected_sha256:
            raise WCEError('X_ATTEMPT_CONFLICT')
        if check_duplicate:
            check_duplicate(content['sha256'])
        # All legitimate capture writers hold the existing connection.lock.
        # Atomic rename publishes complete bytes in one step; unlike link/unlink
        # it cannot strand nlink=2 after a crash. Never replace an existing input.
        if os.path.lexists(artifact):
            check=sha256();count=0
            for chunk in source_bytes(artifact):check.update(chunk);count+=len(chunk)
            if count!=size or check.hexdigest()!=content['sha256']:raise WCEError('X_ATTEMPT_CONFLICT')
        else:
            os.rename(temporary,artifact)
        if os.path.lexists(temporary):temporary.unlink()
        directory=os.open(x.root,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
        return content,mime,category,artifact,list(file_state(artifact.stat(follow_symlinks=False))),list(original_pin)
    finally:
        if fd is not None:os.close(fd)
        if os.path.lexists(temporary):temporary.unlink()


def save(path,row):
    atomic_write(path,row,maximum=None)
    return row


def error(row,exc):
    code=getattr(exc,'code','X_RESPONSE_UNKNOWN')
    row['error']=code if type(code)is str and (code.startswith('X_HTTP_')or code in {
        'X_MEDIA_RESPONSE_INCOMPLETE','X_MEDIA_IDENTITY_MISMATCH','X_INVALID_PLATFORM_ID',
        'LOCAL_FILE_CHANGED','INVALID_LOCAL_FILE','X_MEDIA_SEGMENT_INVALID'})else 'X_RESPONSE_UNKNOWN'
    if type(code)is str and code.startswith('X_HTTP_4') and code!='X_HTTP_408':row['state']='REJECTED'
    if isinstance(exc, XResponseUnknown):
        row['error_kind'] = exc.kind
    if getattr(exc, 'media_transport', None):
        row['media_transport'] = exc.media_transport
    # UNKNOWN retains its in-flight phase; no new INIT/APPEND/FINALIZE.


def accept(x,row,value,*,ready=False):
    data=value.get('data')if type(value)is dict else None
    if type(data)is not dict:raise WCEError('X_MEDIA_RESPONSE_INCOMPLETE')
    known=row.get('result',{});result=dict(known)
    if 'id'in data:
        mid=identifier(data['id'])
        if known.get('media_id')not in (None,mid):raise WCEError('X_MEDIA_IDENTITY_MISMATCH')
        result['media_id']=mid
    if 'media_key'in data:
        key=data['media_key']
        if type(key)is not str or not key or known.get('media_key')not in (None,key):raise WCEError('X_MEDIA_IDENTITY_MISMATCH')
        result['media_key']=key
    if 'expires_after_secs'in data:
        ttl=data['expires_after_secs']
        if type(ttl)is not int or ttl<=0:raise WCEError('X_MEDIA_RESPONSE_INCOMPLETE')
        expiry=x.clock()+ttl
        if not math.isfinite(expiry):raise WCEError('X_MEDIA_RESPONSE_INCOMPLETE')
        result['expires_at']=expiry
    if not all(k in result for k in ('media_id','media_key','expires_at')):raise WCEError('X_MEDIA_RESPONSE_INCOMPLETE')
    processing=data.get('processing_info')
    if processing is not None:
        if type(processing)is not dict or processing.get('state')not in {'pending','in_progress','succeeded','failed'}:raise WCEError('X_MEDIA_RESPONSE_INCOMPLETE')
        state=processing['state'];row['processing_state']=state
        if state=='failed':row.update(state='REJECTED',phase='PROCESSING',error='X_MEDIA_PROCESSING_FAILED')
        elif state=='succeeded':row.update(state='SUCCEEDED',phase='READY');row.pop('error',None)
        else:
            delay=processing.get('check_after_secs',1)
            if type(delay)is not int or delay<0:raise WCEError('X_MEDIA_RESPONSE_INCOMPLETE')
            next_check=x.clock()+delay
            if not math.isfinite(next_check):raise WCEError('X_MEDIA_RESPONSE_INCOMPLETE')
            row.update(state='PROCESSING',phase='PROCESSING',next_check_at=next_check,check_after_secs=delay);row.pop('error',None)
    elif ready:
        row.update(state='SUCCEEDED',phase='READY');row.pop('error',None)
    row['result']=result
    row.pop('query_error',None)
    row.pop('query_error_kind',None)
    row.pop('query_media_transport',None)
    if 'error' not in row:
        row.pop('error_kind',None)
        row.pop('media_transport',None)


def poll(x,cid,path,row,*,publication_media=False,binding_revision=None):
    """Optional GET of known processing only, never upload bytes or create post."""
    if row['state']in {'SUCCEEDED','REJECTED','EXPIRED'}:return row
    known=row.get('result',{})
    if not known.get('media_id')or row.get('phase')not in {'FINALIZE_UNKNOWN','PROCESSING'}:return row
    if known['expires_at']<=x.clock():return save(path,row|{'state':'EXPIRED','error':'X_MEDIA_EXPIRED'})
    if x.clock()<row.get('next_check_at',0):return row
    token=_media_access(x,cid,row,binding_revision,publication_media,choice='media_status')
    try:
        with x_spending.request(x.api, 'media_status', known['media_id']):
            value=x.api.media_status(token,known['media_id'])
        # Missing processing_info cannot prove an unacknowledged FINALIZE was
        # accepted. Only explicit processing progress/terminal state reconciles.
        data=value.get('data')if type(value)is dict else None
        if type(data)is not dict or type(data.get('processing_info'))is not dict:raise WCEError('X_MEDIA_RESPONSE_INCOMPLETE')
        accept(x,row,value)
    except Exception as exc:
        # A failed GET is not a failed upload: retain the original phase/identity.
        row['query_error']=getattr(exc,'code','X_RESPONSE_UNKNOWN')if isinstance(exc,WCEError)else 'X_RESPONSE_UNKNOWN'
        row.pop('query_error_kind', None)
        row.pop('query_media_transport', None)
        if isinstance(exc, XResponseUnknown):
            row['query_error_kind'] = exc.kind
        if getattr(exc, 'media_transport', None):
            row['query_media_transport'] = exc.media_transport
    return save(path,row)


def failure_details(row):
    query = row.get('query_error')
    code = query or row.get('error')
    kind = row.get('query_error_kind' if query else 'error_kind')
    status = re.fullmatch(r'X_HTTP_([45][0-9]{2})', code) if type(code) is str else None
    if not status and kind not in ('TIMEOUT', 'TRANSPORT_ERROR', 'RESPONSE_DECODE_ERROR'):
        return {}
    fields = {'operation_phase': ('MEDIA_STATUS' if query else row.get('phase', 'SIMPLE_UPLOAD'))}
    if status:
        fields.update(code=code, http_status=int(status[1]))
    if kind in ('TIMEOUT', 'TRANSPORT_ERROR', 'RESPONSE_DECODE_ERROR'):
        fields.update(code='X_RESPONSE_UNKNOWN', error_kind=kind)
    transport = row.get('query_media_transport' if query else 'media_transport')
    if isinstance(transport, dict):
        fields.update(media_transport_fields(transport))
    return fields


def recovery(row):
    if row['state'] == 'RESULT_UNKNOWN':
        phase = row.get('phase')
        if phase == 'FINALIZE_UNKNOWN' and row.get('result', {}).get('media_id'):
            return 'VERIFY_ORIGINAL_MEDIA'
        if phase == 'APPEND_UNKNOWN':
            return 'SEGMENT_UNCONFIRMED'
        return 'NO_VERIFIABLE_MEDIA_ID'
    if row['state'] == 'PROCESSING':
        return 'VERIFY_ORIGINAL_MEDIA'
    if row['state'] == 'UPLOADING' and row.get('media_protocol') == 'X_V2_CHUNKED':
        return 'CONTINUE_ORIGINAL_MEDIA'
    if row['state'] == 'EXPIRED':
        return 'MEDIA_EXPIRED'
    return None


def _media_access(x,cid,row,binding_revision,publication_media,*,choice='media_upload'):
    from .x_cost_policy import require_cost
    with locked(x.root/'connection.lock'):
        snapshot=x._load()
        connection=x._connection(cid,snapshot,binding_revision=binding_revision)
        x.require_upload_publication(cid,row['attempt_id'],publication_media)
        require_cost(x,connection,choice)
        return x._access(snapshot,cid,row,publishing=True)


def poll_original(x,cid,attempt_id,*,binding_revision=None,publication_media=False):
    path=x._attempt_path(cid,'upload',attempt_id)
    try:
        with locked(path.with_suffix('.upload.lock'),nonblocking=True):
            _,row=x._receipt(cid,'upload',attempt_id)
            return poll(x,cid,path,row,publication_media=publication_media,binding_revision=binding_revision)
    except WCEError as error:
        if error.code!='CONNECTION_BUSY':
            raise
        return x._receipt(cid,'upload',attempt_id)[1]


def resume(x,cid,attempt_id,binding_revision,digest):
    path=x._attempt_path(cid,'upload',attempt_id)
    with locked(path.with_suffix('.upload.lock')):
        _,row=x._receipt(cid,'upload',attempt_id)
        if not row or row.get('input',{}).get('sha256')!=digest:
            raise WCEError('X_ATTEMPT_CONFLICT')
        if row.get('media_protocol')!='X_V2_CHUNKED':
            raise WCEError('X_ORIGINAL_MEDIA_UNAVAILABLE')
        return advance(x,cid,path,row,path.with_suffix('.media'),
                       publication_media=True,binding_revision=binding_revision)


def advance(x,cid,path,row,artifact,*,publication_media,binding_revision):
    if row['state'] in {'SUCCEEDED','REJECTED','EXPIRED','RESULT_UNKNOWN','PROCESSING'}:
        if recovery(row)=='VERIFY_ORIGINAL_MEDIA':
            return poll(x,cid,path,row,publication_media=publication_media,binding_revision=binding_revision)
        return row
    if row['phase']=='PREPARED':
        token=_media_access(x,cid,row,binding_revision,publication_media)
        row.update(state='RESULT_UNKNOWN',phase='INIT_UNKNOWN');save(path,row)
        try:
            with x_spending.request(x.api,'media'):
                accept(x,row,x.api.media_initialize(token,row['input']['bytes'],row['media_type'],row['media_category']))
            row.update(state='UPLOADING',phase='APPENDING',confirmed_bytes=0,next_segment=0)
        except Exception as exc:error(row,exc);return save(path,row)
        save(path,row)
    if row['result']['expires_at']<=x.clock():return save(path,row|{'state':'EXPIRED','error':'X_MEDIA_EXPIRED'})
    stream=FileSource(artifact.parent).iter_html(artifact.name,expected_state=row['source_state'],offset=row['confirmed_bytes'])
    buffer=bytearray()
    try:
        while True:
            # Exhaust the stable source stream before FINALIZE; its final check
            # matters even when the last block exactly fills a segment.
            while len(buffer)<SEGMENT_BYTES:
                try:buffer.extend(next(stream))
                except StopIteration:break
            if not buffer:break
            chunk=bytes(buffer[:SEGMENT_BYTES]);del buffer[:SEGMENT_BYTES]
            index=row['next_segment']
            if index>9999:raise WCEError('X_MEDIA_SEGMENT_INVALID') # official protocol range
            if row['result']['expires_at']<=x.clock():
                return save(path,row|{'state':'EXPIRED','error':'X_MEDIA_EXPIRED'})
            try:
                token=_media_access(x,cid,row,binding_revision,publication_media)
            except WCEError as exc:
                return save(path,row|{'error':exc.code})
            row.update(state='RESULT_UNKNOWN',phase='APPEND_UNKNOWN');save(path,row)
            try:
                with x_spending.request(x.api,'media'):
                    x.api.media_append(token,row['result']['media_id'],index,chunk)
            except Exception as exc:error(row,exc);return save(path,row)
            row.update(state='UPLOADING',phase='APPENDING',confirmed_bytes=row['confirmed_bytes']+len(chunk),next_segment=index+1)
            save(path,row)
    except Exception as exc:
        # Local file mismatch before send cannot be hidden as a platform reject.
        row.update(state='SOURCE_UNAVAILABLE',error=getattr(exc,'code','INVALID_LOCAL_FILE'));return save(path,row)
    finally:stream.close()
    try:
        for _ in FileSource(artifact.parent).iter_html(artifact.name,expected_state=row['source_state'],offset=row['input']['bytes']):pass
    except Exception as exc:
        return save(path,row|{'state':'SOURCE_UNAVAILABLE','error':getattr(exc,'code','INVALID_LOCAL_FILE')})
    if row['confirmed_bytes']!=row['input']['bytes']:return save(path,row|{'state':'SOURCE_UNAVAILABLE','error':'LOCAL_FILE_CHANGED'})
    if row['result']['expires_at']<=x.clock():
        return save(path,row|{'state':'EXPIRED','error':'X_MEDIA_EXPIRED'})
    try:
        token=_media_access(x,cid,row,binding_revision,publication_media)
    except WCEError as exc:
        return save(path,row|{'error':exc.code})
    row.update(state='RESULT_UNKNOWN',phase='FINALIZE_UNKNOWN');save(path,row)
    try:
        with x_spending.request(x.api,'media'):
            value=x.api.media_finalize(token,row['result']['media_id'])
        accept(x,row,value,ready=True)
    except Exception as exc:error(row,exc)
    return save(path,row)


def upload(x,cid,attempt_id,path,*,binding_revision=None,publication_media=False,expected_sha256=None):
    source=Path(path);x._connection(cid,binding_revision=binding_revision)
    # Keep the legacy simple image endpoint/fingerprint and UNKNOWN semantics.
    stream=source_bytes(source)
    try:
        first=next(stream);mime,category=media_type(first[:512],source.suffix)
        if category=='tweet_image':
            raw=bytearray(first)
            for chunk in stream:
                raw.extend(chunk)
                if len(raw) > SIMPLE_IMAGE_BYTES:
                    break
        else:
            raw=None
        if raw is not None and len(raw) <= SIMPLE_IMAGE_BYTES:
            raw=bytes(raw)
            content={'sha256':sha256(raw).hexdigest(),'bytes':len(raw)}
            if expected_sha256 is not None and content['sha256'] != expected_sha256:
                raise WCEError('X_ATTEMPT_CONFLICT')
            def send(token):
                data=x.api.upload(token,raw)['data'];mid=identifier(data.get('id'))
                if type(data.get('media_key'))is not str or type(data.get('expires_after_secs'))is not int or data['expires_after_secs']<=0:raise WCEError('X_MEDIA_RESPONSE_INCOMPLETE')
                if data.get('processing_info')and data['processing_info'].get('state')!='succeeded':raise WCEError('X_MEDIA_PROCESSING_NOT_COMPLETE')
                return {'media_id':mid,'media_key':data['media_key'],'expires_at':x.clock()+data['expires_after_secs']}
            return x._write_once(cid,'upload',attempt_id,content,send,binding_revision=binding_revision,
                                 publication_media=publication_media)
    finally:stream.close()
    receipt_path=x._attempt_path(cid,'upload',attempt_id)
    with locked(receipt_path.with_suffix('.upload.lock')):
        with locked(x.root/'connection.lock'):
            state=x._load()
            connection=x._connection(cid,state,binding_revision=binding_revision)
            binding_revision=x._binding_revision(connection)
            x._native_attempt_owner(state,cid,'upload',attempt_id)
            _,old=x._receipt(cid,'upload',attempt_id)
            x.require_upload_publication(cid,attempt_id,publication_media)
            x_spending.require_enabled(x,connection)
            source_key = sha256(os.fsencode(source)).hexdigest()
            if (old and old.get('source_key') == source_key and
                    old.get('original_source_state') == list(file_state(source.stat(follow_symlinks=False)))):
                if expected_sha256 is not None and old['input']['sha256'] != expected_sha256:
                    raise WCEError('X_ATTEMPT_CONFLICT')
                artifact=receipt_path.with_suffix('.media')
                row=old
            else:
                check_duplicate = None if old else lambda digest: require_no_unknown_copy(x,cid,attempt_id,digest)
                content,mime,category,artifact,pin,original_pin=capture(
                    x,receipt_path,source,expected_sha256=expected_sha256,check_duplicate=check_duplicate)
                if old is not None:
                    if old['fingerprint']!=x_fingerprint(content):raise WCEError('X_ATTEMPT_CONFLICT')
                    if old.get('media_protocol')!='X_V2_CHUNKED':return old
                    if old['media_type']!=mime or (old['media_category']!=category and mime!='image/gif'):
                        raise WCEError('X_ATTEMPT_CONFLICT')
                    row=old
                else:
                    row={'connection_id':cid,'kind':'upload','attempt_id':attempt_id,'fingerprint':x_fingerprint(content),
                         'state':'UPLOADING','created_at':x.clock(),'input':content,'media_protocol':'X_V2_CHUNKED',
                         'phase':'PREPARED','media_type':mime,'media_category':category,'source_state':pin,
                         'application_scope':connection['credential_scope']}
                    if 'payer_route' in connection:row['payer_route']=connection['payer_route']
                row.update(source_key=source_key,original_source_state=original_pin)
                save(receipt_path,row)
        return advance(x,cid,receipt_path,row,artifact,publication_media=publication_media,
                       binding_revision=binding_revision)


def x_fingerprint(content):
    # Exact legacy serialization, retained for old receipts and callers.
    from .x_platform import fingerprint
    return fingerprint(content)
