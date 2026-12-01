"""Scan-authorized customer queue and template catalogue reads."""
from math import isfinite
from time import time
import re
from urllib.parse import urlencode,urlsplit

from .contracts import WCEError
from .wechat_service_operations import CURSOR, TS
from . import wechat_operating_reads, wechat_reader_queries, wechat_channel_directory
from .wechat_operating_reads import TEMPLATE_FIELDS, fields

PERMISSIONS = {
    'service_waiting': (1,6,100,101),
    'service_directory': (1,6,19,100,101),
    'service_sessions': (1,6,100,101),
    'reader_service_session': (1,6,100,101),
    'reader_service_history': (1,6,19,100,101),
    'account_templates': (7,100,101),
    'template_industries': (7,100,101),
    'subscription_categories': (18,89),
    'subscription_templates': (18,89),
    'subscription_keywords': (18,89),
    'subscription_titles': (18,89),
    'blocked_template_records': (7,100,101),
    'broadcast_speed': (7,),
    'preview_menu_for_reader': (15,),
    'qr_rule_page': (3,18),
}
ROUTES = {action:action.replace('_','-') for action in PERMISSIONS}
INDUSTRY_FIELDS = {'first_class':str,'second_class':str}


def specs(action):
    operating=wechat_operating_reads.specs(action)
    # The site's JSON integer checks use Number.MAX_SAFE_INTEGER.
    operating['subscription_keywords']['properties']['title_id']['maximum']=2**53-1
    title_fields=operating['subscription_titles']['properties']
    title_fields['category_ids']['items']['maximum']=2**53-1
    title_fields['start']['maximum']=2**53-1
    operating['service_directory']=action('service_directory')
    operating['service_sessions']=action('service_sessions',{'agent_ref':{'type':'string','pattern':r'^[a-f0-9]{64}$'}})
    operating['reader_service_session']=action('reader_service_session',{'page_ref':wechat_reader_queries.PAGE,
                                                                        'index':wechat_reader_queries.INDEX})
    operating['reader_service_history']=action('reader_service_history', {
        'page_ref':wechat_reader_queries.PAGE, 'index':wechat_reader_queries.INDEX, 'start':TS, 'end':TS
    }, {'history_cursor':CURSOR})
    yield from (operating[name] for name in ROUTES if name in operating)
    typed={'blocked_id':{'type':'string','pattern':r'^[A-Za-z0-9_-]{1,128}$'},
           'largest_id':{'type':'integer','minimum':0,'maximum':2**53-1},
           'limit':{'type':'integer','minimum':1,'maximum':100}}
    yield action('blocked_template_records', typed)
    yield action('broadcast_speed')
    yield action('preview_menu_for_reader',{'page_ref':wechat_reader_queries.PAGE,'index':wechat_reader_queries.INDEX})
    yield wechat_channel_directory.actions(action)['qr_rule_page']


def query(args):
    name=args['action']
    if name=='reader_service_history':
        if not 0 < args['end'] - args['start'] <= 86400 or args['end'] > int(time()):
            raise WCEError('INVALID_TOOL_ARGUMENTS')
        values={k:args[k] for k in ('page_ref','index','start','end','history_cursor') if k in args}
    elif name=='service_sessions':
        values={'agent_ref':args['agent_ref']}
    elif name in ('preview_menu_for_reader','reader_service_session'):
        values={k:args[k] for k in ('page_ref','index')}
    elif name=='qr_rule_page':
        values={k:args[k] for k in ('linked_mini_appid','page','size')}
    elif name=='subscription_titles':
        if len(set(args['category_ids'])) != len(args['category_ids']):
            raise WCEError('INVALID_TOOL_ARGUMENTS')
        values={'category_ids':','.join(map(str,args['category_ids'])),'start':args['start'],'limit':args['limit']}
    elif name=='subscription_keywords':
        values={'title_id':args['title_id']}
    elif name=='blocked_template_records':
        values={k:args[k] for k in ('blocked_id','largest_id','limit')}
    else:
        return ''
    return '?'+urlencode(values)


def menu_items(rows, child=False):
    if type(rows) is not list or len(rows)>(5 if child else 3):
        raise WCEError('WECHAT_MENU_UNVERIFIED')
    items=[]
    for row in rows:
        item=fields(row,{'name':str,'type':str})
        if item['type']=='SUBMENU':
            if child:
                raise WCEError('WECHAT_MENU_UNVERIFIED')
            item['buttons']=menu_items(row.get('buttons'),True)
        elif 'material_type' in row:
            item.update(fields(row,{'material_type':str}))
        items.append(item)
    return items


