# -*- coding: utf-8 -*-
"""render.js(JS) 와 common.py(Python) 가 같은 결과를 내는지 확인 (검증 도구, node 필요).

    python3 studio/check_parity.py [ch00 …]

비교 대상: 덱의 모든 code 요소 줄 하이라이트(codeLines) · 모든 요소의 인라인 강조(runs) · plan 강조 · 표 격자(tableGrid) · 글머리 행(bulletRows, 균등 간격 포함)
  · 채우기(fillSpec) · 선·테두리 색(colorAlpha - stroke·선 color 의 #RRGGBBAA · 표 칸 채움의 #RRGGBBAA PG-194) · 도형 글 영역(shapeRect ↔ shape_text_rect, 모든 도형 종류)
  · 글꼴 이름 정리(fontFace ↔ font_face) · 표 칸 맞닿은 변 해소(tableEdges ↔ table_edges) · 문단 서식(paraSpec ↔ para_spec) · 슬라이드 배경(bgSpec ↔ bg_spec).
"""
import json
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ARROW_SIZES, ARROW_TYPES, LINE_DASHES, DECKS, LANGS, STUDIO, bullet_rows, level_hangs, para_spec, bg_spec, font_face, num_hang, code_lines, color_alpha, fill_spec, obj_to_table, resolve_tokens, plan_runs, runs, shape_text_rect, table_edges, table_grid, table_to_obj  # noqa: E402

