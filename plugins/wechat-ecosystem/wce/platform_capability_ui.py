"""Account capability view in the registered management resource."""
import json
from .platform_capability_check import inventory

HTML = '''
<section id="platformCapabilityCheck" aria-labelledby="capabilityTitle" hidden>
  <header class="wx-issue-heading"><h2 id="capabilityTitle" tabindex="-1"></h2>
    <button id="capabilityBack" type="button">返回平台总览</button></header>
  <div class="oa-cap-controls">
    <label>检测账号<select id="capabilityAccount"></select></label>
    <label>筛选能力<input id="capabilityFilter" type="search" placeholder="输入名称或能力类别"></label>
    <button id="capabilityAll" class="primary" type="button" disabled>检测全部</button>
  </div>
  <label id="capabilityXRead" hidden><input id="capabilityXOpt" type="checkbox">
    <span id="capabilityXCost"></span></label>
  <p class="help">检测全部会检查本号适用的操作。需要指定对象的读取请单项检测。</p>
  <p id="capabilityStatus" role="status" aria-live="polite"></p>
  <div id="capabilityGroups"></div>
  <dialog id="capabilityInputs" aria-labelledby="capabilityInputsTitle">
    <form id="capabilityInputsForm"><h3 id="capabilityInputsTitle"></h3>
      <p id="capabilityInputsNotice" hidden></p>
      <div id="capabilityInputFields"></div>
      <div class="actions"><button id="capabilityInputsCancel" type="button">取消</button>
      <button type="submit" class="primary">检测本项</button></div>
    </form>
  </dialog>
</section>
'''

STYLE = '''
#platformCapabilityCheck{min-width:0;display:grid;gap:12px}
#platformCapabilityCheck[hidden],#platformCapabilityCheck [hidden]{display:none}
#platformCapabilityCheck .wx-issue-heading{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px}
#platformCapabilityCheck h2,#platformCapabilityCheck p{margin:0}
#platformCapabilityCheck .oa-cap-controls{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr) auto;align-items:end;gap:8px}
#platformCapabilityCheck label{color:var(--ink);min-width:0;font-size:13px}
#platformCapabilityCheck label select,#platformCapabilityCheck input[type=search]{display:block;width:100%;min-width:0;box-sizing:border-box}
#platformCapabilityCheck #capabilityXRead:not([hidden]){display:flex;align-items:center;gap:7px}
#platformCapabilityCheck #capabilityStatus{font-size:13px;color:var(--muted)}
#capabilityGroups{display:grid;gap:10px}
#capabilityInputs{max-width:min(420px,90vw);border-radius:12px;border:1px solid var(--wb-line);
 background:var(--wb-float);color:var(--ink);padding:16px}
#capabilityInputs::backdrop{background:#0007}
#capabilityInputs form,#capabilityInputFields{display:grid;gap:9px}
#capabilityInputFields label{display:grid;gap:5px}
#capabilityGroups details{border:1px solid color-mix(in srgb,var(--ink) 17%,transparent);border-radius:10px;background:var(--surface,transparent);min-width:0}
#capabilityGroups summary{cursor:pointer;padding:9px 12px;font-size:14px;font-weight:640}
#capabilityGroups .oa-cap-rows{margin:0;padding:0 10px 4px;list-style:none}
#capabilityGroups .oa-cap-row{display:grid;grid-template-columns:minmax(120px,1fr) minmax(160px,1.15fr) auto;gap:5px 12px;
  align-items:center;border-block-start:1px solid color-mix(in srgb,var(--ink) 13%,transparent);padding:8px 2px;min-width:0}
#capabilityGroups .oa-cap-label{font-size:13px;font-weight:610;overflow-wrap:anywhere}
#capabilityGroups .oa-cap-evidence{display:grid;gap:3px;font-size:12px;overflow-wrap:anywhere;color:var(--muted);min-width:0}
#capabilityGroups .oa-cap-light{font-weight:650;color:var(--ink);display:flex;align-items:center;gap:6px}
#capabilityGroups .oa-cap-light::before{content:'';inline-size:8px;block-size:8px;border-radius:50%;background:#9a762e;flex:none}
#capabilityGroups [data-state=AUTHORIZED] .oa-cap-light::before,#capabilityGroups [data-state=PASS] .oa-cap-light::before{background:#2d9963}
#capabilityGroups [data-state=FAILED] .oa-cap-light::before{background:#c94d4d}
#capabilityGroups [data-state=NOT_APPLICABLE] .oa-cap-light::before{background:var(--muted)}
#capabilityGroups .oa-cap-row button{min-block-size:36px}
@media(max-width:610px){
 #platformCapabilityCheck{padding-inline-end:14px}
 #platformCapabilityCheck .oa-cap-controls{grid-template-columns:minmax(0,1fr) auto}
 #platformCapabilityCheck .oa-cap-controls label:nth-child(2){grid-column:1/-1;grid-row:2}
 #capabilityGroups .oa-cap-row{grid-template-columns:minmax(0,1fr) auto}
 #capabilityGroups .oa-cap-evidence{grid-column:1;grid-row:2}
 #capabilityGroups .oa-cap-row button{grid-column:2;grid-row:1/3;min-block-size:42px}
}
@media(forced-colors:active){#capabilityGroups .oa-cap-light::before{border:1px solid CanvasText}}
'''

