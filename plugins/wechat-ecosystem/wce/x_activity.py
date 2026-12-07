"""Opt-in, account-bound X Activity control and the official site's signed inbox."""
from copy import deepcopy
from datetime import datetime
from hashlib import sha256
import json
import re
import secrets
from urllib.error import HTTPError
from urllib.request import Request

from .contracts import Secret, WCEError
from .own_connection_policy import atomic_write, locked, read_optional
from .x_api import identifier
from .x_cost_policy import _authorized_access, _file
from .x_keychain import XKeychain
from .x_platform import fingerprint, require
from . import x_spending

SUBSCRIPTIONS='/2/activity/subscriptions'
FOLLOW=('follow.follow','follow.unfollow')
DELETE='post.delete'
REVOKE='oauth.revoke'
EVENTS=(DELETE,*FOLLOW)
ID=r'[0-9]{1,19}'
EVENT_ID=r'[A-Za-z0-9._:-]{1,128}'
REJECTED={f'X_HTTP_{status}' for status in (400,401,402,403,429)}


class ActivityKeychain(XKeychain):
    service='com.readysteadyscience.openahoy.x.activity-inbox.v1'
    label='Jiusera X notification inbox'


def _record(platform, account):
    return _file(platform, account, 'activity-settings-')


def _view(platform, account):
    return read_optional(_record(platform,account)) or {
        'enabled':False,'follow':False,'subscriptions':{},'cursor':0,'notices':[]}


def activity_lock(platform,account):
    return _record(platform,account).with_suffix('.lock')


def requires_stop(platform, account):
    return bool(_view(platform,account)['subscriptions'])


def _key(platform, account):
    return fingerprint(['x-activity-site',platform.phone_bindings.workspace,account['credential_scope']])


def _proof(platform,account,create=False):
    store=platform.activity_keychain()
    with store.without_user_interaction():
        value=store.load(_key(platform,account))
        if value is None and create:
            value=Secret(secrets.token_urlsafe(32))
            store.put(_key(platform,account),value)
            saved=store.load(_key(platform,account))
            require(saved is not None and saved.reveal_for_adapter()==value.reveal_for_adapter(),
                    'X_ACTIVITY_ENROLLMENT_UNCONFIRMED')
    return value


def _target(platform, account):
    value=platform._load()
    return {'workspace_id':platform.phone_bindings.workspace,
            'client_id':account.get('client_id',value['client_id']),
            'user_id':account['profile']['id']}


def enrollment(platform,connection_id,binding_revision):
    require(platform.phone_bindings.relay.rollout_ready,'X_ACTIVITY_NOT_ENABLED')
    account=platform._connection(connection_id,binding_revision=binding_revision,local=True)
    with locked(_record(platform,account).with_suffix('.lock')):
        proof=_proof(platform,account,create=True)
        return _target(platform,account)|{'proof_sha256':sha256(proof.reveal_for_adapter().encode()).hexdigest()}


def _site(platform,account,proof,route,**args):
    if route not in ('config','events'):
        raise ValueError('Unexpected activity site route')
    base=platform.phone_bindings.relay
    url=base.base+'/activity/'+route
    target=_target(platform,account)
    request=Request(url,data=json.dumps(target|args).encode(),method='POST',
                    headers={'Content-Type':'application/json','Accept':'application/json',
                             'Authorization':'Bearer '+proof.reveal_for_adapter()})
    try:
        with base.opener.open(request,timeout=5) as response:
            require(response.status==200 and response.geturl()==url,'X_ACTIVITY_SITE_UNAVAILABLE')
            payload=response.read(65537)
    except HTTPError as error:
        status=error.code
        error.close()
        if status in (401,403,404):
            raise WCEError('X_ACTIVITY_NOT_ENROLLED') from None
        raise WCEError('X_ACTIVITY_SITE_UNAVAILABLE') from None
    except OSError:
        raise WCEError('X_ACTIVITY_SITE_UNAVAILABLE') from None
    try:
        value=json.loads(payload) if len(payload)<=65536 else None
    except (ValueError,RecursionError):
        value=None
    require(type(value) is dict and all(key not in value or value[key]==expected for key,expected in target.items()),
            'X_ACTIVITY_SITE_MISMATCH')
    return value


