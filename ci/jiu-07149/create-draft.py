"""One-use official public draft; never publishes or handles personal tokens."""
import base64, hashlib, json, os, pathlib, subprocess, sys, urllib.error, urllib.parse, urllib.request

repo='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REPOSITORY']==repo and os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07149-draft'
token=os.environ['GITHUB_TOKEN']
base='https://api.github.com/repos/'+repo
source='55ff76eddd358fbb91f1d5ca83fd5fe7f3800b05'
parent='3fc25a27e4a1003fa869a3d6c5f76bba1f0443e3'
ref='codex/jiu-07149-source'
tag='v0.7.149'
root=pathlib.Path('ci/jiu-07149')
assets=root/'assets'
hashes={
 'INSTALL_PROMPT.md':'70d3e385c38c8098960f1f362438e23526d0e4008b83d23d511a67b78ba421a1',
 'UPDATE_PROMPT.md':'f07a74e2f7c8561afbe42fa8c7d4f78f33df029ea49611876ea9b85591ece030',
 'RELEASE.json':'2c2d3411f0255a12eb1dee5315dbdf4f1e604ab99111c632c967ae18f49cbf4d',
 'SHA256SUMS':'5ea611c3df7e454c5ee23f57b450448eb4c492cbb2b33930cb02df6bbd25bf02',
 'package-manifest.json':'dc970d6d52356372d1f62a69734789480557ec399bbccc119a52b7702050e3a3',
 'openahoy-0.7.149-macos-arm64.zip':'5d5f594f261bf55fcac078725b069caf401688972b0e71574df768af4bae4c99'}
def digest(data): return hashlib.sha256(data).hexdigest()
def request(url,method='GET',body=None,content_type='application/json',allow404=False):
    headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':content_type,'User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(url,data=body,headers=headers,method=method),timeout=180) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404: return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
bundle=base64.b64decode((root/'public.bundle.b64').read_bytes(),validate=False)
assert digest(bundle)=='184739226ad54e4e820f87abe7c9060a203704f937f904eb489125d2dad84166'
assert digest((root/'release-notes.md').read_bytes())=='d58a9caa4284cf7a89b08468d55dea1ee1449fe3c71cdd301a76ca3247118247'
with urllib.request.urlopen('https://rss-ai-media.oss-cn-beijing.aliyuncs.com/jiusera/releases/0.7.149/openahoy-0.7.149-macos-arm64.zip',timeout=180) as r: archive=r.read()
assert digest(archive)==hashes['openahoy-0.7.149-macos-arm64.zip'], 'OSS_HASH_MISMATCH'
assert request(base+'/git/ref/tags/'+tag,allow404=True) is None, 'TAG_OCCUPIED'
releases=request(base+'/releases?per_page=100')
assert not any(r['tag_name']==tag for r in releases), 'RELEASE_ALREADY_EXISTS'
current=request(base+'/git/ref/heads/main');assert current['object']['sha']==parent, 'PARENT_CHANGED'
tmp=pathlib.Path(os.environ['RUNNER_TEMP']); pack=tmp/'public.bundle';pack.write_bytes(bundle)
def git(*args,env=None):
    p=subprocess.run(['git',*args],env=env,capture_output=True)
    if p.returncode: print('GIT_FAILED',args[0],p.returncode,flush=True);raise SystemExit(1)
    return p.stdout.decode().strip()
git('fetch',str(pack),'refs/heads/codex/release-07149-public')
assert git('rev-parse','FETCH_HEAD')==source
assets.mkdir(parents=True, exist_ok=True)
for name,h in hashes.items():
    if name.endswith('.zip'): continue
    process=subprocess.run(['git','show',source+':'+name],capture_output=True,check=True)
    assert digest(process.stdout)==h, 'ASSET_HASH_MISMATCH '+name
    (assets/name).write_bytes(process.stdout)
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
body=json.dumps({'tag_name':tag,'target_commitish':source,'name':'Jiusera 0.7.149','body':(root/'release-notes.md').read_text(),'draft':True,'prerelease':False}).encode()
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
