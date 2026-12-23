/* nexa-export.js - 내보내기의 공용 기준(슬라이드 · 시트 · 페이지가 같은 함수를 쓴다 - PG-013).
 *
 * 화면마다 달랐던 것을 하나로: 진행 표시(단추에 돌림 표시 + 글) · 저장하고 내보내기(저장이 안 되면 그만둔다) · 받는 파일 이름 ·
 * 받기(바로 내려받고, 머리줄의 ⬇ 링크로 다시 받을 수 있다 - 링크는 ⬇ 한 글자 · 파일 이름은 풍선말) · 끝·실패 알림(실패는 서버의 error + log).
 * 무엇을 내보낼 수 있는지(메뉴 항목 · 서버 질의)는 문서 종류마다 다르므로 편집기가 정한다 - 여기는 "한 번의 내보내기"가 흐르는 길.
 *
 *   const EX = NexaExport.create({
 *     button,            내보내기 단추(메뉴를 여는 그 단추) - 도는 동안 끄고 돌림 표시
 *     link,              ⬇ 받기 링크(<a id="dl">) - 없으면 바로 받기만
 *     api, base, toast,  편집기의 api(method, url) · 주소 앞머리(BASE) · toast(글, ms)
 *     id: () => 문서 id, title: () => 문서 제목,
 *     before: async () => true|false   내보내기 전(편집 끝내기 · 저장) - false 면 그만둔다(알림은 편집기가)
 *   });
 *   EX.run({ query, body?, busy, ext, done(data) → 글, fail, onStatus(r) → true 면 여기서 끝(편집기가 처리) })  body = 요청 본문(JSON - 없으면 본문 없는 요청)  → Promise<data|null>
 *   EX.busy()                                 도는 중인가
 *   NexaExport.fileName(title, id, suffix)    받는 파일 이름(파일 이름에 못 쓰는 글자는 공백으로 - server.export_name 과 같은 규칙)
 *   NexaExport.doneWarn(data)                 응답 warnings(그대로 옮기지 못한 것 - 0.26.65) → 끝 알림 뒤에 붙일 " - 글" 또는 ""
 */
(function () {
  "use strict";
  /** 내보내기 응답의 warnings(server.export_warnings - 그대로 옮기지 못한 것) → 끝 알림에 붙일 글(" - 글 - 글" | "") */
  const doneWarn = (d) => (d && Array.isArray(d.warnings) && d.warnings.length ? d.warnings.filter((s) => typeof s === "string" && s).map((s) => " - " + s).join("") : "");
  const fileName = (title, id, suffix) => String(title || id || "").replace(/[\/:*?"<>|\u0000-\u001f]+/g, " ").replace(/\s+/g, " ").trim().slice(0, 120) + (suffix || "");
  function create(o) {
    let running = false;
    const btn = o.button, label = (btn && btn.textContent) || "내보내기 ▾";
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const show = (on, text) => { if (!btn) return; btn.disabled = !!on; if (on) btn.innerHTML = `<span class="spin"></span> ${esc(text || "만드는 중")}`; else btn.textContent = label; };
    async function run(x) {
      if (running) return null;  // 두 번 누름 - 앞의 것이 끝날 때까지
      running = true; show(true, x.busy);
      try {
        if (o.before && (await o.before()) === false) return null;
        const id = o.id();
        const r = await o.api("POST", `/api/export/${encodeURIComponent(id)}${x.query || ""}`, ...(x.body !== undefined && x.body !== null ? [x.body] : []));  // body = 화면 값(페이지 목차 쪽 번호 등) - 없으면 전과 같은 요청
        if (x.onStatus && x.onStatus(r) === true) return null;
        const d = r.data;
        if (!r.ok || !d || !d.url) { o.toast(`${x.fail || "내보내기 실패"}: ${(d && [d.error, d.log].filter(Boolean).join(" ")) || r.status}`, 8000); return null; }
        const name = d.name || fileName(o.title(), id, x.ext || ""), href = (d.url.startsWith("/") ? o.base || "" : "") + d.url;
        if (o.link) { o.link.href = href; o.link.setAttribute("download", name); o.link.style.display = ""; o.link.textContent = "⬇"; o.link.title = `다시 받기: ${name}`; o.link.style.flex = "none"; }  // 이름은 풍선말에만 - 머리줄에 이름을 다 적으면 좁은 창에서 덱 탭 줄이 눌려 사라진다(1024px)
        const a = document.createElement("a"); a.href = href; a.download = name; a.style.display = "none"; document.body.appendChild(a); a.click(); a.remove();
        const w = doneWarn(d);  // 그대로 옮기지 못한 것(서버 응답 warnings - 흐림 톤 그림 등 · 0.26.65) - 끝 알림 뒤에 ' - ' 로 잇고 조금 더 오래
        o.toast(((x.done && x.done(d, name)) || `내보냈습니다: ${name}`) + w, w ? 8000 : 5000);
        return d;
      } finally { running = false; show(false); }
    }
    return { run, busy: () => running };
  }
  window.NexaExport = { create, fileName, doneWarn };
})();
