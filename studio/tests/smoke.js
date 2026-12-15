// 헤드리스 Chrome 클릭 스모크 - CDP(원격 디버깅)로 페이지를 열고 단계(JS 식)를 차례로 실행하며 콘솔 오류·예외를 모은다.
//   node smoke.js <시나리오.json> [<시나리오.json> ...]   시나리오 = {base, login?: {id, password}, pages: [{url, wait?, steps: [{name, js, wait?}]}]}
//   js 는 페이지 안에서 평가되는 식(await 가능) - 결과가 false 면 FAIL. 콘솔 error/예외가 하나라도 있으면 그 페이지 FAIL.
//   js 안에서 until(() => 조건, 최대ms=5000) 을 쓸 수 있다 - 조건이 참이 될 때까지 50ms 마다 다시 본다(고정 setTimeout 대신, 참이 되면 바로 넘어간다).
//   시나리오가 여럿이면 Chrome 은 한 번만 띄우고 시나리오마다 새 브라우저 컨텍스트(저장소·쿠키 분리)에서 돈다.
//   각 시나리오 뒤에 "## RESULT <파일 이름> OK|FAIL <실패 수>" 줄을 찍는다. 종료 코드는 하나라도 실패면 1.
//   page.wait 은 진입 뒤 대기의 상한이다 - 네트워크가 조용해지면(진행 중 요청 0 이 250ms) 그보다 일찍 넘어간다.
const fs = require("fs"), path = require("path"), { spawn } = require("child_process");
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const PORT = 9333 + Math.floor(Math.random() * 2000);  // 실행마다 다른 디버그 포트 - 앞선 실행의 Chrome 이 남아 있으면 그 창에 붙어 엉뚱한 상태로 시작하던 것
const FILES = process.argv.slice(2);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// 시간 상한 - 멈춘 페이지·응답 없는 Chrome 에 run_all·배포가 붙잡히지 않게(docs/dev/temp-files-design.md 6절). 넘으면 FAIL TIMEOUT 줄을 찍고 다음으로 간다.
//   단계: step.timeout(ms, 기본 NX_SMOKE_STEP_SEC 또는 90초) · 시나리오: 시나리오의 timeout(초, 기본 NX_SMOKE_SCENARIO_SEC 또는 240초)
//   시나리오가 두 번 시간을 넘기면 Chrome 이 죽은 것으로 보고 남은 시나리오는 돌지 않고 FAIL 로 적는다.
const STEP_MS = (Number(process.env.NX_SMOKE_STEP_SEC) || 90) * 1000;
const SCENARIO_MS = (Number(process.env.NX_SMOKE_SCENARIO_SEC) || 240) * 1000;
const TIMEOUT = Symbol("timeout");
const within = (promise, ms) => { let t; return Promise.race([promise, new Promise((r) => { t = setTimeout(() => r(TIMEOUT), ms); })]).finally(() => clearTimeout(t)); };
const UNTIL ="const until = async (f, ms = 5000) => { const t0 = Date.now(); for (;;) { let v; try { v = await f(); } catch (e) { v = false; } if (v) return v; if (Date.now() - t0 > ms) return false; await new Promise((r) => setTimeout(r, 50)); } };";

