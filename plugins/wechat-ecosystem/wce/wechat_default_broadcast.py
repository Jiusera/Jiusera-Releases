"""Account-local opt-in for the current production batch. No inbox scan or scheduler."""
from pathlib import Path
from secrets import token_hex

from .contracts import WCEError
from .own_connection_policy import atomic_write, locked, read_optional
from .service import digest

STATUS = 'broadcast_push_status'
SET = 'set_broadcast_push'


def account_path(binding, linked):
    return Path(binding.root) / ('broadcast-push-' + digest(linked['appid'])[:32])


def current(path, linked):
    data = read_optional(path.with_suffix('.json'))
    if data and data.get('generation') == linked['generation'] and data.get('enabled') is True:
        return data['epoch']
    return None


def settings(binding, linked, args, opener):
    from .wechat_managed_write import _capability_view
    path = account_path(binding, linked)
    if args['action'] == STATUS:
        return {'state':'OBSERVED', 'enabled':bool(current(path, linked))}
    enabled = args['enabled']
    if enabled:
        caps = _capability_view(binding, linked, opener)
        if caps['state'] != 'OBSERVED':
            return caps
        operations=caps.get('operations',{})
        send_ready=caps.get('broadcast_modes',{}).get('ALL_FOLLOWERS') and 'publish_broadcast' in caps['actions']
        preview_only=caps.get('broadcast_submit_disabled') and all(
            operations.get(action,{}).get('enabled') for action in ('register_broadcast_recipient','preview_broadcast'))
        if ('create' not in caps['actions'] or not operations.get('compose_broadcast_draft',{}).get('enabled')
                or not (send_ready or preview_only)):
            return {'state':'OPERATOR_UNAVAILABLE','capability':'broadcast_push'}
    with locked(path.with_suffix('.lock')):
        epoch = current(path, linked)
        if bool(epoch) != enabled:
            atomic_write(path.with_suffix('.json'), {'enabled':enabled, 'generation':linked['generation'],
                         'epoch':token_hex(16) if enabled else None})
        return {'state':'OBSERVED','enabled':bool(current(path, linked))}


def finish_group(linked, path, epoch, group_path, group, call, *, check_epoch=None, dispatch=None):
    check_epoch = check_epoch or (lambda: current(path,linked))
    slots = group['slots']
    completed = [slot for slot in slots.values() if 'source' in slot]
    total = sum(slot['article_count'] for slot in completed)
    if total < 8:
        return {'state':'WAITING_FOR_EIGHT', 'article_count':total}
    sources = [slots[i]['source'] for i in sorted(slots,key=int)]
    identity = digest([linked['appid'],linked['generation'],sources])[:40]
    compose_key = 'full-eight-' + identity
    send_key = 'full-eight-send-' + identity
    if group.get('pre_outbox_rejection'):
        previous = call('publication_status', request_key=send_key)
        if (previous.get('reason'), previous.get('http_status')) != ('REQUEST_RECORD_NOT_VISIBLE', 404):
            return previous
    if group.get('send_started') and not group.get('pre_outbox_rejection'):
        return call('publication_status', request_key=send_key)
    if len(sources) == 1:
        composed = {'state':'CREATED', **sources[0]}
    elif group.get('compose_started'):
        composed = call('create_status', request_key=compose_key)
    else:
        if check_epoch() != epoch:
            return {'state':'DISABLED'}
        group['compose_started'] = True
        atomic_write(group_path, group)
        composed = call('compose_broadcast_draft', request_key=compose_key, confirm=True, sources=sources)
        if composed.get('state') in ('CAPABILITIES_UNAVAILABLE','OPERATOR_UNAVAILABLE'):
            # The campaign tool returned before POST /drafts/compose.
            group.pop('compose_started')
            atomic_write(group_path, group)
    if composed.get('state') != 'CREATED':
        return composed
    draft = call(None, draft_ref=composed['draft_ref'])
    if (draft.get('state') != 'OBSERVED' or draft.get('article_count') != 8
            or draft.get('document_version') != composed['document_version']):
        return {'state':'GROUP_READBACK_UNAVAILABLE','request_key':compose_key}
    # Serialize the final authorization check with turning the switch off.
    with locked(path.with_suffix('.lock')):
        if check_epoch() != epoch:
            return {'state':'DISABLED'}
        if dispatch is not None:
            return dispatch(draft,send_key)
        from .wechat_broadcast_review import staged
        return staged(linked,path,group_path,draft,send_key)


