"""Native account-home agenda and the explicit Codex handoff."""

HTML = '''
<section id="xWorkCalendar" class="oa-x-work-calendar" aria-labelledby="xWorkCalendarTitle">
 <header><h2 id="xWorkCalendarTitle">每日工作日历</h2><button id="xCalendarAdd" type="button">新增</button></header>
 <div class="oa-x-calendar-date">
  <button id="xCalendarPrev" type="button" title="前一天" aria-label="前一天">‹</button>
  <div class="oa-x-calendar-picker">
   <span id="xCalendarDateText" aria-hidden="true"></span>
   <input id="xCalendarDay" type="date" aria-label="日历日期">
  </div>
  <button id="xCalendarNext" type="button" title="后一天" aria-label="后一天">›</button>
 </div>
 <div class="oa-x-calendar-content">
  <p id="xCalendarStatus" role="status"></p>
  <ol id="xCalendarAgenda" role="list" aria-labelledby="xWorkCalendarTitle"></ol>
  <form id="xCalendarForm" hidden>
   <label>主题<input name="subject" maxlength="120" required></label>
   <label>执行要求<textarea name="summary" maxlength="600" rows="3"></textarea></label>
   <div class="oa-x-calendar-fields">
    <label>工作类型<select name="work_type"><option value="work">运营工作</option><option value="draft">制作草稿</option><option value="publish">准备发布</option></select></label>
    <label>重复<select name="mode"><option value="once">仅一次</option><option value="daily">每天</option><option value="weekly">每周</option></select></label>
    <label data-calendar-once>日期<input name="day" type="date"></label>
    <label>启动时间<input name="clock" type="time" required></label>
   </div>
   <fieldset data-calendar-weekly hidden><legend>星期</legend>
    <label><input type="checkbox" value="1">星期一</label><label><input type="checkbox" value="2">星期二</label>
    <label><input type="checkbox" value="3">星期三</label><label><input type="checkbox" value="4">星期四</label>
    <label><input type="checkbox" value="5">星期五</label><label><input type="checkbox" value="6">星期六</label>
    <label><input type="checkbox" value="7">星期日</label>
   </fieldset>
   <label>时区<input name="zone" required></label>
   <div class="oa-x-calendar-buttons"><button type="submit" class="primary">保存</button><button type="button" data-cancel>取消</button></div>
  </form>
  <form id="xCalendarZone" hidden>
   <label>日历时区<input name="zone" required></label>
   <div class="oa-x-calendar-buttons"><button type="submit" class="primary">保存</button><button type="button" data-cancel>取消</button></div>
  </form>
 </div>
 <footer>
  <button id="xCalendarTimezone" type="button" title="调整日历时区" aria-label="调整日历时区"></button>
  <button id="xCalendarRefresh" type="button">刷新</button>
  <button id="xCalendarIdentify" type="button" hidden>识别项目</button>
 </footer>
</section>'''

