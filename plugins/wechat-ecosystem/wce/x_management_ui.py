"""X adapter for the accepted native management workspace."""
from .x_schedule_ui import HTML as SCHEDULE_HTML
from .x_operating_ui import HTML as OPERATING_HTML
from .x_publish_ui import HTML as PUBLISH_HTML, SCRIPT as PUBLISH_SCRIPT

from .management_locale import FALLBACK
from .own_management_ui import icon

HOME_HTML = """<style>
.oa-x-workspace:has(#xHome:not([hidden])) #xAccountEvidence{display:none}
.oa-x-home{min-width:0;display:grid;gap:clamp(13px,2vw,24px);padding-block:6px}
.oa-x-home-top{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:14px 23px;
 padding:clamp(16px,3vw,31px);border-block-start:2px solid var(--wb-active);border-radius:0 0 17px 17px;
 background:color-mix(in srgb,var(--wb-active) 7%,var(--oh-surface))}
#accountCurrent:has(#xAccountHeaderAvatar:not([hidden])){display:flex;gap:11px;align-items:center;min-width:0}
#xAccountHeaderAvatar:not([hidden]){display:flex;flex:none}
#accountCurrent:has(#xAccountHeaderAvatar:not([hidden]))>div{min-width:0}
#xAccountHeaderAvatar .avatar{--x-profile-size:clamp(33px,4vw,48px);width:var(--x-profile-size);height:var(--x-profile-size);
 min-width:var(--x-profile-size);flex:0 0 var(--x-profile-size);box-sizing:border-box;border-radius:50%;overflow:hidden}
#xAccountHeaderAvatar .avatar img{display:block;object-fit:cover;width:100%;height:100%}
#xAccountHeaderAvatar[hidden]{display:none}
#xHomeAuthorization{margin:3px 0 0;color:var(--muted);font-size:12px}
.oa-x-home-followers{display:grid;gap:2px;justify-items:start}
#xHomeFollowerNumber{font-size:clamp(32px,6vw,64px);font-weight:750;line-height:.94;letter-spacing:-.055em;font-variant-numeric:tabular-nums}
.oa-x-home-followers span,#xHomeFollowerStatus{font-size:12px;color:var(--muted)}
.oa-x-home-nav{display:flex;gap:8px;flex-wrap:wrap;align-items:center;justify-content:flex-end}
.oa-x-home-nav button{min-height:44px;padding-inline:13px}
.oa-x-home-work p,.oa-x-home-work h2{margin:0}
.oa-x-home-work{display:grid;gap:9px;grid-template-columns:repeat(auto-fit,minmax(min(100%,235px),1fr))}
.oa-x-home-work>.panel{min-width:0;padding:10px 14px}
.oa-x-home-work ol{padding-inline-start:18px;margin:0;overflow-wrap:anywhere}
.oa-x-home-work button{min-height:44px}
@media(max-width:610px){
 .oa-x-home-top{gap:12px;padding:13px;grid-template-columns:minmax(0,1fr)}
 .oa-x-home-nav{justify-content:flex-start}
}
</style>
<section id="xOverview" aria-label="X 平台总览" hidden>
 <section id="xPayerTrend" aria-labelledby="xPayerTrendTitle">
  <header><div><h2 id="xPayerTrendTitle">支出与充值</h2>
   <div class="x-payer-trend-range"><label data-trend-date hidden><input type="date" aria-label="日期"></label><span data-trend-period></span></div>
  </div>
   <div class="x-payer-trend-periods" role="group" aria-label="账期">
    <button type="button" data-period="year" aria-pressed="false">年</button>
    <button type="button" data-period="quarter" aria-pressed="false">季度</button>
    <button type="button" data-period="month" aria-pressed="true">月</button>
    <button type="button" data-period="day" aria-pressed="false">日</button>
   </div>
  </header>
  <div class="x-payer-trend-legend"><span data-series="spend">花费</span><span data-series="recharge">充值</span><small data-trend-source></small></div>
  <div class="x-payer-trend-plot"><canvas tabindex="0" aria-label="花费和充值走势，按左右方向键查看当期两项金额"></canvas>
   <output data-trend-point aria-live="polite" hidden></output>
   <p data-trend-empty hidden>暂无可核实的官方支出与充值记录。</p>
  </div>
 </section>
 <section id="xToday" aria-labelledby="xTodayTitle">
  <header><h2 id="xTodayTitle">今日运营</h2><span id="xTodayDate"></span></header>
  <p id="xTodayStatus" role="status"></p>
  <table id="xTodayTable" hidden>
   <thead><tr><th scope="col">运营账号</th><th scope="col">今日已发</th>
    <th scope="col" title="Codex 开始制作时间">下次排期</th><th scope="col">待处理</th></tr></thead>
   <tbody></tbody>
  </table>
 </section>
</section>
<section id="xHome" class="oa-x-home" aria-label="X 本号首页" hidden>
 <header class="oa-x-home-top">
  <div class="oa-x-home-followers"><strong id="xHomeFollowerNumber">—</strong>
   <span>粉丝</span><small id="xHomeFollowerStatus"></small><p id="xHomeAuthorization" class="help"></p></div>
  <nav class="oa-x-home-nav" aria-label="X 本号操作">
   <button type="button" id="xHomeTools" class="primary">继续原稿 / 发帖</button>
   <button type="button" id="xHomeDraft">写草稿</button>
   <button type="button" id="xHomeSchedule">定时发布</button>
   <button type="button" id="xHomeSettings">设置</button>
  </nav>
 </header>
 <div class="oa-x-home-work">
  <section id="xHomeScheduleNotice" class="panel" aria-labelledby="xHomeScheduleTitle" hidden><h2 id="xHomeScheduleTitle">定时</h2>
    <p id="xHomeScheduleState" class="help"></p></section>
  <section id="xHomePendingNotice" class="panel" aria-labelledby="xHomePendingTitle" hidden><h2 id="xHomePendingTitle">待发与待核</h2>
    <p id="xHomePendingState" class="help"></p><ol id="xHomePendingRows"></ol></section>
 </div>
</section>"""

