"""Fixed account-management reads for the scanned account."""
from ipaddress import ip_address, ip_network
import re
from urllib.parse import urlencode

ROUTES = {
    'api_server_addresses': 'api-server-addresses',
    'callback_server_addresses': 'callback-server-addresses',
    'publication_api_quota': 'publication-api-quota',
    'check_account_callback': 'callback-check',
    'request_error_details': 'request-error-detail',
}
ERROR_SOURCES = ('api-server-addresses', 'callback-server-addresses', 'publication-api-quota')
# The server accepts an active grant with any actual permission set.
PERMISSIONS = dict.fromkeys(ROUTES)
CAPABILITIES = {'check_account_callback':'callback_check'}


def specs(action, ref, key, confirm):
    return [action('api_server_addresses'), action('callback_server_addresses'),
            action('publication_api_quota', {}, {'operation':{'type':'string','const':'publish'}}),
            action('check_account_callback', {'confirm':confirm}),
            action('request_error_details', {'error_ref':ref})]


def _uint(value):
    return type(value) is int and 0 <= value < 2**53


def _network_rows(rows, *, ping):
    if not isinstance(rows, list) or len(rows) > 128:
        return None
    operator = 'from_operator' if ping else 'real_operator'
    result = []
    for row in rows:
        if not isinstance(row, dict):
            return None
        ip, carrier = row.get('ip'), row.get(operator)
        if not isinstance(ip, str) or '%' in ip or not isinstance(carrier, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,32}', carrier):
            return None
        try:
            ip_address(ip)
        except ValueError:
            return None
        item = {'ip':ip, operator:carrier}
        if ping:
            if row.get('package_loss') not in ('0%','100%'):
                return None
            item['package_loss'] = row['package_loss']
            if 'time' in row:
                if not isinstance(row['time'], str) or not re.fullmatch(r'[0-9]{1,9}(?:\.[0-9]{1,6})?\s?ms', row['time']):
                    return None
                item['time'] = row['time']
        result.append(item)
    return result


def execute(binding, linked, args, request, opener):
    action = args['action']
    path = '/operations/'+ROUTES[action]
    if action == 'check_account_callback':
        from .wechat_operator_tools import _capabilities
        flags = _capabilities(binding, linked, request, opener)
        if not (flags or {}).get('callback_check', {}).get('enabled'):
            return {'state':'OPERATOR_UNAVAILABLE'}
        http, value = request(binding, linked, path, method='POST', data=b'{"confirm":true}',
                              headers={'Content-Type':'application/json'}, opener=opener)
    else:
        if action == 'request_error_details':
            path += '?'+urlencode({'error_ref':args['error_ref']})
        http, value = request(binding, linked, path, opener=opener)
    unavailable = {'state':'WECHAT_READ_UNAVAILABLE'}
    if http != 200:
        return {'state':{400:'INVALID_TOOL_ARGUMENTS', 401:'WORKSPACE_AUTH_REQUIRED', 403:'WORKSPACE_ACCESS_DENIED',
                404:'DIAGNOSTIC_REFERENCE_NOT_VISIBLE' if action=='request_error_details' else 'OPERATOR_UNAVAILABLE',
                409:'GRANT_CHANGED', 410:'DIAGNOSTIC_REFERENCE_EXPIRED', 429:'RATE_LIMITED'}.get(http, unavailable['state'])}
    if value.get('state') == 'WECHAT_REJECTED' and type(value.get('errcode')) is int and value['errcode'] != 0:
        refused = {'state':'WECHAT_REJECTED','errcode':value['errcode']}
        ref, expiry = value.get('error_ref'), value.get('reference_expires_at')
        if ROUTES[action] in ERROR_SOURCES and isinstance(ref, str) and re.fullmatch(r'[a-f0-9]{48}', ref) and _uint(expiry):
            refused.update(error_ref=ref, reference_expires_at=expiry)
        return refused
    if value.get('state') != 'OBSERVED' or not _uint(value.get('fetched_at')):
        return unavailable
    out = {'state':'OBSERVED','fetched_at':value['fetched_at']}
    if action == 'request_error_details':
        code = value.get('original_errcode')
        if value.get('source_operation') not in ERROR_SOURCES or type(code) is not int or code == 0:
            return unavailable
        if not _uint(value.get('invoke_time')) or not _uint(value.get('cost_in_ms')):
            return unavailable
        return {**out, **{k:value[k] for k in ('source_operation','original_errcode','invoke_time','cost_in_ms')}}
    if action == 'check_account_callback':
        dns = _network_rows(value.get('dns'), ping=False)
        ping = _network_rows(value.get('ping'), ping=True)
        return unavailable if dns is None or ping is None else {**out, 'dns':dns, 'ping':ping}
    if action == 'publication_api_quota':
        if value.get('operation') != 'publish' or not all(_uint(value.get(k)) for k in ('daily_limit','used','remaining')):
            return unavailable
        if value['used'] + value['remaining'] > value['daily_limit']:
            return unavailable
        return {**out, **{k:value[k] for k in ('operation','daily_limit','used','remaining')}}
    addresses = value.get('ip_list')
    if not isinstance(addresses, list):
        return unavailable
    try:
        for address in addresses:
            if not isinstance(address, str) or '%' in address:
                return unavailable
            ip_network(address, strict=False)
    except ValueError:
        return unavailable
    return {**out, 'ip_list':addresses}
