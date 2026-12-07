"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07145-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='867ff8c99b750f26495aad60e3b88bbbf2966100'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='5d87209113b9e05b4cdab0c766d318ec674b7561'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07145-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.145',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/472727516')
assert r['draft'] and r['tag_name']=='v0.7.145' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'42db3d41d85ea405a75c85dc3bad81b9478bde43aaaeaec3665485f1ad30995a','UPDATE_PROMPT.md':'44399ed3861d68177fa8b6b4d99b1b68c3da1d736c2a689fc291a81bcbdd125a','RELEASE.json':'2262dca3cba7bc630fe38a946081739d0727143de31eadd6d85ef4defe23ecd3','SHA256SUMS':'42d964764ab0d5370be284aa1a98631cef72d6d3de6486e4597cd3de2dce2d63','package-manifest.json':'fff109dea51761650b9407c2b05a03a5e86b26e7f2733d07b4bc1b7df4d13afc','openahoy-0.7.145-macos-arm64.zip':'ee4021aaf95bb24954d665d3d2147a1246288f9a5a7304a14cd938b92a337ced'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.145.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='2e48fa589e987bdb7d33af7cdf231f9188f8d344765a48f8e59cf37cefee3975'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/472727516','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.145'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