SAMPLES = [
    {"type": "code", "lang": "python", "text": "def f(x):\n    # 주석\n    return x * 2 + 'a'  # 끝\n"},
    {"type": "code", "lang": "sql", "text": "WITH t AS (SELECT a.id AS k FROM tab a JOIN tab2 b ON b.id = a.id)\nSELECT t.k, COUNT(*) cnt\nFROM t\nWHERE t.k > 10 AND x = 'it''s' -- c\n/* 여러\n 줄 */ AND y = :b1;"},
]
# 글머리 행 예제 - 기본 간격 · 균등 간격(spread, pad·두 줄 항목·하위 항목 포함) · 행 하나(spread 무시)
BULLET_SAMPLES = [
    {"type": "bullets", "h": 330, "items": ["가", {"text": "나", "sub": ["나-1", "나-2"]}, "다"]},
    {"type": "bullets", "h": 400, "size": 20, "subSize": 17, "lineHeight": 1.55, "spread": True, "pad": [10, 0, 6, 0],
     "items": ["가\n두 줄", {"text": "나", "sub": ["나-1"]}, "다", "라"]},
    {"type": "bullets", "h": 200, "spread": True, "gap": 20, "items": ["하나"]},
    # 번호 자동 감지 - 1. · 2) · (3) · a. · B) · ⑤ · 가. 는 번호 글머리, 2024.(연도)·1.5배(공백 없음)·autoNum:false 는 그대로
    {"type": "bullets", "h": 400, "items": ["1. 첫째", {"text": "2) 둘째", "sub": ["a. 하나", "(3) 둘", "B) 셋"]}, "⑤ 다섯째", "가. 여섯째", "2024. 매출", "1.5배 성장", "10. 열째"]},
    {"type": "bullets", "h": 200, "autoNum": False, "items": ["1. 그대로"], "spread": True},
    # 글머리 기호 감지 - * - + · • ■ ▶ ✓ 는 그 기호가 글머리(공백 없는 •도), "a-b" "*강조*" 는 아님
    {"type": "bullets", "h": 400, "items": ["* 별표", "- 붙임표", "+ 더하기", "· 가운뎃점", "•공백 없는 점", {"text": "■ 네모", "sub": ["▶ 화살", "✓ 확인"]}, "a-b 는 아님", "**굵게** 는 아님"]},
    # 글머리 종류(marker·subMarker) - 번호 매기기(순번, 하위는 상위마다 1부터)·기호·없음, 글 앞에 적은 번호가 우선
    {"type": "bullets", "h": 400, "marker": "1.", "subMarker": "a)", "items": ["첫째", {"text": "둘째", "sub": ["하나", "둘"]}, {"text": "셋째", "sub": ["다시 하나"]}, "7) 적은 번호 우선"]},
    {"type": "bullets", "h": 300, "marker": "①", "subMarker": "none", "items": [{"text": "원", "sub": ["글머리 없음"]}, "둘"]},
    {"type": "bullets", "h": 300, "marker": "가.", "subMarker": "▸", "items": [{"text": "한글", "sub": ["기호"]}, "둘", "셋"]},
    {"type": "bullets", "h": 300, "marker": "■", "items": ["네모", "네모"]},
    # 로마 숫자 - marker/subMarker 로 고른 i. · I. · i) · I)(시작 값 포함) · 글 앞 자동 감지는 목록 전체를 보고(I. II. III. = 로마 · I. J. = 알파벳 · 한 글자만 = 알파벳 · CV. = 낱말)
    {"type": "bullets", "h": 400, "marker": "I.", "subMarker": "i)", "start": 3, "items": [{"text": "셋", "sub": ["하나", "둘", "셋", "넷"]}, "넷", "다섯", "여섯", "일곱"]},
    {"type": "bullets", "h": 300, "marker": "i.", "subMarker": "I)", "items": [{"text": "a", "sub": ["b", "c"]}, "d"]},
    {"type": "bullets", "h": 300, "items": ["I. 로마 하나", "II. 로마 둘", "III. 로마 셋", "IV. 넷", "IX. 아홉"]},
    {"type": "bullets", "h": 300, "items": ["I. 알파벳", "J. 다음"]},
    # 항목 글머리 없음({text, bullet: false}) - 그 항목은 buNone · 뒤 번호는 1부터 다시(start 도 빠짐) · 하위에서도 · 글 앞 번호는 감지하지 않음
    {"type": "bullets", "h": 400, "marker": "1.", "start": 3, "items": ["앞", "둘", {"text": "1. 번호 없음", "bullet": False}, "뒤", {"text": "하위", "sub": ["a", {"text": "끊김", "bullet": False}, "b"]}]},
    {"type": "bullets", "h": 300, "items": ["기호", {"text": "없음", "bullet": False}, "기호"]},
    {"type": "bullets", "h": 300, "items": [{"text": "i) 소문자", "sub": ["ii) 하위 목록은 따로", "v) 하위 v"]}, "v) 로마 다섯", "ii) 둘", "CV. 낱말", "I. 꼴이 다른 한 글자", "x. 알파벳"]},
    # 글머리 3~5단계(sub 안의 {text, sub}) - 수준별 순번 · 6단계 이상은 5단계로 · 뒤 간격(다음 행이 하위면 subGap) · 1단계 subMarker 는 2단계 이상에 안 감
    {"type": "bullets", "h": 400, "marker": "1.", "subMarker": "a)", "items": [{"text": "하나", "sub": [{"text": "가", "sub": ["셋째", {"text": "셋째2", "sub": [{"text": "넷째", "sub": ["다섯째", {"text": "다섯", "sub": ["여섯→다섯"]}]}]}]}, "나"]}, "둘"]},
    {"type": "bullets", "h": 500, "spread": True, "spaceBefore": 6, "items": [{"text": "a", "sub": [{"text": "b", "sub": ["c"]}]}, "d\n두 줄"]},
    # 번호 시작 값(start) - 항목 수준만 · 하위는 1부터 · 글 앞 번호 우선 · 1 이하 · 숫자 아닌 값은 무시
    {"type": "bullets", "h": 300, "marker": "1.", "subMarker": "a.", "start": 5, "items": ["다섯", {"text": "여섯", "sub": ["a", "b"]}, "2) 적은 번호", "여덟"]},
    {"type": "bullets", "h": 300, "marker": "①", "start": "3", "items": ["셋", "넷"]},
    {"type": "bullets", "h": 300, "marker": "A.", "start": 0, "items": ["가"]},
    {"type": "bullets", "h": 300, "marker": "가.", "start": "x", "items": ["가"]},
]
# 슬라이드 배경(bgSpec ↔ bg_spec) - 글자(토큰 · #hex · 빈 값) · 단색+투명도 · 그라데이션 · 그림(앞뒤 빈칸) · 빈 그림 · 잘못된 값
BG_SAMPLES = ["surface", "primary", "#123456", "#12345678", "", None, {"color": "primary", "alpha": 0.5}, {"gradient": {"angle": 90, "stops": ["surface", "primary"]}},
              {"gradient": {"angle": 45, "stops": [[0, "#FFFFFF"], [1, "#000000", 0.5]]}}, {"image": " assets/images/bg.png "}, {"image": ""}, {"image": 3}, [1], 5, True]
