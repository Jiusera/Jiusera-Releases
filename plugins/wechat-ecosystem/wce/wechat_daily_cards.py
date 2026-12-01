"""Same-account native cards served by the normal Jiusera MCP host."""
from dataclasses import dataclass
from pathlib import Path
from secrets import token_urlsafe
from time import monotonic

from . import wechat_authorized_drafts as drafts, wechat_codex_scope as scope
from . import wechat_daily_group_card as groups, wechat_managed_write as writes
from . import wechat_production_target as targets
from .contracts import WCEError
from .prepared_contracts import strict_validate
from .tools import schema

SETUP = 'own.wechat.daily.setup'
SETUP_CLICK = 'wce.ui.daily.scope'
SETUP_URI = 'ui://jiusera-wx-daily/account-scope.html'
HTML_MIME = 'text/html;profile=mcp-app'
ACCOUNT = schema({'connection_id': drafts.CONNECTION})
CLICK = schema({'action':{'type':'string','enum':['associate','choose']},'handle':groups.HANDLE,
                'expected_revision':{'type':'integer','minimum':0}}, {'production_id':targets.ID})
ROOT = Path(__file__).resolve().parents[1]/'assets/wechat-daily'
DESCRIPTORS = [
    *groups.TOOLS,
    {'name':SETUP,'title':'关联公众号与当前 Codex 对话',
     'description':'Open the native association card for one selected managed account. The user chooses within that card.',
     'inputSchema':ACCOUNT,'_meta':{'ui':{'resourceUri':SETUP_URI}}},
    {'name':SETUP_CLICK,'description':'Explicit action in the open account scope card.',
     'inputSchema':CLICK,'_meta':{'ui':{'visibility':['app']}}},
]
TOOLS = frozenset(item['name'] for item in DESCRIPTORS)
RESOURCES = [
    {'uri': groups.URI, 'name':'公众号八篇组稿与微信预览','mimeType':HTML_MIME},
    {'uri': SETUP_URI, 'name':'公众号与 Codex 对话','mimeType':HTML_MIME},
]


def read_resource(uri):
    filename={groups.URI:'preview.html',SETUP_URI:'setup.html'}.get(uri)
    if not filename:
        return None
    html=(ROOT/filename).read_text()
    return {'contents':[{'uri':uri,'mimeType':HTML_MIME,
                         'text':html.replace('/* host bridge */',(ROOT/'panel-bridge.js').read_text())}]}


@dataclass
class Review:
    registry: object
    product: object
    binding: object
    review_ref: str
    preview_challenge: tuple | None = None


@dataclass
class Panel:
    thread: str
    account: str
    generation: int
    expires: float
    review: Review | None = None


