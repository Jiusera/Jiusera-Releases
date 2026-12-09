const chunkSize = 384 * 1024;
const maxSize = 128 * 1024 * 1024;

export const importPicker = `<button id="track-import" type="button">导入音频</button>
  <input id="track-import-file" type="file" accept=".mp3,.wav,audio/mpeg,audio/wav" multiple hidden>`;

export const analysisPanel = `<section id="track-analysis" aria-label="音轨分析" hidden>
  <strong id="track-analysis-name"></strong>
  <p id="track-analysis-status" role="status">从轨头选择要分析的音轨。</p>
  <button id="track-analysis-settings" type="button" hidden>打开方舟连接设置</button>
  <button id="track-analysis-resume" type="button" hidden>继续查原分析</button>
  <p id="track-analysis-summary" hidden></p>
  <ul id="track-analysis-details" hidden></ul>
  <ol id="track-analysis-moments" aria-label="原音时间点" hidden></ol>
  <audio id="track-analysis-source" controls preload="none" aria-label="试听原音" hidden></audio>
  <button id="track-analysis-suno" type="button" hidden>整理成 Suno 提示词</button>
  <section id="track-analysis-prompt" hidden>
    <label>Style<textarea id="track-analysis-style" rows="4"></textarea></label>
    <label>编排提示词<textarea id="track-analysis-arrangement" rows="5"></textarea></label>
    <button id="track-analysis-copy" type="button">复制提示词</button>
  </section>
</section>`;

const messages = {
  key_required: "当前方舟连接不可用。请检查北京区域的现有连接，然后再点分析。",
  rejected: "方舟拒绝了这次分析，请检查 API Key、模型开通状态或额度。",
  upload_unknown: "方舟文件上传结果未知。为避免重复上传，保留本次记录。",
  submit_unknown: "模型提交结果未知。为避免重复计费，保留本次记录。",
  file_processing: "方舟仍在处理原音。",
  file_ready: "原文件已上传，可继续之前的分析。",
  response_pending: "方舟尚未返回最终结果。",
  failed: "这次音轨分析未完成。",
};

const importErrors = {
  track_import_format: "请选择 MP3 或 WAV。",
  track_import_size: "每个音频可导入至多 128 MB。",
  track_import_duration: "音轨不能超过 20 分钟。",
  track_import_invalid: "无法读取这个音频文件。",
  track_import_engine: "本机音频工具不可用。",
  track_import_full: "此项目的导入曲目已经达到上限。",
};

