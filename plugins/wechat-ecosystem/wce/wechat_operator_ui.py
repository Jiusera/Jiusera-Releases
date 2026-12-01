"""The managed comments and signed reader-message views."""

STYLE = '''
.wx-operator-panel{display:grid;gap:10px;max-width:820px;min-width:0}
.wx-operator-panel .actions{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:0}
.wx-operator-panel label{display:grid;gap:4px;min-width:0}
.wx-operator-panel input,.wx-operator-panel textarea,.wx-operator-panel select{max-width:100%;box-sizing:border-box}
.wx-operator-panel [hidden]{display:none!important}
.wx-operator-panel ol{list-style:none;padding:0;margin:0;display:grid;gap:9px}
.wx-operator-panel li{padding:10px 12px;border:1px solid var(--line);border-radius:12px;display:grid;gap:6px;min-width:0}
.wx-operator-panel p{margin:0;overflow-wrap:anywhere;white-space:pre-wrap}
.wx-operator-panel small{color:var(--muted)}
.wx-operator-panel li textarea{min-height:72px;width:min(100%,620px)}
.wx-operator-panel dialog{width:min(94vw,440px);box-sizing:border-box}
'''

SCRIPT = r'''
const OAWechatOperators=(()=>{
 const label={
    OBSERVED:'已读取本号记录。',OPERATOR_UNAVAILABLE:'本号当前未开放此操作。',
    ORIGINAL_BROADCAST_ID_UNAVAILABLE:'没有可核对的原群发 ID。此前只普通发表的文章暂不能在这里读取留言。',
    WORKSPACE_ACCESS_DENIED:'本号未授予这项权限。',OPERATOR_CONFLICT:'本号授权或开关已有变化。请重新读取后核对原任务。',
    RATE_LIMITED:'微信暂时限制调用，请稍后查询原结果。',NOT_REQUESTED:'尚未发送',
    REPLIED:'微信已保存本条留言回复',ALREADY_REPLIED:'微信已有回复',WECHAT_ACCEPTED:'微信已受理，送达状态未核',
    NOT_SENT:'微信明确拒绝发送',UNKNOWN:'原发送结果待确认，请查原回复',RESULT_UNKNOWN:'原发送结果待确认，请查原回复',
    EXPIRED:'已超出 48 小时回复时限',LOCAL_WINDOW_LIMIT:'本号在当前回复窗口已达次数上限',
    INVALID_OPERATOR_ARGUMENTS:'请核对原记录、文本长度和所选篇次。'
 };
 const scoped=(account,kind)=>'jiusera-wechat-operator-v1:'+account.connection_id+':'+account.component_grant?.generation+':'+kind;
 const broadcasts=account=>scoped(account,'broadcasts');
 const reference=value=>typeof value==='string'&&/^[a-f0-9]{48}$/.test(value);
 function rememberBroadcast(account,attempt,titles){
   if(!account||!reference(attempt)||!Array.isArray(titles)||!titles.length||titles.length>8)return;
   try{
     const key=broadcasts(account),rows=JSON.parse(localStorage.getItem(key)||'[]');
     localStorage.setItem(key,JSON.stringify([{attempt,titles:titles.map(title=>String(title).slice(0,100))},
       ...rows.filter(row=>row.attempt!==attempt)].slice(0,24)));
   }catch(_){}
 }
 function open({view,account,body,valid,call,official,status}){
   const ui=OAUI,make=tag=>document.createElement(tag),panel=make('section');
   panel.className='wx-operator-panel';
   const comments=view==='comments',kind=comments?'comment':'customer';
   const readCap=comments?'comment_read':'inbox_text_read',writeCap=comments?'comment_reply':'customer_reply';
   const readOp=comments?'operator_comments':'operator_inbox',refKey=comments?'comment_ref':'message_ref';
   const page=make('ol'),head=make('div'),footer=make('div'),policyLine=make('p');
   const source=make('div');head.className=footer.className=source.className='actions';
   const button=(title,f)=>{const item=make('button');item.type='button';ui.set(item,title);item.onclick=f;return item;};
   const say=(state,...args)=>status(label[state]||state,...args);
   const detail=make('p');
   ui.set(detail,comments?'仅查看本工作区有回执的原群发，按篇次读留言。':'显示本号最近 48 小时已收到的微信文本。');
   const fallback=button('打开微信公众平台',official);
   let policy=null,capabilities={},busy=false,issued=0,offset=0,after=null;
   const read=button('重新读取',()=>void load());
   function sync(){
     const canRead=capabilities[readCap]?.enabled===true,canWrite=capabilities[writeCap]?.enabled===true;
     read.disabled=busy||!canRead;
     for(const button of source.querySelectorAll('button'))button.disabled=busy||!canRead;
     stop.hidden=!canWrite&&!policy?.enabled;
     stop.disabled=busy||!policy;
     ui.set(stop,policy?.enabled?'关闭本号人工回复':'开启本号人工回复');
     ui.set(policyLine,canWrite?(policy?.enabled?'本号人工回复已开启，每条仍需确认。':'本号人工回复当前关闭。'):
       '本号当前只读，发送功能未启用。');
   }
   const stop=button('开启本号人工回复',async()=>{
     if(busy||!policy)return;
     const next=!policy.enabled;
     busy=true;sync();
     try{
       const result=await call('operator_'+kind+'_policy_set',{enabled:next});
       if(!valid())return;
       if(result.state==='OBSERVED'){policy=result;await load();}
       else say(result.state);
     }catch(_){if(valid())say('本号回复开关暂不可用。');}
     finally{if(valid()){busy=false;sync();}}
   });
   const group=make('select'),article=make('select'),original=make('input');
   original.type='text';original.autocomplete='off';original.spellcheck=false;original.maxLength=48;
   if(comments){
     let rows=[];
     try{rows=JSON.parse(localStorage.getItem(broadcasts(account))||'[]');}catch(_){}
     const add=(select,value,name)=>{const option=make('option');option.value=value;option.textContent=name;select.append(option);};
     for(const row of rows)if(reference(row.attempt)&&Array.isArray(row.titles))add(group,row.attempt,row.titles[0]);
     add(group,'',ui.format('输入原群发回执'));
     const groupField=make('label'),articleField=make('label'),originalField=make('label');
     function choices(){
       const titles=rows.find(row=>row.attempt===group.value)?.titles||[];
       originalField.hidden=Boolean(group.value);article.replaceChildren();
       for(let i=0;i<(titles.length||8);i++)add(article,String(i),titles[i]||ui.format('第 {0} 篇',[i+1]));
     }
     groupField.append(ui.label('原群发'),group);
     articleField.append(ui.label('篇次'),article);
     originalField.append(ui.label('Jiusera 群发回执'),original);
     source.append(groupField,articleField,originalField,button('读取所选篇留言',()=>{offset=0;void load();}));
     group.onchange=()=>{choices();offset=0;issued++;page.replaceChildren();footer.replaceChildren();};
     article.onchange=original.oninput=()=>{offset=0;issued++;page.replaceChildren();footer.replaceChildren();};
     choices();
   }
   head.append(read,stop);
   panel.append(detail,source,head,policyLine,page,footer,fallback);
   body.replaceChildren(panel);
   function draftReply(row,item){
     const pendingKey=scoped(account,kind+':'+row[refKey]),replyStatus=make('small');
     function saved(){
       try{return localStorage.getItem(pendingKey)==='sent';}catch(_){return true;}
     }
     ui.set(replyStatus,label[row.reply_state]||row.reply_state);
     item.append(replyStatus);
     const actions=make('div');actions.className='actions';item.append(actions);
     const canReply=capabilities[writeCap]?.enabled===true&&policy?.enabled===true&&row.reply_state==='NOT_REQUESTED'&&!saved();
     let running=false;
     const query=button('查原回复',async()=>{
       if(running||!valid())return;
       running=true;query.disabled=true;
       try{
         const found=await call('operator_'+kind+'_status',{[refKey]:row[refKey]});
         if(valid())ui.set(replyStatus,label[found.state]||found.state);
       }catch(_){if(valid())ui.set(replyStatus,'原回复暂时无法读取。');}
       finally{running=false;if(valid())query.disabled=false;}
     });
     if(!canReply){actions.append(query);return;}
     const textarea=make('textarea'),input=make('label');textarea.maxLength=comments?600:2000;
     input.append(ui.label('回复文本'),textarea);item.insertBefore(input,actions);
     const send=button('预览并确认发送',()=>{
       const text=textarea.value.trim();
       if(!text||!valid()||running)return;
       if(!comments&&new TextEncoder().encode(text).length>2000){say('INVALID_OPERATOR_ARGUMENTS');return;}
       const modal=make('dialog'),caption=make('p');
       caption.textContent=text;
       const final=button('确认发送本条回复',async()=>{
         if(running||!valid()||!modal.open)return;
         running=true;final.disabled=true;
         try{
           if(saved()){modal.close();actions.replaceChildren(query);return;}
           localStorage.setItem(pendingKey,'sent');
           modal.close();actions.replaceChildren(query);query.disabled=true;textarea.disabled=true;
           const result=await call('operator_'+kind+'_reply',{[refKey]:row[refKey],revision:policy.revision,text,confirm_send:true});
           if(valid())ui.set(replyStatus,label[result.state]||result.state);
         }catch(_){if(valid())ui.set(replyStatus,'原发送结果待确认，请查原回复。');}
         finally{running=false;if(valid())query.disabled=false;}
       });
       modal.append(caption,button('取消',()=>modal.close()),final);
       modal.addEventListener('close',()=>modal.remove(),{once:true});
       item.append(modal);modal.showModal();
     });
     actions.append(send,query);
   }
   async function load(){
     if(!capabilities[readCap]?.enabled||!valid())return;
     const request=++issued,attempt=group.value||original.value.trim();
     page.replaceChildren();footer.replaceChildren();
     if(comments&&!reference(attempt)){say('请选择已确认群发，或填原 Jiusera 群发回执。');return;}
     const args=comments?{attempt,index:Number(article.value),begin:offset,count:20}:after?{after}:{};
     try{
       say('正在读取本号记录…');
       const result=await call(readOp,args);
       if(!valid()||request!==issued)return;
       if(result.state!=='OBSERVED'||!Array.isArray(result.items)){say(result.state);return;}
       for(const row of result.items){
         const item=make('li'),quote=make('p');quote.textContent=row.text;item.append(quote);
         if(!comments&&row.received_at){
           const at=make('small');at.textContent=new Date(row.received_at*1000).toLocaleString();
           item.append(at);
         }
         draftReply(row,item);page.append(item);
       }
       if(comments&&offset>0)footer.append(button('上一页',()=>{offset=Math.max(0,offset-20);void load();}));
       if(comments?offset+20<result.total:Boolean(result.after)){
         footer.append(button('下一页',()=>{if(comments)offset+=20;else after=result.after;void load();}));
       }
       if(!comments&&after)footer.append(button('回到最新',()=>{after=null;void load();}));
       if(comments&&result.items.length)
         status('本页看到 {0} 条未回复留言。',result.observed_pending_in_page);
       else say(result.items.length?'OBSERVED':comments?'本篇当前页没有留言。':'本号最近 48 小时没有可读取的文本消息。');
     }catch(_){if(valid()&&request===issued)say('本号记录暂时无法读取。');}
   }
   stop.hidden=true;sync();
   void (async()=>{
     try{
       const result=await call('operator_capabilities');
       if(!valid())return;
       if(result.state!=='OBSERVED'){say(result.state);return;}
       capabilities=result.actions||{};
       if(!capabilities[readCap]?.enabled){say(capabilities[readCap]?.permission===false?'WORKSPACE_ACCESS_DENIED':'OPERATOR_UNAVAILABLE');return;}
       policy=await call('operator_'+kind+'_policy');
       if(!valid())return;
       if(policy.state!=='OBSERVED')policy=null;
       sync();await load();
     }catch(_){if(valid())say('本号记录暂时无法读取。');}
   })();
 }
 return {open,rememberBroadcast};
})();
'''
