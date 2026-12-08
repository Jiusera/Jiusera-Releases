"""Account work calendar stored with ProjectStore, and exact Codex handoff receipts."""

from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import json
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .contracts import WCEError
from .own_connection_policy import locked
from .project_context import ID, OP, require, text
from .tools import schema
from .x_schedule import TASK_ID, THREAD_ID, config, slots

TOOL = 'own.x.calendar'
DEFAULT_ZONE = 'Asia/Shanghai'
STRING = {'type': 'string'}
INTEGER = {'type': 'integer', 'minimum': 0}
TARGET = {'connection_id': STRING, 'binding_revision': STRING}
WRITE = TARGET | {'operation_id': STRING, 'expected_revision': INTEGER}
ENTRY = {'entry_id': STRING}
RECURRENCE = schema({'mode': {'type': 'string', 'enum': ['once', 'daily', 'weekly']},
                     'weekdays': {'type': 'array', 'items': {'type': 'integer', 'minimum': 1}},
                     'times': {'type': 'array', 'items': STRING}, 'timezone': STRING, 'once_at': STRING})
LINK = {'host_id': STRING, 'project_id': STRING, 'thread_id': STRING, 'automation_id': STRING}
SHAPES = {
    'READ': TARGET | {'date': STRING},
    'SAVE': WRITE | ENTRY | {'title': STRING, 'work_type': {'type': 'string', 'enum': ['work', 'draft', 'publish']},
                             'summary': STRING, 'recurrence': RECURRENCE},
    'REMOVE': WRITE | ENTRY,
    'ZONE': WRITE | {'timezone': STRING},
    'MAP': WRITE | {'host_id': STRING, 'project_id': STRING, 'project_root': STRING},
    'PREPARE': WRITE | ENTRY | {'action': {'type': 'string', 'enum': ['apply', 'pause', 'observe']}},
    'DELIVERY': WRITE | ENTRY | {'request_id': STRING,
                                 'delivery': {'type': 'string', 'enum': ['DISPATCHING', 'ACK', 'NOT_SENT', 'UNKNOWN']}},
    'REPORT': WRITE | ENTRY | LINK | {'request_id': STRING, 'next_run_at': STRING,
               'outcome': {'type': 'string', 'enum': ['PARTIAL', 'ACTIVE', 'PAUSED', 'UNKNOWN', 'NO_CHANGE']}},
}
SPEC = {'oneOf': [schema({'operation': {'type': 'string', 'const': op}} | fields) for op, fields in SHAPES.items()]}


def descriptor():
    return {'name': TOOL, 'title': '读取和安排 X 账号工作日历', 'inputSchema': SPEC,
            'outputSchema': {'type': 'object'},
            'description': (
                'Read or edit one X account’s local work calendar. Start with READ and verify the exact account, '
                'binding revision and project. SAVE records user-chosen short subject and requirements, not private '
                'chat prompts or credentials. REMOVE only removes the entry from this calendar. MAP records the '
                'local Codex project ID only after the official project directory confirms the exact registered root '
                'and the user authorizes the mapping. An effective local configuration project ID is not a Codex ID. '
                'PREPARE records a stable intent for APPLY, PAUSE or OBSERVE. REPORT records only exact host '
                'readback for that intent: preserve partial thread/automation IDs, never infer success from ACK, '
                'missing visibility or a title. Do not create or modify native tasks without explicit user permission. '
                'Reuse exact IDs, verify account/project markers, timer rule, time zone and once semantics. '
                'After UNKNOWN only inspect the same request; NO_CHANGE requires proof of no native effect. '
                'When the official automation tool permits, Codex may use exact read-only metadata for an already '
                'identified, owner-verified task; do not scan a project or copy prompts. '
                'This plugin tool makes no X calls, creates no native tasks and reads no host files.'),
            'annotations': {'readOnlyHint': False, 'destructiveHint': False,
                            'idempotentHint': True, 'openWorldHint': False}}


def _zone(name):
    try:
        return ZoneInfo(name)
    except (ValueError, ZoneInfoNotFoundError):
        require(False, 'X_CALENDAR_TIMEZONE_INVALID')


def _key(cid):
    return json.dumps(['x', cid, 'work-calendar'], separators=(',', ':'))


def _project(store, state, cid):
    binding = state['bindings'].get(store.scope('x', cid), state['bindings'].get(store.scope('x', ''), {}))
    project = state['projects'].get(binding.get('project_id'))
    return ({key: project[key] for key in ('id', 'root', 'name')} if project else None)


def _empty(uid):
    return {'account_id': uid, 'timezone': DEFAULT_ZONE, 'route': None, 'entries': {}}


