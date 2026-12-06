"""Read-only, account-scoped landing for the OpenAhoy WeChat workspace."""

def html(icon):
    actions = (
        ('wxHomeArticles', 'source_library', '文章与草稿'),
        ('wxHomeReaders', 'person', '读者与消息'),
        ('wxHomeComments', 'wechat', '文章留言'),
        ('wxHomeSettings', 'gear', '公众号配置'),
        ('wxHomeProfile', 'account_permissions', '资料与权限'),
        ('wxHomeRefresh', 'refresh', '刷新本号'),
    )
    buttons = ''.join(f'<button type="button" id="{id_}">{icon(glyph)}<span>{label}</span></button>'
                      for id_, glyph, label in actions)
    return '''
<section id="wechatAccountHome" aria-label="公众号主页" hidden>
 <p id="wxHomeEmpty" hidden>选择或添加公众号后查看本号数据。</p>
 <div id="wxHomeData">
 <div class="wx-home-data-column">
  <section class="wx-home-statband" aria-labelledby="wxHomeStatsTitle">
   <header class="wx-home-identity">
    <h1 id="wxHomeName"></h1>
    <div class="wx-home-follower">
     <p>当前粉丝</p><strong id="wxHomeAudience" aria-live="polite"></strong><p id="wxHomeAudienceStamp"></p>
    </div>
   </header>
   <div class="wx-home-statcontent">
    <header><div><h2 id="wxHomeStatsTitle">近 30 天走势</h2><p id="wxHomeRange"></p></div>
     <div class="wx-home-date-tools"><label id="wxHomeDayControl" hidden>查看日期 <select id="wxHomeDay"></select></label><button type="button" id="wxHomeStats">详细统计</button></div>
    </header>
    <div id="wxHomeMetrics" hidden></div>
    <div id="wxHomeTrends" hidden><div id="wxHomeReadersTrend"></div><div id="wxHomeArticlesTrend"></div><div id="wxHomeFollowersTrend"></div></div>
    <p id="wxHomeStatsState" role="status"></p>
   </div>
  </section>
  <div id="wxHomeTodo" class="actions"></div>
 </div>
 <aside class="wx-home-article-column" aria-label="本号文章">
  <section class="wx-home-publications" aria-label="最近文章">
   <p id="wxHomeRecentState" role="status"></p>
   <div id="wxHomeCarousel" aria-label="最近文章轮播" hidden>
    <button type="button" id="wxHomeSlide">
     <span id="wxHomeSlideArt" aria-hidden="true"></span>
     <span class="wx-home-slide-copy"><span id="wxHomeSlideDate"></span><strong id="wxHomeSlideTitle"></strong></span>
    </button>
    <span id="wxHomeSlideHelp" class="wx-home-sr">左右方向键切换文章，P 键暂停或恢复自动轮播。</span>
    <span id="wxHomeSlideAnnouncement" class="wx-home-sr" role="status"></span>
   </div>
  </section>
  <section class="wx-home-popular" aria-label="文章预览">
   <button type="button" id="wxHomeReadPopular" hidden>读取本号逐篇阅读数据</button>
   <ol id="wxHomePopular"></ol>
   <button type="button" id="wxHomeMorePopular" aria-controls="wxHomePopular" aria-expanded="false" hidden></button>
   <p id="wxHomePopularState" role="status"></p>
   <details id="wxHomePopularDetails" hidden>
    <summary id="wxHomePopularCoverage"></summary>
    <p id="wxHomePopularDescription"></p>
   </details>
  </section>
 </aside>
 </div>
 <nav id="wxHomeOperations" aria-label="本号运营工具" hidden>'''+buttons+'''</nav>
</section>
'''

