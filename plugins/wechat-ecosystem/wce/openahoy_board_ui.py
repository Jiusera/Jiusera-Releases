"""Local account inventory and evidence for the OpenAhoy workspace."""

HTML = '''
  <h1 id="wbOpenAhoyTitle" tabindex="-1">OpenAhoy</h1>
  <div id="homeFeatures" class="ob-columns" role="region" aria-label="发布平台" tabindex="0"></div>
  <p id="homeStatus" class="help" role="status"></p>
  <dialog id="obPlatformDetails" aria-labelledby="obPlatformTitle">
   <header><h2 id="obPlatformTitle"></h2><button id="obPlatformClose" type="button">关闭</button></header>
   <div id="obPlatformBody"></div>
   <p id="obPlatformStatus" class="help" role="status"></p>
  </dialog>
'''

STYLE = '''
#wbOpenAhoy .oa-home-features{
 --ob-gap:clamp(4px,.85cqi,14px);--ob-edge:clamp(4px,.65cqi,14px);
 --ob-card-pad:clamp(1px,.44cqi,8px);--ob-mark-height:clamp(15px,calc(9px + 1.6cqi),28px);
 --ob-logo-hit:clamp(34px,4cqi,46px);
 --ob-avatar-hit:clamp(20px,calc(17px + 1.25cqi),34px);--ob-avatar-gap:clamp(2px,.42cqi,6px);
 display:flex;flex-direction:column;width:100%;height:100%;min-height:0;max-width:1500px;margin-inline:auto;
 container:openahoy-board / inline-size
}
.oa-native #wbOpenAhoy{
 overflow:hidden;padding-inline:clamp(8px,1.4vw,26px) var(--wb-tool-gutter);
 padding-block-start:calc(var(--wb-top) - var(--wb-board-card-inset))
}
#wbOpenAhoy #homeStatus{min-width:0;flex:none;margin:0;padding-inline:var(--ob-edge);overflow-wrap:anywhere}
#wbOpenAhoy #homeStatus:empty{display:none}

.oa-management .ob-button{display:inline-flex;align-items:center;justify-content:center;gap:5px;min-height:34px;
 padding:5px 8px;font-size:12px;line-height:16px;font-weight:650;white-space:nowrap;-webkit-tap-highlight-color:transparent}
.ob-button:active{filter:brightness(.91)}
.ob-button svg{width:14px;height:14px;flex:0 0 14px}
.ob-button:focus-visible,.ob-account-name:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.ob-columns{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));
 align-items:start;align-content:start;flex:1 1 auto;min-height:0;gap:var(--ob-gap);
 overflow-x:hidden;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin}
.ob-columns:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.ob-column{display:flex;flex-direction:column;gap:9px;min-width:0;padding:10px;border:1px solid var(--wb-line);
 border-radius:14px;background:var(--wb-float);overflow-wrap:anywhere}
.ob-column>*{flex:none}
.oa-card-context:not(:popover-open){display:none}
.oa-card-context{
 position:fixed;inset:auto;margin:0;padding:5px;min-width:min(176px,calc(100vw - 16px));
 max-width:calc(100vw - 16px);max-height:calc(100dvh - 16px);overflow:auto;
 color:var(--ink);background:var(--oh-surface,var(--surface));border:1px solid var(--line);
 border-radius:9px;box-shadow:var(--oa-popover-shadow,0 6px 18px #0003)
}
.oa-card-context>button{display:block;width:100%;min-height:36px;padding:6px 9px;
 border:0;border-radius:5px;background:none;box-shadow:none;color:inherit;text-align:start}
.oa-card-context>button:is(:hover,:focus-visible){background:var(--tint);outline-offset:-2px}
.ob-column-head{display:grid;align-content:start;gap:clamp(3px,.45cqi,7px);min-width:0}
.ob-title{display:grid;place-items:center;min-height:var(--ob-logo-hit);min-width:0;margin:0}
.oa-management.oa-native[data-workbench=openahoy] #wbOpenAhoy button.ob-platform-entry{
 display:grid;place-items:center;width:100%;height:var(--ob-logo-hit);min-height:var(--ob-logo-hit);padding:0;
 background:transparent;border:0;border-radius:11px;box-shadow:none;cursor:pointer;
 -webkit-tap-highlight-color:transparent
}
.oa-management.oa-native[data-workbench=openahoy] #wbOpenAhoy .ob-column:not(.ob-workspace-column) button.ob-platform-entry:is(:active,[data-jiu-pressed]){
 background:transparent;box-shadow:none;opacity:.8
}
.oa-native #wbOpenAhoy .ob-title .oa-platform-mark{
 width:100%;height:100%;padding:0;background:none;border:0;justify-content:center
}
.oa-native #wbOpenAhoy .ob-title .oa-platform-logo{
 width:auto;height:var(--ob-mark-height);max-width:100%;object-fit:contain
}
.oa-native #wbOpenAhoy .ob-title [data-brand=xiaohongshu] .oa-platform-logo{border-radius:10%}
.ob-title [data-brand=wechat_official_account] .oa-platform-logo{
 filter:brightness(0) saturate(100%) invert(42%) sepia(87%) saturate(974%) hue-rotate(113deg) brightness(105%) contrast(101%)}
.ob-column :is(p,small){margin:0;color:var(--muted);font-size:11px;line-height:1.45}
.ob-accounts{
 /* The visible ring sits 1px inside the hit area on each side. */
 --ob-middle-space:max(0px,calc((100% - 2 * var(--ob-avatar-hit) - 2px) / 3));
 display:grid;grid-template-columns:minmax(0,1fr) var(--ob-avatar-hit) var(--ob-middle-space) var(--ob-avatar-hit) minmax(0,1fr);
 align-content:start;min-width:0;row-gap:var(--ob-avatar-gap);margin-inline:calc(-1 * var(--ob-card-pad))
}
.ob-account{grid-column:2;min-width:0}
.ob-account:nth-child(even){grid-column:4}
.ob-account:last-child:nth-child(odd){
 grid-column:1/-1;justify-self:center;inline-size:var(--ob-avatar-hit);max-inline-size:100%
}
.oa-management .ob-account-name{
 position:relative;display:grid;place-items:center;grid-template:1fr / 1fr;inline-size:100%;aspect-ratio:1;
 min-height:0;padding:0;background:transparent;border:0;border-radius:50%;
 box-shadow:none;-webkit-tap-highlight-color:transparent
}
.oa-management.oa-native #wbOpenAhoy .ob-account-name>.avatar{
 box-sizing:border-box;inline-size:calc(100% - 2px);block-size:auto;aspect-ratio:1;
 font-size:clamp(9px,1.15cqi,14px);border-radius:50%;overflow:hidden;
 border:2px solid light-dark(#757d85,#9ca3ab);
 background:color-mix(in srgb,var(--wb-ink) 10%,var(--wb-panel));color:var(--wb-ink)
}
.oa-management.oa-native #wbOpenAhoy .ob-account-name[data-binding-ready]>.avatar{
 border-color:light-dark(#238253,#55d699)
}
.oa-management.oa-native[data-workbench=openahoy] #oaTooltip{pointer-events:none}
.ob-workspace-column{position:relative}
.ob-workspace-column .ob-platform-entry::after{
 content:"";position:absolute;inset:0;border-radius:inherit
}
.ob-workspace-column .ob-platform-entry:focus-visible::after{
 outline:2px solid var(--accent);outline-offset:-3px
}
.oa-management #wbOpenAhoy .ob-workspace-column :is(.ob-account-name,.ob-platform-capabilities){position:relative;z-index:1}
.ob-actions{display:flex;align-items:center;gap:4px;flex-wrap:wrap}
.oa-management .ob-actions .ob-primary{background:var(--oa-selection,var(--soft));color:var(--oa-selected-ink,var(--wb-ink))}
.ob-details-meta{color:var(--muted);font-size:12px}
#obPlatformDetails{width:min(470px,calc(100% - 24px));max-height:calc(100dvh - 80px);
 background:var(--wb-float);color:var(--wb-ink);border:1px solid var(--wb-line);border-radius:14px;padding:16px}
#obPlatformDetails::backdrop{background:#0006}
#obPlatformDetails>header{display:flex;align-items:center;justify-content:space-between;gap:8px}
#obPlatformDetails h3{margin:11px 0 1px}
#obPlatformDetails p{margin:3px 0}
#obPlatformDetails .ob-actions{margin:8px 0}
.ob-more{border:1px solid var(--wb-line);padding:4px 10px 8px;border-radius:10px}
.ob-more>h3,.ob-more>h4{margin:8px 7px;font-size:14px;font-weight:650;color:var(--wb-ink)}
.ob-service{padding:10px 0;border-top:1px solid var(--wb-line);margin-top:10px}
.ob-service h3{margin-top:0!important}
.ob-service ol{padding-inline-start:19px;margin:7px 0}
.ob-service li{margin:3px 0;line-height:1.45}
.ob-service .help{overflow-wrap:anywhere}
@media(max-width:600px){
 .oa-management .ob-button{min-height:44px}
}
'''

