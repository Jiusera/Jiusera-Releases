"""Viewport layout for the native WeChat workspace."""
STYLE = """
html:has(body.oa-wechat-view),body.oa-wechat-view{overflow:hidden}
body.oa-management.oa-native.oa-wechat-view .oa-shell {
 display:grid;height:100dvh;min-height:0;grid-template:minmax(0,1fr)/minmax(0,1fr);overflow:hidden
}
body.oa-management.oa-native.oa-platform-view.oa-wechat-view .oa-shell{padding-block-start:0}
body.oa-management.oa-native.oa-wechat-view .oa-sidebar {
 display:none
}
body.oa-management.oa-native.oa-wechat-view .oa-content {
 height:100%;min-height:0;min-width:0;max-width:none;overflow:hidden;
 --wx-list-inset:7px;
 --wx-content-top:var(--wb-top);
 padding:calc(var(--wx-content-top) - var(--wx-list-inset)) max(50px,2.2vw) var(--wb-dock,64px) clamp(12px,2.2vw,32px)
}
.oa-native.oa-wechat-view #nativeWorkspace:not([hidden]) {
 display:flex;flex-direction:column;height:100%;min-height:0;min-width:0;overflow:hidden
}
.oa-native.oa-wechat-view #nativeWorkspace > .oa-footer{display:none}
.oa-management.oa-native.oa-wechat-view #nativeWorkspace>.oa-account-header,
.oa-native.oa-wechat-view #wechatAccountPicker .oa-list-head{display:none}
.oa-management.oa-native.oa-wechat-view #wbSideActions{height:200px}
.oa-native.oa-wechat-view:has(#inlineBinding:not([hidden])) #wechatWorkspaceNavigation{display:none}
#wbWechatTools{position:relative;display:grid;align-content:center;pointer-events:none}
#wbWechatTools[hidden],#wbWechatTools [hidden]{display:none}
.oa-management.oa-native #wbWechatTools :is(#wechatWorkspaceBack,.actions,#accountTools):not([hidden]){
 display:contents
}
.oa-management.oa-native #wbWechatTools .oa-more-settings{position:relative;margin:0}
.oa-management.oa-native #wbWechatTools :is(#wechatBack,#refresh,#showAdd,.oa-more-settings>summary){
 display:grid;place-items:center;width:44px;height:44px;min-height:44px;min-width:0;
 margin:0;padding:0;border:0;border-radius:0;background:transparent;color:var(--wb-ink);
 box-shadow:none;pointer-events:auto;list-style:none
}
.oa-management.oa-native #wbWechatTools :is(#wechatBack,#refresh,#showAdd,.oa-more-settings>summary):hover:not(:disabled){
 color:var(--wb-active);background:transparent;box-shadow:none
}
#wbWechatTools .oa-more-settings>summary::-webkit-details-marker,
#wbWechatTools .oa-more-settings>summary::after{display:none}
#wbWechatTools :is(#wechatBack,#refresh,#showAdd,.oa-more-settings>summary)>span{display:none}
#wbWechatTools .oa-icon{width:17px;height:17px}
#wbWechatTools #wechatBack .oa-icon{transform:rotate(180deg)}
#wbWechatTools .oa-more-popover{pointer-events:auto}
#wbWechatTools .oa-more-settings:not([open])>.oa-more-popover{display:none}
#wbWechatTools .oa-more-popover:not([popover]){
 inset-inline:auto calc(100% + 5px);inset-block-start:0
}
.oa-native.oa-wechat-view #wechatAccountPicker{flex:none;min-width:0;min-height:0;margin:0 0 5px}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel{
 display:flex;flex-direction:column;min-height:0;max-height:none;
 margin:0;padding:0;border:0;background:transparent;box-shadow:none
}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel #accounts{
 display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,148px),1fr));align-content:start;
 gap:10px;width:100%;min-height:0;max-height:min(142px,23dvh);padding:var(--wx-list-inset);
 overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;
 background:transparent;border:0;border-radius:0;box-shadow:none
}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel #accounts>:is(.account,.oa-wechat-add-account){
 width:auto;min-width:0;max-width:none;border:0;border-radius:12px;
 background:var(--oh-surface);box-shadow:var(--oh-control);color:var(--oh-text)
}
.oa-management.oa-native.oa-wechat-view #accounts>.oa-wechat-add-account{
 display:flex;align-items:center;justify-content:center;gap:5px;min-height:53px;
 padding:6px 8px;border-radius:12px;font-size:13px;font-weight:650;
 white-space:normal;overflow-wrap:anywhere
}
.oa-management.oa-native.oa-wechat-view #accounts>.oa-wechat-add-account>span:first-child{
 font-size:17px;line-height:1
}
.oa-management.oa-native.oa-wechat-view #accounts>.oa-wechat-add-account:focus-visible{
 outline:2px solid var(--wb-active);outline-offset:2px
}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts>.oa-wechat-add-account:active:not(:disabled){
 box-shadow:var(--oh-press);color:var(--oh-selected)
}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel #accounts>.account.is-selected{
 box-shadow:var(--oh-press);color:var(--oh-selected)
}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .account-select{
 min-height:53px;padding:6px 3px 6px 9px;border-radius:12px;background:transparent;box-shadow:none
}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-account-menu summary{
 width:29px;height:44px;background:transparent;box-shadow:none
}

body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel #accounts>.oa-wechat-account-card{
 --wx-account-surface:color-mix(in srgb,var(--ink) 3%,var(--oh-surface));
 --wx-account-shadow:0 1px 3px color-mix(in srgb,var(--ink) 19%,transparent);
 --wx-account-chevron:36px;--wx-account-head:65px;
 display:block;position:relative;align-self:start;isolation:isolate;
 background:var(--wx-account-surface);box-shadow:var(--wx-account-shadow);color:var(--ink)
}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel #accounts>.oa-wechat-account-card.is-selected{
 --wx-account-surface:color-mix(in srgb,var(--wb-active) 14%,var(--oh-surface))
}
.oa-wechat-account-card,.oa-wechat-account-card *{-webkit-tap-highlight-color:transparent}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-card>.account-select{
 position:relative;width:100%;
 padding:8px var(--wx-account-chevron) 8px 9px;min-height:var(--wx-account-head);gap:9px;min-width:0;
 border-radius:inherit;background:transparent!important;box-shadow:none!important
}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel #accounts>.oa-wechat-account-card:not(:has(.oa-wechat-account-actions[open])):has(>.account-select[data-card-hover]){
 background:transparent;box-shadow:none
}
.oa-wechat-account-card:not(:has(.oa-wechat-account-actions[open]))>.account-select>.jiu-card-motion-face{
 background:var(--wx-account-surface)!important;box-shadow:var(--wx-account-shadow)!important
}
.oa-wechat-account-card:has(.oa-wechat-account-actions[open])>.account-select>.jiu-card-motion-face{display:none!important}
.oa-wechat-account-card:has(.oa-wechat-account-actions[open]) .jiu-card-motion-part{transform:none!important;transition:none}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-actions{
 position:static;display:block;width:100%;margin:0;pointer-events:none
}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-actions summary{
 position:absolute;inset-block-start:0;inset-inline-end:0;z-index:1;
 width:var(--wx-account-chevron);height:var(--wx-account-head);pointer-events:auto;
 border-radius:8px;color:var(--muted);-webkit-tap-highlight-color:transparent
}
html:not([data-jiu-card-pointer]) .oa-wechat-account-actions summary:focus-visible{
 outline:2px solid var(--oa-focus);outline-offset:-3px
}
.oa-wechat-account-actions summary>span{
 width:7px;height:7px;border-inline-end:2px solid currentColor;border-block-end:2px solid currentColor;
 transform:translateY(-2px) rotate(45deg)
}
.oa-wechat-account-actions[open] summary>span{transform:translateY(2px) rotate(225deg)}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-actions>div{
 width:100%;min-width:0;position:static;pointer-events:auto;box-sizing:border-box;
 gap:0;background:transparent;box-shadow:none;border-radius:0;padding:0 9px 8px;white-space:normal
}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-actions>div button{
 min-width:0;min-height:32px;display:block;width:100%;padding:4px 5px;border:0;border-radius:5px;text-align:start;
 white-space:normal;font-size:12px;line-height:1.35;background:transparent!important;box-shadow:none!important
}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-actions>div button:hover{
 background:color-mix(in srgb,var(--ink) 7%,transparent)!important
}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-actions>div button:focus-visible{
 outline:2px solid var(--oa-focus,var(--wb-active));outline-offset:-1px
}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-avatar{
 width:34px;height:34px;flex:0 0 34px;display:grid;place-items:center;border-radius:10px;
 background:color-mix(in srgb,var(--wb-active) 25%,var(--oh-surface));
 color:var(--ink);font-size:15px;font-weight:700;line-height:1;overflow:hidden
}
:is(.oa-wechat-account-facts,.oa-x-account-facts){display:flex;align-items:baseline;flex-wrap:wrap;gap:1px 6px;min-width:0}
.oa-wechat-account-card .oa-account-audience,#platformAccountRail .oa-x-account-card .oa-account-audience{
 font-size:12px;font-weight:630;font-variant-numeric:tabular-nums;
 color:var(--ink);white-space:normal;line-height:1.27;overflow-wrap:anywhere}
.oa-wechat-account-card.is-selected .oa-account-audience,#platformAccountRail .oa-x-account-card.is-selected .oa-account-audience{color:var(--wb-active)}
.oa-wechat-account-card .oa-account-audience[data-stale]{color:var(--muted);font-weight:550}
.oa-wechat-account-card .oa-wechat-account-warning{color:var(--danger);font-weight:650}
.oa-wechat-account-details{margin:0 0 4px;padding:9px 5px 6px;border-block:1px solid color-mix(in srgb,var(--ink) 12%,transparent);
 font-size:11px;line-height:1.32;min-width:0}
.oa-wechat-account-details dt{color:var(--muted);margin:0}
.oa-wechat-account-details dd{margin:1px 0 5px;overflow-wrap:anywhere}
.oa-wechat-account-details dd:last-child{margin-bottom:0}
@media(max-width:560px){
 .oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-avatar{
   width:27px;height:27px;flex-basis:27px;font-size:13px
 }
 .oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-wechat-account-card>.account-select{
   padding-inline:6px 28px;gap:6px
 }

}

.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .oa-account-copy>strong{font-size:13px}
.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accounts .status{white-space:normal}
.oa-native.oa-wechat-view #accounts .oa-account-id-tail{
 color:var(--oh-muted,var(--muted));font-size:10px;font-variant-numeric:tabular-nums;line-height:1.2
}
.oa-native.oa-wechat-view #accounts>.empty{grid-column:1/-1;margin:0}
.oa-native.oa-wechat-view #wechatOfficialAccount{
 min-height:0;overflow:auto;overscroll-behavior:contain;padding:4px 2px 10px
}
#wechatOfficialState{margin:0 0 12px;color:var(--oh-muted,var(--muted))}
#wechatOfficialFields{display:grid;grid-template-columns:minmax(max-content,112px) minmax(0,1fr);gap:8px 16px;margin:0}
#wechatOfficialFields dt{font-weight:650}
#wechatOfficialFields dd{margin:0;overflow-wrap:anywhere}
#wechatOfficialGraphic:not(:empty){margin-top:16px}
#wechatOfficialGraphic canvas{width:96px;height:96px;display:block}
#wxOpsReads input{min-height:36px}
#wxOpsCommentIndex{width:65px}
.oa-native.oa-wechat-view #settingsPanel:not([hidden]),
.oa-native.oa-wechat-view #wechatSettings:not([hidden]) {
 display:flex;flex-direction:column;flex:1;min-height:0;min-width:0;overflow:hidden
}
.oa-native.oa-wechat-view #settingsPanel[hidden],
.oa-native.oa-wechat-view #wechatSettings [hidden]{display:none!important}
.oa-native.oa-wechat-view #settingsPanel .oa-context-tabs {flex:none;gap:4px;margin:0 0 4px}
.oa-native.oa-wechat-view #wechatSettings > .oa-tabs {
 display:flex;flex:none;flex-wrap:wrap;gap:3px;padding:2px 2px 5px
}
.oa-native.oa-wechat-view #settingsPanel :is(.oa-context-tabs,.oa-tabs) > button {
 min-height:29px;padding:3px 7px;white-space:normal
}
.oa-native.oa-wechat-view #settingsPanel :is(#officialRoutes,#technicalPanel,#creativeTemplates,#projectContextPanel,#rulesCreator,#wechatPictures,#wxContentTools) {
 flex:1;min-height:0;min-width:0;overflow:auto;overscroll-behavior:contain;margin-top:0
}
body.oa-management.oa-native.oa-wechat-view:has(:is(#wechatPictures,#wxContentTools):not([hidden])) .oa-content {
 padding-block-end:calc(var(--wb-dock,64px) + 4px)
}
:is(#wechatPictures,#wxContentTools) :is(input,textarea,select){box-sizing:border-box;max-width:100%}
:is(#wechatPictures,#wxContentTools) .actions{display:flex;flex-wrap:wrap;gap:5px}
.oa-native.oa-wechat-view #wechatSettings > #productionRules {
 display:flex;flex-direction:column;min-height:0;padding:3px 4px;overflow:hidden
}
.oa-native.oa-wechat-view #rulesEditing {flex:1;min-height:0;height:auto}
.oa-native.oa-wechat-view #rulesWorkspace {height:100%;min-height:0}
.oa-native.oa-wechat-view #rulesWorkspace .oa-task-heading {flex:none}
@media(min-width:1000px) and (min-height:600px){
 .oa-native.oa-wechat-view #rulesWorkspace>.oa-task-summary{
  overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;padding:6px 3px
 }
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-heading{margin-block:0 6px}
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-tools{margin-block-end:4px}
}
.oa-native.oa-wechat-view #rulesSheet {
 position:static;display:flex;flex-direction:column;max-height:100%;min-height:0;min-width:0;
 padding:10px 12px;overflow:hidden
}
.oa-native.oa-wechat-view #rulesSheet > *{min-width:0}
.oa-native.oa-wechat-view #rulesSheet .oa-task-sheet-head{margin:0 0 5px;gap:5px}
.oa-native.oa-wechat-view #rulesSheet .oa-task-sheet-head h2{font-size:17px;line-height:1.25}
.oa-native.oa-wechat-view #rulesSheetClose{min-height:28px;padding:2px 6px}
.oa-native.oa-wechat-view #rulesSheet .oa-task-fields {
 flex:1;overflow:auto;min-height:0;overscroll-behavior:contain;padding:3px
}
.oa-native.oa-wechat-view #rulesSheet .oa-task-actions {
 display:flex;flex:none;align-items:center;justify-content:space-between;gap:6px;flex-wrap:nowrap;
 padding:5px 0 0;margin:3px 0 0
}
.oa-native.oa-wechat-view #rulesStatus {
 min-width:0;max-height:38px;overflow:auto;margin:0;line-height:1.4
}
.oa-native.oa-wechat-view #rulesSave {white-space:nowrap;min-height:34px;padding:5px 10px}
.oa-native.oa-wechat-view #rulesCreator {padding-inline:3px}
.oa-native.oa-wechat-view #rulesWorkspace.oa-sheet-closed #rulesSheet {display:none}
@media(max-width:999px),(max-height:599px){
 .oa-native.oa-wechat-view #rulesWorkspace {display:flex;flex-direction:column;gap:4px}
 .oa-native.oa-wechat-view #rulesWorkspace > .oa-task-summary {flex:none;padding:0;opacity:1;pointer-events:auto}
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-heading {
  display:flex;align-items:center;gap:4px;min-height:0;margin:0
 }
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-heading h1 {font-size:15px;margin:0}
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-heading .help,
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-summary-bottom {display:none}
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-tools {margin:0 0 0 auto}
 .oa-native.oa-wechat-view #rulesSummary {
  display:flex;min-width:0;flex-wrap:nowrap;gap:4px;overflow:auto;padding:4px 2px;
  scrollbar-width:thin
 }
 .oa-native.oa-wechat-view #rulesSummary > button {width:auto;min-height:29px;flex:none;white-space:nowrap}
 .oa-native.oa-wechat-view #rulesSummary :is(small,.oa-task-row-edit){display:none}
 .oa-native.oa-wechat-view #rulesSheet {flex:1;min-height:0;box-shadow:none}
}
@media(max-width:560px){
 .oa-native.oa-wechat-view #wechatAccountPicker #accounts .avatar{width:19px;height:19px;flex-basis:19px}
}
@media(max-height:640px){
 body.oa-management.oa-native.oa-wechat-view #settingsPanel:not([hidden]){
  overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;padding-inline:2px
 }
 .oa-native.oa-wechat-view #wechatSettings:not([hidden]){flex:none;overflow:visible}
 .oa-native.oa-wechat-view #wechatSettings>#productionRules{min-height:290px}
 .oa-native.oa-wechat-view #rulesWorkspace{min-height:278px}
}
@media(max-width:560px),(max-height:479px){
 .oa-native.oa-wechat-view #rulesSheet{padding:6px 8px}
 .oa-native.oa-wechat-view #rulesWorkspace > .oa-task-summary{display:flex;flex-direction:row;align-items:center;gap:4px}
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-heading{flex:none;order:1}
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-heading h1{display:none}
 .oa-native.oa-wechat-view #rulesWorkspace .oa-task-tools summary{white-space:nowrap}
 .oa-native.oa-wechat-view #rulesSummary{flex:1}
}

"""


