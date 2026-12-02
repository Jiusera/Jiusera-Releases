"""Read-only cross-account WeChat editorial home and bundled recommendations."""

HTML = '''
<section id="wechatAllHome" aria-label="全部公众号" hidden>
 <div class="wx-issue-grid">
  <section class="wx-issue-news" aria-label="近期发表">
   <p id="wxAllRecentState" role="status">正在读取公众号…</p>
   <ol id="wxAllFeatured"></ol>
   <section id="wxAllUpdates" aria-labelledby="wxAllUpdatesTitle" hidden>
    <header><h3 id="wxAllUpdatesTitle">更多图文</h3><button id="wxAllShowMore" type="button" hidden>继续浏览</button></header>
    <ol id="wxAllRecent"></ol>
   </section>
  </section>
  <aside class="wx-issue-extras" aria-label="精选能力">
   <div id="wxAllRecommendationsSlot"></div>
   <section class="wx-issue-concept" aria-labelledby="wxIssueConceptTitle">
    <div class="wx-issue-browser" aria-hidden="true">
     <div class="wx-issue-browser-bar"><i></i><i></i><i></i><span></span></div>
     <div class="wx-issue-browser-body"><span></span><span><i></i><i></i><i></i></span><b>↗</b></div>
    </div>
    <div><p>概念预告</p><h3 id="wxIssueConceptTitle">OpenAhoy 浏览器扩展</h3>
    <p>从网页选取灵感，带回创作工作台。</p></div>
   </section>
  </aside>
 </div>
</section>
<aside id="wxRecommendations" aria-label="Jiusera 官方推荐" hidden>
 <button id="wxRecommendationLead" type="button" class="wx-recommendation-card">
  <img alt=""><span><small class="wx-promo-caption">Jiusera · 模板示例</small>
   <small class="wx-promo-label">公众号模板</small><strong>灵感手记</strong>
   <span class="wx-promo-detail">把一段灵感写成一篇图文</span><span>预览模板 ↗</span></span>
 </button>
</aside>
<dialog id="wxRecommendationDialog" aria-labelledby="wxRecommendationDialogTitle">
 <header><h2 id="wxRecommendationDialogTitle"></h2><button id="wxRecommendationClose" type="button">关闭</button></header>
 <div id="wxRecommendationDialogBody"></div>
 <div id="wxRecommendationDialogActions" class="actions"></div>
</dialog>
'''

