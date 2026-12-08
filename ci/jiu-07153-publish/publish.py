"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07153-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='20a41aabb86c483cf5e10e4a6b590cd52d22c284'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='ee3eed212376575bc5c16aa8c3ce43e402071f59'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07153-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.153',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/474055272')
assert r['draft'] and r['tag_name']=='v0.7.153' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'e71142c70f12b23f0f4de5e4a02c11e4d19d02f15af5a4747dbab1f5552017fb','UPDATE_PROMPT.md':'db06b534f5bfcb34797ea75616dd3f2b8266e0d69f06955b7649a98309e94a1a','RELEASE.json':'8329e964aad9c1df4edfab553a88b5f9322a5e22edda727c86d3abc3927ae0d8','SHA256SUMS':'e4e0e266abd32e37d7ec61b43e7da434035fe229389624ba61504ac684cdbd9b','package-manifest.json':'04c359f2c1782dc8cd1364bbbe50f915e5c7232860a19ccb5f86f378f4d1909d','openahoy-0.7.153-macos-arm64.zip':'4ac44e031eecd6eaf499e0149740b2e5d4db021c6949012c554e5c783dacebb8'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.153.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='d445ce57573a0c7015fed620cbc138ca173edc1585583a37cf1c22fea0df3abf'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/474055272','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.153'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
