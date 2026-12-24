#!/usr/bin/env python3
"""XLSX 도형 · 선 왕복(0.26.68) - export_xlsx 로 내보낸 파일을 NEXA_SLIDE_NO_OFFICE=1 로 다시 가져오면(sheet_import.to_doc · asset_root 있음 = 서버 가져오기와 같은 길)
닫힌 도형 · 글 상자 · 선 · 화살표가 시트 벡터 도형(type shape)으로 돌아온다(_import_pictures → _sp_drawing). 같은 탭의 그림은 전과 같은 파일 이름 · 필드.
- 안전장치: no_office_test 와 같다 - 변수를 먼저 걸고 sheet_theme 의 shutil.which 를 가짜로 바꿔 둔다(Excel 길로 들어가면 'which 불림'으로 드러난다 · 띄우지 않는다).
- EXCEL.EXE 프로세스 수가 시험 앞뒤로 같은지 · 결과가 sheet_doc.validate 를 통과하는지 본다.
작업 공간 = 엔진 example(읽기만) · 임시 파일 = tmpfiles.temp_dir. 순수 검사(메모리)는 xlsx_shape_import_test.py.
  python studio/tests/xlsx_shape_roundtrip_test.py"""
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
import sheet_doc as SD  # noqa: E402
import sheet_import as SI  # noqa: E402
import sheet_theme as ST  # noqa: E402
import tmpfiles  # noqa: E402

N = [0, 0]


def check(name, cond, extra=""):
    N[0] += 1
    N[1] += bool(cond)
    print(("OK  " if cond else "FAIL"), name, "" if cond else str(extra)[:600])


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
SHAPES = [
    {"type": "shape", "id": "s1", "shape": "rect", "at": "B2", "dx": 4, "dy": 6, "w": 160, "h": 80, "fill": "#EEEEEE", "line": {"c": "#0000FF", "w": 2.5, "dash": "dash"}, "text": "가 <b>&\n둘째 줄"},
    {"type": "shape", "id": "s2", "shape": "round", "at": "F2", "w": 120, "h": 60, "fill": "#FF000080", "line": None, "rot": 30, "flipH": True},
    {"type": "shape", "id": "s3", "shape": "ellipse", "at": "B10", "w": 100, "h": 100, "fill": {"gradient": {"angle": 45, "stops": ["#FF0000", "#0000FF"]}},
     "line": {"c": "#333333", "w": 1}, "shadow": {"blur": 8, "dx": 3, "dy": 4, "color": "#222222", "alpha": 0.4}, "link": "https://example.com/c"},
    {"type": "shape", "id": "s4", "shape": "rect", "at": "F10", "w": 120, "h": 50, "radius": 10, "line": {"c": "#00AA00", "w": 1, "dash": "lgDashDot"},
     "effect": "glow", "effectLevel": 1, "effectColor": "#00FF00"},
    {"type": "shape", "id": "s5", "shape": "rect", "at": "B18", "w": 100, "h": 40, "rot": 90, "line": {"c": "#333333", "w": 1}, "link": "#탭!A1"},
    {"type": "shape", "id": "s6", "shape": "rect", "at": "F18", "w": 160, "h": 80, "text": "글 상자", "fill": "#FFFFFF", "line": {"c": "#333333", "w": 1}},
    {"type": "shape", "id": "l1", "shape": "line", "at": "J2", "dx": 4, "dy": 12, "w": 160, "h": 0, "line": {"c": "#000000", "w": 1}},
    {"type": "shape", "id": "l2", "shape": "arrow", "at": "J6", "w": 120, "h": 60, "flip": True, "line": {"c": "#C00000", "w": 2, "dash": "sysDash"}, "head": "both"},
    {"type": "shape", "id": "l3", "shape": "line", "at": "J12", "w": 100, "h": 40, "line": {"c": "#0000FF80", "w": 1.5},
     "arrowStart": {"type": "oval", "size": "sm"}, "arrowEnd": {"type": "stealth", "size": "lg"}},
    {"type": "shape", "id": "l4", "shape": "arrow", "at": "J18", "w": 100, "h": 40, "line": {"c": "#000000", "w": 1}},
    {"type": "shape", "id": "l5", "shape": "arrow", "at": "J22", "w": 100, "h": 40, "line": {"c": "#000000", "w": 1}, "head": "none"},
]
IMG = {"type": "image", "id": "i1", "src": SRC_X, "at": "N2", "w": 120, "h": 60, "opacity": 0.7}
doc = {"id": "shaprt", "title": "도형 왕복", "kind": "sheet", "slides": [], "sheets": [{"id": "t1", "name": "탭", "cells": {"A1": "값"}, "drawings": [IMG] + SHAPES}]}
check("원본 문서가 검사 통과", SD.validate(doc) is None, SD.validate(doc))

# 내보내기의 역이 정확하지 않은 필드(xlsx_shape_import_test 13 과 같은 기대) - dx · dy 없음 = 0 · 글 상자 align 은 버린다
WANT = {s["id"]: {"dx": 0, "dy": 0, **{k: v for k, v in s.items() if k not in ("type", "id")}} for s in SHAPES}

before = excel_count()
with tmpfiles.temp_dir("shaprt") as t:
    p = XL.export(doc, Path(t) / "s.xlsx", macros=False)
    ws = Path(t) / "ws"
    d2, warn = SI.to_doc("shaprt", "s", p, ws)
    after = excel_count()
    check("export_shapes 가 Excel 길(pwsh 찾기)로 들어가지 않음", CALLS == [], CALLS)
    check("EXCEL.EXE 수 그대로", after == before, (before, after))
    drs = d2["sheets"][0].get("drawings") or []
    gx = [o for o in drs if o.get("type") == "image"]
    sx = [o for o in drs if o.get("type") == "shape"]
    check("그림 하나 - 전과 같은 이름 d01-01 · 투명도", len(gx) == 1 and gx[0].get("src") == "assets/sheets/shaprt/d01-01.png" and gx[0].get("opacity") == 0.7
          and (ws / gx[0]["src"]).is_file(), gx)
    check(f"도형 {len(SHAPES)}개가 벡터 도형으로 · id = shape1~", len(sx) == len(SHAPES) and [o["id"] for o in sx] == [f"shape{i + 1}" for i in range(len(SHAPES))], sx)
    check("경고에 도형 건너뜀 · 근사 줄이 없음", not any("도형" in w for w in warn), warn)
    for s, b in zip(SHAPES, sx):
        got = {k: v for k, v in b.items() if k not in ("type", "id")}
        check(f"왕복 {s['id']} {s['shape']}", got == WANT[s["id"]], (got, WANT[s["id"]]))
    v = SD.validate(d2)
    check("가져온 문서가 sheet_doc.validate 를 통과", v is None, v)
ST.shutil = _real_shutil

print(f"## RESULT xlsx_shape_roundtrip_test {N[1]}/{N[0]}")
sys.exit(0 if N[0] == N[1] else 1)