STYLE = '''
.oa-x-work-calendar{
 container-type:inline-size;display:grid;grid-template-rows:auto auto minmax(0,1fr) auto;gap:10px;min-inline-size:0;
 align-self:stretch;box-sizing:border-box;padding:clamp(12px,1.2vw,18px);border-radius:18px;
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control)
}
.oa-x-work-calendar :is(header,.oa-x-calendar-buttons){display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.oa-x-work-calendar header{justify-content:space-between}
.oa-x-work-calendar h2{margin:0;font-size:clamp(15px,1.2vw,18px)}
.oa-x-work-calendar button{min-height:38px;max-inline-size:100%;padding:5px 8px;line-height:1.3;white-space:normal}
.oa-x-calendar-date{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:6px;min-width:0}
.oa-x-calendar-date button{inline-size:32px;font-size:20px;padding:0}
.oa-x-calendar-picker{
 position:relative;display:grid;place-items:center;min-width:0;border-radius:9px;
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control)
}
.oa-x-calendar-picker span{font-size:12px;white-space:nowrap;font-variant-numeric:tabular-nums}
.oa-x-calendar-picker:focus-within{outline:2px solid var(--oa-focus,var(--ink));outline-offset:1px}
.oa-x-calendar-picker input{position:absolute;inset:0;block-size:100%;opacity:0;cursor:pointer}
.oa-x-calendar-picker input::-webkit-calendar-picker-indicator{position:absolute;inset:0;width:100%;height:100%;padding:0;cursor:pointer}
.oa-x-work-calendar input,.oa-x-work-calendar select,.oa-x-work-calendar textarea{box-sizing:border-box;inline-size:100%;min-width:0}
.oa-x-calendar-content{min-block-size:0;min-width:0;overflow:auto;overscroll-behavior:contain;padding:2px 2px 7px}
.oa-x-calendar-content>p{margin:0 0 7px;font-size:12px;color:var(--muted)}
.oa-x-calendar-content>p:empty{display:none}
.oa-x-work-calendar [hidden]{display:none!important}
.oa-x-work-calendar ol{margin:0;padding:0;list-style:none;display:grid;gap:3px}
.oa-x-work-calendar li{min-width:0;border-block-end:1px solid var(--line);padding-block:5px}
.oa-x-work-calendar summary{
 cursor:pointer;display:grid;grid-template-columns:3.2em minmax(0,1fr) auto;
 gap:4px 6px;min-width:0;align-items:baseline;padding:5px 0;overflow-wrap:anywhere
}
.oa-x-work-calendar summary::-webkit-details-marker{display:none}
.oa-x-work-calendar summary time{font-variant-numeric:tabular-nums;font-weight:650}
.oa-x-work-calendar summary small{grid-column:2/-1;color:var(--muted);font-size:11px}
.oa-x-work-calendar summary .oa-x-calendar-state{grid-column:2/-1;color:var(--muted);font-size:11px}
.oa-x-work-calendar summary strong{grid-column:2;font-weight:650}
.oa-x-work-calendar summary::after{
 content:"›";grid-column:3;grid-row:1;color:var(--muted);justify-self:end
}
.oa-x-work-calendar details[open]>summary::after{transform:rotate(90deg)}
.oa-x-work-calendar .oa-x-calendar-entry{padding-block:5px 7px;overflow-wrap:anywhere}
.oa-x-calendar-entry p{margin:0 0 8px;color:var(--muted);white-space:pre-wrap}
.oa-x-calendar-entry .oa-x-calendar-buttons{align-items:stretch}
.oa-x-work-calendar form{display:grid;gap:8px}
.oa-x-work-calendar form label{display:grid;gap:4px;min-width:0;font-size:12px}
.oa-x-calendar-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
.oa-x-work-calendar fieldset{display:flex;flex-wrap:wrap;gap:5px;margin:0;padding:5px;border:1px solid var(--line)}
.oa-x-work-calendar fieldset label{display:flex;align-items:center}
.oa-x-work-calendar fieldset input{width:auto}
.oa-x-work-calendar footer{
 display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:1fr;gap:6px
}
.oa-x-work-calendar footer button{font-size:11px;min-inline-size:0;text-align:center;overflow-wrap:anywhere}
@media(min-width:700px){
 @container (min-width:248px){
  .oa-x-work-calendar footer{grid-template-columns:repeat(3,minmax(0,1fr))}
 }
}
@container (max-width:142px){
 .oa-x-work-calendar footer{grid-template-columns:minmax(0,1fr)}
}
'''

