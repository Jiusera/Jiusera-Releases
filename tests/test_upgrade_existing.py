"""The fixed-source recovery entry does not start duplicate downloads."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from wce.contracts import WCEError

path = Path(__file__).resolve().parents[1]/'scripts'/'upgrade_existing.py'
spec = importlib.util.spec_from_file_location('upgrade_existing_test', path)
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)
SELECTOR = 'wechat-ecosystem@readysteadyscience'


class Recovery(unittest.TestCase):
    def slot(self):
        return patch.object(recovery,'installed',return_value=[{'pluginId':SELECTOR,'version':'0.7.137'}])

    def test_status_returns_disk_install_without_claiming_host_loaded(self):
        worker = Mock()
        worker.status.return_value = {'state':'LOADED','version':'0.7.137'}
        with self.slot():
            result = recovery.inspect(SELECTOR,'a'*32,run=Mock(),installer=Mock(return_value=worker))
        self.assertEqual(result,{'state':'INSTALLED','version':'0.7.137','installed_version':'0.7.137'})
        worker.status.assert_called_once_with('a'*32)
        worker.start.assert_not_called()

    def test_active_or_unknown_worker_remains_the_only_attempt(self):
        for state in ('DOWNLOADING','INSTALL_UNKNOWN'):
            with self.subTest(state=state), self.slot():
                worker, checker = Mock(), Mock()
                worker.status.return_value = {'state':state,'request_id':'d'*32}
                result = recovery.upgrade(SELECTOR,'0.7.138',run=Mock(),checker=checker,
                                          installer=Mock(return_value=worker))
                self.assertEqual(result['request_id'],'d'*32)
                worker.start.assert_not_called()
                checker.assert_not_called()

    def test_advertisement_must_match_the_confirmed_frozen_commit(self):
        worker = Mock()
        worker.status.return_value = {'state':'FAILED','code':'UPDATE_DOWNLOAD_TIMEOUT'}
        checker = Mock(return_value={'state':'UPDATE_AVAILABLE','latest_version':'0.7.138',
                                     'advertised_revision':'a'*40})
        with self.slot(),self.assertRaisesRegex(WCEError,'UPDATE_ADVERTISEMENT_CHANGED'):
            recovery.upgrade(SELECTOR,'0.7.138',expected_revision='b'*40,run=Mock(),
                             checker=checker,installer=Mock(return_value=worker))
        worker.start.assert_not_called()
