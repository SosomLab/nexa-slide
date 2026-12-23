# -*- coding: utf-8 -*-
"""시트 엑셀 왕복 시험 - 시트 문서를 xlsx 로 내보내고(export_xlsx) 다시 가져와(sheet_import) 같은지 본다.
값·수식·계산값·서식·병합·틀 고정·열 너비·숨김·유효성·조건부 서식·메모·다른 탭 참조·동적 배열(넘침·H2#)·새 함수(LET·XMATCH)·엑셀 표(구조적 참조).
엑셀 파일은 시험 안에서 만든다(저장소에 바이너리를 두지 않는다). Excel 로 연 결과는 사람이 확인했다(CHANGELOG 0.24.0)."""
import copy
import json
import os
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tmpfiles  # noqa: E402
TMP = tmpfiles.process_dir("sheet-rt")  # 시험이 끝나면 지운다
(TMP / "nexa-slide.json").write_text("{}", encoding="utf-8")
os.environ["NEXA_SLIDE_WORKSPACE"] = str(TMP)  # export_xlsx 가 common 을 읽는다 - 빈 작업 공간이면 된다
import export_xlsx  # noqa: E402
import sheet_calc  # noqa: E402
import sheet_import  # noqa: E402

FAILS = []


def check(name, ok, got=None):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got}"))
    if not ok:
        FAILS.append(name)


DOC = {"kind": "sheet", "title": "왕복", "slides": [], "sheets": [
    {"id": "t01", "name": "데이터", "freeze": "A2", "cols": {"A": 120, "B": 90},
     "merges": ["F1:G1"], "hiddenRows": ["9"], "hiddenCols": ["H"],
     "validations": [{"range": "D2:D5", "list": ["완료", "진행", "대기"]}],
     "conds": [{"range": "B2:B5", "type": "gt", "value": 700, "style": {"fill": "#FFC7CE", "color": "#9C0006"}}],
     "tables": [{"name": "매출표", "ref": "A1:E5", "cols": ["지역", "1분기", "2분기", "상태", "합계"]}],
     "cells": {
         "A1": {"v": "지역", "b": True, "fill": "#1F4E79", "color": "#FFFFFF"}, "B1": {"v": "1분기", "strike": True}, "C1": "2분기", "D1": "상태", "E1": "합계",
         "A2": "서울", "B2": {"v": 1200, "fmt": "#,##0"}, "C2": 1500, "D2": "완료", "E2": {"f": "=[@1분기]+[@[2분기]]"},
         "A3": "부산", "B3": 800, "C3": 700, "D3": "진행", "E3": {"f": "=매출표[@1분기]+매출표[@2분기]"},
         "A4": "대구", "B4": 500, "C4": 900, "D4": "완료", "E4": {"f": "=B4+C4"},
         "A5": "광주", "B5": 300, "C5": {"v": 0.15, "fmt": "0.0%"}, "D5": "대기", "E5": {"f": "=B5+C5"},
         "F1": {"v": "병합 제목", "align": "center"}, "F2": {"f": "=SUM(매출표[1분기])"}, "F3": {"f": "=COUNTIF(매출표[상태],\"완료\")"},
         "F4": {"v": True}, "F5": {"v": 46323, "fmt": "yyyy-mm-dd", "note": "기준일"},
         "J1": {"f": "=SORT(B2:B5)"}, "K1": {"f": "=SUM(J1#)"}, "L1": {"f": "=J1#*10"},
         "M1": {"f": "=LET(x,SUM(B2:B5),y,4,x/y)"}, "M2": {"f": "=XMATCH(\"대구\",A2:A5)"}, "M3": {"f": "=TEXTJOIN(\",\",TRUE,UNIQUE(D2:D5))"},
         "M4": {"f": "=요약!A1*2"},
         "N1": {"f": "=SUM(분기1)"}, "N2": {"f": "=목표*2"}, "N3": {"f": "=COUNTA(지역들)"},
         "O1": {"f": "=GROUPBY(D2:D5,B2:B5,SUM)"}, "R1": {"f": "=GROUPBY(D2:D5,B2:B5,SUM,0,-1,{-1})"},
         "N4": {"f": "=SUM(MAP(B2:B5,LAMBDA(x,x*2)))"}, "N5": {"f": "=세후(1000)"}},
     "names": {"지역들": "데이터!$A$2:$A$5"}},
    {"id": "t02", "name": "요약", "hidden": True, "cells": {"A1": {"f": "=데이터!F2"}, "A2": "숨긴 탭"}},
    {"id": "t03", "name": "필터", "hiddenRows": ["9"], "cells": {  # 자동 필터 - 값 목록(빈 칸 포함)·조건 둘(또는)·하위 n %·포함, 가린 행은 filter.rows
        "A1": "지역", "B1": "매출", "C1": "이익", "D1": "메모",
        "A2": "서울", "B2": 1200, "C2": 10, "D2": "서울 지점", "A3": "부산", "B3": 50, "C3": 20, "D3": "부산 지점", "A4": "대구", "B4": 500, "C4": 30, "D4": "대구",
        "A5": "서울", "B5": 700, "C5": 40, "D5": "본사 지점", "B6": 900, "C6": 50, "D6": "지점", "A9": "밖"},
     "filter": {"ref": "A1:D6", "rows": ["4", "5"], "cols": {"A": {"vals": ["서울", "부산", ""]}, "B": {"cond": [{"op": "gt", "v": 600}, {"op": "lt", "v": 100}], "or": True},
                                                       "C": {"top": 50, "bottom": True, "pct": True}, "D": {"cond": [{"op": "contains", "v": "지점"}]}}}},
], "names": {"분기1": "데이터!$B$2:$B$5", "목표": "1000", "세후": "=LAMBDA(x,x*0.9)"}}


