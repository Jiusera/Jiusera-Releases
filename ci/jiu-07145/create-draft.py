"""One-use official public draft; never publishes or handles personal tokens."""
import base64, hashlib, json, os, pathlib, subprocess, sys, urllib.error, urllib.parse, urllib.request

repo='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REPOSITORY']==repo and os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07145-draft'
token=os.environ['GITHUB_TOKEN']
base='https://api.github.com/repos/'+repo
source='867ff8c99b750f26495aad60e3b88bbbf2966100'
parent='5d87209113b9e05b4cdab0c766d318ec674b7561'
ref='codex/jiu-07145-source'
tag='v0.7.145'
root=pathlib.Path('ci/jiu-07145')
assets=root/'assets'
hashes={
 'INSTALL_PROMPT.md':'42db3d41d85ea405a75c85dc3bad81b9478bde43aaaeaec3665485f1ad30995a',
 'UPDATE_PROMPT.md':'44399ed3861d68177fa8b6b4d99b1b68c3da1d736c2a689fc291a81bcbdd125a',
 'RELEASE.json':'2262dca3cba7bc630fe38a946081739d0727143de31eadd6d85ef4defe23ecd3',
 'SHA256SUMS':'42d964764ab0d5370be284aa1a98631cef72d6d3de6486e4597cd3de2dce2d63',
 'package-manifest.json':'fff109dea51761650b9407c2b05a03a5e86b26e7f2733d07b4bc1b7df4d13afc',
 'openahoy-0.7.145-macos-arm64.zip':'ee4021aaf95bb24954d665d3d2147a1246288f9a5a7304a14cd938b92a337ced'}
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
assert digest(bundle)=='da553f866ce7ff61e1d964a7845791ef26d0c8e6ef1e9969fe567d904d8e3d16'
assert digest((root/'release-notes.md').read_bytes())=='9ebba8f45bef272f8b23a6f8dbc82b52a62cc2e87da09fab87ddbdffbe8d5eac'
with urllib.request.urlopen('https://rss-ai-media.oss-cn-beijing.aliyuncs.com/jiusera/releases/0.7.145/openahoy-0.7.145-macos-arm64.zip',timeout=180) as r: archive=r.read()
assert digest(archive)==hashes['openahoy-0.7.145-macos-arm64.zip'], 'OSS_HASH_MISMATCH'
assert request(base+'/git/ref/tags/'+tag,allow404=True) is None, 'TAG_OCCUPIED'
releases=request(base+'/releases?per_page=100')
assert not any(r['tag_name']==tag for r in releases), 'RELEASE_ALREADY_EXISTS'
current=request(base+'/git/ref/heads/main');assert current['object']['sha']==parent, 'PARENT_CHANGED'
tmp=pathlib.Path(os.environ['RUNNER_TEMP']); pack=tmp/'public.bundle';pack.write_bytes(bundle)
def git(*args,env=None):
    p=subprocess.run(['git',*args],env=env,capture_output=True)
    if p.returncode: print('GIT_FAILED',args[0],p.returncode,flush=True);raise SystemExit(1)
    return p.stdout.decode().strip()
git('fetch',str(pack),'refs/heads/codex/release-07145-public')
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
body=json.dumps({'tag_name':tag,'target_commitish':source,'name':'Jiusera 0.7.145','body':(root/'release-notes.md').read_text(),'draft':True,'prerelease':False}).encode()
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
