# -*- coding: utf-8 -*-
"""사람 변경 보호(server._guard_human · 4aefc50) 확인 - 격리 포트 5733 · 시험 폴더(NEXA_TEST_DIR 또는 Temp/nexa-slide-tests/guard - 시작할 때 비움)
오늘 사례(원장 req-mrp 19:22~19:26): 요청 → 사람이 글상자 저장 → AI 가 요청 때 읽어 둔 옛 내용으로 통째 저장 → 사람 글이 되돌아감"""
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
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests") / "guard"
if WORK.exists():
    shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True, exist_ok=True)
PORT = 5733
USER, PROJ = WORK / "user", WORK / "projects"
WS = PROJ / "guard시험" / "slides"
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(WS)}
B = f"http://127.0.0.1:{PORT}"
FAILS, N = [], [0]


def check(name, cond, extra=""):
    N[0] += 1
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:400])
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


def nexa(*args):
    r = subprocess.run([sys.executable, str(STUDIO / args[0]), *args[1:]], env=ENV, cwd=str(WS), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr)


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
        subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(WS.parent), "--title", "guard시험", "--port", str(PORT)], env=ENV, capture_output=True, text=True, encoding="utf-8")
    decks = WS / "decks"
    decks.mkdir(parents=True, exist_ok=True)
    e = lambda i, t: {"id": i, "type": "text", "x": 40, "y": 40, "w": 300, "h": 60, "text": t, "size": 20}  # noqa: E731
    (decks / "gd.json").write_text(json.dumps({"id": "gd", "title": "보호", "slides": [{"id": "s1", "elements": [e("e1", "하나"), e("e2", "둘")]}, {"id": "s2", "elements": [e("e1", "셋")]}]}, ensure_ascii=False), encoding="utf-8")
    srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(WS), "--port", str(PORT)], env=ENV, cwd=str(WS), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    stale = WS / "out" / "stale.json"
    stale.parent.mkdir(parents=True, exist_ok=True)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"{B}/api/decks", timeout=2).read()
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        human("gd", "s2", "e1", "셋(처음 저장 - updated 를 찍는다)")
        time.sleep(1.2)

        # A. 오늘 사례 - 요청 → AI 가 읽어 둠 → 사람이 저장 → AI 가 옛 내용으로 통째 저장(사본 아님 · 요청 id 있음)
        req = rid()
        old, _ = get("gd")  # AI 가 요청 때 읽어 둔 내용
        time.sleep(1.2)
        human("gd", "s1", "e1", "사람이 요청 뒤에 고침")
        time.sleep(1.2)
        ai = json.loads(json.dumps(old))
        el(ai, "s1", "e2")["text"] = "AI 가 다른 요소를 고침"
        stale.write_text(json.dumps(ai, ensure_ascii=False), encoding="utf-8")
        code, out = nexa("save_deck.py", "gd", "--from", str(stale), "--request", req)
        d, _ = get("gd")
        check("A 옛 내용 통째 저장(사본 아님 · 요청 id) - 사람 글이 남는다", code == 0 and el(d, "s1", "e1")["text"] == "사람이 요청 뒤에 고침", out)
        check("A AI 가 고친 다른 요소도 남는다", el(d, "s1", "e2")["text"] == "AI 가 다른 요소를 고침", out)
        check("A 출력에 '사람이 … 뒤에 고친 내용을 남겼다'", "고친 내용을 남겼다" in out, out)

        # B. 요청 id 없이 옛 내용(표준 입력 흉내 - 파일) - updated 로 판정
        time.sleep(1.2)
        old, _ = get("gd")
        time.sleep(1.2)
        human("gd", "s2", "e1", "사람이 또 고침")
        time.sleep(1.2)
        ai = json.loads(json.dumps(old))
        el(ai, "s1", "e2")["text"] = "AI 둘째"
        stale.write_text(json.dumps(ai, ensure_ascii=False), encoding="utf-8")
        code, out = nexa("save_deck.py", "gd", "--from", str(stale))
        d, _ = get("gd")
        check("B 요청 id 없는 옛 내용 - 사람 글이 남고 AI 변경도 남는다", code == 0 and el(d, "s2", "e1")["text"] == "사람이 또 고침" and el(d, "s1", "e2")["text"] == "AI 둘째", out)

        # C. 지금 판에서 나온 내용 - 보호가 돌지 않는다(평소 저장)
        time.sleep(1.2)
        cur, _ = get("gd")
        el(cur, "s1", "e2")["text"] = "AI 셋째(최신 판 위)"
        stale.write_text(json.dumps(cur, ensure_ascii=False), encoding="utf-8")
        code, out = nexa("save_deck.py", "gd", "--from", str(stale))
        d, _ = get("gd")
        check("C 최신 판 위의 저장 - 그대로 저장 · 보호 안 돎", code == 0 and el(d, "s1", "e2")["text"] == "AI 셋째(최신 판 위)" and "고친 내용을 남겼다" not in out, out)

        # D. 사본(draft)을 사람 저장 뒤에 만들었지만, 요청은 그 전 - AI 가 사람이 고친 요소를 다시 썼다 → 사람이 이기고 충돌로 알린다
        time.sleep(1.2)
        req = rid()
        time.sleep(1.2)
        human("gd", "s1", "e1", "사람이 요청 뒤 직접 고친 글")
        time.sleep(1.2)
        nexa("draft_deck.py", "gd")
        draft = WS / "out" / ".studio" / "draft-gd.json"
        dr = json.loads(draft.read_text(encoding="utf-8"))
        el(dr, "s1", "e1")["text"] = "AI 가 그 요소를 다시 씀"
        el(dr, "s2", "e1")["text"] = "AI 가 고친 다른 장"
        draft.write_text(json.dumps(dr, ensure_ascii=False, indent=1), encoding="utf-8")
        code, out = nexa("save_deck.py", "gd", "--from", str(draft), "--request", req)
        d, _ = get("gd")
        check("D 요청 뒤 사람이 고친 요소를 AI 가 다시 씀 - 사람이 이긴다", code == 0 and el(d, "s1", "e1")["text"] == "사람이 요청 뒤 직접 고친 글", out)
        check("D 다른 장의 AI 변경은 남는다 · 충돌 1건으로 알린다", el(d, "s2", "e1")["text"] == "AI 가 고친 다른 장" and "충돌 1건" in out, out)
        dr2 = json.loads(draft.read_text(encoding="utf-8"))
        check("D 사본이 병합 결과로 바뀐다", el(dr2, "s1", "e1")["text"] == "사람이 요청 뒤 직접 고친 글")

        # E. 사람이 요청 '전'에 고친 요소를 AI 가 고침 - 평소대로 AI 변경이 들어간다
        time.sleep(1.2)
        human("gd", "s1", "e1", "요청 전에 사람이 고침")
        time.sleep(1.2)
        req = rid()
        nexa("draft_deck.py", "gd")
        dr = json.loads(draft.read_text(encoding="utf-8"))
        el(dr, "s1", "e1")["text"] = "요청대로 AI 가 고침"
        draft.write_text(json.dumps(dr, ensure_ascii=False, indent=1), encoding="utf-8")
        code, out = nexa("save_deck.py", "gd", "--from", str(draft), "--request", req)
        d, _ = get("gd")
        check("E 요청 전에 사람이 고친 요소 - AI 변경이 들어간다(보호 안 돎)", code == 0 and el(d, "s1", "e1")["text"] == "요청대로 AI 가 고침" and "고친 내용을 남겼다" not in out, out)

        # F. --force - 보호를 건너뛴다(예전 그대로)
        time.sleep(1.2)
        old, _ = get("gd")
        time.sleep(1.2)
        human("gd", "s1", "e2", "사람(force 로 덮임)")
        time.sleep(1.2)
        stale.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
        code, out = nexa("save_deck.py", "gd", "--from", str(stale), "--force")
        d, _ = get("gd")
        check("F --force 는 예전처럼 덮는다", code == 0 and el(d, "s1", "e2")["text"] != "사람(force 로 덮임)", out)

        # G. 원장 - 보호가 돈 저장에 evidence.guard · 사람 저장이 그 뒤의 편집기 저장으로 다시 병합돼도 깨지지 않는다
        time.sleep(1.2)
        old, _ = get("gd")
        time.sleep(1.2)
        human("gd", "s2", "e1", "원장 확인용 사람 글")
        time.sleep(1.2)
        ai = json.loads(json.dumps(old))
        el(ai, "s1", "e2")["text"] = "원장 확인용 AI"
        st, res = put("gd", ai, base=get("gd")[1], merge=1, origin="claude")
        ent = entry("gd", res.get("seq"))
        g = (ent.get("evidence") or {}).get("guard") or {}
        check("G 응답 · 원장에 guard(since · row · kept)", st == 200 and res.get("merged") and res.get("guard") and g.get("kept") == ["s2"] and g.get("row"), json.dumps(res, ensure_ascii=False)[:300])
        d, _ = get("gd")
        check("G 사람 글 · AI 글 둘 다", el(d, "s2", "e1")["text"] == "원장 확인용 사람 글" and el(d, "s1", "e2")["text"] == "원장 확인용 AI")
        # H. 편집기 저장(origin editor)에는 보호가 돌지 않는다 - 옛 내용으로 보낸 편집기 저장은 예전 규칙(base 로 병합)
        cur, v = get("gd")
        el(cur, "s1", "e1")["text"] = "편집기 저장"
        st, res = put("gd", cur, base=v, merge=1)
        check("H 편집기 저장에는 guard 없음", st == 200 and not res.get("guard"))
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=10)
        except Exception:  # noqa: BLE001
            srv.kill()
    print(f"요약: {N[0] - len(FAILS)}/{N[0]} 통과")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
