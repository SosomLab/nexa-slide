# -*- coding: utf-8 -*-
"""시트 CSV · TSV 가져오기 · 내보내기(엑셀 '텍스트/CSV' 와 같은 자리).

    to_doc(i, title, data, name)          CSV 바이트 → (시트 문서, warnings) - 서버 /api/decks {action: import, name: *.csv|*.tsv|*.txt}
    export_csv(doc, tab, shown, delim, bom)  탭 하나 → CSV 바이트 - 서버 /api/export/<id>?fmt=csv&tab=&values=shown|raw

가져오기:
- 인코딩: UTF-8 BOM · UTF-16 BOM · BOM 없는 UTF-8 · 안 되면 CP949(한국어 엑셀이 저장한 CSV) - 어느 것으로 읽었는지 warnings 에 한 줄(CP949 일 때)
- 구분자: 이름이 .tsv 면 탭 · 아니면 쉼표 · 탭 · 세미콜론 · 세로줄 가운데 앞 20줄의 열 수가 가장 고른 것
- 따옴표("a,b" · "" = ") 와 따옴표 안 줄바꿈은 csv 모듈 규칙
- 칸 값은 편집기 입력과 같은 규칙(sheet.js setInput · parseNumberText): = 로 시작 = 수식 · ' 로 시작 = 글 · TRUE/FALSE · 숫자(1,234 → #,##0 · 12% → 0%) · 날짜 2026-12-20 → yyyy-mm-dd
내보내기: 보이는 값(표시 형식 - numfmt.py = 화면 nexa-numfmt.js) 또는 원 값(수식은 계산값) · 쉼표/탭/세미콜론 · UTF-8 BOM(엑셀이 한글을 바로 읽는다)."""
import csv
import datetime as dt
import io
import re

import numfmt
import sheet_calc

MAX_ROWS, MAX_COLS = 100000, 1000
DELIMS = (",", "\t", ";", "|")
NUM = re.compile(r"([+-]?)((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d*)?|\.\d+)(?:[eE]([+-]?\d+))?(%?)")
DATE = re.compile(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})")


def decode(data):
    """바이트 → (글, 인코딩 이름)."""
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", "replace"), "utf-8-sig"
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace"), "utf-16"
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("cp949", "replace"), "cp949"


def sniff(text, name=""):
    """구분자 - .tsv 면 탭, 아니면 앞 20줄의 열 수가 가장 고른 것(같으면 쉼표 · 탭 · 세미콜론 · 세로줄 차례)."""
    if str(name).lower().endswith(".tsv"):
        return "\t"
    sample = "\n".join(text.splitlines()[:20])
    best, key = ",", (-1, 0)
    for d in DELIMS:
        try:
            widths = [len(r) for r in csv.reader(io.StringIO(sample), delimiter=d) if r]
        except csv.Error:
            continue
        if not widths or max(widths) <= 1:
            continue
        mode = max(set(widths), key=widths.count)
        k = (widths.count(mode) / len(widths), mode)
        if k > key:
            best, key = d, k
    return best


def cell_of(t):
    """칸 글 → 셀 값(편집기 setInput 과 같은 규칙) - None = 빈 칸."""
    if t is None or t == "":
        return None
    if t[0] == "=" and len(t) > 1:
        return {"f": t}
    if t[0] == "'":
        return t[1:] or None
    s = t.strip()
    if re.fullmatch(r"true|false", s, re.I):
        return s.lower() == "true"
    m = NUM.fullmatch(s)
    if m:
        v = float(m.group(2).replace(",", "")) * (10 ** int(m.group(3)) if m.group(3) else 1)
        v = sheet_calc.fix(-v if m.group(1) == "-" else v)
        if m.group(4):
            v = sheet_calc.fix(v / 100)
        v = int(v) if isinstance(v, float) and v.is_integer() and abs(v) < 1e15 else v
        if m.group(4):
            return {"v": v, "fmt": "0%"}
        return {"v": v, "fmt": "#,##0"} if "," in m.group(2) else v
    m = DATE.fullmatch(s)
    if m and 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(3)) <= 31:
        return {"v": sheet_calc.serial(sheet_calc._ymd(int(m.group(1)), int(m.group(2)), int(m.group(3)))), "fmt": "yyyy-mm-dd"}
    return t


