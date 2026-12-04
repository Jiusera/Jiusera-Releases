"""X adapter for the accepted native management workspace."""
from .x_schedule_ui import HTML as SCHEDULE_HTML
from .x_operating_ui import HTML as OPERATING_HTML
from .x_publish_ui import HTML as PUBLISH_HTML, SCRIPT as PUBLISH_SCRIPT

from .management_locale import FALLBACK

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
.oa-x-home-nav button,.oa-x-home-posts header button{min-height:44px;padding-inline:13px}
.oa-x-home-posts{min-width:0;display:grid;gap:10px}
.oa-x-home-posts header{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;justify-content:space-between}
.oa-x-home-posts h2,.oa-x-home-posts p,.oa-x-home-work p,.oa-x-home-work h2{margin:0}
#xHomePostsState{font-size:12px;color:var(--muted)}
#xHomePostRows{list-style:none;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));grid-auto-flow:dense;
 gap:clamp(9px,1.6vw,16px);margin:0;padding:0}
#xHomePostRows li{grid-column:span 6;min-width:0;container-type:inline-size;border:1px solid var(--line);border-radius:13px;
 overflow:hidden;background:var(--surface);display:flex;flex-direction:column}
#xHomePostRows li:first-child{grid-column:span 8;border-color:color-mix(in srgb,var(--wb-active) 42%,var(--line))}
#xHomePostRows li:nth-child(2){grid-column:span 4}
#xHomePostRows li:only-child{grid-column:1/-1}
#xHomePostRows .x-post-body{min-width:0;display:flex;flex-direction:column;gap:8px;flex:1;padding:clamp(12px,2vw,20px)}
#xHomePostRows .x-post-body p{white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px;line-height:1.55}
#xHomePostRows .x-post-featured .x-post-body p{font-size:clamp(17px,2vw,24px);line-height:1.4;font-weight:650}
#xHomePostRows small,.x-post-rank{color:var(--muted);font-size:12px}
#xHomePostRows button{align-self:flex-start;min-height:42px;margin-top:auto}
.oa-x-home-work{display:grid;gap:9px;grid-template-columns:repeat(auto-fit,minmax(min(100%,235px),1fr))}
.oa-x-home-work>.panel{min-width:0;padding:10px 14px}
.oa-x-home-work ol{padding-inline-start:18px;margin:0;overflow-wrap:anywhere}
.oa-x-home-work button{min-height:44px}
@media(max-width:610px){
 .oa-x-home-top{gap:12px;padding:13px;grid-template-columns:minmax(0,1fr)}
 .oa-x-home-nav{justify-content:flex-start}
 #xHomePostRows{grid-template-columns:minmax(0,1fr)}
 #xHomePostRows li,#xHomePostRows li:first-child,#xHomePostRows li:nth-child(2){grid-column:auto}
}
</style>
<section id="xOverview" aria-label="各号近期帖子" hidden>
 <div id="xOverviewBody">
  <ol id="xOverviewPostRows" aria-label="近期帖子"></ol>
  <nav id="xOverviewPager" aria-label="帖子翻页" hidden>
   <button id="xOverviewPrev" type="button" aria-label="上一页">‹</button>
   <span id="xOverviewPage" aria-live="polite"></span>
   <button id="xOverviewNext" type="button" aria-label="下一页">›</button>
  </nav>
  <p id="xOverviewStatus" role="status"></p>
 </div>
 <dialog id="xOverviewReader" aria-labelledby="xOverviewReaderAuthor">
  <header><div class="x-timeline-identity" id="xOverviewReaderAuthor"></div>
   <button id="xOverviewReaderClose" type="button" aria-label="关闭" autofocus>×</button></header>
  <div id="xOverviewReaderText" tabindex="0"></div>
  <footer><button id="xOverviewReaderOpen" type="button">打开原帖 ↗</button></footer>
 </dialog>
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
 <section class="oa-x-home-posts" aria-labelledby="xHomePostsTitle">
  <header><h2 id="xHomePostsTitle">最近帖子</h2>
    <button type="button" id="xHomeLoad">刷新本机回执</button></header>
  <p id="xHomePostsState" role="status"></p>
  <ol id="xHomePostRows" aria-label="本号最近帖子"></ol>
 </section>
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
#xOverview:not([hidden]),#xOverviewBody{display:grid;gap:8px;min-width:0}
.oa-native.oa-x-workspace #nativeWorkspace:has(#xOverview:not([hidden]))>.oa-footer{display:none}
.oa-management.oa-native.oa-x-workspace:has(#xCreditsOverview) .oa-content{
 padding-block-end:calc(var(--wb-dock) + 66px);scroll-padding-block-end:calc(var(--wb-dock) + 66px)}
