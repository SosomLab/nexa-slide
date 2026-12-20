# -*- coding: utf-8 -*-
"""시트 CSV · TSV 가져오기 · 내보내기(sheet_csv.py) 순수 시험 - 서버 · 브라우저 없이.
인코딩(UTF-8 BOM · UTF-8 · CP949 · UTF-16) · 구분자 자동(쉼표 · 탭 · 세미콜론) · 따옴표 · 값 해석(편집기 입력과 같다) · 내보내기(보이는 값 · 원 값) · 왕복.

    python studio/tests/sheet_csv_test.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sheet_csv  # noqa: E402

FAILS = []


def check(name, ok, got=None):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"))
    if not ok:
        FAILS.append(name)


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    src = '이름,금액,날짜,비율,메모\r\n가,"1,234",2026-12-20,12%,"쉼표, 있음"\r\n나,-5.5,2026.1.2,0.5,"따옴표 ""안"" 줄\n바꿈"\r\n다,=B2*2,,TRUE,\'007\r\n'
    for enc, data in (("utf-8-sig", b"\xef\xbb\xbf" + src.encode("utf-8")), ("utf-8", src.encode("utf-8")), ("cp949", src.encode("cp949")), ("utf-16", src.encode("utf-16"))):
        cells, warns, delim, got = sheet_csv.parse(data, "a.csv")
        check(f"인코딩 {enc} - 판별 · 쉼표 · 한글", got == enc and delim == "," and cells.get("A2") == "가" and cells.get("E2") == "쉼표, 있음" and bool(warns) == (enc == "cp949"), (got, delim, cells.get("A2"), warns))
    cells, _, _, _ = sheet_csv.parse(src.encode("utf-8"), "a.csv")
    want = {"B2": {"v": 1234, "fmt": "#,##0"}, "C2": {"v": 46376, "fmt": "yyyy-mm-dd"}, "D2": {"v": 0.12, "fmt": "0%"}, "B3": -5.5, "C3": {"v": 46024, "fmt": "yyyy-mm-dd"},
            "D3": 0.5, "E3": '따옴표 "안" 줄\n바꿈', "B4": {"f": "=B2*2"}, "D4": True, "E4": "007"}
    got = {k: cells.get(k) for k in want}
    check("값 해석 - 천 단위 · 날짜 · % · 음수 · 따옴표 안 줄바꿈 · 수식 · TRUE · ' 글", got == want, {k: (got[k], want[k]) for k in want if got[k] != want[k]})
    check("빈 칸은 넣지 않는다", "C4" not in cells, cells.get("C4"))
    for d, name in (("\t", "a.tsv"), ("\t", "a.txt"), (";", "a.csv")):
        _, _, got, _ = sheet_csv.parse(("a" + d + "b" + d + "c\n1" + d + "2,5" + d + "3\n").encode("utf-8"), name)
        check(f"구분자 자동 - {d!r} ({name})", got == d, got)
    doc, warns = sheet_csv.to_doc("x", "제목", src.encode("utf-8"), "판매.csv")
    t = doc["sheets"][0]
    check("문서 - 탭 이름 = 파일 이름 · 수식 계산", t["name"] == "판매" and t["cells"]["B4"].get("v") == 2468 and not warns, (t["name"], t["cells"]["B4"]))
    shown = sheet_csv.export_csv(doc).decode("utf-8")
    check("내보내기 - 보이는 값(BOM · 1,234 · 날짜 · 12% · 따옴표)", shown.startswith("﻿이름,금액") and '"1,234"' in shown and "2026-12-20" in shown and "12%" in shown and '"따옴표 ""안"" 줄\n바꿈"' in shown, shown)
    raw = sheet_csv.export_csv(doc, "판매", shown=False, delim="\t", bom=False).decode("utf-8")
    check("내보내기 - 원 값 · 탭 · BOM 없음", raw.startswith("이름\t금액") and "\t1234\t46376\t0.12" in raw and "\t2468\t" in raw, raw)
    back = sheet_csv.parse(sheet_csv.export_csv(doc), "b.csv")[0]
    check("왕복 - 보이는 값으로 내보낸 CSV 를 다시 가져오면 같은 값", all(back.get(k) == cells.get(k) for k in ("A2", "B2", "C2", "D2", "B3", "E3")), {k: (back.get(k), cells.get(k)) for k in ("B2", "C2", "D2")})
    lost = []
    ansi = sheet_csv.export_csv(doc, encoding="cp949", lost=lost)
    back2, _, _, enc2 = sheet_csv.parse(ansi, "a.csv")
    check("내보내기 CP949 - BOM 없음 · 다시 읽으면 CP949 · 같은 값 · 못 쓴 글자 없음", not ansi.startswith(b"\xef\xbb\xbf") and enc2 == "cp949" and back2.get("A2") == cells.get("A2") and not lost, (enc2, lost))
    d2 = {"kind": "sheet", "sheets": [{"id": "t", "name": "t", "cells": {"A1": "한글 😀 ✓"}}]}
    lost2 = []
    out2 = sheet_csv.export_csv(d2, encoding="cp949", lost=lost2)
    check("내보내기 CP949 - 못 쓰는 글자(😀 · ✓)는 ? 로 바꾸고 그 수를 알린다", lost2 == [2] and out2.decode("cp949").startswith("한글 ?"), (lost2, out2))
    print(f"\n{'실패 ' + str(len(FAILS)) + '건' if FAILS else '모두 통과'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
