"""Read-only summary of the same X configuration used for production."""
from .x_operating_config import QUALITY
import json

HTML = r'''
<section id="xOperatingPanel" class="oa-x-config" aria-labelledby="xConfigHeading">
 <h3 id="xConfigHeading" class="oa-content-heading">生效的内容偏好</h3>
 <p id="xConfigStatus" role="status"></p>
 <dl id="xConfigSummary" class="oa-effective-preferences"></dl>
 <div class="actions">
  <button id="xConnectOwnApplication" type="button" hidden>连接自己的 X 开发者应用</button>
  <button id="xWorkspaceBilling" type="button">账单与余额</button>
 </div>
</section>'''

STYLE = r'''
.oa-effective-preferences{display:grid;grid-template-columns:minmax(86px,max-content) minmax(0,1fr);gap:8px 14px;margin:10px 0;overflow-wrap:anywhere}
.oa-effective-preferences:empty{display:none}
.oa-effective-preferences dt{color:var(--muted);font-size:13px}
.oa-effective-preferences dd{min-inline-size:0;margin:0;white-space:pre-wrap}
#xOperatingPanel{padding:12px 0;border-block-end:1px solid color-mix(in srgb,var(--ink) 14%,transparent)}
#xConfigStatus:empty{display:none}
.oa-native:not(.oa-x-tools) #xSettings :is(.oa-x-production,#xSchedulePanel){display:none}
.oa-native.oa-x-tools #xOperatingPanel{display:none}
'''

SCRIPT = r'''
const OAXOperating={mount(call){
 const section=document.getElementById('xOperatingPanel'),summary=document.getElementById('xConfigSummary');
 const status=document.getElementById('xConfigStatus'),ui=globalThis.OAUI||globalThis.OAPlainUI;
 let row=null,ready=false,epoch=0,visible=false,last='';
 const labels={
  positioning:{topics:'选题',readers:'读者',language:'语言',background:'背景',allowed:'内容范围',excluded:'避开内容',voice:'文风',facts:'事实表述'},
  growth:{methods:'关注方式',reason:'关注理由',custom:'自定义方式',cta:'行动号召'},
  images:{subject:'配图题材',characters:'配图对象',style:'配图风格',aspect_ratio:'图片比例',color:'配图色彩',text_brand:'图文与标识',method:'图片要求'}
 };
 const identity=value=>value?value.connection_id+':'+value.binding_revision:'';
 function render(profile){
   summary.replaceChildren();
   const add=(name,value)=>{
     if(Array.isArray(value))value=value.join('、');
     if(typeof value!=='string'||!value.trim())return;
     const label=document.createElement('dt'),body=document.createElement('dd');
     ui.set(label,name);const chars=Array.from(value.trim());
     body.textContent=chars.slice(0,140).join('')+(chars.length>140?'…':'');
     summary.append(label,body);
   };
   if(profile){
     for(const [group,fields] of Object.entries(labels))
       for(const [key,label] of Object.entries(fields)){
         const value=profile[group]?.[key];
         if(group!=='images'||key!=='method'||value!==__DEFAULT_METHOD__)add(label,value);
       }
     const columns=(profile.columns||[]).map(item=>[item.time,item.name,item.purpose].filter(Boolean).join(' · '));
     if(columns.length)add('栏目',columns.join('\n'));
     add('素材',profile.materials);add('其他偏好',profile.notes);
   }
   ui.set(status,summary.children.length?'':'还没有为这个号设定内容偏好，可以在对话里告诉 Codex。');
 }
 async function load(){
   const id=identity(row);
   if(!visible||!ready||!id||last===id)return;
   last=id;const token=++epoch,cid=row.connection_id;
   summary.replaceChildren();ui.set(status,'正在读取本号偏好…');
   try{
     const result=await call('X_CONFIG_READ',{connection_id:cid}),value=result?.structuredContent;
     if(token!==epoch||identity(row)!==id)return;
     if(result?.isError||value?.connection_id!==cid)throw Error('CONFIG_UNAVAILABLE');
     render(value.configuration?.profile);
   }catch(_){if(token===epoch)ui.set(status,'暂时无法读取本号偏好。');}
 }
 return {
   ready(value){ready=value;void load();},
   target(value){if(identity(row)!==identity(value)){epoch++;last='';summary.replaceChildren();}
     row=value;void load();},
   shown(value){if(!value){if(visible){epoch++;last='';}visible=false;return;}
     visible=true;void load();},
   dispose(){ready=false;visible=false;epoch++;}
 };
}};
'''.replace('__DEFAULT_METHOD__',json.dumps(QUALITY,ensure_ascii=False))