def _batch_path(binding,linked,batch):
    return Path(binding.root) / ('daily-production-' + digest([linked['appid'],linked['generation'],batch]) + '.json')


def begin_batch(binding,linked,batch,opener=None):
    """Only the creation of a production target may register its batch."""
    from . import wechat_daily_delivery as daily
    policy = daily.policy(binding,linked,opener)
    if not policy:
        return
    path = _batch_path(binding,linked,batch)
    with locked(path.with_suffix('.lock')):
        if read_optional(path):
            return
        key = 'daily-batch-' + digest([linked['appid'],linked['generation'],batch])[:40]
        marker = {'key':key,'active_revision':policy['revision']
                  if policy['mode']=='AUTOMATIC' and policy['enabled'] else None}
        atomic_write(path,marker)
        daily.request(binding,linked,daily.BATCH,fields={
            'request_key':key,'confirm':True,'production_batch':batch},opener=opener)


def registered_batch(binding,linked,batch,opener=None):
    from . import wechat_daily_delivery as daily
    marker = read_optional(_batch_path(binding,linked,batch))
    if marker is None:
        return None
    code,row = daily.request(binding,linked,daily.BATCH,query={'production_batch':batch},opener=opener)
    if (code != 200 or row.get('state') != 'REGISTERED'
            or row.get('production_batch') != batch or row.get('request_key') != marker['key']):
        return None
    return {**row,'active_revision':marker.get('active_revision')}


def dispatch_group(binding,linked,batch,group_path,group,draft,send_key,opener):
    from . import wechat_daily_delivery as daily
    fields = daily.draft_fields(draft)
    if not fields:
        return {'state':'GROUP_READBACK_UNAVAILABLE'}
    # The site atomically rechecks the active policy, original source and saved audience.
    group.update(send_started=True,send_request_key=send_key)
    atomic_write(group_path,group)
    code,row = daily.request(binding,linked,daily.AUTO,fields={**fields,
        'request_key':send_key,'production_batch':batch},opener=opener)
    return daily.dispatch_receipt(code,row,send_key)


