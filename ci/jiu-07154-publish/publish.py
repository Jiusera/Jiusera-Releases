"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07154-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='02505ed2c50f233a18cc9671af3dffe663a1b705'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='20a41aabb86c483cf5e10e4a6b590cd52d22c284'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07154-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.154',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/474137802')
assert r['draft'] and r['tag_name']=='v0.7.154' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'c0815a6ddb50e39eb6e2ba66b735491e4676e74ce25cca6088a1a0fb26e11d55','UPDATE_PROMPT.md':'62be5ad0e0a5efe22cf34fa630fbf928baf5d0abd5e93ed2839ea8cab5e440a5','RELEASE.json':'ac1ab2e3bbba13a3fd3570ffda6fcfb1ddd589ad9ae4cfab9f502bb2e4a0f2b5','SHA256SUMS':'e07dda780523f026dda1c9dc8f487098259681e070168d7b2d47457935dc1b21','package-manifest.json':'4976b69a9f3bb5c9e1eb77cb8af6d8b117bb9b7fb77ef49b10d0d785eda0162b','openahoy-0.7.154-macos-arm64.zip':'5ded4d5611aa597bf2c08b2e8a13007bb15d353143886541eb515740e8aa370d'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.154.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='05e3afe1d20033bd4dccbc39e8135d477f58ea0353af10b576862962c7fc8e12'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/474137802','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.154'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