SCRIPT = r"""
function OAPlatformCapabilityCheck({tool,ui,select,back,accountName}){
 const registry=__CAPABILITY_CATALOG__;
 const $=id=>document.getElementById(id), root=$('platformCapabilityCheck'), groups=$('capabilityGroups');
 const all=$('capabilityAll'),picker=$('capabilityAccount'),filter=$('capabilityFilter'),opt=$('capabilityXOpt');
 const labels={PENDING:'待核',CHECKING:'检测中',FAILED:'明确不通',AUTHORIZED:'已授权',SCOPED:'具所需 OAuth 权限 · 待实测',PASS:'实测通过',LOCAL:'本机已读',SITE:'受管记录已读',NOT_APPLICABLE:'当前连接不适用'};
 const expected={
   HOST_TIMEOUT:'宿主等待超时，可稍后重新检测',
   WECHAT_READ_UNAVAILABLE:'当前读取服务不可用，可稍后重试',
   READ_UNAVAILABLE:'当前部署未返回这个入口',
   WORKSPACE_AUTH_REQUIRED:'工作区授权已失效',
   WORKSPACE_ACCESS_DENIED:'受管工作区拒绝该连接',
   WECHAT_AUTHORIZED_DRAFTS_NOT_GRANTED:'本号没有该动作需要的微信权限集',
   WECHAT_AUTHORIZED_DRAFTS_GRANT_UNAVAILABLE:'暂未读到本号的扫码授权资料',
   GRANT_CHANGED:'本号授权代际已变化，请刷新账号',
   RATE_LIMITED:'平台限流，稍后可再检测',
   X_HTTP_429:'X 限流，稍后可再检测',
   X_HTTP_403:'X 明确拒绝本次读取',
   X_HTTP_401:'X 明确拒绝本号当前令牌',
   X_READ_RATE_LIMITED:'X 限流，稍后可再检测',
   X_RATE_LIMITED:'X 限流，稍后可再检测',
   X_READ_QUOTA_EXCEEDED:'X 应用额度不足，可稍后再检测',
   X_READ_PERMISSION_DENIED:'X 明确拒绝本次读取',
   X_SPEND_PUBLICATION_ONLY:'本机费用设置仅允许发帖相关请求，未联网检测',
   X_OPERATIONS_SCOPE_REQUIRED:'本号缺少本动作的 OAuth 权限',
   X_REAUTHORIZATION_REQUIRED:'原授权不可用，需要重新授权',
   X_REFRESH_DUE:'已绑定，下次使用时自动续期',
   X_REFRESH_NOT_SENT:'续期请求未送达，可再次操作',
   X_REFRESH_RESULT_UNKNOWN:'续期结果待核，保留原账号与原任务',
   X_IDENTITY_CHANGED:'X 返回身份与所选账号不一致',
   X_APP_OWN_APPLICATION_REQUIRED:'该项需要当前账号绑定的自有开发者应用',
   X_APP_BEARER_REQUIRED:'该项需要当前应用的 Bearer 授权',
   X_KEYCHAIN_ACCESS_REQUIRED:'当前环境无法读取本应用凭据',
   X_HOME_BINDING_CHANGED:'账号绑定已变化，请刷新账号',
   INVALID_TOOL_ARGUMENTS:'宿主的当前检测契约有差异',
   OPERATOR_UNAVAILABLE:'服务端未提供该运营动作回执',
   CONNECTION_ENTRY_UNAVAILABLE:'本机账号连接不可用',
   BOOTSTRAP_PEER_UNAVAILABLE:'暂时无法确认本机连接对端',
 };
 const red=new Set(['WORKSPACE_AUTH_REQUIRED','WORKSPACE_ACCESS_DENIED','WECHAT_AUTHORIZED_DRAFTS_NOT_GRANTED',
   'X_READ_PERMISSION_DENIED','X_HTTP_403','X_HTTP_401','X_OPERATIONS_SCOPE_REQUIRED','X_IDENTITY_CHANGED','CONNECTION_ENTRY_UNAVAILABLE']);
 const callName={managed:'own.wechat.authorized_write',direct:'own.wechat.content',drafts:'own.wechat.authorized_drafts'};
 const dialog=$('capabilityInputs'),dialogFields=$('capabilityInputFields');
 let pendingRow=null;
 let platform='',cid='',identity='',account=null,catalog=[],epoch=0,busy=false,visible=false,attempted=0,proof=new Map(),nodes=new Map();
 const w=(state,detail,at)=>({state,detail,at});
 const wait=(detail)=>w('PENDING',detail);
 const rowIdentity=r=>JSON.stringify([r.platform_id,r.connection_id,r.account_id,r.binding_revision,r.component_grant?.generation,r.component_grant?.permissions,r.authorization?.state,r.authorization?.scopes,r.state]);
 const stamp=v=>Number.isFinite(v)&&v>0?v:null;
 function failure(code,detail){
   if(['WECHAT_REJECTED','REJECTED'].includes(code)&&Number.isSafeInteger(detail)){
     const forbidden=[48001,50001,48002].includes(detail);
     return w(forbidden?'FAILED':'PENDING',detail===45009?'微信接口额度用尽（45009）':'微信返回错误码 '+detail);
   }
   const safe=typeof code==='string'&&/^[A-Z0-9_]{1,96}$/.test(code)?code:'HOST_UNAVAILABLE';
   return w(red.has(safe)?'FAILED':'PENDING',ui.format(expected[safe]||'暂不可判定，请稍后按本号重试')+' · '+safe);
 }
 function element(tag,label){
   const n=document.createElement(tag);
   if(label)ui.set(n,label);
   return n;
 }
 function notApplicable(row,current){
   if(!current||platform==='x')return null;
   if(row.source==='direct'&&current.binding_provider==='WECHAT_THIRD_PARTY')
     return w('NOT_APPLICABLE','此号是扫码受管连接；直连能力须选择有直连的公众号');
   if(['managed','drafts','daily'].includes(row.source)&&!current.component_grant?.state&&
      current.binding_provider!=='WECHAT_THIRD_PARTY')
     return w('NOT_APPLICABLE','本号仅有直连；此项使用扫码受管连接');
   return null;
 }
 function paintRow(key){
   const node=nodes.get(key);if(!node)return;
   const {line,light,reason,timestamp,button}=node;
   const value=notApplicable(node.row,account)||proof.get(key)||wait(account?'尚未检测':'请选择账号');
   line.dataset.state=value.state;ui.set(light,labels[value.state]);
   ui.raw(reason,value.detail);
   timestamp.hidden=!value.at;
   if(value.at){
     const date=new Date(value.at*1000);
     timestamp.dateTime=date.toISOString();ui.raw(timestamp,date.toLocaleString(document.documentElement.lang));
   }
   button.disabled=busy||!account||value.state==='NOT_APPLICABLE';
 }
 function summarize(){
   const n={PASS:0,AUTHORIZED:0,FAILED:0,NOT_APPLICABLE:0,LOCAL:0,SITE:0};
   for(const row of catalog){
     const state=(notApplicable(row,account)||proof.get(row.key))?.state;
     if(state in n)n[state]++;
   }
   const count=Array.from(nodes.values()).filter(({line})=>!line.hidden).length;
   const pending=catalog.length-n.PASS-n.AUTHORIZED-n.FAILED-n.NOT_APPLICABLE-n.LOCAL-n.SITE;
   ui.set($('capabilityStatus'),'{0} 项产品操作 · 实测 {1} · 已授权 {2} · 明确不通 {3} · 待核 {4}',
     catalog.length,n.PASS,n.AUTHORIZED,n.FAILED,pending);
   if(n.LOCAL||n.SITE)$('capabilityStatus').append(document.createTextNode(
     ' · '+ui.format('本机或受管记录已读 {0} 项',[n.LOCAL+n.SITE])));
   if(n.NOT_APPLICABLE)$('capabilityStatus').append(document.createTextNode(' · '+ui.format('当前连接不适用 {0} 项',[n.NOT_APPLICABLE])));
   if(platform==='x'){
     const scopes=account?.authorization?.scopes||[];
     const max=account?catalog.filter(r=>r.batch&&r.scopes.every(s=>scopes.includes(s))&&
       (!r.application||account.own_application==='CONNECTED')).length:0;
     ui.set($('capabilityXCost'),'允许 X 只读检测。按当前授权最多 {0} 项可直接批量检查，X API 可能计费。',max);
     if(attempted)$('capabilityStatus').append(document.createTextNode(' · '+ui.format('本次尝试 X API 读取 {0} 项',[attempted])));
   }
   if(count!==catalog.length)$('capabilityStatus').append(document.createTextNode(' · '+ui.format('显示 {0} 项',[count])));
   all.disabled=busy||!account;
 }
 function applyFilter(){
   const q=filter.value.trim().toLowerCase();
   for(const {row,line} of nodes.values())line.hidden=!!q&&!(row.label+' '+row.group+' '+row.key).toLowerCase().includes(q);
   for(const group of groups.children){
     group.hidden=!Array.from(group.querySelectorAll('.oa-cap-row')).some(n=>!n.hidden);
     if(q&&!group.hidden)group.open=true;
   }
   summarize();
 }
 function rebuild(){
   catalog=registry[platform]||[];
   ui.set($('capabilityTitle'),platform==='x'?'X 能力检测':'公众号能力检测');
   groups.replaceChildren();nodes=new Map();
   const categories=new Map();
   for(const row of catalog){
     if(!categories.has(row.group))categories.set(row.group,[]);
     categories.get(row.group).push(row);
   }
   const order=group=>['扫码受管 · 草稿与发表','帖子与搜索','读者与标签','账号与发布'].indexOf(group);
   const rank=group=>order(group)<0?4:order(group);
   for(const [group,rows] of [...categories].sort(([a],[b])=>rank(a)-rank(b))){
     const detail=element('details'),heading=element('summary'),list=element('ul');
     list.className='oa-cap-rows';
     ui.set(heading,'{0}（{1}）',ui.format(group),rows.length);
     detail.open=groups.children.length===0;
     detail.append(heading,list);groups.append(detail);
     for(const row of rows){
       const line=element('li'),name=element('span'),side=element('div'),light=element('span');
       const reason=element('span'),timestamp=element('time'),button=element('button','检测');
       line.className='oa-cap-row';line.dataset.capability=row.key;
       name.className='oa-cap-label';ui.set(name,row.label);
       side.className='oa-cap-evidence';light.className='oa-cap-light';side.append(light,reason,timestamp);
       button.type='button';ui.attr(button,'aria-label','检测 {0}',ui.format(row.label));
       button.onclick=event=>{if(event.isTrusted)prepare(row);};
       line.append(name,side,button);list.append(line);nodes.set(row.key,{row,line,light,reason,timestamp,button});paintRow(row.key);
     }
   }
   applyFilter();
 }
 function sync(id,connection,rows,active){
   root.hidden=!active;
   if(!active){if(visible){epoch++;busy=false;proof.clear();dialog.close();}visible=false;return;}
   const selected=rows.find(r=>r.platform_id===id&&r.connection_id===connection&&r.state!=='DISCONNECTED')||null;
   const key=selected?rowIdentity(selected):'';
   const changed=!visible||id!==platform||key!==identity||connection!==cid;
   const platformChanged=platform!==id||!visible;
   visible=true;platform=id;cid=connection;identity=key;account=selected;
   if(changed){++epoch;busy=false;attempted=0;proof=new Map();opt.checked=false;dialog.close();}
   const options=rows.filter(r=>r.platform_id===id&&r.state!=='DISCONNECTED'&&r.connection_id!=='x-unavailable');
   const optionsKey=JSON.stringify(options.map(r=>[r.connection_id,accountName(r)]));
   if(picker.dataset.options!==optionsKey){
     picker.dataset.options=optionsKey;picker.replaceChildren(element('option','选择要检测的账号'));
     picker.firstElementChild.value='';
     for(const r of options){
       const o=element('option');o.value=r.connection_id;ui.raw(o,accountName(r)||r.connection_id);picker.append(o);
     }
   }
   picker.value=account?.connection_id||'';
   picker.disabled=!options.length;
   $('capabilityXRead').hidden=id!=='x';opt.disabled=busy||!account;
   if(platformChanged){filter.value='';rebuild();}
   else if(changed){for(const key of nodes.keys())paintRow(key);applyFilter();}
 }
 async function response(name,args){
   try{
     const result=await tool(name,args),data=result?.structuredContent;
     if(!data||result.isError)return {state:data?.error||'HOST_UNAVAILABLE'};
     return data;
   }catch(error){return {state:error.message||'HOST_UNAVAILABLE'};}
 }
 function xResult(row,current,received,requested){
   if(received.state!=='OBSERVED')return failure(received.state,received.error_code);
   if(received.connection_id!==current.connection_id||received.binding_revision!==current.binding_revision)
     return failure('X_HOME_BINDING_CHANGED');
   if(row.probe==='profile'&&requested&&received.profile_probe){
     const probe=received.profile_probe;
     return probe.state==='OBSERVED'?w('PASS','本次 X API 读回身份与本号相同',stamp(probe.at)):failure(probe.state);
   }
   const have=Array.isArray(received.scopes)?received.scopes:[];
   const missing=row.scopes.filter(scope=>!have.includes(scope));
   if(missing.length)return w('FAILED','本号 OAuth 缺少 '+missing.join('、'));
   const receipt=received.receipts?.[row.receipt];
   if(received.credentials_current&&receipt?.basis==='VERIFIED')
     return w('PASS','历史记录：同号同应用独立读回（显示原回执时间）',stamp(receipt.at));
   if(row.application)return wait('需同一开发者应用的应用级授权与能力回执；可单项核对');
   if(!received.credentials_current)return wait('本号已绑定，使用时自动续期，当前能力待核');
   if(row.scopes.length){
     const suffix=receipt?.basis==='ACK'?' · 原写入有 X 受理回执，结果未独立验证':'';
     const hint=row.probe?' · 可勾选只读后检测本项':'';
     return w('SCOPED','本号 OAuth 已授 '+row.scopes.join('、')+suffix+hint,receipt?.basis==='ACK'?stamp(receipt.at):null);
   }
   if(row.key==='x.connections.list'||row.key==='ui:CAPABILITY_EVIDENCE')
     return w('LOCAL','已读回当前本机连接及绑定版本');
   return wait('需原任务、应用凭据或人机操作；本次没有触发该动作');
 }
 function wxResult(row,current,caps,result){
   const inactive=notApplicable(row,current);if(inactive)return inactive;
   const hasManaged=current.component_grant?.state==='ACTIVE';
   if(['managed','drafts','daily'].includes(row.source)&&!hasManaged)
     return current.component_grant?.state?failure('WECHAT_AUTHORIZED_DRAFTS_GRANT_UNAVAILABLE'):
       wait('本号无可核的扫码授权，保留直连结果');
   if(result){
     if(result.connection_id&&result.connection_id!==current.connection_id)return failure('GRANT_CHANGED');
     if(['managed','drafts'].includes(row.source)&&result.state==='OBSERVED'&&result.grant_generation!==current.component_grant.generation)
       return failure('GRANT_CHANGED');
     if(result.state==='OBSERVED'){
       if(row.basis==='local_switch')return w('LOCAL','本机开关已读：'+(result.enabled===true?'已开启':'已关闭'));
       if(row.basis==='audience'){
         return result.audience_availability==='AVAILABLE'
           ?w('AUTHORIZED','受管站确认当前受众可选；本机偏好已读')
           :wait('受众资格待核（本机偏好已读）'+(result.audience_availability==='INVALID'?'；请核对当前选择':''));
       }
       if(row.basis==='site_policy')return w('SITE','受管站的回复规则已读');
       if(row.basis==='site_ledger')return w('SITE','原任务在受管站的记录已读；是否已完成见原任务回执');
       const quantity=result.total??result.total_count;
       const observation=row.probe==='capabilities'?'受管服务已读回同一授权代际':
         row.probe==='operator_capabilities'?'受管服务已读回同一授权代际的运营权限':
         row.confirmation?'微信已返回本号回调网络诊断记录':
         (row.source==='direct'?'同号直连接口返回有效结果':'受管连接返回本项有效结果')+
           (Number.isSafeInteger(quantity)?'（'+quantity+'）':'');
       const ownSite=row.probe==='capabilities'||row.probe==='operator_capabilities';
       return w(ownSite?'SITE':'PASS',observation,stamp(result.fetched_at));
     }
     return failure(result.state,result.error_code??result.errcode);
   }
   if(row.source==='local'||row.source==='direct')return wait('需要本机原对象或独立接口回执，本次没有提交业务操作');
   if(!caps||caps.state!=='OBSERVED')return caps?failure(caps.state,caps.error_code):wait('暂未读取本站授权能力');
   if(caps.connection_id!==current.connection_id||caps.grant_generation!==current.component_grant.generation)
     return failure('GRANT_CHANGED');
   if(row.permissions?.length&&Array.isArray(current.component_grant.permissions)&&
       !row.permissions.some(v=>current.component_grant.permissions.includes(v)))
     return w('FAILED','本号扫码未授此分支需要的权限集 '+row.permissions.join(' / '));
   const entry=caps[row.area]?.[row.cap];
   if(entry?.permission===false)return w('FAILED','本站已明确返回本号缺少所需权限');
   if(entry?.permission===true&&(entry?.[row.access]===false||entry?.enabled===false&&entry?.[row.access]!==true))return w('FAILED','权限已授，本站当前策略未启用此动作');
   if(entry?.permission===true&&(entry?.enabled===true||entry?.[row.access]===true))
     return w('AUTHORIZED','本站已核对本号权限与启用状态；实际对象仍由对应业务入口核验');
   return wait(row.probe?'能力回执未提供此动作；可单项读取验证':'本号能力回执缺少此动作、版本或单项必要字段');
 }
 function prepare(row){
   if(busy||!account||notApplicable(row,account))return;
   const reading=row.probe&&(platform!=='x'||opt.checked);
   if(!reading||(!row.fields?.length&&!row.confirmation)){void check([row]);return;}
   pendingRow=row;dialogFields.replaceChildren();ui.set($('capabilityInputsTitle'),row.label);
   $('capabilityInputsNotice').hidden=!row.confirmation;
   ui.set($('capabilityInputsNotice'),row.confirmation||'');
   for(const [key,label,kind,choices] of row.fields||[]){
     const field=element('label',label),input=element(['enum','boolean'].includes(kind)?'select':'input');
     input.name=key;input.required=true;
     if(kind==='integer'){input.type='number';input.min=0;input.step=1;}
     if(kind==='enum'||kind==='boolean'){
       const values=kind==='boolean'?{'true':'测试数据','false':'正式数据'}:choices;
       input.append(element('option'));input.lastElementChild.value='';
       for(const [value,title] of Object.entries(values)){const option=element('option',title);option.value=value;input.append(option);}
     }
     field.append(input);dialogFields.append(field);
   }
   dialog.showModal();
 }
 $('capabilityInputsCancel').onclick=()=>dialog.close();
 $('capabilityInputsForm').onsubmit=event=>{
   event.preventDefault();
   const row=pendingRow;if(!event.isTrusted||!row||!event.currentTarget.reportValidity())return;
   const data=new FormData(event.currentTarget),args={};
   for(const [key,,kind] of row.fields||[]){
     const raw=String(data.get(key)||'').trim();if(!raw)return;
     args[key]=kind==='integer'?Number(raw):kind==='array'?raw.split(',').map(x=>x.trim()):
       kind==='integers'?raw.split(',').map(x=>Number(x.trim())):kind==='boolean'?raw==='true':raw;
   }
   dialog.close();void check([row],{args});
 };
 async function check(rows,{batch=false,args={}}={}){
   if(!visible||busy||!account||!rows.length)return;
   const current=account,tag=++epoch,at=Date.now()/1000,previous=new Map(proof);
   const live=()=>visible&&tag===epoch&&account&&rowIdentity(account)===rowIdentity(current);
   const remote=platform==='x'&&opt.checked;
   const limited=remote&&rows.some(r=>r.probe==='profile');
   busy=true;attempted=0;opt.disabled=true;
   for(const row of rows)proof.set(row.key,w('CHECKING','正在读取本号依据',at));
   for(const key of nodes.keys())paintRow(key);summarize();
   try{
     if(platform==='x'){
       const result=await response('x.ui.action',{operation:'CAPABILITY_EVIDENCE',arguments:{
         connection_id:current.connection_id,binding_revision:current.binding_revision,...(limited?{verify_profile:true}:{}),
         ...(remote&&rows.some(r=>r.application&&(!batch||r.batch))?{check_application:true}:{})}});
       if(!live())return;
       if(result.profile_probe?.dispatched===true)attempted++;
       for(const row of rows){
         let item=xResult(row,current,result,limited);
         const app=result.application_probe?.state;
         if(remote&&row.probe&&result.network_policy==='PUBLICATION_ONLY'){
           if(item.state!=='PASS')item=failure('X_SPEND_PUBLICATION_ONLY');
         }else if(remote&&row.probe&&row.probe!=='profile'&&(!batch||row.batch)&&item.state!=='FAILED'&&
             result.state==='OBSERVED'&&(row.application?app==='CONFIGURED_UNVERIFIED':result.credentials_current)){
           const operation=row.probe==='posts_list'?'CAPABILITY_POSTS':'CAPABILITY_READ';
           const target=operation==='CAPABILITY_POSTS'?{connection_id:current.connection_id}:
             {read:{connection_id:current.connection_id,operation:row.action,...row.defaults,...args}};
           attempted++;
           const observed=await response('x.ui.action',{operation,arguments:{binding_revision:current.binding_revision,...target}});
           if(!live())return;
           const match=observed.connection_id===current.connection_id&&
             (operation==='CAPABILITY_POSTS'||observed.operation===row.action);
           const valid=match&&['OBSERVED','VERIFIED','COMPLETE','MORE'].includes(observed.state);
           item=valid?w('PASS','本项 X API 独立读取成功'+(row.application?'（本应用 Bearer）':'（本号 OAuth）')):
             observed.state==='PARTIAL'?wait(observed.sample_scope==='BOUNDED_SAMPLE'&&!observed.items?.length?
               '流已连接，本次没有读到帖子样本':'X 本次只返回部分资料，尚不足以证明本项') :
             failure(observed.error||observed.diagnostics?.[0]||(observed.state!=='OBSERVED'?observed.state:'X_READ_RESOURCE_MISMATCH'));
         }
         else if(remote&&row.application&&app&&app!=='CONFIGURED_UNVERIFIED')item=failure(app);
         if(batch&&!remote&&item.state==='SCOPED'&&previous.get(row.key)?.state==='PASS')
           item=previous.get(row.key);
         proof.set(row.key,{...item,at:item.at||at});paintRow(row.key);
       }
     }else{
       const managed=current.component_grant?.state==='ACTIVE';
       const direct=current.binding_provider!=='WECHAT_THIRD_PARTY';
       const replies=new Map();
       const call=async(source,action,fields={})=>{
         const key=JSON.stringify([source,action,fields]);
         if(!replies.has(key))replies.set(key,await response(callName[source],{connection_id:current.connection_id,action,...fields}));
         return replies.get(key);
       };
       const selfSufficient=r=>r.confirmation||['local_switch','audience'].includes(r.basis);
       const scoped=rows.some(r=>['managed','drafts','daily'].includes(r.source)&&!selfSufficient(r));
       const caps=managed&&scoped?await call('managed','capabilities'):null;
       if(!live())return;
       // A stale or rejected managed grant blocks further queries on that grant.
       const validManaged=managed&&caps?.state==='OBSERVED'&&caps.connection_id===current.connection_id&&caps.grant_generation===current.component_grant.generation;
       for(const row of rows){
         const mayProbe=row.source==='direct'?direct:(row.probe==='capabilities'||selfSufficient(row))?managed:validManaged;
         let value=null;
         const entry=caps?.[row.area]?.[row.cap];
         if(row.probe&&mayProbe&&(!batch||row.batch)&&entry?.permission!==false){
           if(row.probe==='operator_capabilities'){
             if(caps.operator_actions)value=caps;
           }else value=await call(row.source,row.probe,{...row.defaults,...args});
         }
         if(!live())return;
         const item=wxResult(row,current,caps,value);proof.set(row.key,{...item,at:item.at||at});paintRow(row.key);
       }
     }
   }finally{
     if(live()){busy=false;opt.disabled=false;for(const key of nodes.keys())paintRow(key);summarize();}
   }
 }
 picker.onchange=()=>void select(platform,picker.value);
 all.onclick=event=>{if(event.isTrusted)void check(catalog,{batch:true});};
 filter.oninput=applyFilter;
 $('capabilityBack').onclick=()=>back(platform);
 return {sync,focus:()=>$('capabilityTitle').focus({preventScroll:true})};
}
""".replace('__CAPABILITY_CATALOG__',json.dumps(inventory(),ensure_ascii=False).replace('<','\\u003c'))
