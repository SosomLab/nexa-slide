# -*- coding: utf-8 -*-
"""시트 문서(kind sheet) JSON → 엑셀 .xlsx (XlsxWriter - python-pptx 의존성으로 이미 설치돼 있다).

    python3 studio/export_xlsx.py <id>              # → out/<id>.xlsx (문서에 매크로(macros.vba)가 있으면 out/<id>.xlsm)
    python3 studio/export_xlsx.py <id> --no-macros  # 매크로를 빼고 out/<id>.xlsx
    python3 studio/export_xlsx.py <id> --out x.xlsx

형식은 docs/sheets.md. 수식(f)은 수식 그대로, 마지막 계산값(v)을 캐시로 넣어 엑셀이 열기 전에도 값이 보이게 한다.
열 너비·행 높이는 px 그대로(set_column_pixels·set_row_pixels).
테마(theme)가 있으면 셀 스타일(s)·팔레트 이름을 sheet_theme.resolve_cell 로 풀고(화면 sheet.js 와 같은 규칙), 테마 글꼴을 기본 글꼴로,
탭의 grid(눈금선)·print(인쇄)·drawings(그림)도 옮긴다.
"""
import argparse
import re
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT, load_deck, safe_id  # noqa: E402
import shape_style  # noqa: E402
import sheet_calc  # noqa: E402
import sheet_theme  # noqa: E402
import tmpfiles  # noqa: E402
import xlsx_comments  # noqa: E402

import xlsxwriter  # noqa: E402  (python-pptx 의존성)
from xlsxwriter.utility import xl_cell_to_rowcol, xl_col_to_name  # noqa: E402

CELL = re.compile(r"^([A-Z]{1,3})([1-9][0-9]*)$")
ALIGN = {"left": "left", "center": "center", "right": "right", "fill": "fill", "justify": "justify", "distributed": "distributed"}  # 채우기 · 양쪽 맞춤 · 균등 분할
VALIGN = {"top": "top", "middle": "vcenter", "bottom": "bottom", "justify": "vjustify", "distributed": "vdistributed"}
HEX8 = re.compile(r"^#[0-9a-fA-F]{8}$")
HEX = re.compile(r"^#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?$")


FMT_WARNED = set()
_FMT_DONE = {}  # 형식 코드 → to_excel 결과(같은 코드를 칸마다 다시 풀던 시간 - 알림은 처음 한 번 뒤로는 FMT_WARNED 가 막으니 결과만 기억해도 같다)


def xl_fmt(code):
    """표시 형식 → Excel 이 파일에서 받는 꼴(numfmt.to_excel). 고칠 수 없어 General 로 바꾼 것은 한 번만 알린다(stderr)."""
    if isinstance(code, str) and code in _FMT_DONE:
        return _FMT_DONE[code]
    import numfmt
    w = []
    out = numfmt.to_excel(code, w)
    for x in w:
        if x not in FMT_WARNED:
            FMT_WARNED.add(x)
            print("  " + x, file=sys.stderr)
    if isinstance(code, str):
        _FMT_DONE[code] = out
    return out


def rgb6(c):
    """XLSX 칸 색에는 투명도가 없다 - "#RRGGBBAA"(슬라이드 표 칸 채움의 투명도 · PG-194)는 색 부분만. 그 밖의 값은 그대로"""
    return c[:7] if isinstance(c, str) and HEX8.match(c) else c


