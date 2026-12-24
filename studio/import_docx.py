# -*- coding: utf-8 -*-
"""Word .docx → 페이지 문서(kind page). export_docx.py 의 반대 방향 - 표준 라이브러리로 XML 을 직접 읽는다.

    python3 studio/import_docx.py <파일.docx> [--id <덱 id>] [--title 제목]    # 작업 공간 decks/<id>.json 을 만든다
    read(data, images=True) → (문서 dict, {그림 이름: bytes}, 경고 목록)        # 파일을 쓰지 않는 순수 함수

옮기는 것: 쪽 설정(용지·방향·여백) · 구역별 단(1~4단 · 너비 비율 · 구분선) · 문단(정렬·들여쓰기·줄 간격·음영·제목 수준 1~6) ·
글 조각(굵게·기울임·밑줄·취소선·색·형광/음영·첨자·크기·링크·윗주·줄바꿈·탭·기호 글꼴 문자 w:sym → 유니코드) ·
목록(글머리·번호·단계 - numbering.xml 의 번호 꼴로 가린다) · 표(가로·세로 병합·머리글 행·칸 채움·테두리·너비·들여쓰기) · 글자처럼 놓인 그림 ·
떠 있는 기본 도형·글 상자·그림 → 개체(묶음 wpg:wgp 는 풀어 하나씩 - 0.26.70) · 각주 · 미주 · 쪽 나누기 · 머리말·꼬리말 글 · 쪽 번호 ·
댓글(comments.xml + commentsExtended.xml 의 답글 · 해결 → 문서 comments · 범위는 글 조각 cm 표지) ·
콘텐츠 컨트롤(sdt)·smartTag·customXml·옮긴 글(moveTo) 안의 내용 · 필드의 결과 글(DATE · REF · SEQ · PAGEREF · 목차 결과 문단 등 - HYPERLINK 필드는 링크).
글로 바꿔 옮기는 것(경고): 수식(m:oMath → 안의 글을 이은 한 줄) · 차트·SmartArt·포함 개체(미리 보기 그림이 있으면 그림, 없으면 "[차트]" 같은 자리 글).
버리는 것(경고 - 종류별로 센 수): 숨김 글(w:vanish) · 변경 내용 추적의 지운 글(받아들인 것으로) · 첫 쪽/짝수 쪽 머리말 · 쪽 테두리 · 쪽 배경 · 줄 번호 · 세로쓰기 ·
5단 이상(4단으로) · 탭 위치 · 문단 테두리 · 떠 있는 표의 자리 · 표 스타일의 조건부 서식 · 문서 안 링크(책갈피) · 책갈피 · 글꼴 이름 · 제목 7~9(6 으로) ·
구역이 여럿일 때 둘째부터의 용지 설정 · 표 안의 표(글만) · 표 칸·머리말 안의 도형.
글꼴 이름·스타일 정의는 가져오지 않는다 - 문서는 이 작업 공간의 스타일(본문·제목 1~6)을 쓰고, 스타일과 다른 글자 크기·색만 글 조각에 남긴다.
"""
import argparse
import io
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import page_doc  # noqa: E402
import shape_style  # noqa: E402 - 그림 효과 · 자르기 · 화살표 머리의 역계산(내보내기 함수 옆 - 같은 수식)

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
WPS = "{http://schemas.microsoft.com/office/word/2010/wordprocessingShape}"
PIC = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
WPG = "{http://schemas.microsoft.com/office/word/2010/wordprocessingGroup}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
W15 = "{http://schemas.microsoft.com/office/word/2012/wordml}"
W16CID = "{http://schemas.microsoft.com/office/word/2016/wordml/cid}"
W16CEX = "{http://schemas.microsoft.com/office/word/2018/wordml/cex}"
PRST_SHAPE = {"rect": "rect", "roundRect": "round", "ellipse": "ellipse", "line": "line", "straightConnector1": "line",
              "leftBracket": "bracket-l", "rightBracket": "bracket-r", "leftBrace": "brace-l", "rightBrace": "brace-r"}  # Word 기본 도형 → 개체 모양(export_docx.PRST 의 거꾸로)
TW = 1440 / 25.4
HIGHLIGHT = {"black": "#000000", "yellow": "#ffff00", "green": "#00ff00", "cyan": "#00ffff", "magenta": "#ff00ff", "blue": "#0000ff", "red": "#ff0000", "darkBlue": "#000080",
             "darkCyan": "#008080", "darkGreen": "#008000", "darkMagenta": "#800080", "darkRed": "#800000", "darkYellow": "#808000", "darkGray": "#808080", "lightGray": "#c0c0c0"}
UNDER = {"double": "double", "dotted": "dot", "dash": "dash", "wave": "wave"}
JC = {"center": "center", "right": "right", "end": "right", "both": "justify", "distribute": "distribute"}
MAX_IMAGE = 20 * 1024 * 1024
HF_PH = {"PAGE": "{page}", "NUMPAGES": "{pages}", "SECTIONPAGES": "{pages}", "DATE": "{date}", "CREATEDATE": "{date}", "SAVEDATE": "{date}", "PRINTDATE": "{date}",
         "TITLE": "{title}", "FILENAME": "{title}"}  # 머리말·꼬리말 필드 → 자리 표시(page_doc.HF_FIELDS)
VERT = ("tbRl", "tbRlV", "tbLrV", "btLr", "tb", "tbV", "rl", "rlV")  # 세로쓰기 글 방향(textDirection)
M ="{http://schemas.openxmlformats.org/officeDocument/2006/math}"
V = "{urn:schemas-microsoft-com:vml}"
WRAPS = (W + "customXml", W + "smartTag", W + "moveTo", W + "dir", W + "bdo")  # 안의 내용을 그대로 읽는 감싸개(콘텐츠 컨트롤 sdt 는 sdtContent 를 따로 푼다)
# 기호 글꼴(w:sym) 문자 → 유니코드 - 흔한 것만(없으면 그 코드 문자 + 경고). 코드는 F0xx(글꼴 개인 영역)에서 F000 을 뺀 값
SYM_SYMBOL = {**{0x41 + k: c for k, c in enumerate("ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ")}, **{0x61 + k: c for k, c in enumerate("αβχδεφγηιϕκλμνοπθρστυϖωξψζ")},
              0x22: "∀", 0x24: "∃", 0x27: "∋", 0x2D: "−", 0xA2: "′", 0xA3: "≤", 0xA5: "∞", 0xA7: "♣", 0xA8: "♦", 0xA9: "♥", 0xAA: "♠", 0xAB: "↔", 0xAC: "←", 0xAD: "↑",
              0xAE: "→", 0xAF: "↓", 0xB0: "°", 0xB1: "±", 0xB2: "″", 0xB3: "≥", 0xB4: "×", 0xB5: "∝", 0xB6: "∂", 0xB7: "•", 0xB8: "÷", 0xB9: "≠", 0xBA: "≡", 0xBB: "≈",
              0xBC: "…", 0xC6: "∅", 0xC7: "∩", 0xC8: "∪", 0xCE: "∈", 0xCF: "∉", 0xD0: "∠", 0xD5: "∏", 0xD6: "√", 0xD7: "⋅", 0xD8: "¬", 0xD9: "∧", 0xDA: "∨", 0xDB: "⇔",
              0xDE: "⇒", 0xE2: "®", 0xE3: "©", 0xE4: "™", 0xE5: "∑", 0xF2: "∫"}
SYM_WINGDINGS = {0x28: "☎", 0x2A: "✉", 0x4A: "☺", 0x4B: "😐", 0x4C: "☹", 0x6C: "●", 0x6E: "■", 0x6F: "□", 0x71: "❑", 0x75: "◆", 0x76: "❖", 0x77: "⬥", 0x9F: "•", 0xA1: "○",
                 0xA7: "▪", 0xA8: "◻", 0xD8: "➢", 0xDF: "←", 0xE0: "→", 0xE8: "➔", 0xF0: "⇨", 0xFB: "✗", 0xFC: "✓", 0xFD: "☒", 0xFE: "☑"}
SYM_WINGDINGS2 = {0x4F: "✗", 0x50: "✓", 0x52: "☑", 0x53: "☒", 0x54: "☒", 0x97: "●", 0x98: "○", 0xA3: "□", 0xA2: "■"}
SYM_FONTS = {"symbol": SYM_SYMBOL, "wingdings": SYM_WINGDINGS, "wingdings 2": SYM_WINGDINGS2}
# 조용히 버리던 서식 · 설정을 종류별로 세어 경고 한 줄씩(read 끝에서 - {n} = 센 수)
LOST = {
    "vanish": "숨김 글 {n}곳은 버렸다",
    "math": "수식 {n}개는 글로 옮겼다(안의 글을 이은 한 줄 - 수식 모양은 옮기지 않음)",
    "chart": "차트·SmartArt·포함 개체 {n}개는 자리 글([차트] 등)로 옮겼다",
    "preview": "차트·포함 개체 {n}개는 미리 보기 그림으로 옮겼다",
    "sym": "기호 글꼴 문자 {n}개는 대응하는 유니코드를 몰라 코드 그대로 옮겼다",
    "h7": "제목 7~9 {n}곳은 제목 6 으로 옮겼다",
    "pgborder": "쪽 테두리의 변마다 다른 모양 · 그림 테두리는 한 모양(첫 변)으로 옮겼다",
    "bg": "쪽 배경의 그림 · 채우기 효과는 옮기지 않았다(색만)",
    "lnnum": "줄 번호는 화면에 그리지 않는다(Word 로 내보내면 그대로 - 쪽 설정에서 끌 수 있다)",
    "vert": "세로쓰기 {n}곳은 가로쓰기로 옮겼다",
    "cols5": "5단 이상은 4단으로 옮겼다",
    "tabs": "탭 위치 {n}곳은 옮기지 않았다(기본 탭 간격으로)",
    "pbdr": "문단 테두리 {n}곳은 옮기지 않았다",
    "float_tbl": "떠 있는 표 {n}개는 본문 표로 옮겼다(자리는 옮기지 않음)",
    "tblstyle": "표 스타일의 조건부 서식 가운데 선 · 글꼴 · 크기 등 {n}곳은 옮기지 않았다(채움 · 글자색 · 굵게 · 기울임은 칸에 옮김)",
    "vert_up": "아래에서 위로 쓴 칸 {n}곳은 위에서 아래로(세로) 옮겼다",
    "anchor_link": "문서 안 링크(없는 책갈피로 가는 링크) {n}곳은 글만 옮겼다",
    "bookmark": "책갈피 {n}개는 옮기지 않았다(쓸 수 없는 이름 - 글자 · 숫자 · _ 만)",
    "xref": "상호 참조 {n}곳은 결과 글로 옮겼다(없는 책갈피 · 번호 참조 등 - 필드로 옮기지 않음)",
    "font": "글꼴 이름 {n}곳은 옮기지 않았다(작업 공간 글꼴로)",
    "numfmt": "지원하지 않는 번호 꼴 {n}곳은 숫자로 옮겼다",
    "pic_border": "그림 테두리 {n}개는 옮기지 않았다(테마 색 · 그라데이션 · 무늬 선 - 색을 정해 다시 고를 수 있다)",
    "grp_child": "묶음 도형 안의 개체 {n}개는 옮기지 않았다(지원하지 않는 모양 · 돌리거나 뒤집은 안쪽 묶음 · 차트 등 - 나머지는 하나씩 옮김)",
}
GRP_PROPS = {WPG + t for t in ("cNvPr", "cNvGrpSpPr", "grpSpPr", "nvGrpSpPr", "extLst")}  # 묶음의 속성 요소(자식 개체가 아님)


def _pos_off(an, tag):
    """앵커의 positionH · positionV 안 posOffset → mm(0.1 반올림 · 없거나 숫자가 아니면 0 - _shape · _float_image 가 전부터 쓰던 off 그대로)"""
    el = an.find(f"{WP}{tag}/{WP}posOffset")
    try:
        return round(int(el.text) / 36000, 1) if el is not None and el.text else 0.0
    except ValueError:
        return 0.0


def _grp_xfrm(grp):
    """묶음(wpg:wgp · wpg:grpSp)의 grpSpPr a:xfrm → (ox, oy, cx, cy, ew, eh, cw, ch) EMU(off · chOff · ext · chExt - chOff 가 없으면 off · chExt 가 없거나 0 이면 ext) |
    None(변형 · off · ext 가 없다) | False(돌리거나 뒤집은 묶음 - 자식 좌표에 반영하지 않는다 = 옮기지 않음 · 0.26.70 · sheet_import._grp_xfrm 과 같은 규칙).
    숫자가 아니면 ValueError(부르는 쪽이 건너뜀)"""
    xf = grp.find(f"{WPG}grpSpPr/{A}xfrm")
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
    """묶음 자식 좌표(EMU) → 쪽 · 문단 기준 EMU(0.26.70): x' = ox + (x - cx) × sx(중첩 묶음 = 합성 · sheet_import._GrpXf · import_pptx._Xf 와 같은 식).
    맨 위 묶음(top) = 앵커의 자리(posOffset) · 크기(extent)가 그 묶음의 자식 좌표 범위 chOff · chExt 에 맞는다 - sx = extent cx ÷ chExt cx.
    안쪽 묶음(child) = 바깥 자식 좌표에서 off 자리 · 배율 ext/chExt 를 곱한다."""

    def __init__(self, ox, oy, cx, cy, sx, sy):
        self.ox, self.oy, self.cx, self.cy, self.sx, self.sy = ox, oy, cx, cy, sx, sy

    def pt(self, x, y):
        return self.ox + (x - self.cx) * self.sx, self.oy + (y - self.cy) * self.sy

    @classmethod
    def top(cls, ax, ay, aw, ah, parts):
        _, _, cx, cy, _, _, cw, ch = parts
        return cls(ax, ay, cx, cy, aw / cw if cw else 1, ah / ch if ch else 1)

    def child(self, parts):
        if not parts:  # 변형이 없는 안쪽 묶음 = 바깥과 같은 좌표(sheet_import._GrpXf.child 와 같다)
            return self
        ox, oy, cx, cy, ew, eh, cw, ch = parts
        x, y = self.pt(ox, oy)
        return _GrpXf(x, y, cx, cy, ew / cw * self.sx if cw else self.sx, eh / ch * self.sy if ch else self.sy)

    def box(self, xf):
        """자식(wps:wsp · pic:pic)의 spPr a:xfrm off · ext → (x, y, w, h) mm(0.1 반올림 - 앵커 상자와 같은 단위) | None(off · ext 가 없다).
        자식 a:xfrm 은 돌리기 전 상자 - 회전은 자식의 rot 로 따로(_wsp_obj · _pic_obj)"""
        off, ext = (xf.find(A + "off"), xf.find(A + "ext")) if xf is not None else (None, None)
        if off is None or ext is None:
            return None
        x, y = self.pt(int(off.get("x") or 0), int(off.get("y") or 0))
        return round(x / 36000, 1), round(y / 36000, 1), round(int(ext.get("cx") or 0) * self.sx / 36000, 1), round(int(ext.get("cy") or 0) * self.sy / 36000, 1)


def _has_text(p):
    """문단에 글이 있나 - 문단의 글 조각(감싸개 · 링크 · 삽입 · 필드 안 포함)의 w:t · 수식 m:t · 기호 w:sym 에 공백 아닌 글자가 하나라도.
    글 상자 안 · 지운 글 · 숨김 글은 세지 않는다."""
    skip = (W + "txbxContent", W + "del", W + "moveFrom", W + "pPr", W + "rPr", W + "instrText", MC + "Fallback")
    stack = [p]
    while stack:
        for ch in stack.pop():
            if ch.tag in skip or (ch.tag == W + "r" and on(ch.find(f"{W}rPr/{W}vanish"))):
                continue
            if (ch.tag in (W + "t", M + "t") and (ch.text or "").strip()) or ch.tag == W + "sym":
                return True
            stack.append(ch)
    return False


def v(el, name, default=None):
    return default if el is None else el.get(W + name, default)


def on(el):
    """w:b 같은 켜고 끄는 속성 - 요소가 있고 val 이 0/false 가 아니면 켜짐."""
    return el is not None and el.get(W + "val", "1") not in ("0", "false", "off")


def mm(tw):
    try:
        return round(int(tw) / TW, 1)
    except (TypeError, ValueError):
        return None



def _alpha_hex(clr):
    """srgbClr 의 a:alpha(1/1000 %) → "#RRGGBBAA" 의 끝 두 자리(불투명이면 빈 글)"""
    a = clr.find(A + "alpha")
    try:
        v = int(a.get("val", "100000")) if a is not None else 100000
    except ValueError:
        v = 100000
    return "" if v >= 100000 else format(max(0, round(v / 100000 * 255)), "02X")


