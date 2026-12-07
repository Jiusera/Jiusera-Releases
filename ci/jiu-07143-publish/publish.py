"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07143-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='04e54b86032a6b0908812686078588f9dac60982'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
assert github('/git/ref/heads/main')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.143',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/471947227')
assert r['draft'] and r['tag_name']=='v0.7.143' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'6e8ed7dc127b19ef5b1a3ff9f4559a3e8b52a552e45b8597cb6baf5bbec7a14a','UPDATE_PROMPT.md':'bc8fea29f5591aa33267ea58476b9056d876fbce3e25bbb38fc744c68f10f446','RELEASE.json':'1ca81eb4d21bf78d9cdf87385432764181a63f6ee385c843dd5b1b901ddee14e','SHA256SUMS':'60c5dce6127a664d0bb54dcfa12491f2f27099cb6fb25b033f5fd4a399386145','package-manifest.json':'e28801744818a15fd8054ada65b0f514dca2f6a5166a14b92ad866e293b9f0bb','openahoy-0.7.143-macos-arm64.zip':'36eeaf9debed482dea7516cc3191e2426d1a67676c3c47454ece915379a28a19'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.143.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='aaab061721c24e05a7c642127684ef4e47c8918b3adf193c258e25532321c3cc'
published=github('/releases/471947227','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.143'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
