"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07148-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='3fc25a27e4a1003fa869a3d6c5f76bba1f0443e3'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='89ebeac2ce7b869c804bb1983c5d0fb37c572324'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07148-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.148',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/472928012')
assert r['draft'] and r['tag_name']=='v0.7.148' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'e6d5fe96e2d609dc66ee499f1a8f38106004fcb42bb92f1f0774c9f3883f3702','UPDATE_PROMPT.md':'a584e97f9165152b0d5dfdf401c4913bb3219ed5f9832f6a714cf9521acf77fc','RELEASE.json':'133c6c4f45d70b6c3b9d8b68705a17f8714a6ffbfdb25c1f1d2d07b4e5c1dd74','SHA256SUMS':'934e7701a7e83d13df41e30d1bc0171eae0c3ed12e881487e480075bacfebd90','package-manifest.json':'644b38c453d94f37909b3c3c20ca795a74254c361763fab7cf197fc6c517510a','openahoy-0.7.148-macos-arm64.zip':'18e4c3d7a9d0a0005ad77b6605a2e1ec2a4c80a952ad3d960f94c999f7563657'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.148.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='c625e14a355f2efab0dc4ace0f0085d2c35555c9c27fef6aebd72c102529397d'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/472928012','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.148'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
