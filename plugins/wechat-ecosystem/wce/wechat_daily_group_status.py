"""Read draft-creation and broadcast records without polling or changing the ledger."""
import re
from urllib.parse import urlencode

from wce import wechat_managed_write as writes
from wce.wechat_default_broadcast import account_path, current

ROUTE = '/operations/group-status'
CREATION_STATES = {'CREATED', 'UNKNOWN', 'ACCEPTED_UNVERIFIED', 'DRAFT_READBACK_DIFFERENT', 'NOT_SENT'}


def _key(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_:-]{1,128}', value) is not None


def creation_status(binding, linked, ref, key, request):
    if not _key(key):
        return {'state': 'UNVERIFIED'}
    http, record = request(binding, linked, '/drafts?' + urlencode({'request_key': key}))
    state = record.get('state')
    if (http != 200 or record.get('request_key') != key or state not in CREATION_STATES
            or record.get('draft_ref') not in (None, ref) or (state == 'CREATED' and record.get('draft_ref') != ref)):
        state = 'UNVERIFIED'
    return {'state': state, 'original_key_retained': True}


def _attempt(linked, job):
    if not isinstance(job, dict) or not _key(job.get('request_key')):
        return None
    # The endpoint has already authenticated this draft scope and selected
    # notify attempts only. Adapt its compact rows to the original projector.
    scope = {'appid':linked['appid'], 'generation':linked['generation'], 'mode':'notify'}
    if any(k in job and job[k]!=v for k,v in scope.items()):
        return None
    projected = writes._publication(linked, {'action':'publication_status','request_key':job['request_key']},
                                    200, {**job, **scope})
    if not projected.get('attempt_id'):
        return None
    projected.pop('request_key')
    count = job.get('article_count')
    if type(count) is int and 1 <= count <= 8:
        projected['article_count'] = count
    return projected


def _broadcast(linked, registration):
    if not isinstance(registration, dict) or registration.get('coverage') != 'SITE_DRAFT_NOTIFY_LEDGER_ONLY':
        return {'state': 'UNVERIFIED'}
    state = registration.get('state')
    attempts = registration.get('attempts')
    if state not in ('REGISTERED', 'NO_SITE_REGISTRATION', 'INCONCLUSIVE') or not isinstance(attempts, list):
        return {'state': 'UNVERIFIED'}
    rows, seen = [], set()
    for attempt in attempts:
        row = _attempt(linked,attempt)
        if not row or row['attempt_id'] in seen:
            return {'state':'UNVERIFIED'}
        seen.add(row['attempt_id'])
        rows.append(row)
    if (state == 'REGISTERED' and not rows) or (state == 'NO_SITE_REGISTRATION' and rows):
        return {'state':'UNVERIFIED'}
    count = registration.get('unlinked_receipts')
    if type(count) is not int or count < 0:
        return {'state':'UNVERIFIED'}
    if state=='NO_SITE_REGISTRATION' and count:
        state='INCONCLUSIVE'
    result = {'state':state,'attempts':rows,'unlinked_receipts':count}
    return result


def read(binding, linked, ref, *, create_key=None, request=None):
    request = request or writes._request
    push = bool(current(account_path(binding, linked), linked))
    result = {'push_enabled':push, 'creation':creation_status(binding,linked,ref,create_key,request),
              'broadcast':{'state':'UNVERIFIED'}}
    http, data = request(binding, linked, ROUTE + '?' + urlencode({'draft_ref':ref}))
    if (http != 200 or data.get('state') != 'OBSERVED' or data.get('draft_ref') != ref or
            type(data.get('generation')) is not int or data['generation'] != linked['generation']):
        return result
    return {**result,'broadcast':_broadcast(linked,data.get('registration'))}