# 문단 서식(paraSpec ↔ para_spec) - 앞 · 뒤 간격 · 왼쪽 · 첫 줄(내어쓰기는 왼쪽보다 못 감) · 음수 · 글 · 잘못된 값
PARA_SAMPLES = [
    {}, {"spaceBefore": 6, "spaceAfter": 12.345}, {"indentLeft": 24, "indentFirst": -24}, {"indentLeft": 10, "indentFirst": -30}, {"indentFirst": 18},
    {"spaceBefore": -5, "indentLeft": -3, "indentFirst": -4}, {"spaceBefore": "8px", "spaceAfter": " 4.5", "indentLeft": "x", "indentFirst": True},
    {"spaceBefore": None, "spaceAfter": [], "indentLeft": 1e3, "indentFirst": 0.005}, {"spaceAfter": 2.675},
]
# 표 글꼴 역할 예제 - font(본문 셀 기본) · colFont(열별, 빈 값은 font, "code" 는 mono, 모르는 값은 body) · 머리 행은 본문 · header 없는 표
TABLE_SAMPLES = [
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 120, "rows": [["a", "b", "c", "d"], ["1", "2", "3", "4"]], "font": "mono", "colFont": ["body", "", "code", "x"]},
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 120, "rows": [["a", "b"], ["1", "2"]], "font": "heading", "header": False},
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 120, "rows": [["a", "b"], ["1", "2"]], "colFont": None},
    # 셀별 채움·테두리·격자(0.22.12) - cellFill(행 전체·한 칸·잘못된 좌표) · borders(변 조합·색·두께, 열 전체) · gridLines
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]], "cellFill": [[1, None, "s1"], [2, 2, "#FF0000"], ["x", 0, "s2"], [0, 9, "s3"]],
     "borders": [[2, "*", "T", "primary", 2], [None, 1, "lr"], [1, 1, "B"], [None, None, "Q"]]},
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 120, "rows": [["a", "b"], ["1", "2"]], "gridLines": True, "borders": [[1, 0, "B", "s1", 3]], "header": False},
    # 칸 채움 투명도(PG-194) - cellFill · headFill · 표 객체 칸 fill 의 "#RRGGBBAA"(불투명 FF · 완전 투명 00 · 소문자) - 화면 = rgba(strokeCss) · PPTX = a:alpha
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 120, "rows": [["a", "b", "c"], ["1", "2", "3"]], "headFill": "#002F7B80", "cellFill": [[1, 0, "#FF000040"], [1, 1, "#00ff00ff"], [1, 2, "#0000FF00"]]},
    {"type": "table-obj", "x": 0, "y": 0, "w": 300, "h": 100, "style": {"headFill": "#abcdef80"}, "rows": [{"header": True, "cells": ["a", {"v": "b", "fill": "#11223399"}]}, [{"v": "1", "fill": "primary"}, "2"]]},
    # 칸 선 종류(PG-134 ④) - borders 여섯째 자리 dash · dot(굵기 · 색 섞어) · "solid" · 모르는 값 · null = 실선(두 자리 그대로) · 뒤 항목이 앞 종류를 덮음
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]], "gridLines": True,
     "borders": [[0, None, "B", "primary", 2, "dash"], [1, 1, "TBLR", "#FF0000", 1.5, "dot"], [2, 0, "R", "s1", 3, "solid"], [2, 1, "L", "", 1, "wavy"], [2, 2, "T", None, None, None], [1, 1, "L", "s2", 1]]},
    {"type": "table-obj", "x": 0, "y": 0, "w": 300, "h": 100, "rows": [[{"v": "a", "bd": {"T": ["primary", 2, "dash"], "B": ["s1", 1]}}, "b"], ["1", {"v": "2", "bd": {"L": ["#00FF00", 3, "dot"]}}]],
     "borders": [[0, 1, "B", "s2", 2, "dot"]]},
    # 합친 칸 + 덮인 칸 테두리(PG-191) - 칸 값이 같아야 resolve_edges 가 화면(원점 칸 하나로 그림)과 같은 바깥 변을 쓴다
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 120, "header": False, "rows": [["a", "b", "c"], ["1", "2", "3"]], "merge": [[0, 0, 1, 2]],
     "borders": [[0, 0, "R", "#FF0000", 3], [0, 1, "B", "#0000FF", 3]]},
    {"type": "table-obj", "x": 0, "y": 0, "w": 300, "h": 100, "style": {"gridLines": True}, "rows": [[{"v": "a", "span": [2, 1], "bd": {"R": ["#FF0000", 3, "dash"]}}, "b"], ["", "2"]],
     "borders": [[1, 0, "B", "#0000FF", 3]]},
    # 표 객체(table-obj, 0.22.17) - 셀 > 행 > 열 > style 우선순위 · span 병합 · 배열 행 · 머리 행 지정 · 덧씌우기 겸용
    {"type": "table-obj", "x": 0, "y": 0, "w": 600, "h": 200, "cols": [{"w": 2, "font": "mono", "align": "right"}, {"w": 1}, 1],
     "style": {"headFill": "s1", "size": 14, "font": "heading", "color": "on-surface-variant", "gridLines": True},
     "rows": [{"header": True, "h": 1, "cells": ["항목", {"v": "값", "align": "center"}, "비고"]},
              ["매출", "10", {"v": "주", "italic": True, "size": 11}],
              {"h": 2, "fill": "surface-container", "bold": True, "valign": "bottom", "cells": [{"v": "합계", "color": "primary", "bd": {"T": ["primary", 2]}, "pad": [2, 4, 2, 4]}, {"v": "15", "span": [1, 2]}, ""]}],
     "cellFill": [[1, 1, "s2"]], "borders": [[None, 0, "LR"]]},
    {"type": "table-obj", "x": 0, "y": 0, "w": 300, "h": 100, "rows": [["a", "b"], ["1", "2"]], "style": {"header": False}},
    # 글꼴 이름(face) - 요소 face 는 머리 행까지 모든 칸 · 역할(font)은 그대로("x" → body) · 잘못된 face 는 없는 것
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 120, "rows": [["a", "b", "c", "d"], ["1", "2", "3", "4"]], "font": "mono", "colFont": ["body", "", "code", "x"], "face": "  나눔고딕 "},
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 120, "rows": [["a", "b"], ["1", "2"]], "face": "Bad'Name"},
    # 표 객체 face 우선순위 - 칸 > 행 > 열 > style > 요소 · 잘못된 칸 face 는 다음 단계로 넘어간다
    {"type": "table-obj", "x": 0, "y": 0, "w": 600, "h": 200, "face": "요소체", "cols": [{"w": 1, "face": "열체"}, {"w": 1}, {"w": 1, "font": "mono"}],
     "style": {"face": "스타일체", "font": "heading"},
     "rows": [{"header": True, "cells": ["가", "나", {"v": "다", "face": "칸체"}]},
              {"face": "행체", "cells": ["1", {"v": "2", "face": "x;y"}, {"v": "3", "face": "칸체2", "font": "code"}]},
              ["4", "5", {"v": "6", "face": ""}]]},
    {"type": "table-obj", "x": 0, "y": 0, "w": 300, "h": 100, "face": "요소체", "rows": [["a", {"v": "b", "face": 7}], ["1", "2"]]},
    # 맞닿은 변 해소(resolveEdges ↔ resolve_edges) - ① 명시 > 기본·없음 ② 굵은 쪽 ③ 같으면 위·왼쪽 ④ 둘 다 기본이면 그대로
    # 위·왼쪽만 명시(아래·오른쪽 이웃이 기본 rule·없음)
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]], "borders": [[1, 1, "TL", "#FF0000", 2]]},
    # 두 칸이 다른 값(굵은 쪽) · 굵기 같음(위·왼쪽) · 종류 섞음
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "header": False, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]],
     "borders": [[0, 0, "B", "#FF0000", 1], [1, 0, "T", "#0000FF", 3], [0, 1, "R", "#00FF00", 2], [0, 2, "L", "#0000FF", 1], [1, 1, "B", "#FF0000", 2, "dash"], [2, 1, "T", "#0000FF", 2]]},
    # 기본 rule 과 겹침(본문 행 아래 rule ↔ 아래 칸 T) · 머리 행 아래(머리 B 없음 ↔ 본문 T)
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]], "borders": [[2, 0, "T", "primary", 1], [1, None, "T", "#FF0000", 2]]},
    # 격자(표 기본 선)와 같은 굵기의 명시 선 - 명시가 이긴다 · 격자끼리는 그대로
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "gridLines": True, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]], "borders": [[1, 1, "TL", "#FF0000", 1], [2, 2, "B", "#0000FF", 1]]},
    # 2×2 병합 바깥 변(아래 토막마다 다른 이웃) · 1×3 · 3×1
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "header": False, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]], "merge": [[0, 0, 2, 2]],
     "borders": [[0, 0, "TBLR", "#FF0000", 2], [2, 0, "T", "#0000FF", 3], [0, 2, "L", "#00FF00", 1], [1, 1, "B", "#999999", 5]]},
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]], "merge": [[1, 0, 1, 3]],
     "borders": [[0, 1, "B", "#FF0000", 3], [1, 0, "T", "#0000FF", 1], [2, None, "T", "#00FF00", 2]]},
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "header": False, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]], "merge": [[0, 1, 3, 1]],
     "borders": [[1, 0, "R", "#FF0000", 2], [0, 1, "L", "#0000FF", 2], [None, 2, "L", "#00FF00", 1]]},
    # 표 객체 - 칸 bd · 격자 · span 2×2 · 덧씌우기
    {"type": "table-obj", "x": 0, "y": 0, "w": 400, "h": 160, "style": {"gridLines": True},
     "rows": [[{"v": "a", "bd": {"B": ["#FF0000", 2]}}, {"v": "b", "bd": {"L": ["#0000FF", 2]}}, "c"], [{"v": "1", "bd": {"T": ["#00FF00", 3]}}, {"v": "2", "span": [2, 2], "bd": {"T": ["#FF00FF", 1], "R": ["#00FFFF", 2, "dot"]}}, ""], ["4", "", ""]],
     "borders": [[2, 0, "R", "#123456", 1]]},
    # 굵기 0 = '없음'(명시) - 기본 rule 을 이김 · 맞은편 선이 이김 · 둘 다 0 · 격자를 이김 · 표 객체 bd [색, 0]
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 180, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]],
     "borders": [[1, 0, "B", "#FF0000", 0], [1, 1, "B", "#FF0000", 0], [2, 1, "T", "#0000FF", 2], [1, 2, "B", "", 0], [2, 2, "T", "#00FF00", 0]]},
    {"type": "table", "x": 0, "y": 0, "w": 600, "h": 120, "gridLines": True, "rows": [["a", "b"], ["1", "2"]], "borders": [[1, 1, "TL", "#FF0000", 0]]},
    {"type": "table-obj", "x": 0, "y": 0, "w": 300, "h": 100, "rows": [[{"v": "a", "bd": {"B": ["#FF0000", 0]}}, "b"], ["1", {"v": "2", "bd": {"T": ["#000000", 0], "L": ["#000000", 0]}}]]},
    # 격자 켠 표 객체 + 칸 bd 네 변(굵기 0 포함) - 칸 bd 가 격자에 덮이지 않는다 · borders 덧씌우기는 가장 위
    {"type": "table-obj", "x": 0, "y": 0, "w": 300, "h": 150, "style": {"gridLines": True},
     "rows": [[{"v": "a", "bd": {"T": ["#FF0000", 2], "B": ["#FF0000", 3], "L": ["#FF0000", 2], "R": ["#00FF00", 0]}}, "b", "c"],
              ["1", {"v": "2", "bd": {"B": ["#0000FF", 2, "dash"], "R": ["#0000FF", 1]}}, "3"], ["4", "5", {"v": "6", "bd": {"B": ["#000000", 0], "R": ["#000000", 0]}}]],
     "borders": [[1, 1, "R", "#FF00FF", 4]]},
]
# 변환 왕복 예제 - table → table-obj → table (common.table_to_obj·obj_to_table ↔ render.tableToObj·objToTable)
CONV_SAMPLES = [
    {"type": "table", "id": "t1", "x": 0, "y": 0, "w": 600, "h": 180, "rows": [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]], "colW": [2, 1, 1], "colFont": ["", "mono", ""], "align": ["", "right", ""], "rowH": [1, 1, 2],
     "cellFill": [[2, None, "s1"], [1, 2, "#FF0000"]], "merge": [[1, 0, 1, 2]], "headFill": "primary", "size": 15, "borders": [[2, "*", "T", "primary", 2]]},
    {"type": "table", "id": "t2", "x": 0, "y": 0, "w": 300, "h": 100, "rows": [["a", "b"], ["1", "2"]], "header": False},
    {"type": "table", "id": "t3", "x": 0, "y": 0, "w": 300, "h": 100, "rows": [["a", "b"], ["1", "2"]], "font": "x", "face": "나눔고딕"},
]
# 인라인 표기 예제(PG-183) - 비ASCII 낱말 글자에 붙은 기울임(화면 = 기준) · 막은 글자(별 뒤 U+200A · U+200B) · 표기 생성이 넣는 U+200B · 색 토큰 글자 · 겹친 표기
INLINE_SAMPLES = [
    "*강조*입니다", "가*x*나", "한글 *기울임*은 조사", "café*x* · １*２*３ · *Ü*ber", "a *\u200ab*\u200a c · 끝*\u200a",
    "**a**\u200b*b*\u200bc", "**a***b*", "가\u200b*x*\u200b나 \u200b*x*\u200b*\u200a\u200b*y*\u200b",
    "[[빨강|글]] [[s1|글]]", "[[#C00000|글]] [[#c00000,bg:#FFF59D|둘]]", "[[bg:형광|글]] [[bg:s2|형광]]", "==a== ==b==c =\u200b=d=\u200b=",
    "x^{2} H_{2}O ^\u200b{3} _\u200b{4}", "[[link:https://example.com/a?b=1|링크]] [[link:#3|3장]] [\u200b[link:#3|막음]\u200b]",
    "__a_\u200b__ ~~취소~~ ~\u200b~글~\u200b~", "{\u200bpage} 쪽 {page} a_\u200b{page}", "**[[s1|\u200b*굵은 기울임 색*\u200b]]**",
    "*a* *가* 가*a*", "_*b*_ *_c_*",
    # 글자 단위 크기(feat/slide-para) - 크기만 · 색 · 색+형광 · 형광 · 소수 · 겹침 · 4자리 · 빈 값(글자 그대로) · 토큰 sz 는 색
    "[[sz:24|큰]] 보통 [[s1,sz:14.67|색 작은]] [[#C00000,bg:#FFF59D,sz:30|셋]]", "[[bg:s2,sz:12.5|형광]] **[[sz:28|굵은 ^{위}]]** [[sz:1000|x]] [[sz:|y]] [[sz|토큰]]",
]
# 글꼴 이름(face) 정리 - 앞뒤 빈칸(공백 · NBSP · 전각) 떼기 · 64자 경계 · 금지 글자(따옴표 · 역슬래시 · ;{}<> · 제어 문자) · 문자열 아님 · 이모지(길이 셈)
FACE_SAMPLES = ["Arial", " 맑은 고딕 ", "\u00a0Noto Sans KR\u3000", "", "   ", "a" * 64, "a" * 65, "가" * 64, "😀" * 64, "😀" * 33 + "a" * 32,
                "Bad'Q", 'Bad"Q', "Bad\\B", "a;b", "a{b", "a}b", "a<b", "a>b", "tab\there", "nl\nhere", "del\x7f", "\tArial", "Font & Co", 5, None, True, ["Arial"], {"a": 1}]
