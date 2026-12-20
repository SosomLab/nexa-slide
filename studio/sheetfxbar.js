/* 시트 수식 입력줄(#fxIn) 펼치기 · 접기 · 높이 조절 - Excel 과 같은 동작.
 *  - 입력줄은 여러 줄 textarea: 칸 값의 줄바꿈(\n)을 줄로 보이고 긴 줄은 입력줄 폭에서 자동 줄바꿈.
 *  - 오른쪽 끝 쉐브론(#fxTog) ▾ 펼치기 / ▴ 접기(Ctrl+Shift+U) · 접힘 = 1줄 · 펼침 = 기억한 줄 수(기본 3줄).
 *  - 펼친 상태에서 아래 가장자리(#fxSplit - 공용 크기 띠 NexaSide.resizer 의 가로 띠)를 끌면 줄 단위로 높이가 바뀐다(1줄 ~ 화면 절반) · 두 번 누르면 3줄 · 초점을 두고 ↑ ↓ 한 줄씩 · Home/End 최소/최대.
 *    띠의 aria-valuenow/min/max 는 줄 수(공용 띠의 px 를 덮는다). 쉐브론 · 띠는 Tab 으로 닿는다(입력줄 앞 차례 - 입력줄의 Tab 은 칸 확정 · 이동 그대로) - PG-199.
 *  - 접힌 1줄에서도 휠로 한 줄씩 넘겨 본다(스크롤 막대는 펼쳤을 때만).
 *  - 펼침 여부와 줄 수는 localStorage "nexa-sheet-fxbar" 에 {open, rows} 로 기억한다.
 *  순수 계산(NexaFxBar.math)은 화면 없이 시험한다 - tests/sheet_fxbar_check.js */