HTML = '''<style>
.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) .oa-content{
 padding:calc(var(--wb-top) - 7px) max(50px,2.2vw) var(--wb-dock,64px) clamp(12px,2.2vw,32px);
 scrollbar-gutter:stable
}
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #nativeWorkspace:not([hidden]){
 width:100%;margin-inline:0
}
.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #nativeWorkspace>:is(.oa-account-header,#wechatWorkspaceMain){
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
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden])){
 --x-lens-glint:#f9fdff;--x-lens-edge:#c3dff3;--x-lens-clear:#edf3f8;
 --x-lens-well:#bacbd8;
}
body.oa-management.oa-native.oa-x-workspace[data-color-scheme=dark]:has(#xOverview:not([hidden])){
 --x-lens-glint:#deeefe;--x-lens-edge:#8bb6d2;--x-lens-clear:#35424f;
 --x-lens-well:#4e6171;
}
.oa-x-workspace:has(#xOverview:not([hidden])) :is(#xCreditsAmounts>div,#platformAccountRail #accounts>.oa-x-account-card)::after{
 content:"";position:absolute;inset:0;z-index:2;pointer-events:none;border-radius:inherit;padding:4px;
 background:
  radial-gradient(ellipse 66% 41% at 31% 1%,color-mix(in oklab,var(--x-lens-glint) 88%,transparent),transparent 100%),
  radial-gradient(ellipse 59% 37% at 78% 102%,color-mix(in oklab,var(--x-lens-edge) 75%,transparent),transparent 100%),
  linear-gradient(133deg,color-mix(in oklab,var(--x-lens-glint) 61%,transparent),transparent 36% 73%,
   color-mix(in oklab,var(--x-lens-edge) 62%,transparent));
 mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0);
 mask-composite:exclude;
}
#xCreditsAmounts{
 --x-credit-blue:#75aee6;--x-credit-green:#55c889;--x-credit-red:#f26479;
 --x-credit-surface:#eef3f8;
 display:grid;grid-template-columns:repeat(3,minmax(114px,1fr));gap:6px;
 inline-size:min(408px,max(356px,calc(100vw - 244px)));min-inline-size:0;margin:-4px 0;padding-block:4px;
 overflow-x:auto;scrollbar-width:none;font-size:11px}
body[data-color-scheme=dark] #xCreditsAmounts{
 --x-credit-blue:#629adc;--x-credit-green:#52bf87;--x-credit-red:#eb6479;
 --x-credit-surface:#26313e}
#xCreditsAmounts>div{
 --x-credit-tint:var(--x-credit-blue);
 position:relative;isolation:isolate;box-sizing:border-box;display:flex;align-items:center;justify-content:space-between;gap:4px;
 block-size:var(--x-credit-height);padding-inline:9px;border-radius:999px;
 background:
  radial-gradient(ellipse 77% 94% at 18% -42%,color-mix(in oklab,var(--x-lens-glint) 51%,transparent),transparent 100%),
  radial-gradient(ellipse 77% 82% at 78% 124%,color-mix(in oklab,var(--x-credit-tint) 55%,transparent),transparent 100%),
  color-mix(in oklab,var(--x-credit-tint) 37%,var(--x-credit-surface));
 box-shadow:0 2px 5px color-mix(in oklab,var(--x-credit-tint) 21%,transparent);
 color:var(--wb-ink);line-height:1;white-space:nowrap}
#xCreditsAmounts dd{margin:0;font-weight:680;font-variant-numeric:tabular-nums}
#xCreditsAmounts time{position:absolute;inline-size:1px;block-size:1px;overflow:hidden;clip-path:inset(50%)}
.oa-management.oa-native[data-workbench] .wb-dock :is(#xCreditsRefresh,#xCreditsBindDeveloper){
 flex:none;inline-size:auto;block-size:var(--x-credit-height);min-block-size:var(--x-credit-height);
 gap:6px;padding-inline:10px;border-radius:999px}
#xCreditsOverview:has(#xCreditsSettings:not([hidden])) #xCreditsAmounts{
 flex-shrink:0;inline-size:min(408px,max(356px,calc(100vw - 264px)));
 max-inline-size:calc(100vw - 145px)}
.oa-management.oa-native[data-workbench] .wb-dock #xCreditsSettings{
 flex:none;inline-size:var(--x-credit-height);block-size:var(--x-credit-height);
 min-block-size:var(--x-credit-height);margin-inline-start:-1px;padding:0;border-radius:50%}
#xCreditsSettings .oa-icon{inline-size:15px;block-size:15px}
#xCreditDetails{inline-size:min(320px,calc(100% - 28px));box-sizing:border-box;
 background:var(--wb-panel);color:inherit;border:0;
 border-radius:16px;padding:16px;box-shadow:var(--wb-floating)}
#xCreditDetails::backdrop{background:rgb(0 0 0 / .18)}
#xCreditDetails :is(h2,p){margin:0 0 8px;overflow-wrap:anywhere}
#xCreditDetails time{display:block;margin-bottom:8px;font-size:12px}
#xCreditDetails :is(p,time):empty{display:none}
#xCreditDetails dl{display:grid;grid-template-columns:1fr auto;gap:4px 12px;margin:0 0 8px}
#xCreditDetails dd{margin:0;font-variant-numeric:tabular-nums}
#xCreditDetails form{margin:8px 0 0}
.oa-native .wb-dock #xCreditDetails button{inline-size:auto;padding-inline:16px;border-radius:999px}
#xPlatformOverviewBack:not([hidden]){display:flex;align-items:center;justify-content:center;width:100%;min-height:42px;padding:0}
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden])) #nativeWorkspace>.oa-account-header,
.oa-x-workspace:has(#xOverview:not([hidden])) #wechatWorkspaceMain>:not(#xOverview),
#xOverview>.x-payer-entries{display:none}
#xPlatformOverviewBack[aria-current="page"]{color:var(--wb-active);font-weight:700}
#xPlatformOverviewBack .oa-platform-label{justify-content:center}
/* Match the WeChat overview rail without moving the X workspace grid. */
.oa-management.oa-native.oa-x-workspace:has(#xOverview[hidden]) #platformAccountRail #xPayerBind{display:none}
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden])) #nativeWorkspace:not([hidden]){
 min-block-size:100%;grid-template-rows:minmax(0,1fr)
}
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden])) #nativeWorkspace>#wechatWorkspaceMain{
 grid-area:1/2;align-self:stretch;display:grid;align-items:start;min-block-size:0;container-type:inline-size
}
.oa-x-workspace #xOverview:not([hidden]){display:block;min-height:0;padding:5px 0 0}
@container(max-width:660px){.oa-x-workspace #xOverview:not([hidden]){padding-block-start:19px}}
#xPayerTrend{--trend-spend:#2a9788;--trend-recharge:#ac651d;
 position:relative;inset-inline-start:var(--x-trend-center,50%);transform:translateX(-50%);box-sizing:border-box;
 inline-size:var(--x-trend-width,min(100%,960px));padding:clamp(12px,1.5vw,20px);border-radius:18px;
 background:color-mix(in srgb,var(--ink) 2%,var(--oh-surface));box-shadow:var(--oh-control);
}
body[data-color-scheme=dark] #xPayerTrend{--trend-spend:#61d3be;--trend-recharge:#ffbb63}
#xPayerTrend>header{position:relative;display:grid;justify-items:center;text-align:center;gap:6px}
#xPayerTrend>header>div:first-child{inline-size:100%;min-inline-size:0}
#xPayerTrend h2{margin:0;font-size:clamp(15px,2vw,22px)}
#xPayerTrend p{margin:4px 0;color:var(--muted);font-size:12px}
.x-payer-trend-range{display:flex;align-items:center;justify-content:center;gap:6px;
 block-size:1lh;margin:4px 0;color:var(--muted);font-size:12px;white-space:nowrap}
#xPayerTrend [data-trend-date]:not([hidden]){display:flex;align-items:center;margin:0;padding:0}
#xPayerTrend [data-trend-date] input{inline-size:10.5em;block-size:20px;min-block-size:0;
 margin:0;padding:0 4px;font:inherit;line-height:1}
.x-payer-trend-periods{position:absolute;inset:0 0 auto auto;display:flex;gap:5px}
@container(max-width:440px){.x-payer-trend-periods{position:static}}
#xPayerTrend .x-payer-trend-periods button{min-height:32px;padding:3px 10px}
#xPayerTrend .x-payer-trend-periods button[aria-pressed=true]{color:var(--wb-active);box-shadow:var(--oh-press)}
.x-payer-trend-legend{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;margin:14px 0 5px;font-size:12px}
.x-payer-trend-legend span::before{content:"";display:inline-block;width:16px;height:3px;border-radius:3px;
 margin-inline-end:6px;vertical-align:middle;background:var(--trend-spend)}
.x-payer-trend-legend span[data-series=recharge]::before{background:var(--trend-recharge)}
.x-payer-trend-legend small{color:var(--muted)}
.x-payer-trend-plot{position:relative}
.x-payer-trend-plot canvas{display:block;width:100%;height:clamp(132px,27vh,230px)}
.x-payer-trend-plot output{position:absolute;inset-block-start:6px;inset-inline-end:5px;
 pointer-events:none;max-inline-size:90%;padding:6px 9px;border-radius:8px;
 color:var(--ink);background:var(--wb-panel);box-shadow:var(--oh-control);font-size:12px}
#xPayerTrend [data-trend-empty]:not([hidden]){position:absolute;inset:0;display:grid;
 place-content:center;margin:0;padding:8px;text-align:center;pointer-events:none}
#xToday{position:relative;inset-inline-start:var(--x-trend-center,50%);transform:translateX(-50%);
 inline-size:var(--x-trend-width,min(100%,960px));box-sizing:border-box;margin-block:14px 0;
 padding:clamp(10px,1.5vw,18px);border-radius:18px;
 background:color-mix(in srgb,var(--ink) 2%,var(--oh-surface));box-shadow:var(--oh-control)}
#xToday header{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap}
#xToday h2{margin:0;font-size:16px}
#xTodayDate,#xTodayStatus,#xToday td small{font-size:11px;color:var(--muted)}
#xTodayStatus{margin:6px 0 0}
#xTodayStatus:empty{display:none}
#xToday table{table-layout:fixed;width:100%;border-collapse:collapse;margin-block-start:5px;
 font-size:12px;line-height:1.4}
#xToday th,#xToday td{text-align:start;vertical-align:middle;padding:6px min(1.1vw,10px);overflow-wrap:anywhere}
#xToday thead th{color:var(--muted);font-weight:500}
#xToday thead th:nth-child(2){width:17%}
#xToday thead th:nth-child(3){width:25%}
#xToday tbody tr{border-block-start:1px solid color-mix(in srgb,var(--ink) 11%,transparent)}
#xToday th:first-child,#xToday td:first-child{padding-inline-start:0}
#xToday th:last-child,#xToday td:last-child{padding-inline-end:0}
#xToday th small,#xToday td small{display:block;font-weight:400}
#xToday button{padding:3px 6px;min-height:30px;font-size:inherit;text-align:start}
#xToday details summary{cursor:pointer}
#xToday details button{display:block;margin-block:4px}
@container(max-width:440px){
 #xToday th,#xToday td{padding-inline:3px}
 #xToday thead th:nth-child(2){width:16%}
 #xToday thead th:nth-child(3){width:24%}
}
body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden])) #platformAccountRail{
 --account-inset:7px;--account-head:65px;--account-menu:36px;
 --account-face:color-mix(in srgb,var(--ink) 3%,var(--oh-surface));
 --account-shadow:0 1px 3px color-mix(in srgb,var(--ink) 19%,transparent);
 inset-inline-start:auto;
 grid-row:1;
 margin-inline-start:calc(clamp(12px,1.2vw,22px) - clamp(12px,2.2vw,32px));
 inline-size:var(--oa-account-column);
 & .oa-account-rail-tools{
  min-height:0;margin:0;padding:var(--account-inset);gap:5px;
 }
 & #xPlatformOverviewBack:not([hidden]){
  position:relative;align-self:start;justify-content:flex-start;gap:5px;width:92px;min-width:0;
  min-height:36px;padding:0 6px;margin-inline:auto;font-size:16px;font-weight:680;color:var(--wb-active);
  background:none!important;border:0!important;border-radius:0;box-shadow:none!important;
  transform:none!important;translate:none!important;scale:none!important;transition:none;
 }
 & #xPlatformOverviewBack:focus-visible{outline:2px solid var(--oa-focus,var(--ink));outline-offset:1px}
 & #xPlatformOverviewBack .oa-platform-logo{width:100%;height:100%;object-fit:contain}
 & #accounts{
  padding:var(--account-inset);border-radius:0;scrollbar-width:thin;
  max-height:calc(100dvh - var(--wb-top) - var(--wb-dock) - 55px);
 }
 & #accounts>.account{
  display:block;position:relative;align-self:start;isolation:isolate;
  min-height:0;border:0;border-radius:12px;background:var(--account-face);box-shadow:var(--account-shadow);
 }
 & #accounts>.oa-x-account-card{
  background:
   radial-gradient(ellipse 85% 94% at 15% -37%,color-mix(in oklab,var(--x-lens-glint) 48%,transparent),transparent 100%),
   radial-gradient(ellipse 90% 77% at 87% 123%,color-mix(in oklab,var(--x-lens-edge) 38%,transparent),transparent 100%),
   color-mix(in oklab,var(--x-lens-clear) 53%,transparent);
  box-shadow:0 2px 6px color-mix(in oklab,var(--x-lens-well) 24%,transparent);
 }
 & #accounts>.account>.account-select{
  position:relative;width:100%;min-height:var(--account-head);gap:9px;
  padding:8px var(--account-menu) 8px 9px;border-radius:inherit;background:transparent;box-shadow:none;
 }
 & #accounts .account-select .avatar{
  display:grid;place-items:center;width:34px;height:34px;flex:0 0 34px;border-radius:10px;
  background:color-mix(in srgb,var(--wb-active) 25%,var(--oh-surface));
  color:var(--ink);font-size:15px;font-weight:700;line-height:1;overflow:hidden;
 }
 & #accounts .oa-account-copy .status{font-size:12px;line-height:1.27}
 & #accounts .oa-account-menu{position:static;width:100%;margin:0}
 & #accounts .oa-account-menu summary{
  position:absolute;inset:0 0 auto auto;z-index:1;width:var(--account-menu);height:var(--account-head);
  border-radius:8px;color:var(--muted);font-size:0;background:transparent;box-shadow:none;
 }
 & #accounts .oa-account-menu summary::before{
  content:"";position:absolute;inset:50% auto auto 50%;width:7px;height:7px;
  border-inline-end:2px solid;border-block-end:2px solid;
  transform:translate(-50%,calc(-50% - 2px)) rotate(45deg);
 }
 & #accounts .oa-account-menu[open] summary::before{transform:translate(-50%,calc(-50% + 2px)) rotate(225deg)}
 & #accounts>#xPayerBind{
  display:flex;align-items:center;justify-content:center;gap:5px;min-height:53px;min-width:0;
  padding:6px 8px;border:0;border-radius:12px;background:var(--oh-surface);
  box-shadow:var(--oh-control);color:var(--oh-text);font-size:13px;font-weight:650;
  white-space:normal;overflow-wrap:anywhere;
 }
 & #xPayerBind>span:first-child{font-size:17px;line-height:1}
 & #xPayerBind:focus-visible{outline:2px solid var(--wb-active);outline-offset:2px}
 & #xPayerBind:active:not(:disabled){box-shadow:var(--oh-press);color:var(--oh-selected)}
}
@media(max-width:699px){
 body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden])) #platformAccountRail{
  --account-inset:4px;--account-expanded:min(220px,calc(100vw - 88px));
  margin-inline-start:0;
  & #xPlatformOverviewBack:not([hidden]),& #platformAccountRailToggle:not([hidden]){
   flex-direction:row;justify-content:center;width:40px;height:36px;min-height:36px;padding:0;
  }
  &:not([data-expanded]) #xPlatformOverviewBack :is(.oa-platform-label,.oa-x-overview-return){display:none}
  &[data-expanded] #xPlatformOverviewBack:not([hidden]){
   position:absolute;inset:var(--account-inset) auto auto 50px;width:var(--account-expanded);z-index:4;font-size:15px;
  }
  &[data-expanded] #xPlatformOverviewBack .oa-x-overview-return{font-size:inherit}
  &[data-expanded] #platformAccountRailToggle{margin-block-start:41px}
  &[data-expanded] #accountPanel{
   position:absolute;inset:0 auto auto 50px;width:var(--account-expanded);padding:40px 5px 5px;
   border:0;border-radius:12px;background:var(--oh-surface,var(--surface));box-shadow:var(--oh-control);
  }
  & #accounts{gap:8px}
  &:not([data-expanded]) #accounts>.account>.account-select{
   min-height:40px;max-width:40px;padding:4px;gap:0;justify-content:center;
  }
  &:not([data-expanded]) #accounts .account-select .avatar{width:27px;height:27px;flex-basis:27px}
  &:not([data-expanded]) #accounts>#xPayerBind{min-height:40px;padding:3px}
  &:not([data-expanded]) #xPayerBind>span:nth-child(2){display:none}
 }
}
@media(max-width:1080px){
 body.oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #nativeWorkspace>.oa-account-header{
  grid-template-columns:minmax(0,1fr) max-content max-content;
  grid-template-areas:"back refresh bind" "identity identity identity" "account-actions account-actions account-actions"
 }
 .oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #nativeWorkspace>.oa-account-header>.oa-heading{margin-block-start:8px}
 .oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #nativeWorkspace .oa-account-secondary-actions{justify-content:start;flex-wrap:wrap;margin-block-start:8px}
}
@media(max-width:699px){
 .oa-management.oa-native.oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) .oa-content{padding-inline:8px 36px}
 #xPlatformOverviewBack:not([hidden]){flex-direction:column;gap:0}
 #xPlatformOverviewBack .oa-x-overview-return{font-size:10px}
}
@media(max-width:560px){
 .oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #xPlatformBack{inline-size:44px;justify-content:center;padding-inline:0}
 .oa-x-workspace:has(#xOverview:not([hidden]),#xHome:not([hidden])) #xPlatformBack>span{display:none}
}
.oa-x-binding-open #settingsPanel>.oa-context-tabs{display:none!important}
.oa-x-capabilities{flex:none;padding:12px 14px;margin-bottom:12px;border:1px solid var(--line,#dce4e1);border-radius:12px;background:var(--surface,#fff);font-size:12px;line-height:1.5}
.oa-x-capabilities h2{font-size:14px;margin:0 0 8px}.oa-x-features{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:0;padding:0;list-style:none}.oa-x-features li{min-width:0;padding:7px 9px;border-radius:7px;background:var(--bg,#f6f8fa)}.oa-x-features strong,.oa-x-features span{display:block}.oa-x-features span,.oa-x-capabilities p{color:var(--muted,#61746c)}.oa-x-capabilities p{margin:8px 0 0}.oa-native #settingsPanel:has(#xSettings:not([hidden])){overflow:auto}
@media(max-width:560px){.oa-x-features{grid-template-columns:repeat(2,minmax(0,1fr))}}
.oa-x-app-fields,.oa-x-balance{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,145px),1fr));gap:8px}
.oa-x-app-fields input{box-sizing:border-box;width:100%}.oa-x-balance>div{padding:8px 10px;border-radius:8px;background:var(--tint)}
.oa-x-balance dt{color:var(--muted);font-size:12px}.oa-x-balance dd{margin:4px 0 0;font-weight:600;font-variant-numeric:tabular-nums}
.oa-x-developer{padding:10px 12px;border-radius:12px;background:var(--oa-fill,var(--bg));margin-bottom:6px}
.oa-x-developer h3,.oa-x-developer p{margin:0 0 7px}
.oa-x-developer .actions{display:flex;gap:6px;flex-wrap:wrap}
.oa-management.oa-native.oa-x-developer-open #xSettings>:not(#xDeveloperSettings,#xBilling,#xAuthorization,#xWorkspaceBack){display:none!important}
.oa-management.oa-native.oa-x-developer-open #xSettings>#xBilling:not([hidden]){display:block!important}
.oa-management.oa-native.oa-x-developer-open #xAuthorization>:is(h3,#xBindingTarget){display:none}
.oa-management.oa-native.oa-x-developer-open #settingsPanel>:is(#platformTitle,#platformHelp,.oa-context-tabs){display:none}
.oa-management.oa-native.oa-x-developer-open #xWorkspaceBack{margin-bottom:6px;align-self:flex-start}
@media(max-width:799px){
 .oa-management.oa-native.oa-x-developer-open .oa-sidebar,
 .oa-management.oa-native.oa-x-developer-open .oa-account-header,
 .oa-management.oa-native.oa-x-developer-open .oa-footer{display:none}
 .oa-management.oa-native.oa-x-developer-open .oa-content{padding-block:8px}
}
.oa-x-binding-step{margin:6px 0;padding:8px 12px;border-radius:10px;background:var(--oa-fill,var(--bg))}
.oa-x-binding-step h4{margin:0 0 6px;font-size:13px}
.oa-management.oa-native #xSettings:has(>#xAuthorization:not([hidden])),.oa-management.oa-native.oa-x-developer-open #xSettings{max-inline-size:620px}
#xAuthorization p:empty,#xDeveloperNotice:empty{display:none}
#xAuthorization .oa-x-setup-help{margin:4px 0;font-size:11px}
#xAuthorization #xSaveApplication{margin-top:5px}
.oa-management.oa-native .oa-x-binding-step input{background:var(--surface)}
.oa-management.oa-native:not(.oa-x-developer-open) #xSettings:has(>#xAuthorization:not([hidden]))>:not(#xAuthorization,#xWorkspaceBack){display:none!important}
.oa-x-publication-spending{margin-block:6px 14px}.oa-x-publication-spending label{display:flex;align-items:center;gap:8px;min-height:36px}
.oa-x-callback{display:block;overflow-wrap:anywhere}.oa-x-billing-actions{display:flex;gap:8px;flex-wrap:wrap}
</style><section id="xCapabilities" class="oa-x-capabilities" aria-label="X 平台能力" hidden>
<h2>X 平台能力</h2><ul class="oa-x-features"><li><strong>账号与帖子</strong><span>授权、资料、原文上下文</span></li><li><strong>主动发现</strong><span>人物、主题、交友、指定回复</span></li><li><strong>文字、图片、GIF 与视频</strong><span>官方上传、异步处理、发帖与独立读回；实际格式和权益由 X 核验</span></li><li><strong>按原帖回复</strong><span>官方条件允许时执行、关系读回</span></li></ul>
<p>以上为已实现接口；实际可用性以本号授权、宿主工具和 X 返回为准。</p><p>“项目与 Skills”可设置主题、创作方法与回复风格；保存不自动开启互动。X 官方不允许自动点赞；AI 自动回复须事先获得 X 书面批准。</p></section>
<section id="xSettings" class="panel" data-platform-id="x" hidden>
<section id="xDeveloperSettings" class="oa-x-developer" hidden aria-labelledby="xDeveloperHeading">
<h3 id="xDeveloperHeading" tabindex="-1">X 开发者设置</h3>
<p id="xDeveloperIdentity"></p><p id="xDeveloperState" class="help"></p>
<div class="actions"><button id="xDeveloperConnect" type="button">连接自己的 X 开发者应用</button>
<button id="xDeveloperConsole" type="button">打开 X Developer Console</button></div>
<p id="xDeveloperNotice" class="help" role="status"></p>
<form id="xAppBearer" class="oa-x-binding-step" autocomplete="off" hidden>
<h4>应用级 X API 读取</h4>
<p class="help">可保留本机应用凭据。应用级运营读取在仅发帖计费模式下暂停。</p>
<label for="xAppBearerInput">Bearer Token</label>
<input id="xAppBearerInput" type="password" autocomplete="new-password" spellcheck="false" maxlength="4096" required>
<div class="actions"><button id="xAppBearerSave" type="submit">保存到本机钥匙串</button></div>
<p id="xAppBearerState" class="help" role="status"></p>
</form></section>
<section id="xPublicationSpending" class="oa-x-publication-spending" hidden aria-label="X 发帖费用">
<label><input id="xPublicationSpendingToggle" type="checkbox" role="switch" aria-describedby="xPublicationSpendingHint">允许发帖产生费用</label>
<p id="xPublicationSpendingHint" class="help">仅适用于当前账号的发帖、原稿配图、必要查重和原帖核对。关闭后，定时发布也会等待打开。</p>
<p id="xPublicationSpendingStatus" class="help" role="status"></p>
</section>
<section aria-label="X 内容生产与发布" class="oa-x-production"><h3>内容生产与发布</h3>
<p id="xProductionAccount" class="help" hidden>选择已绑定的 X 账号。</p>
<div id="xProductionPreferences" class="oa-x-production-preferences"></div>
<p id="xProductionConfigStatus" class="help" role="status"></p>
<div class="actions"><button id="xProduceNow" class="primary" disabled>立即生产并发布</button><button id="xProductionResult" hidden>查看原任务结果</button><button id="xProductionSchedule" disabled>配置定时生产发布</button><button id="xProductionEdit">查看生效偏好</button></div>
<p id="xProductionStatus" class="notice" role="status">一次启动由当前 Codex 完成新文字、新配图、公开发布及真实链接读回。</p>
<section id="xProductionResume" hidden><h3 class="oa-content-heading">接续原 X 请求</h3>
 <dl hidden><dt>X 账号</dt><dd><span id="xResumeAccount"></span> <code id="xResumeConnection"></code></dd>
 <dt>原上传 ID</dt><dd><code id="xResumeUpload"></code></dd>
 <dt>原发帖 ID</dt><dd><code id="xResumePost"></code></dd></dl>
 <p class="help">从本号原生入口查询并接续原稿。需要时可复制原请求信息。</p>
 <button id="xResumeNative" type="button">在本号继续原稿</button><button id="xResumeCopy" type="button">复制接续指令</button>
 <p id="xResumeStatus" class="help" role="status"></p>
 <textarea id="xResumeText" rows="5" readonly hidden aria-label="原 X 请求接续指令"></textarea>
</section>
<p class="help">使用已保存的本号配置。未关联项目或选填项为空时沿默认方法；保存配置不会启动任务。发送后请查看当前聊天，重新打开本页不代表原任务已结束。</p></section>
<section id="xAuthorization" hidden><h3 id="xBindingTitle">绑定 X 账号</h3><p id="xBindingTarget" class="help"></p>
<section class="oa-x-binding-step"><h4>1. 配置 X Developer Console 应用</h4>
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
</section><section class="oa-x-binding-step"><h4>2. 在 X 授权发文</h4>
<p id="xAuthorizationHint" class="help"></p>
<div class="actions"><button id="xSwitchAccount" type="button" hidden>前往 X 切换账号</button><button id="xReauthorizeCurrent" class="primary" type="button" hidden>重新授权原应用</button><span id="xReauthCost" hidden>重新授权完成时会向 X 核对一次账号身份，X 可能对此读取计费。</span><button id="xAuthorize" type="button">授权已保存的应用</button><button id="xCheck">检查授权结果</button><button id="xCancel" hidden>取消本次授权</button></div>
<p id="xStatus" class="notice" role="status">正在读取 X 设置…</p>
</section></section>
<section id="xBilling" hidden><h3 id="xBillingTitle" class="oa-content-heading" tabindex="-1">账单与余额</h3>
<p id="xBillingApplication" class="help"></p><p class="help">余额属于开发者账户。同一应用上的多个 X 账号共用余额。</p>
<dl id="xBillingBalance" class="oa-x-balance" hidden><div><dt>总余额</dt><dd id="xTotalBalance"></dd></div><div><dt>预付余额</dt><dd id="xPrepaidBalance"></dd></div><div><dt>免费额度</dt><dd id="xFreeBalance"></dd></div></dl>
<ul id="xFreeGrants" hidden></ul><p id="xBillingStatus" class="notice" role="status"></p>
<div class="oa-x-billing-actions"><button id="xRefreshBilling" type="button">刷新余额</button><button id="xOpenConsole" type="button">去 X 充值 / 查看账单</button></div></section></section>'''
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
   $('xReauthorizeCurrent').hidden=!target?.cid;
   $('xReauthCost').hidden=!target?.cid;
   $('xReauthorizeCurrent').disabled=!ready||busy||!target?.cid||waiting;
   $('xSwitchAccount').hidden=!target?.cid;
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
   $('xConnectOwnApplication').hidden=!row;
   if(row)format().set($('xConnectOwnApplication'),row.application?.mode==='OWN_APP'?'管理自己的 X 开发者应用':'连接自己的 X 开发者应用');
   if(target===billingTarget)return;
   billingTarget=target;billingEpoch++;billingBusy=false;lastBillingCheck=null;
   $('xBillingBalance').hidden=true;$('xFreeGrants').hidden=true;$('xFreeGrants').replaceChildren();
   $('xRefreshBilling').disabled=app?.mode!=='OWN_APP';
   $('xOpenConsole').hidden=app?.mode!=='OWN_APP';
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
    else say(errors[result?.error]||'X 授权未完成，请核对官方应用、权限和 API 资格。',true);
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
  async function openAuthorization(existing=false, compact=false){
   const cid=existing?selectedAccount():null;
   if(existing&&!cid)return false;
   let requestToLoad;
   if(!target||target.cid!==cid){
    closeAuthorization();target={cid,selection:captureSelection(),loading:true,username:cid?handle(selected()?.profile?.username):''};
    requestToLoad=target;
    format().set($('xSaveApplicationStatus'),'');
    format().set($('xSetupStatus'),'');say('');
   }else if(target.loadFailed){
    target.loading=true;target.loadFailed=false;requestToLoad=target;
   }
   format().set($('xBindingTitle'),cid?'连接自己的 X 开发者应用':'绑定 X 账号');
   const user=target.username;
   if(cid)format().set($('xBindingTarget'),user?'当前账号：@{0}':'当前账号：{0}',user||cid);
   else format().set($('xBindingTarget'),'绑定新的 X 账号');
   format().set($('xAuthorizationHint'),target.username
    ?'授权目标：@{0}。请先在浏览器的 X 头像菜单切换到该账号。':'',target.username);
   $('xAuthorization').hidden=false;
   buttons();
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
  async function authorize(reuseCurrent=false,readScope='',expectedConnection=''){await run(async()=>{
   if(!target||!sameSetup(target)||waiting||(reuseCurrent?!target.cid:!matchesSaved())||
      (expectedConnection&&target.cid!==expectedConnection))return;
   const request=target;
   const current=generation;
   const value=readScope?await action('OPERATIONS_AUTHORIZE',{connection_id:request.cid,scope:readScope})
     :reuseCurrent?await action('AUTHORIZE',{expected_connection_id:request.cid})
     :await action('APP_DRAFT_AUTHORIZE',{...accountArgs(request),revision:saved.revision});
   bindingSelection=request.selection;lastBound='';authorizationHandle=value.authorization_handle;
   authorizationTarget=request.cid;authorizationForm=request;waiting=true;onStatusChange();
   if(target!==request||!sameSetup(request)){
    await call('CANCEL',{authorization_handle:authorizationHandle});await load();return;
   }
   const u=new URL(value.authorization_url);
   if(u.origin!=='https://x.com'||u.pathname!=='/i/oauth2/authorize')throw new Error('X_AUTHORIZATION_URL_INVALID');
   try{await openLink(value.authorization_url);}
   catch(error){await load();throw error;}
   if(!ready||generation!==current)throw new Error('X_VIEW_CLOSED');
   await load();
  });}
  if(billingPanel){
   $('xRefreshBilling').onclick=readBilling;
   $('xOpenConsole').onclick=async()=>{try{await openLink('https://console.x.com/');}catch(_){format().set($('xBillingStatus'),'当前宿主无法打开 X Developer Console。');}};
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
  return {async activate(){ready=true;capability.hidden=false;buttons();await run(load);},authorize,reauthorize:()=>authorize(true),openAuthorization,startSetup,openBilling,updateBilling,setupTargetChanged,closeAuthorization,deactivate,
   pendingAuthorization:cid=>authorizationTarget===cid&&waiting,
   dispose(){deactivate();removeEventListener('focus',returned);document.removeEventListener('visibilitychange',visibility);}};
 }
};
'''

SCRIPT += PUBLISH_SCRIPT

SCRIPT += r'''
function OAXOverviewCredits({scope,read,autoRefresh,manualRefresh,openConsole,openBilling,bindDeveloper}){
 const dock=document.querySelector('.wb-dock');
 const workspace=document.querySelector('.oa-content');
 const overview=document.getElementById('xOverview'),rail=document.getElementById('platformAccountRail');
 let panel,identity,bindButton,amounts,refreshButton,settingsButton,details,snapshot=null,revision=null,request=0,timer=0,disposed=false;
 let confirmedUnbound=false;
 const refreshing=new Set();
 function alignTrend(){
   if(!panel?.isConnected)return;
   const start=panel.getBoundingClientRect().top,end=workspace.getBoundingClientRect().bottom;
   const center=window.innerWidth/2,edge=rail.getBoundingClientRect().right+12;
   overview.style.setProperty('--x-trend-center',center-overview.getBoundingClientRect().left+'px');
   overview.style.setProperty('--x-trend-width',Math.min(960,2*(center-edge))+'px');
   workspace.style.setProperty('--x-balance-clearance',Math.max(0,end-start)+'px');
 }
 const dockSize=new ResizeObserver(alignTrend);
 dockSize.observe(dock);
 dockSize.observe(workspace);
 const unknown=()=>OAUI.format('未知');
 const money=(value,currencyDisplay='code')=>Number.isFinite(value)?new Intl.NumberFormat(document.documentElement.lang,{
   style:'currency',currency:'USD',currencyDisplay,maximumFractionDigits:6
 }).format(value):unknown();
 const date=value=>new Intl.DateTimeFormat(document.documentElement.lang,{
   dateStyle:'medium',timeZone:'Asia/Shanghai'
 }).format(value);
 function metric(key,label,value){
   const group=document.createElement('div'),term=document.createElement('dt'),amount=document.createElement('dd');
   group.dataset.field=key;OAUI.set(term,label);OAUI.raw(amount,value);group.append(term,amount);return group;
 }
 function payerLabel(){
   if(snapshot?.payer)return snapshot.payer;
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
 function grantRows(){
   return (snapshot?.balance?.free_grants||[]).filter(row=>row.expires_at&&
     Number.isFinite(Date.parse(row.expires_at))).sort((a,b)=>Date.parse(a.expires_at)-Date.parse(b.expires_at));
 }
 function paintDetails(){
   const balance=snapshot?.balance,stamp=details.querySelector('time');
   OAUI.raw(details.querySelector('h2'),payerLabel());
   const checked=balance?new Date(balance.observed_at*1000):null;
   if(checked){
     stamp.dateTime=checked.toISOString();
     OAUI.set(stamp,'上次核到 {0}',checked.toLocaleString(document.documentElement.lang));
   }else{stamp.removeAttribute('datetime');OAUI.raw(stamp,'');}
   const entries=balance?[metric('prepaid','预付',money(balance.prepaid_balance)),metric('free','赠额',money(balance.free_balance))]:[];
   entries.push(...grantRows().map(row=>metric('grant','赠额到期',money(row.amount)+' · '+date(new Date(row.expires_at)))));
   details.querySelector('dl').replaceChildren(...entries);
   const failed=['RATE_LIMITED','FAILED','RESULT_UNKNOWN'].includes(snapshot?.refresh?.last_result);
   const text=snapshot?.state==='SELECT_REQUIRED'?'请从开发者账单选择当前账户。':
     failed?'最近一次刷新未取得新余额，金额和时间为上次成功读取。':
     '金额来自已保存的 X 官方余额。官方消费缺值时显示未知。';
   OAUI.set(details.querySelector('[data-credit-note]'),text);
 }
 function paint(){
   if(!panel){
     panel=document.createElement('aside');panel.id='xCreditsOverview';panel.setAttribute('aria-labelledby','xCreditsCurrentPayer');
     panel.innerHTML='<span id="xCreditsCurrentPayer"></span><button id="xCreditsBindDeveloper" type="button" aria-haspopup="dialog" hidden></button><dl id="xCreditsAmounts"></dl><button id="xCreditsRefresh" type="button" aria-haspopup="dialog"></button><button id="xCreditsSettings" type="button" aria-haspopup="dialog" aria-controls="xPayerDialog" hidden>'''''+icon('gear')+r'''</button><dialog id="xCreditDetails" aria-labelledby="xCreditDetailsTitle"><h2 id="xCreditDetailsTitle"></h2><time></time><dl></dl><p data-credit-note></p><p data-credit-link-error role="status"></p><button type="button" data-credit-console></button> <button type="button" data-credit-billing></button><form method="dialog"><button type="submit"></button></form></dialog>';
     identity=panel.querySelector('#xCreditsCurrentPayer');amounts=panel.querySelector('#xCreditsAmounts');
     bindButton=panel.querySelector('#xCreditsBindDeveloper');
     OAUI.set(bindButton,'绑定');
     bindButton.setAttribute('aria-label',OAUI.format('绑定开发者账户'));
     bindButton.onclick=event=>{if(event.isTrusted&&confirmedUnbound&&scope().overview)bindDeveloper();};
     refreshButton=panel.querySelector('#xCreditsRefresh');
     OAUI.set(refreshButton,'立即刷新');
     refreshButton.onclick=event=>{if(event.isTrusted&&snapshot?.payer)void manualRefresh(snapshot.payer,()=>{
       OAUI.raw(details.querySelector('[data-credit-link-error]'),'');paintDetails();details.showModal();
     });};
     settingsButton=panel.querySelector('#xCreditsSettings');
     OAUI.attr(settingsButton,'aria-label','开发者账户设置');
     OAUI.attr(settingsButton,'title','开发者账户设置');
     settingsButton.onclick=event=>{
       if(event.isTrusted&&snapshot?.payer&&scope().overview)void openBilling();
     };
     details=panel.querySelector('dialog');
     const consoleButton=details.querySelector('[data-credit-console]');
     OAUI.set(consoleButton,'打开 X 开发者控制台');
     consoleButton.onclick=event=>{
       if(!event.isTrusted)return;
       const status=details.querySelector('[data-credit-link-error]');
       OAUI.raw(status,'');
       void openConsole().catch(()=>OAUI.set(status,'当前宿主无法打开控制台。'));
     };
     const billingButton=details.querySelector('[data-credit-billing]');
     OAUI.set(billingButton,'开发者账单');
     billingButton.onclick=event=>{if(event.isTrusted){details.close();void openBilling();}};
     OAUI.set(details.querySelector('button[type=submit]'),'关闭');
     dockSize.observe(panel);
   }
   if(!panel.isConnected)dock.prepend(panel);
   paintIdentity();
   refreshButton.hidden=settingsButton.hidden=!snapshot?.payer;
   const balance=snapshot?.balance,value=balance?.total_balance;
   const total=metric('total','总余额',money(value,'narrowSymbol'));
   if(Number.isFinite(value)){
     const green=Math.max(0,Math.min(1,value))*100;
     total.style.setProperty('--x-credit-tint',
       'color-mix(in oklab,var(--x-credit-green) '+green+'%,var(--x-credit-red))');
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
   amounts.replaceChildren(total,metric('daily','今日消费',money(snapshot?.official_today,'narrowSymbol')),
     metric('monthly','本月消费',money(snapshot?.official_total,'narrowSymbol')));
   history.update(snapshot?.history);
   alignTrend();
   if(details.open)paintDetails();
 }
 const history=OAXPayerHistory();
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
       const value=await autoRefresh(payer);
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
     clearTimeout(timer);
     if(revision!==null){request++;revision=null;snapshot=null;confirmedUnbound=false;}
     if(details?.open)details.close();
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
   revision=null;request++;clearTimeout(timer);confirmedUnbound=false;
   if(reset){snapshot=null;if(panel?.isConnected)paint();}
   sync();
 }
 document.addEventListener('visibilitychange',schedule);
 return {sync,reload,dispose(){
   disposed=true;request++;clearTimeout(timer);document.removeEventListener('visibilitychange',schedule);
   history.dispose();dockSize.disconnect();workspace.style.removeProperty('--x-balance-clearance');
   if(details?.open)details.close();panel?.remove();
 }};
}
'''

SCRIPT += r'''
function OAXPayerHistory(){
 const block=document.getElementById('xPayerTrend'),canvas=block.querySelector('canvas');
 const plot=canvas.parentElement,output=plot.querySelector('output'),empty=block.querySelector('[data-trend-empty]');
 const dateBox=block.querySelector('[data-trend-date]'),dateInput=dateBox.querySelector('input');
 const controls=[...block.querySelectorAll('[data-period]')],day=86400000,hour=3600000;
 const iso=stamp=>new Date(stamp).toISOString().slice(0,10),shown=stamp=>iso(stamp).slice(5);
 const time=stamp=>new Date(stamp).toISOString().slice(11,16);
 const series=['spend','recharge'],names={spend:'花费',recharge:'充值'};
 const dollars=value=>Number.isFinite(value)?new Intl.NumberFormat(document.documentElement.lang,{
  style:'currency',currency:'USD',currencyDisplay:'code',maximumFractionDigits:4}).format(value):'未知';
 let data,period='month',points=[],selected=-1,bounds=null,quantity=0;
 function render(){
  const origin=new Date(data?.as_of||Date.now()),year=origin.getUTCFullYear(),m=origin.getUTCMonth();
  const anchor=Date.UTC(year,m,origin.getUTCDate());
  dateInput.min=iso(Date.UTC(year-1,m,origin.getUTCDate()));
  dateInput.max=iso(anchor);
  if(!dateInput.value||dateInput.value>dateInput.max||dateInput.value<dateInput.min)dateInput.value=dateInput.max;
  const start=period==='year'?Date.UTC(year,0,1):anchor-(period==='quarter'?90:29)*day;
  const end=period==='year'?Date.UTC(year+1,0,1):anchor+day;
  const source=data?.source;
  const valid=source==='X_OFFICIAL_TRANSACTION_HISTORY'||source==='ISOLATED_DEMO';
  const rows=new Map(valid&&Array.isArray(data.rows)?data.rows.map(row=>[row.date,row]):[]);
  points=[];
  if(period==='day'){
   const local=Date.parse(dateInput.value+'T00:00:00Z');
   const hours=new Map(valid&&Array.isArray(data.hours)?data.hours.map(row=>[row.at,row]):[]);
   for(let index=0;index<24;index++){
    const from=local+index*hour,to=from+hour,key=new Date(from).toISOString();
    const row=hours.get(key);
    points.push({from,to,buckets:series.map(series=>{
     const value=row?.[series];return Number.isFinite(value)&&value>=0?value:null;
    })});
   }
  }else for(let from=start;from<end;){
   const to=period==='year'?Date.UTC(year,new Date(from).getUTCMonth()+1,1):
     Math.min(end,from+(period==='quarter'?7:1)*day);
   const buckets=series.map(key=>{
    if(from>anchor)return null;
    let total=0;
    for(let date=from;date<to&&date<=anchor;date+=day){
     const value=rows.get(iso(date))?.[key];
     if(!Number.isFinite(value)||value<0)return null;
     total+=value;
    }
    return total;
   });
   points.push({from,to,buckets});from=to;
  }
  quantity=points.filter(row=>row.buckets.some(value=>value!==null)).length;
  block.dataset.points=String(points.length);
  block.dataset.visiblePoints=String(quantity);
  selected=-1;output.hidden=true;empty.hidden=!!quantity;
  const unit=period==='year'?'按月':period==='quarter'?'按周':period==='day'?'按小时':'按日';
  block.querySelector('[data-trend-period]').textContent=(period==='day'?'':iso(start)+' — '+iso(end-day)+' · ')+'UTC · USD · '+unit;
  dateBox.hidden=period!=='day';
  empty.textContent=period==='day'?'暂无可核实的小时记录。':'暂无可核实的官方支出与充值记录。';
  const label=block.querySelector('[data-trend-source]');
  label.textContent=source==='ISOLATED_DEMO'?'隔离演示数据':source==='X_OFFICIAL_TRANSACTION_HISTORY'?'X 官方已核记录':'';
  requestAnimationFrame(draw);
 }
 function draw(){
  if(!canvas.clientWidth)return;
  const width=canvas.clientWidth,height=canvas.clientHeight,scale=window.devicePixelRatio||1;
  const expectedWidth=Math.round(width*scale),expectedHeight=Math.round(height*scale);
  if(canvas.width!==expectedWidth||canvas.height!==expectedHeight){
   canvas.width=expectedWidth;canvas.height=expectedHeight;
  }
  const c=canvas.getContext('2d'),style=getComputedStyle(block);
  if(!c)return;
  c.setTransform(scale,0,0,scale,0,0);c.clearRect(0,0,width,height);
  if(!quantity){bounds=null;return;}
  const values=points.flatMap(row=>row.buckets).filter(value=>value!==null),peak=Math.max(0,...values);
  const power=Math.pow(10,Math.floor(Math.log10(Math.max(peak,0.01)/4)));
  const scaled=peak/4/power,tick=(scaled<=1?1:scaled<=2?2:scaled<=5?5:10)*power;
  const top=12,bottom=height-25,left=46,right=width-24;
  const x=index=>left+(right-left)*index/Math.max(1,points.length-1);
  const y=value=>bottom-(bottom-top)*value/(4*tick);
  bounds={left,right};
  const axis=getComputedStyle(block.querySelector('[data-trend-period]')).color;
  c.font='11px '+style.fontFamily;c.textBaseline='middle';c.fillStyle=axis;
  c.strokeStyle=axis;c.lineWidth=1;
  c.textAlign='right';
  for(let i=0;i<=4;i++){
   const value=i*tick,heightY=y(value);
   c.globalAlpha=.22;c.beginPath();c.moveTo(left,heightY);c.lineTo(right,heightY);c.stroke();c.globalAlpha=1;
   c.fillText(new Intl.NumberFormat(document.documentElement.lang,{maximumFractionDigits:3}).format(value),left-6,heightY);
  }
  const every=width<570?Math.ceil(points.length/5):points.length<=12?1:Math.ceil(points.length/7);
  const labels=points.map((_,index)=>index).filter(index=>index%every===0);
  if(points.length-1-labels[labels.length-1]>=Math.floor(every/2)+1)labels.push(points.length-1);
  c.textAlign='center';
  for(const index of labels){
   const caption=period==='year'?(new Date(points[index].from).getUTCMonth()+1)+'月':
     period==='day'?time(points[index].from):shown(points[index].from);
   c.fillText(caption,x(index),height-10);
  }
  if(selected>=0){
   c.strokeStyle=axis;c.globalAlpha=.55;c.setLineDash([3,5]);
   c.beginPath();c.moveTo(x(selected),top);c.lineTo(x(selected),bottom);c.stroke();c.setLineDash([]);c.globalAlpha=1;
  }
  series.forEach((key,seriesIndex)=>{
   c.strokeStyle=c.fillStyle=style.getPropertyValue('--trend-'+key).trim();c.lineWidth=2.5;c.lineJoin=c.lineCap='round';
   c.beginPath();let started=false;
   points.forEach((point,index)=>{
    const value=point.buckets[seriesIndex];
    if(value===null){started=false;return;}
    if(started)c.lineTo(x(index),y(value));else c.moveTo(x(index),y(value));
    started=true;
   });c.stroke();
   points.forEach((point,index)=>{
    const value=point.buckets[seriesIndex];if(value===null)return;
    const dot=index===selected?4.5:points.length<=15||index===0||index===points.length-1||
      points[index-1].buckets[seriesIndex]===null||points[index+1].buckets[seriesIndex]===null?2:0;
    if(dot){c.beginPath();c.arc(x(index),y(value),dot,0,Math.PI*2);c.fill();}
   });
  });
 }
 function peek(index){
  if(!points[index])return;
  selected=index;
  const {from,to,buckets}=points[index],when=period==='year'?iso(from).slice(0,7):
    period==='quarter'?shown(from)+' – '+shown(to-day):period==='day'?iso(from)+' '+time(from)+' UTC':iso(from);
  output.textContent=when+' · '+series.map((key,i)=>names[key]+' '+dollars(buckets[i])).join(' · ');
  output.hidden=false;draw();
 }
 controls.forEach(button=>button.addEventListener('click',()=>{
  period=button.dataset.period;
  for(const control of controls)control.setAttribute('aria-pressed',String(button===control));
  render();
 }));
 dateInput.addEventListener('change',render);
 canvas.addEventListener('pointermove',event=>{
  if(!bounds||!quantity)return;
  const local=event.clientX-canvas.getBoundingClientRect().left;
  peek(Math.max(0,Math.min(points.length-1,Math.round((local-bounds.left)/(bounds.right-bounds.left)*(points.length-1)))));
 });
 function clear(){selected=-1;output.hidden=true;draw();}
 canvas.addEventListener('pointerleave',clear);
 canvas.addEventListener('blur',clear);
 canvas.addEventListener('keydown',event=>{
  if(!quantity||!['ArrowLeft','ArrowRight'].includes(event.key))return;
  event.preventDefault();
  if(selected<0)peek(0);else peek(Math.max(0,Math.min(points.length-1,selected+(event.key==='ArrowLeft'?-1:1))));
 });
 const resize=new ResizeObserver(draw);resize.observe(canvas);
 return {update(next){data=next;render();},dispose(){resize.disconnect();}};
}
'''