STYLE += '''
/* One surface and one light direction for the board and its platform routes. */
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform]){
 --oh-surface:light-dark(#f5f4f1,#292929);
 --oh-highlight:light-dark(#f9f8f6,#343434);
 --oh-inset-light:light-dark(#fdfcfa,#383838);
 --oh-shadow:light-dark(#cbc8c3,#171717);
 --oh-text:light-dark(#242424,#f3f3f3);
 --oh-muted:light-dark(#555,#c7c7c7);
 --oh-focus:light-dark(#215f9b,#a5ceff);
 --oh-selected:light-dark(#14575a,#a3e1d5);
 --oh-error:light-dark(#8f2c38,#ffadb9);
 --oh-edge:light-dark(#d9d9d9,#515151);
 --oh-lift:6px 7px 16px var(--oh-shadow),-4px -4px 15px var(--oh-highlight);
 --oh-press:inset 3px 3px 7px var(--oh-shadow),inset -3px -3px 7px var(--oh-inset-light);
 --oh-control:3px 3px 7px var(--oh-shadow),-3px -3px 7px var(--oh-highlight),
   inset 0 0 0 var(--oh-shadow),inset 0 0 0 var(--oh-highlight);
 --oh-control-down:0 0 0 var(--oh-shadow),0 0 0 var(--oh-highlight),
   inset 3px 3px 6px var(--oh-shadow),inset -3px -3px 6px var(--oh-highlight);
 background:var(--oh-surface)
}
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform]) .oa-shell,
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform]) .oa-shell>.oa-content{
 background:var(--oh-surface)
}
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform])
 :is(#wbOpenAhoy,#nativeWorkspace,#inlineBinding,.oa-sidebar){
 --bg:var(--oh-surface);--surface:var(--oh-surface);--soft:var(--oh-surface);
 --oa-fill:var(--oh-surface);--oa-selection:var(--oh-surface);--oa-selected-ink:var(--oh-selected);
 --oa-hover:var(--oh-surface);--ink:var(--oh-text);--wb-ink:var(--oh-text);--muted:var(--oh-muted);
 --accent:var(--oh-focus);--error:var(--oh-error);--line:var(--oh-edge);
 --wb-float:var(--oh-surface);--wb-line:var(--oh-edge);
 --field-shadow:var(--oh-press);--raised:var(--oh-lift);
 color:var(--oh-text)
}
.oa-management.oa-native[data-workbench=openahoy] #homeFeatures{
 padding:var(--wb-board-card-inset) var(--ob-edge) 16px;scroll-padding-block:var(--wb-board-card-inset) 16px
}
.oa-management.oa-native[data-workbench=openahoy] #homeFeatures .ob-column{
 gap:clamp(3px,.5cqi,8px);padding:var(--ob-card-pad);border:0;border-radius:clamp(8px,.95cqi,16px);
 background:var(--oh-surface);box-shadow:var(--oh-lift)
}
.oa-management.oa-native[data-workbench=openahoy] #wbOpenAhoy .ob-column-head>.ob-platform-capabilities{
 position:relative;width:100%;min-width:0;min-height:24px;padding:0;border:0;
 color:var(--oh-text);background:none;box-shadow:none;font-size:10px;line-height:14px
}
.oa-management.oa-native[data-workbench=openahoy] #wbOpenAhoy .ob-column-head>.ob-platform-capabilities:active{
 color:var(--oh-selected);background:none;box-shadow:none
}
.ob-capability-face{
 position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
 gap:3px;padding:3px 1px;border-radius:inherit;pointer-events:none;
 background:var(--oh-surface);box-shadow:var(--oh-control)
}
.ob-platform-capabilities:active>.ob-capability-face{box-shadow:var(--oh-control-down)}
.ob-platform-capabilities:disabled>.ob-capability-face{box-shadow:none}
@media (any-hover:hover) and (any-pointer:fine) and (prefers-reduced-motion:no-preference){
 .ob-capability-face{transition:transform 135ms ease-out,box-shadow .16s ease}
}
#wbOpenAhoy .ob-capability-face svg{width:12px;height:12px;flex-basis:12px}
@container openahoy-board (max-width:560px){
 #wbOpenAhoy .ob-capability-label{display:none}
}
.oa-management.oa-native[data-workbench=openahoy] .ob-actions{gap:8px}
.oa-management.oa-native[data-workbench=openahoy] .ob-account-name{
 background:transparent;box-shadow:none;padding-inline:0
}
.oa-management.oa-native[data-workbench=openahoy] .ob-account-name:active{
 color:var(--oh-selected);box-shadow:var(--oh-press);filter:none
}
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform])
 :is(#wbOpenAhoy,#nativeWorkspace,#inlineBinding,.oa-sidebar)
 :is(button:not(.ob-account-name,.account-select,.ob-platform-entry), .oa-more-settings>summary){
 border-color:var(--oh-edge);background:var(--oh-surface);color:var(--oh-text);
 box-shadow:var(--oh-control);filter:none;
 transition:box-shadow .16s ease,color .16s ease;-webkit-tap-highlight-color:transparent
}
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform])
 :is(#wbOpenAhoy,#nativeWorkspace,#inlineBinding,.oa-sidebar)
 :is(button.primary,.ob-actions .ob-primary){color:var(--oh-selected)}
.oa-management.oa-native[data-workbench=openahoy] #wbOpenAhoy .ob-button{
 border-radius:999px;border-color:transparent
}
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform])
 :is(#wbOpenAhoy,#nativeWorkspace,#inlineBinding,.oa-sidebar)
 :is(button.danger,.oa-account-remove){color:var(--oh-error)}
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform])
 :is(#wbOpenAhoy,#nativeWorkspace,#inlineBinding,.oa-sidebar)
 :is(button:not(:disabled,.ob-platform-entry):is(:active,[aria-pressed=true],[aria-selected=true],[aria-current=page],.is-selected),
 details.oa-more-settings[open]>summary,summary:active){
 background:var(--oh-surface);box-shadow:var(--oh-control-down);color:var(--oh-selected);filter:none
}
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform])
 :is(#wbOpenAhoy,#nativeWorkspace,#inlineBinding,.oa-sidebar) button:disabled{
 border-color:transparent;background:var(--oh-surface);box-shadow:none;
 color:var(--oh-muted);opacity:.74;cursor:not-allowed
}
body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform])
 :is(#wbOpenAhoy,#nativeWorkspace,#inlineBinding,.oa-sidebar)
 :is(button,input,select,textarea,summary,a,[tabindex]):focus-visible{
 outline:2px solid var(--oh-focus);outline-offset:-3px
}
.oa-management.oa-native[data-workbench=openahoy] #obPlatformDetails,
.oa-management.oa-native[data-workbench=platform] :is(#nativeWorkspace,#inlineBinding)
 :is(dialog,.oa-task-sheet,.oa-x-production,.oa-x-binding-step,#xDeveloperSettings,#xhsSettings){
 border:1px solid var(--oh-edge);background:var(--oh-surface);color:var(--oh-text);
 border-radius:16px;box-shadow:var(--oh-lift)
}
.oa-management.oa-native[data-workbench=openahoy] #obPlatformDetails .ob-more{
 margin-block:8px;border:0;padding:4px;border-radius:9px
}
.oa-management.oa-native[data-workbench=openahoy] #obPlatformDetails .ob-more>:not(h3,h4){
 margin:8px 7px
}
.oa-management.oa-native[data-workbench=platform] #accountPanel:not(:where(.oa-account-rail *,#wechatAccountPicker *)) #accounts,
.oa-management.oa-native[data-workbench=platform] :is(#nativeWorkspace,#inlineBinding)
 :is(input:not([type=checkbox],[type=radio],[type=file]),select,textarea){
 background:var(--oh-surface);border-color:var(--oh-edge);box-shadow:var(--oh-press);color:var(--oh-text)
}
.oa-management.oa-native[data-workbench=platform] #accountPanel:not(:where(.oa-account-rail *,#wechatAccountPicker *)) #accounts{
 padding:4px;gap:4px;border-radius:10px
}
.oa-management.oa-native[data-workbench=platform] #accountPanel:not(:where(.oa-account-rail *,#wechatAccountPicker *)) #accounts>.account.is-selected{
 background:var(--oh-surface);box-shadow:var(--oh-press);color:var(--oh-selected)
}
.oa-management.oa-native[data-workbench=platform] #nativeWorkspace :is(.actions,.oa-task-rows){
 gap:8px
}
@media(max-width:600px){
 body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform]){
  --oh-lift:4px 5px 11px var(--oh-shadow),-3px -3px 11px var(--oh-highlight);
  --oh-press:inset 2px 2px 5px var(--oh-shadow),inset -2px -2px 5px var(--oh-inset-light)
 }
 .oa-management.oa-native[data-workbench=openahoy] #homeFeatures{
  padding-block-end:14px
 }
}
@media(prefers-reduced-motion:reduce){
 body.oa-management.oa-native:is([data-workbench=openahoy],[data-workbench=platform])
  :is(#wbOpenAhoy,#nativeWorkspace,#inlineBinding,.oa-sidebar) :is(button,summary){transition:none}
}
'''

