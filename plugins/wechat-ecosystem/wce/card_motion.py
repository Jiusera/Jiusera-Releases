"""Opt-in perspective for card surfaces and non-interactive content."""

import json

SHARED_STYLE = r'''
#wbOpenAhoy .ob-column>.jiu-card-motion-face{display:none}
@media (any-hover:hover) and (any-pointer:fine) and (prefers-reduced-motion:no-preference){
 .jiu-card-motion-relative{position:relative}
 :is(.jiu-card-motion-host,.jiu-card-motion-whole){
  isolation:isolate;
  --jiu-card-motion-projection:perspective(var(--jiu-card-motion-distance,310px)) rotateX(var(--wb-card-pitch,0deg)) rotateY(var(--wb-card-yaw,0deg));
 }
 .jiu-card-motion-host[data-card-hover]>.jiu-card-motion-face{
  position:absolute;inset:0;z-index:-1;box-sizing:border-box;display:block;pointer-events:none;
  border-radius:inherit;transform:var(--jiu-card-motion-projection);transition:transform 135ms ease-out
 }
 .jiu-card-motion-plane{transition:transform 135ms ease-out}
 .jiu-card-motion-whole[data-card-hover]{transform:var(--jiu-card-motion-projection)}
 .jiu-card-motion-host[data-card-hover]>.jiu-card-motion-plane{
  transform:var(--jiu-card-motion-projection)
 }
 [data-card-press-rest]>.jiu-card-motion-plane{transform:none;transition:none}
 :is(.jiu-card-motion-plane,.jiu-card-motion-whole)>.jiu-card-motion-face{
  position:absolute;inset:0;z-index:2;display:block;pointer-events:none;border-radius:inherit
 }
 .wb-dock[data-card-hover]>.jiu-card-motion-face{
  position:absolute;inset:0;z-index:2;pointer-events:none;border-radius:inherit;
  --jiu-card-glow:light-dark(#8acade38,#9ac5ff33)
 }
 #wbOpenAhoy .ob-column.jiu-card-motion-host>.jiu-card-motion-face{
  position:absolute;inset:0;z-index:2;box-sizing:border-box;display:block;pointer-events:none;
  border-radius:inherit;opacity:0;transform:none;transition:transform 135ms ease-out,opacity 135ms ease-out
 }
 #wbOpenAhoy .ob-column.jiu-card-motion-host[data-card-hover]>.jiu-card-motion-face{
  opacity:1;transform:var(--jiu-card-motion-projection)
 }
 #wbOpenAhoy .ob-column:not([data-card-hover]) .jiu-card-motion-part{transform:none}
 .jiu-card-motion-face::before{
  content:"";display:block;position:absolute;inset:0;border-radius:inherit;padding:2px;pointer-events:none;
  background:radial-gradient(circle 74px at var(--wb-card-x) var(--wb-card-y),light-dark(#3a849a,#b6d2ff),transparent 100%);
  mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);mask-composite:exclude
 }
 .jiu-card-motion-face::after{
  content:"";display:block;position:absolute;inset:0;border-radius:inherit;pointer-events:none;
  background:radial-gradient(ellipse at var(--wb-card-x) var(--wb-card-y),var(--jiu-card-glow,light-dark(#b0e0ef24,#9ac5ff26)),transparent 68%)
 }
 .jiu-card-motion-host[data-card-hover].jiu-card-motion-skin{
  background:transparent!important;border-color:transparent!important;box-shadow:none!important
 }
 .jiu-card-motion-host[data-card-hover].jiu-card-motion-skin:not(.jiu-card-motion-clipped){overflow:visible!important}
 .jiu-card-motion-part{
  transform-origin:var(--wb-card-origin,50% 50%);
  transform:var(--jiu-card-motion-projection,perspective(310px)) translateZ(var(--jiu-card-motion-depth,0px));
  transition:transform 135ms ease-out;pointer-events:none
 }
 .jiu-card-motion-host:is([data-jiu-pressed],:has(.jiu-card-motion-primary[data-jiu-pressed]))>.jiu-card-motion-face{
  box-shadow:var(--jiu-pressure) !important
 }
}
@media (forced-colors:active){
 .jiu-card-motion-face::before,.jiu-card-motion-face::after{display:none}
}
'''

