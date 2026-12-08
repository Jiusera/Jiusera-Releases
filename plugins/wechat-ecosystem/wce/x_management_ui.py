"""X adapter for the accepted native management workspace."""
from .x_schedule_ui import HTML as SCHEDULE_HTML
from .x_operating_ui import HTML as OPERATING_HTML
from .x_publish_ui import HTML as PUBLISH_HTML, SCRIPT as PUBLISH_SCRIPT

from .management_locale import FALLBACK
from .openahoy_action_ui import icon as action_icon
from .x_work_calendar_ui import HTML as CALENDAR_HTML, STYLE as CALENDAR_STYLE

HOME_HTML = '<style>'+CALENDAR_STYLE+'</style>'+ '''<style>
.oa-x-workspace:has(#xHome:not([hidden])) #xAccountEvidence{display:none}
#xHome.oa-x-home{container-type:inline-size;min-width:0;padding-block:6px 16px}
#xHome:not([hidden]){display:block}
.oa-x-home-layout{display:grid;gap:clamp(14px,1.6vw,23px);align-items:start}
.oa-x-home-main,.oa-x-home-side{display:grid;gap:clamp(14px,2vw,21px);min-width:0}
.oa-x-home-main{container-type:inline-size}
@container(min-width:610px){
 .oa-x-home-layout{grid-template-columns:minmax(0,1fr) clamp(218px,32%,324px)}
 .oa-x-work-calendar{grid-column:1/-1}
}
@container(min-width:880px){
 .oa-x-home-layout{grid-template-columns:minmax(0,1fr) clamp(205px,23%,300px) clamp(202px,24%,342px)}
 .oa-x-work-calendar{grid-column:auto}
}
.oa-x-workspace:has(#xHome:not([hidden])) #nativeWorkspace>.oa-account-header>.oa-heading{display:none}
.oa-x-home-top{
 display:grid;gap:clamp(18px,3cqi,29px);padding:clamp(15px,3.4cqi,34px);border-radius:22px;
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control)
}
#accountCurrent:has(#xAccountHeaderAvatar:not([hidden])){display:flex;gap:11px;align-items:center;min-width:0}
#xAccountHeaderAvatar:not([hidden]){display:flex;flex:none}
#accountCurrent:has(#xAccountHeaderAvatar:not([hidden]))>div{min-width:0}
#xAccountHeaderAvatar .avatar{--x-profile-size:clamp(33px,4vw,48px);width:var(--x-profile-size);height:var(--x-profile-size);
 min-width:var(--x-profile-size);flex:0 0 var(--x-profile-size);box-sizing:border-box;border-radius:50%;overflow:hidden}
#xAccountHeaderAvatar .avatar img,#xHomeProfileAvatar .avatar img{display:block;object-fit:cover;width:100%;height:100%}
#xAccountHeaderAvatar[hidden]{display:none}
.oa-x-home-identity{display:flex;align-items:center;gap:clamp(14px,3cqi,31px);min-width:0}
#xHomeProfileAvatar{flex:none;display:grid;place-items:center;padding:4px;border-radius:50%;
 border:1px solid color-mix(in srgb,var(--wb-active) 38%,var(--line));
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control)}
#xHomeProfileAvatar .avatar{--avatar-size:clamp(68px,16cqi,121px);width:var(--avatar-size);height:var(--avatar-size);
 border-radius:50%;overflow:hidden;font-size:clamp(28px,4.9cqi,54px);font-weight:650;
 display:grid;place-items:center;color:var(--ink);background:color-mix(in srgb,var(--wb-active) 23%,var(--oh-surface))}
.oa-x-home-handle{display:block;font-size:clamp(13px,1.6cqi,16px);color:var(--muted);overflow-wrap:anywhere}
#xHomeProfileName{margin:0 0 5px;font-size:clamp(22px,4.1cqi,43px);letter-spacing:-.032em;line-height:1.15;overflow-wrap:anywhere;text-wrap:balance}
#xHomeAuthorization{margin:7px 0 0;color:var(--muted);font-size:12px}
#xHomeAuthorization:empty{display:none}
.oa-x-home-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));margin:0;
 padding:clamp(11px,1.9cqi,20px) 0;border-block:1px solid var(--line)}
.oa-x-home-metrics>div{display:grid;gap:5px;min-width:0;justify-items:center;padding-inline:5px;text-align:center}
.oa-x-home-metrics>div+div{border-inline-start:1px solid var(--line)}
.oa-x-home-metrics dt{font-size:12px;color:var(--muted)}
.oa-x-home-metrics dd{grid-row:1;margin:0;font-size:clamp(17px,3.1cqi,34px);font-weight:750;line-height:1.1;
 letter-spacing:-.045em;font-variant-numeric:tabular-nums;overflow-wrap:anywhere;max-width:100%}
.oa-x-home-details{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:14px 25px}
.oa-x-home-details h2,.oa-x-home-details p,.oa-x-home-details dl,.oa-x-home-details dd{margin:0}
.oa-x-home-details h2,.oa-x-home-details dt{font-size:12px;color:var(--muted);font-weight:600}
#xHomeProfileBio{margin-top:5px;line-height:1.6;white-space:pre-line;overflow-wrap:anywhere}
.oa-x-home-details dl{display:grid;gap:8px}
.oa-x-home-details dl>div{display:flex;align-items:baseline;justify-content:space-between;gap:7px 14px}
.oa-x-home-details dt{flex:none;white-space:nowrap}
.oa-x-home-details dd{min-inline-size:0;font-size:13px;overflow-wrap:anywhere;text-align:end;font-variant-numeric:tabular-nums}
.oa-x-home-profile-footer{display:flex;align-items:center;justify-content:space-between;gap:8px 16px;flex-wrap:wrap}
#xHomeProfileStatus{margin:0;color:var(--muted);font-size:12px}
.oa-x-home-profile-actions{width:min(100%,310px);margin-inline-start:auto}
#xHome :is(.oa-x-home-nav,.oa-x-home-profile-actions){
 display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:1fr;gap:8px
}
#xHome :is(.oa-x-home-nav,.oa-x-home-profile-actions)>button{
 display:flex;justify-content:center;align-items:center;gap:7px;min-inline-size:0;min-block-size:44px;
 margin:0;padding:7px clamp(6px,1cqi,11px);text-align:center;white-space:normal;overflow-wrap:anywhere;line-height:1.35
}
#xHome .oa-x-home-nav>button{min-block-size:52px}
#xHome :is(.oa-x-home-nav,.oa-x-home-profile-actions)>button>.oa-fill{flex:none}
.oa-x-home-report{
 min-width:0;display:grid;gap:9px;margin:0;padding:clamp(12px,2.7cqi,24px);border-radius:18px;
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control);
 --x-home-line:light-dark(#146957,#65c2a9)
}
.oa-x-home-report figcaption{display:grid;gap:3px}
.oa-x-home-report h2,.oa-x-home-report p{margin:0}
.oa-x-home-report-caption{display:flex;align-items:baseline;justify-content:space-between;gap:4px 10px;flex-wrap:wrap}
.oa-x-home-report h2{font-size:clamp(15px,2.6cqi,20px)}
.oa-x-home-report p{font-size:12px;color:var(--muted)}
.oa-x-home-report p:empty{display:none}
.oa-x-home-plot{position:relative;height:clamp(75px,15cqi,112px)}
.oa-x-home-plot:not(:has(canvas:not([hidden]))){display:none}
.oa-x-home-plot canvas{position:absolute;inset:0;display:block;width:100%;height:100%;color:var(--x-home-line)}
.oa-x-home-report [hidden]{display:none}
.oa-x-home-report ol{
 list-style:none;display:grid;grid-template-columns:repeat(7,minmax(0,1fr));margin:0;padding:0;text-align:center
}
.oa-x-home-report li{
 display:grid;gap:4px;min-width:0;color:var(--muted);font-size:clamp(9px,1.8cqi,11px);
 font-variant-numeric:tabular-nums
}
.oa-x-home-report li strong{font-size:12px;color:var(--ink);overflow-wrap:anywhere}
.oa-x-home-report li:last-child strong{color:var(--x-home-line)}
@container(max-width:462px){
 .oa-x-home-details{grid-template-columns:minmax(0,1fr)}
 .oa-x-home-details dl{border-top:1px solid var(--line);padding-top:11px}
}
.oa-x-home-work{display:grid;gap:12px;min-width:0}
.oa-x-home-work:not(:has(>.panel:not([hidden]))){display:none}
#xHome .oa-x-home-work>.panel{
 display:grid;gap:9px;min-width:0;margin:0;padding:clamp(12px,1.3vw,18px);
 border:0;border-radius:18px;background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control)
}
#xHome .oa-x-home-work>.panel[hidden]{display:none}
.oa-x-home-work :is(p,h2){margin:0;overflow-wrap:anywhere}
.oa-x-home-work h2{font-size:clamp(15px,1.2vw,18px)}
.oa-x-home-work ol{display:grid;align-content:start;gap:8px;padding:0;margin:0;list-style:none;overflow-wrap:anywhere}
.oa-x-home-work :is(ol,p):empty{display:none}
.oa-x-home-work li{min-width:0;padding-block:2px}
.oa-x-home-work li+li{padding-block-start:9px;border-block-start:1px solid var(--line)}
.oa-x-home-work button{
 min-height:44px;max-inline-size:100%;white-space:normal;overflow-wrap:anywhere;text-align:start
}
.oa-x-home-work small,.oa-x-home-schedule-copy{display:flex;gap:4px 8px;align-items:baseline;flex-wrap:wrap}
.oa-x-home-work small{margin-block-start:5px;color:var(--muted);font-variant-numeric:tabular-nums}
.oa-x-home-work time[hidden]{display:none}
</style>
<section id="xOverview" aria-label="X 平台总览" hidden>
 <section id="xToday" aria-labelledby="xTodayTitle">
  <header>
   <div><h2 id="xTodayTitle">今日运营</h2><span id="xTodayDate"></span></div>
   <div class="x-today-actions">
    <div class="x-today-range" role="group" aria-label="运营日期">
     <button id="xTodayPrev" type="button" aria-label="前一天" title="前一天">‹</button>
     <input id="xTodayChoose" type="date" aria-label="选择运营日期">
     <button id="xTodayNext" type="button" aria-label="后一天" title="后一天">›</button>
     <button id="xTodayReset" type="button">今天</button>
    </div>
    <button id="xTodayVerify" class="primary" type="button" aria-describedby="xTodayVerifyHint" disabled>核对当日</button>
    <span id="xTodayVerifyHint">只查有原帖 ID 的待核项，X 可能计费。</span>
   </div>
  </header>
  <p id="xTodayStatus" role="status"></p>
  <table id="xTodayTable" hidden>
   <thead><tr><th scope="col">运营账号</th><th scope="col">本机已发</th>
    <th scope="col">线上核对</th><th scope="col">待发与待核</th></tr></thead>
   <tbody></tbody>
  </table>
 </section>
</section>
<section id="xHome" class="oa-x-home" aria-label="X 本号首页" hidden>
 <div class="oa-x-home-layout">
 <div class="oa-x-home-main">
 <section class="oa-x-home-top" aria-labelledby="xHomeProfileName">
  <header class="oa-x-home-identity">
   <span id="xHomeProfileAvatar"></span>
   <div><h1 id="xHomeProfileName"></h1><span id="xHomeProfileHandle" class="oa-x-home-handle"></span>
    <p id="xHomeAuthorization"></p></div>
  </header>
  <dl class="oa-x-home-metrics">
   <div><dt>粉丝</dt><dd id="xHomeFollowerNumber">—</dd></div>
   <div><dt>关注</dt><dd id="xHomeFollowingNumber">—</dd></div>
   <div><dt>发帖</dt><dd id="xHomePostNumber">—</dd></div>
  </dl>
  <div class="oa-x-home-details">
   <div><h2>简介</h2><p id="xHomeProfileBio"></p></div>
   <dl>
    <div><dt>X 用户 ID</dt><dd id="xHomeProfileID"></dd></div>
    <div><dt>创建时间</dt><dd id="xHomeProfileCreated"></dd></div>
    <div><dt>资料核对时间</dt><dd id="xHomeProfileObserved"></dd></div>
   </dl>
  </div>
  <div class="oa-x-home-profile-footer">
   <p id="xHomeProfileStatus" role="status" hidden></p>
   <div class="oa-x-home-profile-actions" role="group" aria-label="账号资料操作">
    <button type="button" id="xHomeProfileRefresh" class="quiet">'''+action_icon('refresh')+'''手动核对资料</button>
    <button type="button" id="xHomeRebind" title="完成授权后可能产生一次身份读取费用">'''+action_icon('swap')+'''重新绑定</button>
   </div>
  </div>
 </section>
 <figure class="oa-x-home-report" aria-labelledby="xHomeReportTitle">
  <figcaption>
   <h2 id="xHomeReportTitle">运营报表</h2>
   <div class="oa-x-home-report-caption"><p>近 7 日 · 本机已确认成功发帖 · 北京时间</p><p id="xHomeReportStatus" role="status"></p></div>
  </figcaption>
  <div class="oa-x-home-plot"><canvas id="xHomeReportPlot" aria-hidden="true" hidden></canvas></div>
  <ol id="xHomeReportDays" hidden></ol>
 </figure>
 </div>
 <div class="oa-x-home-side">
 <div class="oa-x-home-work">
  <section id="xHomePendingNotice" class="panel" aria-labelledby="xHomePendingTitle" hidden><h2 id="xHomePendingTitle">待发与待核</h2>
    <p id="xHomePendingState" class="help" role="status"></p><ol id="xHomePendingRows" role="list" tabindex="0" aria-labelledby="xHomePendingTitle"></ol></section>
  <section id="xHomeScheduleNotice" class="panel" aria-labelledby="xHomeScheduleTitle" hidden><h2 id="xHomeScheduleTitle">定时</h2>
    <p class="help oa-x-home-schedule-copy"><span id="xHomeScheduleState"></span>
     <time id="xHomeScheduleNext" data-time-label="下次 {0}" hidden></time>
     <time id="xHomeScheduleObserved" data-time-label="核对 {0}" hidden></time></p></section>
 </div>
 <nav class="oa-x-home-nav" aria-label="X 本号操作">
  <button type="button" id="xHomeTools" class="primary">'''+action_icon('post')+'''继续原稿 / 发帖</button>
  <button type="button" id="xHomeDraft">'''+action_icon('source_library')+'''写草稿</button>
  <button type="button" id="xHomeSchedule">'''+action_icon('schedule')+'''定时发布</button>
  <button type="button" id="xHomeSettings">'''+action_icon('gear')+'''设置</button><!-- x-account-actions -->
 </nav>
 </div>
 '''+CALENDAR_HTML+'''
 </div>
</section>'''

