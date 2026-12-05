"""Jiusera chrome for transient result pages and their owned dialogs."""
from html import escape


STYLE = """
body.oa-management.oa-native{
 --result-surface:light-dark(#fff,#29292d);--result-ink:var(--ink);--result-muted:var(--muted);
 --result-fill:var(--oa-fill);--result-hover:var(--oa-hover);
 --result-selected:var(--oa-selection);--result-selected-ink:var(--oa-selected-ink);
 --result-primary:var(--oa-action);--result-primary-ink:var(--oa-action-ink);
 --result-primary-hover:var(--oa-action-hover);--result-focus:var(--oa-focus);
}
.oa-result-document{min-height:100vh;min-height:100dvh;margin:0;display:grid;place-items:center;
 box-sizing:border-box;padding:24px;color-scheme:light dark;background:var(--bg);color:var(--ink)}
.oa-result-document main,.oa-native dialog.oa-result-completed,
.oa-management.oa-native :is(#nativeWorkspace,#inlineBinding) dialog.oa-result-completed{
 box-sizing:border-box;width:min(100%,432px);
 margin-inline:auto;padding:clamp(23px,7vw,36px);border:0;border-radius:20px;
 background:var(--result-surface);color:var(--result-ink);box-shadow:var(--oa-panel-shadow)}
.oa-native dialog.oa-result-completed,.oa-management.oa-native :is(#nativeWorkspace,#inlineBinding) dialog.oa-result-completed{
 width:min(calc(100% - 32px),432px);max-height:calc(100dvh - 32px);overflow:auto}
/* The canvas and account workbenches apply their own relief to native buttons. */
.oa-native dialog.oa-result-completed{
 border:0!important;background:var(--result-surface)!important;box-shadow:var(--oa-panel-shadow)!important}
dialog.oa-result-completed > :not(.oa-result-card){display:none!important}
.oa-result-card{display:grid;justify-items:start;gap:14px;min-width:0;font-size:14px;line-height:1.5}
.oa-result-card .wb-brand-art{width:112px;margin:0 0 5px}
.oa-result-card h1,.oa-result-card h2{margin:0;font-size:clamp(22px,6vw,25px);line-height:1.26;font-weight:800}
.oa-management.oa-native .oa-result-card h2[tabindex="-1"]:focus{outline:none}
.oa-management.oa-native :is(#nativeWorkspace,#inlineBinding) .oa-result-card h2[tabindex="-1"]:focus{outline:none}
.oa-result-card p{margin:0;color:var(--result-muted);overflow-wrap:anywhere}
.oa-result-card .oa-result-time{min-height:21px;font-weight:650;font-variant-numeric:tabular-nums;color:var(--result-ink)}
.oa-result-mark{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;
 background:var(--result-selected);color:var(--result-selected-ink);font-size:22px;font-weight:800;line-height:1}
.oa-result-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:4px}
.oa-native .oa-result-card button{
 border:0!important;border-radius:11px;min-height:40px;padding:8px 14px;box-shadow:none!important;filter:none;
 font:inherit;font-weight:650;color:var(--result-ink)!important;background:var(--result-fill)!important;cursor:pointer}
.oa-native .oa-result-card button:hover{background:var(--result-hover)!important}
.oa-native .oa-result-card button.oa-result-primary{
 color:var(--result-primary-ink)!important;background:var(--result-primary)!important}
.oa-native .oa-result-card button.oa-result-primary:hover{background:var(--result-primary-hover)!important}
.oa-result-card button:focus-visible,
.oa-management.oa-native :is(#nativeWorkspace,#inlineBinding) .oa-result-card button:focus-visible{
 outline:2px solid var(--result-focus);outline-offset:3px}
.oa-result-card [hidden]{display:none!important}
"""

COUNTDOWN = r"""
function OAResultCountdown(render, finish) {
 const until=performance.now()+5000;
 let previous=5;
 render(previous);
 const timer=setInterval(()=>{
   const seconds=Math.ceil((until-performance.now())/1000);
   if(seconds<=0){clearInterval(timer);finish();return;}
   if(seconds!==previous){previous=seconds;render(seconds);}
 },80);
 return ()=>clearInterval(timer);
}
"""