# Parts contain only paint and text. Interactive hit areas stay in their original layout.
FAMILIES = [
    dict(selector="#characterLibrary .cl-card", parts=[(".cl-picture", 9), (".cl-card-copy", 16)], focus=[":self .cl-card-copy strong"]),
    dict(selector="#characterPicker .cl-card", parts=[(".cl-picture", 9), (".cl-card-copy", 16)], focus=[":self .cl-card-copy strong"]),
    dict(selector="#directorAssetKinds .ja-exhibit", parts=[(".ja-category>span", 18), (".ja-exhibit-media", 4)],
         stationary=[".ja-exhibit[data-kind=video] .ja-exhibit-media", ".ja-exhibit[data-kind=audio] .ja-exhibit-media",
                     ".ja-exhibit[data-center-preview] .ja-exhibit-media"], primary=".ja-category", clipped=True,
         focus=[".ja-category >span"]),
    dict(selector="#wbOpenAhoy .ob-column", parts=[(".ob-platform-entry .oa-platform-mark", 24), (".ob-account-name>.avatar", 7),
                                                   (".ob-capability-face", 0)], primary=".ob-platform-entry",
         clipped=True, skin=False, keepFace=True, focus=[".ob-platform-entry .oa-platform-mark"]),
    dict(selector=".wb-dock-wrap>.wb-dock", parts=[], lightOnly=True),
    dict(selector="#wbDouyin :is(.dy-feature,.dy-card)", parts=[], whole=True),
    dict(selector="body:not(.oa-wechat-overview) :is(#accountPanel,#wechatAccountPicker) .account-select:not(.oa-account-jelly > .account-select)",
         parts=[(".avatar", 13), (".oa-account-copy", 16)], clipped=True, focus=[":self .oa-account-copy"]),
    dict(selector="#wechatAllHome :is(.wx-issue-update,.wx-issue-feature,.wx-recommendation-card)", parts=[], whole=True),
    dict(selector="#xOverview .x-media-card", parts=[], whole=True),
    dict(selector="#wechatAccountHome .wx-home-group", parts=[], whole=True),
    dict(selector="#creativeTemplates .template-card", parts=[(":scope>img", 14), ("h3", 14), ("p", 7)], clipped=True),
    dict(selector="#settingsPanel .wx-setup-feature", parts=[(".wx-setup-art", 14), ("h3", 14), (".wx-setup-type", 8)], clipped=True),
    dict(selector="#wechatArticlesPage .wx-article-card", parts=[(":scope>img", 10), (":scope>span", 13)],
         focus=[":self strong"]),
    dict(selector="#wbHomeStats .wb-published-card", parts=[(".jh-work-meta", 8), ("h3", 15), (".jh-work-metrics", 8)], clipped=True),
    dict(selector="#wbMusicHome .lh-project-card", parts=[], plane=".lh-project-plane",
         focus=[":self .lh-project-name strong"]),
    dict(selector="#wbMusicHome .lh-recent-card", parts=[], plane=".lh-recent-plane",
         focus=[":self .lh-recent-name strong"]),
    dict(selector="#wbMusicSongs .lh-card.embedded-song", parts=[(".lh-cover img", 12), (".lh-play-icon", 8),
                                                                  (".embedded-song-info>small,.embedded-song-info>p,.embedded-note", 10)],
         clipped=True, skin=False),
    dict(selector="#wbMusicHome .lh-feature-slot", parts=[], plane=".lh-feature"),
    dict(selector="#directorCardList >button", parts=[(":scope>strong", 14), (":scope>span", 8)], focus=[":self strong"]),
    dict(selector="#videoDirectorDesk #directorShots .dd-shot", parts=[(".dd-shot-cover", 8), ("strong", 12)],
         clipped=True, focus=[":self strong"]),
]

