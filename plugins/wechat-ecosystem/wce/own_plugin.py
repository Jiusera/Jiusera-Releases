"""Portable discovery of the existing own tools; no credentials or auto operator."""
import json
import os
from pathlib import Path
import sys
import threading
from copy import deepcopy
from functools import lru_cache

from .contracts import WCEError
from . import character_set_trial
from .own_bootstrap import Bridge, OperatorStdioServer, preflight
from .own_bootstrap_security import FLAGS, load_config
from .own_contracts import list_tools, validate


# Codex budgets the namespace instructions once per model-facing tool.
# The packaged Skill holds the shared account, authorization and retry rules.
INSTRUCTIONS = ''

PUBLICATION_DESCRIPTIONS = {
    'own.publications.current.dispatch': (
        'Publish original draft once. Notify all followers only with explicit authorization. Never resend UNKNOWN.'
    ),
    'own.publications.current.poll': (
        'Query the original WeChat publication.'
    ),
    'own.publications.current.status': (
        'Read the original local save/publication receipt.'
    ),
}


def _mcp_tools(catalog):
    """Publish MCP object roots without changing frozen internal authority specs.

    Every existing union branch is already a closed object. Codex App discovery
    also requires the explicit root type; adding that redundant assertion here
    retains the original alternatives, validation and authorization hashes.
    """
    from .own_branding import host_icons
    from .mcp_schema_compaction import MODEL_DESCRIPTIONS, model_input_schema

    rows = deepcopy(catalog)
    for row in rows:
        if row['name'] == 'wce.ui.show_management':
            # Keep the legacy model tool as plain status, with UI reserved for
            # the explicit native thread and global entrypoints.
            row.get('_meta', {}).get('ui', {}).pop('resourceUri', None)
        if row['name'] == 'wce.settings.manage':
            row['title'] = 'Jiusera'
            row['icons'] = list(host_icons())
        elif row['name'] == 'wce.ui.open_management_page':
            row['title'] = 'Jiusera'
        elif row['name'] == 'wce.ui.show_management':
            row['title'] = row['title'].replace('OpenAhoy', 'Jiusera').replace('WeChat Ecosystem', 'Jiusera')
        spec = row.get('inputSchema', {})
        if row['name'] == 'own.documents.prepare':
            from .normal_html_entry import ARGUMENTS, ORIGINAL_ARGUMENTS
            spec['oneOf'] = [deepcopy(ARGUMENTS) if branch == ORIGINAL_ARGUMENTS else branch
                             for branch in spec.get('oneOf', ())]
        if 'type' not in spec and spec.get('oneOf'):
            if not all(branch.get('type') == 'object' for branch in spec['oneOf']):
                raise ValueError('MCP_INPUT_OBJECT_REQUIRED')
            spec['type'] = 'object'
        if row.get('_meta', {}).get('ui', {}).get('visibility') != ['app']:
            row['inputSchema'] = model_input_schema(row['name'], spec)
        if row.get('description', '').startswith('Select one human-enabled personal connection. Explicit user-requested images and drafts only;'):
            # The old generic paragraph repeats the same workflow guidance for
            # every legacy tool, including ordinary-publication tools. Keep the
            # complete workflow in the packaged Skill, not each budgeted spec.
            row['description'] = 'Use original account and IDs. Never resend UNKNOWN.'
        if row['name'] in MODEL_DESCRIPTIONS and row.get('_meta', {}).get('ui', {}).get('visibility') != ['app']:
            row['description'] = MODEL_DESCRIPTIONS[row['name']]
        if row['name'] in PUBLICATION_DESCRIPTIONS:
            row['description'] = PUBLICATION_DESCRIPTIONS[row['name']]
    return rows


def _server_info():
    """Report the installed package or the source-tree package template."""
    root=Path(__file__).resolve().parents[1]
    manifest=root/'plugin.json'
    if not os.path.lexists(manifest):
        manifest=root/'integrations'/'codex'/'plugin.json'
    if manifest.is_symlink():
        raise ValueError('Invalid plugin identity metadata')
    metadata=json.loads(manifest.read_bytes())
    name,version=metadata.get('name'),metadata.get('version')
    if name!='wechat-ecosystem' or type(version) is not str or not version:
        raise ValueError('Invalid plugin identity metadata')
    return {'name':name,'title':metadata['extensions']['com.openai']['interface']['displayName'],'version':version}


