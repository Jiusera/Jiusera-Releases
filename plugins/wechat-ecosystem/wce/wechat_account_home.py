"""Read-only, account-scoped landing for the OpenAhoy WeChat workspace."""

HTML = '''
<section id="wechatAccountHome" aria-label="公众号主页" hidden>
 <p id="wxHomeEmpty" hidden>选择或添加公众号后查看本号数据。</p>
 <div id="wxHomeData">
  <section class="wx-home-publications" aria-label="近期发表">
   <p id="wxHomeRecentState" role="status"></p>
   <ol id="wxHomeRecent"></ol>
  </section>
  <section class="wx-home-statband" aria-labelledby="wxHomeStatsTitle">
   <div class="wx-home-follower">
    <p>当前粉丝</p><strong id="wxHomeAudience" aria-live="polite"></strong><p id="wxHomeAudienceStamp"></p>
   </div>
   <div class="wx-home-statcontent">
    <header><div><h3 id="wxHomeStatsTitle">近 7 天</h3><p id="wxHomeRange"></p></div><button type="button" id="wxHomeStats">详细统计</button></header>
    <div id="wxHomeMetrics" hidden></div><p id="wxHomeStatsState" role="status"></p>
   </div>
  </section>
  <section class="wx-home-actions" aria-label="本号运营工具">
   <div id="wxHomeTodo" class="actions"></div>
   <div class="actions"><button type="button" id="wxHomeArticles">文章与草稿</button><button type="button" id="wxHomeReaders">读者与消息</button><button type="button" id="wxHomeComments">文章留言</button><button type="button" id="wxHomeSettings">公众号配置</button>
    <button type="button" id="wxHomeProfile">资料与权限</button><button type="button" id="wxHomeRefresh">刷新本号</button></div>
  </section>
 </div>
</section>
'''