async function main() {
  const prof = fs.mkdtempSync(path.join(require("os").tmpdir(), "nx-smoke-"));
  const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-sandbox", `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, "--window-size=1400,1000", "about:blank"], { stdio: "ignore" });
  let total = 0;
  try {
    let ver;
    for (let i = 0; i < 100 && !ver; i++) { try { ver = await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json(); } catch (e) { /* 아직 안 떴다 */ } if (!ver) await sleep(200); }
    if (!ver) throw new Error("Chrome 디버그 포트가 열리지 않았다");
    const ws = new WebSocket(ver.webSocketDebuggerUrl);
    if ((await within(new Promise((r, j) => { ws.onopen = r; ws.onerror = () => j(new Error("Chrome 디버그 소켓 연결 실패")); }), 20000)) === TIMEOUT) throw new Error("Chrome 디버그 소켓이 20초 안에 열리지 않았다");
    let id = 0; const pending = {}; const handlers = {}; const pendingWhat = {};  // 답을 기다리는 CDP 명령(TIMEOUT 때 무엇에 막혔는지 찍는다)
    ws.onmessage = (m) => {
      const d = JSON.parse(m.data);
      if (d.id && pending[d.id]) { pending[d.id](d); delete pending[d.id]; delete pendingWhat[d.id]; return; }
      if (d.sessionId && handlers[d.sessionId]) handlers[d.sessionId](d);
    };
    const send = (method, params = {}, sessionId) => new Promise((r) => { const i = ++id; pending[i] = r; pendingWhat[i] = [method, Date.now()]; ws.send(JSON.stringify({ id: i, method, params, ...(sessionId ? { sessionId } : {}) })); });
    let timeouts = 0;
    for (const f of FILES) {
      if (timeouts >= 2) { total++; console.log(`\nFAIL ${path.basename(f)} - 앞선 시나리오가 두 번 시간을 넘겨 돌지 않았다\n## RESULT ${path.basename(f)} FAIL 1 0.0초`); continue; }
      const t0 = Date.now(); const at = { where: "시작 전", trail: [], mark(w) { this.trail.push(`${((Date.now() - t0) / 1000).toFixed(1)} ${w}`); if (this.trail.length > 60) this.trail.splice(1, 1); } };
      let limit = SCENARIO_MS; try { limit = (Number(JSON.parse(fs.readFileSync(f, "utf8")).timeout) * 1000) || SCENARIO_MS; } catch (e) { /* 읽기 오류는 runScenario 가 낸다 */ }
      const run = runScenario(f, send, handlers, at); run.catch(() => {});  // 시간을 넘긴 뒤 늦게 나는 오류가 처리 안 된 거부로 프로세스를 죽이지 않게
      let fails = await within(run, limit);
      if (fails === TIMEOUT) { timeouts++; fails = 1; console.log(`FAIL TIMEOUT ${path.basename(f)} - ${limit / 1000}초를 넘김 (멈춘 곳: ${at.where}) · 답 없는 CDP: ${JSON.stringify(Object.values(pendingWhat).map(([m, t]) => `${m} ${((Date.now() - t) / 1000).toFixed(1)}초`))} · 시각표(초): ${JSON.stringify(at.trail)} · 콘솔 오류: ${JSON.stringify((at.errors || []).slice(-8))}`); }
      total += fails;
      console.log(`\n## RESULT ${path.basename(f)} ${fails ? "FAIL" : "OK"} ${fails} ${((Date.now() - t0) / 1000).toFixed(1)}초`);
    }
    ws.close();
  } finally {
    // Windows 는 자식 프로세스까지 끝낸다(chrome.kill 만으로는 브라우저 프로세스가 남아 다음 실행을 느리게 하거나 포트를 쥔다)
    if (process.platform === "win32") { try { require("child_process").spawnSync("taskkill", ["/PID", String(chrome.pid), "/T", "/F"], { stdio: "ignore" }); } catch (e) { /* 무시 */ } }
    chrome.kill();
    // 임시 프로필을 지운다 - 실행마다 약 1,000개 항목이 Temp 에 남아 2,000회 뒤 로그인이 4~5분 걸렸다(프로필 서비스가 Temp 전체를 훑음). 방금 끝난 Chrome 이 파일을 쥐고 있을 수 있어 다시 시도한다
    try { fs.rmSync(prof, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }); } catch (e) { console.error(`임시 프로필 삭제 실패: ${prof} - ${e.message}`); }
  }
  console.log(total ? `\n실패 ${total}` : "\n전부 통과");
  process.exit(total ? 1 : 0);
}

