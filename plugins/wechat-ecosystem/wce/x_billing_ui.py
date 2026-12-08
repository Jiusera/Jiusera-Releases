"""X binding and billing within the registered OpenAhoy management resource."""
from .openahoy_action_ui import icon

STYLE = '''
body.oa-management.oa-native.oa-x-workspace:has(#xPayerPage:not([hidden])) .oa-content{
 overflow:hidden;scrollbar-gutter:auto;padding-inline:var(--oa-rail-edge)
}
body.oa-management.oa-native.oa-x-workspace:has(#xPayerPage:not([hidden])) #nativeWorkspace:not([hidden]){
 --x-bill-gutter:max(calc(var(--oa-rail-width) + var(--oa-account-gap)),var(--wb-tool-gutter));
 block-size:100%;grid-template-columns:var(--x-bill-gutter) minmax(0,1fr) var(--x-bill-gutter);column-gap:0
}
body.oa-management.oa-native.oa-x-workspace:has(#xPayerPage:not([hidden])) #nativeWorkspace>#wechatWorkspaceMain{
 grid-template-rows:minmax(0,1fr);align-items:stretch;width:min(100%,1448px)
}
.oa-native:has(#xPayerPage:not([hidden])) #nativeWorkspace>.oa-account-header,
.oa-native:has(#xPayerPage:not([hidden])) #nativeWorkspace>.oa-footer,
.oa-native:has(#xPayerPage:not([hidden])) #wechatWorkspaceMain>:not(#xPayerPage){display:none}
body.oa-management.oa-native.oa-x-workspace:has(#xPayerPage:not([hidden])) #platformAccountRail :is(#accountPanel,#platformAccountRailToggle){display:none}
.oa-native:has(#xPayerPage:not([hidden])) #platformAccountRail{
 display:flex;flex-direction:column;inline-size:var(--oa-rail-width);max-block-size:calc(100dvh - var(--wb-dock,64px) - 66px)
}
.oa-native:has(#xPayerPage:not([hidden])) #platformAccountRail>:is(.oa-account-rail-tools,#xPayerAccountRail){flex:none}
#xPayerAccountRail{
 position:relative;display:grid;align-content:center;gap:9px;min-width:0;min-block-size:66px;
 margin:var(--account-inset);padding:11px;border-radius:16px;color:var(--oh-text,var(--ink));
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control);
}
#xPayerRailDetails{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:8px;min-width:0}
.x-payer-rail-identity{display:grid;align-content:center;min-width:0}
#xPayerRailName{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px;line-height:1.4}
.x-payer-rail-indicator{position:relative;justify-self:start;display:grid;align-items:center;min-height:22px}
#xPayerRailState{
 position:relative;display:grid;place-items:center;inline-size:38px;block-size:22px;margin-inline-start:-6px;
 border-radius:10px;outline-offset:0
}
#xPayerRailState::before{
 content:"";box-sizing:border-box;inline-size:26px;block-size:9px;border-radius:999px;
 border:1px solid light-dark(#7c879955,#7d8fa65e);
 background:linear-gradient(light-dark(#d8dee7,#687482),light-dark(#b5bfcd,#414b59));
 box-shadow:inset 0 1px 0 #ffffff6b,0 1px 2px #1b2c4326
}
#xPayerRailState[data-state="connected"]::before{
 border-color:light-dark(#297c564f,#7ce1aa6a);
 background:linear-gradient(light-dark(#7cd5a7,#78e9b5),light-dark(#36a975,#3cba86));
 box-shadow:inset 0 1px 0 #ffffff80,0 1px 3px light-dark(#268b5240,#6cdfa75e)
}
.x-payer-rail-hint,.x-payer-rail-popover{
 position:absolute;z-index:4;border-radius:10px;padding:7px 9px;
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-floating,var(--wb-depth));
 color:var(--oh-text,var(--ink));font-size:12px;line-height:1.4
}
.x-payer-rail-hint{
 display:none;inset:100% auto auto 0;width:max-content;max-width:min(230px,calc(100vw - 52px));pointer-events:none
}
#xPayerRailState:is(:hover,:focus-visible)+.x-payer-rail-hint{display:block}
#xPayerRailActions{position:relative}
#xPayerRailActions summary{
 display:grid;place-items:center;inline-size:28px;block-size:30px;border-radius:9px;list-style:none;
 cursor:pointer;font-size:19px;line-height:1;color:var(--oh-text,var(--ink))
}
#xPayerRailActions summary::-webkit-details-marker{display:none}
#xPayerRailActions summary:hover,#xPayerRailActions[open] summary{background:var(--oh-inset,var(--surface))}
:is(#xPayerRailState,#xPayerRailActions summary):focus-visible{outline:2px solid var(--oa-focus)}
.x-payer-rail-popover{inset:calc(100% + 4px) 0 auto auto;width:max-content}
:is(#xPayerAccountRail,#xPayerPage) .x-bill-glyph{
 display:grid;place-items:center;width:30px;height:30px;border-radius:10px;flex:none;
 background:color-mix(in srgb,var(--x-bill-tint,var(--oh-selected,var(--accent))) 11%,transparent);
 color:var(--x-bill-tint,var(--oh-selected,var(--accent)))
}
#xPayerAccountRail .x-payer-rail-toggle{display:none}
#xPayerAccountRail:has(+ #xPayerRailRegistration:not([hidden])) #xPayerRailBind{display:none}
#xPayerAccountRail:has(#xPayerRailBind:not([hidden])):has(+ #xPayerRailRegistration:not([hidden])){
 min-block-size:0
}
:is(#xPayerRailRegistration,#xPayerRailRemoval):not([hidden]){
 display:grid;align-content:start;gap:8px;margin:8px var(--account-inset,0) 0;padding:12px;
 box-sizing:border-box;min-block-size:0;flex:0 1 auto;
 overflow:auto;overscroll-behavior:contain;scrollbar-width:thin;border-radius:14px;
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-floating,var(--wb-depth));
 color:var(--oh-text,var(--ink));font-size:12px
}
#xPayerRailRegistration label{display:grid;gap:3px;min-width:0;margin:0}
#xPayerRailRegistration label[hidden]{display:none}
#xPayerRailRegistration input{box-sizing:border-box;width:100%;min-width:0;margin:0}
:is(#xPayerRailRegistration,#xPayerRailRemoval) button,#xPayerRailRemove{min-height:32px;padding:4px 7px;font-size:12px;white-space:normal}
:is(#xPayerRegistrationStatus,#xPayerRailRemoval p){margin:0;overflow-wrap:anywhere}
:is(#xPayerRegistrationStatus,#xPayerRemovalStatus):empty{display:none}
.x-payer-rail-form-actions{display:flex;gap:5px;flex-wrap:wrap}
@media(max-width:699px){
 #xPayerAccountRail{min-block-size:0;padding:0;gap:0}
 #xPayerAccountRail:has(#xPayerRailToggle:not([hidden])) #xPayerRailDetails{
  display:none;position:absolute;inset:0 auto auto calc(100% + 7px);z-index:3;
  width:min(220px,calc(100vw - 82px));padding:10px;border-radius:12px;
  background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-floating,var(--wb-depth))
 }
 #xPayerAccountRail[data-expanded]:has(#xPayerRailToggle:not([hidden])) #xPayerRailDetails{display:grid}
 /* A rail form is wider than the compact rail. Give it its own row while it is open. */
 body.oa-management.oa-native.oa-x-workspace:has(#xPayerPage:not([hidden])) #nativeWorkspace:not([hidden]):has(:is(#xPayerRailRegistration,#xPayerRailRemoval):not([hidden])){
  grid-template-rows:auto minmax(0,1fr)
 }
 body.oa-management.oa-native.oa-x-workspace:has(#xPayerPage:not([hidden])) #nativeWorkspace:has(:is(#xPayerRailRegistration,#xPayerRailRemoval):not([hidden]))>#wechatWorkspaceMain{
  grid-row:2
 }
 .oa-native:has(#xPayerAccountRail[data-expanded] #xPayerRailToggle:not([hidden])):not(:has(:is(#xPayerRailRegistration,#xPayerRailRemoval):not([hidden]))) #xPayerPageTools{
  padding-block-start:64px
 }
 #xPayerAccountRail:has(#xPayerRailToggle[hidden]) #xPayerRailDetails{display:none}
 #xPayerAccountRail .x-payer-rail-toggle:not([hidden]),#xPayerRailBind:not([hidden]){
  display:grid;place-items:center;min-height:40px;width:100%;padding:3px;
 }
 #xPayerAccountRail:has(#xPayerRailBind:not([hidden])):has(+ #xPayerRailRegistration:not([hidden])){
  min-block-size:40px
 }
 #xPayerAccountRail:has(#xPayerRailBind:not([hidden])):has(+ #xPayerRailRegistration:not([hidden])) #xPayerRailDetails{
  position:absolute;inset:0;display:grid;place-items:center;pointer-events:none;
 }
 #xPayerAccountRail:has(#xPayerRailBind:not([hidden])):has(+ #xPayerRailRegistration:not([hidden])) #xPayerRailDetails > :not(.x-payer-rail-symbol){
  display:none;
 }
 :is(#xPayerRailRegistration,#xPayerRailRemoval):not([hidden]){inline-size:min(270px,calc(100vw - 30px))}
}
#xPayerPage{
 display:grid;grid-template-rows:auto minmax(0,1fr);gap:10px;min-width:0;min-height:0;
 width:min(100%,1440px);padding:5px 0 0;margin-inline:auto
}
#xPayerPage :is(header,footer,nav,.x-payer-page-tools,.x-payer-page-tools-actions){
 display:flex;align-items:center;flex-wrap:wrap;gap:6px 9px;min-width:0
}
#xPayerPage header{justify-content:space-between}
#xPayerPage h1{font-size:25px;line-height:1.25;letter-spacing:-.02em;margin:0}
#xPayerPage :is(h1,[role=tabpanel],[role=tab]):focus-visible{outline:2px solid var(--oa-focus);outline-offset:-2px}
#xPayerPage :is(h2,h3,p){margin:0}
#xPayerPage h2{font-size:15px}
#xPayerPageContent{display:grid;grid-template-rows:auto auto auto minmax(0,1fr);gap:12px;min-width:0;min-height:0}
#xPayerPage .x-payer-page-tools{
 justify-content:space-between;padding:1px 0;column-gap:12px
}
#xPayerPage .x-payer-page-period{display:flex;align-items:center;gap:7px;white-space:nowrap;margin:0}
#xPayerPage .x-payer-period-switch{display:inline-flex;align-items:center;gap:4px}
#xPayerPage .x-payer-period-switch button{min-height:32px;padding:4px 9px;white-space:nowrap}
#xPayerPage .x-payer-period-switch button[aria-pressed="true"]{
 color:var(--oh-selected,var(--accent));box-shadow:var(--oh-press,var(--wb-inset))
}
#xPayerPage .x-payer-page-tools-actions{margin-inline-start:auto}
#xPayerPage :is(button,select,.x-payer-block){max-width:100%;min-width:0}
#xPayerPage button{min-height:34px;padding:4px 9px;font-size:13px;line-height:1.3}
#xPayerPage select{min-height:34px;padding-block:3px}
#xPayerPage :is(th,td,.x-payer-account>*){overflow-wrap:anywhere;min-width:0}
#xPayerPage .x-payer-metrics{display:grid;grid-template-columns:minmax(0,1.65fr) repeat(3,minmax(0,1fr));gap:10px}
#xPayerSubpage{display:grid;min-width:0;min-height:0;grid-template-rows:auto minmax(0,1fr) auto auto;gap:8px}
#xPayerSubpage header{justify-content:flex-start}
#xPayerSubpageContent{display:grid;align-content:start;gap:9px;min-height:0;overflow:auto;overscroll-behavior:contain;padding:3px}
#xPayerSubpageContent label{display:grid;gap:4px}
#xPayerSubpageContent label.x-payer-consent{display:flex;align-items:center}
#xPayerSubpage .x-payer-policy{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:8px}
#xPayerSubpage :is(input:not([type=checkbox]),select){max-width:100%;width:100%;min-height:34px}
#xPayerSubpage .x-payer-qr{width:min(230px,100%);height:auto;background:#fff;border-radius:8px;padding:9px}
#xPayerSubpageActions{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
#xPayerSubpageStatus:empty,#xPayerSubpageActions:empty{display:none}
#xPayerPage .x-payer-metric{
 display:grid;position:relative;align-content:start;gap:4px;min-width:0;padding:12px 14px;border-radius:15px;
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control)
}
#xPayerPage .x-payer-metric-label{display:flex;align-items:center;gap:8px;min-width:0;font-size:13px;font-weight:600}
#xPayerPage :is(.x-payer-metric-label,.x-bill-app-name) .x-bill-glyph{
 width:24px;height:24px;background:none;color:var(--oh-text,var(--ink))
}
#xPayerPage .x-payer-metric strong{display:block;font-size:23px;line-height:1.12;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
#xPayerPage .x-payer-metric-total strong{font-size:clamp(30px,2.65vw,41px);line-height:1;letter-spacing:-.035em}
#xPayerPage .x-payer-metric-total{
 --x-bill-balance-green:light-dark(#08734a,#66dc9b);--x-bill-balance-red:#ff0000
}
#xPayerPage .x-payer-metric-total[data-balance-tone=green]{--x-bill-balance-tone:var(--x-bill-balance-green)}
#xPayerPage .x-payer-metric-total[data-balance-tone=red]{--x-bill-balance-tone:var(--x-bill-balance-red)}
#xPayerPage .x-payer-metric-total[data-balance-tone=transition]{
 --x-bill-balance-tone:color-mix(in oklch shorter hue,var(--x-bill-balance-red),var(--x-bill-balance-green) var(--x-bill-balance-progress))
}
#xPayerPage .x-payer-metric-total[data-balance-tone] :is(.x-payer-metric-label,.oa-fill,strong){
 color:var(--x-bill-balance-tone)
}
#xPayerPage .x-payer-metric-total:is([data-balance-tone=red],[data-balance-tone=transition]) .x-payer-metric-label{
 -webkit-text-stroke:.2px light-dark(#422322,#ffac9d)
}
#xPayerPage .x-payer-metric strong[data-unknown]{color:var(--muted);font-size:18px;font-weight:550}
#xPayerPage nav{gap:6px}
#xPayerPage nav [role=tab]{background:transparent;box-shadow:none;border-color:transparent;border-radius:10px}
#xPayerPage nav [aria-selected=true]{color:var(--oh-selected,var(--ink));background:color-mix(in srgb,var(--oh-selected,var(--accent)) 10%,transparent);font-weight:650}
#xPayerPage .x-payer-page-viewport{position:relative;display:grid;grid-template-rows:auto minmax(0,1fr);min-block-size:0;min-inline-size:0}
#xPayerPage [role=tabpanel]{
 grid-row:2;min-block-size:0;min-inline-size:0;overflow:auto;overscroll-behavior:contain;scrollbar-gutter:stable both-edges;padding:3px;
}
#xPayerPage [role=tabpanel]>*+*{margin-block-start:10px}
#xPayerPage .x-payer-account-ledger{min-width:0;display:grid;gap:8px}
#xPayerPage .x-bill-app{
 padding:11px 13px;border-radius:15px;
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control);gap:8px
}
#xPayerPage .x-bill-ledger-head,#xPayerPage .x-bill-ledger-row{gap:7px 12px}
#xPayerPage .x-bill-app-name{display:flex;align-items:center;gap:8px;min-width:0}
#xPayerPage .x-bill-app-name strong{min-width:0;overflow-wrap:anywhere}
#xPayerPage .x-bill-ledger-row{padding-top:7px;border-top:1px solid var(--line)}
#xPayerPage .x-bill-ledger-data{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 9px;min-width:0}
#xPayerPage .x-bill-ledger-data small{color:var(--muted);font-variant-numeric:tabular-nums}
#xPayerPage #xBillUsage .x-bill-app{padding:6px 0 8px;border-radius:0;background:transparent;box-shadow:none}
#xBillUsage .x-bill-app+.x-bill-app{border-top:1px solid var(--line)}
#xBillUsage .x-bill-balance-state:empty{display:none}
#xBillUsage:not([hidden]){display:grid;grid-template-rows:minmax(var(--x-bill-trend-min,224px),1fr) auto;gap:10px}
#xBillUsage:has(#xBillApps[hidden]){grid-template-rows:minmax(var(--x-bill-trend-min,224px),1fr)}
#xPayerPage #xBillUsage > * + *{margin-block-start:0}
#xBillTrend{
 --trend-spend:#97600e;--trend-spend-end:#ba4c29;--trend-recharge:#1d8275;--trend-recharge-end:#147b9d;
 display:grid;grid-template-rows:auto auto minmax(0,1fr);min-inline-size:0;min-block-size:0;
 padding:clamp(10px,1.45cqw,18px);border-radius:16px;
 background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-control)
}
body[data-color-scheme=dark] #xBillTrend{
 --trend-spend:#ffbb63;--trend-spend-end:#ff8f72;--trend-recharge:#61d3be;--trend-recharge-end:#6fbde5
}
#xBillTrend .x-payer-trend-legend span[data-series=spend]::before{background:linear-gradient(90deg,var(--trend-spend),var(--trend-spend-end))}
#xBillTrend .x-payer-trend-legend span[data-series=recharge]::before{background:linear-gradient(90deg,var(--trend-recharge),var(--trend-recharge-end))}
#xBillTrend header{gap:8px 18px}
#xPayerPage #xBillTrendTitle{font-size:clamp(17px,1.8cqw,23px);letter-spacing:-.02em}
#xBillTrend [data-trend-period]{font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
@container(max-width:350px){
 #xBillUsage{--x-bill-trend-min:300px}
 #xBillTrend [data-trend-period]{font-size:11px}
}
#xBillTrend .x-bill-trend-actions{display:flex;gap:7px;min-inline-size:0;flex-wrap:wrap}
#xBillTrend .x-payer-trend-legend{gap:5px 14px;margin:9px 0 5px}
#xBillTrend .x-payer-trend-legend small:not(:empty){padding:1px 6px;border-radius:6px;background:var(--oh-inset,var(--soft))}
#xBillTrend .x-payer-trend-plot{min-block-size:0;min-inline-size:0}
#xBillTrend canvas{position:absolute;inset:0;block-size:100%;inline-size:100%;touch-action:pan-y}
#xBillTrend [data-trend-empty]:not([hidden]){
 position:absolute;inset:0;display:grid;place-content:center;padding:9px;text-align:center;
 color:var(--muted);font-size:13px;pointer-events:none
}
#xPayerPage .x-payer-metric-grant .x-bill-detail-trigger{
 position:absolute;inset:7px 7px auto auto;inline-size:30px;min-block-size:28px;padding:0
}
#xPayerPage .x-payer-metric-grant:has(.x-bill-detail-trigger) .x-payer-metric-label{
 padding-inline-end:29px
}
#xPayerPage :is(.x-bill-detail-trigger,#xBillSources){color:var(--muted)}
#xPayerPage #xBillSources{inline-size:34px;padding:0}
#xPayerDialog[data-bill-info]{width:min(540px,calc(100vw - 24px))}
#xPayerDialog[data-bill-info]::backdrop{background:#1317243d}
#xPayerDialog[data-bill-info] .x-bill-detail-data{display:grid;align-content:start;gap:12px;min-width:0}
#xPayerDialog[data-bill-info] .x-bill-detail-data :is(h4,p,dl,dd){margin:0}
#xPayerDialog[data-bill-info] .x-bill-detail-data h4{font-size:14px;font-weight:650}
#xPayerDialog[data-bill-info] .x-bill-detail-note{color:var(--muted);font-size:12px}
#xPayerDialog[data-bill-info] .x-bill-official{display:grid;align-content:start;gap:6px;min-width:0}
#xPayerDialog[data-bill-info] .x-bill-detail-source{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 12px}
#xPayerDialog[data-bill-info] .x-bill-detail-source dt{color:var(--muted)}
#xPayerDialog[data-bill-info] .x-bill-detail-data :is(dd,td){overflow-wrap:anywhere}
#xPayerDialog[data-bill-info] .x-bill-estimates{display:grid;gap:6px;padding-top:9px;border-top:1px solid var(--line)}
#xPayerDialog[data-bill-info] .x-bill-estimate-head{display:flex;justify-content:space-between;align-items:baseline;gap:5px 12px;flex-wrap:wrap}
#xPayerDialog[data-bill-info] .x-bill-detail-table{width:100%;border-collapse:collapse;text-align:start;font-variant-numeric:tabular-nums}
#xPayerDialog[data-bill-info] .x-bill-detail-table :is(th,td){padding:5px 5px 5px 0;text-align:start}
#xPayerDialog[data-bill-info] .x-bill-detail-table tbody tr{border-top:1px solid var(--line)}
#xPayerDialog[data-bill-info] .x-bill-detail-table th{font-size:12px;color:var(--muted);font-weight:500}
#xPayerDialog[data-bill-info] .x-bill-detail-table :is(th,td):last-child{text-align:end}
#xPayerPage [role=tabpanel]>p,.x-payer-page-status p{color:var(--muted)}
#xPayerPage .x-payer-page-status{grid-row:1;display:flex;align-items:center;flex-wrap:wrap;gap:8px;padding:3px}
#xPayerPageContent[data-retain-period] .x-payer-page-status{
 position:absolute;z-index:2;inset:auto 8px 8px auto;max-inline-size:calc(100% - 16px);
 padding:6px 8px;border-radius:9px;background:var(--oh-surface,var(--wb-panel));box-shadow:var(--oh-floating,var(--wb-depth))
}
#xPayerPage .x-payer-page-status:has(p:empty):has(button[hidden]){display:none}
#xPayerPage #xBillRecharge{min-height:36px;padding-inline:13px;border-color:transparent;border-radius:11px;
 color:var(--oh-selected,var(--ink));background:color-mix(in srgb,var(--oh-selected,var(--accent)) 11%,var(--oh-surface,var(--wb-panel)))}
@media(max-width:780px){
 #xPayerPage .x-payer-page-tools-actions{margin-inline-start:0}
 #xPayerPage h1{font-size:22px}
 #xPayerPage .x-payer-metrics{grid-template-columns:repeat(3,minmax(0,1fr));gap:7px}
 #xPayerPage .x-payer-metric-total{grid-column:1/-1;grid-template-columns:minmax(0,1fr) minmax(0,auto);align-items:center}
 #xPayerPage .x-payer-metric-total strong{grid-column:2;text-align:end}
 #xPayerPage .x-payer-metric{padding:10px;gap:6px}
 #xPayerPage .x-payer-metric-label{gap:5px}
}
@media(max-height:640px){
 body.oa-management.oa-native.oa-x-workspace:has(#xPayerPage:not([hidden])) #nativeWorkspace>#wechatWorkspaceMain{overflow-y:auto;overscroll-behavior:contain;scrollbar-gutter:stable both-edges}
 #xPayerPage{min-block-size:600px}
}
@media(max-width:480px){
 body.oa-native.oa-x-workspace #xPayerPage{gap:7px;padding-inline:0}
 #xPayerPageContent{gap:7px}
 #xPayerPage .x-payer-page-tools{gap:5px}
 #xPayerPage :is(.x-payer-page-tools-actions,nav,footer){gap:5px}
 #xPayerPage button{padding-inline:6px}
 #xPayerPage .x-payer-metric{padding:7px;gap:5px}
 #xPayerPage .x-payer-metric:not(.x-payer-metric-total) .x-payer-metric-label{display:grid;font-size:12px}
 #xPayerPage .x-payer-metric-grant:has(.x-bill-detail-trigger) .x-payer-metric-label{padding-inline-end:0}
 #xPayerPage .x-payer-metric:not(.x-payer-metric-total) strong{font-size:17px}
 #xPayerPage .x-payer-metric-total strong{font-size:27px}
 #xPayerPage .x-bill-glyph{width:24px;height:24px;border-radius:8px}
}
#xPayerDialog:not([open]){display:none}
#xPayerDialog{width:min(720px,calc(100vw - 28px));max-height:calc(100dvh - 40px);overflow:auto;
 padding:clamp(14px,3vw,24px);border:1px solid var(--oh-edge,var(--line));border-radius:18px;
 color:var(--oh-text,var(--ink));background:var(--oh-surface,var(--wb-panel));box-shadow:var(--wb-floating)}
#xPayerDialog::backdrop{background:#0006}
#xPayerDialog header,#xPayerDialog footer,.x-payer-entries{display:flex;gap:7px;align-items:center;flex-wrap:wrap}
#xPayerDialog header h2{margin:0 auto 0 0}
#xPayerDialog main{display:grid;gap:9px;padding:12px 0}
#xPayerDialog footer{position:sticky;bottom:0;z-index:2;padding:8px 0 3px;background:var(--oh-surface,var(--wb-panel))}
#xPayerDialog:has(footer:empty) footer{display:none}
#xPayerDialog main p{margin:0}
#xPayerDialog label{display:grid;gap:3px}
#xPayerDialog input:not([type=checkbox]),#xPayerDialog select{width:100%;min-height:34px}
#xPayerDialog .x-payer-consent{display:flex;align-items:center;gap:7px}
#xPayerDialog .x-payer-qr{width:min(230px,75vw);height:auto;margin:4px auto;background:white;padding:9px;border-radius:8px}
:is(#xPayerDialog,#xPayerPage) .x-payer-block{padding:9px;border-radius:9px;box-shadow:var(--oh-press,var(--wb-inset));display:grid;gap:5px}
:is(#xPayerDialog,#xPayerPage) .x-payer-account{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px}
#xPayerDialog .x-payer-metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px}
#xPayerDialog .x-payer-metrics strong{display:block;font-size:19px;font-variant-numeric:tabular-nums}
#xPayerDialog .x-payer-policy{display:grid;grid-template-columns:1fr 1fr;gap:7px}
#xPayerDialog .x-payer-post{white-space:pre-wrap;overflow-wrap:anywhere}
#xPayerDialog .x-report-chart{min-width:0;display:grid;gap:8px}
#xPayerDialog .x-report-chart svg{display:block;width:100%;color:var(--wb-active);background:color-mix(in srgb,currentColor 7%,transparent);border-radius:10px}
#xPayerDialog .x-report-values{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));text-align:center;gap:4px}
#xPayerDialog .x-report-values span{font-variant-numeric:tabular-nums;overflow-wrap:anywhere;font-size:12px}
:is(#xPayerDialog,#xPayerPage) .x-rate-table{width:100%;border-collapse:collapse;text-align:left;font-size:13px}
:is(#xPayerDialog,#xPayerPage) .x-rate-table :is(td,th){padding:6px;border-bottom:1px solid var(--line)}
:is(#xPayerDialog,#xPayerPage) p,:is(#xPayerDialog,#xPayerPage) small{overflow-wrap:anywhere}
.x-desktop-assistive{position:absolute;width:1px;height:1px;padding:0;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.oa-management.oa-native #accounts>#xDesktopAdd[hidden],
.oa-management.oa-native:not(:has(#xOverview:not([hidden]))) #accounts>:is(#xDesktopAdd,#xDesktopAddNote){display:none}
.oa-management.oa-native #platformAccountRail #accounts>#xDesktopAdd>.account-select{justify-content:center;padding-inline:4px}
#xDesktopAddNote{overflow-wrap:anywhere;padding:4px}
#xDesktopAddNote p{margin:0}
#xDesktopAddNote button{max-width:100%;width:auto;white-space:normal;overflow-wrap:anywhere}
@media(max-width:699px){
 #platformAccountRail:not([data-expanded]) #xDesktopAddNote{
  position:absolute;inset-inline-start:calc(100% + 6px);inset-block-start:var(--oa-rail-inset);
  z-index:2;inline-size:min(205px,calc(100vw - 100px));padding:8px;
  border-radius:12px;background:var(--oh-surface,var(--surface));box-shadow:var(--oh-control)
 }
}
'''

