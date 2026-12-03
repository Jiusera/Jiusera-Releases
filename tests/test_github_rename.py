"""Verify update and feedback identity with both GitHub names and a squatted alias."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from urllib.request import Request

from wce.contracts import WCEError
from wce.github_repository import COMPATIBILITY, FEEDBACK, OWNER_ID, RELEASE, RepositoryUnavailable
from wce.own_update_install import ReleaseRedirect, _stable_rollback_ref, verified_market_source
from wce.own_updates import check
from wce.support_feedback import GitHub, GitHubUnavailable, Support

VERSION = '0.7.126'
REVISION = 'a'*40
ZIP_NAME = 'openahoy-'+VERSION+'-macos-arm64.zip'
PREVIOUS = b'original manifest'


def origin(repo, name):
    return {'id':repo.id,'owner':{'id':OWNER_ID,'login':name.split('/')[0]},'full_name':name}


def metadata(alias):
    return {'schema':1,'product':'OpenAhoy','version':VERSION,'tag':'v'+VERSION,'plugin':'wechat-ecosystem',
            'platform':'macos-arm64','marketplace':'openahoy-distribution',
            'marketplace_source':f'https://github.com/{alias}.git','plugin_path':'./plugins/wechat-ecosystem',
            'repository':alias,'asset':ZIP_NAME,
            'asset_url':f'https://github.com/{alias}/releases/download/v{VERSION}/{ZIP_NAME}',
            'sha256':'f'*64,'size':100,'package_manifest_sha256':'e'*64,'payload_count':1,
            'contains_user_accounts':False}


def contents(name, body):
    return {'path':name,'size':len(body),'encoding':'base64','content':b64encode(body).decode()}


class RenameTests(TestCase):
    def test_four_staged_identity_combinations_and_old_metadata_are_accepted(self):
        for alias in RELEASE.aliases:
            for metadata_name in (RELEASE.preferred,RELEASE.aliases[-1]):
                row=metadata(metadata_name)
                raw=json.dumps(row).encode()
                objects={
                    '':origin(RELEASE,alias),
                    '/releases/latest':{'tag_name':'v'+VERSION,'draft':False,'prerelease':False,'assets':[
                       {'id':43,'state':'uploaded','name':'RELEASE.json','size':len(raw),
                        'digest':'sha256:'+sha256(raw).hexdigest()},
                       {'id':41,'state':'uploaded','name':ZIP_NAME,'size':100,'digest':'sha256:'+row['sha256']}]},
                    '/git/ref/tags/v'+VERSION:{'ref':'refs/tags/v'+VERSION,
                                             'object':{'type':'tag','sha':'b'*40}},
                    '/git/tags/'+'b'*40:{'sha':'b'*40,'object':{'type':'commit','sha':REVISION}},
                    '/contents/RELEASE.json?ref='+REVISION:contents('RELEASE.json',raw)}
                seen=[]
                def fake(endpoint):
                    self.assertTrue(endpoint.startswith(RELEASE.endpoint))
                    seen.append(endpoint)
                    return objects[endpoint[len(RELEASE.endpoint):]]
                answer=check('0.7.125',fetch=fake)
                self.assertEqual(answer['state'],'UPDATE_AVAILABLE')
                self.assertEqual(answer['verified_repository'],alias)
                self.assertEqual(answer['advertised_revision'],REVISION)
                self.assertEqual(len(seen),5)
                objects['']['owner']['id']+=1
                seen.clear()
                self.assertEqual(check('0.7.125',fetch=fake)['state'],'CHECK_UNAVAILABLE')
                self.assertEqual(seen,[RELEASE.endpoint])
    def test_wrong_id_forged_canonical_and_redirect_never_grant_repository(self):
        for value in (origin(RELEASE,'ThirdParty/Jiusera-Releases'),
                      origin(COMPATIBILITY,RELEASE.preferred),origin(RELEASE,'Unverified/Jiusera-Releases')):
            with self.assertRaises(RepositoryUnavailable):
                RELEASE.resolve(fetch=lambda _:value)
        official=f'https://github.com/{RELEASE.preferred}/releases/download/v{VERSION}/{ZIP_NAME}'
        handler=ReleaseRedirect(official)
        good='https://release-assets.githubusercontent.com/verified'
        self.assertEqual(handler.redirect_request(Request(official),None,302,'',{},good).full_url,good)
        for target in ('https://external.example/path',official,'http://release-assets.githubusercontent.com/arbitrary'):
            with self.assertRaisesRegex(WCEError,'UPDATE_SOURCE_UNSAFE'):
                handler.redirect_request(Request(official),None,302,'',{},target)
    def test_supported_legacy_market_moves_to_canonical_and_verifies_pinned_rollback(self):
        for repository in (RELEASE,COMPATIBILITY):
            records=[]
            manifest=sha256(PREVIOUS).hexdigest()
            def fetch(endpoint):
                self.assertTrue(endpoint.startswith(repository.endpoint))
                records.append(endpoint)
                if endpoint==repository.endpoint:
                    return origin(repository,repository.preferred)
                if '/git/ref/tags/v' in endpoint:
                    version=endpoint.split('/git/ref/tags/v')[-1]
                    return {'ref':'refs/tags/v'+version,'object':{'type':'commit','sha':REVISION}}
                self.assertTrue(endpoint.endswith('/contents/package-manifest.json?ref='+REVISION))
                return contents('package-manifest.json',PREVIOUS)
            prior='https://github.com/'+repository.aliases[-1]+'.git'
            with patch('wce.github_repository.api_json',side_effect=fetch),patch(
                    'wce.own_update_install.authenticated_json',side_effect=fetch),patch(
                    'wce.own_update_install._git',side_effect=lambda args,_:args[-1].encode()):
                found, method, target = verified_market_source(prior,VERSION,manifest)
                self.assertEqual(found,repository)
                self.assertEqual(target,'https://github.com/'+repository.preferred+'.git')
                self.assertEqual(_stable_rollback_ref('0.7.125','main',manifest,found,fetch=method),'v0.7.125')
                with self.assertRaisesRegex(WCEError,'UPDATE_SOURCE_UNSAFE'):
                    verified_market_source('https://github.com/Other/Jiusera-Releases.git',VERSION,manifest)
                with self.assertRaisesRegex(WCEError,'UPDATE_ROLLBACK_REF_UNAVAILABLE'):
                    _stable_rollback_ref('0.7.125','v0.7.125','0'*64,found,fetch=method)
    def test_lost_feedback_ack_recovers_same_number_after_rename_without_second_post(self):
        class FeedbackHTTP(GitHub):
            alias=FEEDBACK.aliases[-1]
            issue=None
            sent=0
            def canonical(self):
                return self.alias
            def available(self):
                return True
            def request(self,path,payload=None):
                if path == FEEDBACK.endpoint+'/issues' and payload:
                    self.sent += 1
                    self.issue={'id':1234,'number':49,'body':payload['body'],
                                'html_url':'https://github.com/'+self.alias+'/issues/49'}
                    raise GitHubUnavailable()
                if path.startswith('search/issues?'):
                    self_test.assertTrue(path.startswith('search/issues?q=repo%3A'))
                    return {'items':[self.issue | {'id':7777,'number':99}, self.issue]}
                if path==FEEDBACK.endpoint+'/issues/99':
                    return {'number':99,'id':23,'body':self.issue['body']}
                if path==FEEDBACK.endpoint+'/issues/49':
                    return self.issue | {'html_url':'https://github.com/'+self.alias+'/issues/49'}
                raise AssertionError(path)
        self_test=self
        github=FeedbackHTTP()
        with TemporaryDirectory() as base:
            support=Support(Path(base)/'feedback',version=VERSION,github=github)
            preview=support.preview({'description':'Synthetic contract test','steps':'','expected':'','actual':''},'general',source='app')
            key=preview['report_id'],preview['digest']
            first=support.send(*key)
            self.assertEqual(first['state'],'PENDING')
            github.alias=FEEDBACK.preferred
            recovered=support.status(*key)
            self.assertEqual(recovered['state'],'SUBMITTED')
            self.assertEqual(recovered['url'],'https://github.com/'+FEEDBACK.preferred+'/issues/49')
            self.assertEqual(support.send(*key)['url'],recovered['url'])
            self.assertEqual(github.sent,1)

    def test_old_web_draft_reopens_only_through_current_verified_address(self):
        class DraftHTTP(GitHub):
            alias=FEEDBACK.aliases[-1]
            def canonical(self):
                if self.alias is None:
                    raise GitHubUnavailable()
                return self.alias
            def available(self):
                return False
        github=DraftHTTP()
        with TemporaryDirectory() as base:
            support=Support(Path(base)/'feedback',version=VERSION,github=github)
            preview=support.preview({'description':'Synthetic web draft','steps':'','expected':'','actual':''},
                                    'general',source='app')
            key=preview['report_id'],preview['digest']
            original=support.send(*key)
            self.assertEqual(original['state'],'WEB_DRAFT')
            self.assertTrue(original['url'].startswith('https://github.com/'+FEEDBACK.aliases[-1]+'/issues/new?'))
            github.alias=FEEDBACK.preferred
            newer=support.open_report(*key)
            self.assertTrue(newer['url'].startswith('https://github.com/'+FEEDBACK.preferred+'/issues/new?'))
            self.assertEqual(original['url'].split('?',1)[1],newer['url'].split('?',1)[1])
            github.alias=None
            self.assertIsNone(support.open_report(*key)['url'])


if __name__=='__main__':
    main()
