"""Static MCP App. Account data arrives through the standard parent bridge."""
from .own_native_management_contract import RESOURCE
from .management_locale import mark_chrome, script as locale_script
from .management_fonts import style as font_style

MIME = 'text/html;profile=mcp-app'

# Synchronize before the workspace bundle initializes its views or the MCP handshake completes.
WORKSPACE_THEME = r"""
const OAWorkspaceTheme = (() => {
  let query, view = window;
  while (view) {
    try {
      const preference = view.matchMedia('(prefers-color-scheme: dark)');
      if (preference.media === 'not all') break;
      query = preference;
      // The embedding element can force a scheme on the child. Prefer the outermost
      // accessible system preference, leaving cross-origin host windows opaque.
      if (view.parent === view) break;
      view = view.parent;
    } catch { break; }
  }
  function apply(theme) {
    if (document.body.dataset.colorScheme === theme) return;
    document.documentElement.style.colorScheme = theme;
    document.body.dataset.colorScheme = theme;
  }
  function sync() { apply(query.matches ? 'dark' : 'light'); }
  if (query) {
    sync();
    query.addEventListener('change', sync);
  }
  return {
    host(context) {
      if (!query && ['light', 'dark'].includes(context?.theme)) apply(context.theme);
    },
    dispose() { query?.removeEventListener('change', sync); }
  };
})();
"""