DIALOG = '''
<dialog id="xPayerDialog" aria-labelledby="xPayerTitle">
 <header><h2 id="xPayerTitle"></h2><button id="xPayerClose" type="button" aria-label="关闭">×</button></header>
 <main id="xPayerContent"></main><footer id="xPayerFooter"></footer>
 <p id="xPayerStatus" class="help" role="status"></p>
</dialog>'''

PAGE = '''
<section id="xPayerPage" aria-labelledby="xPayerPageTitle" hidden>
 <header><h1 id="xPayerPageTitle" tabindex="-1">开发者账单</h1>
  <button id="xPayerPageBack" type="button" aria-controls="xOverview">'''+icon('back')+'''返回 X 总览</button>
 </header>
 <div id="xPayerPageContent" aria-busy="true">
  <div id="xPayerPageTools" class="x-payer-page-tools" hidden></div>
  <div id="xPayerPageMetrics" class="x-payer-metrics" aria-label="账单金额" hidden></div>
  <nav role="tablist" aria-label="账单详情" hidden>
   <button id="xBillUsageTab" type="button" role="tab" aria-controls="xBillUsage" aria-selected="true">'''+icon('analytics')+'''使用与费用</button>
   <button id="xBillPricesTab" type="button" role="tab" aria-controls="xBillPrices" aria-selected="false" tabindex="-1">'''+icon('price_tag')+'''价格表</button>
   <button id="xBillHistoryTab" type="button" role="tab" aria-controls="xBillHistory" aria-selected="false" tabindex="-1">'''+icon('history')+'''历史账本</button>
  </nav>
  <div class="x-payer-page-viewport">
   <div class="x-payer-page-status">
    <p id="xPayerPageStatus" class="help" role="status"></p>
    <button id="xPayerPageRetry" type="button" hidden>重试</button>
   </div>
   <section id="xBillUsage" role="tabpanel" aria-labelledby="xBillUsageTab" tabindex="0" hidden>
    <section id="xBillTrend" aria-labelledby="xBillTrendTitle">
     <header>
      <div><h2 id="xBillTrendTitle">充值与花费</h2><span data-trend-period></span></div>
      <div id="xBillTrendActions" class="x-bill-trend-actions"></div>
     </header>
     <div class="x-payer-trend-legend"><span data-series="recharge">充值</span><span data-series="spend">花费</span><small data-trend-source></small></div>
     <div class="x-payer-trend-plot">
      <canvas tabindex="-1" aria-label="充值与花费走势，按左右方向键查看每日金额"></canvas>
      <output data-trend-point aria-live="polite" hidden></output>
      <p data-trend-empty>暂无可核实的官方支出与充值记录。</p>
     </div>
    </section>
    <div id="xBillApps" class="x-payer-account-ledger" hidden></div>
   </section>
   <section id="xBillPrices" role="tabpanel" aria-labelledby="xBillPricesTab" tabindex="0" hidden></section>
   <section id="xBillHistory" role="tabpanel" aria-labelledby="xBillHistoryTab" tabindex="0" hidden></section>
  </div>
 </div>
 <section id="xPayerSubpage" aria-labelledby="xPayerSubpageTitle" hidden>
  <header>
   <button id="xPayerSubpageBack" type="button">返回账单</button>
   <h2 id="xPayerSubpageTitle" tabindex="-1"></h2>
  </header>
  <div id="xPayerSubpageContent"></div>
  <div id="xPayerSubpageActions" class="oa-peer-actions"></div>
  <p id="xPayerSubpageStatus" class="help" role="status"></p>
 </section>
</section>'''

