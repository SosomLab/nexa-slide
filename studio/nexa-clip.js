/* nexa-slide 개체 클립보드 공용(세 편집기 - 슬라이드 · 페이지 · 시트). 개체 복사 · 붙여넣기 배선은 nexa-objects.js attach 가 하고, 여기는 그 밑의 규칙:
     ① 시스템 클립보드에 올리는 형식 - text/plain = 개체의 실제 글(글 상자 글 · 표는 탭 구분 · 그림은 대체 글) · text/html = 그 내용(표 · 문단 · <img>) + 표식 `data-nexa-clip="<id>"`
        (전에는 text/plain 에 `[nexa 개체 N개 · …]` 표식 글만 올려 다른 프로그램에 붙이면 그 글이 나왔다)
     ② 복사한 것의 보관 - 같은 주소(origin)의 localStorage 한 칸(KEY). 편집기 셋이 다른 HTML 문서여도, 다른 탭이어도, 새로 고친 뒤에도 읽는다
        (전에는 그 화면의 변수에만 있어 슬라이드 → 페이지 · 시트로는 붙일 수 없었다)
     ③ 화면 사이 공용 모형(portable) - 화면마다 개체 모형이 다르다(슬라이드 px · 요소 / 페이지 mm · 개체 · 블록 / 시트 셀 기준 px). 복사하는 화면이 공용 모형으로도 적어 두고
        받는 화면이 제 모형으로 바꾼다. 공용 모형의 길이 단위 = px(96dpi) · 색 = #RRGGBB(토큰은 복사하는 쪽이 푼다):
          { kind: "image", x, y, w, h, src, url, crop?, opacity?, alt?, rot?, tone?, effect?, effectLevel?, effectColor?, frameColor?, frameWidth? }   - 톤 · 효과 0.26.63(NexaShape.fxPortable · 도형도 effect glow | softEdge · effectLevel · effectColor)
          { kind: "shape", x, y, w, h, shape: rect|round|ellipse|line|arrow, fill?, line?: {c, w, dash}|null, flip?, head?, arrowStart?, arrowEnd?({type, size} - 0.26.62 화살촉), text?, size?(pt), bold?, color?, align?, rot?, rich? }
          { kind: "text",  x, y, w, h, text, size?(pt), bold?, color?, align?, rot?, rich? }
        rot = 회전(도 · 시계 방향 · 상자 가운데 기준 - x y w h 는 돌리기 전 상자) · 선 · 화살표 · 표에는 없다(F6). 모르는 쪽(옛 판)은 무시해 돌지 않은 채로 붙는다
        rich = 글의 서식(페이지 블록 - nexa-rich 꼴 [{ type: "p", align?, runs: [{ t, b?, i?, u?, s?, c?, … }] }]) - 받는 슬라이드가 slideText 로 슬라이드 글 표기로 옮긴다. 모르면 text 그대로(F6)
          { kind: "table", x, y, w, h, rows: [[글, …], …], cells?: [[{ b, i, u, c, bg, al, va, size(pt), ff, bd?: { t, r, b, l: 색 | { c, w(px), dash? } | { w: 0 }(선 없음) } - 없는 변 = 모름(rule) · F16 }]], colW?, rowH?(px), spans?: [{ r, c, rs, cs }], rule?(선 색) } - 받는 화면은 cells · spans · 너비까지 옮긴다(F1)
          { kind: "other", x, y, w, h, label, svg? }   - 바꿀 수 없는 종류(차트 · 아이콘 …) - 받는 화면이 건너뛰고 알린다(그림으로 붙이기는 PNG 단계에서)
            svg = 화면에 그린 차트 SVG 글(chartSvg - 200KB 안) - 받는 화면에서 붙일 때 공용 배선이 그림으로 그려 올려 image(was: "chart")로 바꾼다(svgPics · F23)
        x · y 는 고른 것들의 묶음 상자 왼쪽 위에서 잰다(여럿을 복사해도 서로의 자리가 남는다)
     ④ 그림으로도 올리기 - 복사할 때 image/png 를 같이 올려 Word · PowerPoint · 메일에 그림으로 붙게 한다(공용 배선이 ClipboardItem 으로 씀 - https 또는 localhost 에서만).
        그림은 화면이 준 것(o.png - 슬라이드는 서버가 헤드리스 Chrome 으로 찍음)을 쓰고, 없으면 공용 모형을 canvas 에 그린다(draw). 끄기 = localStorage nexa-clipPng = "0"
   NexaClip.put(rec) · get() · match(dataTransfer) → rec | null · newId() · plain(list) · html(id, list) · bounds(list) · fit(list, maxW, maxH) → 배율 · localize(list, rec, api) → 그림을 이 작업 공간으로
           · pngOn() · draw(list) → Promise<Blob|null> · cropPng(blob, w, h)
     ⑤ 밖에서 온 것 - asText()(Ctrl+Shift+V 인가) · htmlGrid(html) · tsvGrid(글) → 글 격자 · special({pasteAs, toast, face?})(Ctrl+Alt+V 골라 붙여넣기 - 개체/표 · 원본 글꼴 유지(face - 화면이 켤 때만) · 그림 · 글) */
