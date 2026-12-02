"""Independent WeChat draft and published columns, with in-place draft editing."""

HTML = r'''
<section id="wechatArticlesPage" hidden data-pane="published" aria-labelledby="wechatArticlesHeading">
 <header class="wx-setup-heading"><h2 id="wechatArticlesHeading">文章与草稿</h2>
  <button id="wechatArticlesBack" type="button">返回本号主页</button>
  <button id="wechatArticlesData" type="button" aria-controls="wxOpsArticleData">文章数据</button>
  <div class="wx-article-mobile" aria-label="文章分类">
   <button id="wechatArticlesPublished" type="button" aria-pressed="true">已发表</button>
   <button id="wechatArticlesDrafts" type="button" aria-pressed="false">草稿箱</button>
  </div>
 </header>
 <div id="wechatArticleColumns">
  <section data-kind="published" aria-labelledby="wechatPublishedTitle"><h3 id="wechatPublishedTitle">已发表</h3>
   <input data-search type="search" aria-label="筛选本页文章" placeholder="筛选本页文章"><p data-state role="status"></p><p data-filter role="status" hidden></p><ol></ol><button data-next hidden>下一页</button></section>
  <section data-kind="drafts" aria-labelledby="wechatDraftsTitle"><h3 id="wechatDraftsTitle">草稿箱</h3>
   <button id="wechatNewArticle" type="button" hidden>新建图文草稿</button>
   <input data-search type="search" aria-label="筛选本页文章" placeholder="筛选本页文章"><p data-state role="status"></p><p data-filter role="status" hidden></p><ol></ol><button data-next hidden>下一页</button></section>
 </div>
 <div id="wechatArticleDetail" hidden>
  <div class="wx-article-detail-head"><button id="wechatArticlesListBack" type="button">返回文章列表</button>
   <button id="wechatArticleOfficial" type="button" hidden>打开微信原文</button></div>
  <p id="wechatArticlesStatus" role="status"></p>
  <div id="wechatArticlesReader"></div>
 </div>
</section>'''

STYLE = r'''
#wechatArticlesPage{min-width:0;overflow:auto;padding:4px 7px 18px}
#wechatArticlesPage .wx-setup-heading{margin-bottom:14px;flex-wrap:wrap}
#wechatArticlesPage .wx-setup-heading h2{margin:0;font-size:22px}
#wechatArticleColumns{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
#wechatArticleColumns>section{min-width:0;border-radius:16px;background:var(--surface);box-shadow:var(--oh-press);padding:12px}
#wechatArticleColumns h3{margin:0 0 10px}
#wechatNewArticle{margin-bottom:8px}
#wechatArticleColumns [data-search]{width:min(100%,260px);min-height:33px;margin-bottom:8px}
#wechatArticleColumns [data-state]:empty,#wechatArticlesStatus:empty{display:none}
#wechatArticleColumns ol{list-style:none;padding:0;margin:0 0 8px;display:grid;gap:8px}
#wechatArticleColumns .wx-article-card{width:100%;min-width:0;display:flex;justify-content:start;gap:11px;
 text-align:start;white-space:normal;overflow-wrap:anywhere;min-height:56px;padding:8px 10px}
.wx-article-card img{width:52px;height:45px;object-fit:cover;border-radius:6px;flex:none}
.wx-article-card span{display:grid;gap:3px}
.wx-article-card small{font-weight:400;color:var(--muted)}
.wx-article-mobile{display:none}
.wx-article-detail-head{display:flex;gap:8px;margin:0 0 12px}
#wechatArticleDetail:not([hidden]){max-width:1000px}
#wechatArticlesReader{overflow-wrap:anywhere}
#wechatArticlesReader article{box-sizing:border-box;max-width:660px;padding:clamp(12px,3vw,26px);
 background:var(--surface);border-radius:12px;line-height:1.75}
#wechatArticlesReader img{max-width:100%;height:auto;border-radius:6px}
#wechatArticlesReader article :is(h3,h4){margin-block:12px 7px}
#wechatArticleEditor{display:grid;gap:12px;grid-template-columns:minmax(0,1fr) minmax(145px,238px);align-items:start}
#wechatArticleEditor :is(label,fieldset){display:grid;gap:6px;min-width:0;margin:0}
#wechatArticleEditor fieldset{border:0;padding:0}
#wechatArticleEditor :is(input[type=text],textarea){box-sizing:border-box;width:100%;min-height:40px}
.wx-article-body,.wx-article-fields{display:grid;gap:8px;background:var(--surface);box-shadow:var(--oh-press);
 min-width:0;padding:11px;border-radius:12px}
.wx-article-body [contenteditable]{outline-offset:2px;min-height:22px;padding:6px;background:var(--oh-surface);border-radius:5px}
.wx-article-format{display:flex;gap:6px}
.wx-article-fields [type=file]{max-width:100%;font-size:12px}
#wechatArticlesReader article[data-phone]{max-width:390px}
.wx-article-author,.wx-article-digest{color:var(--muted)}
@media(max-width:720px){
 #wechatArticleColumns,#wechatArticleEditor{grid-template-columns:minmax(0,1fr)}
 #wechatArticlesPage[data-pane=published] [data-kind=drafts],
 #wechatArticlesPage[data-pane=drafts] [data-kind=published]{display:none}
 .wx-article-mobile{display:flex;gap:8px}
}
'''