.oa-management.oa-native.oa-x-workspace:has(#xCreditsOverview):has(#wbDockTip:not([hidden])) .oa-content{
 padding-block-end:calc(var(--wb-dock) + 94px);scroll-padding-block-end:calc(var(--wb-dock) + 94px)}
.oa-native .wb-dock>#xCreditsOverview{
 position:absolute;inset:auto auto calc(100% + var(--wb-dock-gap) + 2px) 50%;transform:translateX(-50%);
 box-sizing:border-box;inline-size:max-content;max-inline-size:calc(100vw - 20px);min-inline-size:0;
 display:grid;grid-template-columns:auto minmax(0,1fr);align-items:center;gap:5px;
 padding:3px 5px 3px 12px;border-radius:999px;
 background:var(--wb-panel);box-shadow:var(--wb-floating)}
.oa-native .wb-dock-wrap:has(#wbDockTip:not([hidden])) #xCreditsOverview{inset-block-end:calc(100% + 36px)}
#xCreditsOverviewTitle{font-size:11px;font-weight:650;white-space:nowrap}
#xCreditsAccounts{display:flex;align-items:center;gap:var(--wb-dock-gap);min-inline-size:0;
 overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x proximity;scroll-padding-inline:5px;
 scrollbar-width:thin;scrollbar-color:var(--wb-border) transparent;margin:0;padding:5px;list-style:none}
#xCreditsAccounts li{flex:none;min-inline-size:0;scroll-snap-align:start}
.oa-management.oa-native[data-workbench] .wb-dock #xCreditsAccounts button{
 inline-size:auto;gap:6px;padding-inline:10px;border-radius:999px}
#xCreditsAccounts button b{max-inline-size:8em;overflow:hidden;text-overflow:ellipsis}
#xCreditsAccounts [data-credit-value],#xCreditDetails [data-credit-value]{font-variant-numeric:tabular-nums;white-space:nowrap}
#xCreditDetails{inline-size:min(320px,calc(100% - 28px));box-sizing:border-box;
 background:var(--wb-panel);color:inherit;border:0;
 border-radius:16px;padding:16px;box-shadow:var(--wb-floating)}
#xCreditDetails::backdrop{background:rgb(0 0 0 / .18)}
#xCreditDetails :is(h2,p){margin:0 0 8px;overflow-wrap:anywhere}
#xCreditDetails time{display:block;margin-bottom:8px;font-size:12px}
#xCreditDetails :is(p,time):empty{display:none}
.oa-native .wb-dock #xCreditDetails button{inline-size:auto;padding-inline:16px;border-radius:999px}
#xOverviewStatus{margin:0;padding-block:8px;color:var(--muted);font-size:13px}
#xOverviewStatus:empty,#xOverviewPostRows:empty{display:none}
#xOverviewPostRows{display:grid;grid-template-columns:repeat(var(--x-overview-columns,1),minmax(0,1fr));
 align-items:start;gap:10px;margin:0;padding:0;list-style:none}
#xOverviewPager:not([hidden]){display:flex;justify-content:center;align-items:center;gap:8px}
#xOverviewPager span{min-inline-size:46px;text-align:center;color:var(--muted);font-size:12px;font-variant-numeric:tabular-nums}
.oa-native #xOverviewPager button{width:38px;min-height:34px;padding:0;font-size:20px;line-height:1}
#xOverview .x-media-card{position:relative;isolation:isolate;min-width:0;overflow:hidden;backface-visibility:hidden;
 display:grid;gap:7px;padding:clamp(10px,1.25cqw,15px);border-radius:13px;cursor:pointer;
 background:color-mix(in srgb,var(--ink) 3.5%,var(--oh-surface,var(--surface)))}
