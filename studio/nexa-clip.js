/* nexa-slide 개체 클립보드 공용(세 편집기 - 슬라이드 · 페이지 · 시트). 개체 복사 · 붙여넣기 배선은 nexa-objects.js attach 가 하고, 여기는 그 밑의 규칙:
     ① 시스템 클립보드에 올리는 형식 - text/plain = 개체의 실제 글(글 상자 글 · 표는 탭 구분 · 그림은 대체 글) · text/html = 그 내용(표 · 문단 · <img>) + 표식 `data-nexa-clip="<id>"`
        (전에는 text/plain 에 `[nexa 개체 N개 · …]` 표식 글만 올려 다른 프로그램에 붙이면 그 글이 나왔다)
     ② 복사한 것의 보관 - 같은 주소(origin)의 localStorage 한 칸(KEY). 편집기 셋이 다른 HTML 문서여도, 다른 탭이어도, 새로 고친 뒤에도 읽는다
        (전에는 그 화면의 변수에만 있어 슬라이드 → 페이지 · 시트로는 붙일 수 없었다)
     ③ 화면 사이 공용 모형(portable) - 화면마다 개체 모형이 다르다(슬라이드 px · 요소 / 페이지 mm · 개체 · 블록 / 시트 셀 기준 px). 복사하는 화면이 공용 모형으로도 적어 두고
        받는 화면이 제 모형으로 바꾼다. 공용 모형의 길이 단위 = px(96dpi) · 색 = #RRGGBB(토큰은 복사하는 쪽이 푼다):
          { kind: "image", x, y, w, h, src, url, crop?, opacity?, alt? }
          { kind: "shape", x, y, w, h, shape: rect|round|ellipse|line|arrow, fill?, line?: {c, w, dash}|null, flip?, head?, text?, size?(pt), bold?, color?, align? }
          { kind: "text",  x, y, w, h, text, size?(pt), bold?, color?, align? }
          { kind: "table", x, y, w, h, rows: [[글, …], …] }
          { kind: "other", x, y, w, h, label }   - 바꿀 수 없는 종류(차트 · 아이콘 …) - 받는 화면이 건너뛰고 알린다(그림으로 붙이기는 PNG 단계에서)
        x · y 는 고른 것들의 묶음 상자 왼쪽 위에서 잰다(여럿을 복사해도 서로의 자리가 남는다)
     ④ 그림으로도 올리기 - 복사할 때 image/png 를 같이 올려 Word · PowerPoint · 메일에 그림으로 붙게 한다(공용 배선이 ClipboardItem 으로 씀 - https 또는 localhost 에서만).
        그림은 화면이 준 것(o.png - 슬라이드는 서버가 헤드리스 Chrome 으로 찍음)을 쓰고, 없으면 공용 모형을 canvas 에 그린다(draw). 끄기 = localStorage nexa-clipPng = "0"
   NexaClip.put(rec) · get() · match(dataTransfer) → rec | null · newId() · plain(list) · html(id, list) · bounds(list) · fit(list, maxW, maxH) → 배율 · localize(list, rec, api) → 그림을 이 작업 공간으로
           · pngOn() · draw(list) → Promise<Blob|null> · cropPng(blob, w, h)
     ⑤ 밖에서 온 것 - asText()(Ctrl+Shift+V 인가) · htmlGrid(html) · tsvGrid(글) → 글 격자 · special({pasteAs, toast})(Ctrl+Alt+V 골라 붙여넣기 - 개체/표 · 그림 · 글) */
