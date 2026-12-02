"""Account-bound X relationship review in the OpenAhoy workspace."""

HTML = '''
<dialog id="xRelationsDialog" aria-labelledby="xRelTitle">
 <header class="xr-header"><div><h2 id="xRelTitle">关系管理</h2><p id="xRelAccount"></p></div>
 <button id="xRelClose" type="button">关闭</button></header>
 <div class="xr-body">
 <section aria-label="扫描范围"><div class="xr-controls">
 <label>扫描范围<select id="xRelDirection"><option value="both">关注和粉丝</option><option value="following">我关注的人</option><option value="followers">关注我的人</option></select></label>
 <label>每个方向<select id="xRelLimit"><option value="100">前 100 条</option><option value="500">前 500 条</option><option value="all">全部（按页读取）</option></select></label>
 <button id="xRelScan" class="primary" type="button">开始扫描</button><button id="xRelStop" type="button" hidden>停止扫描</button>
 </div><p class="xr-help">X 按返回的关系条数计费。选择「全部」将持续翻页，费用取决于账号规模与开发者应用。</p>
 <div id="xRelGrant" hidden><p>关系管理需要读取关注和粉丝，并允许你逐人确认取关。授权在 X 官方页面完成。</p>
 <button id="xRelAuthorize" type="button">授权关系管理</button>
 <button id="xRelAuthCheck" type="button" hidden>检查授权结果</button>
 <button id="xRelAuthCancel" type="button" hidden>取消授权</button></div>
 <p id="xRelCoverage" aria-live="polite"></p>
 <details id="xRelGrantSettings"><summary>授权设置</summary><p class="xr-help">恢复基础授权后，当前应用可以继续原有操作。下次扫描需重新授权关系管理。</p>
 <button id="xRelRestore" type="button">在 X 恢复基础授权</button></details></section>
 <section id="xRelResults" aria-label="扫描结果" hidden>
 <div class="xr-controls"><label>查看名单<select id="xRelView"><option value="following">我关注的人</option><option value="followers">关注我的人</option></select></label>
 <label>认证类型<select id="xRelBadge"><option value="all">所有类型</option><option value="none">无认证标记</option><option value="blue">蓝标</option><option value="business">金标</option><option value="government">灰标</option><option value="unknown">状态未知</option></select></label></div>
 <p class="xr-help" id="xRelFollowHint" hidden></p>
 <div class="xr-controls xr-range"><label>从第几位<input id="xRelFrom" type="number" min="1" value="1"></label>
 <label>到第几位<input id="xRelTo" type="number" min="1" value="1"></label>
 <button id="xRelSelect" type="button">选中范围内的无标账号</button></div>
 <div class="xr-list-head"><p id="xRelCount"></p><label><input id="xRelSelectedOnly" type="checkbox">只看已选</label></div>
 <ul id="xRelRows"></ul>
 <div class="xr-list-head"><button id="xRelPrev" type="button">上一页</button><span id="xRelPage"></span><button id="xRelNext" type="button">下一页</button></div>
 </section>
 <div id="xRelReview" hidden><p id="xRelTarget"></p><div class="xr-controls">
 <button id="xRelConfirm" type="button">确认取关</button><button id="xRelDismiss" type="button">返回名单</button></div></div>
 <p id="xRelStatus" role="status"></p></div>
</dialog>'''

