# -*- coding: utf-8 -*-
"""시트 수식 계산기(sheet_calc.py) 시험 - sheetcalc_cases.json 의 사례를 '데이터' 탭 H10 칸에 넣고 계산해 기대값과 비교한다.
화면(sheet.js)도 같은 사례 파일을 쓴다 - 두 곳의 계산 규칙이 같아야 한다."""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sheet_calc  # noqa: E402

FAILS = []


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < 1e-9
    return a == b


def a1(r, k):
    """0 부터 센 행·열 → A1."""
    s, k = "", k + 1
    while k:
        k, m = divmod(k - 1, 26)
        s = chr(65 + m) + s
    return f"{s}{r + 1}"


def calc_scope():
    """계산 범위(recalc keep) - 수동 계산 · 시트 계산(Shift+F9) · 지금 계산(F9) · 휘발성. sheetcalc_test.js 와 같은 사례."""
    def chk(name, got, want):
        if got != want:
            FAILS.append(name)
            print(f"FAIL {name} → {got!r} (기대 {want!r})")

    def mk():
        return {"sheets": [
            {"id": "t01", "name": "S", "cells": {"A1": 1, "B1": {"f": "=A1*2", "v": 2}, "C1": {"f": "=B1+1", "v": 3}, "A3": {"f": "=SEQUENCE(3)", "v": 1},
                                                 "A4": {"v": 2, "sp": "A3"}, "A5": {"v": 3, "sp": "A3"}, "B3": {"f": "=SUM(A3#)", "v": 6}}},
            {"id": "t02", "name": "T", "cells": {"A1": {"f": "=S!B1*3", "v": 6}}}]}

    def v(d, t, k):
        x = d["sheets"][t]["cells"].get(k)
        return x.get("v") if isinstance(x, dict) else x

    manual = lambda sh, k, raw: "v" in raw  # noqa: E731 - 화면 수동 모드와 같은 기준(고친 수식 = v 없음)
    d = mk()
    d["sheets"][0]["cells"]["A1"] = 5
    sheet_calc.recalc(d, keep=manual)
    chk("수동 - 고친 칸에 딸린 수식은 그대로", [v(d, 0, "B1"), v(d, 0, "C1"), v(d, 1, "A1")], [2, 3, 6])
    d["sheets"][0]["cells"]["D1"] = {"f": "=B1*10"}
    sheet_calc.recalc(d, keep=manual)
    chk("수동 - 새로 넣은 수식은 지금 값(낡은 B1)으로 계산", v(d, 0, "D1"), 20)
    sheet_calc.recalc(d)
    chk("지금 계산(F9) - 모두 다시", [v(d, 0, "B1"), v(d, 0, "C1"), v(d, 0, "D1"), v(d, 1, "A1")], [10, 11, 100, 30])
    d = mk()
    d["sheets"][0]["cells"]["A1"] = 5
    sheet_calc.recalc(d, keep=lambda sh, k, raw: sh["id"] != "t02")
    chk("시트 계산(Shift+F9) - 이 탭만, 다른 탭 수식은 저장값으로 읽음", [v(d, 0, "B1"), v(d, 1, "A1")], [2, 6])
    d = mk()
    d["sheets"][0]["cells"]["A1"] = 5
    sheet_calc.recalc(d, keep=lambda sh, k, raw: sh["id"] != "t01")
    chk("시트 계산 - 앞 탭만 하면 뒤 탭은 그대로", [v(d, 0, "B1"), v(d, 0, "C1"), v(d, 1, "A1")], [10, 11, 6])
    d = mk()
    d["sheets"][0]["cells"]["B3"] = {"f": "=SUM(A3#)*2"}
    sheet_calc.recalc(d, keep=manual)
    chk("수동 - 다시 계산하지 않는 동적 배열의 넘친 값·범위(A3#)는 그대로", [v(d, 0, "B3"), v(d, 0, "A4"), d["sheets"][0]["cells"]["A5"].get("sp")], [12, 2, "A3"])
    vol = {"sheets": [{"id": "t01", "name": "S", "cells": {"A1": {"f": "=RAND()"}, "B1": {"f": "=A1*0+1"}}}]}
    sheet_calc.recalc(vol)
    r1 = vol["sheets"][0]["cells"]["A1"]["v"]
    sheet_calc.recalc(vol, keep=manual)
    r2 = vol["sheets"][0]["cells"]["A1"]["v"]
    sheet_calc.recalc(vol)
    r3 = vol["sheets"][0]["cells"]["A1"]["v"]
    chk("휘발성 - 수동에서는 그대로 · 지금 계산하면 바뀜", [r1 == r2, r1 != r3, isinstance(r3, float) and 0 <= r3 < 1], [True, True, True])
    import sheet_link
    sd = {"kind": "sheet", "calc": {"mode": "manual"}, "sheets": [{"id": "t01", "name": "S", "cells": {"A1": 5, "B1": {"f": "=A1*2", "v": 2}, "C1": {"f": "=A1*3"}}}]}
    rows = sheet_link.range_data(sd, "t01", "A1:C1", "table", header=False).get("rows")
    chk("슬라이드 연결(sheet_link) - 수동 문서는 화면 값(v)을 그대로 · v 없는 칸만 계산", rows, [["5", "2", "15"]])


