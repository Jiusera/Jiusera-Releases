"""The home overview uses registered workspace records and the existing tool routes."""

from datetime import datetime, timezone
from heapq import nlargest
from math import isfinite
from os.path import lexists
import re

from .contracts import WCEError
from .service import digest

CANVAS_FIELDS = ('project_id', 'work_id', 'scene_id', 'shot_id', 'revision_id')
CANVAS_ID = re.compile(r'[a-f0-9]{32}\Z')

FEATURES = (
    ('canvas', 'jiusera-canvas', '工作画布', '把作品、场景和镜头放在同一张画布上。', '打开画布'),
    ('assets', 'jiusera-assets', '资产库', '浏览工作区中的形象、图片、音视频和文章。', '打开资产库'),
    ('studio', 'l-unify', 'L-unify IMW', '在同一工程里剪辑画面、编辑分轨和制作母带。', '进入 IMW'),
)


def introductory_cards(icon, studio_icon, openahoy_icon):
    slides = ''.join(f'''
     <div class="jho-hero-copy" data-feature="{feature}"{' hidden' if index else ''}>
      <h2>{title}</h2><p>{description}</p>
      <button type="button" data-wb-route="{route}">{action}<span aria-hidden="true">↗</span></button>
     </div>''' for index, (feature, route, title, description, action) in enumerate(FEATURES))
    modules = ''.join(f'<button class="jhs-card" type="button" data-wb-route="{route}">{glyph}<span>{name}</span></button>'
                      for route, glyph, name in (
                          ('jiusera-canvas', icon('settings'), '画布'),
                          ('l-unify-home', studio_icon, 'L-unify'),
                          ('openahoy', openahoy_icon, 'OpenAhoy'),
                          ('jiusera-assets', icon('accounts'), '资产')))
    sections = ''.join(f'<section class="jhs-section" data-showcase-section="{kind}" aria-labelledby="jhs-{kind}" hidden>'
                       f'<h2 id="jhs-{kind}">{title}</h2><div class="jhs-items"></div></section>'
                       for kind, title in (('canvas', '画布与影像'), ('music', 'L-unify 音乐'),
                                           ('assets', '创作资产'), ('published', 'OpenAhoy 已发表')))
    return f'''
    <nav class="jhs-modules" aria-label="创作模块">{modules}</nav>
    <div id="wbHomeShowcase" class="jhs-grid">{sections}</div>
    <p id="wbHomeShowcaseState" class="jhs-status" role="status" hidden></p>
    <button id="wbHomeShowcaseRetry" type="button" class="jhs-retry" hidden>重试读取作品</button>
    <section id="wbHomeFeature" class="jho-hero jhs-guide" data-feature="canvas" aria-label="功能推荐" hidden>
      <div class="jho-hero-art" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
      <span class="jhs-example">示例</span>
      {slides}
      <div class="jho-hero-switch">
       <button id="wbHomeFeaturePrevious" type="button" aria-label="上一项功能">‹</button>
       <button id="wbHomeFeatureNext" type="button" aria-label="下一项功能">›</button>
      </div>
    </section>
    <audio id="wbHomeAudition" preload="none" hidden></audio>
    <dialog id="wbHomePublication" aria-labelledby="wbHomePublicationTitle">
     <h2 id="wbHomePublicationTitle"></h2><p id="wbHomePublicationDetails"></p>
     <form method="dialog"><button type="submit">关闭</button></form>
    </dialog>
    '''


def video_events(director, jobs, projects, now):
    """Use only original task receipts tied to a still-readable saved revision."""
    scopes = {}
    for row in jobs.receipts():
        binding = row.get('director_binding') or {}
        stamp = row.get('created_at')
        task = row.get('provider_task_id')
        if (binding.get('kind') != 'shot' or not isinstance(task, str) or not task
                or type(stamp) not in (int, float) or not isfinite(stamp) or not 0 < stamp <= now):
            continue
        target = {key: binding.get(key) for key in CANVAS_FIELDS}
        if not all(isinstance(value, str) and CANVAS_ID.fullmatch(value) for value in target.values()):
            continue
        project_id = target['project_id']
        project = projects.get(project_id)
        if not project or row.get('request', {}).get('project_id') != project_id:
            continue
        if project_id not in scopes:
            root, pin = director.project(project_id)
            scopes[project_id] = (pin, director.load(project_id, director.storage(root, pin)))
        pin, state = scopes[project_id]
        if row.get('project_video_root') != list(pin):
            continue
        work = state['works'].get(target['work_id'])
        if not work:
            continue
        tracked = work.get('generations', {}).get(row.get('generation_attempt_id'))
        if not tracked or any(tracked.get(key) != target[key] for key in CANVAS_FIELDS[2:]):
            continue
        scene = work.get('scenes', {}).get(target['scene_id'], {})
        shot = scene.get('shots', {}).get(target['shot_id'], {})
        revision = shot.get('revisions', {}).get(target['revision_id'])
        if not revision:
            continue
        title = revision.get('title') or work['title']
        yield {'type': 'video-request', 'time': stamp, 'project_name': project['name'],
               'title': title, 'work_name': work['title'], 'scope': target}


