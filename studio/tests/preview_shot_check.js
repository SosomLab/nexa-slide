// 미리보기를 이미지로 복사(nexa-clip.js shotSize · shotItems · shotCopy) - 화면 없이(가짜 클립보드) 돌린다
//   ① 크기: 선명한 = 100% 크기 · 썸네일 = 보이는 크기(DOMRect · {w, h} · 반올림) · 보이는 크기를 모르면 100%
//   ② 메뉴 항목: 구분선 뒤 두 항목(문구 · 순서) · lead false 면 구분선 없이
//   ③ 복사: 클립보드 없음 알림 · image/png 하나를 Promise 로 넘김 · 만들기 실패 까닭 · 권한 거절(NotAllowedError) 알림 · 만드는 중 알림
// 실행: node studio/tests/preview_shot_check.js
global.window = global;
global.localStorage = { setItem() {}, getItem: () => null };
global.location = { pathname: "/studio/index.html" };
require(require("path").join(__dirname, "..", "nexa-clip.js"));
const C = NexaClip; let fail = 0; const t = (n, c, d) => { console.log((c ? "PASS " : "FAIL ") + n + (c || d === undefined ? "" : " :: " + JSON.stringify(d))); if (!c) fail = 1; };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const F = { w: 1280, h: 720 };

// ① 크기
t("선명한 = 100% 크기", eq(C.shotSize("full", F, { width: 200, height: 112.5 }), { w: 1280, h: 720 }));
t("썸네일 = 보이는 크기(DOMRect · 반올림)", eq(C.shotSize("thumb", F, { width: 200.4, height: 112.6 }), { w: 200, h: 113 }));
t("썸네일 = 보이는 크기({w, h})", eq(C.shotSize("thumb", F, { w: 640, h: 360 }), { w: 640, h: 360 }));
t("썸네일인데 보이는 크기 0 · 없음 = 100%", eq(C.shotSize("thumb", F, { width: 0, height: 0 }), F) && eq(C.shotSize("thumb", F, null), F));
t("크기는 1 이상 정수", eq(C.shotSize("full", { w: 0.2, h: -3 }), { w: 1, h: 1 }));
t("쪽 크기 96dpi - A4 세로 794 × 1123", eq(C.pagePx({ w: 210, h: 297 }), { w: 794, h: 1123 }), C.pagePx({ w: 210, h: 297 }));
t("쪽 크기 96dpi - A4 가로 1123 × 794 · Letter 816 × 1056", eq(C.pagePx({ w: 297, h: 210 }), { w: 1123, h: 794 }) && eq(C.pagePx({ w: 215.9, h: 279.4 }), { w: 816, h: 1056 }));
t("쪽 크기 없음 = 1 × 1", eq(C.pagePx(null), { w: 1, h: 1 }));

// ② 메뉴 항목
const say = []; const o = { make: () => null, full: F, shown: () => ({ width: 200, height: 112.5 }), say: (m) => say.push(m) };
const it = C.shotItems(o);
t("구분선 뒤 두 항목 · 문구 · 순서", it.length === 3 && it[0] === "-" && it[1].label === "선명한 이미지로 복사(100%)" && it[2].label === "썸네일 이미지로 복사(보이는 크기)" && typeof it[1].act === "function", it.map((x) => x.label || x));
t("lead false = 구분선 없이", C.shotItems(o, false).length === 2 && C.shotItems(o, false)[0].label === C.SHOT.full);