def col_index(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def sheet_name(name, used):
    """엑셀 탭 이름 규칙 - 31자, []:*?/\\ 금지, 중복 금지."""
    s = re.sub(r"[\[\]:*?/\\]", " ", str(name or "")).strip()[:31] or "Sheet"
    base, k = s, 2
    while s.lower() in used:
        tail = f" ({k})"
        s, k = base[:31 - len(tail)] + tail, k + 1
    used.add(s.lower())
    return s


ROLES = ("body", "heading", "mono")


def font_names(deck, theme):
    """(문서 기본 글꼴 이름 또는 None, 역할 → 글꼴 이름) - 화면(sheet.js baseFamily·cellFamily)과 같은 순서:
    문서 fontPreset 세트의 본문 > 테마 font > (엑셀 기본 - 가져온 문서의 font.name 은 쓰지 않는다). 역할은 문서 세트, 없으면 작업 공간 세트.
    엑셀 칸 글꼴은 이름 하나라 한글 글꼴(ea)을, 없으면 latin 을 쓴다. docs/fonts.md"""
    from common import preset_fonts, tokens
    pf = preset_fonts(deck.get("fontPreset")) if deck.get("fontPreset") else None
    fs = pf or (tokens().get("fonts") or {})
    name = lambda r: (r or {}).get("ea") or (r or {}).get("latin")  # noqa: E731
    roles = {k: name(fs.get(k) or fs.get("body")) for k in ROLES}
    base = name(pf.get("body")) if pf else (theme or {}).get("font")
    return base, roles


UNDERLINE = {True: 1, "double": 2, "singleAccounting": 33, "doubleAccounting": 34}  # 셀 키 u → XlsxWriter underline
# 채움 무늬(patternFill patternType) → XlsxWriter pattern 번호(1 = solid 는 fill)
PATTERNS = {"mediumGray": 2, "darkGray": 3, "lightGray": 4, "darkHorizontal": 5, "darkVertical": 6, "darkDown": 7, "darkUp": 8, "darkGrid": 9, "darkTrellis": 10,
            "lightHorizontal": 11, "lightVertical": 12, "lightDown": 13, "lightUp": 14, "lightGrid": 15, "lightTrellis": 16, "gray125": 17, "gray0625": 18}


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def cell_format(c):
    """셀 객체(테마를 푼 것) → XlsxWriter 서식 속성(없으면 빈 dict)."""
    if not isinstance(c, dict):
        return {}
    f = {}
    if c.get("b"):
        f["bold"] = True
    if c.get("i"):
        f["italic"] = True
    if c.get("u"):
        f["underline"] = UNDERLINE.get(c["u"], 1) if isinstance(c["u"], (bool, str)) else 1  # true = 한 줄 · "double" 이중 · 회계용
    if c.get("strike"):
        f["font_strikeout"] = True
    if c.get("va") in ("super", "sub"):  # 위 · 아래 첨자
        f["font_script"] = 1 if c["va"] == "super" else 2
    if c.get("color"):
        f["font_color"] = rgb6(c["color"])
    if c.get("fill"):
        f["bg_color"], f["pattern"] = rgb6(c["fill"]), 1
    pat = c.get("pat") if isinstance(c.get("pat"), dict) else None
    if pat and PATTERNS.get(pat.get("t")):  # 채움 무늬 - 무늬 색(fg) · 바탕 색(bg) · 단색 채움(fill)보다 먼저
        f["pattern"] = PATTERNS[pat["t"]]
        f.pop("bg_color", None)
        if HEX.match(str(pat.get("fg") or "")):
            f["fg_color"] = rgb6(pat["fg"])
        if HEX.match(str(pat.get("bg") or "")):
            f["bg_color"] = rgb6(pat["bg"])
    dg = c.get("diag") if isinstance(c.get("diag"), dict) else None
    if dg and (dg.get("up") or dg.get("down")):  # 대각선 테두리 - 1 ↗ · 2 ↘ · 3 둘 다
        f["diag_type"] = (1 if dg.get("up") else 0) + (2 if dg.get("down") else 0)
        f["diag_border"] = border_style(dg) or 1
        f["diag_color"] = rgb6(dg["c"]) if HEX.match(str(dg.get("c") or "")) else "#000000"
    if c.get("align") in ALIGN:
        f["align"] = ALIGN[c["align"]]
    if c.get("valign") in VALIGN:
        f["valign"] = VALIGN[c["valign"]]
    if c.get("size"):
        f["font_size"] = float(c["size"])
    if c.get("font"):  # 셀 글꼴 - export() 가 역할(body·heading·mono)을 글꼴 이름으로 풀어 둔다
        f["font_name"] = str(c["font"])
    if c.get("wrap"):
        f["text_wrap"] = True
    if _num(c.get("indent")) and c["indent"] > 0:  # 들여쓰기 단계(0~15)
        f["indent"] = int(min(15, c["indent"]))
    if c.get("vert"):  # 세로 쌓기 = 회전 270(XlsxWriter) → 파일 textRotation 255
        f["rotation"] = 270
    elif _num(c.get("rot")) and c["rot"]:  # 글 회전 -90~90(위로 +)
        f["rotation"] = int(max(-90, min(90, c["rot"])))
    if c.get("shrink"):  # 셀에 맞춤
        f["shrink"] = True
    if c.get("unlock"):  # 잠금 풀린 칸(시트 보호 때 고칠 수 있다 - 엑셀 기본은 잠김)
        f["locked"] = False
    if c.get("hideF"):  # 수식 숨김(시트 보호 때 수식 줄에 보이지 않는다)
        f["hidden"] = True
    if c.get("fmt"):
        f["num_format"] = xl_fmt(str(c["fmt"]))  # Excel 이 받는 꼴로(numfmt.to_excel - 한국어 색 · 오전/오후 · 따옴표 없는 한글 · 소문자 e+)
    bd = c.get("bd")
    if isinstance(bd, str) and bd:  # 네 변 가는 선
        bd = {k: bd for k in ("t", "r", "b", "l")}
    if isinstance(bd, dict):
        for k, side in (("t", "top"), ("r", "right"), ("b", "bottom"), ("l", "left")):
            v = bd.get(k)
            if isinstance(v, dict):  # {c, w(pt), dash} - 굵기 · 모양이 있는 변(PG-194)
                st = border_style(v)
                if st:
                    f[side], f[f"{side}_color"] = st, v.get("c") or "#000000"
            elif v:
                f[side], f[f"{side}_color"] = 1, v
    return f


def border_style(v):
    """칸 테두리 변 {c, w(pt), dash} → XlsxWriter 테두리 번호(0 = 선 없음) - 실선 w≤1 thin(1) · ≤2 medium(2) · 그 밖 thick(5) /
    dash w≤1 dashed(3) · 그 밖 mediumDashed(8) / dot dotted(4). 시트 복사의 Excel XML(nexa-clip xlsBorder)과 같은 나눔"""
    try:
        w = float(v.get("w") if v.get("w") is not None else 0.75)
    except (TypeError, ValueError):
        w = 0.75
    if w <= 0:
        return 0
    if v.get("dbl"):  # 이중선(가져온 double - 화면은 두 줄로)
        return 6
    if v.get("dash") == "dot":
        return 4
    if v.get("dash") == "dash":
        return 3 if w <= 1 else 8
    return 1 if w <= 1 else 2 if w <= 2 else 5


LINK_COLOR = "#0563C1"  # 링크 칸의 기본 모양(엑셀 '하이퍼링크' 스타일 · 화면 sheet.js cellStyle 과 같다) - 글자색 · 밑줄을 따로 주지 않은 칸만


def rich_ok(d):
    """칸 runs 를 rich string 으로 쓸 수 있나 - 수식이 아니고 글 값 = 조각 글을 이은 것 · 조각 둘 이상(엑셀 rich string 은 둘 이상)."""
    runs, v = d.get("runs"), d.get("v")
    return (isinstance(runs, list) and not d.get("f") and isinstance(v, str) and len([x for x in runs if isinstance(x, dict) and x.get("t")]) >= 2
            and all(isinstance(x, dict) for x in runs) and "".join(str(x.get("t") or "") for x in runs) == v)


def run_props(run, cell=None):
    """조각 서식 → XlsxWriter 글꼴 속성(없으면 {} - 칸 서식 그대로)."""
    p = {}
    for k, key, on in (("b", "bold", True), ("i", "italic", True), ("u", "underline", 1), ("s", "font_strikeout", True)):
        if run.get(k):
            p[key] = on
        elif run.get(k) is False:  # 칸 글꼴이 켠 것을 이 조각만 끔(가져온 Excel rich text)
            p[key] = 0 if k == "u" else False
    if isinstance(run.get("c"), str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", run["c"]):
        p["font_color"] = run["c"]
    if isinstance(run.get("size"), (int, float)) and run["size"] > 0:
        p["font_size"] = run["size"]
    if isinstance(run.get("font"), str) and run["font"]:
        p["font_name"] = run["font"]
    if run.get("sup") or run.get("sub"):
        p["font_script"] = 1 if run.get("sup") else 2
    if p and isinstance(cell, dict):  # 엑셀 조각 서식은 절대값 - 조각이 적지 않은 것은 칸 글꼴을 이어받게 채운다(우리 모형은 이어받기)
        for k, ck, key in (("b", "b", "bold"), ("i", "i", "italic"), ("s", "strike", "font_strikeout")):  # 칸의 취소선 키는 strike(s 는 스타일 이름)
            if k not in run and cell.get(ck):
                p[key] = True
        if "u" not in run and cell.get("u"):
            p["underline"] = 2 if cell.get("u") == "double" else 1
        if "c" not in run and isinstance(cell.get("color"), str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", cell["color"]):
            p["font_color"] = cell["color"]
        if "size" not in run and isinstance(cell.get("size"), (int, float)) and cell["size"] > 0:
            p["font_size"] = cell["size"]
        if "font" not in run and isinstance(cell.get("font"), str) and cell["font"]:
            p["font_name"] = cell["font"]
    return p


def link_url(link):
    """셀 키 link → XlsxWriter Url 글(못 쓰는 꼴이면 None) - "#탭!A1"·"#A1"·"#이름" = 문서 안 위치(internal:) · www. 는 http:// 를 붙이고 ·
    https:// · mailto: · ftp:// 같은 주소는 그대로 · 그 밖(경로)은 다른 파일(external:)"""
    u = str(link or "").strip()
    if not u:
        return None
    if u.startswith("#"):
        return "internal:" + u[1:] if len(u) > 1 else None
    if re.match(r"(?i)www\.", u):
        return "http://" + u
    if u.lower().startswith("mailto:") or "://" in u:
        return u
    return "external:" + u


def put_link(ws, r, c, d):
    """칸 링크(셀 키 link · linkTip) → 시트 <hyperlinks> - 칸 값 · 수식 · 서식은 위에서 쓴 그대로 두고 링크만 더한다(write_url 은 값을 글로 덮는다).
    XlsxWriter 의 링크 목록(hyperlinks)에 직접 넣는다 - 글이 아닌 칸(수 · 수식)은 XlsxWriter 가 display 를 붙인다"""
    from xlsxwriter.url import Url
    u = link_url(d.get("link"))
    if not u:
        return
    try:
        url = Url(u)
    except ValueError as e:
        print(f"  링크를 쓰지 못했다({xl_rowcol_to_cell(r, c)}): {e}", file=sys.stderr)
        return
    v = d.get("v")
    url._text = str(v) if v not in (None, "") else str(d.get("link"))
    if d.get("linkTip"):
        url._tip = str(d["linkTip"])[:255]
    ws.hlink_count += 1
    ws.hyperlinks[r][c] = url


DV_TYPES = {"any": "any", "whole": "integer", "decimal": "decimal", "date": "date", "time": "time", "textLength": "length", "custom": "custom"}
DV_OPS = {"between": "between", "notBetween": "not between", "eq": "==", "ne": "!=", "gt": ">", "lt": "<", "ge": ">=", "le": "<="}


def dv_option(dv):
    """탭 validations 항목 → XlsxWriter data_validation 옵션(못 쓰는 꼴이면 None). type 이 없으면 목록(list · source - 전과 같은 옵션).
    v1 · v2 = 수 또는 수식 글(= 없이 · 참조 $A$1 · 날짜/시간은 엑셀 일련번호) · 입력 메시지 prompt{title, text} · 오류 error{title, text, style stop|warning|information} ·
    blank:false(빈 칸 무시 끔) · noDrop(드롭다운 감춤) · noPrompt · noError - 있을 때만 옵션에 넣는다(예전 문서의 출력은 그대로)"""
    t = dv.get("type") or ("list" if dv.get("list") or dv.get("source") else None)
    val = lambda v: v if _num(v) else str(v)  # noqa: E731
    if t == "list":
        opt = {"validate": "list", "source": dv["list"]} if dv.get("list") else {"validate": "list", "source": "=" + str(dv.get("source") or "").lstrip("=")} if dv.get("source") else None
        if opt and isinstance(opt["source"], list) and sum(len(str(x)) + 1 for x in opt["source"]) > 255:
            opt = None  # 엑셀 목록은 255자까지 - 넘으면 범위 참조로 둬야 한다(가져온 것은 보통 범위)
    elif t in DV_TYPES:
        opt = {"validate": DV_TYPES[t]}
        if t == "custom":
            if dv.get("v1") in (None, ""):
                return None
            opt["value"] = "=" + str(dv["v1"]).lstrip("=")
        elif t != "any":
            op = dv.get("op") or "between"
            if op not in DV_OPS or dv.get("v1") in (None, ""):
                return None
            opt["criteria"], opt["value"] = DV_OPS[op], val(dv["v1"])
            if op in ("between", "notBetween"):
                if dv.get("v2") in (None, ""):
                    return None
                opt["maximum"] = val(dv["v2"])
    else:
        return None
    if not opt:
        return None
    if dv.get("blank") is False:
        opt["ignore_blank"] = False
    if dv.get("noDrop"):
        opt["dropdown"] = False
    if dv.get("noPrompt"):
        opt["show_input"] = False
    if dv.get("noError"):
        opt["show_error"] = False
    pr, er = dv.get("prompt") if isinstance(dv.get("prompt"), dict) else {}, dv.get("error") if isinstance(dv.get("error"), dict) else {}
    if pr.get("title"):
        opt["input_title"] = str(pr["title"])[:32]
    if pr.get("text"):
        opt["input_message"] = str(pr["text"])[:255]
    if er.get("title"):
        opt["error_title"] = str(er["title"])[:32]
    if er.get("text"):
        opt["error_message"] = str(er["text"])[:255]
    if er.get("style") in ("warning", "information"):
        opt["error_type"] = er["style"]
    if t == "any" and not (pr.get("title") or pr.get("text")):
        return None  # 모든 값 + 메시지 없음 = 규칙 없음
    return opt


MARGINS = {"l": 0.7, "r": 0.7, "t": 0.75, "b": 0.75, "h": 0.3, "f": 0.3}  # 엑셀 · XlsxWriter 기본 여백(인치)
COLS_RE = re.compile(r"^\$?([A-Z]{1,3}):\$?([A-Z]{1,3})$")
ROWS_RE = re.compile(r"^\$?(\d+):\$?(\d+)$")


def print_setup(ws, pr):
    """탭 print 의 페이지 설정(landscape · fitWidth/fitHeight 는 부르는 쪽) - 용지 · 여백 · 배율 · 인쇄 영역 · 제목 행/열 · 수동 쪽 나누기 · 머리글/바닥글 ·
    눈금선/머리글 인쇄 · 가운데 맞춤. 키가 있을 때만 부른다(예전 문서의 출력은 그대로)"""
    try:
        if _num(pr.get("paper")) and pr["paper"] > 0:
            ws.set_paper(int(pr["paper"]))
        if _num(pr.get("scale")) and 10 <= pr["scale"] <= 400:
            ws.set_print_scale(int(pr["scale"]))
        mg = pr.get("margins") if isinstance(pr.get("margins"), dict) else None
        if mg:
            m = {k: float(mg[k]) if _num(mg.get(k)) else d for k, d in MARGINS.items()}
            ws.set_margins(m["l"], m["r"], m["t"], m["b"])
        if pr.get("header") or (mg and _num(mg.get("h"))):
            ws.set_header(str(pr.get("header") or ""), {"margin": float(mg["h"]) if mg and _num(mg.get("h")) else MARGINS["h"]})
        if pr.get("footer") or (mg and _num(mg.get("f"))):
            ws.set_footer(str(pr.get("footer") or ""), {"margin": float(mg["f"]) if mg and _num(mg.get("f")) else MARGINS["f"]})
        if pr.get("area") and FREF.fullmatch(str(pr["area"]).replace("$", "")):
            ws.print_area(str(pr["area"]).replace("$", ""))
        m = ROWS_RE.match(str(pr.get("titleRows") or ""))
        if m:  # 제목 행 반복 "1:2"(1부터) → _xlnm.Print_Titles
            ws.repeat_rows(int(m.group(1)) - 1, int(m.group(2)) - 1)
        m = COLS_RE.match(str(pr.get("titleCols") or ""))
        if m:
            ws.repeat_columns(col_index(m.group(1)), col_index(m.group(2)))
        bk = pr.get("breaks") if isinstance(pr.get("breaks"), dict) else {}
        rows = sorted({int(x) for x in bk.get("rows") or [] if _num(x) and x > 0})
        cols = sorted({int(x) for x in bk.get("cols") or [] if _num(x) and x > 0})
        if rows:  # 수동 쪽 나누기 - n 번째 행(열) 뒤에서 나눈다
            ws.set_h_pagebreaks(rows)
        if cols:
            ws.set_v_pagebreaks(cols)
        if pr.get("gridlines"):  # 눈금선 인쇄(화면 눈금선 grid 와 따로)
            ws.print_gridlines, ws.print_options_changed = 1, True
        if pr.get("headings"):  # 행 · 열 머리글 인쇄
            ws.print_row_col_headers()
        if pr.get("centerH"):
            ws.center_horizontally()
        if pr.get("centerV"):
            ws.center_vertically()
    except Exception as e:  # noqa: BLE001 - 잘못된 값은 그 설정만 빠진다
        print(f"  페이지 설정 일부를 쓰지 못했다: {e}", file=sys.stderr)


# 시트 보호에서 허용할 것(탭 protect.allow - 엑셀 속성 이름) → XlsxWriter protect 옵션. allow 가 없으면 엑셀 기본(잠긴 칸 · 안 잠긴 칸 고르기만)
PROTECT = {"objects": "objects", "scenarios": "scenarios", "formatCells": "format_cells", "formatColumns": "format_columns", "formatRows": "format_rows",
           "insertColumns": "insert_columns", "insertRows": "insert_rows", "insertHyperlinks": "insert_hyperlinks", "deleteColumns": "delete_columns", "deleteRows": "delete_rows",
           "selectLockedCells": "select_locked_cells", "selectUnlockedCells": "select_unlocked_cells", "sort": "sort", "autoFilter": "autofilter", "pivotTables": "pivot_tables"}
PROTECT_DEF = ("selectLockedCells", "selectUnlockedCells")


def protect_sheet(ws, pt, idx, fixes):
    """탭 protect {allow?, pw?} → 시트 보호. 암호는 가져온 해시를 그대로 둘 뿐(이 편집기는 암호를 만들거나 검사하지 않는다) -
    옛 해시 pw.legacy 는 XlsxWriter 의 password 자리에, 새 해시(pw.alg · hash · salt · spin)는 닫은 뒤 <sheetProtection> 에 속성으로 더한다(fixes)"""
    allow = pt.get("allow") if isinstance(pt.get("allow"), list) else list(PROTECT_DEF)
    ws.protect("", {v: (k in allow) for k, v in PROTECT.items()})
    pw = pt.get("pw") if isinstance(pt.get("pw"), dict) else {}
    if re.fullmatch(r"[0-9A-Fa-f]{1,4}", str(pw.get("legacy") or "")):
        ws.protect_options["password"] = str(pw["legacy"]).upper()
    if pw.get("hash") and pw.get("alg"):
        from xml.sax.saxutils import quoteattr
        extra = "".join(f" {a}={quoteattr(str(pw[k]))}" for a, k in (("algorithmName", "alg"), ("hashValue", "hash"), ("saltValue", "salt"), ("spinCount", "spin")) if pw.get(k) not in (None, ""))
        part = f"xl/worksheets/sheet{idx}.xml"
        prev = fixes.get(part)
        fixes[part] = lambda t, prev=prev, extra=extra: (lambda s: s.replace("<sheetProtection ", "<sheetProtection" + extra + " ", 1))(prev(t) if prev else t)


def outline_set(ws, ol):
    """탭 outline {rows{"5": 수준}, cols{"B": 수준}, closedRows[…], closedCols[…], above, left} → set_row/set_column 의 level · collapsed + outline_settings.
    수준 1~7(엑셀) · closed = 접힌 그룹의 요약 줄(엑셀 collapsed 속성 - 그룹 바로 아래 행 · 오른쪽 열) · 그룹 안 행의 숨김은 hiddenRows 가 정한다"""
    rows = {int(k) - 1: max(0, min(7, int(v))) for k, v in (ol.get("rows") or {}).items() if str(k).isdigit() and _num(v)}
    closed_r = {int(k) - 1 for k in ol.get("closedRows") or [] if str(k).isdigit()}
    for r in sorted(set(rows) | closed_r):
        ri = ws.row_info.get(r)
        ws.set_row_pixels(r, ri.height if ri else None, ri.row_format if ri else None, {"hidden": bool(ri and ri.hidden), "level": rows.get(r, ri.level if ri else 0), "collapsed": r in closed_r})  # row_info 높이는 px
    cols = {col_index(k): max(0, min(7, int(v))) for k, v in (ol.get("cols") or {}).items() if re.fullmatch(r"[A-Z]{1,3}", str(k)) and _num(v)}
    closed_c = {col_index(k) for k in ol.get("closedCols") or [] if re.fullmatch(r"[A-Z]{1,3}", str(k))}
    for c in sorted(set(cols) | closed_c):
        ci = ws.col_info.get(c)
        ws.set_column_pixels(c, c, ci.width if ci else None, ci.column_format if ci else None, {"hidden": bool(ci and ci.hidden), "level": cols.get(c, ci.level if ci else 0), "collapsed": c in closed_c})  # col_info 너비는 px
    if ol.get("above") or ol.get("left"):  # 요약 행이 그룹 위 · 요약 열이 그룹 왼쪽(엑셀 기본은 아래 · 오른쪽)
        ws.outline_settings(True, not ol.get("above"), not ol.get("left"), False)


CF_CRIT = {"gt": ">", "ge": ">=", "lt": "<", "le": "<=", "eq": "==", "ne": "!="}


FREF = re.compile(r"[A-Z]{1,3}[1-9][0-9]*:[A-Z]{1,3}[1-9][0-9]*")
_FX = {"eq": "==", "ne": "!=", "gt": ">", "ge": ">=", "lt": "<", "le": "<="}


def _top10(ws, c, cr):
    """상위·하위 n(%) - xlsxwriter 의 "Top 10 items" 는 <top10> 이 아니라 깨진 customFilter 를 써서(하위 % 는 KeyError) 그 열만 직접 쓴다(내부 함수 _write_filter_column 을 감싼다)."""
    if not hasattr(ws, "_nx_top"):
        ws._nx_top, base = {}, ws._write_filter_column

        def write(col_id, ftype, filters):
            t = ws._nx_top.get(col_id + ws.filter_range[0])
            if t is None:
                return base(col_id, ftype, filters)
            ws._xml_start_tag("filterColumn", [("colId", col_id)])
            ws._xml_empty_tag("top10", ([("top", 0)] if t.get("bottom") else []) + ([("percent", 1)] if t.get("pct") else []) + [("val", max(1, min(500, int(t["top"]))))])
            ws._xml_end_tag("filterColumn")
        ws._write_filter_column = write
    ws._nx_top[c] = cr
    ws.filter_cols[c], ws.filter_type[c], ws.filter_on = [30, str(cr["top"])], 0, 1


def filter_crit(ws, c, cr):
    """탭 filter 의 열 조건 → xlsxwriter filter_column(_list). 색 기준은 xlsxwriter 가 못 써서 범위·가린 행만 남는다."""
    def tok(v):
        s = str(v)
        return '"' + s.replace('"', '""') + '"' if re.search(r'[\s"]', s) or s == "" else s
    try:
        if isinstance(cr.get("vals"), list):
            ws.filter_column_list(c, ["Blanks" if v == "" else str(v) for v in cr["vals"]] or ["Blanks"])
        elif isinstance(cr.get("cond"), list) and cr["cond"]:
            parts = []
            for q in cr["cond"][:2]:
                op, v = q.get("op"), q.get("v", "")
                if op in _FX:
                    parts.append(f"x {_FX[op]} {tok(v)}")
                elif op in ("begins", "ends", "contains", "notContains"):
                    pat = {"begins": f"{v}*", "ends": f"*{v}", "contains": f"*{v}*", "notContains": f"*{v}*"}[op]
                    parts.append(f"x {'!=' if op == 'notContains' else '=='} {tok(pat)}")
            if parts:
                ws.filter_column(c, f" {'or' if cr.get('or') else 'and'} ".join(parts))
        elif cr.get("top"):
            _top10(ws, c, cr)
    except Exception as e:  # noqa: BLE001 - 잘못된 조건은 건너뛴다(가린 행은 그대로)
        print(f"  필터 조건을 쓰지 못했다: {e}", file=sys.stderr)


CF_TEXT = {"contains": "containing", "notContains": "not containing", "begins": "begins with", "ends": "ends with"}
CF_PERIOD = {"today": "today", "yesterday": "yesterday", "tomorrow": "tomorrow", "last7Days": "last 7 days", "thisWeek": "this week", "lastWeek": "last week",
             "nextWeek": "next week", "thisMonth": "this month", "lastMonth": "last month", "nextMonth": "next month"}
CF_ICONSET = {"3Arrows": "3_arrows", "3ArrowsGray": "3_arrows_gray", "3Flags": "3_flags", "3TrafficLights1": "3_traffic_lights", "3TrafficLights2": "3_traffic_lights_rimmed",
              "3Signs": "3_signs", "3Symbols": "3_symbols_circled", "3Symbols2": "3_symbols", "4Arrows": "4_arrows", "4ArrowsGray": "4_arrows_gray", "4RedToBlack": "4_red_to_black",
              "4Rating": "4_ratings", "4TrafficLights": "4_traffic_lights", "5Arrows": "5_arrows", "5ArrowsGray": "5_arrows_gray", "5Rating": "5_ratings", "5Quarters": "5_quarters"}


def cond_option(wb, cd):
    """조건부 서식 하나 → XlsxWriter conditional_format 옵션(모르는 종류면 None). conds 차례 = 우선순위(앞 = 1 - XlsxWriter 가 부른 차례로 매긴다).
    기울임 · 밑줄 · 취소선 · 테두리 · 중지는 있을 때만 - 예전 문서의 파트는 그대로."""
    st = cd.get("style") or {}
    fmt = wb.add_format({k: v for k, v in (("bg_color", rgb6(st.get("fill"))), ("font_color", rgb6(st.get("color"))), ("bold", bool(st.get("b")) or None),
                                           ("italic", bool(st.get("i")) or None), ("underline", 1 if st.get("u") else None), ("font_strikeout", bool(st.get("strike")) or None),
                                           ("border", 1 if st.get("bd") else None), ("border_color", rgb6(st.get("bd")))) if v}) if st else None
    t, v = cd.get("type"), cd.get("value")
    lit = v if isinstance(v, (int, float)) and not isinstance(v, bool) else f'"{v}"'
    out = None
    if t in CF_CRIT:
        out = {"type": "cell", "criteria": CF_CRIT[t], "value": lit, "format": fmt}
    elif t in ("between", "notBetween"):
        out = {"type": "cell", "criteria": "between" if t == "between" else "not between", "minimum": v, "maximum": cd.get("value2"), "format": fmt}
    elif t == "text":
        out = {"type": "text", "criteria": CF_TEXT.get(cd.get("op") or "contains", "containing"), "value": str(v or ""), "format": fmt}
    elif t in ("dup", "unique"):
        out = {"type": "duplicate" if t == "dup" else "unique", "format": fmt}
    elif t in ("top", "bottom"):
        out = {"type": t, "value": int(v or 10), "format": fmt, **({"criteria": "%"} if cd.get("pct") else {})}
    elif t in ("above", "below"):
        out = {"type": "average", "criteria": ("equal or " if cd.get("eq") else "") + t, "format": fmt}
    elif t in ("blank", "noblank", "error", "noerror"):
        out = {"type": {"blank": "blanks", "noblank": "no_blanks", "error": "errors", "noerror": "no_errors"}[t], "format": fmt}
    elif t == "date" and v in CF_PERIOD:
        out = {"type": "time_period", "criteria": CF_PERIOD[v], "format": fmt}
    elif t == "formula" and v:
        out = {"type": "formula", "criteria": "=" + str(v).lstrip("="), "format": fmt}
    elif t == "scale":
        c = cd.get("colors") or ["#FFFFFF", "#63BE7B"]
        if len(c) >= 3:
            return {"type": "3_color_scale", "min_color": c[0], "mid_color": c[1], "max_color": c[-1]}
        return {"type": "2_color_scale", "min_color": c[0], "max_color": c[-1]}
    elif t == "bar":
        b = cd.get("bar") or {}
        out = {"type": "data_bar", "data_bar_2010": True, "bar_color": rgb6(b.get("color")) or "#638EC6"}
        if b.get("solid"):
            out["bar_solid"] = True
        if b.get("neg"):
            out["bar_negative_color"] = rgb6(b["neg"])
        return out
    elif t == "icons":
        ic = cd.get("icons") or {}
        out = {"type": "icon_set", "icon_style": CF_ICONSET.get(ic.get("set"), "3_arrows")}
        if ic.get("rev"):
            out["reverse_icons"] = True
        if ic.get("only"):
            out["icons_only"] = True
        if isinstance(ic.get("cut"), list):
            out["icons"] = [{"criteria": ">=", "type": "percent", "value": p} for p in reversed(ic["cut"])]
        return out
    if out and cd.get("stop"):
        out["stop_if_true"] = True
    return out


SUBTOTAL_FN = {101: "average", 102: "count_nums", 103: "count", 104: "max", 105: "min", 107: "std_dev", 109: "sum", 110: "var"}  # 요약 행 SUBTOTAL 번호 → XlsxWriter total_function


def table_name_ok(n):
    """엑셀 표 이름으로 쓸 수 있나 - 글자 · _ · \\ 로 시작 · 빈칸 없음 · 칸 주소(A1 · Tbl1 · XFD1048576) · R1C1 꼴(R · C · R1C1)이 아님(실측: 칸 주소 꼴이면 파일이 깨진다)."""
    if not isinstance(n, str) or not n or len(n) > 255 or not re.fullmatch(r"[^\W\d]|[_\\]", n[0]) or re.search(r"[\s!\"#$%&'()*+,\-/:;<=>?@\[\]^`{|}~]", n):
        return False
    m = re.fullmatch(r"([A-Za-z]{1,3})(\d+)", n)
    if m and col_index(m.group(1)) < 16384 and 1 <= int(m.group(2)) <= 1048576:
        return False
    return not re.fullmatch(r"[RrCc]|[Rr]\d*[Cc]\d*", n)


def table_prep(deck):
    """내보내기 전 표 손질(문서 사본을 고친다): ① 엑셀이 받지 않는 표 이름(칸 주소 꼴 등)은 _이름 으로(겹치면 _이름_2) ·
    ② 머리글 칸 글이 열 이름과 다른 표(편집기에서 머리글을 고친 표)는 열 이름을 칸 글로 - 두 바꿈 모두 모든 탭 수식의 구조적 참조(표[열] · 표[@열] · [@열])에 같이 적용."""
    used = {str(tb.get("name") or "").lower() for t in deck.get("sheets") or [] for tb in t.get("tables") or [] if isinstance(tb, dict)}
    names, cols = {}, {}
    for t in deck.get("sheets") or []:
        cells = t.get("cells") or {}
        for tb in t.get("tables") or []:
            if not isinstance(tb, dict) or not tb.get("name"):
                continue
            old = str(tb["name"])
            if not table_name_ok(old):
                base = "_" + re.sub(r"[^\w\\.]", "_", old)
                new, k = base, 2
                while new.lower() in used or not table_name_ok(new):
                    new, k = f"{base}_{k}", k + 1
                used.add(new.lower())
                names[old.lower()] = new
                tb["name"] = new
            a, _, b = str(tb.get("ref", "")).partition(":")
            if tb.get("header", True) is not False and isinstance(tb.get("cols"), list) and CELL.match(a):
                r1, c1 = xl_cell_to_rowcol(a)
                ren = {}
                for j, h in enumerate(tb["cols"]):
                    raw = cells.get(f"{xl_col_to_name(c1 + j)}{r1 + 1}")
                    v = raw.get("v") if isinstance(raw, dict) else raw
                    if isinstance(v, str) and v.strip() and not (isinstance(raw, dict) and raw.get("f")) and v.strip() != str(h):
                        ren[str(h).lower()] = v.strip()
                if ren:
                    cols[tb["name"].lower()] = ren
                    tb["cols"] = [ren.get(str(h).lower(), h) for h in tb["cols"]]
    if not names and not cols:
        return
    for t in deck.get("sheets") or []:
        for ref, raw in (t.get("cells") or {}).items():
            if isinstance(raw, dict) and isinstance(raw.get("f"), str) and "[" in raw["f"]:
                raw["f"] = table_refs(raw["f"], t, ref, names, cols)


def table_refs(form, tab, ref, names, cols):
    """수식 글의 구조적 참조에 표 이름 · 열 이름 바꿈을 적용한다(글자 "…" 안은 그대로). [@열] 은 그 칸이 든 표."""
    import sheet_calc as sc
    here = sc.parse_ref(ref)
    own = next((str(tb.get("name")) for tb in tab.get("tables") or [] if isinstance(tb, dict) and here and tb.get("ref") and _in_table(tb, here)), None)

    def fix(m):
        nm, inner = m.group(1), m.group(2)
        nm2 = names.get(nm.lower(), nm) if nm else ""
        ren = cols.get((nm2 or own or "").lower()) or {}
        if ren:
            inner = re.sub(r"(^|\[|@|,\s*)([^\[\]@,#]+?)(?=\]|$)", lambda q: q.group(1) + ren.get(q.group(2).strip().lower(), q.group(2)), inner)
        return f"{nm2}[{inner}]"
    parts = re.split(r'("(?:[^"]|"")*")', form)
    return "".join(p if p.startswith('"') else re.sub(r"((?:[^\W\d][\w.]*)?)\[((?:[^\[\]]|\[[^\[\]]*\])*)\]", fix, p) for p in parts)


def total_spec(raw, tname, col):
    """요약 행 칸 → ("label", 글) | ("function", XlsxWriter 이름) | ("custom", 수식 글 = 없이) | None(빈 칸)."""
    v = raw.get("v") if isinstance(raw, dict) else raw
    f = raw.get("f") if isinstance(raw, dict) else None
    if isinstance(f, str) and f.strip("= "):
        m = re.fullmatch(r"=?\s*SUBTOTAL\(\s*(\d+)\s*,\s*([^\W\d][\w.]*)\[\s*([^\[\]]+?)\s*\]\s*\)\s*", f, re.I)
        if m and int(m.group(1)) in SUBTOTAL_FN and m.group(2).lower() == str(tname).lower() and m.group(3).lower() == str(col).lower():
            return "function", SUBTOTAL_FN[int(m.group(1))]
        return "custom", f.lstrip("=")
    if v is None or v == "":
        return None
    return "label", str(v)


def this_row(form, tab, ref):
    """구조적 참조의 @(이 행) → 엑셀 파일 형식. 표 이름이 없으면 그 칸이 든 표의 이름을 붙인다."""
    if "[@" not in form:
        return form
    import sheet_calc as sc
    here = sc.parse_ref(ref)
    own = next((tb.get("name") for tb in tab.get("tables") or [] if here and _in_table(tb, here)), None)

    def fix(m):
        name, col = m.group(1) or own, m.group(2) or m.group(3)
        if not name:
            return m.group(0)
        return f"{name}[[#This Row],[{col}]]"
    return re.sub(r"((?:[^\W\d][\w.]*)?)\[@(?:\[([^\]]*)\]|([^\[\]]*))\]", fix, form)


def _in_table(tb, here):
    a, _, b = str(tb.get("ref", "")).partition(":")
    pa, pb = xl_cell_to_rowcol(a), xl_cell_to_rowcol(b or a)
    return pa[0] <= here[0] <= pb[0] and pa[1] <= here[1] <= pb[1]


def xleta(form):
    """GROUPBY·PIVOTBY → 엑셀 파일 형식 _xlfn.GROUPBY(…, _xleta.SUM) - XlsxWriter 가 모르는 새 함수라 직접 붙인다(따옴표 안 글은 그대로)."""
    if not re.search(r"(?:GROUPBY|PIVOTBY)\(", form, re.I):
        return form
    agg = "|".join(sheet_calc.AGG)

    def fix(part):
        part = re.sub(r"(?<![\w.])(GROUPBY|PIVOTBY)\(", lambda m: "_xlfn." + m.group(1).upper() + "(", part, flags=re.I)
        return re.sub(rf"([,(]\s*)({agg})(?=\s*[,)])", lambda m: m.group(1) + "_xleta." + m.group(2).upper(), part, flags=re.I)
    return "".join(part if part.startswith('"') else fix(part) for part in re.split(r'("(?:[^"]|"")*")', form))


def xlpm(form):
    """LET 의 이름·LAMBDA 매개변수 → 엑셀 파일 형식 _xlpm.이름 (따옴표 안 글은 그대로)."""
    if "LET(" not in form.upper() and "LAMBDA(" not in form.upper():
        return form
    names = set()

    def walk(n):
        if isinstance(n, tuple):
            if n[:2] == ("fn", "LET"):
                names.update(a[1] for a in n[2][:-1:2] if a[0] == "name")
            if n[:2] == ("fn", "LAMBDA"):
                names.update(a[1] for a in n[2][:-1] if a[0] == "name")
            for x in n[1:]:
                walk(x)
        elif isinstance(n, list):
            for x in n:
                walk(x)
    try:
        walk(sheet_calc.parse(form.lstrip("=")))
    except sheet_calc.FErr:
        return form
    if not names:
        return form
    rx = re.compile(r"(?<![\w.$!'])(" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) + r")(?![\w(!])", re.I)
    return "".join(part if part.startswith('"') else rx.sub(r"_xlpm.\1", part) for part in re.split(r'("(?:[^"]|"")*")', form))


def define_names(wb, deck):
    """이름 정의 - 문서 names 는 통합 문서 이름, 탭 names 는 그 시트 범위 이름(엑셀 이름 관리자). 값은 참조·상수·수식 글."""
    used, ws = set(), (wb.worksheets() or [None])[0]
    for scope, book in [(None, deck.get("names"))] + [(sheet_name(t.get("name"), used), t.get("names")) for t in deck.get("sheets") or []]:
        for nm, ref in (book or {}).items():
            if nm and ref not in (None, ""):
                ref = xleta(xlpm(str(ref) if str(ref).startswith("=") else "=" + str(ref)))  # 이름에 담은 LAMBDA·GROUPBY 도 파일 형식으로
                ref = "=" + ws._prepare_formula(ref, True) if ws is not None else ref  # define_name 은 새 함수 접두사(_xlfn.LAMBDA)를 붙이지 않는다
                wb.define_name("'" + scope.replace("'", "''") + f"'!{nm}" if scope else str(nm), ref)


def source_project(vp, mods, tmp_dir):
    """내보낼 VBA 프로젝트 - 늘 모듈 소스로 다시 쓴 것(vba_project.write_modules: 컴파일된 코드를 버려 엑셀이 소스에서 다시 컴파일).
    원본에 남은 p-code 가 화면에 보이는 소스와 다른 코드를 돌리지 못하게(VBA stomping). 다시 쓰지 못하면 None - 매크로를 빼고 .xlsx 로.
    tmp_dir/vbaProject.bin 에 쓴다 - xlsxwriter 가 wb.close() 때 읽으므로 그때까지 남아 있어야 한다(export 가 지운다)."""
    import vba_project
    data = vp.read_bytes()
    try:
        if not (isinstance(mods, list) and mods):  # 0.25.3 전에 가져온 문서 - 바이너리의 소스로
            mods = vba_project.read_modules(data)
        tmp = Path(tmp_dir) / "vbaProject.bin"
        tmp.write_bytes(vba_project.write_modules(data, mods))
    except Exception as e:  # noqa: BLE001 - 깨진 프로젝트
        print(f"  VBA 프로젝트를 소스로 다시 쓰지 못해 매크로를 빼고 내보낸다: {e}", file=sys.stderr)
        return None
    risky = vba_project.risks(mods)
    if risky:
        print(f"  ⛨ 엑셀에서 위험할 수 있는 매크로 {len(risky)}줄 - " + ", ".join(f"{r['module']} {r['line']}행 {r['word']}" for r in risky[:8]) + (" …" if len(risky) > 8 else ""))
    return tmp


_PREP_KEEP = {"def _prepare_formula(self, formula, expand_future_functions=False):", 'if formula.startswith("{"):', "formula = formula[1:]",
              'if formula.startswith("="):', 'if formula.endswith("}"):', "formula = formula[:-1]", 'if "_xlfn." in formula:', "return formula",
              "if not self.use_future_functions and not expand_future_functions:"}  # 줄여 쓸 수 있는 XlsxWriter _prepare_formula 의 re.sub 밖 줄(이것 말고 다른 줄이 있으면 줄이지 않는다)


def _fast_prepare():
    r"""XlsxWriter Worksheet._prepare_formula 를 같은 결과로 빨리 - 원래는 수식마다 re.sub 를 160번 남짓 부른다(새 함수 _xlfn. 붙이기 ·
    실제 WBS 38,236칸에서 16~18s). 그 패턴(`\bNAME\(`)을 원래 함수 소스에서 그대로 읽어, 수식의 `(` 바로 앞 낱말 끝이 패턴의 글자
    꼬리(NAME 의 마지막 정규식 기호 뒤)와 같은 것만 후보로 search 하고, 어느 것도 맞지 않으면(= 원래 함수도 아무것도 바꾸지 않는다)
    앞뒤 =·{} 만 떼고 돌려준다. 하나라도 맞으면 원래 함수를 부른다. 판이 바뀌어 소스 꼴이 다르면 None(원래대로)."""
    import inspect
    from xlsxwriter.worksheet import Worksheet
    orig = Worksheet._prepare_formula
    try:
        src = inspect.getsource(orig)
    except (OSError, TypeError):
        return None
    sub = re.compile(r're\.sub\(\s*r"((?:[^"\\]|\\.)*)",\s*"(?:[^"\\]|\\.)*",\s*formula\s*\)')
    pats = sub.findall(src)
    rest = [ln.strip() for ln in sub.sub("", src).splitlines()]
    if not pats or len(pats) != src.count("re.sub(") or any(ln and not ln.startswith("#") and ln != "formula =" and ln not in _PREP_KEEP for ln in rest):
        return None
    word = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_")
    tails, always = {}, []  # 글자 꼬리 → 패턴들 · 꼬리를 못 뽑은 패턴(늘 search)
    for p in pats:
        rx, body = re.compile(p), p[:-2] if p.endswith(r"\(") else None
        i = len(body) if body else 0
        while i > 0 and body[i - 1] in word:
            i -= 1
        tail = body[i:] if body else ""
        if tail and i > 0 and body[i - 1] == "\\":
            tail = tail[1:]  # \S 같은 기호의 글자는 꼬리가 아니다
        if tail:
            tails.setdefault(tail, []).append(rx)
        else:
            always.append(rx)
    before = re.compile(r"([A-Za-z0-9_]*)\(")

    def prep(self, formula, expand_future_functions=False):
        s = formula[1:] if formula.startswith("{") else formula
        s = s[1:] if s.startswith("=") else s
        s = s[:-1] if s.endswith("}") else s
        if "_xlfn." in s or any(rx.search(s) for rx in always):
            return orig(self, formula, expand_future_functions)
        for w in set(before.findall(s)):
            for k in range(len(w)):
                for rx in tails.get(w[k:], ()):
                    if rx.search(s):
                        return orig(self, formula, expand_future_functions)
        return s
    return prep


_PREP = _fast_prepare()


def export(deck, out, macros=True):
    if deck.get("kind") != "sheet":
        raise ValueError("시트 문서가 아니다(kind sheet) - 슬라이드 덱은 export_pptx.py")
    with tmpfiles.temp_dir("vba") as tmp:  # 다시 쓴 VBA 프로젝트 자리 - 내보낸 뒤(예외여도) 지운다
        return _export(deck, out, macros, tmp)


LINE_SHAPES = shape_style.shape_kinds("sheet", "line")  # 선 · 화살표 도형(목록은 shape_style.SHAPE_KINDS)
# 도형 테두리 선 모양 → XlsxWriter dash_type(XlsxWriter 가 a:prstDash 로 쓴다: dash → dash · round_dot → sysDot · square_dot → sysDash · …) - shape_style.LN_DASH 와 같은 결과
XL_DASH = {"dash": "dash", "dot": "round_dot", "sysDot": "round_dot", "sysDash": "square_dot", "dashDot": "dash_dot", "lgDash": "long_dash", "lgDashDot": "long_dash_dot", "lgDashDotDot": "long_dash_dot_dot"}


def _line_ok(dr):
    """선 · 화살표를 그릴 수 있나 - 화면(page-render.js objectSvg)이 아무것도 그리지 않는 것은 내보내지 않는다:
    line 이 null(선 없음) · 굵기 0 이하/숫자 아님 · 길이 0(w · h 를 px 정수로 내린 것이 둘 다 0)"""
    ln = dr.get("line", {})
    if ln is None:
        return False
    ln = ln if isinstance(ln, dict) else {}
    lw = ln.get("w", 1)
    if not isinstance(lw, (int, float)) or isinstance(lw, bool) or not lw > 0:
        return False
    try:
        w, h = int(max(0, float(dr.get("w") or 0))), int(max(0, float(dr.get("h") or 0)))
    except (TypeError, ValueError):
        return False
    return bool(w or h)


def _line_sp(block, dr):
    """자리 표시 글 상자 하나(<xdr:sp>…</xdr:sp>) → 선 · 화살표 <xdr:cxnSp>(엑셀이 쓰는 '직선 연결선' 꼴). 자리(a:off) · 크기(a:ext)는 글 상자 것 그대로.
    페이지 DOCX(export_docx._object)와 같은 규칙: prstGeom line(상자의 왼위 → 오른아래) · flip 이면 xfrm flipV(왼아래 → 오른위 - 화면 objectSvg 의 y1/y2 뒤바꿈) ·
    채움 없음 · a:ln(굵기 pt × 12700 · 색 · 투명도 · 점선 = shape_style.line_xml) · 화살표면 a:ln 끝에 머리(shape_style.arrow_ends_xml - 시작 headEnd · 끝 tailEnd) ·
    회전 · 그림자 · 글 없음(시트 선의 형식에 없다 - sheet_doc). 글 상자 구조가 예상과 다르면 그대로 돌려준다"""
    cid = re.search(r'<xdr:cNvPr id="(\d+)"', block)
    off = re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"/>', block)
    ext = re.search(r'<a:ext cx="(\d+)" cy="(\d+)"/>', block)
    if not cid or not off or not ext:
        return block
    ln = dr.get("line") if isinstance(dr.get("line"), dict) else {}
    line = shape_style.line_xml(ln, _pic_border_rgb)
    ends = shape_style.ends_xml(dr)  # 화살표 = 전과 같은 머리 글 · 선 = "" · 화살촉을 고른 선 · 화살표 = type · w · len(0.26.62 - 페이지 DOCX · 슬라이드 PPTX 와 같은 꼴)
    if ends:
        line = line[:-len("</a:ln>")] + ends + "</a:ln>"
    flip = ' flipV="1"' if dr.get("flip") else ""
    name = ("Straight Arrow Connector " if dr.get("shape") == "arrow" else "Straight Connector ") + str(int(cid.group(1)) - 1)
    return (f'<xdr:cxnSp macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="{cid.group(1)}" name="{name}"/><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr>'
            f'<xdr:spPr><a:xfrm{flip}>{off.group(0)}{ext.group(0)}</a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:noFill/>{line}</xdr:spPr></xdr:cxnSp>')


def _xfrm_attrs(dr):
    """닫힌 도형 · 그림의 a:xfrm 여는 태그 속성 글 - rot(도 → 60000분의 1도 · 0~360 미만) · flipH · flipV(0.26.59 - 슬라이드 PPTX apply_xfrm 과 같은 속성).
    없으면 ""(전과 같은 바이트) · 선 · 화살표는 부르지 않는다(기울기 flip 은 _line_sp 의 flipV)"""
    out = ""
    rot = dr.get("rot")
    if isinstance(rot, (int, float)) and not isinstance(rot, bool) and rot % 360:
        out += f' rot="{round(float(rot) % 360 * 60000)}"'
    if dr.get("flipH") is True:
        out += ' flipH="1"'
    if dr.get("flipV") is True:
        out += ' flipV="1"'
    return out


def _shape_sp(block, dr):
    """글 상자 하나(<xdr:sp>…</xdr:sp>)를 도형 dr 의 모양으로 고친 글 - 타원 · 둥근 모서리 · 회전 · 투명도 · 그림자(페이지 DOCX 와 같은 값).
    선 · 화살표는 _line_sp(글 상자를 xdr:cxnSp 로 바꾼다)"""
    import re
    shape = dr.get("shape")
    if shape in LINE_SHAPES:
        return _line_sp(block, dr)
    w, h = float(dr.get("w") or 120), float(dr.get("h") or 60)
    geom = None
    if shape == "ellipse":
        geom = '<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>'
    elif shape in ("rect", "round"):
        rad = dr.get("radius")
        ok = isinstance(rad, (int, float)) and not isinstance(rad, bool)
        adj = int(min(50000, max(0, float(rad) / max(0.01, min(w, h)) * 100000))) if ok else (16667 if shape == "round" else 0)
        if adj > 0:
            geom = f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {adj}"/></a:avLst></a:prstGeom>'
    if geom:
        block = block.replace('<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>', geom, 1)
    xf = _xfrm_attrs(dr)
    if xf:
        block = block.replace("<a:xfrm>", f"<a:xfrm{xf}>", 1)

    def alpha(part, c):  # 그 조각의 첫 srgbClr 에 a:alpha
        m = re.fullmatch(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})", str(c or "").strip())
        a = round(int(m.group(1), 16) / 255 * 100000) if m else 100000
        return re.sub(r'<a:srgbClr val="([0-9A-Fa-f]{6})"/>', lambda g: f'<a:srgbClr val="{g.group(1)}"><a:alpha val="{a}"/></a:srgbClr>', part, count=1) if a < 100000 else part
    i = block.find("<a:ln")
    j = block.find("</a:ln>", i) if i >= 0 else -1
    if i >= 0 and j >= 0:
        ln = dr.get("line") if isinstance(dr.get("line"), dict) else {}
        head, line, tail = block[:i], block[i:j + 7], block[j + 7:]
        grad = shape_style.gradient(dr.get("fill"))
        gs = [(p,) + (_shape_rgb(c) or (None, 0)) for p, c in grad[1]] if grad else []
        if grad and all(rgb for _, rgb, _ in gs):  # 단색 채움 조각을 그라데이션으로(투명도 % → a:alpha)
            gx = shape_style.grad_fill_xml(grad[0], [(p, rgb[1:], f'<a:alpha val="{(100 - t) * 1000}"/>' if t else "") for p, rgb, t in gs])
            head = re.sub(r"<a:solidFill>.*?</a:solidFill>", lambda _m: gx, head, count=1, flags=re.S)
        else:
            head = alpha(head, dr.get("fill"))
        block = head + alpha(line, ln.get("c")) + shape_style.shape_fx_xml(dr) + tail  # 그림자 + 도형 효과(glow · softEdge - 0.26.63 · 없으면 전과 같은 글)
    return block


def _rot_cells(ws, dr, r0, c0, opt):
    """회전이 45°~134° · 225°~314° 인 도형의 앵커 칸(PG-129) - 엑셀은 그 범위에서 앵커를 "돌린 뒤 상자"(가로·세로가 바뀐 것 · 가운데 그대로)로 읽는다(_shape_anchor).
    그 상자를 이 탭의 열 너비 · 행 높이(숨김 = 0)로 칸 + 오프셋으로 바꾼다 - XlsxWriter 가 글 상자 앵커를 셈하는 것과 같은 함수(_position_object_pixels · _emus)로.
    돌려줌 = (from 열, from 행, from 열 오프셋, from 행 오프셋, to 열, to 행, to 열 오프셋, to 행 오프셋) EMU · 그 각도가 아니거나 셈하지 못하면 None(_shape_anchor 가 예전의 절대 자리 앵커로)"""
    rot = dr.get("rot")
    if not isinstance(rot, (int, float)) or isinstance(rot, bool):
        return None
    a = float(rot) % 360
    if not (45 <= a < 135 or 225 <= a < 315):
        return None
    try:
        w, h = opt["width"], opt["height"]
        x_abs, y_abs = ws._position_object_pixels(c0, r0, opt["x_offset"], opt["y_offset"], w, h, 1)[8:10]  # 돌리기 전 상자의 왼쪽 위(px · 시트 왼쪽 위에서)
        nx, ny = max(0, x_abs + (w - h) / 2), max(0, y_abs + (h - w) / 2)  # 가운데가 같은 세로×가로 상자 - 시트 밖(음수)이면 0 으로(예전 절대 자리 앵커와 같다)
        return tuple(ws._position_object_emus(0, 0, nx, ny, h, w, 1)[:8])
    except Exception:  # noqa: BLE001 - XlsxWriter 내부가 바뀌었으면 예전 길(절대 자리 앵커)
        return None


def _shape_anchor(block, dr):
    """회전이 45°~134° · 225°~314° 인 도형의 앵커 - 엑셀은 그 범위에서 앵커를 "돌린 뒤 상자"(가로·세로가 바뀐 것)로 읽는다. XlsxWriter 가 쓴 칸 앵커는 돌리기 전 상자라
    그대로 두면 엑셀에서 가로·세로가 뒤바뀐다 → 가운데가 같은 세로×가로 상자로 앵커를 바꾼다(xfrm 의 off·ext 는 돌리기 전 그대로). 그 밖의 각도는 그대로.
    PG-129: 내보낼 때 그 상자의 칸(dr["_rotCells"] - _rot_cells)을 셈해 두었으면 twoCellAnchor 의 from/to 만 바꾼다(여는 태그 · editAs 는 다른 각도와 같게 - 행 · 열을 넣거나
    지우면 칸과 같이 움직인다). 셈한 것이 없거나 from/to 가 없으면 예전처럼 절대 자리 앵커(absoluteAnchor - 칸을 따라가지 않는다)"""
    import re
    rot = dr.get("rot")
    if not isinstance(rot, (int, float)) or isinstance(rot, bool):
        return block
    a = float(rot) % 360
    if not (45 <= a < 135 or 225 <= a < 315):
        return block
    cells = dr.get("_rotCells")
    if cells and len(cells) == 8 and re.search(r"<xdr:(?:sp|pic)[ >]", block):  # 도형(xdr:sp) · 그림(xdr:pic - 0.26.59 · 같은 규칙)
        c1, r1, x1, y1, c2, r2, x2, y2 = (int(v) for v in cells)
        ft = (f"<xdr:from><xdr:col>{c1}</xdr:col><xdr:colOff>{x1}</xdr:colOff><xdr:row>{r1}</xdr:row><xdr:rowOff>{y1}</xdr:rowOff></xdr:from>"
              f"<xdr:to><xdr:col>{c2}</xdr:col><xdr:colOff>{x2}</xdr:colOff><xdr:row>{r2}</xdr:row><xdr:rowOff>{y2}</xdr:rowOff></xdr:to>")
        new, k = re.subn(r"<xdr:from>.*?</xdr:from>\s*<xdr:to>.*?</xdr:to>", lambda _m: ft, block, count=1, flags=re.S)
        if k:
            return new
    off = re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"/>', block)
    ext = re.search(r'<a:ext cx="(\d+)" cy="(\d+)"/>', block)
    body = re.search(r"(<xdr:(?:sp|pic)[ >].*</xdr:clientData>|<xdr:(?:sp|pic)[ >].*<xdr:clientData/>)", block, re.S)
    if not off or not ext or not body:
        return block
    x, y, cx, cy = int(off.group(1)), int(off.group(2)), int(ext.group(1)), int(ext.group(2))
    nx, ny = max(0, x + (cx - cy) // 2), max(0, y + (cy - cx) // 2)
    return f'<xdr:absoluteAnchor><xdr:pos x="{nx}" y="{ny}"/><xdr:ext cx="{cy}" cy="{cx}"/>{body.group(1)}</xdr:absoluteAnchor>'


def _pic_border_rgb(c):
    """그림 테두리 색 "#RRGGBB" / "#RRGGBBAA" → ("RRGGBB", a:alpha 요소 글 또는 "") · 그 밖(없음·토큰)은 (None, "") = 기본 검정(shape_style.line_xml)"""
    m = re.fullmatch(r"#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?", str(c or "").strip())
    if not m:
        return None, ""
    a = round(int(m.group(2), 16) / 255 * 100000) if m.group(2) else 100000
    return m.group(1).upper(), (f'<a:alpha val="{a}"/>' if a < 100000 else "")


def _shape_fx(out, shapes, pics=()):
    """닫힌 xlsx 의 drawing XML 을 고친다(XlsxWriter 가 못 쓰는 것):
    · 글 상자(xdr:sp)를 쓴 순서대로 도형 모양으로 - 글 상자 수가 도형 수와 다르면(예상 밖) 도형은 고치지 않는다.
      shapes 에는 선 · 화살표도 같은 순서로 들어 있다(자리 표시 글 상자 하나씩 - _line_sp 가 xdr:cxnSp 로 바꾼다).
    · 그림(xdr:pic)에 테두리 · 그림자 · 효과(border → pic 의 spPr 안 a:ln · shadow · effect softEdge → 그 뒤 a:effectLst · effect round · circle → prstGeom 교체
      - DrawingML 순서 xfrm, prstGeom, ln, effectLst) · 자르기(crop → blipFill 안 a:blip 뒤 · a:stretch 앞에 a:srcRect - shape_style.src_rect_xml)
      · 투명도(opacity → a:blip 안에 a:alphaModFix - shape_style.alpha_mod_xml · DOCX 그림과 같은 글)
      - pics = 넣은 그림(insert_image 순서 · 테두리·그림자 없는 그림도)과 xdr:pic 을 순서로 짝짓는다
      (번호순 drawing 파일 = 탭 순서 · 한 drawing 안에서는 넣은 순서이고 그림이 도형보다 먼저). xdr:pic 수가 넣은 그림 수와 다르면 그림은 고치지 않는다.
    고칠 것이 없으면 파일을 다시 쓰지 않는다."""
    import io
    import zipfile
    pics = list(pics)

    def pic_add(d):  # 그림 spPr 끝에 붙일 글 - 테두리(a:ln) 다음 그림자 · 부드러운 가장자리 · 빛(한 a:effectLst) · 액자(테두리 대신 액자 선 - 0.26.63) - shape_style.pic_fx_xml · 없으면 ""
        return shape_style.pic_fx_xml(d, _pic_border_rgb)

    def pic_geom(d):  # 그림 효과의 모양(둥근 모서리 roundRect · 원 ellipse - shape_style.effect_geom_xml) · 없으면 None(사각형 그대로) · 크기 = 넣은 크기 px(w · h 가 없으면 그림 원래 크기)
        return shape_style.effect_geom_xml(d.get("effect"), d.get("effectLevel"), float(d.get("w") or 1), float(d.get("h") or 1))
    def pic_crop(d):  # 그림 자르기 a:srcRect(shape_style.src_rect_xml) · 없으면 ""
        return shape_style.src_rect_xml(d)

    def pic_alpha(d):  # 그림 투명도 a:alphaModFix + 톤(0.26.63 - a:grayscl · a:lum · a:duotone · blur 는 내보내지 않는다) - shape_style.blip_fx_xml(DOCX 그림과 같은 글) · 없으면 ""
        return shape_style.blip_fx_xml(d)
    def pic_xf(d):  # 그림 회전(0.26.59) - xfrm 여는 태그의 속성 글(rot = 60000분의 1도) · 없으면 ""(그림만 있는 문서는 전과 같은 바이트)
        return _xfrm_attrs(d)
    bordered = any(pic_add(d) or pic_geom(d) or pic_crop(d) or pic_alpha(d) or pic_xf(d) for d in pics)  # 테두리 · 그림자 · 효과 · 자르기 · 투명도 · 회전 중 하나라도 있는 그림이 있다
    if not shapes and not bordered:
        return
    data = Path(out).read_bytes()
    zin = zipfile.ZipFile(io.BytesIO(data))
    names = sorted((n for n in zin.namelist() if re.fullmatch(r"xl/drawings/drawing\d+\.xml", n)), key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[-1]).group(1)))
    texts = {n: zin.read(n).decode("utf-8") for n in names}
    anchor = re.compile(r"<xdr:twoCellAnchor[^>]*>((?:(?!</xdr:twoCellAnchor>).)*)</xdr:twoCellAnchor>", re.S)  # 앵커 하나씩
    fixed, changed = dict(texts), False
    pat = re.compile(r"<xdr:sp[ >].*?</xdr:sp>", re.S)
    if shapes and sum(len(pat.findall(t)) for t in texts.values()) == len(shapes):  # 도형 - 전과 같은 처리
        it = iter(shapes)

        def one(m):
            if not pat.search(m.group(1)):  # 그림 앵커(<xdr:pic> - 안에 <xdr:spPr> 가 있다)는 그대로
                return m.group(0)
            dr = next(it)
            block = pat.sub(lambda g: _shape_sp(g.group(0), dr), m.group(0), count=1)
            return _shape_anchor(block, dr)
        try:
            done = {n: anchor.sub(one, t) for n, t in fixed.items()}
            if next(it, None) is None:  # 도형이 남았다 = 앵커와 어긋남 → 도형은 고치지 않는다
                fixed, changed = done, True
        except Exception as e:  # 예상 밖의 구조 - 도형은 고치지 않는다(사각형 글 상자로 남는다)
            print(f"[export_xlsx] 도형 모양을 고치지 못했다(사각형 글 상자로 둔다): {type(e).__name__}: {e}", file=sys.stderr)
    pic = re.compile(r"<xdr:pic>.*?</xdr:pic>", re.S)
    if bordered and sum(len(pic.findall(t)) for t in fixed.values()) == len(pics):  # 그림 테두리 · 그림자
        it2 = iter(pics)

        def one_pic(m):
            if "<xdr:pic>" not in m.group(1):
                return m.group(0)
            d = next(it2)
            add, geom, crop, alpha, xf = pic_add(d), pic_geom(d), pic_crop(d), pic_alpha(d), pic_xf(d)
            if not add and not geom and not crop and not alpha and not xf:
                return m.group(0)

            def fix(g):
                s = g.group(0)
                if alpha:  # 투명도 - a:blip 안 맨 앞(CT_Blip 순서 = 효과들 다음 extLst) · 자체 닫힌 <a:blip …/> 는 열고 닫는 꼴로
                    s = re.sub(r"<a:blip\b([^>]*?)\s*/>", lambda b: f"<a:blip{b.group(1)}>{alpha}</a:blip>", s, count=1) if re.search(r"<a:blip\b[^>]*?/>", s) \
                        else re.sub(r"<a:blip\b[^>]*>", lambda b: b.group(0) + alpha, s, count=1)
                if crop:  # 자르기 - blipFill 의 a:stretch 앞(= a:blip 뒤 · DrawingML 순서 blip, srcRect, stretch)
                    s = s.replace("<a:stretch>", crop + "<a:stretch>", 1)
                if geom:  # 둥근 모서리 · 원 - 사각형 prstGeom 을 바꾼다
                    s = s.replace('<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>', geom, 1)
                if xf:  # 회전 - spPr 의 a:xfrm 여는 태그에(off · ext 는 돌리기 전 상자 그대로 - 도형 _shape_sp 와 같다)
                    s = s.replace("<a:xfrm>", f"<a:xfrm{xf}>", 1)
                return s.replace("</xdr:spPr>", add + "</xdr:spPr>", 1) if add else s
            return _shape_anchor(pic.sub(fix, m.group(0), count=1), d)  # 45°~134° · 225°~314° - 앵커를 돌린 뒤 상자로(도형과 같은 규칙 · 엑셀이 가로 · 세로를 바꿔 읽지 않게)
        try:
            done = {n: anchor.sub(one_pic, t) for n, t in fixed.items()}
            if next(it2, None) is None:  # 그림이 남았다 = 앵커와 어긋남(그림 앵커가 twoCellAnchor 가 아니다 등) → 그림은 고치지 않는다
                fixed, changed = done, True
        except Exception as e:  # 예상 밖의 구조 - 그림 테두리는 빠진다
            print(f"[export_xlsx] 그림 테두리·그림자를 넣지 못했다(없이 둔다): {type(e).__name__}: {e}", file=sys.stderr)
    if not changed:
        zin.close()
        return
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            zout.writestr(info, fixed[info.filename].encode("utf-8") if info.filename in fixed else zin.read(info.filename))
    zin.close()
    Path(out).write_bytes(buf.getvalue())


