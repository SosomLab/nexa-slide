/* nexa-zoom.js - 확대·축소 조작의 공용 기준(슬라이드 · 시트 · 페이지가 같은 함수를 쓴다 - PG-013).
 *
 * 화면마다 달랐던 것을 하나로: Ctrl+휠(마우스 자리를 기준으로 한 번에 1.1배) · Ctrl+= / Ctrl+−(한 번에 1.15배) · Ctrl+0(맞춤 - 없는 화면은 100%) · Ctrl+1(100%).
 * 배율을 실제로 거는 방법(transform · CSS zoom · 다시 그리기 · 기억)과 범위는 화면이 정한다 - 여기는 "어떤 입력이 배율을 얼마나 바꾸는가".
 *
 *   NexaZoom.bind({
 *     host,                    Ctrl+휠을 받을 요소(스크롤 영역)
 *     get: () => 배율,          지금 배율(1 = 100%)
 *     set: (z, anchor) => {},   새 배율을 건다. anchor = {x, y}(host 왼쪽 위 기준 화면 px - 휠일 때) | null(단추·키)
 *     fit: () => {},            맞춤(Ctrl+0). 없으면 100%
 *     keys: true|false          Ctrl+= · − · 0 · 1 을 받는가(기본 true). 시트는 false - Ctrl+− · Ctrl++ 가 행·열 지우기·넣기(엑셀과 같다)
 *   }) → 끊는 함수
 *   NexaZoom.step(z, dir)       단추·키의 한 걸음(dir 1 = 키움 · -1 = 줄임) - 1.15배
 *   NexaZoom.STEP · NexaZoom.WHEEL
 */
(function (root) {
  "use strict";
  const STEP = 1.15, WHEEL = 1.1;
  const step = (z, dir) => (dir > 0 ? z * STEP : z / STEP);
  function bind(o) {
    const doc = root.document;
    const wheel = (e) => {
      if (!(e.ctrlKey || e.metaKey)) return;
      e.preventDefault();  // 브라우저의 쪽 전체 확대를 막는다
      const r = o.host.getBoundingClientRect();
      o.set(o.get() * (e.deltaY < 0 ? WHEEL : 1 / WHEEL), { x: e.clientX - r.left, y: e.clientY - r.top });
    };
    const key = (e) => {
      if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
      const k = e.key;
      if (k === "=" || k === "+") { e.preventDefault(); o.set(step(o.get(), 1), null); }
      else if (k === "-" || k === "_") { e.preventDefault(); o.set(step(o.get(), -1), null); }
      else if (k === "0") { e.preventDefault(); if (o.fit) o.fit(); else o.set(1, null); }
      else if (k === "1") { e.preventDefault(); o.set(1, null); }
    };
    if (o.host) o.host.addEventListener("wheel", wheel, { passive: false });
    if (o.keys !== false) doc.addEventListener("keydown", key);
    return () => { if (o.host) o.host.removeEventListener("wheel", wheel); doc.removeEventListener("keydown", key); };
  }
  root.NexaZoom = { bind, step, STEP, WHEEL };
})(typeof window !== "undefined" ? window : globalThis);