STYLE += '''
body.oa-management.oa-native{
 --oa-rail-width:clamp(168px,17vw,205px);--oa-rail-edge:clamp(12px,1.2vw,22px);
 --oa-rail-inset:7px;--oa-rail-gap:10px;--oa-rail-top:calc(var(--wb-top) - 7px);
 --oa-rail-avatar-size:34px;--oa-rail-menu-width:36px
}
body.oa-management.oa-native.oa-platform-view.oa-account-workspace .oa-shell{display:block;height:100dvh;overflow:hidden;padding:0}
body.oa-management.oa-native.oa-platform-view.oa-account-workspace .oa-sidebar{display:none}
.oa-management.oa-native.oa-account-workspace .oa-content{display:block;width:100%;max-width:none;height:100%;overflow:auto;
 padding:var(--oa-rail-top) clamp(39px,3.2vw,50px) var(--wb-dock) var(--oa-rail-edge)}
body.oa-management.oa-native.oa-account-workspace #nativeWorkspace:not([hidden]),.ob-douyin-layout{
 --oa-account-gap:clamp(10px,2vw,26px);
 display:grid;grid-template-columns:var(--oa-rail-width) minmax(0,1fr);gap:0 var(--oa-account-gap);
 align-items:start;width:100%;height:auto;margin:0;overflow:visible
}
.oa-account-workspace #nativeWorkspace>.oa-account-header{grid-area:1/2;min-width:0;display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.oa-account-workspace #wechatWorkspaceMain{display:block;grid-area:2/2;min-width:0}
.oa-account-workspace #nativeWorkspace>.oa-footer{grid-column:2;min-width:0}
.oa-account-workspace #xPlatformBack:not([hidden]){display:inline-flex;align-items:center;gap:5px;min-height:44px}
.oa-account-rail{grid-column:1;grid-row:1/span 2;align-self:start;position:sticky;inset-block-start:0;z-index:3;min-width:0}
.oa-account-rail-tools{display:flex;align-items:center;justify-content:center;gap:5px;padding:var(--oa-rail-inset)}
body.oa-management.oa-native button.oa-platform-rail-return:not([hidden]){
 display:flex;align-items:center;justify-content:center;margin-inline:auto;
 width:92px;min-width:40px;height:36px;min-height:36px;padding:0;
 background:transparent!important;box-shadow:none!important;border:0!important;border-radius:0;
 transform:none!important;translate:none!important;scale:none!important
}
body.oa-management.oa-native button.oa-platform-rail-return:focus-visible{
 outline:2px solid var(--oa-focus,var(--ink));outline-offset:1px
}
body.oa-management.oa-native .oa-platform-rail-return .oa-platform-mark{
 background:transparent!important;box-shadow:none!important;border:0!important;border-radius:0;
 position:relative;display:grid;place-items:center;width:24px;height:24px;flex:0 0 24px;padding:0;overflow:visible
}
body.oa-management.oa-native .oa-platform-rail-return .oa-platform-logo{
 position:absolute;inset:50% auto auto 50%;width:var(--oa-rail-mark-size,29.5px);height:var(--oa-rail-mark-size,29.5px);
 max-width:none;object-fit:contain;transform:translate(-50%,calc(-50% + var(--oa-rail-mark-y,0px)))
}
/* Match the visible artwork inside the original button, including source transparency. */
.oa-platform-rail-return [data-brand=wechat_official_account]{--oa-rail-mark-size:31.25px}
.oa-platform-rail-return [data-brand=douyin]{--oa-rail-mark-size:30.25px;--oa-rail-mark-y:.4px}
.oa-platform-rail-return [data-brand=bilibili]{--oa-rail-mark-size:33px}
body.oa-management.oa-native .oa-platform-rail-return
 :is([data-brand=weibo],[data-brand=kuaishou],[data-brand=youtube],[data-brand=threads],[data-brand=zhihu]) .oa-platform-logo{
 width:auto;height:30px
}
.oa-account-rail-toggle:not([hidden]){display:inline-grid;place-items:center;width:40px;height:36px;min-height:36px;padding:0}
.oa-account-rail-toggle svg{width:14px;height:14px;transform:rotate(180deg)}
.oa-account-rail-toggle[aria-expanded=true] svg{transform:none}
body.oa-management.oa-native :is(.oa-account-rail,#wechatAccountPicker) :is(#accountPanel,.oa-account-rail-panel){
 position:relative;min-height:0;max-height:none;min-width:0;max-width:none;width:100%;margin:0;padding:0;border:0;background:none;
 box-shadow:none
}
body.oa-management.oa-native :is(.oa-account-rail,#wechatAccountPicker) :is(#accounts,#douyinAccountList){
 display:grid;grid-template-columns:minmax(0,1fr);gap:var(--oa-rail-gap);padding:var(--oa-rail-inset);
 max-height:calc(100dvh - var(--oa-rail-top) - var(--wb-dock,64px) - 90px);
 overflow:auto;overscroll-behavior:contain;align-content:start;min-width:0;scrollbar-width:thin;
 background:transparent;box-shadow:none;border:0
}
.oa-account-rail #accountPanel .oa-list-head,
.oa-account-workspace:has(#accounts>#xhsRailBind) #showAdd{display:none}
body.oa-management.oa-native :is(.oa-account-rail,#wechatAccountPicker) :is(#accounts,#douyinAccountList)>.account{
 position:relative;display:block;width:100%;min-width:0;min-height:var(--oa-account-card-height);
 padding:0;margin:0;border:0
}
body.oa-management.oa-native :is(.oa-account-rail,#wechatAccountPicker) :is(#accounts,#douyinAccountList) .account-select{
 display:flex;align-items:center;justify-content:flex-start;text-align:start;gap:9px;
 min-width:0;width:100%;min-height:var(--oa-account-card-height);border:0;
 padding:3px var(--oa-rail-menu-width) 3px 9px;border-radius:inherit;background:transparent;box-shadow:none
}
.oa-account-rail .account-select:focus-visible,.oa-account-rail-toggle:focus-visible{
 outline:2px solid var(--oh-focus,var(--oa-focus,currentColor));outline-offset:-2px
}
body.oa-management.oa-native :is(.oa-account-rail,#wechatAccountPicker) :is(#accounts,#douyinAccountList) .account-select .avatar{
 display:grid;place-items:center;flex:0 0 var(--oa-rail-avatar-size);
 width:var(--oa-rail-avatar-size);height:var(--oa-rail-avatar-size);font-size:15px;
 border-radius:10px;font-weight:700;line-height:1;overflow:hidden
}
:is(.oa-account-rail,#wechatAccountPicker) .oa-account-copy{
 display:grid;min-width:0;gap:1px;align-self:start;padding-block-start:6px
}
:is(.oa-account-rail,#wechatAccountPicker) .oa-account-copy strong{
 display:block;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px;line-height:16px
}
:is(.oa-account-rail,#wechatAccountPicker) .oa-account-copy small{font-size:12px;overflow:hidden;text-overflow:ellipsis}
body.oa-management.oa-native :is(.oa-account-rail,#wechatAccountPicker) :is(#accounts,#douyinAccountList) .oa-account-menu{
 position:static;width:100%;margin:0
}
body.oa-management.oa-native :is(.oa-account-rail,#wechatAccountPicker) :is(#accounts,#douyinAccountList)
 :is(.oa-account-menu summary,.oa-account-more){
 position:absolute;inset:0 0 auto auto;z-index:1;width:var(--oa-rail-menu-width);height:var(--oa-account-card-height);
 padding:0;border:0;border-radius:8px;background:transparent;box-shadow:none;color:inherit;
 font-size:0;min-height:0;min-width:0
}
:is(.oa-account-rail,#wechatAccountPicker) :is(.oa-account-menu summary,.oa-account-more)::before{
 content:"";position:absolute;inset:50% auto auto 50%;width:7px;height:7px;border:0;
 border-inline-end:2px solid;border-block-end:2px solid;transform:translate(-50%,calc(-50% - 2px)) rotate(45deg)
}
:is(.oa-account-rail,#wechatAccountPicker) :is(.oa-account-menu[open] summary,.oa-account-more[aria-expanded=true])::before{
 transform:translate(-50%,calc(-50% + 2px)) rotate(225deg)
}
.oa-x-workspace .oa-workspace-popover button{white-space:normal;overflow-wrap:anywhere}
.oa-account-workspace #accountCurrent{display:block}
.oa-account-workspace #accountCurrent h1{font-size:18px;line-height:1.3;margin:0}
.oa-account-workspace #accountCaption{font-size:11px}
.oa-management.oa-native.oa-x-workspace #xAccountEvidence:not([hidden]){display:flex;flex-wrap:wrap;gap:4px 14px;
 padding:8px 10px;margin:3px 0;font-size:12px;line-height:1.5;overflow-wrap:anywhere}
#xAccountEvidence p{margin:0;min-width:0}
.ob-douyin-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);margin:0}
:is(#wbDouyin,#wbPlatformInfo){min-height:0;flex:1;overflow:auto;
 padding:var(--oa-rail-top) clamp(39px,3.2vw,50px) var(--wb-dock) var(--oa-rail-edge)}
#wbDouyin .ob-douyin-layout{color:var(--wb-ink);--oa-account-gap:clamp(10px,1vw,16px)}
.ob-platform-info-main{grid-area:1/2;max-width:770px;min-width:0;display:grid;gap:16px;padding-block-start:7px}
.ob-platform-info-main>header{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px}
.ob-platform-info-main h1{margin:0;font-size:clamp(21px,3vw,31px);line-height:1.2}
.ob-platform-info-empty{
 display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;
 padding:clamp(15px,3vw,23px);border-radius:16px;background:var(--wb-panel);box-shadow:var(--wb-raised)
}
.ob-platform-info-empty h2{margin:0;font-size:16px;line-height:1.3}
.ob-platform-info-empty p{flex-basis:100%;margin:0;color:var(--muted);font-size:12px}
.ob-platform-info-empty p:empty{display:none}

.ob-douyin-layout :is(aside,section){min-width:0}
.ob-douyin-layout h2{margin:0 0 12px;font-size:16px}
.ob-douyin-layout h3{margin:0;font-size:14px}
.ob-douyin-layout p{margin:0;font-size:13px;line-height:1.55;overflow-wrap:anywhere}
.ob-douyin-main{grid-area:1/2;display:grid;gap:12px;min-width:0}
.ob-douyin-panel{padding:clamp(12px,2vw,22px);display:grid;gap:10px;border-radius:14px;
 background:var(--wb-surface);box-shadow:var(--wb-depth);border:1px solid var(--wb-line)}
.ob-douyin-panel .ob-actions{display:flex;flex-wrap:wrap;gap:8px}
.ob-douyin-panel .ob-button{min-height:42px;white-space:normal}
.ob-douyin-panel dl{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:8px 15px;
 margin:0;font-size:13px;align-items:baseline}
.ob-douyin-panel dd{margin:0;overflow-wrap:anywhere}
.ob-douyin-panel dt{font-weight:650}
.ob-douyin-identity{display:flex;align-items:center;gap:12px;min-width:0}
.ob-douyin-identity .avatar{width:48px;height:48px;flex:none}
.ob-douyin-identity strong{overflow-wrap:anywhere}
.ob-douyin-post[hidden]{display:none}
.ob-douyin-post label{display:grid;gap:6px}
.ob-douyin-post input{max-width:100%;min-width:0;color:inherit;min-height:40px}
.ob-douyin-code{display:grid;justify-items:start;gap:8px}
.ob-douyin-code img{display:block;width:min(100%,300px);height:auto;box-sizing:border-box;
  background:#fff;padding:18px;border-radius:12px;image-rendering:pixelated}
@media(max-width:699px){
 body.oa-management.oa-native{
  --oa-rail-width:48px;--oa-rail-edge:8px;--oa-rail-inset:4px;--oa-rail-gap:8px
 }
 .oa-management.oa-native.oa-account-workspace .oa-content,:is(#wbDouyin,#wbPlatformInfo){padding-inline:var(--oa-rail-edge) 36px}
 body.oa-management.oa-native.oa-account-workspace #nativeWorkspace:not([hidden]),:is(#wbDouyin,#wbPlatformInfo) .ob-douyin-layout{--oa-account-gap:7px}
 .oa-account-rail-tools{flex-direction:column}
 body.oa-management.oa-native button.oa-platform-rail-return:not([hidden]){width:40px}
 :is(.oa-account-rail,#wechatAccountPicker):not([data-expanded]){--oa-rail-avatar-size:27px}
 body.oa-management.oa-native :is(.oa-account-rail,#wechatAccountPicker):not([data-expanded])
  :is(#accounts,#douyinAccountList) .account-select{justify-content:center;padding:4px;gap:0}
 :is(.oa-account-rail,#wechatAccountPicker):not([data-expanded])
  :is(.oa-account-copy,.oa-account-menu,.oa-account-more,.empty){display:none!important}
 body.oa-management.oa-native :is(.oa-account-rail,#wechatAccountPicker)[data-expanded] :is(#accountPanel,.oa-account-rail-panel){
  position:absolute;inset:0 auto auto 50px;width:min(220px,calc(100vw - 88px));
  padding:40px 5px 5px;border-radius:12px;background:var(--oh-surface,var(--surface));
  box-shadow:var(--oh-control);z-index:3
 }
 .oa-account-workspace #accountCurrent{width:100%}
 .ob-douyin-panel .ob-button{min-height:44px}
}
'''

