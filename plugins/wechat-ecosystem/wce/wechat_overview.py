"""Read-only workspace-wide WeChat overview and bundled recommendations."""

HTML = '''
<section id="wechatAllHome" aria-label="全部公众号" hidden>
 <header class="wx-issue-heading"><h2>公众号总刊</h2><p id="wxAllIssueSources"></p><button id="wechatOverviewCapabilities" type="button">能力检测</button></header>
 <section class="wx-overview-publications" aria-label="近期发表">
  <p id="wxAllRecentState" role="status">正在读取公众号…</p>
  <ol id="wxAllFeatured"></ol>
 </section>
 <section id="wxAllUpdates" aria-labelledby="wxAllUpdatesTitle" hidden>
  <header><h3 id="wxAllUpdatesTitle">各号更新</h3><button id="wxAllShowMore" type="button" hidden>继续浏览</button></header>
  <ol id="wxAllRecent"></ol>
 </section>
 <section class="wx-overview-stats" aria-labelledby="wxAllStatsTitle">
  <div><h2 id="wxAllStatsTitle">关注数合计</h2>
   <strong id="wxAllFollowers" title="各公众号关注数相加，同一读者可能被多个公众号计入。">—</strong><p id="wxAllFollowerCoverage"></p><p id="wxAllFollowerStamp"></p>
  </div>
  <div><h3>近 7 天</h3><p id="wxAllRange"></p>
   <div class="wx-overview-metrics">
    <div><strong id="wxAllPublished">—</strong><span>发表篇数</span><small id="wxAllPublishedCoverage"></small></div>
    <div><strong id="wxAllNet">—</strong><span>净增关注</span><small id="wxAllNetCoverage"></small></div>
   </div>
  </div>
 </section>
 <section id="wxAllTodos" aria-labelledby="wxAllTodoTitle" hidden>
  <h2 id="wxAllTodoTitle">需要处理</h2><ul id="wxAllTodoList"></ul>
 </section>
</section>
<aside id="wxRecommendations" aria-label="Jiusera 官方推荐" hidden>
 <button id="wxRecommendationLead" type="button" class="wx-recommendation-card">
  <img alt=""><span><small class="wx-promo-caption">Jiusera · 模板示例</small>
   <small class="wx-promo-label">Jiusera · 推广</small><strong>灵感手记</strong>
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
#wechatAllHome:not([hidden]){display:grid;gap:17px;grid-template-columns:minmax(0,1fr)}
#wechatAllHome{width:min(100%,1100px);margin-inline:auto;overflow:auto;overscroll-behavior:contain;padding:4px 4px 21px;box-sizing:border-box}
#wechatAllHome h2,#wechatAllHome h3,#wechatAllHome p,#wechatAllHome ol,#wechatAllHome ul{margin:0}
#wechatAllHome :is(p:empty,small:empty,[hidden]),#wxRecommendations[hidden]{display:none!important}
#wechatAllHome>*{grid-column:1/-1}
.wx-issue-heading{display:flex;justify-content:space-between;align-items:baseline;gap:6px 15px;flex-wrap:wrap;
 padding:8px 0 11px;border-bottom:1px solid var(--wx-summary-rule)}
.wx-issue-heading h2{font-size:clamp(23px,3vw,42px);font-weight:750;line-height:1.1;letter-spacing:-.045em;color:var(--ink)}
.wx-issue-heading p,#wxAllRecentState{color:var(--muted);font-size:12px}
#wxAllRecentState{padding-block:4px 9px}
#wxAllFeatured,#wxAllRecent,#wxAllTodoList{padding:0;list-style:none}
#wxAllFeatured{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}
#wxAllFeatured:has(>li:nth-child(2)){grid-template-columns:minmax(0,1.45fr) minmax(0,1fr)}
.wx-issue-feature{position:relative;isolation:isolate;display:flex;flex-direction:column;min-width:0}
.wx-issue-feature .wx-overview-copy{padding-block-start:9px}
.wx-issue-feature[data-cover-missing]{
 padding:14px;border-block-start:2px solid var(--wb-active);border-radius:0 0 12px 12px;
 background:color-mix(in srgb,var(--wb-active) 6%,var(--oh-surface));justify-content:center
}
.wx-issue-feature[data-cover-missing] .wx-overview-copy{padding-block-start:0}
.wx-issue-cover{display:block;width:100%;overflow:hidden;border-radius:13px;aspect-ratio:var(--wx-cover-ratio,1.65)}
.wx-issue-feature:nth-child(2){--wx-cover-ratio:1.14}
.wx-issue-feature:only-child:not([data-cover-missing]){--wx-cover-ratio:2.55}
.wx-issue-feature .wx-overview-title::after{content:"";position:absolute;inset:0;z-index:1;border-radius:13px}
.wx-issue-feature .wx-overview-secondary{position:relative;z-index:2;justify-self:start}
.wx-issue-feature .wx-overview-title:focus-visible::after{outline:2px solid var(--oa-focus,var(--wb-active));outline-offset:2px}
.wx-overview-cover{display:block;width:100%;height:100%;object-fit:cover}
.wx-overview-copy{display:grid;align-content:start;gap:3px;min-width:0}
.wx-overview-copy p,#wxAllRange,#wxAllFollowerCoverage,#wxAllFollowerStamp,.wx-overview-metrics small{
 color:var(--muted);font-size:11px;line-height:1.45;overflow-wrap:anywhere
}
.wx-overview-copy p.wx-issue-source,.wx-issue-update .wx-issue-source{
 color:var(--wb-active,var(--accent));font-size:11px;font-weight:700;line-height:1.35;overflow-wrap:anywhere
}
.oa-native #wechatAllHome :is(.wx-overview-title,.wx-overview-secondary,#wxAllTodoList button){
 background:none!important;box-shadow:none!important;border:0;padding:2px 0;text-align:start;justify-content:start;
 color:var(--ink);min-height:25px;white-space:normal;overflow-wrap:anywhere
}
.oa-native #wechatAllHome :is(.wx-overview-title,.wx-overview-secondary,#wxAllTodoList button):hover{color:var(--wb-active)}
.oa-native #wechatAllHome .wx-overview-title{font-size:15px;font-weight:660;line-height:1.25}
.oa-native #wechatAllHome .wx-issue-feature .wx-overview-title{position:static;font-size:clamp(18px,1.8vw,26px);font-weight:750;text-wrap:balance}
.oa-native #wechatAllHome .wx-issue-feature:nth-child(2) .wx-overview-title{font-size:clamp(17px,1.5vw,22px)}
.oa-native #wechatAllHome .wx-overview-secondary{font-size:12px;color:var(--muted)}
#wxAllUpdates{padding-top:6px;border-top:1px solid var(--wx-summary-rule)}
#wxAllUpdates>header{display:flex;align-items:center;justify-content:space-between;gap:6px}
#wxAllUpdatesTitle,#wxAllTodoTitle{font-size:17px;font-weight:720}
#wxAllRecent{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:22px;margin-top:3px!important}
.wx-issue-update{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:3px 9px;
 padding:5px 0;border-bottom:1px solid var(--wx-summary-rule);min-width:0}
.wx-issue-update time{font-size:10px;white-space:nowrap;color:var(--muted)}
.wx-issue-update time:empty{display:none}
.wx-issue-update .wx-overview-title{grid-column:1/-1}
.oa-native #wechatAllHome #wxAllShowMore{display:inline-flex;min-height:29px;border-radius:7px;padding:2px 8px}
.wx-overview-stats{display:grid;grid-template-columns:minmax(125px,.55fr) minmax(0,1fr);gap:16px;
 border-bottom:1px solid var(--wx-summary-rule);padding-block:2px 12px;align-items:start}
.wx-overview-stats h2,.wx-overview-stats h3{font-size:13px;font-weight:650}
#wxAllFollowers{display:block;margin-block:3px;color:var(--ink);font-size:clamp(34px,4vw,55px);
 font-weight:700;line-height:1.02;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
#wxAllFollowers[data-unavailable]{font-size:22px;line-height:1.25;color:var(--muted)}
.wx-overview-metrics{display:flex;gap:14px 27px;flex-wrap:wrap;margin-top:5px}
.wx-overview-metrics>div{display:grid;gap:2px;min-width:64px}
.wx-overview-metrics strong{font-size:22px;line-height:1.08;font-variant-numeric:tabular-nums}
.wx-overview-metrics span{font-size:12px}
#wxAllTodos{grid-column:1/-1}
#wxAllTodoList{display:flex;flex-wrap:wrap;gap:3px 17px}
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
#wechatAllHome #wxRecommendations .wx-promo-label{display:table;justify-self:start;padding:3px 6px;border-radius:4px;background:#203b37}
#wechatAllHome #wxRecommendations .wx-promo-detail{display:block;line-height:1.35}
.oa-management.oa-native[data-workbench] #wechatAllHome #wxRecommendations .wx-recommendation-card{
 border-radius:13px;min-height:150px
}
#wechatAllHome .wx-recommendation-card>span{gap:7px;min-height:205px;padding:15px}
#wechatAllHome .wx-recommendation-card img{max-height:none}
#wechatAllHome .wx-recommendation-card strong{font-size:clamp(20px,2vw,29px);font-weight:740}
#wxRecommendationDialog{width:min(calc(100% - 26px),660px);max-height:82dvh;overflow:auto;
 border:1px solid var(--oh-line,var(--line));border-radius:18px;padding:20px;background:var(--oh-surface,var(--surface));color:var(--ink)}
#wxRecommendationDialog::backdrop{background:rgba(13,20,20,.48)}
#wxRecommendationDialog article{max-width:560px;margin:10px auto 18px;line-height:1.72}
#wxRecommendationDialog article img{max-width:100%;height:auto;border-radius:8px}
#wxRecommendationDialog article figure{margin-inline:0}
#wxRecommendationDialogBody ul{list-style:none;padding:0;display:grid;gap:7px}
#wxRecommendationDialogBody li button{width:100%;text-align:start;white-space:normal}
@media(min-width:1000px){
 #wechatAllHome:has(#wxRecommendations:not([hidden])){
  grid-template-columns:minmax(0,1fr) minmax(180px,23%);column-gap:17px
 }
 #wechatAllHome .wx-overview-publications{grid-area:2/1}
 #wechatAllHome #wxRecommendations{grid-area:2/2}
 #wechatAllHome #wxRecommendations .wx-recommendation-card{aspect-ratio:.92}
 #wechatAllHome .wx-recommendation-card>span{min-height:100%;box-sizing:border-box}
 #wxHomeData:has(#wxRecommendations:not([hidden])){grid-template-columns:minmax(0,1fr) minmax(190px,25%);column-gap:21px}
 #wxHomeData #wxRecommendations{grid-column:2;grid-row:1}
 :is(.wx-home-statband,.wx-home-actions){grid-column:1/-1}
}
@media(max-width:999px){
 #wxHomeData #wxRecommendations{order:2}
 #wechatAllHome #wxRecommendations{order:3}
}
@media(max-width:570px){
 #wxAllFeatured:has(>li:nth-child(2)),#wxAllRecent,.wx-overview-stats{grid-template-columns:minmax(0,1fr);gap:9px}
 .wx-issue-feature:nth-child(2),.wx-issue-feature:only-child:not([data-cover-missing]){--wx-cover-ratio:1.65}
 .wx-issue-feature .wx-overview-copy{padding-block-start:6px}
 #wechatAllHome:not([hidden]){gap:14px}
 .wx-issue-heading{padding-top:5px}
}
'''