SCRIPT = r'''
(() => {
 'use strict';
 const $=id=>document.getElementById(id),bridge=window.parent,pending=new Map();
 const lateReads=new Map();
 const cardContext=OACardContext(OAUI);
 const accountPanel=$('accountPanel'),accountList=$('accounts'),platformNavigation=$('platformNavigation');
 const addWechatAccount=document.createElement('button');
 const compactAccounts=matchMedia('(max-width:560px)');
 const wechatSide=$('wbWechatTools'),wechatBack=$('wechatWorkspaceBack');
 const wechatActions=$('accountTools').parentElement;
 const accountHeader=wechatActions.parentElement;
 const wechatMain=$('wechatWorkspaceMain');
 const wechatPicker=$('wechatAccountPicker'),wechatRailToggle=$('wechatRailToggle');
 const platformAccountRail=$('platformAccountRail');
 const platformRail=OAAccountRail(platformAccountRail,$('platformAccountRailToggle'),OAUI);
 const wechatRail=OAAccountRail(wechatPicker,wechatRailToggle,OAUI,['展开公众号列表','收起公众号列表']);
 const reduceWechatMotion=matchMedia('(prefers-reduced-motion: reduce)');
 let wechatFade=null,wechatSwitchIntent=0;
 const openAhoyToggle=document.querySelector('.wb-dock [data-wb-route=openahoy]');
 const openAhoyOptions=$('openAhoyDockNavigation');
 const openAhoyDisclosure=OAWorkbenchDockDisclosure(openAhoyToggle,openAhoyOptions,
   ()=>openAhoyOptions.querySelector('[data-platform][aria-pressed=true]')||openAhoyOptions.querySelector('[data-platform]'));
 const dockPlatformButtons=new Map();
 let openAhoyExpanded=false,inlinePlatform='',lastDockRoute='';
 let wasWechat=false;
 let accountsExpanded=false,renderedAccounts=[];
 const audienceCache=new Map();
 const floatingMenus='details.oa-more-settings[open],details.oa-account-menu[open],details.oa-task-menu[open]';
 function closeFloatingMenus(except=null){
   cardContext.close();
   for(const menu of document.querySelectorAll(floatingMenus))if(menu!==except)menu.open=false;
 }
 document.addEventListener('click',event=>{
   const path=event.composedPath();
   if(path.includes($('oaLocale')))return;
   for(const menu of document.querySelectorAll(floatingMenus))if(!path.includes(menu))menu.open=false;
   if(accountPanel.matches(':popover-open')&&!path.includes(accountPanel)&&!path.includes(platformButton())){
     closeAccountNavigation();
   }
 },true);
 document.addEventListener('keydown',event=>{
   if(event.key!=='Escape'||event.defaultPrevented||document.querySelector('dialog[open]'))return;
   const menu=document.querySelector(floatingMenus);
   if(menu){event.preventDefault();closeFloatingMenus();menu.querySelector(':scope > summary')?.focus();return;}
   if(accountPanel.matches(':popover-open')){event.preventDefault();closeAccountNavigation({focus:true});}
 });
 mountOpenAhoyHints();
 const allowed=new Set(['wce.ui.profile.session','wce.ui.wechat.context','wce.ui.wechat.daily_delivery_policy','own.wechat.authorized_drafts','own.wechat.authorized_write','own.wechat.broadcast_review','own.wechat.content','own.drafts.inventory','own.drafts.current.read',
   'own.drafts.current.merge','own.drafts.current.status','wce.ui.openahoy.mcp.check','wce.ui.openahoy.network',
   'wce.ui.douyin.action','wce.ui.douyin.video',
   'own.publications.current.dispatch','own.publications.current.poll','own.publications.current.status',
   'wce.ui.wechat.component_binding','wce.ui.characters.dry_run',
   'own.sources.library','audio.project.presets','wce.ui.management.overview','wce.ui.management.disconnect','wce.ui.management.save_display_name','wce.ui.platform.action','x.ui.action','xhs.ui.action','own.x.production','x.attempt.status','x.media.upload','x.posts.create','x.posts.readback','wce.ui.projects.action','own.templates.read','wce.ui.templates.download','video.ark.connection.status','video.ark.models.list','video.tokenhex.connection.check','wce.ui.video.credential','wce.ui.video.vidmuse','wce.ui.video.workspace','video.director.read','video.director.edit','wce.ui.video.director.media','wce.ui.wechat.storage_recovery','wce.ui.wechat.analytics','wce.ui.writing.rules','wce.ui.studio']);

 let counter=0,navigationEpoch=0,ready=false,closed=false,refreshing=false,launching=false,backendOpening=false,hostCapabilities={},rows=[],directory=[],selected='',activePlatform='';
 const homeView='published';
 let view='startup',hostLaunch=null,explicitNavigation=false,guide=null,accountRead=false;
 const wechatPlatform='wechat_official_account';
 const xPlatform='x';
 const douyinPlatform='douyin';
 const xhsPlatform='xiaohongshu';
 const accountRoutes=new Set([wechatPlatform,xPlatform,xhsPlatform,douyinPlatform]);
 let profileReadIntent=0,profileReadOwner='';
 let xPage='overview',xBindingOpen=false;
 const xPageFor=(page,connection)=>page==='capabilities'?page:!connection?'overview':page==='tools'||page==='drafts'?page:
   ['settings','config','platform-settings','preferences'].includes(page)?'settings':'home';
 let wechatPage='all',wechatConnection='',wechatMissing=false,platformConnection='',boardEntry=null;
 const wechatPages=['home','monitor','settings','profile','articles','article-data','media','readers','messages','comments',
   'menu','shop','coupons','stores','channels','web','operations','publish'];
 const wechatContentRoutes=['media','readers','comments','channels','operations','publish','article-data'];
 const wechatDeskRoutes=['messages','menu','shop','coupons','stores','web'];
 const isWechat=()=>view==='platform'&&activePlatform===wechatPlatform;
 const wechatAccountPage=(connection,page)=>page==='capabilities'?page:connection?(wechatPages.includes(page)?page:'home'):'all';
 const scopedWechat=()=>{
   if(!isWechat()||!wechatConnection)return null;
   const row=current();
   return row?.connection_id===wechatConnection?row:null;
 };
 const isXWorkspace=()=>view==='platform'&&activePlatform===xPlatform;
 const checkingPlatform=()=>isXWorkspace()?xPage==='capabilities':isWechat()&&wechatPage==='capabilities';
 const isAccountWorkspace=()=>view==='platform'&&(activePlatform===xPlatform||activePlatform===xhsPlatform);
 const notice=(text,error=false,...values)=>{OAUI.set($('notice'),text,...values);$('notice').className='notice'+(error?' error':'');};
 const key=row=>JSON.stringify([row.platform_id,row.connection_id]);
 const platform=id=>directory.find(p=>p.id===id);
 const current=()=>rows.find(row=>key(row)===selected&&row.platform_id===activePlatform);
 const componentOnly=row=>row?.binding_provider==='WECHAT_THIRD_PARTY';
 const official=row=>row.platform_id===wechatPlatform&&row.official_profile?.state==='ACTIVE'?row.official_profile:null;
 const name=row=>{
   const info=official(row);
   return ((info?.use_official||Number.isSafeInteger(info?.identity_verified_at))&&info?.nickname)||row.presentation?.display_name||'';
 };
 const platformNames=new Map([['wechat_official_account','公众号'],['x','X'],['xiaohongshu','小红书']]);
 const platformName=id=>platformNames.get(id);
 const assetLabels={characters:'形象',images:'图片',gif:'动图',video:'视频',audio:'音频',articles:'文章',sources:'信源库',ark:'方舟资产'};
 const modelAliases=new Map([['providers','video'],['video-providers','video'],['gif-providers','gif'],['audio-providers','music']]);
 const modelSections=new Map([...document.querySelectorAll('#wbModels [data-model-pane]')].map(pane=>[pane.dataset.modelPane,pane]));
 const modelLayout=OAModelLayout();
 const modelTiles=new Map([...$('wbModelGrid').querySelectorAll('[data-model-id]')].map(tile=>[tile.dataset.modelId,tile]));
 const modelGroupOf=(group,alias)=>modelSections.has(group)?group:modelAliases.get(alias)||'';
 const modelId=value=>modelTiles.has(value)?value:'';
 let modelGroup='',activeModel='',modelDetailTrigger=null;
 const studioRoutes=new Map([
   ['jiusera-monitor',{section:'monitor'}],['jiusera-canvas',{section:'desk'}],['jiusera-assets',{section:'assets'}],
   ['media',{section:'monitor'}],...Object.keys(assetLabels).map(kind=>[kind,{section:'assets',kind}])
 ]);
 const studioURLs={monitor:'jiusera-monitor',desk:'jiusera-canvas',assets:'jiusera-assets'};
 const lunifyRoutes=new Set(['l-unify-home','l-unify-songs','l-unify']);
 const lunifyFields=['project','song','version'];
 function lunifySelection(params){
   const selection={};
   for(const field of lunifyFields){
     const value=params.get(field)||params.get(field+'_id');
     if(value)selection[field]=value;
   }
   return selection.project?selection:undefined;
 }
 function lunifySelectionFromURL(query){
   const fragment=new URLSearchParams(location.hash.slice(1));
   if(fragment.get('view')==='l-unify')return lunifySelection(fragment);
   return lunifySelection(query);
 }
 function route(value){
   if(value==='home')return homeView;
   if(value==='studio-showcase')return 'jiusera-assets';
   if(value==='settings')return 'about';
   if(modelAliases.has(value))return 'models';
   return value==='about'||value==='published'||['models','audio-workspace','profile','music-recipes',douyinPlatform].includes(value)||lunifyRoutes.has(value)||value==='openahoy'||studioRoutes.has(value)||platformNames.has(value)?value:'';
 }
 function routeFromURL(){
   const hash=location.hash.slice(1),query=new URLSearchParams(location.search),fragment=new URLSearchParams(hash);
   return [fragment.get('view'),fragment.get('platform'),query.get('view'),query.get('platform'),hash].map(route).find(Boolean)||'';
 }
 function launchFromURL(){
   const target=routeFromURL(),query=new URLSearchParams(location.search);
   if(target==='models'){
     const hash=location.hash.slice(1),fragment=new URLSearchParams(hash);
     const fragmentRoute=[fragment.get('view'),fragment.get('platform'),hash].find(value=>route(value)===target);
     const scope=fragmentRoute?fragment:query;
     const alias=fragmentRoute||[query.get('view'),query.get('platform')].find(value=>route(value)===target);
     return {target,modelSection:modelGroupOf(scope.get('group'),alias),modelProvider:modelId(scope.get('provider'))};
   }
   if(accountRoutes.has(target)){
     const fragment=new URLSearchParams(location.hash.slice(1));
     const fromFragment=route(fragment.get('view'))===target||route(fragment.get('platform'))===target;
     const scope=fromFragment?fragment:query;
     return {target,connection:scope.get('connection_id')||'',page:scope.get('tab')};
   }
   const fragment=new URLSearchParams(location.hash.slice(1));
   const mvSource=fragment.has('view')?fragment:query;
   if((target==='jiusera-monitor'||target==='media'||target==='l-unify'&&mvSource.get('video')==='1')&&['project','work'].every(f=>/^[a-f0-9]{32}$/.test(mvSource.get(f)||'')))
     return {target,imwVideo:true,shot:{kind:'mv-work',scope:{project_id:mvSource.get('project'),work_id:mvSource.get('work')}},
       musicSelection:target==='l-unify'&&lunifyFields.every(k=>mvSource.get(k))?lunifySelection(mvSource):undefined};
   const fields=['project','work','scene','shot','revision'];
   const shotScope=fragment.get('view')==='jiusera-canvas'&&fragment.has('project')?fragment:query;
   const identifiers=fields.map(field=>shotScope.get(field));
   if((!target||target==='jiusera-canvas')&&identifiers.every(value=>/^[a-f0-9]{32}$/.test(value||''))){
     const scope=Object.fromEntries(fields.map((field,index)=>[field+'_id',identifiers[index]]));
     return {target:'jiusera-canvas',shot:{scope,tab:shotScope.get('tab')}};
   }
   const musicScope=fragment.get('view')===target?fragment:query;
   if(target==='l-unify-songs'){
     const project=musicScope.get('project')||musicScope.get('project_id')||'';
     return {target,musicProject:/^[a-f0-9]{32}$/.test(project)?project:undefined};
   }
   if(target==='l-unify'){
     const feature=musicScope.get('feature');
     if(musicScope.get('video')!=='1'&&['project','work'].every(k=>/^[a-f0-9]{32}$/.test(musicScope.get(k)||'')))
       return {target,musicSelection:lunifySelection(musicScope),foldedScope:{project_id:musicScope.get('project'),work_id:musicScope.get('work')}};

     return {target,imwVideo:musicScope.get('video')==='1',musicSelection:lunifyFields.every(k=>musicScope.get(k)||musicScope.get(k+'_id'))?lunifySelectionFromURL(query):undefined,musicFeature:['master','solo'].includes(feature)?feature:undefined};
   }
   return {target};
 }
 const addressLaunch=launchFromURL();
 function clearAccountQuery(url){
   for(const field of ['view','platform']){
     const target=route(url.searchParams.get(field));
     if(accountRoutes.has(target)||target==='models')url.searchParams.delete(field);
   }
   if(routeFromURL()==='models')for(const field of ['group','provider'])url.searchParams.delete(field);
   if(accountRoutes.has(routeFromURL())){
     url.searchParams.delete('connection_id');
     url.searchParams.delete('tab');
   }
 }
 function updateAccountURL(target,connection='',tab,{push=false}={}){
   try{
     if(!['http:','https:','file:'].includes(location.protocol))return;
     const url=new URL(location.href);
     clearAccountQuery(url);
     const fragment=new URLSearchParams();
     if(target)fragment.set('view',target);
     if(accountRoutes.has(target)){
       if(connection)fragment.set('connection_id',connection);
       if(tab==='capabilities'&&(target===wechatPlatform||target===xPlatform))fragment.set('tab',tab);
       else{
         if(target===wechatPlatform&&connection&&wechatPages.includes(tab)&&tab!=='home')fragment.set('tab',tab);
         if(target===xPlatform&&connection&&xPageFor(tab,connection)!=='home')fragment.set('tab',xPageFor(tab,connection));
       }
     }
     url.hash=fragment.toString();
     if(url.href!==location.href)history[push?'pushState':'replaceState'](history.state,'',url);
   }catch(_){}
 }
 const initializedEditors=new Set();let xManagement=null,xhsManagement=null,projectContext=null,contextOpen=false;
 const localExports=new Map(),selectedByPlatform=new Map();let selectEpoch=0,platformEpoch=0,selectionIntent=0,pendingSelection=null;
 const hostDownloadsUnknown=new Set();
 async function hostDownload(resource, onUnknown){
   let result;
   try{result=await rpc('ui/download-file',{contents:[{type:'resource',resource}]});}
   catch(error){
     if(error.rpcCode===-32601||error.rpcCode===-32602)return {state:'HOST_DOWNLOAD_REJECTED'};
     onUnknown();return {state:'HOST_DOWNLOAD_UNCONFIRMED'};
   }
   if(result?.isError===true)return {state:'HOST_DOWNLOAD_REJECTED'};
   if(result&&typeof result==='object'&&!Array.isArray(result)&&
      (result.isError===false||result.isError===undefined))return {state:'HOST_DOWNLOADED'};
   onUnknown();return {state:'HOST_DOWNLOAD_UNCONFIRMED'};
 }
 const editors=new Map(Object.entries(OAPlatformSettings).map(([id,adapter])=>[id,adapter.mount((operation,args)=>platformCall(id,operation,args),()=>{navigationEpoch++;},{
  templateCall:(name,args)=>tool(name,args),
  bindCardContext:cardContext.bind,
  async configurationSources(connection_id,templates){
   if(templates.length){
    const catalog=content(await tool('own.templates.read',{view:'catalog'}));
    const known=[...catalog.templates,...(catalog.archived_templates||[])];
    if(templates.some(ref=>!known.some(item=>['id','version','manifest_sha256'].every(key=>item[key]===ref[key]))))
      throw new Error('RULES_CONFIG_TEMPLATE_UNAVAILABLE');
   }
   const current=content(await tool('wce.ui.projects.action',{operation:'READ',
    arguments:{platform_id:'wechat_official_account',connection_id}}));
   if(!current.project)return {project:null};
   const skills=current.settings.skills.map(id=>current.sources.find(row=>row.id===id&&row.kind==='skill'));
   if(skills.some(row=>!row||row.status!=='CURRENT'))throw new Error('RULES_CONFIG_PROJECT_CHANGED');
   return {project:{id:current.project.id,source_digest:current.project.source_digest,
    skills:skills.map(({id,sha256})=>({id,sha256}))}};
  },
  sendChatRequest,
  openProjectSettings:()=>$('contextSettingsTab').click(),
  openWechatArticles:()=>setWechatPage('articles',{push:wechatPage==='article-data'}),
  templateConnections(){return view==='platform'&&activePlatform===id?
    rows.filter(r=>r.platform_id===id&&['BOUND','BOUND_IDLE','CONNECTED','BUSY'].includes(r.state))
      .map(r=>({connection_id:r.connection_id,name:name(r)})):[];},
  templateTarget(){const row=current(),capture=navigationEpoch;return row&&row.platform_id===id&&(!componentOnly(row)||row.state==='BOUND_IDLE')?{connection_id:row.connection_id,binding_revision:row.binding_revision,name:name(row),official_profile:row.official_profile,component_grant:row.component_grant,component_only:componentOnly(row),isCurrent:()=>{const live=current();return !closed&&ready&&navigationEpoch===capture&&live&&key(live)===key(row)&&live.account_id===row.account_id&&live.binding_revision===row.binding_revision&&live.component_grant?.generation===row.component_grant?.generation;}}:null;},
  accountStatus(){setWechatPage('profile');},
  async templateDownload(m,getBytes,{queryOnly=false,onDispatch=()=>{}}={}){
   if(hostCapabilities.downloadFile){
    if(queryOnly)throw new Error('TEMPLATE_DOWNLOAD_UNKNOWN');
    const raw=await getBytes();let binary='';for(const byte of raw)binary+=String.fromCharCode(byte);
    return hostDownload({uri:'openahoy-template://download/'+encodeURIComponent(m.id+'-'+m.version+'.zip'),
      mimeType:'application/zip',blob:btoa(binary)},onDispatch);
   }
   onDispatch();return content(await tool('wce.ui.templates.download',{template_id:m.id,version:m.version,manifest_sha256:m.manifest_sha256,action:queryOnly?'query':'write'}));
  },
  async openLink(url){
   if(!hostCapabilities.openLinks)throw new Error('HOST_OPEN_LINK_UNAVAILABLE');
   const result=await rpc('ui/open-link',{url});if(!result||result.isError)throw new Error('HOST_OPEN_LINK_FAILED');return result;
  },
  async downloadFile(text,filename,{connection_id,queryOnly=false}={}){
   const row=current();if(!row||row.connection_id!==connection_id)throw new Error('RULES_CONFIG_TARGET_CHANGED');
   if(hostCapabilities.downloadFile){
    if(queryOnly||hostDownloadsUnknown.has(row.connection_id))throw new Error('RULES_DOWNLOAD_UNKNOWN');
    const result=await hostDownload({uri:'openahoy-config://download/'+encodeURIComponent(filename),
      mimeType:'application/json',text},()=>hostDownloadsUnknown.add(row.connection_id));
    if(result.state==='HOST_DOWNLOAD_REJECTED')throw new Error('RULES_DOWNLOAD_FAILED');
    if(result.state==='HOST_DOWNLOAD_UNCONFIRMED')throw new Error('RULES_DOWNLOAD_UNKNOWN');
    return result;
   }
   // Only absent host capability uses the separately declared app-only export.
   // A refused or uncertain host download never comes through this path.
   let original=localExports.get(row.connection_id),query=!!original;
   if(queryOnly&&!original)throw new Error('RULES_EXPORT_ORIGINAL_UNAVAILABLE');
   if(!original){original={connection_id:row.connection_id,export_id:'config-'+[...crypto.getRandomValues(new Uint8Array(16))].map(v=>v.toString(16).padStart(2,'0')).join(''),configuration:text};localExports.set(row.connection_id,original);}
   try{
    const result=await platformCall(row.platform_id,'EXPORT_CONFIG',{...original,action:query?'query':'write'});
    if(result?.isError||!result?.structuredContent)throw new Error(result?.structuredContent?.error||'CONFIG_EXPORT_UNAVAILABLE');
    const value=result.structuredContent;
    if(value.export_id!==original.export_id)throw new Error('CONFIG_EXPORT_RESULT_UNKNOWN');
    if(value.state==='CONFIG_EXPORT_NOT_FOUND'){localExports.delete(row.connection_id);return value;}
    if(value.state!=='CONFIG_EXPORTED')return {state:'CONFIG_EXPORT_PENDING'};
    const bytes=new TextEncoder().encode(original.configuration),expected=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');
    if(value.sha256!==expected||value.utf8_bytes!==bytes.length||value.destination!=='Downloads'||!['Jiusera-配置-','OpenAhoy-配置-'].some(prefix=>value.filename===prefix+original.export_id.slice(7)+'.json'))throw new Error('CONFIG_EXPORT_RESULT_UNKNOWN');
    localExports.delete(row.connection_id);return {...value,from_query:query};
   }catch(error){
    if(['CONFIG_EXPORT_INVALID','CONFIG_EXPORT_ACCOUNT_MISMATCH'].includes(error.message)){localExports.delete(row.connection_id);throw new Error(error.message);}
    return {state:'CONFIG_EXPORT_PENDING'};
   }
  }
 })]));
 function dispose(){productProfile.dispose();xOverviewCredits.dispose();xRelations.close();OAWorkspaceTheme.dispose();disableIMW();OAStudio.dispose();homeIntro?.close();showMedia('');studioSound.close();video.dispose();if(audioMode)audioWorkspace.close();xManagement?.dispose();xhsManagement?.dispose();projectContext?.dispose();closed=true;ready=false;for(const editor of editors.values())editor.setReady(false);
   for(const p of pending.values()){clearTimeout(p.timer);p.reject(new Error('VIEW_CLOSED'));}pending.clear();lateReads.clear();
   for(const el of document.querySelectorAll('button,input,select,textarea'))el.disabled=true;
 }
 function discardLateRead(group='install-status'){
   const id=lateReads.get(group);
   if(pending.get(id)?.late){
     const previous=pending.get(id);pending.delete(id);previous.reject(Error('VIEW_CLOSED'));
   }
   lateReads.delete(group);
 }
 function rpc(method,params,timeout=35000,onProgress,onLateResult,group='install-status'){return new Promise((resolve,reject)=>{
   if(closed){reject(new Error('VIEW_CLOSED'));return;}
   if(onLateResult)discardLateRead(group);
   const id=++counter,timer=setTimeout(()=>{
     pending.delete(id);
     if(onLateResult&&lateReads.get(group)===id){
       // Retain only the current expired read per independent UI surface.
       pending.set(id,{resolve:onLateResult,reject:error=>onLateResult(undefined,error),group,late:true});
     }
     reject(new Error('HOST_TIMEOUT'));
   },timeout);
   if(onLateResult)lateReads.set(group,id);
   pending.set(id,{resolve,reject,timer,onProgress,group:onLateResult?group:undefined});
   if(onProgress)params={...params,_meta:{...params._meta,progressToken:id}};
   bridge.postMessage({jsonrpc:'2.0',id,method,params},'*');
 });}
 addEventListener('message',event=>{
   if(event.source!==bridge||event.data?.jsonrpc!=='2.0')return;
   const v=event.data;
   if(v.method==='notifications/progress'&&!Object.hasOwn(v,'id')){
     const {progressToken,message}=v.params||{};
     if(typeof message==='string'&&message.length<=1024)pending.get(progressToken)?.onProgress?.(message);
     return;
   }
   if(v.method==='ui/notifications/tool-input'&&!Object.hasOwn(v,'id')){
     const args=v.params?.arguments;
     const target=route(args?.view)||route(args?.platform_id);
     // The host can deliver launch arguments after initialization. Accept one
     // explicit launch per frame, unless the URL or the user already chose.
     if(target&&!closed&&!addressLaunch.target&&!hostLaunch&&!explicitNavigation){
       hostLaunch={target,connection:typeof args?.connection_id==='string'?args.connection_id:'',
         modelSection:target==='models'?modelGroupOf(args?.group,args?.view||args?.platform_id):undefined,modelProvider:modelId(args?.provider)};
       if(ready&&view===homeView&&target!==homeView)void openView(target,hostLaunch);
     }
     return;
   }
   if(v.method==='ui/notifications/host-context-changed'&&!Object.hasOwn(v,'id')){if(ready&&!closed)OAWorkspaceTheme.host(v.params);return;}
   if(v.method==='ui/resource-teardown'){
     if(!Object.hasOwn(v,'id'))return;
     if(!['string','number'].includes(typeof v.id)||!v.params||typeof v.params!=='object'||Array.isArray(v.params)||Object.keys(v.params).length||Object.hasOwn(v,'result')||Object.hasOwn(v,'error')){
       bridge.postMessage({jsonrpc:'2.0',id:v.id,error:{code:-32602,message:'Invalid params'}},'*');return;
     }
     dispose();bridge.postMessage({jsonrpc:'2.0',id:v.id,result:{}},'*');return;
   }
   const item=pending.get(v.id);if(!item)return;clearTimeout(item.timer);pending.delete(v.id);
   if(item.group&&lateReads.get(item.group)===v.id)lateReads.delete(item.group);
   if(v.method||v.error||!Object.hasOwn(v,'result')){
     const error=new Error('HOST_ERROR');
     if(!v.method&&!Object.hasOwn(v,'result')&&Number.isInteger(v.error?.code))error.rpcCode=v.error.code;
     item.reject(error);
   }else item.resolve(v.result);
 });
 async function tool(name,args,onProgress,onLateResult,lateGroup){
   if(!ready||!allowed.has(name))throw new Error('UI_TOOL_UNAVAILABLE');
   const imageGeneration=name==='image.ark.canvas'&&args.action==='generate';
   const credits=name==='x.ui.action'&&args.operation==='BILLING'&&args.arguments?.binding_revision;
   const analyticsRead=name==='wce.ui.wechat.analytics';
   return rpc('tools/call',{name,arguments:args},imageGeneration?240000:credits?70000:analyticsRead?55000:35000,imageGeneration?onProgress:undefined,onLateResult,lateGroup);
 }
 function content(result){if(result?.isError||!result?.structuredContent)throw new Error('MANAGEMENT_READ_FAILED');return result.structuredContent;}
 async function readPanelTool(name,args,current,group){
   while(!closed&&current()){
     const result=await new Promise((resolve,reject)=>{
       const late=(reply,error)=>error?reject(error):resolve(reply);
       tool(name,args,undefined,late,group).then(resolve,error=>{
         if(error.message!=='HOST_TIMEOUT'||!current())reject(error);
       });
     });
     if(!current())break;
     if(result.structuredContent?.state!=='READ_DEFERRED')return result;
     await new Promise(resolve=>setTimeout(resolve,750));
   }
   throw Error('VIEW_CLOSED');
 }
 function readWechatPanel(managed,action,args,current,surface){
   const source=managed?'managed_action':'direct_action';
   return readPanelTool('wce.ui.wechat.analytics',{...args,[source]:action},current,surface+':'+action);
 }
 OAWritingRules(async args=>{
   const result=await tool('wce.ui.writing.rules',args);
   if(result?.isError)throw Error(result.structuredContent?.error);
   return content(result);
 });
 async function platformCall(id,operation,args){
   const p=platform(id);if(!p)throw new Error('PLATFORM_UNSUPPORTED');
   if(['READ_RULES','SAVE_RULES','RESTORE_RULES','EXPORT_CONFIG'].includes(operation)){
     if(!p.settings_supported||!editors.has(id))throw new Error('PLATFORM_SETTINGS_UNAVAILABLE');
     if((args.scope==='account'||operation==='EXPORT_CONFIG')&&!rows.some(row=>row.platform_id===id&&row.connection_id===args.connection_id))throw new Error('PLATFORM_ACCOUNT_MISMATCH');
   }else if(!['OPEN_BINDING','OPEN_SECURITY','BINDING_CHECK','BINDING_BEGIN','BINDING_SUBMIT','BINDING_STATUS','BINDING_CANCEL','BINDING_RESUME'].includes(operation)||!p.binding_supported)throw new Error('PLATFORM_BINDING_UNAVAILABLE');
   return tool('wce.ui.platform.action',{platform_id:id,operation,arguments:args});
 }
 function bindingPlatform(){return platform(activePlatform)||null;}
 function buttons(){
   const p=bindingPlatform(),row=current();
   $('accountBackend').parentElement.hidden=activePlatform!=='wechat_official_account';$('wechatBackendHelp').hidden=activePlatform!=='wechat_official_account';
   $('refresh').disabled=!ready||refreshing||launching;
   $('refresh').setAttribute('aria-busy',String(refreshing));
   const addLabel=activePlatform==='xiaohongshu'?'扫码绑定小红书':activePlatform==='x'?'绑定 X 账号':'绑定账号';
   OAUI.set($('showAdd').querySelector('span'),addLabel);OAUI.attr($('showAdd'),'aria-label',addLabel);OAUI.attr($('showAdd'),'title',addLabel);
   $('showAdd').disabled=!ready||refreshing||launching||!p?.binding_supported||
     (activePlatform==='xiaohongshu'&&!(xhsManagement?.canBegin()));
   addWechatAccount.disabled=$('showAdd').disabled;
   $('accountRules').disabled=!ready||refreshing||!row||(componentOnly(row)&&row.state!=='BOUND_IDLE')||!platform(row.platform_id)?.settings_supported||!editors.has(row.platform_id);
   $('accountImport').disabled=$('accountRules').disabled;
   $('accountCreate').disabled=$('accountRules').disabled;
   $('accountBackend').disabled=!ready||backendOpening||!row||!editors.get(row.platform_id)?.openBackend;
 }
 function showSettings(id){
   const p=platform(id),editor=editors.get(id),supported=!!p?.settings_supported&&!!editor;
   paintAccountHeader();
   if(p&&platformName(id))OAUI.set($('platformHelp'),p.settings_help||'');else OAUI.raw($('platformHelp'),p?.settings_help||'');$('unsupportedSettings').hidden=supported;
   for(const el of document.querySelectorAll('#settingsPanel [data-platform-id]'))el.hidden=!supported||el.dataset.platformId!==id;
   $('xSettings').hidden=id!=='x';if(id==='x')$('unsupportedSettings').hidden=true;
   projectContext.showXSummary(id==='x'&&isXWorkspace()&&xPage==='settings'&&!contextOpen);
   syncXSpending();
   $('xhsSettings').hidden=id!=='xiaohongshu';if(id==='xiaohongshu')$('unsupportedSettings').hidden=true;
   $('contextSettingsTab').setAttribute('aria-selected',String(contextOpen));$('platformSettingsTab').setAttribute('aria-selected',String(!contextOpen));
   $('projectContextPanel').hidden=!contextOpen;
   const x=isXWorkspace(),row=x?current():null,home=Boolean(row&&xPage==='home'&&!xBindingOpen);
   $('xHome').hidden=!home;
   $('xOverview').hidden=!x||Boolean(platformConnection)||xBindingOpen||checkingPlatform();
   $('xWorkspaceHome').hidden=!row||xPage==='home'||xBindingOpen||checkingPlatform();
   $('xPlatformOverviewBack').setAttribute('aria-current',x&&!platformConnection&&!checkingPlatform()?'page':'false');
   if(x){
     $('settingsPanel').hidden=checkingPlatform()||!xBindingOpen&&(!row||xPage==='home');
     syncXHome();syncXOverview();xOverviewCredits.sync();
   } else if (isWechat()&&checkingPlatform()) {
     $('settingsPanel').hidden=true;
   }

   syncCapabilities();
   if(contextOpen){$('wechatSettings').hidden=true;$('xSettings').hidden=true;$('xhsSettings').hidden=true;$('unsupportedSettings').hidden=true;}
   return supported;
 }
 async function selectPlatform(id,{focus,user,connection,page}){
   showMedia('');const intent=++platformEpoch;selectEpoch++;selectionIntent++;navigationEpoch++;
   const wasWechatCheck=isWechat()&&checkingPlatform();
   closeXTools();activePlatform=id;
   if(id===xPlatform){xPage=xPageFor(page,connection);contextOpen=false;projectContext.deactivate();}
   else $('xHome').hidden=$('xOverview').hidden=$('xWorkspaceHome').hidden=true;

   accountsExpanded=user||!compactAccounts.matches;
   if(isWechat()){
     wechatPage=wechatAccountPage(connection,page);
     wechatConnection=connection;wechatMissing=false;selected='';
     contextOpen=false;projectContext.deactivate();projectContext.target(id,'',rows);
   }
   if(isAccountWorkspace()){platformRail.collapse();platformConnection=connection;selected='';}
   if(id===wechatPlatform&&wasWechatCheck!==checkingPlatform())renderedAccounts=[];
   paintAccountHeader();renderView();renderPlatforms();await renderAccounts();if(closed||intent!==platformEpoch||view!=='platform'||activePlatform!==id)return;showSettings(id);
   if(id==='x'&&ready&&current()&&xPage!=='home'&&!contextOpen&&!checkingPlatform()){
     await xManagement.activate();
     if(xPage==='tools'||xPage==='drafts')openXWorkspaceTools(xPage);
   }else xManagement.deactivate();
   if(id==='xiaohongshu'&&ready&&!contextOpen)xhsManagement.activate();else xhsManagement.deactivate();
   $('xCapabilities').hidden=id!=='x';
   if(focus&&checkingPlatform())capabilityCheck.focus();
   else if(focus)(isWechat()?$('wechatAllAccountsBack'):isXWorkspace()&&!platformConnection?$('xPlatformOverviewBack'):isAccountWorkspace()?$('xPlatformBack'):platformButton())?.focus({preventScroll:true});
 }
 function profileImage(a,label){
   if(a?.width!==96||a.height!==96||typeof a.rgba!=='string'||a.rgba.length!==49152)return null;
   try{
     const raw=atob(a.rgba);if(raw.length!==36864)return null;
     const canvas=document.createElement('canvas');canvas.width=canvas.height=96;
     canvas.setAttribute('role','img');OAUI.attr(canvas,'aria-label',label);
     canvas.getContext('2d').putImageData(new ImageData(Uint8ClampedArray.from(raw,c=>c.charCodeAt(0)),96,96),0,0);
     return canvas;
   }catch(_){return null;}
 }
 function avatar(row){
   const box=document.createElement('div');box.className='avatar';box.setAttribute('aria-label',name(row)+'，未设置头像');
   const info=official(row),a=(info?.use_official&&info.avatar)||row.presentation?.avatar;
   if(Number.isSafeInteger(info?.identity_verified_at)&&typeof info.avatar_url==='string'){
     try{
       const url=new URL(info.avatar_url);
       if(['https://mmbiz.qpic.cn','https://mmbiz.qlogo.cn','https://wx.qlogo.cn','https://thirdwx.qlogo.cn'].includes(url.origin)&&url.pathname!=='/'&&!url.search&&!url.hash&&!url.username&&!url.password){
         const img=document.createElement('img');img.alt=OAUI.format('官方头像');img.referrerPolicy='no-referrer';
         img.style.width=img.style.height='100%';img.style.objectFit='cover';
         const fallback=()=>{box.textContent=Array.from(name(row))[0]||'账';box.setAttribute('aria-label',OAUI.format('头像暂不可用'));};
         fallback();
         img.addEventListener('load',()=>{box.replaceChildren(img);box.setAttribute('aria-label',img.alt);},{once:true});
         img.referrerPolicy='no-referrer';img.src=url.href;return box;
       }
     }catch(_){}
   }
   if(row.platform_id===douyinPlatform&&['image/jpeg','image/png','image/webp'].includes(a?.mime)&&
      typeof a.data==='string'&&a.data.length<=65536&&/^[A-Za-z0-9+/]+={0,2}$/.test(a.data)){
     const img=document.createElement('img');
     img.src='data:'+a.mime+';base64,'+a.data;img.alt='';
     img.style.width=img.style.height='100%';img.style.objectFit='cover';
     img.addEventListener('error',()=>{box.textContent=Array.from(name(row))[0]||'账';box.setAttribute('aria-label',name(row)+'，未设置头像');},{once:true});
     box.append(img);box.setAttribute('aria-label',name(row)+'头像');return box;
   }
   if(row.platform_id==='x'&&typeof row.profile_image_url==='string'&&/^https:\/\/pbs\.twimg\.com\/profile_images\/[A-Za-z0-9_./-]+$/.test(row.profile_image_url)){
    const img=document.createElement('img');img.src=row.profile_image_url;img.alt=name(row)+'头像';img.referrerPolicy='no-referrer';img.style.width=img.style.height='100%';box.append(img);return box;
   }
   const canvas=profileImage(a,'头像');
   if(canvas){canvas.style.width=canvas.style.height='100%';box.append(canvas);box.setAttribute('aria-label',name(row)+'头像');return box;}
   box.textContent=Array.from(name(row))[0]||'账';return box;
 }
 let removalTarget=null, removalNavigation=0, removalFromBoard=false, removing=false;
 const removalDialog=$('accountRemoveDialog');
 const recoveryDialog=$('accountRecoveryDialog');
 document.body.append(removalDialog,recoveryDialog);
 let recoveryTarget=null,recoveryCheck=null;
 async function storageRecovery(row,action){
   if(recoveryTarget!==row)return;
   const button=$('accountRecoveryAsk'),status=$('accountRecoveryStatus');
   try{
     const result=content(await tool('wce.ui.wechat.storage_recovery',{action}));
     if(recoveryTarget!==row)return;
     button.hidden=result.state!=='READY_FOR_CONFIRMATION';
     button.disabled=false;
     if(result.state==='READY_FOR_CONFIRMATION'){
       OAUI.raw($('accountRecoveryTarget'),result.appids.join(' · '));
       OAUI.set(status,'已核对两个原绑定。请在 macOS 中确认恢复。');
     }else if(result.state==='PENDING'){
       OAUI.set(status,'等待 macOS 本人确认。');
       recoveryCheck=setTimeout(()=>void storageRecovery(row,'status'),1000);
     }else if(result.state==='COMMITTED'){
       const observed=await refresh({afterWrite:true});
       if(recoveryTarget!==row)return;
       const live=observed?.find(item=>key(item)===key(row));
       OAUI.set(status,live&&['BOUND','BOUND_IDLE','CONNECTED','BUSY'].includes(live.state)
         ?'原公众号绑定已恢复，列表已更新。':'原恢复记录已验证。账号列表暂未确认，请刷新查看。');
     }else if(result.state==='VERIFY_REQUIRED'){
       OAUI.set(status,'找到了原恢复记录。请保持 macOS 已登录且解锁，再刷新检查。');
     }else if(result.code==='CONNECTION_RECOVERY_CONFIRMATION_CANCELLED'){
       OAUI.set(status,'已取消。关闭后可重新检查。');
     }else if(result.code==='CONNECTION_RECOVERY_WITNESS_UNAVAILABLE'){
       OAUI.set(status,'当前安装无法保护恢复凭据。请等待可用的更新。');
     }else{
       OAUI.set(status,'暂时无法恢复原绑定。');
     }
   }catch(_){
     if(recoveryTarget===row)OAUI.set(status,'暂时无法检查本机恢复。');
   }
 }
 function recoveryAction(row){
   const button=document.createElement('button');
   button.type='button';button.className='oa-account-recovery';
   OAUI.set(button,'查看恢复方法');
   button.onclick=()=>{
     if(closed||activePlatform!==row.platform_id||!rows.includes(row))return;
     recoveryTarget=row;
     OAUI.raw($('accountRecoveryTarget'),[row.label,row.recovery.registered_appid].filter(Boolean).join(' · '));
     const reason={STORAGE_IDENTITY_CHANGED:'本机存储编号已变，原账号仍在登记中。',
                   CHECK_RECOVERY_WITNESS:'请先检查已保存的本机恢复记录。'};
     OAUI.set($('accountRecoveryReason'),reason[row.recovery.kind]||'暂时无法核实本机绑定，需先检查原登记。');
     OAUI.set($('accountRecoveryStatus'),'');
     $('accountRecoveryAsk').hidden=true;
     $('accountRecoveryAsk').disabled=false;
     $('accountRecoveryRemove').hidden=!row.recovery.local_revision;
     recoveryDialog.showModal();
     void storageRecovery(row,'inspect');
   };
   return button;
 }
 $('accountRecoveryClose').onclick=()=>recoveryDialog.close();
 recoveryDialog.addEventListener('close',()=>{clearTimeout(recoveryCheck);recoveryTarget=null;});
 $('accountRecoveryRemove').onclick=event=>{
   if(recoveryTarget)requestAccountRemoval(recoveryTarget,event);
 };
 $('accountRecoveryAsk').onclick=async event=>{
   const row=recoveryTarget;
   if(!event.isTrusted||!row||row.platform_id!==activePlatform)return;
   const live=rows.find(item=>key(item)===key(row));
   if(!live?.recovery||live.recovery.kind!==row.recovery.kind||
      live.recovery.registered_appid!==row.recovery.registered_appid){
     $('accountRecoveryAsk').hidden=true;
     OAUI.set($('accountRecoveryStatus'),'账号状态已变化，请关闭后查看最新列表。');
     return;
   }
   $('accountRecoveryAsk').disabled=true;
   await storageRecovery(row,'confirm');
 };
 function accountMenu(row,bindingAvailable){
   const menu=document.createElement('details'),toggle=document.createElement('summary');
   const actions=document.createElement('div'),rebind=document.createElement('button'),remove=document.createElement('button');
   menu.className='oa-account-menu';
   const wechat=row.platform_id===wechatPlatform;
   toggle.textContent=wechat?'':'⋯';toggle.dataset.oaHint='';
   if(wechat){
     menu.classList.add('oa-wechat-account-actions');
     const chevron=document.createElement('span');chevron.setAttribute('aria-hidden','true');toggle.append(chevron);
     toggle.setAttribute('aria-expanded','false');
     menu.addEventListener('toggle',()=>toggle.setAttribute('aria-expanded',String(menu.open)));
   }
   OAUI.attr(toggle,'aria-label','{0} 的更多操作',name(row)||row.account_id);
   remove.type='button';remove.className='oa-account-remove';OAUI.set(remove,'移除账号');
   remove.onclick=event=>{menu.open=false;requestAccountRemoval(row,event);};
   rebind.type='button';OAUI.set(rebind,wechatBindingStale(row)?'核对授权状态':'重新绑定');
   rebind.onclick=async event=>{
     if(!event.isTrusted||!ready||closed||removing||(!wechat&&refreshing)||activePlatform!==row.platform_id)return;
     menu.open=false;
     if(wechat){
       const live=rows.find(item=>key(item)===key(row)&&item.account_id===row.account_id&&item.binding_revision===row.binding_revision);
       if(live)return wechatBindingStale(live)?refreshWechatWorkspace():openWechatBinding(live,toggle);
       return;
     }
     await select(key(row));
     const chosen=current();
     if(closed||!chosen||key(chosen)!==key(row)||chosen.binding_revision!==row.binding_revision)return;
     if(row.platform_id==='xiaohongshu')return xhsManagement.reconnect(row.connection_id);
     await openXAuthorization(true);
   };
   if(row.platform_id==='x'){
     const developer=document.createElement('button');developer.type='button';
     OAUI.raw(developer,'X Developer Console');
     developer.onclick=()=>{menu.open=false;void openXDeveloper(row);};
     actions.append(developer);
   }
   if(row.platform_id===wechatPlatform){
     const status=document.createElement('button');status.type='button';OAUI.set(status,'当前状态与账号详情');
     status.onclick=async()=>{
       menu.open=false;
       const live=rows.find(item=>key(item)===key(row)&&item.account_id===row.account_id);
       if(!isWechat()||!live)return;
       await showWechatStatus(live);
     };
     OAUI.set(remove,'删除解绑');
     const metadata=document.createElement('dl');metadata.className='oa-wechat-account-details';
     for(const [caption,value] of [['账号标识',row.account_id||row.connection_id],
         ['绑定状态',OAUI.message(accountState(row))],
         ...(row.component_grant?[['授权最近核对',wechatBindingObserved(row)||OAUI.message('未返回')]]:[]),
         ['粉丝数读回时间',null]]){
       const term=document.createElement('dt'),definition=document.createElement('dd');
       OAUI.set(term,caption);
       if(value!==null)OAUI.set(definition,'{0}',value);
       else{definition.className='oa-account-audience-date';OAUI.set(definition,'未读到');}
       metadata.append(term,definition);
     }
     actions.append(metadata,rebind,status,remove);
   }else if(bindingAvailable)actions.append(rebind,remove);
   menu.append(toggle,actions);
   if(!wechat)bindWorkspacePopover(menu);
   return menu;
 }
 function placeWorkspacePopover(anchor,popup,{size=224,start=false,limit=Infinity,inward=false,outward=false}={}){
   const box=anchor.getBoundingClientRect(),root=document.documentElement;
   const width=Math.min(size,root.clientWidth-16);
   const left=Math.max(8,Math.min(root.clientWidth-width-8,start?box.left:box.right-width));
   if(outward){
     const side=Math.round(box.right)+6, width=Math.min(size,root.clientWidth-side-8);
     if(width>=92){
       const height=Math.min(root.clientHeight-16,popup.scrollHeight+2);
       const top=Math.min(root.clientHeight-height-8,Math.max(8,box.top));
       Object.assign(popup.style,{width:width+'px',left:side+'px',maxHeight:height+'px',top:top+'px',bottom:'auto'});
       return;
     }
   }
   if(inward){
     const height=Math.min(root.clientHeight-16,popup.scrollHeight+2);
     const top=Math.min(root.clientHeight-height-8,Math.max(8,box.top+(box.height-height)/2));
     Object.assign(popup.style,{width:width+'px',left:Math.max(8,box.left-width-6)+'px',
       maxHeight:height+'px',top:top+'px',bottom:'auto'});
     return;
   }
   const below=root.clientHeight-box.bottom-12,above=box.top-12;
   const down=below>=Math.min(popup.scrollHeight,180)||below>=above;
   Object.assign(popup.style,{width:width+'px',left:left+'px',maxHeight:Math.min(limit,Math.max(48,down?below:above))+'px',
     top:down?box.bottom+4+'px':'auto',bottom:down?'auto':root.clientHeight-box.top+4+'px'});
 }
 function unmountWorkspacePopover(popup){
   if(!popup.hasAttribute('popover'))return;
   if(popup.matches(':popover-open'))popup.hidePopover();
   popup.removeAttribute('popover');popup.classList.remove('oa-workspace-popover');
   for(const property of ['width','left','max-height','top','bottom'])popup.style.removeProperty(property);
 }
 function bindWorkspacePopover(details){
   const anchor=details.querySelector(':scope > summary'),popup=details.querySelector(':scope > div');
   details.addEventListener('toggle',()=>{
     if(details.open&&view==='platform'&&typeof popup.showPopover==='function'){
       popup.setAttribute('popover','manual');
       popup.classList.add('oa-workspace-popover');
       if(!popup.matches(':popover-open'))popup.showPopover();
       placeWorkspacePopover(anchor,popup,{inward:wechatSide.contains(anchor),outward:isXWorkspace()&&platformAccountRail.contains(anchor)});
     }else unmountWorkspacePopover(popup);
   });
 }
 bindWorkspacePopover(document.querySelector('#accountTools details.oa-more-settings'));
 addEventListener('resize',()=>{if(view==='platform'){closeFloatingMenus();syncAccountNavigation();}});
 function closeScrolledPopovers(){
   for(const menu of document.querySelectorAll(floatingMenus))
     if(!menu.classList.contains('oa-wechat-account-actions'))menu.open=false;
 }
 accountList.addEventListener('scroll',closeScrolledPopovers,{passive:true});
 accountPanel.addEventListener('scroll',closeScrolledPopovers,{passive:true});
 $('accountRemoveCancel').onclick=()=>removalDialog.close();
 removalDialog.addEventListener('close',()=>{
   const account=removalTarget;removalTarget=null;
   if(!removing&&account&&isWechat())
     Array.from(accountList.children).find(el=>el.dataset.accountKey===key(account))?.querySelector('summary')?.focus();
 });
 const confirmedWechatRemovals=new Map();
 const sameBinding=(first,second)=>first&&second&&key(first)===key(second)&&
   first.account_id===second.account_id&&first.binding_revision===second.binding_revision&&
   first.component_grant?.generation===second.component_grant?.generation&&
   first.recovery?.local_revision===second.recovery?.local_revision;
 const validAccountSource=(row,board)=>board?view==='openahoy':view==='platform'&&activePlatform===row.platform_id;
 const accountManageable=row=>row.account_id&&/^[a-f0-9]{64}$/.test(row.binding_revision)&&row.error!=='CONNECTION_ENTRY_UNAVAILABLE';
 function requestAccountRemoval(row,event,board=false){
   const legacy=row.recovery?.local_revision;
   if(!event.isTrusted||!ready||closed||refreshing||removing||!validAccountSource(row,board)||
      (!legacy&&!accountManageable(row))||!rows.some(item=>sameBinding(item,row)))return;
   if(recoveryDialog.open)recoveryDialog.close();
   removalTarget=row;removalNavigation=navigationEpoch;removalFromBoard=board;
   OAUI.raw($('accountRemoveTarget'),legacy?[row.label,row.recovery.registered_appid].join(' · '):
     [name(row),platformName(row.platform_id),row.account_id].filter(Boolean).join(' · '));
   OAUI.set($('accountRemoveTitle'),legacy?'移除此旧账号':row.platform_id===wechatPlatform?'解绑并移除':'移除账号');
   OAUI.set($('accountRemoveNote'),legacy?
     '只移除所选的旧本机连接。历史记录、扫码绑定和微信侧授权都保留。':row.platform_id===wechatPlatform?
     '将停止此号在本工作区的连接并移除账号卡。文章、配置及其他账号会保留。微信侧授权可在微信后台管理。':
     '将断开此账号在 Jiusera 的连接并停止后续自动任务。平台账号、内容、资产和操作记录会保留。');
   removalDialog.showModal();
 }
 $('accountRemoveConfirm').onclick=async event=>{
   const row=removalTarget;
   if(!event.isTrusted||!row||removing||closed||!ready||refreshing)return;
   const legacy=row.recovery?.local_revision;
   const fromBoard=removalFromBoard;
   if(!validAccountSource(row,fromBoard)||!rows.some(item=>sameBinding(item,row))||
      removalNavigation!==navigationEpoch){
     removalDialog.close();return;
   }
   removing=true;removalDialog.close();
   let disconnected=false;
   try{
     const result=await tool('wce.ui.management.disconnect',legacy?{
       platform_id:row.platform_id,connection_id:row.connection_id,account_id:row.recovery.registered_appid,
       binding_revision:legacy,legacy_local_only:true
     }:{
       platform_id:row.platform_id,connection_id:row.connection_id,account_id:row.account_id,binding_revision:row.binding_revision,
       ...(row.platform_id===wechatPlatform&&Number.isSafeInteger(row.component_grant?.generation)?
         {expected_grant_generation:row.component_grant.generation}:{})
     });
     const value=content(result);
     disconnected=!result.isError&&value.connection_id===row.connection_id&&value.state==='DISCONNECTED';
     if(disconnected&&row.platform_id===wechatPlatform&&!closed){
       confirmedWechatRemovals.set(key(row),row);
       applyAccountRows(rows.filter(item=>!sameBinding(item,row)),lastPlatformReads);
     }
   }catch(_){}
   finally{
     removing=false;
     if(!closed){
       const observed=await refresh({afterWrite:true});
       const confirmed=observed?.some(item=>key(item)===key(row)&&item.state==='DISCONNECTED');
       const stillVisible=rows.some(item=>key(item)===key(row));
       if(view==='platform'&&activePlatform===row.platform_id){
         const verified=confirmed||(disconnected&&!stillVisible);
         notice(verified?'已从 Jiusera 移除账号。':'请刷新核对账号状态，移除结果尚未确认。',!verified);
       }else if(fromBoard&&view==='openahoy'){
         OAUI.set($('homeStatus'),confirmed||(disconnected&&!stillVisible)?'已从 Jiusera 移除账号。':'移除结果尚未确认，请刷新账号状态。');
       }
     }
   }
 };
 async function readWechatAudience(row,force=false){
   const grant=row.component_grant,managed=componentOnly(row);
   const owner=JSON.stringify([row.connection_id,row.binding_revision,grant?.generation,grant?.state]);
   let slot=audienceCache.get(owner);
   if(!slot){slot={last:null,requested:0,pending:null,reason:''};audienceCache.set(owner,slot);}
   if(slot.pending)return slot.pending;
   const current=()=>({...slot.last,total:slot.last?.total??null,stale:Boolean(slot.last&&slot.reason),reason:slot.reason});
   if(!force&&Date.now()-slot.requested<60000)return current();
   slot.requested=Date.now();
   slot.pending=(async()=>{
     slot.reason='WECHAT_READ_UNAVAILABLE';
     try{
       if(managed&&grant?.state!=='ACTIVE'){slot.reason='GRANT_CHANGED';return current();}
       const reply=await readWechatPanel(managed,'readers_total',{connection_id:row.connection_id},
         ()=>rows.some(candidate=>candidate.platform_id===wechatPlatform&&sameBinding(candidate,row)),
         'wechat-audience:'+row.connection_id);
       const observed=reply?.structuredContent;
       if(reply?.isError||observed?.state!=='OBSERVED'||observed?.source!=='WECHAT_FOLLOWER_TOTAL'||
         managed&&(observed.connection_id!==row.connection_id||observed.grant_generation!==grant.generation)){
         slot.reason=wechatStatisticsFailure(observed);
         return current();
       }
       const total=observed.total;
       const asOf=Number.isSafeInteger(observed.fetched_at)&&observed.fetched_at>0?observed.fetched_at*1000:null;
       if(Number.isSafeInteger(total)&&total>=0){slot.last={total,asOf};slot.reason='';}
     }catch(_){}
     return current();
   })();
   try{
     const value=await slot.pending;
     for(const card of accountList.children){
       const target=card.querySelector('.oa-account-audience');
       if(target?.dataset.audienceOwner===owner)showAudience(target,value);
     }
     return value;
   }finally{slot.pending=null;}
 }
 function showAudience(element,value){
   if(!element.isConnected)return;
   const stamp=element.closest('.oa-wechat-account-card')?.querySelector('.oa-account-audience-date');
   if(!Number.isSafeInteger(value?.total)){
     element.removeAttribute('data-stale');OAUI.set(element,'粉丝数暂不可用');
     if(stamp)OAUI.set(stamp,'未读到');
     return;
   }
   const language=document.documentElement.lang;
   const date=value.asOf?new Intl.DateTimeFormat(language,{dateStyle:'short',timeStyle:'short',
     timeZone:'Asia/Shanghai'}).format(value.asOf):'';
   element.toggleAttribute('data-stale',value.stale===true);
   OAUI.set(element,value.stale?'上次 {0} 位粉丝':'{0} 位粉丝',new Intl.NumberFormat(language).format(value.total));
   const when=date?(value.stale?'上次成功读取 {0} · 当前暂不可读':'数据截至 {0}'):'微信未返回统计时间';
   OAUI.attr(element,'title',when,date);
   if(stamp)OAUI.set(stamp,when,date);
 }
 function accountCard(row,readAudience){
   const el=document.createElement('div'),pick=document.createElement('button');
   const label=document.createElement('span'),title=document.createElement('strong'),state=document.createElement('small');
   const id=key(row),display=row.recovery?row.label:name(row),wechatCard=row.platform_id===wechatPlatform&&!row.recovery;
   el.className='account';el.dataset.accountKey=id;
   if(wechatCard)el.classList.add('oa-wechat-account-card');
   pick.type='button';pick.className='account-select';
   pick.setAttribute('aria-label',display||row.account_id||OAUI.format('账号资料暂不可用'));
   pick.setAttribute('aria-controls','nativeWorkspace');
   title.dataset.oaOverflow='';
   if(display)OAUI.raw(title,display);else OAUI.set(title,'账号资料暂不可用');
   const [stateLabel,tone]=row.platform_id===xPlatform?openAhoyBoard.connectionState(row):[accountState(row),''];
   const connected=row.platform_id===xPlatform?tone==='ready':['CONNECTED','BOUND','BOUND_IDLE'].includes(row.state);
   state.className='status'+(connected?' good':'');
   OAUI.set(state,stateLabel);
   label.className='oa-account-copy';
   label.append(title);
   if(wechatCard){
     const total=document.createElement('small'),facts=document.createElement('span');
     facts.className='oa-wechat-account-facts';total.className='oa-account-audience';
     total.dataset.audienceOwner=JSON.stringify([row.connection_id,row.binding_revision,row.component_grant?.generation,row.component_grant?.state]);
     OAUI.set(total,'粉丝数暂不可用');facts.append(total);
     const duplicate=rows.some(item=>item.platform_id===wechatPlatform&&key(item)!==id&&name(item)===name(row));
     if(duplicate){
       const identifier=row.account_id||row.connection_id,tail=document.createElement('span');
       OAUI.attr(pick,'aria-label','{0} · {1}',display||row.account_id,identifier.slice(-8));
       tail.className='oa-account-id-tail';OAUI.raw(tail,identifier.slice(-8));facts.append(tail);
     }
     label.append(facts);
     const requiresAction=['ACTION_REQUIRED','DISCONNECTED'].includes(row.state)||Boolean(row.error)||
       row.component_grant?.reason==='WORKSPACE_TRANSFERRED';
     if(requiresAction){
       if(!wechatBindingStale(row))state.classList.add('oa-wechat-account-warning');
       label.append(state);
     }
     if(!checkingPlatform()&&readAudience)void readWechatAudience(row).then(value=>showAudience(total,value));
   }else label.append(state);
   const photo=avatar(row);photo.setAttribute('aria-hidden','true');
   if(wechatCard)photo.classList.add('oa-wechat-account-avatar');
   pick.append(photo,label);
   pick.onclick=async()=>{
     if(isWechat()){
       wechatRail.collapse();
       return openView(wechatPlatform,{user:true,connection:row.connection_id,page:checkingPlatform()?'capabilities':undefined});
     }
     if(isAccountWorkspace())platformRail.collapse();
     if(isXWorkspace()&&checkingPlatform())return openView(xPlatform,{user:true,connection:row.connection_id,page:'capabilities'});
     const intent=++selectionIntent;
     await select(id);
     if(intent!==selectionIntent||id!==selected)return;
     if(isAccountWorkspace()){
       const changed=platformConnection!==row.connection_id;
       platformConnection=row.connection_id;
       if(isXWorkspace())openXWorkspacePage('home',{push:changed,focus:true});
       else updateAccountURL(activePlatform,platformConnection);
       paintXConnection();
     }else closeAccountNavigation({compactOnly:true,focus:true});
   };
   el.append(pick);
   const canManage=accountManageable(row);
   if((canManage||row.platform_id==='x'||(row.platform_id===wechatPlatform&&row.account_id&&!row.recovery))){
     const menu=accountMenu(row,canManage);el.append(menu);
     cardContext.bind(el,pick,()=>[...menu.querySelectorAll('button:not(:disabled)')].filter(button=>
       canManage||!button.classList.contains('oa-account-remove')).map(button=>({
       label:button.textContent,run:event=>button.onclick?.(event)})));
   }else if(row.platform_id===wechatPlatform&&row.recovery){
     const recovery=recoveryAction(row);el.append(recovery);
     cardContext.bind(el,pick,()=>[
       {label:recovery.textContent,run:recovery.onclick},
       ...(row.recovery.local_revision?[{label:OAUI.format('移除此旧账号'),danger:true,run:event=>requestAccountRemoval(row,event)}]:[])
     ]);
   }
   return el;
 }
 function xDeveloperState(row){
   const state=xManagement?.pendingAuthorization(row.connection_id)?'NEEDS_AUTHORIZATION':row.own_application;
   const labels={CONNECTED:'开发者应用已接入',NEEDS_AUTHORIZATION:'待完成 X 授权',UNCONFIGURED:'自有应用未配置'};
   return labels[state]||'状态待核对';
 }
 async function select(id){
   const selecting={platform:activePlatform};
   pendingSelection=selecting;
   try{return await selectAccount(id);}
   finally{if(pendingSelection===selecting)pendingSelection=null;}
 }
 async function selectAccount(id){
   const platformId=activePlatform,token=++selectEpoch;
   const requested=rows.find(row=>row.platform_id===platformId&&key(row)===id);
   let target=requested;
   const editor=editors.get(requested?.platform_id||activePlatform);
   const staged=ready&&initializedEditors.has(requested?.platform_id||activePlatform)&&editor;
   const isCurrent=()=>!closed&&activePlatform===platformId&&token===selectEpoch&&(!requested||rows.some(row=>key(row)===id&&
     row.account_id===requested.account_id&&row.binding_revision===requested.binding_revision));
   let accepted=true;
   if(staged){
     accepted=await editor.stageAccountScope(requested?.connection_id||'',isCurrent);
     if(accepted===null||!isCurrent())return false;
     if(!accepted){target=rows.find(row=>row.platform_id===activePlatform&&row.connection_id===editor.scope?.());notice('原规则正在处理或结果待确认；已保留原规则目标，请先接续原操作。',true);}
   }
   if(target)target=rows.find(row=>key(row)===key(target)&&row.platform_id===activePlatform);
   id=target?key(target):'';
   if(id!==selected)navigationEpoch++;
   for(const editor of editors.values())editor.closeCreator();
   selected=rows.some(row=>key(row)===id)?id:'';if(selected&&activePlatform!==xPlatform)selectedByPlatform.set(activePlatform,selected);
   paintSelection();
   revealSelectedAccount();
   const row=current();
   projectContext?.target(activePlatform,row?.connection_id||'',rows);for(const editor of editors.values())editor.targetChanged?.();
   if(staged&&accepted&&!isWechat()&&!checkingPlatform()&&(!isXWorkspace()||row&&xPage!=='home'))void editor.loadAccountScope(row?.connection_id||'');
   xManagement?.setupTargetChanged();xNativePublish?.sync();
   if(activePlatform==='x')xManagement?.updateBilling();
   updateXDeveloper();
   if(activePlatform==='xiaohongshu')xhsManagement.updateControls();else buttons();
 }
 function accountState(row){
   if(componentOnly(row)&&row.component_grant?.reason==='WORKSPACE_TRANSFERRED')return '扫码授权已转移';
   if(componentOnly(row)&&row.component_grant?.state==='REVOKED')return '公众号已撤销授权';
   if(wechatBindingStale(row))return '绑定状态待更新';
   return {CONNECTED:'已连接',BOUND:'已绑定',BOUND_IDLE:'已绑定 · 空闲',DISCONNECTED:'已断开',
           ACTION_REQUIRED:'需要处理',BUSY:'正在使用'}[row.state]||'状态待核对';
 }
 function wechatBindingStale(row){
   return componentOnly(row)&&row.component_grant?.state==='STALE';
 }
 function wechatBindingObserved(row){
   const at=row.component_grant?.binding_observed_at;
   return Number.isSafeInteger(at)&&at>0?new Date(at*1000).toLocaleString(document.documentElement.lang,
     {timeZone:'Asia/Shanghai',dateStyle:'short',timeStyle:'short'}):'';
 }
 function targetAnalytics(){
   const row=scopedWechat();
   const valid=isWechat()&&wechatPage==='monitor'&&!componentOnly(row)&&
     row?.platform_id===activePlatform&&['BOUND','BOUND_IDLE','CONNECTED','BUSY'].includes(row.state);
   analytics?.target(valid?row:null,valid?name(row):'');
 }
 function renderWechatWorkspace({localOnly=false}={}){
   const inWechat=isWechat();
   const shown=inWechat;
   if(inWechat!==wasWechat){
     wasWechat=inWechat;
     if(inWechat){wechatSide.append(wechatBack,wechatActions);}
     else {accountHeader.prepend(wechatBack);accountHeader.append(wechatActions);}
   }
   wechatSide.hidden=!shown;
   const row=scopedWechat(),overview=shown&&!wechatConnection&&!checkingPlatform();
   const accounts=rows.filter(item=>item.platform_id===wechatPlatform);
   const state=openAhoyBoard.readState(wechatPlatform);
   const allReadable=accountRead&&state!=='FAILED';
   const monitor=row&&wechatPage==='monitor',home=row&&wechatPage==='home';
   const configs=row&&wechatPage==='settings',profile=row&&wechatPage==='profile',
     articles=row&&wechatPage==='articles';
   const component=componentOnly(row);
   const managedComments=component&&wechatPage==='comments';
   const contentRoute=row&&wechatContentRoutes.includes(wechatPage)&&!managedComments;
   const deskRoute=row&&(wechatDeskRoutes.includes(wechatPage)||managedComments);
   const componentConfigured=component&&row.state==='BOUND_IDLE';
   $('wechatComponentAccessNotice').hidden=checkingPlatform()||!component||profile||articles||home||deskRoute||wechatPage==='article-data'&&componentConfigured||
     ((configs||wechatPage==='media')&&componentConfigured);
   document.body.classList.toggle('oa-wechat-view',shown);
   document.body.classList.toggle('oa-wechat-overview',overview);
   $('wechatWorkspaceBack').hidden=!shown;
   wechatPicker.hidden=!shown;wechatRail.show(shown);
   $('wechatAllAccountsBack').setAttribute('aria-current',overview?'page':'false');
   $('wechatRouteLoading').hidden=!shown||!wechatConnection||!!row;
   $('wechatAllHome').hidden=!overview;
   if(overview&&state==='FAILED')wechatOverview.unavailable();
   else wechatOverview.target(overview&&allReadable?accounts:null,false,localOnly);
   wechatRecommendations.target(overview?$('wxAllRecommendationsSlot'):null,false);
   $('wechatAnalytics').hidden=!monitor||component;
   $('wechatAccountHome').hidden=!home;
   wechatHome.target(home?row:null);
   $('settingsPanel').hidden=shown&&(!(configs||contentRoute)||(component&&!componentConfigured));
   $('wechatOfficialAccount').hidden=!profile;
   $('wechatArticlesPage').hidden=!articles;
   $('wechatAccountDesk').hidden=!deskRoute;
   accountDesk.target(deskRoute?row:null,deskRoute?wechatPage:'');
   const activeEditor=editors.get(wechatPlatform);
   if(shown)activeEditor.showDesk(contentRoute?wechatPage:'');
   if(configs&&ready&&initializedEditors.has(wechatPlatform)&&(!component||componentConfigured))
     void activeEditor.loadAccountScope(row.connection_id);
   else activeEditor.leaveAccountSummary?.();
   if(contentRoute)accountDesk.nav(wechatPage,$('wechatInlineDeskNavigation'));
   articleReader.target(articles?row:null);
   if(profile)paintOfficialProfile();
   const identity=profile?row:null;
   const owner=identity&&(identity.component_grant||componentOnly(identity))?
     JSON.stringify([identity.connection_id,identity.account_id,identity.component_grant?.generation]):'';
   if(owner!==profileReadOwner){
     profileReadOwner=owner;profileReadIntent++;$('wechatProfileRefresh').disabled=false;
     if(owner)void refreshWechatProfile();
   }
   syncAuthorizedDrafts(profile?row:null);
   targetAnalytics();syncCapabilities();
 }
 function setWechatPage(page,{rules=false,push=false}={}){
   if(!scopedWechat()||!wechatPages.includes(page))return;
   closeFloatingMenus();
   wechatPage=page;
   if(routeFromURL()===wechatPlatform)updateAccountURL(wechatPlatform,wechatConnection,wechatPage,{push});
   if(rules){contextOpen=false;projectContext.deactivate();showSettings(activePlatform);}
   renderWechatWorkspace();
 }
 const articleReader=OAWechatArticles(tool,openXLink,()=>setWechatPage('home'),()=>setWechatPage('profile'),cardContext.bind);
 const wechatHome=OAWechatAccountHome(tool,readAnalytics,readWechatAudience,setWechatPage,(id,index,managed)=>{
   setWechatPage('articles');void articleReader.openPublished(id,index,managed);
 },cardContext.bind,name,openXLink,(managed,action,args,current)=>readWechatPanel(
   managed,action,args,current,'wechat-home'));
 const accountDesk=OAWechatAccountDesk(tool,openXLink,setWechatPage);
 const openWechatOverview=()=>{wechatRail.collapse();return openView(wechatPlatform,{user:true,focus:true});};
 const wechatOverview=OAWechatOverview((managed,args,current)=>readWechatPanel(
   managed,'list_published',args,current,'wechat-overview:'+args.connection_id),name,async(row,page,article)=>{
   if(!isWechat()||wechatConnection||!rows.some(item=>key(item)===key(row)&&item.binding_revision===row.binding_revision&&
      item.component_grant?.generation===row.component_grant?.generation&&item.component_grant?.state===row.component_grant?.state))return;
   const committed=await openView(wechatPlatform,{user:true,connection:row.connection_id,page});
   if(committed&&article&&wechatPage==='articles'&&scopedWechat()?.connection_id===row.connection_id){
     if(article.drafts)articleReader.showDrafts();
     else void articleReader.openPublished(article.id,article.index,article.managed);
   }
 },cardContext.bind);
 const wechatRecommendations=OAWechatRecommendations(openWechatOverview,()=>{
   if(!scopedWechat())return;
   setWechatPage('settings',{rules:true});
   if(!$('settingsPanel').hidden)$('settings-templates').click();
 },cardContext.bind);
 $('wechatAllAccountsBack').onclick=openWechatOverview;
 $('wechatProfileArticles').onclick=()=>setWechatPage('articles');
 $('wechatArticlesData').onclick=()=>{
   setWechatPage('article-data',{push:true});
   $('wxOpsArticleBack').focus({preventScroll:true});
 };
 for(const entry of document.querySelectorAll('[data-wechat-desk]'))
   entry.onclick=()=>setWechatPage(entry.dataset.wechatDesk);
 OAUI.onChange(()=>{if(isWechat()&&wechatPage==='profile')paintOfficialProfile();});
 let authorizedDraftTarget='',authorizedDraftEpoch=0,authorizedDraftBusy=false,authorizedDraftNext=null;
 function syncAuthorizedDrafts(row){
   const grant=row?.component_grant, cid=Number.isSafeInteger(grant?.generation)?row.connection_id:'';
   const key=cid?cid+':'+grant.generation+':'+grant.state:'';
   $('wechatAuthorizedDrafts').hidden=!cid;
   $('wechatAuthorizedDraftsRead').disabled=!cid||authorizedDraftBusy;
   if(key===authorizedDraftTarget)return;
   authorizedDraftTarget=key;authorizedDraftEpoch++;authorizedDraftNext=null;authorizedDraftBusy=false;
   $('wechatAuthorizedDraftsRead').disabled=!cid;
   $('wechatAuthorizedDraftsNext').hidden=true;$('wechatAuthorizedDraftsNext').disabled=false;
   $('wechatAuthorizedDraftsRows').replaceChildren();$('wechatAuthorizedDraftContents').replaceChildren();
   OAUI.set($('wechatAuthorizedDraftsStatus'),'');
 }
 async function readAuthorizedDrafts(action,options={}){
   if(authorizedDraftBusy||!authorizedDraftTarget)return;
   const row=current(),issued=authorizedDraftEpoch;
   authorizedDraftBusy=true;
   $('wechatAuthorizedDraftsRead').disabled=$('wechatAuthorizedDraftsNext').disabled=true;
   OAUI.set($('wechatAuthorizedDraftsStatus'),'正在读取本号草稿');
   try{
     const result=await tool('own.wechat.authorized_drafts',{action,connection_id:row.connection_id,...options});
     if(result?.isError)throw Error(result.structuredContent?.error||'WECHAT_AUTHORIZED_DRAFTS_UNVERIFIED');
     const value=content(result);
     if(issued!==authorizedDraftEpoch||row!==current()||wechatPage!=='profile')return;
     const errors={WORKSPACE_AUTH_REQUIRED:'未取得工作区授权',WORKSPACE_ACCESS_DENIED:'本工作区不能读取该号草稿',
       READ_UNAVAILABLE:'扫码授权的草稿服务暂不可用',GRANT_CHANGED:'本号授权已变化，请刷新账号后再试',
       RATE_LIMITED:'读取过于频繁，请稍后重试',WECHAT_READ_UNAVAILABLE:'微信草稿读取失败'};
     if(value.state!=='OBSERVED'){OAUI.set($('wechatAuthorizedDraftsStatus'),errors[value.state]||'草稿读取失败');return;}
     if(action==='read'){
       $('wechatAuthorizedDraftContents').replaceChildren(...value.articles.map(a=>{
         const entry=document.createElement('article'),title=document.createElement('h4'),body=document.createElement('p');
         title.textContent=a.title;body.style.whiteSpace='pre-wrap';body.style.overflowWrap='anywhere';
         const inert=new DOMParser().parseFromString(a.content||a.digest||'','text/html');
         inert.querySelectorAll('script,style,iframe').forEach(n=>n.remove());body.textContent=inert.body.textContent;
         entry.append(title,body);return entry;
       }));
       OAUI.set($('wechatAuthorizedDraftsStatus'),'已读回本号草稿');
       return;
     }
     authorizedDraftNext=value.next_offset;$('wechatAuthorizedDraftsNext').hidden=authorizedDraftNext===null;
     $('wechatAuthorizedDraftContents').replaceChildren();
     $('wechatAuthorizedDraftsRows').replaceChildren(...value.items.map(item=>{
       const li=document.createElement('li'),button=document.createElement('button');
       button.type='button';button.textContent=item.titles.join(' · ');
       button.onclick=()=>void readAuthorizedDrafts('read',{draft_ref:item.draft_ref});li.append(button);return li;
     }));
     OAUI.set($('wechatAuthorizedDraftsStatus'),value.total_count?'本号共有 {0} 组草稿':'微信返回本号草稿箱为空',value.total_count);
   }catch(error){
     if(issued===authorizedDraftEpoch)OAUI.set($('wechatAuthorizedDraftsStatus'),
       String(error?.message).includes('NOT_GRANTED')?'本号未授予素材或草稿权限':'草稿读取失败');
   }finally{
     if(issued===authorizedDraftEpoch){
       authorizedDraftBusy=false;$('wechatAuthorizedDraftsRead').disabled=$('wechatAuthorizedDraftsNext').disabled=false;
     }
   }
 }
 $('wechatAuthorizedDraftsRead').onclick=()=>void readAuthorizedDrafts('list');
 $('wechatAuthorizedDraftsNext').onclick=()=>{if(authorizedDraftNext!==null)void readAuthorizedDrafts('list',{offset:authorizedDraftNext});};
 function paintOfficialProfile(){
   const row=current(),info=row&&official(row),snapshot=row?.official_profile;
   const state=$('wechatOfficialState'),fields=$('wechatOfficialFields'),graphic=$('wechatOfficialGraphic');
   fields.replaceChildren();graphic.replaceChildren();$('wechatStatusAvatar').replaceChildren();
   const moved=row?.component_grant?.reason==='WORKSPACE_TRANSFERRED';
   OAUI.set(state,!row?'先选择一个公众号':moved?(componentOnly(row)?'扫码授权已转移，当前工作区无法用它管理本号':
     '扫码授权已转移，独立直连仍按原有权限工作'):({
     ACTIVE:'已取得微信官方资料',SERVICE_NOT_CONFIGURED:'第三方授权服务尚未配置',
     AUTH_REQUIRED:'本号尚未取得第三方授权',REVOKED:'本号已撤销第三方授权',
     STALE:'正在显示本机上次记录，当前授权状态待更新',UNAVAILABLE:'本号官方资料暂时不可用',
   })[snapshot?.state]||'本号官方资料暂未同步');
   $('wechatProfileRefresh').hidden=true;
   const feedback=$('wechatProfileFeedback');
   if(feedback.dataset.connection!==(row?.connection_id||'')){feedback.textContent='';feedback.dataset.connection=row?.connection_id||'';}
   if(!row)return;
   $('wechatProfileRefresh').hidden=!row.component_grant&&!componentOnly(row);
   const type=info&&[OAUI.format('订阅号'),OAUI.format('订阅号（历史类型）'),OAUI.format('服务号')][info.service_type_id??info.account_type];
   const checked=info?.verify_type_id??info?.verification;
   const verification=Number.isInteger(checked)?OAUI.format(
     ({'-1':'未认证',0:'已微信认证',1:'已微博认证',3:'资质已认证，名称未认证',4:'资质及微博已认证，名称未认证'})[checked]||
       '认证类型 {0}',[checked]):'';
   const grant=row.component_grant,permissions=grant?.state==='ACTIVE'?grant.permissions:info?.permissions;
   const permissionLabels={1:'消息管理',2:'用户管理',3:'账号服务',4:'网页服务',6:'客服管理',7:'群发与通知',11:'素材管理',15:'菜单管理'};
   const checkedAt=info?.identity_verified_at??snapshot?.observed_at;
   const observed=Number.isSafeInteger(checkedAt)?new Date(checkedAt*1000).toLocaleString(document.documentElement.lang):'';
   for(const [label,value] of [
     ['连接方式',OAUI.format(componentOnly(row)?'管理员扫码':grant?.state==='ACTIVE'?'原直连及管理员扫码':'原直连')],
     ['账号状态',OAUI.format(accountState(row))],
     ...(grant?[['授权最近核对',wechatBindingObserved(row)]]:[]),
     ['权限来源',grant?OAUI.format('微信第三方平台授权回执'):info?OAUI.format('已同步的微信官方资料'):''],
     ['AppID',row.account_id],['官方昵称',info?.nickname],['微信号',info?.alias],
     ...(row.presentation?.name_source==='REGISTRY_LABEL'&&row.presentation.display_name?
       [['本地名称',row.presentation.display_name]]:[]),['账号主体',info?.principal_name],
     ['原始 ID',info?.original_id],['账号类型',type],['微信认证',verification],
     ['已授予的权限集',permissions?.length?permissions.map(id=>
       permissionLabels[id]?OAUI.format(permissionLabels[id])+' ('+id+')':String(id)).join(' · '):
       info?OAUI.format('未返回已授予权限集'):''],
     ...(componentOnly(row)&&grant?.state==='ACTIVE'&&Array.isArray(permissions)?
       [['发表授权权限',OAUI.format(permissions.includes(7)?'已授予发表所需权限集':'未授予发表所需权限集')]]:[]),
     ...(componentOnly(row)?[['微信凭证状态',({
       CURRENT:OAUI.format('可用'),REQUIRED:OAUI.format('等待官网续期'),
       UNCONFIRMED:OAUI.format('官网续期结果未确认')
     })[info?.refresh_state]]]:[]),
     ['最近同步',observed],
   ]){
     const term=document.createElement('dt'),detail=document.createElement('dd');
     OAUI.set(term,label);
     if(value)OAUI.raw(detail,value);else OAUI.set(detail,'未返回');
     fields.append(term,detail);
   }
   $('wechatStatusAvatar').replaceChildren(avatar(row));
   const qr=profileImage(info?.qrcode,'公众号二维码');
   if(qr){const label=document.createElement('p');OAUI.set(label,'公众号二维码');graphic.append(qr,label);}
 }
 function revealAccountConfiguration(row){
   if(row.platform_id==='wechat_official_account')setWechatPage('settings',{rules:true});
 }
 function paintSelection(){
   clearXRecovery();
   targetAnalytics();
   paintWechatConnection();
   if(isWechat())renderWechatWorkspace();
   paintXConnection();
   const scoped=!isWechat()||Boolean(scopedWechat());
   for(const el of accountList.querySelectorAll(':scope > .account')){
     const chosen=Boolean(scoped&&el.dataset.accountKey===selected);
     el.classList.toggle('is-selected',chosen);
     el.querySelector('.account-select').setAttribute('aria-current',chosen?'true':'false');
   }
   paintAccountHeader();
   const row=current();
   openAhoyBoard.paintAccountEvidence($('xAccountEvidence'),isXWorkspace()?row:null);
   if(isXWorkspace()){syncXHome();syncXOverview();xOverviewCredits.sync();}
   syncOpenAhoyAccountDock();
   $('selectedAccount').replaceChildren();
   if(row){const line=document.createElement('p');line.className='account-id';line.textContent=typeof row.account_id==='string'?(platform(row.platform_id)?.account_id_label||'账号标识')+' '+row.account_id:'账号资料暂不可用';$('selectedAccount').append(line);}
   else{const p=document.createElement('p');OAUI.set(p,'选择一个账号，查看所属平台与设置。');$('selectedAccount').append(p);}
   guide?.render();
 }
 function paintWechatConnection(){
   $('wechatAccountMissing').hidden=!(isWechat()&&wechatMissing);
 }
 function paintXConnection(){
   xRelations.sync();
   const missing=isAccountWorkspace()&&accountRead&&platformConnection&&
      openAhoyBoard.readState(activePlatform)!=='FAILED'&&
      !rows.some(item=>item.platform_id===activePlatform&&item.connection_id===platformConnection);
   $('xAccountMissing').hidden=!missing;
   if(missing)OAUI.set($('xAccountMissing'),activePlatform===xPlatform?
      '此 X 连接当前不可用。请选择其他账号，或刷新连接状态。':
      '此小红书连接当前不可用。请选择其他账号，或刷新连接状态。');
 }
 function paintAccountHeader(){
   const row=current(),p=platform(activePlatform),label=platformName(activePlatform);
   const title=$('pageTitle'),caption=$('accountCaption'),identity=$('xAccountHeaderAvatar');
   identity.hidden=row?.platform_id!==xPlatform;
   if(identity.hidden)identity.replaceChildren();
   else identity.replaceChildren(avatar(row));
   caption.hidden=!row;
   $('accountTools').hidden=!row||activePlatform!=='wechat_official_account'||checkingPlatform();
   if(row){
     const display=row.recovery?row.label:name(row);
     if(display)OAUI.raw(title,display);else OAUI.set(title,'账号资料暂不可用');
     const state=row.platform_id===xPlatform?openAhoyBoard.connectionState(row)[0]:accountState(row);
     const parts=[label?OAUI.message(label):p?.name||''];
     if(row.platform_id!==xPlatform||xPage!=='home')parts.push(OAUI.message(state));
     if(row.platform_id==='x'&&row.username)parts.push('@'+row.username);
     OAUI.set(caption,'{0}',parts);
   }else if(label)OAUI.set(title,label);
   else if(p)OAUI.raw(title,p.name);
   else OAUI.set(title,activePlatform?'平台暂不可用':'选择平台');
 }
 async function renderAccounts({preserveSelection=false,localOnly=false}={}){
   const visible=rows.filter(row=>row.platform_id===activePlatform&&
     !(isXWorkspace()&&row.connection_id==='x-unavailable'));
   const addWasFocused=document.activeElement===addWechatAccount;
   if(!accountList.childElementCount||visible.length!==renderedAccounts.length||visible.some((row,i)=>row!==renderedAccounts[i])){
     const samePlatform=renderedAccounts[0]?.platform_id===activePlatform;
     const previousScroll=samePlatform?accountList.scrollTop:0;
     const focused=document.activeElement?.closest('.account')?.dataset.accountKey;
     accountList.replaceChildren(...visible.map(row=>accountCard(row,!localOnly)));
     if(!visible.length){const p=document.createElement('p');p.className='empty';OAUI.set(p,'尚未绑定账号');accountList.append(p);}
     if(focused)Array.from(accountList.children).find(el=>el.dataset.accountKey===focused)?.querySelector('.account-select')?.focus({preventScroll:true});
     renderedAccounts=visible;
     accountList.scrollTop=previousScroll;
   }
   if(isWechat()){
     if(addWechatAccount.parentElement!==accountList)accountList.append(addWechatAccount);
     if(addWasFocused) addWechatAccount.focus({preventScroll:true});
   }else addWechatAccount.remove();
   const emptyNotice=$('platformAccountEmpty');
   emptyNotice.hidden=!(isAccountWorkspace()&&!visible.length);
   if((isWechat()||isAccountWorkspace())&&!visible.length){
     const empty=accountList.querySelector('.empty');
     const state=openAhoyBoard.readState(activePlatform);
     const label=state==='FAILED'?'账号读取失败':accountRead?'尚未绑定账号':'正在读取账号…';
     OAUI.set(empty,label);
     if(!emptyNotice.hidden)OAUI.set(emptyNotice,label);
   }
   $('accountCount').textContent=String(visible.length);
   syncCapabilities();
   if(localOnly){
     if(selected&&!current()){
       selected='';selectEpoch++;selectionIntent++;navigationEpoch++;
       if(isWechat()){wechatConnection='';wechatPage='all';updateAccountURL(wechatPlatform);}
       else if(isAccountWorkspace()){
         platformConnection='';xPage='overview';updateAccountURL(activePlatform);
         if(isXWorkspace())showSettings(xPlatform);
       }
       projectContext.target(activePlatform,'',rows);
     }
     for(const node of accountList.querySelectorAll(':scope > .account')){
       const chosen=node.dataset.accountKey===selected;
       node.classList.toggle('is-selected',chosen);
       node.querySelector('.account-select').setAttribute('aria-current',String(chosen));
     }
     if(isWechat())renderWechatWorkspace({localOnly:true});
     syncOpenAhoyAccountDock();
     paintAccountHeader();buttons();return;
   }
   if(preserveSelection&&pendingSelection?.platform===activePlatform){
     paintSelection();buttons();return;
   }
   if(isWechat()){
     const requested=wechatConnection&&visible.find(row=>row.connection_id===wechatConnection);
     if(requested){
       if(selected!==key(requested))await select(key(requested));
       else paintSelection();
     }else{
       if(wechatConnection&&accountRead&&openAhoyBoard.readState(wechatPlatform)!=='FAILED'&&!checkingPlatform()){
         wechatMissing=true;wechatConnection='';wechatPage='all';
         if(routeFromURL()===wechatPlatform)updateAccountURL(wechatPlatform);
       }
       if(selected){
         selected='';selectEpoch++;navigationEpoch++;
         projectContext.target(wechatPlatform,'',rows);
       }
       paintSelection();
     }
     buttons();return;
   }
   if(isAccountWorkspace()&&!platformConnection){
     paintSelection();updateXDeveloper();buttons();return;
   }
   const requestedConnection=isAccountWorkspace()?platformConnection:'';
   if(requestedConnection){
     const requested=visible.find(row=>row.connection_id===requestedConnection);
     const requestedKey=requested?key(requested):'';
     if(!preserveSelection||selected!==requestedKey||!requested){
       await select(requestedKey);
       if(isXWorkspace())showSettings(xPlatform);
       return;
     }
   }
   if(preserveSelection&&visible.some(row=>key(row)===selected)){
     paintSelection();
     const row=current();
     if(!checkingPlatform()&&initializedEditors.has(activePlatform)&&(!componentOnly(row)||row.state==='BOUND_IDLE'))void editors.get(activePlatform)?.loadAccountScope(row.connection_id);
     updateXDeveloper();buttons();return;
   }
   const prior=selectedByPlatform.get(activePlatform);
   if(preserveSelection&&prior&&!visible.some(row=>key(row)===prior)){
     if(selected===prior){
       selected='';navigationEpoch++;
       projectContext?.target(activePlatform,'',rows);
     }
     paintSelection();updateXDeveloper();buttons();return;
   }
   const remembered=prior||selected;
   await select(visible.some(row=>key(row)===remembered)?remembered:(visible[0]?key(visible[0]):''));
 }
 function platformButton(){
   return platformNavigation.querySelector('button[aria-current=page]');
 }
 function closeAccountNavigation({compactOnly=false,focus=false}={}){
   if(!accountsExpanded||(compactOnly&&!compactAccounts.matches))return;
   accountsExpanded=false;
   closeFloatingMenus();
   syncAccountNavigation();
   if(focus)platformButton()?.focus();
 }
 function syncAccountNavigation(){
   if(isWechat()||isAccountWorkspace()){
     unmountWorkspacePopover(accountPanel);
     accountPanel.hidden=$('nativeWorkspace').hidden;
     return;
   }
   const button=platformButton();
   const shown=!!button&&accountsExpanded&&!$('nativeWorkspace').hidden;
   const floating=shown&&compactAccounts.matches&&typeof accountPanel.showPopover==='function';
   button?.setAttribute('aria-expanded',String(shown));
   if(!floating)unmountWorkspacePopover(accountPanel);
   accountPanel.hidden=!shown;
   if(floating){
     accountPanel.setAttribute('popover','manual');
     accountPanel.classList.add('oa-workspace-popover');
     if(!accountPanel.matches(':popover-open'))accountPanel.showPopover();
     placeWorkspacePopover(button,accountPanel,{size:310,start:true,limit:380});
   }
 }
 function revealSelectedAccount(){
   if(accountPanel.hidden)return;
   const row=accountList.querySelector('.is-selected');if(!row)return;
   const floating=accountPanel.matches(':popover-open');
   const scroll=floating?accountPanel:accountList;
   const border=scroll.getBoundingClientRect(),item=row.getBoundingClientRect();
   const top=border.top+(floating?accountPanel.querySelector('.oa-list-head').offsetHeight:0);
   if(item.top<top)scroll.scrollTop+=item.top-top;
   else if(item.bottom>border.bottom)scroll.scrollTop+=item.bottom-border.bottom;
 }
 function renderPlatforms(){
   unmountWorkspacePopover(accountPanel);
   if(isWechat()||isAccountWorkspace()){
     const picker=isWechat()?wechatPicker:platformAccountRail;
     if(!isWechat()){
       $('xPlatformOverviewBack').hidden=!isXWorkspace();
       $('platformAccountRailName').hidden=isXWorkspace();
       if(!isXWorkspace())OAPlatformBranding.decorate($('platformAccountRailName'),activePlatform,platformName(activePlatform),OAUI);
     }
     if(accountPanel.parentElement!==picker)picker.append(accountPanel);
     platformNavigation.replaceChildren();
     syncAccountNavigation();
     return;
   }
   const ids=[...new Set([...directory.map(p=>p.id),...rows.map(row=>row.platform_id),...(activePlatform?[activePlatform]:[])])].filter(id=>id!=='douyin');
   platformNavigation.replaceChildren();
   for(const id of ids){
     const p=platform(id),group=document.createElement('div'),button=document.createElement('button');
     const active=view==='platform'&&id===activePlatform;
     group.className='oa-platform-group';
     button.type='button';button.className='oa-platform-trigger';
     OAPlatformBranding.decorate(button,id,p?.name,OAUI);
     button.dataset.platformId=id;button.setAttribute('aria-current',active?'page':'false');
     button.setAttribute('aria-expanded',String(active&&accountsExpanded));
     const chevron=document.createElement('span');
     chevron.className='oa-platform-chevron';chevron.setAttribute('aria-hidden','true');
     button.append(chevron);
     button.onclick=async event=>{
       if(!ready||closed)return;
       if(view==='platform'&&activePlatform===id){
         closeFloatingMenus();accountsExpanded=!accountsExpanded;syncAccountNavigation();revealSelectedAccount();
       }else await openView(id,{user:true,focus:true});
       if(event.detail===0&&compactAccounts.matches&&accountsExpanded&&activePlatform===id){
         (accountList.querySelector('.is-selected .account-select')||accountList.querySelector('.account-select'))?.focus();
       }
     };
     group.append(button);
     if(active){button.setAttribute('aria-controls','accountPanel');group.append(accountPanel);}
     platformNavigation.append(group);
   }
   if(!platformNavigation.contains(accountPanel))platformNavigation.append(accountPanel);
   if(!ids.length){const p=document.createElement('p');p.className='help';OAUI.set(p,'暂无可用平台');platformNavigation.append(p);}
   syncAccountNavigation();
 }
 let refreshTask=null;
 let lastPlatformReads;
 function applyAccountRows(next,platformReads,directoryChanged=false,localOnly=false){
   catalogueChanges++;
   const previous=new Map(rows.map(row=>[key(row),row]));
   rows=next.filter(row=>row.state!=='DISCONNECTED'&&!sameBinding(row,confirmedWechatRemovals.get(key(row)))).map(row=>{
     const old=previous.get(key(row));
     return JSON.stringify(old)===JSON.stringify(row)?old:row;
   });
   accountRead=true;newsSources.accountsChanged();
   workbench.paintAccounts(rows,directory,platformReads);
   openAhoyBoard.update(directory,rows,platformReads);
   if(directoryChanged){renderPlatforms();if(!localOnly&&view==='platform')showSettings(activePlatform);}
   for(const [id,editor]of editors){
     const own=rows.filter(row=>row.platform_id===id);
     editor.accounts(own,new Map(own.map(row=>[row.connection_id,name(row)])));
   }
   prepareEditors();
   if(view==='platform')void renderAccounts({preserveSelection:true,localOnly});
   syncOpenAhoyDock();
   xOverviewCredits.sync();
 }
 function refresh({afterWrite=false}={}){
   if(!ready||closed||launching)return Promise.resolve();
   if(refreshTask)return afterWrite?refreshTask.then(()=>refresh()):refreshTask;
   refreshTask=readAccounts().finally(()=>{refreshTask=null;refreshing=false;if(!closed){buttons();syncWechatBinding();}guide?.render();});
   return refreshTask;
 }
 function prepareEditors(){
   for(const [id,editor]of editors){
     if(!platform(id)?.settings_supported||initializedEditors.has(id))continue;
     editor.setReady(true,{deferRead:true});
     initializedEditors.add(id);
   }
 }
 function validateManagementSnapshot(value){
   if(!Array.isArray(value.platforms)||value.platforms.some(p=>!p||typeof p.id!=='string'||typeof p.name!=='string'||typeof p.settings_supported!=='boolean'||typeof p.binding_supported!=='boolean')||new Set(value.platforms.map(p=>p.id)).size!==value.platforms.length)throw new Error('PLATFORM_INVALID_DIRECTORY');
   if(!Array.isArray(value.connections)||value.connections.some(row=>!row||typeof row.platform_id!=='string'||typeof row.connection_id!=='string'||(row.account_id!==undefined&&typeof row.account_id!=='string')||typeof row.state!=='string')||new Set(value.connections.map(key)).size!==value.connections.length)throw new Error('MANAGEMENT_INVALID_SNAPSHOT');
 }
 async function readAccounts(){
   const origin={view,platformEpoch,platform:activePlatform};
   const sameView=()=>!closed&&view===origin.view&&platformEpoch===origin.platformEpoch;
   const visibleRows=all=>all.filter(row=>origin.view!=='platform'||row.platform_id===origin.platform);
   const before=JSON.stringify(visibleRows(rows)), startingCatalog=catalogueChanges;
   accountRead=false;guide?.render();refreshing=true;buttons();notice('正在读取账号…');openAhoyBoard.loading();
   function apply(value){
     validateManagementSnapshot(value);
     const directoryChanged=JSON.stringify(directory)!==JSON.stringify(value.platforms);
     directory=value.platforms;
     lastPlatformReads=value.platform_reads;
     applyAccountRows(value.connections,lastPlatformReads,directoryChanged);
     OAUI.set($('homeStatus'),'');
     if(sameView()){
       const visible=visibleRows(rows),attention=visible.filter(row=>row.state==='ACTION_REQUIRED'&&!wechatBindingStale(row)).length;
       if(attention)notice('已刷新，{0} 个账号需要处理。',true,attention);
       else if(before===JSON.stringify(visible))notice('已刷新，账号状态无变化。');
       else notice('已刷新，当前显示 {0} 个账号。',false,visible.length);
     }
     return value.connections;
   }
   function failed(){
     openAhoyBoard.failed();
     workbench.accountsUnavailable();
     if(sameView()){
       if(isWechat()){
         const empty=accountList.querySelector('.empty');
         if(empty)OAUI.set(empty,'账号读取失败');
         if(!wechatConnection)wechatOverview.unavailable();
       }
       notice('账号刷新失败，仍显示上次读取结果。',true);
       OAUI.set($('homeStatus'),'暂时无法读取平台。');
     }
   }
   try{
     const result=await tool('wce.ui.management.overview',{},undefined,(reply,error)=>{
       if(closed||catalogueChanges!==startingCatalog)return;
       if(error){failed();return;}
       try{
         apply(content(reply));buttons();syncWechatBinding();guide?.render();
         if(!sameView()&&(view==='platform'||view===douyinPlatform))notice('已刷新，账号状态已恢复。');
       }catch(_){failed();}
     },'account-overview');
     if(!closed)return apply(content(result));
   }catch(error){
     if(closed)return;
     if(error.message==='HOST_TIMEOUT'){
       openAhoyBoard.waiting();
       if(sameView())notice('仍在等待账号清单，保留上次读取结果。');
     }else failed();
   }
 }
 async function sendChatRequest(text){
  if(!hostCapabilities.message?.text)throw new Error('HOST_MESSAGE_UNAVAILABLE');
  const result=await rpc('ui/message',{role:'user',content:[{type:'text',text}]});if(!result||typeof result!=='object'||Array.isArray(result)||(result.isError!==undefined&&typeof result.isError!=='boolean')||result.isError)throw new Error('HOST_MESSAGE_NOT_CONFIRMED');return result;
 }
 async function openXLink(url){
  if(!hostCapabilities.openLinks)throw new Error('HOST_OPEN_LINK_UNAVAILABLE');const result=await rpc('ui/open-link',{url});if(!result||result.isError||result.opened===false)throw new Error('HOST_OPEN_LINK_FAILED');return result;
 }
 const xNativePublish=OAXNativePublish(tool,current,openXLink,OAUI);
 xManagement=OAXManagement.mount((operation,args)=>tool('x.ui.action',{operation,arguments:args}),openXLink,async(cid,original)=>{await refresh({afterWrite:true});if(!closed&&original?.platform==='x'&&activePlatform==='x'&&original.epoch===platformEpoch&&original.intent===selectionIntent){const row=rows.find(r=>r.platform_id==='x'&&r.connection_id===cid);if(row&&platformConnection===cid)await select(key(row));}},{captureSelection:()=>({platform:activePlatform,epoch:platformEpoch,intent:selectionIntent}),selectedAccount:()=>current()?.platform_id==='x'?current().connection_id:null,sendChatRequest,canSendChatRequest:()=>!!hostCapabilities.message?.text,onStatusChange:updateXDeveloper});
 xhsManagement=OAXHSManagement.mount((operation,args)=>tool('xhs.ui.action',{operation,...args}),()=>refresh({afterWrite:true}),()=>current()?.platform_id==='xiaohongshu'?current().connection_id:null,buttons);
 projectContext=OAProjectContext.mount(async(operation,args)=>{
   if(args?.platform_id&&args.connection_id&&!rows.some(row=>
     row.platform_id===args.platform_id&&row.connection_id===args.connection_id))
     return {isError:true,structuredContent:{error:'PROJECT_ACCOUNT_MISMATCH'}};
   return tool('wce.ui.projects.action',{operation,arguments:args});
 },sendChatRequest,{
  claimOriginal:async(row,id)=>{
   const value=content(await tool('x.ui.action',{operation:'CLAIM_PRODUCTION_ORIGINAL',arguments:{
    connection_id:row.connection_id,binding_revision:row.binding_revision,production_id:id}}));
   if(value.state!=='RECORDED'||value.connection_id!==row.connection_id||value.production_id!==id)
    throw new Error('X_ORIGINAL_ACCOUNT_MISMATCH');
  },
  openOriginal:async(original,id)=>{
   const row=current();if(row?.platform_id!=='x'||row.connection_id!==original.connection_id)return;
   try{
    const result=await tool('x.ui.action',{operation:'CLAIM_PRODUCTION_ORIGINAL',arguments:{
     connection_id:row.connection_id,binding_revision:row.binding_revision,production_id:id}});
    const value=result?.structuredContent;
    if(result?.isError||value?.state!=='RECORDED'||value.connection_id!==row.connection_id||value.production_id!==id)
     throw new Error('X_ORIGINAL_ACCOUNT_MISMATCH');
    if(current()?.binding_revision===row.binding_revision)xNativePublish.openOriginal(original);
   }catch(_){OAUI.set($('xResumeStatus'),'未确认原制作任务属于本号，尚未打开写入。');}
  },
  readPost:(cid,attempt)=>tool('x.attempt.status',{connection_id:cid,kind:'post',attempt_id:attempt}),
  async downloadArtifact(raw,filename,a){
   const row=current();if(!row||row.platform_id!=='x'||row.connection_id!==a.connection_id)throw new Error('X_CONFIG_TARGET_CHANGED');
   if(hostCapabilities.downloadFile){
    if(a.queryOnly)throw new Error('X_CONFIG_DOWNLOAD_UNKNOWN');
    return hostDownload({uri:'openahoy-config://download/'+encodeURIComponent(filename),
      mimeType:a.artifact==='skill'?'text/markdown':'application/json',text:raw},a.onDispatch);
   }
   const args={connection_id:a.connection_id,configuration:a.configuration,export_id:a.export_id,artifact:a.artifact,action:a.queryOnly?'query':'write'};a.onDispatch();
   const value=content(await tool('wce.ui.projects.action',{operation:'X_CONFIG_EXPORT',arguments:args}));
   if(value.state==='CONFIG_EXPORTED'){
    const bytes=new TextEncoder().encode(raw),hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(x=>x.toString(16).padStart(2,'0')).join('');
    if(value.export_id!==a.export_id||value.sha256!==hash||value.utf8_bytes!==bytes.length||value.destination!=='Downloads')throw new Error('X_CONFIG_DOWNLOAD_UNKNOWN');
   }return value;
  }});
 document.querySelectorAll('[data-workspace-project]').forEach(button=>button.addEventListener('click',()=>$('contextSettingsTab').click()));
 let xToolsOrigin=null;
 const xOverviewCredits=OAXOverviewCredits({openConsole:()=>openXLink('https://console.x.com/'),label:row=>name(row)||row.username||row.account_id,
   scope:()=>{
     const accounts=rows.filter(row=>row.platform_id===xPlatform&&row.connection_id!=='x-unavailable');
     const active=ready&&!closed&&isXWorkspace()&&!xBindingOpen&&!checkingPlatform()&&
       openAhoyBoard.readState(xPlatform)!=='FAILED';
     return {rows:accounts,overview:active&&!platformConnection&&!$('xOverview').hidden};
   }});
 let xOverviewScope=null,xOverviewRun=0;
 const xOverviewGrid=$('xOverviewPostRows'),xOverviewPager=$('xOverviewPager');
 const xOverviewPrev=$('xOverviewPrev'),xOverviewNext=$('xOverviewNext'),xOverviewReader=$('xOverviewReader');
 const xOverviewContent=xOverviewGrid.closest('.oa-content'),xOverviewDock=document.querySelector('.wb-dock');
 let xOverviewPages=[],xOverviewPage=0,xOverviewFitFrame=0,xOverviewReaderOrigin=null;
 function showXOverviewPage(page){
   xOverviewPage=page;
   const [first,last]=xOverviewPages[page]||[0,0];
   [...xOverviewGrid.children].forEach((card,index)=>{card.hidden=index<first||index>=last;});
   xOverviewPager.hidden=xOverviewPages.length<2;
   xOverviewPrev.disabled=page===0;xOverviewNext.disabled=page>=xOverviewPages.length-1;
   $('xOverviewPage').textContent=(page+1)+' / '+xOverviewPages.length;
 }
 function fitXOverview(){
   const cards=[...xOverviewGrid.children];
   if($('xOverview').hidden||!cards.length)return;
   const preferred=(xOverviewReaderOrigin||document.activeElement)?.closest('.x-media-card');
   const current=cards.indexOf(preferred);
   const anchor=current>=0?current:(xOverviewPages[xOverviewPage]?.[0]||0);
   const width=xOverviewGrid.clientWidth,columns=width>=920?3:width>=530?2:1;
   xOverviewGrid.style.setProperty('--x-overview-columns',columns);
   for(const card of cards){
     card.hidden=false;
     const text=card.querySelector('.x-timeline-text'),details=card.querySelector('.x-timeline-toggle');
     if(details)details.hidden=text.scrollHeight<=text.clientHeight+1;
   }
   const gap=parseFloat(getComputedStyle(xOverviewGrid).rowGap)||0;
   const bodyGap=parseFloat(getComputedStyle($('xOverviewBody')).rowGap)||0;
   const contentEnd=xOverviewContent.getBoundingClientRect().bottom-parseFloat(getComputedStyle(xOverviewContent).paddingBottom);
   const end=Math.min(contentEnd,...[xOverviewDock,$('xCreditsOverview'),$('wbDockTip')]
     .filter(node=>node?.getClientRects().length).map(node=>node.getBoundingClientRect().top));
   const status=$('xOverviewStatus').offsetHeight;
   const budget=Math.floor(end-xOverviewGrid.getBoundingClientRect().top-8-(status?status+bodyGap:0));
   const sizes=[];
   for(let i=0;i<cards.length;i+=columns)sizes.push(Math.max(...cards.slice(i,i+columns).map(card=>card.offsetHeight)));
   if(sizes.reduce((sum,height)=>sum+height,0)+(sizes.length-1)*gap<=budget){
     xOverviewPages=[[0,cards.length]];
   }else{
     xOverviewPager.hidden=false;
     const limit=budget-xOverviewPager.offsetHeight-bodyGap;
     const pages=[];
     let start=0,used=0;
     sizes.forEach((height,index)=>{
       if(used&&used+gap+height>limit){pages.push([start,index*columns]);start=index*columns;used=0;}
       used+=height+(used?gap:0);
     });
     pages.push([start,cards.length]);xOverviewPages=pages;
   }
   const next=xOverviewPages.findIndex(([first,last])=>anchor>=first&&anchor<last);
   showXOverviewPage(Math.max(0,next));
 }
 function scheduleXOverviewFit(){
   if(xOverviewFitFrame||$('xOverview').hidden)return;
   xOverviewFitFrame=requestAnimationFrame(()=>{xOverviewFitFrame=0;fitXOverview();});
 }
 for(const [button,step,other] of [[xOverviewPrev,-1,xOverviewNext],[xOverviewNext,1,xOverviewPrev]]){
   button.onclick=()=>{
     showXOverviewPage(xOverviewPage+step);
     if(button.disabled&&document.activeElement===button)other.focus({preventScroll:true});
   };
 }
 $('xOverviewReaderClose').onclick=()=>xOverviewReader.close();
 xOverviewReader.addEventListener('close',()=>{
   if(xOverviewReaderOrigin?.isConnected&&!$('xOverview').hidden)xOverviewReaderOrigin.focus({preventScroll:true});
   xOverviewReaderOrigin=null;
 });
 const xOverviewResize=new ResizeObserver(scheduleXOverviewFit);
 for(const node of [xOverviewContent,document.querySelector('#nativeWorkspace>.oa-account-header'),xOverviewDock,$('wbDockTip')]){
   if(node)xOverviewResize.observe(node);
 }
 if(xOverviewDock)new MutationObserver(scheduleXOverviewFit).observe(xOverviewDock,{childList:true});
 document.fonts?.ready.then(scheduleXOverviewFit);
 function xTimelineMedia(post){
   const gallery=document.createElement('div');gallery.className='x-timeline-media';
   const media=Array.isArray(post.display_media)?post.display_media:[];
   for(const part of media.slice(0,4)){
     if(!['photo','video','animated_gif'].includes(part?.type))continue;
     const photo=part.type==='photo',url=xHomeMediaURL(photo?part.url:part.preview_image_url);
     if(!url)continue;
     const figure=document.createElement('figure'),image=document.createElement('img');
     figure.dataset.mediaType=part.type;
     image.loading='lazy';image.referrerPolicy='no-referrer';
     image.alt=OAUI.format(photo?'原帖配图':part.type==='video'?'视频封面':'动图预览');
     image.addEventListener('load',()=>{image.dataset.ready='';},{once:true});
     image.addEventListener('error',()=>figure.remove(),{once:true});
     figure.append(image);
     if(!photo){
       const label=document.createElement('figcaption');OAUI.set(label,part.type==='video'?'视频预览':'动图预览');figure.append(label);
     }
     gallery.append(figure);image.src=url;
   }
   return gallery;
 }
 function xTimelinePost(post,row,valid,status){
   const item=document.createElement('li'),header=document.createElement('header'),identity=document.createElement('div');
   item.className='x-media-card';header.className='x-timeline-header';identity.className='x-timeline-identity';
   const display=name(row)||row.username||row.account_id, owner=document.createElement('strong');
   OAUI.raw(owner,display);identity.append(owner);
   const handle=/^[A-Za-z0-9_]{1,15}$/.test(row.username||'')?row.username:null;
   if(handle){const user=document.createElement('span');OAUI.raw(user,'@'+handle);identity.append(user);}
   const published=xHomeTime(post.created_at),stamp=published||xHomeTime(post.recorded_at);
   if(stamp){
     const time=document.createElement('time');time.dateTime=published?post.created_at:new Date(post.recorded_at*1000).toISOString();
     if(published)OAUI.raw(time,published);else OAUI.set(time,'记录于 {0}',stamp);
     identity.append(time);
   }
   const face=avatar(row);face.setAttribute('aria-hidden','true');
   face.querySelector('img')?.addEventListener('error',()=>{face.textContent=Array.from(display)[0]||'X';},{once:true});
   const link=document.createElement('button');link.type='button';link.className='x-timeline-open';link.textContent='↗';
   OAUI.attr(link,'aria-label','打开 {0} 的原帖',display);OAUI.attr(link,'title','打开原帖');
   link.onclick=event=>{
     if(!event.isTrusted||!valid())return;
     void openXLink('https://x.com/'+(handle?handle+'/status/':'i/web/status/')+post.id)
       .catch(()=>{if(valid()){OAUI.set(status,'当前宿主无法打开原帖。');scheduleXOverviewFit();}});
   };
   item.addEventListener('click',event=>{
     if(event.target instanceof Element&&!event.target.closest('button')&&window.getSelection()?.type!=='Range')link.onclick(event);
   });
   cardContext.bind(item,link,()=>[{label:OAUI.format('打开原帖'),run:link.onclick}]);
   header.append(face,identity,link);item.append(header);
   const full=typeof post.text==='string'?post.text:'';
   const footer=document.createElement('div');footer.className='x-timeline-footer';
   if(full.trim()){
     const body=document.createElement('p');body.className='x-timeline-text';
     OAUI.raw(body,full);
     item.append(body);
     const toggle=document.createElement('button');toggle.type='button';toggle.className='x-timeline-toggle';
     toggle.setAttribute('aria-haspopup','dialog');toggle.setAttribute('aria-controls','xOverviewReader');OAUI.set(toggle,'阅读全文');
     toggle.onclick=()=>{
       xOverviewReaderOrigin=toggle;
       $('xOverviewReaderAuthor').replaceChildren(...[...identity.children].map(node=>node.cloneNode(true)));
       const text=$('xOverviewReaderText');OAUI.raw(text,full);
       $('xOverviewReaderOpen').onclick=link.onclick;
       xOverviewReader.showModal();text.scrollTop=0;
     };
     footer.append(toggle);
   }
   const gallery=xTimelineMedia(post);
   if(gallery.childElementCount)item.append(gallery);
   const counts=xPostMetrics(post);
   if(counts.length){
     const stats=document.createElement('div');stats.className='x-media-metrics';
     for(const [value,label] of counts){const metric=document.createElement('span');OAUI.set(metric,label,value);stats.append(metric);}
     footer.prepend(stats);
   }
   if(footer.childElementCount)item.append(footer);
   return item;
 }
 function syncXOverview(){
   const overview=$('xOverview');
   if(overview.hidden||!isXWorkspace()){
     if(xOverviewScope!==null){xOverviewScope=null;xOverviewRun++;}
     if(xOverviewReader.open)xOverviewReader.close();
     return;
   }
   const read=openAhoyBoard.readState(xPlatform);
   const local=rows.filter(row=>row.platform_id===xPlatform&&row.connection_id!=='x-unavailable');
   const available=new Map(local.filter(row=>row.state==='BOUND_IDLE').map(row=>[row.connection_id,row]));
   const scope=JSON.stringify([read,accountRead,local.map(row=>[row.connection_id,row.binding_revision,row.state])]);
   if(scope===xOverviewScope)return;
   xOverviewScope=scope;const run=++xOverviewRun;
   const status=$('xOverviewStatus');xOverviewGrid.replaceChildren();xOverviewPages=[];showXOverviewPage(0);
   if(!accountRead||read==='FAILED'){
     OAUI.set(status,read==='FAILED'?'暂时读不到 X 账号。':'');return;
   }
   if(!available.size){
     OAUI.set(status,local.length?'暂时读不到这些账号的帖子。':'绑定 X 账号后可查看近期帖子。');return;
   }
   OAUI.set(status,'正在读取近期帖子…');
   const valid=()=>run===xOverviewRun&&isXWorkspace()&&!overview.hidden;
   void xPanelRead('HOME_LOCAL_OVERVIEW',{}).then(result=>{
     if(!valid())return;
     if(result.state!=='OBSERVED'||!Array.isArray(result.items))throw new Error('X_OVERVIEW_RESPONSE_INVALID');
     const lines=[];
     for(const post of result.items){
       const row=available.get(post.connection_id);
       if(!row||row.binding_revision!==post.binding_revision||!/^\d{1,19}$/.test(post.id||''))continue;
       lines.push(xTimelinePost(post,row,valid,status));
     }
     xOverviewGrid.replaceChildren(...lines);OAUI.set(status,lines.length?'':'暂无可显示的近期帖子。');
     fitXOverview();
   }).catch(()=>{if(valid())OAUI.set(status,'暂时读不到近期帖子。');});
 }

 let xHomeScope='',xHomeRun=0,xHomeTimer=0,xHomeReloadLocal=null;
 let xHomeLocal=[],xHomeFeed=null;
 const xHomePostRows=$('xHomePostRows'),xHomePostsState=$('xHomePostsState'),xHomeLoad=$('xHomeLoad');
 const xHomeAuthText={REFRESH_DUE:'已绑定，获准发帖时自动续期',REFRESHING:'已绑定，正在续期',
   REFRESH_UNKNOWN:'续期结果待核，原任务仍可查询。',ACTION_REQUIRED:'原授权不可用，请重新授权原应用。',
   RECORDED:''};
 function xHomeAccount(){
   const row=isXWorkspace()&&!$('xHome').hidden?current():null;
   return row&&['BOUND_IDLE','ACTION_REQUIRED'].includes(row.state)&&/^[a-f0-9]{64}$/.test(row.binding_revision||'')?row:null;
 }
 const xHomeKey=row=>row?JSON.stringify([row.connection_id,row.binding_revision]):'';
 const xHomeCanRead=row=>row?.state==='BOUND_IDLE'&&row.authorization?.state!=='REFRESH_UNKNOWN';
 function xHomeTime(value){
   const stamp=Number.isFinite(value)?new Date(value*1000):typeof value==='string'?new Date(value):null;
   return stamp&&Number.isFinite(stamp.getTime())?new Intl.DateTimeFormat(undefined,
     {dateStyle:'medium',timeStyle:'short'}).format(stamp):'';
 }
 function xHomeOpenOriginal(row,original){
   if(xHomeKey(xHomeAccount())!==xHomeKey(row))return;
   openXWorkspacePage('tools');
   xNativePublish.openOriginal(original);
 }
 function xHomeIdentity(row,profile=row){
   const holder=$('xAccountHeaderAvatar');
   holder.replaceChildren(avatar({...row,profile_image_url:profile.profile_image_url||row.profile_image_url}));
   if(typeof profile.name==='string'&&profile.name)OAUI.raw($('pageTitle'),profile.name);
   if(profile.username)OAUI.raw($('accountCaption'),'X · @'+profile.username);
   const count=profile.followers_count;
   const eligible=Number.isSafeInteger(count)&&count>=0;
   OAUI.raw($('xHomeFollowerNumber'),eligible?new Intl.NumberFormat().format(count):'—');
   OAUI.set($('xHomeFollowerStatus'),eligible?'':Number.isFinite(profile.read_at)?'X 未返回数量':'未读取');
 }
 function xHomePending(attempts,row){
   const list=$('xHomePendingRows');
   list.replaceChildren();
   const states={REJECTED:'X 已明确拒绝',RESULT_UNKNOWN:'结果未知，只查原任务',RUNNING:'正在制作',
     UNKNOWN:'定时结果未知，只查原任务',FAILED:'定时未完成',
     MEDIA_RESULT_UNKNOWN:'上传待核 · 帖子未提交',MEDIA_PROCESSING:'X 正在处理素材',
     MEDIA_UPLOADING:'可继续原素材上传',MEDIA_EXPIRED:'原媒体已过期'};
   for(const attempt of attempts){
     const title=states[attempt.state];
     if(!title||!/^[A-Za-z0-9_-]{1,128}$/.test(attempt.attempt_id||''))continue;
     const item=document.createElement('li'),button=document.createElement('button');
     button.type='button';button.className='quiet';
     OAUI.set(button,title);
     button.title=attempt.attempt_id;
     button.disabled=row.state!=='BOUND_IDLE';
     button.onclick=event=>{if(event.isTrusted)xHomeOpenOriginal(row,{connection_id:row.connection_id,
       post_attempt_id:attempt.attempt_id,upload_attempt_id:attempt.upload_attempt_id,
       upload_attempt_ids:attempt.upload_attempt_ids});};
     item.append(button);
     const detail=document.createElement('small');
     OAUI.raw(detail,xHomeTime(attempt.recorded_at));
     if(detail.textContent)item.append(detail);
     list.append(item);
   }
   $('xHomePendingNotice').hidden=!list.children.length;
   OAUI.set($('xHomePendingState'),list.children.length?'本机任务及发帖回执':'');
 }
 function xHomeMediaURL(value){
   if(typeof value!=='string'||value.length>1024)return '';
   try{
     const url=new URL(value),keys=[...url.searchParams.keys()];
     if(url.origin==='https://pbs.twimg.com'&&!url.username&&!url.password&&!url.hash&&
        /^\/(?:media|ext_tw_video_thumb|amplify_video_thumb|tweet_video_thumb)\/[A-Za-z0-9_./-]+$/.test(url.pathname)&&
        keys.every(key=>['format','name'].includes(key)&&/^[A-Za-z0-9_]+$/.test(url.searchParams.get(key))))return url.href;
   }catch(_){}
   return '';
 }
 function xPostSquare(post,images=new Map(),eager=false){
   const slot=document.createElement('div'),empty=document.createElement('small');
   slot.className='x-post-square';OAUI.set(empty,'暂无配图');slot.append(empty);
   const linked=Array.isArray(post.attachments?.media_keys)?post.attachments.media_keys.slice(0,4).map(key=>images.get(key)):[];
   const known=Array.isArray(post.thumbnail_urls)?post.thumbnail_urls.slice(0,4):[];
   const sources=[...new Set([...linked,...known].map(xHomeMediaURL).filter(Boolean))];
   if(!sources.length)return slot;
   const img=document.createElement('img');img.alt=OAUI.format('原帖配图');
   img.referrerPolicy='no-referrer';img.loading=eager?'eager':'lazy';
   img.addEventListener('load',()=>{img.dataset.ready='';},{once:true});
   img.addEventListener('error',()=>{if(sources.length)img.src=sources.shift();else img.remove();});
   img.src=sources.shift();slot.append(img);return slot;
 }
 function xPostMetrics(post){
   const m=post.public_metrics||{};
   return [[m.like_count,'赞 {0}'],[m.repost_count??m.retweet_count,'转发 {0}'],
     [m.reply_count,'回复 {0}'],[m.quote_count,'引用 {0}']]
     .filter(([count])=>Number.isSafeInteger(count)&&count>=0);
 }
 function xHomePosts(items,row,local,media=[]){
   const fragment=document.createDocumentFragment();
   const entries=items.slice(0,6).filter(post=>/^[0-9]{1,19}$/.test(post?.id||''));
   const scored=local?[]:entries.filter(post=>!post.local_receipt&&post.post_kind==='original'&&
     Number.isSafeInteger(post.public_metrics?.like_count)&&post.public_metrics.like_count>=0);
   const featured=entries[0]?.local_receipt?entries[0]:
     scored.reduce((best,post)=>!best||post.public_metrics.like_count>best.public_metrics.like_count?post:best,null)||entries[0];
   const sorted=entries.length?[featured,...entries.filter(post=>post!==featured)]:[];
   const images=new Map();
   for(const item of media){
     if(typeof item?.media_key!=='string'||images.has(item.media_key))continue;
     const image=xHomeMediaURL(item.type==='photo'?item.url:item.preview_image_url);
     if(image)images.set(item.media_key,image);
   }
   for(const post of sorted){
     const receipt=local||post.local_receipt;
     const li=document.createElement('li'),body=document.createElement('div'),text=document.createElement('p'),meta=document.createElement('small');
     body.className='x-post-body';
     if(post===featured)li.classList.add('x-post-featured');
     if(post===featured&&!receipt&&scored.length){
       const rank=document.createElement('span');rank.className='x-post-rank';
       OAUI.set(rank,'近期点赞最多');body.append(rank);
     }
     const relation={retweeted:'转发',quoted:'引用',replied_to:'回复'}[post.post_kind];
     if(relation){
       const label=document.createElement('small');OAUI.set(label,relation);body.append(label);
     }
     if(typeof post.text==='string'&&post.text)OAUI.raw(text,post.text);
     else OAUI.set(text,receipt?'此回执没有保存帖文。':'X 未返回帖文。');
     const date=xHomeTime(receipt?post.recorded_at:post.created_at),counts=receipt?[]:xPostMetrics(post);
     OAUI.raw(meta,[date,receipt?OAUI.format(post.readback_matched?'本机回执 · 已独立读回':'本机发布回执'):'',
       ...counts.map(([count,label])=>OAUI.format(label,[count]))].filter(Boolean).join(' · '));
     const link=document.createElement('button');link.type='button';link.className='quiet';
     OAUI.set(link,'打开原帖');link.onclick=event=>{
       if(event.isTrusted&&xHomeKey(xHomeAccount())===xHomeKey(row)){
         const target=/^[A-Za-z0-9_]{1,15}$/.test(row.username||'')?row.username:'i/web';
         void openXLink('https://x.com/'+target+'/status/'+post.id).catch(()=>OAUI.set(xHomePostsState,'当前宿主无法打开原帖。'));
       }
     };
     cardContext.bind(li,link,()=>[{label:link.textContent,run:link.onclick}]);
     body.append(text,meta,link);li.append(xPostSquare(post,images,post===featured),body);fragment.append(li);
   }
   xHomePostRows.replaceChildren(fragment);
   return {sample:entries.length,compared:scored.length};
 }
 function xHomeShowFeed(feed,row,cached,keepStatus=false){
   const ids=new Set(feed.items.map(item=>item.id));
   const newReceipts=xHomeLocal.filter(item=>item.readback_matched&&!ids.has(item.id))
      .map(item=>({...item,local_receipt:true}));
   const media=Array.isArray(feed.media)?feed.media:[];
   const compared=feed.items.slice(0,6).filter(post=>post.post_kind==='original'&&
      Number.isSafeInteger(post.public_metrics?.like_count)&&post.public_metrics.like_count>=0).length;
   xHomePosts([...newReceipts,...feed.items],row,false,media);
   if(keepStatus)return;
   OAUI.raw(xHomePostsState,[
     feed.items.length?OAUI.format('最近取回 {0} 条',[feed.items.length]):
       OAUI.format(feed.page_state==='PARTIAL'?'X 本次未返回可用帖子。':'X 确认当前列表为空。'),
     feed.page_state==='PARTIAL'?OAUI.format('部分结果'):'',
     newReceipts.length?OAUI.format('{0} 条本机独立读回',[newReceipts.length]):'',
     compared&&!newReceipts.length?OAUI.format('按 {0} 条本号原创的实测点赞数比较',[compared]):'',
     xHomeTime(feed.observed_at)?OAUI.format(cached?'X 上次读取 {0}':'X 最近读取 {0}',[xHomeTime(feed.observed_at)]):''
   ].filter(Boolean).join(' · '));
 }
 function syncXHome(){
   const row=xHomeAccount(),id=xHomeKey(row);
   OAUI.set($('xHomeAuthorization'),row?xHomeAuthText[row.authorization?.state]??'OAuth 状态待核验':'');
   for(const key of ['xHomeTools','xHomeSchedule','xHomeSettings'])$(key).disabled=!row;
   $('xHomeDraft').disabled=!xHomeCanRead(row);
   if(id===xHomeScope)return;
   xHomeScope=id;
   clearTimeout(xHomeTimer);xHomeReloadLocal=null;xHomeLocal=[];xHomeFeed=null;
   if(row)xHomeIdentity(row);
   else OAUI.raw($('xHomeFollowerNumber'),'—');
   $('xHomeScheduleNotice').hidden=true;$('xHomePendingNotice').hidden=true;
   const run=++xHomeRun;
   delete xHomePostsState.dataset.remoteFailed;
   xHomeLoad.disabled=!row;xHomePostRows.replaceChildren();$('xHomePendingRows').replaceChildren();
   OAUI.set($('xHomeScheduleState'),row?'正在读取本号定时记录…':'');
   OAUI.set($('xHomePendingState'),row?'正在读取本机任务回执…':'');
   if(!row){OAUI.set(xHomePostsState,'绑定或选择一个已连接的 X 账号后查看。');return;}
   OAUI.set(xHomePostsState,'正在读取本机发布回执…');
   const current=()=>run===xHomeRun&&xHomeKey(xHomeAccount())===id;
   let attempts=[],scheduled=null,hasAttempts=false;
   const updatePending=()=>{
     if(!current()||!hasAttempts&&!scheduled)return;
     const found=scheduled&&['RUNNING','UNKNOWN','FAILED'].includes(scheduled.state)
       &&!attempts.some(row=>row.attempt_id===scheduled.post_attempt_id)?[{
       state:scheduled.state,attempt_id:scheduled.post_attempt_id,upload_attempt_id:scheduled.upload_attempt_id,
       recorded_at:scheduled.started_at}]:[];
     xHomePending([...found,...attempts],row);
   };
   let revision='',localBusy=false;
   function nextLocal(){if(!current()||closed)return;clearTimeout(xHomeTimer);xHomeTimer=setTimeout(loadLocal,8000);}
   async function loadLocal(){
     if(!current()||closed||localBusy)return;
     if(document.hidden||$('xHome').hidden){nextLocal();return;}
     localBusy=true;
     const first=!revision;
     try{
       const result=await xPanelRead('HOME_LOCAL_POSTS',{connection_id:row.connection_id,
          binding_revision:row.binding_revision,...(revision?{after_receipt_revision:revision}:{})});
       if(!current())return;
       if(result.connection_id!==row.connection_id||result.binding_revision!==row.binding_revision)
         throw Error('X_HOME_BINDING_CHANGED');
       if(result.state==='UNCHANGED')return;
       if(!Array.isArray(result.items))throw Error('X_HOME_BINDING_CHANGED');
       revision=result.receipt_revision||'';
       attempts=Array.isArray(result.attempts)?result.attempts:[];
       hasAttempts=true;updatePending();xHomeLocal=result.items;
       if(result.profile?.id===row.account_id)xHomeIdentity(row,result.profile);
       if(!xHomeFeed&&Array.isArray(result.home_feed?.items))
         xHomeFeed={feed:result.home_feed,cached:true};
       if(xHomeFeed)xHomeShowFeed(xHomeFeed.feed,row,xHomeFeed.cached,!first&&
         (xHomeLoad.disabled||xHomePostsState.dataset.remoteFailed==='yes'));
       else{
         xHomePosts(xHomeLocal,row,true);
         if(first)
           OAUI.set(xHomePostsState,xHomeLocal.length?'本机发布回执':'本机暂无本号发帖回执。');
       }
     }catch(_){if(current()&&first){
       OAUI.set(xHomePostsState,'本机回执暂时不可读。');
       OAUI.set($('xHomePendingState'),'本机发帖回执暂不可读。');
     }}finally{localBusy=false;nextLocal();}
   }
   xHomeReloadLocal=loadLocal;void loadLocal();
   void tool('wce.ui.projects.action',{operation:'SCHEDULE_READ',arguments:{connection_id:row.connection_id}}).then(value=>{
     if(!current())return;
     const result=content(value);
     if(result?.connection_id!==row.connection_id||!Array.isArray(result.tasks))throw Error('X_SCHEDULE_READ_UNAVAILABLE');
     scheduled=result.last_run;updatePending();
     const states={ACTIVE:'已观察到启用',PAUSED:'已观察到暂停',UNKNOWN:'宿主状态待核',FAILED:'最近核对失败',PENDING:'等待宿主确认'};
     const observed=result.observed,summary=result.pending?'有原定时请求待查'
       :states[observed?.status]||(result.config?'时段已保存，启用状态待核':'');
     $('xHomeScheduleNotice').hidden=!summary;
     const next=result.tasks.filter(task=>task.status==='ACTIVE'&&xHomeTime(task.next_run_at))
       .map(task=>Date.parse(task.next_run_at)).sort((a,b)=>a-b)[0];
     OAUI.raw($('xHomeScheduleState'),[OAUI.format(summary),
       Number.isFinite(next)?OAUI.format('已记录的下次运行 {0}',[xHomeTime(next/1000)]):'',
       observed?.checked_at&&xHomeTime(observed.checked_at)?OAUI.format('Codex 宿主记录 · 最近核对 {0}',[xHomeTime(observed.checked_at)]):'']
       .filter(Boolean).join(' · '));
   }).catch(()=>{if(current())OAUI.set($('xHomeScheduleState'),'本号定时记录暂不可读。');});
 }
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)void xHomeReloadLocal?.();});
 xHomeLoad.onclick=async event=>{
   if(!event.isTrusted||!xHomeAccount()||xHomeLoad.disabled)return;
   await xHomeReloadLocal?.();
 };
 var xSpendingWrite=null;
 function syncXSpending(){
   const row=activePlatform==='x'&&xPage==='settings'&&!xBindingOpen?current():null;
   const state=row?.publication_spending;
   const panel=$('xPublicationSpending'),toggle=$('xPublicationSpendingToggle');
   panel.hidden=!row?.binding_revision||typeof state?.enabled!=='boolean';
   if(panel.hidden)return;
   const busy=xSpendingWrite===row.connection_id+':'+row.binding_revision;
   toggle.checked=state.enabled;
   toggle.disabled=busy;
   OAUI.set($('xPublicationSpendingStatus'),busy?'正在保存本号设置…':
     state.basis==='EXISTING_WRITE_GRANT'?'沿用此账号已有的发帖授权。':'');
 }
 $('xPublicationSpendingToggle').onchange=async event=>{
   const row=current(),toggle=event.target,frozen=row?.publication_spending;
   if(!event.isTrusted||!frozen||!row.binding_revision||activePlatform!=='x'||xPage!=='settings'||toggle.disabled)return;
   const target=row.connection_id+':'+row.binding_revision,desired=toggle.checked;
   const stillSelected=()=>activePlatform==='x'&&xPage==='settings'&&
      current()?.connection_id+':'+current()?.binding_revision===target;
   xSpendingWrite=target;syncXSpending();
   try{
     const result=await xPanelRead('PUBLICATION_SPENDING_SAVE',{connection_id:row.connection_id,
       binding_revision:row.binding_revision,expected_enabled:frozen.enabled,enabled:desired,confirm:true});
     if(result.connection_id!==row.connection_id||result.binding_revision!==row.binding_revision||result.enabled!==desired)
       throw Error('X_BINDING_CHANGED');
     const actual=rows.find(r=>r.platform_id==='x'&&r.connection_id===result.connection_id&&r.binding_revision===result.binding_revision);
     if(actual)actual.publication_spending={enabled:result.enabled,basis:result.basis};
   }catch(_){
     if(stillSelected())OAUI.set($('xPublicationSpendingStatus'),'保存结果待核，请重新读取本号。');
   }finally{
     if(xSpendingWrite===target)xSpendingWrite=null;
     if(stillSelected()){const failed=$('xPublicationSpendingStatus').textContent.includes('待核');syncXSpending();
       if(failed)OAUI.set($('xPublicationSpendingStatus'),'保存结果待核，请重新读取本号。');}
   }
 };
 function openXWorkspaceTools(page='tools'){
   closeXTools();
   const focused=document.activeElement;
   xToolsOrigin=['xHomeTools','xHomeSchedule','xHomeDraft'].includes(focused?.id)?focused:
     $(page==='drafts'?'xHomeDraft':'xHomeTools');
   document.body.classList.add('oa-x-tools');
   $('xWorkspaceBack').focus();
   if(page==='drafts'){
     xCollections.choose('create_post_draft');
     xCollections.section.scrollIntoView({block:'nearest'});
   }
 }
 function openXWorkspacePage(page,{focus=false,push=false}={}){
   if(!isXWorkspace()||!current())return;
   const changed=xPage!==page;
   xPage=page;
   closeXTools();
   contextOpen=false;projectContext.deactivate();
   const row=current();
   platformConnection=row.connection_id;
   updateAccountURL(xPlatform,platformConnection,page,{push:changed||push});
   showSettings(xPlatform);
   if(page==='home'){
     xManagement.deactivate();void xHomeReloadLocal?.();
     if(focus)$('xHomeSettings').focus({preventScroll:true});
   }else{
     void editors.get(xPlatform)?.loadAccountScope(row.connection_id);
     void xManagement.activate();
     if(page==='tools'||page==='drafts')openXWorkspaceTools(page);
     else if(focus)$('xWorkspaceHome').focus({preventScroll:true});
   }
 }
 $('xPlatformOverviewBack').onclick=()=>{
   if(xBindingOpen){closeXTools();showSettings(xPlatform);xManagement.deactivate();}
   platformRail.collapse();
   void openView(xPlatform,{user:true,focus:true});
 };
 $('xWorkspaceHome').onclick=()=>openXWorkspacePage('home',{focus:true});
 $('xHomeSettings').onclick=()=>openXWorkspacePage('settings',{focus:true});
 function openXPublish(){
   openXWorkspacePage('tools');
   const panel=$('xNativePublish');panel.open=true;panel.querySelector('summary').focus({preventScroll:true});
 }
 $('xHomeTools').onclick=openXPublish;
 $('xHomeSchedule').onclick=()=>{openXWorkspacePage('tools');const title=$('xScheduleTitle');title.scrollIntoView({block:'nearest'});title.focus({preventScroll:true});};
 $('xHomeDraft').onclick=()=>openXWorkspacePage('drafts');

 $('xWorkspaceBilling').onclick=()=>{
   closeXTools();xToolsOrigin=$('xWorkspaceBilling');document.body.classList.add('oa-x-tools','oa-x-billing-view');xManagement.openBilling();
 };
 $('xConnectOwnApplication').onclick=()=>openXDeveloper(current());
 let xDeveloperKey='';
 const xBearerForm=$('xAppBearer'),xBearerInput=$('xAppBearerInput'),xBearerSave=$('xAppBearerSave');
 const xBearerNote=message=>OAUI.set($('xAppBearerState'),message);
 let xBearerTarget=null,xBearerRun=0,xBearerBusy=false;
 function resetXBearer(){
   xBearerRun++;xBearerTarget=null;xBearerBusy=false;
   xBearerInput.value='';xBearerForm.hidden=true;xBearerSave.disabled=true;xBearerNote('');
 }
 function xBearerState(result){
   xBearerNote(result.state==='CONFIGURED_UNVERIFIED'?
     '已保存在本机。X 尚未验证这枚 Token，请使用本应用的 Token。':'尚未保存应用级 Token。');
 }
 function showXBearer(row){
   const valid=row.own_application==='CONNECTED'&&row.binding_revision&&globalThis.isSecureContext&&crypto.subtle;
   if(!valid){resetXBearer();return;}
   const target={connection_id:row.connection_id,binding_revision:row.binding_revision};
   if(xBearerTarget?.connection_id===target.connection_id&&xBearerTarget.binding_revision===target.binding_revision)return;
   resetXBearer();xBearerTarget=target;xBearerForm.hidden=false;xBearerSave.disabled=false;
   xBearerNote('正在读取本机配置…');
   const run=xBearerRun;
   void xPanelRead('APP_BEARER_STATUS',target).then(result=>{
     if(run===xBearerRun&&!xBearerBusy)xBearerState(result);
   }).catch(()=>{if(run===xBearerRun&&!xBearerBusy)xBearerNote('无法读取本机钥匙串，请检查该应用的访问权限。');});
 }
 xBearerForm.addEventListener('submit',async event=>{
   event.preventDefault();
   if(!event.isTrusted||!xBearerTarget||xBearerBusy)return;
   let value=xBearerInput.value.trim();
   xBearerInput.value='';
   if(!/^[A-Za-z0-9._~+%/=-]{1,4096}$/.test(value)){xBearerNote('请复制 X Developer Console 提供的 Bearer Token。');return;}
   const target=xBearerTarget,run=++xBearerRun;
   let intent='';
   xBearerBusy=true;xBearerSave.disabled=true;xBearerNote('正在通过本机加密保存…');
   try{
     const {challenge,purpose}=await xPanelRead('APP_BEARER_BEGIN',target);
     intent=challenge.intent;
     if(run!==xBearerRun)return;
     const envelope=await OASealCredential(challenge,purpose,value);
     value='';
     if(run!==xBearerRun)return;
     const result=await xPanelRead('APP_BEARER_SAVE',{...target,intent,envelope});
     if(run===xBearerRun)xBearerState(result);
   }catch(error){
     if(run===xBearerRun)xBearerNote(error.message==='X_APP_BINDING_CHANGED'?
       '原应用绑定已变化，请重新打开该账号的开发者设置。':'无法确认保存结果，请重新打开设置检查本机状态。');
   }finally{
     value='';
     if(intent)void xPanelRead('APP_BEARER_CANCEL',{...target,intent}).catch(()=>{});
     if(run===xBearerRun){xBearerBusy=false;xBearerSave.disabled=false;}
   }
 });
 function closeXTools(){
   xBindingOpen=false;document.body.classList.remove('oa-x-binding-open');
   xDeveloperKey='';resetXBearer();$('xDeveloperSettings').hidden=true;$('xBilling').hidden=true;
   xManagement.closeAuthorization();xOperations.reset();xCollections.reset();xToolsOrigin=null;document.body.classList.remove('oa-x-tools','oa-x-developer-open','oa-x-billing-view');
 }
 function updateXDeveloper(){
   if(!xDeveloperKey)return;
   const row=current();
   if(row?.platform_id!=='x'||key(row)!==xDeveloperKey){closeXTools();return;}
   OAUI.raw($('xDeveloperIdentity'),[name(row),row.username?'@'+row.username:''].filter(Boolean).join(' · '));
   OAUI.set($('xDeveloperState'),xDeveloperState(row));
   OAUI.set($('xDeveloperConnect'),row.own_application==='CONNECTED'?'更换开发者应用':'连接自己的 X 开发者应用');
   showXBearer(row);
 }
 async function openXDeveloper(row){
   if(!ready||closed||row?.platform_id!=='x')return;
   const intent=++selectionIntent;
   if(selected!==key(row))await select(key(row));
   if(closed||intent!==selectionIntent||activePlatform!=='x'||selected!==key(row))return;
   closeAccountNavigation({compactOnly:true});
   openXWorkspacePage('settings');
   xDeveloperKey=key(row);document.body.classList.add('oa-x-tools','oa-x-developer-open');$('xBilling').hidden=false;
   $('xDeveloperSettings').hidden=false;OAUI.set($('xDeveloperNotice'),'');updateXDeveloper();
   $('xDeveloperHeading').focus();$('xDeveloperSettings').scrollIntoView({block:'nearest'});
   await xManagement.activate();
 }
 $('xDeveloperConnect').onclick=async event=>{
   if(!event.isTrusted||!xDeveloperKey||xDeveloperKey!==selected)return;
   const opened=xManagement.openAuthorization(true,true);
   $('xAuthorization').scrollIntoView({block:'nearest'});
   if(await opened)void xManagement.startSetup(event);
 };
 $('xDeveloperConsole').onclick=async()=>{
   const target=xDeveloperKey;
   const username=current()?.username;
   try{
    await openXLink('https://console.x.com/');
    if(target===xDeveloperKey&&username)OAUI.set($('xDeveloperNotice'),'请在 X Developer Console 核对或切换到 @{0}。',username);
   }
   catch(_){if(target===xDeveloperKey)OAUI.set($('xDeveloperNotice'),'当前宿主无法打开 X Developer Console。');}
 };
 $('xProductionEdit').addEventListener('click',()=>openXWorkspacePage('settings'));
 const xBack=document.createElement('button');xBack.id='xWorkspaceBack';OAUI.set(xBack,'返回');xBack.className='oa-x-tools-back';xBack.onclick=()=>{
   if(xBindingOpen){closeXTools();showSettings(xPlatform);xManagement.deactivate();$('showAdd').focus();return;}
   const origin=xToolsOrigin,back=['tools','drafts'].includes(xPage)?'home':'settings';
   openXWorkspacePage(back);(origin||$(back==='home'?'xHomeTools':'xWorkspaceHome')).focus();
 };$('xSettings').prepend(xBack);
 const xCapabilities=document.createElement('section');xCapabilities.className='oa-capability-details';xCapabilities.append($('xCapabilities'));$('xWorkspaceBack').after(xCapabilities);
 const xRecovery=document.createElement('section');xRecovery.className='oa-capability-details';
 const xRecoveryTitle=document.createElement('h3');xRecoveryTitle.className='oa-content-heading';OAUI.set(xRecoveryTitle,'查询原 X 任务');
 const xRecoveryFields=document.createElement('div');xRecoveryFields.className='oa-x-recovery';
 const xRecoveryKind=document.createElement('select');OAUI.attr(xRecoveryKind,'aria-label','任务类型');
 for(const [value,label] of [['upload','上传'],['post','帖子'],['reply','回复'],['readback','核对原帖']]){
   const option=document.createElement('option');option.value=value;OAUI.set(option,label);xRecoveryKind.append(option);
 }
 const xRecoveryId=document.createElement('input');xRecoveryId.required=true;xRecoveryId.maxLength=128;
 xRecoveryId.pattern='[A-Za-z0-9_\\-]+';OAUI.attr(xRecoveryId,'aria-label','原任务 ID');OAUI.attr(xRecoveryId,'placeholder','原任务 ID');
 const xRecoveryGo=document.createElement('button');xRecoveryGo.type='button';OAUI.set(xRecoveryGo,'查询');
 const xRecoveryResult=document.createElement('output');xRecoveryResult.setAttribute('role','status');
 xRecoveryFields.append(xRecoveryKind,xRecoveryId,xRecoveryGo,xRecoveryResult);
 xRecovery.append(xRecoveryTitle,xRecoveryFields);xCapabilities.after(xRecovery);
 const currentXToolAccount=()=>{
   const row=isXWorkspace()?current():null;
   return row?.state==='BOUND_IDLE'&&row.connection_id==='x-'+row.account_id?row:null;
 };
 const authorizeXToolScope=async (row,scope)=>{
   const valid=()=>isXWorkspace()&&current()?.connection_id===row.connection_id&&current()?.binding_revision===row.binding_revision;
   if(!valid())return;
   await openXAuthorization(true);
   if(valid())await xManagement.authorize(true,scope,row.connection_id);
 };
 function showXOperationTools(){
   if(xPage==='tools'&&document.body.classList.contains('oa-x-tools'))return true;
   if(xCollections.busy)return false;
   openXWorkspacePage('tools');
   return true;
 }
 function prepareFollow(target){
   return xCollections.prepareFollow(target,showXOperationTools);
 }
 const xToolServices={current:currentXToolAccount,call:xPanelRead,authorize:authorizeXToolScope,
   openLink:openXLink,prepareFollow,ui:OAUI};
 const xOperations=OAXOperations(xToolServices);
 const xCollections=OAXCollections(xToolServices);
 $('xBlueSearchOpen').onclick=event=>{
   if(!event.isTrusted||!currentXToolAccount()||!showXOperationTools())return;
   if(xOperations.findBlue()!==false)xOperations.section.scrollIntoView({block:'start'});
 };
 xRecovery.after(xOperations.section);
 xOperations.section.after(xCollections.section);
 let xRecoveryOwner='';
 function clearXRecovery(){
   xOperations.refresh();
   xCollections.refresh();
   const row=activePlatform==='x'?current():null;
   const owner=row?JSON.stringify([row.connection_id,row.account_id,row.binding_revision]):'';
   if(owner===xRecoveryOwner)return;
   xRecoveryOwner=owner;xRecoveryId.value='';OAUI.raw(xRecoveryResult,'');
 }
 const originalXKind=value=>{
   const token=/^[A-Za-z0-9_-]{1,121}-(post|media(?:-[1-4])?)$/.exec(value);
   return token?(token[1]==='post'?'post':'upload'):'';
 };
 xRecoveryId.addEventListener('input',()=>{
   const inferred=originalXKind(xRecoveryId.value);
   if(inferred)xRecoveryKind.value=inferred;
 });
 xRecoveryGo.onclick=async()=>{
   if(xRecoveryGo.disabled||!xRecoveryId.reportValidity())return;
   const row=current(),origin=platformEpoch,selection=selectEpoch;
   if(activePlatform!=='x'||!row){OAUI.set(xRecoveryResult,'请选择一个已绑定的 X 账号。');return;}
   const attempt_id=xRecoveryId.value,inferred=originalXKind(attempt_id);
   const kind=inferred==='post'&&xRecoveryKind.value==='readback'?'readback':inferred||xRecoveryKind.value;
   xRecoveryKind.value=kind;
   xRecoveryGo.disabled=true;OAUI.set(xRecoveryResult,'正在查询…');
   try{
     const args={connection_id:row.connection_id,attempt_id};
     const result=kind==='readback'?
       await xPanelRead('RECOVERY',{tool:'x.posts.readback',arguments:args}):
       await xPanelRead('ATTEMPT_LOCAL_STATUS',{...args,kind});
     if(origin===platformEpoch&&selection===selectEpoch&&current()===row){
       if(result.connection_id!==args.connection_id||result.attempt_id!==attempt_id)
         throw Error('X_ATTEMPT_MISMATCH');
       if(result.state==='NOT_FOUND'){
         OAUI.set(xRecoveryResult,'本号没有这条原任务记录。请核对原账号、类型及任务 ID。');return;
       }
       if(result.state==='RESULT_UNKNOWN'){
         const reason=result.readback_state==='CONFLICTING_TIMELINE_ROWS'?
            '原任务结果未知。时间线对同一帖返回了不同内容，请保留原任务 ID。':
            '原任务结果未知。保留原任务 ID，等待核对。';
         OAUI.set(xRecoveryResult,reason);return;
       }
       const status=[result.state||result.status,result.readback_state,
         result.result?.post_id||result.result?.media_id||result.post_id||result.media_id].filter(Boolean).join(' · ');
       OAUI.raw(xRecoveryResult,status||OAUI.format('已读回原任务。'));
     }
   }catch(problem){
     if(origin===platformEpoch&&selection===selectEpoch&&current()===row){
       if(['X_ATTEMPT_MISMATCH','X_CONNECTION_NOT_FOUND'].includes(problem.message))
         OAUI.set(xRecoveryResult,'无法核对所选账号与原任务，请重新确认原账号。');
       else OAUI.raw(xRecoveryResult,problem.message);
     }
   }finally{xRecoveryGo.disabled=false;}
 };
 xRecoveryId.addEventListener('keydown',event=>{
   if(event.key==='Enter'&&!event.isComposing){event.preventDefault();xRecoveryGo.click();}
 });
 $('contextSettingsTab').addEventListener('click',()=>{closeXTools();contextOpen=true;showSettings(activePlatform);xManagement.deactivate();xhsManagement.deactivate();$('xCapabilities').hidden=activePlatform!=='x';projectContext.activate();});
 $('platformSettingsTab').addEventListener('click',()=>{contextOpen=false;projectContext.deactivate();showSettings(activePlatform);if(activePlatform==='x')xManagement.activate();if(activePlatform==='xiaohongshu')xhsManagement.activate();});
 async function openXAuthorization(existing){
   if(current())openXWorkspacePage('settings');
   else if(!existing){
     xBindingOpen=true;document.body.classList.add('oa-x-binding-open');showSettings(xPlatform);
   }else return;
   OAUI.set($('xWorkspaceBack'),xBindingOpen?'返回 X 平台总览':'返回内容配置');
   document.body.classList.add('oa-x-tools');
   xManagement.openAuthorization(existing,existing);await xManagement.activate();
 }
 const componentDialog=$('wechatComponentDialog');
 const componentStart=$('wechatComponentStart'),componentCheck=$('wechatComponentCheck');
 const componentLink=$('wechatComponentLink'),componentHostOpen=$('wechatComponentHostOpen');
 const componentCancel=$('wechatComponentCancel'),componentClose=$('wechatComponentClose');
 const componentKeep=$('wechatComponentKeep'),componentTransferBegin=$('wechatComponentTransferBegin');
 const componentTransferPanel=$('wechatComponentTransfer');
 const transferOffer='TRANSFER_CONFIRMATION_REQUIRED',transferChallenge='TRANSFER_CHALLENGE_PENDING';
 const componentActive=new Set(['STARTING','PENDING','START_UNKNOWN','EXCHANGING','EXCHANGE_UNKNOWN','START_RECOVERY_REQUIRED',
   'BOUND_WAIT_CLOSE',transferOffer,transferChallenge]);
 const componentWorkspaceIssues=new Set(['WORKSPACE_AUTHENTICATION_REQUIRED',
   'WORKSPACE_NOT_REGISTERED','WORKSPACE_REVOKED','WORKSPACE_PROOF_RECOVERY_REQUIRED',
   'WORKSPACE_LOCAL_STATE_UNAVAILABLE','WECHAT_WORKSPACE_PROOF_INVALID',
   'WECHAT_WORKSPACE_RUNTIME_UNAVAILABLE','WECHAT_WORKSPACE_KEYCHAIN_UNAVAILABLE']);
 const componentMessages={
   STARTING:'微信正在准备扫码授权。请检查原授权结果。',
   PENDING:'请打开微信扫码，完成后这里会自动核对授权。',
   EXCHANGING:'微信授权已返回，正在核对公众号资料。',
   START_UNKNOWN:'微信预授权结果未确认，请保留原授权并检查结果。',
   EXCHANGE_UNKNOWN:'微信换码结果未确认。请保留原授权，不另发扫码。',
   START_RECOVERY_REQUIRED:'发起结果尚未收到。再次准备扫码会按原请求恢复。',
   CANCELLED:'已取消本次授权。',
   EXPIRED:'扫码已过期，可以重新发起。',
   REJECTED:'微信授权未获同意，可以重新发起。',
   REVOKED:'公众号已撤回这次授权。',
   IDLE:'当前没有待检查的扫码。',
   REAUTH_TARGET_UNAVAILABLE:'这个公众号的绑定身份暂不可核对。请刷新账号后重试。',
   REAUTH_INTENT_CONFLICT:'本工作区已有另一笔扫码。请回到原账号卡或原添加入口检查或取消。',
   TARGET_UNVERIFIED:'此工作区尚未核实这个公众号的归属。请核对当前工作区和所选公众号后重试。',
   TARGET_BUSY:'微信正在更新这个公众号的授权。请稍后从本号重试。',
   TARGET_STALE:'本号授权已变化，请刷新账号后再试。',
   REAUTH_TARGET_UNCONFIRMED:'微信尚未确认目标公众号。请检查本次授权结果。',
   REAUTH_ACCOUNT_MISMATCH:'扫码结果与所选公众号不符。请使用原公众号的管理员微信重试。',
   WORKSPACE_PROOF_NOT_CONFIGURED:'此工作区尚未建立扫码凭据。请点「继续微信扫码」初始化。',
   WORKSPACE_PROOF_RECOVERY_REQUIRED:'原工作区的扫码凭据缺失。请恢复原钥匙串凭据，再继续原授权。',
   WORKSPACE_LOCAL_STATE_UNAVAILABLE:'无法读取原工作区记录。请恢复该工作区的连接记录，再继续扫码。',
   WORKSPACE_REVOKED:'官网已停用这个工作区的扫码资格。请联系 Jiusera 支持核对原工作区。',
   WORKSPACE_ENROLLMENT_UNAVAILABLE:'官网暂不能为此工作区开通扫码。请稍后用同一工作区重试。',
   WORKSPACE_ENROLLMENT_RATE_LIMITED:'扫码请求过多，暂时无法发起新的二维码。仍可检查或取消原授权。',
   WORKSPACE_AUTHENTICATION_REQUIRED:'官网无法验证本工作区的扫码凭据（401）。请联系 Jiusera 支持核对工作区登记。',
   WORKSPACE_NOT_REGISTERED:'官网未允许本工作区使用扫码服务（403）。请联系 Jiusera 支持核对工作区登记。',
   WORKSPACE_CONFLICT:'官网已有待处理授权或该公众号已归属另一工作区。请检查原授权。',
   TRANSFER_CONFIRMATION_REQUIRED:'原绑定仍有效。请核对公众号，再决定是否发起第二次管理员授权。',
   TRANSFER_CHALLENGE_PENDING:'请在新打开的微信官方页完成第二次扫码，回来检查同一笔转移。',
   TRANSFER_BLOCKED:'此刻无法继续转移。原请求仍可检查。',
   TRANSFER_NOT_READY:'还没有已核实的转移请求。请检查本次授权。',
   TICKET_OR_COMPONENT_UNAVAILABLE:'公众号扫码暂不可用，官网尚未取得可用微信平台票据或组件凭证。',
   WECHAT_WORKSPACE_KEYCHAIN_UNAVAILABLE:'请先解锁登录钥匙串，再点「重新检查工作区」。若更换过 Python，请让安装维护人员在 Jiusera 工作区恢复原扫码所用的 Python 次版本，重开 Codex 后从本号继续。',
   WECHAT_WORKSPACE_RUNTIME_UNAVAILABLE:'原扫码工作区使用的 Python 当前不可用。请恢复原解释器，再重开工作台并检查本号授权。',
   WECHAT_WORKSPACE_PROOF_INVALID:'本工作区的扫码凭据无法使用。请联系 Jiusera 支持核对登记。',
   WECHAT_COMPONENT_RESPONSE_INVALID:'扫码服务返回的入口或授权状态无效。请检查原授权结果。'
 };
 let componentTarget=null,profileReturnPage='settings';
 let componentBusy=false,componentState='IDLE',componentTrigger=null,componentSession=0;
 let componentReceipt='',componentPoll,componentPollUntil=0,componentPollErrors=0,componentResumeScope=null,componentPopup=null;
 const componentObserved=new Set();
 const componentPolling=new Set(['STARTING','PENDING','START_UNKNOWN','EXCHANGING','EXCHANGE_UNKNOWN',
   'START_RECOVERY_REQUIRED','BOUND_WAIT_CLOSE',transferChallenge]);
 function scheduleComponent(delay){
   clearTimeout(componentPoll);
   if(!closed&&componentDialog.open&&!componentBusy&&!componentOpening&&componentReceipt&&
      Date.now()<componentPollUntil&&componentPolling.has(componentState))
     componentPoll=setTimeout(()=>void componentAction('STATUS'),delay);
 }
 function componentReturned(){
   if(!document.hidden&&componentDialog.open)scheduleComponent(100);
 }
 addEventListener('focus',componentReturned);
 document.addEventListener('visibilitychange',componentReturned);
 let componentOpening=false,componentLinkTimer=0,componentOpeningId=0;
 let componentTransfer=null,componentChallengeId=null;
 const automaticAuthorizations=new Set();
 let componentRetryAt=0,componentRateTimer=0;
 const componentLimit='WORKSPACE_ENROLLMENT_RATE_LIMITED';
 const limitScopes={WORKSPACE_SHORT:'当前工作区短时限制',SHARED_SHORT:'扫码服务短时限制',SHARED_DAILY:'扫码服务每日限制'};
 const componentRecovery=OAWechatRecovery.mount($('wechatComponentStatus'),{area:'authorization',valid:()=>componentDialog.open});
 const componentInfo=(key,diagnosis)=>{OAUI.set($('wechatComponentStatus'),key);
   if(diagnosis)componentRecovery.show(diagnosis,{binding:()=>componentCheck.click(),original:()=>componentCheck.click()});
   else componentRecovery.clear();};
 const componentOpenInfo=key=>OAUI.set($('wechatComponentOpenStatus'),key);
 function clearComponentLimit(){
   clearTimeout(componentRateTimer);
   componentRetryAt=0;
   $('wechatComponentCooldown').hidden=true;
 }
 function showComponentLimit(value){
   clearComponentLimit();
   const note=$('wechatComponentCooldown');
   note.hidden=false;
   const scopes=(value.retry_scopes||[]).filter(scope=>Object.hasOwn(limitScopes,scope)).map(scope=>OAUI.format(limitScopes[scope]));
   if(!Number.isSafeInteger(value.retry_at)||value.retry_at<=0||!scopes.length){
     OAUI.set(note,'扫码服务未返回解除时间。稍后可手动重试。');
     return;
   }
   componentRetryAt=value.retry_at*1000;
   const date=new Date(componentRetryAt).toLocaleString(document.documentElement.lang||'zh-CN');
   function paintTime(){
     const remaining=componentRetryAt-Date.now();
     if(remaining>0){
       OAUI.set(note,'{0}。可在 {1} 后重试。',scopes.join(' · '),date);
       componentRateTimer=setTimeout(paintTime,Math.min(remaining+20,2147483647));
     }else{
       OAUI.set(note,'扫码等待时间已结束。可以手动重试。');
       paintComponent();
     }
   }
   paintTime();
 }
 function clearComponentLink(){
   clearTimeout(componentLinkTimer);
   componentLink.removeAttribute('href');componentChallengeId=null;componentOpening=false;componentOpeningId++;
   componentOpenInfo('');
 }
 function paintComponent(){
   const hasLink=componentLink.hasAttribute('href'),transferring=!!componentTransfer;
   const mayStartChallenge=[transferOffer,'TRANSFER_BLOCKED'].includes(componentState)&&transferring;
   componentTransferPanel.hidden=!transferring;
   $('wechatComponentScanHelp').hidden=transferring;
   $('wechatComponentTransferAccount').textContent=transferring
     ?[componentTransfer.nickname,componentTransfer.account_id].filter(Boolean).join(' · '):'';
   componentLink.hidden=componentBusy||!hasLink||componentOpening;
   componentHostOpen.hidden=componentBusy||!hasLink||!hostCapabilities.openLinks;
   componentHostOpen.disabled=componentOpening;
   OAUI.set(componentLink,componentChallengeId?'打开第二次微信扫码':'打开微信扫码');
   componentStart.hidden=hasLink||transferring;
   OAUI.set(componentStart,'继续微信扫码');
   componentStart.disabled=componentBusy||componentRetryAt>Date.now()||componentWorkspaceIssues.has(componentState)||
     (componentActive.has(componentState)&&componentState!=='START_RECOVERY_REQUIRED')||
     ['REAUTH_INTENT_CONFLICT','WORKSPACE_CONFLICT','REAUTH_TARGET_UNCONFIRMED','REAUTH_TARGET_UNAVAILABLE'].includes(componentState);
   componentCheck.disabled=componentBusy;
   OAUI.set(componentCheck,transferring?'检查转移结果':
     componentWorkspaceIssues.has(componentState)?'重新检查工作区':'检查授权结果');
   componentCancel.hidden=transferring||!['STARTING','PENDING','EXCHANGING'].includes(componentState);
   componentCancel.disabled=componentBusy;
   componentKeep.hidden=!transferring;componentKeep.disabled=componentBusy;
   componentTransferBegin.hidden=!mayStartChallenge;componentTransferBegin.disabled=componentBusy;
 }
 function componentLaunch(value){
   const challenge=value.status===transferChallenge;
   const tx=challenge?value.transfer.authorization_transaction:value.transaction;
   const expiry=challenge?value.transfer.challenge_expires_at:value.expires_at;
   const authorization=challenge?value.transfer.authorization_url:value.authorization_url;
   const url='https://www.readysteadysound.com/jiusera/api/oauth/wechat/authorize?transaction='+tx;
   if(typeof tx!=='string'||!/^[a-f0-9]{48}$/.test(tx)||authorization!==url||
      challenge&&tx===value.transaction||!Number.isSafeInteger(expiry))throw Error('WECHAT_COMPONENT_RESPONSE_INVALID');
   const remaining=expiry*1000-Date.now();
   if(remaining<=0){componentInfo('扫码入口已过期。请检查原授权结果。');return;}
   componentLink.href=url;componentChallengeId=challenge?tx:null;
   componentLinkTimer=setTimeout(()=>{
     clearComponentLink();componentInfo('扫码入口已过期。请检查原授权结果。');paintComponent();
   },Math.min(remaining,2147483647));
 }
 componentLink.onclick=event=>{
   if(componentBusy||componentOpening||!componentLink.hasAttribute('href')){event.preventDefault();return;}
   const address=componentLink.getAttribute('href');
   setTimeout(()=>{
     if(componentLink.getAttribute('href')!==address)return;
     clearComponentLink();paintComponent();
     componentOpenInfo('已打开扫码入口。若浏览器未打开，请先检查授权结果，再使用仍有效的链接。');
   },0);
 };
 async function openComponentBrowser(){
   const session=componentSession,url=componentLink.getAttribute('href');
   if(componentOpening||componentBusy||!url)return;
   if(componentPopup&&!componentPopup.closed&&!componentChallengeId){
     try{
       componentPopup.location.replace(url);componentPopup=null;
       clearComponentLink();paintComponent();componentOpenInfo('扫码完成后会自动核对。');scheduleComponent(100);return;
     }catch(_){componentPopup.close();componentPopup=null;}
   }
   if(!hostCapabilities.openLinks)return;
   const openingId=++componentOpeningId;componentOpening=true;paintComponent();
   componentOpenInfo('正在请 Codex 打开浏览器。你仍可检查授权结果或关闭此窗口。');
   const visible=()=>!closed&&componentDialog.open&&componentSession===session&&componentOpeningId===openingId&&componentLink.getAttribute('href')===url;
   try{
     await openXLink(url);
     if(visible()){
       clearComponentLink();paintComponent();
       componentOpenInfo('已请 Codex 打开浏览器。扫码完成后会自动核对。');
     }
   }catch(_){
     if(visible()){
       componentOpening=false;paintComponent();
       componentOpenInfo('Codex 未确认浏览器是否打开。可继续使用本次扫码链接。');
     }
   }finally{if(componentSession===session)scheduleComponent(100);}
 }
 componentHostOpen.onclick=openComponentBrowser;
 function closeComponent(){
   componentSession++;clearTimeout(componentPoll);clearComponentLink();clearComponentLimit();
   if(componentReceipt)componentObserved.add(componentReceipt);
   componentReceipt='';componentPollUntil=0;
   if(componentPopup&&!componentPopup.closed)componentPopup.close();
   componentPopup=null;
   componentTransfer=null;
   if(componentDialog.open)componentDialog.close();
   if(componentTrigger?.isConnected)componentTrigger.focus();
   else if(componentTarget&&isWechat()){
     const account=Array.from(accountList.children).find(el=>el.dataset.accountKey===key({platform_id:wechatPlatform,...componentTarget}));
     (account?.querySelector('summary')||addWechatAccount).focus();
   }
 }
 async function componentAction(operation){
   if(componentBusy||!componentDialog.open)return;
   clearTimeout(componentPoll);
   const session=componentSession,target=componentTarget;
   const visible=()=>!closed&&componentDialog.open&&componentSession===session;
   componentBusy=true;paintComponent();
   const starting=operation==='OPEN'||operation==='BEGIN';
   componentInfo(operation==='WORKSPACE_STATUS'?'正在检查当前工作区的扫码资格…':
     starting?'正在连接工作区并准备微信二维码…':operation==='TRANSFER_BEGIN'?'正在准备第二次微信管理员授权…':
     operation==='CANCEL'?'正在取消本次扫码…':'正在检查原授权结果…');
   try{
     const reply=await tool('wce.ui.wechat.component_binding',{operation,
       ...(starting?{close_on_saved:true}:{}),
       ...(['STATUS','CANCEL','TRANSFER_BEGIN'].includes(operation)&&componentReceipt?{receipt_id:componentReceipt}:{}),
       ...(target&&operation!=='WORKSPACE_STATUS'?{connection_id:target.connection_id}:{})});
     if(!visible())return;
     const value=reply?.isError?{status:reply.structuredContent?.error||'WECHAT_COMPONENT_SERVICE_UNAVAILABLE'}:content(reply);
     if(value.receipt_id)componentReceipt=value.receipt_id;
     if(value.expires_at&&componentState!=='BOUND_WAIT_CLOSE')componentPollUntil=value.expires_at*1000+3000;
     else if(!componentPollUntil)componentPollUntil=Date.now()+60000;
     const previous=componentState;
     const credentialBlocked=['WECHAT_WORKSPACE_KEYCHAIN_UNAVAILABLE','WECHAT_WORKSPACE_RUNTIME_UNAVAILABLE'].includes(value.status);
     const preserve=!credentialBlocked&&(componentActive.has(previous)||componentTransfer)&&(componentWorkspaceIssues.has(value.status)||
       [componentLimit,'WORKSPACE_CONFLICT','WECHAT_COMPONENT_SERVICE_UNAVAILABLE','WECHAT_COMPONENT_RESPONSE_INVALID','REAUTH_TARGET_UNCONFIRMED'].includes(value.status));
     componentState=preserve?previous:value.status;
     componentPollErrors=preserve?componentPollErrors+1:0;
     if(!preserve){
       componentTransfer=value.transfer||(value.transfer_pending?(componentTransfer||value.transfer_pending):null);
     }
     clearComponentLink();
     if(value.status===componentLimit||value.status==='CANCELLED'&&value.retry_at)showComponentLimit(value);
     else if(!preserve)clearComponentLimit();
     if(value.status==='WORKSPACE_READ'){
       await refresh();
       if(visible())OAUI.set($('wechatComponentStatus'),'已核对本工作区授权，当前有效公众号 {0} 个。',value.active_count);
       return;
     }
     if(value.status==='BOUND'){
       if(target&&(target.account_id!==value.account_id||target.connection_id!==value.connection_id)){
         componentInfo(componentMessages.REAUTH_ACCOUNT_MISMATCH);return;
       }
       const match=items=>items?.find(item=>item.platform_id===wechatPlatform&&item.account_id===value.account_id&&
         (item.connection_id===value.connection_id||!target&&!componentOnly(item))&&
         Number.isSafeInteger(value.binding?.generation)&&item.component_grant?.generation===value.binding.generation);
       const row=(previous==='BOUND_WAIT_CLOSE'?match(rows):null)||match(await refresh({afterWrite:true}));
       if(!visible())return;
       if(value.return_close_pending){
         componentState='BOUND_WAIT_CLOSE';
         if(previous!=='BOUND_WAIT_CLOSE')componentPollUntil=Date.now()+60000;
         componentInfo('本号已保存，正在同步浏览器授权结果。');
         return;
       }
       if(!row||!isWechat()){componentInfo('授权已读回，请刷新账号列表。');return;}
       OACompleteResult(componentDialog,{
         title:value.transferred?'公众号已转移到本工作区':'公众号已核对并保存',
         detail:value.return_close_confirmed===false?
           OAUI.format('{0} · 浏览器回执未确认，可手动关闭授权页。',[name(row)]):name(row),
         dismiss:closeComponent,
         action:{label:'查看状态详情',run:()=>showWechatStatus(row)}
       });
       return;
     }
     if(value.status==='REAUTH_INTENT_CONFLICT'){
       const previousRow=rows.find(row=>row.platform_id===wechatPlatform&&row.account_id===value.pending_account_id);
       if(previousRow){
         OAUI.set($('wechatComponentStatus'),'本工作区已有「{0}」的扫码。请从这张账号卡进入，检查或取消原授权。',name(previousRow));
         return;
       }
       if(value.pending_entry==='add'){
         componentInfo('本工作区已有添加公众号的扫码。请回到「添加公众号」检查或取消原授权。');
         return;
       }
     }
     const key=value.status==='EXCHANGING'&&value.cancel_requested?'已请求取消，正在核对原扫码结果。请检查本次授权。':
       value.status==='PENDING'&&!value.authorization_url?(value.browser_launched?
         '可在已打开的扫码页继续。完成后会自动核对；若已关闭，可取消后再发起。':
         '原扫码入口暂不可重开。可检查授权结果；若原网页已关闭，请取消本次授权后再发起。'):
       componentMessages[value.status]||'公众号扫码服务暂时不可用。请检查原授权结果或稍后重试。';
     componentInfo(key,value.status);
     if(value.status==='PENDING'&&value.authorization_url||
        value.status===transferChallenge&&value.transfer?.authorization_url)componentLaunch(value);
   }catch(error){
     if(!visible())return;
     componentPollErrors++;
     if(!componentPollUntil)componentPollUntil=Date.now()+60000;
     clearComponentLink();
     if(componentWorkspaceIssues.has(error.message))componentState=error.message;
     else if(starting&&!componentActive.has(componentState))componentState='START_RECOVERY_REQUIRED';
     componentInfo(error.message==='HOST_TIMEOUT'?
       'Codex 等待授权工具超时。请检查原授权结果，或关闭后回到同一账号继续。':
       componentMessages[error.message]||'暂时无法读取授权结果。请检查原授权，或关闭后回到同一账号继续。',error.message);
   }finally{
     componentBusy=false;
     if(componentDialog.open&&!closed){
       paintComponent();
       if(visible()&&Date.now()<componentPollUntil)
         scheduleComponent(componentPollErrors?Math.min(30000,2500*2**componentPollErrors):2500);
       if(visible()&&(starting||operation==='TRANSFER_BEGIN')&&!componentLink.hidden){
         componentLink.focus({preventScroll:true});
         const address=componentLink.getAttribute('href');
         if(!automaticAuthorizations.has(address)){
           automaticAuthorizations.add(address);
           void openComponentBrowser();
         }
       }else if(visible()&&!componentKeep.hidden&&!componentTransferBegin.hidden){
         componentKeep.focus({preventScroll:true});
       }else if(!visible())componentInfo('上一次授权请求已返回。请检查原授权结果，或继续本号扫码。');
     }
     if(starting&&componentPopup&&!componentLink.hasAttribute('href')){
       if(!componentPopup.closed)componentPopup.close();
       componentPopup=null;
     }
   }
 }
 componentStart.onclick=()=>void componentAction('BEGIN');
 componentCheck.onclick=()=>void componentAction(!componentTarget&&componentWorkspaceIssues.has(componentState)?'WORKSPACE_STATUS':'STATUS');
 componentCancel.onclick=componentKeep.onclick=()=>void componentAction('CANCEL');
 componentTransferBegin.onclick=()=>void componentAction('TRANSFER_BEGIN');
 componentClose.onclick=closeComponent;
 componentDialog.addEventListener('cancel',event=>{event.preventDefault();closeComponent();});
 async function showWechatStatus(row){
   const original=scopedWechat();
   if(wechatPage!=='profile'||original?.connection_id!==row.connection_id)
     profileReturnPage=original?.connection_id===row.connection_id?wechatPage:'all';
   $('wechatProfileFeedback').textContent='';
   wechatRail.collapse();
   const committed=await openView(wechatPlatform,{user:true,connection:row.connection_id,page:'profile'});
   if(committed&&scopedWechat()?.connection_id===row.connection_id)$('wechatStatusBack').focus({preventScroll:true});
 }
 async function readWechatWorkspace(){
   try{
     const result=await tool('wce.ui.wechat.component_binding',{operation:'WORKSPACE_STATUS'});
     return !result.isError&&content(result).status==='WORKSPACE_READ';
   }catch(_){return false;}
 }
 async function refreshWechatWorkspace(){
   const verified=await readWechatWorkspace();
   const result=await refresh({afterWrite:true});
   if(!verified&&isWechat())notice('微信授权暂未同步，正在显示本机上次核对的状态。',true);
   return result;
 }
 async function refreshWechatProfile(){
   const row=current(),trigger=$('wechatProfileRefresh');
   if(!row||trigger.disabled||!isWechat()||wechatPage!=='profile')return;
   const epoch=++profileReadIntent;trigger.disabled=true;
   const visible=()=>epoch===profileReadIntent&&isWechat()&&wechatPage==='profile'&&current()?.connection_id===row.connection_id;
   try{
     const verified=await readWechatWorkspace();
     if(verified)await refresh({afterWrite:true});
     if(!visible())return;
     if(current()?.component_grant?.state==='REVOKED')return;
     const result=await tool('wce.ui.wechat.component_binding',{operation:'PROFILE_STATUS',connection_id:row.connection_id});
     if(!visible())return;
     if(result.isError||content(result).status!=='PROFILE_READ')throw Error();
     await refresh({afterWrite:true});
     if(visible())OAUI.set($('wechatProfileFeedback'),'已刷新本号官方资料。');
   }catch(_){if(visible())OAUI.set($('wechatProfileFeedback'),'本次未能读取官方资料。请稍后重试。');}
   finally{if(epoch===profileReadIntent)trigger.disabled=false;}
 }
 $('wechatProfileRefresh').onclick=refreshWechatProfile;
 $('wechatStatusBack').onclick=()=>{
   if(profileReturnPage==='all')return openWechatOverview();
   setWechatPage(profileReturnPage);
   accountList.querySelector('.is-selected .account-select')?.focus({preventScroll:true});
 };
 async function openWechatBinding(row=null,trigger=document.activeElement,resume=null){
   if(!ready||removing||componentDialog.open||(!row&&refreshing))return;
   componentSession++;clearComponentLink();clearComponentLimit();
   componentTarget=row?{connection_id:row.connection_id,account_id:row.account_id}:null;
   componentTrigger=trigger;componentState=resume?.status||'IDLE';componentReceipt=resume?.receipt_id||'';
   componentPollUntil=0;componentPollErrors=0;
   if(!resume&&!hostCapabilities.openLinks&&navigator.userActivation?.isActive){
     try{componentPopup=window.open('about:blank','_blank','popup');}catch(_){}
   }
   OAUI.set($('wechatComponentTitle'),row?'重新绑定公众号':'绑定公众号');
   const target=$('wechatComponentTarget');
   target.hidden=!row;target.textContent=row?[name(row),row.account_id].filter(Boolean).join(' · '):'';
   componentInfo(componentBusy?'上一次授权操作尚未返回。你可以关闭此窗口，稍后回到原账号检查。':
     '正在连接工作区并准备微信二维码…');
   componentDialog.showModal();paintComponent();componentClose.focus({preventScroll:true});
   if(!componentBusy)await componentAction(resume?'STATUS':'OPEN');
 }
 async function resumeWechatBinding(scope){
   try{
     const value=content(await tool('wce.ui.wechat.component_binding',{operation:'PENDING'}));
     if(closed||componentResumeScope!==scope||componentDialog.open||!value?.receipt_id||
        componentObserved.has(value.receipt_id))return;
     const cid=value.connection_id;
     const row=cid?rows.find(item=>item.platform_id===wechatPlatform&&item.connection_id===cid):null;
     if(cid&&(!row||scope&&scope!==cid))return;
     await openWechatBinding(row,document.activeElement,value);
   }catch(_){/* Older hosts may not have the local pending receipt operation. */}
 }
 function syncWechatBinding(){
   const scope=ready&&isWechat()&&!refreshing?scopedWechat()?.connection_id||'':null;
   if(scope===componentResumeScope)return;
   componentResumeScope=scope;
   if(scope!==null&&!componentDialog.open)void resumeWechatBinding(scope);
 }
 async function secure(){
   if(!ready||!bindingPlatform()?.binding_supported)return;
   if(activePlatform==='xiaohongshu'){await xhsManagement.begin();return;}
   if(activePlatform==='x'){await openXAuthorization(false);return;}
   if(activePlatform===wechatPlatform)await openWechatBinding();
 }
 async function manageBoardAccount(id,row,reauthorize=false){
   if(id===douyinPlatform){
     await openView(id,{user:true,focus:true,connection:row?.connection_id||''});
     return;
   }
   if(id===wechatPlatform||id===xPlatform){
     boardEntry={platform:id,connection:row?.connection_id||''};
     await openView(id,{user:true,focus:true,connection:boardEntry.connection});
     if(id===wechatPlatform&&reauthorize&&row&&isWechat()&&current()?.connection_id===row.connection_id)
       await openWechatBinding(current());
     if(id===xPlatform&&reauthorize&&row&&isXWorkspace()&&current()?.connection_id===row.connection_id)
       await openXAuthorization(true);
     return;
   }
   if(!platform(id)?.binding_supported||closed)return;
   await openView(id,{user:true,focus:!row});
   const matches=item=>item&&key(item)===key(row)&&item.account_id===row.account_id&&item.binding_revision===row.binding_revision;
   if(!row||closed||view!=='platform'||activePlatform!==id||!rows.some(matches))return;
   await select(key(row));
   if(closed||activePlatform!==id||!matches(current()))return;
   if(!reauthorize){accountList.querySelector('.is-selected .account-select')?.focus();return;}
   if(id==='x')await openXAuthorization(true);
   else if(id==='xiaohongshu')await xhsManagement.reconnect(row.connection_id);
 }
 const openCapabilities=(id,connection='',focus=true)=>openView(id,{user:true,focus,connection,page:'capabilities'});
 const capabilityCheck=OAPlatformCapabilityCheck({tool,ui:OAUI,select:(id,cid)=>openCapabilities(id,cid,false),
   back:id=>openView(id,{user:true,focus:true}),accountName:r=>name(r)||r.label||r.username});
 function syncCapabilities(){
   const active=checkingPlatform();
   $('capabilityOpenCurrent').hidden=active||!(current()&&(isWechat()||isXWorkspace()));
   capabilityCheck.sync(activePlatform,isWechat()?wechatConnection:platformConnection,rows,active);
 }
 $('capabilityOpenCurrent').onclick=()=>openCapabilities(activePlatform,current()?.connection_id||'');
 function boardAccountContext(node,anchor,row,primary,stale){
   cardContext.bind(node,anchor,()=>{
     const items=[{label:OAUI.format('打开本号'),run:primary}];
     if(stale||!rows.some(item=>sameBinding(item,row)))return items;
     if(row.recovery?.local_revision){
       return [...items,{label:OAUI.format('移除此旧账号'),danger:true,
         run:event=>requestAccountRemoval(row,event,true)}];
     }
     if(row.recovery)return items;
     if(row.platform_id===wechatPlatform||row.platform_id===xPlatform)
       items.push({label:OAUI.format('能力检测'),run:()=>void openCapabilities(row.platform_id,row.connection_id)});
     if(accountManageable(row)&&[wechatPlatform,xPlatform,'xiaohongshu'].includes(row.platform_id)){
       const staleGrant=wechatBindingStale(row);
       items.push({label:OAUI.format(staleGrant?'核对授权状态':'重新绑定'),
         run:()=>staleGrant?void refreshWechatWorkspace():void manageBoardAccount(row.platform_id,row,true)},
         {label:OAUI.format('移除账号'),danger:true,run:event=>requestAccountRemoval(row,event,true)});
     }
     return items;
   });
 }
 const douyinFilmReads=new Map();
 async function douyinShowcase(media_id,offset){
   const args={action:'showcase_blob',media_id,offset};
   const key=media_id+':'+offset;
   if(!douyinFilmReads.has(key)){
     const read=new Promise((resolve,reject)=>{
       const late=(reply,error)=>error?reject(error):resolve(reply);
       tool('wce.ui.video.director.media',args,undefined,late,'douyin-film:'+media_id)
         .then(resolve,error=>{if(error.message!=='HOST_TIMEOUT')reject(error);});
     }).then(content).finally(()=>douyinFilmReads.delete(key));
     douyinFilmReads.set(key,read);
   }
   return douyinFilmReads.get(key);
 }
 const openAhoyBoard=OAOpenAhoyBoard({
   ui:OAUI,wechatName:name,decorate:(node,id,label,presentation)=>OAPlatformBranding.decorate(node,id,label,OAUI,presentation),
   avatar,manage:manageBoardAccount,detect:openCapabilities,reload:refreshWechatWorkspace,openLink:openXLink,
   accountContext:boardAccountContext,
   openCanvas:()=>openView('jiusera-canvas',{user:true,focus:true}),
   openLunify:()=>openView('l-unify-home',{user:true,focus:true}),
   openAssets:()=>enterStudio('assets',{user:true,focus:true}),
   douyinVideoAction:async(operation,args,current)=>content(await (current?
     readPanelTool('wce.ui.douyin.video',{operation,...args},current,'douyin:'+operation):
     tool('wce.ui.douyin.video',{operation,...args}))),
   douyinShowcase,
   refreshDouyin:()=>refresh({afterWrite:true}),
   douyinAction:async(operation,args)=>content(await tool('wce.ui.douyin.action',{operation,...args})),
   checkService:async service=>content(await tool('wce.ui.openahoy.mcp.check',{service})),
   
   selectDouyin:connection=>{
     if(view!==douyinPlatform)return;
     const changed=douyinDockConnection!==connection;douyinDockConnection=connection;updateAccountURL(douyinPlatform,connection,undefined,{push:changed});syncOpenAhoyAccountDock();
   },
   handoff:sendChatRequest,
 });

 const platformRefreshButton=$('openAhoyPlatformRefresh'),platformSettingsButton=$('openAhoyPlatformSettings');
 const platformDialog=$('openAhoyPlatformDialog'),platformStatus=$('openAhoyPlatformStatus');
 const accountDock=$('openAhoyAccountTools');
 let platformRefreshPending=null,catalogueChanges=0,douyinDockConnection='';
 const currentDockPlatform=()=>view===douyinPlatform?douyinPlatform:view==='platform'&&accountRoutes.has(activePlatform)?activePlatform:'';
 const inOpenAhoy=()=>view==='openahoy'||Boolean(currentDockPlatform());
 function toggleOpenAhoyDock(){
   if(!inOpenAhoy()){
     openAhoyExpanded=true;
     return openView('openahoy',{user:true,focus:true});
   }
   openAhoyExpanded=!openAhoyExpanded;
   syncOpenAhoyDock();
 }
 function syncOpenAhoyAccountDock(){
   const id=openAhoyExpanded?currentDockPlatform():'';
   const account=!id?'':id===douyinPlatform?rows.find(row=>row.platform_id===id&&row.connection_id===douyinDockConnection)?.connection_id:id===wechatPlatform?scopedWechat()?.connection_id:current()?.connection_id;
   for(const group of accountDock.children)group.hidden=group.dataset.platform!==id;
   accountDock.hidden=!account||id===wechatPlatform;
   wechatHome.dockVisible(id===wechatPlatform&&Boolean(account));
 }
 function syncOpenAhoyDock(){
   const id=currentDockPlatform(),dockRoute=inOpenAhoy()?id||'openahoy':'';
   if(dockRoute!==lastDockRoute){
     lastDockRoute=dockRoute;
     inlinePlatform=id;
     openAhoyExpanded=Boolean(dockRoute);
     if(platformDialog.open)platformDialog.close();
   }
   const registered=openAhoyBoard.workspaceDirectory(directory);
   for(const [key,button] of dockPlatformButtons){
     if(!registered.some(item=>item.id===key)){button.remove();dockPlatformButtons.delete(key);}
   }
   const controls=Boolean(id&&inlinePlatform===id&&registered.some(item=>item.id===id));
   for(const item of registered){
     let button=dockPlatformButtons.get(item.id);
     if(!button){
       button=document.createElement('button');button.type='button';button.dataset.platform=item.id;
       OAPlatformBranding.decorate(button,item.id,item.name,OAUI,'dock');
       OAUI.attr(button,'aria-label',item.name);OAUI.attr(button,'title',item.name);
       button.onclick=()=>{
         if(currentDockPlatform()!==item.id){
           const navigation=openView(item.id,{user:true});
           makeDockOptionVisible(button);return navigation;
         }
         inlinePlatform=inlinePlatform===item.id?'':item.id;
         syncOpenAhoyDock();
         if(inlinePlatform)makeDockOptionVisible(button);
       };
       dockPlatformButtons.set(item.id,button);
     }
     button.setAttribute('aria-pressed',String(item.id===id));
     button.setAttribute('aria-expanded',String(controls&&item.id===id));
     button.setAttribute('aria-controls','openAhoyPlatformRefresh openAhoyPlatformSettings');
   }
   const actionNodes=[platformRefreshButton,platformSettingsButton];
   const ordered=registered.flatMap(item=>[dockPlatformButtons.get(item.id),...(controls&&item.id===id?actionNodes:[])]);
   if(!controls)ordered.push(...actionNodes);
   const items=openAhoyOptions.firstElementChild;
   if(ordered.some((node,index)=>items.children[index]!==node)){
     const focused=document.activeElement;
     let cursor=items.firstElementChild;
     for(const node of ordered){
       if(node!==cursor)items.insertBefore(node,cursor);
       cursor=node.nextElementSibling;
     }
     if(ordered.includes(focused)&&document.activeElement!==focused&&!focused.hidden)focused.focus({preventScroll:true});
   }
   platformRefreshButton.hidden=platformSettingsButton.hidden=!controls;
   const busy=Boolean(platformRefreshPending);
   platformRefreshButton.disabled=busy;
   platformRefreshButton.setAttribute('aria-busy',String(busy));
   openAhoyDisclosure.size();
   openAhoyDisclosure.show(openAhoyExpanded);
   syncOpenAhoyAccountDock();
 }
 function makeDockOptionVisible(button){
   requestAnimationFrame(()=>{
     const track=$('wbDockEntries'),bounds=track.getBoundingClientRect();
     const left=button.getBoundingClientRect().left;
     const right=platformSettingsButton.hidden?button.getBoundingClientRect().right:platformSettingsButton.getBoundingClientRect().right;
     if(right-left<=bounds.width&&right>bounds.right)
       track.scrollBy({left:right-bounds.right+4,behavior:'instant'});
     else if(left<bounds.left)track.scrollBy({left:left-bounds.left-4,behavior:'instant'});
   });
 }
 openAhoyOptions.addEventListener('keydown',event=>{
   if(event.key!=='Escape'||platformDialog.open)return;
   event.stopPropagation();event.preventDefault();
   if(inlinePlatform){
     const button=dockPlatformButtons.get(inlinePlatform);
     inlinePlatform='';syncOpenAhoyDock();button?.focus();
   }else{openAhoyExpanded=false;syncOpenAhoyDock();openAhoyToggle.focus();}
 });
 let platformDirectoryRequest=0;
 platformRefreshButton.onclick=async()=>{
   const id=currentDockPlatform();
   if(!id||platformRefreshPending)return;
   const intent={id,revision:catalogueChanges,view:navigationEpoch,request:++platformDirectoryRequest};
   platformRefreshPending=intent;
   const present=(message,error=false,ownApplied=false)=>{
     if(!closed&&currentDockPlatform()===id&&(ownApplied||intent.view===navigationEpoch)){
       OAUI.set(platformStatus,message);
       platformRefreshButton.setAttribute('title',OAUI.format(message));
       notice(message,error);
     }
   };
   present('正在刷新平台账号…');syncOpenAhoyDock();
   const stillCurrent=()=>!closed&&intent.request===platformDirectoryRequest&&intent.view===navigationEpoch&&currentDockPlatform()===id;
   function apply(reply){
     const value=content(reply);
     validateManagementSnapshot(value);
     const fresh=value.platforms.find(item=>item.id===id);
     if((id!==douyinPlatform||fresh)&&(!fresh||value.platform_reads?.[id]?.state!=='READ'))
       throw new Error('LOCAL_CATALOGUE_UNAVAILABLE');
     if(!stillCurrent())return;
     if(intent.revision!==catalogueChanges){present('已保留较新的平台账号清单');return;}
     if(fresh){
       directory=directory.map(item=>item.id===id?fresh:item);
       lastPlatformReads={...lastPlatformReads,[id]:value.platform_reads[id]};
     }
     applyAccountRows([...rows.filter(row=>row.platform_id!==id),...value.connections.filter(row=>row.platform_id===id)],
       lastPlatformReads,false,true);
     present('平台账号已刷新',false,true);
   }
   try{
     const reply=await tool('wce.ui.management.overview',{},undefined,(value,error)=>{
       if(!stillCurrent()||intent.revision!==catalogueChanges)return;
       try{if(error)throw error;apply(value);}catch(_){present('平台账号暂无法刷新',true);}
     },'platform-overview');
     apply(reply);
   }catch(error){
     present(error.message==='HOST_TIMEOUT'?'仍在等待平台账号清单…':'平台账号暂无法刷新',error.message!=='HOST_TIMEOUT');
   }finally{
     platformRefreshPending=null;syncOpenAhoyDock();
   }
 };
 let networkSettingsEpoch=0;
 function showPlatformNetwork(id){
   const epoch=++networkSettingsEpoch;
   const panel=$('openAhoyNetwork'),mode=$('openAhoyNetworkMode'),save=$('openAhoyNetworkSave');
   const status=$('openAhoyNetworkStatus');
   panel.hidden=![wechatPlatform,douyinPlatform,xhsPlatform].includes(id);
   if(panel.hidden)return;
   OAUI.set($('openAhoyNetworkScope'),id===wechatPlatform?
     '用于插件请求公众号受管服务。微信官方扫码网页仍走浏览器；插件原有的腾讯直连接口继续直连。':
     id===douyinPlatform?'用于插件请求抖音受管服务和检测官方 MCP 入口。抖音扫码网页及宿主自身的 MCP 连接由宿主管理。':
     '用于插件打开的小红书专用浏览器，不影响其他浏览器。改动在下次打开专用浏览器时生效。');
   let saved='';
   mode.onchange=()=>{save.disabled=mode.disabled||mode.value===saved;};
   async function readOrSave(requested){
     mode.disabled=save.disabled=true;
     OAUI.set(status,requested?'正在保存…':'正在读取连接方式…');
     const current=()=>!closed&&platformDialog.open&&networkSettingsEpoch===epoch;
     try{
       const reply=content(await tool('wce.ui.openahoy.network',{platform_id:id,...(requested?{mode:requested}:{})}));
       if(reply.platform_id!==id||!['SYSTEM','DIRECT'].includes(reply.mode)||requested&&reply.mode!==requested)
         throw Error('PLATFORM_NETWORK_NOT_CONFIRMED');
       if(!current())return;
       mode.value=saved=reply.mode;
       OAUI.set(status,requested?(id===xhsPlatform?'已保存，下次打开专用浏览器时生效。':'已保存，下次接口请求生效。'):'');
     }catch(_){
       if(!current())return;
       mode.value=saved;
       OAUI.set(status,requested?'本次保存未确认。请关闭设置后重新读取。':'暂时无法读取连接方式。');
     }finally{
       if(current()){mode.disabled=!saved;mode.onchange();}
     }
   }
   mode.value='';
   save.onclick=()=>{if(!save.disabled&&mode.value!==saved)void readOrSave(mode.value);};
   void readOrSave();
 }
 platformSettingsButton.onclick=()=>{
   const id=currentDockPlatform(),item=openAhoyBoard.workspaceDirectory(directory).find(p=>p.id===id);
   if(!item||platformDialog.open)return;
   const actions=$('openAhoyPlatformActions');
   OAUI.set($('openAhoyPlatformTitle'),'{0}平台设置',item.name);
   const go=()=>openView(id,{user:true,focus:true});
   const show=(label,action)=>{
     const button=document.createElement('button');button.type='button';OAUI.set(button,label);
     button.onclick=()=>{platformDialog.close();void action();};
     actions.append(button);
   };
   actions.replaceChildren();
   show('平台总览',go);
   const bindingLabel={
     [wechatPlatform]:'添加公众号',[xPlatform]:'绑定 X 账号',[xhsPlatform]:'绑定小红书账号',
   }[id];
   if(bindingLabel&&item.binding_supported)show(bindingLabel,async()=>{
     await go();if(currentDockPlatform()===id)await secure();
   });
   if(id===xPlatform||id===wechatPlatform)show('能力检测',()=>openCapabilities(id));
   if(id===douyinPlatform)show('抖音 MCP 接入',async()=>{
     await go();openAhoyBoard.showDouyinSettings();
   });
   platformDialog.showModal();
   showPlatformNetwork(id);
 };
 const accountDockActions={
   x_home:()=>openXWorkspacePage('home',{focus:true}),
   x_produce:openXPublish,
   x_posts:()=>{
     openXWorkspacePage('home');
     const posts=$('xHomePostsTitle');posts.tabIndex=-1;posts.focus();
   },
   x_settings:()=>openXWorkspacePage('settings',{focus:true}),
   xhs_login:()=>{
     const button=$('xhsReconnect');
     if(!button.disabled&&!button.hidden)button.click();
     else{$('xhsStatus').tabIndex=-1;$('xhsStatus').focus();}
   },
   douyin_identity:()=>openAhoyBoard.showDouyinSettings(),
 };
 accountDock.onclick=event=>{
   const button=event.target.closest('[data-account-dock-action]');
   if(!button||accountDock.hidden||button.parentElement.hidden)return;
   accountDockActions[button.dataset.accountDockAction]?.();
 };
 async function readAnalytics(args,current=()=>!closed){
   const result=await readPanelTool('wce.ui.wechat.analytics',args,current,
     args.summary_only?'wechat-home:direct':'wechat-performance:'+args.connection_id);
   if(result?.isError){
     const code=result.structuredContent?.error||result.content?.[0]?.text;
     throw new Error(typeof code==='string'&&/^[A-Z0-9_]{1,96}$/.test(code)?code:'WECHAT_ANALYTICS_UNAVAILABLE');
   }
   return content(result);
 }
 async function xPanelRead(operation,args){
   const result=await tool('x.ui.action',{operation,arguments:args});
   if(result?.isError){
     const code=result.structuredContent?.error||result.content?.[0]?.text;
     throw new Error(typeof code==='string'&&/^X_[A-Z0-9_]{1,94}$/.test(code)?code:'X_READ_UPSTREAM_UNKNOWN');
   }
   return content(result);
 }
 const xRelations=OAXRelations({...xToolServices,refreshAccounts:()=>refresh({afterWrite:true})});
 const analytics=OAWechatAnalytics(readAnalytics,openXLink);
 const productProfile=JiuseraProfile({call:async args=>content(await tool('wce.ui.profile.session',args)),openLink:openXLink});
 const workbench=OAWorkbench({open:(target,{fromDock=false}={})=>target==='openahoy'&&fromDock?toggleOpenAhoyDock():openView(target,{user:true,focus:true}),bindCardContext:cardContext.bind,
   readAnalytics,showcase:{
     readShowcase:(onLate,current)=>homeRead({action:'home_catalog'},onLate,current,'home-catalog'),
     readPublications:(cursor,onLate,current)=>homeRead({action:'home_publications',cursor},onLate,current,'home-publications'),
     readCover:(action,args,current)=>homeRead({action,...args},undefined,current,action),
     cancelReads:()=>{discardLateRead('home-catalog');discardLateRead('home-publications');},
     studio:(action,args)=>mediaTool('wce.ui.studio',{action,...args}),
     director:(action,args)=>mediaTool('wce.ui.video.director.media',{action,...args}),
     openWork:(kind,row)=>{
       const options={user:true,focus:true};
       if(kind==='canvas')return openView('jiusera-canvas',{...options,shot:{scope:row.scope}});
       if(kind==='music')return openView('l-unify',{...options,musicSelection:{project:row.project,song:row.song,version:row.version}});
       if(kind==='assets')return openView(row.kind,{...options,asset:row});
     },
   },
   openLink:openXLink,platformName,platformDirectoryIcon:(node,id,label)=>OAPlatformBranding.decorate(node,id,label,OAUI),
   accountName:row=>name(row)||row.label||row.account_id||''});
 const video = OAVideoCredential((name,args)=>mediaTool(name,args),()=>ready&&!closed,paintModelCredential);
 const homeRead=async(args,onLate,current,lateGroup)=>{
   const late=onLate&&((reply,error)=>{
     if(!current())return;
     try{onLate(error?null:content(reply),error);}catch(_){onLate(null,Error('HOST_ERROR'));}
   });
   while(!closed&&current()){
     const value=content(await tool('wce.ui.studio',args,undefined,late,lateGroup));
     if(value.state!=='READ_DEFERRED')return value;
     await new Promise(resolve=>setTimeout(resolve,750));
   }
   throw Error('VIEW_CLOSED');
 };
 const mediaTool=async(name,args,onProgress)=>{
   const result=await tool(name,args,onProgress);
   if(result?.isError){
     const problem=new Error(result.structuredContent?.error||result.content?.[0]?.text||'VIDEO_TOOL_FAILED');
     problem.diagnostic=result.structuredContent;
     throw problem;
   }
   return content(result);
 };
 OAVideoProviders(sendChatRequest,openXLink,()=>!!hostCapabilities.message?.text);
 const audioWorkspace=OAAudioWorkspace(mediaTool,sendChatRequest,openXLink,()=>!!hostCapabilities.message?.text);
 let audioMode='',audioModel='';
 const modelDialog=$('wbModelDialog');
 const modelEditors=[...modelDialog.querySelectorAll('[data-model-editor]')];
 let arkCatalogEpoch=0,arkCatalogProvider='';
 for(const button of modelDialog.querySelectorAll('[data-ark-model-query]')){
   button.onclick=async()=>{
     const panel=button.closest('[data-model-editor]');
     const result=panel.querySelector('[data-ark-model-result]'),list=panel.querySelector('[data-ark-model-list]');
     const region=button.dataset.arkModelQuery,epoch=++arkCatalogEpoch;
     button.disabled=true;list.replaceChildren();list.hidden=true;OAUI.set(result,'正在读取模型…');
     try{
       const value=await mediaTool('video.ark.models.list',{region});
       if(epoch!==arkCatalogEpoch||value.region!==region)return;
       if(value.state==='OBSERVED'){
         OAUI.set(result,'可见 {0} 个基础模型，实际调用待核验。',value.count);
         for(const model of value.models){
           const item=document.createElement('li');
           item.textContent=[model.id,model.status].filter(Boolean).join(' · ');
           list.append(item);
         }
         list.hidden=!value.count;
       }else{
         const message={NOT_CONFIGURED:'请先配置当前地区的 API Key。',ACTION_REQUIRED:'需要打开本机钥匙串权限。',
           AUTH_REQUIRED:'当前地区鉴权失败，请检查 API Key 权限。',RATE_LIMITED:'方舟限制了读取频率，请稍后重试。'};
         OAUI.set(result,message[value.state]||'当前地区的模型目录暂不可读。');
       }
     }catch(_){if(epoch===arkCatalogEpoch)OAUI.set(result,'当前地区的模型目录暂不可读。');}
     finally{if(epoch===arkCatalogEpoch)button.disabled=false;}
   };
 }
 const vidmuseModel=OAVidMuse(args=>mediaTool('wce.ui.video.vidmuse',args),openXLink,paintModelCredential);
 function syncModelHint(){
   const mask=modelTiles.get(activeModel)?.querySelector('[data-model-mask]').textContent||'';
   $('wbModelDetailHint').hidden=!mask;
   $('wbModelDetailMask').textContent=mask;
 }
 function paintModelCredential(provider,label,mask='',state=''){
   const tile=modelTiles.get(provider);
   OAUI.set(tile.querySelector('[data-model-status]'),label);
   const value=tile.querySelector('[data-model-mask]');
   value.textContent=mask;
   value.hidden=!mask;
   tile.dataset.state=state;
   if(provider===activeModel)syncModelHint();
 }
 function modelTitle(){
   OAUI.raw($('wbModelDialogTitle'),modelTiles.get(activeModel)?.querySelector('[data-model-name]').textContent||'');
 }
 OAUI.onChange(()=>{if(activeModel)modelTitle();});
 const oauthStatuses=['已连接','未连接','暂时无法读取 Suno 连接。','暂时无法读取 ACE Music 连接。'];
 for(const [provider,id] of [['suno','sunoState'],['ace-music','aceState']]){
   const source=$(id);
   new MutationObserver(()=>{
     if(audioMode!=='models'||audioModel!==provider)return;
     const key=oauthStatuses.find(label=>OAUI.format(label)===source.textContent);
     if(key)OAUI.set(modelTiles.get(provider).querySelector('[data-model-status]'),key);
   }).observe(source,{childList:true,characterData:true,subtree:true});
 }
 function syncModelWorkspace(){
   const showing=view==='models';
   const selected=showing?activeModel:'';
   const group=modelTiles.get(selected)?.dataset.modelGroup;
   if(arkCatalogProvider!==selected){
     arkCatalogProvider=selected;arkCatalogEpoch++;
     for(const editor of modelEditors){
       const query=editor.querySelector('[data-ark-model-query]');
       if(!query)continue;
       query.disabled=false;
       OAUI.set(editor.querySelector('[data-ark-model-result]'),'');
       const list=editor.querySelector('[data-ark-model-list]');
       list.replaceChildren();list.hidden=true;
     }
   }
   $('wbModels').hidden=!showing;
   if(showing)modelLayout.paint(modelDetailTrigger?undefined:selected);
   else modelLayout.clearHover();
   $('wbAudioWork').hidden=view!=='audio-workspace';
   video.setPage(showing);
   video.selectProvider(selected);
   vidmuseModel.open(selected==='vidmuse');
   for(const [id,pane] of modelSections)pane.hidden=id!==group;
   for(const editor of modelEditors)editor.hidden=editor.dataset.modelEditor!==selected;
   const nextAudio=group==='music'?'models':view==='audio-workspace'?'production':'';
   const nextAudioModel=group==='music'?selected:'';
   if(nextAudio!==audioMode||nextAudioModel!==audioModel){
     if(audioMode)audioWorkspace.close();
     audioMode=nextAudio;
     audioModel=nextAudioModel;
     const surface=$('audioWorkspace');
     surface.hidden=!audioMode;
     surface.dataset.modelDetail=audioModel;
     if(audioMode){
       (audioMode==='models'?modelSections.get('music'):$('wbAudioWorkBody')).append(surface);
       audioWorkspace.open(null,{mode:audioMode,provider:audioModel});
     }
   }
   if(selected){
     modelTitle();
     syncModelHint();
     if(!modelDialog.open){
       modelDialog.showModal();
       $('wbModelDialogTitle').focus({preventScroll:true});
     }
   }else if(modelDialog.open)modelDialog.close();
 }
 function restoreModelFocus(tile){
   const trigger=modelDetailTrigger;
   modelDetailTrigger=null;
   (trigger?.isConnected?trigger:tile)?.focus();
 }
 function closeModelDetail(){
   const tile=modelTiles.get(activeModel);
   if(!tile)return;
   if(history.state?.jiuseraModelDetail===activeModel){history.back();return;}
   activeModel='';
   updateModelsURL(modelGroup,'',{replace:true});
   syncModelWorkspace();
   restoreModelFocus(tile);
 }
 function openModelDetail(provider,trigger){
   if(view!=='models'||activeModel)return;
   modelDetailTrigger=trigger;
   activeModel=provider;
   updateModelsURL(modelGroup,provider,{layer:true});
   syncModelWorkspace();
 }
 $('wbModelClose').onclick=closeModelDetail;
 modelDialog.addEventListener('cancel',event=>{event.preventDefault();closeModelDetail();});
 for(const [provider,tile] of modelTiles){
   tile.onclick=()=>openModelDetail(provider,tile);
   const item=tile.closest('.wb-model-card'),link=item?.querySelector('.wb-model-link[href]');
   if(item)cardContext.bind(item,tile,()=>[
     {label:OAUI.format('查看模型详情'),run:tile.onclick},
     ...(link&&!link.hidden?[{label:OAUI.format('打开模型官网'),run:()=>link.click()}]:[])
   ]);
 }
 for(const trigger of $('wbModels').querySelectorAll('[data-promo-provider]')){
   trigger.onclick=()=>openModelDetail(trigger.dataset.promoProvider,trigger);
   const item=trigger.closest('.wb-model-promo,.wb-model-story');
   if(item)cardContext.bind(item,trigger,()=>[{label:OAUI.format('查看模型详情'),run:trigger.onclick}]);
 }
 for(const link of $('wbModels').querySelectorAll('.wb-model-link,.wb-model-external'))link.addEventListener('click',event=>{
   if(!hostCapabilities.openLinks)return;
   event.preventDefault();
   openXLink(link.href).catch(()=>notice('无法打开官网链接。'));
 });
 const studioEntries=$('jiuseraEntries'), studioParent=$('openMediaStudio'), assetKinds=$('directorAssetKinds');
 const studioSound=OAStudioPreviewSound($('directorSound'));
 let studioExpanded=false,mediaView='',mainStudio='desk',assetKind='';
 const assetRoute=kind=>kind||'jiusera-assets';
 function updateAssetURL(target,project,{push=false}={}){
   try{
     if(!['http:','https:','file:'].includes(location.protocol))return;
     const url=new URL(location.href);
     const old=routeFromURL();
     if(!target&&studioRoutes.get(old)?.section!=='assets')return;
     clearAccountQuery(url);
     if(studioRoutes.get(url.searchParams.get('view'))?.section==='assets')url.searchParams.delete('view');
     if(project!==undefined){if(project)url.searchParams.set('project',project);else url.searchParams.delete('project');}
     url.hash=target?'view='+target:'';
     if(url.href!==location.href)history[push&&old!==target?'pushState':'replaceState'](history.state,'',url);
   }catch(_){}
 }
 const paintAssetKind=kind=>{
   const active=mediaView==='assets';
   assetKind=active?kind:'';
   assetKinds.hidden=!active||!!kind;
   $('directorAssetBack').hidden=!active||!kind;
   $('articleWritingRules').hidden=!active||kind!=='articles';
   $('audioWorkOpen').hidden=!active||kind!=='audio';
   if(active){
     OAUI.set($('directorTitle'),assetLabels[kind]||'资产库');
     $('directorSound').hidden=!['video','audio'].includes(kind);
   }
 };
 const imageAssets=OAImageAssets(mediaTool);
 const arkAssets=OAArkAssets(mediaTool);
 allowed.add('video.ark.management');
 allowed.add('video.ark.generation.list');
 allowed.add('image.ark.canvas');
 const newsSources=OASourceLibrary(mediaTool,openXLink,()=>accountRead?rows.filter(row=>row.platform_id===wechatPlatform)
   .map(row=>({id:row.connection_id,label:(name(row)||row.label||row.connection_id)+' · '+row.connection_id.slice(-6)})):null);
 const monitor=OAMediaMonitor((action,args)=>mediaTool('wce.ui.video.workspace',{action,...args}),sendChatRequest,
   {musicCall:mediaTool,musicShot:scope=>enterStudio('desk',{shot:{scope},user:true,focus:true}),sound:studioSound,canAttach:row=>director.canAttach(row),attach:row=>director.attach(row),
    typeChanged:kind=>{if(mediaView==='assets'){paintAssetKind(kind);updateAssetURL(assetRoute(kind));}}});
 const gallery=OAAssetGallery(assetKinds,mediaTool,studioSound);
 function selectStudioProject(project){
   gallery.setProject(project);
   if(!['http:','https:','file:'].includes(location.protocol))return;
   try{
     const url=new URL(location.href);
     if((url.searchParams.get('project')||'')===project)return;
     if(project)url.searchParams.set('project',project);else url.searchParams.delete('project');
     for(const field of ['work','scene','shot','revision','tab'])url.searchParams.delete(field);
     history.replaceState(history.state,'',url);
   }catch(_){}
 }
 function showAssetKind(kind='',asset=null){
   if(kind!==assetKind){
     switch(assetKind){
       case 'characters': characters.close();break;
       case 'images': imageAssets.close();break;
       case 'ark': arkAssets.close();break;
       case 'sources': newsSources.close();break;
       case 'articles': $('articleAssetLibrary').hidden=true;break;
       case 'video': case 'audio': case 'gif':
         if(!['video','audio','gif'].includes(kind))monitor.close();
     }
   }
   paintAssetKind(kind);
   const articlePage=$('articleAssetLibrary');
   articlePage.hidden=kind!=='articles';
   if(!kind)gallery.open();else gallery.close();
   document.dispatchEvent(new CustomEvent('jiusera:asset-category',{detail:{kind,asset}}));
   if(kind==='characters')characters.open(asset);
   else if(kind==='images')imageAssets.open(asset);
   else if(kind==='ark')arkAssets.open();
   else if(kind==='sources')void newsSources.open();
   else if(['video','audio','gif'].includes(kind))monitor.open(kind,asset);
 }
 for(const control of assetKinds.querySelectorAll('[data-asset-kind]')){
   const openCategory=(asset=null)=>{
     enterStudio('assets',{kind:control.dataset.assetKind,asset,user:true,focus:true});
     if(asset)$('directorTitle').focus({preventScroll:true});
   };
   control.onclick=event=>{
     if(event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
     event.preventDefault();
     openCategory(control.dataset.assetKind==='articles'?gallery.selectedArticle():null);
   };
   const tile=control.closest('.ja-exhibit');
   if(tile)cardContext.bind(tile,control,()=>{
     const article=control.dataset.assetKind==='articles'?gallery.selectedArticle():null;
     return [{label:OAUI.format(article?'打开文章':'打开分类'),run:()=>openCategory(article)}];
   });
 }
 $('directorAssetBack').onclick=()=>{
   const wasSources=assetKind==='sources';
   const previous=Array.from(assetKinds.querySelectorAll('[data-asset-kind]'))
     .find(control=>control.dataset.assetKind===assetKind);
   enterStudio('assets',{user:true,focus:true});
   const origin=wasSources?$('wbAssetSources'):previous;
   origin?.focus({preventScroll:true});
 };
 async function openProjectSettings(){
   await openView('jiusera-canvas',{user:true,focus:true});
   if($('wbProject').getAttribute('aria-expanded')!=='true')$('wbProject').click();
   $('wbProject').focus({preventScroll:true});
 }
 async function stageCanvasForDouyin(source){
   const available=rows.filter(row=>row.platform_id===douyinPlatform&&row.state==='BOUND_IDLE');
   const original=navigationEpoch,trigger=document.activeElement;
   const dialog=document.createElement('dialog');
   dialog.className='ob-douyin-panel';
   const title=document.createElement('h2'),status=document.createElement('p'),actions=document.createElement('div');
   title.textContent='加入抖音待发';status.setAttribute('role','status');actions.className='ob-actions';
   const add=(label,run)=>{
     const button=document.createElement('button');button.type='button';OAUI.set(button,label);
     button.onclick=run;actions.append(button);return button;
   };
   if(!available.length)status.textContent='请先在 OpenAhoy 绑定抖音账号。';
   for(const item of available){
     const action=add(name(item)||item.masked_open_id,async()=>{
       if(navigationEpoch!==original||!dialog.open)return;
       for(const button of actions.children)button.disabled=true;
       try{
         const result=content(await tool('wce.ui.douyin.video',{operation:'STAGE_CANVAS',connection_id:item.connection_id,source}));
         if(!result.draft?.id)throw Error('DOUYIN_STAGE_UNAVAILABLE');
         dialog.close();
         if(navigationEpoch===original)await openView(douyinPlatform,{user:true,focus:true,connection:item.connection_id});
       }catch(_){status.textContent='未确认送入待发，请重新打开原成片。';}
       finally{for(const button of actions.children)button.disabled=false;}
     });
     action.setAttribute('aria-label','加入 '+(name(item)||item.masked_open_id)+' 的待发视频');
   }
   add('取消',()=>dialog.close());
   dialog.append(title,status,actions);document.body.append(dialog);
   dialog.addEventListener('close',()=>{dialog.remove();if(navigationEpoch===original)trigger?.focus({preventScroll:true});},{once:true});
   dialog.showModal();
 }
 const characters=OACharacterLibrary(mediaTool,openProjectSettings,sendChatRequest,()=>!!hostCapabilities.message?.text,cardContext.bind);
 const director=OADirector(mediaTool,sendChatRequest,()=>!!hostCapabilities.message?.text,{
   bindCardContext:cardContext.bind,stageDouyin:stageCanvasForDouyin,
    guideChanged:()=>guide?.render(),imwWork:showIMWWork,
    imwChoose:scope=>{if(imwOn){imwIntent++;imwPending=null;imwTarget=scope;imwKnown=null;imwCurrent='';imwSong=null;updateIMWBinding(null,null,null);}},
    vidmuse:vidmuseModel,
    vidmuseSettings:()=>{openView('models',{user:true,focus:true});openModelDetail('vidmuse');},
    sound:studioSound,chooseCharacter:characters.choose,readCharacterOriginal:characters.readOriginal,
    closeCharacterPicker:characters.closePicker,
    go:section=>enterStudio(section,{user:true,focus:true}),
    back:()=>enterStudio(mainStudio,{user:true,focus:true}),
    library:()=>enterStudio('assets',{kind:'video',user:true,focus:true}),
    asset:asset=>enterStudio('assets',{kind:asset.kind||asset.family,asset,user:true,focus:true}),
    source:url=>{
      const target=new URL(url);
      if(target.protocol!=='https:'||!['www.douyin.com','deepmind.google'].includes(target.hostname))
        throw Error('DIRECTOR_INVALID_SOURCE');
      return openXLink(target.href);
    },
    project:openProjectSettings,projectSelected:selectStudioProject,openLink:openXLink,
 });
 const intro=$('homeIntroPlayer'),introToggle=$('homeIntroToggle');
 let introPreference=false;
 const homeIntro=intro?OAFramePlayer(intro,async start=>{
   OAUI.set($('homeIntroStatus'),'');
   return content(await tool('wce.ui.video.workspace',{action:'intro_frames',start}));
 },10.5,{poster:intro.dataset.poster,showControls:false,loop:true,failed:()=>{
   introPreference=false;
   OAUI.set($('homeIntroStatus'),'宣传片暂时无法播放。');
   syncIntro();
 }}):null;
 function syncIntro(){
   if(!homeIntro)return;
   const visible=ready&&!closed&&view==='about'&&!document.hidden;
   if(visible&&introPreference)homeIntro.play();
   else if(homeIntro.isPlaying())homeIntro.pause();
   introToggle.disabled=!visible;
   OAUI.set(introToggle,homeIntro.isPlaying()?'暂停':'播放');
 }
 if(introToggle){
   introToggle.onclick=()=>{introPreference=!homeIntro.isPlaying();syncIntro();};
   document.addEventListener('visibilitychange',syncIntro);
 }
 function showMedia(section,{kind='',asset,shot}={}){
   if(imwOn&&!(view==='l-unify'&&section==='monitor'))disableIMW();
   const before=mediaView;
   if(!before&&!section)return;
   if(before!==section){
     navigationEpoch++;
     if(before==='assets'){
       gallery.close();characters.close();monitor.close();imageAssets.close();arkAssets.close();newsSources.close();$('articleAssetLibrary').hidden=true;
       document.dispatchEvent(new CustomEvent('jiusera:asset-category',{detail:{kind:'',asset:null}}));
     }
     if(before==='tasks')monitor.close();
   }
   mediaView=section;
   $('mediaStudio').hidden=!section||imwOn;
   document.body.classList.toggle('oa-video-open',!!section);
   if(section!=='assets')paintAssetKind('');
   if(!section){director.close();return;}
   if(!before){
     closeXTools();xManagement.deactivate();xhsManagement.deactivate();projectContext.deactivate();
     void director.open(section,shot);
   }else{
     director.view(section);
     if(shot)void director.openShot(shot);
   }
   if(section==='assets'&&(before!==section||kind!==assetKind||asset))showAssetKind(kind,asset);
   if(section==='tasks'&&before!==section)monitor.open('all');
 }
 function paintStudioNavigation(){
   studioParent.setAttribute('aria-expanded',String(studioExpanded));
   studioEntries.hidden=!studioExpanded;
   for(const button of studioEntries.querySelectorAll('[data-studio-page]'))
     button.setAttribute('aria-current',mediaView&&mainStudio===button.dataset.studioPage?'page':'false');
 }
 function enterStudio(section,{kind,asset,shot,user=false,focus=false,routeTarget}={}){
   if(closed||!ready)return;
   if(section==='monitor')return openView('l-unify',{imwVideo:true,shot,user,focus});
   if(view!=='studio'){
     platformEpoch++;selectionIntent++;selectEpoch++;
     closeFloatingMenus();notice('');view='studio';
   }
   studioExpanded=true;
   if(section in studioURLs)mainStudio=section;
   if(user){
     explicitNavigation=true;
     if(section==='assets')updateAssetURL(routeTarget||assetRoute(kind),gallery.project(),{push:true});
     else if(section==='desk'||section==='monitor')updateWorkspaceURL(studioURLs[section],shot);
   }
   showMedia(section,{kind,asset,shot});renderView();renderPlatforms();
   if(focus&&!asset)$('directorTitle').focus({preventScroll:true});
 }
 function updateWorkspaceURL(target,shot){
   if((!shot&&routeFromURL()===target)||!['http:','https:','file:'].includes(location.protocol))return;
   try{
     const url=new URL(location.href);
     clearAccountQuery(url);
     const params=new URLSearchParams({view:target});
     if(target==='jiusera-monitor'&&shot?.kind==='mv-work'){
       params.set('project',shot.scope.project_id);
       params.set('work',shot.scope.work_id);
     }
     if(target==='jiusera-canvas'&&shot){
       for(const field of ['project','work','scene','shot','revision'])params.set(field,shot.scope[field+'_id']);
       if(shot.tab)params.set('tab',shot.tab);
     }
     url.hash=params.toString();
     if(url.href!==location.href)history.pushState(history.state,'',url);
   }catch(_){}
 }
 function updateModelsURL(group,provider='',{replace=false,layer=false}={}){
   if(!['http:','https:','file:'].includes(location.protocol))return;
   try{
     const url=new URL(location.href);
     clearAccountQuery(url);
     const fragment=new URLSearchParams({view:'models'});
     if(group)fragment.set('group',group);
     if(provider)fragment.set('provider',provider);
     url.hash=fragment.toString();
     if(url.href!==location.href)
       history[replace?'replaceState':'pushState']({...history.state,jiuseraModelDetail:layer?provider:''},'',url);
   }catch(_){}
 }
 function updateLunifyURL(target,selection,musicProject,musicFeature,video=false,videoScope=null,replace=false){
   if(!['http:','https:','file:'].includes(location.protocol))return;
   try{
     const url=new URL(location.href);
     clearAccountQuery(url);
     if(target!=='l-unify'&&routeFromURL()===target&&!selection&&!musicProject&&!musicFeature)return;
     const fragment=new URLSearchParams({view:target});
     if(target==='l-unify'&&selection){
       for(const field of lunifyFields)if(selection[field])fragment.set(field,selection[field]);
     }
     if(target==='l-unify-songs'&&musicProject)fragment.set('project',musicProject);
     if(target==='l-unify'&&musicFeature)fragment.set('feature',musicFeature);
     if(target==='l-unify'&&(video||videoScope)){
       if(video)fragment.set('video','1');
       if(videoScope?.project_id)fragment.set('project',videoScope.project_id);
       if(videoScope?.work_id)fragment.set('work',videoScope.work_id);
     }
     if(url.hash.slice(1)===fragment.toString())return;
     url.hash=fragment.toString();
     history[replace?'replaceState':'pushState'](history.state,'',url);
   }catch(_){}
 }
 addEventListener('popstate',()=>{
   const launch=launchFromURL();
   const target=launch.target||homeView;
   const section=studioRoutes.get(target)?.section;
   if(section==='assets')gallery.setProject(new URLSearchParams(location.search).get('project')||'');
   void openView(target,{...launch,focus:true});
 });
 function renderView(){
   xRelations.sync();
   document.body.classList.toggle('oa-platform-view',view==='platform');
   document.body.classList.toggle('oa-x-workspace',isXWorkspace());
   if(!isXWorkspace()){
     $('xHome').hidden=$('xOverview').hidden=$('xWorkspaceHome').hidden=true;
     if(xHomeScope)syncXHome();
     if(xOverviewScope!==null)syncXOverview();
     xOverviewCredits.sync();
   }
   document.body.classList.toggle('oa-account-workspace',isAccountWorkspace());
   $('xPlatformBack').hidden=platformAccountRail.hidden=!isAccountWorkspace();
   platformRail.show(isAccountWorkspace());
   if(view!==douyinPlatform)openAhoyBoard.hideDouyin();
   renderWechatWorkspace();
   syncWechatBinding();
   syncIntro();
   $('openAhoyHome').hidden=view!=='about';
   syncModelWorkspace();
   $('nativeWorkspace').hidden=view!=='platform';
   const screen=view==='studio'?(mediaView==='desk'?'canvas':mediaView):view;
   const previous=document.body.dataset.workbench;
   if(previous==='l-unify'&&screen!==previous){globalThis.OAIMWVideo?.forgetFolded?.();OAStudio.closeStudio();}
   if(previous!==screen&&['l-unify-home','l-unify-songs'].includes(previous))OAStudio.closeHome(screen);
   workbench.paint(screen,{showCanvas:screen==='canvas'});
   productProfile.show(screen==='profile');
   syncOpenAhoyDock();
   paintStudioNavigation();
   guide?.render();
 }
 const lunifyCall=args=>mediaTool('wce.ui.studio',args);
 function openLunifyStudio(selection, feature) {
   const container=$('wbMusic');
   OAStudio.open(container,lunifyCall,selection,feature,lunifyNavigation);
   const root=container.querySelector('lus-studio')?.shadowRoot;
   const style=$('jiusera-select-style');
   if(root && style && !root.getElementById(style.id))root.append(style.cloneNode(true));
 }
 const lunifyProductionIntent={
   prepare:'与我沟通这首歌的创作意图，整理制作稿。',
   generate:'为这首歌准备或接续官方 Suno 生成。先读原任务与授权。',
   archive:'查原曲与已授权的音频，按原版本接续归档。',
   stems:'读回并导入这首歌此版本的已有分轨，缺失时说明实际拆分选择。'
 };
 const lunifyId=/^[A-Za-z0-9_][A-Za-z0-9_-]{0,95}$/;
 const lunifyHandoffs=new Map();
 function lunifyCanHandoff(){return ready&&!closed&&!!hostCapabilities.message?.text;}
 function lunifyMVInstruction(selection,receipt){
   const request={project:selection.project,song:selection.song,version:selection.version,
     work_id:receipt.work_id,timeline_version:receipt.timeline_version,source:receipt.source,window:receipt.window};
   return '在当前 Codex 对话继续制作这版歌曲的 MV。使用 $wechat-ecosystem:video-director；L-unify IMW 已经保存剪辑草稿。'+
     '按精确项目与 work_id 读 video.director.read action=timeline，保留手调及已采用的画面、切点和音轨。'+
     '使用 own.music.production 的 lookup 读这版歌词，按选定的歌曲时间窗做分镜并回到同一作品。'+
     '沿当前对话已有授权推进，本按钮未增加付费生成授权。'+
     '\n'+JSON.stringify(request);
 }
 let imwOn=false,imwIntent=0,imwTarget=null,imwCurrent='',imwSong=null,imwKnown=null,imwPending=null;
 const imwSound=$('directorSound'),soundHome=imwSound.parentElement,soundNext=imwSound.nextSibling;
 const imwHistory=new Map();
 let imwLastClosed=null;
 const imwAudioContext=selection=>JSON.stringify(lunifyFields.map(k=>selection?.[k]||''));
 const imwSongKey=selection=>selection&&lunifyFields.every(k=>lunifyId.test(selection[k]||''))?
   JSON.stringify(lunifyFields.map(k=>selection[k])):'';
 const imwScopeKey=scope=>[scope?.project_id,scope?.work_id].every(id=>/^[a-f0-9]{32}$/.test(id||''))?scope.project_id+':'+scope.work_id:'';
 function updateIMWBinding(scope,selection,sha,state){
   const body=document.body.dataset;
   for(const key of ['imwProject','imwWork','imwSong','imwSongVersion','imwMusicSha','imwBindingState'])delete body[key];
   if(state)body.imwBindingState=state;
   if(scope?.project_id)body.imwProject=scope.project_id;
   if(scope?.work_id)body.imwWork=scope.work_id;
   if(selection&&imwSongKey(selection)&&selection.project===scope?.project_id){
     body.imwSong=selection.song;body.imwSongVersion=selection.version;
     if(/^[a-f0-9]{64}$/.test(sha||''))body.imwMusicSha=sha;
   }
   document.dispatchEvent(new CustomEvent('jiusera:imw-binding'));
 }
 function setIMWOpening(opening){
   const studio=$('wbMusic').querySelector('lus-studio');
   if(studio&&opening!==studio.hasAttribute('data-imw-opening')){
     const animate=!imwOn&&opening;
     const from=animate?studio.disclosure.takeHeight():0;
     studio.toggleAttribute('data-imw-opening',opening);
     if(animate)void studio.disclosure.reveal(from);
   }
   $('imw-video-toggle')?.setAttribute('aria-expanded',String(opening||imwOn));
 }
 function expandIMW(shot,binding){
   if(view!=='l-unify')return;
   enableIMW(shot,binding);
   updateLunifyURL('l-unify',binding?.selection,null,null,true,shot?.scope,true);
 }
 function disableIMW(){
   imwIntent++;imwPending=null;
   $('wbMusic').querySelector('lus-studio')?.disclosure?.reset();
   setIMWOpening(false);
   if(!imwOn)return;
   OAStudio.setVideoMode(false);
   imwOn=false;imwCurrent='';imwTarget=null;imwKnown=null;imwSong=null;
   delete document.body.dataset.imwVideo;
   updateIMWBinding(null,null,null);
   soundHome.insertBefore(imwSound,soundNext);
 }
 function showIMWWork(project,work){
   if(!imwOn||view!=='l-unify')return;
   if(!work||work.inbox||work.kind==='article'){
     if(project&&!imwTarget)OAStudio.setVideoProject(project,null);
     if(imwCurrent){imwCurrent='';imwSong=null;updateIMWBinding(null,null,null);}
     return;
   }
   const scope={project_id:project,work_id:work.id},key=imwScopeKey(scope);
   if(imwTarget&&(imwTarget.project_id!==project||imwTarget.work_id&&imwTarget.work_id!==work.id))return;
   if(key===imwCurrent)return;
   imwTarget=null;imwCurrent=key;
   const known=imwKnown&&imwScopeKey(imwKnown.scope)===key?imwKnown:null;
   imwSong=known?.selection||null;
   OAStudio.setVideoProject(project,imwSong);
   updateIMWBinding(scope,imwSong,known?.sha,known?.sha?null:'pending');
   imwHistory.set(imwSongKey(imwSong)||project,scope);imwHistory.set('video',scope);
   updateLunifyURL('l-unify',imwSong,null,null,true,scope,true);
   if(known?.sha)return;
   const intent=imwIntent;
   // Resolve the take inside the open project. Only the original bound take inherits a score window.
   const current=()=>imwOn&&intent===imwIntent&&imwCurrent===key;
   void (async()=>{
     const binding=await lunifyCall({action:'mv_binding',project,work_id:work.id});
     if(!current())return;
     if(binding.project!==project||binding.work_id!==work.id)throw Error('IMW_BINDING_CHANGED');
     const linked=binding.bound?{project,song:binding.song,version:binding.version}:null;
     const studio=$('wbMusic').querySelector('lus-studio');
     const selection=known?.selection||linked||await studio?.imwProjectSelection(project);
     if(!current())return;
     if(!selection){updateIMWBinding(scope,null,null);return;}
     if(!imwSongKey(selection)||selection.project!==project)throw Error('IMW_BINDING_CHANGED');
     const sha=linked&&imwSongKey(linked)===imwSongKey(selection)?binding.source?.sha256:null;
     imwSong=selection;imwKnown={scope,selection,sha};
     OAStudio.setVideoProject(project,selection);updateIMWBinding(scope,selection,sha);
     imwHistory.set(imwSongKey(selection),scope);
     openLunifyStudio(selection);
     updateLunifyURL('l-unify',selection,null,null,true,scope,true);
   })().catch(problem=>{
     if(current()){updateIMWBinding(scope,null,null,'error');notice(problem.message,true);}
   });
 }
 function enableIMW(shot,binding){
   globalThis.OAIMWVideo?.forgetFolded?.();
   imwLastClosed=null;imwOn=true;mainStudio='monitor';imwCurrent='';imwTarget=shot?.scope||null;
   imwKnown=binding||null;imwSong=binding?.selection||null;
   document.body.dataset.imwVideo='true';
   updateIMWBinding(null,null,null,'pending');
   if(imwTarget?.project_id)OAStudio.setVideoProject(imwTarget.project_id,imwSong);
   OAStudio.setVideoMode(true);
   $('daWork').before(imwSound);
   if(mediaView==='monitor'&&shot){
     director.close();mediaView='';
   }
   showMedia('monitor',{shot});
 }
 async function openLunifyMV(receipt,selection){
   const scope={project_id:receipt.project_id,work_id:receipt.work_id};
   if(!imwSongKey(selection)||selection.project!==scope.project_id||!imwScopeKey(scope))return;
   return openView('l-unify',{user:true,focus:true,imwVideo:true,musicSelection:selection,
     shot:{kind:'mv-work',scope},imwBinding:{scope,selection,sha:receipt.source?.sha256}});
 }
 async function toggleIMW(enabled,selection,remember=true){
   if(view!=='l-unify')return;
   const editor=$('wbMusic').querySelector('lus-studio');
   if(!editor)return;
   if(enabled&&editor.disclosure.reversing()){
     ++imwIntent;
     const height=editor.disclosure.takeHeight();
     if(imwOn){
       void editor.disclosure.reveal(height);
       $('imw-video-toggle').setAttribute('aria-expanded','true');
       return;
     }
     imwPending=null;setIMWOpening(false);
   }
   if(!enabled){
     const requestedScope=imwTarget;
     const intent=++imwIntent;
     if(imwOn||editor.hasAttribute('data-imw-opening')){
       globalThis.OAIMWVideo?.pause?.();
       $('imw-video-toggle').setAttribute('aria-expanded','false');
       if(!await editor.disclosure.collapse()||intent!==imwIntent||view!=='l-unify')return;
     }
     editor.disclosure.reset();
     const {imwProject:project_id,imwWork:work_id}=document.body.dataset;
     const scope=imwScopeKey({project_id,work_id})?{project_id,work_id}:requestedScope;
     imwLastClosed=remember&&imwScopeKey(scope)?{audio:imwAudioContext(selection),scope}:null;
     globalThis.OAIMWVideo?.retainFolded?.(remember?scope:null,selection);
     const foldedScope=remember&&scope&&globalThis.OAIMWVideo?.detachedAudio?.()?.rows?.length?scope:null;
     disableIMW();showMedia('');updateLunifyURL('l-unify',selection,null,null,false,foldedScope,true);return;
   }
   const key=imwSongKey(selection),project=selection?.project;
   const remembered=imwLastClosed?.audio===imwAudioContext(selection)?
     imwLastClosed.scope:imwHistory.get(key||project||'video');
   imwLastClosed=null;
   if(remembered)return expandIMW({kind:'mv-work',scope:remembered},
     key&&selection.project===remembered.project_id?{scope:remembered,selection}:null);
   if(!key)return expandIMW(/^[a-f0-9]{32}$/.test(project||'')?{kind:'imw-project',scope:{project_id:project}}:undefined);
   if(imwPending===key)return;
   const intent=++imwIntent;imwPending=key;setIMWOpening(true);
   try{
     const receipt=await lunifyCall({action:'start_mv',...selection,window:'whole_song'});
     const studio=$('wbMusic').querySelector('lus-studio');
     const current=studio&&{project:studio.project?.id,song:studio.song?.id,version:studio.version?.id};
     if(intent===imwIntent&&view==='l-unify'&&imwSongKey(current)===key){
       const scope={project_id:receipt.project_id,work_id:receipt.work_id};
       if(scope.project_id===project&&imwScopeKey(scope))
         expandIMW({kind:'mv-work',scope},{scope,selection,sha:receipt.source?.sha256});
     }
   }catch(problem){
     if(intent!==imwIntent||view!=='l-unify')return;
     if(['music_mv_full_mix_required','music_mv_compatible_mix_required','music_mv_audio_unavailable'].includes(problem.message))
       expandIMW({kind:'imw-project',scope:{project_id:selection.project}});
     else notice(problem.message,true);
   }finally{if(intent===imwIntent){imwPending=null;setIMWOpening(false);}}
 }
 document.addEventListener('jiusera:imw-video-toggle',event=>void toggleIMW(event.detail.enabled,event.detail.selection));
 document.addEventListener('jiusera:imw-selection-changed',event=>{
   if(!imwOn||imwSongKey(imwSong)===imwSongKey(event.detail))return;
   void toggleIMW(false,event.detail,false);
 });
 function lunifyProductionRequest(action,selection){
   if(!lunifyCanHandoff())return Promise.reject(new Error('HOST_MESSAGE_UNAVAILABLE'));
   if(!Object.hasOwn(lunifyProductionIntent,action)||!selection||
      !lunifyFields.every(field=>typeof selection[field]==='string'&&lunifyId.test(selection[field])))
     return Promise.reject(new Error('LUNIFY_SELECTION_INVALID'));
   const scope=Object.fromEntries(lunifyFields.map(field=>[field,selection[field]]));
   const request=JSON.stringify({action,...scope});
   if(lunifyHandoffs.has(request))return lunifyHandoffs.get(request);
   const text='使用 Jiusera 的 $wechat-ecosystem:lunify-music-production。'+lunifyProductionIntent[action]+
     '\n按下列 L-unify 目标读回真实歌卡和原任务，保留原词。任何需要扣额度的动作按我在聊天中给出的授权处理。'+
     '\n'+request;
   const sent=sendChatRequest(text).finally(()=>lunifyHandoffs.delete(request));
   lunifyHandoffs.set(request,sent);
   return sent;
 }
 const lunifyNavigation={
   cardContext,
   canStartProduction:lunifyCanHandoff,
   mvInstruction:lunifyMVInstruction,
   openMV:openLunifyMV,
   sendMV:sendChatRequest,
   startProduction:lunifyProductionRequest,
   openHome:()=>openView('l-unify-home',{user:true,focus:true}),
   openSongs:musicProject=>openView('l-unify-songs',{user:true,focus:true,musicProject}),
   openStudio:(musicSelection,musicFeature)=>openView('l-unify',{user:true,focus:true,musicSelection,musicFeature}),
   openAssets:()=>openView('audio',{user:true,focus:true})
 };
 async function openView(target,{user=false,focus=false,shot,asset,connection='',page,modelSection,modelProvider,musicSelection,musicProject,musicFeature,imwVideo=false,imwBinding,foldedScope}={}){
   if(target==='jiusera-monitor'||target==='media'){target='l-unify';imwVideo=true;}
   imwIntent++;imwPending=null;setIMWOpening(false);
   closeFloatingMenus();
   if(closed||!ready)return;
   const previousModel=view==='models'?activeModel:'';
   const wasWechat=isWechat();
   if(wasWechat&&target===wechatPlatform)return switchWechatWorkspace(connection,page,{user,focus});
   if(wasWechat)resetWechatFade();
   const wasAccountWorkspace=isAccountWorkspace();
   const douyinReturn=view===douyinPlatform&&target==='openahoy'?launchFromURL():null;
   if(user&&target==='l-unify'&&view==='l-unify-songs'&&!musicSelection)
     musicSelection=OAStudio.homeSelection()||undefined;
   if(user&&lunifyRoutes.has(target))updateLunifyURL(target,musicSelection,musicProject,musicFeature,imwVideo,shot?.scope);
   if(target==='music-recipes'){
     enterStudio('assets',{kind:'audio',user,focus,routeTarget:target});
     void monitor.openRecipes(focus);
     return;
   }
   if(studioRoutes.has(target)){
     const {section,kind}=studioRoutes.get(target);
     enterStudio(section,{kind,asset,user,focus,shot});
     return;
   }
   if(activePlatform!==target||view!=='platform')notice('');
   if(user)explicitNavigation=true;
   if(['about','models','audio-workspace','published','openahoy','profile',douyinPlatform].includes(target)||lunifyRoutes.has(target)){
     if(target==='models'){
       modelGroup=modelGroupOf(modelSection);
       activeModel=modelId(modelProvider);
       if(user)updateModelsURL(modelGroup,activeModel);
     }else if(user&&target===douyinPlatform)updateAccountURL(target,connection,undefined,{push:view!==target});
     else if(user&&!lunifyRoutes.has(target))updateWorkspaceURL(target);
     platformEpoch++;selectionIntent++;selectEpoch++;navigationEpoch++;
     closeXTools();xManagement.deactivate();xhsManagement.deactivate();projectContext.deactivate();
     view=target;
     douyinDockConnection=target===douyinPlatform?connection:'';
     if(!imwVideo||target!=='l-unify')showMedia('');
     else if(mediaView&&mediaView!=='monitor')showMedia('');
     renderView();renderPlatforms();
     if(target===douyinPlatform)openAhoyBoard.showDouyin(connection);
     if(target==='l-unify-home')OAStudio.openHome($('wbMusicHome'),lunifyCall,lunifyNavigation);
     if(target==='l-unify-songs')OAStudio.openSongs($('wbMusicSongs'),lunifyCall,lunifyNavigation,musicProject);
     if(target==='l-unify'){
       openLunifyStudio(musicSelection,musicFeature);
       if(imwVideo)enableIMW(shot,imwBinding||(imwSongKey(musicSelection)&&musicSelection.project===shot?.scope?.project_id?
         {scope:shot.scope,selection:musicSelection}:null));
       else if(foldedScope&&musicSelection?.project===foldedScope.project_id){
         const intent=imwIntent,epoch=navigationEpoch;
         const current=()=>view==='l-unify'&&!imwOn&&intent===imwIntent&&epoch===navigationEpoch;
         imwLastClosed={audio:imwAudioContext(musicSelection),scope:foldedScope};
         void lunifyCall({action:'mv_binding',project:foldedScope.project_id,work_id:foldedScope.work_id}).then(binding=>
           globalThis.OAIMWVideo?.restoreFolded?.(foldedScope,musicSelection,binding,current)
         ).catch(problem=>{if(current())notice(problem.message,true);});
       }
     }
     if(target==='models'&&!activeModel&&(focus||modelGroup||previousModel)){
       const tile=modelTiles.get(previousModel)||[...modelTiles.values()].find(card=>card.dataset.modelGroup===modelGroup);
       restoreModelFocus(tile||$('wbModelsTitle'));
     }else if(target!=='models')modelDetailTrigger=null;
     if(focus&&target!=='models')$({about:'homeTitle','audio-workspace':'wbAudioWorkTitle',published:'wbPublishedTitle',openahoy:'wbOpenAhoyTitle',profile:'wbProfileTitle',douyin:'wbDouyinTitle',
       'l-unify-home':'wbMusicHomeTitle','l-unify-songs':'wbMusicSongsTitle','l-unify':'wbMusicTitle'}[target])?.focus();
     if(focus&&douyinReturn)openAhoyBoard.focusAccount(douyinPlatform,douyinReturn.connection);
     return;
   }
   if(view==='platform'&&activePlatform===target&&!(wasAccountWorkspace&&connection!==platformConnection)
      &&!(target===xPlatform&&xPageFor(page,connection)!==xPage))return;
   view='platform';
   if(user){
     if(accountRoutes.has(target))
       updateAccountURL(target,connection,page,{push:target===wechatPlatform||target===xPlatform||!wasAccountWorkspace||activePlatform!==target});
     else updateWorkspaceURL(target);
   }
   await selectPlatform(target,{focus,user,connection,page});
 }
 function resetWechatFade(){
   wechatSwitchIntent++;
   wechatFade?.cancel();wechatFade=null;
   wechatMain.inert=false;wechatMain.removeAttribute('data-transition');
 }
 async function switchWechatWorkspace(connection,page,{user,focus}){
   const intent=++wechatSwitchIntent;
   wechatFade?.cancel();wechatFade=null;
   wechatMain.removeAttribute('data-transition');
   const changing=wechatConnection!==connection||wechatAccountPage(connection,page)!==wechatPage;
   const canAnimate=!reduceWechatMotion.matches&&typeof wechatMain.animate==='function';
   const stillCurrent=()=>intent===wechatSwitchIntent&&isWechat()&&!closed;
   let selection;
   if(changing){
     if(user){explicitNavigation=true;updateAccountURL(wechatPlatform,connection,page,{push:true});}
     selection=selectPlatform(wechatPlatform,{connection,page,user,focus});
   }else if(focus)$('wechatAllAccountsBack').focus({preventScroll:true});
   if(changing&&canAnimate){
     wechatMain.dataset.transition='in';
     wechatFade=wechatMain.animate([{opacity:0.72},{opacity:1}],{duration:155,easing:'ease-out'});
     void wechatFade.finished.then(()=>{
       if(stillCurrent()){wechatFade=null;wechatMain.removeAttribute('data-transition');}
     },()=>{});
   }
   await selection;
   return stillCurrent()&&(connection?scopedWechat()?.connection_id===connection:!wechatConnection);
 }
 reduceWechatMotion.addEventListener('change',()=>{
   if(reduceWechatMotion.matches&&wechatFade?.playState==='running')wechatFade.finish();
 });
 async function returnToBoard(){
   const launch=launchFromURL();
   const origin=boardEntry?.platform===activePlatform?boardEntry:{platform:activePlatform,connection:launch.connection};
   boardEntry=null;
   await openView('openahoy',{user:true,focus:true});
   if(view==='openahoy')openAhoyBoard.focusAccount(origin.platform,origin.connection);
 }
 $('wechatBack').onclick=$('xPlatformBack').onclick=returnToBoard;
 guide=OAWorkflowGuide({
   status(){
     const row=accountRead&&view==='platform'&&(isWechat()?scopedWechat():current());
     return {work:(view==='studio'||imwOn)?director.guideContext():null,platform:view==='platform'?activePlatform:'',
       account:row?{id:row.connection_id,label:name(row)||row.label||row.account_id||'',state:accountState(row)}:null};
   },
   async locate(target,step,currentRequest,scope,tab='text'){
     if(!ready||closed||(step===4&&!platform(target)))return false;
     await openView(target,{user:true});
     if(!currentRequest()||closed)return false;
     let control;
     if(step===4){
       if(view!=='platform'||activePlatform!==target)return false;
       accountsExpanded=true;syncAccountNavigation();revealSelectedAccount();
       control=accountList.querySelector('.is-selected .account-select')||platformButton();
     }else{
       if((view!=='studio'&&!imwOn)||mediaView!==studioRoutes.get(target).section)return false;
       if(step===2){
         const work=director.guideContext();
         if(work&&work.project===scope?.project&&work.work===scope.work){
           if(work.shot)control=$('directorTabs').querySelector(`[data-tab="${tab}"]`);
           else if(work.shots)control=$('directorSceneSelect');
           else if(!$('directorNewShot').disabled)control=$('directorNewShot');
           else control=$('directorNewScene');
         }else control=$('directorWork');
       }else{
         control=$(['directorChatWork','dmGoCanvas'][step])||
           assetKinds.querySelector('[data-asset-kind=characters]');
       }
       if(control?.disabled){
         if(step===0){$('directorMore').open=true;control=$('directorMore').querySelector('summary');}
         else control=$('directorTitle');
       }
     }
     if(!control?.getClientRects().length&&step===2)control=$('directorTitle');
     if(!control?.getClientRects().length)return false;
     control.focus();
     return true;
   }
 });
 $('openHome').onclick=()=>openView(homeView,{user:true,focus:true});
 studioParent.onclick=()=>{
   if(mediaView){studioExpanded=!studioExpanded;paintStudioNavigation();return;}
   void openView('media',{user:true,focus:true});
 };
 for(const button of studioEntries.querySelectorAll('[data-studio-page]'))
   button.onclick=()=>enterStudio(button.dataset.studioPage,{user:true,focus:true});
 $('refresh').addEventListener('click',async()=>{
   if(isXWorkspace()&&!platformConnection){xOverviewScope=null;return refresh().then(syncXOverview);}
   if(!isWechat())return refresh();
   const fresh=await refreshWechatWorkspace();
   if(fresh&&isWechat()&&!wechatConnection&&openAhoyBoard.readState(wechatPlatform)!=='FAILED')
     wechatOverview.target(rows.filter(item=>item.platform_id===wechatPlatform),true);
 });
 $('showAdd').addEventListener('click',secure);
 addWechatAccount.type='button';
 addWechatAccount.className='oa-wechat-add-account';
 const addWechatIcon=document.createElement('span'),addWechatLabel=document.createElement('span');
 addWechatIcon.textContent='＋';addWechatIcon.setAttribute('aria-hidden','true');
 OAUI.set(addWechatLabel,'添加公众号');addWechatAccount.append(addWechatIcon,addWechatLabel);
 OAUI.attr(addWechatAccount,'aria-label','添加公众号');OAUI.attr(addWechatAccount,'title','添加公众号');
 addWechatAccount.addEventListener('click',secure);
 $('accountCreate').addEventListener('click',async()=>{
   const row=current(),original=selected,editor=row&&editors.get(row.platform_id);if(!editor||!platform(row.platform_id)?.settings_supported)return;
   revealAccountConfiguration(row);
   const epoch=++navigationEpoch;
   const isCurrent=()=>!closed&&selected===original&&activePlatform===row.platform_id&&navigationEpoch===epoch&&
     current()?.binding_revision===row.binding_revision&&current()?.account_id===row.account_id;
   const ok=await editor.openCreator(row.connection_id,name(row),isCurrent);
   if(ok&&isCurrent()){editor.showCreator();if(!isWechat())$('settingsPanel').scrollIntoView({block:'start'});}
 });
 $('accountBackend').addEventListener('click',async()=>{
   const row=current(),editor=row&&editors.get(row.platform_id);if(!ready||backendOpening||!editor?.openBackend)return;
   backendOpening=true;buttons();
   try{await editor.openBackend();notice('宿主已受理打开公众号后台；请核对浏览器当前账号，登录过期需在微信官方页面扫码。');}
   catch(error){notice(error.message==='HOST_OPEN_LINK_UNAVAILABLE'?'当前宿主未提供打开外链的能力，未打开公众号后台。':'宿主未能打开公众号后台，请稍后重试。',true);}
   finally{backendOpening=false;buttons();}
 });
 $('accountImport').addEventListener('click',()=>{$('accountCreate').click();});
 $('accountRules').addEventListener('click',async()=>{
   const row=current(),original=selected,editor=row&&editors.get(row.platform_id);if(!editor||!platform(row.platform_id)?.settings_supported)return;
   revealAccountConfiguration(row);
   const intent=++navigationEpoch;
   const isCurrent=()=>!closed&&selected===original&&navigationEpoch===intent&&
     current()?.binding_revision===row.binding_revision&&current()?.account_id===row.account_id;
   const ok=await editor.selectScope(row.connection_id,{isCurrent});if(!isCurrent())return;
   if(ok===false){notice('规则正在处理或结果待确认，请在原规则范围接续。',true);return;}
   if(activePlatform===row.platform_id&&showSettings(row.platform_id)){
     editor.showRules();if(!isWechat())$('settingsPanel').scrollIntoView({block:'start'});
   }
 });
 addEventListener('pagehide',event=>{if(!event.persisted)dispose();});buttons();
 rpc('ui/initialize',{appInfo:{name:'openahoy-management',version:'3.0.0'},protocolVersion:'2026-01-26',appCapabilities:{availableDisplayModes:['inline','fullscreen']}})
 .then(async host=>{if(closed||host?.protocolVersion!=='2026-01-26'||!host.hostCapabilities?.serverTools)throw new Error('NO_SERVER_TOOLS');
   hostCapabilities=host.hostCapabilities;ready=true;OAWorkspaceTheme.host(host.hostContext);projectContext.setReady(true,!!hostCapabilities.message?.text);bridge.postMessage({jsonrpc:'2.0',method:'ui/notifications/initialized'},'*');
   const launch=addressLaunch.target?addressLaunch:hostLaunch;
   void openView(launch?.target||homeView,launch||{});
   productProfile.start();
   buttons();await refresh();
   // Optional host checks run after the first paint.
   requestAnimationFrame(()=>requestAnimationFrame(()=>{
     if(closed||!ready)return;
     syncIntro();
   }));
 }).catch(()=>{ready=false;buttons();notice('当前宿主管理工具桥不可用，未进行任何账号操作。',true);workbench.failed();});
})();

'''