OVERVIEW = '''
<nav class="x-payer-entries" aria-label="X 授权与账单">
 <button id="xPayerBind" class="oa-account-bind" type="button" aria-label="添加 X 账号"
  title="添加 X 账号 · 授权完成后可能产生一次身份读取费用" aria-describedby="xDesktopAddCost">
  <span aria-hidden="true">＋</span>
 </button>
 <div id="xDesktopAdd" class="account oa-account-jelly oa-x-account-card" role="group" aria-label="待授权 X 账号" hidden>
  <button id="xDesktopAddCancel" class="account-select" type="button">取消</button>
 </div>
 <div id="xDesktopAddNote" class="help" hidden>
  <p id="xDesktopAddMessage"></p><div id="xDesktopAddActions"></div>
 </div>
 <button id="xPayerBilling" type="button">开发者账单</button>
 <button id="xPayerAllProfiles" type="button">批量更新粉丝总数</button>
</nav>
<span id="xDesktopAddCost" class="x-desktop-assistive">添加账号时，完成 X 授权可能由当前开发者 App 承担一次身份读取费用。</span>
<span id="xDesktopAddStatus" class="x-desktop-assistive" role="status"></span>'''

ACCOUNT = '''
<button id="xPayerProfile" type="button">'''+icon('person')+'''本号资料</button>
<button id="xPayerReport" type="button">'''+icon('analytics')+'''七天运营报表</button>
<button id="xPayerActivity" type="button">'''+icon('bell')+'''账号通知</button>
<button id="xPayerFollowers" type="button">'''+icon('list')+'''粉丝名单</button>'''

