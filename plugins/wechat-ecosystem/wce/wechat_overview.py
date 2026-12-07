"""Read-only cross-account WeChat editorial home."""

HTML = '''
<section id="wechatAllHome" aria-label="全部公众号" hidden>
  <section class="wx-issue-news" aria-label="近期发表">
   <p id="wxAllOverviewNote" role="status">暂无可展示的已发表图文</p>
   <ol id="wxAllFeatured"></ol>
   <section id="wxAllUpdates" aria-labelledby="wxAllUpdatesTitle" hidden>
    <header><h3 id="wxAllUpdatesTitle">更多图文</h3><button id="wxAllShowMore" type="button" hidden>继续浏览</button></header>
    <ol id="wxAllRecent"></ol>
   </section>
  </section>
</section>
'''

STYLE = '''
#wechatAllHome,#wxHomeData{
 min-width:0;min-height:0;align-content:start
}
#wechatAllHome{container-type:inline-size;overflow:auto;overscroll-behavior:contain;
 padding:5px 7px 20px;box-sizing:border-box}
body.oa-management.oa-native.oa-wechat-overview #wechatWorkspaceMain #wechatAllHome{inline-size:100%;margin-inline:0}
#wechatAllHome h2,#wechatAllHome h3,#wechatAllHome p,#wechatAllHome ol{margin:0}
#wechatAllHome :is(p:empty,[hidden]){display:none!important}
.wx-issue-news{min-width:0}
#wechatAllHome #wxAllOverviewNote{color:var(--muted);font-size:13px;padding-block:8px}
#wxAllFeatured,#wxAllRecent{padding:0;list-style:none}
#wxAllFeatured{display:grid;grid-template-columns:minmax(0,1fr);align-items:start;gap:12px}
#wxAllFeatured:has(>li:nth-child(2)){grid-template-columns:minmax(0,2.35fr) minmax(0,1fr)}
.wx-issue-feature,.wx-issue-update{position:relative;isolation:isolate;min-width:0;border-radius:13px;
 overflow:hidden}
.wx-issue-feature{display:grid;align-content:end;aspect-ratio:1;min-height:0;background:#243430;color:#fff}
.wx-issue-feature:first-child{aspect-ratio:2.35}
.wx-issue-cover{position:relative;display:block;overflow:hidden;width:100%;min-height:0;aspect-ratio:1;
 background:color-mix(in srgb,var(--ink) 7%,var(--oh-surface,var(--surface)))}
.wx-issue-cover[data-cover-selection="placeholder"]{
 background:linear-gradient(150deg,color-mix(in srgb,var(--wb-active,var(--accent)) 12%,var(--oh-surface,var(--surface))),
 var(--oh-surface,var(--surface)))}
.wx-issue-feature .wx-issue-cover{position:absolute;inset:0;aspect-ratio:auto}
.wx-issue-feature .wx-issue-cover::after{position:absolute;content:"";inset:0;
 background:linear-gradient(0deg,#101d21f5,#101d219c 23%,#101d2133 53%,transparent 77%)}
.wx-issue-feature .wx-issue-cover[data-cover-selection="placeholder"]{
 background:linear-gradient(135deg,#546b64,#293e3b 69%,#243430)}
.wx-overview-cover{display:block;width:100%;height:100%;object-fit:cover}
.wx-issue-feature:first-child .wx-overview-cover{object-position:62% 50%}
.wx-issue-cover[data-cover-selection="left"] .wx-overview-cover{object-position:left center}
.wx-issue-cover[data-cover-selection="saved-crop"] .wx-overview-cover{position:absolute;max-width:none;height:auto}
.wx-overview-copy{display:grid;align-content:start;gap:5px;min-width:0;padding:11px 12px}
.wx-issue-feature .wx-overview-copy{z-index:1;padding:8px clamp(11px,1.55cqw,20px) clamp(10px,1.65cqw,20px);gap:5px}
.wx-issue-meta{display:flex;align-items:baseline;gap:4px 8px;flex-wrap:wrap;font-size:11px;line-height:1.4;color:var(--muted)}
.wx-issue-meta time{font-size:10px;white-space:nowrap}
.wx-issue-meta time:empty{display:none}
.wx-issue-source{color:var(--wb-active,var(--accent));font-weight:700;overflow-wrap:anywhere}
.wx-issue-digest{color:var(--muted);font-size:12px;line-height:1.43;overflow-wrap:anywhere;
 display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
.oa-native #wechatAllHome :is(.wx-overview-title,.wx-overview-secondary){
 background:none!important;box-shadow:none!important;border:0;padding:0;text-align:start;justify-content:start;color:var(--ink);
 min-height:0;white-space:normal;overflow-wrap:anywhere;display:block;line-height:1.3;border-radius:0}
.oa-native #wechatAllHome .wx-overview-title{font-size:14px;font-weight:690}
.oa-native #wechatAllHome .wx-issue-feature .wx-overview-title{font-size:clamp(16px,2.5cqw,24px);font-weight:740;text-wrap:pretty}
.oa-native #wechatAllHome .wx-issue-feature:first-child .wx-overview-title{font-size:clamp(17px,3.6cqw,37px);line-height:1.13;letter-spacing:-.035em}
#wechatWorkspaceMain #wechatAllHome .wx-issue-feature :is(.wx-overview-title,.wx-overview-secondary),
 .wx-issue-feature :is(.wx-issue-source,.wx-issue-meta,.wx-issue-digest){color:#f9f8f3}
.wx-overview-title::after{content:"";position:absolute;inset:0;z-index:1}
#wechatWorkspaceMain #wechatAllHome .wx-overview-title:focus{outline:none}
#wechatWorkspaceMain #wechatAllHome .wx-overview-title:focus-visible{
 text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:4px
}
.oa-native #wechatAllHome .wx-overview-secondary{position:relative;z-index:2;justify-self:start;font-size:11px;color:var(--muted);min-height:24px}
#wxAllUpdates{margin-block-start:14px}
#wxAllUpdates>header{display:flex;align-items:center;justify-content:space-between;gap:6px;margin-block-end:8px}
#wxAllUpdatesTitle{font-size:15px;font-weight:700}
#wxAllRecent{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 11px}
.wx-issue-update{display:grid;grid-template-columns:53px minmax(0,1fr) auto;min-height:71px;
 padding:1px 11px 1px 9px;align-items:center;
 background:color-mix(in srgb,var(--ink) 3.5%,var(--oh-surface,var(--surface)))}
.wx-issue-update .wx-overview-copy{padding:9px 10px;gap:3px}
.wx-issue-update .wx-issue-cover{border-radius:7px}
.wx-issue-metrics{display:grid;gap:3px;color:var(--muted);font-size:11px;line-height:1.25;
 font-variant-numeric:tabular-nums;min-inline-size:53px;max-inline-size:78px;margin:0}
.wx-issue-metrics>div{display:grid;grid-template-columns:auto 1fr;gap:4px;text-align:end}
.wx-issue-metrics :is(dt,dd){margin:0}
.wx-issue-metrics dd{overflow-wrap:anywhere;color:var(--ink);font-weight:650}
.wx-issue-metrics [data-missing]{color:var(--muted);font-weight:400}
@media (any-hover:hover) and (any-pointer:fine) and (prefers-reduced-motion:no-preference){
 body.oa-management.oa-native.oa-wechat-overview #wechatWorkspaceMain{overflow:visible}
 body.oa-management.oa-native.oa-wechat-overview #wechatWorkspaceMain #wechatAllHome{
  inline-size:calc(100% + 28px);margin-inline:-14px;padding-inline:21px
 }
 body.oa-wechat-overview #wechatAllHome :is(.wx-issue-feature,.wx-issue-update,.wx-recommendation-card){
  transition:transform 135ms ease-out
 }
 body.oa-wechat-overview #wechatAllHome :is(.wx-issue-feature,.wx-issue-update,.wx-recommendation-card)[data-card-press-rest]{
  transform:none;transition:none
 }
}
.oa-native #wechatAllHome #wxAllShowMore{min-height:29px;border-radius:7px;padding:2px 8px}
#wechatWorkspaceMain #wechatAllHome :is(.wx-issue-feature,.wx-issue-update){backface-visibility:hidden}
#wechatWorkspaceMain #wechatAllHome :is(.wx-issue-feature,.wx-issue-update)>.jiu-card-motion-face{display:none}
#wechatWorkspaceMain #wechatAllHome :is(.wx-issue-feature,.wx-issue-update)[data-card-hover]{
 z-index:2;
 box-shadow:0 9px 23px -12px color-mix(in srgb,var(--ink) 55%,transparent),
   0 -6px 17px -11px color-mix(in srgb,var(--oh-highlight,white) 80%,transparent)!important
}
@container (max-width:660px){
}
@container (max-width:535px){
 #wxAllFeatured:has(>li:nth-child(2)),#wxAllRecent{grid-template-columns:minmax(0,1fr)}
 .wx-issue-feature .wx-issue-digest{display:none}
 .wx-issue-update .wx-overview-copy{min-height:51px;align-content:center}
}

'''