def _discovery_info(catalog, server_info):
    """Non-secret server declarations; never host availability or permission."""
    from .service import digest
    return {'state': 'AVAILABLE', 'server_info': dict(server_info),
        'state_scope': 'SERVER_CATALOG',
        'declared_tool_count': len(catalog),
        'descriptor_sha256': digest(sorted(catalog, key=lambda row: row['name'])),
        'tools': [{'name': row['name'], 'declared_visibility':
                   row.get('_meta', {}).get('ui', {}).get('visibility', ['model', 'app'])}
                  for row in catalog],
        'host_model_exposure': 'NOT_OBSERVED_BY_SERVER',
        'x_read_recovery_tool': 'x.connections.list' if any(
            row['name'] == 'x.connections.list' for row in catalog) else None,
        'x_local_attempt_recovery': {
            'model_tool': 'x.attempt.status',
            'native_path': ['Jiusera', 'X', '选择原账号', '生产、定时与账号', '查询原 X 任务'],
            'scope': 'LOCAL_RECEIPT_ONLY',
            'host_disable_respected': True,
        } if any(row['name'] == 'x.ui.action' for row in catalog) else None,
        'x_publish_discovery': {
            'automatic_production_tool': 'own.x.production' if any(
                row['name']=='own.x.production' for row in catalog) else None,
            'model_tools': [name for name in ('own.x.production','x.connections.list','x.attempt.status','x.media.upload',
                            'x.posts.create','x.posts.readback') if any(row['name']==name for row in catalog)],
            'native_entry': 'Jiusera → X → 原账号 → 生产、定时与账号 → 从原稿发帖',
            'require_host_tool_permission': True},
        'platform_permission': 'NOT_VERIFIED'}


def _tools_list_observation(message, reply):
    """Observe a real discovery response, without reflecting request data.

    This records the reply prepared by dispatch in this server instance, not
    proof that the host received or selected it. No IDs, metadata, arguments,
    schemas, credentials or platform data are retained.
    """
    from .service import digest
    params = message.get('params', {})
    cursor_present = type(params) is dict and 'cursor' in params
    catalog = reply.get('result', {}).get('tools') if type(reply.get('result')) is dict else None
    if type(catalog) is list:
        visible = [row for row in catalog
            if 'model' in row.get('_meta', {}).get('ui', {}).get('visibility', ['model', 'app'])]
        return {'state': 'SUCCESS_REPLY_PREPARED',
            'declared_tool_count': len(catalog),
            'model_visible_declaration_count': len(visible),
            'app_only_declaration_count': len(catalog) - len(visible),
            'descriptor_sha256': digest(sorted(catalog, key=lambda row: row['name'])),
            'raw_name_order_sha256': digest([row['name'] for row in catalog]),
            'cursor_parameter_present': cursor_present,
            'host_receipt_and_selection': 'NOT_OBSERVED_BY_SERVER'}
    error = reply.get('error')
    if type(error) is dict and type(error.get('code')) is int:
        return {'state': 'ERROR_REPLY_PREPARED', 'rpc_error_code': error['code'],
            'cursor_parameter_present': cursor_present}
    return {'state': 'NO_TOOLS_LIST_RESULT'}


class PortableRouter:
    prepared = None
    own = True

    def list_tools(self):
        return list_tools()

    def evidence(self):
        return FLAGS | {'runtime': 'own_account_portable_bridge'}

    def call(self, name, arguments):
        validate(name, arguments)
        profile = os.environ.get('WCE_PROFILE_PATH')
        if not profile:
            if name == 'own.preflight':
                return preflight() | {'runtime': 'own_account_portable_bridge'}
            raise WCEError('BOOTSTRAP_CONFIG_REQUIRED')
        path = Path(profile).expanduser()
        if not path.is_absolute():
            raise WCEError('BOOTSTRAP_INVALID_CONFIG')
        try:
            connection = Bridge(load_config(path))
        except WCEError as error:
            if name != 'own.preflight':
                raise
            return self.evidence() | {'configured': False, 'preflight_ready': False,
                'missing': [error.code, 'human_owned_operator_and_current_approval']}
        try:
            return connection.call(name, arguments)
        finally:
            connection.close()


