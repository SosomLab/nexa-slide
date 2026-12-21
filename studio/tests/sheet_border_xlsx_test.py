# -*- coding: utf-8 -*-
"""시트 칸 테두리 굵기 · 모양 XLSX 왕복(PG-194) - export_xlsx.cell_format(스타일 번호) → styles.xml 의 border style · 색 → sheet_import(셀 키 bd).
굵기 3단(가는 · 중간 · 굵은) × 모양 3(실선 · 대시 · 점선) · 색 · 팔레트 이름 · 가는 실선만 있는 문서는 전과 같은 꼴(색 글) · sheet_doc 의 bd 검사.
Excel 은 띄우지 않는다(XML 대조만)."""
import copy
import os
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tmpfiles  # noqa: E402
TMP = tmpfiles.process_dir("sheet-bd")  # 시험이 끝나면 지운다
(TMP / "nexa-slide.json").write_text("{}", encoding="utf-8")
os.environ["NEXA_SLIDE_WORKSPACE"] = str(TMP)
import export_xlsx  # noqa: E402
import sheet_doc  # noqa: E402
import sheet_import  # noqa: E402
import sheet_theme  # noqa: E402

FAILS = []


def check(name, ok, got=None):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got}"))
    if not ok:
        FAILS.append(name)


def roundtrip(cells, name):
    deck = {"id": "bd", "title": "테두리", "kind": "sheet", "sheets": [{"id": "t1", "name": "탭", "cells": cells}]}
    out = TMP / f"{name}.xlsx"
    export_xlsx.export(copy.deepcopy(deck), out)
    with zipfile.ZipFile(out) as z:
        st = z.read("xl/styles.xml").decode("utf-8")
    tabs, _, _ = sheet_import.import_xlsx(out)
    return st, tabs[0]["cells"]


def bd_of(c):
    return c.get("bd") if isinstance(c, dict) else None


# 1) 굵기 3단 × 모양 3 + 색 - 내보낸 style 이름과 다시 읽은 값
CASES = [  # (변 값, 기대 XLSX style, 가져온 값)
    ("#FF0000", "thin", "#FF0000"),
    ({"c": "#FF0000", "w": 0.75}, "thin", "#FF0000"),
    ({"c": "#00FF00", "w": 1.5}, "medium", {"c": "#00FF00", "w": 1.5}),
    ({"c": "#0000FF", "w": 2.25}, "thick", {"c": "#0000FF", "w": 2.25}),
    ({"c": "#112233", "w": 3}, "thick", {"c": "#112233", "w": 2.25}),
    ({"c": "#FF0000", "w": 0.75, "dash": "dash"}, "dashed", {"c": "#FF0000", "w": 0.75, "dash": "dash"}),
    ({"c": "#FF0000", "w": 1.5, "dash": "dash"}, "mediumDashed", {"c": "#FF0000", "w": 1.5, "dash": "dash"}),
    ({"c": "#FF0000", "w": 2.25, "dash": "dash"}, "mediumDashed", {"c": "#FF0000", "w": 1.5, "dash": "dash"}),
    ({"c": "#FF0000", "w": 0.75, "dash": "dot"}, "dotted", {"c": "#FF0000", "w": 0.75, "dash": "dot"}),
    ({"c": "#FF0000", "w": 2.25, "dash": "dot"}, "dotted", {"c": "#FF0000", "w": 0.75, "dash": "dot"}),
]
cells = {f"B{2 * i + 2}": {"v": i, "bd": {"b": v}} for i, (v, _, _) in enumerate(CASES)}
st, got = roundtrip(cells, "kinds")
borders = re.findall(r"<border>(.*?)</border>", st, re.S)
for i, (v, style, back) in enumerate(CASES):
    ref = f"B{2 * i + 2}"
    b = bd_of(got.get(ref)) or {}
    check(f"{v} → XLSX {style} → {back}", any(f'<bottom style="{style}">' in x for x in borders) and b.get("b") == back, (b, [x for x in borders if "bottom" in x][:3]))
color_ok = all(re.search(r'<bottom style="medium"><color rgb="FF00FF00"/>', x) for x in borders if 'bottom style="medium"' in x)
check("색 - 중간 실선 00FF00 그대로", color_ok, [x for x in borders if "medium" in x])

