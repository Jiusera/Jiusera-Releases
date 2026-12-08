"""Explicit local X cost choices, scoped to a connection and its credential App."""

from datetime import datetime, timezone
from hashlib import sha256
import math
import re
from secrets import token_hex

from .contracts import Secret, WCEError
from .own_connection_policy import atomic_write, locked, read_optional
from .x_api import XResponseUnknown, identifier
from .x_discovery import require
from . import x_spending

PUBLISHED_PRICES = {'post_text':0.015,'post_links':0.200,'original_read':0.005,'preflight':0.005,'followers_list':0.010}
CHOICES = {'legacy_identity':True,'profile_refresh':False,'original_read':True,
           'preflight':True,'media_upload':True,'media_status':True,'post_text':True,'post_links':True,
           'balance_read':False,'followers_list':False,'report_local':False,
           'report_exposure':False,'report_engagement':False,'report_media':False}
ADDED_CHOICES={'balance_read','followers_list','report_local','report_exposure','report_engagement','report_media'}
FREQUENCIES={'HOURLY':3600,'DAILY':86400}
DOTTED_HOST=re.compile(r'(?:https?://|www\.|(?<![\w@])[\w-]+\.[\w-]{2,})',re.I)


def post_choice(text):
    return 'post_links' if DOTTED_HOST.search(text) else 'post_text'


def _file(platform,c,prefix):
    return platform.root/(prefix+c['credential_scope']+'.json')


def settings(platform,c):
    row=read_optional(_file(platform,c,'pay-policy-'))
    if row is None:return {'options':CHOICES.copy(),'frequency':'OFF'}
    require(type(row) is dict and set(row)=={'options','frequency'} and type(row['options']) is dict
            and (set(CHOICES)-ADDED_CHOICES)<=set(row['options'])<=(set(CHOICES)|{'recent_posts','follow_notifications'}) and all(type(v) is bool for v in row['options'].values())
            and row['frequency'] in {'OFF',*FREQUENCIES},'X_COST_POLICY_INVALID')
    return row|{'options':{key:row['options'].get(key,value) for key,value in CHOICES.items()}}


def require_cost(platform,c,choice):
    require(settings(platform,c)['options'][choice],'X_COST_OPTION_DISABLED')
    # This explicit same-App identity check recovers an original credential;
    # it must still work after the selected payer changes.
    if choice != 'legacy_identity':
        platform.phone_bindings.require_current_app(c)


def account_policy(platform,connection_id,binding_revision,change=None,enabled=None,frequency=None):
    with locked(platform.root/'connection.lock'):
        c=platform._connection(connection_id,binding_revision=binding_revision,local=True)
        current=settings(platform,c)
        if change is not None:
            require(change in CHOICES and type(enabled) is bool,'X_COST_POLICY_INVALID')
            if frequency is not None:
                require(change=='profile_refresh' and frequency in {'OFF',*FREQUENCIES},'X_COST_POLICY_INVALID')
                if not enabled:frequency='OFF'
            current['options'][change]=enabled
            if change=='profile_refresh':
                current['frequency']=(frequency or current['frequency']) if enabled else 'OFF'
            atomic_write(_file(platform,c,'pay-policy-'),current)
        return {'connection_id':connection_id,'binding_revision':binding_revision,
                'route_id':c.get('payer_route'),
                'publication_spending':platform._spending_view(c),**current}


def _authorized_access(platform,c,permissions=('users.read','tweet.read')):
    from .x_platform import _stored_tokens
    require(c['state']=='BOUND' and c['expires_at']>platform.clock()+30,'X_REAUTHORIZATION_REQUIRED')
    require(set(permissions)<=set(c['scope']),'X_READ_PERMISSION_DENIED')
    platform.phone_bindings.require_current_app(c)
    saved=platform.keychain.load(c['credential_scope'])
    require(saved is not None,'X_REAUTHORIZATION_REQUIRED')
    return Secret(_stored_tokens(saved)['access_token'])