def resource():
    from .own_settings_ui import LOGO, STYLE
    from .own_branding import jiusera_header_style
    from .platform_capability_ui import HTML as capability_html, SCRIPT as capability_script, STYLE as capability_style
    from .own_management_ui import HOME_STYLE, STYLE as management_style, native_page_body
    from .product_profile_ui import SCRIPT as profile_script, STYLE as profile_style
    from .management_workspace_ui import NATIVE_FINISH_STYLE, PLATFORM_ACCOUNT_NAV_STYLE
    from .select_inset import STYLE as select_style
    from .button_feedback import STYLE as pressure_style, SCRIPT as pressure_script
    from .management_interactions import STYLE as interaction_style, SCRIPT as interaction_script
    from .workflow_guide_ui import STYLE as guide_style, SCRIPT as guide_script
    from .workbench_ui import STYLE as workbench_style, SCRIPT as workbench_script, relief_style, trend_resource
    from .openahoy_board_ui import STYLE as openahoy_board_style, SCRIPT as openahoy_board_script
    from .douyin_video_desk_ui import STYLE as douyin_style, SCRIPT as douyin_script, platform_art_script
    from .studio_ui import resource as studio_resource
    from .writing_workflow_ui import SCRIPT as writing_rules_script
    from .own_wechat_management import settings_html, settings_script
    from .own_inline_binding_ui import SEAL_SCRIPT as credential_seal_script
    from .video_inline_ui import SCRIPT as video_script
    from .audio_workspace_ui import STYLE as audio_style, SCRIPT as audio_script
    from .wechat_analytics_ui import STYLE as stats_style, SCRIPT as stats_script
    from .wechat_account_home import STYLE as wechat_home_style, SCRIPT as wechat_home_script
    from .wechat_overview import STYLE as wechat_overview_style, SCRIPT as wechat_overview_script
    from .wechat_workspace_ui import STYLE as wechat_workspace_style
    from .wechat_setup_home import STYLE as wechat_setup_style
    from .wechat_setup_preview import STYLE as wechat_setup_preview_style
    from .wechat_article_page import STYLE as wechat_articles_style, SCRIPT as wechat_articles_script
    from .wechat_content_ui import STYLE as wechat_content_style
    from .wechat_account_desk import STYLE as wechat_desk_style, SCRIPT as wechat_desk_script
    from .wechat_operator_ui import STYLE as wechat_operator_style, SCRIPT as wechat_operator_script
    from .wechat_recovery_ui import STYLE as wechat_recovery_style, SCRIPT as wechat_recovery_script
    from .video_provider_ui import STYLE as provider_style, SCRIPT as provider_script
    from .openai_gif_ui import STYLE as gif_style
    from .video_workspace_ui import STYLE as video_style
    from .media_monitor_ui import STYLE as monitor_style, SCRIPT as monitor_script
    from .video_director_canvas_ui import STYLE as canvas_style, SCRIPT as canvas_script
    from .video_director_ui import STYLE as director_style, SCRIPT as director_script
    from .video_vidmuse_ui import SCRIPT as vidmuse_script
    from .model_overview_layout import STYLE as model_layout_style, SCRIPT as model_layout_script
    from .card_motion import STYLE as card_motion_style, SCRIPT as card_motion_script
    from .video_director_monitor_ui import STYLE as review_style, SCRIPT as review_script
    review_style = review_style.replace('#videoDirectorDesk', ':is(#videoDirectorDesk,#wbMusic lus-studio[data-imw-video])')
    from .character_library_ui import STYLE as characters_style, SCRIPT as characters_script
    from .character_turntable_ui import SCRIPT as character_turntable_script
    from .asset_catalog_ui import STYLE as assets_style, SCRIPT as assets_script
    from .video_ark_management_ui import STYLE as ark_assets_style, SCRIPT as ark_assets_script
    from .model_overview_ui import image_source
    offline_disk = image_source('management/asset-disk-offline.webp')
    assets_style += f'\n:root{{--jiu-asset-offline-art:url("{offline_disk}");}}' + ark_assets_style
    from .source_library_ui import STYLE as sources_style, SCRIPT as sources_script
    from .video_frame_player import STYLE as frame_style, SCRIPT as frame_script
    from .x_relations_ui import STYLE as relations_style, SCRIPT as relations_script
    from .x_operations_ui import SCRIPT as x_operations_script
    from .x_collections_ui import SCRIPT as x_collections_script
    from .x_management_ui import HOME_HTML as x_home_html, HTML as x_html, SCRIPT as x_script
    from .xhs_management_ui import HTML as xhs_html, SCRIPT as xhs_script
    from .platform_branding import script as platform_branding_script
    from .result_surface_ui import STYLE as result_style, DIALOG_SCRIPT as result_script
    from .project_context_ui import HTML as project_html, SCRIPT as project_script, STYLE as project_style
    from .content_templates_ui import STYLE as template_style
    from .x_schedule_ui import STYLE as schedule_style, SCRIPT as schedule_script
    from .x_operating_ui import STYLE as operating_style, SCRIPT as operating_script
    html = ('<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Jiusera · Workspace</title><style>' + STYLE + management_style + project_style + template_style + schedule_style + operating_style + '</style>'
        + '<style>' + studio_resource('css') + font_style() + NATIVE_FINISH_STYLE + video_style + provider_style + audio_style + stats_style + gif_style + HOME_STYLE + frame_style + monitor_style + director_style + review_style + characters_style + canvas_style + interaction_style + wechat_workspace_style + wechat_overview_style + wechat_setup_style + wechat_setup_preview_style + wechat_articles_style + PLATFORM_ACCOUNT_NAV_STYLE + guide_style + workbench_style + profile_style + jiusera_header_style() + openahoy_board_style + douyin_style + assets_style + sources_style + trend_resource('css') + relief_style() + model_layout_style + card_motion_style + '</style>'
        + mark_chrome(native_page_body(LOGO, settings_html(templates=True) + x_html + xhs_html + project_html, x_home_html=x_home_html, capability_html=capability_html))
        + '<style>' + wechat_desk_style + relations_style + wechat_content_style + wechat_operator_style + wechat_home_style + wechat_recovery_style + pressure_style + result_style + '</style>'
        + '<style id="jiusera-select-style">' + capability_style + select_style + '</style>'
        + '<script>' + pressure_script + WORKSPACE_THEME + locale_script() + platform_branding_script() + wechat_recovery_script + settings_script(compact=True) + credential_seal_script + wechat_articles_script + wechat_home_script + wechat_overview_script + wechat_operator_script + wechat_desk_script + video_script + frame_script + provider_script + vidmuse_script + audio_script + stats_script + monitor_script + canvas_script + review_script + director_script + character_turntable_script + characters_script + assets_script + ark_assets_script + sources_script + relations_script + x_operations_script + x_collections_script + x_script + xhs_script + schedule_script + operating_script + project_script + interaction_script + guide_script + trend_resource('js') + workbench_script + platform_art_script() + douyin_script + openahoy_board_script + writing_rules_script + card_motion_script + studio_resource('js') + model_layout_script + capability_script + profile_script + result_script + SCRIPT + '</script></body></html>')
    return {'contents': [{'uri': RESOURCE, 'mimeType': MIME, 'text': html,
        '_meta': {'ui': {'csp': {'connectDomains': [], 'resourceDomains': ['https://pbs.twimg.com', 'https://wx.qlogo.cn', 'https://thirdwx.qlogo.cn', 'https://mmbiz.qpic.cn', 'https://mmbiz.qlogo.cn', 'https://cdn1.suno.ai',
                                                                 'https://cdn2.suno.ai', 'https://suno-data-uploads.s3.amazonaws.com', 'https://acemusic.ai'], 'frameDomains': []}},
                  'openai/ui': {'availableDisplayModes': ['inline', 'fullscreen'], 'preferredDisplayMode': 'inline'}}}]}


class NativeManagement:
    def resource(self):
        return resource()

    def close(self):
        pass  # The native view owns no HTTP listener or account session.
