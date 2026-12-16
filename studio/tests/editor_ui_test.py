# -*- coding: utf-8 -*-
"""편집기 UI 헤드리스 시험 - 시험용 작업 공간을 만들어(덱 4개) 작업 공간 서버(5667)를 띄우고 scenarios/*.json 을 smoke.js 로 돌린다.
그림 삽입(API·Ctrl+V·끌어다 놓기) · 도형/다이어그램 메뉴 · 표 행·열 단추·글머리 감지 스위치 · 묶기/풀기 · 링크/그림자/자르기 속성·발표자 보기 · 삽입 패널·명령 팔레트·스마트 가이드 · 글꼴 세트 선택 상자."""
import json
import os
import re
import shutil
import subprocess
import sys

# 인자를 받지 않는다 - 예전에는 --help 같은 인자를 무시하고 전체 UI 시험(5667)을 시작했다(2026-12-15 서브에이전트 사고). 시험 잠금 · 서버를 잡기 전에 끝낸다.
# 모듈로 불릴 때(i18n_scan · clipx_run - 그쪽 인자가 sys.argv 에 있다)는 보지 않는다.
if __name__ == "__main__" and sys.argv[1:]:
    print((__doc__ or "").strip() + "\n\n사용법: python studio/tests/editor_ui_test.py (인자 없음 - scenarios/*.json 전부 · 시나리오 하나만은 docs/dev/page-editor/collab-handoff/clipx_run.py <이름>)")
    sys.exit(0 if sys.argv[1] in ("-h", "--help") else 2)
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나(고정 포트·임시 폴더를 같이 쓴다, testlock.py)
import srvwait  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
WORK = Path(os.environ.get("NEXA_TEST_DIR") or Path(tempfile.gettempdir()) / "nexa-slide-tests")
for _d in (WORK / "user", WORK / "projects"):
    _d.mkdir(parents=True, exist_ok=True)
USER, PROJ, PORT = WORK / "user", WORK / "projects", 5667
WS = PROJ / "ui시험" / "slides"
ENV = {**os.environ, "NEXA_SLIDE_USER_DIR": str(USER), "NEXA_SLIDE_PROJECTS": str(PROJ), "PYTHONIOENCODING": "utf-8", "NEXA_SLIDE_WORKSPACE": str(WS)}
FAILS = []
SHAPES = ["triangle", "rtTriangle", "diamond", "parallelogram", "trapezoid", "pentagon", "hexagon", "octagon", "rightArrow", "leftArrow", "upArrow", "downArrow", "leftRightArrow", "chevron", "homePlate", "star5", "plus", "callout", "roundCallout", "can", "cube", "flowChartProcess", "flowChartDecision", "flowChartDocument", "flowChartInputOutput"]
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63f8cfc0f01f0005000201e4ae07ea0000000049454e44ae426082")


def check(name, cond, extra=""):
    print(("OK  " if cond else "FAIL"), name, "" if cond else extra)
    if not cond:
        FAILS.append(name)


# 시험이 만든 것 - 실행마다 같은 작업 공간을 다시 쓰므로 지우지 않으면 쌓인다(2026-12-15 그림 1,449개 · 72MB · /api/tidy 77초).
# 그림: 붙여넣기 · 끌어 놓기 · 올리기가 저장하는 이름은 늘 "<날짜>-<시각>-<이름>"(clip · chart · 붙임 · drop · web · none · t 사본 …)
# - 고정물이 쓰는 t.png · m<n>.png · brand/ 는 이 꼴이 아니다. 덱: zhash<n>(slidedrag 해시 시험) · 휴지통(지운 덱).
TEST_MADE = {"image": re.compile(r"^20\d{6}-\d{6}-"), "deck": re.compile(r"^zhash\d+(\.requests)?\.json$"), "history": re.compile(r"^zhash\d+$")}


def clear_test_made():
    """앞 실행이 남긴 시험 산출물을 지운다(작업 공간 서버가 뜨기 전 · testlock 을 잡은 뒤). 지운 수를 돌려준다."""
    n = 0
    img, decks = WS / "assets" / "images", WS / "decks"
    for f in (img.iterdir() if img.is_dir() else []):
        if f.is_file() and TEST_MADE["image"].match(f.name):
            f.unlink(missing_ok=True)
            n += 1
    for f in (decks.iterdir() if decks.is_dir() else []):
        if f.is_file() and TEST_MADE["deck"].match(f.name):
            f.unlink(missing_ok=True)
            n += 1
    for d in [decks / ".trash"] + [h for h in ((decks / ".history").iterdir() if (decks / ".history").is_dir() else []) if TEST_MADE["history"].match(h.name)]:
        if d.is_dir():
            n += sum(1 for _ in d.rglob("*"))
            shutil.rmtree(d, ignore_errors=True)
    return n


