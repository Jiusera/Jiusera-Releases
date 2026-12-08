"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07150-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='5a1a99e830b0c10db3481288f995bc7b6e8949ab'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='55ff76eddd358fbb91f1d5ca83fd5fe7f3800b05'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07150-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.150',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/473252293')
assert r['draft'] and r['tag_name']=='v0.7.150' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'8ec3d45d20d0ca71dcea8751abd490bd7fbd61e17ce41ef9fd12c4e551f9ca49','UPDATE_PROMPT.md':'585cfa062287f80063dca9a14ae4b3b1fbb2ac390d9e334db3cfc59711e79014','RELEASE.json':'b584fda72b803e95ad778cc4247b7b596328ae9575493715d43b84dd4647d101','SHA256SUMS':'1ab08bac94ab29dd967d155e471f26f141bd97ccd115203c92aada51695a9173','package-manifest.json':'8d76ad218b6adbb329a05ab9a6ac37c43ab08017f519690fccf8307994966d43','openahoy-0.7.150-macos-arm64.zip':'98684e095b249979917ded4d19d1fe6f6c161f07b9ba969984fe56fab8453a53'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.150.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='fc0528d54f1bc54870c5923499b340eb8127bdf296ff1c70124e644c50c07d07'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/473252293','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.150'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
