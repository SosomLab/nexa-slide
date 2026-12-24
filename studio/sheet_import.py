# -*- coding: utf-8 -*-
"""엑셀 .xlsx → 시트 문서(kind sheet, docs/sheets.md) - 값·수식·표시 형식·글꼴·색·채움·맞춤·테두리·병합·열 너비·행 높이·틀 고정·눈금선.

    python3 nexa.py sheet_import <파일.xlsx> [--id <id>] [--title "…"] [--no-limit]     # → decks/<id>.json (id 를 비우면 짧은 해시 · --no-limit = 5000행·200열 넘는 칸까지)

표준 라이브러리(zipfile·ElementTree)만 쓴다. 공유 수식(shared formula)은 셀마다 상대 참조를 옮겨 풀고, 계산값은 v 에 캐시로 둔다.
그림·도형은 작업 공간 assets/sheets/<id>/ 에 PNG 로 두고 탭 drawings 로 같은 자리에 놓는다 - Excel 이 있으면(Windows) 도형 묶음·글 상자까지
떠내고(xlsx_shapes.ps1), 없으면 파일 안의 그림(png·jpg·gif)과 도형 · 선(사각형 · 둥근 모서리 · 타원 · 선 · 화살표 → 벡터 도형 type shape - 0.26.68 _sp_drawing). 선·차트·피벗·스파크라인·슬라이서·데이터 연결·외부 링크·창 나누기·사용자 지정 보기·
표 요약 행 함수는 옮기지 않는다 - 종류마다 결과의 warnings 에 한 줄씩 적는다(sheet_warnings · book_warnings).
칸 링크 · 정렬 확장 · 무늬/그라데이션 · 데이터 유효성 전 종류 · 페이지 설정 · 시트 보호 · 행/열 그룹은 옮긴다(export_xlsx 와 왕복 - tests/sheet_xlsx_fidelity_test.py).
매크로 통합 문서(.xlsm)면 VBA 프로젝트(xl/vbaProject.bin)를 작업 공간 assets/sheets/<id>/ 에 두고 문서 macros 에 적는다 -
내보내면 .xlsm 으로 매크로가 그대로 들어간다(통합 문서·시트 codeName 도 옮겨 매크로가 시트를 찾게). 매크로 단추·양식 컨트롤은 아직 옮기지 않는다.
"""
import argparse
import contextlib
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sheet_theme import THEME_ORDER, _tint  # noqa: E402
import sheet_border  # noqa: E402
import xlsx_comments  # noqa: E402

N = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
BUILTIN_FMT = {1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 9: "0%", 10: "0.00%", 11: "0.00E+00", 14: "yyyy-mm-dd", 15: "d-mmm-yy", 16: "d-mmm",
               17: "mmm-yy", 18: "h:mm AM/PM", 19: "h:mm:ss AM/PM", 20: "h:mm", 21: "h:mm:ss", 22: "yyyy-mm-dd hh:mm", 37: "#,##0 ;(#,##0)",
               38: "#,##0 ;[Red](#,##0)", 39: "#,##0.00;(#,##0.00)", 40: "#,##0.00;[Red](#,##0.00)", 45: "mm:ss", 46: "[h]:mm:ss", 47: "mmss.0", 48: "##0.0E+0", 49: "@"}
MAX_ROWS, MAX_COLS = 5000, 200  # 기본 한도 - 넘는 칸은 옮기지 않고 경고(가져오기 '큰 파일도 전부 가져오기'를 켜면 FULL_LIMITS)
FULL_LIMITS = (1048576, 16384)  # 엑셀 시트 끝(화면 SHEET_MAX 와 같다) - 사실상 제한 없음
HIDDEN_ROWS_CAP, LINK_CELLS_CAP = 2000, 5000  # 기본 한도일 때 숨긴 행 · 범위 링크 칸 상한(전체일 때는 숨긴 행 무제한 · 링크 FULL_LINK_CAP)
FULL_LINK_CAP = 200000  # 전체 가져오기의 범위 링크 칸 상한 - 열 전체에 건 링크가 백만 칸을 돌지 않게
REF_SCAN_CAP = 20000  # 한도 밖 참조를 세어 볼 수식 수(넘으면 "이상")
REF_ANY = re.compile(r"(?<![A-Za-z0-9_.$])\$?([A-Z]{1,3})\$?(\d{1,7})(?![A-Za-z0-9_(])")  # 다른 탭 참조(탭!A1)도 - 한도는 모든 탭에 같다
REF = re.compile(r"(?<![A-Za-z0-9_.$!])(\$?)([A-Z]{1,3})(\$?)(\d{1,7})(?![A-Za-z0-9_(])")


def col_px(width, mdw=7):
    """엑셀 열 너비(파일 값 - 글자 폭 단위, 여백 포함) → px. ECMA-376: trunc((256·w + trunc(128/mdw)) / 256 · mdw).
    mdw = 기본 글꼴의 숫자 최대 폭(px) - Calibri 11 = 7, 맑은 고딕 11 = 8(mdw_of)."""
    return int((256 * float(width) + int(128 / mdw)) / 256 * mdw)


# 기본 글꼴(표준 스타일) 크기별 숫자 최대 폭(px, 96 dpi)과 기본 행 높이(pt) - 엑셀(한국어 365)에서 표준 스타일 글꼴을 바꿔 가며 잰 값
# (기본 열 너비 px = DEF_COL_PX[숫자 폭]). 엑셀은 열 너비를 이 숫자 폭으로 px 로 바꾸고, 높이를 정하지 않은 행은 이 높이로 그린다
_MDW = {"calibri": {8: 6, 9: 6, 10: 7, 11: 7, 12: 8, 14: 10}, "맑은 고딕": {8: 6, 9: 7, 10: 7, 11: 8, 12: 9, 14: 10},
        "굴림": {8: 6, 9: 6, 10: 7, 11: 8, 12: 9, 14: 10}, "바탕": {8: 6, 9: 6, 10: 7, 11: 8, 12: 9, 14: 10},
        "arial": {8: 6, 9: 7, 10: 7, 11: 8, 12: 9, 14: 11}, "aptos narrow": {8: 6, 9: 6, 10: 7, 11: 7, 12: 8, 14: 10}}
_ROWPT = {"calibri": {8: 11.25, 9: 12, 10: 12.75, 11: 15, 12: 15.75, 14: 18.75}, "맑은 고딕": {8: 11.25, 9: 12, 10: 13.5, 11: 16.5, 12: 17.25, 14: 20.25},
          "굴림": {8: 10.5, 9: 11.25, 10: 12, 11: 13.5, 12: 14.25, 14: 18.75}, "바탕": {8: 10.5, 9: 11.25, 10: 12, 11: 13.5, 12: 14.25, 14: 18.75},
          "arial": {8: 11.25, 9: 12, 10: 12.75, 11: 14.25, 12: 15, 14: 18}, "aptos narrow": {8: 11.25, 9: 12, 10: 13.5, 11: 15, 12: 15.75, 14: 18.75}}
for _t in (_MDW, _ROWPT):
    _t.update({"malgun gothic": _t["맑은 고딕"], "gulim": _t["굴림"], "batang": _t["바탕"]})
DEF_COL_PX = {6: 56, 7: 64, 8: 72, 9: 80, 10: 88, 11: 96, 12: 104, 13: 120}  # 기본 열 너비(8.43 글자) px - xlsxwriter 와 같은 표


def mdw_of(name, size):
    t = _MDW.get(str(name or "").strip().lower())
    sz = round(float(size or 11))
    if t:
        return t.get(sz) or t[min(t, key=lambda k: abs(k - sz))]
    return max(5, min(13, round(sz * 0.66)))


def row_px_of(name, size):
    """높이를 정하지 않은 행의 px(엑셀 기본 행 높이)."""
    t = _ROWPT.get(str(name or "").strip().lower())
    sz = round(float(size or 11))
    pt = (t.get(sz) or t[min(t, key=lambda k: abs(k - sz))]) if t else sz * 1.36
    return round(pt / 0.75)