# 채우기(fill) 예제 - 토큰 · #hex · #hexAA(투명도) · 색+alpha · 그라데이션(각도·정지점 순서·고른 간격·토큰·잘못된 값)
FILL_SAMPLES = [
    "primary", "#002F7B", "#002F7B80", "#002F7B00", "#12345", "no-such-token", {"color": "primary", "alpha": 0.5}, {"color": "#002F7BFF", "alpha": "0.25"},
    {"gradient": {"angle": 0, "stops": [[0, "#002F7B00"], [1, "#002F7B"]]}},
    {"gradient": {"angle": -90, "stops": [[1, "primary"], [0.5, "#FFFFFF", 0.5], [0, "surface"]]}, "alpha": 0.8},
    {"gradient": {"angle": 450.5, "stops": ["#DCE3F0", "#B4C4E2", "#7F98C9", "#3F62A2"]}},
    {"gradient": {"angle": "x", "stops": [[0, "#002F7B"]]}}, {"gradient": {"stops": [[0, "#zz"], ["a", "primary", "b"], 3, "#002F7BGG"]}},
    {"gradient": {"stops": []}}, {"gradient": "no"}, [1, 2], 5, "", None,
]
# 선·테두리 색(stroke · 선 color, 0.22.23) 예제 - 알파 80 · 토큰 이름 · 잘못된 값(기본 검정) · 알파 FF(불투명) · 00(투명) · 모르는 토큰 · 다른 토큰을 가리키는 토큰
STROKE_SAMPLES = ["#002F7B80", "primary", "#12345", "#002F7BFF", "#002F7B00", "no-such-token", "on-surface", "#abcdef40", 7]
# 도형 글 영역 - 모든 도형 종류(이름은 render.js shapeNames 에서) × 가로·세로·정사각 상자
SHAPE_SIZES = [(160, 120), (300, 80), (90, 200), (140, 140)]