HTML = '''<style>
.oa-management.oa-native.oa-x-workspace .oa-content{
 scrollbar-gutter:stable
}
body.oa-management.oa-native.oa-x-workspace #nativeWorkspace:not([hidden]){
 grid-template-rows:max-content auto
}
.oa-x-workspace #nativeWorkspace>:is(.oa-account-header,#wechatWorkspaceMain){
 width:min(100%,1100px);margin-inline:auto;padding-inline:4px;box-sizing:border-box
}
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #nativeWorkspace>.oa-account-header{
 display:grid;min-block-size:48px;column-gap:8px;row-gap:0;align-items:center;
 grid-template-columns:max-content minmax(0,1fr) max-content max-content max-content;
 grid-template-areas:"back identity account-actions refresh bind"
}
.oa-account-secondary-actions{display:contents}
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #nativeWorkspace>.oa-account-header>.actions{display:contents}
.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #xPlatformBack{grid-area:back;justify-self:start}
.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #nativeWorkspace>.oa-account-header>.oa-heading{grid-area:identity;min-width:0}
.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #accountCurrent :is(#pageTitle,#accountCaption){
 display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap
}
.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #nativeWorkspace .oa-account-secondary-actions{
 display:flex;grid-area:account-actions;align-items:center;justify-content:end;gap:6px
}
.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) .oa-account-secondary-actions:not(:has(>button:not([hidden]))){display:none!important}
.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) .oa-account-secondary-actions button{min-height:36px;padding:6px 10px;line-height:1.3}
.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) .oa-account-header #refresh{grid-area:refresh}
.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) .oa-account-header #showAdd{grid-area:bind}
#xOverview{container-type:inline-size;min-width:0;box-sizing:border-box;padding-block:4px}
#xOverview:not([hidden]){display:grid;gap:8px;min-width:0}
.oa-native.oa-x-workspace #nativeWorkspace:has(#xOverview:not([hidden]))>.oa-footer{display:none}
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden])):has(#xCreditsOverview) .oa-content{
 padding-block-end:var(--x-balance-clearance,calc(var(--wb-dock) + 66px));
 scroll-padding-block-end:var(--x-balance-clearance,calc(var(--wb-dock) + 66px))}
.oa-native .wb-dock>#xCreditsOverview{
 --x-credit-height:36px;
 position:absolute;inset:auto auto calc(100% + var(--wb-dock-gap) + 2px) 50%;transform:translateX(-50%);
 box-sizing:border-box;inline-size:max-content;max-inline-size:calc(100vw - 20px);min-inline-size:0;
 display:flex;justify-content:center;align-items:center;gap:6px 10px;
 padding:6px 10px 6px 13px;border-radius:20px;
 background:var(--wb-panel);box-shadow:var(--wb-floating)}
.oa-native .wb-dock>#xCreditsOverview:has(#xCreditsSettings:not([hidden])){
 column-gap:6px;padding-inline:10px}
.oa-native .wb-dock-wrap:has(#wbDockTip:not([hidden])) #xCreditsOverview{inset-block-end:calc(100% + 36px)}
#xCreditsCurrentPayer{font-size:11px;font-weight:650;white-space:nowrap;max-inline-size:min(20em,55vw);
 min-inline-size:0;overflow:hidden;text-overflow:ellipsis}
#xCreditsAmounts{
 --x-credit-green:light-dark(#08734a,#66dc9b);--x-credit-red:#ff0000;
 min-inline-size:0;margin:0;font-size:11px}
#xCreditsAmounts>div{
 position:relative;box-sizing:border-box;display:flex;align-items:center;justify-content:center;
 min-inline-size:112px;block-size:var(--x-credit-height);padding-inline:9px;border-radius:999px;
 background:var(--wb-panel);box-shadow:var(--wb-raised);
 color:var(--x-credit-tone,var(--wb-ink));line-height:1;white-space:nowrap}
#xCreditsAmounts [data-balance-tone=green]{--x-credit-tone:var(--x-credit-green)}
#xCreditsAmounts [data-balance-tone=red]{--x-credit-tone:var(--x-credit-red)}
#xCreditsAmounts [data-balance-tone=transition]{
 --x-credit-tone:color-mix(in oklch shorter hue,var(--x-credit-red),var(--x-credit-green) var(--x-credit-progress))}
@media(forced-colors:none){
 #xCreditsAmounts :is([data-balance-tone=red],[data-balance-tone=transition]) dd{
  -webkit-text-stroke:.2px light-dark(#422322,#ffac9d)
 }
}
#xCreditsAmounts dd{display:flex;align-items:center;gap:6px;margin:0;font-weight:760;font-variant-numeric:tabular-nums}
#xCreditsAmounts :is(dt,time,.x-credit-spoken){position:absolute;inline-size:1px;block-size:1px;overflow:hidden;clip-path:inset(50%)}
.oa-management.oa-native[data-workbench] .wb-dock :is(#xCreditsRefresh,#xCreditsBindDeveloper){
 flex:none;inline-size:auto;block-size:var(--x-credit-height);min-block-size:var(--x-credit-height);
 gap:6px;padding-inline:10px;border-radius:999px}
.oa-management.oa-native[data-workbench] .wb-dock #xCreditsSettings{
 flex:none;inline-size:var(--x-credit-height);block-size:var(--x-credit-height);
 min-block-size:var(--x-credit-height);margin-inline-start:-1px;padding:0;border-radius:50%}
#xCreditsSettings .oa-icon{inline-size:15px;block-size:15px}
#xCreditsRefreshHint{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
#xCreditsRefreshStatus{
 position:absolute;inset:auto 8px calc(100% + 7px) auto;max-inline-size:min(330px,calc(100% - 16px));
 padding:6px 10px;border-radius:10px;background:var(--wb-panel);box-shadow:var(--wb-raised);
 color:var(--wb-ink);font-size:11px;line-height:1.4;pointer-events:none
}
#xCreditsRefreshStatus:empty{clip-path:inset(50%);width:1px;height:1px;padding:0;overflow:hidden}
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden])) #nativeWorkspace>.oa-account-header,
.oa-x-workspace:has(#xOverview:not([hidden])) #wechatWorkspaceMain>:not(#xOverview),
#xOverview>.x-payer-entries{display:none}
#xPlatformOverviewBack[aria-current="page"]{color:var(--wb-active);font-weight:700}
/* Overview and billing use one row; account pages keep their original header row. */
body.oa-management.oa-native.oa-x-workspace:has(:is(#xOverview,#xPayerPage):not([hidden])) #platformAccountRail{
 grid-row:1
}
body.oa-management.oa-native.oa-x-workspace:has(:is(#xOverview,#xPayerPage):not([hidden])) #nativeWorkspace:not([hidden]){
 min-block-size:100%;grid-template-rows:minmax(0,1fr)
}
body.oa-management.oa-native.oa-x-workspace:has(:is(#xOverview,#xPayerPage):not([hidden])) #nativeWorkspace>#wechatWorkspaceMain{
 grid-area:1/2;align-self:stretch;display:grid;align-items:start;min-block-size:0;container-type:inline-size
}
.oa-x-workspace #xOverview:not([hidden]){display:block;min-height:0;padding:5px 0 0}
@container(max-width:660px){.oa-x-workspace #xOverview:not([hidden]){padding-block-start:19px}}
#xToday{position:relative;inset-inline-start:var(--x-overview-center,50%);transform:translateX(-50%);
 inline-size:var(--x-overview-width,min(100%,960px));box-sizing:border-box;
 padding:clamp(10px,1.5vw,18px);border-radius:18px;
 background:color-mix(in srgb,var(--ink) 2%,var(--oh-surface));box-shadow:var(--oh-control)}
#xToday header{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap}
#xToday h2{margin:0;font-size:clamp(17px,2vw,25px)}
#xTodayDate,#xTodayStatus,#xToday td small,#xTodayVerifyHint{font-size:12px;color:var(--muted)}
#xTodayDate{display:block;margin-block-start:4px}
#xTodayStatus{margin:8px 0 0}
#xTodayStatus:empty{display:none}
#xToday .x-today-actions,#xToday .x-today-range{display:flex;align-items:center;gap:6px;min-inline-size:0;flex-wrap:wrap}
#xToday .x-today-range input{
 box-sizing:border-box;inline-size:135px;min-inline-size:0;padding:4px 6px;font-size:12px
}
#xToday .x-today-range button{min-inline-size:30px}
#xToday .x-today-actions{justify-content:flex-end}
#xTodayVerifyHint{flex-basis:100%;text-align:end}
#xToday table{table-layout:fixed;width:100%;border-collapse:collapse;margin-block-start:12px;
 font-size:13px;line-height:1.45}
#xToday th,#xToday td{text-align:start;vertical-align:middle;padding:10px min(1.1vw,14px);overflow-wrap:anywhere}
#xToday thead th{color:var(--muted);font-weight:550}
#xToday thead th:nth-child(2){width:14%}
#xToday thead th:nth-child(3){width:24%}
#xToday thead th:nth-child(4){width:18%}
#xToday tbody tr{border-block-start:1px solid color-mix(in srgb,var(--ink) 12%,transparent)}
#xToday th:first-child,#xToday td:first-child{padding-inline-start:0}
#xToday th:last-child,#xToday td:last-child{padding-inline-end:0}
#xToday th small,#xToday td small{display:block;font-weight:400}
#xToday button{padding:4px 8px;min-height:32px;font-size:inherit}
#xToday .x-today-account{
 display:grid;justify-items:start;gap:2px;max-inline-size:100%;padding-inline-start:0;text-align:start;background:none;box-shadow:none
}
#xToday .x-today-account span{text-align:start;min-inline-size:0;overflow-wrap:anywhere}
#xToday .x-today-account[data-expanded=true]{color:var(--oh-selected,var(--ink))}
#xToday .x-today-count{font-weight:650;font-variant-numeric:tabular-nums}
#xToday .x-today-detail td{padding-block:2px 12px}
#xToday .x-today-records{list-style:none;margin:0;padding:0}
#xToday .x-today-records li{
 display:grid;grid-template-columns:minmax(0,1fr) minmax(90px,24%) auto;gap:10px;
 align-items:start;min-inline-size:0;padding:9px 7px;border-block-start:1px solid color-mix(in srgb,var(--ink) 8%,transparent)
}
#xToday .x-today-records li:first-child{border-block-start:0}
#xToday .x-today-records p{margin:0}
#xToday .x-today-state{font-size:12px;font-weight:600;color:var(--muted)}
#xToday .x-today-state[data-state=MATCHED]{color:light-dark(#08734a,#77dca8)}
#xToday .x-today-state:is([data-state=MISMATCH],[data-state=PARTIAL]){color:light-dark(#8b4d19,#e9a971)}
@container(max-width:500px){
 #xToday th,#xToday td{padding-inline:4px}
 #xToday thead th:nth-child(2){width:16%}
 #xToday thead th:nth-child(3){width:27%}
 #xToday thead th:nth-child(4){width:20%}
 #xToday .x-today-actions{justify-content:flex-start}
 #xToday .x-today-records li{grid-template-columns:minmax(0,1fr) auto;gap:5px 8px}
 #xToday .x-today-records li>:first-child{grid-column:1/-1}
 #xTodayVerifyHint{text-align:start}
}
@media (min-width:960px),(max-width:699px){
 body.oa-management.oa-native.oa-x-workspace:has(#xHome:not([hidden])) .oa-content{
  padding-inline:var(--oa-rail-edge);scrollbar-gutter:stable both-edges
 }
 body.oa-management.oa-native.oa-x-workspace:has(#xHome:not([hidden])) #nativeWorkspace:not([hidden]){
  --x-home-gutter:max(calc(var(--oa-rail-width) + var(--oa-account-gap)),var(--wb-tool-gutter));
  grid-template-columns:var(--x-home-gutter) minmax(0,1fr) var(--x-home-gutter);column-gap:0
 }
 body.oa-management.oa-native.oa-x-workspace:has(#xHome:not([hidden])) #platformAccountRail{
  inline-size:var(--oa-rail-width)
 }
}
@media (min-width:1400px) and (min-height:700px){
 body.oa-management.oa-native.oa-x-workspace:has(#xHome:not([hidden])) #nativeWorkspace:not([hidden]){
  block-size:100%;grid-template-rows:max-content minmax(0,1fr)
 }
 body.oa-management.oa-native.oa-x-workspace:has(#xHome:not([hidden])) #nativeWorkspace>#wechatWorkspaceMain{
  block-size:100%;min-block-size:0;width:min(100%,1448px)
 }
 #xHome.oa-x-home{block-size:100%;box-sizing:border-box}
 #xHome .oa-x-home-layout{block-size:100%;grid-template-rows:minmax(0,1fr);align-items:stretch}
 #xHome :is(.oa-x-home-main,.oa-x-home-side,.oa-x-work-calendar){min-block-size:0}
 #xHome .oa-x-home-main{grid-template-rows:max-content minmax(146px,1fr)}
 #xHome .oa-x-home-top{gap:clamp(9px,1.7cqi,15px)}
 #xHome #xHomeProfileBio{line-height:1.48}
 #xHome .oa-x-home-report{grid-template-rows:auto minmax(52px,1fr) auto;row-gap:5px}
 #xHome .oa-x-home-report p{line-height:1.35}
 #xHome .oa-x-home-report li{line-height:1.3}
 #xHome .oa-x-home-plot{block-size:auto}
 #xHome .oa-x-home-side{grid-template-rows:minmax(130px,1fr) auto}
 #xHome .oa-x-home-work{contain:size;grid-template-rows:minmax(0,1fr) auto}
 #xHome .oa-x-home-work:not(:has(#xHomeScheduleNotice:not([hidden]))){grid-template-rows:minmax(0,1fr)}
 #xHome #xHomePendingNotice{grid-template-rows:auto auto minmax(0,1fr);overflow:hidden}
 #xHome #xHomePendingNotice:has(#xHomePendingState:empty){grid-template-rows:auto minmax(0,1fr)}
 #xHomePendingRows{overflow:auto;overscroll-behavior:contain;scrollbar-gutter:stable}
}
@media(max-width:1080px){
 body.oa-management.oa-native.oa-x-workspace:has(#xHome:not([hidden])) #nativeWorkspace>.oa-account-header{
  grid-template-columns:minmax(0,1fr) max-content max-content;
  grid-template-areas:"back refresh bind" "identity identity identity" "account-actions account-actions account-actions"
 }
 .oa-x-workspace:has(#xHome:not([hidden])) #nativeWorkspace>.oa-account-header>.oa-heading{margin-block-start:8px}
 .oa-x-workspace:has(#xHome:not([hidden])) #nativeWorkspace .oa-account-secondary-actions{justify-content:start;flex-wrap:wrap;margin-block-start:8px}
}
@container(max-width:300px){
 #xToday .x-today-range input{inline-size:121px}
 #xToday .x-today-range{gap:4px}
 #xToday .x-today-range button{min-inline-size:25px;padding-inline:4px}
 #xToday table{font-size:12px}
}

.oa-x-binding-open #settingsPanel>.oa-context-tabs{display:none!important}
.oa-x-capabilities{flex:none;padding:12px 14px;margin-bottom:12px;border:1px solid var(--line,#dce4e1);border-radius:12px;background:var(--surface,#fff);font-size:12px;line-height:1.5}
.oa-x-capabilities h2{font-size:14px;margin:0 0 8px}.oa-x-features{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:0;padding:0;list-style:none}.oa-x-features li{min-width:0;padding:7px 9px;border-radius:7px;background:var(--bg,#f6f8fa)}.oa-x-features strong,.oa-x-features span{display:block}.oa-x-features span,.oa-x-capabilities p{color:var(--muted,#61746c)}.oa-x-capabilities p{margin:8px 0 0}.oa-native #settingsPanel:has(#xSettings:not([hidden])){overflow:auto}
@media(max-width:560px){.oa-x-features{grid-template-columns:repeat(2,minmax(0,1fr))}}
.oa-x-app-fields,.oa-x-balance{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,145px),1fr));gap:8px}
.oa-x-app-fields input{box-sizing:border-box;width:100%}.oa-x-balance>div{padding:8px 10px;border-radius:8px;background:var(--tint)}
.oa-x-balance dt{color:var(--muted);font-size:12px}.oa-x-balance dd{margin:4px 0 0;font-weight:600;font-variant-numeric:tabular-nums}
#xPayerRebind{align-self:flex-start}
.oa-x-binding-step{margin:6px 0;padding:8px 12px;border-radius:10px;background:var(--oa-fill,var(--bg))}
.oa-x-binding-step h4{margin:0 0 6px;font-size:13px}
.oa-management.oa-native #xSettings:has(>#xAuthorization:not([hidden])){max-inline-size:620px}
#xAuthorization p:empty{display:none}
#xAuthorization .oa-x-setup-help{margin:4px 0;font-size:11px}
#xAuthorization #xSaveApplication{margin-top:5px}
.oa-management.oa-native .oa-x-binding-step input{background:var(--surface)}
.oa-management.oa-native #xSettings:has(>#xAuthorization:not([hidden]))>:not(#xAuthorization,#xWorkspaceBack){display:none!important}
.oa-x-publication-spending{margin-block:6px 14px}.oa-x-publication-spending label{display:flex;align-items:center;gap:8px;min-height:36px}
.oa-x-callback{display:block;overflow-wrap:anywhere}.oa-x-billing-actions{display:flex;gap:8px;flex-wrap:wrap}
</style><section id="xCapabilities" class="oa-x-capabilities" aria-label="X 平台能力" hidden>
<h2>X 平台能力</h2><ul class="oa-x-features"><li><strong>账号与帖子</strong><span>授权、资料、原文上下文</span></li><li><strong>主动发现</strong><span>人物、主题、交友、指定回复</span></li><li><strong>文字、图片、GIF 与视频</strong><span>官方上传、异步处理、发帖与独立读回；实际格式和权益由 X 核验</span></li><li><strong>按原帖回复</strong><span>官方条件允许时执行、关系读回</span></li></ul>
<p>以上为已实现接口；实际可用性以本号授权、宿主工具和 X 返回为准。</p><p>“项目与 Skills”可设置主题、创作方法与回复风格；保存不自动开启互动。X 官方不允许自动点赞；AI 自动回复须事先获得 X 书面批准。</p></section>
<section id="xSettings" class="panel" data-platform-id="x" hidden>
<button id="xPayerRebind" type="button" title="完成授权后可能产生一次身份读取费用">'''+action_icon('swap')+'''重新绑定</button>
<button id="xAccountCostSettings" type="button">'''+action_icon('gear')+'''费用开关</button>
<section id="xPublicationSpending" class="oa-x-publication-spending" hidden aria-label="X 发帖费用">
<label><input id="xPublicationSpendingToggle" type="checkbox" role="switch" aria-describedby="xPublicationSpendingHint">允许发帖产生费用</label>
<p id="xPublicationSpendingHint" class="help">仅适用于当前账号的发帖、原稿配图、必要查重和原帖核对。关闭后，定时发布也会等待打开。</p>
<p id="xPublicationSpendingStatus" class="help" role="status"></p>
</section>
<section aria-label="X 内容生产与发布" class="oa-x-production"><h3>内容生产与发布</h3>
<p id="xProductionAccount" class="help" hidden>选择已绑定的 X 账号。</p>
<div id="xProductionPreferences" class="oa-x-production-preferences"></div>
<p id="xProductionConfigStatus" class="help" role="status"></p>
<div class="actions oa-peer-actions"><button id="xProduceNow" class="primary" disabled>'''+action_icon('post')+'''立即生产并发布</button><button id="xProductionResult" hidden>'''+action_icon('receipt')+'''查看原任务结果</button><button id="xProductionSchedule" disabled>'''+action_icon('schedule')+'''配置定时生产发布</button><button id="xProductionEdit">'''+action_icon('gear')+'''查看生效偏好</button></div>
<p id="xProductionStatus" class="notice" role="status">一次启动由当前 Codex 完成新文字、新配图、公开发布及真实链接读回。</p>
<section id="xProductionResume" hidden><h3 class="oa-content-heading">接续原 X 请求</h3>
 <dl hidden><dt>X 账号</dt><dd><span id="xResumeAccount"></span> <code id="xResumeConnection"></code></dd>
 <dt>原上传 ID</dt><dd><code id="xResumeUpload"></code></dd>
 <dt>原发帖 ID</dt><dd><code id="xResumePost"></code></dd></dl>
 <p class="help">从本号原生入口查询并接续原稿。需要时可复制原请求信息。</p>
 <button id="xResumeNative" type="button">'''+action_icon('post')+'''在本号继续原稿</button><button id="xResumeCopy" type="button">'''+action_icon('receipt')+'''复制接续指令</button>
 <p id="xResumeStatus" class="help" role="status"></p>
 <textarea id="xResumeText" rows="5" readonly hidden aria-label="原 X 请求接续指令"></textarea>
</section>
<p class="help">使用已保存的本号配置。未关联项目或选填项为空时沿默认方法；保存配置不会启动任务。发送后请查看当前聊天，重新打开本页不代表原任务已结束。</p></section>
<section id="xAuthorization" hidden><h3 id="xBindingTitle">绑定 X 账号</h3><p id="xBindingTarget" class="help"></p>
<section id="xBindingAppSetup" class="oa-x-binding-step"><h4>配置 X Developer Console 应用</h4>
<div class="actions"><button id="xSetupAssist" type="button">让 Codex 协助创建 X 应用</button><button id="xBindingConsole" type="button">打开 X Developer Console</button></div>
<p id="xSetupStatus" class="help" role="status"></p>
<section id="xManualSetup"><h4 class="oa-content-heading">应用资料</h4>
<section class="oa-x-setup-help"><h5 class="oa-content-heading">回调地址与应用要求</h5>
<p class="help">使用启用读写权限的 Native App。X 费用由该应用的开发者账户承担。</p>
<code class="oa-x-callback" id="xCallback"></code>
</section>
<div class="oa-x-app-fields"><label>应用名称<input id="xApplicationName" maxlength="80"></label><label>OAuth 2.0 Client ID<input id="xClientId" maxlength="4096" spellcheck="false" autocomplete="off"></label></div>
<div class="actions"><button id="xSaveApplication" type="button">保存应用资料</button></div>
</section>
<p id="xSaveApplicationStatus" class="help" role="status"></p>
</section><section class="oa-x-binding-step"><h4 id="xBindingActionTitle">在 X 授权</h4>
<p id="xAuthorizationHint" class="help"></p>
<div class="actions"><button id="xSwitchAccount" type="button" hidden>前往 X 切换账号</button><button id="xReauthorizeCurrent" class="primary" type="button" hidden>重新授权原应用</button><span id="xReauthCost" hidden>重新授权完成时会向 X 核对一次账号身份，X 可能对此读取计费。</span><button id="xAuthorize" type="button">授权已保存的应用</button><button id="xCheck">检查授权结果</button><button id="xCancel" hidden>取消本次授权</button></div>
<p id="xStatus" class="notice" role="status">正在读取 X 设置…</p>
</section></section>
<section id="xBilling" hidden><h3 id="xBillingTitle" class="oa-content-heading" tabindex="-1">账单与余额</h3>
<p id="xBillingApplication" class="help"></p><p class="help">余额属于开发者账户。同一应用上的多个 X 账号共用余额。</p>
<dl id="xBillingBalance" class="oa-x-balance" hidden><div><dt>总余额</dt><dd id="xTotalBalance"></dd></div><div><dt>预付余额</dt><dd id="xPrepaidBalance"></dd></div><div><dt>免费额度</dt><dd id="xFreeBalance"></dd></div></dl>
<ul id="xFreeGrants" hidden></ul><p id="xBillingStatus" class="notice" role="status"></p>
<div class="oa-x-billing-actions oa-peer-actions"><button id="xRefreshBilling" type="button">'''+action_icon('refresh')+'''刷新余额</button></div></section></section>'''
HTML = HTML.replace('<section id="xProductionResume" hidden>', PUBLISH_HTML + '<section id="xProductionResume" hidden>')
HTML = HTML.replace('<section id="xAuthorization" hidden>', SCHEDULE_HTML + '<section id="xAuthorization" hidden>')
HTML = HTML.replace('<section id="xSchedulePanel"', OPERATING_HTML + '<section id="xSchedulePanel"')

