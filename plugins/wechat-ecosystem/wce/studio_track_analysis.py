"""Original-track listening using the configured Beijing Ark connection."""
from hashlib import sha256
import json
from pathlib import Path
from threading import Lock, Thread
from time import sleep, time

from . import ark_creative
from .audio_jobs import inspect
from .bounded_file import FileSource
from .contracts import WCEError
from .own_connection_policy import atomic_write, locked
from .studio_projects import StudioError, digest, read_json, require
from .studio_track_import import LIMIT, SUFFIXES
from .video_ark_management import safe_file
from .video_ark_reference_file import FILES, multipart_upload
from .video_seedance import ArkSubmitRejected

MODEL = 'doubao-seed-2-1-lite-260915'
RESPONSES = ark_creative.ORIGINS[ark_creative.CN] + '/responses'
RESUMABLE = {'file_processing', 'file_ready', 'response_pending'}
PROMPT = (
    '分析这条完整歌曲音轨。基于可听到的证据，用简明中文分析风格与情绪、节奏或估计速度、'
    '音色与乐器、人声、段落和制作。对调性、BPM、乐器或时间点等无法判断的内容标不确定，'
    '不捏造歌词或来自文件名的信息。返回一个 JSON 对象、不要 Markdown。'
    '字段：summary 为简短总体描述；details 为分项描述字符串数组；'
    'moments 为最多 12 条 {seconds:从原音起点计的秒数,text:听到的变化}；'
    'style 为英文 Suno Style 写法（风格、速度、音色、人声及混音）；'
    'arrangement 为可编辑的分段编排提示词，使用 [Intro] 等段落标签描述，不写新歌词。'
)


def result(text, seconds_total):
    text = text.strip()
    if text.startswith('```json\n') and text.endswith('```'):
        text = text[8:-3]
    raw = json.loads(text)
    require(isinstance(raw, dict), 'track_analysis_invalid')
    def plain(value, limit):
        require(isinstance(value, str) and bool(value.strip()), 'track_analysis_invalid')
        return value.strip()[:limit]
    details, moments = raw.get('details'), raw.get('moments')
    require(isinstance(details, list) and isinstance(moments, list), 'track_analysis_invalid')
    points = []
    for point in moments[:12]:
        if isinstance(point, dict):
            seconds, label = point.get('seconds'), point.get('text')
            if type(seconds) in (float, int) and 0 <= seconds < seconds_total and isinstance(label, str) and label.strip():
                points.append({'seconds': round(seconds, 2), 'text': plain(label, 500)})
    return {'summary': plain(raw.get('summary'), 1800),
            'details': [plain(line, 700) for line in details[:10]],
            'moments': sorted(points, key=lambda point: point['seconds']),
            'style': plain(raw.get('style'), 1200), 'arrangement': plain(raw.get('arrangement'), 3500)}


