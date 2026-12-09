import os,json,urllib.request,urllib.error
base='https://api.github.com/repos/Jiusera/Jiusera-Releases'
h={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],'Accept':'application/vnd.github+json','User-Agent':'Jiusera-audit'}
def get(path):
 try:
  with urllib.request.urlopen(urllib.request.Request(base+path,headers=h),timeout=30) as r:return json.load(r)
 except urllib.error.HTTPError as e:
  if e.code==404:return None
  raise
rows=get('/releases?per_page=100');print('AUDIT_RELEASES',json.dumps([{'id':x['id'],'tag':x['tag_name'],'draft':x['draft'],'assets':len(x['assets'])} for x in rows if x['tag_name']=='v0.7.156']))
for x in ['main','codex/jiu-07156-source']:
 v=get('/git/ref/heads/'+x);print('AUDIT_REF',x,None if v is None else v['object']['sha'])
v=get('/git/ref/tags/v0.7.156');print('AUDIT_TAG',None if v is None else v['object']['sha'])