(async () => {
  // ③ 클립보드 없음(http 주소 등)
  Object.defineProperty(global, "navigator", { value: {}, configurable: true });
  say.length = 0;
  let r = await C.shotCopy(o, "full");
  t("클립보드 없음 = 알림 · ok false", r.ok === false && /https 또는 localhost/.test(say[0] || ""), [r, say]);

  // 가짜 클립보드 - ClipboardItem 에 Promise 를 넘기면 그대로 기다린다
  const wrote = []; let deny = false;
  global.ClipboardItem = function (x) { this.x = x; };
  Object.defineProperty(global, "navigator", { value: { clipboard: { write: (items) => { wrote.push(items); const p = items[0].x["image/png"]; return Promise.resolve(p).then(() => { if (deny) { const e = new Error("denied"); e.name = "NotAllowedError"; throw e; } }); } } }, configurable: true });

  say.length = 0; wrote.length = 0;
  r = await C.shotCopy({ ...o, make: () => { throw new Error("Chrome/Edge 가 없어 그림을 만들 수 없다"); } }, "full");
  t("쓰기는 image/png 하나 · Promise 로 넘김(사용자 입력 안에서 곧바로)", wrote.length === 1 && eq(Object.keys(wrote[0][0].x), ["image/png"]) && typeof wrote[0][0].x["image/png"].then === "function");
  t("만드는 중 알림 먼저", say[0] === "이미지를 만드는 중…", say);
  t("만들기 실패 = 까닭과 함께", r.ok === false && say[1] === "이미지를 만들지 못했습니다 - Chrome/Edge 가 없어 그림을 만들 수 없다", say);

  say.length = 0;
  r = await C.shotCopy({ ...o, make: () => null }, "thumb");
  t("그림 없음 = 만들기 실패 알림 · 크기는 보이는 크기", r.ok === false && r.w === 200 && r.h === 113 && /^이미지를 만들지 못했습니다 - /.test(say[1] || ""), [r, say]);

  // 그림이 된 경우 - Node 에는 canvas 가 없어 가짜 Image(1280 × 720)로 '같은 크기 = 그대로' 길만 탄다
  global.document = {};
  global.Image = class { set src(v) { this.naturalWidth = 1280; this.naturalHeight = 720; setTimeout(() => this.onload && this.onload(), 0); } };
  URL.createObjectURL = () => "blob:x"; URL.revokeObjectURL = () => {};
  const blob = { size: 10, type: "image/png" };
  say.length = 0; wrote.length = 0;
  r = await C.shotCopy({ ...o, make: () => blob }, "full");
  const got = await wrote[0][0].x["image/png"];
  t("복사 성공 = 1280 × 720 알림 · 그 그림이 클립보드에", r.ok === true && got === blob && say[1] === "이미지를 복사했습니다(1280 × 720)", [r, say]);
  deny = true; say.length = 0;
  r = await C.shotCopy({ ...o, make: () => blob }, "full");
  t("권한 거절 = 권한 알림(만들기 실패가 아님)", r.ok === false && /^클립보드에 쓰지 못했습니다 - 권한이 거절되었습니다/.test(say[1] || ""), say);
  // 서버가 찍는 길(shotFetch) - 저장 실패 · 서버 까닭(Chrome 없음 501) · 보낸 것
  let sent = null;
  global.fetch = (u, init) => { sent = { u, body: JSON.parse(init.body) }; return Promise.resolve({ ok: false, status: 501, headers: { get: () => "application/json" }, json: () => Promise.resolve({ ok: false, error: "Chrome/Edge 가 없어 그림을 만들 수 없다" }) }); };
  let er = null;
  try { await C.shotFetch({ base: "/w/x", body: { deck: "d1", page: 1, box: { x: 0, y: 0, w: 794, h: 1123 }, scale: 1 }, w: 794, h: 1123, flush: () => false }); } catch (e) { er = e; }
  t("저장하지 못하면 찍지 않음", er && er.message === "저장하지 못해 그릴 수 없습니다" && sent === null, er && er.message);
  er = null;
  try { await C.shotFetch({ base: "/w/x", body: { deck: "d1", page: 1, box: { x: 0, y: 0, w: 794, h: 1123 }, scale: 1 }, w: 794, h: 1123, flush: () => true }); } catch (e) { er = e; }
  t("서버 까닭을 그대로 · 주소 = <base>/api/clip-png · 쪽 번호 실어 보냄", er && er.message === "Chrome/Edge 가 없어 그림을 만들 수 없다" && sent.u === "/w/x/api/clip-png" && sent.body.page === 1, [er && er.message, sent]);
  // 서버가 찍기 실패 표식을 읽어 422 + 까닭(shotmark.py · PG-189) - 흰 그림이 아니라 '만들지 못했습니다 - <까닭>' 알림 · 클립보드에 그림이 들어가지 않음
  global.fetch = () => Promise.resolve({ ok: false, status: 422, headers: { get: () => "application/json" }, json: () => Promise.resolve({ ok: false, error: "5쪽이 없습니다(전체 3쪽)" }) });
  deny = false; say.length = 0; wrote.length = 0;
  const pgShot = () => C.shotFetch({ base: "", body: { deck: "d1", page: 4, box: { x: 0, y: 0, w: 794, h: 1123 }, scale: 1 }, w: 794, h: 1123, flush: () => true });
  r = await C.shotCopy({ ...o, make: pgShot }, "full");
  let put = "none"; try { put = await wrote[0][0].x["image/png"]; } catch (e) { put = "rejected"; }
  t("422 까닭 = '이미지를 만들지 못했습니다 - 5쪽이 없습니다(전체 3쪽)' · ok false · 클립보드 쓰기는 거절(그림 없음)",
    r.ok === false && say[1] === "이미지를 만들지 못했습니다 - 5쪽이 없습니다(전체 3쪽)" && put === "rejected", [r, say, put]);
  console.log(fail ? "FAIL" : "ALL PASS");
  process.exit(fail);
})();