SCRIPT = FALLBACK + r'''
window.OAXManagement = {
 mount(call,openLink,onBound,{captureSelection=()=>null,selectedAccount=()=>null,sendChatRequest,canSendChatRequest=()=>!!sendChatRequest,onStatusChange=()=>{}}={}){
  const $=id=>document.getElementById(id);let busy=false,ready=false,generation=0,timer=null,waiting=false,readAgain=false,lastBound='',authorizationHandle=null,bindingSelection=null;
  const capability=$('xCapabilities');
  const billingPanel=$('xBilling'), appName=$('xApplicationName'),clientId=$('xClientId');
  const format=()=>globalThis.OAUI||globalThis.OAPlainUI;
  let connections=[],billingEpoch=0,billingBusy=false,billingTarget=null,lastBillingCheck=null;
  let setup=null,setupTimer=null,filled=null,target=null,authorizationTarget=null,authorizationForm=null,saved=null;
  const fields=()=>({application_name:appName.value.trim(),client_id:clientId.value.trim()});
  const matchesSaved=()=>saved&&Object.entries(fields()).every(([key,value])=>saved.draft[key]===value);
  const accountArgs=request=>request.cid?{connection_id:request.cid}:{};
  const handle=value=>typeof value==='string'&&/^[A-Za-z0-9_]{1,15}$/.test(value)?value:'';
  const say=(text,error=false,...values)=>{(globalThis.OAUI||globalThis.OAPlainUI).set($('xStatus'),text,...values);$('xStatus').className='notice'+(error?' error':'');};
  const buttons=()=>{for(const id of ['xCheck','xCancel'])$(id).disabled=!ready||busy;
   const hasFields=!!appName.value.trim()&&!!clientId.value.trim();
   $('xSaveApplication').disabled=!ready||busy||!target||target.loading||!hasFields||!!matchesSaved();
   $('xAuthorize').disabled=!ready||busy||!target||waiting||!matchesSaved();
   $('xReauthorizeCurrent').hidden=!target?.cid||target.scopeOnly;
   $('xAuthorize').hidden=Boolean(target?.scopeOnly);
   $('xReauthCost').hidden=!target?.cid||target.scopeOnly;
   $('xReauthorizeCurrent').disabled=!ready||busy||!target?.cid||waiting;
   $('xSwitchAccount').hidden=!target?.cid||target.scopeOnly;
   $('xSwitchAccount').disabled=!ready||busy||waiting;
   $('xBindingConsole').disabled=!ready||busy||!target;
   const assist=$('xSetupAssist');assist.hidden=!sendChatRequest;assist.disabled=!ready||busy||!!setup||!!target?.loading;
  };
  const errors={X_BINDING_IDENTITY_FREE_UNVERIFIED:'新增账号、更换应用或扩展授权的身份读取费用尚未核实。已有账号可选「重新授权原应用」。',X_OWN_CLIENT_ID_REQUIRED:'请输入你自己应用的 OAuth 2.0 Client ID。',X_APPLICATION_NAME_INVALID:'请输入有效的应用名称。',X_SELECT_EXISTING_ACCOUNT:'这个账号已绑定。请选择该账号，再点击「为当前账号切换应用」。',X_APPLICATION_CHANGED:'应用已切换，请刷新后检查当前账号。',X_APPLICATION_REQUIRED:'Jiusera 的 X 接入暂未就绪，请联系产品维护者。',X_CALLBACK_PORT_BUSY:'本机已有 X 授权正在进行，请回到原授权页面完成或取消。',X_AUTHORIZATION_IN_PROGRESS:'本机已有 X 授权正在进行，请在原页面完成或取消。',X_AUTHORIZATION_SESSION_MISMATCH:'此页面不是原授权会话，未取消其他授权。',X_AUTHORIZATION_ACCOUNT_MISMATCH:'重新授权返回的账号与所选账号不同，原绑定未替换。',X_AUTHORIZATION_DENIED:'你已在 X 页面取消授权。',X_AUTHORIZATION_SCOPES_INVALID:'X 未授予所需权限，请重新核对官方授权。',X_KEYCHAIN_ACCESS_REQUIRED:'请在系统钥匙串授权提示中处理访问请求。'};
  async function action(op,args={}){const current=generation,result=await call(op,args);if(!ready||current!==generation)throw new Error('X_VIEW_CLOSED');if(result?.isError||!result?.structuredContent)throw new Error(result?.structuredContent?.error||result?.content?.[0]?.text||'X_UNAVAILABLE');return result.structuredContent;}
  function stop(){if(timer!==null)clearTimeout(timer);timer=null;}
  function schedule(){stop();if(ready&&waiting&&document.visibilityState!=='hidden')timer=setTimeout(()=>{timer=null;requestRead();},1500);}
  function selected(){return connections.find(row=>row.connection_id===selectedAccount());}
  function updateBilling(){
   if(!billingPanel)return;
   const row=selected(),app=row?.application,target=row?.connection_id+':'+app?.selection;
   if(target===billingTarget)return;
   billingTarget=target;billingEpoch++;billingBusy=false;lastBillingCheck=null;
   $('xBillingBalance').hidden=true;$('xFreeGrants').hidden=true;$('xFreeGrants').replaceChildren();
   $('xRefreshBilling').disabled=app?.mode!=='OWN_APP';
   format().set($('xBillingApplication'),app?.mode==='OWN_APP'?'应用 {0} · Client ID 尾号 {1}':app?'现有应用':'选择已绑定的 X 账号。',app?.name||'',app?.client_id_suffix||'');
   format().set($('xBillingStatus'),app?.mode==='OWN_APP'?'余额接口的免费性未获确认。可在 X Developer Console 查看。':app?'切换到自己的开发者应用后可查看余额。':'');
  }
  async function readBilling(){
   updateBilling();
   const row=selected(),app=row?.application;
   if(!ready||billingBusy||app?.mode!=='OWN_APP')return;
   const epoch=billingEpoch;billingBusy=true;$('xRefreshBilling').disabled=true;
   const status=$('xBillingStatus');format().set(status,'正在读取 X 余额…');
   const isCurrent=()=>ready&&epoch===billingEpoch&&selectedAccount()===row.connection_id;
   try{
    const result=await action('BILLING',{connection_id:row.connection_id,expected_application:app.selection});
    if(!isCurrent())return;
    if(result.state==='UNAVAILABLE'&&result.reason==='X_CREDITS_FREE_UNVERIFIED'){
     format().set(status,'余额接口的免费性未获确认。可在 X Developer Console 查看。');return;
    }
    if(result.state!=='AVAILABLE'||result.connection_id!==row.connection_id||result.application!==app.selection||result.source!=='X_API'||result.currency!=='USD')throw new Error('X_APPLICATION_CHANGED');
    const money=new Intl.NumberFormat(document.documentElement.lang,{style:'currency',currency:'USD',maximumFractionDigits:6});
    for(const [id,key] of [['xTotalBalance','total_balance'],['xPrepaidBalance','prepaid_balance'],['xFreeBalance','free_balance']])$(id).textContent=money.format(result[key]);
    const grants=$('xFreeGrants');grants.replaceChildren();
    for(const grant of result.free_grants){
     const item=document.createElement('li');
     format().set(item,grant.expires_at?'免费额度 {0} · 到期 {1}':'免费额度 {0} · X 未提供到期日',
      money.format(grant.amount),grant.expires_at?new Date(grant.expires_at).toLocaleString(document.documentElement.lang):'');
     grants.append(item);
    }
    grants.hidden=!grants.childElementCount;$('xBillingBalance').hidden=false;
    lastBillingCheck=new Date(result.checked_at*1000).toLocaleString(document.documentElement.lang);
    format().set(status,'来源为 X API · {0}',lastBillingCheck);
   }catch(error){
    if(isCurrent()){
     $('xBillingBalance').hidden=true;$('xFreeGrants').hidden=true;
     const message=error.message==='X_HTTP_402'?'请在 X Developer Console 核对当前应用的余额和用量（402）。'
       :['X_HTTP_401','X_HTTP_403','X_REAUTHORIZATION_REQUIRED'].includes(error.message)
         ?'X 未授权读取余额，可在 X Developer Console 查看。':'暂时无法读取额度，请在 X Developer Console 查看。';
     format().set(status,message);
     if(lastBillingCheck){
      const previous=document.createElement('span');format().set(previous,'上次从 X API 读取 · {0}',lastBillingCheck);status.append(document.createElement('br'),previous);
     }
    }
   }finally{if(isCurrent()){billingBusy=false;$('xRefreshBilling').disabled=false;}}
  }
  async function load(){const value=await action('READ',authorizationHandle?{authorization_handle:authorizationHandle}:{});
   connections=value.connections||[];if($('xCallback'))$('xCallback').textContent=value.callback_uri||'';updateBilling();
   const status=value.authorization?.state;
   waiting=['AWAITING_AUTHORIZATION','EXCHANGING'].includes(status);
   $('xCancel').hidden=!waiting||target!==authorizationForm;
   if(!waiting)authorizationTarget=null;
   onStatusChange();
   if(waiting)lastBound='';
   if(status==='BOUND'){
    const bound=value.authorization?.result,cid=bound?.connection_id;
    if(target===authorizationForm){
     const username=handle(bound?.profile?.username);
     if(username)say('X 已核对并绑定：@{0}',false,username);
     else say('X 已授权并绑定：{0}',false,bound?.profile?.name||'');
    }
    if(cid&&cid!==lastBound){const current=generation;await onBound(cid,bindingSelection);if(ready&&current===generation)lastBound=cid;}
   }
   else if(target!==authorizationForm)say('');
   else if(['FAILED','DENIED'].includes(status)){
    const result=value.authorization?.result;
    const expected=handle(result?.expected_username)||handle(target?.username),returned=handle(result?.returned_username);
    if(result?.error==='X_AUTHORIZATION_ACCOUNT_MISMATCH'&&expected&&returned)
     say('目标是 @{0}，X 实际授权了 @{1}。原绑定已保留。请切换到目标账号，再发起一次授权。',true,expected,returned);
    else if(result?.diagnostic?.stage==='TOKEN_EXCHANGE'||result?.diagnostic?.stage==='IDENTITY_READ'){
     const stage=result.diagnostic.stage==='TOKEN_EXCHANGE'?'换取授权令牌':'读取 X 账号身份';
     const kind={TIMEOUT:'网络超时',TRANSPORT_ERROR:'连接中断',RESPONSE_DECODE_ERROR:'响应无法解码',
       HTTP_ERROR:'X 返回错误',RESPONSE_INVALID:'响应不完整'}[result.diagnostic.kind]||'结果未确认';
     const status=result.diagnostic.http_status;
     say('{0}失败（{1}），本机未保存授权。请核对官方页面后重新发起。',true,stage,
       Number.isInteger(status)?kind+' · HTTP '+status:kind);
    }else say(errors[result?.error]||'X 授权未完成，请核对官方应用、权限和 API 资格。',true);
   }
   else if(status==='AWAITING_AUTHORIZATION'&&target?.username)say('请在 X 授权页确认显示 @{0}，再点授权。',false,target.username);
   else if(status==='AWAITING_AUTHORIZATION')say('请在 X 官方页面核对账号并授权，完成后会自动显示账号。');
   else if(status==='EXCHANGING')say('正在与 X 核对授权结果，完成后自动刷新。');
   else if(status==='EXPIRED')say('本次授权已过期。请核对 X 登录账号，再从这里发起新的授权。',true);
   else if(status==='CANCELLED')say('已取消本次授权。');
   else say('');
  }
  async function run(fn){if(!ready||busy)return;const current=generation;busy=true;stop();buttons();try{await fn();}catch(e){if(ready&&current===generation){readAgain=false;say(errors[e.message]||'操作未完成（'+String(e.message).replace(/[^A-Z0-9_]/g,'').slice(0,80)+'），可手动检查连接状态。',true);}}finally{if(ready&&current===generation){busy=false;buttons();if(readAgain){readAgain=false;queueMicrotask(requestRead);}else schedule();}}}
  function requestRead(){if(!ready)return;if(busy){readAgain=true;return;}void run(load);}
  function returned(){if(ready&&document.visibilityState!=='hidden')requestRead();}
  function visibility(){if(document.visibilityState==='hidden')stop();else returned();}
  function closeAuthorization(){
   if(!target)return;
   target=null;filled=null;saved=null;
   stopSetup();appName.value='';clientId.value='';$('xAuthorization').hidden=true;
  }
  async function openAuthorization(existing=false, compact=false, {scopeOnly=false,original=false}={}){
   const cid=existing?selectedAccount():null;
   if(existing&&!cid)return false;
   let requestToLoad;
   if(!target||target.cid!==cid||target.scopeOnly!==scopeOnly){
    closeAuthorization();target={cid,scopeOnly,selection:captureSelection(),loading:!scopeOnly,username:cid?handle(selected()?.profile?.username):''};
    requestToLoad=target;
    format().set($('xSaveApplicationStatus'),'');
    format().set($('xSetupStatus'),'');say('');
   }else if(target.loadFailed){
    target.loading=true;target.loadFailed=false;requestToLoad=target;
   }
   format().set($('xBindingTitle'),original?'恢复原单授权':scopeOnly?'核对本号读取权限':'绑定 X 账号');
   $('xBindingAppSetup').hidden=scopeOnly;
   const user=target.username;
   if(cid)format().set($('xBindingTarget'),user?'当前账号：@{0}':'当前账号：{0}',user||cid);
   else format().set($('xBindingTarget'),'绑定新的 X 账号');
   format().set($('xAuthorizationHint'),target.username
    ?'授权目标：@{0}。请先在浏览器的 X 头像菜单切换到该账号。':'',target.username);
   $('xAuthorization').hidden=false;
   buttons();
   if(scopeOnly)return true;
   if(compact&&!clientId.value&&!appName.value&&!$('xSetupAssist').hidden&&!$('xSetupAssist').disabled)$('xSetupAssist').focus();
   else appName.focus();
   if(!requestToLoad)return !!target&&!target.loading;
   try{
    const value=await action('APP_DRAFT_READ',accountArgs(requestToLoad));
    if(target!==requestToLoad||!sameSetup(requestToLoad))return false;
    if(value.draft&&value.revision){
     saved=value;
     if(!appName.value&&!clientId.value){
      appName.value=value.draft.application_name;
      clientId.value=value.draft.client_id;
     }
     showSaveStatus();
    }
    return true;
   }catch(_){
    if(target===requestToLoad){
     target.loadFailed=true;
     format().set($('xSaveApplicationStatus'),'暂时无法读取已保存的应用资料，请重新打开应用设置。');
    }
    return false;
   }finally{
    if(target===requestToLoad){target.loading=false;buttons();}
   }
  }
  function showSaveStatus(){
   format().set($('xSaveApplicationStatus'),matchesSaved()
    ?'应用资料已保存。可单独前往 X 授权。'
    :appName.value||clientId.value?'应用资料尚未保存。':'');
  }
  async function saveApplication(event){
   if(!event.isTrusted||!target||target.loading||!sameSetup(target))return;
   const request=target;
   const input=fields();
   if(!input.application_name||!input.client_id)return;
   const userId=filled?.draft.client_id===input.client_id?filled.draft.user_id
    :saved?.draft.client_id===input.client_id?saved.draft.expected_user_id:null;
   await run(async()=>{
    $('xSaveApplication').setAttribute('aria-busy','true');
    format().set($('xSaveApplicationStatus'),'正在保存应用资料…');
    try{
     const value=await action('APP_DRAFT_SAVE',{...accountArgs(request),...input,...(userId?{expected_user_id:userId}:{})});
     if(target!==request||!sameSetup(request))return;
     if(!value.revision||!value.draft)throw new Error('X_APPLICATION_SAVE_UNCONFIRMED');
     saved=value;showSaveStatus();
    }catch(_){
     if(target===request)format().set($('xSaveApplicationStatus'),'未确认保存。可重试，或重新打开应用设置检查。');
    }finally{$('xSaveApplication').removeAttribute('aria-busy');}
   });
  }
  function openBilling(){billingPanel.hidden=false;$('xBillingTitle').focus();}
  function sameSetup(request){
   const current=captureSelection();
   return ready&&target?.cid===request.cid&&(!request.cid||selectedAccount()===request.cid)
     &&current?.epoch===request.selection?.epoch
     &&current?.intent===request.selection?.intent&&current?.platform===request.selection?.platform;
  }
  function stopSetup(message){
   clearTimeout(setupTimer);setupTimer=null;
   const previous=setup;setup=null;
   if(previous?.key)void call('SETUP_CANCEL',{panel_key:previous.key}).catch(()=>{});
   if(message)format().set($('xSetupStatus'),message);
   buttons();
  }
  function setupTargetChanged(){
   if(target&&!sameSetup(target)){closeAuthorization();return;}
   if(setup&&!sameSetup(setup))stopSetup('账号或页面已切换。请在目标账号重新发起，或粘贴公开 Client ID。');
   if(filled&&!sameSetup(filled)){
    if(clientId.value===filled.draft.client_id)clientId.value='';
    if(appName.value===filled.draft.application_name)appName.value='';
    filled=null;
    format().set($('xSetupStatus'),'账号或页面已切换。请在目标账号重新发起，或粘贴公开 Client ID。');
   }
  }
  function pollSetup(request){
   if(setup!==request)return;
   setupTimer=setTimeout(async()=>{
    if(setup!==request)return;
    if(!sameSetup(request)||Date.now()>=request.until){
     stopSetup('回填已结束。可粘贴公开 Client ID 继续。');return;
    }
    if(document.visibilityState==='hidden'){pollSetup(request);return;}
    try{
     const result=await action('SETUP_READ',{panel_key:request.key,...(request.cid?{connection_id:request.cid}:{})});
     if(setup!==request)return;
     if(!sameSetup(request)){setupTargetChanged();return;}
     if(result.state==='WAITING'){pollSetup(request);return;}
     if(result.state!=='READY'||!result.draft){stopSetup('回填已结束。可粘贴公开 Client ID 继续。');return;}
     if(appName.value||clientId.value){
      stopSetup('已保留表单内容。请核对后按需粘贴公开 Client ID。');return;
     }
     const draft=result.draft;
     if(request.cid&&request.cid!=='x-'+draft.user_id)throw new Error('X_AUTHORIZATION_ACCOUNT_MISMATCH');
     appName.value=draft.application_name;clientId.value=draft.client_id;
     filled={...request,draft};
     showSaveStatus();
     stopSetup('应用资料已填好。请核对后保存。');
    }catch(_){if(setup===request)stopSetup('回填已结束。可粘贴公开 Client ID 继续。');}
   },1500);
  }
  async function startSetup(event){
    if(!event.isTrusted||!target||target.loading||!sameSetup(target)||setup)return;
    const cid=target.cid,status=$('xSetupStatus');
    if(appName.value||clientId.value){
     if(!filled)format().set(status,'已保留表单内容。请核对后按需粘贴公开 Client ID。');
     return;
    }
    if(!canSendChatRequest()){
     format().set(status,'当前宿主无法发起聊天任务。可打开 X Developer Console 手动配置。');
     return;
    }
    if(waiting){
     format().set(status,errors.X_AUTHORIZATION_IN_PROGRESS);
     return;
    }
    const request={cid,selection:target.selection};setup=request;buttons();
    const accountHint=/^x-[0-9]{1,19}$/.test(cid)?'当前选中的已有 X 连接 ID 为 '+cid+'。':'当前没有指定已有连接。';
    format().set(status,'正在交给当前聊天…');
    let dispatchStarted=false;
    try{
     const opened=await action('SETUP_BEGIN',cid?{connection_id:cid}:{});
     request.key=opened.panel_key;request.until=Date.now()+opened.expires_in*1000;
     if(setup!==request||!sameSetup(request)){
      void call('SETUP_CANCEL',{panel_key:request.key}).catch(()=>{});return;
     }
     dispatchStarted=true;
     await sendChatRequest('请使用 $wechat-ecosystem:x-developer-app-setup，在 Codex 内置浏览器协助我创建或继续配置自己的 X Developer Native App。'+accountHint+
      '请使用插件提供的公开账号资料及回调配置，先核对官方 Developer Console 的当前账号，再帮我填写表单。一次性回填标识：'+opened.handoff);
     if(setup===request&&sameSetup(request)){
      format().set(status,'已交给当前聊天，可在聊天中继续。');pollSetup(request);
     }else if(setup===request)setupTargetChanged();
    }catch(error){
     if(setup!==request)return;
     if(error.message==='HOST_MESSAGE_UNAVAILABLE'){
      stopSetup('当前宿主无法发起聊天任务。可打开 X Developer Console 手动配置。');
     }else{
      stopSetup(dispatchStarted?'暂未确认交接。请先查看聊天，再决定是否手动发起。':'暂时无法启动辅助设置。可重试或打开 X Developer Console。');
     }
    }
  }
  $('xSetupAssist').onclick=startSetup;
  async function authorize(reuseCurrent=false,readScope='',expectedConnection='',assigned=null,original=null){await run(async()=>{
   if(!target||!sameSetup(target)||waiting||(!assigned&&(reuseCurrent?!target.cid:!matchesSaved()))||
      (expectedConnection&&target.cid!==expectedConnection))return;
   const request=target;
   const current=generation;
   const value=original?await action('ORIGINAL_AUTHORIZE',{...original,consent:true})
     :assigned?await action('DESKTOP_ADD',{...assigned,request_id:crypto.randomUUID().replaceAll('-',''),consent:true})
     :readScope?await action('OPERATIONS_AUTHORIZE',{connection_id:request.cid,scope:readScope})
     :reuseCurrent?await action('AUTHORIZE',{expected_connection_id:request.cid})
     :await action('APP_DRAFT_AUTHORIZE',{...accountArgs(request),revision:saved.revision});
   bindingSelection=request.selection;lastBound='';authorizationHandle=value.authorization_handle;
   authorizationTarget=request.cid;authorizationForm=request;waiting=true;onStatusChange();
   if(target!==request||!sameSetup(request)){
    await call('CANCEL',{authorization_handle:authorizationHandle});await load();return;
   }
   const u=new URL(value.authorization_url);
   if(u.origin!=='https://x.com'||u.pathname!=='/i/oauth2/authorize'||u.username||u.password||u.hash||
      ((assigned||original)&&(u.searchParams.get('redirect_uri')!==$('xCallback').textContent||
        u.searchParams.get('code_challenge_method')!=='S256')))throw new Error('X_AUTHORIZATION_URL_INVALID');
   try{await openLink(value.authorization_url);}
   catch(error){await load();throw error;}
   if(!ready||generation!==current)throw new Error('X_VIEW_CLOSED');
   await load();
  });}
  if(billingPanel){
   $('xRefreshBilling').onclick=readBilling;
  }
  $('xBindingConsole').onclick=async()=>{
   const request=target;
   if(!request)return;
   try{
    await openLink('https://console.x.com/');
    if(target===request&&sameSetup(request)&&selected()?.profile?.username)
     format().set($('xSetupStatus'),'请在 X Developer Console 核对或切换到 @{0}。',selected().profile.username);
   }
   catch(_){if(target===request)format().set($('xSetupStatus'),'当前宿主无法打开 X Developer Console。');}
  };
  $('xSaveApplication').onclick=saveApplication;
  $('xAuthorize').onclick=event=>{if(event.isTrusted)void authorize();};$('xCheck').onclick=requestRead;
  $('xReauthorizeCurrent').onclick=event=>{if(event.isTrusted)void authorize(true);};
  $('xSwitchAccount').onclick=async event=>{
   const request=target;
   if(!event.isTrusted||!request?.cid||!sameSetup(request)||waiting)return;
   try{
    await openLink('https://x.com/home');
    if(target===request&&sameSetup(request)&&request.username)
     say('请在 X 左侧头像菜单切换到 @{0}，再回这里授权。',false,request.username);
   }catch(_){if(target===request)say('宿主未能打开 X。请在同一浏览器打开 X 并切换账号。',true);}
  };
  for(const input of [appName,clientId])input.addEventListener('input',()=>{showSaveStatus();buttons();});
  $('xCancel').onclick=()=>run(async()=>{await action('CANCEL',{authorization_handle:authorizationHandle});await load();});
  addEventListener('focus',returned);document.addEventListener('visibilitychange',visibility);
  function deactivate(){generation++;billingEpoch++;billingTarget=null;ready=false;busy=false;waiting=false;readAgain=false;stop();setupTargetChanged();capability.hidden=true;buttons();}
  return {async activate(){ready=true;capability.hidden=false;buttons();await run(load);},authorize,reauthorize:()=>authorize(true),
   authorizeOriginal:original=>authorize(true,'',original.connection_id,null,original),
   openAuthorization,startSetup,openBilling,updateBilling,setupTargetChanged,closeAuthorization,deactivate,
   pendingAuthorization:cid=>authorizationTarget===cid&&waiting,
   dispose(){deactivate();removeEventListener('focus',returned);document.removeEventListener('visibilitychange',visibility);}};
 }
};
'''