class Reader:
    def __init__(self, z, images=True, tz=None):
        self.z, self.want_images, self.tz = z, images, tz  # tz = Word w:date 를 읽을 지역 시간대(None = 이 기기 - dateUtc 가 없을 때만 쓴다)
        self.warn, self.images, self.n = [], {}, 0
        self._notes = None
        self._enotes = None
        self._sect_ends = []           # 본문 안에서 끝난 구역들 [(그때까지의 블록 수, sectPr)]
        self.objects = []              # 떠 있는 도형·글 상자 → 개체(매인 문단 id 는 _para 가 채운다)
        self.rels = self._rels("word/_rels/document.xml.rels")
        self.scheme = self._theme_colors()  # 테마 색 표(그림 테두리의 schemeClr 를 푼다 - 0.26.67 · 없으면 {})
        self.styles = self._styles()
        self.nums = self._numbering()
        self.cm_tid, self.cm_threads = self._comments()  # Word 댓글 id → 스레드 id · 스레드 목록(없으면 {} · [])
        self.cm_open = [[]]             # 열린 댓글 범위(Word id) - 글 상자 · 머리말은 제 목록(바깥 범위와 섞이지 않게)
        self.cm_where = {}              # 스레드 id → 범위가 시작한 문단 id(글이 없는 점 범위 · 참조만 있는 댓글의 자리)
        self.fld = []                   # 열린 필드(문단을 넘어 이어진다 - 목차 필드 등) [{instr, res: 결과 쪽인가, kind}] - 글 상자 · 머리말은 제 목록
        self.in_hf = 0                  # 머리말·꼬리말을 읽는 중(필드 → 자리 표시 {page} 등)
        self._ph_out = None             # 방금 만난 머리말 필드의 자리 표시(_para 가 글 조각으로 넣는다)
        self.list_nid = {}              # 목록 문단 id → (numId, 단계) - 이어 매기기 · 새로 시작을 read 끝에서 가린다(_list_runs)
        self._base = {}                 # 지금 문단의 사용자 스타일 글자 서식(글 조각 서식 밑에 깐다)
        self.lost = {}                  # 옮기지 못한 서식 · 설정 종류 → 센 수(LOST - read 끝에서 경고로)
        self.user_styles = {}           # 사용자 문단 스타일 → 문서 스타일 정의(이름 → {name, based: body, …}) - 문단은 그 스타일을 참조(_user_style)
        self.user_style_of = {}         # Word 스타일 id → 문서 스타일 이름
        self.bm_names = set()           # 본문의 책갈피 이름(read 가 먼저 훑는다) - 문서 안 링크 · 상호 참조를 필드로 옮길지
        self.bm_refd = set()            # 링크 · REF/PAGEREF 가 가리키는 이름 - Word 가 숨겨 단 책갈피(_Ref…)도 가리키는 것이면 옮긴다
        self.bm_alias = {}              # 책갈피 이름 → 그 문단에 남긴 이름(bm) - Word 는 참조마다 숨은 책갈피를 따로 달아 한 문단에 여럿이 있다
        self.bm_kind = {}               # 책갈피 이름 → full(문단 전체) | label(머리부터 첫 캡션 번호까지 - "그림 1") | part(그 밖의 일부)

    def _bm_ok(self, n):
        """옮길 책갈피 이름인가 - 본문에 있고 · 쓸 수 있는 이름이고 · Word 가 단 것(_Toc · _GoBack · 가리키지 않는 _…)이 아니다."""
        return bool(n) and n in self.bm_names and bool(page_doc.BM_RE.match(n)) and not n.startswith("_Toc") and n != "_GoBack" and (not n.startswith("_") or n in self.bm_refd)

    def _lose(self, key, n=1):
        self.lost[key] = self.lost.get(key, 0) + n

    def _kids(self, el, keep_toc=False):
        """el 의 자식 - 감싸개(콘텐츠 컨트롤 sdt 의 sdtContent · customXml · smartTag · moveTo · dir · bdo)는 풀어서 그 안의 자식을 차례로.
        moveFrom(옮기기 전 자리 - 옮긴 글은 moveTo 에 있다)은 버린다. keep_toc 면 목차 콘텐츠 컨트롤(docPartGallery "Table of Contents")은 풀지 않고 그대로 낸다."""
        for ch in el:
            if ch.tag == W + "sdt":
                gal = ch.find(f"{W}sdtPr/{W}docPartObj/{W}docPartGallery")
                if keep_toc and gal is not None and "table of contents" in (v(gal, "val") or "").lower():
                    yield ch
                    continue
                c = ch.find(W + "sdtContent")
                if c is not None:
                    yield from self._kids(c, keep_toc)
            elif ch.tag in WRAPS:
                yield from self._kids(ch)
            elif ch.tag != W + "moveFrom":
                yield ch

    def _story(self, fn, *a):
        """딴 이야기(글 상자 · 머리말)를 읽는 동안 열린 필드 목록을 따로 둔다(바깥 필드가 새어 들지 않게)."""
        keep, self.fld = self.fld, []
        try:
            return fn(*a)
        finally:
            self.fld = keep

    def _xml(self, name):
        try:
            return ET.fromstring(self.z.read(name))
        except (KeyError, ET.ParseError):
            return None

    def _rels(self, name):
        x = self._xml(name)
        return {} if x is None else {r.get("Id"): (r.get("Target"), r.get("TargetMode") == "External") for r in x.findall(PR + "Relationship")}

    def _theme_colors(self):
        """문서 테마의 색 표 - 문서 관계(document.xml.rels)의 theme 대상(보통 word/theme/theme1.xml · 없으면 그 이름) → shape_style.theme_colors(시트 XLSX 와 같은 표).
        테마가 없거나 읽지 못하면 {}(전과 같다 - 테마 색 테두리는 버리고 센다)."""
        x, part = self._xml("word/_rels/document.xml.rels"), "word/theme/theme1.xml"
        for r in ([] if x is None else x.findall(PR + "Relationship")):
            t = r.get("Target") or ""
            if (r.get("Type") or "").endswith("/theme") and t and r.get("TargetMode") != "External":
                part = t.lstrip("/") if t.startswith("/") else "word/" + t
                break
        try:
            return shape_style.theme_colors(self.z.read(part).decode("utf-8", "replace"))
        except KeyError:
            return {}

    def _styles(self):
        """스타일 id → {level: 제목 수준(1~3) | None, title: 문서 제목인가, size, bold, list} - 제목 판단과 '스타일과 다른 서식' 가리기에 쓴다."""
        out, x = {}, self._xml("word/styles.xml")
        for st in ([] if x is None else x.findall(W + "style")):
            sid, name = st.get(W + "styleId"), (v(st.find(W + "name"), "val") or "").lower()
            ppr, rpr = st.find(W + "pPr"), st.find(W + "rPr")
            lvl = v(ppr.find(W + "outlineLvl"), "val") if ppr is not None else None
            m = re.fullmatch(r"(?:heading|제목)\s*([1-9])", name) or re.fullmatch(r"h([1-9])", str(sid or "").lower())
            level = int(m.group(1)) if m else (int(lvl) + 1 if lvl is not None and str(lvl).isdigit() else None)
            out[sid] = {"level": level, "title": name in ("title", "제목", "문서 제목") or str(sid).lower() == "title", "based": v(st.find(W + "basedOn"), "val"),
                        "size": int(v(rpr.find(W + "sz"), "val")) / 2 if rpr is not None and rpr.find(W + "sz") is not None else None,
                        "bold": on(rpr.find(W + "b")) if rpr is not None else False, "quote": "quote" in name or "인용" in name, "caption": "caption" in name or "캡션" in name,
                        "cond": st.find(W + "tblStylePr") is not None, "el": st, "name": name,
                        "kind": st.get(W + "type") or "paragraph", "default": st.get(W + "default") in ("1", "true")}
        return out

    def _chain(self, sid):
        """스타일과 그 기준 스타일들(가까운 것 먼저) - 기본 문단 스타일(Normal)에서 멈춘다(본문 스타일은 작업 공간 것을 쓴다)."""
        out, seen = [], set()
        while sid in self.styles and sid not in seen:
            st = self.styles[sid]
            if st["default"] or str(sid).lower() == "normal":
                break
            seen.add(sid)
            out.append(st)
            sid = st.get("based")
        return out

    def _custom(self, sid):
        """사용자 스타일인가 - 제목 · 문서 제목 · 인용 · 캡션(작업 공간 스타일로 옮기는 것) · 기본 문단 스타일이 아닌 문단 스타일. 이 스타일의 서식은 문단에 풀어 남긴다."""
        ch = self._chain(sid)
        return bool(ch) and not any(s.get("level") or s.get("title") or s.get("quote") or s.get("caption") for s in ch)

    def _user_style(self, sid):
        """사용자 문단 스타일 → 문서 스타일 이름(처음 부를 때 self.user_styles 에 정의를 더한다). 모형 스타일이 받는 서식만 정의에 둔다:
        글자 = 굵게 · 기울임 · 색 · 크기 / 문단 = 정렬 · 앞뒤 간격 · 줄 간격(배수) · 왼쪽 들여쓰기 · 첫 줄 들여쓰기(mm) · 음영. 기준 스타일들은 하나로 풀고 based = body.
        받지 못하는 서식(밑줄 · 자간 · 고정 줄 간격 · 내어쓰기 등)은 전처럼 문단 · 글 조각에 푼다(_para · self._base)."""
        if sid in self.user_style_of:
            return self.user_style_of[sid]
        chain = self._chain(sid)
        sdef, m = {}, self._style_marks(sid)
        for k, sk in (("b", "bold"), ("i", "italic"), ("c", "color"), ("size", "size")):
            if k in m:
                sdef[sk] = m[k]
        pprs = [x for x in (s_["el"].find(W + "pPr") for s_ in chain) if x is not None]
        pp = lambda tag: next((x.find(W + tag) for x in pprs if x.find(W + tag) is not None), None)  # noqa: E731
        jc = JC.get(v(pp("jc"), "val"))
        if jc:
            sdef["align"] = jc
        sp = pp("spacing")
        for k in ("before", "after"):
            x_ = v(sp, k) if sp is not None else None
            if x_ and str(x_).isdigit() and int(x_) / 20 <= 200 and v(sp, k + "Autospacing") not in ("1", "true", "on"):
                sdef[k] = round(int(x_) / 20, 1)
        if sp is not None and v(sp, "line") and v(sp, "lineRule", "auto") == "auto" and str(v(sp, "line")).isdigit():
            sdef["line"] = round(int(v(sp, "line")) / 240, 2)
        ind = pp("ind")
        if ind is not None:
            left, first = mm(v(ind, "left") or v(ind, "start")), mm(v(ind, "firstLine"))
            if left:
                sdef["indent"] = left
            if first and not v(ind, "firstLineChars"):
                sdef["first"] = first
        pf = v(pp("shd"), "fill")
        if pf and re.fullmatch(r"[0-9A-Fa-f]{6}", pf) and pf.lower() != "ffffff":
            sdef["fill"] = "#" + pf.lower()
        el = self.styles[sid]["el"]
        name = (v(el.find(W + "name"), "val") or str(sid)).strip()[:40] or str(sid)
        key = str(sid) if page_doc.ID_RE.match(str(sid)) and str(sid) not in page_doc.DEFAULT_STYLES and str(sid) not in self.user_styles else f"u{len(self.user_styles) + 1}"
        while key in self.user_styles or key in page_doc.DEFAULT_STYLES:
            key += "_"
        self.user_styles[key] = {"name": name, "based": "body", **sdef}
        self.user_style_of[sid] = key
        return key

    def _style_marks(self, sid):
        """스타일(기준 스타일 포함)의 글자 서식 → 글 조각 서식(먼 기준 먼저 · 가까운 것이 덮는다). 링크 문자 스타일은 빼다(링크는 링크로 보인다)."""
        m = {}
        for st in reversed(self._chain(sid)):
            if "hyperlink" in st["name"]:
                continue
            m.update(self._marks(st["el"].find(W + "rPr")))
        return m

    def _numbering(self):
        """numId → {ilvl: 'bullet' | 'number'} (+ 확인란 글머리 ☐☑ 는 'check' · 'done'). 번호 꼴 · 시작 값 · 글머리 글자 · 다단계는 self.numx(_list_extra 가 쓴다)."""
        self.numx = {}
        x = self._xml("word/numbering.xml")
        if x is None:
            return {}
        absn, absx = {}, {}
        for a in x.findall(W + "abstractNum"):
            lv, info = {}, {}
            for l in a.findall(W + "lvl"):
                fmt, text = v(l.find(W + "numFmt"), "val"), v(l.find(W + "lvlText"), "val") or ""
                il = int(l.get(W + "ilvl", "0"))
                lv[il] = ("done" if "☑" in text else "check" if "☐" in text else "bullet") if fmt == "bullet" else "number"
                try:
                    st = int(v(l.find(W + "start"), "val", "1") or 1)
                except ValueError:
                    st = 1
                fo = l.find(f"{W}rPr/{W}rFonts")
                info[il] = {"fmt": fmt, "text": text, "start": st, "font": (v(fo, "ascii") or v(fo, "hAnsi") or "") if fo is not None else ""}
            aid = a.get(W + "abstractNumId")
            absn[aid] = lv
            m1 = (info.get(1) or {}).get("text", "")  # 다단계 번호 - 둘째 단계 꼴이 "%1.%2." 처럼 윗 단계 번호를 품고 숫자 꼴
            absx[aid] = {"lv": info, "multi": re.fullmatch(r"%1\.%2\.?", m1) is not None and all((info.get(k) or {}).get("fmt", "decimal") == "decimal" for k in (0, 1))}
        out = {}
        for n in x.findall(W + "num"):
            aid = v(n.find(W + "abstractNumId"), "val")
            ovr = {}
            for o in n.findall(W + "lvlOverride"):
                so = o.find(W + "startOverride")
                if so is not None and str(v(so, "val", "")).isdigit():
                    ovr[int(o.get(W + "ilvl", "0"))] = int(v(so, "val"))
            out[n.get(W + "numId")] = absn.get(aid, {})
            self.numx[n.get(W + "numId")] = {"abs": aid, "ovr": ovr, **absx.get(aid, {"lv": {}, "multi": False})}
        return out

    BULLET_FONT = {"courier new": {0x6F: "◦"}}  # 글머리에 흔한 글꼴 문자 - 기호 글꼴(SYM_FONTS) 말고

    def _list_extra(self, nid, lv, kind):
        """번호 정의(numbering.xml)의 그 단계 꼴 → 목록 필드(기본과 다른 것만) - 번호: fmt · pat · start · multi / 글머리: bullet."""
        nx = self.numx.get(nid) or {}
        info = (nx.get("lv") or {}).get(lv) or {}
        out = {}
        if kind == "bullet":
            t = info.get("text") or ""
            if len(t) == 1 and 0xF000 <= ord(t) <= 0xF0FF or (len(t) == 1 and info.get("font", "").lower() in self.BULLET_FONT):
                low = ord(t) - 0xF000 if ord(t) >= 0xF000 else ord(t)
                t = (SYM_FONTS.get(info.get("font", "").strip().lower()) or self.BULLET_FONT.get(info.get("font", "").strip().lower()) or {}).get(low) or "•"
            if t and 1 <= len(t) <= 2 and t.strip() and t != "•◦▪"[lv % 3]:
                out["bullet"] = t
            return out
        if kind != "number":
            return out
        if nx.get("multi"):
            out["multi"] = True
        else:
            fmt, text = info.get("fmt") or "decimal", info.get("text") or f"%{lv + 1}."
            if fmt in page_doc.NUM_FMTS and fmt != page_doc.LEVEL_FMTS[lv % 3]:
                out["fmt"] = fmt
            elif fmt not in page_doc.NUM_FMTS:
                self._lose("numfmt")
                if page_doc.LEVEL_FMTS[lv % 3] != "decimal":
                    out["fmt"] = "decimal"
            if text != f"%{lv + 1}." and page_doc.PAT_RE.match(text) and "%" in text:
                out["pat"] = text
        st = (nx.get("ovr") or {}).get(lv, info.get("start", 1))
        if isinstance(st, int) and st != 1 and 0 <= st <= 9999:
            out["start"] = st
        return out

    def _comments(self):
        """word/comments.xml(+ commentsExtended.xml 의 답글 · 해결) → (Word id → 스레드 id, 스레드 목록). 스레드 = 공용 nexa-comments.js 형식."""
        rel = next((t for t, ext in self.rels.values() if t and not ext and t.lower().endswith("comments.xml") and "extended" not in t.lower()), None)
        x = self._xml("word/" + rel.lstrip("/").removeprefix("word/")) if rel else None
        if x is None:
            return {}, []
        ext_t = next((t for t, e in self.rels.values() if t and not e and t.lower().endswith("commentsextended.xml")), None)
        ex = self._xml("word/" + ext_t.lstrip("/").removeprefix("word/")) if ext_t else None
        ext = {e.get(W15 + "paraId"): (e.get(W15 + "paraIdParent"), e.get(W15 + "done") in ("1", "true")) for e in ([] if ex is None else ex.findall(W15 + "commentEx"))}
        part = lambda end: next((t for t, e in self.rels.values() if t and not e and t.lower().endswith(end)), None)  # noqa: E731
        ids_t, cex_t = part("commentsids.xml"), part("commentsextensible.xml")
        ids_x = self._xml("word/" + ids_t.lstrip("/").removeprefix("word/")) if ids_t else None
        cex_x = self._xml("word/" + cex_t.lstrip("/").removeprefix("word/")) if cex_t else None
        durable = {e.get(W16CID + "paraId"): e.get(W16CID + "durableId") for e in ([] if ids_x is None else ids_x.findall(W16CID + "commentId"))}
        utc = {e.get(W16CEX + "durableId"): e.get(W16CEX + "dateUtc") for e in ([] if cex_x is None else cex_x.findall(W16CEX + "commentExtensible"))}

        def para_text(p):
            out = []
            for el in p.iter():
                if el.tag == W + "t":
                    out.append(el.text or "")
                elif el.tag == W + "tab":
                    out.append("\t")
                elif el.tag in (W + "br", W + "cr"):
                    out.append("\n")
            return "".join(out)
        raw, by_para = [], {}
        for c in x.findall(W + "comment"):
            ps = c.findall(W + "p")
            text = "\n".join(para_text(p) for p in ps).strip()
            pid = ps[-1].get(W14 + "paraId") if ps else None
            at = utc.get(durable.get(pid)) or self._local_utc(c.get(W + "date"))  # 정확한 UTC(commentsExtensible dateUtc) - 없으면 w:date(Word 는 지역 시각 + Z)를 지역 시각으로 읽어 UTC 로
            item = {"wid": c.get(W + "id"), "author": c.get(W + "author") or "", "at": at or "", "text": text, "pid": pid}
            raw.append(item)
            if pid:
                by_para[pid] = item
        tid, threads, roots = {}, [], {}
        for it in raw:  # 스레드(부모 없음) 먼저 - 답글은 부모 스레드(답글의 답글은 맨 위 스레드)에
            parent, done = ext.get(it["pid"], (None, False))
            if parent and parent in by_para and by_para[parent] is not it:
                continue
            t = {"id": f"cm{len(threads) + 1}", "author": it["author"] or "사용자", "at": it["at"], "text": it["text"] or "(빈 댓글)"}
            if done:
                t["resolved"] = True
            threads.append(t)
            roots[id(it)] = t
            tid[it["wid"]] = t["id"]
        for it in raw:
            parent, _ = ext.get(it["pid"], (None, False))
            if id(it) in roots or not parent:
                continue
            seen, p = set(), by_para.get(parent)
            while p is not None and id(p) not in roots and id(p) not in seen:  # 답글의 답글 - 맨 위 스레드까지
                seen.add(id(p))
                p = by_para.get(ext.get(p["pid"], (None, False))[0])
            t = roots.get(id(p)) if p is not None else None
            if t is None:
                continue
            reps = t.setdefault("replies", [])
            reps.append({"id": f"{t['id']}r{len(reps) + 1}", "author": it["author"] or "사용자", "at": it["at"], "text": it["text"] or "(빈 답글)"})
            tid[it["wid"]] = t["id"]
        return tid, threads

    def _local_utc(self, s):
        """Word 의 w:date(지역 시각인데 Z 가 붙는다) → UTC ISO(초까지 · Z). 못 읽으면 None."""
        import datetime as dt
        try:
            d = dt.datetime.fromisoformat(str(s or "").rstrip("Zz"))
        except ValueError:
            return None
        if d.tzinfo is None:
            d = d.replace(tzinfo=self.tz) if self.tz is not None else d.astimezone()  # 시간대 없는 값 = 지역 시각
        return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _cm_kids(self, parent, tag):
        """parent 의 tag 자식들 - 그 사이(표 · 행 층위)의 댓글 범위 표시는 차례대로 처리한다(Word 가 </w:tc> 와 </w:tr> 사이에도 쓴다)."""
        for ch in self._kids(parent):  # 행 · 칸을 감싼 콘텐츠 컨트롤(sdt)도 푼다
            if ch.tag == W + tag:
                yield ch
            else:
                self._cm_marker(ch, None)

    def _cm_mark(self, run):
        """지금 열린 댓글 범위를 글 조각에 단다(cm = 스레드 id 를 공백으로 이은 정렬된 글)."""
        ids = sorted({self.cm_tid[w] for w in self.cm_open[-1] if w in self.cm_tid})
        return {**run, "cm": " ".join(ids)} if ids else run

    def _cm_marker(self, ch, bid):
        """commentRangeStart · End 면 열린 범위를 고치고 True."""
        if ch.tag == W + "commentRangeStart":
            w = ch.get(W + "id")
            if w in self.cm_tid:
                self.cm_open[-1].append(w)
                if bid:
                    self.cm_where.setdefault(self.cm_tid[w], bid)
            return True
        if ch.tag == W + "commentRangeEnd":
            w = ch.get(W + "id")
            if w in self.cm_open[-1]:
                self.cm_open[-1].remove(w)
            return True
        return False

    def new_id(self, p="b"):
        self.n += 1
        return f"{p}{self.n:03d}"

    # ---- 글 조각
    def _marks(self, rpr, style_size=None):
        m = {}
        if rpr is None:
            return m
        if on(rpr.find(W + "b")):
            m["b"] = True
        if on(rpr.find(W + "i")):
            m["i"] = True
        if on(rpr.find(W + "strike")):
            m["s"] = True
        elif on(rpr.find(W + "dstrike")):
            m["ds"] = True  # 이중 취소선
        if on(rpr.find(W + "caps")):
            m["caps"] = "all"
        elif on(rpr.find(W + "smallCaps")):
            m["caps"] = "small"
        try:  # 자간(1/20 pt)
            spv = int(v(rpr.find(W + "spacing"), "val", "0") or 0) / 20
        except ValueError:
            spv = 0
        if spv and -20 <= spv <= 100:
            m["sp"] = round(spv, 2)
        u = rpr.find(W + "u")
        if u is not None and v(u, "val", "single") != "none":
            m["u"] = UNDER.get(v(u, "val", "single"), True)
            uc = v(u, "color")
            if uc and re.fullmatch(r"[0-9A-Fa-f]{6}", uc) and uc.lower() != "000000":
                m["uc"] = "#" + uc.lower()  # 밑줄 색
        c = v(rpr.find(W + "color"), "val")
        if c and re.fullmatch(r"[0-9A-Fa-f]{6}", c) and c.lower() != "000000":
            m["c"] = "#" + c.lower()
        hl = v(rpr.find(W + "highlight"), "val")
        shd = v(rpr.find(W + "shd"), "fill")
        if hl in HIGHLIGHT:
            m["hl"] = HIGHLIGHT[hl]
        elif shd and re.fullmatch(r"[0-9A-Fa-f]{6}", shd) and shd.lower() != "ffffff":
            m["hl"] = "#" + shd.lower()
        va = v(rpr.find(W + "vertAlign"), "val")
        if va == "superscript":
            m["sup"] = True
        elif va == "subscript":
            m["sub"] = True
        sz = v(rpr.find(W + "sz"), "val")
        if sz and sz.isdigit() and int(sz) / 2 != (style_size or 10.5):
            m["size"] = int(sz) / 2
        return m

    def _run(self, r, extra, style_size):
        out = []
        ruby = r.find(W + "ruby")
        if ruby is not None:
            base = "".join(t.text or "" for t in ruby.find(W + "rubyBase").iter(W + "t")) if ruby.find(W + "rubyBase") is not None else ""
            top = "".join(t.text or "" for t in ruby.find(W + "rt").iter(W + "t")) if ruby.find(W + "rt") is not None else ""
            rb = ruby.find(f"{W}rubyBase/{W}r/{W}rPr")
            if base:
                out.append({"t": base, **self._marks(rb if rb is not None else r.find(W + "rPr"), style_size), **extra, **({"ruby": top} if top else {})})
            return out
        rpr = r.find(W + "rPr")
        rs = v(rpr.find(W + "rStyle"), "val") if rpr is not None else None  # 문자 스타일(사용자) - 서식을 풀어 깐다
        cbase = self._style_marks(rs) if rs and self.styles.get(rs, {}).get("kind") == "character" else {}
        m = {**self._base, **cbase, **self._marks(rpr, style_size), **extra}
        hidden = rpr is not None and on(rpr.find(W + "vanish"))  # 숨김 글 - 버린다(필드 표시는 읽는다 - 필드 짝이 어긋나지 않게)
        if hidden and any(ch.tag in (W + "t", W + "sym", W + "drawing") for ch in r):
            self._lose("vanish")
        if rpr is not None and not hidden:
            fo = rpr.find(W + "rFonts")
            if fo is not None and any(fo.get(W + k) for k in ("ascii", "hAnsi", "eastAsia")):
                self._lose("font")
        for ch in r:
            tag = ch.tag
            if hidden and tag not in (W + "fldChar", W + "instrText"):
                continue
            if tag == W + "t":
                if ch.text:
                    out.append({"t": ch.text, **m})
            elif tag == W + "tab":
                out.append({"t": "\t", **m})
            elif tag == W + "sym":
                out.append({"t": self._sym(ch), **m})
            elif tag == W + "br":
                kind = ch.get(W + "type")
                out.append({"__break": "column" if kind == "column" else "page"} if kind in ("page", "column") else {"t": "\n", **m})
            elif tag == W + "drawing" and ch.find(WP + "inline") is not None:
                out.append(self._inline(ch, None, m))
            elif tag == MC + "AlternateContent" and ch.find(MC + "Choice") is not None and next(iter(ch.find(MC + "Choice").iter(WP + "inline")), None) is not None:
                # 줄 안 개체의 새 형식(Choice) - 그림이면 그대로, 차트 · SmartArt 면 옛 형식(Fallback)의 미리 보기 그림 또는 자리 글
                dr = next(iter(ch.find(MC + "Choice").iter(W + "drawing")), None)
                out.append(self._inline(dr, ch.find(MC + "Fallback"), m) if dr is not None else self._preview(ch.find(MC + "Fallback"), "개체", m))
            elif tag == W + "object":  # 포함 개체(OLE) - 미리 보기 그림(VML imagedata)이 있으면 그림으로, 없으면 자리 글
                out.append(self._preview(ch, "개체", m))
            elif tag == W + "pict" and next(iter(ch.iter(W + "txbxContent")), None) is None and next(iter(ch.iter(V + "imagedata")), None) is not None:
                out.append(self._preview(ch, "그림", m))  # 옛 형식(VML) 그림 - 글자처럼 놓인 그림으로
            elif tag in (W + "drawing", W + "pict", MC + "AlternateContent"):
                # 떠 있는 개체 - 글 상자면 그 안의 글을 문단으로 꺼내고(위치·모양은 옮기지 않는다), 그 밖(도형·떠 있는 그림)은 경고만
                # AlternateContent 는 같은 개체를 새 형식(Choice)과 옛 형식(Fallback)으로 두 번 담는다 - 한쪽만 본다
                scope = ch.find(MC + "Choice") if tag == MC + "AlternateContent" and ch.find(MC + "Choice") is not None else ch
                grp = self._group(scope)  # 묶음(wpg:wgp - 0.26.70) - 풀어 자식마다 개체 · 못 풀면(돌린 묶음 · 하나도 못 옮김) None = 아래 전과 같은 길
                if grp:
                    out += grp
                    continue
                obj = self._shape(scope) or self._float_image(scope)
                if obj:  # 아는 모양의 떠 있는 도형·글 상자(자리·크기·선·채움·안의 글) · 떠 있는 그림(자리·크기·글 뒤) - 개체로 옮긴다
                    out.append({"__obj": obj})
                    continue
                boxes = list(scope.iter(W + "txbxContent")) or (list(ch.iter(W + "txbxContent"))[:1] if scope is not ch else [])
                if boxes:
                    self._warn("글 상자는 글만 문단으로 옮겼다(위치·모양은 옮기지 않음)")
                    out += [{"__textbox": b} for b in boxes]
                else:
                    self._warn("떠 있는 그림·도형은 옮기지 않았다(글자처럼 놓인 그림만)")
                    out.append({"__dropped": True})
            elif tag == W + "footnoteReference":
                t = self._note(ch.get(W + "id"))
                if t:
                    out.append({"__fn": t, **({"__fnr": self._note_runs(ch.get(W + "id"))} if self._note_runs(ch.get(W + "id")) else {})})
            elif tag == W + "endnoteReference":
                t = self._note(ch.get(W + "id"), "endnote")
                if t:
                    out.append({"__en": t, **({"__enr": self._note_runs(ch.get(W + "id"), "endnote")} if self._note_runs(ch.get(W + "id"), "endnote") else {})})
            elif tag == W + "commentReference":  # 댓글 참조 표시(글 없음) - 범위가 없는 댓글의 자리만 적는다
                out.append({"__cmref": ch.get(W + "id")})
            elif tag == W + "fldChar":
                out.append({"__fld": v(ch, "fldCharType")})
            elif tag == W + "instrText":
                out.append({"__instr": ch.text or ""})
        return out

    def _sym(self, el):
        """w:sym(기호 글꼴의 문자) → 유니코드 글자. 대응표에 없으면 그 코드의 문자 그대로(+ 경고)."""
        try:
            code = int(v(el, "char", "0") or "0", 16)
        except ValueError:
            code = 0
        low = code - 0xF000 if code >= 0xF000 else code
        got = SYM_FONTS.get((v(el, "font") or "").strip().lower(), {}).get(low)
        if got:
            return got
        self._lose("sym")
        return chr(low) if 0x20 <= low < 0xD800 else "?"

    def _pic_item(self, name, w=None, h=None):
        """그림 파일 이름 → 줄 안 그림 표지(_para 가 글 조각 그림 또는 그림 블록으로 놓는다)."""
        im = {"src": name}
        if w and 0 < w <= 2000:
            im["w"] = round(w, 1)
        if h and 0 < h <= 2000:
            im["h"] = round(h, 1)
        return {"__pic": im}

    def _inline(self, drawing, fallback, m):
        """줄 안 w:drawing - 그림(a:blip)이면 지금처럼 그림 표지, 차트 · SmartArt 처럼 그림이 아니면 미리 보기 그림 또는 자리 글."""
        inline = drawing.find(WP + "inline")
        if inline is not None and inline.find(f".//{A}blip") is not None:
            return {"__image": drawing}
        uri = next((g.get("uri") or "" for g in drawing.iter(A + "graphicData")), "")
        kind = "차트" if "chart" in uri else "SmartArt" if "diagram" in uri else "개체"
        ext = inline.find(WP + "extent") if inline is not None else None
        try:
            w, h = (int(ext.get("cx", "0")) / 36000, int(ext.get("cy", "0")) / 36000) if ext is not None else (None, None)
        except ValueError:
            w = h = None
        return self._preview(fallback, kind, m, w, h)

    def _preview(self, node, kind, m, w=None, h=None):
        """개체의 미리 보기 그림(VML v:imagedata 또는 a:blip) → 그림 표지, 없으면 자리 글 "[차트]" 등(+ 경고)."""
        name = None
        if node is not None:
            idata = next(iter(node.iter(V + "imagedata")), None)
            if idata is not None and idata.get(R + "id"):
                name = self._pic_rid(idata.get(R + "id"))
                shp = next((s for s in node.iter() if s.tag in (V + "shape", V + "rect") and s.get("style")), None)
                if shp is not None:
                    st = dict(x.split(":", 1) for x in shp.get("style").replace(" ", "").split(";") if ":" in x)
                    mmv = lambda s: (float(s[:-2]) * 25.4 / 72 if s.endswith("pt") else float(s[:-2]) if s.endswith("mm") else float(s[:-2]) * 25.4 if s.endswith("in") else None) if s else None  # noqa: E731
                    try:
                        w, h = mmv(st.get("width", "")) or w, mmv(st.get("height", "")) or h
                    except ValueError:
                        pass
            elif node.find(f".//{A}blip") is not None:
                name = self._pic_file(node)
        if name:
            if kind != "그림":
                self._lose("preview")
            return self._pic_item(name, w, h)
        self._lose("chart")
        return {"t": f"[{kind}]", **m}

    def _group(self, scope):
        """떠 있는 묶음(wp:anchor 안의 wpg:wgp) → 글 조각 표지 목록({"__obj"} · {"__textbox"}) | None(0.26.70 - 묶음이 아니다 · 변형이 없다 ·
        돌리거나 뒤집은 묶음 · 하나도 못 옮겼다 = 부르는 쪽이 전과 같은 길로).
        평탄화: 안의 wps:wsp → 도형 개체(_wsp_obj) · pic:pic → 그림 개체(_pic_obj) · 안쪽 wpg:grpSp 는 좌표를 합성해 그 안을 차례로(페이지 개체에는 묶음이 없다).
        좌표 = _GrpXf(앵커 posOffset · extent ↔ 맨 위 grpSpPr 의 chOff · chExt). rel · 글 뒤는 자식 모두 묶음 앵커의 것 · 둘러싸기(wrap · side)는 주지 않고 앵커가 wrapNone 이 아니면 경고 한 번 ·
        겹침 = 문서 차례(뒤에 온 것이 위 - objects 차례). 못 옮긴 자식: 안에 글 상자가 있으면 그 글을 문단으로(전과 같은 경고) · 없으면 lost grp_child 1"""
        an = next(iter(scope.iter(WP + "anchor")), None)
        gd = an.find(f"{A}graphic/{A}graphicData") if an is not None else None
        wgp = gd.find(WPG + "wgp") if gd is not None else None
        if wgp is None:
            return None
        try:
            parts = _grp_xfrm(wgp)
            ext = an.find(WP + "extent")
            aw, ah = int(ext.get("cx", "0")), int(ext.get("cy", "0"))
            ax, ay = (int(an.findtext(f"{WP}{t}/{WP}posOffset") or 0) for t in ("positionH", "positionV"))  # EMU 그대로(자식 자리를 한 번만 반올림)
        except (AttributeError, TypeError, ValueError):
            return None
        if not parts:
            return None
        out, left = [], []  # 옮긴 개체 표지 · 못 옮긴 자식(글 상자 글 또는 센 수)
        self._grp_walk(an, wgp, _GrpXf.top(ax, ay, aw, ah, parts), out, left)
        if not out:
            return None
        if next((c for c in an if c.tag in (WP + "wrapSquare", WP + "wrapTight", WP + "wrapThrough", WP + "wrapTopAndBottom")), None) is not None:
            self._warn("묶음 도형의 글 배치(위아래 · 옆으로 흐름)는 옮기지 않았다(풀어 옮긴 개체는 글 앞 · 글 뒤로만 놓인다)")  # 자식에는 wrap · side 를 주지 않는다(_pic_obj)
        for node in left:
            boxes = list(node.iter(W + "txbxContent"))
            if boxes:
                self._warn("글 상자는 글만 문단으로 옮겼다(위치·모양은 옮기지 않음)")
                out += [{"__textbox": b} for b in boxes]
            else:
                self._lose("grp_child")
        return out

    def _grp_walk(self, an, grp, xf, out, left):
        """묶음 하나의 자식을 문서 차례로 - 옮긴 것은 out 에 {"__obj"}, 못 옮긴 자식 요소는 left 에(_group 이 센다)"""
        for ch in grp:
            if ch.tag in GRP_PROPS:
                continue
            o = None
            try:
                if ch.tag == WPG + "grpSp":
                    parts = _grp_xfrm(ch)
                    if parts is not False:
                        self._grp_walk(an, ch, xf.child(parts), out, left)
                        continue
                elif ch.tag == MC + "AlternateContent" and ch.find(MC + "Choice") is not None:  # 묶음 안의 새 형식 · 옛 형식 - 새 형식(Choice)만
                    self._grp_walk(an, ch.find(MC + "Choice"), xf, out, left)
                    continue
                elif ch.tag == WPS + "wsp":
                    box = xf.box(ch.find(f"{WPS}spPr/{A}xfrm"))
                    o = self._wsp_obj(an, ch, box) if box else None
                elif ch.tag == PIC + "pic" and len(list(ch.iter(A + "blip"))) == 1:
                    box = xf.box(ch.find(f"{PIC}spPr/{A}xfrm"))
                    o = self._pic_obj(an, ch, box) if box else None
            except ValueError:  # 숫자가 아닌 좌표 - 이 자식만 건너뛴다
                o = None
            if o:
                out.append({"__obj": o})
            else:
                left.append(ch)

    def _shape(self, scope):
        """떠 있는 도형(wp:anchor 안의 wps:wsp · 기본 도형) → 개체 dict(anchor 는 비워 둔다). 모르는 모양·묶음·그림이면 None."""
        an = next(iter(scope.iter(WP + "anchor")), None)
        wsps = list(an.iter(WPS + "wsp")) if an is not None else []
        if len(wsps) != 1:
            return None
        return self._wsp_obj(an, wsps[0])

    def _wsp_obj(self, an, wsp, box=None):
        """wps:wsp 하나 + 그 앵커 → 도형 개체 dict | None(_shape 의 몸 - 0.26.70 에서 나눔 · 규칙은 _shape 그대로).
        box = None 이면 상자(자리 · 크기)를 앵커(posOffset · extent)에서 · (x, y, w, h) mm 를 주면 그것(묶음 자식 - _GrpXf.box).
        rel · 글 뒤(behindDoc) · 여백 기준 경고는 늘 앵커에서 · 링크는 box 가 없으면 앵커 wp:docPr · 있으면 자식 wps:cNvPr"""
        sp = wsp.find(WPS + "spPr")
        geom = sp.find(A + "prstGeom") if sp is not None else None
        shape = PRST_SHAPE.get(geom.get("prst") if geom is not None else "")
        if box is None:
            ext = an.find(WP + "extent")
            if not shape or ext is None:
                return None
            try:
                w, h = round(int(ext.get("cx", "0")) / 36000, 1), round(int(ext.get("cy", "0")) / 36000, 1)
            except ValueError:
                return None
            x, y = _pos_off(an, "positionH"), _pos_off(an, "positionV")
        else:
            if not shape:
                return None
            x, y, w, h = box
        if w <= 0 and h <= 0:
            return None
        ph, pv = an.find(WP + "positionH"), an.find(WP + "positionV")
        para = (pv.get("relativeFrom") if pv is not None else "") in ("paragraph", "line")
        o = {"id": self.new_id("o"), "type": "shape", "shape": shape, "rel": "para" if para else "page",
             "x": max(-1000, min(2000, x)), "y": max(-1000, min(2000, y)), "w": min(2000, max(0, w)), "h": min(2000, max(0, h))}
        if ph is not None and ph.get("relativeFrom") in ("margin", "column") and not para:
            self._warn("일부 도형은 여백 기준 자리라 조금 어긋날 수 있다")
        ln = sp.find(A + "ln")
        if ln is not None and ln.find(A + "noFill") is not None:
            o["line"] = None
        elif ln is not None:
            line = {}
            c = ln.find(f"{A}solidFill/{A}srgbClr")
            if c is not None and re.fullmatch(r"[0-9A-Fa-f]{6}", c.get("val", "")):
                line["c"] = "#" + c.get("val").upper() + _alpha_hex(c)
            try:
                if ln.get("w"):
                    line["w"] = max(0, min(20, round(int(ln.get("w")) / 12700, 2)))
            except ValueError:
                pass
            d = ln.find(A + "prstDash")
            if d is not None and d.get("val") in shape_style.DASH_FROM:  # 선 모양 - 0.26.62 부터 이름 그대로(슬라이드 import_pptx.DASH_FULL 과 같다 · dash · sysDot/dot 은 전과 같은 dash · dot)
                line["dash"] = shape_style.DASH_FROM[d.get("val")]
            if line:
                o["line"] = line
            if shape == "line" and (ln.find(A + "tailEnd") is not None or ln.find(A + "headEnd") is not None):
                o["shape"] = "arrow"
                # 머리 방향(head) - 시작(headEnd)에 머리가 있을 때만 새로 적는다(start · both). 끝만 · 머리 없는 끝 표시는 전처럼 키 없음(end)
                real = lambda e: e is not None and e.get("type", "none") != "none"  # noqa: E731 - type 이 빠지면 DrawingML 기본 = none
                hd = shape_style.head_from_ends(real(ln.find(A + "headEnd")), real(ln.find(A + "tailEnd")))
                if hd:
                    o["head"] = hd
                o.update(shape_style.ends_from_ln(ln.find(A + "headEnd"), ln.find(A + "tailEnd")))  # 화살촉 종류 · 크기(0.26.62 - 옛 꼴 type="triangle" 만이면 적지 않는다)
        if o["shape"] in ("line", "arrow"):
            xf = sp.find(A + "xfrm")
            if xf is not None and xf.get("flipV") in ("1", "true"):
                o["flip"] = True
        else:
            # 회전(xfrm rot / 60000 도) · 둥근 모서리(roundRect 의 adj - 기본 16667 이 아니면 반지름으로) · 그림자(outerShdw 가 있으면)
            xf = sp.find(A + "xfrm")
            try:
                rot = round(int(xf.get("rot", "0")) / 60000 % 360, 1) if xf is not None else 0
            except ValueError:
                rot = 0
            if rot:
                o["rot"] = rot
            for fk in ("flipH", "flipV"):  # 좌우 · 상하 뒤집기(0.26.59 - 슬라이드와 같은 필드 · 선의 기울기 flip 과 따로)
                if xf is not None and xf.get(fk) in ("1", "true"):
                    o[fk] = True
            if o["shape"] == "round":
                gd = geom.find(f"{A}avLst/{A}gd") if geom is not None else None
                m = re.fullmatch(r"val (\d+)", gd.get("fmla", "")) if gd is not None else None
                if m and int(m.group(1)) != 16667:
                    o["radius"] = round(min(50000, int(m.group(1))) / 100000 * min(o["w"], o["h"]), 1)
            if sp.find(f"{A}effectLst/{A}outerShdw") is not None:
                o["shadow"] = True
            if o["shape"] not in page_doc.OBJ_LINES:  # 도형 효과(빛 a:glow · 부드러운 가장자리 a:softEdge - 0.26.63 · 우리가 만든 수준과 멀면 읽지 않는다)
                o.update(shape_style.fx_of_shape(sp))
            f = sp.find(f"{A}solidFill/{A}srgbClr")
            if f is not None and re.fullmatch(r"[0-9A-Fa-f]{6}", f.get("val", "")):
                o["fill"] = "#" + f.get("val").upper() + _alpha_hex(f)
            tx = wsp.find(f"{WPS}txbx/{W}txbxContent")
            if tx is not None:
                self.cm_open.append([])  # 글 상자 안은 제 범위(바깥 범위가 새어 들지 않게)
                bs = [x for q in self._kids(tx) if q.tag == W + "p" for x in self._story(self._para, q)[0] if x["type"] == "p"]
                self.cm_open.pop()
                while bs and not bs[-1]["runs"]:
                    bs.pop()
                if bs:
                    o["blocks"] = bs
                    bp = wsp.find(WPS + "bodyPr")
                    va = {"ctr": "middle", "b": "bottom"}.get(bp.get("anchor") if bp is not None else "")
                    if va:
                        o["valign"] = va
        if an.get("behindDoc") in ("1", "true"):
            o["z"] = "behind"
        if o["shape"] not in ("line", "arrow"):
            self._obj_link(an, o, False if box is None else wsp.find(WPS + "cNvPr"))  # 개체 링크(0.26.61 - wp:docPr 의 a:hlinkClick · 묶음 자식은 wps:cNvPr) · 선 · 화살표에는 없다
        return o

    def _obj_link(self, an, o, dp=False):
        """떠 있는 그림 · 도형의 wp:docPr 안 a:hlinkClick → 개체 link(0.26.61 - 슬라이드 요소와 같은 표기). 주소는 http(s) · mailto 만(shape_style.link_from_rel) ·
        "#책갈피"는 옮기는 책갈피일 때만(글자 링크 w:anchor 와 같은 _bm_ok - 아니면 링크 없이 · lost anchor_link) · 없으면 o 는 그대로.
        dp = 링크를 담은 요소(묶음 자식의 wps:cNvPr · pic:cNvPr - 0.26.70 · 없으면 None) · False(기본) = 앵커의 wp:docPr"""
        if dp is False:
            dp = an.find(WP + "docPr")
        hl = dp.find(A + "hlinkClick") if dp is not None else None
        if hl is None:
            return
        tgt = self.rels.get(hl.get(R + "id"), (None, False))
        lk = shape_style.link_from_rel(tgt[0], tgt[1])
        if lk and lk.startswith("#") and not self._bm_ok(lk[1:]):
            self._lose("anchor_link")
            return
        if lk:
            o["link"] = lk

    def _note(self, i, kind="footnote"):
        """각주(kind footnote)·미주(endnote) id → 글(여러 문단은 줄바꿈으로 잇는다). 구분선(separator)은 없다."""
        attr = "_notes" if kind == "footnote" else "_enotes"
        if getattr(self, attr) is None:
            got = {}
            root = self._xml(f"word/{kind}s.xml")
            for f in (root.findall(W + kind) if root is not None else []):
                if f.get(W + "type") in ("separator", "continuationSeparator"):
                    continue
                got[f.get(W + "id")] = "\n".join("".join(t.text or "" for t in p.iter(W + "t")).strip() for p in f.findall(W + "p")).strip()[:2000]
            setattr(self, attr, got)
        return getattr(self, attr).get(i) or ""

    def _note_runs(self, i, kind="footnote"):
        """각주 · 미주 글의 서식 조각(fnr · enr) - 굵게 · 기울임 · 밑줄 · 색 · 형광 · 위/아래 첨자 · 링크. 서식이 하나도 없거나
        글이 _note 의 글과 어긋나면(필드 · 감싸개 안 글 등) None - 그때는 전처럼 글만."""
        cache = self.__dict__.setdefault("_note_rs", {})
        if (kind, i) in cache:
            return cache[(kind, i)]
        plain = self._note(i, kind)
        root = self._xml(f"word/{kind}s.xml")
        rels = self._rels(f"word/_rels/{kind}s.xml.rels")
        f = next((x for x in (root.findall(W + kind) if root is not None else []) if x.get(W + "id") == i), None)
        out = None
        if f is not None and plain:
            paras = []
            for p in f.findall(W + "p"):
                rs = []

                def take(r, link=None):
                    if r.find(W + "footnoteRef") is not None or r.find(W + "endnoteRef") is not None:
                        return
                    t = "".join(x.text or "" for x in r.iter(W + "t"))
                    if t:
                        m = {k: x for k, x in self._marks(r.find(W + "rPr")).items() if k in page_doc.NOTE_MARKS}
                        rs.append({"t": t, **m, **({"link": link} if link else {})})
                for ch in p:
                    if ch.tag == W + "r":
                        take(ch)
                    elif ch.tag == W + "hyperlink":
                        tgt = rels.get(ch.get(R + "id"), (None, False))
                        an = ch.get(W + "anchor") or ""
                        lk = tgt[0] if tgt[0] and tgt[1] and re.match(r"^(https?:|mailto:)", tgt[0]) else ("#" + an if an and self._bm_ok(an) else None)
                        for r in ch.findall(W + "r"):
                            take(r, lk)
                while rs and not rs[0]["t"].lstrip():  # 문단 앞뒤 빈칸(_note 의 strip 과 같게)
                    rs.pop(0)
                if rs:
                    rs[0] = {**rs[0], "t": rs[0]["t"].lstrip()}
                while rs and not rs[-1]["t"].rstrip():
                    rs.pop()
                if rs:
                    rs[-1] = {**rs[-1], "t": rs[-1]["t"].rstrip()}
                paras.append(rs)
            while paras and not paras[0]:
                paras.pop(0)
            while paras and not paras[-1]:
                paras.pop()
            got = []
            for k, rs in enumerate(paras):
                if k:
                    got.append({"t": "\n"})
                got += rs
            got = [r for r in got if r["t"]]
            if "".join(r["t"] for r in got) == plain and any(len(r) > 1 for r in got):
                out = got
        cache[(kind, i)] = out
        return out

    def _warn(self, msg):
        if msg not in self.warn:
            self.warn.append(msg)

    def _pic_file(self, node):
        """그 안의 그림 파일을 꺼내 둔다 → 문서에 적을 임시 이름(import-N.ext - save_images 가 작업 공간 경로로 바꾼다). 못 옮기면 None"""
        blip = node.find(f".//{A}blip")
        return self._pic_rid(blip.get(R + "embed")) if blip is not None else None

    def _pic_rid(self, rid):
        """관계 id 의 그림 파일 → 임시 이름(_pic_file 과 같다 - VML 미리 보기 그림도 이것으로)."""
        target = self.rels.get(rid, (None, False))[0]
        if not target:
            return None
        ext = target.rsplit(".", 1)[-1].lower()
        if ext not in ("png", "jpg", "jpeg", "gif"):
            self._warn(f"그림 형식 {ext} 은 옮기지 않았다(png·jpg·gif 만)")
            return None
        name = f"import-{len(self.images) + 1}.{ext}"
        if self.want_images:
            try:
                data = self.z.read("word/" + target.lstrip("/"))
            except KeyError:
                return None
            if len(data) > MAX_IMAGE:
                self._warn("너무 큰 그림은 옮기지 않았다(20MB 넘음)")
                return None
            self.images[name] = data
        return name

    def _float_image(self, scope):
        """떠 있는 그림(wp:anchor 안의 그림 하나 · 도형이 아님) → 그림 개체 dict(anchor 는 비워 둔다 - _para 가 채운다). 아니면 None.
        자리 = 쪽(rel page) 또는 문단(rel para) 기준 mm · behindDoc → 글 뒤. 둘러싸기 종류는 아직 읽지 않는다(겹쳐 놓인다)"""
        an = next(iter(scope.iter(WP + "anchor")), None)
        if an is None or next(iter(an.iter(WPS + "wsp")), None) is not None or len(list(an.iter(A + "blip"))) != 1:
            return None
        return self._pic_obj(an)

    def _pic_obj(self, an, node=None, box=None):
        """떠 있는 그림 하나 → 그림 개체 dict | None(_float_image 의 몸 - 0.26.70 에서 나눔 · 규칙은 _float_image 그대로).
        node = 그림 속성(회전 · 그림자 · 투명도 · 자르기 · 효과 · 톤 · 테두리 · 그림 파일)을 읽을 요소 - None 이면 앵커 전체(전과 같다) · 묶음 자식은 그 pic:pic.
        box = None 이면 상자를 앵커(posOffset · extent)에서 · (x, y, w, h) mm 를 주면 그것(묶음 자식 - _GrpXf.box).
        rel · 글 뒤 · 여백 기준 경고는 늘 앵커에서 · 둘러싸기는 node 가 없을 때만(묶음 자식은 wrapNone 꼴) · 대체 글 · 링크는 node 가 없으면 앵커 wp:docPr · 있으면 pic:cNvPr"""
        el = an if node is None else node
        if box is None:
            ext = an.find(WP + "extent")
            try:
                w, h = round(int(ext.get("cx", "0")) / 36000, 1), round(int(ext.get("cy", "0")) / 36000, 1)
            except (AttributeError, ValueError):
                return None
        else:
            x, y, w, h = box
        if w <= 0 or h <= 0:
            return None
        if box is None:
            x, y = _pos_off(an, "positionH"), _pos_off(an, "positionV")
        name = self._pic_file(el)
        if not name:
            return None
        ph, pv = an.find(WP + "positionH"), an.find(WP + "positionV")
        para = (pv.get("relativeFrom") if pv is not None else "") in ("paragraph", "line")
        o = {"id": self.new_id("o"), "type": "image", "src": name, "rel": "para" if para else "page",
             "x": max(-1000, min(2000, x)), "y": max(-1000, min(2000, y)), "w": min(2000, w), "h": min(2000, h)}
        if an.get("behindDoc") == "1":
            o["z"] = "behind"
        # 회전(pic:spPr 의 a:xfrm rot / 60000 도) · 그림자(outerShdw 가 있으면) - 도형과 같은 필드
        xf = el.find(f".//{A}xfrm")
        try:
            rot = round(int(xf.get("rot", "0")) / 60000 % 360, 1) if xf is not None else 0
        except ValueError:
            rot = 0
        if rot:
            o["rot"] = rot
        for fk in ("flipH", "flipV"):  # 좌우 · 상하 뒤집기(0.26.59 - 도형과 같은 필드)
            if xf is not None and xf.get(fk) in ("1", "true"):
                o[fk] = True
        if el.find(f".//{A}effectLst/{A}outerShdw") is not None:
            o["shadow"] = True
        amt = el.find(f".//{A}blip/{A}alphaModFix")  # 그림 투명도
        try:
            op = round(int(amt.get("amt", "100000")) / 100000, 2) if amt is not None else 1
        except ValueError:
            op = 1
        if 0 <= op < 1:
            o["opacity"] = op
        # 자르기(blipFill 의 a:srcRect) · 그림 효과(원 · 둥근 모서리 = prstGeom ellipse · roundRect adj / 부드러운 가장자리 = effectLst 의 a:softEdge rad)
        #   - shape_style 의 역계산(내보내기 수식의 역 · 우리가 만든 수준과 멀면 읽지 않는다)
        crop = shape_style.crop_from_src_rect(el.find(f".//{A}srcRect"))
        if crop:
            o["crop"] = crop
        o.update(shape_style.fx_of_pic(el, w * 96 / 25.4, h * 96 / 25.4))  # 효과(모양 · 부드러운 가장자리 · 빛 - 0.26.63) · 톤(a:blip 의 a:grayscl · a:lum · a:duotone) - 크기 = 내보내기와 같은 개체 mm → px(96dpi)
        # 테두리(pic:spPr 의 a:ln → border {c, w pt, dash} - 0.26.66 · 내보내기 shape_style.line_xml 의 역 · 시트 XLSX 그림과 같은 함수).
        #   테마 색은 문서 테마 표(self.scheme - 0.26.67)로 푼다 · 색 변형(lumMod 등)이 붙은 테마 색 · 테마가 없는 테마 색 · 그라데이션 선은 옮기지 않고 센다(lost pic_border)
        #   액자(0.26.73) - 내보내기가 액자에 쓰는 꼴(흰 실선 + 액자 기본 그림자)과 정확히 같으면 테두리 · 그림자 대신 effect frame(shape_style.frame_from)
        fr = shape_style.frame_from(el.find(f".//{PIC}spPr")) if "effect" not in o else None
        if fr:
            o.pop("shadow", None)
            o.update(fr)
        else:
            miss = []
            bd = shape_style.border_from_ln(el.find(f".//{PIC}spPr/{A}ln"), self.scheme, miss)
            if bd:
                o["border"] = bd
            elif miss:
                self._lose("pic_border")
        if ph is not None and ph.get("relativeFrom") in ("margin", "column") and not para:
            self._warn("일부 그림은 여백 기준 자리라 조금 어긋날 수 있다")
        dp = an.find(WP + "docPr") if node is None else node.find(f"{PIC}nvPicPr/{PIC}cNvPr")  # 묶음 자식은 pic:cNvPr(0.26.70)
        alt = (dp.get("descr") if dp is not None else "") or ""
        if alt:
            o["alt"] = alt
        self._obj_link(an, o, dp)  # 개체 링크(0.26.61 - 도형과 같은 자리 wp:docPr 의 a:hlinkClick)
        if node is not None:  # 묶음 자식(0.26.70) - 둘러싸기 · 놓는 쪽은 주지 않는다(wrapNone 그림과 같은 꼴 · 변환한 자리 그대로 - 알림은 _group 이 한 번)
            pass
        elif an.find(WP + "wrapTopAndBottom") is not None and para and o["y"] >= 0:
            o["wrap"] = "topbottom"  # 위아래 둘러싸기(문단 기준) - 그 문단 위에 자리를 차지한다
            o.pop("z", None)
        elif para and next((c for c in an if c.tag in (WP + "wrapSquare", WP + "wrapTight", WP + "wrapThrough")), None) is not None:
            o["wrap"] = "square"  # 정사각형·빽빽하게 둘러싸기(문단 기준) - 글이 그림 옆으로 흐른다. 놓는 쪽 = 맞춤(align) · 없으면 가로 자리가 60mm 를 넘으면 오른쪽
            al = an.find(f"{WP}positionH/{WP}align")
            if (al is not None and (al.text or "").strip() == "right") or (al is None and o["x"] > 60):
                o["side"] = "right"
            o["x"], o["y"] = 0.0, max(0.0, o["y"])
            o.pop("z", None)
        elif next((c for c in an if c.tag in (WP + "wrapSquare", WP + "wrapTight", WP + "wrapThrough", WP + "wrapTopAndBottom")), None) is not None:
            self._warn("그림의 글 둘러싸기는 옮기지 않았다(글 앞·글 뒤로만 놓인다 - 위아래 둘러싸기는 문단 기준일 때만 옮긴다)")
        return o

    def _image(self, drawing, with_h=False):
        """글자처럼 놓인 그림(wp:inline) → 그림 블록 dict. with_h 면 높이(cy)도 읽는다(글 조각 그림 - 비율을 그대로 옮긴다)."""
        inline = drawing.find(WP + "inline")
        if inline is None:
            self._warn("떠 있는 그림·도형·글 상자는 옮기지 않았다(글자처럼 놓인 그림만)")
            return None
        name = self._pic_file(inline)
        if not name:
            return None
        b = {"id": self.new_id("i"), "type": "image", "src": name}
        ext_el = inline.find(WP + "extent")
        if ext_el is not None and ext_el.get("cx", "").isdigit():
            b["w"] = round(int(ext_el.get("cx")) / 36000, 1)
        if with_h and ext_el is not None and ext_el.get("cy", "").isdigit() and int(ext_el.get("cy")) > 0:
            b["h"] = round(int(ext_el.get("cy")) / 36000, 1)
        alt = (inline.find(WP + "docPr").get("descr") if inline.find(WP + "docPr") is not None else "") or ""
        if alt:
            b["alt"] = alt
        return b

    # ---- 문단 안 내용
    def _items(self, ch, style_size, link=None):
        """문단의 자식 하나 → 글 조각 · 표지 목록. 링크 · 삽입 · 간단 필드(fldSimple) 안은 그 안의 자식을 차례로(감싸개는 _kids 가 푼다)."""
        ex = {"link": link} if link else {}
        if ch.tag == W + "r":
            return self._run(ch, ex, style_size)
        if ch.tag == W + "hyperlink":
            tgt = self.rels.get(ch.get(R + "id"), (None, False))
            lk = tgt[0] if tgt[0] and tgt[1] and re.match(r"^(https?:|mailto:)", tgt[0]) else None
            an = str(ch.get(W + "anchor") or "")
            if not lk and an and not an.startswith("_Toc"):
                if self._bm_ok(an):
                    lk = "#" + an  # 문서 안 링크 - 그 책갈피로(옮긴 문단의 bm)
                else:
                    self._lose("anchor_link")  # 없는 책갈피로 가는 링크 - 글만(목차 항목의 _Toc 링크는 목차가 다룬다)
            return [x for c in self._kids(ch) for x in self._items(c, style_size, lk or link)]
        if ch.tag == W + "ins":
            self._warn("변경 내용 추적은 받아들인 것으로 옮겼다")
            return [x for c in self._kids(ch) for x in self._items(c, style_size, link)]
        if ch.tag == W + "del":
            self._warn("변경 내용 추적은 받아들인 것으로 옮겼다")
            return []
        if ch.tag == W + "fldSimple":  # 간단 필드 = 복합 필드와 같은 표지로 풀어 같은 규칙(결과 글 남김 · PAGE 는 쪽 번호)
            body = [x for c in self._kids(ch) for x in self._items(c, style_size, link)]
            return [{"__fld": "begin"}, {"__instr": ch.get(W + "instr") or ""}, {"__fld": "separate"}, *body, {"__fld": "end"}]
        if ch.tag in (M + "oMath", M + "oMathPara"):  # 수식 - 안의 m:t 글을 이어 한 줄 글로
            t = "".join(x.text or "" for x in ch.iter(M + "t"))
            self._lose("math")
            return [{"t": t, **ex}] if t else []
        return []

    @staticmethod
    def _fkind(instr):
        """필드 명령의 첫 낱말(대문자) - 'PAGE' · 'HYPERLINK' · 'TOC' …"""
        m = re.match(r"\s*([A-Za-z]+)", instr or "")
        return m.group(1).upper() if m else ""

    def _field(self, it):
        """복합 필드 표지 하나를 처리 - 열린 필드 목록을 고친다. → 이 표지로 쪽 번호(PAGE) 필드를 만났나."""
        if "__instr" in it:
            if self.fld and not self.fld[-1]["res"]:
                self.fld[-1]["instr"] += it["__instr"]
            return False
        f = it["__fld"]
        if f == "begin":
            self.fld.append({"instr": "", "res": False, "kind": None})
            return False
        if not self.fld:
            return False
        top = self.fld[-1]
        if top["kind"] is None and f in ("separate", "end"):
            top["kind"] = self._fkind(top["instr"])
            if self.in_hf and top["kind"] in HF_PH:  # 머리말·꼬리말 - 쪽 번호 · 전체 쪽 수 · 날짜 · 제목 필드는 자리 표시로(결과 글은 버린다)
                top["ph"] = HF_PH[top["kind"]]
                self._ph_out = HF_PH[top["kind"]]
            m = re.search(r'HYPERLINK\s+"([^"]+)"', top["instr"]) if top["kind"] == "HYPERLINK" and "\\l" not in top["instr"] else None
            top["link"] = m.group(1) if m and re.match(r"^(https?:|mailto:)", m.group(1)) else None
            ml = re.search(r'HYPERLINK\s+\\l\s+"([^"]+)"', top["instr"]) if top["kind"] == "HYPERLINK" else None  # 문서 안 링크(필드 꼴)
            if ml and self._bm_ok(ml.group(1)):
                top["link"] = "#" + ml.group(1)
            if not self.in_hf and top["kind"] in ("REF", "PAGEREF", "SEQ"):  # 상호 참조 · 캡션 번호 → 필드 조각 하나(결과 글은 버린다 - 그릴 때 채운다)
                a = top["instr"].split()
                name = a[1] if len(a) > 1 and not a[1].startswith("\\") else ""
                sw = {x.lower() for x in a[2:] if x.startswith("\\")}
                if top["kind"] == "SEQ" and name and page_doc.SEQ_RE.match(name) and not sw & {"\\c", "\\h", "\\r", "\\s"}:
                    top["atom"] = {"seq": name}
                elif top["kind"] != "SEQ" and self._bm_ok(name) and not sw & {"\\n", "\\r", "\\w", "\\p", "\\f"}:  # 문단 번호 · 위/아래 · 각주 참조는 글로
                    top["atom"] = {"ref": {"to": name, **({"show": "page"} if top["kind"] == "PAGEREF" else {})}}
                elif top["kind"] != "SEQ" and not name.startswith("_Toc"):  # 목차 결과의 PAGEREF _Toc… 는 목차가 다룬다
                    self._lose("xref")
        if f == "separate":
            top["res"] = True
        elif f == "end":
            self.fld.pop()
        return top["kind"] == "PAGE"

    def _fld_now(self):
        """지금 자리의 글을 남기나 · 걸 링크 - 열린 필드가 모두 결과 쪽이고 쪽 번호(PAGE) 결과가 아닐 때만 남긴다."""
        link = None
        for f in self.fld:
            if not f["res"] or f["kind"] == "PAGE" or f.get("ph") or f.get("atom"):
                return False, None
            link = f.get("link") or link
        return True, link

    # ---- 문단
    def _para(self, p):
        """문단 하나 → 블록 목록(문단 안의 그림·쪽 나누기는 따로 블록이 된다). (블록들, 이 문단이 쪽 번호 필드를 가졌나)"""
        ppr = p.find(W + "pPr")
        sid = v(ppr.find(W + "pStyle"), "val") if ppr is not None else None
        st = self.styles.get(sid, {})
        seen, cur = set(), st
        while cur and cur.get("level") is None and not cur.get("title") and cur.get("based") in self.styles and cur["based"] not in seen:  # 기준 스타일을 따라가 제목 수준을 찾는다
            seen.add(cur["based"])
            cur = self.styles[cur["based"]]
        b = {"id": self.new_id(), "type": "p"}
        if st.get("title") or (cur and cur.get("title")):
            b["style"] = "title"
        elif (cur or {}).get("level"):
            b["style"] = f"h{min(6, cur['level'])}"  # 제목 1~6(page_doc 기본 스타일) - 7~9 는 6 으로
            if cur["level"] > 6:
                self._lose("h7")
        elif st.get("quote"):
            b["style"] = "quote"
        elif st.get("caption"):
            b["style"] = "caption"
        # 사용자 스타일이면 그 스타일(기준 스타일 포함)의 문단 · 글자 서식을 이 문단에 풀어 남긴다 - 문단이 직접 정한 것이 먼저(pp 가 앞에서부터 찾는다)
        custom = self._custom(sid)
        ukey = self._user_style(sid) if custom and not self.in_hf else None  # 사용자 스타일 → 문서 스타일로 살린다(머리말 · 꼬리말 안은 전처럼 푼다)
        if ukey:
            b["style"] = ukey
        pprs = [x for x in [ppr] + ([s_["el"].find(W + "pPr") for s_ in self._chain(sid)] if custom else []) if x is not None]
        pp = lambda tag: next((x.find(W + tag) for x in pprs if x.find(W + tag) is not None), None)  # noqa: E731
        base_keep, self._base = self._base, (self._style_marks(sid) if custom else {})
        if ukey:  # 스타일이 받은 글자 서식은 글 조각에 풀지 않는다(나머지 - 밑줄 · 자간 등 - 는 전처럼)
            sdef = self.user_styles[ukey]
            self._base = {k: x for k, x in self._base.items() if not (k in ("b", "i", "c", "size") and {"b": "bold", "i": "italic", "c": "color", "size": "size"}[k] in sdef)}
        if pprs:
            jc = JC.get(v(pp("jc"), "val"))
            if jc:
                b["align"] = jc
            num = pp("numPr")
            if num is not None:
                nid, lv = v(num.find(W + "numId"), "val"), int(v(num.find(W + "ilvl"), "val", "0") or 0)
                kind = self.nums.get(nid, {}).get(lv)
                if kind and nid != "0":
                    b["list"] = {"kind": "check" if kind == "done" else kind, "level": min(8, lv), **({"done": True} if kind == "done" else {}), **self._list_extra(nid, lv, kind)}
                    self.list_nid[b["id"]] = (nid, min(8, lv))  # 이어 매기기 · 새로 시작 판정(_list_runs)
            ind = pp("ind")
            if ind is not None and "list" not in b:
                left = mm(v(ind, "left") or v(ind, "start"))
                if left:
                    b["indent"] = left
                first = mm(v(ind, "firstLine"))
                hang = mm(v(ind, "hanging"))
                if first:
                    b["first"] = first
                elif hang:
                    b["first"] = -hang  # 내어쓰기(음수)
                try:  # 글자 단위(1/100 글자) - mm 보다 먼저
                    fch = int(v(ind, "firstLineChars") or 0) / 100 or -int(v(ind, "hangingChars") or 0) / 100
                except ValueError:
                    fch = 0
                if fch and -20 <= fch <= 20:
                    b["firstCh"] = round(fch, 2)
            right = mm(v(ind, "right") or v(ind, "end")) if ind is not None else None
            if right and -100 <= right <= 200:
                b["right"] = right
            pf = v(pp("shd"), "fill")
            if pf and re.fullmatch(r"[0-9A-Fa-f]{6}", pf) and pf.lower() != "ffffff":
                b["fill"] = "#" + pf.lower()
            sp = pp("spacing")
            if sp is not None and v(sp, "line") and v(sp, "lineRule", "auto") == "auto":
                b["line"] = round(int(v(sp, "line")) / 240, 2)
            elif sp is not None and v(sp, "line") and str(v(sp, "line")).isdigit() and 1 <= int(v(sp, "line")) / 20 <= 500:  # 고정 · 최소(pt)
                b["lineExact" if v(sp, "lineRule") == "exact" else "lineMin"] = round(int(v(sp, "line")) / 20, 1)
            for k in ("before", "after"):  # 문단 앞 · 뒤 간격(pt) - 문단(또는 사용자 스타일)이 직접 정한 것만
                x_ = v(sp, k) if sp is not None else None
                if x_ and str(x_).isdigit() and int(x_) / 20 <= 200 and v(sp, k + "Autospacing") not in ("1", "true", "on"):
                    b[k] = round(int(x_) / 20, 1)
            for k in ("keepNext", "keepLines"):
                if on(pp(k)):
                    b[k] = True
            tabs = pp("tabs")
            if tabs is not None and any(v(t, "val") != "clear" for t in tabs.findall(W + "tab")):
                self._lose("tabs")
            if pp("pBdr") is not None and len(pp("pBdr")):
                self._lose("pbdr")
            if v(pp("textDirection"), "val") in VERT:
                self._lose("vert")
        if ukey:  # 스타일이 정한 문단 서식은 문단에서 뺀다 - 문단이 직접 같은 값을 적었어도 같다(값이 다르면 문단 것이 남는다)
            sdef = self.user_styles[ukey]
            for k in ("align", "before", "after", "line", "indent", "first", "fill"):
                if k in b and k in sdef and b[k] == sdef[k]:
                    del b[k]
        runs, out, has_page, boxed, dropped, objs = [], [], False, [], False, []
        style_size = (self.user_styles[ukey].get("size") if ukey else None) or st.get("size")
        # 글이 있는 문단의 inline 그림은 그 자리의 글 조각(글자처럼 놓인 그림)으로, 그림만 있는 문단은 지금처럼 그림 블록으로
        inline_runs = _has_text(p)

        def flush():
            nonlocal runs, b
            bb = {**b, "runs": page_doc.norm_runs(runs)}
            runs = []
            out.append(bb)
            b = {**{k: x for k, x in b.items() if k not in ("id", "bm")}, "id": self.new_id()}  # 책갈피는 앞 문단에만

        bms, bm_ids = [], {}  # 이 문단의 책갈피 [이름, 시작 자리, 끝 자리, 끝 바로 앞이 캡션 번호인가, 그때의 블록]
        here = lambda: sum(len(x.get("t") or "") for x in runs if "t" in x)  # noqa: E731 - 지금 블록의 글 길이(책갈피 범위 재기)
        for ch in self._kids(p):
            if self._cm_marker(ch, b["id"]):
                continue
            if ch.tag == W + "bookmarkStart":
                n = ch.get(W + "name") or ""
                if self._bm_ok(n):
                    e_ = [n, here(), None, False, b]
                    bms.append(e_)
                    bm_ids[ch.get(W + "id")] = e_
                    if "bm" not in b:
                        b["bm"] = n  # 문단의 책갈피(문서 안 링크 · 상호 참조의 대상) - 문단에 하나 · 둘째부터는 별칭(문단 끝에서 정한다)
                elif n and not n.startswith("_"):
                    self._lose("bookmark")  # 쓸 수 없는 이름(_Toc · _GoBack 처럼 Word 가 단 것은 세지 않는다)
            elif ch.tag == W + "bookmarkEnd" and ch.get(W + "id") in bm_ids:
                e_ = bm_ids[ch.get(W + "id")]
                if e_[4] is b:
                    e_[2], e_[3] = here(), bool(runs and runs[-1].get("seq"))
            items = self._items(ch, style_size)
            for it in items:
                if "__fld" in it or "__instr" in it:  # 복합 필드 - 결과 글은 남기고(PAGE 만 지금처럼 쪽 번호 표시로) 명령은 버린다
                    top = self.fld[-1] if self.fld else None
                    if it.get("__fld") == "end" and top and top.get("atom") and not top.get("done"):  # 결과 글이 없던 필드 - 끝에서 조각 하나
                        runs.append(self._cm_mark({"t": page_doc.OBJ, **top["atom"]}))
                        top["done"] = True
                    has_page = self._field(it) or has_page
                    if self._ph_out:  # 머리말 필드 → 자리 표시 글
                        runs.append({"t": self._ph_out})
                        self._ph_out = None
                    continue
                vis, flink = self._fld_now()
                if not vis:
                    fa = next((f for f in reversed(self.fld) if f.get("atom") and f["res"]), None)
                    if fa and not fa.get("done") and "t" in it:  # 상호 참조 · 캡션 번호의 결과 글 → 필드 조각 하나(첫 결과 조각의 서식으로)
                        runs.append(self._cm_mark({**{k: x for k, x in it.items() if k not in ("t", "img")}, "t": page_doc.OBJ, **fa["atom"]}))
                        fa["done"] = True
                    continue  # 필드 명령 쪽(결과 전)의 글 · 쪽 번호 결과 글
                if flink and "t" in it and "link" not in it:
                    it = {**it, "link": flink}
                if "__dropped" in it:
                    dropped = True
                elif "__textbox" in it:  # 글 상자의 글 - 이 문단 뒤에 문단들로
                    self.cm_open.append([])
                    boxed += [x for q in self._kids(it["__textbox"]) if q.tag == W + "p" for x in self._story(self._para, q)[0] if x["type"] == "p" and x["runs"]]
                    self.cm_open.pop()
                elif "__cmref" in it:
                    if it["__cmref"] in self.cm_tid:
                        self.cm_where.setdefault(self.cm_tid[it["__cmref"]], b["id"])
                elif "__obj" in it:
                    objs.append(it["__obj"])
                elif "__fn" in it:  # 각주 - 바로 앞 글자에 단다(앞에 글이 없으면 표시 글자 ※ 를 둔다)
                    last = runs[-1] if runs and "t" in runs[-1] and runs[-1]["t"] and not runs[-1].get("fn") else None
                    nm = {"fn": it["__fn"], **({"fnr": it["__fnr"]} if it.get("__fnr") else {})}  # 각주 글 + 서식 조각(있으면)
                    if last is None:
                        runs.append({"t": "※", **nm})
                    elif len(last["t"]) > 1:
                        runs[-1] = {**last, "t": last["t"][:-1]}
                        runs.append({**last, "t": last["t"][-1], **nm})
                    else:
                        last.update(nm)
                elif "__en" in it:  # 미주 - 각주와 같이 바로 앞 글자에(그 글자에 각주가 있어도 된다 · 앞에 글이 없으면 ※). 묶음 블록은 page_doc.normalize 가 문서 끝에 둔다
                    last = runs[-1] if runs and "t" in runs[-1] and runs[-1]["t"] and not runs[-1].get("en") and not runs[-1].get("img") else None
                    nm = {"en": it["__en"], **({"enr": it["__enr"]} if it.get("__enr") else {})}
                    if last is None:
                        runs.append({"t": "※", **nm})
                    elif len(last["t"]) > 1:
                        head = {k: v for k, v in last.items() if k not in ("fn", "fnr")}  # 각주 번호는 조각 끝(끝 글자)에 있었다 - 끝 글자 쪽에 남긴다
                        runs[-1] = {**head, "t": last["t"][:-1]}
                        runs.append({**last, "t": last["t"][-1], **nm})
                    else:
                        last.update(nm)
                elif "__break" in it:
                    if runs:
                        flush()
                    out.append({"id": self.new_id("k"), "type": "break", "kind": it["__break"]})
                elif "__image" in it and inline_runs:
                    img = self._image(it["__image"], with_h=True)
                    if img:  # 크기가 0 인 것(w·h)은 빼고 - 없으면 그림 원래 크기
                        runs.append(self._cm_mark({"t": page_doc.OBJ, "img": {k: img[k] for k in ("src", "w", "h", "alt") if k in img and (k not in ("w", "h") or 0 < img[k] <= 2000)}}))
                elif "__image" in it:
                    img = self._image(it["__image"])
                    if img:
                        if runs:
                            flush()
                        if b.get("align") in ("left", "right"):
                            img["align"] = b["align"]
                        out.append(img)
                elif "__pic" in it and inline_runs:  # 미리 보기 그림(차트 · 포함 개체 · 옛 VML 그림) - __image 와 같은 자리 규칙
                    runs.append(self._cm_mark({"t": page_doc.OBJ, "img": it["__pic"]}))
                elif "__pic" in it:
                    if runs:
                        flush()
                    img = {"id": self.new_id("i"), "type": "image", **{k: x for k, x in it["__pic"].items() if k != "h"}}
                    if b.get("align") in ("left", "right"):
                        img["align"] = b["align"]
                    out.append(img)
                else:
                    runs.append(self._cm_mark(it))
        if bms:  # 책갈피 별칭 - 문단 전체를 감싼 것을 bm 으로(없으면 첫 것) · 나머지는 그 이름으로 잇고 범위 종류를 적는다(read 끝에서 참조를 고친다)
            total = here()
            grp = [e_ for e_ in bms if e_[4] is b]
            lab = lambda e_: e_[0].startswith("_RefL_")  # noqa: E731 - 이 앱이 내보낸 레이블 책갈피(머리부터 첫 캡션 번호까지) - 문단 bm 으로 쓰지 않는다
            full = [e_ for e_ in grp if e_[1] == 0 and (e_[2] is None or e_[2] >= total) and not lab(e_)]
            if grp:
                rest = [e_ for e_ in grp if not lab(e_)]
                prim = (full or rest)[0][0] if (full or rest) else "_Ref_" + grp[0][0][6:]  # 레이블 책갈피뿐이면 그 꼬리로 문단 전체 이름(_RefL_x → _Ref_x - 다시 내보내도 같은 이름)
                b["bm"] = prim
                for e_ in grp:
                    self.bm_alias[e_[0]] = prim
                    self.bm_kind[e_[0]] = "full" if e_ in full else "label" if lab(e_) or (e_[1] == 0 and e_[3]) else "part"
            for e_ in bms:
                if e_[4] is not b:  # 문단 가운데서 나뉜(그림 · 나누기) 앞 블록의 책갈피 - 그 블록의 bm 으로
                    tgt = e_[4].get("bm") or e_[0]
                    self.bm_alias[e_[0]] = tgt
                    self.bm_kind[e_[0]] = "full" if e_[0] == tgt else "part"
        if runs or not out:
            out.append({**b, "runs": page_doc.norm_runs(runs)})
        if (boxed or dropped) and not objs and len(out) == 1 and out[0]["type"] == "p" and not out[0]["runs"]:
            out = []  # 글 상자·떠 있는 개체만 붙어 있던 빈 문단은 남기지 않는다
        if objs:  # 개체는 이 문단에 맨다(도형만 붙어 있던 빈 문단도 매일 자리라 남긴다)
            host = next((x for x in out if x["type"] == "p"), None)
            if host is None:
                host = {"id": self.new_id(), "type": "p", "runs": []}
                out.insert(0, host)
            for o in objs:
                o["anchor"] = host["id"]
                self.objects.append(o)
        self._base = base_keep
        return out + boxed, has_page

    TBL_KEEP = {W + "b", W + "bCs", W + "i", W + "iCs", W + "color"}

    def _fix_refs(self, doc):
        """책갈피 별칭을 따라 상호 참조(ref.to) · 문서 안 링크(#…) · 각주 글 링크를 문단에 남긴 이름으로 바꾼다.
        "그림 1"만 감싼 책갈피를 가리키던 글 참조 = show label · 문단 일부를 감싼 책갈피의 글 참조 = 문단 전체 글로(경고 xref)."""
        alias, kind = self.bm_alias, self.bm_kind
        for _, b in page_doc.walk(doc):
            for r in b.get("runs") or [] if isinstance(b.get("runs"), list) else []:
                f = r.get("ref") if isinstance(r, dict) else None
                if isinstance(f, dict) and f.get("to") in alias:
                    k = kind.get(f["to"])
                    if f.get("show") != "page" and k == "label":
                        f["show"] = "label"
                    elif f.get("show") != "page" and k == "part":
                        self._lose("xref")
                    f["to"] = alias[f["to"]]
                for x in [r, *(r.get("fnr") or []), *(r.get("enr") or [])] if isinstance(r, dict) else []:
                    lk = x.get("link")
                    if isinstance(lk, str) and lk.startswith("#") and lk[1:] in alias:
                        x["link"] = "#" + alias[lk[1:]]
        for o in doc.get("objects") or []:  # 떠 있는 개체의 링크(0.26.61 - "#책갈피")도 같은 별칭으로
            lk = o.get("link") if isinstance(o, dict) else None
            if isinstance(lk, str) and lk.startswith("#") and lk[1:] in alias:
                o["link"] = "#" + alias[lk[1:]]

    def _bake_tbl_style(self, tbl, ts, rows):
        """표 스타일(tblStyle)의 조건부 서식을 칸 값으로 굽는다 - 표가 켠 것(tblLook: 첫 행 · 마지막 행 · 첫 열 · 마지막 열 · 가로/세로 줄무늬)만,
        Word 의 겹침 차례(표 전체 < 세로 줄무늬 < 가로 줄무늬 < 첫/마지막 열 < 첫/마지막 행 < 모서리 칸)로. 굽는 것 = 칸 채움(그 칸이 제 채움이 없을 때) ·
        글자 굵게 · 기울임 · 색(글 조각이 그 서식을 직접 적지 않았을 때). 선 · 글꼴 · 크기 · 문단 서식은 굽지 않고 센다(LOST tblstyle)."""
        chain, seen, sid = [], set(), ts
        while sid in self.styles and sid not in seen and self.styles[sid].get("kind") == "table":
            seen.add(sid)
            chain.append(self.styles[sid]["el"])
            sid = self.styles[sid].get("based")
        conds, lost = {}, 0
        for el in reversed(chain):  # 먼 기준 먼저 - 가까운 스타일이 덮는다
            parts = [("whole", el)] + [(x.get(W + "type"), x) for x in el.findall(W + "tblStylePr")]
            for typ, x in parts:
                fill = v(x.find(f"{W}tcPr/{W}shd"), "fill")
                rpr = x.find(W + "rPr")
                m = self._marks(rpr) if rpr is not None else {}
                got = conds.setdefault(typ, {})
                if fill and re.fullmatch(r"[0-9A-Fa-f]{6}", fill):
                    got["fill"] = "#" + fill.lower()
                for k in ("b", "i", "c"):
                    if rpr is not None and (rpr.find(W + {"b": "b", "i": "i", "c": "color"}[k]) is not None):
                        got[k] = m.get(k, False if k != "c" else None)
                if typ != "whole" and ((x.find(f"{W}tcPr/{W}tcBorders") is not None) or (rpr is not None and any(ch.tag not in self.TBL_KEEP for ch in rpr)) or x.find(W + "pPr") is not None):
                    lost += 1
        if lost:
            self._lose("tblstyle", lost)
        look = tbl.find(f"{W}tblPr/{W}tblLook")
        bits = 0x04A0  # Word 기본 - 첫 행 · 첫 열 · 세로 줄무늬 없음
        if look is not None:
            try:
                bits = int(v(look, "val", "0") or "0", 16) if v(look, "val") else 0
            except ValueError:
                bits = 0
            for attr, bit in (("firstRow", 0x20), ("lastRow", 0x40), ("firstColumn", 0x80), ("lastColumn", 0x100), ("noHBand", 0x200), ("noVBand", 0x400)):
                a = v(look, attr)
                if a is not None:
                    bits = bits | bit if a in ("1", "true", "on") else bits & ~bit
        f_row, l_row, f_col, l_col, hband, vband = bits & 0x20, bits & 0x40, bits & 0x80, bits & 0x100, not bits & 0x200, not bits & 0x400
        if not any(k != "whole" for k in conds) and not conds.get("whole"):
            return
        nrow = len(rows)
        ncol = max((sum(c.get("colspan", 1) for c in r["cells"]) for r in rows), default=0)
        busy = {}
        for ri, row in enumerate(rows):
            col = 0
            for c in row["cells"]:
                while busy.get(col, 0) > 0:
                    col += 1
                span, last_c = c.get("colspan", 1), col + c.get("colspan", 1) - 1
                order = ["whole"]
                bc = col - (1 if f_col else 0)
                if vband and not (f_col and col == 0) and not (l_col and last_c == ncol - 1) and bc >= 0:
                    order.append("band1Vert" if bc % 2 == 0 else "band2Vert")
                br = ri - (1 if f_row else 0)
                if hband and not (f_row and ri == 0) and not (l_row and ri == nrow - 1) and br >= 0:
                    order.append("band1Horz" if br % 2 == 0 else "band2Horz")
                if f_col and col == 0:
                    order.append("firstCol")
                if l_col and last_c == ncol - 1:
                    order.append("lastCol")
                if f_row and ri == 0:
                    order.append("firstRow")
                if l_row and ri == nrow - 1:
                    order.append("lastRow")
                corner = {(True, True): "nwCell", (True, False): "neCell", (False, True): "swCell", (False, False): "seCell"}
                if (f_row and ri == 0 or l_row and ri == nrow - 1) and (f_col and col == 0 or l_col and last_c == ncol - 1):
                    order.append(corner[(ri == 0, col == 0)])
                got = {}
                for typ in order:
                    got.update(conds.get(typ) or {})
                if got.get("fill") and "fill" not in c and got["fill"] not in ("#ffffff", "#auto"):
                    c["fill"] = got["fill"]
                marks = {k: got[k] for k in ("b", "i", "c") if got.get(k)}
                if marks:
                    for b in c.get("blocks") or []:
                        if isinstance(b.get("runs"), list):
                            b["runs"] = page_doc.norm_runs([{**{k: x for k, x in marks.items() if k not in r}, **r} if not r.get("img") else r for r in b["runs"]])
                if c.get("rowspan", 1) > 1:
                    for k in range(span):
                        busy[col + k] = c["rowspan"]
                col += span
            for k in list(busy):
                busy[k] -= 1

    def _table(self, tbl):
        if tbl.find(f"{W}tblPr/{W}tblpPr") is not None:
            self._lose("float_tbl")
        ts = v(tbl.find(f"{W}tblPr/{W}tblStyle"), "val")
        grid = [int(g.get(W + "w", "0") or 0) for g in tbl.findall(f"{W}tblGrid/{W}gridCol")]
        rows, open_cells = [], {}  # open_cells[열] = 세로로 이어지는 칸(restart 한 칸)
        for tr in self._cm_kids(tbl, "tr"):
            row = {"id": self.new_id("r"), "cells": []}
            if tr.find(f"{W}trPr/{W}tblHeader") is not None:
                row["head"] = True
            if on(tr.find(f"{W}trPr/{W}cantSplit")):
                row["cantSplit"] = True  # 행을 쪽에서 나누지 않음(Word - 화면은 원래 행을 나누지 않는다)
            try:  # 행 높이(최소 · 고정 모두 최소 높이로 읽는다)
                rh = float(v(tr.find(f"{W}trPr/{W}trHeight"), "val", "0") or 0) / TW
            except ValueError:
                rh = 0
            if rh >= 1:
                row["h"] = round(rh, 1)
            col = 0
            for tc in self._cm_kids(tr, "tc"):
                pr = tc.find(W + "tcPr")
                span = int(v(pr.find(W + "gridSpan"), "val", "1") or 1) if pr is not None else 1
                vm = pr.find(W + "vMerge") if pr is not None else None
                if vm is not None and v(vm, "val", "continue") != "restart":  # 위 칸에 이어진다
                    if col in open_cells:
                        open_cells[col]["rowspan"] = open_cells[col].get("rowspan", 1) + 1
                    col += span
                    continue
                cell = {"id": self.new_id("c"), "blocks": self._blocks(tc, nested=True)}
                if span > 1:
                    cell["colspan"] = span
                fill = v(pr.find(W + "shd"), "fill") if pr is not None else None
                if fill and re.fullmatch(r"[0-9A-Fa-f]{6}", fill) and fill.lower() not in ("ffffff", "f0f0f0"):
                    cell["fill"] = "#" + fill.lower()
                tb_ = pr.find(W + "tcBorders") if pr is not None else None
                if tb_ is not None:  # 칸별 테두리 - 없음(nil·none) · 굵게(1pt 넘음)만 옮긴다(보통 굵기는 표의 테두리 그대로)
                    cb = {}
                    for s in ("top", "left", "bottom", "right"):
                        e = tb_.find(W + s)
                        if e is None:
                            continue
                        val, sz = v(e, "val", ""), v(e, "sz", "0") or "0"
                        clr = v(e, "color", "") or ""
                        hexc = "#" + clr.lower() if re.fullmatch(r"[0-9A-Fa-f]{6}", clr) else None
                        if val in ("nil", "none"):
                            cb[s] = "none"
                        elif val in ("dashed", "dotted", "double", "dashSmallGap", "dotDash") or (sz.isdigit() and int(sz) > 8 and (int(sz) != 12 or (hexc and hexc != "#333333"))) or (hexc and hexc not in ("#333333", "#000000", "#8a8a8a") and sz.isdigit() and int(sz) > 0):
                            o = {}  # 굵기·색·종류를 적은 변(보통 굵기의 검정·회색 실선은 표의 테두리 그대로)
                            if sz.isdigit() and int(sz) > 0:
                                o["w"] = max(0.25, min(6, round(int(sz) / 8 * 4) / 4))
                            if hexc and hexc not in ("#000000",):
                                o["c"] = hexc
                            d2 = {"dashed": "dash", "dashSmallGap": "dash", "dotDash": "dash", "dotted": "dot", "double": "double"}.get(val)
                            if d2:
                                o["dash"] = d2
                            cb[s] = o if o else "thick"
                        elif sz.isdigit() and int(sz) > 8:
                            cb[s] = "thick"
                    if cb:
                        cell["border"] = cb
                va = v(pr.find(W + "vAlign"), "val") if pr is not None else None
                if va in ("center", "bottom"):
                    cell["valign"] = "middle" if va == "center" else "bottom"
                cmar = pr.find(W + "tcMar") if pr is not None else None
                if cmar is not None:  # 그 칸만의 여백 - 네 변이 같으면 pad · 다르면 pads(적지 않은 변은 0)
                    cws = [v(cmar.find(W + s), "w", "") or v(cmar.find(W + alt), "w", "") for s, alt in (("top", "top"), ("left", "start"), ("bottom", "bottom"), ("right", "end"))]
                    if all(x and x.isdigit() for x in cws) and len(set(cws)) == 1:
                        cell["pad"] = max(0, min(10, round(int(cws[0]) / 56.6929, 1)))
                    elif any(x and x.isdigit() for x in cws):
                        t_, l_, b_, r_ = (max(0, min(10, round(int(x) / 56.6929, 1))) if x and x.isdigit() else 0 for x in cws)
                        cell["pads"] = {"t": t_, "r": r_, "b": b_, "l": l_}
                tdir = v(pr.find(W + "textDirection"), "val") if pr is not None else None
                if tdir in ("tbRl", "tbRlV", "tb", "tbV", "btLr", "lrTbV", "tbLrV"):
                    cell["dir"] = "vert"  # 칸 글 방향 - 세로
                    if tdir in ("btLr",):
                        self._lose("vert_up")
                if vm is not None:
                    open_cells[col] = cell
                else:
                    open_cells.pop(col, None)
                row["cells"].append(cell)
                col += span
            if row["cells"]:
                rows.append(row)
        ncol = len(grid) or max((sum(c.get("colspan", 1) for c in r["cells"]) for r in rows), default=1)
        total = sum(grid) or ncol
        cols = [round(g / total * 100, 1) for g in grid] if grid and total else [round(100 / ncol, 1)] * ncol
        if ts and self.styles.get(ts, {}).get("kind") == "table":
            self._bake_tbl_style(tbl, ts, rows)  # 표 스타일의 조건부 서식(첫 행 · 줄무늬 등) → 칸 채움 · 글 서식(Word 충실도 3-4)
        if rows and rows[0].get("head"):  # (테두리 있는 표) 머리글 칸의 굵게는 내보낼 때 다시 붙는다 - 문서에는 남기지 않는다
            for c in rows[0]["cells"]:
                for b in c["blocks"]:
                    for r in b.get("runs", []):
                        r.pop("b", None)
                    if "runs" in b:
                        b["runs"] = page_doc.norm_runs(b["runs"])
        out = {"id": self.new_id("t"), "type": "table", "cols": cols, "rows": rows}
        tw_ = tbl.find(f"{W}tblPr/{W}tblW")  # 표 너비 - 본문 너비의 %(pct)로 적힌 것만 읽는다(절대 너비는 본문 너비에 맞춤 그대로)
        if tw_ is not None and v(tw_, "type") == "pct":
            raw = str(v(tw_, "w", "") or "")
            try:
                pct = float(raw[:-1]) if raw.endswith("%") else float(raw) / 50
            except ValueError:
                pct = 100
            if 10 <= pct < 100:
                out["width"] = round(pct)
                jc = v(tbl.find(f"{W}tblPr/{W}jc"), "val")
                if jc in ("center", "right", "end"):
                    out["align"] = "center" if jc == "center" else "right"
        ti = tbl.find(f"{W}tblPr/{W}tblInd")  # 왼쪽에서 들여쓰기 - 절대값(dxa)이고 왼쪽 정렬일 때만(가운데·오른쪽 표에서는 뜻이 없다)
        if ti is not None and v(ti, "type", "dxa") == "dxa" and "align" not in out and v(tbl.find(f"{W}tblPr/{W}jc"), "val") not in ("center", "right", "end"):  # 본문 너비 표는 align 을 안 적으므로 jc 를 직접 본다
            try:
                mmv = round(float(v(ti, "w", "0") or 0) / 1440 * 25.4, 1)
            except ValueError:
                mmv = 0
            if 0.5 <= mmv <= 100:  # 0.5mm 미만은 워드가 칸 여백 맞춤으로 넣는 작은 값 - 들여쓰기로 보지 않는다
                out["indent"] = mmv
        tb = tbl.find(f"{W}tblPr/{W}tblBorders")
        if tb is not None:  # 테두리 - 바깥이 없으면 배치용 표(none), 칸 사이 세로선만 있으면 inner-v
            has = lambda s: tb.find(W + s) is not None and v(tb.find(W + s), "val", "nil") not in ("nil", "none")  # noqa: E731
            if not any(has(s) for s in ("top", "left", "bottom", "right", "insideH")):
                out["border"] = "inner-v" if has("insideV") else "none"
            ref = next((tb.find(W + s) for s in ("insideH", "top", "insideV") if has(s)), None)  # 선 굵기·색 - 기본(.5pt 회색·검정)이 아니면 옮긴다
            if ref is not None:
                ln, sz, col = {}, v(ref, "sz", "") or "", v(ref, "color", "") or ""
                if sz.isdigit() and int(sz) not in (0, 4):
                    ln["w"] = max(0.25, min(6, round(int(sz) / 8 * 4) / 4))
                if re.fullmatch(r"[0-9A-Fa-f]{6}", col) and col.lower() not in ("8a8a8a", "000000"):
                    ln["c"] = "#" + col.lower()
                if ln:
                    out["line"] = ln
        mar = tbl.find(f"{W}tblPr/{W}tblCellMar")
        if mar is not None:  # 칸 여백 - 네 변이 같은 값으로 적혀 있을 때만(우리가 내보낸 것 · 워드에서 고르게 준 것)
            ws = [v(mar.find(W + s), "w", "") for s in ("top", "left", "bottom", "right")]
            if all(x and x.isdigit() for x in ws) and len(set(ws)) == 1:
                out["pad"] = max(0, min(10, round(int(ws[0]) / 56.6929, 1)))
        self._fold_table_fills(out)
        return out if rows else None

    @staticmethod
    def _fold_table_fills(t):
        """칸마다 같은 채움이 규칙대로 들어 있으면 표 속성으로 접는다 - 내보내기(export_docx)가 headFill · band 를 칸 음영으로 풀어 쓰므로 그 반대.
        머리글: 머리글 행의 모든 칸이 같은 색(테두리 모든 칸일 때만 - 내보낼 때도 그때만 칠한다) → headFill.
        줄무늬: 본문 둘째·넷째… 행의 모든 칸이 #f5f5f5(본문 2행 이상 - 첫째·셋째… 행에 따로 준 칸 채움은 그대로 둔다) → band. 규칙에서 하나라도 벗어나면 칸 채움 그대로 둔다"""
        rows = t.get("rows") or []
        head = [r for r in rows if r.get("head")]
        body = [r for r in rows if not r.get("head")]
        if head and t.get("border", "all") == "all":
            fills = {c.get("fill") for r in head for c in r["cells"]}
            if len(fills) == 1 and None not in fills:
                t["headFill"] = fills.pop()
                for r in head:
                    for c in r["cells"]:
                        c.pop("fill", None)
        if len(body) >= 2:
            odd = [c for i, r in enumerate(body) if i % 2 == 1 for c in r["cells"]]
            if odd and all(c.get("fill") == "#f5f5f5" for c in odd):
                t["band"] = True
                for c in odd:
                    c.pop("fill", None)

    # ---- 자동 목차(DOCX 충실도 12) - 목차 콘텐츠 컨트롤 · TOC 필드 구간 → toc 블록(결과 문단은 버린다 - 항목은 화면이 제목에서 만든다)
    @staticmethod
    def _fld_tokens(p):
        """문단 안의 복합 필드 표지를 문서 차례로 - [("begin"|"separate"|"end", None) | ("instr", 글)]."""
        out = []
        for el in p.iter():
            if el.tag == W + "fldChar":
                out.append((v(el, "fldCharType"), None))
            elif el.tag == W + "instrText":
                out.append(("instr", el.text or ""))
        return out

    @staticmethod
    def _toc_start(tokens):
        """TOC 필드가 시작하는 표지 자리와 명령 글 - (자리, 명령) | (None, None)."""
        for k, (kind, _) in enumerate(tokens):
            if kind == "begin":
                j, parts = k + 1, []
                while j < len(tokens) and tokens[j][0] == "instr":
                    parts.append(tokens[j][1])
                    j += 1
                instr = "".join(parts)
                if re.match(r"\s*TOC\b", instr):
                    return k, instr
        return None, None

    def _toc_block(self, instr, title=None):
        m = re.search(r'\\o\s+"?(\d)\s*-\s*(\d)', instr or "")
        lv = max(1, min(6, int(m.group(2)))) if m else page_doc.TOC_LEVELS
        b = {"id": self.new_id("toc"), "type": "toc"}
        if lv != page_doc.TOC_LEVELS:
            b["levels"] = lv
        if title is not None and title != page_doc.TOC_TITLE:
            b["title"] = title[:100]
        return b

    def _toc_sdt(self, sdt):
        """목차 콘텐츠 컨트롤 → toc 블록. 제목 = 필드 앞 문단의 글(Word 의 TOC Heading - "목차" 면 기본 · 없으면 제목 없음)."""
        body = sdt.find(W + "sdtContent")
        title, instr = "", ""
        for p in ([] if body is None else [q for q in self._kids(body) if q.tag == W + "p"]):
            k, ins = self._toc_start(self._fld_tokens(p))
            if k is not None:
                instr = ins
                break
            t = " ".join("".join(x.text or "" for x in p.iter(W + "t")).split())
            if t and not title:
                title = t
        return self._toc_block(instr, title)

    def _blocks(self, parent, nested=False):
        out, page_field, after_table = [], False, False
        toc_depth = 0  # TOC 필드 구간(콘텐츠 컨트롤 없이 문단에 바로 든 것) - 끝 표지까지의 남은 깊이
        for ch in self._kids(parent, keep_toc=not nested):
            if self._cm_marker(ch, None):  # 문단 사이(본문 · 칸 단계)의 범위 표시
                continue
            if ch.tag == W + "sdt":  # 목차 콘텐츠 컨트롤(_kids 가 풀지 않고 낸 것)
                out.append(self._toc_sdt(ch))
                continue
            if ch.tag == W + "p" and not nested:
                tk = self._fld_tokens(ch)
                if toc_depth > 0:  # 목차 결과 문단 - 버린다(끝 표지에서 구간이 닫힌다)
                    toc_depth += sum(1 if kd == "begin" else -1 if kd == "end" else 0 for kd, _ in tk)
                    continue
                k, ins = self._toc_start(tk)
                if k is not None:
                    out.append(self._toc_block(ins))
                    if "title" not in out[-1]:
                        out[-1]["title"] = ""  # 콘텐츠 컨트롤 없는 목차는 제목 문단이 따로 없다(제목 없음)
                    toc_depth = sum(1 if kd == "begin" else -1 if kd == "end" else 0 for kd, _ in tk[k:])
                    continue
            if ch.tag == W + "p":
                bs, hp = self._para(ch)
                # 표 바로 뒤의 빈 문단 하나는 Word 형식이 요구하는 자리(표 뒤에는 문단이 있어야 한다 - export_docx 가 넣는다)라 옮기지 않는다
                if after_table and len(bs) == 1 and bs[0]["type"] == "p" and not bs[0]["runs"] and set(bs[0]) <= {"id", "type", "runs"}:
                    after_table = False
                    continue
                after_table = False
                sp = None if nested else ch.find(f"{W}pPr/{W}sectPr")
                if sp is not None:  # 구역의 끝 - 이 문단까지가 한 구역(빈 문단이면 구역을 닫으려고 둔 것이라 버린다)
                    if len(bs) == 1 and bs[0]["type"] == "p" and not bs[0]["runs"]:
                        bs = []
                    out += bs
                    self._sect_ends.append((len(out), sp))
                    page_field = page_field or hp
                    continue
                out += bs
                page_field = page_field or hp
            elif ch.tag == W + "tbl":
                if nested:
                    self._warn("표 안의 표는 글만 옮겼다")
                    for p in ch.iter(W + "p"):
                        out += self._para(p)[0]
                else:
                    t = self._table(ch)
                    if t:
                        out.append(t)
                        after_table = True
        if nested:
            out = [b for b in out if b["type"] != "break"]
            while len(out) > 1 and out[-1]["type"] == "p" and not out[-1]["runs"]:  # 칸 끝의 빈 문단(표 형식이 요구하는 것)은 뺀다
                out.pop()
        self.page_field = page_field
        return out

    def _hf(self, sect, kind, typ="default"):
        """머리말·꼬리말(typ = default | first | even) → (블록들, 쪽 번호 위치 | None, "n / N" 인가). 그 종류의 참조가 없으면 블록 None.
        필드는 자리 표시로({page} {pages} {date} {title}) - 자리 표시 {page}(또는 "{page} / {pages}")만 있는 문단은 쪽 번호 표시로 바꾼다(전과 같다)."""
        for ref in sect.findall(W + f"{kind}Reference") if sect is not None else []:
            if ref.get(W + "type", "default") != typ:
                continue
            target = self.rels.get(ref.get(R + "id"), (None, False))[0]
            x = self._xml("word/" + target) if target else None
            if x is None:
                continue
            blocks, pos, total = [], None, False
            self.cm_open.append([])  # 머리말·꼬리말은 댓글을 받지 않는다 - 바깥 범위가 새어 들지 않게(안의 범위 표시는 버린다)
            keep_fld, self.fld = self.fld, []  # 머리말 안 필드는 제 목록
            self.in_hf += 1
            for p in [q for q in self._kids(x) if q.tag == W + "p"]:
                bs, hp = self._para(p)
                for b0 in bs:
                    if b0.get("runs"):
                        b0["runs"] = page_doc.norm_runs([{k: v for k, v in r.items() if k != "cm"} for r in b0["runs"]])
                bs = [b for b in bs if b["type"] == "p"]
                for b0 in bs:
                    tx = re.sub(r"\s+", " ", page_doc.runs_text(b0["runs"])).strip()
                    if pos is None and re.fullmatch(r"\{page\}( ?/ ?\{pages\})?", tx):  # 쪽 번호만 있는 문단 → 쪽 번호 표시(자리 = 그 문단 정렬)
                        pos = f"{kind}-{b0.get('align') or 'left'}".replace("justify", "left").replace("distribute", "left")
                        total = "{pages}" in tx
                        b0["runs"] = []
                    elif hp and pos is None and not tx:
                        pos = f"{kind}-{b0.get('align') or 'left'}".replace("justify", "left").replace("distribute", "left")
                blocks += [b for b in bs if b["runs"]]
            self.in_hf -= 1
            self.cm_open.pop()
            self.fld = keep_fld
            return blocks, pos, total
        return None, None, False

    def read(self):
        x = self._xml("word/document.xml")
        if x is None or x.find(W + "body") is None:
            raise ValueError("Word 문서가 아니다(word/document.xml 없음)")
        body = x.find(W + "body")
        self.bm_names = {b_.get(W + "name") for b_ in body.iter(W + "bookmarkStart") if b_.get(W + "name")}
        instr = "".join([t.text or "" for t in body.iter(W + "instrText")] + [" " + (f.get(W + "instr") or "") + " " for f in body.iter(W + "fldSimple")])
        self.bm_refd = set(re.findall(r"\b(?:PAGEREF|REF)\s+([^\s\\\"]+)", instr)) | set(re.findall(r'HYPERLINK\s+\\l\s+"([^"]+)"', instr))
        self.bm_refd |= {h.get(W + "anchor") for h in body.iter(W + "hyperlink") if h.get(W + "anchor")}
        for hl in body.iter(A + "hlinkClick"):  # 그림 · 도형 링크(0.26.61)가 "#책갈피" 관계로 가리키는 이름도(Word 가 숨겨 단 _Ref… 이어도 옮긴다)
            t = self.rels.get(hl.get(R + "id"), (None, False))[0] or ""
            if t.startswith("#") and len(t) > 1:
                self.bm_refd.add(t[1:])
        for part in ("footnotes", "endnotes"):  # 각주 · 미주 글의 문서 안 링크가 가리키는 책갈피도
            px = self._xml(f"word/{part}.xml")
            if px is not None:
                self.bm_refd |= {h.get(W + "anchor") for h in px.iter(W + "hyperlink") if h.get(W + "anchor")}
        blocks = self._blocks(body)
        sects = [s for s in body.iter(W + "sectPr")]
        sect = body.find(W + "sectPr") if body.find(W + "sectPr") is not None else (sects[-1] if sects else None)

        def cols_of(s):
            c = s.find(W + "cols") if s is not None else None
            try:
                n = int(v(c, "num", "1") or 1) if c is not None else 1
            except ValueError:
                n = 1
            if n <= 1:
                return None
            if n > 4:
                self.lost["cols5"] = 1
            gap = mm(v(c, "space"))
            out = {"count": min(4, n), "gap": max(0, min(50, round(gap))) if gap else 8}
            if (v(c, "sep") or "").lower() in ("1", "true", "on"):  # 단 사이 구분선
                out["line"] = True
            if (v(c, "equalWidth") or "").lower() in ("0", "false", "off") and n <= 4:  # 너비가 다른 단 - w:col 너비들을 비율로(가장 좁은 단 = 1 · 거의 같으면 같은 너비)
                try:
                    ws = [int(v(x, "w") or 0) for x in c.findall(W + "col")]
                except ValueError:
                    ws = []
                if len(ws) == n and min(ws) > 0 and max(ws) / min(ws) > 1.01:
                    r = [round(x / min(ws), 2) for x in ws]
                    if min(r) / sum(r) >= 0.15:
                        out["widths"] = r
                    else:
                        self._warn("단 너비가 너무 좁은 단이 있다 - 같은 너비 단으로 옮겼다")
            return out
        # 구역 - 구역마다 단이 다를 수 있다. 구역 i 의 설정은 그 구역을 닫는 sectPr 에 있다(마지막 구역 = 본문 끝의 sectPr). 용지·여백은 마지막 구역 것만 옮긴다
        ends = self._sect_ends
        order = [sp for _, sp in ends] + [sect]
        if len({(s.find(W + "pgSz").get(W + "w"), s.find(W + "pgSz").get(W + "h")) for s in order if s is not None and s.find(W + "pgSz") is not None}) > 1:
            self._warn("구역마다 용지가 다르다 - 쪽 설정은 마지막 구역 것만 옮겼다")
        for k in range(len(ends) - 1, -1, -1):  # 뒤에서부터 끼운다(앞의 색인이 그대로)
            at, _ = ends[k]
            nxt, cur = order[k + 1], order[k]
            ins = []
            typ = nxt.find(W + "type") if nxt is not None else None
            if (typ.get(W + "val") if typ is not None else "nextPage") != "continuous":
                ins.append({"id": self.new_id("k"), "type": "break", "kind": "page"})
            if cols_of(nxt) != cols_of(cur):
                ins.append({"id": self.new_id("k"), "type": "break", "kind": "section", "columns": cols_of(nxt) or {"count": 1}})
            blocks[at:at] = ins
        page = {}
        if order and cols_of(order[0]):
            page["columns"] = cols_of(order[0])
        if sect is not None:
            sz, mar = sect.find(W + "pgSz"), sect.find(W + "pgMar")
            if sz is not None:
                w, h = mm(v(sz, "w")), mm(v(sz, "h"))
                land = v(sz, "orient") == "landscape" or (w and h and w > h)
                if w and h:
                    pw, ph = (h, w) if land else (w, h)
                    name = next((k for k, (a, b) in page_doc.SIZES.items() if abs(a - pw) < 1.5 and abs(b - ph) < 1.5), None)
                    page["size"] = name or {"w": round(pw), "h": round(ph)}
                    page["orient"] = "landscape" if land else "portrait"
            if mar is not None:
                m = {k: mm(v(mar, n)) for k, n in (("t", "top"), ("r", "right"), ("b", "bottom"), ("l", "left"))}
                if all(x is not None for x in m.values()):
                    page["margin"] = {k: max(0, min(150, round(abs(x)))) for k, x in m.items()}
            number = None
            # 머리말·꼬리말 - Word 는 뒤 구역이 '앞과 같게'이면 그 구역에 참조를 적지 않는다(앞 구역 것을 이어 쓴다).
            #   그래서 마지막 구역에 없으면 앞 구역으로 거슬러 올라가 가장 가까운 것을 쓴다(전에는 마지막 구역만 봐서, 구역이 여럿이고 머리말이 첫 구역에만 있는 문서는 머리말·쪽 번호가 빠졌다)
            chain = [sect] + [x for x in reversed(sects) if x is not sect]
            total = False
            for kind in ("header", "footer"):
                bs, pos = [], None
                for sx in chain:
                    bs, pos, tt = self._hf(sx, kind)
                    if bs or pos:
                        total = total or (tt and bool(pos))
                        break
                page[kind] = {"blocks": bs or []}
                number = number or pos
            if number:
                page["number"] = {"show": True, "pos": number, **({"total": True} if total else {})}
            # 첫 쪽 다르게(titlePg - 문서 첫 쪽이 든 첫 구역 것) · 짝수 쪽 다르게(settings evenAndOddHeaders) - 참조가 없으면 빈 머리말(Word 도 비워 보인다)
            first_sect = order[0] if order and order[0] is not None else sect
            st_x = self._xml("word/settings.xml")
            variants = [("first", on(first_sect.find(W + "titlePg")), [first_sect] + [s_ for s_ in chain if s_ is not first_sect]),
                        ("even", st_x is not None and on(st_x.find(W + "evenAndOddHeaders")), chain)]
            for var, want, ch_ in variants:
                if not want:
                    continue
                hv = {}
                for kind in ("header", "footer"):
                    bs, pos = None, None
                    for sx in ch_:
                        bs, pos, tt = self._hf(sx, kind, var)
                        if bs is not None:
                            break
                    hv[kind] = {"blocks": bs or []}
                    if var == "first" and pos:
                        hv["number"] = True
                page[var] = hv
            pn = sect.find(W + "pgNumType") if first_sect is None else (first_sect.find(W + "pgNumType") if first_sect.find(W + "pgNumType") is not None else sect.find(W + "pgNumType"))
            if pn is not None:  # 쪽 번호 꼴 · 첫 쪽 번호
                fmt = {"lowerRoman": "lowerRoman", "upperRoman": "upperRoman", "lowerLetter": "lowerLetter", "upperLetter": "upperLetter", "numberInDash": "dash"}.get(v(pn, "fmt"))
                st_ = v(pn, "start")
                extra = {**({"fmt": fmt} if fmt else {}), **({"start": int(st_)} if st_ and st_.isdigit() and int(st_) != 1 and int(st_) <= 9999 else {})}
                if extra:
                    page["number"] = {**(page.get("number") or {"show": False, "pos": "footer-center"}), **extra}
        # 개체는 본문 맨 위 단계의 문단에만 맬 수 있다 - 표 칸·머리말·글 상자 안에 있던 도형은 옮기지 못한다
        top = {b["id"] for b in blocks if b.get("type") == "p"}
        objects = [o for o in self.objects if o.get("anchor") in top]
        if len(objects) != len(self.objects):
            self._warn("표 칸·머리말 안의 도형은 옮기지 않았다")
        self._sect_lost(order, x, page)
        self._fix_refs({"blocks": blocks, "page": page, "objects": objects})
        self._list_runs(blocks)
        _strip_starts(blocks)
        for b in blocks:
            for r in b.get("rows") or [] if b.get("type") == "table" else []:
                for c in r["cells"]:
                    self._list_runs(c["blocks"])
                    _strip_starts(c["blocks"])
        for key in LOST:  # 종류별로 센 것 - 한 줄씩(LOST 차례)
            if self.lost.get(key):
                self._warn(LOST[key].format(n=self.lost[key]))
        return {"page": page, "blocks": blocks, "objects": objects, "comments": self.cm_threads, "styles": self.user_styles}

    def _list_runs(self, blocks):
        """번호 목록의 이어 매기기 · 새로 시작 - Word 는 번호를 번호 정의(abstractNum)마다 센다: 같은 정의의 다른 numId 라도 시작 값 덮어쓰기(startOverride)가
        없으면 이어 세고, 있으면 그 단계부터 다시 센다. 모형은 이어진 목록 문단이 한 목록이라 - 이어진 묶음 가운데서 정의가 바뀌거나 덮어쓴 numId 로 바뀌면 restart,
        끊긴 뒤 같은 정의를 이어 쓰면(같은 numId 이거나 덮어쓰기 없음) cont 를 단다."""
        prev_list, cur, last = False, None, None  # cur · last = (abs, numId) - 지금 묶음의 마지막 번호 · 끊기기 전 마지막 번호
        for b in blocks:
            ls = b.get("list") if b.get("type") == "p" else None
            if not ls:
                if prev_list and cur:
                    last = cur
                prev_list, cur = False, None
                continue
            got = self.list_nid.get(b.get("id"))
            if ls.get("kind") == "number" and got:
                nid, lv = got
                nx = self.numx.get(nid) or {}
                now = (nx.get("abs"), nid)
                if prev_list and cur and (now[0] != cur[0] or (nid != cur[1] and lv in (nx.get("ovr") or {}))):
                    ls["restart"] = True
                elif not prev_list and last and now[0] == last[0] and (nid == last[1] or lv not in (nx.get("ovr") or {})):
                    ls["cont"] = True
                cur = now
            prev_list = True

    def _sect_lost(self, order, doc_x, page):
        """구역 설정 - 쪽 테두리 · 줄 번호(첫 구역 것 - 문서 전체에 하나) · 쪽 배경색을 page 에 옮기고, 옮기지 않는 것(세로쓰기 · 변마다 다른 테두리 등)을 센다."""
        for s in order:
            if s is None:
                continue
            pb = s.find(W + "pgBorders")
            if pb is not None and "border" not in page:
                sides = [x for x in (pb.find(W + k) for k in ("top", "left", "bottom", "right")) if x is not None and v(x, "val") not in (None, "nil", "none")]
                if sides:
                    x0 = sides[0]
                    try:
                        w = max(0.25, min(6.0, int(v(x0, "sz", "4") or 4) / 8))
                        sp = max(0, min(31, int(v(x0, "space", "0") or 0)))
                    except ValueError:
                        w, sp = 0.5, 0
                    c = v(x0, "color") or "000000"
                    dash = {"single": "single", "thick": "single", "double": "double", "dotted": "dot", "dashed": "dash", "dashSmallGap": "dash", "dotDash": "dash"}.get(v(x0, "val"))
                    page["border"] = {"w": w, "c": "#" + (c.lower() if re.fullmatch(r"[0-9A-Fa-f]{6}", c) else "000000"), **({"dash": dash} if dash and dash != "single" else {}),
                                      "space": sp, **({"from": "text"} if (v(pb, "offsetFrom") or "text") == "text" else {})}
                    same = lambda a, b: all(v(a, k) == v(b, k) for k in ("val", "sz", "color", "space"))  # noqa: E731
                    if len(sides) != 4 or not all(same(x0, x) for x in sides) or dash is None:
                        self.lost["pgborder"] = 1
            ln = s.find(W + "lnNumType")
            if ln is not None and "lineNum" not in page:
                try:
                    by, st = int(v(ln, "countBy", "1") or 1), int(v(ln, "start", "0") or 0) + 1
                except ValueError:
                    by, st = 1, 1
                rs = {"newSection": "section", "continuous": "continuous"}.get(v(ln, "restart"))
                dist = mm(v(ln, "distance"))
                if 1 <= by <= 100:
                    page["lineNum"] = {"by": by, **({"start": min(32767, st)} if st > 1 else {}), **({"restart": rs} if rs else {}), **({"dist": round(min(50, dist), 1)} if dist else {})}
                    self.lost["lnnum"] = 1
            if v(s.find(W + "textDirection"), "val") in VERT:
                self._lose("vert")
        bg = doc_x.find(W + "background")
        col = (v(bg, "color") or "ffffff") if bg is not None else "ffffff"
        if re.fullmatch(r"[0-9A-Fa-f]{6}", col) and col.lower() != "ffffff":
            page["bg"] = "#" + col.lower()
        if bg is not None and len(bg):
            self.lost["bg"] = 1  # 그림 · 그라데이션 채우기(v:background) - 색만