class Cards:
    def __init__(self, product, registry):
        self.product=product
        self.registry=registry
        self.binding=product.component_binding
        self.panels={}

    def account(self, cid, *, group):
        permissions=frozenset((7,)) if group else None
        linked=drafts.account(self.binding,self.product,cid,permissions)
        row=next((r for r in self.binding.overview() if r['connection_id']==cid),{})
        name=row.get('presentation',{}).get('display_name')
        return linked, name if isinstance(name,str) and 0<len(name)<=256 else '公众号'

    def scope_state(self,cid,name):
        current=scope.manage(self.registry,{'action':'read','connection_id':cid})
        try:
            scope.require_source(self.registry,cid)
            associated=True
        except WCEError:
            associated=False
        return {'account_name':name,'revision':current['revision'],'associated':associated,
                'existing_rule':bool(current['rule']),'pending':[p['production_id'] for p in current['pending_productions']]}

    def issue(self, cid, generation, review):
        thread=scope.caller.get()
        now=monotonic()
        self.panels={key:p for key,p in self.panels.items() if p.expires>now}
        if len(self.panels)>=128:
            self.panels.pop(next(iter(self.panels)))
        key=token_urlsafe(32)
        self.panels[key]=Panel(thread,cid,generation,now+3600,review)
        return key

    def call(self,name,args):
        thread=scope.caller.get()
        if not thread:
            raise WCEError('CODEX_CURRENT_CHAT_REQUIRED')
        if name==groups.BATCH:
            strict_validate(args,groups.BATCH_SCHEMA)
            return self.product.call(writes.TOOL,{'action':'create',**args}),None

        if name in (SETUP,groups.OPEN):
            is_group=name==groups.OPEN
            strict_validate(args,groups.OPEN_SCHEMA if is_group else ACCOUNT)
            cid=args['connection_id']
            if is_group:
                scope.require_source(self.registry,cid)
            linked,title=self.account(cid,group=is_group)
            gen=linked['generation']
            if is_group:
                review=Review(self.registry,self.product,self.binding,args['draft_ref'])
                data=groups.card(review,cid,gen,review.review_ref,{'action':'open'})
            else:
                review=None
                data=self.scope_state(cid,title)
            return {**data,'account_name':title},self.issue(cid,gen,review)

        is_group=name==groups.CLICK
        spec=groups.FORMS.get(args.get('action')) if is_group else CLICK
        if spec is None:
            raise WCEError('INVALID_TOOL_ARGUMENTS')
        strict_validate(args,spec)
        panel=self.panels.get(args['handle'])
        if (not panel or panel.thread!=thread or panel.expires<=monotonic()
                or bool(panel.review)!=is_group):
            raise WCEError('OPEN_DAILY_ACCOUNT_SETTINGS')
        cid,gen=panel.account,panel.generation
        linked,title=self.account(cid,group=is_group)
        if linked['generation']!=gen:
            raise WCEError('GRANT_CHANGED')
        if is_group:
            scope.require_source(self.registry,cid)
            return groups.card(panel.review,cid,gen,panel.review.review_ref,args)|{'account_name':title},None

        state=self.scope_state(cid,title)
        if state['revision']!=args['expected_revision']:
            raise WCEError('CODEX_SCOPE_CHANGED_RELOAD')
        base={'connection_id':cid,'expected_revision':state['revision']}
        if args['action']=='associate' and 'production_id' not in args:
            if state['existing_rule']:
                raise WCEError('CODEX_EXISTING_SCOPE_REVIEW_REQUIRED')
            _,_,me,verified=scope.catalog(thread,None)
            rule={'mode':'threads','project_id':me['project'],'thread_ids':[thread]} if verified else {'mode':'current'}
            scope.manage(self.registry,{**base,'action':'save',**rule})
        elif args['action']=='choose' and args.get('production_id') in state['pending']:
            scope.manage(self.registry,{**base,'action':'choose_target','production_id':args['production_id']})
        else:
            raise WCEError('INVALID_TOOL_ARGUMENTS')
        return self.scope_state(cid,title),None

    def resolve_target(self,args):
        from .wechat_default_broadcast import begin_batch
        from .own_production_rules_protocol import production_snapshot
        strict_validate(args,targets.SPEC)

        snapshot=None
        def read_rules(cid):
            try:
                return production_snapshot(self.registry,cid)
            except (WCEError,OSError):
                return {'state':'RULES_UNAVAILABLE','connection_id':cid,'preferences_only':True}

        def on_new(source,batch):
            nonlocal snapshot
            cid=source['connection_id']
            snapshot=read_rules(cid)
            if snapshot.get('broadcast_grouping')!='full_eight' or not cid.startswith('wechat-authorized-'):
                return
            try:
                with scope.authorized_write(self.registry,cid):
                    linked=drafts.account(self.binding,self.product,cid,frozenset((7,)))
                    begin_batch(self.binding,linked,batch)
            except (WCEError,OSError):
                # A missing optional policy must not block normal article production.
                return
        target=targets.resolve_work(self.registry,args,on_new=on_new if args.get('full_eight') else None)
        if target['state']=='TARGET_SELECTED':
            target['production_rules']=snapshot if snapshot is not None else read_rules(target['connection_id'])
        return target
