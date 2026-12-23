# -*- coding: utf-8 -*-
"""가져오기 한도 밖 칸을 참조하는 수식 칸(PG-232 · 표지 farRef) 시험 - Excel · 서버 · 임시 폴더 없이(xlsx 는 메모리에서 만든다).

① sheet_import.far_mark(순수) - 한도 밖 참조 + 엑셀 값 있음 → farRef = 수식 글 · 값 없음 → 세기만 · 한도 안 → 아님
② import_xlsx(메모리 xlsx · 작은 한도) - 잘린 탭이 있으면 표지 · 잘린 칸이 없으면 표지 지움 · 전체 가져오기(FULL_LIMITS)면 없음
③ sheet_calc.recalc - 표지 칸은 v 그대로 · 의존 수식은 그 값으로 · 글이 바뀌면 풀림(낡은 표지 지움)
④ sheet_doc.validate - farRef 는 글 · server._import_norm(소스에서 떼어 실행) - farRef 가 해시에 들지 않는다

    python3 studio/tests/sheet_farref_test.py
"""
import ast
import os
import io
import json
import sys
import zipfile
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(STUDIO))
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))  # common 을 불러오려면 작업 공간이 있어야 한다(읽기만 - 아무것도 쓰지 않는다)
import sheet_calc  # noqa: E402
import sheet_doc  # noqa: E402
import sheet_import as si  # noqa: E402

n = bad = 0


def eq(name, got, want):
    global n, bad
    n += 1
    ok = got == want
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} {name}" + ("" if ok else f" :: {got!r} != {want!r}"))


def xlsx(rows):
    """칸 목록 [(주소, 값 | (수식, 값|None))] → 최소 xlsx 바이트(시트 하나)."""
    cs = []
    for ref, v in rows:
        if isinstance(v, tuple):
            f, val = v
            cs.append(f'<c r="{ref}"><f>{f}</f>' + ("" if val is None else f"<v>{val}</v>") + "</c>")
        else:
            cs.append(f'<c r="{ref}"><v>{v}</v></c>')
    S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("xl/workbook.xml", f'<?xml version="1.0"?><workbook xmlns="{S}" xmlns:r="{R}"><sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", f'<?xml version="1.0"?><worksheet xmlns="{S}"><sheetData><row r="1">{"".join(cs)}</row></sheetData></worksheet>')
    b.seek(0)
    return b


# ---- ① far_mark
o = {"f": "=IP6000", "v": 5}
eq("① 한도 밖 + 값 → 참 · farRef", (si.far_mark(o, 5000, 200), o.get("farRef")), (True, "=IP6000"))
o = {"f": "=SUM(A1:A9000)"}
eq("① 한도 밖 + 값 없음 → 참(세기만) · 표지 없음", (si.far_mark(o, 5000, 200), "farRef" in o), (True, False))
o = {"f": "=A1+GR5000", "v": 1}
eq("① 한도 안 → 거짓", (si.far_mark(o, 5000, 200), "farRef" in o), (False, False))
o = {"f": '="IP6000"&A1', "v": "x"}
eq("① 따옴표 글은 참조가 아님", si.far_mark(o, 5000, 200), False)

# ---- ② import_xlsx(한도 3행 × 3열) - A9 가 잘린다
cut = [("A1", 1), ("A9", 7), ("B1", ("A9", 7)), ("B2", ("A1*2", 2)), ("C1", ("SUM(A1:A9)", 8)), ("C2", ("A9", None))]
tabs, warns, _ = si.import_xlsx(xlsx(cut), max_rows=3, max_cols=3)
c = tabs[0]["cells"]
eq("② 잘린 칸 A9 는 옮기지 않음", "A9" in c, False)
eq("② 표지 B1 · C1", (c["B1"].get("farRef"), c["C1"].get("farRef")), ("=A9", "=SUM(A1:A9)"))
eq("② 한도 안 수식 B2 · 값 없는 C2 는 표지 없음", ("farRef" in c["B2"], "farRef" in c["C2"]), (False, False))
eq("② 경고(전과 같다) - 옮기지 않은 칸을 참조하는 수식 3개", any("옮기지 않은 칸을 참조하는 수식 3개" in w for w in warns), True)
tabs2, _, _ = si.import_xlsx(xlsx([("A1", 1), ("B1", ("A9", 0))]), max_rows=3, max_cols=3)
eq("② 잘린 칸이 없으면 표지 지움(한도 밖은 원래 빈 칸)", "farRef" in tabs2[0]["cells"]["B1"], False)
tabs3, _, _ = si.import_xlsx(xlsx(cut), max_rows=si.FULL_LIMITS[0], max_cols=si.FULL_LIMITS[1])
eq("② 전체 가져오기 - 표지 없음 · A9 있음", (any("farRef" in v for v in tabs3[0]["cells"].values() if isinstance(v, dict)), "A9" in tabs3[0]["cells"]), (False, True))

# ---- ③ sheet_calc.recalc
doc = {"sheets": [{"id": "t01", "name": "S", "cells": json.loads(json.dumps(c))}]}
cells = doc["sheets"][0]["cells"]
cells["D1"] = {"f": "=B1+C1"}
sheet_calc.recalc(doc)
eq("③ 표지 칸 v 그대로 · 의존 D1 = 15", (cells["B1"]["v"], cells["C1"]["v"], cells["D1"]["v"]), (7, 8, 15))
eq("③ 값 없는 C2 는 보통 계산(0)", cells["C2"]["v"], 0)
cells["B1"]["f"] = "=A9+0"
sheet_calc.recalc(doc)
eq("③ 글이 바뀌면 풀림 B1 = 0 · D1 = 8 · 낡은 표지 지움", (cells["B1"]["v"], cells["D1"]["v"], "farRef" in cells["B1"]), (0, 8, False))
eq("③ sheet_calc.far_kept", [sheet_calc.far_kept(x) for x in (cells["C1"], cells["B1"], None, {"f": "=A1", "farRef": "=A1"})], [True, False, False, False])

# ---- ④ 저장 검사 · 다시 가져오기 해시
eq("④ validate - farRef 글은 통과", sheet_doc.validate(doc), None)
eq("④ validate - farRef 글이 아니면 거절", bool(sheet_doc.validate({"sheets": [{"id": "t01", "cells": {"A1": {"f": "=A9", "v": 1, "farRef": True}}}]})), True)
src = (STUDIO / "server.py").read_text(encoding="utf-8")
fn = next(x for x in ast.parse(src).body if isinstance(x, ast.FunctionDef) and x.name == "_import_norm")
ns = {}
exec(compile(ast.Module(body=[fn], type_ignores=[]), "server._import_norm", "exec"), ns)
a = {"sheets": [{"id": "t01", "cells": {"B1": {"f": "=A9", "v": 7, "farRef": "=A9"}, "A1": 1}}]}
b = {"sheets": [{"id": "t01", "cells": {"B1": {"f": "=A9", "v": 0}, "A1": 1}}]}
eq("④ _import_norm - farRef · v 는 해시에 들지 않음", ns["_import_norm"](a), ns["_import_norm"](b))

print(f"\n{n - bad}/{n} 통과")
sys.exit(1 if bad else 0)