STYLE = '''
#wechatAccountHome{min-width:0;min-height:0;overflow:auto;overscroll-behavior:contain;
 inline-size:min(100%,1100px);box-sizing:border-box;margin-inline:auto;padding:4px 4px 21px;
 --wx-home-rule:color-mix(in srgb,var(--ink) 14%,transparent);
 --wx-home-hover:color-mix(in srgb,var(--accent) 9%,transparent);
 color:var(--ink)
}
#wechatAccountHome [hidden]{display:none!important}
#wechatAccountHome :is(h2,h3,p,ol){margin:0}
#wechatAccountHome :is(p:empty,#wxHomeTodo:empty){display:none}
.wx-home-statcontent>header,.wx-home-actions{
 display:flex;justify-content:space-between;align-items:center;gap:10px 20px
}
#wxHomeRange,#wxHomeStatsState,#wxHomeRecentState,.wx-home-metric small,.wx-home-stamp,#wxHomeAudienceStamp{
 color:var(--muted);font-size:12px;line-height:1.45;overflow-wrap:anywhere
}
#wechatAccountHome .actions{margin:0;display:flex;gap:6px 12px;flex-wrap:wrap}
.oa-native #wechatAccountHome button{
 background:transparent!important;box-shadow:none!important;border:0;min-height:35px;
 padding:3px 4px;color:var(--ink);white-space:normal;justify-content:flex-start;
 text-align:start;overflow-wrap:anywhere
}
.oa-native #wechatAccountHome button:not(:disabled):hover{color:var(--accent);background:var(--wx-home-hover)!important}
#wechatAccountHome button:focus-visible{outline:2px solid var(--oa-focus);outline-offset:2px}
#wechatAccountHome button:disabled{opacity:.55}
#wechatAccountHome .wx-home-actions> .actions button{font-size:12px;color:var(--muted)}
#wxHomeData{display:grid;gap:20px}
.wx-home-publications,.wx-home-statband{min-width:0}
#wxHomeRecentState:not(:empty){padding-block:16px 6px}
#wxHomeRecent{padding:0;list-style:none;display:grid;gap:0}
.wx-home-group{display:grid;gap:7px;min-width:0;padding-block:11px;border-bottom:1px solid var(--wx-home-rule)}
.wx-home-group:first-child{padding-block:0 15px}
.wx-home-lead{display:grid;grid-template-columns:minmax(0,1fr);gap:10px;min-width:0;align-items:center}
.wx-home-lead:has(.wx-home-cover){grid-template-columns:minmax(0,1.65fr) minmax(0,1fr);gap:clamp(14px,2.3vw,32px)}
.wx-home-lead-copy{display:grid;gap:3px;align-content:center;min-width:0}
.wx-home-cover{border-radius:15px;inline-size:100%;aspect-ratio:2.15;object-fit:cover;display:block}
.oa-native #wechatAccountHome .wx-home-title{
 display:block;font-size:clamp(23px,2.55vw,38px);font-weight:690;letter-spacing:-.02em;line-height:1.17;
 padding:3px 0;inline-size:100%;max-inline-size:100%;min-inline-size:0;white-space:normal!important;overflow-wrap:anywhere;text-wrap:balance
}
.oa-native #wechatAccountHome .wx-home-group:not(:first-child) .wx-home-title{font-size:17px;font-weight:650;letter-spacing:0}
.oa-native #wechatAccountHome .wx-home-cover-link{width:100%;padding:0;border-radius:15px}
.oa-native #wechatAccountHome :is(.wx-home-subtitle,.wx-home-group-more){font-size:13px}
.wx-home-subtitles{display:flex;gap:3px 15px;flex-wrap:wrap;margin-top:4px}
.wx-home-statband{border-bottom:1px solid var(--wx-home-rule);padding-bottom:14px;
 display:grid;grid-template-columns:minmax(180px, .92fr) minmax(0, 3.1fr);gap:20px;align-items:center
}
.wx-home-statcontent{min-width:0}
.wx-home-follower{min-width:0;padding-inline-end:16px;border-inline-end:1px solid var(--wx-home-rule);
 display:grid;gap:4px
}
.wx-home-follower>p:first-child{font-size:13px;font-weight:650}
#wxHomeAudience{display:block;color:var(--ink);font-size:clamp(34px,4vw,57px);font-weight:690;
 font-variant-numeric:tabular-nums;letter-spacing:-.048em;line-height:1;overflow-wrap:anywhere
}
#wxHomeAudience[data-unavailable]{font-size:clamp(20px,2.4vw,30px);letter-spacing:0;color:var(--muted)}
#wxHomeAudience .wx-home-readable{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.wx-home-digits{display:inline-flex;align-items:baseline;max-width:100%;flex-wrap:wrap;letter-spacing:0}
.wx-home-digit{display:inline-block;text-align:center;inline-size:.61em;block-size:1.04em;overflow:hidden}
.wx-home-reel,.wx-home-reel>span{display:block;block-size:1.04em;line-height:1.04}
.wx-home-digit[data-roll="up"] .wx-home-reel{animation:wx-home-roll-up 320ms cubic-bezier(.2,.72,.25,1) both}
.wx-home-digit[data-roll="down"] .wx-home-reel{animation:wx-home-roll-down 320ms cubic-bezier(.2,.72,.25,1) both}
@keyframes wx-home-roll-up{from{transform:translateY(0)}to{transform:translateY(-100%)}}
@keyframes wx-home-roll-down{from{transform:translateY(-100%)}to{transform:translateY(0)}}
@media(prefers-reduced-motion:reduce){
 .wx-home-digit[data-roll] .wx-home-reel{animation:none}
 .wx-home-digit[data-roll] .wx-home-reel>span[data-previous]{display:none}
}

.wx-home-statband h3{font-size:15px;font-weight:660}
#wxHomeRange{margin-top:3px}
#wxHomeMetrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:10px 0 5px}
.wx-home-metric{padding:0 9px 0 15px;display:grid;gap:2px;min-width:0;overflow-wrap:anywhere;
 border-inline-start:1px solid var(--wx-home-rule)
}
.wx-home-metric:first-child{border-inline-start:none;padding-inline-start:0}
.wx-home-metric strong{font-size:22px;line-height:1.18;font-weight:650;font-variant-numeric:tabular-nums}
.wx-home-metric strong[data-missing]{font-size:15px;line-height:26px;color:var(--muted)}
.wx-home-metric span{font-size:12px}
.wx-home-actions{justify-content:flex-start;flex-wrap:wrap;column-gap:19px}
#wxHomeTodo:not(:empty){padding-inline-end:14px;border-inline-end:1px solid var(--wx-home-rule)}
@media(min-width:900px){
 .oa-native.oa-wechat-view #nativeWorkspace #wechatAccountHome{
  inline-size:min(1100px,calc(100% - 26px));position:relative;
  inset-inline-start:calc(var(--wx-workspace-gap,0px) / -2)
 }
}
@media(min-width:900px) and (max-height:840px){
 #wxHomeData{gap:13px}
 .wx-home-cover{aspect-ratio:2.7}
 .wx-home-group{padding-block:9px}
 .wx-home-group:first-child{padding-block:0 9px}
 .wx-home-statband{padding-bottom:9px}
}
@media(max-width:720px){
 #wechatAccountHome{padding:4px 3px 18px}
 #wxHomeData{gap:13px}
 .wx-home-lead:has(.wx-home-cover){grid-template-columns:minmax(0,1fr);gap:7px}
 .wx-home-cover{border-radius:12px;aspect-ratio:2.05}
 .wx-home-statband{grid-template-columns:minmax(0,1fr);gap:11px}
 .wx-home-follower{border-inline-end:none;border-bottom:1px solid var(--wx-home-rule);padding:0 0 11px}
 #wxHomeMetrics{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:8px}
 .wx-home-metric:nth-child(odd){padding-inline-start:0;border-inline-start:none}
 .wx-home-group:first-child{padding-block:0 9px}
}
'''

