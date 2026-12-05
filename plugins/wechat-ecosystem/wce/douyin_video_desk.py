"""Local, account-owned Douyin video drafts and pinned canvas films."""
from base64 import b64decode, b64encode
from errno import EDQUOT, ENOSPC
from hashlib import sha256
import os
import re
from time import time

from .bounded_file import FileSource, file_state
from .contracts import WCEError
from .douyin_auth import H5_VIDEO_MIME, MAX_POST_BYTES
from .douyin_h5 import scan_image
from .douyin_studio_broker import REF, STUDIO_JSON_BYTES, StudioClient, page, studio_json
from .own_bootstrap_security import path_check
from .own_connection_policy import atomic_write, locked, read_optional
from .own_connection_registry import container
from .prepared_contracts import strict_validate
from .service import digest
from .tools import schema
from .video_director_protocol import PROJECT, HANDLE

TOOL = 'wce.ui.douyin.video'
STAGE = 'own.douyin.drafts.stage'
ACCOUNT = {'type':'string','pattern':'^douyin-[a-f0-9]{32}$'}
TEXT = {'type':'string'}
TOPICS = {'type':'array','items':{'type':'string','minLength':1}}
INTEGER = {'type':'integer','minimum':0}
SOURCE = schema({'project_id':PROJECT,'work_id':PROJECT,'delivery_id':PROJECT,'sha256':HANDLE})
CHUNK = 256 * 1024
ITEM = {'type':'string','pattern':r'^[^\x00-\x20]{1,512}$'}
CURSOR = {'type':'string','pattern':r'^[0-9]{1,19}$'}


def action(name, required=None, optional=None):
    return schema({'operation':{'const':name,'type':'string'},'connection_id':ACCOUNT,**(required or {})},optional)


SPEC = {'type':'object','oneOf':[
    action('LIST'),action('PROJECTS'),
    action('REMOTE_DRAFTS',optional={'cursor':PROJECT,'count':{'type':'integer','minimum':1,'maximum':20}}),
    action('REMOTE_READ',{'draft_ref':PROJECT}),
    action('REMOTE_PLAYBACK',{'draft_ref':PROJECT,'offset':INTEGER}),
    action('REMOTE_SAVE',{'draft_ref':PROJECT,'revision':INTEGER,'caption':TEXT,'topics':TOPICS,
                         'visibility':{'type':'integer','enum':[0,1,2]}},
           {'short_title':TEXT,'download_type':{'type':'integer','enum':[1,2]}}),
    action('REMOTE_POST',{'draft_ref':PROJECT,'revision':INTEGER,'confirm':{'const':True,'type':'boolean'}}),
    action('REMOTE_POST_STATUS',{'draft_ref':PROJECT},{'request_key':{'type':'string','pattern':r'^[A-Za-z0-9._-]{12,96}$'}}),action('CONNECT_STUDIO'),action('GRANT_DATA'),
    action('WORK_METRICS',{'item_id':ITEM}),
    action('WORK_COMMENTS',{'item_id':ITEM},{'cursor':CURSOR}),
    action('WORK_REPLIES',{'item_id':ITEM,'comment_id':ITEM},{'cursor':CURSOR}),
    action('WORKS',optional={'cursor':CURSOR}),action('FILMS',{'project_id':PROJECT}),
    action('STAGE_CANVAS',{'source':SOURCE}),
    action('LOCAL_CHUNK',{'sha256':HANDLE,'size':{'type':'integer','minimum':1},
           'offset':INTEGER,'format':{'type':'string','enum':['mp4','mov']},
           'data':{'type':'string','maxLength':350000}}),
    action('READ',{'draft_id':PROJECT}),
    action('PLAYBACK',{'draft_id':PROJECT,'offset':INTEGER}),
    action('COVER',{'draft_id':PROJECT}),
    action('SAVE',{'draft_id':PROJECT,'revision':INTEGER,'caption':TEXT,'topics':TOPICS,
                   'visibility':{'type':'integer','enum':[0,1,2]},'cover_ms':INTEGER},
           {'short_title':TEXT,'download_type':{'type':'integer','enum':[1,2]}}),
    action('HANDOFF',{'draft_id':PROJECT,'revision':INTEGER,'confirm':{'const':True,'type':'boolean'}}),
    action('HANDOFF_STATUS',{'draft_id':PROJECT}),
]}
STAGE_SPEC = {'type':'object','oneOf':[schema({'connection_id':ACCOUNT,'source':SOURCE}),
    schema({'action':{'type':'string','const':'accounts'}})]}