def main():
    """Use the normal per-connection service without requiring a Group catalog."""
    # Keep legacy profile selection out of the native entry. An explicit
    # package launcher avoids the separate fixed Group default constructor.
    from .own_connection_tools import ConnectionRouter
    launcher = Path(__file__).resolve().parents[1] / 'scripts' / 'wce_connection.py'
    PersonalStdioServer(ConnectionRouter(launcher=launcher)).serve(sys.stdin.buffer, sys.stdout.buffer)


def group_main():
    """Business entry: only the original authenticated, current Group catalog."""
    if os.environ.get('WCE_PROFILE_PATH'):
        raise WCEError('BASE_DOMAIN_PROFILE_UNSUPPORTED')
    from .group_host_external_loader import catalog_rows
    catalog_rows()
    from .own_connection_tools import ConnectionRouter
    PersonalStdioServer(ConnectionRouter()).serve(sys.stdin.buffer, sys.stdout.buffer)


class PersonalStdioServer(OperatorStdioServer):
    def _charge(self, now):
        # The stdin loop already provides serial backpressure; normal account
        # calls retain broker/SQLite locks, deadlines, revocation and original
        # intent checks. There is no client-side burst or lifetime usage quota.
        return None

    def __init__(self, router, *args, settings_manager=None, product_session=None, **kwargs):
        from .own_settings_protocol import DisplayNameRouter, SettingsRouter
        from .x_protocol import XPlatformRouter
        from .xhs_protocol import XHSRouter
        from .douyin_auth import DouyinRouter
        from .douyin_video_desk import VideoDeskRouter
        from .own_updates_protocol import UpdateRouter
        from .project_context_protocol import ProjectContextRouter
        from .content_templates_protocol import TemplateRouter
        from .writing_workflow_protocol import WritingRouter
        from .support_protocol import SupportRouter, LOCAL_ONLY_TOOLS
        from .current_draft_management_protocol import DraftManagementRouter
        from .wechat_content import ContentRouter
        from .video_protocol import VideoRouter
        from .own_storage_adoption_protocol import AdoptionRouter
        from .openahoy_mcp_status import OpenAhoyMCPStatus
        from .studio_protocol import StudioRouter
        from .wechat_component_binding import ComponentBindingRouter
        from .own_production_rules_protocol import RulesUpdateRouter
        self._inline_open_lock = threading.Lock()
        self._last_tools_list_observation = {'state': 'NOT_OBSERVED_IN_THIS_SERVER'}
        self._management_resources = {}
        self._product_session = product_session
        account_routers = XHSRouter(XPlatformRouter(DisplayNameRouter(SettingsRouter(router, settings_manager))),
                                   registry=router.registry)
        self._production_platform = account_routers.x
        accounts = DouyinRouter(account_routers, router.registry)
        support=SupportRouter(TemplateRouter(ProjectContextRouter(UpdateRouter(accounts), registry=router.registry), registry=router.registry), registry=router.registry, instrument=False)
        from .video_director_protocol import DirectorRouter
        director = DirectorRouter(VideoRouter(WritingRouter(support, router.registry), router.registry))
        self._character_trial = character_set_trial.CharacterSetTrial(director.characters, director.registry)
        self._character_form = character_set_trial.NativeCharacterForm(self._character_trial)
        draft_router=DraftManagementRouter(director, registry=router.registry, launcher=router.launcher)
        connected = AdoptionRouter(ContentRouter(draft_router), router.registry)
        connected = OpenAhoyMCPStatus(connected, registry=router.registry)
        connected = ComponentBindingRouter(connected, router.registry)
        managed = VideoDeskRouter(StudioRouter(RulesUpdateRouter(connected,router.registry), router.registry), accounts, director)
        self._tool_observer=support
        from . import wechat_codex_scope, wechat_production_target, wechat_daily_cards
        self._wechat_registry = router.registry
        self._daily_cards=wechat_daily_cards.Cards(connected,router.registry)
        from .product_session import DESCRIPTOR as product_session_descriptor
        rows=managed.list_tools() + [product_session_descriptor] + character_set_trial.TOOLS + wechat_daily_cards.DESCRIPTORS + [
            wechat_codex_scope.DESCRIPTOR,wechat_production_target.DESCRIPTOR]
        # The personal router describes fixed tools. Entitlements are checked
        # when tools run, and must never depend on an old cache directory
        # surviving an upgrade while this process is still serving.
        self._server_catalog = _mcp_tools(rows)
        self._server_identity = _server_info()
        support.tool_names=frozenset(t['name']for t in rows)
        support.readonly_tools=support.tool_names & LOCAL_ONLY_TOOLS
        super().__init__(managed, *args, **kwargs)

    def _tool_available(self, name, arguments):
        return name in self._tool_observer.tool_names

    def _listed_tools(self):
        return deepcopy(self._server_catalog)

    def tool_result(self,name,arguments):
        from .product_session import TOOL as PRODUCT_SESSION, read_or_act
        if name == PRODUCT_SESSION:
            value = read_or_act(self._product_session, arguments)
            return {'content': [], 'structuredContent': value, 'isError': False}
        if name == 'wce.ui.wechat.analytics' and ('managed_action' in arguments or 'direct_action' in arguments):
            from .own_connection_tools import panel_analytics_specs, strict_validate
            strict_validate(arguments, {'oneOf': panel_analytics_specs()})
            direct = 'direct_action' in arguments
            source = 'direct_action' if direct else 'managed_action'
            action = arguments[source]
            request = {key: value for key, value in arguments.items() if key != source}
            tool = ('own.wechat.content' if direct else
                    'own.wechat.authorized_drafts' if action == 'list_published' else 'own.wechat.authorized_write')
            value = self.router.call(tool, dict(request, action=action))
            return {'content': [], 'structuredContent': value, 'isError': False}
        from . import wechat_codex_scope, wechat_production_target, wechat_daily_cards
        if name in (wechat_codex_scope.TOOL,wechat_production_target.TOOL) or name in wechat_daily_cards.TOOLS:
            handle=None
            if name==wechat_codex_scope.TOOL:
                value=wechat_codex_scope.manage(self._wechat_registry,arguments)
            elif name==wechat_production_target.TOOL:
                value=self._daily_cards.resolve_target(arguments)
            else:
                value,handle=self._daily_cards.call(name,arguments)
            return {'structuredContent':value,'content':[{'type':'text','text':json.dumps(value,ensure_ascii=False)}],
                    'isError':False}|({'_meta':{'panel_handle':handle}} if handle else {})
        if name == character_set_trial.APP_TOOL:
            return self._character_trial.app(arguments)
        if name == character_set_trial.MODEL_TOOL:
            return self._character_trial.model(arguments)
        # One hook surrounds every formal tool and its MCP representation.
        from .support_protocol import refreshes_director_catalog
        from .video_director_protocol import MEDIA as DIRECTOR_MEDIA
        from .video_vidmuse_panel import VidMusePanel
        from .video_protocol import AUDIO_VIDEO, WORKSPACE
        from .studio_protocol import TOOL as STUDIO
        from .douyin_auth import TOOL as DOUYIN
        from .douyin_video_desk import TOOL as DOUYIN_DESK
        if name in (DIRECTOR_MEDIA, STUDIO, DOUYIN, DOUYIN_DESK, VidMusePanel.TOOL) or (name == WORKSPACE and arguments.get('action') in {'playback', 'preview_frames', 'intro_frames', 'audio_chunk', 'audio_preview_frames'}):
            value = self.router.call(name, arguments)
            return {'content': [], 'structuredContent': value, 'isError': False}
        if name == AUDIO_VIDEO and 'frame_start' in arguments:
            value = self.router.call(name, arguments)
            preview = value.pop('preview')
            start = preview['start']
            frames = preview['frames']
            value['preview'] = {'start': start, 'timecodes_ms': [(start+i)*125 for i in range(len(frames))]}
            return {'content': [{'type':'text', 'text':json.dumps(value, ensure_ascii=False)}] +
                [{'type':'image', 'mimeType':'image/jpeg', 'data':frame} for frame in frames],
                'structuredContent':value, 'isError':False}
        return self._tool_observer.observe(name,lambda:super(PersonalStdioServer,self).tool_result(name,arguments),
            protocol_result=True,catalog_refresh=refreshes_director_catalog(name,arguments))

    def resource(self, method, params):
        from .own_settings_protocol import resource
        from .own_native_management import RESOURCE, MIME
        from .own_updates_protocol import RESOURCE as UPDATE_RESOURCE
        from . import wechat_daily_cards
        if method=='resources/read' and set(params)=={'uri'}:
            if value:=wechat_daily_cards.read_resource(params['uri']):
                return value
        if method == 'resources/read' and params in ({'uri': RESOURCE}, {'uri': UPDATE_RESOURCE}):
            uri = params['uri']
            if uri not in self._management_resources:
                self._management_resources[uri] = self.router.update_resource(self.router.management.resource(), uri)
            return deepcopy(self._management_resources[uri])
        if method == 'resources/list' and not params:
            return {'resources': [{'uri': UPDATE_RESOURCE, 'name': 'openahoy-management',
                'title': 'Jiusera', 'mimeType': MIME}, *wechat_daily_cards.RESOURCES]}
        return resource(method, params)

    def serve(self, source, destination):
        from concurrent.futures import ProcessPoolExecutor
        from multiprocessing import get_context

        # Own history binds a newly opened SQLite descriptor to its transaction
        # by comparing the process FD table. Preserve that proof, and keep
        # release discovery and artwork off the request path as well.
        spawn = get_context('spawn')
        self._production_lock = threading.Lock()
        self._production_active = set()
        try:
            with ProcessPoolExecutor(max_workers=1, mp_context=spawn) as home, \
                 ProcessPoolExecutor(max_workers=1, mp_context=spawn) as cover, \
                 ProcessPoolExecutor(max_workers=1, mp_context=spawn) as release, \
                 ProcessPoolExecutor(max_workers=1, mp_context=spawn) as douyin, \
                 ProcessPoolExecutor(max_workers=1, mp_context=spawn) as wechat_analytics:
                self._independent_read_lock = threading.Lock()
                self._independent_reads = {
                    'home': (home, {}, 4),
                    'cover': (cover, {}, 8),
                    'release': (release, {}, 1),
                    'douyin': (douyin, {}, 4),
                    'wechat_analytics': (wechat_analytics, {}, 4),
                }
                try:
                    super().serve(source, destination)
                finally:
                    self._independent_reads = {}
        finally:
            self._character_form.close()
            try:
                self.router.live.close()
            finally:
                self._close_services()

    def handle_frame(self, message, send):
        if self._character_form.receive(message):
            return None
        if self.ready and type(message) is dict and message.get('jsonrpc') == '2.0' and message.get('method') == 'tools/call':
            params = message.get('params')
            if (type(params) is dict and not set(params) - {'name', 'arguments', '_meta'}
                    and type(params.get('arguments', {})) is dict and type(message.get('id')) in {str, int}):
                arguments = params.get('arguments', {})
                name = params.get('name')
                action = arguments.get('action')
                lane = _read_lane(name, arguments)
                slot = getattr(self, '_independent_reads', {}).get(lane)
                if slot and type(params.get('_meta', {})) is dict and type(message.get('_meta',{})) is dict:
                    from .service import digest
                    # Account history is coalesced only for the same input and
                    # host context. Stable release discovery has no user scope.
                    key = digest(params if lane != 'release' else [name, arguments])
                    return self._read_independently(message, send, key, *slot)
                if (_is_x_media_operation(name,arguments) and hasattr(self,'_production_active')
                        and type(params.get('_meta',{})) is dict and type(message.get('_meta',{})) is dict):
                    cid=arguments.get('connection_id')
                    try:
                        known=type(cid) is str and cid in self._production_platform._load()['connections']
                    except (WCEError,OSError):
                        known=False  # The normal dispatcher returns the specific local error.
                    if known:
                        return self._start_x_independently(message,send,cid)
            if (type(params) is dict and params.get('name') in ('own.writing.ark','image.ark.canvas')
                    and type(params.get('_meta')) is dict and type(message.get('id')) in (int,str)):
                token=params['_meta'].get('progressToken')
                if type(token) is int or type(token) is str and 0<len(token)<=256:
                    from .ark_creative import PROGRESS
                    def progress(count,text):
                        send({'jsonrpc':'2.0','method':'notifications/progress',
                              'params':{'progressToken':token,'progress':count,'message':text}})
                    scope=PROGRESS.set(progress)
                    try:
                        return super().handle_frame(message,send)
                    finally:
                        PROGRESS.reset(scope)
            if (type(params) is dict and not set(params) - {'name', 'arguments', '_meta'}
                    and type(params.get('_meta', {})) is dict and params.get('name') == character_set_trial.MODEL_TOOL
                    and type(params.get('arguments')) is dict and params['arguments'].get('action') == 'confirm'
                    and type(message.get('id')) in {str, int}):
                result = self._character_form.request(message['id'], params['arguments'], send)
                if result is not None:
                    return {'jsonrpc': '2.0', 'id': message['id'], 'result': result}
                return None
        return super().handle_frame(message, send)

    def _start_x_independently(self,message,send,cid):
        with self._production_lock:
            if cid in self._production_active:
                row={'state':'ORIGINAL_OPERATION_IN_PROGRESS','connection_id':cid}
                return {'jsonrpc':'2.0','id':message['id'],'result':{
                    'structuredContent':row,'content':[{'type':'text','text':json.dumps(row)}],'isError':False}}
            self._production_active.add(cid)

        def run():
            try:
                try:
                    reply=_x_publication_response(self._wechat_registry,message)
                except Exception:
                    reply={'jsonrpc':'2.0','id':message['id'],
                           'error':{'code':-32603,'message':'Original operation result unavailable'}}
                if reply is not None:
                    send(reply)
            except (OSError, ValueError):
                pass  # The private original receipt survives a lost host.
            finally:
                with self._production_lock:
                    self._production_active.discard(cid)

        threading.Thread(target=run,daemon=True).start()
        return None

    def _read_independently(self, message, send, key, executor, accepted, capacity):
        request_id = message['id']
        with self._independent_read_lock:
            existing = accepted.get(key)
            if existing is not None and len(existing) < 16:
                existing.append(request_id)
                return None
            if existing is not None or len(accepted) >= capacity:
                deferred = {'state': 'READ_DEFERRED'}
                return {'jsonrpc': '2.0', 'id': request_id, 'result': {
                    'content': [{'type': 'text', 'text': json.dumps(deferred)}],
                    'structuredContent': deferred, 'isError': False}}
            accepted[key] = [request_id]

        def complete(future):
            try:
                response = future.result()
            except Exception:
                response = {'jsonrpc': '2.0', 'error': {'code': -32603, 'message': 'Read unavailable'}}
            with self._independent_read_lock:
                waiters = accepted.pop(key)
            if response is not None:
                for waiter in waiters:
                    try:
                        send(response | {'id': waiter})
                    except (OSError, ValueError):
                        break  # Host closed its transport before the read finished.

        registry = self._wechat_registry
        try:
            future = executor.submit(_independent_response, str(registry) if registry else None,
                                     message)
        except (OSError, RuntimeError):
            with self._independent_read_lock:
                accepted.pop(key)
            return {'jsonrpc': '2.0', 'id': request_id,
                    'error': {'code': -32603, 'message': 'Read unavailable'}}
        future.add_done_callback(complete)
        return None

    def _close_services(self):
        try:
            self.router.video_credential.close()
            self.router.x.close()
            self.router.binding.close()
            self.router.manager.close()
            self.router.management.close()
        finally:
            from .own_inline_probe import close
            close()

    def dispatch(self, message):
        opening = (type(message) is dict and message.get('method') == 'tools/call'
                   and type(message.get('params')) is dict
                   and message['params'].get('name') == 'wce.settings.open')
        if not opening or 'id' not in message:
            return self._dispatch_serial_result(message)
        if not self._inline_open_lock.acquire(blocking=False):
            request_id = message.get('id')
            if type(request_id) not in {str, int}:request_id = None
            return {'jsonrpc':'2.0','id':request_id,
                    'error':{'code':-32600,'message':'Concurrent UI open refused'}}
        try:
            self.router._inline_probe_meta = None
            return self._dispatch_serial_result(message)
        finally:
            self.router._inline_probe_meta = None
            self._inline_open_lock.release()

    def _dispatch_serial_result(self, message):
        from .wechat_codex_scope import host_call
        params = message.get('params') if type(message) is dict else None
        with host_call(params.get('_meta') if type(params) is dict else None):
            reply = super().dispatch(message)
        if type(reply) is dict and isinstance(reply.get('result'),dict):
            from .wechat_codex_scope import recovery_hint
            recovery_hint(reply['result'])
        if (type(message) is dict and message.get('method') == 'tools/call'
                and type(message.get('params')) is dict
                and message['params'].get('name') == 'wce.settings.open'
                and type(reply) is dict and type(reply.get('result')) is dict
                and reply['result'].get('isError') is False
                and reply['result'].get('structuredContent') == {'state': 'SETTINGS_OPENED'}):
            meta, self.router._inline_probe_meta = self.router._inline_probe_meta, None
            if meta is not None:
                from .own_management_app import UIResult, take_metadata as management_metadata
                from .own_inline_probe import take_metadata
                reply['result']['_meta'] = management_metadata(meta) if type(meta) is UIResult else take_metadata(meta)
        if (type(message) is dict and message.get('method') == 'tools/list'
                and type(reply) is dict):
            try:self._last_tools_list_observation = _tools_list_observation(message, reply)
            except Exception:
                self._last_tools_list_observation = {'state': 'OBSERVATION_UNAVAILABLE'}
        if (type(message) is dict and message.get('method') == 'tools/call'
                and isinstance(message.get('params'), dict)
                and message['params'].get('name') == 'own.preflight'
                and isinstance(reply, dict) and isinstance(reply.get('result'), dict)):
            result = reply['result']
            value = result.get('structuredContent')
            if result.get('isError') is not True and isinstance(value, dict):
                # Server declarations are not the host's selected tool set or
                # API authority. This never calls a tool or starts a broker.
                try:
                    discovery = _discovery_info(self._server_catalog, self._server_identity)
                    discovery['tools_list_observation'] = dict(self._last_tools_list_observation)
                except Exception:
                    discovery = {'state': 'UNAVAILABLE', 'error': 'SERVER_DISCOVERY_UNAVAILABLE'}
                value = dict(value, server_discovery=discovery)
                result['structuredContent'] = value
                result['content'] = [{'type': 'text', 'text': json.dumps(value, ensure_ascii=False)}]
        if (type(message) is dict and message.get('method') == 'tools/call'
                and isinstance(message.get('params'), dict)
                and message['params'].get('name') == 'wce.settings.add'
                and isinstance(reply, dict) and isinstance(reply.get('result'), dict)):
            result = reply['result']
            messages = {
                'SETTINGS_ADD_READY': '已打开添加公众号页面，请在安全页面填写账号信息。',
                'SETTINGS_ADD_NOT_CONFIRMED': '未能确认添加页面已显示，请检查已有的 Safari 安全页面。',
                'SETTINGS_ADD_UNKNOWN': '添加页面的切换结果尚未确认，请先检查已有安全页面，避免重复点击。',
            }
            if result.get('isError') is True:
                value = result.get('structuredContent')
                code = value.get('error') if isinstance(value, dict) else None
                if code is None:
                    content = result.get('content')
                    code = content[0].get('text') if isinstance(content, list) and content and isinstance(content[0], dict) else None
                if code in {'SETTINGS_LAUNCH_UNKNOWN', 'SETTINGS_NAVIGATION_UNKNOWN'}:
                    text = '添加页面的切换结果尚未确认，请先检查已有安全页面，避免重复点击。'
                elif code == 'SETTINGS_BUSY':
                    text = '安全页面有操作正在进行，请先完成已有页面的操作。'
                else:
                    text = '添加页面暂时无法确认，请先检查已有安全页面和进行中的操作，避免重复点击。'
            else:
                value = result.get('structuredContent')
                state = value.get('state') if isinstance(value, dict) else None
                text = messages.get(state, '添加页面的结果尚未确认，请先检查已有安全页面，避免重复点击。')
            result['content'] = [{'type': 'text', 'text': text}]
        if (type(message) is dict and message.get('method') == 'initialize'
                and reply is not None and 'result' in reply):
            self._character_form.capabilities(message['params'])
            from .own_branding import host_icons
            reply['result']['serverInfo'] = {**self._server_identity, 'icons': list(host_icons())}
            reply['result']['capabilities'].update({'resources': {}, 'extensions': {
                'openai/settings': {'readTool': 'wce.settings.read',
                                    'updateTool': 'wce.settings.update'}}})
            reply['result']['instructions'] = INSTRUCTIONS
        if (type(message) is dict and message.get('method') == 'tools/call'
                and isinstance(message.get('params'), dict)
                and message['params'].get('name') == 'own.templates.read'
                and isinstance(reply, dict) and isinstance(reply.get('result'), dict)):
            result = reply['result']
            value = result.get('structuredContent')
            if result.get('isError') is not True and isinstance(value, dict) and value.get('state') == 'TEMPLATE_IMAGE':
                public = dict(value)
                data = public.pop('_image_base64')
                result['structuredContent'] = public
                result['content'] = [{'type': 'text', 'text': json.dumps(public, ensure_ascii=False)},
                                     {'type': 'image', 'mimeType': public['mime'], 'data': data}]
        return reply


