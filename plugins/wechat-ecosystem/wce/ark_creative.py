"""Text and image inference through the existing regional Ark connection."""
from collections import defaultdict
from contextvars import ContextVar
from http.client import HTTPException
import json
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request

from .contracts import WCEError
from .own_bootstrap_security import path_check
from .own_connection_policy import atomic_write, locked, read_optional
from .project_context import ProjectStore
from .service import digest
from .video_keychain import load
from .video_seedance import Ark, ArkSubmitRejected, BytePlusArk, REJECTION_STATUSES

CN,SG='cn-beijing','ap-southeast-1'
ORIGINS={CN:'https://ark.cn-beijing.volces.com/api/v3',SG:'https://ark.ap-southeast.bytepluses.com/api/v3'}
TEXT_MODELS={
    CN:('doubao-seed-2-1-pro-260915','doubao-seed-2-1-lite-260915','doubao-seed-2-1-turbo-260628'),
    SG:('dola-seed-2-1-turbo-260628','seed-2-0-lite-260428'),
}
MESSAGES_MODELS = {CN: TEXT_MODELS[CN], SG: (TEXT_MODELS[SG][0],)}
STRUCTURED_MODELS = TEXT_MODELS
# Value: (official reference count, group generation allowed).
IMAGE_MODELS={
    CN:{'doubao-seedream-5-5-261028':(10,False),'doubao-seedream-5-0-pro-260628':(10,False),
        'doubao-seedream-5-0-flash-260915':(10,False),'doubao-seedream-4-0-260415':(14,True)},
    SG:{'dola-seedream-5-5-261028':(10,False),'dola-seedream-5-0-pro-260628':(10,False),
        'dola-seedream-5-0-flash-260915':(10,False),'seedream-5-0-260128':(14,True),
        'seedream-4-5-251128':(14,True),'seedream-4-0-250828':(14,True)},
}
PROGRESS=ContextVar('ark_text_progress',default=None)
ID=re.compile(r'[A-Za-z0-9_-]{1,160}\Z')
MAX_TEXT=65536
MAX_EVENT=256*1024
MAX_RECORD=512*1024


def usage(value):
    return {name:value[name] for name in ('input_tokens','output_tokens','prompt_tokens','completion_tokens','total_tokens','generated_images','cache_read_input_tokens','cache_creation_input_tokens')
            if isinstance(value,dict) and type(value.get(name)) is int and 0<=value[name]<=2**53-1}


def public_id(value,secret):
    return value if isinstance(value,str) and ID.fullmatch(value) and secret not in value else None


def public_text(value,secret):
    if not isinstance(value,str) or len(value)>MAX_TEXT:
        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
    return value.replace(secret,'[已隐藏]')


def response_view(value,model,secret):
    provider_id=public_id(value.get('id'),secret)
    state=value.get('status')
    if (not provider_id or value.get('model')!=model
            or state not in ('completed','incomplete','failed','queued','in_progress','cancelled')):
        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
    pieces=[]
    for item in value.get('output') or []:
        if isinstance(item,dict) and item.get('type')=='message' and item.get('role')=='assistant':
            pieces.extend(source['text'] for source in item.get('content',[])
                          if isinstance(source,dict) and source.get('type')=='output_text'
                          and isinstance(source.get('text'),str))
    return {'provider_id':provider_id,'state':state.upper(),'text':public_text(''.join(pieces),secret),
            'usage':usage(value.get('usage'))}


def chat_view(value,model,secret):
    provider_id=public_id(value.get('id'),secret)
    choices=value.get('choices')
    if (not provider_id or value.get('model')!=model or not isinstance(choices,list) or len(choices)!=1
            or not isinstance(choices[0],dict)):
        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
    choice=choices[0]
    finish=choice.get('finish_reason')
    message=choice.get('message')
    if not isinstance(message,dict) or finish not in ('stop','length','content_filter'):
        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
    text=public_text(message.get('content') or '',secret)
    return {'provider_id':provider_id,'state':{'stop':'COMPLETED','length':'INCOMPLETE','content_filter':'FAILED'}[finish],
            'text':text,'usage':usage(value.get('usage'))}


