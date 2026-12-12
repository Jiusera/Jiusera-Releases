"""Explicit native publishing through the same host-gated X tools."""
from .openahoy_action_ui import icon as action_icon

HTML = '''
<style>
#xNativePublish{margin-block:10px;overflow-wrap:anywhere}
#xNativePublish summary{cursor:pointer;font-weight:600}
#xNativePublish label{min-width:0}
#xNativePublish input:not([type=checkbox]),#xNativePublish textarea{display:block;width:100%;box-sizing:border-box}
#xNativePublish .actions{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
</style>
<details id="xNativePublish" class="oa-x-production" hidden>
 <summary>从原稿发帖</summary>
 <p id="xNativePublishAccount" class="help"></p>
 <p class="help">沿用原任务。先查本机回执；只有已有明确媒体编号或已确认的上传进度可以继续。</p>
 <div class="oa-x-app-fields">
  <label>原发帖编号<input id="xNativePostId" maxlength="128" placeholder="原 post_attempt_id"></label>
  <label>原媒体编号<input id="xNativeMediaIds" maxlength="520" placeholder="可空，多张以逗号分隔"></label>
  <label id="xNativeKnownPostRow" hidden>已在 X 找到的帖子 ID 或链接<input id="xNativeKnownPost" maxlength="160" autocomplete="off"></label>
 </div>
 <label>原稿正文<textarea id="xNativeText" rows="4" maxlength="25000"></textarea></label>
 <label>当前上传位置<select id="xNativeMediaSlot"></select></label>
 <label>要上传的原素材本机绝对路径<input id="xNativePath" maxlength="4096" placeholder="仅在单个原媒体尚未上传时填写"></label>
 <label><input id="xNativeAI" type="checkbox">随帖披露 AI 生成的媒体</label>
 <p class="help" id="xNativePrice"></p>
 <label><input id="xNativeConfirm" type="checkbox">已核对当前账号、原稿和素材，确认此原请求尚未提交给 X。</label>
 <div class="actions oa-peer-actions">
  <button id="xNativeCheck" type="button">'''+action_icon('info')+'''查询原请求</button>
  <button id="xNativePoll" type="button" hidden>'''+action_icon('receipt')+'''查看原媒体回执</button>
  <button id="xNativeUpload" type="button">'''+action_icon('image')+'''准备原素材</button>
  <button id="xNativeSend" type="button" class="primary">'''+action_icon('post')+'''发这条 X 帖</button>
  <button id="xNativeReadback" type="button">'''+action_icon('link')+'''核对原帖链接</button>
 </div>
 <p class="help" id="xNativeKnownPostHelp" hidden>使用原发布账号只读核对一次。X 可能收取读取费用。</p>
 <p id="xNativePublishStatus" class="notice" role="status"></p>
 <button id="xNativeRecoveryAuthorize" type="button" hidden
  title="完成授权后可能产生一次身份读取费用">'''+action_icon('swap')+'''恢复原单授权</button>
 <a id="xNativePostLink" href="#" hidden>打开已核对的原帖</a>
</details>'''