def zip_fix(out, fixes):
    """닫힌 xlsx 의 파트 글을 고친다 - fixes {파트 이름: 글 → 글}. 바뀐 것이 없으면 파일을 다시 쓰지 않는다(XlsxWriter 가 못 쓰는 것 - 그라데이션 · 보호 해시 등)"""
    import io
    import zipfile
    if not fixes:
        return
    data = Path(out).read_bytes()
    with zipfile.ZipFile(io.BytesIO(data)) as zin:
        got = {n: fn(zin.read(n).decode("utf-8")) for n, fn in fixes.items() if n in zin.namelist()}
        changed = {n: t for n, t in got.items() if t != zin.read(n).decode("utf-8")}
        if not changed:
            return
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                zout.writestr(info, changed[info.filename].encode("utf-8") if info.filename in changed else zin.read(info.filename))
    Path(out).write_bytes(buf.getvalue())


def grad_of(g):
    """셀 키 grad → 깨끗한 그라데이션 {deg, stops[[위치 0~1, #RRGGBB]…], path?} 또는 None(못 쓰는 꼴)"""
    if not isinstance(g, dict) or not isinstance(g.get("stops"), list):
        return None
    stops = [(float(p), str(c)[:7].upper()) for p, c in (s for s in g["stops"] if isinstance(s, (list, tuple)) and len(s) == 2) if _num(p) and HEX.match(str(c))]
    if len(stops) < 2:
        return None
    out = {"deg": float(g["deg"]) if _num(g.get("deg")) else 0.0, "stops": stops}
    if isinstance(g.get("path"), dict):
        out["path"] = {k: float(g["path"].get(k) or 0) for k in ("l", "r", "t", "b")}
    return out


