/* nexa-slide 단축키 도움말 공용(NexaKeys) - 슬라이드 · 시트 · 페이지가 같은 창 · 같은 키로 연다.
 *   NexaKeys.set(rows, { typing, off })  이 화면의 단축키 표를 등록하고 키를 건다.
 *       rows   = [[이름, 설명 HTML], …] 또는 그것을 돌려주는 함수(열 때마다 부른다)
 *       typing = () => 지금 글자를 치는 중인가(true 면 ? 는 글자로 둔다 - F1 만 듣는다)
 *       off    = () => 지금은 도움말을 열지 않는가(발표 중 · 다른 창이 떠 있을 때)
 *   NexaKeys.show() · close() · isOpen() · ready()
 *   NexaKeys.ROW  = 세 화면에 같은 줄(저장 · 요청 · 확대)
 * 여는 키: F1(어디서나) · ?(글 칸 밖에서). 닫기: Esc · F1 · ? · 아무 곳이나 누르기. 창 id = #help(전의 슬라이드 도움말과 같다) */
(function () {
  const K = (s) => `<kbd>${s}</kbd>`;
  const ROW = {
    save: ["저장 · 되돌리기", `${K("Ctrl")}+${K("S")} 즉시 저장 · ${K("Ctrl")}+${K("Z")} 실행 취소 · ${K("Ctrl")}+${K("Y")} 다시 실행`],
    req: ["요청", `요청 칸에서 ${K("Enter")} 모아 두기 · ${K("Ctrl")}+${K("Enter")} 바로 보내기 · ${K("Shift")}+${K("Enter")} 줄바꿈`],
    zoom: ["확대", `${K("Ctrl")}+휠 · ${K("Ctrl")}+${K("=")}/${K("-")} · ${K("Ctrl")}+${K("0")} 화면 맞춤 · ${K("Ctrl")}+${K("1")} 100%`],
    help: ["도움말", `${K("F1")} 이 도움말 · ☰ 메뉴의 [단축키] · ${K("Esc")} 닫기`],
  };
  const CSS = `#help { position: fixed; inset: 0; background: rgba(0,0,0,.35); z-index: 110; display: none; align-items: center; justify-content: center; }
  #help.show { display: flex; }
  #help .box { background: #fff; color: #1f1b1b; border-radius: 18px; padding: 18px 22px; width: min(720px, 92vw); max-height: 84vh; overflow-y: auto; box-shadow: var(--sh2, 0 16px 48px rgba(0,0,0,.28)); outline: none; font-size: 13px; line-height: 1.6; }
  #help table { border-collapse: collapse; width: 100%; }
  #help td { padding: 4px 8px; border-bottom: 1px solid var(--tone2, #ece8e6); vertical-align: top; }
  #help td:first-child { white-space: nowrap; width: 30%; }
  #help kbd { font: 11px Consolas, monospace; background: var(--tone, #f4f1ef); border-radius: 5px; padding: 0 5px; border: 1px solid var(--line, #d9d3cf); }
  #help .hint { margin-top: 10px; color: #7a7270; font-size: 12px; }`;
  let rows = null, opts = {}, root = null, back = null, bound = false;
  const call = (f) => { try { return !!(f && f()); } catch (e) { return false; } };
  function build() {
    if (root) return;
    const st = document.createElement("style"); st.textContent = CSS; document.head.appendChild(st);
    root = document.getElementById("help") || document.createElement("div");
    root.id = "help"; root.innerHTML = '<div class="box" tabindex="-1" role="dialog" aria-label="단축키"></div>';
    if (!root.isConnected) document.body.appendChild(root);
    root.addEventListener("click", close);
  }
  function isOpen() { return !!root && root.classList.contains("show"); }
  function ready() { return !!rows; }
  function show() {
    if (!rows) return;
    build();
    const list = typeof rows === "function" ? rows() : rows;
    root.firstChild.innerHTML = `<h3 style="margin:0 0 10px">단축키</h3><table>${list.map(([a, b]) => `<tr><td><b>${a}</b></td><td>${b}</td></tr>`).join("")}</table><div class="hint">아무 곳이나 누르거나 Esc 로 닫기</div>`;
    back = document.activeElement && document.activeElement !== document.body ? document.activeElement : null;
    root.classList.add("show"); root.firstChild.scrollTop = 0; root.firstChild.focus();  // 초점을 창으로 - 글 칸에 있던 캐럿에 글자가 들어가지 않게
  }
  function close() {
    if (!isOpen()) return;
    root.classList.remove("show");
    if (back && back.isConnected && back.focus) { try { back.focus(); } catch (e) { /* 그대로 */ } }
    back = null;
  }
  function onKey(e) {
    if (isOpen()) {  // 떠 있는 동안에는 화면의 단축키가 듣지 않는다
      e.stopPropagation();
      if (e.key === "Escape" || e.key === "F1" || e.key === "?") { e.preventDefault(); close(); }
      return;
    }
    if (!rows || e.ctrlKey || e.metaKey || e.altKey) return;
    const a = document.activeElement, field = !!a && (/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) || a.isContentEditable);
    const f1 = e.key === "F1", q = e.key === "?" && !field && !call(opts.typing);
    if (!f1 && !q) return;
    if (call(opts.off)) return;
    e.preventDefault(); e.stopPropagation(); show();
  }
  function set(r, o) {
    rows = r; opts = o || {};
    if (!bound) { bound = true; document.addEventListener("keydown", onKey, true); }  // capture - 글 편집 상자가 키를 막아도 F1 은 듣는다
  }
  window.NexaKeys = { set, show, close, isOpen, ready, ROW };
})();
