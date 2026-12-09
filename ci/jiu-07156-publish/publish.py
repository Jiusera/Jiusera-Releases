"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07156-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='e8697d6c9b3e1f8ea5dd139284a7c10d275af63a'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='b6d31bec7f3b5795f2ee34763eb83ac1b6d03d83'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07156-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.156',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/475321102')
assert r['draft'] and r['tag_name']=='v0.7.156' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'42990eb1c1faa68d7133bd53ebbb2115b84794e521cce41ad0142342e963af7b','UPDATE_PROMPT.md':'273f7534a6cb932a59e6880b3936723258788aa07abd1376cc96e15a5dcb0b35','RELEASE.json':'716599bfa0caac1c7dd87ee79986bd73d1c6c54f65ae74c72937ad9815f578b2','SHA256SUMS':'db70d897a77a1421c4bd3fc2eee3748e03bcebbf433a0e7f245ca1e2123c3d05','package-manifest.json':'8b090a7bf9f3fe786b7600352401b6d74613cefb56c67f81bfa145b750d33cb8','openahoy-0.7.156-macos-arm64.zip':'0d7137f86851f94c719a4f249bbfafdd18609947d153be07d99ebe64e91070e5'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.156.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='80bda79c60d55df1e13aef731faaff1fe93259ddc5597a4f1ef619aa0ab8fbf0'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/475321102','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.156'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