#xOverview .x-media-card[hidden]{display:none}
#xOverview .x-media-card>.jiu-card-motion-face::before{display:none}
#xOverview .x-media-card[data-card-hover]{z-index:2;
 box-shadow:0 9px 23px -12px color-mix(in srgb,var(--ink) 55%,transparent),
  0 -6px 17px -11px color-mix(in srgb,var(--oh-highlight,white) 80%,transparent)}
#xOverview .x-media-card[data-card-press-rest]{transform:none;transition:none;box-shadow:none}
#xOverview .x-timeline-header{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:9px}
#xOverview .x-timeline-header .avatar{width:31px;height:31px;min-width:31px;border-radius:50%;overflow:hidden}
#xOverview .x-timeline-header .avatar img{display:block;object-fit:cover}
#xOverview .x-timeline-identity{display:flex;align-items:baseline;gap:2px 8px;flex-wrap:wrap;min-width:0;overflow-wrap:anywhere}
#xOverview .x-timeline-identity strong{font-size:14px;font-weight:690}
#xOverview .x-timeline-identity :is(span,time){font-size:12px;color:var(--muted)}
#xOverview .x-timeline-text{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden;
 margin:0;font-size:clamp(14px,1.35cqw,15px);line-height:1.5;white-space:pre-wrap;overflow-wrap:anywhere;cursor:text}
.oa-native #xOverview :is(.x-timeline-open,.x-timeline-toggle){display:inline-grid;place-items:center;
 min-block-size:32px;padding:0 6px;background:none!important;box-shadow:none!important;border:0;color:var(--ink)}
.oa-native #xOverview .x-timeline-open{min-inline-size:32px;font-size:16px}
.oa-native #xOverview .x-timeline-toggle{margin-inline-start:auto;color:var(--wb-active);font-size:12px}
#xOverview .x-timeline-toggle[hidden],#xOverview .x-timeline-footer:not(:has(span,button:not([hidden]))){display:none}
#xOverview .x-timeline-footer{display:flex;align-items:center;justify-content:space-between;gap:5px}
#xOverview :is(.x-timeline-open,.x-timeline-toggle):focus-visible{outline:2px solid currentColor;outline-offset:-2px}
#xOverview .x-timeline-media{display:flex;gap:4px;align-items:start}
#xOverview .x-timeline-media:empty{display:none}
#xOverview .x-timeline-media figure{position:relative;flex:0 1 102px;height:66px;
 margin:0;min-width:0;border-radius:8px;overflow:hidden;
 background:color-mix(in srgb,var(--ink) 4%,var(--oh-surface,var(--surface)))}
#xOverview .x-timeline-media img{display:block;width:100%;height:100%;object-fit:cover}
#xOverview .x-timeline-media figcaption{position:absolute;inset:auto auto 3px 3px;padding:2px 4px;
 border-radius:5px;color:#fff;background:#182226d9;font-size:10px}
#xOverview .x-media-metrics{display:flex;gap:3px 10px;flex-wrap:wrap;color:var(--muted);
 font-size:12px;line-height:1.35;font-variant-numeric:tabular-nums}
#xOverview .x-media-metrics span{overflow-wrap:anywhere}
#xOverviewReader{inline-size:min(610px,calc(100vw - 32px));max-block-size:calc(100dvh - 36px);
 box-sizing:border-box;padding:16px;border:0;border-radius:15px;background:var(--oh-surface,var(--surface));
 color:var(--ink);box-shadow:var(--wb-floating);overflow:hidden}