# 2) 가는 실선만 있는 문서 - XLSX 와 가져오기가 전과 같은 꼴(색 글 · 네 변 같으면 글 하나)
old = {"A1": {"v": 1, "bd": "line"}, "C1": {"v": 2, "bd": "#FF0000"}, "E1": {"v": 3, "bd": {"b": "#00FF00", "r": "line"}}, "G1": {"v": 4, "bd": {"t": "#123456", "r": "#123456", "b": "#123456", "l": "#123456"}}}  # 맞닿지 않은 칸(맞닿으면 겹침 접기 - 7)
st2, got2 = roundtrip(old, "thin")
styles2 = set(re.findall(r'style="(\w+)"', "".join(re.findall(r"<borders.*?</borders>", st2, re.S))))
check("가는 실선 문서 - XLSX 테두리는 thin 만", styles2 == {"thin"}, styles2)
line = sheet_theme.color_of(None, "line")
check("가는 실선 문서 - 가져오기 = 색 글(전과 같다)", bd_of(got2["A1"]) == line and bd_of(got2["C1"]) == "#FF0000" and bd_of(got2["E1"]) == {"b": "#00FF00", "r": line} and bd_of(got2["G1"]) == "#123456",
      [bd_of(got2[k]) for k in ("A1", "C1", "E1", "G1")])
check("cell_format - 가는 실선은 전과 같은 속성(번호 1 · 색 글)", export_xlsx.cell_format({"bd": "#FF0000"}) == {"top": 1, "top_color": "#FF0000", "right": 1, "right_color": "#FF0000", "bottom": 1, "bottom_color": "#FF0000", "left": 1, "left_color": "#FF0000"},
      export_xlsx.cell_format({"bd": "#FF0000"}))

# 3) 팔레트 이름 · c 없는 변 객체(= line) - 테마가 풀고 내보낸다
d = sheet_theme.resolve_cell({"palette": {"line": "#ABCDEF", "primary": "#102030"}}, {"bd": {"b": {"w": 1.5}, "t": {"c": "primary", "w": 2.25, "dash": "dash"}, "l": "line"}})
check("resolve_cell - 변 객체의 c(없으면 line) · 팔레트 이름을 푼다", d["bd"] == {"b": {"w": 1.5, "c": "#ABCDEF"}, "t": {"c": "#102030", "w": 2.25, "dash": "dash"}, "l": "#ABCDEF"}, d["bd"])
f = export_xlsx.cell_format(d)
check("cell_format - medium(2) · mediumDashed(8) · thin(1) + 색", (f["bottom"], f["bottom_color"], f["top"], f["top_color"], f["left"]) == (2, "#ABCDEF", 8, "#102030", 1), f)
check("cell_format - w 0 변은 선 없음", "bottom" not in export_xlsx.cell_format({"bd": {"b": {"c": "#000000", "w": 0}}}), export_xlsx.cell_format({"bd": {"b": {"c": "#000000", "w": 0}}}))

# 4) 가져오기 style 역매핑(그 밖의 style)
check("border_side - hair · thin = 색 글 · double = 굵은 이중선(dbl) · dashDot 류 = 대시", sheet_import.border_side("hair", "#000000") == "#000000" and sheet_import.border_side("thin", "#000000") == "#000000"
      and sheet_import.border_side("double", "#000000") == {"c": "#000000", "w": 2.25, "dbl": True} and sheet_import.border_side("dashDot", "#000000") == {"c": "#000000", "w": 0.75, "dash": "dash"}
      and sheet_import.border_side("mediumDashDotDot", "#000000") == {"c": "#000000", "w": 1.5, "dash": "dash"})

# 5) sheet_doc - bd 꼴 검사(옛 꼴은 그대로 받는다)
def deck_of(bd):
    return {"kind": "sheet", "sheets": [{"id": "t1", "name": "탭", "cells": {"A1": {"v": 1, "bd": bd}}}]}


ok_list = ["line", "#FF0000", True, {}, {"t": "line"}, {"b": {"c": "#FF0000", "w": 1.5, "dash": "dash"}}, {"b": {"w": 2.25}}, {"b": {"c": "primary", "w": 0.75, "dash": "dot"}}, {"b": {"w": 0}}]
bad_list = [{"b": {"w": -1}}, {"b": {"w": "2"}}, {"b": {"dash": "wave"}}, {"b": {"c": 3}}]
check("sheet_doc - 옛 꼴 · 새 꼴 통과", all(sheet_doc.validate(deck_of(b)) is None for b in ok_list), [(b, sheet_doc.validate(deck_of(b))) for b in ok_list])
check("sheet_doc - 음수 굵기 · 글 굵기 · 모르는 dash · 색이 글이 아님 거절", all(sheet_doc.validate(deck_of(b)) for b in bad_list), [(b, sheet_doc.validate(deck_of(b))) for b in bad_list])

