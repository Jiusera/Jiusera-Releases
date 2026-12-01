"""One explicitly selected draft, two independent app-only operations."""
import re
from secrets import compare_digest, token_hex

from wce import wechat_authorized_drafts as drafts
from wce import wechat_daily_delivery as daily
from wce import wechat_saved_audience as audiences, wechat_managed_write as writes
from wce.own_connection_policy import atomic_write, locked, read_optional
from wce.service import digest

ACTIONS = ('manual_dispatch', 'preview_challenge', 'targeted_preview')
PREVIEW_TERMINAL = ('ACCEPTED', 'WECHAT_REJECTED', 'NOT_SENT')
KEY_RE = re.compile(r'[A-Za-z0-9_-]{1,128}')
SPKI_RE = re.compile(r'[A-Za-z0-9_-]{300,1100}')


def exact_draft(host, cid, gen, ref):
    linked = drafts.account(host.binding, host, cid, frozenset((7,)))
    if linked['generation'] != gen:
        return linked, None
    raw = host.product.call(drafts.TOOL, {'action': 'read', 'connection_id': cid, 'draft_ref': ref})
    fields = daily.draft_fields(raw)
    if fields is None or raw.get('connection_id') != cid or raw.get('grant_generation') != gen or raw['draft_ref'] != ref:
        return linked, None
    return linked, fields


def _path(binding, linked, ref, kind):
    return binding.root / ('daily02-' + kind + '-' + digest([linked['appid'], linked['generation'], ref]) + '.json')


def _ops(binding, linked):
    code, body = daily.request(binding, linked, '/capabilities')
    if code != 200 or body.get('state') != 'OBSERVED' or body.get('generation') != linked['generation']:
        return {}
    flags = body.get('operator_actions')
    return flags if isinstance(flags, dict) else {}


def _allowed(ops, name):
    flag = ops.get(name)
    return isinstance(flag, dict) and flag.get('enabled') is True and flag.get('permission') is True


def _preview_read(binding, linked, ref):
    path = _path(binding, linked, ref, 'targeted-preview')
    marker = read_optional(path)
    if not marker:
        return None
    code, row = daily.request(binding, linked, daily.PREVIEW, query={'request_key': marker['key']})
    return _preview_receipt(code, row, marker['key'])


def _preview_receipt(code, row, key):
    projected = {'state': 'UNKNOWN'}
    if code == 200 and row.get('request_key') == key and row.get('state') in (*PREVIEW_TERMINAL, 'UNKNOWN'):
        projected['state'] = row['state']
        if type(row.get('errcode')) is int:
            projected['error_code'] = row['errcode']
    return projected


def _manual_read(binding, linked, ref, doc_version, scope, ops, preference):
    mode = (scope or {}).get('mode', 'MANUAL')
    marker = read_optional(_path(binding, linked, ref, 'manual'))
    if marker:
        code, row = daily.request(binding, linked, daily.MANUAL, query={'request_key': marker['key']})
        if code != 404 or not marker.get('pre_outbox_rejection'):
            return {'state': 'REQUESTED', 'mode': mode, 'target_label': marker['target_label'],
                    'result': daily.dispatch_receipt(code,row,marker['key'])}
    if not scope or not _allowed(ops, 'daily_manual_broadcast'):
        return {'state': 'UNAVAILABLE', 'mode': mode}
    if mode != 'MANUAL':
        return {'state': 'AUTOMATIC_MODE', 'mode': mode}
    if not scope['enabled'] or scope.get('read_only') is True:
        return {'state': 'PUSH_DISABLED', 'mode': mode}
    allowed = preference.get('options',{})
    if not (allowed.get('all') is True or allowed.get('tags') or allowed.get('recipients') is True):
        return {'state':'AUDIENCE_UNAVAILABLE','mode':mode}

    code, row = daily.request(binding, linked, daily.MANUAL, query={'draft_ref': ref})
    target = row.get('audience')
    if code != 200 or row.get('state') != 'READY' or row.get('draft_ref') != ref or row.get('expected_version') != doc_version or row.get('policy_revision') != scope['revision']:
        return {'state': row.get('state') if row.get('state') in
                ('AUDIENCE_UNAVAILABLE','ALREADY_REQUESTED','SOURCE_CHANGED') else 'UNAVAILABLE', 'mode': mode}
    if (not isinstance(target, dict) or target.get('kind') not in ('ALL_FOLLOWERS', 'TAG', 'RECIPIENTS')
            or not isinstance(target.get('label'), str) or not 0 < len(target['label']) <= 150
            or not isinstance(target.get('selection_revision'), str) or not KEY_RE.fullmatch(target['selection_revision'])):
        return {'state': 'AUDIENCE_UNAVAILABLE', 'mode': mode}
    if target['kind']=='TAG' and type(target.get('tag_id')) is not int:
        return {'state':'AUDIENCE_UNAVAILABLE','mode':mode}
    if target['kind']=='RECIPIENTS' and (not isinstance(target.get('audience_ref'),str)
            or not drafts.REF.fullmatch(target['audience_ref'])):
        return {'state':'AUDIENCE_UNAVAILABLE','mode':mode}
    version_hash = row.get('expected_projection_sha256')
    if not isinstance(version_hash, str) or not drafts.SHA.fullmatch(version_hash):
        return {'state': 'SOURCE_CHANGED', 'mode': mode}
    revision = digest([ref,doc_version,version_hash,linked['generation'],scope['revision'],target])
    default_ready = preference.get('audience_availability') == 'AVAILABLE'
    return {'state':'READY','mode':mode,'target_label':target['label'],'revision':revision,
            'default_ready':default_ready,'target':target,'projection':version_hash}


