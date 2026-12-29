/* nexa-slide 요청 단계 줄 - 요청 하나가 지금 어디까지 왔는지(접수 → 전달 → 착수 → 완료)와 흐르는 경과 시간.
     세 편집기의 요청 카드(nexa-requests.js cardHtml) · 시작 페이지의 서버 작업 카드(home.html) · 서버 작업 목록(engine.html)이 같이 쓴다. 모양 = nexa-reqstage.css
     NexaReqStage.stageModel(item, ctx)  순수 함수 → {stage, steps:[{key,label,t,delta,state}], headline, sub, act, since, warn, signal, busy, progress, pre, post}
     NexaReqStage.stageHtml(item, ctx)   그것을 HTML 로(글은 모두 이스케이프)
     NexaReqStage.engineSession(s, n)    허브 /api/engine 의 session 과 처리 중 건수 → ctx.session
     NexaReqStage.startTicker()          문서에 1초 타이머 하나 - [data-since] 의 글만 고친다(여러 번 불러도 하나)
   ctx = {now(ms), kind: "A"(서버 작업 요청) | "B"(편집기 요청), session: {connected, kind, state, busy, hook}} - session 을 모르면 비운다("세션 없음"이라고 쓰지 않는다)
     hook = 수동 세션의 훅이 알린 활동("busy" | "idle" | "unknown") - 훅이 없으면 비운다. busy 면 신호가 오래돼도 색을 바꾸지 않고 "세션 작업 중"
   항목의 칸(시각 = created 와 같은 ISO): created · updated · sentAt(B) · deliveredAt · deliveredTo{kind,label} · startedAt · doneAt · reopenedAt(다시 연 때) · askedAt(B - 세션이 되물은 때) · live{text,step,total,t,act{name,summary,t}} · engineRequest · engineNote(B - 엔진 요청으로 넘긴 것) · history(A) · awaiting(A).
     옛 항목에는 새 칸이 없다 - A 는 history 에서 되살리고, B 는 created · updated · status 로 아는 것만 그린다(모르는 시각은 비운다). */