def _spec(account,event,webhook):
    filters={'user_id':account['profile']['id']}
    if event in FOLLOW:
        filters['direction']='inbound'
    return {'event_type':event,'filter':filters,'webhook_id':webhook,
            'tag':'jiusera-x-'+account['credential_scope']}


def _match(item,spec):
    if not isinstance(item,dict) or any(item.get(key)!=spec[key] for key in ('event_type','webhook_id','tag')):
        return False
    filters=item.get('filter')
    if spec['event_type'] in FOLLOW and isinstance(filters,dict):
        qualifiers=filters.get('qualifiers')
        if qualifiers=={'direction':'inbound'}:
            filters={key:value for key,value in filters.items() if key!='qualifiers'}|{'direction':filters.get('direction','inbound')}
    return filters==spec['filter']


def _x(platform,token,method,path,*,body=None,query=None):
    with x_spending.request(platform.api,'notification_subscription',(method,path,body,query)):
        return platform.api.request(method,path,token=token,body=body,query=query)


def _list(platform,token,owner):
    """Accept absence only after a complete provider listing at this exact owner."""
    result=[]
    query={'user_id':owner}
    visited=set()
    while True:
        data=_x(platform,token,'GET',SUBSCRIPTIONS,query=query)
        rows=data.get('data')
        meta=data.get('meta',{})
        require(not data.get('errors') and isinstance(rows,list) and isinstance(meta,dict),'X_ACTIVITY_LIST_INCOMPLETE')
        result.extend(rows)
        cursor=meta.get('next_token')
        if cursor is None:
            return result
        require(type(cursor) is str and re.fullmatch(r'[!-~]{1,1024}',cursor) and cursor not in visited,
                'X_ACTIVITY_LIST_INCOMPLETE')
        visited.add(cursor)
        query={'user_id':owner,'pagination_token':cursor}


def _reconcile(platform,token,account,state,webhook):
    rows=_list(platform,token,account['profile']['id'])
    recovered={}
    for event in EVENTS:
        expected=_spec(account,event,webhook)
        matches=[row for row in rows if _match(row,expected)]
        if len(matches)>1:
            raise WCEError('X_ACTIVITY_SUBSCRIPTION_AMBIGUOUS')
        if matches:
            recovered[event]={'state':'ACTIVE','id':identifier(matches[0].get('subscription_id')),'spec':expected}
        elif event in state['subscriptions']:
            prior=state['subscriptions'][event]
            require(prior['spec']['webhook_id']==webhook,'X_ACTIVITY_WEBHOOK_CHANGED')
            require(not any(isinstance(row,dict) and row.get('subscription_id')==prior.get('id')
                            for row in rows if 'id' in prior),'X_ACTIVITY_SUBSCRIPTION_AMBIGUOUS')
    return recovered


def _change(platform,connection_id,binding_revision,state,token,record,wanted,config,action):
    for event in EVENTS:
        account=platform._connection(connection_id,binding_revision=binding_revision,local=True)
        saved=state['subscriptions'].get(event)
        if event not in wanted:
            if not saved or action=='CONNECT':
                continue
            require(saved['state']=='ACTIVE','X_ACTIVITY_RECONCILIATION_REQUIRED')
            pending=saved|{'state':'STOP_UNKNOWN'}
            state['subscriptions'][event]=pending
            atomic_write(record,state)
            try:
                answer=_x(platform,token,'DELETE',SUBSCRIPTIONS+'/'+identifier(saved['id']))
            except WCEError as error:
                if error.code in REJECTED:
                    state['subscriptions'][event]=saved
                    atomic_write(record,state)
                raise
            require(answer.get('data')=={'deleted':True},'X_ACTIVITY_STOP_UNCONFIRMED')
            del state['subscriptions'][event]
            atomic_write(record,state)
            continue
        if saved:
            require(saved['state']=='ACTIVE','X_ACTIVITY_RECONCILIATION_REQUIRED')
            continue
        if config is None:
            continue
        spec=_spec(account,event,config['webhook_id'])
        state['subscriptions'][event]={'state':'START_UNKNOWN','spec':spec}
        atomic_write(record,state)
        try:
            response=_x(platform,token,'POST',SUBSCRIPTIONS,body=spec)
        except WCEError as error:
            if error.code in REJECTED:
                del state['subscriptions'][event]
                atomic_write(record,state)
            raise
        row=(response.get('data') or {}).get('subscription')
        require(_match(row,spec),'X_ACTIVITY_SUBSCRIPTION_UNCONFIRMED')
        state['subscriptions'][event]={'state':'ACTIVE','id':identifier(row.get('subscription_id')),'spec':spec}
        atomic_write(record,state)


