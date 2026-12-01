"""Apply for a scanned service account's codes and read its original encrypted batch."""
import base64
import binascii
import re
from urllib.parse import urlencode

from .contracts import WCEError
from .service import canonical

APPLY = 'apply_marketing_codes'
QUERY = 'marketing_code_application'
PACKAGE = 'download_marketing_code_package'
ACTIVATION = 'marketing_code_activation'
CAPABILITIES = dict.fromkeys((APPLY, QUERY, PACKAGE, ACTIVATION), 'marketing_code')
PERMISSIONS = dict.fromkeys(CAPABILITIES, (46,))
APPLICATION_PATH = '/operations/marketing-code-application'
PACKAGE_PATH = '/operations/marketing-code-package'


def specs(action, ref, key, confirm):
    index = {'type':'integer','minimum':0,'maximum':2**53-1}
    return [
        action(APPLY, {'request_key':key, 'confirm':confirm,
                       'code_count':{'type':'integer','minimum':10000,'maximum':20000000,'multipleOf':10000}}),
        action(QUERY, {'request_key':key}),
        action(PACKAGE, {'request_key':key, 'confirm':confirm, 'code_start':index, 'code_end':index}),
        action(ACTIVATION, {'request_key':key, 'code_index':index}),
    ]


def _range(value):
    if not isinstance(value, dict):
        return None
    start, end = value.get('start'), value.get('end')
    if type(start) is not int or type(end) is not int or not 0 <= start <= end < 2**53:
        return None
    return {'start':start, 'end':end}


def execute(binding, linked, args, request, opener):
    from .wechat_operator_tools import _capabilities
    action, key = args['action'], args['request_key']
    out = {'request_key':key}
    if action == APPLY and args['code_count'] % 10000:
        raise WCEError('INVALID_TOOL_ARGUMENTS')
    if action == PACKAGE and args['code_start'] > args['code_end']:
        raise WCEError('INVALID_TOOL_ARGUMENTS')
    if action == QUERY:
        http, value = request(binding, linked, APPLICATION_PATH+'?'+urlencode(out), opener=opener)
    elif action == ACTIVATION:
        query = urlencode({**out,'code_index':args['code_index']})
        http, value = request(binding, linked, '/operations/marketing-code-activation?'+query, opener=opener)
    else:
        flags = _capabilities(binding, linked, request, opener)
        if not (flags or {}).get('marketing_code', {}).get('enabled'):
            return {**out,'state':'OPERATOR_UNAVAILABLE'}
        fields = {k:v for k,v in args.items() if k not in ('action','connection_id')}
        http, value = request(binding, linked, APPLICATION_PATH if action == APPLY else PACKAGE_PATH,
                              method='POST', headers={'Content-Type':'application/json'},
                              data=canonical(fields).encode(), opener=opener)
    unavailable = 'RESULT_UNKNOWN' if action == APPLY else 'WECHAT_READ_UNAVAILABLE'
    if http != 200:
        return {**out,'state':{400:'INVALID_TOOL_ARGUMENTS',401:'WORKSPACE_AUTH_REQUIRED',403:'WORKSPACE_ACCESS_DENIED',
                404:'REQUEST_RECORD_NOT_VISIBLE',409:'OPERATION_CONFLICT',413:'PACKAGE_TOO_LARGE',
                429:'RATE_LIMITED'}.get(http,unavailable)}
    if value.get('request_key') != key:
        return {**out,'state':unavailable}
    count = value.get('code_count')
    if 'code_count' in value:
        if type(count) is not int or not 10000 <= count <= 20000000 or count % 10000:
            return {**out,'state':unavailable}
        if action == APPLY and count != args['code_count']:
            return {**out,'state':unavailable}
        out['code_count'] = count
    state = value.get('state')
    if state == 'WECHAT_REJECTED' and type(value.get('errcode')) is int and value['errcode']:
        return {**out,'state':state,'errcode':value['errcode']}
    if state in ('ACCEPTED','UNKNOWN') and action in (APPLY,QUERY):
        if action == QUERY and 'query_errcode' in value:
            if type(value['query_errcode']) is not int or not value['query_errcode']:
                return {**out,'state':unavailable}
            out['query_errcode'] = value['query_errcode']
        return {**out,'state':state}
    if action == QUERY and state == 'OBSERVED':
        status, ranges = value.get('application_status'), value.get('code_ranges')
        if not isinstance(status,str) or not re.fullmatch(r'[A-Z0-9_]{1,64}',status) or not isinstance(ranges,list):
            return {**out,'state':unavailable}
        projected = [_range(item) for item in ranges]
        if any(item is None for item in projected):
            return {**out,'state':unavailable}
        stamp = value.get('fetched_at')
        if type(stamp) is not int or stamp < 0:
            return {**out,'state':unavailable}
        return {**out,'state':state,'application_status':status,'code_ranges':projected,'fetched_at':stamp}
    if action == ACTIVATION and state == 'OBSERVED':
        idx, rng = value.get('code_index'), _range(value.get('activation_range'))
        if type(idx) is not int or idx != args['code_index'] or rng is None or not rng['start'] <= idx <= rng['end']:
            return {**out,'state':unavailable}
        if 'target_appid' in value:
            app = value['target_appid']
            if not isinstance(app,str) or not re.fullmatch(r'wx[a-zA-Z0-9]{16}',app):
                return {**out,'state':unavailable}
            out['target_appid'] = app
        if 'target_version' in value:
            version = value['target_version']
            if type(version) is not int or version not in (0,1,2):
                return {**out,'state':unavailable}
            out['target_version'] = version
        return {**out,'state':state,'code_index':idx,'activation_range':rng}
    if action == PACKAGE and state == 'ENCRYPTED_PACKAGE':
        rng, encoded = _range(value.get('range')), value.get('buffer_base64')
        if (rng != {'start':args['code_start'],'end':args['code_end']}
                or not isinstance(encoded,str) or not 0 < len(encoded) <= 8*1024*1024):
            return {**out,'state':unavailable}
        try:
            encrypted = base64.b64decode(encoded,validate=True)
            if not encrypted or base64.b64encode(encrypted).decode('ascii') != encoded:
                return {**out,'state':unavailable}
        except (ValueError,binascii.Error):
            return {**out,'state':unavailable}
        return {**out,'state':state,'range':rng,'buffer_base64':encoded}
    return {**out,'state':unavailable}
