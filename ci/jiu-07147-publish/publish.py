"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07147-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='89ebeac2ce7b869c804bb1983c5d0fb37c572324'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='d9d0f0615f8ea7a2a3a8f515d3134bf2baa87119'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07147-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.147',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/472866679')
assert r['draft'] and r['tag_name']=='v0.7.147' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'e218ce21aa4aa7eec10b30807fc95f5302335cd08bced19f632a1807bb68e24e','UPDATE_PROMPT.md':'4ed158685bff1dd7437ba1675bf46b368b407527844352ba51678e2f04e2c983','RELEASE.json':'a0535732b45e453528a89580ffd9f598969f3160d89be4193acabf590c339501','SHA256SUMS':'8075b3e5215c9a5906fbd9a6fff24c1a2deb77bfd6be39a0bdc6e2edaff2753f','package-manifest.json':'7ee37db00e27a70f51a5fa326f100da5675abf7ce000d147d5e4e7dbb582d4f9','openahoy-0.7.147-macos-arm64.zip':'e89a7e4759a89e0f64b8323bfcebe1b04ff5ed17acfd3d2d93bf53317ff109f4'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.147.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='6c90e414c73b44bd53db31681af1141459c5736dbcefc99d97be8724e2cb48f7'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/472866679','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.147'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