def val(c):
    return c.get("v") if isinstance(c, dict) else c


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    src = copy.deepcopy(DOC)
    sheet_calc.recalc(src)  # 기대 계산값 - 내보내기·가져오기를 거쳐도 같아야 한다
    out = TMP / "rt.xlsx"
    export_xlsx.export(copy.deepcopy(DOC), out)
    check("내보내기 - 파일이 생김", out.is_file())
    with zipfile.ZipFile(out) as z:  # 닫아야 끝날 때 임시 폴더를 지울 수 있다(Windows)
        names = z.namelist()
        xml, wbx, x3 = (z.read(f"xl/{n}.xml").decode("utf-8") for n in ("worksheets/sheet1", "workbook", "worksheets/sheet3"))
    check("파일 형식 - 새 함수 접두사·이 행·넘친 범위", all(s in xml for s in ("_xlfn._xlws.SORT(", "_xlfn.ANCHORARRAY(J1)", "_xlfn.LET(_xlpm.x", "매출표[[#This Row],[1분기]]")), xml[:0])
    check("파일 형식 - 표 파트", any(n.startswith("xl/tables/") for n in names), names)
    tabs, warnings, _ = sheet_import.import_xlsx(out)
    check("가져오기 - 탭 2개·이름·숨김", [t["name"] for t in tabs] == ["데이터", "요약", "필터"] and tabs[1].get("hidden") is True, [(t["name"], t.get("hidden")) for t in tabs])
    a, e = tabs[0], src["sheets"][0]
    check("값·계산값이 같다(수식 칸 포함)", all(sheet_calc.fix(val(a["cells"].get(k))) == sheet_calc.fix(val(c)) if isinstance(val(c), float) else val(a["cells"].get(k)) == val(c)
                                     for k, c in e["cells"].items() if not (isinstance(c, dict) and c.get("sp"))),
          {k: (val(a["cells"].get(k)), val(c)) for k, c in e["cells"].items() if val(a["cells"].get(k)) != val(c)})
    f = {k: c.get("f") for k, c in a["cells"].items() if isinstance(c, dict) and c.get("f")}
    check("수식 글이 화면 형식으로 돌아온다", f.get("E2") == "=매출표[@[1분기]]+매출표[@[2분기]]" and f.get("K1") == "=SUM(J1#)" and f.get("M1") == "=LET(x,SUM(B2:B5),y,4,x/y)"
          and f.get("J1") == "=SORT(B2:B5)" and f.get("M4") == "=요약!A1*2", f)
    check("동적 배열 - 기준 칸 da, 넘친 칸 sp", a["cells"]["J1"].get("da") is True and a["cells"]["J4"].get("sp") == "J1" and a["cells"]["L4"].get("v") == 12000,
          {k: a["cells"].get(k) for k in ("J1", "J4", "L4")})
    check("서식 - 굵게·채우기·글자색·표시 형식·정렬", a["cells"]["A1"].get("b") is True and str(a["cells"]["A1"].get("fill", "")).upper() == "#1F4E79"
          and a["cells"]["B2"].get("fmt") == "#,##0" and a["cells"]["C5"].get("fmt") == "0.0%" and a["cells"]["F1"].get("align") == "center",
          {k: a["cells"].get(k) for k in ("A1", "B2", "C5", "F1")})
    check("취소선", a["cells"]["B1"].get("strike") is True and val(a["cells"]["B1"]) == "1분기", a["cells"].get("B1"))
    check("병합·틀 고정·열 너비", a.get("merges") == ["F1:G1"] and a.get("freeze") == "A2" and a.get("cols", {}).get("A") == 120, (a.get("merges"), a.get("freeze"), a.get("cols")))
    check("숨긴 행·열", [str(x) for x in a.get("hiddenRows") or []] == ["9"] and a.get("hiddenCols") == ["H"], (a.get("hiddenRows"), a.get("hiddenCols")))
    dv = a.get("validations") or []
    check("드롭다운 목록", len(dv) == 1 and dv[0].get("range") == "D2:D5" and dv[0].get("list") == ["완료", "진행", "대기"], dv)
    cf = a.get("conds") or []
    check("조건부 서식", len(cf) == 1 and cf[0].get("type") == "gt" and cf[0].get("value") == 700 and cf[0].get("range") == "B2:B5", cf)
    check("메모", a["cells"]["F5"].get("note") == "기준일", a["cells"].get("F5"))
    tb = a.get("tables") or []
    check("엑셀 표 - 이름·범위·열", len(tb) == 1 and tb[0]["name"] == "매출표" and tb[0]["ref"] == "A1:E5" and tb[0]["cols"][4] == "합계", tb)
    check("파일 형식 - GROUPBY 는 _xlfn.·_xleta.", "_xlfn.GROUPBY(D2:D5,B2:B5,_xleta.SUM)" in xml, "")
    check("GROUPBY - 수식 글·넘친 값(합계 줄)", f.get("O1") == "=GROUPBY(D2:D5,B2:B5,SUM)" and val(a["cells"].get("O4")) == "Total" and val(a["cells"].get("P4")) == 2800, {k: a["cells"].get(k) for k in ("O1", "O4", "P4")})
    check("배열 상수 - 파일 형식·수식 글·넘친 값(정렬 {-1}, 합계 위)", "_xlfn.GROUPBY(D2:D5,B2:B5,_xleta.SUM,0,-1,{-1})" in xml and f.get("R1") == "=GROUPBY(D2:D5,B2:B5,SUM,0,-1,{-1})"
          and [val(a["cells"].get(k)) for k in ("R1", "R2", "S2")] == ["Total", "진행", 800], {k: a["cells"].get(k) for k in ("R1", "R2", "S2")})
    check("파일 형식 - 이름 정의 LAMBDA 는 _xlfn.·_xlpm.", "_xlfn.LAMBDA(_xlpm.x,_xlpm.x*0.9)" in wbx, re.findall(r"<definedName[^>]*>[^<]*</definedName>", wbx))
    check("파일 형식 - LAMBDA 매개변수 _xlpm.", "_xlfn.LAMBDA(_xlpm.x,_xlpm.x*2)" in xml, "")
    check("LAMBDA - 수식 글·계산값(MAP·이름 정의 사용자 함수)", f.get("N4") == "=SUM(MAP(B2:B5,LAMBDA(x,x*2)))" and val(a["cells"].get("N4")) == 5600 and val(a["cells"].get("N5")) == 900, {k: a["cells"].get(k) for k in ("N4", "N5")})
    check("이름 정의 칸 계산값", [val(a["cells"].get(k)) for k in ("N1", "N2", "N3")] == [2800, 2000, 4], [val(a["cells"].get(k)) for k in ("N1", "N2", "N3")])
    ft, fe = tabs[2], DOC["sheets"][2]
    srt = lambda fl: json.dumps({**fl, "cols": {k: ({**v, "vals": sorted(v["vals"])} if "vals" in v else v) for k, v in (fl or {}).get("cols", {}).items()}}, ensure_ascii=False, sort_keys=True)  # 값 목록 순서는 xlsxwriter 가 정렬
    check("자동 필터 - 범위·열 조건·가린 행(filter.rows)과 따로 숨긴 행(hiddenRows)", srt(ft.get("filter")) == srt(fe["filter"]) and [str(x) for x in ft.get("hiddenRows") or []] == ["9"], (ft.get("filter"), ft.get("hiddenRows")))
    check("파일 형식 - autoFilter·숨긴 행", '<autoFilter ref="A1:D6">' in x3 and '<row r="4"' in x3 and 'hidden="1"' in x3.split('<row r="4"')[1].split(">")[0], re.findall(r"<autoFilter.*?</autoFilter>", x3))
    doc2, _ = sheet_import.to_doc("rt", "왕복", out)
    nb, nt = doc2.get("names") or {}, doc2["sheets"][0].get("names") or {}
    check("이름 정의 - 문서 범위·탭 범위로 돌아온다(LAMBDA 는 맨 이름으로)", nb.get("세후") == "LAMBDA(x,x*0.9)" and nb.get("목표") == "1000" and "$B$2:$B$5" in nb.get("분기1", "") and "$A$2:$A$5" in nt.get("지역들", ""), (nb, nt))
    doc2["sheets"][0]["cells"]["B2"] = 2200
    sheet_calc.recalc(doc2)
    check("이름 정의 - 원본 칸을 고치면 다시 계산(=SUM(분기1))", val(doc2["sheets"][0]["cells"]["N1"]) == 3800, doc2["sheets"][0]["cells"].get("N1"))
    again = {"sheets": copy.deepcopy(tabs)}  # 이름 정의 없이 - 이름 칸은 엑셀 값을 그대로 둬야 같다
    sheet_calc.recalc(again)
    check("다시 계산해도 같다(가져온 문서)", json.dumps(again["sheets"], ensure_ascii=False, sort_keys=True) == json.dumps(tabs, ensure_ascii=False, sort_keys=True), "")
    calc_check()
    shapes_check()
    lines_check()
    shape_fx_check()
    pic_rot_check()
    print("경고:", warnings or "없음")
    print("\n실패:", FAILS or "없음")
    sys.exit(1 if FAILS else 0)


