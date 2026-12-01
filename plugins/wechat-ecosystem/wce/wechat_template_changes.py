"""Maintain the selected account's template libraries; no delivery operations."""
from .contracts import WCEError
from .draft_group_wire import digest
from . import wechat_operating_reads as reads

ROUTES = {
    'select_account_template': '/cgi-bin/template/api_add_template',
    'remove_account_template': '/cgi-bin/template/del_private_template',
    'select_subscription_template': '/wxaapi/newtmpl/addtemplate',
    'remove_subscription_template': '/wxaapi/newtmpl/deltemplate',
    'apply_template_industries': '/cgi-bin/template/api_set_industry',
}
CHECK = 'check_template_change'
READS = {'template_library_snapshot','plan_template_industries'}
REV = {'type':'string','pattern':'^[0-9a-f]{64}$'}
REF = {'type':'string','pattern':'^[A-Za-z0-9_-]{1,128}$'}
NAME = {'type':'string','minLength':1,'maxLength':128}
POS = {'type':'integer','minimum':1}
IND = {'type':'integer','minimum':1,'maximum':41}
# Populated from the archived official industry table at build time.
INDUSTRIES = {
    1: ('IT科技', '互联网/电子商务'),
    2: ('IT科技', 'IT软件与服务'),
    3: ('IT科技', 'IT硬件与设备'),
    4: ('IT科技', '电子技术'),
    5: ('IT科技', '通信与运营商'),
    6: ('IT科技', '网络游戏'),
    7: ('金融业', '银行'),
    8: ('金融业', '基金理财信托'),
    9: ('金融业', '保险'),
    10: ('餐饮', '餐饮'),
    11: ('酒店旅游', '酒店'),
    12: ('酒店旅游', '旅游'),
    13: ('运输与仓储', '快递'),
    14: ('运输与仓储', '物流'),
    15: ('运输与仓储', '仓储'),
    16: ('教育', '培训'),
    17: ('教育', '院校'),
    18: ('政府与公共事业', '学术科研'),
    19: ('政府与公共事业', '交警'),
    20: ('政府与公共事业', '博物馆'),
    21: ('政府与公共事业', '公共事业非盈利机构'),
    22: ('医药护理', '医药医疗'),
    23: ('医药护理', '护理美容'),
    24: ('医药护理', '保健与卫生'),
    25: ('交通工具', '汽车相关'),
    26: ('交通工具', '摩托车相关'),
    27: ('交通工具', '火车相关'),
    28: ('交通工具', '飞机相关'),
    29: ('房地产', '建筑'),
    30: ('房地产', '物业'),
    31: ('消费品', '消费品'),
    32: ('商业服务', '法律'),
    33: ('商业服务', '会展'),
    34: ('商业服务', '中介服务'),
    35: ('商业服务', '认证'),
    36: ('商业服务', '审计'),
    37: ('文体娱乐', '传媒'),
    38: ('文体娱乐', '体育'),
    39: ('文体娱乐', '娱乐休闲'),
    40: ('印刷', '印刷'),
    41: ('其它', '其它'),
}
ADDS = {'select_account_template','select_subscription_template'}
DELETES = {'remove_account_template','remove_subscription_template'}


def specs(action, key, handle, confirm):
    common = {'confirm':confirm,'request_key':key,'expected_revision':REV}
    industries = {'primary':IND,'secondary':IND}
    return {
        'template_library_snapshot':action('template_library_snapshot',{'family':{'type':'string','enum':['ordinary','subscription']}}),
        'plan_template_industries':action('plan_template_industries',industries),
        'apply_template_industries':action('apply_template_industries',{**common,**industries}),
        'select_account_template':action('select_account_template',{
            **common,'short_id':{'type':'string','pattern':'^(TM|OPENTMTM)?[0-9]{1,32}$'},
            'keywords':{'type':'array','minItems':1,'maxItems':64,'items':NAME}}),
        'select_subscription_template':action('select_subscription_template',{
            **common,'category_id':POS,'title_id':POS,'title_offset':{'type':'integer','minimum':0},
            'keyword_ids':{'type':'array','minItems':2,'maxItems':5,'items':POS},
            'scene':{'type':'string','minLength':1,'maxLength':60}}),
        **{mode:action(mode,{**common,'template_id':REF}) for mode in DELETES},
        CHECK:action(CHECK,{'operation_handle':handle}),
    }


