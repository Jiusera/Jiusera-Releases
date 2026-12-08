"""Local Phosphor Fill artwork and interaction for OpenAhoy controls."""

import json
from functools import lru_cache
from pathlib import Path


_ART = Path(__file__).with_name('static') / 'phosphor-fill'
# Official Phosphor Core v2.0.8, d42782b2abe747d904b971ccab48b182a1455f86.
# Original SVGs and MIT notice are in static/phosphor-fill.
_GLYPHS = {
    'plus': ('plus', 'account', 'lift'),
    'person': ('user-circle', 'account', 'lift'),
    'accounts': ('stack', 'account', 'lift'),
    'refresh': ('arrows-clockwise', 'data', 'spin'),
    'gear': ('gear', 'settings', 'adjust'),
    'settings': ('gear', 'settings', 'adjust'),
    'wallet': ('wallet', 'money', 'lift'),
    'credit_card': ('credit-card', 'money', 'lift'),
    'gift': ('gift', 'money', 'lift'),
    'receipt': ('receipt', 'records', 'lift'),
    'price_tag': ('tag', 'records', 'tilt'),
    'history': ('receipt', 'records', 'lift'),
    'swap': ('arrows-left-right', 'account', 'nudge'),
    'back': ('arrow-left', 'utility', 'nudge'),
    'go': ('arrow-right', 'utility', 'nudge'),
    'arrow': ('caret-right', 'utility', 'nudge'),
    'chevron': ('caret-right', 'utility', 'nudge'),
    'external': ('arrow-square-out', 'utility', 'send'),
    'bell': ('bell', 'alerts', 'tilt'),
    'info': ('info', 'data', 'lift'),
    'analytics': ('chart-bar', 'data', 'chart'),
    'source_library': ('note-pencil', 'draft', 'tilt'),
    'wechat': ('chat-circle-text', 'alerts', 'lift'),
    'account_permissions': ('shield-check', 'account', 'lift'),
    'image': ('images', 'media', 'tilt'),
    'video': ('film-strip', 'media', 'tilt'),
    'schedule': ('calendar-check', 'settings', 'lift'),
    'post': ('paper-plane-tilt', 'post', 'send'),
    'list': ('list-bullets', 'data', 'lift'),
    'link': ('link', 'utility', 'nudge'),
    'check': ('check', 'money', 'lift'),
    'close': ('x', 'utility', 'tilt'),
}


@lru_cache(maxsize=None)
def icon(name):
    asset, tone, motion = _GLYPHS[name]
    original = (_ART / (asset + '-fill.svg')).read_text(encoding='utf-8')
    return original.replace(
        '<svg ', f'<svg class="oa-icon oa-fill" data-oa-tone="{tone}" '
        f'data-oa-motion="{motion}" aria-hidden="true" focusable="false" ', 1,
    )