def calc_check():
    """계산 옵션(문서 calc.mode) ↔ XLSX workbook.xml <calcPr calcMode> - 수동 · 데이터 표만 수동 · 자동(키 없음). 수동 문서의 내보낸 값은 저장 전 다시 계산한 값(엑셀 기본과 같게)."""
    for mode, want in (("manual", 'calcMode="manual"'), ("autoNoTable", 'calcMode="autoNoTable"'), (None, None)):
        d = {"kind": "sheet", "title": "계산", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": 5, "B1": {"f": "=A1*2", "v": 2}}}]}
        if mode:
            d["calc"] = {"mode": mode}
        out = TMP / f"calc-{mode or 'auto'}.xlsx"
        export_xlsx.export(copy.deepcopy(d), out)
        with zipfile.ZipFile(out) as z:
            wbx = z.read("xl/workbook.xml").decode("utf-8")
        cp = (re.findall(r"<calcPr[^>]*/>", wbx) or [""])[0]
        check(f"계산 옵션 {mode or '자동'} - 파일 calcPr", (want in cp) if want else "calcMode" not in cp, cp)
        doc2, _ = sheet_import.to_doc("calc", "계산", out)
        check(f"계산 옵션 {mode or '자동'} - 가져오면 문서 calc", doc2.get("calc") == ({"mode": mode} if mode else None), doc2.get("calc"))
        check(f"계산 옵션 {mode or '자동'} - 내보낸 계산값은 다시 계산한 값", val(doc2["sheets"][0]["cells"].get("B1")) == 10, doc2["sheets"][0]["cells"].get("B1"))


def shapes_check():
    """시트 도형(42885fe) → XLSX 글 상자(XlsxWriter insert_textbox) - 자리(at + dx·dy) · 크기 · 채움 · 선 색·굵기·점선 · 선 없음 · 글(줄바꿈 · < & 그대로).
    둥근 모서리 · 타원 · 회전 · 그림자 · 투명도는 e58eea3 부터 나간다(shape_fx_check) · 한계: 다시 가져오면 도형은 없다(가져오기는 그림만)"""
    dr = [{"type": "shape", "id": "s1", "shape": "round", "at": "B3", "dx": 4, "dy": 4, "w": 160, "h": 80, "fill": "#EEEEEE80", "text": "가 <b>&\n둘째 줄",
           "line": {"c": "#0000FF40", "w": 2.5, "dash": "dash"}, "rot": 30, "radius": 10, "shadow": True},
          {"type": "shape", "id": "s2", "shape": "ellipse", "at": "F3", "w": 100, "h": 60, "line": None},
          {"type": "shape", "id": "s3", "shape": "rect", "at": "B10", "w": 120, "h": 60, "fill": "#FF0000", "line": {"dash": "dot"}}]
    deck = {"id": "sx", "title": "도형", "kind": "sheet", "sheets": [{"id": "t1", "name": "탭", "cells": {"A1": "값"}, "drawings": dr}]}
    out = TMP / "shapes.xlsx"
    export_xlsx.export(copy.deepcopy(deck), out)
    with zipfile.ZipFile(out) as z:
        x = z.read("xl/drawings/drawing1.xml").decode("utf-8")
    sps = re.findall(r"<xdr:twoCellAnchor>.*?</xdr:twoCellAnchor>", x, re.S)
    got = []
    for a in sps:
        sp = re.search(r"<xdr:spPr>.*?</xdr:spPr>", a, re.S).group(0)
        got.append({"from": re.search(r"<xdr:from><xdr:col>(\d+)</xdr:col><xdr:colOff>(\d+)</xdr:colOff><xdr:row>(\d+)</xdr:row><xdr:rowOff>(\d+)", a).groups(),
                    "ext": re.search(r'<a:ext cx="(\d+)" cy="(\d+)"', sp).groups(), "txBox": 'txBox="1"' in a,
                    "fill": (re.search(r'^<xdr:spPr>.*?</a:prstGeom>(<a:solidFill><a:srgbClr val="(\w+)"(/>|>)|<a:noFill/>)', sp, re.S) or [None, None, None])[2] or ("none" if re.search(r"</a:prstGeom><a:noFill/>", sp) else None),  # srgbClr 안에 a:alpha 가 올 수 있다(e58eea3)
                    "ln": re.search(r'<a:ln w="(\d+)"', sp).group(1), "lnc": (re.search(r'<a:ln [^>]*><a:solidFill><a:srgbClr val="(\w+)"', sp) or [None, None])[1], "lnNone": bool(re.search(r"<a:ln [^>]*><a:noFill/>", sp)),
                    "dash": (re.search(r'prstDash val="(\w+)"', sp) or [None, None])[1], "alpha": "<a:alpha" in sp, "geom": re.search(r'prst="(\w+)"', sp).group(1),
                    "text": re.findall(r"<a:t>([^<]*)</a:t>", a)})
    check("도형 → 글 상자 3개(txBox) · 자리 B3+4px · F3 · B10 · 크기 160×80px = 1524000×762000 EMU",
          len(got) == 3 and all(g["txBox"] for g in got) and got[0]["from"] == ("1", "38100", "2", "38100") and got[0]["ext"] == ("1524000", "762000")
          and got[1]["from"][0] == "5" and got[1]["from"][2] == "2" and got[2]["from"][0] == "1" and got[2]["from"][2] == "9", got)
    check("도형 → 채움 EEEEEE · 선 0000FF 2.5pt(31750) 긴 점선 · 글 두 줄(< & 는 글자 그대로) / 선 없음 · 채움 없음 / 빨강 · 기본 선 333333 · 점선 sysDot",
          got[0]["fill"] == "EEEEEE" and got[0]["lnc"] == "0000FF" and got[0]["ln"] == "31750" and got[0]["dash"] == "dash" and got[0]["text"] == ["가 &lt;b&gt;&amp;", "둘째 줄"]
          and got[1]["fill"] == "none" and got[1]["lnNone"] and got[1]["text"] == [] and got[2]["fill"] == "FF0000" and got[2]["lnc"] == "333333" and got[2]["dash"] == "sysDot", got)
    check("도형 → 모양 = 둥근 모서리 roundRect · 타원 ellipse · 사각형 rect · 투명도(a:alpha)는 반투명인 것만(e58eea3 - 전에는 모두 사각형 · 투명도 없음이 한계였다)",
          [g["geom"] for g in got] == ["roundRect", "ellipse", "rect"] and [g["alpha"] for g in got] == [True, False, False], [(g["geom"], g["alpha"]) for g in got])
    tabs, _, _ = sheet_import.import_xlsx(out)
    check("도형 → (한계) 다시 가져오면 도형은 없다(가져오기는 그림만)", not tabs[0].get("drawings") and val(tabs[0]["cells"].get("A1")) == "값", tabs[0].get("drawings"))



def lines_check():
    """시트 선·화살표(bundle39) → XLSX: ce6c9af(fb79200 재투입 · DR-P28 Excel 자동 확인 한 번 통과)부터 직선 연결선(xdr:cxnSp · prstGeom line)으로 나간다.
    XML 대조만(Excel 은 다시 띄우지 않는다): 자리 · 크기 · 색 · 굵기 · 점선 · 투명도 · 머리(시작 headEnd · 끝 tailEnd · 양쪽 · 없음) · 뒤집힘(flipV) ·
    그릴 수 없는 선(선 없음 · 굵기 0 · 길이 0)은 빠짐 · 같은 탭의 닫힌 도형은 그대로 · 파일은 열린다. 전에는 (한계) 선·화살표를 내보내지 않았다"""
    dr = [{"type": "shape", "id": "l1", "shape": "line", "at": "B3", "dx": 4, "dy": 12, "w": 160, "h": 0},
          {"type": "shape", "id": "a1", "shape": "arrow", "at": "B6", "w": 120, "h": 60, "flip": True, "line": {"c": "#C00000", "w": 2, "dash": "dash"}},
          {"type": "shape", "id": "v1", "shape": "line", "at": "F3", "w": 0, "h": 80},
          {"type": "shape", "id": "a2", "shape": "arrow", "at": "F8", "w": 80, "h": 40, "head": "both", "line": {"c": "#0000FF80", "w": 3, "dash": "dot"}},
          {"type": "shape", "id": "a3", "shape": "arrow", "at": "H3", "w": 60, "h": 30, "head": "start"},
          {"type": "shape", "id": "a4", "shape": "arrow", "at": "H6", "w": 60, "h": 30, "head": "none"},
          {"type": "shape", "id": "z0", "shape": "line", "at": "J3", "w": 50, "h": 0, "line": {"w": 0}},
          {"type": "shape", "id": "zn", "shape": "line", "at": "J5", "w": 50, "h": 0, "line": None},
          {"type": "shape", "id": "zl", "shape": "arrow", "at": "J7", "w": 0, "h": 0},
          {"type": "shape", "id": "s1", "shape": "rect", "at": "B12", "w": 100, "h": 50, "text": "남는 도형"}]
    deck = {"id": "sl", "title": "선", "kind": "sheet", "sheets": [{"id": "t1", "name": "탭", "cells": {"A1": "값"}, "drawings": dr}]}
    out = TMP / "lines.xlsx"
    export_xlsx.export(copy.deepcopy(deck), out)
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        x = z.read("xl/drawings/drawing1.xml").decode("utf-8") if "xl/drawings/drawing1.xml" in names else ""
    anc = re.findall(r"<xdr:twoCellAnchor[^>]*>.*?</xdr:twoCellAnchor>", x, re.S)
    cx = [a for a in anc if "<xdr:cxnSp" in a]
    sp = [a for a in anc if "<xdr:sp " in a or "<xdr:sp>" in a]

    def at(a):
        m = re.search(r"<xdr:from><xdr:col>(\d+)</xdr:col>.*?<xdr:row>(\d+)</xdr:row>", a, re.S)
        return (int(m.group(1)), int(m.group(2))) if m else None

    def ext(a):
        m = re.search(r'<a:ext cx="(\d+)" cy="(\d+)"/>', a)
        return (int(m.group(1)), int(m.group(2))) if m else None

    by = {at(a): a for a in cx}
    l1, a1, v1, a2, a3, a4 = (by.get(k, "") for k in ((1, 2), (1, 5), (5, 2), (5, 7), (7, 2), (7, 5)))
    check("선·화살표 → XLSX 에 직선 연결선 6개(xdr:cxnSp · prstGeom line · 채움 없음) + 닫힌 도형 1개 - 굵기 0 · 선 없음 · 길이 0 은 빠짐(J 열 없음)",
          len(cx) == 6 and len(sp) == 1 and all('<a:prstGeom prst="line">' in a and "<a:noFill/>" in a for a in cx) and all(at(a)[0] != 9 for a in anc),
          [(at(a), a[:120]) for a in anc])
    check("선 → 자리 B3 · 크기 160px × 0(px×9525 EMU) · 기본 색 333333 · 굵기 1pt(12700) · 머리 없음 · 이름 Straight Connector",
          l1 and ext(l1) == (160 * 9525, 0) and '<a:ln w="12700"><a:solidFill><a:srgbClr val="333333"/></a:solidFill></a:ln>' in l1 and "Straight Connector " in l1 and "Arrow" not in l1,
          l1[:600])
    check("화살표(flip) → B6 · flipV · 색 C00000 · 굵기 2pt · 점선 dash · 끝 머리 tailEnd 만 · 이름 Straight Arrow Connector",
          a1 and '<a:xfrm flipV="1">' in a1 and 'val="C00000"' in a1 and 'w="25400"' in a1 and '<a:prstDash val="dash"/>' in a1
          and '<a:tailEnd type="triangle"/>' in a1 and "headEnd" not in a1 and "Straight Arrow Connector " in a1, a1[:700])
    check("세로선 → F3 · 크기 0 × 80px · 뒤집힘 없음", v1 and ext(v1) == (0, 80 * 9525) and "flipV" not in v1, v1[:400])
    check("화살표 양쪽 머리 · 반투명 → F8 · 색 0000FF + a:alpha 50% · 굵기 3pt · 점선 dot = sysDot · headEnd 와 tailEnd(이 순서)",
          a2 and 'val="0000FF"' in a2 and re.search(r'<a:alpha val="50\d{3}"/>', a2) and 'w="38100"' in a2 and '<a:prstDash val="sysDot"/>' in a2
          and a2.find("<a:headEnd") >= 0 and a2.find("<a:headEnd") < a2.find("<a:tailEnd"), a2[:700])
    check("화살표 머리 시작 → H3 · headEnd 만 / 머리 없음 → H6 · 머리 요소 없음",
          a3 and "<a:headEnd" in a3 and "tailEnd" not in a3 and a4 and "headEnd" not in a4 and "tailEnd" not in a4, [a3[:500], a4[:500]])
    check("닫힌 도형은 그대로 → B12 · 글 '남는 도형' · 선 모양 아님",
          len(sp) == 1 and "<xdr:row>11</xdr:row>" in sp[0] and "남는 도형" in sp[0] and 'prst="line"' not in sp[0], [a[:200] for a in sp])
    tabs, _, _ = sheet_import.import_xlsx(out)
    check("선·화살표 → 파일은 그대로 열린다(값 A1 · 가져오기 오류 없음)", val(tabs[0]["cells"].get("A1")) == "값", tabs[0]["cells"].get("A1"))
    # 선 · 화살표만 있는 탭과 없는 탭 - 선이 없는 탭의 drawing 은 예전 그대로(글 상자 · 자리 표시가 섞이지 않는다)
    deck2 = {"id": "sl2", "title": "선2", "kind": "sheet", "sheets": [
        {"id": "t1", "name": "선만", "cells": {"A1": 1}, "drawings": [dr[0], dr[1]]},
        {"id": "t2", "name": "도형만", "cells": {"A1": 2}, "drawings": [dr[-1]]}]}
    out2 = TMP / "lines2.xlsx"
    export_xlsx.export(copy.deepcopy(deck2), out2)
    with zipfile.ZipFile(out2) as z:
        dx = {n: z.read(n).decode("utf-8") for n in z.namelist() if re.fullmatch(r"xl/drawings/drawing\d+\.xml", n)}
    allx = "".join(dx.values())
    check("탭 2개(선만 · 도형만) → 연결선 2 · 글 상자 1 · 빈 자리 표시 글 상자 남지 않음",
          len(dx) == 2 and allx.count("<xdr:cxnSp") == 2 and len(re.findall(r"<xdr:sp[ >]", allx)) == 1 and "남는 도형" in allx, {k: v.count("<xdr:cxnSp") for k, v in dx.items()})


PIC_ANGS = [(0, None), (30, None), (90, None), (200, [0.1, 0, 0.2, 0]), (270, [0, 0.1, 0, 0.1]), (90, [0.1, 0.1, 0.1, 0.1])]


def pic_rot_check():
    """시트 그림 회전(0.26.59) → XLSX 그림 xfrm rot(60000분의 1도) · 45°~134° · 225°~314° 는 앵커를 돌린 뒤 상자로(도형과 같은 규칙 - _shape_anchor) →
    다시 가져오면(_pic_props · _pic_unrot) 회전 · 자리(at · dx · dy) · 크기 · 자르기가 그대로. 회전 없는 그림은 xfrm 에 rot 없음"""
    _png(TMP / "assets" / "images" / "p.png")
    dr = [{"type": "image", "id": f"p{i}", "src": "assets/images/p.png", "at": f"C{6 + i * 12}", "dx": 10, "dy": 5, "w": 160, "h": 40,
           **({"rot": a} if a else {}), **({"crop": c} if c else {})} for i, (a, c) in enumerate(PIC_ANGS)]
    deck = {"id": "pr", "title": "그림 회전", "kind": "sheet", "sheets": [{"id": "t1", "name": "그림", "cells": {"A1": "값"}, "drawings": dr}]}
    out = TMP / "picrot.xlsx"
    export_xlsx.export(copy.deepcopy(deck), out)
    with zipfile.ZipFile(out) as z:
        x = z.read("xl/drawings/drawing1.xml").decode("utf-8")
    pics = re.findall(r"<xdr:pic>.*?</xdr:pic>", x, re.S)
    rots = [(re.search(r'<a:xfrm(?: rot="(\d+)")?>', p) or [None, "?"])[1] for p in pics]
    want = [str(a * 60000) if a else None for a, _ in PIC_ANGS]
    check("그림 회전 → XLSX - xfrm rot = 도 × 60000(0° 는 rot 없음) · 자르기 srcRect 는 그대로 · 그림 앵커 6개 모두 twoCellAnchor",
          rots == want and [("<a:srcRect" in p) for p in pics] == [bool(c) for _, c in PIC_ANGS] and x.count("<xdr:twoCellAnchor") == len(PIC_ANGS), {"rots": rots, "want": want})
    tabs = sheet_import.to_doc("pr", "그림 회전", out, TMP)[0]["sheets"]  # 그림은 to_doc(asset_root 있음 = 서버 가져오기 길)에서만 - import_xlsx 는 칸만
    got = [(d.get("at"), d.get("dx"), d.get("dy"), d.get("w"), d.get("h"), d.get("rot"), d.get("crop")) for d in tabs[0].get("drawings") or []]
    want2 = [(f"C{6 + i * 12}", 10, 5, 160, 40, a or None, c) for i, (a, c) in enumerate(PIC_ANGS)]
    check("그림 회전 왕복 - 0 · 30 · 90 · 200 · 270° (자르기 있음/없음) - 회전 · 고정 칸 · 칸 안 위치 · 크기 · 자르기가 그대로(90 · 270° 는 앵커를 거꾸로 풀어)", got == want2, {"got": got, "want": want2})
    # 좌우 · 상하 뒤집기(0.26.59) - 도형 · 그림 xfrm flipH · flipV · 선의 기울기 flip 은 전처럼 cxnSp flipV 만 · 그림은 왕복
    fl = [{"type": "shape", "id": "s1", "shape": "rect", "at": "B2", "w": 100, "h": 40, "flipH": True, "rot": 30},
          {"type": "shape", "id": "s2", "shape": "ellipse", "at": "B8", "w": 100, "h": 40, "flipV": True, "text": "글"},
          {"type": "shape", "id": "l1", "shape": "arrow", "at": "B14", "w": 100, "h": 40, "flip": True},
          {"type": "image", "id": "g1", "src": "assets/images/p.png", "at": "F2", "w": 80, "h": 40, "flipH": True},
          {"type": "image", "id": "g2", "src": "assets/images/p.png", "at": "F8", "w": 80, "h": 40, "flipV": True, "rot": 90}]
    fdeck = {"id": "fl", "title": "뒤집기", "kind": "sheet", "sheets": [{"id": "t1", "name": "뒤집기", "cells": {"A1": "값"}, "drawings": fl}]}
    import sheet_doc
    check("뒤집기 - 시트 형식 검사 통과 · 선에 flipH 는 막음", sheet_doc.validate(fdeck) is None and sheet_doc.validate({**fdeck, "sheets": [{**fdeck["sheets"][0], "drawings": [{**fl[2], "flipH": True}]}]}) is not None, sheet_doc.validate(fdeck))
    export_xlsx.export(copy.deepcopy(fdeck), TMP / "flip.xlsx")
    with zipfile.ZipFile(TMP / "flip.xlsx") as z:
        fx = z.read("xl/drawings/drawing1.xml").decode("utf-8")
    sx = [re.search(r"<a:xfrm[^>]*>", b).group(0) for b in re.findall(r"<xdr:(?:sp|cxnSp|pic)[ >].*?</xdr:(?:sp|cxnSp|pic)>", fx, re.S)]
    check("뒤집기 → XLSX - 그림 flipH · 그림 rot 90 + flipV · 도형 rot 30 + flipH · 타원 flipV · 화살표는 기울기 flipV 만(쓴 순서 = 그림 먼저)",
          sx == ['<a:xfrm flipH="1">', '<a:xfrm rot="5400000" flipV="1">', '<a:xfrm rot="1800000" flipH="1">', '<a:xfrm flipV="1">', '<a:xfrm flipV="1">'], sx)
    pdeck = {**fdeck, "sheets": [{**fdeck["sheets"][0], "drawings": fl[3:]}]}  # 가져오기는 그림만 있는 파일로(도형이 있으면 Excel 경로 - 그림으로 굳힌다)
    export_xlsx.export(copy.deepcopy(pdeck), TMP / "flipp.xlsx")
    ftabs = sheet_import.to_doc("fl", "뒤집기", TMP / "flipp.xlsx", TMP)[0]["sheets"]
    fp = [(d.get("at"), d.get("w"), d.get("h"), d.get("rot"), d.get("flipH"), d.get("flipV")) for d in ftabs[0].get("drawings") or [] if d.get("type") == "image"]
    check("뒤집기 왕복 - 그림 flipH · flipV(+rot 90 · 앵커 풀기)가 그대로", fp == [("F2", 80, 40, None, True, None), ("F8", 80, 40, 90, None, True)], fp)


def _png(path, w=40, h=20):
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (w, h), (200, 85, 61)).save(path)