# 6) 겹침 접기 - 공용 사례(sheet_border_check.js 와 같이 읽는다)
import json  # noqa: E402
import sheet_border  # noqa: E402
for k in json.loads((HERE / "sheet_border_fold_cases.json").read_text(encoding="utf-8"))["cases"]:
    bx = copy.deepcopy(k["boxes"])
    sheet_border.fold(bx)
    check("fold - " + k["name"], [b["bd"] for b in bx] == k["want"], [b["bd"] for b in bx])

# 7) Excel '모든 테두리'(칸마다 네 변 - xlsxwriter 가 그대로 쓴다)를 가져오면 소유 칸 하나로
st7, got7 = roundtrip({"A1": {"v": 1, "bd": "line"}, "B1": {"v": 2, "bd": "line"}, "A2": {"v": 3, "bd": "line"}, "B2": {"v": 4, "bd": "line"}}, "allb")
check("모든 테두리 2×2 가져오기 - A1 네 변 · B1 t·r·b · A2 r·b·l · B2 r·b",
      [bd_of(got7[k]) for k in ("A1", "B1", "A2", "B2")] == [line, {"t": line, "r": line, "b": line}, {"r": line, "b": line, "l": line}, {"r": line, "b": line}], [bd_of(got7[k]) for k in ("A1", "B1", "A2", "B2")])
st8, got8 = roundtrip({"A1": {"v": 1, "bd": {"b": "#00FF00"}}, "A2": {"v": 2, "bd": {"t": {"c": "#FF0000", "w": 2.25}}}}, "fight")
check("한 변에 두 값 가져오기 - 굵은 쪽(아래 칸 t)만 남는다", bd_of(got8.get("A1")) is None and bd_of(got8["A2"]) == {"t": {"c": "#FF0000", "w": 2.25}}, [got8.get("A1"), got8.get("A2")])

# 8) 병합 칸 - 가려진 칸의 bd 는 버리고 왼쪽 위 칸에 바깥 변만
deck9 = {"id": "m", "title": "병합", "kind": "sheet", "sheets": [{"id": "t1", "name": "탭", "merges": ["B2:C3"], "cells": {"B2": {"v": "합침", "bd": {"t": "#FF0000", "r": "#FF0000", "b": {"c": "#0000FF", "w": 1.5}, "l": "#FF0000"}}}}]}
out9 = TMP / "merge.xlsx"
export_xlsx.export(copy.deepcopy(deck9), out9)
c9 = sheet_import.import_xlsx(out9)[0][0]["cells"]
check("병합 B2:C3 - 가려진 C2 · B3 · C3 에 bd 없음 · B2 = 바깥 네 변(원래 값)", all(bd_of(c9.get(k)) is None for k in ("C2", "B3", "C3")) and bd_of(c9["B2"]) == {"t": "#FF0000", "r": "#FF0000", "b": {"c": "#0000FF", "w": 1.5}, "l": "#FF0000"},
      {k: c9.get(k) for k in ("B2", "C2", "B3", "C3")})
cells10 = {"B2": {"v": 1, "bd": {"t": "#000000", "l": "#000000"}}, "C2": {"bd": {"t": "#000000", "r": "#111111"}}, "B3": {"bd": {"b": "#222222", "l": "#000000"}}, "C3": {"bd": {"b": "#000000", "r": "#000000"}}}
sheet_border.merged(cells10, ["B2:C3"])
check("merged - Excel 바깥 테두리(가장자리 칸마다)는 위·왼쪽 = 왼쪽 위 · 아래 = 왼쪽 아래 · 오른쪽 = 오른쪽 위 칸에서", cells10 == {"B2": {"v": 1, "bd": {"t": "#000000", "r": "#111111", "b": "#222222", "l": "#000000"}}}, cells10)

print(f"\nsheet_border_xlsx: {'실패 ' + str(len(FAILS)) if FAILS else '모두 통과'}")
sys.exit(1 if FAILS else 0)
