// CDP 다리 - 헤드리스 Chrome 하나를 띄우고 표준 입력의 JSON 줄(CDP 명령)을 그대로 보내 답을 표준 출력 JSON 줄로 돌려준다.
//   node cdp_bridge.js <프로필 폴더> [디버그 포트=9347]
//   입력 한 줄 = {"id": n, "method": "Runtime.evaluate", "params": {...}, "browser": false}  →  출력 한 줄 = {"id": n, "result": {...}} 또는 {"id": n, "error": {...}}
//   browser: true 면 탭이 아니라 브라우저에 보낸다(Browser.grantPermissions 등). method "bridge.errors" = 모아 둔 콘솔 오류·예외를 돌려주고 비운다.
//   첫 줄은 {"ready": true, "port": n} · 표준 입력이 닫히면 Chrome 을 끝내고 나간다. 프로필 폴더는 부른 쪽이 만들고 지운다(tmpfiles).
//   office_live.py 가 쓴다 - smoke.js(시나리오 실행기)와 달리 밖(파이썬)에서 단계마다 실제 클립보드·Office 를 만지며 페이지를 몰아야 해서 따로 둔다.
const { spawn, spawnSync } = require("child_process");
const readline = require("readline");
const CHROME = process.env.NX_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const PROF = process.argv[2];
const PORT = Number(process.argv[3]) || 9347;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const out = (o) => process.stdout.write(JSON.stringify(o) + "\n");

async function main() {
  if (!PROF) { out({ ready: false, error: "프로필 폴더 인자가 없다" }); process.exit(2); }
  const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-sandbox", `--remote-debugging-port=${PORT}`, `--user-data-dir=${PROF}`, "--window-size=1500,1000", "about:blank"], { stdio: "ignore" });
  let done = false;
  const stop = (code) => {
    if (done) return;
    done = true;
    if (process.platform === "win32") { try { spawnSync("taskkill", ["/PID", String(chrome.pid), "/T", "/F"], { stdio: "ignore" }); } catch (e) { /* 이미 끝남 */ } }
    try { chrome.kill(); } catch (e) { /* 이미 끝남 */ }
    process.exit(code || 0);
  };
  let ver;
  for (let i = 0; i < 100 && !ver; i++) { try { ver = await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json(); } catch (e) { ver = null; } if (!ver) await sleep(200); }
  if (!ver) { out({ ready: false, error: "Chrome 디버그 포트가 열리지 않았다" }); stop(2); }
  const ws = new WebSocket(ver.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = () => j(new Error("디버그 소켓 연결 실패")); });
  let seq = 0;
  const pending = {};
  const errors = [];
  let sid = null;
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && pending[d.id]) { pending[d.id](d); delete pending[d.id]; return; }
    const p = d.params || {};
    if (d.method === "Runtime.consoleAPICalled" && p.type === "error") errors.push("console.error: " + p.args.map((a) => a.value || a.description || "").join(" "));
    else if (d.method === "Runtime.exceptionThrown") errors.push("exception: " + ((p.exceptionDetails.exception && p.exceptionDetails.exception.description) || p.exceptionDetails.text));
    else if (d.method === "Page.javascriptDialogOpening") errors.push("dialog: " + p.type + " " + String(p.message || "").slice(0, 200));
  };
  const send = (method, params, browser) => new Promise((r) => { const i = ++seq; pending[i] = r; ws.send(JSON.stringify({ id: i, method, params: params || {}, ...(browser || !sid ? {} : { sessionId: sid }) })); });
  const made = await send("Target.createTarget", { url: "about:blank" }, true);
  if (!made.result) { out({ ready: false, error: "탭을 만들지 못했다 " + JSON.stringify(made.error || made) }); stop(2); }
  const tgt = made.result.targetId;
  sid = (await send("Target.attachToTarget", { targetId: tgt, flatten: true }, true)).result.sessionId;
  for (const m of ["Runtime.enable", "Page.enable"]) await send(m);
  await send("Emulation.setFocusEmulationEnabled", { enabled: true });
  out({ ready: true, port: PORT });
  const rl = readline.createInterface({ input: process.stdin });
  rl.on("line", async (line) => {
    let c;
    try { c = JSON.parse(line); } catch (e) { return; }
    if (c.method === "bridge.errors") { out({ id: c.id, result: { errors: errors.splice(0) } }); return; }
    const d = await send(c.method, c.params, !!c.browser);
    out({ id: c.id, ...(d.error ? { error: d.error } : { result: d.result }) });
  });
  rl.on("close", () => stop(0));
  chrome.on("exit", () => { if (!done) { done = true; process.exit(3); } });
}

main().catch((e) => { out({ ready: false, error: String((e && e.message) || e) }); process.exit(2); });