def _library(client,family):
    mode='account_templates' if family=='ordinary' else 'subscription_templates'
    id_key='template_id' if family=='ordinary' else 'priTmplId'
    result=reads.execute(client,{},mode)
    if result['state']=='REJECTED':return result
    items=sorted(result['items'],key=lambda r:r[id_key])
    if len(items)!=len({r[id_key] for r in items}):raise WCEError('WECHAT_TEMPLATE_LIBRARY_UNVERIFIED')
    return {'state':'OBSERVED','family':family,'items':items,
            'revision':digest([client.binding_sha,family,items])}


def _industry_view(client,primary,secondary):
    if primary==secondary:raise WCEError('WECHAT_INDUSTRIES_MUST_DIFFER')
    current=reads.execute(client,{},'template_industries')
    if current['state']=='REJECTED':return current
    library=_library(client,'ordinary')
    if library['state']=='REJECTED':return library
    labels=[current[k] for k in ('primary_industry','secondary_industry')]
    requested=[{'first_class':INDUSTRIES[n][0],'second_class':INDUSTRIES[n][1]} for n in (primary,secondary)]
    return {'state':'OBSERVED','current':labels,'requested':requested,'templates_exposed_to_change':library['items'],
            'revision':digest([library['revision'],labels,primary,secondary]),
            'monthly_changes_allowed':1,'remaining_changes':None,
            'impact':'WECHAT_REMOVES_TEMPLATES_FROM_PREVIOUS_INDUSTRY'}


def _same_industries(left,right):
    return [(r['first_class'],r['second_class'].replace('|','/')) for r in left]==[
        (r['first_class'],r['second_class'].replace('|','/')) for r in right]


def _observe(db,client,row):
    from .wechat_content import public,_finish
    kind=row['kind'];intent=row['intent'];state=row['state']
    if state not in ('UNKNOWN','ACCEPTED_UNVERIFIED','COMPLETED'):return public(row)
    try:
        if kind=='apply_template_industries':
            v=_industry_view(client,intent['primary'],intent['secondary'])
            if v['state']=='REJECTED':readback={'state':'UNAVAILABLE','error_code':v['error_code']}
            else:
                old=set(row['previous_template_ids'])
                current={t['template_id'] for t in v['templates_exposed_to_change']}
                readback={'state':'MATCH' if _same_industries(v['current'],v['requested']) else 'DIFFERENT',
                          'previous_ids_observed_absent':sorted(old-current)}
        else:
            reference=row.get('result',{}).get('template_id') if kind in ADDS else intent['reference']
            if not reference:
                return _finish(db,client,row,state,readback={'state':'NO_PROVIDER_REFERENCE'})
            current=_library(client,intent['family'])
            if current['state']=='REJECTED':readback={'state':'UNAVAILABLE','error_code':current['error_code']}
            else:
                id_key='template_id' if intent['family']=='ordinary' else 'priTmplId'
                present=any(r[id_key]==reference for r in current['items'])
                readback={'state':'MATCH' if present==(kind in ADDS) else 'DIFFERENT','template_id':reference}
    except WCEError as err:
        client.guard();readback={'state':'UNAVAILABLE','reason':err.code}
    if state=='ACCEPTED_UNVERIFIED' and readback['state']=='MATCH':
        state='COMPLETED'
    return _finish(db,client,row,state,readback=readback)


def _subscription_selection(client,args):
    cats=reads.execute(client,{},'subscription_categories')
    if cats['state']=='REJECTED':return cats
    if not any(c['id']==args['category_id'] for c in cats['items']):return {'state':'SOURCE_CHANGED'}
    titles=reads.execute(client,{'category_ids':[args['category_id']],'start':args['title_offset'],'limit':30},'subscription_titles')
    if titles['state']=='REJECTED':return titles
    if not any(t['categoryId']==args['category_id'] and t['tid']==args['title_id'] for t in titles['items']):
        return {'state':'SOURCE_CHANGED'}
    words=reads.execute(client,{'title_id':args['title_id']},'subscription_keywords')
    if words['state']=='REJECTED':return words
    if not set(args['keyword_ids'])<={w['kid'] for w in words['items']}:return {'state':'SOURCE_CHANGED'}
    return {'state':'OBSERVED'}


