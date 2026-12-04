"""Explicit native publishing through the same host-gated X tools."""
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
 <p class="help">沿用原任务的发帖和媒体编号。先查回执，已受理或结果未知时只核对原帖。</p>
 <div class="oa-x-app-fields">
  <label>原发帖编号<input id="xNativePostId" maxlength="128" placeholder="原 post_attempt_id"></label>
  <label>原媒体编号<input id="xNativeMediaIds" maxlength="520" placeholder="可空，多张以逗号分隔"></label>
 </div>
 <label>原稿正文<textarea id="xNativeText" rows="4" maxlength="25000"></textarea></label>
 <label>当前上传位置<select id="xNativeMediaSlot"></select></label>
 <label>要上传的原素材本机绝对路径<input id="xNativePath" maxlength="4096" placeholder="仅在单个原媒体尚未上传时填写"></label>
 <label><input id="xNativeAI" type="checkbox">随帖披露 AI 生成的媒体</label>
 <label><input id="xNativeConfirm" type="checkbox">已核对当前账号、原稿和素材，确认此原请求尚未提交给 X。</label>
 <div class="actions">
  <button id="xNativeCheck" type="button">查询原请求</button>
  <button id="xNativePoll" type="button" hidden>查看原媒体回执</button>
  <button id="xNativeUpload" type="button">准备原素材</button>
  <button id="xNativeSend" type="button" class="primary">发这条 X 帖</button>
  <button id="xNativeReadback" type="button">核对原帖链接</button>
 </div>
 <p id="xNativePublishStatus" class="notice" role="status"></p>
 <a id="xNativePostLink" href="#" hidden>打开已核对的原帖</a>
