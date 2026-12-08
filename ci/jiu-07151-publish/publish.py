"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07151-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='133b9f398a3851805198f73cf8887bd6919aa321'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='5a1a99e830b0c10db3481288f995bc7b6e8949ab'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07151-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.151',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/473344376')
assert r['draft'] and r['tag_name']=='v0.7.151' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'ae8797e053ffd02478b358237111c8ddaee4a44096cf8a352ca2ca69309f569f','UPDATE_PROMPT.md':'f5e2160665d1127e3578230d20ebfd3e2c4ad604831007ea4a92b00bc23fcacc','RELEASE.json':'7264ba3184c78a730ee0243e712e9fc86ee0e4f11d6d89ed0b7d6ee0e210b3ee','SHA256SUMS':'ec4614c7a77f39ea1d756a463d0e5d5961fb41e7b8909d090b83daef6f2bb0c1','package-manifest.json':'031d2762b3870e377126722f8552a4a26cd19b576b719da78669dd582c58c3d6','openahoy-0.7.151-macos-arm64.zip':'94f7ba62b9ef9ef75e23f00c250729ed204cbf5cab0f1d57371b17552a8d4b06'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.151.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='e0a1ffc33074aa81e5a108b3152dbc098f33706426b1ce67adfc7e7cfd90c158'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/473344376','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.151'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
