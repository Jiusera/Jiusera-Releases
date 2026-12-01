"""Local preference tools; app editing is separate from all WeChat rights."""
from copy import deepcopy
from hashlib import sha256
from .tools import schema
from .own_production_rules import (RulesStore, BASE_FIELDS, FIELDS, BROADCAST_GROUPING, CHUNK_CHARACTERS,
                                   OP, fields_manifest, integer, need, text_chunk)

READ = 'own.production.rules.read'
SAVE = 'wce.settings.production.save'
RESTORE = 'wce.settings.production.restore'
UPDATE = 'own.production.rules.update'
NAMES = {READ, SAVE, RESTORE, UPDATE}
TEXT = {'type': 'string', 'maxLength': CHUNK_CHARACTERS,
        'description': 'At most 8192 Unicode scalar characters and 32768 UTF-8 bytes in this chunk. Automatically continue chunks; no total text/history quota.'}
ID = {'type': 'string', 'pattern': '^rules-[a-f0-9]{32}$'}
VERSION = {'type':'string','pattern':'^(?:rules-[a-f0-9]{32}|legacy-editor-[a-f0-9]{64})$'}
NUM = {'type': 'integer', 'minimum': 0, 'maximum': 2**53-1}
BASE = {'connection_id': {'type': 'string', 'maxLength': 128}, 'scope': {'enum': ['global','account'], 'type':'string'}}
def rule_specs(fields):
    field_name={'type':'string','enum':list(fields)}
    manifest=schema({'name':field_name,'chunks':NUM,'unicode_length':NUM,'utf8_bytes':NUM,
                     'sha256':{'type':'string','pattern':'^[a-f0-9]{64}$'}})
    return {
        READ: schema(BASE | {'view':{'type':'string','enum':['summary','effective','chunk','history','operation','version']}},
                     {'version_id':VERSION,'field':field_name,'index':NUM,'before':NUM,'operation_id':ID}),
        SAVE: {'oneOf': [schema(BASE | {'action':{'type':'string','const':'begin'},'operation_id':ID,
                                      'expected_store_revision':NUM,'expected_scope_revision':NUM,
                                      'fields':{'type':'array','minItems':0,'maxItems':len(fields),'items':manifest}}),
                             schema(BASE | {'action':{'type':'string','const':'chunk'},'operation_id':ID,
                                            'field':field_name,'index':NUM,'text':TEXT}),
                             schema(BASE | {'action':{'type':'string','const':'commit'},'operation_id':ID})]},
        RESTORE: schema(BASE | {'operation_id':ID,'version_id':ID,'expected_store_revision':NUM,'expected_scope_revision':NUM}),
    }

# Keep the guarded historical catalog byte-identical. The active outer
# router projects the expanded fields after that catalog has been checked.
BASE_RULE_SPECS = rule_specs(BASE_FIELDS)
SPECS = rule_specs(FIELDS)
EDIT = {'oneOf': [
    schema({'operation':{'type':'string','const':'append'},'text':TEXT}),
    schema({'operation':{'type':'string','const':'replace'},'old':TEXT,'text':TEXT}),
    schema({'operation':{'type':'string','const':'remove'},'old':TEXT}),
]}
SPECS[UPDATE] = schema({'connection_id':{'type':'string','minLength':1,'maxLength':128},
                        'expected_store_revision':NUM,'expected_scope_revision':NUM},
    {'changes':{'type':'object','minProperties':1,'maxProperties':len(FIELDS),
                'additionalProperties':False,'properties':{key:TEXT if key!='broadcast_grouping' else
                    {'type':'string','enum':sorted(BROADCAST_GROUPING)} for key in FIELDS}},
     'text_edits':{'type':'object','minProperties':1,'maxProperties':len(FIELDS),
                   'additionalProperties':False,'properties':{key:EDIT for key in FIELDS if key!='broadcast_grouping'}},
     'inherit_fields':{'type':'array','minItems':1,'maxItems':len(FIELDS),'uniqueItems':True,
                       'items':{'type':'string','enum':list(FIELDS)}}})


