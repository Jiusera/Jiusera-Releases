"""One-use official public draft; never publishes or handles personal tokens."""
import base64, hashlib, json, os, pathlib, subprocess, sys, urllib.error, urllib.parse, urllib.request

repo='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REPOSITORY']==repo and os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07141-draft'
token=os.environ['GITHUB_TOKEN']
base='https://api.github.com/repos/'+repo
source='041a2b3d30b40820ed7de7fe2428b530fc057bb3'
parent='ff3281145b7483077546e6fdf441063d508b7ed1'
ref='codex/jiu-07141-source'
tag='v0.7.141'
root=pathlib.Path('ci/jiu-07141')
assets=root/'assets'
hashes={
 'INSTALL_PROMPT.md':'7f3e01cd1a2ade4c706f0d9c471a9eccd96911395a289bf4fb5904f97f21b616',
 'UPDATE_PROMPT.md':'5668a2a4e386a41a5ad9c47cd15dc468c58dd04aa9684a7fc01881892fa21333',
 'RELEASE.json':'58da9b24e1d66e81659c24d95b8e138e624dfe48c73899b07ca30a794ded6eff',
 'SHA256SUMS':'8f4dc392fbfb418a130e5964117e5416ab82069fad089df804d8b536ec71be07',
 'package-manifest.json':'b5885a3e08024ef26d856b641ce042d012eb7ceac1f209eb99b5652f882768a6',
 'openahoy-0.7.141-macos-arm64.zip':'b90839a7a3a18062f7725966352a2022af08f4a72d4961a7f074e1b5951bed04'}
def digest(data): return hashlib.sha256(data).hexdigest()
def request(url,method='GET',body=None,content_type='application/json',allow404=False):
    headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':content_type,'User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data=body,headers=headers,method=method),timeout=180) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404: return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
for name,h in hashes.items():
    if name.endswith('.zip'):continue
    assert digest((assets/name).read_bytes())==h, 'ASSET_HASH_MISMATCH '+name
bundle=base64.b64decode((root/'public.bundle.b64').read_bytes(),validate=False)
assert digest(bundle)=='b3980eea4457c9f3f4dc0682ffcd4213f77a05251086d15059a58495497d12bc'
assert digest((root/'release-notes.md').read_bytes())=='d8e0221795250d13a6c2c8798ac414f80ee8b63e9a4942798419d36f8c84e52c'
with urllib.request.urlopen('https://rss-ai-media.oss-cn-beijing.aliyuncs.com/jiusera/releases/0.7.141/openahoy-0.7.141-macos-arm64.zip',timeout=180) as r: archive=r.read()
assert digest(archive)==hashes['openahoy-0.7.141-macos-arm64.zip'], 'OSS_HASH_MISMATCH'
assert request(base+'/git/ref/tags/'+tag,allow404=True) is None, 'TAG_OCCUPIED'
releases=request(base+'/releases?per_page=100')
assert not any(r['tag_name']==tag for r in releases), 'RELEASE_ALREADY_EXISTS'
current=request(base+'/git/ref/heads/main');assert current['object']['sha']==parent, 'PARENT_CHANGED'
tmp=pathlib.Path(os.environ['RUNNER_TEMP']); pack=tmp/'public.bundle';pack.write_bytes(bundle)
def git(*args,env=None):
    p=subprocess.run(['git',*args],env=env,capture_output=True)
    if p.returncode: print('GIT_FAILED',args[0],p.returncode,flush=True);raise SystemExit(1)
    return p.stdout.decode().strip()
git('fetch',str(pack),'refs/heads/codex/release-07141-public')
assert git('rev-parse','FETCH_HEAD')==source
git('merge-base','--is-ancestor',parent,source)
existing=request(base+'/git/ref/heads/'+ref,allow404=True)
if existing is None:
    askpass=tmp/'fixture-askpass'
    askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
    askpass.chmod(0o700)
    env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
    git('-c','credential.helper=','push','https://github.com/'+repo+'.git',source+':refs/heads/'+ref,env=env)
else: assert existing['object']['sha']==source, 'SOURCE_REF_OCCUPIED'
assert request(base+'/git/ref/heads/'+ref)['object']['sha']==source
body=json.dumps({'tag_name':tag,'target_commitish':source,'name':'Jiusera 0.7.141','body':(root/'release-notes.md').read_text(),'draft':True,'prerelease':False}).encode()
release=request(base+'/releases','POST',body)
assert release['draft'] and release['tag_name']==tag
print('DRAFT_CREATED',release['id'],flush=True)
upload=release['upload_url'].split('{',1)[0]
for name in hashes:
    data=archive if name.endswith('.zip') else (assets/name).read_bytes()
    result=request(upload+'?'+urllib.parse.urlencode({'name':name}),'POST',data,'application/octet-stream')
    assert result['name']==name and result['size']==len(data)
    print('ASSET_UPLOADED',name,len(data),flush=True)
print('DRAFT_ASSETS_UPLOADED_NOT_PUBLISHED',flush=True)
