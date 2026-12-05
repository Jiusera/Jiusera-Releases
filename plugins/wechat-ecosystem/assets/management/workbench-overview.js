function JiuseraOverview({readShowcase,openWork,openLink,studio,director}){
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
  async function chooseImage(kind,row,index){
    if(kind==='canvas'&&row.sha256)return thumb(await director('image',{...row.scope,thumbnail:index!==0}),row.sha256);
    if(kind==='assets'){
      const args={project_id:row.project_id,sha256:row.sha256};
      return thumb(await director(row.kind==='characters'?'character_thumbnail':'asset_image_thumbnail',
        row.kind==='characters'?{...args,version_id:row.version_id}:{...args,small:true}),row.sha256);
    }
    if(kind==='published'&&hash.test(row.cover||''))return thumb(await director('asset_image_thumbnail',
      {project_id:row.project_id,sha256:row.cover,connection_id:row.connection_id,small:true}),row.cover);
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
      }).catch(()=>{}).finally(()=>{processing--;loadVisible();});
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
    if(kind==='assets'||row.sha256||row.cover)enqueue(picture,()=>chooseImage(kind,row,index));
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
  function paintShowcase(value){
    loadJobs.length=0;
    let count=0;
    const visibleSections=[];
    for(const section of grid.querySelectorAll('[data-showcase-section]')){
      const kind=section.dataset.showcaseSection,body=section.querySelector('.jhs-items');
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
    loadVisible();
  }
  async function refreshShowcase(){
    if(pending)return;
    pending=true;retry.setAttribute('aria-busy','true');
    try{
      const value=await readShowcase();
      if(!Object.keys(sizes).every(key=>Array.isArray(value?.[key])))throw Error('HOME_SHOWCASE_INVALID');
      if(!retry.hidden||JSON.stringify(value)!==JSON.stringify(snapshot)){
        snapshot=value;
        paintShowcase(value);
      }
      if(!value.partial&&!retry.hidden&&document.activeElement===retry)
        (grid.querySelector(':scope > section:not([hidden]) button')||feature.querySelector('button'))?.focus();
      retry.hidden=!value.partial;
    }catch(error){
      const code=['HOST_TIMEOUT','HOST_ERROR','HOME_SHOWCASE_INVALID'].includes(error.message)?error.message:'HOME_SHOWCASE_UNAVAILABLE';
      state.hidden=false;OAUI.set(state,'暂时无法读取工作区作品（{0}）。',code);
      retry.hidden=false;
      if(!snapshot)feature.hidden=false;
    }finally{pending=false;retry.removeAttribute('aria-busy');}
  }
  retry.onclick=()=>{if(visible)void refreshShowcase();};
  OAUI.onChange(syncPlayback);
  return {
    show(on){
      if(visible===on)return;
      visible=on;
      if(on){
        if(!snapshot)void refreshShowcase();
        if(origin?.isConnected){
          const target=origin;origin=null;
          requestAnimationFrame(()=>{if(visible)target.focus({preventScroll:true});});
        }
        loadVisible();
      }else{
        revision++;clearAudio();
      }
    }
  };
}