def _receipt_path(platform,c,kind,request):
    require(type(request) is str and re.fullmatch('[a-f0-9]{32}',request),'X_COST_REQUEST_INVALID')
    digest=sha256((c['credential_scope']+':'+kind+':'+request).encode()).hexdigest()
    return platform.root/('approved-read-'+digest+'.json')


def profile_read(platform,connection_id,binding_revision,mode,request_id=None):
    snapshot=platform._load()
    c=platform._connection(connection_id,snapshot,binding_revision=binding_revision,local=True)
    require_cost(platform,c,'profile_refresh')
    lock=_file(platform,c,'profile-stats-').with_suffix('.lock')
    with locked(lock):
        snapshot=platform._load()
        account=platform._connection(connection_id,snapshot,binding_revision=binding_revision,local=True)
        require(account['credential_scope']==c['credential_scope'],'X_BINDING_CHANGED')
        policy=settings(platform,account)
        require(policy['options']['profile_refresh'],'X_COST_OPTION_DISABLED')
        last=_file(platform,c,'profile-stats-')
        history=read_optional(last) or {}
        if mode=='AUTO':
            delay=FREQUENCIES.get(policy['frequency'])
            if delay is None or platform.clock()<history.get('sent_at',c['profile'].get('read_at',0))+delay:
                return {'state':'NOT_DUE'}
            request_id=sha256((str(history.get('sent_at',0))+':'+str(delay)).encode()).hexdigest()[:32]
        path=_receipt_path(platform,c,'profile',request_id)
        old=read_optional(path)
        if old is not None:
            require(old['binding_revision']==binding_revision,'X_COST_REQUEST_INVALID')
            return old
        token=_authorized_access(platform,account)
        at=platform.clock()
        pending={'state':'RESULT_UNKNOWN','connection_id':connection_id,'binding_revision':binding_revision,'sent_at':at}
        atomic_write(path,pending)
        samples=history.get('samples',[])
        atomic_write(last,{'sent_at':at,'samples':samples})
        with x_spending.request(platform.api,'own_profile_refresh'):
            profile=platform.api.profile(token,phone=True)
        require(profile['id']==account['profile']['id'],'X_ORIGINAL_ACCOUNT_MISMATCH')
        with locked(platform.root/'connection.lock'):
            value=platform._load()
            current=platform._connection(connection_id,value,binding_revision=binding_revision,local=True)
            require(current['credential_scope']==c['credential_scope'],'X_BINDING_CHANGED')
            current['profile']=profile|{'read_at':at}
            platform._save(value)
        if 'followers_count' in profile:
            from .x_account_report import add_follower_sample
            atomic_write(last,{'sent_at':at,'samples':add_follower_sample(samples,at,profile['followers_count'])})
        result=pending|{'state':'OBSERVED','profile':current['profile'],'observed_at':at}
        atomic_write(path,result)
        return result


def profiles_all(platform,mode,request_id=None):
    results=[]
    for cid,connection in platform._load()['connections'].items():
        if connection['state']!='BOUND':
            continue
        revision=platform._binding_revision(connection)
        try:
            policy=settings(platform,connection)
            if not policy['options']['profile_refresh']:
                continue
            result=profile_read(platform,cid,revision,mode,request_id)
        except WCEError as error:
            results.append({'connection_id':cid,'state':str(error)})
        else:
            results.append({'connection_id':cid,'state':result['state']})
    return {'accounts':results}


def followers_quote(platform,connection_id,binding_revision):
    c=platform._connection(connection_id,binding_revision=binding_revision,local=True)
    p=c['profile']
    return {'enabled':settings(platform,c)['options']['followers_list'],
            'granted':'follows.read' in c['scope'],
            'grant_available':platform.follower_scope_write_available,
            'followers_count':p.get('followers_count'),
            'observed_at':p.get('read_at'),'unit_estimate_usd':PUBLISHED_PRICES['followers_list']}


