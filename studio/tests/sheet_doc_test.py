# -*- coding: utf-8 -*-
"""sheet_doc.py 시험 - 시트 형식 검사(탭의 도형 drawings[type shape]) · 서버 저장(통째 · 병합 · 작업 단위) · save_deck 이 같은 검사로 거절하는가.
    python studio/tests/sheet_doc_test.py
화면이 만드는 도형 값(bundle43 에서 실제 화면으로 확인)은 통과 · 그림 · 옛 항목 · 모르는 종류 · 도형의 모르는 필드는 검사하지 않는다(기존 문서를 막지 않게)."""
import copy
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import sheet_doc as SD  # noqa: E402
import tmpfiles  # noqa: E402

fails = []
n = 0


def check(name, ok, got=None):
    global n
    n += 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"[:400]))
    if not ok:
        fails.append(name)


def deck(*drs, more=None):
    t = {"id": "t01", "name": "S", "cells": {"A1": 1}, "drawings": list(drs)}
    return {"id": "sd", "title": "형식", "kind": "sheet", "slides": [], "sheets": [t] + (more or [])}


S = lambda **kw: {"type": "shape", "id": "s1", "shape": "rect", "at": "B3", "dx": 4, "dy": 4, "w": 160, "h": 80, **kw}  # noqa: E731
L = lambda **kw: {"type": "shape", "id": "l1", "shape": "line", "at": "B10", "dx": 4, "dy": 12, "w": 160, "h": 0, **kw}  # noqa: E731

# 통과 - 화면이 만드는 값(넣기 5종 · 글 상자 · 속성 탭 경계값 · 손잡이 최소 · 선 0 한쪽 · 회전 정규화 · 복제 id) · 그림 · 옛 항목 · 모르는 종류 · 모르는 필드
good = [
    ("사각형 기본(넣기)", deck(S())),
    ("둥근 · 타원 · 글 상자", deck(S(shape="round"), S(id="s2", shape="ellipse"), S(id="s3", text="글 상자", fill="#FFFFFF"))),
    ("속성 탭 경계 - 채움 투명 00 · 선 색 투명 · 굵기 0 · 20 · 긴 점선 · 점선 · 모서리 0 · 최대 · 그림자 · 회전 279 · 글 비움 없음", deck(S(fill="#00AA0000", line={"c": "#12345600", "w": 20, "dash": "dot"}, radius=40, rot=279, shadow=True),
                                                                                         S(id="s2", line={"w": 0, "dash": "dash"}, radius=0), S(id="s3", line=None))),
    ("손잡이 최소 8×8 · 음수 칸 안 위치", deck(S(w=8, h=8, dx=-3, dy=-2))),
    ("선 · 화살표 - 가로 160×0 · 세로 0×80 · 1×0(둘 다 0 이던 것) · 뒤집기 · 선 굵기 · 반투명 · 점선", deck(L(), L(id="l2", w=0, h=80), L(id="l3", w=1, shape="arrow", flip=True, line={"w": 20, "dash": "dot", "c": "#33333380"}))),
    ("복제 id(shape6-2-2) · 한글 이름 · 회전 음수 · 큰 값", deck(S(id="shape6-2-2"), S(id="새이름", rot=-30), S(id="s9", rot=3600))),
    ("그림 · 옛 항목(type 없음) · 모르는 종류 · 도형의 모르는 필드는 보지 않는다", deck({"type": "image", "src": "x.png", "at": "A1", "w": -5}, {"src": "옛.png", "at": "B2"}, {"type": "chart", "anything": 1}, S(alt="설명", locked=True))),
    ("drawings 가 없는 탭 · 빈 목록 · 탭이 여럿(같은 id 는 탭마다 따로)", deck(S(), more=[{"id": "t02", "name": "둘", "cells": {}}, {"id": "t03", "name": "셋", "cells": {}, "drawings": []}, {"id": "t04", "name": "넷", "cells": {}, "drawings": [S()]}])),
]
for name, d in good:
    check(f"통과: {name}", SD.validate(d) is None, SD.validate(d))

bad = [
    ("id 없음", deck({k: v for k, v in S().items() if k != "id"}), "id"), ("id 빈 글", deck(S(id=" ")), "id"), ("모르는 모양", deck(S(shape="star")), "shape"),
    ("at 칸 주소 아님", deck(S(at="Z0")), "at"), ("dx 글자", deck(S(dx="4")), "dx"), ("w 음수", deck(S(w=-1)), "w"), ("닫힌 도형 h 0", deck(S(h=0)), "h"),
    ("선 0×0", deck(L(w=0)), "둘 다 0"), ("선에 채움", deck(L(fill="#FFFFFF")), "fill"), ("선에 회전", deck(L(rot=30)), "rot"), ("선에 모서리", deck(L(radius=3)), "radius"),
    ("선에 그림자", deck(L(shadow=True)), "shadow"), ("선에 글", deck(L(text="x")), "text"), ("선의 line null", deck(L(line=None)), "line"), ("사각형에 flip", deck(S(flip=True)), "flip"),
    ("채움 이름 색", deck(S(fill="red")), "fill"), ("채움 5자리", deck(S(fill="#12345")), "fill"), ("line 글자", deck(S(line="solid")), "line"), ("line.c 틀림", deck(S(line={"c": "blue"})), "line.c"),
    ("line.w 21", deck(S(line={"w": 21})), "line.w"), ("line.dash 모름", deck(S(line={"dash": "dashdot"})), "dash"), ("rot 범위 밖", deck(S(rot=4000)), "rot"),
    ("타원에 radius", deck(S(shape="ellipse", radius=3)), "radius"), ("radius 음수", deck(S(radius=-1)), "radius"), ("shadow false", deck(S(shadow=False)), "shadow"),
    ("flip false", deck(L(flip=False)), "flip"), ("text 숫자", deck(S(text=3)), "text"), ("탭 안 id 겹침", deck(S(), S(dx=50)), "겹친다"),
    ("drawings 가 목록 아님", {**deck(), "sheets": [{"id": "t01", "name": "S", "cells": {}, "drawings": {"a": 1}}]}, "목록"), ("항목이 객체 아님", deck("s1"), "객체"),
]
for name, d, word in bad:
    e = SD.validate(d)
    check(f"거절: {name}", isinstance(e, str) and word in e, e)

