"""Read local Codex project assignments via the app-server metadata API."""
from uuid import UUID

from .contracts import WCEError


def valid_id(value):
    try:
        return isinstance(value, str) and str(UUID(value)) == value
    except ValueError:
        return False


def local_directory():
    """No project catalog has been supplied by the active desktop MCP host."""
    raise WCEError('CODEX_DIRECTORY_UNAVAILABLE')


class Directory:
    def __init__(self, rpc):
        self.rpc = rpc

    def rows(self, method, params):
        cursor = None
        for _ in range(64):
            page = self.rpc(method,dict(params,limit=100,cursor=cursor))
            yield from page['data']
            cursor = page.get('nextCursor')
            if not cursor:
                return
        raise WCEError('CODEX_DIRECTORY_INCOMPLETE')

    def projects(self):
        # Local project/list has no account filter. Offer only projects for which
        # the active account can see a member through the account-scoped index.
        projects = []
        for p in self.rows('project/list',{}):
            if not valid_id(p.get('id')):
                continue
            page = self.rpc('thread/list',{'projectId':p['id'],'currentAccountOnly':True,
                                 'useStateDbOnly':True,'archived':False,'limit':1})
            if any(t.get('projectId')==p['id'] for t in page['data']):
                projects.append({'id':p['id'],'name':p['name']})
        return projects

    def threads(self, project=None, ids=None):
        query = dict(currentAccountOnly=True,useStateDbOnly=True,archived=False)
        if project:
            query['projectId'] = project
        if ids is not None:
            query['includedThreadIds'] = ids
        return [{'id':t['id'],'name':t.get('name') or t['id'],'project':t['projectId']}
                for t in self.rows('thread/list',query)
                if valid_id(t.get('id')) and (t.get('projectId') is None or valid_id(t['projectId']))
                and (not project or t['projectId']==project) and (ids is None or t['id'] in ids)]