# Main keyboard focus is recognisable inside the existing card. Neither the
# base border/selection meaning nor separately led buttons are shared by fiat.
FOCUS_STYLE = '''
#characterLibrary .cl-card[aria-pressed=true]{outline:none}
#characterLibrary .cl-card[aria-pressed=true] .cl-card-copy strong{
 color:var(--cl-accent);font-weight:750
}
.oa-native :is(#characterLibrary,#characterPicker) .cl-card:focus-visible:not(:hover){border-color:var(--cl-line)}
'''
for family in FAMILIES:
    for item in family.get('focus', ()):
        control, label = item.split(' ',1)
        target = family['selector'] if control == ':self' else family['selector'] + ' ' + control
        FOCUS_STYLE += f'''
{target}:focus{{outline:none!important}}
html:not([data-jiu-card-pointer]) {target}:focus-visible {label}{{
 text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:3px
}}
'''
        if control == '.ob-platform-entry':
            FOCUS_STYLE += f'''
{target}:focus-visible::after{{outline:none}}
html:not([data-jiu-card-pointer]) {target}:focus-visible .oa-platform-mark{{
 box-shadow:inset 0 -2px currentColor
}}
'''

ACCOUNT_STYLE = r"""
/* The existing add card defines the height of the account row. */
.oa-management.oa-native :is(#accounts,#douyinAccountList){--oa-account-card-height:53px}
@media(max-width:699px){
 .oa-management.oa-native :is(#platformAccountRail,#wechatAccountPicker,#douyinAccountRail):not([data-expanded])
  :is(#accounts,#douyinAccountList){--oa-account-card-height:40px}
}
.oa-management.oa-native :is(#platformAccountRail,#wechatAccountPicker,#douyinAccountRail)
 :is(#accounts,#douyinAccountList)>.oa-account-bind{
 --oa-account-fill:var(--wb-panel);--oa-account-ink:var(--oh-text,light-dark(#242424,#f3f3f3));
 display:grid;place-items:center;width:100%;min-height:var(--oa-account-card-height);margin:0;padding:6px;
 border:0;color:var(--oa-account-ink);font-size:19px;font-weight:650;line-height:1;
}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-bind[hidden]{display:none}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-bind:disabled{opacity:.48}
/* Platform colour changes the surface; lift and press are shared workbench materials. */
.oa-management.oa-native.oa-x-workspace #platformAccountRail{--oa-account-hue:253}
.oa-management.oa-native #wechatAccountPicker{--oa-account-hue:151}
.oa-management.oa-native #douyinAccountRail{--oa-account-hue:309}
.oa-management.oa-native.oa-account-workspace:not(.oa-x-workspace) #platformAccountRail{--oa-account-hue:19}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-jelly{
 --oa-account-fill:light-dark(oklch(.81 .12 var(--oa-account-hue)),oklch(.43 .14 var(--oa-account-hue)));
 --oa-account-ink:light-dark(#14232c,#f6fbff);
}
.oa-management.oa-native :is(#platformAccountRail,#wechatAccountPicker,#douyinAccountRail)
 :is(#accounts,#douyinAccountList)>:is(.oa-account-jelly,.oa-account-bind){
 position:relative;isolation:isolate;border-radius:13px;
 background:var(--oa-account-fill)!important;border-color:transparent!important;box-shadow:var(--wb-raised)!important;
 transition:background-color 145ms ease-out
}
@media(prefers-reduced-motion:reduce){
 .oa-management.oa-native :is(#platformAccountRail,#wechatAccountPicker,#douyinAccountRail)
 :is(#accounts,#douyinAccountList)>:is(.oa-account-jelly,.oa-account-bind){transition:none}
}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-jelly.is-selected{
 --oa-account-fill:light-dark(oklch(.46 .17 var(--oa-account-hue)),oklch(.77 .16 var(--oa-account-hue)));
 --oa-account-ink:light-dark(#fff,#18202c)
}
.oa-management.oa-native :is(#platformAccountRail,#wechatAccountPicker,#douyinAccountRail)
 :is(#accounts,#douyinAccountList)>:is(.oa-account-jelly:has(>.account-select:active),.oa-account-bind:enabled:active){
 box-shadow:var(--wb-inset)!important
}
@media(any-hover:hover) and (any-pointer:fine){
 .oa-management.oa-native :is(#platformAccountRail,#wechatAccountPicker,#douyinAccountRail)
  :is(#accounts,#douyinAccountList)>:is(.oa-account-jelly,.oa-account-bind:enabled):hover{
  background-color:color-mix(in oklab,var(--oa-account-fill),var(--oa-account-ink) 6%)!important
 }
}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-jelly
 :is(.account-select,.oa-account-copy strong,.oa-account-copy small,.oa-account-id-tail,summary,.oa-account-more){
 color:var(--oa-account-ink)!important
}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-jelly .avatar{
 background:color-mix(in srgb,var(--oa-account-ink) 15%,transparent)!important;color:var(--oa-account-ink)!important
}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-jelly :is(.account-select,summary):focus-visible{
 outline-color:var(--oa-account-ink)
}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-jelly>.account-select{
 background:transparent!important;box-shadow:none!important;border-radius:inherit
}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-jelly .oa-account-copy{
 line-height:1.2;gap:1px;min-width:0
}
.oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-jelly .oa-account-copy>.status{
 white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.2
}
.oa-management.oa-native :is(#accounts,#douyinAccountList) :is(.oa-account-bind,.oa-account-jelly>.account-select):focus-visible{
 outline:2px solid var(--oa-focus,var(--wb-active));outline-offset:-3px
}
@media(max-width:699px){
 .oa-management.oa-native :is(#platformAccountRail,#wechatAccountPicker,#douyinAccountRail):not([data-expanded])
  :is(#accounts,#douyinAccountList)>.oa-account-bind{padding:3px}
}
@media(forced-colors:active){
 .oa-management.oa-native :is(#accounts,#douyinAccountList)>:is(.oa-account-jelly,.oa-account-bind){outline:1px solid ButtonText}
 .oa-management.oa-native :is(#accounts,#douyinAccountList)>.oa-account-jelly.is-selected{outline:2px solid Highlight}
}
"""

