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
   NexaClip.put(rec) · get() · match(dataTransfer) → rec | null · newId() · plain(list) · html(id, list) · bounds(list) · fit(list, maxW, maxH) → 배율 · localize(list, rec, api) → 그림을 이 작업 공간으로 */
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
  function match(dt) {
    const rec = get(); if (!rec || !dt) return null;
    let html = ""; try { html = dt.getData("text/html") || ""; } catch (e) { html = ""; }
    const m = /data-nexa-clip="([a-z0-9]{4,12})"/.exec(html);
    if (m) return m[1] === rec.id ? rec : null;
    if (html) return null;  // 다른 곳에서 복사한 HTML
    let txt = ""; try { txt = dt.getData("text/plain") || ""; } catch (e) { txt = ""; }
    return rec.plain && norm(txt) === norm(rec.plain) ? rec : null;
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
  root.NexaClip = { KEY, PX_MM, PT_PX, WS, newId, put, get, match, plain, html, bounds, fit, localize };
})(typeof window !== "undefined" ? window : globalThis);
