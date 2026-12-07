"""One-use official public draft; never publishes or handles personal tokens."""
import base64, hashlib, json, os, pathlib, subprocess, sys, urllib.error, urllib.parse, urllib.request

repo='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REPOSITORY']==repo and os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07143-draft'
token=os.environ['GITHUB_TOKEN']
base='https://api.github.com/repos/'+repo
source='04e54b86032a6b0908812686078588f9dac60982'
parent='f7c69c5c81b685f7df33239ef59263a0dfd6db22'
ref='codex/jiu-07143-source'
tag='v0.7.143'
root=pathlib.Path('ci/jiu-07143')
assets=root/'assets'
hashes={
 'INSTALL_PROMPT.md':'6e8ed7dc127b19ef5b1a3ff9f4559a3e8b52a552e45b8597cb6baf5bbec7a14a',
 'UPDATE_PROMPT.md':'bc8fea29f5591aa33267ea58476b9056d876fbce3e25bbb38fc744c68f10f446',
 'RELEASE.json':'1ca81eb4d21bf78d9cdf87385432764181a63f6ee385c843dd5b1b901ddee14e',
 'SHA256SUMS':'60c5dce6127a664d0bb54dcfa12491f2f27099cb6fb25b033f5fd4a399386145',
 'package-manifest.json':'e28801744818a15fd8054ada65b0f514dca2f6a5166a14b92ad866e293b9f0bb',
 'openahoy-0.7.143-macos-arm64.zip':'36eeaf9debed482dea7516cc3191e2426d1a67676c3c47454ece915379a28a19'}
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
assert digest(bundle)=='da52190e730f0d8e05f107494258e8d38d2c5ed0d73bc9036f4dc4ac967e4cb9'
assert digest((root/'release-notes.md').read_bytes())=='7b2308e27eef8f722f933427ec578d1b80fbe452de24d30be7c09848de734be3'
with urllib.request.urlopen('https://rss-ai-media.oss-cn-beijing.aliyuncs.com/jiusera/releases/0.7.143/openahoy-0.7.143-macos-arm64.zip',timeout=180) as r: archive=r.read()
assert digest(archive)==hashes['openahoy-0.7.143-macos-arm64.zip'], 'OSS_HASH_MISMATCH'
assert request(base+'/git/ref/tags/'+tag,allow404=True) is None, 'TAG_OCCUPIED'
releases=request(base+'/releases?per_page=100')
assert not any(r['tag_name']==tag for r in releases), 'RELEASE_ALREADY_EXISTS'
current=request(base+'/git/ref/heads/main');assert current['object']['sha']==parent, 'PARENT_CHANGED'
tmp=pathlib.Path(os.environ['RUNNER_TEMP']); pack=tmp/'public.bundle';pack.write_bytes(bundle)
def git(*args,env=None):
    p=subprocess.run(['git',*args],env=env,capture_output=True)
    if p.returncode: print('GIT_FAILED',args[0],p.returncode,flush=True);raise SystemExit(1)
    return p.stdout.decode().strip()
git('fetch',str(pack),'refs/heads/codex/release-07143-public')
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
body=json.dumps({'tag_name':tag,'target_commitish':source,'name':'Jiusera 0.7.143','body':(root/'release-notes.md').read_text(),'draft':True,'prerelease':False}).encode()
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