# Manual task view fills the same account-panel slot as the existing overview.
from .wechat_position_editor import STYLE as POSITION_EDITOR_STYLE

STYLE += POSITION_EDITOR_STYLE + r'''
.wx-manual-index{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;max-width:900px;padding:4px 3px 10px}
.wx-manual-index>button{display:grid;gap:3px;text-align:start;justify-content:start;min-height:58px;white-space:normal}
.wx-manual-index>button span{color:var(--muted);font-size:12px;font-weight:400}
.wx-manual-index .wx-manual-more{grid-column:1/-1;margin:0;padding:6px 0}
.wx-manual-more>div{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.wx-manual-more h3{font-size:14px;font-weight:600;margin:0}
#wechatManualToolbar,#wechatRuleNavigation{flex:none;margin:0 0 8px;padding:2px 3px}
#wechatRuleNavigation:not([hidden]){display:flex;flex-wrap:wrap;align-items:center;gap:7px}
#wechatManualBack{display:inline-flex;align-items:center;gap:7px}
#wechatManualBack>span:first-child{transition:translate 140ms ease}
@media(hover:hover){#wechatManualBack:hover>span:first-child{translate:-2px}}
#wechatManualBack:focus-visible>span:first-child{translate:-2px}
@media(prefers-reduced-motion:reduce){#wechatManualBack>span:first-child{translate:none!important;transition:none}}
#wechatSettings #wechatRuleNavigation button{min-height:36px;max-width:100%;white-space:normal;line-height:1.3}
#wechatSettings #wechatRuleNavigation button[aria-pressed="true"]{box-shadow:var(--inset);color:var(--accent)}
@media(max-width:540px){
 #wechatSettings #wechatRuleNavigation button,#wechatSettings #wechatManualBack{min-height:40px}
}
@media(max-width:400px){
 #wechatRuleNavigation:not([hidden]){display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
 #wechatSettings #wechatRuleNavigation button{padding-inline:7px}
}

#wechatSetupAdvanced>.oa-tabs[hidden]{display:none!important}
#wechatSettings[data-manual-task] #wechatSetupHome,
#wechatSettings[data-manual-task] #wechatManualTitle,
#wechatSettings[data-manual-task] #rulesWorkspace>.oa-task-summary{display:none!important}
.oa-native.oa-wechat-view #settingsPanel #wechatSettings[data-manual-task]:not([hidden]){
 flex:1;min-height:0;overflow:hidden
}
.oa-native.oa-wechat-view #wechatSettings[data-manual-task] #wechatSetupAdvanced{
 flex:1;min-height:0;display:flex;flex-direction:column;margin:0;overflow:hidden;
}
.oa-native.oa-wechat-view #settingsPanel #wechatSettings[data-manual-task] #productionRules:not([hidden]){
 display:flex;flex:1;min-height:0;min-width:0;flex-direction:column;overflow:hidden;margin:0;padding:2px 3px
}
.oa-native.oa-wechat-view #wechatSettings[data-manual-task] #rulesWorkspace{
 display:flex;flex-direction:column;min-height:0
}
.oa-native.oa-wechat-view #wechatSettings[data-manual-task] #rulesSheet{
 flex:1;min-height:0;max-width:none;width:100%;box-sizing:border-box
}
.oa-native.oa-wechat-view #wechatSettings[data-manual-task] #rulesEditing:not([hidden]){
 display:flex;flex:1;min-height:0
}
#wechatSettings[data-manual-task="position"] #rulesStarter,
#wechatSettings[data-manual-task] #rulesSheetClose,
#wechatSettings:not([data-manual-task="position"]) #rulesPositionCancel{display:none!important}
#wechatSettings[data-manual-task="position"] #rulesSheet .oa-task-actions{justify-content:flex-end}
#wechatSettings[data-manual-task="position"] #rulesStatus{margin-inline-end:auto}
#wechatSettings[data-manual-task="position"] #rulesStatus[data-scope-status]{display:none}
#wechatSettings[data-manual-task="position"] .rules-body{max-width:850px}
#wechatSettings[data-manual-task="position"] .rules-body,
#wechatSettings[data-manual-task="position"] #rulesPositionEditor{min-width:0}
#wechatSettings[data-manual-task="position"] .wx-position-scope details{grid-column:1/-1}
#wechatSettings[data-manual-task="operating"] #rulesStarter,
#wechatSettings[data-manual-task="operating"] #rulesStatus[data-scope-status]{display:none!important}
#wechatSettings[data-manual-task="operating"] #rulesSheet .oa-task-actions{justify-content:flex-end}
#wechatSettings[data-manual-task="operating"] #rulesStatus{margin-inline-end:auto}
#wechatSettings[data-manual-task="operating"] #rulesFields textarea.rule-input{
 min-height:66px;height:66px;resize:vertical
}
#wechatSettings[data-manual-task="operating"] #rulesFields>label{margin:0 0 5px;padding-top:8px}
#wechatSettings[data-manual-task="operating"] #rulesFields .rule-input{margin-block:6px 4px}
#wechatSettings[data-manual-task="operating"] #rulesFields label .help:last-of-type{display:block;margin:3px 0}
@media(min-width:1150px){
 #wechatSettings[data-manual-task="operating"] #rulesFields{
  display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 14px
 }
 #wechatSettings[data-manual-task="operating"] #rulesFields label:has(select[data-field="broadcast_grouping"]){grid-column:1/-1}
}
@media(max-width:560px){
 .wx-manual-index{grid-template-columns:1fr;gap:7px}
 #wechatSettings[data-manual-task="position"] #rulesSheet .oa-task-actions{flex-wrap:wrap}
 #wechatSettings[data-manual-task="position"] #rulesStatus{width:100%;margin-block:0;max-height:none}
 #wechatSettings[data-manual-task="position"] #rulesSheetTitle{font-size:16px}
}
'''

