"""Require the operator's post-preview gesture for a managed full-eight production group."""
from contextvars import ContextVar
from secrets import token_hex
from time import time

from .own_connection_policy import locked, read_optional, atomic_write
from .service import digest
from .tools import schema
from .wechat_authorized_drafts import CONNECTION, REF
from .wechat_default_broadcast import account_path, current
from . import wechat_saved_audience as audience

TOOL = 'own.wechat.broadcast_review'
HOLD = 'WAITING_FOR_OFFICIAL_PREVIEW'
TTL = 900
_permit = ContextVar('full_eight_confirmed_dispatch', default=None)
REF_SPEC = {'type':'string','pattern':r'^[a-f0-9]{48}$'}
TOKEN = {'type':'string','pattern':'^[a-f0-9]{32}$'}

def descriptor():
    def op(name,fields):
        return schema({'connection_id':CONNECTION,'action':{'const':name,'type':'string'},**fields})
    return {'name':TOOL,'title':'本号群发预览和确认','description':'Open the selected eight-article group and explicitly confirm only after viewing its official WeChat preview.',
            'inputSchema':{'oneOf':[op('list',{}),op('open',{'draft_ref':REF_SPEC}),
                op('preview',{'draft_ref':REF_SPEC,'review_revision':TOKEN,'recipient_ref':REF_SPEC}),
                op('confirm',{'draft_ref':REF_SPEC,'review_revision':TOKEN})]},
            'annotations':{'openWorldHint':True},'_meta':{'ui':{'visibility':['app']}}}


def prefix(path,linked):
    return path.name+'-daily-'+str(linked['generation'])+'-'


def location(path,linked,ref):
    return path.parent / (prefix(path,linked)+ref+'.json')


def staged(linked,path,group_path,draft,send_key):
    ref=draft['draft_ref']
    marker=location(path,linked,ref)
    if not marker.exists():
        atomic_write(marker,{'group':group_path.name,'key':send_key,'draft_ref':ref,
                            'epoch':current(path,linked)})
    return {'state':HOLD,'draft_ref':ref,'article_count':8}


def is_protected(binding,linked,draft_ref,request_key):
    if not draft_ref:
        return False
    marker=location(account_path(binding,linked),linked,draft_ref)
    return marker.exists() and _permit.get()!=(linked['appid'],linked['generation'],draft_ref,request_key)


def remember_prepared(binding,linked,args,receipt):
    """Use only an independently prepared R7 object tied to this draft and this revision."""
    path=account_path(binding,linked)
    marker=location(path,linked,args['draft_ref'])
    if marker.exists() and receipt.get('state')=='ACCEPTED':
        atomic_write(marker.with_suffix('.prepared'),{
            'key':args['request_key'],'version':receipt['draft_version'],'until':receipt['ready_until']})