def descriptors():
    result=[]
    for name in (READ,SAVE,RESTORE):
        result.append({'name':name,'title':{READ:'读取内容生产规则',SAVE:'保存内容生产规则',RESTORE:'恢复生产规则版本'}[name],
            'description':('Local non-secret production preferences only; never API authority or changes to frozen articles. '
                'Read effective field manifests then every chunk to its declared count and verify SHA256. History is paginated, not truncated. '
                'Save uses automatic begin/chunk/commit with the same operation ID; unknown results query that ID.'),
            'inputSchema':deepcopy(BASE_RULE_SPECS[name]), 'outputSchema':{'type':'object'},
            'annotations':{'readOnlyHint':name==READ,'destructiveHint':False,'openWorldHint':False,'idempotentHint':True},
            '_meta':{'ui':{'visibility':['model','app'] if name==READ else ['app']}}})
    return result


def update_descriptor():
    return {'name':UPDATE,'title':'修改当前公众号的创作偏好','inputSchema':deepcopy(SPECS[UPDATE]),
        'description':'Save a clear ongoing preference for one verified WeChat account, including normal conversation. '
        'Use account effective and summary with original revisions. changes sets exact values; text_edits appends or '
        'replaces/removes one exact matching passage; inherit_fields removes only named overrides. '
        'Confirm using an independent effective read. Omit one-off instructions, suggestions and chat transcripts. '
        'No publishing, sending, schedules or permission changes. Retry unknown results with identical arguments.',
        'annotations':{'idempotentHint':True,'openWorldHint':False},'_meta':{'ui':{'visibility':['model','app']}}}


class RulesUpdateRouter:
    """Add model-facing preference updates without changing legacy UI descriptors."""

    def __init__(self,inner,registry):
        self.inner=inner
        self.registry=registry

    def __getattr__(self,name):
        return getattr(self.inner,name)

    def list_tools(self):
        from .wechat_full_eight import descriptor as group_descriptor
        from .own_native_management_contract import ACTION
        from .own_platform_catalog import OPERATIONS

        rows = []
        for row in self.inner.list_tools():
            name = row['name']
            if name in BASE_RULE_SPECS:
                row = row | {'inputSchema':deepcopy(SPECS[name])}
            elif name == ACTION:
                row = deepcopy(row)
                for variant in row['inputSchema']['oneOf']:
                    props = variant['properties']
                    operation = OPERATIONS.get(props['operation']['const'])
                    if operation:
                        props['arguments'] = deepcopy(SPECS[operation])
            rows.append(row)
        return rows + [update_descriptor(), group_descriptor()]

    def call(self,name,args):
        if name==UPDATE:
            return call(name,args,self.registry)
        from .wechat_full_eight import TOOL, plan
        if name==TOOL:
            if isinstance(args,dict) and 'sources' in args:
                from . import wechat_managed_write as writes
                from .wechat_full_eight import descriptor
                from .prepared_contracts import strict_validate
                strict_validate(args,descriptor()['inputSchema']['oneOf'][1])
                return self.inner.call(writes.TOOL,{**args,'action':'plan_broadcast_group'})
            return plan(args,self.registry)
        return self.inner.call(name,args)


def closed(value, keys):
    need(type(value) is dict and set(value)==set(keys))


