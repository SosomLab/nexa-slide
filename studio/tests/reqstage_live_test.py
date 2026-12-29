# -*- coding: utf-8 -*-
"""요청 수명 주기 동작 시험 - 실제 서버 · 감시 · 도구(request_status · engine_request) · 헤드리스 Chrome 을 함께 돌려 화면의 단계 줄(nexa-reqstage)을 본다.
    python studio/tests/reqstage_live_test.py
smoke.js 시나리오로 하지 않는 까닭: 화면을 연 채 밖에서 도구로 상태를 바꾸고 감시를 끊었다 거는 것이 시험 내용이라 파이썬이 단계마다 페이지를 몬다(cdp_bridge.js).
  작업 공간(5667) ① 후속 입력칸의 글 · 커서 · 포커스가 밖의 상태 변경 뒤에도 남는다 ② 진행 메모 → 단계 줄만 바뀐다(카드 노드는 그대로)
    ③ [다시 열기] → reopenedAt · 전달 신호로 감시가 바로(조용함 3초 대기 없이) 내보낸다 · 소요는 다시 연 때부터 ④ 되물음 → 답을 기다리는 중 → 후속 요청을 보내면 사라진다
    ⑤ 감시를 끊고 다시 걸어도 deliveredAt 유지 · 다시 한 번만 내보냄 ⑦ 세 편집기 카드의 단계 줄 · 1초 타이머가 단계 줄 밖을 건드리지 않음 · 영어 · 콘솔 오류 없음
    ⑧ 도구 신호(live.act)는 흐린 줄 · 세션이 적은 글이 먼저 ⑨ 엔진 요청으로 넘긴 것은 '엔진 반영 대기' ⑩ 글을 고치면 다시 전달 ⑪ 이어 남긴 요청은 한 묶음
  허브(격리 5799) ⑥ 시작 페이지 카드 · /engine 목록의 진행 글 · 막대 · 저절로 갱신 · 수동 세션 줄 '처리 중 n건'"""
import datetime as dt
import http.cookiejar
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나(고정 포트 5667 · 5799 · Chrome)
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
import tmpfiles  # noqa: E402
import page_doc  # noqa: E402
import reqlive  # noqa: E402
import srvwait  # noqa: E402

PORT, HUB_PORT, CDP_PORT = 5667, 5799, 9347
B, H = f"http://127.0.0.1:{PORT}", f"http://127.0.0.1:{HUB_PORT}"
FAILS = []


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:700], flush=True)
    if not cond:
        FAILS.append(name)
    return bool(cond)


def ago(sec):
    return (dt.datetime.now() - dt.timedelta(seconds=sec)).isoformat(timespec="seconds")


def until(f, sec=8.0, every=0.2):
    """참인 값이 나올 때까지 - (값, 걸린 초). 시간이 지나면 마지막 값."""
    t0 = time.time()
    while True:
        v = f()
        if v or time.time() - t0 > sec:
            return v, time.time() - t0
        time.sleep(every)


