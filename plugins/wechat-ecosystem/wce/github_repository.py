"""Stable GitHub identities for the Jiusera owner and three renamed repositories."""
from dataclasses import dataclass
from http.client import HTTPException
import base64
import json
import re
import shutil
import subprocess
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


OWNER_ID = 355684321
OWNERS = ('Jiusera', 'OpenAhoy')


class RepositoryUnavailable(Exception):
    pass


@dataclass(frozen=True)
class Repository:
    id: int
    suffix: str

    @property
    def aliases(self):
        return tuple(f'{owner}/{prefix}-{self.suffix}' for owner in OWNERS for prefix in OWNERS)

    @property
    def preferred(self):
        return self.aliases[0]

    @property
    def endpoint(self):
        return f'repositories/{self.id}'

    def accepts(self, name):
        return isinstance(name,str) and name.lower() in {alias.lower() for alias in self.aliases}

    def read(self, path='', *, fetch=None):
        return (fetch or api_json)(self.endpoint+path)

    def resolve(self, *, fetch=None):
        response = self.read(fetch=fetch)
        owner = response.get('owner') if isinstance(response,dict) else None
        name = response.get('full_name') if isinstance(response,dict) else None
        if (not isinstance(owner,dict) or response.get('id') != self.id or owner.get('id') != OWNER_ID
                or not self.accepts(name) or not isinstance(owner.get('login'),str)
                or owner['login'].lower() != name.split('/',1)[0].lower()):
            raise RepositoryUnavailable()
        return name

    def contents(self, name, ref, *, fetch=None, limit=32768):
        if name not in ('RELEASE.json','package-manifest.json') or not re.fullmatch(
                r'(?:[0-9a-f]{40}|v[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9})',ref):
            raise RepositoryUnavailable()
        value = self.read(f'/contents/{name}?ref={ref}',fetch=fetch)
        if (not isinstance(value,dict) or value.get('path')!=name or value.get('encoding')!='base64'
                or type(value.get('size')) is not int or not 0<value['size']<=limit
                or not isinstance(value.get('content'),str)):
            raise RepositoryUnavailable()
        try:
            decoded = base64.b64decode(value['content'].replace('\n',''),validate=True)
        except ValueError:
            raise RepositoryUnavailable() from None
        if len(decoded)!=value['size']:
            raise RepositoryUnavailable()
        return decoded


RELEASE = Repository(1456144456,'Releases')
COMPATIBILITY = Repository(1449965686,'Distribution')
FEEDBACK = Repository(1454945188,'Feedback')


class RefuseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RepositoryUnavailable()


def _check_endpoint(endpoint):
    if not isinstance(endpoint,str) or not re.fullmatch(r'repositories/[0-9]+(?:/[A-Za-z0-9._/?=+-]+)?',endpoint):
        raise RepositoryUnavailable()


def authenticated_json(endpoint):
    _check_endpoint(endpoint)
    cli = shutil.which('gh')
    if not cli:
        raise RepositoryUnavailable()
    try:
        process = subprocess.run([cli,'api','--hostname','github.com',endpoint],
                                 stdin=subprocess.DEVNULL,capture_output=True,timeout=20)
        if process.returncode or len(process.stdout)>2*1024*1024:
            raise RepositoryUnavailable()
        value=json.loads(process.stdout)
    except (OSError,subprocess.SubprocessError,ValueError,RecursionError):
        raise RepositoryUnavailable() from None
    if not isinstance(value,dict):
        raise RepositoryUnavailable()
    return value


def api_json(endpoint):
    _check_endpoint(endpoint)
    request = Request('https://api.github.com/'+endpoint,headers={'Accept':'application/vnd.github+json',
        'User-Agent':'Jiusera Update','Cache-Control':'no-cache, max-age=0','Pragma':'no-cache'})
    try:
        with build_opener(RefuseRedirect()).open(request,timeout=8) as response:
            raw=response.read(2*1024*1024+1)
        if len(raw)>2*1024*1024:
            raise RepositoryUnavailable()
        value=json.loads(raw)
    except HTTPError as error:
        # Same GitHub resource and identity, using the existing official CLI
        # for the authenticated quota only. A permission or redirect failure
        # is never routed to a different repository.
        exhausted = error.code in (403,429) and error.headers.get('X-RateLimit-Remaining') == '0'
        error.close()
        if exhausted:
            return authenticated_json(endpoint)
        raise RepositoryUnavailable() from None
    except (OSError,HTTPException,ValueError,RecursionError):
        raise RepositoryUnavailable() from None
    if not isinstance(value,dict):
        raise RepositoryUnavailable()
    return value


def market_repository(source):
    if not isinstance(source,str):
        raise RepositoryUnavailable()
    shorthand=source.removeprefix('https://github.com/').removesuffix('.git')
    for repository in (RELEASE,COMPATIBILITY):
        if repository.accepts(shorthand):
            return repository
    raise RepositoryUnavailable()