def followers_read(platform,connection_id,binding_revision,request_id,max_results,previous_request=None):
    from .x_relations import _page_result
    c=platform._connection(connection_id,binding_revision=binding_revision,local=True)
    require_cost(platform,c,'followers_list')
    require('follows.read' in c['scope'],'X_RELATIONS_SCOPE_REQUIRED')
    require(type(max_results) is int and 1<=max_results<=1000,'X_RELATIONS_REQUEST_INVALID')
    path=_receipt_path(platform,c,'followers',request_id)
    with locked(path.with_suffix('.lock')):
        c=platform._connection(connection_id,binding_revision=binding_revision,local=True)
        require_cost(platform,c,'followers_list')
        stamp={'binding_revision':binding_revision,'previous_request':previous_request,'max_results':max_results}
        old=read_optional(path)
        if old is not None:
            require(all(old.get(key)==value for key,value in stamp.items()),'X_COST_REQUEST_INVALID')
            return {key:value for key,value in old.items() if key!='next_cursor'}
        cursor=None
        if previous_request is not None:
            prior=read_optional(_receipt_path(platform,c,'followers',previous_request))
            require(prior and prior.get('next_cursor') and prior.get('binding_revision')==binding_revision,
                    'X_OWN_FOLLOWER_CURSOR_UNAVAILABLE')
            cursor=prior['next_cursor']
        token=_authorized_access(platform,c,('users.read','tweet.read','follows.read'))
        owner=identifier(c['profile']['id'])
        pending=stamp|{'state':'RESULT_UNKNOWN','sent_at':platform.clock()}
        atomic_write(path,pending)
        with x_spending.request(platform.api,'own_followers',(owner,max_results,cursor)):
            response=platform.api.own_followers(token,owner,max_results,cursor)
        page=_page_result(response,max_results,cursor)
        platform._connection(connection_id,binding_revision=binding_revision,local=True)
        next_cursor=page.pop('next_token')
        result=pending|page|{'state':'OBSERVED','has_next':next_cursor is not None,'observed_at':platform.clock()}
        atomic_write(path,result|{'next_cursor':next_cursor})
        return result


_BALANCE_REASONS = {
    'X_APP_BEARER_REQUIRED': 'CREDENTIAL_REQUIRED',
    'X_KEYCHAIN_ACCESS_REQUIRED': 'KEYCHAIN_UNAVAILABLE',
    'X_KEYCHAIN_UNAVAILABLE': 'KEYCHAIN_UNAVAILABLE',
    'X_KEYCHAIN_INVALID_ITEM': 'CREDENTIAL_INVALID',
    'X_HTTP_401': 'UNAUTHORIZED',
    'X_HTTP_403': 'FORBIDDEN',
    'X_HTTP_429': 'RATE_LIMITED',
    'X_CREDITS_RESPONSE_INVALID': 'INVALID_RESPONSE',
    'X_RESPONSE_INCOMPLETE': 'INVALID_RESPONSE',
    'X_APP_BINDING_CHANGED': 'APP_CHANGED',
    'X_PAYER_SELECTION_CHANGED': 'APP_CHANGED',
    'X_DESKTOP_APP_REQUIRED': 'APP_REQUIRED',
    'X_DESKTOP_APP_AMBIGUOUS': 'APP_REQUIRED',
    'X_PAYER_SELECTION_REQUIRED': 'APP_REQUIRED',
    'X_PAYER_REMOVAL_PENDING': 'APP_CHANGED',
}


