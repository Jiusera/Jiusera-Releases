"""Selected account queries for invoice settings, fiscal orders and marketing codes."""
from dataclasses import replace

from .contracts import WCEError

SETTINGS_PATH = '/card/invoice/setbizattr'
SETTINGS = {'get_auth_field': 'auth_field', 'get_pay_mch': 'paymch_info',
            'get_contact': 'contact'}
PATHS = {'fiscal_order_authorization': '/card/invoice/getauthdata',
         'marketing_code_application': '/intp/marketcode/applycodequery',
         'marketing_code_activation': '/intp/marketcode/codeactivequery'}
NONTAX_PATHS = {'nontax_order': '/nontax/getorder',
                'nontax_order_list': '/nontax/getorderlist',
                'nontax_notice_fee': '/nontax/queryfee'}
PATHS.update(NONTAX_PATHS)
READS = set(PATHS) | {'invoice_settings_read'}
MAX_ID = 2**53 - 1


def specs(action):
    application = {'application_id': {'type': 'integer', 'minimum': 1, 'maximum': MAX_ID}}
    identifier = {'type': 'string', 'minLength': 1, 'maxLength': 128}
    notice = {name: identifier for name in ('region_code', 'department_code', 'payment_notice_no')}
    service_id = {'type': 'integer', 'minimum': 1, 'maximum': MAX_ID}
    return {
        'nontax_order': action('nontax_order', {'order_id': identifier}, {'service_id': service_id}),
        'nontax_order_list': action('nontax_order_list', notice),
        'nontax_notice_fee': action('nontax_notice_fee', {**notice, 'service_id': service_id},
                                    {'bank_id': identifier, 'payment_notice_type': {'type': 'integer', 'enum': [1, 2]}}),
        'invoice_settings_read': action('invoice_settings_read', {
            'lookup': {'type': 'string', 'enum': list(SETTINGS)}}),
        'fiscal_order_authorization': action('fiscal_order_authorization', {
            'order_id': {'type': 'string', 'minLength': 1, 'maxLength': 128},
            'issuer_appid': {'type': 'string', 'pattern': '^wx[a-zA-Z0-9]{16}$'}}),
        'marketing_code_application': action('marketing_code_application', application),
        'marketing_code_activation': action('marketing_code_activation', {
            **application, 'code_index': {'type': 'integer', 'minimum': 0, 'maximum': MAX_ID}}),
    }


def require(condition):
    if not condition:
        raise WCEError('WECHAT_INDUSTRY_READ_UNVERIFIED')


def safe_integer(value):
    return type(value) is int and 0 <= value <= MAX_ID


def settings_projection(value, lookup):
    setting = value.get(SETTINGS[lookup])
    require(type(setting) is dict)
    if lookup == 'get_auth_field':
        projection = {}
        for scope in ('user_field', 'biz_field'):
            if scope in setting:
                require(type(setting[scope]) is dict)
                switches = {}
                for key, flag in setting[scope].items():
                    if key.startswith(('show_', 'require_')):
                        require(type(flag) is int and flag in (0, 1))
                        switches[key] = bool(flag)
                projection[scope] = switches
        return {'fields': projection}
    if lookup == 'get_pay_mch':
        if not setting:
            return {'linked': False}
        require(all(isinstance(setting.get(key), str) and setting[key] for key in ('mchid', 's_pappid')))
        return {'linked': True}
    projection = {}
    if 'phone' in setting:
        require(type(setting['phone']) is str)
        projection['phone_configured'] = bool(setting['phone'])
    if 'time_out' in setting:
        require(safe_integer(setting['time_out']))
        projection['invoice_timeout'] = setting['time_out']
    return {'contact': projection}


