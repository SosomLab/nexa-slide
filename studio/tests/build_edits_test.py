# -*- coding: utf-8 -*-
"""build_deck 사람 편집 검사 확대 확인. 59feb7b - 시험 폴더(NEXA_TEST_DIR 또는 Temp/nexa-slide-tests/build18)에 엔진 example 복사"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
import os  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402

import testlock  # noqa: F401,E402 - 이 PC 에서 시험은 한 번에 하나

STUDIO = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests") / "build18"
if WORK.exists():
    shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True, exist_ok=True)
EX = STUDIO.parent / "example"
WS = WORK / "ws"
if not WS.exists():
    shutil.copytree(EX, WS, ignore=shutil.ignore_patterns("out", ".history"))
ENV = {**os.environ, "NEXA_SLIDE_WORKSPACE": str(WS), "PYTHONIOENCODING": "utf-8"}
sys.path.insert(0, str(STUDIO))
os.environ["NEXA_SLIDE_WORKSPACE"] = str(WS)
import ledger  # noqa: E402

FAILS, N = [], [0]


def check(name, cond, extra=""):
    N[0] += 1
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[-400:])
    if not cond:
        FAILS.append(name)


def build(*args):
    r = subprocess.run([sys.executable, str(STUDIO / "build_deck.py"), "demo", *args], env=ENV, cwd=str(WS), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


deck = WS / "decks" / "demo.json"
last = WS / "decks" / ".history" / "demo" / "last-build.json"
rc, out = build("--force")
check("처음 다시 만들기 통과 · 마지막 빌드 기록", rc == 0 and last.is_file(), out)
rc, out = build("--force")
check("고친 것이 없으면 다시 만들기 통과", rc == 0, out)
d = json.loads(deck.read_text(encoding="utf-8"))
d["slides"][0]["transition"] = "fade"
deck.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
rc, out = build("--force")
check("장 속성만 고쳐도 멈춘다", rc != 0 and "장 속성 transition" in out, out)
d["slides"][0].pop("transition")
d["title"] = (d.get("title") or "") + " 고침"
deck.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
rc, out = build("--force")
check("덱 설정(제목)만 고쳐도 멈춘다", rc != 0 and "덱 설정 title" in out, out)
if len(d["slides"]) > 2:
    d2 = json.loads(last.read_text(encoding="utf-8"))
    d2["slides"][0], d2["slides"][1] = d2["slides"][1], d2["slides"][0]
    deck.write_text(json.dumps(d2, ensure_ascii=False, indent=1), encoding="utf-8")
    rc, out = build("--force")
    check("슬라이드 순서만 바꿔도 멈춘다", rc != 0 and "슬라이드 순서" in out, out)
rc, out = build("--force", "--discard-edits")
check("--discard-edits 는 전처럼 덮는다", rc == 0, out)
# 마지막 빌드 기록이 없고 원장에 사람 저장이 있다
last.unlink()
old = json.loads(deck.read_text(encoding="utf-8"))
new = json.loads(deck.read_text(encoding="utf-8"))
new["slides"][0]["elements"][0]["x"] = (new["slides"][0]["elements"][0].get("x") or 0) + 0.1
deck.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
ledger.record("demo", old, {"ver": "1", "size": 1, "hash": "sha256:x", "backup": "x.json"}, new, ledger.meta(deck), "editor", "exact", "save", {})
rc, out = build("--force")
check("마지막 빌드 기록이 없어도 원장에 사람 저장이 있으면 멈춘다", rc != 0 and "편집기에서 저장한 기록이 1번" in out, out)
rc, out = build("--force", "--discard-edits")
check("--discard-edits 로 덮고 나면 다시 통과", rc == 0 and build("--force")[0] == 0, out)
print(f"요약: {N[0] - len(FAILS)}/{N[0]} 통과")
sys.exit(1 if FAILS else 0)