def qr_rules(value,args):
    counts=fields(value,{'page':int,'total':int})
    rows=value.get('items')
    if (counts['page']!=args['page'] or type(rows) is not list or len(rows)>min(args['size'],counts['total'])
            or 'next_page' not in value):
        raise WCEError('WECHAT_QR_RULES_UNVERIFIED')
    expected=args['page']+1 if rows and args['page']*args['size']<counts['total'] else None
    if value['next_page']!=expected or (expected is not None and type(value['next_page']) is not int):
        raise WCEError('WECHAT_QR_RULES_UNVERIFIED')
    items=[]
    for row in rows:
        item=fields(row,{'page_path':str,'state':int})
        if item['state'] not in (1,2) or '?' in item['page_path'] or '#' in item['page_path']:
            raise WCEError('WECHAT_QR_RULES_UNVERIFIED')
        if 'prefix_display' in row:
            raw=fields(row,{'prefix_display':str})['prefix_display']
            try:
                url=urlsplit(raw)
                if (url.scheme not in ('http','https') or not url.hostname or url.username is not None
                        or url.password is not None or '?' in raw or '#' in raw):
                    raise ValueError
            except ValueError:
                raise WCEError('WECHAT_QR_RULES_UNVERIFIED') from None
            item['prefix_display']=raw
        items.append(item)
    extra=fields(value,{k:int for k in ('qrcodejump_open','qrcodejump_pub_quota') if k in value})
    if extra.get('qrcodejump_open',0) not in (0,1):
        raise WCEError('WECHAT_QR_RULES_UNVERIFIED')
    return counts | extra | {'next_page':expected,'items':items}


def project(action, value, args):
    if action=='reader_service_session':
        if 'agent_ref' not in value:
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        ref=value['agent_ref']
        if ref is None and 'started_at' not in value:
            return {'agent_ref':None}
        if type(ref) is not str or not re.fullmatch(r'[a-f0-9]{64}',ref):
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        return {'agent_ref':ref,**fields(value,{'started_at':int})}
    if action=='qr_rule_page':
        return qr_rules(value,args)
    if action=='preview_menu_for_reader':
        return {'items':menu_items(value.get('items'))}
    if action=='broadcast_speed':
        speed=fields(value,{'speed':int})['speed']
        actual=value.get('realspeed')
        if speed>4 or type(actual) not in (int,float) or actual<0 or (type(actual) is float and not isfinite(actual)):
            raise WCEError('WECHAT_BROADCAST_SPEED_UNVERIFIED')
        return {'speed':speed,'realspeed':actual}
    if action == 'template_industries':
        return {key:fields(value.get(key), INDUSTRY_FIELDS) for key in ('primary_industry','secondary_industry')}
    rows = value.get('items')
    if type(rows) is not list:
        raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
    if action=='reader_service_history':
        if len(rows)>100:
            raise WCEError('WECHAT_SERVICE_RESPONSE_UNVERIFIED')
        items=[fields(row,{'time':int,'operator_code':int}) for row in rows]
        if any(not args['start']<=row['time']<=args['end'] for row in items):
            raise WCEError('WECHAT_SERVICE_RESPONSE_UNVERIFIED')
        result={'items':items}
        if 'history_cursor' in value:
            cursor=value['history_cursor']
            if type(cursor) is not str or not re.fullmatch(CURSOR['pattern'],cursor) or cursor==args.get('history_cursor'):
                raise WCEError('WECHAT_SERVICE_RESPONSE_UNVERIFIED')
            result['history_cursor']=cursor
        return result
    if action=='service_directory':
        result=[]
        seen=set()
        for row in rows:
            data=fields(row,{'agent_ref':str,'bound_to_worker':bool})
            ref=data['agent_ref']
            if not re.fullmatch(r'[a-f0-9]{64}',ref) or ref in seen or 'nickname' not in row:
                raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
            seen.add(ref)
            data['nickname']=None if row['nickname'] is None else fields(row,{'nickname':str})['nickname']
            result.append(data)
        return {'items':result}
    if action=='service_sessions':
        count=fields(value,{'total':int})
        if len(rows)!=count['total']:
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        return {**count,'items':[fields(row,{'createtime':int}) for row in rows]}
    if action in TEMPLATE_FIELDS:
        result={'items':[fields(row,TEMPLATE_FIELDS[action]) for row in rows]}
        if action in ('subscription_titles','subscription_keywords'):
            if action=='subscription_keywords' and 'total' in value and value['total'] is None:
                return result | {'total':None}
            total=fields(value,{'total':int})['total']
            if len(rows)>total or action=='subscription_titles' and len(rows)>args['limit']:
                raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
            result['total']=total
        return result
    if action=='blocked_template_records':
        cursor=args['largest_id']
        if len(rows)>args['limit'] or 'continue_after' not in value:
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        items=[]
        for row in rows:
            item=fields(row,{'id':int,'sent_at':int})
            if not cursor<item['id']<=2**53-1:
                raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
            cursor=item['id']
            items.append(item)
        next_cursor=value['continue_after']
        if (items and (type(next_cursor) is not int or next_cursor!=cursor)) or (not items and next_cursor is not None):
            raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
        return {'items':items,'continue_after':next_cursor}
    total = fields(value, {'total':int})['total']
    if len(rows) > min(total,100):
        raise WCEError('WECHAT_OPERATING_READ_UNVERIFIED')
    return {'total':total,'items':[fields(row,{'latest_time':int}) for row in rows]}