def _item(row, entry_id):
    require(isinstance(entry_id, str) and ID.fullmatch(entry_id), 'X_CALENDAR_ENTRY_INVALID')
    entry = row['entries'].get(entry_id)
    require(entry is not None, 'X_CALENDAR_ENTRY_NOT_FOUND')
    return entry


def _route(row, project):
    route = row['route']
    if route and project and (route['config_project_id'], route['project_root']) == (project['id'], project['root']):
        return route
    return None


def _host_id(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', value)


def _short(value, maximum, *, optional=False):
    text(value)
    value = value.strip()
    require((value or optional) and len(value) <= maximum and not re.search(r'[\x00-\x1f\x7f]', value),
            'X_CALENDAR_SUMMARY_INVALID')
    return value


def _day(value, fallback):
    try:
        day = date.fromisoformat(value) if value else fallback
        require(date.min < day < date.max and (not value or day.isoformat() == value), 'X_CALENDAR_DATE_INVALID')
    except ValueError:
        require(False, 'X_CALENDAR_DATE_INVALID')
    return day


def _occurrences(rule, day, display_zone):
    """Convert an entry's occurrences to the selected calendar day, also across zones."""
    own_zone = _zone(rule['timezone'])
    start = datetime.combine(day, datetime.min.time(), display_zone).astimezone(timezone.utc)
    end = datetime.combine(day + timedelta(days=1), datetime.min.time(), display_zone).astimezone(timezone.utc)
    local = start.astimezone(own_zone).date()
    last = (end - timedelta(microseconds=1)).astimezone(own_zone).date()
    while local <= last:
        if rule['mode'] == 'once':
            clock_values = [rule['once_at'][11:]] if rule['once_at'][:10] == local.isoformat() else []
        else:
            clock_values = rule['times'] if rule['mode'] == 'daily' or local.isoweekday() in rule['weekdays'] else []
        for clock_value in clock_values:
            wall = datetime.fromisoformat(local.isoformat() + 'T' + clock_value)
            aware = wall.replace(tzinfo=own_zone)
            utc = aware.astimezone(timezone.utc)
            # A missing or ambiguous local clock time cannot prove a native trigger.
            if (utc.astimezone(own_zone).replace(tzinfo=None) == wall and
                    aware.utcoffset() == wall.replace(tzinfo=own_zone, fold=1).utcoffset() and start <= utc < end):
                yield utc.timestamp(), utc.astimezone(display_zone).strftime('%H:%M')
        local += timedelta(days=1)


def _legacy(schedules, state, account, day, zone):
    saved = schedules.row(state, account['connection_id'])
    rule = saved['applied_config'] or saved['config']
    if not rule:
        return []
    rule = config(rule)
    observed = saved['observed'] or {}
    marker = account.get('removal_marker')
    verified = bool(marker and observed.get('binding_marker') == marker)
    tasks = {task['slot']: task for task in saved['tasks']} if verified else {}
    occurrences = []
    for slot in slots(rule):
        single = dict(rule, times=[slot]) if rule['mode'] != 'once' else rule
        known = tasks.get(slot)
        status = known['status'] if known and known.get('status') in ('ACTIVE', 'PAUSED') else 'LEGACY_UNCLAIMED'
        for stamp, clock in _occurrences(single, day, zone):
            occurrences.append({'entry_id': 'legacy:' + slot, 'time': clock, 'timestamp': stamp,
                                'status': status, 'title': '', 'work_type': 'publish', 'legacy': True})
    return occurrences


def _view(state, schedules, row, project, account, day, now):
    zone = _zone(row['timezone'])
    today = datetime.fromtimestamp(now, zone).date()
    day = _day(day, today)
    route = _route(row, project)
    entries, agenda = [], []
    for stored in row['entries'].values():
        if stored['removed']:
            continue
        entry = deepcopy(stored)
        link, pending = entry['link'], entry['pending']
        original = pending or link
        if original and (not route or (route['host_id'], route['project_id']) != (original['host_id'], original['project_id'])):
            status = 'SCOPE_CHANGED'
        elif pending:
            if pending['binding_revision'] != account['calendar_revision']:
                status = 'NEEDS_CHECK'
            else:
                status = 'NOT_SENT' if pending['delivery'] == 'NOT_SENT' else 'UNKNOWN' if pending['delivery'] == 'UNKNOWN' else 'PENDING'
        elif link and link['binding_revision'] != account['calendar_revision']:
            status = 'NEEDS_CHECK'
        elif link and link['plan_revision'] != entry['plan_revision']:
            status = 'CHANGED'
        else:
            status = link['outcome'] if link else 'PLANNED'
        entry['status'] = status
        entries.append(entry)
        for stamp, clock in _occurrences(entry['recurrence'], day, zone):
            agenda.append({'entry_id': entry['entry_id'], 'time': clock, 'timestamp': stamp,
                           'status': status, 'title': entry['title'], 'work_type': entry['work_type'], 'legacy': False})
    legacy_state = 'OBSERVED'
    try:
        agenda.extend(_legacy(schedules, state, account, day, zone))
    except (WCEError, KeyError, TypeError, ValueError, OSError):
        legacy_state = 'UNAVAILABLE'
    agenda.sort(key=lambda item: (item['timestamp'], item['entry_id']))
    return {'state': 'OBSERVED', 'revision': state['revision'], 'connection_id': account['connection_id'],
            'account_id': account['profile']['id'], 'binding_revision': account['calendar_revision'],
            'timezone': row['timezone'], 'date': day.isoformat(), 'today': today.isoformat(),
            'project': project, 'route': route, 'entries': entries, 'agenda': agenda, 'legacy_state': legacy_state}


def _ensure_exclusive(state, owner_key, entry_id, link, allow_shared):
    for key, row in state['bindings'].items():
        if key.endswith(',"schedule"]'):
            for task in row.get('tasks', []):
                require(not any(link[field] and link[field] == task.get(old_field)
                    for field,old_field in (('thread_id','thread_id'),('automation_id','id'))), 'X_CALENDAR_LEGACY_NATIVE_OWNER')
            continue
        if not key.endswith(',"work-calendar"]'):
            continue
        for item in row['entries'].values():
            if key == owner_key and item['entry_id'] == entry_id:
                continue
            other = item.get('link') or {}
            if other.get('host_id') != link['host_id']:
                continue
            same_task = link['automation_id'] and link['automation_id'] == other.get('automation_id')
            shared_thread = link['thread_id'] and link['thread_id'] == other.get('thread_id')
            accounted = (allow_shared and key == owner_key and link['project_id'] == other.get('project_id')
                         and link['automation_id'] and other.get('automation_id'))
            require(not same_task and (not shared_thread or accounted), 'X_CALENDAR_NATIVE_OWNER_MISMATCH')


def _apply(state, row, key, project, account, op, args, now):
    cid, binding = account['connection_id'], account['calendar_revision']
    route = _route(row, project)
    if op == 'ZONE':
        row['timezone'] = _zone(args['timezone']).key
        return {}
    if op == 'MAP':
        require(project and project['root'] == args['project_root'] and args['host_id'] == 'local'
                and _host_id(args['project_id']), 'X_CALENDAR_PROJECT_MISMATCH')
        proposed = {'host_id': 'local', 'project_id': args['project_id'], 'config_project_id': project['id'],
                    'project_root': project['root']}
        for other in state['bindings'].values():
            if isinstance(other, dict) and (known := other.get('route')) and 'entries' in other:
                if known['host_id'] == 'local' and (known['project_root'] == project['root'] or known['project_id'] == args['project_id']):
                    require(known == proposed, 'X_CALENDAR_PROJECT_MISMATCH')
        row['route'] = proposed
        return {'route': proposed}

    entry_id = args['entry_id']
    require(ID.fullmatch(entry_id), 'X_CALENDAR_ENTRY_INVALID')
    if op == 'SAVE':
        rule = config(args['recurrence'])
        require(len(slots(rule)) == 1, 'X_CALENDAR_ONE_SLOT_REQUIRED')
        plan = {'title': _short(args['title'], 120), 'summary': _short(args['summary'], 600, optional=True),
                'work_type': args['work_type'], 'recurrence': rule}
        entry = row['entries'].setdefault(entry_id, {'entry_id': entry_id, 'plan_revision': 0, 'removed': False,
                                                  'pending': None, 'link': None, 'last_request_id': ''})
        require(not entry['pending'], 'X_CALENDAR_ORIGINAL_PENDING')
        if any(entry.get(k) != value for k, value in plan.items()):
            entry.update(plan)
            entry['plan_revision'] += 1
        entry['removed'] = False
        return {'entry_id':entry_id}

    entry = _item(row, entry_id)
    link = entry['link']
    if op == 'REMOVE':
        require(not entry['pending'], 'X_CALENDAR_ORIGINAL_PENDING')
        entry['removed'] = True
        return {'entry_id': entry_id, 'native_task_changed': False}
    require(route and (not link or all(route[k] == link[k] for k in ('host_id', 'project_id'))),
            'X_CALENDAR_PROJECT_MISMATCH')
    if op == 'PREPARE':
        require(not entry['removed'] and not entry['pending'], 'X_CALENDAR_ORIGINAL_PENDING')
        require(args['action'] != 'pause' or (link and link['automation_id']), 'X_CALENDAR_NATIVE_UNKNOWN')
        pending = {'id': args['operation_id'], 'action': args['action'], 'host_id': route['host_id'],
                   'project_id': route['project_id'], 'binding_revision': binding,
                   'plan_revision': entry['plan_revision'], 'delivery': 'NOT_SENT', 'created_at': now}
        entry['pending'] = pending
        return {'entry_id': entry_id, 'request_id': pending['id']}
    pending = entry['pending']
    require(pending and pending['id'] == args['request_id'] and pending['binding_revision'] == binding
            and (pending['host_id'], pending['project_id']) == (route['host_id'], route['project_id']),
            'X_CALENDAR_REQUEST_MISMATCH')
    if op == 'DELIVERY':
        delivery = args['delivery']
        require(pending['delivery'] == ('NOT_SENT' if delivery == 'DISPATCHING' else 'DISPATCHING'),
                'X_CALENDAR_ORIGINAL_PENDING')
        pending['delivery'] = delivery
        return {'entry_id': entry_id, 'request_id': pending['id'], 'delivery': delivery}

    outcome = args['outcome']
    require((args['host_id'], args['project_id']) == (route['host_id'], route['project_id']), 'X_CALENDAR_PROJECT_MISMATCH')
    thread, task = args['thread_id'], args['automation_id']
    require((not thread or THREAD_ID.fullmatch(thread)) and (not task or thread and TASK_ID.fullmatch(task)),
            'X_CALENDAR_NATIVE_UNKNOWN')
    for field in ('thread_id', 'automation_id'):
        require(not link or not link[field] or args[field] == link[field], 'X_CALENDAR_NATIVE_OWNER_MISMATCH')
    require(not args['next_run_at'] or outcome == 'ACTIVE', 'X_CALENDAR_TIME_INVALID')
    if args['next_run_at']:
        try:
            require(datetime.fromisoformat(args['next_run_at']).tzinfo is not None, 'X_CALENDAR_TIME_INVALID')
        except ValueError:
            require(False, 'X_CALENDAR_TIME_INVALID')
    if outcome in ('ACTIVE', 'PAUSED'):
        require(thread and task and (pending['action'] != 'pause' or outcome == 'PAUSED'), 'X_CALENDAR_NATIVE_UNKNOWN')
    if outcome == 'NO_CHANGE':
        require((bool(link) and (thread, task) == (link['thread_id'], link['automation_id']))
                or (not link and not thread and not task), 'X_CALENDAR_NATIVE_UNKNOWN')
    elif thread:
        observed = {field: args[field] for field in LINK}
        allow_shared = pending['action'] == 'observe' or bool(link and link['automation_id'])
        _ensure_exclusive(state, key, entry_id, observed, allow_shared)
        entry['link'] = observed | {'outcome': outcome, 'observed_at': now, 'binding_revision': binding,
                                    'plan_revision': pending['plan_revision'], 'next_run_at': args['next_run_at']}
    if outcome in ('ACTIVE', 'PAUSED', 'NO_CHANGE'):
        entry['pending'] = None
        entry['last_request_id'] = pending['id']
    else:
        pending['delivery'] = 'UNKNOWN'
    return {'entry_id': entry_id, 'request_id': pending['id'], 'observation': outcome}


def call(platform, store, schedules, args):
    op, cid, revision = (args[name] for name in ('operation', 'connection_id', 'binding_revision'))
    require(re.fullmatch(r'x-[0-9]+', cid) and re.fullmatch(r'[a-f0-9]{64}', revision), 'X_CALENDAR_ACCOUNT_MISMATCH')
    now = platform.clock()
    key = _key(cid)

    def target():
        return platform._connection(cid, local=True, binding_revision=revision) | {'calendar_revision': revision}

    if op == 'READ':
        account = target()
        state = store._load()
        uid = account['profile']['id']
        row = state['bindings'].get(key, _empty(uid))
        require(row['account_id'] == uid, 'X_CALENDAR_ACCOUNT_MISMATCH')
        view = _view(state, schedules, row, _project(store, state, cid), account, args['date'], now)
        target()
        return view

    def mutate(state):
        account = target()
        uid = account['profile']['id']
        row = state['bindings'].setdefault(key, _empty(uid))
        require(row['account_id'] == uid, 'X_CALENDAR_ACCOUNT_MISMATCH')
        result = _apply(state, row, key, _project(store, state, cid), account, op, args, now)
        return {'connection_id': cid, 'binding_revision': revision, **result}

    with locked(platform.root / 'connection.lock'):
        target()
        require(OP.fullmatch(args['operation_id']), 'PROJECT_INVALID_REQUEST')
        return store._change(args['operation_id'], {'x_work_calendar': args},
                             args['expected_revision'], mutate)
