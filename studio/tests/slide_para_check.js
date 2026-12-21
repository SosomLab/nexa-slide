// 슬라이드 문단 서식 · 배경 렌더 검사(순수 node - 서버 · 브라우저 없이) - render.js 의 새 필드가 있을 때만 CSS 가 붙고, 없으면 전과 같은지.
//   node studio/tests/slide_para_check.js   → 실패하면 종료 코드 1
//   짝: export_pptx.py --selftest(PPTX 쪽 같은 사례) · check_parity.py(paraSpec ↔ para_spec · bulletRows ↔ bullet_rows · bgSpec ↔ bg_spec)
const path = require("path");
const R = require(path.join(__dirname, "..", "render.js"));
R.setTokens({ colors: { surface: "#FFFFFF", primary: "#002F7B", "on-surface": "#1A1A1A", "on-surface-variant": "#555555" } });
let bad = 0;
const ok = (name, cond) => { console.log((cond ? "  ok   " : "  FAIL ") + name); if (!cond) bad = 1; };
const el = (o) => R.renderElement({ id: "e1", x: 0, y: 0, w: 400, h: 200, ...o }, 1);

// 1. 문단 - 양쪽 맞춤 · 앞/뒤 간격 · 들여쓰기 · 내어쓰기
const base = el({ type: "text", text: "가\n나", size: 20 });
ok("새 필드 없음 - margin · padding-left · text-indent 없음", !/margin-top|margin-bottom|padding-left|text-indent/.test(base.replace(/padding:[^;]*;/g, "")));
const j = el({ type: "text", text: "가\n나", align: "justify", spaceBefore: 6, spaceAfter: 12, indentLeft: 24, indentFirst: -24 });
ok("양쪽 맞춤 text-align:justify(문단마다)", (j.match(/text-align:justify/g) || []).length === 2);
ok("앞 · 뒤 간격 margin-top · margin-bottom - 첫 문단은 앞 간격 0(PowerPoint 가 첫 문단 spcBef 를 그리지 않는다)", (j.match(/;margin-top:6px;margin-bottom:12px;padding-left:24px;text-indent:-24px/g) || []).length === 1
  && (j.match(/text-align:justify;margin-bottom:12px;padding-left:24px;text-indent:-24px/g) || []).length === 1 && j.indexOf("margin-top") > j.indexOf("가<"));
const nw = el({ type: "text", text: "가", wrap: false, indentLeft: 20, indentFirst: 10 });
ok("줄바꿈 없는 글 - 첫 줄 자리(왼쪽 + 첫 줄) = padding-left", /rs-nw[^>]*padding-left:30px/.test(nw));
ok("paraSpec - 내어쓰기는 왼쪽 들여쓰기보다 못 감 · 음수 간격 0", JSON.stringify(R.paraSpec({ indentLeft: 10, indentFirst: -30, spaceBefore: -4 })) === JSON.stringify({ before: 0, after: 0, marL: 10, first: -10 }));

// 2. 글머리 5단계 · 번호 시작 값 · 앞 간격 · 왼쪽 들여쓰기
const b = el({ type: "bullets", marker: "1.", start: 5, spaceBefore: 4, indentLeft: 10, items: [{ text: "a", sub: [{ text: "b", sub: [{ text: "c", sub: [{ text: "d", sub: ["e", { text: "f", sub: ["g"] }] }] }] }] }, "h"] });
const glyphs = [...b.matchAll(/class="rs-bu"[^>]*>([^<]*)</g)].map((m) => m[1]);
ok("수준별 글머리 5. – ● – » » » 6.(6단계 이상은 5단계)", JSON.stringify(glyphs) === JSON.stringify(["5.", "–", "●", "–", "»", "»", "»", "6."]));
const pads = [...b.matchAll(/class="rs-p" style="[^"]*padding-left:([\d.]+)px/g)].map((m) => +m[1]);
ok("수준별 글 시작(marL + indentLeft 10)", JSON.stringify(pads) === JSON.stringify([38, 58, 82, 106, 130, 130, 130, 38]));
ok("문단 앞 간격 margin-top(둘째 행부터 - 첫 행은 0)", (b.match(/;margin-top:4px/g) || []).length === 7);
const rows = R.bulletRows({ items: [{ text: "a", sub: [{ text: "b", sub: ["c"] }, "d"] }, "e"] });
ok("뒤 간격 - 다음 행이 하위면 subGap(6) 아니면 gap(14)", JSON.stringify(rows.map((r) => [r[1], r[2]])) === JSON.stringify([[0, 6], [1, 6], [2, 6], [1, 14], [0, 14]]));
const old = el({ type: "bullets", items: ["가", { text: "나", sub: ["나-1"] }] });
ok("2단계 덱은 전과 같은 글머리 · 여백(● 60% · – 100% · 28 · 48)", /font-size:60%[^>]*>●</.test(old) && /font-size:100%[^>]*>–</.test(old) && !/margin-top/.test(old)
  && JSON.stringify([...old.matchAll(/class="rs-p" style="[^"]*padding-left:([\d.]+)px/g)].map((m) => +m[1])) === JSON.stringify([28, 28, 48]));

// 3. 슬라이드 배경 - 글자(전과 같음) · 그라데이션 · 그림(cover) · 썸네일 · 발표 · 인쇄는 모두 renderSlide 를 쓴다
const sl = (bg) => R.renderSlide({ id: "s1", ...(bg === undefined ? {} : { bg }), elements: [] }, 1);
ok("배경 없음 · 토큰 · #hex = 전과 같은 단색", sl().includes('style="background:#FFFFFF"') && sl("primary").includes('style="background:#002F7B"') && sl("#123456").includes('style="background:#123456"'));
ok("배경 그라데이션 = linear-gradient(PPT 90 = 위→아래 = CSS 180deg)", sl({ gradient: { angle: 90, stops: ["surface", "primary"] } }).includes("background:linear-gradient(180deg, #FFFFFF 0%, #002F7B 100%)"));
globalThis.RENDER_BASE = "/ws/";
ok("배경 그림 = 밑색 위 cover(작업 공간 기준 경로)", sl({ image: "assets/images/it's.png" }).includes("background:#FFFFFF url('/ws/assets/images/it%27s.png') center / cover no-repeat"));
ok("배경 단색 + 투명도 = rgba", sl({ color: "primary", alpha: 0.5 }).includes("background:rgba(0,47,123,0.5)"));
ok("bgSpec - 빈 그림 · 잘못된 값은 surface", R.bgSpec({ image: " " }).color === "#FFFFFF" && R.bgSpec([1]).color === "#FFFFFF");

// 4. 글자 단위 크기 [[sz:px|글]] - run 에 font-size px · 첨자는 그 크기의 65% · 표기 없는 글은 전과 같음
const z = el({ type: "text", text: "a[[sz:32|b]][[s1,bg:s2,sz:30|c^{2}]]" });
ok("글자 단위 크기 font-size px", /font-weight:400;font-size:32px">b</.test(z) && /;font-size:19.5px;line-height:0;position:relative;top:-0.45em[^>]*>2</.test(z));
ok("크기 표기 없는 글은 run 에 font-size 없음", !/<span style="[^"]*font-size/.test(el({ type: "text", text: "a **b** ^{c}" }).replace(/font-size:65%/g, "")));

process.exit(bad);