def messages_url(region):
    return ORIGINS[region].removesuffix('/v3')+'/compatible/v1/messages'


def message_input(messages):
    first_user=next((i for i,row in enumerate(messages) if row['role']!='system'),len(messages))
    history=messages[first_user:]
    if not history or history[0]['role']!='user' or any(row['role']=='system' for row in history):
        raise WCEError('ARK_MESSAGES_INPUT_INVALID')
    instruction=[{'type':'text','text':row['content']} for row in messages[:first_user]]
    return {'messages':history} | ({'system':instruction} if instruction else {})


def message_view(value,model,secret):
    provider_id=public_id(value.get('id'),secret)
    statuses={'end_turn':'COMPLETED','stop_sequence':'COMPLETED','max_tokens':'INCOMPLETE',
              'refusal':'FAILED','model_context_window_exceeded':'INCOMPLETE'}
    state=statuses.get(value.get('stop_reason'))
    blocks=value.get('content')
    if (value.get('type')!='message' or value.get('role')!='assistant'
            or value.get('model')!=model or not provider_id or not state or not isinstance(blocks,list)):
        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
    text=public_text(''.join(block['text'] for block in blocks
                             if isinstance(block,dict) and block.get('type')=='text'),secret)
    return {'provider_id':provider_id,'state':state,'text':text,'usage':usage(value.get('usage'))}


def output_options(output,channel):
    if not output:
        return {}
    kind=output['type']
    fmt={'type':kind}
    if kind=='json_schema':
        try:
            encoded=output['schema_json'].encode()
            if len(encoded)>16*1024:
                raise ValueError()
            definition=json.loads(encoded)
            if not isinstance(definition,dict) or definition.get('type')!='object':
                raise ValueError()
            json.dumps(definition,allow_nan=False)
        except (ValueError,RecursionError):
            raise WCEError('ARK_OUTPUT_SCHEMA_INVALID') from None
        fields={'name':output['name'],'schema':definition,'strict':True}
        if channel=='chat':
            fmt['json_schema']=fields
        elif channel=='responses':
            fmt.update(fields)
        else:
            fmt['schema']=definition
    options={'chat':{'response_format':fmt},'responses':{'text':{'format':fmt}},
             'messages':{'output_config':{'format':fmt}}}
    return options[channel] | {'thinking':{'type':'disabled'}}


def structured_view(result,kind):
    if not kind or result['state']!='COMPLETED':
        return result
    try:
        obj=json.loads(result['text'])
        if not isinstance(obj,dict):
            raise ValueError()
        json.dumps(obj,allow_nan=False)
    except (ValueError,RecursionError):
        return result | {'state':'STRUCTURED_OUTPUT_INVALID'}
    return result | {'structured':obj}


def connection_pin(region,key):
    return digest(['ark-text-connection',region,key.reveal_for_adapter()])


def events(api,key,url,body,*,messages=False,maximum=MAX_EVENT,timeout=65):
    secret=key.reveal_for_adapter()
    authentication=({'x-api-key':secret,'anthropic-version':'2023-06-01'} if messages
                    else {'Authorization':'Bearer '+secret})
    request=Request(url,data=body,headers=authentication|{'Content-Type':'application/json','Accept':'text/event-stream'})
    try:
        with api.opener.open(request,timeout=timeout) as response:
            chunk=[]
            size=0
            while raw:=response.readline(maximum+1):
                if len(raw)>maximum:
                    raise WCEError('ARK_SSE_FRAME_TOO_LARGE')
                line=raw.rstrip(b'\r\n')
                if not line:
                    if chunk:
                        data=b'\n'.join(chunk)
                        yield None if data==b'[DONE]' else json.loads(data)
                    chunk=[]
                    size=0
                elif line.startswith(b'data:'):
                    size+=len(line)
                    if size>maximum:
                        raise WCEError('ARK_SSE_FRAME_TOO_LARGE')
                    chunk.append(line[5:].lstrip(b' '))
    except HTTPError as error:
        try:
            if error.code in REJECTION_STATUSES:
                raise ArkSubmitRejected(error,secret) from None
        finally:
            error.close()
        raise WCEError('ARK_STREAM_UNAVAILABLE') from None
    except (ValueError,OSError,HTTPException,RecursionError):
        raise WCEError('ARK_STREAM_UNAVAILABLE') from None


