# -*- coding: utf-8 -*-
"""페이지 제안 블록 단위(PG-081 · 45ed695) - 서버 흐름. 격리 포트 5747 · 시험 폴더(NEXA_TEST_DIR 또는 Temp/nexa-slide-tests/proppage - 시작할 때 비움)
① 페이지 덱에 save_deck --propose --request → GET /api/proposals 항목이 바뀐 블록마다 b:<id>(수정 · 추가 · 삭제) · 순서만 바꾼 제안은 '블록 순서'
② 제안 뒤 사람이 다른 블록 Y 를 고쳐 저장 → accept items=[b:X] → X 만 제안 값 · Y 는 사람 값 · 남은 항목에서 b:X 빠짐 · 원장 action accept"""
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
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests") / "proppage"
if WORK.exists():
    shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True, exist_ok=True)
PORT = 5747
USER, PROJ = WORK / "user", WORK / "projects"
WS = PROJ / "제안시험" / "slides"
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(WS),
       "NEXA_SLIDE_NO_OFFICE": "1"}
B = f"http://127.0.0.1:{PORT}"
FAILS, N = [], [0]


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


def post(path, body):
    req = urllib.request.Request(f"{B}{path}", data=json.dumps(body, ensure_ascii=False).encode(), method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def plist(i):
    with urllib.request.urlopen(f"{B}/api/proposals/{i}", timeout=10) as r:
        return json.loads(r.read())


def nexa(*args):
    r = subprocess.run([sys.executable, str(STUDIO / args[0]), *args[1:]], env=ENV, cwd=str(WS), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr)


def blk(d, bid):
    return next((b for b in d["blocks"] if b["id"] == bid), None)


def txt(d, bid):
    b = blk(d, bid)
    return b and "".join(r.get("t", "") for r in b.get("runs") or [])


def para(i, t):
    return {"id": i, "type": "p", "runs": [{"t": t}]}


def main():
    if not (WS / "nexa-slide.json").is_file():
        subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(WS.parent), "--title", "제안시험", "--port", str(PORT)], env=ENV, capture_output=True, text=True, encoding="utf-8")
    decks = WS / "decks"
    decks.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(STUDIO))
    os.environ["NEXA_SLIDE_WORKSPACE"] = str(WS)
    import page_doc  # noqa: E402
    d = page_doc.new_page("zpg", "페이지 제안")
    d["blocks"] = [para("b1", "하나"), para("b2", "둘"), para("b3", "셋"), para("b4", "넷")]
    (decks / "zpg.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    draft = WS / "out" / ".studio" / "draft-zpg.json"
    srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(WS), "--port", str(PORT)], env=ENV, cwd=str(WS), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"{B}/api/decks", timeout=2).read()
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        # ① 제안 - b1 수정 · b9 추가(b1 뒤) · b3 삭제
        code, out = nexa("draft_deck.py", "zpg")
        check("draft_deck - 페이지 사본", code == 0 and draft.is_file(), out)
        dr = json.loads(draft.read_text(encoding="utf-8"))
        blk(dr, "b1")["runs"] = [{"t": "하나(AI)"}]
        dr["blocks"] = [b for b in dr["blocks"] if b["id"] != "b3"]
        dr["blocks"].insert(1, para("b9", "새 문단(AI)"))
        draft.write_text(json.dumps(dr, ensure_ascii=False, indent=1), encoding="utf-8")
        before_v = get("zpg")[1]
        code, out = nexa("save_deck.py", "zpg", "--from", str(draft), "--propose", "--request", "rpg1")
        pl = plist("zpg")
        p1 = next((p for p in pl if p.get("request") == "rpg1"), {})
        its = p1.get("items") or []
        ids = [x["id"] for x in its]
        check("--propose - 파일은 그대로 · '제안을 남겼습니다'", code == 0 and get("zpg")[1] == before_v and "제안을 남겼습니다" in out, out)
        check("① 항목 = 바뀐 블록마다 b:<id>(b1 수정 · b9 추가 · b3 삭제)", ids == ["b:b1", "b:b9", "b:b3"], json.dumps(its, ensure_ascii=False))
        by = {x["id"]: x for x in its}
        check("① 종류 · 제목 = 블록 글", [by.get(k, {}).get("kind") for k in ids] == ["수정", "추가", "삭제"] and by.get("b:b9", {}).get("title") == "새 문단(AI)" and by.get("b:b3", {}).get("title") == "셋",
              json.dumps(its, ensure_ascii=False))
        # 순서만 바꾼 제안 → '블록 순서'
        nexa("draft_deck.py", "zpg")
        dr = json.loads(draft.read_text(encoding="utf-8"))
        dr["blocks"] = [dr["blocks"][k] for k in (1, 0, 2, 3)]
        draft.write_text(json.dumps(dr, ensure_ascii=False, indent=1), encoding="utf-8")
        code, out = nexa("save_deck.py", "zpg", "--from", str(draft), "--propose", "--request", "rpg2")
        p2 = next((p for p in plist("zpg") if p.get("request") == "rpg2"), {})
        check("① 순서만 바꾸면 '블록 순서' 한 항목", [(x["id"], x["title"]) for x in p2.get("items") or []] == [("order", "블록 순서")], out + json.dumps(p2, ensure_ascii=False))
        st, r = post("/api/proposals/zpg", {"action": "discard", "request": "rpg2"})
        check("순서 제안 버리기", st == 200 and not any(p.get("request") == "rpg2" for p in plist("zpg")), r)
        # ② 제안 뒤 사람이 b4 를 고침 → b:b1 만 받기
        cur, v = get("zpg")
        blk(cur, "b4")["runs"] = [{"t": "넷(사람)"}]
        st, r = put("zpg", cur, base=v, merge=1)
        check("사람 저장(b4)", st == 200, r)
        st, ra = post("/api/proposals/zpg", {"action": "accept", "request": "rpg1", "items": ["b:b1"]})
        dd = get("zpg")[0]
        check("② b:b1 만 받기 - b1 = 제안 값 · b4 = 사람 값 · b9 없음 · b3 그대로", st == 200 and ra.get("ok") and txt(dd, "b1") == "하나(AI)" and txt(dd, "b4") == "넷(사람)"
              and blk(dd, "b9") is None and txt(dd, "b3") == "셋" and [b["id"] for b in dd["blocks"]] == ["b1", "b2", "b3", "b4"], json.dumps({"st": st, "ra": ra, "blocks": dd.get("blocks")}, ensure_ascii=False))
        left = [x["id"] for x in (next((p for p in plist("zpg") if p.get("request") == "rpg1"), {}).get("items") or [])]
        check("② 남은 항목 = b:b9 · b:b3(b:b1 빠짐)", ra.get("left") == 2 and left == ["b:b9", "b:b3"], json.dumps({"left": ra.get("left"), "items": left}, ensure_ascii=False))
        with urllib.request.urlopen(f"{B}/api/changes/zpg?seq={ra.get('seq')}", timeout=10) as rr:
            ent = json.loads(rr.read()).get("entry") or {}
        check("② 원장 action accept · 받은 항목 [b:b1]", ent.get("action") == "accept" and (ent.get("evidence") or {}).get("proposal", {}).get("items") == ["b:b1"], json.dumps(ent, ensure_ascii=False)[:400])
        # 나머지 받기 - b9 추가 · b3 삭제
        st, rb = post("/api/proposals/zpg", {"action": "accept", "request": "rpg1", "items": ["b:b9", "b:b3"]})
        dd = get("zpg")[0]
        check("나머지 받기 - b9 는 b1 뒤 · b3 없음 · 사람 b4 그대로 · 제안 없음", st == 200 and [b["id"] for b in dd["blocks"]] == ["b1", "b9", "b2", "b4"] and txt(dd, "b4") == "넷(사람)"
              and not any(p.get("request") == "rpg1" for p in plist("zpg")), json.dumps({"rb": rb, "blocks": dd.get("blocks"), "pl": plist("zpg")}, ensure_ascii=False)[:600])
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=10)
        except Exception:  # noqa: BLE001
            srv.kill()
    print(f"## RESULT proposal_page_server_test {N[0] - len(FAILS)}/{N[0]}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