STYLE = SHARED_STYLE + FOCUS_STYLE + ACCOUNT_STYLE

SCRIPT = (
    'globalThis.JiuseraCardMotion=(()=>{\n'
    ' const style=' + json.dumps(SHARED_STYLE) + ';\n'
    r'''
 const controls='button,a[href],input,select,textarea,summary,video,audio,[contenteditable],[role=button],[role=slider]';
 const guard='(any-hover:hover) and (any-pointer:fine) and (prefers-reduced-motion:no-preference)';
 const pointer={capture:true,passive:true};
 document.addEventListener('pointerdown',()=>document.documentElement.toggleAttribute('data-jiu-card-pointer',true),pointer);
 document.addEventListener('keydown',event=>{
  if(!event.ctrlKey&&!event.metaKey&&!event.altKey)document.documentElement.removeAttribute('data-jiu-card-pointer');
 },true);
 function mount(root,rules){
  const hover=matchMedia(guard),forced=matchMedia('(forced-colors:active)'),signals=new AbortController();
  const options={passive:true,signal:signals.signal};
  const selection=rules.map(rule=>rule.selector).join(',');
  let active=null,pending=null,frame=0,resting=null;
  const eligible=()=>hover.matches&&!forced.matches;
  const find=node=>node instanceof Element?node.closest(selection):null;
  const inside=(rect,x,y)=>rect&&x>=rect.left&&x<=rect.right&&y>=rect.top&&y<=rect.bottom;
  function reset(){
   if(!active)return;
   const {card,layers,face,primary,rule}=active;
   card.removeAttribute('data-card-hover');
   for(const prop of rule.keepFace?['pitch','yaw']:['pitch','yaw','x','y'])card.style.removeProperty('--wb-card-'+prop);
   primary?.classList.remove('jiu-card-motion-primary');
   if(face&&!rule.keepFace){
    card.style.removeProperty('--jiu-card-motion-distance');
    face.remove();
    card.classList.remove('jiu-card-motion-host','jiu-card-motion-relative','jiu-card-motion-skin','jiu-card-motion-clipped','jiu-card-motion-whole');
    for(const {node} of layers){
     node.classList.remove('jiu-card-motion-part');
     node.style.removeProperty('--wb-card-origin');
     node.style.removeProperty('--jiu-card-motion-depth');
    }
   }
   active=null;
   lifecycle.disconnect();
  }
  function clear(){
   cancelAnimationFrame(frame);
   pending=null;
   frame=0;
   reset();
  }
  function clearRest(){
   resting?.card.removeAttribute('data-card-press-rest');
   resting=null;
  }
  function restOnPress(event){
   if(event.pointerType!=='mouse'){if(active?.rule.lightOnly)clear();return;}
   if(!eligible())return;
   const card=find(event.target);
   if(active?.card===card&&active.rule.lightOnly)return;
   clearRest();
   if(card&&root.contains(card)){
    resting={card,x:event.clientX,y:event.clientY};
    card.setAttribute('data-card-press-rest','');
   }
   clear();
  }
  const lifecycle=new MutationObserver(changes=>{
   const card=active?.card,modal=document.querySelector('dialog:modal');
   if(card&&(!card.isConnected||!card.getClientRects().length||!card.matches(active.rule.selector)||card.closest('[hidden],[inert]')||
      (modal&&!modal.contains(card))||changes.some(change=>change.target===card&&
       ['aria-pressed','aria-current','data-playing','data-state'].includes(change.attributeName))))clear();
  });
  function enter(card,rect){
   const rule=rules.find(item=>card.matches(item.selector));
   const layers=rule.parts.flatMap(([selector,depth])=>[...card.querySelectorAll(selector)].flatMap(node=>
    node instanceof HTMLElement&&!node.matches(controls)&&!node.querySelector(controls)&&
      !rule.stationary?.some(s=>node.matches(s)) ? [{node,depth}] : []));
   let face=null,primary=null;
   const plane=rule.plane&&card.querySelector(rule.plane);
   if(rule.lightOnly||rule.whole){
    face=document.createElement(rule.whole?'i':'span');
    face.className='jiu-card-motion-face';
    face.setAttribute('aria-hidden','true');
    card.append(face);
    if(rule.whole)card.classList.add('jiu-card-motion-whole');
   }else if(plane){
    face=document.createElement('span');
    face.className='jiu-card-motion-face';
    face.setAttribute('aria-hidden','true');
    plane.append(face);
    card.classList.add('jiu-card-motion-host');
   }else if(!rule.model){
    const css=getComputedStyle(card);
    // Check the base paint before moving it. If selected, restore it on exit.
    const skin=rule.skin!==false&&!card.hasAttribute('data-jiu-pressed');
    const positioned=css.position!=='static';
    face=(rule.keepFace&&card.querySelector(':scope>.jiu-card-motion-face'))||document.createElement('span');
    face.className='jiu-card-motion-face';
    face.setAttribute('aria-hidden','true');
    if(skin){
     face.style.background=css.background;
     face.style.border=css.border;
     face.style.boxShadow=css.boxShadow;
    }
    card.classList.add('jiu-card-motion-host');
    if(!positioned)card.classList.add('jiu-card-motion-relative');
    card.classList.toggle('jiu-card-motion-skin',skin);
    card.classList.toggle('jiu-card-motion-clipped',!!rule.clipped);
    primary=rule.primary?card.querySelector(rule.primary):null;
    primary?.classList.add('jiu-card-motion-primary');
    if(!face.parentNode)card.append(face);
    for(const {node,depth} of layers){
     node.classList.add('jiu-card-motion-part');
     node.style.setProperty('--jiu-card-motion-depth',depth+'px');
    }
   }
   active={card,layers,face,primary,rule,rect:rule.whole?rect:null};
   lifecycle.observe(root,{subtree:true,childList:true,attributes:true,attributeFilter:['hidden','inert','open','aria-pressed','aria-current','data-playing','data-state']});
  }
  function paint(){
   frame=0;
   const {card,clientX,clientY}=pending;
   pending=null;
   const rect=active?.card===card&&active.rect||card.getBoundingClientRect();
   if(!eligible()||!card.isConnected||!rect.width||!rect.height){reset();return;}
   if(active?.card!==card){reset();enter(card,rect);}
   const origins=active.layers.map(({node})=>{
    let x=rect.width/2,y=rect.height/2;
    for(let item=node;item&&item!==card;item=item.offsetParent){x-=item.offsetLeft;y-=item.offsetTop;}
    // A scroller is part of the stable layout, not of the transformed plane.
    for(let item=node.parentElement;item&&item!==card;item=item.parentElement){x+=item.scrollLeft;y+=item.scrollTop;}
    return (x+card.scrollLeft)+'px '+(y+card.scrollTop)+'px';
   });
   active.layers.forEach(({node},i)=>{
    if(node.style.getPropertyValue('--wb-card-origin')!==origins[i])node.style.setProperty('--wb-card-origin',origins[i]);
   });
   const x=Math.max(0,Math.min(1,(clientX-rect.left)/rect.width));
   const y=Math.max(0,Math.min(1,(clientY-rect.top)/rect.height));
   if(!active.rule.lightOnly){
    const dx=(2*x-1)*1.35,dy=2*y-1;
    // Keep the moving plane readable when the same treatment is used for wide rows.
    const longest=Math.max(rect.width,rect.height);
    const scale=active.face?Math.min(1,230/longest):1;
    if(active.face)card.style.setProperty('--jiu-card-motion-distance',Math.max(310,longest*1.35)+'px');
    const gain=scale/Math.max(1,Math.hypot(dx,dy));
    card.style.setProperty('--wb-card-pitch',(dy*gain*10).toFixed(2)+'deg');
    card.style.setProperty('--wb-card-yaw',(-dx*gain*14).toFixed(2)+'deg');
   }
   card.style.setProperty('--wb-card-x',(x*100).toFixed(1)+'%');
   card.style.setProperty('--wb-card-y',(y*100).toFixed(1)+'%');
   card.setAttribute('data-card-hover','');
  }
  root.addEventListener('pointerdown',restOnPress,{...options,capture:true});
  root.addEventListener('pointerup',event=>{
   if(resting&&event.pointerType==='mouse'){
    resting.x=event.clientX;resting.y=event.clientY;
   }
  },{...options,capture:true});
  root.addEventListener('pointermove',event=>{
   if(event.pointerType!=='mouse'||!eligible()||event.buttons)return;
   if(resting&&resting.x===event.clientX&&resting.y===event.clientY)return;
   clearRest();
   const card=find(event.target)||(inside(active?.rect,event.clientX,event.clientY)?active.card:null);
   if(!card||!root.contains(card)){if(active?.rect)clear();return;}
   pending={card,clientX:event.clientX,clientY:event.clientY};
   if(!frame)frame=requestAnimationFrame(paint);
  },options);
  root.addEventListener('pointerout',event=>{
   const card=pending?.card||active?.card;
   if(card&&event.pointerType==='mouse'&&find(event.target)===card&&find(event.relatedTarget)!==card&&
     !inside(active?.rect,event.clientX,event.clientY))clear();
  },options);
  for(const name of ['pointerleave','pointercancel','lostpointercapture'])root.addEventListener(name,clear,options);
  for(const mode of [hover,forced])mode.addEventListener('change',()=>{if(!eligible()){clear();clearRest();}},options);
  root.addEventListener('scroll',clear,{...options,capture:true});
  window.addEventListener('blur',clear,options);
  window.addEventListener('resize',()=>{if(active?.rect)clear();},options);
  window.addEventListener('pagehide',clear,options);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)clear();},options);
  return {clear,dispose(){clear();clearRest();signals.abort();}};
 }
 return {mount,style};
})();
''' +
    'JiuseraCardMotion.mount(document,' + json.dumps([{k:v for k,v in row.items() if k!='focus'} for row in FAMILIES],separators=(',',':')) + ');\n'
)