def _sps(out):
    """drawing 파일 번호 순 · 그 안 xdr:sp 순서의 (모양 · adj · rot · 채움 alpha · 선 alpha · 그림자 · 점선 · 글)"""
    with zipfile.ZipFile(out) as z:
        names = sorted((n for n in z.namelist() if re.fullmatch(r"xl/drawings/drawing\d+\.xml", n)), key=lambda n: int(re.search(r"(\d+)\.xml$", n).group(1)))
        res = []
        for n in names:
            x = z.read(n).decode("utf-8")
            pics = len(re.findall(r"<xdr:pic>", x))
            for sp in re.findall(r"<xdr:sp[ >].*?</xdr:sp>", x, re.S):
                spPr = re.search(r"<xdr:spPr>.*?</xdr:spPr>", sp, re.S).group(0)
                lnm = re.search(r"<a:ln[ >].*?</a:ln>", spPr, re.S)
                ln = lnm.group(0) if lnm else ""
                head = spPr[:lnm.start()] if lnm else spPr
                res.append({"d": n.rsplit("/", 1)[-1], "pics": pics, "geom": re.search(r'prst="(\w+)"', spPr).group(1), "adj": (re.search(r'name="adj" fmla="val (\d+)"', spPr) or [None, None])[1],
                            "rot": (re.search(r'<a:xfrm rot="(\d+)"', spPr) or [None, None])[1], "fa": (re.search(r"<a:alpha val=\"(\d+)\"", head) or [None, None])[1],
                            "la": (re.search(r"<a:alpha val=\"(\d+)\"", ln) or [None, None])[1], "shadow": "<a:outerShdw" in spPr, "dash": (re.search(r'prstDash val="(\w+)"', ln) or [None, None])[1],
                            "text": re.findall(r"<a:t>([^<]*)</a:t>", sp)})
        return res, z.testzip()


