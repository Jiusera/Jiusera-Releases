"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07155-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='b6d31bec7f3b5795f2ee34763eb83ac1b6d03d83'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='02505ed2c50f233a18cc9671af3dffe663a1b705'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07155-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.155',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/474251419')
assert r['draft'] and r['tag_name']=='v0.7.155' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'c8c91bfea1e0d1eb8e954e4370b839db55ca64fd714df4dc8691eafa730f5a68','UPDATE_PROMPT.md':'f7d2f537c0df0b6b571287ba20ecf179cada802f5d391b2b800eeba8b876fbed','RELEASE.json':'7c984cd80260a466fefbed773b4f0ff73d0eae91b5aa83a35945176dec24650b','SHA256SUMS':'20424741365bffd3e9df3436df26f4ebba6f9ae6fa4e3fd4f7885a783d9d584a','package-manifest.json':'5ac358db2732037237d459c8e65128a4b6096c150e20c8a68083d7a83f09631f','openahoy-0.7.155-macos-arm64.zip':'e7dc24e8056bedd487f26f7ec9a622cc9c5ac29bb508a88d9d8ef00938e7e41f'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.155.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='df4696f29ecd2701c040aa067fb5dece6b73aaea7283e6c7efd8aa1019a97ffb'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/474251419','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.155'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