def view(binding, linked, row):
    ref, version = row['draft_ref'], row['document_version']
    ops = _ops(binding, linked)
    policy = daily.policy(binding, linked) if _allowed(ops, 'daily_broadcast_policy') else None
    manual = _manual_read(binding, linked, ref, version, policy, ops,row.get('audience_settings',{}))
    preview = _preview_read(binding, linked, ref)
    return {'manual': {k:v for k,v in manual.items() if k not in ('target','projection')},
            'mode': (policy or {}).get('mode','MANUAL'),
            'push_enabled': (policy or {}).get('enabled'),
            'targeted_preview': {'enabled': _allowed(ops,'daily_targeted_preview'),
                                 **(preview or {'state':'NOT_REQUESTED'})}}


def action(host, cid, gen, args):
    ref = host.review_ref
    linked, fields = exact_draft(host,cid,gen,ref)
    if not fields or fields['expected_version'] != args['document_version']:
        return {'state':'SOURCE_CHANGED'}
    binding = host.binding
    ops = _ops(binding, linked)
    command = args['action']
    if command == 'manual_dispatch':
        path = _path(binding,linked,ref,'manual')
        with locked(path.with_suffix('.lock')):
            policy = daily.policy(binding,linked) if _allowed(ops,'daily_broadcast_policy') else None
            preference = audiences.preferences(binding,linked,{'action':audiences.STATUS},writes._request)
            current = _manual_read(binding,linked,ref,args['document_version'],policy,ops,preference)
            if current['state'] != 'READY':
                return current.get('result',{'state':current['state']})
            if (not compare_digest(current['revision'],args['delivery_revision'])
                    or fields['expected_projection_sha256'] != current['projection']):
                return {'state':'SOURCE_CHANGED'}
            key = 'daily-manual-' + digest([linked['appid'],gen,ref])[:40]
            target = current['target']
            override = args.get('manual_audience')
            options = preference['options']
            if override == 'ALL_FOLLOWERS' and options.get('all') is True:
                destination = {'audience':override}
                label = '全部关注者'
            elif override == 'TAG':
                tag = next((tag for tag in options['tags'] if tag['id']==args.get('tag_id')),None)
                if tag is None:
                    return {'state':'AUDIENCE_UNAVAILABLE'}
                destination = {'audience':override,'tag_id':tag['id']}
                label = '标签：' + tag['name']
            elif override is None and current['default_ready']:
                kind = target['kind']
                label = current['target_label']
                destination = {'audience':kind}
                if kind=='TAG':
                    destination['tag_id'] = target['tag_id']
                if kind=='RECIPIENTS':
                    destination = {'audience':'SAVED_AUDIENCE','audience_ref':target['audience_ref']}
            else:
                return {'state':'AUDIENCE_UNAVAILABLE'}
            marker = {'key':key,'target_label':label}
            atomic_write(path,marker)
            payload = {**fields,'request_key':key,'confirm':True,'expected_selection_revision':target['selection_revision'],
                       'expected_policy_revision':policy['revision'],**destination}
            code,row = daily.request(binding,linked,daily.MANUAL,fields=payload)
            receipt = daily.dispatch_receipt(code,row,key)
            if receipt.get('dispatch')=='PRE_OUTBOX_REJECTED':
                atomic_write(path,{**marker,'pre_outbox_rejection':receipt['state']})
            return receipt
    if not _allowed(ops,'daily_targeted_preview'):
        return {'state':'PREVIEW_UNAVAILABLE'}
    path = _path(binding,linked,ref,'targeted-preview')
    with locked(path.with_suffix('.lock')):
        previous = _preview_read(binding,linked,ref)
        if previous is not None and previous['state'] not in PREVIEW_TERMINAL:
            return previous
        if command == 'preview_challenge':
            code,row = daily.request(binding,linked,daily.INTAKE,query={
                'draft_ref':ref,'expected_version':fields['expected_version']})
            challenge,public = row.get('challenge_id'),row.get('public_spki')
            if (code != 200 or row.get('state')!='READY' or not isinstance(challenge,str)
                    or not KEY_RE.fullmatch(challenge) or not isinstance(public,str) or not SPKI_RE.fullmatch(public)):
                return {'state':'PREVIEW_UNAVAILABLE'}
            host.preview_challenge = (ref,gen,fields['expected_version'],challenge)
            return {'state':'READY','challenge_id':challenge,'public_spki':public}
        intent = (ref,gen,fields['expected_version'],args['challenge_id'])
        if getattr(host,'preview_challenge',None) != intent:
            return {'state':'PREVIEW_CHALLENGE_CHANGED'}
        host.preview_challenge = None
        key = 'daily-preview-' + token_hex(20)
        atomic_write(path,{'key':key,'version':fields['expected_version']})
        code,row = daily.request(binding,linked,daily.PREVIEW,fields={
            **fields,'request_key':key,'confirm':True,'challenge_id':args['challenge_id'],
            'recipient_envelope':args['recipient_envelope']})
        return _preview_receipt(code,row,key)
