"""Publish one previously verified public draft; no personal credentials."""
import hashlib,json,os,urllib.error,urllib.request,subprocess,pathlib
assert os.environ['GITHUB_REPOSITORY']=='Jiusera/Jiusera-Releases'
assert os.environ['GITHUB_REF']=='refs/heads/codex/jiu-release-07152-publish'
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
token=os.environ['GITHUB_TOKEN']
source='ee3eed212376575bc5c16aa8c3ce43e402071f59'
def github(path,method='GET',body=None,allow404=False):
    h={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json','User-Agent':'Jiusera-release'}
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=body,headers=h,method=method),timeout=30) as r:return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if allow404 and e.code==404:return None
        print('GITHUB_HTTP_ERROR',e.code,flush=True);raise SystemExit(1)
parent='133b9f398a3851805198f73cf8887bd6919aa321'
assert github('/git/ref/heads/main')['object']['sha']==parent
assert github('/git/ref/heads/codex/jiu-07152-source')['object']['sha']==source
tag=github('/git/ref/tags/v0.7.152',allow404=True)
assert tag is None or tag['object']['sha']==source
r=github('/releases/473835127')
assert r['draft'] and r['tag_name']=='v0.7.152' and r['target_commitish']==source
expected={'INSTALL_PROMPT.md':'aae047994be49c9cc2ba7a46792c9e928cdc08255d0260d28ff94ea68029455f','UPDATE_PROMPT.md':'b21e405f202093ac70f5ead40ab9925847725698c7b40a9cdee5c67cad952485','RELEASE.json':'cdf85db520fe4852e2056d1f8fa5a02a16bc7d73f1845ba6040c3520020ec435','SHA256SUMS':'94d45c750a88fd3c0030102250c2ba523e4a4552a48ece07bf123ea5f0c3556c','package-manifest.json':'d6e55898306cbcad2590f3c91dccc02c0808397941c16eeecf4a51080a953bfb','openahoy-0.7.152-macos-arm64.zip':'75ee109fa44c3d30cfa6dd077bd50777b13552ffe76e3c2a5a6f9665c27dab97'}
assert len(r['assets'])==len(expected)
assert {a['name']:a.get('digest') for a in r['assets']}=={k:'sha256:'+v for k,v in expected.items()}
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/stable.json',timeout=25) as q: stable=q.read()
with urllib.request.urlopen('https://www.readysteadysound.com/jiusera/updates/releases/0.7.152.json',timeout=25) as q: fixed=q.read()
assert stable==fixed and hashlib.sha256(stable).hexdigest()=='bb88ef008c5b7b91f0f93bb89fac0e6185d825c23ab48edb83a58c58b680265f'
assert subprocess.run(['git','merge-base','--is-ancestor',parent,source]).returncode==0
askpass=pathlib.Path(os.environ['RUNNER_TEMP'])/'jiu-askpass'
askpass.write_text('#!/bin/sh\ncase "$1" in *sername*) printf "%s" x-access-token;; *) printf "%s" "$GITHUB_TOKEN";; esac\n')
askpass.chmod  (0o700)
env=dict(os.environ,GIT_ASKPASS=str(askpass),GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
p=subprocess.run(['git','-c','credential.helper=','push','https://github.com/Jiusera/Jiusera-Releases.git',source+':refs/heads/main'],env=env,capture_output=True)
assert p.returncode==0, 'NORMAL_FAST_FORWARD_FAILED'
assert github('/git/ref/heads/main')['object']['sha']==source
published=github('/releases/473835127','PATCH',json.dumps({'draft':False,'make_latest':'true'}).encode())
assert not published['draft'] and published['tag_name']=='v0.7.152'
print('PUBLIC_RELEASE_PUBLISHED',published['id'],flush=True)
