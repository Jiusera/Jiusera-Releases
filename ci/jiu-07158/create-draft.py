"""One-use official public draft; never publishes or handles personal tokens."""
import base64, hashlib, json, os, pathlib, subprocess, sys, urllib.error, urllib.parse, urllib.request

repo='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REPOSITORY']==repo and os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07158-draft'
token=os.environ['GITHUB_TOKEN']
base='https://api.github.com/repos/'+repo
source='2834c6de3ff9a36d3b15749f1274d15c377c6840'
parent='9c10a7e7e08a492734e0968a526c6a3dcf059a5d'
ref='codex/jiu-07158-source'
tag='v0.7.158'
root=pathlib.Path('ci/jiu-07158')
assets=root/'assets'
hashes={
 'INSTALL_PROMPT.md':'6f43819ca2f66d89d55cf7351d58bfdb6f8514cee8fc66f10400b2729da346d2',
 'UPDATE_PROMPT.md':'56ecc3195bc2e23bde7d01bc0b8985d66c4a803770cef3c155aa37f28f81f28f',
 'RELEASE.json':'15d9b516c6bbc10809d617aea38db46d03bcbc8ff9dbbba95c24263bae26a23f',
 'SHA256SUMS':'fd7bdef171bed5ccf004805c6be6c1eb69cc468a322533c44bfbe0dba6683f51',
 'package-manifest.json':'1c4450dad2d52b2fcd27c82023d900be2862557b3040a4b67238a329b08a519c',
 'openahoy-0.7.158-macos-arm64.zip':'e120ca2f565333e3a94716f4e4c1142ce50efa858fba5a75b453eb5c69b3c096'}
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
assert digest(bundle)=='8ea019c4aba35618ab4bb8afd6f34fdfcfe8877892be84f96a7aa0de7297cdae'
assert digest((root/'release-notes.md').read_bytes())=='0b228b94076b0ce9e436d214bfd26f15cf498539cf8363ffc25bba7893e3e887'
with urllib.request.urlopen('https://rss-ai-media.oss-cn-beijing.aliyuncs.com/jiusera/releases/0.7.158/openahoy-0.7.158-macos-arm64.zip',timeout=180) as r: archive=r.read()
assert digest(archive)==hashes['openahoy-0.7.158-macos-arm64.zip'], 'OSS_HASH_MISMATCH'
assert request(base+'/git/ref/tags/'+tag,allow404=True) is None, 'TAG_OCCUPIED'
releases=request(base+'/releases?per_page=100')
assert not any(r['tag_name']==tag for r in releases), 'RELEASE_ALREADY_EXISTS'
current=request(base+'/git/ref/heads/main');assert current['object']['sha']==parent, 'PARENT_CHANGED'
tmp=pathlib.Path(os.environ['RUNNER_TEMP']); pack=tmp/'public.bundle';pack.write_bytes(bundle)
def git(*args,env=None):
    p=subprocess.run(['git',*args],env=env,capture_output=True)
    if p.returncode: print('GIT_FAILED',args[0],p.returncode,flush=True);raise SystemExit(1)
    return p.stdout.decode().strip()
git('fetch',str(pack),'refs/heads/codex/release-07158-public')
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
body=json.dumps({'tag_name':tag,'target_commitish':source,'name':'Jiusera 0.7.158','body':(root/'release-notes.md').read_text(),'draft':True,'prerelease':False}).encode()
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