def fixture():
    gone = clear_test_made()
    if gone:
        print(f"앞 실행이 남긴 시험 산출물 {gone}개 지움(그림 · zhash 덱 · 휴지통)")
    if not (WS / "nexa-slide.json").is_file():
        subprocess.run([sys.executable, str(STUDIO / "init_workspace.py"), str(WS.parent), "--title", "ui시험", "--port", str(PORT)], env=ENV, capture_output=True, text=True, encoding="utf-8")
    (WS / "assets" / "images").mkdir(parents=True, exist_ok=True)
    (WS / "assets" / "images" / "t.png").write_bytes(PNG)
    decks = {
        "numtest": {"title": "번호", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "text", "x": 60, "y": 40, "w": 600, "h": 40, "text": "제목", "size": 24}, {"id": "e02", "type": "bullets", "x": 60, "y": 120, "w": 560, "h": 300, "size": 20, "items": ["1. 첫째", "2. 둘째"]}]}]},
        "tbltest": {"title": "표·글머리", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "table", "x": 60, "y": 60, "w": 500, "h": 100, "rows": [["열 1", "열 2"], ["값", "값"]], "colW": [1, 1], "size": 16}, {"id": "e02", "type": "bullets", "x": 60, "y": 300, "w": 500, "h": 200, "size": 20, "items": ["1. 첫째", "2. 둘째"]}]}]},
        "tbl2test": {"title": "표 띠", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "table", "x": 60, "y": 60, "w": 500, "h": 100, "rows": [["열 1", "열 2"], ["값", "값"]], "colW": [1, 1], "size": 16}, {"id": "e02", "type": "text", "x": 60, "y": 300, "w": 500, "h": 60, "text": "글", "size": 20}]}]},
        "tbledtest": {"title": "표 편집", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "table", "x": 60, "y": 60, "w": 900, "h": 138, "rows": [["제약", "근거", "해결 방식"], ["FC-01", "REQ-1", "설비 시간창 배타 점유 + 일 근무분 한도 · 넘치면 순연하고 대수를 다시 센다 · 같은 날 다른 설비로 옮길 수 있으면 옮긴다"], ["FC-02", "REQ-2", "짧은 글"]], "colW": [1, 1, 1], "colMode": "manual", "size": 16}, {"id": "e02", "type": "text", "x": 60, "y": 400, "w": 600, "h": 40, "text": "표 아래 글", "size": 16}]}]},  # tbledit_test - 표 손잡이 자리 · 칸 편집 상자 · 열 너비 자동/사용자 지정 · 행 맞춤(14eb588)
        "ftbhtest": {"title": "서식 줄 높이", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "text", "x": 60, "y": 40, "w": 600, "h": 60, "text": "글 요소", "size": 24}, {"id": "e02", "type": "table", "x": 60, "y": 160, "w": 900, "h": 150, "rows": [["머리 1", "머리 2", "머리 3"], ["가", "나", "다"], ["라", "마", "바"]], "colW": [1, 1, 1], "size": 16}]}]},  # ftbh_test - 서식 줄(#ftb) 높이 고정(엔진 요청 #32 · 2d56f2e)
        "fonttest": {"title": "편집 글꼴", "fontPreset": "modern", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "text", "x": 60, "y": 60, "w": 700, "h": 80, "text": "보통 글 Abc", "size": 28}, {"id": "e02", "type": "text", "x": 60, "y": 220, "w": 700, "h": 80, "text": "굵은 글 Abc", "size": 28, "bold": True}]}]},  # editfont_test - 편집 상자 글꼴 = 그려진 글꼴(엔진 요청 #30 · 2f50974)
        "richtest": {"title": "글 편집", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "text", "x": 60, "y": 60, "w": 700, "h": 120, "text": "보통 **굵게** 뒤\n둘째 [[s1|색]] 줄", "size": 20},
                                                                       {"id": "e02", "type": "rect", "x": 60, "y": 260, "w": 300, "h": 100, "text": "상자", "fill": "surface-container"},
                                                                       {"id": "e03", "type": "table", "x": 60, "y": 420, "w": 500, "h": 100, "rows": [["**굵은** 칸", "b"], ["c", "d"]], "colW": [1, 1], "size": 16}]}]},  # richedit_test - 표기 글을 보이는 서식으로 고친다(PG-108)
        "slidemixtest": {"title": "섞임", "slides": [{"id": "s1", "elements": [  # slidemix_test - 여러 요소 섞임(DP-P71 · P72 · 28954c7)
            {"id": "e1", "type": "text", "x": 60, "y": 60, "w": 400, "h": 60, "text": "굵은 글", "size": 30, "bold": True, "align": "center", "color": "#C00000"},
            {"id": "e2", "type": "text", "x": 100, "y": 160, "w": 400, "h": 60, "text": "보통 글", "size": 20},
            {"id": "r1", "type": "rect", "x": 60, "y": 300, "w": 200, "h": 100, "fill": "#FFFFFF", "stroke": "#333333", "strokeWidth": 2, "shadow": True},
            {"id": "r2", "type": "rect", "x": 300, "y": 300, "w": 200, "h": 100, "fill": "#EEEEEE"},
            {"id": "r3", "type": "rect", "x": 540, "y": 300, "w": 200, "h": 100, "fill": "#CCCCCC", "locked": True}]}]},
        "grptest": {"title": "묶음", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "text", "x": 60, "y": 60, "w": 400, "h": 60, "text": "글", "size": 20}, {"id": "e02", "type": "rect", "x": 60, "y": 200, "w": 300, "h": 100, "fill": "surface-container"}]}]},
        "shapetest": {"title": "도형", "slides": [{"id": "s1", "elements": [{"id": f"e{i + 1:02d}", "type": "shape", "shape": n, "x": 40 + (i % 7) * 170, "y": 40 + (i // 7) * 165, "w": 150, "h": 110, "text": "가", "size": 14, "fill": "primary-container"} for i, n in enumerate(SHAPES)]}]},
        "fxtest": {"title": "효과", "slides": [{"id": "s1", "elements": [
            {"id": "e01", "type": "text", "x": 60, "y": 30, "w": 1100, "h": 40, "text": "효과", "size": 22},
            {"id": "e02", "type": "rect", "x": 80, "y": 120, "w": 260, "h": 120, "text": "링크 상자", "fill": "surface-container", "radius": "r-m", "shadow": True, "link": "#2"},
            {"id": "e05", "type": "image", "x": 940, "y": 100, "w": 280, "h": 160, "src": "assets/images/t.png", "crop": [0.3, 0, 0.3, 0], "opacity": 0.5}]},
            {"id": "s2", "notes": "둘째 노트", "elements": [{"id": "f01", "type": "text", "x": 60, "y": 30, "w": 800, "h": 40, "text": "둘째", "size": 22}]}]},
    }
    decks["zsheetfill"] = {"title": "채우기", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "채우기", "cells": {  # 시트 채우기 핸들(sheetfill_test) - 이름이 맨 뒤로 가게(다른 시나리오가 첫 덱·다음 덱을 고른다)
        "B3": 1, "C3": 4, "B5": "항목1", "B7": {"v": 46323, "fmt": "yyyy-mm-dd"}, "B9": "월", "B11": 5,
        "A13": 1, "A14": 2, "A15": 3, "A16": 4, "B13": 10, "C13": {"f": "=A13*B13"}}}]}
    decks["zsheetvba"] = {"title": "VBA", "kind": "sheet", "slides": [], "macros": {"vba": "assets/sheets/zsheetvba/vbaProject.bin", "codeName": "ThisWorkbook", "modules": [  # VBA 실행기·코드 창(sheetx_test 둘째 쪽)
        {"name": "Module1", "kind": "std", "code": "Option Explicit\r\nFunction Twice(x)\r\n    Twice = x * 2\r\nEnd Function\r\n"}, {"name": "Sheet1", "kind": "doc", "code": ""}]},
        "sheets": [{"id": "t01", "name": "S", "cells": {"A1": {"f": "=Twice(21)"}, "A2": {"f": "=Later(1)", "v": "엑셀 값"}},
                    "drawings": [{"type": "image", "src": "assets/images/t.png", "at": "C3", "w": 80, "h": 40}, {"type": "image", "id": "logo2", "src": "assets/images/t.png", "at": "E3", "w": 80, "h": 40}]}]}
    decks["zsheetx"] = {"title": "엑셀 기능", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "매출", "cells": {  # 시트 엑셀 기능(sheetx_test)
        "A1": {"v": "지역", "b": True}, "B1": {"v": "매출", "b": True}, "A2": "서울", "B2": 1200, "A3": "부산", "B3": 800, "A4": "대구", "B4": 500, "A5": "광주", "B5": 300,
        "D1": "메모", "D2": "서울 지점", "D3": "부산 지점"}}]}
    big = {f"{chr(65 + c)}{r + 1}": (r * 10 + c if c else f"행{r + 1}") for r in range(2000) for c in range(10)}  # 큰 시트 - 가상 스크롤(sheetbig_test)
    decks["zsheetcolor"] = {"title": "시트 색", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "색", "cells": {"B2": "가", "B3": 2, "C2": "다", "C3": 4}}]}  # textcolor_test - 시트 도구줄 색(64c8228)
    decks["zsheetbig"] = {"title": "큰 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "큰", "freeze": "A2", "cells": big,
                          "merges": ["D1400:D1460", "F10:G12"], "hiddenRows": ["1501"]}]}
    decks["zlinktest"] ={"title": "시트 연결", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "text", "x": 60, "y": 30, "w": 600, "h": 40, "text": "시트 연결", "size": 24}]}]}  # sheetlink_test(원본은 zsheetx)
    for n in range(12):  # 그림 많은 덱(12장 × 6장 그림) - lazy 로딩·재시도 시험
        (WS / "assets" / "images" / f"m{n}.png").write_bytes(PNG)
    decks["imgmany"] = {"title": "그림 많음", "slides": [{"id": f"s{si + 1:02d}", "elements": [{"id": f"i{si + 1:02d}{k}", "type": "image", "x": 40 + k * 200, "y": 120, "w": 180, "h": 120, "src": f"assets/images/m{(si + k) % 12}.png"} for k in range(6)]} for si in range(12)]}
    sys.path.insert(0, str(STUDIO)); import page_doc  # noqa: E402 - 공용 스타일 시험(shell_css_test ④)의 페이지 문서
    decks["zpgshell"] = page_doc.new_page("zpgshell", "공용 스타일 페이지")
    # 공용 동작 시험(common_test - 세 화면을 같은 단계로: 내보내기 진행 표시 · ⬇ 다시 받기 · 밖의 변경 다시 읽기 뒤 실행 취소 - 공통화 묶음마다 단계를 더한다)
    decks["zzcmslide"] = {"title": "공용 동작 슬라이드", "slides": [{"id": "s1", "elements": [{"id": "e1", "type": "text", "x": 100, "y": 100, "w": 300, "h": 60, "text": "첫 글"}]},
                                                        {"id": "s2", "elements": [{"id": "e2", "type": "text", "x": 100, "y": 100, "w": 300, "h": 60, "text": "둘째 글"}]}]}
    decks["zzcmsheet"] = {"title": "공용 동작 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A1": "제목", "A2": 1}}]}
    decks["zpagemix"] = page_doc.new_page("zpagemix", "도형 섞임 페이지")  # shapemix_test - 페이지 도형 여럿 모양 칸(DP-P73 · 2077c40)
    decks["zpagemix"]["blocks"] = [{"id": "u01", "type": "p", "runs": [{"t": "도형 섞임"}]}]
    decks["zpagemix"]["objects"] = [{"id": "A", "type": "shape", "shape": "rect", "anchor": "u01", "rel": "page", "x": 20, "y": 40, "w": 40, "h": 20, "fill": "#ffffff"},
                                    {"id": "B", "type": "shape", "shape": "rect", "anchor": "u01", "rel": "page", "x": 80, "y": 40, "w": 40, "h": 20, "fill": "#eeeeee"},
                                    {"id": "L", "type": "shape", "shape": "line", "anchor": "u01", "rel": "page", "x": 20, "y": 90, "w": 60, "h": 0},
                                    {"id": "I", "type": "image", "src": "assets/images/t.png", "anchor": "u01", "rel": "page", "x": 100, "y": 90, "w": 30, "h": 15}]
    decks["zsheetshapes"] = {"title": "도형 섞임", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "도형", "cells": {"A1": "도형"}, "drawings": [  # shapemix_test - 시트 도형 여럿(DP-P73)
        {"type": "shape", "id": "s1", "shape": "rect", "at": "B3", "w": 80, "h": 40, "fill": "#FFFFFF", "line": {"c": "#333333", "w": 1}},
        {"type": "shape", "id": "s2", "shape": "rect", "at": "E3", "w": 80, "h": 40, "fill": "#FFFFFF", "line": None},
        {"type": "image", "id": "img", "src": "assets/images/t.png", "at": "H3", "w": 80, "h": 40}]}]}
    decks["zshapeed"] = {"title": "도형 글 편집", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "도형", "cells": {"A1": "a"}, "drawings": [  # shapeed_test - 시트 도형 글 그 자리 편집(PG-129)
        {"type": "shape", "id": "s1", "shape": "rect", "at": "B3", "w": 160, "h": 80, "text": "원래 글"},
        {"type": "shape", "id": "s2", "shape": "rect", "at": "F3", "w": 140, "h": 70, "rot": 30, "text": "돈 도형"},
        {"type": "shape", "id": "ln", "shape": "line", "at": "B12", "w": 120, "h": 0},
        {"type": "shape", "id": "ar", "shape": "arrow", "at": "F12", "w": 120, "h": 40}]}]}
    # gap101_test - 단 사이 틈 클릭(PG-101): 2단(같은 너비 · 단 나누기로 양쪽 같은 높이) → 3단(너비 1:2:1 · 가운데 단이 길다) → 1단
    P_ = lambda i, t: {"id": i, "type": "p", "runs": [{"t": t}]}  # noqa: E731
    decks["zgap101"] = page_doc.new_page("zgap101", "단 사이 틈")
    decks["zgap101"]["page"]["columns"] = {"count": 2, "gap": 16}
    decks["zgap101"]["blocks"] = [P_("a1", "왼쪽 첫 줄"), P_("a2", "왼쪽 둘째 줄"), {"id": "a3", "type": "break", "kind": "column"}, P_("a4", "오른쪽 첫 줄"), P_("a5", "오른쪽 둘째 줄"),
                                  {"id": "s1", "type": "break", "kind": "section", "columns": {"count": 3, "gap": 12, "widths": [1, 2, 1]}},
                                  P_("c1", "왼 단"), {"id": "c2", "type": "break", "kind": "column"}, P_("c3", "가운데 단"), *[P_(f"c3{k}", f"가운데 {k}") for k in range(8)],
                                  {"id": "c4", "type": "break", "kind": "column"}, P_("c5", "오른 단"),
                                  {"id": "s2", "type": "break", "kind": "section", "columns": {"count": 1}}, P_("d1", "한 단 구역 글")]
    decks["zgap101b"] = page_doc.new_page("zgap101b", "나뉜 문단")
    decks["zgap101b"]["page"]["columns"] = {"count": 2, "gap": 16}
    decks["zgap101b"]["blocks"] = [P_("e1", " ".join(f"긴문단{k:03d}" for k in range(700)))]
    decks["zgap101c"] = page_doc.new_page("zgap101c", "표 옆 틈")  # 고른 조각이 표면 그대로 둔다(return) - 그때 커서가 어디로 가는지 info
    decks["zgap101c"]["page"]["columns"] = {"count": 2, "gap": 16}
    decks["zgap101c"]["blocks"] = [{"id": "t1", "type": "table", "cols": [50, 50], "rows": [{"id": f"r{k}", "cells": [{"id": f"x{k}a", "blocks": [P_(f"q{k}a", f"칸 {k}")]}, {"id": f"x{k}b", "blocks": [P_(f"q{k}b", "b")]}]} for k in range(3)]},
                                   {"id": "g2", "type": "break", "kind": "column"}, P_("g3", "오른쪽 글")]
    # colrow101_test - 너비가 다른 단에서 표 행 나눔(PG-101 ②): 머리글 행 + 6행마다 세로 합침(rowspan 2)
    def ctb(tid, n, head=True):
        rows = []
        for k in range(n):
            r = {"id": f"{tid}r{k}", "cells": [{"id": f"{tid}c{k}a", "blocks": [P_(f"{tid}p{k}a", "머리" if head and k == 0 else f"행{k}")]}, {"id": f"{tid}c{k}b", "blocks": [P_(f"{tid}p{k}b", "b")]}]}
            if head and k == 0:
                r["head"] = True
            if k and k % 6 == 0 and k + 1 < n:
                r["cells"][0]["rowspan"] = 2
            if k > 1 and (k - 1) % 6 == 0 and k - 1 > 0:
                r["cells"] = r["cells"][1:]
            rows.append(r)
        return {"id": tid, "type": "table", "cols": [50, 50], "rows": rows}
    for did, ws, pre, n in (("zcr12", [1, 2], [], 70), ("zcr121", [1, 2, 1], [P_("m0", "첫 단 글"), {"id": "m1", "type": "break", "kind": "column"}], 130), ("zcr21", [2, 1], [], 70), ("zcr121a", [1, 2, 1], [], 70)):  # zcr121a = 1:2:1 첫 단 시작 - 뒤 단이 모두 시작 단 이상이라 세 단에 걸쳐 나눔
        decks[did] = page_doc.new_page(did, "단 너비 표 " + did)
        decks[did]["page"]["columns"] = {"count": len(ws), "gap": 10, "widths": ws}
        decks[did]["blocks"] = [*pre, P_("h0", "표 앞"), ctb("tb", n), P_("h9", "표 뒤")]
    decks["zcr12b"] = page_doc.new_page("zcr12b", "단 너비 표 zcr12b")  # 1:2 둘째(넓은) 단 시작 - 다음 쪽 첫 단이 좁아 통째로 쪽 넘김
    decks["zcr12b"]["page"]["columns"] = {"count": 2, "gap": 10, "widths": [1, 2]}
    decks["zcr12b"]["blocks"] = [P_("m0", "첫 단 글"), {"id": "m1", "type": "break", "kind": "column"}, P_("h0", "표 앞"), ctb("tb", 70), P_("h9", "표 뒤")]
    decks["zcrfn"] = page_doc.new_page("zcrfn", "단 너비 표 각주")  # 2:1 넓은 단 시작(통째 길로 되돌림) + 표 앞 · 표 칸 · 표 뒤 각주
    decks["zcrfn"]["page"]["columns"] = {"count": 2, "gap": 10, "widths": [2, 1]}
    tfn = ctb("tb", 70)
    tfn["rows"][30]["cells"][-1]["blocks"] = [{"id": "tbfn", "type": "p", "runs": [{"t": "칸", "fn": "표 칸 각주"}]}]
    decks["zcrfn"]["blocks"] = [{"id": "h0", "type": "p", "runs": [{"t": "표 앞"}, {"t": "글", "fn": "앞 각주"}]}, tfn, {"id": "h9", "type": "p", "runs": [{"t": "표 뒤"}, {"t": "글", "fn": "뒤 각주"}]}]
    decks["zcrlong"] = page_doc.new_page("zcrlong", "긴 다단 문서")  # 쪽 나눔 시간 재기 - 2단(1:2) · 긴 문단(5개마다 각주) · 10문단마다 표 · 쪽 10 넘음
    decks["zcrlong"]["page"]["columns"] = {"count": 2, "gap": 10, "widths": [1, 2]}
    lb = []
    for k in range(120):
        lb.append({"id": f"L{k}", "type": "p", "runs": [{"t": f"{k}번 문단 " + "긴 글을 여러 줄로 채우는 본문입니다. " * 6}] + ([{"t": "주", "fn": f"각주 {k}"}] if k % 5 == 0 else [])})
        if k % 10 == 9:
            lb.append(ctb(f"T{k}", 14))
    decks["zcrlong"]["blocks"] = lb
    decks["zcr21h"] = page_doc.new_page("zcr21h", "단 너비 표 zcr21h")  # 2:1 넓은 단 머리에서 넘침 - 통째(넘친 채)
    decks["zcr21h"]["page"]["columns"] = {"count": 2, "gap": 10, "widths": [2, 1]}
    decks["zcr21h"]["blocks"] = [ctb("tb", 70), P_("h9", "표 뒤")]
    decks["zcr12c"] = page_doc.new_page("zcr12c", "단 너비 표 zcr12c")  # 1:2 좁은 단에서 첫 행(긴 칸)도 안 들어가 넓은 단으로 - 통째
    decks["zcr12c"]["page"]["columns"] = {"count": 2, "gap": 10, "widths": [1, 2]}
    tbig = ctb("tb", 6, False)
    tbig["rows"][0]["cells"][0]["blocks"] = [P_("tbbig", " ".join(f"긴칸{k:03d}" for k in range(120)))]
    decks["zcr12c"]["blocks"] = [*[P_(f"h{k}", f"앞 글 {k}") for k in range(12)], tbig, P_("h99", "표 뒤")]
    decks["zcrsmall"] = page_doc.new_page("zcrsmall", "안 넘치는 표")
    decks["zcrsmall"]["page"]["columns"] = {"count": 2, "gap": 10, "widths": [1, 2]}
    decks["zcrsmall"]["blocks"] = [P_("k0", "왼 단"), ctb("ta", 4, False), {"id": "k1", "type": "break", "kind": "column"}, ctb("tw", 4, False), P_("k2", "오른 단")]
    # 돌린 그림의 글 비켜 가기(PG-129 · 3994c3b - rotwrap_test): 문단마다 옆으로 흐름(square) 그림 하나 - 0° · 45°(100×10 = 외접 상자가 원래보다 좁음) · 90°(30×20 → 20×30) · 오른쪽 30°
    decks["zrotwrap"] = page_doc.new_page("zrotwrap", "돌린 그림 비켜 가기")
    _rw = "돌린 그림 옆으로 글이 흐르는지 보는 긴 본문입니다. " * 9
    decks["zrotwrap"]["blocks"] = [P_(f"r{k}", f"{k}번 " + _rw) for k in range(5)]
    decks["zrotwrap"]["objects"] = [{"id": f"g{k}", "type": "image", "src": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "anchor": f"r{k}", "rel": "para", "wrap": "square", "x": 0, "y": 2, **o}
                                    for k, o in enumerate([{"w": 30, "h": 20}, {"w": 100, "h": 10, "rot": 45}, {"w": 30, "h": 20, "rot": 90}, {"w": 40, "h": 10, "rot": 30, "side": "right"}, {"w": 30, "h": 20, "rot": 180}])]
    decks["zzcmpage"] = page_doc.new_page("zzcmpage", "공용 동작 페이지")
    decks["zzcmpage"]["blocks"] = [{"id": "b01", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "b02", "type": "p", "runs": [{"t": "둘째 문단"}]}, {"id": "b03", "type": "p", "runs": [{"t": "셋째 문단"}]}]
    # guardedit_test - 글 고치는 사이 병합 저장(4aefc50 endEdit) · 페이지 조합 중 다시 읽기 미룸(5fa4533)
    decks["zguardedit"] = {"title": "편집 중 병합", "slides": [{"id": "s1", "elements": [
        {"id": "e01", "type": "text", "x": 80, "y": 80, "w": 600, "h": 80, "text": "원래 글", "size": 28},
        {"id": "e02", "type": "text", "x": 80, "y": 260, "w": 600, "h": 80, "text": "둘째 글", "size": 28}]}]}
    decks["zguardpage"] = page_doc.new_page("zguardpage", "조합 중 다시 읽기")
    decks["zguardpage"]["blocks"] = [{"id": "b01", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "b02", "type": "p", "runs": [{"t": "둘째 문단"}]}]
    # guardreq_test - 요청 전 저장 · 페이지 '밖의 것 다시 읽기' 뒤 Ctrl+Z(fa5801b)
    decks["zguardreq"] = {"title": "요청 전 저장", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "text", "x": 80, "y": 80, "w": 600, "h": 80, "text": "원래 글", "size": 28}]}]}
    decks["zguardreq2"] = {"title": "밖의 것 다시 읽기", "slides": [{"id": "s1", "elements": [{"id": "e01", "type": "text", "x": 80, "y": 80, "w": 600, "h": 80, "text": "원래 글", "size": 28}]}]}
    decks["zguardsheet"] = {"title": "밖의 것 다시 읽기", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"A2": 1}}]}
    decks["zguardpage2"] = page_doc.new_page("zguardpage2", "밖의 것 다시 읽기")
    decks["zguardpage2"]["blocks"] = [{"id": "b01", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "b02", "type": "p", "runs": [{"t": "둘째 문단"}]}]
    # proposal_page_ui_test - 페이지 제안 블록 단위(PG-081 · 45ed695): 요청 패널에 블록마다 제안 줄 · [고른 것 받기]
    decks["zproppage"] = page_doc.new_page("zproppage", "페이지 제안")
    decks["zproppage"]["blocks"] = [{"id": f"b{k}", "type": "p", "runs": [{"t": t}]} for k, t in enumerate(["하나", "둘", "셋", "넷"], 1)]
    # tblmerge_test - 슬라이드 표 병합(PG-134 2단계 · ba87668) · 셀 복사(77c35cd): T = 렌더 표 3×3 (1,1)-(2,2) 합침 · O = 표 객체 같은 꼴
    decks["ztblmerge"] = {"title": "표 병합", "slides": [{"id": "s1", "elements": [
        {"id": "T", "type": "table", "x": 40, "y": 60, "w": 380, "h": 180, "rows": [[f"{'abc'[c]}{r + 1}" for c in range(3)] for r in range(3)], "merge": [[1, 1, 2, 2]]},
        {"id": "O", "type": "table-obj", "x": 520, "y": 60, "w": 380, "h": 180, "cols": [{"w": 1}] * 3,
         "rows": [{"cells": ["a1", "b1", "c1"]}, {"cells": ["a2", {"v": "b2", "span": [2, 2]}, "c2"]}, {"cells": ["a3", "b3", "c3"]}]}]}]}
    decks["zcolortest"] = {"title": "글자별 색", "slides": [{"id": "s1", "elements": [  # textcolor_test - 글자별 색 · 공용 색 고르기 창(ea0091e · 92a0d30)
        {"id": "e01", "type": "text", "x": 60, "y": 40, "w": 700, "h": 60, "text": "가나다라마바사", "size": 28},
        {"id": "e02", "type": "rect", "x": 60, "y": 140, "w": 300, "h": 100, "text": "도형글", "fill": "surface-container"},
        {"id": "e03", "type": "table", "x": 420, "y": 140, "w": 500, "h": 100, "rows": [["칸글", "b"], ["c", "d"]], "colW": [1, 1], "size": 16},
        {"id": "e04", "type": "text", "x": 60, "y": 300, "w": 600, "h": 50, "text": "요소 색", "size": 24},
        {"id": "e05", "type": "rect", "x": 700, "y": 300, "w": 200, "h": 80, "fill": {"gradient": {"angle": 0, "stops": ["#DCE3F0", "#0B4A9E"]}}}]}]}  # 속성 탭 [색…] - 그라데이션 채우기(객체 값)
    # ctxover_test - 고른 요소 위 덮개 층(#ov 경계 손잡이 · 크기 손잡이) 우클릭 메뉴(7c7e933) · 행 높이 고르게(980d34a)
    decks["zctxover"] = {"title": "덮개 층 우클릭", "slides": [{"id": "s1", "elements": [
        {"id": "T", "type": "table", "x": 560, "y": 60, "w": 600, "h": 180, "rows": [["a1", "b1", "c1"], ["a2", "b2", "c2"], ["a3", "b3", "c3"]], "colW": [1, 2, 3], "rowH": [44, 60, 76], "size": 16},
        {"id": "e01", "type": "text", "x": 80, "y": 360, "w": 400, "h": 120, "text": "글 상자", "size": 28}]}]}
    # sheetmix_test - 시트 셀 범위 속성 '섞임'(6902c86 · DP-P69): A1 굵게 · B1 보통 / A2 채우기 · B2 없음 / A3:B3 합친 칸
    decks["zsheetmix"] = {"title": "섞임", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "섞임", "merges": ["A3:B3"], "cells": {
        "A1": {"v": "굵게", "b": True}, "B1": "보통", "A2": {"v": 1, "fill": "#FFFF00"}, "B2": 2, "A3": "합친 칸"}}]}
    # proposal_touched_ui_test - 제안 받기 전 '그 사이 바뀜' 표시(82e3314): 제안 e1·e2 수정 뒤 사람이 e1 저장 → 장 줄·e1 줄에 표시
    decks["zproptouch"] = {"title": "그 사이 바뀜", "slides": [{"id": "s1", "elements": [
        {"id": "e1", "type": "text", "x": 60, "y": 60, "w": 400, "h": 80, "text": "가", "size": 24},
        {"id": "e2", "type": "text", "x": 60, "y": 200, "w": 400, "h": 80, "text": "나", "size": 24}]}]}
    (WS / "decks").mkdir(parents=True, exist_ok=True)
    for k, v in decks.items():
        (WS / "decks" / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
        (WS / "decks" / f"{k}.requests.json").unlink(missing_ok=True)


DECK_REF = re.compile(r"deck=([a-z][a-z0-9]+)|#([a-z][a-z0-9]+)/\d|/api/[a-z]+/([a-z][a-z0-9]+)")


def decks_of(text):
    """시나리오가 가리키는 덱 id(편집기 #덱/장 · 시트 ?deck= · /api/…/덱)."""
    return {a or b or c for a, b, c in DECK_REF.findall(text)}


def report(lane, out, err):
    """smoke.js 출력(## RESULT 줄로 나뉨)을 시나리오별 OK/FAIL 로."""
    buf, seen = [], set()
    for l in out.splitlines():
        if l.startswith("## RESULT "):
            name, verdict = l.split()[2], l.split()[3]
            seen.add(name)
            print(f"-- {name} ({l.split()[-1]})")
            for b in buf:
                print("  " + (b if b.startswith("FAIL") or "(덤프)" in b or "→ D {" in b else b[:160]))  # 실패 줄·덤프 단계는 그대로(잘리지 않게)
            check(f"시나리오 {Path(name).stem}", verdict == "OK", "\n".join(b for b in buf if b.startswith("FAIL"))[-400:])
            buf = []
        elif l.startswith(("OK", "FAIL", "==", "DIALOG", "SLOW")):  # DIALOG = 브라우저 기본 창이 뜸(smoke.js · 멈춤 원인)
            buf.append(l)
    for sc in lane:
        if sc.name not in seen:  # 실행기가 도중에 죽었다
            check(f"시나리오 {sc.stem}", False, (err or out)[-400:])


def main():
    fixture()
    if srvwait.port_busy(PORT):  # 남은 옛 서버에 붙어 돌지 않게(2026-12-08)
        check("작업 공간 서버 시작", False, f"시험 포트 {PORT} 가 이미 쓰임 - 남은 서버(python studio/tests/test_cleanup.py --dry-run)")
        return
    srv = subprocess.Popen([sys.executable, str(STUDIO / "server.py"), "--workspace", str(WS), "--port", str(PORT)], env=ENV, cwd=str(WS), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ok, why = srvwait.wait_up(srv, f"http://127.0.0.1:{PORT}/api/decks")
        if not ok:
            check("작업 공간 서버 시작", False, why)
            return
        # 갈래마다 smoke.js 하나(Chrome 한 번, 시나리오마다 새 브라우저 컨텍스트). 시트 덱(z…)만 쓰는 갈래와 슬라이드 덱만 쓰는 갈래는 동시에,
        # 둘 다 쓰는 시나리오는 그 뒤에 혼자 - 같은 덱을 두 시나리오가 동시에 고치지 않게(205초 → 157초)
        lanes = {"sheet": [], "slide": [], "both": []}
        for sc in sorted((HERE / "scenarios").glob("*.json")):
            z = {d.startswith("z") for d in decks_of(sc.read_text(encoding="utf-8"))}
            lanes["both" if z == {True, False} else "sheet" if z == {True} else "slide"].append(sc)
        # NEXA_TEST_LANES=1 - 갈래를 동시에 돌리지 않고 차례로(메모리 · 부하가 큰 PC 에서 시간 초과로 흔들릴 때 · 시나리오 · 기대값 · 시간 상한은 그대로). 기본은 동시
        waves = (("sheet",), ("slide",), ("both",)) if os.environ.get("NEXA_TEST_LANES") == "1" else (("sheet", "slide"), ("both",))
        for wave in waves:
            procs = [(lanes[k], subprocess.Popen(["node", str(HERE / "smoke.js"), *map(str, lanes[k])], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                                  text=True, encoding="utf-8", errors="replace", cwd=str(HERE))) for k in wave if lanes[k]]
            # 갈래들의 출력을 동시에 읽는다 - 앞 갈래의 communicate() 를 기다리는 동안 뒤 갈래의 stdout 파이프가 차면 node 의 console.log 가
            #   막혀 그 갈래가 통째로 선다(앞 갈래가 끝날 때까지). 출력이 늘어 ftbh 가 '창 크기 되돌림' 앞에서 240초 상한에 걸리던 원인(0.25.136 · 시각표로 확인)
            with ThreadPoolExecutor(max_workers=max(1, len(procs))) as pool:
                outs = list(pool.map(lambda lp: lp[1].communicate(), procs))
            for (lane, _p), (out, err) in zip(procs, outs):
                report(lane, out or "", err or "")
    finally:
        srv.terminate()
        try:
            srv.wait(5)
        except subprocess.TimeoutExpired:
            srv.kill()
    print("\n실패:", FAILS or "없음")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
