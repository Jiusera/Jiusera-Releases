import { stageStudioAudio } from "./bridge.mjs";

export const sunoRoundtripPanel = `<section id="suno-roundtrip" aria-label="新歌制作" hidden>
  <details id="suno-draft-editor" open>
    <summary>新歌制作稿</summary>
    <label>歌名<input id="suno-title" maxlength="240"></label>
    <label>新歌原歌词<textarea id="suno-lyrics" rows="5" maxlength="8192"></textarea></label>
    <label>客户要求<textarea id="suno-brief" rows="3" maxlength="8192"></textarea></label>
    <label>Style<textarea id="suno-style" rows="3" maxlength="8192"></textarea></label>
    <label>编排建议<textarea id="suno-arrangement" rows="3" maxlength="8192"></textarea></label>
    <label>演唱输入<textarea id="suno-singing_lyrics" rows="5" maxlength="8192"></textarea></label>
    <label>Exclude<textarea id="suno-negative_style" rows="2" maxlength="8192"></textarea></label>
    <details id="suno-settings">
      <summary>生成设置</summary>
      <label>模型<input id="suno-model" maxlength="96" placeholder="账号默认"></label>
      <label>演唱声线<select id="suno-vocal_gender"><option value="">账号默认</option><option value="female">女声</option><option value="male">男声</option></select></label>
      <label>目标时长（秒）<input id="suno-duration" type="number" min="15" max="360" placeholder="由模型决定"></label>
    </details>
    <div class="suno-actions">
      <button id="suno-save" type="button">保存制作稿</button>
      <button id="suno-review" type="button">用音乐制作 Skill 整理</button>
    </div>
    <textarea id="suno-handoff" rows="4" aria-label="音乐制作 Skill 交接" readonly hidden></textarea>
  </details>
  <div class="suno-actions">
    <button id="suno-account" type="button">核对 Suno 账号</button>
    <button id="suno-generate" type="button">审阅并生成</button>
  </div>
  <p id="suno-status" role="status"></p>
  <section id="suno-confirm" hidden>
    <strong id="suno-confirm-copy"></strong>
    <p id="suno-confirm-detail"></p>
    <div class="suno-actions">
      <button id="suno-confirm-yes" type="button">确认并提交</button>
      <button id="suno-confirm-no" type="button">取消</button>
    </div>
  </section>
  <div class="suno-actions">
    <button id="suno-refresh" type="button" hidden>刷新原候选</button>
    <button id="suno-free" type="button" hidden>检查免费 MP3</button>
  </div>
  <input id="suno-local-file" type="file" accept=".mp3,.wav,audio/mpeg,audio/wav" hidden>
  <div id="suno-candidates" aria-label="Suno 候选"></div>
  <section id="suno-split" hidden aria-label="所选候选分轨">
    <label>分轨模式<select id="suno-split-mode"><option value="two">人声与伴奏</option><option value="twelve">十二类分轨</option></select></label>
    <div class="suno-actions">
      <button id="suno-split-start" type="button">审阅分轨费用</button>
      <button id="suno-split-refresh" type="button" hidden>查原分轨组</button>
      <button id="suno-split-files" type="button" hidden>取回可免费保存的轨</button>
    </div>
    <p id="suno-split-status" role="status"></p>
    <div id="suno-split-results"></div>
  </section>
</section>`;

const fields = ["title","lyrics","brief","style","arrangement","singing_lyrics","negative_style"];
const settings = ["model","vocal_gender","duration"];
const downloadNames = {
  ready:"已保存本机音频", requires_credit:"官方需月度下载次数 · 未自动保存",
  processing:"文件准备中", unavailable:"免费文件暂不可取得",
};
const clipStates = {pending:"生成中", streaming:"可试听 · 仍在生成", complete:"生成完成", error:"生成失败"};
const splitStates = {
  pending:"分轨进行中", complete:"分轨生成完成", partial:"部分分轨生成成功",
  error:"分轨生成失败", submit_unknown:"提交结果与费用未知 · 原请求已保留",
};
const reasons = {
  SUNO_CODEX_AUTH_REQUIRED:"请在原 Codex Suno 连接完成登录后再核对。",
  SUNO_CODEX_ACCOUNT_CHANGED:"当前 Suno 账号已变化。请恢复原账号后继续。",
  SUNO_CODEX_TOOL_UNAVAILABLE:"当前 Suno 连接缺少这项官方能力。",
  music_reference_draft_changed:"制作稿已更新，请先读取最新版本。",
  music_suno_form_incomplete:"请填歌名、原歌词、Style 和演唱输入。",
  music_suno_confirmation_required:"请核对 Suno 账号并重新审阅本次制作稿。",
  music_suno_original_account_missing:"原生产记录缺少 Suno 账号，暂不能发起分轨。",
  music_suno_source_required:"此版本没有可核对的 Suno 原混音回执。",
  music_suno_take_changed:"当前候选已切换，请在原候选重新选择文件。",
  music_stem_group_unknown:"分轨组已变化，请读取原分轨组后再选择文件。",
  track_import_format:"请选择 MP3 或 WAV。",
  track_import_size:"单个音频最多可导入 128 MB。",
  track_import_duration:"音轨不能超过 20 分钟。",
  track_import_invalid:"无法读取这个音频文件。",
};

