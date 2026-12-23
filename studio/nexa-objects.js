// nexa-objects.js - 떠 있는 개체의 조작(공용) - 고르기 · 끌어 옮기기 · 크기 손잡이 · 화살표 이동 · 지우기 · 복제 · Esc.
//   슬라이드 요소 · 페이지 도형·글 상자 · 시트 그림이 **같은 기준**으로 움직이게 한다(사용자 결정 2026-11-27 - docs/dev/page-editor/design.md 10-5 동작 기준표).
//   기준(세 화면 공통):
//     · 고르기 = 누르면 하나(여럿 고른 것 중 하나를 누르기만 해도 그것만), Shift·Ctrl 로 더하기·빼기, 바깥을 누르거나 Esc 로 풀림
//     · 끌기 = 화면 3px 을 넘으면 시작, 고른 것 모두 같이, Shift = 가로·세로 한 축으로, 놓을 때 한 번 모델에 쓴다(실행 취소 한 단계)
//     · 크기 = 8방향 손잡이(선은 양 끝 · 손잡이를 하나만 쓰는 화면은 se), 그림은 모서리에서 비율 유지(Shift 로 풀기) · 도형은 Shift 로 비율 유지, 최소 크기
//     · 화살표 = 한 걸음, Shift = 큰 걸음 · Delete/Backspace = 지우기 · Ctrl+D = 복제(어긋남은 어댑터 단위) · 잠긴 것은 옮기지도 지우지도 않는다
//   좌표 단위(px · mm)와 매이는 대상(캔버스 · 문단 · 칸)은 문서 종류의 성격이라 어댑터가 맡는다 - 이 모듈은 "모델 단위의 사각형"만 다룬다.
//   맞춤 안내선(0.26.57): targetsOf(목표 꼴) · nearTargets · gapSnap(같은 간격) · resizeSnap(크기 조절 변 · 같은 크기) · guideHtml(그리기) · guidesOn(옵션) / 맞춤 · 간격 같게: alignWhy · alignPlan(세 편집기 단추 · 메뉴 · 기능 찾기)
//   계산(DOM 없음): snap · resize · axisLock · inBox · nudge · guideSnap · naturalSize(그림 원래 크기) · scaleOf · sizeAtScale(배율 % ↔ 크기) · HANDLES · textKey · textResult(개체 글 그 자리 편집)     (시험: tests/nexa_objects_check.js)
//   붙이기: NexaObjects.attach(o) → { selection(), select(ids), clear(), refresh(), destroy() }
//     o.layers        개체 요소가 든 레이어들(이벤트를 건다) · o.hit(target) → 개체 id | null(글 편집 중인 자리 등은 null)
//     o.el(id)        그 개체의 요소 · o.rect(id) → {x,y,w,h}(모델 단위) · o.scale() → 화면 px ÷ 모델 단위
//     o.rules(id)     → {ratio: "keep"|"shift"|"none", min, line?, locked?} · o.step = [한 걸음, 큰 걸음] · o.dupOffset
//     o.preview(id, rect | null)   끄는 중 표시(null = 되돌리기) · o.commit([{id, rect}], why)   놓을 때 모델에 쓰기("move" | "resize" | "nudge")
//     o.remove(ids) · o.duplicate(ids) → 새 id 들 · o.onSelect(ids) · o.editing() → true 면 키를 받지 않는다 · o.multi(기본 true)
//     o.order(how, ids)   겹침 순서 - how = front | fwd | bwd | back (Ctrl+] 앞으로 · Ctrl+[ 뒤로 · Alt 를 더하면 맨 앞 / 맨 뒤 - 슬라이드와 같은 키)
//     o.selClass      고른 요소에 붙이는 클래스(기본 "sel") · o.onPress(id, e) 개체를 누른 직후(편집 끝내기·초점 옮기기)
//     o.place(v, free)   끌어 옮길 때 누른 개체의 자리(x · y 값)를 맞추는 함수(격자 · 반올림 - free = Ctrl) · o.snapTol(k) 안내선 붙음 허용 범위(모델 단위 · 기본 6 / k)
//     o.guides(ids) → 목표({x, y} 또는 targetsOf 꼴 - 옮기기 · 크기 조절이 같이 쓴다) · o.showGuides(lines | null)(그리기 = guideHtml) · o.box(id)(목표와 같은 좌표 공간의 상자 - 없으면 rect)
//     o.keys(e)       키를 받을지 화면이 정한다(true = 받는다 · 입력칸 검사를 건너뛴다 - 시트는 초점이 늘 숨은 입력칸에 있다). 없으면 입력칸·대화 상자 밖에서만
//   손잡이는 개체 요소 밖에 있어도 된다([data-nxh] - o.hit 이 그 개체 id 를 돌려주면 된다 · 시트의 <img> 는 자식을 못 갖는다).
//   마우스 이벤트만 오는 경우(합성 이벤트 등)도 같은 길로 받는다 - 진짜 입력은 pointer 가 먼저 와서 한 번만 처리된다.
(function (root) {
  "use strict";
  const MARK_RE = /^\[nexa 개체 \d+개 · [a-z0-9]{1,8}\]$/;  // copySel 이 시스템 클립보드에 쓰는 표식 글의 꼴
  // 붙인 뒤의 덧붙임 알림(그림 못 가져옴 · 시트 연결 끊음 · 차트를 그림으로 - F5 · F23) - 받는 화면의 결과 알림('개체 n개를 붙였습니다 - …')을 덮지 않게
  // 클립보드 까닭 알림의 뒤따르는 줄(NexaClip.notice - 열쇠를 매번 새로 · 결과 알림이 보인 뒤에 뜬다 · bump 로 미뤄짐)로. 까닭 알림 길이 없으면 전처럼 바로 토스트
  let afterSeq = 0;
  const afterSay = (msg, toast) => { if (!msg) return false; const c = root.NexaClip; if (c && c.notice && c.notice("pasteAfter:" + (++afterSeq), msg)) return true; if (toast) toast(msg, 4000); return !!toast; };
  /** 새로 생긴 사본은 잠기지 않는다(0.26.59 - 세 편집기 한 규칙): 붙여넣기 · 잘라 붙이기 · 다른 작업 공간 붙이기 · 복제의 자료(개체 · 묶음 자식 · 시트 {id, d})에서 locked 를 모두 뗀 깊은 사본. 자료가 아니면 그대로 */
  function unlocked(x) {
    if (Array.isArray(x)) return x.map(unlocked);
    if (!x || typeof x !== "object") return x;
    const y = {}; for (const k of Object.keys(x)) if (k !== "locked") y[k] = unlocked(x[k]);
    return y;
  }
  let CLIP = null;  // 개체 클립보드(이 화면 안) - { id, kind, ws, data: 화면이 준 사본, portable: 공용 모형, plain: 글, n: 붙인 횟수, mark: 옛 표식 글 } · 같은 것을 nexa-clip.js 가 localStorage 에도 둔다
  const HANDLES = ["nw", "n", "ne", "e", "se", "s", "sw", "w"];
  const snap = (v, grid) => (grid > 0 ? Math.round(v / grid) * grid : v);
  /** 한 축으로만 - 더 많이 움직인 쪽을 남긴다(Shift 끌기) */
  const axisLock = (dx, dy) => (Math.abs(dx) >= Math.abs(dy) ? [dx, 0] : [0, dy]);
  /** 사각형이 고르기 상자 안에 완전히 들어가는가 */
  const inBox = (r, b) => r.x >= b.x && r.y >= b.y && r.x + r.w <= b.x + b.w && r.y + r.h <= b.y + b.h;
  /** 사각형들을 둘러싼 상자 {x1, y1, x2, y2} */
  const bounds = (rects) => ({ x1: Math.min(...rects.map((r) => r.x)), y1: Math.min(...rects.map((r) => r.y)), x2: Math.max(...rects.map((r) => r.x + r.w)), y2: Math.max(...rects.map((r) => r.y + r.h)) });
  /** 정렬 - 상자 bx 의 왼쪽(l) · 가로 가운데(c) · 오른쪽(r) · 위(t) · 세로 가운데(m) · 아래(b)에 맞춘 새 위치 [{x, y}](들어온 순서 그대로 · 가운데는 반올림) */
  const align = (rects, how, bx) => rects.map((r) => {
    const o = { x: r.x, y: r.y };
    if (how === "l") o.x = bx.x1; if (how === "c") o.x = Math.round((bx.x1 + bx.x2) / 2 - r.w / 2); if (how === "r") o.x = bx.x2 - r.w;
    if (how === "t") o.y = bx.y1; if (how === "m") o.y = Math.round((bx.y1 + bx.y2) / 2 - r.h / 2); if (how === "b") o.y = bx.y2 - r.h;
    return o;
  });
  /** 같은 간격 분배 - 양 끝(축 ax = "x" | "y" 로 가장 앞 · 가장 뒤)은 그대로 두고 사이 간격을 같게 한 새 위치 [{x, y}](들어온 순서 그대로 · 반올림).
   *  range = [앞, 뒤](주면 첫 것을 앞 끝 · 마지막 것을 뒤 끝에 붙이고 사이를 같게 - '슬라이드에 맞춤' 간격) */
  function distribute(rects, ax, range) {
    const p = ax === "x" ? "x" : "y", d = ax === "x" ? "w" : "h", out = rects.map((r) => ({ x: r.x, y: r.y }));
    if (rects.length < 2) return out;
    const ord = rects.map((r, i) => i).sort((a, b) => rects[a][p] - rects[b][p]), last = rects[ord[ord.length - 1]];
    const start = range ? range[0] : rects[ord[0]][p], span = range ? range[1] - range[0] : last[p] + last[d] - rects[ord[0]][p];
    const sum = ord.reduce((t, i) => t + rects[i][d], 0), gap = (span - sum) / (ord.length - 1);
    let cur = start; for (const i of ord) { out[i][p] = Math.round(cur); cur += rects[i][d] + gap; }
    return out;
  }
  /** 맞춤 단추 · 메뉴 · 기능 찾기를 지금 쓸 수 있나(세 편집기 같은 규칙) → "" | 못 쓰는 까닭. n = 맞출 개체 수(잠긴 것 · 선은 뺀 수) · how = l c r t m b | dx dy ·
   *  opt.frame = 틀(슬라이드 · 쪽 본문)이 있는 화면인가(시트는 없음) · opt.toFrame = 둘 이상도 틀에 맞추는가('슬라이드에 맞춤' 토글) */
  function alignWhy(n, how, opt = {}) {
    if (!(n > 0)) return "맞출 개체를 고른 뒤 쓸 수 있습니다";
    if (how === "dx" || how === "dy") return n >= 3 || (opt.frame && opt.toFrame && n >= 2) ? "" : opt.frame && opt.toFrame ? "둘 이상 고른 뒤 쓸 수 있습니다" : "셋 이상 고른 뒤 쓸 수 있습니다";
    return n >= 2 || opt.frame ? "" : "둘 이상 고른 뒤 쓸 수 있습니다";
  }
  /** 맞춤 · 간격 같게의 새 위치(세 편집기 공용) - rects = 맞출 상자(같은 좌표 공간) · how = l c r t m b(맞춤) · dx dy(가로 · 세로 간격 같게).
   *  opt.frame = 틀 {x1, y1, x2, y2}(없으면 시트) · opt.toFrame = 둘 이상도 틀 기준. 하나 = 틀 기준 · 둘 이상 = 둘레 상자 기준(toFrame 이면 틀 - 간격은 틀 양 끝까지)
   *  → [{x, y}](들어온 순서) | null(alignWhy 가 막는 경우) */
  function alignPlan(rects, how, opt = {}) {
    const n = rects.length, fr = opt.frame || null;
    if (alignWhy(n, how, { frame: !!fr, toFrame: !!opt.toFrame })) return null;
    const to = !!fr && (n === 1 || !!opt.toFrame);
    if (how === "dx" || how === "dy") return distribute(rects, how === "dx" ? "x" : "y", to ? (how === "dx" ? [fr.x1, fr.x2] : [fr.y1, fr.y2]) : null);
    return align(rects, how, to ? fr : bounds(rects));
  }
  /** 앞뒤 순서 바꾸기 - on[i] = i 번째가 고른 것인가(목록의 뒤쪽이 위). how: front 맨 앞 · back 맨 뒤 · fwd 한 칸 앞 · bwd 한 칸 뒤.
   *  새 순서(옛 번호의 배열)를 돌려준다 - 바뀌는 것이 없으면 null. 고른 것끼리의 순서는 지킨다(끝에 막힌 것 · 그 옆의 고른 것은 그대로) */
  function reorder(on, how) {
    const a = on.map((_, i) => i); let b = a.slice();
    if (how === "front") b = [...a.filter((i) => !on[i]), ...a.filter((i) => on[i])];
    else if (how === "back") b = [...a.filter((i) => on[i]), ...a.filter((i) => !on[i])];
    else if (how === "fwd") { for (let i = b.length - 2; i >= 0; i--) if (on[b[i]] && !on[b[i + 1]]) [b[i], b[i + 1]] = [b[i + 1], b[i]]; }
    else { for (let i = 1; i < b.length; i++) if (on[b[i]] && !on[b[i - 1]]) [b[i], b[i - 1]] = [b[i - 1], b[i]]; }
    return b.every((v, i) => v === i) ? null : b;
  }
  /** 끈 손잡이 쪽 변을 자리(격자 등)에 맞춘다 - r = 이미 계산한 상자, place(v) = 맞춘 값, min = 최소 크기 → { x, y, w, h }(반대쪽 변은 그대로) */
  function snapEdges(r, handle, place, min) {
    let x1 = r.x, y1 = r.y, x2 = r.x + r.w, y2 = r.y + r.h;
    if (handle.includes("w")) x1 = Math.min(place(x1, "x"), x2 - min); if (handle.includes("e")) x2 = Math.max(place(x2, "x"), x1 + min);
    if (handle.includes("n")) y1 = Math.min(place(y1, "y"), y2 - min); if (handle.includes("s")) y2 = Math.max(place(y2, "y"), y1 + min);
    return { x: x1, y: y1, w: x2 - x1, h: y2 - y1 };
  }
  /** 그림의 '원래 크기'(세 편집기 공용 - 시트 그림 · 페이지의 떠 있는 그림 · 슬라이드 그림) → { w, h } | null.
   *  nw · nh = 그림 파일의 원래 px(img.naturalWidth/Height - 0 · 숫자 아님 = 아직 안 실림 → null).
   *  crop = [왼, 위, 오른, 아래] 비율(또는 { l, t, r, b }) | null - 한 변 0~0.95 로 묶고(page-render.js cropBox · render.js elImage 와 같다),
   *    잘렸으면 남은 부분의 원래 크기 = round(원본 × max(0.05, 1 - 양쪽)) · 최소 1px(보이는 부분의 비율이 원본과 같아진다). 자르기가 없으면 원본 그대로.
   *  opts.unit = "px"(기본) | "mm"(px × 25.4 / 96 을 opts.digits 자리(기본 1)로 반올림 · 최소 그 자리의 1)
   *  opts.max = { w, h }(그 단위) - 넘으면 비율을 유지한 채 그 안에 들어가게 줄인다(넘지 않으면 그대로) */
  function naturalSize(nw, nh, crop, opts = {}) {
    nw = +nw; nh = +nh;
    if (!(nw > 0) || !(nh > 0) || !isFinite(nw) || !isFinite(nh)) return null;
    const raw = Array.isArray(crop) ? crop : crop && typeof crop === "object" ? [crop.l, crop.t, crop.r, crop.b] : null;
    const c = raw && raw.some((v) => v) ? [0, 1, 2, 3].map((i) => Math.max(0, Math.min(0.95, +raw[i] || 0))) : null;
    const cut = c && c.some((v) => v);
    let w = cut ? Math.max(1, Math.round(nw * Math.max(0.05, 1 - c[0] - c[2]))) : nw, h = cut ? Math.max(1, Math.round(nh * Math.max(0.05, 1 - c[1] - c[3]))) : nh;
    const mm = opts.unit === "mm", dg = mm ? (opts.digits === undefined ? 1 : Math.max(0, opts.digits | 0)) : 0, p = Math.pow(10, dg);
    const rnd = (v) => Math.max(1 / p, Math.round(v * p) / p);
    if (mm) { w = w * 25.4 / 96; h = h * 25.4 / 96; }
    const mx = opts.max, mw = mx && +mx.w > 0 ? +mx.w : Infinity, mh = mx && +mx.h > 0 ? +mx.h : Infinity;
    if (w > mw || h > mh) {  // 비율 유지로 줄이기 - 반올림이 한계를 넘지 않게 그 자리에서 내림으로 묶는다
      const k = Math.min(mw / w, mh / h), cap = (v, m) => Math.min(rnd(v * k), Math.max(1 / p, Math.floor(m * p + 1e-9) / p));
      return { w: cap(w, mw), h: cap(h, mh) };
    }
    return mm ? { w: rnd(w), h: rnd(h) } : { w, h };
  }
  /** 그림 배율(원본 대비 % - 세 편집기 공용). base = naturalSize 의 결과 {w, h}(자르기 반영 · 지금 크기와 같은 단위 px | mm) · w · h = 지금 크기 → { x, y }(% · 소수 1자리) | null(원본을 모름) */
  function scaleOf(w, h, base) {
    if (!base || !(+base.w > 0) || !(+base.h > 0)) return null;
    const p = (a, b) => Math.round(((+a || 0) / b) * 1000) / 10;
    return { x: p(w, +base.w), y: p(h, +base.h) };
  }
  /** 배율 → 크기(세 편집기 공용). cur = 지금 {w, h} · base = naturalSize 결과 · axis = 바꾼 칸 "x" | "y" · pct = 새 %(0 초과) ·
   *  keep = 비율 고정(켜면 가로 · 세로 같은 % - 원본 비율로 돌아간다 · 끄면 바꾼 쪽만) · opts.digits = 반올림 자리(px 0 · mm 1 - 기본 0) · opts.min = 최소(기본 1) → { w, h } | null */
  function sizeAtScale(cur, base, axis, pct, keep, opts = {}) {
    pct = +pct;
    if (!base || !(+base.w > 0) || !(+base.h > 0) || !(pct > 0) || !isFinite(pct)) return null;
    const p = Math.pow(10, Math.max(0, opts.digits | 0)), mn = opts.min === undefined ? 1 : +opts.min, r = (v) => Math.max(mn, Math.round(v * p) / p), k = pct / 100;
    if (keep) return { w: r(base.w * k), h: r(base.h * k) };
    const c = cur || {};
    return axis === "y" ? { w: r(+c.w || base.w), h: r(base.h * k) } : { w: r(base.w * k), h: r(+c.h || base.h) };
  }
  /** 변을 자리에 맞추는 크기 조절(슬라이드 규칙) - 끈 손잡이 쪽 변을 opt.place(v)(격자 등 · 없으면 그대로)에 맞춘 뒤 비율 규칙을 얹는다 → 정수 { x, y, w, h }.
   *  opt.keep = 비율 유지(resize 의 keep - 더 많이 끈 쪽 기준 · 자리에 맞추지 않는다) /
   *  opt.rot(도 · 0 아님) = 돌린 개체 - resizeRot 로 계산(자리에 맞추지 않는다 - 축이 기울어 있다) / opt.min = 최소 크기(기본 1) */
  function resizeEdges(s, handle, dx, dy, opt = {}) {
    const h = handle, place = opt.place || ((v) => v), min = opt.min === undefined ? 1 : opt.min;
    let x1 = s.x, y1 = s.y, x2 = s.x + s.w, y2 = s.y + s.h;
    if (h.includes("w")) x1 = place(s.x + dx); if (h.includes("e")) x2 = place(s.x + s.w + dx);
    if (h.includes("n")) y1 = place(s.y + dy); if (h.includes("s")) y2 = place(s.y + s.h + dy);
    if (opt.keep && s.w > 0 && s.h > 0) { const r = resize({ x: s.x, y: s.y, w: s.w, h: s.h }, h, dx, dy, { keep: true, min }); x1 = r.x; y1 = r.y; x2 = r.x + r.w; y2 = r.y + r.h; }
    if (opt.rot) { const r = resizeRot({ x: s.x, y: s.y, w: s.w, h: s.h }, h, dx, dy, opt.rot, { keep: !!opt.keep, min }); x1 = r.x; y1 = r.y; x2 = r.x + r.w; y2 = r.y + r.h; }
    return { x: Math.round(Math.min(x1, x2 - min)), y: Math.round(Math.min(y1, y2 - min)), w: Math.round(Math.max(min, x2 - x1)), h: Math.round(Math.max(min, y2 - y1)) };
  }
  /** 눌러 고르기 - 지금 고른 것(sel)에서 id 를 눌렀을 때의 새 선택. add(Shift · Ctrl 누름) = 더하거나 뺀다 /
   *  그냥 누름 = 안 고른 것이면 그것 하나, 이미 고른 것이면 그대로(여럿을 같이 끌 수 있게 - 같은 배열을 돌려준다) */
  function pick(sel, id, add) {
    if (add) return sel.includes(id) ? sel.filter((x) => x !== id) : [...sel, id];
    return sel.includes(id) ? sel : [id];
  }
  /** 고무줄 상자 - 누른 점 p0 와 지금 점 p1 → { x, y, w, h } */
  const marquee = (p0, p1) => ({ x: Math.min(p0.x, p1.x), y: Math.min(p0.y, p1.y), w: Math.abs(p1.x - p0.x), h: Math.abs(p1.y - p0.y) });
  /** 고무줄로 고르기 - 상자(box) 안에 완전히 들어간 것(items [{ id, rect }])을 이미 고른 것(base)에 더한다(빼지 않는다 · base 의 순서가 앞).
   *  → { sel: 새 선택, inside: 상자 안에 든 id } */
  function marqueePick(base, items, box) {
    const inside = items.filter((it) => inBox(it.rect, box)).map((it) => it.id);
    return { sel: [...base, ...inside.filter((id) => !base.includes(id))], inside };
  }
  /** 개체를 고른 상태의 키 → 명령(세 화면 같은 키). 해당 없으면 null.
   *  { cmd: "clear" }(Esc) · { cmd: "remove" }(Delete · Backspace) · { cmd: "duplicate" }(Ctrl+D) ·
   *  { cmd: "order", how }(Ctrl+] 한 칸 앞 · Ctrl+[ 한 칸 뒤 · Alt 를 더하면 맨 앞 · 맨 뒤 - 자판 배열과 무관하게 e.code 도 본다 · Shift 면 아님) ·
   *  { cmd: "nudge", key, big }(화살표 · Shift = 큰 걸음 · Ctrl/Alt 가 눌렸으면 아님 - 이동량은 nudge 로) */
  function keyCmd(e) {
    const k = e.key, mod = !!(e.ctrlKey || e.metaKey);
    if (k === "Escape") return { cmd: "clear" };
    if (k === "Delete" || k === "Backspace") return { cmd: "remove" };
    if (mod && (k === "d" || k === "D")) return { cmd: "duplicate" };
    if (mod && !e.shiftKey && !e.altKey && (k === "a" || k === "A")) return { cmd: "all" };  // 모두 고르기(DR-P31) - 복사 · 잘라내기 · 붙여넣기는 키가 아니라 copy · cut · paste 이벤트로 받는다
    const br = k === "]" || e.code === "BracketRight" ? 1 : k === "[" || e.code === "BracketLeft" ? -1 : 0;
    if (mod && br && !e.shiftKey) return { cmd: "order", how: e.altKey ? (br > 0 ? "front" : "back") : (br > 0 ? "fwd" : "bwd") };
    if (mod || e.altKey) return null;
    if (k === "ArrowLeft" || k === "ArrowRight" || k === "ArrowUp" || k === "ArrowDown") return { cmd: "nudge", key: k, big: !!e.shiftKey };
    return null;
  }
  /** 화살표 키 → [dx, dy](아니면 null) */
  function nudge(key, big, step, bigStep) {
    const d = big ? bigStep : step, m = { ArrowLeft: [-d, 0], ArrowRight: [d, 0], ArrowUp: [0, -d], ArrowDown: [0, d] }[key];
    return m || null;
  }
  /** 손잡이를 (dx, dy) 만큼 끌었을 때의 사각형(돌린 개체는 attach 의 rules(id).rot 로 - 끈 거리를 개체 축으로 돌려 넘긴다). opt: keep(비율 유지) · min(최소 크기, 선은 0) - 반대쪽 모서리·변이 고정된다 */
  function resize(r, handle, dx, dy, opt = {}) {
    const min = opt.min === undefined ? 1 : opt.min, W = handle.includes("w"), E = handle.includes("e"), N = handle.includes("n"), S = handle.includes("s");
    let w = r.w + (E ? dx : W ? -dx : 0), h = r.h + (S ? dy : N ? -dy : 0);
    if (opt.keep && opt.line) { if (r.h === 0 && r.w > 0) h = 0; else if (r.w === 0 && r.h > 0) w = 0; }  // 선 - Shift(비율) = 각도 유지: 가로선은 가로로 · 세로선은 세로로만(기운 선은 아래의 비율 유지가 각도를 지킨다)
    if (opt.keep && r.w > 0 && r.h > 0) {
      const k = r.w / r.h;
      if ((E || W) && (N || S)) { if (Math.abs(w - r.w) / r.w >= Math.abs(h - r.h) / r.h) h = w / k; else w = h * k; }  // 모서리 - 더 많이 바뀐 쪽을 따른다
      else if (E || W) h = w / k; else w = h * k;
    }
    w = Math.max(min, w); h = Math.max(min, h);
    if (opt.keep && r.w > 0 && r.h > 0) { const k = r.w / r.h; if (w / h > k) h = w / k; else w = h * k; }  // 최소에 걸렸으면 모자란 쪽을 키워 비율을 맞춘다(둘 다 최소 이상)
    const x = W ? r.x + r.w - w : (!E && opt.keep && (N || S)) ? r.x + (r.w - w) / 2 : r.x;
    const y = N ? r.y + r.h - h : (!S && opt.keep && (E || W)) ? r.y + (r.h - h) / 2 : r.y;
    return { x, y, w, h };
  }
  /** 선 · 화살표의 끝점(모형 {x, y, w, h, flip} - 시작 = 왼쪽 끝 (x, flip ? y+h : y) · 끝 = 오른쪽 끝 (x+w, flip ? y : y+h)) */
  function lineEnds(r) { const f = !!r.flip; return { x1: r.x, y1: f ? r.y + r.h : r.y, x2: r.x + r.w, y2: f ? r.y : r.y + r.h }; }
  /** 두 끝점 → {x, y, w, h, flip, swap}. 끝이 시작의 왼쪽(같은 세로줄이면 위)으로 가면 두 끝을 바꾼다(swap = true - 화살 머리는 headSwap 으로 따라 옮긴다) */
  function lineRect(x1, y1, x2, y2) {
    const swap = x2 < x1 || (x2 === x1 && y2 < y1);
    if (swap) { const tx = x1, ty = y1; x1 = x2; y1 = y2; x2 = tx; y2 = ty; }
    return { x: x1, y: Math.min(y1, y2), w: x2 - x1, h: Math.abs(y2 - y1), flip: y2 < y1, swap };
  }
  /** 화살 머리(none | start | end | both · 없으면 end)를 두 끝이 바뀐 뒤의 값으로 */
  function headSwap(head) { return head === "start" ? "end" : head === "none" || head === "both" ? head : "start"; }
  /** 개체 글을 그 자리에서 고칠 때의 열쇠(서식 없는 글 - 시트 도형 글 · PG-129). multi = 여러 줄을 받는 글인가.
   *  → "commit"(넣고 끝 - Ctrl/Cmd+Enter · Esc · 한 줄 글의 Enter - Esc 가 넣기인 것은 슬라이드 글 편집(endEdit(true)) · 페이지 개체 글(치는 대로 모형에 들어감)과 한 기준) · "newline"(줄바꿈 - 브라우저 기본에 맡긴다) · null(그 칸의 기본 동작).
   *  한글 조합 중(isComposing · keyCode 229)에는 늘 null - Enter · Esc 가 조합만 끝내고 편집은 끝내지 않는다 */
  function textKey(e, multi) {
    if (!e || e.isComposing || e.keyCode === 229) return null;
    if (e.key === "Escape") return e.ctrlKey || e.metaKey || e.altKey || e.shiftKey ? null : "commit";
    if (e.key !== "Enter" || e.altKey) return null;
    if (e.ctrlKey || e.metaKey) return "commit";
    return multi ? "newline" : "commit";
  }
  /** 고친 글을 넣을지 - 줄 끝 \r 은 뺀다 · 공백만 남으면 글을 지운다(value null - 속성 탭 글 칸과 같은 규칙).
   *  {same: true} 면 바뀐 것이 없다(모델을 고치지 않는다 - 헛저장 · 빈 실행 취소 단계가 생기지 않게) */
  function textResult(old, next) {
    const v = String(next == null ? "" : next).replace(/\r\n?/g, "\n"), value = v.trim() ? v : null;
    return { same: (value || "") === (old == null ? "" : String(old)), value };
  }
  /** 끝점 손잡이(p1 = 시작 · p2 = 끝) 끌기 - 반대쪽 끝은 제자리. opt.place(v, "x"|"y") = 격자 · opt.shift = 반대쪽 끝을 중심으로 15° 단위(길이는 끈 그대로) */
  function moveEnd(start, which, dx, dy, opt) {
    opt = opt || {};
    const e = lineEnds(start), p1 = which === "p1", bx = p1 ? e.x2 : e.x1, by = p1 ? e.y2 : e.y1;
    let ax = (p1 ? e.x1 : e.x2) + dx, ay = (p1 ? e.y1 : e.y2) + dy;
    if (opt.place) { ax = opt.place(ax, "x"); ay = opt.place(ay, "y"); }
    if (opt.shift) { const len = Math.hypot(ax - bx, ay - by), st = Math.PI / 12, a = Math.round(Math.atan2(ay - by, ax - bx) / st) * st; ax = bx + len * Math.cos(a); ay = by + len * Math.sin(a); }
    const fix = (v) => Math.round(v * 1000) / 1000;  // 삼각 함수의 끝자리 오차(1e-15)가 w · h 에 남지 않게
    return p1 ? lineRect(fix(ax), fix(ay), bx, by) : lineRect(bx, by, fix(ax), fix(ay));
  }
  /** 돌린 개체(rot 도 · 시계 방향 · 가운데 기준)의 손잡이 끌기 - 끈 거리를 개체의 축으로 돌려 크기를 정하고, 반대쪽 모서리·변이 화면에서 제자리에 남게 가운데를 옮긴다. rot 가 0 이면 resize 와 같다 */
  function resizeRot(r, handle, dx, dy, rot, opt) {
    if (!rot) return resize(r, handle, dx, dy, opt);
    const a = rot * Math.PI / 180, c = Math.cos(a), sn = Math.sin(a);
    const q = resize(r, handle, dx * c + dy * sn, -dx * sn + dy * c, opt);
    const lx = q.x + q.w / 2 - (r.x + r.w / 2), ly = q.y + q.h / 2 - (r.y + r.h / 2);
    const cx = r.x + r.w / 2 + lx * c - ly * sn, cy = r.y + r.h / 2 + lx * sn + ly * c;
    return { x: cx - q.w / 2, y: cy - q.h / 2, w: q.w, h: q.h };
  }
  /** 안내선에 붙이기 - 사각형의 왼쪽·가운데·오른쪽(위·가운데·아래)이 targets {x:[…], y:[…]} 에 tol 안으로 오면 붙인다 → {dx, dy, gx, gy}(붙은 선) */
  function guideSnap(r, targets, tol) {
    const out = { dx: 0, dy: 0, gx: null, gy: null };
    for (const [axis, at, size, d, g] of [["x", r.x, r.w, "dx", "gx"], ["y", r.y, r.h, "dy", "gy"]]) {
      let best = tol + 1e-9;
      for (const t of (targets && targets[axis]) || []) for (const p of [at, at + size / 2, at + size]) { const diff = t - p; if (Math.abs(diff) < Math.abs(best)) { best = diff; out[d] = diff; out[g] = t; } }
    }
    return out;
  }
  // ---------------------------------------------------------------- 맞춤 안내선 보강(0.26.57 - PowerPoint 스마트 가이드처럼 · 세 편집기 공용 계산)
  //   목표(o.guides 가 돌려주는 것) = { x: [좌표…], y: [좌표…], xs, ys, boxes } - xs[i] = x[i] 선을 만든 상자의 세로 범위 [위, 아래](null = 틀 선 - 슬라이드 · 쪽) ·
  //     ys 는 가로 범위 · boxes = 다른 개체 상자(같은 간격 · 같은 크기 후보). xs · boxes 가 없는 옛 꼴({x, y})도 그대로 받는다(안내선 = 전체 길이 · 간격 · 크기 안내 없음)
  //   그릴 것(lines) = ["v", x, 위?, 아래?] · ["h", y, 왼?, 오른?](범위가 없으면 전체 길이) · ["gap", "x" | "y", 시작, 끝, 가로지르는 자리] · ["eq", "x" | "y", 시작, 끝, 자리]
  /** 다른 개체 상자(boxes)와 틀 선(frame { x: […], y: […] } - 범위 없음)을 목표 꼴로 */
  function targetsOf(boxes, frame) {
    const t = { x: [], y: [], xs: [], ys: [], boxes: [] };
    for (const v of (frame && frame.x) || []) { t.x.push(v); t.xs.push(null); }
    for (const v of (frame && frame.y) || []) { t.y.push(v); t.ys.push(null); }
    for (const b of boxes || []) {
      if (!b || ![b.x, b.y, b.w, b.h].every((v) => typeof v === "number" && isFinite(v))) continue;
      t.boxes.push(b);
      for (const v of [b.x, b.x + b.w / 2, b.x + b.w]) { t.x.push(v); t.xs.push([b.y, b.y + b.h]); }
      for (const v of [b.y, b.y + b.h / 2, b.y + b.h]) { t.y.push(v); t.ys.push([b.x, b.x + b.w]); }
    }
    return t;
  }
  /** 돌린 상자(rot 도 · 가운데 기준)를 감싸는 축 상자 - 안내선 후보용 */
  function rotBox(r, rot) {
    const a = ((+rot || 0) % 360) * Math.PI / 180; if (!a) return { x: r.x, y: r.y, w: r.w, h: r.h };
    const c = Math.abs(Math.cos(a)), s = Math.abs(Math.sin(a)), w = r.w * c + r.h * s, h = r.w * s + r.h * c;
    return { x: r.x + r.w / 2 - w / 2, y: r.y + r.h / 2 - h / 2, w, h };
  }
  /** 같은 간격 · 같은 크기 후보를 끄는 상자에서 가까운 n 개로(끌기 시작 때 한 번 - 끄는 중 계산이 후보 수에 선형이게). 선 목표는 그대로 */
  function nearTargets(t, b, n) {
    if (!t || !b || !Array.isArray(t.boxes) || t.boxes.length <= n) return t;
    const cx = b.x + b.w / 2, cy = b.y + b.h / 2, d = (r) => Math.hypot(r.x + r.w / 2 - cx, r.y + r.h / 2 - cy);
    return { ...t, boxes: t.boxes.map((r) => [d(r), r]).sort((p, q) => p[0] - q[0]).slice(0, n).map((p) => p[1]) };
  }
  /** 안내선의 범위 - 좌표 v 에 걸린(eps 안) 목표 상자들 + 끄는 상자의 범위 own [a, b] → [최소, 최대] | null(틀 선뿐 · 범위를 모름 = 전체 길이) */
  function lineSpan(list, spans, v, own, eps) {
    let lo = own[0], hi = own[1], any = false;
    for (let i = 0; i < (list || []).length; i++) if (spans && spans[i] && Math.abs(list[i] - v) <= eps) { any = true; lo = Math.min(lo, spans[i][0]); hi = Math.max(hi, spans[i][1]); }
    return any ? [lo, hi] : null;
  }
  const mid2 = (a1, a2, b1, b2) => (Math.max(a1, b1) + Math.min(a2, b2)) / 2;  // 두 범위가 겹친 곳의 가운데(간격 표시를 긋는 자리)
  /** 같은 간격 - 끄는 상자 r 이 축 ax("x" | "y")로 같은 줄(가로지르는 범위가 겹침)의 이웃 사이 · 옆에 있을 때, 이웃 둘 사이의 간격과
   *  끄는 상자–가장 가까운 이웃의 간격이 같아지는 자리 → { d(옮길 양), marks: [["gap", …]] } | null(tol 안에 없음).
   *  L = 왼쪽(위) 이웃 · R = 오른쪽(아래) 이웃: L 끝 + 간격 · R 앞 - 간격 - 크기 · L 과 R 의 한가운데(양쪽 간격이 같게) 가운데 가장 가까운 것 */
  function gapSnap(r, boxes, tol, ax) {
    const P = ax === "x" ? "x" : "y", D = ax === "x" ? "w" : "h", Q = ax === "x" ? "y" : "x", E = ax === "x" ? "h" : "w";
    const a1 = r[Q], a2 = r[Q] + r[E], s1 = r[P], s2 = r[P] + r[D];
    const row = (boxes || []).filter((b) => b[Q] < a2 && b[Q] + b[E] > a1 && b[D] > 0);
    if (!row.length) return null;
    let L = null, R = null;
    for (const b of row) {
      if (b[P] + b[D] <= s1 + tol && (!L || b[P] + b[D] > L[P] + L[D])) L = b;
      if (b[P] >= s2 - tol && (!R || b[P] < R[P])) R = b;
    }
    if (!L && !R) return null;
    const gaps = [];  // 이웃끼리의 간격 - 같은 줄에서 앞 상자 p 의 바로 다음(겹치지 않는 것 가운데 가장 가까운) 상자 q
    for (const p of row) {
      let q = null; for (const c of row) if (c !== p && c[P] >= p[P] + p[D] && (!q || c[P] < q[P])) q = c;
      if (q && q[P] - (p[P] + p[D]) > 0) gaps.push([p, q, q[P] - (p[P] + p[D])]);
    }
    let best = null;
    const take = (d, info) => { if (Math.abs(d) <= tol + 1e-9 && (!best || Math.abs(d) < Math.abs(best.d))) best = { d, ...info }; };
    for (const [p, q, g] of gaps) {
      if (p[P] + p[D] <= s1 + tol && q[P] >= s2 - tol) continue;  // 끄는 상자를 사이에 둔 두 이웃의 간격은 본보기가 아니다
      if (L) take(L[P] + L[D] + g - s1, { kind: "L", p, q, g });
      if (R) take(R[P] - g - r[D] - s1, { kind: "R", p, q, g });
    }
    if (L && R && R[P] - (L[P] + L[D]) >= r[D]) take((L[P] + L[D] + R[P] - r[D]) / 2 - s1, { kind: "LR" });
    if (!best) return null;
    const n1 = s1 + best.d, n2 = n1 + r[D], at = (b) => mid2(a1, a2, b[Q], b[Q] + b[E]), seg = (from, to, where) => ["gap", ax, from, to, where];
    const marks = best.kind === "LR" ? [seg(L[P] + L[D], n1, at(L)), seg(n2, R[P], at(R))]
      : [best.kind === "L" ? seg(L[P] + L[D], n1, at(L)) : seg(n2, R[P], at(R)), seg(best.p[P] + best.p[D], best.q[P], mid2(best.p[Q], best.p[Q] + best.p[E], best.q[Q], best.q[Q] + best.q[E]))];
    return { d: best.d, marks };
  }
  /** 크기 조절 달라붙기(세 편집기 공용) - 손잡이 handle 로 끈 상자 r(격자 맞춤까지 끝난 것 · s = 끌기 전 상자)의 끄는 변을 목표선(targets)에,
   *  그 변이 붙을 선이 없으면 너비(높이)를 이웃 하나의 너비(높이)에 붙인다(tol 안 · 변 달라붙기가 먼저).
   *  opt.keep = 비율 유지(더 가까운 한 축만 붙이고 다른 축은 비율로 · 고정점은 resize 와 같다) · opt.min = 최소 크기 · opt.eps = 같은 자리로 볼 차이(안내선 범위) · opt.mark = 같은 크기 표시를 상자에서 띄울 거리
   *  → { rect, lines }(붙은 것이 없으면 rect = r 그대로 · lines = []) - 돌린 개체 · 선 끝점은 부르는 쪽이 거른다 */
  function resizeSnap(r, s, handle, targets, tol, opt = {}) {
    const out = { rect: { x: r.x, y: r.y, w: r.w, h: r.h }, lines: [] }; if (!targets || !handle) return out;
    const min = opt.min === undefined ? 1 : opt.min, eps = opt.eps === undefined ? 0.5 : opt.eps, off = opt.mark === undefined ? 6 : opt.mark;
    const W = handle.includes("w"), E = handle.includes("e"), N = handle.includes("n"), S = handle.includes("s"), bx = targets.boxes || [];
    const cand = (ax) => {  // 그 축의 끄는 변 → { d: 변을 옮길 양, t, kind: "edge" | "size", b }
      const lo = ax === "x" ? W : N, hi = ax === "x" ? E : S; if (!lo && !hi) return null;
      const D = ax === "x" ? "w" : "h", v = lo ? r[ax] : r[ax] + r[D]; let best = null;
      for (const t of targets[ax] || []) { const d = t - v; if (Math.abs(d) <= tol + 1e-9 && (!best || Math.abs(d) < Math.abs(best.d))) best = { d, t, kind: "edge" }; }
      if (best) return best;
      for (const b of bx) { const dd = b[D] - r[D]; if (b[D] > 0 && Math.abs(dd) <= tol + 1e-9 && (!best || Math.abs(dd) < Math.abs(best.dd))) best = { d: lo ? -dd : dd, dd, kind: "size", b }; }
      return best;
    };
    let x1 = r.x, y1 = r.y, x2 = r.x + r.w, y2 = r.y + r.h; const got = {};
    if (!opt.keep) {
      const cx = cand("x"), cy = cand("y");
      if (cx) { if (W && x2 - (x1 + cx.d) >= min) { x1 += cx.d; got.x = cx; } else if (E && x2 + cx.d - x1 >= min) { x2 += cx.d; got.x = cx; } }
      if (cy) { if (N && y2 - (y1 + cy.d) >= min) { y1 += cy.d; got.y = cy; } else if (S && y2 + cy.d - y1 >= min) { y2 += cy.d; got.y = cy; } }
    } else {
      if (!(s && s.w > 0 && s.h > 0)) return out;
      const cx = cand("x"), cy = cand("y"), ax = cx && (!cy || Math.abs(cx.d) <= Math.abs(cy.d)) ? "x" : cy ? "y" : null; if (!ax) return out;
      const c = ax === "x" ? cx : cy, k = s.w / s.h;
      let w, h;
      if (ax === "x") { w = W ? x2 - (x1 + c.d) : x2 + c.d - x1; h = w / k; } else { h = N ? y2 - (y1 + c.d) : y2 + c.d - y1; w = h * k; }
      if (w < min || h < min) return out;
      x1 = W ? s.x + s.w - w : E ? s.x : s.x + (s.w - w) / 2; x2 = x1 + w;  // 고정점 - resize 의 비율 유지와 같다(반대쪽 변 · 끌지 않은 축은 가운데)
      y1 = N ? s.y + s.h - h : S ? s.y : s.y + (s.h - h) / 2; y2 = y1 + h;
      got[ax] = c;
    }
    out.rect = { x: x1, y: y1, w: x2 - x1, h: y2 - y1 };
    const R = out.rect;
    for (const ax of ["x", "y"]) {
      const c = got[ax]; if (!c) continue;
      if (c.kind === "edge") { const sp = lineSpan(targets[ax], targets[ax === "x" ? "xs" : "ys"], c.t, ax === "x" ? [R.y, R.y + R.h] : [R.x, R.x + R.w], eps); out.lines.push(ax === "x" ? ["v", c.t, ...(sp || [])] : ["h", c.t, ...(sp || [])]); }
      else if (ax === "x") out.lines.push(["eq", "x", R.x, R.x + R.w, R.y + R.h + off], ["eq", "x", c.b.x, c.b.x + c.b.w, c.b.y + c.b.h + off]);
      else out.lines.push(["eq", "y", R.y, R.y + R.h, R.x + R.w + off], ["eq", "y", c.b.y, c.b.y + c.b.h, c.b.x + c.b.w + off]);
    }
    return out;
  }
  /** 안내선 · 같은 간격 · 같은 크기 표시를 그리는 HTML(세 편집기 공용 - 화면은 넣을 층만 고른다).
   *  opt.cls = 선의 class(기본 nx-guide · 슬라이드는 #ov .guide) · unit = px | mm · dx · dy = 층의 이동량(시트 틀 고정) · fullW · fullH = 범위 없는 선의 길이(기본 100%)
   *  선은 바로 그 층의 자식(선택자 · 개수는 전과 같다) · 간격 · 크기 표시는 .nx-gmarks 묶음 안(.nx-guide.gap · .nx-guide.eq - 선 개수에 섞이지 않게) */
  function guideHtml(lines, opt = {}) {
    if (!lines || !lines.length) return "";
    const u = opt.unit || "px", cls = opt.cls || "nx-guide", ox = +opt.dx || 0, oy = +opt.dy || 0, W = opt.fullW || "100%", H = opt.fullH || "100%";
    const n = (v) => Math.round(v * 1000) / 1000 + u;
    let h = "", m = "";
    for (const ln of lines) {
      if (ln[0] === "v") h += ln.length >= 4 ? `<div class="${cls}" style="left:${n(ln[1] + ox)};top:${n(ln[2] + oy)};width:0;height:${n(ln[3] - ln[2])}"></div>` : `<div class="${cls}" style="left:${n(ln[1] + ox)};top:0;width:0;height:${H}"></div>`;
      else if (ln[0] === "h") h += ln.length >= 4 ? `<div class="${cls}" style="top:${n(ln[1] + oy)};left:${n(ln[2] + ox)};height:0;width:${n(ln[3] - ln[2])}"></div>` : `<div class="${cls}" style="top:${n(ln[1] + oy)};left:0;height:0;width:${W}"></div>`;
      else if (ln[0] === "gap" || ln[0] === "eq") {
        const [kind, ax, a, b, at] = ln, lo = Math.min(a, b), len = Math.abs(b - a);
        m += ax === "x" ? `<div class="nx-guide ${kind} gx" style="left:${n(lo + ox)};top:${n(at + oy)};width:${n(len)};height:0"></div>` : `<div class="nx-guide ${kind} gy" style="top:${n(lo + oy)};left:${n(at + ox)};height:${n(len)};width:0"></div>`;
      }
    }
    return h + (m ? `<div class="nx-gmarks">${m}</div>` : "");
  }
  /** 맞춤 안내선을 쓰는가(옵션 창 '편집' 탭의 '맞춤 안내선' - 끄면 이웃 · 간격 · 크기에 붙지 않고 안내선도 없다 · 격자는 그대로) */
  const guidesOn = () => !(root.NexaPrefs && typeof root.NexaPrefs.get === "function" && root.NexaPrefs.get("guides") === false);

  /** 회전 손잡이로 돌린 각도(도 · 시계 방향 · 0~359) - 가운데(cx, cy)에서 본 마우스(mx, my) 방향이 위쪽(손잡이 쪽)이 되게. 1° 단위 · 0·90·180·270 근처 3° 는 붙는다 · snap15(Shift) = 15° 단위 */
  /** 끌어 옮길 때의 이동량 - 끈 거리 (dx, dy) 를 ① Shift 면 한 축으로 ② place 가 있으면 잡은 개체(anchor)의 자리를 그 함수로 맞추고(격자 · 반올림)
   *  ③ free(Ctrl)가 아니면 움직이는 묶음 상자(box)를 목표선(targets {x, y})에 붙인다(허용 범위 tol). Shift 로 잠근 축은 붙이지 않는다.
   *  → { dx, dy, lines: [["v" | "h", 좌표]] | null(붙음을 보지 않았을 때) } */
  function moveBy(dx, dy, m) {
    if (m.shift) [dx, dy] = axisLock(dx, dy);
    const lockX = !!m.shift && dx === 0, lockY = !!m.shift && dy === 0;
    if (m.place && m.anchor) { dx = lockX ? 0 : m.place(m.anchor.x + dx) - m.anchor.x; dy = lockY ? 0 : m.place(m.anchor.y + dy) - m.anchor.y; }
    let lines = null;
    if (!m.free && m.box && m.targets) {
      // 축마다 가장 가까운 것 하나 - 가장자리 · 가운데 목표선(guideSnap) 또는 같은 간격(gapSnap · targets.boxes 가 있을 때) 가운데 더 가까운 쪽(같으면 목표선)
      const nb = { x: m.box.x + dx, y: m.box.y + dy, w: m.box.w, h: m.box.h }, t = m.targets, bx = Array.isArray(t.boxes) && t.boxes.length ? t.boxes : null;
      const g = guideSnap(nb, t, m.tol), eps = m.eps === undefined ? 0.5 : m.eps, pick = {};
      for (const [ax, lock, gv, gd] of [["x", lockX, g.gx, g.dx], ["y", lockY, g.gy, g.dy]]) {
        if (lock) continue;
        const gp = bx ? gapSnap(nb, bx, m.tol, ax) : null;
        if (gp && (gv === null || Math.abs(gp.d) < Math.abs(gd))) pick[ax] = { gap: true, d: gp.d }; else if (gv !== null) pick[ax] = { t: gv, d: gd };
      }
      if (pick.x) dx += pick.x.d; if (pick.y) dy += pick.y.d;
      const fb = { x: m.box.x + dx, y: m.box.y + dy, w: m.box.w, h: m.box.h };
      lines = [];
      for (const ax of ["x", "y"]) {
        const p = pick[ax]; if (!p) continue;
        if (p.gap) { const gp = gapSnap(fb, bx, eps, ax); if (gp) lines.push(...gp.marks); continue; }  // 붙은 자리에서 다시 재어 표시(두 축이 다 움직인 뒤의 자리)
        const sp = lineSpan(t[ax], t[ax === "x" ? "xs" : "ys"], p.t, ax === "x" ? [fb.y, fb.y + fb.h] : [fb.x, fb.x + fb.w], eps);
        lines.push([ax === "x" ? "v" : "h", p.t, ...(sp || [])]);
      }
    }
    return { dx, dy, lines };
  }
  function rotAngle(cx, cy, mx, my, snap15) {
    let a = ((Math.atan2(my - cy, mx - cx) * 180 / Math.PI + 90) % 360 + 360) % 360;
    if (snap15) return Math.round(a / 15) * 15 % 360;
    a = Math.round(a) % 360; for (const s of [0, 90, 180, 270, 360]) if (Math.abs(a - s) <= 3) a = s % 360;
    return a;
  }
  /** 회전 손잡이 끌기(세 화면 같은 규칙 - 화면은 어댑터만 준다). 누름은 document 에서 먼저 잡아(capture) 개체 끌기·본문 클릭으로 넘어가지 않게 한다. Esc = 그만(값 그대로)
   *   o.find(e) → 눌린 회전 손잡이 요소 | null · o.target(h) → { id, el, rot } | null(돌릴 개체 · el 의 바깥 사각형 가운데가 회전 중심)
   *   o.show(t, a) 끄는 동안의 미리 보기(a 도) · o.commit(t, a) 놓았을 때(값이 바뀐 경우만) · o.cancel(t) Esc 뒤(고르기 되살리기 등) · o.start(t) · o.done(t) 선택 */
  function rotator(o) {
    const doc = o.doc || document, win = doc.defaultView; let rd = null;
    const end = (apply) => {
      win.removeEventListener("pointermove", move); win.removeEventListener("pointerup", up); doc.removeEventListener("keydown", key, true);
      const d = rd; rd = null; if (!d) return;
      if (o.done) o.done(d);
      if (!apply || d.now === null || d.now === d.rot) { o.show(d, d.rot); if (!apply && o.cancel) o.cancel(d); return; }
      o.commit(d, d.now);
    };
    const move = (e) => { if (!rd) return; rd.now = rotAngle(rd.cx, rd.cy, e.clientX, e.clientY, e.shiftKey); o.show(rd, rd.now); };
    const up = () => end(true);
    const key = (e) => { if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); end(false); } };
    const down = (e) => {
      const h = o.find(e); if (!h) return;
      e.preventDefault(); e.stopPropagation();  // 개체 끌기·칸 고르기로 넘어가지 않게
      if (e.type !== "pointerdown" || e.button !== 0 || rd) return;
      const t = o.target(h); if (!t || !t.el) return;
      const r = t.el.getBoundingClientRect();  // 돌린 요소의 바깥 사각형 - 가운데는 개체의 가운데와 같다
      rd = { ...t, cx: r.left + r.width / 2, cy: r.top + r.height / 2, rot: ((+t.rot || 0) % 360 + 360) % 360, now: null };
      if (o.start) o.start(rd);
      win.addEventListener("pointermove", move); win.addEventListener("pointerup", up); doc.addEventListener("keydown", key, true);
    };
    doc.addEventListener("pointerdown", down, true); doc.addEventListener("mousedown", down, true);
    return { active: () => !!rd };
  }

  function attach(o) {
    const doc = (o.layers[0] || {}).ownerDocument || document, win = doc.defaultView;
    let sel = [], drag = null;
    const multi = o.multi !== false, rules = (id) => (o.rules ? o.rules(id) || {} : {});
    const selClass = o.selClass || "sel";
    // 고른 표시 - 잠긴 개체(rules(id).locked)는 nx-locked 도(손잡이를 감추고 점선 - nexa-shell.css · 0.26.58)
    const mark = () => { for (const L of o.layers) for (const el of L.querySelectorAll(".nx-sel")) el.classList.remove("nx-sel", "nx-locked", selClass); for (const id of sel) { const el = o.el(id); if (el) { el.classList.add("nx-sel", selClass); if (rules(id).locked) el.classList.add("nx-locked"); } } };
    function select(ids, quiet) {
      const next = [...new Set((ids || []).filter((id) => id != null))];
      const same = next.length === sel.length && next.every((id, i) => id === sel[i]);
      sel = next; mark(); if (!same && !quiet && o.onSelect) o.onSelect(sel.slice());
    }
    const clear = () => select([]);
    let ptrAt = -1e9;
    function onDown(e) {
      if (e.type === "pointerdown") ptrAt = e.timeStamp; else if (e.timeStamp - ptrAt < 800) return;  // 같은 누르기의 mousedown - pointerdown 에서 이미 처리했다
      if (e.button !== 0 && e.button !== 2) return;
      const id = o.hit(e.target, e); if (id == null) return;
      if (o.onPress) o.onPress(id, e);
      const handleEl = e.target.closest && e.target.closest("[data-nxh], .nx-h");
      const add = multi && !handleEl && (e.shiftKey || e.ctrlKey || e.metaKey);  // 손잡이 위에서는 고르기를 바꾸지 않는다 - Shift 는 비율(크기 조절)
      { const next = pick(sel, id, add); if (next !== sel) select(next); }  // 눌러 고르기 규칙은 pick 하나(슬라이드도 같은 함수)
      if (e.button !== 0 || add || !sel.includes(id)) return;
      const handle = handleEl ? handleEl.dataset.nxh || "se" : null;
      const ids = (handle ? [id] : sel).filter((x) => !rules(x).locked); if (!ids.length) return;
      e.preventDefault(); if (doc.activeElement && doc.activeElement.blur && !o.keepFocus) doc.activeElement.blur();
      drag = { hit: id, ids, handle, x: e.clientX, y: e.clientY, start: new Map(ids.map((x) => [x, o.rect(x)])), anchor: o.place ? (o.box ? o.box(id) : o.rect(id)) : null, moved: false, last: null };
      if (o.place && handle) { const b = o.box ? o.box(id) : null, r0 = drag.start.get(id); drag.off = b && r0 ? { x: b.x - r0.x, y: b.y - r0.y } : { x: 0, y: 0 }; }  // 격자는 o.box 의 좌표 공간(없으면 rect)
      for (const t of ["pointermove", "mousemove"]) win.addEventListener(t, onMove);
      for (const t of ["pointerup", "mouseup"]) win.addEventListener(t, onUp);
    }
    function calc(e) {
      const k = o.scale() || 1; let dx = (e.clientX - drag.x) / k, dy = (e.clientY - drag.y) / k;
      if (!drag.moved && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 3) return null;  // 화면 3px 을 넘어야 시작
      drag.moved = true;
      if (drag.handle) {
        const id = drag.ids[0], r = rules(id), corner = drag.handle.length === 2;
        if (drag.handle === "p1" || drag.handle === "p2") {  // 선 끝점 - 반대쪽 끝은 제자리 · 격자(Ctrl = 풀기) · Shift = 15° 단위. rect 에 flip · swap 이 실린다(화면 commit 이 flip 과 화살 머리를 쓴다)
          if (o.endRect) return [{ id, rect: o.endRect(id, drag.start.get(id), drag.handle, dx, dy, e) }];  // 끝점 좌표를 따로 가진 화면(슬라이드 x1 · y1 · x2 · y2 - 방향이 자유)은 계산을 직접 준다
          const fr = e.ctrlKey || e.metaKey, off = drag.off || { x: 0, y: 0 };
          return [{ id, rect: moveEnd({ ...drag.start.get(id), flip: !!r.flip }, drag.handle, dx, dy, { shift: e.shiftKey, place: o.place && !fr ? (v, ax) => o.place(v + off[ax], false) - off[ax] : null }) }];
        }
        const keep = r.ratio === "keep" ? corner && !e.shiftKey : r.ratio === "shift" ? e.shiftKey : false;  // 그림(keep) = 모서리에서만 비율 유지 · 변은 한쪽만
        const min = r.line ? 0 : r.min === undefined ? 1 : r.min, rot = +r.rot || 0, fr = e.ctrlKey || e.metaKey;
        let rect;
        if (o.resizeRect) rect = o.resizeRect(id, drag.start.get(id), drag.handle, dx, dy, e);  // 크기 계산을 화면이 준다(슬라이드 - resizeEdges: 끈 변 격자 · 그림 비율 · 돌린 요소). 배선(누름 · 문턱 · 미리 보기 · 놓기)은 같다
        else {
          rect = resizeRot(drag.start.get(id), drag.handle, dx, dy, rot, { keep, line: !!r.line, min });
          // 격자(o.place)가 있으면 끈 변을 격자에(Ctrl = 풀기) - 비율 유지 · 선 · 돌린 개체는 맞추지 않는다(슬라이드와 같은 규칙)
          if (o.place && !keep && !r.line && !(rot % 360)) { const off = drag.off || { x: 0, y: 0 }; rect = snapEdges(rect, drag.handle, (v, ax) => o.place(v + off[ax], fr) - off[ax], min); }
        }
        // 맞춤 안내선(0.26.57) - 격자 뒤에 끄는 변을 목표선 · 이웃의 너비 · 높이에 붙인다(옮기기와 같은 목표 · 같은 허용 범위). Ctrl · 선 · 돌린 개체 · 옵션에서 끈 때는 붙이지 않는다
        drag.lines = null;
        if (drag.gon === undefined) drag.gon = !!o.guides && guidesOn();  // 옵션은 끌기 시작 때 한 번 읽는다
        if (drag.gon && !fr && !r.line && !(rot % 360)) {
          const s0 = drag.start.get(id);
          if (!drag.rt) {  // 끌기 시작 때 한 번 - 목표(o.box 의 좌표 공간)와 rect → box 어긋남
            const b0 = o.box ? o.box(id) : null; drag.roff = b0 ? { x: b0.x - s0.x, y: b0.y - s0.y } : { x: 0, y: 0 };
            const sb = { x: s0.x + drag.roff.x, y: s0.y + drag.roff.y, w: s0.w, h: s0.h };
            drag.rt = { t: nearTargets(o.guides([id]) || null, sb, 40), sb };
          }
          const f = drag.roff, g = resizeSnap({ x: rect.x + f.x, y: rect.y + f.y, w: rect.w, h: rect.h }, drag.rt.sb, drag.handle, drag.rt.t, o.snapTol ? o.snapTol(k) : 6 / k, { keep, min, eps: 0.5 / k, mark: 8 / k });
          if (g.lines.length) {
            rect = { ...rect, x: g.rect.x - f.x, y: g.rect.y - f.y, w: g.rect.w, h: g.rect.h };
            if (o.resizeRect) rect = { ...rect, x: Math.round(rect.x), y: Math.round(rect.y), w: Math.round(rect.w), h: Math.round(rect.h) };  // 슬라이드 = 정수 px(resizeEdges 와 같다)
            drag.lines = g.lines;
          }
        }
        return [{ id, rect }];
      }
      if (drag.gon === undefined) drag.gon = !!o.guides && guidesOn();  // 맞춤 안내선(옵션 '편집' 탭 - 끄면 격자만) · 끌기 시작 때 한 번
      const free = e.ctrlKey || e.metaKey, gon = drag.gon;
      if (gon && !free) {  // 안내선·붙음(슬라이드의 스마트 가이드와 같은 규칙) - 움직이는 (묶음) 상자의 왼쪽·가운데·오른쪽(위·가운데·아래)을 목표선에 · Ctrl = 붙지 않음 · Shift 로 잠근 축은 그대로
        if (!drag.gb) {  // 끌기 시작 때 한 번 - 묶음 상자와 목표선(같은 좌표 공간: o.box - 없으면 rect) · 같은 간격 후보는 가까운 40개
          const bs = drag.ids.map((id) => (o.box ? o.box(id) : drag.start.get(id))).filter(Boolean);
          const x1 = Math.min(...bs.map((b) => b.x)), y1 = Math.min(...bs.map((b) => b.y)), x2 = Math.max(...bs.map((b) => b.x + b.w)), y2 = Math.max(...bs.map((b) => b.y + b.h));
          drag.gb = bs.length ? { x: x1, y: y1, w: x2 - x1, h: y2 - y1 } : null; drag.gt = (bs.length && nearTargets(o.guides(drag.ids), drag.gb, 40)) || null;
        }
      }
      // 이동량 계산은 moveBy 하나(슬라이드도 같은 함수) - 한 축 잠금 → (o.place 가 있으면) 누른 개체를 격자에 → 안내선 붙음
      const mv = moveBy(dx, dy, { shift: e.shiftKey, free: free || !gon, place: o.place ? (v) => o.place(v, free) : null, anchor: drag.anchor, box: drag.gb, targets: drag.gt, tol: o.snapTol ? o.snapTol(k) : 6 / k, eps: 0.5 / k });
      dx = mv.dx; dy = mv.dy; drag.lines = mv.lines;
      return drag.ids.map((id) => { const s = drag.start.get(id); return { id, rect: { x: s.x + dx, y: s.y + dy, w: s.w, h: s.h } }; });
    }
    function onMove(e) {
      if (!drag) return; const list = calc(e); if (!list) return; drag.last = list;
      for (const it of list) o.preview(it.id, it.rect, drag.handle ? "resize" : "move");
      if (o.showGuides) o.showGuides(drag.lines && drag.lines.length ? drag.lines : null);
    }
    function onUp(e) {
      for (const t of ["pointermove", "mousemove"]) win.removeEventListener(t, onMove);
      for (const t of ["pointerup", "mouseup"]) win.removeEventListener(t, onUp);
      const d = drag; drag = null; if (!d) return;
      if (o.showGuides) o.showGuides(null);
      const list = d.last;
      if (!d.moved || !list) { if (!d.moved && !d.handle && sel.length > 1) select([d.hit]); return; }  // 여럿 고른 것 중 하나를 끌지 않고 누르기만 했으면 그것만 남긴다(PowerPoint 와 같다)
      for (const it of list) o.preview(it.id, null);
      o.commit(list, d.handle ? "resize" : "move");
      mark();
    }
    function onKey(e) {
      if (!sel.length || e.isComposing || (o.editing && o.editing(e))) return;
      if (drag && drag.moved) { if (keyCmd(e)) { e.preventDefault(); e.stopPropagation(); } return; }  // 끄는 중에는 개체 키(지우기 · 화살표 · 복제 · 순서 · Esc)를 받지 않는다 - 끌던 개체가 지워지거나 두 번 옮겨지지 않게(세 화면 같은 기준)
      const t = e.target;
      // o.keys(e, 명령) - 둘째 인자 = 이 키의 명령(없으면 null · 화면이 명령마다 받을지 정할 수 있다). o.keys 가 없으면 입력칸 · 본문 편집기 · 대화 상자에서 온 키는 받지 않는다
      if (o.keys) { if (!o.keys(e, keyCmd(e))) return; } else if (t && t.closest && t.closest("input, select, textarea, [contenteditable=true], .dlg, .nd-box")) return;
      const free = sel.filter((id) => !rules(id).locked), kc = keyCmd(e); if (!kc) return;  // 키 → 명령은 keyCmd 하나(슬라이드도 같은 함수)
      const eat = () => { e.preventDefault(); e.stopPropagation(); };  // 여기서 처리한 키는 화면의 다른 처리기(셀 이동·채우기 등)로 가지 않는다
      if (kc.cmd === "clear") { eat(); clear(); return; }
      if (kc.cmd === "all") { if (!o.all) return; eat(); select(o.all() || []); return; }  // 개체를 고른 채 Ctrl+A = 이 화면의 개체 모두(o.all 이 없으면 화면이 처리)
      if (kc.cmd === "remove") { eat(); if (free.length) { const ids = free.slice(); select(sel.filter((id) => !ids.includes(id)), true); o.remove(ids); if (o.onSelect) o.onSelect(sel.slice()); } return; }
      if (kc.cmd === "duplicate") { if (!o.duplicate) return; eat(); if (free.length) { const made = o.duplicate(free.slice()); if (made && made.length) select(made); } return; }
      if (kc.cmd === "order") { if (!o.order) return; eat(); if (free.length) o.order(kc.how, free.slice()); return; }  // 겹침 순서(슬라이드와 같은 키)
      const step = o.step || [1, 8], mv = nudge(kc.key, kc.big, step[0], step[1]); if (!mv || !free.length) return;
      eat();
      o.commit(free.map((id) => { const r = o.rect(id); return { id, rect: { x: r.x + mv[0], y: r.y + mv[1], w: r.w, h: r.h } }; }), "nudge"); mark();
    }
    const onDocDown = (e) => { if (!sel.length || drag) return; if (o.keepOn && o.keepOn(e)) return; if (o.layers.some((L) => L.contains(e.target)) && o.hit(e.target, e) != null) return; if (e.target.closest && e.target.closest(".menu")) return; clear(); };
    for (const L of o.layers) { L.addEventListener("pointerdown", onDown); L.addEventListener("mousedown", onDown); }
    doc.addEventListener("mousedown", onDocDown);
    doc.addEventListener("keydown", onKey, true);
    // 복사 · 잘라내기 · 붙여넣기(DR-P31 - 세 화면 같은 기준 · 형식과 보관은 nexa-clip.js). 개체를 고른 채 Ctrl+C/X 면
    //   시스템 클립보드에 text/plain = 개체의 실제 글 · text/html = 그 내용 + 표식(id)을 쓰고, 사본(화면의 원본 모형 + 화면 사이 공용 모형)은 이 화면의 CLIP 과 localStorage 에 둔다.
    // Ctrl+V 는 클립보드가 그 표식(HTML 이 없으면 그 글)일 때만 받는다(아니면 화면의 원래 붙여넣기 - 그림 · 셀 · 본문 - 로 흘려보낸다):
    //   같은 종류 화면에서 복사한 것 = o.paste(data, n)(n = 거듭 붙인 횟수 1, 2, …) · 다른 종류 화면(슬라이드 → 페이지 · 시트 …)에서 복사한 것 = o.pasteForeign(공용 모형, n)
    //   Ctrl+Shift+V = 글로 붙여넣기 - o.pasteText(글)(슬라이드 = 새 글 상자) · 없으면 화면의 글 붙여넣기(본문 · 셀)로 흘려보낸다
    // 화면이 주는 것: o.kind(slide | page | sheet) · o.copy(ids) → 사본 · o.paste · o.portable(ids) → 공용 모형 · o.text(ids) → 글 · o.pasteForeign · o.pasteText · o.api(다른 작업 공간의 그림 올리기)
    //   · o.png(ids) → Promise<Blob | null>(화면 렌더를 찍은 그림 - 없으면 공용 모형을 canvas 에 그린다) · o.pasteAs(mode, data)(Ctrl+Alt+V 골라 붙여넣기 - 밖에서 온 표 · 그림 · 글) · o.pasteFace(true 면 고르기에 '원본 글꼴 유지' - mode = face · 슬라이드만)
    //   · o.pastePpt(true 면 고르기에 PowerPoint 도형 '개체로' - mode = ppt · 화면의 pasteAs 가 PowerPoint 도형 길(pptPaste)로 · 슬라이드만 · F17)
    //   · o.native(cl, alive)(브라우저가 못 올리는 형식을 화면이 더한다 - 슬라이드의 요소 → PowerPoint 고유 형식 · 쓰기가 끝날 때마다 불린다)
    //   · o.assets(사본)(원본 안의 그림 주소 자리 · 다른 덱 연결 → NexaClip.moveIn 꼴) - 있으면 다른 작업 공간에서 복사한 같은 종류도 원본 그대로(o.paste) 붙인다(F5). 없으면 공용 모형으로(전과 같다)
    const C = () => root.NexaClip || null;
    const okFor = (e, cmd) => !(o.editing && o.editing(e)) && (o.keys ? !!o.keys(e, { cmd }) : !(e.target && e.target.closest && e.target.closest("input, select, textarea, [contenteditable=true], .dlg, .nd-box")));
    let shiftAt = 0;   // 마지막으로 Ctrl+Shift+V 를 누른 때 - paste 이벤트에는 Shift 가 실리지 않아 keydown 에서 기억한다
    const seen = {};   // 다른 화면 · 다른 탭에서 온 복사(id)를 여기서 붙인 횟수
    // html = 이 복사가 시스템 클립보드에 text/html(표식)을 바로 쓰는가(copy 이벤트의 setData = true · 메뉴 복사 = 쓰기가 끝난 뒤 htmlDone 으로 · 못 쓰면 false) - rec.html(PG-170 · NexaClip.match)
    function copySel(cut, html) {  // → CLIP | null. 복사 = 고른 것 전부 · 잘라내기 = 잠기지 않은 것만(지운다)
      // 개체 안의 일부만 고른 중이면(슬라이드 표의 고른 칸 - o.part(cut) → { kind, data, portable, plain, cut() } | { blocked } | null) 그것만 복사하고, 잘라내기는 개체를 지우지 않고 part.cut() 에 맡긴다
      const part = o.part ? o.part(!!cut) || null : null; if (part && part.blocked) return null;
      const ids = part ? sel.slice() : cut ? sel.filter((id) => !rules(id).locked) : sel.slice(); if (!part && (!o.copy || !ids.length || (cut && !o.remove))) return null;
      const data = part ? part.data : o.copy(ids); if (data == null) return null;
      const c = C(), id = c ? c.newId() : Math.random().toString(36).slice(2, 10);
      let portable = null, plain = "";
      // 공용 모형과 글을 따로 만든다 - 공용 모형이 던져도 이 화면 안 붙여넣기(data)와 text/plain 은 된다 · 조용히 넘기지 않고 콘솔에 남긴다(시나리오가 '빈 복사'가 아니라 오류로 잡게 - 0.25.220 xfPt 회귀)
      try { portable = part ? part.portable || null : o.portable ? o.portable(ids) || null : null; } catch (err) { portable = null; console.error("[clip] 공용 모형 실패", err); }
      try { plain = part ? part.plain || (c && portable ? c.plain(portable) : "") : o.text ? o.text(ids) || "" : c && portable ? c.plain(portable) : ""; } catch (err) { plain = ""; console.error("[clip] 복사 글 실패", err); }
      CLIP = { id, ids, cut: !!cut, t: Date.now(), kind: o.kind || "", ws: c ? c.WS() : "", data, portable, plain, n: 0, mark: `[nexa 개체 ${ids.length}개 · ${id.slice(0, 6)}]`, part: part ? part.kind || "part" : "" };
      if (c) c.put({ id, kind: CLIP.kind, ws: CLIP.ws, data, portable, plain, t: Date.now(), html: !!html, ...(part ? { part: CLIP.part } : {}) });
      if (cut && part) { if (part.cut) part.cut(); }
      else if (cut) { select(sel.filter((id) => !ids.includes(id)), true); o.remove(ids); if (o.onSelect) o.onSelect(sel.slice()); }
      return CLIP;
    }
    const clipHtml = (cl) => (C() ? C().html(cl.id, cl.portable || []) : "");
    /** 보관한 복사(rec)를 붙인다 → 새 id 들(다른 작업 공간의 그림을 올려야 하면 나중에 붙고 [] 를 돌려준다) */
    function pasteRec(rec) {
      const mine = !!(CLIP && CLIP.id === rec.id), n = mine ? ++CLIP.n : (seen[rec.id] = (seen[rec.id] || 0) + 1), c = C();
      const here = mine || !c || rec.ws === c.WS();
      let made = [];
      const same = rec.kind === (o.kind || ""), data = unlocked(mine ? CLIP.data : rec.data);  // 사본은 잠기지 않는다(unlocked - 잘라 붙이기 · 다른 작업 공간도 같은 자료)
      // 다른 작업 공간의 원본에 그림이 없는가(화면의 o.assets 로 본다) - 칸 일부 복사는 그림이 없을 때만 그대로 받는다(F5)
      const noPics = () => { try { const a = o.assets ? o.assets(JSON.parse(JSON.stringify(data))) : null; return !!a && !(a.pics || []).length && !(a.links || []).length; } catch (e) { return false; } };
      // 일부 복사(표 칸)를 받을 자리(고른 칸)가 있으면 그 자리에 - 화면이 받았으면(true) 새 개체로 붙이지 않는다
      if (rec.part && o.pastePart && same && data != null && (here || noPics()) && o.pastePart(data, rec)) return [];
      if (same && here && o.paste) made = o.paste(data, n) || [];
      else if (same && o.paste && o.assets && data != null && c && c.moveIn) {
        // 다른 작업 공간의 같은 종류 화면(F5) - 원본 그대로 붙인다: 그림은 이 작업 공간으로 옮기고(못 가져온 그림의 개체만 뺀다) · 다른 덱 연결(시트 연결)은 끊고 값만
        c.moveIn(data, rec, o.assets, o.api).then((r) => {
          const m = r.data && r.data.length ? o.paste(r.data, n) || [] : []; if (m.length) select(m);
          const say = [...(r.lost ? [`그림 ${r.lost}개는 가져오지 못했습니다`] : []), ...(r.cut ? [`시트 연결 ${r.cut}개는 끊고 값만 붙였습니다`] : [])];
          afterSay(say.join(" · "), o.toast);
        });
        return [];
      }
      else if (o.pasteForeign && rec.portable && rec.portable.length) {
        // 차트(svg 가 실린 other - F23)는 붙일 때 그림으로 그려 이 작업 공간에 올린 뒤 붙인다(그 순서: 다른 작업 공간 그림 옮기기 → 차트 그리기 - 그린 그림에는 옮길 주소가 없다)
        const charts = !!(c && c.svgPics && o.api) && rec.portable.some((it) => it && it.kind === "other" && typeof it.svg === "string" && it.svg);
        if ((!here && c && o.api) || charts) {  // 다른 작업 공간 - 그림을 이 작업 공간에 올린 뒤 붙인다
          const list0 = c.clean ? c.clean(rec.portable) : rec.portable;
          (here ? Promise.resolve({ list: list0, lost: 0 }) : c.localize(list0, rec, o.api))
            .then((r) => (charts ? c.svgPics(r.list, o.api).then((s) => ({ list: s.list, lost: r.lost, n: s.n })) : { ...r, n: 0 }))
            .then((r) => {
              const m = o.pasteForeign(unlocked(r.list), n, rec) || []; if (m.length) select(m);
              const say = [...(r.n ? [`차트 ${r.n}개는 그림으로 붙였습니다`] : []), ...(r.lost ? [`그림 ${r.lost}개는 가져오지 못했습니다`] : [])];
              afterSay(say.join(" · "), o.toast);
            });
          return [];
        }
        made = o.pasteForeign(unlocked(c && c.clean ? c.clean(rec.portable) : rec.portable), n, rec) || [];
      } else if (o.toast) o.toast("다른 화면에서 복사한 개체라 여기에는 붙일 수 없습니다", 3500);
      if (made.length) select(made);
      return made;
    }
    function onCopy(e) {
      if (!sel.length || !o.copy || drag || !okFor(e, e.type)) return;
      const cl = copySel(e.type === "cut", !!(e.clipboardData && C())); if (!cl) return;  // 아래에서 바로 text/html 을 쓴다(PG-170)
      if (e.clipboardData) {
        if (C()) { e.clipboardData.setData("text/plain", cl.plain || ""); e.clipboardData.setData("text/html", clipHtml(cl)); }
        else e.clipboardData.setData("text/plain", cl.mark);
      }
      eat(e);  // 화면의 셀 · 표 복사로 넘어가지 않는다
      pushPng(cl);
    }
    /** 그림(PNG)도 같이 올린다 - 위의 글 · HTML 은 바로 올라가 있고, 그림이 준비되면(슬라이드는 서버가 찍어 1~3초) 같은 글 · HTML 에 image/png 를 더해 한 번 더 쓴다.
     *  사용자 입력(복사 키) 안에서 불러야 하고 https · localhost 에서만 된다. 그 사이 다른 것을 복사했으면 쓰지 않는다. 그림을 못 만들면 앞의 것이 그대로 남는다 */
    function pushPng(cl) {
      if (o.native) root.setTimeout(() => native(cl), 0);  // copy 이벤트가 끝나야 글 · HTML 이 클립보드에 올라가 있다
      const c = C(); if (!c || !c.writeWithPng || !cl.portable) return;
      c.writeWithPng({ html: clipHtml(cl), plain: cl.plain, alive: () => !!CLIP && CLIP.id === cl.id, after: () => native(cl),
        make: () => Promise.resolve().then(() => (o.png && !cl.cut && !cl.part ? o.png(cl.ids, cl) : null)).catch(() => null).then((b) => b || c.draw(cl.portable)) });  // 잘라낸 것은 화면에 없다 - 공용 모형으로 그린다
    }
    /** 브라우저가 올리지 못하는 형식(다른 프로그램의 고유 형식)을 화면이 더한다 - o.native(cl, alive). 브라우저의 쓰기는 클립보드를 통째로 바꾸므로 쓰기가 끝날 때마다 부른다
     *  (복사 직후 한 번 · 그림을 더한 쓰기 뒤 한 번). 그 사이 다른 것을 복사했으면 부르지 않는다 */
    function native(cl) {
      if (!o.native || !CLIP || CLIP.id !== cl.id) return;
      try { o.native(cl, () => !!CLIP && CLIP.id === cl.id); } catch (err) { /* 덧붙이기 실패 - 복사는 됐다 */ }
    }
    // 같은 document 에 건 화면의 다른 듣개(페이지의 표 · 그림 붙여넣기 - 같은 capture 단계)가 같은 것을 또 처리하지 않게 stopImmediatePropagation 까지 한다(이 듣개가 먼저 걸려 있다)
    const eat = (e) => { e.preventDefault(); e.stopPropagation(); if (e.stopImmediatePropagation) e.stopImmediatePropagation(); };
    // 받을 자리가 아닌가 - 화면이 o.keys 를 주면 그것을 따른다(시트는 격자 초점이 textarea#editor 라 입력칸 검사로는 가릴 수 없다). 없으면 입력칸 · 대화 상자에서만 막는다(본문 캐럿 자리는 받는다)
    const blockedAt = (e) => { const t = e.target; return (o.keys ? !o.keys(e, { cmd: "paste" }) : !!(t && t.closest && t.closest("input, select, textarea, .dlg, .nd-box"))) || !!(o.editing && o.editing(e)); };
    let pasteAt = 0;  // 마지막 paste 이벤트가 온 때(Ctrl+Shift+V 뒤에 이벤트가 왔는지 본다)
    function onPaste(e) {
      pasteAt = Date.now();
      const dt = e.clipboardData; if (!dt) return;
      const txt = dt.getData("text/plain"), c = C();
      // 보관한 것(localStorage)이 그 사이 다른 탭의 복사로 바뀌었어도 클립보드의 표식이 이 화면의 것이면 이 화면의 사본을 쓴다
      const rec = c ? c.match(dt) || (CLIP && c.idOf && c.idOf(dt) === CLIP.id ? CLIP : null) : null;
      if (!rec) {
        if (!MARK_RE.test(txt)) return;  // 밖에서 복사한 것 - 화면의 원래 붙여넣기로
        // 옛 표식 글(이 판 전에 복사했거나 nexa-clip.js 없이 복사) - 본문 · 셀에 표식 글이 들어가지 않게 삼킨다. 이 화면에서 복사한 것이면 붙인다(engine-request #35)
        eat(e);
        if (o.paste && CLIP && txt === CLIP.mark && okFor(e, "paste")) pasteRec(CLIP);
        else if (o.toast) o.toast("다른 화면(또는 새로 고치기 전)에서 복사한 개체라 여기에 붙일 수 없습니다 - 이 화면에서 다시 복사하세요", 4000);
        return;
      }
      const asText = Date.now() - shiftAt < 1500; shiftAt = 0;
      if (blockedAt(e)) return;  // 입력칸 · 글 편집 중 - 개체로는 붙이지 않는다. text/plain 이 개체의 글이므로 그 글이 들어가게 둔다(전에는 표식 글이라 삼켰다)
      if (asText) {  // 글로 붙여넣기(Ctrl+Shift+V)
        if (!o.pasteText) return;  // 화면의 글 붙여넣기(본문 · 셀)로 흘려보낸다
        eat(e);
        const made = o.pasteText(rec.plain || txt, rec) || []; if (made.length) select(made);
        return;
      }
      eat(e);
      pasteRec(rec);
    }
    function onPasteKey(e) {
      if (!(e.ctrlKey || e.metaKey) || !(e.key === "v" || e.key === "V" || e.code === "KeyV")) return;
      if (e.shiftKey && !e.altKey) {
        const t0 = (shiftAt = Date.now());
        // 편집할 수 없는 자리(슬라이드 캔버스)에서는 브라우저가 Ctrl+Shift+V 에 paste 이벤트를 내지 않을 수 있다 - 잠깐 기다려 오지 않았으면 클립보드의 글을 직접 읽어 글로 붙인다.
        // 화면이 그 키를 따로 썼으면(슬라이드의 서식 적용 - 기본 동작을 막는다) 하지 않는다
        if (o.pasteText && !e.repeat && !blockedAt(e)) root.setTimeout(() => {
          if (pasteAt >= t0 || e.defaultPrevented || shiftAt !== t0) return;
          shiftAt = 0;
          const nc = win.navigator && win.navigator.clipboard; if (!nc || !nc.readText) return;
          nc.readText().then((txt) => { if (txt && txt.trim()) { const made = o.pasteText(txt) || []; if (made.length) select(made); } }).catch(() => {});
        }, 250);
        return;
      }
      // 골라 붙여넣기(Ctrl+Alt+V) - 클립보드에 있는 형식 중에서 고른다: 복사한 개체 그대로 · 표 / 그림 / 글(화면의 o.pasteAs · 창과 읽기는 nexa-clip.js special). 받을 자리 기준은 붙여넣기와 같다(본문 캐럿 자리도 받는다)
      // 화면이 o.pasteCtx(e) 를 주면 글 편집 중(o.editing - 페이지 글 상자)에도 창을 띄우고, 그 자리(ctx)를 pasteAs 셋째 인자로 · ctx.off = 이 자리에서 끌 항목과 까닭(F9)
      const editingOk = !!o.pasteCtx && !!(o.editing && o.editing(e)) && !(o.keys ? !o.keys(e, { cmd: "paste" }) : !!(e.target && e.target.closest && e.target.closest("input, select, textarea, .dlg, .nd-box")));
      if (e.altKey && !e.shiftKey && o.pasteAs && C() && C().special && !e.repeat && !drag && (editingOk || !blockedAt(e))) {
        e.preventDefault(); e.stopPropagation();
        openSpecial(e);
      }
    }
    /** 골라 붙여넣기 창(nexa-clip.js special) - Ctrl+Alt+V 와 화면의 명령(기능 찾기)이 같이 쓴다. e = 그 키(있으면 화면의 pasteCtx 로 받을 자리를 잡는다 · 없으면 자리 없음 = 키와 같은 기본 자리) */
    function openSpecial(e) {
      if (!o.pasteAs || !C() || !C().special) return false;
      const ctx = o.pasteCtx && e ? o.pasteCtx(e) || null : null;
      C().special({ toast: o.toast, face: !!o.pasteFace, ppt: !!o.pastePpt, off: ctx && ctx.off, more: o.pasteMore ? (d) => o.pasteMore(d, ctx) : null, pasteAs: (mode, d) => (mode === "default" && d.rec ? pasteRec(d.rec) : o.pasteAs(mode, d, ctx)) });
      return true;
    }
    /** 메뉴의 복사 · 잘라내기 - 키 입력이 아니라 copy 이벤트가 없다. 되는 만큼 시스템 클립보드에 같은 형식으로 쓴다(권한이 없어도 이 화면 · 다른 화면 붙여넣기는 보관한 것으로 된다) */
    function writeClip(cl) {
      try {
        const nc = win.navigator.clipboard; if (!nc) return;
        if (C() && nc.write && win.ClipboardItem) {
          const items = { "text/html": new win.Blob([clipHtml(cl)], { type: "text/html" }) };
          if (cl.plain) items["text/plain"] = new win.Blob([cl.plain], { type: "text/plain" });
          nc.write([new win.ClipboardItem(items)]).then(() => { htmlDone(cl); native(cl); }, () => { if (nc.writeText) nc.writeText(cl.plain || cl.mark).catch(() => {}); });  // 글만 쓴 폴백 = rec.html 은 false 그대로(글 일치로 알아본다)
        } else if (nc.writeText) nc.writeText((C() ? cl.plain : "") || cl.mark).catch(() => {});
      } catch (err) { /* 권한 없음 - 메뉴 붙여넣기는 된다 */ }
    }
    /** 메뉴 복사의 HTML 쓰기가 끝났다 - 보관한 rec 이 아직 이 복사면 html = true 로(그 뒤 클립보드에 HTML 이 아예 없으면 다른 곳에서 같은 글을 복사한 것 - PG-170) */
    function htmlDone(cl) { const c = C(); if (!c || !c.get || !c.put) return; const r = c.get(); if (r && r.id === cl.id && !r.html) c.put({ ...r, html: true }); }
    const stored = () => { const r = C() ? C().get() : null; return r && Date.now() - (+r.t || 0) < 12 * 3600 * 1000 ? r : null; };  // 메뉴 붙여넣기 - 시스템 클립보드를 읽지 못하므로 보관한 것(12시간 안)을 쓴다
    doc.addEventListener("copy", onCopy, true); doc.addEventListener("cut", onCopy, true); doc.addEventListener("paste", onPaste, true); doc.addEventListener("keydown", onPasteKey, true);
    return {
      selection: () => sel.slice(), select, clear, refresh: mark, dragging: () => !!(drag && drag.moved),
      // 여러 개를 한 번에 옮긴 자리를 모델에 쓴다(맞춤 · 간격 같게 - 끌어 옮긴 뒤와 같은 o.commit · 실행 취소 한 단계) - list = [{ id, rect }] · why 기본 "align"(화면의 commit 은 resize 가 아니면 옮기기로 받는다)
      apply: (list, why) => { if (!list || !list.length) return false; o.commit(list, why || "align"); mark(); return true; },  // dragging - 끌어 옮기는(크기를 바꾸는) 중인가(화면의 키 처리가 묻는다)
      // 메뉴용 - copy(cut) 고른 것을 개체 클립보드에(시스템 클립보드 쓰기는 되는 만큼만) · paste() 보관한 복사를 붙임 → 새 id 들 · hasClip()
      copy: (cut) => { const cl = copySel(!!cut); if (cl) writeClip(cl); return !!cl; },
      paste: () => { const s = stored(), r = CLIP && (!s || s.id === CLIP.id || (+CLIP.t || 0) >= (+s.t || 0)) ? CLIP : s; return r ? pasteRec(r) : []; }, hasClip: () => !!(CLIP || stored()),  // 다른 탭 · 화면에서 더 나중에 복사한 것이 있으면 그것
      // 메뉴 붙여넣기가 시스템 클립보드를 직접 읽은 것(navigator.clipboard.read() 로 만든 얇은 객체 { getData }) - 개체 복사면 Ctrl+V(onPaste)와 같은 pasteRec → 새 id 들 · 아니면 null(화면의 붙여넣기로).
      // 직접 읽은 HTML 은 브라우저가 다듬어 표식이 빠졌을 수 있어 글로도 견준다(loose - 골라 붙여넣기 special 과 같은 기준 · PG-178)
      pasteSpecial: () => openSpecial(null),  // 골라 붙여넣기 창을 연다(Ctrl+Alt+V 와 같은 창 · 같은 pasteAs) - 기능 찾기 명령용
      pasteFrom: (dt) => { const c = C(); const rec = c && dt ? c.match(dt, true) || (CLIP && c.idOf && c.idOf(dt) === CLIP.id ? CLIP : null) : null; return rec ? pasteRec(rec) : null; },
      destroy() { for (const L of o.layers) { L.removeEventListener("pointerdown", onDown); L.removeEventListener("mousedown", onDown); } doc.removeEventListener("mousedown", onDocDown); doc.removeEventListener("keydown", onKey, true); doc.removeEventListener("copy", onCopy, true); doc.removeEventListener("cut", onCopy, true); doc.removeEventListener("paste", onPaste, true); doc.removeEventListener("keydown", onPasteKey, true); },
    };
  }

  root.NexaObjects = { HANDLES, afterSay, unlocked, snap, axisLock, inBox, bounds, align, distribute, alignWhy, alignPlan, targetsOf, rotBox, nearTargets, lineSpan, gapSnap, resizeSnap, guideHtml, guidesOn, reorder, moveBy, keyCmd, pick, marquee, marqueePick, nudge, resize, resizeRot, resizeEdges, snapEdges, naturalSize, scaleOf, sizeAtScale, guideSnap, attach, rotAngle, rotator, lineEnds, lineRect, moveEnd, headSwap, textKey, textResult };
  if (typeof module !== "undefined" && module.exports) module.exports = root.NexaObjects;
})(typeof window !== "undefined" ? window : globalThis);