SCRIPT += PUBLISH_SCRIPT

SCRIPT += r'''
function OAXBalanceFeedback(value,hasBalance){
 if(!value||value.state==='OBSERVED')return null;
 const codes={X_APP_BEARER_REQUIRED:'CREDENTIAL_REQUIRED',X_KEYCHAIN_ACCESS_REQUIRED:'KEYCHAIN_UNAVAILABLE',
  X_KEYCHAIN_UNAVAILABLE:'KEYCHAIN_UNAVAILABLE',X_KEYCHAIN_INVALID_ITEM:'CREDENTIAL_INVALID',
  X_HTTP_401:'UNAUTHORIZED',X_HTTP_403:'FORBIDDEN',X_HTTP_429:'RATE_LIMITED',X_CREDITS_RESPONSE_INVALID:'INVALID_RESPONSE',
  X_APP_BINDING_CHANGED:'APP_CHANGED',X_PAYER_SELECTION_CHANGED:'APP_CHANGED',X_DESKTOP_APP_REQUIRED:'APP_REQUIRED'};
 const reason=value.reason||codes[value.code]||({CHECKING:'IN_PROGRESS',APP_REQUIRED:'APP_REQUIRED',
  RATE_LIMITED:'RATE_LIMITED',WAITING:'RATE_LIMITED'})[value.state]||'UNCONFIRMED';
 const labels={
  IN_PROGRESS:'当前 App 正在查询余额。',
  CREDENTIAL_REQUIRED:'请配置当前 App 的 Bearer Token。',
  CREDENTIAL_INVALID:'本机保存的 App 凭据无效，请重新配置。',
  KEYCHAIN_UNAVAILABLE:'暂时无法从钥匙串读取当前 App 的凭据。',
  UNAUTHORIZED:'X 未接受当前 App 的 Bearer Token，请检查凭据。',
  FORBIDDEN:'X 拒绝当前 App 查询余额，请在官方控制台检查权限。',
  RATE_LIMITED:'X 已限流，请稍后再查。',
  TIMEOUT:'X 余额查询超时。',
  NETWORK:'连接 X 时网络中断。',
  X_SERVICE:'X 余额服务暂时异常。',
  INVALID_RESPONSE:'X 返回的余额数据无法核实。',
  LOCAL_UNAVAILABLE:'本机余额记录暂不可用。',
  REJECTED:'X 未接受本次余额查询。',
  APP_CHANGED:'当前 App 已变更，请在当前账户重新查看。',
  APP_REQUIRED:'请在开发者账户设置中确认唯一的当前 App。',
  UNCONFIRMED:'本次余额刷新结果待核。'
 };
 const parts=[OAUI.format(labels[reason]||labels.UNCONFIRMED)];
 if(reason==='RATE_LIMITED'&&Number.isFinite(value.retry_at)){
  const stamp=new Date(value.retry_at*1000);
  if(Number.isFinite(stamp.getTime())){
   const time=new Intl.DateTimeFormat(document.documentElement.lang,{month:'numeric',day:'numeric',
    hour:'2-digit',minute:'2-digit',timeZone:'Asia/Shanghai'}).format(stamp);
   parts.push(OAUI.format('可在 {0}（北京时间）后重试。',[time]));
  }
 }
 if(['REJECTED','X_SERVICE'].includes(reason)&&Number.isInteger(value.http_status)&&value.http_status>=400&&value.http_status<=599)
  parts.push('HTTP '+value.http_status);
 const checking=reason==='IN_PROGRESS';
 if(!checking&& !['APP_REQUIRED','APP_CHANGED'].includes(reason))
  parts.push(OAUI.format(hasBalance?'保留上次余额和读取时间。':'余额仍未知。'));
 return {text:parts.join(' '),signal:checking?'checking':'failed',
         credentials:['CREDENTIAL_REQUIRED','CREDENTIAL_INVALID'].includes(reason),console:reason==='FORBIDDEN'};
}
function OAXBalanceTargetKey(target){
 if(!target?.payer_route||!target.removal_revision)return null;
 return target.payer_route+':'+target.removal_revision;
}
function OAXOverviewCredits({scope,read,refreshBalance,openBilling,openCredential,bindDeveloper,balanceChecked}){
 const dock=document.querySelector('.wb-dock');
 const workspace=document.querySelector('.oa-content');
 const overview=document.getElementById('xOverview'),rail=document.getElementById('platformAccountRail');
 let panel,identity,bindButton,amounts,refreshButton,refreshStatus,settingsButton,snapshot=null,revision=null,request=0,timer=0,disposed=false;
 let confirmedUnbound=false,returnFocus=null,missingCredentials=null;
 const refreshing=new Set();
 function alignOverview(){
   if(!panel?.isConnected)return;
   const start=panel.getBoundingClientRect().top,end=workspace.getBoundingClientRect().bottom;
   const center=window.innerWidth/2,edge=rail.getBoundingClientRect().right+12;
   overview.style.setProperty('--x-overview-center',center-overview.getBoundingClientRect().left+'px');
   overview.style.setProperty('--x-overview-width',Math.min(960,2*(center-edge))+'px');
   workspace.style.setProperty('--x-balance-clearance',Math.max(0,end-start)+'px');
 }
 const dockSize=new ResizeObserver(alignOverview);
 dockSize.observe(dock);
 dockSize.observe(workspace);
 function metric(value){
   const group=document.createElement('div'),term=document.createElement('dt'),amount=document.createElement('dd');
   group.dataset.field='total';
   OAUI.set(term,'总余额');
   if(Number.isFinite(value)){
     const dollars=new Intl.NumberFormat(document.documentElement.lang,{
       style:'currency',currency:'USD',currencyDisplay:'narrowSymbol',maximumFractionDigits:6
     });
     const spoken=document.createElement('span'),number=document.createElement('span');
     spoken.className='x-credit-spoken';
     OAUI.raw(spoken,dollars.format(value));
     number.setAttribute('aria-hidden','true');
     OAUI.raw(number,dollars.formatToParts(value).filter(part=>part.type!=='currency').map(part=>part.value).join('').trim());
     amount.append(openAhoyGlyph('currency_dollar'),number,spoken);
   }else OAUI.set(amount,'未知');
   group.append(term,amount);
   return group;
 }
 function payerLabel(){
   if(snapshot?.payer)return snapshot.payer_label||snapshot.payer;
   if(snapshot?.state==='SELECT_REQUIRED')return OAUI.format('请选择开发者账户');
   return OAUI.format('开发者账户未知');
 }
 function paintIdentity(){
   if(!panel?.isConnected)return;
   identity.hidden=confirmedUnbound;
   bindButton.hidden=!confirmedUnbound;
   panel.setAttribute('aria-labelledby',confirmedUnbound?bindButton.id:identity.id);
   OAUI.raw(identity,payerLabel());
 }
 function applyFeedback(value){
   const feedback=OAXBalanceFeedback(value,Boolean(snapshot?.balance));
   const target=snapshot?.manual_target;
   missingCredentials=feedback?.credentials&&target?{payer:snapshot.payer,route:target.payer_route,revision:target.removal_revision}:null;
   OAUI.raw(refreshStatus,feedback?.text||'');
 }
 function paintRefresh(){
   const busy=Boolean(snapshot?.payer&&refreshing.has(snapshot.payer));
   refreshButton.setAttribute('aria-busy',String(busy));
   refreshButton.setAttribute('aria-disabled',String(busy));
 }
 async function runManualRefresh(){
   const payer=snapshot?.payer,target=snapshot?.manual_target,marker=request;
   if(!payer||!scope().overview||refreshing.has(payer))return;
   missingCredentials=null;
   if(!target){
     OAUI.set(refreshStatus,'请在开发者账户设置中确认唯一的当前 App。');
     return;
   }
   const key=OAXBalanceTargetKey(target);
   const current=()=>!disposed&&scope().overview&&request===marker&&snapshot?.payer===payer&&
    OAXBalanceTargetKey(snapshot?.manual_target)===key;
   clearTimeout(timer);refreshing.add(payer);paintRefresh();
   OAUI.set(refreshStatus,'正在刷新余额…');
   try{
     const request_id=crypto.randomUUID().replaceAll('-','');
     const reply=await refreshBalance(payer,{mode:'MANUAL',target,request_id,confirm:true});
     if(!current())return;
     if(reply.state==='OBSERVED'){
       const updated=await read();
       if(!current())return;
       if(updated?.currency!=='USD'||updated.payer!==payer||OAXBalanceTargetKey(updated.manual_target)!==key||!updated.balance)
         throw Error('X_PAYER_READ_UNAVAILABLE');
       snapshot=updated;paint();OAUI.set(refreshStatus,'余额已刷新');
       return;
     }
     if(snapshot.refresh&&Number.isFinite(reply.next_due_at))snapshot.refresh.next_due_at=reply.next_due_at;
     if(!reply.next_due_at&&reply.state!=='CHECKING')snapshot.refreshBlocked=true;
     applyFeedback(reply);
   }catch(error){
     if(current()){
       snapshot.refreshBlocked=true;
       applyFeedback({state:'RESULT_UNKNOWN',code:error.message});
     }
   }finally{
     balanceChecked(target);
     refreshing.delete(payer);
     if(panel.isConnected)paintRefresh();
     schedule();
   }
 }
 function paint(){
   if(!panel){
     panel=document.createElement('aside');panel.id='xCreditsOverview';panel.setAttribute('aria-labelledby','xCreditsCurrentPayer');
     panel.innerHTML='<span id="xCreditsCurrentPayer"></span><button id="xCreditsBindDeveloper" type="button" aria-describedby="xCreditsBindHint" hidden></button><span id="xCreditsBindHint" hidden></span><dl id="xCreditsAmounts"></dl><button id="xCreditsRefresh" type="button" aria-describedby="xCreditsRefreshHint"></button><span id="xCreditsRefreshHint"></span><span id="xCreditsRefreshStatus" role="status"></span><button id="xCreditsSettings" type="button" aria-controls="xPayerPage" hidden>'''''+action_icon('gear')+r'''</button>';
     identity=panel.querySelector('#xCreditsCurrentPayer');amounts=panel.querySelector('#xCreditsAmounts');
     bindButton=panel.querySelector('#xCreditsBindDeveloper');
     OAUI.set(bindButton,'绑定');
     bindButton.setAttribute('aria-label',OAUI.format('绑定开发者账户'));
     OAUI.set(panel.querySelector('#xCreditsBindHint'),'在浏览器打开 X Developer Console');
     bindButton.onclick=event=>{
       if(event.isTrusted&&event.detail<2&&confirmedUnbound&&scope().overview)void bindDeveloper();
     };
     refreshButton=panel.querySelector('#xCreditsRefresh');
     refreshStatus=panel.querySelector('#xCreditsRefreshStatus');
     const hint='本次仅向 X 查询一次余额，费用归当前配置的 App。X 未单列该接口费率。';
     const refreshLabel=document.createElement('span');OAUI.set(refreshLabel,'立即刷新');
     refreshButton.append(openAhoyGlyph('refresh'),refreshLabel);OAUI.attr(refreshButton,'title',hint);
     OAUI.set(panel.querySelector('#xCreditsRefreshHint'),hint);
     refreshButton.onclick=event=>{if(event.isTrusted)void runManualRefresh();};
     settingsButton=panel.querySelector('#xCreditsSettings');
     OAUI.attr(settingsButton,'aria-label','开发者账户设置');
     OAUI.attr(settingsButton,'title','开发者账户设置');
     settingsButton.onclick=event=>{
       if(!event.isTrusted||!snapshot?.payer||!scope().overview)return;
       if(missingCredentials?.payer===snapshot.payer&&missingCredentials.route===snapshot.manual_target?.payer_route)
         void openCredential(missingCredentials);
       else void openBilling();
     };
     dockSize.observe(panel);
   }
   if(!panel.isConnected)dock.prepend(panel);
   paintIdentity();
   if(snapshot?.balance_connection)applyFeedback(snapshot.balance_connection);
   else if(refreshStatus&&!refreshing.has(snapshot?.payer))applyFeedback(null);
   refreshButton.hidden=settingsButton.hidden=!snapshot?.payer;paintRefresh();
   applyReturnFocus();
   const balance=snapshot?.balance,value=balance?.total_balance;
   const total=metric(value);
   if(Number.isFinite(value)){
     total.dataset.balanceTone=value<=1?'red':value>=10?'green':'transition';
     if(total.dataset.balanceTone==='transition')total.style.setProperty('--x-credit-progress',(value-1)/9*100+'%');
   }
   if(balance){
     const time=document.createElement('time'),checked=new Date(balance.observed_at*1000);
     time.dateTime=checked.toISOString();
     const stamp=new Intl.DateTimeFormat(document.documentElement.lang,{
       month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Shanghai'
     }).format(checked);
     OAUI.set(time,'上次核到 {0}',stamp);
     total.title=time.textContent;
     total.lastElementChild.append(time);
   }
   amounts.replaceChildren(total);
   alignOverview();
 }
 function schedule(){
   clearTimeout(timer);
   const payer=snapshot?.payer,refresh=snapshot?.refresh;
   if(disposed||document.hidden||!scope().overview||!payer||!refresh?.enabled||
      !refresh.connection_id||refreshing.has(payer)||snapshot.refreshBlocked)return;
   const delay=Math.min(2147483647,Math.max(0,refresh.next_due_at*1000-Date.now()));
   timer=setTimeout(async()=>{
     if(document.hidden||!scope().overview||snapshot?.payer!==payer||refreshing.has(payer))return;
     if(Date.now()<refresh.next_due_at*1000){schedule();return;}
     const marker=request;refreshing.add(payer);
     try{
       const value=await refreshBalance(payer,{mode:'AUTO'});
       if(marker!==request||snapshot?.payer!==payer||!scope().overview)return;
       if(['APP_REQUIRED','DISABLED'].includes(value?.state)){snapshot.refreshBlocked=true;return;}
       reload(false);
     }catch{
       if(marker===request&&snapshot?.payer===payer)snapshot.refreshBlocked=true;
     }finally{refreshing.delete(payer);schedule();}
   },delay);
 }
 function sync(){
   if(disposed)return;
   const active=scope();
   if(!active.overview){
     returnFocus=null;missingCredentials=null;clearTimeout(timer);
     if(revision!==null){request++;revision=null;snapshot=null;confirmedUnbound=false;}
     if(refreshStatus)OAUI.raw(refreshStatus,'');
     panel?.remove();workspace.style.removeProperty('--x-balance-clearance');return;
   }
   if(revision===active.revision)return;
   revision=active.revision;confirmedUnbound=false;
   if(!panel?.isConnected)paint();else paintIdentity();
   const wanted=++request;
   void read().then(value=>{
     if(wanted!==request||disposed||!scope().overview)return;
     snapshot=value?.currency==='USD'?value:null;
     confirmedUnbound=snapshot?.state==='NOT_CONFIGURED'&&snapshot.payer===null;
     paint();schedule();
   },()=>{
     if(wanted!==request||disposed||!scope().overview)return;
     paint();
   });
 }
 function reload(reset=false){
   revision=null;request++;clearTimeout(timer);confirmedUnbound=false;missingCredentials=null;
   if(reset){snapshot=null;if(panel?.isConnected)paint();}
   sync();
 }
 document.addEventListener('visibilitychange',schedule);
 function applyReturnFocus(){
   if(!returnFocus||!settingsButton?.isConnected||settingsButton.hidden)return;
   if(document.activeElement===returnFocus)settingsButton.focus({preventScroll:true});
   returnFocus=null;
 }
 function focusSettings(){
   returnFocus=document.activeElement;
   applyReturnFocus();
 }
 return {sync,reload,focusSettings,syncBalance(target){
   const key=OAXBalanceTargetKey(target);
   if(scope().overview&&key&&key===OAXBalanceTargetKey(snapshot?.manual_target))reload(false);
 },dispose(){
   disposed=true;request++;clearTimeout(timer);document.removeEventListener('visibilitychange',schedule);
   dockSize.disconnect();workspace.style.removeProperty('--x-balance-clearance');
   panel?.remove();
 }};
}
'''