def configure(platform,connection_id,binding_revision,action):
    if action not in ('FOLLOW_OFF','DISCONNECT'):
        require(platform.phone_bindings.relay.rollout_ready,'X_ACTIVITY_NOT_ENABLED')
    account=platform._connection(connection_id,binding_revision=binding_revision,local=True)
    record=_record(platform,account)
    with locked(record.with_suffix('.lock')):
        account=platform._connection(connection_id,binding_revision=binding_revision,local=True)
        state=_view(platform,account)
        if action in ('FOLLOW_OFF','DISCONNECT'):
            state['follow']=False
            if action=='DISCONNECT':
                state['enabled']=False
            atomic_write(record,state)  # Stop presentation immediately, even if X has no response.
            remaining=(set(FOLLOW) if action=='FOLLOW_OFF' else set(EVENTS))&state['subscriptions'].keys()
            if not remaining:
                return status(platform,connection_id,binding_revision)
            token=_authorized_access(platform,account)
            if any(state['subscriptions'][event]['state']!='ACTIVE' for event in remaining):
                raise WCEError('X_ACTIVITY_RECONCILIATION_REQUIRED')
            wanted={DELETE} if action=='FOLLOW_OFF' else set()
            _change(platform,connection_id,binding_revision,state,token,record,wanted,None,action)
            return status(platform,connection_id,binding_revision)
        proof=_proof(platform,account)
        require(proof is not None,'X_ACTIVITY_NOT_ENROLLED')
        config=_site(platform,account,proof,'config')
        require(config.get('status')=='READY','X_ACTIVITY_NOT_ENROLLED')
        webhook=identifier(config.get('webhook_id'))
        allowed=config.get('authorized_events',[*FOLLOW,REVOKE])
        after=config.get('after')
        require(isinstance(allowed,list) and all(kind in (*EVENTS,REVOKE) for kind in allowed)
                and type(after) is int and after>=0,'X_ACTIVITY_SITE_MISMATCH')
        require(action!='FOLLOW_ON' or all(kind in allowed for kind in FOLLOW),'X_ACTIVITY_FOLLOW_NOT_AUTHORIZED')
        token=_authorized_access(platform,account)
        if action=='RECONCILE':
            state['subscriptions']=_reconcile(platform,token,account,state,webhook)
            atomic_write(record,state)
            return status(platform,connection_id,binding_revision)
        require(not any(entry['state']!='ACTIVE' for entry in state['subscriptions'].values()),
                'X_ACTIVITY_RECONCILIATION_REQUIRED')
        if action=='FOLLOW_ON':
            require(state['enabled'],'X_ACTIVITY_CONNECT_FIRST')
        elif not state['enabled']:
            state['enabled']=True
            state['activated_at']=platform.clock()
            state['cursor']=after
        require(not state.get('webhook_id') or state['webhook_id']==webhook or
                not state['subscriptions'],'X_ACTIVITY_WEBHOOK_CHANGED')
        state['follow']=action=='FOLLOW_ON' or state['follow']
        state['webhook_id']=webhook
        wanted=set(FOLLOW) if state['follow'] else set()
        if DELETE in allowed:
            wanted.add(DELETE)
        missing=wanted-state['subscriptions'].keys()
        if missing:
            rows=_list(platform,token,account['profile']['id'])
            for event in missing:
                candidates=[row for row in rows if isinstance(row,dict) and row.get('event_type')==event
                            and isinstance(row.get('filter'),dict) and row['filter'].get('user_id')==account['profile']['id']]
                spec=_spec(account,event,webhook)
                require(len(candidates)<=1 and all(_match(row,spec) for row in candidates),
                        'X_ACTIVITY_SUBSCRIPTION_CONFLICT')
                if candidates:
                    state['subscriptions'][event]={'state':'ACTIVE','id':identifier(candidates[0].get('subscription_id')),
                                                  'spec':spec}
        atomic_write(record,state)
        _change(platform,connection_id,binding_revision,state,token,record,wanted,config,action)
        return status(platform,connection_id,binding_revision)


