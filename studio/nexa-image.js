/* nexa-image.js - 그림 넣기의 공용 기준(슬라이드 · 시트 · 페이지가 같은 함수를 쓴다).
 *
 * 들어오는 길(파일 고르기 · 끌어다 놓기 · 붙여넣기)에서 그림 파일을 골라내고, 읽어서 크기를 재고, 서버(POST /api/image → 작업 공간 assets/images/)에 올린다.
 * 어디에 어떤 모양으로 놓을지(슬라이드 요소 · 시트 그림 · 페이지 블록/개체)는 편집기가 정한다 - 여기는 "파일 → {src, 원래 크기}" 까지.
 *
 *   NexaImage.files(src[, accept])   DataTransfer(붙여넣기·끌어다 놓기) · FileList · 배열에서 그림 파일만
 *   NexaImage.hasText(dt)            클립보드에 글도 같이 있는가(글이 있으면 글 붙여넣기가 먼저인 화면이 있다)
 *   NexaImage.upload(api, file)      → {ok, src, nw, nh, name} | {ok: false, error}
 *   NexaImage.fit(nw, nh, maxW, maxH[, min])  → [w, h] 비율을 지켜 상자 안으로(키우지는 않는다)
 *   NexaImage.pick({accept, multiple})        파일 고르기 창 → Promise<File[]>
 *   NexaImage.bindDrop(el, {onFiles, accept}) 그 요소에 그림 파일을 끌어다 놓으면 onFiles(files, event)
 */
(function (root) {
  "use strict";
  const EXT = { "image/png": "png", "image/jpeg": "jpg", "image/gif": "gif", "image/webp": "webp", "image/svg+xml": "svg" };
  const ALL = Object.keys(EXT);  // 서버(IMAGE_TYPES)가 받는 형식
  const WORD = ["image/png", "image/jpeg", "image/gif"];  // Word·Excel 로 내보낼 수 있는 형식(페이지 · 시트 가져오기와 같은 범위)

  /** 그림 파일만 골라낸다. accept = 받을 MIME 목록(없으면 서버가 받는 전부). 붙여넣기는 items 에만 들어 있는 브라우저가 있어 items 를 먼저 본다 */
  function files(src, accept) {
    const ok = (f) => f && f.size && (accept || ALL).includes(f.type || "");
    const out = [];
    if (!src) return out;
    if (src.items && src.items.length && typeof src.getData === "function") {
      for (const it of src.items) if (it.kind === "file" && /^image\//.test(it.type || "")) { const f = it.getAsFile(); if (ok(f)) out.push(f); }
      if (out.length) return out;
    }
    const list = src.files ? src.files : src;
    for (const f of Array.from(list.length != null ? list : [])) if (ok(f)) out.push(f);
    return out;
  }
  /** 그림 형식이지만 accept 에 없는 파일이 있는가(거절 안내용) */
  function rejected(src, accept) { return files(src, ALL).length > files(src, accept).length || (!!src && !!src.files && Array.from(src.files).some((f) => /^image\//.test(f.type || "") && !ALL.includes(f.type))); }
  function hasText(dt) { try { return !!(dt && dt.getData && dt.getData("text/plain")); } catch (e) { return false; } }
  /** 올릴 이름 - 붙여넣은 그림은 이름이 없거나 모두 image.png 라 시각을 붙인다 */
  function nameOf(f) {
    const ext = EXT[f.type] || "png";
    if (f.name && f.name !== "image.png") return f.name;
    const d = new Date(), p = (n) => String(n).padStart(2, "0");
    return `clip-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}.${ext}`;
  }
  function read(f) {
    return new Promise((res) => { const fr = new FileReader(); fr.onload = () => res(String(fr.result)); fr.onerror = () => res(null); fr.readAsDataURL(f); });
  }
  function size(dataUrl) {
    return new Promise((res) => { const im = new Image(); im.onload = () => res([im.naturalWidth || 0, im.naturalHeight || 0]); im.onerror = () => res([0, 0]); im.src = dataUrl; });
  }
  /** 파일을 읽어 크기를 재고 서버에 올린다. api = 편집기의 api(method, url, body) → {ok, status, data} */
  async function upload(api, f) {
    const dataUrl = await read(f);
    if (!dataUrl) return { ok: false, error: "파일을 읽지 못했습니다" };
    const [nw, nh] = await size(dataUrl), name = nameOf(f);
    const r = await api("POST", "/api/image", { name, type: f.type, data: dataUrl.split(",")[1] || "" });
    if (!r.ok || !r.data || !r.data.src) return { ok: false, error: (r.data && r.data.error) || String(r.status || "오류") };
    return { ok: true, src: r.data.src, nw, nh, name: r.data.name || name };
  }
  function fit(nw, nh, maxW, maxH, min) {
    const w0 = nw > 0 ? nw : maxW, h0 = nh > 0 ? nh : maxH, k = Math.min(1, maxW / w0, maxH / h0), m = min || 1;
    return [Math.max(m, Math.round(w0 * k)), Math.max(m, Math.round(h0 * k))];
  }
  function pick(o) {
    o = o || {};
    return new Promise((res) => {
      const doc = root.document, inp = doc.createElement("input");
      inp.type = "file"; inp.accept = (o.accept || ALL).join(","); inp.multiple = !!o.multiple; inp.style.display = "none";
      inp.onchange = () => { const fs = files(inp, o.accept); inp.remove(); res(fs); };
      doc.body.appendChild(inp); inp.click();
    });
  }
  /** 그 요소에 파일을 끌어다 놓기 - 그림 파일이 있을 때만 받는다(글 끌기 등은 그대로 둔다) */
  function bindDrop(el, o) {
    const isFiles = (e) => !!e.dataTransfer && Array.from(e.dataTransfer.types || []).includes("Files");
    el.addEventListener("dragover", (e) => { if (isFiles(e)) { e.preventDefault(); e.dataTransfer.dropEffect = "copy"; } });
    el.addEventListener("drop", (e) => {
      if (!isFiles(e)) return;
      e.preventDefault(); e.stopPropagation();
      o.onFiles(files(e.dataTransfer, o.accept), e, rejected(e.dataTransfer, o.accept));
    }, true);
  }
  root.NexaImage = { ALL, WORD, EXT, files, rejected, hasText, nameOf, upload, fit, pick, bindDrop };
})(typeof window !== "undefined" ? window : globalThis);
