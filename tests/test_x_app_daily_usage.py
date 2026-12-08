"""Test the bill's App-only usage actions through the registered MCP router."""
from contextlib import nullcontext
from datetime import datetime, timezone
from io import BytesIO
import json
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import test_x_publication_spending as fixture
from wce.contracts import Secret
from wce.x_app_access import AppAccess
from wce.x_app_daily_usage import PATH, QUERY
from wce.x_payer_removal import NO_REMOVAL


def utc(month_day, hour=0):
    return datetime(2026, 12, month_day, hour,tzinfo=timezone.utc).timestamp()


def counts(*items):
    return [{'date':f'2026-12-{day:02}T00:00:00.000Z','usage':amount} for day,amount in items]


def usage(project=None, apps=None):
    return {'data':{'project_id':'888888888888888888',
                    'daily_project_usage':{'usage':project},'daily_client_app_usage':apps}}


class AppKeychain(fixture.Keychain):
    def without_user_interaction(self):
        return nullcontext()

    def delete(self, scope):
        self.values.pop(scope,None)


class TestAppDailyUsage(TestCase):
    def setUp(self):
        self.case=fixture.TestPublicationSpending()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.x=self.case.x
        self.now=utc(8,18)
        self.x.clock=lambda:self.now
        self.chain=AppKeychain()
        self.x.app_access.keychain_factory=lambda:self.chain
        self.a=self.register('a')
        self.b=self.register('b')
        self.activate('a')
        self.calls=[]
        self.results=[]
        self.x.api.opener=self

    def register(self, name):
        selected=self.case.ui('PHONE_APP_SAVE',client_id='fixture-client-'+name,payer='Fixture payer '+name,
                              name='Fixture Native',purpose='Fixture usage '+name,new_payer=True,confirm=True)
        route=selected['route_id']
        self.chain.put(AppAccess.scope(self.x.phone_bindings.routes()[route]),Secret('fixture-app-'+name))
        return route

    def activate(self, name, expected=None):
        self.case.ui('PAYER_ACTIVATE',payer='Fixture payer '+name,expected_route_id=getattr(self,name),
                     **({'expected_payer':'Fixture payer '+expected} if expected else {}),confirm=True)

    @staticmethod
    def target(route, revision=NO_REMOVAL):
        return {'payer_route':route,'removal_revision':revision}

    def refresh(self, key=1, target=None):
        return self.case.ui('PAYER_USAGE_REFRESH',request_id=f'{key:032x}',confirm=True,
                            **(target or self.target(self.a)))

    def sample(self, target=None):
        return self.case.ui('PAYER_USAGE_SNAPSHOT',**(target or self.target(self.a)))

    def open(self, request, timeout):
        address=urlsplit(request.full_url)
        self.assertEqual((request.get_method(),address.scheme,address.netloc),('GET','https','api.x.com'))
        credential=request.get_header('Authorization')
        self.assertIn(credential,('Bearer fixture-app-a','Bearer fixture-app-b','Bearer fixture-replaced'))
        self.calls.append((address.path,credential))
        if address.path==PATH:
            self.assertEqual(parse_qs(address.query),{key:[str(value)] for key,value in QUERY.items()})
        else:
            self.assertEqual((address.path,address.query),('/2/usage/credits',''))
        outcome=self.results.pop(0)
        if callable(outcome):
            outcome=outcome()
        if isinstance(outcome, Exception):
            raise outcome
        if type(outcome) is int:
            raise HTTPError(request.full_url,outcome,'untrusted diagnostic',{},BytesIO(b'untrusted body'))
        return BytesIO(json.dumps(outcome).encode())

    def sample_with_data(self):
        return usage(counts((1,'32'),(3,'0'),(8,'23')),[
            {'client_app_id':'44444444444444444','usage':counts((1,'12'),(8,'22'))},
            {'client_app_id':'66666666666666666','usage':counts((1,'20'),(8,'1'))}])

    def test_project_and_app_windows_zero_missing_and_receipt_reuse(self):
        self.assertEqual(self.sample(),{'state':'NOT_READ'})
        self.assertEqual(self.calls,[])
        sample=self.sample_with_data()
        self.results.append(sample)
        self.assertEqual(self.refresh(),{'state':'SAVED'})
        self.assertEqual(self.refresh(),{'state':'SAVED'})
        data=self.sample()
        self.assertEqual(data['first_day_utc'],'2026-12-01')
        self.assertEqual(data['last_day_utc'],'2026-12-08')
        self.assertEqual(data['open_day_utc'],'2026-12-08')
        self.assertEqual(data['project']['2026-12-03'],'0')
        self.assertNotIn('2026-12-02',data['project'])
        self.assertEqual([app['2026-12-08'] for app in data['apps']],['22','1'])
        for marker in ('44444444444444444','66666666666666666','888888888888888888','fixture-client'):
            self.assertNotIn(marker,json.dumps(data))
        self.now=utc(9)
        self.assertTrue(self.sample()['stale'])
        self.assertEqual(self.calls,[(PATH,'Bearer fixture-app-a')])

    def test_missing_app_ids_and_no_name_keep_valid_project_and_app(self):
        self.results.append(usage(counts((3,'0'),(5,'2')),[
            {'usage':counts((2,'9000'))},{'client_app_id':None,'usage':counts((2,'8000'))},
            {'client_app_id':'2','usage':counts((5,'1'))}]))
        self.refresh()
        data=self.sample()
        self.assertEqual(data['state'],'PARTIAL')
        self.assertEqual(data['skipped_app_groups'],2)
        self.assertEqual((data['first_day_utc'],data['last_day_utc']),('2026-12-03','2026-12-05'))
        self.assertEqual(data['project'],{'2026-12-03':'0','2026-12-05':'2'})
        self.assertEqual(data['apps'],[{'2026-12-05':'1'}])

    def test_empty_null_and_out_of_window_failures_do_not_forge_counts(self):
        self.results.extend([usage([],[]),usage(counts((9,'12')),None),usage(counts((3,None)),[])])
        self.refresh()
        data=self.sample()
        self.assertEqual((data['state'],data['first_day_utc']),('EMPTY',None))
        self.assertEqual(self.refresh(2),{'state':'FAILED','code':'X_DAILY_USAGE_INVALID'})
        self.assertEqual(self.sample(),data)
        self.assertEqual(self.refresh(3),{'state':'SAVED'})
        self.assertEqual(self.sample()['state'],'PARTIAL')
        self.assertIsNone(self.sample()['project']['2026-12-03'])

    def test_errors_preserve_last_snapshot_and_never_refresh_balance(self):
        self.results.extend([self.sample_with_data(),401,403,429,URLError(ConnectionResetError()),503])
        self.refresh()
        seen=self.sample()
        for key,code in enumerate(('X_READ_PERMISSION_DENIED','X_READ_PERMISSION_DENIED',
                                   'X_READ_RATE_LIMITED','X_RESPONSE_UNKNOWN','X_READ_UPSTREAM_UNKNOWN'),2):
            self.assertEqual(self.refresh(key),{'state':'FAILED','code':code})
            self.assertEqual(self.refresh(key),{'state':'FAILED','code':code})
            self.assertEqual(self.sample(),seen)
        self.assertEqual(len(self.calls),6)
        self.assertTrue(all(path==PATH for path,_ in self.calls))
        self.results.append({'data':{'total_balance':4.5,'prepaid_balance':4.5,'free_balance':0,'free_grants':[]}})
        result=self.case.ui('PAYER_BALANCE_REFRESH',mode='MANUAL',target=self.target(self.a),payer='Fixture payer a',
                            request_id='f'*32,confirm=True)
        self.assertEqual(result['state'],'OBSERVED')
        self.assertEqual(self.case.ui('PAYER_BALANCE_SNAPSHOT')['balance']['total_balance'],4.5)
        self.assertEqual(self.sample(),seen)

    def test_current_target_required_and_late_app_switch_not_committed(self):
        self.case.error('x.ui.action','X_APP_BINDING_CHANGED',operation='PAYER_USAGE_SNAPSHOT',
                        arguments=self.target(self.b))
        def switched():
            self.activate('b','a')
            self.activate('a','b')
            return self.sample_with_data()
        self.results.extend([switched,self.sample_with_data()])
        self.assertEqual(self.refresh(),{'state':'FAILED','code':'X_APP_BINDING_CHANGED'})
        self.assertEqual(self.sample(),{'state':'NOT_READ'})
        self.activate('b','a')
        self.assertEqual(self.sample(self.target(self.b)),{'state':'NOT_READ'})
        self.refresh(2,self.target(self.b))
        self.assertEqual(self.calls,[(PATH,'Bearer fixture-app-a'),(PATH,'Bearer fixture-app-b')])

    def save_token(self):
        class Crypto:
            def begin(self, purpose):
                self.purpose=purpose
                return {'intent':'12345678-1234-1234-1234-123456789abc'}

            def decrypt(self, challenge, envelope):
                return self.purpose,Secret('fixture-replaced')

            def close(self):
                pass

        self.x.app_access.crypto_factory=Crypto
        target={'payer_route':self.a}
        challenge=self.case.ui('APP_BEARER_BEGIN',**target)['challenge']
        self.case.ui('APP_BEARER_SAVE',intent=challenge['intent'],envelope='a.b.c.d.e',**target)

    def test_bearer_replacement_invalidates_prior_snapshot_and_inflight_response(self):
        self.results.append(self.sample_with_data())
        self.refresh()
        self.save_token()
        self.assertEqual(self.sample(),{'state':'NOT_READ'})
        self.case.error('x.ui.action','X_APP_BINDING_CHANGED',operation='PAYER_USAGE_REFRESH',
                        arguments=self.target(self.a)|{'request_id':f'{1:032x}','confirm':True})
        def replaced_during_read():
            self.save_token()
            return self.sample_with_data()
        self.results.append(replaced_during_read)
        self.assertEqual(self.refresh(2),{'state':'FAILED','code':'X_APP_BINDING_CHANGED'})
        self.assertEqual(self.sample(),{'state':'NOT_READ'})
        self.assertEqual(self.calls,[(PATH,'Bearer fixture-app-a'),(PATH,'Bearer fixture-replaced')])

    def test_missing_credential_and_removal_do_not_send_or_restore_old_snapshot(self):
        scope=AppAccess.scope(self.x.phone_bindings.routes()[self.a])
        self.chain.delete(scope)
        args=self.target(self.a)|{'request_id':'f'*32,'confirm':True}
        self.case.error('x.ui.action','X_APP_BEARER_REQUIRED',operation='PAYER_USAGE_REFRESH',arguments=args)
        self.assertEqual(self.calls,[])
        self.chain.put(scope,Secret('fixture-app-a'))
        self.results.append(self.sample_with_data())
        self.refresh()
        with patch('wce.x_payer_removal._without_active_authorization',lambda _:nullcontext()):
            self.case.ui('PAYER_REMOVE',payer='Fixture payer a',request_id='c'*32,confirm=True,**self.target(self.a))
        self.assertEqual(self.register('a'),self.a)
        self.activate('a')
        self.case.error('x.ui.action','X_APP_BINDING_CHANGED',operation='PAYER_USAGE_SNAPSHOT',
                        arguments=self.target(self.a))
        self.assertEqual(self.sample(self.target(self.a,'c'*32)),{'state':'NOT_READ'})
        self.assertEqual(self.calls,[(PATH,'Bearer fixture-app-a')])