SCRIPT = r'''
function OAWechatOverview(tool,readAnalytics,readAudience,displayName,open,bindContext){
 const $=id=>document.getElementById(id),ui=OAUI,node=tag=>document.createElement(tag);
 let scope=null,run=0,report=null,visibleUpdates=4,paintFrame=0;
 const accountReports=new Map();
 const id=row=>JSON.stringify([row.connection_id,row.binding_revision,row.component_grant?.generation,row.component_grant?.state,row.component_grant?.permissions,row.state,displayName(row)]);
 const number=value=>new Intl.NumberFormat(document.documentElement.lang).format(value);
 const date=(seconds,showTime=true)=>Number.isFinite(seconds)&&seconds>0?new Intl.DateTimeFormat(document.documentElement.lang,
   {dateStyle:'short',...(showTime?{timeStyle:'short'}:{}),timeZone:'Asia/Shanghai'}).format(seconds*1000):'';
 const direct=row=>row.binding_provider!=='WECHAT_THIRD_PARTY';
 const active=row=>row.component_grant?.state==='ACTIVE';
 const readable=feed=>['OBSERVED','EMPTY'].includes(feed?.state)&&Array.isArray(feed.items);
 const topics=[['ordinary','publish','普通发表待查'],['broadcast','publish','群发待查'],
   ['media','media','素材待查'],['draft_create','articles','新草稿待查'],['draft_update','articles','草稿保存待查']];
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
 function windowOf(begin,end){
   const parse=value=>typeof value==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(value)?Date.parse(value):NaN;
   return parse(end)-parse(begin)===6*86400000?{begin,end}:null;
 }
 function calendar(begin,end,days){
   const period=windowOf(begin,end);
   return period&&days.length===7&&days.every((day,i)=>Date.parse(day)-Date.parse(begin)===i*86400000);
 }
 function sum(rows,plus,minus){
   if(!rows.every(item=>[item[plus],...(minus?[item[minus]]:[])].every(value=>Number.isSafeInteger(value)&&value>=0)))return null;
   return rows.reduce((total,item)=>total+item[plus]-(minus?item[minus]:0),0);
 }
 async function statistics(row){
   if(direct(row)){
     const reply=await readAnalytics({connection_id:row.connection_id,days:14,
       ...(row.binding_revision?{binding_revision:row.binding_revision}:{})});
     if(reply?.connection_id!==row.connection_id||row.binding_revision&&reply.binding_revision!==row.binding_revision||
        reply.days!==14||reply.timeline?.length!==14)return null;
     const days=reply.timeline.slice(-7),begin=days[0]?.date,end=days.at(-1)?.date;
     if(!calendar(begin,end,days.map(item=>item.date)))return null;
     return {begin,end,published:sum(days,'send_page_count'),net:sum(days,'new_user','cancel_user'),todo:[]};
   }
   if(!active(row))return null;
   const reply=await tool('own.wechat.authorized_write',{action:'overview',connection_id:row.connection_id});
   const result=reply?.structuredContent;
   if(reply?.isError||result?.state!=='OBSERVED'||result.connection_id!==row.connection_id||
      result.grant_generation!==row.component_grant.generation)return null;
   const todo=topics.flatMap(([key,view,label])=>{
     const entry=result.todo?.[key],count=entry?.pending??((entry?.acknowledged||0)+(entry?.result_unknown||0));
     return Number.isSafeInteger(count)&&count>0?[{view,label,count,row}]:[];
   });
   const data=result.comparison?.current,begin=data?.requested?.begin_date,end=data?.requested?.end_date;
   if(!windowOf(begin,end))return {todo};
   const articles=data.articles,readers=data.readers;
   const days=articles?.days;
   const completeArticles=readable(articles)&&Array.isArray(days)&&calendar(begin,end,days.map(item=>item.requested_date))&&days.every(item=>['OBSERVED','EMPTY'].includes(item.state));
   const completeReaders=readable(readers)&&calendar(begin,end,readers.items.map(item=>item.date));
   return {begin,end,published:completeArticles?articles.items.length:null,
     net:completeReaders?sum(readers.items,'new_users','cancelled_users'):null,todo};
 }
 function button(className,label,action){
   const result=node('button');result.type='button';result.className=className;result.textContent=label;result.onclick=action;return result;
 }
 function state(id,text,...parts){ui.set($(id),text,...parts);}
 function countCoverage(id,observed,total){
   state(id,total?'已取 {0}/{1} 个号':'',observed,total);
 }
 function putTotal(id,values){
   const total=values.length?values.reduce((sum,value)=>sum+value,0):null;
   $(id).toggleAttribute('data-unavailable',total===null);
   if(total===null)state(id,'暂缺');else ui.raw($(id),number(total));
 }
 const accountKey=group=>group.row.connection_id;
 const coverFor=article=>article&&wechatHomeCoverURL(article.cover_url||article.thumb_url);
 function preview(group,rows){
   const item=node('li'),copy=node('div'),source=node('p'),stamp=node('p'),main=group.entries[0];
   item.className='wx-issue-feature';copy.className='wx-overview-copy';source.className='wx-issue-source';
   ui.raw(source,suffix(group.row,rows));
   const when=date(group.published||group.updated);
   if(when)ui.set(stamp,group.published?'发表于 {0}':'组更新于 {0}',when);
   const title=main?.title||ui.message('查看已发表图文组');
   const select=index=>()=>open(group.row,'articles',{id:group.ref,index,managed:group.managed});
   const sourceURL=coverFor(main);
   if(sourceURL){
     const cover=node('div'),image=node('img');cover.className='wx-issue-cover';
     image.className='wx-overview-cover';image.alt='';image.referrerPolicy='no-referrer';
     image.addEventListener('error',()=>{cover.remove();item.setAttribute('data-cover-missing','');},{once:true});
     cover.append(image);image.src=sourceURL;item.append(cover);
   }else item.setAttribute('data-cover-missing','');
   const primary=button('wx-overview-title',title,select(main?0:null));
   copy.append(source,primary,stamp);
   if(group.entries.length>1)copy.append(button('wx-overview-secondary',
     ui.format('查看本组 {0} 篇',[group.entries.length]),select(null)));
   bindContext?.(item,primary,()=>[
     {label:ui.format('查看文章'),run:select(main?0:null)},
     ...(group.entries.length>1?[{label:ui.format('查看已发表图文组'),run:select(null)}]:[])
   ]);
   item.append(copy);return item;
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
 function updateItem(group,rows){
   const item=node('li'),source=node('span'),stamp=node('time'),main=group.entries[0];
   item.className='wx-issue-update';source.className='wx-issue-source';
   ui.raw(source,suffix(group.row,rows));
   const when=date(group.published||group.updated,false);
   if(when){ui.raw(stamp,when);ui.attr(stamp,'title',group.published?'发表于 {0}':'组更新于 {0}',when);}
   const act=()=>open(group.row,'articles',{id:group.ref,index:main?0:null,managed:group.managed});
   const title=button('wx-overview-title',main?.title||ui.message('查看已发表图文组'),act);
   item.append(source,stamp,title);
   bindContext?.(item,title,()=>[{label:ui.format('查看文章'),run:act}]);
   return item;
 }
 function paint(){
   if(!report)return;
   const {rows,results,pending}=report;
   const successes=results.filter(Boolean),audience=successes.map(result=>result.audience).filter(Boolean);
   const released=successes.map(result=>result.releases).filter(Array.isArray);
   const groups=released.flat().sort((a,b)=>(b.published||b.updated||0)-(a.published||a.updated||0));
   const count=rows.length;
   state('wxAllIssueSources',count?'{0} 个公众号':'',number(count));
   state('wxAllRecentState',pending?'正在读取各号近期发表…':!count?'添加公众号后，这里会汇集近期文章。':
     !released.length?'近期发表暂不可读。':!groups.length?'可读取的公众号暂无近期发表。':'');
   if(!pending&&groups.length&&released.length<count)countCoverage('wxAllRecentState',released.length,count);
   const lead=groups.find(group=>coverFor(group.entries[0]))||groups[0];
   const others=lead?groups.filter(group=>accountKey(group)!==accountKey(lead)):[];
   const peer=others.find(group=>coverFor(group.entries[0]))||others[0];
   const features=[lead,peer].filter(Boolean);
   $('wxAllFeatured').replaceChildren(...features.map(group=>preview(group,rows)));
   const updates=roundRobin(groups.filter(group=>!features.includes(group)));
   const list=$('wxAllRecent'),shown=updates.slice(0,visibleUpdates);
   list.replaceChildren(...shown.map(group=>updateItem(group,rows)));
   $('wxAllUpdates').hidden=!updates.length;
   const more=$('wxAllShowMore');
   more.hidden=updates.length<=visibleUpdates;
   more.onclick=()=>{
     const next=shown.length;
     visibleUpdates+=4;
     paint();
     list.children[next]?.querySelector('button')?.focus();
   };
   const fresh=audience.filter(value=>!value.stale&&Number.isSafeInteger(value.total));
   putTotal('wxAllFollowers',fresh.map(value=>value.total));
   countCoverage('wxAllFollowerCoverage',fresh.length,count);
   const times=fresh.map(value=>value.asOf).filter(Number.isFinite);
   if(times.length){
     const earliest=date(Math.min(...times)/1000),latest=date(Math.max(...times)/1000);
     state('wxAllFollowerStamp',earliest===latest?'查询于 {0}':'查询于 {0} – {1}',earliest,latest);
   }else state('wxAllFollowerStamp','');
   const windows=successes.map(result=>result.stats).filter(value=>value?.begin&&value?.end&&(Number.isSafeInteger(value.published)||Number.isSafeInteger(value.net)));
   const common=windows.reduce((latest,value)=>!latest||value.end>latest.end?value:latest,null);
   const comparable=common?windows.filter(value=>value.begin===common.begin&&value.end===common.end):[];
   const published=comparable.map(value=>value.published).filter(Number.isSafeInteger);
   const net=comparable.map(value=>value.net).filter(Number.isSafeInteger);
   state('wxAllRange',common?'统计区间 {0}':'',common&&common.begin+' – '+common.end);
   putTotal('wxAllPublished',published);countCoverage('wxAllPublishedCoverage',published.length,count);
   putTotal('wxAllNet',net);countCoverage('wxAllNetCoverage',net.length,count);
   const todos=successes.flatMap(result=>result.stats?.todo||[]).slice(0,4);
   $('wxAllTodoList').replaceChildren(...todos.map(todo=>{
     const item=node('li');
     const link=button('',ui.format('{0} · {1} · {2}',[suffix(todo.row,rows),ui.message(todo.label),todo.count]),
       ()=>open(todo.row,todo.view,todo.view==='articles'?{drafts:true}:undefined));
     item.append(link);return item;
   }));
   $('wxAllTodos').hidden=!todos.length;
 }
 ui.onChange(paint);
 function collect(row,slot,refresh){
   if(slot.pending)return slot.pending;
   const visible=()=>report?.results.includes(slot.result);
   const collectField=async(field,read)=>{
     let value=null;
     try{value=await read();}catch(_){}
     slot.result[field]=value;
     if(visible()&&!paintFrame){
       paintFrame=requestAnimationFrame(()=>{paintFrame=0;paint();});
     }
   };
   slot.pending=Promise.all([
     collectField('audience',()=>readAudience(row,refresh)),collectField('releases',()=>releases(row)),
     collectField('stats',()=>statistics(row))
   ]).then(()=>{slot.at=Date.now();}).finally(()=>{slot.pending=null;});
   return slot.pending;
 }
 function target(rows,refresh=false){
   const key=rows===null?null:JSON.stringify(rows.map(id));
   if(scope===key&&!refresh)return;
   if(scope!==key)visibleUpdates=4;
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
     if(!slot||(!slot.pending&&Date.now()-slot.at>=60000)){
       slot={result:{},at:0,pending:null};accountReports.set(identity,slot);
     }
     if(refresh||slot.pending||!slot.at)queued.push([row,slot]);
     return slot.result;
   });
   report={rows,results,pending:queued.length>0};paint();
   if(!queued.length)return;
   let cursor=0;
   const worker=async()=>{
     while(issued===run&&cursor<queued.length){
       const [row,slot]=queued[cursor++];
       await collect(row,slot,refresh);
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

function OAWechatRecommendations(goOverview,openTemplates){
 const $=id=>document.getElementById(id),ui=OAUI;
 const panel=$('wxRecommendations'),dialog=$('wxRecommendationDialog'),body=$('wxRecommendationDialogBody'),actions=$('wxRecommendationDialogActions');
 const example=$('wechatSampleArticle')?.cloneNode(true);
 const image=example?.querySelector('img');
 let active=false,canUse=false,trigger=null;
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
     const caption=document.createElement('p');ui.set(caption,'新功能体验。查看当前工作区各号的近期发表、粉丝和待办。');body.append(caption);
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