def _balance_problem(error):
    code = getattr(error, 'code', '')
    if isinstance(error, XResponseUnknown):
        reason = {'TIMEOUT': 'TIMEOUT', 'TRANSPORT_ERROR': 'NETWORK',
                  'RESPONSE_DECODE_ERROR': 'INVALID_RESPONSE'}[error.kind]
        return {'state': 'FAILED', 'reason': reason, 'code': 'X_RESPONSE_UNKNOWN'}
    if code in _BALANCE_REASONS:
        reason = _BALANCE_REASONS[code]
        result = {'state': 'RATE_LIMITED' if reason == 'RATE_LIMITED' else 'FAILED', 'reason': reason, 'code': code}
        delay = getattr(error, 'retry_at', None)
        if reason == 'RATE_LIMITED' and type(delay) is int and 0 < delay <= 8640000000000:
            result['retry_at'] = delay
        return result
    if isinstance(code, str) and re.fullmatch(r'X_HTTP_5[0-9]{2}', code):
        return {'state': 'FAILED', 'reason': 'X_SERVICE', 'code': code, 'http_status': int(code[-3:])}
    if isinstance(code, str) and re.fullmatch(r'X_HTTP_4[0-9]{2}', code):
        return {'state': 'FAILED', 'reason': 'REJECTED', 'code': code, 'http_status': int(code[-3:])}
    if isinstance(error, OSError):
        return {'state': 'FAILED', 'reason': 'LOCAL_UNAVAILABLE'}
    return {'state': 'RESULT_UNKNOWN', 'reason': 'UNCONFIRMED'}


def _selected_balance_route(platform, app):
    from .x_platform import fingerprint
    route = fingerprint(['x-phone-app', app['client_id']])
    if not platform.phone_bindings.app_explicitly_selected(route):
        return None
    routes = platform.phone_bindings.routes()
    selected = platform.phone_bindings.current_payer(routes)
    return route if [key for key, row in routes.items() if row['payer'] == selected] == [route] else None


def check_balance(platform,connection_id=None,binding_revision=None,request_id=None,*,payer_route=None):
    from .x_app_access import AppAccess
    from .x_payer_removal import revision

    def selected_app():
        if payer_route is not None:
            return platform.app_access.current_app(payer_route)
        account=platform._connection(connection_id,binding_revision=binding_revision,local=True)
        require_cost(platform,account,'balance_read')
        return account

    scope=AppAccess.scope(selected_app())
    cache=platform.root/('app-balance-'+scope+'.json')
    receipt=_receipt_path(platform,{'credential_scope':scope},'balance',request_id)
    with locked(cache.with_suffix('.lock'), nonblocking=payer_route is not None):
        evidence = None
        try:
            with locked(platform.root/'connection.lock'):
                app = selected_app()
                require(AppAccess.scope(app) == scope, 'X_APP_BINDING_CHANGED')
                old = read_optional(receipt)
                if old is not None:
                    return old
                route = _selected_balance_route(platform, app)
                if route is not None:
                    generation = revision(platform, route)
                    evidence = platform.app_access.begin_balance_check(scope, generation, request_id)
                token = platform.app_access.token(app)
                atomic_write(receipt, {'state': 'RESULT_UNKNOWN', 'sent_at': platform.clock()})
            with x_spending.request(platform.api,'app_balance'):
                value = platform.api.credits(token)
            with locked(platform.root/'connection.lock'):
                require(AppAccess.scope(selected_app()) == scope, 'X_APP_BINDING_CHANGED')
                if evidence is not None:
                    require(_selected_balance_route(platform, app) == route and revision(platform, route) == generation
                            and platform.app_access.current_balance_check(evidence), 'X_APP_BINDING_CHANGED')
                result = {'state': 'OBSERVED', 'observed_at': platform.clock(), **value}
                atomic_write(cache,result)
                atomic_write(receipt,result)
                if evidence is not None:
                    platform.app_access.finish_balance_check(evidence, {'state': 'OBSERVED'},
                        token=token,observed_at=result['observed_at'])
        except Exception as error:
            if evidence is not None:
                platform.app_access.finish_balance_check(evidence, _balance_problem(error))
            raise
        return result