def _parse(event,state,owner,webhook):
    if not isinstance(event,dict) or event.get('subject_user_id')!=owner or event.get('webhook_id',webhook)!=webhook:
        return None
    kind=event.get('event_type')
    eid=event.get('id')
    stamp=event.get('occurred_at')
    if kind not in (*EVENTS,REVOKE) or not isinstance(eid,str) or not re.fullmatch(EVENT_ID,eid):
        return None
    if not isinstance(stamp,str) or len(stamp)>40:
        return None
    try:
        instant=datetime.fromisoformat(stamp.replace('Z','+00:00'))
        if instant.tzinfo is None or instant.timestamp()<state['activated_at']:
            return None
    except (ValueError,OSError,AttributeError,OverflowError):
        return None
    if kind!=REVOKE:
        original=state['subscriptions'].get(kind,{})
        if original.get('state')!='ACTIVE':
            return None
        subscription=event.get('subscription_id')
        if subscription is not None:
            if subscription!=original['id']:
                return None
        elif event.get('tag')!=original['spec']['tag']:
            return None
    if kind in FOLLOW and (not state['follow'] or event.get('target_user_id')!=owner):
        return None
    projected={'event_id':eid,'event_type':kind,'occurred_at':stamp}
    field='source_id' if kind in FOLLOW else 'post_id'
    if kind!=REVOKE:
        value=event.get('source_user_id' if kind in FOLLOW else field)
        if not isinstance(value,str) or not re.fullmatch(ID,value):
            return None
        projected[field]=value
    return projected


def poll(platform,connection_id,binding_revision):
    if not platform.phone_bindings.relay.rollout_ready:
        return status(platform,connection_id,binding_revision)
    account=platform._connection(connection_id,binding_revision=binding_revision,local=True)
    record=_record(platform,account)
    with locked(record.with_suffix('.lock')):
        state=_view(platform,account)
        if not state['enabled']:
            return status(platform,connection_id,binding_revision)
        proof=_proof(platform,account)
        require(proof is not None,'X_ACTIVITY_NOT_ENROLLED')
        result=_site(platform,account,proof,'events',after=state['cursor'])
        require(result.get('status')=='READY' and result.get('webhook_id',state['webhook_id'])==state['webhook_id'],
                'X_ACTIVITY_NOT_ENROLLED')
        page=result.get('events')
        require(isinstance(page,list) and type(result.get('has_more')) is bool,'X_ACTIVITY_SITE_MISMATCH')
        newest=state['cursor']
        known={row['event_id'] for row in state['notices']}
        for item in page:
            cursor=item.get('seq') if isinstance(item,dict) else None
            require(type(cursor) is int and cursor>newest,'X_ACTIVITY_CURSOR_INVALID')
            newest=cursor
            event=_parse(item,state,account['profile']['id'],state['webhook_id'])
            if event and event['event_id'] not in known:
                known.add(event['event_id'])
                state['notices'].append(event)
        require(type(result.get('next_after')) is int and newest==result['next_after']
                and (page or not result['has_more']),'X_ACTIVITY_CURSOR_INVALID')
        platform._connection(connection_id,binding_revision=binding_revision,local=True)
        if newest>state['cursor']:
            state['cursor']=newest
            state['notices']=state['notices'][-50:]
            atomic_write(record,state)
    return status(platform,connection_id,binding_revision)|{'has_more':result['has_more']}


def status(platform,connection_id,binding_revision):
    account=platform._connection(connection_id,binding_revision=binding_revision,local=True)
    state=_view(platform,account)
    return {'available':platform.phone_bindings.relay.rollout_ready,
            'enabled':state['enabled'],'follow':state['follow'],'notices':deepcopy(state['notices']),
            'subscriptions':{event:row['state'] for event,row in state['subscriptions'].items()}}