SCRIPT = r'''
function wechatHomeCoverURL(value){
 try{
   const url=new URL(value);
   if(url.protocol==='http:')url.protocol='https:';
   if(url.protocol==='https:'&&!url.username&&!url.password&&!url.port&&
      ['mmbiz.qpic.cn','mmbiz.qlogo.cn'].includes(url.hostname))return url.href;
 }catch(_){}
 return '';
}
function wechatStatisticsFailure(value){
 const state=value?.state||value?.code||value?.error;
 if(state==='WECHAT_REJECTED'&&[48001,50001].includes(value?.error_code))return 'WORKSPACE_ACCESS_DENIED';
 return ['WORKSPACE_ACCESS_DENIED','WORKSPACE_AUTH_REQUIRED','READ_UNAVAILABLE','RATE_LIMITED','GRANT_CHANGED',
  'DELAYED','NOT_COVERED','UPSTREAM_FAILED','WECHAT_REJECTED','WECHAT_AUTHORIZED_DRAFTS_NOT_GRANTED'].includes(state)
  ?state:'WECHAT_READ_UNAVAILABLE';
}
function wechatStatisticsMessage(reason){
 return ({WORKSPACE_ACCESS_DENIED:'本号缺少此项统计权限。',WORKSPACE_AUTH_REQUIRED:'扫码授权需重新核实。',
   WECHAT_AUTHORIZED_DRAFTS_NOT_GRANTED:'本号缺少此项统计权限。',
   READ_UNAVAILABLE:'此连接的受管站统计入口不可用。',RATE_LIMITED:'微信读取受限，请稍后刷新。',
   GRANT_CHANGED:'账号授权已变化，请刷新后查看。',DELAYED:'微信统计尚未就绪。',
   NOT_COVERED:'这段日期没有可用统计。',WECHAT_REJECTED:'微信拒绝了此项统计读取。'
 })[reason]||'统计暂时无法读取。';
}
function OAWechatAccountHome(tool,readAnalytics,readAudience,go,published,bindContext){
 const get=id=>document.getElementById(id),ui=OAUI,make=tag=>document.createElement(tag);
 const section=get('wechatAccountHome'),stats=get('wxHomeMetrics'),recent=get('wxHomeRecent');
 let current=null,identity=null,epoch=0,audienceEpoch=0,audienceTimer=0;
 const received=(id,text,...args)=>ui.set(get(id),text,...args);
 const on=(id,page)=>get(id).onclick=()=>go(page);
 on('wxHomeProfile','profile');on('wxHomeStats','monitor');on('wxHomeArticles','articles');
 on('wxHomeReaders','readers');on('wxHomeComments','comments');on('wxHomeSettings','settings');
 const tuple=row=>[row.connection_id,row.binding_revision,row.component_grant?.generation,row.component_grant?.state,row.state].join(':');
 const direct=row=>row.binding_provider!=='WECHAT_THIRD_PARTY';
 const number=value=>new Intl.NumberFormat(document.documentElement.lang).format(value);
 const date=value=>Number.isFinite(value)&&value>0?new Intl.DateTimeFormat(document.documentElement.lang,
   {dateStyle:'short',timeStyle:'short',timeZone:'Asia/Shanghai'}).format(value*1000):'';
 function reset(){
   stats.replaceChildren();stats.hidden=true;recent.replaceChildren();get('wxHomeTodo').replaceChildren();
   received('wxHomeRange','');received('wxHomeStatsState','');received('wxHomeRecentState','');
 }
 function measurement(rows,fields){
   if(rows.length!==7||!rows.every(row=>fields.every(field=>Number.isSafeInteger(row[field])&&row[field]>=0)))return null;
   return rows.reduce((sum,row)=>sum+row[fields[0]]-(fields.length===2?row[fields[1]]:0),0);
 }
 function metric(title,now,before){
   const box=make('div'),value=make('strong'),caption=make('span'),comparison=make('small');
   box.className='wx-home-metric';ui.set(caption,title);
   if(now===null){ui.set(value,'未报告');value.dataset.missing='';}else value.textContent=number(now);
   if(now!==null&&before!==null)ui.set(comparison,'较前 7 天 {0}',(now-before>0?'+':'')+number(now-before));
   else if(now!==null)ui.set(comparison,'前期数据不足');
   box.append(value,caption,comparison);stats.append(box);
 }
 async function managedStatistics(row,isCurrent){
   const grant=row.component_grant;
   if(grant?.state!=='ACTIVE'){received('wxHomeStatsState','部分统计接口权限不足。');return;}
   received('wxHomeStatsState','正在读取本号统计…');
   let data;
   try{
     const reply=await tool('own.wechat.authorized_write',{action:'overview',connection_id:row.connection_id});
     data=reply?.structuredContent;
     if(reply?.isError||data?.connection_id!==row.connection_id||data?.grant_generation!==grant.generation||
       data.state!=='OBSERVED'){
       if(isCurrent())received('wxHomeStatsState',wechatStatisticsMessage(wechatStatisticsFailure(data)));
       return;
     }
   }catch(_){
     if(isCurrent())received('wxHomeStatsState',wechatStatisticsMessage());
     return;
   }
   if(!isCurrent())return;
   const {current,previous}=data.comparison||{};
   const valid=feed=>['OBSERVED','EMPTY'].includes(feed?.state)&&Array.isArray(feed.items);
   const net=feed=>{
     if(!valid(feed)||new Set(feed.items.map(item=>item.date)).size!==7||
         !feed.items.every(item=>Number.isSafeInteger(item.new_users)&&Number.isSafeInteger(item.cancelled_users)))return null;
     return feed.items.reduce((sum,item)=>sum+item.new_users-item.cancelled_users,0);
   };
   const count=feed=>valid(feed)&&(!feed.days||feed.days.length===7&&feed.days.every(day=>['OBSERVED','EMPTY'].includes(day.state)))?feed.items.length:null;
   const notes=[];
   for(const [key,view,label] of [['ordinary','publish','普通发表待查'],['broadcast','publish','群发待查'],
     ['media','media','素材待查'],['draft_create','articles','新草稿待查'],['draft_update','articles','草稿保存待查']]){
     const entry=data.todo?.[key];
     const pending=entry?.pending??((entry?.acknowledged||0)+(entry?.result_unknown||0));
     if(pending>0){
       const button=make('button');button.type='button';ui.set(button,'{0} · {1}',ui.message(label),pending);
       button.onclick=()=>{if(isCurrent())go(view);};notes.push(button);
     }
   }
   get('wxHomeTodo').replaceChildren(...notes);
   const range=current?.requested,prior=previous?.requested;
   if(!current?.articles&&!current?.readers){received('wxHomeStatsState',wechatStatisticsMessage());return;}
   let daily=null,dailyReason='';
   if(range?.begin_date&&range?.end_date&&grant.permissions?.includes(7)){
     try{
       const reply=await tool('own.wechat.authorized_write',{action:'article_account_summary',connection_id:row.connection_id,
         begin_date:prior?.begin_date||range.begin_date,end_date:range.end_date});
       daily=reply?.structuredContent;
       if(reply?.isError||daily?.connection_id!==row.connection_id||daily?.grant_generation!==grant.generation||
          daily.state!=='OBSERVED'||!Array.isArray(daily.items)){
         dailyReason=wechatStatisticsFailure(daily);daily=null;
       }else if(daily.delayed===true)dailyReason='DELAYED';
     }catch(_){daily=null;dailyReason='WECHAT_READ_UNAVAILABLE';}
   }else if(!grant.permissions?.includes(7))dailyReason='WORKSPACE_ACCESS_DENIED';
   if(!isCurrent())return;
   const sum=(window,field)=>{
     if(!window||!daily||daily.delayed===true||Date.parse(window.end_date)-Date.parse(window.begin_date)!==6*86400000)return null;
     const days=daily.items.filter(item=>item.date>=window.begin_date&&item.date<=window.end_date);
     return new Set(days.map(item=>item.date)).size===7?measurement(days,[field]):null;
   };
   const stamp=Math.max(0,...[current.readers,current.articles,daily].map(value=>value?.fetched_at||0));
   if(range?.begin_date&&range?.end_date)received('wxHomeRange',stamp?'统计区间 {0} · 查询于 {1}':'统计区间 {0}',
     range.begin_date+' – '+range.end_date,date(stamp));
   const readings=[['发表篇数',sum(range,'send_page_count')??count(current.articles),
       sum(prior,'send_page_count')??count(previous?.articles)],
     ['日阅读人次合计',sum(range,'read_user'),sum(prior,'read_user')],
     ['日分享人次合计',sum(range,'share_user'),sum(prior,'share_user')],
     ['净增关注',net(current.readers),net(previous?.readers)]];
   for(const values of readings)metric(...values);
   const status=[current.articles?.state,current.readers?.state,...(current.articles?.days||[]).map(item=>item.state)];
   const statusNotes=new Set();
   if(status.includes('UNAUTHORIZED'))statusNotes.add('部分统计接口权限不足。');
   if(status.includes('DELAYED')||dailyReason==='DELAYED')statusNotes.add('微信统计尚未就绪。');
   if(status.includes('UPSTREAM_FAILED'))statusNotes.add('部分统计暂时无法读取。');
   if(dailyReason&&dailyReason!=='DELAYED')statusNotes.add(wechatStatisticsMessage(dailyReason));
   if(!statusNotes.size&&readings.some(([,value])=>value===null))statusNotes.add('部分指标缺少完整日期。');
   received('wxHomeStatsState',Array.from(statusNotes).join(' '));
   stats.hidden=false;
 }
 async function statistics(row,isCurrent,refresh){
   get('wxHomeStats').hidden=!direct(row);
   if(!direct(row)){await managedStatistics(row,isCurrent);return;}
   received('wxHomeStatsState','正在读取本号统计…');
   try{
     const result=await readAnalytics({connection_id:row.connection_id,days:14,refresh,
       ...(row.binding_revision?{binding_revision:row.binding_revision}:{})});
     if(!isCurrent())return;
     if(result?.connection_id!==row.connection_id||row.binding_revision&&result.binding_revision!==row.binding_revision||
        result.days!==14||!Array.isArray(result.timeline)||result.timeline.length!==14)throw Error('unavailable');
     const days=result.timeline;
     if(!days.every((item,i)=>typeof item.date==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(item.date)&&
           (!i||Date.parse(item.date)-Date.parse(days[i-1].date)===86400000)))throw Error('unavailable');
     const now=days.slice(7),before=days.slice(0,7);
     const metrics=[['净增关注',['new_user','cancel_user']],['日阅读人次合计',['read_user']],
       ['日分享人次合计',['share_user']],['发表篇数',['send_page_count']]];
     const readings=metrics.map(([title,fields])=>[title,measurement(now,fields),measurement(before,fields)]);
     const flags=Object.values(result.status||{}).flatMap(value=>value.states||[]);
     const span=now[0].date+' – '+now.at(-1).date;
     received('wxHomeRange',result.read_at?'统计区间 {0} · 查询于 {1}':'统计区间 {0}',span,date(result.read_at));
     if(readings.every(([,value])=>value===null)){
       received('wxHomeStatsState',flags.includes('PERMISSION')?'部分统计接口权限不足。':
         flags.includes('TIMEOUT')||flags.includes('UNAVAILABLE')?'统计暂时无法读取。':
         flags.includes('DELAYED')?'微信统计尚未就绪。':'近 7 天没有完整统计。');
       return;
     }
     received('wxHomeStatsState',readings.some(([,value])=>value===null)?'部分指标缺少完整日期。':'');
     for(const values of readings)metric(...values);
     stats.hidden=false;
   }catch(_){if(isCurrent())received('wxHomeStatsState','统计暂时无法读取。');}
 }
 async function releases(row,isCurrent){
   const grant=row.component_grant;
   const managed=grant?.state==='ACTIVE'&&grant.permissions?.includes(7);
   if(!managed&&!direct(row)){received('wxHomeRecentState','本号未获得已发表读取权限。');return;}
   received('wxHomeRecentState','正在读取近期发表…');
   try{
     const reply=await tool(managed?'own.wechat.authorized_drafts':'own.wechat.content',
       {action:'list_published',connection_id:row.connection_id,offset:0,...(managed?{}:{count:5})});
     if(!isCurrent())return;
     const value=reply?.structuredContent;
     if(reply?.isError||!Array.isArray(value?.items)||value.error_code!==undefined||managed&&value.state!=='OBSERVED')throw Error('load');
     const items=value.items.filter(group=>wechatPublishedArticleId(group.article_id));
     received('wxHomeRecentState',items.length?'':value.items.length?'近期发表详情暂不可读。':'本号暂无已发表文章。');
     // Platform order is authoritative. A group update time is not its publication time.
     for(const group of items.slice(0,3)){
       const row=make('li'),lead=make('div'),copy=make('div'),titles=make('div');
       row.className='wx-home-group';lead.className='wx-home-lead';copy.className='wx-home-lead-copy';
       titles.className='wx-home-subtitles';
       const entries=managed?group.articles:group.content?.news_item;
       const primary=entries?.[0];
       const open=index=>()=>{if(isCurrent())published(group.article_id,index,managed);};
       const button=(className,text,action)=>{
         const node=make('button');node.type='button';node.className=className;node.onclick=action;
         if(text)node.textContent=text;
         return node;
       };
       const title=button('wx-home-title',primary?.title,open(primary?0:null));
       if(!primary?.title)ui.set(title,'查看已发表图文组');
       const time=date(group.published_at||group.update_time);
       if(time){
         const stamp=make('time');stamp.className='wx-home-stamp';
         ui.set(stamp,group.published_at?'发表于 {0}':'组更新于 {0}',time);copy.append(stamp);
       }
       copy.append(title);
       if(entries?.length>1){
         entries.slice(1,3).forEach((entry,i)=>{
           const next=button('wx-home-subtitle',entry.title,open(i+1));
           if(!entry.title)ui.set(next,'第 {0} 篇',i+2);
           titles.append(next);
         });
         if(entries.length>3){
           const more=button('wx-home-group-more',null,open(null));
           ui.set(more,'查看全部 {0} 篇',entries.length);titles.append(more);
         }
         copy.append(titles);
       }
       const source=!recent.childElementCount&&primary&&wechatHomeCoverURL(primary.cover_url||primary.thumb_url);
       if(source){
         const cover=button('wx-home-cover-link',null,open(0)),image=make('img');
         ui.attr(cover,'aria-label','打开封面文章 {0}',primary.title||ui.message('已发表作品'));
         image.className='wx-home-cover';image.alt='';image.referrerPolicy='no-referrer';
         image.addEventListener('error',()=>cover.remove(),{once:true});
         image.src=source;cover.append(image);lead.append(cover);
       }
       lead.append(copy);row.append(lead);
       bindContext?.(row,title,()=>[
         {label:ui.format('查看文章'),run:open(primary?0:null)},
         ...(entries?.length>1?[{label:ui.format('查看已发表图文组'),run:open(null)}]:[])
       ]);
       recent.append(row);
     }
   }catch(_){if(isCurrent())received('wxHomeRecentState','近期发表暂时无法读取。');}
 }
 function load(refresh=false){
   if(!current)return;
   const row=current,issued=++epoch,id=identity;
   const isCurrent=()=>epoch===issued&&identity===id&&!section.hidden;
   reset();get('wxHomeRefresh').disabled=true;
   refreshAudience(refresh);
   void Promise.allSettled([releases(row,isCurrent),statistics(row,isCurrent,refresh)]).then(()=>{
     if(isCurrent())get('wxHomeRefresh').disabled=false;
   });
 }
 function paintAudience(counter,value){
   const seen=String(value.total),old=counter.dataset.observed;
   if(old===seen)return;
   const animate=old!==undefined&&!matchMedia('(prefers-reduced-motion: reduce)').matches;
   const previous=old?.split('').reverse()||[];
   const direction=Number(old)<value.total?'up':'down';
   const visual=make('span'),readable=make('span');
   visual.className='wx-home-digits';visual.setAttribute('aria-hidden','true');
   readable.className='wx-home-readable';readable.textContent=number(value.total);
   let digitIndex=seen.length;
   for(const char of number(value.total)){
     if(!/^[0-9]$/.test(char)){
       const delimiter=make('span');delimiter.textContent=char;visual.append(delimiter);continue;
     }
     const digit=make('span'),prev=previous[--digitIndex];digit.className='wx-home-digit';
     if(animate&&prev!==undefined&&prev!==char){
       const oldDigit=make('span'),newDigit=make('span'),reel=make('span');
       digit.dataset.roll=direction;reel.className='wx-home-reel';
       oldDigit.dataset.previous='';oldDigit.textContent=prev;newDigit.textContent=char;
       reel.append(...(direction==='up'?[oldDigit,newDigit]:[newDigit,oldDigit]));
       reel.addEventListener('animationend',()=>{digit.removeAttribute('data-roll');digit.textContent=char;},{once:true});
       digit.append(reel);
     }else digit.textContent=char;
     visual.append(digit);
   }
   ui.raw(counter,'');counter.replaceChildren(readable,visual);counter.dataset.observed=seen;
 }
 function refreshAudience(force=false){
   clearTimeout(audienceTimer);
   if(!current||section.hidden||document.hidden)return;
   const row=current,owner=identity,request=++audienceEpoch;
   const applies=()=>request===audienceEpoch&&owner===identity&&!section.hidden&&!document.hidden;
   void readAudience(row,force).then(value=>{
     if(!applies())return;
     const counter=get('wxHomeAudience');
     if(!Number.isSafeInteger(value?.total)){
       if(counter.dataset.observed===undefined)received('wxHomeAudience','粉丝数暂不可用');
       counter.dataset.unavailable='';
       received('wxHomeAudienceStamp',wechatStatisticsMessage(value?.reason));
       return;
     }
     counter.removeAttribute('data-unavailable');
     paintAudience(counter,value);
     if(value.asOf&&value.stale)received('wxHomeAudienceStamp','上次成功读取 {0} · {1}',date(value.asOf/1000),ui.message(wechatStatisticsMessage(value.reason)));
     else if(value.asOf)received('wxHomeAudienceStamp','数据截至 {0}',date(value.asOf/1000));
     else if(value.stale)received('wxHomeAudienceStamp','上次统计时间未返回 · {0}',ui.message(wechatStatisticsMessage(value.reason)));
     else received('wxHomeAudienceStamp','微信未返回统计时间');
   }).catch(()=>{}).finally(()=>{
     if(applies())audienceTimer=setTimeout(()=>refreshAudience(true),60000);
   });
 }
 document.addEventListener('visibilitychange',()=>{
   if(document.hidden){clearTimeout(audienceTimer);audienceEpoch++;}else refreshAudience(true);
 });
 get('wxHomeRefresh').onclick=()=>load(true);
 return {target(row){
   const id=row?tuple(row):'';
   if(identity===id)return;
   clearTimeout(audienceTimer);audienceEpoch++;
   identity=id;current=row;epoch++;reset();
   get('wxHomeAudience').removeAttribute('data-observed');
   get('wxHomeAudience').removeAttribute('data-unavailable');
   received('wxHomeAudience','');received('wxHomeAudienceStamp','');
   get('wxHomeData').hidden=!row;get('wxHomeEmpty').hidden=Boolean(row);
   if(row)load();
 }};
}
'''
