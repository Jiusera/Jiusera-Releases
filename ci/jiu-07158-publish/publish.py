"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07158-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='2834c6de3ff9a36d3b15749f1274d15c377c6840'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='9c10a7e7e08a492734e0968a526c6a3dcf059a5d'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07158-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.158',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/475759319')
assert r['draft'] and r['tag_name']=='v0.7.158' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'6f43819ca2f66d89d55cf7351d58bfdb6f8514cee8fc66f10400b2729da346d2','UPDATE_PROMPT.md':'56ecc3195bc2e23bde7d01bc0b8985d66c4a803770cef3c155aa37f28f81f28f','RELEASE.json':'15d9b516c6bbc10809d617aea38db46d03bcbc8ff9dbbba95c24263bae26a23f','SHA256SUMS':'fd7bdef171bed5ccf004805c6be6c1eb69cc468a322533c44bfbe0dba6683f51','package-manifest.json':'1c4450dad2d52b2fcd27c82023d900be2862557b3040a4b67238a329b08a519c','openahoy-0.7.158-macos-arm64.zip':'e120ca2f565333e3a94716f4e4c1142ce50efa858fba5a75b453eb5c69b3c096'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.158.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='256175cb8e2eb83e12302768515507930860aa390881d873dde0dbb517a9c673'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/475759319','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.158'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
