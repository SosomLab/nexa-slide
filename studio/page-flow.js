// page-flow.js - 페이지 편집기의 실시간 쪽 나눔(PG-102 · docs/dev/page-editor/design.md 10-1)
//   모델(평평한 blocks)과 DOM 구조(#ed 의 자식 = 블록)는 그대로 두고, 쪽 경계에 **빈 자리**만 끼워 넣는다:
//     · 블록째 다음 쪽으로  = 그 블록의 위 여백을 늘린다(push)
//     · 문단 가운데(줄 사이) = 그 줄 앞에 글이 없는 줄(span.pg-gap - 너비 100% inline-block)을 끼운다(split)
//     · 표의 행 사이        = 빈 행(tr.pg-gaprow)을 끼우고, 머리글 행이 있으면 그 사본(tr.pg-headrep)을 다음 쪽 머리에 되풀이한다(row)
//     · 다단 구역의 문단 가운데 = 그 줄부터의 꼬리를 감싸(span.pg-colpart - position relative) **보이는 곳만** 다음 단·다음 쪽 첫 단으로 옮긴다(colsplit).
//       문단의 실제 자리(한 줄기)와 글자 수는 그대로라 편집 엔진이 그대로 돈다. 뒤 블록이 그 이동을 위 여백으로 받는다
//     · 다단 구역의 표 가운데(행 사이) = 그 행부터의 행들을 **보이는 곳만** 다음 단·다음 쪽 첫 단으로 옮긴다(colrow - tr.pg-colrow 의 position relative).
//       표의 실제 자리(한 줄기)와 구조는 그대로다. 머리글 행이 있으면 그 사본(tr.pg-headrep)을 옮긴 조각의 머리에 되풀이한다
//   빈 자리에는 글이 없어 nexa-text 의 위치 계산(글자 수)·한글 조합·선택이 그대로 돈다.
//   NexaPageFlow.plan(items, H, G, linesOf) → {breaks, pages}  순수 계산(시험: tests/page_flow_check.js)
//   NexaPageFlow.create(opts) → {schedule(), run(), clear(), pages()}  화면에 붙이기
(function (root) {
  "use strict";
  const EPS = 0.5;

  /** 단 모양 - 단 k 의 너비(ws[k])와 본문 왼쪽에서 잰 왼쪽 x(xs[k]) (mm). c = {count, gap?, widths?}, cw = 본문 너비.
   *  widths(단마다 너비 비율 - PG-101)가 없거나 모두 같으면 같은 너비(equal) - 전과 정확히 같은 값(w = max(15, (cw - (n-1)·gap) / n) · x = k·(w + gap)) */
  function colGeom(cw, c) {
    const n = c && c.count > 1 ? c.count : 1, gap = n > 1 ? (c.gap === undefined || c.gap === null ? 8 : +c.gap) : 0;
    const r = n > 1 && Array.isArray(c.widths) && c.widths.length === n && c.widths.every((v) => v > 0) && !c.widths.every((v) => v === c.widths[0]) ? c.widths : null;
    if (!r) { const w = n > 1 ? Math.max(15, (cw - (n - 1) * gap) / n) : cw; return { n, gap, equal: true, ws: Array(n).fill(w), xs: Array.from({ length: n }, (_, k) => k * (w + gap)) }; }
    const sum = r.reduce((a, v) => a + v, 0), avail = cw - (n - 1) * gap, ws = r.map((v) => Math.max(5, avail * v / sum)), xs = []; let x = 0;
    for (let k = 0; k < n; k++) { xs.push(x); x += ws[k] + gap; }
    return { n, gap, equal: false, ws, xs };
  }

  /** 쪽 나눔 계산. items = 문서 순서의 블록 [{id, kind: "p"|"table"|"break"|"obj", top, bottom, rows?: [{top, bottom, ok}]}] -
   *  좌표는 **빈 자리를 뺀 자연 위치**(px, 본문 맨 위 = 0). H = 쪽 본문 높이, G = 쪽 본문 사이 거리(아래 여백 + 쪽 틈 + 위 여백).
   *  linesOf(item) → [{top, bottom, fn?}] 그 문단의 줄(넘칠 때만 부른다). 각주: 블록·줄·행의 fn = 달린 각주들의 높이 합, opt.sep = 구분선 높이 -
   *  각주는 그 참조가 놓인 쪽의 아래에 자리를 잡고 본문은 그만큼 덜 들어간다(돌려주는 notes = {쪽: 내준 높이}). 돌려주는 breaks = [{id, type: "push"|"split"|"row", h, gap?, line?, row?}] */
  function plan(items, H, G, linesOf, opt) {
    let r = core(items, H, G, linesOf, opt, null);
    if (!(opt && opt.balance)) return r;
    // 구역 끝 단 균형(opt.balance) - 다단 구역이 **구역 나누기로 끝나면**(단 수가 바뀐다) 그 구역의 마지막 쪽에서 단들의 높이를 고르게 한다(Word 의 이어지는 구역 나누기와 같다).
    //   문서 끝에서 끝나는 구역 · 쪽/단 나누기가 든 구역은 그대로 둔다. 방법: 그 쪽에서 단이 쓸 수 있는 높이(cap)를 줄여 가며 "구역이 같은 쪽에서 끝나고 쪽 수가 늘지 않는" 가장 낮은 높이를 찾는다
    const caps = {};
    for (let i = 0; i < r.regions.length; i++) {
      const g = r.regions[i]; if (!g || !g.closed || g.hasBreak) continue;
      let lo = 0, hi = H, best = null;
      for (let t = 0; t < 14 && hi - lo > 1; t++) {
        const mid = (lo + hi) / 2; caps[i] = { page: g.endPage, cap: mid };
        const x = core(items, H, G, linesOf, opt, caps);
        if (x.regions[i] && x.regions[i].endPage === g.endPage && x.pages <= r.pages) { hi = mid; best = x; } else lo = mid;
      }
      if (best) { caps[i] = { page: g.endPage, cap: hi }; r = best; } else delete caps[i];
    }
    return r;
  }
  function core(items, H, G, linesOf, opt, caps) {
    const out = []; let shift = 0, page = 0, force = false, prevBottom = 0, region = -1; const regions = [];  // regions[i] = 다단 구역 {endPage, closed(구역 나누기로 끝남), hasBreak}
    // 각주 - 쪽마다 아래쪽에 각주 자리를 내준다. res[쪽] = 그 쪽에 내준 높이(구분선 SEP 포함). 줄·행·블록의 fn = 거기 달린 각주들의 높이 합
    const res = {}, SEP = (opt && opt.sep) || 0;
    const start = (p) => p * (H + G), end = () => page * (H + G) + H;
    const need = (fn) => (fn > 0 ? fn + (res[page] ? 0 : SEP) : 0);        // 이 쪽에 각주 fn 을 더 놓는 데 드는 높이
    const capOf = () => { const c = caps && n > 1 ? caps[region] : null; return c && c.page === page ? slotTop() + c.cap : Infinity; };  // 단 균형 - 이 구역의 마지막 쪽에서 단이 쓸 수 있는 아래 끝
    const room = (fn) => Math.min(end() - (res[page] || 0) - need(fn), capOf());  // 그 각주까지 놓고 본문이 쓸 수 있는 아래 끝
    const take = (fn) => { if (fn > 0) res[page] = (res[page] || 0) + need(fn); };
    const untake = (fn) => { if (fn > 0 && res[page]) { res[page] -= fn; if (res[page] <= SEP + EPS) delete res[page]; } };
    const emitPush = (it, h, paged) => {  // 블록의 위 여백으로 실제 자리를 옮긴다. 같은 블록의 밀기는 하나로 합친다
      const last = out[out.length - 1];
      if (last && last.type === "push" && last.id === it.id) { last.h += h; if (paged) last.page = true; }
      else out.push({ id: it.id, type: "push", h, gap: Math.max(0, it.top - prevBottom), page: !!paged });
    };
    const push = (it) => { const top = it.top + shift; page++; const h = start(page) - top; emitPush(it, h, true); shift += h; };
    const settle = (y) => { while (y >= start(page + 1) - EPS) page++; };  // 나눌 수 없는 것이 쪽을 넘겨 버렸을 때 - 놓인 자리의 쪽으로 맞춘다

    function para(it) {
      const L = (linesOf && linesOf(it)) || [], n = L.length; let from = 0;
      if (!n) { if (it.top + shift > start(page) + EPS) push(it); take(it.fn || 0); return; }
      for (let guard = 0; guard < 5000; guard++) {
        let k = from; while (k < n && L[k].bottom + shift <= room(L[k].fn || 0) + EPS) { take(L[k].fn || 0); k++; }
        if (k >= n) return;
        const back = (to) => { while (k > to) { k--; untake(L[k].fn || 0); } };
        if (from === 0 && k < 2) {  // 첫 줄만 남는다(외톨이 줄) - 문단째 다음 쪽으로. 이미 쪽 머리면 한 줄은 둔다
          if (it.top + shift > start(page) + EPS) { back(0); push(it); continue; }
          if (k < 1) { take(L[0].fn || 0); k = 1; }
          if (k >= n) return;
        } else {
          if (n - k < 2 && k - from >= 3) back(n - 2);  // 끝 줄만 넘어간다 - 한 줄 더 데려간다
          if (k === from) { take(L[k].fn || 0); k = from + 1; if (k >= n) return; }  // 쪽 머리인데 한 줄도 안 들어간다(줄·각주가 쪽보다 크다) - 한 줄은 둔다
        }
        const boxTop = (L[k - 1].bottom + L[k].top) / 2;
        page++; const h = start(page) - (boxTop + shift);
        if (h > EPS) { out.push({ id: it.id, type: "split", line: k, h }); shift += h; } else settle(boxTop + shift);
        from = k;
      }
    }
    function table(it) {
      const R = it.rows || []; let from = 0;
      if (!R.length) { if (it.top + shift > start(page) + EPS) push(it); take(it.fn || 0); return; }
      for (let guard = 0; guard < 5000; guard++) {
        let k = from; while (k < R.length && R[k].bottom + shift <= room(R[k].fn || 0) + EPS) { take(R[k].fn || 0); k++; }
        if (k >= R.length) return;
        while (k > from && !R[k].ok) { k--; untake(R[k].fn || 0); }  // 합친 칸이 걸친 행 · 머리글 바로 아래는 나누지 않는다
        if (k === from) {
          if (from === 0 && it.top + shift > start(page) + EPS) { push(it); continue; }
          do { take(R[k].fn || 0); k++; } while (k < R.length && !R[k].ok);
          if (k >= R.length) return;
        }
        page++; const h = start(page) - (R[k].top + shift), hh = it.headH > 0 && it.headH < H / 2 ? it.headH : 0;  // 다음 쪽 머리에 머리글 행을 되풀이할 자리
        if (h > EPS) { out.push({ id: it.id, type: "row", row: k, h, head: hh }); shift += h + hh; } else settle(R[k].top + shift);
        from = k;
      }
    }

    // 다단(PG-101) - 블록의 cols = 그 블록이 놓인 구역의 단 수. 단이 여럿인 구역에서는 블록을 나누지 않고 통째로 다음 단(마지막 단이면 다음 쪽 첫 단)으로 넘긴다.
    //   자연 위치는 "단 너비로 좁힌 한 줄기"로 잰 것이라, 다음 단으로 넘길 때의 밀기는 음수(위로 끌어올림)가 된다. place[id] = 놓인 단(0부터)
    let n = 1, col = 0, regionTop = 0, regionPage = 0, colMax = 0, colMaxPage = 0, forceCol = false;
    const place = {};
    const slotTop = () => (page === regionPage ? regionTop : start(page));
    const mark = (bottom) => {
      if (colMaxPage !== page) { colMaxPage = page; colMax = start(page); } if (bottom > colMax) colMax = bottom;
      if (n > 1 && regions[region] && bottom > -Infinity) {  // 다단 구역이 이 쪽에서 차지한 세로 범위(단 사이 구분선을 그릴 자리 - spans[쪽] = {top, bottom})
        const sp = regions[region].spans, s = sp[page] || (sp[page] = { top: slotTop(), bottom: -Infinity }); if (bottom > s.bottom) s.bottom = bottom;
      }
    };
    const shiftTo = (it, y, paged) => { const h = y - (it.top + shift); if (Math.abs(h) > EPS) { emitPush(it, h, paged); shift += h; } };
    const moveSlot = (it, toPage) => { let paged = false; if (!toPage && col < n - 1) col++; else { page++; col = 0; paged = true; } shiftTo(it, slotTop(), paged); };
    // 다단 구역의 문단을 단 경계에서 나눈다(opt.colSplit) - 꼬리 줄들은 **자리를 옮기지 않고 보이는 곳만** 다음 단(마지막 단이면 다음 쪽 첫 단)으로 옮긴다
    //   (colsplit: 그 줄부터를 감싼 조각의 left = dcol × 단 걸음, top = dy). 문단의 실제 자리는 한 줄기 그대로라 그 뒤 블록이 이월분(carry)을 위 여백으로 받는다.
    //   외톨이 줄 규칙 · 각주 자리(줄의 fn - 그 줄이 놓인 쪽의 아래에 자리를 낸다)는 1단의 줄 나눔(para)과 같다. 줄을 잴 수 없는 문단 · nosplit 은 통째로 넘긴다
    let carry = 0;
    function colPara(it) {
      const L = (linesOf && linesOf(it)) || [], m = L.length; let head = col, from = 0, base = 0;  // base = 이 문단 안에서 쌓인 보이는 자리 이동(세로)
      if (m < 2) return false;
      for (let guard = 0; guard < 5000; guard++) {
        let k = from; while (k < m && L[k].bottom + shift <= room(L[k].fn || 0) + EPS) { take(L[k].fn || 0); k++; }
        if (k >= m) break;
        const back = (to) => { while (k > to) { k--; untake(L[k].fn || 0); } };
        if (from === 0 && k < 2) {  // 첫 줄만 남는다 - 문단째 다음 단으로(이미 단 머리면 한 줄은 둔다)
          if (it.top + shift > slotTop() + EPS) { back(0); moveSlot(it); head = col; continue; }
          if (k < 1) { take(L[0].fn || 0); k = 1; }
          if (k >= m) break;
        } else {
          if (m - k < 2 && k - from >= 3) back(m - 2);  // 끝 줄만 넘어간다 - 한 줄 더 데려간다
          if (k === from) { take(L[k].fn || 0); k = from + 1; if (k >= m) break; }  // 단 머리인데 한 줄도 안 들어간다 - 한 줄은 둔다
        }
        mark(L[k - 1].bottom + shift);  // 이 단에 남긴 줄의 끝 - 구역이 바뀔 때 "가장 아래까지 내려간 단"에 들어가야 한다(빠지면 다음 구역이 이 단의 글 위에 겹친다)
        let paged = false; if (col < n - 1) col++; else { page++; col = 0; paged = true; }
        const dy = slotTop() - ((L[k - 1].bottom + L[k].top) / 2 + shift);  // 줄 사이 가운데를 단 머리에 맞춘다(1단의 줄 나눔과 같은 기준) - 글자 상자의 위 끝을 맞추면 줄 간격의 반만큼 올라가 단 머리 밖으로 삐져나온다
        shift += dy; base += dy; carry += dy;
        out.push({ id: it.id, type: "colsplit", line: k, dcol: col - head, dy: base, page: paged });
        from = k;
      }
      place[it.id] = head;
      return true;
    }

    // 다단 구역의 표를 단 경계에서 행 단위로 나눈다(opt.colSplit) - 문단의 colsplit 과 같은 방식: 그 행부터를 보이는 곳만 다음 단(마지막 단이면 다음 쪽 첫 단)으로.
    //   나눌 수 없는 행(합친 칸이 걸친 행 · 머리글 바로 아래 - ok 가 false) 앞에서는 나누지 않는다. 행이 하나뿐이거나 잴 수 없으면 통째로 넘긴다
    function colTable(it) {
      const R = it.rows || [], m = R.length; let head = col, from = 0, base = 0;
      if (m < 2) return false;
      for (let guard = 0; guard < 5000; guard++) {
        let k = from; while (k < m && R[k].bottom + shift <= room(R[k].fn || 0) + EPS) { take(R[k].fn || 0); k++; }
        if (k >= m) break;
        while (k > from && !R[k].ok) { k--; untake(R[k].fn || 0); }
        if (k === from) {
          if (from === 0 && it.top + shift > slotTop() + EPS) { moveSlot(it); head = col; continue; }  // 첫 행(묶음)도 안 들어간다 - 표째 다음 단으로
          do { take(R[k].fn || 0); k++; } while (k < m && !R[k].ok);  // 단 머리인데 안 들어간다(행이 단보다 크다) - 그 묶음은 둔다
          if (k >= m) break;
        }
        mark(R[k - 1].bottom + shift);
        let paged = false; if (col < n - 1) col++; else { page++; col = 0; paged = true; }
        const dy = slotTop() - (R[k].top + shift), hh = it.headH > 0 && it.headH < H / 2 ? it.headH : 0;  // 다음 단 머리에 머리글 행을 되풀이할 자리(1단의 행 나눔과 같은 조건)
        // 머리글 사본은 표 안에 실제로 끼우는 행이라 그 높이(hh)만큼 뒤의 것이 저절로 내려간다 - 뒤 블록이 위 여백으로 받을 이동(carry)에는 넣지 않는다
        shift += dy + hh; base += dy; carry += dy;
        out.push({ id: it.id, type: "colrow", row: k, dcol: col - head, dy: base, head: hh, page: paged });
        from = k;
      }
      place[it.id] = head;
      return true;
    }

    // 너비가 다른 단의 문단을 단 경계에서 나눈다 - 꼬리 줄은 다음 단의 너비로 **다시 줄바꿈**되므로 지금 잰 줄을 쓸 수 없다.
    //   it.seg(off, c) → 글자 위치 off 부터의 글을 단 c 의 너비로 잰 조각 {lines: [{top, bottom, fn?}](조각 위 끝 기준), offs: [줄 머리 글자 위치], h: 조각 높이}.
    //   머리 조각(off 0)은 문단 상자 그대로(위 여백·들여쓰기 포함), 꼬리 조각은 글만(화면에서는 문단 안의 블록 - 제 너비 · 들여쓰기 없음).
    //   자리 옮김은 colPara 와 같다(보이는 곳만 - colsplit 의 dcol · dy, 뒤 블록이 carry 를 받는다). 문단의 실제 높이가 달라지는 만큼은 shift 에 더한다(다시 재면 0)
    function uPara(it) {
      let head = col, s = it.seg(0, col), base = 0, st = it.top, first = true, split = false;
      if (!s || s.lines.length < 2) return false;
      let L = s.lines, m = L.length;
      for (let guard = 0; guard < 5000; guard++) {
        let k = 0; while (k < m && st + L[k].bottom + shift <= room(L[k].fn || 0) + EPS) { take(L[k].fn || 0); k++; }
        if (k >= m) break;
        const back = (to) => { while (k > to) { k--; untake(L[k].fn || 0); } };
        if (first && k < 2) {  // 첫 줄만 남는다 - 문단째 다음 단으로(그 단의 너비로 다시 잰다). 이미 단 머리면 한 줄은 둔다
          if (st + shift > slotTop() + EPS) { back(0); moveSlot(it); head = col; s = it.seg(0, col); L = s.lines; m = L.length; continue; }
          if (k < 1) { take(L[0].fn || 0); k = 1; }
          if (k >= m) break;
        } else {
          if (m - k < 2 && k >= 3) back(m - 2);
          if (k === 0) { take(L[0].fn || 0); k = 1; if (k >= m) break; }
        }
        mark(st + L[k - 1].bottom + shift);
        let paged = false; if (col < n - 1) col++; else { page++; col = 0; paged = true; }
        st += (L[k - 1].bottom + L[k].top) / 2;  // 꼬리 조각(블록)이 시작하는 자리 = 남긴 마지막 줄의 줄 상자 아래 끝
        const dy = slotTop() - (st + shift), off = s.offs[k];
        shift += dy; base += dy; carry += dy;
        out.push({ id: it.id, type: "colsplit", off, ucol: col, dcol: col - head, dy: base, page: paged });
        s = it.seg(off, col); L = s.lines; m = L.length; first = false; split = true;
        if (!m) break;
      }
      place[it.id] = head;
      shift += (split ? st + s.h + (it.padB || 0) : it.top + s.h) - it.bottom;
      return true;
    }

    // 너비가 다른 단의 표를 단 경계에서 행 단위로 나눈다(PG-101 ②) - 표는 DOM 하나라 조각마다 다른 너비로 그릴 수 없다.
    //   그래서 **표가 놓인 단이 가장 좁은 단일 때만** 나눈다(표 너비 = 그 단 너비 · 뒤에 올 단은 모두 그 이상이라 어느 조각도 제 단을 넘지 않는다 - 넓은 단에서는 왼쪽에 붙는다).
    //   가장 좁은 단이 아닌 데서 넘치면 예전처럼 표째 다음 단으로 한 번 옮기고(거기가 가장 좁은 단이고 그래도 넘치면 거기서부터 행 단위로), 아니면 통째로 둔다.
    //   it.ws = 단 너비(px) · it.rowsAt(c) → 단 c 의 너비로 잰 {rows: [{top, bottom, ok, fn}](표 위 끝 기준), h: 표 높이, headH}. 미리 따져 보고 들어가므로 되돌릴 일이 없다
    function uTable(it) {
      const ws = it.ws, minW = Math.min.apply(null, ws), narrow = (c) => ws[c] <= minW + 0.01;
      const hAt = (c) => (typeof it.hs === "function" ? it.hs(c) : it.hs[c]), hm = it.bottom - it.top, fn = it.fn || 0;
      const first = it.rowsAt(col); if (!first || first.rows.length < 2) return false;
      const whole = () => { take(fn); place[it.id] = col; shift += hAt(col) - hm; return true; };
      if (!narrow(col)) {
        if (it.top + shift > slotTop() + EPS) moveSlot(it);
        if (!narrow(col) || it.top + hAt(col) + shift <= room(fn) + EPS) return whole();
      }
      let head = col, s = it.rowsAt(head), R = s.rows, from = 0, base = 0; const m = R.length, st = it.top;
      for (let guard = 0; guard < 5000; guard++) {
        let k = from; while (k < m && st + R[k].bottom + shift <= room(R[k].fn || 0) + EPS) { take(R[k].fn || 0); k++; }
        if (k >= m) break;
        while (k > from && !R[k].ok) { k--; untake(R[k].fn || 0); }
        if (k === from) {
          if (from === 0 && st + shift > slotTop() + EPS) {  // 첫 행(묶음)도 안 들어간다 - 표째 다음 단으로. 거기가 더 넓은 단이면 줄이지 않고 통째로 둔다
            moveSlot(it); if (!narrow(col)) return whole();
            head = col; s = it.rowsAt(head); R = s.rows; continue;
          }
          do { take(R[k].fn || 0); k++; } while (k < m && !R[k].ok);
          if (k >= m) break;
        }
        mark(st + R[k - 1].bottom + shift);
        let paged = false; if (col < n - 1) col++; else { page++; col = 0; paged = true; }
        const dy = slotTop() - (st + R[k].top + shift), hh = s.headH > 0 && s.headH < H / 2 ? s.headH : 0;
        shift += dy + hh; base += dy; carry += dy;
        out.push({ id: it.id, type: "colrow", row: k, dcol: col - head, ucol: col, dy: base, head: hh, page: paged });
        from = k;
      }
      place[it.id] = head;
      shift += s.h - hm;  // 잰 너비와 놓인 단의 너비가 다를 때의 높이 차 - 놓인 단의 너비로 다시 재면 0
      return true;
    }

    const CS = !!(opt && opt.colSplit);
    /** 다음 문단과 함께(keepNext - 1단 구역) - 이 블록은 이 쪽에 들어가도 다음 블록의 첫 줄(표면 첫 행)이 이 쪽에 못 들어가면 이 블록째 다음 쪽으로(이미 쪽 머리면 그대로).
     *  다음 블록도 keepNext 면 이어서 본다(제목 둘 + 본문 첫 줄 - Word 와 같다 · 쪽보다 길어지면 멈춘다) */
    const keepWithNext = (k) => {
      let j = k, last = null;
      while (j < items.length && items[j].keepNext && items[j].kind === "p") { j++; if (j < items.length && items[j].bottom - items[k].top > H) return false; }
      last = items[j]; if (!last || (last.cols > 1) || (last.kind !== "p" && last.kind !== "table")) return false;
      const L = last.kind === "p" ? (linesOf && linesOf(last)) || [] : null, first = last.kind === "p" ? (L[0] ? L[0].bottom : last.bottom) : (last.rows && last.rows[0] ? last.rows[0].bottom : last.bottom);
      return first + shift > room(0) + EPS;
    };
    for (let ii = 0; ii < items.length; ii++) {
      const it = items[ii];
      const cn = it.cols > 1 ? it.cols : 1;
      if (Math.abs(carry) > EPS) { emitPush(it, carry, false); carry = 0; }  // 앞 문단이 단을 넘어가며 생긴 이동을 이 블록의 실제 자리로 옮긴다
      if (n === 1 && cn === 1) settle(it.top + shift);
      if (cn !== n) {  // 단 수가 바뀐다 - 지금 쪽에서 가장 아래까지 내려간 단의 끝에서 새 구역이 시작한다
        mark(-Infinity);
        if (n > 1 && regions[region]) { regions[region].endPage = page; regions[region].closed = true; }
        if (cn > 1) { region++; regions[region] = { endPage: page, closed: false, hasBreak: false, n: cn, line: !!it.colLine, step: it.step || 0, gapPx: it.gapPx || 0, spans: {} }; if (it.xs) regions[region].xs = it.xs; }  // xs = 너비가 다른 단의 단 왼쪽 x(px)
        n = cn; col = 0; regionPage = page; regionTop = colMax + Math.max(0, it.top - prevBottom);  /* 앞 구역 끝 + 블록 사이의 자연 간격 */
        shiftTo(it, regionTop);
      }
      if (force) { if (n > 1) moveSlot(it, true); else push(it); force = false; forceCol = false; }
      if (forceCol) { if (n > 1) moveSlot(it); else push(it); forceCol = false; }
      if (it.kind === "break") { force = true; if (n > 1) { place[it.id] = col; regions[region].hasBreak = true; } mark(it.bottom + shift); prevBottom = it.bottom; continue; }
      if (it.kind === "colbreak") { forceCol = true; if (n > 1) { place[it.id] = col; regions[region].hasBreak = true; } mark(it.bottom + shift); prevBottom = it.bottom; continue; }
      const fn = it.fn || 0;
      if (n > 1 && it.hs) {
        // 너비가 다른 단(columns.widths) - 블록의 높이가 놓일 단의 너비에 따라 다르다. it.hs(c) / it.hs[c] = 단 c 의 너비로 잰 높이.
        //   문단은 조각마다 제 단의 너비로 다시 재어 나눈다(uPara - it.seg 가 있을 때). 표 · 나눌 수 없는 문단은 통째로 다음 단으로.
        //   자연 위치는 지금 너비(잰 너비)로 쟀으므로 놓인 단의 높이와의 차이를 뒤 블록의 이동(shift)에 더한다 - 화면은 놓인 단의 너비로 다시 재면 차이가 0 이 된다
        const hAt = (c) => (typeof it.hs === "function" ? it.hs(c) : it.hs[c]), hm = it.bottom - it.top;
        let h = hAt(col); const over = it.top + h + shift > room(fn) + EPS;
        if (over && CS && it.kind === "p" && it.seg && uPara(it)) { /* 단 경계에서 나눴다(조각마다 제 단의 너비로) */ }
        else if (over && CS && it.kind === "table" && it.rowsAt && it.ws && uTable(it)) { /* 행 사이에서 나눴거나 통째로 놓았다(가장 좁은 단에서만 나눈다) */ }
        else { if (over && it.top + shift > slotTop() + EPS) { moveSlot(it); h = hAt(col); } take(fn); place[it.id] = col; shift += h - hm; }
      } else if (n > 1) {
        const over = it.bottom + shift > room(fn) + EPS;
        if (over && CS && it.kind === "p" && !it.nosplit && colPara(it)) { /* 단 경계에서 나눴다(각주 자리는 줄마다 잡았다) */ }
        else if (over && CS && it.kind === "table" && !it.nosplit && colTable(it)) { /* 행 사이에서 나눴다(각주 자리는 행마다) */ }
        else { if (over && it.top + shift > slotTop() + EPS) moveSlot(it); take(fn); place[it.id] = col; }
      } else if (it.kind === "p" && it.keepLines && it.bottom + shift > room(fn) + EPS && it.top + shift > start(page) + EPS && it.bottom - it.top <= H - (fn || 0)) {
        push(it); take(fn);  // 줄 나눔 금지(keepLines) - 문단째 다음 쪽으로(쪽보다 긴 문단은 보통처럼 나눈다)
      } else if (it.bottom + shift > room(fn) + EPS) {
        if (it.kind === "p") para(it);
        else if (it.kind === "table") table(it);
        else { if (it.top + shift > start(page) + EPS) push(it); take(fn); }
      } else if (it.keepNext && it.kind === "p" && it.top + shift > start(page) + EPS && keepWithNext(ii)) { push(it); take(fn); }  // 다음 문단과 함께 - 다음 블록 첫 줄이 이 쪽에 못 들어간다
      else take(fn);
      mark(it.bottom + shift);
      prevBottom = it.bottom;
    }
    if (items.length && n === 1) { const y = items[items.length - 1].bottom + shift; while (y > start(page + 1) + EPS) page++; }
    if (n > 1 && regions[region]) regions[region].endPage = page;
    return { breaks: out, pages: page + 1, notes: res, place, regions };
  }

  /** 화면에 붙인다. opts: host(#ed) · box() → NexaPage.pageBox · gap 쪽 사이 틈(px) · off() → true 면 쉰다(인쇄)
   *  saveSel() / restoreSel(sel) 빈 자리를 고칠 때 선택 지키기 · onPages(n, {mm, H, G, gap}) 쪽 수·치수가 정해질 때마다 */
  function create(opts) {
    const host = opts.host, doc = host.ownerDocument, GAP = opts.gap || 24;
    let timer = 0, composing = false, pages = 1, lastW = 0, stale = false, ranAt = 0;  // ranAt - 이번 계산(pass 0)을 시작한 시각(걸린 시간 재기 - PG-102)
    const schedule = () => { if (!timer) timer = setTimeout(() => run(0), 16); };
    host.addEventListener("compositionstart", () => { composing = true; });
    host.addEventListener("compositionend", () => { composing = false; schedule(); });
    host.addEventListener("load", schedule, true);  // 그림이 늦게 뜨면 높이가 달라진다

    const kindOf = (el) => (el.classList.contains("nt-p") ? "p" : el.tagName === "TABLE" ? "table" : el.classList.contains("pg-break") ? (el.classList.contains("page") ? "break" : el.classList.contains("column") ? "colbreak" : "obj") : "obj");
    /** 다단 - 블록마다 그 구역의 단 너비로 좁힌다(구역 = 문서의 단 설정 opts.columns(), 구역 나누기 블록 .pg-break.section[data-cols] 뒤부터는 그 설정).
     *  좁힌 한 줄기로 잰 뒤 plan 이 단·쪽에 나눠 놓는다. 단 설정이 바뀐 블록은 끼워 둔 빈 자리를 걷는다 */
    function widths(box, mm) {
      let cur = (opts.columns && opts.columns()) || null;
      for (const el of host.children) {
        if (!el.dataset.id) continue;
        // 구역 나누기 블록 자체는 항상 한 단(본문 너비) - 다단 구역을 끝내는 표시 줄이 마지막 단 너비로만 그려지지 않게, 그리고 다단 → 다단(2단 → 3단)도 앞 구역이 여기서 끝나게(단 균형이 걸린다)
        const sec = el.classList.contains("pg-break") && el.classList.contains("section");
        const c = !sec && cur && cur.count > 1 ? cur : null, gap = c ? (c.gap === undefined || c.gap === null ? 8 : +c.gap) : 0;
        const g = c ? colGeom(box.cw, c) : null, uneq = !!(g && !g.equal);
        // 너비가 다른 단 - 블록은 놓인 단(_pgWc - 지난 쪽 나눔이 정한 단 · 처음은 0)의 너비로 좁힌다. 열쇠에 그 너비를 넣어 바뀌면 끼워 둔 것을 걷는다
        const wc = uneq ? Math.min(el._pgWc || 0, g.n - 1) : 0, w = c ? (uneq ? g.ws[wc] : Math.max(15, (box.cw - (c.count - 1) * gap) / c.count)) : 0;
        const k = c ? c.count + ":" + w.toFixed(2) + (uneq ? "/" + g.ws.map((x) => x.toFixed(2)).join(",") : "") : "";
        el._pgLine = !!(c && c.line); el._pgGap = c ? gap * mm : 0;  // 단 사이 구분선(columns.line) · 단 간격(px)
        el._pgWs = uneq ? g.ws.map((x) => x * mm) : null; el._pgXs = uneq ? g.xs.map((x) => x * mm) : null; el._pgWc = wc;  // 너비가 다른 단의 단 너비 · 단 왼쪽 x(px)
        if (el.tagName === "TABLE") el.classList.toggle("pg-coltable", !!c);  // 다단 구역의 표는 칸마다 제 선(행을 다른 단으로 옮겨 그릴 때 선이 따라가게) - 나뉘든 아니든 같아야 잰 높이가 흔들리지 않는다
        if ((el._pgCols || "") !== k) { clearEl(el); el._pgCols = k; el._pgN = c ? c.count : 1; el._pgStep = c ? (w + gap) * mm : 0;
          if (c) { if (el._pgW0 === undefined) el._pgW0 = el.style.width; el.style.width = Math.max(10, (w - (+el.dataset.ind || 0)) * mm) + "px"; }  // 들여쓴 표(data-ind mm)는 그만큼 좁게 - 단 오른쪽으로 넘치지 않게. 단 너비로 덮기 전의 제 너비(표의 % · 들여쓰기 calc)는 기억해 둔다
          else { el.style.width = el._pgW0 === undefined ? "" : el._pgW0; delete el._pgW0; }  // 1단으로 돌아오면 제 너비로(전에는 비워서 들여쓴 표가 본문 오른쪽으로 넘쳤다)
        }
        el._pgInd = (+el.dataset.ind || 0) * mm;  // 들여쓰기(px) - 아래 높이 재기(it.hs)가 쓴다
        if (el.classList.contains("pg-break") && el.classList.contains("section")) cur = { count: +el.dataset.cols || 1, gap: el.dataset.gap === undefined ? undefined : +el.dataset.gap, line: el.dataset.line === "1", widths: el.dataset.widths ? el.dataset.widths.split(",").map(Number) : undefined };
      }
    }
    /** 본문(host)의 배치 너비(px · 소수까지) - offsetWidth 는 정수로 반올림돼서(170mm = 642.52px → 643) 그것으로 배율 · mm 를 내면 모든 길이가 0.07% 쯤 부풀고,
     *  밀기(px 로 그대로 적용)와 다시 잰 자리가 그만큼 어긋난다 - 2000px 넘게 끌어올리는 밀기는 1.6px 씩 어긋나 다시 돌 때마다 "바뀜"으로 잡혔다(PG-188) */
    const layoutW = () => {
      const cs = doc.defaultView.getComputedStyle(host), f = (v) => parseFloat(v) || 0; let w = parseFloat(cs.width);
      if (!(w > 0)) return host.offsetWidth;
      if (cs.boxSizing !== "border-box") w += f(cs.paddingLeft) + f(cs.paddingRight) + f(cs.borderLeftWidth) + f(cs.borderRightWidth);
      return Math.abs(w - host.offsetWidth) <= 1 ? w : host.offsetWidth;
    };
    const gapsOf = (el) => [...el.children].filter((c) => c.classList.contains("pg-gap"));
    const partsOf = (el) => [...el.children].filter((c) => c.classList.contains("pg-colpart"));
    /** 단 경계에서 나누지 않을 문단 - 바탕색·테두리가 있거나(상자가 한 단에만 그려진다) 윗주·그림이 든 문단(1차 범위 밖) */
    const noSplit = (el) => !!(el.style.backgroundColor || el.style.border || el.style.borderLeft || el.querySelector("[data-ruby], img, .pg-obj"));

    /** 지금 화면을 잰다 - 끼워 둔 빈 자리를 빼서 자연 위치로 돌려준다. applied = 지금 끼워져 있는 빈 자리 */
    function measure() {
      const hr = host.getBoundingClientRect(), z = hr.width / layoutW() || 1, y = (v) => (v - hr.top) / z;
      let A = 0; const items = [], applied = [];
      const noteH = opts.noteH && host.querySelector("[data-fn]") ? opts.noteH : null;  // 각주가 하나도 없으면 찾지 않는다
      const refsOf = (el) => (noteH ? [...el.querySelectorAll("[data-fn]")].filter((x) => !x.closest(".pg-headrep")).map((span) => ({ span, h: noteH(span) })) : []);
      for (const el of host.children) {
        const id = el.dataset.id; if (!id) continue;
        const r = el.getBoundingClientRect(), own = el._pgPush ? el._pgPush.h : 0;
        if (own) applied.push({ id, type: "push", h: own });
        if (el._pgCol) applied.push({ id, type: "col", at: el._pgCol, h: 0 });
        const it = { id, el, kind: kindOf(el), top: y(r.top) - A - own, base: A + own, z, y };
        if (el.dataset.keepNext) it.keepNext = true; if (el.dataset.keepLines) it.keepLines = true;  // 문단 쪽 나눔 규칙(decorate 가 단다)
        it.refs = refsOf(el); it.fn = it.refs.reduce((a, x) => a + x.h, 0); it.cols = el._pgN || 1; it.colLine = !!el._pgLine; it.step = el._pgStep || 0; it.gapPx = el._pgGap || 0;
        let inner = 0;
        if (it.kind === "table") {
          it.rows = []; let gapRow = null, prevRaw = null; const blocked = new Set();
          for (const tr of el.rows) {
            if (tr.classList.contains("pg-gaprow") || tr.classList.contains("pg-headrep")) { gapRow = gapRow || tr; continue; }
            const rr = tr.getBoundingClientRect(), i = it.rows.length, cr = tr._pgCR ? tr._pgCR.dy : 0;  // cr = 다른 단으로 옮겨 보이는 만큼(세로) - 자연 위치에서는 뺀다
            if (tr._pgCR && tr._pgCR.first) applied.push({ id, type: "colrow", at: i + "/" + tr._pgCR.dcol + (tr._pgCR.head ? "/h" : ""), h: cr });
            if (gapRow && prevRaw !== null) { inner += Math.max(0, y(rr.top) - cr - prevRaw); if (!gapRow._colhead) applied.push({ id, type: "row", at: i, h: gapRow._h }); }  // 단 조각의 머리글 사본(_colhead)은 colrow 에 딸린 것
            gapRow = null; prevRaw = y(rr.bottom) - cr;
            for (const c of tr.cells) for (let s = 1; s < (c.rowSpan || 1); s++) blocked.add(i + s);
            if (i > 0 && it.rows[i - 1].head) blocked.add(i);
            it.rows.push({ top: y(rr.top) - cr - it.base - inner, bottom: y(rr.bottom) - cr - it.base - inner, head: tr.classList.contains("head"), tr, fn: it.refs.reduce((a, x) => a + (tr.contains(x.span) ? x.h : 0), 0) });
          }
          it.rows.forEach((row, i) => { row.ok = !blocked.has(i); });
          let hn = 0; while (hn < it.rows.length && it.rows[hn].head) hn++;  // 맨 위에 이어진 머리글 행만 되풀이한다(Word 의 머리글 행 반복과 같다)
          it.headN = hn < it.rows.length ? hn : 0; it.headH = it.headN ? it.rows[it.headN - 1].bottom - it.rows[0].top : 0;
        } else if (it.kind === "p") {
          for (const g of gapsOf(el)) { inner += g.getBoundingClientRect().height / z; applied.push({ id, type: "split", at: g._off, h: g._h }); }
          for (const w of partsOf(el)) applied.push({ id, type: "colsplit", at: w._at, h: w._dy });  // 보이는 곳만 옮긴 조각 - 실제 높이에는 영향이 없다
          if (it.cols > 1 && noSplit(el)) it.nosplit = true;
        }
        it.bottom = y(r.bottom) - A - own - inner;
        if (el._pgWs && it.cols > 1) {  // 너비가 다른 단 - 다른 너비의 단에 놓일 때의 높이는 그 너비로 잠깐 바꿔 잰다(너비마다 한 번 - 단 균형의 되풀이 계산도 이 값을 쓴다)
          const ws = el._pgWs, wc = el._pgWc || 0, hc = {};
          it.xs = el._pgXs; it.nosplit = true;
          if (it.kind === "p" && opts.colSplit && !noSplit(el) && !el.dataset.fl) { it.seg = segOf(it); const cs = doc.defaultView.getComputedStyle(el); it.padB = (parseFloat(cs.paddingBottom) || 0) + (parseFloat(cs.borderBottomWidth) || 0); }
          if (it.kind === "table" && it.rows && it.rows.length) { it.ws = ws; it.rowsAt = rowsOf(it); }  // 표 - 그 너비로 잰 행(끼워 둔 빈 행 · 머리글 사본은 뺀다)
          // 단 조각(.pg-colpart)이 끼워져 있는 문단은 지금 잰 높이가 '나뉜 채'의 높이다(꼬리 조각이 다른 너비의 블록) - 그 값으로 넘치는지를 보면
          //   나눈 뒤에는 안 넘치는 것으로 보여 걷고, 걷으면 다시 넘쳐 나누기를 되풀이한다(2주기 진동 - PG-188 ②). 나뉘지 않은 문단을 그 너비로 잰 높이(사본)를 쓴다
          const parted = it.kind === "p" && !!it.seg && partsOf(el).length > 0;
          it.hs = (c) => {
            if (parted && ws[c] > 0) { const s0 = it.seg(0, c); if (s0 && s0.h > 0) return s0.h; }
            if (!(ws[c] > 0) || Math.abs(ws[c] - ws[wc]) < 0.01) return it.bottom - it.top;
            if (it.rowsAt) return it.rowsAt(c).h;  // 표는 사본으로 잰다 - 제자리에서 너비만 바꿔 재면 끼워 둔 머리글 사본의 높이가 섞인다
            const kk = ws[c].toFixed(2); if (hc[kk] !== undefined) return hc[kk];
            const old = el.style.width; el.style.width = Math.max(10, ws[c] - (el._pgInd || 0)) + "px"; const h = el.getBoundingClientRect().height / z; el.style.width = old;
            return (hc[kk] = h);
          };
        }
        A += own + inner; items.push(it);
      }
      return { items, applied };
    }
    /** 너비가 다른 단 - 표를 단 c 의 너비로 잰 행(plan 의 uTable · 높이 it.hs 가 쓴다). 지금 너비와 같으면 잰 것 그대로, 다르면 사본을 그 너비로 잠깐 붙여 잰다
     *  (끼워 둔 빈 행 · 머리글 사본 · 행 옮김은 사본에서 걷는다). 행의 ok(나눌 수 있는 자리) · fn(각주 높이)은 너비와 무관하므로 잰 것을 쓴다 */
    function rowsOf(it) {
      const el = it.el, ws = el._pgWs, wc = el._pgWc || 0, cache = {}, N = it.rows.length;
      const flag = (i) => ({ ok: it.rows[i].ok, fn: it.rows[i].fn || 0 });
      const own = () => ({ rows: it.rows.map((r, i) => ({ top: r.top - it.top, bottom: r.bottom - it.top, ...flag(i) })), h: it.bottom - it.top, headH: it.headH || 0 });
      return (c) => {
        if (!(ws[c] > 0) || Math.abs(ws[c] - ws[wc]) < 0.01) return cache.own || (cache.own = own());
        const kk = ws[c].toFixed(2); if (cache[kk]) return cache[kk];
        const cl = el.cloneNode(true); cl.removeAttribute("data-id"); cl.classList.remove("pg-pushed");
        for (const tr of [...cl.rows]) {
          if (tr.classList.contains("pg-gaprow") || tr.classList.contains("pg-headrep")) { tr.remove(); continue; }
          tr.classList.remove("pg-colrow", "pg-colfirst"); tr.style.position = ""; tr.style.left = ""; tr.style.top = "";
        }
        Object.assign(cl.style, { position: "absolute", left: "-99999px", top: "0", marginTop: "0", visibility: "hidden", pointerEvents: "none", width: Math.max(10, ws[c] - (el._pgInd || 0)) + "px" });
        host.appendChild(cl);
        const r0 = cl.getBoundingClientRect(), z = it.z, trs = [...cl.rows];
        const res = trs.length !== N ? own() : { rows: trs.map((tr, i) => { const rr = tr.getBoundingClientRect(); return { top: (rr.top - r0.top) / z, bottom: (rr.bottom - r0.top) / z, ...flag(i) }; }), h: r0.height / z, headH: 0 };
        if (trs.length === N && it.headN) res.headH = res.rows[it.headN - 1].bottom - res.rows[0].top;
        cl.remove();
        return (cache[kk] = res);
      };
    }
    /** 너비가 다른 단 - 문단의 글자 위치 off 부터를 단 c 의 너비로 잰 조각(plan 의 uPara 가 쓴다). 문단의 사본을 그 너비로 잠깐 붙여 잰다(끼워 둔 것은 사본에서 걷는다).
     *  off 0 = 문단 상자 그대로 · off > 0 = 꼬리 조각(앞 글을 지우고 들여쓰기 · 위아래 여백 없이 - 화면의 .pg-colpart 블록과 같은 모양) */
    function segOf(it) {
      const el = it.el, ws = el._pgWs, cache = {};
      return (off, c) => {
        const key = off + "/" + (ws[c] || 0).toFixed(2); if (cache[key]) return cache[key];
        const cl = el.cloneNode(true); cl.removeAttribute("data-id"); cl.classList.remove("pg-pushed");
        for (const g of cl.querySelectorAll(".pg-gap")) g.remove();
        for (const w of [...cl.querySelectorAll(".pg-colpart")]) w.replaceWith(...w.childNodes);
        Object.assign(cl.style, { position: "absolute", left: "-99999px", top: "0", marginTop: "0", visibility: "hidden", pointerEvents: "none", width: ws[c] + "px" });
        if (off > 0) {
          const w0 = doc.createTreeWalker(cl, 4); let n0, left = off;
          while ((n0 = w0.nextNode())) { if (left < n0.data.length) break; left -= n0.data.length; }
          if (!n0) return (cache[key] = { lines: [], offs: [], h: 0 });
          const rg = doc.createRange(); rg.setStart(cl, 0); rg.setEnd(n0, left); rg.deleteContents();
          Object.assign(cl.style, { textIndent: "0", paddingTop: "0", paddingBottom: "0", borderTop: "0", borderBottom: "0" });
        }
        host.appendChild(cl);
        const r0 = cl.getBoundingClientRect(), z = it.z, spans = [...cl.querySelectorAll("[data-fn]")], all = it.refs || [];
        const ps = { el: cl, z, y: (v) => (v - r0.top) / z, base: 0, refs: spans.map((span, i) => ({ span, h: (all[all.length - spans.length + i] || { h: 0 }).h })) };
        const lines = linesOf(ps), offs = lines.map((_, k) => off + (k ? offsetOfLine(ps, k) : 0));
        const res = { lines: lines.map((x) => ({ top: x.top, bottom: x.bottom, fn: x.fn || 0 })), offs, h: r0.height / z };
        cl.remove();
        return (cache[key] = res);
      };
    }
    /** 문단의 줄 - 글 조각의 사각형을 세로로 겹치는 것끼리 묶는다. raw = 화면 좌표(줄 머리 글자 찾기용) */
    function linesOf(it) {
      if (it.lines) return it.lines;
      const el = it.el, gaps = gapsOf(el).map((g) => { const r = g.getBoundingClientRect(); return { top: r.top, h: r.height / it.z }; });
      const w = doc.createTreeWalker(el, 4 /* SHOW_TEXT */), rg = doc.createRange(), rects = []; let n; it.nodes = []; it.offs = [];
      while ((n = w.nextNode())) {
        const part = n.parentElement && n.parentElement.closest(".pg-colpart"), dy = part && el.contains(part) ? (part._dy || 0) * it.z : 0;  // 단 조각이 세로로 옮겨 보이는 만큼(화면 px)
        it.nodes.push(n); it.offs.push(dy);
        const im = imgOf(n);  // 글자처럼 놓인 그림 - 숨긴 자리 글자 대신 그림의 사각형(큰 그림이 낀 줄은 그만큼 높다)
        if (im) rg.selectNode(im); else rg.selectNodeContents(n);
        for (const r of rg.getClientRects()) {
          if (!(r.width > 0 && r.height > 0)) continue;
          const sub = gaps.reduce((a, g) => a + (g.top < r.top ? g.h : 0), 0);
          rects.push({ top: it.y(r.top - dy) - it.base - sub, bottom: it.y(r.bottom - dy) - it.base - sub, rawTop: r.top - dy, rawBottom: r.bottom - dy });
        }
      }
      rects.sort((a, b) => a.top - b.top);
      const lines = []; let cur = null;
      for (const r of rects) {
        if (cur && r.top < cur.bottom - Math.min(r.bottom - r.top, cur.bottom - cur.top) * 0.5) {
          cur.bottom = Math.max(cur.bottom, r.bottom); cur.rawTop = Math.min(cur.rawTop, r.rawTop); cur.rawBottom = Math.max(cur.rawBottom, r.rawBottom);
        } else { cur = { ...r }; lines.push(cur); }
      }
      for (const ref of it.refs || []) {  // 각주 참조가 놓인 줄 - 번호는 그 글 조각의 끝에 붙는다
        const rs = ref.span.getClientRects(), r = rs[rs.length - 1]; if (!r || !lines.length) continue;
        const mid = (r.top + r.bottom) / 2; let best = lines[0];
        for (const ln of lines) if (Math.abs((ln.rawTop + ln.rawBottom) / 2 - mid) < Math.abs((best.rawTop + best.rawBottom) / 2 - mid)) best = ln;
        best.fn = (best.fn || 0) + ref.h;
      }
      return (it.lines = lines);
    }
    /** 텍스트 노드가 글자처럼 놓인 그림(.nt-img)의 자리 글자면 그 그림 요소(img - 없으면 .nt-img) */
    function imgOf(n) {
      const sp = n && n.parentElement && n.parentElement.closest(".nt-img"); if (!sp) return null;
      return sp.querySelector("img") || sp;
    }
    /** k 번째 줄의 첫 글자 위치(문단 안의 글자 수) - 글자의 세로 가운데가 줄 경계 아래인 첫 글자를 이분 탐색으로 */
    function offsetOfLine(it, k) {
      const L = it.lines, bound = (L[k - 1].rawBottom + L[k].rawTop) / 2, nodes = it.nodes, starts = []; let N = 0;
      for (const n of nodes) { starts.push(N); N += n.data.length; }
      const rg = doc.createRange();
      const mid = (o) => {  // 사각형이 없는 글자(줄바꿈·접힌 공백)는 앞 글자의 줄로 본다
        for (; o >= 0; o--) {
          let i = starts.length - 1; while (i > 0 && starts[i] > o) i--;
          const local = o - starts[i]; if (local >= nodes[i].data.length) continue;
          const im = imgOf(nodes[i]);  // 그림 글자 - 그림의 사각형으로(숨긴 자리 글자는 사각형이 없다)
          if (im) rg.selectNode(im); else { rg.setStart(nodes[i], local); rg.setEnd(nodes[i], local + 1); }
          for (const r of rg.getClientRects()) if (r.height > 0) return (r.top + r.bottom) / 2 - (it.offs ? it.offs[i] : 0);
        }
        return -Infinity;
      };
      let lo = 0, hi = N;
      while (lo < hi) { const m = (lo + hi) >> 1; if (mid(m) > bound) hi = m; else lo = m + 1; }
      return lo;
    }

    function clearEl(el) {
      if (el._pgPush) { el.style.marginTop = el._pgPush.mt; el._pgPush = null; el.classList.remove("pg-pushed"); }
      if (el._pgCol) { el.style.left = ""; if (el._pgPos !== undefined) el.style.position = el._pgPos; el._pgCol = 0; }
      if (el.tagName === "TABLE") {
        for (const tr of [...el.rows]) {
          if (tr.classList.contains("pg-gaprow") || tr.classList.contains("pg-headrep")) { tr.remove(); continue; }
          if (tr._pgCR) { tr._pgCR = null; tr.classList.remove("pg-colrow", "pg-colfirst"); tr.style.position = ""; tr.style.left = ""; tr.style.top = ""; }
        }
        return;
      }
      const parts = partsOf(el);
      for (const w of parts) {  // 단 조각 - 안의 것을 제자리로 꺼내고, 나눠 둔 글 조각은 다시 하나로
        const pv = w.previousSibling, first = w.firstChild; w.replaceWith(...w.childNodes);
        if (pv && first && first.dataset && first.dataset.pgSplit && pv.nodeType === 1) { pv.append(...first.childNodes); first.remove(); pv.normalize(); if (pv.dataset.fnHold !== undefined) { pv.dataset.fn = pv.dataset.fnHold; delete pv.dataset.fnHold; } if (pv.dataset.enHold !== undefined) { pv.dataset.en = pv.dataset.enHold; delete pv.dataset.enHold; } }
      }
      if (parts.length) el.normalize();
      for (const g of gapsOf(el)) {
        const pv = g.previousSibling, nx = g.nextSibling; g.remove();
        if (pv && nx && nx.dataset && nx.dataset.pgSplit) { pv.append(...nx.childNodes); nx.remove(); pv.normalize(); if (pv.dataset.fnHold !== undefined) { pv.dataset.fn = pv.dataset.fnHold; delete pv.dataset.fnHold; } if (pv.dataset.enHold !== undefined) { pv.dataset.en = pv.dataset.enHold; delete pv.dataset.enHold; } }  // 나눠 둔 글 조각을 다시 하나로
      }
    }
    /** 머리글 행의 사본(보이기만 한다 - id·편집 속성을 뺀다). _src = 만든 때의 원본 내용, _hk = 몇 번째 머리글 행인가(원본이 바뀌면 syncHeads 가 맞춘다) */
    function headCopy(tr, k) {
      const c = tr.cloneNode(true); c.classList.add("pg-headrep"); c.removeAttribute("data-id"); c.contentEditable = "false"; c._src = tr.innerHTML; c._hk = k;
      for (const x of c.querySelectorAll("[data-id], [contenteditable]")) { x.removeAttribute("data-id"); x.removeAttribute("contenteditable"); x.classList.remove("nt-host"); }
      return c;
    }
    /** 머리글 칸의 글을 고쳤는데 행 높이가 그대로면 쪽 나눔은 "바뀐 것 없음"이라 사본이 옛 글로 남는다 - 사본의 내용만 원본에 맞춘다(자리·모양은 그대로) */
    function syncHeads(items) {
      for (const it of items) {
        if (it.kind !== "table" || !it.headN) continue;
        for (const c of it.el.rows) {
          if (!c.classList.contains("pg-headrep") || c._hk === undefined) continue;
          const src = it.rows[c._hk] && it.rows[c._hk].tr; if (!src || src.innerHTML === c._src) continue;
          const n = headCopy(src, c._hk); c.replaceChildren(...n.childNodes); c._src = n._src;
        }
      }
    }
    function put(it, b) {
      const el = it.el;
      if (b.type === "push") {
        // 앞 블록과의 간격을 (자연 간격 + h)로 - 여백은 겹치므로(큰 쪽이 이긴다) 앞 블록의 아래 여백보다 작거나 음수면 그만큼 빼서 준다(다음 단으로 끌어올릴 때)
        const D = b.gap + b.h, pv = el.previousElementSibling, mb = pv ? parseFloat(doc.defaultView.getComputedStyle(pv).marginBottom) || 0 : 0;
        el._pgPush = { h: b.h, mt: el.style.marginTop }; el.style.marginTop = (D >= mb ? D : D - mb) + "px"; if (b.page) el.classList.add("pg-pushed");
        return;
      }
      if (b.type === "col") {  // 놓인 단 - 왼쪽으로 단 너비 + 간격만큼씩(배치만 옮긴다 - 문단의 들여쓰기 여백은 그대로)
        el._pgCol = b.at; el._pgPos = el.style.position; if (doc.defaultView.getComputedStyle(el).position === "static") el.style.position = "relative";
        el.style.left = (el._pgXs ? el._pgXs[b.at] || 0 : b.at * (el._pgStep || 0)) + "px"; return;  // 너비가 다른 단은 단마다의 왼쪽 x
      }
      if (b.type === "row") {
        const row = it.rows[b.row]; if (!row || !row.tr.isConnected) return;
        const tr = doc.createElement("tr"), td = doc.createElement("td"); tr.className = "pg-gaprow"; tr.contentEditable = "false"; tr._h = b.h;
        td.colSpan = [...row.tr.parentNode.rows].reduce((m, r) => Math.max(m, [...r.cells].reduce((a, c) => a + (c.colSpan || 1), 0)), 1);
        const bw = parseFloat(doc.defaultView.getComputedStyle(row.tr.cells[0] || row.tr).borderTopWidth) || 0;
        td.style.height = Math.max(0, b.h - bw) + "px"; tr.appendChild(td); row.tr.before(tr);
        if (b.head) for (let k = 0; k < it.headN; k++) {  // 머리글 행의 사본 - 보이기만 한다(고칠 수 없고 id 가 없다). 머리글을 고치면 다음에 다시 끼울 때 따라온다
          const c = headCopy(it.rows[k].tr, k);
          row.tr.before(c);
        }
        // 실제로 벌어진 만큼을 재서 맞춘다 - 테두리 겹침(border-collapse)·box-sizing 에 따라 빈 행이 차지하는 높이가 준 값과 조금 다르다
        let prev = tr.previousElementSibling; while (prev && (prev.classList.contains("pg-gaprow") || prev.classList.contains("pg-headrep"))) prev = prev.previousElementSibling;
        if (prev) { const diff = b.h + (b.head || 0) - (row.tr.getBoundingClientRect().top - prev.getBoundingClientRect().bottom) / it.z; if (Math.abs(diff) > 0.05) td.style.height = Math.max(0, parseFloat(td.style.height) + diff) + "px"; }
        return;
      }
      if (b.type === "colrow") {  // 그 행부터(다음 조각 앞까지)를 보이는 곳만 옮긴다 - 뒤에서부터 끼우므로 뒤 조각의 행은 이미 옮겨져 있다
        const hc = b.ucol === undefined ? -1 : b.ucol - b.dcol, uneq = hc >= 0 && el._pgXs && el._pgXs[hc] !== undefined && el._pgXs[b.ucol] !== undefined;  // 너비가 다른 단 - 단마다의 왼쪽 x 차이만큼
        const left = (uneq ? el._pgXs[b.ucol] - el._pgXs[hc] : b.dcol * (el._pgStep || 0)) + "px", top = b.dy + "px", heads = b.head && it.headN ? it.headN : 0;
        for (let k = b.row; k < it.rows.length; k++) {
          const tr = it.rows[k].tr; if (!tr || !tr.isConnected || tr._pgCR) break;
          tr._pgCR = { dcol: b.dcol, dy: b.dy, first: k === b.row, head: heads > 0 }; tr.classList.add("pg-colrow"); if (k === b.row && !heads) tr.classList.add("pg-colfirst");
          tr.style.position = "relative"; tr.style.left = left; tr.style.top = top;
        }
        const at = it.rows[b.row] && it.rows[b.row].tr;
        if (at && at.isConnected) for (let k = 0; k < heads; k++) {  // 머리글 행의 사본 - 조각의 머리에, 같은 만큼 옮겨 보인다(고칠 수 없고 id 가 없다 - 1단의 되풀이와 같다)
          const c = headCopy(it.rows[k].tr, k); c.classList.add("pg-colrow"); if (k === 0) c.classList.add("pg-colfirst"); c._colhead = true;
          c.style.position = "relative"; c.style.left = left; c.style.top = top; at.before(c);
        }
        return;
      }
      if (b.type === "colsplit") {  // 글자 위치 b.off 부터(다음 조각 앞까지)를 감싸 보이는 곳만 옮긴다 - 뒤에서부터 끼우므로 뒤 조각은 이미 감싸져 있다
        const w0 = doc.createTreeWalker(el, 4); let n0, left0 = b.off;
        while ((n0 = w0.nextNode())) { if (left0 < n0.data.length) break; left0 -= n0.data.length; }
        if (!n0 || (n0.parentElement && n0.parentElement.closest(".pg-colpart"))) return;
        const img0 = n0.parentElement && n0.parentElement.closest(".nt-img");  // 글자처럼 놓인 그림 - 그 span 이 통째로 한 단위(길이 1 이라 늘 앞에서 나뉜다)
        const run = img0 || (n0.parentNode === el ? n0 : n0.parentNode); let first;
        if (run.parentNode !== el) return;  // 글 조각이 문단의 직계가 아니다(예상 밖의 구조) - 나누지 않는다
        if (img0 || (left0 === 0 && !n0.previousSibling)) first = run;
        else {
          const tail0 = left0 === 0 ? n0 : n0.splitText(left0);
          if (run === n0) first = tail0;
          else {
            const s2 = run.cloneNode(false); s2.dataset.pgSplit = "1";
            if (run.dataset.fn !== undefined) { run.dataset.fnHold = run.dataset.fn; run.removeAttribute("data-fn"); } if (run.dataset.en !== undefined) { run.dataset.enHold = run.dataset.en; run.removeAttribute("data-en"); }  // 각주·미주 번호는 뒤쪽 조각에만(줄 나눔과 같다)
            while (tail0.nextSibling) s2.appendChild(tail0.nextSibling); s2.insertBefore(tail0, s2.firstChild); run.after(s2); first = s2;
          }
        }
        const part = doc.createElement("span"); part.className = "pg-colpart"; part._at = b.at; part._dy = b.dy;
        part.style.position = "relative"; part.style.left = b.dcol * (el._pgStep || 0) + "px"; part.style.top = b.dy + "px";
        if (b.ucol !== undefined && el._pgXs && el._pgWs) {  // 너비가 다른 단 - 조각을 제 단 너비의 블록으로(그 너비로 다시 줄바꿈된다 · 들여쓰기 없음), 왼쪽은 단마다의 x
          const cs = doc.defaultView.getComputedStyle(el), hc = b.ucol - b.dcol, cw = el.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0);
          part.style.display = "block"; part.style.textIndent = "0"; part.style.width = Math.max(10, cw + (el._pgWs[b.ucol] - el._pgWs[hc])) + "px";
          part.style.left = (el._pgXs[b.ucol] - el._pgXs[hc]) + "px";
        }
        el.insertBefore(part, first);
        for (let x = first; x && !(x.nodeType === 1 && x.classList.contains("pg-colpart") && x !== part);) { const nx = x.nextSibling; part.appendChild(x); x = nx; }
        return;
      }
      // split - 글자 위치 b.off 앞에 빈 줄을 끼운다. 글 조각 가운데면 조각을 둘로 나눈다(윗주는 앞 조각에만 남긴다)
      const g = doc.createElement("span"); g.className = "pg-gap"; g.contentEditable = "false"; g.style.height = b.h + "px"; g._off = b.off; g._h = b.h;
      const w = doc.createTreeWalker(el, 4); let n, left = b.off;
      while ((n = w.nextNode())) { if (left < n.data.length) break; left -= n.data.length; }
      if (!n) return;
      const img = n.parentElement && n.parentElement.closest(".nt-img");  // 글자처럼 놓인 그림 - 그림 span 을 단위로 그 앞에 끼운다(안쪽 글자 span 은 문단의 직계가 아니다)
      if (img) { if (img.parentNode) img.parentNode.insertBefore(g, img); return; }
      const span = n.parentNode === el ? n : n.parentNode;
      if (span.parentNode !== el) { if (span.parentNode) span.parentNode.insertBefore(g, span); return; }  // 예상 밖의 구조(단 조각 안 등) - 조각을 쪼개지 않고 그 앞에
      if (left === 0 && !n.previousSibling) { el.insertBefore(g, span); return; }
      const tail = left === 0 ? n : n.splitText(left);
      if (span === n) { el.insertBefore(g, tail); return; }
      const s2 = span.cloneNode(false); s2.dataset.pgSplit = "1"; s2.removeAttribute("data-ruby");
      if (span.dataset.fn !== undefined) { span.dataset.fnHold = span.dataset.fn; span.removeAttribute("data-fn"); } if (span.dataset.en !== undefined) { span.dataset.enHold = span.dataset.en; span.removeAttribute("data-en"); }  // 각주·미주 번호는 뒤쪽 조각에만
      while (tail.nextSibling) s2.appendChild(tail.nextSibling);
      s2.insertBefore(tail, s2.firstChild); span.after(s2); el.insertBefore(g, s2);
    }
    // 끼워 둔 것과 끼울 것 견주기 - **차례는 보지 않는다**: 잰 쪽은 밀기 → 놓인 단 → 행·줄 조각 차례로 읽고 끼울 쪽은 놓인 단(col)을 끝에 붙이므로,
    //   차례까지 보면 첫 단이 아닌 데서 나뉜 표·문단이 늘 "바뀜"으로 잡혀 걷고 다시 끼우기를 헛돈다(화면은 같고 계산만 세 번 더)
    const sameBreaks = (a, d) => {
      if (a.length !== d.length) return false;
      const k = (b) => `${b.type}:${b.at === undefined ? "" : b.at}`, s = (l) => l.map((b) => ({ k: k(b), h: b.h })).sort((x, y) => (x.k < y.k ? -1 : x.k > y.k ? 1 : x.h - y.h));
      const A = s(a), D = s(d);
      return A.every((x, i) => x.k === D[i].k && Math.abs(x.h - D[i].h) <= 1.5);
    };

    function run(pass) {
      timer = 0;
      if (!pass) ranAt = performance.now();
      if (composing) return;
      if (opts.off && opts.off()) return;
      const box = opts.box(); if (!box || !host.offsetWidth) return;
      if (!pass && opts.prepare) opts.prepare();
      widths(box, layoutW() / box.cw);
      // 본문 너비가 바뀌었으면(쪽 설정) 줄 나눔이 달라진다 - 예전 줄 머리에 끼워 둔 빈 줄이 줄 가운데에 남아 그 뒤의 줄을 흩뜨리므로 먼저 걷고 잰다
      if (host.offsetWidth !== lastW || stale) {
        if (lastW || stale) { const sel = opts.saveSel ? opts.saveSel() : null; for (const el of host.children) clearEl(el); if (sel && opts.restoreSel) opts.restoreSel(sel); }
        lastW = host.offsetWidth; stale = false;
      }
      const mm = layoutW() / box.cw, H = box.ch * mm, G = (box.b + box.t) * mm + GAP;
      const m = measure(), p = plan(m.items, H, G, linesOf, { sep: opts.noteSep ? opts.noteSep() : 0, colSplit: !!opts.colSplit, balance: !!opts.balance }), byId = new Map(m.items.map((it) => [it.id, it]));
      for (const b of p.breaks) {
        if (b.type === "split") b.at = b.off = offsetOfLine(byId.get(b.id), b.line);
        else if (b.type === "row") b.at = b.row;
        else if (b.type === "colsplit") { if (b.ucol === undefined) b.off = offsetOfLine(byId.get(b.id), b.line); b.at = b.off + "/" + b.dcol + (b.ucol === undefined ? "" : "/u" + b.ucol); b.h = b.dy; }  // 너비가 다른 단(ucol)은 글자 위치가 이미 정해져 있다
        else if (b.type === "colrow") { const t = byId.get(b.id); b.at = b.row + "/" + b.dcol + (b.head && t && t.headN ? "/h" : ""); b.h = b.dy; }
      }
      // 너비가 다른 단 - 놓인 단의 너비가 지금 너비와 다르면 그 너비로 바꾸고 다시 잰다(높이·줄 나눔이 그 너비 것이 된다 - plan 은 이미 그 높이로 놓았으므로 보통 한 번 더로 맞는다)
      let wchg = false;
      for (const it of m.items) {
        const el = it.el; if (!it.hs || !el._pgWs) continue;
        const c = Math.min(p.place[it.id] || 0, el._pgWs.length - 1);
        if (c !== el._pgWc) { if (Math.abs(el._pgWs[c] - el._pgWs[el._pgWc || 0]) >= 0.01) wchg = true; el._pgWc = c; }
      }
      if (wchg && (pass || 0) < 6) return run((pass || 0) + 1);
      for (const id of Object.keys(p.place)) if (p.place[id] > 0) p.breaks.push({ id, type: "col", at: p.place[id], h: 0 });
      // 블록마다 - 끼워 둔 것과 끼울 것이 다를 때만 고친다(글을 치는 동안 쓸데없이 DOM 을 건드리지 않게)
      const ids = new Set([...m.applied, ...p.breaks].map((b) => b.id)), todo = [];
      for (const id of ids) {
        const a = m.applied.filter((b) => b.id === id), d = p.breaks.filter((b) => b.id === id);
        if (!sameBreaks(a, d)) todo.push([byId.get(id), d]);
      }
      // 들여다보기(시험 · 콘솔) - 이번 계산의 pass 마다 "바뀜"으로 잡힌 블록과 끼워 둔 것(a) · 끼울 것(d). host._pgLog = [{pass, diff: [{id, kind, a, d}]}]
      if (!pass) host._pgLog = [];
      if (host._pgLog && host._pgLog.length < 12) { const f = (b) => b.type + ":" + (b.at === undefined ? "" : b.at) + ":" + Math.round(b.h * 10) / 10; host._pgLog.push({ pass: pass || 0, diff: todo.map(([it, d]) => { const pv = it.el.previousElementSibling, cs = (e) => (e ? doc.defaultView.getComputedStyle(e) : null), r1 = (v) => Math.round(v * 100) / 100, pb = d.find((b) => b.type === "push"); return { id: it.id, kind: it.kind, top: r1(it.top), bottom: r1(it.bottom), gap: pb ? r1(pb.gap) : null, mt: it.el.style.marginTop, pvTag: pv ? pv.tagName + "." + pv.className : "", pvMb: pv ? cs(pv).marginBottom : "", pvPos: pv ? cs(pv).position + "/" + cs(pv).display : "", parts: it.el.querySelectorAll ? it.el.querySelectorAll(".pg-colpart").length : 0, seg: !!it.seg, wc: it.el._pgWc, place: p.place[it.id], hm: r1(it.bottom - it.top), hs: it.hs && it.el._pgWs ? it.el._pgWs.map((_, c) => r1(typeof it.hs === "function" ? it.hs(c) : it.hs[c])) : null, pages: p.pages, a: m.applied.filter((b) => b.id === it.id).map(f), d: d.map(f) }; }) }); }
      if (todo.length) {
        const sel = opts.saveSel ? opts.saveSel() : null;
        for (const [it] of todo) clearEl(it.el);
        for (const [it, d] of todo) for (const b of [...d].reverse()) put(it, b);  // 뒤에서부터 - 앞의 글자 위치·행이 그대로다
        if (sel && opts.restoreSel) opts.restoreSel(sel);
        if ((pass || 0) < 3) return run((pass || 0) + 1);  // 끼운 뒤 다시 재서 확인한다 - 어긋난 데가 없으면 고칠 것이 없어 여기서 끝난다
      }
      syncHeads(m.items);
      // 단 사이 구분선 - 구분선을 켠 다단 구역이 쪽마다 차지한 범위에, 단 사이 간격의 가운데에(본문 좌표 px). 그리는 것은 화면 쪽(opts.onPages 의 lines)
      const lines = [];
      for (const g of p.regions || []) {
        if (!g || !g.line || !(g.step > 0)) continue;
        for (const k of Object.keys(g.spans)) { const s = g.spans[k]; if (!(s.bottom > s.top + 1)) continue; for (let j = 1; j < g.n; j++) lines.push({ x: (g.xs ? g.xs[j] : j * g.step) - g.gapPx / 2, top: s.top, bottom: s.bottom }); }
      }
      pages = p.pages;
      if (opts.onPages) opts.onPages(pages, { mm, H, G, gap: GAP, changed: todo.length, passes: (pass || 0) + 1, notes: p.notes, lines, ms: performance.now() - ranAt, blocks: m.items.length });
    }
    /** 끼워 둔 빈 자리를 모두 걷는다(인쇄 전 - 인쇄는 브라우저가 쪽을 나눈다) */
    function clear() { clearTimeout(timer); timer = 0; for (const el of host.children) clearEl(el); }
    /** 글꼴이 늦게 뜨는 등 줄 나눔이 통째로 달라졌을 때 - 걷고 처음부터 */
    function reflow() { stale = true; schedule(); }
    /** 지금 바로 걷고 처음부터 다시(인쇄 직전 - 확대를 풀어 줄 나눔이 달라졌을 수 있다) */
    function rerun() { clearTimeout(timer); stale = true; run(0); }
    return { schedule, run: () => run(0), reflow, rerun, clear, pages: () => pages, gap: GAP };
  }

  /** 종이의 빈 자리(단 사이 틈 · 옆 여백 · 문단 아래)를 눌렀을 때 커서를 놓을 조각 고르기(PG-101 - 틈을 누르면 같은 높이의 옆 단으로 가던 것).
   *  pieces = 화면에 보이는 블록 조각 [{sec, pg, top, bottom, left, right}] - 문서 순서(나뉜 문단은 머리 · 꼬리 조각마다 하나), sec = 구역 번호, pg = 쪽 번호.
   *  secs[sec] = {n, L: [단 왼쪽 x], R: [단 오른쪽 x]} - 단이 하나인 구역은 없어도 된다. 좌표는 모두 같은 기준(화면 px).
   *  고르는 법: 먼저 세로로 가장 가까운 조각(같은 거리면 뒤의 것 - 예전과 같다). 그 조각의 구역이 1단이면 그대로(multi false).
   *  다단이면 누른 x 가 속한 단을 정하고(단 안 = 그 단 · 틈 = 가까운 쪽 단(왼쪽 절반 → 왼쪽 단) · 왼쪽 여백 = 첫 단 · 오른쪽 여백 = 마지막 단)
   *  같은 구역 · 같은 쪽에서 그 단에 놓인 조각 가운데 세로로 가장 가까운 것을 고른다(그 단이 비었으면 앞 단부터, 그래도 없으면 뒤 단).
   *  돌려줌 = {k: 고른 조각 번호, multi, col: 고른 단, side: "end"(누른 점이 조각 오른쪽) | "start"(왼쪽) | "in", x, y: 커서를 찾을 점(조각 안으로 1px 들인 것)} 또는 null */
  function pickNear(pieces, x, y, secs) {
    const dist = (p) => (y < p.top ? p.top - y : y > p.bottom ? y - p.bottom : 0);
    const nearest = (ks) => { let b = -1; for (const k of ks) if (b < 0 || dist(pieces[k]) <= dist(pieces[b])) b = k; return b; };
    const all = pieces.map((_, k) => k).filter((k) => pieces[k].bottom - pieces[k].top > 0);
    const v = nearest(all); if (v < 0) return null;
    const out = (k, multi, col) => {
      const p = pieces[k];
      return { k, multi, col, side: x >= p.right ? "end" : x <= p.left ? "start" : "in", x: Math.max(p.left + 1, Math.min(p.right - 1, x)), y: Math.max(p.top + 1, Math.min(p.bottom - 1, y)) };
    };
    const g = secs && secs[pieces[v].sec];
    if (!g || !(g.n > 1)) return out(v, false, 0);
    const colAt = (px) => {
      if (px < g.L[0]) return 0;
      for (let j = 0; j < g.n; j++) {
        if (px <= g.R[j]) return px >= g.L[j] ? j : (px < (g.R[j - 1] + g.L[j]) / 2 ? j - 1 : j);  // 단 안이면 그 단 · 틈이면 가운데로 나눠 가까운 쪽
      }
      return g.n - 1;
    };
    const want = colAt(x), same = all.filter((k) => pieces[k].sec === pieces[v].sec && pieces[k].pg === pieces[v].pg);
    const order = [want]; for (let j = want - 1; j >= 0; j--) order.push(j); for (let j = want + 1; j < g.n; j++) order.push(j);
    for (const c of order) {
      const ks = same.filter((k) => colAt((pieces[k].left + pieces[k].right) / 2) === c);
      if (ks.length) return out(nearest(ks), true, c);
    }
    return out(v, true, want);
  }

  root.NexaPageFlow = { plan, create, colGeom, pickNear };
  if (typeof module !== "undefined" && module.exports) module.exports = root.NexaPageFlow;
})(typeof window !== "undefined" ? window : globalThis);