def nontax_query(client, args, action):
    from .wechat_content_ops import _delivery_value, _observed, _post

    fields = {
        'nontax_order': ('order_id', 'service_id'),
        'nontax_order_list': ('region_code', 'department_code', 'payment_notice_no'),
        'nontax_notice_fee': ('region_code', 'department_code', 'payment_notice_no', 'service_id',
                              'bank_id', 'payment_notice_type'),
    }[action]
    appid = client.policy.data['appid']
    payload = {'appid': appid, **{key: args[key] for key in fields if key in args}}
    value = _delivery_value(_post(client, NONTAX_PATHS[action], payload), client)
    require(type(value.get('errcode')) is int)
    if value['errcode']:
        return _observed(value)
    if action == 'nontax_order':
        require(value.get('appid') == appid and value.get('order_id') == args['order_id']
                and safe_integer(value.get('status')))
        result = {'order_status': value['status']}
        if 'fee' in value:
            require(safe_integer(value['fee']) and safe_integer(value.get('fee_type')))
            result.update(fee_minor_units=value['fee'], fee_type=value['fee_type'])
        return _observed(value, **result)
    if action == 'nontax_order_list':
        ids = value.get('order_id_list')
        require(type(ids) is list and all(type(item) is str and 0 < len(item) <= 128 for item in ids))
        require(len(set(ids)) == len(ids))
        result = {'order_ids': ids}
        if 'paid_order_id' in value:
            paid = value['paid_order_id']
            require(type(paid) is str and (not paid or paid in ids))
            result['paid_order_id'] = paid or None
        return _observed(value, **result)
    require(all(value.get(key) == args[key] for key in ('region_code', 'department_code', 'payment_notice_no'))
            and safe_integer(value.get('fee')))
    return _observed(value, amount_fen=value['fee'])


def execute(client, args, action):
    from .wechat_content import _request
    from .wechat_content_ops import _delivery_value, _observed, _post

    if action in NONTAX_PATHS:
        return nontax_query(client, args, action)
    if action == 'invoice_settings_read':
        lookup = args['lookup']
        request = _request(SETTINGS_PATH, {}, client.secret)
        response = client.send(replace(request, path=request.path + '&action=' + lookup))
    elif action == 'fiscal_order_authorization':
        response = _post(client, PATHS[action], {'order_id': args['order_id'], 's_pappid': args['issuer_appid']})
    else:
        payload = {'application_id': args['application_id']}
        if action == 'marketing_code_activation':
            payload['code_index'] = args['code_index']
        response = _post(client, PATHS[action], payload)
    value = _delivery_value(response, client)
    require(type(value.get('errcode')) is int)
    if value['errcode']:
        return _observed(value)
    if action == 'invoice_settings_read':
        return _observed(value, **settings_projection(value, lookup))
    if action == 'fiscal_order_authorization':
        status = value.get('invoice_status')
        require(type(status) is str and 0 < len(status.strip()) <= 128)
        observed = {'invoice_status': status}
        if 'auth_time' in value:
            require(safe_integer(value['auth_time']))
            observed['auth_time'] = value['auth_time']
        return _observed(value, **observed)
    if 'application_id' in value:
        require(safe_integer(value['application_id']) and value['application_id'] == args['application_id'])
    if action == 'marketing_code_application':
        status = value.get('status')
        require(type(status) is str and 0 < len(status.strip()) <= 128)
        observed = {'application_status': status}
        if 'code_generate_list' in value:
            ranges = value['code_generate_list']
            require(type(ranges) is list)
            observed['code_ranges'] = []
            for row in ranges:
                require(type(row) is dict and safe_integer(row.get('code_start'))
                        and safe_integer(row.get('code_end')) and row['code_start'] <= row['code_end'])
                observed['code_ranges'].append({'start': row['code_start'], 'end': row['code_end']})
        return _observed(value, **observed)
    start, end = value.get('code_start'), value.get('code_end')
    require('application_id' in value and safe_integer(start) and safe_integer(end)
            and start <= args['code_index'] <= end)
    return _observed(value, application_id=args['application_id'], code_index=args['code_index'],
                     activation_range={'start': start, 'end': end})
