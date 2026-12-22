/* nexa-side.js - 편집기 오른쪽 패널의 공용 부분: 탭(속성 · 요청 · 기록 · 변경) 전환 · 기록(자동 백업) · 변경(서버 원장).
   세 편집기가 같은 구조·같은 기본 동작을 쓰게 하는 한 기준(화면 고유의 일은 어댑터로 받는다). 스타일은 nexa-side.css.
     - 기록: 저장 전 자동 백업(GET /api/history/<id>) - 그 시점으로 되돌리기(원장에 action restore)
     - 변경: 서버 원장(GET /api/changes/<id>?group=1&recent=1 - docs/change-ledger.md). 확인하지 않은 변경은 화면에 표시(파란 점선)하고,
             [확인함] = 지금까지를 미표시로 · [최근 3개 표시] · [표시 끄기] · 묶음마다 [표시/숨기기] · [직전으로] · 출처 필터 · 더 보기
   const SIDE = NexaSide.mount({
     api, toast, LS: {get(k, d), set(k, v)}, prefix,      화면 도구 · 기억하는 키의 앞말("page" → pageSideTab · pageChgFilter · pageChgOff. 확인한 곳은 chgSeen-<id> 로 세 화면 공통)
     tab, id(), title(), ready(),                         이 창의 탭 id(내 편집 구분) · 문서 id · 제목 · 문서를 읽었는가
     tabs: "#sideTabs", panel: (t) => "#sp-" + t, count: "#chgCnt", first: "reqs",
     unit: "블록", what: "문단·표·그림", how: "파란 점선",   글에 쓰는 말(요약 "3블록 수정" · 설명)
     skip: ["blocks"],                                    묶음 머리의 "문서 …"에서 뺄 덱 필드
     goto(sid, elId) → false 면 "지금은 없습니다"          항목을 눌렀을 때 그 자리로
     marks(map),                                          표시를 다시 그린다 - map = Map(sid → [바뀐 요소 e…]) (표시가 꺼졌으면 빈 Map)
     countOf(map) → n,                                    탭의 빨간 숫자(없으면 표시된 항목 수)
     restore(doc, file) → true,                           기록의 문서로 바꾼다(검사·실행 취소·저장은 화면이 - 저장은 action restore 로)
     onTab(t),                                            탭이 바뀐 뒤(속성 탭 그리기 등)
     bar() · groupBtns(g) · elsHtml(g, it) · click(e) → true(처리함 - 동기로 답한다) · onSeen() · onOff(off) · onHide(g)     화면 고유의 덧붙임(시트의 AI 표시 등)
     -- 아래는 고르는 것(없으면 지금 동작 그대로 - 슬라이드가 자기 글·모양을 지키려고 쓴다)
     ownTabs: true,                                       탭 단추·패널 class 와 탭 기억은 화면이(showTab 은 P.tab 만 정하고 기록·변경을 읽는다 · 탭 막대 클릭도 화면이)
     keys: {filter, off},                                 필터·표시 끄기를 기억하는 LS 키(없으면 prefix + "ChgFilter" · prefix + "ChgOff")
     heading(t) → 글,                                     기록(t = "hist")·변경("chg") 탭 머리 글(없으면 "변경 - <제목>")
     info(keep) → HTML · filters: [[k, 글, 설명]…] · say: {here, other(tab), ai, doc, seen, recent, off(off), tg(on, mine), more(n), histHint, histEmpty}     글
     infoCls · hintStyle · recentWrap · fold,             설명 단추 class · 묶음 머리·항목 보조 글의 style · 최근 표를 감쌀 div class · 요소 목록 접기 기준(0 = 접지 않는다)
     groupExtra(g) → HTML · itemHead(it) → HTML · recentRow(r, k, {orgBadge, ago}) → <tr>      묶음 머리 뒤(병합 충돌 상세 등) · 항목 제목 · 최근 수정 대상 한 행
   }) → { P, showTab(t), tab(), loadChanges(more), loadHist(), renderChanges(), redraw(), marked(), isOn(g), isMine(g), seen(), chgSummary(sum), restoreFrom(file, label), onVersion(v), reset(),
          setOff(off) 표시 끄기/켜기(변경 탭의 [표시 끄기] 와 같은 일 - 옵션 창 '변경 표시') · paused() 표시를 끄고 변경 탭도 안 보는 중(판이 바뀌어도 원장을 읽지 않는다) } */
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const ORG_LABEL = { mine: "편집", editor: "협업", claude: "AI", build: "빌드", external: "외부" };
  const FILTERS = [["all", "전체", "모든 변경 - 이 화면·다른 창·AI·빌드·외부"], ["mine", "편집", "현재 화면에서 수정"], ["editor", "협업", "다른 창에서 수정"], ["claude", "AI", "AI 에서 수정, 파일 직접 수정은 추정"], ["build", "빌드", "build_deck"], ["external", "외부", "출처를 알 수 없는 변경 - 파일 직접 수정, 서버가 꺼진 사이의 변경"]];
  function ago(ts) { const t = Date.parse(ts || ""); if (!t) return ""; const d = (Date.now() - t) / 1000; if (d < 60) return "방금"; if (d < 3600) return `${Math.floor(d / 60)}분`; if (d < 86400) return `${Math.floor(d / 3600)}시간`; return `${Math.floor(d / 86400)}일`; }
  const hhmm = (ts) => { const d = new Date(ts || 0); return isNaN(d) ? "" : d.toTimeString().slice(0, 5); };
  const dayText = (ts) => { const d = new Date(ts || 0); if (isNaN(d)) return ""; return d.toDateString() === new Date().toDateString() ? "오늘" : `${d.getMonth() + 1}/${d.getDate()}`; };
  const FOLD = 6, MAXEL = 200;

  function mount(o) {
    const doc = document, $ = (s) => doc.querySelector(s), $$ = (s) => [...doc.querySelectorAll(s)];
    const P = { tab: o.first || "reqs", changes: [], recent: [], latest: 0, keep: 0, ver: null, more: false, filter: "all", info: false, shown: new Set(), hidden: new Set(), open: new Set(), off: false, loaded: false };
    const LS = o.LS, K = (k) => (o.prefix || "") + k, unit = o.unit || "장", skip = o.skip || [];
    const KF = (o.keys && o.keys.filter) || K("ChgFilter"), KO = (o.keys && o.keys.off) || K("ChgOff");
    const FIL = o.filters || FILTERS, fold = o.fold == null ? FOLD : o.fold, HINT = `class="hint"${o.hintStyle ? ` style="${esc(o.hintStyle)}"` : ""}`;
    const say = Object.assign({
      here: "현재 화면에서 수정", other: (t) => `다른 창(${t})에서 수정 - 협업`, ai: "AI 세션", doc: "문서",
      seen: "최근 변경까지 확인한 것으로 - 모든 묶음을 미표시로", recent: "가장 최근 변경 묶음 3개를 표시(내 편집 포함)", off: () => "변경 기록을 보지 않고 작업 - 표시를 모두 감춘다",
      tg: (on) => `이 묶음의 변경을 화면에 ${on ? "그만 표시" : "표시"}`, more: (n) => `${n}개 더`,
      histHint: "이 화면이 저장할 때마다·밖에서 바뀌기 직전에 남긴 자동 백업입니다(최근 50개 - 장기 보관이 아닙니다). 무엇이 바뀌었는지는 변경 탭. 되돌리면 지금 상태도 기록에 남으므로 다시 돌아올 수 있습니다(Ctrl+Z 도 가능).",
      histEmpty: "기록이 없습니다.",
    }, o.say || {});
    const heading = (t) => (o.heading ? o.heading(t) : `${t === "hist" ? "기록" : "변경"} - ${o.title()}`);
    const panel = (t) => $(o.panel ? o.panel(t) : "#sp-" + t), ready = () => (o.ready ? o.ready() : true);
    const seenKey = () => "chgSeen-" + o.id(), seen = () => +LS.get(seenKey(), 0);

    // ---------------------------------------------------------------- 탭
    function showTab(t) {
      P.tab = t;
      if (!o.ownTabs) {  // ownTabs = 탭 UI·기억은 화면이 맡는다(슬라이드)
        LS.set(K("SideTab"), t === (o.first || "reqs") ? "" : t);
        $$(`${o.tabs || "#sideTabs"} [data-stab]`).forEach((b) => b.classList.toggle("on", b.dataset.stab === t));
        const ks = new Set(["props", "reqs", "cmts", "hist", "chg", ...$$(`${o.tabs || "#sideTabs"} [data-stab]`).map((b) => b.dataset.stab)]);  // 기본 탭 + 화면이 더한 탭(탭 단추의 data-stab)
        for (const k of ks) { const p = panel(k); if (p) p.classList.toggle("on", k === t); }
      }
      if (t === "hist") loadHist();
      if (t === "chg") { if (!P.loaded) loadChanges(); else renderChanges(); }
      if (o.onTab) o.onTab(t);
    }

    // ---------------------------------------------------------------- 기록(자동 백업)
    async function loadHist() {
      const H = panel("hist"); if (!H || !ready()) return;
      H.innerHTML = `<div class="hint">불러오는 중…</div>`;
      const r = await o.api("GET", `/api/history/${encodeURIComponent(o.id())}`);
      const list = r.ok && Array.isArray(r.data) ? r.data : [];
      H.innerHTML = `<div class="sec"><h3>${esc(heading("hist"))}</h3><div class="hint">${esc(say.histHint)}</div></div>
        ${list.length ? list.map((h) => `<div class="hist"><span class="k ${esc(h.kind)}">${h.kind === "build" ? "빌드 전" : h.kind === "ext" ? "외부 변경 전" : "저장 전"}</span><span>${esc(String(h.at || "").replace("T", " "))}</span><span class="sp"></span><button class="chip sm" data-hf="${esc(h.file)}" data-hat="${esc(String(h.at || "").replace("T", " "))}">되돌리기</button></div>`).join("") : `<div class="hint">${esc(say.histEmpty)}</div>`}`;
    }
    /** 백업 시점으로 - 확인 → 그 시점 문서를 읽어 화면(o.restore)에 넘긴다. 화면이 실행 취소에 남기고 action restore 로 저장한다 */
    async function restoreFrom(file, label) {
      const q = `${label} 시점으로 되돌릴까요? (지금 상태는 기록에 남습니다)`;
      if (!(await (root.NexaDialog ? root.NexaDialog.confirm(q, { title: "되돌리기", ok: "되돌리기" }) : Promise.resolve(confirm(q))))) return false;
      const r = await o.api("GET", `/api/history/${encodeURIComponent(o.id())}?f=${encodeURIComponent(file)}`);
      if (!r.ok || !r.data) { o.toast("기록을 읽지 못했습니다"); return false; }
      if (!(await o.restore(r.data, file))) return false;
      o.toast("되돌렸습니다 (Ctrl+Z 로 취소 가능)"); return true;
    }

    // ---------------------------------------------------------------- 변경(서버 원장)
    const isMine = (g) => g.origin === "editor" && !!g.actor && g.actor.tab === o.tab;
    const orgKey = (g) => (g.origin === "editor" ? (isMine(g) ? "mine" : "editor") : g.origin);
    function orgTitle(g) {
      const a = g.actor || {}, out = [];
      if (g.origin === "editor") out.push(isMine(g) ? say.here : say.other(a.tab || "?"));
      if (g.origin === "claude") out.push(a.label ? `세션 ${a.label}` : say.ai, a.request ? `요청 ${a.request}` : "", g.confidence === "inferred" ? "정황으로 추정(세션 연결·처리 중 요청)" : "서버 API 로 저장(정확)");
      if (g.origin === "build") out.push(a.note || "build_deck");
      if (g.origin === "external") out.push(g.action === "startup" ? "서버가 꺼진 사이에 바뀜(출처 모름)" : "출처를 알 수 없는 외부 변경(파일 직접 수정)");
      if (a.note && g.origin !== "build") out.push(a.note);
      if (g.evidence && !g.evidence.merge) out.push("근거: " + JSON.stringify(g.evidence));
      if (g.merge) out.push(`병합 저장 ${g.merge.saves}회${g.merge.conflicts.length ? ` · 같은 곳 충돌 ${g.merge.conflicts.length}건` : ""}`);
      return out.filter(Boolean).join(" · ");
    }
    const orgBadge = (g) => { const k = orgKey(g); return `<span class="org o-${esc(k)}${g.confidence === "inferred" ? " inf" : ""}" title="${esc(orgTitle(g))}">${esc(ORG_LABEL[k] || g.origin)}${g.confidence === "inferred" ? " 추정" : ""}</span>`; };
    const chgSummary = (sum) => ["수정", "추가", "삭제", "이동"].filter((k) => sum && sum[k]).map((k) => `${sum[k]}${unit} ${k}`).join(" · ");
    const inFilter = (g, f) => f === "all" || (f === "mine" ? isMine(g) : f === "editor" ? g.origin === "editor" && !isMine(g) : g.origin === f);
    /** 이 묶음을 화면에 표시하는가 - 켠 것 · (끄지 않았고) 아직 확인하지 않은 것 */
    const isOn = (g, sn = seen()) => P.shown.has(g.seq) || (!P.hidden.has(g.seq) && g.last > sn);
    /** 표시할 변경 - Map(sid → [바뀐 요소…]). 요소 없이 항목만 바뀐 것(추가·이동)도 빈 목록으로 들어간다 */
    function marked() {
      const out = new Map(); if (P.off) return out;
      const sn = seen();
      for (const g of P.changes) {
        if (!isOn(g, sn)) continue;
        for (const it of g.items || []) {
          if (it.gone) continue;
          const m = out.get(it.sid) || []; out.set(it.sid, m);
          for (const e of it.els || []) if (!e.gone) m.push(e);
        }
      }
      return out;
    }
    function drawMarks() {
      const m = marked(), c = o.count ? $(o.count) : null;
      if (c) { let n = 0; if (o.countOf) n = o.countOf(m); else n = m.size; c.hidden = !n; c.style.display = n ? "" : "none"; c.textContent = n > 99 ? "99+" : String(n); c.title = `확인하지 않은 변경 ${n}개`; }
      if (o.marks) o.marks(m);
    }
    async function loadChanges(more) {
      if (!ready()) return;
      const id = o.id(), before = more && P.changes.length ? `&before=${P.changes[P.changes.length - 1].seq}` : "";
      const r = await o.api("GET", `/api/changes/${encodeURIComponent(id)}?group=1&recent=1&limit=40&gone=ok${before}`); if (!r.ok || id !== o.id() || (r.data && r.data.gone)) return;  // 그 사이 문서를 바꿨으면(한 창에서 여러 덱) 버린다 · 지워진 문서는 404 가 아니라 {gone:true}
      const gs = r.data.groups || [];
      P.changes = more ? P.changes.concat(gs) : gs;
      if (!more) { P.recent = r.data.recent || []; P.latest = r.data.latest || 0; P.keep = r.data.keep; P.ver = r.data.ver; }  // ver = 읽은 원장의 판(/api/version 의 changes 와 같은 값)
      P.more = !!r.data.more; P.loaded = true;
      redraw();
    }
    function renderChanges() {
      const box = panel("chg"); if (!box || P.tab !== "chg" || !ready()) return;
      const cnt = (k) => P.changes.filter((g) => inFilter(g, k)).length;
      const list = P.changes.filter((g) => inFilter(g, P.filter));
      const recent = P.recent.filter((r) => r.exists).slice(0, 8);
      const rows = recent.map((r) => {
        const k = [r.kind === "수정" ? "" : r.kind, ...(r.kinds || []), ...(r.extra || [])].filter(Boolean).join("·");
        return o.recentRow ? o.recentRow(r, k, { orgBadge, ago }) : `<tr data-csid="${esc(r.sid)}"><td class="n" title="${esc(r.title || r.sid)}">${esc(r.title || r.sid)}</td><td class="hint" title="${esc(k)}">${esc(k)}</td><td class="o">${orgBadge(r)}</td><td class="hint a" title="${esc(r.ts || "")}">${esc(ago(r.ts))}</td></tr>`;
      }).join("");
      const tbl = `<table class="chg-tbl"><colgroup><col class="n"><col><col class="o"><col class="a"></colgroup>${rows}</table>`;
      box.innerHTML = `<div class="sec"><div class="chg-top"><h3>${esc(heading("chg"))}</h3>
          <button class="${esc(o.infoCls || "chg-ibtn")}${P.info ? " on" : ""}" data-chg-info="1" title="설명 보기/숨기기" aria-expanded="${P.info ? "true" : "false"}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9.5"/><path d="M12 11v6"/><circle cx="12" cy="7.5" r=".6" fill="currentColor"/></svg></button></div>
        ${P.info ? `<div class="hint chg-info">${o.info ? o.info(P.keep) : `이 화면·다른 창·AI·외부에서 문서가 바뀔 때마다 서버가 원장(최근 ${P.keep || 1000}건)에 ${esc(o.what || unit)} 단위로 남깁니다. 항목을 누르면 그 자리로 갑니다. 확인하지 않은 변경(내 편집 포함)은 화면에 ${esc(o.how || "파란 점선")}으로 표시하고, "확인함"은 지금까지를 미표시로, "최근 3개 표시"는 최근 묶음 3개를 표시, "표시 끄기"는 모든 표시를 감춥니다. 되돌리기는 백업(최근 50개)이 남아 있을 때만.`}</div>` : ""}
        <div class="chg-fil">${FIL.map(([k, l, t]) => `<button data-chgf="${k}" class="f-${k}${P.filter === k ? " on" : ""}" title="${esc(t)}">${l}${cnt(k) ? ` <b>${cnt(k)}</b>` : ""}</button>`).join("")}</div>
        ${o.bar ? o.bar() : ""}
        <div class="chg-acts"><button class="chip sm" data-chg-seen="1" title="${esc(say.seen)}">확인함</button><button class="chip sm" data-chg-recent="1" title="${esc(say.recent)}">최근 3개 표시</button><button class="chip sm${P.off ? " on" : ""}" data-chg-off="1" title="${esc(say.off(P.off))}">${P.off ? "표시 켜기" : "표시 끄기"}</button></div></div>
        ${recent.length ? `<div class="sec"><h3>최근 수정 대상</h3>${o.recentWrap ? `<div class="${esc(o.recentWrap)}">${tbl}</div>` : tbl}</div>` : ""}
        ${list.length ? list.map(groupHtml).join("") + (P.more ? `<div class="row" style="justify-content:center;margin:8px 0"><button class="chip sm" data-chg-more="1">더 보기</button></div>` : `<div class="hint" style="text-align:center;margin:8px 0">원장의 시작</div>`)
          : `<div class="hint">${P.changes.length ? "이 필터에 해당하는 변경이 없습니다." : "아직 기록된 변경이 없습니다."}</div>`}`;
    }
    function groupHtml(g) {
      const on = isOn(g), kcls = { 추가: "k-add", 삭제: "k-del" };
      const tag = g.action === "accept" ? " · AI 제안 받기" : g.action === "restore" ? " · 되돌리기" : g.action === "startup" ? " · 서버 꺼진 사이" : "";
      const fields = (g.fields || []).filter((f) => !skip.includes(f));
      return `<div class="chg-rec${on ? " on" : ""}"><div class="chg-h"><b title="${esc(g.ts || "")}${g.count > 1 ? ` ~ ${esc(g.ts_end || "")}` : ""}">${esc(dayText(g.ts))} ${esc(hhmm(g.ts))}</b>${orgBadge(g)}<span ${HINT}>${g.actor && g.actor.label ? esc(g.actor.label) + " · " : ""}${esc(chgSummary(g.summary))}${fields.length ? ` · ${esc(say.doc)} ${esc(fields.join("·"))}` : ""}${g.count > 1 ? ` · 저장 ${g.count}회${g.approx ? "(요약)" : ""}` : ""}${tag}${g.merge ? ` · <span class="chg-mtag" title="그 사이 바뀐 내용과 합쳐 저장됨(동시 편집)">병합${g.merge.conflicts.length ? ` · 충돌 ${g.merge.conflicts.length}` : ""}</span>` : ""}</span>
        ${g.backupExists ? `<button class="chip sm" data-chg-restore="${esc(g.backup)}" data-chg-at="${esc((g.ts || "").replace("T", " ").slice(0, 16))}" title="이 변경 직전 상태로 되돌린다(지금 상태도 기록에 남는다)">직전으로</button>` : `<button class="chip sm" disabled title="백업이 50개 상한으로 지워져 되돌릴 수 없습니다">직전으로</button>`}
        ${o.groupBtns ? o.groupBtns(g) : ""}
        <button class="chip sm chg-tg" data-chg-tg="${g.seq}" title="${esc(say.tg(on, isMine(g)))}">${on ? "숨기기" : "표시"}</button></div>` +
        (o.groupExtra ? o.groupExtra(g) : "") +
        (g.items || []).map((it) => `<div class="chg-it${it.gone ? " gone" : ""}" ${it.gone ? "" : `data-csid="${esc(it.sid)}"`}>
          <span class="k ${kcls[it.kind] || ""} ${esc(it.kind)}">${esc(it.kind)}</span> ${o.itemHead ? o.itemHead(it) : `<b>${esc(it.title || it.sid)}</b>`}${it.moved ? ` <span ${HINT}>(순서 ${it.moved[0]} → ${it.moved[1]})</span>` : ""}${it.extra && it.extra.length ? ` <span ${HINT}>· ${esc(it.extra.join("·"))}</span>` : ""}${it.truncated ? ` <span ${HINT}>· ${esc(say.more(it.truncated))}</span>` : ""}
          ${o.elsHtml ? o.elsHtml(g, it) : elsHtml(g, it)}</div>`).join("") + `</div>`;
    }
    /** 항목의 요소 목록 - FOLD 개보다 많으면 접어서 종류별 개수 + 앞 FOLD 개만, 펼치면 최대 MAXEL 개(P.open 에 펼친 항목) */
    function elsHtml(g, it) {
      const els = it.els || [], key = `${g.seq}|${it.sid}`, open = P.open.has(key);
      const row = (e) => `<div class="chg-el${e.gone ? " gone" : ""}" ${e.gone ? "" : `data-cel="${esc(e.id)}"`}>${e.id !== it.sid ? `<code>${esc(e.id)}</code> ` : ""}${esc((e.kinds || []).join("·"))}${e.before || e.after ? `<div class="chg-tx">${e.before ? `<s>${esc(e.before)}</s>` : ""}${e.before && e.after ? " → " : ""}${e.after ? `<span>${esc(e.after)}</span>` : ""}</div>` : ""}</div>`;
      if (!fold || els.length <= fold) return els.map(row).join("");  // fold 0 = 접지 않고 모두(슬라이드)
      const by = new Map(); for (const e of els) for (const k of e.kinds || ["변경"]) by.set(k, (by.get(k) || 0) + 1);
      const rest = els.length - fold + (it.truncated || 0);
      const bar = `<div class="chg-fold"><span class="hint">${[...by].map(([k, n]) => `${esc(k)} <b>${n}</b>`).join(" · ")}</span><button class="chip sm" data-chg-fold="${esc(key)}" title="${open ? "앞 " + fold + "개만 보기" : "목록 모두 보기"}">${open ? "접기" : `펼치기 · ${rest}개 더`}</button></div>`;
      const shown = open ? els.slice(0, MAXEL) : els.slice(0, fold);
      return bar + shown.map(row).join("") + (open && els.length > MAXEL ? `<div class="hint" style="margin-left:14px">… ${els.length - MAXEL}개 더</div>` : "")
        + (open ? `<div class="chg-fold end"><button class="chip sm" data-chg-fold="${esc(key)}">접기</button></div>` : "");
    }
    function redraw() { renderChanges(); drawMarks(); }
    /** 변경 표시 끄기/켜기 - 변경 탭의 [표시 끄기] 단추와 옵션 창 '변경 표시'가 같이 쓴다. 끈 동안 건너뛴 원장 읽기(paused)는 켤 때 한 번 */
    function setOff(off) {
      P.off = !!off; LS.set(KO, P.off ? "1" : ""); if (o.onOff) o.onOff(P.off);
      if (!P.off && !P.loaded) loadChanges();
      return redraw();
    }
    /** 표시를 끄고 변경 탭도 보지 않는 중 - 판(/api/version)이 바뀌어도 원장을 읽지 않는다(변경 탭을 열거나 표시를 켜면 그때 읽는다) */
    const paused = () => !!P.off && P.tab !== "chg";
    async function onChgClick(e) {
      const t = e.target;
      if (o.click && o.click(e)) return;  // 화면 고유 단추 - 바로(동기로) 답한다: 기다리면 아래의 접기·표시 전환이 한 박자 늦게 그려진다
      if (t.closest("[data-chg-info]")) { P.info = !P.info; return renderChanges(); }
      const f = t.closest("[data-chgf]"); if (f) { P.filter = f.dataset.chgf; LS.set(KF, P.filter === "all" ? "" : P.filter); return renderChanges(); }
      if (t.closest("[data-chg-seen]")) { LS.set(seenKey(), P.latest); P.shown.clear(); P.hidden.clear(); if (o.onSeen) o.onSeen(); return redraw(); }  // 확인함 - 지금까지의 변경을 화면에서 그만 표시한다
      if (t.closest("[data-chg-recent]")) { P.changes.slice(0, 3).forEach((g) => { P.hidden.delete(g.seq); P.shown.add(g.seq); }); return redraw(); }
      if (t.closest("[data-chg-off]")) return setOff(!P.off);
      if (t.closest("[data-chg-more]")) return loadChanges(true);
      const fd = t.closest("[data-chg-fold]");
      if (fd) {  // 요소 목록 접기·펼치기 - 접으면 그 항목 머리가 보이게
        const k = fd.dataset.chgFold;
        if (!P.open.delete(k)) P.open.add(k);
        renderChanges();
        if (!P.open.has(k)) { const n = [...panel("chg").querySelectorAll("[data-chg-fold]")].find((b) => b.dataset.chgFold === k), h = n && n.closest(".chg-it"); if (h) h.scrollIntoView({ block: "nearest" }); }
        return;
      }
      const rs = t.closest("[data-chg-restore]"); if (rs) { await restoreFrom(rs.dataset.chgRestore, rs.dataset.chgAt); return; }
      const tg = t.closest("[data-chg-tg]");
      if (tg) {
        const k = +tg.dataset.chgTg, g = P.changes.find((z) => z.seq === k); if (!g) return;
        if (isOn(g)) { P.shown.delete(k); P.hidden.add(k); if (o.onHide) o.onHide(g); } else { P.hidden.delete(k); P.shown.add(k); }
        return redraw();
      }
      const it = t.closest("[data-csid]"); if (!it) return;
      const el = t.closest("[data-cel]");
      if (o.goto && o.goto(it.dataset.csid, el ? el.dataset.cel : null) === false) o.toast("그 자리가 지금은 없습니다");
      drawMarks();
    }

    // ---------------------------------------------------------------- 시작·훅
    P.filter = LS.get(KF, "") || "all"; P.off = LS.get(KO, "") === "1";    const bar = o.ownTabs ? null : $(o.tabs || "#sideTabs"); if (bar) bar.addEventListener("click", (e) => { const b = e.target.closest("[data-stab]"); if (b) showTab(b.dataset.stab); });
    const hp = panel("hist"); if (hp) hp.addEventListener("click", async (e) => { const b = e.target.closest("[data-hf]"); if (b && (await restoreFrom(b.dataset.hf, b.dataset.hat))) loadHist(); });
    const cp = panel("chg"); if (cp) cp.addEventListener("click", onChgClick);
    let lastVer = null;
    return {
      P, showTab, tab: () => P.tab, loadChanges, loadHist, renderChanges, redraw, drawMarks, marked, isOn, isMine, seen, chgSummary, restoreFrom, orgBadge, setOff, paused,
      /** 문서가 바뀔 때(한 창에서 여러 덱) - 앞 문서의 목록·표시 상태를 비운다(필터·표시 끄기·설명 열림은 그대로). 다시 읽기는 부르는 쪽이 */
      reset() { Object.assign(P, { changes: [], recent: [], latest: 0, ver: null, more: false, loaded: false }); P.shown.clear(); P.hidden.clear(); P.open.clear(); lastVer = null; },
      /** 기억해 둔 탭으로 연다(문서를 읽은 뒤 한 번) + 원장 첫 읽기 */
      start() { const t = LS.get(K("SideTab"), ""); showTab(t || o.first || "reqs"); if (!P.loaded) loadChanges(); },
      /** 판(/api/version)이 올 때 - 원장이 바뀌었으면 다시 읽는다 */
      onVersion(v) { if (!v || v.changes == null) return; if (lastVer == null) { lastVer = v.changes; return; } if (v.changes !== lastVer) { lastVer = v.changes; if (paused()) P.loaded = false; else loadChanges(); if (P.tab === "hist") loadHist(); } },  // 변경 표시를 끈 동안은 읽지 않는다(paused - 켜거나 변경 탭을 열 때 읽는다)
    };
  }
  /** 패널 크기 조절 띠 - 세 편집기(슬라이드 · 페이지 · 시트)의 왼쪽 미리보기 · 오른쪽 패널 · 아래 패널이 같이 쓰는 한 컴포넌트.
   *  끌면 바로 반영 · 놓으면 기억 · 두 번 누르면 처음 크기(CSS 의 기본값) · 손잡이에 초점을 두고 ← →(세로 띠) / ↑ ↓(가로 띠) = 8px · Shift = 32px · Home/End = 최소/최대.
   *  옆 패널의 기준 = 240 ~ min(720, 화면 절반). 가로 패널은 서로의 폭을 같이 보고 가운데(편집 영역)가 center(기본 360px)보다 좁아지지 않게 최대를 줄인다.
   *  창이 줄어 기억한 크기가 넘치면 보이는 크기만 줄이고(기억은 그대로) 창이 다시 커지면 기억한 크기로 돌아간다.
   *  겉모습은 nexa-shell.css 의 .nx-split. 접힌 패널(display none) 안의 손잡이는 같이 숨는다.
   *  손잡이 자리(워드 기준 - [목록 | 스크롤바][손잡이][편집 영역] · 오른쪽은 거울상)도 여기서 맞춘다: 세로 띠는 패널(스크롤하지 않는 바깥 상자)의
   *  직접 자식으로 옮기고 패널에 .nx-pane + .nx-pane-r(왼쪽 레일 - 오른쪽 경계) / .nx-pane-l(오른쪽 패널 - 왼쪽 경계)을 붙인다 → nexa-shell.css 가
   *  그 경계에 놓고 손잡이 폭만큼 자리를 비운다. 스크롤은 패널 안쪽 목록이 가져야 한다(패널 자체가 스크롤하면 스크롤바가 손잡이 바깥에 그려진다 - 경고).
   *  가로 띠(아래 패널 · panel 없음)는 화면 CSS 가 놓는다.
   *  o: handle(끄는 띠) · panel(크기를 잴 패널) · cssVar(예 "--sideW") · key(기억할 localStorage 키) · oldKeys([옛 키…] - 새 키가 비었으면 읽어 옮긴다)
   *     onResize(크기, {live, by})(크기가 바뀐 뒤 - live = 끄는 중: 가벼운 것만 · false = 놓음 · 키 · 두 번 누름 · 창 크기 맞춤 / by = "drag" · "key" · "reset" · "set" · "fit"(창이 줄거나 커져 기억한 크기를 다시 맞춤))
   *     dir(-1 = 오른쪽·아래 패널: 왼쪽·위로 끌면 커진다 - 기본 · 1 = 왼쪽 레일) · axis("x" 폭 - 기본 · "y" 높이)
   *     min · max(숫자 = 그 값과 화면×ratio 중 작은 쪽 · 함수 = 그 값 그대로) · ratio(기본 0.5) · center(가운데 최소 - x 기본 360 · y 기본 0)
   *     narrow(창 폭이 이보다 좁으면 끈다 - 기본 0 = 늘 켬) · measure()(지금 크기 - 없으면 panel 의 폭/높이)
   *  → { size() 지금 크기 · limits() {lo, hi} · set(w) 기억까지 · reset() 처음 크기 · refit() 창·옆 패널이 바뀐 뒤 다시 맞춤 } */
  const SIDE_MIN = 240, SIDE_MAX = 720, CENTER_MIN = 360, STEP = 8, STEP_BIG = 32;
  const PANES = [];  // 이 화면의 크기 띠들 - 가로 띠끼리 서로의 폭을 더해 가운데 최소 너비를 지킨다
  /** 순수 계산(화면 없이 시험 - tests/pane_resize_check.js) */
  const paneMath = {
    /** 크기 범위 - min(기본 240) ~ max. max = 함수 값(fixed) 또는 min(max(기본 720), view × ratio(기본 0.5)) · center > 0 이면 view - center - others 로 더 줄인다. 최대가 최소보다 작으면 최소(가운데보다 패널 최소가 먼저) */
    limits(a) {
      const lo = a.min || SIDE_MIN, view = a.view || 0;
      let hi = a.fixed != null ? a.fixed : Math.min(a.max || SIDE_MAX, view * (a.ratio || 0.5));
      if (a.center > 0 && view > 0) hi = Math.min(hi, view - a.center - (a.others || 0));
      return { lo, hi: Math.max(lo, hi) };
    },
    clamp(w, r) { return Math.round(Math.max(r.lo, Math.min(r.hi, w))); },
    /** 키 → 새 크기(이 띠의 키가 아니면 null). dir 1 = 왼쪽 레일(→ 가 넓힘) · -1 = 오른쪽·아래 패널(← · ↑ 가 넓힘) · y = 가로 띠(↑ ↓) */
    key(k, shift, w, r, dir, y) {
      if (k === "Home") return r.lo;
      if (k === "End") return Math.round(r.hi);
      const s = (y ? { ArrowUp: -1, ArrowDown: 1 } : { ArrowLeft: -1, ArrowRight: 1 })[k];
      if (!s) return null;
      return paneMath.clamp(w + s * (shift ? STEP_BIG : STEP) * (dir === 1 ? 1 : -1), r);
    },
    /** 기억한 크기 - key 다음 oldKeys 차례로 첫 양수. get(k) → 문자열|null → {w, from} */
    /** 손잡이가 놓일 패널 경계 - "r"(왼쪽 레일 dir 1) · "l"(오른쪽 패널 dir -1) · "t"(가로 띠 - 아래 패널) */
    edge(dir, y) { return y ? "t" : dir === 1 ? "r" : "l"; },
    read(get, key, oldKeys) {
      for (const k of [key].concat(oldKeys || [])) { const v = +get(k); if (v > 0) return { w: v, from: k }; }
      return { w: 0, from: null };
    },
  };
  /** 손잡이 자리 규칙(한 곳) - 세로 띠면 패널의 직접 자식으로 옮기고 패널에 .nx-pane · .nx-pane-<경계> class. 패널이 스스로 스크롤하면 경고(스크롤은 안쪽 목록이) */
  function placeSplit(h, p, dir, y) {
    if (!h || !p || !p.classList) return null;
    const e = paneMath.edge(dir, y);
    if (e === "t") return e;
    p.classList.add("nx-pane", "nx-pane-" + e);
    if (h.parentNode !== p && p.appendChild) p.appendChild(h);
    const cs = root.getComputedStyle ? root.getComputedStyle(p) : null;
    if (cs && /auto|scroll/.test(cs.overflowY || "") && root.console) root.console.warn("NexaSide.resizer: 패널이 스스로 스크롤합니다 - 스크롤바가 손잡이 바깥에 그려집니다(스크롤은 안쪽 목록에)", p.id || p);
    return e;
  }
  function resizer(o) {
    const doc = root.document, de = doc.documentElement, y = o.axis === "y", h = o.handle;
    const ls = { get: (k) => { try { return root.localStorage.getItem(k); } catch (e) { return null; } },
      set: (k, v) => { try { if (v) root.localStorage.setItem(k, String(v)); else root.localStorage.removeItem(k); } catch (e) { /* 기억 못 해도 그대로 */ } } };
    const dir = o.dir === 1 ? 1 : -1, center = o.center != null ? o.center : (y ? 0 : CENTER_MIN);
    const view = () => (y ? root.innerHeight : root.innerWidth);
    const size = () => { if (o.measure) return o.measure(); if (!o.panel) return 0; const r = o.panel.getBoundingClientRect(); return y ? r.height : r.width; };
    const me = { y, size };
    const place = () => placeSplit(h, o.panel, dir, y);
    const others = () => PANES.reduce((s, p) => s + (p !== me && !p.y ? p.size() || 0 : 0), 0);  // 다른 가로 패널들의 지금 폭(접혀 숨으면 0)
    const limits = () => paneMath.limits({ min: o.min, max: o.max, ratio: o.ratio, view: view(), center, others: y ? 0 : others(), fixed: typeof o.max === "function" ? o.max() : null });
    const clamp = (w) => paneMath.clamp(w, limits());
    const off = () => !!(o.narrow && root.innerWidth < o.narrow);
    const at = (e) => (y ? e.clientY : e.clientX);
    const got = paneMath.read(ls.get, o.key, o.oldKeys);
    let saved = got.w, shown = 0;  // saved = 기억한 크기(0 = 처음 크기) · shown = 지금 CSS 변수에 넣은 값(창이 좁으면 saved 보다 작다)
    if (got.from && got.from !== o.key) ls.set(o.key, saved);
    const aria = () => { if (!h) return; const r = limits(); h.setAttribute("aria-valuemin", Math.round(r.lo)); h.setAttribute("aria-valuemax", Math.round(r.hi)); h.setAttribute("aria-valuenow", Math.round(shown || size())); };
    const put = (w) => { shown = w || 0; if (w) de.style.setProperty(o.cssVar, w + "px"); else de.style.removeProperty(o.cssVar); };
    const set = (w, live, by) => { put(w); aria(); if (o.onResize) o.onResize(w || Math.round(size()), { live: !!live, by }); };
    const keep = (w) => { saved = w || 0; ls.set(o.key, saved); };
    if (saved) put(clamp(saved));
    PANES.push(me);
    const refit = () => {
      if (h) { const x = off(); h.classList.toggle("nx-split-off", x); h.tabIndex = x ? -1 : 0; }
      if (!saved) return;
      const w = clamp(saved); if (w !== shown) set(w, false, "fit");
    };
    root.addEventListener("resize", refit);
    const api = { size: () => shown || Math.round(size()), limits, set: (w) => { const v = w ? clamp(w) : 0; keep(v); set(v, false, "set"); }, reset: () => { keep(0); set(0, false, "reset"); }, refit };
    if (!h) return api;
    h.classList.add("nx-split", y ? "nx-split-y" : "nx-split-x");
    place();
    h.setAttribute("role", "separator"); h.setAttribute("aria-orientation", y ? "horizontal" : "vertical");
    h.tabIndex = 0; aria();
    let ptrAt = -1e9;
    const down = (e) => {
      if (e.type === "pointerdown") ptrAt = e.timeStamp; else if (e.timeStamp - ptrAt < 800) return;  // 같은 누르기의 mousedown - pointerdown 에서 이미 처리했다
      if (e.button !== 0 || off()) return;
      e.preventDefault();
      if (e.type === "pointerdown" && h.setPointerCapture) { try { h.setPointerCapture(e.pointerId); } catch (x) { /* 캡처 못 해도 창 듣개로 따라간다 */ } }
      const p0 = at(e), start = size(); let last = 0;
      doc.body.classList.add("splitting");
      const mv = (ev) => { const w = clamp(start + dir * (at(ev) - p0)); if (w === last) return; last = w; set(w, true, "drag"); };
      const up = () => {
        for (const t of ["pointermove", "mousemove"]) root.removeEventListener(t, mv);
        for (const t of ["pointerup", "mouseup", "pointercancel"]) root.removeEventListener(t, up);
        doc.body.classList.remove("splitting");
        if (last) { keep(last); set(last, false, "drag"); }  // 놓을 때 한 번 더(live false) - 화면이 무거운 다시 맞춤을 여기서
      };
      for (const t of ["pointermove", "mousemove"]) root.addEventListener(t, mv);
      for (const t of ["pointerup", "mouseup", "pointercancel"]) root.addEventListener(t, up);
    };
    h.addEventListener("pointerdown", down); h.addEventListener("mousedown", down);
    h.addEventListener("dblclick", () => { if (!off()) api.reset(); });
    h.addEventListener("focus", aria);
    // Tab 으로 초점을 받은 손잡이는 다른 곳을 누르면 놓는다 - 슬라이드 개체 누름은 preventDefault 라 초점이 안 옮아 ← 가 패널로 오던 것(PG-190 ⑥b)
    const let_go = (e) => { if (doc.activeElement === h && e.target !== h) h.blur(); };
    root.addEventListener("pointerdown", let_go, true); root.addEventListener("mousedown", let_go, true);
    // 키는 window 캡처에서 - 문서 캡처에 걸린 개체 키(nexa-objects 의 화살표 = 고른 개체 옮기기)보다 먼저 받고 막는다
    root.addEventListener("keydown", (e) => {
      if (e.target !== h || off() || e.altKey || e.ctrlKey || e.metaKey) return;
      if (h.getClientRects && !h.getClientRects().length) { if (h.blur) h.blur(); return; }  // 패널을 접어 손잡이가 숨었다 - 숨은 패널은 0 으로 재여 최소 폭으로 줄던 것(PG-190 ⑩b) · 키는 화면에 넘긴다
      const cur = shown || Math.round(size()), w = paneMath.key(e.key, e.shiftKey, cur, limits(), dir, y);
      if (w == null) return;
      e.preventDefault(); e.stopPropagation();
      if (w !== cur) { keep(w); set(w, false, "key"); }
    }, true);
    return api;
  }
  root.NexaSide = { mount, esc, resizer, paneMath, placeSplit };
})(typeof window !== "undefined" ? window : globalThis);
