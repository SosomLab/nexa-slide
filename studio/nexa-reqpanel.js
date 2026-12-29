// nexa-reqpanel.js - AI 요청 패널의 배선(공용 컴포넌트) - 공용 요청 모듈(nexa-requests.js)과 세션 표시(wsession.js)를 화면의 패널에 붙인다.
//   세 편집기(슬라이드 studio.js · 시트 · 페이지)가 같이 쓴다. 슬라이드에만 있는 것은 메모 팝오버(att.boxes.memo)와 세션 칩을 스스로 배선하는 것(chip: false).
//   패널의 DOM 은 화면이 둔다(같은 id): #sessChip · #reqText · #reqSend · #reqAtt · #reqHint · #reqFilter · #reqList · #attFile, 묶는 틀 = opts.compose(기본 "#side .compose")
//     세 화면 같은 뼈대 · 모양 = nexa-requests.css 의 "요청 탭"(h3.req-head → .compose[.tgt · #reqText · #reqAtt · .row.req-acts([＋ 첨부] #reqHold #reqSend) · #reqHint] → #reqFilter → #reqList)
//   요청 방식(세 편집기 같은 기준 - 사용자 결정 2026-12-04): **기본 = 모아 두기**(초안 - 보내기 전에 여러 개를 적어 두고 한꺼번에) · 바로 보내기는 한 번 더 고르는 길.
//     Enter = 모아 두기 · Ctrl+Enter = 바로 보내기 · Shift+Enter = 줄바꿈. 단추 #reqHold(모아 두기 - 주 단추) · #reqSend(바로 보내기)
//     모아 둔 요청이 있으면 입력 칸 아래 막대 #reqDrafts 에 "모아 둔 요청 N개" + #reqDraftSend(N개 보내기) · #reqDraftDrop(지우기). 이 단추·막대는 여기서 만든다(화면 html 에는 #reqSend 만)
//   NexaReqPanel.mount(o) → { SESS, RQ, render, send, onVersion(v), load }
//     o.api · toast · openMenu · esc · base · deckId()          화면의 공용 도구
//     o.state           요청 목록·세션 상태를 둘 객체(state.reqs · state.session 을 쓴다)
//     o.target          nexa-requests 의 대상 어댑터 {key, current, label, num, scope, goto, extra?}
//     o.buildBody()     보낼 요청의 대상 칸 {slide, element?, elements?, range?…}(action·status·text 는 여기서 붙인다)
//     o.beforeSend()    보내기 전(편집 끝내기 · 저장) - async
//     o.ready()         그릴 수 있는가(문서를 읽었는가) - 없으면 늘 그린다
//     o.filter          {html(recent) → 필터 줄 왼쪽 HTML, test(q) → 보일 요청인가, click(button) → 처리했으면 true} - 없으면 "최근 요청 n건"
//     o.emptyText()     목록이 비었을 때의 글(HTML)
//     o.olderNote       이전 요청이 있을 때 목록 위에 보일 안내(HTML) - 없으면 안 보인다
//     o.typed           {get(), set(v)} 입력 중인 글의 임시 저장 - 없으면 끈다
//     o.preClick(e)     목록을 눌렀을 때 공용 처리보다 먼저 볼 것 - 처리했으면 true(바로 돌려준다 - async 아님)
//     o.onRender(info)  그린 뒤({recent, older, list, open}) · o.onChange() 요청 목록이 바뀔 때(render 뒤) · o.onDeckChanged() 문서를 곧 다시 읽게
(function (root) {
  "use strict";
  function mount(o) {
    const $ = (s) => document.querySelector(s), st = o.state, compose = o.compose || "#side .compose";
    if (!root.NexaRequests) return null;
    if (!Array.isArray(st.reqs)) st.reqs = [];
    const ready = () => (o.ready ? o.ready() : true);
    let RQ = null;
    const SESS = root.NexaSession ? root.NexaSession.create({ api: o.api, toast: o.toast, openMenu: o.openMenu, esc: o.esc, base: o.base, deckId: o.deckId,
      onChange: (s, changed, who) => { st.session = s; if (!changed || !ready()) return; if (who) render(); else refreshSession(); } }) : null;
    /** 세션이 실행 중 ↔ 대기로 바뀌거나 처리 중 건수가 달라짐 - 안내 줄과 카드의 단계 줄만(목록을 통째로 그리지 않는다 - 후속 입력칸에 치던 글이 남게) */
    function refreshSession() { if (!RQ) return; $("#reqHint").innerHTML = RQ.sessionHint(); RQ.refreshStages(); }
    function render() {
      if (!RQ || !ready()) return;
      RQ.beforeRender();
      const recent = st.reqs.filter(RQ.recent), older = st.reqs.length - recent.length, list = o.filter ? recent.filter(o.filter.test) : recent;
      $("#reqFilter").innerHTML = (o.filter ? o.filter.html(recent) : `<span class="hint">최근 요청 ${recent.length}건</span>`)
        + `<span style="flex:1"></span><button class="chip sm" id="reqMore" title="이전 요청까지 모두 찾아보기(편집 화면 위에 뜹니다)">더보기${older ? ` · 이전 ${older}` : ""}</button>`;
      $("#reqList").innerHTML = (older && o.olderNote ? o.olderNote : "") + (list.length ? RQ.threadsHtml(list) : `<div class="hint" style="padding:18px;text-align:center">${o.emptyText ? o.emptyText() : "최근 요청이 없습니다"}</div>`);
      $("#reqHint").innerHTML = RQ.sessionHint();
      renderDrafts();
      if (o.onRender) o.onRender({ recent, older, list, open: st.reqs.filter((q) => q.status === "open" || q.status === "working").length });
      RQ.afterRender();
    }
    RQ = root.NexaRequests.create({ api: o.api, toast: o.toast, esc: o.esc, base: o.base, deckId: o.deckId, session: SESS, beforeSend: o.beforeSend, getReqs: () => st.reqs, setReqs: (l) => { st.reqs = l; },
      onChange: () => { if (!ready()) return; render(); if (o.onChange) o.onChange(); }, target: o.target, att: { ...(o.att || {}), boxes: { tab: "#reqAtt", fu: "#fuAtt", ...((o.att || {}).boxes || {}) } }, onDeckChanged: o.onDeckChanged });  // o.att = 화면 고유 첨부 칸(슬라이드 메모 팝오버 memo) · onRender
    const drafts = () => st.reqs.filter((q) => q.status === "draft");
    /** 입력 칸의 글을 요청으로 - now = 바로 보내기(대기로 올리고 세션에 전달) · 아니면 모아 두기(초안 - 막대의 [N개 보내기]로 한꺼번에) */
    async function put(now) {
      const ta = $("#reqText"), text = ta.value.trim();
      if (!text && !RQ.att.slot("tab").length) { ta.focus(); return; }
      if (o.beforeSend) await o.beforeSend();
      const r = await RQ.add({ action: "add", status: now ? "open" : "draft", ...(o.buildBody ? o.buildBody() : {}), text: text || "(첨부 참고)" }, "tab");
      if (!r) return;
      ta.value = ""; if (o.typed) o.typed.set(""); ta.focus();  // 받아들여졌으면 바로 비운다 - 전달 신호(파일 쓰기)를 기다리지 않는다
      if (now && SESS) await SESS.flush(true);
      if (now) o.toast(RQ.connected() ? "요청을 세션에 보냈습니다" : "요청을 남겼습니다 - 세션이 연결되면 전달됩니다");
      else o.toast(`모아 두었습니다(${drafts().length}개) - [요청 ${drafts().length}개 보내기]로 한꺼번에 보냅니다`, 3500);
    }
    const send = () => put(true), hold = () => put(false);
    /** 모아 둔 요청을 한꺼번에 보낸다(초안 → 대기 · 세션에 전달) */
    async function sendDrafts() {
      const n = drafts().length; if (!n) return;
      if (o.beforeSend) await o.beforeSend();
      const r = await RQ.post({ action: "send" }, { err: "보내지 못했습니다", flush: true }); if (!r) return;
      o.toast(RQ.connected() ? `요청 ${n}개를 세션에 보냈습니다` : `요청 ${n}개를 대기로 올렸습니다 - 세션이 연결되면 전달됩니다`, 3500);
    }
    async function dropDrafts() {
      const n = drafts().length; if (!n) return;
      const ok = root.NexaDialog ? await root.NexaDialog.confirm(`모아 둔 요청 ${n}개를 지울까요?`, { title: "모아 둔 요청", ok: "지우기", danger: true }) : confirm(`모아 둔 요청 ${n}개를 지울까요?`);
      if (!ok) return;
      if (await RQ.post({ action: "discard" }, { err: "지우지 못했습니다" })) o.toast("모아 둔 요청을 지웠습니다");
    }
    // 단추 · 막대는 여기서 만든다 - 화면 html 의 #reqSend(바로 보내기) 앞에 주 단추 #reqHold(모아 두기), 입력 틀 끝에 막대 #reqDrafts
    const sendB = $("#reqSend"), holdB = document.createElement("button");
    holdB.type = "button"; holdB.id = "reqHold"; holdB.className = sendB.className; holdB.textContent = "모아 두기"; holdB.title = "모아 두기 (Enter) - 보내지 않고 적어 둔다. 여러 개를 모아 한꺼번에 보내면 한 번에 처리됩니다";
    sendB.classList.remove("primary"); sendB.textContent = "바로 보내기"; sendB.title = "바로 보내기 (Ctrl+Enter) - 이 요청 하나를 지금 세션에 전달";
    sendB.before(holdB); holdB.after(document.createTextNode(" "));
    const bar = document.createElement("div"); bar.id = "reqDrafts"; bar.hidden = true;
    bar.style.cssText = "display:flex;align-items:center;gap:6px;flex-wrap:wrap;padding:6px 8px;border-radius:8px;background:var(--tone, #f3edf7);font-size:12px";
    bar.innerHTML = `<span id="reqDraftMsg" style="flex:1;min-width:0"></span><button type="button" class="chip sm primary" id="reqDraftSend"></button><button type="button" class="chip sm" id="reqDraftDrop" title="모아 둔 요청을 모두 지운다">지우기</button>`;
    $(compose).appendChild(bar);
    bar.querySelector("#reqDraftSend").onclick = sendDrafts; bar.querySelector("#reqDraftDrop").onclick = dropDrafts;
    function renderDrafts() {
      const n = drafts().length; bar.hidden = !n; bar.style.display = n ? "flex" : "none";
      if (n) { bar.querySelector("#reqDraftMsg").textContent = `모아 둔 요청 ${n}개`; bar.querySelector("#reqDraftSend").textContent = `요청 ${n}개 보내기`; }
    }
    { const ta = $("#reqText"); if (ta && ta.placeholder) ta.placeholder = ta.placeholder.replace("Enter = 보내기", "Enter = 모아 두기 · Ctrl+Enter = 바로 보내기"); }
    const chip = o.chip === false ? null : $("#sessChip"); if (chip) chip.onclick = (e) => (SESS ? SESS.menu(e.currentTarget) : null);
    sendB.onclick = send; holdB.onclick = hold;
    // Enter = 모아 두기 · Ctrl+Enter = 바로 보내기 · Shift+Enter = 줄바꿈(한글 조합 중 Enter 는 조합 확정만) - 세 편집기 같은 기준
    $("#reqText").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); if (e.ctrlKey || e.metaKey) send(); else hold(); } });
    if (o.typed) { $("#reqText").addEventListener("input", () => o.typed.set($("#reqText").value.trim() ? $("#reqText").value : "")); const v = o.typed.get(); if (v) $("#reqText").value = v; }
    $("#reqList").addEventListener("click", async (e) => {
      if (o.preClick && o.preClick(e) === true) return;  // 기다리지 않는다 - 한 박자라도 늦으면 RQ.click 의 preventDefault 가 늦어 첨부 링크가 그대로 열린다(화면이 넘어감)
      if (await RQ.click(e)) return;
      const c = e.target.closest(".req[data-rid]"), r = c && st.reqs.find((q) => q.id === c.dataset.rid);
      if (r && !e.target.closest("button, a, textarea, input, label, select, details, .fu-form, .prop") && o.target.goto) o.target.goto(r);  // 제안(.prop)의 항목 글 · 체크는 고르는 것이지 이동이 아니다(이동하면 목록이 다시 그려져 고른 것이 풀린다)
    });
    $("#reqList").addEventListener("keydown", (e) => RQ.keydown(e));  // 후속 입력칸 Enter = 보내기 · Esc = 닫기
    RQ.att.wire($(compose), "tab");                                    // 요청 첨부 - 붙여넣기(그림)·끌어다 놓기
    $(compose).addEventListener("click", (e) => RQ.click(e));          // ＋ 첨부 · 빼기 · 축소판 · 세션 시작 링크
    $("#reqFilter").addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      if (b.id === "reqMore") { RQ.openHist(); return; }
      if (o.filter && o.filter.click && o.filter.click(b)) render();
    });
    /** 판(/api/version)의 응답 - 세션 표시와 요청 목록을 따라간다 */
    async function onVersion(v) { if (v && v.session && SESS) SESS.render(v.session, v.activity); if (v) await RQ.sync(v); }
    return { SESS, RQ, render, send, hold, sendDrafts, dropDrafts, onVersion, load: async () => { await RQ.load(); render(); } };
  }
  root.NexaReqPanel = { mount };
})(typeof window !== "undefined" ? window : globalThis);
