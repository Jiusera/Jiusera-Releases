"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07142-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='f7c69c5c81b685f7df33239ef59263a0dfd6db22'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
assert github('/git/ref/heads/main')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.142',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/471830499')
assert r['draft'] and r['tag_name']=='v0.7.142' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'c64e1c64891a35ccefb0969d86efae49db5545889f9a15ae7a99a23ad7429d61','UPDATE_PROMPT.md':'ef2332491b8ba067c3c62eb2218e8261676dbd80fdcc2402d6880b1a73356fdd','RELEASE.json':'6f029e8518ff6e51ae7c88d92190b33d943f59efee05da50b0378513f2307b4f','SHA256SUMS':'fdfb44cb3c3facc8906028226bb5729cc66c6c9216eb286434c5153a2c149094','package-manifest.json':'777f350ba442919c0c1e2194205dd5ea0f8fe7fb1fa78ec11d5d7b74846d787f','openahoy-0.7.142-macos-arm64.zip':'4327e1eb4a65081e25913bbeda099339414f76ca1634c8bca557c39429c7bd0f'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.142.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='ff03c1ec22b4d8644b57116197f5469be59af61edafa890747d292c1fb591823'
published=github('/releases/471830499','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.142'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
