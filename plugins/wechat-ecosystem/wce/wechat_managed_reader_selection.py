"""Read one scan-authorized reader page and project its selected ordinal(s)."""
import re
from urllib.parse import urlencode

from .contracts import WCEError
from . import wechat_reader_queries as direct
from .wechat_operating_reads import fields

ROUTES={key:key.replace('_','-') for key in direct.ROUTES}


def specs(action):
    return direct.specs(action).values()


def query(args):
    name=args['action']
    values={}
    if name in direct.LISTS:
        if name=='tag_readers_page':
            values['tag_id']=args['tag_id']
        if 'continue_from_page' in args:
            values['continue_from_page']=args['continue_from_page']
    else:
        values['page_ref']=args['page_ref']
        if name=='reader_batch_info':
            indices=args['indices']
            if len(set(indices))!=len(indices):
                raise WCEError('INVALID_TOOL_ARGUMENTS')
            values['indices']=','.join(map(str,indices))
        else:
            values['index']=args['index']
    return '?'+urlencode(values) if values else ''


def page(name, value):
    out=fields(value,{'count':int,'next_page':str})
    count=out['count']
    if count>10000 or out['next_page'] not in ('AVAILABLE','END','UNVERIFIED'):
        raise WCEError('WECHAT_READER_RESPONSE_UNVERIFIED')
    if name!='tag_readers_page':
        out.update(fields(value,{'total':int}))
        if out['total']<count:
            raise WCEError('WECHAT_READER_RESPONSE_UNVERIFIED')
    if count:
        out.update(fields(value,{'page_ref':str,'first_index':int,'last_index':int}))
        if (not re.fullmatch(direct.PAGE['pattern'],out['page_ref'])
                or out['first_index']!=0 or out['last_index']!=count-1):
            raise WCEError('WECHAT_READER_RESPONSE_UNVERIFIED')
    elif out['next_page']!='END' or any(k in value for k in ('page_ref','first_index','last_index')):
        raise WCEError('WECHAT_READER_RESPONSE_UNVERIFIED')
    return out


def profile(row,index):
    out=fields(row,{'index':int,'subscribed':bool})
    if out['index']!=index:
        raise WCEError('WECHAT_READER_RESPONSE_UNVERIFIED')
    if out['subscribed']:
        if 'tag_ids' in row:
            out['tag_ids']=direct._tag_ids(row['tag_ids'])
        if 'subscribed_at' in row:
            out.update(fields(row,{'subscribed_at':int}))
    return out


def project(name,value,args):
    if name in direct.LISTS:
        return page(name,value)
    if name=='reader_tag_ids':
        result=fields(value,{'index':int})
        if result['index']!=args['index']:
            raise WCEError('WECHAT_READER_RESPONSE_UNVERIFIED')
        return result | {'tag_ids':direct._tag_ids(value.get('tag_ids'))}
    if name=='reader_info':
        return {'reader':profile(value.get('reader'),args['index'])}
    rows=value.get('readers')
    if type(rows) is not list or len(rows)!=len(args['indices']):
        raise WCEError('WECHAT_READER_RESPONSE_UNVERIFIED')
    return {'readers':[profile(row,index) for row,index in zip(rows,args['indices'])]}
