"""Withdraw a single confirmed managed group's original delivery, as permitted by the site."""
from . import wechat_authorized_drafts as drafts, wechat_daily_delivery as daily
from . import wechat_daily_group_status as groups
from .own_connection_policy import atomic_write, locked, read_optional
from .service import digest
from .wechat_daily_card_delivery import KEY_RE, _ops

ROUTE='/operations/daily-group-retraction'
RESULTS=('ACCEPTED_UNVERIFIED','OBSERVED','UNKNOWN','WECHAT_REJECTED')


def _result(code,row,key,ref):
    state=row.get('state')
    if (code!=200 or row.get('request_key')!=key or row.get('draft_ref',ref)!=ref
            or row.get('article_count')!=8 or state not in RESULTS
            or state=='OBSERVED' and (row.get('readback'),row.get('readback_source'))!=('MATCH','OFFICIAL_MASS_STATUS')):
        return {'state':'UNKNOWN'}
    return {'state':state,**{field:row[field] for field in ('readback','readback_source','errcode','query_errcode')
                             if field in row}}


def call(binding,linked,ref,action='open',expected=None):
    flag=_ops(binding,linked).get('daily_group_retraction')
    if type(flag) is not dict or flag.get('permission') is not True or flag.get('read') is not True:
        return {'state':'UNAVAILABLE'}
    path=binding.root/('daily-group-withdraw-'+digest([linked['appid'],linked['generation'],ref])+'.json')
    with locked(path.with_suffix('.lock')):
        marker=read_optional(path)
        if marker:
            key=marker['key']
            return _result(*daily.request(binding,linked,ROUTE,query={
                'request_key':key,**({'verify':'1'} if action=='verify' else {})}),key,ref)
        code,ready=daily.request(binding,linked,ROUTE,query={'draft_ref':ref})
        key,revision=ready.get('request_key'),ready.get('expected_retraction')
        if (code!=200 or ready.get('draft_ref')!=ref or not isinstance(key,str) or not KEY_RE.fullmatch(key)
                or ready.get('scope')!='ONE_TIME_ORIGINAL_GROUP'):
            return {'state':'UNAVAILABLE'}
        if ready.get('state')=='ALREADY_REQUESTED':
            if action=='verify':
                return _result(*daily.request(binding,linked,ROUTE,query={
                    'request_key':key,'verify':'1'}),key,ref)
            return _result(200,ready.get('result') or {},key,ref)
        if action=='verify' or flag.get('write') is not True or flag.get('enabled') is not True:
            return {'state':'UNAVAILABLE'}
        group=groups.read(binding,linked,ref)['broadcast']
        attempts=group.get('attempts',[])
        if len(attempts)!=1:
            return {'state':'UNAVAILABLE'}
        task=attempts[0]
        if (task.get('state')!='BROADCAST_SENT' or task.get('article_count')!=8 or not task.get('msg_id')
                or task.get('completion',{}).get('source')!='SIGNED_WECHAT_CALLBACK'
                or task.get('completion',{}).get('conflict') is not False):
            return {'state':'UNAVAILABLE'}
        if (ready.get('state')!='READY' or ready.get('article_count')!=8
                or not isinstance(revision,str) or not drafts.SHA.fullmatch(revision)):
            return {'state':'UNAVAILABLE'}
        view={'state':'READY','revision':revision}
        if action!='retract':
            return view
        if revision!=expected:
            return {'state':'SOURCE_CHANGED'}
        atomic_write(path,{'key':key})
        return _result(*daily.request(binding,linked,ROUTE,fields={
            'request_key':key,'draft_ref':ref,'expected_retraction':revision,'confirm':True}),key,ref)