def execute(db,client,args,kind):
    from .wechat_content import _at_send,_reserve,_request,_finish,_operation,public
    from .wechat_content_ops import _delivery_value
    from .current_draft_management import _save
    import re
    if kind=='template_library_snapshot':return _library(client,args['family'])
    if kind=='plan_template_industries':return _industry_view(client,args['primary'],args['secondary'])
    if kind==CHECK:
        row=_operation(db,client.policy,handle=args['operation_handle'])
        if row['kind'] not in ROUTES:raise WCEError('WECHAT_TEMPLATE_OPERATION_MISMATCH')
        return _observe(db,client,row)
    client.guard('draft_save')
    family='subscription' if 'subscription' in kind else 'ordinary'
    id_key='priTmplId' if family=='subscription' else 'template_id'
    intent={'family':family,'request_input':digest(args)}
    if kind in DELETES:
        intent['reference']=args['template_id'];payload={id_key:args['template_id']}
    elif kind=='select_subscription_template':
        kids=args['keyword_ids']
        if len(args['scene'])>15 or len(set(kids))!=len(kids):raise WCEError('WECHAT_TEMPLATE_SELECTION_INVALID')
        payload={'tid':str(args['title_id']),'kidList':kids,'sceneDesc':args['scene']}
    elif kind=='select_account_template':
        words=args['keywords']
        if len(set(words))!=len(words):raise WCEError('WECHAT_TEMPLATE_SELECTION_INVALID')
        payload={'template_id_short':args['short_id'],'keyword_name_list':words}
    else:
        intent.update(primary=args['primary'],secondary=args['secondary'])
        payload={'industry_id1':str(args['primary']),'industry_id2':str(args['secondary'])}
    effect=digest([client.binding_sha,kind,payload]);intent['template_effect']=effect
    prior=db.execute('SELECT handle FROM request_keys WHERE key=?',(args['request_key'],)).fetchone()
    if prior is None:
        pending=db.execute("""SELECT handle FROM operations WHERE json_extract(row_json,'$.intent.template_effect')=?
            AND json_extract(row_json,'$.state') IN ('UNKNOWN','ACCEPTED_UNVERIFIED') LIMIT 1""",(effect,)).fetchone()
        if pending:return public(_operation(db,client.policy,handle=pending[0]))
        if kind=='apply_template_industries':
            outstanding=db.execute("""SELECT handle FROM operations WHERE json_extract(row_json,'$.kind')=?
                AND json_extract(row_json,'$.binding_sha256')=?
                AND json_extract(row_json,'$.state') IN ('UNKNOWN','ACCEPTED_UNVERIFIED') LIMIT 1""",
                (kind,client.binding_sha)).fetchone()
            if outstanding:
                return {'state':'PRIOR_INDUSTRY_CHANGE_UNRESOLVED','original_handle':outstanding[0]}
    row=_reserve(db,client.policy,args['request_key'],kind,intent)
    if row['state']!='PREPARED':return public(row)
    source=(_industry_view(client,args['primary'],args['secondary']) if kind=='apply_template_industries'
            else _library(client,family))
    if source['state']=='REJECTED':return _finish(db,client,row,'REJECTED',error_code=source['error_code'])
    if source['revision']!=args['expected_revision']:return _finish(db,client,row,'SOURCE_CHANGED')
    if kind in DELETES and not any(t[id_key]==args['template_id'] for t in source['items']):
        return _finish(db,client,row,'SOURCE_CHANGED')
    if kind=='apply_template_industries':
        if _same_industries(source['current'],source['requested']):return _finish(db,client,row,'UNCHANGED')
        row['previous_template_ids']=[r['template_id'] for r in source['templates_exposed_to_change']];_save(db,row)
    if kind=='select_subscription_template':
        selected=_subscription_selection(client,args)
        if selected['state']=='REJECTED':return _finish(db,client,row,'REJECTED',error_code=selected['error_code'])
        if selected['state']!='OBSERVED':return _finish(db,client,row,'SOURCE_CHANGED')
    raw=client.send(_request(ROUTES[kind],payload,client.secret),before_http=lambda:_at_send(db,row),capability='draft_save')
    try:value=_delivery_value(raw,client)
    except WCEError:
        client.guard();return public(row)
    client.guard()
    if 'errcode' not in value:return public(row)
    if value['errcode']:return _finish(db,client,row,'REJECTED',error_code=value['errcode'])
    result={}
    if kind in ADDS:
        reference=value.get(id_key)
        if type(reference) is not str or not re.fullmatch(r'[a-zA-Z0-9_-]{1,128}',reference):return public(row)
        result['template_id']=reference
    _finish(db,client,row,'ACCEPTED_UNVERIFIED',result=result)
    return _observe(db,client,row)