def recent_activity(studio, director, jobs):
    """Return a compact, time-ordered projection of trusted local records."""
    now = datetime.now(timezone.utc).timestamp()
    projects = {row['id']: row for row in studio.registered()}
    partial = False

    def events():
        nonlocal partial
        for row in projects.values():
            try:
                _, _, songs = studio.project(row, include_recent=True)
            except (WCEError, OSError, ValueError, TypeError, KeyError):
                partial = True
                continue
            for song in songs:
                for version in song['versions']:
                    dates = [(version[field], kind) for field, kind in (
                        ('generatedAt', 'generated'), ('archivedAt', 'archived'))
                        if 0 < version.get(field, 0) <= now]
                    if not dates:
                        continue
                    date, kind = max(dates, key=lambda event: (event[0], event[1] == 'archived'))
                    yield {'type': kind, 'time': date, 'project': row['id'],
                           'project_name': row['name'], 'song': song['id'], 'title': song['name'],
                           'version': version['id'], 'version_name': version['name']}
        try:
            yield from video_events(director, jobs, projects, now)
        except (WCEError, OSError, ValueError, TypeError, KeyError):
            partial = True

    items = nlargest(6, events(), key=lambda item: (item['time'], item['project_name'], item['title'], item['type']))
    return {'items': items, 'partial': partial}


PUBLICATION_SCAN_LIMIT = 6
PUBLICATION_DISPLAY_LIMIT = 3


def publish_key(row):
    return (row['platform'], row['connection_id'], row.get('url') or
            (row['receipt'], row.get('work_id')))


def publication_page(studio, cursor, *, catalog=None):
    """Resolve a bounded slice of the registered pointers with original read guards."""
    from urllib.parse import urlsplit
    from . import article_work
    from .video_director import in_order

    director = studio.inner.director
    partial = False
    if catalog is None:
        catalog = []
        for project in studio.registered():
            project_id = project['id']
            try:
                root, pin = director.project(project_id)
                state = director.load(project_id, director.storage(root, pin))
            except (WCEError, OSError, ValueError, KeyError):
                partial = True
                continue
            catalog.extend((project_id, work['id'], work['article']) for work in in_order(state['works'])
                           if work.get('kind') == 'article')

    # A cursor is only a position in the current server-derived, workspace-bound
    # list. It never gives authority to read a supplied project/account pointer.
    distinct = {}
    for project_id, work_id, pointer in catalog:
        distinct.setdefault(digest(pointer), (project_id, work_id, pointer))
    catalog = list(distinct.values())
    generation = digest([str(director.projects.registry), catalog])
    offset = 0
    if cursor:
        prefix, _, position = cursor.partition('.')
        if prefix != generation or not position.isascii() or not position.isdecimal():
            raise WCEError('HOME_PUBLICATIONS_CHANGED')
        offset = int(position)
        if not 0 < offset < len(catalog):
            raise WCEError('HOME_PUBLICATIONS_CHANGED')
    rows = {}
    boundary = min(len(catalog), offset + PUBLICATION_SCAN_LIMIT)
    while offset < boundary and len(rows) < PUBLICATION_DISPLAY_LIMIT:
        project_id, work_id, pointer = catalog[offset]
        offset += 1
        try:
            article = article_work.snapshot(pointer, director.projects.registry, publication=True)
            receipt = next((item for item in reversed(article['receipts'])
                            if item.get('publication_state') in ('PUBLISHED', 'PUBLISHED_URLS_INCOMPLETE')), None)
            if not receipt:
                continue
            address = receipt.get('url') or ''
            try:
                url = urlsplit(address)
                valid = url.scheme == 'https' and url.netloc == 'mp.weixin.qq.com' and url.path.startswith('/s')
            except ValueError:
                valid = False
            cover = next((spec['sha256'] for spec in article['images'].values() if spec['role'] == 'cover'), None)
            row = {
                'platform': 'wechat', 'title': article['title'], 'label': article['account_label'],
                'project_id': project_id, 'work_id': work_id, 'version': article['version'],
                'connection_id': article['connection_id'], 'receipt': receipt['publication_handle'],
                'url': address if valid else '', 'cover': cover,
            }
            rows.setdefault(publish_key(row), row)
        except (WCEError, OSError, ValueError, KeyError, article_work.sqlite3.Error):
            partial = True
    return {'published': list(rows.values()), 'partial': partial,
            'next_cursor': f'{generation}.{offset}' if offset < len(catalog) else None}


def publication_cover(studio, args):
    """Read only the exact displayed article version and cover for this project."""
    from .article_work import snapshot
    from .video_director import require

    director = studio.inner.director
    project = args['project']
    before = director.project(project)
    work = director.overview(project, args['work_id'])['work']
    require(work.get('kind') == 'article' and work['article']['connection_id'] == args['connection_id'],
            'ARTICLE_WORK_BINDING_CHANGED')
    part = snapshot(work['article'], director.projects.registry, version=args['version'],
                    cover_sha256=args['sha256'], thumbnail=True, small=True)
    require(director.project(project) == before, 'DIRECTOR_PROJECT_CHANGED')
    return part