export function mountTrackAnalysis(studio, call, readCatalog, readMedia) {
  const $ = studio.$;
  const input = $("track-import-file");
  const area = studio.shadowRoot.querySelector(".editor");
  const audio = $("track-analysis-source");
  let selection, timer, sourceURL, sourceRequest, importing;
  const matches = item => item === selection && studio.project?.id === item.project &&
    studio.song?.id === item.song && studio.version?.id === item.version;
  const parts = ["summary", "details", "moments", "suno", "prompt", "source", "settings", "resume"];
  const hide = part => { $("track-analysis-" + part).hidden = true; };
  const clear = () => {
    selection = null;
    clearTimeout(timer);
    sourceRequest?.abort();
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
    if (sourceURL) URL.revokeObjectURL(sourceURL);
    sourceURL = null;
    for (const part of parts) hide(part);
    $("track-analysis-name").textContent = "";
    $("track-analysis-status").textContent = "从轨头选择要分析的音轨。";
  };

  async function importFiles(files) {
    if (importing || studio.imw.enabled()) return;
    const project = studio.project?.id;
    if (!project) {
      studio.status("请先关联一个本地项目。");
      return;
    }
    importing = true;
    $("track-import").disabled = true;
    $("track-import-more").disabled = true;
    let last;
    const errors = [];
    try {
      for (const file of files) {
        try {
          if (!/\.(mp3|wav)$/i.test(file.name)) throw Error("track_import_format");
          if (file.size < 1 || file.size > maxSize) throw Error("track_import_size");
          const args = {project, import_id: crypto.randomUUID().replaceAll("-", ""), name: file.name, size: file.size};
          for (let offset = 0; offset < file.size;) {
            if (studio.project?.id === project) studio.status(`正在导入 ${file.name} · ${Math.floor(100 * offset / file.size)}%`);
            const data = new Uint8Array(await file.slice(offset, offset + chunkSize).arrayBuffer());
            const encoded = typeof data.toBase64 === "function" ? data.toBase64() :
              btoa(Array.from(data, value => String.fromCharCode(value)).join(""));
            const reply = await call({action: "track_import_chunk", ...args, offset, bytes: encoded});
            if (reply.error || reply.offset !== offset + data.length) throw Error(reply.error);
            offset = reply.offset;
          }
          const reply = await call({action: "track_import_commit", ...args});
          if (reply.state !== "ready") throw Error(reply.error);
          last = reply;
        } catch (error) {
          errors.push(importErrors[error.message] || "本机未确认导入。");
        }
      }
      if (last) {
        studio.projects = await readCatalog();
        studio.projectOptions();
        if (studio.project?.id === project) await studio.change(project, last.song, last.version, true);
      }
    } catch {
      errors.push("导入记录已保存，刷新项目歌单可重新读取。");
    } finally {
      importing = false;
      $("track-import").disabled = false;
      $("track-import-more").disabled = false;
      if (errors.length && studio.project?.id === project) studio.status([...new Set(errors)].join(" "));
    }
  }

  for (const id of ["track-import", "track-import-more"]) $(id).onclick = () => input.click();
  input.onchange = () => {
    const files = [...input.files];
    input.value = "";
    void importFiles(files);
  };
  const dropFiles = event => !studio.imw.enabled() && event.dataTransfer?.types.includes("Files");
  area.addEventListener("dragover", event => {
    if (!dropFiles(event)) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "copy";
    area.dataset.audioDrop = "";
  });
  area.addEventListener("dragleave", event => {
    if (!area.contains(event.relatedTarget)) delete area.dataset.audioDrop;
  });
  area.addEventListener("drop", event => {
    if (!dropFiles(event)) return;
    event.preventDefault();
    delete area.dataset.audioDrop;
    void importFiles([...event.dataTransfer.files]);
  });

  async function listen(item, seconds) {
    if (!matches(item)) return;
    const clip = studio.clips(item.track).find(clip => seconds >= clip.sourceIn && seconds < clip.sourceIn + clip.duration);
    if (clip) studio.seek(clip.start + seconds - clip.sourceIn);
    // Always audition the original source, independently of edit cuts and other tracks.
    studio.pause();
    let controller;
    try {
      if (!sourceURL) {
        sourceRequest?.abort();
        controller = new AbortController();
        sourceRequest = controller;
        const response = await readMedia(item.track.url, {signal: controller.signal});
        if (!response.ok) throw Error();
        const blob = await response.blob();
        if (!matches(item) || controller.signal.aborted) return;
        if (sourceURL) URL.revokeObjectURL(sourceURL);
        sourceURL = URL.createObjectURL(blob);
        audio.src = sourceURL;
      }
      audio.hidden = false;
      audio.currentTime = seconds;
      await audio.play();
    } catch {
      if (matches(item) && !controller?.signal.aborted) {
        $("track-analysis-status").textContent = sourceURL
          ? "如果浏览器未自动播放，请点原音播放器。" : "当前无法读取本机原音。";
      }
    }
  }

  function paint(item, reply) {
    const status = $("track-analysis-status");
    const message = (messages[reply.state] || "无法读取本次分析。");
    if (reply.state === "running") {
      status.textContent = ({
        upload_unknown: "正在发送本轨原音到火山方舟…",
        file_processing: "方舟正在处理原音…",
        file_ready: "原音已就绪，正在请求分析…",
        submit_unknown: "Seed 2.1 Lite 正在分析原音…",
        response_pending: "正在读回方舟结果…",
      })[reply.phase] || "正在准备本轨原音…";
      return;
    }
    status.textContent = reply.state === "ready" ? "Seed 2.1 Lite · 时间点为模型估计" : message;
    if (reply.reason === "connection_changed") status.textContent += " 请恢复原方舟连接后再查。";
    if (reply.http_status) status.textContent += " HTTP " + reply.http_status;
    $("track-analysis-settings").hidden = !["key_required", "rejected"].includes(reply.state);
    $("track-analysis-resume").hidden = !["file_processing", "file_ready", "response_pending"].includes(reply.state);
    const output = reply.analysis;
    if (!output) return;
    const summary = $("track-analysis-summary");
    summary.hidden = false;
    summary.textContent = output.summary;
    const details = $("track-analysis-details");
    details.replaceChildren(...output.details.map(detail => Object.assign(document.createElement("li"), {textContent: detail})));
    details.hidden = !details.children.length;
    const moments = $("track-analysis-moments");
    moments.replaceChildren(...output.moments.map(point => {
      const row = document.createElement("li");
      const label = document.createElement("button");
      label.type = "button";
      label.textContent = `${Math.floor(point.seconds / 60)}:${String(Math.floor(point.seconds % 60)).padStart(2, "0")}`;
      label.setAttribute("aria-label", `试听原音 ${point.seconds} 秒`);
      label.onclick = () => void listen(item, point.seconds);
      row.append(label, Object.assign(document.createElement("span"), {textContent: point.text}));
      return row;
    }));
    moments.hidden = !moments.children.length;
    $("track-analysis-suno").hidden = false;
    $("track-analysis-suno").onclick = () => {
      const section = $("track-analysis-prompt");
      if (section.hidden) {
        $("track-analysis-style").value = output.style;
        $("track-analysis-arrangement").value = output.arrangement;
      }
      section.hidden = false;
      $("track-analysis-style").focus();
    };
  }

  async function read(item, action) {
    clearTimeout(timer);
    timer = null;
    if (!matches(item)) return;
    const {project, song, version, asset} = item;
    const reply = await call({action, project, song, version, asset}).catch(() => ({}));
    if (!matches(item)) return;
    item.state = reply.state;
    paint(item, reply);
    if (reply.state === "running") timer = setTimeout(() => void read(item, "track_analysis_status"), 800);
  }
  $("track-analysis-settings").onclick = () => studio.analysisSettings?.();
  $("track-analysis-resume").onclick = () => {
    if (selection) void read(selection, "track_analysis_start");
  };
  $("track-analysis-copy").onclick = async () => {
    const style = $("track-analysis-style");
    try {
      await navigator.clipboard.writeText(`Style\n${style.value}\n\n${$("track-analysis-arrangement").value}`);
      $("track-analysis-status").textContent = "提示词已复制";
    } catch {
      style.focus();
      style.select();
      $("track-analysis-status").textContent = "剪贴板不可用，可选择文本手动复制。";
    }
  };

  return {clear, open(track) {
    if (selection && matches(selection) && selection.asset === track.id) {
      studio.showInspector("analysis");
      if (!timer && ["key_required", "idle"].includes(selection.state)) void read(selection, "track_analysis_start");
    } else {
      clear();
      selection = {project: studio.project.id, song: studio.song.id, version: studio.version.id, asset: track.id, track};
      $("track-analysis-name").textContent = track.name;
      $("track-analysis-status").textContent = "正在准备本轨原音…";
      studio.showInspector("analysis");
      void read(selection, "track_analysis_start");
    }
    if (matchMedia("(max-width: 680px)").matches) studio.drawer(true);
  }, pause() {audio.pause();}};
}
