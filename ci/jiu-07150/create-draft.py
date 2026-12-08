"""One-use official public draft; never publishes or handles personal tokens."""
import base64, hashlib, json, os, pathlib, subprocess, sys, urllib.error, urllib.parse, urllib.request

repo='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REPOSITORY']==repo and os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07150-draft'
token=os.environ['GITHUB_TOKEN']
base='https://api.github.com/repos/'+repo
source='5a1a99e830b0c10db3481288f995bc7b6e8949ab'
parent='55ff76eddd358fbb91f1d5ca83fd5fe7f3800b05'
ref='codex/jiu-07150-source'
tag='v0.7.150'
root=pathlib.Path('ci/jiu-07150')
assets=root/'assets'
hashes={
 'INSTALL_PROMPT.md':'8ec3d45d20d0ca71dcea8751abd490bd7fbd61e17ce41ef9fd12c4e551f9ca49',
 'UPDATE_PROMPT.md':'585cfa062287f80063dca9a14ae4b3b1fbb2ac390d9e334db3cfc59711e79014',
 'RELEASE.json':'b584fda72b803e95ad778cc4247b7b596328ae9575493715d43b84dd4647d101',
 'SHA256SUMS':'1ab08bac94ab29dd967d155e471f26f141bd97ccd115203c92aada51695a9173',
 'package-manifest.json':'8d76ad218b6adbb329a05ab9a6ac37c43ab08017f519690fccf8307994966d43',
 'openahoy-0.7.150-macos-arm64.zip':'98684e095b249979917ded4d19d1fe6f6c161f07b9ba969984fe56fab8453a53'}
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
assert digest(bundle)=='e01df46007d5682e7e934995b2d9a053e4e109e459337c202896cee740808276'
assert digest((root/'release-notes.md').read_bytes())=='6366447065f1b4266a0dc3f76861b1409fa4bd5248d1296d71625b3519fa72d5'
with urllib.request.urlopen('https://rss-ai-media.oss-cn-beijing.aliyuncs.com/jiusera/releases/0.7.150/openahoy-0.7.150-macos-arm64.zip',timeout=180) as r: archive=r.read()
assert digest(archive)==hashes['openahoy-0.7.150-macos-arm64.zip'], 'OSS_HASH_MISMATCH'
assert request(base+'/git/ref/tags/'+tag,allow404=True) is None, 'TAG_OCCUPIED'
releases=request(base+'/releases?per_page=100')
assert not any(r['tag_name']==tag for r in releases), 'RELEASE_ALREADY_EXISTS'
current=request(base+'/git/ref/heads/main');assert current['object']['sha']==parent, 'PARENT_CHANGED'
tmp=pathlib.Path(os.environ['RUNNER_TEMP']); pack=tmp/'public.bundle';pack.write_bytes(bundle)
def git(*args,env=None):
    p=subprocess.run(['git',*args],env=env,capture_output=True)
    if p.returncode: print('GIT_FAILED',args[0],p.returncode,flush=True);raise SystemExit(1)
    return p.stdout.decode().strip()
git('fetch',str(pack),'refs/heads/codex/release-07150-public')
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
body=json.dumps({'tag_name':tag,'target_commitish':source,'name':'Jiusera 0.7.150','body':(root/'release-notes.md').read_text(),'draft':True,'prerelease':False}).encode()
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