(function (root) {
  "use strict";
  const KEY = "nexa-clip", PX_MM = 25.4 / 96, PT_PX = 96 / 72;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const newId = () => Math.random().toString(36).slice(2, 10).padEnd(6, "0");
  const WS = () => { try { return (root.location.pathname.match(/^\/w\/[^/]+/) || [""])[0]; } catch (e) { return ""; } };  // 작업 공간(허브 중계 주소의 /w/<id> · 직접 열면 빈 글)

  /** 복사한 것을 보관한다 - rec = { id, kind(복사한 화면: slide | page | sheet), ws, data(그 화면의 원본 사본), portable, plain, t } */
  function put(rec) { try { root.localStorage.setItem(KEY, JSON.stringify(rec)); return true; } catch (e) { return false; } }  // 용량 초과 · 사생활 보호 모드 - 그 화면 안 붙여넣기는 된다(attach 의 CLIP)
  function get() { try { return JSON.parse(root.localStorage.getItem(KEY) || "null"); } catch (e) { return null; } }
  const norm = (s) => String(s || "").replace(/\r\n?/g, "\n").replace(/\s+$/, "");
  /** 붙여넣기로 들어온 것이 nexa 개체 복사인가 → 보관한 rec | null. HTML 의 표식(id)을 먼저 보고, HTML 이 없으면(브라우저가 지웠거나 '서식 없이 붙여넣기') 글이 보관한 글과 같은지 본다 */
  const MARK = /data-nexa-clip="([a-z0-9]{4,12})"/, DAY = 12 * 3600 * 1000;
  /** 붙여넣기로 들어온 HTML 의 표식(id) | "" */
  function idOf(dt) { try { const m = MARK.exec((dt && dt.getData("text/html")) || ""); return m ? m[1] : ""; } catch (e) { return ""; } }
  function match(dt, loose) {
    const rec = get(); if (!rec || !dt) return null;
    let html = ""; try { html = dt.getData("text/html") || ""; } catch (e) { html = ""; }
    const m = MARK.exec(html);
    if (m) return m[1] === rec.id ? rec : null;
    if (html && !loose) return null;  // 다른 곳에서 복사한 HTML(loose = 시스템 클립보드를 직접 읽은 것 - 브라우저가 HTML 을 다듬으며 표식을 지웠을 수 있어 글로도 견준다)
    if (Date.now() - (+rec.t || 0) > DAY) return null;  // 글만 같은 것은 12시간 안의 복사일 때만(며칠 전 개체의 글과 우연히 같은 글을 개체로 붙이지 않게)
    let txt = ""; try { txt = dt.getData("text/plain") || ""; } catch (e) { txt = ""; }
    return rec.plain && norm(txt) === norm(rec.plain) ? rec : null;
  }
  /** 다른 화면에 넘기기 전에 공용 모형의 값을 다듬는다 - 색은 #RRGGBB 만(아니면 뺌 · 선 색은 기본) · 선 굵기 0~20pt · 글자 크기 4~200pt(받는 화면의 저장 검사에 걸리지 않게) */
  function clean(list) {
    const hex = (v) => (typeof v === "string" && /^#[0-9a-f]{6}$/i.test(v) ? v.toUpperCase() : typeof v === "string" && /^#[0-9a-f]{8}$/i.test(v) ? v.slice(0, 7).toUpperCase() : null);
    return (list || []).map((it) => {
      const o = { ...it };
      for (const k of ["fill", "color"]) { if (k in o) { const h = hex(o[k]); if (h) o[k] = h; else delete o[k]; } }
      if (o.line) o.line = { ...o.line, c: hex(o.line.c) || "#333333", w: Math.max(0, Math.min(20, typeof o.line.w === "number" && isFinite(o.line.w) ? o.line.w : 1)) };
      if ("size" in o) { if (typeof o.size === "number" && isFinite(o.size)) o.size = Math.max(4, Math.min(200, o.size)); else delete o.size; }
      return o;
    });
  }

  /** 공용 모형 → text/plain: 글은 그대로 · 표는 탭 구분 · 그림은 대체 글(없으면 뺌) */
  function plain(list) {
    return (list || []).map((it) => (it.kind === "table" ? (it.rows || []).map((r) => r.map((c) => String(c == null ? "" : c).replace(/[\t\n]/g, " ")).join("\t")).join("\n") : it.kind === "image" ? it.alt || "" : it.text || "")).filter(Boolean).join("\n");
  }
  /** 공용 모형 → text/html(다른 프로그램에 붙였을 때의 모양 - 표는 표 · 글은 문단 · 그림은 <img>) + 표식. id 가 붙여넣기에서 이 복사를 알아보는 열쇠다 */
  function html(id, list) {
    const paras = (t, st) => String(t).split("\n").map((ln) => `<p style="margin:0${st || ""}">${esc(ln) || "&nbsp;"}</p>`).join("");
    const css = (it) => `${it.size ? `;font-size:${it.size}pt` : ""}${it.bold ? ";font-weight:bold" : ""}${it.color ? `;color:${esc(it.color)}` : ""}${it.align ? `;text-align:${esc(it.align)}` : ""}`;
    const one = (it) => {
      if (it.kind === "table") return `<table border="1" cellspacing="0" cellpadding="4" style="border-collapse:collapse">${(it.rows || []).map((r) => `<tr>${r.map((c) => `<td>${esc(c).replace(/\n/g, "<br>")}</td>`).join("")}</tr>`).join("")}</table>`;
      if (it.kind === "image") return it.url ? `<img src="${esc(it.url)}" width="${Math.round(it.w)}" height="${Math.round(it.h)}" alt="${esc(it.alt || "")}">` : "";
      return it.text ? paras(it.text, css(it)) : "";
    };
    return `<div data-nexa-clip="${esc(id)}">${(list || []).map(one).join("")}</div>`;
  }

  /** 묶음 상자 { x, y, w, h } */
  function bounds(list) {
    if (!list || !list.length) return { x: 0, y: 0, w: 0, h: 0 };
    const x1 = Math.min(...list.map((it) => it.x)), y1 = Math.min(...list.map((it) => it.y));
    return { x: x1, y: y1, w: Math.max(...list.map((it) => it.x + it.w)) - x1, h: Math.max(...list.map((it) => it.y + it.h)) - y1 };
  }
  /** 받는 화면의 자리(maxW × maxH px)에 들어가게 줄이는 배율(키우지는 않는다) */
  function fit(list, maxW, maxH) { const b = bounds(list); return Math.min(1, b.w > 0 ? maxW / b.w : 1, b.h > 0 ? maxH / b.h : 1); }
  /** 다른 작업 공간에서 복사한 그림 - 그림 파일은 작업 공간마다 따로 있어 경로(src)를 그대로 쓸 수 없다. 받아서 이 작업 공간에 올리고 src 를 바꾼다(같은 작업 공간이면 그대로).
   *  올리지 못한 그림은 목록에서 뺀다 → { list, lost } */
  async function localize(list, rec, api) {
    if (!rec || rec.ws === WS() || !root.NexaImage) return { list: list || [], lost: 0 };
    const out = []; let lost = 0;
    for (const it of list || []) {
      if (it.kind !== "image") { out.push(it); continue; }
      try {
        const blob = await (await root.fetch(it.url)).blob(), name = String(it.src || "image.png").split("/").pop();
        const r = await root.NexaImage.upload(api, new root.File([blob], name, { type: blob.type || "image/png" }));
        if (r && r.ok) out.push({ ...it, src: r.src }); else lost++;
      } catch (e) { lost++; }
    }
    return { list: out, lost };
  }

  // ---------------------------------------------------------------- 그림(PNG)으로도 올리기
  /** 복사할 때 그림도 같이 올리는가 - 기본 켬. 끄기: localStorage nexa-clipPng = "0"(복사가 가벼워진다 - 서버가 화면을 찍지 않는다) */
  const pngOn = () => { try { return root.localStorage.getItem("nexa-clipPng") !== "0"; } catch (e) { return true; } };
  const loadImg = (url) => new Promise((res) => { if (!url) { res(null); return; } const im = new root.Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = url; });
  const toBlob = (cv) => new Promise((res) => { try { cv.toBlob((b) => res(b || null), "image/png"); } catch (e) { res(null); } });  // 다른 주소의 그림이 섞이면 canvas 가 오염되어 못 꺼낸다 → null
  /** 글을 폭에 맞춰 줄로 나눈다(낱말 단위 · 긴 낱말과 한글은 글자 단위) */
  function wrap(g, text, maxW) {
    const out = [];
    for (const para of String(text || "").split("\n")) {
      let line = "";
      for (const tok of para.match(/\s+|[^\s]/g) || []) {
        if (line && g.measureText(line + tok).width > maxW && tok.trim()) { out.push(line.replace(/\s+$/, "")); line = tok; } else line += tok;
      }
      out.push(line.replace(/\s+$/, ""));
    }
    return out;
  }
  function drawText(g, it, x, y, w, h, o) {
    const px = Math.max(6, (it.size || o.size) * PT_PX), lh = px * 1.4, pad = o.pad;
    g.font = `${it.bold || o.bold ? "bold " : ""}${px}px ${o.font}`; g.fillStyle = it.color || "#222222"; g.textBaseline = "middle";
    const lines = wrap(g, it.text, Math.max(8, w - pad * 2)), al = it.align || o.align, th = lines.length * lh;
    let ty = o.middle ? y + Math.max(pad, (h - th) / 2) : y + pad;
    g.save(); g.beginPath(); g.rect(x, y, Math.max(1, w), Math.max(1, Math.max(h, th + pad * 2))); g.clip();
    for (const ln of lines) {
      const lw = g.measureText(ln).width, tx = al === "center" ? x + (w - lw) / 2 : al === "right" ? x + w - pad - lw : x + pad;
      g.fillText(ln, tx, ty + lh / 2); ty += lh;
    }
    g.restore();
  }
  function drawShape(g, it, o) {
    const ln = it.line, sw = ln ? (typeof ln.w === "number" ? ln.w : 1) * PT_PX : 0, x = it.x, y = it.y, w = it.w, h = it.h;
    g.lineWidth = sw; g.strokeStyle = (ln && ln.c) || "#333333"; g.lineCap = "round"; g.lineJoin = "round";
    g.setLineDash(!ln || !sw ? [] : ln.dash === "dash" ? [sw * 4, sw * 3] : ln.dash === "dot" ? [sw, sw * 2] : []);
    if (it.shape === "line" || it.shape === "arrow") {
      const x1 = x, y1 = it.flip ? y + h : y, x2 = x + w, y2 = it.flip ? y : y + h;
      if (!sw) return;
      g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
      if (it.shape === "arrow") {  // 화살 머리 - page-render.js objectSvg 와 같은 꼴(길이 = 굵기 × 5)
        const a = Math.atan2(y2 - y1, x2 - x1), len = Math.max(2, sw * 5), wd = len * 0.4, hd = ["none", "start", "both"].includes(it.head) ? it.head : "end";
        const tip = (tx, ty, s) => { const bx = tx - s * len * Math.cos(a), by = ty - s * len * Math.sin(a); g.beginPath(); g.moveTo(tx, ty); g.lineTo(bx - wd * Math.sin(a), by + wd * Math.cos(a)); g.lineTo(bx + wd * Math.sin(a), by - wd * Math.cos(a)); g.closePath(); g.fillStyle = g.strokeStyle; g.fill(); };
        g.setLineDash([]);
        if (hd === "end" || hd === "both") tip(x2, y2, 1);
        if (hd === "start" || hd === "both") tip(x1, y1, -1);
      }
      return;
    }
    g.beginPath();
    if (it.shape === "ellipse") g.ellipse(x + w / 2, y + h / 2, Math.max(0, w / 2 - sw / 2), Math.max(0, h / 2 - sw / 2), 0, 0, Math.PI * 2);
    else { const r = it.shape === "round" ? Math.min(w, h) / 6 : 0, i = sw / 2; if (g.roundRect) g.roundRect(x + i, y + i, Math.max(0, w - sw), Math.max(0, h - sw), r); else g.rect(x + i, y + i, Math.max(0, w - sw), Math.max(0, h - sw)); }
    if (it.fill) { g.fillStyle = it.fill; g.fill(); }
    if (sw) g.stroke();
    if (it.text) drawText(g, it, x, y, w, h, { ...o, align: it.align || "center", middle: true });
  }
  /** 표 - rows 만 있으면 같은 너비 · 높이의 칸에 첫 행을 머리처럼. colW · rowH(px) 와 cells[행][열] = { b, i, c, bg, al, size(pt) } 를 주면 그 모양대로(시트 셀 범위) */
  function drawTable(g, it, o) {
    const rows = it.rows || [], n = rows.length, m = Math.max(1, ...rows.map((r) => r.length)); if (!n) return;
    const sum = (a) => a.reduce((s, v) => s + v, 0), plainLook = !it.cells;
    const cws = Array.isArray(it.colW) && it.colW.length === m && sum(it.colW) > 0 ? it.colW.map((v) => (v * it.w) / sum(it.colW)) : Array(m).fill(it.w / m);
    const rhs = Array.isArray(it.rowH) && it.rowH.length === n && sum(it.rowH) > 0 ? it.rowH.map((v) => (v * it.h) / sum(it.rowH)) : Array(n).fill(it.h / n);
    const xs = [it.x], ys = [it.y]; for (const v of cws) xs.push(xs[xs.length - 1] + v); for (const v of rhs) ys.push(ys[ys.length - 1] + v);
    g.fillStyle = "#ffffff"; g.fillRect(it.x, it.y, it.w, it.h);
    if (plainLook) { g.fillStyle = "#f0f0f0"; g.fillRect(it.x, it.y, it.w, rhs[0]); }  // 첫 행 = 머리
    rows.forEach((row, r) => row.forEach((cell, k) => {
      const st = (it.cells && it.cells[r] && it.cells[r][k]) || {}, w = cws[k], h = rhs[r]; if (w < 1 || h < 1) return;
      if (st.bg) { g.fillStyle = st.bg; g.fillRect(xs[k], ys[r], w, h); }
      const size = Math.max(6, Math.min(st.size || o.size, (h * 0.62) / PT_PX));
      g.save(); g.beginPath(); g.rect(xs[k], ys[r], w, h); g.clip();
      drawText(g, { text: String(cell == null ? "" : cell), size, bold: plainLook ? r === 0 : !!st.b, color: st.c, align: st.al }, xs[k], ys[r], w, h, { ...o, size, pad: 4, middle: true });
      g.restore();
    }));
    g.strokeStyle = plainLook ? "#999999" : "#c8c8c8"; g.lineWidth = 1; g.setLineDash([]);
    for (const y of ys) { g.beginPath(); g.moveTo(it.x, y); g.lineTo(it.x + it.w, y); g.stroke(); }
    for (const x of xs) { g.beginPath(); g.moveTo(x, it.y); g.lineTo(x, it.y + it.h); g.stroke(); }
  }
  /** 공용 모형을 canvas 에 그려 PNG 로(투명 바탕 · 2배) - 그림 · 도형 · 글 · 표. 화면 렌더를 찍은 그림이 없을 때(페이지 · 시트 개체 · 서버에 Chrome 이 없음 · 잘라내기)의 그림이다.
   *  other(차트 · 아이콘 …)는 그리지 않는다 → Promise<Blob | null> */
  async function draw(list, opt) {
    const use = (list || []).filter((it) => it.kind !== "other"); if (!use.length || !root.document) return null;
    const b = bounds(use), pad = 4, k = (opt && opt.scale) || 2, W = Math.ceil(b.w + pad * 2), H = Math.ceil(b.h + pad * 2);
    if (W < 1 || H < 1 || W * H * k * k > 40e6) return null;
    const cv = root.document.createElement("canvas"); cv.width = W * k; cv.height = H * k;
    const g = cv.getContext("2d"); if (!g) return null;
    let font = "sans-serif"; try { font = (opt && opt.font) || root.getComputedStyle(root.document.body).fontFamily || font; } catch (e) { /* 기본 */ }
    const o = { font, size: 12, pad: 6, align: "left", middle: false };
    g.scale(k, k); g.translate(pad - b.x, pad - b.y);
    for (const it of use) {
      g.save();
      if (it.kind === "image") { const im = await loadImg(it.url); if (im) { if (typeof it.opacity === "number") g.globalAlpha = Math.max(0, Math.min(1, it.opacity)); g.drawImage(im, it.x, it.y, it.w, it.h); } }
      else if (it.kind === "shape") drawShape(g, it, o);
      else if (it.kind === "table") drawTable(g, it, o);
      else drawText(g, it, it.x, it.y, it.w, it.h, o);
      g.restore();
    }
    return toBlob(cv);
  }
  let pngSeq = 0;
  // 그림을 기다리는 사이(슬라이드는 서버가 찍는 동안) 이 화면에서 다른 것을 복사하면 앞의 그림 쓰기를 버린다 - 새 복사를 옛 개체로 덮지 않게
  if (root.document && root.document.addEventListener) for (const ty of ["copy", "cut"]) root.document.addEventListener(ty, () => { pngSeq++; }, true);
  /** 글 · HTML 을 이미 올린 복사에 그림(image/png)을 더한다 - 같은 글 · HTML + 그림을 ClipboardItem 으로 한 번 더 쓴다. 사용자 입력(복사 키) 안에서 불러야 하고 https · localhost 에서만 된다.
   *  a = { html, plain, make() → Promise<Blob | null>, alive?() } - 그림을 못 만들었거나 그 사이 다른 것을 복사했으면(alive 가 false · 더 새 호출이 있음) 쓰지 않아 앞의 것이 그대로 남는다 → 시도했는가 */
  function writeWithPng(a) {
    const nc = root.navigator && root.navigator.clipboard, CI = root.ClipboardItem;
    if (!pngOn() || !nc || !nc.write || !CI || !root.Blob) return false;
    const seq = ++pngSeq;
    const png = Promise.resolve().then(a.make).then((b) => { if (!b) throw new Error("그림 없음"); if (seq !== pngSeq || (a.alive && !a.alive())) throw new Error("그 사이 다른 것을 복사"); return b; });
    png.catch(() => {});  // 아래 두 길이 각각 받는다 - 처리 안 된 거절 경고를 내지 않게
    const items = (p) => { const it = { "text/html": new root.Blob([a.html || ""], { type: "text/html" }), "image/png": p }; if (a.plain) it["text/plain"] = new root.Blob([a.plain], { type: "text/plain" }); return it; };
    const later = () => png.then((b) => nc.write([new CI(items(b))])).catch(() => {});  // ClipboardItem 이 Promise 를 받지 않는 브라우저 - 그림이 된 뒤에 쓴다
    try { nc.write([new CI(items(png))]).catch(later); } catch (err) { later(); }
    return true;
  }
  /** PNG(blob)에서 왼쪽 위 w × h(px)만 잘라낸다 - 서버가 찍은 화면(창 크기)에서 개체 상자만 남길 때 → Promise<Blob | null> */
  async function cropPng(blob, w, h) {
    if (!blob || !root.document) return null;
    const url = root.URL.createObjectURL(blob);
    try {
      const im = await loadImg(url); if (!im) return null;
      const cv = root.document.createElement("canvas"); cv.width = Math.max(1, Math.min(im.naturalWidth, Math.round(w))); cv.height = Math.max(1, Math.min(im.naturalHeight, Math.round(h)));
      cv.getContext("2d").drawImage(im, 0, 0);
      return await toBlob(cv);
    } finally { root.URL.revokeObjectURL(url); }
  }

  // ---------------------------------------------------------------- 밖에서 온 것 · 글로 붙여넣기 · 골라 붙여넣기
  let shiftAt = 0;  // 마지막으로 Ctrl+Shift+V 를 누른 때 - paste 이벤트에는 Shift 가 실리지 않는다
  if (root.document && root.document.addEventListener) root.document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.shiftKey && !e.altKey && (e.key === "v" || e.key === "V")) shiftAt = Date.now(); }, true);
  /** 지금 붙여넣기가 '글로 붙여넣기'(Ctrl+Shift+V)인가 - 화면의 붙여넣기 처리기가 묻는다(표 · 그림으로 받지 않고 글로) */
  const asText = (consume) => { const on = Date.now() - shiftAt < 1500; if (consume) shiftAt = 0; return on; };  // consume - 이 붙여넣기에서 쓰고 끝(다음 Ctrl+V 를 글로 오인하지 않게)
  /** HTML 안의 첫 표 → 글 격자 [[글, …], …](네모꼴 · 합친 칸은 왼쪽 위 칸에 글 · 나머지는 빈 글) | null. PowerPoint · Excel · Word · 웹의 표 복사가 이 꼴로 온다 */
  function htmlGrid(html) {
    if (!html || !/<table[\s>]/i.test(html) || !root.DOMParser) return null;
    let tb = null; try { tb = new root.DOMParser().parseFromString(html, "text/html").querySelector("table"); } catch (e) { tb = null; }
    if (!tb) return null;
    const text = (td) => { const k = td.cloneNode(true); for (const br of k.querySelectorAll("br")) br.replaceWith("\u0001"); return (k.textContent || "").replace(/[ \t\r\n\u00a0]+/g, " ").replace(/ ?\u0001 ?/g, "\n").trim(); };
    const rows = [];
    [...tb.rows].forEach((tr, r) => {
      rows[r] = rows[r] || []; let k = 0;
      for (const td of tr.cells) {
        while (rows[r][k] !== undefined) k++;
        const cs = Math.max(1, Math.min(200, +td.colSpan || 1)), rs = Math.max(1, Math.min(500, +td.rowSpan || 1)), t = text(td);
        for (let a = 0; a < rs; a++) for (let b = 0; b < cs; b++) { rows[r + a] = rows[r + a] || []; rows[r + a][k + b] = a || b ? "" : t; }
        k += cs;
      }
    });
    const m = Math.max(0, ...rows.map((r) => r.length)); if (!rows.length || !m) return null;
    return rows.map((r) => Array.from({ length: m }, (_, i) => (r[i] === undefined ? "" : r[i])));
  }
  /** 탭으로 나눈 글 → 글 격자 | null(탭이 없으면 표가 아니다) */
  function tsvGrid(text) {
    if (!text || !/\t/.test(text)) return null;
    const rows = String(text).replace(/\r\n?/g, "\n").replace(/\n+$/, "").split("\n").map((l) => l.split("\t")), m = Math.max(...rows.map((r) => r.length));
    return rows.map((r) => Array.from({ length: m }, (_, i) => r[i] || ""));
  }
  /** 시스템 클립보드를 읽는다(권한이 필요 - https · localhost) → { png: Blob|null, html, plain } | null */
  async function readAll() {
    const nc = root.navigator && root.navigator.clipboard; if (!nc || !nc.read) return null;
    const out = { png: null, html: "", plain: "" };
    for (const it of await nc.read()) {
      for (const ty of it.types) {
        if (ty === "image/png" && !out.png) out.png = await it.getType(ty);
        else if (ty === "text/html" && !out.html) out.html = await (await it.getType(ty)).text();
        else if (ty === "text/plain" && !out.plain) out.plain = await (await it.getType(ty)).text();
      }
    }
    return out;
  }
  const CSS2 = `.nxc-back{position:fixed;inset:0;z-index:9000;background:rgba(0,0,0,.28);display:grid;place-items:center}
.nxc-dlg{background:var(--card,#fff);color:var(--ink,#222);border-radius:14px;box-shadow:0 12px 40px rgba(0,0,0,.28);padding:18px 18px 14px;width:min(380px,calc(100vw - 32px));font-size:14px}
.nxc-dlg h3{margin:0 0 10px;font-size:16px}
.nxc-list{display:grid;gap:8px}
.nxc-list button{display:grid;gap:2px;text-align:left;padding:10px 12px;border:1.5px solid var(--line,#d5dae1);border-radius:10px;background:transparent;color:inherit;cursor:pointer;font:inherit}
.nxc-list button:hover,.nxc-list button:focus{border-color:var(--accent,var(--p,#2563eb));outline:none;box-shadow:0 0 0 3px color-mix(in srgb,var(--accent,var(--p,#2563eb)) 16%,transparent)}
.nxc-list button span{font-size:12px;opacity:.72}
.nxc-opt{display:flex;gap:8px;align-items:flex-start;margin-top:12px;font-size:12px;line-height:1.45}
.nxc-opt input{margin:2px 0 0}
.nxc-opt span{opacity:.72}
.nxc-foot{display:flex;justify-content:flex-end;margin-top:10px}
.nxc-foot button{padding:6px 14px;border-radius:999px;border:1px solid var(--line,#d5dae1);background:transparent;color:inherit;cursor:pointer;font:inherit}`;
  /** 고르기 창 - opts = [[값, 이름, 설명], …] → 고른 값 | null(취소 · Esc · 바깥 누름). 아래에 '복사할 때 그림도 같이 올리기' 스위치(④) */
  function choose(opts) {
    return new Promise((done) => {
      const doc = root.document;
      if (!doc.getElementById("nxc-css")) { const st = doc.createElement("style"); st.id = "nxc-css"; st.textContent = CSS2; doc.head.appendChild(st); }
      const back = doc.createElement("div"); back.className = "nxc-back dlg";  // .dlg - 화면의 키 처리가 대화 상자 안의 키를 건드리지 않게(공용 가드)
      back.innerHTML = `<div class="nxc-dlg" role="dialog" aria-modal="true"><h3>골라 붙여넣기</h3><div class="nxc-list">${opts.map(([v, l, h]) => `<button type="button" data-v="${esc(v)}"><b>${esc(l)}</b><span>${esc(h)}</span></button>`).join("")}</div>`
        + `<label class="nxc-opt"><input type="checkbox" data-png${pngOn() ? " checked" : ""}><span>복사할 때 그림도 같이 올리기 - 다른 프로그램에 그림으로 붙일 수 있습니다(끄면 복사가 가벼워집니다)</span></label>`
        + `<div class="nxc-foot"><button type="button" data-v="">취소</button></div></div>`;
      const prev = doc.activeElement;
      const close = (v) => { back.remove(); doc.removeEventListener("keydown", key, true); if (prev && prev.focus && doc.contains(prev)) try { prev.focus(); } catch (e) { /* 그대로 */ } done(v || null); };
      const key = (e) => { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(null); } };
      back.addEventListener("click", (e) => { const b = e.target.closest && e.target.closest("button[data-v]"); if (b) close(b.dataset.v); else if (e.target === back) close(null); });
      back.querySelector("[data-png]").addEventListener("change", (e) => { try { root.localStorage.setItem("nexa-clipPng", e.target.checked ? "1" : "0"); } catch (err) { /* 저장소 없음 */ } });
      doc.addEventListener("keydown", key, true); doc.body.appendChild(back);
      const first = back.querySelector(".nxc-list button"); if (first) first.focus();
    });
  }
  /** 골라 붙여넣기(Ctrl+Alt+V) - 시스템 클립보드를 읽어 있는 형식 가운데서 고르게 한다: 개체 · 표(편집 가능) / 그림 / 글.
   *  a = { pasteAs(mode, data) - mode = default | picture | text · data = { png, file, html, plain, grid, rec } · toast } */
  async function special(a) {
    const say = (m, ms) => { if (a.toast) a.toast(m, ms || 3500); };
    let d = null; try { d = await readAll(); } catch (e) { d = null; }
    if (!d) { say("클립보드를 읽지 못했습니다 - 브라우저가 권한을 물으면 허용해 주세요(https 또는 localhost 에서만 됩니다)", 5000); return null; }
    d.rec = match({ getData: (k) => (k === "text/html" ? d.html : k === "text/plain" ? d.plain : "") }, true);
    d.grid = htmlGrid(d.html) || tsvGrid(d.plain);
    const canPic = !!(d.png || (d.rec && d.rec.portable && d.rec.portable.some((it) => it.kind !== "other"))), opts = [];
    if (d.rec) opts.push(["default", "개체로", "복사한 개체 그대로 - 편집할 수 있습니다"]);
    else if (d.grid) opts.push(["default", "표로", "편집할 수 있는 표(시트는 셀)로"]);
    if (canPic) opts.push(["picture", "그림으로", "보이는 모양 그대로 그림 한 장으로"]);
    if (d.plain && d.plain.trim()) opts.push(["text", "글로", "서식 없이 글만"]);
    if (!opts.length) { say("붙여넣을 것이 없습니다"); return null; }
    const mode = await choose(opts); if (!mode) return null;
    if (mode === "picture" && !d.png && d.rec) d.png = await draw(d.rec.portable);
    if (mode === "picture" && !d.png) { say("그림을 만들지 못했습니다"); return null; }
    if (d.png) { const t = new Date(), p2 = (n) => String(n).padStart(2, "0"); d.file = new root.File([d.png], `clip-${p2(t.getHours())}${p2(t.getMinutes())}${p2(t.getSeconds())}.png`, { type: "image/png" }); }
    return a.pasteAs(mode, d);
  }
  root.NexaClip = { KEY, PX_MM, PT_PX, WS, newId, put, get, match, plain, html, bounds, fit, localize, pngOn, draw, cropPng, wrap, writeWithPng, asText, htmlGrid, tsvGrid, readAll, choose, special, idOf, clean };
})(typeof window !== "undefined" ? window : globalThis);
