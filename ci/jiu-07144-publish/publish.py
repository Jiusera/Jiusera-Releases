"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07144-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='5d87209113b9e05b4cdab0c766d318ec674b7561'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
assert github('/git/ref/heads/main')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.144',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/472580104')
assert r['draft'] and r['tag_name']=='v0.7.144' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'339e97aa0cfc6e5d5b460abb804e6a5f9f489e1f59a62f8568f81f17277868fb','UPDATE_PROMPT.md':'8a4d4c06afed6adcd2489d3758f6a5407cc39c1a8d3823d3729a7f20470123c9','RELEASE.json':'34f5137383512fcf719ac492f08714e022f0caa27f47a463d3cf23c3a53eca92','SHA256SUMS':'8e394b140523d1c052f641e1f18f2cbc22f132ca360f4c0f686627c15bdb3c36','package-manifest.json':'89eef02dfa09eab0dbbb7eb48acccb17b39ef6c28830459e83e2cfc20f1870d0','openahoy-0.7.144-macos-arm64.zip':'36f528db1c79641f36a60fa1e2706b33a895e61d519133b6f7659617f7232be8'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.144.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='ec2bab7bf409fd0add322471db3a3f758c1b4e9abbbd509d0a2bff333639b6d8'
published=github('/releases/472580104','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.144'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