(function (root) {
  "use strict";
  const KEY = "nexa-sheet-fxbar", DEF_ROWS = 3, MAX_STORE = 99;
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const math = {
    KEY, DEF_ROWS,
    /** 줄 수 → 입력줄 높이(px) - lh = 줄 높이 · pad = 위아래 여백 + 테두리 */
    height(rows, lh, pad) { return Math.round(Math.max(1, rows) * lh + pad); },
    /** 최대 줄 수 - 화면 높이의 절반에 드는 줄 수(적어도 1줄) */
    maxRows(view, lh, pad) { return Math.max(1, Math.floor(((view || 0) * 0.5 - pad) / lh)); },
    /** 끈 높이 → 줄 수(가까운 줄로 맞춤 · 1 ~ max) */
    snap(h, lh, pad, max) { return clamp(Math.round((h - pad) / lh), 1, Math.max(1, max)); },
    /** 키로 한 걸음 - ArrowUp 한 줄 줄임 · ArrowDown 한 줄 늘림 · Home 1줄 · End 최대 · 그 밖의 키 = null */
    key(k, rows, max) {
      if (k === "Home") return 1;
      if (k === "End") return Math.max(1, max);
      const s = { ArrowUp: -1, ArrowDown: 1 }[k];
      return s ? clamp(rows + s, 1, Math.max(1, max)) : null;
    },
    /** 저장 값 읽기 - 문자열|null → {open, rows}. 비었거나 깨졌으면 기본(접힘 · 3줄) */
    read(s) {
      let o = null;
      try { o = s ? JSON.parse(s) : null; } catch (e) { o = null; }
      if (!o || typeof o !== "object") return { open: false, rows: DEF_ROWS };
      const r = Math.round(+o.rows);
      return { open: o.open === true, rows: r >= 1 ? Math.min(r, MAX_STORE) : DEF_ROWS };
    },
    /** 저장 값 쓰기 - {open, rows} → 문자열 */
    write(st) { const r = Math.round(+st.rows); return JSON.stringify({ open: !!st.open, rows: r >= 1 ? Math.min(r, MAX_STORE) : DEF_ROWS }); },
    /** 보일 줄 수 - 접힘 1 · 펼침 = 기억한 줄 수(화면 최대로 자름 - 기억은 그대로) */
    shown(st, max) { return st.open ? clamp(st.rows, 1, Math.max(1, max)) : 1; },
    /** 폭이 바뀌어 줄 수가 달라진 뒤 scrollTop 이 내용 범위(0 ~ scrollH - clientH)를 넘지 않게 */
    clampTop(top, scrollH, clientH) { return clamp(top, 0, Math.max(0, scrollH - clientH)); },
    /** 접힌 상태의 휠 → 새 scrollTop(한 줄씩 · 줄 경계에 맞춤 · 0 ~ 내용 끝) */
    wheel(top, dy, lh, scrollH, clientH) {
      const end = Math.max(0, scrollH - clientH), n = dy > 0 ? 1 : dy < 0 ? -1 : 0;
      return clamp(Math.round(top / lh) * lh + n * lh, 0, end);
    },
  };

  /** 화면에 연결 - o: input(#fxIn textarea) · bar(#fbar) · toggle(#fxTog) · split(#fxSplit) · onLayout(live)(높이가 바뀐 뒤 - 격자 영역 · 거울 · 틀 고정 다시 맞춤)
   *     onBox()(입력줄 상자 크기가 바뀐 뒤 - 창 · 옆 패널 · 스플리터 · 미리보기 · 확대 무엇 때문이든. 거울 폭 · 줄바꿈 자리 · 스크롤 막대 여백 다시)
   *  → { open() · toggle() · setOpen(v) · rows() · apply() } */
  function bind(o) {
    const inp = o.input, bar = o.bar, tog = o.toggle, sp = o.split;
    const ls = { get: () => { try { return root.localStorage.getItem(KEY); } catch (e) { return null; } },
      set: (v) => { try { root.localStorage.setItem(KEY, v); } catch (e) { /* 기억 못 해도 그대로 */ } } };
    const st = math.read(ls.get());
    const metric = () => {
      const cs = root.getComputedStyle(inp), px = (p) => parseFloat(cs[p]) || 0;
      return { lh: px("lineHeight") || 17, pad: px("paddingTop") + px("paddingBottom") + px("borderTopWidth") + px("borderBottomWidth") };
    };
    const maxRows = (m) => math.maxRows(root.innerHeight, m.lh, m.pad);
    let lastH = -1;
    // 줄 수 띠의 값 = 줄 수(1 ~ 화면 최대) - 공용 띠는 px 로 적으므로(초점 · 크기 바뀜마다) 그 뒤에 줄 수로 다시 적는다
    const aria = (m, n) => {
      if (!sp) return;
      m = m || metric();
      const max = maxRows(m);
      sp.setAttribute("aria-valuemin", "1"); sp.setAttribute("aria-valuemax", String(max));
      sp.setAttribute("aria-valuenow", String(n != null ? n : math.shown(st, max)));
    };
    const apply = (live) => {
      const m = metric(), n = math.shown(st, maxRows(m)), h = math.height(n, m.lh, m.pad);
      inp.style.height = h + "px";
      bar.classList.toggle("fxOpen", st.open);
      if (tog) {
        tog.textContent = st.open ? "▴" : "▾";
        tog.setAttribute("aria-expanded", st.open ? "true" : "false");
        tog.title = st.open ? "수식 입력줄 접기 (Ctrl+Shift+U)" : "수식 입력줄 펼치기 (Ctrl+Shift+U)";
        tog.setAttribute("aria-label", st.open ? "수식 입력줄 접기" : "수식 입력줄 펼치기");
      }
      if (sp) { sp.hidden = !st.open; aria(m, n); }
      if (h !== lastH) { lastH = h; if (o.onLayout) o.onLayout(!!live); }
    };
    const save = () => ls.set(math.write(st));
    const setOpen = (v) => {
      const d = root.document, onSp = !!sp && d.activeElement === sp;
      st.open = !!v; save(); apply(false);
      if (!st.open && onSp && tog && tog.focus) tog.focus();  // 띠에 초점을 둔 채 접으면(Ctrl+Shift+U) 띠가 숨는다 - 초점을 쉐브론으로(몸으로 떨어지지 않게)
      if (!st.open && d.activeElement !== inp) inp.scrollTop = 0;
    };
    const toggle = () => setOpen(!st.open);
    if (tog) {
      tog.addEventListener("mousedown", (e) => e.preventDefault());  // 누르는 동안 초점을 옮기지 않는다 - 칸 편집 중이면 편집이 이어진다(엑셀과 같다)
      tog.addEventListener("click", toggle);  // Enter · Space 도 click(단추 기본) - 초점 차례는 이름 칸 → 쉐브론 → 줄 수 띠(펼침) → 입력줄(sheet.html 의 마크업 순서 · 보이는 자리는 CSS order 로 오른쪽 끝 - PG-199)
    }
    // 단축키 Ctrl+Shift+U(엑셀과 같다) - 창 캡처에서 먼저 받는다(격자의 Ctrl+U = 밑줄보다 앞). 시트 화면 가운데(도구줄 · 입력줄 · 격자 · 탭 줄)에서만
    root.addEventListener("keydown", (e) => {
      if (e.isComposing || !(e.ctrlKey || e.metaKey) || !e.shiftKey || e.altKey) return;
      if (e.code !== "KeyU" && String(e.key).toLowerCase() !== "u") return;
      const t = e.target, d = root.document;
      if (!(t === d.body || t === d.documentElement || (t && t.closest && t.closest("#center")))) return;
      e.preventDefault(); e.stopPropagation(); toggle();
    }, true);
    // 접힌 1줄 - 휠로 한 줄씩(스크롤 막대 없이). 내용이 한 줄이면 막지 않는다
    inp.addEventListener("wheel", (e) => {
      if (st.open || !e.deltaY) return;
      const m = metric(), t = math.wheel(inp.scrollTop, e.deltaY, m.lh, inp.scrollHeight, inp.clientHeight);
      if (t === inp.scrollTop) return;
      e.preventDefault(); inp.scrollTop = t;
    }, { passive: false });
    // 아래 가장자리 끌기 = 공용 크기 띠(가로 띠 · 아래로 끌면 커진다). 높이는 줄 단위로 맞춰 입력줄에 직접 넣는다(띠의 CSS 변수는 쓰지 않는다).
    // 키(↑ ↓ Home End)는 띠보다 먼저(창 캡처를 먼저 걸어) 한 줄씩 - 띠의 8px 걸음은 줄 높이와 맞지 않는다
    if (sp && root.NexaSide && root.NexaSide.resizer) {
      root.addEventListener("keydown", (e) => {
        if (e.target !== sp || e.altKey || e.ctrlKey || e.metaKey) return;
        const m = metric(), r = math.key(e.key, math.shown(st, maxRows(m)), maxRows(m));
        if (r == null) return;
        e.preventDefault(); e.stopImmediatePropagation();
        if (r !== st.rows) { st.rows = r; save(); apply(false); }
      }, true);
      const m0 = metric();
      root.NexaSide.resizer({
        handle: sp, axis: "y", dir: 1, cssVar: "--fxBarDrag", key: "nexa-sheet-fxbar-px",  // 띠가 따로 기억하는 px(쓰지 않음) - 줄 수는 위 KEY 가 기준
        min: math.height(1, m0.lh, m0.pad), max: () => { const m = metric(); return math.height(maxRows(m), m.lh, m.pad); },
        measure: () => inp.offsetHeight,
        onResize: (w, a) => {
          const m = metric();
          if (a.by === "drag") st.rows = math.snap(w, m.lh, m.pad, maxRows(m));
          else if (a.by === "reset") st.rows = DEF_ROWS;
          if (!a.live && (a.by === "drag" || a.by === "reset")) save();
          apply(a.live);
        },
      });
      sp.addEventListener("focus", () => aria());  // 공용 띠의 초점 듣개(px 값)보다 뒤에 걸어 줄 수로 덮는다
    }
    // 입력줄 상자 크기 감시 - 호출처(toggleSide · 스플리터 · 창 크기 …)마다 넣지 않고 한 곳에서. 콜백에서는 높이를 바꾸지 않는다(되먹임 없음 - scrollTop 범위와 거울만)
    if (o.onBox && root.ResizeObserver) {
      let raf = 0;
      new root.ResizeObserver(() => {
        if (raf) return;
        raf = root.requestAnimationFrame(() => {
          raf = 0;
          const t = math.clampTop(inp.scrollTop, inp.scrollHeight, inp.clientHeight);
          if (t !== inp.scrollTop) inp.scrollTop = t;
          o.onBox();
        });
      }).observe(inp);
    }
    root.addEventListener("resize", () => apply(false));  // 화면 높이가 바뀌면 최대 줄 수도 바뀐다(기억한 줄 수는 그대로)
    apply(false);
    return { open: () => st.open, toggle, setOpen, rows: () => st.rows, apply };
  }
  root.NexaFxBar = { math, bind };
})(typeof window !== "undefined" ? window : globalThis);