class TrackAnalysis:
    def __init__(self, registry):
        self.creative = ark_creative.Creative(registry)
        self.running = set()
        self.guard = Lock()

    def request(self, action, root, folder, key, track):
        suffix = Path(track['file']).suffix.lower()
        require(suffix in SUFFIXES, 'track_analysis_format')
        name = 'track-analysis-' + digest([key, track['id'], track['sha256'], MODEL])
        path = folder / (name + '.json')
        if action == 'track_analysis_start':
            with self.guard:
                entry = read_json(path, {})
                state = entry.get('state')
                if name not in self.running and (not state or state == 'key_required' or state in RESUMABLE):
                    self.running.add(name)
                    Thread(target=self.run, args=(name, path, root, track, suffix),
                           name='studio-track-analysis', daemon=True).start()
        entry = read_json(path, {})
        with self.guard:
            running = name in self.running
        state = entry.get('state', 'idle')
        return {'state': 'running' if running else state, 'phase': state, 'model': MODEL} | {
            field: entry[field] for field in ('analysis', 'reason', 'http_status', 'finished_at') if field in entry
        }

    def run(self, name, path, root, track, suffix):
        def save(state, **fields):
            row.update(fields, state=state)
            atomic_write(path, row, maximum=64 * 1024)

        try:
            with locked(path.with_suffix('.lock'), nonblocking=True):
                row = read_json(path, {})
                state = row.get('state')
                if state == 'key_required':
                    state = None
                if state and state not in RESUMABLE:
                    return
                try:
                    api, key = self.creative.connection(ark_creative.CN)
                    secret = key.reveal_for_adapter()
                    pin = ark_creative.connection_pin(ark_creative.CN, key)
                    if state and pin != row.get('connection_pin'):
                        save(state, reason='connection_changed')
                        return
                except WCEError as problem:
                    if state:
                        save(state, reason='key_unavailable')
                    else:
                        save('key_required', reason=('key_missing' if problem.code == 'VIDEO_KEY_NOT_CONFIGURED'
                                                     else 'key_unavailable'))
                    return

                try:
                    if not state:
                        row = {}
                        data = bytearray()
                        for part in FileSource(root).iter_html(track['file']):
                            if len(data) + len(part) > LIMIT:
                                raise StudioError('track_analysis_size')
                            data.extend(part)
                        require(bool(data) and sha256(data).hexdigest() == track['sha256'], 'track_analysis_source_changed')
                        duration, _ = inspect(root / track['file'], suffix[1:])
                        body, content_type = multipart_upload(data, SUFFIXES[suffix], 'track' + suffix, 'user_data')
                        save('upload_unknown', connection_pin=pin, duration=duration, reason='')
                        value = safe_file(api._json(FILES, key, body, content_type=content_type, timeout=120),
                                          secret=secret)
                        self.file_state(value, save)
                    if row['state'] == 'file_processing':
                        for _ in range(15):
                            sleep(2)
                            value = safe_file(api._json(FILES + '/' + row['file_id'], key),
                                              expected=row['file_id'], secret=secret)
                            self.file_state(value, save)
                            if row['state'] != 'file_processing':
                                break
                    if row['state'] == 'file_ready':
                        payload = {'model': MODEL, 'store': True, 'input': [{'role': 'user', 'content': [
                            {'type': 'input_audio', 'file_id': row['file_id']},
                            {'type': 'input_text', 'text': PROMPT},
                        ]}]}
                        save('submit_unknown', reason='')
                        value = api._json(RESPONSES, key, json.dumps(payload).encode(), timeout=180)
                        self.response_state(value, row, save, secret)
                    if row['state'] == 'response_pending':
                        for _ in range(15):
                            sleep(2)
                            value = api._json(RESPONSES + '/' + row['response_id'], key)
                            self.response_state(value, row, save, secret)
                            if row['state'] != 'response_pending':
                                break
                except ArkSubmitRejected as problem:
                    save('rejected', reason='provider_rejected', http_status=problem.diagnostic['http_status'])
                except StudioError as problem:
                    save('failed', reason=problem.code)
                except (WCEError, OSError, ValueError, KeyError, TypeError, OverflowError):
                    # An interrupted POST cannot be replayed without a provider ID.
                    save(row.get('state', 'failed'), reason='provider_read_unavailable' if row else 'source_unavailable')
        except (WCEError, OSError):
            pass  # A second local process already owns the original operation, or storage is unavailable.
        finally:
            with self.guard:
                self.running.discard(name)

    @staticmethod
    def file_state(value, save):
        require(value['purpose'] == 'user_data', 'track_analysis_invalid')
        if value['state'] in ('ACTIVE', 'PROCESSING'):
            save('file_ready' if value['state'] == 'ACTIVE' else 'file_processing', file_id=value['file_id'], reason='')
        else:
            save('failed', reason='provider_file_failed', file_id=value['file_id'])

    @staticmethod
    def response_state(value, row, save, secret):
        response = ark_creative.response_view(value, MODEL, secret)
        provider_id = response['provider_id']
        require(row.get('response_id', provider_id) == provider_id, 'track_analysis_invalid')
        save('response_pending', response_id=provider_id, reason='')
        if response['state'] == 'COMPLETED':
            try:
                analysis = result(response['text'], row['duration'])
            except (WCEError, ValueError, TypeError, OverflowError, RecursionError):
                save('failed', reason='track_analysis_invalid')
                return
            save('ready', analysis=analysis, finished_at=int(time()))
        elif response['state'] not in ('QUEUED', 'IN_PROGRESS'):
            save('failed', reason='provider_analysis_failed')