def shape_fx_check():
    """시트 도형의 XLSX 표현(e58eea3) - XlsxWriter 가 쓴 글 상자(xdr:sp)를 닫은 뒤 XML 에서 고친다: 타원 · 둥근 모서리(adj) · 회전(도 × 60000) · 채움·선 투명도(a:alpha) · 그림자(effectLst).
    여러 탭 · 그림과 섞인 순서 · 도형 없는 문서는 바이트 그대로 · 글의 & < 줄바꿈"""
    import time
    _png(TMP / "assets" / "images" / "p.png")
    t1 = [{"type": "shape", "id": "s1", "shape": "ellipse", "at": "B2", "w": 120, "h": 60, "rot": 30, "line": {"c": "#0000FF80", "w": 2, "dash": "dash"}},
          {"type": "image", "id": "i1", "src": "assets/images/p.png", "at": "F2", "w": 40, "h": 20},
          {"type": "shape", "id": "s2", "shape": "round", "at": "B8", "w": 240, "h": 120, "radius": 20, "rot": 45, "shadow": True, "fill": "#FF000080", "text": "가 & <b>\n둘째"},
          {"type": "shape", "id": "s3", "shape": "round", "at": "F8", "w": 100, "h": 50},
          {"type": "shape", "id": "s4", "shape": "rect", "at": "B16", "w": 100, "h": 40, "radius": 0, "rot": 360},
          {"type": "shape", "id": "s5", "shape": "rect", "at": "F16", "w": 100, "h": 40, "radius": 100}]
    t3 = [{"type": "image", "id": "i2", "src": "assets/images/p.png", "at": "A1", "w": 40, "h": 20}, {"type": "shape", "id": "s6", "shape": "rect", "at": "C3", "w": 80, "h": 40, "radius": 10, "line": None}]
    deck = {"id": "fx", "title": "도형 표현", "kind": "sheet", "sheets": [{"id": "t1", "name": "하나", "cells": {"A1": "값"}, "drawings": t1}, {"id": "t2", "name": "둘", "cells": {"A1": 2}},
                                                                     {"id": "t3", "name": "셋", "cells": {"A1": 3}, "drawings": t3}]}
    out = TMP / "fx.xlsx"
    export_xlsx.export(copy.deepcopy(deck), out)
    sp, bad = _sps(out)
    g = [(x["d"], x["geom"], x["adj"], x["rot"]) for x in sp]
    check("도형 표현 - 탭 둘(drawing1 · drawing2) · 그림과 섞여도 쓴 순서대로: 타원 rot 30 · 둥근 adj 20/120=16666 rot 45 · round 기본 adj 16667 · rect radius 0 · rot 360 은 그대로 · rect radius 100 → roundRect 최대 50000 / 셋째 탭 rect radius 10 → adj 25000 · zip 무결",
          g == [("drawing1.xml", "ellipse", None, "1800000"), ("drawing1.xml", "roundRect", "16666", "2700000"), ("drawing1.xml", "roundRect", "16667", None), ("drawing1.xml", "rect", None, None),
                ("drawing1.xml", "roundRect", "50000", None), ("drawing2.xml", "roundRect", "25000", None)] and sp[0]["pics"] == 1 and sp[-1]["pics"] == 1 and bad is None, (g, bad))
    check("도형 표현 - 채움 투명도 #FF000080 → alpha 50196 · 선 투명도 #0000FF80 → 선 alpha · 긴 점선 그대로 · 그림자 effectLst(둥근 것만) · 글 & < 줄바꿈 그대로",
          sp[1]["fa"] == "50196" and sp[1]["shadow"] and sp[0]["la"] == "50196" and sp[0]["fa"] is None and sp[0]["dash"] == "dash" and not sp[0]["shadow"] and not sp[2]["shadow"]
          and sp[1]["text"] == ["가 &amp; &lt;b&gt;", "둘째"], [(x["fa"], x["la"], x["shadow"], x["dash"], x["text"]) for x in sp[:3]])
    tabs, _, _ = sheet_import.import_xlsx(out)
    check("도형 표현 - 다시 가져오기는 그대로(값 · 그림 · 오류 없음 - 도형 가져오기는 아직 없음)", [val(t["cells"].get("A1")) for t in tabs] == ["값", 2, 3], [t["cells"].get("A1") for t in tabs])
    # 도형이 없으면 zip 을 다시 쓰지 않는다 - 그림만 있는 문서 · 아무것도 없는 문서는 _shape_fx 전(XlsxWriter 출력)과 같은 바이트
    calls = []
    orig = export_xlsx._shape_fx
    export_xlsx._shape_fx = lambda o, shapes, pics=(): (calls.append(len(shapes)), orig(o, shapes, pics))[1]
    try:
        plain = {"id": "pl", "title": "그림만", "kind": "sheet", "sheets": [{"id": "t1", "name": "가", "cells": {"A1": 1}, "drawings": [{"type": "image", "src": "assets/images/p.png", "at": "B2", "w": 40, "h": 20}]}]}
        export_xlsx.export(copy.deepcopy(plain), TMP / "pl.xlsx")
        b1 = (TMP / "pl.xlsx").read_bytes()
        export_xlsx._shape_fx = lambda o, shapes, pics=(): calls.append(-1)  # 고치는 단계를 빼고 쓴 것과 비교
        export_xlsx.export(copy.deepcopy(plain), TMP / "pl0.xlsx")
        b0 = (TMP / "pl0.xlsx").read_bytes()
    finally:
        export_xlsx._shape_fx = orig
    strip = lambda b: [(i.filename, zipfile.ZipFile(__import__("io").BytesIO(b)).read(i.filename)) for i in zipfile.ZipFile(__import__("io").BytesIO(b)).infolist() if i.filename != "docProps/core.xml"]  # noqa: E731
    check("도형 없는 문서(그림만) - 고치는 단계를 거쳐도 zip 안 부품이 고치지 않은 것과 같다(시각 docProps/core.xml 제외)", calls[0] == 0 and strip(b1) == strip(b0), calls)
    # 수가 맞지 않으면(예상 밖) 아무것도 고치지 않는다
    with zipfile.ZipFile(out) as z:
        before = {n: z.read(n) for n in z.namelist()}
    export_xlsx._shape_fx(out, [{"shape": "ellipse"}])  # 글 상자 6개인데 도형 1개 → 안 고침
    with zipfile.ZipFile(out) as z:
        after = {n: z.read(n) for n in z.namelist()}
    check("안전 장치 - 글 상자 수 ≠ 도형 수면 파일을 고치지 않는다", before == after)
    # 회전 앵커(1d3e847 · bd1363a) - [45,135)·[225,315) 은 엑셀이 앵커 상자를 돌린 상자로 읽는다 → absoluteAnchor(가로·세로 바꾼 ext · 가운데 그대로) · xfrm 은 돌리기 전 그대로 · 그 밖은 twoCellAnchor
    angs = [0, 44, 45, 90, 134, 135, 224, 225, 314, 315, -45, 405]
    rd = [{"type": "shape", "id": f"q{i}", "shape": "rect", "at": f"C{3 + i * 8}", "w": 160, "h": 40, "rot": a_} for i, a_ in enumerate(angs)]
    rd.insert(4, {"type": "image", "id": "qi", "src": "assets/images/p.png", "at": "H3", "w": 40, "h": 20})
    export_xlsx.export({"id": "rq", "title": "회전", "kind": "sheet", "sheets": [{"id": "t1", "name": "R", "cells": {"A1": 1}, "drawings": rd}]}, TMP / "rot.xlsx")
    with zipfile.ZipFile(TMP / "rot.xlsx") as z:
        x = z.read("xl/drawings/drawing1.xml").decode("utf-8")
    anchors = re.findall(r"<xdr:(twoCellAnchor|absoluteAnchor)[^>]*>(.*?)</xdr:\1>", x, re.S)
    shp = [(k, b) for k, b in anchors if re.search(r"<xdr:sp[ >]", b)]
    kinds = [k for k, _ in shp]
    # PG-129: 그 각도도 칸 앵커(twoCellAnchor - from/to = 가로·세로 바꾼 상자의 칸)로 바뀌었다 - 칸 · 오프셋은 xlsx_rot_anchor_test 가 본다
    want = ["twoCellAnchor"] * len(angs)
    ok_ext = all(re.search(r'<a:ext cx="1524000" cy="381000"/>', b) for _, b in shp)
    pics = sum(1 for k, b in anchors if "<xdr:pic>" in b)
    check("회전 앵커 - 모든 각도가 twoCellAnchor(45~134°·225~314° 는 from/to 가 돌린 상자 - PG-129) · xfrm ext 는 돌리기 전(160×40px) · 그림 앵커 그대로 · 도형 수 그대로",
          kinds == want and ok_ext and pics == 1 and len(shp) == len(angs), {"kinds": kinds, "want": want, "ok_ext": ok_ext, "pics": pics})
    # 큰 시트에서 zip 다시 쓰기 비용(수치만)
    big = {"id": "bg", "title": "큰", "kind": "sheet", "sheets": [{"id": "t1", "name": "큰", "cells": {f"{chr(65 + c)}{r + 1}": r * 10 + c for r in range(20000) for c in range(10)},
                                                              "drawings": [{"type": "shape", "id": "s1", "shape": "ellipse", "at": "B2", "w": 100, "h": 50, "rot": 10}]}]}
    t0 = time.time(); export_xlsx.export(copy.deepcopy(big), TMP / "big.xlsx"); t_all = time.time() - t0
    t0 = time.time(); orig(TMP / "big.xlsx", []); t_none = time.time() - t0
    import io as _io
    t0 = time.time(); z = zipfile.ZipFile(_io.BytesIO((TMP / "big.xlsx").read_bytes())); _ = [z.read(n) for n in z.namelist()]; t_read = time.time() - t0
    print(f"  · 큰 시트(20만 칸 · {(TMP / 'big.xlsx').stat().st_size // 1024}KB) 내보내기 {t_all:.2f}초 (zip 을 다시 읽는 데 {t_read:.2f}초 - _shape_fx 의 추가 비용 규모)")

if __name__ == "__main__":
    main()
