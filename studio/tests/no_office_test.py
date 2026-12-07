#!/usr/bin/env python3
"""NEXA_SLIDE_NO_OFFICE=1 - XLSX 가져오기가 Excel(COM)을 띄우지 않고 파일 안 그림 길로 간다(5fcd3ff).

- 그림이 든 시트를 export_xlsx 로 만든 뒤 sheet_import.to_doc(asset_root 있음 = 서버 가져오기와 같은 길)로 가져온다.
- 안전장치: sheet_theme 의 shutil 을 가짜로 바꿔 둔다 - 변수 검사가 빠지면 Excel 대신 'which 불림'으로 실패가 드러난다(이 시험은 어떤 경우에도 Excel 을 띄우지 않는다).
- EXCEL.EXE 프로세스 수가 시험 앞뒤로 같고, 그림이 assets/sheets/<id>/ 로 옮겨져 drawings 에 들어오는지 본다.
작업 공간 = 엔진 example(읽기만) · 임시 파일 = tmpfiles.temp_dir."""
import os
import subprocess
import sys
import types
from pathlib import Path

os.environ["NEXA_SLIDE_NO_OFFICE"] = "1"

import testlock  # noqa: F401,E402 - 이 PC 에서 시험은 한 번에 하나

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
STUDIO = Path(__file__).resolve().parents[1]
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
sys.path.insert(0, str(STUDIO))
import export_xlsx as XL  # noqa: E402
import sheet_import as SI  # noqa: E402
import sheet_theme as ST  # noqa: E402
import tmpfiles  # noqa: E402

N = [0, 0]


def check(name, cond, extra=""):
    N[0] += 1
    N[1] += bool(cond)
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:400])


def excel_count():
    if os.name != "nt":
        return 0
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq EXCEL.EXE", "/NH"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return sum(1 for ln in r.stdout.splitlines() if ln.strip().lower().startswith("excel.exe"))


CALLS = []
_real_shutil = ST.shutil
ST.shutil = types.SimpleNamespace(**{k: getattr(_real_shutil, k) for k in dir(_real_shutil) if not k.startswith("__")})
ST.shutil.which = lambda *a, **k: (CALLS.append(a), None)[1]  # 불리면 Excel 길로 들어간 것 - 띄우지는 않는다

SRC_X = "assets/brand/logo.png"  # example 작업 공간의 그림
doc = {"id": "nooff", "title": "NO_OFFICE", "kind": "sheet", "slides": [], "sheets": [{"id": "t1", "name": "탭", "cells": {"A1": "값"}, "drawings": [
    {"type": "image", "id": "i1", "src": SRC_X, "at": "B2", "w": 120, "h": 60, "opacity": 0.7, "crop": [0, 0.2, 0, 0]},
    {"type": "image", "id": "i2", "src": SRC_X, "at": "E2", "w": 80, "h": 80, "effect": "circle"},
]}]}

before = excel_count()
with tmpfiles.temp_dir("nooff") as t:
    p = XL.export(doc, Path(t) / "n.xlsx", macros=False)
    ws = Path(t) / "ws"
    d2, warn = SI.to_doc("nooff", "n", p, ws)
    after = excel_count()
    check("export_shapes 가 Excel 길(pwsh 찾기)로 들어가지 않음", CALLS == [], CALLS)
    check("EXCEL.EXE 수 그대로", after == before, (before, after))
    gx = [o for o in d2["sheets"][0].get("drawings", []) if o.get("type") == "image"]
    check("그림 2개가 파일 안 그림 길로 들어옴", len(gx) == 2, d2["sheets"][0].get("drawings"))
    files = [o.get("src", "") for o in gx]
    check("그림 파일이 assets/sheets/nooff/ 에 있음", all(s.startswith("assets/sheets/nooff/") and (ws / s).is_file() for s in files), files)
    if len(gx) == 2:
        check("투명도 · 자르기 · 효과를 읽음", gx[0].get("opacity") == 0.7 and gx[0].get("crop") == [0, 0.2, 0, 0] and gx[1].get("effect") == "circle", gx)
ST.shutil = _real_shutil

print(f"## RESULT no_office_test {N[1]}/{N[0]}")
sys.exit(0 if N[0] == N[1] else 1)
