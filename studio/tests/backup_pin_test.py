# -*- coding: utf-8 -*-
"""백업 50개 상한이 사람 변경 보호의 기준본을 지우지 않는다(f803640) - 격리 포트 5743 · 시험 폴더(NEXA_TEST_DIR 또는 Temp/nexa-slide-tests/backuppin - 시작할 때 비움)
a. 요청(끝나지 않음) → 사람이 X 를 고침 → 사람 저장 55번 더(다른 장) → AI 가 요청 때 읽은 옛 내용으로 X 를 다시 씀(origin claude · request · updated 없음 =
   요청 기준만으로 잡히는 길 - 예전에 '백업이 남은 첫 줄부터'로 기준본이 늦어져 AI 값이 이기던 곳) → X 는 사람 값 · evidence.guard.row = 사람이 X 를 고친 줄
b. 요청을 done 으로 바꾼 뒤 저장 한 번 → 붙든 백업이 정리되고 .history 의 백업(*.json)이 50개로 돌아온다"""
import datetime as dt
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
import shutil  # noqa: E402
import tempfile  # noqa: E402

import testlock  # noqa: F401,E402 - 이 PC 에서 시험은 한 번에 하나

STUDIO = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests") / "backuppin"
if WORK.exists():
    shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True, exist_ok=True)
PORT = 5743
USER, PROJ = WORK / "user", WORK / "projects"
WS = PROJ / "pin시험" / "slides"
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(WS),
       "NEXA_SLIDE_NO_OFFICE": "1"}
B = f"http://127.0.0.1:{PORT}"
FAILS, N = [], [0]
MORE = 55


def check(name, cond, extra=""):
    N[0] += 1
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:600])
    if not cond:
        FAILS.append(name)


def get(i):
    with urllib.request.urlopen(f"{B}/api/deck/{i}", timeout=10) as r:
        return json.loads(r.read()), r.headers.get("X-Deck-Version")


