"""Ark file browser inside the existing Jiusera asset workspace."""

HTML = '''
<section id="arkAssets" aria-label="方舟资产" hidden>
 <div class="ark-tools"><label>地区<select id="arkAssetRegion"><option value="cn-beijing">北京 · 火山方舟</option><option value="ap-southeast-1">新加坡 · ModelArk</option></select></label>
 <label>内容<select id="arkAssetKind"><option value="files">托管文件</option><option value="tasks">视频任务</option></select></label>
 <button id="arkAssetReload" type="button">刷新</button></div>
 <p id="arkAssetStatus" role="status"></p>
 <div class="ark-columns">
  <div><ol id="arkAssetRows"></ol><div class="ark-tools"><button id="arkAssetNext" type="button" hidden>下一页</button></div></div>
  <div><div id="arkAssetDetail" aria-live="polite"></div>
   <form id="arkAssetUpload">
    <label>项目<select id="arkAssetProject"></select></label>
    <label>项目内文件路径<input id="arkAssetPath" autocomplete="off" required></label>
    <div class="ark-tools"><button id="arkInspect" type="submit">检查文件</button><button id="arkStage" type="button" hidden>上传到方舟</button><button id="arkOperationStatus" type="button" hidden>查看原上传</button></div>
    <p id="arkUploadStatus" role="status"></p>
   </form>
  </div>
 </div>
 <dialog id="arkAssetConfirm"><form method="dialog"><p id="arkConfirmText"></p><div class="ark-tools">
  <button value="dismiss" autofocus>返回</button><button value="apply">确认</button>
 </div></form></dialog>
</section>
'''

STYLE = '''
#arkAssets{flex:1 1 0;min-width:0;min-height:0;overflow:auto}
#directorAssetKinds .ark-entry{align-self:start;margin-block:6px;min-height:36px;display:inline-flex;align-items:center}
#arkAssets .ark-tools{display:flex;align-items:end;flex-wrap:wrap;gap:8px}
#arkAssets label{display:grid;gap:4px;min-width:0}
#arkAssets button,#arkAssets input,#arkAssets select{min-height:36px;max-width:100%}
#arkAssets input,#arkAssetUpload select{width:100%;box-sizing:border-box}
#arkAssets .ark-columns{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
#arkAssets .ark-columns>div{min-width:0}
#arkAssetRows{list-style:none;margin:0;padding:0}
#arkAssetRows button{display:block;text-align:start;width:100%;overflow-wrap:anywhere}
#arkAssetRows li+li{margin-top:4px}
#arkAssetDetail,#arkAssetUpload{overflow-wrap:anywhere}
#arkAssetUpload{display:grid;gap:8px;margin-top:12px}
#arkAssetUpload[hidden]{display:none}
#arkAssetDetail h2{font-size:1rem;margin:0 0 .4em}
#arkAssetDetail dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 12px}
#arkAssetDetail dd{margin:0}
#arkAssets p{margin:.5em 0}
#arkAssets button:focus-visible,#arkAssets select:focus-visible,#arkAssets input:focus-visible{outline:2px solid var(--wb-focus,var(--accent))}
@media(max-width:700px){#arkAssets .ark-columns{grid-template-columns:minmax(0,1fr)}}
'''