async function runScenario(file, bsend, handlers, at = {}) {
  const sc = JSON.parse(fs.readFileSync(file, "utf8"));
  let fails = 0;
  const ctx = (await bsend("Target.createBrowserContext", { disposeOnDetach: true })).result.browserContextId;
  const tgt = (await bsend("Target.createTarget", { url: "about:blank", browserContextId: ctx, width: 1400, height: 1000 })).result.targetId;
  const sid = (await bsend("Target.attachToTarget", { targetId: tgt, flatten: true })).result.sessionId;
  const mark = (w) => { if (at.mark) at.mark(w); };
  mark("탭 준비");
  const send = (method, params = {}) => bsend(method, params, sid);
  const errors = []; at.errors = errors; const inflight = new Map(); let lastNet = Date.now();
  // 환경 오류 - 이 PC 의 네트워크 변경 이벤트가 헤드리스 Chrome 의 localhost 요청을 끊는다(net::ERR_NETWORK_CHANGED 등). 페이지 진입 중에 필수 파일(문서·스크립트·스타일)이
  //   이렇게 끊기면 그 페이지를 한 번만 다시 연다 - 판정을 낮추는 것이 아니라 환경 재시도이고, "RETRY" 줄을 남긴다. 단계 도중의 끊김은 그대로 콘솔 오류 FAIL.
  const ENV_NET = /net::ERR_(NETWORK_CHANGED|NETWORK_IO_SUSPENDED|INTERNET_DISCONNECTED)/; const reqInfo = new Map(); const envFail = []; const reqFrom = new Map();
  // 콘솔 오류로 치지 않는 것 - 기본 목록 + 시나리오의 ignoreErrors(정규식 글) - 예: 일부러 틀린 그림 주소
  // fontfile·wsfonts = 이 PC 에 없는 글꼴(Pretendard 등)의 404 - 대체 글꼴로 그려지는 환경 차이라 오류가 아니다(배포 시험이 늘 smoke·editor 실패로 보이던 원인)
  const IGNORE = new RegExp("favicon|net::ERR_ABORTED|api\/engine\/notice|api\/image|api\/fontfile\/|wsfonts" + (sc.ignoreErrors ? "|" + sc.ignoreErrors : ""));
  // 느린 서버 흉내(PG-117 재현) - 쪽 또는 시나리오의 slowApi {pattern: "<정규식>", ms} 면 맞는 요청을 ms 만큼 늦춰 보낸다(CDP Fetch · 그 밖은 바로)
  const slow = { re: null, ms: 0, on: false };
  handlers[sid] = (d) => {
    const p = d.params;
    if (d.method === "Fetch.requestPaused") { const go = () => send("Fetch.continueRequest", { requestId: p.requestId }).catch(() => {}); if (slow.re && slow.re.test(p.request.url)) setTimeout(go, slow.ms); else go(); return; }
    // 브라우저 기본 창(alert · confirm · prompt · beforeunload)이 뜨면 CDP 가 멈춘다 - 뜬 순간 바로 찍어 TIMEOUT 이어도 원인이 남게(판정은 바꾸지 않는다)
    if (d.method === "Page.javascriptDialogOpening") console.log(`DIALOG ${p.type} ${JSON.stringify(String(p.message || "").slice(0, 200))} @ ${p.url} (멈춘 곳: ${at.where})`);
    if (d.method === "Runtime.consoleAPICalled" && (p.type === "error")) errors.push("console.error: " + p.args.map((a) => a.value || a.description || "").join(" "));
    else if (d.method === "Runtime.exceptionThrown") errors.push("exception: " + (p.exceptionDetails.exception?.description || p.exceptionDetails.text));
    else if (d.method === "Log.entryAdded" && p.entry.level === "error" && !IGNORE.test(p.entry.text + " " + (p.entry.url || ""))) errors.push("log: " + p.entry.text + " " + (p.entry.url || "") + (p.entry.networkRequestId && reqFrom.get(p.entry.networkRequestId) ? " · 요청 주체 " + reqFrom.get(p.entry.networkRequestId) : ""));
    // 네트워크 조용함 판단 - SSE(EventSource)·스트리밍은 끝나지 않으므로 세지 않는다
    else if (d.method === "Network.requestWillBeSent" && p.type !== "EventSource") { inflight.set(p.requestId, Date.now()); reqInfo.set(p.requestId, [p.type, p.request && p.request.url]); lastNet = Date.now();
      // 요청 주체(호출 스택 맨 위 3줄) - 콘솔의 "Failed to load resource" 줄에 붙여 누가 부른 요청인지 보이게(판정과 무관)
      const ini = p.initiator || {}, fr = ((ini.stack && ini.stack.callFrames) || []).slice(0, 3).map((f) => `${f.functionName || "(익명)"}@${String(f.url).split("/").pop()}:${f.lineNumber + 1}`);
      reqFrom.set(p.requestId, (ini.type || "?") + (fr.length ? " " + fr.join(" < ") : "")); if (reqFrom.size > 3000) reqFrom.delete(reqFrom.keys().next().value); }
    else if (d.method === "Network.loadingFinished" || d.method === "Network.loadingFailed") {
      if (d.method === "Network.loadingFailed" && ENV_NET.test(p.errorText || "")) { const [ty, u] = reqInfo.get(p.requestId) || [p.type, ""]; if (/^(Document|Script|Stylesheet)$/.test(ty || p.type || "")) envFail.push(`${p.errorText} ${ty || p.type} ${u}`); }
      reqInfo.delete(p.requestId); if (inflight.delete(p.requestId)) lastNet = Date.now();
    }
  };
  const evalJs = async (js, ms = STEP_MS, again = true) => {
    const r = await within(send("Runtime.evaluate", { expression: `(async () => { ${UNTIL} ${js.includes("return") ? js : "return (" + js + "\n)"}\n})()`, awaitPromise: true, returnByValue: true }), ms);
    if (r === TIMEOUT) throw new Error(`TIMEOUT ${ms / 1000}초 안에 끝나지 않았다`);
    // 평가 중에 앞 단계가 시작한 이동(복제 → 새 덱 등)으로 실행 문맥이 사라지면 CDP 가 result 없이 error 만 준다 - 새 문서가 뜰 때까지 기다려 한 번만 다시(전에는 'exceptionDetails' TypeError 로 실패)
    if (!r.result) {
      const why = JSON.stringify(r.error || r).slice(0, 200);
      if (again && /context|navigat|destroyed/i.test(why)) { console.log(`   (다시 평가 - 실행 문맥 바뀜: ${why})`); await new Promise((res) => setTimeout(res, 1500)); return evalJs(js, ms, false); }
      throw new Error(`CDP 평가 실패 ${why}`);
    }
    if (r.result.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text);
    return r.result.result.value;
  };
  // 네트워크가 조용해질 때까지(진행 중 요청이 5초 넘게 걸린 것은 오래 붙는 연결로 보고 뺀다) - 최대 ms
  const settle = async (ms) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) {
      const now = Date.now();
      const busy = [...inflight.values()].some((t) => now - t < 5000);
      if (!busy && now - lastNet >= 250) return;
      await sleep(50);
    }
  };
  try {
    await send("Runtime.enable"); await send("Log.enable"); await send("Page.enable"); await send("Network.enable");
    // 이동 뒤 새 문서가 다 읽히고(readyState) 편집기면 슬라이드가 그려질 때까지 기다린다 - 최대 20초. 해시만 바뀌는 같은 문서 이동은 표시로 알아본다
    const nav = async (url) => {
      try { await evalJs("window.__nxOld = 1"); } catch (e) { /* about:blank */ }
      const r = await send("Page.navigate", { url });
      const sameDoc = !(r.result && r.result.loaderId);
      if (sameDoc) await sleep(300);
      for (let i = 0; i < 200; i++) {
        let ready = false;
        try { ready = await evalJs(`${sameDoc ? "" : "!window.__nxOld && "}document.readyState === "complete" && (!document.querySelector("#host") || !!document.querySelector("#host .rs-slide, #host .empty, #host .rs-el"))`, 5000); } catch (e) { ready = false; }
        if (ready) break;
        await sleep(100);
      }
      // 편집기 화면(/studio/ - 슬라이드 · 페이지 · 시트)은 준비 표지(body[data-ready="1"] - 입력 리스너 · 첫 그리기 · 따라 읽기까지)를 더 기다린다(PG-117: 문서는 보이는데 리스너가 아직 없던 틈).
      // 문서가 없거나 인쇄(?print=1)로 일찍 끝나면 표지가 서지 않으므로 8초까지만 - 못 보면 NOREADY 한 줄(판정과 무관)
      let ed = false; try { ed = await evalJs(`location.pathname.startsWith("/studio/") && !/[?&]print=1/.test(location.search)`, 5000); } catch (e) { ed = false; }
      if (ed && !nav.noReady) {  // 쪽의 noReady: true = 표지를 기다리지 않음(PG-186 재현 - 보이자마자 입력)
        let ok = false;
        for (let i = 0; i < 80 && !ok; i++) { try { ok = await evalJs(`document.body && document.body.dataset.ready === "1"`, 5000); } catch (e) { ok = false; } if (!ok) await sleep(100); }
        if (!ok) console.log(`NOREADY 준비 표지 없음(8초) ${url}`);
      }
    };
    if (sc.login) {
      await nav(sc.base + "/login");
      const ok = await evalJs(`(await fetch("/api/auth/login", {method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify(${JSON.stringify(sc.login)})})).ok`);
      console.log(ok ? "로그인 OK" : "로그인 FAIL"); if (!ok) fails++;
    }
    for (const p of sc.pages) {
      errors.length = 0;
      at.where = `${p.url} 진입`;
      envFail.length = 0;
      { const sa = p.slowApi || sc.slowApi; slow.re = sa ? new RegExp(sa.pattern) : null; slow.ms = sa ? Number(sa.ms) || 0 : 0;
        if (sa && !slow.on) { await send("Fetch.enable", { patterns: [{ urlPattern: "*" }] }); slow.on = true; console.log(`SLOWAPI ${sa.pattern} +${slow.ms}ms`); } }
      mark(`이동 ${p.url}`); const t0 = Date.now(); nav.noReady = !!p.noReady; await nav(sc.base + p.url); mark("이동 끝"); await sleep(150); await settle(p.wait || 1500); mark("조용해짐");
      if (envFail.length) {  // 환경 오류 재시도(한 번) - 위 ENV_NET 설명
        console.log(`RETRY 환경 오류로 페이지 다시 열기(한 번): ${p.url} - ${JSON.stringify(envFail.slice(0, 4))} · 그때 콘솔 ${JSON.stringify(errors.slice(0, 4))}`);
        errors.length = 0; envFail.length = 0;
        await nav("about:blank"); await nav(sc.base + p.url); await sleep(150); await settle(p.wait || 1500);
        if (envFail.length) console.log(`     다시 연 뒤에도 환경 오류: ${JSON.stringify(envFail.slice(0, 4))}`);
      }
      console.log(`\n== ${p.url} (진입 ${((Date.now() - t0) / 1000).toFixed(1)}초)`);
      for (const s of p.steps || []) {
        let v, err = null; const ts = Date.now();
        at.where = `${p.url} · ${s.name.trim()}`; mark(`시작 ${s.name.trim().slice(0, 14)}`);
        // 실제 입력이 필요한 단계(한글 조합·키) - {pre: "<JS>", cdp: [{method, params, wait}]} 를 js 앞에 순서대로. 예: Input.imeSetComposition · Input.insertText · Input.dispatchKeyEvent
        try {
          if (s.pre) await evalJs(s.pre, Number(s.timeout) || STEP_MS);
          // {cdpJs: "<JS>"} - 그 자리에서 계산한 CDP 명령 목록(JSON 글 [{method, params, wait}])을 cdp 앞에 보낸다. 실제 마우스(Input.dispatchMouseEvent)를 요소의 지금 자리에 누를 때
          let dyn = [];
          if (s.cdpJs) { const t = await evalJs(s.cdpJs, Number(s.timeout) || STEP_MS); dyn = typeof t === "string" ? JSON.parse(t) : (Array.isArray(t) ? t : []); }
          for (const c of [...dyn, ...(s.cdp || [])]) {
            const r = await within(send(c.method, c.params || {}), Number(s.timeout) || STEP_MS);
            if (r === TIMEOUT) throw new Error(`CDP ${c.method} 응답 없음`);
            if (r.error) throw new Error(`CDP ${c.method}: ${r.error.message}`);
            if (c.wait) await sleep(c.wait);
          }
          v = await evalJs(s.js, Number(s.timeout) || STEP_MS);
        } catch (e) { err = e.message; }
        if (s.wait) await sleep(s.wait);
        if (s.shot) {  // 단계 뒤 화면을 PNG 로 남긴다(사람이 보는 점검용) - {shot: "<파일 경로>"}
          try { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync(s.shot, Buffer.from(r.result.data, "base64")); console.log(`     화면 → ${s.shot}`); } catch (e) { console.log(`     화면 저장 실패: ${e.message}`); }
        }
        mark("끝");
        if (Date.now() - ts > 15000) console.log(`SLOW ${((Date.now() - ts) / 1000).toFixed(1)}초 ${s.name.trim()}`);  // 오래 걸린 단계(판정과 무관 - 시간 초과 때 어디서 시간을 썼는지)
        const ok = !err && v !== false && !(typeof v === "string" && !s.dump);  // 단계가 돌려준 글은 실패 사유(dump 단계만 결과 글)
        if (!ok) fails++;
        console.log(`${ok ? "OK  " : "FAIL"} ${s.name}${err ? " - " + err : v === false ? "" : typeof v === "string" ? " → " + (s.dump || v.length <= 1500 ? v : v.slice(0, 1500) + " …(" + v.length + "자)") : ""}`);  // 실패 사유는 길어도 찍는다(200자 넘으면 버리던 것 - 늘린 덤프가 안 남았다)
      }
      await sleep(300); await settle(1000);  // 마지막 단계가 부른 요청(늦춰 저장 포함)의 실패·예외가 콘솔에 닿을 시간
      // 콘솔 오류는 한 줄로 - run_all·배포 기록이 FAIL 줄만 남겨도 원인이 보이게
      if (errors.length) { fails++; console.log("FAIL 콘솔 오류: " + JSON.stringify(errors.slice(0, 8))); } else console.log("OK   콘솔 오류 없음");
    }
  } finally {
    delete handlers[sid];
    await bsend("Target.disposeBrowserContext", { browserContextId: ctx });
  }
  return fails;
}
main().catch((e) => { console.error(e); process.exit(2); });
