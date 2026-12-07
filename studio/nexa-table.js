// nexa-table.js - 표의 공용 계산(DOM 없음 · 슬라이드 · 시트 · 페이지가 같은 규칙을 쓴다 - PG-134).
//   1단계 = 클립보드로 주고받는 표: 탭 구분 글(엑셀 규칙)과 HTML 표의 칸 배치.
//     tsvField(s)            칸 하나 → 탭·줄바꿈·따옴표가 들었으면 "…" 로 감싸고 " 는 ""
//     toTsv(grid, eol)       글 격자 [[글, …], …] → 탭 구분 글(eol 기본 "\n" · 시트는 "\r\n")
//     parseTsv(text, opt)    탭 구분 글 → 글 격자. 끝의 줄바꿈 하나는 뺀다. opt.pad = 짧은 행을 빈 칸으로 채워 네모로
//                            따옴표 칸 = 칸의 첫 글자가 " 이고 닫는 " 뒤가 탭·줄바꿈·끝일 때만(아니면 글자 그대로 - 엑셀과 같다)
//     layout(tb, opt)        HTML 표(tb.rows[].cells[] · colSpan · rowSpan) → { cells: [{td, r, c, rs, cs}], rows, cols }
//                            합친 칸이 차지한 자리를 건너뛰며 칸마다 격자 자리를 정한다(브라우저와 같은 규칙).
//                            opt.maxCs · opt.maxRs = 상한 · opt.clip = rowspan 이 표 끝을 넘으면 끝까지만
//     toHtml(grid)           글 격자(+ grid.spans [{r, c, rs, cs}]) → <table>(합친 칸은 왼쪽 위에 colspan·rowspan, 덮인 자리는 안 적음)
//   (시험: tests/nexa_table_check.js)
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

  const tsvField = (s) => { s = String(s == null ? "" : s); return /[\t\n"]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const toTsv = (grid, eol) => grid.map((row) => row.map(tsvField).join("\t")).join(eol || "\n");

  function parseTsv(text, opt) {
    let t = String(text == null ? "" : text).replace(/\r\n?/g, "\n"); if (t.endsWith("\n")) t = t.slice(0, -1);
    const rows = [[]]; let i = 0, f = "";
    while (i <= t.length) {
      const ch = t[i];
      if (f === "" && ch === '"') {  // 따옴표 칸
        let j = i + 1, s = "";
        for (;;) { if (j >= t.length) break; if (t[j] === '"') { if (t[j + 1] === '"') { s += '"'; j += 2; continue; } j++; break; } s += t[j++]; }
        if (j >= t.length || t[j] === "\t" || t[j] === "\n") { f = s; i = j; continue; }
        f = t.slice(i, j); i = j; continue;  // 닫는 " 뒤에 글이 이어진다 - 따옴표 칸이 아니다(글자 그대로)
      }
      if (ch === undefined) { rows[rows.length - 1].push(f); break; }
      if (ch === "\t") { rows[rows.length - 1].push(f); f = ""; i++; continue; }
      if (ch === "\n") { rows[rows.length - 1].push(f); f = ""; rows.push([]); i++; continue; }
      f += ch; i++;
    }
    if (!(opt && opt.pad)) return rows;
    const w = Math.max(...rows.map((r) => r.length));
    return rows.map((r) => [...r, ...Array.from({ length: w - r.length }, () => "")]);
  }

  function layout(tb, opt) {
    opt = opt || {};
    const trs = [...tb.rows], taken = [], cells = []; let cols = 0, rows = trs.length;
    trs.forEach((tr, r) => {
      let c = 0;
      for (const td of tr.cells) {
        while (taken[r] && taken[r][c]) c++;
        let cs = Math.max(1, +td.colSpan || 1), rs = Math.max(1, +td.rowSpan || 1);
        if (opt.maxCs) cs = Math.min(cs, opt.maxCs);
        if (opt.maxRs) rs = Math.min(rs, opt.maxRs);
        if (opt.clip) rs = Math.min(rs, trs.length - r);
        for (let i = 0; i < rs; i++) for (let j = 0; j < cs; j++) (taken[r + i] = taken[r + i] || [])[c + j] = true;
        cells.push({ td, r, c, rs, cs });
        cols = Math.max(cols, c + cs); rows = Math.max(rows, r + rs);
        c += cs;
      }
    });
    return { cells, rows, cols };
  }

  function toHtml(grid) {
    const sp = grid.spans || [], at = (i, j) => sp.find((x) => x.r === i && x.c === j), covered = (i, j) => sp.some((x) => i >= x.r && i < x.r + x.rs && j >= x.c && j < x.c + x.cs && !(i === x.r && j === x.c));
    return "<table>" + grid.map((row, i) => "<tr>" + row.map((v, j) => { if (covered(i, j)) return ""; const m = at(i, j); return "<td" + (m && m.cs > 1 ? ` colspan="${m.cs}"` : "") + (m && m.rs > 1 ? ` rowspan="${m.rs}"` : "") + ">" + esc(v).replace(/\n/g, '<br style="mso-data-placement:same-cell">') + "</td>"; }).join("") + "</tr>").join("") + "</table>";
  }  // 칸 안 줄바꿈 - 엑셀이 아래 행으로 나누지 않게(엑셀이 쓰는 표기 · 워드·브라우저에는 그냥 줄바꿈)

  root.NexaTable = { tsvField, toTsv, parseTsv, layout, toHtml };
  if (typeof module !== "undefined" && module.exports) module.exports = root.NexaTable;
})(typeof window !== "undefined" ? window : globalThis);