(function (root) {
  "use strict";
  const KEY = "nexa-clip", PX_MM = 25.4 / 96, PT_PX = 96 / 72;
  // HTML 표 읽기 공용 낮은 층(nexa-htmlgrid.js - 세 화면이 이 파일보다 먼저 싣는다 · node 시험은 require) - 색 · 길이 · 선 · 출처 도우미도 거기 하나(PG-159 · F15)
  const HG = root.NexaHtmlGrid || (typeof module !== "undefined" && typeof require === "function" ? require("./nexa-htmlgrid.js") : null);
  const { cssColor, cssDecl, cssPx, bdOfCss, appOf } = HG;
  // 표 칸 테두리 codec(nexa-border.js - 네 저장 형식 ↔ 기준 꼴 · PG-134 ⑤) - 아래 bdSide · bdOfPage · pageOfBd · bdOfSlide · bdBorders 는 이것을 부르는 껍데기
  const NB = root.NexaBorder || (typeof module !== "undefined" && typeof require === "function" ? require("./nexa-border.js") : null);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  // 복사의 표식 - 서버가 '이 PC 의 클립보드에 이 표식이 있는가'로 복사한 곳을 가르므로(clip_native.clipboard_has) 짐작할 수 없는 난수로 뽑는다
  const newId = () => {
    try { const a = new Uint32Array(2); root.crypto.getRandomValues(a); return (a[0].toString(36) + a[1].toString(36)).slice(0, 10).padEnd(6, "0"); }
    catch (e) { return Math.random().toString(36).slice(2, 10).padEnd(6, "0"); }
  };
  const WS = () => { try { return (root.location.pathname.match(/^\/w\/[^/]+/) || [""])[0]; } catch (e) { return ""; } };  // 작업 공간(허브 중계 주소의 /w/<id> · 직접 열면 빈 글)

  /** 복사한 것을 보관한다 - rec = { id, kind(복사한 화면: slide | page | sheet), ws, data(그 화면의 원본 사본), portable, plain, t, html?(시스템 클립보드에 text/html 표식을 썼는가 - PG-170 · 없으면 옛 rec) } */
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
    // 복사 때 text/html(표식)을 클립보드에 썼는데(rec.html) 지금은 HTML 이 아예 없다 = 그 뒤 메모장 같은 곳에서 같은 글을 복사한 것 - 개체가 아니다(loose 여도 · PG-170 F27).
    // 글 일치는 HTML 쓰기가 실패했거나 표시가 없는 옛 rec · HTML 은 있는데 표식만 빠진 loose 길(골라 붙여넣기 · 메뉴 붙여넣기)에만 남는다
    if (!html && rec.html === true) return null;
    if (Date.now() - (+rec.t || 0) > DAY) return null;  // 글만 같은 것은 12시간 안의 복사일 때만(며칠 전 개체의 글과 우연히 같은 글을 개체로 붙이지 않게)
    let txt = ""; try { txt = dt.getData("text/plain") || ""; } catch (e) { txt = ""; }
    return rec.plain && norm(txt) === norm(rec.plain) ? rec : null;
  }
  /** 회전(도) → 0 이상 360 미만 · 0.1 단위(숫자가 아니면 0) */
  const rotNorm = (v) => { const n = typeof v === "number" ? v : parseFloat(v); if (!isFinite(n)) return 0; const r = Math.round((((n % 360) + 360) % 360) * 10) / 10; return r >= 360 ? 0 : r; };
  // 묶음의 회전 · 뒤집기 → 자식 좌표의 변환(F6). render.js 의 transform(rotate(rot) scaleX(-1) scaleY(-1) · 가운데 기준 = 뒤집은 뒤 회전)과 같은 순서.
  // 변환 m = { a, b, c, d, e, f } - 점 (x, y) → (a x + c y + e, b x + d y + f). 자식의 x · y 는 묶음 상자 왼쪽 위 기준
  const XF0 = { a: 1, b: 0, c: 0, d: 1, e: 0, f: 0 };
  /** 바깥 변환 outer 안의 묶음 g({ x, y, w, h, rot?, flipH?, flipV? }) → 그 자식 좌표를 바깥(맨 위) 좌표로 바꾸는 변환 */
  function grpXf(g, outer) {
    const m = outer || XF0, gx = +g.x || 0, gy = +g.y || 0, cx = gx + (+g.w || 0) / 2, cy = gy + (+g.h || 0) / 2, t = ((+g.rot || 0) * Math.PI) / 180;
    const sx = g.flipH ? -1 : 1, sy = g.flipV ? -1 : 1, cs = Math.cos(t), sn = Math.sin(t);
    const L = { a: cs * sx, b: sn * sx, c: -sn * sy, d: cs * sy };  // R(t) · S
    const e = cx + L.a * (gx - cx) + L.c * (gy - cy), f = cy + L.b * (gx - cx) + L.d * (gy - cy);  // 자식 (0, 0) = 묶음 왼쪽 위 → 가운데 기준으로 돌린 자리
    return { a: m.a * L.a + m.c * L.b, b: m.b * L.a + m.d * L.b, c: m.a * L.c + m.c * L.d, d: m.b * L.c + m.d * L.d, e: m.a * e + m.c * f + m.e, f: m.b * e + m.d * f + m.f };
  }
  const xfPt = (m, x, y) => { const M = m || XF0; return [M.a * x + M.c * y + M.e, M.b * x + M.d * y + M.f]; };  // m = null = 맨 위(묶음 밖) - 그대로
  /** 변환 m 안의 상자(돌리기 전 x y w h · 자기 회전 rot) → 맨 위 좌표의 { x, y, w, h, rot }(가운데를 옮기고 크기는 그대로 · 회전 = 묶음 회전 + 자기 회전).
   *  뒤집힌 묶음(한 축) 안이면 자식도 거울에 비친 것이라 각도의 방향이 바뀐다 - 좌우 뒤집기로 놓고 남은 회전을 고른다(글이 거꾸로 서지 않게 - 화면도 좌우 뒤집기의 글은 읽히게 그린다) */
  function xfBox(m, x, y, w, h, rot) {
    const [cx, cy] = xfPt(m || XF0, x + w / 2, y + h / 2), M = m || XF0, t = ((+rot || 0) * Math.PI) / 180;
    let vx = M.a * Math.cos(t) + M.c * Math.sin(t), vy = M.b * Math.cos(t) + M.d * Math.sin(t);
    if (M.a * M.d - M.b * M.c < 0) { vx = -vx; vy = -vy; }
    return { x: cx - w / 2, y: cy - h / 2, w, h, rot: rotNorm((Math.atan2(vy, vx) * 180) / Math.PI) };
  }
  /** 다른 화면에 넘기기 전에 공용 모형의 값을 다듬는다 - 색은 #RRGGBB 만(아니면 뺌 · 선 색은 기본) · 선 굵기 0~20pt · 글자 크기 4~200pt(받는 화면의 저장 검사에 걸리지 않게) */
  function clean(list) {
    const hex = (v) => (typeof v === "string" && /^#[0-9a-f]{6}$/i.test(v) ? v.toUpperCase() : typeof v === "string" && /^#[0-9a-f]{8}$/i.test(v) ? v.slice(0, 7).toUpperCase() : null);
    return (list || []).map((it) => {
      const o = { ...it };
      for (const k of ["fill", "color"]) { if (k in o) { const h = hex(o[k]); if (h) o[k] = h; else delete o[k]; } }
      if (o.line) o.line = { ...o.line, c: hex(o.line.c) || "#333333", w: Math.max(0, Math.min(20, typeof o.line.w === "number" && isFinite(o.line.w) ? o.line.w : 1)) };
      if ("size" in o) { if (typeof o.size === "number" && isFinite(o.size)) o.size = Math.max(4, Math.min(200, o.size)); else delete o.size; }
      if ("rot" in o) { const r = o.kind === "table" || (o.kind === "shape" && (o.shape === "line" || o.shape === "arrow")) ? 0 : rotNorm(o.rot); if (r) o.rot = r; else delete o.rot; }  // 회전 = 0~360 미만(0 · 숫자 아님 · 선 · 표면 뺌)
      if ("rich" in o && !Array.isArray(o.rich)) delete o.rich;
      return o;
    });
  }

  /** 공용 모형 → text/plain: 글은 그대로 · 표는 탭 구분 · 그림은 대체 글(없으면 뺌) */
  function plain(list) {
    return (list || []).map((it) => (it.kind === "table" ? (it.rows || []).map((r) => r.map((c) => String(c == null ? "" : c).replace(/[\t\n]/g, " ")).join("\t")).join("\n") : it.kind === "image" ? it.alt || "" : it.text || "")).filter(Boolean).join("\n");
  }
  /** 표 항목 → HTML 표. cells(칸 서식 { b, i, c, bg, al, size(pt) }) · colW · rowH(px) · spans([{ r, c, rs, cs }]) · rule(선 색)이 있으면 그 모양대로 -
   *  PowerPoint · Word · Excel 에 붙이면 채움 · 글자색 · 굵게 · 맞춤 · 열 너비가 남는다. 없으면 선만 있는 표 */
  /** 글꼴 이름(영문 · 한글) → CSS 선언(없으면 "") - Office 는 font-family 를 영문에만 쓰고 한글은 mso-fareast-font-family 를 본다(없으면 한글이 테마 글꼴로 바뀐다). 이름의 따옴표 · 세미콜론 같은 문자는 뺀다 */
  function famCss(name, ea) {
    const tidy = (v) => String(v == null ? "" : v).replace(/["'<>;:{}\\]/g, "").trim().slice(0, 80), n = tidy(name), e = tidy(ea) || n; if (!n) return "";
    return `font-family:'${n}';mso-ascii-font-family:'${n}';mso-fareast-font-family:'${e}';mso-bidi-font-family:'${n}'`;
  }
  /** CSS font-family 값 → 첫 글꼴 이름 | ""(골라 붙여넣기의 '원본 글꼴 유지'). 따옴표를 벗기고, CSS 일반 이름(serif · sans-serif · monospace · system-ui …)이거나
   *  render.js fontFace 규칙(앞뒤 빈칸을 뗀 뒤 1~64자 · 따옴표 · 역슬래시 · ;{}<> · 제어 문자 금지)에 어긋나면 "" */
  const GENERIC_FONT = /^(serif|sans-serif|monospace|cursive|fantasy|system-ui|ui-serif|ui-sans-serif|ui-monospace|ui-rounded|emoji|math|fangsong|-apple-system|blinkmacsystemfont|inherit|initial|unset|revert|revert-layer)$/i;
  function faceOf(v) {
    const s = String(v == null ? "" : v).trim(), m = /^(["'])(.*?)\1/.exec(s), first = (m ? m[2] : s.split(",")[0]).replace(/^[ \u00a0\u3000]+|[ \u00a0\u3000]+$/g, "");
    if (!first || GENERIC_FONT.test(first) || /['"\\;{}<>\u0000-\u001f\u007f]/.test(first)) return "";
    const n = [...first].length; return n >= 1 && n <= 64 ? first : "";
  }
  /** htmlTable(…, { face: true }) 칸들의 글꼴 이름(ff) 가운데 가장 많은 것 | null - 표 전체 글꼴(style.face)로 쓰고 그와 다른 칸만 칸 face 로(덱 JSON 이 칸마다 같은 값으로 부풀지 않게 - 시트 parseHtmlTable 과 같은 생각) */
  function faceMost(cells) {
    const n = {}; let best = null, top = 0;
    for (const c of cells || []) { const f = c && c.ff; if (!f) continue; n[f] = (n[f] || 0) + 1; if (n[f] > top) { top = n[f]; best = f; } }
    return best;
  }
  /** 공용 모형 표에 서식 정보(칸 서식 · 병합 · 너비)가 하나라도 있는가 - 없으면 서식 없는 옛 복사(받는 시트는 글 붙여넣기 길로 - 붙인 자리의 칸 서식을 남긴다) */
  function richTable(it) {
    if (!it) return false;
    const cells = Array.isArray(it.cells) && it.cells.some((r) => Array.isArray(r) && r.some((c) => c && typeof c === "object" && Object.keys(c).length));
    return !!(cells || (Array.isArray(it.spans) && it.spans.length) || (Array.isArray(it.colW) && it.colW.length));
  }
  // ---------------------------------------------------------------- 칸 선(칸마다 · 변마다 - F16 · PG-160)
  // 공용 모형 칸 bd = { t, r, b, l: 변 } - 변 = 색(옛 꼴 - 굵기 1px) | { c: 색, w: 굵기(px - 이 모형의 길이 단위 · F26 부터 px), dash?: dash | dot | double } | { w: 0 }(선 없음). 없는 변 = 모름(받는 쪽 기본 선 - rule).
  // 모든 칸 · 모든 변이 같은 선이면 bd 를 싣지 않고 rule 하나로 접는다(전과 같은 모형 - bdFold)
  const BD_SIDES = ["t", "r", "b", "l"], BD_CSS = { dash: "dashed", dot: "dotted", double: "double" };
  /** 칸 선 한 변 → { c, w(px), dash? } | { w: 0 }(선 없음) | null(모름) - 옛 꼴(색 글)도 읽는다 */
  function bdSide(v) { return NB.toClip(NB.fromClip(v)); }  // 껍데기(codec 클립 모형 ↔ 기준 꼴)
  const bdKey = (s) => (s ? (s.w ? `${String(s.c).slice(0, 7).toUpperCase()}|${s.w}|${s.dash || ""}` : "none") : "");
  /** 변 → CSS 값("1.5pt solid #C00000" | "none") */
  const bdPt = (px) => Math.round(px * 0.75 * 100) / 100;
  const bdCss = (s) => (s && s.w > 0 ? `${bdPt(s.w)}pt ${BD_CSS[s.dash] || "solid"} ${String(s.c).slice(0, 7)}` : "none");
  // CSS 테두리 값 → 변 = bdOfCss(공용 낮은 층 nexa-htmlgrid.js - 위 HG)
  /** 칸 서식 격자(cells[][] - null 칸 = 합친 칸에 가려짐)의 bd 를 다듬는다(제자리) → rule.
   *  ① 모든 칸 · 모든 변이 같은 선(선 없음 포함)이면 bd 를 지우고 rule = 그 색(선 없음이면 rule 그대로) - 전과 같은 모형
   *  ② 아니면 rule(그대로)의 기본 선(같은 색 · 1.34px(1pt) 이하 · 실선)과 같은 변은 빼고(받는 쪽 기본 선과 같다) 나머지만 { c, w, dash? } | { w: 0 } 로. 빈 bd 는 지운다 */
  function bdFold(cells, rule) {
    const list = []; for (const r of cells || []) for (const c of r || []) if (c && typeof c === "object") list.push(c);
    const sides = list.map((c) => { const b = c.bd && typeof c.bd === "object" ? c.bd : typeof c.bd === "string" ? { t: c.bd, r: c.bd, b: c.bd, l: c.bd } : {}; const o = {}; for (const k of BD_SIDES) o[k] = bdSide(b[k]); return o; });
    const keys = new Set(); let full = true;
    for (const o of sides) for (const k of BD_SIDES) { if (o[k]) keys.add(bdKey(o[k])); else full = false; }
    if (!keys.size || (full && keys.size === 1)) {
      for (const c of list) delete c.bd;
      const one = sides.length && sides[0].t; return one && one.w > 0 && keys.size === 1 && full ? rule || String(one.c).slice(0, 7).toUpperCase() : rule || null;
    }
    const R = rule ? String(rule).slice(0, 7).toUpperCase() : null;
    list.forEach((c, i) => {
      const o = {}; for (const k of BD_SIDES) { const s = sides[i][k]; if (!s) continue; if (R && s.w > 0 && !s.dash && String(s.c).slice(0, 7).toUpperCase() === R && s.w <= 1.34) continue; o[k] = s; }
      if (Object.keys(o).length) c.bd = o; else delete c.bd;
    });
    return rule || null;
  }
  /** 칸 서식 격자(bdFold 와 같은 입력 · 합친 칸 = 원점 칸의 rs · cs)의 보이는 선 - 맞닿은 두 변 가운데 선이 있는 쪽 · 둘 다면 굵은 쪽(HTML border-collapse 처럼 - Word 는 맞닿은 변 한쪽을 none 으로 적는다).
   *  → { any: 선이 있는 자리가 하나라도 있는가, all: 모든 자리(바깥 둘레 포함)에 보이는 선이 있는가(색 · 굵기는 달라도 됨), one: all 이고 굵기 · 색 · 모양이 하나인가 } - htmlTable 이 rule 로 올릴지 정한다(PG-202) */
  function bdEdges(cells) {
    const rows = cells || [], nr = rows.length, nc = Math.max(0, ...rows.map((r) => (r || []).length)), own = rows.map(() => Array(nc).fill(null));
    rows.forEach((r, i) => { for (let j = 0; j < nc; j++) { const c = r && r[j]; if (!c || typeof c !== "object") continue; const rs = Math.max(1, +c.rs || 1), cs = Math.max(1, +c.cs || 1); for (let a = i; a < Math.min(nr, i + rs); a++) for (let b = j; b < Math.min(nc, j + cs); b++) if (!own[a][b]) own[a][b] = c; } });
    const side = (c, k) => { if (!c) return null; const b = c.bd && typeof c.bd === "object" ? c.bd : typeof c.bd === "string" ? { [k]: c.bd } : {}, s = bdSide(b[k]); return s && s.w > 0 ? s : null; };
    let key = null, any = false, all = true, one = true;
    const edge = (p, q) => {
      const s = p && q ? (p.w !== q.w ? (p.w > q.w ? p : q) : bdKey(p) === bdKey(q) ? p : null) : p || q;
      if (p || q) any = true; else all = false;
      if (!s) { one = false; return; }
      const k = bdKey(s); if (key === null) key = k; else if (k !== key) one = false;
    };
    for (let i = 0; i <= nr; i++) for (let j = 0; j < nc; j++) { const a = i > 0 ? own[i - 1][j] : null, b = i < nr ? own[i][j] : null; if (!(a && a === b)) edge(side(a, "b"), side(b, "t")); }
    for (let i = 0; i < nr; i++) for (let j = 0; j <= nc; j++) { const a = j > 0 ? own[i][j - 1] : null, b = j < nc ? own[i][j] : null; if (!(a && a === b)) edge(side(a, "r"), side(b, "l")); }
    return { any, all: any && all, one: any && all && one };
  }
  /** 페이지 표 칸 선(border.{top,right,bottom,left} = "none" | "thick" | { w(pt), c, dash }) → 공용 모형 bd(굵기 px · 색 대문자 · 색 없는 변 #333333) | null(칸이 정한 선 없음) - 껍데기(codec fromPage → toClip) */
  function bdOfPage(border) {
    const cell = NB.fromPage(border), o = {};
    for (const k of BD_SIDES) { const s = cell[k]; if (!s) continue; if (s.c) s.c = s.c.slice(0, 7).toUpperCase(); const v = NB.toClip(s, "#333333"); if (v) o[k] = v; }
    return Object.keys(o).length ? o : null;
  }
  /** 공용 모형 bd → 페이지 표 칸 border(굵기 pt · 색 대문자) | null(정한 변 없음 - 모르는 변은 표 기본 선) - 껍데기(codec fromClip → toPage) */
  function pageOfBd(bd) {
    if (!bd) return null;
    const b = typeof bd === "string" ? { t: bd, r: bd, b: bd, l: bd } : bd, cell = {};
    for (const k of BD_SIDES) { const s = NB.fromClip(b[k]); if (!s) continue; if (s.c) s.c = s.c.slice(0, 7).toUpperCase(); cell[k] = s; }
    return NB.toPage(cell);
  }
  /** 슬라이드 칸 bd({ T|B|L|R: [색, 굵기 px, 종류?] } - Render.tableGrid · common.table_cell_styles) → 공용 모형 bd | null. col = 색 → #RRGGBB | null */
  function bdOfSlide(bd, col) {  // 껍데기(codec fromSlideSide → toClip) - 색은 화면이 푼 col(v[0])
    if (!bd || typeof bd !== "object") return null;
    const o = {};
    for (const K of ["T", "R", "B", "L"]) { const v = bd[K]; if (!Array.isArray(v)) continue; const c = col(v[0]); if (!c) continue; const s = NB.fromSlideSide(v); if (s) o[K.toLowerCase()] = NB.toClip({ ...s, c }); }
    return Object.keys(o).length ? o : null;
  }
  /** opt.bare - 모형에 선 색(rule)이 없으면 선을 적지 않는다(받는 시트가 원본에 없던 선을 얻지 않게). 없으면 늘 선(#999999 - 다른 프로그램에 붙일 때).
   *  칸 bd(변마다 선 - F16)가 있는 칸은 네 변을 따로(border-top:1.5pt solid #…) - 모르는 변은 rule 기본 선 · 선 없음 = none */
  function tableHtml(it, opt) {
    const rows = it.rows || [], m = Math.max(1, ...rows.map((r) => r.length)), pt = (px) => Math.round(px * 0.75 * 10) / 10;
    const hide = new Set(), spanAt = {};
    for (const sp of it.spans || []) { spanAt[sp.r + ":" + sp.c] = sp; for (let a = 0; a < sp.rs; a++) for (let b = 0; b < sp.cs; b++) if (a || b) hide.add((sp.r + a) + ":" + (sp.c + b)); }
    const rule = it.rule || (opt && opt.bare ? "" : "#999999"), cw = Array.isArray(it.colW) && it.colW.length === m ? it.colW : null, rh = Array.isArray(it.rowH) && it.rowH.length === rows.length ? it.rowH : null;
    const tw = cw ? cw.reduce((a, v) => a + v, 0) : 0;
    // PowerPoint 가 표를 복사할 때 올리는 꼴을 따른다(<col> 너비 · <tr> 높이 · 칸 = 테두리/채움/맞춤 · 글자 서식은 칸 안 <span>) - 그래야 PowerPoint · Excel · Word 가 표로 받아 모양을 살린다
    const cols = cw ? cw.map((w) => `<col width="${Math.round(w)}" style="width:${pt(w)}pt">`).join("") : "";
    const body = rows.map((r, i) => `<tr${rh ? ` height="${Math.round(rh[i])}" style="height:${pt(rh[i])}pt"` : ""}>` + Array.from({ length: m }, (_, j) => {
      if (hide.has(i + ":" + j)) return "";
      const st = (it.cells && it.cells[i] && it.cells[i][j]) || {}, sp = spanAt[i + ":" + j];
      const w = cw ? cw.slice(j, j + (sp ? Math.max(1, sp.cs) : 1)).reduce((a, v) => a + v, 0) : 0;
      const font = [famCss(st.ff, st.ffe), st.size ? `font-size:${st.size}pt` : "", st.c ? `color:${st.c}` : "", st.b ? "font-weight:bold" : "", st.i ? "font-style:italic" : ""].filter(Boolean).join(";");
      const bd = st.bd && typeof st.bd === "object" ? st.bd : typeof st.bd === "string" ? { t: st.bd, r: st.bd, b: st.bd, l: st.bd } : null, own = bd ? BD_SIDES.map((k) => bdSide(bd[k])) : [];
      const line = own.some(Boolean)  // 칸 선(F16) - 정한 변은 그 선 · 모르는 변은 rule 기본 선(없으면 적지 않음)
        ? BD_SIDES.map((k, n) => (own[n] ? `border-${{ t: "top", r: "right", b: "bottom", l: "left" }[k]}:${bdCss(own[n])}` : rule ? `border-${{ t: "top", r: "right", b: "bottom", l: "left" }[k]}:1px solid ${rule}` : "")).filter(Boolean).join(";")
        : rule ? `border:1px solid ${rule}` : "";
      const css = [line, "padding:3pt 6pt", w ? `width:${pt(w)}pt` : "", st.bg ? `background:${st.bg}` : "", st.va ? `vertical-align:${st.va}` : "", st.al && st.al !== "left" ? `text-align:${st.al}` : "", font].filter(Boolean).join(";");
      const text = esc(r[j] == null ? "" : r[j]).replace(/\n/g, '<br style="mso-data-placement:same-cell">');  // Excel 이 칸 안 줄바꿈을 행으로 쪼개지 않게
      return `<td${sp ? `${sp.rs > 1 ? ` rowspan="${sp.rs}"` : ""}${sp.cs > 1 ? ` colspan="${sp.cs}"` : ""}` : ""}${w ? ` width="${Math.round(w)}"` : ""}${st.bg ? ` bgcolor="${esc(st.bg)}"` : ""} style="${esc(css)}">${font ? `<span style="${esc(font)}">${text}</span>` : text}</td>`;
    }).join("") + "</tr>").join("");
    return `<table cellspacing="0" cellpadding="0"${tw ? ` width="${Math.round(tw)}"` : ""} style="border-collapse:collapse${tw ? `;width:${pt(tw)}pt` : ""}">${cols}${body}</table>`;
  }
  /** 공용 모형 → text/html(다른 프로그램에 붙였을 때의 모양 - 표는 표 · 글은 문단 · 그림은 <img>) + 표식. id 가 붙여넣기에서 이 복사를 알아보는 열쇠다 */
  function html(id, list) {
    const paras = (t, st) => String(t).split("\n").map((ln) => `<p style="margin:0${st || ""}">${esc(ln) || "&nbsp;"}</p>`).join("");
    const css = (it) => `${famCss(it.ff, it.ffe) ? ";" + famCss(it.ff, it.ffe) : ""}${it.size ? `;font-size:${it.size}pt` : ""}${it.bold ? ";font-weight:bold" : ""}${it.color ? `;color:${esc(it.color)}` : ""}${it.align ? `;text-align:${esc(it.align)}` : ""}`;
    const one = (it) => {
      if (it.kind === "table") return tableHtml(it);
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
  /** 차트 SVG(F23 - 슬라이드 차트 → 페이지 · 시트는 빠졌다) - 복사 때 화면 HTML(Render.renderElement)의 SVG 를 모형 other 에 싣고, 받는 화면이 붙일 때 그림으로 그려 올린다(svgPics).
   *  붙일 때 만드는 까닭: 붙이지 않은 복사가 작업 공간에 그림을 남기지 않고 · 다른 작업 공간에서도 그 작업 공간에 올리면 된다 */
  const SVG_MAX = 200 * 1024;
  /** 요소 HTML → 따로 그릴 수 있는 SVG 글(xmlns 붙이고 style · class 는 뺀다) | null(SVG 없음 · foreignObject · 그림 · 바깥 참조 · 200KB 넘음 - canvas 가 오염되거나 커서 싣지 않는다) · 순수 함수 */
  function chartSvg(html) {
    const s = String(html || ""), a = s.indexOf("<svg"), b = s.lastIndexOf("</svg>"); if (a < 0 || b < a) return null;
    let svg = s.slice(a, b + 6);
    if (/<foreignObject\b|<image\b|<use\b|<script\b|href\s*=|url\(|@import/i.test(svg)) return null;
    svg = svg.replace(/^<svg\b([^>]*)>/, (m, at) => `<svg xmlns="http://www.w3.org/2000/svg"${at.replace(/\s(?:style|class|xmlns)="[^"]*"/g, "")}>`);
    if (!/^<svg [^>]*\bwidth="[\d.]+"[^>]*\bheight="[\d.]+"/.test(svg) || svg.length > SVG_MAX) return null;
    return svg;
  }
  /** SVG 글 → PNG(2배) → Promise<Blob | null> (브라우저에서만 · 그리지 못하면 null)
   *  ms = 시간 상한(기본 10초 · 시험용 인자) - onload · onerror · toBlob 이 그 안에 오지 않으면 null(= svgPics 가 lost 로 센다 · 0.25.224) */
  function svgPng(svg, w, h, ms) {
    if (!root.document || !root.Image) return Promise.resolve(null);
    return new Promise((done) => {
      let tm = null;
      const res = (v) => { if (tm === null) return; clearTimeout(tm); tm = null; done(v); };
      tm = setTimeout(() => { tm = null; done(null); }, +ms > 0 ? +ms : 10000);
      const im = new root.Image(), k = 2;
      im.onload = () => {
        try {
          const cv = root.document.createElement("canvas"); cv.width = Math.max(1, Math.round((+w || im.naturalWidth || 1) * k)); cv.height = Math.max(1, Math.round((+h || im.naturalHeight || 1) * k));
          cv.getContext("2d").drawImage(im, 0, 0, cv.width, cv.height);
          cv.toBlob((bl) => res(bl || null), "image/png");
        } catch (e) { res(null); }
      };
      im.onerror = () => res(null);
      im.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
    });
  }
  /** 공용 모형의 svg 가 실린 other(차트) → 그림으로 그려 이 작업 공간에 올린 image({ ...자리, src, alt, was: 차트 종류 }) - 못 그리면 other 그대로(svg 만 뺀다 · 받는 화면이 전처럼 빼고 알린다).
   *  draw = 그리는 함수(시험용 · 없으면 svgPng) → Promise<{ list, n(그림으로 바꾼 수), lost(못 바꾼 수) }> */
  async function svgPics(list, api, draw) {
    const out = []; let n = 0, lost = 0; const mk = typeof draw === "function" ? draw : svgPng;
    for (const it of list || []) {
      if (!(it && it.kind === "other" && typeof it.svg === "string" && it.svg)) { out.push(it); continue; }
      const { svg, label, kind, ...rest } = it; let r = null;
      try { const bl = await mk(svg, it.w, it.h); if (bl && root.NexaImage) r = await root.NexaImage.upload(api, new root.File([bl], "chart.png", { type: "image/png" })); } catch (e) { r = null; }
      if (r && r.ok && r.src) { out.push({ ...rest, kind: "image", src: r.src, alt: "차트", was: String(label || "chart") }); n++; }
      else { out.push({ ...rest, kind, ...(label ? { label } : {}) }); lost++; }
    }
    return { list: out, n, lost };
  }
  /** 다른 작업 공간에서 복사한 그림 - 그림 파일은 작업 공간마다 따로 있어 경로(src)를 그대로 쓸 수 없다. 받아서 이 작업 공간에 올리고 src 를 바꾼다(같은 작업 공간이면 그대로).
   *  올리지 못한 그림은 목록에서 뺀다 → { list, lost } */
  async function localize(list, rec, api) {
    if (!rec || rec.ws === WS() || !root.NexaImage) return { list: list || [], lost: 0 };
    const out = []; let lost = 0;
    for (const it of list || []) {
      if (it.kind !== "image") { out.push(it); continue; }
      try {
        const r = await fetchPic(it.url, String(it.src || "image.png").split("/").pop(), api);
        if (r) out.push({ ...it, src: r.src }); else lost++;
      } catch (e) { lost++; }
    }
    return { list: out, lost };
  }
  /** 그림 주소(url)를 받아 이 작업 공간에 올린다 → NexaImage.upload 결과({ ok, src, nw, nh }) | null(올리지 못함). 받기가 실패하면 던진다(부르는 쪽이 잃은 그림으로 센다).
   *  opt.image = 받은 것이 그림(image/*)일 때만 올린다. localize · 섞인 HTML 의 그림(studio pasteHtmlParts) · 다른 작업 공간의 같은 종류 붙여넣기(moveIn)가 같이 쓴다(F5) */
  async function fetchPic(url, name, api, opt) {
    if (!url || !root.NexaImage) return null;
    // 응답이 실패(404 등)거나 그림이 아니면(오류 JSON · HTML) 올리지 않는다 - 전에는 localize 가 오류 응답째 .png 로 올렸다(0.25.222 clip222 7a · opt.image 는 이제 늘 켬)
    const res = await root.fetch(url); if (!res || !res.ok) return null;
    const blob = await res.blob(), ty = blob.type || (res.headers && res.headers.get ? res.headers.get("Content-Type") || "" : "");
    if (!/^image\//i.test(ty)) return null;
    const r = await root.NexaImage.upload(api, new root.File([blob], name || "image.png", { type: blob.type || "image/png" }));
    return r && r.ok ? r : null;
  }
  /** 그림 주소 → 올릴 때의 파일 이름(data: · 이름 없음 = image.png - 올릴 때 시각 이름) */
  const picName = (s) => (/^data:/i.test(String(s || "")) ? "image.png" : String(s || "").split(/[?#]/)[0].split("/").filter(Boolean).pop() || "image.png");
  /** 다른 작업 공간에서 복사한 같은 종류의 원본(rec.data)을 이 작업 공간에서 쓸 수 있게 한다(F5) - 사본을 만들고 그 안의 그림을 이 작업 공간으로 옮기고 다른 덱 연결을 끊는다.
   *  assets(사본) = 화면이 '그림 주소 자리'를 알려 준다 → { pics: [{ src, set(새 경로), drop() }], links: [{ cut() }] } (drop = 그 그림을 가진 개체를 뺀다 · cut = 연결만 지우고 값은 남긴다).
   *  주소 판단 = picPlan(복사한 작업 공간 뿌리 → 여기) · 같은 주소는 한 번만 받는다 → Promise<{ data, lost(못 가져온 그림 수), cut(끊은 연결 수) }> */
  async function moveIn(data, rec, assets, api) {
    const out = JSON.parse(JSON.stringify(data == null ? [] : data)), a = (assets && assets(out)) || {}, from = baseUrl(rec && rec.ws), here = baseUrl(WS()), got = {};
    let lost = 0, cut = 0;
    for (const p of a.pics || []) {
      const s = String(p.src || "");
      if (!(s in got)) got[s] = (async () => {
        const plan = picPlan(s, from, here); if (!plan) return null; if (plan.src) return plan.src;
        try { const r = await fetchPic(plan.url, picName(s), api, { image: true }); return r ? r.src : null; } catch (e) { return null; }
      })();
      const v = await got[s];
      if (v) p.set(v); else { p.drop(); lost++; }
    }
    for (const l of a.links || []) { l.cut(); cut++; }
    return { data: out, lost, cut };
  }

  // ---------------------------------------------------------------- 그림(PNG)으로도 올리기
  /** 복사할 때 그림도 같이 올리는가 - 기본 켬. 끄기: localStorage nexa-clipPng = "0"(복사가 가벼워진다 - 서버가 화면을 찍지 않는다) */
  const pngOn = () => { try { return root.localStorage.getItem("nexa-clipPng") !== "0"; } catch (e) { return true; } };
  /** 요소를 복사할 때 PowerPoint 고유 형식(도형 · 표)도 같이 올리는가(슬라이드 · 서버 PC 에서 편집할 때만 - 서버가 그 PC 의 클립보드에 덧붙인다) - 기본 켬. 끄기: localStorage nexa-clipNative = "0" */
  const nativeOn = () => { try { return root.localStorage.getItem("nexa-clipNative") !== "0"; } catch (e) { return true; } };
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
   *  a = { html, plain, make() → Promise<Blob | null>, alive?(), after?() } - after = 쓰기가 끝난 뒤(됐든 안 됐든 · 이 쓰기가 클립보드를 통째로 바꾸므로 덧붙일 것은 이 뒤에). 그림을 못 만들었거나 그 사이 다른 것을 복사했으면(alive 가 false · 더 새 호출이 있음) 쓰지 않아 앞의 것이 그대로 남는다 → 시도했는가 */
  function writeWithPng(a) {
    const nc = root.navigator && root.navigator.clipboard, CI = root.ClipboardItem;
    if (!pngOn() || !nc || !nc.write || !CI || !root.Blob) return false;
    const seq = ++pngSeq;
    const png = Promise.resolve().then(a.make).then((b) => { if (!b) throw new Error("그림 없음"); if (seq !== pngSeq || (a.alive && !a.alive())) throw new Error("그 사이 다른 것을 복사"); return b; });
    png.catch(() => {});  // 아래 두 길이 각각 받는다 - 처리 안 된 거절 경고를 내지 않게
    const items = (p) => { const it = { "text/html": new root.Blob([a.html || ""], { type: "text/html" }), "image/png": p }; if (a.plain) it["text/plain"] = new root.Blob([a.plain], { type: "text/plain" }); return it; };
    const later = () => png.then((b) => nc.write([new CI(items(b))])).catch(() => {});  // ClipboardItem 이 Promise 를 받지 않는 브라우저 - 그림이 된 뒤에 쓴다
    // after 는 그림이 끝나고(됐든 안 됐든) 쓰기도 끝난 뒤에 한 번 - 쓰기가 그림을 기다리지 않고 먼저 끝나는 환경에서도 '복사 직후'의 호출과 겹치지 않게
    const done = () => { if (a.after) try { a.after(); } catch (err) { /* 덧붙이기 실패 - 복사는 됐다 */ } };
    const fin = () => png.then(done, done);
    try { nc.write([new CI(items(png))]).catch(later).then(fin); } catch (err) { later().then(fin); }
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

  // ---------------------------------------------------------------- 미리보기를 그림으로 복사(세 화면 공용 - 오른쪽 클릭 메뉴 두 항목)
  // 선명한 = 그 장/쪽의 100% 크기(슬라이드 1280 × 720) · 썸네일 = 지금 화면에 보이는 그 미리보기의 크기(CSS px). 그림 만들기(100% PNG)는 화면이 준다(make) -
  // 슬라이드는 서버 헤드리스 Chrome(/api/clip-png whole) · PowerPoint 렌더 미리보기는 렌더된 PNG 파일. 썸네일은 100% 그림을 canvas 로 줄인다.
  const SHOT = { full: "선명한 이미지로 복사(100%)", thumb: "썸네일 이미지로 복사(보이는 크기)" };
  /** 복사할 그림 크기 - which = "full" | "thumb" · full = 100% 크기 {w, h} · shown = 보이는 미리보기 {w, h} 또는 DOMRect({width, height}) → {w, h}(정수 · 1 이상).
   *  썸네일인데 보이는 크기를 모르면(0 · 숨김) 100% 크기 · 순수 함수 */
  function shotSize(which, full, shown) {
    const r = (v) => Math.max(1, Math.round(+v || 0)), f = { w: r(full && full.w), h: r(full && full.h) };
    if (which !== "thumb" || !shown) return f;
    const sw = +(shown.width != null ? shown.width : shown.w) || 0, sh = +(shown.height != null ? shown.height : shown.h) || 0;
    return sw > 0 && sh > 0 ? { w: r(sw), h: r(sh) } : f;
  }
  /** PNG(blob) → w × h 로 맞춘 PNG(같은 크기면 그대로). 크게 줄일 때는 절반씩 줄여 계단을 덜어 낸다 → Promise<Blob | null> */
  async function scalePng(blob, w, h) {
    if (!blob || !root.document) return null;
    const url = root.URL.createObjectURL(blob);
    try {
      const im = await loadImg(url); if (!im) return null;
      if (im.naturalWidth === w && im.naturalHeight === h) return blob;
      let src = im, sw = im.naturalWidth, sh = im.naturalHeight;
      const step = (cw, ch) => { const cv = root.document.createElement("canvas"); cv.width = cw; cv.height = ch; const g = cv.getContext("2d"); g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high"; g.drawImage(src, 0, 0, cw, ch); src = cv; sw = cw; sh = ch; return cv; };
      while (sw / 2 >= w && sh / 2 >= h) step(Math.round(sw / 2), Math.round(sh / 2));
      return await toBlob(step(w, h));
    } finally { root.URL.revokeObjectURL(url); }
  }
  /** 미리보기 한 장을 그림(image/png)으로 클립보드에 - 메뉴 누름(사용자 입력) 안에서 부른다. 그림은 Promise 로 넘겨 만드는 동안(1~3초) 기다린다.
   *  o = { make() → Promise<Blob>(100% PNG · 못 만들면 Error(까닭)를 던진다), full: {w, h}, shown() → {w, h} | DOMRect, say(msg, ms)(알림 - toast) } → Promise<{ok, w, h, error?}> */
  function shotCopy(o, which) {
    const say = (m, ms) => { try { if (o.say) o.say(m, ms); } catch (e) { /* 알림 실패는 무시 */ } };
    const nc = root.navigator && root.navigator.clipboard, CI = root.ClipboardItem;
    const size = shotSize(which, o.full, typeof o.shown === "function" ? o.shown() : o.shown);
    if (!nc || !nc.write || !CI || !root.Blob) {
      const m = "이 주소에서는 클립보드에 그림을 쓸 수 없습니다(https 또는 localhost 에서만 됩니다)"; say(m, 5000); return Promise.resolve({ ok: false, ...size, error: m });
    }
    say("이미지를 만드는 중…", 20000);
    const png = Promise.resolve().then(o.make)
      .then((b) => { if (!b) throw new Error("그림이 없습니다"); return scalePng(b, size.w, size.h); })
      .then((b) => { if (!b) throw new Error("그림 크기를 맞추지 못했습니다"); return b; });
    png.catch(() => {});  // 아래 쓰기가 받는다 - 처리 안 된 거절 경고를 내지 않게
    const write = (p) => nc.write([new CI({ "image/png": p })]);
    let w; try { w = write(png); } catch (e) { w = png.then(write); }  // ClipboardItem 이 Promise 를 받지 않는 브라우저 - 그림이 된 뒤에 쓴다
    return Promise.resolve(w).then(() => png).then(() => { say(`이미지를 복사했습니다(${size.w} × ${size.h})`, 3500); return { ok: true, ...size }; },
      (e) => png.then(() => null, (m) => m).then((mk) => {
        const why = (x) => String((x && x.message) || x || "").trim() || "?";
        const m = mk ? `이미지를 만들지 못했습니다 - ${why(mk)}`
          : e && e.name === "NotAllowedError" ? "클립보드에 쓰지 못했습니다 - 권한이 거절되었습니다(창에 초점이 있는지 · 주소 표시줄의 클립보드 권한을 확인하세요)"
          : `클립보드에 쓰지 못했습니다 - ${why(e)}`;
        say(m, 6000); return { ok: false, ...size, error: m };
      }));
  }
  /** 쪽 크기(mm) → 100% 크기(96dpi px · 정수) - 페이지 문서의 '선명한' 크기(A4 세로 = 794 × 1123) · 순수 함수 */
  function pagePx(box) { const k = 96 / 25.4, r = (v) => Math.max(1, Math.round((+v || 0) * k)); return { w: r(box && box.w), h: r(box && box.h) }; }
  /** 서버가 헤드리스 Chrome 으로 찍은 한 장 · 한 쪽(/api/clip-png) → 왼쪽 위 w × h 만 남긴 PNG(서버는 창을 넉넉히 잡는다). 저장된 문서를 찍으므로 flush()(고친 내용 저장 - 못 하면 false)를 먼저.
   *  a = { base, body(서버에 보낼 것), w, h, flush? } → Promise<Blob> · 실패는 Error(서버가 준 까닭 - Chrome 없음 501 등) */
  async function shotFetch(a) {
    if (a.flush && (await a.flush()) === false) throw new Error("저장하지 못해 그릴 수 없습니다");
    const r = await root.fetch((a.base || "") + "/api/clip-png", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(a.body) });
    if (!r.ok || !/^image\/png/.test(r.headers.get("Content-Type") || "")) { let m = "HTTP " + r.status; try { m = (await r.json()).error || m; } catch (e) { /* 글 없음 */ } throw new Error(m); }
    return cropPng(await r.blob(), a.w, a.h);
  }
  /** 미리보기 오른쪽 클릭 메뉴에 넣을 두 항목(공용 openMenu 항목 - 구분선 뒤) · o = shotCopy 의 o · lead === false 면 구분선 없이 */
  function shotItems(o, lead) {
    const it = [{ label: SHOT.full, act: () => shotCopy(o, "full") }, { label: SHOT.thumb, act: () => shotCopy(o, "thumb") }];
    return lead === false ? it : ["-", ...it];
  }

  // ---------------------------------------------------------------- 밖에서 온 것 · 글로 붙여넣기 · 골라 붙여넣기
  let shiftAt = 0;  // 마지막으로 Ctrl+Shift+V 를 누른 때 - paste 이벤트에는 Shift 가 실리지 않는다
  if (root.document && root.document.addEventListener) root.document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.shiftKey && !e.altKey && (e.key === "v" || e.key === "V")) shiftAt = Date.now(); }, true);
  /** 지금 붙여넣기가 '글로 붙여넣기'(Ctrl+Shift+V)인가 - 화면의 붙여넣기 처리기가 묻는다(표 · 그림으로 받지 않고 글로) */
  const asText = (consume) => { const on = Date.now() - shiftAt < 1500; if (consume) shiftAt = 0; return on; };  // consume - 이 붙여넣기에서 쓰고 끝(다음 Ctrl+V 를 글로 오인하지 않게)
  /** HTML 안의 첫 표 → 글 격자 [[글, …], …](네모꼴 · 합친 칸은 왼쪽 위 칸에 글 · 나머지는 빈 글) | null. PowerPoint · Excel · Word · 웹의 표 복사가 이 꼴로 온다.
   *  칸 자리 · 글 = 공용 낮은 층(HG.htmlGrid - colSpan · rowSpan 200 · 500 까지 · rowspan 은 표 끝까지). 엑셀 넘친 글(colspan + mso-ignore:colspan)은 htmlTable 과 같은 기준(규칙까지 합친 style - ignore "css")으로
   *  병합이 아니라 한 칸으로 읽는다 - 글은 원래 칸에 · 넘친 자리는 빈 글(Excel 에서 보이는 칸 자리와 같다) */
  function htmlGrid(html) {
    if (!html) return null;
    const g = HG.htmlGrid(html, { span: { maxCs: 200, maxRs: 500, ignore: "css" }, css: "clip", text: "flat" });
    if (!g || !g.rows || !g.cols) return null;
    return g.grid.map((r) => Array.from({ length: g.cols }, (_, i) => (r[i] === undefined || r[i].of ? "" : r[i].text)));
  }
  // CSS 색 · 선언 · 길이 = cssColor · cssDecl · cssPx(공용 낮은 층 nexa-htmlgrid.js - 위 HG)
  /** HTML 안의 첫 표를 서식까지 읽는다 → { rows: [[칸 | null(합친 칸에 가려짐)]], colW: [px], rowH: [px], rule: 선 색 | null } | null.
   *  칸 = { t: 글(문단은 줄바꿈), bg?, c?, b?, i?, al?(left | center | right), va?(top | middle | bottom), size?(pt), rs?, cs?, ff?(opt.face 일 때만 - 첫 글꼴 이름) }.
   *  PowerPoint · Excel · Word 는 칸 서식을 <style> 의 규칙(td · .oa1 · .xl65)과 칸 · 문단 · span 의 style 에 나눠 싣는다 - 규칙 → 클래스 → 인라인 순서로 합쳐 읽는다.
   *  칸 자리 · 칸 style · 표 찾기 = 공용 낮은 층(HG.htmlGrid - span 은 네 읽기와 같은 규칙 spanAttrs("3px" = 3 · rowspan 은 표 끝까지 - PG-185 ③) · 규칙까지 합친 mso-ignore - 남긴 차이). 여기는 표 객체 모형으로 옮기기만 */
  function htmlTable(html, opt) {
    if (!html) return null;
    const g = HG.htmlGrid(html, { span: { maxCs: 200, maxRs: 500, ignore: "css" }, css: "clip" }); if (!g) return null;
    const styleOf = g.styleOf, text = HG.flatText;
    const al = (v) => (/^(center|right|left)$/i.test(String(v || "")) ? String(v).toLowerCase() : null), va = (v) => (/^(top|middle|bottom)$/i.test(String(v || "")) ? String(v).toLowerCase() : /^center$/i.test(String(v || "")) ? "middle" : null);
    const rowH = [], cellW = [], borders = {}, made = new Map(), byRow = g.trs.map(() => []);
    for (const p of g.cells) byRow[p.r].push(p);
    g.trs.forEach((tr, r) => {
      const trS = styleOf(tr); let h = cssPx(trS.height) || cssPx(tr.getAttribute("height"));
      for (const p of byRow[r]) {
        const td = p.td, k = p.c, cs = p.occ, rs = p.rs, st = p.st;
        // 글자 서식은 글이 든 첫 span 에서(빈 span 이 앞에 있거나 한 칸에 span 이 여럿일 때 엉뚱한 기본값으로 떨어지지 않게) · <font color> 속성도 읽는다
        const sps = [...td.querySelectorAll("span, font")], spEl = sps.find((x) => String(x.textContent || "").trim()) || sps[0] || null;
        const ps = [...td.querySelectorAll("p, li")].filter((x) => !x.querySelector("p, li")), p0 = styleOf(ps[0]), sp = styleOf(spEl);  // 문단과 목록 항목(페이지 표 칸의 목록) - 안에 문단을 품은 항목은 그 문단으로
        if (spEl && !sp.color && spEl.getAttribute("color")) sp.color = spEl.getAttribute("color");
        const size = cssPx(sp["font-size"] || p0["font-size"] || st["font-size"]), wt = sp["font-weight"] || p0["font-weight"] || st["font-weight"] || "", fs = sp["font-style"] || st["font-style"] || "";
        const cell = { t: ps.length ? ps.map(text).join("\n").replace(/\n+$/, "") : text(td) };
        const bg = cssColor(st.background || st["background-color"] || td.getAttribute("bgcolor"), "fill"), col = HG.textColorOf(sp.color ? sp : p0.color ? p0 : st);  // windowtext · auto = 기본색 · 채움 없음("" - 공용 cssColor 규칙 · PG-185 ④) · Word '자동'(black + mso-color-alt:windowtext) = 기본색 · td 요소 규칙의 color 는 styleClip 이 뺀다
        if (bg) cell.bg = bg; if (col) cell.c = col;
        if (/bold|[6-9]00/i.test(wt) || td.querySelector("b, strong")) cell.b = true;
        if (/italic/i.test(fs) || td.querySelector("i, em")) cell.i = true;
        const a = al(p0["text-align"] || st["text-align"] || td.getAttribute("align")), v = va(st["vertical-align"] || td.getAttribute("valign"));
        if (a) cell.al = a; if (v) cell.va = v;
        if (size) cell.size = Math.round(size * 0.75 * 10) / 10;
        if (opt && opt.face) { const ff = faceOf(sp["font-family"] || p0["font-family"] || st["font-family"]); if (ff) cell.ff = ff; }  // 글꼴 이름도 크기 · 색과 같은 순서(span → 문단 → 칸 → 규칙)
        const ign = p.ign;  // 엑셀의 넘쳐 보이는 글(colspan + mso-ignore:colspan) = 병합 아님 - 나머지 자리는 빈칸
        if (rs > 1) cell.rs = rs; if (cs > 1 && !ign) cell.cs = cs;
        // rule 을 셀 때의 색 = 칸 선(bdOfCss)과 같은 읽기 - windowtext · auto · 색 없는 선 = #000000(전에는 cssColor 가 null 이라 rule 이 비어 bdFold 가 기본 선을 못 뺐다 · 0.25.224 PG-160d) · border-color 만 적힌 칸도 같은 규칙(cssColor "border" - PG-185 ④)
        const bv = st.border || st["border-bottom"], bs = bv ? bdOfCss(bv) : null, bc = bs ? (bs.w > 0 ? String(bs.c).toUpperCase() : null) : cssColor(st["border-color"], "border"); if (bc) borders[bc] = (borders[bc] || 0) + 1;
        // 칸 선(변마다 - F16): border-top … 가 있으면 그것 · 없으면 border. 모든 칸이 같으면 아래 bdFold 가 지운다(전과 같은 rule 하나)
        const bdv = {}; for (const [k2, s] of [["t", "top"], ["r", "right"], ["b", "bottom"], ["l", "left"]]) { const v2 = bdOfCss(st["border-" + s] != null ? st["border-" + s] : st.border); if (v2) bdv[k2] = v2; }
        if (Object.keys(bdv).length) cell.bd = bdv;
        if (cs === 1) { const w = cssPx(st.width) || cssPx(td.getAttribute("width")); if (w && !cellW[k]) cellW[k] = w; }
        if (!h && rs === 1) h = cssPx(st.height) || cssPx(td.getAttribute("height"));
        made.set(p, cell);
      }
      rowH[r] = h || 0;
    });
    // 격자 - 원점 = 칸 · 덮인 자리 = null(엑셀 넘친 글의 옆 자리는 빈칸 { t: "" }) · 빈 자리는 아래에서 빈칸으로
    const rows = g.grid.map((row) => { const o = []; row.forEach((x, i) => { if (x === undefined) return; if (!x.of) { o[i] = made.get(x); return; } o[i] = x.of.ign && i !== x.of.c ? { t: "" } : null; }); return o; });
    const m = Math.max(0, ...rows.map((r) => r.length)); if (!rows.length || !m) return null;
    const cols = g.colEls.map((el) => cssPx(styleOf(el).width) || cssPx(el.getAttribute("width")) || 0);
    const colW = Array.from({ length: m }, (_, i) => (cols.length === m && cols[i]) || cellW[i] || 0), known = colW.filter((v) => v > 0), avgW = known.length ? known.reduce((a, v) => a + v, 0) / known.length : 120;
    const knownH = rowH.filter((v) => v > 0), avgH = knownH.length ? knownH.reduce((a, v) => a + v, 0) / knownH.length : 28;
    // rule = 가장 많은 색(전과 같은 값) - 단 선이 있는데 보이는 선(맞닿은 변을 합친 것 - bdEdges)이 없는 자리가 있으면 rule 없이 아는 변을 모두 칸 선으로(PG-202 - 전에는 선이 있는 칸만 세어 rule 로 올려,
    // 일부 칸에만 선이 있는 표를 슬라이드에 붙이면 선이 없던 칸에도 rule 격자가 보였다). 모든 자리에 선이 있으면(색 · 굵기가 섞여도 · Word 처럼 맞닿은 변 한쪽이 none 이어도) · 선이 하나도 없는 표는 전과 같다
    const most = Object.keys(borders).sort((a, b) => borders[b] - borders[a])[0] || null, eg = bdEdges(rows), rule = eg.any && !eg.all ? null : most; bdFold(rows, rule);
    return { rows: rows.map((r) => Array.from({ length: m }, (_, i) => (r[i] === undefined ? { t: "" } : r[i]))), colW: colW.map((v) => v || avgW), rowH: rows.map((_, i) => rowH[i] || avgH), rule };
  }
  /** HTML 의 맨 바깥 표들 → [<table…>…</table> 글] (표 안의 표는 바깥 표에 든 채로) */
  function htmlTables(html) {
    const s = String(html || ""), re = /<(\/?)table\b[^>]*>/gi, out = []; let m, depth = 0, at = -1;
    while ((m = re.exec(s))) {
      if (!m[1]) { if (!depth) at = m.index; depth++; }
      else if (depth) { depth--; if (!depth && at >= 0) { out.push(s.slice(at, re.lastIndex)); at = -1; } }
    }
    return out;
  }
  /** 표와 글이 섞인 HTML(Word · 웹 · 페이지 본문 범위) → 차례대로 { parts: [{ kind: "text", text } | { kind: "table", tb(htmlTable 꼴) }], images: 빠진 그림 수 } | null.
   *  글 · 문단 나누기는 서식 있는 HTML 변환기(nexa-rich.js fromHtml - 페이지 붙여넣기와 같은 것)가 · 표는 htmlTable 이(서식째) 읽는다. 표 블록과 원문의 맨 바깥 표 수가 같으면
   *  원문 표 글(+ <style>)을, 아니면 그 표 블록을 다시 HTML 로(toHtml) 읽는다. 한 칸짜리 표(배치용)는 글로. NexaRich 가 없거나 표가 없으면 null (F2 - 전에는 첫 표만 남고 글은 버려졌다) */
  function htmlParts(html, opt) {
    // 그림 조각은 이 편집기(페이지 본문)가 복사한 것(F4)과 opt.files(Word 임시 파일 주소 → 이 작업 공간 경로 - clipFiles 가 받아 둔 것 · F18)에 있는 것만 - 그 밖(웹 그림 등)은 전처럼 개수만
    const R = root.NexaRich, own = /data-nexa-page="/.test(String(html || "")), files = opt && opt.files && typeof opt.files === "object" && Object.keys(opt.files).length ? opt.files : null, pics = !!(opt && opt.pics) && (own || !!files);
    if (!R || !html || !(/<table[\s>]/i.test(html) || (pics && /<img[\s>]|<v:imagedata\b/i.test(html)))) return null;
    let r = null, n = 0; try { r = R.fromHtml(html, { id: (p) => p + "x" + (++n) }); } catch (e) { r = null; }
    if (!r || !r.blocks || !r.blocks.length) return null;
    const raw = htmlTables(html), tbs = r.blocks.filter((b) => b.type === "table"), css = (String(html).match(/<style[\s\S]*?<\/style>/gi) || []).join("");
    const parts = []; let buf = [], k = 0, images = 0;
    // 글 조각 = 글(서식 없는 글 - 전과 같다) + 블록(슬라이드 글 표기로 옮길 때 - slideText · F8)
    const flush = () => { const t = R.toPlain(buf).replace(/\r\n?/g, "\n").replace(/^\n+|\s+$/g, ""), bs = buf; buf = []; if (!t.trim()) return; const last = parts[parts.length - 1]; if (last && last.kind === "text") { last.text += "\n" + t; last.blocks.push(...bs); } else parts.push({ kind: "text", text: t, blocks: bs }); };
    const pic = (im) => ({ kind: "image", src: (files && files[im.src]) || im.src, ...(im.w ? { w: im.w } : {}), ...(im.h ? { h: im.h } : {}), ...(im.alt ? { alt: im.alt } : {}) });  // w · h = mm(페이지 블록 단위)
    const usable = (s) => !!s && (own ? !/^(file|about|javascript|blob):/i.test(s) : !!(files && files[s]));
    for (const b of r.blocks) {
      if (pics && b.type === "image" && usable(b.src)) { flush(); parts.push(pic(b)); continue; }
      if (pics && b.type === "p" && (b.runs || []).some((x) => x.img && usable(x.img.src))) {  // 글자처럼 놓인 그림(페이지 본문 그림) - 문단 글 뒤에 그림 조각으로
        const txt = b.runs.filter((x) => !x.img);
        if (txt.some((x) => String(x.t).trim())) buf.push({ ...b, runs: txt });
        flush();
        for (const x of b.runs) if (x.img) { if (usable(x.img.src)) parts.push(pic(x.img)); else images++; }
        continue;
      }
      images += (R.imageSrcs([b]) || []).length;
      if (b.type !== "table") { buf.push(b); continue; }
      const src = raw.length === tbs.length ? css + raw[k] : R.toHtml([b]); k++;
      let tb = null; try { tb = htmlTable(src, opt); } catch (e) { tb = null; }
      // html = 읽은 표 글(<style> 포함) - 시트가 자기 표 읽기(parseHtmlTable)로 다시 읽는다(PG-179 - 표 하나만 붙일 때와 같은 결과)
      if (tb && tb.rows.length && (tb.rows.length > 1 || tb.rows[0].length > 1)) { flush(); parts.push({ kind: "table", tb, html: src }); }
      else buf.push(b);  // 한 칸짜리 · 못 읽은 표 = 글
    }
    flush();
    const base = /data-nexa-base="([^"]*)"/.exec(String(html));
    return parts.length ? { parts, images, ...(base ? { base: base[1].replace(/&amp;/g, "&").replace(/&quot;/g, "\"") } : {}) } : null;
  }
  /** htmlParts 조각 → 시트에 위에서 아래로 놓을 차례(PG-179 - Word 문단 + 표 → 시트에서 표 밖 문단이 사라졌다) · 순수 함수.
   *  글 조각 = 문단 하나가 한 행 한 칸(첫 열 · 문단 안 줄바꿈은 칸 안 줄바꿈 · 앞뒤 빈 문단은 뺀다) · 서식은 문단 통째일 때의 굵게 · 기울임 · 밑줄 · 취소선 · 글자색만(시트 표 읽기가 칸에 주는 수준).
   *  표 조각 = 그 아래 행부터 hOf(조각) 행(시트의 parseHtmlTable 행 수 · 없으면 tb 행 수) · 표 사이 빈 행 없음(Word 문서 순서 그대로).
   *  → [{ kind: "cell", r, text, style } | { kind: "table", r, part }] (r = 붙일 자리에서 몇 행 아래) */
  function sheetParts(parts, hOf) {
    const R = root.NexaRich, out = []; let r = 0;
    const styleOf = (b) => {
      const runs = (b.runs || []).filter((x) => !x.img && String(x.t || "").trim()), all = (k) => runs.length > 0 && runs.every((x) => !!x[k]), st = {};
      if (all("b")) st.b = true; if (all("i")) st.i = true; if (all("u")) st.u = true; if (all("s")) st.strike = true;
      const c = runs.length && typeof runs[0].c === "string" ? runs[0].c.toUpperCase() : "";
      if (/^#[0-9A-F]{6}$/.test(c) && c !== "#000000" && runs.every((x) => typeof x.c === "string" && x.c.toUpperCase() === c)) st.color = c;
      return st;
    };
    for (const p of parts || []) {
      if (!p) continue;
      if (p.kind === "table") { const h = Math.max(1, Math.round(+(hOf ? hOf(p) : 0)) || (p.tb && p.tb.rows ? p.tb.rows.length : 1)); out.push({ kind: "table", r, part: p }); r += h; continue; }
      if (p.kind !== "text") continue;
      const cells = [];
      if (R && Array.isArray(p.blocks) && p.blocks.length) {
        for (const b of p.blocks) {
          const t = R.toPlain([b]).replace(/\r\n?/g, "\n");
          if (b.type === "p") cells.push({ text: t.replace(/\s+$/, ""), style: styleOf(b) });
          else for (const line of t.split("\n")) cells.push({ text: line.replace(/\s+$/, ""), style: {} });
        }
      } else for (const line of String(p.text || "").split("\n")) cells.push({ text: line.replace(/\s+$/, ""), style: {} });
      while (cells.length && !cells[0].text.trim()) cells.shift();
      while (cells.length && !cells[cells.length - 1].text.trim()) cells.pop();
      for (const c of cells) out.push({ kind: "cell", r: r++, text: c.text, style: c.style });
    }
    return out;
  }
  /** HTML 의 그림 가운데 이 PC 파일 주소(file:// - Word 가 그림을 임시 파일 주소로 적는다)인 것 → [주소](같은 것은 한 번 · F18). 주소는 NexaRich.fromHtml 이 읽은 그대로(htmlParts · mapImages 의 열쇠와 같다) */
  function fileSrcs(html) {
    const R = root.NexaRich; if (!R || !html || !/file:/i.test(String(html))) return [];
    let r = null; try { r = R.fromHtml(String(html), {}); } catch (e) { r = null; }
    return r && r.blocks ? [...new Set((R.imageSrcs(r.blocks) || []).filter((s) => /^file:/i.test(String(s))))] : [];
  }
  /** Word 그림(file:// 임시 파일 주소)을 서버가 읽어 이 작업 공간에 저장한다(/api/clip-file - 이 PC 클립보드와 붙여넣기 글의 해시가 같을 때만 · 세 화면 공용 F18).
   *  a = { api(화면의 api 함수), deck, plain(붙여넣기 글 - 4글자 이상이어야 증명된다), urls } → Promise<{ [file 주소]: 작업 공간 경로 }>(못 받은 것은 없다 · 다른 기기 = 빈 객체) */
  async function clipFiles(a) {
    const map = {}, urls = [...new Set(((a && a.urls) || []).filter((s) => /^file:/i.test(String(s))))].slice(0, 60);
    const t = String((a && a.plain) || "").replace(/\r\n?/g, "\n").replace(/\n+$/, "");
    if (!urls.length || t.trim().length < 4 || !a.api || !a.deck || !root.crypto || !root.crypto.subtle || !root.TextEncoder) return map;
    try {
      const res = await a.api("POST", "/api/clip-file", { deck: a.deck, text: await sha256(new root.TextEncoder().encode(t)), urls });
      if (res && res.ok && res.data && res.data.srcs && typeof res.data.srcs === "object") for (const u of urls) if (typeof res.data.srcs[u] === "string" && res.data.srcs[u]) map[u] = res.data.srcs[u];
    } catch (e) { /* 그림 없이 */ }
    return map;
  }
  /** 붙여넣기 HTML 에서 이 작업 공간으로 받아 올 그림 주소 → [주소](같은 것은 한 번 · 세 화면 공용 기준 - F18). 주소는 NexaRich.fromHtml 이 읽은 그대로(htmlParts files · mapImages 의 열쇠).
   *  file:// = Word 임시 파일(서버가 /api/clip-file 로) · data:image = Word 가 file:// 로 적은 그림을 브라우저(Windows Chrome)가 읽어 넣은 것 - 실물 Word HTML 은
   *  <img src="data:image/png;base64,…"> 이고 file:// 는 VML 조건부 주석(<!--[if gte vml 1]> v:imagedata)에만 남아 읽히지 않는다(0.25.221 실물 F18 - fileSrcs 가 빈 목록이었다).
   *  data: 는 Word HTML(ProgId · Generator)일 때만 - 웹 · PowerPoint HTML 의 data: 그림은 전과 같다. Excel HTML = 빈 목록(표 · 칸 그림 길 그대로) */
  function pastePics(html) {
    const R = root.NexaRich, s = String(html || ""); if (!R || !s) return [];
    const app = appOf(s), word = app === "word";
    if (app === "excel" || !(/file:/i.test(s) || (word && /data:image\//i.test(s)))) return [];
    let r = null; try { r = R.fromHtml(s, {}); } catch (e) { r = null; }
    return r && r.blocks ? [...new Set((R.imageSrcs(r.blocks) || []).filter((x) => /^file:/i.test(String(x)) || (word && DATA_PIC.test(String(x)))))] : [];
  }
  const DATA_PIC = /^data:image\/(png|jpeg|gif);base64,/i;
  /** 붙여넣기 그림 주소들 → 이 작업 공간 경로(세 화면 공용 받기 - F18). file:// = clipFiles(서버가 이 PC 클립보드와 글 해시로 증명) · data:image(png · jpeg · gif) = 올리기(NexaImage.upload · 30개까지).
   *  a = { api, deck, plain, urls } → Promise<{ [주소]: 작업 공간 경로 }>(못 받은 것은 없다) */
  async function clipPics(a) {
    const urls = [...new Set(((a && a.urls) || []).map(String))], map = {};
    if (urls.some((u) => /^file:/i.test(u))) Object.assign(map, await clipFiles({ ...a, urls }));
    for (const u of urls.filter((x) => DATA_PIC.test(x)).slice(0, 30)) {
      try { const up = await fetchPic(u, "image.png", a.api, { image: true }); if (up && up.src) map[u] = up.src; } catch (e) { /* 뺀다 */ }
    }
    return map;
  }
  /** 웹 HTML 의 http(s) 그림 → 이 작업 공간에 받아 올리기(PG-163 · F19) - 브라우저가 받는다(fetchPic · CORS 가 막거나 그림이 아니면 못 받음). 서버가 주소를 대신 받지 않는다(SSRF).
   *  a = { api, urls, here(작업 공간 뿌리 절대 주소 - baseUrl), wait?(하나당 ms · 기본 6000) } → Promise<{ map: { [주소]: 작업 공간 경로 }, failed: [못 받은 주소] }>.
   *  이 작업 공간 자산 주소(picPlan src)는 경로 그대로 · 같은 주소는 한 번 · 30개까지(넘는 것은 failed) */
  async function webPics(a) {
    const urls = [...new Set(((a && a.urls) || []).map(String).filter((u) => /^https?:\/\//i.test(u) || u.startsWith("//")))], map = {}, failed = [], wait = a && a.wait > 0 ? a.wait : 6000;
    const h = String((a && a.here) || "").replace(/\/+$/, ""), og = (x) => { const m = /^https?:\/\/[^/]+/i.exec(x); return m ? m[0].toLowerCase() : ""; };
    await Promise.all(urls.map(async (u, k) => {
      // 같은 서버(origin) = 웹 그림이 아님 - 이 작업 공간 자산이면 경로로, 다른 작업 공간(/w/<id>/…)이면 절대 주소 그대로 · 받지도 세지도 않는다(D2 · 0.25.223 clip219 ⑦ - 서버 뿌리로 연 화면에서 /w/다른것 이 자기 자산으로 잡혔다)
      if (h && og(u) && og(u) === og(h)) { const rest = u.startsWith(h + "/") ? u.slice(h.length + 1) : null; if (rest && !(og(h) === h && /^w\/[^/]+\//.test(rest))) map[u] = rest; return; }
      const plan = picPlan(u, "", a && a.here);
      if (plan && plan.src) { map[u] = plan.src; return; }
      if (!plan || !plan.url || k >= 30 || !a.api) { failed.push(u); return; }
      try {
        const up = await Promise.race([fetchPic(plan.url, picName(u), a.api, { image: true }), new Promise((res) => root.setTimeout(() => res(null), wait))]);
        if (up && up.src) map[u] = up.src; else failed.push(u);
      } catch (e) { failed.push(u); }
    }));
    return { map, failed };
  }
  /** 이 편집기(페이지)가 복사한 그림 주소 → 이 작업 공간(here = 절대 주소 · 예: http://host/w/ws1)에서 쓸 길(F4) - 순수 함수.
   *  { src } = 이 작업 공간 자산 경로 그대로 · { url } = 받아서 올려야 함(다른 작업 공간 · 다른 서버 · data:) · null = 쓸 수 없음(file: 등).
   *  from = 복사한 쪽의 data-nexa-base(없으면 같은 곳으로 본다) */
  function picPlan(src, from, here) {
    const s = String(src || "").trim(), h = String(here || "").replace(/\/+$/, ""), f = String(from || "").replace(/\/+$/, "");
    if (!s || /^(file|about|javascript|blob):/i.test(s)) return null;
    if (/^data:image\//i.test(s)) return { url: s };
    if (/^[a-z][\w+.-]*:/i.test(s)) return h && s.startsWith(h + "/") ? { src: s.slice(h.length + 1) } : /^https?:/i.test(s) ? { url: s } : null;
    if (s.startsWith("//")) return { url: "https:" + s };
    const origin = (u) => { const m = /^[a-z][\w+.-]*:\/\/[^/]+/i.exec(u); return m ? m[0] : ""; };
    if (s.startsWith("/")) { const p = h.slice(origin(h).length); return p && s.startsWith(p + "/") ? { src: s.slice(p.length + 1) } : { url: (origin(f) || origin(h)) + s }; }
    return !f || f === h ? { src: s } : { url: f + "/" + s };
  }

  // ---------------------------------------------------------------- 서식 있는 글 → 슬라이드 글 요소(F8)
  // 슬라이드 글 요소(render.js textLines · common.py 같은 규칙)가 이미 가진 표기로만 옮긴다 - 새 필드 · 새 요소 종류를 만들지 않는다:
  //   줄 안 = **굵게** *기울임* __밑줄__ ~~취소선~~ ^{위} _{아래} [[#색|글]] [[bg:#색|글]] [[#색,bg:#색|글]] [[link:주소|글]] · 요소 = align · color · size · bold
  /** 슬라이드 글 표기 막기 - 규칙은 Render.markEsc 하나(PG-183 · studio.js rawText 도 그것을 부른다). Render 가 없는 화면(페이지 · 시트) · 단위 검사에서만 뒤의 사본 */
  const markEsc = (t) => (root.Render && root.Render.markEsc ? root.Render.markEsc(t) : String(t == null ? "" : t).replace(/\*/g, "*\u200a").replace(/(=(?==)|_(?=[_{])|~(?=~)|\[(?=\[)|\](?=\])|\^(?=\{))/g, "$1\u200b").replace(/\{page\}/g, "{\u200bpage}"));
  const HEX6 = /^#[0-9a-f]{6}$/i, DELIM = /[*_~=[\]^{}]/, ZW = "\u200b";
  const HEAD_PX = { title: 40, h1: 32, h2: 28, h3: 24 }, BUL = ["•", "◦", "▪"];
  // 표기 생성 규칙(잇기 · 감싸기 · 기울임)은 Render.markJoin · markWrap · markItalic 하나(PG-183 - NexaText.toMarkup 과 같은 함수). Render 가 없는 화면 · 단위 검사에서만 아래 사본(같은 규칙 - 바꾸면 같이)
  const RM = () => (root.Render && root.Render.markJoin ? root.Render : null);
  /** 조각들 잇기 - 앞 조각 끝과 뒷 조각 앞이 둘 다 표기 글자(* _ ~ = [ ] ^ { })면 사이에 폭 없는 빈칸(앞뒤 표기가 붙어 잘못 읽히지 않게) */
  const joinMarks = (list) => (RM() ? RM().markJoin(list) : list.reduce((a, s) => (a && s && DELIM.test(a.slice(-1)) && DELIM.test(s[0]) ? a + ZW + s : a + s), ""));
  /** 감싸기 - 안 글이 닫는 표기의 첫 글자로 끝나면 사이에 폭 없는 빈칸(Render.markWrap) */
  const wrapMark = (a, inner, z) => (RM() ? RM().markWrap(a, inner, z) : a + inner + (inner && z && inner.slice(-1) === z[0] ? ZW : "") + z);
  /** 기울임 - 앞뒤 빈칸은 밖 · 양쪽 폭 없는 빈칸 · 안 글이 비었거나 별이 있으면 null(Render.markItalic) */
  const italicMark = (s) => { if (RM()) return RM().markItalic(s); const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(String(s)); return m[2] && !m[2].includes("*") ? m[1] + ZW + "*" + m[2] + "*" + ZW + m[3] : null; };
  /** 글 조각 하나 → 슬라이드 글 표기. r = nexa-rich 글 조각 서식(b i u s sup sub c hl link), base = 요소 글자색(같으면 적지 않음), lost = 버린 것 모음 */
  function markRun(text, r, base, lost) {
    let s = markEsc(text); if (!s) return "";
    const wrap = wrapMark;  // 안 글이 닫는 표기 글자로 끝나면 닫는 표기와 붙지 않게
    const link = r.link && /^(https?:|mailto:)\S+$/i.test(r.link) && !/[|\]]/.test(r.link) ? r.link : null;
    if (r.link && !link) lost.add("link");
    if (r.sup || r.sub) { if (s.includes("}")) lost.add("sup/sub"); else s = wrap(r.sup ? "^{" : "_{", s, "}"); }
    if (r.i) {  // *기울임* - 안 글은 빈칸으로 시작 · 끝나지 않고 * 가 없어야 한다(render.js · common.py MARK) · 앞뒤에 폭 없는 빈칸(앞뒤 글자가 낱말 글자 · 별이어도 읽히게)
      const it = italicMark(s); if (it != null) s = it; else if (s.trim()) lost.add("italic");
    }
    if (r.s) s = wrap("~~", s, "~~");
    if (r.u && !link) s = wrap("__", s, "__");
    if (r.b) s = wrap("**", s, "**");
    const c = r.c && HEX6.test(r.c) ? r.c.toUpperCase() : null, bg = r.hl && HEX6.test(r.hl) ? r.hl.toUpperCase() : null;
    if (r.c && !c) lost.add("color-token");
    if (r.hl && !bg) lost.add("highlight-token");
    const col = c && c !== base ? c : null;
    if (link) { if (col || bg) lost.add("link-color"); return wrap(`[[link:${link}|`, s, "]]"); }
    if (col || bg) s = wrap(`[[${col && bg ? `${col},bg:${bg}` : col || "bg:" + bg}|`, s, "]]");
    return s;
  }
  /** 페이지 블록(nexa-rich fromHtml · htmlParts 의 글 조각 blocks) → 슬라이드 글 요소 필드 { text(표기 막음까지 끝난 글), rich, align?, color?, size?, bold?, lost[버린 서식] } - 순수 함수(F8).
   *  rich = 서식 없는 글과 다른 것이 있다. false 면 text = 서식 없는 글(htmlParts 의 text 를 rawText 한 것과 같다) - 부르는 쪽은 전과 같은 길로.
   *  목록 = 글머리 · 번호 글자 + 수준마다 빈칸 4 · 제목 문단 = 굵게(모두 같은 제목이면 요소 굵게 + 크기) · 맞춤 · 글자색 = 모든 문단 · 글자가 한 값일 때만 요소에 */
  function slideText(blocks) {
    const R = root.NexaRich, paras = [], lost = new Set();
    const flat = (bs) => { for (const b of bs || []) { if (!b) continue; if (b.type === "p") paras.push(b); else if (b.type === "table") for (const row of b.rows || []) for (const cl of row.cells || []) flat(cl.blocks); else if (b.type === "image") { lost.add("image"); if (b.caption) paras.push({ type: "p", runs: [{ t: String(b.caption) }] }); } } };
    flat(blocks);
    const words = (b) => (b.runs || []).filter((x) => !x.img && String(x.t || "").trim());
    const full = paras.filter((b) => words(b).length);
    const plainText = () => markEsc((R ? R.toPlain(blocks) : full.map((b) => (b.runs || []).filter((x) => !x.img).map((x) => x.t).join("")).join("\n")).replace(/\r\n?/g, "\n").replace(/^\n+|\s+$/g, ""));
    if (!full.length) return { text: plainText(), rich: false, lost: [...lost] };
    // 요소 수준 - 모든 문단이 같은 값일 때만
    const hd = full.every((b) => HEAD_PX[b.style] && b.style === full[0].style) ? full[0].style : null;
    const al = full.every((b) => (b.align || "left") === (full[0].align || "left")) ? full[0].align || "left" : null;
    if (!al) lost.add("align-mixed");
    const colors = new Set(full.flatMap((b) => words(b).map((x) => (x.c && HEX6.test(x.c) ? x.c.toUpperCase() : ""))));
    const color = colors.size === 1 && [...colors][0] ? [...colors][0] : null;
    const fields = { ...(al === "center" || al === "right" ? { align: al } : al && al !== "left" ? (lost.add("justify"), {}) : {}), ...(color ? { color } : {}), ...(hd ? { size: HEAD_PX[hd], bold: true } : {}) };
    const lines = []; let cnt = [], rich = Object.keys(fields).length > 0;
    for (const b of paras) {
      for (const k of ["indent", "first", "fill"]) if (b[k]) lost.add(k);
      if (b.style === "quote" || b.style === "caption") lost.add(b.style);
      let pre = "", cont = "";
      if (b.list) {
        const lv = Math.max(0, Math.min(8, +b.list.level || 0)), kind = b.list.kind;
        cnt = cnt.slice(0, lv + 1); while (cnt.length < lv + 1) cnt.push(0);
        cnt[lv] = kind === "number" ? cnt[lv] + 1 : 0;
        const mark = kind === "number" ? cnt[lv] + "." : kind === "check" ? (b.list.done ? "☑" : "☐") : BUL[lv % BUL.length];
        pre = "    ".repeat(lv) + mark + " "; cont = "    ".repeat(lv) + " ".repeat(mark.length + 1);
      } else cnt = [];
      const head = !hd && HEAD_PX[b.style];  // 제목 문단(요소 전체가 같은 제목이 아니면) = 그 줄 굵게
      const segs = [[]];
      for (const x of b.runs || []) {
        if (x.img) { lost.add("image"); continue; }
        if (x.font) lost.add("font"); if (x.size) lost.add("size"); if (x.ruby) lost.add("ruby");
        String(x.t == null ? "" : x.t).split("\n").forEach((piece, i) => { if (i) segs.push([]); if (piece) segs[segs.length - 1].push({ ...x, t: piece, ...(head ? { b: true } : {}) }); });
      }
      segs.forEach((sg, i) => {
        const marked = sg.map((x) => markRun(x.t, x, color, lost)), raw = sg.map((x) => markEsc(x.t));
        if (marked.join("") !== raw.join("")) rich = true;
        lines.push((i ? cont : pre) + joinMarks(marked));
      });
      if (pre) rich = true;
    }
    if (!rich) return { text: plainText(), rich: false, lost: [...lost] };
    while (lines.length && !lines[0].trim()) lines.shift();
    while (lines.length && !lines[lines.length - 1].trim()) lines.pop();
    return { text: lines.join("\n"), rich: true, ...fields, lost: [...lost] };
  }
  /** 슬라이드 글(표기가 든 글) → 페이지 블록 [{ type: "p", align?, runs: [{ t, b?, i?, u?, s?, sup?, sub?, c?, hl?, link?, size? }] }] | null(글 없음) - slideText 의 반대 방향(F6 ③ · 공용 모형 rich).
   *  runs = Render.runs(슬라이드 화면의 표기 해석 - 규칙을 여기에 다시 두지 않는다) · col = 색 → #RRGGBB | null(토큰 풀기 - 못 풀면 뺀다).
   *  el = 요소 단위 { align, size(pt), bold, color(#hex) } - 크기 · 굵게 · 글자색은 run 마다 · 맞춤은 문단에. 줄 = 문단. 글 링크는 https · mailto 만(슬라이드 번호 #3 은 페이지에 뜻이 없다).
   *  표기를 막은 글자(별 뒤 U+200A · 겹친 표기 사이 U+200B)와 기울임 앞뒤의 폭 없는 빈칸은 run 에 남기지 않는다(PG-175) */
  function slideRich(text, el, runs, col) {
    if (typeof text !== "string" || !text.trim() || typeof runs !== "function") return null;
    const e = el || {}, cf = typeof col === "function" ? col : (v) => (typeof v === "string" && HEX6.test(v) ? v.toUpperCase() : null), al = e.align && e.align !== "left" ? e.align : "";
    const base = { ...(e.size ? { size: e.size } : {}), ...(e.bold ? { b: true } : {}), ...(e.color && cf(e.color) ? { c: cf(e.color) } : {}) };
    const blocks = text.split("\n").map((line) => {
      const out = [];
      for (const [t, st0] of runs(line)) {
        const st = st0 || {}, s = zwOff(t); if (!s) continue;
        const c = st.color ? cf(st.color) : null, hl = st.bg ? cf(st.bg) : null, ln = typeof st.link === "string" && /^(https?:|mailto:)\S+$/i.test(st.link) ? st.link : null;
        out.push({ t: s, ...base, ...(st.bold ? { b: true } : {}), ...(st.italic ? { i: true } : {}), ...(st.underline ? { u: true } : {}), ...(st.strike ? { s: true } : {}), ...(st.sup ? { sup: true } : {}), ...(st.sub ? { sub: true } : {}), ...(c ? { c } : {}), ...(hl ? { hl } : {}), ...(ln ? { link: ln } : {}) });
      }
      return { type: "p", ...(al ? { align: al } : {}), runs: out };
    });
    return blocks.some((b) => b.runs.length) ? blocks : null;
  }
  /** 슬라이드 글 편집 중 고른 글(nexa-text 블록 사본 - 줄 = 문단 · runs 서식 b i u s sup sub c hl link) → { html, plain } | null - 페이지 · Word 에 서식째(PG-175).
   *  전에는 브라우저 기본 복사라 표기를 막은 글자(별 뒤 U+200A · 기울임 앞뒤와 겹친 표기 사이의 U+200B)가 글 · HTML 에 그대로 실렸다 - 여기서 뺀다.
   *  col = 색 토큰 → #RRGGBB | null(못 풀면 뺀다) · 글 링크는 https · mailto 만 · 슬라이드 글꼴 역할(font)은 다른 곳에 뜻이 없어 뺀다. HTML = NexaRich.toHtml(페이지 본문 복사와 같은 꼴 - 받는 페이지는 블록 그대로) */
  function slideCopy(blocks, col) {
    const R = root.NexaRich; if (!R || !Array.isArray(blocks)) return null;
    const cf = typeof col === "function" ? col : (v) => (typeof v === "string" && HEX6.test(v) ? v.toUpperCase() : null);
    const bs = blocks.filter((b) => b && b.type === "p").map((b, k) => ({ id: "s" + (k + 1), type: "p", ...(b.align ? { align: b.align } : {}), runs: (b.runs || []).filter((r) => r && !r.img).map((r) => {
      const o = { ...r, t: zwOff(r.t) };
      for (const k2 of ["c", "hl"]) if (o[k2]) { const v = cf(o[k2]); if (v && HEX6.test(v)) o[k2] = v.toUpperCase(); else delete o[k2]; }
      if (o.link && !(typeof o.link === "string" && /^(https?:|mailto:)\S+$/i.test(o.link))) delete o.link;
      delete o.font; delete o.img;
      return o;
    }).filter((r) => r.t) }));
    if (!bs.some((b) => b.runs.length)) return null;
    return { html: R.toHtml(bs, {}), plain: R.toPlain(bs) };
  }
  /** 표가 없는 서식 있는 HTML(Word · 웹 · 페이지 본문 · PowerPoint 글) → slideText 결과 | null(서식이 없거나 옮길 것이 없음 - 부르는 쪽은 전처럼 서식 없는 글로). Excel · 여러 칸 표는 null (F8) */
  function htmlSlideText(html) {
    const R = root.NexaRich; if (!R || !html || appOf(html) === "excel") return null;
    let r = null; try { r = R.fromHtml(html, {}); } catch (e) { r = null; }
    if (!r || !r.blocks || !r.blocks.length || !r.rich) return null;
    if (r.blocks.some((b) => b.type === "table" && !((b.rows || []).length === 1 && (b.rows[0].cells || []).length === 1))) return null;
    const st = slideText(r.blocks);
    return st.rich && st.text.trim() ? st : null;
  }
  /** 그림 주소들 → 위에서 아래로 이어 그린 PNG(원래 크기 · 4000px 안으로) - 페이지 본문에서 그림만 골라 복사할 때 클립보드에 그림도(F4) → Promise<Blob | null> */
  async function picPng(urls) {
    if (!root.document) return null;
    const ims = (await Promise.all((urls || []).slice(0, 20).map(loadImg))).filter((im) => im && im.naturalWidth && im.naturalHeight); if (!ims.length) return null;
    const W = Math.max(...ims.map((im) => im.naturalWidth)), H = ims.reduce((a, im) => a + im.naturalHeight, 0), k = Math.min(1, 4000 / W, 4000 / H);
    const cv = root.document.createElement("canvas"); cv.width = Math.max(1, Math.round(W * k)); cv.height = Math.max(1, Math.round(H * k));
    const g = cv.getContext("2d"); if (!g) return null;
    let y = 0; for (const im of ims) { const w = im.naturalWidth * k, h = im.naturalHeight * k; g.drawImage(im, 0, y, w, h); y += h; }
    return toBlob(cv);
  }
  /** 붙여넣기 HTML 을 만든 프로그램 → "powerpoint" | "word" | "excel" | ""(그 밖 · 모름) - Office 가 싣는 <meta name=ProgId> · <meta name=Generator> 로 */
  // appOf(html) = 공용 낮은 층(nexa-htmlgrid.js - 위 HG)
  // Word · Excel HTML 에 그림이 아닌 그리기 개체(글 상자 · 도형 - VML)가 있는가. 그림(_x0000_t75)과 도형 틀 선언(v:shapetype)은 빼고 본다
  const DRAWING = /<v:(?:rect|roundrect|oval|line|polyline|curve|arc|group|textbox)\b|<v:shape\b(?![^>]*_x0000_t75)/i;
  /** 그림 파일과 글이 같이 왔을 때 글이 먼저인가(F12 · 세 화면 공용) - Excel 의 칸(한 칸 포함 - Excel 은 칸 그림을 같이 싣는다) · 한 칸짜리 표 HTML 이면 글.
   *  Word 글 + 그림 · PowerPoint 도형(글 없음) · 갈무리 그림(글 없음)은 거짓(그림 길 그대로). 페이지 · 시트는 글이 있으면 이미 글이 먼저다 */
  function textOverPic(a) {
    const html = String((a && a.html) || ""), t = String((a && a.plain) || "").trim();
    if (!t) return false;
    if (appOf(html) === "excel") return true;
    return /<table[\s>]/i.test(html) && (html.match(/<t[dh][\s>]/gi) || []).length === 1;
  }
  /** 붙여넣기에서 PowerPoint 도형 길(pptPaste - 서버 /api/clip-paste)을 먼저 물어볼 것인가(세 화면 공용 판정 - F3). a = { html, plain, png(File | null) }.
   *  묻지 않는다: 그림도 4글자 이상의 글도 없음 · nexa 개체 복사(표식) · HTML 에 표(표 길이 먼저 - DR-P44) · Word · Excel 의 글(그리기 개체가 없는 보통 글 · 표 - 글 · 표 길로) ·
   *  그림 없이 글만인데 PowerPoint 에서 온 HTML 이 아님. 그 밖(그림이 있음 · PowerPoint 글)은 묻는다 - 서버가 이 PC 클립보드의 PowerPoint 고유 형식과 해시로 가른다 */
  function pptAsk(a) {
    const html = String((a && a.html) || ""), t = String((a && a.plain) || "").trim(), png = !!(a && a.png);
    if (!png && t.length < 4) return false;
    if (MARK.test(html) || /<table[\s>]/i.test(html)) return false;
    const app = appOf(html);
    if ((app === "word" || app === "excel") && t && !DRAWING.test(html)) return false;
    if (!png && app !== "powerpoint") return false;
    return true;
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
.nxc-list button:not([disabled]):hover,.nxc-list button:not([disabled]):focus{border-color:var(--accent,var(--p,#2563eb));outline:none;box-shadow:0 0 0 3px color-mix(in srgb,var(--accent,var(--p,#2563eb)) 16%,transparent)}
.nxc-list button span{font-size:12px;opacity:.72}
.nxc-list button[disabled]{opacity:.5;cursor:default}
.nxc-opt{display:flex;gap:8px;align-items:flex-start;margin-top:12px;font-size:12px;line-height:1.45}
.nxc-opt input{margin:2px 0 0}
.nxc-opt span{opacity:.72}
.nxc-foot{display:flex;justify-content:flex-end;margin-top:10px}
.nxc-foot button{padding:6px 14px;border-radius:999px;border:1px solid var(--line,#d5dae1);background:transparent;color:inherit;cursor:pointer;font:inherit}`;
  /** 고르기 창 - opts = [[값, 이름, 설명, 끈 까닭?], …](까닭이 있으면 그 항목은 눌리지 않고 설명 대신 까닭) → 고른 값 | null(취소 · Esc · 바깥 누름). 아래에 '복사할 때 그림도 같이 올리기' 스위치(④) */
  function choose(opts) {
    return new Promise((done) => {
      const doc = root.document;
      if (!doc.getElementById("nxc-css")) { const st = doc.createElement("style"); st.id = "nxc-css"; st.textContent = CSS2; doc.head.appendChild(st); }
      const back = doc.createElement("div"); back.className = "nxc-back dlg";  // .dlg - 화면의 키 처리가 대화 상자 안의 키를 건드리지 않게(공용 가드)
      back.innerHTML = `<div class="nxc-dlg" role="dialog" aria-modal="true"><h3>골라 붙여넣기</h3><div class="nxc-list">${opts.map(([v, l, h, no]) => `<button type="button" data-v="${esc(v)}"${no ? " disabled" : ""}><b>${esc(l)}</b><span>${esc(no || h)}</span></button>`).join("")}</div>`
        + `<label class="nxc-opt"><input type="checkbox" data-png${pngOn() ? " checked" : ""}><span>복사할 때 그림도 같이 올리기 - 다른 프로그램에 그림으로 붙일 수 있습니다(끄면 복사가 가벼워집니다)</span></label>`
        + `<div class="nxc-foot"><button type="button" data-v="">취소</button></div></div>`;
      const prev = doc.activeElement;
      const close = (v) => { back.remove(); doc.removeEventListener("keydown", key, true); if (prev && prev.focus && doc.contains(prev)) try { prev.focus(); } catch (e) { /* 그대로 */ } done(v || null); };
      const key = (e) => { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(null); } };
      back.addEventListener("click", (e) => { const b = e.target.closest && e.target.closest("button[data-v]"); if (b && !b.disabled) close(b.dataset.v); else if (e.target === back) close(null); });
      back.querySelector("[data-png]").addEventListener("change", (e) => { try { root.localStorage.setItem("nexa-clipPng", e.target.checked ? "1" : "0"); } catch (err) { /* 저장소 없음 */ } });
      doc.addEventListener("keydown", key, true); doc.body.appendChild(back);
      const first = back.querySelector(".nxc-list button:not([disabled])") || back.querySelector(".nxc-foot button"); if (first) first.focus();
    });
  }
  /** 골라 붙여넣기(Ctrl+Alt+V) - 시스템 클립보드를 읽어 있는 형식 가운데서 고르게 한다: 개체 · 표(편집 가능) / 그림 / 글.
   *  a = { pasteAs(mode, data) - mode = default | face | picture | text | (more 의 값) · data = { png, file, html, plain, grid, table, tableFace, rec } · toast · face · off?({ table | picture | text | object: 끈 까닭 } - F9) · more?(data) → 더할 항목(PG-165) }.
   *  face = 화면이 '원본 글꼴 유지'를 받는가(슬라이드만) - 밖에서 온 HTML 표에 글꼴 이름이 하나라도 있으면 항목 face 를 보이고 data.tableFace(htmlTable 의 { face: true } 결과)를 준다 */
  async function special(a) {
    const say = (m, ms) => { if (a.toast) a.toast(m, ms || 3500); };
    let d = null; try { d = await readAll(); } catch (e) { d = null; }
    if (!d) { say("클립보드를 읽지 못했습니다 - 브라우저가 권한을 물으면 허용해 주세요(https 또는 localhost 에서만 됩니다)", 5000); return null; }
    d.rec = match({ getData: (k) => (k === "text/html" ? d.html : k === "text/plain" ? d.plain : "") }, true);
    d.table = htmlTable(d.html); d.grid = htmlGrid(d.html) || tsvGrid(d.plain);  // table = 서식까지 읽은 표(슬라이드 표 객체로) · grid = 글 격자
    const canPic = !!(d.png || (d.rec && d.rec.portable && d.rec.portable.some((it) => it.kind !== "other"))), opts = [];
    if (d.rec) opts.push(["default", "개체로", "복사한 개체 그대로 - 편집할 수 있습니다"]);
    // PowerPoint 도형(이 PC 클립보드의 고유 형식) - 화면이 a.ppt 를 주면(슬라이드) Ctrl+V 와 같은 공용 판정(pptAsk)일 때 '개체로'(mode ppt · F17). 화면의 pasteAs 가 pptPaste 길을 탄다
    const pptOk = !d.rec && !!a.ppt && pptAsk({ html: d.html, plain: d.plain, png: d.png });
    if (pptOk) opts.push(["ppt", "개체로", "PowerPoint 도형 그대로 - 편집할 수 있는 요소로"]);
    if (!d.rec && d.grid) opts.push(["default", "표로", "편집할 수 있는 표(시트는 셀)로"]);
    // 화면이 더하는 항목(a.more(d) → [[값, 이름, 설명, 끈 까닭?], …] - 시트의 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기 · PG-165). 고르면 그 값이 화면의 pasteAs mode 로 간다
    if (typeof a.more === "function") { let more = []; try { more = a.more(d) || []; } catch (e) { more = []; } for (const o of more) if (Array.isArray(o) && o[0] && o[1]) opts.push(o.slice(0, 4)); }
    if (a.face && !d.rec && d.table) {  // PowerPoint 의 '원본 서식 유지' - 표로와 같은 길이되 글꼴은 덱 글꼴 대신 복사한 곳의 글꼴 이름(face)
      const tf = htmlTable(d.html, { face: true });
      if (tf && tf.rows.some((r) => r.some((c) => c && c.ff))) { d.tableFace = tf; opts.push(["face", "원본 글꼴 유지", "서식 있는 표로 - 글꼴은 복사한 곳의 글꼴 이름 그대로"]); }
    }
    if (canPic) opts.push(["picture", "그림으로", "보이는 모양 그대로 그림 한 장으로"]);
    if (d.plain && d.plain.trim()) opts.push(["text", "글로", "서식 없이 글만"]);
    if (!opts.length) { say("붙여넣을 것이 없습니다"); return null; }
    // 이 자리에서 쓸 수 없는 항목은 끄고 까닭을 보인다(F9 - 화면이 a.off = { table | picture | text | object: 까닭 } · 표 = 표로 · 원본 글꼴 유지 / object = 개체로)
    const off = a.off || {}, offOf = (v) => off[v === "face" || (v === "default" && !d.rec) ? "table" : v === "default" ? "object" : v] || "";
    for (const o of opts) { const no = offOf(o[0]); if (no) o[3] = no; }
    const pOpt = opts.find((o) => o[0] === "ppt"), pNo = pOpt ? pptOffWhy(off) : "";  // PowerPoint '개체로' - 서버 PC 가 아니라고 본 뒤 · 설정으로 끔 · 화면이 끈 개체 자리면 까닭과 함께 끈다(F9 방식)
    if (pNo) pOpt[3] = pNo;
    const mode = await choose(opts); if (!mode) return null;
    if (mode === "picture" && !d.png && d.rec) d.png = await draw(d.rec.portable);
    if (mode === "picture" && !d.png) { say("그림을 만들지 못했습니다"); return null; }
    if (d.png) { const t = new Date(), p2 = (n) => String(n).padStart(2, "0"); d.file = new root.File([d.png], `clip-${p2(t.getHours())}${p2(t.getMinutes())}${p2(t.getSeconds())}.png`, { type: "image/png" }); }
    return a.pasteAs(mode, d);
  }
  // ---------------------------------------------------------------- PowerPoint 고유 형식(세 화면 공용 - 서버 /api/clip-native · /api/clip-paste)
  /* 복사: 고른 개체(공용 모형)를 슬라이드 요소 꼴로 바꿔 서버에 보내면, 서버가 이 PC 클립보드에 PowerPoint 형식(표 = Art::Table · 그 밖 = Art::GVML)을 덧붙인다(clip_native.py).
     붙여넣기: 붙여넣기에서 받은 그림(또는 4글자 이상의 글)의 sha256 을 보내면, 서버가 이 PC 클립보드의 것과 같을 때만 PowerPoint 도형을 슬라이드 요소로 바꿔 준다(clip_paste.py) -
     슬라이드는 그대로 넣고 페이지 · 시트는 공용 모형으로 바꿔(portableOf) 제 개체로 넣는다. 서버 PC 에서 편집할 때만 된다(다른 기기 = gone · nomatch → 몇 번 뒤 묻지 않는다).
     끄기 = localStorage nexa-clipNative = "0" · 작업 공간 nativeClipboard: false(off) */
  const PPT = { off: false, ok: false, gone: 0, pOff: false, pOk: false, miss: 0 };
  // Excel 수식 받기(/api/clip-sheet)의 상태 - PowerPoint 붙여넣기(PPT.pOff)와 따로(F11 - 뜻이 다른 두 판정을 한 플래그로 쓰지 않는다)
  const XL = { off: false, ok: false, miss: 0 };
  // 낮춰 붙일 때의 까닭 알림(F10 · F11) - 화면이 onNotice(toast)로 알림 함수를 준다. once 면 그 열쇠는 이 창에서 한 번만(새로 고치면 다시)
  let sayFn = null; const said = new Set();
  function onNotice(fn) { sayFn = typeof fn === "function" ? fn : null; }
  // 한 번뿐인 까닭 알림(once)은 NOTICE_MS 뒤에 띄운다 - 대체 길의 결과 알림('그림 1개를 … 넣었습니다')이 먼저 보이고 그 뒤 까닭이 덮게(바로 띄우면 결과 알림에 덮여 안 보인다 · PG-173).
  // 매번 뜨는 짧은 알림(once === false - 시간 넘김)은 그 자리에서 바로
  // 대기 중인 까닭 알림은 차례로(wait) - 사이에 짧은 알림이 뜨면 그 시각부터 다시 잰다(가장 최근 알림이 NOTICE_MS 는 보인 뒤 까닭 · 지우지 않는다 - once 가 이미 찍혀 있어 지우면 다시는 못 본다)
  const NOTICE_MS = 1200, wait = []; let tmr = null;
  const gap = () => (root.__nxNoticeMs != null ? +root.__nxNoticeMs : NOTICE_MS);  // __nxNoticeMs = 시험 갈고리
  function arm() { if (tmr && root.clearTimeout) root.clearTimeout(tmr); tmr = wait.length ? root.setTimeout(fire, gap()) : null; }
  function fire() { tmr = null; const say = wait.shift(); if (say) say(); arm(); }  // 하나 띄우고 다음 것은 다시 한 간격 뒤(띄우는 동안 tmr = null 이라 그 토스트의 bump 는 아무것도 안 함)
  /** 방금 다른 알림이 떴다 - 대기 중인 까닭이 있으면 지금부터 다시 잰다(없으면 아무것도 안 함). 편집기 토스트(nexa-shell toast)가 부른다 */
  function bump() { if (tmr) arm(); }
  function notice(k, msg, once) {
    if (!sayFn || (once !== false && said.has(k))) return false;
    said.add(k);
    const fn = sayFn, say = () => { try { fn(msg, 5000); } catch (e) { /* 알림 실패는 무시 */ } };
    if (!root.setTimeout) say();
    else if (once === false) { say(); bump(); }  // 짧은 알림은 바로 · 대기 중인 까닭은 뒤로 미룸
    else { wait.push(say); if (!tmr) arm(); }
    return true;
  }
  /** 작업 공간 뿌리의 절대 주소(끝에 /) - base = '/w/<id>' 또는 ''(직접 연 서버 = 서버 뿌리). 복사의 data-nexa-base · 붙일 때의 '여기'가 같은 규칙(D1) */
  function baseUrl(base) { try { return new URL(String(base || "").replace(/\/+$/, "") + "/", root.location ? root.location.href : "http://localhost/").href; } catch (e) { return String(base || "") + "/"; } }
  const NOTE = {
    pptIn: "PowerPoint 고유 형식은 서버 PC 에서 편집할 때만 읽힙니다 - 이 기기에서는 PowerPoint 도형 · 표가 그림(또는 글)으로 붙습니다",
    pptOut: "PowerPoint 고유 형식은 서버 PC 에서 복사할 때만 실립니다 - 이 기기에서 복사한 것은 PowerPoint 에 그림 · HTML 로 붙습니다",
    xl: "수식은 서버 PC 에서 편집할 때만 따라옵니다 - 이 기기에서는 수식 대신 값으로 붙였습니다",
    xlSlow: "수식을 제때 받지 못해 값으로 붙였습니다 - 수식이 필요하면 다시 붙여 넣으세요",
    pptSet: "PowerPoint 고유 형식 주고받기가 꺼져 있습니다 - 그림 · 글로 붙여 주세요",
    // 받는 화면에 없는 종류를 그림으로 붙였을 때(F13 - 서버가 차트를 뺐고 남은 것이 없어 그림으로)
    chartPic: "차트는 그림으로 넣었습니다 - 이 화면에는 차트 개체가 없습니다",
    // 큰 범위 복사에서 상한 때문에 빠진 형식(F25 - 이 창에서 한 번)
    bigPic: "범위가 커서 그림 · PowerPoint 표 형식은 싣지 않았습니다 - 다른 프로그램에는 글 · HTML 표로 붙습니다",
    bigXls: "범위가 커서 Excel 형식은 싣지 않았습니다 - Excel 에는 HTML 표로 붙습니다(수식은 값으로)",
    bigNative: "복사한 것이 커서 PowerPoint 고유 형식은 싣지 않았습니다 - PowerPoint 에는 그림 · HTML 로 붙습니다",
  };
  /** 골라 붙여넣기의 PowerPoint '개체로'를 끌 까닭 | ""(F17) - 화면이 끈 개체 자리(off.object) · 설정으로 끔 · 다른 기기로 본 뒤(PPT.pOff) */
  function pptOffWhy(off) { return (off && off.object) || (!nativeOn() ? NOTE.pptSet : PPT.pOff ? NOTE.pptIn : ""); }
  /** 큰 범위 복사에서 상한 때문에 형식이 빠졌다 - 그 까닭을 이 창에서 한 번 알린다(F25). what = "pic"(3000칸 · 4000px - 그림과 PowerPoint 표) | "xls"(5만 칸 - Excel XML) | "native"(본문 3.5MB).
   *  그 형식을 원래 싣지 않는 때(그림 끔 · 고유 형식 끔 · 다른 기기로 본 뒤)에는 알리지 않는다 → 알렸는가 */
  function bigNote(what) {
    const nat = !PPT.off && nativeOn();
    if (what === "pic" ? !(pngOn() || nat) : !nat) return false;
    return notice("big:" + what, what === "xls" ? NOTE.bigXls : what === "native" ? NOTE.bigNative : NOTE.bigPic);
  }
  const pxOfPt = (pt, d) => (pt ? Math.round(+pt * PT_PX * 10) / 10 : d);  // 공용 모형 글자 크기 · 선 두께(pt) → 슬라이드 px (PT_PX = 1pt 의 px)
  /** 칸 선(cells[][].bd = { t, r, b, l: 변 } - bdSide) → 슬라이드 표 객체 borders [[행, 열, 변, 색, 굵기 px, 종류?]](종류 = dash · dot 일 때만 · double 은 실선) - 격자선 위에 덮인다(common.table_cell_styles · render.js 같은 규칙).
   *  선 없음({ w: 0 })과 모르는 변은 싣지 않는다(격자선 그대로 - 슬라이드 borders 에 '선 지움'이 없다 · 0 굵기는 PPTX 에서 가는 선이 될 수 있다). nr · nc = 옮길 행 · 열 수 */
  function bdBorders(cells, nr, nc) {
    const out = [];
    for (let i = 0; i < nr; i++) for (let j = 0; j < nc; j++) {
      const b = cells && cells[i] && cells[i][j] && cells[i][j].bd; if (!b || typeof b !== "object") continue;
      for (const k of BD_SIDES) { const s = NB.fromClip(b[k]); if (!s || !(s.w > 0)) continue; const v = NB.toSlideSide(s); out.push([i, j, k.toUpperCase(), v[0], Math.max(0.5, Math.min(20, v[1])), ...v.slice(2)]); }  // 껍데기(codec fromClip → toSlideSide)
    }
    return out;
  }
  /** 칸 선(bdBorders 와 같은 입력 · 같은 값) → 표 객체 칸 bd 격자 nr × nc [[{ T, B, L, R: [색, 굵기 px, 종류?] } | null]] - 붙여넣은 표 객체의 칸 선 자리(PG-134 ⑤ ⑥ · DR-P51).
   *  0.26.8 부터 칸 자신의 bd 가 격자(gridLines)를 이기므로(tableCellStyles · table_cell_styles) 덧씌우기 borders 대신 칸 bd 에 둔다 - 테두리 창 '지우기' · '이 변만' 이 칸 bd 로 다룬다 */
  function bdCells(cells, nr, nc) {
    const g = Array.from({ length: nr }, () => Array(nc).fill(null));
    for (const [i, j, K, ...v] of bdBorders(cells, nr, nc)) (g[i][j] = g[i][j] || {})[K] = v;
    return g;
  }
  /** 공용 모형의 표 → 슬라이드 표 객체(table-obj) - 열 너비 · 행 높이 · 칸 서식(b · i · c · bg · al · va · size) · 병합(spans) · 칸 선은 칸 bd(bdCells - 전에는 덧씌우기 borders) */
  function tableObj(it) {
    const rows = it.rows || [], nc = Math.max(1, ...rows.map((r) => r.length)), cw = Array.isArray(it.colW) && it.colW.length === nc ? it.colW : Array(nc).fill(Math.max(40, (+it.w || nc * 120) / nc));
    const rh = Array.isArray(it.rowH) && it.rowH.length === rows.length ? it.rowH : Array(rows.length).fill(Math.max(20, (+it.h || rows.length * 28) / Math.max(1, rows.length)));
    const span = {}; for (const sp of it.spans || []) span[sp.r + ":" + sp.c] = [sp.rs || 1, sp.cs || 1];
    const bdg = bdCells(it.cells, rows.length, nc);
    return { type: "table-obj", x: +it.x || 0, y: +it.y || 0, w: +it.w || cw.reduce((a, v) => a + v, 0), h: +it.h || rh.reduce((a, v) => a + v, 0), cols: cw.map((w) => ({ w: Math.max(1, Math.round(w)) })),
      rows: rows.map((r, i) => ({ h: Math.max(1, Math.round(rh[i])), cells: Array.from({ length: nc }, (_, j) => {
        const c = (it.cells && it.cells[i] && it.cells[i][j]) || {}, raw = String(r[j] == null ? "" : r[j]);
        const v = c.u ? raw.split("\n").map((x) => (x ? `__${x}__` : x)).join("\n") : raw, o = { v };  // 밑줄 = 슬라이드 글 표기 __…__(줄마다 - PPTX run u="sng" · portableOf 의 unmark 가 벗긴다)
        if (c.bg) o.fill = c.bg; if (c.c) o.color = c.c; if (c.b) o.bold = true; if (c.i) o.italic = true;
        if (c.al && c.al !== "left") o.align = c.al; if (c.va && c.va !== "middle") o.valign = c.va; if (c.size) o.size = pxOfPt(c.size);
        if (span[i + ":" + j]) o.span = span[i + ":" + j];
        if (bdg[i][j]) o.bd = bdg[i][j];
        return Object.keys(o).length === 1 ? v : o;
      }) })), style: { header: false, gridLines: true, size: 14, ...(it.rule ? { rule: it.rule } : {}) } };
  }
  /** 공용 모형 → 슬라이드 요소(서버 clip_native 가 받는 꼴 · px · 색 #RRGGBB). other 는 뺀다 */
  function slideEls(list) {
    const out = [];
    for (const it of list || []) {
      const b = { x: +it.x || 0, y: +it.y || 0, w: +it.w || 0, h: +it.h || 0, ...(it.kind !== "table" && rotNorm(it.rot) ? { rot: rotNorm(it.rot) } : {}) };  // 회전 = 요소 rot(PPTX 내보내기와 같은 xfrm - F6) · 선은 아래에서 x1 … 로 다시 만든다
      const txt = (el) => { if (it.text) Object.assign(el, { text: String(it.text), size: pxOfPt(it.size, 14), ...(it.color ? { color: it.color } : {}), ...(it.bold ? { bold: true } : {}), ...(it.align ? { align: it.align } : {}) }); return el; };
      if (it.kind === "image" && it.src) out.push({ type: "image", ...b, src: it.src, ...(it.crop ? { crop: it.crop } : {}), ...(typeof it.opacity === "number" ? { opacity: it.opacity } : {}), ...(root.NexaShape && root.NexaShape.fxPortable ? root.NexaShape.fxPortable(it, "image") : {}) });  // 톤 · 효과(0.26.63)
      else if (it.kind === "table") out.push(tableObj(it));
      else if (it.kind === "text") out.push(txt({ type: "text", ...b, valign: "top" }));
      else if (it.kind === "shape" && (it.shape === "line" || it.shape === "arrow")) {
        const ln = it.line || {}; delete b.rot; const el = { type: it.shape, x1: b.x, y1: it.flip ? b.y + b.h : b.y, x2: b.x + b.w, y2: it.flip ? b.y : b.y + b.h, color: ln.c || "#333333", width: Math.max(0.5, (+ln.w || 1) * PT_PX) };
        if (it.shape === "arrow") el.head = it.head || "end"; if (ln.dash) el.dash = ln.dash;
        Object.assign(el, { x: Math.min(el.x1, el.x2), y: Math.min(el.y1, el.y2), w: Math.abs(el.x2 - el.x1), h: Math.abs(el.y2 - el.y1) }); out.push(el);
      } else if (it.kind === "shape") {
        const el = { type: it.shape === "ellipse" ? "ellipse" : "rect", ...b, ...(it.shape === "round" ? { radius: Math.round(Math.min(b.w, b.h) * 0.15) } : {}) };
        if (it.fill) el.fill = it.fill;
        if (it.line && it.line.c) Object.assign(el, { stroke: it.line.c, strokeWidth: Math.max(0.5, (+it.line.w || 1) * PT_PX), ...(it.line.dash ? { strokeDash: it.line.dash } : {}) });
        Object.assign(el, (root.NexaShape && root.NexaShape.fxPortable ? root.NexaShape.fxPortable(it, "shape") : {}));  // 도형 효과(0.26.63)
        if (!el.fill && !el.stroke && it.text && el.type === "rect") el.type = "text";
        out.push(txt(Object.assign(el, { valign: "middle", ...(it.text && !it.align ? { align: "center" } : {}) })));
      }
    }
    return out.map((el, i) => ({ id: "n" + (i + 1), ...el }));
  }
  /** 슬라이드 글 표기를 막으려 넣은 글자(별 뒤 U+200A · 겹친 표기 사이와 기울임 앞뒤의 U+200B)를 벗긴 글 - 슬라이드 복사가 싣는 text/plain · 공용 모형 글(PG-174).
   *  요소의 원 글 · 같은 화면 사본(rec.data) · PPTX 내보내기에는 쓰지 않는다(표기 막음이 거기서는 필요하다) */
  const zwOff = (t) => (root.Render && root.Render.markUnesc ? root.Render.markUnesc(t) : String(t == null ? "" : t).replace(/\* /g, "*").replace(/[ ​]/g, ""));
  /** 공용 모형 목록의 글(text · 표 rows · label · alt)에 zwOff - 새 목록(원본은 그대로) · rich run 은 slideRich 가 이미 벗겼다 */
  function zwPortable(list) {
    if (!Array.isArray(list)) return list;
    return list.map((it) => {
      if (!it || typeof it !== "object") return it;
      const o = { ...it };
      for (const k of ["text", "label", "alt"]) if (typeof o[k] === "string") o[k] = zwOff(o[k]);
      if (Array.isArray(o.rows)) o.rows = o.rows.map((r) => (Array.isArray(r) ? r.map((c) => (typeof c === "string" ? zwOff(c) : c)) : r));
      return o;
    });
  }
  /** 슬라이드 서식 표기(** __ ~~ *기울임* [[색|글]] - 서버 clip_paste 가 만든 글)를 벗긴 글 */
  const unmark = (t) => String(t == null ? "" : t).replace(/\*\u200a/g, "\u0001").replace(/\[\[[^|\]]*\|/g, "").replace(/\]\]/g, "").replace(/\*\*|__|~~/g, "").replace(/\*/g, "").replace(/\u0001/g, "*").replace(/[\u200a\u200b]/g, "");
  /** 슬라이드 요소(서버가 바꾼 PowerPoint 도형) → 공용 모형(페이지 · 시트가 제 개체로 넣는다) → { list, approx[바꾸지 못하거나 비슷하게 바꾼 것] } */
  function portableOf(els, base) {
    const list = [], approx = [], url = (src) => { try { return new root.URL((base || "") + "/" + src, root.location.href).href; } catch (e) { return ""; } };
    const pt = (px) => (px ? Math.round((+px / PT_PX) * 2) / 2 : undefined);
    const font = (el) => ({ ...(el.size ? { size: pt(el.size) } : {}), ...(el.bold ? { bold: true } : {}), ...(/^#[0-9a-f]{6}$/i.test(el.color || "") ? { color: el.color } : {}), ...(el.align ? { align: el.align } : {}) });
    const col = (v) => (typeof v === "string" && /^#[0-9a-f]{6}/i.test(v) ? v.slice(0, 7) : null);
    const walk = (el, ox, oy) => {
      const b = { x: ox + (+el.x || 0), y: oy + (+el.y || 0), w: +el.w || 0, h: +el.h || 0, ...(el.type !== "group" && rotNorm(el.rot) ? { rot: rotNorm(el.rot) } : {}) };  // 회전(F6 - clip_paste 가 xfrm rot 을 준다 · 묶음 회전은 풀지 않는다 · 선 · 표는 받는 쪽이 버린다)
      if (el.type === "group") { for (const c of el.children || []) walk(c, b.x, b.y); return; }
      if (el.type === "line" || el.type === "arrow") {
        const x1 = ox + el.x1, y1 = oy + el.y1, x2 = ox + el.x2, y2 = oy + el.y2, swap = x1 > x2 || (x1 === x2 && y1 > y2);
        let head = el.type === "arrow" ? el.head || "end" : "none"; if (swap) head = head === "end" ? "start" : head === "start" ? "end" : head;
        list.push({ kind: "shape", x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), shape: head === "none" ? "line" : "arrow", ...((x2 - x1) * (y2 - y1) < 0 ? { flip: true } : {}),
          ...(head !== "none" && head !== "end" ? { head } : {}), line: { c: col(el.color) || "#333333", w: Math.max(0.5, Math.round(((+el.width || 1) / PT_PX) * 2) / 2), ...(el.dash ? { dash: el.dash } : {}) } });
        return;
      }
      if (el.type === "curve" && Array.isArray(el.points) && el.points.length >= 2) {  // 꺾은선 - 페이지 · 시트에 없다 → 조각마다 선(마지막 조각만 화살 머리)
        approx.push("꺾은선 → 선 조각");
        for (let i = 1; i < el.points.length; i++) {
          const [ax, ay] = el.points[i - 1], [bx, by] = el.points[i], last = i === el.points.length - 1;
          walk({ type: last && el.head === "end" ? "arrow" : "line", x1: b.x + ax, y1: b.y + ay, x2: b.x + bx, y2: b.y + by, color: el.color, width: el.width }, 0, 0);
        }
        return;
      }
      if (el.type === "image") { list.push({ kind: "image", ...b, src: el.src, url: url(el.src), ...(el.crop ? { crop: el.crop } : {}), ...(typeof el.opacity === "number" ? { opacity: el.opacity } : {}), ...(el.alt ? { alt: el.alt } : {}), ...(root.NexaShape && root.NexaShape.fxPortable ? root.NexaShape.fxPortable({ ...el, effectColor: col(el.effectColor), frameColor: col(el.frameColor) }, "image") : {}) }); return; }  // 톤 · 효과(0.26.63)
      if (el.type === "table-obj") {
        const rows = (el.rows || []).map((r) => (Array.isArray(r) ? r : r.cells || []).map((c) => unmark(c && typeof c === "object" ? c.v : c)));
        const cells = (el.rows || []).map((r) => (Array.isArray(r) ? r : r.cells || []).map((c) => (c && typeof c === "object" ? { ...(c.bold ? { b: true } : {}), ...(c.italic ? { i: true } : {}), ...(col(c.color) ? { c: col(c.color) } : {}), ...(col(c.fill) ? { bg: col(c.fill) } : {}), ...(c.align ? { al: c.align } : {}), ...(/^(top|bottom)$/.test(c.valign || "") ? { va: c.valign } : {}), ...(c.size ? { size: pt(c.size) } : {}) } : {})));
        // 병합(칸의 span [행 수, 열 수]) - 받는 화면(페이지 표 · 시트 병합)이 되살린다(F1)
        const spans = []; (el.rows || []).forEach((r, i) => (Array.isArray(r) ? r : r.cells || []).forEach((c, j) => { const s = c && typeof c === "object" && Array.isArray(c.span) ? c.span : null; if (s && ((+s[0] || 1) > 1 || (+s[1] || 1) > 1)) spans.push({ r: i, c: j, rs: Math.max(1, +s[0] || 1), cs: Math.max(1, +s[1] || 1) }); }));
        const rule = col(el.style && el.style.rule);
        // 칸 선(F16) - 칸 bd({ T: [색, px, 종류?] }) 위에 표 borders [[행, 열, 변, 색?, 굵기?, 종류?]](행 · 열 null · "*" = 줄 전체 - render.js tableCellStyles 와 같은 덮기) → 칸 bd(px). 모두 같으면 bdFold 가 rule 하나로
        const tix = (v) => (v == null || v === "" || v === "*" ? null : Number.isInteger(+v) && +v >= 0 ? +v : false);
        cells.forEach((r, i) => r.forEach((cl, j) => { const src = (el.rows[i] && (Array.isArray(el.rows[i]) ? el.rows[i] : el.rows[i].cells || [])[j]) || null; const b = src && typeof src === "object" ? bdOfSlide(src.bd, col) : null; if (b) cl.bd = b; }));
        for (const bb of el.borders || []) {
          if (!Array.isArray(bb) || bb.length < 3) continue;
          const r = tix(bb[0]), c = tix(bb[1]), sd = String(bb[2] || "").toUpperCase(), cc = col(bb.length > 3 && bb[3] ? bb[3] : rule), ln = cc ? NB.toClip({ ...NB.fromSlideSide(["", bb[4], bb[5]]), c: cc }) : null;  // codec(슬라이드 변 → 클립 변)
          if (r === false || c === false || !sd || !cc) continue;
          cells.forEach((row, i) => { if (r != null && i !== r) return; row.forEach((cl, j) => { if (c != null && j !== c) return; const b = { ...(cl.bd || {}) }; for (const K of sd) if ("TBLR".includes(K)) b[K.toLowerCase()] = { ...ln }; cl.bd = b; }); });
        }
        bdFold(cells, rule);
        list.push({ kind: "table", ...b, rows, cells, colW: (el.cols || []).map((c) => +c.w || 1), rowH: (el.rows || []).map((r) => +r.h || 1), ...(spans.length ? { spans } : {}), ...(rule ? { rule } : {}) });
        return;
      }
      const text = el.text != null && String(el.text) !== "" ? unmark(el.text) : "";
      if (el.type === "text") { list.push({ kind: "text", ...b, text, ...font(el) }); return; }
      if (el.type === "shape") approx.push("도형 모양 → 사각형");
      const f = col(typeof el.fill === "string" ? el.fill : el.fill && el.fill.gradient && el.fill.gradient.stops && el.fill.gradient.stops[0] && el.fill.gradient.stops[0][1]);
      list.push({ kind: "shape", ...b, shape: el.type === "ellipse" ? "ellipse" : el.radius ? "round" : "rect", ...(f ? { fill: f } : {}),
        line: el.stroke && col(el.stroke) ? { c: col(el.stroke), w: Math.max(0.5, Math.round(((+el.strokeWidth || 1) / PT_PX) * 2) / 2), ...(el.strokeDash ? { dash: el.strokeDash } : {}) } : null, ...(text ? { text, ...font(el) } : {}) });
    };
    for (const el of els || []) walk(el, 0, 0);
    return { list, approx: [...new Set(approx)] };
  }
  /** 복사한 것에 PowerPoint 형식을 덧붙여 달라고 서버에 - a = { base, deck, els(슬라이드 요소), marker(그 복사의 표식 id), n?, fontPreset?, alive?() }. 결과는 기다리지 않는다 */
  function nativeSend(a) {
    if (PPT.off || !nativeOn() || !a || !a.deck || !a.marker || !Array.isArray(a.els) || (a.alive && !a.alive())) return;
    const els = a.els.filter((el) => el && el.type); if (!els.length) return;  // 차트도 보낸다(서버가 차트 부품 + 내장 워크북을 싣는다)
    const body = JSON.stringify({ deck: a.deck, n: a.n || 1, els, marker: a.marker, fontPreset: a.fontPreset || "" });
    if (body.length > 3500000) { bigNote("native"); return; }  // 서버 상한(4MB) - 빠졌다고 한 번 알린다(F25)
    root.fetch((a.base || "") + "/api/clip-native", { method: "POST", headers: { "Content-Type": "application/json" }, body })
      .then((r) => (r.ok ? r.json() : { off: r.status === 404 }))
      .then((j) => {
        if (j.ok) { PPT.ok = true; PPT.gone = 0; }
        else if (j.off || (j.reason === "gone" && !PPT.ok && ++PPT.gone >= 3)) {  // 세 번 내리 안 되면 다른 기기로 본다
          PPT.off = true;
          if (j.reason === "gone" || j.reason === "platform") notice("pptOut", NOTE.pptOut);  // 까닭을 한 번 알린다(F10) - 설정으로 끈 것(disabled) · 허브(404)는 알리지 않는다
        }
      }).catch(() => {});
  }
  const pngCore = (u8) => { if (u8.length < 8 || u8[0] !== 0x89 || u8[1] !== 0x50) return u8; for (let i = 8; i + 8 <= u8.length;) { const n = (u8[i] << 24 | u8[i + 1] << 16 | u8[i + 2] << 8 | u8[i + 3]) >>> 0, t = String.fromCharCode(u8[i + 4], u8[i + 5], u8[i + 6], u8[i + 7]); i += 12 + n; if (t === "IEND") return u8.subarray(0, i); } return u8; };
  const sha256 = async (u8) => [...new Uint8Array(await root.crypto.subtle.digest("SHA-256", u8))].map((x) => x.toString(16).padStart(2, "0")).join("");
  /** 붙여넣기 - PowerPoint 도형이면 요소로 받는다. a = { base, deck, png(File | null), plain, html?(못 읽었을 때 PowerPoint 것이면 까닭 알림 - F10), done(els, skipped), fallback() } → 받았으면 true(처리는 비동기 - 안 되면 fallback).
   *  그림(또는 4글자 이상의 글)의 해시가 서버 PC 클립보드의 것과 같을 때만 서버가 바꿔 준다. 그림이 있는데 세 번 내리 nomatch 면(다른 기기) 그 뒤로 묻지 않는다 */
  function pptPaste(a) {
    if (PPT.pOff || !nativeOn() || !root.crypto || !root.crypto.subtle || !a || !a.deck) return false;
    const t = String(a.plain || "").replace(/\r\n?/g, "\n").replace(/\n+$/, ""), png = a.png || null;
    if (!png && t.trim().length < 4) return false;
    (async () => {
      let j = null;
      try {
        const body = { deck: a.deck, ...(a.chart ? { chart: true } : {}), ...(a.face ? { face: true } : {}) };  // face = 원본 글꼴 이름도 받는다(서버가 요소 · 표 칸에 face)  // chart = 차트를 차트 요소로 받는다(슬라이드만 - 페이지 · 시트에는 차트 개체가 없어 그림으로 붙는다)
        if (png) body.png = await sha256(pngCore(new Uint8Array(await png.arrayBuffer())));
        if (t.trim().length >= 4) body.text = await sha256(new root.TextEncoder().encode(t));
        const r = await root.fetch((a.base || "") + "/api/clip-paste", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        j = r.ok ? await r.json() : { off: r.status === 404 };
      } catch (err) { j = null; }
      if (j && j.ok && Array.isArray(j.els) && j.els.length) { PPT.pOk = true; PPT.miss = 0; try { a.done(j.els, j.skipped || []); } catch (err) { a.fallback(); } return; }
      const was = PPT.pOff;
      if (j && (j.off || (j.reason === "nomatch" && !PPT.pOk && png && ++PPT.miss >= 3))) PPT.pOff = true;
      // 다른 기기로 볼 때(끄기로 바뀐 때) 또는 PowerPoint 가 올린 HTML(a.html)인데 못 읽었을 때 까닭을 한 번 알린다(F10) - 설정으로 끈 것 · 허브(404)는 알리지 않는다
      if (j && !PPT.pOk && (j.reason === "nomatch" || j.reason === "platform") && ((PPT.pOff && !was) || appOf(a.html) === "powerpoint")) notice("pptIn", NOTE.pptIn);
      a.fallback();
      // 서버가 받는 화면에 없는 종류(차트 - 페이지 · 시트)를 빼고 남은 것이 없어 그림으로 붙였다 - 결과 알림('그림을 넣었습니다') 뒤에 까닭을(F13 - 전에는 '차트'를 버렸다)
      if (j && j.reason === "empty" && png && Array.isArray(j.skipped) && j.skipped.includes("차트")) notice("pptChart:" + (++chartSeq), NOTE.chartPic);
    })();
    return true;
  }
  let chartSeq = 0;  // 차트 알림은 붙일 때마다(열쇠를 새로 - once 의 '결과 알림 뒤에 띄우기'만 쓴다)
  // ---------------------------------------------------------------- Excel 수식(0.25.202 - 서버 /api/clip-sheet) - Excel 은 HTML 에 계산값만 싣는다
  const colA = (c) => { let s = ""; c += 1; while (c > 0) { const m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = Math.floor((c - 1) / 26); } return s; };
  /** R1C1 수식 → A1 수식(r, c = 그 칸의 0 기준 자리). R[n]·C[n] = 상대(그 칸 기준) · R5·C3 = 절대($) · 행 전체(R1:R3) · 열 전체(C2:C4).
   *  글("…")과 따옴표 시트 이름('…')은 그대로. 시트 밖으로 나가는 참조면 null */
  function r1c1ToA1(f, r, c) {
    let bad = false;
    const part = (v, base) => (v == null || v === "" ? { n: base, abs: false } : v[0] === "[" ? { n: base + parseInt(v.slice(1, -1), 10), abs: false } : { n: parseInt(v, 10) - 1, abs: true });
    const rowS = (p) => { if (p.n < 0 || p.n > 1048575) bad = true; return (p.abs ? "$" : "") + (p.n + 1); };
    const colS = (p) => { if (p.n < 0 || p.n > 16383) bad = true; return (p.abs ? "$" : "") + (p.n >= 0 ? colA(p.n) : "A"); };
    const re = /(^|[^A-Za-z0-9_$.])(?:R(\[-?\d+\]|\d+)?C(\[-?\d+\]|\d+)?|R(\[-?\d+\]|\d+)?:R(\[-?\d+\]|\d+)?|C(\[-?\d+\]|\d+)?:C(\[-?\d+\]|\d+)?)(?![A-Za-z0-9_(])/g;
    const conv = (s) => s.replace(re, (m, pre, rr, cc, r1, r2, c1, c2) => {
      const body = m.slice(pre.length);
      if (!body.includes(":")) return pre + colS(part(cc, c)) + rowS(part(rr, r));
      if (body[0] === "R") return pre + rowS(part(r1, r)) + ":" + rowS(part(r2, r));
      return pre + colS(part(c1, c)) + ":" + colS(part(c2, c));
    });
    const out = String(f).split(/("(?:[^"]|"")*"|'(?:[^']|'')*')/).map((s, k) => (k % 2 ? s : conv(s))).join("");
    return bad ? null : out;
  }
  /** Excel 에서 복사한 범위의 수식을 서버에서 받는다 - a = { base, deck, plain, quiet?(값으로 붙는다는 알림을 내지 않음 - PG-181) } → Promise<{formulas: [[행, 열, R1C1]], rows, cols} | null>(서버 PC 에서 편집하고 글이 4글자 이상일 때만 · 1.5초 넘으면 null) */
  //   상태는 XL(PowerPoint 의 PPT.pOff 와 따로 - F11) · 다른 기기(nomatch · platform)로 보이면 까닭을 한 번 · 시간을 넘기면 그때마다 짧게 알린다(onNotice). 글이 4글자 미만이면 묻지도 알리지도 않는다(수식이 있는지 알 수 없다)
  async function xlFormulas(a) {
    if (XL.off || !nativeOn() || !root.crypto || !root.crypto.subtle || !a || !a.deck) return null;
    const t = String(a.plain || "").replace(/\r\n?/g, "\n").replace(/\n+$/, ""); if (t.trim().length < 4) return null;
    const SLOW = {};
    const work = (async () => {
      try {
        const body = { deck: a.deck, text: await sha256(new root.TextEncoder().encode(t)) };
        const r = await root.fetch((a.base || "") + "/api/clip-sheet", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        const j = r.ok ? await r.json() : { off: r.status === 404 };
        if (j && j.ok) { XL.ok = true; XL.miss = 0; }
        else if (j) {
          if (j.off || (j.reason === "nomatch" && !XL.ok && ++XL.miss >= 3)) XL.off = true;  // 세 번 내리 nomatch 면 다른 기기로 본다(PowerPoint 붙여넣기와 같은 규칙 · 따로 센다)
          if (!XL.ok && !a.quiet && (j.reason === "nomatch" || j.reason === "platform")) notice("xl", NOTE.xl);  // quiet = HTML 의 x:fmla 로 수식을 모두 되살릴 수 있다(PG-181 - 값으로 붙지 않으니 알리지 않는다)
        }
        return j && j.ok && Array.isArray(j.formulas) ? j : null;
      } catch (err) { return null; }
    })();
    const got = await Promise.race([work, new Promise((res) => setTimeout(() => res(SLOW), a.wait || 1500))]);
    if (got === SLOW) { if (!a.quiet) notice("xlSlow", NOTE.xlSlow, false); return null; }
    return got;
  }
  const colN = (s) => { let n = 0; for (const ch of s.toUpperCase()) n = n * 26 + (ch.charCodeAt(0) - 64); return n - 1; };
  /** A1 수식 → R1C1 수식(r, c = 그 칸의 0 기준 자리) - $ 는 절대(R5 · C3), 없으면 상대(R[n] · C[n]). 행 범위(2:4) · 열 범위(B:C)도.
   *  구조적 참조(표1[...]) · 넘친 범위(H2#)처럼 R1C1 로 옮길 수 없는 것이 있으면 null(값만 보낸다) */
  function a1ToR1C1(f, r, c) {
    let bad = false;
    const rel = (n, base, abs, L) => (abs ? L + (n + 1) : n === base ? L : `${L}[${n - base}]`);
    const re = /(^|[^A-Za-z0-9_$.])(?:(\$?)([A-Za-z]{1,3})(\$?)(\d{1,7})(?![A-Za-z0-9_(#])|(\$?)(\d{1,7}):(\$?)(\d{1,7})(?![A-Za-z0-9_(])|(\$?)([A-Za-z]{1,3}):(\$?)([A-Za-z]{1,3})(?![A-Za-z0-9_(]))/g;
    const conv = (s) => {
      if (/[A-Za-z0-9_]\[|\d#/.test(s)) bad = true;
      return s.replace(re, (m, pre, ca, cl, ra, rn, r1a, r1, r2a, r2, c1a, c1, c2a, c2) => {
        if (cl !== undefined) { const cn = colN(cl), rr = +rn - 1; if (cn > 16383 || rr > 1048575) { bad = true; return m; } return pre + rel(rr, r, !!ra, "R") + rel(cn, c, !!ca, "C"); }
        if (r1 !== undefined) return pre + rel(+r1 - 1, r, !!r1a, "R") + ":" + rel(+r2 - 1, r, !!r2a, "R");
        return pre + rel(colN(c1), c, !!c1a, "C") + ":" + rel(colN(c2), c, !!c2a, "C");
      });
    };
    const out = String(f).split(/("(?:[^"]|"")*"|'(?:[^']|'')*')/).map((s, k) => (k % 2 ? s : conv(s))).join("");
    return bad ? null : out;
  }
  const xmlEsc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;" })[ch]).replace(/\n/g, "&#10;").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "");
  /** XML Spreadsheet 의 변 하나 - 변 = 색(가는 실선 - 전과 같다) | {c, w(pt), dash?: dash | dot}(시트 칸 테두리 - sheetborder.js) → <Border>.
   *  굵기 = Weight 1(≤1pt) · 2(≤2pt) · 3 · 모양 = LineStyle Continuous · Dash · Dot(XLSX 내보내기 export_xlsx.cell_format 과 같은 나눔) */
  function xlsBorder(P, x) {
    const o = x && typeof x === "object" ? x : { c: x }, w = +o.w > 0 ? +o.w : 0.75;
    const ls = o.dash === "dash" ? "Dash" : o.dash === "dot" ? "Dot" : "Continuous", wt = o.dash === "dot" ? 1 : w <= 1 ? 1 : w <= 2 ? 2 : 3;
    return `<Border ss:Position="${P}" ss:LineStyle="${ls}" ss:Weight="${wt}" ss:Color="${xmlEsc(o.c)}"/>`;
  }
  /** 셀 범위 → Excel 의 XML Spreadsheet(엑셀에 그냥 붙이면 수식 · 숫자 형식 · 서식 · 병합 · 열 너비 · 행 높이가 따라간다).
   *  a = { rows: [[칸 | null]], r0, c0(원래 자리 - 수식의 상대 참조 기준), merges: [{r, c, rs, cs}](범위 기준), colW: [px], rowH: [px], sheet? }
   *  칸 = { v, f(A1), fmt, b, i, u, strike, color, fill, align, valign(top|middle), wrap, size(pt), font(이름), bd: {t, r, b, l: 색 | {c, w(pt), dash?}} } → XML 글 | null(5만 칸 넘음) */
  function xlsXml(a) {
    const rows = (a && a.rows) || [], nr = rows.length, nc = Math.max(0, ...rows.map((x) => x.length));
    if (!nr || !nc || nr * nc > 50000) return null;
    const styles = new Map(), styleXml = [];
    const styleOf = (o) => {
      const al = [o.align ? ` ss:Horizontal="${{ left: "Left", center: "Center", right: "Right" }[o.align] || "General"}"` : "", ` ss:Vertical="${o.valign === "top" ? "Top" : o.valign === "middle" ? "Center" : "Bottom"}"`, o.wrap ? " ss:WrapText=\"1\"" : ""].join("");
      const bd = o.bd || {}, bds = [["t", "Top"], ["r", "Right"], ["b", "Bottom"], ["l", "Left"]].filter(([k]) => bd[k]).map(([k, P]) => xlsBorder(P, bd[k])).join("");
      const font = [o.font ? ` ss:FontName="${xmlEsc(o.font)}"` : "", o.size ? ` ss:Size="${+o.size}"` : "", o.b ? " ss:Bold=\"1\"" : "", o.i ? " ss:Italic=\"1\"" : "", o.u ? " ss:Underline=\"Single\"" : "", o.strike ? " ss:StrikeThrough=\"1\"" : "", o.color ? ` ss:Color="${xmlEsc(o.color)}"` : ""].join("");
      const x = `<Alignment${al}/>${bds ? `<Borders>${bds}</Borders>` : ""}${font ? `<Font${font}/>` : ""}${o.fill ? `<Interior ss:Color="${xmlEsc(o.fill)}" ss:Pattern="Solid"/>` : ""}${o.fmt && o.fmt !== "General" ? `<NumberFormat ss:Format="${xmlEsc(o.fmt)}"/>` : ""}`;
      if (!styles.has(x)) { const id = "s" + (styles.size + 21); styles.set(x, id); styleXml.push(`<Style ss:ID="${id}">${x}</Style>`); }
      return styles.get(x);
    };
    const cover = new Set(), head = new Map();
    for (const m of (a.merges || [])) { if (m.r < 0 || m.c < 0 || m.r >= nr || m.c >= nc) continue; head.set(m.r * 65536 + m.c, m); for (let i = 0; i < m.rs; i++) for (let j = 0; j < m.cs; j++) if (i || j) cover.add((m.r + i) * 65536 + m.c + j); }
    const body = [];
    for (let i = 0; i < nr; i++) {
      const h = a.rowH && a.rowH[i], cells = []; let skipped = false;
      for (let j = 0; j < nc; j++) {
        if (cover.has(i * 65536 + j)) { skipped = true; continue; }
        const o = (rows[i] || [])[j] || {}, m = head.get(i * 65536 + j);
        const f = o.f && String(o.f)[0] === "=" ? a1ToR1C1(o.f, (a.r0 || 0) + i, (a.c0 || 0) + j) : null;
        const v = o.v, type = typeof v === "number" && isFinite(v) ? "Number" : typeof v === "boolean" ? "Boolean" : typeof v === "string" && /^#(DIV\/0!|N\/A|NAME\?|NULL!|NUM!|REF!|VALUE!|SPILL!|CALC!)$/.test(v) && o.f ? "Error" : "String";
        const data = v == null || v === "" ? "" : `<Data ss:Type="${type}">${xmlEsc(type === "Boolean" ? (v ? 1 : 0) : v)}</Data>`;
        const st = styleOf(o);
        cells.push(`<Cell${skipped ? ` ss:Index="${j + 1}"` : ""} ss:StyleID="${st}"${m && m.cs > 1 ? ` ss:MergeAcross="${m.cs - 1}"` : ""}${m && m.rs > 1 ? ` ss:MergeDown="${m.rs - 1}"` : ""}${f ? ` ss:Formula="${xmlEsc(f)}"` : ""}>${data}</Cell>`);
        skipped = false;
      }
      body.push(`<Row${h ? ` ss:AutoFitHeight="0" ss:Height="${+(h * 0.75).toFixed(2)}"` : ""}>${cells.join("")}</Row>`);
    }
    const cols = (a.colW || []).slice(0, nc).map((w) => `<Column ss:AutoFitWidth="0" ss:Width="${+((w || 64) * 0.75).toFixed(2)}"/>`).join("");
    return `<?xml version="1.0"?>\r\n<?mso-application progid="Excel.Sheet"?>\r\n<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet" xmlns:html="http://www.w3.org/TR/REC-html40">`
      + `<Styles><Style ss:ID="Default" ss:Name="Normal"><Alignment ss:Vertical="Bottom"/></Style>${styleXml.join("")}</Styles>`
      + `<Worksheet ss:Name="${xmlEsc(String(a.sheet || "Sheet1").slice(0, 31))}"><Table ss:ExpandedColumnCount="${nc}" ss:ExpandedRowCount="${nr}" x:FullColumns="1" x:FullRows="1">${cols}${body.join("")}</Table></Worksheet></Workbook>`;
  }
  // Excel 기본 56색 팔레트 - Excel 은 XML Spreadsheet 의 글자색(Font ss:Color)을 이 중 가까운 색으로 바꿔 읽는다(#C00000 → #FF0000).
  // 채움 · 테두리 색과 HTML 의 글자색은 그대로 간다 · 문서에 <Colors> 팔레트를 실어도 붙여넣기는 무시한다(실제 Excel 실험 - PG-136 E6)
  const XL56 = new Set("000000 FFFFFF FF0000 00FF00 0000FF FFFF00 FF00FF 00FFFF 800000 008000 000080 808000 800080 008080 C0C0C0 808080 9999FF 993366 FFFFCC CCFFFF 660066 FF8080 0066CC CCCCFF 00CCFF CCFFCC FFFF99 99CCFF FF99CC CC99FF FFCC99 3366FF 33CCCC 99CC00 FFCC00 FF9900 FF6600 666699 969696 003366 339966 003300 333300 993300 333399 333333".split(" "));
  /** 칸들(xlsXml 의 rows)의 글자색이 모두 XML Spreadsheet 로 그대로 가는가(팔레트 색 · 색 없음) */
  function xlsFontKeeps(rows) {
    const hex = (s) => { const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(s).trim()); return m ? (m[1].length === 3 ? m[1].replace(/./g, "$&$&") : m[1]).toUpperCase() : null; };
    return (rows || []).every((row) => (row || []).every((o) => !o || !o.color || XL56.has(hex(o.color))));
  }
  /** 칸 수식(A1 · 원래 자리 r, c) → 엑셀 HTML 의 x:fmla(표의 왼쪽 위 = A1 로 옮긴 A1 - Excel 은 붙인 자리만큼 모든 참조를 옮긴다 · $ 절대 참조도).
   *  i, j = 표 안 자리. 절대 참조가 있거나 표 왼쪽 · 위로 나가면 null(그 수식은 HTML 로 바르게 못 보낸다) */
  function xlHtmlFormula(f, r, c, i, j) {
    const rc = f && String(f)[0] === "=" ? a1ToR1C1(f, r, c) : null;
    if (!rc || /[RC]\d/.test(rc.replace(/"(?:[^"]|"")*"|'(?:[^']|'')*'/g, ""))) return null;
    return r1c1ToA1(rc, i, j);
  }
  /** 시트 HTML 의 x:fmla(표 왼쪽 위 = A1 기준 A1 · i, j = 표 안 자리 - xlHtmlFormula 가 싣는 꼴) → R1C1 | null - xlHtmlFormula 의 반대(PG-181).
   *  받는 쪽은 이 R1C1 을 붙인 자리에서 r1c1ToA1 로 푼다(Excel 수식 받기 fx.formulas 와 같은 꼴). 절대 참조($)가 있거나 읽지 못하면 null(값으로 둔다).
   *  fns(선택) = 이 시트 엔진이 아는 함수 이름 목록 - 모르는 함수가 끼면 null(_xlfn. 접두사는 떼고 본다) */
  function xlHtmlBack(xf, i, j, fns) {
    const f = String(xf == null ? "" : xf).trim(); if (f[0] !== "=" || f.length < 2) return null;
    const bare = f.replace(/"(?:[^"]|"")*"|'(?:[^']|'')*'/g, "");
    if (Array.isArray(fns)) {
      const known = new Set(fns.map((x) => String(x).toUpperCase()));
      if ((bare.match(/[A-Za-z_][\w.]*(?=\s*\()/g) || []).some((n) => !known.has(n.toUpperCase().replace(/^(?:_XL(?:FN|WS)\.)+/, "")))) return null;
    }
    const rc = a1ToR1C1(f, i, j);
    if (!rc || /[RC]\d/.test(rc.replace(/"(?:[^"]|"")*"|'(?:[^']|'')*'/g, ""))) return null;
    return rc;
  }
  /** 셀 복사에 Excel 형식(XML Spreadsheet)을 덧붙여 달라고 서버에 - a = { base, deck, marker, xml, excel?, alive?() }. 결과는 기다리지 않는다(nativeSend 와 같은 끄기 규칙).
   *  excel: false = Excel 이 고르지 않게 이 앱 이름의 형식으로만(Excel 은 HTML 을 읽는다 - 글자색 그대로 · 시트끼리 붙일 때 수식은 이 형식에서) */
  function xlsSend(a) {
    if (PPT.off || !nativeOn() || !a || !a.deck || !a.marker || !a.xml || (a.alive && !a.alive())) return;
    const body = JSON.stringify({ deck: a.deck, marker: a.marker, xml: a.xml, ...(a.excel === false ? { excel: false } : {}) }); if (body.length > 3500000) { bigNote("xls"); return; }
    root.fetch((a.base || "") + "/api/clip-xls", { method: "POST", headers: { "Content-Type": "application/json" }, body })
      .then((r) => (r.ok ? r.json() : { off: r.status === 404 })).then((j) => { if (j.ok) { PPT.ok = true; PPT.gone = 0; } else if (j.off) PPT.off = true; }).catch(() => {});
  }
  /** 셀 · 칸 범위 복사의 HTML 에 표식을 넣는다(서버가 이 PC 의 복사인지 보는 표식 - 개체 복사의 data-nexa-clip 과 같다) → { html, id } */
  function markHtml(html) { const id = newId(); return { id, html: /<table/i.test(html) ? html.replace(/<table/i, `<table data-nexa-clip="${id}"`) : `<div data-nexa-clip="${id}"></div>` + html }; }
  root.NexaClip = { bdSide, bdOfCss, bdFold, bdEdges, bdOfPage, pageOfBd, bdOfSlide, bdBorders, bdCells, slideRich, slideCopy, fileSrcs, clipFiles, pastePics, clipPics, webPics, bigNote, fetchPic, moveIn, grpXf, xfPt, xfBox, rotNorm, slideEls, tableObj, portableOf, unmark, zwOff, zwPortable, chartSvg, svgPng, svgPics, shotSize, scalePng, shotCopy, shotItems, SHOT, pagePx, shotFetch, nativeSend, pptPaste, pptAsk, onNotice, notice, bump, baseUrl, appOf, textOverPic, htmlParts, sheetParts, htmlTables, picPlan, picPng, markEsc, slideText, htmlSlideText, richTable, markHtml, r1c1ToA1, xlFormulas, a1ToR1C1, xlsXml, xlsSend, xlsFontKeeps, xlHtmlFormula, xlHtmlBack, KEY, PX_MM, PT_PX, WS, newId, put, get, match, plain, html, bounds, fit, localize, pngOn, nativeOn, draw, cropPng, wrap, writeWithPng, asText, htmlGrid, htmlTable, faceOf, faceMost, tsvGrid, readAll, choose, special, idOf, clean, cssColor, cssPx, cssDecl, tableHtml, famCss };
})(typeof window !== "undefined" ? window : globalThis);
