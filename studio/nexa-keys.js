/* nexa-slide 단축키 도움말 공용(NexaKeys) - 슬라이드 · 시트 · 페이지가 같은 창 · 같은 키로 연다.
 *   NexaKeys.set(rows, { typing, off })  이 화면의 단축키 표를 등록하고 키를 건다.
 *       rows   = [[이름, 설명 HTML], …] 또는 그것을 돌려주는 함수(열 때마다 부른다)
 *       typing = () => 지금 글자를 치는 중인가(true 면 ? 는 글자로 둔다 - F1 만 듣는다)
 *       off    = () => 지금은 도움말을 열지 않는가(발표 중 · 다른 창이 떠 있을 때)
 *   NexaKeys.show() · close() · isOpen() · ready()
 *   NexaKeys.ROW  = 세 화면에 같은 줄(기능 찾기 · 저장 · 요청 · 댓글 · 확대)
 * 여는 키: F1(어디서나) · ?(글 칸 밖에서). 닫기: Esc · F1 · ? · 아무 곳이나 누르기. 창 id = #help(전의 슬라이드 도움말과 같다)
 * 초점은 옮기지 않는다 - 글 · 칸 편집 중에 열어도 편집이 끝나지 않고(편집 상자는 blur 에 편집을 끝낸다), 닫으면 치던 자리에서 이어 친다.
 *   떠 있는 동안의 키는 capture 에서 모두 막고(글자가 들어가지 않게) 화살표 · PageUp/Down · Home/End 는 창을 굴린다 */
(function () {
  const K = (s) => `<kbd>${s}</kbd>`;
  const ROW = {
    cmd: ["기능 찾기", `${K("Alt")}+${K("Q")} 기능 이름으로 찾아 실행(머리줄 🔍 · ⋯ 더보기 맨 위) - 메뉴 위치를 몰라도 됩니다`],  // 공용 nexa-cmd.js - 세 화면 표의 첫 줄
    save: ["저장 · 되돌리기", `${K("Ctrl")}+${K("S")} 즉시 저장 · ${K("Ctrl")}+${K("Z")} 실행 취소 · ${K("Ctrl")}+${K("Y")} 다시 실행`],
    req: ["요청", `요청 칸에서 ${K("Enter")} 모아 두기 · ${K("Ctrl")}+${K("Enter")} 바로 보내기 · ${K("Shift")}+${K("Enter")} 줄바꿈`],
    cmt: ["댓글", `${K("Ctrl")}+${K("Alt")}+${K("M")} 새 댓글 · 댓글 칸에서 ${K("Ctrl")}+${K("Enter")} 달기 · ${K("Esc")} 취소`],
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
  let rows = null, opts = {}, root = null, bound = false;
  const call = (f) => { try { return !!(f && f()); } catch (e) { return false; } };
  function build() {
    if (root) return;
    const st = document.createElement("style"); st.textContent = CSS; document.head.appendChild(st);
    root = document.getElementById("help") || document.createElement("div");
    root.id = "help"; root.innerHTML = '<div class="box" role="dialog" aria-label="단축키"></div>';
    if (!root.isConnected) document.body.appendChild(root);
    root.addEventListener("mousedown", (e) => e.preventDefault());  // 누를 때 초점을 가져오지 않는다(편집 중이던 칸이 blur 로 끝나지 않게)
    root.addEventListener("click", close);
  }
  function isOpen() { return !!root && root.classList.contains("show"); }
  function ready() { return !!rows; }
  function show() {
    if (!rows) return;
    build();
    const list = typeof rows === "function" ? rows() : rows;
    root.firstChild.innerHTML = `<h3 style="margin:0 0 10px">단축키</h3><table>${list.map(([a, b]) => `<tr><td><b>${a}</b></td><td>${b}</td></tr>`).join("")}</table><div class="hint">아무 곳이나 누르거나 Esc 로 닫기</div>`;
    root.classList.add("show"); root.firstChild.scrollTop = 0;
  }
  function close() {
    if (!isOpen()) return;
    root.classList.remove("show");
  }
  function onKey(e) {
    if (isOpen()) {  // 떠 있는 동안에는 화면의 단축키가 듣지 않는다
      e.stopPropagation();
      const mod = e.ctrlKey || e.metaKey || e.altKey, box = root.firstChild;
      const move = { ArrowDown: 40, ArrowUp: -40, PageDown: box.clientHeight * 0.9, PageUp: -box.clientHeight * 0.9, Home: -1e6, End: 1e6 }[e.key];
      if (e.key === "Escape" || e.key === "F1" || e.key === "?") { e.preventDefault(); close(); }
      else if (move && !mod) { e.preventDefault(); box.scrollTop += move; }
      else if (!mod && e.key !== "F5" && e.key !== "F12") e.preventDefault();  // 글자 · Enter · Tab 이 밑의 편집 칸에 들어가지 않게(브라우저 단축키는 그대로)
      else if (mod && !e.altKey && /^[a-z]$/i.test(e.key) && !/^[rR]$/.test(e.key)) e.preventDefault();  // Ctrl+V · Ctrl+B 같은 편집 키도 막는다(새로 고침만 그대로)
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