DIALOG_SCRIPT = COUNTDOWN + r"""
function OACompleteResult(dialog,{title,detail='',dismiss=()=>dialog.close(),action=null}){
 if(!dialog.open||dialog.classList.contains('oa-result-completed'))return;
 const ui=globalThis.OAUI||globalThis.OAPlainUI;
 const card=document.createElement('section'),brand=document.createElement('span'),
  mark=document.createElement('span'),heading=document.createElement('h2'),
  context=document.createElement('p'),timer=document.createElement('p'),actions=document.createElement('div');
 card.className='oa-result-card';brand.className='oa-jiusera-logo wb-brand-art';
 brand.setAttribute('role','img');brand.setAttribute('aria-label','Jiusera');
 mark.className='oa-result-mark';mark.textContent='✓';mark.setAttribute('aria-hidden','true');
 heading.id=dialog.id+'-completed';heading.tabIndex=-1;ui.set(heading,title);
 context.hidden=!detail;context.textContent=detail;
 timer.className='oa-result-time';
 actions.className='oa-result-actions';
 function add(label,run,primary=false){
   const button=document.createElement('button');button.type='button';
   if(primary)button.className='oa-result-primary';
   ui.set(button,label);button.onclick=run;actions.append(button);
 }
 if(action)add(action.label,()=>{dismiss();void action.run();},true);
 add('关闭',dismiss,!action);
 card.append(brand,mark,heading,context,timer,actions);
 const originalLabel=dialog.getAttribute('aria-labelledby');
 dialog.setAttribute('aria-labelledby',heading.id);
 dialog.classList.add('oa-result-completed');dialog.append(card);
 const stop=OAResultCountdown(seconds=>ui.set(timer,'{0} 秒后自动关闭',seconds),()=>{
   if(dialog.open&&card.isConnected)dismiss();
 });
 dialog.addEventListener('close',()=>{
   stop();card.remove();dialog.classList.remove('oa-result-completed');
   if(originalLabel)dialog.setAttribute('aria-labelledby',originalLabel);
   else dialog.removeAttribute('aria-labelledby');
 },{once:true});
 heading.focus({preventScroll:true});
}
"""

PANEL_SCRIPT = COUNTDOWN + r"""
const hint=document.getElementById('hint'),manual=document.getElementById('closeResult');
function finish(){
 try{window.close();}catch(_){}
 setTimeout(()=>{
   if(!window.closed){
     hint.textContent='浏览器未能自动关闭，请手动关闭此页并返回 Jiusera。';
     manual.hidden=false;
   }
 },350);
}
manual.onclick=finish;
try{window.opener=null;}catch(_){}
OAResultCountdown(seconds=>{hint.textContent=seconds+' 秒后自动关闭';},finish);
"""


def result_page(nonce, *, title, saved, failure):
    from .management_fonts import style as font_style
    from .management_workspace_ui import NATIVE_FINISH_STYLE
    from .own_branding import jiusera_header, jiusera_header_style

    css = NATIVE_FINISH_STYLE + font_style() + jiusera_header_style() + STYLE
    status = ('<span class="oa-result-mark" aria-hidden="true">✓</span>'
              '<h1>账号已核对并保存</h1><p id="hint" class="oa-result-time">5 秒后自动关闭</p>'
              '<div class="oa-result-actions"><button id="closeResult" class="oa-result-primary" hidden>'
              '关闭此页</button></div>') if saved else '<h1>授权未完成</h1><p>' + escape(failure) + '</p>'
    script = f'<script nonce="{nonce}">{PANEL_SCRIPT}</script>' if saved else ''
    return (f'<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title>'
            f'<style nonce="{nonce}">{css}</style><body class="oa-management oa-native oa-result-document">'
            f'<main class="oa-result-card">{jiusera_header(trim=True)}{status}</main>{script}</body></html>').encode()