def grad_xml(g):
    """그라데이션 → <fill><gradientFill …> (엑셀 styles.xml 꼴)"""
    stops = "".join(f'<stop position="{p:g}"><color rgb="FF{c[1:]}"/></stop>' for p, c in g["stops"])
    if g.get("path"):
        p = g["path"]
        head = f'<gradientFill type="path" left="{p["l"]:g}" right="{p["r"]:g}" top="{p["t"]:g}" bottom="{p["b"]:g}">'
    else:
        head = f'<gradientFill degree="{g["deg"]:g}">' if g["deg"] else "<gradientFill>"
    return f"<fill>{head}{stops}</gradientFill></fill>"


def _grad_styles(grads):
    """styles.xml 의 자리 표시 단색 채움(그라데이션 칸) → gradientFill - <fills> 안에서만"""
    def fix(t):
        i, j = t.find("<fills"), t.find("</fills>")
        if i < 0 or j < 0:
            return t
        part = t[i:j]
        for ph, g in grads.items():
            part = re.sub(rf'<fill><patternFill patternType="solid"><fgColor rgb="FF{ph[1:]}"/>.*?</fill>', lambda _m: grad_xml(g), part, flags=re.S)
        return t[:i] + part + t[j:]
    return fix


def _shape_rgb(c):
    """도형 색 "#RRGGBB" / "#RRGGBBAA" → ("#RRGGBB", 투명도 0~100) · 그 밖(없음·토큰)은 None"""
    import re
    m = re.fullmatch(r"#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?", str(c or "").strip())
    if not m:
        return None
    return "#" + m.group(1).upper(), (round((1 - int(m.group(2), 16) / 255) * 100) if m.group(2) else 0)


