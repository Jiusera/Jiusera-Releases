"""Profile and hosted-login surfaces for the normal workbench route."""

def markup(icon):
    return '''
<section id="wbProfile" aria-labelledby="wbProfileTitle" hidden>
 <div class="wb-profile-card">
  <div class="wb-profile-portrait" aria-hidden="true">
   '''+icon('person')+'''
   <img id="wbProfileAvatar" alt="" hidden>
  </div>
  <h1 id="wbProfileTitle" tabindex="-1">Jiusera 账号</h1>
  <p id="wbProfileStatus" role="status"></p>
  <div class="wb-profile-actions" id="wbProfileGuest" hidden>
   <button id="wbProfileLogin" class="primary" type="button">登录</button>
   <button id="wbProfileRegister" type="button">注册</button>
  </div>
  <div class="wb-profile-actions">
   <button id="wbProfileCheck" type="button" hidden>重新检查</button>
   <button id="wbProfileCancel" type="button" hidden>取消</button>
   <button id="wbProfileLogout" type="button" hidden>退出登录</button>
  </div>
 </div>
</section>
'''

STYLE = '''
.oa-native #wbProfile .wb-profile-card {
 width:min(100%,560px);margin:clamp(30px,9vh,96px) auto 14px;padding:clamp(23px,6vw,52px);
 text-align:center;border-radius:24px;color:var(--wb-ink);background:var(--wb-panel,var(--wb-surface));
 box-shadow:var(--wb-raised,var(--wb-depth));overflow-wrap:anywhere
}
.wb-profile-portrait {
 display:grid;place-items:center;width:80px;height:80px;aspect-ratio:1;margin:0 auto 19px;
 border-radius:50%;overflow:hidden;position:relative;background:var(--wb-dock-surface);box-shadow:var(--wb-dock-inset)
}
.oa-native #wbProfile .wb-profile-portrait svg{width:33px;height:33px}
.wb-profile-portrait img,.wb-person img{display:block;object-fit:cover;border-radius:50%;aspect-ratio:1}
.wb-profile-portrait img{position:absolute;inset:0;width:100%;height:100%}
.wb-person img{width:calc(100% - 2px);height:calc(100% - 2px)}
.oa-native #wbProfile #wbProfileTitle {
 position:static;clip-path:none;overflow:visible;white-space:normal;width:auto;height:auto;
 margin:0;font-size:clamp(24px,4vw,34px);line-height:1.2;color:var(--wb-ink)
}
#wbProfileStatus{margin:12px auto 0;max-width:37ch;color:var(--wb-ink);opacity:.72;font-size:14px}
#wbProfileStatus:empty{display:none}
.wb-profile-actions{display:flex;justify-content:center;flex-wrap:wrap;gap:10px}
#wbProfile .wb-profile-actions:not([hidden]):has(>button:not([hidden])){margin-top:22px}
#wbProfile .wb-profile-actions button{min-height:44px;min-width:105px;border-radius:100px}
@media(max-width:500px){
 [data-workbench=profile] #wbSideActions{inset-block-start:0;height:48px;transform:none}
 .wb-profile-portrait{width:68px;height:68px;margin-bottom:16px}
 #wbProfileStatus{font-size:13px}
 #wbProfile .wb-profile-actions button{min-width:94px}
}
'''

