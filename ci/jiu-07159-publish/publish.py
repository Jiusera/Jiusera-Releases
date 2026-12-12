"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07159-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='49fe6a617c9214f9215514f2459b3275d09ee410'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='2834c6de3ff9a36d3b15749f1274d15c377c6840'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07159-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.159',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/479169088')
assert r['draft'] and r['tag_name']=='v0.7.159' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'e91af831236d6258920bb4689b72bb3f7a0366e4f11203c492656ed09b87b1c0','UPDATE_PROMPT.md':'0e7e93e6740d8e90ad046fe0d3a3b652a962e691bb5e7a1c2783d7db985c4e97','RELEASE.json':'f18b3742beb2e339b4518e0a10bfc994bb4a334e76cbd7775b69f25e4d3b2bd8','SHA256SUMS':'23df6e156dfe4f9df230b2159c09e472da39ed54610f76627d9838efe15f0567','package-manifest.json':'23120e01cdd101d7ef05ca0eb5fbe147ca9ee904a07f1567434b6fdce374c201','openahoy-0.7.159-macos-arm64.zip':'f6815dda6ca8a81bae14011bacec59ad6b0b0c4ae71b2276fb65cae0058d393b'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.159.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='0137c6d17c9ef489e292cb6e975288e47894d75886fa5b2d9ae1fc06a0b399bd'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/479169088','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.159'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
