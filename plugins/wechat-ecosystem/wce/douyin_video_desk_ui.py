"""Douyin platform, account and local video review views."""


def platform_art_script():
    """Show packaged device previews and Jiusera artwork before any account RPC."""
    import json

    from .model_overview_ui import image_source

    files = {
        'open': 'studio-showcase/iphone-duo-open.png',
        'folded': 'studio-showcase/iphone-duo-folded.png',
        'horizontal': 'studio-showcase/thumb-video.jpg',
        'vertical': 'studio-showcase/dy-vertical-poster.jpg',
        'canvas': 'models/promo/motion-still.webp',
        'music': 'studio/home-output-master-hero.webp',
    }
    return 'const dyPlatformArt=' + json.dumps({
        key: image_source(path) for key, path in files.items()
    }, separators=(',', ':')) + ';'


STYLE = """
.dy-videos{display:grid;gap:clamp(14px,2.2vw,27px);min-width:0;align-content:start}
.dy-videos[hidden],.dy-videos [hidden]{display:none!important}
.dy-videos h2,.dy-videos h3,.dy-videos p{margin:0}
.dy-head,.dy-controls,.dy-section-title{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.dy-head,.dy-section-title{justify-content:space-between}
.dy-head .dy-controls,.dy-section-title .dy-controls{justify-content:flex-end}
.dy-section-title h3{font-size:17px}
.dy-videos .dy-title{font-size:clamp(23px,2.8vw,33px);line-height:1.15;letter-spacing:-.035em}
.dy-videos .dy-caption{color:var(--wb-muted);line-height:1.45}
.dy-action{background:var(--wb-surface,transparent);color:inherit;border:0;box-shadow:var(--wb-raised,0 1px 5px #0002);
 border-radius:999px;padding:9px 13px;min-height:40px;font:inherit;cursor:pointer}
.dy-action:active{box-shadow:inset 0 2px 6px #0004}
.dy-action:focus-visible,.dy-card:focus-visible,.dy-feature:focus-visible{outline:2px solid #3db9c6;outline-offset:2px}
.dy-action:disabled{cursor:default;opacity:.6}
.dy-videos button.dy-feature{position:relative;display:grid!important;align-items:end;width:100%;aspect-ratio:2.4;border:0;border-radius:22px;
 height:auto;overflow:hidden;text-align:left!important;justify-items:start;justify-content:stretch;align-content:end;padding:0;color:white;background:#161b1e;cursor:pointer}
.dy-feature img,.dy-feature::after{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.dy-feature img{object-position:50% 60%}
.dy-feature::after{content:"";background:linear-gradient(90deg,#0c1319ec,#0c13199e 30%,transparent 77%);pointer-events:none}
.dy-feature-copy{position:relative;z-index:1;padding:clamp(17px,3vw,46px);display:grid;gap:10px;align-content:end}
.dy-feature-copy strong{font-size:clamp(24px,3.6vw,50px);line-height:1.04;letter-spacing:-.045em}
.dy-feature-copy span{width:fit-content}
.dy-feature-play{display:flex;align-items:center;gap:7px;padding:7px 11px;color:#fff;background:#1119;border-radius:99px;font-size:12px}
.dy-feature-play::before{content:'▶';color:#91e8e3}
.dy-account-profile{display:flex;align-items:center;gap:12px;min-width:0}
.dy-account-profile .avatar{width:49px;height:49px;flex:none}
.dy-account-profile strong{font-size:clamp(18px,2.5vw,29px);overflow-wrap:anywhere;line-height:1.15}
.dy-kpi{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.dy-metric{display:grid;gap:6px;padding:clamp(12px,2vw,24px);background:var(--wb-surface,transparent);
 border-radius:16px;box-shadow:var(--wb-raised,0 1px 5px #0002);min-width:0}
.dy-number{font-size:clamp(29px,4.4vw,59px);font-weight:730;font-variant-numeric:tabular-nums;line-height:1.02;letter-spacing:-.05em}
.dy-number:not(.is-count){font-size:clamp(19px,2.7vw,29px);letter-spacing:-.02em}
.dy-reading-time{font-size:12px;color:var(--wb-muted)}
.dy-works{display:grid;gap:10px}
.dy-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:13px}
.dy-videos button.dy-card{display:grid!important;grid-template-columns:minmax(0,1fr);justify-content:stretch;text-align:left!important;gap:6px;min-width:0;padding:0 0 10px!important;border:0;border-radius:13px;overflow:hidden;
 background:var(--wb-surface,transparent);color:inherit;box-shadow:var(--wb-raised,0 1px 5px #0002);text-align:left;cursor:pointer}
.dy-card-cover{aspect-ratio:16/9;display:grid;place-items:center;background:#25434a;color:#e8eeef}
.dy-card-cover img{display:block;width:100%;height:100%;object-fit:cover;min-height:0}
.dy-card strong,.dy-card small{margin-inline:9px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:calc(100% - 18px)}
.dy-card small{color:var(--wb-muted)}
.dy-review-layout{display:grid;grid-template-columns:minmax(0,3fr) minmax(230px,2fr);align-items:start;gap:14px}
.dy-player{aspect-ratio:16/9;width:100%;background:#151a20;border-radius:14px;object-fit:contain}
.dy-forms{display:grid;gap:12px;min-width:0}
.dy-forms label{min-width:0;display:grid;gap:5px}
.dy-forms :is(input,textarea,select){width:100%;min-width:0;box-sizing:border-box;background:var(--wb-surface);color:inherit;
 border:1px solid #8885;border-radius:8px;padding:8px;font:inherit}
.dy-forms textarea{resize:vertical;min-height:80px}
.dy-file-input{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}
.dy-chooser{display:grid;gap:8px;max-height:50vh;overflow:auto}
@media(max-width:1020px){.dy-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:650px){.dy-review-layout{grid-template-columns:1fr}
 .dy-videos button.dy-feature{aspect-ratio:1.4}.dy-feature::after{background:linear-gradient(0deg,#0c1319f0,transparent 77%)}
 .dy-feature img{object-position:58% 50%}.dy-head .dy-controls{justify-content:flex-start}
 .dy-kpi,.dy-grid{gap:8px}.dy-card strong{font-size:13px}}

.dy-showcase{container-type:inline-size;display:grid;gap:clamp(17px,2vw,29px);min-width:0;padding-block-end:22px;
 --phone-gap:clamp(12px,2vw,28px);--combined-width:2.111205}
.dy-phone-pair{
 --phone-height:min(calc((100cqw - var(--phone-gap))/var(--combined-width)),calc(100dvh - 176px));
 display:grid;grid-template-columns:minmax(0,164.6fr) minmax(0,84.1fr);gap:var(--phone-gap);align-items:start;
 width:calc(var(--phone-height)*var(--combined-width) + var(--phone-gap));margin:auto}
.dy-phone-column{display:grid;gap:12px;min-width:0}
.dy-phone-right{grid-column:2;grid-row:1}
.dy-phone-left{grid-column:1;grid-row:1}
.dy-physical-phone{position:relative;isolation:isolate;min-width:0;aspect-ratio:164.6/117.8}
.dy-phone-right .dy-physical-phone{aspect-ratio:84.1/117.8}
.dy-frame-art{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:2;object-fit:contain;
 filter:drop-shadow(0 7px 10px #08090c60)}
.dy-phone-screen{position:absolute;inset:0;overflow:hidden;background:#09090a}
.dy-physical-phone:not(.dy-photo-frame){border-radius:7% / 10%;overflow:hidden}
.dy-phone-right .dy-physical-phone:not(.dy-photo-frame){border-radius:10% / 7%}
.dy-phone-screen video{position:absolute;inset:0;height:100%;width:100%;min-width:0;min-height:0;display:block;object-fit:contain;background:#09090a}
.dy-phone-message{position:absolute;inset:auto 12px 16%;display:grid;justify-items:center;pointer-events:none}
.dy-phone-message span{padding:4px 9px;background:#111d;color:#fff;text-align:center;border-radius:9px;font-size:12px}
.dy-photo-frame .dy-phone-screen{inset:2.9% 2.1% 2.9% 2%;border-radius:7% / 10%}
.dy-phone-right .dy-photo-frame .dy-phone-screen{inset:2.9% 4.1% 3.35% 4.9%;border-radius:1% 13% 13% 1% / 1% 9% 9% 1%}
.dy-phone-caption{display:flex;gap:8px;align-items:baseline;justify-content:space-between;line-height:1.35}
.dy-phone-caption strong{font-size:clamp(14px,1.9vw,20px)}
.dy-phone-caption span{font-size:12px;color:var(--wb-muted)}
.dy-phone-caption .dy-action{min-height:35px;padding:5px 10px;white-space:nowrap}
.dy-service-ads{display:grid;gap:11px;min-width:0}
.dy-service-ads h3{margin:0;font-size:15px;line-height:1.2}
.dy-service-ad-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:11px}
.dy-videos button.dy-service-ad{display:grid!important;grid-template-columns:clamp(65px,8vw,110px) minmax(0,1fr);align-items:center;justify-content:stretch;gap:13px;min-width:0;padding:9px!important;border:0;border-radius:15px;overflow:hidden;background:var(--wb-surface,transparent);color:inherit;box-shadow:var(--wb-raised,0 1px 5px #0002);font:inherit;text-align:left!important;cursor:pointer}
.dy-service-ad:active{box-shadow:inset 0 2px 6px #0004}
.dy-service-ad:focus-visible{outline:2px solid #3db9c6;outline-offset:2px}
.dy-service-art{display:block;aspect-ratio:1.7;background:var(--wb-surface);border-radius:9px;overflow:hidden}
.dy-service-art img{display:block;width:100%;height:100%;object-fit:cover}
.dy-service-art.is-library{background:var(--jiu-asset-offline-art) center/contain no-repeat,var(--wb-surface)}
.dy-service-ad-copy{display:grid;gap:3px;min-width:0}
.dy-service-ad strong{font-size:14px;line-height:1.2;overflow-wrap:anywhere}
.dy-service-ad small{color:var(--wb-muted);line-height:1.35;overflow-wrap:anywhere}
@media(min-height:520px){
 #wbDouyin:has(.dy-showcase){container-type:size}
 .dy-showcase{box-sizing:border-box;block-size:100cqh;grid-template-rows:minmax(0,1fr) auto;padding-block-end:12px}
 .dy-phones{container-type:size;min-height:0}
 .dy-phone-pair{
  /* The row already excludes the actual ad block and the workbench dock inset. */
  --caption-space:clamp(50px,calc(190px - 11vw),86px);
  --phone-height:min(calc((100cqw - var(--phone-gap))/var(--combined-width)),max(0px,calc(100cqh - var(--caption-space))))
 }
}
@container (max-width:720px){
 .dy-phone-caption{align-items:start;gap:6px}
 .dy-phone-caption strong{display:block}
 .dy-videos button.dy-service-ad{grid-template-columns:minmax(0,1fr);gap:6px;align-content:start}
 .dy-service-art{width:min(94px,100%)}
}
"""
SCRIPT = r"""
function OADouyinVideoDesk({ui,action,showcase,avatar,accountLabel,settings,openLink,openCanvas,openLunify,openAssets}){
 const root=document.createElement('section');root.className='dy-videos';root.setAttribute('aria-label','抖音作品');
 let account=null,generation=0,previewUrl='',remoteFailed=false;
 let list=null,busy=false;
 const showcaseUrls=[];
 const text=(tag,value,cls)=>{const n=document.createElement(tag);if(value)n.textContent=value;if(cls)n.className=cls;return n;};
 const make=(name,handler)=>{const n=text('button',name,'dy-action');n.type='button';n.onclick=handler;return n;};
 const tools=()=>text('div',null,'dy-controls');
 const headline=(title,actions)=>{
   const n=text('header',null,'dy-head');n.append(text('h2',title,'dy-title'));
   if(actions)n.append(actions);return n;
 };
 function clear(){
   generation++;
   for(const url of showcaseUrls.splice(0))URL.revokeObjectURL(url);
   if(previewUrl){URL.revokeObjectURL(previewUrl);previewUrl='';}
   root.replaceChildren();
 }
 const accountKey=()=>account?.connection_id||'';
 const read=(operation,args={})=>{
   const stamp=generation;
   const independent=['LIST','WORKS','WORK_METRICS','WORK_COMMENTS','WORK_REPLIES'].includes(operation);
   return action(operation,{connection_id:accountKey(),...args},independent?()=>stamp===generation:undefined);
 };
 const date=value=>Number.isSafeInteger(value)&&value>0?new Intl.DateTimeFormat('zh-CN',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Shanghai'}).format(value*1000):'';
 const dateRange=sample=>sample?.period_start&&sample?.period_end?sample.period_start+' 至 '+sample.period_end:'近30天';
 const localeNumber=value=>new Intl.NumberFormat('zh-CN').format(value);

 async function demoMedia(media_id,type,stamp){
   const chunks=[];let offset=0,total=1,digest='';
   while(offset<total){
     const item=await showcase(media_id,offset);
     if(stamp!==generation)return '';
     if(item.offset!==offset||item.next<=offset||item.mime!==type||item.media_id!==media_id||
        (digest&&item.sha256!==digest))throw Error('INVALID_SHOWCASE');
     total=item.total;digest=item.sha256;offset=item.next;
     chunks.push(Uint8Array.from(atob(item.data),c=>c.charCodeAt(0)));
   }
   const blob=new Blob(chunks,{type});
   const value=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())),
     c=>c.toString(16).padStart(2,'0')).join('');
   if(blob.size!==total||value!==digest)throw Error('INVALID_SHOWCASE');
   if(stamp!==generation)return '';
   const url=URL.createObjectURL(blob);
   showcaseUrls.push(url);
   return url;
 }
 function makePhone({title,orientation,video,poster,photo},stamp){
   const section=text('section',null,'dy-phone-column dy-phone-'+(orientation==='横屏'?'left':'right'));
   const frame=text('div',null,'dy-physical-phone dy-photo-frame'),opening=text('div',null,'dy-phone-screen'),screen=text('video');
   const matte=text('img',null,'dy-frame-art');matte.src=dyPlatformArt[photo];matte.alt='';
   screen.controls=true;screen.playsInline=true;screen.preload='metadata';screen.poster=dyPlatformArt[poster];
   screen.setAttribute('aria-label',title);
   const caption=text('p',null,'dy-phone-caption');
   const details=text('div');details.append(text('strong',title),text('span',' · Jiusera '+orientation+'示范'));
   const message=text('p',null,'dy-phone-message'),messageText=text('span','正在读取示范视频…');
   message.append(messageText);
   message.setAttribute('role','status');
   const play=make('播放',()=>{if(screen.paused)void screen.play().catch(()=>{});else screen.pause();});
   play.setAttribute('aria-label','播放 '+title);play.disabled=true;
   screen.addEventListener('loadedmetadata',()=>{play.disabled=false;message.hidden=true;});
   const unavailable=()=>{play.disabled=true;message.hidden=false;
     messageText.textContent='示范视频暂不可播放';};
   screen.addEventListener('error',unavailable);
   const feedback=()=>{play.textContent=screen.paused?'播放':'暂停';
     play.setAttribute('aria-label',play.textContent+' '+title);};
   for(const event of ['play','pause','ended'])screen.addEventListener(event,feedback);
   caption.append(details,play);
   opening.append(screen,message);frame.append(opening,matte);section.append(frame,caption);
   void demoMedia(video,'video/mp4',stamp).then(url=>{if(url)screen.src=url;})
     .catch(()=>{if(stamp===generation)unavailable();});
   return section;
 }
 function platform(){
   clear();
   const stamp=generation,platform=text('div',null,'dy-showcase'),phones=text('div',null,'dy-phones');
   const pair=text('div',null,'dy-phone-pair');
   const left=makePhone({title:'龟爷爷夜间电台',orientation:'横屏',photo:'open',video:'clip-v1',poster:'horizontal'},stamp);
   const right=makePhone({title:'把复杂信息讲清楚',orientation:'竖屏',photo:'folded',video:'dy-vertical',poster:'vertical'},stamp);
   const ads=text('section',null,'dy-service-ads');ads.append(text('h3','Jiusera 服务'));
   const items=text('div',null,'dy-service-ad-grid');
   const adMedia=[
     ['canvas','画布成片','分镜、制作与登记成片',openCanvas],
     ['music','L-unify 音乐','制作歌曲与视频配乐',openLunify],
     ['library','创作资产','查看人物、图片与视频',openAssets],
   ];
   for(const [media,title,detail,run] of adMedia){
     const button=make('',run);button.className='dy-service-ad';
     const art=text('span',null,'dy-service-art'),copy=text('span',null,'dy-service-ad-copy');
     if(media==='library')art.classList.add('is-library');
     else{const image=text('img');image.alt='';image.src=dyPlatformArt[media];art.append(image);}
     copy.append(text('strong',title),text('small',detail));button.append(art,copy);items.append(button);
   }
   ads.append(items);pair.append(left,right);phones.append(pair);platform.append(phones,ads);
   root.append(platform);
 }
 function audienceMetrics(sample){
   const group=text('div',null,'dy-kpi');
   const hasCount=Number.isSafeInteger(sample?.total)&&sample.total>=0&&sample.status==='OBSERVED';
   const hasPeriod=sample?.period_start&&sample?.period_end;
   let rate=null,description='缺少同期历史';
   if(sample?.status==='SOURCE_NOT_CONNECTED')description='官网统计尚未接入';
   if(sample?.status==='NOT_AUTHORIZED')description='账号未授权读取';
   if(sample?.status==='PENDING')description='平台数据待生成';
   if(sample?.status==='UNAVAILABLE')description='暂时读取失败';
   if(sample?.status==='RATE_LIMITED')description='平台暂时限流';
   if(hasPeriod&&Number.isSafeInteger(sample.start_total)&&Number.isSafeInteger(sample.end_total)
      &&sample.start_total>=0&&sample.end_total>=0&&sample.status==='OBSERVED'){
     if(sample.start_total>0)rate=(sample.end_total-sample.start_total)/sample.start_total;
     else description='期初粉丝为 0';
   }
   const cells=[
     ['总粉丝',hasCount?localeNumber(sample.total):'暂不可用',hasCount?([sample.as_of_date?('数据日 '+sample.as_of_date):'',date(sample.sampled_at)||'更新时间未提供'].filter(Boolean).join(' · ')):description,hasCount],
     ['粉丝增长率',rate!==null?new Intl.NumberFormat('zh-CN',{style:'percent',maximumFractionDigits:2,signDisplay:'exceptZero'}).format(rate):'暂不可用',
       dateRange(sample)+' · '+(rate!==null?(date(sample.sampled_at)||'更新时间未提供'):description),rate!==null],
   ];
   for(const [label,value,note,num] of cells){
     const cell=text('section',null,'dy-metric');
     cell.append(text('span',label),text('strong',value,'dy-number'+(num?' is-count':'')),text('small',note,'dy-reading-time'));
     group.append(cell);
   }
   return group;
 }
 function videoCard(row){
   const card=text('button',null,'dy-card');card.type='button';
   const title=row.caption?.trim()||'未命名视频';
   card.onclick=()=>void review(row.id);
   const cover=text('span',null,'dy-card-cover'),state=text('span','▶');
   cover.append(state);
   card.append(cover,text('strong',title),
     text('small',(row.state==='DRAFT'?'本机待发':row.state==='PUBLISHED'?'官方回执已核验':row.state==='EXPIRED'?'扫码过期，发表待确认':'等待手机确认')+(row.updated_at?' · '+date(row.updated_at):'')));
   const stamp=generation,id=accountKey(),load=async()=>{
     try{
       const result=await action('COVER',{connection_id:id,draft_id:row.id});
       if(stamp!==generation||result.sha256!==row.media.sha256||!/^\/9j\/[A-Za-z0-9+/=]+$/.test(result.jpeg||''))return;
       const img=text('img');img.alt='';img.src='data:image/jpeg;base64,'+result.jpeg;cover.replaceChildren(img);
     }catch(_){}
   };
   if(typeof IntersectionObserver==='function'){
     const visibility=new IntersectionObserver(entries=>{if(entries.some(v=>v.isIntersecting)){visibility.disconnect();void load();}});
     visibility.observe(card);
   }else void load();
   return card;
 }
 function showAccount(){
   clear();
   const selected=account,stamp=generation;
   const target=text('div',null,'dy-account-profile');
   target.append(avatar(selected),text('strong',accountLabel(selected)||'抖音账号'));

   const header=text('header',null,'dy-head');header.append(target);root.append(header);
   const metrics=text('div');metrics.append(audienceMetrics(list?.audience));root.append(metrics);
   const works=text('section',null,'dy-works'),bar=text('header',null,'dy-section-title'),actions=tools();
   const input=text('input',null,'dy-file-input');input.type='file';input.accept='video/mp4,video/quicktime,.mp4,.mov';
   const status=text('p',null,'dy-caption');status.setAttribute('role','status');
   const add=make('选取本地视频',()=>input.click()),pick=make('从画布选成片',()=>void chooseFilm());
   input.onchange=()=>void importFile(input.files?.[0],status,add);
   actions.append(pick,add,input);bar.append(text('h3','待审与待发'),actions);works.append(bar,status);
   const grid=text('div',null,'dy-grid'),remoteTools=tools();works.append(grid,remoteTools);root.append(works);
   const published=text('section',null,'dy-works');published.append(text('h3','已发表作品'));
   const copy=text('p','正在读取作品…','dy-caption'),past=text('div',null,'dy-grid');
   const actionsRow=tools();
   published.append(copy,past,actionsRow);root.append(published);
   const draw=()=>{
     if(stamp!==generation)return;
     metrics.replaceChildren(audienceMetrics(list?.audience||{status:remoteFailed?'UNAVAILABLE':'PENDING'}));
     const local=list?.drafts||[];
     const localRefs=new Set(local.map(row=>row.transfer?.draft).filter(Boolean));
     const draftPage=list?.remote_drafts;
     const webRows=Array.isArray(draftPage?.items)?draftPage.items:[];
     const remaining=webRows.filter(row=>!localRefs.has(row.draft_ref));
     grid.replaceChildren(...local.filter(row=>row.state!=='PUBLISHED').map(videoCard),
       ...remaining.filter(row=>row.latest_posting?.status!=='PUBLISHED').map(remoteCard));
     remoteTools.replaceChildren();
     if(/^[a-f0-9]{32}$/.test(draftPage?.next_cursor||''))remoteTools.append(make('下一页官网草稿',async()=>{
       try{
         const result=await read('REMOTE_DRAFTS',{cursor:draftPage.next_cursor,count:12});
         if(stamp===generation){list.remote_drafts=result;draw();}
       }catch(_){if(stamp===generation)status.textContent='暂时无法读取下一页官网稿。';}
     }));
     status.textContent=remoteFailed?'暂时无法读取本机待发视频。':list?
       (local.length||remaining.length?'':'选取本地视频，或把已完成的画布成片放入本号待发。'):'正在读取本号视频…';
     const page=list?.published,rows=Array.isArray(page?.items)?page.items:[];
     for(const local of (list?.drafts||[]).filter(row=>row.state==='PUBLISHED')){
       const receipt=local.publication;
       if(receipt?.item_id&&!rows.some(item=>item.item_id===receipt.item_id))
         rows.push({item_id:receipt.item_id,title:local.caption,created_at:receipt.confirmed_at,draft_id:local.id,confirmed:true});
     }
     for(const row of remaining.filter(row=>row.latest_posting?.status==='PUBLISHED')){
       const receipt=row.latest_posting;
       if(receipt.source==='DOUYIN_CREATE_VIDEO'&&receipt.item_id&&!rows.some(item=>item.item_id===receipt.item_id))
         rows.push({item_id:receipt.item_id,title:row.metadata?.title,created_at:receipt.confirmed_at,remote:row});
     }
     past.replaceChildren(...rows.map(workCard));
     copy.textContent=rows.length?'':list?(page?.status==='OBSERVED'?'该账号此页没有已发表作品。':plainStatus(page?.status,
       '官网作品列表尚未接入。')):'正在读取作品…';
     actionsRow.replaceChildren();
     if(page?.has_more&&/^\d{1,19}$/.test(page.next_cursor||''))actionsRow.append(make('下一页作品',async()=>{
       try{
         const value=await read('WORKS',{cursor:page.next_cursor});
         if(stamp===generation){list.published=value;draw();}
       }catch(_){if(stamp===generation)copy.textContent='暂时无法读取下一页。';}
     }));
     if(['NOT_AUTHORIZED','AUTHORIZATION_REQUIRED'].includes(page?.status))actionsRow.append(make('账号设置',()=>settings()));
   };
   draw();
   if(list)return;
   void read('LIST').then(value=>{if(stamp===generation){list=value;draw();}}).catch(()=>{
     if(stamp===generation){remoteFailed=true;draw();}
   });
 }
 function plainStatus(value,fallback){
   const map={SOURCE_NOT_CONNECTED:'官网统计尚未接入。',NOT_CONNECTED:'请在账号设置接通官网工作台。',
     AUTHORIZATION_REQUIRED:'本号还未授权此项读取。',NOT_AUTHORIZED:'本号还未授权此项读取。',
     SCOPE_UNAVAILABLE:'官网应用当前没有此项权限。',RATE_LIMITED:'平台暂时限流。',
     MISSING:'平台尚未提供此项数据。',PROVIDER_UNAVAILABLE:'平台暂时无法读取。',RESULT_UNKNOWN:'结果暂不可核实。'};
   return map[value]||fallback;
 }
 function mediaMessage(value){
   if(value.status==='MEDIA_TOO_LARGE'&&Number.isSafeInteger(value.bytes)&&Number.isSafeInteger(value.max_bytes))
     return '原片 '+localeNumber(value.bytes)+' 字节，超过官网 H5 上传入口的 '+
       localeNumber(value.max_bytes)+' 字节上限。抖音官方文档标为 128M。原片已保留。';
   if(value.status==='METADATA_TRANSPORT_LIMIT'&&Number.isSafeInteger(value.max_bytes))
     return '发往官网的草稿数据超过该入口 '+localeNumber(value.max_bytes)+' 字节的传输容量。原稿已保留。';
   const labels={STORAGE_EXHAUSTED:'官网存储空间不足，原片仍在本机。',
     LOCAL_STORAGE_EXHAUSTED:'本机没有足够空间登记原片。',
     LOCAL_DRAFT_STORAGE_LIMIT:'草稿数据超出本机保存容量，本次修改未保存。',
     TRANSPORT_BODY_LIMIT:'官网传输入口拒绝了请求大小。',
     MEDIA_CAPABILITY_UNAVAILABLE:'暂时无法核对官网支持的视频格式和容量。',
     MP4_REQUIRED:'当前官网版本只接收 MP4，MOV 仍可本机审片。',
     VIDEO_FORMAT_UNSUPPORTED:'官网当前不接收这种视频格式。',
     VIDEO_FORMAT_MISMATCH:'原片封装与文件扩展名不一致，请选正确的 MP4 或 MOV。',
     VIDEO_REQUIRED:'官网未识别收到的视频格式。',INVALID_MEDIA:'官网未通过原片封装或校验。',
     INVALID_METADATA:'请清除不可见控制字符、重复话题和话题中的 #。',
     QR_PAYLOAD_TOO_LARGE:'官网已保存原稿，完整文案和话题编码后超出了单张二维码的容量。可在官网稿件中调整后再查看，同一原投稿仍可查回。'};
   return labels[value.status]||'';
 }
 function originalLink(url){
   try{
     const value=new URL(url);
     return value.protocol==='https:'&&!value.username&&!value.password&&!value.port&&
       ['www.douyin.com','v.douyin.com','www.iesdouyin.com'].includes(value.hostname)?value.href:'';
   }catch(_){return '';}
 }
 function workCard(row){
   const card=text('button',null,'dy-card');card.type='button';
   card.append(text('span','▶','dy-card-cover'),text('strong',row.title||'抖音作品'),
     text('small',date(row.created_at)||'发表日期未提供'));
   card.onclick=()=>void showWork(row);
   return card;
 }
 async function showWork(row){
   clear();
   const stamp=generation,controls=tools(),original=originalLink(row.share_url);
   controls.append(make('返回账号主页',()=>showAccount()));
   if(original)controls.append(make('打开抖音原作',()=>void openLink(original)));
   if(row.draft_id)controls.append(make('查看本机原片',()=>void review(row.draft_id)));
   if(row.remote)controls.append(make('查看官网原片',()=>void review(row.remote.draft_ref,row.remote)));
   root.append(headline(row.title||'作品数据',controls),text('p',date(row.created_at),'dy-caption'));
   const metrics=text('section',null,'dy-works'),remarks=text('section',null,'dy-works');
   metrics.append(text('h3','作品表现'),text('p','正在读取本篇作品…','dy-caption'));
   remarks.append(text('h3','评论'),text('p','正在读取本篇评论…','dy-caption'));
   root.append(metrics,remarks);
   try{
     const reply=await read('WORK_METRICS',{item_id:row.item_id});
     if(stamp!==generation)return;
     const observed=reply.status==='OBSERVED'&&reply.item?.item_id===row.item_id;
     const cells=text('div',null,'dy-kpi');
     for(const [key,label] of [['plays','播放'],['likes','点赞'],['comments','评论'],['shares','分享'],['clicks','点击']]){
       const current=observed?reply.item.metrics?.[key]:null;
       const value=current?.status==='OBSERVED'&&Number.isSafeInteger(current.value)&&current.value>=0;
       const cell=text('section',null,'dy-metric');
       cell.append(text('span',label),text('strong',value?localeNumber(current.value):
           key==='clicks'&&current?.status==='UNSUPPORTED'?'平台未提供':'—','dy-number'+(value?' is-count':'')));
       cells.append(cell);
     }
     metrics.replaceChildren(text('h3','作品表现'),cells,text('p',observed?(date(reply.observed_at)||'读取时间未提供'):
       plainStatus(reply.status,'暂时无法读取本篇数据。'),'dy-caption'));
   }catch(_){if(stamp===generation)metrics.replaceChildren(text('h3','作品表现'),text('p','暂时无法读取本篇数据。','dy-caption'));}
   async function comments(container,commentId,cursor='0'){
     let result;
     const operation=commentId?'WORK_REPLIES':'WORK_COMMENTS';
     const args={item_id:row.item_id,cursor,...(commentId?{comment_id:commentId}:{})};
     try{result=await read(operation,args);}catch(_){result={status:'PROVIDER_UNAVAILABLE'};}
     if(stamp!==generation)return;
     container.replaceChildren(...(commentId?[]:[text('h3','评论')]));
     if(result.status!=='OBSERVED'||!Array.isArray(result.items)){
       container.append(text('p',plainStatus(result.status,'暂时无法读取评论。'),'dy-caption'));return;
     }
     if(!result.items.length)container.append(text('p','此页没有评论。','dy-caption'));
     for(const value of result.items){
       const entry=text('div',null,'dy-forms');entry.append(text('p',value.content||'平台未提供文字'),
          text('small',[date(value.created_at),Number.isSafeInteger(value.likes)?'点赞 '+value.likes:''].filter(Boolean).join(' · '),'dy-caption'));
       if(!commentId&&value.comment_id&&(!Number.isSafeInteger(value.replies)||value.replies>0)){
         const detail=text('div',null,'dy-forms');detail.hidden=true;
         const toggle=make('查看回复',async()=>{
           detail.hidden=!detail.hidden;toggle.textContent=detail.hidden?'查看回复':'收起回复';
           if(!detail.hidden&&!detail.firstChild)await comments(detail,value.comment_id);
         });
         entry.append(toggle,detail);
       }
       container.append(entry);
     }
     if(result.has_more&&/^\d{1,19}$/.test(result.next_cursor||''))
       container.append(make('下一页',()=>void comments(container,commentId,result.next_cursor)));
   }
   if(stamp===generation)void comments(remarks);
 }
 function remoteCard(row){
   const card=text('button',null,'dy-card');card.type='button';
   card.append(text('span','▶','dy-card-cover'),text('strong',row.metadata?.title||'官网草稿'),
     text('small',row.latest_posting?'原扫码 · 发表待确认':'官网草稿'));
   card.onclick=()=>void review(row.draft_ref,row);
   return card;
 }
 async function prepareRemoteMedia(screen,reference,asset,stamp){
   const buffers=[];let offset=0,total=1,mime='';
   while(offset<total){
     const reply=await read('REMOTE_PLAYBACK',{draft_ref:reference,offset});
     if(stamp!==generation)return;
     if(reply.status!=='OBSERVED'||reply.asset_ref!==asset||reply.offset!==offset||!Number.isSafeInteger(reply.total)||
        !['video/mp4','video/quicktime'].includes(reply.mime_type)||reply.total<=offset||
        (offset&&(reply.total!==total||reply.mime_type!==mime)))throw Error('MEDIA_UNREACHABLE');
     const bytes=Uint8Array.from(atob(reply.bytes),c=>c.charCodeAt(0));
     if(!bytes.length||offset+bytes.length>reply.total)throw Error('MEDIA_EMPTY');
     total=reply.total;mime=reply.mime_type;offset+=bytes.length;buffers.push(bytes);
   }
   previewUrl=URL.createObjectURL(new Blob(buffers,{type:mime}));
   screen.src=previewUrl;
 }
 function remoteRow(reply,original){
   const metadata=reply.metadata||{};
   return {revision:reply.revision,asset:reply.asset_ref,caption:metadata.title||'',short_title:metadata.short_title||'',
      topics:metadata.hashtags||[],visibility:metadata.private_status??0,download_type:metadata.download_type,
      cover_seconds:0,state:original.latest_posting?.status==='PUBLISHED'?'PUBLISHED':original.latest_posting?'WAITING':'DRAFT'};
 }
 async function importFile(file,status,button){
   if(!file||busy)return;
   const format=file.name.split('.').pop().toLowerCase(),stamp=generation,cid=accountKey();
   if(!['mp4','mov'].includes(format)||!file.size){
     status.textContent='请选择非空的 MP4 或 MOV 原片。';return;
   }
   button.disabled=true;busy=true;status.textContent='正在登记原视频…';
   try{
     let original;
     try{original=await file.arrayBuffer();}
     catch(_){if(stamp===generation)status.textContent='浏览器未能完整读取原文件，请检查本机资源或文件访问权限。';return;}
     const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',original)),
       c=>c.toString(16).padStart(2,'0')).join('');
     original=null;
     for(let offset=0;offset<file.size;){
       if(stamp!==generation)return;
       const buffer=await file.slice(offset,offset+256*1024).arrayBuffer();
       const data=btoa(Array.from(new Uint8Array(buffer),n=>String.fromCharCode(n)).join(''));
       const value=await action('LOCAL_CHUNK',{connection_id:cid,sha256:digest,size:file.size,offset,format,data});
       if(stamp!==generation)return;
       if(value.status==='IMPORTED'){list=null;return void review(value.draft.id);}
       if(value.status==='LOCAL_STORAGE_EXHAUSTED'||value.status==='VIDEO_FORMAT_MISMATCH'){
         status.textContent=mediaMessage(value);return;
       }
       if(!Number.isSafeInteger(value.next_offset)||value.next_offset<=offset)throw Error('INVALID_UPLOAD');
       offset=value.next_offset;
     }
   }catch(_){if(stamp===generation)status.textContent='视频登记没有完成，请重新选取原文件。';}
   finally{button.disabled=false;busy=false;}
 }
 async function chooseFilm(){
   clear();
   const stamp=generation,controls=tools(),picker=text('div',null,'dy-chooser'),status=text('p','选择画布项目','dy-caption');
   controls.append(make('返回账号主页',()=>showAccount()));
   root.append(headline('从画布选成片',controls),status,picker);
   try{
     const value=await read('PROJECTS');
     if(stamp!==generation)return;
     const projects=value.projects||[];
     if(!projects.length)status.textContent='这个工作区尚未登记画布项目。';
     for(const item of projects)picker.append(make(item.label||item.name||item.id,async()=>{
       try{
         const films=await read('FILMS',{project_id:item.id});
         if(stamp!==generation)return;
         picker.replaceChildren();status.textContent=films.films.length?'选择已登记的成片':'该项目没有已登记的成片。';
         for(const row of films.films)picker.append(make(row.title,async()=>{
           try{
             const {title,work_title,...source}=row;
             const result=await read('STAGE_CANVAS',{source});
             if(stamp===generation){list=null;await review(result.draft.id);}
           }catch(_){if(stamp===generation)status.textContent='成片已变更或不可读。';}
         }));
       }catch(_){if(stamp===generation)status.textContent='暂时无法读取这个项目。';}
     }));
   }catch(_){if(stamp===generation)status.textContent='暂时无法读取画布项目。';}
 }
 async function prepareMedia(screen,row,stamp){
   const buffers=[],size=row.media.bytes;
   for(let offset=0;offset<size;){
     if(stamp!==generation)return;
     const value=await read('PLAYBACK',{draft_id:row.id,offset});
     if(stamp!==generation)return;
     if(value.offset!==offset||value.total!==size||value.sha256!==row.media.sha256||!value.bytes)throw Error('INVALID_MEDIA');
     const part=Uint8Array.from(atob(value.bytes),letter=>letter.charCodeAt(0));
     if(!part.length||offset+part.length>size)throw Error('INVALID_MEDIA');
     buffers.push(part);offset+=part.length;
   }
   const blob=new Blob(buffers,{type:row.media.format==='mov'?'video/quicktime':'video/mp4'});
   const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())),
     c=>c.toString(16).padStart(2,'0')).join('');
   if(stamp!==generation)return;
   if(hash!==row.media.sha256)throw Error('INVALID_MEDIA');
   previewUrl=URL.createObjectURL(blob);screen.src=previewUrl;
 }
 async function review(id,remote=null){
   clear();
   const stamp=generation,controls=tools(),status=text('p','正在读取原视频…','dy-caption');
   status.setAttribute('role','status');
   controls.append(make('返回账号主页',()=>showAccount()));
   root.append(headline('发布审片',controls),status);
   try{
     const reply=remote?await read('REMOTE_READ',{draft_ref:id}):await read('READ',{draft_id:id});
     if(stamp!==generation)return;
     if(remote&&reply.status!=='DRAFT')throw Error('REMOTE_DRAFT_UNAVAILABLE');
     let row=remote?remoteRow(reply,remote):reply.draft;
     const layout=text('div',null,'dy-review-layout'),screen=text('video',null,'dy-player');
     screen.controls=true;screen.playsInline=true;screen.preload='metadata';
     const form=text('form',null,'dy-forms');form.onsubmit=event=>event.preventDefault();
     const caption=text('textarea');caption.value=row.caption;
     const shortTitle=text('input');shortTitle.value=row.short_title||'';
     const topics=text('input');topics.value=row.topics.join('，');
     const visibility=text('select');for(const [id,label] of [[0,'所有人'],[1,'仅自己'],[2,'好友']]){
       const item=text('option',label);item.value=id;visibility.append(item);
     }
     visibility.value=row.visibility;
     const download=text('select');
     for(const [value,label] of [[0,'采用抖音默认'],[1,'允许下载'],[2,'不允许下载']]){
       const item=text('option',label);item.value=value;download.append(item);
     }
     download.value=row.download_type||0;
     const cover=text('input');cover.type='range';cover.min='0';cover.max=remote?'0':row.media.seconds;cover.step='0.1';cover.value=row.cover_seconds;
     cover.oninput=()=>{if(screen.readyState>=1)screen.currentTime=Number(cover.value);};
     screen.addEventListener('loadedmetadata',()=>{cover.oninput();});
     const field=(label,node)=>{const parent=text('label',label);parent.append(node);return parent;};
     const changes=()=>({caption:caption.value,
       topics:topics.value.split(/[，,、]/).map(v=>v.trim()).filter(Boolean),visibility:Number(visibility.value),
       short_title:shortTitle.value,...(Number(download.value)?{download_type:Number(download.value)}:{}),
       cover_ms:Math.round(Number(cover.value)*1000)});
     const changed=()=>{
       const draft={...row,short_title:row.short_title||'',cover_ms:Math.round(row.cover_seconds*1000)};
       const next=changes();
       return Object.entries(next).some(([key,value])=>JSON.stringify(draft[key])!==JSON.stringify(value))||
         (!next.download_type&&!!draft.download_type);
     };
     const save=make('保存本机草稿',async()=>{
       save.disabled=true;
       try{
         const {cover_ms,...fields}=changes();
         const result=remote?await read('REMOTE_SAVE',{draft_ref:id,revision:row.revision,...fields}):
           await read('SAVE',{draft_id:id,revision:row.revision,cover_ms,...fields});
         if(remote?result.status!=='DRAFT':!result.draft){
           if(stamp===generation)status.textContent=mediaMessage(result)||'草稿保存未确认，重开原稿后核对。';
           return;
         }
         if(stamp===generation){row=remote?remoteRow(result,remote):result.draft;list=null;
           status.textContent=remote?'官网草稿已保存。':'已保存本机草稿。';}
       }catch(_){if(stamp===generation)status.textContent='草稿保存未确认，重开原稿后核对。';}
       finally{save.disabled=false;}
     });
     const handoffStatus=text('div',null,'ob-douyin-code');
     const direct=tools();
     const prepare=make('准备抖音扫码',()=>void handoff(true));
     const inspect=make('查回原投稿',()=>void handoff(false));
     const uploader=text('p','扫码后在抖音 App 核对并确认。封面选帧仅供本机审看。','dy-caption');
     const readonly=()=>{for(const node of [caption,shortTitle,topics,visibility,download,cover,save])node.disabled=row.state!=='DRAFT';};
     async function handoff(start){
       if(start&&row.state==='DRAFT'&&changed()){status.textContent='先保存本次修改，再准备抖音扫码。';return;}
       handoffStatus.replaceChildren();
       prepare.disabled=inspect.disabled=true;
       try{
         const originalKey=remote?.latest_posting?.request_key;
         const operation=remote?(start?'REMOTE_POST':'REMOTE_POST_STATUS'):(start?'HANDOFF':'HANDOFF_STATUS');
         const value=await read(operation,{[remote?'draft_ref':'draft_id']:id,...(start?{revision:row.revision,confirm:true}:
           (originalKey?{request_key:originalKey}:{}))});
         if(stamp!==generation)return;
         if(remote){
           if(value.status==='PUBLISHED')row.state='PUBLISHED';
           if(value.status==='SCAN_READY')row.state='WAITING';
           if(value.status==='EXPIRED')row.state='EXPIRED';
         }else{
           const latest=await read('READ',{draft_id:id});
           if(stamp!==generation)return;
           row=latest.draft;
         }
         list=null;readonly();
         if(value.status==='SCAN_READY'&&/^data:image\/png;base64,iVBORw0KGgo[A-Za-z0-9+/=]+$/.test(value.qr_image||'')
            &&Number.isSafeInteger(value.expires_at)&&value.expires_at*1000>Date.now()){
           const code=text('img');code.src=value.qr_image;code.alt='抖音投稿二维码';
           handoffStatus.append(code,text('p','扫码截止 '+date(value.expires_at),'dy-caption'));
           status.textContent=value.tracking?'请用原号扫码，回到这里查回官方发表状态。':'请在手机核对原号和视频，发表结果需在抖音确认。';
           const delay=value.expires_at*1000-Date.now();
           setTimeout(()=>{if(stamp===generation&&code.isConnected){handoffStatus.replaceChildren();status.textContent='原扫码已过期，发表结果待核。';}},delay);
         }else{
           const labels={PUBLISHED:'收到同一作品的抖音官方发表回执。',EXPIRED:'原扫码已过期，仍可查回原投稿。',
             NOT_PREPARED:'尚未准备这份稿的投稿。',MEDIA_STORED:'官网已收到同一原片，可继续准备扫码。',
             DRAFT_SAVED:'官网原稿已确认，可继续准备扫码。',SERVICE_NOT_READY:'官网通用投稿服务暂未启用。',
             RESULT_UNKNOWN:'暂时无法确认，请查回原投稿。'};
           status.textContent=labels[value.status]||mediaMessage(value)||plainStatus(value.status,'当前无法准备扫码。');
         }
       }catch(_){if(stamp===generation)status.textContent='此次结果暂未确认，请查回原投稿。';}
       finally{if(stamp===generation){prepare.disabled=['PUBLISHED','EXPIRED'].includes(row.state)||Boolean(remote?.latest_posting);inspect.disabled=false;}}
     }
     readonly();prepare.disabled=['PUBLISHED','EXPIRED'].includes(row.state)||Boolean(remote?.latest_posting);
     direct.append(prepare,inspect);
     form.append(field('标题与文案',caption),field('短标题',shortTitle),field('话题',topics),
       field('公开范围',visibility),field('允许下载',download),...(remote?[]:[field('本机封面选帧',cover)]),save,direct,uploader,handoffStatus);
     layout.append(screen,form);root.append(layout);status.textContent=accountLabel(account);
     void (remote?prepareRemoteMedia(screen,id,row.asset,stamp):prepareMedia(screen,row,stamp)).catch(()=>{if(stamp===generation)status.textContent='原视频暂时无法播放。';});
   }catch(_){if(stamp===generation)status.textContent='暂时无法打开本号原稿。';}
 }
 return {
   node:root,
   show(next){
     const changed=(next?.connection_id||'')!==accountKey();
     account=next;
     if(changed){list=null;remoteFailed=false;}
     if(changed||!root.firstChild){if(account)showAccount();else platform();}
   },
   hide(){clear();account=null;list=null;},
 };
}
"""