def validate(name, value):
    # Deliberately not prepared.strict_validate: its fallback equates UTF-8
    # bytes and Unicode lengths, and is inappropriate for streamed rule text.
    need(name in NAMES and type(value) is dict)
    need(type(value.get('connection_id')) is str and len(value['connection_id'])<=128)
    if name==UPDATE:
        required={'connection_id','expected_store_revision','expected_scope_revision'}
        optional={'changes','text_edits','inherit_fields'}
        need(required<=set(value)<=required|optional)
        RulesStore._scope('account',value['connection_id'])
        integer(value['expected_store_revision']);integer(value['expected_scope_revision'])
        patch,edits,inherit=value.get('changes',{}),value.get('text_edits',{}),value.get('inherit_fields',[])
        need(type(patch) is dict and type(edits) is dict and type(inherit) is list
             and all(type(field) is str for field in inherit))
        requested=set(patch)|set(edits)|set(inherit)
        need(0<len(requested)<=len(FIELDS) and requested<=set(FIELDS)
             and len(requested)==len(patch)+len(edits)+len(inherit))
        for text in patch.values():
            text_chunk(text)
        need('broadcast_grouping' not in edits and patch.get('broadcast_grouping','') in BROADCAST_GROUPING)
        for edit in edits.values():
            need(type(edit) is dict)
            operation=edit.get('operation')
            need(type(operation) is str and operation in ('append','replace','remove'))
            closed(edit,{'operation','text'} if operation=='append' else
                   {'operation','old','text'} if operation=='replace' else {'operation','old'})
            for key in ('old','text'):
                if key in edit:
                    text_chunk(edit[key])
                    need(bool(edit[key].strip()))
        return
    RulesStore._scope(value.get('scope'),value['connection_id'])
    base={'scope','connection_id'}
    if name==READ:
        view=value.get('view');need(type(view)is str and view in {'summary','effective','chunk','history','operation','version'})
        extra={'summary':set(),'effective':set(),'chunk':{'version_id','field','index'},
               'history':({'before'} if 'before' in value else set()),'operation':{'operation_id'},'version':{'version_id'}}[view]
        closed(value,base|{'view'}|extra)
    elif name==SAVE:
        action=value.get('action');need(type(action)is str and action in {'begin','chunk','commit'})
        extra={'begin':{'fields','expected_store_revision','expected_scope_revision'},
               'chunk':{'field','index','text'},'commit':set()}[action]
        closed(value,base|{'action','operation_id'}|extra)
        if action=='begin':fields_manifest(value['fields'])
        if action=='chunk':text_chunk(value['text'])
    else:closed(value,base|{'operation_id','version_id','expected_store_revision','expected_scope_revision'})
    for key in ('operation_id','version_id'):
        if key in value:
            token=value[key]
            valid=type(token)is str and OP.fullmatch(token)is not None
            if key=='version_id' and name==READ and value['view']=='chunk':
                from .own_production_rules_legacy import PREFIX
                from .own_production_rules import HASH
                valid=valid or (type(token)is str and token.startswith(PREFIX) and HASH.fullmatch(token[len(PREFIX):])is not None)
            need(valid)
    for key in ('index','before','expected_store_revision','expected_scope_revision'):
        if key in value:integer(value[key])
    if 'field' in value:need(value['field'] in FIELDS)


def call(name, value, registry=None, *, store=None):
    validate(name,value)
    store=store or RulesStore(registry)
    if name==UPDATE:
        return update_account(store,value)
    cid,scope=value['connection_id'],value['scope']
    if name==READ:
        view=value['view']
        if view in ('summary','effective'):return store.summary(cid,scope,effective=view=='effective')
        if view=='chunk':return store.read_chunk(cid,scope,value['version_id'],value['field'],value['index'])
        if view=='version':return store.version(cid,scope,value['version_id'])
        if view=='history':return store.history(cid,scope,value.get('before',2**53-1))
        return store.operation(cid,scope,value['operation_id'])
    if name==RESTORE:
        return store.restore(cid,scope,value['operation_id'],value['version_id'],value['expected_store_revision'],value['expected_scope_revision'])
    if value['action']=='begin':return store.begin(cid,scope,value['operation_id'],value['expected_store_revision'],value['expected_scope_revision'],value['fields'])
    if value['action']=='chunk':return store.chunk(cid,scope,value['operation_id'],value['field'],value['index'],value['text'])
    return store.commit(cid,scope,value['operation_id'])


def _verified_text(store, cid, field, manifest):
    parts = [store.read_chunk(cid,'account',manifest['version_id'],field,index)['text']
             for index in range(manifest['chunks'])]
    text = ''.join(parts)
    raw = text.encode('utf-8')
    need((len(text),len(raw),sha256(raw).hexdigest()) ==
         (manifest['unicode_length'],manifest['utf8_bytes'],manifest['sha256']), 'RULES_INCOMPLETE')
    return text


def production_snapshot(registry, cid):
    """Return the same effective manifest used by the selected account's rule reader."""
    store = RulesStore(registry)
    snapshot = store.summary(cid, 'account', effective=True)
    grouping = _verified_text(store, cid, 'broadcast_grouping', snapshot['fields']['broadcast_grouping'])
    need(grouping in BROADCAST_GROUPING, 'RULES_INVALID_STORE')
    return {**snapshot, 'broadcast_grouping': grouping}


def _readback(store, cid, result, changed, inherited, *, replayed=False):
    version=store.version(cid,'account',result['operation_id'])
    effective=store.summary(cid,'account',effective=True)
    expected=version['fields']
    observed=effective['fields']
    verified=(all(field in expected and observed[field]['source']=='account'
                  and observed[field]['sha256']==expected[field]['sha256'] for field in changed)
              and all(observed[field]['source']!='account' for field in inherited))
    return {**result,'connection_id':cid,'changed_fields':sorted(changed|inherited),
            'inherited_fields':sorted(inherited),'readback_matches':verified,'already_applied':replayed,
            'observed_scope_revision':effective['scope_revision']}