def _balance_sample(platform, app):
    from .x_app_access import AppAccess

    path=platform.root/('app-balance-'+AppAccess.scope(app)+'.json')
    try:
        cached=read_optional(path)
    except (WCEError,OSError):
        return None
    if type(cached) is not dict or cached.get('state')!='OBSERVED':
        return None
    stamp=cached.get('observed_at')
    total=cached.get('total_balance')
    if (type(stamp) not in (int,float) or not 0<stamp<=8640000000000
            or type(total) not in (int,float) or not total>=0
            or type(total) is float and not math.isfinite(total)):
        return None
    result={'total_balance':total,'observed_at':stamp}
    for field in ('prepaid_balance','free_balance'):
        amount=cached.get(field)
        if (type(amount) in (int,float) and (type(amount) is int or math.isfinite(amount))
                and (field=='prepaid_balance' or amount>=0)):
            result[field]=amount
    grants=cached.get('free_grants')
    if type(grants) is list:
        result['free_grants']=[{'amount':grant['amount'],'expires_at':grant.get('expires_at')}
            for grant in grants if type(grant) is dict and type(grant.get('amount')) in (int,float)
            and grant['amount']>=0 and (type(grant['amount']) is int or math.isfinite(grant['amount']))
            and type(grant.get('expires_at')) in (str,type(None))]
    return result


def _payer_balance(platform, routes, payer):
    samples=[sample for app in routes.values() if app['payer']==payer
             if (sample:=_balance_sample(platform,app)) is not None]
    newest=max(samples,key=lambda sample:sample['observed_at'],default=None)
    if newest is not None and any(sample!=newest and sample['observed_at']==newest['observed_at'] for sample in samples):
        return None
    return newest


def _refresh_path(platform,payer):
    from .x_platform import fingerprint
    return platform.root/('payer-balance-refresh-'+fingerprint(['x-payer-refresh',payer])+'.json')


def _refresh_state(platform,payer):
    return read_optional(_refresh_path(platform,payer)) or {'enabled':False,'interval_minutes':30}


def _refresh_view(platform,payer,sample):
    state=_refresh_state(platform,payer)
    return state|{'next_due_at':max(
        max(state.get('last_attempt',0),(sample or {}).get('observed_at',0))+state['interval_minutes']*60,
        state.get('retry_at',0))}


def _refresh_accounts(platform,routes,payer):
    clients={row['client_id']:row for row in routes.values() if row['payer']==payer}
    accounts=platform._load()['connections'].values()
    return [{'connection_id':account['connection_id'],'binding_revision':platform._binding_revision(account),
             'app':clients[account['client_id']]['name'],'handle':'@'+account['profile']['username']}
            for account in accounts if account['state'] in ('BOUND','REFRESHING') and account.get('client_id') in clients
            and settings(platform,account)['options']['balance_read']]


def payer_refresh_settings(platform,payer,*,enabled=None,interval_minutes=None,connection_id=None):
    routes=platform.phone_bindings.routes()
    require(platform.phone_bindings.current_payer(routes)==payer,'X_PAYER_SELECTION_CHANGED')
    path=_refresh_path(platform,payer)
    if enabled is not None:
        require(type(interval_minutes) is int and interval_minutes>0,'X_PAYER_INTERVAL_INVALID')
        with locked(path.with_suffix('.lock')):
            require(platform.phone_bindings.current_payer(platform.phone_bindings.routes())==payer,'X_PAYER_SELECTION_CHANGED')
            options=_refresh_accounts(platform,routes,payer)
            account=next((option for option in options if option['connection_id']==connection_id),None)
            require(account is not None or not enabled and connection_id is None,'X_PAYER_BALANCE_APP_REQUIRED')
            state=_refresh_state(platform,payer)|{'enabled':enabled,'interval_minutes':interval_minutes,
                                                  'connection_id':connection_id}
            atomic_write(path,state)
    return {'payer':payer,'accounts':_refresh_accounts(platform,routes,payer),
            **_refresh_view(platform,payer,_payer_balance(platform,routes,payer))}