STYLE = """
#xRelationsDialog{box-sizing:border-box;color:var(--ink,#172126);background:var(--surface,#fff);
 width:min(710px,calc(100% - 24px));max-width:100%;max-height:88vh;max-height:88dvh;
 border:1px solid var(--line,#bfc8cb);border-radius:16px;padding:0;overflow:auto}
#xRelationsDialog::backdrop{background:rgb(16 24 30 / .48)}
#xRelationsDialog [hidden]{display:none!important}
#xRelationsDialog :is(h2,p,ul){margin:0}
#xRelationsDialog .xr-header,#xRelationsDialog .xr-list-head{display:flex;align-items:center;justify-content:space-between;gap:10px}
#xRelationsDialog .xr-header{padding:14px 18px;border-bottom:1px solid var(--line);background:var(--surface);position:sticky;top:0;z-index:1}
#xRelTitle{font-size:19px}#xRelAccount,#xRelCount,#xRelPage,#xRelCoverage,#xRelationsDialog .xr-help{color:var(--muted,#4d595f);font-size:12px;line-height:1.55}
#xRelationsDialog .xr-body{padding:16px 18px}#xRelationsDialog section{margin:0;display:grid;gap:10px}
#xRelResults{border-top:1px solid var(--line);padding-top:14px;margin-top:14px!important}
#xRelationsDialog .xr-controls{display:flex;align-items:flex-end;flex-wrap:wrap;gap:8px 12px}
#xRelationsDialog .xr-controls label{display:grid;gap:4px;font-size:12px}
#xRelationsDialog :is(select,input[type=number]){width:auto;max-width:100%;height:34px;padding:4px 8px;color:inherit;background:var(--surface);border:1px solid var(--line);border-radius:7px}
#xRelationsDialog input[type=number]{width:76px}
#xRelRows{list-style:none;padding:0}#xRelRows li{display:flex;align-items:center;gap:9px;padding:9px 0;border-top:1px solid var(--line)}
#xRelRows .xr-name{flex:1;min-width:0;overflow-wrap:anywhere}#xRelRows .xr-name small{display:block;color:var(--muted)}
#xRelRows .xr-badge{font-size:12px;color:var(--muted)}#xRelRows [data-badge=blue]{color:#247db2}#xRelRows [data-badge=business]{color:#986600}
#xRelGrant,#xRelReview{background:var(--soft,#f4f6f7);border-radius:9px;padding:11px}
#xRelReview:not([hidden]),#xRelStatus:not(:empty){margin-top:12px}#xRelReview p,#xRelGrant p{margin-bottom:7px}
#xRelReview{scroll-margin-top:75px}#xRelStatus{overflow-wrap:anywhere}
.oa-blue-follow{display:inline-flex;align-items:center;justify-content:flex-end;flex-wrap:wrap;gap:4px 6px}
.oa-blue-follow output:not(:empty){flex-basis:100%;font-size:12px;overflow-wrap:anywhere}
#xOperationsRead .oa-blue-follow{margin-inline-start:6px}#xOperationsRead [hidden]{display:none!important}
@media(max-width:480px){#xRelationsDialog .xr-header,#xRelationsDialog .xr-body{padding:10px 12px}
 #xRelRows li:has(.oa-blue-follow){flex-wrap:wrap}#xRelRows .oa-blue-follow{flex-basis:100%}
 #xRelationsDialog .xr-controls{gap:8px}#xRelationsDialog input[type=number]{width:60px}#xRelRows li{gap:5px}}
"""