STYLE += """
#wechatWorkspaceMain{display:contents}
.oa-management #wechatWorkspaceMain>#notice:not(.error){
 position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden
}
.oa-management #wechatWorkspaceMain>#notice.error{margin:8px 0}
body.oa-management.oa-native.oa-wechat-view #nativeWorkspace:not([hidden]){
 --wx-account-column:clamp(168px,17vw,205px);--wx-workspace-gap:clamp(10px,2vw,26px);
 display:grid;grid-template:minmax(0,1fr)/var(--wx-account-column) minmax(0,1fr);
 column-gap:var(--wx-workspace-gap);overflow:visible;width:100%;margin:0
}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker{
 grid-area:1/1;position:relative;display:flex;flex-direction:column;min-height:0;margin:0;z-index:2
}
.oa-wechat-view #wechatWorkspaceMain{
 grid-area:1/2;display:flex;flex-direction:column;min-height:0;min-width:0;overflow:hidden
}
.oa-wechat-view #wechatWorkspaceMain>.notice{flex:none;margin:1px 0 5px;min-height:0}
.oa-wechat-view #wechatWorkspaceMain>.notice:empty{display:none}
.oa-wechat-view #wechatWorkspaceMain>:is(#wechatAllHome,#wechatAccountHome,#wechatArticlesPage,#wechatAccountDesk,#wechatAnalytics,#wechatOfficialAccount):not([hidden]){
 flex:1;min-height:0
}
body.oa-management.oa-native.oa-wechat-view #wechatWorkspaceMain #wechatAccountHome{inset-inline-start:auto}
.oa-wechat-view #wechatWorkspaceMain #wechatAccountHome,.oa-wechat-view #wechatWorkspaceMain #wechatAllHome{
 inline-size:min(100%,1100px);margin-inline:auto
}
.oa-wechat-view .wx-rail-tools{display:flex;gap:5px;padding:var(--wx-list-inset)}
body.oa-management.oa-native.oa-wechat-view .wx-rail-tools>button:not([hidden]){
 display:flex;align-items:center;justify-content:flex-start;gap:7px;min-height:36px;min-width:0;background:transparent;
 box-shadow:none;border:0;border-radius:8px;color:var(--ink);font-size:13px;padding:0 6px;text-align:start;white-space:normal
}
body.oa-management.oa-native.oa-wechat-view #wechatAllAccountsBack{
 position:relative;align-self:start;justify-content:center;margin-inline:auto;gap:8px;color:var(--ink);font-size:16px;font-weight:680;
 background:none!important;border:0!important;border-radius:0;box-shadow:none!important;
 transform:none!important;translate:none!important;scale:none!important;transition:none
}
body.oa-management.oa-native.oa-wechat-view #wechatAllAccountsBack:focus-visible{
 outline:2px solid var(--oa-focus,var(--ink));outline-offset:1px
}
#wechatAllAccountsBack .oa-platform-mark{display:grid;place-items:center;width:24px;height:24px;flex:0 0 24px;padding:3px}
#wechatAllAccountsBack .oa-platform-logo{display:block;width:100%;height:100%;object-fit:contain}
#wechatRailToggle .oa-icon{width:14px;height:14px}
#wechatRailToggle[aria-expanded=true] .oa-icon{transform:rotate(180deg)}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel{flex:1;overflow:hidden}
body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel #accounts{
 grid-template-columns:minmax(0,1fr);max-height:none;min-height:0;overflow:auto;align-content:start
}
.oa-management.oa-native.oa-wechat-view #wbWechatTools #showAdd{display:none}
@media(max-width:699px){
 body.oa-management.oa-native.oa-wechat-view .oa-content{padding-inline:8px 36px}
 body.oa-management.oa-native.oa-wechat-view #nativeWorkspace:not([hidden]){
  --wx-list-inset:4px;--wx-account-column:48px;--wx-workspace-gap:7px
 }
 .oa-wechat-view .wx-rail-tools{flex-direction:column}
 body.oa-management.oa-native.oa-wechat-view .wx-rail-tools>button:not([hidden]){
  justify-content:center;width:40px;min-height:36px;padding:0
 }
 .oa-wechat-view #wechatAccountPicker:not([data-expanded]) #wechatAllAccountsBack .oa-platform-label{display:none}
 .oa-wechat-view #wechatAccountPicker{--wx-expanded-rail-width:min(220px,calc(100vw - 88px))}
 body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker[data-expanded] #wechatAllAccountsBack{
  position:absolute;inset-block-start:var(--wx-list-inset);inset-inline-start:50px;
  width:var(--wx-expanded-rail-width);z-index:4;font-size:15px
 }
 .oa-wechat-view #wechatAccountPicker[data-expanded] #wechatRailToggle{margin-block-start:41px}
 body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker #accountPanel #accounts{gap:8px}
 body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker:not([data-expanded]) #accounts .account-select{
  min-height:39px;max-width:40px;padding:4px;gap:0;display:flex;justify-content:center;align-items:center
 }
 .oa-management.oa-native.oa-wechat-view #wechatAccountPicker:not([data-expanded]) #accounts .account-select .oa-wechat-account-avatar{
  width:27px;height:27px;flex-basis:27px
 }
 .oa-wechat-view #wechatAccountPicker:not([data-expanded]) #accounts :is(.oa-account-copy,.oa-account-menu,.empty){
  display:none!important
 }
 .oa-wechat-view #wechatAccountPicker:not([data-expanded]) #accounts .oa-wechat-add-account{min-height:40px;padding:3px}
 .oa-wechat-view #wechatAccountPicker:not([data-expanded]) #accounts .oa-wechat-add-account>span:nth-child(2){display:none}
 body.oa-management.oa-native.oa-wechat-view #wechatAccountPicker[data-expanded] #accountPanel{
  position:absolute;inset:0 auto 0 50px;width:var(--wx-expanded-rail-width);padding:40px 5px 5px;border-radius:12px;
  background:var(--oh-surface,var(--surface));box-shadow:var(--oh-control);z-index:3
 }
 .oa-wechat-view #wechatAccountPicker[data-expanded] #accounts>.account{isolation:isolate}
}
"""