def update_account(store,args):
    """Reuse immutable rule versions and checks; patch only the chosen account."""
    from .contracts import WCEError
    from .service import digest

    cid=args['connection_id']
    patch=dict(args.get('changes',{}))
    edits=args.get('text_edits',{})
    inherited=set(args.get('inherit_fields',[]))
    changed=set(patch)|set(edits)
    base=args['expected_store_revision'],args['expected_scope_revision']
    # Preserve the existing receipt keys for legacy replacement-only calls.
    identity=['account-patch',cid,base,patch]
    if edits or inherited:
        identity.extend((edits,sorted(inherited)))
    operation='rules-'+digest(identity)[:32]
    try:
        known=store.operation(cid,'account',operation)
    except WCEError as error:
        if error.code not in ('RULES_OPERATION_UNAVAILABLE','RULES_OPERATION_NOT_FOUND'):
            raise
        known=None
    if known and known['state']=='COMMITTED':
        return _readback(store,cid,known,changed,inherited,replayed=True)
    current=store.summary(cid,'account')
    need((current['store_revision'],current['scope_revision'])==base,'RULES_VERSION_CONFLICT')
    if edits:
        effective=store.summary(cid,'account',effective=True)
        need((effective['store_revision'],effective['scope_revision'])==base,'RULES_VERSION_CONFLICT')
        for field,edit in edits.items():
            old=_verified_text(store,cid,field,effective['fields'][field])
            if edit['operation']=='append':
                added=edit['text']
                patch[field]=old if (f'\n{added}\n' in f'\n{old}\n') else old+('\n' if old and not old.endswith('\n') else '')+added
            else:
                fragment=edit['old']
                need(old.count(fragment)==1,'RULES_TEXT_MATCH_CONFLICT')
                patch[field]=old.replace(fragment,edit.get('text',''),1)

    chunks,manifests={},[]
    changed_real=set()
    for field in FIELDS:
        original=current['fields'].get(field)
        if field in inherited:
            continue
        if field in patch:
            text=patch[field]
            parts=[text[i:i+CHUNK_CHARACTERS] for i in range(0,len(text),CHUNK_CHARACTERS)]
            raw=b''.join(text_chunk(part) for part in parts)
            checksum=sha256(raw).hexdigest()
            if original is None or checksum!=original['sha256']:
                changed_real.add(field)
            chunks[field]=parts
            manifests.append({'name':field,'chunks':len(parts),'unicode_length':len(text),
                              'utf8_bytes':len(raw),'sha256':checksum})
        elif original is not None:
            manifests.append({'name':field,**{key:original[key] for key in
                              ('chunks','unicode_length','utf8_bytes','sha256')}})
    if not changed_real and not inherited.intersection(current['fields']):
        observed=store.summary(cid,'account',effective=True)
        need((observed['store_revision'],observed['scope_revision'])==base,'RULES_VERSION_CONFLICT')
        return {'state':'UNCHANGED','connection_id':cid,'changed_fields':[],'inherited_fields':[],
                'store_revision':base[0],'scope_revision':base[1],'readback_matches':True}
    store.begin(cid,'account',operation,*base,manifests)
    for field in manifests:
        key=field['name']
        for index in range(field['chunks']):
            text=chunks[key][index] if key in chunks else store.read_chunk(
                cid,'account',current['fields'][key]['version_id'],key,index)['text']
            store.chunk(cid,'account',operation,key,index,text)
    result=store.commit(cid,'account',operation)
    return _readback(store,cid,result,changed,inherited)


def full_tool_projection(actual):
    """Validate this distribution's exact catalog, never an old personal grant."""
    from .own_native_management_contract import contract
    from .service import digest
    value=contract()
    need(type(actual) is list and all(type(row) is dict and type(row.get('name')) is str for row in actual),'RULES_DESCRIPTOR_HOLD')
    need(len({row['name'] for row in actual})==len(actual),'RULES_DESCRIPTOR_HOLD')
    checksum=digest(sorted(actual,key=lambda row:row['name']))
    need(checksum==value['after_descriptor_sha256'],'RULES_DESCRIPTOR_HOLD')
    return {'total_tools':len(actual),'full_descriptor_sha256':checksum,'platform_rights_added':False}
