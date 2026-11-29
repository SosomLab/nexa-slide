# -*- coding: utf-8 -*-
"""표의 행 높이 맞춤 시험 - 행 높이 = max(레이아웃 값, 칸의 글 높이) 한 기준(check_layout.table_row_need).
    python3 studio/tests/tblfit_test.py
칸의 글이 행보다 길면 화면에서 이웃 행과 겹쳤다(레이아웃은 행마다 46px 고정 · 글을 재지 않았다 - 글꼴 세트를 폭이 넓은 것으로 바꾸면 더 잦다).
- 검사(t2.cutoff.cell)가 넘치는 행을 잡는다 · 넘치지 않는 표는 잡지 않는다
- fit_tables 가 표를 늘리고(rowH 합 = h) 아래 요소를 민다 · 맞춘 뒤에는 검사에 잡히지 않는다 · 넘치지 않으면 슬라이드를 건드리지 않는다
- 검사가 쪽 번호 자리표시({page})를 그려질 값으로 바꿔서 잰다(engine-request #29)"""
import copy
import os
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
sys.path.insert(0, str(STUDIO))
import check_layout  # noqa: E402
import scale_fonts  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {detail}"))
    if not ok:
        FAILS.append(name)


LONG = "설비 시간창 배타 점유 + 일 근무분 한도 · 넘치면 순연하고 대수를 다시 센다 " * 2


def slide(long_row=True):
    rows = [["제약", "근거", "해결 방식"], ["FC-01", "REQ-1", LONG if long_row else "짧은 글"], ["FC-02", "REQ-2", "짧은 글"]]
    return {"id": "s01", "elements": [
        {"id": "e01", "type": "text", "x": 64, "y": 80, "w": 800, "h": 60, "text": "제목", "size": 36},
        {"id": "e02", "type": "table", "x": 64, "y": 180, "w": 1152, "h": 138, "rows": rows, "size": 16},
        {"id": "e03", "type": "text", "x": 64, "y": 340, "w": 800, "h": 30, "text": "표 아래 글", "size": 16},
    ]}


def cell_issues(sl, n=1):
    return [i for i in check_layout.check_slide(sl, n) if i["rule"] == "t2.cutoff.cell"]


def main():
    s = slide()
    need, have = check_layout.table_row_need(s["elements"][1])
    check("1 필요한 높이 - 긴 글의 행만 행 높이(46)를 넘는다", need[1] > have[1] + 2 and need[0] <= have[0] + 2 and need[2] <= have[2] + 2, f"need {need} have {have}")
    iss = cell_issues(s)
    check("2 검사 t2.cutoff.cell - 넘치는 표를 잡는다(행 1개)", len(iss) == 1 and "e02" in str(iss[0]), str(iss)[:200])
    check("3 넘치지 않는 표는 잡지 않는다", not cell_issues(slide(False)))
    t = copy.deepcopy(s)
    info = scale_fonts.fit_tables(t)
    tb, below = t["elements"][1], t["elements"][2]
    grew = tb["h"] - 138
    check("4 fit_tables - 표가 늘고 rowH 합 = h", info is not None and grew > 0 and isinstance(tb.get("rowH"), list) and sum(tb["rowH"]) == tb["h"], f"{info} h {tb['h']} rowH {tb.get('rowH')}")
    check("5 표 아래 요소가 늘어난 만큼 밀린다 · 위 요소는 그대로", below["y"] == 340 + grew and t["elements"][0]["y"] == 80, f"아래 y {below['y']} 늘어남 {grew}")
    check("6 맞춘 뒤에는 검사에 잡히지 않는다", not cell_issues(t), str(cell_issues(t))[:200])
    u = slide(False)
    before = copy.deepcopy(u)
    check("7 넘치지 않으면 건드리지 않는다(None · 슬라이드 그대로)", scale_fonts.fit_tables(u) is None and u == before)
    # 표가 아닌 요소는 맞추지 않는다(글 상자가 넘쳐도 fit_tables 는 표만)
    v = slide()
    v["elements"][0]["h"] = 10
    scale_fonts.fit_tables(v)
    check("8 표만 맞춘다 - 다른 요소의 높이는 그대로", v["elements"][0]["h"] == 10, v["elements"][0]["h"])
    # 쪽 번호 자리표시
    pg = {"id": "s02", "elements": [{"id": "e07", "type": "pill", "role": "page", "x": 1180, "y": 660, "w": 44, "h": 28, "text": "{page}", "size": 13}]}
    spill = lambda n: [i for i in check_layout.check_slide(pg, n) if i["rule"] == "t2.cutoff.spill"]  # noqa: E731
    check("9 쪽 번호 꼬리표({page}) - 그려질 값(4 · 27)으로 재면 넘치지 않는다", not spill(4) and not spill(27), f"{spill(4)} {spill(27)}"[:200])
    check("10 쪽 번호가 실제로 넓으면(8자리) 잡는다", len(spill(88888888)) == 1)
    check("11 검사가 덱의 글을 바꾸지 않는다(자리표시 그대로)", pg["elements"][0]["text"] == "{page}")
    print("RESULT", "FAIL" if FAILS else "PASS", f"{11 - len(FAILS)}/11")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