# 서버(격리 포트) - 통째 · 병합(?merge=1) · 작업 단위(POST /api/ops) 가 같은 검사로 400 · 정상은 200
PORT = 5695
B = f"http://127.0.0.1:{PORT}"


def call(method, url, body=None):
    rq = urllib.request.Request(B + url, data=None if body is None else json.dumps(body, ensure_ascii=False).encode(), method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(rq, timeout=20) as r:
            return r.status, json.loads(r.read() or b"{}"), r.headers.get("X-Deck-Version")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), None
        except ValueError:
            return e.code, {}, None


with tmpfiles.temp_dir("nx-sheetdoc-") as tmp:
    tmp = Path(tmp)
    ws = tmp / "p" / "slides"
    env = {**os.environ, "NEXA_SLIDE_USER_DIR": str(tmp / "user"), "NEXA_SLIDE_PROJECTS": str(tmp / "projects"), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(ws)}
    subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(ws.parent), "--title", "형식", "--port", str(PORT)], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    (ws / "decks").mkdir(parents=True, exist_ok=True)
    good_doc = deck(S(), L())
    (ws / "decks" / "sd.json").write_text(json.dumps(good_doc, ensure_ascii=False), encoding="utf-8")
    srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(ws), "--port", str(PORT)], env=env, cwd=str(ws), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(B + "/api/decks", timeout=2).read(); break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        st0, d0, v0 = call("GET", "/api/deck/sd")
        bad_doc = copy.deepcopy(d0); bad_doc["sheets"][0]["drawings"][0]["shadow"] = False  # noqa: E702
        s1, r1, _ = call("PUT", "/api/deck/sd", bad_doc)
        s2, r2, _ = call("PUT", f"/api/deck/sd?base={v0}&merge=1", bad_doc)
        import deckops
        ops = deckops.diff(d0, bad_doc)
        s3, r3, _ = call("POST", "/api/ops/sd", {"base": v0, "ops": ops})
        check("서버 - 통째 · 병합 · 작업 단위 저장 모두 400 '시트 형식 아님 - … shadow = true'",
              [s1, s2, s3] == [400, 400, 400] and all("시트 형식 아님" in str(r.get("error")) and "shadow" in str(r.get("error")) for r in (r1, r2, r3)), [(s1, r1), (s2, r2), (s3, r3), ops])
        _, d1, _ = call("GET", "/api/deck/sd")
        check("서버 - 거절된 뒤 파일은 그대로", d1["sheets"][0]["drawings"] == d0["sheets"][0]["drawings"], d1["sheets"][0]["drawings"])
        ok_doc = copy.deepcopy(d0); ok_doc["sheets"][0]["drawings"][0]["shadow"] = True; ok_doc["sheets"][0]["drawings"].append({"type": "image", "src": "x.png", "weird": 1})  # noqa: E702
        s4, r4, _ = call("PUT", f"/api/deck/sd?base={v0}&merge=1", ok_doc)
        check("서버 - 정상 도형 + 그림(모르는 필드)은 200", s4 == 200, (s4, r4))
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=10)
        except subprocess.TimeoutExpired:
            srv.kill()
    # save_deck(서버 없음 - 직접 저장 경로) - 잘못된 도형이면 종료 글 · 정상은 저장
    bf = tmp / "bad.json"; bf.write_text(json.dumps(bad_doc, ensure_ascii=False), encoding="utf-8")  # noqa: E702
    r = subprocess.run([sys.executable, str(STUDIO / "save_deck.py"), "sd", "--from", str(bf)], env=env, cwd=str(ws), capture_output=True, text=True, encoding="utf-8", errors="replace")
    check("save_deck - 잘못된 도형이면 종료 코드 1 · '시트 형식이 아니다 - … shadow' · 파일 그대로", r.returncode == 1 and "시트 형식이 아니다" in r.stderr and "shadow" in r.stderr
          and json.loads((ws / "decks" / "sd.json").read_text(encoding="utf-8"))["sheets"][0]["drawings"][0].get("shadow") is True, (r.returncode, r.stderr[-200:]))
    gf = tmp / "good.json"; gd = json.loads((ws / "decks" / "sd.json").read_text(encoding="utf-8")); gd["sheets"][0]["drawings"][0]["text"] = "고침"; gf.write_text(json.dumps(gd, ensure_ascii=False), encoding="utf-8")  # noqa: E702
    r = subprocess.run([sys.executable, str(STUDIO / "save_deck.py"), "sd", "--from", str(gf)], env=env, cwd=str(ws), capture_output=True, text=True, encoding="utf-8", errors="replace")
    check("save_deck - 정상 도형은 저장(종료 0 · 글 '고침')", r.returncode == 0 and json.loads((ws / "decks" / "sd.json").read_text(encoding="utf-8"))["sheets"][0]["drawings"][0].get("text") == "고침", (r.returncode, r.stdout[-200:], r.stderr[-200:]))

print(f"\n실패 {len(fails)}" if fails else f"\n전부 통과 ({n}사례)")
sys.exit(1 if fails else 0)
