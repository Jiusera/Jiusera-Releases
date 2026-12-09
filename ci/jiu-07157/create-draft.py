"""One-use official public draft; never publishes or handles personal tokens."""
import base64, hashlib, json, os, pathlib, subprocess, sys, urllib.error, urllib.parse, urllib.request

repo='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REPOSITORY']==repo and os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07157-draft'
token=os.environ['GITHUB_TOKEN']
base='https://api.github.com/repos/'+repo
source='9c10a7e7e08a492734e0968a526c6a3dcf059a5d'
parent='e8697d6c9b3e1f8ea5dd139284a7c10d275af63a'
ref='codex/jiu-07157-source'
tag='v0.7.157'
root=pathlib.Path('ci/jiu-07157')
assets=root/'assets'
hashes={
 'INSTALL_PROMPT.md':'fa77dfaeb162dab3e5426713444aec43e3297af076d2097b18f1a0c724c98d14',
 'UPDATE_PROMPT.md':'d490266d6fb5ca62852679cdd4b7be173297e6b48bce1714bf8ee41cf0c82906',
 'RELEASE.json':'01453d245c18bb6f272cace7685ae9a90320a044d4c632f9e938ea01ee49b658',
 'SHA256SUMS':'7006de659063b054b90c59e8e6f3331ec5aa50bb635c8877739d3962ab87039c',
 'package-manifest.json':'10db07e1bc235f92f1f7ffdf1ce8c6267a07089766a9477d70c0a6a947850625',
 'openahoy-0.7.157-macos-arm64.zip':'9561baa8b6a9f8fe1a7f5845278d486ececc6962ebe556dd88eb3b580aab8672'}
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
assert digest(bundle)=='e794659915f40410749f2738518d8f7d8450a1e95c9d4e6c5ad91b3903809b9b'
assert digest((root/'release-notes.md').read_bytes())=='aeca85029ed809269964bc68d77dac093c70317fe2715975fd0bde667e0c46aa'
with urllib.request.urlopen('https://rss-ai-media.oss-cn-beijing.aliyuncs.com/jiusera/releases/0.7.157/openahoy-0.7.157-macos-arm64.zip',timeout=180) as r: archive=r.read()
assert digest(archive)==hashes['openahoy-0.7.157-macos-arm64.zip'], 'OSS_HASH_MISMATCH'
assert request(base+'/git/ref/tags/'+tag,allow404=True) is None, 'TAG_OCCUPIED'
releases=request(base+'/releases?per_page=100')
assert not any(r['tag_name']==tag for r in releases), 'RELEASE_ALREADY_EXISTS'
current=request(base+'/git/ref/heads/main');assert current['object']['sha']==parent, 'PARENT_CHANGED'
tmp=pathlib.Path(os.environ['RUNNER_TEMP']); pack=tmp/'public.bundle';pack.write_bytes(bundle)
def git(*args,env=None):
    p=subprocess.run(['git',*args],env=env,capture_output=True)
    if p.returncode: print('GIT_FAILED',args[0],p.returncode,flush=True);raise SystemExit(1)
    return p.stdout.decode().strip()
git('fetch',str(pack),'refs/heads/codex/release-07157-public')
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
body=json.dumps({'tag_name':tag,'target_commitish':source,'name':'Jiusera 0.7.157','body':(root/'release-notes.md').read_text(),'draft':True,'prerelease':False}).encode()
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