STYLE = r'''
/* Only the glyph is colored and animated. The original button remains the hit target. */
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill {
 color:var(--oa-glyph, var(--ink)); fill:currentColor; stroke:none;
 inline-size:16px; block-size:16px; flex:0 0 16px;
}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=account]{--oa-glyph:light-dark(#2465d5,#81aaff)}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=data]{--oa-glyph:light-dark(#007392,#68d4ef)}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=settings]{--oa-glyph:light-dark(#7048cb,#bfa1ff)}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=money]{--oa-glyph:light-dark(#087b66,#63dbbb)}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=records],
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=draft]{--oa-glyph:light-dark(#8e5a20,#efbb7d)}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=alerts]{--oa-glyph:light-dark(#9b5c00,#ffbf56)}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=media]{--oa-glyph:light-dark(#3164af,#92baff)}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=post]{--oa-glyph:light-dark(#c84a54,#ff8f94)}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-fill[data-oa-tone=utility]{--oa-glyph:light-dark(#515d83,#a9b8eb)}
body[data-workbench=platform] :is(#xPayerAccountRail,#xPayerPage) .x-bill-glyph:has(.oa-fill){background:none}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin])
 :is(.oa-peer-actions,#xPayerPage .x-payer-page-tools-actions,#xPayerSubpageActions):has(>:is(button,a):not([hidden]) ~ :is(button,a):not([hidden])){
 display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,var(--oa-peer-min,128px)),1fr));
 max-inline-size:100%; align-items:stretch;
}
body:is([data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]) .oa-peer-actions > :is(button,a){
 min-inline-size:0; text-align:center; justify-content:center; white-space:normal; overflow-wrap:anywhere;
}
body[data-workbench=platform] #xPayerPage .x-payer-period-switch{
 display:inline-grid;grid-template-columns:repeat(2,minmax(0,1fr));min-inline-size:110px;
}
body[data-workbench=platform] #xPayerPage nav[role=tablist]{
 display:grid;grid-template-columns:repeat(3,minmax(0,1fr));inline-size:min(100%,405px);
 align-items:stretch;
}
body[data-workbench=platform] #xPayerPage nav[role=tablist]>button{
 white-space:normal;overflow-wrap:anywhere;
}
body[data-workbench=platform] #xPayerPage .x-payer-page-tools-actions{
 --oa-peer-min:88px;inline-size:min(100%,336px);
}
body[data-workbench=platform] #xPayerPage .x-bill-ledger-head .x-payer-entries{
 --oa-peer-min:122px;inline-size:min(100%,416px);
}
body[data-workbench=platform] .x-payer-trend-periods{
 display:grid;grid-template-columns:repeat(4,minmax(0,1fr));
}
body[data-workbench=platform] .x-payer-trend-periods>button{min-inline-size:42px}
@media(max-width:460px){
 body[data-workbench=platform] #xPayerPage{padding-inline-end:8px}
}
body[data-workbench=platform] .oa-x-home-nav{--oa-peer-min:126px;inline-size:min(100%,396px)}
body[data-workbench=platform] .oa-x-home-top{grid-template-columns:minmax(0,1fr) min(56%,396px)}
@media(max-width:610px){
 body[data-workbench=platform] .oa-x-home-top{grid-template-columns:minmax(0,1fr)}
}
body[data-workbench=platform] #wxHomeOperations{
 display:grid;grid-template-columns:repeat(6,minmax(0,1fr));inline-size:min(648px,calc(100vw - 20px));
}
@media(max-width:560px){
 body[data-workbench=platform] #wxHomeOperations{
  grid-template-columns:repeat(3,minmax(0,1fr));inline-size:min(324px,calc(100vw - 20px));
 }
}
body[data-workbench=douyin] .dy-controls.oa-peer-actions{inline-size:min(100%,280px)}
body[data-workbench=douyin] .dy-controls .dy-action:has(>.oa-fill){display:inline-flex;align-items:center;gap:6px}
'''


SCRIPT = 'const OAFillIcons = '+json.dumps({name: icon(name) for name in _GLYPHS})+';\n'+r'''
function openAhoyGlyph(name){
 const template=document.createElement('template');
 template.innerHTML=OAFillIcons[name];
 return template.content.firstElementChild;
}
(()=>{
 const reduced=matchMedia('(prefers-reduced-motion: reduce), (forced-colors: active)');
 const running=new Map();
 const poses={
  lift:[{transform:'translateY(-2px) scale(1.12)',offset:.45}],
  adjust:[{transform:'rotate(42deg)',offset:.52}],
  send:[{transform:'translate(3px,-3px)',offset:.46}],
  tilt:[{transform:'rotate(-13deg)',offset:.28},{transform:'rotate(8deg)',offset:.65}],
  chart:[{transform:'scaleY(.82)',offset:.2},{transform:'scaleY(1.12)',offset:.57}],
  nudge:[{transform:'translateX(2px)',offset:.45}],
 };
 function react(event){
  if(!event.isTrusted||reduced.matches||!document.body.matches('[data-workbench=openahoy],[data-workbench=platform],[data-workbench=douyin]'))return;
  const control=event.target.closest('button,a,summary');
  if(!control||control.matches(':disabled,[aria-disabled=true]'))return;
  if(event.type==='pointerover'&&(event.pointerType!=='mouse'||control.contains(event.relatedTarget)))return;
  const glyph=control.querySelector(':scope > .oa-fill, :scope > .ob-capability-face > .oa-fill');
  if(!glyph)return;
  const kind=glyph.dataset.oaMotion;
  running.get(glyph)?.cancel();
  const frames=kind==='spin'?[{transform:'rotate(0deg)'},{transform:'rotate(360deg)'}]:
   [{transform:'none',offset:0},...poses[kind],{transform:'none',offset:1}];
  const motion=glyph.animate(frames,{duration:240,easing:'cubic-bezier(.23,.68,.35,1)'});
  running.set(glyph,motion);
  motion.onfinish=()=>{if(running.get(glyph)===motion)running.delete(glyph);};
 }
 document.addEventListener('pointerover',react);
 document.addEventListener('click',react,true);
 reduced.addEventListener('change',()=>{
  for(const animation of running.values())animation.cancel();
  running.clear();
 });
})();
'''