class Page:
    """cdp_bridge.js 로 모는 헤드리스 Chrome 탭 하나."""

    def __init__(self, prof):
        self.p = subprocess.Popen(["node", str(HERE / "cdp_bridge.js"), str(prof), str(CDP_PORT)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        first = json.loads(self.p.stdout.readline() or '{"error": "다리가 바로 끝났다"}')
        if not first.get("ready"):
            self.close()
            raise RuntimeError(f"Chrome 을 띄우지 못했다: {first.get('error')}")
        self.n = 0

    def send(self, method, params=None):
        self.n += 1
        self.p.stdin.write(json.dumps({"id": self.n, "method": method, "params": params or {}}) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("CDP 다리가 끝났다")
        return json.loads(line)

    def ev(self, js):
        r = self.send("Runtime.evaluate", {"expression": "(async () => { %s\n})()" % js, "awaitPromise": True, "returnByValue": True})
        res = r.get("result") or {}
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            raise RuntimeError("페이지 오류: " + str((d.get("exception") or {}).get("description") or d.get("text"))[:400])
        return (res.get("result") or {}).get("value")

    def nav(self, url, ready):
        self.ev("window.__old = 1;")
        self.send("Page.navigate", {"url": url})

        def ok():
            try:
                return self.ev(f"return !window.__old && document.readyState === 'complete' && !!({ready});")
            except RuntimeError:
                return False
        if not until(ok, 30)[0]:
            why = self.ev("return [location.href, document.readyState, (document.body || { dataset: {} }).dataset.ready, window.__old, document.body && document.body.innerText.slice(0, 200)].join(' | ');")
            raise RuntimeError(f"페이지가 준비되지 않았다: {url} · {why} · {self.errors()}")

    def key(self, key, code, vk):
        for t in ("keyDown", "keyUp"):
            self.send("Input.dispatchKeyEvent", {"type": t, "key": key, "code": code, "windowsVirtualKeyCode": vk, **({"text": "\r"} if key == "Enter" and t == "keyDown" else {})})

    def errors(self):
        return (self.send("bridge.errors").get("result") or {}).get("errors") or []

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(15)
        except (OSError, subprocess.TimeoutExpired):
            self.p.kill()


class Watch:
    """감시 하나(하위 프로세스) - 내보낸 JSON 줄을 받은 시각과 함께 모은다."""

    def __init__(self, script, env, cwd, *args):
        self.p = subprocess.Popen([sys.executable, str(STUDIO / script), "--stream", "--label", "시험 감시", *args], env=env, cwd=str(cwd),
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        self.rows = []
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for l in self.p.stdout:
            try:
                self.rows.append((time.time(), json.loads(l)))
            except ValueError:
                self.rows.append((time.time(), {"event": "text", "line": l.strip()}))

    def sent(self, rid):
        """그 요청이 든 묶음 [(시각, 이유)]"""
        return [(t, e.get("reason")) for t, e in self.rows if e.get("event") == "requests" and any(x.get("id") == rid for x in e["items"])]

    def stop(self):
        if self.p.poll() is None:
            self.p.kill()
        self.p.wait(10)


# 카드 하나의 단계 줄 - {st: 단계, head, sub, bar, n, dots: [글], title}
CARD = """const C = (rid) => { const c = document.querySelector(`#reqList .req[data-rid="${rid}"]`), s = c && c.querySelector(":scope > .nxst"); if (!s) return null;
  const t = (q) => { const e = s.querySelector(q); return e ? e.textContent : ""; };
  return { st: [...s.classList].find((x) => x.startsWith("s-")), head: t(".nxst-now > b"), sub: t(".nxst-sub"), bar: s.querySelector(".nxst-bar > i") ? s.querySelector(".nxst-bar > i").style.width : "", n: t(".nxst-n"), act: !!s.querySelector(".nxst-sub.act") && Number(getComputedStyle(s.querySelector(".nxst-sub.act")).opacity) < 1,
    dots: [...s.querySelectorAll(".nxst-p")].map((p) => p.classList[1] + ":" + p.querySelector("span").textContent) }; };"""

DECKS = {
    "rldeck": {"title": "단계 슬라이드", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "text", "x": 60, "y": 60, "w": 500, "h": 80, "text": "제목", "size": 28}]}]},
    "rlsheet": {"title": "단계 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "가", "cells": {"A1": "값", "B1": 1}}]},
    "rlpage": page_doc.normalize({"id": "rlpage", "title": "단계 페이지", "kind": "page", "blocks": [{"id": "b01", "type": "p", "runs": [{"t": "본문"}]}]}),
}
EDITORS = {
    "rldeck": ("슬라이드", f"{B}/studio/#rldeck/1", "document.querySelector('[data-tab=reqs]').click();"),
    "rlsheet": ("시트", f"{B}/studio/sheet.html?deck=rlsheet", "document.querySelector('[data-stab=reqs]').click();"),
    "rlpage": ("페이지", f"{B}/studio/page.html?deck=rlpage", "document.querySelector('[data-stab=reqs]').click();"),
}
# 요청 id 꼬리 - 덱마다 다르게(실제 id 는 밀리초 시각이라 겹치지 않는다. 감시는 id 만으로 보낸 것을 기억해 겹치면 거듭 내보낸다)
TAIL = {"rldeck": "", "rlsheet": "_s", "rlpage": "_p"}
READY = "document.body && document.body.dataset.ready === '1' && document.querySelector('#reqList')"


class Ws:
    def __init__(self, root, env):
        self.dir, self.env = root / "projects" / "요청단계" / "slides", env

    def make(self):
        r = subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(self.dir.parent), "--title", "요청단계", "--port", str(PORT)], env=self.env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if not (self.dir / "nexa-slide.json").is_file():
            raise RuntimeError("작업 공간을 만들지 못했다: " + (r.stdout + r.stderr)[-400:])
        (self.dir / "decks").mkdir(exist_ok=True)
        for k, v in DECKS.items():
            (self.dir / "decks" / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
            where = {"rldeck": "s1", "rlsheet": "t01"}.get(k)
            base = {"slide": where, "element": None, "reply": "", "created": ago(7200), "sentAt": ago(7200)}
            (self.dir / "decks" / f"{k}.requests.json").write_text(json.dumps([
                {**base, "id": "q_open" + TAIL[k], "status": "open", "text": "대기 요청"},
                {**base, "id": "q_work" + TAIL[k], "status": "open", "text": "처리할 요청"},
                {**base, "id": "q_eng" + TAIL[k], "status": "open", "text": "엔진 기능이 있어야 하는 요청", "engineRequest": 7},
                {**base, "id": "q_done" + TAIL[k], "status": "done", "text": "끝난 요청", "reply": "했습니다", "updated": ago(3600), "deliveredAt": ago(7000), "deliveredTo": {"kind": "web", "label": "web:claude"},
                 "startedAt": ago(6900), "doneAt": ago(3600)}], ensure_ascii=False), encoding="utf-8")

    def reqs(self, deck="rldeck"):
        with urllib.request.urlopen(f"{B}/api/requests/{deck}", timeout=20) as r:
            return {x["id"]: x for x in json.loads(r.read())}

    def post(self, body, deck="rldeck"):
        with urllib.request.urlopen(urllib.request.Request(f"{B}/api/requests/{deck}", data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json", "Origin": B}), timeout=20) as r:
            return json.loads(r.read())

    def rs(self, *a):
        """세션이 부르는 도구 - request_status.py"""
        r = subprocess.run([sys.executable, str(STUDIO / "request_status.py"), *a], env=self.env, cwd=str(self.dir), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if r.returncode:
            check(f"request_status {' '.join(a)[:60]}", False, r.stdout + r.stderr)


def editors(ws, pg):
    """⑦ 세 편집기 - 단계 줄 · 1초 타이머 · 콘솔 오류"""
    for deck, (ko, url, tab) in EDITORS.items():
        ids = [f"q_{x}{TAIL[deck]}" for x in ("open", "work", "done")]
        ws.rs(deck, ids[1], "working")
        pg.nav(url, READY)
        pg.ev(tab)
        got, _ = until(lambda: pg.ev(CARD + f"const r = {json.dumps(ids)}.map(C); return r.every(Boolean) ? r : null;"), 10)
        # 첫 그리기는 세션 상태를 받기 전일 수 있다(그동안은 '전달 대기' - 모르는 것을 '세션 없음'이라 쓰지 않는다) - 상태가 온 뒤부터 본다
        got = got and (until(lambda: pg.ev(CARD + f"const r = {json.dumps(ids)}.map(C); return r.every(Boolean) && r[0].head.startsWith('세션 없음') ? r : null;"), 10)[0] or got)
        if not check(f"⑦ {ko} - 카드 셋에 단계 줄", got, pg.ev("return document.querySelector('#reqList').innerHTML.slice(0, 500);")):
            continue
        o, w, d = got
        check(f"⑦ {ko} - 대기: 세션 없음 · 연결되면 전달됩니다", o["st"] == "s-received" and o["head"] == "세션 없음 · 연결되면 전달됩니다" and o["dots"] == ["now:접수", "todo:전달", "todo:착수", "todo:완료"], o)
        check(f"⑦ {ko} - 처리 중 n초(착수가 지금 단계)", w["st"] == "s-working" and w["head"].startswith("처리 중 ") and w["dots"][2] == "now:착수" and w["dots"][3] == "todo:완료", w)
        check(f"⑦ {ko} - 완료: 접수 → 완료 1시간", d["st"] == "s-done" and d["head"].startswith("접수 → 완료 1시간") and all(x.startswith("done:") for x in d["dots"]), d)
        r = pg.ev(CARD + f"const W = '{ids[1]}';" + """const L = document.querySelector('#reqList'), nodes = [...L.querySelectorAll('*')], a = C(W).head, out = [];
          const mo = new MutationObserver((ms) => { for (const m of ms) { const e = m.target.nodeType === 1 ? m.target : m.target.parentElement; if (!e || !e.closest('[data-since]')) out.push(m.type + ' ' + (e ? e.className || e.id : '?')); } });
          mo.observe(L, { childList: true, subtree: true, characterData: true, attributes: true });
          await new Promise((r) => setTimeout(r, 3300)); mo.disconnect();
          const now = [...L.querySelectorAll('*')];
          return { a, b: C(W).head, same: now.length === nodes.length && now.every((n, i) => n === nodes[i]), out: out.slice(0, 5) };""")
        check(f"⑦ {ko} - 3초 뒤 경과가 흐르고 카드 노드는 모두 그대로 · 단계 줄 밖 변경 0", r["a"] != r["b"] and r["b"].startswith("처리 중 ") and r["same"] and not r["out"], r)
        errs = pg.errors()
        check(f"⑦ {ko} - 콘솔 오류 없음", not errs, errs)
        ws.rs(deck, ids[1], "open")


def slide_flow(ws, pg):
    _ko, url, tab = EDITORS["rldeck"]
    pg.nav(url, READY)
    pg.ev(tab)
    until(lambda: pg.ev(CARD + "return C('q_open');"), 10)

    # ① 후속 입력칸
    pg.ev("document.querySelector('#reqList .req[data-rid=q_work] [data-fu]').click(); await new Promise((r) => setTimeout(r, 200));")
    pg.send("Input.insertText", {"text": "이어서 묻는 글입니다"})
    pg.ev("document.querySelector('#fuText').setSelectionRange(3, 5);")
    ws.rs("rldeck", "q_work", "working")
    v, _ = until(lambda: pg.ev(CARD + "return (C('q_work') || {}).st === 's-working';"), 8)
    s = pg.ev("const t = document.querySelector('#fuText'); return t && { v: t.value, a: t.selectionStart, b: t.selectionEnd, f: document.activeElement === t };")
    check("① 후속 입력칸을 치는 중 상태가 working 으로 → 글 · 커서(3~5) · 포커스 유지", v and s == {"v": "이어서 묻는 글입니다", "a": 3, "b": 5, "f": True}, {"working": v, "input": s})

    # ② 진행 메모 - 입력칸이 열린 채
    pg.ev("window.__n = [...document.querySelectorAll('#reqList .req, #reqList .req > :not(.nxst), #fuText')];")
    ws.rs("rldeck", "q_work", "--progress", "2/3 · 검사 중")
    c, sec = until(lambda: pg.ev(CARD + "const c = C('q_work'); return c && c.sub ? c : null;"), 8)
    check("② 진행 메모 → 단계 줄에 '검사 중' · 2/3 · 막대 67%", c and c["sub"] == "검사 중" and c["n"] == "2/3" and c["bar"] == "67%", c)
    same = pg.ev("const n = [...document.querySelectorAll('#reqList .req, #reqList .req > :not(.nxst), #fuText')]; return n.length === window.__n.length && n.every((x, i) => x === window.__n[i]) && document.querySelector('#fuText').value;")
    check(f"②   다시 그리지 않음 - 카드 · 단계 줄 밖 노드 · 입력칸이 그대로({sec:.1f}초)", same == "이어서 묻는 글입니다", same)
    pg.ev("document.querySelector('[data-fucancel]').click();")
    ws.rs("rldeck", "q_work", "done", "--reply", "끝")
    c, _ = until(lambda: pg.ev(CARD + "const c = C('q_work'); return c && c.st === 's-done' ? c : null;"), 8)
    check("②   완료되면 진행 글이 사라진다", c and not c["sub"] and not c["n"], c)


def signals(ws, pg, w):
    """3단계 - 도구 신호(live.act) · 엔진 반영 대기 · 글 고침 → 다시 전달 · 이어 남긴 요청은 한 묶음(감시가 떠 있는 동안)"""
    def card(rid, cond):
        return until(lambda: pg.ev(CARD + f"const c = C('{rid}'); return c && ({cond}) ? c : null;"), 8)[0]
    ws.rs("rldeck", "q_work", "working")
    reqlive.set_act(ws.dir / "out" / ".studio" / "live.json", ["rldeck/q_work"], "Bash", "node smoke.js a.json")  # 웹 세션(wsession.ActWriter)이 적는 것과 같은 길
    c = card("q_work", "c.sub")
    check("⑧ 도구 신호만 있으면 흐린 줄로 '도구 · 요약'", c and c["act"] and c["sub"] == "Bash · node smoke.js a.json", c or pg.ev(CARD + "return C('q_work');"))
    ws.rs("rldeck", "q_work", "--progress", "1/2 · 표 고치는 중")
    c = card("q_work", "c.n")
    kept = (ws.reqs()["q_work"].get("live") or {}).get("act")
    check("⑧   세션이 적은 글이 있으면 그것이 먼저(도구 신호는 남아 있다)", c and not c["act"] and c["sub"] == "표 고치는 중" and kept and kept["name"] == "Bash", {"card": c, "act": kept})

    ws.rs("rldeck", "q_eng", "open", "--reply", "엔진 요청 #7 로 넘겼습니다")
    c = card("q_eng", "c.st === 's-engine'")
    check("⑨ 엔진 요청으로 넘긴 것은 '엔진 반영 대기 · 서버 작업 #7'(답을 기다리는 중이 아니다)", c and c["head"] == "엔진 반영 대기 · 서버 작업 #7", c or pg.ev(CARD + "return C('q_eng');"))

    rid = ws.post({"action": "add", "slide": "s1", "text": "고칠 글"})[-1]["id"]
    at, _ = until(lambda: ws.reqs()[rid].get("deliveredAt"), 12)
    time.sleep(1.1)  # 시각은 초 단위
    x = next(q for q in ws.post({"action": "update", "id": rid, "text": "고친 글"}) if q["id"] == rid)
    check("⑩ 대기 중 요청의 글을 고치면 전달 표시가 지워진다", at and x["text"] == "고친 글" and not x.get("deliveredAt") and not x.get("deliveredTo"), {"at": at, "x": x})
    at2, _ = until(lambda: ws.reqs()[rid].get("deliveredAt"), 12)
    check("⑩   다시 전달되고 새 시각이 찍힌다(모두 두 번 내보냄)", at2 and at and at2 > at and len(w.sent(rid)) == 2, {"at": [at, at2], "sent": w.sent(rid)})

    a = ws.post({"action": "add", "slide": "s1", "text": "이어 남긴 첫째"})[-1]["id"]
    time.sleep(1)
    b = ws.post({"action": "add", "slide": "s1", "text": "이어 남긴 둘째"})[-1]["id"]
    t0 = time.time()
    until(lambda: w.sent(b), 12, 0.1)
    time.sleep(4)  # 따로 한 번 더 나가지 않는지
    sa, sb = w.sent(a), w.sent(b)
    check("⑪ 1초 간격으로 남긴 두 요청은 한 묶음(quiet)으로 한 번만", len(sa) == 1 and sa == sb and sa[0][1] == "quiet" and 2.5 < sa[0][0] - t0 < 7, {"a": sa, "b": sb, "t0": t0})


def watch_flow(ws, pg):
    w = Watch("watch_requests.py", ws.env, ws.dir)
    try:
        got, _ = until(lambda: w.sent("q_open"), 25)
        check("⑤ 첫 감시 - 대기 요청을 내보냄", got, w.rows[-3:])
        at, _ = until(lambda: ws.reqs()["q_open"].get("deliveredAt"), 6)
        c, _ = until(lambda: pg.ev(CARD + "const c = C('q_open'); return c && c.st === 's-delivered' ? c : null;"), 8)
        check("⑤   deliveredAt · 화면 '전달됨 · 시험 감시가 읽는 중'", at and c and c["head"].startswith("전달됨 · 시험 감시가 읽는 중"), {"at": at, "card": c})

        # ③ 다시 열기 - 감시가 떠 있을 때
        until(lambda: pg.ev("return !!document.querySelector('#reqList .req[data-rid=q_done] [data-rs=open]');"), 5)
        t0 = time.time()
        pg.ev("document.querySelector('#reqList .req[data-rid=q_done] [data-rs=open]').click();")
        got, _ = until(lambda: w.sent("q_done"), 15, 0.1)
        sec = got[0][0] - t0 if got else None
        check("③ [다시 열기] → 감시가 신호(flush)로 바로 내보냄(5초 안 · 이유 = flush, 조용함 대기가 아니다)", got and got[0][1] == "flush" and sec < 5, {"sent": got, "sec": sec})
        x = ws.reqs()["q_done"]
        check("③   reopenedAt 이 찍히고 앞 차례의 startedAt · doneAt 은 지워짐", x.get("reopenedAt") and x["status"] == "open" and not x.get("startedAt") and not x.get("doneAt"), x)
        ws.rs("rldeck", "q_done", "working")
        time.sleep(1.1)
        ws.rs("rldeck", "q_done", "done", "--reply", "다시 했습니다")
        c, _ = until(lambda: pg.ev(CARD + "const c = C('q_done'); return c && c.st === 's-done' ? c : null;"), 8)
        check("③   소요는 다시 연 때부터('접수 → 완료 n초' - 2시간 전 접수가 아니다)", c and re.fullmatch(r"접수 → 완료 \d+초", c["head"]), c)

        # ⑤ 끊었다 다시
        w.stop()
        off, _ = until(lambda: pg.ev("const v = await (await fetch('/api/session')).json(); return !v.connected;"), 15, 0.5)
        check("⑤   감시를 끊으면 연결 없음", off)
        w = Watch("watch_requests.py", ws.env, ws.dir)
        got, _ = until(lambda: w.sent("q_open"), 25)
        time.sleep(6)  # 조용함 기준(3초)보다 길게 - 전달 표시가 또 한 번의 전송을 부르지 않는지
        n, at2 = w.sent("q_open"), ws.reqs()["q_open"].get("deliveredAt")
        check("⑤   다시 건 감시는 한 번만 내보냄 · deliveredAt 은 첫 전달 그대로", len(n) == 1 and at and at2 == at, {"sent": n, "at": [at, at2]})

        # ④ 되물음
        ws.rs("rldeck", "q_open", "open", "--reply", "어느 쪽으로 할까요?")
        c, _ = until(lambda: pg.ev(CARD + "const c = C('q_open'); return c && c.st === 's-asked' ? c : null;"), 8)
        check("④ 되물음 → '답을 기다리는 중'", c and c["head"] == "답을 기다리는 중", c or pg.ev(CARD + "return C('q_open');"))
        pg.ev("document.querySelector('#reqList .req[data-rid=q_open] [data-fu]').click(); await new Promise((r) => setTimeout(r, 200));")
        pg.send("Input.insertText", {"text": "왼쪽으로 해 주세요"})
        pg.key("Enter", "Enter", 13)
        c, _ = until(lambda: pg.ev(CARD + "const c = C('q_open'); return c && c.st !== 's-asked' && document.querySelectorAll('#reqList .req.fu').length ? c : null;"), 10)
        x = ws.reqs()
        kid = [q for q in x.values() if q.get("parent") == "q_open"]
        check("④   후속 요청을 보내면 사라짐 · askedAt 지움 · 입력칸 닫힘", c and "답을 기다리는" not in c["head"] and not x["q_open"].get("askedAt") and len(kid) == 1 and kid[0]["text"] == "왼쪽으로 해 주세요"
              and not pg.ev("return !!document.querySelector('#fuText');"), {"card": c, "kid": kid})
        signals(ws, pg, w)
        errs = pg.errors()
        check("슬라이드 흐름 전체 - 콘솔 오류 없음", not errs, errs)

        # ⑦ 영어 - 감시가 떠 있어 '전달됨' 까지
        ws.rs("rldeck", "q_work", "working")
        ws.rs("rldeck", "q_work", "--progress", "1/4 · step")
        pg.nav(f"{B}/studio/?lang=en#rldeck/1", READY)
        pg.ev(EDITORS["rldeck"][2])
        en, _ = until(lambda: pg.ev(CARD + "const a = C('q_work'), b = C('q_open'), d = C('q_done'); return a && b && d && a.sub ? { a, b, d } : null;"), 10)
        time.sleep(2.5)  # 타이머가 한국어로 다시 쓴 뒤에도 번역이 남는지
        en = pg.ev(CARD + "return { a: C('q_work'), b: C('q_open'), d: C('q_done'), sig: (document.querySelector('#reqList .nxst-sig') || {}).textContent };") if en else None
        ko_left = [t for k in ("a", "b", "d") for t in [en[k]["head"].replace("시험 감시", ""), *en[k]["dots"]] if re.search("[가-힣]", t)] if en else ["카드 없음"]
        check("⑦ 영어 화면 - Received · Delivered · Started · Working · Last signal(한글 없음)", en and not ko_left and en["a"]["dots"][0] == "done:Received" and en["a"]["head"].startswith("Working ")
              and "Last signal" in (en["sig"] or ""), {"left": ko_left, "en": en})
        errs = pg.errors()
        check("⑦ 영어 화면 - 콘솔 오류 없음", not errs, errs)
        pg.ev("localStorage.removeItem('nexa-lang');")
    finally:
        w.stop()


def workspace(root, pg):
    env = {**os.environ, "NEXA_SLIDE_USER_DIR": str(root / "user"), "NEXA_SLIDE_PROJECTS": str(root / "projects"), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(root / "projects" / "요청단계" / "slides"), "NEXA_SLIDE_NO_OFFICE": "1"}
    ws = Ws(root, env)
    ws.make()
    srvwait.must_free(PORT)
    srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(ws.dir), "--port", str(PORT)], env=env, cwd=str(ws.dir), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        srvwait.must_up(srv, B + "/api/decks", 60)
        editors(ws, pg)
        slide_flow(ws, pg)
        watch_flow(ws, pg)
    finally:
        srv.terminate()
        srv.wait(10)


def hub(root, pg):
    user = root / "user-hub"
    user.mkdir()
    env = {**os.environ, "NEXA_SLIDE_USER_DIR": str(user), "NEXA_SLIDE_PROJECTS": str(root / "projects"), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_TEST_NO_ENGINE_START": "1"}
    env.pop("NEXA_SLIDE_WORKSPACE", None)
    (user / "settings.json").write_text(json.dumps({"hubPort": HUB_PORT, "hubProxy": True, "engine": str(STUDIO.parent)}), encoding="utf-8")

    def run(script, *a):
        r = subprocess.run([sys.executable, str(STUDIO / script), *a], env=env, cwd=str(user), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        return r.returncode, (r.stdout + r.stderr).strip()
    srvwait.must_free(HUB_PORT)
    w = None
    try:
        print("  ", run("service.py", "start")[1][-160:])
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

        def post(url, body):
            with op.open(urllib.request.Request(H + url, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json", "Origin": H, "Accept": "application/json"}), timeout=60) as r:
                return json.loads(r.read())
        post("/api/auth/setup", {"id": "admin", "password": "rl-test-pass-1"})
        for t in ("진행할 요청", "기다릴 요청"):
            post("/api/engine/requests", {"action": "add", "title": t, "body": "본문"})
        w = Watch("watch_engine_requests.py", env, user, "--agent", "claude")
        until(lambda: sum(e.get("event") == "request" for _t, e in w.rows) >= 2, 15)
        check("⑥ 상태 · 진행 도구", all(run("engine_request.py", *a)[0] == 0 for a in (("status", "1", "working"), ("progress", "1", "2/3 · 검사 중"))))
        pg.nav(H + "/login", "true")
        pg.ev("await fetch('/api/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: 'admin', password: 'rl-test-pass-1' }) });")
        pg.errors()
        stage = "const C = (s) => s && { head: (s.querySelector('.nxst-now > b') || {}).textContent, sub: (s.querySelector('.nxst-sub') || {}).textContent || '', n: (s.querySelector('.nxst-n') || {}).textContent || '', bar: (s.querySelector('.nxst-bar > i') || { style: {} }).style.width };"
        home = stage + "const s = [...document.querySelectorAll('#engList .ritem')].map((r) => C(r.querySelector('.nxst'))); return { cards: s, sess: document.querySelector('#engSess').textContent };"
        pg.nav(H + "/studio/home.html#start", "document.querySelectorAll('#engList .ritem').length === 2")
        v = pg.ev(home)
        c = v["cards"]
        check("⑥ 시작 페이지 카드 - 처리 중 · '검사 중' · 2/3 · 막대 67% · 다른 요청은 전달됨", c[1] and c[1]["head"].startswith("처리 중 ") and (c[1]["sub"], c[1]["n"], c[1]["bar"]) == ("검사 중", "2/3", "67%") and c[0]["head"].startswith("전달됨 · 시험 감시가"), v)
        check("⑥ 시작 페이지 - 수동 세션 줄 '처리 중 1건'", "수동 세션" in v["sess"] and "처리 중 1건" in v["sess"], v["sess"])
        errs = pg.errors()
        check("⑥ 시작 페이지 - 콘솔 오류 없음", not errs, errs)
        lst = stage + "return Object.fromEntries([...document.querySelectorAll('#list .it')].map((i) => [i.dataset.id, C(i.querySelector('.nxst'))]));"
        pg.nav(H + "/engine", "document.querySelectorAll('#list .it').length === 2")
        v = pg.ev("window.__stay = 1;" + lst)
        check("⑥ /engine 목록 - '검사 중' · 2/3 · 막대", v["1"] and (v["1"]["sub"], v["1"]["n"], v["1"]["bar"]) == ("검사 중", "2/3", "67%"), v)
        run("engine_request.py", "progress", "1", "3/3 · 마무리")
        v, sec = until(lambda: (lambda x: x if (x.get("1") or {}).get("sub") == "마무리" else None)(pg.ev(lst)), 9)
        check(f"⑥ /engine 저절로 갱신 - 새로 고침 없이 '마무리' · 3/3({sec:.1f}초)", v and v["1"]["n"] == "3/3" and pg.ev("return window.__stay === 1;"), v)
        run("engine_request.py", "status", "1", "done", "--reply", "끝")
        v, sec = until(lambda: (lambda x: x if ((x.get("1") or {}).get("head") or "").startswith("접수 → 완료") else None)(pg.ev(lst)), 9)
        check("⑥ /engine - 완료되면 '접수 → 완료' · 진행 글 없음", v and not v["1"].get("sub"), v)
        errs = pg.errors()
        check("⑥ /engine - 콘솔 오류 없음", not errs, errs)
    finally:
        if w:
            w.stop()
        print("  ", run("service.py", "stop")[1][-160:])


def main():
    with tmpfiles.temp_dir("reqlive") as t:
        root = Path(t)
        (root / "user").mkdir()
        (root / "projects").mkdir()
        pg = Page(root / "chrome")
        try:
            for part in (workspace, hub):
                try:
                    part(root, pg)
                except Exception as e:  # noqa: BLE001 - 한쪽이 깨져도 다른 쪽은 돌린다
                    check(f"{part.__name__} 흐름이 끝까지", False, f"{type(e).__name__}: {e}")
        finally:
            pg.close()
    print("\n실패:", FAILS or "없음")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