class Creative:
    def __init__(self,registry):
        self.projects=ProjectStore(registry)
        self.root=self.projects.root/'ark-creative'

    def connection(self,region):
        key=load() if region==CN else load(provider='ark_global')
        if key is None:
            raise WCEError('VIDEO_KEY_NOT_CONFIGURED')
        return (Ark() if region==CN else BytePlusArk()),key

    def project(self,project_id):
        if not any(row['id']==project_id for row in self.projects.view()['projects']):
            raise WCEError('ARK_PROJECT_NOT_REGISTERED')

    def record(self,area,project,attempt):
        return self.root/(digest([area,project,attempt])+'.json')

    def directory(self):
        for folder in (self.root.parent,self.root):
            folder.mkdir(mode=0o700,exist_ok=True)
            path_check(folder,True)

    @staticmethod
    def save(path,row):
        atomic_write(path,row,maximum=MAX_RECORD)

    @staticmethod
    def view(row):
        return {k:v for k,v in row.items() if k not in ('identity','connection_pin')}

    def stream(self,api,key,url,body,row,path):
        secret=key.reveal_for_adapter()
        recorded={}
        parts=defaultdict(list)
        count=0
        finish=None
        usage_seen={}
        terminal=None
        try:
            for event in events(api,key,url,body):
                if event is None:
                    if row['channel']=='chat' and finish and recorded:
                        reply={'id':recorded['provider_id'],'model':row['model'],'usage':usage_seen,
                               'choices':[{'finish_reason':finish,'message':{'content':''.join(parts[(0,0)])}}]}
                        terminal=chat_view(reply,row['model'],secret)
                    break
                if not isinstance(event,dict):
                    raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                delta=None
                if row['channel']=='chat':
                    if event.get('model')!=row['model']:
                        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                    incoming=public_id(event.get('id'),secret)
                    if not incoming:
                        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                    choices=event.get('choices')
                    if not isinstance(choices,list) or len(choices)>1:
                        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                    if choices:
                        choice=choices[0]
                        if choice.get('index')!=0:
                            raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                        finish=choice.get('finish_reason') or finish
                        delta=(choice.get('delta') or {}).get('content')
                    key_position=(0,0)
                    usage_seen=usage(event.get('usage')) or usage_seen
                else:
                    kind=event.get('type')
                    if kind in ('response.completed','response.failed','response.incomplete'):
                        terminal=response_view(event.get('response') or {},row['model'],secret)
                        if recorded and terminal['provider_id']!=recorded['provider_id']:
                            raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                        break
                    if kind=='error':
                        break
                    if kind=='response.created':
                        response=event.get('response') or {}
                        incoming=public_id(response.get('id'),secret)
                        if not incoming or response.get('model')!=row['model']:
                            raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                    else:
                        incoming=None
                    if kind=='response.output_text.delta':
                        key_position=(event.get('output_index'),event.get('content_index'))
                        if not recorded or any(type(i) is not int or not 0<=i<256 for i in key_position):
                            raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                        delta=event.get('delta')
                if incoming:
                    if recorded and incoming!=recorded['provider_id']:
                        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                    if not recorded:
                        recorded={'provider_id':incoming}
                        self.save(path,row|recorded|{'state':'IN_PROGRESS'})
                if delta is not None:
                    text=public_text(delta,secret)
                    count+=len(text)
                    if count>MAX_TEXT:
                        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                    parts[key_position].append(text)
                    if text and (callback:=PROGRESS.get()):
                        callback(count,text[:1024])
        except ArkSubmitRejected:
            raise
        except (WCEError,AttributeError,TypeError,KeyError):
            terminal=None
        if terminal is not None:
            return terminal
        text=public_text(''.join(''.join(parts[i]) for i in sorted(parts)),secret)
        return recorded | {'state':'STREAM_INTERRUPTED','text':text,'usage':usage_seen}

    def messages_stream(self,api,key,url,body,row,path):
        secret=key.reveal_for_adapter()
        # Message start establishes identity; blocks may contain non-text content.
        start={}
        types={}
        parts=defaultdict(list)
        count=0
        reason=None
        tokens={}
        terminal=None
        provider_id=None
        try:
            for event in events(api,key,url,body,messages=True):
                if event is None:
                    break
                kind=event.get('type')
                if kind=='message_start':
                    start=event.get('message') or {}
                    incoming=public_id(start.get('id'),secret)
                    if (provider_id or not incoming or start.get('model')!=row['model']
                            or start.get('role')!='assistant' or start.get('type')!='message'):
                        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                    provider_id=incoming
                    tokens=usage(start.get('usage'))
                    self.save(path,row|{'provider_id':provider_id,'state':'IN_PROGRESS'})
                elif kind in ('content_block_start','content_block_delta'):
                    index=event.get('index')
                    if not provider_id or type(index) is not int or not 0<=index<256:
                        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                    if kind=='content_block_start':
                        block=event.get('content_block') or {}
                        if index in types:
                            raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                        types[index]=block.get('type')
                        value=block.get('text','') if types[index]=='text' else ''
                    else:
                        delta=event.get('delta') or {}
                        value=delta.get('text','') if types.get(index)=='text' and delta.get('type')=='text_delta' else ''
                    text=public_text(value,secret)
                    count+=len(text)
                    if count>MAX_TEXT:
                        raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                    if text:
                        parts[index].append(text)
                        if callback:=PROGRESS.get():
                            callback(count,text[:1024])
                elif kind=='message_delta':
                    reason=(event.get('delta') or {}).get('stop_reason') or reason
                    tokens.update(usage(event.get('usage')))
                elif kind=='message_stop':
                    content=[{'type':'text','text':''.join(parts[i])} for i in sorted(parts)]
                    terminal=message_view(start|{'stop_reason':reason,'content':content,'usage':tokens},row['model'],secret)
                    break
                elif kind=='error':
                    break
        except ArkSubmitRejected:
            raise
        except (WCEError,AttributeError,KeyError,TypeError):
            terminal=None
        if terminal is not None:
            return terminal
        text=public_text(''.join(''.join(parts[i]) for i in sorted(parts)),secret)
        return {'state':'STREAM_INTERRUPTED','text':text,'usage':tokens} | ({'provider_id':provider_id} if provider_id else {})

    def response_action(self,api,key,path,row,args):
        action=args['action']
        identifier=row['provider_id']
        url=ORIGINS[row['region']]+'/responses/'+identifier
        secret=key.reveal_for_adapter()
        deletion=row.get('cloud_deletion')
        if action=='status':
            if deletion and deletion['state'] in ('UNKNOWN','DELETED'):
                if deletion['state']=='UNKNOWN':
                    try:
                        current=api._json(url,key,maximum=4*1024*1024)
                        deletion['readback']=('PRESENT' if current.get('id')==identifier
                                              and current.get('model')==row['model'] else 'UNAVAILABLE')
                    except WCEError as error:
                        deletion['readback']='ABSENT' if error.code=='VIDEO_TASK_NOT_FOUND' else 'UNAVAILABLE'
                    self.save(path,row)
                return self.view(row)
            value=api._json(url,key,maximum=4*1024*1024)
            result=response_view(value,row['model'],secret)
            if result['provider_id']!=identifier:
                raise WCEError('ARK_TEXT_RESPONSE_INVALID')
            if result['state'] in ('QUEUED','IN_PROGRESS') and row.get('text') and not result['text']:
                result['text']=row['text']
            row.pop('structured',None)
            row.update(structured_view(result,row.get('output_type')))
            self.save(path,row)
            return self.view(row)

        if action=='input_items':
            if deletion and deletion['state']=='DELETED':
                return {'state':'RESPONSE_DELETED','attempt_id':row['attempt_id']}
            if 'before' in args and 'after' in args:
                raise WCEError('ARK_INPUT_ITEMS_CURSOR_INVALID')
            query={'limit':args.get('limit',20),'order':args.get('order','desc')}
            query.update({field:args[field] for field in ('before','after') if field in args})
            reply=api._json(url+'/input_items?'+urlencode(query),key,maximum=4*1024*1024)
            data=reply.get('data')
            if (reply.get('object')!='list' or not isinstance(data,list)
                    or type(reply.get('has_more')) is not bool or len(data)>query['limit']):
                raise WCEError('ARK_INPUT_ITEMS_RESPONSE_INVALID')
            items=[]
            for item in data:
                item_id=public_id(item.get('id'),secret) if isinstance(item,dict) else None
                item_type=public_id(item.get('type'),secret) if isinstance(item,dict) else None
                if not item_id or not item_type:
                    raise WCEError('ARK_INPUT_ITEMS_RESPONSE_INVALID')
                projected={'id':item_id,'type':item_type}
                if item_type=='message':
                    role=item.get('role')
                    if role in ('user','assistant','system','developer'):
                        projected['role']=role
                    content=item.get('content')
                    if isinstance(content,list):
                        projected['content']=[{'type':entry['type'],'text':public_text(entry['text'],secret)}
                            for entry in content if isinstance(entry,dict)
                            and entry.get('type') in ('input_text','output_text') and isinstance(entry.get('text'),str)]
                items.append(projected)
            first,last=(items[0]['id'],items[-1]['id']) if items else (None,None)
            if (reply.get('first_id')!=first or reply.get('last_id')!=last
                    or (reply['has_more'] and not items) or len({x['id'] for x in items})!=len(items)):
                raise WCEError('ARK_INPUT_ITEMS_RESPONSE_INVALID')
            return {'state':'OBSERVED','attempt_id':row['attempt_id'],'items':items,
                    'first_id':first,'last_id':last,'has_more':reply['has_more']}

        if not deletion:
            # R1 records have no connection fingerprint. Prove the original object before deletion.
            if not row.get('connection_pin'):
                original=api._json(url,key,maximum=4*1024*1024)
                if original.get('id')!=identifier or original.get('model')!=row['model']:
                    raise WCEError('ARK_TEXT_RESPONSE_INVALID')
            row['connection_pin']=connection_pin(row['region'],key)
            row['cloud_deletion']={'state':'UNKNOWN'}
            self.save(path,row)
            try:
                response=api._json(url,key,method='DELETE')
                if response.get('id')==identifier and response.get('object')=='response':
                    if response.get('deleted') is True:
                        row['cloud_deletion']={'state':'DELETED'}
                    elif response.get('deleted') is False:
                        row['cloud_deletion']={'state':'NOT_DELETED'}
            except ArkSubmitRejected as error:
                row['cloud_deletion']={'state':'PROVIDER_REJECTED','rejection':error.diagnostic}
            except WCEError:
                pass
            self.save(path,row)
        return self.view(row)

    def text(self,args):
        project=args['project_id']
        action=args['action']
        self.project(project)
        if action in ('submit','count_tokens'):
            region,model=args['region'],args['model']
            channel='messages' if action=='count_tokens' else args['channel']
            models=MESSAGES_MODELS if channel=='messages' else TEXT_MODELS
            if model not in models.get(region,()):
                raise WCEError('ARK_MODEL_UNSUPPORTED_IN_REGION')
            if (sum(len(x['content'].encode()) for x in args['messages'])>MAX_TEXT
                    or args['messages'][-1]['role']!='user'):
                raise WCEError('ARK_TEXT_INPUT_INVALID')
            output=args.get('output')
            if output and model not in STRUCTURED_MODELS[region]:
                raise WCEError('ARK_OUTPUT_UNSUPPORTED')
            options=output_options(output,channel)
            if channel=='messages':
                input_data=message_input(args['messages'])
            if action=='count_tokens':
                api,key=self.connection(region)
                try:
                    value=api._json(messages_url(region)+'/count_tokens',key,
                        json.dumps({'model':model}|input_data,ensure_ascii=False).encode(),messages=True)
                except ArkSubmitRejected as error:
                    return {'state':'PROVIDER_REJECTED','rejection':error.diagnostic}
                counts=usage(value)
                if 'input_tokens' not in counts:
                    raise WCEError('ARK_TEXT_RESPONSE_INVALID')
                return {'state':'OBSERVED','region':region,'model':model,'input_tokens':counts['input_tokens']}

        attempt=args['attempt_id']
        path=self.record('text',project,attempt)
        if action=='status' and not args.get('recover'):
            return self.view(read_optional(path,MAX_RECORD) or {'state':'NOT_FOUND'})
        self.directory()
        with locked(path.with_suffix('.lock')):
            row=read_optional(path,MAX_RECORD)
            if action!='submit':
                if not row:
                    return {'state':'NOT_FOUND'}
                if row['channel']!='responses' or not row.get('provider_id'):
                    if action=='status':
                        return self.view(row)
                    raise WCEError('ARK_ORIGINAL_RESPONSE_UNAVAILABLE')
                api,key=self.connection(row['region'])
                pin=row.get('connection_pin')
                if pin and pin!=connection_pin(row['region'],key):
                    raise WCEError('ARK_ORIGINAL_CONNECTION_CHANGED')
                return self.response_action(api,key,path,row,args)

            identity=digest(args)
            if row:
                if row['identity']!=identity:
                    raise WCEError('ARK_CREATIVE_ATTEMPT_CONFLICT')
                return self.view(row)
            api,key=self.connection(region)
            url=ORIGINS[region]+('/chat/completions' if channel=='chat' else '/responses')
            streaming=args.get('stream',False)
            body={'model':model,'stream':streaming}|options
            if channel=='chat':
                body|={'messages':args['messages'],'max_completion_tokens':2048}
                if streaming:
                    body['stream_options']={'include_usage':True}
            elif channel=='responses':
                body|={'input':args['messages'],'max_output_tokens':2048,'store':True}
            else:
                body|=input_data|{'max_tokens':2048}
                url=messages_url(region)
            row={'project_id':project,'attempt_id':attempt,'region':region,'model':model,'channel':channel,
                 'identity':identity,'state':'SUBMIT_UNKNOWN'}
            if channel=='responses':
                row['connection_pin']=connection_pin(region,key)
            if output:
                row['output_type']=output['type']
            self.save(path,row)
            encoded=json.dumps(body,ensure_ascii=False).encode()
            try:
                if streaming:
                    stream=self.messages_stream if channel=='messages' else self.stream
                    result=stream(api,key,url,encoded,row,path)
                else:
                    value=api._json(url,key,encoded,maximum=4*1024*1024,messages=channel=='messages')
                    present={'chat':chat_view,'responses':response_view,'messages':message_view}[channel]
                    result=present(value,model,key.reveal_for_adapter())
                row|=structured_view(result,row.get('output_type'))
            except ArkSubmitRejected as error:
                row|={'state':'PROVIDER_REJECTED','rejection':error.diagnostic}
            except (WCEError,AttributeError,TypeError,KeyError):
                return self.view(row)
            self.save(path,row)
            return self.view(row)
