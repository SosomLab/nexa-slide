# -*- coding: utf-8 -*-
"""import_pptx --deck --force 로 있는 덱을 덮을 때(5ef42dc) - 직전 판이 .history/<덱>/*-import.json 에 남고(내용 같음) 원장에 한 줄
(origin external · action import · before.backup) · 새 덱은 백업 · 원장 줄 없이 그냥 쓴다 · --force 없이 있으면 거절.
시험 폴더(NEXA_TEST_DIR 또는 Temp/nexa-slide-tests/impforce)에 엔진 example 을 복사해 쓴다. python-pptx 가 필요하다(없으면 SKIP)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
STUDIO = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests") / "impforce"
if WORK.exists():
    shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True, exist_ok=True)
WS = WORK / "ws"
shutil.copytree(STUDIO.parent / "example", WS, ignore=shutil.ignore_patterns("out", ".history"))
ENV = {**os.environ, "NEXA_SLIDE_WORKSPACE": str(WS), "NEXA_SLIDE_USER_DIR": str(WORK / "user"), "NEXA_SLIDE_PROJECTS": str(WORK / "projects"), "PYTHONIOENCODING": "utf-8"}
FAILS, N = [], [0]

try:
    import pptx  # noqa: F401
except ImportError:
    print("SKIP python-pptx 없음")
    sys.exit(0)


def check(name, cond, extra=""):
    N[0] += 1
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[-400:])
    if not cond:
        FAILS.append(name)


def run(*args):
    r = subprocess.run([sys.executable, str(STUDIO / args[0]), *args[1:]], env=ENV, cwd=str(WS), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    return r.returncode, r.stdout + r.stderr


def ledger_rows(deck):
    sys.path.insert(0, str(STUDIO))
    os.environ.update({k: v for k, v in ENV.items() if k.startswith("NEXA_SLIDE")})
    import ledger
    return ledger.read(deck)


DECKS = WS / "decks"
SRC = WS / "out" / "attach" / "impold" / "demo.pptx"  # import_pptx 는 작업 공간 안의 파일만 연다
SRC.parent.mkdir(parents=True, exist_ok=True)
rc, out = run("export_pptx.py", "demo", "--out", str(SRC))
check("견본 PPTX 만들기(export_pptx demo)", rc == 0 and SRC.is_file(), out)

# (a) 새 덱 - 백업 · 원장 줄 없이 쓴다
rc, out = run("import_pptx.py", str(SRC), "--deck", "impnew")
check("(a) 새 덱 impnew - 만들어짐", rc == 0 and (DECKS / "impnew.json").is_file(), out)
check("(a) 새 덱은 .history 백업 없음", not (DECKS / ".history" / "impnew").exists() or not list((DECKS / ".history" / "impnew").glob("*-import.json")))

# (b) 있는 덱 · --force 없이 → 거절 · 그대로
DECKS.joinpath("impold.json").write_text(json.dumps({"id": "impold", "title": "사람이 고친 덱", "slides": [{"id": "s1", "elements": [{"id": "e1", "type": "text", "x": 0, "y": 0, "w": 100, "h": 40, "text": "사람 글"}]}]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
before = DECKS.joinpath("impold.json").read_bytes()
rc, out = run("import_pptx.py", str(SRC), "--deck", "impold")
check("(b) --force 없이 있는 덱 → 거절(종료 코드 0 아님) · 파일 그대로", rc != 0 and DECKS.joinpath("impold.json").read_bytes() == before, out)

# (c) --force → 직전 판 백업(-import) · 원장 한 줄
rc, out = run("import_pptx.py", str(SRC), "--deck", "impold", "--force")
after = DECKS.joinpath("impold.json").read_bytes()
check("(c) --force → 덮어씀(내용 바뀜)", rc == 0 and after != before, out)
baks = sorted((DECKS / ".history" / "impold").glob("*-import.json"))
check("(c) .history/impold/*-import.json 하나 · 내용이 직전 판과 같음", len(baks) == 1 and baks[0].read_bytes() == before, [b.name for b in baks])
rows = [e for e in ledger_rows("impold") if e.get("action") == "import"]
r = rows[-1] if rows else {}
check("(c) 원장에 import 한 줄 · origin external · before.backup = 그 백업 이름",
      len(rows) == 1 and r.get("origin") == "external" and (r.get("before") or {}).get("backup") == (baks[0].name if baks else None), r)

print(f"요약: {N[0] - len(FAILS)}/{N[0]} 통과")
sys.exit(1 if FAILS else 0)