def _strip_starts(blocks):
    """번호 목록의 시작 값(start)은 그 단계 번호를 처음 세는 문단에만 남긴다 - 번호 정의의 start 가 단계의 모든 문단에 붙어 들어오는데,
    모형에서 start 는 그 단계 번호가 아직 없을 때만 쓰인다(page_doc.list_markers). 앞 목록에 이어 쓰는(cont) 문단 · 목록 가운데 문단에 남기면
    보이는 번호는 같아도 원래 없던 필드가 생긴다(왕복이 달라진다). list_markers 와 같은 셈으로 '번호가 이미 있는' 문단에서 뺀다."""
    counts, prev, saved = {}, None, None
    for b in blocks:
        ls = b.get("list") if isinstance(b, dict) and b.get("type") == "p" else None
        if not ls:
            if prev is not None:
                saved = counts
            counts, prev = {}, None
            continue
        lv = ls.get("level", 0)
        if prev is None and ls.get("cont") and saved is not None:
            counts = dict(saved)
        elif prev is None or ls.get("restart"):
            counts = {}
        for k in [k for k in counts if k > lv]:
            del counts[k]
        if ls.get("kind") == "number":
            if lv in counts:
                ls.pop("start", None)  # 이미 세는 중 - 시작 값은 쓰이지 않는다
                counts[lv] += 1
            else:
                counts[lv] = ls.get("start", 1)
        prev = ls