def put(i, deck, **q):
    url = f"{B}/api/deck/{i}?" + "&".join(f"{k}={v}" for k, v in q.items())
    req = urllib.request.Request(url, data=json.dumps(deck, ensure_ascii=False).encode(), method="PUT", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def el(d, sid, eid):
    return next(e for s in d["slides"] if s["id"] == sid for e in s["elements"] if e["id"] == eid)


def rid():
    n = dt.datetime.now()
    return "r" + n.strftime("%Y%m%d%H%M%S") + f"{n.microsecond // 1000:03d}"


def human(i, sid, eid, text):
    cur, v = get(i)
    el(cur, sid, eid)["text"] = text
    return put(i, cur, base=v, merge=1)


def entry(i, seq):
    with urllib.request.urlopen(f"{B}/api/changes/{i}?seq={seq}", timeout=10) as r:
        return json.loads(r.read()).get("entry") or {}


def main():
    if not (WS / "nexa-slide.json").is_file():
        subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(WS.parent), "--title", "pin시험", "--port", str(PORT)], env=ENV, capture_output=True, text=True, encoding="utf-8")
    decks = WS / "decks"
    decks.mkdir(parents=True, exist_ok=True)
    e = lambda i, t: {"id": i, "type": "text", "x": 40, "y": 40, "w": 300, "h": 60, "text": t, "size": 20}  # noqa: E731
    (decks / "bp.json").write_text(json.dumps({"id": "bp", "title": "붙들기", "slides": [{"id": "s1", "elements": [e("x", "처음 X")]}, {"id": "s2", "elements": [e("y", "처음 Y")]}, {"id": "s3", "elements": [e("z", "처음 Z")]}]}, ensure_ascii=False), encoding="utf-8")
    hist = decks / ".history" / "bp"
    rq = decks / "bp.requests.json"
    srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(WS), "--port", str(PORT)], env=ENV, cwd=str(WS), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"{B}/api/decks", timeout=2).read()
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        human("bp", "s2", "y", "Y 처음 저장(updated 를 찍는다)")
        time.sleep(1.2)

        # a. 요청을 연다 - AI 가 그때 내용을 읽어 둔다
        req = rid()
        rq.write_text(json.dumps([{"id": req, "status": "open", "title": "붙들기 시험"}], ensure_ascii=False), encoding="utf-8")
        old, _ = get("bp")
        time.sleep(1.2)
        st, res = human("bp", "s1", "x", "사람이 요청 뒤에 고친 X")
        first_seq = res.get("seq")
        pin = (entry("bp", first_seq).get("before") or {}).get("backup")
        check("a 사람 첫 저장 - 원장 줄 · 직전 백업 이름", st == 200 and first_seq and pin and (hist / pin).is_file(), json.dumps(res, ensure_ascii=False)[:300])
        bad = []
        for k in range(MORE):
            s2, r2 = human("bp", "s2", "y", f"사람 Y {k + 1}")
            if s2 != 200:
                bad.append((k, s2, r2))
        check(f"a 사람 저장 {MORE}번 더(다른 장) 모두 200", not bad, bad[:3])
        files = sorted(f.name for f in hist.glob("*.json"))
        others = [f for f in files if f != pin]
        newer = [f for f in files if f > pin]
        print(f"   백업 {len(files)}개(붙든 것 1 + 나머지 {len(others)}) · 붙든 것 = {pin} · 그보다 새 백업 {len(newer)}개")
        check("a 붙든 기준 백업이 남아 있다", (hist / pin).is_file(), files[:3])
        check("a 나머지는 50개 상한 그대로", len(others) == 50, len(others))
        check("c 붙든 백업은 '새 것 50개' 밖이다(붙들지 않았으면 지워졌을 것)", len(newer) >= 50, len(newer))

        # AI 가 요청 때 읽어 둔 옛 내용으로 X 를 다시 써서 저장 - updated 없이(요청 기준만)
        ai = json.loads(json.dumps(old))
        ai.pop("updated", None)
        el(ai, "s1", "x")["text"] = "AI 가 다시 쓴 X"
        el(ai, "s3", "z")["text"] = "AI 가 고친 Z"  # 원장 줄이 남게(바뀐 것이 없으면 줄이 없다)
        st, res = put("bp", ai, base=get("bp")[1], merge=1, origin="claude", request=req)
        ent = entry("bp", res.get("seq")) if res.get("seq") else {}
        g = (ent.get("evidence") or {}).get("guard") or {}
        d, _ = get("bp")
        check("a AI 저장 200 · guard 가 돎", st == 200 and bool(res.get("guard")), json.dumps(res, ensure_ascii=False)[:400])
        check("a AI 의 다른 변경(Z)은 들어간다", el(d, "s3", "z")["text"] == "AI 가 고친 Z", el(d, "s3", "z")["text"])
        check("a X 는 사람 값", el(d, "s1", "x")["text"] == "사람이 요청 뒤에 고친 X", el(d, "s1", "x")["text"])
        check(f"a Y 는 마지막 사람 값(사람 Y {MORE})", el(d, "s2", "y")["text"] == f"사람 Y {MORE}", el(d, "s2", "y")["text"])
        check("a 응답 · 원장 evidence.guard.row = 사람이 X 를 고친 줄", g.get("row") == first_seq and (res.get("guard") or {}).get("row") == first_seq, {"guard": g, "res": res.get("guard"), "first": first_seq})
        print(f"   guard = {json.dumps(g, ensure_ascii=False)}")

        # b. 요청이 끝나면 다음 저장 때 풀린다
        rq.write_text(json.dumps([{"id": req, "status": "done", "title": "붙들기 시험"}], ensure_ascii=False), encoding="utf-8")
        st, _ = human("bp", "s2", "y", "요청 끝난 뒤 사람 저장")
        files = sorted(f.name for f in hist.glob("*.json"))
        print(f"   요청 done 뒤 백업 {len(files)}개 · 붙든 것 남음 = {pin in files}")
        check("b 요청 done 뒤 저장 - 붙든 백업이 정리된다", st == 200 and pin not in files, files[:3])
        check("b .history 백업이 50개로 돌아온다", len(files) == 50, len(files))
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=10)
        except Exception:  # noqa: BLE001
            srv.kill()
    print(f"## RESULT backup_pin_test {N[0] - len(FAILS)}/{N[0]}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