SCRIPT = r'''
const OAPlatformInfoNames=Object.freeze({
 tiktok:'TikTok',bilibili:'哔哩哔哩',instagram:'Instagram',
 weibo:'微博',kuaishou:'快手',youtube:'YouTube',threads:'Threads',zhihu:'知乎'
});
function OACardContext(ui){
 const menu=document.createElement('div');menu.className='oa-card-context';
 menu.setAttribute('popover','auto');menu.setAttribute('role','menu');
 menu.setAttribute('aria-label',ui.format('更多操作'));document.body.append(menu);
 let trigger=null;
 function close(restore=false){
   const target=trigger;trigger=null;
   if(target?.matches('.oa-account-more'))target.setAttribute('aria-expanded','false');
   if(menu.matches(':popover-open'))menu.hidePopover();
   if(restore&&target?.isConnected)target.focus({preventScroll:true});
 }
 function show(event,anchor,items,atPointer){
   if(!items.length||typeof menu.showPopover!=='function')return;
   event.preventDefault();event.stopPropagation();close();
   trigger=anchor;
   if(anchor.matches('.oa-account-more'))anchor.setAttribute('aria-expanded','true');
   const buttons=items.map(({label,run,danger})=>{
     const button=document.createElement('button');button.type='button';
     button.setAttribute('role','menuitem');ui.raw(button,label);
     if(danger)button.classList.add('danger');
     button.onclick=event=>{
       if(trigger!==anchor||!menu.matches(':popover-open')||!menu.contains(button))return;
       close();if(anchor.isConnected)run(event);
     };
     return button;
   });
   menu.replaceChildren(...buttons);menu.showPopover();
   const rect=anchor.getBoundingClientRect(),m=menu.getBoundingClientRect();
   const x=atPointer?event.clientX:rect.left,y=atPointer?event.clientY:rect.bottom;
   const doc=document.documentElement;
   menu.style.left=Math.max(8,Math.min(x,doc.clientWidth-m.width-8))+'px';
   menu.style.top=Math.max(8,Math.min(y,doc.clientHeight-m.height-8))+'px';
   buttons[0].focus({preventScroll:true});
 }
 menu.addEventListener('keydown',event=>{
   if(event.key==='Escape'){event.preventDefault();event.stopPropagation();close(true);return;}
   const buttons=[...menu.children],i=buttons.indexOf(document.activeElement);
   const offset={ArrowUp:-1,ArrowDown:1}[event.key];
   if(offset||event.key==='Home'||event.key==='End'){
     event.preventDefault();
     buttons[event.key==='Home'?0:event.key==='End'?buttons.length-1:(i+offset+buttons.length)%buttons.length]?.focus();
   }
 });
 menu.addEventListener('toggle',()=>{if(!menu.matches(':popover-open'))close();});
 addEventListener('resize',()=>close());
 return {close,closeWithin(node){if(trigger&&node.contains(trigger))close();},bind(node,anchor,items,more){
   node.addEventListener('contextmenu',event=>show(event,anchor,items(),event.button===2));
   (more?node:anchor).addEventListener('keydown',event=>{
     if(event.key==='ContextMenu'||event.shiftKey&&event.key==='F10')
       show(event,more?(event.target.closest('button')||anchor):anchor,items(),false);
   });
   more?.addEventListener('click',event=>show(event,more,items(),false));
 }};
}
function OAAccountBindButton(button,label,ui){
 button.type='button';
 button.classList.add('oa-account-bind');
 const plus=document.createElement('span');
 plus.textContent='＋';
 plus.setAttribute('aria-hidden','true');
 button.append(plus);
 ui.attr(button,'aria-label',label);ui.attr(button,'title',label);
}
function OAUpdateRailChildren(parent,next){
 const keep=new Set(next);
 for(const child of [...parent.children])if(!keep.has(child))child.remove();
 let cursor=parent.firstElementChild;
 for(const child of next){
   if(child===cursor)cursor=cursor.nextElementSibling;
   else parent.insertBefore(child,cursor);
 }
}
function OAAccountRail(root,toggle,ui,labels=['展开账号列表','收起账号列表']){
 const narrow=matchMedia('(max-width:699px)');
 let visible=false;
 function setExpanded(value,{focus=false}={}){
   const expanded=visible&&narrow.matches&&value;
   root.toggleAttribute('data-expanded',expanded);
   toggle.setAttribute('aria-expanded',String(expanded));
   const label=labels[expanded?1:0];
   ui.attr(toggle,'aria-label',label);ui.attr(toggle,'title',label);
   if(focus&&visible&&!toggle.hidden)toggle.focus({preventScroll:true});
 }
 function show(value){
   if(value!==visible){visible=value;setExpanded(false);}
   toggle.hidden=!visible||!narrow.matches;
 }
 toggle.addEventListener('click',()=>setExpanded(!root.hasAttribute('data-expanded')));
 narrow.addEventListener('change',()=>{setExpanded(false);show(visible);});
 root.addEventListener('keydown',event=>{
   if(event.key==='Escape'&&!event.defaultPrevented&&root.hasAttribute('data-expanded')){
     if(event.target.closest('details.oa-account-menu[open]'))return;
     event.preventDefault();setExpanded(false,{focus:true});
   }
 });
 document.addEventListener('click',event=>{
   if(root.hasAttribute('data-expanded')&&!event.composedPath().includes(root)&&
      !event.target.closest?.('button,a[href],[role=tab]'))setExpanded(false);
 });
 return {show,collapse:()=>setExpanded(false)};
}
function OAOpenAhoyBoard({ui,decorate,avatar,manage,reload,openLink,checkService,selectDouyin,handoff,wechatName,detect,douyinAction,refreshDouyin,douyinVideoAction,douyinShowcase,accountContext}){
 const wechat='wechat_official_account',douyin='douyin';
 const workspaces={
   [wechat]:['nativeWorkspace','打开公众号配置','打开公众号账号 {0}'],
   x:['nativeWorkspace','打开 X 账号页','打开 X 账号 {0}'],
   xiaohongshu:['nativeWorkspace','打开小红书账号页','打开小红书账号 {0}'],
   [douyin]:['wbDouyin','打开抖音账号页','打开抖音账号 {0}']
 };
 const $=id=>document.getElementById(id),board=$('homeFeatures'),dialog=$('obPlatformDetails');
 const douyinPage=$('obDouyinPage'),douyinList=el('div'),douyinMain=el('div'),douyinIdentity=el('section');
 const links={
   wechat_official_account:[['腾讯公众号开放接口','https://developers.weixin.qq.com/doc/subscription/api/']],
   x:[['X 官方 API','https://docs.x.com/x-api/posts/create-post'],['X 媒体接口','https://docs.x.com/x-api/media/quickstart']],
   xiaohongshu:[['小红书创作服务平台','https://creator.xiaohongshu.com/']],
   douyin:[['抖音内容发布接入方案','https://developer.open-douyin.com/docs/resource/zh-CN/dop/operation-standard/platform-capabilities/useclue'],
           ['网站应用授权登录','https://developer.open-douyin.com/docs/resource/zh-CN/dop/develop/sdk/web-app/web/permission'],
           ['抖音平台能力使用规范','https://developer.open-douyin.com/docs/resource/zh-cn/dop/operation-standard/platform-capabilities/usage-spec'],
           ['生活服务行业角色认证','https://developer.open-douyin.com/docs/resource/zh-CN/developer/join/Role']],
   tiktok:[['TikTok 内容发布 API','https://developers.tiktok.com/products/content-posting-api/']],
   bilibili:[['哔哩哔哩开放平台','https://open.bilibili.com/doc/']],
   instagram:[['Meta 内容发布','https://developers.facebook.com/documentation/instagram-platform/content-publishing']],
   weibo:[['微博开放平台','https://open.weibo.com/cli/quickstart']],
   kuaishou:[['快手开放平台','https://open.kuaishou.com/platformDocs/openAbility/contentManagement/createAVideo']],
   youtube:[['YouTube Data API','https://developers.google.com/youtube/data/reference/rest/v3/videos/insert']],
   threads:[['Meta Threads API','https://www.postman.com/meta/threads/overview']],
   zhihu:[['知乎数据开放平台','https://developer.zhihu.com/']],
 };
 const platforms=[
   ['wechat_official_account','微信公众号','图文、草稿、普通发表与群发接口','已接入公众号草稿、普通发表及适用账号的群发。','发布权限取决于公众号类型和接口授权。'],
   ['x','X','帖子、媒体上传、作品查询','已接入发帖、媒体上传及读回。','发帖、媒体和读取各需对应 OAuth 权限；额度和平台状态另行核验。'],
   ['xiaohongshu','小红书','创作服务平台支持图文和视频笔记','已接入隔离浏览器登录、图文笔记操作及读回。','会话由浏览器保存，需打开创作后台才能核实登录及发布能力。'],
   ['douyin','抖音','OpenAPI 支持图片和视频发布；MCP 广场提供检索。','支持官方账号授权与网页投稿。','普通网站应用由 Jiusera 运营方申请并通过审核，创作者使用自己的抖音号授权。'],
   ['tiktok','TikTok','Content Posting API 支持照片和视频。Social 与广告各有独立 MCP。','','需要应用审核和用户授权。'],
   ['bilibili','哔哩哔哩','官方 Open API 支持视频及专栏投稿。','','需要应用通过审核并取得账号授权。'],
   ['instagram','Instagram','Meta API 支持专业账号发布图片、视频、Reels 和轮播。','','需要专业账号及内容发布权限。'],
   ...['weibo','kuaishou','youtube','threads','zhihu'].map(id=>[id,OAPlatformInfoNames[id]]),
 ];
 const mcpServices={
   douyin:[{
     id:'douyin',name:'抖音官方 MCP',guide:'https://developer.open-douyin.com/docs/resource/zh-CN/dop/ability/mcp-service/mcp-service-desc',
     endpoint:'https://open.douyin.com/sse',scope:'抖音应用工具与账号工具',
     verification:'使用相应凭据建立 SSE 连接，先运行 initialize 和 tools/list。检索工具仅在已获准且确认只读时调用。',
     steps:['运营方用同一个 Jiusera 移动或网站应用申请服务，创作者无需各自注册开发者应用。',
       '选择视频或图文检索等所需工具，提交申请并等待审批。',
       '应用服务使用 client_token；账号服务使用该账号授权的 access_token。应用服务不计入创作者账号。',
       '凭据由受管客户端提供。接入页和聊天只使用无凭据的公开地址。'],
   }],
   tiktok:[{
     id:'tiktok_social',name:'TikTok Social MCP',guide:'https://business-api.tiktok.com/portal/docs/mcp-authorization/v1.3',
     scope:'TikTok 账号的自然内容能力',
     verification:'读取实际工具目录。用已授权的只读工具核对所选账号或该账号的作品数据。',
     steps:['走 Social MCP 的客户端登记和授权流程，选择正确的 TikTok 账号。',
       '在授权页核对权限；回调和令牌由支持此服务的客户端处理。',
       '普通作品发布走独立的 Content Posting API；以实际授权和可用工具为准。'],
   },{
     id:'tiktok_ads',name:'TikTok for Business MCP',guide:'https://business-api.tiktok.com/portal/docs/how-to-connect-chatgpt-to-tiktok-for-business-mcp-server/v1.3',
     endpoint:'https://business-api.tiktok.com/open_mcp/tt-ads-mcp-layer',scope:'TikTok 广告账号',
     verification:'先读取已授权广告账号或报告。广告授权不计入 TikTok 创作者账号。',
     steps:['使用 TikTok for Business 账号，在支持 OAuth 的客户端添加官方服务。',
       '到 TikTok 官方页登录，选择广告账号并核对权限；到期后用同一账号授权。',
       '逐个确认应使用的广告账号。'],
   }],
   instagram:[{
     id:'meta_ads',name:'Meta Ads MCP',guide:'https://developers.facebook.com/documentation/ads-commerce/ads-ai-connectors/ads-mcp-server/ads-mcp-server-get-started',
     endpoint:'https://mcp.facebook.com/ads',scope:'Meta 广告账号',
     verification:'先读取已授权广告账号或报告。广告授权不计入 Instagram 创作者账号。',
     steps:['在支持 OAuth 的客户端添加 Meta 官方广告服务，通过 Facebook Login for Business 授权。',
       '核对所选广告账号及 ads_mcp_management、ads_read 或 ads_management 权限。',
       'Instagram 作品发布走独立的 Meta 内容发布 API。'],
   }],
 };
 const knownScope=['tweet.read','users.read','tweet.write','media.write','offline.access'];
 const writeScopes=['tweet.read','users.read','tweet.write'];
 const healthy=new Set(['BOUND','BOUND_IDLE','CONNECTED','BUSY']);
 const icons={
   go:'M3 8h9m-4-4 4 4-4 4', chevron:'m6 4 4 4-4 4',
   list:'M6 4h7M6 8h7m-7 4h7M3 4h.01M3 8h.01M3 12h.01',
   link:'M6 10 10 6m-3-2 1-1a3 3 0 0 1 4 4l-1 1m-2 4-1 1a3 3 0 0 1-4-4l1-1',
   external:'M8 3h5v5m0-5-6 6m4 0v4H3V5h4',
   refresh:'M13 8a5 5 0 1 0-1.5 3.5M13 3v5H8',
   check:'m3 8 3 3 7-7', close:'m4 4 8 8m0-8-8 8',
 };
 let data={directory:[],rows:[],reads:{}},loaded=false,loading=false;
 let douyinSelection='',douyinSettingsOpen=false;
 function el(tag,key,...args){
   const node=document.createElement(tag);if(key)ui.set(node,key,...args);return node;
 }
 function icon(name){
   const ns='http://www.w3.org/2000/svg';
   const svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
   svg.setAttribute('viewBox','0 0 16 16');svg.setAttribute('aria-hidden','true');
   path.setAttribute('d',icons[name]);path.setAttribute('fill','none');path.setAttribute('stroke','currentColor');
   path.setAttribute('stroke-width','1.5');path.setAttribute('stroke-linecap','round');path.setAttribute('stroke-linejoin','round');
   svg.append(path);return svg;
 }
 function decorateButton(node,key,glyph){
   node.classList.add('ob-button');node.replaceChildren(icon(glyph),el('span',key));
 }
 function button(key,glyph,action,short){
   const node=el('button');node.type='button';node.onclick=action;
   decorateButton(node,short||key,glyph);
   if(short)ui.attr(node,'aria-label',key);
   return node;
 }
 function capabilityButton(label,glyph,action,id){
   const trigger=button(label,glyph,action),face=el('span');
   trigger.dataset.focusKey=id+':capabilities';
   trigger.classList.add('ob-platform-capabilities');
   ui.attr(trigger,'aria-label',label);ui.attr(trigger,'title',label);
   face.className='ob-capability-face';
   trigger.lastElementChild.className='ob-capability-label';
   face.append(...trigger.childNodes);trigger.append(face);
   return trigger;
 }
 function timeLine(label,value){
   if(!Number.isFinite(value)||value<=0)return el('p',label,'—');
   const ts=new Date(value*1000);if(Number.isNaN(ts.valueOf()))return el('p',label,'—');
   return el('p',label,ts.toLocaleString(document.documentElement.lang,{dateStyle:'medium',timeStyle:'short'}));
 }
 function model(id){
   const adapter=data.directory.find(p=>p.id===id);
   const read=data.reads[id];
   const state=read?.state??(adapter?(loaded?'READ':'PENDING'):platforms.findIndex(p=>p[0]===id)<3&&!loaded?'PENDING':'UNSUPPORTED');
   const accounts=new Map();
   for(const row of data.rows){
     if(row.platform_id!==id||row.connection_id==='x-unavailable'||row.state==='DISCONNECTED')continue;
     const identity=row.account_id||row.connection_id,prior=accounts.get(identity);
     if(!prior||(!healthy.has(prior.state)&&healthy.has(row.state)))accounts.set(identity,row);
   }
   return {adapter,state,read,accounts:[...accounts.values()]};
 }
 function status(row){
   if(row.platform_id==='douyin')return '本机已绑定抖音身份';
   if(row.binding_provider==='WECHAT_THIRD_PARTY'){
     if(row.component_grant?.state==='STALE')return '绑定状态待更新';
     if(row.component_grant?.state==='REVOKED')return '公众号已撤销授权';
   }
   if(row.authorization?.state==='REFRESH_DUE')return '已绑定，获准发帖时自动续期';
   if(row.authorization?.state==='REFRESHING')return '已绑定，正在续期';
   if(row.authorization?.state==='REFRESH_UNKNOWN')return '续期结果待核，原绑定和回执仍保留';
   if(row.authorization?.state==='ACTION_REQUIRED'||row.error==='XHS_LOGIN_REQUIRED')return '需要重新授权';
   if(row.authorization?.state==='UNKNOWN')return 'OAuth 状态待核验';
   if(row.state==='ACTION_REQUIRED')return '需要处理';
   if(healthy.has(row.state))return row.platform_id==='xiaohongshu'?'浏览器会话已登记，登录待核验':'本机已绑定';
   return '连接状态待核验';
 }
 function accountLabel(row){
   return (row.platform_id===wechat&&wechatName(row))||row.presentation?.display_name||row.label||row.username||'';
 }
 function compactStatus(row,stale){
   if(stale)return ['上次记录','unknown'];
   if(row.platform_id==='douyin')return ['已绑定','ready'];
   if(row.binding_provider==='WECHAT_THIRD_PARTY'){
     if(row.component_grant?.state==='STALE')return ['绑定状态待更新','unknown'];
     if(row.component_grant?.state==='REVOKED')return ['已撤销授权','attention'];
   }
   if(row.authorization?.state==='REFRESH_DUE')return ['已绑定','ready'];
   if(row.authorization?.state==='REFRESHING')return ['正在续期','ready'];
   if(row.authorization?.state==='REFRESH_UNKNOWN')return ['续期待核','unknown'];
   if(row.authorization?.state==='ACTION_REQUIRED'||row.error==='XHS_LOGIN_REQUIRED')return ['待重连','attention'];
   if(row.state==='ACTION_REQUIRED')return ['需处理','attention'];
   if(row.authorization?.state==='UNKNOWN'||row.platform_id==='xiaohongshu'||!healthy.has(row.state))return ['待核验','unknown'];
   if(Array.isArray(row.authorization?.scopes)&&knownScope.some(scope=>!row.authorization.scopes.includes(scope)))return ['缺权限','attention'];
   return ['已绑定','ready'];
 }
 function account(row,stale){
   const node=el('article');node.className='ob-account';
   const image=avatar(row);image.setAttribute('aria-hidden','true');
   const action=el('button');action.type='button';action.className='ob-account-name';
   const [label,tone]=compactStatus(row,stale);
   action.toggleAttribute('data-binding-ready',tone==='ready'&&healthy.has(row.state)&&
     row.authorization?.state!=='REFRESHING');
   const display=accountLabel(row)||ui.format('账号名称待核验');
   action.dataset.oaHint=display+' · '+ui.format(label);
   action.append(image);
   const workspace=workspaces[row.platform_id];
   if(workspace){
     const sameName=model(row.platform_id).accounts.filter(item=>accountLabel(item)===accountLabel(row));
     const ordinal=sameName.length>1?' ('+(sameName.indexOf(row)+1)+')':'';
     action.setAttribute('aria-controls',workspace[0]);
     ui.attr(action,'aria-label',workspace[2],display+ordinal+' · '+ui.format(label));
     action.onclick=()=>void manage(row.platform_id,row);
   }else{
     action.setAttribute('aria-haspopup','dialog');
     ui.attr(action,'aria-label','查看账号 {0}',display+' · '+ui.format(label));
     action.onclick=()=>accountDetails(row,stale);
   }
   node.append(action);accountContext?.(node,action,row,action.onclick,stale);return node;
 }
 function appendAccountEvidence(node,row,stale){
   const auth=row.authorization?.state;
   node.append(el('p',stale?'上次记录 · {0}':status(row),ui.format(status(row))));
   if(Array.isArray(row.authorization?.scopes)){
     const missing=knownScope.filter(scope=>!row.authorization.scopes.includes(scope));
     if(missing.length)node.append(el('p','缺少权限：{0}',missing.join(', ')));
     if(auth==='RECORDED'&&!stale){
       const granted=new Set(row.authorization.scopes),checks=[
         ['读取帖子',['tweet.read','users.read']],['发布文字',writeScopes],
         ['发布带媒体帖子',[...writeScopes,'media.write']],
       ];
       const recorded=checks.filter(([,requirements])=>requirements.every(key=>granted.has(key)));
       if(recorded.length)node.append(el('p','已登记的授权能力：{0}',recorded.map(([key])=>ui.format(key)).join(' · ')));
       else if(!missing.length)node.append(el('p','所需 OAuth 权限已登记'));
     }else if(!missing.length)node.append(el('p','远端权限未核验'));
   }else node.append(el('p','权限待核验'));
   node.append(Number.isFinite(row.last_verified_at)?timeLine('最近远端核验：{0}',row.last_verified_at):el('p','最近远端核验：未记录'));
 }
 function accountDetails(row,stale){
   const node=el('div');
   const name=accountLabel(row);
   if(name)ui.raw($('obPlatformTitle'),name);else ui.set($('obPlatformTitle'),'账号名称待核验');
   if(row.platform_id==='x'&&row.username){
     const handle=el('p');handle.className='ob-details-meta';ui.raw(handle,'@'+row.username);node.append(handle);
   }
   appendAccountEvidence(node,row,stale);
   if(!stale){
     const actions=el('div');actions.className='ob-actions';
     const action=button('管理账号','go',()=>goToAccount(row), '管理');
     actions.append(action);
     if(row.binding_revision&&row.account_id&&(row.authorization?.state==='ACTION_REQUIRED'||
        row.error==='XHS_LOGIN_REQUIRED')){
       actions.append(button('重新授权','refresh',()=>goToAccount(row,true)));
     }
     node.append(actions);
   }
   $('obPlatformBody').replaceChildren(node);openDetails();
 }
 function goToAccount(row,reauthorize=false){
   dialog.close();void manage(row.platform_id,row,reauthorize);
 }
 function openDetails(){
   ui.raw($('obPlatformStatus'),'');
   if(!dialog.open)dialog.showModal();
   dialog.scrollTop=0;
   $('obPlatformClose').focus({preventScroll:true});
 }
 function showDouyinSettings(){
   douyinSettingsOpen=true;douyinVideoDesk.hide();paintDouyin();
   douyinSettingsBack.focus({preventScroll:true});
 }
 function chooseDouyin(connection){
   douyinSettingsOpen=false;
   douyinSelection=connection;selectDouyin(connection);paintDouyin();
 }
 function paintDouyin(){
   douyinRail.show(!$('wbDouyin').hidden);
   if($('wbDouyin').hidden)return;
   ui.set($('wbDouyinTitle'),douyinSelection?'抖音账号':'抖音');
   const {accounts,state,adapter}=model(douyin);
   const stale=state==='FAILED';
   const row=douyinSelection?accounts.find(item=>item.connection_id===douyinSelection):null;
   const focused=document.activeElement,focus=douyinList.contains(focused)?focused.dataset.connection:null;
   const scroll=douyinList.scrollTop,next=[];
   if(adapter?.douyin_login_supported&&loaded&&!stale)next.push(douyinBind);
   if(stale||!loaded||!accounts.length){
     ui.set(douyinEmpty,stale?'账号读取失败':!loaded?'正在读取账号…':'尚未绑定抖音账号');
     next.push(douyinEmpty);
   }
   const records=new Map();
   for(const item of accounts){
     const [label,tone]=compactStatus(item,stale),accountName=accountLabel(item);
     const display=accounts.some(other=>other!==item&&accountLabel(other)===accountName)&&item.masked_open_id?
       (accountName||ui.format('账号名称待核验'))+' · '+item.masked_open_id:accountName;
     const signature=JSON.stringify([item,display,label,tone,stale]);
     const saved=douyinCards.get(item.connection_id);
     let record=saved?.signature===signature?saved:null;
     if(!record){
       const name=el('strong');
       if(display)ui.raw(name,display);else ui.set(name,'账号名称待核验');
       const stateLabel=el('small',label);stateLabel.className='status';stateLabel.dataset.tone=tone;
       const copy=el('span');copy.className='oa-account-copy';copy.append(name,stateLabel);
       const account=el('div');account.className='account oa-account-jelly';
       const pick=el('button');pick.type='button';pick.className='account-select ob-douyin-choice';pick.dataset.connection=item.connection_id;
       pick.setAttribute('aria-label',name.textContent);pick.setAttribute('aria-controls','obDouyinDetails');
       const image=avatar(item);image.setAttribute('aria-hidden','true');pick.append(image,copy);
       pick.onclick=()=>chooseDouyin(item.connection_id);
       const more=el('button');more.type='button';more.className='oa-account-more';
       more.setAttribute('aria-haspopup','menu');more.setAttribute('aria-expanded','false');
       ui.attr(more,'aria-label','{0} 的更多操作',display||name.textContent);
       account.append(pick,more);accountContext?.(account,pick,item,pick.onclick,stale,more);
       record={signature,account,pick};
     }
     const selected=row===item;
     record.account.classList.toggle('is-selected',selected);
     for(const attribute of ['aria-current','aria-pressed']){
       if(record.pick.getAttribute(attribute)!==String(selected))record.pick.setAttribute(attribute,String(selected));
     }
     records.set(item.connection_id,record);next.push(record.account);
   }
   OAUpdateRailChildren(douyinList,next);
   douyinCards=records;douyinList.scrollTop=scroll;
   if(focus&&!focused.isConnected)records.get(focus)?.pick.focus({preventScroll:true});
   douyinIdentity.replaceChildren(el('h3','账号身份'));
   if(row){
     const identity=el('div'),display=el('strong');
     identity.className='ob-douyin-identity';
     if(accountLabel(row))ui.raw(display,accountLabel(row));
     else ui.set(display,'账号名称待核验');
     identity.append(avatar(row),display);
     douyinIdentity.append(identity,el('p',stale?'上次记录 · {0}':status(row),ui.format(status(row))),
       el('p','本应用 OpenID：{0}',row.masked_open_id||'—'),
       timeLine('最近远端核验：{0}',row.last_verified_at));
   }else if(douyinSelection&&loaded)douyinIdentity.append(el('p','当前工作区没有此抖音账号。'));
   else douyinIdentity.append(el('p',!loaded?'正在读取账号…':accounts.length?'从左侧选择抖音账号。':'尚未绑定抖音账号。'));
   if(adapter?.douyin_login_supported&&loaded&&!stale){
     const action=button(row?'核验本号授权':'绑定抖音账号','link',
       event=>row?void callDouyin('BEGIN_PROFILE',{connection_id:row.connection_id}):beginDouyin(event));
     const controls=el('div');controls.className='ob-actions';controls.append(action);
     if(row){
       const connect=button('接通官网工作台','link',async()=>{
         try{
           const reply=await douyinVideoAction('CONNECT_STUDIO',{connection_id:row.connection_id});
           ui.set(douyinAuthMessage,reply.status==='ACTIVE'?'官网工作台已连接。':
            reply.status==='AUTHORIZATION_REQUIRED'?'先核验本号官方授权，再接通官网工作台。':'官网工作台暂未就绪。');
         }catch(_){ui.set(douyinAuthMessage,'暂时无法确认官网工作台状态。');}
       });
       const analytics=button('授权账号和作品数据','link',async()=>{
         try{
           const reply=await douyinVideoAction('GRANT_DATA',{connection_id:row.connection_id});
           if(!reply.authorize_url){ui.set(douyinAuthMessage,'当前无可用的官网数据授权入口。');return;}
           const url=new URL(reply.authorize_url);
           if(url.origin!=='https://www.readysteadysound.com'||url.pathname!=='/jiusera/api/oauth/douyin/studio/grant/authorize'||
              !/^[A-Za-z0-9_-]{43}$/.test(url.searchParams.get('transaction')||''))throw Error('INVALID_GRANT_LINK');
           await openLink(url.href);
           ui.set(douyinAuthMessage,'请在官方授权页完成本号核对。');
         }catch(_){ui.set(douyinAuthMessage,'暂时无法打开官方数据授权页。');}
       });
       controls.append(connect,analytics);
     }
     const ownsReceipt=!douyinAuthTarget||douyinAuthTarget===douyinSelection;
     if(douyinAuthorizing&&ownsReceipt){
       controls.append(button('核对授权结果','check',()=>void callDouyin('STATUS')));
       if(!douyinSaved)controls.append(button('取消授权','close',()=>void callDouyin('CANCEL')));
     }
     for(const child of controls.children)child.disabled=douyinAuthBusy;
     action.disabled=douyinAuthBusy||douyinAuthorizing;
     douyinIdentity.append(controls);
     if(ownsReceipt)douyinIdentity.append(douyinAuthMessage);
   }
   setDouyinPostTarget(douyinSettingsOpen&&!stale?row:null);
   for(const panel of [douyinIdentity,douyinCapabilities,douyinMcp,douyinSettingsBack])panel.hidden=!douyinSettingsOpen;
   douyinVideoDesk.node.hidden=douyinSettingsOpen;
   if(!douyinSettingsOpen)douyinVideoDesk.show(stale?null:row);
   railName.setAttribute('aria-current',!douyinSelection&&!douyinSettingsOpen?'page':'false');
   ui.set(douyinProfileState,row?.presentation?.avatar&&accountLabel(row)?'已读回抖音公开资料':'待读取公开资料');
 }
 function details(item){
   const [id,name,official,implementation,requirements]=item,current=model(id);
   ui.set($('obPlatformTitle'),name);
   const body=$('obPlatformBody');body.replaceChildren();
   const capabilities=el('section');capabilities.className='ob-more';
   capabilities.append(el('h3','平台能力与账号条件'),el('p',official),
     el('p',implementation&&current.adapter?implementation:'本机尚无接入适配器'),el('p',requirements));
   if(current.state==='FAILED')capabilities.append(el('p','账号读取失败'));
   if(current.read?.read_at)capabilities.append(timeLine('本机清单读取：{0}',current.read.read_at));
   body.append(capabilities);
   for(const service of mcpServices[id]||[])body.append(serviceSection(service));
   const actions=el('div');actions.className='ob-actions';
   if(current.adapter&&current.state!=='FAILED'){
     actions.append(button('前往账号管理','go',()=>{
       dialog.close();
       void manage(id);
     },'账号管理'));
   }
   for(const [label,url] of links[id])actions.append(button(label,'external',async()=>{
     try{await openLink(url);ui.raw($('obPlatformStatus'),'');}
     catch(_){ui.set($('obPlatformStatus'),'当前宿主无法打开链接，请从平台官方入口访问。');}
   }));
   body.append(actions);openDetails();
 }
 function serviceSection(service){
   const section=el('section');section.className='ob-service';section.dataset.service=service.id;
   section.append(el('h3',service.name),el('p',service.scope));
   const instructions=el('section');instructions.className='ob-more';
   const steps=el('ol');for(const step of service.steps)steps.append(el('li',step));
   instructions.append(el('h4','接入步骤'),steps,el('p','授权后只读验证：{0}',ui.format(service.verification)));
   const status=el('p','待通过官方授权');status.className='help';status.setAttribute('role','status');section.append(status);
   const endpointStatus=el('p');endpointStatus.className='help';endpointStatus.setAttribute('role','status');
   const probeTime=el('div');section.append(endpointStatus,probeTime);
   const actions=el('div');actions.className='ob-actions';
   actions.append(button('官方接入指南','external',async()=>{
     try{await openLink(service.guide);}catch(_){ui.set(status,'当前宿主无法打开链接，请从平台官方入口访问。');}
   },'官方指南'));
   if(service.endpoint){
     const probe=button('检查官方端点','refresh',async()=>{
       const labels={AUTH_REQUIRED:'官方端点要求授权',REFUSED:'官方端点拒绝本次检查',RATE_LIMITED:'官方端点限流',
         REACHABLE:'官方端点有响应，授权状态待核验',UNAVAILABLE:'暂时无法确认官方端点'};
       probe.disabled=true;ui.set(endpointStatus,'正在检查官方端点…');
       try{
         const result=await checkService(service.id);
         if(result?.service===service.id&&result.verification==='PUBLIC_ENDPOINT_ONLY'&&labels[result.state]){
           ui.set(endpointStatus,labels[result.state]);probeTime.replaceChildren(timeLine('本次检查：{0}',result.checked_at));
         }else ui.set(endpointStatus,'暂时无法确认官方端点');
       }catch(_){ui.set(endpointStatus,'暂时无法确认官方端点');}
       finally{probe.disabled=false;}
     },'查端点');
     actions.append(probe);
   }
   actions.append(button('在 Codex 接续授权','link',async event=>{
     const action=event.currentTarget;action.disabled=true;
     const parts=[ui.format('继续配置 {0}，官方指南 {1}。',[service.name,service.guide]),
       service.endpoint?ui.format('已核对的公开端点是 {0}。',[service.endpoint]):ui.format('请在官方文档核对当前服务端点。'),
       ui.format(service.verification),
       ui.format('先确认宿主支持及已有配置，使用官方授权页面，凭据只留在受管客户端。授权完成后只验证工具目录或已授权范围内的只读账号。请分别回报成功、待授权、取消、拒绝或过期；不要调用发表、投放或其他写入工具。')];
     try{await handoff(parts.join(' '));ui.set(status,'已交给 Codex 核对，等待官方授权结果。');}
     catch(_){ui.set(status,'当前宿主无法接续，请打开官方接入指南。');}
     finally{action.disabled=false;}
   },'接续授权'));
   actions.append(button('在 Codex 只读核验','check',async event=>{
     const action=event.currentTarget;action.disabled=true;
     const parts=[ui.format('只读核验已授权的 {0}。官方指南 {1}。',[service.name,service.guide]),
       ui.format(service.verification),
       ui.format('这次只检查现有连接。缺授权、取消、拒绝、过期或宿主无法发现时，请如实回报，不新建连接或发起写入。')];
     try{await handoff(parts.join(' '));ui.set(status,'只读请求已交给 Codex，等待结果。');}
     catch(_){ui.set(status,'当前宿主无法接续，请打开官方接入指南。');}
     finally{action.disabled=false;}
   },'只读核验'));
   section.append(actions,instructions);return section;
 }
 function paint(){
   $('openAhoyBoardRefresh').disabled=loading;
   $('openAhoyBoardRefresh').setAttribute('aria-busy',String(loading));
   const scroll=board.scrollTop,columns=[];
   const focused=board.contains(document.activeElement)?document.activeElement:null;
   const focusKey=focused?.dataset.focusKey;
   for(const item of platforms){
     const [id,name]=item,current=model(id);
     const workspace=workspaces[id];
     const section=el('section');section.className='ob-column';section.dataset.platform=id;section.dataset.read=current.state;
     if(workspace)section.classList.add('ob-workspace-column');
     const header=el('header');header.className='ob-column-head';
     const title=el('h2');title.id='ob-title-'+id;title.className='ob-title';ui.attr(title,'aria-label',name);
     const entry=el('button');entry.type='button';entry.className='ob-platform-entry';
     entry.dataset.focusKey=id+':details';
     if(workspace||Object.hasOwn(OAPlatformInfoNames,id)){
       entry.setAttribute('aria-controls',workspace?.[0]||'wbPlatformInfo');entry.onclick=()=>void manage(id);
     }else{
       entry.setAttribute('aria-haspopup','dialog');
       entry.setAttribute('aria-controls','obPlatformDetails');entry.onclick=()=>details(item);
     }
     decorate(entry,id,name,id==='tiktok'?undefined:'board');entry.lastElementChild.hidden=true;
     ui.attr(entry,'aria-label',workspace?workspace[1]:name);
     ui.attr(entry,'title',workspace?workspace[1]:name);
     title.append(entry);
     section.setAttribute('aria-labelledby',title.id);header.append(title);
     if(id===wechat||id==='x'){
       header.append(capabilityButton('能力检测','go',()=>void detect(id),id));
     }else if(item[2]&&Object.hasOwn(OAPlatformInfoNames,id)){
       header.append(capabilityButton('平台能力与接入','list',()=>details(item),id));
     }
     section.append(header);
     if(current.accounts.length){
       const list=el('div');list.className='ob-accounts';
       for(const row of current.accounts){
         const line=account(row,current.state==='FAILED');
         line.querySelector('button').dataset.focusKey=id+':'+row.connection_id;
         list.append(line);
       }
       section.append(list);
     }
     columns.push(section);
   }
   board.replaceChildren(...columns);board.scrollTop=scroll;
   if(focusKey)[...board.querySelectorAll('button[data-focus-key]')].find(node=>node.dataset.focusKey===focusKey)?.focus({preventScroll:true});
 }
 board.addEventListener('keydown',event=>{
   if(event.target!==board||!['Home','End'].includes(event.key))return;
   event.preventDefault();
   board.scrollTop=event.key==='Home'?0:board.scrollHeight;
 });
 ui.attr(board,'aria-label','发布平台');
 decorateButton($('obPlatformClose'),'关闭','close');
 decorateButton($('openAhoyBoardRefresh'),'刷新连接状态','refresh');
 ui.attr($('openAhoyBoardRefresh'),'aria-label','刷新连接状态');
 ui.attr($('openAhoyBoardRefresh'),'title','刷新连接状态');
 $('obPlatformClose').onclick=()=>dialog.close();
 $('openAhoyBoardRefresh').onclick=()=>void reload();
 const douyinRailRoot=el('aside');douyinRailRoot.className='oa-account-rail';douyinRailRoot.id='douyinAccountRail';
 ui.attr(douyinRailRoot,'aria-label','抖音账号');
 const railTools=el('div');railTools.className='oa-account-rail-tools';
 const railName=el('button');railName.type='button';railName.className='oa-account-rail-name oa-platform-rail-return';
 OAPlatformBranding.decorate(railName,douyin,'抖音',ui,'rail');
 ui.attr(railName,'aria-label','抖音平台首页');ui.attr(railName,'title','抖音平台首页');
 railName.onclick=()=>chooseDouyin('');
 const railToggle=el('button');railToggle.className='oa-account-rail-toggle';railToggle.type='button';
 railToggle.setAttribute('aria-controls','douyinAccountList');railToggle.setAttribute('aria-expanded','false');
 railToggle.hidden=true;railToggle.setAttribute('aria-label','展开账号列表');railToggle.append(icon('chevron'));
 railTools.append(railName,railToggle);
 const railPanel=el('div');railPanel.className='oa-account-rail-panel';
 douyinList.className='oa-account-rail-list';douyinList.id='douyinAccountList';
 railPanel.append(douyinList);
 douyinRailRoot.append(railTools,railPanel);
 const douyinRail=OAAccountRail(douyinRailRoot,railToggle,ui);
 let douyinCards=new Map();
 const douyinEmpty=el('p');douyinEmpty.className='empty';
 const douyinBind=el('button');douyinBind.className='dy-add-account';OAAccountBindButton(douyinBind,'绑定抖音账号',ui);
 douyinBind.onclick=event=>{chooseDouyin('');showDouyinSettings();beginDouyin(event);};
 douyinMain.className='ob-douyin-main';douyinMain.id='obDouyinDetails';
 douyinIdentity.className='ob-douyin-panel';
 const douyinCapabilities=el('section');
 douyinCapabilities.className='ob-douyin-panel';
 const capabilityList=el('dl');
 const douyinProfileState=el('dd','待读取公开资料');
 capabilityList.append(el('dt','昵称与头像'),douyinProfileState);
 for(const [feature,state] of [['作品与统计','需要对应数据权限'],['内容投稿','用抖音 App 扫码，核对后确认发表']])
   capabilityList.append(el('dt',feature),el('dd',state));
 const docFeedback=el('p');docFeedback.setAttribute('role','status');docFeedback.hidden=true;
 const accessLinks=el('div');accessLinks.className='ob-actions';
 for(const [label,url] of [...links[douyin].slice(0,2),['抖音 MCP 官方指南',mcpServices[douyin][0].guide]])accessLinks.append(button(label,'external',async()=>{
   try{await openLink(url);docFeedback.hidden=true;}
   catch(_){ui.set(docFeedback,'当前宿主无法打开链接，请从平台官方入口访问。');docFeedback.hidden=false;}
 }));
 douyinCapabilities.append(el('h3','平台能力与账号条件'),capabilityList,accessLinks,docFeedback);
 const douyinMcp=el('section');douyinMcp.className='ob-douyin-panel';
 douyinMcp.append(el('h3','抖音 MCP 接入与只读核验'),serviceSection(mcpServices[douyin][0]));
 let douyinAuthBusy=false,douyinAuthorizing=false,douyinAuthActive=false,douyinAuthPoll;
 let douyinAuthReceipt='',douyinAuthTarget='',douyinAuthExpiry=0,douyinAuthErrors=0,douyinAuthSeen=false,douyinSaved='';
 const douyinAuthMessage=el('p');douyinAuthMessage.setAttribute('role','status');
 function scheduleDouyinAuth(delay){
   clearTimeout(douyinAuthPoll);
   if(douyinAuthActive&&!document.hidden&&!douyinAuthBusy)
     douyinAuthPoll=setTimeout(()=>void callDouyin('STATUS'),delay);
 }
 function returnedToDouyin(){
   if(douyinAuthActive&&!document.hidden&&(!douyinAuthSeen||douyinAuthorizing))
     scheduleDouyinAuth(100);
 }
 addEventListener('focus',returnedToDouyin);
 document.addEventListener('visibilitychange',()=>{
   if(document.hidden)clearTimeout(douyinAuthPoll);
   else returnedToDouyin();
 });
 function beginDouyin(event){
   if(douyinAuthBusy||douyinAuthorizing)return;
   let popup=null;
   if(event?.isTrusted){
     try{popup=window.open('about:blank','_blank','popup');}catch(_){}
   }
   void callDouyin('BEGIN',{close_on_saved:true},popup);
 }
 async function callDouyin(operation,args={},popup=null){
   if(douyinAuthBusy)return;
   const starting=operation==='BEGIN'||operation==='BEGIN_PROFILE';
   clearTimeout(douyinAuthPoll);
   douyinAuthBusy=true;paintDouyin();
   try{
     const reply=await douyinAction(operation,!starting&&douyinAuthReceipt?{receipt_id:douyinAuthReceipt}:args);
     if(!reply?.status)throw Error('DOUYIN_BINDING_READ');
     douyinAuthSeen=true;douyinAuthErrors=reply.read_unavailable||reply.status==='SAVED_PENDING_CONFIRMATION'?douyinAuthErrors+1:0;
     douyinAuthorizing=['PENDING','SAVED_PENDING_CONFIRMATION'].includes(reply.status);
     if(douyinAuthorizing){
       douyinAuthReceipt=reply.receipt_id||douyinAuthReceipt;
       douyinAuthTarget=reply.target_connection_id||args.connection_id||'';
       douyinAuthExpiry=reply.expires_at;
       if(reply.status==='SAVED_PENDING_CONFIRMATION'){
         const cid=reply.connection_id;
         if(douyinSaved!==cid){douyinSaved=cid;await refreshDouyin();}
         ui.set(douyinAuthMessage,'抖音账号已保存，返回页关闭状态暂未确认。');
       }else ui.set(douyinAuthMessage,reply.read_unavailable?
         '暂未读到原授权结果，已打开的抖音页可以继续。':'请在抖音官方页确认账号，完成后这里会自动核对。');
       if(starting&&reply.authorization_url&&douyinAuthActive){
         const link=new URL(reply.authorization_url);
         if(link.origin!=='https://www.readysteadysound.com'||link.pathname!=='/jiusera/api/oauth/douyin/authorize'||
            !/^[A-Za-z0-9_-]{43}$/.test(link.searchParams.get('transaction')||''))throw Error('INVALID_LINK');
         if(popup&&!popup.closed){
           try{popup.location.replace(link.href);popup=null;return;}
           catch(_){popup.close();popup=null;}
         }
         void openLink(link.href).catch(()=>{
           if(douyinAuthorizing)ui.set(douyinAuthMessage,'未能打开抖音官方页。可继续已打开的授权页，或取消本次授权后重试。');
         });
       }
     }else if(['BOUND','PROFILE_UPDATED','PROFILE_PARTIAL','PROFILE_UNAVAILABLE'].includes(reply.status)){
       ui.set(douyinAuthMessage,reply.status==='PROFILE_UNAVAILABLE'?'账号已核对，抖音未提供昵称和头像。':
         reply.status==='PROFILE_PARTIAL'?'账号已核对，抖音仅返回部分资料。':'已核对抖音账号。');
       if(douyinSaved!==reply.connection_id)await refreshDouyin();
     }else {
       const messages={IDLE:'',RECEIPT_MISMATCH:'本页的原授权已结束。请回到发起授权的账号。',
         BINDING_STORAGE_UNAVAILABLE:'暂时无法读取授权记录。请检查本机钥匙串后再试。',
         ACCOUNT_MISMATCH:'授权的是另一个抖音账号，原绑定仍保留。',
         DENIED:'此次授权未通过。',EXPIRED:'授权已过期，请重新核验本号。',CANCELLED:'已取消此次授权。',
         PROFILE_TARGET_NOT_ALLOWED:'官网目前未给所选抖音账号开放资料核验。',PENDING_OTHER:'另一笔授权仍在等待确认。'};
       ui.set(douyinAuthMessage,messages[reply.status]??'暂时无法核对授权，请查回原授权结果。');
       if(reply.status==='IDLE'&&douyinAuthReceipt)await refreshDouyin();
     }
   }catch(_){
     douyinAuthErrors++;
     ui.set(douyinAuthMessage,'暂时未读到原授权结果。已打开的授权页可以继续。');
   }finally{
     douyinAuthBusy=false;
     if(popup&&!popup.closed)popup.close();
     if(!douyinAuthorizing){douyinAuthReceipt='';douyinAuthExpiry=0;douyinSaved='';}
     paintDouyin();
     const remaining=douyinAuthExpiry*1000-Date.now();
     if(douyinAuthorizing&&remaining>=-1000)
       scheduleDouyinAuth(Math.min(Math.max(100,remaining+100),
         douyinAuthErrors?Math.min(30000,2500*2**Math.min(4,douyinAuthErrors)):2500));
   }
 }
 const douyinPost=el('section');douyinPost.className='ob-douyin-panel ob-douyin-post';douyinPost.hidden=true;
 const sourceLabel=el('label');sourceLabel.append(el('span','选择要投稿的 MP4'));
 const postFile=el('input');postFile.type='file';postFile.accept='video/mp4,.mp4';sourceLabel.append(postFile);
 const postTarget=el('p'),postStatus=el('p');postStatus.setAttribute('role','status');
 const postCode=el('div');postCode.className='ob-douyin-code';
 const postActions=el('div');postActions.className='ob-actions';
 const prepareCode=button('生成投稿二维码','go',()=>void requestCode(true));
 const restoreCode=button('查回原扫码','refresh',()=>void requestCode(false));
 postActions.append(prepareCode,restoreCode);
 douyinPost.append(el('h3','网页投稿'),postTarget,
   el('p','本次联调使用官网预置的样片。选取原文件后，会核对它与官网样片是否一致。'),
   sourceLabel,postActions,postStatus,postCode);
 let postConnection='',postSequence=0,postMedia=null,postBusy=false,postExpiry;
 function postButtons(){
   prepareCode.disabled=restoreCode.disabled=!postMedia||postBusy;
   postFile.disabled=postBusy;
 }
 function clearCode(){
   clearTimeout(postExpiry);postCode.replaceChildren();
 }
 function setDouyinPostTarget(row){
   const target=row?.connection_id||'';
   douyinPost.hidden=!target;
   if(target)ui.set(postTarget,'预期账号：{0}',accountLabel(row)||row.masked_open_id);
   if(target===postConnection)return;
   postConnection=target;postSequence++;postMedia=null;postBusy=false;
   postFile.value='';clearCode();ui.raw(postStatus,'');postButtons();
 }
 postFile.onchange=async()=>{
   const sequence=++postSequence,file=postFile.files?.[0],connection=postConnection;
   postMedia=null;clearCode();postButtons();ui.raw(postStatus,'');
   if(!file||!connection)return;
   if(!/\.mp4$/i.test(file.name)||file.size<12||file.size>128*1024*1024){
     ui.set(postStatus,'请选择符合条件的 MP4 文件。');return;
   }
   ui.set(postStatus,'正在核对样片…');
   try{
     const bytes=new Uint8Array(await file.arrayBuffer());
     if(String.fromCharCode(...bytes.slice(4,8))!=='ftyp')throw Error('MP4');
     const digest=await crypto.subtle.digest('SHA-256',bytes);
     const media={format:'mp4',bytes:file.size,sha256:[...new Uint8Array(digest)].map(n=>n.toString(16).padStart(2,'0')).join('')};
     if(sequence!==postSequence)return;
     const result=await douyinAction('CHECK_POST',{connection_id:connection,media});
     if(sequence!==postSequence)return;
     if(result.status!=='PREFLIGHT_OK'||result.media_sha256!==media.sha256)throw Error('PREFLIGHT');
     postMedia=media;postButtons();ui.set(postStatus,'已完成本机预检，可准备二维码。');
   }catch(_){if(sequence===postSequence)ui.set(postStatus,'样片预检未通过，请重新选择原 MP4。');}
 };
 async function requestCode(prepare){
   if(postBusy||!postMedia||!postConnection)return;
   const sequence=postSequence;
   postBusy=true;postButtons();clearCode();
   ui.set(postStatus,prepare?'正在准备扫码…':'正在查回原扫码…');
   try{
     const response=await douyinAction(prepare?'H5_PREPARE':'H5_STATUS',
       {connection_id:postConnection,media:postMedia,...(prepare?{confirm:true}:{})});
     if(sequence!==postSequence)return;
     if(response.status==='SCAN_READY'&&response.publication==='UNVERIFIED'&&
       /^data:image\/png;base64,iVBORw0KGgo[A-Za-z0-9+/=]+$/.test(response.qr_image||'')&&
       Number.isInteger(response.expires_at)&&response.expires_at*1000>Date.now()){
       const qr=el('img');ui.attr(qr,'alt','抖音投稿二维码');qr.src=response.qr_image;
       postCode.append(qr,timeLine('扫码截止：{0}',response.expires_at));
       ui.set(postStatus,'用抖音 App 扫码。核对手机账号和原视频，再在手机确认发表。发表结果待确认。');
       postExpiry=setTimeout(()=>{clearCode();ui.set(postStatus,'原二维码已过期，发表结果仍待确认。');},
         Math.min(response.expires_at*1000-Date.now(),3600000));
     }else{
       const messages={AUTHORIZATION_REQUIRED:'请先核验上方所选抖音账号的官方授权，再准备二维码。',
         PROOF_UNAVAILABLE:'当前无法访问原凭据。请恢复本机钥匙串访问后查回原扫码。',
         NOT_PREPARED:'当前没有这份原片的扫码记录。',
         STAGE_UNAVAILABLE:'本片不在当前试点，或官网投稿入口尚未就绪。',
         STAGE_OCCUPIED:'当前试点已有另一笔扫码记录，请沿原稿查回。',
         STAGE_CHANGED:'官网试点配置已变化，请保留原记录。',
         PROVIDER_UNAVAILABLE:'抖音未返回本次取票结果。请沿原片查回。',
         QR_UNAVAILABLE:'未能绘制二维码。请查回原扫码。',
         EXPIRED:'原二维码已过期，发表结果仍待确认。',
         RESULT_UNKNOWN:'扫码状态暂不可核实，请查回原扫码。'};
       ui.set(postStatus,messages[response.status]||'暂时未能确认原扫码状态。');
     }
   }catch(_){if(sequence===postSequence)ui.set(postStatus,'暂时无法读取此次结果，请查回原扫码。');}
   finally{if(sequence===postSequence){postBusy=false;postButtons();}}
 }
 postButtons();
 const douyinVideoDesk=OADouyinVideoDesk({ui,action:douyinVideoAction,showcase:douyinShowcase,avatar,accountLabel,openLink,
   settings:showDouyinSettings});
 const douyinSettingsBack=button('返回主页','go',()=>{douyinSettingsOpen=false;paintDouyin();});
 douyinSettingsBack.hidden=true;
 douyinMain.append(douyinVideoDesk.node,douyinSettingsBack,douyinIdentity,douyinPost,douyinCapabilities,douyinMcp);douyinPage.append(douyinRailRoot,douyinMain);
 ui.onChange(()=>{if(loaded)paint();paintDouyin();});
 paint();
 const infoMark=$('platformInfoMark'),infoTitle=$('wbPlatformInfoTitle'),infoStatus=$('platformInfoStatus');
 const infoOfficial=$('platformInfoOfficial');
 let infoPlatform='';
 infoMark.onclick=()=>infoTitle.focus({preventScroll:true});
 infoOfficial.onclick=async()=>{
   const id=infoPlatform;
   if(!Object.hasOwn(OAPlatformInfoNames,id))return;
   ui.raw(infoStatus,'');
   try{await openLink(links[id][0][1]);}
   catch(_){if(infoPlatform===id)ui.set(infoStatus,'当前宿主无法打开链接，请从平台官方入口访问。');}
 };
 return {
   navigationDirectory(directory){
     const registered=new Map(directory.map(item=>[item.id,item]));
     return platforms.map(([id,name])=>({id,name:registered.get(id)?.name||name,
       navigable:Object.hasOwn(OAPlatformInfoNames,id)||Object.hasOwn(workspaces,id)}));
   },
   showPlatformInfo(id){
     if(infoPlatform===id)return;
     infoPlatform=id;ui.raw(infoStatus,'');
     if(!Object.hasOwn(OAPlatformInfoNames,id))return;
     const name=OAPlatformInfoNames[id];
     decorate(infoMark,id,name,'rail');
     ui.attr(infoMark,'aria-label','{0} 平台首页',name);ui.attr(infoMark,'title','{0} 平台首页',name);
     ui.set(infoTitle,name);
   },
   workspaceDirectory(directory){
     return platforms.filter(([id])=>workspaces[id]).flatMap(([id,name])=>{
       const item=directory.find(candidate=>candidate.id===id);
       if(item)return [item];
       return id===douyin?[{id,name,binding_supported:false}]:[];
     });
   },
   readState(id){return model(id).state;},
   connectionState(row){return compactStatus(row,model(row.platform_id).state==='FAILED');},
   paintAccountEvidence(node,row){
     node.replaceChildren();node.hidden=!row;
     if(row)appendAccountEvidence(node,row,model(row.platform_id).state==='FAILED');
   },
   showDouyin(connection){
     const entering=!douyinAuthActive;
     douyinAuthActive=true;douyinSettingsOpen=false;douyinSelection=connection;paintDouyin();
     if(entering){douyinAuthSeen=false;returnedToDouyin();}
   },
   showDouyinSettings,
   isDouyinOverview:()=>!douyinSelection&&!douyinSettingsOpen,
   hideDouyin(){
     douyinRail.show(false);setDouyinPostTarget(null);douyinVideoDesk.hide();douyinSettingsOpen=false;
     douyinAuthActive=false;clearTimeout(douyinAuthPoll);
   },
   focusAccount(id,connection){
     const column=[...board.children].find(node=>node.dataset.platform===id);
     const focusKey=connection?id+':'+connection:id+':details';
     const target=[...column?.querySelectorAll('button[data-focus-key]')||[]].find(node=>node.dataset.focusKey===focusKey);
     (target?.getClientRects().length?target:column?.querySelector('button.ob-platform-entry'))?.focus();
   },
   loading(){loading=true;$('openAhoyBoardRefresh').disabled=true;$('openAhoyBoardRefresh').setAttribute('aria-busy','true');},
   update(directory,rows,reads){
     const incoming=Object.fromEntries(directory.map(({id})=>[id,{
       state:reads?.[id]?.state==='FAILED'?'FAILED':'READ',read_at:reads?.[id]?.read_at
     }]));
     const failed=Object.keys(incoming).filter(id=>incoming[id].state==='FAILED');
     for(const id of failed)incoming[id].read_at=data.reads[id]?.read_at;
     data={directory,rows:[...rows.filter(row=>!failed.includes(row.platform_id)),
       ...data.rows.filter(row=>failed.includes(row.platform_id))],reads:incoming};
     loaded=true;loading=false;paint();paintDouyin();
   },
   waiting(){loading=false;paint();paintDouyin();},
   failed(){
     const ids=new Set([...Object.keys(workspaces),...data.directory.map(({id})=>id)]);
     data.reads=Object.fromEntries([...ids].map(id=>[id,{state:'FAILED',read_at:data.reads[id]?.read_at}]));
     loading=false;paint();paintDouyin();
   }
 };
}
'''
