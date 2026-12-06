"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07141-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='041a2b3d30b40820ed7de7fe2428b530fc057bb3'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
assert github('/git/ref/heads/main')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.141',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/471262251')
assert r['draft'] and r['tag_name']=='v0.7.141' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'7f3e01cd1a2ade4c706f0d9c471a9eccd96911395a289bf4fb5904f97f21b616','UPDATE_PROMPT.md':'5668a2a4e386a41a5ad9c47cd15dc468c58dd04aa9684a7fc01881892fa21333','RELEASE.json':'58da9b24e1d66e81659c24d95b8e138e624dfe48c73899b07ca30a794ded6eff','SHA256SUMS':'8f4dc392fbfb418a130e5964117e5416ab82069fad089df804d8b536ec71be07','package-manifest.json':'b5885a3e08024ef26d856b641ce042d012eb7ceac1f209eb99b5652f882768a6','openahoy-0.7.141-macos-arm64.zip':'b90839a7a3a18062f7725966352a2022af08f4a72d4961a7f074e1b5951bed04'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.141.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='61022b45c911d335324078d815530adce175e17ff96c1bac79082a473213c854'
published=github('/releases/471262251','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.141'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