export function mountSunoRoundtrip(studio, navigation, readCatalog) {
  const $ = studio.$;
  const panel = $("suno-roundtrip");
  const localFile = $("suno-local-file");
  let target, data, stamp, dirty, busy, timer, confirmation, refreshBudget, reviewPending, localTarget;
  const out = text => { $("suno-status").textContent = text; };
  const getFields = () => Object.fromEntries(fields.map(key => [key, $("suno-"+key).value]));
  const getSettings = () => Object.fromEntries(settings
    .map(key => [key, $("suno-"+key).value]).filter(([, value]) => value !== "")
    .map(([key,value]) => [key, key === "duration" ? Number(value) : value]));
  const busyWith = () => busy || data?.activity;
  const finishReview = () => { reviewPending = false; $("suno-handoff").hidden = true; };
  const node = (tag,text,attrs={}) => Object.assign(document.createElement(tag), {textContent:text}, attrs);
  const button = (text,run,attrs={}) => node("button",text,{type:"button",onclick:run,...attrs});

  function closeConfirm() {
    if (!confirmation) return;
    const prior = confirmation.trigger;
    confirmation = null;
    $("suno-confirm").hidden = true;
    if (!prior.disabled && !panel.hidden) prior.focus();
  }

  function confirm(trigger,title,detail,run) {
    confirmation = {trigger,run};
    $("suno-confirm-copy").textContent = title;
    $("suno-confirm-detail").textContent = detail;
    $("suno-confirm").hidden = false;
    $("suno-confirm-no").focus();
  }

  async function rpc(action, extra={}, expected=target) {
    if (!expected) return null;
    if (!expected.asset) action = action === "suno_draft" ? "suno_archived_state" : action.replace(/^suno_/, "suno_archived_");
    const reply = await studio.studioCall({action,...expected,...extra});
    if (target !== expected) return null;
    if (reply.error) throw Error(reply.error);
    return reply;
  }

  function writeFields(row) {
    stamp = row.revision;
    for (const key of fields) $("suno-"+key).value = row.form[key] ?? "";
    for (const key of settings) $("suno-"+key).value = row.form.settings[key] ?? "";
    dirty = false;
  }

  async function openVersion(song, version) {
    const expected = target;
    if (!expected) return;
    try {
      const projects = await readCatalog();
      if (target !== expected) return;
      if (!projects.find(item => item.id === expected.project)?.songs.some(item =>
          item.id === song && item.versions.some(take => take.id === version))) throw Error();
      studio.projects = projects;
      studio.projectOptions();
      await studio.change(expected.project, song, version, true);
    } catch {
      if (target === expected) out("该版本已记录，刷新项目歌单后可再次打开。");
    }
  }

  function chooseLocal(action, extra) {
    if (busyWith() || !target) return;
    localTarget = {reference:target, draft_id:data.id, action, extra};
    localFile.value = "";
    localFile.click();
  }

  localFile.onchange = async () => {
    const file = localFile.files[0];
    const selection = localTarget;
    localTarget = null;
    localFile.value = "";
    if (!file || !selection || selection.reference !== target || busyWith()) return;
    const {reference, draft_id, action, extra} = selection;
    busy = true;
    render(data);
    out("正在导入本机音频…");
    try {
      const {project, ...uploaded} = await stageStudioAudio(async args => {
        if (target !== reference) throw Error();
        return studio.studioCall(args);
      }, reference.project, file);
      const next = await rpc(action, {draft_id, ...extra, ...uploaded}, reference);
      if (next) {
        busy = false;
        render(next);
        out("本机音频已归入原工程。");
        watch();
      }
    } catch (error) {
      if (target === reference) {
        busy = false;
        render(data);
        out(reasons[error.message] || "本机未确认导入，请核对原候选或分轨后再试。");
      }
    }
  };

  function paintCandidates(row) {
    const area = $("suno-candidates");
    const active = area.getRootNode().activeElement?.dataset?.sunoFocus;
    area.replaceChildren(...Object.values(row.clips).sort((a,b)=>a.position-b.position).map(clip => {
      const section = node("section","");
      section.className = "suno-candidate";
      const title = node("strong", `候选 ${clip.position === 1 ? "A" : "B"} · ${clip.title || row.form.title}`);
      const states = [clipStates[clip.state],clip.download ? downloadNames[clip.download] : "",
        clip.state === "complete" && !clip.download ? "未检查免费 MP3" : ""].filter(Boolean);
      section.append(title,node("small",states.join(" · ")));
      if (clip.version_id)
        section.append(node("small", "版本 " + clip.version_id, {className:"suno-version"}));
      const actions = node("div","",{className:"suno-actions"});
      if (clip.version) actions.append(button("打开工程音轨",()=>void openVersion(row.song,clip.version),
        {title:"播放已保存的本机音频"}));
      if (clip.song_url || clip.song_page) {
        const href = clip.song_url || clip.song_page;
        const link = node("a",clip.song_url?"官方试听":"打开 Suno 曲目",{href,target:"_blank",rel:"noopener noreferrer"});
        if (navigation?.openOfficial && navigation.canOpenOfficial?.()) link.onclick = event => {
          event.preventDefault();
          void navigation.openOfficial(href).catch(()=>out("当前宿主未打开官方网页。"));
        };
        actions.append(link);
      }
      if (clip.state === "complete") {
        if (!clip.version) actions.append(button("导入本机音频",
          ()=>chooseLocal("suno_local_mix",{clip:clip.id}),{disabled:!!busyWith(),
            title:"选择已合法取得的此候选音频"}));
        const selected = row.selected === clip.id;
        const select = button(selected?"已选中":"选择此候选",()=>{closeConfirm();void invoke("suno_select",{clip:clip.id});},
          {disabled:!!busyWith()});
        select.dataset.sunoFocus = clip.id;
        select.setAttribute("aria-pressed",String(selected));
        actions.append(select);
      }
      section.append(actions);
      return section;
    }));
    const focus = active && [...area.querySelectorAll("button")].find(b=>b.dataset.sunoFocus===active&&!b.disabled);
    if (focus) focus.focus({preventScroll:true});
  }

  function paintSplit(row) {
    const selected = row.clips[row.selected];
    const mode = $("suno-split-mode").value;
    const split = row.splits[row.selected]?.[mode];
    $("suno-split").hidden = selected?.state !== "complete";
    $("suno-split-start").hidden = Boolean(split?.group || split?.state === "submit_unknown");
    $("suno-split-refresh").hidden = !split?.group;
    $("suno-split-files").hidden = !split?.stems?.some(stem=>stem.state==="complete"&&!stem.attempt&&
      stem.download!=="requires_credit");
    $("suno-split-status").textContent = splitStates[split?.state] || "";
    const results = [];
    for (const take of [1,2]) {
      const stems = split?.stems?.filter(stem=>stem.take === take) ?? [];
      if (!stems.length) continue;
      const title = node("strong","分轨 Take "+take);
      const list = node("ul","");
      list.append(...stems.map(stem=>{
        const line=node("li",stem.part + " · " +
          (stem.attempt ? "本机已保存" : downloadNames[stem.download] || clipStates[stem.state] || ""));
        if (!stem.attempt && stem.state === "complete") {
          line.append(button("导入本机音频",()=>chooseLocal("suno_split_local_file",
            {clip:selected.id,mode,group:split.group,stem_clip:stem.clip,take}),
            {disabled:!!busyWith(), title:`选择已合法取得的 Take ${take} · ${stem.part} 音频`}));
        }
        return line;
      }));
      results.push(title,list);
      if (split.versions?.[take]) results.push(button("打开分轨 Take "+take,()=>void openVersion(row.song,split.versions[take])));
    }
    $("suno-split-results").replaceChildren(...results);
  }

  function render(row,{updateForm=false}={}) {
    if (!row) return;
    const before = data;
    data = row;
    if (updateForm || !dirty && (!before || before.revision !== row.revision)) writeFields(row);
    const locked = row.state !== "draft";
    $("suno-draft-editor").hidden = row.archived === true;
    if (locked && before?.state === "draft") $("suno-draft-editor").open = false;
    const working = Boolean(busyWith());
    for (const key of [...fields,...settings]) $("suno-"+key).disabled = locked || working;
    $("suno-save").disabled = $("suno-review").disabled = locked || working;
    $("suno-account").hidden = locked;
    $("suno-account").disabled = working;
    $("suno-account").textContent = row.account ? "已核对 @"+row.account : "核对 Suno 账号";
    $("suno-generate").hidden = locked;
    $("suno-generate").disabled = working || !row.account;
    $("suno-refresh").hidden = row.archived || row.state !== "submitted";
    $("suno-free").hidden = !Object.values(row.clips).some(clip=>clip.state==="complete"&&clip.download!=="ready"&&clip.download!=="requires_credit");
    for (const id of ["suno-refresh","suno-free","suno-split-start","suno-split-refresh","suno-split-files"])
      $(id).disabled = working;
    out(row.reason ? (reasons[row.reason] || ("原请求状态已保留 · "+row.reason)) :
      working ? "正在处理原任务…" : row.state === "submit_unknown" ? "Suno 提交结果与费用未知 · 原请求已保留" :
      !locked && row.reviewed ? "Skill 制作稿已回填，可审阅和调整。" : reviewPending ? "已交给当前 Codex 对话，等待制作稿实际回填。" : "");
    $("suno-candidates").hidden = row.archived === true;
    if (!row.archived) paintCandidates(row);
    paintSplit(row);
  }

  function watch() {
    clearTimeout(timer);
    if (!target || panel.hidden || $("track-analysis").hidden || document.hidden || studio.closest("#wbMusic").hidden) return;
    const canRefresh = () => refreshBudget > 0 && data?.state === "submitted" &&
      Object.values(data.clips).some(clip=>["pending","streaming"].includes(clip.state));
    if (data?.activity || reviewPending || canRefresh()) {
      timer = setTimeout(async () => {
        try {
          const next = await rpc("suno_draft");
          if (!next) return;
          if (next.reviewed) finishReview();
          render(next);
          if (!next.activity && canRefresh() && !busy) {
            refreshBudget--;
            void invoke("suno_refresh");
          } else watch();
        } catch { out("本机状态暂时不可读，可重开原任务。"); }
      }, reviewPending ? 2500 : data?.activity ? 750 : 4000);
    }
  }

  async function act(action, extra={}) {
    const tag = target;
    if (!tag || busyWith()) return null;
    busy = true;
    try {
      const next = await rpc(action,{draft_id:data.id,...extra},tag);
      if (tag !== target || !next) return null;
      return next;
    } catch (error) {
      if (tag === target) out(reasons[error.message] || "原操作未获确认，请先核对原状态。");
      return null;
    } finally {
      if (tag === target) busy = false;
    }
  }

  async function invoke(action, extra={}) {
    const next = await act(action,extra);
    if (next) {
      if (action === "suno_generate") refreshBudget = 16;
      render(next);
      watch();
    }
    return next;
  }

  async function save() {
    if (!data || data.activity) return null;
    if (!dirty && data.revision) return data;
    const form = {...getFields(),settings:getSettings()};
    if (!form.singing_lyrics.trim() && form.lyrics.trim()) form.singing_lyrics = form.lyrics;
    const next = await act("suno_save",{revision:stamp,form});
    if (next) render(next,{updateForm:true});
    return next;
  }

  for (const key of [...fields,...settings]) $("suno-"+key).oninput = ()=>{ dirty=true; closeConfirm(); };
  $("suno-save").onclick = async () => {if (await save()) out("制作稿已保存。");};
  $("suno-review").onclick = async () => {
    const tag = target;
    const current = await save();
    if (!current || tag !== target) return;
    try {
      if (!navigation?.canStartProduction?.()) throw Error();
      await navigation.reviewSuno({...tag,draft_id:current.id});
      if (tag !== target) return;
      reviewPending = true;
      render(current);
      watch();
    } catch {
      if (tag !== target) return;
      const copy = $("suno-handoff");
      copy.value = navigation?.sunoReviewText?.({...tag,draft_id:current.id}) ||
        "$wechat-ecosystem:lunify-music-production " + JSON.stringify({action:"studio_suno_review",...tag,draft_id:current.id});
      copy.hidden = false;
      copy.focus();
      copy.select();
      out("此宿主未确认交接，可复制到当前 Codex 对话。");
    }
  };
  $("suno-account").onclick = async () => { if (await save()) void invoke("suno_account"); };
  $("suno-generate").onclick = async event => {
    const trigger = event.currentTarget;
    const current = await save();
    if (!current) return;
    if (!["title","lyrics","style","singing_lyrics"].every(key=>current.form[key].trim())) {
      out(reasons.music_suno_form_incomplete);
      return;
    }
    confirm(trigger,`用 @${current.account} 生成《${current.form.title}》？`,
      "按制作稿提交一轮 Custom，通常返回两个候选，使用该账号的生成额度。参考轨音频留在本机。",
      ()=>void invoke("suno_generate",{revision:current.revision,account:current.account,confirm:true}));
  };
  $("suno-confirm-no").onclick = closeConfirm;
  $("suno-confirm").onkeydown = event => {
    if (event.key === "Escape") {event.preventDefault();event.stopPropagation();closeConfirm();}
  };
  $("suno-confirm-yes").onclick = ()=>{const run=confirmation?.run;closeConfirm();run?.();};
  $("suno-refresh").onclick = ()=>void invoke("suno_refresh");
  $("suno-free").onclick = ()=>void invoke("suno_free_files");
  $("suno-split-mode").onchange = ()=>{ closeConfirm(); if(data) paintSplit(data); };
  $("suno-split-start").onclick = event => {
    const clip = data.clips[data.selected];
    if (!clip) return;
    const mode = $("suno-split-mode").value;
    const label = mode === "two" ? "人声与伴奏 · 两组共 10 生成额度" : "十二类分轨 · 两组共 50 生成额度";
    const source = data.archived ? `${studio.version?.name || "当前版本"} · @${data.account}` :
      `候选 ${clip.position === 1 ? "A" : "B"}`;
    confirm(event.currentTarget,`为${data.archived ? " " : ""}${source} 分轨？`,
      label+"。分轨文件只查官方免费下载，也可导入已合法取得的本机音频。",
      ()=>void invoke("suno_split",{clip:clip.id,mode,confirm:true}));
  };
  $("suno-split-refresh").onclick = ()=>void invoke("suno_split_refresh",{clip:data.selected,mode:$("suno-split-mode").value});
  $("suno-split-files").onclick = ()=>void invoke("suno_split_files",{clip:data.selected,mode:$("suno-split-mode").value});

  function clear() {
    target = data = localTarget = null;
    dirty = busy = false;
    refreshBudget = 0;
    panel.hidden = true;
    clearTimeout(timer);
    closeConfirm();
    finishReview();
  }
  return {clear, async attach(reference,expand=false) {
    const key = {project:reference.project,song:reference.song,version:reference.version};
    if (reference.asset) key.asset = reference.asset;
    if (target && key.asset === target.asset && Object.keys(key).every(field=>key[field]===target[field]) && data) {
      if (expand) {panel.hidden=false;watch();}
      return;
    }
    clear();
    target = key;
    panel.setAttribute("aria-label",key.asset ? "新歌制作" : "原候选分轨");
    $("suno-draft-editor").hidden = $("suno-split").hidden = $("suno-candidates").hidden = !key.asset;
    for (const id of ["suno-account","suno-generate","suno-refresh","suno-free"]) $(id).hidden = true;
    out("");
    try {
      const next = await rpc("suno_draft");
      if (!next) return;
      panel.hidden = !expand && !next.revision;
      $("suno-draft-editor").open = next.state === "draft";
      render(next,{updateForm:true});
      watch();
    } catch (error) {
      if (key === target && expand) {
        panel.hidden=false;
        out(reasons[error.message] || (key.asset ? "参考轨分析尚未可用。" : "原候选暂时不可读。"));
      }
    }
  }};
}