SCRIPT = r"""
function OAXWorkCalendar(call,ui,send,canSend){
 const $=id=>document.getElementById(id);
 const root=$('xWorkCalendar'),agenda=$('xCalendarAgenda'),form=$('xCalendarForm'),zoneForm=$('xCalendarZone');
 const add=$('xCalendarAdd'),day=$('xCalendarDay'),info=$('xCalendarStatus'),zone=$('xCalendarTimezone');
 const refresh=$('xCalendarRefresh'),identify=$('xCalendarIdentify');
 let target=null,value=null,currentDate='',editor='',editEntry='',origin=null,loadedRevision=null,busy=false,epoch=0,readSerial=0;
 const entryTypes={work:'运营工作',draft:'制作草稿',publish:'准备发布'};
 const states={PLANNED:'仅本机计划',NOT_SENT:'待投递',PENDING:'待回读',UNKNOWN:'结果待核',NEEDS_CHECK:'授权变更，待核',
   SCOPE_CHANGED:'项目归属已变',CHANGED:'改动待同步',ACTIVE:'已观察启用',PAUSED:'已观察暂停',
   PARTIAL:'部分已登记',LEGACY_UNCLAIMED:'旧时段，待认领'};
 const scope=row=>row?{connection_id:row.connection_id,binding_revision:row.binding_revision}:null;
 const operation=()=> 'project-'+crypto.randomUUID().replaceAll('-','');
 const showError=error=>{
  const notes={PROJECT_REVISION_CONFLICT:'其他聊天已修改，请刷新后继续。',
   X_CALENDAR_ORIGINAL_PENDING:'原请求待核，请先核对。',
   X_CALENDAR_PROJECT_MISMATCH:'当前项目归属待核。',
   X_CALENDAR_TIMEZONE_INVALID:'请填写有效时区。',
   SCHEDULE_TIME_NOT_EXIST:'这个时区没有该时刻。',
   SCHEDULE_TIME_AMBIGUOUS:'这个时区的该时刻有歧义。',
   HOST_MESSAGE_UNAVAILABLE:'当前宿主无法接收同步请求。',
   HOST_MESSAGE_NOT_CONFIRMED:'投递结果待核，请核对原请求。'};
  ui.set(info,notes[error.message]||'工作日历暂不可用。');
 };
 const make=(tag,copy)=>{const node=document.createElement(tag);if(copy)ui.set(node,copy);return node;};
 const button=(copy,fn)=>{const node=make('button',copy);node.type='button';node.onclick=event=>{
  if(event.isTrusted&&!busy)void fn(node);
 };return node;};
 async function invoke(op,args,account=target){
  const reply=await call({operation:op,...account,...args});
  if(reply?.isError||!reply?.structuredContent)throw Error(reply?.structuredContent?.error||'X_CALENDAR_UNAVAILABLE');
  const result=reply.structuredContent;
  if(result.connection_id!==account.connection_id||result.binding_revision!==account.binding_revision)
    throw Error('X_CALENDAR_ACCOUNT_MISMATCH');
  return result;
 }
 const current=token=>target&&token===epoch;
 function controls(){
  day.disabled=add.disabled=!value||busy;
  $('xCalendarPrev').disabled=$('xCalendarNext').disabled=day.disabled=day.disabled||Boolean(editor);
  zone.disabled=!value||busy;
  refresh.disabled=!target||busy;
  identify.hidden=!value?.project;
  if(value?.project)ui.set(identify,value.route?'核对已有任务':'识别项目');
  identify.disabled=!canSend()||busy;
 }
 function render(){
  controls();
  form.hidden=editor!=='entry';zoneForm.hidden=editor!=='zone';
  agenda.hidden=Boolean(editor);
  if(editor)return;
  const opened=new Set([...agenda.querySelectorAll('details[open]')].map(node=>node.dataset.entry));
  agenda.replaceChildren();
  if(!value)return;
  day.value=value.date;day.title=value.date;
  $('xCalendarDateText').textContent=value.date.slice(5).replace('-','/');
  ui.set(zone,value.timezone==='Asia/Shanghai'?'北京时间':value.timezone);
  if(!value.agenda.length){ui.set(info,'当天暂无工作');return;}
  ui.set(info,value.legacy_state==='UNAVAILABLE'?'旧定时状态暂不可读。':'');
  const entries=new Map(value.entries.map(entry=>[entry.entry_id,entry]));
  for(const item of value.agenda){
   const li=make('li'),detail=make('details'),summary=make('summary'),time=make('time');
   detail.dataset.entry=item.entry_id;detail.open=opened.has(item.entry_id);
   time.dateTime=new Date(item.timestamp*1000).toISOString();time.textContent=item.time;
   const title=make('strong',item.legacy?'旧定时':'');
   if(!item.legacy)title.textContent=item.title;
   const state=make('small',states[item.status]||'待核');state.className='oa-x-calendar-state';
   if(!item.legacy)ui.set(state,'{0} · {1}',{key:entryTypes[item.work_type]},{key:states[item.status]||'待核'});
   summary.append(time,title,state);detail.append(summary);li.append(detail);agenda.append(li);
   const body=make('div');body.className='oa-x-calendar-entry';
   if(item.legacy){body.append(make('p','原先登记的启动时段。'));detail.append(body);continue;}
   const entry=entries.get(item.entry_id);
   if(entry.summary){const description=make('p');description.textContent=entry.summary;body.append(description);}
   const actions=make('div');actions.className='oa-x-calendar-buttons';
   const edit=button('编辑',node=>openEditor(entry,node));edit.disabled=Boolean(entry.pending);
   const remove=button('移出日历',node=>{
    const confirm=button('确认移出',()=>mutate('REMOVE',{entry_id:entry.entry_id}));
    const cancel=button('取消',()=>confirmation.remove());
    const confirmation=make('div');confirmation.append(make('p','只移出日历，保留原聊天和自动化。'),confirm,cancel);
    node.after(confirmation);confirm.focus();node.disabled=true;
    cancel.onclick=event=>{if(event.isTrusted){confirmation.remove();node.disabled=false;node.focus();}};
   });
   if(!entry.pending)actions.append(edit,remove);
   if(value.route&&canSend()&&entry.status!=='SCOPE_CHANGED'){
    if(entry.pending){
     const ready=entry.status==='NOT_SENT';
     actions.append(button(ready?'继续同步':'核对原请求',()=>handoff(entry,ready?entry.pending.action:'observe',!ready)));
    }
    else{
     actions.append(button('同步至 Codex',()=>handoff(entry,'apply',false)));
     if(entry.link?.automation_id&&entry.status!=='PAUSED')actions.append(button('暂停自动化',()=>handoff(entry,'pause',false)));
    }
   }else if(!value.route)body.append(make('p',value.project?'同步前先识别 Codex 项目。':'同步前先在账号设置关联项目。'));
   else if(!canSend())body.append(make('p','当前宿主仅可使用本机日历。'));
   body.append(actions);detail.append(body);
  }
 }
 async function read({force=false,revision=null,keepEditor=false}={}){
  if(!target||(editor&&!keepEditor)||busy||(!force&&revision===loadedRevision))return;
  const token=epoch,serial=++readSerial,account=target,selection=currentDate;
  try{
   const next=await invoke('READ',{date:selection},account);
   if(!current(token)||serial!==readSerial)return;
   value=next;loadedRevision=next.revision;render();
  }catch(error){if(current(token)&&serial===readSerial){render();showError(error);}}
 }
 function select(row){
  const next=scope(row);
  if(next?.connection_id===target?.connection_id&&next?.binding_revision===target?.binding_revision)return;
  epoch++;target=next;value=null;currentDate='';editor='';editEntry='';origin=null;loadedRevision=null;busy=false;
  day.value='';day.title='';$('xCalendarDateText').textContent='';ui.set(info,target?'读取中…':'');render();
  if(target)void read({force:true});
 }
 async function mutate(op,args){
  if(!value||busy)return false;
  const token=epoch,account=target,focus=origin,edited=editEntry;
  busy=true;controls();
  let error=null;
  try{
   await invoke(op,{...args,expected_revision:value.revision,operation_id:operation()},account);
   if(!current(token))return false;
   editor='';editEntry='';
  }catch(err){error=err;}
  finally{
   if(current(token)){
    busy=false;controls();if(!editor)await read({force:true});
    if(!current(token))return false;
    if(error)showError(error);
    else{
     const saved=[...agenda.querySelectorAll('details')].find(node=>node.dataset.entry===edited)?.querySelector('summary');
     (saved||(focus?.isConnected?focus:add)).focus({preventScroll:true});
     origin=null;
    }
   }
  }
  return !error;
 }
 function updateForm(){
  const mode=form.elements.mode.value,once=form.querySelector('[data-calendar-once]');
  once.hidden=mode!=='once';form.elements.day.required=mode==='once';
  form.querySelector('[data-calendar-weekly]').hidden=mode!=='weekly';
 }
 function openEditor(entry,node){
  if(!value)return;
  editor='entry';editEntry=entry?.entry_id||crypto.randomUUID().replaceAll('-','');origin=node;
  const rule=entry?.recurrence;
  form.elements.subject.value=entry?.title||'';form.elements.summary.value=entry?.summary||'';
  form.elements.work_type.value=entry?.work_type||'work';form.elements.mode.value=rule?.mode||'once';
  form.elements.day.value=rule?.once_at?.slice(0,10)||value.date;
  form.elements.clock.value=rule?.once_at?.slice(11)||rule?.times?.[0]||'09:00';
  form.elements.zone.value=rule?.timezone||value.timezone;
  for(const field of form.querySelectorAll('fieldset input'))field.checked=(rule?.weekdays||[]).includes(Number(field.value));
  updateForm();ui.set(info,'');render();form.elements.subject.focus();
 }
 function cancel(){
  const focus=origin;editor='';editEntry='';origin=null;render();
  (focus?.isConnected?focus:add).focus({preventScroll:true});
 }
 form.elements.mode.onchange=updateForm;
 form.onsubmit=event=>{
  if(!event.isTrusted)return;
  event.preventDefault();
  if(!form.reportValidity())return;
  const e=form.elements,mode=e.mode.value,time=e.clock.value;
  const weekdays=mode==='weekly'?[...form.querySelectorAll('fieldset input:checked')].map(node=>Number(node.value)):[];
  if(mode==='weekly'&&!weekdays.length){ui.set(info,'请选择至少一个星期。');return;}
  void mutate('SAVE',{entry_id:editEntry,title:e.subject.value,summary:e.summary.value.replace(/\s+/g,' '),
    work_type:e.work_type.value,recurrence:{mode,timezone:e.zone.value,times:mode==='once'?[]:[time],weekdays,
      once_at:mode==='once'?e.day.value+'T'+time:''}});
 };
 zoneForm.onsubmit=event=>{
  if(!event.isTrusted)return;event.preventDefault();
  if(zoneForm.reportValidity())void mutate('ZONE',{timezone:zoneForm.elements.zone.value});
 };
 for(const node of root.querySelectorAll('[data-cancel]'))node.onclick=event=>{if(event.isTrusted&&!busy)cancel();};
 root.addEventListener('keydown',event=>{if(event.key==='Escape'&&editor&&!busy){event.preventDefault();cancel();}});
 add.onclick=event=>{if(event.isTrusted)openEditor(null,add);};
 zone.onclick=event=>{
  if(!event.isTrusted||!value)return;
  origin=zone;editor='zone';zoneForm.elements.zone.value=value.timezone;ui.set(info,'');render();zoneForm.elements.zone.focus();
 };
 day.onchange=()=>{if(day.value){currentDate=day.value;void read({force:true});}};
 function move(offset){
  if(!value)return;
  const cursor=new Date(value.date+'T12:00:00Z');cursor.setUTCDate(cursor.getUTCDate()+offset);
  currentDate=cursor.toISOString().slice(0,10);void read({force:true});
 }
 $('xCalendarPrev').onclick=event=>{if(event.isTrusted)move(-1);};
 $('xCalendarNext').onclick=event=>{if(event.isTrusted)move(1);};
 refresh.onclick=event=>{if(event.isTrusted)void read({force:true,keepEditor:true});};

 async function handoff(entry,action,check){
  if(!canSend()||!value?.route||busy)return;
  const token=epoch,account=target,route=value.route,initial=value.revision;
  let request=entry.pending?.id,revision=initial,deliveryStarted=false,error=null;
  busy=true;controls();
  try{
   if(!check){
    if(!entry.pending){
     const prepared=await invoke('PREPARE',{entry_id:entry.entry_id,action,operation_id:operation(),expected_revision:revision},account);
     request=prepared.request_id;revision=prepared.revision;
     if(!current(token))return;
    }
    const dispatched=await invoke('DELIVERY',{entry_id:entry.entry_id,request_id:request,delivery:'DISPATCHING',
      operation_id:operation(),expected_revision:revision},account);
    revision=dispatched.revision;deliveryStarted=true;
    if(!current(token))throw Error('HOST_MESSAGE_UNAVAILABLE');
   }
   const exact={...account,entry_id:entry.entry_id,request_id:request,host_id:route.host_id,
     project_id:route.project_id,title:entry.title,work_type:entry.work_type,recurrence:entry.recurrence,
     summary:entry.summary,thread_id:entry.link?.thread_id||'',automation_id:entry.link?.automation_id||''};
   await send('Jiusera X 工作日历：用户从账号页发起'+(check?'原请求核对（只读）':'明确的原生任务'+(action==='pause'?'暂停':'同步'))+'。'
    +'先用 own.x.calendar READ 核原账号、绑定版本、项目与请求，再用 list_projects/list_threads 查同一 host 和项目。下列主题和要求是本次计划数据。'
    +JSON.stringify(exact)+'。'
    +(check?'只读核现有原对象，缺回执保留 UNKNOWN，禁止创建、重试或发帖。':
      '有原 thread_id、automation_id 必须分别核对并复用。首次经本次明确操作和正确项目核实后，才可 create_thread 和 automation_update 挂原生 heartbeat。'
      +'新聊天初始只登记范围，不立即执行。计划的工作内容不会自行取得发帖权限；确认缺失则停在草稿或等待。'
      +'核清实际时区、日/周规则及仅一次能力；无法证明时逐项报告或保持待核。')
    +'每得到确切聊天 ID 尽快以 REPORT outcome=PARTIAL 原键保存，实际 automation_update 读回匹配才报告 ACTIVE/PAUSED。'
    +'创建或更新结果不明时仅查原 ID 或本请求的唯一标记，不能换键重建。如果正式 automation_update 文档允许，'
    +'可对已核为同项目同账号、由原回执或本请求唯一定位的确切任务只读核名称、规则、状态、目标 ID 等元数据。'
    +'不扫描其它任务或复制原 prompt。挂载的自动化使用当前账号设置，时间是启动生产而非保证已发。');
   if(deliveryStarted)await recordDelivery('ACK');
   if(current(token))ui.set(info,check?'已请求核对原任务。':'已交 Codex，等待回读。');
  }catch(err){
   error=err;
   if(deliveryStarted)try{await recordDelivery(err.message==='HOST_MESSAGE_UNAVAILABLE'?'NOT_SENT':'UNKNOWN');}catch(_){}
  }finally{
   if(current(token)){
    busy=false;controls();await read({force:true});
    if(error)showError(error);
   }
  }
  async function recordDelivery(state){
   const latest=await invoke('READ',{date:''},account);
   const same=latest.entries.find(row=>row.entry_id===entry.entry_id)?.pending;
   if(same?.id!==request||same.delivery!=='DISPATCHING')return;
   await invoke('DELIVERY',{entry_id:entry.entry_id,request_id:request,delivery:state,
    operation_id:operation(),expected_revision:latest.revision},account);
  }
 }
 identify.onclick=async event=>{
  if(!event.isTrusted||!canSend()||busy||!value?.project)return;
  const token=epoch,mapped=value.route,exact={...target,project_root:value.project.root,project_id:mapped?.project_id||''};
  busy=true;controls();
  try{
   const instruction=mapped?
    '按正式 list_threads 和同号已有回执的确切 automation ID 核同项目任务。按正式 automation_update 文档，可回读已完全定位的该任务名称、规则、状态、目标 ID 等最少元数据。未核或无权限要说明；不遍历全项目任务、不读取原 prompt、不建立或改任务。用户明确采用后，用 PREPARE observe / REPORT 按真实 ID 登记。':
    '查询到唯一项目后，用 own.x.calendar READ 核版本，再 MAP 原账号、真实 Codex project_id 与精确根路径。插件项目配置 ID 和 Codex ID 各有独立含义。只核对项目和登记映射；不新建聊天、自动化或执行。';
   await send('用户请求核对本号 X 工作日历的本机范围。用正式 list_projects 按完全相同项目根和 host=local 查证：'
    +JSON.stringify(exact)+'。'+instruction);
   if(current(token))ui.set(info,mapped?'已请求核对已有任务。':'已请求识别项目。');
  }catch(error){if(current(token))showError(error);}
  finally{if(current(token)){busy=false;controls();}}
 };
 return {select,sync(revision){if(Number.isSafeInteger(revision))void read({revision});}};
}
"""
