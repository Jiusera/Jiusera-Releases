"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07140-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='ff3281145b7483077546e6fdf441063d508b7ed1'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
assert github('/git/ref/heads/main')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.140',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/471190867')
assert r['draft'] and r['tag_name']=='v0.7.140' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'c3e2acf663e207910132a3932f8f896251ef19b6284d6eb28f1d6953b227f9a2','UPDATE_PROMPT.md':'e9cb006cca160ba5ab069fe02e01d2b8381fd9abfe1f607581a92dcec35bb482','RELEASE.json':'e32a51ad74b0f19e2512a5d6d416ea6db44ab963709e34220965fe470b2e31eb','SHA256SUMS':'c58e533fcd988f48a43a07c4e569bfb2abe1385170924e098dfd121693d2c3ba','package-manifest.json':'8ed4a41f0bb1ad0395ae628095e2cfc48ed73061157ccb6bd67ac4114c47b679','openahoy-0.7.140-macos-arm64.zip':'e0d6ec36d7dc2c346baab5a9916212442b84a74e47ddf0d47a52493c02d73f06'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.140.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='bbdd38546d86777b42823e4e3a1529e2eb568476f69b9d83564ad051f4c3c014'
published=github('/releases/471190867','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.140'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