SCRIPT = r'''
function wechatPublishedArticleId(value){return typeof value==='string'&&/^[A-Za-z0-9_+./=-]{1,512}$/.test(value);}
function wechatPublishedURL(value){
  if(typeof value!=='string'||value.length>4096||/[\s\\]/.test(value)||
     !/^https?:\/\/mp\.weixin\.qq\.com(?::(?:80|443))?\/s(?:[/?#]|$)/.test(value))return null;
  try{
    const target=new URL(value);
    if(!['http:','https:'].includes(target.protocol)||target.hostname!=='mp.weixin.qq.com'
      ||target.username||target.password||target.port||!/^\/s(?:\/[A-Za-z0-9_-]+)?$/.test(target.pathname)
      ||(target.hash&&target.hash!=='#rd'))return null;
    return value;
  }catch(_){return null;}
}
function OAWechatArticles(call,openLink,back,accountStatus,bindContext){
 const $=id=>document.getElementById(id),ui=globalThis.OAUI,make=tag=>document.createElement(tag);
 const page=$('wechatArticlesPage'),columns=$('wechatArticleColumns'),detail=$('wechatArticleDetail'),reader=$('wechatArticlesReader');
 const status=(text,...args)=>ui.set($('wechatArticlesStatus'),text,...args);
 const drafts=new Map(),newArticle=$('wechatNewArticle');
 const panes=Object.fromEntries([...columns.children].map(node=>[node.dataset.kind,{node,next:null,run:0,started:false}]));
 const singleColumn=matchMedia('(max-width:720px)');
 let row=null,identity='',grantKey='',detailRun=0,activeState=null,focusOrigin=null,managedActions=[];
 const recovery=OAWechatRecovery.mount($('wechatArticlesStatus'),{area:'articles',valid:()=>!!row&&!detail.hidden});
 const makeKey=()=> 'article-'+[...crypto.getRandomValues(new Uint8Array(16))].map(v=>v.toString(16).padStart(2,'0')).join('');
 const direct=()=>Boolean(row&&row.binding_provider!=='WECHAT_THIRD_PARTY');
 const managed=action=>managedActions.includes(action);
 const managedTool='own.wechat.authorized_write';
 const managedNew=()=>identity+':new-article:managed';
 const knownKey=ref=>'jiusera-wechat-managed-owned:'+identity+':'+ref;
 function knownManaged(ref){
   try{return localStorage.getItem(knownKey(ref))==='yes';}catch(_){return false;}
 }
 function pendingManaged(id){
   try{return managedReceipt({id});}catch(_){return null;}
 }
 const broker=()=>row?.component_grant?.state==='ACTIVE'&&row.component_grant.permissions?.some(x=>x===11||x===100);
 const officialPublished=()=>row?.component_grant?.state==='ACTIVE'&&row.component_grant.permissions?.includes(7);
 const button=(text,click)=>{
   const item=make('button');item.type='button';ui.set(item,text);item.onclick=click;return item;
 };
 function createReceipt(state,key){
   const scoped='jiusera-wechat-create-news:'+state.cid;
   if(key===undefined){
     const saved=localStorage.getItem(scoped);
     return /^article-[a-f0-9]{32}$/.test(saved||'')?saved:null;
   }
   if(key)localStorage.setItem(scoped,key);
   else if(localStorage.getItem(scoped)===state.pending)localStorage.removeItem(scoped);
 }
 function clearCreateReceipt(state){
   if(state.isNew){try{createReceipt(state,null);}catch(_){}}
 }
 function openNewArticle(){
   if(newArticle.hidden||!direct()&&!managed('create')&&!pendingManaged(managedNew()))return;
   const isManaged=newArticle.dataset.managed==='true';
   const id=identity+':new-article:'+(isManaged?'managed':'direct');
   const state=drafts.get(id)||{id,cid:row.connection_id,isNew:true,managed:newArticle.dataset.managed==='true',index:0,article:{title:'',author:'',digest:''},
      body:'<p></p>',changes:{},coverFile:null};
   try{state.pending??=(state.managed?managedReceipt(state):createReceipt(state));}catch(_){}
   drafts.set(id,state);activeState=state;focusOrigin=newArticle;
   columns.hidden=true;detail.hidden=false;$('wechatArticleOfficial').hidden=true;
   status(state.pending?'原保存结果尚未确认，可查询原结果。':'');
   edit(state);
 }
 function link(url,image=false){
   try{
     const target=new URL(url);
     if(target.protocol!=='https:'||target.username||target.password||target.port)return null;
     if(image)return ['mmbiz.qpic.cn','mmbiz.qlogo.cn'].includes(target.hostname)?target.href:null;
     return target.hostname==='mp.weixin.qq.com'&&/^\/s(?:\/|$)/.test(target.pathname)?target.href:null;
   }catch(_){return null;}
 }

 function previewImage(url){return link(typeof url==='string'&&url.startsWith('http:')?'https:'+url.slice(5):url,true);}
 function cover(url,alt){
   const src=previewImage(url);if(!src)return null;
   const image=make('img');image.alt=alt;image.loading='lazy';image.referrerPolicy='no-referrer';image.src=src;return image;
 }
 function content(html){
   const template=make('template');template.innerHTML=html;
   const allowed=new Set(['P','DIV','SECTION','H1','H2','H3','H4','H5','H6','STRONG','B','EM','I','U','S','UL','OL','LI','BLOCKQUOTE','BR','PRE','CODE','FIGCAPTION','HR','SPAN','FIGURE']);
   const blocked=new Set(['SCRIPT','STYLE','IFRAME','OBJECT','TEMPLATE','NOSCRIPT','SVG','MATH','VIDEO','AUDIO','INPUT','BUTTON']);
   const result=document.createDocumentFragment();
   function copy(src,dst){
     if(src.nodeType===3){dst.append(document.createTextNode(src.textContent));return;}
     if(src.nodeType!==1||blocked.has(src.tagName))return;
     if(src.tagName==='IMG'){
       const image=cover(src.getAttribute('src')||src.getAttribute('data-src'),src.alt);
       if(image)dst.append(image);else if(src.alt)dst.append(document.createTextNode(src.alt));
       return;
     }
     if(src.tagName==='A'){
       const url=link(src.getAttribute('href'));
       if(url){dst.append(button(src.textContent,()=>void openLink(url)));return;}
     }
     if(!allowed.has(src.tagName)){for(const child of src.childNodes)copy(child,dst);return;}
     const node=make(src.tagName.toLowerCase());
     for(const child of src.childNodes)copy(child,node);
     dst.append(node);
   }
   for(const node of template.content.childNodes)copy(node,result);
   return result;
 }
 async function invoke(name,cid,args){
   const value=await call(name,{connection_id:cid,...args});
   if(value?.isError||!value?.structuredContent)throw Error(value?.structuredContent?.error||'UNAVAILABLE');
   return value.structuredContent;
 }
 async function managedAvailability(cid,generation,valid){
   try{
     const value=await invoke(managedTool,cid,{action:'capabilities'});
     if(valid()&&value.state==='OBSERVED'&&value.grant_generation===generation)
       managedActions=Array.isArray(value.actions)?value.actions:[];
   }catch(_){}
 }
 async function allContent(name,cid,args){
   const parts=[];let offset=0,first=null;
   while(offset!==null){
     const value=await invoke(name,cid,{...args,content_offset:offset,
        ...(first&&name==='own.wechat.content'?{content_sha256:first.content_sha256}:{})});
     if(typeof value.content!=='string'||!(/^[a-f0-9]{64}$/.test(value.content_sha256))||
        (first&&value.content_sha256!==first.content_sha256))throw Error('UNAVAILABLE');
     first??=value;parts.push(value.content);
     const next=value.next_content_offset;
     if(next!==null&&(!Number.isSafeInteger(next)||next<=offset||next>2097152))throw Error('UNAVAILABLE');
     offset=next;
   }
   const content=parts.join('');
   const actual=[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(content)))]
      .map(v=>v.toString(16).padStart(2,'0')).join('');
   if(actual!==first.content_sha256)throw Error('UNAVAILABLE');
   return {...first,content};
 }
 function togglePane(kind){
   page.dataset.pane=kind;
   $('wechatArticlesPublished').setAttribute('aria-pressed',String(kind==='published'));
   $('wechatArticlesDrafts').setAttribute('aria-pressed',String(kind==='drafts'));
   loadVisiblePanes();
 }
 function loadVisiblePanes(){
   if(!row)return;
   for(const kind of singleColumn.matches?[page.dataset.pane]:['published','drafts'])
     if(!panes[kind].started)void loadList(kind,0);
 }
 singleColumn.addEventListener('change',loadVisiblePanes);
 function listBack(){
   detailRun++;activeState=null;detail.hidden=true;columns.hidden=false;reader.replaceChildren();status('');
   focusOrigin?.focus({preventScroll:true});
 }
 function show(title,body,url,phone=false,meta={}){
   const article=make('article'),heading=make('h3');heading.textContent=title;
   if(phone)article.setAttribute('data-phone','');
   article.append(heading);
   if(meta.author){const name=make('p');name.textContent=meta.author;name.className='wx-article-author';article.append(name);}
   if(meta.digest){const digest=make('p');digest.textContent=meta.digest;digest.className='wx-article-digest';article.append(digest);}
   const headImage=cover(meta.cover_url||meta.thumb_url,'');
   if(headImage)article.append(headImage);
   article.append(content(body));reader.replaceChildren(article);
   const official=$('wechatArticleOfficial');official.hidden=!url;
   official.onclick=()=>void openLink(url).catch(()=>status('当前宿主无法打开链接'));
 }
 async function openPublished(id,index,managed){
   if(!row||!wechatPublishedArticleId(id))return;
   const cid=row.connection_id,issued=++detailRun;
   const current=()=>issued===detailRun&&row?.connection_id===cid;
   focusOrigin=null;activeState=null;detail.hidden=false;columns.hidden=true;
   reader.replaceChildren();$('wechatArticleOfficial').hidden=true;status('正在读取文章');
   try{
     if(!managed&&index!==null){
       const result=await allContent('own.wechat.content',cid,{action:'read_published',article_id:id,index:index+1});
       if(current()){status('');show(result.article?.title||ui.format('已发表作品'),result.content,wechatPublishedURL(result.article?.url),false,result.article);}
       return;
     }
     if(!managed){listBack();return;}
     const group=await invoke('own.wechat.authorized_drafts',cid,{action:'read_published',article_id:id});
     if(!current())return;
     if(group.state!=='OBSERVED'||!Array.isArray(group.articles))throw Error('unavailable');
     const render=article=>{
       if(!current())return;
       if(article.deleted){reader.replaceChildren();status('微信已删除此篇文章');return;}
       status('');show(article.title,article.content,wechatPublishedURL(article.url),false,article);
     };
     if(index!==null&&group.articles[index])render(group.articles[index]);
     else{
       status('');reader.replaceChildren(...group.articles.map((article,i)=>
         button(article.title||ui.format('第 {0} 篇',[i+1]),()=>render(article))));
     }
   }catch(_){if(current())status('文章未能读取，请返回列表重试。');}
 }
 function renderListItem(pane,{title,url,image,timestamp,position,total,load}){
   const card=button('',async()=>{
      const nav=++detailRun;focusOrigin=card;activeState=null;
      detail.hidden=false;columns.hidden=true;reader.replaceChildren();$('wechatArticleOfficial').hidden=true;
      status('正在读取文章');
      try{await load(()=>nav===detailRun);if(nav===detailRun&&$('wechatArticlesStatus').textContent==='正在读取文章')status('');}
      catch(error){if(nav===detailRun)status('文章未能读取，请返回列表重试。');}
   });
   card.className='wx-article-card';
   bindContext?.(card,card,()=>[
     {label:ui.format('查看文章'),run:card.onclick},
     ...(link(url)?[{label:ui.format('打开微信原文'),run:()=>void openLink(link(url)).catch(()=>status('无法打开微信原文。'))}]:[])
   ]);
   const thumb=cover(image,'');
   const caption=make('span'),heading=make('strong'),meta=make('small');
   heading.textContent=title;caption.append(heading);
   const date=Number.isFinite(timestamp)&&timestamp>0?new Intl.DateTimeFormat(undefined,{dateStyle:'medium'}).format(timestamp*1000):'';
   const sequence=total>1?ui.format('第 {0} 篇 / 共 {1} 篇',[position+1,total]):'';
   if(sequence||date){meta.textContent=[date,sequence].filter(Boolean).join(' · ');caption.append(meta);}
   if(thumb)card.append(thumb);card.append(caption);
   const item=make('li');item.dataset.search=title.toLocaleLowerCase();item.append(card);pane.node.querySelector('ol').append(item);
   filter(pane);
 }
 function filter(pane){
   const query=pane.node.querySelector('[data-search]').value.trim().toLocaleLowerCase();
   const items=[...pane.node.querySelector('ol').children];
   for(const item of items)item.hidden=Boolean(query)&&!item.dataset.search.includes(query);
   const note=pane.node.querySelector('[data-filter]');note.hidden=!query||!items.length||items.some(item=>!item.hidden);
   if(!note.hidden)ui.set(note,'本页没有匹配的文章。');
 }
 async function loadList(kind,offset){
   if(!row)return;
   const pane=panes[kind],ticket=++pane.run,account=row,cid=account.connection_id;
   pane.started=true;
   const following=()=>pane.run===ticket&&row===account;
   const note=text=>ui.set(pane.node.querySelector('[data-state]'),text);
   const next=pane.node.querySelector('[data-next]');next.hidden=true;
   if(kind==='drafts'){newArticle.hidden=true;managedActions=[];}
   pane.node.querySelector('ol').replaceChildren();note('正在读取文章');
   try{
     if(kind==='published'&&officialPublished()){
       const value=await invoke('own.wechat.authorized_drafts',cid,{action:'list_published',offset});
       if(!following())return;
       if(value.state!=='OBSERVED')throw Error('UNAVAILABLE');
       pane.next=value.next_offset;
       for(const group of value.items){
         const load=async valid=>{
           const observed=await invoke('own.wechat.authorized_drafts',cid,{action:'read_published',article_id:group.article_id});
           if(!valid())return null;
           if(observed.state!=='OBSERVED')throw Error('UNAVAILABLE');
           return observed.articles;
         };
         const render=article=>{
           if(article.deleted){status('微信已删除此篇文章');return;}
           show(article.title||ui.format('已发表作品'),article.content,wechatPublishedURL(article.url),false,article);
         };
         const cards=group.articles||[{title:ui.format('查看已发表图文组')}];
         cards.forEach((article,index)=>renderListItem(pane,{
           title:article.title||ui.format('已发表作品'),timestamp:group.update_time,image:article.cover_url,
           position:index,total:cards.length,
           load:async valid=>{
             const observed=await load(valid);if(!observed)return;
             if(group.articles&&observed[index]){render(observed[index]);return;}
             reader.replaceChildren(...observed.map((item,i)=>button(item.title||ui.format('第 {0} 篇',[i+1]),()=>render(item))));
             status('');
           }
         }));
       }
     }else if(kind==='published'){
       if(!direct()){note('本号尚未获得已发表读取权限');return;}
       const value=await invoke('own.wechat.content',cid,{action:'list_published',offset,count:20});
       if(!following())return;
       if(value.error_code!==undefined)throw Error('UNAVAILABLE');
       const items=value.items||[];
       for(const group of items){
         const articles=group.content?.news_item||[];
         articles.forEach((article,i)=>renderListItem(pane,{
           title:article.title||ui.format('已发表作品'),timestamp:group.update_time,image:article.thumb_url,
           position:i,total:articles.length,load:async valid=>{
             const observed=await allContent('own.wechat.content',cid,{action:'read_published',article_id:group.article_id,index:i+1});
             if(valid())show(article.title,observed.content,wechatPublishedURL(article.url),false,observed.article||article);
           },
         }));
       }
       pane.next=items.length&&offset+items.length<value.total_count?offset+items.length:null;
     }else{
       const allowDirect=direct()&&(!offset||pane.source!=='authorized');
       let value=null;
       if(allowDirect){
         try{value=await invoke('own.drafts.inventory',cid,offset?{cursor:offset}:{});}
         catch(error){if(!broker())throw error;}
         if(!following())return;
         if(value&&(!Array.isArray(value.groups)||typeof value.inventory_handle!=='string'))value=null;
       }
       if(value){
         pane.source='direct';
         newArticle.hidden=false;newArticle.dataset.managed='false';
         pane.next=value.cursor??null;
         for(const group of value.groups){
           const selection={inventory_handle:value.inventory_handle,index:group.index,
             expected_projection_sha256:group.projection_sha256,article_count:group.article_count};
           group.titles.forEach((title,index)=>renderListItem(pane,{
             title,image:group.covers?.[index],timestamp:group.update_time,position:index,total:group.article_count,
             load:async valid=>{
               const observed=await allContent('own.drafts.current.read',cid,{selection,article_index:index});
               if(!valid())return;
               const article=observed.articles?.[index]||{title};
               const id=identity+':'+selection.expected_projection_sha256+':'+index;
               const state=drafts.get(id)||{cid,id,selection,index,article,body:observed.content,changes:{},coverFile:null};
               drafts.set(id,state);activeState=state;edit(state);
             },
           }));
         }
       }else if(broker()){
         const authorized=await invoke('own.wechat.authorized_drafts',cid,
            {action:'list',offset:allowDirect?0:offset});
         if(!following())return;
         if(authorized.state!=='OBSERVED')throw Error(authorized.state||'UNAVAILABLE');
         newArticle.dataset.managed='true';
         newArticle.hidden=!pendingManaged(managedNew());
         const access=managedAvailability(cid,account.component_grant?.generation,following).then(()=>{
           if(following())newArticle.hidden=!(managed('create')&&managed('cover'))&&!pendingManaged(managedNew());
         });
         pane.source='authorized';
         pane.next=authorized.next_offset;
         for(const entry of authorized.items)entry.titles.forEach((title,i)=>renderListItem(pane,{
           title,image:entry.covers?.[i],timestamp:entry.update_time,position:i,total:entry.article_count,
           load:async valid=>{
             const observed=await invoke('own.wechat.authorized_drafts',cid,{action:'read',draft_ref:entry.draft_ref});
             if(!valid())return;
             if(observed.state!=='OBSERVED'||!observed.articles[i])throw Error(observed.state||'UNAVAILABLE');
             const article=observed.articles[i];
             const id=identity+':'+entry.draft_ref+':'+i;
             const pending=pendingManaged(id),owned=knownManaged(entry.draft_ref);
             if(owned&&!pending){await access;if(!valid())return;}
             if((managed('update')&&owned||pending)&&observed.document_version&&
                 (!article.article_type||article.article_type==='news')){
               const state=drafts.get(id)||{cid,id,index:i,managed:true,draftRef:entry.draft_ref,
                   changes:{},coverFile:null};
               Object.assign(state,{article,body:article.content||'',version:observed.document_version,projection:observed.expected_projection_sha256,
                 articleCount:observed.article_count,groupTitles:observed.articles.map(item=>item.title),conflict:false});
               try{state.pending??=managedReceipt(state);}catch(_){}
               drafts.set(id,state);activeState=state;edit(state);return;
             }
             show(title,observed.articles[i].content||'',null);
             status('此草稿可在这里查看。请到微信公众平台编辑原稿。');
             reader.append(button('打开微信公众平台',()=>void openLink('https://mp.weixin.qq.com/')));
           },
         }));
       }else if(direct())throw Error('UNAVAILABLE');
       else{note('当前公众号的草稿读取未获授权');return;}
     }
     next.hidden=pane.next==null;
     note(pane.node.querySelector('ol').childElementCount?'':kind==='drafts'?'本号草稿箱为空':'本号暂无已发表文章');
   }catch(_){if(following())note('文章未能读取，请重试');}
 }
 function edit(state){
   const {article}=state;
   if(!state.isNew&&((article.article_type&&article.article_type!=='news')||(!state.managed&&!article.thumb_media_id))){
     show(article.title,state.body,null);
     status('此草稿包含需由微信处理的内容。');
     reader.append(button('打开微信公众平台',()=>void openLink('https://mp.weixin.qq.com/')));
     return;
   }
   const editor=make('form'),body=make('div'),fields=make('div'),actions=make('div');
   editor.id='wechatArticleEditor';editor.onsubmit=event=>event.preventDefault();
   body.className='wx-article-body';fields.className='wx-article-fields';actions.className='actions';
   function field(name,title,limit,multi=false){
     const label=make('label'),input=make(multi?'textarea':'input');if(!multi)input.type='text';
     input.maxLength=limit;input.value=state.changes[name]??article[name]??'';
     label.append(ui.label(title),input);fields.append(label);
     input.oninput=()=>{if(input.value===(article[name]??''))delete state.changes[name];else state.changes[name]=input.value;};
   }
   field('title','文章标题',64);field('author','作者署名',16);field('digest','文章摘要',120,true);
   const image=cover(article.thumb_url,'');if(image)fields.append(image);
   const chooser=make('label'),file=make('input');file.type='file';file.accept='image/jpeg,image/png';
   chooser.append(ui.label(state.isNew?'选择封面':state.coverFile?'已选择替换封面':'更换封面'),file);
   if(!state.managed||state.isNew)fields.append(chooser);
   file.onchange=()=>{state.coverFile=file.files[0]||null;};
   const rich=make('div'),toolbar=make('div');toolbar.className='wx-article-format';
   body.append(ui.label('正文'),toolbar,rich);
   const raw=state.changes.content??state.body, pieces=[];let pos=0;
   const gather=()=>pieces.map(piece=>piece.element?piece.open+piece.element.innerHTML+piece.close:piece.raw).join('');
   for(const match of raw.matchAll(/(<(?:p|h[2-6]|blockquote)\b[^>]*>)([\s\S]*?)(<\/(?:p|h[2-6]|blockquote)\s*>)/gi)){
     if(/<(?!\/?(?:strong|b|em|i|u|s|br)\b)[^>]*>/i.test(match[2])||/<[^>]+\s+[^>]+>/i.test(match[2]))continue;
     const before=raw.slice(pos,match.index);
     if(before.trim()){pieces.push({raw:before});rich.append(content(before));}
     else if(before)pieces.push({raw:before});
     const editable=make('div');editable.contentEditable='true';editable.setAttribute('role','textbox');editable.setAttribute('aria-label',ui.format('正文段落'));
     editable.append(content(match[2]));
     editable.addEventListener('paste',event=>{event.preventDefault();document.execCommand('insertText',false,event.clipboardData.getData('text/plain'));});
     editable.oninput=()=>{state.changes.content=gather();};
     pieces.push({open:match[1],element:editable,close:match[3]});rich.append(editable);pos=match.index+match[0].length;
   }
   const rest=raw.slice(pos);pieces.push({raw:rest});rich.append(content(rest));
   if(rich.querySelector('[contenteditable]')){
     for(const [label,command] of [['加粗','bold'],['斜体','italic']]){
       const control=button(label,()=>{document.execCommand(command);state.changes.content=gather();});
       control.onmousedown=event=>event.preventDefault();toolbar.append(control);
     }
   }else body.append(ui.label('特殊正文排版保留原样，可在微信公众平台继续编辑。'));
   if(state.isNew&&state.managed&&!state.pending){
     let image;
     try{image=JSON.parse(localStorage.getItem('jiusera-wechat-inline-v1:'+state.cid+':'+row.component_grant.generation)||'null');}catch(_){}
     if(image&&/^[0-9a-f]{48}$/.test(image.ref)&&previewImage(image.url)){
       const insert=button(document.documentElement.lang==='en'?'Insert last verified inline image':'插入最近已验证正文图',()=>{
         const node=make('img');node.setAttribute('src',image.url);node.alt='';
         pieces.push({raw:node.outerHTML});rich.append(content(node.outerHTML));
         state.changes.content=gather();state.inlineRef=image.ref;insert.disabled=true;
       });
       insert.disabled=Boolean(state.inlineRef);
       toolbar.append(insert);
     }
   }
   const saveButton=button(state.pending?'查原保存结果':'保存到微信草稿',()=>void save(state,saveButton));
   if(state.finished)saveButton.disabled=true;
   if(state.managed&&!state.isNew)managedPublication(state,actions);
   actions.append(button('本机手机预览',()=>{
      show(state.changes.title??article.title,state.changes.content??state.body,null,true);
      reader.prepend(button('返回草稿编辑',()=>edit(state)));
   }),saveButton);
   fields.append(actions);editor.append(body,fields);reader.replaceChildren(editor);
 }
 function managedPublication(state,actions){
   const slot='jiusera-wechat-publish-v1:'+identity+':'+state.draftRef;
   let original;
   try{original=localStorage.getItem(slot);}catch(_){return;}
   let busy=false;
   const current=()=>activeState===state&&!detail.hidden;
   async function check(request_key){
     if(busy||!current())return;
     busy=true;status('正在查询原任务…');
     try{
       const result=await invoke(managedTool,state.cid,{action:'publication_status',request_key});
       if(current())publicationResult(result,request_key);
     }catch(_){if(current())status('原任务暂时无法读取，请保留原回执。');}
     finally{busy=false;}
   }
   function publicationResult(result,request_key){
     if(result.state==='BROADCAST_SENT'&&result.mode==='notify')OAWechatOperators.rememberBroadcast(row,result.attempt_id,state.groupTitles);
     const labels={PUBLISHED:'普通发表成功，已读回微信文章链接。',
       PUBLISHED_URLS_INCOMPLETE:'微信确认发表，逐篇链接待查。',
       BROADCAST_SENT:'微信已确认原群发成功。',BROADCAST_FAILED:'微信报告原群发失败。',
       NOT_SENT:'微信明确拒绝本次操作。',PLATFORM_REJECTED:'微信拒绝本次操作。',
       AWAITING_ADMIN:'等待公众号管理员确认。',PROCESSING:'微信正在处理原任务。'};
     status(labels[result.state]||'原任务结果待确认，请查原任务。');
     recovery.show(result,{isCurrent:current,original:()=>void check(request_key),account:accountStatus});
     actions.querySelector('[data-oa-publication-links]')?.remove();
     const links=make('div');links.dataset.oaPublicationLinks='';
     for(const [index,url] of (result.article_urls||[]).entries()){
       const official=wechatPublishedURL(url);
       if(official)links.append(button(ui.format('微信原文 {0}',[index+1]),()=>void openLink(official)));
     }
     if(links.childElementCount)actions.append(links);
   }
   if(original&&/^[a-zA-Z0-9_-]{8,120}$/.test(original)){
     actions.append(button('检查原发表或群发',()=>void check(original)));return;
   }
   if(!state.projection||!Number.isInteger(state.articleCount))return;
   const launch=(action,label)=>button(label,()=>{
     if(!current()||state.pending||Object.keys(state.changes).length||state.coverFile){
       status('请先保存本号草稿并重新打开。');return;
     }
     const dialog=make('dialog'),paragraph=make('p');
     const broadcast=action==='publish_broadcast';
     ui.set(paragraph,broadcast?'向本号全体粉丝群发当前 {0} 篇。':'普通发表本号当前 {0} 篇。',state.articleCount);
     const send=button(broadcast?'确认群发':'确认普通发表',async()=>{
       if(busy||!current()||dialog.open===false)return;
       busy=true;send.disabled=true;
       let query;
       try{
         if(localStorage.getItem(slot)){dialog.close();status('已有原任务，请重新打开本稿查询。');return;}
         const request_key=makeKey();
         localStorage.setItem(slot,request_key);
         dialog.close();actions.querySelectorAll('[data-oa-publication-launch]').forEach(item=>item.remove());
         query=button('检查原发表或群发',()=>void check(request_key));query.disabled=true;actions.append(query);
         const result=await invoke(managedTool,state.cid,{action,confirm:true,request_key,
           draft_ref:state.draftRef,expected_projection_sha256:state.projection,article_count:state.articleCount,
           ...(broadcast?{audience:'ALL_FOLLOWERS'}:{})});
         if(current())publicationResult(result,request_key);
       }catch(_){if(current())status('原任务结果待确认，请查原任务。');}
       finally{busy=false;if(query)query.disabled=false;}
     });
     dialog.append(paragraph,button('取消',()=>dialog.close()),send);
     dialog.addEventListener('close',()=>dialog.remove(),{once:true});reader.append(dialog);dialog.showModal();
   });
   for(const [action,label] of [['publish_ordinary','普通发表'],['publish_broadcast','群发给粉丝']]){
     if(!managed(action))continue;
     const control=launch(action,label);control.dataset.oaPublicationLaunch='';actions.append(control);
   }
 }
 async function save(state,control){
   if(state.busy||activeState!==state)return;
   const account=row?.connection_id;
   const still=()=>activeState===state&&row?.connection_id===account;
   state.busy=true;control.disabled=true;
   recovery.clear();
   const recover=event=>{
     if(!still())return;
     recovery.show(event,{isCurrent:still,original:state.pending?()=>void save(state,control):null,
       reload:()=>{listBack();void loadList('drafts',0);},account:accountStatus});
   };
   try{
     let result;
     if(state.managed){
       result=await saveManaged(state,still);
       if(!result||!still())return;
       if(['CREATED','SAVED','UNCHANGED'].includes(result.state)){
         if(!result.draft_ref){status('原保存结果尚未确认，可查询原结果。');recover('UNKNOWN');return;}
         const reopened=await invoke('own.wechat.authorized_drafts',state.cid,{action:'read',draft_ref:result.draft_ref});
         if(!still())return;
         if(reopened.state==='OBSERVED'&&reopened.document_version===result.document_version){
           managedReceipt(state,null);
           if(state.isNew){
             localStorage.setItem(knownKey(result.draft_ref),'yes');
             localStorage.removeItem('jiusera-wechat-managed-cover:'+state.id);
           }
           drafts.delete(state.id);listBack();
           ui.set(panes.drafts.node.querySelector('[data-state]'),'草稿已保存并从微信读回');
           void loadList('drafts',0);return;
         }
         status('保存回执已取得，原稿读回尚未匹配。');recover('UNKNOWN');return;
       }
       if(['DRAFT_VERSION_CONFLICT','DRAFT_FIELDS_UNSAFE_TO_REWRITE','NOT_SENT'].includes(result.state)){
         managedReceipt(state,null);state.pending=null;
         state.conflict=result.state==='DRAFT_VERSION_CONFLICT';
         status(state.conflict?'微信草稿已改变。原填写已保留，请重新打开草稿核对。':
           result.state==='DRAFT_FIELDS_UNSAFE_TO_REWRITE'?'当前内容需要在微信公众平台编辑，原填写已保留。':'微信拒绝保存草稿（{0}）',result.error_code??'');
         recover(result);return;
       }
       status('原保存结果尚未确认，可查询原结果。');recover(result.state==='DRAFT_READBACK_DIFFERENT'?'UNKNOWN':result);return;
     }else if(state.pending){
       const original=await invoke('own.wechat.content',state.cid,{action:'status_by_key',request_key:state.pending});
       if(!still())return;
       result=['UNKNOWN','SAVED','READBACK_MISMATCH'].includes(original.state)?
         await invoke('own.wechat.content',state.cid,{action:'readback',operation_handle:original.operation_handle}):original;
     }else{
       const changes={...state.changes};
       if(state.isNew){
         let original;
         try{original=createReceipt(state);}catch(_){status('无法保存草稿回执，请重新打开工作台。');return;}
         if(original){state.pending=original;status('原保存结果尚未确认，可查询原结果。');return;}
         const template=make('template');template.innerHTML=changes.content||'';
         if(!changes.title?.trim()||!template.content.textContent.trim()||!state.coverFile){
           status('请为新草稿填写标题、正文并选择封面。');return;
         }
         changes.title=changes.title.trim();
       }
       if(state.coverFile){
         const file=state.coverFile;
         if(!['image/jpeg','image/png'].includes(file.type)||file.size>700*1024){status('请选 700 KB 以内的 JPG 或 PNG 封面');return;}
         let binary='';for(const byte of new Uint8Array(await file.arrayBuffer()))binary+=String.fromCharCode(byte);
         state.coverKey??=makeKey();
         const cover=await invoke('own.wechat.content',state.cid,{action:'upload_image',request_key:state.coverKey,
           source:{mime_type:file.type,base64:btoa(binary)}});
         if(!still())return;
         if(!['MEDIA_READY','UPLOADED'].includes(cover.state)){status('封面上传尚未确认，草稿未提交');return;}
         changes.cover_handle=cover.operation_handle;
       }
       if(!Object.keys(changes).length){status('草稿没有改动');return;}
       const request_key=makeKey();
       if(state.isNew){
         try{createReceipt(state,request_key);}catch(_){status('无法保存草稿回执，请重新打开工作台。');return;}
       }
       state.pending=request_key;
       result=await invoke('own.wechat.content',state.cid,state.isNew?
         {action:'create_news',request_key,article:changes}:
         {action:'update_news',request_key,selection:state.selection,index:state.index,changes});
     }
     if(['VERIFIED','UNCHANGED'].includes(result.state)){
       clearCreateReceipt(state);
       drafts.delete(state.id);
       if(still()){
         listBack();ui.set(panes.drafts.node.querySelector('[data-state]'),'草稿已保存并从微信读回');
         void loadList('drafts',0);
       }
     }else if(['SOURCE_CHANGED','REJECTED'].includes(result.state)){
       clearCreateReceipt(state);
       state.pending=null;
       if(still())status(result.state==='SOURCE_CHANGED'?'微信草稿已改变。原填写已保留，请重新打开草稿核对。':'微信拒绝保存草稿（{0}）',result.error_code);
       recover(result);
     }else if(still()){status('原保存结果尚未确认，可查询原结果。');recover(result);}
   }catch(error){
     if(['WECHAT_DRAFT_EDIT_OPEN_OFFICIAL','WECHAT_DRAFT_EDIT_PRESERVE_BLOCKS','WECHAT_DRAFT_COVER_NOT_AVAILABLE','INVALID_TOOL_ARGUMENTS'].includes(error.message)){
       clearCreateReceipt(state);
       state.pending=null;
       if(still())status('当前内容需要在微信公众平台编辑，原填写已保留。');
     }else if(still()){status('原保存结果尚未确认，可查询原结果。');recover(error.message);}
   }finally{
     state.busy=false;
     if(still()){control.disabled=state.finished===true;ui.set(control,state.finished?'已保存':state.pending?'查原保存结果':'保存到微信草稿');}
   }
 }
 function managedReceipt(state,key){
   const scoped='jiusera-wechat-managed-draft:'+state.id;
   if(key===undefined){const saved=localStorage.getItem(scoped);return /^article-[a-f0-9]{32}$/.test(saved||'')?saved:null;}
   if(key)localStorage.setItem(scoped,key);
   else if(localStorage.getItem(scoped)===state.pending)localStorage.removeItem(scoped);
 }
 async function saveManaged(state,still){
   if(state.conflict){status('先重开原稿并核对改动。');return null;}
   state.pending??=managedReceipt(state);
   if(state.pending)return invoke(managedTool,state.cid,{action:state.isNew?'create_status':'update_status',
       request_key:state.pending,...(state.isNew?{}:{draft_ref:state.draftRef})});
   if(!managed(state.isNew?'create':'update')){status('当前扫码账号的草稿写入尚不可用。');return null;}
   const changes={...state.changes};
   if(!Object.keys(changes).length){status('草稿没有改动');return null;}
   if(state.isNew){
     const template=make('template');template.innerHTML=changes.content||'';
     const file=state.coverFile;
     if(!changes.title?.trim()||!template.content.textContent.trim()||!file){
       status('请为新草稿填写标题、正文并选择封面。');return null;
     }
     if(!['image/jpeg','image/png'].includes(file.type)||file.size>700*1024){status('请选 700 KB 以内的 JPG 或 PNG 封面');return null;}
     const bytes=new Uint8Array(await file.arrayBuffer());
     const checksum=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');
     if(!still())return null;
     const slot='jiusera-wechat-managed-cover:'+state.id;
     const retained=localStorage.getItem(slot)?.split(':');
     let cover;
     if(retained){
       cover=await invoke(managedTool,state.cid,{action:'media_status',request_key:retained[0]});
       if(!still())return null;
       if(retained[1]!==checksum&&!['NOT_SENT','VERIFIED'].includes(cover.state)){
         status('原封面上传尚未确认，请重新选择同一张封面。');return null;
       }
     }
     if(!retained||retained[1]!==checksum){
       const coverKey=makeKey();
       localStorage.setItem(slot,coverKey+':'+checksum);
       let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
       cover=await invoke(managedTool,state.cid,{action:'upload',confirm:true,kind:'cover',request_key:coverKey,
           source:{mime_type:file.type,base64:btoa(binary)}});
     }
     if(!still())return null;
     if(cover.state==='NOT_SENT')localStorage.removeItem(slot);
     if(cover.state!=='VERIFIED'||!cover.media_ref){status('封面上传尚未确认，草稿未提交');return null;}
     changes.title=changes.title.trim();changes.cover_ref=cover.media_ref;
     if(state.inlineRef)changes.inline_refs=[state.inlineRef];
   }
   const request_key=makeKey();managedReceipt(state,request_key);state.pending=request_key;
   return invoke(managedTool,state.cid,state.isNew?{action:'create',confirm:true,request_key,articles:[changes]}:
       {action:'update',confirm:true,request_key,draft_ref:state.draftRef,expected_version:state.version,index:state.index,changes});
 }
 newArticle.onclick=openNewArticle;
 $('wechatArticlesDrafts').onclick=()=>togglePane('drafts');
 $('wechatArticlesPublished').onclick=()=>togglePane('published');
 $('wechatArticlesBack').onclick=back;$('wechatArticlesListBack').onclick=listBack;
 for(const [kind,pane] of Object.entries(panes)){
   pane.node.querySelector('[data-next]').onclick=()=>void loadList(kind,pane.next);
   pane.node.querySelector('[data-search]').oninput=()=>filter(pane);
 }
 return {openPublished,showDrafts:()=>togglePane('drafts'),target(value){
   const key=value?value.connection_id+':'+value.binding_revision:'';
   const grant=value?.component_grant;
   const scope=key&&JSON.stringify([value.binding_provider,grant?.generation,grant?.state,grant?.permissions]);
   if(key===identity&&scope===grantKey)return;
   row=value;identity=key;grantKey=scope;managedActions=[];newArticle.hidden=true;focusOrigin=null;recovery.clear();listBack();
   for(const pane of Object.values(panes)){
     pane.run++;pane.started=false;pane.next=null;pane.source='';pane.node.querySelector('ol').replaceChildren();
     pane.node.querySelector('[data-next]').hidden=true;ui.set(pane.node.querySelector('[data-state]'),'');
     pane.node.querySelector('[data-search]').value='';filter(pane);
   }
   loadVisiblePanes();
 }};
}
'''
