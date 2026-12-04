/* nexa-dialog.js - 확인·입력 대화 상자의 공용 기준(슬라이드 · 시트 · 페이지 - PG-012).
 *
 * 브라우저 기본 창(confirm · prompt)은 모양이 화면과 다르고 창 전체를 멈춘다. 같은 물음을 화면 안의 대화 상자로:
 * 가운데 상자 + 뒤를 가리는 막 · Enter = 확인 · Esc = 취소 · 막을 누르면 취소 · Tab 은 상자 안에서만 돈다 · 닫으면 초점이 원래 자리로.
 *
 *   await NexaDialog.confirm(글, {ok: "지우기", cancel: "취소", danger: true, title})   → true | false
 *   await NexaDialog.prompt(물음, 처음 값, {ok: "확인", placeholder, title})             → 글 | null(취소)
 *   NexaDialog.open({title, text, input, ok, cancel, danger}) → Promise<{ok, value}>     (위 둘의 바탕)
 *   NexaDialog.busy()   대화 상자가 떠 있는가(화면의 단축키가 끼어들지 않게 볼 때)
 *
 * 자동화(시험 · 스크립트)가 window.confirm · window.prompt 를 바꿔 두었으면 그 함수를 그대로 부른다 - 사람이 아닌 쪽이 답을 정해 둔 것이므로 묻지 않는다.
 */
(function (root) {
  "use strict";
  const doc = root.document;
  // 브라우저 기본 창인가 - 진짜 네이티브이거나, i18n.js 가 번역만 덧씌운 것(__nxNative). 그 밖(시험·스크립트가 바꿔 둔 함수)이면 그 함수를 부른다
  const native = (fn) => typeof fn === "function" && (fn.__nxNative === true || /\[native code\]/.test(Function.prototype.toString.call(fn)));
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  let open_ = 0;
  function css() {
    if (doc.getElementById("nx-dlg-css")) return;
    const st = doc.createElement("style"); st.id = "nx-dlg-css";
    st.textContent = `
.nx-dlg-back { position: fixed; inset: 0; z-index: 400; background: rgba(0,0,0,.35); display: flex; align-items: center; justify-content: center; }
.nx-dlg { background: var(--card, #fff); color: var(--ink, #1c1b1f); border-radius: 12px; box-shadow: 0 18px 60px rgba(0,0,0,.3); width: min(440px, calc(100vw - 32px)); padding: 16px 20px; font-size: 14px; }
.nx-dlg h3 { margin: 0 0 8px; font-size: 15px; }
.nx-dlg .nx-dlg-text { white-space: pre-wrap; line-height: 1.5; word-break: break-word; }
.nx-dlg input.nx-dlg-in { display: block; width: 100%; box-sizing: border-box; margin-top: 10px; font: inherit; padding: 6px 9px; border: 1px solid var(--line, #cac4d0); border-radius: 8px; background: var(--card, #fff); color: inherit; }
.nx-dlg .nx-dlg-foot { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
.nx-dlg .nx-dlg-foot button { cursor: pointer; font: inherit; border: 0; border-radius: 999px; padding: 6px 16px; background: var(--tone, #ece6f0); color: inherit; white-space: nowrap; }
.nx-dlg .nx-dlg-foot button:hover { filter: brightness(.96); }
.nx-dlg .nx-dlg-foot button:focus-visible { outline: 2px solid var(--p, #6750a4); outline-offset: 2px; }
.nx-dlg .nx-dlg-foot .nx-ok { background: var(--p, #6750a4); color: #fff; font-weight: 700; }
.nx-dlg .nx-dlg-foot .nx-ok.danger { background: var(--err, #b3261e); }`;  /* 단추 모양은 여기서 다 정한다 - 편집기 밖 화면(시작 페이지 · 계정)에는 .chip 규칙이 없다 */
    doc.head.appendChild(st);
  }
  function open(o) {
    css();
    return new Promise((done) => {
      const prev = doc.activeElement, back = doc.createElement("div"); back.className = "nx-dlg-back";
      back.innerHTML = `<div class="nx-dlg" role="${o.input === undefined ? "alertdialog" : "dialog"}" aria-modal="true">${o.title ? `<h3>${esc(o.title)}</h3>` : ""}<div class="nx-dlg-text">${esc(o.text || "")}</div>`
        + (o.input === undefined ? "" : `<input class="nx-dlg-in" type="text" placeholder="${esc(o.placeholder || "")}">`)
        + `<div class="nx-dlg-foot"><button type="button" data-nx="cancel">${esc(o.cancel || "취소")}</button><button type="button" class="nx-ok${o.danger ? " danger" : ""}" data-nx="ok">${esc(o.ok || "확인")}</button></div></div>`;
      const inp = back.querySelector(".nx-dlg-in"), okB = back.querySelector('[data-nx="ok"]');
      if (inp) inp.value = o.input == null ? "" : String(o.input);
      const close = (ok) => {
        back.remove(); root.removeEventListener("keydown", key, true); open_--;
        if (prev && prev.focus && doc.contains(prev)) try { prev.focus(); } catch (e) { /* 초점을 못 돌려도 그대로 */ }
        done({ ok, value: inp ? inp.value : undefined });
      };
      function key(e) {  // window 캡처 - 화면이 document 캡처에 먼저 걸어 둔 리스너(개체 지우기·옮기기 · 시트 단축키)보다도 먼저
        if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(false); return; }
        if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); e.stopPropagation(); close(!(doc.activeElement && doc.activeElement.dataset.nx === "cancel")); return; }  // 초점이 [취소]에 있으면 Enter = 취소
        if (e.key === "Tab") {  // 상자 안에서만 돈다
          const f = [...back.querySelectorAll("input, button")], i = f.indexOf(doc.activeElement), n = (i + (e.shiftKey ? f.length - 1 : 1)) % f.length;
          e.preventDefault(); f[i < 0 ? 0 : n].focus();
        }
        e.stopPropagation();  // 대화 상자가 떠 있는 동안 화면의 단축키(지우기 · 화살표 · 글자 입력)가 뒤에서 돌지 않게
      }
      for (const t of ["mousedown", "pointerdown"]) back.addEventListener(t, (e) => e.stopPropagation());  // 상자 안의 누름이 문서로 새지 않게(밖을 누르면 고르기 풀기 등이 돌지 않게)
      back.addEventListener("mousedown", (e) => { if (e.target === back) close(false); });
      back.addEventListener("click", (e) => { const b = e.target.closest("[data-nx]"); if (b) close(b.dataset.nx === "ok"); });
      root.addEventListener("keydown", key, true);
      doc.body.appendChild(back); open_++;
      // 처음 초점 - 입력 칸이 있으면 거기, 위험한 확인(지우기 · 배포 · 중지)은 [취소]에(Enter 한 번에 실행되지 않게), 그 밖은 [확인]
      if (inp) { inp.focus(); inp.select(); } else if (o.danger) back.querySelector('[data-nx="cancel"]').focus(); else okB.focus();
    });
  }
  async function confirm(text, o) {
    if (!native(root.confirm)) return !!root.confirm(text);  // 자동화가 답을 정해 두었다
    return (await open({ ...(o || {}), text })).ok;
  }
  async function prompt(text, value, o) {
    if (!native(root.prompt)) { const v = root.prompt(text, value); return v == null ? null : String(v); }
    const r = await open({ ...(o || {}), text, input: value == null ? "" : value });
    return r.ok ? r.value : null;
  }
  root.NexaDialog = { open, confirm, prompt, busy: () => open_ > 0 };
})(typeof window !== "undefined" ? window : globalThis);