SCRIPT = r"""
function OAXBlueFollow({user, row, valid, openLink, prepareFollow, ui}) {
 const actions=document.createElement('span');
 actions.className='oa-blue-follow';
 if(!row||typeof user.id!=='string'||!/^[0-9]{1,19}$/.test(user.id)||user.id===row.account_id)return actions;
 const web=document.createElement('button'),status=document.createElement('output');
 web.type='button';ui.set(web,'去 X 关注');ui.attr(web,'title','在 X 打开 @{0} 的关注页',user.username);
 status.setAttribute('role','status');
 const active=()=>actions.isConnected&&valid();
 web.onclick=async event=>{
   if(!event.isTrusted||!active()||web.disabled)return;
   web.disabled=true;
   try{
     await openLink('https://x.com/intent/follow?user_id='+user.id);
     if(active())ui.set(status,'已打开 @{0} 的 X 关注页。',user.username);
   }catch(_){if(active())ui.set(status,'未能打开 X 关注页，请重试。');}
   finally{web.disabled=false;}
 };
 actions.append(web);
 if(row.authorization?.scopes?.includes('follows.write')){
   const native=document.createElement('button');native.type='button';ui.set(native,'用本号 API 关注');
   ui.attr(native,'title','用 @{0} 的开发者应用关注 @{1}，需要 X 开通关注接口。',row.username||row.account_id,user.username);
   native.onclick=event=>{
     if(event.isTrusted&&active()&&!prepareFollow(user))ui.set(status,'请先完成当前账号正在提交的操作。');
   };
   actions.append(native);
 }
 actions.append(status);
 return actions;
}
function OAXRelations({current, call, openLink, prepareFollow, refreshAccounts, ui}) {
 const $ = id => document.getElementById(id);
 const dialog = $('xRelationsDialog'), opener = $('xRelationsOpen');
 const directions = {following:'我关注的人', followers:'关注我的人'};
 const badges = {blue:'蓝标', business:'金标', government:'灰标', none:'无认证标记', unknown:'状态未知'};
 const pageSize = 25;
 const makeList = () => ({users:new Map(), selected:new Set(), pages:0, received:0, state:'尚未扫描', partial:false});
 let session = null, knownGrant = null;
 const owned = s => s && session===s && dialog.open && s.cid===current()?.connection_id &&
   s.revision===current()?.binding_revision;
 const tell = (message,...values) => ui.set($('xRelStatus'),message,...values);
 const clean = (user,list) => user.badge==='none' && !list.outcomes?.has(user.id);
 const fmt = (key,...values) => ui.format(key,values);
 const badgeFilter = () => $('xRelBadge').value;
 const visibleList = () => session.lists[$('xRelView').value];
 function filterUsers(list) {
   return [...list.users.values()].filter(user => badgeFilter()==='all' || user.badge===badgeFilter());
 }
 function setRange() {
   $('xRelFrom').value=1;
   $('xRelTo').value=Math.max(1,filterUsers(visibleList()).length);
 }
 function closeReview() {
   if(session)session.target=null;
   $('xRelReview').hidden=true;
 }
 function displayError(code) {
   const errors={
     X_RELATIONS_SCOPE_REQUIRED:'请先授权当前账号的关系管理权限。',
     X_READ_RATE_LIMITED:'X 已限流，请稍后再扫描。',
     X_HTTP_429:'X 已限流，请稍后再扫描。',
     X_HTTP_402:'X 应用额度不足，请检查账单。',
     X_READ_QUOTA_EXCEEDED:'X 应用额度不足，请检查账单。',
     X_HTTP_401:'X 授权已过期，请重新授权当前账号。',
     X_REAUTHORIZATION_REQUIRED:'X 授权已过期，请重新授权当前账号。',
     X_READ_PERMISSION_DENIED:'X 拒绝访问，请检查当前应用的权限。',
     X_RELATIONS_NO_LONGER_FOLLOWING:'X 显示你已不再关注该账号。',
     X_RELATIONS_STATUS_UNKNOWN:'X 未能确认当前关注状态。',
     X_HTTP_403:'X 拒绝访问，请检查当前应用的权限。',
     X_RELATIONS_BADGE_CHANGED:'目标当前的认证状态不符合取关条件。',
     X_AUTHORIZATION_IN_PROGRESS:'已有 X 授权正在进行，请先完成原授权。',
     X_AUTHORIZATION_ACCOUNT_MISMATCH:'X 返回的账号与当前账号不同。'
   };
   return errors[code] || '操作未完成，请核对 X 返回和当前连接。';
 }
 function controls(s) {
   const locked=s.reading||s.writing||s.authorizing;
   $('xRelDirection').disabled=$('xRelLimit').disabled=locked;
   $('xRelClose').disabled=!!s.writing;
   $('xRelScan').disabled=locked||s.needsGrant||!!s.auth;
   $('xRelStop').hidden=!s.reading;
   $('xRelStop').disabled=s.stop;
   $('xRelGrant').hidden=!s.needsGrant&&!s.auth;
   $('xRelGrantSettings').hidden=!!s.needsGrant||!!s.auth;
   $('xRelRestore').disabled=locked;
   $('xRelAuthorize').hidden=!!s.auth;
   $('xRelAuthorize').disabled=locked;
   $('xRelAuthCheck').hidden=$('xRelAuthCancel').hidden=!s.auth;
   $('xRelAuthCheck').disabled=$('xRelAuthCancel').disabled=s.authorizing;
   $('xRelConfirm').disabled=$('xRelDismiss').disabled=s.writing;
   $('xRelCoverage').textContent=Object.keys(directions).map(key=>{
     const l=s.lists[key];
     return fmt('{0} · {1} 人 / {2} 页 · {3}',fmt(directions[key]),l.users.size,l.pages,
       l.partial&&l.state!=='部分结果'?fmt('部分结果')+' · '+fmt(l.state):fmt(l.state));
   }).join('　');
 }
 function render() {
   const s=session;
   if(!owned(s))return;
   controls(s);
   const direction=$('xRelView').value, list=visibleList(), filtered=filterUsers(list);
   const blueView=badgeFilter()==='blue';
   const shown=!blueView&&$('xRelSelectedOnly').checked?filtered.filter(user=>list.selected.has(user.id)):filtered;
   const totalPages=Math.max(1,Math.ceil(shown.length/pageSize));
   s.page=Math.min(s.page,totalPages);
   $('xRelResults').hidden=!Object.values(s.lists).some(l=>l.pages>0);
   $('xRelSelect').parentElement.hidden=blueView;
   $('xRelSelectedOnly').parentElement.hidden=blueView;
   const followHint=$('xRelFollowHint');
   followHint.hidden=direction!=='followers'||!filtered.some(user=>user.badge==='blue');
   if(!followHint.hidden)ui.set(followHint,'「去 X 关注」使用浏览器登录的账号，请在 X 核对 @{0}。',s.username);
   if(blueView)ui.set($('xRelCount'),'筛出 {0} 个蓝标账号',filtered.length);
   else ui.set($('xRelCount'),'筛出 {0} 人 · 本方向已选 {1} 人',filtered.length,list.selected.size);
   ui.set($('xRelPage'),'{0} / {1}',s.page,totalPages);
   $('xRelPrev').disabled=s.page===1;
   $('xRelNext').disabled=s.page>=totalPages;
   $('xRelSelect').disabled=s.reading||s.writing||!filtered.length;
   const nodes=shown.slice((s.page-1)*pageSize,s.page*pageSize).map(user=>{
     const li=document.createElement('li');
     const input=document.createElement('input');
     input.type='checkbox';input.checked=list.selected.has(user.id);
     const eligible=clean(user,list)&&!s.reading&&!s.writing&&!s.needsGrant;
     input.disabled=!eligible;
     ui.attr(input,'aria-label','选择 @{0}',user.username);
     input.onchange=()=>{if(!owned(s)||!eligible)return;
       if(input.checked)list.selected.add(user.id);else list.selected.delete(user.id);
       closeReview();render();};
     const name=document.createElement('span'),handle=document.createElement('small');
     name.className='xr-name';name.textContent=user.name;handle.textContent='@'+user.username;name.append(handle);
     const badge=document.createElement('span');badge.className='xr-badge';badge.dataset.badge=user.badge;
     ui.set(badge,badges[user.badge]||badges.unknown);
     if(!blueView)li.append(input);
     li.append(name,badge);
     if(direction==='followers'&&user.badge==='blue'&&user.id!==current().account_id){
       if(s.lists.following.users.has(user.id)){
         const mutual=document.createElement('small');ui.set(mutual,'已关注');li.append(mutual);
       }else if(!s.reading&&!s.writing&&!s.authorizing){
         li.append(OAXBlueFollow({user,row:current(),ui,openLink,
           valid:()=>owned(s)&&!s.reading&&!s.writing&&!s.authorizing,
           prepareFollow:target=>{if(!prepareFollow(target))return false;close();return true;}}));
       }
     }
     const outcome=list.outcomes?.get(user.id);
     if(outcome){const tip=document.createElement('small');ui.set(tip,outcome);li.append(tip);}
     if(list.selected.has(user.id)&&eligible){
       const button=document.createElement('button');button.type='button';
       ui.set(button,direction==='following'?'核对取关':'去 X 移除');
       button.onclick=async event=>{
         if(!event.isTrusted||!owned(s)||s.writing||!list.selected.has(user.id))return;
         if(direction==='followers'){
           try{await openLink('https://x.com/i/user/'+user.id);
             if(owned(s))tell('请在 X 中核对登录账号 @{0}，在目标 @{1} 的菜单选择「移除此关注者」。',s.username,user.username);}
           catch(_){if(owned(s))tell('宿主未能打开 X 个人资料。');}
           return;
         }
         s.target=user;
         ui.set($('xRelTarget'),'用 @{0} 取消关注 @{1}？提交前会向 X 再次读取目标的认证状态。',s.username,user.username);
         $('xRelReview').hidden=false;$('xRelConfirm').focus();
       };
       li.append(button);
     }
     return li;
   });
   $('xRelRows').replaceChildren(...nodes);
 }
 async function scan() {
   const s=session;
   if(!owned(s)||s.reading||s.writing||s.needsGrant||s.auth)return;
   closeReview();tell('');
   const selectedDirection=$('xRelDirection').value;
   const keys=selectedDirection==='both'?Object.keys(directions):[selectedDirection];
   const limit=$('xRelLimit').value==='all'?Infinity:Number($('xRelLimit').value);
   s.lists={following:makeList(), followers:makeList()};s.page=1;s.stop=false;s.reading=true;
   $('xRelView').value=keys[0];$('xRelSelectedOnly').checked=false;
   let halt=false;
   try{
     for(const key of keys){
       if(!owned(s)||s.stop||halt)break;
       const list=s.lists[key],seen=new Set();let cursor=null;
       list.state='正在读取';render();
       try{
         while(owned(s)&&!s.stop){
           const size=Math.min(100,limit-list.received);
           const result=await call('RELATIONS_PAGE',{connection_id:s.cid,direction:key,max_results:size,
             ...(cursor?{pagination_token:cursor}:{})});
           if(!owned(s))return;
           if(result.connection_id!==s.cid||result.direction!==key||!Array.isArray(result.users)||
               typeof result.partial!=='boolean'||!(result.next_token===null||typeof result.next_token==='string'))
             throw new Error('X_RELATIONS_INVALID_PAGE');
           list.pages++;list.received+=result.received_count??result.users.length;
           list.partial ||= result.partial;
           for(const user of result.users){
             const previous=list.users.get(user.id);
             if(previous&&previous.badge!==user.badge){
               list.users.set(user.id,{...user,badge:'unknown'});list.partial=true;
             }else list.users.set(user.id,user);
           }
           cursor=result.next_token;
           if(!cursor){list.state='已读到末页';break;}
           if(seen.has(cursor)){list.state='游标重复，已停止';list.partial=true;break;}
           if(list.received>=limit){list.state='达到所选上限';break;}
           if(s.stop){list.state='已停止';break;}
           if(result.partial&&!result.users.length){list.state='部分结果';break;}
           seen.add(cursor);render();
         }
       }catch(error){
         if(!owned(s))return;
         list.state='读取中断';list.partial=true;
         if(error.message==='X_RELATIONS_SCOPE_REQUIRED'){knownGrant=null;s.needsGrant=true;}
         halt=s.needsGrant||['X_READ_RATE_LIMITED','X_READ_QUOTA_EXCEEDED','X_HTTP_429','X_HTTP_402','X_HTTP_401','X_HTTP_403','X_READ_PERMISSION_DENIED','X_REAUTHORIZATION_REQUIRED'].includes(error.message);
         tell(displayError(error.message));
       }
       if(owned(s)&&s.stop&&list.state==='正在读取')list.state='已停止';
     }
   }finally{
     if(owned(s)){s.reading=false;s.stop=false;setRange();render();}
   }
 }
 async function confirm(event) {
   const s=session,user=s?.target,list=s?.lists.following;
   if(!event.isTrusted||!owned(s)||!user||s.writing||s.reading||$('xRelView').value!=='following'||
       !list.selected.has(user.id)||!clean(user,list))return;
   s.writing=true;render();
   let outcome;
   try{
     const result=await call('RELATIONS_UNFOLLOW',{connection_id:s.cid,target_id:user.id});
     if(result.connection_id!==s.cid||result.target_id!==user.id||result.following!==false)
       throw new Error('X_RELATIONS_UNFOLLOW_UNKNOWN');
     outcome='已取关';if(owned(s))tell('X 已确认取消关注 @{0}。',user.username);
   }catch(error){
     if(!owned(s))return;
     if(error.message==='X_RELATIONS_SCOPE_REQUIRED'){knownGrant=null;s.needsGrant=true;}
     if(error.message==='X_RELATIONS_NO_LONGER_FOLLOWING')outcome='已不再关注';
     else if(['X_RELATIONS_BADGE_CHANGED','X_RELATIONS_STATUS_UNKNOWN'].includes(error.message))outcome='状态已变化';
     else if(!/^(X_HTTP_4\d\d|X_READ_(?:RATE_LIMITED|PERMISSION_DENIED|QUOTA_EXCEEDED)|X_RELATIONS_SCOPE_REQUIRED)$/.test(error.message))
       outcome='结果待核对';
     if(outcome==='结果待核对')tell('未确认取关结果，请在 X 核对 @{0} 后重新扫描。',user.username);
     else tell(displayError(error.message));
   }finally{
     if(owned(s)){
       if(outcome){(list.outcomes??=new Map()).set(user.id,outcome);list.selected.delete(user.id);}
       s.writing=false;closeReview();render();
     }
   }
 }
 async function auth(event,operation) {
   const s=session;
   if(!event.isTrusted||!owned(s)||s.authorizing||s.reading||s.writing)return;
   s.authorizing=true;controls(s);
   try{
     if(operation==='start'||operation==='restore'){
       s.baseOnly=operation==='restore';
       const result=await call('RELATIONS_AUTHORIZE',{connection_id:s.cid,...(s.baseOnly?{base_only:true}:{})});
       const url=new URL(result.authorization_url);
       if(url.origin!=='https://x.com'||url.pathname!=='/i/oauth2/authorize'||!result.authorization_handle)
         throw new Error('X_AUTHORIZATION_URL_INVALID');
       if(!owned(s)){await call('CANCEL',{authorization_handle:result.authorization_handle});return;}
       s.auth=result.authorization_handle;
       await openLink(result.authorization_url);
       if(owned(s))tell('请完成 X 官方授权，再检查授权结果。关闭窗口会取消待完成的授权。');
     }else{
       if(!s.auth)return;
       if(operation==='cancel')await call('CANCEL',{authorization_handle:s.auth});
       const result=await call('READ',{authorization_handle:s.auth});
       if(!owned(s))return;
       const a=result.authorization;
       if(a?.state==='BOUND'&&a.result?.connection_id===s.cid){
         s.auth=null;s.needsGrant=!!s.baseOnly;s.grantChanged=true;
         knownGrant={cid:s.cid,revision:s.revision,needsGrant:s.needsGrant};
         if(s.needsGrant){s.lists={following:makeList(),followers:makeList()};closeReview();}
         if(s.needsGrant&&a.result.legacy_registry_ready===false)
           tell('当前账号已恢复基础授权。其他账号或历史应用仍有关联的关系权限，旧版兼容性待处理。');
         else tell(s.needsGrant?'已恢复基础授权。':'授权完成，可以开始扫描。');
       }else if(['AWAITING_AUTHORIZATION','EXCHANGING'].includes(a?.state))tell('等待 X 授权完成。');
       else{s.auth=null;tell(a?.result?.error?displayError(a.result.error):'授权未完成，可以重新发起。');}
     }
   }catch(error){if(owned(s))tell(displayError(error.message));}
   finally{if(owned(s)){s.authorizing=false;render();}}
 }
 opener.onclick=()=>{
   const row=current();
   if(!row||dialog.open)return;
   const scopes=row.authorization?.scopes;
   session={cid:row.connection_id,revision:row.binding_revision,username:row.username||row.account_id,
     lists:{following:makeList(),followers:makeList()},page:1,
     needsGrant:knownGrant?.cid===row.connection_id&&knownGrant.revision===row.binding_revision?
       knownGrant.needsGrant:Array.isArray(scopes)&&!['follows.read','follows.write'].every(k=>scopes.includes(k))};
   $('xRelAccount').textContent='@'+session.username;$('xRelGrantSettings').open=false;
   $('xRelDirection').value='both';$('xRelLimit').value='100';$('xRelBadge').value='all';
   $('xRelView').value='following';$('xRelSelectedOnly').checked=false;
   closeReview();tell('');dialog.showModal();render();
 };
 function close() {
   const s=session;session=null;
   if(s?.auth)void call('CANCEL',{authorization_handle:s.auth}).then(result=>{
     if(result?.state==='BOUND')void refreshAccounts();
   }).catch(()=>{});
   if(s?.grantChanged)void refreshAccounts();
   if(dialog.open)dialog.close();
   $('xRelRows').replaceChildren();ui.raw($('xRelTarget'),'');$('xRelAccount').textContent='';tell('');
 }
 dialog.addEventListener('cancel',event=>{event.preventDefault();if(!session?.writing)close();});
 $('xRelClose').onclick=()=>{if(!session?.writing)close();};
 $('xRelScan').onclick=event=>{if(event.isTrusted)void scan();};
 $('xRelStop').onclick=()=>{if(session?.reading){session.stop=true;controls(session);}};
 $('xRelSelect').onclick=()=>{
   const s=session;if(!owned(s)||s.reading||s.writing)return;
   const list=visibleList(),filtered=filterUsers(list);
   const start=$('xRelFrom').valueAsNumber,end=$('xRelTo').valueAsNumber;
   if(!Number.isInteger(start)||!Number.isInteger(end)||start<1||start>end||end>filtered.length){
     tell('请输入筛选结果内的有效起止序号。');return;}
   for(const user of filtered.slice(start-1,end))if(clean(user,list))list.selected.add(user.id);
   closeReview();tell('候选名单已更新。');render();
 };
 for(const id of ['xRelView','xRelBadge','xRelSelectedOnly'])$(id).onchange=()=>{
   if(!owned(session))return;
   closeReview();session.page=1;setRange();render();
 };
 $('xRelPrev').onclick=()=>{session.page--;render();};$('xRelNext').onclick=()=>{session.page++;render();};
 $('xRelConfirm').onclick=confirm;$('xRelDismiss').onclick=closeReview;
 for(const [id,op] of [['xRelAuthorize','start'],['xRelRestore','restore'],['xRelAuthCheck','check'],['xRelAuthCancel','cancel']])
   $(id).onclick=event=>auth(event,op);
 return {
   sync(){opener.hidden=!current();$('xBlueSearchOpen').hidden=opener.hidden;if(dialog.open&&!owned(session))close();},
   close
 };
}
"""