class VideoDesk:
    def __init__(self, binding, handoff, director):
        self.binding = binding
        self.handoff = handoff
        self.director = director
        self.studio = StudioClient(binding)
        self.remote_media={}

    def account_root(self, connection, *, create=False):
        if connection not in self.binding._read():
            raise WCEError('DOUYIN_ACCOUNT_MISMATCH')
        root = self.binding.root / (connection + '-video-desk')
        if create:
            return container(root.parent, root.name)
        if os.path.lexists(root):
            path_check(root, True)
        return root

    def read(self, root, identifier):
        row = read_optional(root / (identifier + '.json'))
        if type(row) is not dict or row.get('id') != identifier:
            raise WCEError('DOUYIN_DRAFT_NOT_FOUND')
        return row

    def rows(self, root):
        if not root.is_dir():
            return []
        return sorted((self.read(root,p.stem) for p in root.glob('*.json')),
                      key=lambda row:(row['updated_at'],row['id']),reverse=True)

    def update(self, root, row):
        atomic_write(root / (row['id']+'.json'),row)
        return row

    def insert(self, root, media, source, title=''):
        identifier=digest([media['sha256'],source])[:32]
        previous=read_optional(root/(identifier+'.json'))
        if previous is not None:
            return previous
        return self.update(root,{'id':identifier,'revision':1,'state':'DRAFT',
            'media':media,'source':source,'caption':title,'topics':[],'visibility':0,
            'cover_seconds':0,'updated_at':int(time())})

    def canvas_work(self, project, work):
        from .video_director import lookup
        director = self.director.director
        root, pin = director.project(project)
        state = director.load(project,director.storage(root,pin))
        return root, lookup(state['works'],work,'DIRECTOR_WORK_NOT_FOUND')

    def canvas_media(self, source):
        from .video_director_delivery import work_video
        root, work = self.canvas_work(source['project_id'],source['work_id'])
        _, _, asset = work_video(root,work,source)
        if asset['sha256']!=source['sha256']:
            raise WCEError('DOUYIN_MEDIA_CHANGED')
        return {'sha256':asset['sha256'],'bytes':asset['bytes'],'seconds':asset['seconds'],'format':'mp4'},work

    def films(self, project):
        director=self.director.director
        root,pin=director.project(project)
        state=director.load(project,director.storage(root,pin))
        return [{'project_id':project,'work_id':work['id'],'delivery_id':identifier,
                 'sha256':film['file']['sha256'],'title':film['title'],'work_title':work['title']}
                for work in state['works'].values() for identifier,film in work.get('films',{}).items()]

    def import_chunk(self, root, args):
        from .video_jobs import probe

        name=args['sha256']+'.'+args['format']
        final=root/name
        source={'kind':'LOCAL','name':name}
        total, offset = args['size'],args['offset']
        try:
            block=b64decode(args['data'],validate=True)
        except ValueError:
            raise WCEError('DOUYIN_MEDIA_INVALID') from None
        if not 0<len(block)<=CHUNK or offset+len(block)>total:
            raise WCEError('DOUYIN_MEDIA_INVALID')
        if os.path.lexists(final):
            path_check(final)
            size=final.stat().st_size
            if size!=total or b''.join(FileSource(root).iter_html(name,offset=offset,length=len(block)))!=block:
                raise WCEError('DOUYIN_MEDIA_CHANGED')
        else:
            part=root/('.pending-'+name)
            fd=os.open(part,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
            try:
                size=os.fstat(fd).st_size
                if offset<size and offset+len(block)<=size and os.pread(fd,len(block),offset)==block:
                    pass
                elif offset==size:
                    with os.fdopen(fd,'ab',closefd=False) as stream:
                        stream.write(block)
                        stream.flush()
                        os.fsync(fd)
                    size+=len(block)
                else:
                    raise WCEError('DOUYIN_UPLOAD_OFFSET_CHANGED')
            finally:
                os.close(fd)
            if size<total:
                return {'status':'IMPORTING','next_offset':size}
            content=sha256()
            for chunk in FileSource(root).iter_html(part.name):
                content.update(chunk)
            if size!=total or content.hexdigest()!=args['sha256']:
                part.unlink()
                raise WCEError('DOUYIN_MEDIA_CHANGED')
            try:
                facts=probe(str(part),error='DOUYIN_MEDIA_INVALID')
                if facts.get('playable') is not True or not facts.get('seconds',0)>0:
                    raise WCEError('DOUYIN_MEDIA_INVALID')
            except WCEError:
                part.unlink()
                raise
            if media_format(part)!=args['format']:
                part.unlink()
                return {'status':'VIDEO_FORMAT_MISMATCH'}
            os.replace(part,final)
        facts=probe(str(final),error='DOUYIN_MEDIA_INVALID')
        asset={'bytes':total,'sha256':args['sha256'],'format':args['format'],'seconds':facts['seconds']}
        return {'status':'IMPORTED','draft':self.insert(root,asset,source)}

    def cover(self, root, row):
        from .video_director_delivery import work_video
        from .video_director_frame import read

        source,media=row['source'],row['media']
        if source['kind']=='CANVAS':
            location,work=self.canvas_work(source['project_id'],source['work_id'])
            file,pin,asset=work_video(location,work,source)
            if asset['sha256']!=media['sha256']:
                raise WCEError('DOUYIN_MEDIA_CHANGED')
            path=location/file['path']
        else:
            path=root/source['name']
            path_check(path)
            pin=file_state(path.lstat())
            if pin[2]!=media['bytes']:
                raise WCEError('DOUYIN_MEDIA_CHANGED')
        if source['kind']=='LOCAL':
            from .studio_projects import pinned_digest
            if pinned_digest(root,path.name,pin)!=media['sha256']:
                raise WCEError('DOUYIN_MEDIA_CHANGED')
        sample=min(round(row['cover_seconds']*1000000),round(media['seconds']*1000000)-1)
        return read(path,pin,media['sha256'],sample,media['seconds'])

    def playback(self, root, row, offset):
        media=row['media']
        if offset>=media['bytes']:
            raise WCEError('DOUYIN_MEDIA_OFFSET')
        source=row['source']
        if source['kind']=='CANVAS':
            from .video_director_delivery import chunk
            location,work=self.canvas_work(source['project_id'],source['work_id'])
            result=chunk(location,work,dict(source,offset=offset))
            if result['sha256']!=media['sha256']:
                raise WCEError('DOUYIN_MEDIA_CHANGED')
            return result
        name=source['name']
        if name!=media['sha256']+'.'+media['format']:
            raise WCEError('DOUYIN_MEDIA_CHANGED')
        info=path_check(root/name)
        if info[2]!=media['bytes']:
            raise WCEError('DOUYIN_MEDIA_CHANGED')
        content=b''.join(FileSource(root).iter_html(name,offset=offset,length=min(CHUNK,media['bytes']-offset)))
        if path_check(root/name)!=info:
            raise WCEError('DOUYIN_MEDIA_CHANGED')
        return {'offset':offset,'total':media['bytes'],'sha256':media['sha256'],'bytes':b64encode(content).decode('ascii')}

    def source_file(self, root, row):
        from .video_director_delivery import work_video
        source, media = row['source'], row['media']
        if source['kind']=='CANVAS':
            location,work=self.canvas_work(source['project_id'],source['work_id'])
            file,pin,asset=work_video(location,work,source)
            if asset['sha256']!=media['sha256']:
                raise WCEError('DOUYIN_MEDIA_CHANGED')
            return location,file['path'],pin
        name=source['name']
        if name!=media['sha256']+'.'+media['format']:
            raise WCEError('DOUYIN_MEDIA_CHANGED')
        path=root/name
        path_check(path)
        return root,name,file_state(path.lstat())

    def fetch_work(self, connection, operation, args):
        paths={'WORKS':('/works/list','list'), 'WORK_METRICS':('/works/metrics','metrics'),
               'WORK_COMMENTS':('/works/comments','comments'), 'WORK_REPLIES':('/works/replies','replies')}
        route,action=paths[operation]
        capability=self.studio.call(connection,'/capabilities',{})
        if capability['status']!='ACTIVE':
            return {'status':capability['status']}
        actions=capability.get('actions')
        if type(actions)is not dict:
            return {'status':'PROVIDER_UNAVAILABLE'}
        payload={k:args[k] for k in ('item_id','comment_id','cursor') if k in args}
        if 'cursor' in payload:
            payload['cursor']=int(payload['cursor'])
        result=self.studio.read(connection,actions,action,route,payload)
        if operation=='WORK_METRICS' and result['status']=='OBSERVED' and (
                type(result.get('item'))is not dict or result['item'].get('item_id')!=args['item_id']):
            return {'status':'RESULT_UNKNOWN'}
        return page(result)

    def delivery_status(self, root, connection, row):
        transfer=row.get('transfer')
        if not transfer:
            return {'status':'NOT_PREPARED'}
        key,phase=transfer['key'],transfer['phase']
        target,status_op,suffix={
            'UPLOAD':('/assets/status','STORED','asset'),
            'DRAFT':('/drafts/status','DRAFT','draft'),
            'POST':('/postings/status','SCAN_READY','post'),
        }[phase]
        result=self.studio.call(connection,target,{'request_key':f'{key}-{suffix}'})
        if phase=='POST':
            return self.post_receipt(root,connection,row,result)
        if result['status']==status_op:
            return self.remember_transfer(root,row,result)
        if result['status']=='NOT_FOUND':
            return {'status':'RESULT_UNKNOWN','phase':phase}
        return {'status':result['status'],'phase':phase}

    def remember_transfer(self, root, row, reply):
        transfer=row['transfer']
        asset=reply.get('asset_ref')
        if type(asset)is not str or REF.fullmatch(asset) is None:
            return {'status':'RESULT_UNKNOWN'}
        if transfer['phase']=='UPLOAD':
            media=row['media']
            mime=reply.get('mime_type', 'video/mp4')
            if (reply.get('sha256')!=media['sha256'] or reply.get('bytes')!=media['bytes']
                    or mime!=H5_VIDEO_MIME[media['format']]):
                return {'status':'RESULT_UNKNOWN'}
            transfer=dict(transfer,asset=asset)
        elif transfer['phase']=='DRAFT':
            reference, revision = reply.get('draft_ref'),reply.get('revision')
            if (asset!=transfer['asset'] or type(reference)is not str or REF.fullmatch(reference) is None
                    or type(revision)is not int or revision!=1 or reply.get('metadata')!=self.post_metadata(row)):
                return {'status':'RESULT_UNKNOWN'}
            transfer=dict(transfer,draft=reference,draft_revision=revision)
        self.update(root,dict(row,transfer=transfer))
        return {'status':'DRAFT_SAVED' if 'draft' in transfer else 'MEDIA_STORED'}

    def post_metadata(self, row):
        return {'title':row['caption'],'private_status':row['visibility'],'hashtags':row['topics'],
                **{k:row[k] for k in ('short_title','download_type') if k in row}}

    def post_receipt(self, root, connection, row, reply):
        transfer=row['transfer']
        state=reply['status']
        if state not in {'SCAN_READY','PUBLISHED','EXPIRED'}:
            return {'status':'RESULT_UNKNOWN' if state=='NOT_FOUND' else state,'phase':'POST'}
        if (reply.get('request_key')!=transfer['key']+'-post' or reply.get('draft_ref')!=transfer.get('draft')
                or reply.get('revision')!=transfer.get('draft_revision')):
            return {'status':'RESULT_UNKNOWN','phase':'POST'}
        if state=='PUBLISHED':
            item=reply.get('item_id')
            if (reply.get('source')!='DOUYIN_CREATE_VIDEO' or type(item)is not str or
                    re.fullmatch(ITEM['pattern'],item) is None or type(reply.get('confirmed_at'))is not int):
                return {'status':'RESULT_UNKNOWN','phase':'POST'}
            receipt={k:reply[k] for k in ('item_id','confirmed_at','source')}
            self.update(root,dict(row,state='PUBLISHED',publication=receipt))
            return {'status':'PUBLISHED',**receipt}
        expires=reply.get('expires_at')
        if type(expires)is not int:
            return {'status':'RESULT_UNKNOWN','phase':'POST'}
        if row.get('state')=='PUBLISHED':
            return {'status':'RESULT_UNKNOWN','phase':'POST'}
        if state=='EXPIRED' or expires<=self.binding.clock():
            self.update(root,dict(row,state='EXPIRED'))
            return {'status':'EXPIRED','publication':'UNVERIFIED'}
        account=self.binding._read()[connection]
        try:
            image=scan_image(reply.get('schema'),self.binding.broker.base,account['application'],'/studio/media/')
        except WCEError as exc:
            return {'status':'QR_PAYLOAD_TOO_LARGE' if exc.code=='DOUYIN_QR_PAYLOAD_TOO_LARGE' else 'QR_UNAVAILABLE'}
        return {'status':'SCAN_READY','qr_image':image,'expires_at':expires,'publication':'UNVERIFIED',
                'tracking':reply.get('tracking')=='SIGNED_WEBHOOK'}

    def deliver(self, root, connection, row):
        transfer=row.get('transfer')
        if transfer and (transfer['phase']=='POST' or
                transfer['phase']=='UPLOAD' and 'asset' not in transfer or
                transfer['phase']=='DRAFT' and 'draft' not in transfer):
            return self.delivery_status(root,connection,row)
        meta=self.post_metadata(row)
        if not valid_metadata(meta):
            return {'status':'INVALID_METADATA'}
        if transfer is None:
            key='jdy-'+digest([connection,row['id'],row['revision'],meta])
            payload={'request_key':key+'-draft','asset_ref':'0'*32,'metadata':meta}
            if len(studio_json(payload))>STUDIO_JSON_BYTES:
                return {'status':'METADATA_TRANSPORT_LIMIT','max_bytes':STUDIO_JSON_BYTES}
            session=self.studio.call(connection,'/capabilities',{})
            if session['status']!='ACTIVE':
                return {'status':session['status']}
            media=row['media']
            capability=session.get('h5_video')
            if capability is None and 'h5_video' not in session:
                # Preserve the original MP4 contract on deployed pre-capability sites.
                if media['format']!='mp4':
                    return {'status':'MP4_REQUIRED'}
                limit=MAX_POST_BYTES
            else:
                if (type(capability) is not dict or capability.get('official_limit')!='128M'
                        or type(capability.get('max_bytes')) is not int or capability['max_bytes']<=0
                        or type(capability.get('formats')) is not dict):
                    return {'status':'MEDIA_CAPABILITY_UNAVAILABLE'}
                mime=H5_VIDEO_MIME[media['format']]
                if capability['formats'].get(mime)!=media['format']:
                    return {'status':'VIDEO_FORMAT_UNSUPPORTED'}
                limit=capability['max_bytes']
            if media['bytes']>limit:
                return media_limit(media['bytes'],limit)
            location,relative,pin=self.source_file(root,row)
            media=row['media']
            if pin[2]!=media['bytes']:
                raise WCEError('DOUYIN_MEDIA_CHANGED')
            # Validate the exact pinned bytes before any remote write.
            with FileSource(location).open_pinned(relative,expected_state=pin) as (fd,_):
                with os.fdopen(os.dup(fd),'rb') as stream:
                    if sha256_file(stream)!=media['sha256']:
                        raise WCEError('DOUYIN_MEDIA_CHANGED')
                    stream.seek(0)
                    row=self.update(root,dict(row,state='WAITING',transfer={'key':key,'phase':'UPLOAD'}))
                    result=self.studio.call(connection,'/assets',stream,**{
                        'Content-Type':H5_VIDEO_MIME[media['format']],'Content-Length':str(media['bytes']),
                        'X-Request-Key':key+'-asset','X-Asset-SHA256':media['sha256']})
            if result['status']!='STORED':
                status=result['status']
                if status in {'MEDIA_TOO_LARGE','STORAGE_EXHAUSTED','VIDEO_REQUIRED','INVALID_MEDIA'}:
                    self.update(root,{k:('DRAFT' if k=='state' else v) for k,v in row.items() if k!='transfer'})
                if status=='MEDIA_TOO_LARGE' and type(result.get('max_bytes')) is int and result['max_bytes']>0:
                    return media_limit(media['bytes'],result['max_bytes'])
                return {'status':status,'phase':'UPLOAD'}
            if self.remember_transfer(root,row,result)['status']!='MEDIA_STORED':
                return {'status':'RESULT_UNKNOWN','phase':'UPLOAD'}
            row=self.read(root,row['id'])
            transfer=row['transfer']
        key=transfer['key']
        if 'draft' not in transfer:
            row=self.update(root,dict(row,transfer=dict(transfer,phase='DRAFT')))
            result=self.studio.call(connection,'/drafts/create',{
                'request_key':key+'-draft','asset_ref':transfer['asset'],'metadata':meta})
            if result['status']!='DRAFT':
                return {'status':result['status'],'phase':'DRAFT'}
            if self.remember_transfer(root,row,result)['status']!='DRAFT_SAVED':
                return {'status':'RESULT_UNKNOWN','phase':'DRAFT'}
            row=self.read(root,row['id'])
            transfer=row['transfer']
        row=self.update(root,dict(row,transfer=dict(transfer,phase='POST')))
        result=self.studio.call(connection,'/postings/prepare',{
            'request_key':key+'-post','draft_ref':transfer['draft'],'revision':transfer['draft_revision'],'confirm':True})
        return self.post_receipt(root,connection,row,result)

    def remote_draft(self, connection, reference, *, edited=None):
        payload={'draft_ref':reference}
        route='/drafts/status'
        if edited is not None:
            route='/drafts/edit'
            payload.update(edited)
        reply=self.studio.call(connection,route,payload)
        if reply['status']=='DRAFT':
            asset,url,expires=reply.get('asset_ref'),reply.get('review_url'),reply.get('review_expires_at')
            if (reply.get('draft_ref')!=reference or type(asset)is not str or REF.fullmatch(asset) is None
                    or type(url)is not str or type(expires)is not int):
                return {'status':'RESULT_UNKNOWN'}
            self.remote_media[(connection,reference)]=(asset,url,expires)
        return {k:reply[k] for k in ('status','draft_ref','asset_ref','revision','metadata','max_bytes') if k in reply}

    def remote_post(self, root, connection, reference, args):
        original=args.get('request_key')
        if original:
            result=self.studio.call(connection,'/postings/status',{'request_key':original})
            if result.get('draft_ref')!=reference or result.get('request_key')!=original:
                return {'status':'RESULT_UNKNOWN'}
            return self.remote_post_view(connection,result)
        if not root.is_dir():
            return {'status':'NOT_PREPARED'}
        journal=root/('remote-'+reference+'.receipt')
        with locked(root/'writer.lock'):
            intent=read_optional(journal)
            if not intent:
                if args['operation']=='REMOTE_POST_STATUS':
                    return {'status':'NOT_PREPARED'}
                row=self.remote_draft(connection,reference)
                if row['status']!='DRAFT' or row.get('revision')!=args['revision']:
                    return {'status':'DRAFT_CHANGED'} if row['status']=='DRAFT' else row
                key='jdy-web-'+digest([connection,reference,args['revision']])
                intent={'request_key':key,'draft_ref':reference,'revision':args['revision']}
                prior=self.studio.call(connection,'/postings/status',{'request_key':key})
                if prior['status']=='NOT_FOUND':
                    atomic_write(journal,intent)
                    result=self.studio.call(connection,'/postings/prepare',dict(intent,confirm=True))
                else:
                    result=prior
            else:
                result=self.studio.call(connection,'/postings/status',{'request_key':intent['request_key']})
            if result['status'] not in {'SCAN_READY','PUBLISHED','EXPIRED'}:
                return {'status':'RESULT_UNKNOWN' if result['status']=='NOT_FOUND' else result['status']}
            if any(result.get(k)!=intent[k] for k in intent):
                return {'status':'RESULT_UNKNOWN'}
            return self.remote_post_view(connection,result)

    def remote_post_view(self, connection, result):
        state=result['status']
        if state=='PUBLISHED':
            item=result.get('item_id')
            if (type(item)is not str or re.fullmatch(ITEM['pattern'],item) is None
                    or result.get('source')!='DOUYIN_CREATE_VIDEO' or type(result.get('confirmed_at'))is not int):
                return {'status':'RESULT_UNKNOWN'}
            return {k:result[k] for k in ('status','item_id','confirmed_at','source')}
        deadline=result.get('expires_at')
        if type(deadline)is not int:
            return {'status':'RESULT_UNKNOWN'}
        if state=='EXPIRED' or deadline<=self.binding.clock():
            return {'status':'EXPIRED','publication':'UNVERIFIED'}
        account=self.binding._read()[connection]
        try:
            qr=scan_image(result.get('schema'),self.binding.broker.base,account['application'],'/studio/media/')
        except WCEError as exc:
            return {'status':'QR_PAYLOAD_TOO_LARGE' if exc.code=='DOUYIN_QR_PAYLOAD_TOO_LARGE' else 'QR_UNAVAILABLE'}
        return {'status':'SCAN_READY','qr_image':qr,'expires_at':deadline,'publication':'UNVERIFIED',
                'tracking':result.get('tracking')=='SIGNED_WEBHOOK'}

    def remote(self, root,connection,args):
        action=args['operation']
        if action=='REMOTE_DRAFTS':
            return self.studio.call(connection,'/drafts/list',{key:args[key] for key in ('cursor','count') if key in args})
        reference=args['draft_ref']
        if action=='REMOTE_READ':
            return self.remote_draft(connection,reference)
        if action=='REMOTE_SAVE':
            metadata=self.post_metadata(args)
            if not valid_metadata(metadata):
                return {'status':'INVALID_METADATA'}
            return self.remote_draft(connection,reference,edited={'revision':args['revision'],'metadata':metadata})
        if action=='REMOTE_PLAYBACK':
            current=self.remote_media.get((connection,reference))
            if not current or current[2]<=self.binding.clock():
                found=self.remote_draft(connection,reference)
                if found['status']!='DRAFT':
                    return found
                current=self.remote_media[(connection,reference)]
            asset,url,_=current
            total,content,mime=self.studio.review(url,asset,args['offset'],CHUNK)
            return {'status':'OBSERVED','asset_ref':asset,'offset':args['offset'],'total':total,
                    'mime_type':mime,'bytes':b64encode(content).decode('ascii')}
        return self.remote_post(root,connection,reference,args)

    def operate(self, args):
        operation, connection = args['operation'], args['connection_id']
        root=self.account_root(connection,create=operation in {'LOCAL_CHUNK','STAGE_CANVAS','REMOTE_POST'})
        if operation.startswith('REMOTE_'):
            return self.remote(root,connection,args)
        if operation=='LIST':
            drafts=self.rows(root)
            return {'drafts':drafts,**self.studio.read_home(connection)}
        if operation=='CONNECT_STUDIO':
            result=self.studio.connect(connection)
            return {'status':result['status']}
        if operation=='GRANT_DATA':
            result=self.studio.call(connection,'/grant/start',{})
            return {k:result[k] for k in ('status','authorize_url','expires_at') if k in result}
        if operation in {'WORKS','WORK_METRICS','WORK_COMMENTS','WORK_REPLIES'}:
            return self.fetch_work(connection,operation,args)
        if operation=='PROJECTS':
            return {'projects':self.director.director.registered()}
        if operation=='FILMS':
            return {'films':self.films(args['project_id'])}
        if operation=='READ':
            return {'draft':self.read(root,args['draft_id'])}
        if operation=='COVER':
            return self.cover(root,self.read(root,args['draft_id']))
        if operation=='PLAYBACK':
            return self.playback(root,self.read(root,args['draft_id']),args['offset'])
        if not root.is_dir():
            raise WCEError('DOUYIN_DRAFT_NOT_FOUND')
        with locked(root/'writer.lock'):
            if operation=='LOCAL_CHUNK':
                try:
                    return self.import_chunk(root,args)
                except OSError as exc:
                    if exc.errno not in (ENOSPC,EDQUOT):
                        raise
                    return {'status':'LOCAL_STORAGE_EXHAUSTED'}
            if operation=='STAGE_CANVAS':
                source=args['source']
                asset,work=self.canvas_media(source)
                title=work['films'][source['delivery_id']]['title']
                return {'draft':self.insert(root,asset,dict(source,kind='CANVAS'),title)}
            row=self.read(root,args['draft_id'])
            if operation=='SAVE':
                if not valid_metadata(self.post_metadata(args)):
                    return {'status':'INVALID_METADATA'}
                if row['revision']!=args['revision'] or row['state']!='DRAFT':
                    raise WCEError('DOUYIN_DRAFT_CHANGED')
                if args['cover_ms']>round(row['media']['seconds']*1000):
                    raise WCEError('DOUYIN_COVER_OUTSIDE_VIDEO')
                fields={name:args[name] for name in ('caption','topics','visibility')}
                fields['cover_seconds']=args['cover_ms']/1000
                fields.update({name:args[name] for name in ('short_title','download_type') if name in args})
                if 'download_type' not in args:
                    row.pop('download_type',None)
                try:
                    return {'draft':self.update(root,dict(row,**fields,revision=row['revision']+1,updated_at=int(time())))}
                except WCEError as exc:
                    if exc.code!='CONNECTION_METADATA_LIMIT':
                        raise
                    return {'status':'LOCAL_DRAFT_STORAGE_LIMIT'}
            if operation=='HANDOFF':
                if row['revision']!=args['revision']:
                    raise WCEError('DOUYIN_DRAFT_CHANGED')
                return self.deliver(root,connection,row)
            return self.delivery_status(root,connection,row)


def valid_metadata(meta):
    titles=(meta['title'],meta.get('short_title',''))
    topics=meta['hashtags']
    return (all(all(ch.isprintable() or ch=='\n' for ch in title) for title in titles)
            and all(topic.isprintable() and '#' not in topic for topic in topics)
            and len(set(topics))==len(topics))


def media_limit(actual, maximum):
    return {'status':'MEDIA_TOO_LARGE','bytes':actual,'max_bytes':maximum,'official_limit':'128M'}


def media_format(path):
    """Identify the ISO container brand after the native video track probe."""
    with FileSource(path.parent).open_pinned(path.name) as (fd,info):
        length=info.st_size
        offset=0
        while offset+8<=length:
            header=os.pread(fd,16,offset)
            size=int.from_bytes(header[:4],'big')
            head=16 if size==1 else 8
            if size==1:
                size=int.from_bytes(header[8:16],'big')
            if size==0:
                size=length-offset
            if size<head or offset+size>length:
                return None
            if header[4:8]==b'ftyp':
                if size<head+8:
                    return None
                brand=os.pread(fd,4,offset+head)
                return {b'qt  ':'mov',b'M4A ':None}.get(brand,'mp4')
            offset+=size
        return 'mov' if offset==length else None


def sha256_file(stream):
    digest=sha256()
    for part in iter(lambda:stream.read(1024*1024),b''):
        digest.update(part)
    return digest.hexdigest()


class VideoDeskRouter:
    def __init__(self, inner, douyin, director):
        self.inner=inner
        self.douyin_desk=VideoDesk(douyin.douyin,douyin.handoff,director)

    def __getattr__(self,name):
        return getattr(self.inner,name)

    @property
    def _inline_probe_meta(self):
        return self.inner._inline_probe_meta

    @_inline_probe_meta.setter
    def _inline_probe_meta(self,value):
        self.inner._inline_probe_meta=value

    def list_tools(self):
        return self.inner.list_tools()+[
            {'name':TOOL,'title':'抖音视频工作台','description':'Read or save drafts and previews owned by the selected Douyin account.',
             'inputSchema':SPEC,'outputSchema':{'type':'object'},'_meta':{'ui':{'visibility':['app']}}},
            {'name':STAGE,'description':'List this workspace’s bound Douyin accounts or add an existing Canvas film to the explicitly chosen account’s local drafts. Uses original project, work, delivery and digest. Never publishes.',
             'inputSchema':STAGE_SPEC,'outputSchema':{'type':'object'},
             'annotations':{'destructiveHint':False,'openWorldHint':False,'idempotentHint':True}},
        ]

    def call(self,name,args):
        if name==TOOL:
            strict_validate(args,SPEC)
            return self.douyin_desk.operate(args)
        if name==STAGE:
            strict_validate(args,STAGE_SPEC)
            if args.get('action')=='accounts':
                return {'accounts':[{'connection_id':key,'display_name':row['nickname']}
                                    for key,row in self.douyin_desk.binding._read().items()]}
            return self.douyin_desk.operate(dict(args,operation='STAGE_CANVAS'))
        return self.inner.call(name,args)
