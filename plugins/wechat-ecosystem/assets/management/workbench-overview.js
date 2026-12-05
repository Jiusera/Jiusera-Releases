function JiuseraOverview({readShowcase,readPublications,readCover,cancelReads,openWork,openLink,studio,director}){
  const byId=id=>document.getElementById(id);
  const feature=byId('wbHomeFeature'), grid=byId('wbHomeShowcase');
  const state=byId('wbHomeShowcaseState'), retry=byId('wbHomeShowcaseRetry'), audio=byId('wbHomeAudition');
  const slides=[...feature.querySelectorAll('.jho-hero-copy')];
  const publication=byId('wbHomePublication');
  const id=/^[A-Za-z0-9_][A-Za-z0-9_-]{0,95}$/;
  const uuid=/^[a-f0-9]{32}$/, hash=/^[a-f0-9]{64}$/;
  const canvasFields=['project_id','work_id','scene_id','shot_id','revision_id'];
  const sizes={canvas:3,music:3,assets:5,published:3};
  const labels={canvas:'画布与影像',music:'音乐',assets:'创作资产',published:'已发表'};
  const symbol={canvas:'▧',music:'♫',assets:'▧',published:'↗'};
  let slide=0,visible=false,pending=false,snapshot=null;
  let pagePending=false,pageSequence=0,requestSequence=0,browsing=false,pageIndex=0,periods=[];
  let publicationFailure=false,publicationWaiting=false;
  let origin=null,revision=0,audioIntent=0,playback=null,audioURL='';
  const loadJobs=[];
  const node=(tag,className,text)=>{
    const element=document.createElement(tag);
    if(className)element.className=className;
    if(text!==undefined)element.textContent=text;
    return element;
  };
  const button=(text,action)=>{
    const value=node('button','',text);value.type='button';value.onclick=action;return value;
  };
  const songKey=row=>({project:row.project,song:row.song,version:row.version});
  const canvasKey=row=>row.scope&&canvasFields.every(field=>uuid.test(row.scope[field]||''));
  const musicKey=row=>['project','song','version'].every(field=>id.test(row[field]||''));
  function valid(kind,row){
    if(typeof row?.title!=='string'||!row.title||typeof row.label!=='string')return false;
    if(kind==='canvas')return canvasKey(row);
    if(kind==='music')return musicKey(row);
    if(kind==='assets')return uuid.test(row.project_id)&&hash.test(row.sha256)&&
      (row.kind==='images'||row.kind==='characters'&&id.test(row.person)&&id.test(row.version_id));
    return typeof row.receipt==='string'&&!!row.receipt&&typeof row.connection_id==='string'&&
      (row.platform==='wechat'&&uuid.test(row.project_id)&&uuid.test(row.work_id)||row.platform==='x'&&/^\d+$/.test(row.receipt));
  }

  function setFeature(direction){
    slide=(slide+direction+slides.length)%slides.length;
    feature.dataset.feature=slides[slide].dataset.feature;
    slides.forEach((item,index)=>item.hidden=index!==slide);
  }
  byId('wbHomeFeaturePrevious').onclick=()=>setFeature(-1);
  byId('wbHomeFeatureNext').onclick=()=>setFeature(1);

  function restore(button){
    origin=button;
  }
  async function openPublished(row,control){
    const mine=revision;
    if(control.getAttribute('aria-busy')==='true')return;
    control.setAttribute('aria-busy','true');
    try{
      if(row.url){
        const url=new URL(row.url);
        if(url.protocol==='https:'&&!url.username&&!url.password&&!url.port&&
          (row.platform==='wechat'&&url.hostname==='mp.weixin.qq.com'&&/^\/s(?:\/|$)/.test(url.pathname)||
           row.platform==='x'&&url.hostname==='x.com'&&url.pathname==='/i/web/status/'+row.receipt)){
          const response=await openLink(url.href);
          if(response?.opened!==false)return;
        }
      }
    }catch(_){ /* The verified local receipt remains available. */ }
    finally{control.removeAttribute('aria-busy');}
    if(!visible||mine!==revision)return;
    byId('wbHomePublicationTitle').textContent=row.title;
    byId('wbHomePublicationDetails').textContent=row.label+' · '+OAUI.format('发布回执')+' '+row.receipt;
    publication.showModal();
    publication.addEventListener('close',()=>control.focus({preventScroll:true}),{once:true});
  }

  function thumb(part, expected){
    if(part?.mime_type!=='image/jpeg'||typeof part.data!=='string'||!hash.test(part.sha256)||
       expected&&part.sha256!==expected||part.data.length>900000)throw Error('HOME_THUMBNAIL_INVALID');
    return 'data:image/jpeg;base64,'+part.data;
  }
  async function chooseImage(kind,row,index,current){
    if(kind==='canvas'&&row.sha256)return thumb(await director('image',{...row.scope,thumbnail:index!==0}),row.sha256);
    if(kind==='assets'){
      const args={project_id:row.project_id,sha256:row.sha256};
      return thumb(row.kind==='characters'?
        await director('character_thumbnail',{...args,version_id:row.version_id}):
        await readCover('home_asset_cover',{project:row.project_id,sha256:row.sha256},current),row.sha256);
    }
    if(kind==='published'&&hash.test(row.cover||''))return thumb(await readCover('home_publication_cover',
      {project:row.project_id,work_id:row.work_id,version:row.version,sha256:row.cover,connection_id:row.connection_id},current),row.cover);
    if(kind==='music'&&row.cover)return thumb(await studio('home_cover',songKey(row)));
    return '';
  }
  function art(kind,hasImage){
    const area=node('span','jhs-image');
    area.append(node('span','jhs-symbol',symbol[kind]));
    if(hasImage)area.dataset.hasReference='';
    area.setAttribute('aria-hidden','true');
    return area;
  }
  function setArt(area,src){
    if(!src)return;
    const img=node('img');img.alt='';
    img.onload=()=>area.dataset.loaded='';
    img.onerror=()=>img.remove();img.src=src;area.append(img);
  }
  function enqueue(area,work){
    loadJobs.push({area,work,done:false});
  }
  let processing=0;
  function loadVisible(){
    if(!visible)return;
    for(const job of loadJobs){
      if(processing>=2)break;
      if(job.done||!job.area.getClientRects().length)continue;
      job.done=true;processing++;
      void Promise.resolve().then(job.work).then(src=>{
        if(job.area.isConnected)setArt(job.area,src);
      }).catch(error=>{
        if(error.message==='VIEW_CLOSED'&&job.area.isConnected)job.done=false;
      }).finally(()=>{processing--;loadVisible();});
    }
  }
  addEventListener('resize',loadVisible);
  const cardTitle=row=>{
    const copy=node('span','jhs-copy');
    const title=node('strong','',row.title);title.title=row.title;copy.append(title);
    if(row.label)copy.append(node('small','',row.label));
    return copy;
  };
  function workCard(kind,row,index){
    const control=button(undefined,()=>{
      if(kind==='published')void openPublished(row,control);
      else{restore(control);void openWork(kind,row);}
    });
    control.className='jhs-card jhs-work';control.dataset.showcaseItem=kind;
    const picture=art(kind,kind==='assets'||!!(row.sha256||row.cover));
    const copy=cardTitle(row);
    if(kind==='published')copy.firstChild.classList.add('jhs-excerpt');
    control.append(picture,copy);
    if(kind==='assets'||row.sha256||row.cover)enqueue(picture,()=>chooseImage(kind,row,index,()=>visible&&picture.isConnected));
    return control;
  }
  function clearAudio(){
    audioIntent++;audio.pause();audio.removeAttribute('src');audio.load();
    if(audioURL)URL.revokeObjectURL(audioURL);
    audioURL='';playback=null;
    syncPlayback();
  }
  function syncPlayback(){
    for(const control of grid.querySelectorAll('.jhs-play')){
      const active=playback?.control===control;
      control.disabled=active&&playback.loading;
      control.setAttribute('aria-pressed',String(active&&!audio.paused));
      control.setAttribute('aria-label',OAUI.format(active&&!audio.paused?'暂停 {0}':'试听 {0}',[control.dataset.title]));
      control.textContent=active&&playback.loading?'…':active&&!audio.paused?'Ⅱ':'▶';
    }
  }
  for(const event of ['pause','play','ended'])audio.addEventListener(event,syncPlayback);
  async function audition(row,control){
    if(playback?.control===control&&audioURL){
      if(audio.paused)await audio.play().catch(()=>{});
      else audio.pause();
      syncPlayback();
      return;
    }
    clearAudio();
    const mine=audioIntent;
    playback={control,loading:true};
    const turn=grid.querySelector('.jhs-record');
    const key=JSON.stringify(songKey(row));
    if(turn&&turn.dataset.song!==key){
      turn.replaceChildren(art('music',row.cover));
      turn.dataset.song=key;
      const picture=turn.firstChild;
      if(row.cover)void chooseImage('music',row,0).then(src=>{if(picture.isConnected)setArt(picture,src);}).catch(()=>{});
    }
    syncPlayback();
    try{
      const pieces=[];let offset=0,total=0,mime='',digest='';
      do{
        const part=await studio(row.preview.action,{...songKey(row),asset:row.preview.asset,offset});
        if(mine!==audioIntent||!visible)return;
        if(part?.offset!==offset||!Number.isSafeInteger(part.total)||part.total<1||
          part.total>24*1024*1024||!/^audio\/(?:mp4|mpeg|wav|aac|flac|ogg)$/.test(part.mime)||
          !hash.test(part.sha256)||(offset&&(part.sha256!==digest||part.total!==total||part.mime!==mime)))
          throw Error('HOME_AUDIO_INVALID');
        total=part.total;mime=part.mime;digest=part.sha256;
        const bytes=Uint8Array.from(atob(part.bytes),value=>value.charCodeAt(0));
        if(!bytes.length||offset+bytes.length>total)throw Error('HOME_AUDIO_INVALID');
        pieces.push(bytes);offset+=bytes.length;
      }while(offset<total);
      const blob=new Blob(pieces,{type:mime});
      if(crypto.subtle){
        const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer()));
        const actual=[...bytes].map(value=>value.toString(16).padStart(2,'0')).join('');
        if(actual!==digest)throw Error('HOME_AUDIO_CHANGED');
      }
      if(mine!==audioIntent||!visible)return;
      audioURL=URL.createObjectURL(blob);audio.src=audioURL;
      playback.loading=false;await audio.play();
    }catch(_){
      if(mine!==audioIntent)return;
      clearAudio();state.hidden=false;
      OAUI.set(state,'这首歌暂时无法试听。');
    }finally{if(mine===audioIntent)syncPlayback();}
  }
  function paintMusic(body,rows){
    const record=node('div','jhs-record'), list=node('div','jhs-songs');
    const artwork=art('music',rows[0].cover);
    record.dataset.song=JSON.stringify(songKey(rows[0]));record.append(artwork);
    if(rows[0].cover)enqueue(artwork,()=>chooseImage('music',rows[0],0));
    for(const row of rows){
      const line=node('div','jhs-card jhs-song');
      line.dataset.showcaseItem='music';
      const choice=button(undefined,()=>{restore(choice);void openWork('music',row);});
      choice.className='jhs-song-title';choice.append(cardTitle(row));line.append(choice);
      if(row.preview){
        const play=button('▶',()=>void audition(row,play));
        play.className='jhs-play';play.dataset.title=row.title;
        play.setAttribute('aria-pressed','false');
        play.setAttribute('aria-label',OAUI.format('试听 {0}',[row.title]));
        line.append(play);
      }
      list.append(line);
    }
    body.replaceChildren(record,list);
  }
  const publishedSection=grid.querySelector('[data-showcase-section=published]');
  const history=node('div','jhs-history'), pageState=node('span','jhs-history-state');
  pageState.setAttribute('role','status');
  const toggle=button(OAUI.format('浏览已发表'),()=>{
    browsing=!browsing;paintPublications();
  });
  const previous=button(OAUI.format('上一批'),()=>{
    if(pageIndex>0){pageIndex--;paintPublications();}
  });
  const next=button(OAUI.format('下一批'),()=>{
    browsing=true;
    if(periods[pageIndex+1]){pageIndex++;paintPublications();}
    else void loadPublications(periods[pageIndex]?.next_cursor,pageIndex+1);
  });
  const repeat=button(OAUI.format('重读已发表'),()=>{
    if(!periods.length)void loadPublications('',0);
    else if((publicationFailure||publicationWaiting)&&periods[pageIndex]?.next_cursor)void loadPublications(periods[pageIndex].next_cursor,pageIndex+1);
    else void loadPublications(periods[pageIndex]?.cursor||'',pageIndex);
  });
  history.append(toggle,previous,next,repeat,pageState);publishedSection.append(history);

  const publicationKey=row=>JSON.stringify([row?.platform,row?.connection_id,row?.url||row?.receipt,row?.url?'':row?.work_id]);
  function paintPublications(){
    if(!snapshot)return;
    const current=periods[pageIndex], body=publishedSection.querySelector('.jhs-items');
    const seen=new Set();
    const entries=[...(current?.published||[]),...(pageIndex===0?snapshot.published:[])].filter(row=>{
      const key=publicationKey(row);
      if(pageIndex>0&&periods.slice(0,pageIndex).some(page=>page.published.some(prior=>publicationKey(prior)===key)))return false;
      if(!valid('published',row)||seen.has(key))return false;
      seen.add(key);return true;
    }).slice(0,3);
    body.replaceChildren(...entries.map((row,index)=>workCard('published',row,index)));
    // Other cards keep their playback, focus and already requested media.
    for(let index=loadJobs.length-1;index>=0;index--)
      if(!loadJobs[index].area.isConnected)loadJobs.splice(index,1);
    publishedSection.hidden=!(entries.length||snapshot.has_publications||publicationFailure);
    publishedSection.toggleAttribute('data-history-open',browsing);
    history.hidden=publishedSection.hidden||!snapshot.has_publications&&entries.length<2;
    toggle.hidden=!current?.next_cursor&&entries.length<2&&!browsing;
    toggle.textContent=OAUI.format(browsing?'收起浏览':'浏览已发表');
    toggle.setAttribute('aria-expanded',String(browsing));
    toggle.classList.toggle('jhs-history-small',!current?.next_cursor&&!browsing);
    previous.hidden=!browsing||pageIndex===0;
    next.hidden=!browsing||!current?.next_cursor;
    next.disabled=pagePending;
    repeat.hidden=!publicationFailure&&!publicationWaiting&&!current?.partial;
    repeat.disabled=pagePending;
    OAUI.set(pageState,publicationFailure?'暂时无法读取已发表作品。':publicationWaiting?'仍在等待已发表作品…':pagePending?'正在读取已发表作品…':
      current?.partial?'部分已发表记录暂不可读。':browsing&&current&&!entries.length?'这批没有可核实的已发表作品。':'');
    const sections=[...grid.querySelectorAll('[data-showcase-section]:not([hidden])')];
    grid.dataset.layout=sections.map(section=>section.dataset.showcaseSection).join(' ');
    grid.hidden=!sections.length;
    // Keep the sample intro for a genuinely empty workspace, even if its
    // publication status still has an independent control beneath the modules.
    feature.hidden=sections.some(section=>section!==publishedSection||entries.length>0);
    loadVisible();
  }

  async function loadPublications(cursor,index){
    if(pagePending||typeof cursor!=='string'||!visible||!snapshot?.has_publications)return;
    const seq=++pageSequence, view=revision;
    const current=()=>visible&&seq===pageSequence&&view===revision;
    pagePending=true;publicationFailure=publicationWaiting=false;paintPublications();
    function accept(value,error){
      if(!current())return;
      if(error){fail(error);return;}
      if(value?.error==='HOME_PUBLICATIONS_CHANGED'){
        periods=[];pageIndex=0;pagePending=false;
        void loadPublications('',0);
        return;
      }
      if(!Array.isArray(value?.published)||!(value.next_cursor===null||
        typeof value.next_cursor==='string'&&/^[a-f0-9]{64}\.[0-9]{1,10}$/.test(value.next_cursor))||
        value.next_cursor&&value.next_cursor===cursor)throw Error('HOME_PUBLICATIONS_INVALID');
      periods.splice(index,1,{...value,cursor});pageIndex=index;publicationFailure=publicationWaiting=false;
      pagePending=false;paintPublications();
    }
    try{accept(await readPublications(cursor,accept,current));}
    catch(error){fail(error);}
    function fail(error){
      if(!current())return;
      pagePending=false;
      publicationWaiting=error.message==='HOST_TIMEOUT';publicationFailure=!publicationWaiting;
      paintPublications();
    }
  }
  function paintShowcase(value){
    loadJobs.length=0;
    let count=0;
    const visibleSections=[];
    for(const section of grid.querySelectorAll('[data-showcase-section]')){
      const kind=section.dataset.showcaseSection,body=section.querySelector('.jhs-items');
      if(kind==='published')continue;
      const seen=new Set();
      const rows=value[kind].filter(row=>{
        if(!valid(kind,row))return false;
        const key=JSON.stringify(kind==='canvas'?row.scope:kind==='music'?songKey(row):kind==='assets'?
          [row.project_id,row.kind,row.person||row.sha256]:[row.platform,row.connection_id,row.receipt,row.work_id]);
        if(seen.has(key))return false;
        seen.add(key);return true;
      }).slice(0,sizes[kind]);
      section.hidden=!rows.length;count+=rows.length;
      if(rows.length)visibleSections.push(kind);
      section.setAttribute('aria-label',OAUI.format(labels[kind]));
      if(kind==='music'&&rows.length)paintMusic(body,rows);
      else body.replaceChildren(...rows.map((row,index)=>workCard(kind,row,index)));
    }
    grid.dataset.layout=visibleSections.join(' ');
    grid.hidden=!count;
    feature.hidden=!!count;
    if(!count&&!feature.querySelector('img')){
      const area=node('div','jhs-guide-picture');
      feature.prepend(area);
      enqueue(area,async()=>{
        const part=await director('showcase_blob',{media_id:'thumb-video',offset:0});
        if(part.media_id!=='thumb-video'||part.mime!=='image/jpeg'||part.next!==part.total)return '';
        return 'data:image/jpeg;base64,'+part.data;
      });
    }
    state.hidden=!value.partial;
    if(!state.hidden)OAUI.set(state,'部分工作区记录暂不可读。');
    paintPublications();
  }
  async function refreshShowcase(){
    if(pending)return;
    const seq=++requestSequence, view=revision;
    const current=()=>visible&&seq===requestSequence&&view===revision;
    pending=true;retry.setAttribute('aria-busy','true');
    function accept(value,error){
      if(!current())return;
      if(error){fail(error);return;}
      if(!Object.keys(sizes).every(key=>Array.isArray(value?.[key]))||typeof value.has_publications!=='boolean')
        throw Error('HOME_SHOWCASE_INVALID');
      if(!retry.hidden||JSON.stringify(value)!==JSON.stringify(snapshot)){
        periods=[];pageIndex=0;pageSequence++;pagePending=false;publicationFailure=publicationWaiting=false;
        snapshot=value;paintShowcase(value);
      }
      if(!value.partial&&!retry.hidden&&document.activeElement===retry)
        (grid.querySelector(':scope > section:not([hidden]) button')||feature.querySelector('button'))?.focus();
      retry.hidden=!value.partial;
      if(snapshot.has_publications&&!periods.length)void loadPublications('',0);
    }
    try{accept(await readShowcase(accept,current));}
    catch(error){fail(error);}
    finally{if(current()){pending=false;retry.removeAttribute('aria-busy');}}
    function fail(error){
      if(!current())return;
      state.hidden=false;
      if(error.message==='HOST_TIMEOUT')OAUI.set(state,'仍在等待工作区作品…');
      else{
        const code=['HOST_ERROR','HOME_SHOWCASE_INVALID'].includes(error.message)?error.message:'HOME_SHOWCASE_UNAVAILABLE';
        OAUI.set(state,'暂时无法读取工作区作品（{0}）。',code);
      }
      retry.hidden=false;
      if(!snapshot)feature.hidden=false;
    }
  }
  retry.onclick=()=>{if(visible)void refreshShowcase();};
  OAUI.onChange(syncPlayback);
  return {
    show(on){
      if(visible===on)return;
      visible=on;
      if(on){
        if(!snapshot)void refreshShowcase();
        else if(snapshot.has_publications&&!periods.length)void loadPublications('',0);
        if(origin?.isConnected){
          const target=origin;origin=null;
          requestAnimationFrame(()=>{if(visible)target.focus({preventScroll:true});});
        }
        loadVisible();
      }else{
        revision++;pending=false;pagePending=false;cancelReads();retry.removeAttribute('aria-busy');clearAudio();
      }
    }
  };
}