SCRIPT = r'''
function OAWechatOverview(readPublished,displayName,open,bindContext){
 const $=id=>document.getElementById(id),ui=OAUI,node=tag=>document.createElement(tag);
 let scope=null,run=0,report=null,visibleUpdates=6;
 const accountReports=new Map();
 const id=row=>JSON.stringify([row.connection_id,row.binding_revision,row.component_grant?.generation,row.component_grant?.state,row.component_grant?.permissions,row.state,displayName(row)]);
 const date=seconds=>Number.isFinite(seconds)&&seconds>0?new Intl.DateTimeFormat(document.documentElement.lang,
   {month:'short',day:'numeric',timeZone:'Asia/Shanghai'}).format(seconds*1000):'';
 const direct=row=>row.binding_provider!=='WECHAT_THIRD_PARTY';
 const active=row=>row.component_grant?.state==='ACTIVE';
 function suffix(row,rows){
   const label=displayName(row)||row.label||row.account_id;
   return rows.filter(other=>displayName(other)===displayName(row)).length>1?
     label+' · '+(row.account_id||row.connection_id).slice(-8):label;
 }
 async function releases(row,current){
   const managed=active(row)&&row.component_grant.permissions?.includes(7);
   if(!managed&&!direct(row))return null;
   const reply=await readPublished(managed,
     {connection_id:row.connection_id,offset:0,...(managed?{}:{count:20})},current);
   const result=reply?.structuredContent;
   if(managed&&(['GRANT_CHANGED','WORKSPACE_ACCESS_DENIED','WORKSPACE_AUTH_REQUIRED'].includes(result?.state)||
       [401,403].includes(result?.http_status)||result?.state==='OBSERVED'&&
       (result.connection_id!==row.connection_id||result.grant_generation!==row.component_grant.generation)))return null;
   if(reply?.isError||!Array.isArray(result?.items)||result.error_code!==undefined||managed&&result.state!=='OBSERVED')
     throw Error('WECHAT_READ_UNAVAILABLE');
   if(result.items.length&&!result.items.some(group=>wechatPublishedArticleId(group.article_id)))
     throw Error('WECHAT_READ_UNAVAILABLE');
   return result.items.slice(0,20).filter(group=>wechatPublishedArticleId(group.article_id))
     .map(group=>({row,managed,ref:group.article_id,entries:(managed?group.articles:group.content?.news_item)||[],
       published:group.published_at,updated:group.update_time}));
 }
 function button(className,label,action){
   const result=node('button');result.type='button';result.className=className;result.textContent=label;result.onclick=action;return result;
 }
 const accountKey=group=>group.row.connection_id;
 const coverFor=article=>wechatHomeCoverURL(article?.cover_url)||wechatHomeCoverURL(article?.thumb_url);
 function articleCover(item,article,lead){
   const frame=node('div'),image=node('img'),source=coverFor(article),thumb=wechatHomeCoverURL(article?.thumb_url);
   frame.className='wx-issue-cover';frame.setAttribute('aria-hidden','true');
   image.className='wx-overview-cover';image.alt='';image.referrerPolicy='no-referrer';
   const missing=()=>{
     image.remove();frame.dataset.coverSelection='placeholder';item.setAttribute('data-cover-missing','');
   };
   if(!source){missing();return frame;}
   // Where both renditions are supplied, use the thumbnail only if it is already square.
   let candidate=!lead&&thumb&&thumb!==source?thumb:source;
   image.addEventListener('error',()=>{
     if(candidate===source){missing();return;}
     candidate=source;image.src=source;
   });
   image.addEventListener('load',()=>{
     const width=image.naturalWidth,height=image.naturalHeight;
     if(lead){frame.dataset.coverSelection='landscape';return;}
     if(width===height){frame.dataset.coverSelection='square';return;}
     if(candidate!==source){candidate=source;image.src=source;return;}
     const crops=article?.cover_info?.crop_percent_list;
     const crop=Array.isArray(crops)&&crops.find(row=>row?.ratio==='1_1');
     if(crop){
       const coords=['x1','y1','x2','y2'].map(key=>crop[key]);
       if(coords.every(value=>(typeof value==='string'||typeof value==='number')&&
         /^(?:0(?:\.\d{1,12})?|1(?:\.0{1,12})?)$/.test(value))){
         const [left,top,right,bottom]=coords.map(Number);
         const cropWidth=(right-left)*width,cropHeight=(bottom-top)*height;
         const side=Math.min(cropWidth,cropHeight);
         if(side>=1&&Math.abs(cropWidth-cropHeight)<=1){
           frame.dataset.coverSelection='saved-crop';
           image.style.width=`${100*width/side}%`;
           image.style.left=`${-100*((left+right)*width/2-side/2)/side}%`;
           image.style.top=`${-100*((top+bottom)*height/2-side/2)/side}%`;
           return;
         }
       }
     }
     frame.dataset.coverSelection='left';
   });
   frame.dataset.coverSelection=lead?'landscape':'left';
   frame.append(image);image.src=candidate;
   return frame;
 }
 function story(group,rows,featured,lead=false){
   const item=node('li'),copy=node('div'),meta=node('div'),source=node('span'),stamp=node('time'),main=group.entries[0];
   item.className=featured?'wx-issue-feature':'wx-issue-update';copy.className='wx-overview-copy';
   meta.className='wx-issue-meta';source.className='wx-issue-source';
   ui.raw(source,suffix(group.row,rows));
   const when=date(group.published||group.updated);
   if(when){ui.raw(stamp,when);ui.attr(stamp,'title',group.published?'发表于 {0}':'组更新于 {0}',when);}
   meta.append(source,stamp);
   const select=index=>()=>open(group.row,'articles',{id:group.ref,index,managed:group.managed});
   item.append(articleCover(item,main,lead));
   const primary=button('wx-overview-title',main?.title||ui.message('查看已发表图文组'),select(main?0:null));
   copy.append(meta,primary);
   if(featured&&typeof main?.digest==='string'&&main.digest.trim()){
     const digest=node('p');digest.className='wx-issue-digest';digest.textContent=main.digest.trim();copy.append(digest);
   }
   if(featured&&group.entries.length>1)copy.append(button('wx-overview-secondary',
     ui.format('查看本组 {0} 篇',[group.entries.length]),select(null)));
   bindContext?.(item,primary,()=>[
     {label:ui.format('查看文章'),run:select(main?0:null)},
     ...(group.entries.length>1?[{label:ui.format('查看已发表图文组'),run:select(null)}]:[])
   ]);
   item.append(copy);
   if(!featured){
     const metrics=node('dl');metrics.className='wx-issue-metrics';
     const format=new Intl.NumberFormat(document.documentElement.lang);
     for(const [field,label] of [['read_user','阅读'],['share_user','分享']]){
       const line=node('div'),term=node('dt'),value=node('dd'),count=main?.[field];
       ui.set(term,label);
       if(main?.deleted!==true&&main?.is_deleted!==true&&Number.isSafeInteger(count)&&count>=0)ui.raw(value,format.format(count));
       else{value.dataset.missing='';ui.raw(value,'—');ui.attr(value,'title','未返回');}
       line.append(term,value);metrics.append(line);
     }
     item.append(metrics);
   }
   return item;
 }
 function roundRobin(groups){
   const queues=new Map(),ordered=[];
   for(const group of groups){
     const owner=accountKey(group);
     if(!queues.has(owner))queues.set(owner,[]);
     queues.get(owner).push(group);
   }
   while(ordered.length<groups.length)
     for(const queue of queues.values())if(queue.length)ordered.push(queue.shift());
   return ordered;
 }
 function paint(){
   if(!report)return;
   const {rows,results}=report;
   const groups=results.flatMap(slot=>slot.value||[]).sort((a,b)=>(b.published||b.updated||0)-(a.published||a.updated||0));
   const lead=groups.find(group=>coverFor(group.entries[0]))||groups[0];
   const others=lead?groups.filter(group=>group!==lead):[];
   const peer=others.find(group=>accountKey(group)!==accountKey(lead)&&coverFor(group.entries[0]))||
     others.find(group=>accountKey(group)!==accountKey(lead))||others[0];
   const features=[lead,peer].filter(Boolean);
   const note=$('wxAllOverviewNote');
   note.hidden=features.length>0;
   if(!note.hidden)ui.set(note,results.some(slot=>slot.pending)?'正在读取近期发表…':'暂无可展示的已发表图文');
   $('wxAllFeatured').replaceChildren(...features.map((group,index)=>story(group,rows,true,index===0)));
   const updates=roundRobin(groups.filter(group=>!features.includes(group)));
   const list=$('wxAllRecent'),shown=updates.slice(0,visibleUpdates);
   list.replaceChildren(...shown.map(group=>story(group,rows,false)));
   $('wxAllUpdates').hidden=!updates.length;
   const more=$('wxAllShowMore');
   more.hidden=updates.length<=visibleUpdates;
   more.onclick=()=>{
     visibleUpdates+=4;paint();
     list.children[shown.length]?.querySelector('button')?.focus();
   };
 }
 ui.onChange(paint);
 function collect(row,slot){
   if(slot.pending)return slot.pending;
   const current=()=>accountReports.get(id(row))===slot;
   slot.pending=releases(row,current).then(value=>{
     if(current())slot.value=value;
   }).catch(()=>{}).finally(()=>{
     slot.at=Date.now();slot.pending=null;
     if(report?.results.includes(slot))paint();
   });
   return slot.pending;
 }
 let localCatalogueOnly=false;
 function target(rows,refresh=false,localOnly=false){
   const key=rows===null?null:JSON.stringify(rows.map(id));
   if(scope===key&&!refresh&&(localOnly||!localCatalogueOnly))return;
   localCatalogueOnly=localOnly;
   if(scope!==key)visibleUpdates=6;
   scope=key;const issued=++run;
   if(rows===null){
     report={rows:[],results:[]};paint();report=null;return;
   }
   const wanted=new Set(rows.map(id));
   for(const identity of accountReports.keys())if(!wanted.has(identity))accountReports.delete(identity);
   const queued=[],results=rows.map(row=>{
     const identity=id(row);
     let slot=accountReports.get(identity);
     if(!slot){
       slot={value:null,at:0,pending:null};accountReports.set(identity,slot);
     }
     if(!localOnly&&(refresh||!slot.pending&&Date.now()-slot.at>=60000))queued.push([row,slot]);
     return slot;
   });
   report={rows,results};paint();
   if(!queued.length)return;
   let cursor=0;
   const worker=async()=>{
     while(issued===run&&cursor<queued.length){
       const [row,slot]=queued[cursor++];
       await collect(row,slot);
     }
   };
   void Promise.all(Array.from({length:Math.min(queued.length,3)},worker));
 }
 return {target,unavailable(){
   target(null);
   ui.set($('wxAllOverviewNote'),'暂时无法读取近期发表');
 }};
}

'''