SCRIPT = r'''
function OAXNativePublish(tool,current,openLink,ui,recoverOriginal){
 const $=id=>document.getElementById(id);
 const root=$('xNativePublish'),post=$('xNativePostId'),media=$('xNativeMediaIds'),text=$('xNativeText'),path=$('xNativePath');
 const slot=$('xNativeMediaSlot'),ai=$('xNativeAI'),knownPost=$('xNativeKnownPost');
 const postedId=()=>{
  const value=knownPost.value.trim();
  return /^[0-9]{1,19}$/.test(value)?value:
   /^https:\/\/x\.com\/(?:[A-Za-z0-9_]+|i\/web)\/status\/([0-9]{1,19})(?:[?#][^\s]*)?$/.exec(value)?.[1];
 };
 const confirm=$('xNativeConfirm'),check=$('xNativeCheck'),upload=$('xNativeUpload'),send=$('xNativeSend');
 const poll=$('xNativePoll'),read=$('xNativeReadback'),status=$('xNativePublishStatus'),link=$('xNativePostLink');
 const reauthorize=$('xNativeRecoveryAuthorize');
 const key=v=>/^[A-Za-z0-9_-]{1,128}$/.test(v);
 const hostDenied=new Set(['UI_TOOL_UNAVAILABLE','TOOL_NOT_FOUND','TOOL_NOT_ALLOWED','MCP_TOOL_UNAVAILABLE',
   'MCP_TOOL_DENIED','PERMISSION_DENIED','TOOL_DISABLED']);
 const watched=['x.media.upload','x.posts.create','x.posts.readback','x.attempt.status'];
 let scope='',busy=false,epoch=0,postState='',mediaStates=[],mediaDiagnostics=[],staged=new Map(),originalAuth=null;
 const currentKey=()=>{const row=current();return row?.platform_id==='x'&&row.state==='BOUND_IDLE'&&row.binding_revision?
   row.connection_id+':'+row.binding_revision:'';};
 const storage=()=>scope?'jiusera-x-native-post:'+scope:'';
 const boundOwner=()=>{
  const original=post.value.trim(),currentId=current()?.connection_id;
  try{
   for(let i=0;i<localStorage.length;i++){
    const entry=localStorage.key(i);
    if(!entry?.startsWith('Jiusera.x-production.original.'))continue;
    if(localStorage.getItem(entry)+'-post'===original&&entry.split('.').at(-1)!==currentId)return false;
   }
  }catch(_){}
  return true;
 };
 function mediaSlots(){
  const values=ids(),key=values.join(',');
  if(slot.dataset.ids===key)return;
  const previous=slot.value;
  slot.dataset.ids=key;slot.replaceChildren(...values.map((id,index)=>new Option((index+1)+' · '+id,String(index))));
  if([...slot.options].some(opt=>opt.value===previous))slot.value=previous;
 }
 const mediaPhase=v=>v.state==='RESULT_UNKNOWN'&&v.phase==='FINALIZE_UNKNOWN'?'FINALIZE_UNKNOWN':
   v.state==='RESULT_UNKNOWN'&&v.phase==='APPEND_UNKNOWN'?'APPEND_UNKNOWN':
   v.state==='RESULT_UNKNOWN'?'NO_MEDIA_ID':v.state;

 const ids=()=>media.value.trim()?media.value.split(/[,，]/).map(v=>v.trim()):[];
 const valid=()=>key(post.value.trim())&&ids().length<=4&&ids().every(key)&&new Set(ids()).size===ids().length;
 function controls(){
  root.hidden=!scope;const good=!!scope&&!busy&&valid()&&boundOwner();
  mediaSlots();
  if(scope&&valid()&&!boundOwner())status.textContent='原制作任务属于其他账号，请切回原号。';
  for(const input of [post,media,text,path,slot,confirm,ai,knownPost])input.disabled=busy;
  const showKnown=['SUCCEEDED','RESULT_UNKNOWN'].includes(postState);
  $('xNativeKnownPostRow').hidden=$('xNativeKnownPostHelp').hidden=!showKnown;
  slot.disabled=busy||!ids().length;ai.disabled=busy||!ids().length;
  poll.hidden=!mediaStates.some(s=>['PROCESSING','FINALIZE_UNKNOWN'].includes(s));poll.disabled=!good;
  check.disabled=!good;read.disabled=!good||!['SUCCEEDED','RESULT_UNKNOWN'].includes(postState);
  const spend=current()?.publication_spending?.enabled===true;
  const row=current();
  const linked=/(?:https?:\/\/|www\.|(^|[^\p{L}\p{N}_@])[\p{L}\p{N}_-]+\.[\p{L}\p{N}_-]{2,})/iu.test(text.value);
  const choice=linked?'带链接发帖 · $0.200/请求':'普通发帖 · $0.015/请求';
  const owner=[row?.publication_payment?.app,row?.publication_payment?.payer].filter(Boolean).join(' · ');
  $('xNativePrice').textContent=(text.value.trim()?choice+' · ':'')+
    '付款 '+(owner||'本号当前授权 App')+' · 上传与状态查询未单列价格';
  send.disabled=!good||!spend||!confirm.checked||postState!=='NOT_FOUND'||!text.value.trim()||
   mediaStates.length!==ids().length||!ids().every((id,i)=>['SUCCEEDED','PROCESSING','FINALIZE_UNKNOWN','UPLOADING'].includes(mediaStates[i])||
      staged.has(id)&&mediaStates[i]==='NOT_FOUND');
  read.disabled=read.disabled||!spend||!!knownPost.value.trim()&&!postedId();
  upload.disabled=!good||postState!=='NOT_FOUND'||!ids().length||
   !['NOT_FOUND','UPLOADING'].includes(mediaStates[Number(slot.value)])||!path.value.startsWith('/');

 }
 function resetProbe(){
  originalAuth=null;reauthorize.hidden=true;
  postState='';mediaStates=[];mediaDiagnostics=[];knownPost.value='';staged.clear();confirm.checked=false;link.hidden=true;link.removeAttribute('href');status.textContent='';controls();
 }
 function sync(){
  const selected=currentKey();
  if(selected!==scope){
   scope=selected;epoch++;busy=false;post.value=media.value=text.value=path.value='';ai.checked=false;
   if(scope){
    try{const saved=JSON.parse(localStorage.getItem(storage())||'null');post.value=saved?.post||'';media.value=saved?.media||'';}catch(_){}
   }
   resetProbe();
  }
  const row=current();
  $('xNativePublishAccount').textContent=scope?['@'+row.username,row.presentation?.display_name].filter(Boolean).join(' · '):'';
  controls();
 }
 function remember(){
  try{if(scope&&valid())localStorage.setItem(storage(),JSON.stringify({post:post.value.trim(),media:ids().join(',')}));}catch(_){}
 }
 async function call(name,args){
  if(!watched.includes(name))throw new Error('UI_TOOL_UNAVAILABLE');
  const result=await tool(name,args);
  if(result?.isError||!result?.structuredContent)throw new Error(result?.structuredContent?.error||'X_TOOL_UNAVAILABLE');
  const value=result.structuredContent;
  if(value.connection_id!==args.connection_id||value.attempt_id!==args.attempt_id)throw new Error('X_ATTEMPT_MISMATCH');
  return value;
 }
 const authorizationRecovery={
   X_REFRESH_RESULT_UNKNOWN:'原单使用的授权续期结果待核。可恢复原单授权后查询同一请求。',
   X_REAUTHORIZATION_REQUIRED:'原单使用的授权已失效。可恢复原单授权后查询同一请求。',
   X_ORIGINAL_APPLICATION_UNAVAILABLE:'原单归旧 App。本机回执仍可查询，原 App 的在线核对暂不可用。',
   X_PAYER_AUTHORIZATION_REQUIRED:'本号尚未授权当前 App。请从本号的「重新绑定」授权。',
 };
 function refreshDetail(diagnostic){
   const stage={REFRESH_REQUEST:'发起续期',TOKEN_VALIDATION:'校验续期回包',KEYCHAIN_SAVE:'保存本机凭据'}[diagnostic?.stage];
   const kind={PROCESS_INTERRUPTED:'原进程已中断',TIMEOUT:'等待响应超时',TRANSPORT_ERROR:'连接中断',
     RESPONSE_DECODE_ERROR:'响应无法解码',HTTP_ERROR:'X 返回错误',RESPONSE_INVALID:'响应未通过校验',
     LOCAL_WRITE_FAILED:'本机凭据未确认保存'}[diagnostic?.kind];
   const status=diagnostic?.http_status;
   return stage&&kind?' · '+stage+'：'+kind+(Number.isInteger(status)&&status>=100&&status<=599?'（HTTP '+status+'）':''):'';
 }
 reauthorize.onclick=event=>{
  if(event.isTrusted&&!busy&&originalAuth?.scope===currentKey())void recoverOriginal(current(),originalAuth);
 };
 const labels={NOT_FOUND:'无本机记录',SUCCEEDED:'已受理',RESULT_UNKNOWN:'结果未知',REJECTED:'X 已拒绝',
   UPLOADING:'有已确认的上传进度，可继续原稿',PROCESSING:'X 处理素材中',FINALIZE_UNKNOWN:'可查询原媒体处理结果',
   APPEND_UNKNOWN:'一个分段结果未知，请保留原单，勿重传',
   NO_UNIQUE_MATCH:'时间线未核到。可填入已找到的本号 X 帖子 ID 核对。',
   MISMATCH:'候选帖与原单证据不符，原单状态未改变。',
   INSUFFICIENT_EVIDENCE:'现有证据不足以关联原帖，原单仍待核。',
   POST_ID_CONFLICT:'帖子 ID 与本机已知原单冲突。',
   NO_MEDIA_ID:'上传结果未知，X 未返回可核对的媒体编号，勿重传',
   EXPIRED:'原媒体已过期，请保留原单',SOURCE_UNAVAILABLE:'原素材不可读'};
 function forbiddenDetail(receipt){
  if(receipt?.state!=='REJECTED'||receipt.error!=='X_HTTP_403')return '';
  const diagnostic=receipt.diagnostic;
  const reason=new Map([
   ['missing-scopes','X 用户授权缺少所需权限'],
   ['client-forbidden','原单所用 App 无此接口权限'],
   ['not-authorized-for-resource','X 未授权访问该资源'],
   ['unsupported-authentication','X 不接受本次认证方式'],
  ]).get(diagnostic?.problem_type)||'X 未提供可识别的原因';
  const id=diagnostic?.x_request_id;
  return '（HTTP 403 · '+reason+(/^[0-9a-fA-F]{16}$/.test(id||'')?' · X 请求号 '+id:'')+'）';
 }
 function paint(postReceipt){
  const label=value=>labels[value]||value;
  const postLabel=postState==='NOT_FOUND'&&mediaStates.some(value=>value==='NO_MEDIA_ID'||value==='APPEND_UNKNOWN')
    ? '帖子尚未提交' : '原发帖 '+label(postState);
  const diagnostic=i=>{
   const problem=mediaDiagnostics[i];
   if(problem?.http_status===524)return '（HTTP 524，远端处理情况未知）';
   if(problem?.error_kind==='TRANSPORT_ERROR')return '（传输中断，未收到 HTTP 状态）';
   return '';
  };
  status.textContent=[postLabel+forbiddenDetail(postReceipt),...mediaStates.map((value,i)=>'素材 '+(i+1)+' '+label(value)+diagnostic(i))].join(' · ');
 }
 async function operate(which){
  sync();if(busy||!scope||!valid()||!boundOwner())return;
  const allowed={check,poll,read,upload,send};
  if(allowed[which].disabled)return;
  remember();const row=current(),bound=scope,turn=++epoch,uploadIds=ids(),postID=post.value.trim();
  const live=()=>turn===epoch&&bound===currentKey();
  const revision={binding_revision:row.binding_revision};
  const base={connection_id:row.connection_id,attempt_id:postID,...revision};
  const probe=(kind,attempt_id,poll_media=false)=>call('x.attempt.status',{
   connection_id:row.connection_id,kind,attempt_id,...revision,...(poll_media?{poll_media:true}:{})});
  function offerRecovery(code,kind,attempt_id){
   if(!['X_REFRESH_RESULT_UNKNOWN','X_REAUTHORIZATION_REQUIRED'].includes(code)||!key(attempt_id||''))return;
   originalAuth={scope:bound,kind,attempt_id};reauthorize.hidden=false;
  }
  function paintReadback(observed, fresh){
   postState=observed.state;
   const matched=fresh?observed.readback_state==='MATCHED':observed.readback_state==='MATCHED'&&
     !['MISMATCH','UNCONFIRMED'].includes(observed.native_readback);
   const candidate=observed.url;
   link.hidden=(!matched&&!!postedId())||!/^https:\/\/x\.com\/[A-Za-z0-9_]+\/status\/[0-9]+$/.test(candidate||'');
   if(!link.hidden)link.href=candidate;else link.removeAttribute('href');
   link.textContent=matched&&fresh?'打开本次已核对原帖':'打开原帖历史链接';
   status.textContent=matched?(fresh?'原帖独立读回匹配':'上次独立读回匹配；可再次核对'):
    '原帖当前待核 · '+(labels[fresh?observed.readback_state:observed.native_readback]||labels[postState]||postState);
  }
  function acceptProduction(reply){
    if(!live())return;
    if(reply?.isError||!reply?.structuredContent)throw new Error(reply?.structuredContent?.error||'X_TOOL_UNAVAILABLE');
    const observed=reply.structuredContent;
    if(observed.connection_id===row.connection_id&&observed.state==='ORIGINAL_OPERATION_IN_PROGRESS'){
      postState='';status.textContent='本号已有原操作在等待结果。请查询原请求。';return;
    }
    if(observed.connection_id!==row.connection_id||observed.post_attempt_id!==postID)
      throw new Error('X_ATTEMPT_MISMATCH');
    if(observed.state==='MATCHED'){
      paintReadback({...observed.post,url:observed.url},true);return;
    }
    postState=observed.post?.state||observed.previous_post?.state||'NOT_FOUND';
    for(const record of observed.uploads||[]){
      const idx=uploadIds.indexOf(record.attempt_id);
      if(idx>=0){mediaStates[idx]=mediaPhase(record);mediaDiagnostics[idx]=record.diagnostic;}
    }
    if(observed.state==='RESULT_UNKNOWN'&&observed.stage==='media'){paint();return;}
    if(observed.post?.state==='REJECTED'){paint(observed.post);return;}
    const uploadReceipt=(observed.uploads||[]).some(row=>row.attempt_id===observed.upload_attempt_id);
    offerRecovery(observed.error,uploadReceipt?'upload':'post',uploadReceipt?observed.upload_attempt_id:postID);
    const recovery=authorizationRecovery[observed.error];
    status.textContent=recovery?
      (observed.state==='NOT_SUBMITTED'?'帖子尚未提交。':'')+recovery+refreshDetail(observed.authorization_diagnostic):
      (observed.error==='X_PUBLICATION_SPEND_DISABLED'?'本号未允许发帖产生费用。':
      observed.error==='X_ORIGINAL_MEDIA_RESULT_UNKNOWN'?'相同素材已有结果未知的上传。请查询原请求，勿重传。':
      observed.state==='READBACK_UNCONFIRMED'?'已提交，原帖待核。':
      observed.state==='RESULT_UNKNOWN'?'发帖结果未知，请查询原请求。':
      labels[observed.state]||observed.error||'原任务待处理。');
  }
  async function verify(){
   link.textContent='打开原帖历史链接';
   const id=postedId();
   const observed=await call('x.posts.readback',id?{...base,known_post_id:id}:base);
   if(live())paintReadback(observed,true);
  }
  const content=text.value,source=path.value,slotIndex=Number(slot.value),aiDisclosure=ai.checked;
  busy=true;confirm.checked=false;controls();status.textContent='处理中…';
  try{
   if(which==='check'||which==='poll'){
    const known=await probe('post',postID);
    if(!live())return;postState=known.state;
    if(!text.value&&typeof known.input?.text==='string')text.value=known.input.text;
    mediaStates=[];mediaDiagnostics=[];
    if(which==='poll'&&postState==='NOT_FOUND'){
     const reply=await tool('own.x.production',{connection_id:row.connection_id,...revision,action:'verify',
       post_attempt_id:postID,...(uploadIds.length?{upload_attempt_id:uploadIds[0]}:{})});
     if(!live())return;
     if(reply?.isError||!reply?.structuredContent)throw new Error('X_TOOL_UNAVAILABLE');
     const verified=reply.structuredContent;
     if(verified.connection_id!==row.connection_id||verified.post_attempt_id!==postID)throw new Error('X_ATTEMPT_MISMATCH');
    }
    for(const id of uploadIds){
     const knownMedia=await probe('upload',id);
     if(!live())return;mediaStates.push(mediaPhase(knownMedia));mediaDiagnostics.push(knownMedia.diagnostic);
    }
    paint(known);
    if(postState==='SUCCEEDED'&&(known.url||known.native_readback))paintReadback(known,false);
   }else if(which==='read'){
    await verify();
   }else if(which==='upload'){
    staged.set(uploadIds[slotIndex],source);path.value='';
    status.textContent='素材已选，点击发帖后才开始上传。';
   }else{
    const args={connection_id:row.connection_id,...revision,action:'publish',post_attempt_id:postID,
     prior_submission:'NOT_SUBMITTED',text:content,...(uploadIds.length?{media:uploadIds.map(attempt_id=>({
       attempt_id,...(staged.has(attempt_id)?{path:staged.get(attempt_id)}:{})})),
       ...(aiDisclosure?{made_with_ai:true}:{})}:{})};
    const late=(reply,error)=>{
      if(!live())return;
      try{if(error)throw error;acceptProduction(reply);}
      catch(_){status.textContent='宿主尚未给出完整回执。请查询原请求。';}
      controls();
    };
    acceptProduction(await tool('own.x.production',args,undefined,late,'x-original-production'));
   }
  }catch(error){
   if(!live())return;
   if(which==='send'&&postState==='NOT_FOUND')postState='';
   if(which==='upload')mediaStates=[];
   offerRecovery(error.message,which==='poll'?'upload':'post',which==='poll'&&uploadIds.length===1?uploadIds[0]:postID);
   const refused=hostDenied.has(error.message)||[-32601,-32604].includes(error.rpcCode);
   status.textContent=error.message==='HOST_TIMEOUT'&&which==='send'?'正在等待原请求回执。可查询原请求，请勿重新上传。':
    refused?'当前宿主未开放这项 X 工具。请从原请求继续，不要另建编号。':
    error.message==='X_ORIGINAL_ACCOUNT_MISMATCH'?'原任务属于其他账号，请切回原号。':
    authorizationRecovery[error.message]||
    (error.message==='X_REFRESH_NOT_SENT'?'本号续期请求未送达。这次发帖尚未提交，可沿原任务再次操作。':
    error.message==='X_HTTP_429'?'X 限流。请稍后用原任务查询或继续。':
    '未能确认 · '+(/^[A-Z][A-Z0-9_]{2,76}$/.test(error.message)?error.message:'请查询原请求'));
  }finally{if(live()){busy=false;controls();}}
 }
 post.oninput=media.oninput=()=>{if(!busy)resetProbe();};
 text.oninput=path.oninput=slot.onchange=ai.onchange=()=>{confirm.checked=false;controls();};
 knownPost.oninput=controls;confirm.onchange=controls;
 for(const [which,button] of Object.entries({check,poll,read,upload,send})){
  button.onclick=e=>{if(e.isTrusted)void operate(which);};
 }
 link.onclick=e=>{e.preventDefault();if(e.isTrusted&&!link.hidden)void openLink(link.href);};
 function openOriginal(original){
  sync();
  if(busy||!scope||original.connection_id!==current()?.connection_id||!key(original.post_attempt_id))return;
  if(post.value!==original.post_attempt_id){
   post.value=original.post_attempt_id;
   media.value=(original.upload_attempt_ids||[original.upload_attempt_id]).filter(key).join(',');
   text.value=path.value='';ai.checked=false;
  }
  remember();resetProbe();root.open=true;check.focus();
 }
 return {sync,openOriginal};
}
'''
