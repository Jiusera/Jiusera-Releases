"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07146-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='d9d0f0615f8ea7a2a3a8f515d3134bf2baa87119'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='867ff8c99b750f26495aad60e3b88bbbf2966100'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07146-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.146',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/472805494')
assert r['draft'] and r['tag_name']=='v0.7.146' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'8f0646e7963edd1c908546cac60662bd608df55908962f9c4c5505a5c0e6860b','UPDATE_PROMPT.md':'a1400c33c96c1854399483ce31b0469948c57cdecd057a643fa25c863c3b5d96','RELEASE.json':'17a7c316f38f891195d7ebaa3e833d2eecc5f485f3d6b678f3a4a97f2ac78be5','SHA256SUMS':'79c4ed001e55d61cd0f66be5df4be87e27038f362b7d59f05140ffffe95376e9','package-manifest.json':'058b2498a610a08112a3f39b6f49508268260ae96045213853e16dc8beb3a9c0','openahoy-0.7.146-macos-arm64.zip':'ee032ed2e299c5eee1e0f75bac8f26f99d29076e550ceb119071932a3eea7a1f'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.146.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='c3b868545d15f03c06af5ae9a63b427b5845f101871cb2bf5146d0f991b2af78'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/472805494','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.146'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