(function (root) {
  "use strict";
  const SIGNAL_WARN = 5 * 60e3;  // 마지막 신호가 이보다 오래되면 색만 바꾼다(멈췄다고 단정하지 않는다 - 수동 세션은 신호가 원래 드물다)
  const END = ["done", "applied", "rejected"];
  const esc = (t) => String(t == null ? "" : t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const ms = (iso) => { const v = iso ? Date.parse(iso) : NaN; return Number.isFinite(v) ? v : null; };
  /** ms → "12초" · "1분 40초" · "2시간 5분" · "3일 4시간". 시계가 어긋나 음수면 0초 */
  function dur(v) {
    const s = Math.max(0, Math.floor((v || 0) / 1000));
    if (s < 60) return `${s}초`;
    const two = (a, x, b, y) => `${a}${x}${b ? ` ${b}${y}` : ""}`;
    if (s < 3600) return two(Math.floor(s / 60), "분", s % 60, "초");
    if (s < 86400) return two(Math.floor(s / 3600), "시간", Math.floor((s % 3600) / 60), "분");
    return two(Math.floor(s / 86400), "일", Math.floor((s % 86400) / 3600), "시간");
  }
  const absT = (iso) => { const m = /^(\d{4}-\d\d-\d\d)T(\d\d:\d\d(?::\d\d)?)/.exec(iso || ""); return m ? `${m[1]} ${m[2]}` : String(iso || ""); };
  /** 이/가 - 받침이 있는 한글 뒤만 '이' */
  const subj = (w) => { const c = String(w).trim().slice(-1).charCodeAt(0); return `${w}${c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 ? "이" : "가"}`; };
  function whoName(to) {
    if (!to) return "세션";
    return to.kind === "web" ? "웹 세션" : String(to.label || "").trim() || "수동 세션";
  }

  /** A 의 history 에서 이번 차례(마지막으로 다시 열린 뒤)의 시각 - {received, open, working, done, rejected, applied} */
  function fromHistory(x) {
    const h = (Array.isArray(x.history) ? x.history : []).filter((e) => e && e.status);
    let from = 0;
    for (let i = 1; i < h.length; i++) if (["open", "triage"].includes(h[i].status) && END.includes(h[i - 1].status)) from = i;
    const out = {};
    for (const e of h.slice(from)) out[e.status] = e.t;
    if (from) out.received = h[from].t;
    return out;
  }

  function stageModel(item, ctx) {
    const x = item || {}, c = ctx || {}, now = c.now == null ? Date.now() : c.now, s = c.session || null, A = c.kind === "A";
    const status = x.status || "open", h = A ? fromHistory(x) : {};
    const over = END.includes(status), working = status === "working";
    // 답을 기다리는가 - A 는 awaiting, B 는 askedAt. 새 칸(askedAt · reopenedAt · sentAt)이 하나도 없는 옛 B 항목만 끝나지 않은 요청의 답을 질문으로 짐작한다(전달 뒤에 적힌 답만)
    const old = !x.askedAt && !x.reopenedAt && !x.sentAt;
    const asked = status === "open" && (A ? !!x.awaiting : !!x.askedAt || (old && !!x.reply && (!x.deliveredAt || (ms(x.updated) || 0) > ms(x.deliveredAt))));
    // 세션이 엔진 요청으로 넘기고 기다리는 것 - 사용자의 답이 아니라 서버 작업을 기다린다. 그 요청이 적용·거절됐으면(engineNote - engine_requests.resume_origin) 보통의 되물음
    const eng = asked && !A && Number(x.engineRequest) > 0 && !new RegExp(`^엔진 요청 #${Number(x.engineRequest)} (적용됨|거절됨)`).test(x.engineNote || "") ? Number(x.engineRequest) : 0;
    // 단계별 시각
    // 접수 = 만든 때 · 보낸 때 · 다시 연 때 가운데 가장 늦은 것 - 다시 연 요청의 구간과 총 소요는 이번 차례만
    const received = status === "draft" ? null : [x.created, A ? h.received : x.sentAt, x.reopenedAt].reduce((a, t) => (ms(t) !== null && (ms(a) === null || ms(t) > ms(a)) ? t : a), null);
    const delivered = x.deliveredAt || null;
    let started = null, ended = null;
    if (working || over || asked) started = x.startedAt || h.working || (working ? x.updated : null) || null;
    if (over) {
      ended = status === "rejected" ? h.rejected || x.doneAt : x.doneAt || h.done || h.applied;
      ended = ended || x.updated || null;
    }
    const stage = status === "draft" ? "draft" : over ? (status === "rejected" ? "rejected" : "done") : working ? "working" : eng ? "engine" : asked ? "asked" : delivered ? "delivered" : "received";
    const at = { draft: -1, received: 0, delivered: 1, asked: 2, engine: 2, working: 2, done: 3, rejected: 3 }[stage];  // 지금 와 있는 단계
    let prev = null;
    const steps = [["received", "접수", received], ["delivered", "전달", delivered], ["started", "착수", started], ["done", stage === "rejected" ? "거절" : "완료", ended]].map(([key, label, t], i) => {
      const v = i <= at ? ms(t) : null, known = v !== null;
      const st = { key, label, t: known ? t : null, delta: known && prev !== null ? Math.max(0, v - prev) : null, state: i > at ? "todo" : i === at && !over ? "now" : "done" };
      if (stage === "rejected" && !known && (key === "delivered" || key === "started")) st.state = "todo";  // 착수 없이 거절된 요청 - 지나지 않은 단계를 채우지 않는다
      if (known) prev = prev === null ? v : Math.max(prev, v);
      return st;
    });

    const m = { stage, steps, headline: "", sub: "", act: "", since: null, warn: false, signal: null, busy: false, progress: null, pre: "", post: "" };
    const flow = (pre, t, post) => {  // 흐르는 글 - since 를 모르면 경과 없이
      m.pre = pre; m.post = post || ""; m.since = ms(t);
      m.headline = m.since === null ? pre : `${pre} ${dur(now - m.since)}${m.post}`;
    };
    const live = x.live && typeof x.live === "object" ? x.live : null;
    if (live && (working || stage === "delivered")) {
      m.sub = String(live.text || "");
      if (!m.sub && live.act) m.act = [live.act.name, live.act.summary].filter(Boolean).join(" · ");  // 세션이 적은 글이 없으면 지금 쓰는 도구
      const n = Number(live.step), N = Number(live.total);
      if (live.step != null && N > 0 && Number.isFinite(n)) m.progress = { step: n, total: N, pct: Math.round(Math.min(1, Math.max(0, n / N)) * 100) };
    }
    if (stage === "draft") m.headline = "초안 · 아직 보내지 않음";
    else if (over) {
      const a = ms(received), b = ms(ended), last = stage === "rejected" ? "거절" : "완료";
      m.headline = a !== null && b !== null ? `접수 → ${last} ${dur(b - a)}` : last;
    } else if (working) {
      flow("처리 중", started);
      const sig = Math.max(ms(live && live.t) || 0, ms(started) || 0) || null;  // 신호 = 진행 메모, 없으면 착수
      m.busy = !!(s && s.connected && s.hook === "busy");
      if (sig) { m.signal = sig; m.warn = !m.busy && now - sig > SIGNAL_WARN; }
    } else if (eng) m.headline = `엔진 반영 대기 · 서버 작업 #${eng}`;
    else if (asked) m.headline = "답을 기다리는 중";
    else if (stage === "delivered") flow(`전달됨 · ${subj(whoName(x.deliveredTo))} 읽는 중`, delivered);
    else if (status === "triage") flow("승인 대기", received);
    else {
      // 기다린 시간의 시작 - 접수한 때, 다시 열렸으면 그때(A = history 의 마지막 open, B = 마지막 상태 변경)
      const from = A ? h.open || received : (ms(x.updated) || 0) > (ms(received) || 0) ? x.updated : received;
      if (s && !s.connected) m.headline = "세션 없음 · 연결되면 전달됩니다";
      else flow(s && s.busy ? "앞 요청 처리 중 · 대기" : "전달 대기", from);
    }
    return m;
  }

  function stageHtml(item, ctx) {
    const c = { ...(ctx || {}) }; if (c.now == null) c.now = Date.now();
    const m = stageModel(item, c);
    const dots = m.steps.map((p) => `<span class="nxst-p ${p.state}"${p.t ? ` title="${esc(`${p.label} ${absT(p.t)}`)}"` : ""}><i></i><span>${p.label}</span>${p.delta !== null ? `<em>+${dur(p.delta)}</em>` : ""}</span>`).join("");
    const head = m.since !== null ? `<b data-since="${m.since}" data-pre="${esc(m.pre)}" data-post="${esc(m.post)}">${esc(m.headline)}</b>` : `<b>${esc(m.headline)}</b>`;
    const bar = m.progress ? `<span class="nxst-bar" title="${m.progress.step}/${m.progress.total}"><i style="width:${m.progress.pct}%"></i></span><span class="nxst-n">${m.progress.step}/${m.progress.total}</span>` : "";
    const post = m.busy ? " 전 · 세션 작업 중" : " 전";  // 세션이 일하는 중이면 data-warn 을 주지 않는다(타이머가 색을 바꾸지 않게)
    const sig = m.signal ? `<span class="nxst-sig${m.warn ? " warn" : ""}" data-since="${m.signal}" data-pre="마지막 신호" data-post="${post}"${m.busy ? "" : ` data-warn="${SIGNAL_WARN}"`}>마지막 신호 ${dur(c.now - m.signal)}${post}</span>` : "";
    const sub = m.sub ? `<div class="nxst-sub">${esc(m.sub)}</div>` : m.act ? `<div class="nxst-sub act"><code title="${esc(m.act)}">${esc(m.act)}</code></div>` : "";  // code = 번역하지 않는 글(경로 · 명령)
    return `<div class="nxst s-${m.stage}"><div class="nxst-dots">${dots}</div><div class="nxst-now">${head}${bar}${sig}</div>${sub}</div>`;
  }

  function engineSession(s, workingCount) {
    if (!s) return null;
    const on = !!s.state && s.state !== "off";
    return { connected: on, kind: s.state === "manual" ? "manual" : "web", state: s.state || "off", busy: on && (workingCount > 0 || s.state === "running") };
  }

  /** 흐르는 글 한 번 - 바뀐 것만 쓴다. 오래된 신호의 색(warn)도 여기서(카드는 요청 파일이 바뀔 때만 다시 그려진다) */
  function tick(doc, now) {
    for (const el of doc.querySelectorAll("[data-since]")) {
      const d = el.dataset, age = now - Number(d.since), txt = `${d.pre || ""} ${dur(age)}${d.post || ""}`;
      if (el._nxst !== txt) { el._nxst = txt; if (el.textContent !== txt) el.textContent = txt; }
      if (d.warn) el.classList.toggle("warn", age > Number(d.warn));
    }
  }
  let timer = 0;
  function startTicker() {
    const doc = root.document;
    if (timer || !doc || !doc.querySelectorAll) return;
    const run = () => { if (!doc.hidden) tick(doc, Date.now()); };
    timer = root.setInterval(run, 1000);
    doc.addEventListener("visibilitychange", run);  // 탭으로 돌아오면 바로
  }

  root.NexaReqStage = { stageModel, stageHtml, engineSession, startTicker, tick, dur };
})(typeof window !== "undefined" ? window : globalThis);