def payer_balance_refresh(platform,payer,mode,request_id=None,target=None):
    try:
        return _payer_balance_refresh(platform,payer,mode,request_id,target)
    except WCEError as error:
        if mode == 'MANUAL' and error.code == 'CONNECTION_BUSY':
            return {'state': 'CHECKING', 'reason': 'IN_PROGRESS'}
        raise


def _payer_balance_refresh(platform,payer,mode,request_id,target):
    from .x_payer_removal import revision
    path=_refresh_path(platform,payer)
    with locked(path.with_suffix('.lock'), nonblocking=mode=='MANUAL'):
        routes=platform.phone_bindings.routes()
        require(platform.phone_bindings.current_payer(routes)==payer,'X_PAYER_SELECTION_CHANGED')
        payer_route=(target or {}).get('payer_route')
        if payer_route is not None:
            require(mode=='MANUAL','X_COST_REQUEST_INVALID')
            with locked(platform.root/'connection.lock'):
                app=platform.app_access.current_app(payer_route)
                require(app['payer']==payer,'X_PAYER_SELECTION_CHANGED')
                if 'removal_revision' in target:
                    require(platform.phone_bindings.app_explicitly_selected(payer_route) and
                            revision(platform,payer_route)==target['removal_revision'],'X_PAYER_SELECTION_CHANGED')
        sample=_payer_balance(platform,routes,payer)
        state=_refresh_view(platform,payer,sample)
        now=platform.clock()
        if mode=='AUTO' and not state['enabled']:
            return {'state':'DISABLED'}
        if request_id and state.get('last_request')==request_id:
            evidence = (platform.app_access.balance_connection(app, revision(platform,payer_route),
                        _balance_sample(platform,app), request_id=request_id) if payer_route is not None else None)
            return {'state':state.get('last_result','RESULT_UNKNOWN'),'next_due_at':state['next_due_at'],**(evidence or {})}
        if now<state.get('retry_at',0):
            return {'state':'WAITING','reason':'RATE_LIMITED','retry_at':state['retry_at'],'next_due_at':state['next_due_at']}
        if mode=='AUTO' and now<state['next_due_at']:
            return {'state':'WAITING','next_due_at':state['next_due_at']}
        explicit_target=target is not None
        if explicit_target and payer_route is None:
            require(mode=='MANUAL','X_COST_REQUEST_INVALID')
            account=platform._connection(target['connection_id'],binding_revision=target['binding_revision'],local=True)
            require(account['state'] in ('BOUND','REFRESHING') and 'client_id' in account,'X_REAUTHORIZATION_REQUIRED')
            require_cost(platform,account,'balance_read')
        elif not explicit_target:
            options=_refresh_accounts(platform,routes,payer)
            connection=state.get('connection_id')
            target=next((option for option in options if option['connection_id']==connection),None)
            if target is None:
                return {'state':'APP_REQUIRED'}
        request=request_id or token_hex(16)
        state.pop('next_due_at')
        state.update(last_request=request,last_attempt=now,last_result='RESULT_UNKNOWN',retry_at=0)
        if payer_route is None:
            atomic_write(path,state)
        diagnostic={}
        try:
            if payer_route is not None:
                result=check_balance(platform,request_id=request,payer_route=payer_route)
            else:
                result=check_balance(platform,target['connection_id'],target['binding_revision'],request)
            state['last_result']=result['state']
        except (WCEError, OSError) as error:
            if isinstance(error, WCEError) and error.code == 'CONNECTION_BUSY':
                raise
            issue = _balance_problem(error)
            if payer_route is not None and issue['reason'] in ('CREDENTIAL_REQUIRED','CREDENTIAL_INVALID',
                                                              'KEYCHAIN_UNAVAILABLE','APP_CHANGED','APP_REQUIRED'):
                return issue | {'next_due_at':now}
            state['last_result'] = issue.pop('state')
            state['retry_at'] = issue.get('retry_at',0)
            if not explicit_target:
                issue.pop('code',None)
            diagnostic = issue
        atomic_write(path,state)
        return {'state':state['last_result'],'next_due_at':_refresh_view(platform,payer,sample)['next_due_at'],**diagnostic}


