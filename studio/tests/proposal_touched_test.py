# -*- coding: utf-8 -*-
"""제안 받기 전 '그 사이 바뀐 곳' 표시(82e3314) - proposals.touched · GET /api/proposals 목록·미리 보기 touched · 받기 결과.
    python studio/tests/proposal_touched_test.py
- 서버 없이: 안 고침 [] · 같은 요소 → 요소+장 · 같은 장 다른 요소 [] · 제안 밖 장 [] · 제안이 고친 장을 사람이 지움 → 장 · 장 속성 대 요소 [] · 양쪽 장 속성 → 장 ·
  순서·문서 설정 → order·deck · 시트 같은 셀/다른 셀 · 페이지 같은 블록/다른 블록 · 지금 문서 없음 [] · 표시된 곳은 merge3(prefer ours)에서 제안 값이 이긴다.
- 격리 서버(5753 · NO_OFFICE · 시험 폴더 Temp/nexa-slide-tests/proptouch - 시작할 때 비움):
  ① 슬라이드 제안(e1·e2 수정) 뒤 사람이 e1 저장 → 목록·?request= 미리 보기 touched = [s:s1:e1, s:s1]
  ② 사람이 같은 장의 다른 요소(e3)만 고치면 touched = []
  ③ 표시된 e1 을 빼고(s:s1:e2 만) 받으면 e1 = 사람 값 · e2 = 제안 값 / 켠 채(s:s1) 받으면 e1 = 제안 값(기존 동작 prefer ours)
  ④ 페이지(b:b1) · 시트(t:t1:A1) 한 사례씩 · 다른 블록·셀은 표시 없음"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

import testlock  # noqa: F401,E402 - 이 PC 에서 시험은 한 번에 하나

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests") / "proptouch"
if WORK.exists():
    shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True, exist_ok=True)
PORT = 5753
USER, PROJ = WORK / "user", WORK / "projects"
WS = PROJ / "겹침시험" / "slides"
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(WS),
       "NEXA_SLIDE_NO_OFFICE": "1"}
B = f"http://127.0.0.1:{PORT}"
FAILS, N = [], [0]


def check(name, cond, extra=""):
    N[0] += 1
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:600])
    if not cond:
        FAILS.append(name)


def J(method, path, body=None, timeout=15):
    req = urllib.request.Request(f"{B}{path}", data=None if body is None else json.dumps(body, ensure_ascii=False).encode(), method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"null"), r.headers.get("X-Deck-Version")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), None
        except ValueError:
            return e.code, {}, None


def get(i):
    st, d, v = J("GET", f"/api/deck/{i}")
    return d, v


def human_save(i, fn):
    d, v = get(i)
    fn(d)
    st, r, _ = J("PUT", f"/api/deck/{i}?base={v}&merge=1", d)
    return st, r


def propose(i, rid_text, fn):
    """요청 하나 + 그 요청의 제안(지금 문서를 fn 으로 고친 것). 요청 id 를 돌려준다."""
    st, lst, _ = J("POST", f"/api/requests/{i}", {"action": "add", "status": "open", "text": rid_text})
    rid = lst[-1]["id"]
    d, _ = get(i)
    fn(d)
    st, c, _ = J("POST", f"/api/proposals/{i}", {"action": "create", "request": rid, "deck": d})
    return rid, st, c


def plist(i, rid):
    st, pl, _ = J("GET", f"/api/proposals/{i}")
    return next((p for p in pl or [] if p.get("request") == rid), {})


def preview(i, rid):
    st, p, _ = J("GET", f"/api/proposals/{i}?request={rid}")
    return st, p


def el(i, t, x=40):
    return {"id": i, "type": "text", "x": x, "y": 40, "w": 300, "h": 60, "text": t, "size": 20}


def els(d, sid="s1"):
    s = next(s for s in d["slides"] if s["id"] == sid)
    return {e["id"]: e for e in s["elements"]}


def offline():
    import deckmerge
    import proposals
    base = {"id": "zs", "title": "덱", "slides": [{"id": "s1", "elements": [el("e1", "가"), el("e2", "나")]}, {"id": "s2", "elements": [el("e3", "다")]},
                                                  {"id": "s3", "elements": [el("e4", "라")]}]}
    ai = copy.deepcopy(base)
    ai["slides"][0]["elements"][0]["text"] = "가(AI)"
    ai["slides"][1]["elements"][0]["text"] = "다(AI)"
    its = proposals.items(base, ai)

    def T(cur, it=its, b=base):
        return sorted(proposals.touched(b, cur, it))

    check("touched - 아무도 안 고쳤으면 []", T(copy.deepcopy(base)) == [])
    c = copy.deepcopy(base); c["slides"][0]["elements"][0]["text"] = "가(사람)"
    check("touched - 같은 요소 → 그 요소와 그 장", T(c) == ["s:s1", "s:s1:e1"], T(c))
    c = copy.deepcopy(base); c["slides"][0]["elements"][1]["text"] = "나(사람)"
    check("touched - 같은 장의 다른 요소만 → []", T(c) == [], T(c))
    c = copy.deepcopy(base); c["slides"][2]["elements"][0]["text"] = "라(사람)"
    check("touched - 제안에 없는 장 → []", T(c) == [], T(c))
    c = copy.deepcopy(base); del c["slides"][1]
    check("touched - 제안이 고친 장을 사람이 지움 → 그 장", T(c) == ["s:s2"], T(c))
    c = copy.deepcopy(base); c["slides"][0]["bg"] = "#fff"
    check("touched - 사람은 장 속성 · 제안은 요소 → []", T(c) == [], T(c))
    check("touched - 지금 문서를 못 읽으면 []", proposals.touched(base, None, its) == [] and proposals.touched(None, base, its) == [])
    c = copy.deepcopy(base); c["slides"][0]["elements"][0]["text"] = "가(사람)"; c["slides"][0]["elements"][1]["text"] = "나(사람)"
    m, conf = deckmerge.merge3(base, proposals.apply(base, ai, ["s:s1"]), c, prefer="ours")
    e = {x["id"]: x["text"] for x in m["slides"][0]["elements"]}
    check("touched 와 병합이 맞다 - 표시된 e1 은 제안 값 · 표시 안 된 e2 는 사람 값 · 충돌 1건", e == {"e1": "가(AI)", "e2": "나(사람)"} and len(conf) == 1, (e, conf))
    ai2 = copy.deepcopy(base); ai2["slides"][0]["bg"] = "#000"
    c = copy.deepcopy(base); c["slides"][0]["bg"] = "#fff"
    check("touched - 양쪽 다 장 속성 → 그 장", T(c, proposals.items(base, ai2)) == ["s:s1"], T(c, proposals.items(base, ai2)))
    ai3 = copy.deepcopy(base); ai3["slides"] = [ai3["slides"][k] for k in (1, 0, 2)]; ai3["title"] = "덱(AI)"
    c = copy.deepcopy(base); c["slides"] = [c["slides"][k] for k in (0, 2, 1)]; c["title"] = "덱(사람)"
    check("touched - 순서 · 문서 설정을 양쪽이 → order · deck", T(c, proposals.items(base, ai3)) == ["deck", "order"], T(c, proposals.items(base, ai3)))
    tb = {"id": "zt", "kind": "sheet", "sheets": [{"id": "t1", "name": "탭", "cells": {"A1": {"v": 1}, "B1": {"v": 2}}}]}
    ta = copy.deepcopy(tb); ta["sheets"][0]["cells"]["A1"] = {"v": 10}
    it4 = proposals.items(tb, ta)
    c = copy.deepcopy(tb); c["sheets"][0]["cells"]["A1"] = {"v": 99}
    check("touched - 시트 같은 셀 → 그 셀과 탭", T(c, it4, tb) == ["t:t1", "t:t1:A1"], T(c, it4, tb))
    c = copy.deepcopy(tb); c["sheets"][0]["cells"]["B1"] = {"v": 99}
    check("touched - 시트 다른 셀 → []", T(c, it4, tb) == [], T(c, it4, tb))
    pb = {"kind": "page", "id": "zp", "blocks": [{"id": "b1", "type": "p", "runs": [{"t": "하나"}]}, {"id": "b2", "type": "p", "runs": [{"t": "둘"}]}]}
    pa = copy.deepcopy(pb); pa["blocks"][0]["runs"][0]["t"] = "하나(AI)"
    it5 = proposals.items(pb, pa)
    c = copy.deepcopy(pb); c["blocks"][0]["runs"][0]["t"] = "하나(사람)"
    check("touched - 페이지 같은 블록 → 그 블록", T(c, it5, pb) == ["b:b1"], T(c, it5, pb))
    c = copy.deepcopy(pb); c["blocks"][1]["runs"][0]["t"] = "둘(사람)"
    check("touched - 페이지 다른 블록 → []", T(c, it5, pb) == [], T(c, it5, pb))


def main():
    if not (WS / "nexa-slide.json").is_file():
        subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(WS.parent), "--title", "겹침시험", "--port", str(PORT)], env=ENV, capture_output=True, text=True, encoding="utf-8")
    decks = WS / "decks"
    decks.mkdir(parents=True, exist_ok=True)
    os.environ["NEXA_SLIDE_WORKSPACE"] = str(WS)
    offline()  # proposals·deckmerge 는 가져올 때 작업 공간을 찾는다 - 작업 공간을 만든 뒤
    import page_doc  # noqa: E402
    slide = {"id": "zts", "title": "겹침 슬라이드", "slides": [{"id": "s1", "elements": [el("e1", "가"), el("e2", "나", 400), el("e3", "다", 760)]}]}
    pg = page_doc.new_page("ztp", "겹침 페이지")
    pg["blocks"] = [{"id": f"b{k}", "type": "p", "runs": [{"t": t}]} for k, t in enumerate(["하나", "둘", "셋"], 1)]
    for k, v in {"zts": slide, "zts2": {**copy.deepcopy(slide), "id": "zts2"}, "ztp": pg}.items():
        (decks / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(WS), "--port", str(PORT)], env=ENV, cwd=str(WS), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"{B}/api/decks", timeout=2).read()
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        # ① 슬라이드 - 제안 e1·e2 수정 → 사람이 e1 저장
        def ai12(d):
            els(d)["e1"]["text"] = "가(AI)"
            els(d)["e2"]["text"] = "나(AI)"
        r1, st, c = propose("zts", "겹침 1", ai12)
        p0 = plist("zts", r1)
        check("① 제안 직후 - 목록 touched = [] · 항목 s:s1(subs e1 · e2)", st == 200 and p0.get("touched") == [] and [x["id"] for x in p0.get("items") or []] == ["s:s1"]
              and sorted(s["id"] for s in (p0.get("items") or [{}])[0].get("subs") or []) == ["s:s1:e1", "s:s1:e2"], json.dumps({"st": st, "c": c, "p": p0}, ensure_ascii=False)[:500])
        st, r = human_save("zts", lambda d: els(d)["e1"].update(text="가(사람)"))
        check("① 사람 저장(e1)", st == 200, r)
        p1 = plist("zts", r1)
        check("① 목록 touched = [s:s1:e1, s:s1](다른 필드 그대로 - request · created · items)", sorted(p1.get("touched") or []) == ["s:s1", "s:s1:e1"] and all(k in p1 for k in ("request", "created", "items")),
              json.dumps(p1, ensure_ascii=False)[:500])
        sp, pv = preview("zts", r1)
        check("① 미리 보기(?request=) touched 같음 · baseDoc · deck 그대로", sp == 200 and sorted(pv.get("touched") or []) == ["s:s1", "s:s1:e1"] and pv.get("baseDoc") and pv.get("deck"),
              json.dumps({k: pv.get(k) for k in ("touched", "request")}, ensure_ascii=False))
        # ③-1 표시된 e1 을 빼고 e2 만 받기 → e1 사람 값 · e2 제안 값
        st, ra, _ = J("POST", "/api/proposals/zts", {"action": "accept", "request": r1, "items": ["s:s1:e2"]})
        e = {k: v["text"] for k, v in els(get("zts")[0]).items()}
        check("③ 표시된 e1 의 체크를 끄고(e2 만) 받기 → e1 = 사람 값 · e2 = 제안 값", st == 200 and e == {"e1": "가(사람)", "e2": "나(AI)", "e3": "다"}, json.dumps({"st": st, "ra": ra, "e": e}, ensure_ascii=False))
        J("POST", "/api/proposals/zts", {"action": "discard", "request": r1})
        # ③-2 켠 채 받기(새 제안 · 사람 e1 다시 고침) → 제안 값
        r2, st, c = propose("zts", "겹침 2", lambda d: els(d)["e1"].update(text="가(AI2)"))
        human_save("zts", lambda d: els(d)["e1"].update(text="가(사람2)"))
        p2 = plist("zts", r2)
        st, ra, _ = J("POST", "/api/proposals/zts", {"action": "accept", "request": r2, "items": ["s:s1"]})
        e = {k: v["text"] for k, v in els(get("zts")[0]).items()}
        check("③ 표시된 곳을 켠 채 받기 → e1 = 제안 값(prefer ours - 기존 동작) · touched 표시됐었음", sorted(p2.get("touched") or []) == ["s:s1", "s:s1:e1"] and st == 200 and e.get("e1") == "가(AI2)",
              json.dumps({"touched": p2.get("touched"), "st": st, "ra": ra, "e": e}, ensure_ascii=False))
        # ② 같은 장의 다른 요소만
        r3, st, c = propose("zts2", "겹침 3", lambda d: els(d)["e1"].update(text="가(AI)"))
        human_save("zts2", lambda d: els(d)["e3"].update(text="다(사람)"))
        p3 = plist("zts2", r3)
        check("② 사람이 같은 장의 다른 요소(e3)만 → touched = []", p3.get("items") and p3.get("touched") == [], json.dumps(p3, ensure_ascii=False)[:400])
        # ④ 페이지 - b1 제안 · 사람 b1 → b:b1 / 사람 b3 만 → []
        def tb(d, bid, t):
            next(b for b in d["blocks"] if b["id"] == bid)["runs"] = [{"t": t}]
        r4, st, c = propose("ztp", "겹침 4", lambda d: tb(d, "b1", "하나(AI)"))
        human_save("ztp", lambda d: tb(d, "b3", "셋(사람)"))
        p4a = plist("ztp", r4)
        human_save("ztp", lambda d: tb(d, "b1", "하나(사람)"))
        p4b = plist("ztp", r4)
        check("④ 페이지 - 다른 블록(b3)만 고치면 [] · 같은 블록(b1)을 고치면 [b:b1]", p4a.get("touched") == [] and p4b.get("touched") == ["b:b1"],
              json.dumps({"a": p4a.get("touched"), "b": p4b.get("touched"), "items": [x["id"] for x in p4b.get("items") or []]}, ensure_ascii=False))
        # ④ 시트 - A1 제안 · 사람 B1 → [] · 사람 A1 → [t:t1:A1, t:t1]
        sheet = {"id": "ztt", "title": "겹침 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t1", "name": "탭", "cells": {}}]}  # 시트 덱도 slides 목록이 있어야 저장된다
        tab = sheet["sheets"][0]
        tid = tab["id"]
        tab.setdefault("cells", {}).update({"A1": {"v": 1}, "B1": {"v": 2}})
        st, r, _ = J("PUT", "/api/deck/ztt", sheet)
        check("④ 시트 문서 만들기", st == 200, r)

        def cell(d, k, v):
            d["sheets"][0]["cells"][k] = {"v": v}
        r5, st, c = propose("ztt", "겹침 5", lambda d: cell(d, "A1", 10))
        human_save("ztt", lambda d: cell(d, "B1", 99))
        p5a = plist("ztt", r5)
        human_save("ztt", lambda d: cell(d, "A1", 99))
        p5b = plist("ztt", r5)
        check(f"④ 시트 - 다른 셀(B1)만 고치면 [] · 같은 셀(A1)을 고치면 [t:{tid}:A1, t:{tid}]", p5a.get("touched") == [] and sorted(p5b.get("touched") or []) == sorted([f"t:{tid}", f"t:{tid}:A1"]),
              json.dumps({"a": p5a.get("touched"), "b": p5b.get("touched"), "items": p5b.get("items")}, ensure_ascii=False)[:500])
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=10)
        except Exception:  # noqa: BLE001
            srv.kill()
    print(f"## RESULT proposal_touched_test {N[0] - len(FAILS)}/{N[0]}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