def _export(deck, out, macros, tmp):
    shape_fx = []  # 내보낸 도형(쓴 순서) - 닫은 뒤 _shape_fx 가 drawing XML 을 고친다
    tc_fx = []  # 셀 댓글(스레드 cm) - (시트 번호, 탭 id, 칸, 스레드) · 닫은 뒤 xlsx_comments.fx 가 스레드 댓글 파트를 더한다
    pic_fx = []  # 넣은 그림(쓴 순서 · 테두리·그림자 없는 것도) - 닫은 뒤 _shape_fx 가 테두리·그림자 있는 그림에 a:ln · a:effectLst 를 넣는다
    import copy
    deck = copy.deepcopy(deck)
    sheet_calc.recalc(deck)  # 수식 계산값 캐시 - AI 세션이 f 만 쓴 칸도 뷰어·미리보기에서 0 이 아니라 값이 보이게(엑셀은 열 때 다시 계산)
    table_prep(deck)  # 표 이름(칸 주소 꼴 등 엑셀이 거부) · 고친 머리글 → 열 이름 + 구조적 참조(계산 뒤 - 계산은 원래 이름으로)
    out.parent.mkdir(parents=True, exist_ok=True)
    theme = sheet_theme.load(deck["theme"]) if deck.get("theme") else None
    opts = {"strings_to_numbers": False, "strings_to_formulas": False, "strings_to_urls": False,
            "use_future_functions": True}  # 새 함수(TEXTJOIN·XMATCH·LET …)에 _xlfn. 을 붙여야 엑셀이 #NAME? 없이 연다(가져올 때 뗀다)
    base_font, role_font = font_names(deck, theme)
    if theme or deck.get("fontPreset"):
        opts["default_format_properties"] = {"font_name": base_font or "맑은 고딕", "font_size": float((theme or {}).get("size") or (deck.get("font") or {}).get("size") or 10)}
    vba = None
    if macros and (deck.get("macros") or {}).get("vba"):  # 매크로 통합 문서 - VBA 프로젝트를 넣고 .xlsm 으로(엑셀은 확장자가 .xlsm 이어야 매크로를 연다)
        from common import ASSET_ROOT
        vp = ASSET_ROOT / deck["macros"]["vba"]
        if vp.is_file():
            vba = source_project(vp, deck["macros"].get("modules"), tmp)
            if vba:
                out = out.with_suffix(".xlsm")
    wb = xlsxwriter.Workbook(str(out), opts)
    # 열 너비 px ↔ 엑셀 글자 단위, 그림 앵커 칸 계산 - 엑셀이 이 파일을 그릴 글꼴의 숫자 폭·기본 행 높이에 맞춘다(안 맞으면 그림·열이 엑셀에서 커진다)
    # 엑셀이 쓰는 글꼴 = 테마 글꼴(theme) 또는 xlsxwriter 기본(Calibri 11 + 테마 한글 글꼴 맑은 고딕 - 한국어 엑셀은 맑은 고딕으로 잰다)
    from sheet_import import DEF_COL_PX, mdw_of, row_px_of
    fnt = deck.get("font") or {}
    eff = (opts["default_format_properties"]["font_name"], opts["default_format_properties"]["font_size"]) if "default_format_properties" in opts else ("맑은 고딕", 11)
    mdw = int(fnt.get("mdw") or (7 if deck.get("source") else mdw_of(*eff)))  # 0.25.2 전에 가져온 문서(source, mdw 없음)는 px 를 7 로 쟀다 - 글자 단위가 그대로이게
    row_px = int(fnt.get("rowPx") or row_px_of(*eff))
    wb.max_digit_width, wb.cell_padding, wb.default_col_width = mdw, 5 if mdw <= 8 else 7 if mdw <= 12 else 9, DEF_COL_PX.get(mdw, 64)
    wb.default_row_height = row_px  # 높이를 정하지 않은 행(파일에는 쓰지 않는다 - 엑셀이 글꼴로 정한다)
    if vba:
        wb.add_vba_project(str(vba))
        wb.set_vba_name(deck["macros"].get("codeName") or "ThisWorkbook")
    wb.set_properties({"title": deck.get("title") or deck.get("id") or ""})
    mode = (deck.get("calc") or {}).get("mode") if isinstance(deck.get("calc"), dict) else None
    if mode in ("manual", "autoNoTable"):  # 계산 옵션(수식 → 계산 옵션) - 수동이면 엑셀이 열 때 다시 계산하지 않고 위에서 계산한 값을 쓴다
        wb.set_calc_mode("manual" if mode == "manual" else "auto_except_tables")
    cache, used = {}, set()
    doc_key = str(deck.get("id") or deck.get("title") or "")  # 댓글 GUID 의 바탕(같은 문서 = 같은 GUID)
    sheet_fixes = {}  # 닫은 뒤 고칠 파트 {이름: 글 → 글}(zip_fix - 보호 새 해시 · 그라데이션)
    grads = {}  # 그라데이션 자리 표시 색 → 그라데이션(같은 그라데이션 = 같은 색)
    taken = set()

    def grad_ph(g):
        import json
        if not taken:
            taken.update(x.upper() for x in re.findall(r"#[0-9A-Fa-f]{6}", json.dumps(deck)))
            taken.add("#")
        for ph, x in grads.items():
            if x == g:
                return ph
        n = len(grads)
        while True:  # 문서가 쓰지 않는 색만 자리 표시로
            ph = f"#{0x01FE00 + n:06X}"
            n += 1
            if ph not in taken:
                break
        grads[ph] = g
        return ph

    def fmt(props):
        if not props:
            return None
        k = tuple(sorted(props.items()))
        if k not in cache:
            cache[k] = wb.add_format(props)
        return cache[k]

    tbl_no, tbl_custom = [0], []  # 넣은 표 수(XlsxWriter 표 파트 번호 = 넣은 차례) · 요약 행 사용자 수식(표 번호, 열 번호, 수식)
    placed = []  # (엑셀 시트, 탭) - 차트는 모든 시트를 만든 뒤 넣는다(다른 탭 범위를 시트 이름으로 가리킨다)
    for t in deck.get("sheets") or [{}]:
        ws = wb.add_worksheet(sheet_name(t.get("name"), used))
        if _PREP:
            ws._prepare_formula = types.MethodType(_PREP, ws)  # 같은 결과로 빨리(_fast_prepare)
        placed.append((ws, t))
        if vba:
            ws.set_vba_name(t.get("codeName") or f"Sheet{len(used)}")  # 매크로가 시트를 부르는 이름(가져올 때 옮긴 codeName)
        if t.get("hidden"):
            ws.very_hidden() if t.get("hidden") == "very" else ws.hide()  # "very" = 엑셀 veryHidden(VBA 로만 다시 보임)
            if len(wb.worksheets()) == 1 and not all((x or {}).get("hidden") for x in deck.get("sheets") or []):  # 첫 탭이 숨김이면 보이는 첫 탭을 활성으로 - 안 그러면 XlsxWriter 가 첫 탭 숨김을 풀어 버린다
                ws._nx_first_hidden = True
        elif getattr(wb.worksheets()[0], "_nx_first_hidden", False) and not getattr(wb, "_nx_active", False):
            ws.activate()
            ws.set_first_sheet()
            wb._nx_active = True
        if isinstance(t.get("tabColor"), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", t["tabColor"]):  # 탭 색
            ws.set_tab_color(t["tabColor"])
        if t.get("headers") is False:  # 행·열 머리글 숨김(엑셀 보기 → 머리글)
            ws.hide_row_col_headers()
        if _num(t.get("zoom")) and 10 <= t["zoom"] <= 400 and t["zoom"] != 100:  # 확대 비율(%)
            ws.set_zoom(int(t["zoom"]))
        for letters, w in (t.get("cols") or {}).items():
            if re.fullmatch(r"[A-Z]{1,3}", str(letters)) and isinstance(w, (int, float)):
                c = col_index(letters)
                ws.set_column_pixels(c, c, int(w))
        for r, h in (t.get("rows") or {}).items():
            if str(r).isdigit() and isinstance(h, (int, float)):
                ws.set_row_pixels(int(r) - 1, int(h))
        if t.get("freeze") and CELL.match(str(t["freeze"])):
            ws.freeze_panes(*xl_cell_to_rowcol(t["freeze"]))
        merged = {}  # 병합 왼쪽 위 셀 → 범위 (값·서식은 merge_range 로 한 번에)
        for m in t.get("merges") or []:
            if isinstance(m, str) and ":" in m:
                merged[m.split(":")[0]] = m
        for tb in t.get("tables") or []:  # 엑셀 표 - 셀보다 먼저(add_table 이 머리글 칸을 쓰므로 셀 서식이 뒤에서 덮게)
            a, _, b = str(tb.get("ref", "")).partition(":")
            if not (CELL.match(a) and CELL.match(b or a)):
                continue
            (r1, c1), (r2, c2) = xl_cell_to_rowcol(a), xl_cell_to_rowcol(b or a)
            opt = {"name": tb.get("name"), "header_row": tb.get("header", True), "total_row": bool(tb.get("totals")),
                   "style": tb.get("style") or "Table Style Medium 2", "autofilter": tb.get("header", True)}
            if tb.get("cols"):
                cells0 = t.get("cells") or {}

                def head(j, h):  # 머리글 칸 글이 열 이름과 다르면 칸 글(엑셀은 둘이 같아야 연다 - 편집기에서 머리글을 고친 표)
                    raw = cells0.get(f"{xl_col_to_name(c1 + j)}{r1 + 1}")
                    v = raw.get("v") if isinstance(raw, dict) else raw
                    return v.strip() if tb.get("header", True) and isinstance(v, str) and v.strip() and not (isinstance(raw, dict) and raw.get("f")) else str(h)
                opt["columns"] = [{"header": head(j, h)} for j, h in enumerate(tb["cols"])]
                if tb.get("totals"):  # 요약 행 - 칸에 글/수식이 있으면 표 열에도 적어야 엑셀이 연다(totalsRowLabel · totalsRowFunction · custom 은 totalsRowFormula - 실측 b10j · b10k)
                    for j, col in enumerate(opt["columns"]):
                        sp = total_spec(cells0.get(f"{xl_col_to_name(c1 + j)}{r2 + 1}"), tb.get("name"), col["header"])
                        if sp and sp[0] == "label":
                            col["total_string"] = sp[1]
                        elif sp and sp[0] == "function":
                            col["total_function"] = sp[1]
                        elif sp:
                            tbl_custom.append((tbl_no[0] + 1, j + 1, this_row(sp[1], t, f"{xl_col_to_name(c1 + j)}{r2 + 1}")))
            try:
                ws.add_table(r1, c1, r2, c2, opt)
                tbl_no[0] += 1
            except Exception as e:  # noqa: BLE001 - 표가 겹치거나 이름이 잘못되면 표 없이 셀만
                print(f"  표 {tb.get('name')} 를 넣지 못했다: {e}", file=sys.stderr)
        spill_end = {}  # 동적 배열 기준 칸 → 넘친 범위 끝 (행, 열)
        for ref, c in (t.get("cells") or {}).items():
            if isinstance(c, dict) and c.get("sp") and CELL.match(str(ref)):
                rr, cc = xl_cell_to_rowcol(ref)
                e = spill_end.get(c["sp"], (0, 0))
                spill_end[c["sp"]] = (max(e[0], rr), max(e[1], cc))
        for ref, c in (t.get("cells") or {}).items():
            mm = CELL.match(str(ref))
            if not mm:
                continue
            r, col = int(mm.group(2)) - 1, col_index(mm.group(1))
            d = sheet_theme.resolve_cell(theme, c)
            if d.get("font") in role_font:  # 역할 → 그 세트의 글꼴 이름
                d["font"] = role_font[d["font"]]
            if d.get("link") and not d.get("color") and not d.get("u"):  # 링크 칸 기본 모양(파랑 밑줄 - 화면과 같다 · 가져올 때 이 모양이면 다시 뗀다)
                d = {**d, "color": LINK_COLOR, "u": True}
            gr = grad_of(d.get("grad")) if d.get("grad") else None
            if gr:  # 그라데이션 채움 - XlsxWriter 에 없어 자리 표시 단색으로 쓰고 닫은 뒤 styles.xml 에서 바꾼다(_grad_styles)
                d = {k: v for k, v in d.items() if k != "pat"}
                d["fill"] = grad_ph(gr)
            f = fmt(cell_format(d))
            v = d.get("v")
            if ref in merged:
                a, b = merged.pop(ref).split(":")
                (r1, c1), (r2, c2) = xl_cell_to_rowcol(a), xl_cell_to_rowcol(b)
                ws.merge_range(r1, c1, r2, c2, "", f)
            why = sheet_calc.excel_rejects(str(d["f"]) if str(d.get("f") or "").startswith("=") else "=" + str(d.get("f") or "")) if d.get("f") else None
            if why:  # Excel 이 입력부터 받지 않는 수식(파일째 거부) - 수식은 쓰지 않고 계산 값만(오류는 =#VALUE! 같은 오류 값 칸) · 왕복하면 값이 된다
                print(f"  칸 {t.get('name')}!{ref}: {why} - 수식을 빼고 값만 내보냈다", file=sys.stderr)
                if isinstance(v, str) and v in sheet_calc.ERRS:
                    ws.write_formula(r, col, "=" + v, f, v)
                elif isinstance(v, bool):
                    ws.write_boolean(r, col, v, f)
                elif isinstance(v, (int, float)):
                    ws.write_number(r, col, v, f)
                else:
                    ws.write_string(r, col, "" if v is None else str(v), f)
            elif d.get("f"):
                form = str(d["f"])
                form = form if form.startswith("=") else "=" + form
                form = xlpm(form)  # LET 이름 → _xlpm.이름
                form = xleta(form)  # GROUPBY(…, SUM) → _xlfn.GROUPBY(…, _xleta.SUM)
                form = this_row(form, t, ref)  # 표1[@열] · [@열] → 파일 형식 표1[[#This Row],[열]]
                form = re.sub(r"((?:'[^']+'|[^\W\d][\w.]*)!)?(\$?[A-Z]{1,3}\$?\d+)#", r"ANCHORARRAY(\1\2)", form)  # 넘친 범위 참조 H2# → 엑셀 파일 형식
                if sheet_calc.dynamic(c) or (ref in spill_end and sheet_calc.soft(c)):  # 동적 배열 - 엑셀이 넘침으로 계산하게(넘친 칸 값은 아래에서 그대로 쓴다) · INDEX·XLOOKUP 은 실제로 넘쳤을 때만
                    e = spill_end.get(ref, (r, col))
                    ws.write_dynamic_array_formula(r, col, max(e[0], r), max(e[1], col), form, f, v if v is not None else 0)
                else:
                    ws.write_formula(r, col, form, f, v if v is not None else 0)
            elif isinstance(v, bool):
                ws.write_boolean(r, col, v, f)
            elif isinstance(v, (int, float)):
                ws.write_number(r, col, v, f)
            elif v is None or v == "":
                ws.write_blank(r, col, None, f)
            elif rich_ok(d):  # 칸 안 일부 글자 서식(runs - 가져온 rich text) - 조각마다 글꼴(엑셀 rich string). 글이 v 와 다르면(고친 칸) 쓰지 않는다
                ws.write_rich_string(r, col, *[x for run in d["runs"] if run.get("t") for x in ((fmt(run_props(run, d)), str(run["t"])) if run_props(run) else (str(run["t"]),))], *([f] if f is not None else []))
            else:
                ws.write_string(r, col, str(v), f)
            if d.get("link"):  # 칸 링크(HYPERLINK() 수식과 따로 - 칸 속성)
                put_link(ws, r, col, d)
            if isinstance(d, dict) and isinstance(d.get("cm"), dict) and d.get("note"):  # 메모와 댓글이 한 칸에 - 메모를 답글로 접어 함께 내보낸다
                d = xlsx_comments.fold_note(dict(d))
            cmt = xlsx_comments.thread_of(d.get("cm"))
            if cmt:  # 셀 댓글(스레드) - 옛 메모 자리표(작성자 tc={스레드 GUID})를 쓰고 스레드 파트는 닫은 뒤에(메모와 한 칸에 함께 두지 않는다 - 메모는 위에서 답글로 접혔다)
                ws.write_comment(r, col, xlsx_comments.legacy_text(cmt), {"author": "tc=" + xlsx_comments.thread_guid(doc_key, t.get("id"), cmt)})
                tc_fx.append((len(wb.worksheets()), t.get("id"), ref, cmt))
            elif d.get("note"):
                ws.write_comment(r, col, str(d["note"]))
        for dv in t.get("validations") or []:  # 데이터 유효성 - 목록(드롭다운) · 정수 · 소수 · 날짜 · 시간 · 글 길이 · 사용자 지정 + 입력/오류 메시지(dv_option)
            rng = str(dv.get("range") or "").split()
            opt = dv_option(dv)
            for r in rng if opt else []:
                try:
                    ws.data_validation(r, opt)
                except Exception:  # noqa: BLE001 - 잘못된 범위는 건너뛴다
                    pass
        for cd in t.get("conds") or []:  # 조건부 서식(sheetx.js 와 같은 형식)
            opt = cond_option(wb, cd)
            for r in str(cd.get("range") or "").split() if opt else []:
                try:
                    ws.conditional_format(r, opt)
                except Exception:  # noqa: BLE001 - 잘못된 범위는 건너뛴다
                    pass
        for c in t.get("hiddenCols") or []:  # 숨긴 열·행
            if re.fullmatch(r"[A-Z]{1,3}", str(c)):
                ci = col_index(c)
                info = ws.col_info.get(ci)  # 숨겨도 사용자 너비는 그대로(다시 보이면 그 너비 - 엑셀과 같다)
                ws.set_column_pixels(ci, ci, info.width if info else None, info.column_format if info else None, {"hidden": True})
        flt = t.get("filter") if isinstance(t.get("filter"), dict) else None
        if flt and any(str(tb.get("ref")) == str(flt.get("ref")) for tb in t.get("tables") or []):  # 표 머리글의 필터(편집기는 탭 필터로 그린다) - 표 파트가 필터를 가진다 · 가린 행은 아래에서 그대로
            flt = {k: v for k, v in flt.items() if k == "rows"}
        if flt and FREF.fullmatch(str(flt.get("ref") or "")):  # 자동 필터 - 범위·열 조건, 가린 행은 아래에서 숨긴 행으로(엑셀 파일 형식이 그렇다)
            ws.autofilter(flt["ref"])
            for L, cr in (flt.get("cols") or {}).items():
                if re.fullmatch(r"[A-Z]{1,3}", str(L)) and isinstance(cr, dict):
                    filter_crit(ws, col_index(L), cr)
        for r in list(t.get("hiddenRows") or []) + list((flt or {}).get("rows") or []):
            if str(r).isdigit():
                info = ws.row_info.get(int(r) - 1)  # 숨겨도 사용자 높이는 그대로
                ws.set_row_pixels(int(r) - 1, info.height if info else None, info.row_format if info else None, {"hidden": True})
        if isinstance(t.get("outline"), dict):  # 행 · 열 그룹(윤곽) - 높이 · 너비 · 숨김은 위에서 정한 그대로 두고 수준 · 접힘만 더한다
            outline_set(ws, t["outline"])
        if t.get("grid") is False:
            ws.hide_gridlines(2)
        pr = t.get("print") or {}
        if pr.get("landscape"):
            ws.set_landscape()
        if pr.get("fitHeight") is not None and _num(pr.get("fitHeight")):  # 한 쪽에 맞춤 - 가로 n 쪽 × 세로 m 쪽(0 = 자동)
            ws.fit_to_pages(int(pr.get("fitWidth") or 0), int(pr["fitHeight"]))
        elif pr.get("fitWidth"):
            ws.fit_to_pages(int(pr["fitWidth"]), 0)
        print_setup(ws, pr)
        if isinstance(t.get("protect"), dict):  # 시트 보호(잠긴 칸 = 셀 키 unlock 이 없는 칸)
            protect_sheet(ws, t["protect"], len(wb.worksheets()), sheet_fixes)
        for dr in t.get("drawings") or []:  # 셀에 고정한 그림(px)
            if dr.get("type") == "shape" and dr.get("shape") in LINE_SHAPES:
                # 선·화살표 - XlsxWriter 에 선 도형이 없어 같은 자리 · 크기의 빈 글 상자를 자리 표시로 넣고(앵커 = 닫힌 도형과 같은 계산),
                # 닫은 뒤 _shape_fx 가 그 xdr:sp 를 선(xdr:cxnSp · prstGeom line · a:ln · 머리 · flipV - _line_sp)으로 바꾼다. 그릴 수 없는 선(굵기 0 · 길이 0 · 칸 주소 없음)은 건너뛴다
                if _line_ok(dr) and CELL.match(str(dr.get("at", ""))):
                    r0, c0 = xl_cell_to_rowcol(dr["at"])
                    ws.insert_textbox(r0, c0, "", {"width": int(max(0, float(dr.get("w") or 0))), "height": int(max(0, float(dr.get("h") or 0))),
                                                   "x_offset": max(0, int(dr.get("dx", 0))), "y_offset": max(0, int(dr.get("dy", 0))), "object_position": 1,
                                                   "fill": {"none": True}, "line": {"none": True}})
                    shape_fx.append(dr)  # 닫힌 도형과 같은 목록 · 같은 순서(xdr:sp 와 하나씩 짝)
                continue
            if dr.get("type") == "shape" and CELL.match(str(dr.get("at", ""))):
                # 도형 → 글 상자(XlsxWriter 는 사각형 글 상자만 쓴다 - 둥근 모서리·타원·회전·그림자는 엑셀에서 사각형으로 보인다). 채움·선·글은 옮긴다
                r0, c0 = xl_cell_to_rowcol(dr["at"])
                ln = dr.get("line", {}) if "line" in dr else {}
                grad = shape_style.gradient(dr.get("fill"))  # 그라데이션 - 글 상자는 첫 색 단색으로 만들고 _shape_sp 가 a:gradFill 로 바꾼다
                fill = _shape_rgb(grad[1][0][1] if grad else dr.get("fill"))
                opt = {"width": max(8, int(dr.get("w") or 120)), "height": max(8, int(dr.get("h") or 60)), "x_offset": max(0, int(dr.get("dx", 0))), "y_offset": max(0, int(dr.get("dy", 0))),
                       "object_position": 1, "fill": {"color": fill[0], "transparency": fill[1]} if fill else {"none": True},
                       "align": {"vertical": "middle", "horizontal": "center"}}
                if ln is None:
                    opt["line"] = {"none": True}
                else:
                    lc = _shape_rgb(ln.get("c")) or ("#333333", 0)
                    opt["line"] = {"color": lc[0], "width": float(ln.get("w", 1)), "transparency": lc[1]}
                    if ln.get("dash") in XL_DASH:  # 선 모양 → XlsxWriter dash_type(→ a:prstDash 같은 이름 · dash · dot 은 전과 같은 값 · 0.26.62 부터 9가지)
                        opt["line"]["dash_type"] = XL_DASH[ln["dash"]]
                lk = shape_style.link_safe(dr.get("link"))  # 개체 링크(0.26.61) - xdr:cNvPr 안 a:hlinkClick + drawing 관계(주소 = External · "#탭!A1" = 문서 안 - 칸 링크 link_url 과 같은 꼴)
                if lk and link_url(lk):
                    opt["url"] = link_url(lk)
                ws.insert_textbox(r0, c0, str(dr.get("text") or ""), opt)
                cells = _rot_cells(ws, dr, r0, c0, opt)  # 45°~134° · 225°~314° - 돌린 뒤 상자의 칸(열 너비 · 행 높이 · 숨김은 위에서 다 정했다)
                shape_fx.append({**dr, "_rotCells": cells} if cells else dr)  # 닫은 뒤 drawing XML 에서 모양·회전·투명도·그림자를 고친다(_shape_fx - 쓴 순서 그대로)
                continue
            p = sheet_theme.image_path(theme, dr.get("src")) if dr.get("type") == "image" else None
            if not p or not CELL.match(str(dr.get("at", ""))):
                continue
            from PIL import Image
            iw, ih = Image.open(p).size
            r0, c0 = xl_cell_to_rowcol(dr["at"])
            ilk = shape_style.link_safe(dr.get("link"))  # 그림 개체 링크(0.26.61) - 도형과 같은 a:hlinkClick(없으면 전과 같은 글)
            ws.insert_image(r0, c0, str(p), {"x_offset": max(0, int(dr.get("dx", 0))), "y_offset": max(0, int(dr.get("dy", 0))),
                                              "x_scale": float(dr.get("w") or iw) / iw, "y_scale": float(dr.get("h") or ih) / ih, "object_position": 1,
                                              **({"url": link_url(ilk)} if ilk and link_url(ilk) else {})})
            pcells = _rot_cells(ws, dr, r0, c0, {"width": float(dr.get("w") or iw), "height": float(dr.get("h") or ih),  # 돌린 그림(45°~134° · 225°~314°) - 돌린 뒤 상자의 칸(도형과 같은 함수 · 0.26.59)
                                                 "x_offset": max(0, int(dr.get("dx", 0))), "y_offset": max(0, int(dr.get("dy", 0)))})
            pic_fx.append({**dr, "w": dr.get("w") or iw, "h": dr.get("h") or ih, **({"_rotCells": pcells} if pcells else {})} if dr.get("effect") or pcells else dr)  # 효과(둥근 모서리 adj)는 넣은 크기 px 로 낸다(w · h 가 없으면 그림 원래 크기 - insert_image 와 같다) · 그림 테두리(border) · 그림자(shadow) - XlsxWriter insert_image 에 옵션이 없어 닫은 뒤 _shape_fx 가 xdr:pic 의 spPr 에 a:ln · a:effectLst 를 넣는다(없는 그림도 넣어 순서를 맞춘다)
        for rng in merged.values():  # 값 없는 병합
            a, b = rng.split(":")
            (r1, c1), (r2, c2) = xl_cell_to_rowcol(a), xl_cell_to_rowcol(b)
            ws.merge_range(r1, c1, r2, c2, "", None)
    charts = [(ws, t, dr) for ws, t in placed for dr in t.get("drawings") or [] if isinstance(dr, dict) and dr.get("type") == "chart"]
    if charts:  # 시트 차트 → 엑셀 네이티브 차트(계열 = 시트 범위 참조 - 엑셀에서 고칠 수 있다 · sheet_chart.add_chart). 차트가 없는 문서는 이 줄을 지나지 않는다
        import sheet_chart
        from sheet_link import display
        by = {str(t.get("name") or "").lower(): (ws.name, t) for ws, t in placed}
        for ws, t, dr in charts:
            sheet_chart.add_chart(wb, ws, dr, lambda nm, own=(ws.name, t): own if nm is None else by.get(str(nm).lower()),
                                  lambda tab, r, c: display((tab.get("cells") or {}).get(f"{xl_col_to_name(c)}{r + 1}")))
    define_names(wb, deck)
    wb.close()
    _shape_fx(out, shape_fx, pic_fx)
    if grads:
        sheet_fixes["xl/styles.xml"] = _grad_styles(grads)
    for n, k, form in tbl_custom:  # 요약 행 사용자 수식 - XlsxWriter 에 없어 표 XML 을 고친다(totalsRowFunction="custom" + totalsRowFormula)
        def fx(x, k=k, form=form):
            from xml.sax.saxutils import escape
            return re.sub(rf'<tableColumn id="{k}" ([^>]*?)(?:/>|>(.*?)</tableColumn>)', lambda m: f'<tableColumn id="{k}" {m.group(1)} totalsRowFunction="custom"><totalsRowFormula>{escape(form)}</totalsRowFormula></tableColumn>', x, count=1)
        prev = sheet_fixes.get(f"xl/tables/table{n}.xml")
        sheet_fixes[f"xl/tables/table{n}.xml"] = (lambda x, prev=prev, fx=fx: fx(prev(x))) if prev else fx
    zip_fix(out, sheet_fixes)  # 고칠 것이 없으면 파일을 다시 쓰지 않는다
    xlsx_comments.fx(out, tc_fx, doc_key)  # 댓글이 없으면 아무것도 하지 않는다
    return out


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    ap = argparse.ArgumentParser(description="시트 문서 → xlsx")
    ap.add_argument("id")
    ap.add_argument("--out")
    ap.add_argument("--no-macros", action="store_true", help="매크로(VBA)를 빼고 .xlsx 로")
    a = ap.parse_args()
    if not safe_id(a.id):
        sys.exit(f"쓸 수 없는 id: {a.id}")
    try:
        doc = load_deck(a.id)
        out = export(doc, Path(a.out) if a.out else OUT / f"{a.id}.xlsx", macros=not a.no_macros)
    except (OSError, ValueError) as e:
        sys.exit(str(e))
    print(f"{out.suffix[1:]}: {out}")
    for m in shape_style.export_notes([d for t in doc.get("sheets") or [] if isinstance(t, dict) for d in t.get("drawings") or []]):  # 그대로 옮기지 못한 것(흐림 톤 그림 - 0.26.65) - 서버가 응답 warnings 로
        print(shape_style.NOTICE + m)


if __name__ == "__main__":
    main()