STYLE = '''
#wechatAllHome,#wxHomeData{
 --wx-summary-rule:color-mix(in srgb,var(--ink) 14%,transparent);
 min-width:0;min-height:0;align-content:start
}
#wechatAllHome{container-type:inline-size;overflow:auto;overscroll-behavior:contain;
 padding:5px 7px 20px;box-sizing:border-box}
body.oa-management.oa-native.oa-wechat-overview #wechatWorkspaceMain #wechatAllHome{inline-size:100%;margin-inline:0}
@media(min-width:700px){
 body.oa-management.oa-native.oa-wechat-view.oa-wechat-overview .oa-shell>.oa-content{
  padding-inline:clamp(12px,1.2vw,22px) clamp(39px,3.2vw,50px)
 }
 body.oa-management.oa-native.oa-wechat-view.oa-wechat-overview #nativeWorkspace:not([hidden]){
  --wx-workspace-gap:clamp(10px,1vw,16px)
 }
}
#wechatAllHome h2,#wechatAllHome h3,#wechatAllHome p,#wechatAllHome ol{margin:0}
#wechatAllHome :is(p:empty,[hidden]),#wxRecommendations[hidden],#wxAllRecommendationsSlot:empty{display:none!important}
.wx-issue-grid{display:grid;grid-template-columns:minmax(0,1fr) clamp(172px,18cqw,222px);gap:clamp(12px,1.35cqw,19px);align-items:start}
.wx-issue-news,.wx-issue-extras{min-width:0}
#wxAllRecentState{padding:4px 0 10px;color:var(--muted);font-size:12px}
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
 body.oa-wechat-overview :is(#wechatAccountPicker #accounts>.account,
 #wechatAllHome :is(.wx-issue-feature,.wx-issue-update,.wx-recommendation-card)){
  transition:transform 135ms ease-out
 }
 body.oa-wechat-overview :is(#wechatAccountPicker #accounts>.account,
 #wechatAllHome :is(.wx-issue-feature,.wx-issue-update,.wx-recommendation-card))[data-card-press-rest]{
  transform:none;transition:none
 }
}
.oa-native #wechatAllHome #wxAllShowMore{min-height:29px;border-radius:7px;padding:2px 8px}
.wx-issue-concept{display:grid;gap:9px;padding:11px;border-radius:13px;border:1px solid var(--wx-summary-rule);
 background:var(--oh-surface,var(--surface));margin-block-start:11px}
.wx-issue-concept h3{font-size:14px;line-height:1.3;padding-block:2px 3px}
.wx-issue-concept p{font-size:11px;color:var(--muted);line-height:1.4}
.wx-issue-concept p:first-child{color:var(--wb-active,var(--accent));font-weight:700}
.wx-issue-browser{border-radius:8px;padding:6px 8px;background:#213a37;color:#f4f5e9}
.wx-issue-browser-bar{display:flex;align-items:center;gap:3px;margin-block-end:7px}
.wx-issue-browser-bar i{width:4px;height:4px;border-radius:50%;background:#b0c1a9}
.wx-issue-browser-bar span{height:5px;background:#45655f;border-radius:5px;flex:1;margin-inline-start:4px}
.wx-issue-browser-body{display:grid;grid-template-columns:2fr 3fr auto;align-items:center;gap:6px}
.wx-issue-browser-body>span:first-child{block-size:24px;background:linear-gradient(142deg,#87a997,#3f6159);border-radius:3px}
.wx-issue-browser-body>span:nth-child(2){display:grid;gap:4px}
.wx-issue-browser-body i{height:3px;border-radius:2px;background:#77998a}
.wx-issue-browser-body i:last-child{width:70%}
.wx-issue-browser-body b{font-size:14px;line-height:1;padding:3px;border-radius:4px;background:#516b64}
#wechatAllHome #wxRecommendations,#wxHomeData #wxRecommendations{min-width:0;align-self:start}
#wxRecommendationDialog header{display:flex;justify-content:space-between;align-items:center;gap:8px}
.oa-management.oa-native[data-workbench] #wxRecommendations .wx-recommendation-card{
 display:block;position:relative;overflow:hidden;padding:0;border:0;border-radius:14px;isolation:isolate;
 width:100%;min-height:135px;color:#fff;text-align:start;background:#273e3a!important;
 box-shadow:var(--oh-control)!important;white-space:normal
}
.wx-recommendation-card img{display:block;width:100%;height:100%;min-height:135px;max-height:225px;position:absolute;inset:0;object-fit:cover}
.wx-recommendation-card>span{position:relative;display:grid;gap:3px;align-content:end;min-height:155px;
 padding:15px;background:linear-gradient(0deg,rgba(15,27,27,.92),rgba(18,28,26,.28) 85%)}
.wx-recommendation-card strong{font-size:20px;line-height:1.2}
.wx-recommendation-card small,.wx-recommendation-card span span{font-size:12px}
#wxRecommendations .wx-recommendation-card :is(span,small,strong){color:white}
#wxRecommendations :is(.wx-promo-label,.wx-promo-detail){display:none}
#wechatAllHome #wxRecommendations .wx-promo-caption{display:none}
#wechatAllHome #wxRecommendations .wx-promo-label{display:block;font-weight:660}
#wechatAllHome #wxRecommendations .wx-promo-detail{display:block;line-height:1.35}
.oa-management.oa-native[data-workbench] #wechatAllHome #wxRecommendations .wx-recommendation-card{
 border-radius:13px;min-height:clamp(142px,16cqw,165px);box-shadow:none!important
}
#wechatAllHome .wx-recommendation-card>span{min-height:clamp(142px,16cqw,165px);box-sizing:border-box;padding:12px;gap:3px;
 background:linear-gradient(0deg,rgba(15,27,27,.94),rgba(18,28,26,.18) 95%)}
#wechatAllHome .wx-recommendation-card strong{font-size:19px;font-weight:740}
#wechatWorkspaceMain #wechatAllHome .wx-recommendation-card:focus{outline:none}
#wechatWorkspaceMain #wechatAllHome .wx-recommendation-card:focus-visible strong{
 text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:4px
}
#wechatWorkspaceMain #wechatAllHome :is(.wx-issue-feature,.wx-issue-update,.wx-recommendation-card){
 backface-visibility:hidden
}
#wechatWorkspaceMain #wechatAllHome :is(.wx-issue-feature,.wx-issue-update,.wx-recommendation-card)
 >.jiu-card-motion-face{display:none}
#wechatWorkspaceMain #wechatAllHome :is(.wx-issue-feature,.wx-issue-update)[data-card-hover],
.oa-management.oa-native[data-workbench] #wechatAllHome #wxRecommendations .wx-recommendation-card[data-card-hover]{
 z-index:2;
 box-shadow:0 9px 23px -12px color-mix(in srgb,var(--ink) 55%,transparent),
   0 -6px 17px -11px color-mix(in srgb,var(--oh-highlight,white) 80%,transparent)!important
}
#wxRecommendationDialog{width:min(calc(100% - 26px),660px);max-height:82dvh;overflow:auto;
 border:1px solid var(--oh-line,var(--line));border-radius:18px;padding:20px;background:var(--oh-surface,var(--surface));color:var(--ink)}
#wxRecommendationDialog::backdrop{background:rgba(13,20,20,.48)}
#wxRecommendationDialog article{max-width:560px;margin:10px auto 18px;line-height:1.72}
#wxRecommendationDialog article img{max-width:100%;height:auto;border-radius:8px}
#wxRecommendationDialog article figure{margin-inline:0}
#wxRecommendationDialogBody ul{list-style:none;padding:0;display:grid;gap:7px}
#wxRecommendationDialogBody li button{width:100%;text-align:start;white-space:normal}
@media(min-width:1000px){
 #wxHomeData:has(#wxRecommendations:not([hidden])){grid-template-columns:minmax(0,1fr) minmax(190px,25%);column-gap:21px}
 #wxHomeData #wxRecommendations{grid-column:2;grid-row:1}
 :is(.wx-home-statband,.wx-home-actions){grid-column:1/-1}
}
@media(max-width:999px){#wxHomeData #wxRecommendations{order:2}}
@container (max-width:660px){
 .wx-issue-grid{grid-template-columns:minmax(0,1fr);gap:14px}
 .wx-issue-extras{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 11px}
 .wx-issue-concept{margin-block-start:0}
}
@container (max-width:535px){
 #wxAllFeatured:has(>li:nth-child(2)),#wxAllRecent{grid-template-columns:minmax(0,1fr)}
 .wx-issue-feature .wx-issue-digest{display:none}
 .wx-issue-extras{grid-template-columns:minmax(0,1fr);gap:8px}
 .wx-issue-update .wx-overview-copy{min-height:51px;align-content:center}
}

'''