def showcase(studio, *, catalog_only=False):
    """Read registered showcase data without traversing article source history."""
    from . import asset_image_library
    from .video_director import in_order, primary_reference_index

    director = studio.inner.director
    result = {'canvas': [], 'music': [], 'assets': [], 'published': [], 'partial': False}
    now = datetime.now(timezone.utc).timestamp()
    music, catalog = [], []
    for project in studio.registered():
        project_id, project_name = project['id'], project['name']
        try:
            root, pin = director.project(project_id)
            state = director.load(project_id, director.storage(root, pin))
        except (WCEError, OSError, ValueError, KeyError):
            result['partial'] = True
            continue
        for work in in_order(state['works']):
            if work.get('kind') == 'article':
                catalog.append((project_id, work['id'], work['article']))
                continue
            if len(result['canvas']) == 3:
                continue
            frame = None
            for scene in in_order(work['scenes']):
                for shot in in_order(scene['shots']):
                    revision = shot['revisions'].get(shot.get('adopted_revision') or shot.get('head_revision'))
                    if not revision:
                        continue
                    scope = dict(zip(CANVAS_FIELDS, (project_id, work['id'], scene['id'], shot['id'], revision['id'])))
                    images = revision['images']
                    image = images[primary_reference_index(images)]['file'] if images else {}
                    candidate = {'title': work['title'], 'label': revision['title'], 'scope': scope,
                                 'sha256': image.get('sha256') if image.get('project_id') == project_id else None}
                    if frame is None or candidate['sha256']:
                        frame = candidate
                    if frame['sha256']:
                        break
                if frame and frame['sha256']:
                    break
            if frame:
                result['canvas'].append(frame)
        try:
            _, _, songs = studio.project(project, include_recent=True)
            for song in songs:
                versions = [item for item in song['versions'] if not (item.get('pending') or item.get('paintOnly'))]
                version = next((item for item in versions if item['id'] == song.get('adopted')), None)
                if not version and versions:
                    version = versions[-1]
                if not version:
                    continue
                tracks = version['tracks']
                track = tracks[0] if len(tracks) == 1 else {}
                preview = None
                if track.get('file') and track['start'] == track['sourceIn'] == 0:
                    preview = {'asset': track['id'], 'action': 'song_preview' if track['file'].endswith('.wav') else 'media'}
                stamp = max((item for item in (version.get('generatedAt', 0), version.get('archivedAt', 0))
                             if 0 < item <= now), default=0)
                music.append((stamp, {'project': project_id, 'song': song['id'], 'version': version['id'],
                                      'title': song['name'], 'label': version['name'], 'cover': bool(version.get('coverMedia')),
                                      'preview': preview}))
        except (WCEError, OSError, ValueError, KeyError):
            result['partial'] = True
        if len(result['assets']) < 5:
            try:
                characters = studio.inner.characters.list([project], readonly=True)['projects'][0]
                people = set()
                for person in characters['assets']:
                    character = person['character']
                    if (not person.get('primary') or character['id'] in people
                            or person['file']['project_id'] != project_id):
                        continue
                    people.add(character['id'])
                    result['assets'].append({'kind': 'characters', 'project_id': project_id,
                                             'person': character['id'], 'version_id': person['id'],
                                             'sha256': person['file']['sha256'], 'title': character['name'],
                                             'label': person['label']})
                    if len(result['assets']) == 5:
                        break
                images = asset_image_library.images_in(project_id, state, director.projects.registry,
                                                       include_articles=False)
                for row, _ in images.values():
                    if len(result['assets']) == 5:
                        break
                    kind = row['uses'][0]
                    result['assets'].append({'kind': 'images', 'project_id': project_id, 'sha256': row['sha256'],
                                             'title': row['title'], 'label': project_name + {
                                                 'composition': ' · 构图', 'first': ' · 首帧', 'last': ' · 尾帧',
                                             }.get(kind.get('role'), '')})
            except (WCEError, OSError, ValueError, KeyError):
                result['partial'] = True
    result['music'] = [row for _, row in sorted(music, key=lambda item: item[0], reverse=True)[:3]]
    try:
        local_x = studio.inner.x
        x = local_x.home_local_overview() if lexists(local_x.root) else {'items': []}
        for row in x['items']:
            if not row['readback_matched']:
                continue
            result['published'].append({
                'platform': 'x', 'title': (row['text'].strip() or 'X')[:240], 'label': 'X',
                'connection_id': row['connection_id'], 'receipt': row['id'],
                'url': 'https://x.com/i/web/status/' + row['id'],
            })
    except (AttributeError, WCEError, OSError, ValueError, KeyError):
        result['partial'] = True
    if catalog_only:
        result['has_publications'] = bool(catalog)
    else:
        page = publication_page(studio, '', catalog=catalog)
        result['partial'] |= page['partial']
        result['published'] = page['published'] + result['published']
    distinct = {}
    for row in result['published']:
        distinct.setdefault(publish_key(row), row)
    result['published'] = list(distinct.values())[:PUBLICATION_DISPLAY_LIMIT]
    return result