SCRIPT = r'''
function OAXPayer(call,current,openLink,refresh,balanceChanged,{openBilling,backToOverview,authorizationVisible}){
 const $=id=>document.getElementById(id),dialog=$('xPayerDialog'),page=$('xPayerPage'),
       pageBody=$('xPayerPageContent'),pageStatus=$('xPayerPageStatus'),pageTitle=$('xPayerPageTitle'),retry=$('xPayerPageRetry');
 const modal={body:$('xPayerContent'),footer:$('xPayerFooter'),state:$('xPayerStatus'),title:$('xPayerTitle')};
 const subpage=$('xPayerSubpage'),inline={body:$('xPayerSubpageContent'),footer:$('xPayerSubpageActions'),
   state:$('xPayerSubpageStatus'),title:$('xPayerSubpageTitle')};
 const accountRail=$('xPayerAccountRail'),railName=$('xPayerRailName'),railState=$('xPayerRailState'),
   railHint=$('xPayerRailStateHint'),railActions=$('xPayerRailActions'),railMore=railActions.querySelector('summary'),
   railToggle=$('xPayerRailToggle'),railBind=$('xPayerRailBind');
 const registration=$('xPayerRailRegistration'),registrationSave=$('xPayerRegistrationSave'),
   registrationCancel=$('xPayerRegistrationCancel'),
   registrationConsole=$('xPayerRegistrationConsole'),registrationStatus=$('xPayerRegistrationStatus');
 const registrationName=registration.elements.namedItem('name'),registrationClient=registration.elements.namedItem('client_id'),
   registrationBearer=$('xPayerRegistrationBearer'),registrationBearerField=$('xPayerRegistrationBearerField');
 const removal=$('xPayerRailRemoval'),removeButton=$('xPayerRailRemove'),removeConfirm=$('xPayerRemovalConfirm'),
   removeCancel=$('xPayerRemovalCancel'),removeStatus=$('xPayerRemovalStatus');
 const consoleURL='https://console.x.com/';
 let railSetup=null,railBusy=false,registrationCollapsed=false,consoleOpening=false,consoleFeedback='';
 let railOperation=null;
 let removalTarget=null,removalAttempt=null,removalBusy=false;
 let requestedCredential=null;
 let {body,footer,state}=modal,flowOrigin=null;
 function shown(){return dialog.open||!page.hidden&&!subpage.hidden;}
 railToggle.onclick=event=>{
  if(!event.isTrusted)return;
  const expanded=accountRail.toggleAttribute('data-expanded');
  railToggle.setAttribute('aria-expanded',String(expanded));
 };
 accountRail.addEventListener('keydown',event=>{
  if(event.key!=='Escape')return;
  if(railActions.open){
   event.preventDefault();railActions.open=false;railMore.focus();return;
  }
  if(!accountRail.hasAttribute('data-expanded'))return;
  event.preventDefault();
  accountRail.removeAttribute('data-expanded');
  railToggle.setAttribute('aria-expanded','false');
  railToggle.focus();
 });
 $('xPayerSubpageBack').onclick=event=>{if(event.isTrusted)close();};
 const billTools=$('xPayerPageTools'),billMetrics=$('xPayerPageMetrics'),billNav=page.querySelector('[role=tablist]');
 const billTabs=[...billNav.querySelectorAll('[role=tab]')];
 let billingRequest=0,billRailKey='',detailScope=null,detailTrigger='';
 const chart=OAXPayerHistory($('xBillTrend'),{calendarMonth:true});
 const balanceReads=new Set();
 function billTab(active,focus=false){
  for(const tab of billTabs){
   const on=tab===active;
   tab.setAttribute('aria-selected',String(on));tab.tabIndex=on?0:-1;
   $(tab.getAttribute('aria-controls')).hidden=!on;
  }
  if(focus)active.focus({preventScroll:true});
 }
 for(const tab of billTabs){
  tab.onclick=event=>{if(event.isTrusted)billTab(tab);};
 }
 billNav.onkeydown=event=>{
  const index=billTabs.indexOf(event.target),key=event.key;
  if(index<0||!['ArrowLeft','ArrowRight','Home','End'].includes(key))return;
  event.preventDefault();
  const next=key==='Home'?0:key==='End'?billTabs.length-1:
   (index+(key==='ArrowLeft'?-1:1)+billTabs.length)%billTabs.length;
  billTab(billTabs[next],true);
 };
 $('xPayerPageBack').onclick=event=>{if(event.isTrusted)void backToOverview();};
 retry.onclick=event=>{if(event.isTrusted)void readBilling(Boolean(renderedBillingPeriod));};
 const make=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
 const button=(text,act,cls)=>{const b=make('button',text,cls);b.type='button';b.onclick=e=>{if(e.isTrusted)void act(e);};return b;};
 const iconButton=(name,text,act,cls)=>{
  const control=button(text,act,cls);
  control.prepend(openAhoyGlyph(name));
  return control;
 };
 const iconWell=name=>{
  const well=make('span',undefined,'x-bill-glyph');well.append(openAhoyGlyph(name));return well;
 };
 const detailTable=(name,columns,rows)=>{
  const table=make('table',undefined,'x-bill-detail-table');
  table.setAttribute('aria-label',name);
  const header=table.createTHead().insertRow();
  for(const label of columns){
   const title=make('th',label);title.scope='col';header.append(title);
  }
  const body=table.createTBody();
  for(const fields of rows){
   const row=body.insertRow();
   for(const value of fields)row.insertCell().textContent=value;
  }
  return table;
 };
 const labelled=(label,input)=>{const l=make('label',label);l.append(input);return l;};
 const selected=()=>{const row=current();return row?.platform_id==='x'&&row.binding_revision?
   {connection_id:row.connection_id,binding_revision:row.binding_revision}:null;};
 const id=()=>crypto.randomUUID().replaceAll('-','');
 const money=n=>typeof n==='number'?new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:3}).format(n):'未知';
 const stamp=n=>typeof n==='number'?new Date(n*1000).toLocaleString():'未知';
 let revision=0,phase='',timer=0,billingPeriod='CURRENT',monitor='',profilePolicy=null,autoBusy=false;
 let renderedBillingPeriod=null;
 const billToolActions=make('div',undefined,'x-payer-page-tools-actions oa-peer-actions');
 const periodField=make('div',undefined,'x-payer-page-period');
 const periodSwitch=make('div',undefined,'x-payer-period-switch');
 periodSwitch.setAttribute('role','group');periodSwitch.setAttribute('aria-label','账期（UTC）');
 const periodButtons=[['CURRENT','本月'],['PREVIOUS','上月']].map(([value,label])=>{
  const control=button(label,()=>{
   if(billingPeriod===value&&retry.hidden)return;
   billingPeriod=value;void readBilling(true);
  });
  control.setAttribute('aria-pressed','false');periodSwitch.append(control);
  return {value,control};
 });
 periodField.append(make('span','账期（UTC）'),periodSwitch);
 billTools.replaceChildren(periodField,billToolActions);
 const profileScopeKey='jiusera.x-profile-scope.v1';
 const stored=(key,fallback)=>{try{return JSON.parse(localStorage.getItem(key))??fallback;}catch{return fallback;}};
 const remember=(key,value)=>{try{localStorage.setItem(key,JSON.stringify(value));}catch{}};
 const errors={X_COST_OPTION_DISABLED:'本号对应费用开关已关闭。',X_PHONE_RELAY_NOT_READY:'官网扫码回调尚未就绪。',X_PHONE_ROUTE_UNAVAILABLE:'App 尚未分配。',
   X_PAYER_SELECTION_REQUIRED:'请先在开发者账单选择当前开发者账户。',
   X_PAYER_SELECTION_CHANGED:'当前开发者账户已变化，请重开账单再选择。',
   X_PAYER_AUTHORIZATION_REQUIRED:'本号还未授权当前开发者账户的 App。请在该运营账号处重新绑定。',
   X_PAYER_BALANCE_APP_REQUIRED:'请先在开发者账单选择已开启余额读取的 App。',
   X_PHONE_AUTHORIZATION_IN_PROGRESS:'工作区已有原扫码交易，请回到原账号查看。',X_AUTHORIZATION_ACCOUNT_MISMATCH:'授权账号与原账号不同，原绑定未覆盖。',
   X_SELECT_EXISTING_ACCOUNT:'该账号已有连接，请从原账号页发起续绑。',X_REAUTHORIZATION_REQUIRED:'本号授权已过期，请先完成原账号续绑。',
   X_ACTIVITY_NOT_ENABLED:'官网通知接收暂未开放。',X_FOLLOWER_GRANT_NOT_ENABLED:'本版暂未开放补授权限。',
   X_ACTIVITY_NOT_ENROLLED:'原 App 的官网签名收件尚未登记。可生成同号接入资料给管理员。',
   X_ACTIVITY_SITE_UNAVAILABLE:'通知服务暂不可读；保留原订阅和消息。',
   X_ACTIVITY_RECONCILIATION_REQUIRED:'原请求结果待核。请先核对订阅，再决定是否继续。',
   X_ACTIVITY_SUBSCRIPTION_CONFLICT:'X 中已有同类订阅，仍由其原服务控制。',
   X_ACTIVITY_FOLLOW_NOT_AUTHORIZED:'该 App 还没有网站端的关注、取关接入授权。',
   X_ACTIVITY_DISABLE_REQUIRED:'请先在原账号的「账号通知」停用并核实已创建的订阅。',
   X_ACTIVITY_CONNECT_FIRST:'请先完成该 App 的通知接入。',
   X_HTTP_403:'X 拒绝本 App 或当前账号执行这项操作，请核对权限。',
   X_HTTP_402:'所选 App 的额度不足，原付款 App 保持不变。',
   X_HTTP_429:'X 限流，按原 App 窗口等待。',
   X_KEYCHAIN_ACCESS_REQUIRED:'请先解锁本机钥匙串，再重开 Jiusera 核对该 App。',
   X_READ_PERMISSION_DENIED:'X 未向当前 App 或账号开放此分析。请在原 App 核对资格。',
   X_READ_AUTHORIZATION_REQUIRED:'原账号授权无法检查；请续绑同一个 App。',
   X_APP_BEARER_REQUIRED:'请在开发者账单保存同一 App 的 Bearer Token。',
   X_PHONE_USE_DESKTOP_FOR_EXISTING_SCOPE:'本号已有附加权限，请用桌面授权 X 续绑，以保留原权限。',
   X_RELATIONS_SCOPE_REQUIRED:'本号缺少 X 的 follows.read 授权，无法读取名单。',
   X_PHONE_RETURN_CONFIRM_UNAVAILABLE:'本机已绑定，手机结果页暂无法确认。',
   X_READ_QUOTA_EXCEEDED:'X 返回额度不足。本号原 App 保持不变，可由付款方到 X Console 查看。',X_READ_RATE_LIMITED:'X 限流，请等待本号原窗口恢复。'};
 const message=e=>errors[e?.message]||(/^[A-Z_0-9]{5,80}$/.test(e?.message||'')?e.message:'暂时无法核实');
 const safe=async(op,args)=>{
  const answer=await call(op,args);
  if(answer?.isError||!answer?.structuredContent)throw Error(answer?.structuredContent?.error||'X_PANEL_UNAVAILABLE');
  return answer.structuredContent;
 };
 function show(title,mode,content=[],buttons=[],keepPage=false){
  clearTimeout(timer);
  const key=++revision;phase=mode;
  const inPage=!page.hidden&&!keepPage,target=inPage?inline:modal;
  if(inPage&&subpage.hidden){
   flowOrigin=document.activeElement;
   pageBody.hidden=true;subpage.hidden=false;
  }
  ({body,footer,state}=target);
  target.title.textContent=title;state.textContent='';
  body.replaceChildren(...content);footer.replaceChildren(...buttons);
  if(inPage){body.scrollTop=0;target.title.focus({preventScroll:true});}
  else{
   dialog.toggleAttribute('data-bill-info',keepPage);
   if(!dialog.open)dialog.showModal();
   if(keepPage){target.title.tabIndex=-1;target.title.focus({preventScroll:true});}
  }
  return key;
 }
 function failure(token,error){if(token===revision&&shown())state.textContent=message(error);}
 function close(){
  if(!subpage.hidden){
   subpage.hidden=true;pageBody.hidden=false;
   const trigger=flowOrigin;flowOrigin=null;
   if(!page.hidden){
    if(trigger?.isConnected&&trigger.getClientRects().length)trigger.focus({preventScroll:true});
    else pageTitle.focus({preventScroll:true});
   }
  }else if(dialog.open){
   dialog.close();
   dialog.removeAttribute('data-bill-info');
   if(detailTrigger&&!page.hidden)($(detailTrigger)||pageTitle).focus({preventScroll:true});
   detailTrigger='';
  }else return;
  revision++;phase='';clearTimeout(timer);
 }
 $('xPayerClose').onclick=close;
 dialog.addEventListener('cancel',event=>{event.preventDefault();close();});
 const back=()=>button('返回',close);
 const billBack=()=>page.hidden?[button('返回账单',billing)]:[];
 const same=(left,right)=>left&&right&&left.connection_id===right.connection_id&&left.binding_revision===right.binding_revision;

 const authStorage='jiusera.x.user-auth';
 const desktopPanel=$('xDesktopAdd'),desktopStatus=$('xDesktopAddStatus'),desktopActions=$('xDesktopAddActions');
 const desktopAddButton=$('xPayerBind'),desktopCancel=$('xDesktopAddCancel');
 const desktopNote=$('xDesktopAddNote'),desktopMessageText=$('xDesktopAddMessage');
 const authorizationErrors={
   X_DESKTOP_SESSION_UNAVAILABLE:'当前工作台无法恢复原授权。请检查原页面后再发起。',
   X_DESKTOP_APP_REQUIRED:'请先在开发者账单登记并启用 X App。',
   X_PAYER_SELECTION_REQUIRED:'请先在开发者账单确认当前开发者 App。',
   X_DESKTOP_APP_AMBIGUOUS:'当前付款方登记了多个 App，请在开发者账单确定本次使用的 App。',
   X_OWN_CLIENT_ID_REQUIRED:'请在开发者账单登记自己的 X Native App。',
   X_PAYER_SELECTION_CHANGED:'付款方或 App 已变化，请确认当前 App 后重新绑定。',
   X_AUTHORIZATION_IN_PROGRESS:'本机还有 X 授权未完成，请返回原授权页。',
   X_CALLBACK_PORT_BUSY:'桌面授权回调端口正忙。请在原授权页完成或取消后再试。',
   X_PHONE_AUTHORIZATION_IN_PROGRESS:'本机还有扫码授权未完成，请返回原扫码页。',
   X_AUTHORIZATION_ACCOUNT_MISMATCH:'X 返回的账号与所选运营号不同。原授权已保留。',
   X_SELECT_EXISTING_ACCOUNT:'X 返回的是已绑定账号。请从该账号处重新绑定。',
   X_AUTHORIZATION_DENIED:'你已在 X 官方页面拒绝授权。',
   X_AUTHORIZATION_RESULT_UNKNOWN:'本次授权没有确认保存。请核对原授权结果。'
 };
 const setupRequired=new Set(['X_DESKTOP_APP_REQUIRED','X_PAYER_SELECTION_REQUIRED',
   'X_DESKTOP_APP_AMBIGUOUS','X_OWN_CLIENT_ID_REQUIRED','X_PAYER_SELECTION_CHANGED']);
 const authLive=new Set(['STARTING','AWAITING_AUTHORIZATION','CLAIMING','CHECKING_PROFILE',
   'EXCHANGING','SESSION_ON_ORIGINAL_PROCESS']);
 let authorization=null,authBusy=false,authOpening=false,authCancelQueued=false,authTimer,authFocus=null,lastAuthValue=null;
 try{
   const prior=JSON.parse(sessionStorage.getItem(authStorage));
   if(/^[a-f0-9]{32}$/.test(prior?.request_id||'')&&
      (prior.target===null||/^x-[0-9]{1,19}$/.test(prior.target?.connection_id||'')&&
       /^[a-f0-9]{64}$/.test(prior.target?.binding_revision||'')))authorization=prior;
 }catch{}
 function saveAuthorization(next){
   authorization=next;
   try{if(next)sessionStorage.setItem(authStorage,JSON.stringify(next));else sessionStorage.removeItem(authStorage);}catch{}
 }
 function railFeedback(text='',controls=[]){
   desktopNote.hidden=!text;desktopMessageText.textContent=text;desktopActions.replaceChildren(...controls);
   desktopStatus.textContent=text;
 }
 function statusMessage(result){
   const error=result.error||result.result?.error;
   if(error)return ({
     X_HOST_OPEN_LINK_FAILED:'宿主未能打开网页。可重开原授权页或取消。',
     X_AUTHORIZATION_URL_INVALID:'授权地址未通过校验。',
     X_APP_BEARER_SECURE_CONTEXT_REQUIRED:'此工作台无法安全保存凭据。请在支持安全凭据录入的宿主重试。'
   })[error]||authorizationErrors[error]||message(Error(error));
   return ({STARTING:'正在准备本次授权…',AWAITING_AUTHORIZATION:'等待在 X 官方页面确认授权。',
     EXCHANGING:'正在核对授权结果…',CLAIMING:'正在核对手机确认…',CHECKING_PROFILE:'正在核对运营号身份…',
     SESSION_ON_ORIGINAL_PROCESS:'请回到发起扫码授权的原工作台。',
     BOUND:'X 账号已绑定。',CANCELLED:'本次授权已取消。',DENIED:'你已在 X 官方页面拒绝授权。',
     EXPIRED:'本次授权已过期，可以重新发起。'})[result.state]||'本次授权没有确认保存。';
 }
 const onAuthSurface=()=>phase==='user-authorization'&&shown();
 function authPanel(title,content=[],controls=[]){
   if(!onAuthSurface())show(title,'user-authorization',content,controls);
   else{
     const target=page.hidden?modal:inline;
     target.title.textContent=title;
     target.body.replaceChildren(...content);target.footer.replaceChildren(...controls);
   }
 }
 function updateAuth(result, foreground){
   const unchanged=lastAuthValue&&['state','transport','error','openFailed','qr_image','application','payer'].every(
     key=>lastAuthValue[key]===result[key]);
   lastAuthValue=result;
   const pending=authorization,live=authLive.has(result.state);
   const mobile=result.transport==='phone',inPanel=onAuthSurface();
   if(result.state==='BOUND'){
     const restoreFocus=inPanel||desktopPanel.contains(document.activeElement);
     desktopPanel.hidden=true;railFeedback();
     desktopStatus.textContent=statusMessage(result);
     saveAuthorization(null);authCancelQueued=false;
     if(inPanel)close();
     if(restoreFocus&&authorizationVisible()&&(!pending?.target||same(pending.target,selected()))){
       const trigger=authFocus?.getClientRects().length?authFocus:pending?.target?
         document.querySelector('#accounts .account-select[aria-current="true"]'):desktopAddButton;
       trigger?.focus({preventScroll:true});
     }
     authFocus=null;
     void refresh();
     return;
   }
   const cancellable=live&&!['EXCHANGING','SESSION_ON_ORIGINAL_PROCESS'].includes(result.state);
   const text=statusMessage(result),controls=[];
   if(cancellable)controls.push(button('取消授权',queueAuthCancel));
   if(result.openFailed)controls.push(button('打开原 X 授权页',()=>openAuthorizationPage(result,pending)));
   const code=result.error||result.result?.error;
   if(setupRequired.has(code))controls.push(button('打开开发者账单',billing));
   const showPanel=inPanel||(foreground&&(mobile||!!pending?.target));
   desktopPanel.hidden=showPanel||!live||!!pending?.target;
   desktopCancel.disabled=!cancellable;
   if(showPanel&&(!unchanged||!inPanel||!live)){
     const content=[make('p',text)];
     if(result.state==='AWAITING_AUTHORIZATION'&&mobile&&
        /^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(result.qr_image||'')){
       const qr=make('img',undefined,'x-payer-qr');qr.src=result.qr_image;qr.alt='扫码前往 X 官方授权';
       content.unshift(qr);
     }
     if(result.application&&result.payer)content.push(make('small',result.application+' · '+result.payer));
     authPanel(mobile?'扫码授权 X 账号':'X 账号授权',content,[back(),...controls]);
   }else if(!showPanel&&(foreground||!pending?.target)){
     if(live){desktopStatus.textContent=text;if(result.openFailed)railFeedback(text,controls);}
     else railFeedback(result.state==='CANCELLED'?'':text,controls);
   }
   if(live)return;
   saveAuthorization(null);
   authCancelQueued=false;
   desktopStatus.textContent=text;
   if(result.state==='CANCELLED'&&onAuthSurface())close();
   if(result.state==='CANCELLED'&&authFocus?.isConnected)authFocus.focus({preventScroll:true});
   authFocus=null;
 }
 async function openAuthorizationPage(result,pending){
   if(!pending||authOpening||authCancelQueued||authorization!==pending||!authorizationVisible()||
      (pending.target&&!same(pending.target,selected())))return;
   let url;
   try{url=new URL(result.authorization_url);}catch{}
   if(url?.origin!=='https://x.com'||url.pathname!=='/i/oauth2/authorize'||url.username||url.password||url.hash||
      url.searchParams.get('redirect_uri')!=='http://127.0.0.1:62197/x/callback'||
      url.searchParams.get('code_challenge_method')!=='S256'){
     updateAuth({...result,openFailed:false,error:'X_AUTHORIZATION_URL_INVALID'},true);return;
   }
   authOpening=true;
   try{
     await openLink(url.href);
     if(authorization===pending){railFeedback();updateAuth({...result,openFailed:false},true);}
   }catch{
     if(authorization===pending)updateAuth({...result,openFailed:true,error:'X_HOST_OPEN_LINK_FAILED'},true);
   }finally{authOpening=false;}
 }
 async function authRequest(operation,foreground=false){
   if(!authorization||authBusy)return;
   const pending=authorization,{request_id,target}=pending;
   authBusy=true;clearTimeout(authTimer);
   const fresh=operation==='start';
   if(operation==='cancel')authCancelQueued=false;
   try{
     const result=await (operation==='cancel'?
       safe('USER_AUTHORIZE_CANCEL',{request_id}):
       safe('USER_AUTHORIZE',{request_id,consent:true,...(target||{}),...(fresh?{}:{resume:true})}));
     if(authorization!==pending)return;
     if(result.state==='BOUND'){
       const receipt=result.transport==='phone'?result.receipt:result.result;
       if(!/^x-[0-9]{1,19}$/.test(receipt?.connection_id||'')||
          (target&&receipt.connection_id!==target.connection_id)||
          (result.request_id!=null&&result.request_id!==request_id))
         throw Error('X_AUTHORIZATION_RECEIPT_UNKNOWN');
     }
     const painted=lastAuthValue?.openFailed&&result.state==='AWAITING_AUTHORIZATION'
       ?{...result,openFailed:true,error:'X_HOST_OPEN_LINK_FAILED'}:result;
     updateAuth(painted,foreground&&authorizationVisible()&&(!target||same(target,selected())));
     if(fresh&&result.transport==='desktop'&&result.state==='AWAITING_AUTHORIZATION')
       void openAuthorizationPage(result,pending);
   }catch(error){
     if(authorization!==pending)return;
     if(authorizationErrors[error.message]||error.message==='X_BINDING_CHANGED'||error.message==='X_COST_OPTION_DISABLED')
       updateAuth({state:'FAILED',error:error.message},foreground&&authorizationVisible());
     else if(authorizationVisible()){
       const check=button('检查原授权',()=>authRequest('status',true));
       const text=operation==='cancel'?'取消结果待核。':'暂未确认原授权结果。';
       if(onAuthSurface())authPanel('X 账号授权',[make('p',text)],[back(),check]);
       else railFeedback(text,[check]);
     }
   }finally{
     authBusy=false;
     if(authorization&&authCancelQueued)void authRequest('cancel',true);
     else if(authorization&&!document.hidden)authTimer=setTimeout(()=>void authRequest('status'),1500);
   }
 }
 function queueAuthCancel(){
   if(!authorization||authCancelQueued)return;
   authCancelQueued=true;
   if(!authBusy)void authRequest('cancel',true);
 }
 function authorizeAccount(target=null){
   if(!authorizationVisible())return;
   if(target&&!same(target,selected()))return;
   if(authorization&&!(target?same(target,authorization.target):authorization.target===null)){
     show('X 账号授权','authorization-conflict',
       [make('p','还有另一笔原授权未完成，请先完成或取消原授权。')],[back()]);return;
   }
   if(authBusy)return;
   const fresh=!authorization;
   if(fresh){authFocus=document.activeElement;lastAuthValue=null;saveAuthorization({request_id:id(),target});}
   railFeedback();
   updateAuth(lastAuthValue||{state:'STARTING'},true);
   return authRequest(fresh?'start':'status',true);
 }
 desktopCancel.onclick=event=>{if(event.isTrusted)queueAuthCancel();};
 document.addEventListener('visibilitychange',()=>{
   if(document.hidden)clearTimeout(authTimer);
   else if(authorization)void authRequest('status');
 });
 async function profile(target){
  if(!target)return;
  const token=show('本号资料','profile',[],[back()]);
  function paint(record){
   if(token!==revision||!same(target,selected()))return;
   const p=record.profile||{},readAt=stamp(p.read_at);
   const rows=[['名称',p.name],['账号',p.username?'@'+p.username:null],['X 用户 ID',p.id],['简介',p.description],
              ['创建时间',p.created_at],['粉丝数',p.followers_count],['关注数',p.following_count],['帖子数',p.post_count]];
   const cells=rows.map(([name,value])=>make('p',name+' · '+(value??'未知')));
   if(/^https:\/\/pbs\.twimg\.com\/profile_images\/[A-Za-z0-9_./-]+$/.test(p.profile_image_url||'')){
    const img=make('img');img.src=p.profile_image_url;img.alt='本号头像';img.width=44;img.height=44;cells.unshift(img);
   }
   body.replaceChildren(...cells,make('small','来源 X 本号资料 · 上次核到 '+readAt));
  }
  try{paint(await safe('COST_PROFILE_SNAPSHOT',target));}catch(error){failure(token,error);}
  if(token!==revision)return;
  footer.replaceChildren(back(),button('粉丝名单',()=>followers(target)),button('手动核对资料',()=>{
   if(!same(target,selected()))return;
   promptPaid('核对本号资料','一次读取账号资料和粉丝总数。X 可能对 /users/me 计费，费用归原 App。',async()=>{
    await safe('COST_PROFILE_READ',{...target,request_id:id(),confirm:true});await refresh();return profile(target);
   },()=>profile(target));
  }));
 }
 function promptPaid(title,text,act,after,confirmation='确认本次读取'){
  const key=show(title,'confirm',[make('p',text)],[button('返回',after),
   button(confirmation,async e=>{
    e.currentTarget.disabled=true;
    try{await act();}catch(error){failure(key,error);}
   },'primary')]);
 }
 function authorizeFollowers(target){
  promptPaid('补授粉丝名单读取权限','在 X 官方为本号和原 App 新增 follows.read。返回时只做一次可能计费的同号身份核验，本次不读取名单。',async()=>{
   const started=await safe('COST_FOLLOWERS_AUTHORIZE',{...target,confirm:true});
   const handle=started.authorization_handle;
   if(!/^x-auth-[0-9a-f]{48}$/.test(handle||'')||!/^https:\/\/x\.com\/i\/oauth2\/authorize\?/.test(started.authorization_url||''))
    throw Error('X_AUTHORIZATION_RESULT_UNKNOWN');
   const key=show('等待 X 授权','followers-auth',
    [make('p','在 X 官方使用原账号完成授权，工作台会核对结果。')],
    [button('取消本次',async()=>{await safe('CANCEL',{authorization_handle:handle});await followers(target);})]);
   try{await openLink(started.authorization_url);}
   catch(error){failure(key,error);}
   async function poll(){
    if(key!==revision)return;
    try{
     const {authorization}=await safe('READ',{authorization_handle:handle});
     if(key!==revision)return;
     if(authorization.state==='BOUND'){
      await refresh();
      const account=selected();
      if(key===revision&&account?.connection_id===target.connection_id)await followers(account);
     }else if(['AWAITING_AUTHORIZATION','EXCHANGING'].includes(authorization.state))timer=setTimeout(poll,1000);
     else state.textContent=message(Error(authorization.result?.error||authorization.state));
    }catch(error){failure(key,error);}
   }
   void poll();
  },()=>followers(target),'同意并前往 X 授权');
 }

 async function followers(target,previous_request){
  if(!target||!same(target,selected()))return;
  const goBack=()=>profile(target);
  const key=show('粉丝名单','followers',[make('p','正在读取本机设置…')],[button('返回',goBack)]);
  try{
   const value=await safe('COST_FOLLOWERS_QUOTE',target);
   if(key!==revision||!same(target,selected()))return;
   const description=make('p',value.followers_count==null?'本号已存粉丝数未知。':
    '本号上次记录 '+value.followers_count+' 人 · '+stamp(value.observed_at));
   if(!value.enabled||!value.granted){
    const why=!value.enabled?'粉丝名单默认关闭，可在费用开关中启用。':
      value.grant_available?'当前 X 授权缺少 follows.read。':'本号未获粉丝名单权限，本版暂未开放补授。';
    body.replaceChildren(description,make('p',why));
    if(!value.enabled)footer.append(button('费用开关',()=>policy(target,()=>followers(target))));
    else if(value.grant_available)footer.append(button('补授权限',()=>authorizeFollowers(target), 'primary'));
    return;
   }
   const limit=make('input');limit.type='number';limit.min='1';limit.max='1000';limit.step='1';limit.required=true;
   limit.value=value.followers_count!=null&&value.followers_count>0?Math.min(20,value.followers_count):20;
   const estimate=make('small');
   const updateEstimate=()=>{const count=limit.valueAsNumber;if(Number.isInteger(count)&&count>=1&&count<=1000)
    estimate.textContent='最多 '+count+' 人，预计上限 '+money(count*value.unit_estimate_usd)+' · 实际由 X 按返回资源计费。';
    else estimate.textContent='填写本页最多读取人数（1–1000）。';};
   limit.addEventListener('input',updateEstimate);updateEstimate();
   body.replaceChildren(description,labelled('本次最多读取人数',limit),estimate);
   footer.append(button('确认本次读取',async e=>{
    if(key!==revision||!same(target,selected())||!limit.reportValidity())return;
    e.currentTarget.disabled=true;limit.disabled=true;
    const request_id=id();
    try{
     const page=await safe('COST_FOLLOWERS_READ',{...target,request_id,confirm:true,max_results:limit.valueAsNumber,
      ...(previous_request?{previous_request}:{})});
     if(key!==revision||!same(target,selected()))return;
     if(page.state!=='OBSERVED'){state.textContent='本次结果待核，未自动重读。';return;}
     const users=(page.users||[]).map(user=>make('p',user.name+' · @'+user.username,'x-payer-block'));
     show('粉丝名单','followers-result',[make('small','X 本次返回 '+page.received_count+' 人 · '+stamp(page.observed_at)+
      (page.partial?' · 部分结果':'')),...(users.length?users:[make('p','本页未返回粉丝。')])],
      [button('返回',goBack),...(page.has_next?[button('下一页 · 重新确认',()=>followers(target,request_id))]:[])]);
    }catch(error){failure(key,error);}
   },'primary'));
  }catch(error){failure(key,error);}
 }

 const notificationLabels={'post.delete':'删帖','oauth.revoke':'OAuth 撤销',
   'follow.follow':'新关注','follow.unfollow':'取消关注'};
 async function notificationPanel(target,notice=''){
  if(!target||!same(target,selected()))return;
  const key=show('账号通知','activity',[make('p','正在读取本机记录…')],[back()]);
  try{
   const record=await safe('ACTIVITY_STATUS',target);
   if(key!==revision||!same(target,selected()))return;
   if(record.available===false){
    body.replaceChildren(make('p','官网通知接收尚未开通。'));
    if(Object.keys(record.subscriptions).length){
     body.append(make('p','原订阅记录仍在。'));
     footer.append(button('停用原订阅',()=>promptPaid('停用原订阅','取消原 App 下本号的原订阅，端点价格待核。',async()=>{
      await safe('ACTIVITY_CONFIGURE',{...target,action:'DISCONNECT',confirm:true});
      return notificationPanel(target);
     },()=>notificationPanel(target),'确认停用')));
    }
    return;
   }
   const list=make('div',undefined,'x-payer-block');
   for(const [type,label] of Object.entries(notificationLabels)){
    const upstream=record.subscriptions[type];
    const text=type==='oauth.revoke'?(record.enabled?'等待官方事件':'支持后默认接收'):
      upstream==='ACTIVE'?(type.startsWith('follow.')&&!record.follow?'本机已停收，X 订阅仍待取消':'已订阅'):
       upstream==='START_UNKNOWN'?'开通结果待核':upstream==='STOP_UNKNOWN'?'关闭结果待核':
       type==='post.delete'&&!record.enabled?'支持并授权后默认接收':'未订阅';
    list.append(make('div',label+' · '+text));
   }
   const entries=make('div',undefined,'x-payer-block');
   let painted='';
   function paintNotices(notices){
    const marker=JSON.stringify(notices);
    if(painted===marker)return;
    painted=marker;
    entries.replaceChildren(make('strong','本号已收到'));
    for(const event of [...notices].reverse()){
     entries.append(make('p',notificationLabels[event.event_type]+' · '+new Date(event.occurred_at).toLocaleString()+
      (event.source_id?' · 用户 '+event.source_id:event.post_id?' · 帖子 '+event.post_id:'')));
    }
    if(!notices.length)entries.append(make('small','当前没有可核对的通知。'));
   }
   paintNotices(record.notices);
   let reading=false;
   async function inbox(){
    if(key!==revision||!same(target,selected())||reading)return;
    clearTimeout(timer);
    if(!document.hidden){
     reading=true;
     try{
      const result=await safe('ACTIVITY_POLL',target);
      if(key===revision&&same(target,selected()))paintNotices(result.notices);
      if(result.has_more&&key===revision){timer=setTimeout(inbox,150);return;}
     }catch(error){failure(key,error);}
     finally{reading=false;}
    }
    if(key===revision)timer=setTimeout(inbox,10000);
   }
   const controls=make('div',undefined,'x-payer-entries');
   function action(op,title,copy){
    promptPaid(title,copy,async()=>{
     await safe('ACTIVITY_CONFIGURE',{...target,action:op,confirm:true});
     return notificationPanel(target);
    },()=>notificationPanel(target),'确认此项操作');
   }
   controls.append(button('生成接入资料',async()=>{
    try{
     const data=await safe('ACTIVITY_ENROLL',{...target,confirm:true});
     if(key!==revision||!same(target,selected()))return;
     show('同号通知接入资料','activity-enroll',[
      make('p','请让此 App 的管理员把这份非秘密资料交给 Jiusera 官网配置人员。'),
      make('pre',JSON.stringify(data,null,2),'x-payer-post'),
      make('small','生成及查看资料不请求 X。官网回执就绪后再连接。')
     ],[button('返回',()=>notificationPanel(target))]);
    }catch(error){failure(key,error);}
   }));
   if(!record.enabled)controls.append(button('连接通知',()=>action('CONNECT','连接原 App 的通知',
      '经原 App 授权的删帖和撤销事件默认接收。X 事件价格表列为不计费，订阅和核对端点单价待核。')));
   else {
    const stillSubscribed=record.subscriptions['follow.follow']||record.subscriptions['follow.unfollow'];
    const follow=record.follow||stillSubscribed?['FOLLOW_OFF','关闭关注与取关通知','将取消本号已登记的两类通知，保留删帖与撤销通知。']:
      ['FOLLOW_ON','开启关注与取关通知','X 公布 $0.010／事件。工作台关闭时，订阅仍可能按事件计费。'];
    controls.append(button(follow[1],()=>action(...follow)));
   }
   if(record.enabled||Object.keys(record.subscriptions).length){
    controls.append(button('停用全部通知',()=>action('DISCONNECT','停用原 App 下本号全部通知',
     '尝试取消本插件登记的订阅；停收后未核实远端取消前仍显示待处理。')));
    controls.append(button('核对订阅',()=>action('RECONCILE','核对原 App 订阅','仅查本号在 X 的订阅状态，端点价格待核。')));
   }
   if(record.enabled)controls.append(button('检查收到的通知',inbox));
   body.replaceChildren(make('p','按本号和原 App 隔离 · 新关注和取消关注默认关闭。'),list,controls,entries);
   if(record.enabled)timer=setTimeout(inbox,100);
   state.textContent=notice;
  }catch(error){failure(key,error);}
 }

 function allProfiles(){
  promptPaid('批量更新粉丝总数','每个已启用资料读取的绑定账号最多请求一次 /users/me，费用归各自 App。端点价格未单列。',async()=>{
   const key=revision;
   const result=await safe('COST_PROFILE_READ_ALL',{request_id:id(),confirm:true});
   if(shown()&&key===revision){
    const accounts=result.accounts||[],success=accounts.filter(row=>row.state==='OBSERVED').length;
    show('粉丝总数更新','profile-all',[make('p',accounts.length?'已更新 '+success+' 个账号 · 待核 '+(accounts.length-success)+' 个。':'当前没有开启资料读取的绑定账号。')],
     [button('完成',close)]);
   }
   await refresh();
  },close);
 }


 const reportNames={posts:'本机已知发帖量',impressions:'曝光',media_views:'媒体观看',engagements:'互动总量',likes:'喜欢',
   retweets:'转发',quote_tweets:'引用',replies:'回复',bookmarks:'书签',shares:'分享',unlikes:'取消喜欢',follows:'关注',
   unfollows:'取关',app_install_attempts:'应用安装尝试',app_opens:'打开应用',detail_expands:'展开详情',email_tweet:'邮件分享',
   hashtag_clicks:'话题点击',permalink_clicks:'固定链接点击',url_clicks:'网址点击',user_profile_clicks:'资料页点击',
   cta_url_clicks:'视频行动链接点击',cta_watch_clicks:'视频观看按钮点击',play_from_tap:'点击播放',playback25:'播放至 25%',
   playback50:'播放至 50%',playback75:'播放至 75%',playback_complete:'完整播放',playback_start:'开始播放',
   video_views:'视频观看',watch_time_ms:'观看时长（毫秒）',impression_count:'累计曝光',like_count:'累计喜欢',
   repost_count:'累计转发',reply_count:'累计回复',quote_count:'累计引用',bookmark_count:'累计书签',delta:'相邻采样粉丝差值'};
 async function reportPanel(target,preferred='local'){
  if(!target||!same(target,selected()))return;
  const token=show('七天运营报表','report',[make('p','正在读取同号报表…')],[back()]);
  try{
   const result=await safe('COST_REPORT',target);
   if(token!==revision||!same(target,selected()))return;
   const titles={local:'本机回执 · 按发帖日',post:'X 帖子分析 · 官方逐日',media:'X 视频分析 · 官方逐日',
    follower_samples:'粉丝 · 本机采样差值'};
   const captions={local:'只覆盖已知回执和可信本号缓存。互动是本帖累计值，按发帖日归组。0 篇只表示本机窗口未找到。',
    post:'按 X 的事件日期聚合，仅覆盖本机能证明归属的近期帖子。各日资源覆盖可不同。',
    media:'仅覆盖同号原回执已核到的视频或 GIF；未知媒体与缺字段留空。',
    follower_samples:'仅比较相邻 UTC 日期的实际采样。这个变化量没有逐次关注和取关的事件含义。'};
   const source=make('select'),metric=make('select'),chart=make('div',undefined,'x-report-chart');
   const states={OFF:'采集关闭',NOT_COLLECTED:'待采集',NO_KNOWN_POSTS:'没有可核对归属的本号帖子',
    NO_KNOWN_MEDIA:'没有可核对归属的视频或 GIF',RESULT_UNKNOWN:'原查询待核，未自动重读',PARTIAL:'覆盖不全',
    BINDING_CHANGED_THIS_WINDOW:'本统计窗口已换授权，下一窗口继续采集。'};
   for(const [name,label] of Object.entries(titles)){
    const option=make('option',label);option.value=name;source.append(option);
   }
   source.value=preferred;
   function draw(){
    const name=source.value,data=result.sources[name]||{state:'OFF'},key=metric.value;
    const points=result.dates.map(date=>{
     if(name==='follower_samples')return data[date]||null;
     const day=data.daily?.[date];
     if(name==='local')return key==='posts'&&day?{value:day.posts}:day?.metrics?.[key]||null;
     return day?.[key]||null;
    });
    const values=points.filter(Boolean).map(point=>point.value);
    const items=[make('small',captions[name])];
    if(data.state&&data.state!=='OBSERVED')items.push(make('p',states[data.state]||message(Error(data.state))));
    if(data.resources!=null)items.push(make('small','本次范围 '+data.resources+' 项'+(data.observed_at?' · '+stamp(data.observed_at):'')));
    if(data.new_fields_next_window?.length)items.push(make('small','新开启的指标将在下一统计窗口采集，避免对本窗口重复读取。'));
    if(name==='local'&&data.cached_metrics_observed_at)items.push(make('small','本机缓存核到 '+stamp(data.cached_metrics_observed_at)));
    if(!values.length){chart.replaceChildren(...items,make('p','这一指标暂无可核数据。'));return;}
    const ns='http://www.w3.org/2000/svg';
    const svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 560 132');
    svg.setAttribute('aria-hidden','true');
    const max=Math.max(0,...values),min=Math.min(0,...values);
    const coords=points.map((point,i)=>point&&[28+i*84,108-(point.value-min)/(max-min||1)*83]);
    let start=null;
    for(const point of coords){
     if(point){
      if(start){
       const line=document.createElementNS(ns,'line');
       for(const [k,v] of Object.entries({x1:start[0],y1:start[1],x2:point[0],y2:point[1],stroke:'currentColor','stroke-width':3}))
        line.setAttribute(k,v);
       svg.append(line);
      }
      const dot=document.createElementNS(ns,'circle');
      for(const [k,v] of Object.entries({cx:point[0],cy:point[1],r:4,fill:'currentColor'}))dot.setAttribute(k,v);
      svg.append(dot);
     }
     start=point;
    }
    const readout=make('div',undefined,'x-report-values');
    result.dates.forEach((date,i)=>{
     const point=points[i],cell=make('span',date.slice(5)+' · '+(point?.value??'—'));
     if(point?.contributors!=null)cell.title='有值资源 '+point.contributors;
     if(point?.from_at)cell.title=stamp(point.from_at)+' → '+stamp(point.to_at);
     readout.append(cell);
    });
    chart.replaceChildren(...items,svg,readout);
   }
   function choose(){
    const name=source.value,data=result.sources[name],days=Object.values(data?.daily||{});
    const available=name==='follower_samples'?['delta']:name==='local'?['posts',...new Set(days.flatMap(row=>Object.keys(row.metrics)))]:[...new Set(days.flatMap(Object.keys))];
    const options=available.map(key=>{const o=make('option',reportNames[key]||key);o.value=key;return o;});
    metric.replaceChildren(...options);metric.disabled=!available.length;draw();
   }
   source.onchange=choose;metric.onchange=draw;choose();
   body.replaceChildren(make('p',result.dates[0]+' – '+result.dates.at(-1)+'（UTC）'),
    labelled('数据来源',source),labelled('指标',metric),chart);
   footer.replaceChildren(back(),button('采集和通知设置',()=>policy(target,()=>reportPanel(target,source.value))));
  }catch(error){failure(token,error);}
 }

 const priceRows=[
  ['普通发帖','$0.015／请求'],['带链接发帖','$0.200／请求'],['发帖前查重、原单原帖核对','Posts Read $0.005／返回资源'],
  ['上传图片、查媒体处理','端点价格待核'],['查 X Credits 余额','端点价格待核'],
  ['本号资料、粉丝总数','User Read 通用 $0.010／返回用户；/users/me 端点价格待核'],
  ['粉丝名单','$0.010／返回关系资源'],['关注与取关通知','$0.010／事件'],
  ['删帖通知','X 事件价格表列不计费'],['OAuth 撤销通知','X 事件价格表列不计费'],
  ['帖子、视频分析','端点价格待核'],['本机回执、账单快照','零新增 X 请求']
 ];
 function rateTable(){
  const table=make('table',undefined,'x-rate-table'),head=make('tr');
  for(const label of ['操作','X 公布价格或核实状态'])head.append(make('th',label));
  const thead=make('thead'),tbody=make('tbody');thead.append(head);
  for(const [action,price] of priceRows){
   const row=make('tr');const title=make('th',action);title.scope='row';row.append(title,make('td',price));tbody.append(row);
  }
  table.append(thead,tbody);return table;
 }

 const policies={
  legacy_identity:['桌面续绑身份核验','端点价格未单列。首次授权的独立同意仍按单次处理。'],
  profile_refresh:['资料与粉丝总数','同一份 /users/me。端点价格未单列。'],
  report_local:['本机七天运营报表','使用本机原回执与缓存，零新增 X 请求。'],
  report_exposure:['官方逐日曝光与观看','费用归原 App，分析端点价格待核。'],
  report_engagement:['官方逐日互动','与曝光共用同一帖子分析请求。端点价格待核。'],
  report_media:['官方逐日视频分析','只查原回执证明归属的媒体。分析端点价格待核。'],
  balance_read:['手动查 X Credits 余额','仅用该 App 的受管凭据。无自动心跳，端点价格待核。'],
  followers_list:['粉丝名单','只允许手动逐页确认。已公布 · $0.010/返回关系资源。'],
  original_read:['原帖核对','已公布 · 帖子读取通用价。关闭时原单保持待核，发送流程暂停。'],
  preflight:['发布前查重','已公布 · 帖子读取通用价，按原发帖委托范围。'],
  media_upload:['媒体传输','尚无明确价 · 官方价目未单列媒体上传。'],
  media_status:['媒体处理状态','尚无明确价 · 未单列状态查询端点。'],
  post_text:['普通发帖','已公布 · $0.015/请求。'],
  post_links:['带链接发帖','已公布 · $0.200/请求。']
 };
 async function policy(target,returnTo){
  const token=show('账号费用控制','limits',[make('p','正在读本机设置…')],[button('返回',returnTo)]);
  try{
   const value=await safe('COST_SETTINGS',target);
   if(token!==revision)return;
   const fields=make('div',undefined,'x-payer-policy');
   const rate=make('select');
   for(const [key,label] of [['OFF','只手动'],['DAILY','每日'],['HOURLY','每小时']]){
    const option=make('option',label);option.value=key;rate.append(option);
   }
   rate.value=value.frequency;rate.disabled=!value.options.profile_refresh;
   const save=async(change,enabled,extra={})=>{
    try{
     await safe('COST_SAVE',{...target,change,enabled,confirm:true,...extra});
     if(token===revision)await policy(target,returnTo);
     monitor='';profilePolicy=null;
    }catch(error){failure(token,error);}
   };
   Object.entries(policies).forEach(([key,[label,help]])=>{
    const field=make('div',undefined,'x-payer-block'),input=make('input');input.type='checkbox';input.checked=value.options[key];
    input.setAttribute('role','switch');
    input.onchange=e=>{
     if(!e.isTrusted)return;
     input.disabled=true;
     if(input.checked&&['report_exposure','report_engagement','report_media'].includes(key)){
      const confirmation=show('开启 '+label,'report-consent',[make('p',help),
       make('small','每个 UTC 统计窗口仅按原绑定和可证资源采集。可随时关闭。')],
       [button('取消',()=>policy(target,returnTo)),button('同意此 App 采集',async()=>{
        try{
         await safe('COST_SAVE',{...target,change:key,enabled:true,confirm:true});
         if(confirmation===revision)await policy(target,returnTo);
         void auto();
        }catch(error){failure(confirmation,error);}
       },'primary')]);
      return;
     }
     void save(key,input.checked,key==='profile_refresh'?{frequency:input.checked?rate.value:'OFF'}:{});
    };
    const cb=labelled(label,input);cb.className='x-payer-consent';
    field.append(cb,make('small',help));
    if(key==='profile_refresh'){
     const scope=make('select');
     for(const [value,text] of [['CURRENT','当前账号'],['ALL','所有已开启账号']]){
      const item=make('option',text);item.value=value;scope.append(item);
     }
     scope.value=stored(profileScopeKey,'CURRENT');
     scope.onchange=e=>{if(e.isTrusted)remember(profileScopeKey,scope.value);};
     field.append(labelled('自动更新频率',rate),labelled('本工作台自动更新范围',scope));
    }
    fields.append(field);
   });
   rate.onchange=e=>{if(e.isTrusted)void save('profile_refresh',true,{frequency:rate.value});};
   body.replaceChildren(make('p',value.route_id?'设置适用于该账号的原 App 和付款归属。':'设置适用于该账号的现有授权 App。'),
    make('p',value.publication_spending.enabled?'本号原发帖费用总开关已开启。':'本号原发帖费用总开关已关闭。'),
    fields,button('账号通知与订阅',()=>notificationPanel(target)),
    make('small','查看本机余额快照零新增请求。User Read 通用价为 $0.010/返回用户，/users/me 未单列。X 的 UTC 日内去重为尽力机制，实际费用以 X Console 为准。'));
  }catch(error){failure(token,error);}
 }
 function billing(){
  close();
  if(page.hidden)return openBilling();
 }
 function billingCredential(target){
  requestedCredential=target;
  return billing();
 }
 function reloadBilling(token){
  if(token!==revision||!shown())return;
  close();
  if(page.hidden)return openBilling();
  return readBilling();
 }
 async function openRegistrationConsole(){
  if(consoleOpening)return;
  consoleOpening=true;
  consoleFeedback='正在打开 X Developer Console…';
  registrationConsole.setAttribute('aria-disabled','true');
  if(!registration.hidden&&!railSetup?.attempted)registrationStatus.textContent=consoleFeedback;
  try{
   await openLink(consoleURL);
   consoleFeedback='';
  }catch{
   consoleFeedback='未确认打开 X Developer Console，可重试。';
  }finally{
   consoleOpening=false;
   registrationConsole.removeAttribute('aria-disabled');
   if(!page.hidden&&!registration.hidden&&!railSetup?.attempted)registrationStatus.textContent=consoleFeedback;
  }
 }
 async function bindDeveloper(){
  if(!page.hidden||consoleOpening)return;
  void openRegistrationConsole();
  await openBilling();
 }
 let railAppKey=null;
 const appKey=group=>group?.balance_target?.removal_revision?group.route_id+':'+group.balance_target.removal_revision:null;
 function railSignal(signal,hint){
  railState.dataset.state=signal;
  railState.setAttribute('aria-label',hint);
  railHint.textContent=hint;
 }
 function paintBillRail(data,snapshot){
  const payer=data.current_payer;
  const payerApps=(data.groups||[]).filter(group=>payer&&group.payer===payer);
  const app=payerApps.length===1?payerApps[0]:null;
  const empty=snapshot.state==='NOT_CONFIGURED',choose=snapshot.state==='SELECT_REQUIRED';
  const pending=Boolean(railSetup?.attempted&&!railSetup.addApp);
  const current=!empty&&!choose&&!pending?appKey(app):null;
  const link=current?app.balance_connection:null;
  const connected=link?.state==='OBSERVED'&&Number.isFinite(link.observed_at);
  const signal=connected?'connected':link?.state==='FAILED'?'failed':link?.state==='CHECKING'?'checking':'inactive';
  const status=pending?'请核对本机登记':empty?'尚未绑定开发者 App':choose?'等待确认当前账户':
   connected?'本次工作台会话已验证当前 App 凭据 · '+stamp(link.observed_at):
   link?.state==='FAILED'?'本次查询未成功，当前 App 凭据未核实':
   link?.state==='CHECKING'?'正在查询当前 App 余额':
   app?.balance?'仅有上次读取的余额 · '+stamp(app.balance.observed_at)+'。当前凭据未核实':
   app?'App 已登记，等待首次验证':payerApps.length?'等待确认唯一的当前 App':'等待确认当前账户';
  const name=pending?'登记待核':empty?'尚未绑定':choose?'尚未选择':app?.name||(payerApps.length?'待确认 App':'暂无法核实');
  if(current!==railAppKey)railActions.open=false;
  railAppKey=current;
  const key=JSON.stringify([name,current,empty,choose,pending,status,signal]);
  if(key===billRailKey)return;
  billRailKey=key;
  if(railName.textContent!==name)railName.textContent=name;
  railSignal(signal,status);
  railName.title=name;
  railBind.hidden=!empty&&!choose&&!pending;
  railBind.textContent=pending?'登记待核':choose?'选择':'绑定';
  railBind.setAttribute('aria-label',pending?'核对开发者账户登记':choose?'选择开发者账户':'绑定开发者账户');
  railBind.setAttribute('aria-controls',choose&&!pending?'xPayerSubpage':'xPayerRailRegistration');
  railBind.onclick=event=>{
   if(event.isTrusted)void (choose&&!pending?chooseDeveloper(data,event.currentTarget):setup(railSetup?.expected??null));
  };
  railToggle.hidden=!railBind.hidden;
  if((empty||pending)&&registration.hidden&&!registrationCollapsed)setup(railSetup?.expected??null,false,false);
 }
 function showBilling(visible){
  if(visible===!page.hidden)return;
  page.hidden=accountRail.hidden=!visible;
  if(visible){
   accountRail.removeAttribute('data-expanded');railToggle.setAttribute('aria-expanded','false');
   billRailKey='';railAppKey=null;railBind.hidden=true;railToggle.hidden=false;railName.textContent='正在读取…';
   railName.removeAttribute('title');railActions.hidden=true;railActions.open=false;
   railSignal('inactive','正在核对本机记录');
   renderedBillingPeriod=null;
   registrationCollapsed=false;
   billTab(billTabs[0]);
   void readBilling();
  }
  else{
   billingRequest++;
   detailScope=null;
   chart.update();
   railAppKey=null;railActions.open=false;
   abandonRailSubmission();
   requestedCredential=null;
   close();
   registration.hidden=true;railBind.setAttribute('aria-expanded','false');
   removal.hidden=true;
  }
 }
 const recharge=iconButton('external','去 X 充值',()=>openLink(consoleURL),'primary');
 recharge.id='xBillRecharge';
 function showBillDetail(title,content,trigger){
  detailTrigger=trigger.id;
  show(title,'bill-detail',[content],[],true);
 }
 const originButton=iconButton('info','',event=>{
  if(originData)showBillDetail('数据来源与口径',originData,event.currentTarget);
 });
 originButton.id='xBillSources';
 originButton.title='数据来源与口径';
 originButton.setAttribute('aria-label',originButton.title);
 originButton.setAttribute('aria-controls','xPayerDialog');
 originButton.setAttribute('aria-haspopup','dialog');
 let originData=null;
 $('xBillTrendActions').append(originButton,recharge);
 function appBalanceControls(group,tools,isCurrent){
  const lines=make('div');
  const status=make('small',undefined,'x-bill-balance-state');
  status.setAttribute('role','status');
  const target=group.balance_target;
  if(!target){
   status.textContent='请先在开发者账户中确定唯一的当前 App。';
   return status;
  }
  const fix=iconButton('gear','配置 App 凭据',event=>{
   if(!isCurrent())return;
   openRailCredential({payer:group.payer,route:target.payer_route},event.currentTarget);
  });
  const consoleButton=iconButton('external','打开 X Developer Console',async()=>{
   if(!isCurrent())return;
   try{await openLink(consoleURL);}
   catch(error){if(isCurrent())status.textContent='X 拒绝查询，未能打开官方控制台。';}
  });
  consoleButton.hidden=true;
  tools.append(fix,consoleButton);
  const control=iconButton('refresh','查本 App 余额',async()=>{
   if(!isCurrent()||balanceReads.has(group.route_id))return;
   if(!target.removal_revision){
    status.textContent='请在开发者账户设置中确认唯一的当前 App。';
    return;
   }
   balanceReads.add(group.route_id);
   const visibleApp=()=>!page.hidden&&railAppKey===appKey(group);
   const showConnection=(state,hint)=>{
    if(!visibleApp())return;
    billRailKey='';railSignal(state,hint);
   };
   control.disabled=true;consoleButton.hidden=true;
   status.textContent='正在查询本 App 余额…';
   showConnection('checking','正在查询当前 App 余额');
   try{
    const result=await safe('PAYER_BALANCE_REFRESH',{
     payer:group.payer,target,mode:'MANUAL',request_id:id(),confirm:true
    });
    if(result.state==='OBSERVED'){
     balanceChanged();
     if(visibleApp())await readBilling();
     return;
    }
    showConnection('failed','本次查询未成功，当前 App 凭据未核实');
    if(!isCurrent())return;
    const code=result.code||result.state;
    consoleButton.hidden=code!=='X_HTTP_403';
    status.textContent=({
     X_APP_BEARER_REQUIRED:'尚未保存本 App 的 Bearer Token。',
     X_HTTP_401:'X 未接受本 App 的 Bearer Token，请检查凭据。',
     X_KEYCHAIN_ACCESS_REQUIRED:'暂时无法从钥匙串读取本 App 的凭据。',
     X_HTTP_403:'X 拒绝本 App 查询余额，请在官方控制台检查权限。',
     X_HTTP_429:'X 已限流，保留上次余额。',
     RATE_LIMITED:'X 已限流，保留上次余额。',
     WAITING:'仍在 X 限流等待期，保留上次余额。',
     RESULT_UNKNOWN:'本次查询结果待核，保留上次余额。',
     X_APP_BINDING_CHANGED:'当前 App 已变化，请返回开发者账单。'
    })[code]||'暂时无法查询本 App 余额，保留上次读数。';
   }catch(error){
    showConnection('failed','本次查询未成功，当前 App 凭据未核实');
    if(isCurrent())status.textContent=message(error);
   }finally{
    balanceReads.delete(group.route_id);control.disabled=false;
   }
  });
  control.title='查询一次 X Credits 余额。X 未单独公布本接口价格。';
  lines.append(status);
  tools.prepend(control);
  return lines;
 }
 async function readBilling(keepShown=false){
  const request=++billingRequest,periodValue=billingPeriod;
  const isCurrent=()=>request===billingRequest&&!page.hidden;
  pageBody.setAttribute('aria-busy','true');
  const retainPeriod=keepShown&&Boolean(renderedBillingPeriod);
  pageBody.toggleAttribute('data-retain-period',retainPeriod);
  pageStatus.textContent=retainPeriod?'':'正在读本机原回执…';retry.hidden=true;
  if(!keepShown){
   billTools.hidden=billMetrics.hidden=billNav.hidden=true;
   billTabs.forEach(tab=>{$(tab.getAttribute('aria-controls')).hidden=true;});
  }
  try{
   const data=await safe('PAYER_DIRECTORY',{period:periodValue});
   if(!isCurrent())return;
   const snapshot=await safe('PAYER_BALANCE_SNAPSHOT',{period:periodValue});
   if(!isCurrent())return;
   if((data.current_payer||null)!==(snapshot.payer||null))throw Error('X_PAYER_SELECTION_CHANGED');
   const credentialAppChanged=!registration.hidden&&railSetup?.credential&&!isCurrentCredential(data,railSetup.credential);
   if(credentialAppChanged){
    abandonRailSubmission();collapseRegistration();railSetup=null;
   }
   paintBillRail(data,snapshot);
   paintRemoval(data);
   const selectedApp=(data.groups||[]).find(group=>
    data.current_payer&&group.payer===data.current_payer&&group.route_id===data.explicit_current_route);
   const nextScope=JSON.stringify([data.current_payer,appKey(selectedApp),data.period_utc]);
   if(phase==='bill-detail'&&detailScope!==nextScope)close();
   detailScope=nextScope;
   const historyScope=snapshot.history;
   const chartHistory=snapshot.state==='CURRENT'&&snapshot.period_utc===data.period_utc&&appKey(selectedApp)&&
    historyScope?.payer_route===selectedApp.route_id?historyScope:null;
   chart.update(chartHistory,data.period_utc,retainPeriod&&renderedBillingPeriod!==periodValue);
   const quick=(name,text,label,run)=>{
    const control=iconButton(name,text,run);
    control.title=label;control.setAttribute('aria-label',label);
    return control;
   };
   const actions=[quick('swap',data.current_payer?'换绑':'选择账户',data.current_payer?'换绑开发者账户':'选择开发者账户',
    event=>chooseDeveloper(data,event.currentTarget))];
   if(data.current_payer)actions.push(quick('plus','登记 App','登记本账户 App',
    event=>setup(data.current_payer,true,true,event.currentTarget)),
    quick('gear','刷新设置','余额刷新设置',()=>balanceSettings(data.current_payer)));
   const metrics=[],balance=snapshot.balance;
   for(const [key,name,label,value] of [['total','wallet','总余额',balance?.total_balance],
     ['credit','credit_card','预付余额',balance?.prepaid_balance],
     ['grant','gift','赠额余额',balance?.free_balance],
     ['spend','receipt','官方消费',snapshot.official_total]]){
    const box=make('div',undefined,'x-payer-metric x-payer-metric-'+key);
    const caption=make('span',label,'x-payer-metric-label'),number=make('strong',money(value));
    caption.prepend(iconWell(name));number.toggleAttribute('data-unknown',!Number.isFinite(value));
    if(key==='total'&&Number.isFinite(value)){
     box.dataset.balanceTone=value>=10?'green':value<=1?'red':'transition';
     if(box.dataset.balanceTone==='transition')box.style.setProperty('--x-bill-balance-progress',(value-1)/9*100+'%');
    }
    box.append(caption,number);
    if(key==='grant'&&Array.isArray(balance?.free_grants)&&balance.free_grants.length){
     const grants=iconButton('info','',event=>{
      const rows=balance.free_grants.map(grant=>{
       const date=typeof grant.expires_at==='string'?new Date(grant.expires_at):null;
       return [date&&Number.isFinite(date.getTime())?date.toLocaleString():'未知',money(grant.amount)];
      });
      showBillDetail('赠额到期明细',detailTable('赠额到期明细',['到期时间','金额（USD）'],rows),event.currentTarget);
     },'x-bill-detail-trigger');
     grants.id='xBillGrantDetails';grants.title='赠额到期明细';
     grants.setAttribute('aria-label',grants.title);
     grants.setAttribute('aria-controls','xPayerDialog');grants.setAttribute('aria-haspopup','dialog');box.append(grants);
    }
    metrics.push(box);
   }
   const makeGroup=(group,active)=>{
    const node=make('section',undefined,'x-payer-block x-bill-app');
    const title=make('div',undefined,'x-payer-account x-bill-ledger-head'),tools=make('div',undefined,'x-payer-entries oa-peer-actions');
    if(active)tools.append(iconButton('bell','余额提醒',()=>reminder(group)));
    const balanceStatus=active?appBalanceControls(group,tools,isCurrent):null;
    const identity=make('div',undefined,'x-bill-app-name');
    identity.append(iconWell('accounts'),make('strong',group.name));title.append(identity,tools);node.append(title);
    if(balanceStatus)node.append(balanceStatus);
    for(const row of group.accounts||[]){
     const id={connection_id:row.connection_id,binding_revision:row.binding_revision};
     const line=make('div',undefined,'x-payer-account x-bill-ledger-row');
     const figures=make('div',undefined,'x-bill-ledger-data');
     figures.append(make('strong',row.handle));
     if(row.posts>0)figures.append(make('small','已确认 '+row.posts+' 帖'));
     if(row.media>0)figures.append(make('small','媒体 '+row.media));
     if(row.unknown>0)figures.append(make('small','待核 '+row.unknown));
     if(!active&&row.posts>0)figures.append(make('small','本机估算 '+money(row.estimate_usd)));
     line.append(figures);
     if(active&&!row.historical)line.append(iconButton('gear','费用开关',()=>policy(id,billing)));
     node.append(line);
    }
    return node;
   };
   const active=[],history=[];
   for(const group of data.groups||[]){
    const current=Boolean(data.current_payer&&group.payer===data.current_payer);
    (current?active:history).push(makeGroup(group,current));
   }
   const apps=$('xBillApps');apps.replaceChildren(...active);apps.hidden=!active.length;
   billToolActions.replaceChildren(...actions);
   billMetrics.replaceChildren(...metrics);
   originData=make('div',undefined,'x-bill-detail-data x-bill-detail-columns');
   const official=make('section',undefined,'x-bill-official');
   const sources=make('dl',undefined,'x-bill-detail-source');
   sources.append(make('dt','余额来源'),make('dd','X Credits 快照'),
    make('dt','上次读取'),make('dd',Number.isFinite(balance?.observed_at)?stamp(balance.observed_at):'未读取'),
    make('dt','消费账期'),make('dd',data.period_utc+'（UTC）'),
    make('dt','曲线来源'),make('dd',chartHistory?.source==='X_OFFICIAL_TRANSACTION_HISTORY'?'X 官方交易记录':
     chartHistory?.source==='ISOLATED_DEMO'?'隔离演示数据':'暂无可核实的官方流水'));
   if(balance?.free_balance>0&&!balance.free_grants?.length)
    sources.append(make('dt','赠额到期'),make('dd','暂无明细'));
   const estimates=make('section',undefined,'x-bill-estimates'),estimateHead=make('div',undefined,'x-bill-estimate-head');
   estimateHead.append(make('h4','本机发帖估算'),make('strong',money(snapshot.estimate_usd)));
   estimates.append(estimateHead,make('p','仅计入本机已确认的发帖。','x-bill-detail-note'));
   const estimateRows=[];
   for(const group of data.groups||[]){
    if(group.payer!==data.current_payer||!data.current_payer)continue;
    for(const row of group.accounts||[])if(row.posts>0)estimateRows.push([group.name,row.handle,money(row.estimate_usd)]);
   }
   if(estimateRows.length)estimates.append(detailTable('各账号本机发帖估算',['App','运营账号','估算（USD）'],estimateRows));
   official.append(make('h4','官方数据'),sources);originData.append(official,estimates);
   $('xBillPrices').replaceChildren(make('h2','操作价格 · USD'),
    make('p','实际费用归各号操作所用 App，以 X Console 为准。'),rateTable());
   $('xBillHistory').replaceChildren(make('h2','历史 App 与原账本'),
    ...(history.length?history:[make('p','暂无历史 App 或原账本记录。')]));
   pageStatus.textContent=credentialAppChanged?'当前 App 已变化，请回到原账户核对凭据。':'';
   billTools.hidden=billMetrics.hidden=billNav.hidden=false;
   billTab(billTabs.find(tab=>tab.getAttribute('aria-selected')==='true')||billTabs[0]);
   if(requestedCredential){
    const target=requestedCredential;
    requestedCredential=null;
    if(isCurrentCredential(data,target)&&data.groups.some(group=>
      group.route_id===target.route&&group.removal_revision===target.revision))
     openRailCredential(target,pageTitle);
   }
   renderedBillingPeriod=periodValue;
   for(const {value,control} of periodButtons)control.setAttribute('aria-pressed',String(value===periodValue));
  }catch(error){
   if(!isCurrent())return;
   pageStatus.textContent=(keepShown&&renderedBillingPeriod?'账期未切换。':'暂时无法读取开发者账单。')+message(error);
   if(railName.textContent==='正在读取…')railName.textContent='暂无法核实';
   billRailKey='';railSignal('failed','本机账单暂无法读取');
   retry.hidden=false;
  }finally{
   if(isCurrent())pageBody.setAttribute('aria-busy','false');
  }
 }
 function reminder(group){
  const key='jiusera.x-balance-reminder.'+group.route_id;
  const input=make('input');input.type='number';input.min='0';input.step='0.01';
  input.value=stored(key,25);
  show('余额提醒','balance',[make('p',group.name+' · '+(group.payer||'付款方未知')),
   labelled('本机提醒线 USD',input),
   make('p','官方余额未读取，提醒状态待观测。可由付款方在 X Developer Console 配置自动充值。')],
   [...billBack(),button('保存提醒线',()=>{
    if(input.value===''||!input.reportValidity())return;
    remember(key,input.valueAsNumber);void billing();
   }),...(page.hidden?[button('在 X 查看自动充值 ↗',()=>openLink('https://console.x.com/'))]:[])]);
 }
 async function activateDeveloper(payer,expected,token,routeId){
  if(removalBusy||!removal.hidden)return;
  abandonRailSubmission();
  collapseRegistration();
  railSetup=null;
  await safe('PAYER_ACTIVATE',{payer,confirm:true,...(expected?{expected_payer:expected}:{}),
   ...(routeId?{expected_route_id:routeId}:{})});
  balanceChanged(true);await reloadBilling(token);
 }
 async function balanceSettings(payer){
  const token=show('余额刷新设置','refresh-settings',[],billBack());
  try{
   const policy=await safe('PAYER_REFRESH_SETTINGS',{payer});
   if(token!==revision)return;
   const enabled=make('input');enabled.type='checkbox';enabled.checked=policy.enabled;
   const interval=make('input');interval.type='number';interval.min='1';interval.step='1';
   interval.value=policy.interval_minutes;
   const select=make('select');
   const unset=make('option','请选择 App');unset.value='';select.append(unset);
   for(const row of policy.accounts){
    const option=make('option',row.app+' · '+row.handle);option.value=row.connection_id;select.append(option);
   }
   select.value=policy.connection_id||'';
   body.replaceChildren(make('strong',payer),labelled('自动刷新（工作台在 X 总览可见时）',enabled),
    labelled('间隔（分钟）',interval),labelled('余额查询 App',select),
    make('p','X 未单列余额查询费率。启用自动刷新即同意按这个 App 的归属查询。'),
    ...(!policy.accounts.length?[make('p','请先为当前开发者账户下的运营号开启余额读取，并配置该 App 的 Bearer Token。')]:[]));
   footer.replaceChildren(...billBack(),button('保存刷新设置',async event=>{
    if(!interval.reportValidity()||!interval.value)return;
    const control=event.currentTarget;control.disabled=true;
    try{
     await safe('PAYER_REFRESH_SETTINGS',{payer,enabled:enabled.checked,interval_minutes:interval.valueAsNumber,
      ...(select.value?{connection_id:select.value}:{}),confirm:true});
     balanceChanged();await reloadBilling(token);
    }catch(error){failure(token,error);control.disabled=false;}
   },'primary'));
  }catch(error){failure(token,error);}
 }
 function chooseDeveloper(data,trigger){
  const select=make('select');
  const assigned=(data.groups||[]).filter(group=>data.current_payer&&group.payer===data.current_payer);
  const currentApp=assigned.length===1?assigned[0]:null;
  for(const payer of data.registered_payers||[]){
   if(payer===data.current_payer)continue;
   const opt=make('option',payer);opt.value=payer;select.append(opt);
  }
  const hasOptions=select.options.length>0;
  const save=button('确认设为当前',async e=>{
   const control=e.currentTarget;control.disabled=true;
   try{await activateDeveloper(select.value,data.current_payer,token);}
   catch(error){failure(token,error);control.disabled=false;}
  },'primary');
  const confirmCurrent=button('确认使用当前 App',async e=>{
   const control=e.currentTarget;control.disabled=true;
   try{await activateDeveloper(data.current_payer,data.current_payer,token,currentApp.route_id);}
   catch(error){failure(token,error);control.disabled=false;}
  });
  const token=show('选择当前开发者账户','payer',[
   make('p','更换后，使用旧 App 的运营号需重新授权。原回执仍归原 App。'),
   ...(currentApp?[make('p','当前 App：'+currentApp.name+' · '+data.current_payer)]:[]),
   ...(hasOptions?[labelled('开发者账户',select)]:[])
  ],[...billBack(),button('登记新开发者账户',()=>setup(data.current_payer)),
     ...(currentApp?[confirmCurrent]:[]),...(hasOptions?[save]:[])]);
  if(trigger)flowOrigin=trigger;
 }
 const registrationValues=()=>({name:registrationName.value.trim(),client_id:registrationClient.value.trim()});
 const validBearer=value=>/^[A-Za-z0-9._~+%/=-]{1,4096}$/.test(value);
 function validRegistration(data){
  const name=Array.from(data.name);
  return name.length>0&&name.length<=80&&name.every(char=>char===' '||!/[\p{C}\p{Z}]/u.test(char))&&
   /^[A-Za-z0-9._~+/=-]{1,4096}$/.test(data.client_id);
 }
 function registrationButtons(){
  registrationSave.disabled=railBusy||!(railSetup?.credential?registrationBearer.value.trim():validRegistration(registrationValues()));
  registrationCancel.disabled=railBusy;
  registrationName.readOnly=registrationClient.readOnly=railBusy||Boolean(railSetup?.attempted);
  registrationBearer.readOnly=railBusy;
  registrationName.parentElement.hidden=registrationClient.parentElement.hidden=Boolean(railSetup?.credential);
  registrationBearerField.hidden=Boolean(railSetup?.addApp);
  registrationBearerField.firstChild.textContent=railSetup?.credential?'Bearer Token（仅查余额）':'Bearer Token（可选，仅查余额）';
  registrationSave.textContent=railSetup?.credential?'保存凭据':railSetup?.addApp?'登记 App':'绑定';
 }
 function setup(expected,addApp=false,focus=true,trigger=null){
  if(page.hidden||railBusy||removalBusy||!removal.hidden)return;
  const origin=trigger||(!subpage.hidden?flowOrigin:document.activeElement);
  if(!railSetup||(railSetup.credential||railSetup.expected!==expected||railSetup.addApp!==addApp)&&!railSetup.attempted){
   registration.reset();
   railSetup={expected,addApp,origin,attempted:false};
   registrationStatus.textContent=consoleFeedback;
  }
  if(focus)railSetup.origin=origin;
  close();
  registrationCollapsed=false;registration.hidden=false;railBind.setAttribute('aria-expanded','true');
  registration.setAttribute('aria-label',railSetup.addApp?'登记本账户 App':'登记开发者账户');
  registrationButtons();
  if(focus)registrationConsole.focus({preventScroll:true});
 }
 function collapseRegistration(restoreFocus=false){
  registrationBearer.value='';
  registration.hidden=true;registrationCollapsed=true;railBind.setAttribute('aria-expanded','false');
  if(restoreFocus){
   const origin=railSetup?.origin;
   if(!railBind.hidden)railBind.focus({preventScroll:true});
   else if(origin?.isConnected&&origin.getClientRects().length)origin.focus({preventScroll:true});
   else pageTitle.focus({preventScroll:true});
  }
 }
 function openRailCredential(target,origin){
  if(page.hidden||railBusy||removalBusy||!removal.hidden||railSetup?.attempted)return;
  close();
  registration.reset();
  railSetup={credential:target,origin};
  registrationCollapsed=false;registration.hidden=false;railBind.setAttribute('aria-expanded','true');
  registration.setAttribute('aria-label','配置当前 App 凭据');
  registrationStatus.textContent='';
  registrationButtons();
  registrationBearer.focus({preventScroll:true});
 }
 function abandonRailSubmission(){
  railOperation?.clearSecret();
  railOperation=null;railBusy=false;registrationBearer.value='';
 }
 async function registrationDirectory(){
  const data=await safe('PAYER_DIRECTORY',{period:billingPeriod});
  if(!Array.isArray(data.groups)||!Array.isArray(data.registered_payers)||
     (data.current_payer!==null&&typeof data.current_payer!=='string')||
     (data.explicit_current_route!==null&&!/^[a-f0-9]{64}$/.test(data.explicit_current_route||'')))
   throw Error('X_PAYER_READ_UNAVAILABLE');
  return data;
 }
 async function saveRegistration(){
  if(railBusy||!railSetup)return;
  const data=registrationValues(),attempt=railSetup;
  if(!attempt.credential&&!validRegistration(data))return;
  let bearer=attempt.addApp?'':registrationBearer.value.trim();
  registrationBearer.value='';
  if((bearer||attempt.credential)&&!validBearer(bearer)){
   registrationStatus.textContent='请输入当前 App 的有效 Bearer Token。';
   registrationButtons();registrationBearer.focus({preventScroll:true});
   return;
  }
  const operation={clearSecret:()=>{bearer='';}};
  const stillHere=()=>railOperation===operation&&railSetup===attempt&&!page.hidden&&!registration.hidden;
  railOperation=operation;railBusy=true;registrationButtons();
  registrationStatus.textContent='正在核对本机登记…';
  let credentialTarget=null,intent='',sentCredential=false,appConfirmed=false;
  try{
   let observed=await registrationDirectory();
   if(!stillHere())return;
   if(attempt.credential){
    credentialTarget=attempt.credential;
    if(!isCurrentCredential(observed,credentialTarget))throw Error('X_APP_BINDING_CHANGED');
    appConfirmed=true;
   }else{
    const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(['x-phone-app',data.client_id])));
    if(!stillHere())return;
    const route=Array.from(new Uint8Array(digest),byte=>byte.toString(16).padStart(2,'0')).join('');
    const existing=observed.groups.find(item=>item.route_id===route&&observed.registered_payers.includes(item.payer));
    const previous=observed.groups.find(item=>item.route_id===route&&!item.payer&&item.historical_payer);
    const original=previous&&{name:previous.name,payer:previous.historical_payer,purpose:previous.purpose};
    const target=attempt.target||existing||original||{
     name:data.name,
     payer:attempt.addApp?attempt.expected:Array.from(data.name).slice(0,61).join('').trimEnd()+' · '+route.slice(0,16),
     purpose:'jiusera-app:'+route,
    };
    if(attempt.addApp&&target.payer!==attempt.expected)throw Error('X_PHONE_ROUTE_ALREADY_ASSIGNED');
    const findRoute=directory=>{
     const value=directory.groups.find(item=>item.route_id===route&&item.payer);
     if(value&&(!directory.registered_payers.includes(value.payer)||
               value.payer!==target.payer||value.name!==target.name||value.purpose!==target.purpose))
      throw Error('X_PHONE_ROUTE_ALREADY_ASSIGNED');
     return value;
    };
    const checkCurrent=directory=>{
     if(directory.current_payer!==attempt.expected&&directory.current_payer!==target.payer)
      throw Error('X_PAYER_SELECTION_CHANGED');
     if(!attempt.addApp&&directory.groups.some(item=>item.payer===target.payer&&item.route_id!==route))
      throw Error('X_DESKTOP_APP_AMBIGUOUS');
    };
    checkCurrent(observed);
    if(!findRoute(observed)){
     attempt.attempted=true;attempt.target=target;
     let writeError=null;
     try{await safe('PHONE_APP_SAVE',{client_id:data.client_id,name:target.name,payer:target.payer,purpose:target.purpose,
      confirm:true,...(attempt.addApp?{}:{new_payer:true})});}catch(error){writeError=error;}
     if(!stillHere())return;
     observed=await registrationDirectory();
     if(!stillHere())return;
     if(!findRoute(observed)){
      if(['X_PHONE_ROUTE_ALREADY_ASSIGNED','X_PHONE_PURPOSE_ALREADY_ASSIGNED','X_PHONE_ROUTE_INVALID',
          'X_PAYER_LABEL_ALREADY_ASSIGNED'].includes(writeError?.message)){
       attempt.attempted=false;attempt.target=null;
      }
      throw writeError||Error('X_RAIL_NOT_CONFIRMED');
     }
     checkCurrent(observed);
    }
    if(!attempt.addApp&&
       (observed.current_payer!==target.payer||observed.explicit_current_route!==route)){
     attempt.attempted=true;attempt.target=target;
     let activationError=null;
     try{
      await safe('PAYER_ACTIVATE',{payer:target.payer,confirm:true,expected_route_id:route,
       ...(observed.current_payer?{expected_payer:observed.current_payer}:{})});
     }catch(error){activationError=error;}
     if(!stillHere())return;
     observed=await registrationDirectory();
     if(!stillHere())return;
     if(observed.current_payer!==target.payer||observed.explicit_current_route!==route)
      throw activationError||Error('X_RAIL_NOT_CONFIRMED');
    }
    if(observed.current_payer!==target.payer||!findRoute(observed))throw Error('X_RAIL_NOT_CONFIRMED');
    attempt.attempted=false;
    appConfirmed=true;
    if(bearer){
     credentialTarget={payer:target.payer,route};
     if(!isCurrentCredential(observed,credentialTarget))throw Error('X_APP_BINDING_CHANGED');
    }
    balanceChanged(true);
    paintBillRail(observed,{state:'CURRENT'});
   }
   if(credentialTarget){
    if(!globalThis.isSecureContext||!crypto.subtle)throw Error('X_APP_BEARER_SECURE_CONTEXT_REQUIRED');
    const target={payer_route:credentialTarget.route};
    registrationStatus.textContent='正在加密保存 Bearer Token…';
    const {challenge,purpose}=await safe('APP_BEARER_BEGIN',target);
    intent=challenge.intent;
    if(!stillHere())return;
    const envelope=await OASealCredential(challenge,purpose,bearer);
    bearer='';
    if(!stillHere())return;
    sentCredential=true;
    const result=await safe('APP_BEARER_SAVE',{...target,intent,envelope});
    if(!stillHere())return;
    if(result.state!=='CONFIGURED_UNVERIFIED')throw Error('X_APP_BEARER_RESULT_UNKNOWN');
    const confirmed=await registrationDirectory();
    if(!stillHere())return;
    if(!isCurrentCredential(confirmed,credentialTarget))throw Error('X_APP_BINDING_CHANGED');
   }
   collapseRegistration();
   railSetup=null;registration.reset();
   if(!page.hidden){
    pageTitle.focus({preventScroll:true});
    await readBilling();
   }
  }catch(error){
   if(!stillHere())return;
   if(appConfirmed&&credentialTarget){
    attempt.credential=credentialTarget;
    attempt.attempted=false;
    registration.setAttribute('aria-label','配置当前 App 凭据');
    const rejected=['X_APP_BINDING_CHANGED','X_PAYER_SELECTION_CHANGED','X_APP_BEARER_INVALID',
                    'X_APP_BEARER_CHALLENGE_MISMATCH','X_APP_BEARER_CHALLENGE_EXPIRED',
                    'X_KEYCHAIN_WRITE_FAILED','INLINE_BINDING_ENVELOPE_REJECTED'].includes(error.message);
    registrationStatus.textContent=sentCredential&&!rejected?
     'App 已绑定，Bearer Token 未确认保存。':'App 已绑定，Bearer Token 未保存。';
    await readBilling();
    return;
   }
   const guidance={
    X_PHONE_ROUTE_ALREADY_ASSIGNED:'这个 Client ID 已有不同登记，请核对原 App。',
    X_PHONE_PURPOSE_ALREADY_ASSIGNED:'这个业务用途已有 App，请沿用原登记。',
    X_PAYER_LABEL_ALREADY_ASSIGNED:'本机账户标签已被占用，请换一个 App 名称再试。',
    X_PAYER_SELECTION_CHANGED:'当前付款方或 App 已变化，请先核对原选择。',
    X_DESKTOP_APP_AMBIGUOUS:'该付款方已登记其他 App，请先核对唯一 App。',
    X_APP_BINDING_CHANGED:'当前 App 已变化，请重新打开当前 App 的凭据设置。',
   }[error.message];
   registrationStatus.textContent=guidance||'登记结果尚未核实。资料已保留；再次点击会先查原记录。';
  }finally{
   bearer='';
   if(intent)void safe('APP_BEARER_CANCEL',{payer_route:credentialTarget.route,intent}).catch(()=>{});
   if(railOperation===operation){railOperation=null;railBusy=false;registrationButtons();}
  }
 }
 function isCurrentCredential(directory,target){
  return directory.current_payer===target.payer&&directory.groups.some(group=>group.payer===target.payer&&
   group.route_id===target.route&&group.balance_target?.payer_route===target.route);
 }
 function paintRemoval(directory){
  const app=directory.groups.find(group=>group.payer===directory.current_payer&&
   group.balance_target?.payer_route===group.route_id&&group.removal_revision);
  removalTarget=app?{payer:app.payer,payer_route:app.route_id,removal_revision:app.removal_revision,name:app.name}:null;
  railActions.hidden=!removalTarget;
  if(railActions.hidden)railActions.open=false;
  const pending=directory.pending_removals||[];
  if(pending.length===1&&!removalBusy&&removal.hidden){
   const {state,...target}=pending[0];
   showRemoval(target,'上次移除尚未确认。可以继续处理同一笔请求。');
  }
 }
 function showRemoval(target,note=''){
  if(page.hidden||railBusy||removalBusy)return;
  railActions.open=false;
  close();collapseRegistration();
  removalAttempt=target;removal.hidden=false;
  $('xPayerRemovalApp').textContent=target.name||target.payer;
  removeStatus.textContent=note;
  removeConfirm.textContent=target.request_id?'继续移除':'确认移除';
  removeConfirm.focus({preventScroll:true});
 }
 function hideRemoval(){
  removalAttempt=null;removal.hidden=true;
  if(!railActions.hidden&&railMore.getClientRects().length)railMore.focus({preventScroll:true});
  else if(!page.hidden)pageTitle.focus({preventScroll:true});
 }
 removeButton.onclick=event=>{if(event.isTrusted&&removalTarget)showRemoval(removalTarget);};
 removeCancel.onclick=event=>{if(event.isTrusted&&!removalBusy)hideRemoval();};
 removeConfirm.onclick=async event=>{
  if(!event.isTrusted||!removalAttempt||removalBusy||page.hidden)return;
  const original=removalAttempt;
  const {payer,payer_route,removal_revision}=original;
  original.request_id ||= id();
  const {request_id}=original;
  removalBusy=true;removeConfirm.disabled=removeCancel.disabled=true;
  removeStatus.textContent='正在移除本机登记…';
  try{
   let result,error;
   try{result=await safe('PAYER_REMOVE',{payer,payer_route,removal_revision,request_id,confirm:true});}
   catch(e){
    error=e;
    try{result=await safe('PAYER_REMOVE_STATUS',{payer,payer_route,request_id});}catch{}
   }
   if(page.hidden||removalAttempt!==original)return;
   if(result?.state==='REMOVED'){
    removalTarget=null;railActions.hidden=true;
    hideRemoval();registrationCollapsed=false;railSetup=null;registration.reset();
    removalBusy=false;
    balanceChanged(true);await readBilling();
   }else{
    removeConfirm.textContent='继续移除';
    removeStatus.textContent=({
     X_KEYCHAIN_ACCESS_REQUIRED:'暂时无法访问本机钥匙串，登记仍保留。可以继续核对同一笔移除。',
     X_KEYCHAIN_DELETE_UNCONFIRMED:'未确认删除应用凭据，登记仍保留。可以继续核对同一笔移除。',
     X_AUTHORIZATION_IN_PROGRESS:'原 X 桌面授权仍在处理，请先完成或取消原授权。',
     X_PHONE_AUTHORIZATION_IN_PROGRESS:'原手机授权仍在处理，请先完成或取消原授权。',
     X_PAYER_SELECTION_CHANGED:'当前开发者 App 已变化，请关闭后重新核对。',
     CONNECTION_BUSY:'账单或账号仍有操作在处理。可以稍后继续同一笔移除。',
    })[error?.message]||'移除结果待核。继续时会核对同一笔请求。';
   }
  }finally{
   removalBusy=false;removeConfirm.disabled=removeCancel.disabled=false;
  }
 };
 registration.addEventListener('input',registrationButtons);
 registration.addEventListener('submit',event=>{event.preventDefault();if(event.isTrusted)void saveRegistration();});
 registrationCancel.onclick=event=>{if(event.isTrusted&&!railBusy)collapseRegistration(true);};
 registrationConsole.onclick=event=>{if(event.isTrusted)void openRegistrationConsole();};
 registration.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&!railBusy){event.preventDefault();collapseRegistration(true);}
 });

 async function auto(){
  const target=selected(),home=$('xHome'),overview=$('xOverview');
  const visible=node=>node&&!node.hidden&&node.getClientRects().length>0;
  if(autoBusy||document.hidden||!(visible(home)||visible(overview)))return;
  const all=stored(profileScopeKey,'CURRENT')==='ALL';
  if(!all&&!target)return;
  const marker=target&&target.connection_id+':'+target.binding_revision;
  autoBusy=true;
  try{
   if(target&&visible(home)){
    void safe('COST_REPORT_COLLECT',target).catch(()=>{});
    if(!shown()||phase!=='activity')void safe('ACTIVITY_POLL',target).catch(()=>{});
   }
   if(all){
    const result=await safe('COST_PROFILE_AUTO_ALL',{});
    if(result.accounts?.some(row=>row.state==='OBSERVED'))await refresh();
   }else{
    if(monitor!==marker){profilePolicy=await safe('COST_SETTINGS',target);monitor=marker;}
    if(profilePolicy?.options.profile_refresh&&profilePolicy.frequency!=='OFF'&&!document.hidden&&same(target,selected())){
     const result=await safe('COST_PROFILE_AUTO',target);
     if(result.state==='OBSERVED'&&same(target,selected()))await refresh();
    }
   }
  }catch{}finally{autoBusy=false;}
 }
 setInterval(auto,60_000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)void auto();});
 const bind=(element,fn)=>$(element).addEventListener('click',event=>{if(event.isTrusted)void fn();});
 bind('xPayerBind',()=>authorizeAccount());
 bind('xPayerRebind',()=>{const target=selected();if(target)return authorizeAccount(target);});
 bind('xPayerBilling',billing);bind('xPayerProfile',()=>profile(selected()));bind('xPayerFollowers',()=>followers(selected()));
 bind('xPayerAllProfiles',allProfiles);
 bind('xPayerReport',()=>reportPanel(selected()));
 bind('xPayerActivity',()=>notificationPanel(selected()));
 return {auto,billing,billingCredential,authorizeAccount,showBilling,focusBilling:()=>pageTitle.focus({preventScroll:true}),bindDeveloper};
}
'''
