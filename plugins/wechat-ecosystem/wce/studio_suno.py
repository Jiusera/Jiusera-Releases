"""Studio creation from an analyzed track and splitting an existing Suno mix."""
from contextlib import contextmanager
from copy import deepcopy
from threading import Lock, Thread
from urllib.parse import urlsplit

from . import studio_production as music, studio_track_import as track_import
from .contracts import WCEError
from .own_connection_policy import atomic_write, locked
from .prepared_contracts import strict_validate
from .studio_projects import digest, read_json, require, valid_id
from .suno_panel import HANDLE, STUDIO_SUNO, UUID, codex_client, profile
from .tools import schema

REFERENCE = ('project', 'song', 'version', 'asset')
ACTIONS = {name: (*REFERENCE, *extras) for name, extras in {
    'suno_draft': (), 'suno_save': ('draft_id', 'revision', 'form'),
    'suno_account': ('draft_id',), 'suno_generate': ('draft_id', 'revision', 'account', 'confirm'),
    'suno_refresh': ('draft_id',), 'suno_free_files': ('draft_id',),
    'suno_select': ('draft_id', 'clip'),
    'suno_split': ('draft_id', 'clip', 'mode', 'confirm'),
    'suno_split_refresh': ('draft_id', 'clip', 'mode'),
    'suno_split_files': ('draft_id', 'clip', 'mode'),
    'suno_local_mix': ('draft_id', 'clip', 'import_id', 'name', 'size'),
    'suno_split_local_file': ('draft_id', 'clip', 'mode', 'group', 'stem_clip', 'take', 'import_id', 'name', 'size'),
}.items()}
ARCHIVED = {
    'suno_archived_state': 'suno_draft',
    'suno_archived_split': 'suno_split',
    'suno_archived_split_refresh': 'suno_split_refresh',
    'suno_archived_split_files': 'suno_split_files',
    'suno_archived_split_local_file': 'suno_split_local_file',
}
ACTIONS.update({action: (*REFERENCE[:3], *ACTIONS[original][len(REFERENCE):])
                for action, original in ARCHIVED.items()})
FIELDS = {'draft_id': music.ID, 'form': {'type': 'object', 'additionalProperties': True},
          'account': music.DOWNLOAD['account'], 'confirm': music.BOOL, 'clip': music.DOWNLOAD['clip'],
          'mode': music.SPLIT['mode'], 'group': music.ID, 'stem_clip': music.DOWNLOAD['clip'], 'take': music.STEM['properties']['take']}
EDITABLE = music.STUDIO_SUNO_PROPOSAL
FORM = schema({'title': music.TITLE | {'minLength': 0}, 'lyrics': music.TEXT, 'brief': music.TEXT, **EDITABLE})
PROPOSAL = schema(EDITABLE)
STATE_MAP = {'queued': 'pending', 'pending': 'pending', 'processing': 'pending',
             'streaming': 'streaming', 'complete': 'complete', 'error': 'error'}


def official_client():
    return codex_client(STUDIO_SUNO)


def receipt_code(problem):
    # Known local/provider classifications only. RPC bodies and URL credentials never enter the draft.
    code = getattr(problem, 'code', '')
    return code if isinstance(code, str) and code.startswith(('SUNO_', 'music_')) and code.isascii() else 'SUNO_STUDIO_UNAVAILABLE'


def clip_id(value):
    return isinstance(value, str) and UUID.fullmatch(value) is not None


def provider_link(value, original):
    if not isinstance(value, str) or len(value) > 240:
        return None
    try:
        url = urlsplit(value)
    except ValueError:
        return None
    if (url.scheme, url.netloc, url.path, url.query, url.fragment) == ('https', 'suno.com', '/song/'+original, '', ''):
        return value
    return None


