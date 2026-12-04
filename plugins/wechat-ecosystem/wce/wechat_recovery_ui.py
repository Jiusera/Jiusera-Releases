"""Account-scoped recovery guidance and a deliberately narrow support receipt."""

SCRIPT = r'''
const OAWechatRecovery=(()=>{
 const catalog={
  CONNECTION_START_FAILED:['本号上传服务未启动','草稿可读时，先查本号连接状态。保留原稿和原素材，不需要重新扫码。','This account’s upload service did not start. Check the connection and keep the original draft and media.','account'],
  LEGACY_HISTORY_NOT_DISTRIBUTED:['此版本无法校验本号历史','保留现有账本，在本号状态页查看兼容信息。','This version cannot validate the account history. Keep the ledger and check account status.','account'],
  OWN_HISTORY_LOCATOR_HOLD:['本号历史校验未通过','保留原资料，请从本号状态页记录诊断。','The account history could not be verified. Keep its files and check account status.','account'],
  BINDING:['扫码授权需要处理','回到发起扫码的账号卡或添加入口，检查或取消原授权。','Return to the account or Add entry that started the QR flow. Check or cancel the original authorization.','binding'],
  LIMIT:['请求受到限制','可继续查看原任务。新操作按页面显示的时间恢复。','You can still check the original task. Start another only after the displayed waiting period.','original'],
  PERMISSION:['当前账号权限不足','查看本号实授能力及接口资格。需要管理员操作时使用微信官方入口。','Check the current account’s permissions and eligibility. Use WeChat for administrator actions.','account'],
  MEDIA:['素材未通过校验','核对类型、文件原件和大小。微信拒绝时先检查原请求结果。','Check the selected file, type and size. If WeChat refused it, check the original request first.','original'],
  NETWORK:['暂时未取得平台结果','读操作可重新读取。写操作请查原任务，并保留原稿和素材。','Reread a failed read. For a write, check the original task and keep the draft and media.','original'],
  SOURCE_CHANGED:['微信草稿已有更新','保留你输入的内容，重新读取同号原稿后再合并。','Keep your edits, reopen the same account’s draft, then reconcile the changes.','reload'],
  UNKNOWN:['原任务结果待确认','查询原任务，保留原稿与素材。','Check the original task and keep the draft and media.','original'],
  QUOTA:['本次群发额度已用完','先核对原任务。只有明确未群发时才能另选普通发表。','Check the original task. Ordinary publication is available only when the broadcast is confirmed unsent.','original'],
  ASYNC:['微信正在处理原群发','检查原群发任务。等待确认期间保留所选草稿。','Check the original broadcast. Keep the selected draft while waiting for confirmation.','original'],
  UNSUPPORTED:['本号当前通路尚不可用','通过本号资料查看当前可用能力或打开微信后台。','Check what is available for this account or open the WeChat console.','account']
 };
 const categories={
  CONNECTION_START_PENDING:'CONNECTION_START_FAILED',OWN_STATE_UNVERIFIED:'OWN_HISTORY_LOCATOR_HOLD',
  WECHAT_WORKSPACE_RUNTIME_UNAVAILABLE:'BINDING',WECHAT_WORKSPACE_KEYCHAIN_UNAVAILABLE:'BINDING',WORKSPACE_PROOF_RECOVERY_REQUIRED:'BINDING',
  WORKSPACE_AUTHENTICATION_REQUIRED:'BINDING',WORKSPACE_CONFLICT:'BINDING',REAUTH_INTENT_CONFLICT:'BINDING',
  TARGET_MISMATCH:'BINDING',TARGET_STALE:'BINDING',EXPIRED:'BINDING',
  WORKSPACE_ENROLLMENT_RATE_LIMITED:'LIMIT',RATE_LIMITED:'LIMIT',WORKSPACE_ENROLLMENT_LIMITED:'LIMIT',
  WECHAT_AUTHORIZED_DRAFTS_NOT_GRANTED:'PERMISSION',WORKSPACE_ACCESS_DENIED:'PERMISSION',
  WECHAT_CONTENT_SCOPE_CHANGED:'PERMISSION',GRANT_CHANGED:'PERMISSION',
  WECHAT_MEDIA_INVALID:'MEDIA',WECHAT_MEDIA_TYPE_UNVERIFIED:'MEDIA',WECHAT_CONTENT_TRANSPORT_LIMIT:'MEDIA',
  WECHAT_VIDEO_DESCRIPTION_MISMATCH:'MEDIA',INVALID_LOCAL_FILE:'MEDIA',INVALID_TOOL_ARGUMENTS:'MEDIA',
  WECHAT_READ_UNAVAILABLE:'NETWORK',HOST_TIMEOUT:'NETWORK',WECHAT_CONTENT_UNAVAILABLE:'NETWORK',
  CONNECTION_RESULT_UNDETERMINED_QUERY_ORIGINAL_KEY:'UNKNOWN',PREPARED:'UNKNOWN',RESULT_UNKNOWN:'UNKNOWN',
  ACCEPTED_UNVERIFIED:'UNKNOWN',DRAFT_READBACK_DIFFERENT:'UNKNOWN',PREVIOUS_SAVE_UNKNOWN:'UNKNOWN',
  EXCHANGE_UNKNOWN:'UNKNOWN',START_UNKNOWN:'UNKNOWN',CURRENT_DRAFT_SELECTION_CHANGED:'SOURCE_CHANGED',
  DRAFT_VERSION_CONFLICT:'SOURCE_CHANGED',CONFLICT:'SOURCE_CHANGED',
  ACCEPTED:'ASYNC',PROCESSING:'ASYNC',SENDING:'ASYNC',AWAITING_ADMIN:'ASYNC',
  EXHAUSTED:'QUOTA',DRAFT_EDIT_DISABLED:'UNSUPPORTED',OPERATION_DISABLED:'UNSUPPORTED',
  DRAFT_FIELDS_UNSAFE_TO_REWRITE:'UNSUPPORTED',
  WECHAT_MANAGED_ACTION_UNAVAILABLE:'UNSUPPORTED',READ_UNAVAILABLE:'UNSUPPORTED'
 };
 function describe(event){
   const raw=typeof event==='string'?event:event?.error||event?.state||event?.status;
   const num=event?.error_code;
   const signal=typeof raw==='string'&&(Object.hasOwn(catalog,raw)||Object.hasOwn(categories,raw))?raw:'';
   let group=signal&&(categories[signal]||signal);
   if ([48001,48002,48004,50001,88000].includes(num))group='PERMISSION';
   else if ([40001,40014,41001,42001].includes(num))group='BINDING';
   else if (event?.quota_state==='EXHAUSTED')group='QUOTA';
   else if ([45009,45011].includes(num))group='LIMIT';
   if (!group)return null;
   return {group,signal:signal||group,number:Number.isSafeInteger(num)&&num>=0&&num<=999999?num:null,details:catalog[group]};
 }
 function mount(after,{area,valid=()=>true}){
   const view=document.createElement('div');view.className='wx-account-recovery';view.hidden=true;
   after.after(view);
   let generation=0;
   function clear(){generation++;view.hidden=true;view.replaceChildren();}
   function show(event,handlers={}){
     clear();
     const report=describe(event);
     const currentAccount=()=>valid()&&(!handlers.isCurrent||handlers.isCurrent());
     if(!report||!currentAccount())return;
     const current=generation;
     const zh=document.documentElement.lang!=='en',text=(a,b)=>zh?a:b;
     const [,guidance,en,action]=report.details;
     const line=document.createElement('p');line.textContent=zh?guidance:en;view.append(line);
     const controls=document.createElement('div');controls.className='actions';view.append(controls);
     function button(title,callback){
       const b=document.createElement('button');b.type='button';b.textContent=title;
       b.onclick=()=>{if(current===generation&&currentAccount())void callback();};controls.append(b);
     }
     const handler=handlers[action];
     const label={original:text('查原任务','Check original task'),reload:text('重读原稿','Reread original draft'),
       binding:text('检查原授权','Check original authorization'),account:text('查看本号状态','View account status')}[action];
     if(handler)button(label,handler);
     const receipt=['OpenAhoy',area,report.signal,report.number===null?null:'WeChat '+report.number].filter(Boolean).join(' / ');
     button(text('复制诊断','Copy diagnostics'),async()=>{
       try{await navigator.clipboard.writeText(receipt);}
       catch(_){
         if(current!==generation||!currentAccount())return;
         let field=view.querySelector('textarea');if(!field){
           field=document.createElement('textarea');field.readOnly=true;
           field.setAttribute('aria-label',text('可复制诊断','Copyable diagnostic'));view.append(field);
         }
         field.value=receipt;field.focus();field.select();
       }
     });
     view.hidden=false;
   }
   return {show,clear};
 }
 return {describe,mount};
})();
'''

STYLE = r'''
.wx-account-recovery:not([hidden]){margin:6px 0 10px;display:grid;gap:6px;font-size:.9em}
.wx-account-recovery p{margin:0}
.wx-account-recovery textarea{max-width:100%;min-height:2.5em}
'''