SCRIPT = r'''
function JiuseraProfile({call,openLink}){
 const byId=id=>document.getElementById(id);
 const dock=document.querySelector('.wb-person'), dockIcon=dock.querySelector('svg');
 const photo=byId('wbProfileAvatar'), dockPhoto=dock.querySelector('img');
 const title=byId('wbProfileTitle'), status=byId('wbProfileStatus');
 const guest=byId('wbProfileGuest'), login=byId('wbProfileLogin'), register=byId('wbProfileRegister');
 const check=byId('wbProfileCheck'), cancel=byId('wbProfileCancel'), logout=byId('wbProfileLogout');
 let value={state:'CHECKING'}, active=false, ready=false, busy=false, intent=0, timer, message='';

 function picture(image,src,fallback){
   if(!src){
     image.hidden=true;image.removeAttribute('src');
     fallback?.removeAttribute('hidden');
     return;
   }
   if(image.getAttribute('src')===src)return;
   image.hidden=true;fallback?.removeAttribute('hidden');
   image.addEventListener('load',()=>{if(image.getAttribute('src')===src){
     image.hidden=false;fallback?.setAttribute('hidden','');
   }},{once:true});
   image.src=src;
 }
 function paint(){
   const {state,mode,display_name:person,avatar}=value;
   if(state==='AUTHENTICATED')OAUI.raw(title,person);
   else if(state==='GUEST'||state==='NOT_CONFIGURED')OAUI.set(title,'登录或注册');
   else if(state==='PENDING')OAUI.set(title,mode==='register'?'继续注册':'继续登录');
   else OAUI.set(title,'Jiusera 账号');
   const messages={
     CHECKING:'正在检查当前会话…', AUTHENTICATED:'当前 Jiusera 账号',
     GUEST:'使用 1020 统一账号登录 Jiusera。',
     NOT_CONFIGURED:'统一账号服务尚未接入此插件。你可以继续以访客使用工作台。',
     UNAVAILABLE:'暂时无法确认当前会话。请重新检查。',
     PENDING:'请在打开的账号页面完成操作，或在这里取消。'
   };
   OAUI.set(status,message||messages[state]||messages.UNAVAILABLE);
   guest.hidden=state!=='GUEST'&&state!=='NOT_CONFIGURED';
   login.disabled=register.disabled=busy||state==='NOT_CONFIGURED';
   check.hidden=state!=='UNAVAILABLE'&&state!=='PENDING';
   cancel.hidden=state!=='PENDING';logout.hidden=state!=='AUTHENTICATED';
   check.disabled=cancel.disabled=logout.disabled=busy;
   const current=state==='AUTHENTICATED'?avatar:'';
   picture(photo,current,photo.previousElementSibling);
   picture(dockPhoto,current,dockIcon);
   const label=state==='AUTHENTICATED'?'个人主页':'Jiusera 账号';
   OAUI.attr(dock,'aria-label',label);OAUI.attr(dock,'title',label);
   title.parentElement.dataset.sessionState=state;
 }
 function follow(){
   clearTimeout(timer);
   if(active&&!document.hidden&&!busy&&value.state==='PENDING')timer=setTimeout(()=>void read(true),1500);
 }
 function show(next,hint=''){
   value=next;message=hint;paint();follow();
 }
 async function read(quiet=false){
   if(!ready||busy||document.hidden)return;
   const ticket=++intent;
   clearTimeout(timer);
   if(!quiet)show({state:'CHECKING'});
   try{
     const next=await call({action:'session'});
     if(ticket===intent&&!document.hidden)show(next);
   }catch(_){
     if(ticket===intent&&!document.hidden)show({state:'UNAVAILABLE'});
   }
 }
 async function run(action){
   if(busy||!ready)return;
   const prior=value;
   busy=true;++intent;clearTimeout(timer);
   show({state:'CHECKING'});
   try{
     const next=await call(action);
     if(action.action==='begin'){
       if(next.state==='PENDING'&&next.authorization_url){
         const {authorization_url,...waiting}=next;
         await openLink(authorization_url);
         if(!document.hidden)show(waiting);
       }else if(!document.hidden)show(next);
     }else{
       const current=await call({action:'session'});
       if(document.hidden)return;
       if(action.action==='logout'&&current.state!=='GUEST')
         show({state:'UNAVAILABLE'},'尚未确认退出。请重新检查会话。');
       else if(action.action==='cancel'&&current.state==='PENDING'&&current.flow===prior.flow)
         show(current,'尚未确认取消。可以重新检查或再次取消本次操作。');
       else show(current);
     }
   }catch(_){
     if(!document.hidden){
       if(action.action==='begin'&&prior.state==='GUEST'){
         // Retain the exact pending flow if the host could not open the browser.
         try{
           const current=await call({action:'session'});
           if(!document.hidden)show(current,'未能打开账号页面。请取消本次操作后重试。');
         }catch(_){if(!document.hidden)show({state:'UNAVAILABLE'});}
       }else show({state:'UNAVAILABLE'});
     }
   }finally{
     busy=false;paint();follow();
     if(value.state==='CHECKING'&&!document.hidden)void read();
   }
 }
 login.onclick=()=>{if(value.state==='GUEST')void run({action:'begin',mode:'login'});};
 register.onclick=()=>{if(value.state==='GUEST')void run({action:'begin',mode:'register'});};
 check.onclick=()=>void read(value.state==='PENDING');
 cancel.onclick=()=>{if(value.state==='PENDING')void run({action:'cancel',flow:value.flow});};
 logout.onclick=()=>{if(value.state==='AUTHENTICATED')void run({action:'logout',revision:value.revision});};
 OAUI.onChange(paint);
 document.addEventListener('visibilitychange',()=>{
   if(!ready)return;
   if(document.hidden){++intent;show({state:'CHECKING'});}
   else void read();
 });
 window.addEventListener('pageshow',event=>{if(event.persisted)void read();});
 return {
   start(){ready=true;void read();},
   show(on){if(active!==on){active=on;if(on)void read();else follow();}},
   dispose(){ready=false;active=false;++intent;clearTimeout(timer);}
 };
}
'''