class StudioSuno:
    def __init__(self, studio, client=official_client):
        self.studio = studio
        self.production = studio.production
        self.client = client
        self.guard = Lock()
        self.running = {}

    def reference(self, args):
        key = tuple(args[field] for field in REFERENCE[:3])
        root, folder, _, version = self.studio.bound(key)
        track = next((track for track in version['tracks']
                      if track['id'] == args['asset'] and track.get('file')), None)
        require(track is not None, 'music_reference_track_missing', 404)
        status = self.studio.track_analysis.request('track_analysis_status', root, folder, key, track)
        require(status['state'] == 'ready', 'music_reference_analysis_required', 409)
        analysis = status['analysis']
        identifier = 'reference-' + digest([*key, track['id'], track['sha256'], status['model'], analysis])[:36]
        if 'draft_id' in args:
            require(args['draft_id'] == identifier, 'music_reference_draft_changed', 409)
        file = folder / ('suno-' + identifier + '.json')
        initial = {'id': identifier, 'reference': {field: args[field] for field in REFERENCE},
                   'form': {'title': '', 'lyrics': '', 'brief': '', 'style': analysis['style'],
                            'arrangement': analysis['arrangement'], 'singing_lyrics': '', 'negative_style': '', 'settings': {}},
                   'revision': 0, 'reviewed': False, 'state': 'draft', 'clips': {}, 'splits': {}}
        return file, initial, analysis

    def archived_reference(self, args):
        project, song, version = key = tuple(args[field] for field in REFERENCE[:3])
        _, folder, product_song, take = self.studio.bound(key)
        require(take.get('provider') == 'suno' and not take.get('sourceVersion'),
                'music_suno_source_required', 422)
        owned = self.production.suno_source(music.ledger(folder), *key)
        require(owned is not None, 'music_suno_source_required', 422)
        request, source = owned
        clip = source['id']
        require(clip_id(clip) and clip == take.get('providerClip') and source.get('track'),
                'music_suno_source_required', 422)
        require(isinstance(request.get('account'), str) and HANDLE.fullmatch(request['account']),
                'music_suno_original_account_missing', 409)
        identifier = 'archived-' + digest([*key, request['request'], clip])[:36]
        if 'draft_id' in args:
            require(args['draft_id'] == identifier, 'music_suno_take_changed', 409)
        initial = {'id': identifier, 'reference': dict(zip(REFERENCE[:3], key)), 'archived': True,
                   'request': request['request'], 'account': request['account'], 'song': song,
                   'form': {'title': product_song['name'], 'settings': {}}, 'revision': 0, 'state': 'submitted',
                   'selected': clip, 'splits': {}, 'clips': {clip: {'id': clip, 'state': 'complete',
                       'position': source['position'], 'version': version, 'version_id': version, 'download': 'ready'}}}
        return folder / ('suno-' + identifier + '.json'), initial

    @staticmethod
    def load(path, initial):
        row = read_json(path) or deepcopy(initial)
        if not row['clips']:
            return row
        versions = {clip['version_id']: clip['id'] for clip in row['clips'].values() if clip.get('version_id')}
        for original in music.ledger(path.parent)['splits'].values():
            clip = versions.get(original['version'])
            if not clip or original['song'] != row['song'] or original['project'] != row['reference']['project']:
                continue
            if not original.get('group') and original['state'] != 'submit_unknown':
                continue
            modes = row['splits'].setdefault(clip, {})
            split = modes.setdefault(original['mode'], {})
            latest = music.ProductionLibrary.split_status(original)
            if latest.get('group'):
                previous = {(stem['clip'], stem['take']): stem for stem in split.get('stems', ())}
                stems = [previous.get((stem['clip'], stem['take']), {}) | stem for stem in latest['stems']]
                split.update(group=latest['group'], state=latest['state'], stems=stems, versions=latest['versions'])
            else:
                split.update(state=latest['state'])
        return row

    @staticmethod
    def save(path, row):
        atomic_write(path, row, maximum=320 * 1024)

    def view(self, path, initial):
        row = self.load(path, initial)
        with self.guard:
            activity = self.running.get(path)
        result = deepcopy(row)
        result['activity'] = activity
        return result

    def review(self, args):
        path, initial, analysis = self.reference(args)
        if args['action'] == 'studio_suno_review':
            require(path.is_file(), 'music_reference_draft_missing', 404)
            row = self.view(path, initial)
            return {field: row[field] for field in ('id', 'reference', 'form', 'revision', 'state')} | {'analysis': analysis}
        strict_validate(args['proposal'], PROPOSAL)
        with locked(path.with_suffix('.lock')):
            current = self.load(path, initial)
            require(current['state'] == 'draft' and current['revision'] == args['revision'] and path.is_file(),
                    'music_reference_draft_changed', 409)
            current['form'] |= args['proposal']
            current.update(revision=current['revision'] + 1, reviewed=True, reason='')
            self.save(path, current)
        return self.view(path, initial)

    def dispatch(self, args):
        action = args['action']
        if action in ARCHIVED:
            path, initial = self.archived_reference(args)
            action = ARCHIVED[action]
            args = args | {'action': action}
        else:
            path, initial, _ = self.reference(args)
        if action == 'suno_draft':
            return self.view(path, initial)
        require(initial.get('archived') or path.is_file() or action == 'suno_save',
                'music_reference_draft_missing', 404)
        if action in ('suno_save', 'suno_select'):
            with locked(path.with_suffix('.lock'), nonblocking=True):
                row = self.load(path, initial)
                if action == 'suno_save':
                    strict_validate(args['form'], FORM)
                    require(row['state'] == 'draft' and row['revision'] == args['revision'],
                            'music_reference_draft_changed', 409)
                    if row['form'] != args['form'] or not path.is_file():
                        row.update(form=args['form'], revision=row['revision'] + 1, reviewed=False, reason='')
                        self.save(path, row)
                else:
                    self.completed(row, args['clip'])
                    row['selected'] = args['clip']
                    self.save(path, row)
            return self.view(path, initial)

        if action in ('suno_local_mix', 'suno_split_local_file'):
            with locked(path.with_suffix('.lock'), nonblocking=True):
                row = self.load(path, initial)
                self.validate_action(row, args)
                staged = self.import_local(row, args)
                self.save(path, row)
                if staged:
                    for file in staged:
                        file.unlink(missing_ok=True)
            return self.view(path, initial)

        row = self.view(path, initial)
        self.validate_action(row, args)
        if self.already_requested(row, args):
            return row
        with self.guard:
            if path not in self.running:
                self.running[path] = action
                Thread(target=self.run, args=(path, initial, args), daemon=True, name='studio-suno-round').start()
        return self.view(path, initial)

    @staticmethod
    def completed(row, clip):
        value = row['clips'].get(clip)
        require(value is not None and value['state'] == 'complete', 'music_clip_not_complete', 409)
        return value

    def validate_action(self, row, args):
        action = args['action']
        if action == 'suno_generate':
            require(args['confirm'] is True and row['revision'] == args['revision'] and
                    row.get('account') == args['account'] and HANDLE.fullmatch(args['account']),
                    'music_suno_confirmation_required', 409)
            if row['state'] == 'draft':
                require(all(row['form'][name].strip() for name in ('title','lyrics','style','singing_lyrics')),
                        'music_suno_form_incomplete')
        if action in ('suno_refresh', 'suno_free_files'):
            require(row['state'] == 'submitted', 'music_suno_request_unconfirmed', 409)
        if action.startswith('suno_split'):
            require(row.get('selected') == args['clip'] and args['mode'] in ('two', 'twelve'),
                    'music_suno_take_changed', 409)
            self.completed(row, args['clip'])
            if action == 'suno_split':
                require(args['confirm'] is True, 'music_suno_stem_confirmation_required', 409)
            else:
                group = row['splits'].get(args['clip'], {}).get(args['mode'], {})
                require(group.get('group'), 'music_stem_group_unknown', 404)
                if action == 'suno_split_local_file':
                    require(args['group'] == group['group'], 'music_stem_group_unknown', 409)
                    stem = next((item for item in group.get('stems', ())
                                 if (item['clip'], item['take']) == (args['stem_clip'], args['take'])), None)
                    require(stem and stem['state'] == 'complete', 'music_clip_not_complete', 409)
        if action == 'suno_local_mix':
            self.completed(row, args['clip'])

    @staticmethod
    def already_requested(row, args):
        action = args['action']
        if action == 'suno_generate':
            return row['state'] != 'draft'
        if action == 'suno_split':
            split = row['splits'].get(args['clip'], {}).get(args['mode'], {})
            return bool(split.get('group') or split.get('state') == 'submit_unknown')
        return False

    def import_local(self, row, args):
        project = args['project']
        source = self.completed(row, args['clip'])
        split = None
        if args['action'] == 'suno_split_local_file':
            split = row['splits'][source['id']][args['mode']]
            item = next(stem for stem in split['stems']
                        if (stem['clip'], stem['take']) == (args['stem_clip'], args['take']))
            scope = {'song': row['song'], 'version': source['version_id'], 'mode': args['mode'],
                     'group': split['group'], 'take': item['take']}
        else:
            item = source
            scope = {'request': row['request']}
        if item.get('attempt') or item.get('version'):
            return
        clip = item.get('clip', source['id'])
        root, folder, _, _ = self.studio.bound(tuple(args[key] for key in REFERENCE[:3]))
        upload_id, name, size, suffix = track_import.file_input(args)
        attempt = digest(['studio-suno-local', project, row['request'], source['id'], scope, clip, upload_id])[:32]
        registered = next(item for item in self.studio.registered() if item['id'] == project)
        with locked(folder / 'state.lock'):
            staged, metadata, identity = track_import.stage(folder, upload_id, name, size, suffix)
            track_import.ingest_staged(self.production.audio, root, staged, metadata, identity, attempt, project,
                                       clip=clip)
        # Reuse the normal receipt ownership and catalog checks without contacting Suno.
        result = self.production.download(registered, {'action': 'suno_download', **scope, 'project': project,
            'clip': clip, 'account': row['account']}, local_attempt=attempt)
        item.update(download='ready', download_reason='')
        if split is None:
            item['version'] = result['archived']['version']
        else:
            item['attempt'] = result['attempt']
            split['versions'] = result['archived']['versions']
        row['reason'] = ''
        return staged, metadata

    @contextmanager
    def bound_tool(self, account):
        with self.client() as tool:
            require(account and profile(tool)['handle'] == account, 'SUNO_CODEX_ACCOUNT_CHANGED', 409)
            yield tool

    def run(self, path, initial, args):
        action = args['action']
        try:
            with locked(path.with_suffix('.lock'), nonblocking=True):
                row = self.load(path, initial)
                self.validate_action(row, args)
                if self.already_requested(row, args):
                    return
                def save():
                    self.save(path, row)
                try:
                    row['reason'] = ''
                    if action == 'suno_account':
                        with self.client() as tool:
                            account = profile(tool)['handle']
                        if row['state'] == 'draft':
                            row['account'] = account
                        else:
                            require(row.get('account') == account, 'SUNO_CODEX_ACCOUNT_CHANGED', 409)
                    elif action == 'suno_generate':
                        self.generate(row, save)
                    elif action == 'suno_refresh':
                        self.refresh(row, save)
                    elif action == 'suno_free_files':
                        self.free_files(row, save)
                    else:
                        self.stems(row, args, save)
                except (WCEError, OSError, ValueError, TypeError, KeyError) as problem:
                    row['reason'] = receipt_code(problem)
                save()
        except (WCEError, OSError):
            pass
        finally:
            with self.guard:
                self.running.pop(path, None)

    def generate(self, row, save):
        project, account = row['reference']['project'], row['account']
        form = row['form']
        with self.bound_tool(account) as tool:
            prepare = self.production.dispatch({'action': 'prepare', 'project': project, 'request': row['id'],
                'provider': 'suno', 'account': account, 'title': form['title'], 'lyrics': form['lyrics'],
                'style': form['style'], 'singing_lyrics': form['singing_lyrics'], 'negative_style': form['negative_style'],
                'suno_settings': form['settings']})
            row.update(state='submit_unknown', request=prepare['request'], song=prepare['song'])
            save()
            wire = {'idempotency_key': prepare['idempotencyKey'], 'title': prepare['title'],
                    'style': prepare['style'], 'lyrics': prepare['singing_lyrics'], **prepare['suno_settings']}
            if prepare['negative_style'].strip():
                wire['negative_style'] = prepare['negative_style']
            response = tool('audio-create', wire)
            identifiers = response.get('clip_ids')
            if identifiers is None and clip_id(response.get('id')):
                identifiers = [response['id']]
            require(isinstance(identifiers, list) and 1 <= len(identifiers) <= 2
                    and all(clip_id(item) for item in identifiers) and len(set(identifiers)) == len(identifiers),
                    'SUNO_CREATE_RECEIPT_INVALID', 422)
            # Save the provider IDs before touching the secondary music ledger. Recovery never needs POST.
            row.update(state='submitted', clips={item: {'id': item, 'position': index, 'state': 'pending',
                'version_id': music.take_id(row['request'], item)} for index, item in enumerate(identifiers, 1)})
            save()
            self.record_clips(row)

    def record_clips(self, row):
        records = [{field: item[field] for field in ('id', 'state', 'download') if field in item}
                   for item in sorted(row['clips'].values(), key=lambda value: value['position'])]
        return self.production.dispatch({'action': 'clips', 'project': row['reference']['project'],
                                         'request': row['request'], 'clips': records})

    def refresh(self, row, save):
        with self.bound_tool(row['account']) as tool:
            for clip in sorted(row['clips'].values(), key=lambda value: value['position']):
                if clip['state'] in ('complete', 'error') and (clip.get('song_url') or clip['state'] == 'error'):
                    continue
                result = tool('audio-retrieve', {'id': clip['id']})
                state = STATE_MAP.get(result.get('status'))
                require(result.get('id') == clip['id'] and state is not None, 'SUNO_CLIP_RECEIPT_INVALID', 422)
                if (clip['state'] not in ('complete','error') and not
                        (clip['state'] == 'streaming' and state == 'pending')):
                    clip['state'] = state
                title = result.get('title')
                if isinstance(title, str) and title.strip():
                    clip['title'] = title.strip()[:240]
                if state in ('streaming', 'complete'):
                    url = provider_link(result.get('song_url'), clip['id'])
                    if url:
                        clip['song_url'] = url
                    else:
                        clip['song_page'] = 'https://suno.com/song/' + clip['id']
                save()
        snapshot = self.record_clips(row)
        for saved in snapshot['clips']:
            if saved['version']:
                row['clips'][saved['id']].update(download='ready', version=saved['version'])

    def free_files(self, row, save):
        self.record_clips(row)
        for clip in row['clips'].values():
            if clip['state'] != 'complete' or clip.get('download') in ('ready', 'requires_credit'):
                continue
            result = self.production.dispatch({'action': 'suno_download', 'project': row['reference']['project'],
                'request': row['request'], 'account': row['account'], 'clip': clip['id'], 'format': 'mp3'})
            clip['download'] = result['state']
            clip['download_reason'] = result.get('code', '')
            if result.get('archived'):
                clip['version'] = result['archived']['version']
            save()

    def stems(self, row, args, save):
        source = self.completed(row, args['clip'])
        target = {'project': row['reference']['project'], 'song': row['song'], 'version': source['version_id'],
                  'mode': args['mode']}
        mode = args['mode']
        split = row['splits'].setdefault(source['id'], {}).setdefault(mode, {})
        action = args['action']
        if action == 'suno_split':
            with self.bound_tool(row['account']) as tool:
                prepared = self.production.dispatch({'action': 'stem_prepare', **target}, reserve_split=True)
                require(prepared['sourceClip'] == source['id'], 'music_suno_take_changed', 409)
                if not prepared['reserved']:
                    return
                split['state'] = 'submit_unknown'
                save()
                receipt = tool('audio-stems-create', {'id': source['id'], 'mode': mode,
                                                      'idempotency_key': prepared['idempotencyKey']})
                group = receipt.get('group_id')
                require(valid_id(group), 'SUNO_STEM_RECEIPT_INVALID', 422)
                self.production.dispatch({'action': 'stems', **target, 'group': group, 'state': 'pending', 'stems': []})
                split.update(group=group, state='pending')
                save()
        elif action == 'suno_split_refresh':
            with self.bound_tool(row['account']) as tool:
                receipt = tool('audio-stems-retrieve', {'id': source['id'], 'group_id': split['group']})
            group = receipt.get('group_id')
            require(group == split['group'] and receipt.get('source_audio_id', source['id']) == source['id'],
                    'SUNO_STEM_RECEIPT_INVALID', 422)
            result = receipt.get('status')
            entries = receipt.get('stems')
            require(result in ('pending', 'complete', 'partial', 'error') and isinstance(entries, list) and len(entries) <= 24,
                    'SUNO_STEM_RECEIPT_INVALID', 422)
            rows = []
            for entry in entries:
                part = entry.get('part', entry.get('stem_type'))
                state = STATE_MAP.get(entry.get('status'))
                require(clip_id(entry.get('audio_id')) and entry.get('take') in (1, 2)
                        and isinstance(part, str) and 0 < len(part) <= 80 and state is not None,
                        'SUNO_STEM_RECEIPT_INVALID', 422)
                rows.append({'clip': entry['audio_id'], 'take': entry['take'], 'part': part,
                             'state': 'pending' if state == 'streaming' else state})
            recorded = self.production.dispatch({'action': 'stems', **target, 'group': group, 'state': result, 'stems': rows})
            previous = {(stem['clip'], stem['take']): stem for stem in split.get('stems', ())}
            merged = [previous.get((stem['clip'], stem['take']), {}) | stem for stem in recorded['stems']]
            split.update(state=recorded['state'], stems=merged, versions=recorded['versions'])
        else:
            project = next(item for item in self.studio.registered() if item['id'] == target['project'])
            for stem in split.get('stems', ()):
                if stem['state'] != 'complete' or stem.get('attempt') or stem.get('download') == 'requires_credit':
                    continue
                result = self.production.download(project, {'action': 'suno_download', **target, 'group': split['group'],
                    'clip': stem['clip'], 'take': stem['take'], 'account': row['account'], 'format': 'mp3'})
                stem.update(download=result['state'], download_reason=result.get('code', ''))
                if result.get('archived'):
                    stem['attempt'] = result['attempt']
                    split['versions'] = result['archived']['versions']
                save()