SCRIPT = r'''
function OAWechatOverview(tool,displayName,open,bindContext){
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
 async function releases(row){
   const managed=active(row)&&row.component_grant.permissions?.includes(7);
   if(!managed&&!direct(row))return null;
   const reply=await tool(managed?'own.wechat.authorized_drafts':'own.wechat.content',
     {action:'list_published',connection_id:row.connection_id,offset:0,...(managed?{}:{count:20})});
   const result=reply?.structuredContent;
   if(reply?.isError||!Array.isArray(result?.items)||result.error_code!==undefined||managed&&result.state!=='OBSERVED')return null;
   if(result.items.length&&!result.items.some(group=>wechatPublishedArticleId(group.article_id)))return null;
   return result.items.slice(0,20).filter(group=>wechatPublishedArticleId(group.article_id))
     .map(group=>({row,managed,ref:group.article_id,entries:(managed?group.articles:group.content?.news_item)||[],
       published:group.published_at,updated:group.update_time}));
 }
 function button(className,label,action){
   const result=node('button');result.type='button';result.className=className;result.textContent=label;result.onclick=action;return result;
 }
 function state(id,text,...parts){ui.set($(id),text,...parts);}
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
   const {rows,results,pending}=report;
   const released=results.map(slot=>slot.value).filter(Array.isArray);
   const groups=released.flat().sort((a,b)=>(b.published||b.updated||0)-(a.published||a.updated||0));
   state('wxAllRecentState',pending&&!groups.length?'正在读取各号近期发表…':!rows.length?'添加公众号后，这里会汇集近期文章。':
     !released.length?'近期发表暂不可读。':!groups.length?'可读取的公众号暂无近期发表。':
     !pending&&released.length<rows.length?'部分公众号的近期发表暂不可读。':'');
   const lead=groups.find(group=>coverFor(group.entries[0]))||groups[0];
   const others=lead?groups.filter(group=>group!==lead):[];
   const peer=others.find(group=>accountKey(group)!==accountKey(lead)&&coverFor(group.entries[0]))||
     others.find(group=>accountKey(group)!==accountKey(lead))||others[0];
   const features=[lead,peer].filter(Boolean);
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
   slot.pending=releases(row).catch(()=>null).then(value=>{
     slot.value=value;slot.at=Date.now();
     if(report?.results.includes(slot))paint();
   }).finally(()=>{slot.pending=null;});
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
     report={rows:[],results:[],pending:false};paint();report=null;
     state('wxAllRecentState','正在读取公众号…');return;
   }
   const wanted=new Set(rows.map(id));
   for(const identity of accountReports.keys())if(!wanted.has(identity))accountReports.delete(identity);
   const queued=[],results=rows.map(row=>{
     const identity=id(row);
     let slot=accountReports.get(identity);
     if(!slot||(!localOnly&&!slot.pending&&Date.now()-slot.at>=60000)){
       slot={value:null,at:0,pending:null};accountReports.set(identity,slot);
     }
     if(!localOnly&&(refresh||slot.pending||!slot.at))queued.push([row,slot]);
     return slot;
   });
   report={rows,results,pending:queued.length>0};paint();
   if(!queued.length)return;
   let cursor=0;
   const worker=async()=>{
     while(issued===run&&cursor<queued.length){
       const [row,slot]=queued[cursor++];
       await collect(row,slot);
     }
   };
   void Promise.all(Array.from({length:Math.min(queued.length,3)},worker)).then(()=>{
     if(issued!==run)return;
     report={rows,results,pending:false};paint();
   });
 }
 return {target,unavailable(){
   target(null);
   report={rows:[],results:[],pending:false};paint();
   state('wxAllRecentState','账号读取失败');
 }};
}

function OAWechatRecommendations(goOverview,openTemplates,bindContext){
 const $=id=>document.getElementById(id),ui=OAUI;
 const panel=$('wxRecommendations'),dialog=$('wxRecommendationDialog'),body=$('wxRecommendationDialogBody'),actions=$('wxRecommendationDialogActions');
 const example=$('wechatSampleArticle')?.cloneNode(true);
 const image=example?.querySelector('img');
 let active=false,canUse=false,trigger=null;
 const lead=$('wxRecommendationLead');
 bindContext?.(lead,lead,()=>lead.closest('#wechatAllHome')?[{
   label:ui.format('预览模板'),run:()=>show('template',lead)
 }]:[]);
 const items=[
   ...(image?[{id:'template',title:'灵感手记',label:'模板示例'}]:[]),
   {id:'overview',title:'多号运营总览',label:'新功能体验'}
 ];
 function action(label,call){
   const element=document.createElement('button');element.type='button';ui.set(element,label);element.onclick=call;return element;
 }
 function show(kind,source){
   if(!active)return;
   body.replaceChildren();actions.replaceChildren();
   if(!dialog.open){trigger=source;dialog.showModal();}
   if(kind==='all'){
     ui.set($('wxRecommendationDialogTitle'),'Jiusera 官方推荐');
     const list=document.createElement('ul');
     for(const item of items){
       const row=document.createElement('li');
       row.append(action('{0} · {1}',()=>show(item.id,source)));
       ui.set(row.firstChild,'{0} · {1}',ui.message(item.label),ui.message(item.title));list.append(row);
     }
     body.append(list);
   }else if(kind==='template'&&example){
     ui.set($('wxRecommendationDialogTitle'),'灵感手记 · 模板示例');
     const sample=example.cloneNode(true);sample.removeAttribute('id');
     for(const field of sample.querySelectorAll('[id]'))field.removeAttribute('id');
     body.append(sample);
     if(canUse)actions.append(action('到本号选择模板',()=>{dialog.close();openTemplates();}));
   }else{
     ui.set($('wxRecommendationDialogTitle'),'多号运营总览');
     const caption=document.createElement('p');ui.set(caption,'新功能体验。浏览当前工作区各号的近期发表。');body.append(caption);
     actions.append(action('打开全部公众号',()=>{dialog.close();goOverview();}));
   }
   if(kind!=='all')actions.append(action('查看全部',()=>show('all',source)));
   $('wxRecommendationClose').focus();
 }
 $('wxRecommendationClose').onclick=()=>dialog.close();
 dialog.addEventListener('close',()=>{if(trigger?.getClientRects().length)trigger.focus({preventScroll:true});trigger=null;});
 $('wxRecommendationLead').onclick=()=>show('template',$('wxRecommendationLead'));
 if(image)$('wxRecommendationLead').querySelector('img').src=image.src;
 return {target(destination,eligible){
   if(dialog.open&&(!destination||panel.parentElement!==destination))dialog.close();
   active=!!destination;canUse=Boolean(eligible);panel.hidden=!destination||!items.length;
   if(destination&&panel.parentElement!==destination)destination.append(panel);
   $('wxRecommendationLead').hidden=!image;
 }};
}
'''