def parse(data, name=""):
    """CSV 바이트 → (탭 cells, warnings, 구분자, 인코딩)."""
    text, enc = decode(data)
    delim = sniff(text, name)
    cells, warnings, cut = {}, [], False
    for r, row in enumerate(csv.reader(io.StringIO(text), delimiter=delim)):
        if r >= MAX_ROWS:
            cut = True
            break
        for c, t in enumerate(row):
            if c >= MAX_COLS:
                cut = True
                break
            v = cell_of(t)
            if v is not None:
                cells[f"{sheet_calc.col_name(c)}{r + 1}"] = v
    if enc == "cp949":
        warnings.append("UTF-8 이 아니어서 CP949(한국어 엑셀 CSV)로 읽었다 - 글자가 깨졌으면 UTF-8 로 저장해 다시 가져오세요")
    if cut:
        warnings.append(f"{MAX_ROWS}행 · {MAX_COLS}열을 넘는 칸은 옮기지 않았다")
    return cells, warnings, delim, enc


def to_doc(i, title, data, name=""):
    """CSV · TSV 바이트 → (시트 문서, warnings). 탭 하나(이름 = 파일 이름) · 수식은 여기서 계산해 둔다."""
    cells, warnings, _, _ = parse(data, name)
    stem = re.sub(r"\.(csv|tsv|txt)$", "", str(name or ""), flags=re.I) or "Sheet1"
    tab = {"id": "t01", "name": re.sub(r"[\[\]:*?/\\]", "_", stem)[:31] or "Sheet1", "cells": cells}
    doc = {"id": i, "title": title, "kind": "sheet", "version": "0.1", "updated": dt.datetime.now().isoformat(timespec="seconds"), "slides": [], "sheets": [tab]}
    if any(isinstance(v, dict) and v.get("f") for v in cells.values()):
        sheet_calc.recalc(doc)
    return doc, warnings


def export_csv(doc, tab=None, shown=True, delim=",", bom=True, encoding="utf-8", lost=None):
    """탭(id · 이름 · 없으면 첫 탭) → CSV 바이트. shown = 보이는 값(표시 형식) · 아니면 원 값(수식은 계산값). 끝 빈 줄 · 열은 넣지 않는다.
    encoding = "utf-8"(bom 이면 BOM - 엑셀이 한글을 바로 읽는다) | "cp949"(한국어 ANSI - BOM 없음 · 못 쓰는 글자는 ? 로 바꾸고 그 수를 lost 목록에 더한다)."""
    sheets = doc.get("sheets") or []
    sh = next((s for s in sheets if tab is not None and (s.get("id") == tab or s.get("name") == tab)), None) or (sheets[0] if sheets else {"cells": {}})
    theme = None
    if doc.get("theme") and shown:  # 셀 스타일(s)의 표시 형식 - 테마가 있을 때만 읽는다(sheet_theme 는 작업 공간을 찾는다)
        import sheet_theme
        theme = sheet_theme.load(doc["theme"])
    grid, mr, mc = {}, -1, -1
    for k, raw in (sh.get("cells") or {}).items():
        p = sheet_calc.parse_ref(k) if re.fullmatch(r"[A-Z]{1,3}\d+", k) else None
        if not p:
            continue
        c = sheet_theme.resolve_cell(theme, raw) if theme else (raw if isinstance(raw, dict) else {"v": raw})
        v = c.get("v")
        if v is None or v == "":
            continue
        if shown:
            t = numfmt.text(v, c.get("fmt") or "General") if not isinstance(v, str) else v
        else:
            t = ("TRUE" if v else "FALSE") if isinstance(v, bool) else sheet_calc.general(v) if isinstance(v, (int, float)) else str(v)
        grid[p] = t
        mr, mc = max(mr, p[0]), max(mc, p[1])
    out = io.StringIO()
    w = csv.writer(out, delimiter=delim, lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
    for r in range(mr + 1):
        w.writerow([grid.get((r, c), "") for c in range(mc + 1)])
    text = out.getvalue()
    if encoding == "cp949":
        n = sum(1 for ch in text if not _cp949_ok(ch))
        if n and lost is not None:
            lost.append(n)
        return text.encode("cp949", "replace")
    return (b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8")


def _cp949_ok(ch):
    try:
        ch.encode("cp949")
        return True
    except UnicodeEncodeError:
        return False