#xOverviewReader[open]{display:grid;grid-template-rows:auto minmax(0,1fr) auto;gap:10px}
#xOverviewReader::backdrop{background:#12151980}
#xOverviewReader header{display:flex;align-items:center;justify-content:space-between;gap:10px}
#xOverviewReader footer{display:flex;justify-content:flex-end}
#xOverviewReaderText{min-block-size:0;overflow:auto;overscroll-behavior:contain;white-space:pre-wrap;
 overflow-wrap:anywhere;line-height:1.58;padding:3px;font-size:15px}
#xOverviewReaderClose{min-inline-size:38px;padding:0;font-size:20px}
@media (any-hover:hover) and (any-pointer:fine) and (prefers-reduced-motion:no-preference){
 #xOverview .x-media-card{transition:transform 135ms ease-out}
}
@container(max-width:420px){
 #xOverview .x-timeline-header{gap:7px}
 #xOverview .x-timeline-identity time{flex-basis:100%}
 #xOverview .x-timeline-media figure{height:50px;flex-basis:78px}
}
@media (pointer:coarse){
 .oa-native #xOverview :is(.x-timeline-open,.x-timeline-toggle),.oa-native #xOverviewPager button,
 .oa-native #xOverviewReader :is(header,footer) button{min-block-size:44px}
 .oa-native #xOverviewPager button,#xOverviewReaderClose{min-inline-size:44px}
 .oa-native #xOverview .x-timeline-open{min-inline-size:44px}
}
@media(max-height:580px){
 #xOverview .x-timeline-media figure{height:48px;flex-basis:78px}
 #xOverview .x-timeline-text{-webkit-line-clamp:2}
}
@media(min-width:1350px) and (min-height:815px){
 #xOverview .x-timeline-media{--x-overview-thumb-height:clamp(122px,calc(100dvh - 738px),158px);gap:5px}
 #xOverview .x-timeline-media figure{height:var(--x-overview-thumb-height);flex:0 1 calc(var(--x-overview-thumb-height) * 1.55)}
 #xOverview .x-timeline-media:has(>figure:nth-child(2)) figure{flex:1 1 0}
 #xOverview .x-timeline-media:has(>figure:nth-child(3)) figure{height:90px}
}
.x-post-square{flex:none;aspect-ratio:1;position:relative;display:grid;place-items:center;overflow:hidden;
 border-radius:9px;background:color-mix(in srgb,var(--ink) 7%,var(--oh-surface));color:var(--muted)}