def call(binding,linked,args,opener=None):
    from . import wechat_managed_write as writes, wechat_authorized_drafts as drafts
    cid=args['connection_id']
    def business(action,**values):
        return writes.execute(binding,linked,{'connection_id':cid,'action':action,**values},opener)
    def original(ref):
        return drafts.read(binding,linked,{'connection_id':cid,'action':'read','draft_ref':ref},opener)
    action=args['action']
    path=account_path(binding,linked)
    if action=='list':
        refs=[file.stem.removeprefix(prefix(path,linked)) for file in path.parent.glob(prefix(path,linked)+'*.json')]
        return {'state':'OBSERVED','draft_refs':sorted(ref for ref in refs if REF.fullmatch(ref))}
    ref=args['draft_ref']
    marker=location(path,linked,ref)
    link=read_optional(marker)
    if not link:
        return {'state':'GROUP_NOT_FOUND'}
    group_path=path.parent/link['group']
    with locked(group_path.with_suffix('.lock')):
        group=read_optional(group_path)
        if not group:
            return {'state':'GROUP_NOT_FOUND'}
        send_key=link['key']
        if group.get('send_started'):
            original_job=business('publication_status',request_key=send_key)
            msg_id=original_job.get('msg_id')
            if not msg_id or original_job.get('mode')!='notify':
                return original_job
            polled=business('poll_broadcast',request_key=send_key,msg_id=msg_id)
            if polled.get('msg_id')==msg_id and polled.get('attempt_id')==original_job.get('attempt_id'):
                return polled
            return {**original_job,'poll':{'state':'UNAVAILABLE'}}
        with locked(path.with_suffix('.lock')):
            if current(path,linked)!=link['epoch'] or not link['epoch']:
                return {'state':'DISABLED'}
            draft=original(ref)
            if (draft.get('state')!='OBSERVED' or draft.get('article_count')!=8 or not draft.get('document_version')):
                return {'state':'GROUP_READBACK_UNAVAILABLE'}
            slots=group['slots']
            ordered=[slots[i]['source'] for i in sorted(slots,key=int)]
            for source in ordered:
                if source['draft_ref']==ref:
                    continue
                observed=original(source['draft_ref'])
                if observed.get('state')!='OBSERVED' or observed.get('document_version')!=source['document_version']:
                    return {'state':'ORIGINAL_ARTICLE_CHANGED'}
            target=audience.saved(path)
            choices=audience.load_options(binding,linked,writes._request,opener)
            if not choices:
                return {'state':'AUDIENCE_UNAVAILABLE'}
            can_send=audience.availability(target,linked,choices[0],choices[1])=='AVAILABLE'
            # A preview-only site can still identify a saved audience while the dispatch gate is closed.
            preview_only=(choices[2]=='ELIGIBLE' and not choices[0]['all'] and
                          target.get('generation',linked['generation'])==linked['generation'] and
                          (target['kind']==audience.ALL or any(
                              row.get('audience_ref')==target.get('ref') and row.get('audience')==target['kind']
                              and row.get('reason')=='WRITE_OWNERSHIP_UNCONFIRMED' for row in choices[1])))
            if not (can_send or preview_only):
                return {'state':'AUDIENCE_UNAVAILABLE'}
            version=draft['document_version']
            projection=draft['expected_projection_sha256']
            revision=digest([cid,linked['generation'],link['epoch'],send_key,ordered,ref,version,projection,target])
            clock=int(time())
            review=group.get('review',{})
            if review and (review.get('revision')!=revision or review.get('expires_at',0)<=clock):
                if action!='open':
                    return {'state':'PREVIEW_CHANGED_OR_EXPIRED'}
                if review.get('preview_key') and not review.get('preview_accepted'):
                    prior=business('broadcast_preview_status',request_key=review['preview_key'])
                    if prior.get('state') not in ('ACCEPTED','WECHAT_REJECTED'):
                        return prior
                # Reopen can request a fresh preview. No automatic preview or send.
                review={}
            if not review:
                if action!='open':
                    return {'state':'OFFICIAL_PREVIEW_REQUIRED'}
                review={'revision':revision,'nonce':token_hex(16),'expires_at':clock+TTL}
                group['review']=review
                atomic_write(group_path,group)
            if action!='open' and args['review_revision']!=review['nonce']:
                return {'state':'PREVIEW_CHANGED_OR_EXPIRED'}
            def view():
                after_preview='AWAITING_USER_CONFIRMATION' if can_send else 'OFFICIAL_PREVIEW_ACCEPTED_SEND_DISABLED'
                return {'state':after_preview if review.get('preview_accepted') else HOLD,
                        'draft_ref':ref,'document_version':version,'article_titles':[row['title'] for row in draft['articles']],
                        'audience':audience.public(target),'review_revision':review['nonce'],
                        'expires_at':review['expires_at'],'official_preview':('ACCEPTED' if review.get('preview_accepted') else 'NOT_CONFIRMED')}
            if action=='open':
                if review.get('preview_key') and not review.get('preview_accepted'):
                    prior=business('broadcast_preview_status',request_key=review['preview_key'])
                    if prior.get('state')=='ACCEPTED':
                        review['preview_accepted']=True
                        atomic_write(group_path,group)
                    else:
                        return {**view(),**prior}
                return view()
            if action=='preview':
                if review.get('preview_accepted'):
                    return view()
                if review.get('preview_key'):
                    response=business('broadcast_preview_status',request_key=review['preview_key'])
                else:
                    prepared=read_optional(marker.with_suffix('.prepared')) or {}
                    if prepared.get('version')==version and prepared.get('until',0)>clock:
                        source={'prepared_request_key':prepared['key']}
                    elif review.get('draft_preview_rejected'):
                        return {'state':'MATCHING_PREVIEW_MATERIAL_REQUIRED','draft_ref':ref,'expected_version':version}
                    else:
                        source={'draft_ref':ref,'expected_version':version,'expected_projection_sha256':projection}
                    review['preview_key']='daily-preview-'+review['nonce']
                    atomic_write(group_path,group)
                    response=business('preview_broadcast',request_key=review['preview_key'],confirm=True,
                                      recipient_ref=args['recipient_ref'],**source)
                    if 'draft_ref' in source and response.get('http_status')==400:
                        prior=business('broadcast_preview_status',request_key=review['preview_key'])
                        if prior.get('http_status')==404:
                            review.pop('preview_key')
                            review['draft_preview_rejected']=True
                            atomic_write(group_path,group)
                            return {'state':'MATCHING_PREVIEW_MATERIAL_REQUIRED','draft_ref':ref,'expected_version':version}
                if response.get('state')!='ACCEPTED':
                    return response
                review['preview_accepted']=True
                atomic_write(group_path,group)
                return view()
            if not review.get('preview_accepted'):
                return {'state':'OFFICIAL_PREVIEW_REQUIRED'}
            if not can_send:
                return {'state':'OFFICIAL_PREVIEW_ACCEPTED_SEND_DISABLED'}
            receipt=business('broadcast_preview_status',request_key=review['preview_key'])
            if receipt.get('state')!='ACCEPTED':
                return {'state':'OFFICIAL_PREVIEW_UNCONFIRMED'}
            if int(time())>=review['expires_at']:
                return {'state':'PREVIEW_CHANGED_OR_EXPIRED'}
            delivery=({'audience':audience.ALL} if target['kind']==audience.ALL else
                      {'audience':'SAVED_AUDIENCE','audience_ref':target['ref'],'expected_version':version})
            group.update(send_started=True,send_target=target)
            atomic_write(group_path,group)
            token=_permit.set((linked['appid'],linked['generation'],ref,send_key))
            try:
                posted=business('publish_broadcast',request_key=send_key,confirm=True,draft_ref=ref,
                                expected_projection_sha256=projection,article_count=8,**delivery)
                if posted.get('dispatch')=='PRE_OUTBOX_REJECTED' or 'request_key' not in posted:
                    group.pop('send_started')
                    group.pop('review')
                    atomic_write(group_path,group)
                return posted
            finally:
                _permit.reset(token)
