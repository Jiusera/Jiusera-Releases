"""Exercise the showcase against registered works and the original publication projection."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import test_video_director
from wce.contracts import WCEError
from wce.home_overview import showcase
from wce.studio_protocol import StudioRouter


class HomeShowcaseTests(unittest.TestCase):
    def setUp(self):
        self.fixture = test_video_director.DirectorTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        local_x = Mock(root=self.fixture.root / 'x')
        self.studio = StudioRouter(SimpleNamespace(director=self.fixture.desk.director,
            characters=self.fixture.desk.characters, video_jobs=self.fixture.jobs, x=local_x),
            self.fixture.jobs.projects.registry)

    def test_exact_current_revision_preserved_and_same_title_across_projects_kept(self):
        fixture = self.fixture
        selected = fixture.revised(fixture.a, {
            'images': [{'role': 'composition', 'file': fixture.image1}],
        })
        fixture.edit('adopt', selected | {'base_revision': selected['revision_id']})
        other_work = fixture.edit('create_work', {'project_id': fixture.q,
            'fields': {'title': '测试作品', 'duration_ms': 6000}})['work_id']
        other = {'project_id': fixture.q, 'work_id': other_work}
        scene = fixture.edit('create_scene', other | {
            'title': '另一项目', 'start_ms': 0, 'end_ms': 6000,
        })['scene_id']
        shot = fixture.edit('create_shot', other | {'scene_id': scene, 'title': '远景'})
        rows = self.studio.dispatch({'action': 'home_showcase'})
        self.assertEqual({row['scope']['project_id'] for row in rows['canvas']}, {fixture.p, fixture.q})
        self.assertEqual([row['title'] for row in rows['canvas']], ['测试作品', '测试作品'])
        entries = {row['scope']['project_id']: row for row in rows['canvas']}
        self.assertEqual(entries[fixture.p]['scope'], selected)
        self.assertEqual(entries[fixture.p]['sha256'], fixture.image1['sha256'])
        self.assertEqual(entries[fixture.q]['scope']['revision_id'], shot['revision_id'])
        self.assertIsNone(entries[fixture.q]['sha256'])
        self.assertTrue(all(row['project_id'] == fixture.p for row in rows['assets']))
        self.studio.inner.x.home_local_overview.assert_not_called()

        with patch.object(self.studio, 'registered', return_value=[{
            'id': fixture.p, 'name': fixture.project.name, 'root': str(fixture.project),
        }]):
            restricted = showcase(self.studio)
        self.assertEqual([row['scope']['project_id'] for row in restricted['canvas']], [fixture.p])
        self.assertTrue(all(row['project_id'] != fixture.q for row in restricted['assets']))

    def test_only_local_matching_x_results_are_linked(self):
        x = self.studio.inner.x
        x.root.mkdir()
        x.home_local_overview.return_value = {'items': [
            {'readback_matched': False, 'connection_id': 'x-33', 'id': '90', 'text': '不可认领'},
            {'readback_matched': True, 'connection_id': 'x-13', 'id': '71', 'text': '隔离原帖'},
            {'readback_matched': True, 'connection_id': 'x-13', 'id': '71', 'text': '重复'},
        ]}
        rows = self.studio.dispatch({'action': 'home_showcase'})
        self.assertEqual([(row['title'], row['connection_id'], row['url']) for row in rows['published']],
                         [('隔离原帖', 'x-13', 'https://x.com/i/web/status/71')])
        x.home_local_overview.assert_called_once_with()

    def test_missing_publication_link_preserves_only_original_completed_receipt(self):
        from wce import article_work

        fixture = self.fixture
        director = fixture.desk.director
        original = director.load

        def with_registered_article(project, directory):
            payload = original(project, directory)
            if project == fixture.p:
                work_id = 'f' * 32
                payload['works'][work_id] = {'id': work_id, 'kind': 'article',
                    'position': 100, 'article': {'connection_id': 'component-a'}}
            return payload

        projection = {'title': '一篇已发表的隔离稿件', 'account_label': '样例账号',
                      'version': 'v1', 'connection_id': 'component-a', 'images': {},
                      'receipts': [
                        {'publication_state': 'ACCEPTED', 'publication_handle': 'pending', 'url': None},
                        {'publication_state': 'PUBLISHED_URLS_INCOMPLETE', 'publication_handle': 'original', 'url': None},
                      ]}
        with patch.object(director, 'load', side_effect=with_registered_article), patch.object(
                article_work, 'snapshot', return_value=projection) as verify:
            rows = self.studio.dispatch({'action': 'home_showcase'})
        self.assertEqual([(row['receipt'], row['url'], row['connection_id'])
                          for row in rows['published']], [('original', '', 'component-a')])
        self.assertTrue(any(call.kwargs.get('publication') is True for call in verify.call_args_list))

        with patch.object(director, 'load', side_effect=with_registered_article), patch.object(
                article_work, 'snapshot', side_effect=WCEError('ARTICLE_WORK_BINDING_CHANGED')):
            rows = self.studio.dispatch({'action': 'home_showcase'})
        self.assertEqual(rows['published'], [])
        self.assertTrue(rows['partial'])

    def test_catalog_and_each_publication_page_use_bounded_original_reads(self):
        fixture = self.fixture
        director = fixture.desk.director
        original = director.load
        from wce import article_work
        from wce.home_overview import PUBLICATION_SCAN_LIMIT

        def with_history(project, directory):
            state = original(project, directory)
            if project == fixture.p:
                for offset in range(16):
                    work_id = f'{offset + 300:032x}'
                    state['works'][work_id] = {
                        'id': work_id, 'kind': 'article', 'position': 100 + offset,
                        'article': {'connection_id': 'isolation-a', 'index': offset},
                    }
            return state

        def reply(pointer, registry, **options):
            self.assertIs(registry, director.projects.registry)
            self.assertEqual(options, {'publication': True})
            index = pointer['index']
            if index == 2:
                raise WCEError('ARTICLE_WORK_BINDING_CHANGED')
            kind = ('PUBLISHED' if index >= 8 else 'NOT_ATTEMPTED')
            return {'title': f'article {index}', 'account_label': 'a', 'connection_id': 'isolation-a',
                    'version': 'v1', 'images': {}, 'receipts': [
                        {'publication_state': kind, 'publication_handle': str(index),
                         'url': 'https://mp.weixin.qq.com/s/' + str(index)}]}

        with patch.object(director, 'load', side_effect=with_history), patch.object(
                article_work, 'snapshot', side_effect=reply) as read:
            catalog = self.studio.dispatch({'action': 'home_catalog'})
            self.assertTrue(catalog['has_publications'])
            self.assertEqual(catalog['published'], [])
            read.assert_not_called()
            cursor, seen = '', []
            while cursor is not None:
                read.reset_mock()
                page = self.studio.dispatch({'action': 'home_publications', 'cursor': cursor})
                self.assertLessEqual(read.call_count, PUBLICATION_SCAN_LIMIT)
                if not cursor:
                    self.assertTrue(page['partial'])
                    self.assertEqual(page['published'], [])
                seen.extend(int(row['receipt']) for row in page['published'])
                cursor = page['next_cursor']
            self.assertEqual(seen, list(range(8, 16)))
            denied = self.studio.call('wce.ui.studio', {'action': 'home_publications', 'cursor': '0' * 64 + '.1'})
            self.assertEqual(denied, {'error': 'HOME_PUBLICATIONS_CHANGED', 'status': 409})