STYLE = '''
#wechatAccountHome{min-width:0;min-height:0;overflow:auto;overscroll-behavior:contain;
 inline-size:100%;box-sizing:border-box;margin-inline:0;padding:5px 7px 21px;
 margin-block-end:var(--wx-home-operation-clearance,0px);
 --wx-home-rule:color-mix(in srgb,var(--ink) 14%,transparent);
 --wx-home-hover:color-mix(in srgb,var(--accent) 9%,transparent);
 color:var(--ink)
}
#wechatAccountHome [hidden]{display:none!important}
#wechatAccountHome{container:wx-home-width / inline-size}
body.oa-management.oa-native.oa-wechat-view #wechatWorkspaceMain #wechatAccountHome{inline-size:100%;margin-inline:0}
@media(min-width:700px){
 body.oa-management.oa-native.oa-wechat-view .oa-shell:has(#wechatAccountHome:not([hidden]))>.oa-content{
  padding-inline:clamp(12px,1.2vw,22px) clamp(39px,3.2vw,50px)
 }
 body.oa-management.oa-native.oa-wechat-view #nativeWorkspace:has(#wechatAccountHome:not([hidden])){
  --wx-workspace-gap:clamp(10px,1vw,16px)
 }
}
#wechatAccountHome :is(h1,h2,h3,p,ol){margin:0}
#wechatAccountHome :is(p:empty,#wxHomeTodo:empty){display:none}
.wx-home-statcontent>header{
 display:flex;justify-content:space-between;align-items:center;gap:10px 20px
}
#wxHomeRange,#wxHomeStatsState,#wxHomeRecentState,#wxHomePopularState,#wxHomePopularDescription,.wx-home-metric small,#wxHomeAudienceStamp{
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
#wxHomeTodo button{font-size:12px;color:var(--muted)}
:is(#wxHomeOperations,#openAhoyAccountTools)[hidden]{display:none!important}
.oa-native :is(#wxHomeOperations,#openAhoyAccountTools){
 display:flex;flex-wrap:wrap;justify-content:center;gap:var(--wb-dock-gap,4px);box-sizing:border-box;
 inline-size:max-content;max-inline-size:calc(100vw - 20px);margin:10px auto 0
}
.oa-native .wb-dock>:is(#wxHomeOperations,#openAhoyAccountTools){
 position:absolute;inset:auto auto calc(100% + var(--wb-dock-gap) + 2px) var(--openahoy-account-tools-center,50%);transform:translateX(-50%);margin:0
}
.oa-native .wb-dock-wrap:has(#wbDockTip:not([hidden])) :is(#wxHomeOperations,#openAhoyAccountTools){inset-block-end:calc(100% + 36px)}
.oa-native :is(#wxHomeOperations,#openAhoyAccountTools) button{
 inline-size:auto;min-inline-size:44px;padding-inline:12px;white-space:normal;text-align:center
}
.oa-native :is(#wxHomeOperations,#openAhoyAccountTools) .oa-icon{display:block;inline-size:16px;block-size:16px;flex:0 0 16px}
.oa-native :is(#wxHomeOperations,#openAhoyAccountTools) button>span{translate:0 1px}
.oa-native :is(#wxHomeOperations,#openAhoyAccountTools) button:disabled{opacity:.55}
.oa-native #openAhoyAccountTools>div:not([hidden]){
 display:flex;flex-wrap:wrap;justify-content:center;gap:var(--wb-dock-gap)
}
.oa-native.oa-platform-view:has(#openAhoyAccountTools:not([hidden]),#wxHomeOperations:not([hidden])) .oa-content{
 padding-block-end:calc(var(--wb-dock) + var(--openahoy-account-toolbar-height,0px))
}
.oa-native.oa-wechat-view:has(#wechatAccountHome:not([hidden])) .oa-content{
 padding-block-end:var(--wb-dock)
}
@media(max-width:560px){
 .oa-native #wxHomeOperations{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}
 .oa-native :is(#wxHomeOperations,#openAhoyAccountTools) button{padding-inline:clamp(6px,2.7vw,12px)}
}
#wxHomeData{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,3fr);gap:clamp(13px,1.55cqw,26px);align-items:start}
.wx-home-data-column,.wx-home-article-column{display:grid;gap:17px;min-width:0;align-content:start}
.wx-home-article-column{gap:10px}
.wx-home-data-column{container:wx-home-data / inline-size}
.wx-home-publications,.wx-home-statband,.wx-home-popular{min-width:0}
#wxHomeRecentState:not(:empty){padding-block:8px 6px}
#wxHomeCarousel{position:relative;min-width:0;aspect-ratio:2.35;isolation:isolate}
.oa-native #wechatAccountHome #wxHomeCarousel{border-radius:16px}
.oa-native #wechatAccountHome #wxHomeSlide{
 position:absolute;inset:0;display:block;width:100%;height:100%;box-sizing:border-box;overflow:hidden;
 padding:0;border:0;border-radius:16px;color:white;touch-action:pan-y pinch-zoom;
 background:linear-gradient(135deg,#46635e 0%,#273e3d 48%,#1a2c34 100%)!important
}
#wxHomeSlideArt,#wxHomeSlideArt::after,#wxHomeSlideArt .wx-home-cover-frame{position:absolute;inset:0;border-radius:inherit}
#wxHomeSlideArt::after{content:"";background:linear-gradient(180deg,#0004 0%,transparent 35%,#0003 50%,#080e13eb 100%)}
#wxHomeSlideArt{border-radius:inherit}
#wxHomeSlideArt .wx-home-cover-frame{inline-size:100%;block-size:100%;aspect-ratio:auto;background:none}
#wxHomeSlideArt .wx-home-cover{object-position:center}
.wx-home-slide-copy{position:absolute;inset:auto 15px 12px;display:grid;gap:3px;z-index:1;text-shadow:0 1px 5px #000}
#wxHomeSlideDate{font-size:11px;line-height:1.2;color:#f1f4f2}
#wxHomeSlideTitle{font-size:clamp(16px,2.2cqw,28px);line-height:1.2;font-weight:710;overflow-wrap:anywhere;
 display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}
.oa-native #wechatAccountHome #wxHomeSlide:focus-visible{outline:2px solid white;outline-offset:-4px}
.wx-home-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
#wxHomePopular{padding:0;list-style:none;display:grid;gap:6px}
#wxHomePopularState:not(:empty){margin-block:1px 6px}
.oa-native #wechatAccountHome :is(#wxHomeReadPopular,#wxHomeMorePopular){font-size:13px;color:var(--accent)}
#wxHomeMorePopular{margin-block-start:3px}
#wxHomePopularDetails{margin-block-start:3px}
#wxHomePopularCoverage{color:var(--muted);font-size:11px;min-height:23px;line-height:23px;cursor:pointer}
#wxHomePopularCoverage:focus-visible{outline:2px solid var(--oa-focus);outline-offset:2px;border-radius:4px}
#wxHomePopularDescription{padding:4px 0 6px}
.wx-home-group{position:relative;isolation:isolate;min-width:0;border:0;border-radius:11px;overflow:hidden;
 background:color-mix(in srgb,var(--ink) 3.5%,var(--oh-surface,var(--surface)))}
.oa-native #wechatAccountHome .wx-home-hot-link{display:grid;width:100%;grid-template-columns:48px minmax(0,1fr);
 gap:9px;align-items:center;min-height:0;padding:6px 9px;line-height:1.24;border-radius:inherit}
.wx-home-hot-copy{display:grid;gap:3px;min-width:0}
.wx-home-hot-title,.wx-home-preview-summary{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;
 overflow:hidden;overflow-wrap:anywhere}
.wx-home-hot-title{font-size:14px;font-weight:690}
.wx-home-preview-summary{color:var(--muted);font-size:12px;line-height:1.35}
@container wx-home-width (min-width:640px) and (max-width:760px){
 .wx-home-preview-summary{-webkit-line-clamp:1}
}
.wx-home-hot-metrics{display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 9px;color:var(--muted);font-size:11px;
 font-variant-numeric:tabular-nums}
.wx-home-hot-metrics strong{color:var(--ink);font-weight:680}
.wx-home-cover-frame{position:relative;min-width:0;display:block;inline-size:100%;aspect-ratio:1;overflow:hidden;border-radius:7px;
 background:color-mix(in srgb,var(--ink) 8%,var(--oh-surface,var(--surface)))}
.wx-home-cover{inline-size:100%;block-size:100%;object-fit:cover;object-position:left center;display:block}
#wechatAccountHome :is(.wx-home-group,#wxHomeCarousel)>.jiu-card-motion-face{display:none}
@media (any-hover:hover) and (any-pointer:fine) and (prefers-reduced-motion:no-preference){
 #wechatAccountHome :is(.wx-home-group,#wxHomeCarousel){transition:transform 135ms ease-out}
 #wechatAccountHome :is(.wx-home-group,#wxHomeCarousel)[data-card-hover]{
  z-index:2;box-shadow:0 9px 23px -12px color-mix(in srgb,var(--ink) 55%,transparent),
   0 -6px 17px -11px color-mix(in srgb,var(--oh-highlight,white) 80%,transparent)
 }
 #wechatAccountHome :is(.wx-home-group,#wxHomeCarousel)[data-card-press-rest]{transform:none;transition:none}
}
.wx-home-statband{display:grid;gap:13px}
.wx-home-identity{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:13px;
 padding:13px 18px;border-radius:15px;background:color-mix(in srgb,var(--wb-active) 8%,var(--oh-surface,var(--surface)))}
#wxHomeName{font-size:clamp(25px,4.9cqw,42px);font-weight:740;line-height:1.12;overflow-wrap:anywhere}
.wx-home-statcontent{min-width:0}
.wx-home-follower{min-width:0;display:grid;gap:3px}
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

.wx-home-statband h2{font-size:18px;font-weight:680}
#wxHomeRange{margin-top:3px}
.wx-home-statcontent>header{flex-wrap:wrap}
.wx-home-date-tools,.wx-home-date-tools>label{display:flex;gap:7px;align-items:center;flex-wrap:wrap}
.wx-home-date-tools>label{font-size:12px;color:var(--muted)}
.wx-home-date-tools select{min-height:32px;max-width:100%;font-variant-numeric:tabular-nums}
#wxHomeMetrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:10px 0 5px}
.wx-home-metric{padding:0 9px 0 15px;display:grid;gap:2px;min-width:0;overflow-wrap:anywhere;
 border-inline-start:1px solid var(--wx-home-rule)
}
.wx-home-metric:first-child{border-inline-start:none;padding-inline-start:0}
.wx-home-metric strong{font-size:22px;line-height:1.18;font-weight:650;font-variant-numeric:tabular-nums}
.wx-home-metric strong[data-missing]{font-size:15px;line-height:26px;color:var(--muted)}
.wx-home-metric span{font-size:12px}
.wx-home-metric small:empty{display:none}
#wxHomeTrends{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
#wxHomeReadersTrend{grid-column:1/-1}
#wxHomeTrends .jtrend{padding:9px;gap:4px;border:0;border-radius:13px;align-content:start;
 background:color-mix(in srgb,var(--ink) 3.5%,var(--oh-surface,var(--surface)))}
#wxHomeTrends .jtrend-title{font-size:15px}
#wxHomeTrends .jtrend-heading{display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 7px}
#wxHomeTrends .jtrend-range{margin:0}
#wxHomeTrends .jtrend-stage{grid-template-columns:minmax(0,1fr);gap:3px}
#wxHomeTrends .jtrend-graph{height:clamp(82px,12vh,116px)}
#wxHomeReadersTrend .jtrend-graph{height:clamp(100px,15vh,145px)}
#wxHomeTrends .jtrend-graph>svg{position:absolute;inset:0;width:100%;height:100%}
#wxHomeReadersTrend .jtrend-panel:not([hidden]){
 display:flex;gap:1px 8px;flex-wrap:wrap;align-items:center;padding:0 3px;background:none
}
#wxHomeReadersTrend .jtrend-panel-caption{min-height:20px;gap:4px}
#wxHomeReadersTrend .jtrend-panel-caption>span{display:none}
#wxHomeReadersTrend .jtrend-panel .jtrend-values{display:flex;flex-wrap:wrap;gap:0 6px;height:auto;margin:0;overflow:visible}
#wxHomeReadersTrend .jtrend-panel .jtrend-values li{position:static}
#wxHomeReadersTrend .jtrend-leader{display:none}
#wxHomeTrends :is(#wxHomeArticlesTrend,#wxHomeFollowersTrend) .jtrend-panel{
 position:absolute;z-index:2;inset:27px 7px auto auto;max-inline-size:calc(100% - 15px);
 min-width:0;display:none;pointer-events:none;padding:3px 6px 4px;
 color:var(--trend-ink);background:var(--trend-base);box-shadow:0 3px 10px #0003;border-radius:7px
}
#wxHomeTrends :is(#wxHomeArticlesTrend,#wxHomeFollowersTrend) .jtrend-panel-caption{min-height:14px;padding-inline:3px}
#wxHomeTrends :is(#wxHomeArticlesTrend,#wxHomeFollowersTrend) .jtrend-panel :is(.jtrend-close,.jtrend-panel-caption>span){display:none}
#wxHomeTrends :is(#wxHomeArticlesTrend,#wxHomeFollowersTrend):is(:hover,:focus-within):has(.jtrend-crosshair[visibility=visible]) .jtrend-panel:not([hidden]),
#wechatAccountHome:has(#wxHomeDay:focus) #wxHomeTrends :is(#wxHomeArticlesTrend,#wxHomeFollowersTrend) .jtrend-panel:not([hidden]){display:block}
#wxHomeTrends :is(#wxHomeArticlesTrend,#wxHomeFollowersTrend) .jtrend-values{margin:0}
#wxHomeTrends .jtrend-daily-details{margin:4px 4px 1px;display:flex;flex-wrap:wrap;gap:4px 16px;font-size:11px}
#wxHomeTrends .jtrend-daily-details>div{display:flex;align-items:baseline;gap:4px}
#wxHomeTrends .jtrend-daily-details :is(dt,dd){margin:0}
#wxHomeTrends .jtrend-daily-details dt{color:var(--muted)}
#wxHomeTrends .jtrend-daily-details dd{font-weight:650;font-variant-numeric:tabular-nums}
#wechatAccountHome #wxHomeTrends :is(.jtrend-date,.jtrend-reading,.jtrend-close){min-height:0;padding:3px 4px}
#wechatAccountHome #wxHomeTrends .jtrend-date{color:transparent!important;overflow:hidden;padding:0}
#wechatAccountHome #wxHomeTrends .jtrend-date:focus-visible{outline:none;background:transparent!important}
#wxHomeTrends .jtrend-graph:has(.jtrend-date:focus-visible) .jtrend-crosshair{
 stroke:var(--trend-accent);stroke-width:2
}
#wxHomeStatsState:not(:empty){margin-block-start:7px}
@container wx-home-width (max-width:639px){#wxHomeData{grid-template-columns:minmax(0,1fr)}}
@container wx-home-data (max-width:359px){#wxHomeTrends{grid-template-columns:minmax(0,1fr)}}
@container wx-home-data (max-width:470px){
 #wxHomeMetrics{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:8px}
 .wx-home-metric:nth-child(odd){padding-inline-start:0;border-inline-start:none}
}
@media(max-height:870px){
 @container wx-home-width (min-width:640px){
  .wx-home-statband{gap:8px}
  .wx-home-identity{padding:9px 14px;gap:8px}
  #wxHomeName{font-size:clamp(24px,4cqw,36px)}
  #wxHomeAudience{font-size:clamp(30px,3.6vh,42px)}
  .wx-home-statcontent>header{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 8px}
  .wx-home-statcontent>header>div{min-width:0}
  #wxHomeDayControl{display:grid;gap:1px;line-height:1.1;margin:0}
  .oa-native #wechatAccountHome #wxHomeDay{margin:0;block-size:33px;min-height:33px}
  #wxHomeMetrics{margin-block:6px 3px}
  #wxHomeTrends .jtrend{padding:6px 7px;gap:2px}
  #wxHomeTrends .jtrend-graph{height:clamp(64px,11vh,92px)}
  #wxHomeReadersTrend .jtrend-graph{height:clamp(73px,14vh,106px)}
  #wxHomeReadersTrend .jtrend-panel-caption{min-height:17px}
  #wechatAccountHome #wxHomeTrends :is(.jtrend-reading,.jtrend-close){padding-block:1px}
  #wxHomeTrends .jtrend-daily-details{margin:2px 4px 0;gap:2px 10px}
 }
}
@media(max-height:680px){
 @container wx-home-width (min-width:640px){
  .wx-home-statband{gap:5px}
  .wx-home-identity{padding-block:5px}
  .wx-home-follower{gap:1px}
  .wx-home-follower>p:first-child{line-height:1.15}
  #wxHomeAudienceStamp,#wxHomeRange{font-size:11px;line-height:1.23}
  #wxHomeStatsTitle{font-size:16px;line-height:1.2}
  .oa-native #wechatAccountHome #wxHomeDay{block-size:31px;min-height:31px}
  .wx-home-metric strong{font-size:20px;line-height:1.12}
  .wx-home-metric strong[data-missing]{line-height:1.23}
  .wx-home-metric small{line-height:1.2}
 }
 @container wx-home-data (min-width:390px){
  #wxHomeTrends{gap:6px}
  #wxHomeTrends .jtrend{padding:4px 6px}
  #wxHomeTrends .jtrend-title{font-size:14px}
  #wxHomeTrends .jtrend-graph{height:clamp(57px,10vh,70px)}
  #wxHomeReadersTrend .jtrend-graph{height:clamp(63px,11vh,79px)}
  #wxHomeMetrics{grid-template-columns:repeat(4,minmax(0,1fr));row-gap:0}
  .wx-home-metric{padding-inline:6px}
  .wx-home-metric:nth-child(odd):not(:first-child){border-inline-start:1px solid var(--wx-home-rule)}
  .wx-home-metric:first-child{padding-inline-start:0}
 }
}
@media(max-width:720px){
 #wechatAccountHome{padding:4px 3px 18px}
 #wxHomeData{gap:16px}
 .wx-home-identity{padding:11px 13px;align-items:end}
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
function wechatHomeArticleKey(value,index){
 if(!wechatPublishedURL(value))return null;
 const url=new URL(value);
 if(url.pathname!=='/s')return url.pathname;
 const fields=['__biz','mid','idx','sn'],parts=fields.map(key=>url.searchParams.getAll(key));
 if(parts.some(values=>values.length!==1))return null;
 const [biz,mid,idx,sn]=parts.map(([part])=>part);
 if(!/^[A-Za-z0-9+/_-]{1,254}={0,2}$/.test(biz)||!/^[1-9]\d*$/.test(mid)||
    idx!==String(index+1)||!/^[\da-f]{32}$/i.test(sn))return null;
 return JSON.stringify([biz,mid,idx,sn.toLowerCase()]);
}
function wechatStatisticsFailure(value){
 const state=value?.state||value?.code||value?.error;
 if(state==='WECHAT_REJECTED'&&[48001,50001].includes(value?.error_code))return 'WORKSPACE_ACCESS_DENIED';
 if(state==='WECHAT_REJECTED'&&value?.error_code===45009)return 'RATE_LIMITED';
 return ['WORKSPACE_ACCESS_DENIED','WORKSPACE_AUTH_REQUIRED','READ_UNAVAILABLE','RATE_LIMITED','GRANT_CHANGED',
  'DELAYED','DATE_UNAVAILABLE','INVALID_DATE_RANGE','NOT_COVERED','UPSTREAM_FAILED','WECHAT_REJECTED',
  'WECHAT_AUTHORIZED_DRAFTS_NOT_GRANTED'].includes(state)
  ?state:'WECHAT_READ_UNAVAILABLE';
}
function wechatStatisticsMessage(reason){
 return ({WORKSPACE_ACCESS_DENIED:'本号缺少此项统计权限。',WORKSPACE_AUTH_REQUIRED:'扫码授权需重新核实。',
   WECHAT_AUTHORIZED_DRAFTS_NOT_GRANTED:'本号缺少此项统计权限。',
   READ_UNAVAILABLE:'此连接的受管站统计入口不可用。',RATE_LIMITED:'微信读取受限，请稍后刷新。',
   GRANT_CHANGED:'账号授权已变化，请刷新后查看。',DELAYED:'微信统计尚未就绪。',
   DATE_UNAVAILABLE:'微信尚无这段日期的统计。',INVALID_DATE_RANGE:'此连接暂不支持这段统计日期。',
   NOT_COVERED:'这段日期没有可用统计。',WECHAT_REJECTED:'微信拒绝了此项统计读取。'
 })[reason]||'统计暂时无法读取。';
}
function OAWechatAccountHome(tool,readAnalytics,readAudience,go,openPublished,bindContext,displayName,openLink,readPanel){
 const get=id=>document.getElementById(id),ui=OAUI,make=tag=>document.createElement(tag);
 const section=get('wechatAccountHome'),stats=get('wxHomeMetrics');
 const operations=get('wxHomeOperations'),otherOperations=get('openAhoyAccountTools'),dock=document.querySelector('.wb-dock');
 const dockWrap=dock?.closest('.wb-dock-wrap'),dockTip=get('wbDockTip'),dockTrack=get('wbDockEntries');
 const openAhoy=dock?.querySelector('.wb-openahoy-entry');

 function reserveOperationSpace(){
   if(!dockWrap)return;
   const visible=operations.hidden?otherOperations:operations;
   if(visible.hidden)return;
   const dockBounds=dock.getBoundingClientRect(),group=openAhoy.getBoundingClientRect(),track=dockTrack.getBoundingClientRect();
   const visibleLeft=Math.max(track.left,group.left),visibleRight=Math.min(track.right,group.right);
   const center=visibleRight>visibleLeft?(visibleLeft+visibleRight)/2:(track.left+track.right)/2;
   const half=visible.getBoundingClientRect().width/2;
   const edgePadding=half+10;
   const centerClamped=Math.max(edgePadding,Math.min(document.documentElement.clientWidth-edgePadding,center));
   dock.style.setProperty('--openahoy-account-tools-center',Math.round(centerClamped-dockBounds.left)+'px');
   document.body.style.setProperty('--openahoy-account-toolbar-height',Math.ceil(visible.getBoundingClientRect().height+8)+'px');
   if(section.hidden||operations.hidden)return;
   const footer=section.parentElement.getBoundingClientRect().bottom;
   const edge=operations.getBoundingClientRect().top;
   const clearance=Math.max(0,Math.ceil(footer-edge+7))+'px';
   if(section.style.getPropertyValue('--wx-home-operation-clearance')!==clearance)
     section.style.setProperty('--wx-home-operation-clearance',clearance);
 }
 if(dockWrap){
   dock.prepend(operations);
   const watchOperations=new ResizeObserver(reserveOperationSpace);
   for(const element of [operations,otherOperations,dock,openAhoy])watchOperations.observe(element);
   dockTrack.addEventListener('scroll',reserveOperationSpace,{passive:true});
   if(dockTip)new MutationObserver(reserveOperationSpace).observe(dockTip,{attributes:true,attributeFilter:['hidden']});
 }
 const carousel=get('wxHomeCarousel'),slide=get('wxHomeSlide'),reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');
 let slides=[],slideIndex=0,rotation=0,mouseOnCarousel=false,carouselVisible=false,playbackPaused=false;
 let touchStart=null,suppressTouchClick=false;
 const plots=get('wxHomeTrends');
 const trends=['wxHomeReadersTrend','wxHomeArticlesTrend','wxHomeFollowersTrend'].map(id=>JiuseraTrend(get(id),key=>ui.format(key)));
 let current=null,identity=null,epoch=0,audienceEpoch=0,audienceTimer=0,refreshOnEntry=false;
 const received=(id,text,...args)=>ui.set(get(id),text,...args);
 function articleCover(entry,landscape=false){
   const source=wechatHomeCoverURL(entry.cover_url)||wechatHomeCoverURL(entry.thumb_url);
   const frame=make('span');frame.className='wx-home-cover-frame';frame.setAttribute('aria-hidden','true');
   if(!source)return frame;
   const thumbnail=!landscape&&wechatHomeCoverURL(entry.thumb_url);
   let candidate=thumbnail||source;
   const image=make('img');
   image.className='wx-home-cover';image.alt='';image.referrerPolicy='no-referrer';
   image.addEventListener('error',()=>{
     if(candidate===source){image.remove();return;}
     candidate=source;image.src=source;
   });
   image.addEventListener('load',()=>{
     if(landscape||image.naturalWidth===image.naturalHeight)return;
     if(candidate!==source){candidate=source;image.src=source;return;}
     const crops=entry.cover_info?.crop_percent_list;
     const crop=Array.isArray(crops)&&crops.find(item=>item?.ratio==='1_1');
     if(!crop)return;
     const [left,top,right,bottom]=['x1','y1','x2','y2'].map(key=>Number(crop[key]??NaN));
     const {naturalWidth:width,naturalHeight:height}=image;
     const side=(right-left)*width;
     if(left>=0&&top>=0&&right<=1&&bottom<=1&&side>0&&Math.abs(side-(bottom-top)*height)<=1){
       Object.assign(image.style,{position:'absolute',width:100*width/side+'%',height:'auto',
         left:-100*left*width/side+'%',top:-100*top*height/side+'%'});
     }
   });
   image.src=candidate;frame.append(image);
   return frame;
 }
 function scheduleSlide(){
   clearTimeout(rotation);
   if(section.hidden||document.hidden||!carouselVisible||slides.length<2||reducedMotion.matches||
      playbackPaused||mouseOnCarousel||carousel.contains(document.activeElement))return;
   rotation=setTimeout(()=>showSlide(slideIndex+1),9000);
 }
 function updateSlideHelp(){
   if(slides.length>1)slide.setAttribute('aria-describedby','wxHomeSlideHelp');
   else slide.removeAttribute('aria-describedby');
   received('wxHomeSlideHelp',reducedMotion.matches?'左右方向键切换文章。':'左右方向键切换文章，P 键暂停或恢复自动轮播。');
   scheduleSlide();
 }
 function showSlide(index,manual=false){
   if(!slides.length)return;
   slideIndex=(index+slides.length)%slides.length;
   const {entry,stamp,publishedAt}=slides[slideIndex];
   get('wxHomeSlideArt').replaceChildren(articleCover(entry,true));
   ui.raw(get('wxHomeSlideTitle'),entry.title);
   received('wxHomeSlideDate',stamp?(publishedAt?'发表于 {0}':'组更新于 {0}'):'',date(stamp));
   if(manual)received('wxHomeSlideAnnouncement','第 {0} 篇，共 {1} 篇，{2}',slideIndex+1,slides.length,entry.title);
   scheduleSlide();
 }
 slide.onclick=event=>{
   if(suppressTouchClick&&event.detail){suppressTouchClick=false;return;}
   slides[slideIndex]?.open();
 };
 carousel.onkeydown=event=>{
   if(slides.length<2||event.altKey||event.ctrlKey||event.metaKey)return;
   if(['ArrowLeft','ArrowRight'].includes(event.key)){
     event.preventDefault();showSlide(slideIndex+(event.key==='ArrowLeft'?-1:1),true);
   }else if(event.key.toLowerCase()==='p'&&!event.repeat&&!reducedMotion.matches){
     event.preventDefault();playbackPaused=!playbackPaused;
     received('wxHomeSlideAnnouncement',playbackPaused?'已暂停轮播':'已恢复自动轮播');scheduleSlide();
   }
 };
 slide.addEventListener('pointerdown',event=>{
   suppressTouchClick=false;
   if(event.pointerType==='touch'&&event.isPrimary)touchStart={id:event.pointerId,x:event.clientX,y:event.clientY};
 });
 slide.addEventListener('pointerup',event=>{
   if(touchStart?.id!==event.pointerId)return;
   const dx=event.clientX-touchStart.x,dy=event.clientY-touchStart.y;
   touchStart=null;
   if(slides.length>1&&Math.abs(dx)>=32&&Math.abs(dx)>1.3*Math.abs(dy)){
     suppressTouchClick=true;showSlide(slideIndex+(dx<0?1:-1),true);
   }
 });
 slide.addEventListener('pointercancel',()=>{touchStart=null;});
 carousel.onpointerenter=event=>{if(event.pointerType==='mouse'){mouseOnCarousel=true;scheduleSlide();}};
 carousel.onpointerleave=()=>{mouseOnCarousel=false;scheduleSlide();};
 carousel.addEventListener('focusin',scheduleSlide);
 carousel.addEventListener('focusout',()=>queueMicrotask(scheduleSlide));
 reducedMotion.addEventListener('change',updateSlideHelp);
 new IntersectionObserver(([item])=>{
   carouselVisible=item.intersectionRatio>=.5;
   scheduleSlide();
 },{root:section,threshold:[0,.5]}).observe(carousel);
 bindContext?.(carousel,slide,()=>{
   const item=slides[slideIndex];
   return item?[{label:ui.format(item.url?'打开微信原文':'查看文章'),run:item.open}]:[];
 });
 const on=(id,page)=>get(id).onclick=()=>go(page);
 on('wxHomeProfile','profile');on('wxHomeStats','monitor');on('wxHomeArticles','articles');
 on('wxHomeReaders','readers');on('wxHomeComments','comments');on('wxHomeSettings','settings');
 const tuple=row=>JSON.stringify([row.connection_id,row.account_id,row.binding_revision,
   row.component_grant?.generation,row.component_grant?.state,row.component_grant?.permissions,row.state,direct(row)]);
 const managedSnapshots=new Map();
 const direct=row=>row.binding_provider!=='WECHAT_THIRD_PARTY';
 const number=value=>new Intl.NumberFormat(document.documentElement.lang).format(value);
 const date=value=>Number.isFinite(value)&&value>0?new Intl.DateTimeFormat(document.documentElement.lang,
   {dateStyle:'short',timeStyle:'short',timeZone:'Asia/Shanghai'}).format(value*1000):'';
 const HOME_DAYS=30,DAY_MS=86400000;
 const chooser=get('wxHomeDay');
 const hotButton=get('wxHomeReadPopular'),hotList=get('wxHomePopular'),moreHot=get('wxHomeMorePopular');
 const hotDetails=get('wxHomePopularDetails');
 const aside=hotList.closest('aside'),dataColumn=section.querySelector('.wx-home-data-column');
 let hotExpanded=false,hotFitFrame=0;
 function fitPopular(){
   cancelAnimationFrame(hotFitFrame);
   hotFitFrame=requestAnimationFrame(()=>{
     if(section.hidden||!hotList.childElementCount)return;
     const rows=[...hotList.children];
     const bounds=section.getBoundingClientRect(),dock=document.querySelector('.wb-dock')?.getBoundingClientRect();
     const deckTop=aside.getBoundingClientRect().top,stacked=deckTop>dataColumn.getBoundingClientRect().top+3;
     const limit=Math.min(bounds.top+section.clientHeight,dock?.height?dock.top:Infinity)-3;
     rows.forEach(row=>{row.hidden=false;});
     moreHot.hidden=true;
     let fitted=rows.length;
     if(!stacked){
       const bottom=row=>row.getBoundingClientRect().bottom+section.scrollTop;
       const last=bottom(rows.at(-1));
       const footer=Math.max(last,...[get('wxHomePopularState'),get('wxHomePopularCoverage')]
         .filter(item=>item.offsetHeight>0).map(bottom));
       if(footer>limit){
         moreHot.hidden=false;
         const room=limit-(footer-last)-moreHot.offsetHeight;
         fitted=rows.filter(row=>bottom(row)<=room).length;
       }
     }
     if(!hotExpanded)rows.slice(fitted).forEach(row=>{row.hidden=true;});
     moreHot.hidden=fitted===rows.length;
     moreHot.setAttribute('aria-expanded',String(hotExpanded&&!moreHot.hidden));
     if(!moreHot.hidden)received('wxHomeMorePopular',hotExpanded?'收起文章':'查看其余 {0} 篇',rows.length-fitted);
   });
 }
 moreHot.onclick=()=>{
   const next=hotList.querySelector('li[hidden] button');
   hotExpanded=!hotExpanded;fitPopular();
   if(hotExpanded)requestAnimationFrame(()=>next?.focus());
   else requestAnimationFrame(()=>moreHot.focus());
 };
 new ResizeObserver(fitPopular).observe(section);
 chooser.onchange=()=>trends.forEach(trend=>trend.selectDate(chooser.value));
 const contentFields=['send_page_count','read_user','share_user'];
 const isCount=value=>Number.isSafeInteger(value)&&value>=0;
 const iso=stamp=>new Date(stamp).toISOString().slice(0,10);
 function completeDates(now=Date.now()){
   const beijingToday=Math.floor((now+8*3600000)/DAY_MS)*DAY_MS;
   return Array.from({length:HOME_DAYS},(_,i)=>iso(beijingToday-(HOME_DAYS-i)*DAY_MS));
 }
 function rangeFor(dates){return {begin_date:dates[0],end_date:dates.at(-1)};}
 function matchesRange(candidate,expected){
   return candidate?.begin_date===expected.begin_date&&candidate?.end_date===expected.end_date;
 }
 function readWindows(dates){
   const windows=[];
   for(let end=dates.length;end>0;){
     const length=Math.min(7,Math.floor(end/2)),middle=end-length;
     const current=dates.slice(middle,end),previous=dates.slice(middle-length,middle);
     windows.push({current,previous});end=middle-length;
   }
   return windows;
 }
 function reset(){
   stats.replaceChildren();stats.hidden=true;plots.hidden=true;get('wxHomeDayControl').hidden=true;
   trends.forEach(trend=>trend.selectDate(null));
   get('wxHomeTodo').replaceChildren();
   clearTimeout(rotation);slides=[];slideIndex=0;carousel.hidden=true;touchStart=null;suppressTouchClick=false;
   get('wxHomeSlideArt').replaceChildren();received('wxHomeSlideAnnouncement','');
   hotList.replaceChildren();
   hotExpanded=false;moreHot.hidden=true;moreHot.setAttribute('aria-expanded','false');
   Object.assign(hotDetails,{open:false,hidden:true});
   Object.assign(hotButton,{onclick:null,hidden:true,disabled:false});
   received('wxHomePopularState','');
   received('wxHomeRange','');received('wxHomeStatsState','');received('wxHomeRecentState','');
 }
 function verifiedRows(dates,source,fields,grouped=false){
   const rows=new Map(),rejected=new Set(),days=new Set(dates);
   for(const item of source){
     if(!days.has(item?.date)||grouped&&!isCount(item.source))continue;
     const values=Object.fromEntries(fields.map(key=>[key,isCount(item[key])?item[key]:null]));
     if(!rows.has(item.date))rows.set(item.date,new Map());
     const day=rows.get(item.date),key=grouped?item.source:0;
     const previous=day.get(key);
     if(previous&&fields.some(field=>previous[field]!==values[field]))rejected.add(item.date);
     else day.set(key,values);
   }
   return dates.map(date=>{
     const sources=rejected.has(date)?[]:[...rows.get(date)?.values()||[]];
     const row={date};
     for(const field of fields){
       if(sources.length&&sources.every(value=>value[field]!==null)){
         const amount=sources.reduce((total,value)=>total+value[field],0);
         if(isCount(amount))row[field]=amount;
       }
     }
     return row;
   });
 }
 function showTrends(dates,daily,cumulative,followers){
   const series=(id,label,items=daily)=>({id,label:ui.format(label),platform:'wechat_official_account',
     values:items.map(item=>item[id]??null)});
   const models=[
     ['阅读与分享','单位：人',[series('read_user','日阅读人数'),series('share_user','日分享人数')]],
     ['发表篇数','单位：篇',[series('send_page_count','当日发表')]],
     ['累计粉丝','单位：人',[series('cumulative_users','当日累计粉丝',cumulative)]]
   ];
   const selected=chooser.value;
   chooser.replaceChildren(...dates.map(date=>{
     const option=make('option');option.value=date;option.textContent=date;return option;
   }));
   chooser.value=dates.includes(selected)?selected:dates.at(-1);get('wxHomeDayControl').hidden=false;plots.hidden=false;
   trends.forEach((trend,index)=>{
     const [title,unit,account]=models[index];
     const dailyDetails=index===2?[
       series('new_users','新增关注',followers),series('cancelled_users','取消关注',followers)
     ]:[];
     trend.update({dates,account,title:ui.format(title),unit:ui.format(unit),dailyDetails});
     trend.selectDate(chooser.value);
   });
 }
 function metric(title,values){
   const box=make('div'),value=make('strong'),caption=make('span'),coverage=make('small');
   const observed=values.filter(Number.isSafeInteger);
   const sum=observed.reduce((total,point)=>total+point,0);
   box.className='wx-home-metric';ui.set(caption,title);
   if(observed.length===HOME_DAYS&&Number.isSafeInteger(sum))value.textContent=number(sum);
   else{ui.set(value,'未报告');value.dataset.missing='';ui.set(coverage,'已回报 {0}/{1} 天',observed.length,HOME_DAYS);}
   box.append(value,caption,coverage);stats.append(box);
 }
 function renderStatistics(dates,{daily,cumulative,followers,stamp,notes,samples}){
   if(samples){
     const window=ui.format('北京时间 {0}',[dates[0]+' – '+dates.at(-1)]);
     const labels=samples.filter(([,time])=>time).map(([label,time])=>ui.format(label,[date(time)]));
     ui.raw(get('wxHomeRange'),[window,...labels].join(' · '));
   }else received('wxHomeRange',stamp?'北京时间 {0} · 查询于 {1}':'北京时间 {0}',
     dates[0]+' – '+dates.at(-1),date(stamp));
   stats.replaceChildren();
   for(const [index,label] of ['发表篇数','日阅读人数合计','日分享人数合计'].entries())
     metric(label,daily.map(item=>item[contentFields[index]]));
   metric('净增关注',followers.map(item=>isCount(item.new_users)&&isCount(item.cancelled_users)?item.new_users-item.cancelled_users:null));
   stats.hidden=false;
   const observed=cumulative.filter(item=>isCount(item.cumulative_users)).length;
   if(observed<HOME_DAYS&&(!samples||samples[1][1]))notes.add(ui.format('累计粉丝已回报 {0}/{1} 天。',[observed,HOME_DAYS]));
   received('wxHomeStatsState',Array.from(notes).join(' '));
   showTrends(dates,daily,cumulative,followers);
 }
 function addStatus(notes,feed){
   const state=feed?.state;
   if(state==='UPSTREAM_FAILED'&&feed.errcode===45009)notes.add(ui.format('微信读取受限，请稍后刷新。'));
   else if(state==='UNAUTHORIZED')notes.add(ui.format('部分统计接口权限不足。'));
   else if(state==='DELAYED')notes.add(ui.format('部分日统计尚未就绪，微信建议次日 08:00 后查看。'));
   else if(state==='UPSTREAM_FAILED')notes.add(ui.format('部分统计暂时无法读取。'));
 }
 async function managedStatistics(row,isCurrent,dates,refresh){
   const grant=row.component_grant;
   if(grant?.state!=='ACTIVE'){
     manageAudience({reason:'WORKSPACE_ACCESS_DENIED'});received('wxHomeStatsState','部分统计接口权限不足。');return;
   }
   const key=JSON.stringify([tuple(row),dates[0],dates.at(-1)]);
   let {content,fan}=managedSnapshots.get(key)||{};
   const now=Date.now();
   const revisit=part=>!refresh&&now-(part?.checkedAt||0)<60000;
   let readingContent=!revisit(content),readingFan=!revisit(fan),grantChanged=false;
   const notices=new Set(),empty=dates.map(date=>({date}));
   function paint(){
     const notes=new Set([...(fan?.notes||[]),...notices]);
     if(readingContent)notes.add(ui.format('正在读取内容统计…'));
     if(readingFan)notes.add(ui.format('正在读取粉丝统计…'));
     if(!content&&!fan){received('wxHomeStatsState',Array.from(notes).join(' '));return;}
     const samples=[['内容采样于 {0}',content?.stamp],['粉丝采样于 {0}',fan?.stamp]];
     renderStatistics(dates,{daily:content?.daily||empty,cumulative:fan?.cumulative||empty,
       followers:fan?.followers||empty,notes,samples});
   }
   function save(){
     managedSnapshots.delete(key);
     managedSnapshots.set(key,{content,fan});
     if(managedSnapshots.size>12)managedSnapshots.delete(managedSnapshots.keys().next().value);
   }
   function revoke(){
     grantChanged=true;managedSnapshots.delete(key);
     stats.replaceChildren();stats.hidden=plots.hidden=get('wxHomeDayControl').hidden=true;
     get('wxHomeTodo').replaceChildren();
     const counter=get('wxHomeAudience');delete counter.dataset.observed;
     manageAudience({reason:'GRANT_CHANGED'});
     received('wxHomeRange','北京时间 {0}',dates[0]+' – '+dates.at(-1));
     received('wxHomeStatsState',wechatStatisticsMessage('GRANT_CHANGED'));
   }
   if(fan?.audience)manageAudience(fan.audience);
   paint();
   const observe=async(action,requested)=>{
     try{
       const reply=await readPanel(true,action,{connection_id:row.connection_id,...requested},isCurrent);
       const value=reply?.structuredContent;
       if(!reply?.isError&&value?.state==='OBSERVED'&&value.connection_id===row.connection_id&&
          value.grant_generation===grant.generation)return value;
       if(value?.state==='OBSERVED'||['GRANT_CHANGED','WORKSPACE_AUTH_REQUIRED'].includes(value?.state))
         return {state:'GRANT_CHANGED'};
       return {state:wechatStatisticsFailure(value)};
     }catch(_){return {state:'WECHAT_READ_UNAVAILABLE'};}
   };
   async function readContent(){
     if(!readingContent)return content.daily;
     const result=grant.permissions?.includes(7)?await observe('article_account_summary',rangeFor(dates)):{state:'WORKSPACE_ACCESS_DENIED'};
     if(!isCurrent()||grantChanged)return;
     if(result.state==='GRANT_CHANGED'){revoke();return;}
     readingContent=false;
     if(result.state==='WORKSPACE_ACCESS_DENIED'){content=null;save();}
     const valid=result.state==='OBSERVED'&&Array.isArray(result.items)&&
       result.items.every(item=>item.date>=dates[0]&&item.date<=dates.at(-1));
     if(!valid)notices.add(ui.format(result.state==='OBSERVED'?'微信回报的日期区间不一致。':wechatStatisticsMessage(result.state)));
     else if(result.delayed===true)addStatus(notices,{state:'DELAYED'});
     else{
       content={checkedAt:Date.now(),daily:verifiedRows(dates,result.items,contentFields),stamp:isCount(result.fetched_at)?result.fetched_at:0};
       save();
     }
     paint();
     return content?.daily;
   }
   async function readFans(){
     if(!readingFan)return;
     const notes=new Set(),rows={readers:[],cumulative_followers:[]};
     let stamp=0,audienceAt=-1,shownTodo=false,hasCoverage=false,audience=fan?.audience,checkComplete=true,routeUnavailable=false;
     for(const windows of readWindows(dates)){
       const result=await observe('overview',rangeFor(windows.current));
       if(!isCurrent()||grantChanged)return;
       if(result.state==='GRANT_CHANGED'){revoke();return;}
       if(result.state!=='OBSERVED'){
         notes.add(ui.format(wechatStatisticsMessage(result.state)));checkComplete=false;
         routeUnavailable=result.state==='READ_UNAVAILABLE';
         if(result.state==='WORKSPACE_ACCESS_DENIED'){
           fan=audience=null;get('wxHomeAudience').removeAttribute('data-observed');
           manageAudience({reason:result.state});save();
           readingFan=false;notices.add(ui.format(wechatStatisticsMessage(result.state)));paint();return;
         }
         if(routeUnavailable)break;
         continue;
       }
       if(!shownTodo){
         const pendingButtons=[];
         for(const [key,view,label] of [['ordinary','publish','普通发表待查'],['broadcast','publish','群发待查'],
           ['media','media','素材待查'],['draft_create','articles','新草稿待查'],['draft_update','articles','草稿保存待查']]){
           const entry=result.todo?.[key],pending=entry?.pending??((entry?.acknowledged||0)+(entry?.result_unknown||0));
           if(pending>0){
             const button=make('button');button.type='button';ui.set(button,'{0} · {1}',ui.message(label),pending);
             button.onclick=()=>{if(isCurrent())go(view);};pendingButtons.push(button);
           }
         }
         get('wxHomeTodo').replaceChildren(...pendingButtons);shownTodo=true;
       }
       const sample=result.followers_total;
       const fetchedAt=isCount(sample?.fetched_at)?sample.fetched_at:0;
       if(sample?.state==='OBSERVED'&&isCount(sample.total)&&fetchedAt>audienceAt){
         if(!audience?.asOf||fetchedAt*1000>=audience.asOf){
           audience={total:sample.total,asOf:fetchedAt?fetchedAt*1000:null};manageAudience(audience);
         }
         audienceAt=fetchedAt;
       }
       for(const [key,window] of Object.entries(windows)){
         const report=result.comparison?.[key];
         if(!matchesRange(report?.requested,rangeFor(window))){checkComplete=false;notes.add(ui.format('微信回报的日期区间不一致。'));continue;}
         for(const type of Object.keys(rows)){
           const feed=report[type];addStatus(notes,feed);
           if(feed?.state!=='OBSERVED')checkComplete=false;
           if(!['OBSERVED','PARTIAL'].includes(feed?.state)||!Array.isArray(feed.items)||!Array.isArray(feed.days))continue;
           hasCoverage=true;
           const confirmed=new Set(feed.days.filter(day=>day.state==='OBSERVED'&&window.includes(day.requested_date)).map(day=>day.requested_date));
           rows[type].push(...feed.items.filter(item=>confirmed.has(item.date)));
           if(isCount(feed.fetched_at))stamp=Math.max(stamp,feed.fetched_at);
         }
       }
     }
     if(audienceAt<0&&!routeUnavailable){
       try{
         const value=await readAudience(row,false);
         if(!isCurrent()||grantChanged)return;
         if(isCount(value?.total)&&(!audience?.asOf||value.asOf>=audience.asOf))audience=value;
         manageAudience(value?.total===undefined&&audience?{...audience,stale:true,reason:value?.reason}:audience||value);
       }catch(_){}
       if(!isCurrent()||grantChanged)return;
     }
     readingFan=false;
     if(hasCoverage){
       fan={checkedAt:checkComplete?Date.now():0,cumulative:verifiedRows(dates,rows.cumulative_followers,['cumulative_users']),
         followers:verifiedRows(dates,rows.readers,['new_users','cancelled_users'],true),stamp,notes,audience};
       save();
     }else{
       for(const note of notes)notices.add(note);
       if(audience){fan={...fan,audience};save();}
     }
     paint();
   }
   const [daily]=await Promise.all([readContent(),readFans()]);
   return daily;
 }
 async function statistics(row,isCurrent,refresh){
   const dates=completeDates();
   get('wxHomeStats').hidden=!direct(row);
   received('wxHomeRange','北京时间 {0}',dates[0]+' – '+dates.at(-1));
   received('wxHomeStatsState','正在读取本号统计…');
   if(!direct(row))return managedStatistics(row,isCurrent,dates,refresh);
   try{
     const result=await readAnalytics({connection_id:row.connection_id,days:HOME_DAYS,refresh,summary_only:true,
       ...(row.binding_revision?{binding_revision:row.binding_revision}:{})},isCurrent);
     if(!isCurrent())return;
     if(result?.connection_id!==row.connection_id||row.binding_revision&&result.binding_revision!==row.binding_revision||
        result.days!==HOME_DAYS||result.start!==dates[0]||result.end!==dates.at(-1)||
        !Array.isArray(result.timeline)||result.timeline.length!==HOME_DAYS||
        result.timeline.some((item,index)=>item.date!==dates[index]))throw Error('unavailable');
     const days=result.timeline;
     const flags=Object.values(result.status||{}).flatMap(value=>value.states||[]),notes=new Set();
     if(flags.includes('PERMISSION'))addStatus(notes,{state:'UNAUTHORIZED'});
     if(flags.includes('DELAYED'))addStatus(notes,{state:'DELAYED'});
     if(flags.includes('TIMEOUT')||flags.includes('UNAVAILABLE'))addStatus(notes,{state:'UPSTREAM_FAILED'});
     renderStatistics(dates,{daily:verifiedRows(dates,days,contentFields),
       cumulative:verifiedRows(dates,days.map(item=>({date:item.date,cumulative_users:item.cumulate_user})),['cumulative_users']),
       followers:verifiedRows(dates,days.map(item=>({date:item.date,new_users:item.new_user,cancelled_users:item.cancel_user})),['new_users','cancelled_users']),
       stamp:result.read_at,notes});
   }catch(_){if(isCurrent())received('wxHomeStatsState','统计暂时无法读取。');}
 }
 async function releases(row,isCurrent){
   const scope=tuple(row);
   const articleStillVisible=()=>identity===scope&&!section.hidden;
   const grant=row.component_grant;
   const managed=grant?.state==='ACTIVE'&&grant.permissions?.includes(7);
   if(!managed&&!direct(row)){received('wxHomeRecentState','本号未获得已发表读取权限。');return;}
   received('wxHomeRecentState','正在读取近期发表…');
   try{
     const request={connection_id:row.connection_id,offset:0};
     const reply=await readPanel(managed,'list_published',{...request,...(managed?{}:{count:5})},isCurrent);
     if(!isCurrent())return;
     const value=reply?.structuredContent;
     if(managed&&(value?.state==='GRANT_CHANGED'||value?.state==='WORKSPACE_AUTH_REQUIRED'||
         value?.state==='WORKSPACE_ACCESS_DENIED'||[401,403].includes(value?.http_status)||
         value?.state==='OBSERVED'&&(value.connection_id!==row.connection_id||value.grant_generation!==grant.generation))){
       slides=[];carousel.hidden=true;clearTimeout(rotation);
       hotList.replaceChildren();hotDetails.hidden=hotButton.hidden=true;moreHot.hidden=true;
       received('wxHomePopularState','');received('wxHomeSlideAnnouncement','');
       received('wxHomeRecentState','本号未获得已发表读取权限。');return;
     }
     if(reply?.isError||!Array.isArray(value?.items)||value.error_code!==undefined||
       managed&&(value.state!=='OBSERVED'||value.connection_id!==row.connection_id||value.grant_generation!==grant.generation))throw Error('load');
     const items=value.items.filter(group=>wechatPublishedArticleId(group.article_id));
     // Preserve platform group order, then the article's original position inside each group.
     const articles=items.flatMap(group=>{
       const entries=managed?group.articles:group.content?.news_item;
       return (Array.isArray(entries)?entries:[]).flatMap((entry,index)=>{
         if(typeof entry?.title!=='string'||!entry.title.trim()||entry.deleted||entry.is_deleted)return [];
         const url=wechatPublishedURL(entry.url);
         const detail=()=>{if(articleStillVisible())openPublished(group.article_id,index,managed);};
         const open=()=>{if(articleStillVisible()){if(url)void openLink(url).catch(detail);else detail();}};
         return [{entry,url,open,index,stamp:group.published_at||group.update_time,publishedAt:group.published_at}];
       });
     });
     slides=articles.slice(0,6);
     received('wxHomeRecentState',slides.length?'':value.items.length?'近期发表详情暂不可读。':'本号暂无已发表文章。');
     carousel.hidden=!slides.length;
     if(slides.length){updateSlideHelp();showSlide(0);}
     const linked=articles.filter(article=>article.url);
     const catalogue=new Map(),unique=new Map();
     for(const item of linked){
       const key=wechatHomeArticleKey(item.url,item.index);
       if(key)catalogue.set(key,catalogue.has(key)?null:item);
       if(!unique.has(key||item.url))unique.set(key||item.url,item);
     }
     const originals=[...unique.values()];
     const lead=slides[0];
     // Keep the list independent of the rotating head story.
     const leadKey=lead?.url&&wechatHomeArticleKey(lead.url,lead.index);
     const adjacent=originals.filter(item=>item!==lead&&(!leadKey||wechatHomeArticleKey(item.url,item.index)!==leadKey));
     const recent=adjacent.length?adjacent:originals;
     if(recent.length){
       received('wxHomePopularState',recent.some(({entry})=>isCount(entry.read_user))?
         '按近期目录顺序':'按近期目录顺序 · 暂无逐篇阅读数');
       renderArticlePreviews(recent);
     }
     return {catalogue,recent};
   }catch(_){if(isCurrent())received('wxHomeRecentState','近期发表暂时无法读取。');}
 }
 function renderArticlePreviews(recent,ranked=[]){
   const ordered=ranked.map(({original,...metrics})=>({article:original,...metrics}));
   const matched=new Set(ranked.map(item=>item.original));
   ordered.push(...recent.filter(article=>!matched.has(article)).map(article=>({article})));
   const visible=ordered.slice(0,5);
   const anyReading=visible.some(({article,users})=>isCount(users??article.entry.read_user));
   hotList.replaceChildren(...visible.map(({article,users,cutoff,shares})=>{
     const {entry,open}=article;
     const row=make('li'),copy=make('span'),title=make('span'),metrics=make('span'),link=make('button');
     row.className='wx-home-group';copy.className='wx-home-hot-copy';title.className='wx-home-hot-title';
     metrics.className='wx-home-hot-metrics';link.type='button';link.className='wx-home-hot-link';title.textContent=entry.title;
     link.onclick=open;
     copy.append(title);
     const digest=typeof entry.digest==='string'&&entry.digest.trim();
     if(digest){
       const description=make('span');description.className='wx-home-preview-summary';description.textContent=digest;
       copy.append(description);
     }
     const reading=users??entry.read_user,shared=shares??(cutoff?undefined:entry.share_user);
     if(isCount(reading)||anyReading){
       const count=make('strong');
       if(isCount(reading))ui.set(count,'阅读 {0} 人',number(reading));
       else ui.set(count,'阅读 —');
       metrics.append(count);
     }
     if(isCount(shared)){
       const share=make('span');ui.set(share,'分享 {0} 人',number(shared));metrics.append(share);
     }
     if(cutoff){const stamp=make('span');ui.set(stamp,'统计至 {0}',cutoff);metrics.append(stamp);}
     if(metrics.childElementCount)copy.append(metrics);
     link.append(articleCover(entry),copy);row.append(link);
     bindContext?.(row,link,()=>[{label:ui.format('打开微信原文'),run:open}]);
     return row;
   }));
   fitPopular();
 }
 async function preparePopular(row,daily,{catalogue,recent},isCurrent){
   const dates=daily.filter(item=>item.send_page_count>0).map(item=>item.date);
   if(!dates.length)return;
   const generation=row.component_grant.generation;
   const observe=async({action,...args})=>{
     try{
       const reply=await readPanel(true,action,{connection_id:row.connection_id,...args},isCurrent);
       const value=reply?.structuredContent;
       if(value?.state==='OBSERVED'&&
          (value.connection_id!==row.connection_id||value.grant_generation!==generation))return {state:'GRANT_CHANGED'};
       return reply?.isError?{state:wechatStatisticsFailure(value)}:value;
     }catch(_){return null;}
   };
   const capability=await observe({action:'capabilities'});
   if(!isCurrent()||capability?.state!=='OBSERVED')return;
   const support=capability.operations?.article_summary;
   if(support?.permission===false){
     if(recent.length)received('wxHomePopularState','按近期目录顺序 · 本号缺少逐篇阅读统计权限');
     return;
   }
   if(support?.permission!==true||support.enabled!==true)return;
   const eligible=[...catalogue.values()].filter(Boolean).length;
   if(!eligible)return;
   hotButton.hidden=false;
   fitPopular();
   hotButton.onclick=async()=>{
     if(!isCurrent()||hotButton.disabled)return;
     hotButton.disabled=true;
     received('wxHomePopularState','按近期目录顺序 · 正在读取逐篇阅读数');
     fitPopular();
     const matches=new Map();
     let observed=0,incomplete=false,failure=null;
     for(const day of dates){
       const result=await observe({action:'article_summary',begin_date:day,end_date:day});
       if(!isCurrent())return;
       if(!result||result.state!=='OBSERVED'||!Array.isArray(result.items)){
         failure=wechatStatisticsFailure(result);
         if(['GRANT_CHANGED','WORKSPACE_ACCESS_DENIED','WORKSPACE_AUTH_REQUIRED','RATE_LIMITED','READ_UNAVAILABLE'].includes(failure))break;
         continue;
       }
       if(result.delayed===true)continue;
       incomplete||=result.delayed!==false;
       observed+=1;
       for(const entry of result.items){
         const key=wechatHomeArticleKey(entry.content_url,entry.index);
         const original=catalogue.get(key);
         if(!original||entry.date!==day)continue;
         const point=entry.latest;
         const users=point?.metrics?.read_user,cutoff=point?.stat_date;
         const valid=isCount(users)&&typeof cutoff==='string'&&cutoff>=day&&cutoff<=daily.at(-1).date;
         matches.set(key,!matches.has(key)&&valid?{original,users,day,cutoff,shares:point.metrics.share_user}:null);
       }
     }
     if(failure==='GRANT_CHANGED'||failure==='WORKSPACE_AUTH_REQUIRED'){
       received('wxHomePopularState','按近期目录顺序 · {0}',wechatStatisticsMessage(failure));fitPopular();return;
     }
     const ranked=[...matches.values()].filter(Boolean).sort((a,b)=>b.users-a.users||b.day.localeCompare(a.day));
     const coverage=ui.format('首批目录 {0} 篇可核对，{1} 篇取得逐篇阅读；已读 {2}/{3} 个已报告发表日。',
       [eligible,ranked.length,observed,dates.length]);
     const ordering=ui.format('有微信累计阅读人数的文章按阅读排序，其余沿近期目录顺序，最多显示 5 篇。');
     if(failure)received('wxHomePopularState','{0} · {1}',ui.format(ranked.length?'按已返回的阅读数排序':'按近期目录顺序'),wechatStatisticsMessage(failure));
     else if(!ranked.length)received('wxHomePopularState','按近期目录顺序 · 暂无逐篇阅读数');
     else if(ranked.length<5&&recent.some(item=>!ranked.some(rank=>rank.original===item))){
       received('wxHomePopularState','有阅读数的文章按阅读排序 · 其余按近期目录顺序');
     }else received('wxHomePopularState','');
     received('wxHomePopularCoverage','{0}/{1} 篇有阅读数据',ranked.length,eligible);
     received('wxHomePopularDescription',[coverage,ranked.length?ordering:'',
       incomplete?ui.format('部分数据未标明是否延迟。'):''].filter(Boolean).join(' '));
     hotDetails.hidden=false;
     hotButton.hidden=!!ranked.length;
     hotButton.disabled=false;
     if(ranked.length)renderArticlePreviews(recent,ranked);
     else fitPopular();
   };
 }
 function load(refresh=false){
   if(!current)return;
   const row=current,issued=++epoch,id=identity;
   const isCurrent=()=>epoch===issued&&identity===id&&!section.hidden;
   get('wxHomeRefresh').disabled=true;
   if(direct(row))refreshAudience(refresh);
   void Promise.allSettled([releases(row,isCurrent),statistics(row,isCurrent,refresh)]).then(([published,analytics])=>{
     if(!isCurrent())return;
     get('wxHomeRefresh').disabled=false;
     if(!direct(row)&&published.value?.catalogue.size&&analytics.value?.length&&!plots.hidden){
       void preparePopular(row,analytics.value,published.value,isCurrent);
     }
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
 function manageAudience(value){
   const counter=get('wxHomeAudience');
   if(!isCount(value?.total)){
     if(counter.dataset.observed===undefined)received('wxHomeAudience','粉丝数暂不可用');
     counter.dataset.unavailable='';
     received('wxHomeAudienceStamp',wechatStatisticsMessage(value?.reason));
     return;
   }
   counter.removeAttribute('data-unavailable');
   paintAudience(counter,value);
   if(value.asOf&&value.stale)received('wxHomeAudienceStamp','上次成功读取 {0} · {1}',date(value.asOf/1000),ui.message(wechatStatisticsMessage(value.reason)));
   else if(value.asOf)received('wxHomeAudienceStamp','采样于 {0}',date(value.asOf/1000));
   else if(value.stale)received('wxHomeAudienceStamp','上次统计时间未返回 · {0}',ui.message(wechatStatisticsMessage(value.reason)));
   else received('wxHomeAudienceStamp','微信未返回统计时间');
 }
 function refreshAudience(force=false){
   clearTimeout(audienceTimer);
   if(!current||!direct(current)||section.hidden||document.hidden)return;
   const row=current,owner=identity,request=++audienceEpoch;
   const applies=()=>request===audienceEpoch&&owner===identity&&!section.hidden&&!document.hidden;
   void readAudience(row,force).then(value=>{
     if(applies())manageAudience(value);
   }).catch(()=>{}).finally(()=>{
     if(applies())audienceTimer=setTimeout(()=>refreshAudience(true),60000);
   });
 }
 document.addEventListener('visibilitychange',()=>{
   scheduleSlide();
   if(document.hidden){clearTimeout(audienceTimer);audienceEpoch++;}else refreshAudience(true);
 });
 get('wxHomeRefresh').onclick=()=>{
   if(current){load(true);return;}
   refreshOnEntry=true;
   try{go('home');}finally{refreshOnEntry=false;}
 };
 return {dockVisible(open){
   operations.hidden=!open;
   if(!open)section.style.removeProperty('--wx-home-operation-clearance');
   reserveOperationSpace();
 },target(row){
   const id=row?tuple(row):'';
   if(identity===id)return;
   clearTimeout(audienceTimer);audienceEpoch++;
   identity=id;current=row;epoch++;reset();
   get('wxHomeAudience').removeAttribute('data-observed');
   get('wxHomeAudience').removeAttribute('data-unavailable');
   received('wxHomeAudience','');received('wxHomeAudienceStamp','');
   ui.raw(get('wxHomeName'),row?(displayName(row)||ui.format('公众号主页')):'');
   get('wxHomeData').hidden=!row;get('wxHomeEmpty').hidden=Boolean(row);
   reserveOperationSpace();
   if(row)load(refreshOnEntry);
   else get('wxHomeRefresh').disabled=false;
 }};
}
'''