SCRIPT = r'''
function OAArkAssets(call){
  const $=id=>document.getElementById(id), root=$('arkAssets'), region=$('arkAssetRegion'), kind=$('arkAssetKind');
  const rows=$('arkAssetRows'), detail=$('arkAssetDetail'), form=$('arkAssetUpload'), status=$('arkAssetStatus');
  const project=$('arkAssetProject'), path=$('arkAssetPath'), upload=$('arkStage'), original=$('arkOperationStatus'), message=$('arkUploadStatus');
  const next=$('arkAssetNext'), confirm=$('arkAssetConfirm');
  const labels={ACTIVE:'可用',PROCESSING:'处理中',FAILED:'处理失败',EXPIRED:'已过期',NOT_FOUND:'找不到原记录',QUEUED:'排队中',RUNNING:'生成中',
    SUCCEEDED:'已完成',CANCELLED:'已取消',UPLOAD_UNKNOWN:'上传结果未知',UPLOAD_REJECTED:'上传被拒绝',SOURCE_ALREADY_REGISTERED:'已有原上传',
    ACCEPTED_UNVERIFIED:'已受理，待查回',RECORD_ABSENT:'原记录已不在',UNVERIFIED:'结果未证实',SOURCE_CHANGED:'原状态已变化',
    PROVIDER_REJECTED:'方舟拒绝',OPERATION_NOT_REGISTERED:'未登记',ORIGINAL_CANCEL_UNVERIFIED:'请先查原取消结果'};
  let epoch=0, selection=0, selected=null, staged=null, pending=null, page=1, cursor=null, operation=null;
  const visible=stamp=>stamp===epoch&&!root.hidden;
  const run=(action,args={})=>call('video.ark.management',{region:region.value,action,...args});
  const name=row=>row.filename||row.file_id||row.provider_task_id;
  const tag=(type,text)=>{const node=document.createElement(type);node.textContent=text;return node;};
  const errorText=err=>err?.message||'操作未完成';
  function invalidateSource(){
    staged=null;pending=null;upload.hidden=true;original.hidden=true;message.textContent='';
  }
  const storageKey=(area,id)=>'jiusera.ark.upload.'+area+'.'+id;
  function restoreOriginal(){
    if(kind.value!=='files'||!project.value)return;
    try{
      const key=localStorage.getItem(storageKey(region.value,project.value));
      if(key){pending={project_id:project.value,operation_id:key};original.hidden=false;}
    }catch(_){}
  }
  function updateProject(){
    invalidateSource();
    if(selected)void openRow(selected);
    restoreOriginal();
  }
  function time(value){return new Date(value*1000).toLocaleString();}
  function button(caption,handler){
    const b=tag('button',caption);b.type='button';b.onclick=handler;return b;
  }
  function paintDetail(row){
    selected=row;
    const heading=tag('h2',name(row)), list=document.createElement('dl');
    for(const [key,value] of [['状态',labels[row.state]||row.state],['文件编号',row.file_id],['任务编号',row.provider_task_id],
      ['模型',row.model],['规格',row.resolution],['用途',row.purpose],['字节',row.bytes],['到期',row.expire_at?time(row.expire_at):null],
      ['用量',row.usage?.completion_tokens]]){
      if(value!=null)list.append(tag('dt',key),tag('dd',value));
    }
    detail.replaceChildren(heading,list);
    if(!project.value||!row.managed_in_project)return;
    const cmd=row.file_id?(row.state==='ACTIVE'?'delete_file':null):
      row.state==='QUEUED'?'cancel_task':['SUCCEEDED','FAILED','CANCELLED','EXPIRED'].includes(row.state)?'delete_task':null;
    if(cmd)detail.append(button(cmd==='cancel_task'?'取消排队':'删除云端记录',()=>ask(cmd,row)));
    if(row.file_id&&row.state==='EXPIRED')detail.append(tag('p','要恢复，请检查项目里的原文件，再上传为新文件。'));
  }
  function ask(action,row){
    operation={action,row,region:region.value,project:project.value,epoch,selection};
    $('arkConfirmText').textContent=action==='cancel_task'?
      '取消此排队任务？如果它在提交前已结束，方舟可能删除云端任务记录。':
      '删除这条云端记录？已保存到本机的文件会保留。';
    confirm.returnValue='';
    confirm.showModal();
  }
  confirm.onclose=async()=>{
    const request=operation;operation=null;
    if(!request||confirm.returnValue!=='apply'||request.region!==region.value||request.project!==project.value
        ||!visible(request.epoch)||request.selection!==selection)return;
    const {action,row}=request;
    const ref=row.file_id?{file_id:row.file_id}:{provider_task_id:row.provider_task_id};
    const args={...ref,project_id:project.value};
    const show=result=>{
      if(!visible(request.epoch)||request.selection!==selection)return;
      if(['CANCELLED','RECORD_ABSENT','ACCEPTED_UNVERIFIED','UNVERIFIED'].includes(result.state)){
        paintDetail({...row,state:result.state});
        const item=Array.from(rows.querySelectorAll('button')).find(b=>b.dataset.object===(row.file_id||row.provider_task_id));
        if(item&&['CANCELLED','RECORD_ABSENT'].includes(result.state))
          item.textContent=name(row)+' · '+labels[result.state];
      }else detail.append(tag('p',labels[result.state]||result.state));
      detail.querySelectorAll('button').forEach(x=>x.remove());
      if(['ACCEPTED_UNVERIFIED','UNVERIFIED'].includes(result.state))detail.append(button('查看原操作',async()=>{
        try{show(await run('removal_status',{...args,operation:action}));}
        catch(error){if(visible(request.epoch))status.textContent=errorText(error);}
      }));
    };
    try{show(await run(action,{...args,confirm:true,...(action==='cancel_task'?{accept_terminal_deletion:true}:{})}));}
    catch(error){if(visible(request.epoch))status.textContent=errorText(error);}
  };
  async function openRow(row){
    const stamp=epoch, chosen=++selection;
    invalidateSource();
    detail.replaceChildren(tag('p','读取详情…'));
    try{
      const scope=project.value?{project_id:project.value}:{};
      const value=await (row.file_id?run('file_detail',{...scope,file_id:row.file_id}):run('task_detail',{...scope,provider_task_id:row.provider_task_id}));
      if(visible(stamp)&&chosen===selection)paintDetail(value);
    }catch(error){if(visible(stamp)&&chosen===selection)detail.replaceChildren(tag('p',errorText(error)));}
  }
  async function list(more=false){
    const stamp=++epoch, files=kind.value==='files';
    if(!more){rows.replaceChildren();page=1;cursor=null;}
    selection++;selected=null;detail.replaceChildren();invalidateSource();
    next.hidden=true;form.hidden=false;
    $('arkInspect').hidden=!files;path.closest('label').hidden=!files;
    restoreOriginal();
    status.textContent='读取中…';
    if(!files&&more)page++;
    try{
      const result=await (files?run('list_files',{limit:20,...(cursor?{after:cursor}:{})}):
        call('video.ark.generation.list',{region:region.value,page,page_size:20}));
      if(!visible(stamp))return;
      if(!Array.isArray(result.items))throw Error(result.error||labels[result.state]||result.state);
      for(const row of result.items){
        const item=document.createElement('li'), control=button(name(row)+' · '+(labels[row.state]||row.state),()=>openRow(row));
        control.dataset.object=row.file_id||row.provider_task_id;
        item.append(control);rows.append(item);
      }
      cursor=result.next_after||null;
      next.hidden=files?!cursor:rows.children.length>=result.total||!result.items.length;
      status.textContent=rows.children.length?'':'暂无记录';
    }catch(error){if(visible(stamp)){status.textContent=errorText(error);if(!files&&more)page--;}}
  }
  form.onsubmit=async event=>{
    event.preventDefault();
    if(kind.value!=='files')return;
    const stamp=epoch, chosen=selection, args={project_id:project.value,path:path.value.trim()};
    invalidateSource();message.textContent='检查中…';
    try{
      const facts=await run('inspect_local',args);
      if(!visible(stamp)||chosen!==selection||args.project_id!==project.value||args.path!==path.value.trim())return;
      const replacement=selected?.state==='EXPIRED'&&selected.managed_in_project?selected.file_id:null;
      staged={...args,source_sha256:facts.source_sha256};
      if(replacement)staged.replace_expired=replacement;
      message.textContent=facts.filename+' · '+facts.bytes+' 字节';
      upload.textContent=replacement?'恢复到新文件':'上传到方舟';upload.hidden=false;
    }catch(error){if(visible(stamp)&&chosen===selection)message.textContent=errorText(error);}
  };
  function uploadResult(value,args){
    message.textContent=labels[value.state]||value.state;
    pending={project_id:args.project_id,operation_id:value.operation_id||args.operation_id};original.hidden=false;
    try{localStorage.setItem(storageKey(region.value,args.project_id),pending.operation_id);}catch(_){}
    if(value.file_id)paintDetail(value);
  }
  upload.onclick=async()=>{
    if(!staged||upload.disabled)return;
    const stamp=epoch, chosen=selection, args={...staged,confirm:true,operation_id:'ark-file-'+crypto.randomUUID()};
    pending={project_id:args.project_id,operation_id:args.operation_id};original.hidden=false;
    try{localStorage.setItem(storageKey(region.value,args.project_id),args.operation_id);}catch(_){}
    upload.disabled=true;message.textContent='上传中…';
    try{const value=await run('upload_file',args);if(visible(stamp)&&chosen===selection){uploadResult(value,args);upload.hidden=true;}}
    catch(error){if(visible(stamp)&&chosen===selection)message.textContent=errorText(error);}
    finally{upload.disabled=false;}
  };
  original.onclick=async()=>{
    if(!pending)return;
    const stamp=epoch, args=pending;
    try{const value=await run('upload_status',args);if(visible(stamp)&&pending===args)uploadResult(value,args);}
    catch(error){if(visible(stamp))message.textContent=errorText(error);}
  };
  path.oninput=invalidateSource;project.onchange=updateProject;
  region.onchange=kind.onchange=$('arkAssetReload').onclick=()=>list();
  next.onclick=()=>list(true);
  return {
    open(){
      root.hidden=false;
      void list();
      call('wce.ui.projects.action',{operation:'CATALOG',arguments:{}}).then(result=>{
        if(root.hidden)return;
        const previous=project.value;
        project.replaceChildren(...(result.projects||[]).map(row=>new Option(row.name,row.id)));
        if(Array.from(project.options).some(o=>o.value===previous))project.value=previous;
        restoreOriginal();
      }).catch(()=>{});
    },
    close(){epoch++;selection++;root.hidden=true;if(confirm.open)confirm.close();}
  };
}
'''