def col_index(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def col_name(c):
    s = ""
    c += 1
    while c:
        c, m = divmod(c - 1, 26)
        s = chr(65 + m) + s
    return s


def split_ref(ref):
    m = re.fullmatch(r"([A-Z]{1,3})(\d+)", ref or "")
    return (int(m.group(2)) - 1, col_index(m.group(1))) if m else (None, None)


def shift_formula(f, dr, dc):
    """수식 안 상대 참조를 dr 행·dc 열 옮긴다($ 고정은 그대로). 따옴표 글은 건드리지 않는다 - 공유 수식 풀기용."""
    parts = re.split(r'("(?:[^"]|"")*")', f)

    def mv(m):
        c = col_index(m.group(2)) + (0 if m.group(1) else dc)
        r = int(m.group(4)) + (0 if m.group(3) else dr)
        return f"{m.group(1)}{col_name(max(c, 0))}{m.group(3)}{max(r, 1)}"
    return "".join(p if p.startswith('"') else REF.sub(mv, p) for p in parts)


def refs_beyond(f, max_rows, max_cols):
    """수식 글이 한도(max_rows 행 · max_cols 열) 밖의 칸을 가리키는가 - A1 참조와 범위 끝(A1:Z9000 의 Z9000). 따옴표 글은 보지 않는다.
    열 전체 · 행 전체 참조(A:A · 1:1)는 A1 꼴이 아니라 세지 않는다. 이름 정의가 A1 꼴(TAX2024)이면 참조로 볼 수 있다(어림)."""
    for p in re.split(r'("(?:[^"]|"")*")', f):
        if p.startswith('"'):
            continue
        for m in REF_ANY.finditer(p):
            if int(m.group(2)) > max_rows or col_index(m.group(1)) >= max_cols:
                return True
    return False


def far_mark(o, max_rows, max_cols):
    """칸 o(수식 f 가 있는 dict)가 한도 밖 칸을 가리키는가 - 가리키고 엑셀이 계산해 둔 값(v)이 있으면 표지 farRef = 그때 수식 글(PG-232).
    계산기(sheetcalc.js · sheet_calc.py)는 farRef 가 지금 f 와 같은 칸을 다시 계산하지 않고 v 를 그대로 쓴다 - 수식 글이 바뀌면(편집 · 행 넣기 · 복사) 저절로 풀린다."""
    if not refs_beyond(o["f"], max_rows, max_cols):
        return False
    if "v" in o:
        o["farRef"] = o["f"]
    return True


# 칸 테두리 style → 셀 키 bd 의 변(PG-194) - 가는 실선(thin · hair)은 색 글(전과 같다) · 그 밖은 {c, w(pt), dash}
BORDER_W = {"medium": (1.5, None), "thick": (2.25, None), "double": (2.25, None), "dashed": (0.75, "dash"), "mediumDashed": (1.5, "dash"),
            "dotted": (0.75, "dot"), "dashDot": (0.75, "dash"), "dashDotDot": (0.75, "dash"), "mediumDashDot": (1.5, "dash"),
            "mediumDashDotDot": (1.5, "dash"), "slantDashDot": (1.5, "dash")}


def border_side(style, c):
    """XLSX 테두리 style · 색 → bd 의 변 값(thin · hair · 모르는 style = 색 글) · double = {c, w 2.25, dbl}(화면 두 줄 · 내보낼 때 double)"""
    w = BORDER_W.get(style)
    if not w:
        return c
    return {"c": c, "w": w[0], **({"dash": w[1]} if w[1] else {}), **({"dbl": True} if style == "double" else {})}


# 옛 색 번호(indexed) 0~63 - 엑셀 기본 표(64 · 65 = 시스템 글자 · 바탕 = 색 없음)
INDEXED = ["000000", "FFFFFF", "FF0000", "00FF00", "0000FF", "FFFF00", "FF00FF", "00FFFF"] * 2 + [
    "800000", "008000", "000080", "808000", "800080", "008080", "C0C0C0", "808080", "9999FF", "993366", "FFFFCC", "CCFFFF", "660066", "FF8080", "0066CC", "CCCCFF",
    "000080", "FF00FF", "FFFF00", "00FFFF", "800080", "800000", "008080", "0000FF", "00CCFF", "CCFFFF", "CCFFCC", "FFFF99", "99CCFF", "FF99CC", "CC99FF", "FFCC99",
    "3366FF", "33CCCC", "99CC00", "FFCC00", "FF9900", "FF6600", "666699", "969696", "003366", "339966", "003300", "333300", "993300", "993366", "333399", "333333"]
UNDERLINES = {"double": "double", "singleAccounting": "singleAccounting", "doubleAccounting": "doubleAccounting"}  # <u val> → 셀 키 u(한 줄은 true)


def _theme_rgb(th):
    """xl/theme/theme1.xml 글 → 테마 색 표 {"dk1" · "lt1" · "dk2" · "lt2" · "accent1~6" · "hlink" · "folHlink": "RRGGBB"}(srgbClr val · sysClr lastClr) - 칸 색 · 그림 테두리(0.26.66)가 같이 쓴다.
    식은 shape_style.theme_colors(0.26.67 - 페이지 DOCX 가져오기의 그림 테두리와 같은 함수 · 결과는 전과 같다)"""
    import shape_style
    return shape_style.theme_colors(th)


def _stream_cells(z, part, box):
    """시트 파트의 칸(c)을 문서 차례(ET.iter 와 같은 차례)로 하나씩 내준다 - 시트 XML 을 통째로 트리로 올리지 않는다(0.26.72 · PG-233 - 큰 XLSX 0.9GB).
    행(row)이 끝나면 그 행의 c 를 트리에서 뗀다(받는 쪽이 c 를 다 쓴 뒤) · 끝난 행이 4096개 쌓일 때마다 남길 것이 없는 행(자식 · 높이 · 숨김 · 윤곽 속성이 없음)도 뗀다.
    아래 코드가 보는 행(높이 · 숨김 · 윤곽 - _ROW_KEEP)과 sheetData 밖의 요소는 그대로 남는다.
    c 안에 주 이름공간이 아닌 요소(확장 - x14 등)가 있으면 떼지 않는다(시트 전체를 훑는 sheet_warnings · cf_ext 가 전과 같은 것을 보게).
    다 돌면 box 에 칸을 뗀 시트 트리의 뿌리를 넣는다 - 아래 코드는 전처럼 그 트리를 읽는다."""
    C, ROW, SD = N + "c", N + "row", N + "sheetData"
    with z.open(part) as fh:
        it = ET.iterparse(fh, events=("start", "end"))
        sd, base, pend = None, 0, 0  # sheetData · 앞에서 이미 추려 둔 자식 수 · 추린 뒤 끝난 행 수
        for ev, e in it:
            if ev == "start":
                if sd is None and e.tag == SD:
                    sd = e
                continue
            if e.tag == C:
                yield e
            elif e.tag == ROW:
                if any(ch.tag != C for ch in e) or any(not d.tag.startswith(N) for d in e.iter()):  # 드물게 - 행 안 확장(extLst) · 칸 안 다른 이름공간 요소
                    e[:] = [ch for ch in e if ch.tag != C or any(not d.tag.startswith(N) for d in ch.iter())]
                else:
                    del e[:]
                pend += 1
                if sd is not None and pend >= 4096:  # 끝난 행 가운데 남길 것이 없는 행(자식 없음 · 아래 코드가 보는 높이 · 숨김 · 윤곽 속성 없음)을 sheetData 에서 뗀다
                    pend = 0
                    k = next((j for j in range(base, len(sd)) if sd[j] is e), None)  # 파서가 앞서 읽어 둔 뒤 행(아직 안 끝남)은 건드리지 않는다 - e 까지만
                    if k is not None:
                        kept = [r for r in sd[base:k + 1] if len(r) or r.tag != ROW or any(a in r.attrib for a in _ROW_KEEP)]
                        sd[base:k + 1] = kept
                        base += len(kept)
        box.append(it.root)


_ROW_KEEP = ("ht", "hidden", "outlineLevel", "collapsed")  # 시트 트리에 남길 행 - import_xlsx(rows · hiddenRows · _rowsAll) · outline_of 가 보는 속성


def _stream_si(z, part):
    """sharedStrings 의 si 를 문서 차례(ET.iter 와 같은 차례)로 하나씩 내준다 - 뿌리(sst)의 자식 하나를 다 읽으면 그 안의 si 를 내주고 뿌리에서 뗀다(0.26.72).
    받는 쪽이 쥔 si(서식 있는 글 - rich_runs)만 남는다. 뿌리가 si 인 이상한 파일은 다 읽은 뒤 전처럼 훑는다."""
    SI = N + "si"
    with z.open(part) as fh:
        it = ET.iterparse(fh, events=("start", "end"))
        root, depth, live = None, 0, True
        for ev, e in it:
            if ev == "start":
                if root is None:
                    root, live = e, e.tag != SI
                depth += 1
                continue
            depth -= 1
            if live and depth == 1:  # 뿌리의 자식 하나가 끝났다
                yield from e.iter(SI)
                del root[:]
        if not live:
            yield from root.iter(SI)


def import_xlsx(src, title=None, max_rows=MAX_ROWS, max_cols=MAX_COLS, stats=None):
    """_import_xlsx 를 zip 을 열고 닫는 틀 안에서 부른다 - 흘려 읽기 생성기(_stream_si · _stream_cells)가 물고 있는 z.open 핸들을 먼저 닫고(ExitStack)
    그다음 zip 을 닫는다. 예외 · 중간에 끝나도 Windows 에서 xlsx 핸들이 남지 않게(GC 를 기다리지 않는다 - 임시 폴더가 지워지도록)."""
    with zipfile.ZipFile(src) as z, contextlib.ExitStack() as es:
        return _import_xlsx(z, es, title, max_rows, max_cols, stats)


def _import_xlsx(z, es, title=None, max_rows=MAX_ROWS, max_cols=MAX_COLS, stats=None):
    """xlsx → (시트 문서 dict 의 sheets 목록, warnings). z = 열린 ZipFile · es = 생성기를 닫을 ExitStack(import_xlsx 가 연다).
    max_rows · max_cols = 옮길 칸의 한도(기본 5000 × 200 - 넘는 칸은 버리고 경고 · FULL_LIMITS = 전부).
    stats(목록)를 주면 탭마다 {name, rows, cols, cells, cut, dropped, srcRows, srcCols} 를 더한다(가져온 크기 · 잘렸으면 원본 크기 - 서버 응답용)."""
    default_lim = (max_rows, max_cols) == (MAX_ROWS, MAX_COLS)
    hidden_cap = HIDDEN_ROWS_CAP if default_lim else None
    link_cap = LINK_CELLS_CAP if default_lim else FULL_LINK_CAP
    names = z.namelist()
    if "xl/workbook.xml" not in names:
        raise ValueError("xl/workbook.xml 이 없다 - Excel 통합 문서가 아니다")
    th = z.read("xl/theme/theme1.xml").decode("utf-8") if "xl/theme/theme1.xml" in names else ""
    tc = _theme_rgb(th)

    def color(e):
        if e is None:
            return None
        if e.get("rgb"):
            return "#" + e.get("rgb")[-6:].upper()
        if e.get("theme") is not None and int(e.get("theme")) < len(THEME_ORDER) + 2:  # 10 · 11 = 링크 · 열어 본 링크(엑셀 '하이퍼링크' 스타일 글자색)
            h = tc.get((THEME_ORDER + ["hlink", "folHlink"])[int(e.get("theme"))], "000000")
            t = float(e.get("tint") or 0)
            return _tint(h, t) if t else "#" + h.upper()
        if e.get("indexed") is not None and e.get("indexed").isdigit():  # 옛 색 번호 - 통합 문서가 바꾼 표(indexedColors)가 먼저 · 64 · 65 = 시스템 색(없음)
            ix = int(e.get("indexed"))
            tbl = idx_colors if ix < len(idx_colors) and idx_colors[ix] else INDEXED
            return "#" + tbl[ix][-6:].upper() if ix < len(tbl) else None
        return None
    ss, ss_si = [], []
    if "xl/sharedStrings.xml" in names:
        for si in es.enter_context(contextlib.closing(_stream_si(z, "xl/sharedStrings.xml"))):  # 흘려 읽기(0.26.72 - 큰 공유 문자열 표를 통째로 올리지 않는다 · 차례 · 값은 전과 같다)
            ss.append("".join(t.text or "" for t in si.iter(N + "t")))
            ss_si.append(si if si.find(N + "r") is not None else None)  # 칸 안 일부 글자 서식(rich text) - 칸에서 runs 로(rich_runs)
    st = ET.fromstring(z.read("xl/styles.xml")) if "xl/styles.xml" in names else None
    idx_colors = [c.get("rgb") or "" for c in st.iter(N + "rgbColor")] if st is not None else []  # <colors><indexedColors> - 통합 문서가 바꾼 옛 색 표
    fmts ={int(n.get("numFmtId")): n.get("formatCode") for n in (st.iter(N + "numFmt") if st is not None else [])}
    fonts = st.find(N + "fonts") if st is not None else None
    fills = st.find(N + "fills") if st is not None else None
    borders = st.find(N + "borders") if st is not None else None
    xfs = st.find(N + "cellXfs") if st is not None else None
    dxfs = list(st.find(N + "dxfs")) if st is not None and st.find(N + "dxfs") is not None else []  # 조건부 서식이 쓰는 서식
    f0 = fonts[0] if fonts is not None and len(fonts) else None
    base_font = {"name": f0.find(N + "name").get("val") if f0 is not None and f0.find(N + "name") is not None else None,
                 "size": float(f0.find(N + "sz").get("val")) if f0 is not None and f0.find(N + "sz") is not None else 11.0}
    # 열 너비를 재는 글꼴 - 표준 글꼴이 테마 글꼴(scheme minor·major)이면 테마의 한글 글꼴(Hang, 한국어 엑셀이 쓰는 것) 또는 라틴 글꼴
    wfont = base_font["name"]
    sch = f0.find(N + "scheme") if f0 is not None else None
    if sch is not None and sch.get("val") in ("minor", "major"):
        blk = re.search(rf"<a:{sch.get('val')}Font>(.*?)</a:{sch.get('val')}Font>", th, re.S)
        hang = re.search(r'<a:font script="Hang" typeface="([^"]+)"', blk.group(1)) if blk else None
        latin = re.search(r'<a:latin typeface="([^"]+)"', blk.group(1)) if blk else None
        wfont = (hang or latin).group(1) if (hang or latin) else wfont
    mdw = mdw_of(wfont, base_font["size"])
    base_font["mdw"], base_font["rowPx"] = mdw, row_px_of(wfont, base_font["size"])
    style_cache = {}

    def style(s):
        """셀 서식 번호 → 셀 키 dict(b·i·u·color·fill·align·valign·wrap·size·fmt·bd)."""
        if s in style_cache or xfs is None:
            return style_cache.get(s, {})
        x = xfs[int(s)] if int(s) < len(xfs) else None
        d = {}
        if x is None:
            style_cache[s] = d
            return d
        nid = int(x.get("numFmtId") or 0)
        fc = fmts.get(nid) or BUILTIN_FMT.get(nid)
        if fc and fc != "General":
            d["fmt"] = fc
        f = fonts[int(x.get("fontId") or 0)] if fonts is not None else None
        if f is not None:
            if f.find(N + "b") is not None and f.find(N + "b").get("val") not in ("0", "false"):
                d["b"] = True
            if f.find(N + "i") is not None and f.find(N + "i").get("val") not in ("0", "false"):
                d["i"] = True
            if f.find(N + "u") is not None and f.find(N + "u").get("val") != "none":
                d["u"] = UNDERLINES.get(f.find(N + "u").get("val"), True)  # 이중 · 회계용 밑줄은 이름 그대로
            va = f.find(N + "vertAlign")
            if va is not None and va.get("val") in ("superscript", "subscript"):  # 위 · 아래 첨자
                d["va"] = "super" if va.get("val") == "superscript" else "sub"
            if f.find(N + "strike") is not None and f.find(N + "strike").get("val") not in ("0", "false"):
                d["strike"] = True
            c = color(f.find(N + "color"))
            if c and c not in ("#000000",):
                d["color"] = c
            sz = f.find(N + "sz")
            if sz is not None and float(sz.get("val")) != base_font["size"]:
                d["size"] = float(sz.get("val"))
            fn = f.find(N + "name")
            if fn is not None and fn.get("val") and fn.get("val") != base_font["name"]:  # 기본과 다른 칸 글꼴(화면·내보내기 font)
                d["font"] = fn.get("val")
        fe = fills[int(x.get("fillId") or 0)] if fills is not None and int(x.get("fillId") or 0) < len(fills) else None
        pf = fe.find(N + "patternFill") if fe is not None else None
        if pf is not None and pf.get("patternType") == "solid":
            c = color(pf.find(N + "fgColor"))
            if c:
                d["fill"] = c
        elif pf is not None and pf.get("patternType") not in (None, "none"):  # 채움 무늬 - 무늬 색(fg) · 바탕 색(bg)
            pat = {"t": pf.get("patternType")}
            for k in ("fg", "bg"):
                c = color(pf.find(N + k + "Color"))
                if c:
                    pat[k] = c
            d["pat"] = pat
        gf = fe.find(N + "gradientFill") if fe is not None else None
        if gf is not None:  # 그라데이션 - 선형(degree) · 가운데에서(path)
            stops = [[float(s.get("position") or 0), color(s.find(N + "color")) or "#FFFFFF"] for s in gf.findall(N + "stop")]
            if len(stops) >= 2:
                g = {"deg": float(gf.get("degree") or 0), "stops": [[int(p) if p.is_integer() else p, c] for p, c in stops]}
                g["deg"] = int(g["deg"]) if g["deg"].is_integer() else g["deg"]
                if gf.get("type") == "path":
                    g.pop("deg")
                    g["path"] = {k: float(gf.get(a) or 0) for k, a in (("l", "left"), ("r", "right"), ("t", "top"), ("b", "bottom"))}
                elif not g["deg"]:
                    g.pop("deg")
                d["grad"] = g
        b = borders[int(x.get("borderId") or 0)] if borders is not None else None
        if b is not None:
            bd = {}
            for k, side in (("t", "top"), ("r", "right"), ("b", "bottom"), ("l", "left")):
                e = b.find(N + side)
                if e is not None and e.get("style") and e.get("style") != "none":
                    bd[k] = border_side(e.get("style"), color(e.find(N + "color")) or "#000000")
            if bd:
                vals = list(bd.values())
                d["bd"] = vals[0] if len(bd) == 4 and all(isinstance(v, str) and v == vals[0] for v in vals) else bd
            de = b.find(N + "diagonal")
            up, dn = b.get("diagonalUp") in ("1", "true"), b.get("diagonalDown") in ("1", "true")
            if de is not None and de.get("style") and de.get("style") != "none" and (up or dn):  # 대각선 테두리 {up, down, c, w, dash, dbl}
                sd = border_side(de.get("style"), color(de.find(N + "color")) or "#000000")
                d["diag"] = {**({"up": True} if up else {}), **({"down": True} if dn else {}), **(sd if isinstance(sd, dict) else {"c": sd})}
        prot = x.find(N + "protection")
        if prot is not None:  # 칸 보호 - 잠금 풀림(엑셀 기본은 잠김) · 수식 숨김
            if prot.get("locked") in ("0", "false"):
                d["unlock"] = True
            if prot.get("hidden") in ("1", "true"):
                d["hideF"] = True
        al = x.find(N + "alignment")
        if al is not None:
            if al.get("horizontal") in ("left", "center", "right", "fill", "justify", "distributed"):  # 채우기 · 양쪽 맞춤 · 균등 분할도
                d["align"] = al.get("horizontal")
            elif al.get("horizontal") == "centerContinuous":
                d["align"] = "center"
            if al.get("vertical") in ("top", "center", "bottom", "justify", "distributed"):
                d["valign"] = {"center": "middle"}.get(al.get("vertical"), al.get("vertical"))
            if al.get("wrapText") in ("1", "true"):
                d["wrap"] = True
            ind = int(al.get("indent")) if (al.get("indent") or "").isdigit() else 0
            if ind > 0:  # 들여쓰기 단계
                d["indent"] = min(15, ind)
            rot = int(al.get("textRotation")) if (al.get("textRotation") or "").isdigit() else 0
            if rot == 255:  # 세로 쌓기
                d["vert"] = True
            elif 0 < rot <= 90:  # 위로(시계 반대) 0~90
                d["rot"] = rot
            elif 90 < rot <= 180:  # 아래로 = -(값 - 90)
                d["rot"] = 90 - rot
            if al.get("shrinkToFit") in ("1", "true"):
                d["shrink"] = True
        style_cache[s] = d
        return d
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {}
    if "xl/_rels/workbook.xml.rels" in names:
        for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")):
            t = r.get("Target") or ""
            rels[r.get("Id")] = t.lstrip("/") if t.startswith("/") else "xl/" + t
    persons = xlsx_comments.persons_of(z, _rels_of(z, "xl/workbook.xml"))  # 댓글(스레드) 작성자 - person id → 이름
    tabs, warnings = [], []
    any_cut, ref_scan, ref_late, marked = False, [0], [], 0  # 잘린 탭이 있었는가 · 한도 밖 참조를 세어 본 수식 수 · 앞 탭이 안 잘려 미뤄 둔 참조 경고 [(자리, 탭 이름, 개수, 다 셌는가)] · farRef 표지를 단 칸 수(PG-232)
    for k, sh in enumerate(wb.iter(N + "sheet")):
        part = rels.get(sh.get(R + "id"))
        if not part or part not in names:
            continue
        x_box = []  # 흘려 읽기가 끝나면 칸(c)을 뺀 시트 트리 - 아래(열 · 행 · 병합 · 조건부 서식 · 링크 …)는 전처럼 x 를 읽는다
        cells, shared, arrays, spills = {}, {}, 0, []
        maxr = maxc = 0
        cut = False
        dropped = src_r = src_c = 0  # 한도 밖이라 버린 칸 수 · 원본의 실제 크기(버린 칸까지)
        far, far_all = 0, True  # 한도 밖을 가리키는 수식 수 · 모든 수식을 다 세어 봤는가(REF_SCAN_CAP)
        for c in es.enter_context(contextlib.closing(_stream_cells(z, part, x_box))):  # 칸을 문서 차례로 하나씩(0.26.72 - 시트 XML 을 통째로 올리지 않는다 · PG-233)
            r0, c0 = split_ref(c.get("r"))
            if r0 is None:
                continue
            if r0 >= max_rows or c0 >= max_cols:
                cut = True
                dropped += 1
                src_r, src_c = max(src_r, r0 + 1), max(src_c, c0 + 1)
                continue
            t, v, f = c.get("t"), c.find(N + "v"), c.find(N + "f")
            val = v.text if v is not None else None
            o = dict(style(c.get("s") or "0"))
            if t == "s" and val is not None:
                o["v"] = ss[int(val)] if int(val) < len(ss) else ""
                rr = rich_runs(ss_si[int(val)], color, base_font, o) if int(val) < len(ss_si) and ss_si[int(val)] is not None else None
                if rr:
                    o["runs"] = rr
            elif t == "inlineStr":
                o["v"] = "".join(tt.text or "" for tt in c.iter(N + "t"))
            elif t == "b" and val is not None:
                o["v"] = val == "1"
            elif t == "e" and val is not None:
                o["v"] = val
            elif t == "str" and val is not None:
                o["v"] = val
            elif val is not None:
                try:
                    fv = float(val)
                    o["v"] = int(fv) if fv.is_integer() and abs(fv) < 1e15 else fv
                except ValueError:
                    o["v"] = val
            if f is not None:
                if f.get("t") == "shared" and f.get("si") is not None:
                    if f.text:  # 공유 수식의 원본 칸
                        shared[f.get("si")] = (f.text, r0, c0)
                        o["f"] = "=" + f.text
                    elif f.get("si") in shared:
                        txt, sr, sc = shared[f.get("si")]
                        o["f"] = "=" + shift_formula(txt, r0 - sr, c0 - sc)
                elif f.text:
                    o["f"] = "=" + f.text
                if o.get("f"):
                    o["f"] = re.sub(r"_xl(?:fn|ws|pm|eta)\.", "", o["f"])  # 새 함수 접두사(_xlfn.TEXTJOIN) - 화면·계산기는 맨 이름을 쓴다(내보낼 때 XlsxWriter 가 다시 붙인다)
                    o["f"] = o["f"].replace("[#This Row],", "@")  # 파일 형식 표1[[#This Row],[열]] → 화면 형식 표1[@[열]]
                    o["f"] = re.sub(r"ANCHORARRAY\(((?:'[^']+'|[^\W\d][\w.]*)!)?(\$?[A-Z]{1,3}\$?\d+)\)", r"\1\2#", o["f"])  # 넘친 범위 참조 - 화면에서 쓰는 H2#
                    if (max_rows, max_cols) != FULL_LIMITS:  # 옮기지 않은 칸을 가리키는 수식 - 다시 계산하면 엑셀 값과 달라질 수 있다(경고용으로 세기만)
                        if ref_scan[0] < REF_SCAN_CAP:
                            ref_scan[0] += 1
                            hit = far_mark(o, max_rows, max_cols)
                            far += hit
                            marked += hit and "farRef" in o
                        else:
                            far_all = False
                if f.get("t") == "array":
                    if c.get("cm") or ":" in str(f.get("ref") or ""):  # 동적 배열(넘침) · 여러 칸 배열 수식 - 넘친 칸은 아래에서 sp 로
                        o["da"] = True
                        spills.append((str(f.get("ref") or c.get("r")), c.get("r")))
                    else:
                        arrays += 1
            o = {kk: vv for kk, vv in o.items() if vv not in (None, "")}
            if o.get("indent") and o.get("align") == "left" and not (isinstance(o.get("v"), (int, float)) and not isinstance(o.get("v"), bool)) and not o.get("f"):
                o.pop("align")  # 들여쓰기는 엑셀 파일에 왼쪽 정렬로 적힌다(일반 정렬엔 들여쓰기가 없다) - 글 칸에서는 일반 정렬과 같으니 적지 않는다(편집기 꼴 = 들여쓰기만)
            if not o:
                continue
            cells[c.get("r")] = o["v"] if list(o) == ["v"] else o
            maxr, maxc = max(maxr, r0 + 1), max(maxc, c0 + 1)
        x = x_box[0]
        for ref, anchor in spills:  # 넘친 칸 = 엑셀이 저장한 값 + 기준 칸(sp) - 계산기가 다시 채운다
            a, _, b = ref.partition(":")
            (r1, c1), (r2, c2) = split_ref(a), split_ref(b or a)
            for rr in range(r1, min(r2, max_rows - 1) + 1):
                for cc in range(c1, min(c2, max_cols - 1) + 1):
                    key = f"{col_name(cc)}{rr + 1}"
                    if key != anchor and key in cells:
                        cells[key] = {**(cells[key] if isinstance(cells[key], dict) else {"v": cells[key]}), "sp": anchor}
        tab = {"id": f"t{len(tabs) + 1:02d}", "name": sh.get("name") or f"Sheet{k + 1}", "cells": cells}
        sp = x.find(N + "sheetPr")
        if sp is not None and sp.get("codeName"):  # 매크로(VBA)가 시트를 부르는 이름
            tab["codeName"] = sp.get("codeName")
        if sh.get("state") in ("hidden", "veryHidden"):
            tab["hidden"] = "very" if sh.get("state") == "veryHidden" else True  # "very" = VBA 로만 다시 보이는 숨김(내보낼 때 그대로)
        tcol = color(sp.find(N + "tabColor")) if sp is not None else None
        if tcol:  # 탭 색
            tab["tabColor"] = tcol
        cols = {}
        col_cap = max_cols if default_lim else min(max_cols, max(MAX_COLS, maxc + 2))  # 전체 가져오기 - <col max="16384"> 같은 끝까지의 열 설정이 열 1만6천 개로 불지 않게(쓴 열 + 2 · 적어도 200)
        fp0 = x.find(N + "sheetFormatPr")
        def_w = col_px(fp0.get("defaultColWidth"), mdw) if fp0 is not None and fp0.get("defaultColWidth") else DEF_COL_PX.get(mdw, 64)
        def_h = {base_font["rowPx"]} | ({round(float(fp0.get("defaultRowHeight")) / 0.75)} if fp0 is not None and fp0.get("defaultRowHeight") else set())
        for cc in x.iter(N + "col"):
            if cc.get("width") and not (cc.get("customWidth") not in ("1", "true") and (cc.get("outlineLevel") or cc.get("collapsed"))):  # 그룹 표시만 있는 기본 너비 열은 너비를 적지 않는다
                w = col_px(cc.get("width"), mdw)
                if w == def_w or (w == 0 and cc.get("hidden") in ("1", "true")):  # 기본 너비와 같거나 숨김 때문에 0 으로 적힌 너비는 적지 않는다
                    continue
                for ci in range(int(cc.get("min")) - 1, min(int(cc.get("max")), col_cap)):
                    cols[col_name(ci)] = w
        if cols:
            tab["cols"] = cols
        rows = {r.get("r"): round(float(r.get("ht")) / 0.75) for r in x.iter(N + "row") if r.get("ht") and r.get("customHeight") in ("1", "true")}
        rows = {k: h for k, h in rows.items() if h not in def_h}  # 기본 높이와 같은 값(숨긴 행에 엑셀 · XlsxWriter 가 적어 둔 것 포함)은 적지 않는다
        hr = [r.get("r") for r in x.iter(N + "row") if r.get("hidden") in ("1", "true")]
        if hidden_cap is not None and len(hr) > hidden_cap:  # 기본 한도 - 숨긴 행은 앞의 2000개만(전에는 말없이 잘랐다)
            warnings.append(f"{tab['name']}: 숨긴 행 {len(hr)}개 중 앞의 {hidden_cap}개만 숨겼다(나머지는 보인다)")
            hr = hr[:hidden_cap]
        if hr:
            tab["hiddenRows"] = hr
        hc = [col_name(ci) for cc in x.iter(N + "col") if cc.get("hidden") in ("1", "true") for ci in range(int(cc.get("min")) - 1, min(int(cc.get("max")), col_cap))]
        if hc:
            tab["hiddenCols"] = hc
        if rows:
            tab["rows"] = rows
        merges = [m.get("ref") for m in x.iter(N + "mergeCell")]
        if merges:
            tab["merges"] = merges
        sv = x.find(N + "sheetViews")
        v0 = sv.find(N + "sheetView") if sv is not None else None
        if v0 is not None:
            if v0.get("showGridLines") in ("0", "false"):
                tab["grid"] = False
            if v0.get("showRowColHeaders") in ("0", "false"):  # 행·열 머리글 숨김
                tab["headers"] = False
            zs = v0.get("zoomScale")
            if zs and zs.isdigit() and int(zs) != 100 and 10 <= int(zs) <= 400:  # 확대 비율(%)
                tab["zoom"] = int(zs)
            pane = v0.find(N + "pane")
            if pane is not None and pane.get("state") in ("frozen", "frozenSplit") and pane.get("topLeftCell"):
                tab["freeze"] = pane.get("topLeftCell")
        dvs = [d for d in (dv_of(dv) for dv in x.iter(N + "dataValidation")) if d]
        if dvs:
            tab["validations"] = dvs
        tab["size"] = {"rows": max(maxr + 20, 50), "cols": max(maxc + 2, 12)}
        fp = x.find(N + "sheetFormatPr")  # 그림 자리 계산용 기본 열 너비·행 높이(px) - to_doc 이 쓰고 지운다
        tab["_defW"] = col_px(fp.get("defaultColWidth"), mdw) if fp is not None and fp.get("defaultColWidth") else DEF_COL_PX.get(mdw, 64)
        tab["_rowsAll"] = {r.get("r"): round(float(r.get("ht")) / 0.75) for r in x.iter(N + "row") if r.get("ht")}  # 사용자 지정이 아닌 행 높이도(그림 자리)
        tab["_defH"] = round(float(fp.get("defaultRowHeight")) / 0.75) if fp is not None and fp.get("defaultRowHeight") and fp.get("customHeight") in ("1", "true") else base_font["rowPx"]  # 정하지 않은 기본 높이는 엑셀이 글꼴로 정한다
        tab["_part"] = part
        if arrays:
            warnings.append(f"{tab['name']}: 배열 수식 {arrays}개는 일반 수식으로 옮겼다")
        if cut:  # 앞부분 "{이름}: 5000행·200열을 넘는 칸" 은 전과 같다(찾는 글이 있을 수 있다) - 버린 칸 수 · 원본 크기를 덧붙인다
            any_cut = True
            warnings.append(f"{tab['name']}: {max_rows}행·{max_cols}열을 넘는 칸 {dropped:,}개는 옮기지 않았다(원본 {max(maxr, src_r):,}행 × {max(maxc, src_c):,}열)")
        if far:  # 옮기지 않은 칸을 가리키는 수식 - 이 탭이 안 잘렸으면 뒤 탭이 잘렸는지 보고 나서(다른 탭 참조)
            if any_cut:
                warnings.append(far_text(tab["name"], far, far_all))
            else:
                ref_late.append((len(warnings), tab["name"], far, far_all))
        if stats is not None:
            stats.append({"name": tab["name"], "rows": maxr, "cols": maxc, "cells": len(cells), "cut": cut,
                          **({"dropped": dropped, "srcRows": max(maxr, src_r), "srcCols": max(maxc, src_c)} if cut else {})})
        conds, skipped, approx = [], 0, []
        ext = cf_ext(x)
        rules = [(r, cf.get("sqref")) for cf in x.iter(N + "conditionalFormatting") for r in cf.findall(N + "cfRule")]
        rules.sort(key=lambda p: int(p[0].get("priority") or 0) if (p[0].get("priority") or "").isdigit() else 0)  # 우선순위 차례(1 = 맨 앞) - 파일 안 차례와 다를 수 있다
        for rule, sq in rules:
            cd = cond_of(rule, sq, dxfs, color, ext, approx)
            if cd:
                conds.append(cd)
            else:
                skipped += 1
        if conds:
            tab["conds"] = conds
        if skipped:
            warnings.append(f"{tab['name']}: 조건부 서식 {skipped}개(표준 편차 평균 · 2010 확장 아이콘 등)는 옮기지 않았다")
        if approx:
            warnings.append(f"{tab['name']}: 조건부 서식 {len(approx)}개는 기준을 자동으로 바꿔 옮겼다({', '.join(sorted(set(approx)))}) - 색 · 막대 · 아이콘 위치가 조금 다를 수 있다")
        sheet_warnings(x, tab["name"], warnings)
        af = x.find(N + "autoFilter")  # 시트 자동 필터(엑셀 표의 필터는 표 파트에 따로 있다)
        if af is not None and af.get("ref"):
            flt, lost = filter_of(af, dxfs, color)
            ag = split_ref(flt["ref"].split(":")[0]), split_ref(flt["ref"].split(":")[-1])
            if flt.get("cols") and ag[0][0] is not None and ag[1][0] is not None:  # 범위 안(머리글 아래)의 숨긴 행 = 필터가 가린 행 - 엑셀 파일은 둘을 가르지 않는다
                inside = [r for r in tab.get("hiddenRows") or [] if ag[0][0] + 1 < int(r) <= ag[1][0] + 1]
                if inside:
                    flt["rows"] = inside
                    rest = [r for r in tab["hiddenRows"] if r not in inside]
                    if rest:
                        tab["hiddenRows"] = rest
                    else:
                        tab.pop("hiddenRows")
            tab["filter"] = flt
            if lost:
                warnings.append(f"{tab['name']}: 필터 조건 {lost}개(날짜 묶음·평균 위/아래 같은 동적 조건)는 옮기지 않았다 - 가린 행은 그대로")
        for rel in _rels_of(z, part):  # 메모(옛 형식 comments - 엑셀이 스레드 메모도 함께 남긴다) → 셀 note
            if not rel.get("Type", "").endswith("/comments"):
                continue
            cp = "xl/" + rel.get("Target").replace("../", "")
            if cp not in names:
                continue
            cx = ET.fromstring(z.read(cp))
            authors = [a.text or "" for a in cx.iter(N + "author")]
            for cm in cx.iter(N + "comment"):
                ref, txt = cm.get("ref"), "".join(t.text or "" for t in cm.iter(N + "t")).strip()
                au = authors[int(cm.get("authorId") or 0)] if authors and int(cm.get("authorId") or 0) < len(authors) else ""
                if xlsx_comments.is_placeholder(au, txt):  # 스레드 댓글의 자리표 - 아래에서 스레드로 읽는다(메모가 아니다)
                    continue
                if au and txt.startswith(au + ":"):  # 엑셀이 앞에 붙이는 "작성자:" 줄
                    txt = txt[len(au) + 1:].strip()
                if ref and txt and split_ref(ref)[0] is not None:
                    c0 = cells.get(ref)
                    cells[ref] = {**(c0 if isinstance(c0, dict) else {} if c0 is None else {"v": c0}), "note": txt}
        for ref, th in xlsx_comments.read(z, _rels_of(z, part), persons).items():  # 댓글(스레드 - threadedComments) → 셀 cm(작성자 = persons)
            if split_ref(ref)[0] is not None:
                c0 = cells.get(ref)
                c1 = {**(c0 if isinstance(c0, dict) else {} if c0 is None else {"v": c0}), "cm": th}
                xlsx_comments.fold_note(c1)  # 한 칸에 메모와 댓글을 함께 두지 않는다 - 메모는 스레드의 답글로 접는다(버리지 않는다)
                cells[ref] = c1
        tables = []  # 엑셀 표 - 이름·범위·열 이름(구조적 참조 표1[열] 계산)·머리글/요약 행·스타일
        for rel in _rels_of(z, part):
            if not rel.get("Type", "").endswith("/table"):
                continue
            tp = "xl/" + rel.get("Target").replace("../", "")
            if tp not in names:
                continue
            tx = ET.fromstring(z.read(tp))
            t = {"name": tx.get("displayName") or tx.get("name"), "ref": tx.get("ref"),
                 "cols": [c.get("name") for c in tx.iter(N + "tableColumn")]}
            (tr1, tc1), (tr2, _) = split_ref((t["ref"] or "A1").split(":")[0]), split_ref((t["ref"] or "A1").split(":")[-1])
            fns = [c.get("totalsRowFunction") for j, c in enumerate(tx.iter(N + "tableColumn")) if c.get("totalsRowFunction") not in (None, "none")
                   and (tr2 is None or cells.get(f"{col_name(tc1 + j)}{tr2 + 1}") in (None, ""))]  # 요약 칸에 값 · 수식이 있으면 그대로 옮겨진다 - 칸이 빈 함수만 센다
            if fns:  # 요약 행 함수 - 요약 행이 있다는 것(totals)과 칸 값 · 수식만 옮긴다
                warnings.append(f"{tab['name']}: 표 {t['name']} 요약 행 함수 {len(fns)}개({', '.join(sorted(set(fns)))})는 표 설정으로 옮기지 않았다 - 요약 칸의 값 · 수식은 그대로")
            if tx.get("headerRowCount") == "0":
                t["header"] = False
            if int(tx.get("totalsRowCount") or 0):
                t["totals"] = True
            si = tx.find(N + "tableStyleInfo")
            if si is not None and si.get("name"):
                t["style"] = si.get("name")
            if t["name"] and t["ref"]:
                tables.append(t)
        if tables:
            tab["tables"] = tables
        read_links(z, x, part, cells, tc, max_rows, max_cols, link_cap)
        pr = print_of(x)
        if pr:
            tab["print"] = pr
        pt = protect_of(x.find(N + "sheetProtection"))
        if pt:
            tab["protect"] = pt
        ol = outline_of(x, sp, col_cap)
        if ol:
            tab["outline"] = ol
        sheet_border.fold_tab(tab)  # 칸 테두리 - 병합 안 가려진 칸의 bd 는 버리고 바깥 변만 왼쪽 위 칸에 · Excel 이 두 칸에 겹쳐 쓴 맞닿은 변은 소유 칸 하나로(PG-194)

        tabs.append(tab)
    if any_cut:  # 앞 탭(안 잘림)의 수식이 뒤에 잘린 탭을 가리킬 수 있다 - 미뤄 둔 경고를 제자리에(뒤에서부터 넣어 자리가 밀리지 않게)
        for at, name, nf, whole in reversed(ref_late):
            warnings.insert(at, far_text(name, nf, whole))
    elif marked:  # 잘린 칸이 없다 - 한도 밖 칸은 원래 비어 있어 다시 계산해도 같다(표지를 지운다)
        for t in tabs:
            for v in t["cells"].values():
                if isinstance(v, dict):
                    v.pop("farRef", None)
    import sheet_chart
    read = sheet_chart.read_charts(z, tabs, warnings, _rels_of, _offset_px)  # 차트 XML → 시트 차트 개체(Excel 없이 - 계열이 한 덩어리 범위면 range · 아니면 값) · 못 읽은 종류는 아래 경고 · 그림 분기
    book_warnings(z, wb, warnings, read)
    return tabs, warnings, base_font


DV_TYPES = {"whole": "whole", "decimal": "decimal", "date": "date", "time": "time", "textLength": "textLength", "custom": "custom", "none": "any"}
DV_OPS = {"between": "between", "notBetween": "notBetween", "equal": "eq", "notEqual": "ne", "greaterThan": "gt", "lessThan": "lt", "greaterThanOrEqual": "ge", "lessThanOrEqual": "le"}


def rich_runs(si, color, base_font, cell=None):
    """공유 문자열의 서식 있는 조각(<r><rPr>) → 칸 runs [{t, b, i, u, s, c, size, font, sup, sub}] | None(서식 조각이 없거나 글이 다르면).
    통합 문서 기본 글꼴 · 크기와 같은 값 · 테마 글자색(tx1)은 적지 않는다(엑셀은 조각마다 글꼴 전부를 적는다 - 우리가 내보낸 것을 다시 읽으면 같은 runs).
    모양(키 이름)은 페이지 · 슬라이드 글 조각(nexa-text runs)과 같다 - 크기는 pt."""
    runs = []
    for r in si.findall(N + "r"):
        o = {"t": "".join(x.text or "" for x in r.findall(N + "t"))}
        rp = r.find(N + "rPr")
        on = lambda tag: rp is not None and rp.find(N + tag) is not None and rp.find(N + tag).get("val") not in ("0", "false")  # noqa: E731
        if on("b"):
            o["b"] = True
        if on("i"):
            o["i"] = True
        if rp is not None and rp.find(N + "u") is not None and rp.find(N + "u").get("val") != "none":
            o["u"] = True
        if on("strike"):
            o["s"] = True
        if rp is not None:
            sz = rp.find(N + "sz")
            if sz is not None and sz.get("val"):
                v = float(sz.get("val"))
                if v != base_font.get("size"):
                    o["size"] = int(v) if v.is_integer() else v
            fn = rp.find(N + "rFont")
            if fn is not None and fn.get("val") and fn.get("val") != base_font.get("name"):
                o["font"] = fn.get("val")
            ce = rp.find(N + "color")
            if ce is not None and ce.get("theme") != "1":
                c = color(ce)
                if c:
                    o["c"] = c
            va = rp.find(N + "vertAlign")
            if va is not None and va.get("val") in ("superscript", "subscript"):
                o["sup" if va.get("val") == "superscript" else "sub"] = True
        if cell:  # 칸 글꼴과 견준다(rPr 은 절대값 · 우리 모형은 이어받기): 칸이 켠 굵게 · 기울임 · 밑줄 · 취소선이 rPr 에 없으면 끔(False) · 칸과 같은 값은 적지 않는다(내보내기 run_props 가 다시 채운다)
            for k, ck in (("b", "b"), ("i", "i"), ("u", "u"), ("s", "strike")):
                if cell.get(ck):
                    if rp is not None and k not in o:
                        o[k] = False
                    elif o.get(k) is True:
                        o.pop(k)
            for k, ck in (("size", "size"), ("font", "font"), ("c", "color")):
                if k in o and cell.get(ck) is not None and str(o[k]).lower() == str(cell[ck]).lower():
                    o.pop(k)
        if o["t"]:
            runs.append(o)
    if not any(len(x) > 1 for x in runs):
        return None
    return runs


def dv_of(dv):
    """<dataValidation> → 탭 validations 항목(export_xlsx.dv_option 의 짝) - 목록은 전과 같은 꼴 {range, list | source}, 그 밖은 type · op(사이면 생략) · v1 · v2(수 또는 수식 글).
    엑셀 기본(빈 칸 무시 · 입력/오류 메시지 보임 · 중지)과 다른 것만 적는다 - blank:false · noDrop · noPrompt · noError · prompt{title, text} · error{title, text, style}"""
    t = dv.get("type") or "none"
    f1, f2 = dv.find(N + "formula1"), dv.find(N + "formula2")
    s1, s2 = (f1.text if f1 is not None else None), (f2.text if f2 is not None else None)

    def num(s):
        try:
            v = float(s)
            return int(v) if v.is_integer() else v
        except (TypeError, ValueError):
            return s
    if t == "list":
        if not s1:
            return None
        items = s1.strip('"').split(",") if s1.startswith('"') else None
        out = {"range": dv.get("sqref"), **({"list": items} if items else {"source": s1})}
    elif t in DV_TYPES:
        out = {"range": dv.get("sqref"), "type": DV_TYPES[t]}
        if t == "custom":
            if not s1:
                return None
            out["v1"] = s1
        elif t != "none":
            op = DV_OPS.get(dv.get("operator") or "between", "between")
            if not s1 or (op in ("between", "notBetween") and not s2):
                return None
            if op != "between":
                out["op"] = op
            out["v1"] = num(s1)
            if op in ("between", "notBetween"):
                out["v2"] = num(s2)
    else:
        return None
    on = lambda k: dv.get(k) in ("1", "true")  # noqa: E731
    if not on("allowBlank"):
        out["blank"] = False
    if on("showDropDown"):  # 이름과 반대로 '칸 안 드롭다운 감춤'
        out["noDrop"] = True
    pr = {k: dv.get(a) for k, a in (("title", "promptTitle"), ("text", "prompt")) if dv.get(a)}
    er = {k: dv.get(a) for k, a in (("title", "errorTitle"), ("text", "error")) if dv.get(a)}
    if dv.get("errorStyle") in ("warning", "information"):
        er["style"] = dv.get("errorStyle")
    if pr:
        out["prompt"] = pr
        if not on("showInputMessage"):
            out["noPrompt"] = True
    if er:
        out["error"] = er
    if not on("showErrorMessage"):
        out["noError"] = True
    if t == "none" and not pr:
        return None
    return out


MARGINS = {"left": ("l", 0.7), "right": ("r", 0.7), "top": ("t", 0.75), "bottom": ("b", 0.75), "header": ("h", 0.3), "footer": ("f", 0.3)}


def print_of(x):
    """시트 페이지 설정 → 탭 print(export_xlsx.print_setup 의 짝) - 방향 · 용지 · 배율 · 한 쪽에 맞춤 · 여백(기본과 다를 때) · 머리글/바닥글 ·
    눈금선/머리글 인쇄 · 가운데 맞춤 · 수동 쪽 나누기. 인쇄 영역 · 제목 행/열은 이름 정의(_xlnm.)라 import_names 가 더한다"""
    pr = {}
    ps, sp = x.find(N + "pageSetup"), x.find(N + "sheetPr")
    if ps is not None:
        if ps.get("orientation") == "landscape":
            pr["landscape"] = True
        if (ps.get("paperSize") or "").isdigit():
            pr["paper"] = int(ps.get("paperSize"))
        if (ps.get("scale") or "").isdigit() and int(ps.get("scale")) != 100:
            pr["scale"] = int(ps.get("scale"))
        fit = sp is not None and sp.find(N + "pageSetUpPr") is not None and sp.find(N + "pageSetUpPr").get("fitToPage") in ("1", "true")
        if fit:  # 한 쪽에 맞춤 - 값이 없으면 엑셀 기본 1 · 0 = 자동
            fw, fh = int(ps.get("fitToWidth") or 1), int(ps.get("fitToHeight") or 1)
            if fw:
                pr["fitWidth"] = fw
            if fh:
                pr["fitHeight"] = fh
    pm = x.find(N + "pageMargins")
    if pm is not None:
        mg = {k: float(pm.get(a)) for a, (k, d) in MARGINS.items() if pm.get(a) and abs(float(pm.get(a)) - d) > 1e-6}
        if mg:
            pr["margins"] = mg
    po = x.find(N + "printOptions")
    if po is not None:
        for a, k in (("gridLines", "gridlines"), ("headings", "headings"), ("horizontalCentered", "centerH"), ("verticalCentered", "centerV")):
            if po.get(a) in ("1", "true"):
                pr[k] = True
    hf = x.find(N + "headerFooter")
    if hf is not None:
        for a, k in (("oddHeader", "header"), ("oddFooter", "footer")):
            e = hf.find(N + a)
            if e is not None and e.text:
                pr[k] = e.text
    bk = {k: [int(b.get("id")) for b in (x.find(N + tag) or []) if (b.get("id") or "").isdigit() and b.get("man") in ("1", "true")] for k, tag in (("rows", "rowBreaks"), ("cols", "colBreaks"))}
    bk = {k: v for k, v in bk.items() if v}
    if bk:
        pr["breaks"] = bk
    return pr


# 시트 보호 속성 - 값 1 = 막음. 앞 넷은 속성이 없으면 허용(엑셀 기본), 나머지는 0 일 때만 허용
PROTECT_OPEN = ("objects", "scenarios", "selectLockedCells", "selectUnlockedCells")
PROTECT_SHUT = ("formatCells", "formatColumns", "formatRows", "insertColumns", "insertRows", "insertHyperlinks", "deleteColumns", "deleteRows", "sort", "autoFilter", "pivotTables")
PROTECT_ALL = ("selectLockedCells", "selectUnlockedCells", "formatCells", "formatColumns", "formatRows", "insertColumns", "insertRows", "insertHyperlinks", "deleteColumns", "deleteRows",
               "sort", "autoFilter", "pivotTables", "objects", "scenarios")  # 엑셀 '시트 보호' 창 · 화면 sheet.js PROT 순서


def protect_of(sp):
    """<sheetProtection sheet="1"> → 탭 protect {allow(허용 목록 - 엑셀 속성 이름), pw?(해시 그대로 - legacy 또는 alg · hash · salt · spin)}"""
    if sp is None or sp.get("sheet") not in ("1", "true"):
        return None
    on = lambda a: sp.get(a) in ("1", "true")  # noqa: E731
    out = {"allow": [a for a in PROTECT_ALL if (a in PROTECT_OPEN and not on(a)) or (a in PROTECT_SHUT and sp.get(a) in ("0", "false"))]}
    pw = {k: sp.get(a) for a, k in (("password", "legacy"), ("algorithmName", "alg"), ("hashValue", "hash"), ("saltValue", "salt"), ("spinCount", "spin")) if sp.get(a)}
    if pw.get("spin", "").isdigit():
        pw["spin"] = int(pw["spin"])
    if pw:
        out["pw"] = pw
    return out


def outline_of(x, sp, max_cols=MAX_COLS):
    """행 · 열 그룹(윤곽) → 탭 outline {rows{"5": 수준}, cols{"B": 수준}, closedRows, closedCols, above, left}(export_xlsx.outline_set 의 짝)"""
    ol = {}
    rows = {r.get("r"): int(r.get("outlineLevel")) for r in x.iter(N + "row") if (r.get("outlineLevel") or "0").isdigit() and int(r.get("outlineLevel") or 0) > 0 and r.get("r")}
    cr = [r.get("r") for r in x.iter(N + "row") if r.get("collapsed") in ("1", "true") and r.get("r")]
    cols, cc = {}, []
    for c in x.iter(N + "col"):
        lv = int(c.get("outlineLevel")) if (c.get("outlineLevel") or "").isdigit() else 0
        for ci in range(int(c.get("min")) - 1, min(int(c.get("max")), max_cols)):
            if lv > 0:
                cols[col_name(ci)] = lv
            if c.get("collapsed") in ("1", "true"):
                cc.append(col_name(ci))
    for k, v in (("rows", rows), ("cols", cols), ("closedRows", cr), ("closedCols", cc)):
        if v:
            ol[k] = v
    op = sp.find(N + "outlinePr") if sp is not None else None
    if op is not None and op.get("summaryBelow") in ("0", "false"):
        ol["above"] = True
    if op is not None and op.get("summaryRight") in ("0", "false"):
        ol["left"] = True
    return ol if (ol.get("rows") or ol.get("cols")) else None


def sheet_warnings(x, name, warnings):
    """시트 하나에서 말없이 사라지던 것 - 스파크라인 · 창 나누기 · 사용자 지정 보기(경고 한 줄씩)"""
    ns = sum(1 for e in x.iter() if isinstance(e.tag, str) and e.tag.endswith("}sparkline"))  # x14:sparkline(extLst 안)
    if ns:
        warnings.append(f"{name}: 스파크라인 {ns}개는 옮기지 않았다")
    for v in x.iter(N + "sheetView"):
        p = v.find(N + "pane")
        if p is not None and (p.get("state") == "split" or (p.get("state") is None and (p.get("xSplit") or p.get("ySplit")))):
            warnings.append(f"{name}: 창 나누기는 옮기지 않았다(틀 고정만 옮긴다)")
            break
    ncv = len(list(x.iter(N + "customSheetView")))
    if ncv:
        warnings.append(f"{name}: 사용자 지정 보기 {ncv}개는 옮기지 않았다")


def book_warnings(z, wb, warnings, charts_read=0):
    """통합 문서 전체에서 말없이 사라지던 것 - 피벗 테이블 · 슬라이서/시간 표시 막대 · 차트 · 데이터 연결/파워 쿼리 · 외부 링크 · 사용자 지정 보기"""
    names = z.namelist()
    cnt = lambda rx: sum(1 for n in names if re.match(rx, n))  # noqa: E731
    pv = cnt(r"xl/pivotTables/pivotTable\d+\.xml$")
    if pv:
        warnings.append(f"피벗 테이블 {pv}개는 옮기지 않았다 - 엑셀이 저장한 값은 칸에 그대로 남는다(GROUPBY · PIVOTBY 수식으로 다시 만들 수 있다)")
    sl, tl = cnt(r"xl/slicers/slicer\d+\.xml$"), cnt(r"xl/timelines/timeline\d+\.xml$")
    if sl or tl:
        warnings.append(" · ".join(x for x in (f"슬라이서 {sl}개" if sl else "", f"시간 표시 막대 {tl}개" if tl else "") if x) + "는 옮기지 않았다 - 걸러 둔 결과는 남지 않는다")
    ch = cnt(r"xl/charts/chart\d+\.xml$") - charts_read  # 시트 차트로 읽은 것(sheet_chart.read_charts)은 빼고 - 못 읽는 종류(분산형 · 방사형 · 주식형 …) · 차트 시트
    if ch > 0:
        warnings.append(f"차트 {ch}개는 차트로 옮기지 않는다(분산형 · 거품형 · 방사형 · 주식형 · 폭포 · 히스토그램 · 차트 시트 등) - Excel 이 있는 PC 에서 가져오면 그림으로, 없으면 빠진다")
    con, qt = "xl/connections.xml" in names, cnt(r"xl/queryTables/queryTable\d+\.xml$")
    pq = any(n.startswith("customXml/item") and b"DataMashup" in z.read(n)[:4000] for n in names if n.startswith("customXml/item") and n.endswith(".xml"))
    if con or qt or pq:
        warnings.append("데이터 연결 · 파워 쿼리" + (" (쿼리 표 %d개)" % qt if qt else "") + "는 옮기지 않았다 - 마지막으로 가져온 값만 칸에 남고 새로 고칠 수 없다")
    el = cnt(r"xl/externalLinks/externalLink\d+\.xml$")
    if el:
        warnings.append(f"외부 통합 문서 링크 {el}개는 옮기지 않았다 - 그 값을 쓰는 수식은 엑셀이 마지막에 계산한 값을 그대로 둔다")
    ncv = len(list(wb.iter(N + "customWorkbookView")))
    if ncv:
        warnings.append(f"통합 문서 사용자 지정 보기 {ncv}개는 옮기지 않았다")


def far_text(name, n, whole=True):
    """옮기지 않은 칸(한도 밖)을 가리키는 수식 경고 한 줄 - whole 이 거짓이면 수식을 다 세지 못했다(REF_SCAN_CAP)."""
    return f"{name}: 옮기지 않은 칸을 참조하는 수식 {n:,}개{'' if whole else ' 이상'} - 다시 계산하면 값이 달라질 수 있다"


def read_links(z, x, part, cells, tc, max_rows=MAX_ROWS, max_cols=MAX_COLS, cap=LINK_CELLS_CAP):
    """시트 <hyperlinks> → 셀 키 link("https://…" · "mailto:…" · 문서 안 위치 "#탭!A1" · 다른 파일 경로) · linkTip(풍선말).
    주소(r:id → 시트 rels 의 Target) + 위치(location)면 "주소#위치". 범위(ref="A1:B2")에 건 링크는 칸마다(cap 칸까지 - 기본 5000 · 전체 가져오기 FULL_LINK_CAP).
    링크 칸의 기본 모양(엑셀 '하이퍼링크' 스타일 - 테마 링크 색 · #0563C1 · #0000FF 에 밑줄 한 줄)은 떼어 둔다 - 화면 · 내보내기가 link 만 보고 그 모양을 다시 입힌다"""
    rels = {r.get("Id"): r.get("Target") or "" for r in _rels_of(z, part) if r.get("Type", "").endswith("/hyperlink")}
    plain = {"#0563C1", "#0000FF"} | ({"#" + tc["hlink"].upper()} if tc.get("hlink") else set())
    n = 0
    for hl in x.iter(N + "hyperlink"):
        tgt, loc = rels.get(hl.get(R + "id"), ""), hl.get("location") or ""
        link = (tgt + ("#" + loc if loc else "")) if tgt else ("#" + loc if loc else "")
        a, _, b = str(hl.get("ref") or "").partition(":")
        (r1, c1), (r2, c2) = split_ref(a), split_ref(b or a)
        if not link or r1 is None or r2 is None:
            continue
        for rr in range(r1, min(r2, max_rows - 1) + 1):
            for cc in range(c1, min(c2, max_cols - 1) + 1):
                n += 1
                if n > cap:
                    return
                ref = f"{col_name(cc)}{rr + 1}"
                c0 = cells.get(ref)
                o = {**(c0 if isinstance(c0, dict) else {} if c0 is None else {"v": c0}), "link": link}
                if hl.get("tooltip"):
                    o["linkTip"] = hl.get("tooltip")
                if o.get("u") is True and str(o.get("color", "")).upper() in plain:
                    o.pop("u")
                    o.pop("color")
                cells[ref] = o


def _offset_px(tab, r, c):
    """탭 칸 (r, c) 의 왼쪽 위 px - 열 너비·행 높이(숨김은 0)."""
    from sheet_calc import col_name as cn
    cols, rows = tab.get("cols") or {}, {**(tab.get("_rowsAll") or {}), **(tab.get("rows") or {})}
    hc, hr = set(tab.get("hiddenCols") or []), set(tab.get("hiddenRows") or [])
    x = sum(0 if cn(k) in hc else cols.get(cn(k), tab["_defW"]) for k in range(c))
    y = sum(0 if str(k + 1) in hr else rows.get(str(k + 1), tab["_defH"]) for k in range(r))
    return x, y


def import_drawings(src, z, tabs, asset_root, i, warnings):
    """그림·도형 → assets/sheets/<id>/d<탭>-<n>.png + 탭 drawings[{type:image, src, at, dx, dy, w, h}]."""
    import tmpfiles
    # 그림·도형·차트가 하나도 없는 통합 문서면 Excel 을 띄우지 않는다 - 띄우는 데만 수 초~십수 초(다른 Excel·백신이 끼면 더)이고 그동안 서버의 쓰기 락을 쥔다
    if not any(re.match(r"xl/drawings/drawing\d+\.xml$", n) for n in z.namelist()):
        return
    dest_rel = f"assets/sheets/{i}"
    dest = asset_root / dest_rel
    if needs_excel(z, tabs):  # 도형 · 선 · 묶음 · 못 읽은 차트(SmartArt 등)가 있을 때만 - 그림 · XML 로 읽은 차트만이면 Excel 없이(그림은 파일 안 그림 그대로)
        with tmpfiles.temp_dir("shapes") as tmp:  # Excel 이 그린 도형 PNG - 자산 폴더로 옮긴 뒤 지운다
            if _import_shapes(src, tmp, tabs, dest, dest_rel, warnings):
                return
    _import_pictures(z, tabs, dest, dest_rel, warnings)


def _tab_drawing(z, tab):
    """탭의 그리기 파트 이름 | None."""
    part = tab.get("_part")
    drw = next((("xl/" + r.get("Target").replace("../", "")) for r in _rels_of(z, part) if r.get("Type", "").endswith("/drawing")), None) if part else None
    return drw if drw and drw in z.namelist() else None


def chart_done(tab, name, cell, used):
    """Excel 목록(xlsx_shapes.ps1 의 name · cell)이나 그리기 XML 의 차트(cNvPr name · 앵커 칸)가 XML 로 이미 읽은 차트(read_charts)인가.
    이름이 있고 읽은 차트 중 하나뿐이면 이름으로, 이름이 없거나 겹치면 앵커 칸으로 맞춘다 - used(읽은 차트 번호 집합)는 한 차트를 두 번 맞추지 않게."""
    names, ats = tab.get("_chartNames") or [], tab.get("_chartAt") or []
    if name and names.count(name) == 1:
        k = names.index(name)
        if k not in used:
            used.add(k)
            return True
        return False
    for k, (nm, at) in enumerate(zip(names, ats)):
        if k not in used and at == cell and (not name or nm == name or not nm):
            used.add(k)
            return True
    return False


def drawings_left(z, tabs):
    """그리기의 개체 가운데 XML 로 읽은 차트가 아닌 것의 수(그림 · 도형 · 묶음 · 못 읽은 차트 …)."""
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    n = 0
    for tab in tabs:
        drw = _tab_drawing(z, tab)
        if not drw:
            continue
        used = set()
        for anc in ET.fromstring(z.read(drw)):
            gf, fr = anc.find(XD + "graphicFrame"), anc.find(XD + "from")
            if gf is not None:
                nm = gf.find(f"{XD}nvGraphicFramePr/{XD}cNvPr")
                cell = f"{col_name(int(fr.find(XD + 'col').text))}{int(fr.find(XD + 'row').text) + 1}" if fr is not None else "A1"
                if chart_done(tab, nm.get("name") if nm is not None else "", cell, used):
                    continue
            if any(ch.tag.split("}")[-1] not in ("from", "to", "pos", "ext", "clientData") for ch in anc):
                n += 1
    return n


def needs_excel(z, tabs):
    """그리기에 Excel(COM)로 그림을 떠내야 하는 개체가 있나 - 도형 xdr:sp · 연결선 xdr:cxnSp · 묶음 xdr:grpSp · 대체 내용 mc:AlternateContent · 잉크 contentPart ·
    XML 로 못 읽은 graphicFrame(차트 · SmartArt 등). 그림 xdr:pic 과 XML 로 읽은 차트는 Excel 없이 옮긴다(_import_pictures · sheet_chart.read_charts)."""
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    for tab in tabs:
        drw = _tab_drawing(z, tab)
        if not drw:
            continue
        used = set()
        for anc in ET.fromstring(z.read(drw)):
            for ch in anc:
                tag = ch.tag.split("}")[-1]
                if tag in ("from", "to", "pos", "ext", "clientData", "pic"):
                    continue
                if tag == "graphicFrame":
                    nm = ch.find(f"{XD}nvGraphicFramePr/{XD}cNvPr")
                    fr = anc.find(XD + "from")
                    cell = f"{col_name(int(fr.find(XD + 'col').text))}{int(fr.find(XD + 'row').text) + 1}" if fr is not None else "A1"
                    if chart_done(tab, nm.get("name") if nm is not None else "", cell, used):
                        continue
                return True
    return False


def _import_shapes(src, tmp, tabs, dest, dest_rel, warnings):
    """Excel(COM)로 그림·도형을 PNG 로 - 옮겼으면 True(Excel 이 없거나 실패면 False - 파일 안 그림으로)."""
    import shutil
    try:
        import sheet_theme
        shapes = sheet_theme.export_shapes(Path(src), tmp, text=True)
    except Exception:  # noqa: BLE001 - Excel 없음·실패면 파일 안 그림으로
        shapes = []
    lines, used = 0, {}  # used = 탭마다 이미 맞춘 차트 번호(chart_done)
    if shapes:
        for s in shapes:
            ti = int(s.get("sheet") or 0) - 1
            if not (0 <= ti < len(tabs)):
                continue
            if not s.get("png"):
                lines += int(s.get("type") == 9)
                continue
            tab = tabs[ti]
            if s.get("type") == 3 and chart_done(tab, s.get("name") or "", str(s.get("cell") or ""), used.setdefault(ti, set())):
                continue  # 3 = 차트 - XML 에서 차트 개체로 읽었다(sheet_chart.read_charts) · 그림으로 또 넣지 않는다(이름 · 없거나 겹치면 앵커 칸으로 맞춤)
            m = re.fullmatch(r"\$?([A-Z]{1,3})\$?(\d+)", str(s.get("cell") or "A1"))
            r0, c0 = (int(m.group(2)) - 1, col_index(m.group(1))) if m else (0, 0)
            x0, y0 = _offset_px(tab, r0, c0)
            n = len(tab.get("drawings") or []) + 1
            dest.mkdir(parents=True, exist_ok=True)
            name = f"d{ti + 1:02d}-{n:02d}.png"
            shutil.copy2(s["png"], dest / name)
            tab.setdefault("drawings", []).append({"type": "image", "src": f"{dest_rel}/{name}", "at": f"{col_name(c0)}{r0 + 1}",
                                                   "dx": max(0, round((float(s["left"]) - float(s.get("cellLeft", x0 * 0.75))) / 0.75)),
                                                   "dy": max(0, round((float(s["top"]) - float(s.get("cellTop", y0 * 0.75))) / 0.75)),
                                                   "w": round(float(s["width"]) / 0.75), "h": round(float(s["height"]) / 0.75)})
        if lines:
            warnings.append(f"선 {lines}개는 옮기지 않았다(그림·글 상자·도형 묶음은 그림으로 옮김)")
        return True
    return False


def _pic_props(pic, d, A, scheme=None, lost=None):
    """그림(xdr:pic)의 투명도 · 자르기 · 그림 효과 · 회전 · 뒤집기(xfrm rot · flipH · flipV - 0.26.59) · 테두리(0.26.66) → 그림 칸 d 에 더한다(페이지 DOCX 가져오기와 같은 shape_style 역계산 · 우리가 만든 수준과 멀면 읽지 않는다).
    opacity = a:blip 안 a:alphaModFix · crop = blipFill 의 a:srcRect · effect = prstGeom ellipse(원) · roundRect adj(둥근 모서리 - 크기 = 그림 w · h px) ·
    a:effectLst 의 a:softEdge(부드러운 가장자리) · 수준 2(기본)는 키를 적지 않는다. 셋 다 없으면 d 는 그대로(전과 같은 결과).
    border = xdr:spPr 의 a:ln(shape_style.border_from_ln - export_xlsx 의 line_xml 역 · 페이지 DOCX 그림과 같은 함수) · scheme = 테마 색 표(_theme_rgb - 테마 색 선을 푼다) ·
    못 옮긴 테두리(색 변형 있는 테마 색 · 그라데이션 선)는 lost(목록)에 "color" 를 더한다(호출자가 세어 경고)"""
    import shape_style
    amt = pic.find(f".//{A}blip/{A}alphaModFix")
    op = shape_style.opacity_from_alpha_mod(amt.get("amt", "100000") if amt is not None else None)
    if op is not None:
        d["opacity"] = op
    crop = shape_style.crop_from_src_rect(pic.find(f".//{A}srcRect"))
    if crop:
        d["crop"] = crop
    d.update(shape_style.fx_of_pic(pic, d["w"], d["h"]))  # 효과(모양 · 부드러운 가장자리 · 빛 - 0.26.63) · 톤(a:blip 의 a:grayscl · a:lum · a:duotone)
    fr = shape_style.frame_from(pic.find("{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}spPr")) if "effect" not in d else None
    if fr:  # 액자(0.26.73 - 내보내기가 액자에 쓰는 흰 실선 + 액자 기본 그림자와 정확히 같으면 테두리 대신 effect frame · shape_style.frame_from)
        d.update(fr)
    bd = None if fr else shape_style.border_from_ln(pic.find("{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}spPr/" + A + "ln"), scheme, lost)
    if bd:  # 테두리(0.26.66 - {c, w pt, dash} · 없거나 noFill · 굵기 0 이면 키 없음)
        d["border"] = bd
    rot = _xfrm_rot(pic, A)
    if rot:  # 회전(0.26.59 - 시트 그림 회전 · 도 · 0.1 단위) - 0 이면 적지 않는다
        d["rot"] = rot
    xf = pic.find("{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}spPr/" + A + "xfrm")
    for k in ("flipH", "flipV"):  # 좌우 · 상하 뒤집기(0.26.59 - 슬라이드와 같은 필드 · "1" · "true" 만 켬)
        if xf is not None and xf.get(k) in ("1", "true"):
            d[k] = True


def _xfrm_rot(pic, A):
    """그림 · 도형의 spPr a:xfrm rot(60000분의 1도) → 도(0~360 미만 · 0.1 단위) · 없거나 0 이면 0"""
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    xf = pic.find(f"{XD}spPr/{A}xfrm")
    try:
        r = round((int(xf.get("rot", "0")) / 60000) % 360, 1) if xf is not None else 0
    except ValueError:
        return 0
    return 0 if r >= 360 else (int(r) if r == int(r) else r)


def _rot_swapped(rot):
    """회전이 45°~134° · 225°~314° 인가 - 엑셀이 앵커를 "돌린 뒤 상자"(가로 · 세로가 바뀐 것)로 쓰는 범위(export_xlsx._shape_anchor 와 같은 판정)"""
    a = float(rot or 0) % 360
    return 45 <= a < 135 or 225 <= a < 315


def _px_cell(tab, x, y):
    """탭 왼쪽 위에서 (x, y) px → (행, 열, 칸 안 dx, dy) - _offset_px 의 거꾸로(숨긴 열 · 행 = 0 폭은 건너뛴다 · 음수는 A1 의 0)"""
    from sheet_calc import col_name as cn
    cols, rows = tab.get("cols") or {}, {**(tab.get("_rowsAll") or {}), **(tab.get("rows") or {})}
    hc, hr = set(tab.get("hiddenCols") or []), set(tab.get("hiddenRows") or [])
    x, y = max(0, int(round(x))), max(0, int(round(y)))
    c = acc = 0
    while c < 16383:
        cw = 0 if cn(c) in hc else cols.get(cn(c), tab["_defW"])
        if acc + cw > x:
            break
        acc, c = acc + cw, c + 1
    dx, r, acc = x - acc, 0, 0
    while r < 1048575:
        rh = 0 if str(r + 1) in hr else rows.get(str(r + 1), tab["_defH"])
        if acc + rh > y:
            break
        acc, r = acc + rh, r + 1
    return r, c, dx, y - acc


def _pic_unrot(tab, pic, A, r0, c0, dx, dy, w, h):
    """돌린 그림(45°~134° · 225°~314°)의 앵커는 돌린 뒤 상자(가로 · 세로가 바뀜 · 가운데 같음 - export_xlsx._shape_anchor) → 돌리기 전 상자(행, 열, dx, dy, w, h).
    크기 = spPr xfrm ext(돌리기 전 크기 · 없으면 앵커의 가로 · 세로를 바꾼 것) · 자리 = 앵커 상자 가운데에서 반씩. 그 밖의 각도는 받은 그대로"""
    if not _rot_swapped(_xfrm_rot(pic, A)):
        return r0, c0, dx, dy, w, h
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    xe = pic.find(f"{XD}spPr/{A}xfrm/{A}ext")
    try:
        nw, nh = (int(xe.get("cx")) // 9525, int(xe.get("cy")) // 9525) if xe is not None and xe.get("cx") else (h, w)
    except ValueError:
        nw, nh = h, w
    x0, y0 = _offset_px(tab, r0, c0)
    r, c, ndx, ndy = _px_cell(tab, x0 + dx + (w - nw) / 2, y0 + dy + (h - nh) / 2)
    return r, c, ndx, ndy, max(nw, 1), max(nh, 1)


def _pic_link(pic, d, hrels):
    """그림(xdr:pic)의 nvPicPr/cNvPr 안 a:hlinkClick → 그림 칸 d 의 link(0.26.61 - 슬라이드 요소 · 페이지 개체와 같은 표기). hrels = drawing 관계 {Id: (Target, External 여부)}(hyperlink 만).
    주소는 http(s) · mailto 만 · "#탭!A1" 같은 문서 안 위치는 그대로(shape_style.link_from_rel - 파일 경로 · javascript: 등은 버린다) · 없으면 d 는 그대로.
    도형(xdr:sp 의 nvSpPr - 0.26.68 _sp_drawing)도 같은 함수 - cNvPr 를 담은 nv…Pr 자식 하나만 본다(그림은 nvPicPr 뿐이라 전과 같은 결과)"""
    import shape_style
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    hl = pic.find(f"*/{XD}cNvPr/{A}hlinkClick")
    if hl is None:
        return
    tgt = hrels.get(hl.get(R + "id"), (None, False))
    lk = shape_style.link_from_rel(tgt[0], tgt[1])
    if lk:
        d["link"] = lk


def _anchor_box(tab, anc, node, A):
    """앵커(twoCellAnchor · oneCellAnchor · absoluteAnchor) + 개체(xdr:pic · xdr:sp · xdr:cxnSp · xdr:grpSp) → (행, 열, dx, dy, w, h) px | None(자리 · 크기를 모른다).
    자리 = from 칸 + 오프셋(EMU ÷ 9525 내림) · 크기 = oneCellAnchor 의 ext(없으면 개체 spPr · 묶음 grpSpPr 의 a:xfrm a:ext) 또는 to 칸 + 오프셋 - from.
    absoluteAnchor(0.26.69) = pos(EMU ÷ 9525 내림) px 를 _px_cell 로 칸 + dx · dy(숨긴 열 · 행 = 0 폭 · _offset_px 의 거꾸로) · 크기 = ext.
    그림(_import_pictures)과 도형(_sp_drawing - 0.26.68) · 묶음(0.26.69)이 같이 쓴다(그림 계산은 전과 같다 - 돌린 상자 되돌리기 _pic_unrot 은 부르는 쪽)"""
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    fr = anc.find(XD + "from")
    if fr is None:
        pos, ext = anc.find(XD + "pos"), anc.find(XD + "ext")
        if pos is None or ext is None or not ext.get("cx"):
            return None
        r0, c0, dx, dy = _px_cell(tab, int(pos.get("x") or 0) // 9525, int(pos.get("y") or 0) // 9525)
        return r0, c0, dx, dy, int(ext.get("cx")) // 9525, int(ext.get("cy") or 0) // 9525
    c0, r0 = int(fr.find(XD + "col").text), int(fr.find(XD + "row").text)
    dx, dy = int(fr.find(XD + "colOff").text) // 9525, int(fr.find(XD + "rowOff").text) // 9525
    ext = anc.find(XD + "ext")  # oneCellAnchor 의 ext · 없으면 그림 · 도형 변형 크기 · 묶음 변형 크기(0.26.69 - 그림 · 도형에는 grpSpPr 가 없어 전과 같다)
    if ext is None:
        ext = node.find(f"{XD}spPr/{A}xfrm/{A}ext")
    if ext is None:
        ext = node.find(f"{XD}grpSpPr/{A}xfrm/{A}ext")
    to = anc.find(XD + "to")
    if to is None and ext is not None and ext.get("cx"):
        w, h = int(ext.get("cx")) // 9525, int(ext.get("cy")) // 9525
    elif to is not None:
        x1, y1 = _offset_px(tab, int(to.find(XD + "row").text), int(to.find(XD + "col").text))
        x0, y0 = _offset_px(tab, r0, c0)
        w = x1 + int(to.find(XD + "colOff").text) // 9525 - x0 - dx
        h = y1 + int(to.find(XD + "rowOff").text) // 9525 - y0 - dy
    else:
        return None
    return r0, c0, dx, dy, w, h


# ---- 도형 · 연결선(xdr:sp · xdr:cxnSp) → 시트 벡터 도형(0.26.68 - Excel 이 없을 때 · export_xlsx._shape_sp · _line_sp 의 역) ----
SP_PRST = {"rect": "rect", "roundRect": "round", "ellipse": "ellipse", "line": "line", "straightConnector1": "line"}  # prstGeom → 시트 도형 모양(sheet_doc.SHAPES)
SP_BENT = re.compile(r"(?:bent|curved)Connector[2-5]")  # 꺾인 · 굽은 연결선 - 양 끝을 잇는 직선으로 근사
_CLR_MODS = ("alpha", "lumMod", "lumOff", "satMod", "satOff", "tint", "shade")  # 색 변형 가운데 import_pptx._color 가 계산하는 것(그 밖 = 근사)
_SP_FX = ("blur", "fillOverlay", "glow", "innerShdw", "prstShdw", "reflection", "softEdge")  # a:effectLst 의 그림자 밖 효과(glow · softEdge 는 우리 수준이면 옮긴다)


def _sp_ctx(th):
    """테마 XML 글 → 도형 색 · 스타일 표 {"scheme": 테마 색(theme_colors) · "fills": fillStyleLst 자식 태그 이름(fillRef idx 1~) · "lnw": lnStyleLst 굵기 EMU(lnRef idx 1~) · "theme": None}.
    theme(import_pptx._Theme - 색 변형을 계산하는 _color 가 받는 꼴)은 처음 쓸 때 만든다(_sp_color). 테마가 없으면 Office 기본"""
    import shape_style
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    ctx = {"scheme": shape_style.theme_colors(th) if th else {}, "fills": [], "lnw": [6350, 12700, 19050], "theme": None}
    try:
        root = ET.fromstring(th) if th else None
    except ET.ParseError:
        root = None
    if root is not None:
        fl, ll = root.find(f".//{A}fillStyleLst"), root.find(f".//{A}lnStyleLst")
        ctx["fills"] = [ch.tag.split("}")[-1] for ch in fl] if fl is not None else []
        try:
            ctx["lnw"] = [int(ln.get("w") or 9525) for ln in ll.findall(A + "ln")] if ll is not None else ctx["lnw"]
        except ValueError:
            pass
    return ctx


def _sp_color(holder, ctx, near):
    """색을 담은 요소(a:solidFill · a:gs · a:fillRef · a:lnRef · a:outerShdw …)의 첫 색 → "#RRGGBB" | "#RRGGBBAA" | None.
    srgbClr · schemeClr(문서 테마 표) · sysClr · prstClr · scrgbClr + 색 변형(lumMod · lumOff · satMod · satOff · tint · shade) · alpha 는 슬라이드 가져오기와 같은 계산(import_pptx._color · _hsl_mod 그대로).
    그 밖의 변형(hueMod · comp · gray …)은 무시하고 near 에 "color" · 못 푼 색(phClr · hslClr 등)은 None + near"""
    if holder is None:
        return None
    import import_pptx  # 순수 함수만(python-pptx 없이 · common 은 sheet_theme 이 이미 읽었다)
    if ctx.get("theme") is None:
        t = import_pptx._Theme()
        t.colors.update({k: v.upper() for k, v in ctx["scheme"].items()})
        ctx["theme"] = t
    c = next((x for x in holder if x.tag.split("}")[-1] in ("srgbClr", "schemeClr", "sysClr", "prstClr", "scrgbClr", "hslClr")), None)
    got = import_pptx._color(holder, ctx["theme"]) if c is not None else None
    if c is None or not got or any(m.tag.split("}")[-1] not in _CLR_MODS for m in c):
        near.append("color")
    return got


def _sp_grad(gf, ctx, near):
    """a:gradFill → {gradient: {angle, stops}}(grad_fill_xml 의 역 - 정지점이 고르게 놓였으면 색 목록 · 아니면 [[위치, 색], …]) ·
    방사형(a:path) · 정지점 2~8개 밖 · 못 푼 색은 첫 색 단색 + near"""
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    stops = []
    for g in gf.findall(f"{A}gsLst/{A}gs"):
        try:
            pos = int(g.get("pos") or 0)
        except ValueError:
            pos = 0
        stops.append((pos, _sp_color(g, ctx, near)))
    stops.sort(key=lambda s: s[0])
    first = next((c for _, c in stops if c), None)
    lin = gf.find(A + "lin")
    if lin is None or not 2 <= len(stops) <= 8 or any(c is None for _, c in stops):
        near.append("gradient")
        return first
    try:
        ang = round(int(lin.get("ang") or 0) / 60000 % 360, 1)
    except ValueError:
        ang = 0
    n = len(stops)
    even = all(abs(p - round(i / (n - 1) * 100000)) <= 1 for i, (p, _) in enumerate(stops))
    out = [c for _, c in stops] if even else [[round(p / 100000, 4), c] for p, c in stops]
    return {"gradient": {"angle": int(ang) if ang == int(ang) else ang, "stops": out}}


def _sp_fill(sp, fill_ref, ctx, near):
    """도형 spPr 의 채움 → fill 값 | None(채움 없음 = 키를 적지 않는다 - 시트 도형의 채움 없음 · sheet.js shapeHtml).
    a:noFill = 없음 · a:solidFill = 색 · a:gradFill = 그라데이션(_sp_grad) · 무늬 · 그림 · 묶음 채움 = 없음 + near ·
    채움 요소가 없으면 xdr:style 의 a:fillRef(idx 0 = 없음 · 테마 fillStyleLst 의 그 자리가 단색이면 그 색 · 그라데이션 등이면 ref 색 단색 + near)"""
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    for ch in sp:
        tag = ch.tag.split("}")[-1]
        if tag == "noFill":
            return None
        if tag == "solidFill":
            return _sp_color(ch, ctx, near)
        if tag == "gradFill":
            return _sp_grad(ch, ctx, near)
        if tag in ("pattFill", "blipFill", "grpFill"):
            near.append("fill")
            return None
    if fill_ref is None:
        return None
    try:
        idx = int(fill_ref.get("idx") or 0)
    except ValueError:
        idx = 0
    if idx <= 0:
        return None
    fills = ctx.get("fills") or []
    kind = fills[idx - 1] if idx <= len(fills) else ("solidFill" if idx == 1 else "")  # 테마가 없으면 Office 기본(1 = 단색)
    if kind == "noFill":
        return None
    if kind != "solidFill":  # 테마 그라데이션 · 무늬 · 배경 채움(1001~) - ref 색 단색으로
        near.append("fill")
    return _sp_color(fill_ref, ctx, near)


def _sp_line(ln, ln_ref, ctx, near):
    """a:ln(+ xdr:style 의 a:lnRef) → 도형 선 {c, w pt, dash?} | None(선 없음). shape_style.border_from_ln(그림 테두리)과 같은 규칙
    (굵기 = w EMU ÷ 12700 소수 둘째 · 20pt 까지 · 색 + 투명도 끝 두 자리 · a:prstDash → DASH_FROM) - 다른 것: 색 변형(lumMod 등)이 붙은 색도 계산하고(_sp_color) ·
    a:ln 에 채움이 없으면 lnRef 색(idx 0 = 선 없음) · 굵기가 없으면 테마 lnStyleLst 의 그 굵기 · 그라데이션 · 무늬 선은 첫 색 + near · 사용자 점선(custDash)은 dash + near"""
    import shape_style
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    if ln is not None and ln.find(A + "noFill") is not None:
        return None
    try:
        idx = int(ln_ref.get("idx") or 0) if ln_ref is not None else 0
    except ValueError:
        idx = 0
    solid = ln.find(A + "solidFill") if ln is not None else None
    grad = ln.find(A + "gradFill") if ln is not None else None
    patt = ln.find(A + "pattFill") if ln is not None else None
    if solid is not None:
        c = _sp_color(solid, ctx, near)
    elif grad is not None:
        near.append("line")
        c = next((x for x in (_sp_color(g, ctx, near) for g in grad.findall(f"{A}gsLst/{A}gs")) if x), None)
    elif patt is not None:
        near.append("line")
        c = _sp_color(patt.find(A + "fgClr"), ctx, near)
    elif idx > 0:
        c = _sp_color(ln_ref, ctx, near)
    else:
        return None
    if not c or c.upper().endswith("00") and len(c) == 9:  # 못 푼 색 · 완전 투명 = 선 없음
        return None
    lnw = ctx.get("lnw") or []
    try:
        emu = int(ln.get("w")) if ln is not None and ln.get("w") else (lnw[idx - 1] if 0 < idx <= len(lnw) else 12700)
    except ValueError:
        emu = 12700
    w = min(20, round(emu / 12700, 2))
    if w <= 0:
        return None
    b = {"c": c, "w": int(w) if w == int(w) else w}
    pd = ln.find(A + "prstDash") if ln is not None else None
    dash = shape_style.DASH_FROM.get(pd.get("val")) if pd is not None else None
    if ln is not None and ln.find(A + "custDash") is not None:
        near.append("dash")
        dash = "dash"
    if dash:
        b["dash"] = dash
    return b


def _sp_shadow(sp, ctx, near):
    """spPr 의 a:effectLst/a:outerShdw → 그림자 true | {blur, dx, dy, color, alpha} | None(shape_style.shadow_xml 의 역).
    true = 우리가 쓰는 고정 글(SHADOW_TRUE_XML - blurRad 57150 · dist 34343 · dir 3378000 · 검정 30%) · 그 밖 = blur = blurRad px · dx · dy = dist × cos · sin(dir) px(소수 첫째) · alpha = a:alpha"""
    import math
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    o = sp.find(f"{A}effectLst/{A}outerShdw")
    if o is None:
        return None
    try:
        blur, dist, ang = (int(o.get(k) or 0) for k in ("blurRad", "dist", "dir"))
    except ValueError:
        near.append("shadow")
        return True
    c = _sp_color(o, ctx, near) or "#000000"
    clr = next(iter(o), None)
    am = clr.find(A + "alpha") if clr is not None else None
    try:
        alpha = int(am.get("val")) / 100000 if am is not None else 1.0
    except (TypeError, ValueError):
        alpha = 1.0
    if (blur, dist, ang) == (57150, 34343, 3378000) and c[:7] == "#000000" and am is not None and am.get("val") == "30000":
        return True

    def r1(v, lo, hi):
        v = round(max(lo, min(hi, v)), 1)
        return int(v) if v == int(v) else v
    px, rad = dist / 9525, math.radians(ang / 60000)
    return {"blur": r1(blur / 9525, 0, 100), "dx": r1(px * math.cos(rad), -100, 100), "dy": r1(px * math.sin(rad), -100, 100),
            "color": c[:7], "alpha": round(max(0.0, min(1.0, alpha)), 3)}


def _sp_text(node):
    """xdr:txBody 의 문단 → 글(문단 = 줄바꿈 · a:br = 줄바꿈 · run · 필드 글을 잇는다 - 시트 도형 글은 pre-wrap · 글자 서식 · 정렬은 버린다) · 비면 빈 글"""
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    tb = node.find(XD + "txBody")
    if tb is None:
        return ""
    paras = []
    for p in tb.findall(A + "p"):
        s = ""
        for ch in p:
            tag = ch.tag.split("}")[-1]
            if tag in ("r", "fld"):
                t = ch.find(A + "t")
                s += (t.text or "") if t is not None else ""
            elif tag == "br":
                s += "\n"
        paras.append(s)
    out = "\n".join(paras)
    return out if out.strip() else ""


def _sp_drawing(tab, anc, node, ctx, hrels, near):
    """도형(xdr:sp) · 연결선(xdr:cxnSp) 하나 → 시트 벡터 도형 필드 dict(type · id 는 부르는 쪽) | None(옮기지 못함 - 부르는 쪽이 건너뜀으로 센다).
    모양 = prstGeom rect · roundRect(adj 없음 · 16667 = round · 그 밖 = rect + radius px · 0 = rect - export_xlsx._shape_sp 의 역) · ellipse ·
    line · straightConnector1 = 선(머리가 있으면 화살표) · bent/curvedConnector = 직선 근사(near). 그 밖의 프리셋 · custGeom · 선의 회전 = None.
    닫힌 도형: 자리 · 크기(_anchor_box + 돌린 상자 _pic_unrot) · rot · flipH · flipV · fill(_sp_fill) · line(_sp_line · 없으면 null) · shadow · glow · softEdge(fx_of_shape) · link · text.
    선: line(없으면 None) · flip(xfrm flipV · flipH 는 flip + 양끝 맞바꿈 · 둘 다 = 맞바꿈만) · 화살표 head · arrowStart · arrowEnd(import_docx._shape 와 같은 규칙).
    near(목록) = 비슷하게 옮긴 까닭(모양 · 색 · 채움 · 효과 …) - 하나라도 있으면 부르는 쪽이 근사 수에 센다.
    앵커에서 상자를 얻는 부분만 여기 · 모양 · 속성은 _sp_shape(묶음 안 도형 - 0.26.69 - 도 같이 쓴다)"""
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    return _sp_shape(node, lambda: _anchor_box(tab, anc, node, A), ctx, hrels, near, tab)


def _sp_shape(node, get_box, ctx, hrels, near, tab=None):
    """도형 · 연결선 노드 + 상자 → 시트 벡터 도형 필드 dict | None(_sp_drawing 의 몸 - 0.26.69 에서 나눔 · 규칙은 _sp_drawing 설명 그대로).
    get_box() = (행, 열, dx, dy, w, h) px | None - 모양을 확인한 뒤에 부른다(전과 같은 차례) ·
    tab 을 주면 앵커 상자(돌린 닫힌 도형은 돌린 뒤 상자 - _pic_unrot 으로 되돌림) · None 이면 이미 돌리기 전 상자(묶음 자식의 a:xfrm - _GrpXf)"""
    import shape_style
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    sp = node.find(XD + "spPr")
    if sp is None or sp.find(A + "custGeom") is not None:
        return None
    geom = sp.find(A + "prstGeom")
    prst = (geom.get("prst") if geom is not None else "") or ""
    shape = SP_PRST.get(prst)
    if not shape and SP_BENT.fullmatch(prst):
        shape = "line"
        near.append("geom")
    if not shape:
        return None
    box = get_box()
    if box is None:
        return None
    xf = sp.find(A + "xfrm")
    flip_h, flip_v = (xf is not None and xf.get(k) in ("1", "true") for k in ("flipH", "flipV"))
    style = node.find(XD + "style")
    ref = (lambda k: style.find(A + k)) if style is not None else (lambda k: None)
    cnv = node.find(f"*/{XD}cNvPr")
    ln_el = sp.find(A + "ln")
    if shape == "line":
        if _xfrm_rot(node, A):  # 선의 회전은 시트 형식에 없다(기울기는 flip) - 건너뛴다
            return None
        r0, c0, dx, dy, w, h = box
        w, h = max(0, w), max(0, h)
        if not w and not h:
            return None
        line = _sp_line(ln_el, ref("lnRef"), ctx, near)
        if not line:  # 선 없음 · 못 푼 색 - 그릴 것이 없다(시트 선은 line 을 없앨 수 없다)
            return None
        d = {"shape": "line", "at": f"{col_name(c0)}{r0 + 1}", "dx": dx, "dy": dy, "w": w, "h": h, "line": line}
        if flip_h != flip_v:  # flipV = 왼아래 → 오른위(export_xlsx._line_sp) · flipH 만 = 같은 기울기에 양끝이 바뀜 · 둘 다 = 기울기 그대로 양끝만
            d["flip"] = True
        he = ln_el.find(A + "headEnd") if ln_el is not None else None
        te = ln_el.find(A + "tailEnd") if ln_el is not None else None
        if flip_h:
            he, te = te, he
        real = lambda e: e is not None and (e.get("type") or "none") != "none"  # noqa: E731 - type 이 빠지면 DrawingML 기본 = none
        old = lambda e: e.get("type") == "triangle" and e.get("w") is None and e.get("len") is None  # noqa: E731 - 옛 꼴(머리 방향 head 로 읽는다)
        ends = [e for e in (he, te) if real(e)]
        arrow_name = ((cnv.get("name") if cnv is not None else "") or "").startswith("Straight Arrow Connector")  # export_xlsx._line_sp 가 화살표에 붙이는 이름(Excel 영문도 같다)
        if not ends:
            if arrow_name:  # 머리 없음(head none)으로 내보낸 화살표
                d["shape"], d["head"] = "arrow", "none"
        elif all(old(e) for e in ends):
            d["shape"] = "arrow"
            hd = shape_style.head_from_ends(real(he), real(te))
            if hd:
                d["head"] = hd
        else:
            got = shape_style.ends_from_ln(he, te)  # 따로 고른 화살촉(type · len) - 옛 꼴 삼각은 빠지므로 보통 크기 삼각으로 채운다
            for e, k in ((he, "arrowStart"), (te, "arrowEnd")):
                if real(e) and k not in got:
                    if e.get("type") in shape_style.ARROW_TYPES:
                        got[k] = {"type": e.get("type"), "size": "med"}
                    else:
                        near.append("arrow")
            d.update(got)
            if arrow_name:
                d["shape"] = "arrow"
        if sp.find(A + "effectLst") is not None or _sp_text(node) or (cnv is not None and cnv.find(A + "hlinkClick") is not None):
            near.append("fx")  # 선의 그림자 · 효과 · 글 · 링크는 시트 형식에 없다 - 버린다
        return d
    r0, c0, dx, dy, w, h = _pic_unrot(tab, node, A, *box) if tab is not None else box  # 돌린 도형(45°~134° · 225°~314°) - 앵커는 돌린 뒤 상자(export_xlsx._shape_anchor)라 돌리기 전 상자로(묶음 자식은 이미 돌리기 전)
    d = {"shape": shape, "at": f"{col_name(c0)}{r0 + 1}", "dx": dx, "dy": dy, "w": max(w, 1), "h": max(h, 1)}
    if shape == "round":
        gd = geom.find(f"{A}avLst/{A}gd")
        m = re.fullmatch(r"val (\d+)", gd.get("fmla", "")) if gd is not None else None
        adj = int(m.group(1)) if m else 16667
        if adj != 16667:  # export_xlsx._shape_sp: radius 가 있으면 adj = radius ÷ 짧은 변 × 100000(rect · round 같다) · 없으면 round = 16667
            d["shape"] = "rect"
            if adj > 0:
                rad = round(min(50000, adj) / 100000 * min(d["w"], d["h"]), 1)
                d["radius"] = int(rad) if rad == int(rad) else rad
    rot = _xfrm_rot(node, A)
    if rot:
        d["rot"] = rot
    if flip_h:
        d["flipH"] = True
    if flip_v:
        d["flipV"] = True
    fill = _sp_fill(sp, ref("fillRef"), ctx, near)
    if fill:
        d["fill"] = fill
    d["line"] = _sp_line(ln_el, ref("lnRef"), ctx, near)
    sh = _sp_shadow(sp, ctx, near)
    if sh:
        d["shadow"] = sh
    fx = shape_style.fx_of_shape(sp)
    d.update(fx)
    el = sp.find(A + "effectLst")
    if el is not None and any(ch.tag.split("}")[-1] in _SP_FX and not (fx.get("effect") == ch.tag.split("}")[-1]) for ch in el):
        near.append("fx")  # 우리 수준이 아닌 빛 · 부드러운 가장자리 · 안쪽 그림자 · 반사 등은 버린다
    _pic_link(node, d, hrels)
    tx = _sp_text(node)
    if tx:
        d["text"] = tx
    return d


def _grp_xfrm(grp):
    """묶음(xdr:grpSp)의 grpSpPr a:xfrm → (ox, oy, cx, cy, ew, eh, cw, ch) EMU(off · chOff · ext · chExt - chOff 가 없으면 off · chExt 가 없거나 0 이면 ext) |
    None(변형 · off · ext 가 없다) | False(돌리거나 뒤집은 묶음 - 자식 좌표에 반영하지 않는다 = 통째 건너뜀 · 0.26.69). 숫자가 아니면 ValueError(부르는 쪽이 건너뜀)"""
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    xf = grp.find(f"{XD}grpSpPr/{A}xfrm")
    if xf is None:
        return None
    if int(xf.get("rot") or 0) % 21600000 or xf.get("flipH") in ("1", "true") or xf.get("flipV") in ("1", "true"):
        return False
    off, ext, cho, che = (xf.find(A + t) for t in ("off", "ext", "chOff", "chExt"))
    if off is None or ext is None:
        return None
    ox, oy, ew, eh = int(off.get("x") or 0), int(off.get("y") or 0), int(ext.get("cx") or 0), int(ext.get("cy") or 0)
    cx, cy = (int(cho.get("x") or 0), int(cho.get("y") or 0)) if cho is not None else (ox, oy)
    cw, ch = (int(che.get("cx") or 0), int(che.get("cy") or 0)) if che is not None else (0, 0)
    return ox, oy, cx, cy, ew, eh, cw or ew, ch or eh


class _GrpXf:
    """묶음 자식 좌표(EMU) → 시트 px(0.26.69): x' = ox + (x - cx) × sx(중첩 묶음 = 합성 · import_pptx._Xf 와 같은 식 - 거기는 EMU → EMU).
    맨 위 묶음(top) = 앵커 상자(_anchor_box px)가 그 묶음의 자식 좌표 범위 chOff · chExt 에 맞는다 - ox · oy = 상자 왼쪽 위 px · sx = 상자 w ÷ chExt cx(= ext/chExt ÷ 9525 와 같은 뜻).
    안쪽 묶음(child) = 바깥 자식 좌표에서 off · ext 자리 · 배율 ext/chExt 를 곱한다."""

    def __init__(self, ox, oy, cx, cy, sx, sy):
        self.ox, self.oy, self.cx, self.cy, self.sx, self.sy = ox, oy, cx, cy, sx, sy

    def pt(self, x, y):
        return self.ox + (x - self.cx) * self.sx, self.oy + (y - self.cy) * self.sy

    @classmethod
    def top(cls, tab, box, parts):
        r0, c0, dx, dy, w, h = box
        x0, y0 = _offset_px(tab, r0, c0)
        _, _, cx, cy, _, _, cw, ch = parts
        return cls(x0 + dx, y0 + dy, cx, cy, w / cw if cw else 1 / 9525, h / ch if ch else 1 / 9525)

    def child(self, parts):
        if not parts:  # 변형이 없는 안쪽 묶음 = 바깥과 같은 좌표(import_pptx._Xf.child 와 같다)
            return self
        ox, oy, cx, cy, ew, eh, cw, ch = parts
        x, y = self.pt(ox, oy)
        return _GrpXf(x, y, cx, cy, ew / cw * self.sx if cw else self.sx, eh / ch * self.sy if ch else self.sy)

    def box(self, tab, node):
        """자식(xdr:sp · cxnSp · pic)의 spPr a:xfrm off · ext → (행, 열, dx, dy, w, h) px | None(off · ext 가 없다) - 왼쪽 위 = _px_cell · 크기 = 반올림.
        자식 a:xfrm 은 돌리기 전 상자라(앵커와 달리) _pic_unrot 을 하지 않는다"""
        XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
        A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
        off, ext = node.find(f"{XD}spPr/{A}xfrm/{A}off"), node.find(f"{XD}spPr/{A}xfrm/{A}ext")
        if off is None or ext is None:
            return None
        x, y = self.pt(int(off.get("x") or 0), int(off.get("y") or 0))
        r0, c0, dx, dy = _px_cell(tab, x, y)
        return r0, c0, dx, dy, int(round(int(ext.get("cx") or 0) * self.sx)), int(round(int(ext.get("cy") or 0) * self.sy))


def _import_pictures(z, tabs, dest, dest_rel, warnings):
    """Excel 이 없을 때 - drawing XML 의 그림(pic), 앵커 칸 + 오프셋(EMU → px).
    도형(xdr:sp) · 연결선(xdr:cxnSp)은 벡터 도형(type shape)으로(0.26.68 - _sp_drawing · 못 바꾸는 모양 · 대체 내용 등은 전처럼 건너뛴다).
    묶음(xdr:grpSp)은 풀어 안의 도형 · 연결선 · 그림 · 안쪽 묶음을 하나씩(0.26.69 - 좌표 = _GrpXf · 돌리거나 뒤집은 묶음 = 통째 건너뜀 1 ·
    못 옮긴 자식은 하나씩 세고 하나도 못 옮기면 1) · 절대 자리 앵커(absoluteAnchor)도 옮긴다(_anchor_box).
    그림 파일 이름 = 전처럼 dNN-MM(앵커 칸 그림만 센다) · 묶음 안 그림 = dNN-gMM · 절대 자리 그림 = dNN-aMM(묶음 밖 그림 번호가 전과 같게)
    같은 media 파트를 여러 그림이 가리키면 파일은 처음 한 번만 쓰고 뒤 그림은 그 src 를 쓴다(0.26.74 - 번호는 전처럼 세므로 그 자리 번호는 비고, 다른 그림 이름은 전과 같다).
    그때 뒤 그림에는 id = 원래 이름(dNN-MM · dNN-gMM · dNN-aMM)을 넣는다 - 화면 · deckdiff 의 그림 정체(id 또는 src 파일 이름)가 겹치지 않게. 중복이 없으면 id 를 넣지 않는다(전과 같은 결과)"""
    XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    moved = skipped = 0
    th = z.read("xl/theme/theme1.xml").decode("utf-8") if "xl/theme/theme1.xml" in z.namelist() else ""
    scheme = _theme_rgb(th) if th else {}  # 그림 테두리의 테마 색(0.26.66)
    lost = []  # 못 옮긴 그림 테두리(_pic_props - 색 변형 있는 테마 색 · 그라데이션 선)
    ctx = _sp_ctx(th)  # 도형의 테마 색 · 스타일(fillRef · lnRef) 표(0.26.68)
    near_n, shapes_in, extra_in = 0, {}, {}  # 비슷하게 옮긴 도형 수 · 탭마다 옮긴 벡터 도형 수 · 새 이름(g · a)으로 옮긴 그림 수(그림 파일 번호를 전과 같게)
    written = {}  # media 파트 → 처음 쓴 파일 이름 - 같은 파트를 여러 앵커가 가리키면 파일은 한 번만 쓰고 같은 src(0.26.74 · 번호는 전처럼 세어 건너뛴다)

    def put_shape(ti, tab, node, get_box, hrels, unrot):
        """도형 · 연결선 하나 → 탭 drawings(id = "shape"+n · 탭 안에서 겹치지 않게) · 옮겼으면 True. 못 바꾸면(None · 예외) False"""
        nonlocal near_n
        near = []
        try:
            d = _sp_shape(node, get_box, ctx, hrels, near, tab if unrot else None)
        except Exception:  # noqa: BLE001 - 예상 밖 구조 - 이 도형만 건너뛰고 나머지는 계속
            d = None
        if d is None:
            return False
        have, k = {str(o.get("id")) for o in tab.get("drawings") or []}, 1
        while f"shape{k}" in have:  # id = 도형 넣기(sheet.js insertShape)와 같은 "shape"+n
            k += 1
        tab.setdefault("drawings", []).append({"type": "shape", "id": f"shape{k}", **d})
        shapes_in[ti] = shapes_in.get(ti, 0) + 1
        near_n += bool(near)
        return True

    def put_pic(ti, tab, pic, get_box, rels, hrels, tag, unrot):
        """그림 하나 → 자산 파일 + 탭 drawings · 옮겼으면 True. tag = "" (전과 같은 번호) · "g"(묶음 안) · "a"(절대 자리) - 새 이름은 따로 센다"""
        nonlocal moved
        blip = pic.find(f".//{A}blip")
        media = rels.get(blip.get(R + "embed")) if blip is not None else None
        if not media or not media.lower().endswith((".png", ".jpg", ".jpeg", ".gif")) or media not in z.namelist():
            return False
        box = get_box()  # 앵커 칸 + 오프셋 + 크기(_anchor_box - 도형과 같은 함수) · 묶음 자식 = _GrpXf.box
        if box is None:
            return False
        r0, c0, dx, dy, w, h = _pic_unrot(tab, pic, A, *box) if unrot else box  # 돌린 그림(45°~134° · 225°~314°) - 앵커는 돌린 뒤 상자라 돌리기 전 상자로(0.26.59)
        dest.mkdir(parents=True, exist_ok=True)
        if tag:
            extra_in[(ti, tag)] = extra_in.get((ti, tag), 0) + 1
            name = f"d{ti + 1:02d}-{tag}{extra_in[(ti, tag)]:02d}{Path(media).suffix.lower()}"
        else:
            more = sum(v for (t, _), v in extra_in.items() if t == ti)
            name = f"d{ti + 1:02d}-{len(tab.get('drawings') or []) + 1 - shapes_in.get(ti, 0) - more:02d}{Path(media).suffix.lower()}"  # 번호 = 전처럼(옮긴 벡터 도형 · 새 이름 그림은 세지 않는다)
        own = name  # 중복이 없었다면 썼을 이름 - 화면 · deckdiff 의 그림 정체(drawId = id 또는 src 파일 이름)
        if media in written:
            name = written[media]
        else:
            (dest / name).write_bytes(z.read(media))
            written[media] = name
        d = {"type": "image", **({"id": Path(own).stem} if own != name else {}), "src": f"{dest_rel}/{name}", "at": f"{col_name(c0)}{r0 + 1}", "dx": dx, "dy": dy, "w": max(w, 1), "h": max(h, 1)}
        _pic_props(pic, d, A, scheme, lost)
        _pic_link(pic, d, hrels)  # 개체 링크(0.26.61)
        tab.setdefault("drawings", []).append(d)
        moved += 1
        return True

    def put_group(ti, tab, anc, grp, rels, hrels):
        """묶음 하나를 풀어 옮긴다 → 건너뜀 수(못 옮긴 자식 수 · 하나도 못 옮겼거나 묶음을 풀 수 없으면 1). 겹침 차례 = 문서 차례"""
        try:
            parts = _grp_xfrm(grp)
            gbox = _anchor_box(tab, anc, grp, A) if parts else None
        except (ValueError, TypeError, AttributeError):
            return 1
        if not parts or gbox is None:  # 변형이 없다(자식 좌표를 칸에 맞출 수 없다) · 돌리거나 뒤집은 묶음 · 앵커 상자를 모른다
            return 1
        units = []  # (자식 노드 | None = 못 옮김, 변환)

        def walk(g, xf):
            for ch in g:
                tag = ch.tag.split("}")[-1]
                if tag in ("nvGrpSpPr", "grpSpPr"):
                    continue
                if tag != "grpSp":
                    units.append((ch, xf))
                    continue
                try:
                    p = _grp_xfrm(ch)
                except ValueError:
                    p = False
                if p is False:  # 돌리거나 뒤집은 안쪽 묶음 = 하나로 건너뜀
                    units.append((None, None))
                else:
                    walk(ch, xf.child(p))
        walk(grp, _GrpXf.top(tab, gbox, parts))
        ok = bad = 0
        for ch, xf in units:
            tag = ch.tag.split("}")[-1] if ch is not None else ""
            try:
                if tag in ("sp", "cxnSp"):
                    done = put_shape(ti, tab, ch, lambda ch=ch, xf=xf: xf.box(tab, ch), hrels, False)
                elif tag == "pic":
                    done = put_pic(ti, tab, ch, lambda ch=ch, xf=xf: xf.box(tab, ch), rels, hrels, "g", False)
                else:  # 차트 · 대체 내용 · 잉크 등
                    done = False
            except Exception:  # noqa: BLE001 - 예상 밖 구조 - 이 자식만 건너뛴다
                done = False
            ok += done
            bad += not done
        return bad if ok else 1

    for ti, tab in enumerate(tabs):
        part = tab.get("_part")
        drw = next((("xl/" + r.get("Target").replace("../", "")) for r in _rels_of(z, part) if r.get("Type", "").endswith("/drawing")), None) if part else None
        if not drw or drw not in z.namelist():
            continue
        rels = {r.get("Id"): "xl/" + r.get("Target").replace("../", "") for r in _rels_of(z, drw)}
        hrels = {r.get("Id"): (r.get("Target") or "", r.get("TargetMode") == "External") for r in _rels_of(z, drw) if r.get("Type", "").endswith("/hyperlink")}  # 그림 링크(0.26.61)
        used = set()
        for anc in ET.fromstring(z.read(drw)):
            pic = anc.find(XD + "pic")
            node = anc.find(XD + "sp") if anc.find(XD + "sp") is not None else anc.find(XD + "cxnSp")
            grp = anc.find(XD + "grpSp")
            if pic is None and node is not None:  # 도형 · 연결선 → 벡터 도형(0.26.68) · 못 바꾸면(None · 예외) 그 도형만 건너뜀으로 센다
                skipped += not put_shape(ti, tab, node, lambda anc=anc, node=node: _anchor_box(tab, anc, node, A), hrels, True)
                continue
            if pic is None and grp is not None:  # 묶음 → 풀어서(0.26.69)
                skipped += put_group(ti, tab, anc, grp, rels, hrels)
                continue
            if pic is None:
                nm, fr = anc.find(f"{XD}graphicFrame/{XD}nvGraphicFramePr/{XD}cNvPr"), anc.find(XD + "from")
                cell = f"{col_name(int(fr.find(XD + 'col').text))}{int(fr.find(XD + 'row').text) + 1}" if fr is not None else "A1"
                if anc.find(XD + "graphicFrame") is None or not chart_done(tab, nm.get("name") if nm is not None else "", cell, used):  # 차트 개체로 읽은 차트는 세지 않는다
                    skipped += 1
                continue
            absolute = anc.tag.split("}")[-1] == "absoluteAnchor"
            skipped += not put_pic(ti, tab, pic, lambda anc=anc, pic=pic: _anchor_box(tab, anc, pic, A), rels, hrels, "a" if absolute else "", True)
    if skipped:
        warnings.append(f"도형·글 상자·그 밖의 그림 {skipped}개는 옮기지 않았다(Excel 이 있는 PC 에서 가져오면 그림으로 옮긴다)")
    if near_n:
        warnings.append(f"도형 {near_n}개는 비슷한 모양 · 색으로 옮겼다(꺾인 · 굽은 연결선은 직선 · 무늬 · 그림 채움은 채움 없이 · 테마 그라데이션 채움은 단색 · 그 밖의 효과는 빼고)")
    if lost:
        warnings.append(f"그림 테두리 {len(lost)}개는 옮기지 않았다(색 변형이 있는 테마 색 · 그라데이션 · 무늬 선 - 색을 정해 다시 고를 수 있다)")


CF_OPS = {"greaterThan": "gt", "greaterThanOrEqual": "ge", "lessThan": "lt", "lessThanOrEqual": "le", "equal": "eq", "notEqual": "ne", "between": "between", "notBetween": "notBetween"}
CF_TEXT = {"containsText": "contains", "notContainsText": "notContains", "beginsWith": "begins", "endsWith": "ends"}
CF_SIMPLE = {"duplicateValues": "dup", "uniqueValues": "unique", "containsBlanks": "blank", "notContainsBlanks": "noblank", "containsErrors": "error", "notContainsErrors": "noerror"}
CF_PERIODS = ("today", "yesterday", "tomorrow", "last7Days", "thisWeek", "lastWeek", "nextWeek", "thisMonth", "lastMonth", "nextMonth")
CF_ICON_N = {"3Arrows": 3, "3ArrowsGray": 3, "3Flags": 3, "3TrafficLights1": 3, "3TrafficLights2": 3, "3Signs": 3, "3Symbols": 3, "3Symbols2": 3,
             "4Arrows": 4, "4ArrowsGray": 4, "4RedToBlack": 4, "4Rating": 4, "4TrafficLights": 4, "5Arrows": 5, "5ArrowsGray": 5, "5Rating": 5, "5Quarters": 5}
CF_CUTS = {3: [33, 67], 4: [25, 50, 75], 5: [20, 40, 60, 80]}


def cf_ext(x):
    """시트 extLst 의 x14 조건부 서식(엑셀 2010 데이터 막대의 단색 · 음수 색) → {id: x14:dataBar 요소}."""
    out = {}
    for e in x.iter():
        if isinstance(e.tag, str) and e.tag.endswith("}cfRule") and not e.tag.startswith(N) and e.get("id"):
            db = next((d for d in e if isinstance(d.tag, str) and d.tag.endswith("}dataBar")), None)
            if db is not None:
                out[e.get("id")] = db
    return out


def cond_of(rule, sqref, dxfs, color, ext=None, approx=None):
    """cfRule → 시트 조건부 서식 {range, type, value, value2, op, pct, eq, style, colors, bar, icons, stop} (모르는 종류면 None).
    approx 목록에는 기준을 자동으로 바꿔 옮긴 것의 이름을 더한다(색조 중간점 · 막대 최소/최대 · 아이콘 기준이 백분율이 아닌 것)."""
    approx = approx if approx is not None else []
    t = rule.get("type")
    style = {}
    if rule.get("dxfId") is not None and int(rule.get("dxfId")) < len(dxfs):
        d = dxfs[int(rule.get("dxfId"))]
        f = d.find(N + "font")
        if f is not None:
            if f.find(N + "b") is not None and f.find(N + "b").get("val") not in ("0", "false"):
                style["b"] = True
            if f.find(N + "i") is not None and f.find(N + "i").get("val") not in ("0", "false"):
                style["i"] = True
            if f.find(N + "u") is not None and f.find(N + "u").get("val") != "none":
                style["u"] = True
            if f.find(N + "strike") is not None and f.find(N + "strike").get("val") not in ("0", "false"):
                style["strike"] = True
            c = color(f.find(N + "color"))
            if c:
                style["color"] = c
        pf = d.find(N + "fill/" + N + "patternFill")
        if pf is not None:
            c = color(pf.find(N + "bgColor")) or color(pf.find(N + "fgColor"))
            if c:
                style["fill"] = c
        bd = d.find(N + "border")
        if bd is not None:
            c = next((color(s.find(N + "color")) for s in bd if s.get("style") and s.find(N + "color") is not None), None)
            if c:
                style["bd"] = c
    fs = [(e.text or "").strip() for e in rule.findall(N + "formula")]

    def val(s):
        s = (s or "").strip()
        if s.startswith('"') and s.endswith('"'):
            return s[1:-1].replace('""', '"')
        try:
            v = float(s)
            return int(v) if v.is_integer() else v
        except ValueError:
            return None
    cd = {"range": sqref}
    if t == "cellIs" and rule.get("operator") in CF_OPS and fs:
        cd.update(type=CF_OPS[rule.get("operator")], value=val(fs[0]))
        if cd["value"] is None:
            return None
        if cd["type"] in ("between", "notBetween"):
            cd["value2"] = val(fs[1]) if len(fs) > 1 else None
    elif t in CF_TEXT and rule.get("text") is not None:
        cd.update(type="text", value=rule.get("text"))
        if CF_TEXT[t] != "contains":
            cd["op"] = CF_TEXT[t]
    elif t in CF_SIMPLE:
        cd.update(type=CF_SIMPLE[t])
    elif t == "timePeriod" and rule.get("timePeriod") in CF_PERIODS:
        cd.update(type="date", value=rule.get("timePeriod"))
    elif t == "aboveAverage":
        if rule.get("stdDev"):
            return None
        cd.update(type="below" if rule.get("aboveAverage") in ("0", "false") else "above")
        if rule.get("equalAverage") in ("1", "true"):
            cd["eq"] = True
    elif t == "expression" and fs and fs[0]:
        cd.update(type="formula", value=fs[0].lstrip("="))
    elif t == "top10":
        cd.update(type="bottom" if rule.get("bottom") in ("1", "true") else "top", value=int(rule.get("rank") or 10))
        if rule.get("percent") in ("1", "true"):
            cd["pct"] = True
    elif t == "colorScale":
        cs = rule.find(N + "colorScale")
        cols = [color(c) for c in cs.findall(N + "color")] if cs is not None else []
        vos = [(v.get("type"), v.get("val")) for v in cs.findall(N + "cfvo")] if cs is not None else []
        if len(cols) < 2 or not all(cols):
            return None
        if [k for k, _ in vos][:1] != ["min"] or [k for k, _ in vos][-1:] != ["max"] or (len(vos) == 3 and vos[1] != ("percentile", "50")):
            approx.append("색조 최소 · 중간 · 최대 기준")
        return {"range": sqref, "type": "scale", "colors": [cols[0], cols[1], cols[-1]] if len(cols) >= 3 else [cols[0], cols[-1]]}
    elif t == "dataBar":
        db = rule.find(N + "dataBar")
        bar = {"color": (color(db.find(N + "color")) if db is not None else None) or "#638EC6"}
        x14 = None
        for e in rule.iter():
            if isinstance(e.tag, str) and e.tag.endswith("}id") and (e.text or "").strip() in (ext or {}):
                x14 = ext[e.text.strip()]
        if x14 is not None:
            if x14.get("gradient") in ("0", "false"):
                bar["solid"] = True
            neg = next((color(c) for c in x14 if isinstance(c.tag, str) and c.tag.endswith("}negativeFillColor")), None)
            if neg and neg != "#FF0000":
                bar["neg"] = neg
            vos = [c.get("type") for c in x14 if isinstance(c.tag, str) and c.tag.endswith("}cfvo")]
            if vos and vos != ["autoMin", "autoMax"]:
                approx.append("데이터 막대 최소 · 최대")
        elif db is not None and [v.get("type") for v in db.findall(N + "cfvo")] != ["min", "max"]:
            approx.append("데이터 막대 최소 · 최대")
        return {"range": sqref, "type": "bar", "bar": bar}
    elif t == "iconSet":
        ix = rule.find(N + "iconSet")
        st = (ix.get("iconSet") if ix is not None else None) or "3TrafficLights1"
        st = "3TrafficLights1" if st == "3TrafficLights" else st
        if st not in CF_ICON_N:
            return None
        n, ic = CF_ICON_N[st], {"set": st}
        vos = [(v.get("type"), v.get("val")) for v in ix.findall(N + "cfvo")][1:] if ix is not None else []
        if vos and all(k == "percent" for k, _ in vos) and len(vos) == n - 1:
            cut = [val(v) for _, v in vos]
            if cut != CF_CUTS[n] and all(isinstance(p, (int, float)) for p in cut):
                ic["cut"] = cut
        elif vos:
            approx.append("아이콘 기준(백분율이 아님)")
        if ix is not None and ix.get("reverse") in ("1", "true"):
            ic["rev"] = True
        if ix is not None and ix.get("showValue") in ("0", "false"):
            ic["only"] = True
        return {"range": sqref, "type": "icons", "icons": ic}
    else:
        return None
    if style:
        cd["style"] = style
    if rule.get("stopIfTrue") in ("1", "true"):
        cd["stop"] = True
    return cd
_FOPS = {"equal": "eq", "notEqual": "ne", "greaterThan": "gt", "greaterThanOrEqual": "ge", "lessThan": "lt", "lessThanOrEqual": "le"}


def _fcond(op, v):
    """customFilter → {op, v}. 엑셀은 포함·시작·끝을 같음 + 와일드카드(*x*·x*·*x)로 적는다."""
    op = _FOPS.get(op or "equal", "eq")
    s = str(v if v is not None else "")
    core = s.strip("*")
    if core and not re.search(r"[*?]", core):
        if op == "eq" and s == f"*{core}*":
            return {"op": "contains", "v": core}
        if op == "ne" and s == f"*{core}*":
            return {"op": "notContains", "v": core}
        if op == "eq" and s == f"{core}*":
            return {"op": "begins", "v": core}
        if op == "eq" and s == f"*{core}":
            return {"op": "ends", "v": core}
    try:
        return {"op": op, "v": int(s) if re.fullmatch(r"-?\d+", s) else float(s)}
    except ValueError:
        return {"op": op, "v": s}


def filter_of(af, dxfs, color):
    """<autoFilter> → (탭 filter {ref, cols}, 옮기지 못한 조건 수). 조건 형식은 sheetx.js 필터와 같다."""
    flt, cols, lost = {"ref": af.get("ref").replace("$", "")}, {}, 0
    first = split_ref(flt["ref"].split(":")[0])
    for fc in af.findall(N + "filterColumn"):
        c = (first[1] or 0) + int(fc.get("colId") or 0)
        fs, cu, tp, cf = fc.find(N + "filters"), fc.find(N + "customFilters"), fc.find(N + "top10"), fc.find(N + "colorFilter")
        cr = None
        if fs is not None and fs.find(N + "dateGroupItem") is None:
            cr = {"vals": [e.get("val") or "" for e in fs.findall(N + "filter")] + ([""] if fs.get("blank") in ("1", "true") else [])}
        elif cu is not None:
            cond = [_fcond(e.get("operator"), e.get("val")) for e in cu.findall(N + "customFilter")][:2]
            cr = {"cond": cond, **({"or": True} if len(cond) > 1 and cu.get("and") not in ("1", "true") else {})}
        elif tp is not None and tp.get("val"):
            cr = {"top": int(float(tp.get("val"))), **({"bottom": True} if tp.get("top") in ("0", "false") else {}), **({"pct": True} if tp.get("percent") in ("1", "true") else {})}
        elif cf is not None and cf.get("dxfId") is not None and int(cf.get("dxfId")) < len(dxfs):
            d, font = dxfs[int(cf.get("dxfId"))], cf.get("cellColor") in ("0", "false")
            if font:
                f = d.find(N + "font")
                cr = {"font": (color(f.find(N + "color")) if f is not None else None) or ""}
            else:
                pf = d.find(N + "fill/" + N + "patternFill")
                cr = {"fill": ((color(pf.find(N + "fgColor")) or color(pf.find(N + "bgColor"))) if pf is not None else None) or ""}
        if cr:
            cols[col_name(c)] = cr
        else:
            lost += 1
    if cols:
        flt["cols"] = cols
    return flt, lost


def _rels_of(z, part):
    p = part.rsplit("/", 1)
    rp = f"{p[0]}/_rels/{p[1]}.rels"
    return list(ET.fromstring(z.read(rp))) if rp in z.namelist() else []


def print_names(tab, nm, ref):
    """_xlnm.Print_Area("'탭'!$A$1:$F$30" - 여러 조각이면 첫 조각) · _xlnm.Print_Titles("'탭'!$1:$2,'탭'!$A:$B") → tab print area · titleRows · titleCols"""
    pr = tab.setdefault("print", {})
    for part in re.split(r",(?=(?:[^']*'[^']*')*[^']*$)", ref):
        rng = part.split("!")[-1].replace("$", "").strip()
        if nm == "_xlnm.Print_Area":
            if re.fullmatch(r"[A-Z]{1,3}\d+:[A-Z]{1,3}\d+", rng) and "area" not in pr:
                pr["area"] = rng
        elif re.fullmatch(r"\d+:\d+", rng):
            pr["titleRows"] = rng
        elif re.fullmatch(r"[A-Z]{1,3}:[A-Z]{1,3}", rng):
            pr["titleCols"] = rng
    if not pr:
        tab.pop("print")


def import_names(z, doc, warnings):
    """이름 정의(엑셀 이름 관리자) → 문서 names(통합 문서 범위)·탭 names(시트 범위, localSheetId). 계산기가 =SUM(매출) 을 계산한다.
    엑셀 내부 이름(_xlnm.Print_Area 등)·숨은 이름·외부 통합 문서 참조([1]…)·깨진 참조(#REF!)는 뺀다."""
    wbx = ET.fromstring(z.read("xl/workbook.xml"))
    order = [s.get("name") for s in wbx.iter(N + "sheet")]
    tabs = {t.get("name"): t for t in doc["sheets"]}
    skipped = 0
    for d in wbx.iter(N + "definedName"):
        nm, ref = d.get("name") or "", (d.text or "").strip()
        if nm in ("_xlnm.Print_Area", "_xlnm.Print_Titles") and d.get("localSheetId") is not None and int(d.get("localSheetId")) < len(order):  # 인쇄 영역 · 제목 행/열 → 탭 print
            tab = tabs.get(order[int(d.get("localSheetId"))])
            if tab is not None:
                print_names(tab, nm, ref)
            continue
        if not nm or not ref or nm.lower().startswith(("_xlnm.", "_xlfn.", "_xlpm.")) or d.get("hidden") == "1":
            continue
        if ref == "#N/A" and re.match(r"(?i)(slicer|timeline|nativetimeline)_", nm):
            continue  # 슬라이서 · 시간 표시 막대가 만든 이름(값 #N/A - 엑셀 내부용 · 슬라이서는 옮기지 않는다)
        if "[" in ref.split("!")[0] or "#REF!" in ref:
            skipped += 1
            continue
        ref = re.sub(r"_xl(?:fn|ws|pm|eta)\.", "", ref)  # 이름에 담은 LAMBDA 의 _xlfn.·_xlpm. - 수식 칸과 같이 맨 이름으로
        loc = d.get("localSheetId")
        if loc is not None:
            tab = tabs.get(order[int(loc)]) if int(loc) < len(order) else None
            if tab is None:
                continue
            tab.setdefault("names", {})[nm] = ref
        else:
            doc.setdefault("names", {})[nm] = ref
    if skipped:
        warnings.append(f"이름 정의 {skipped}개는 다른 통합 문서를 가리키거나 깨져 있어 옮기지 않았다(그 이름을 쓰는 수식은 엑셀 값을 그대로 둔다)")


def to_doc(i, title, src, asset_root=None, limits=None, stats=None):
    """xlsx·xlsm → (문서, warnings). asset_root(작업 공간 assetRoot)를 주면 매크로(VBA)를 assets/sheets/<id>/vbaProject.bin 으로 둔다.
    limits = (행, 열) 옮길 칸의 한도(None = 기본 5000 × 200 · FULL_LIMITS = 전부). stats(목록)를 주면 탭마다 가져온 크기를 더한다(import_xlsx)."""
    import datetime as dt
    mr, mc = limits or (MAX_ROWS, MAX_COLS)
    tabs, warnings, font = import_xlsx(src, max_rows=mr, max_cols=mc, stats=stats)
    if not tabs:
        raise ValueError("시트가 없다")
    doc = {"id": i, "title": title, "kind": "sheet", "version": "0.1", "updated": dt.datetime.now().isoformat(timespec="seconds"), "slides": [], "sheets": tabs,
           "source": Path(src).name}
    z = zipfile.ZipFile(src)  # 끝에 닫는다(finally) - 열어 둔 채 두면 Windows 에서 xlsx 핸들이 남아 임시 폴더가 지워지지 않는다
    try:
        if asset_root is not None:
            try:
                import_drawings(src, z, tabs, Path(asset_root), i, warnings)
            except Exception as e:  # noqa: BLE001 - 그림은 덤 - 실패해도 값·수식은 가져온다
                warnings.append(f"그림·도형을 옮기지 못했다: {e}")
        else:
            left = drawings_left(z, tabs)
            if left:
                warnings.append(f"그림 · 도형 {left}개는 둘 곳(작업 공간)이 없어 옮기지 않았다 - 작업 공간에서 가져오면 옮긴다(차트는 옮겼다)")
        import_names(z, doc, warnings)
        cp = ET.fromstring(z.read("xl/workbook.xml")).find(N + "calcPr")
        if cp is not None and cp.get("calcMode") in ("manual", "autoNoTable"):  # 계산 옵션 - 수동(F9 로 계산) · 데이터 표만 수동. 자동이면 키를 두지 않는다
            doc["calc"] = {"mode": cp.get("calcMode")}
        for t in tabs:
            for k in ("_defW", "_defH", "_part", "_rowsAll", "_chartNames", "_chartAt"):
                t.pop(k, None)
        if "xl/vbaProject.bin" in z.namelist():
            if asset_root is None:
                warnings.append("매크로(VBA)가 있지만 둘 곳(작업 공간)이 없어 옮기지 않았다")
            else:
                rel = f"assets/sheets/{i}/vbaProject.bin"
                (Path(asset_root) / rel).parent.mkdir(parents=True, exist_ok=True)
                (Path(asset_root) / rel).write_bytes(z.read("xl/vbaProject.bin"))
                wbx = ET.fromstring(z.read("xl/workbook.xml"))
                pr = wbx.find(N + "workbookPr")
                doc["macros"] = {"vba": rel, "codeName": (pr.get("codeName") if pr is not None else None) or "ThisWorkbook"}
                try:  # 모듈 소스 - 화면 VBA 실행기(vba.js)·코드 창이 쓴다. 내보낼 때 바뀌었으면 vbaProject.bin 을 고쳐 쓴다(vba_project.py)
                    import vba_project
                    doc["macros"]["modules"] = vba_project.read_modules(z.read("xl/vbaProject.bin"))
                    risky = vba_project.risks(doc["macros"]["modules"])
                    if risky:
                        warnings.append(f"⛨ 엑셀에서 위험할 수 있는 매크로 {len(risky)}줄(이 편집기는 실행하지 않는다 - 내보낼 때 매크로를 뺄 수 있다): "
                                        + ", ".join(f"{r['module']} {r['line']}행 {r['word']}" for r in risky[:6]) + (" …" if len(risky) > 6 else ""))
                except Exception as e:  # noqa: BLE001 - 읽지 못하면 바이너리만 보관(엑셀에서는 그대로 돈다)
                    warnings.append(f"VBA 모듈 소스를 읽지 못했다(바이너리는 보관): {e}")
                warnings.append("매크로(VBA)를 옮겼다 - 엑셀로 내보내면 .xlsm(매크로 포함). 매크로 단추·양식 컨트롤은 옮기지 않았다")
        if font.get("name"):
            doc["font"] = {"name": font["name"], "size": font["size"], **({"mdw": font["mdw"]} if font.get("mdw", 7) != 7 else {}),
                           **({"rowPx": font["rowPx"]} if font.get("rowPx", 20) != 20 else {})}  # mdw·rowPx - 열 너비 px 를 잰 숫자 폭·기본 행 높이(내보낼 때 같은 값으로)
        return doc, warnings
    finally:
        z.close()


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    ap = argparse.ArgumentParser(description="xlsx → 시트 문서(decks/<id>.json)")
    ap.add_argument("file")
    ap.add_argument("--id", default="")
    ap.add_argument("--title")
    ap.add_argument("--no-limit", action="store_true", help=f"{MAX_ROWS}행·{MAX_COLS}열을 넘는 칸까지 전부 가져온다(느릴 수 있다)")
    a = ap.parse_args()
    import deck_admin
    from ledger import atomic_write
    i = (a.id or "").strip() or deck_admin.new_id()
    deck_admin.check_id(i)
    p = deck_admin.DECKS / f"{i}.json"
    if p.exists():
        sys.exit(f"이미 있는 덱: {i}")
    from common import ASSET_ROOT
    try:
        doc, warnings = to_doc(i, a.title or Path(a.file).stem, a.file, ASSET_ROOT, FULL_LIMITS if a.no_limit else None)
    except (OSError, ValueError, zipfile.BadZipFile) as e:
        sys.exit(f"가져오지 못했다: {e}")
    deck_admin.DECKS.mkdir(parents=True, exist_ok=True)
    atomic_write(p, json.dumps(doc, ensure_ascii=False, indent=1))
    print(f"시트: {p} ({doc['title']}, 탭 {len(doc['sheets'])}개: " + ", ".join(t["name"] for t in doc["sheets"]) + ")")
    for w in warnings[:20]:
        print(f"  알림: {w}")


if __name__ == "__main__":
    main()
