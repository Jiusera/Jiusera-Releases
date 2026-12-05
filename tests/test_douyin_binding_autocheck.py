import tempfile
import unittest
from pathlib import Path

from wce.contracts import Secret, WCEError
from wce.douyin_auth import DouyinBinding


class MemoryKeychain:
    def __init__(self):
        self.values = {}

    def load(self, scope):
        return Secret(self.values[scope]) if scope in self.values else None

    def replace(self, scope, value):
        self.values[scope] = value


class Broker:
    base = 'https://example.test/jiusera/api/oauth/douyin'

    def __init__(self):
        self.calls = []
        self.state = 'PENDING'
        self.account = {'application':'demo','open_id':'subject-a','nickname':'Example','verified_at':1000}
        self.acknowledgements = 0
        self.old_station = False
        self.before_ack = None

    def request(self, action, payload, proof):
        self.calls.append(action)
        if action == 'start':
            if payload.get('close_on_saved') and self.old_station:
                return {'status':'CLOSE_OPTION_UNSUPPORTED'}
            self.proof = proof
            return {'status':'PENDING','transaction':'x'*43,'expires_at':1200}
        if proof != self.proof or payload.get('transaction') != 'x'*43:
            raise AssertionError('Original transaction/credential was not used')
        if action == 'confirm-saved':
            self.before_ack(payload['connection_id'])
            self.acknowledgements += 1
            if self.acknowledgements == 1:
                raise WCEError('DOUYIN_BROKER_UNAVAILABLE')
            return {'status':'LOCAL_SAVED'}
        if action == 'status':
            if self.state == 'OFFLINE':
                raise WCEError('DOUYIN_BROKER_UNAVAILABLE')
            return {'status':self.state,'account':self.account}
        return {'status':'CANCELLED'}


class Autocheck(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.registry = Path(root.name)/'connections.json'
        self.keychain = MemoryKeychain()
        self.broker = Broker()
        self.now = 1000

    def client(self, registry=None):
        return DouyinBinding(registry or self.registry,broker=self.broker,clock=lambda:self.now,keychain=lambda:self.keychain)

    def test_recreate_client_save_then_confirm_original_and_retry(self):
        self.assertEqual(self.client().action('STATUS'), {'status':'IDLE'})
        self.assertEqual(self.broker.calls, [])
        started = self.client().action('BEGIN', close_on_saved=True)
        handle = started['receipt_id']
        self.assertEqual(self.client().action('STATUS')['receipt_id'], handle)
        self.assertEqual(self.client().action('STATUS',receipt_id='6'*32)['status'],'RECEIPT_MISMATCH')
        self.assertEqual(self.client(self.registry.with_name('foreign.json')).action('STATUS')['status'],'IDLE')
        self.broker.state = 'OFFLINE'
        unavailable = self.client().action('STATUS')
        self.assertTrue(unavailable['read_unavailable'])
        self.assertEqual(unavailable['receipt_id'], handle)
        self.broker.state = 'VERIFIED'
        self.broker.before_ack = lambda cid: self.assertIn(cid,self.client()._read())
        saved = self.client().action('STATUS',receipt_id=handle)
        self.assertEqual(saved['status'],'SAVED_PENDING_CONFIRMATION')
        self.assertEqual(self.client().action('STATUS',receipt_id=handle)['status'],'BOUND')
        self.assertEqual(self.client().action('STATUS')['status'],'IDLE')
        self.assertEqual(self.broker.calls.count('start'),1)
        self.assertEqual(self.broker.calls.count('confirm-saved'),2)
        self.assertEqual(len(self.client().overview()),1)

    def test_wrong_account_and_expiry_never_confirm(self):
        self.client().action('BEGIN')
        self.broker.state = 'VERIFIED'
        original = self.client().action('STATUS')['connection_id']
        waiting = self.client().action('BEGIN_PROFILE',original)
        self.broker.account['open_id'] = 'subject-b'
        self.assertEqual(self.client().action('STATUS',receipt_id=waiting['receipt_id'])['status'],'ACCOUNT_MISMATCH')
        self.assertEqual(list(self.client()._read()),[original])
        self.client().action('BEGIN')
        self.now=1200
        self.assertEqual(self.client().action('STATUS')['status'],'EXPIRED')
        self.assertNotIn('confirm-saved',self.broker.calls)

    def test_old_station_can_finish_without_close_confirmation(self):
        self.broker.old_station = True
        self.client().action('BEGIN',close_on_saved=True)
        self.broker.state='VERIFIED'
        self.assertEqual(self.client().action('STATUS')['status'],'BOUND')
        self.assertEqual(self.broker.calls,['start','start','status'])