def _payer_label(routes, payer):
    for route_id, app in routes.items():
        suffix = ' · ' + route_id[:16]
        if app['payer'] == payer and app['purpose'] == 'jiusera-app:' + route_id and payer.endswith(suffix):
            return app.get('name') or payer.removesuffix(suffix)
    return payer


def payer_balance_snapshot(platform, period=None):
    """Project only the selected payer's local balance and original ledger."""
    from . import x_payer_removal
    routes=platform.phone_bindings.routes()
    payer=platform.phone_bindings.current_payer(routes)
    history={'source':'UNAVAILABLE','as_of':datetime.fromtimestamp(platform.clock(),timezone.utc).date().isoformat()}
    if payer is None:
        return {'currency':'USD','state':'SELECT_REQUIRED' if routes else 'NOT_CONFIGURED','payer':None,
                'balance':None,'official_total':None,'estimate_usd':None,'history':history}
    newest=_payer_balance(platform,routes,payer)
    refresh=_refresh_view(platform,payer,newest)
    if period is None:
        targets=[key for key,row in routes.items() if row['payer']==payer]
        manual_target=None
        connection=None
        if len(targets)==1 and platform.phone_bindings.app_explicitly_selected(targets[0]):
            key=targets[0]
            removal=x_payer_removal.record(platform,key)
            if not removal or removal['state']=='REMOVED':
                manual_target={'payer_route':key,'removal_revision':removal['request_id'] if removal else x_payer_removal.NO_REMOVAL}
                connection=platform.app_access.balance_connection(routes[key],manual_target['removal_revision'],newest)
        return {'currency':'USD','state':'CURRENT','payer':payer,'payer_label':_payer_label(routes,payer),
                'balance':newest,'official_today':None,'official_total':None,'refresh':refresh,'history':history,'manual_target':manual_target,
                'balance_connection':connection}
    ledger=billing_directory(platform,period,payer=payer,include_app_balances=False)
    confirmed=[row['estimate_usd'] for group in ledger['groups'] for row in group['accounts'] if row['posts']]
    return {'currency':'USD','state':'CURRENT','payer':payer,'payer_label':_payer_label(routes,payer),
            'balance':newest,'period_utc':ledger['period_utc'],'official_today':None,'official_total':ledger['official_total'],
            'refresh':refresh,'history':history,
            'estimate_usd':round(sum(confirmed),3) if confirmed else None}