#xHomePostRows li{flex-direction:row;align-items:flex-start}
#xHomePostRows .x-post-square{inline-size:clamp(70px,29cqw,156px);margin:10px 0 10px 10px}
.x-post-square img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.x-post-square img:not([data-ready]){visibility:hidden}
.x-post-square:has(img[data-ready]) small{visibility:hidden}
.x-post-square small{font-size:10px}
#xPlatformOverviewBack:not([hidden]){display:flex;align-items:center;justify-content:center;width:100%;min-height:42px;padding:0}
.oa-x-workspace:has(#xOverview:not([hidden])) #nativeWorkspace>.oa-account-header>.oa-heading{display:none}
#xPlatformOverviewBack[aria-current="page"]{color:var(--wb-active);font-weight:700}
#xPlatformOverviewBack .oa-platform-label{justify-content:center}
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
function OAXOverviewCredits({scope,read,label}){
 const interval=5*60*1000, records=new Map();
 const dock=document.querySelector('.wb-dock');
 const hex=/^[a-f0-9]{64}$/;
 let timeout=0,flight=null,accountLayout='',disposed=false;
 let panel,accounts,details,detailTarget='',items=[];
 const pin=row=>row?.billing&&hex.test(row.binding_revision)&&hex.test(row.billing.selection)&&hex.test(row.billing.application_key)
   ?JSON.stringify([row.connection_id,row.binding_revision,row.billing.selection]):'';
 const eligible=row=>pin(row)&&row.state==='BOUND_IDLE'&&row.authorization?.state!=='REFRESH_UNKNOWN';
 const notes={
   X_CREDITS_FREE_UNVERIFIED:'免费性未获确认 · 仅显示已有余额',
   X_HTTP_401:'X 未接受当前授权（401）',X_HTTP_403:'X 拒绝读取此应用余额（403）',
   X_HTTP_402:'X 当前限制额度读取（402）',X_HTTP_429:'X 限流，稍后自动再查（429）',
   X_REAUTHORIZATION_REQUIRED:'当前授权不可用',X_REFRESH_RESULT_UNKNOWN:'续期结果待核',
   X_BINDING_CHANGED:'绑定已变更，等待账号刷新',X_APPLICATION_CHANGED:'应用已变更，等待账号刷新',
   TIMEOUT:'余额查询超时',TRANSPORT_ERROR:'网络暂不可用',HOST_TIMEOUT:'宿主读取超时',
   RESPONSE_DECODE_ERROR:'X 响应暂不可读',X_CREDITS_RESPONSE_INVALID:'X 余额字段不完整'
 };
 function number(value){
   return new Intl.NumberFormat(document.documentElement.lang,{style:'currency',currency:'USD',
     currencyDisplay:'code',maximumFractionDigits:6}).format(value);
 }
 function node(tag){return document.createElement(tag);}
 function updateRow(item,row,shared){
   const record=records.get(pin(row)), value=record?.value;
   const amount=value?number(value.total_balance):'—';
   const button=item.firstElementChild;
   OAUI.raw(button.querySelector('[data-credit-value]'),amount);
   OAUI.attr(button,'aria-label','{0} · X API 余额 {1}',label(row),amount);
   if(detailTarget!==row.connection_id||!details.open)return;
   const date=details.querySelector('time');
   OAUI.raw(details.querySelector('h2'),label(row));
   OAUI.raw(details.querySelector('[data-credit-value]'),amount);
   if(value){
     const checked=new Date(value.checked_at*1000);
     date.dateTime=checked.toISOString();
     OAUI.set(date,'上次核到 {0}',checked.toLocaleString(document.documentElement.lang));
   }else{
     date.removeAttribute('datetime');
     OAUI.raw(date,'');
   }
   const hint=!row.billing&&row.own_application==='UNCONFIGURED'?'共享应用 · 余额不可见':
     (notes[record?.error]||(record?.error?'余额暂不可读':
       !eligible(row)?(row.authorization?.state==='REFRESH_UNKNOWN'?'续期结果待核':'当前授权不可用'):
       !value?(record?.busy?'正在读取余额…':'尚未取得余额'):''));
   const suffix=[hint?OAUI.format(hint):'',shared?OAUI.format('同一应用 · 共用额度'):'',
                 value?.prepaid_balance<0?OAUI.format('预付余额 {0}',[number(value.prepaid_balance)]):''];
   OAUI.raw(details.querySelector('[data-credit-note]'),suffix.filter(Boolean).join(' · '));
 }
 function paintOverview(rows,grouped){
   if(!panel){
     panel=node('aside');panel.id='xCreditsOverview';panel.setAttribute('aria-labelledby','xCreditsOverviewTitle');
     const title=node('span');title.id='xCreditsOverviewTitle';OAUI.set(title,'X API 余额');
     accounts=node('ul');accounts.id='xCreditsAccounts';
     details=node('dialog');details.id='xCreditDetails';details.setAttribute('aria-labelledby','xCreditDetailsTitle');
     details.innerHTML='<h2 id="xCreditDetailsTitle"></h2><p data-credit-value></p><time></time><p data-credit-note></p><form method="dialog"><button type="submit"></button></form>';
     OAUI.set(details.querySelector('button'),'关闭');panel.append(title,accounts,details);
   }
   if(!panel.isConnected)dock.prepend(panel);
   const layout=JSON.stringify(rows.map(row=>[row.connection_id,label(row)]));
   if(layout!==accountLayout){
     accountLayout=layout;
     if(details.open&&!rows.some(row=>row.connection_id===detailTarget))details.close();
     items=rows.map(row=>{
       const item=node('li'),button=node('button'),title=node('b'),value=node('span');
       item.dataset.creditConnection=row.connection_id;
       OAUI.raw(title,label(row));
       value.dataset.creditValue='';button.type='button';button.setAttribute('aria-haspopup','dialog');
       button.onclick=()=>{detailTarget=row.connection_id;details.showModal();sync();};
       button.append(title,value);item.append(button);return item;
     });
     accounts.replaceChildren(...items);
   }
   rows.forEach((row,index)=>updateRow(items[index],row,grouped(row)));
 }
 function rememberFailure(record,code,retryAt){
   record.error=code;
   record.failures+=1;
   const now=Date.now();
   if(code==='X_BINDING_CHANGED'||code==='X_APPLICATION_CHANGED'||code==='X_CONNECTION_NOT_FOUND'){
     record.value=null;record.due=Infinity;return;
   }
   if(code==='X_CREDITS_FREE_UNVERIFIED'){record.due=now+interval;return;}
   const restricted=/^X_HTTP_40[123]$/.test(code);
   const delay=restricted?3*interval:interval*2**Math.min(record.failures-1,3);
   record.due=Math.max(now+delay,Number.isSafeInteger(retryAt)?retryAt*1000:0);
 }
 async function fetchBalance(row,record,key){
   try{
     const result=await read('BILLING',{connection_id:row.connection_id,expected_application:row.billing.selection,
       binding_revision:row.binding_revision});
     if(disposed||records.get(key)!==record)return;
     if(result.connection_id!==row.connection_id||result.binding_revision!==row.binding_revision||
         result.application!==row.billing.selection)throw new Error('X_BINDING_CHANGED');
     if(result.state==='RATE_LIMITED'){rememberFailure(record,'X_HTTP_429',result.retry_at);return;}
     if(result.state==='UNAVAILABLE'){rememberFailure(record,result.reason||'TRANSPORT_ERROR');return;}
     if(result.state!=='AVAILABLE'||result.source!=='X_API'||result.currency!=='USD'||
        !Number.isFinite(result.total_balance)||result.total_balance<0||!Number.isFinite(result.prepaid_balance)||
        !Number.isFinite(result.checked_at)||result.checked_at<=0||result.checked_at>8640000000000)
       throw new Error('X_CREDITS_RESPONSE_INVALID');
     record.value=result;
     record.error='';record.failures=0;record.due=Date.now()+interval;
   }catch(error){
     if(!disposed&&records.get(key)===record)rememberFailure(record,error.message);
   }finally{
     record.busy=false;flight=null;sync();
   }
 }
 function sync(){
   clearTimeout(timeout);
   if(disposed)return;
   const active=scope();
   const known=new Set(active.rows.map(pin).filter(Boolean));
   for(const key of records.keys())if(!known.has(key))records.delete(key);
   if(!active.overview||!active.rows.length){if(details?.open)details.close();panel?.remove();return;}
   if(document.hidden)return;
   const groups=new Map();
   for(const row of active.rows){
     const app=row.billing?.application_key;
     if(hex.test(app))groups.set(app,(groups.get(app)||0)+1);
   }
   const grouped=row=>groups.get(row.billing?.application_key)>1;
   let next=null;
   for(const row of active.rows){
     if(!eligible(row))continue;
     const key=pin(row);
     if(!records.has(key))records.set(key,{value:null,error:'',failures:0,due:0,busy:false});
     const record=records.get(key);
     if(!next||record.due<next.record.due)next={key,row,record};
   }
   const begin=!flight&&next&&next.record.due<=Date.now();
   if(begin){flight=next.key;next.record.busy=true;}
   paintOverview(active.rows,grouped);
   if(begin)void fetchBalance(next.row,next.record,next.key);
   else if(!flight&&next&&Number.isFinite(next.record.due)){
     timeout=setTimeout(sync,Math.min(2**31-1,Math.max(1,next.record.due-Date.now())));
   }
 }
 document.addEventListener('visibilitychange',sync);
 addEventListener('pageshow',sync);
 return {sync,dispose(){
   disposed=true;clearTimeout(timeout);records.clear();panel?.remove();
   document.removeEventListener('visibilitychange',sync);
   removeEventListener('pageshow',sync);
 }};
}
'''