def _read_lane(name, arguments):
    if name == 'wce.ui.updates.check' and not arguments:
        return 'release'
    if name == 'wce.ui.studio':
        if arguments.get('action') in ('home_catalog', 'home_showcase', 'home_publications'):
            return 'home'
        if arguments.get('action') in ('home_publication_cover', 'home_asset_cover'):
            return 'cover'
    if name == 'wce.ui.douyin.video' and arguments.get('operation') in (
            'LIST', 'WORKS', 'WORK_METRICS', 'WORK_COMMENTS', 'WORK_REPLIES'):
        return 'douyin'
    if name == 'wce.ui.wechat.analytics':
        return 'wechat_analytics'
    return None


def _is_x_media_operation(name,arguments):
    return ((name=='own.x.production' and arguments.get('action') in ('start','publish','verify'))
            or name=='x.media.upload'
            or (name=='x.attempt.status' and arguments.get('kind')=='upload'
                and arguments.get('poll_media') is True))


def _x_publication_response(registry,message):
    from .own_connection_tools import ConnectionRouter
    # A private dispatcher per in-flight account keeps tool context and
    # mutable router state isolated from the primary stdio request loop.
    launcher=Path(__file__).resolve().parents[1]/'scripts/wce_connection.py'
    worker=PersonalStdioServer(ConnectionRouter(registry=registry,launcher=launcher))
    worker.initialized=worker.ready=True
    try:
        return worker.dispatch(message)
    finally:
        worker._character_form.close()
        try:
            worker.router.live.close()
        finally:
            worker._close_services()


def _independent_response(registry, message):
    # The trusted main server selects the input class. Validate it again before
    # dispatch and never let a general-purpose tool run in the read process.
    name = message['params']['name']
    if _read_lane(name, message['params'].get('arguments', {})) is None:
        raise WCEError('INDEPENDENT_READ_REQUIRED')
    return _independent_server(registry).dispatch(message)


@lru_cache(maxsize=1)
def _independent_server(registry):
    from .own_connection_tools import ConnectionRouter

    server = PersonalStdioServer(ConnectionRouter(registry=Path(registry) if registry else None))
    server.initialized = server.ready = True
    return server


if __name__ == '__main__':
    main()
