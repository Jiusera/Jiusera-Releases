"""Read the scanned account's existing invoice settings."""
from urllib.parse import urlencode

from .wechat_industry_reads import SETTINGS

ACTION = 'invoice_settings_read'
PERMISSIONS = {ACTION: (26,)}
CAPABILITIES = {ACTION: 'invoice_settings'}
FIELD_NAMES = {
    'user_field': {'show_title', 'show_phone', 'show_email', 'require_phone', 'require_email'},
    'biz_field': {'show_title', 'show_tax_no', 'show_addr', 'show_phone', 'show_bank_type', 'show_bank_no',
                  'require_tax_no', 'require_addr', 'require_phone', 'require_bank_type', 'require_bank_no'},
}


def specs(action, ref, key, confirm):
    return [action(ACTION, {'lookup': {'type': 'string', 'enum': list(SETTINGS)}})]


def execute(binding, linked, args, request, opener):
    lookup = args['lookup']
    route = '/operations/invoice-settings?' + urlencode({'lookup': lookup})
    http, value = request(binding, linked, route, opener=opener)
    unavailable = {'state': 'WECHAT_READ_UNAVAILABLE'}
    if http != 200:
        return {'state': {400: 'INVALID_TOOL_ARGUMENTS', 401: 'WORKSPACE_AUTH_REQUIRED',
                403: 'WORKSPACE_ACCESS_DENIED', 404: 'OPERATOR_UNAVAILABLE',
                409: 'GRANT_CHANGED', 429: 'RATE_LIMITED'}.get(http, unavailable['state'])}
    if value.get('state') == 'WECHAT_REJECTED' and type(value.get('errcode')) is int and value['errcode']:
        return {'state': 'WECHAT_REJECTED', 'errcode': value['errcode']}
    if (value.get('state') != 'OBSERVED' or value.get('lookup') != lookup
            or type(value.get('fetched_at')) is not int or value['fetched_at'] < 0):
        return unavailable
    result = {'state': 'OBSERVED', 'lookup': lookup, 'fetched_at': value['fetched_at']}
    if lookup == 'get_auth_field':
        fields = value.get('fields')
        if not isinstance(fields, dict) or fields.keys() - FIELD_NAMES.keys():
            return unavailable
        if any(not isinstance(group, dict) or group.keys() - FIELD_NAMES[name]
               or any(type(bit) is not bool for bit in group.values()) for name, group in fields.items()):
            return unavailable
        return {**result, 'fields': fields}
    if lookup == 'get_pay_mch':
        return {**result, 'linked': value['linked']} if type(value.get('linked')) is bool else unavailable
    contact = value.get('contact')
    if not isinstance(contact, dict):
        return unavailable
    out = {}
    if 'phone_configured' in contact:
        if type(contact['phone_configured']) is not bool:
            return unavailable
        out['phone_configured'] = contact['phone_configured']
    if 'invoice_timeout' in contact:
        timeout = contact['invoice_timeout']
        if type(timeout) is not int or not 0 <= timeout < 2**53:
            return unavailable
        out['invoice_timeout'] = timeout
    return {**result, 'contact': out}
