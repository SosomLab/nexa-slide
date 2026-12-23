// 공용 "새 덱" 대화 상자 - 덱(Deck = 문서 하나)의 유형을 슬라이드 · 시트 · 페이지 중에서 골라 만든다. 세 편집기가 같이 쓴다(docs/dev/page-editor/design.md 8절).
//   NexaNewDoc.open({ api, kind? }) → 만든 문서 {id, kind}(취소면 null). api = NexaShell 의 api(method, url, body).
//   NexaNewDoc.menu({ decks, id, go(d), make() }) → ☰ 덱 목록 메뉴의 항목들(세 편집기가 같은 모양 - 유형 기호 + 제목 · 맨 아래 "새 덱…")
//   종류는 NexaKinds.list(experimental) - 끌 수 있는 종류(페이지)는 /api/config 의 experimental 에 있을 때만 보인다.
//   세 종류 모두 이 창에서 템플릿을 고르고 파일을 가져온다:
//     슬라이드 = 시작용 내용(GET /api/starters) · PowerPoint(.pptx) / 시트 = 테마(GET /api/sheet-themes) · Excel(.xlsx·.xlsm) / 페이지 = 템플릿(GET /api/page-templates) · Word(.docx)
//   시트의 "넣을 페이지 · 문서 정보"까지 고르려면 [자세히](NexaSheetNew 가 있을 때)로 예전 창을 연다.
//   스타일은 이 파일이 싣는다(세 화면의 CSS 가 아직 따로라서 - 공용 스타일 PG-012 뒤에 옮긴다).
(function (root) {
  "use strict";
  const CSS = `
.nd-back { position: fixed; inset: 0; background: rgba(0,0,0,.35); z-index: 900; display: flex; align-items: center; justify-content: center; }
.nd-box { background: #fff; color: #1f1f1f; border-radius: 12px; box-shadow: 0 18px 60px rgba(0,0,0,.3); width: min(720px, calc(100vw - 32px)); max-height: calc(100vh - 48px); display: flex; flex-direction: column; font: 13px/1.5 inherit; }
.nd-box h3 { margin: 0; padding: 16px 20px 8px; font-size: 16px; }
.nd-kindlabel { padding: 0 20px 2px; font-weight: 600; }
.nd-kinds { display: flex; gap: 8px; padding: 4px 20px 10px; }
.nd-kinds button { flex: 1; border: 1px solid #d9d6d0; background: #fff; border-radius: 10px; padding: 10px 8px; cursor: pointer; font: inherit; text-align: left; }
.nd-kinds button b { display: block; font-size: 14px; } .nd-kinds button small { color: #7a756d; }
.nd-kinds button.on { border-color: #c8553d; background: #fff3ef; }
.nd-body { padding: 0 20px; overflow: auto; }
.nd-body label { display: block; font-weight: 600; margin: 8px 0 4px; }
.nd-body input[type=text] { width: 100%; padding: 8px 10px; border: 1px solid #d9d6d0; border-radius: 8px; font: inherit; }
.nd-tpls { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; padding-bottom: 6px; }
.nd-tpl { border: 1px solid #d9d6d0; border-radius: 10px; padding: 9px 10px; cursor: pointer; background: #fff; text-align: left; font: inherit; position: relative; min-height: 64px; }
.nd-tpl b { display: block; } .nd-tpl small { color: #7a756d; display: block; line-height: 1.35; }
.nd-tpl.on { border-color: #c8553d; background: #fff3ef; }
.nd-tpl .rec { position: absolute; top: 6px; right: 8px; font-size: 10px; color: #c8553d; }
.nd-group { grid-column: 1 / -1; color: #7a756d; font-size: 11px; margin-top: 4px; }
.nd-foot { display: flex; gap: 8px; justify-content: flex-end; padding: 12px 20px 16px; }
.nd-foot button { border: 1px solid #d9d6d0; background: #fff; border-radius: 8px; padding: 7px 16px; font: inherit; cursor: pointer; }
.nd-foot button.primary { background: #c8553d; border-color: #c8553d; color: #fff; } .nd-foot button:disabled { opacity: .5; cursor: default; }
.nd-err { color: #a3301c; padding: 0 20px; min-height: 1.2em; }
.nd-body label.nd-nolimit { display: inline-flex; align-items: center; gap: 6px; font-weight: 400; margin: 6px 0 0; cursor: pointer; }
.nd-nolimit-hint { display: block; color: #7a756d; font-size: 11px; margin: 2px 0 0 22px; }
.nd-big { color: #7a5a00; }
`;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const DESC = { deck: "발표 자료", sheet: "표 · 계산", page: "문서" };
  // 엑셀 가져오기 '큰 파일도 전부 가져오기'(5000행·200열 한도 없이 - 0.26.60) - 고른 값을 기억하는 키(시트 '자세히' 창 sheetnew.js 도 같은 키)
  const NOLIMIT_KEY = "nexa-import-nolimit", CUT_KEY = "nexaImportCut";
  const lsGet = (k) => { try { return root.localStorage.getItem(k); } catch (e) { return null; } };
  const REIMPORT_ASK = "가져온 뒤 문서가 바뀌었습니다. 다시 가져오면 그 뒤에 고친 내용은 사라집니다(이전 판은 기록에 남습니다). 계속할까요?";
  /** 확인 창 - 편집기 공용(NexaDialog.confirm)이 있으면 그것 · 없으면 window.confirm */
  const sure = (t) => (root.NexaDialog && root.NexaDialog.confirm ? root.NexaDialog.confirm(t, { title: "제한 없이 다시 가져오기", ok: "다시 가져오기" }) : Promise.resolve(!!root.confirm(t)));
  const lsSet = (k, v) => { try { root.localStorage.setItem(k, v); } catch (e) { /* 저장소 없음 - 이번 창에서만 */ } };
  /** 가져오기 응답의 크기(stats.tabs) → 큰 문서 안내 한 줄("" = 작다). 전체로 가져왔거나(noLimit) 칸 20만 개 이상 · 열 500 이상이면 */
  function bigLine(d) {
    const tabs = (d && d.stats && Array.isArray(d.stats.tabs)) ? d.stats.tabs : [];
    if (!tabs.length) return "";
    const cells = tabs.reduce((a, t) => a + (t.cells || 0), 0), rows = Math.max(...tabs.map((t) => t.rows || 0)), cols = Math.max(...tabs.map((t) => t.cols || 0));
    if (!d.noLimit && cells < 200000 && cols < 500) return "";
    return `칸 ${cells.toLocaleString("en-US")}개 · ${rows.toLocaleString("en-US")}행 × ${cols.toLocaleString("en-US")}열 - 큰 문서라 느릴 수 있습니다`;
  }

  async function open(opts = {}) {
    const api = opts.api, doc = document;
    if (!doc.getElementById("nd-css")) { const s = doc.createElement("style"); s.id = "nd-css"; s.textContent = CSS; doc.head.appendChild(s); }
    const cfg = await api("GET", "/api/config");
    const kinds = root.NexaKinds.list((cfg.ok && cfg.data && cfg.data.experimental) || []);
    let kind = kinds.some((k) => k.kind === opts.kind) ? opts.kind : kinds[0].kind;
    let imported = null;  // 파일을 가져와 이미 만든 문서(경고를 보이는 중)
    const lists = {}, pick = { deck: "", sheet: "", page: "blank" };  // 종류마다 읽어 둔 템플릿 목록 · 고른 것("" = 빈 문서)
    const SRC = {
      deck: { url: "/api/starters", blank: ["빈 덱", "표지 한 장"], file: [".pptx", "PowerPoint(.pptx)에서 가져오기"], map: (t) => ({ name: t.name, label: t.label, desc: (t.slides ? t.slides + "장 · " : "") + (t.description || "") }) },
      sheet: { url: "/api/sheet-themes", blank: ["빈 시트", "테마 없이 빈 표"], file: [".xlsx,.xlsm", "Excel(.xlsx)에서 가져오기"], map: (t) => ({ name: t.name, label: t.label || t.name, desc: (t.pages || []).map((p) => p.name).filter(Boolean).join(" · ") || "테마" }) },
      page: { url: "/api/page-templates", blank: null, file: [".docx", "Word 문서(.docx)에서 가져오기"], map: (t) => ({ name: t.name, label: t.label, desc: t.desc, group: t.group, groupLabel: t.groupLabel, rec: t.rec, used: t.used }) },
    };
    return new Promise((resolve) => {
      const back = doc.createElement("div"); back.className = "nd-back";
      back.innerHTML = `<div class="nd-box" role="dialog" aria-label="새 덱"><h3>새 덱</h3><div class="nd-kindlabel">유형</div><div class="nd-kinds"></div><div class="nd-body"><label for="ndTitle">제목</label><input type="text" id="ndTitle" maxlength="200" placeholder="새 덱 제목"><div id="ndExtra"></div></div><div class="nd-err" id="ndErr"></div><div class="nd-foot"><button id="ndCancel">취소</button><button id="ndOk" class="primary">만들기</button></div></div>`;
      doc.body.appendChild(back);
      const q = (s) => back.querySelector(s), title = q("#ndTitle");
      const end = (v) => { if (!v && imported) v = imported;  /* 가져온 뒤에는 닫아도 만든 문서로 간다(이미 만들어졌다) */ back.remove(); doc.removeEventListener("keydown", onKey, true); resolve(v); };
      function onKey(e) { if (e.key === "Escape") { e.stopPropagation(); end(null); } else if (e.key === "Enter" && e.target === title) { e.preventDefault(); create(); } }
      doc.addEventListener("keydown", onKey, true);
      function drawKinds() {
        q(".nd-kinds").innerHTML = kinds.map((k) => `<button data-kind="${k.kind}" class="${k.kind === kind ? "on" : ""}"><b>${k.icon} ${esc(k.label)}</b><small>${esc(DESC[k.kind] || "")}</small></button>`).join("");
      }
      async function drawExtra() {
        const box = q("#ndExtra"); box.innerHTML = "";
        title.placeholder = "새 덱 제목";
        const src = SRC[kind], k0 = kind; if (!src) return;
        if (!lists[k0]) { const r = await api("GET", src.url); lists[k0] = (r.ok && Array.isArray(r.data) ? r.data : []).map(src.map); if (kind !== k0) return; }
        const cut = (s) => { s = String(s || ""); return s.length > 64 ? s.slice(0, 62) + "…" : s; };
        let html = `<label>${kind === "sheet" ? "테마" : "템플릿"}</label><div class="nd-tpls">`, group = null;
        if (src.blank) html += `<button class="nd-tpl ${pick[kind] === "" ? "on" : ""}" data-tpl=""><b>${esc(src.blank[0])}</b><small>${esc(src.blank[1])}</small></button>`;
        for (const t of lists[k0]) {
          if (t.rec && group !== "rec") { group = "rec"; html += `<div class="nd-group">자주 쓰는 템플릿</div>`; }
          else if (!t.rec && t.group && group !== t.group) { group = t.group; html += `<div class="nd-group">${esc(t.groupLabel || t.group)}</div>`; }
          html += `<button class="nd-tpl ${t.name === pick[kind] ? "on" : ""}" data-tpl="${esc(t.name)}" title="${esc(t.desc)}"><b>${esc(t.label)}</b><small>${esc(cut(t.desc))}</small>${t.used ? `<span class="rec">${t.used}회</span>` : ""}</button>`;
        }
        html += `</div><p style="margin:8px 0 0"><button type="button" class="nd-tpl" id="ndImport" style="min-height:0;display:inline-block">${esc(src.file[1])}</button><input type="file" id="ndFile" accept="${src.file[0]}" hidden>`;
        if (kind === "sheet" && root.NexaSheetNew) html += ` <button type="button" class="nd-tpl" id="ndMore" style="min-height:0;display:inline-block" title="넣을 페이지 · 문서 정보(과제명·고객사·작성자·버전)까지 고른다">자세히…</button>`;
        html += `</p>`;
        if (kind === "sheet") html += `<label class="nd-nolimit"><input type="checkbox" id="ndNoLimit"${lsGet(NOLIMIT_KEY) === "1" ? " checked" : ""}><span>큰 파일도 전부 가져오기</span></label><small class="nd-nolimit-hint">5,000행 · 200열을 넘는 칸까지 읽습니다. 가져오기와 편집이 느려질 수 있습니다</small>`;
        box.innerHTML = html;
      }
      async function create() {
        if (imported) { end(imported); return; }
        const t = title.value.trim();
        if (!t) { q("#ndErr").textContent = "제목을 적어 주세요"; title.focus(); return; }
        q("#ndOk").disabled = true; if (kind === "deck" && pick.deck) q("#ndErr").textContent = "만드는 중…";
        const body = { action: "create", title: t }; if (kind !== "deck") body.kind = kind;
        if (kind === "deck" && pick.deck) body.starter = pick.deck; else if (kind !== "deck" && pick[kind]) body.theme = pick[kind];
        const r = await api("POST", "/api/decks", body);
        if (!r.ok || !r.data || !r.data.id) { q("#ndErr").textContent = "만들지 못했습니다: " + ((r.data && r.data.error) || r.status); q("#ndOk").disabled = false; return; }
        end({ id: r.data.id, kind, title: t, decks: r.data.decks });  // decks = 만든 뒤의 덱 목록(서버 응답) - 부른 화면이 바로 목록을 갱신하게
      }
      back.addEventListener("mousedown", (e) => { if (e.target === back) end(null); });
      back.addEventListener("click", (e) => {
        const k = e.target.closest("[data-kind]"), tp = e.target.closest("[data-tpl]");
        if (k) { kind = k.dataset.kind; drawKinds(); drawExtra(); title.focus(); }
        else if (tp) { pick[kind] = tp.dataset.tpl; back.querySelectorAll(".nd-tpl[data-tpl]").forEach((x) => x.classList.toggle("on", x === tp)); }
        else if (e.target.id === "ndImport") q("#ndFile").click();
        else if (e.target.id === "ndMore") { end(null); root.NexaSheetNew.open().then((id) => resolve(id ? { id, kind: "sheet" } : null)); }
        else if (e.target.id === "ndReimport") reimport(false);
        else if (e.target.id === "ndCancel") end(null);
        else if (e.target.id === "ndOk") create();
      });
      // 파일 가져오기 - 파일을 고르면 바로 올려 그 종류의 문서를 만든다(제목 칸이 비어 있으면 문서의 제목·파일 이름). .pptx → 슬라이드 · .xlsx/.xlsm → 시트 · .docx → 페이지
      back.addEventListener("change", async (e) => {
        if (e.target.id === "ndNoLimit") { lsSet(NOLIMIT_KEY, e.target.checked ? "1" : "0"); return; }
        if (e.target.id !== "ndFile") return;
        const f = e.target.files[0]; if (!f) return;
        const exts = SRC[kind].file[0].split(",");
        if (!exts.some((x) => f.name.toLowerCase().endsWith(x))) { q("#ndErr").textContent = `${exts.join(" · ")} 파일만 가져올 수 있습니다`; return; }
        q("#ndErr").textContent = "가져오는 중…"; q("#ndOk").disabled = true;
        const data = await new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(String(fr.result).split(",")[1] || ""); fr.onerror = rej; fr.readAsDataURL(f); });
        const body = { action: "import", name: f.name, title: title.value.trim(), data };
        const nl = q("#ndNoLimit"); if (kind === "sheet" && nl && nl.checked) body.noLimit = true;  // 큰 파일도 전부(서버 sheet_import FULL_LIMITS)
        const r = await api("POST", "/api/decks", body);
        if (!r.ok || !r.data || !r.data.id) { q("#ndErr").textContent = "가져오지 못했습니다: " + ((r.data && r.data.error) || r.status); q("#ndOk").disabled = false; return; }
        const done = { id: r.data.id, kind: r.data.kind || kind, title: r.data.title, decks: r.data.decks, warnings: r.data.warnings || [], cut: !!r.data.cut, noLimit: !!r.data.noLimit, stats: r.data.stats || null };
        if (!done.warnings.length && !bigLine(done)) { end(done); return; }
        // 옮기지 못한 것이 있거나 큰 문서면 여기서 알리고 [열기]로 넘어간다 - 한도로 잘렸으면 [제한 없이 다시 가져오기]
        imported = done;
        showImported();
        q("#ndOk").textContent = "열기"; q("#ndOk").disabled = false; q("#ndOk").focus();
      });
      /** 가져온 결과(경고 · 큰 문서 한 줄 · 잘렸으면 다시 가져오기 단추) - 다시 가져온 뒤에도 같은 함수로 고쳐 그린다 */
      function showImported() {
        const d = imported, big = bigLine(d);
        q("#ndErr").innerHTML = (d.warnings.length ? `<b>가져왔습니다.</b> 그대로 옮기지 못한 것:<br>` + d.warnings.slice(0, 12).map((w) => "· " + esc(w)).join("<br>") : `<b>가져왔습니다.</b>`)
          + (big ? `<br><span class="nd-big" id="ndBig">${esc(big)}</span>` : "");
        let rb = q("#ndReimport");
        if (d.cut && d.kind === "sheet" && !rb) { rb = doc.createElement("button"); rb.id = "ndReimport"; rb.type = "button"; rb.textContent = "제한 없이 다시 가져오기"; rb.title = "5,000행 · 200열을 넘는 칸까지 같은 문서로 다시 가져옵니다(가져온 뒤 고치지 않았을 때만)"; q("#ndOk").before(rb); }
        if (rb) rb.hidden = !d.cut;
        try { if (d.cut) root.sessionStorage.setItem(CUT_KEY, d.id); else if (root.sessionStorage.getItem(CUT_KEY) === d.id) root.sessionStorage.removeItem(CUT_KEY); } catch (e) { /* 열린 시트의 띠만 안 뜬다 */ }
      }
      /** 제한 없이 다시 가져오기 - 방금 만든 문서(같은 id)를 서버가 out/import 의 원본으로 다시 만든다(가져온 뒤 고치지 않았을 때만 - 아니면 409 까닭) */
      async function reimport(force) {
        const rb = q("#ndReimport"); if (!imported || !rb) return;
        rb.disabled = true; q("#ndOk").disabled = true;
        const keep = q("#ndErr").innerHTML; q("#ndErr").textContent = "다시 가져오는 중… 큰 파일은 몇 분 걸릴 수 있습니다";
        const r = await api("POST", "/api/decks", force ? { action: "reimport", id: imported.id, noLimit: true, force: true } : { action: "reimport", id: imported.id, noLimit: true });
        rb.disabled = false; q("#ndOk").disabled = false;
        if (!force && r.status === 409 && r.data && r.data.code === "changed") {  // 가져온 뒤 바뀜 - 물어보고 예면 force 로 다시
          q("#ndErr").innerHTML = keep;
          if (await sure(REIMPORT_ASK)) await reimport(true);
          return;
        }
        if (!r.ok || !r.data || !r.data.id) { q("#ndErr").innerHTML = keep + `<br><span id="ndReErr">다시 가져오지 못했습니다: ${esc((r.data && r.data.error) || r.status)}</span>`; return; }
        Object.assign(imported, { warnings: r.data.warnings || [], cut: !!r.data.cut, noLimit: !!r.data.noLimit, stats: r.data.stats || null, decks: r.data.decks || imported.decks });
        showImported(); q("#ndOk").focus();
      }
      drawKinds(); drawExtra(); title.focus();
    });
  }
  /** ☰ 덱 목록 메뉴의 항목(세 편집기 공통 기준) - 덱마다 "유형 기호 + 제목"(시작 덱은 ★ · 슬라이드는 장 수), 맨 아래 "새 덱…"(유형을 고르는 창).
   *  o.decks 덱 목록(/api/decks) · o.id 지금 덱 · o.go(d) 그 덱으로 가기 · o.make() 새 덱 창 열기 */
  function menu(o) {
    const K = root.NexaKinds, list = o.decks || [];
    return [{ h: `덱 ${list.length}개` },
      ...list.map((d) => { const k = K.of(d); return { label: `${d.start ? "★ " : ""}${k.icon} ${d.title || d.id}${k.kind === "deck" && d.slides != null ? ` (${d.slides}장)` : ""}`, on: d.id === o.id, act: () => { if (d.id !== o.id) o.go(d); } }; }),
      "-", { label: "새 덱…", act: () => o.make() }];
  }
  root.NexaNewDoc = { open, menu, bigLine, NOLIMIT_KEY, CUT_KEY };
})(typeof window !== "undefined" ? window : globalThis);