JS = r"""
const R = require(process.argv[1]);
const inp = JSON.parse(require('fs').readFileSync(0, 'utf8'));
R.setTokens(inp.tokens); R.setLangs(inp.langs);
const out = {code: inp.code.map(e => R.codeLines(e).map(l => ({n: l.n, focus: l.focus, gap: l.gap, runs: l.runs}))),
  runs: inp.texts.map(t => R.runs(t, 3).map(([t2, st]) => [t2, Object.fromEntries(Object.entries(st).filter(([k, v]) => v))])),
  plan: inp.plans.map(p => R.planRuns(p)),
  grid: inp.tables.map(e => { const g = R.tableGrid(e); return {colW: g.colW.map(v => +v.toFixed(3)), rowH: g.rowH.map(v => +v.toFixed(3)), cells: g.cells, callouts: g.callouts.map(c => ({...c, x: +c.x.toFixed(3), y: +c.y.toFixed(3), h: +c.h.toFixed(3), cy: +c.cy.toFixed(3), tx: +c.tx.toFixed(3)}))}; }),
  hangs: inp.bullets.map(e => R.levelHangs(R.bulletRows(e), +e.size || 20, +e.subSize || 17)),
  bullets: inp.bullets.map(e => R.bulletRows(e).map(([t, lvl, after, num]) => [t, lvl, +(+after).toFixed(3), num ? [num.label, num.scheme || "", num.start, num.kind || "", R.numHang(num.label, lvl ? +e.subSize || 17 : +e.size || 20, lvl ? 20 : 28)] : null])),
  fills: inp.fills.map(f => R.fillSpec(f)),
  strokes: inp.strokes.map(s => R.colorAlpha(s)),
  shapeNames: R.shapeNames().map(([k]) => k),
  lineRules: [R.LINE_DASHES, R.ARROW_TYPES, R.ARROW_SIZES],
  shapes: R.shapeNames().flatMap(([k]) => inp.sizes.map(([w, h]) => [k, w, h, R.shapeRect(k, w, h).map(v => Math.floor(v * 1000 + 0.5) / 1000)])),
  conv: inp.conv.map(e => { const o = R.tableToObj(e); const back = R.objToTable(o); return {obj: o, back: back.el, dropped: back.dropped}; }),
  faces: inp.faces.map(v => R.fontFace(v)),
  paras: inp.paras.map(e => R.paraSpec(e)),
  bgs: inp.bgs.map(v => R.bgSpec(v)),
  edges: inp.tables.map(e => R.tableEdges(e).E)};
process.stdout.write(JSON.stringify(out));
"""