def create(binding, linked, args, opener):
    from . import wechat_managed_write as writes, wechat_authorized_drafts as drafts
    cid = args['connection_id']
    def call(action, **fields):
        if action is None:
            return drafts.read(binding,linked,{'action':'read','connection_id':cid,**fields},opener)
        return writes.execute(binding,linked,{'connection_id':cid,'action':action,**fields},opener)
    from . import wechat_daily_delivery as daily
    path = account_path(binding, linked)
    batch = args['production_batch']
    policy = daily.policy(binding,linked,opener)
    registration = registered_batch(binding,linked,batch,opener) if policy else None
    def save():
        metadata = {'daily_batch': {'production_batch':batch,'batch_index':args['batch_index']}} if registration else {}
        return call('create', request_key=args['request_key'], confirm=True, articles=args['articles'],**metadata)
    epoch = current(path, linked)
    check_epoch = dispatch = None
    if policy:
        # An old batch that was never registered cannot enroll from a later article.
        if not registration:
            return {**save(), 'broadcast_push':{'state':'EXISTING_BATCH_EXCLUDED'}}
        active = registration.get('active_revision') if registration.get('auto_eligible') is True else None
        epoch = active if policy['mode']=='AUTOMATIC' and policy['enabled'] and active else None
        if epoch and epoch != policy.get('revision'):
            epoch = None
        if epoch:
            def check_epoch():
                latest = daily.policy(binding,linked,opener)
                return latest.get('revision') if latest and latest['mode']=='AUTOMATIC' and latest['enabled'] else None
            def dispatch(draft,key):
                return dispatch_group(binding,linked,batch,group_path,group,draft,key,opener)
    block, index = divmod(args['batch_index'],8)
    if not epoch:
        original_epoch = (registration or {}).get('active_revision')
        if original_epoch:
            section = digest([linked['appid'],linked['generation'],original_epoch,batch,block])
            previous = read_optional(path.parent / ('broadcast-group-'+section+'.json')) or {}
            if previous.get('send_request_key'):
                result = call('publication_status',request_key=previous['send_request_key'])
                original_slot = previous['slots'].get(str(index))
                if original_slot and original_slot['key'] == args['request_key']:
                    return {**call('create_status',request_key=args['request_key']), 'broadcast_push':result}
        return {**save(), 'broadcast_push':{'state':'DISABLED'}}
    key = args['request_key']
    article_count = len(args['articles'])
    if article_count == 8 and index != 0:
        return {'state':'BATCH_POSITION_CONFLICT','request_key':key}
    section = digest([linked['appid'],linked['generation'],epoch,batch,block])
    group_path = path.parent / ('broadcast-group-'+section+'.json')
    # A fixed batch/ordinal cannot change its content, even during a concurrent retry.
    with locked(group_path.with_suffix('.lock')):
        group = read_optional(group_path) or {'slots':{}}
        slots = group['slots']
        slot = slots.get(str(index))
        content = digest(args['articles'])
        if slot and (slot['key'] != key or slot['digest'] != content):
            return {'state':'BATCH_POSITION_CONFLICT','request_key':key}
        if not slot:
            if (slots and article_count == 8) or any(v['article_count'] == 8 for v in slots.values()):
                return {'state':'BATCH_POSITION_CONFLICT','request_key':key}
            if any(v['key']==key for v in slots.values()):
                return {'state':'DUPLICATE_SOURCE','request_key':key}
            # A historical draft must never become eligible just because the switch was enabled.
            # Check the original server key before enrolling this source in this activation.
            existing = call('create_status',request_key=key)
            if (existing.get('http_status'),existing.get('state')) != (404,'REQUEST_RECORD_NOT_VISIBLE'):
                if existing.get('state') == 'CREATED':
                    return {**existing,'broadcast_push':{'state':'EXISTING_DRAFT_EXCLUDED'}}
                return {**existing,'broadcast_push':{'state':'SOURCE_CHECK_UNAVAILABLE'}}
            slot = {'key':key,'digest':content,'article_count':article_count}
            slots[str(index)] = slot
            atomic_write(group_path, group)
            receipt = save()
        else:
            receipt = call('create_status', request_key=key)
        if receipt.get('state') != 'CREATED':
            return {**receipt, 'broadcast_push':{'state':'SOURCE_NOT_READY','request_key':key}}
        source = {'request_key':key,'draft_ref':receipt['draft_ref'],'document_version':receipt['document_version']}
        if 'source' not in slot:
            slot['source'] = source
            atomic_write(group_path, group)
        elif slot['source'] != source:
            return {**receipt,'broadcast_push':{'state':'SOURCE_CHANGED'}}
        try:
            result = finish_group(linked,path,epoch,group_path,group,call,check_epoch=check_epoch,dispatch=dispatch)
        except (WCEError,OSError) as error:
            # A completed save keeps its own receipt even when subsequent delivery is interrupted.
            result={'state':'BROADCAST_CHECK_REQUIRED','reason':getattr(error,'code','LOCAL_IO_UNAVAILABLE')}
        return {**receipt,'broadcast_push':result}