</details>'''

SCRIPT = r'''
function OAXNativePublish(tool,current,openLink,ui){
 const $=id=>document.getElementById(id);
 const root=$('xNativePublish'),post=$('xNativePostId'),media=$('xNativeMediaIds'),text=$('xNativeText'),path=$('xNativePath');
 const slot=$('xNativeMediaSlot'),ai=$('xNativeAI');
 const confirm=$('xNativeConfirm'),check=$('xNativeCheck'),upload=$('xNativeUpload'),send=$('xNativeSend');
 const poll=$('xNativePoll'),read=$('xNativeReadback'),status=$('xNativePublishStatus'),link=$('xNativePostLink');
 const key=v=>/^[A-Za-z0-9_-]{1,128}$/.test(v);
 const hostDenied=new Set(['UI_TOOL_UNAVAILABLE','TOOL_NOT_FOUND','TOOL_NOT_ALLOWED','MCP_TOOL_UNAVAILABLE',
   'MCP_TOOL_DENIED','PERMISSION_DENIED','TOOL_DISABLED']);
 const watched=['x.media.upload','x.posts.create','x.posts.readback','x.attempt.status'];
 let scope='',busy=false,epoch=0,postState='',mediaStates=[],staged=new Map();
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
 const mediaPhase=v=>v.state==='RESULT_UNKNOWN'&&v.phase==='FINALIZE_UNKNOWN'?'FINALIZE_UNKNOWN':v.state;

 const ids=()=>media.value.trim()?media.value.split(/[,，]/).map(v=>v.trim()):[];
 const valid=()=>key(post.value.trim())&&ids().length<=4&&ids().every(key)&&new Set(ids()).size===ids().length;
 function controls(){
  root.hidden=!scope;const good=!!scope&&!busy&&valid()&&boundOwner();
  mediaSlots();
  if(scope&&valid()&&!boundOwner())status.textContent='原制作任务属于其他账号，请切回原号。';
  for(const input of [post,media,text,path,slot,confirm,ai])input.disabled=busy;
  slot.disabled=busy||!ids().length;ai.disabled=busy||!ids().length;
  poll.hidden=!mediaStates.some(s=>['PROCESSING','FINALIZE_UNKNOWN'].includes(s));poll.disabled=!good;
  check.disabled=!good;read.disabled=!good||!['SUCCEEDED','RESULT_UNKNOWN'].includes(postState);
  const spend=current()?.publication_spending?.enabled===true;
  send.disabled=!good||!spend||!confirm.checked||postState!=='NOT_FOUND'||!text.value.trim()||
   mediaStates.length!==ids().length||!ids().every((id,i)=>['SUCCEEDED','PROCESSING','FINALIZE_UNKNOWN'].includes(mediaStates[i])||
      staged.has(id)&&['NOT_FOUND','UPLOADING'].includes(mediaStates[i]));
  read.disabled=read.disabled||!spend;
  upload.disabled=!good||postState!=='NOT_FOUND'||!ids().length||
   !['NOT_FOUND','UPLOADING'].includes(mediaStates[Number(slot.value)])||!path.value.startsWith('/');

 }
 function resetProbe(){
  postState='';mediaStates=[];staged.clear();confirm.checked=false;link.hidden=true;link.removeAttribute('href');status.textContent='';controls();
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
 const labels={NOT_FOUND:'无本机记录',SUCCEEDED:'已受理',RESULT_UNKNOWN:'结果未知',REJECTED:'X 已拒绝',
   UPLOADING:'上传未完成',PROCESSING:'X 处理素材中',FINALIZE_UNKNOWN:'素材完成结果待核',SOURCE_UNAVAILABLE:'原素材不可读'};
 function paint(){
  const label=value=>labels[value]||value;
  status.textContent=['原发帖 '+label(postState),...mediaStates.map((value,i)=>'素材 '+(i+1)+' '+label(value))].join(' · ');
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
  function paintReadback(observed, fresh){
   postState=observed.state;
   const matched=fresh?observed.readback_state==='MATCHED':observed.readback_state==='MATCHED'&&
     !['MISMATCH','UNCONFIRMED'].includes(observed.native_readback);
   const candidate=observed.url;
   link.hidden=!/^https:\/\/x\.com\/[A-Za-z0-9_]+\/status\/[0-9]+$/.test(candidate||'');
   if(!link.hidden)link.href=candidate;else link.removeAttribute('href');
   link.textContent=matched&&fresh?'打开本次已核对原帖':'打开原帖历史链接';
   status.textContent=matched?(fresh?'原帖独立读回匹配':'上次独立读回匹配；可再次核对'):
    '原帖当前待核 · '+((fresh?observed.readback_state:observed.native_readback)||labels[postState]||postState);
  }
  async function verify(){
   link.textContent='打开原帖历史链接';
   const observed=await call('x.posts.readback',base);
   if(live())paintReadback(observed,true);
  }
  const content=text.value,source=path.value,slotIndex=Number(slot.value),aiDisclosure=ai.checked;
  busy=true;confirm.checked=false;controls();status.textContent='处理中…';
  try{
   if(which==='check'||which==='poll'){
    const known=await probe('post',postID);
    if(!live())return;postState=known.state;
    if(!text.value&&typeof known.input?.text==='string')text.value=known.input.text;
    mediaStates=[];
    for(const id of uploadIds){
     const knownMedia=await probe('upload',id);
     if(!live())return;mediaStates.push(mediaPhase(knownMedia));
    }
    paint();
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
    const reply=await tool('own.x.production',args);
    if(reply?.isError||!reply?.structuredContent)throw new Error(reply?.structuredContent?.error||'X_TOOL_UNAVAILABLE');
    if(!live())return;
    const observed=reply.structuredContent;
    if(observed.connection_id!==args.connection_id||observed.post_attempt_id!==postID)
      throw new Error('X_ATTEMPT_MISMATCH');
    if(observed.state==='MATCHED'){
      paintReadback({...observed.post,url:observed.url},true);
    }else{
      postState=observed.post?.state||observed.previous_post?.state||'NOT_FOUND';
      if(observed.uploads?.length)observed.uploads.forEach(row=>{
        const idx=uploadIds.indexOf(row.attempt_id);if(idx>=0)mediaStates[idx]=mediaPhase(row);
      });
      status.textContent=observed.error==='X_PUBLICATION_SPEND_DISABLED'?'本号未允许发帖产生费用。':
        observed.state==='READBACK_UNCONFIRMED'?'已提交，原帖待核。':
        observed.state==='RESULT_UNKNOWN'?'结果未知，请查询原请求。':
        labels[observed.state]||observed.error||'原任务待处理。';
    }

   }
  }catch(error){
   if(!live())return;
   if(which==='send'&&postState==='NOT_FOUND')postState='';
   if(which==='upload')mediaStates=[];
   const refused=hostDenied.has(error.message)||[-32601,-32604].includes(error.rpcCode);
   status.textContent=refused?'当前宿主未开放这项 X 工具。请从原请求继续，不要另建编号。':
    error.message==='X_ORIGINAL_ACCOUNT_MISMATCH'?'原任务属于其他账号，请切回原号。':
    error.message==='X_REFRESH_RESULT_UNKNOWN'?'本号续期结果待核。请到本号设置点「重新授权原应用」，完成后按原请求查回。':
    error.message==='X_REFRESH_NOT_SENT'?'本号续期请求未送达。这次发帖尚未提交，可沿原任务再次操作。':
    error.message==='X_HTTP_429'?'X 限流。请稍后用原任务查询或继续。':
    error.message==='X_REAUTHORIZATION_REQUIRED'?'X 原授权不可用。请重新授权原应用，再沿原任务继续。': '未能确认 · '+(/^[A-Z][A-Z0-9_]{2,76}$/.test(error.message)?error.message:'请查询原请求');
  }finally{if(live()){busy=false;controls();}}
 }
 post.oninput=media.oninput=()=>{if(!busy)resetProbe();};
 text.oninput=path.oninput=slot.onchange=ai.onchange=()=>{confirm.checked=false;controls();};
 confirm.onchange=controls;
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