def first_diff(a, b, path):
    """처음 다른 위치(경로, py 값, js 값)"""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if a.get(k) != b.get(k):
                return first_diff(a.get(k), b.get(k), f"{path}.{k}")
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            if x != y:
                return first_diff(x, y, f"{path}[{i}]")
    return path, a, b


def main():
    ids = sys.argv[1:] or [p.stem for p in DECKS.glob("*.json") if not p.name.endswith(".requests.json")]
    # 언어별 하이라이트 예제(tests/fixtures/code_samples.json - 35개 언어·별칭·줄 번호 끔·이모지)
    extra = STUDIO.parent / "tests" / "fixtures" / "code_samples.json"
    code, texts, plans, tables = list(SAMPLES) + (json.loads(extra.read_text(encoding="utf-8")) if extra.is_file() else []), list(INLINE_SAMPLES), [], list(TABLE_SAMPLES)
    bullets = list(BULLET_SAMPLES)
    for i in ids:
        for s in json.loads((DECKS / f"{i}.json").read_text(encoding="utf-8"))["slides"]:
            for e in s["elements"]:
                if e["type"] == "code":
                    code.append(e)
                elif e["type"] == "plan":
                    plans += str(e.get("text", "")).split("\n")
                elif e["type"] in ("table", "plan-table"):
                    tables.append(e)
                elif e["type"] == "bullets":
                    bullets.append(e)
                if e["type"] in ("text", "pill", "rect", "ellipse") and e.get("text"):
                    texts += str(e["text"]).split("\n")
                if e["type"] == "table":
                    texts += [c for r in e["rows"] for c in r]
    tokens = resolve_tokens()
    bgs = list(BG_SAMPLES) + [s.get("bg") for i in ids for s in json.loads((DECKS / f"{i}.json").read_text(encoding="utf-8"))["slides"] if s.get("bg")]  # 배경: 고정 예제 + 덱의 모든 bg
    # 채우기: 고정 예제 + 덱의 모든 fill 값
    fills = list(FILL_SAMPLES) + [e["fill"] for i in ids for s in json.loads((DECKS / f"{i}.json").read_text(encoding="utf-8"))["slides"]
                                  for e in s["elements"] if e.get("fill")]
    # 선·테두리: 고정 예제 + 덱의 모든 stroke·선 color 값 · 그림 테두리 border.c(render.js imageBorderCss ↔ export_pptx.image_border)
    strokes = list(STROKE_SAMPLES) + [e[k] for i in ids for s in json.loads((DECKS / f"{i}.json").read_text(encoding="utf-8"))["slides"]
                                      for e in s["elements"] for k in (("stroke",) if e.get("stroke") else ()) + (("color",) if e["type"] in ("line", "arrow", "curve") and e.get("color") else ())]
    strokes += [e["border"]["c"] for i in ids for s in json.loads((DECKS / f"{i}.json").read_text(encoding="utf-8"))["slides"]
                for e in s["elements"] if e["type"] == "image" and isinstance(e.get("border"), dict) and isinstance(e["border"].get("c"), str) and e["border"]["c"]]
    # 칸 채움 색(cellFill · headFill · bandFill · 표 객체 칸/행 fill) - 화면은 strokeCss(colorAlpha), PPTX 는 stroke_rgb(color_alpha) 로 같은 규칙(PG-194)
    strokes += [c["fill"] for e in tables for r in table_grid(e)["cells"] for c in r if isinstance(c.get("fill"), str) and c["fill"]]
    inp = json.dumps({"tokens": tokens, "langs": LANGS, "code": code, "texts": texts, "plans": plans, "tables": tables, "bullets": bullets, "fills": fills, "conv": CONV_SAMPLES, "faces": FACE_SAMPLES, "paras": PARA_SAMPLES, "bgs": bgs,
                      "strokes": strokes, "sizes": SHAPE_SIZES},
                     ensure_ascii=False)
    r = subprocess.run(["node", "-e", JS, str(STUDIO / "render.js")], input=inp.encode("utf-8"), capture_output=True)
    if r.returncode:
        sys.exit(r.stderr.decode("utf-8", "replace"))
    js = json.loads(r.stdout.decode("utf-8"))

    def norm_runs(rs):
        return [[t, {k: v for k, v in st.items() if v}] for t, st in rs]  # bold·color·underline·italic·strike·sup·sub·link·bg

    def rnd(g):
        return {"colW": [round(v, 3) for v in g["colW"]], "rowH": [round(v, 3) for v in g["rowH"]], "cells": g["cells"],
                "callouts": [{**c, **{k: round(c[k], 3) for k in ("x", "y", "h", "cy", "tx")}} for c in g["callouts"]]}

    py = {"code": [[{"n": l["n"], "focus": l["focus"], "gap": l["gap"], "runs": [list(x) for x in l["runs"]]} for l in code_lines(e)] for e in code],
          "runs": [norm_runs(runs(t, 3)) for t in texts],
          "plan": [[list(x) for x in plan_runs(p)] for p in plans],
          "grid": [rnd(table_grid(e)) for e in tables],
          "hangs": [level_hangs(bullet_rows(e), float(e.get("size", 20)), float(e.get("subSize", 17))) for e in bullets],
          "bullets": [[[t, lvl, round(float(after), 3), [num["label"], num.get("scheme") or "", num["start"], num.get("kind") or "", num_hang(num["label"], float(e.get("subSize", 17)) if lvl else float(e.get("size", 20)), 20 if lvl else 28)] if num else None]
                       for t, lvl, after, num in bullet_rows(e)] for e in bullets],
          "fills": [fill_spec(f) for f in fills],
          "strokes": [list(color_alpha(s)) for s in strokes],
          "shapeNames": js["shapeNames"],
          "lineRules": [LINE_DASHES, ARROW_TYPES, ARROW_SIZES],
          "shapes": [[k, w, h, [math.floor(v * 1000 + 0.5) / 1000 for v in shape_text_rect(k, w, h)]] for k in js["shapeNames"] for w, h in SHAPE_SIZES],
          "conv": [(lambda o: {"obj": o, "back": obj_to_table(o)[0], "dropped": obj_to_table(o)[1]})(table_to_obj(e)) for e in CONV_SAMPLES],
          "faces": [font_face(v) for v in FACE_SAMPLES],
          "paras": [para_spec(e) for e in PARA_SAMPLES],
          "bgs": [bg_spec(v) for v in bgs],
          "edges": [table_edges(e)[3] for e in tables]}
    def canon(o):  # 직렬화 차이(정수/실수, 빠진 키/null) 제거
        if isinstance(o, dict):
            return {k: canon(v) for k, v in o.items() if v is not None}
        if isinstance(o, list):
            return [canon(v) for v in o]
        if isinstance(o, (int, float)) and not isinstance(o, bool):
            return round(float(o), 3)
        return o

    py, js = canon(json.loads(json.dumps(py))), canon(js)
    bad = 0
    for k in py:
        for i, (a, b) in enumerate(zip(py[k], js[k])):
            if a != b:
                bad += 1
                p, x, y = first_diff(a, b, f"{k}[{i}]")
                print(f"다름: {p}\n  py={json.dumps(x, ensure_ascii=False)[:300]}\n  js={json.dumps(y, ensure_ascii=False)[:300]}")
        if len(py[k]) != len(js[k]):
            bad += 1
            print(f"개수 다름: {k} py={len(py[k])} js={len(js[k])}")
    n = {k: len(v) for k, v in py.items()}
    print(f"비교: 코드 {n['code']}개 · 인라인 {n['runs']}줄 · plan {n['plan']}줄 · 표 {n['grid']}개 · 글머리 {n['bullets']}개 · 채우기 {n['fills']}개 · 선 색 {n['strokes']}개 · 도형 글 영역 {n['shapes']}개({len(js['shapeNames'])}종) · 글꼴 이름 {n['faces']}개 · 칸 변 해소 {n['edges']}개 · 문단 서식 {n['paras']}개 · 배경 {n['bgs']}개 → {'모두 같음' if not bad else f'{bad}건 다름'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