def read(data, images=True, doc_id="imported", title=None, tz=None):
    """(문서 dict, {그림 이름: bytes}, 경고). data = .docx 바이트. tz = 댓글 w:date 의 지역 시간대(None = 이 기기 · dateUtc 가 있으면 쓰지 않는다)."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("Word 문서(.docx)가 아니다") from None
    rd = Reader(z, images, tz)
    got = rd.read()
    t = title
    if not t:
        core = rd._xml("docProps/core.xml")
        el = core.find("{http://purl.org/dc/elements/1.1/}title") if core is not None else None
        t = (el.text or "").strip() if el is not None else ""
    if not t:
        first = next((b for b in got["blocks"] if b["type"] == "p" and b["runs"]), None)
        t = page_doc.runs_text(first["runs"]).replace(page_doc.OBJ, "").strip()[:80] if first else doc_id  # 글자처럼 놓인 그림 자리 글자는 빼고
        t = t or doc_id
    doc = page_doc.new_page(doc_id, t, {"page": got["page"], "blocks": got["blocks"] or None, **({"styles": got["styles"]} if got.get("styles") else {})})
    if got.get("objects"):
        doc["objects"] = got["objects"]
    if got.get("comments"):
        doc["comments"] = _cm_anchors(doc, got["comments"], rd.cm_where)
    e = page_doc.validate(doc)
    if e:
        raise ValueError("가져온 문서가 형식에 맞지 않는다 - " + e)
    return doc, rd.images, rd.warn


def _cm_anchors(doc, threads, where):
    """스레드마다 anchor = {cm: 스레드 id, block: 표지가 처음 나온 문단(없으면 범위가 시작한 문단), quote: 걸친 글 앞 40자} - 화면 어댑터와 같은 꼴."""
    first, text = {}, {}
    for path, b in page_doc.walk(doc):
        if path and path[0] in ("header", "footer"):
            continue
        for r in b.get("runs") or [] if isinstance(b.get("runs"), list) else []:
            for i in (r.get("cm") or "").split() if isinstance(r.get("cm"), str) else []:
                first.setdefault(i, b.get("id"))
                if not r.get("img"):
                    text[i] = text.get(i, "") + r.get("t", "")
    for t in threads:
        a = {"cm": t["id"]}
        blk = first.get(t["id"]) or where.get(t["id"])
        if blk:
            a["block"] = blk
        q = " ".join(text.get(t["id"], "").split())[:40]
        if q:
            a["quote"] = q
        t["anchor"] = a
    return threads


def save_images(doc, images, asset_root, prefix):
    """꺼낸 그림을 <asset_root>/assets/images/<prefix>-<이름> 으로 쓰고 문서의 그림 src 를 그 경로로 바꾼다."""
    if not images:
        return
    d = Path(asset_root) / "assets" / "images"
    d.mkdir(parents=True, exist_ok=True)
    names = {}
    for name, data in images.items():
        dst = d / f"{prefix}-{name}"
        dst.write_bytes(data)
        names[name] = f"assets/images/{dst.name}"
    for _, b in page_doc.walk(doc):
        if b.get("type") == "image" and b.get("src") in names:
            b["src"] = names[b["src"]]
    for _, r in page_doc.run_images(doc):  # 글자처럼 놓인 그림(글 조각 img)
        if r["img"].get("src") in names:
            r["img"]["src"] = names[r["img"]["src"]]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from common import ASSET_ROOT, DECKS, safe_id  # -W <작업 공간> 을 읽고 인자에서 뺀다 - 인자를 읽기 전에
    ap = argparse.ArgumentParser(description="Word .docx → 페이지 문서")
    ap.add_argument("docx")
    ap.add_argument("--id")
    ap.add_argument("--title")
    ap.add_argument("--blocks", action="store_true", help="문서를 만들지 않고 블록(JSON)만 꺼낸다 → out/import/<이름>/page.json - 요청 첨부(Word)의 내용을 있는 페이지 문서에 서식째 넣을 때")
    a = ap.parse_args()
    import deck_admin
    src = Path(a.docx)
    i = a.id or deck_admin.new_id()
    safe_id(i)
    if a.blocks:  # 첨부 분석용 - 덱을 만들지 않는다. 그림은 assets 에 꺼내 두어 블록의 src 가 그대로 쓰인다
        from common import OUT
        doc, images, warn = read(src.read_bytes(), doc_id=i, title=a.title or src.stem)
        save_images(doc, images, ASSET_ROOT, i)
        d = OUT / "import" / (re.sub(r"[^0-9A-Za-z가-힣._-]+", "_", src.stem)[:60] or "docx")
        d.mkdir(parents=True, exist_ok=True)
        (d / "page.json").write_text(json.dumps({"title": doc.get("title"), "page": doc.get("page"), "styles": doc.get("styles"), "blocks": doc.get("blocks"), "objects": doc.get("objects") or []}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(f"꺼냄: {d / 'page.json'} · 블록 {len(doc['blocks'])}개 · 그림 {len(images)}개 (문서는 만들지 않았다)")
        for w in warn:
            print("  주의: " + w)
        return
    out = DECKS / f"{i}.json"
    if out.exists():
        sys.exit(f"이미 있는 덱: {i}")
    doc, images, warn = read(src.read_bytes(), doc_id=i, title=a.title or src.stem)
    save_images(doc, images, ASSET_ROOT, i)
    DECKS.mkdir(parents=True, exist_ok=True)
    deck_admin.atomic_write(out, deck_admin._dumps(doc))
    print(f"가져옴: {out} · 블록 {len(doc['blocks'])}개 · 그림 {len(images)}개")
    for w in warn:
        print("  주의: " + w)


if __name__ == "__main__":
    main()