def cond_check(node):
    """조건부 서식 판정(sheetcond_cases.json) - 파이썬 cond_eval · 화면 condEval(node) 이 기대값과 같아야 한다(우선순위 · 중지 · 수식 · 평균 · 고유 · 빈 칸/오류 · 날짜 · 색조 · 막대 · 아이콘)."""
    import subprocess
    spec = json.loads((HERE / "sheetcond_cases.json").read_text(encoding="utf-8"))

    def eq(a, b):
        if isinstance(a, dict) and isinstance(b, dict):
            return a.keys() == b.keys() and all(eq(a[k], b[k]) for k in a)
        return same(a, b)
    py = {"shift": [sheet_calc.shift_refs(f, dr, dc) for f, dr, dc, _ in spec["shift"]], "cases": []}
    for k in spec["cases"]:
        m = sheet_calc.cond_eval(copy.deepcopy(spec["sheet"]), k["conds"], today=spec["today"], rows=7)
        py["cases"].append({f"{sheet_calc.col_name(c)}{r + 1}": o for (r, c), o in m.items()})
    sides = [("Python", py)]
    if node:
        r = subprocess.run(["node", str(HERE / "sheetcond_check.js")], capture_output=True, text=True, encoding="utf-8", errors="replace")
        sides.append(("화면", json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else {"shift": [], "cases": []}))
    for side, got in sides:
        bad = [s[0] for s, g in zip(spec["shift"], got["shift"] + [None] * len(spec["shift"])) if g != s[3]]
        bad += [k["name"] for k, g in zip(spec["cases"], got["cases"] + [None] * len(spec["cases"])) if g is None or not eq(g, k["expect"])]
        for b in bad:
            FAILS.append(f"조건부 서식({side}) {b}")
            print(f"FAIL 조건부 서식({side}) {b}")
        print(f"조건부 서식({side}): 사례 {len(spec['shift']) + len(spec['cases'])}개 중 {len(spec['shift']) + len(spec['cases']) - len(bad)}개 같음")


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    spec = json.loads((HERE / "sheetcalc_cases.json").read_text(encoding="utf-8"))
    ok = 0
    for f, want in spec["cases"]:
        doc = {"sheets": copy.deepcopy(spec["sheets"]), "names": spec.get("names") or {}}
        doc["sheets"][0]["cells"][spec["at"]] = {"f": f}
        sheet_calc.recalc(doc)
        got = doc["sheets"][0]["cells"][spec["at"]].get("v")
        if same(got, want):
            ok += 1
        else:
            FAILS.append(f)
            print(f"FAIL {f} → {got!r} (기대 {want!r})")
    for sp in spec.get("spills", []):  # 동적 배열 - 넘친 칸
        doc = {"sheets": copy.deepcopy(spec["sheets"]), "names": spec.get("names") or {}}
        doc["sheets"][0]["cells"].update(copy.deepcopy(sp["cells"]))
        if sp.get("tables"):
            doc["sheets"][0]["tables"] = copy.deepcopy(sp["tables"])
        if sp.get("props"):  # 탭 속성(숨긴 행 · 필터 - SUBTOTAL)
            doc["sheets"][0].update(copy.deepcopy(sp["props"]))
        sheet_calc.recalc(doc)
        cells = doc["sheets"][0]["cells"]
        got = {k: (cells.get(k).get("v") if isinstance(cells.get(k), dict) else cells.get(k)) for k in sp["expect"]}
        if all(same(got[k], w) for k, w in sp["expect"].items()):
            ok += 1
        else:
            FAILS.append(sp["name"])
            print(f"FAIL {sp['name']} → {got} (기대 {sp['expect']})")
    pv = spec.get("pivot") or {"arrays": []}
    for f, grid in pv["arrays"]:  # GROUPBY·PIVOTBY - 넘친 배열 전체(엑셀 값)와 크기
        doc = {"sheets": copy.deepcopy(spec["sheets"]) + [copy.deepcopy(pv["sheet"]), {"id": "t04", "name": "F", "cells": {"A1": {"f": f}}}], "names": spec.get("names") or {}}
        sheet_calc.recalc(doc)
        cells = doc["sheets"][-1]["cells"]
        val = lambda r, k: (lambda x: "" if x is None else x)(cells.get(a1(r, k)).get("v") if isinstance(cells.get(a1(r, k)), dict) else cells.get(a1(r, k)))  # noqa: E731
        got = [[val(r, k) for k in range(len(grid[0]))] for r in range(len(grid))]
        extra = val(len(grid), 0) != "" or val(0, len(grid[0])) != ""
        if not extra and all(same(g, w) for gr, wr in zip(got, grid) for g, w in zip(gr, wr)):
            ok += 1
        else:
            FAILS.append(f)
            print(f"FAIL {f}\n  결과 {got}{' (더 넘침)' if extra else ''}\n  기대 {grid}")
    ex = spec.get("excel") or {"cases": []}

    def near(a, b):
        if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool):
            return abs(a - b) <= 1e-7 * max(1.0, abs(a), abs(b))
        return a == b and type(a) is type(b) if isinstance(a, bool) or isinstance(b, bool) else a == b
    for f, want, g in ex["cases"]:  # 엑셀 실측(탭 Sheet1 의 H1) - 숫자는 상대 오차 1e-7
        doc = {"sheets": [copy.deepcopy(ex["sheet"])]}
        doc["sheets"][0]["cells"][ex["at"]] = {"f": f}
        sheet_calc.recalc(doc)
        got = doc["sheets"][0]["cells"][ex["at"]].get("v")
        if near(got, want):
            ok += 1
        else:
            FAILS.append(f)
            print(f"FAIL [엑셀 {g}] {f} → {got!r} (엑셀 {want!r})")
    # 순환 참조 · 내보내기 캐시
    doc = {"sheets": [{"id": "t01", "name": "S", "cells": {"A1": {"f": "=B1+1"}, "B1": {"f": "=A1+1"}}}]}
    sheet_calc.recalc(doc)
    if doc["sheets"][0]["cells"]["A1"]["v"] != "#REF!":
        FAILS.append("순환 참조")
        print("FAIL 순환 참조 →", doc["sheets"][0]["cells"]["A1"]["v"])
    # 이름 정의 없이 가져온 문서 - 모르는 이름의 수식은 엑셀이 계산해 둔 값을 #NAME? 로 덮지 않는다
    doc = {"sheets": [{"id": "t01", "name": "S", "cells": {"A1": {"f": "=없는이름*2", "v": 42}}}]}
    sheet_calc.recalc(doc)
    if doc["sheets"][0]["cells"]["A1"]["v"] != 42:
        FAILS.append("모르는 이름 - 엑셀 값 유지")
        print("FAIL 모르는 이름 - 엑셀 값 유지 →", doc["sheets"][0]["cells"]["A1"]["v"])
    calc_scope()
    print(f"사례 {len(spec['cases']) + len(spec.get('spills', [])) + len(pv['arrays']) + len(ex['cases'])}개 중 {ok}개 같음(Python)")
    import shutil
    import subprocess
    if shutil.which("node"):  # 화면 계산기(sheetcalc.js)도 같은 사례로 - 두 곳 동일성
        r = subprocess.run(["node", str(HERE / "sheetcalc_test.js")], capture_output=True, text=True, encoding="utf-8", errors="replace")
        print((r.stdout or "").strip().replace("실패:", "화면 실패:"))
        if r.returncode:
            FAILS.append("화면 계산기(sheetcalc.js)")
    cond_check(shutil.which("node"))
    print("\n실패:", FAILS or "없음")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
