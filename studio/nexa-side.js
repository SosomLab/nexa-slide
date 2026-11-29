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
   }) → { P, showTab(t), tab(), loadChanges(more), loadHist(), renderChanges(), redraw(), marked(), isOn(g), restoreFrom(file, label), onVersion(v) } */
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
    const P = { tab: o.first || "reqs", changes: [], recent: [], latest: 0, keep: 0, more: false, filter: "all", info: false, shown: new Set(), hidden: new Set(), open: new Set(), off: false, loaded: false };
    const LS = o.LS, K = (k) => (o.prefix || "") + k, unit = o.unit || "장", skip = o.skip || [];
    const panel = (t) => $(o.panel ? o.panel(t) : "#sp-" + t), ready = () => (o.ready ? o.ready() : true);
    const seenKey = () => "chgSeen-" + o.id(), seen = () => +LS.get(seenKey(), 0);

    // ---------------------------------------------------------------- 탭
    function showTab(t) {
      P.tab = t; LS.set(K("SideTab"), t === (o.first || "reqs") ? "" : t);
      $$(`${o.tabs || "#sideTabs"} [data-stab]`).forEach((b) => b.classList.toggle("on", b.dataset.stab === t));
      for (const k of ["props", "reqs", "hist", "chg"]) { const p = panel(k); if (p) p.classList.toggle("on", k === t); }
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
      H.innerHTML = `<div class="sec"><h3>기록 - ${esc(o.title())}</h3><div class="hint">이 화면이 저장할 때마다·밖에서 바뀌기 직전에 남긴 자동 백업입니다(최근 50개 - 장기 보관이 아닙니다). 무엇이 바뀌었는지는 변경 탭. 되돌리면 지금 상태도 기록에 남으므로 다시 돌아올 수 있습니다(Ctrl+Z 도 가능).</div></div>
        ${list.length ? list.map((h) => `<div class="hist"><span class="k ${esc(h.kind)}">${h.kind === "build" ? "빌드 전" : h.kind === "ext" ? "외부 변경 전" : "저장 전"}</span><span>${esc(String(h.at || "").replace("T", " "))}</span><span class="sp"></span><button class="chip sm" data-hf="${esc(h.file)}" data-hat="${esc(String(h.at || "").replace("T", " "))}">되돌리기</button></div>`).join("") : `<div class="hint">기록이 없습니다.</div>`}`;
    }
    /** 백업 시점으로 - 확인 → 그 시점 문서를 읽어 화면(o.restore)에 넘긴다. 화면이 실행 취소에 남기고 action restore 로 저장한다 */
    async function restoreFrom(file, label) {
      if (!confirm(`${label} 시점으로 되돌릴까요? (지금 상태는 기록에 남습니다)`)) return false;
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
      if (g.origin === "editor") out.push(isMine(g) ? "현재 화면에서 수정" : `다른 창(${a.tab || "?"})에서 수정 - 협업`);
      if (g.origin === "claude") out.push(a.label ? `세션 ${a.label}` : "AI 세션", a.request ? `요청 ${a.request}` : "", g.confidence === "inferred" ? "정황으로 추정(세션 연결·처리 중 요청)" : "서버 API 로 저장(정확)");
      if (g.origin === "build") out.push(a.note || "build_deck");
      if (g.origin === "external") out.push(g.action === "startup" ? "서버가 꺼진 사이에 바뀜(출처 모름)" : "출처를 알 수 없는 외부 변경(파일 직접 수정)");
      if (a.note && g.origin !== "build") out.push(a.note);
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
      const before = more && P.changes.length ? `&before=${P.changes[P.changes.length - 1].seq}` : "";
      const r = await o.api("GET", `/api/changes/${encodeURIComponent(o.id())}?group=1&recent=1&limit=40&gone=ok${before}`); if (!r.ok || (r.data && r.data.gone)) return;  // 그 사이 지워진 문서는 404 가 아니라 {gone:true}
      const gs = r.data.groups || [];
      P.changes = more ? P.changes.concat(gs) : gs;
      if (!more) { P.recent = r.data.recent || []; P.latest = r.data.latest || 0; P.keep = r.data.keep; }
      P.more = !!r.data.more; P.loaded = true;
      redraw();
    }
    function renderChanges() {
      const box = panel("chg"); if (!box || P.tab !== "chg" || !ready()) return;
      const cnt = (k) => P.changes.filter((g) => inFilter(g, k)).length;
      const list = P.changes.filter((g) => inFilter(g, P.filter));
      const recent = P.recent.filter((r) => r.exists).slice(0, 8);
      box.innerHTML = `<div class="sec"><div class="chg-top"><h3>변경 - ${esc(o.title())}</h3>
          <button class="chg-ibtn${P.info ? " on" : ""}" data-chg-info="1" title="설명 보기/숨기기"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9.5"/><path d="M12 11v6"/><circle cx="12" cy="7.5" r=".6" fill="currentColor"/></svg></button></div>
        ${P.info ? `<div class="hint chg-info">이 화면·다른 창·AI·외부에서 문서가 바뀔 때마다 서버가 원장(최근 ${P.keep || 1000}건)에 ${esc(o.what || unit)} 단위로 남깁니다. 항목을 누르면 그 자리로 갑니다. 확인하지 않은 변경(내 편집 포함)은 화면에 ${esc(o.how || "파란 점선")}으로 표시하고, "확인함"은 지금까지를 미표시로, "최근 3개 표시"는 최근 묶음 3개를 표시, "표시 끄기"는 모든 표시를 감춥니다. 되돌리기는 백업(최근 50개)이 남아 있을 때만.</div>` : ""}
        <div class="chg-fil">${FILTERS.map(([k, l, t]) => `<button data-chgf="${k}" class="${P.filter === k ? "on" : ""}" title="${esc(t)}">${l}${cnt(k) ? ` <b>${cnt(k)}</b>` : ""}</button>`).join("")}</div>
        ${o.bar ? o.bar() : ""}
        <div class="chg-acts"><button class="chip sm" data-chg-seen="1" title="최근 변경까지 확인한 것으로 - 모든 묶음을 미표시로">확인함</button><button class="chip sm" data-chg-recent="1" title="가장 최근 변경 묶음 3개를 표시(내 편집 포함)">최근 3개 표시</button><button class="chip sm${P.off ? " on" : ""}" data-chg-off="1" title="변경 기록을 보지 않고 작업 - 표시를 모두 감춘다">${P.off ? "표시 켜기" : "표시 끄기"}</button></div></div>
        ${recent.length ? `<div class="sec"><h3>최근 수정 대상</h3><table class="chg-tbl"><colgroup><col class="n"><col><col class="o"><col class="a"></colgroup>${recent.map((r) => { const k = [r.kind === "수정" ? "" : r.kind, ...(r.kinds || []), ...(r.extra || [])].filter(Boolean).join("·"); return `<tr data-csid="${esc(r.sid)}"><td class="n" title="${esc(r.title || r.sid)}">${esc(r.title || r.sid)}</td><td class="hint" title="${esc(k)}">${esc(k)}</td><td class="o">${orgBadge(r)}</td><td class="hint a" title="${esc(r.ts || "")}">${esc(ago(r.ts))}</td></tr>`; }).join("")}</table></div>` : ""}
        ${list.length ? list.map(groupHtml).join("") + (P.more ? `<div class="row" style="justify-content:center;margin:8px 0"><button class="chip sm" data-chg-more="1">더 보기</button></div>` : `<div class="hint" style="text-align:center;margin:8px 0">원장의 시작</div>`)
          : `<div class="hint">${P.changes.length ? "이 필터에 해당하는 변경이 없습니다." : "아직 기록된 변경이 없습니다."}</div>`}`;
    }
    function groupHtml(g) {
      const on = isOn(g), kcls = { 추가: "k-add", 삭제: "k-del" };
      const tag = g.action === "accept" ? " · AI 제안 받기" : g.action === "restore" ? " · 되돌리기" : g.action === "startup" ? " · 서버 꺼진 사이" : "";
      const fields = (g.fields || []).filter((f) => !skip.includes(f));
      return `<div class="chg-rec${on ? " on" : ""}"><div class="chg-h"><b title="${esc(g.ts || "")}${g.count > 1 ? ` ~ ${esc(g.ts_end || "")}` : ""}">${esc(dayText(g.ts))} ${esc(hhmm(g.ts))}</b>${orgBadge(g)}<span class="hint">${g.actor && g.actor.label ? esc(g.actor.label) + " · " : ""}${esc(chgSummary(g.summary))}${fields.length ? ` · 문서 ${esc(fields.join("·"))}` : ""}${g.count > 1 ? ` · 저장 ${g.count}회` : ""}${tag}${g.merge ? ` · <span class="chg-mtag">병합${g.merge.conflicts.length ? ` · 충돌 ${g.merge.conflicts.length}` : ""}</span>` : ""}</span>
        ${g.backupExists ? `<button class="chip sm" data-chg-restore="${esc(g.backup)}" data-chg-at="${esc((g.ts || "").replace("T", " ").slice(0, 16))}" title="이 변경 직전 상태로 되돌린다(지금 상태도 기록에 남는다)">직전으로</button>` : `<button class="chip sm" disabled title="백업이 50개 상한으로 지워져 되돌릴 수 없습니다">직전으로</button>`}
        ${o.groupBtns ? o.groupBtns(g) : ""}
        <button class="chip sm chg-tg" data-chg-tg="${g.seq}" title="이 묶음의 변경을 화면에 ${on ? "그만 표시" : "표시"}">${on ? "숨기기" : "표시"}</button></div>` +
        (g.items || []).map((it) => `<div class="chg-it${it.gone ? " gone" : ""}" ${it.gone ? "" : `data-csid="${esc(it.sid)}"`}>
          <span class="k ${kcls[it.kind] || ""}">${esc(it.kind)}</span> <b>${esc(it.title || it.sid)}</b>${it.moved ? ` <span class="hint">(순서 ${it.moved[0]} → ${it.moved[1]})</span>` : ""}${it.extra && it.extra.length ? ` <span class="hint">· ${esc(it.extra.join("·"))}</span>` : ""}${it.truncated ? ` <span class="hint">· ${it.truncated}개 더</span>` : ""}
          ${o.elsHtml ? o.elsHtml(g, it) : elsHtml(g, it)}</div>`).join("") + `</div>`;
    }
    /** 항목의 요소 목록 - FOLD 개보다 많으면 접어서 종류별 개수 + 앞 FOLD 개만, 펼치면 최대 MAXEL 개(P.open 에 펼친 항목) */
    function elsHtml(g, it) {
      const els = it.els || [], key = `${g.seq}|${it.sid}`, open = P.open.has(key);
      const row = (e) => `<div class="chg-el${e.gone ? " gone" : ""}" ${e.gone ? "" : `data-cel="${esc(e.id)}"`}>${e.id !== it.sid ? `<code>${esc(e.id)}</code> ` : ""}${esc((e.kinds || []).join("·"))}${e.before || e.after ? `<div class="chg-tx">${e.before ? `<s>${esc(e.before)}</s>` : ""}${e.before && e.after ? " → " : ""}${e.after ? `<span>${esc(e.after)}</span>` : ""}</div>` : ""}</div>`;
      if (els.length <= FOLD) return els.map(row).join("");
      const by = new Map(); for (const e of els) for (const k of e.kinds || ["변경"]) by.set(k, (by.get(k) || 0) + 1);
      const rest = els.length - FOLD + (it.truncated || 0);
      const bar = `<div class="chg-fold"><span class="hint">${[...by].map(([k, n]) => `${esc(k)} <b>${n}</b>`).join(" · ")}</span><button class="chip sm" data-chg-fold="${esc(key)}" title="${open ? "앞 " + FOLD + "개만 보기" : "목록 모두 보기"}">${open ? "접기" : `펼치기 · ${rest}개 더`}</button></div>`;
      const shown = open ? els.slice(0, MAXEL) : els.slice(0, FOLD);
      return bar + shown.map(row).join("") + (open && els.length > MAXEL ? `<div class="hint" style="margin-left:14px">… ${els.length - MAXEL}개 더</div>` : "")
        + (open ? `<div class="chg-fold end"><button class="chip sm" data-chg-fold="${esc(key)}">접기</button></div>` : "");
    }
    function redraw() { renderChanges(); drawMarks(); }
    async function onChgClick(e) {
      const t = e.target;
      if (o.click && o.click(e)) return;  // 화면 고유 단추 - 바로(동기로) 답한다: 기다리면 아래의 접기·표시 전환이 한 박자 늦게 그려진다
      if (t.closest("[data-chg-info]")) { P.info = !P.info; return renderChanges(); }
      const f = t.closest("[data-chgf]"); if (f) { P.filter = f.dataset.chgf; LS.set(K("ChgFilter"), P.filter === "all" ? "" : P.filter); return renderChanges(); }
      if (t.closest("[data-chg-seen]")) { LS.set(seenKey(), P.latest); P.shown.clear(); P.hidden.clear(); if (o.onSeen) o.onSeen(); return redraw(); }  // 확인함 - 지금까지의 변경을 화면에서 그만 표시한다
      if (t.closest("[data-chg-recent]")) { P.changes.slice(0, 3).forEach((g) => { P.hidden.delete(g.seq); P.shown.add(g.seq); }); return redraw(); }
      if (t.closest("[data-chg-off]")) { P.off = !P.off; LS.set(K("ChgOff"), P.off ? "1" : ""); if (o.onOff) o.onOff(P.off); return redraw(); }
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
    P.filter = LS.get(K("ChgFilter"), "") || "all"; P.off = LS.get(K("ChgOff"), "") === "1";
    const bar = $(o.tabs || "#sideTabs"); if (bar) bar.addEventListener("click", (e) => { const b = e.target.closest("[data-stab]"); if (b) showTab(b.dataset.stab); });
    const hp = panel("hist"); if (hp) hp.addEventListener("click", async (e) => { const b = e.target.closest("[data-hf]"); if (b && (await restoreFrom(b.dataset.hf, b.dataset.hat))) loadHist(); });
    const cp = panel("chg"); if (cp) cp.addEventListener("click", onChgClick);
    let lastVer = null;
    return {
      P, showTab, tab: () => P.tab, loadChanges, loadHist, renderChanges, redraw, drawMarks, marked, isOn, restoreFrom, orgBadge,
      /** 기억해 둔 탭으로 연다(문서를 읽은 뒤 한 번) + 원장 첫 읽기 */
      start() { const t = LS.get(K("SideTab"), ""); showTab(t || o.first || "reqs"); if (!P.loaded) loadChanges(); },
      /** 판(/api/version)이 올 때 - 원장이 바뀌었으면 다시 읽는다 */
      onVersion(v) { if (!v || v.changes == null) return; if (lastVer == null) { lastVer = v.changes; return; } if (v.changes !== lastVer) { lastVer = v.changes; loadChanges(); if (P.tab === "hist") loadHist(); } },
    };
  }
  root.NexaSide = { mount, esc };
})(typeof window !== "undefined" ? window : globalThis);