def billing_directory(platform,period,*,payer=None,include_app_balances=True):
    from .x_platform import fingerprint
    from . import x_payer_removal
    state=platform._load()
    now=datetime.fromtimestamp(platform.clock(),timezone.utc)
    month=now.month if period=='CURRENT' else (now.month-2)%12+1
    year=now.year-(period=='PREVIOUS' and now.month==1)
    groups={}
    ownership={}
    registered=platform.phone_bindings.routes()
    removals=x_payer_removal.records(platform) if include_app_balances else {}
    current=platform.phone_bindings.current_payer(registered)
    current_routes=[key for key,row in registered.items() if row['payer']==current]
    explicit_route=(current_routes[0] if len(current_routes)==1 and
                    platform.phone_bindings.app_explicitly_selected(current_routes[0]) else None)
    def register(connection_id,active,historical):
        client=active.get('client_id',state['client_id'])
        key=active.get('payer_route') or fingerprint(['x-phone-app',client])
        configured=registered.get(key)
        if payer is not None and (configured or {}).get('payer')!=payer:
            return
        old=(removals.get(key) or {}).get('app')
        group=groups.setdefault(key,{'route_id':key,'name':(configured or old or {}).get('name') or active.get('application_name') or '既有共享 App',
                                    'payer':configured['payer'] if configured else None,
                                    'purpose':configured['purpose'] if configured else None,'accounts':[]})
        row={'connection_id':connection_id,'binding_revision':platform._binding_revision(active),
             'handle':'@'+active['profile']['username'],'posts':0,'media':0,'estimate_usd':0.0,'unknown':0,
             'historical':historical}
        group['accounts'].append(row)
        ownership[active['credential_scope']]=row

    for connection_id,active in state['connections'].items():
        register(connection_id,active,active['state']=='DISCONNECTED')
        for prior in state.get('retired',{}).get(connection_id,{}).values():
            register(connection_id,prior,True)
    for key,configured in registered.items():
        if payer is not None and configured['payer']!=payer:
            continue
        group=groups.setdefault(key,platform.phone_bindings.route_view(key,configured)|{'accounts':[]})
        if include_app_balances:
            group['balance']=_balance_sample(platform,configured)
            if current_routes==[key]:
                removal=removals.get(key)
                if not removal or removal['state']=='REMOVED':
                    group['balance_target']={'payer_route':key}
                    group['removal_revision']=removal['request_id'] if removal else x_payer_removal.NO_REMOVAL
                    if explicit_route==key:
                        group['balance_target']['removal_revision']=group['removal_revision']
                        connection=platform.app_access.balance_connection(configured,group['removal_revision'],group['balance'])
                        if connection:
                            group['balance_connection']=connection
    pending=[]
    for key,removal in removals.items():
        app=removal['app']
        if removal['state']!='REMOVED':
            pending.append({'state':'REMOVAL_PENDING','payer':app['payer'],'payer_route':key,
                            'request_id':removal['request_id'],'removal_revision':removal['revision']})
        if payer is None and key not in registered:
            group=groups.setdefault(key,{'route_id':key,'name':app['name'],'payer':None,'accounts':[]})
            group.update(historical_payer=app['payer'],purpose=app['purpose'],balance=_balance_sample(platform,app))
    if ownership:
        from .own_account_metadata import read_metadata
        for path in platform.root.iterdir():
            if not re.fullmatch(r'[a-f0-9]{64}\.json',path.name):continue
            receipt=read_metadata(path)
            if type(receipt) is not dict or receipt.get('kind') not in {'post','upload'}:continue
            row=ownership.get(receipt.get('application_scope'))
            if not row or receipt.get('connection_id')!=row['connection_id']:continue
            if platform._attempt_path(row['connection_id'],receipt['kind'],receipt.get('attempt_id'))!=path:continue
            stamp=receipt.get('created_at')
            if type(stamp) not in (float,int):continue
            try: moment=datetime.fromtimestamp(stamp,timezone.utc)
            except (ValueError,OverflowError,OSError):continue
            if (moment.year,moment.month)!=(year,month):continue
            if receipt.get('state')=='RESULT_UNKNOWN':
                row['unknown']+=1
            if receipt.get('state')!='SUCCEEDED':continue
            if receipt['kind']=='upload':row['media']+=1
            else:
                text=(receipt.get('input') or {}).get('text')
                if type(text) is not str:continue
                row['posts']+=1
                row['estimate_usd']=round(row['estimate_usd']+PUBLISHED_PRICES[post_choice(text)],3)
    registered_payers=list(dict.fromkeys(row['payer'] for row in registered.values()))
    return {'period_utc':f'{year:04d}-{month:02d}','observed_at':platform.clock(),
            'official_balance':None,'official_total':None,'current_payer':current,
            'explicit_current_route':explicit_route,
            'pending_removals':pending,
            'registered_payers':registered_payers,
            'payer_labels':{name:_payer_label(registered,name) for name in registered_payers},
            'groups':list(groups.values())}
