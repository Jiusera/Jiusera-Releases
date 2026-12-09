"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07157-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='9c10a7e7e08a492734e0968a526c6a3dcf059a5d'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='e8697d6c9b3e1f8ea5dd139284a7c10d275af63a'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07157-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.157',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/475631766')
assert r['draft'] and r['tag_name']=='v0.7.157' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'fa77dfaeb162dab3e5426713444aec43e3297af076d2097b18f1a0c724c98d14','UPDATE_PROMPT.md':'d490266d6fb5ca62852679cdd4b7be173297e6b48bce1714bf8ee41cf0c82906','RELEASE.json':'01453d245c18bb6f272cace7685ae9a90320a044d4c632f9e938ea01ee49b658','SHA256SUMS':'7006de659063b054b90c59e8e6f3331ec5aa50bb635c8877739d3962ab87039c','package-manifest.json':'10db07e1bc235f92f1f7ffdf1ce8c6267a07089766a9477d70c0a6a947850625','openahoy-0.7.157-macos-arm64.zip':'9561baa8b6a9f8fe1a7f5845278d486ececc6962ebe556dd88eb3b580aab8672'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.157.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='07577a6462fc801bf2027faea06269e22fe88b96856482f61b275451b045247f'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/475631766','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.157'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
