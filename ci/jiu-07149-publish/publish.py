"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07149-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='55ff76eddd358fbb91f1d5ca83fd5fe7f3800b05'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='3fc25a27e4a1003fa869a3d6c5f76bba1f0443e3'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07149-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.149',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/473218261')
assert r['draft'] and r['tag_name']=='v0.7.149' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'70d3e385c38c8098960f1f362438e23526d0e4008b83d23d511a67b78ba421a1','UPDATE_PROMPT.md':'f07a74e2f7c8561afbe42fa8c7d4f78f33df029ea49611876ea9b85591ece030','RELEASE.json':'2c2d3411f0255a12eb1dee5315dbdf4f1e604ab99111c632c967ae18f49cbf4d','SHA256SUMS':'5ea611c3df7e454c5ee23f57b450448eb4c492cbb2b33930cb02df6bbd25bf02','package-manifest.json':'dc970d6d52356372d1f62a69734789480557ec399bbccc119a52b7702050e3a3','openahoy-0.7.149-macos-arm64.zip':'5d5f594f261bf55fcac078725b069caf401688972b0e71574df768af4bae4c99'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.149.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='651ce0314e8a793cc6376728c36a7d81aeb35c854f7661abbeaa90e2bd566967'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/473218261','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.149'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
