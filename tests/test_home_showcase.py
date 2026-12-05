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
