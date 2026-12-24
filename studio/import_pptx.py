# -*- coding: utf-8 -*-
"""첨부 PPTX 내용 추출 - 세션이 Read 로 열 수 없는 PPTX(바이너리)에서 글·표·차트·발표자 노트를 JSON·Markdown 으로, 그림을 파일로 꺼낸다.

    python3 nexa.py import_pptx <파일.pptx> [--out <폴더>] [--no-images] [--json]
    → <폴더>/slides.md        슬라이드별 제목·본문(들여쓰기 = 수준)·표·차트 값·그림 경로·노트 - Read 로 읽어 덱을 쓴다
      <폴더>/slides.json      같은 내용의 구조(도형마다 kind·role·box[x,y,w,h] 1280×720 기준·pt = 가장 큰 글자 크기)
      <폴더>/images/sNN-MM.*  그림(같은 그림은 한 번만). 덱 image 요소의 src 에 이 경로를 그대로 쓴다
    기본 폴더: out/import/<파일 이름>/ (산출물 폴더, git 제외). --out 은 작업 공간 안이어야 한다.

    python3 nexa.py import_pptx --selftest [--out <폴더>]   # 견본 PPTX 를 만들어 추출을 확인(개발·설치 점검용)

꺼내는 것: 제목·부제·본문 자리(placeholder)와 일반 도형의 글(굵은 run 은 **…**), 표(행×열), 차트(종류·제목·범주·계열 값),
그림(원본 형식 그대로 - emf·wmf·bmp·tiff 는 Pillow 가 있으면 PNG 로), SmartArt 의 글, 그룹 안 도형(좌표는 슬라이드 기준으로 환산), 발표자 노트, 숨긴 슬라이드 표시.
표는 병합(merge) · 칸 선(borders) · 칸 채움(cellFill) · 열 폭 · 행 높이 · 칸 글 문단까지(_table), 글자 없는 사각형 · 타원 · 프리셋 도형 · 선도
채움 · 테두리와 함께 요소로 옮긴다(_shape_style - 그 도형에 단 댓글이 요소 앵커로 붙는다).
글 서식(_text_of): run 의 굵게 · 기울임 · 밑줄 · 취소선 · 위/아래 첨자 · 글자색 · 형광 · 링크를 덱 인라인 표기로, 크기 · 글꼴 · 정렬 · 줄 간격 · 세로 맞춤 · 여백을
요소 필드로(자리 표시자 → 레이아웃 → 마스터 → 프레젠테이션 기본 서식의 상속까지). 버렸거나 바꾼 것은 종류별로 세어 warnings(slides.json · 서버 응답)로 알린다.
글 든 도형 · 그림 · 효과(그림자 · 광선 · 부드러운 가장자리) · 묶음 · 차트 옵션 · 배경 단색 · 구분(섹션)도 덱 모형에 있는 만큼 옮기고, 마스터 · 레이아웃의
보이는 도형(로고 · 띠 - 자리 표시자 아님)은 슬라이드마다 맨 아래에 잠긴 요소로 넣는다(showMasterSp="0" 이면 뺌).
--deck 없이는 PPTX 를 덱 JSON 으로 자동 변환하지는 않는다 - 세션이 내용을 읽고 slide_types·layout_samples 로 알맞은 장을 고른다.
"""
import argparse
import os
import base64
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ARROW_SIZES, ARROW_TYPES, BULLET_LVL, DECKS, NUM_STYLES, OUT, PRESET_GEOM, REPO, WORKSPACE, num_label  # noqa: E402
from markup_esc import mark_edges, mark_esc, mark_italic, mark_join, mark_unesc, mark_wrap  # noqa: E402 - 표기 막기 · 잇기(render.js 와 같은 규칙)

SLIDE_W = 1280  # 덱 좌표계(docs/deck-format.md) - PPTX 폭을 여기에 맞춰 환산
WEB_EXT = {"png", "jpg", "jpeg", "gif", "svg", "webp"}  # 편집기·PPTX 가 그대로 쓰는 형식 - 나머지는 PNG 로 바꿔 본다
# 1×1 투명 PNG(--selftest 의 그림용 - Pillow 없이도 견본을 만든다)
_PNG1 = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")


def _ns():
    from pptx.oxml.ns import qn
    return qn


# ---------- 좌표 - 그룹 안 도형은 그룹의 chOff/chExt → off/ext 로 환산해 슬라이드 기준 EMU 로 ----------
class _Xf:
    """EMU 좌표 변환(그룹 중첩 합성): x' = ox + (x - cx) * sx."""

    def __init__(self, ox=0, oy=0, cx=0, cy=0, sx=1.0, sy=1.0):
        self.ox, self.oy, self.cx, self.cy, self.sx, self.sy = ox, oy, cx, cy, sx, sy

    def pt(self, x, y):
        return self.ox + (x - self.cx) * self.sx, self.oy + (y - self.cy) * self.sy

    def box(self, sh):
        if sh.left is None or sh.width is None:
            return None
        x, y = self.pt(sh.left, sh.top)
        return [x, y, sh.width * self.sx, sh.height * self.sy]

    def child(self, grp):
        """그룹 안 좌표계 → 이 변환에 합성한 변환."""
        qn = _ns()
        xfrm = grp._element.find(qn("p:grpSpPr") + "/" + qn("a:xfrm"))
        if xfrm is None:
            return self
        off, ext, choff, chext = (xfrm.find(qn(t)) for t in ("a:off", "a:ext", "a:chOff", "a:chExt"))
        if off is None or ext is None:
            return self
        ox, oy = self.pt(int(off.get("x")), int(off.get("y")))
        cx, cy = (int(choff.get("x")), int(choff.get("y"))) if choff is not None else (int(off.get("x")), int(off.get("y")))
        cw = int(chext.get("cx")) if chext is not None and int(chext.get("cx")) else int(ext.get("cx"))
        ch = int(chext.get("cy")) if chext is not None and int(chext.get("cy")) else int(ext.get("cy"))
        sx = int(ext.get("cx")) / cw * self.sx if cw else self.sx
        sy = int(ext.get("cy")) / ch * self.sy if ch else self.sy
        return _Xf(ox, oy, cx, cy, sx, sy)


# ---------- 도형 → 항목 ----------
PRST_TO_SHAPE = {  # PowerPoint 프리셋(prstGeom prst) → 덱 shape 종류(render.js SHAPES / export_pptx SHAPE_PRESETS). rect·roundRect·ellipse 는 덱의 rect(radius)·ellipse
    "triangle": "triangle", "rtTriangle": "rtTriangle", "diamond": "diamond", "parallelogram": "parallelogram", "trapezoid": "trapezoid", "pentagon": "pentagon",
    "hexagon": "hexagon", "octagon": "octagon", "rightArrow": "rightArrow", "leftArrow": "leftArrow", "upArrow": "upArrow", "downArrow": "downArrow",
    "leftRightArrow": "leftRightArrow", "chevron": "chevron", "homePlate": "homePlate", "star5": "star5", "plus": "plus",
    "wedgeRectCallout": "callout", "wedgeRoundRectCallout": "roundCallout", "can": "can", "cube": "cube",
    "flowChartProcess": "flowChartProcess", "flowChartDecision": "flowChartDecision", "flowChartDocument": "flowChartDocument", "flowChartInputOutput": "flowChartInputOutput",  # 순서도(0.22.23)
}
PRST_TO_SHAPE.update({k: k for k in PRESET_GEOM})  # 프리셋 기하 도형 43종 - 덱 이름 = prst 그대로(블록 화살표 · 순서도 · 설명선 · 별/현수막 · 기본 · 수식)
AUTONUM_TO_MARKER = {"arabicPeriod": "1.", "arabicParenR": "1)", "arabicParenBoth": "(1)", "alphaLcPeriod": "a.", "alphaLcParenR": "a)", "alphaUcPeriod": "A.", "alphaUcParenR": "A)", "circleNumDbPlain": "①",
                     "romanLcPeriod": "i.", "romanLcParenR": "i)", "romanUcPeriod": "I.", "romanUcParenR": "I)"}  # 로마 숫자(덱 번호 형식 i. · i) · I. · I))
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def _prst(sh):
    """도형의 프리셋 기하 이름(prstGeom prst) - 없으면 None. 덱 shape 종류는 PRST_TO_SHAPE 로."""
    try:
        g = sh._element.find(f".//{_A}prstGeom")
        return g.get("prst") if g is not None else None
    except Exception:  # noqa: BLE001
        return None


def _bullet(p):
    """단락의 글머리 - 자동 번호면 {"marker": "1."(덱 marker 종류), "start": n}, 글자 글머리면 {"bullet": "•"}, 없음(buNone)이면 {"bullet": None}, 설정 없으면 None."""
    try:
        pPr = getattr(p, "_p", p).find(f"{_A}pPr")  # python-pptx 문단 또는 a:p 요소(_text_of) - 전에는 a:p 를 받으면 늘 None 이라 글머리를 못 읽었다
        if pPr is None:
            return None
        an = pPr.find(f"{_A}buAutoNum")
        if an is not None:
            return {"marker": AUTONUM_TO_MARKER.get(an.get("type"), an.get("type")), "start": int(an.get("startAt") or 1)}
        bc = pPr.find(f"{_A}buChar")
        if bc is not None:
            return {"bullet": bc.get("char")}
        if pPr.find(f"{_A}buNone") is not None:
            return {"bullet": None}
    except Exception:  # noqa: BLE001
        return None
    return None


# ---------- 글 서식 - run 서식을 덱 인라인 표기로, 문단 · 글 상자 서식을 요소 필드로(상속: 자리 표시자 → 레이아웃 → 마스터 → 프레젠테이션 기본) ----------
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
ON = ("1", "true", "on")
_PH_BASE = {"ctrTitle": "title", "subTitle": "body", "obj": "body", "tbl": "body", "chart": "body", "dgm": "body", "media": "body", "clipArt": "body", "pic": "body"}
_CJK = re.compile("[ᄀ-ᇿ぀-ヿ㄰-㆏㐀-鿿가-힣豈-﫿]")


def _ph_of(el):
    """도형의 자리 표시자 (종류, idx) - 자리가 아니면 None. 종류가 없으면 obj(규격 기본값)."""
    ph = el.find(f"{_P}nvSpPr/{_P}nvPr/{_P}ph")
    if ph is None:
        return None
    try:
        idx = int(ph.get("idx") or 0)
    except ValueError:
        idx = 0
    return ph.get("type") or "obj", idx


def _find_ph(root, typ, idx, by_idx=True):
    """레이아웃 · 마스터(root)의 자리 표시자 p:sp - idx 가 같은 것(by_idx), 없으면 같은 갈래 종류(ctrTitle ~ title · subTitle/obj ~ body)."""
    if root is None:
        return None
    base = _PH_BASE.get(typ, typ)
    cands = [(sp, _ph_of(sp)) for sp in root.iter(f"{_P}sp")]
    cands = [(sp, i) for sp, i in cands if i]
    if by_idx:
        for sp, (t, i) in cands:
            if i == idx and _PH_BASE.get(t, t) == base:
                return sp
        for sp, (t, i) in cands:
            if i == idx and idx:
                return sp
    for want in (typ, base):
        for sp, (t, i) in cands:
            if t == want or _PH_BASE.get(t, t) == want:
                return sp
    return None


class _Tx:
    """글 상자 하나의 상속 사슬. hi = 제 lstStyle · 레이아웃 자리 · 마스터 자리의 lstStyle, fref = 도형 스타일 글 색(fontRef),
    lo = 마스터 txStyles(titleStyle · bodyStyle · otherStyle) · 프레젠테이션 defaultTextStyle, bodies = 제 · 레이아웃 · 마스터 자리의 bodyPr.
    색은 run > hi > fontRef > lo > 테마 tx1, 그 밖은 run(문단) > hi > lo 순서로 처음 적힌 값."""

    def __init__(self, el, ctx):
        own = el.find(f"{_P}txBody")
        hi, lo, bodies = [], [], []
        if own is not None:
            hi.append(own.find(f"{_A}lstStyle"))
            bodies.append(own.find(f"{_A}bodyPr"))
        ph = _ph_of(el)
        if ph and ctx is not None and not ctx.on_master:
            lay = _find_ph(ctx.layout_el, *ph)
            mas = _find_ph(ctx.master_el, ph[0], ph[1], by_idx=False)
            for x in (lay, mas):
                tb = x.find(f"{_P}txBody") if x is not None else None
                if tb is not None:
                    hi.append(tb.find(f"{_A}lstStyle"))
                    bodies.append(tb.find(f"{_A}bodyPr"))
            base = _PH_BASE.get(ph[0], ph[0])
            if ctx.master_el is not None:
                name = "titleStyle" if base == "title" else "otherStyle" if base in ("dt", "ftr", "sldNum", "hdr") else "bodyStyle"
                lo.append(ctx.master_el.find(f"{_P}txStyles/{_P}{name}"))
        if ctx is not None:
            lo.append(ctx.default_tx)
        st = el.find(f"{_P}style")
        self.fref = st.find(f"{_A}fontRef") if st is not None else None
        self.hi, self.lo = [x for x in hi if x is not None], [x for x in lo if x is not None]
        self.bodies = [x for x in bodies if x is not None]

    @staticmethod
    def _lv(lists, lvl):
        out = []
        for lst in lists:
            for tag in (f"lvl{lvl + 1}pPr", "defPPr"):
                n = lst.find(f"{_A}{tag}")
                if n is not None:
                    out.append(n)
        return out

    def ppr(self, p, lvl, name):
        """문단 속성(algn · …) - 문단 pPr > 사슬의 같은 수준 lvlNpPr."""
        pPr = p.find(f"{_A}pPr")
        if pPr is not None and pPr.get(name) is not None:
            return pPr.get(name)
        return next((n.get(name) for n in self._lv(self.hi + self.lo, lvl) if n.get(name) is not None), None)

    def pchild(self, p, lvl, tag):
        """문단 자식(lnSpc · …) - 문단 pPr > 사슬."""
        pPr = p.find(f"{_A}pPr")
        x = pPr.find(f"{_A}{tag}") if pPr is not None else None
        if x is not None:
            return x
        return next((n.find(f"{_A}{tag}") for n in self._lv(self.hi + self.lo, lvl) if n.find(f"{_A}{tag}") is not None), None)

    def rattr(self, rPr, lvl, name):
        if rPr is not None and rPr.get(name) is not None:
            return rPr.get(name)
        for n in self._lv(self.hi + self.lo, lvl):
            d = n.find(f"{_A}defRPr")
            if d is not None and d.get(name) is not None:
                return d.get(name)
        return None

    def rchild(self, rPr, lvl, tag, lists=None):
        if rPr is not None and rPr.find(f"{_A}{tag}") is not None:
            return rPr.find(f"{_A}{tag}")
        for n in self._lv(self.hi + self.lo if lists is None else lists, lvl):
            d = n.find(f"{_A}defRPr")
            if d is not None and d.find(f"{_A}{tag}") is not None:
                return d.find(f"{_A}{tag}")
        return None

    def rcolor(self, rPr, lvl, theme):
        for src in ([rPr], self._lv(self.hi, lvl), None, self._lv(self.lo, lvl)):
            if src is None:
                c = _color(self.fref, theme) if self.fref is not None else None
                if c:
                    return c[:7]
                continue
            for n in src:
                d = n if n is rPr else (n.find(f"{_A}defRPr") if n is not None else None)
                sf = d.find(f"{_A}solidFill") if d is not None else None
                c = _color(sf, theme) if sf is not None else None
                if c:
                    return c[:7]
        return "#" + (theme.scheme("tx1") or "000000")

    def body(self, name):
        return next((b.get(name) for b in self.bodies if b.get(name) is not None), None)

    def bu(self, p, lvl):
        """문단에 실제로 걸린 글머리 종류 - 문단 pPr > 사슬에서 처음 적힌 buNone · buChar · buAutoNum · buBlip → "none" | "char" | "auto" | None(없음)"""
        pPr = p.find(f"{_A}pPr")
        for n in ([pPr] if pPr is not None else []) + self._lv(self.hi + self.lo, lvl):
            for tag, kind in (("buNone", "none"), ("buChar", "char"), ("buAutoNum", "auto"), ("buBlip", "char")):
                if n.find(f"{_A}{tag}") is not None:
                    return kind
        return None


ALGN_TEXT = {"l": "left", "ctr": "center", "r": "right", "just": "justify", "dist": "justify", "justLow": "justify", "thaiDist": "justify"}  # a:pPr algn → 글 요소 align(양쪽 맞춤 = justify)
BULLET_BP = [m - h for _g, m, h in BULLET_LVL]  # 수준별 글머리 자리 px(marL + indent) - export do_bullets 가 lvl=0 으로 쓰고 marL 로 수준을 나타내므로 되읽을 때 쓴다


def _num(v):
    """px 값 → 소수 둘째 자리(정수면 int) - common.para_spec 의 반올림과 같은 자리"""
    v = round(float(v), 2)
    return int(v) if v == int(v) else v


def _para_vals(tx, p, lvl, pt):
    """문단 서식 - 문단 pPr > 상속 사슬. → {algn, before, after, marL, indent(px), bu}.
    간격: spcPts(1/100 pt) → px = val/75, spcPct(줄의 비율) → 글자 크기 px × 1.2 × 비율(줄 간격 lineHeight 를 읽는 규칙과 같다). 들여쓰기: EMU → px = EMU/9525."""
    def space(tag):
        x = tx.pchild(p, lvl, tag)
        if x is None:
            return 0
        try:
            if x.find(f"{_A}spcPts") is not None:
                return _num(int(x.find(f"{_A}spcPts").get("val")) / 75)
            if x.find(f"{_A}spcPct") is not None:
                return _num(int(x.find(f"{_A}spcPct").get("val")) / 100000 * float(pt or 18) * 4 / 3 * 1.2)
        except (TypeError, ValueError):
            pass
        return 0

    def emu(name):
        try:
            return _num(int(tx.ppr(p, lvl, name) or 0) / EMU_PX)
        except (TypeError, ValueError):
            return 0
    return {"algn": ALGN_TEXT.get(tx.ppr(p, lvl, "algn") or "l", "left"), "before": max(0, space("spcBef")), "after": max(0, space("spcAft")),
            "marL": max(0, emu("marL")), "indent": emu("indent"), "bu": tx.bu(p, lvl)}


def _sz_str(pt):
    """run 글자 크기 pt → 표기 [[sz:N|…]] 의 N(px - export 는 px × 0.75 pt 로 쓴다). 표기로 적을 수 없으면(1000px 이상 · 0) None"""
    v = round(float(pt) * 4 / 3, 2)
    return f"{v:g}" if 0 < v < 1000 else None


def _face_of(typeface, theme):
    """run 의 글꼴(typeface) → 이름 - 테마 글꼴(+mj-lt · +mn-ea …)은 테마 fontScheme 에서 푼다. 쓸 수 없는 이름은 ""."""
    if not typeface:
        return ""
    if typeface.startswith("+"):
        typeface = theme.fonts.get(typeface[1:], "") if theme else ""
    from common import font_face
    return font_face(typeface or "")


def _link_url(u):
    """URL → 덱 글자 링크 표기에 넣을 수 있게(빈칸 · | · ] 는 % 로) - [[link:URL|글]] 의 URL 은 빈칸 없이 | 앞까지."""
    return re.sub(r"\s", "%20", u).replace("|", "%7C").replace("]", "%5D")


def _link_of(h, part, ctx):
    """a:hlinkClick → 덱 링크(https://… · #번호) | None. 슬라이드 이동(hlinksldjump) · 다음/이전/처음/끝 장(hlinkshowjump)은 #번호로, 그 밖 동작(프로그램 · 매크로)은 버린다."""
    if h is None or ctx is None:
        return None
    act = h.get("action") or ""
    if "hlinkshowjump" in act:
        n, cnt = ctx.n, ctx.count
        k = {"nextslide": n + 1, "previousslide": n - 1, "firstslide": 1, "lastslide": cnt}.get(act.split("jump=")[-1])
        return f"#{k}" if k and 1 <= k <= cnt else None
    rid = h.get(f"{_R}id")
    if not rid or part is None:
        return None
    try:
        rel = part.rels[rid]
        if rel.is_external:
            return _link_url(rel.target_ref) if not act and rel.target_ref else None
        if "hlinksldjump" in act:
            k = ctx.slide_no.get(str(rel.target_part.partname))
            return f"#{k}" if k else None
    except Exception:  # noqa: BLE001 - 관계 없음 · 깨짐
        return None
    return None


def _mark_piece(t, st, base_color, bold_all, raw=False, warn=None, base_pt=None):
    """글 조각 하나 → 덱 인라인 표기. 글은 먼저 막고(mark_esc - 원래 글의 * == [[ 가 표기로 읽히지 않게, 우리 export 가 남긴 막음 글자는 먼저 뺀다)
    앞뒤 빈칸은 표기 밖에. 감싸는 순서(안 → 밖) = 밑줄 · 기울임 · 굵게 · 취소선 · 위/아래 첨자 · 글자색/형광/크기([[색,bg:색,sz:N|…]] - 요소 크기(base_pt)와
    다른 run 크기 st["sz"] 만, N = px) 또는 링크([[link:…|…]] - [[…]] 둘은 겹쳐 쓸 수 없어 링크가 이기고 그 조각의 색 · 형광 · 크기는 버린다.
    링크 밑줄은 export 가 늘 긋는 것이라 따로 적지 않는다)."""
    lead, core, trail = ("", t, "") if raw else mark_edges(mark_esc(mark_unesc(t)))
    if not core:
        return lead + trail
    link = st.get("link")
    if st.get("u") and not link:
        core = mark_wrap("__", core, "__")
    if st.get("i"):
        core = mark_italic(core) or core
    if st.get("b") and not bold_all:
        core = mark_wrap("**", core, "**")
    if st.get("strike"):
        core = mark_wrap("~~", core, "~~")
    if st.get("sup") and "}" not in core:
        core = mark_wrap("^{", core, "}")
    elif st.get("sub") and "}" not in core:
        core = mark_wrap("_{", core, "}")
    col = st.get("color") if st.get("color") != base_color else None
    big = base_pt is not None and st.get("sz") is not None and st["sz"] != base_pt
    sz = _sz_str(st["sz"]) if big else None
    if warn is not None and big and (link or not sz):
        warn.add("ptMixed")  # 링크 표기와 겹치거나(크기는 링크 표기에 못 넣음) 표기 범위 밖의 크기 - 요소 크기로
    if link and (col or st.get("bg")) and warn is not None:
        warn.add("linkColor")
    if link:
        core = mark_wrap(f"[[link:{link}|", core, "]]")
    elif col or st.get("bg") or sz:
        spec = (col or "") + ((",bg:" if col else "bg:") + st["bg"] if st.get("bg") else "")
        spec += ("," if spec else "") + "sz:" + sz if sz else ""
        core = mark_wrap(f"[[{spec}|", core, "]]")
    return lead + core + trail


def _text_of(sh, theme, ctx=None, scale=None):
    """글 상자(txBody) → (문단 [{level, text(인라인 표기), pt, 글머리…}], 대표 글자 pt, 글 서식 {color, bold, face|font, align, valign, lineHeight, pad, wrap, ptMixed}).
    run: 굵게 · 기울임 · 밑줄 · 취소선 · 위/아래 첨자 · 글자색(요소 기준 색 = 글자 수로 가장 흔한 색, 다른 색만 [[#RRGGBB|…]]) · 형광([[bg:#…|…]]) ·
    링크(URL · 슬라이드 이동) · 줄바꿈(a:br → \\n) · 쪽 번호 필드({page}). 크기 · 굵게 · 색 · 글꼴은 run → lstStyle → 레이아웃 · 마스터 자리 → txStyles → defaultTextStyle 로
    상속을 따라가 실제 값을 구하고, 자동 맞춤(normAutofit fontScale)이 줄인 크기도 반영한다. 요소 크기 = 글자 수로 가장 흔한 크기(덱 글은 크기 하나 - 섞였으면 ptMixed).
    글꼴(face) = 글자 수로 가장 흔한 글꼴(한글 · 한자가 든 run 은 ea, 아니면 latin · 테마 글꼴은 풀어서)."""
    el = sh._element if hasattr(sh, "_element") else sh
    txb = el.find(f"{_P}txBody")
    if txb is None:
        return [], None, {}
    scale = scale or 1 / EMU_PX
    tx = _Tx(el, ctx)
    part = getattr(sh, "part", None) if ctx is None or ctx.part is None else ctx.part
    fs = 1.0
    na = txb.find(f"{_A}bodyPr/{_A}normAutofit")
    if na is not None and na.get("fontScale"):
        try:
            fs = int(na.get("fontScale")) / 100000
        except ValueError:
            fs = 1.0
    paras = []  # [(p, lvl, [(글, st, pt, face, raw)])]
    for p in txb.findall(f"{_A}p"):
        pPr = p.find(f"{_A}pPr")
        try:
            lvl = max(0, min(8, int(pPr.get("lvl") or 0))) if pPr is not None else 0
        except ValueError:
            lvl = 0
        rs = []
        for r in p:
            tag = r.tag.split("}")[-1]
            if tag == "br":
                rs.append(("\n", None, None, None, False))
                continue
            if tag not in ("r", "fld"):
                continue
            t = r.findtext(f"{_A}t") or ""
            raw = tag == "fld" and (r.get("type") or "") == "slidenum"
            if raw:
                t = "{page}"
            if not t:
                continue
            rPr = r.find(f"{_A}rPr")
            try:
                sz = int(tx.rattr(rPr, lvl, "sz") or 1800) / 100 * fs
            except ValueError:
                sz = 18.0 * fs
            sz = round(sz * 2) / 2 if fs != 1.0 else sz
            bl = tx.rattr(rPr, lvl, "baseline")
            hl = rPr.find(f"{_A}highlight") if rPr is not None else None
            u = tx.rattr(rPr, lvl, "u")
            stk = tx.rattr(rPr, lvl, "strike")
            st = {"b": tx.rattr(rPr, lvl, "b") in ON, "i": tx.rattr(rPr, lvl, "i") in ON, "u": u not in (None, "none"),
                  "strike": stk not in (None, "noStrike"), "sup": bool(bl) and bl.lstrip("-").isdigit() and int(bl) > 0,
                  "sub": bool(bl) and bl.lstrip("-").isdigit() and int(bl) < 0, "color": tx.rcolor(rPr, lvl, theme),
                  "bg": ((_color(hl, theme) or "")[:7] or None) if hl is not None else None,
                  "link": _link_of(rPr.find(f"{_A}hlinkClick") if rPr is not None else None, part, ctx), "sz": sz}
            cjk = bool(_CJK.search(t))
            face = ""
            for k in (("ea", "latin") if cjk else ("latin", "ea")):
                f = tx.rchild(rPr, lvl, k)
                face = _face_of(f.get("typeface") if f is not None else "", theme)
                if face:
                    break
            if not face and theme is not None:  # 어디에도 글꼴이 없으면 테마 본문 글꼴(제목 자리는 마스터 titleStyle 이 +mj 를 준다)
                face = _face_of("+mn-ea" if cjk and theme.fonts.get("mn-ea") else "+mn-lt", theme)
            rs.append((t, st, sz, face, raw))
        paras.append((p, lvl, rs))
    runs_all = [x for _p, _l, rs in paras for x in rs if x[1] is not None and x[0].strip()]
    if not runs_all:
        return [], None, {}

    def common_(vals):  # 글자 수로 가장 흔한 값(같으면 먼저 나온 것)
        cnt = {}
        for v, n in vals:
            cnt[v] = cnt.get(v, 0) + n
        return max(cnt, key=cnt.get) if cnt else None
    def end_sz(p):  # 문단 끝 글자 크기(a:endParaRPr sz) - 우리 export 는 요소 크기를 적는다(end_para)
        e = p.find(f"{_A}endParaRPr")
        try:
            v = int(e.get("sz")) / 100 * fs if e is not None and e.get("sz") else None
        except ValueError:
            return None
        return (round(v * 2) / 2 if fs != 1.0 else v) if v else None

    def base_size(group):  # 요소(또는 수준 묶음) 기준 크기 - 문단 끝 크기가 run 크기 중 하나면 그것(가장 흔한 것), 아니면 글자 수로 가장 흔한 run 크기
        rr = [x for _p, rs in group for x in rs if x[1] is not None and x[0].strip()]
        have = {x[2] for x in rr}
        ends = [v for v in (end_sz(p) for p, _rs in group) if v in have]
        return common_((v, 1) for v in ends) if ends else common_((x[2], len(x[0])) for x in rr)
    base = common_((x[1]["color"], len(x[0])) for x in runs_all)
    bold_all = all(x[1]["b"] for x in runs_all)
    size = base_size([(p, rs) for p, _l, rs in paras])
    face = common_((x[3], len(x[0])) for x in runs_all)
    warn = ctx.warn if ctx is not None else None

    def compose(rs, base_pt, w, bc=None):  # 문단 run → 인라인 표기 글(base_pt = 요소 크기 - 다른 크기 run 은 [[sz:N|…]] · bc = 기준 색, 없으면 요소 색)
        groups = []  # 같은 서식이 이어진 run 은 한 조각으로(PowerPoint 는 맞춤법 검사 등으로 run 을 잘게 나눈다)
        for t, st, _sz, _f, raw in rs:
            key = None if st is None else (tuple(sorted(st.items())), raw)
            if groups and key is not None and groups[-1][0] == key:
                groups[-1][1] += t
            else:
                groups.append([key, t, st, raw])
        parts = []
        for key, t, st, raw in groups:
            if key is None:
                parts.append("\n")
                continue
            for piece in (re.split(r"(\*+)", t) if st["i"] and "*" in t and not raw else [t]):  # 기울임 표기 안에는 별을 둘 수 없다 - 별 글자만 기울임 없이
                if piece:
                    parts.append(_mark_piece(piece, {**st, "i": st["i"] and piece[0] != "*"}, bc or base, bold_all, raw, w, base_pt))
        return "\n".join(s.strip(" \t") for s in mark_join(parts).split("\n")).strip("\n")  # str.strip 은 별 뒤 막음 글자(U+200A)까지 뗀다

    rows = []  # [(행, 문단, 수준, run)]
    for p, lvl, rs in paras:
        row = {"level": lvl, "text": compose(rs, size, warn)}
        szs = [(sz, len(t)) for t, st, sz, _f, _r in rs if st is not None and t.strip()]
        if szs:
            row["pt"] = common_(szs)
        bu = _bullet(p)
        if bu:
            row.update(bu)  # marker(자동 번호 → 덱 marker)·bullet(글자 글머리) - 덱 bullets 로 옮길 때 marker/subMarker 또는 글 앞 기호로
            bc = p.find(f"{_A}pPr/{_A}buClr")
            if bc is not None and _color(bc, theme):
                row["buClr"] = _color(bc, theme)[:7]  # 글머리 색 - 기호 항목이면 덱 dot
        rows.append((row, p, lvl, rs))
    while rows and not rows[0][0]["text"]:
        rows.pop(0)
    while rows and not rows[-1][0]["text"]:
        rows.pop()
    if any(r.get("marker") or r.get("bullet") for r, _p, _l, _rs in rows):  # 글머리 목록 가운데 글머리가 없는 문단(pPr 없음 · indent 만 · buNone) = 글머리 없음
        for r, p_, lvl_, _rs in rows:  # PowerPoint 로 글머리를 끈 문단은 pPr 가 통째로 없거나(Bullet.Visible=0) indent 만 남는다(Type none) - 사슬에도 글머리가 없으면
            if r["text"] and not r.get("marker") and "bullet" not in r and tx.bu(p_, lvl_) in (None, "none"):
                r["bullet"] = None
    out = [r[0] for r in rows]

    def mode(vals):  # 문단 수로 가장 흔한 값
        return common_((v, 1) for v in vals)
    full = [(r, _para_vals(tx, p, lvl, r.get("pt") or size)) for r, p, lvl, _rs in rows if r["text"]]
    # 글 요소(text · rect · shape)로 옮길 때의 문단 서식 - 문단마다 다르면 가장 흔한 값(paraMixed). 글머리가 걸린 문단은 글 시작(marL)만(글머리는 없어진다)
    tp = [(pv["algn"], pv["before"], pv["after"], pv["marL"], 0 if pv["bu"] in ("char", "auto") else max(-pv["marL"], pv["indent"])) for _r, pv in full]
    al, sb, sa, ml, fi = (mode([v[k] for v in tp]) for k in range(5)) if tp else ("left", 0, 0, 0, 0)
    para = {k: v for k, v in (("spaceBefore", sb), ("spaceAfter", sa), ("indentLeft", ml), ("indentFirst", max(-(ml or 0), fi or 0))) if v}
    # 글머리 목록(bullets)으로 옮길 때 - 수준 · 문단 앞 간격 · 왼쪽 들여쓰기. 우리 export 는 lvl=0 에 marL 로 수준을 적으므로(BULLET_LVL),
    # 모든 문단이 lvl 0 이면 글머리 자리(marL + indent)의 가장 왼쪽을 들여쓰기로 보고 나머지를 가장 가까운 수준으로 되읽는다
    own = [(r, pv) for r, pv in full if r.get("marker") or "bullet" in r]
    lpara, lmixed = {}, False
    if own:
        if all(r["level"] == 0 for r, _pv in full):
            bu_own = [(r, pv) for r, pv in own if r.get("marker") or r.get("bullet") is not None] or own  # 글머리 없음(buNone) 문단은 글머리 자리가 없다
            b0 = min(pv["marL"] + pv["indent"] for _r, pv in bu_own)
            starts = {}  # 수준 → 글머리 문단의 가장 왼쪽 글 시작(marL)
            for r, pv in own:
                if r.get("marker") or r.get("bullet") is not None or bu_own is own:
                    d = pv["marL"] + pv["indent"] - b0
                    r["level"] = min(range(len(BULLET_BP)), key=lambda k: abs(BULLET_BP[k] - d))
                    starts[r["level"]] = min(starts.get(r["level"], pv["marL"]), pv["marL"])
            for r, pv in own:  # 글머리 없음(buNone · pPr 없음) - 글 시작이 그 수준 글머리 문단의 글 시작 이상인 가장 깊은 수준 · 없으면 항목 수준 0
                if not (r.get("marker") or r.get("bullet") is not None or bu_own is own):  # (PowerPoint 로 끈 문단 marL 0 · 우리 export bullet:false marL 0 = 항목 수준)
                    r["level"] = max([L for L, st in starts.items() if st <= pv["marL"] + 2], default=0)
            ind = b0
        else:
            l0 = [pv["marL"] + pv["indent"] for r, pv in full if r["level"] == 0]
            ind = mode(l0) if l0 else 0
        bef = [pv["before"] for _r, pv in full]
        lpara = {k: v for k, v in (("spaceBefore", mode(bef)), ("indentLeft", _num(max(0, ind or 0)))) if v}
        lmixed = len(set(bef)) > 1
    if own or any(r["level"] for r in out):  # 글머리 목록 후보 - 요소 크기(항목) · subSize(하위)가 따로라 run 크기 표기도 그 기준으로(ltext)
        lpt = [base_size([(p, rs) for r, p, _l, rs in rows if (r["level"] > 0) == bool(k)]) for k in (0, 1)]
        lcol = [common_((x[1]["color"], len(x[0])) for r, _p, _l, rs in rows if (r["level"] > 0) == bool(k) for x in rs if x[1] is not None and x[0].strip()) for k in (0, 1)]
        for r, _p, _l, rs in rows:  # 항목은 color · size, 하위는 subColor · subSize 가 기준(export do_bullets)
            k = 1 if r["level"] else 0
            if r["text"] and ((lpt[k] is not None and lpt[k] != size) or (lcol[k] and lcol[k] != base)):
                r["ltext"] = compose(rs, lpt[k], None, lcol[k])
        style_list_col = lcol
    else:
        lpt, style_list_col = None, None
    style = {"color": base, "bold": bold_all, "align": al,
             "valign": {"t": "top", "ctr": "middle", "b": "bottom"}.get(tx.body("anchor") or "t", "top")}
    if para:
        style["para"] = para
    if len(set(tp)) > 1:
        style["paraMixed"] = True
    if lpara:
        style["listPara"] = lpara
    if lmixed:
        style["listParaMixed"] = True
    if lpt:
        style["listPt"] = lpt
    if style_list_col:
        style["listColor"] = style_list_col
    p0 = paras[0][0] if paras else None
    first = next(((p, lvl) for p, lvl, rs in paras if any(x[1] is not None and x[0].strip() for x in rs)), (p0, 0))
    if face:
        style["face"] = face
    ls = tx.pchild(first[0], first[1], "lnSpc")
    pts = ls.find(f"{_A}spcPts") if ls is not None else None
    pct = ls.find(f"{_A}spcPct") if ls is not None else None
    fsz = (lpt[0] if lpt and lpt[0] else size) or 18  # 줄 간격 기준 = 요소 크기(글머리면 항목 크기) - export 가 lnSpc 를 그 크기 × lineHeight 로 쓴다
    try:
        if pts is not None:
            style["lineHeight"] = round(int(pts.get("val")) / 100 / fsz, 3)
        elif pct is not None:
            style["lineHeight"] = round(int(pct.get("val")) / 100000 * 1.2, 3)
        else:
            style["lineHeight"] = 1.2  # 줄 간격을 적지 않음 = PowerPoint 한 줄(글자 크기의 약 1.2배)
    except (TypeError, ValueError, ZeroDivisionError):
        pass
    ins = []
    for k, d in (("tIns", 45720), ("rIns", 91440), ("bIns", 45720), ("lIns", 91440)):
        try:
            ins.append(int(tx.body(k) if tx.body(k) is not None else d))
        except ValueError:
            ins.append(d)
    style["pad"] = [_px(round(v * scale * EMU_PX)) for v in ins]
    style["wrap"] = tx.body("wrap") != "none"
    return out, size, style


def _role(sh):
    """자리(placeholder) 종류 → 역할 이름(title·subtitle·body·…). 자리가 아니면 None."""
    if not sh.is_placeholder:
        return None
    try:
        t = sh.placeholder_format.type
    except Exception:  # noqa: BLE001
        return "placeholder"
    name = str(getattr(t, "name", t) or "").lower()
    if name in ("title", "center_title", "vertical_title"):
        return "title"
    if name == "subtitle":
        return "subtitle"
    if name in ("body", "object", "vertical_body"):
        return "body"
    return name or "placeholder"


def _chart(sh):
    ch = sh.chart
    item = {"kind": "chart", "type": str(getattr(ch.chart_type, "name", ch.chart_type)), "title": None, "categories": [], "series": []}
    try:
        if ch.has_title:
            item["title"] = ch.chart_title.text_frame.text.strip() or None
    except Exception:  # noqa: BLE001
        pass
    for plot in ch.plots:
        try:
            cats = [str(c) if c is not None else "" for c in plot.categories]
        except Exception:  # noqa: BLE001 - 산점도·거품형은 범주가 없다
            cats = []
        if cats and not item["categories"]:
            item["categories"] = cats
        for s in plot.series:
            try:
                vals = [v for v in s.values]
            except Exception:  # noqa: BLE001
                vals = []
            item["series"].append({"name": s.name, "values": vals})
    return item


class _CpTheme:
    """clip_paste 의 테마 꼴(color(노드) → ("#RRGGBB", 불투명도)) - 이 파일의 _Theme 색 규칙(_color)으로."""

    def __init__(self, theme):
        self.theme = theme

    def color(self, node, ph=None):
        if node is None:
            return None
        c = _color([node], self.theme)
        if not c:
            return ph
        return c[:7], (int(c[7:9], 16) / 255 if len(c) == 9 else 1.0)


def _chart_deck(sh, theme):
    """차트 → 덱 chart 필드 - 붙여넣기(clip_paste._chart · export_pptx.do_chart 의 반대)와 같은 규칙: 종류(세로 · 가로 · 누적 · 100% · 선 · 영역 · 원 · 도넛 · 콤보)
    · 보조 축 · 값 표시 · 범례 자리 · 계열(조각) 색 · 눈금선 · 축 제목 · 숫자 형식 · 축 최댓값 · 글자 크기. 옮길 수 없는 종류(분산형 · 방사형 …)면 None."""
    try:
        import copy
        from lxml import etree
        import clip_paste as cp
        el = sh._element
        fake = etree.Element(f"{_A}graphicFrame")
        x = el.find(f"{_P}xfrm")
        if x is not None:
            xx = etree.SubElement(fake, f"{_A}xfrm")
            for ch in x:
                xx.append(copy.deepcopy(ch))
        fake.append(copy.deepcopy(el.find(f".//{_A}graphic")))

        class Ctx:
            th, skipped = _CpTheme(theme), []

            @staticmethod
            def blob(rid):
                try:
                    return sh.part.related_part(rid).blob, ".xml"
                except Exception:  # noqa: BLE001
                    return None, None
        d = cp._chart(fake, cp._Xf(), Ctx)
    except Exception:  # noqa: BLE001 - 차트 부품이 깨짐 · clip_paste 를 못 들임 → 예전 방식(CHART_MAP)
        return None
    if not d:
        return None
    out = {k: v for k, v in d.items() if k not in ("type", "x", "y", "w", "h")}
    if isinstance(out.get("size"), float) and out["size"] == int(out["size"]):
        out["size"] = int(out["size"])  # 정수 크기는 정수로(24.0 → 24)
    return out


def _smartart_texts(sh):
    """SmartArt(도식) 데이터 파트의 글 - 도형은 가져오지 않고 글만."""
    qn = _ns()
    from lxml import etree
    rel = sh._element.find(".//" + qn("dgm:relIds"))
    if rel is None:
        return None
    rid = rel.get(qn("r:dm"))
    try:
        part = sh.part.related_part(rid)  # python-pptx 1.0
    except AttributeError:
        part = sh.part.related_parts[rid]  # noqa - 옛 python-pptx
    except KeyError:
        return []
    try:
        root = etree.fromstring(part.blob)
    except Exception:  # noqa: BLE001
        return []
    texts = []
    for pt in root.iter(qn("dgm:pt")):
        t = "".join(x.text or "" for x in pt.iter(qn("a:t"))).strip()
        if t:
            texts.append(t)
    return texts


def _is_diagram(sh):
    qn = _ns()
    gd = sh._element.find(".//" + qn("a:graphicData"))
    return gd is not None and "diagram" in (gd.get("uri") or "")


# ---------- 색 · 선 · 채움 - 테마 색(schemeClr)을 #RRGGBB 로 풀고 밝기 변형(lumMod · lumOff · tint · shade)·투명도(alpha)를 적용 ----------
EMU_PX = 9525  # 선 두께 EMU → px(export_pptx PX 와 같다 - 슬라이드 크기와 무관)
DASH_OF = {"dash": "dash", "lgDash": "dash", "sysDash": "dash", "dashDot": "dash", "lgDashDot": "dash", "lgDashDotDot": "dash", "sysDashDot": "dash", "sysDashDotDot": "dash",
           "sysDot": "dot", "dot": "dot"}  # a:prstDash → 덱 선 종류(dash 긴 점선 · dot 점선 · 그 밖 실선)
# 선 · 도형 테두리(슬라이드 선 · 도형만 - 표 칸 선은 DASH_OF)는 prstDash 를 그대로(common.LINE_DASHES) - sysDot · dot = 덱 dot(옛 왕복) · sys 점쇄선은 가까운 것
DASH_FULL = {"dash": "dash", "sysDash": "sysDash", "sysDot": "dot", "dot": "dot", "dashDot": "dashDot", "lgDash": "lgDash", "lgDashDot": "lgDashDot",
             "lgDashDotDot": "lgDashDotDot", "sysDashDot": "dashDot", "sysDashDotDot": "lgDashDotDot"}
ROUTE_OF = {"bentConnector3": "elbow", "curvedConnector3": "curved"}  # 연결선 프리셋 → 덱 선 경로(꺾임 50% · 붙음 정보는 버리고 끝점 좌표만)
PRST_CLR = {"black": "000000", "white": "FFFFFF", "red": "FF0000", "green": "008000", "blue": "0000FF", "yellow": "FFFF00", "gray": "808080"}
_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"


class _Theme:
    """첫 마스터의 테마 색표(clrScheme) · 색 대응(clrMap) · 선 굵기 목록(lnStyleLst). 못 읽으면 Office 기본 색."""

    DEFAULT = {"dk1": "000000", "lt1": "FFFFFF", "dk2": "44546A", "lt2": "E7E6E6", "accent1": "4472C4", "accent2": "ED7D31", "accent3": "A5A5A5",
               "accent4": "FFC000", "accent5": "5B9BD5", "accent6": "70AD47", "hlink": "0563C1", "folHlink": "954F72"}

    def __init__(self, prs=None):
        self.colors, self.map, self.ln_w = dict(self.DEFAULT), {"bg1": "lt1", "tx1": "dk1", "bg2": "lt2", "tx2": "dk2"}, [6350, 12700, 19050]
        self.tbl_styles = {}  # 표 스타일 정의(tableStyles.xml - _tbl_styles)
        self.bg_styles = []  # 테마 배경 채움 스타일(bgFillStyleLst - 배경 bgRef idx 1001~)
        self.fill_styles = []  # 테마 채움 스타일(fillStyleLst - fillRef idx 1~ · 표 배경 tblBg 등)
        self.fonts = {}  # 테마 글꼴(fontScheme) - "mj-lt" · "mj-ea" · "mn-lt" · "mn-ea"(ea 가 비면 한글 script 글꼴) → 이름
        if prs is None:
            return
        self.tbl_styles = _tbl_styles(prs)
        try:
            from lxml import etree
            from pptx.opc.constants import RELATIONSHIP_TYPE as RT
            m = prs.slide_masters[0]
            cm = m._element.find(f"{_P}clrMap")
            if cm is not None:
                self.map.update(dict(cm.attrib))
            root = etree.fromstring(m.part.part_related_by(RT.THEME).blob)
            cs = root.find(f".//{_A}clrScheme")
            for ch in (cs if cs is not None else []):
                c = ch[0] if len(ch) else None
                if c is not None:
                    v = c.get("val") if c.tag == f"{_A}srgbClr" else c.get("lastClr")
                    if v:
                        self.colors[etree.QName(ch).localname] = v.upper()
            lst = root.find(f".//{_A}lnStyleLst")
            if lst is not None:
                self.ln_w = [int(ln.get("w") or 9525) for ln in lst.findall(f"{_A}ln")] or self.ln_w
            bl = root.find(f".//{_A}bgFillStyleLst")
            self.bg_styles = list(bl) if bl is not None else []
            fl = root.find(f".//{_A}fillStyleLst")
            self.fill_styles = list(fl) if fl is not None else []
            for key, tag in (("mj", "majorFont"), ("mn", "minorFont")):
                fn = root.find(f".//{_A}fontScheme/{_A}{tag}")
                if fn is None:
                    continue
                for k in ("latin", "ea", "cs"):
                    x = fn.find(f"{_A}{k}")
                    if x is not None and x.get("typeface"):
                        self.fonts[f"{key}-{k[:2] if k != 'latin' else 'lt'}"] = x.get("typeface")
                if not self.fonts.get(f"{key}-ea"):
                    hang = next((x.get("typeface") for x in fn.findall(f"{_A}font") if x.get("script") == "Hang" and x.get("typeface")), None)
                    if hang:
                        self.fonts[f"{key}-ea"] = hang
        except Exception:  # noqa: BLE001 - 테마가 없거나 깨짐 → 기본 색
            pass

    def scheme(self, name):
        return self.colors.get(self.map.get(name, name))


def _hsl_mod(rgb, mods):
    """RRGGBB 의 밝기 변형 - tint(흰색 쪽) · shade(검은색 쪽)는 PowerPoint 처럼 선형 RGB 에서 섞는다(sRGB → 선형 → 섞기 → sRGB -
    실측: 검정 tint 40% = #CBCBCB · 20% = #E7E7E7) · lumMod · lumOff 는 HSL 의 L."""
    import colorsys

    def lin(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    def srgb(x):
        x = max(0.0, min(1.0, x))
        return x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    r, g, b = (int(rgb[i:i + 2], 16) / 255 for i in (0, 2, 4))
    for k, v in mods:  # 적힌 차례대로(PowerPoint 와 같다 - 테마 그라데이션 정지점은 lumMod · satMod · tint 차례로 적힌다)
        if k == "tint":
            r, g, b = (srgb(lin(x) * v + (1 - v)) for x in (r, g, b))
        elif k == "shade":
            r, g, b = (srgb(lin(x) * v) for x in (r, g, b))
        elif k in ("lumMod", "lumOff", "satMod", "satOff"):
            h, lum, sat = colorsys.rgb_to_hls(r, g, b)
            if k == "lumMod":
                lum *= v
            elif k == "lumOff":
                lum += v
            elif k == "satMod":
                sat *= v
            else:
                sat += v
            r, g, b = colorsys.hls_to_rgb(h, min(1.0, max(0.0, lum)), min(1.0, max(0.0, sat)))
    return "".join(f"{max(0, min(255, round(x * 255))):02X}" for x in (r, g, b))


def _color(holder, theme):
    """색을 담은 요소(a:solidFill · a:gs · a:fillRef …)의 첫 색 → "#RRGGBB" 또는 "#RRGGBBAA"(alpha < 1). 못 풀면 None."""
    if holder is None:
        return None
    for c in holder:
        tag = c.tag.split("}")[-1]
        if tag == "srgbClr":
            base = (c.get("val") or "").upper()
        elif tag == "schemeClr":
            base = theme.scheme(c.get("val")) if theme else None
        elif tag == "sysClr":
            base = (c.get("lastClr") or "").upper() or ("000000" if c.get("val") == "windowText" else "FFFFFF")
        elif tag == "prstClr":
            base = PRST_CLR.get(c.get("val"))
        elif tag == "scrgbClr":
            base = "".join(f"{round(int(c.get(k) or 0) / 100000 * 255):02X}" for k in ("r", "g", "b"))
        else:
            continue
        if not base or len(base) != 6:
            return None
        mods, alpha = [], 1.0
        for m in c:
            mt = m.tag.split("}")[-1]
            try:
                v = int(m.get("val")) / 100000
            except (TypeError, ValueError):
                continue
            if mt == "alpha":
                alpha = v
            elif mt in ("lumMod", "lumOff", "satMod", "satOff", "tint", "shade"):
                mods.append((mt, v))
        if mods:
            base = _hsl_mod(base, mods)
        return f"#{base}" + (f"{max(0, min(255, round(alpha * 255))):02X}" if alpha < 0.999 else "")
    return None


def _px(emu):
    v = round(int(emu) / EMU_PX, 2)
    return int(v) if v == int(v) else v


def _ln(ln, theme):
    """a:ln(칸 선 · 도형 테두리) → None(색이 없음 - 표 스타일·스타일 참조를 따름) · "none"(noFill · 두께 0 = 선 없음) · [색, 두께 px, 종류("dash"|"dot"|"")]."""
    if ln is None:
        return None
    if ln.find(f"{_A}noFill") is not None:
        return "none"
    col = _color(ln.find(f"{_A}solidFill"), theme)
    if not col:
        return None
    if ln.get("w") == "0" or (len(col) == 9 and col.endswith("00")):
        return "none"  # 두께 0 · 완전 투명(가져온 표의 투명 rule 을 다시 내보낸 꼴) = 선 없음
    pd = ln.find(f"{_A}prstDash")
    return [col, _px(ln.get("w") or 12700), DASH_OF.get(pd.get("val") if pd is not None else "", "")]


ALGN_OF = {"l": "left", "ctr": "center", "r": "right"}  # a:pPr algn → 덱 표 열 정렬(align) - just·dist 등은 왼쪽


def _wrap(t, pre, post):
    """앞뒤 공백은 표기 밖에 두고 감싼다(**…** · [[색|…]])."""
    core = t.strip()
    if not core:
        return t
    return f"{t[:len(t) - len(t.lstrip())]}{pre}{core}{post}{t[len(t.rstrip()):]}"


def _cell_runs(cell, theme, tx=None):
    """칸 글 → (줄 목록[[(글, 굵게, 색 #RRGGBB|None)]], run 글자 크기 pt 목록, 첫 문단 정렬 'left'|'center'|'right').
    문단 = 줄(가운데 빈 문단도 남기고 앞뒤 빈 줄은 _cell_compose 가 뺀다), 줄바꿈(수직 탭)도 줄. 색 = run 의 a:solidFill(테마 색은 _color 로) ·
    없으면 표 스타일 글 색(tx = (색, 굵게) - _tbl_style_cell). 투명도는 글자 색에 쓰지 않는다(덱 [[색|글]] 은 6자리)."""
    lines, sizes, align = [], [], None
    sc, sb = tx or (None, False)
    for p in cell.text_frame.paragraphs:
        if align is None:
            pPr = p._p.find(f"{_A}pPr")
            align = ALGN_OF.get(pPr.get("algn") if pPr is not None else None, "left")
        cur = []
        for r in p.runs:
            t = r.text
            if not t:
                continue
            if r.font.size is not None:
                sizes.append(r.font.size.pt)
            rPr = r._r.find(f"{_A}rPr")
            col = _color(rPr.find(f"{_A}solidFill"), theme) if rPr is not None else None
            bold = r.font.bold if r.font.bold is not None else sb
            for k, part in enumerate(t.replace("\x0b", "\n").split("\n")):
                if k:
                    lines.append(cur)
                    cur = []
                if part:
                    cur.append((part, bool(bold), (col or sc or "")[:7] or None))
        if not cur and p.text:
            cur = [(p.text.replace("\x0b", " "), False, None)]
        lines.append(cur)
    return lines, sizes, align or "left"


def _cell_compose(lines, base, head=False):
    """줄 목록 → 칸 글. 굵은 run 은 **…**(머리 행 칸 head = 굵게가 기본이라 표기하지 않는다), 기준 색(base - 표 color/headColor)과 다른 색 run 은
    이어진 것끼리 [[#RRGGBB|…]](덱 인라인 색 · render.js runs 와 같은 표기)."""
    out = []
    for runs_ in lines:
        groups = []
        for t, b, c in runs_:
            t = mark_esc(mark_unesc(t))  # 칸 글의 * == [[ 도 표기로 읽히지 않게(글 요소 _mark_piece 와 같다 - 우리 export 가 남긴 막음 글자는 먼저 뺀다)
            c = c if c != base else None
            if groups and groups[-1][0] == c:
                groups[-1][1].append((t, b))
            else:
                groups.append((c, [(t, b)]))
        s = ""
        for c, items in groups:
            inner = "".join(_wrap(t, "**", "**") if b and not head else t for t, b in items)
            s += _wrap(inner, f"[[{c}|", "]]") if c else inner
        out.append(s.rstrip())
    return "\n".join(out).strip("\n")


def _tbl_styles(prs):
    """표 스타일 정의(ppt/tableStyles.xml) → {styleId: a:tblStyle}. 내장 스타일은 파일에 정의가 없으면 풀지 못한다(그 표는 스타일 없이)."""
    try:
        from lxml import etree
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT
        root = etree.fromstring(prs.part.part_related_by(RT.TABLE_STYLES).blob)
        return {s.get("styleId"): s for s in root.findall(f"{_A}tblStyle") if s.get("styleId")}
    except Exception:  # noqa: BLE001 - 파트 없음 · 깨짐
        return {}


def _tbl_style_part(st, name, theme):
    """표 스타일의 한 부분(wholeTbl · band1H · band2H · firstRow) → (채움 색 | "none" | None, 글 색 | None, 굵게 bool | None)."""
    part = st.find(f"{_A}{name}") if st is not None else None
    if part is None:
        return None, None, None
    fill = None
    tcs = part.find(f"{_A}tcStyle")
    if tcs is not None:
        f = tcs.find(f"{_A}fill")
        if f is not None:
            if f.find(f"{_A}noFill") is not None:
                fill = "none"
            elif f.find(f"{_A}solidFill") is not None:
                fill = _color(f.find(f"{_A}solidFill"), theme)
        fr = tcs.find(f"{_A}fillRef")
        if fill is None and fr is not None:
            fill = "none" if (fr.get("idx") or "0") == "0" else _color(fr, theme)
    col, bold = None, None
    tx = part.find(f"{_A}tcTxStyle")
    if tx is not None:
        col = _color(tx, theme) or _color(tx.find(f"{_A}fontRef"), theme)
        if tx.get("b") in ("on", "off"):
            bold = tx.get("b") == "on"
    return fill, col, bold


def _tbl_bg(sh, styles, theme):
    """표 스타일의 표 배경(a:tblBg - solidFill 또는 테마 채움 스타일 fillRef idx) → f(세로 비율 0~1) → "#RRGGBB" | None(배경 없음).
    fillRef 는 테마 fillStyleLst[idx-1] 의 phClr 자리에 그 색을 넣어 푼다 - 선형 그라데이션은 위→아래(ang 90°)면 비율에서 정지점 사이를 섞고, 다른 각도는 가운데 값."""
    import copy
    tblPr = sh.table._tbl.tblPr
    sid = tblPr.find(f"{_A}tableStyleId") if tblPr is not None else None
    st = styles.get((sid.text or "").strip()) if sid is not None else None
    bg = st.find(f"{_A}tblBg") if st is not None else None
    if bg is None:
        return None
    fill = next((c for c in (bg.find(f"{_A}fill") if bg.find(f"{_A}fill") is not None else bg) if c.tag.split("}")[-1] in ("solidFill", "gradFill")), None)  # a:fill/채움 또는 바로 채움
    if fill is None:
        fr = bg.find(f"{_A}fillRef")
        try:
            idx = int(fr.get("idx") or 0) if fr is not None else 0
        except ValueError:
            idx = 0
        if not 1 <= idx <= len(theme.fill_styles):
            return None
        ph = _color(fr, theme)
        fill = copy.deepcopy(theme.fill_styles[idx - 1])
        for c in list(fill.iter(f"{_A}schemeClr")):
            if c.get("val") == "phClr" and ph:
                c.tag = f"{_A}srgbClr"
                c.set("val", ph[1:7])
    tag = fill.tag.split("}")[-1]
    if tag == "solidFill":
        c = _color(fill, theme)
        return (lambda f: c[:7]) if c else None
    if tag != "gradFill":
        return None
    stops = sorted((int(gs.get("pos") or 0) / 100000, _color(gs, theme)) for gs in fill.findall(f"{_A}gsLst/{_A}gs"))
    stops = [(p_, c[:7]) for p_, c in stops if c]
    if not stops:
        return None
    lin = fill.find(f"{_A}lin")
    vertical = lin is not None and (lin.get("ang") or "0") == "5400000"

    def at(f):
        f = f if vertical else 0.5
        if f <= stops[0][0]:
            return stops[0][1]
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if f <= p1:
                t = (f - p0) / (p1 - p0) if p1 > p0 else 0
                return "#" + "".join(f"{round(int(c0[k:k + 2], 16) * (1 - t) + int(c1[k:k + 2], 16) * t):02X}" for k in (1, 3, 5))
        return stops[-1][1]
    return at


def _over(col, bg):
    """칸 채움(#RRGGBB[AA] | None) 을 표 배경(#RRGGBB) 위에 알파 합성한 불투명 색 - 채움 없으면 배경."""
    if not col:
        return bg
    if len(col) < 9:
        return col
    a = int(col[7:9], 16) / 255
    return "#" + "".join(f"{round(int(col[k:k + 2], 16) * a + int(bg[k:k + 2], 16) * (1 - a)):02X}" for k in (1, 3, 5))


def _tbl_style_cell(sh, styles, theme):
    """표의 tableStyleId 가 tableStyles.xml 에 정의돼 있으면 (머리 행 켬?, 칸(i) → (채움, 글 색, 굵게)) - 우선순위 firstRow > band1H/band2H > wholeTbl.
    tcPr 의 칸 채움 · run 색이 있으면 그쪽이 이긴다(_table). 테두리(tcBdr)·첫 열 · 마지막 행/열 · 세로 줄무늬는 풀지 않는다. 정의가 없으면 None."""
    tblPr = sh.table._tbl.tblPr
    sid = tblPr.find(f"{_A}tableStyleId") if tblPr is not None else None
    st = styles.get((sid.text or "").strip()) if sid is not None else None
    if st is None:
        return None
    on = lambda k: tblPr.get(k) in ("1", "true")  # noqa: E731
    first, band = on("firstRow"), on("bandRow")
    whole, b1, b2, head = (_tbl_style_part(st, n, theme) for n in ("wholeTbl", "band1H", "band2H", "firstRow"))

    def cell(i):
        layers = [whole]
        if band and not (first and i == 0):
            layers.append(b1 if (i - (1 if first else 0)) % 2 == 0 else b2)
        if first and i == 0:
            layers.append(head)
        fill, col, bold = None, None, False
        for f, c, b in layers:
            fill = f if f is not None else fill
            col = c or col
            bold = b if b is not None else bold
        return (None if fill == "none" else fill), col, bold
    return first, cell


def _table(sh, scale, theme, styles=None):
    """PowerPoint 표(graphicFrame a:tbl) → 렌더 표(type table) 필드. 병합 = merge [[행, 열, 행수, 열수]](gridSpan · rowSpan · hMerge · vMerge),
    칸 선 = borders [[행, 열, 변, 색, 두께 px, 종류?]], 칸 채움 = cellFill [[행, 열, 색]], 열 폭 colW · 행 높이 rowH(px), 글자 크기 pt(가장 흔한 run 크기).
    열 정렬 align = 열마다 칸 첫 문단 algn 의 다수(덱 표는 열 단위 - 다른 칸 수는 alignMixed), 글 색 = 가장 흔한 run 색 → color(머리 행이 켜져 있으면
    머리 행은 headColor), 그와 다른 run 은 칸 글에 [[#RRGGBB|…]]. 표 스타일(tableStyleId)이 tableStyles.xml 에 정의돼 있으면 머리 행 · 줄무늬 · 전체의
    채움 · 글 색 · 굵게를 칸 값으로 굽는다(_tbl_style_cell). 칸 세로 정렬(anchor) · 칸 여백(marL…)은 덱 표(table)에 칸 값이 없어 옮기지 않는다.
    맞닿은 변(위 칸 lnB ↔ 아래 칸 lnT · 왼쪽 칸 lnR ↔ 오른쪽 칸 lnL)은 위·왼쪽 칸(합친 칸이면 그 원점)이 한 번만 가진다 - common.resolve_edges
    (feat/table-edges)의 '명시 > 기본'·'같으면 위·왼쪽 칸' 규칙의 역방향이라 다시 내보내면 두 칸에 같은 값이 쓰인다. 둘이 다르면 위·왼쪽 값
    (PowerPoint 가 그리는 쪽), 위·왼쪽에 색 있는 선 요소가 없을 때만 아래·오른쪽 값. 합친 칸의 바깥 변은 그 변에 닿은 바닥 칸의 선(오른쪽 = 마지막 열 칸 lnR ·
    아래 = 마지막 행 칸 lnB)으로 원점에 둔다(덱은 원점 칸 값으로 합친 칸 네 변을 그린다).
    칸 선이 하나라도 적힌 표(우리 export · 칸마다 선을 단 표)는 머리 행 기본 서식을 끄고(header false - 채움·굵기는 칸 값으로) 기본 선 rule 은
    모든 칸 아래 선이 같은 실선 1px 이면 그 색(그 선들은 borders 에 적지 않음), 아니면 투명(#00000000) - PowerPoint 에 없는 선이 생기지 않게."""
    tbl = sh.table
    nr, nc = len(tbl.rows), len(tbl.columns)
    rows, sizes, merge = [], [], []
    tst = _tbl_style_cell(sh, styles or {}, theme)
    sty = tst[1] if tst else (lambda i: (None, None, False))
    runs_of, aligns = {}, [[] for _ in range(nc)]  # (행, 열) → 줄 목록(색은 아래에서 기준 색이 정해진 뒤 글로) · 열마다 칸 정렬
    area = [[(i, j, 1, 1) for j in range(nc)] for i in range(nr)]
    for i in range(nr):
        row = []
        for j in range(nc):
            c = tbl.cell(i, j)
            if c.is_spanned:
                row.append("")
                continue
            _f, scol, sbold = sty(i)
            lines, sz, al = _cell_runs(c, theme, (scol, sbold))
            runs_of[(i, j)] = lines
            aligns[j].append(al)
            row.append("")
            sizes += sz
            if c.is_merge_origin:
                rs, cs = max(1, min(c.span_height, nr - i)), max(1, min(c.span_width, nc - j))
                if rs > 1 or cs > 1:
                    merge.append([i, j, rs, cs])
                    for a in range(i, i + rs):
                        for b in range(j, j + cs):
                            area[a][b] = (i, j, rs, cs)
        rows.append(row)

    def tcpr(i, j):
        return tbl.cell(i, j)._tc.find(f"{_A}tcPr")

    def side(i, j, s):
        p = tcpr(i, j)
        return _ln(p.find(f"{_A}ln{s}") if p is not None else None, theme)
    explicit = any(p is not None and any(p.find(f"{_A}ln{s}") is not None for s in "LRTB") for p in (tcpr(i, j) for i in range(nr) for j in range(nc)))
    segs = {}  # (소유 영역 원점 행, 열, 변) → [(바닥 칸 한 칸 길이 변의 값, 맞은편 영역 키 또는 None)]
    for i in range(nr):
        for j in range(nc):
            r, c, rs, cs = area[i][j]
            if i == r:  # 영역 위 변 - 첫 행이면 제 lnT, 아니면 위 영역의 아래 변(위 칸 소유)
                if i == 0:
                    segs.setdefault((r, c, "T"), []).append((side(i, j, "T"), None))
                else:
                    a, b = side(i - 1, j, "B"), side(i, j, "T")
                    segs.setdefault(area[i - 1][j][:2] + ("B",), []).append((a if a is not None else b, (r, c, "T")))
            if j == c:  # 영역 왼쪽 변 - 첫 열이면 제 lnL, 아니면 왼쪽 영역의 오른쪽 변(왼쪽 칸 소유)
                if j == 0:
                    segs.setdefault((r, c, "L"), []).append((side(i, j, "L"), None))
                else:
                    a, b = side(i, j - 1, "R"), side(i, j, "L")
                    segs.setdefault(area[i][j - 1][:2] + ("R",), []).append((a if a is not None else b, (r, c, "L")))
            if i == nr - 1:
                segs.setdefault((r, c, "B"), []).append((side(i, j, "B"), None))
            if j == nc - 1:
                segs.setdefault((r, c, "R"), []).append((side(i, j, "R"), None))

    def strength(v):
        return float(v[1]) if isinstance(v, list) else -1.0
    # 합친 칸 한 변에 바닥 칸마다 다른 선(PowerPoint 는 칸마다 그린다) - 덱은 영역 변마다 값 하나라, 소유 영역에는 가장 약한 값(없음 < 가는 선)을 두고
    # 더 굵은 구간은 맞은편 칸의 변(T · L)에 적는다(resolve_edges 의 '굵은 쪽' 규칙으로 그 구간만 이긴다). 그래도 못 담는 구간은 edgeConflicts 로 센다
    own, conflicts = {}, 0
    for key, lst in segs.items():
        vals = [v for v, _ in lst]
        weak = min(vals, key=strength)
        own[key] = weak
        for v, other in lst:
            if v == weak:
                continue
            if other is None or strength(v) <= strength(weak) or (other in own and own[other] != v):
                conflicts += 1
            else:
                own[other] = v
    out = {"rows": rows}
    if merge:
        out["merge"] = merge
    fills = []  # 칸 채움 [행, 열, 색] - 칸 tcPr 채움 > 표 스타일 채움(_tbl_style_cell)
    bgf = _tbl_bg(sh, styles or {}, theme)  # 표 스타일의 표 배경(tblBg - Themed Style 계열) - 덱 표에 배경 필드가 없어 칸 채움에 합성
    hs = [max(1, int(rw.height or 0)) for rw in tbl.rows]
    for i in range(nr):
        for j in range(nc):
            if area[i][j][:2] != (i, j):
                continue  # 합친 칸에 덮인 칸 - 원점 칸 값을 쓴다
            p = tcpr(i, j)
            nofill = p is not None and p.find(f"{_A}noFill") is not None  # 칸이 채움 없음을 적었다 - 스타일 채움보다 앞선다
            col = None if nofill else (_color(p.find(f"{_A}solidFill"), theme) if p is not None else None) or sty(i)[0]
            if bgf:  # 배경 위에 칸 채움(반투명이면 알파 합성 · 없으면 배경) - 배경 색은 그 행 가운데 높이의 색(위→아래 그라데이션)
                bgc = bgf((sum(hs[:i]) + hs[i] / 2) / sum(hs))
                col = _over(col, bgc) if bgc else col
            if col:
                fills.append([i, j, col])
    # 머리 행 - 정의를 푼 표 스타일이 있으면 그 firstRow 표시, 칸 선이 적힌 표는 끔, 아니면 덱 기본(켬).
    # 단 칸 선이 적힌 표라도 보이는 선이 '본문 행 아래 선'(모두 같은 1px 실선 또는 없음)뿐이고 첫 행 아래 선이 없으며 첫 행 칸이 모두 같은 채움 · 모든 run 굵게면
    # 우리 export 가 머리 행 표(header true)를 쓴 꼴이다(export 는 firstRow 표지를 남기지 않고 머리 칸을 채움 · 굵게 · 글 색으로, 머리 아래 선은 없이 쓴다) → 머리 행 켬
    head = False if explicit else (tst[0] if tst else True)
    head_rule = None
    if explicit and not tst and nr >= 2 and not any(m[0] == 0 and m[2] > 1 for m in merge):
        f0 = [f[2] for f in fills if f[0] == 0]
        r0 = [b for k in runs_of if k[0] == 0 for ln in runs_of[k] for _t, b, _c in ln]
        others = [v for (r, c, s), v in own.items() if not (s == "B" and r > 0)]
        body_b = [v for (r, c, s), v in own.items() if s == "B" and r > 0]
        lines_ok = all(not isinstance(v, list) for v in others) and (
            all(not isinstance(v, list) for v in body_b) or all(isinstance(v, list) and v == body_b[0] and v[1] == 1 and not v[2] for v in body_b))
        if lines_ok and len(f0) == sum(1 for (i, j) in runs_of if i == 0) and len(set(f0)) == 1 and r0 and all(r0):
            head, explicit = True, False
            head_rule = body_b[0][0] if body_b and isinstance(body_b[0], list) else "#00000000"

    def base_of(keys):  # 가장 흔한 run 색(같으면 먼저 나온 것) - 색 없는 run 도 한 표로 센다
        cnt = {}
        for k in keys:
            for ln in runs_of[k]:
                for _t, _b, c in ln:
                    cnt[c] = cnt.get(c, 0) + 1
        return max(cnt, key=cnt.get) if cnt else None
    body = [k for k in runs_of if not (head and k[0] == 0)]
    base = base_of(body)
    hbase = base_of([k for k in runs_of if k[0] == 0]) if head else None
    for (i, j), lines in runs_of.items():
        rows[i][j] = _cell_compose(lines, hbase if head and i == 0 else base, head and i == 0)
    if base:
        out["color"] = base
    if hbase:
        out["headColor"] = hbase
    al, mixed = [], 0
    for lst in aligns:
        pick = max(dict.fromkeys(lst), key=lst.count) if lst else "left"
        mixed += sum(1 for a in lst if a != pick)
        al.append("" if pick == "left" else pick)
    while al and not al[-1]:
        al.pop()
    if al:
        out["align"] = al
    if mixed:
        out["alignMixed"] = mixed  # 열 정렬과 다른 칸 수(덱 표는 칸마다 정렬이 없다)
    f0 = [f for f in fills if f[0] == 0]
    if head and f0 and len(f0) == sum(1 for (i, j) in runs_of if i == 0) and len({f[2] for f in f0}) == 1:
        out["headFill"] = f0[0][2]  # 머리 행 채움이 모두 같으면 headFill(덱 머리 행 값) - 칸 채움에서는 뺀다
        fills = [f for f in fills if f[0] != 0]
    if fills:
        out["cellFill"] = fills
    if tst or head_rule:
        out["header"] = head
    if head_rule:
        out["rule"] = head_rule  # 본문 행 아래 선 색(없으면 투명)
    if explicit:
        out["header"] = False
        bvals = [v for (r, c, s), v in own.items() if s == "B"]
        rule = bvals[0][0] if bvals and all(isinstance(v, list) and v == bvals[0] and v[1] == 1 and not v[2] for v in bvals) else None
        out["rule"] = rule or "#00000000"
        bds = []
        for (r, c, s), v in sorted(own.items(), key=lambda kv: (kv[0][0], kv[0][1], "TBLR".index(kv[0][2]))):
            if not isinstance(v, list) or (s == "B" and rule):
                continue
            b = [r, c, s, v[0], v[1]] + ([v[2]] if v[2] else [])
            m = next((x for x in bds if x[:2] == b[:2] and x[3:] == b[3:]), None)  # 같은 칸의 같은 값 변은 한 줄로(TBLR 조합)
            if m:
                m[2] += s
            else:
                bds.append(b)
        if bds:
            out["borders"] = bds
        if conflicts:
            out["edgeConflicts"] = conflicts
    try:
        out["colW"] = [_px(round(int(col.width) * scale * EMU_PX)) for col in tbl.columns]
        out["rowH"] = [_px(round(int(rw.height) * scale * EMU_PX)) for rw in tbl.rows]
    except Exception:  # noqa: BLE001
        pass
    if sizes:
        out["pt"] = max(set(sizes), key=sizes.count)
    return out


def _fill(sp_pr, style, theme):
    """도형 채움 → ("#RRGGBB[AA]" · {"gradient": …}(선형) · "none", None) 또는 (None, 옮기지 않은 종류 - 그림·무늬·경로 그라데이션)."""
    if sp_pr is not None:
        if sp_pr.find(f"{_A}noFill") is not None:
            return "none", None
        sf = sp_pr.find(f"{_A}solidFill")
        if sf is not None:
            return _color(sf, theme) or "none", None
        gf = sp_pr.find(f"{_A}gradFill")
        if gf is not None:
            lin = gf.find(f"{_A}lin")
            stops = [[round(int(g.get("pos") or 0) / 100000, 3), _color(g, theme)] for g in gf.iter(f"{_A}gs")]
            stops = [s for s in stops if s[1]]
            if lin is None or len(stops) < 2:
                return None, "gradFill(경로·방사형)"
            return {"gradient": {"angle": round(int(lin.get("ang") or 0) / 60000, 2), "stops": stops}}, None
        for k in ("blipFill", "pattFill", "grpFill"):
            if sp_pr.find(f"{_A}{k}") is not None:
                return None, k
    if style is not None:  # 스타일 참조(p:style fillRef) - idx 0 = 채움 없음, 그 밖은 참조 색의 단색으로 근사
        fr = style.find(f"{_A}fillRef")
        if fr is not None:
            return ("none", None) if (fr.get("idx") or "0") == "0" else (_color(fr, theme) or "none", None)
    return "none", None


def _line_style(sp_pr, style, theme):
    """도형 테두리 → [색, 두께 px, 종류] · "none" · None(그라데이션 선 - 옮기지 않음). 색이 없으면 스타일 참조(lnRef)의 색 · 테마 선 굵기."""
    ln = sp_pr.find(f"{_A}ln") if sp_pr is not None else None
    v = _ln(ln, theme) if ln is not None else None
    if v is not None:
        return v
    if ln is not None and ln.find(f"{_A}gradFill") is not None:
        return None
    if style is not None:
        lr = style.find(f"{_A}lnRef")
        if lr is not None and (lr.get("idx") or "0") != "0":
            col = _color(lr, theme)
            if col:
                try:
                    w = int(ln.get("w")) if ln is not None and ln.get("w") else theme.ln_w[min(len(theme.ln_w), int(lr.get("idx"))) - 1]
                except (TypeError, ValueError, IndexError):
                    w = 9525
                pd = ln.find(f"{_A}prstDash") if ln is not None else None
                return [col, _px(w), DASH_OF.get(pd.get("val") if pd is not None else "", "")]
    return "none"


def _shape_style(sh, item, theme):
    """글자 없는 도형(사각형 · 둥근 사각형 · 타원 · 프리셋)·연결선의 채움·테두리·회전·화살 머리를 item 에 담는다."""
    el = sh._element
    sp_pr, style = el.find(f"{_P}spPr"), el.find(f"{_P}style")
    if el.tag == f"{_P}cxnSp" or item.get("prst") in ("line", "straightConnector1"):
        item["kind"] = "line"
        xfrm = sp_pr.find(f"{_A}xfrm") if sp_pr is not None else None
        item["flip"] = [xfrm is not None and xfrm.get(k) in ("1", "true") for k in ("flipH", "flipV")]
        v = _line_style(sp_pr, style, theme)
        if isinstance(v, list):
            item["line"] = v
        ln = sp_pr.find(f"{_A}ln") if sp_pr is not None else None
        item["heads"] = [ln is not None and ln.find(f"{_A}{k}") is not None and (ln.find(f"{_A}{k}").get("type") or "none") != "none" for k in ("headEnd", "tailEnd")]
        item["ends"] = [{"type": e.get("type"), "w": e.get("w") or "med", "len": e.get("len") or "med"} if h else None
                        for h, e in zip(item["heads"], (ln.find(f"{_A}{k}") if ln is not None else None for k in ("headEnd", "tailEnd")))]  # 화살촉 종류 · 크기
        _dash_full(ln, item)
        if item.get("prst") in ROUTE_OF:
            item["route"] = ROUTE_OF[item["prst"]]
        return
    f, unsupported = _fill(sp_pr, style, theme)
    if f is not None:
        item["fill"] = f
    if unsupported:
        item["fillSkipped"] = unsupported
    v = _line_style(sp_pr, style, theme)
    item["line"] = v if v is not None else "none"
    _dash_full(sp_pr.find(f"{_A}ln") if sp_pr is not None else None, item)
    if item.get("prst") == "roundRect":
        gd = el.find(f".//{_A}prstGeom/{_A}avLst/{_A}gd")
        try:
            adj = int((gd.get("fmla") or "val 16667").split()[-1]) if gd is not None else 16667
        except ValueError:
            adj = 16667
        item["adj"] = adj / 100000
    _xfrm_of(sh, item)
    fx, lost = _effects(sp_pr, theme)
    item.update(fx)  # 그림자(shadow) · 광선(effect glow) · 부드러운 가장자리(effect softEdge) - 덱 EFFECT 에 있는 것만
    if lost:
        item["effectSkipped"] = lost  # 안쪽 그림자 · 반사 · 3차원 등 - 옮기지 않는다(개수)


def _dash_full(ln, item):
    """선 · 도형 테두리의 선 모양을 prstDash 그대로(DASH_FULL) - item line [색, 굵기, 모양] 의 모양을 바꾼다(표 칸 선은 DASH_OF 그대로)."""
    pd = ln.find(f"{_A}prstDash") if ln is not None else None
    if isinstance(item.get("line"), list) and pd is not None and pd.get("val") in DASH_FULL:
        item["line"][2] = DASH_FULL[pd.get("val")]


def _xfrm_of(sh, item):
    """회전(도) · 뒤집기 → item rot · flipH · flipV(덱 요소 필드와 같은 이름)."""
    try:
        if sh.rotation:
            item["rot"] = round(sh.rotation, 2)
    except Exception:  # noqa: BLE001
        pass
    xfrm = sh._element.find(f"./*/{_A}xfrm")
    for k in ("flipH", "flipV"):
        if xfrm is not None and xfrm.get(k) in ON:
            item[k] = True


SHADOW_DEF = {"blur": 6, "dx": 2, "dy": 3, "color": "#000000", "alpha": 0.3}  # export_pptx.apply_shadow 기본값(shadow: true)
EFFECT_LV = {"softEdge": (6, 12, 24), "round": (8, 16, 32), "glow": (8, 16, 24)}  # export_pptx EFFECT_PX(수준 1~3 → px)


def _level(kind, px):
    """효과 크기 px → 덱 effectLevel(1~3 중 가장 가까운 것)."""
    lv = EFFECT_LV[kind]
    return min(range(3), key=lambda i: abs(lv[i] - px)) + 1


def _shadow_of(e, theme):
    """a:outerShdw → 덱 shadow {blur, dx, dy, color, alpha}(export apply_shadow 의 반대) - 기본값과 같으면 true."""
    import math
    def num(k):
        try:
            return int(e.get(k) or 0)
        except ValueError:
            return 0
    dist, ang = num("dist") / EMU_PX, math.radians(num("dir") / 60000)
    c = next((x for x in e if x.tag.split("}")[-1] in ("srgbClr", "schemeClr", "sysClr", "prstClr", "scrgbClr")), None)
    col = (_color(e, theme) or "#000000")[:7]
    al = c.find(f"{_A}alpha") if c is not None else None
    try:
        alpha = int(al.get("val")) / 100000 if al is not None else 1.0
    except (TypeError, ValueError):
        alpha = 1.0
    o = {"blur": round(num("blurRad") / EMU_PX, 1), "dx": round(dist * math.cos(ang), 1) + 0.0, "dy": round(dist * math.sin(ang), 1) + 0.0, "color": col, "alpha": round(alpha, 2)}
    same = all(abs(o[k] - SHADOW_DEF[k]) < 0.051 for k in ("blur", "dx", "dy", "alpha")) and o["color"] == SHADOW_DEF["color"]
    return True if same else o


def _effects(sp_pr, theme):
    """spPr 의 a:effectLst → ({shadow · effect · effectLevel · effectColor}, 버린 효과 수). 덱 효과는 하나뿐이라 광선 · 부드러운 가장자리가 둘 다면 앞의 것."""
    eff = sp_pr.find(f"{_A}effectLst") if sp_pr is not None else None
    out, lost = {}, 0
    for e in (eff if eff is not None else []):
        tag = e.tag.split("}")[-1]
        try:
            rad = int(e.get("rad") or 0) / EMU_PX
        except ValueError:
            rad = 0
        if tag == "outerShdw" and "shadow" not in out:
            out["shadow"] = _shadow_of(e, theme)
        elif tag in ("glow", "softEdge") and "effect" not in out:
            out["effect"] = tag
            lv = _level(tag, rad)
            if lv != 2:
                out["effectLevel"] = lv
            if tag == "glow":
                c = (_color(e, theme) or "")[:7]
                if c:
                    out["effectColor"] = c
        else:
            lost += 1
    return out, lost


_IMG_NAME = re.compile(r"[^\s\\/]+(?:[ ][^\s\\/]+)*\.(?:png|jpe?g|gif|bmp|svg|emf|wmf|tiff?)", re.I)


def _file_name_alt(descr):
    """descr 이 그림 파일 이름 꼴인가 - 확장자(png · jpg · jpeg · gif · bmp · svg · emf · wmf · tif · tiff)로 끝나는 한 줄, 경로(\\ /) 포함 가능.
    줄바꿈이 있거나 마지막 경로 조각이 빈칸 섞인 문장(낱말 셋 이상)이면 사람이 쓴 글로 본다."""
    s = (descr or "").strip()
    if not s or "\n" in s or "\r" in s:
        return False
    last = re.split(r"[\\/]", s)[-1]
    return bool(_IMG_NAME.fullmatch(last)) and len(last.split()) < 3


def _pic_style(sh, item, theme):
    """그림 서식 → item: 회전 · 뒤집기 · 투명도(alphaModFix → opacity) · 테두리(a:ln → border {c, w pt, dash}) · 대체 텍스트(descr → alt) ·
    둥근/원 자르기(prstGeom roundRect · ellipse → effect round · circle) · 그림자 · 광선 · 부드러운 가장자리 · 톤(흑백 · 어둡게 · 세피아 · 흐리게).
    덱 그림 효과는 하나 - 겹치면 자르기 모양이 이기고 나머지는 버린 수(effectSkipped)로."""
    el = sh._element
    sp_pr = el.find(f"{_P}spPr")
    _xfrm_of(sh, item)
    blip = el.find(f".//{_A}blip")
    am = blip.find(f"{_A}alphaModFix") if blip is not None else None
    if am is not None and am.get("amt"):
        try:
            item["opacity"] = round(int(am.get("amt")) / 100000, 3)
        except ValueError:
            pass
    import shape_style
    fr = shape_style.frame_from(sp_pr)  # 액자(0.26.73) - 내보내기(apply_effect frame)가 쓰는 흰 실선 + 액자 기본 그림자와 정확히 같으면 테두리 · 그림자 대신 effect frame
    ln = sp_pr.find(f"{_A}ln") if sp_pr is not None else None
    v = _ln(ln, theme) if ln is not None and not fr else None
    if isinstance(v, list):
        w = round(int(ln.get("w") or 12700) / 12700, 2)
        b = {"c": v[0], "w": int(w) if w == int(w) else w}
        pd = ln.find(f"{_A}prstDash")
        full = DASH_FULL.get(pd.get("val")) if pd is not None else None  # 선 모양 9가지 그대로(0.26.65 - 선 · 도형 테두리와 같은 DASH_FULL · dash · sysDot/dot 은 전과 같은 dash · dot)
        if full:
            b["dash"] = full
        item["border"] = b
    nv = el.find(f"{_P}nvPicPr/{_P}cNvPr")
    if nv is not None and (nv.get("descr") or "").strip() and not _file_name_alt(nv.get("descr")):
        item["alt"] = nv.get("descr").strip()[:500]  # 그림 파일 이름(python-pptx · PowerPoint 가 저절로 넣는 값)은 대체 텍스트가 아니다
    lost = 0
    g = sp_pr.find(f"{_A}prstGeom") if sp_pr is not None else None
    prst = g.get("prst") if g is not None else "rect"
    if prst == "ellipse":
        item["effect"] = "circle"
    elif prst == "roundRect":
        gd = g.find(f"{_A}avLst/{_A}gd")
        try:
            adj = int((gd.get("fmla") or "val 16667").split()[-1]) if gd is not None else 16667
        except ValueError:
            adj = 16667
        box = item.get("box") or [0, 0, 100, 100]
        item["effect"] = "round"
        lv = _level("round", adj / 100000 * min(box[2], box[3]))
        if lv != 2:
            item["effectLevel"] = lv
    elif prst != "rect":
        lost += 1  # 그 밖의 모양 자르기(별 · 육각형 …)
    fx, n = _effects(sp_pr, theme)
    if fr:  # 액자의 그림자는 액자 기본 그림자(내보내기가 다시 넣는다) - shadow 로 따로 남기지 않는다
        fx = {k: v for k, v in fx.items() if k != "shadow"}
        item.update(fr)
    if "effect" in fx and "effect" in item:
        n += 1
        fx = {k: v for k, v in fx.items() if k == "shadow"}
    item.update(fx)
    lost += n
    if blip is not None:
        tags = [x.tag.split("}")[-1] for x in blip]
        tone = None
        if "grayscl" in tags:
            tone = "sepia" if "duotone" in tags else "gray"
        elif "lum" in tags and (blip.find(f"{_A}lum").get("bright") or "0").startswith("-"):
            tone = "dim"
        elif blip.find(f".//{{http://schemas.microsoft.com/office/drawing/2010/main}}artisticBlur") is not None:
            tone = "blur"
        if tone:
            item["tone"] = tone
        lost += sum(1 for t in tags if t in ("biLevel", "clrChange", "clrRepl", "hsl", "tint", "alphaBiLevel", "alphaCeiling", "alphaFloor", "alphaInv",
                                              "alphaMod", "blur", "fillOverlay") or (t == "duotone" and tone != "sepia") or (t == "lum" and tone != "dim"))
        lost += sum(1 for x in blip.iter() if x.tag.endswith("}imgEffect") and x.find("*") is not None and not x.find("*").tag.endswith("}artisticBlur"))
    if lost:
        item["effectSkipped"] = lost


EMPTY_SHAPES = ("rect", "roundRect", "ellipse", "line", "straightConnector1")  # 글자 없어도 요소로 옮기는 기본 도형(+ PRST_TO_SHAPE 프리셋 · 연결선)


class _Images:
    """그림 저장 - 같은 내용(해시)은 한 파일. 웹 형식이 아니면 Pillow 로 PNG 변환을 시도한다."""

    def __init__(self, d, enabled=True):
        self.dir, self.enabled, self.seen, self.saved, self.skipped = d, enabled, {}, 0, []

    def add(self, img, sn, k):
        blob, ext = img.blob, (img.ext or "bin").lower()
        key = hashlib.sha1(blob).hexdigest()
        if key in self.seen:
            return self.seen[key]
        size = None
        if ext not in WEB_EXT or ext in ("jpg", "jpeg", "png"):
            try:
                from PIL import Image
                im = Image.open(io.BytesIO(blob))
                size = list(im.size)
                if ext not in WEB_EXT:
                    buf = io.BytesIO()
                    im.convert("RGBA").save(buf, format="PNG")
                    blob, ext = buf.getvalue(), "png"
            except Exception:  # noqa: BLE001 - Pillow 없음·변환 불가 → 원본 그대로
                pass
        name = f"s{sn:02d}-{k:02d}.{ext}"
        rec = {"file": f"images/{name}", "px": size, "ext": ext}
        if self.enabled:
            self.dir.mkdir(parents=True, exist_ok=True)
            (self.dir / name).write_bytes(blob)
            self.saved += 1
        if ext not in WEB_EXT:
            self.skipped.append(name)
        self.seen[key] = rec
        return rec


class _Warn:
    """가져오며 버렸거나 바꾼 것을 종류별로 센다 → 사람이 읽는 문장 목록(warnings - DOCX 가져오기와 같은 꼴, 편집기 새 문서 창이 보인다).
    슬라이드마다 세는 것(내용을 잃음)은 '슬라이드 n: …', 서식만 바뀐 것은 덱 전체 합계."""

    SLIDE = {"media": "동영상·소리 {k}개는 가져오지 못했습니다", "ole": "포함 개체(OLE) {k}개는 가져오지 못했습니다",
             "linkedPic": "연결된(바깥 파일) 그림 {k}개는 가져오지 못했습니다", "smartart": "SmartArt {k}개는 글만 글머리 목록으로 옮겼습니다",
             "custom": "자유형(사용자 지정 모양) 도형 {k}개는 가져오지 못했습니다", "chartLost": "차트 {k}개는 데이터가 없어 가져오지 못했습니다",
             "dropped": "옮기지 못한 개체 {k}개"}
    DOC = {"fill": "그림·무늬·경로 그라데이션 채움 {k}개는 버렸습니다(채움 없음 또는 단색)", "effect": "도형 효과(그림자 · 광선 · 부드러운 가장자리 밖의 것) {k}개 버림",
           "picEffect": "그림 효과 {k}개 버림", "ptMixed": "글자 크기를 표기로 담지 못한 글 조각 {k}개(링크 글 · 1000px 이상)는 요소 크기로 맞췄습니다",
           "paraMixed": "문단마다 서식(정렬 · 앞뒤 간격 · 들여쓰기)이 다른 글 {k}개는 가장 많이 쓴 값 하나로 맞췄습니다",
           "unconverted": "PNG 로 바꾸지 못한 그림 {k}개는 원본 형식 그대로라 편집기에 보이지 않을 수 있습니다",
           "chartType": "덱에 없는 차트 종류 {k}개는 세로 막대로 옮겼습니다", "alignMixed": "표 칸 정렬 {k}개는 열 정렬로 맞췄습니다(덱 표는 열 단위)",
           "edge": "표 칸 선 {k}개는 합친 칸에 담지 못했습니다", "shapeApprox": "덱에 없는 모양의 글 도형 {k}개는 사각형으로 옮겼습니다",
           "bgSkipped": "무늬 · 방사형(경로) 그라데이션 배경 {k}장은 버렸습니다(배경은 단색 · 선형 그라데이션 · 그림)", "linkColor": "링크 글 {k}개의 글자색 · 형광은 버렸습니다(링크 표기와 겹칠 수 없음)"}

    def __init__(self):
        self.c, self.head = {}, []

    def add(self, kind, n=None, k=1):
        if k:
            key = (kind, n if kind in self.SLIDE else None)
            self.c[key] = self.c.get(key, 0) + k

    def lines(self):
        out = list(self.head)
        for (kind, n), k in sorted(((x, v) for x, v in self.c.items() if x[0] in self.SLIDE), key=lambda kv: (kv[0][1] or 0, list(self.SLIDE).index(kv[0][0]))):
            out.append(f"슬라이드 {n}: " + self.SLIDE[kind].format(k=k))
        for kind, tpl in self.DOC.items():
            if self.c.get((kind, None)):
                out.append(tpl.format(k=self.c[(kind, None)]))
        return out


class _Ctx:
    """가져오기 한 번의 문맥 - 슬라이드 번호(링크 이동) · 지금 슬라이드의 레이아웃 · 마스터(글 상속) · 프레젠테이션 기본 글 서식 · 경고."""

    def __init__(self, prs=None):
        self.count, self.slide_no, self.default_tx = 0, {}, None
        self.n, self.part, self.layout_el, self.master_el, self.on_master = 0, None, None, None, False
        self.warn = _Warn()
        if prs is None:
            return
        self.count = len(prs.slides)
        self.slide_no = {str(s.part.partname): i for i, s in enumerate(prs.slides, 1)}
        self.default_tx = prs._element.find(f"{_P}defaultTextStyle")

    def at(self, n, sld):
        self.n, self.part, self.on_master = n, sld.part, False
        try:
            lay = sld.slide_layout
            self.layout_el, self.master_el = lay._element, lay.slide_master._element
        except Exception:  # noqa: BLE001
            self.layout_el = self.master_el = None
        return self


GROUP_OK = ("text", "shape", "image", "line", "smartart")  # 덱 묶음(group)에 넣을 수 있는 항목 - 표 · 차트 · 묶음은 못 넣는다(export do_group 이 건너뜀)


def _walk(shapes, xf, sn, images, scale, items, theme=None, ctx=None, depth=0):
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    theme = theme or _Theme()
    warn = ctx.warn if ctx is not None else _Warn()
    for sh in shapes:
        st = sh.shape_type
        if st == MSO_SHAPE_TYPE.GROUP:
            # 묶음 - 덱 묶음(한 겹)으로 남긴다. 묶음 안 묶음은 바깥 묶음에 펼치고, 표 · 차트 · 미디어처럼 덱 묶음에 못 넣는 것이 있으면 전처럼 모두 풀어 슬라이드에
            kids = []
            _walk(sh.shapes, xf.child(sh), sn, images, scale, kids, theme, ctx, depth + 1)
            if depth or len(kids) < 2 or any(k["kind"] not in GROUP_OK for k in kids):
                items.extend(kids)
                continue
            gb = xf.box(sh)
            g = {"kind": "group", "name": sh.name, "box": [round(v * scale) for v in gb] if gb else None, "children": kids}
            _xfrm_of(sh, g)
            items.append(g)
            continue
        box = xf.box(sh)
        item = {"kind": "shape", "name": sh.name, "box": [round(v * scale) for v in box] if box else None}
        prst = _prst(sh)
        if prst:
            item["prst"] = prst
            if prst in PRST_TO_SHAPE:
                item["shape"] = PRST_TO_SHAPE[prst]  # 덱 shape 요소의 shape 값
        role = _role(sh)
        if role:
            item["role"] = role
        if getattr(sh, "has_table", False) and sh.has_table:
            item["kind"] = "table"
            item.update(_table(sh, scale, theme, theme.tbl_styles))  # 글(문단 = \n) · 병합 · 칸 선 · 칸 채움 · 열 폭 · 행 높이 · 열 정렬 · 글 색 · 표 스타일
        elif getattr(sh, "has_chart", False) and sh.has_chart:
            item.update(_chart(sh))
            dc = _chart_deck(sh, theme)
            if dc:
                item["deck"] = dc  # 덱 chart 필드(종류 · 누적 · 콤보 · 보조 축 · 값 표시 · 범례 · 계열 색 …) - clip_paste._chart(붙여넣기와 같은 규칙)
            elif str(item.get("type") or "").upper() not in CHART_MAP:
                warn.add("chartType")
        elif st == MSO_SHAPE_TYPE.PICTURE or (sh.is_placeholder and hasattr(sh, "image") and role == "picture"):
            try:
                rec = images.add(sh.image, sn, sum(1 for i in items if i["kind"] == "image") + 1)
            except Exception as e:  # noqa: BLE001 - 연결된(외부) 그림 등
                item.update({"kind": "image", "file": None, "note": f"그림을 꺼내지 못함: {e}"})
                warn.add("linkedPic", sn)
            else:
                item.update({"kind": "image", "file": rec["file"], "px": rec["px"]})
                crop = [getattr(sh, f"crop_{k}", 0) or 0 for k in ("left", "top", "right", "bottom")]
                if any(abs(c) > 0.001 for c in crop):
                    item["crop"] = [round(c, 3) for c in crop]
                _pic_style(sh, item, theme)
        elif _is_diagram(sh):
            item["kind"] = "smartart"
            item["texts"] = _smartart_texts(sh) or []
            warn.add("smartart", sn)
        elif st == MSO_SHAPE_TYPE.MEDIA or sh._element.find(f"{_P}nvPicPr/{_P}nvPr/{_A}videoFile") is not None or sh._element.find(f"{_P}nvPicPr/{_P}nvPr/{_A}audioFile") is not None:
            item["kind"] = "media"
            warn.add("media", sn)
        elif st in (MSO_SHAPE_TYPE.EMBEDDED_OLE_OBJECT, MSO_SHAPE_TYPE.LINKED_OLE_OBJECT):
            item["kind"] = "ole"
            warn.add("ole", sn)
        try:
            link = _link_of(sh._element.find(f".//{_P}cNvPr/{_A}hlinkClick"), sh.part, ctx)
        except Exception:  # noqa: BLE001
            link = None
        if link:
            item["link"] = link  # 도형을 누르면 이동(덱 요소 link - export apply_link 의 반대)
        if getattr(sh, "has_text_frame", False) and sh.has_text_frame:
            paras, size, tstyle = _text_of(sh, theme, ctx, scale)
            if paras:
                if item["kind"] == "shape":
                    item["kind"] = "text"  # shape(프리셋 종류)은 그대로 남겨 글이 든 도형임을 알린다
                item["paragraphs"] = paras
                if size:
                    item["pt"] = size
                item["textStyle"] = tstyle  # 글 서식(색 · 굵게 · 글꼴 · 정렬 · 세로 맞춤 · 줄 간격 · 여백 · 줄 바꿈 · 문단 서식) - to_deck 이 요소 필드로
        if item["kind"] == "text" and sh._element.tag == f"{_P}sp" and item.get("prst") not in ("line", "straightConnector1"):
            _shape_style(sh, item, theme)  # 글이 든 도형 - 채움 · 테두리 · 회전 · 뒤집기 · 효과(빈 도형과 같은 규칙) → to_deck 이 rect · ellipse · shape(글 포함)로
            if item.get("prst") not in (None, "rect", "roundRect", "ellipse") and not item.get("shape") and (item.get("fill") not in (None, "none") or item.get("line") != "none"):
                warn.add("shapeApprox")
        if item["kind"] == "shape" and not item.get("role"):
            tag = sh._element.tag.split("}")[-1]
            if tag not in ("sp", "cxnSp") or box is None or not (item.get("shape") or item.get("prst") in EMPTY_SHAPES or tag == "cxnSp"):
                if tag == "sp" and box is not None and sh._element.find(f"{_P}spPr/{_A}custGeom") is not None:
                    warn.add("custom", sn)
                continue  # 글 없는 사용자 도형(custGeom)·잉크 등은 뺀다 - 기본 도형(사각형·타원·선)과 덱 shape 프리셋(화살표·별…)은 요소로
            _shape_style(sh, item, theme)
            if item["kind"] == "line":
                x, y, w, h = item["box"]
                fh, fv = item.pop("flip")
                item["pts"] = [x + w if fh else x, y + h if fv else y, x if fh else x + w, y if fv else y + h]
                try:
                    rot = sh.rotation
                except Exception:  # noqa: BLE001
                    rot = 0
                if item.get("route"):  # 꺾인 · 굽은 연결선 - 90° · 270° 는 세로 먼저(V) · 0° · 180° 는 가로 먼저 · 그 밖 각도는 직선으로
                    r90 = round(rot or 0) % 360
                    if r90 in (90, 270):
                        item["route"] += "V"
                    elif r90 not in (0, 180):
                        item.pop("route")
                if rot:  # 선의 회전 - 가운데를 축으로 끝점을 돌린다(덱 선은 끝점 좌표뿐)
                    import math
                    cx, cy, a = x + w / 2, y + h / 2, math.radians(rot)
                    q = item["pts"]
                    item["pts"] = [round(v, 1) for px_, py_ in ((q[0], q[1]), (q[2], q[3]))
                                   for v in (cx + (px_ - cx) * math.cos(a) - (py_ - cy) * math.sin(a), cy + (px_ - cx) * math.sin(a) + (py_ - cy) * math.cos(a))]
                if not item.get("line"):
                    continue  # 보이지 않는 선
            elif item.get("fill") == "none" and item.get("line") == "none" and not item.get("fillSkipped"):
                continue  # 채움도 선도 없는 빈 글 상자
        for key, kind in (("fillSkipped", "fill"), ("effectSkipped", "picEffect" if item["kind"] == "image" else "effect"), ("alignMixed", "alignMixed"), ("edgeConflicts", "edge")):
            if item.get(key):
                warn.add(kind, k=item[key] if isinstance(item[key], int) and not isinstance(item[key], bool) else 1)
        items.append(item)


def extract(src, out_dir, images=True):
    """PPTX → {source, slideSize, count, slides:[…]} 를 돌려주고 그림을 out_dir/images/ 에 쓴다."""
    from pptx import Presentation
    prs = Presentation(str(src))
    scale = SLIDE_W / prs.slide_width if prs.slide_width else 1 / 9525
    imgs = _Images(out_dir / "images", images)
    theme = _Theme(prs)
    doc = {"source": str(src), "slideSize": [SLIDE_W, round(prs.slide_height * scale)], "count": len(prs.slides), "slides": []}
    ctx = _Ctx(prs)
    hgt = doc["slideSize"][1]
    if abs(hgt - 720) > 4:  # 16:9 가 아님 - 환산은 그대로(폭을 1280 에 맞춤) 두고 알린다
        name = next((nm for nm, r in (("4:3", 0.75), ("16:10", 0.625), ("A4", 0.7071), ("A4 세로", 1.4142)) if abs(hgt / SLIDE_W - r) < 0.006), f"1280×{hgt}")
        ctx.warn.head.append(f"{name} 슬라이드를 16:9 덱 폭(1280)에 맞춰 옮겼습니다 - " + (f"높이가 {hgt}px 라 아래쪽은 장(720) 밖으로 나갈 수 있습니다" if hgt > 720 else f"높이가 {hgt}px 라 아래가 비어 보입니다"))
    sections = _sections(prs)
    bgs = {}  # 레이아웃 · 마스터의 보이는 도형(자리 표시자 아님) - 부품마다 한 번만 읽고 슬라이드마다 복사
    for n, sld in enumerate(prs.slides, 1):
        items = []
        _walk(sld.shapes, _Xf(), n, imgs, scale, items, theme, ctx.at(n, sld))
        under = _master_items(sld, n, bgs, imgs, scale, theme, ctx)
        ctx.at(n, sld)
        title = None
        try:
            if sld.shapes.title is not None:
                title = sld.shapes.title.text_frame.text.replace("\x0b", " ").strip() or None
        except Exception:  # noqa: BLE001
            title = None
        if not title:
            t = next((i for i in items if i.get("role") == "title" and i.get("paragraphs")), None)
            if t is None:  # 제목 자리가 없는 덱(글 상자만) - 위쪽 1/3 안에서 글자가 가장 큰 글 상자를 제목으로 추정
                top = [i for i in items if i["kind"] == "text" and i.get("pt") and i.get("box") and i["box"][1] < doc["slideSize"][1] / 3
                       and not any(p.get("marker") or p.get("bullet") for p in i.get("paragraphs") or [])]  # 글머리 목록은 제목이 아니다
                t = max(top, key=lambda i: i["pt"], default=None)
                if t is not None:
                    t["role"] = "title?"
            title = _plain(" ".join(p["text"] for p in t["paragraphs"])) if t else None
        notes = None
        try:
            if sld.has_notes_slide and sld.notes_slide.notes_text_frame is not None:
                notes = sld.notes_slide.notes_text_frame.text.replace("\x0b", "\n").strip() or None
        except Exception:  # noqa: BLE001
            notes = None
        s = {"n": n, "layout": sld.slide_layout.name if sld.slide_layout is not None else None, "title": title, "shapes": under + items, "notes": notes}
        if sld._element.get("show") == "0":
            s["hidden"] = True
        bg, skipped = _bg_of(sld, ctx, theme, imgs, n)
        if bg:
            s["bg"] = bg  # 배경(슬라이드 → 레이아웃 → 마스터) - 덱 슬라이드 bg(단색 · {color, alpha} · {gradient} · {image})
        if skipped:
            ctx.warn.add("bgSkipped")
        if n in sections:
            s["section"] = sections[n]  # 구분(섹션) - 이 슬라이드부터 새 구분
        doc["slides"].append(s)
    try:  # 댓글(최신 · 옛 형식) - 읽지 못해도 나머지 가져오기는 그대로
        import pptx_comments
        for s, cms in zip(doc["slides"], pptx_comments.read(prs)):
            if cms:
                s["comments"] = cms
    except Exception as e:  # noqa: BLE001
        print(f"  ! 댓글을 읽지 못했습니다: {e}", file=sys.stderr)
    doc["images"] = {"saved": imgs.saved, "unconverted": imgs.skipped}
    ctx.warn.add("unconverted", k=len(imgs.skipped))
    doc["warnings"] = ctx.warn.lines()  # 가져오며 버렸거나 바꾼 것(사람이 읽는 문장) - to_deck 이 덧붙이고 서버가 응답 warnings 로 돌려준다
    return doc


def _master_items(sld, n, cache, imgs, scale, theme, ctx):
    """슬라이드가 쓰는 마스터 · 레이아웃의 보이는 도형(로고 · 띠 · 선 - 자리 표시자가 아닌 것) → 그 슬라이드 맨 아래 순서의 항목(마스터 → 레이아웃 순서, master 표시).
    showMasterSp="0" - 레이아웃에 있으면 마스터 것을, 슬라이드에 있으면(배경 그래픽 숨기기) 둘 다 뺀다. 같은 그림은 파일 하나를 같이 쓴다(_Images 해시)."""
    import copy
    if sld._element.get("showMasterSp") in ("0", "false"):
        return []
    try:
        lay = sld.slide_layout
        mas = lay.slide_master
    except Exception:  # noqa: BLE001
        return []
    parts = ([] if lay._element.get("showMasterSp") in ("0", "false") else [("master", mas)]) + [("layout", lay)]
    out = []
    for kind, obj in parts:
        key = str(obj.part.partname)
        if key not in cache:
            got = []
            ctx.n, ctx.part, ctx.on_master = n, obj.part, True
            ctx.layout_el, ctx.master_el = (lay._element, mas._element)
            try:
                _walk([sh for sh in obj.shapes if not sh.is_placeholder], _Xf(), n, imgs, scale, got, theme, ctx)
            except Exception as e:  # noqa: BLE001 - 읽지 못해도 슬라이드 내용은 그대로
                print(f"  ! {kind} 도형을 읽지 못했습니다: {e}", file=sys.stderr)
                got = []
            for it in got:
                it["master"] = kind
            cache[key] = got
        out += copy.deepcopy(cache[key])
    return out


def _sections(prs):
    """구분(p14:sectionLst) → {슬라이드 번호: 구분 이름} - 구분마다 첫 슬라이드에(빈 구분은 뺀다). export apply_sections 의 반대."""
    ns = "{http://schemas.microsoft.com/office/powerpoint/2010/main}"
    try:
        lst = prs._element.find(f".//{ns}sectionLst")
        num = {str(sid.id): i for i, sid in enumerate(prs.slides._sldIdLst, 1)}
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for sec in (lst if lst is not None else []):
        ids = [x.get("id") for x in sec.iter(f"{ns}sldId")]
        n = next((num[i] for i in ids if i in num), None)
        if n and n not in out and (sec.get("name") or "").strip():
            out[n] = sec.get("name").strip()[:255]
    return out


def _solid_bg(holder, theme):
    """색 요소 → 덱 bg 단색 "#RRGGBB" 또는 {color, alpha}(불투명도는 a:alpha 그대로 - 소수 셋째 자리, common.fill_spec 과 같다) · 못 풀면 None"""
    c = _color(holder, theme)
    if not c:
        return None
    a = next((m.get("val") for ch in holder for m in ch if m.tag == f"{_A}alpha"), None)
    try:
        a = round(int(a) / 100000, 3) if a is not None else 1.0
    except ValueError:
        a = 1.0
    return c[:7] if a >= 0.9995 else {"color": c[:7], "alpha": a}


def _bg_fill(fill, theme, part, imgs, n):
    """배경 채움 요소 하나(a:solidFill · a:gradFill · a:blipFill …) → (덱 bg 값 | None, 못 옮김?).
    선형 그라데이션 → {gradient: {angle, stops: [[위치, #RRGGBB(, 불투명도)]]}}(export grad_fill_el 의 반대), 그림 → {"image": images/… (추출 폴더 기준 - to_deck 이 덱 경로로)}"""
    tag = fill.tag.split("}")[-1]
    if tag == "noFill":
        return None, False
    if tag == "solidFill":
        return _solid_bg(fill, theme), False
    if tag == "gradFill":
        lin = fill.find(f"{_A}lin")
        stops = []
        for g in fill.iter(f"{_A}gs"):
            s = _solid_bg(g, theme)
            if s:
                pos = round(int(g.get("pos") or 0) / 100000, 4)
                stops.append([pos, s] if isinstance(s, str) else [pos, s["color"], s["alpha"]])
        if lin is None or len(stops) < 2:
            return None, True  # 방사형 · 경로 그라데이션
        return {"gradient": {"angle": round(int(lin.get("ang") or 0) / 60000, 2), "stops": stops}}, False
    if tag == "blipFill":
        blip = fill.find(f"{_A}blip")
        rid = blip.get(f"{_R}embed") if blip is not None else None
        try:
            rec = imgs.add(part.related_part(rid), n, 0) if rid and imgs is not None and part is not None else None
        except Exception:  # noqa: BLE001 - 연결된 그림 · 깨진 관계
            rec = None
        return ({"image": rec["file"]}, False) if rec else (None, True)
    return None, True  # 무늬(pattFill) 등


def _bg_of(sld, ctx, theme, imgs=None, n=0):
    """슬라이드 배경 → (덱 bg 값 | None, 버림?) - 슬라이드 · 레이아웃 · 마스터 순서로 처음 적힌 p:bg. common.bg_spec 이 받는 꼴:
    단색 "#RRGGBB" · {color, alpha} · 선형 그라데이션 {gradient} · 그림 {image}(그림은 그 부품의 관계에서 꺼내 다른 그림과 같이 images/ 에).
    테마 배경 스타일(bgRef idx 1001~)은 스타일의 채움에 bgRef 색(phClr 자리)을 넣어 같은 규칙으로. 무늬 · 방사형 그라데이션은 버린다(버림 = True)."""
    import copy
    try:
        lay = sld.slide_layout
        parts = [sld.part, lay.part, lay.slide_master.part]
    except Exception:  # noqa: BLE001
        parts = [getattr(sld, "part", None), None, None]
    for el, part in zip((sld._element, ctx.layout_el, ctx.master_el), parts):
        bg = el.find(f"{_P}cSld/{_P}bg") if el is not None else None
        if bg is None:
            continue
        pr = bg.find(f"{_P}bgPr")
        if pr is not None:
            fill = next((c for c in pr if c.tag.split("}")[-1] in ("noFill", "solidFill", "gradFill", "blipFill", "pattFill", "grpFill")), None)
            return _bg_fill(fill, theme, part, imgs, n) if fill is not None else (None, False)
        ref = bg.find(f"{_P}bgRef")
        if ref is not None:
            try:
                idx = int(ref.get("idx") or 0)
            except ValueError:
                idx = 0
            sty = theme.bg_styles[idx - 1001] if 1001 <= idx < 1001 + len(theme.bg_styles) else None
            if sty is None:
                return _solid_bg(ref, theme), False
            ph = _color(ref, theme)
            sty = copy.deepcopy(sty)
            for c in list(sty.iter(f"{_A}schemeClr")):
                if c.get("val") == "phClr" and ph:  # 스타일 자리 색 → bgRef 의 색(변형은 그대로)
                    c.tag = f"{_A}srgbClr"
                    c.set("val", ph[1:7])
            if sty.tag.endswith("blipFill"):
                return None, True  # 테마 부품의 그림 - 관계가 테마 쪽이라 꺼내지 않는다
            return _bg_fill(sty, theme, part, imgs, n)
        return None, False
    return None, False


def _plain(t):
    """인라인 표기 → 글(제목 추정 · 목록 표시용)."""
    from common import plain
    return mark_unesc(plain(t))


def _flat(items):
    """항목 목록 - 묶음은 묶음 항목 뒤에 자식들을 이어서(목록 · 개수 세기용)."""
    for it in items:
        yield it
        if it.get("kind") == "group":
            yield from _flat(it.get("children") or [])


def _md_cell(t):
    return t.replace("|", "\\|").replace("\n", " ")


def to_markdown(doc):
    L = [f"# {Path(doc['source']).name} - 슬라이드 {doc['count']}장", "",
         "도형 box 는 [x, y, w, h] (1280×720 기준). 그림은 images/ 아래 - 덱 image 요소의 src 에 그 경로를 쓴다.", ""]
    if doc.get("warnings"):
        L += ["## 가져오며 버렸거나 바꾼 것"] + [f"- {w}" for w in doc["warnings"]] + [""]
    for s in doc["slides"]:
        head = f"## 슬라이드 {s['n']}" + (f" - {s['title']}" if s.get("title") else "") + (" (숨김)" if s.get("hidden") else "")
        L += [head, f"- 레이아웃: {s.get('layout') or '-'}"] + ([f"- 배경: {s['bg']}"] if s.get("bg") else []) + ([f"- 구분(섹션) 시작: {s['section']}"] if s.get("section") else [])
        for it in _flat(s["shapes"]):
            box = (f" box {it['box']}" if it.get("box") else "") + ({"master": " · 마스터 도형", "layout": " · 레이아웃 도형"}.get(it.get("master"), ""))
            k = it["kind"]
            if k == "text":
                role = it.get("role") or it.get("name") or "글"
                ts = it.get("textStyle") or {}
                tsd = " · ".join(v for v in (ts.get("face"), ts.get("color"), "굵게" if ts.get("bold") else "", {"center": "가운데", "right": "오른쪽"}.get(ts.get("align"), "")) if v)
                L.append(f"- **{role}**" + (f" {it['pt']:g}pt" if it.get("pt") else "") + box + (f" · 도형 {it['shape']}(덱 shape 요소)" if it.get("shape") else "")
                         + (f" · {tsd}" if tsd else "") + (f" · 링크 {it['link']}" if it.get("link") else ""))
                for p in it["paragraphs"]:
                    bu = f"[{p['marker']}] " if p.get("marker") else (f"[{p['bullet']}] " if p.get("bullet") else "")  # 글머리 - 덱에서는 글 앞에 그대로 적으면 자동 감지된다
                    L.append("  " * (p["level"] + 1) + "- " + bu + p["text"].replace("\n", "  \n" + "  " * (p["level"] + 2)))
            elif k == "table":
                rows = it["rows"]
                L.append(f"- **표** {len(rows)}×{len(rows[0]) if rows else 0}{box}")
                if rows:
                    L.append("")
                    L.append("  | " + " | ".join(_md_cell(c) for c in rows[0]) + " |")
                    L.append("  |" + "---|" * len(rows[0]))
                    for r in rows[1:]:
                        L.append("  | " + " | ".join(_md_cell(c) for c in r) + " |")
                    L.append("")
                if it.get("merge"):
                    L.append("  - 병합 [행, 열, 행수, 열수]: " + json.dumps(it["merge"]))
                if it.get("borders"):
                    L.append("  - 칸 선 [행, 열, 변, 색, 두께 px, 종류]: " + json.dumps(it["borders"], ensure_ascii=False))
                if it.get("cellFill"):
                    L.append("  - 칸 채움 [행, 열, 색]: " + json.dumps(it["cellFill"]))
                if it.get("align"):
                    L.append("  - 열 정렬: " + json.dumps(it["align"]) + (f" (열 정렬과 다른 칸 {it['alignMixed']}개)" if it.get("alignMixed") else ""))
                if it.get("color") or it.get("headColor"):
                    L.append("  - 글 색: " + " · ".join(f"{k} {it[k]}" for k in ("color", "headColor") if it.get(k)) + " (다른 색 글은 칸 글에 [[#색|글]])")
            elif k == "chart":
                L.append(f"- **차트** {it['type']}" + (f" - {it['title']}" if it.get("title") else "") + box)
                if it.get("categories"):
                    L.append("  - 범주: " + ", ".join(it["categories"]))
                for se in it["series"]:
                    L.append(f"  - 계열 {se['name'] or '(이름 없음)'}: " + ", ".join("" if v is None else str(v) for v in se["values"]))
                if it.get("paragraphs"):
                    L.append("  - 글: " + " / ".join(p["text"] for p in it["paragraphs"]))
            elif k == "image":
                px = f" {it['px'][0]}×{it['px'][1]}px" if it.get("px") else ""
                L.append(f"- **그림** {it.get('file') or '(없음)'}{px}{box}" + (f" - {it['note']}" if it.get("note") else "")
                         + (f" - 잘라냄 {it['crop']}" if it.get("crop") else ""))
            elif k == "smartart":
                L.append(f"- **SmartArt(도식)**{box}: " + (" / ".join(it["texts"]) if it["texts"] else "(글 없음)"))
            elif k in ("media", "ole"):
                L.append(f"- **{'미디어' if k == 'media' else '포함 개체(OLE)'}** {it.get('name')}{box} - 꺼내지 않음")
                if it.get("paragraphs"):
                    L.append("  - 글: " + " / ".join(p["text"] for p in it["paragraphs"]))
            elif k == "shape" and (it.get("shape") or it.get("prst")):
                deck_t = it.get("shape") or ("ellipse" if it.get("prst") == "ellipse" else "rect")
                st = (f" · 채움 {json.dumps(it['fill'], ensure_ascii=False)}" if it.get("fill") else "") + (f" · 선 {json.dumps(it['line'], ensure_ascii=False)}" if it.get("line") else "")
                L.append(f"- **도형** {deck_t}{box}{st} - 덱 " + (f"shape 요소(shape: \"{it['shape']}\")" if it.get("shape") else f"{deck_t} 요소"))
            elif k == "line":
                L.append(f"- **선** {it['pts']} 선 {json.dumps(it.get('line'), ensure_ascii=False)}" + (" · 화살 머리" if any(it.get("heads") or []) else ""))
            elif k == "group":
                L.append(f"- **묶음** 자식 {len(it.get('children') or [])}개{box} (아래 항목들 - 덱 group, 자식 좌표는 묶음 상자 기준으로 바뀐다)")
            else:
                L.append(f"- {it.get('role') or k} {it.get('name')}{box}")
        if s.get("notes"):
            L.append("- **발표자 노트**: " + s["notes"].replace("\n", "  \n  "))
        for c in s.get("comments") or []:
            L.append(f"- **댓글** ({c.get('author') or '?'}{' · 해결됨' if c.get('resolved') else ''}): " + str(c.get("text") or "").replace("\n", "  \n  "))
            for r in c.get("replies") or []:
                L.append(f"  - 답글 ({r.get('author') or '?'}): " + str(r.get("text") or "").replace("\n", "  \n    "))
        L.append("")
    im = doc.get("images") or {}
    if im.get("unconverted"):
        L.append(f"그림 중 PNG 로 바꾸지 못한 것(원본 형식 그대로, 편집기에 보이지 않을 수 있음): {', '.join(im['unconverted'])}")
    return "\n".join(L).rstrip() + "\n"


def _rel(p):
    """cwd(작업 공간) 기준 상대 경로 - 명령·덱 src 에 그대로 쓰기 쉽게."""
    try:
        return p.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def _allowed_roots():
    """읽을 수 있는 폴더 - 작업 공간, 웹 세션이 저장소 루트 접근을 받았으면 그 루트(NEXA_SLIDE_REPO_ROOT). 이 명령은 nexa.py 로 세션이 부르므로
    세션의 읽기 범위(작업 디렉터리 + --add-dir) 밖 PPTX 를 이 명령으로 열지 못하게 같은 범위로 막는다."""
    roots = [WORKSPACE.resolve()]
    if os.environ.get("NEXA_SLIDE_REPO_ROOT"):
        roots.append(Path(os.environ["NEXA_SLIDE_REPO_ROOT"]).resolve())
    return roots


def _inside(p, roots):
    p = Path(p).resolve()
    return any(p == r or r in p.parents for r in roots)


def run(src, out_dir, images=True, as_json=False):
    src = Path(src)
    if not _inside(src, _allowed_roots()):
        sys.exit(f"작업 공간 안의 파일만 열 수 있다: {src} - 요청 첨부(out/attach/<덱>/…)나 작업 공간 폴더에 둔 PPTX 를 준다")
    if not src.is_file():
        sys.exit(f"파일 없음: {src}")
    if not zipfile.is_zipfile(src):
        sys.exit(f"PPTX(zip) 가 아니다: {src} - .ppt(옛 형식)·PDF 는 PowerPoint 에서 PPTX 로 저장해 다시 올린다")
    out_dir = Path(out_dir)
    ws = WORKSPACE.resolve()
    if ws != out_dir.resolve() and ws not in out_dir.resolve().parents:
        sys.exit(f"--out 은 작업 공간({ws}) 안이어야 한다: {out_dir}")
    try:
        doc = extract(src, out_dir, images)
    except Exception as e:  # noqa: BLE001 - 손상된 파일·암호 등
        sys.exit(f"PPTX 를 열지 못했다: {e}")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "slides.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (out_dir / "slides.md").write_text(to_markdown(doc), encoding="utf-8", newline="\n")
    kinds = {}
    for s in doc["slides"]:
        for it in _flat(s["shapes"]):
            kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
    notes = sum(1 for s in doc["slides"] if s.get("notes"))
    if as_json:
        print(json.dumps({"ok": True, "out": _rel(out_dir), "md": _rel(out_dir / "slides.md"), "json": _rel(out_dir / "slides.json"),
                          "slides": doc["count"], "kinds": kinds, "notes": notes, "images": doc["images"]}, ensure_ascii=False))
        return doc
    print(f"추출: {_rel(out_dir / 'slides.md')}  (슬라이드 {doc['count']}장 · "
          + " · ".join(f"{k} {v}" for k, v in sorted(kinds.items())) + f" · 노트 {notes}장 · 그림 파일 {doc['images']['saved']}개)")
    print(f"구조: {_rel(out_dir / 'slides.json')}" + (f" · 그림: {_rel(out_dir / 'images')}/" if doc["images"]["saved"] else ""))
    if doc["images"]["unconverted"]:
        print("알림: PNG 로 바꾸지 못한 그림(원본 형식 그대로): " + ", ".join(doc["images"]["unconverted"]))
    print("다음: slides.md 를 Read 로 읽고 slide_types·layout_samples 로 장을 골라 덱을 쓴다. 그림은 image 요소 src 에 위 경로 그대로.")
    return doc


# ---------- 견본 PPTX 로 자기 점검 ----------
def _make_sample(path):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Emu, Inches, Pt
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)  # 16:9
    s1 = prs.slides.add_slide(prs.slide_layouts[0])
    s1.shapes.title.text = "견본 강의안"
    s1.placeholders[1].text = "부제 - import_pptx 점검"
    s1.notes_slide.notes_text_frame.text = "첫 장 노트"
    s2 = prs.slides.add_slide(prs.slide_layouts[1])
    s2.shapes.title.text = "본문과 표"
    tf = s2.placeholders[1].text_frame
    tf.text = "첫째 항목"
    r = tf.paragraphs[0].add_run()
    r.text = " 굵게"
    r.font.bold = True
    p2 = tf.add_paragraph()
    p2.text, p2.level = "둘째 수준", 1
    tbl = s2.shapes.add_table(2, 3, Inches(1), Inches(4), Inches(6), Inches(1.5)).table
    for i, t in enumerate(("항목", "값", "비고")):
        tbl.cell(0, i).text = t
    for i, t in enumerate(("A", "1", "x|y")):
        tbl.cell(1, i).text = t
    s3 = prs.slides.add_slide(prs.slide_layouts[5])
    s3.shapes.title.text = "차트·그림·그룹"
    cd = CategoryChartData()
    cd.categories = ["1분기", "2분기"]
    cd.add_series("매출", (10.5, 20))
    s3.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.5), Inches(1.5), Inches(5), Inches(3), cd)
    s3.shapes.add_picture(io.BytesIO(_PNG1), Inches(6), Inches(1.5), Inches(2), Inches(2))
    grp = s3.shapes.add_group_shape()
    tb = grp.shapes.add_textbox(Inches(6), Inches(4), Inches(3), Inches(0.5))
    tb.text_frame.text = "그룹 안 글"
    tb.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
    prs.save(str(path))


def _make_table_sample(path):
    """병합(2×2 · 1×3 · 3×1) · 칸 선(실선 · 긴 점선 · 점선 · 없음) · 칸 채움(반투명) · 칸 글 여러 문단이 든 5×5 표(python-pptx 로 PowerPoint 꼴 XML)"""
    from lxml import etree
    from pptx import Presentation
    from pptx.util import Emu, Inches
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = s.shapes.add_table(5, 5, Inches(1), Inches(1), Inches(10), Inches(4)).table
    for i in range(5):
        for j in range(5):
            t.cell(i, j).text = f"{i}{j}"
    t.cell(0, 0).merge(t.cell(1, 1))  # 2×2
    t.cell(0, 2).merge(t.cell(0, 4))  # 1×3
    t.cell(2, 0).merge(t.cell(4, 0))  # 3×1
    tf = t.cell(1, 2).text_frame
    tf.text = "첫 줄"
    p = tf.add_paragraph()
    p.add_run().text = "둘째"
    p.runs[0].font.bold = True
    p.add_run().text = " 줄"

    def ln(i, j, sides, rgb=None, w=9525, dash=None, alpha=None):
        pr = t.cell(i, j)._tc.get_or_add_tcPr()
        for sd in sides:
            e = etree.SubElement(pr, f"{_A}ln{sd}")
            if rgb is None:
                e.set("w", "12700")
                etree.SubElement(e, f"{_A}noFill")
                continue
            e.set("w", str(w))
            etree.SubElement(etree.SubElement(e, f"{_A}solidFill"), f"{_A}srgbClr").set("val", rgb)
            if dash:
                etree.SubElement(e, f"{_A}prstDash").set("val", dash)
        if alpha is not None:
            c = etree.SubElement(etree.SubElement(pr, f"{_A}solidFill"), f"{_A}srgbClr")
            c.set("val", "00FF00")
            etree.SubElement(c, f"{_A}alpha").set("val", str(alpha))
    ln(2, 2, "LRTB", "FF0000", 19050)  # 실선 2px - 네 변(위 칸 B · 왼쪽 칸 R 로 한 번씩)
    ln(2, 3, "B", "0000FF", 9525, "dash")  # 긴 점선 1px
    ln(3, 3, "R", "00AA00", 28575, "sysDot")  # 점선 3px
    ln(4, 4, "L", None, alpha=50000)  # 선 없음 + 칸 채움 50%
    prs.save(str(path))


TSTYLE_ID = "{0E3FDE45-AF77-4B5C-9715-49D594BDF05E}"  # 견본 표 스타일 id(선택 - 내장 스타일과 겹치지 않는 값)


def _make_style_sample(path):
    """표 스타일(tableStyles.xml 에 정의 · firstRow · bandRow) + 칸 정렬 · run 색 · 칸 채움이 든 3×2 표(PG-197)"""
    from lxml import etree
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.util import Emu, Inches
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    part = prs.part.part_related_by(RT.TABLE_STYLES)
    part._blob = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:tblStyleLst xmlns:a="{_A[1:-1]}" def="{TSTYLE_ID}">'
                  f'<a:tblStyle styleId="{TSTYLE_ID}" styleName="견본">'
                  '<a:wholeTbl><a:tcTxStyle><a:srgbClr val="222222"/></a:tcTxStyle><a:tcStyle><a:fill><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:fill></a:tcStyle></a:wholeTbl>'
                  '<a:band1H><a:tcStyle><a:fill><a:solidFill><a:srgbClr val="EEEEEE"/></a:solidFill></a:fill></a:tcStyle></a:band1H>'
                  '<a:firstRow><a:tcTxStyle b="on"><a:fontRef idx="minor"/><a:schemeClr val="bg1"/></a:tcTxStyle>'
                  '<a:tcStyle><a:fill><a:solidFill><a:schemeClr val="accent1"><a:lumMod val="75000"/></a:schemeClr></a:solidFill></a:fill></a:tcStyle></a:firstRow>'
                  '</a:tblStyle></a:tblStyleLst>').encode("utf-8")
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = s.shapes.add_table(3, 2, Inches(1), Inches(1), Inches(6), Inches(2)).table
    for i, row in enumerate((("머리1", "머리2"), ("a", "b"), ("c", "d"))):
        for j, v in enumerate(row):
            t.cell(i, j).text = v
    tblPr = t._tbl.tblPr
    tblPr.set("firstRow", "1")
    tblPr.set("bandRow", "1")
    sid = tblPr.find(f"{_A}tableStyleId")
    if sid is None:
        sid = etree.SubElement(tblPr, f"{_A}tableStyleId")
    sid.text = TSTYLE_ID
    for i in (1, 2):
        t.cell(i, 1).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER  # 열 1 = 가운데 둘 · 머리 왼쪽 하나(alignMixed 1)
    t.cell(2, 0).text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor(0x00, 0xAA, 0x00)  # run 색이 스타일 글 색보다 앞선다
    t.cell(2, 1).fill.solid()
    t.cell(2, 1).fill.fore_color.rgb = RGBColor(0x12, 0x34, 0x56)  # 칸 채움이 스타일 채움보다 앞선다
    prs.save(str(path))
    return _Theme(prs)


TS1A1_ID = "{3C2FFA5D-87B4-456A-9821-1D502468CF0F}"  # Themed Style 1 - Accent 1(내장 id)
# PowerPoint 2013+ 기본 테마의 채움 스타일(fillStyleLst) - native2.pptx(실측 파일)와 같은 글. idx 2 = 위→아래 그라데이션(phClr = fillRef 색)
_FILL_STYLES_2013 = ('<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:gradFill rotWithShape="1"><a:gsLst>'
                     '<a:gs pos="0"><a:schemeClr val="phClr"><a:lumMod val="110000"/><a:satMod val="105000"/><a:tint val="67000"/></a:schemeClr></a:gs>'
                     '<a:gs pos="50000"><a:schemeClr val="phClr"><a:lumMod val="105000"/><a:satMod val="103000"/><a:tint val="73000"/></a:schemeClr></a:gs>'
                     '<a:gs pos="100000"><a:schemeClr val="phClr"><a:lumMod val="105000"/><a:satMod val="109000"/><a:tint val="81000"/></a:schemeClr></a:gs>'
                     '</a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill><a:gradFill rotWithShape="1"><a:gsLst>'
                     '<a:gs pos="0"><a:schemeClr val="phClr"><a:satMod val="103000"/><a:lumMod val="102000"/><a:tint val="94000"/></a:schemeClr></a:gs>'
                     '<a:gs pos="50000"><a:schemeClr val="phClr"><a:satMod val="110000"/><a:lumMod val="100000"/><a:shade val="100000"/></a:schemeClr></a:gs>'
                     '<a:gs pos="100000"><a:schemeClr val="phClr"><a:lumMod val="99000"/><a:satMod val="120000"/><a:shade val="78000"/></a:schemeClr></a:gs>'
                     '</a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill></a:fillStyleLst>')


def _make_tblbg_sample(path):
    """표 배경(tblBg) 견본 - native2.pptx 의 Themed Style 1 - Accent 1 꼴(테마 accent1 #156082 · fillStyleLst 2013 · 4×3 표 · 행 높이 같음)"""
    import re as _re
    from lxml import etree
    from pptx import Presentation
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.util import Emu
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    th = prs.slide_masters[0].part.part_related_by(RT.THEME)
    tx = th.blob.decode("utf-8")
    tx = _re.sub(r"<a:fillStyleLst>.*?</a:fillStyleLst>", _FILL_STYLES_2013, tx, flags=_re.S)
    tx = _re.sub(r"<a:accent1>.*?</a:accent1>", '<a:accent1><a:srgbClr val="156082"/></a:accent1>', tx, flags=_re.S)
    th._blob = tx.encode("utf-8")
    part = prs.part.part_related_by(RT.TABLE_STYLES)
    part._blob = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:tblStyleLst xmlns:a="{_A[1:-1]}" def="{TS1A1_ID}">'
                  f'<a:tblStyle styleId="{TS1A1_ID}" styleName="Themed Style 1 - Accent 1">'
                  '<a:tblBg><a:fillRef idx="2"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef idx="1"><a:schemeClr val="accent1"/></a:effectRef></a:tblBg>'
                  '<a:wholeTbl><a:tcTxStyle><a:fontRef idx="minor"/><a:schemeClr val="dk1"/></a:tcTxStyle><a:tcStyle><a:fill><a:noFill/></a:fill></a:tcStyle></a:wholeTbl>'
                  '<a:band1H><a:tcStyle><a:tcBdr/><a:fill><a:solidFill><a:schemeClr val="accent1"><a:alpha val="40000"/></a:schemeClr></a:solidFill></a:fill></a:tcStyle></a:band1H>'
                  '<a:band2H><a:tcStyle><a:tcBdr/></a:tcStyle></a:band2H>'
                  '<a:firstRow><a:tcTxStyle b="on"><a:fontRef idx="minor"/><a:schemeClr val="lt1"/></a:tcTxStyle>'
                  '<a:tcStyle><a:fill><a:solidFill><a:schemeClr val="accent1"/></a:solidFill></a:fill></a:tcStyle></a:firstRow>'
                  '</a:tblStyle></a:tblStyleLst>').encode("utf-8")
    s = prs.slides.add_slide(prs.slide_layouts[6])
    t = s.shapes.add_table(4, 3, Emu(254000), Emu(4572000), Emu(5588000), Emu(1905000)).table
    for i in range(4):
        for j in range(3):
            t.cell(i, j).text = f"r{i + 1} c{j + 1}"
    tblPr = t._tbl.tblPr
    tblPr.set("firstRow", "1")
    tblPr.set("bandRow", "1")
    sid = tblPr.find(f"{_A}tableStyleId")
    if sid is None:
        sid = etree.SubElement(tblPr, f"{_A}tableStyleId")
    sid.text = TS1A1_ID
    prs.save(str(path))


def _align_sample_deck():
    """열 정렬 · 표 글 색 · 칸 글 인라인 색 · 굵게 · 칸 채움(반투명) - 우리 export 로 만든 표를 다시 가져와 같은 값인지(PG-197 왕복)"""
    return {"id": "imp-align", "title": "표 정렬·색", "slides": [{"id": "s01", "elements": [
        {"id": "t1", "type": "table", "x": 100, "y": 100, "w": 600, "h": 160, "header": False,
         "rows": [["가", "나", "다"], ["**굵게**", "[[#FF0000|빨강]] 글", "3"]], "align": ["center", "", "right"], "color": "#112233",
         "cellFill": [[0, 0, "#DDEEFF"], [1, 2, "#FF000040"]]}]}]}


def _shape_sample_deck():
    """글자 없는 도형 · 선 · 그 도형에 단 댓글 - 우리 export 로 PPTX 를 만든다"""
    return {"id": "imp-shape", "title": "빈 도형", "slides": [{"id": "s01", "elements": [
        {"id": "r1", "type": "rect", "x": 100, "y": 100, "w": 200, "h": 120, "fill": "#336699", "stroke": "#FF0000", "strokeWidth": 2, "strokeDash": "dash"},
        {"id": "o1", "type": "ellipse", "x": 400, "y": 100, "w": 160, "h": 160, "fill": "#FFCC0080"},
        {"id": "l1", "type": "arrow", "x1": 100, "y1": 400, "x2": 500, "y2": 300, "color": "#000000", "width": 2, "head": "end"}],
        "comments": [{"id": "c1", "author": "점검", "at": "2026-12-19T00:00:00.000Z", "text": "빈 상자에 단 댓글", "anchor": {"el": "r1"}}]}]}


def _text_sample_deck():
    """글 서식 왕복(1단계) - run 서식(기울임 · 밑줄 · 취소선 · 위/아래 첨자 · 글자색 · 형광 · 색+형광 · 굵게 · 링크 URL/슬라이드) · 요소 서식(크기 · 색 · 정렬 ·
    세로 맞춤 · 줄 간격 · 여백 · 글꼴 · 굵게) · 글 속 별(표기로 읽히지 않게 막힘) · 도형 링크"""
    return {"id": "imp-text", "title": "글 서식", "slides": [
        {"id": "s01", "elements": [
            {"id": "t1", "type": "text", "x": 60, "y": 40, "w": 900, "h": 120, "size": 20, "color": "#112233", "align": "center", "valign": "middle",
             "lineHeight": 1.6, "pad": [10, 20, 10, 20], "face": "Georgia",
             "text": "보통 *기울임* __밑줄__ ~~취소~~ x^{2} H_{2}O [[#FF0000|빨강]] [[bg:#FFFF00|형광]] [[#00AA00,bg:#FFFF00|둘 다]] **굵게**"},
            {"id": "t2", "type": "text", "x": 60, "y": 200, "w": 900, "h": 60, "size": 18, "color": "#000000", "link": "https://example.com/el",
             "text": "[[link:https://example.com/a?b=1|누리집]] 과 [[link:#2|둘째 장]]"},
            {"id": "t3", "type": "text", "x": 60, "y": 300, "w": 900, "h": 120, "size": 32, "color": "#334455", "bold": True, "align": "right", "valign": "bottom",
             "text": "굵은 첫 줄\n\n셋째 줄"},
            {"id": "t4", "type": "text", "x": 60, "y": 460, "w": 900, "h": 60, "size": 16, "color": "#000000", "text": "별 * 하나와 2*3=6"}]},
        {"id": "s02", "elements": [{"id": "t5", "type": "text", "x": 60, "y": 40, "w": 600, "h": 60, "size": 24, "color": "#000000", "text": "둘째 장"}]}]}


def _make_text_sample(path):
    """PowerPoint 꼴 글(상속 · 테마 글꼴 · 자동 맞춤 · 줄바꿈 · 형광 · 슬라이드 이동 도형 링크) + 동영상 · 자유형 도형(경고) - python-pptx 로"""
    from lxml import etree
    from pptx import Presentation
    from pptx.util import Emu, Inches, Pt
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "상속 제목"
    s.placeholders[1].text_frame.text = "본문 수준 1"
    tb = s.shapes.add_textbox(Inches(1), Inches(5), Inches(6), Inches(1))
    tb.text_frame.text = "Theme major\vsecond"  # \v = a:br
    r = tb.text_frame.paragraphs[0].runs[0]
    etree.SubElement(r._r.get_or_add_rPr(), f"{_A}latin").set("typeface", "+mj-lt")
    hl = etree.SubElement(r._r.get_or_add_rPr(), f"{_A}highlight")
    etree.SubElement(hl, f"{_A}srgbClr").set("val", "FFFF00")
    t2 = s.shapes.add_textbox(Inches(8), Inches(5), Inches(4), Inches(1))
    t2.text_frame.text = "자동 맞춤"
    t2.text_frame.paragraphs[0].runs[0].font.size = Pt(40)
    bp = t2.text_frame._txBody.find(f"{_A}bodyPr")
    etree.SubElement(bp, f"{_A}normAutofit").set("fontScale", "50000")
    s2 = prs.slides.add_slide(prs.slide_layouts[6])
    t3 = s2.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1))
    t3.text_frame.text = "처음으로"
    t3.click_action.target_slide = prs.slides[0]
    s2.shapes.add_movie(io.BytesIO(b"\x00\x00\x00\x18ftypmp42"), Inches(6), Inches(1), Inches(3), Inches(2), poster_frame_image=io.BytesIO(_PNG1), mime_type="video/mp4")
    fb = s2.shapes.build_freeform(Inches(1), Inches(4))
    fb.add_line_segments([(Inches(2), Inches(5)), (Inches(3), Inches(4))], close=True)
    fb.convert_to_shape()
    prs.save(str(path))
    return _Theme(prs)


def _shape2_sample_deck(pic):
    """2단계 왕복 - 글이 든 도형(사각형 · 타원 · 프리셋)의 채움 · 선 · 회전 · 뒤집기 · 그림자 · 효과, 그림(자르기 · 투명도 · 테두리 · 대체 텍스트 · 둥근 자르기 ·
    회전 · 그림자 · 톤), 묶음, 차트(100% 누적 가로 · 콤보 보조 축 · 값 표시 · 범례 · 계열 색), 배경 단색, 구분(섹션). pic = 작업 공간 기준 그림 경로"""
    return {"id": "imp-shape2", "title": "도형 서식", "slides": [
        {"id": "s01", "bg": "#FFEEDD", "section": "첫 구분", "elements": [
            {"id": "a1", "type": "rect", "x": 60, "y": 40, "w": 300, "h": 120, "fill": "#336699", "stroke": "#FF0000", "strokeWidth": 2, "strokeDash": "dot",
             "radius": 20, "text": "사각 글", "size": 20, "color": "#FFFFFF", "rot": 15, "shadow": True},
            {"id": "a2", "type": "ellipse", "x": 400, "y": 40, "w": 200, "h": 120, "fill": "#FFCC00", "text": "타원", "size": 18, "color": "#000000",
             "effect": "glow", "effectLevel": 3, "effectColor": "#00FF00"},
            {"id": "a3", "type": "shape", "shape": "star5", "x": 650, "y": 40, "w": 160, "h": 160, "fill": "#00AA0080", "stroke": "#000000", "strokeWidth": 1,
             "text": "별", "size": 16, "color": "#000000", "flipH": True, "effect": "softEdge", "effectLevel": 1},
            {"id": "a4", "type": "text", "x": 860, "y": 40, "w": 300, "h": 60, "text": "돌린 글", "size": 20, "color": "#000000", "rot": 30,
             "shadow": {"blur": 4, "dx": 1, "dy": 1, "color": "#112233", "alpha": 0.5}},
            {"id": "a5", "type": "image", "x": 60, "y": 250, "w": 200, "h": 150, "src": pic, "crop": [0.1, 0, 0.2, 0], "opacity": 0.5,
             "border": {"c": "#FF0000", "w": 2, "dash": "dash"}, "alt": "대체 글", "rot": 10, "flipV": True, "effect": "round", "effectLevel": 3, "tone": "gray",
             "shadow": {"blur": 4, "dx": 2, "dy": 2, "color": "#000000", "alpha": 0.5}},
            {"id": "a6", "type": "group", "x": 400, "y": 250, "w": 300, "h": 150, "rot": 20, "children": [
                {"id": "g1", "type": "rect", "x": 0, "y": 0, "w": 140, "h": 150, "fill": "#AA0000"},
                {"id": "g2", "type": "ellipse", "x": 160, "y": 0, "w": 140, "h": 150, "fill": "#0000AA", "text": "안", "size": 16, "color": "#FFFFFF"}]},
            {"id": "a7", "type": "image", "x": 760, "y": 250, "w": 150, "h": 150, "src": pic, "effect": "circle"}]},
        {"id": "s02", "section": "둘째 구분", "elements": [
            {"id": "c1", "type": "chart", "chart": "stackedBar100", "x": 60, "y": 60, "w": 500, "h": 300, "categories": ["가", "나"],
             "series": [{"name": "A", "values": [1, 2]}, {"name": "B", "values": [3, 4]}], "colors": ["#112233", "#445566"], "legend": "bottom", "labels": True},
            {"id": "c2", "type": "chart", "chart": "combo", "x": 600, "y": 60, "w": 500, "h": 300, "categories": ["1월", "2월", "3월"],
             "series": [{"name": "매출", "values": [10, 20, 30]}, {"name": "비율", "values": [0.1, 0.5, 0.9]}], "colors": ["#336699", "#CC3300"],
             "lineSeries": [1], "secondaryAxis": True, "legend": "right"}]}]}


def _make_ppt2_sample(path):
    """PowerPoint 꼴 4:3 슬라이드 - 스타일 참조(fillRef · fontRef)를 쓰는 글 든 기본 도형 · 차트가 든 묶음(풀림) · 그라데이션 배경(경고) - python-pptx 로"""
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches, Pt
    prs = Presentation()  # 기본 4:3(10 × 7.5 인치)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    sp = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1), Inches(1), Inches(3), Inches(1))
    sp.text_frame.text = "스타일 도형"
    grp = s.shapes.add_group_shape()
    cd = CategoryChartData()
    cd.categories = ["a", "b"]
    cd.add_series("s", (1, 2))
    grp.shapes.add_chart(XL_CHART_TYPE.PIE, Inches(5), Inches(1), Inches(3), Inches(3), cd)
    grp.shapes.add_textbox(Inches(5), Inches(4.5), Inches(3), Inches(0.5)).text_frame.text = "묶음 글"
    s.background.fill.gradient()  # 선형 그라데이션(테마 색 · tint) - 옮긴다
    s2 = prs.slides.add_slide(prs.slide_layouts[6])
    s2.background.fill.patterned()  # 무늬 - 버림(경고)
    tb = s2.shapes.add_textbox(Inches(1), Inches(1), Inches(6), Inches(2)).text_frame
    tb.text = "앞 간격 6pt"
    tb.add_paragraph().text = "앞 간격 12pt"
    tb.add_paragraph().text = "앞 간격 6pt 다시"
    for p, v in zip(tb.paragraphs, (6, 12, 6)):
        p.space_before = Pt(v)  # 문단마다 다른 앞 간격 → 가장 흔한 값(8px) + 경고
    pic = s2.shapes.add_picture(io.BytesIO(_PNG1), Inches(7), Inches(1), Inches(1), Inches(1))
    pic._element.find(f"{_P}nvPicPr/{_P}cNvPr").set("descr", "C:\\사진\\photo 1.JPG")  # 파일 이름 - 대체 텍스트로 옮기지 않음
    pic2 = s2.shapes.add_picture(io.BytesIO(_PNG1), Inches(8.5), Inches(1), Inches(1), Inches(1))
    pic2._element.find(f"{_P}nvPicPr/{_P}cNvPr").set("descr", "회사 로고 그림")
    prs.save(str(path))
    return _Theme(prs)


def _make_ppt_numbering(path):
    """PowerPoint 가 쓰는 꼴의 번호 목록(XML 직접) - 모든 문단 같은 startAt="5" · startAt 없음 · 하위 alphaLcParenR(startAt 없음, 상위가 바뀌면 다시 시작) ·
    덱에 없는 형식(romanUcPeriod) · 가운데 buNone"""
    from lxml import etree
    from pptx import Presentation
    from pptx.util import Emu, Inches
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    s = prs.slides.add_slide(prs.slide_layouts[6])

    def box(x, y, paras):  # paras = [(lvl, 글, 글머리 XML)]
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(4), Inches(3)).text_frame
        txb = tb._txBody
        for p in txb.findall(f"{_A}p"):
            txb.remove(p)
        for lvl, t, bu in paras:
            marl = 342900 + 457200 * lvl
            txb.append(etree.fromstring(f'<a:p xmlns:a="{_A[1:-1]}"><a:pPr marL="{marl}" lvl="{lvl}" indent="-342900">{bu}</a:pPr>'
                                        f'<a:r><a:rPr lang="ko-KR" sz="1800"/><a:t>{t}</a:t></a:r></a:p>'))
    n5, ap, rm = '<a:buFont typeface="+mj-lt"/><a:buAutoNum type="arabicPeriod" startAt="5"/>', '<a:buAutoNum type="alphaLcParenR"/>', '<a:buAutoNum type="romanUcPeriod"/>'
    box(0.5, 0.5, [(0, "첫째", n5), (0, "둘째", n5), (1, "빨강", ap), (1, "초록", ap), (0, "셋째", n5), (1, "파랑", ap), (1, "노랑", ap), (0, "넷째", n5)])
    box(5, 0.5, [(0, "가", '<a:buAutoNum type="arabicParenR"/>'), (0, "나", '<a:buAutoNum type="arabicParenR"/>'), (0, "다", '<a:buAutoNum type="arabicParenR"/>')])
    box(0.5, 4, [(0, "로마 하나", rm), (0, "로마 둘", rm), (0, "로마 셋", rm)])
    box(5, 4, [(0, "앞", '<a:buAutoNum type="arabicPeriod"/>'), (0, "번호 없음", "<a:buNone/>"), (0, "뒤", '<a:buAutoNum type="arabicPeriod"/>')])
    # 둘째 장 - PowerPoint 로 글머리를 끈 문단(native2.pptx 꼴): Bullet.Visible=0 = pPr 가 통째로 없음 · Type=none = indent 만 남음 · 목록 문단은 marL 없이 indent 만
    s = prs.slides.add_slide(prs.slide_layouts[6])

    def raw(x, y, ps):  # ps = [pPr XML(없으면 "") · 글]
        txb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(4), Inches(2)).text_frame._txBody
        for q in txb.findall(f"{_A}p"):
            txb.remove(q)
        for ppr, t in ps:
            txb.append(etree.fromstring(f'<a:p xmlns:a="{_A[1:-1]}">{ppr}<a:r><a:rPr lang="ko-KR" sz="2000"/><a:t>{t}</a:t></a:r></a:p>'))
    num = '<a:pPr indent="-457200"><a:buFont typeface="+mj-lt"/><a:buAutoNum type="arabicPeriod"/></a:pPr>'
    dot = '<a:pPr marL="342900" indent="-342900"><a:buFont typeface="Arial"/><a:buChar char="\u2022"/></a:pPr>'
    for (x, y), lp, off in (((0.5, 0.5), num, ""), ((5, 0.5), num, '<a:pPr indent="-457200"/>'), ((0.5, 4), dot, ""), ((5, 4), dot, '<a:pPr marL="342900" indent="-342900"><a:buNone/></a:pPr>')):
        raw(x, y, [(lp, "가"), (lp, "나"), (off, "설명 문단"), (lp, "다"), (lp, "라")])
    prs.save(str(path))


def _para_sample_deck(pic):
    """4단계 왕복 - 글머리 5단계 · 번호(start · subMarker) · 기호 marker · 문단 서식 · 배경(투명 단색 · 그라데이션 · 그림) · 글자 단위 크기 · 표 칸 별"""
    deep = ["하나", {"text": "둘", "sub": ["둘-가", {"text": "둘-나", "sub": [{"text": "셋", "sub": [{"text": "넷", "sub": ["다섯"]}]}]}]}, "셋째"]
    return {"id": "imp-para", "title": "문단", "slides": [
        {"id": "s01", "bg": {"color": "#112233", "alpha": 0.5}, "elements": [
            {"id": "b1", "type": "bullets", "x": 60, "y": 40, "w": 500, "h": 300, "size": 20, "subSize": 17, "items": deep},
            {"id": "b2", "type": "bullets", "x": 600, "y": 40, "w": 500, "h": 300, "size": 20, "subSize": 17, "marker": "1.", "start": 3, "subMarker": "a)",
             "spaceBefore": 6, "indentLeft": 12, "items": ["가", {"text": "나", "sub": ["x", "y"]}, "다"]},
            {"id": "b3", "type": "bullets", "x": 60, "y": 380, "w": 500, "h": 120, "size": 20, "marker": "■", "items": ["p", "q", {"text": "글머리 없음", "bullet": False}, "r"]},
            {"id": "b4", "type": "bullets", "x": 600, "y": 380, "w": 500, "h": 120, "size": 20, "subSize": 17, "marker": "가.", "items": ["첫", "둘", {"text": "셋", "sub": ["1. 하위 번호", "2. 둘"]}]}]},
        {"id": "s02", "bg": {"gradient": {"angle": 45, "stops": [[0, "#FF0000"], [1, "#0000FF", 0.5]]}}, "elements": [
            {"id": "p1", "type": "text", "x": 60, "y": 40, "w": 600, "h": 200, "size": 20, "color": "#000000", "text": "가\n나", "align": "justify",
             "spaceBefore": 6, "spaceAfter": 12, "indentLeft": 24, "indentFirst": -24},
            {"id": "p2", "type": "rect", "x": 700, "y": 40, "w": 400, "h": 200, "size": 20, "color": "#000000", "fill": "#EEEEEE", "text": "사각 글", "spaceBefore": 8, "indentLeft": 16},
            {"id": "p3", "type": "text", "x": 60, "y": 300, "w": 900, "h": 100, "size": 20, "color": "#000000",
             "text": "보통 [[sz:32|큰]] [[#FF0000,sz:12|작은 빨강]] [[bg:#FFFF00,sz:24|형광 큰]] [[#00AA00,bg:#FFFF00,sz:28|모두]] [[sz:30|**굵게 큼**]]"},
            {"id": "p4", "type": "table", "x": 60, "y": 450, "w": 600, "h": 100, "header": False, "rows": [[mark_esc("x *y* z"), mark_esc("a ==b== [[c]]")], ["1", "2"]]}]},
        {"id": "s03", "bg": {"image": pic}, "elements": []}]}


def _make_master_sample(path):
    """3단계 - 마스터에 띠(사각형) · 레이아웃에 로고(그림)를 넣고, 레이아웃 showMasterSp=0 · 슬라이드 showMasterSp=0 인 장을 둔다(python-pptx 로 XML 을 옮겨 만든다)"""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.util import Emu, Inches
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    lay, lay2 = prs.slide_layouts[6], prs.slide_layouts[5]
    mas = lay.slide_master
    tmp = prs.slides.add_slide(lay)
    band = tmp.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Emu(12192000), Inches(0.5))
    band.fill.solid()
    band.fill.fore_color.rgb = RGBColor(0x00, 0x33, 0x66)
    pic = tmp.shapes.add_picture(io.BytesIO(_PNG1), Inches(12), Inches(6.5), Inches(1), Inches(0.5))
    mas.shapes._spTree.append(band._element)
    blip = pic._element.find(f".//{_A}blip")
    img_part = tmp.part.related_part(blip.get(f"{_R}embed"))
    blip.set(f"{_R}embed", lay.part.relate_to(img_part, RT.IMAGE))
    lay.shapes._spTree.append(pic._element)
    lay2._element.set("showMasterSp", "0")
    tmp.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1)).text_frame.text = "본 슬라이드 글"  # 1장 = 마스터 띠 + 레이아웃 로고 + 글
    prs.slides.add_slide(lay2)  # 2장 = 레이아웃이 마스터 도형을 숨김(제목 자리만)
    s3 = prs.slides.add_slide(lay)
    s3._element.set("showMasterSp", "0")  # 3장 = 배경 그래픽 숨기기
    prs.save(str(path))


def _same_text(a, b):
    """두 덱 글이 같은가 - 보이지 않는 막음 글자(U+200A · U+200B)는 빼고 본다."""
    return mark_unesc(a or "") == mark_unesc(b or "")


def selftest(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sample = out_dir / "sample.pptx"
    _make_sample(sample)
    doc = run(sample, out_dir, as_json=False)
    s1, s2, s3 = doc["slides"]
    kinds3 = [i["kind"] for i in s3["shapes"]]
    checks = [
        ("제목", s1["title"] == "견본 강의안"),
        ("노트", s1["notes"] == "첫 장 노트"),
        ("굵게·수준", any(p["text"] == "첫째 항목 **굵게**" for i in s2["shapes"] for p in i.get("paragraphs", []))
         and any(p["level"] == 1 and p.get("ltext", p["text"]) == "둘째 수준" for i in s2["shapes"] for p in i.get("paragraphs", []))),
        ("표", any(i["kind"] == "table" and i["rows"] == [["항목", "값", "비고"], ["A", "1", "x|y"]] for i in s2["shapes"])),
        ("차트", any(i["kind"] == "chart" and i["categories"] == ["1분기", "2분기"] and i["series"][0]["values"] == [10.5, 20.0] for i in s3["shapes"])),
        ("그림", any(i["kind"] == "image" and (out_dir / i["file"]).is_file() for i in s3["shapes"])),
        ("그룹 글", any(i["kind"] == "text" and i["paragraphs"][0]["text"] == "그룹 안 글" and i["box"] == [576, 384, 288, 48] and i.get("pt") == 14
                     for i in s3["shapes"])),
        ("종류", "chart" in kinds3 and "image" in kinds3 and "text" in kinds3),
    ]
    # 표 - 병합 · 칸 선 · 칸 채움 · 여러 문단
    ts = out_dir / "table.pptx"
    _make_table_sample(ts)
    td = extract(ts, out_dir / "table", images=False)
    tb = next((i for i in td["slides"][0]["shapes"] if i["kind"] == "table"), {})
    bds = tb.get("borders") or []
    checks += [
        ("표 병합 2×2·1×3·3×1", tb.get("merge") == [[0, 0, 2, 2], [0, 2, 1, 3], [2, 0, 3, 1]]),
        ("표 덮인 칸 글 비움", (tb.get("rows") or [[]])[0][1:2] == [""] and tb["rows"][4][0] == ""),
        ("표 칸 글 여러 문단", tb["rows"][1][2] == "첫 줄\n**둘째** 줄"),
        ("표 칸 선 실선(위·왼쪽 칸 소유)", [1, 2, "B", "#FF0000", 2] in bds and [2, 1, "R", "#FF0000", 2] in bds and [2, 2, "BR", "#FF0000", 2] in bds),
        ("표 칸 선 긴 점선", [2, 3, "B", "#0000FF", 1, "dash"] in bds),
        ("표 칸 선 점선", [3, 3, "R", "#00AA00", 3, "dot"] in bds),
        ("표 칸 선 없음", not any(b[:2] == [4, 3] and "R" in b[2] for b in bds) and not any(b[:2] == [4, 4] for b in bds)),
        ("표 칸 채움 반투명", tb.get("cellFill") == [[4, 4, "#00FF0080"]]),
        ("표 기본 선 끔 · 머리 행 끔", tb.get("rule") == "#00000000" and tb.get("header") is False),
        ("표 열 폭·행 높이", tb.get("colW") == [192] * 5 and tb.get("rowH") == [76.8] * 5),
    ]
    import export_pptx  # 가져온 표 → 내보내기 → 다시 가져오기(main 의 export) - 병합 · 칸 선 · 칸 채움 · 글이 같은가
    tdeck = to_deck(td, "imp-table", out_dir / "table")
    te = next(e for e in tdeck["slides"][0]["elements"] if e["type"] == "table")
    rt = out_dir / "table-rt.pptx"
    export_pptx.export(json.loads(json.dumps(tdeck)), rt)
    tb2 = next((i for i in extract(rt, out_dir / "table-rt", images=False)["slides"][0]["shapes"] if i["kind"] == "table"), {})
    checks.append(("표 왕복", all(tb2.get(k) == tb.get(k) for k in ("rows", "merge", "borders", "cellFill", "rule", "header"))
                   and te.get("merge") == tb.get("merge") and te.get("colMode") == "manual"))
    # 빈 도형 · 선 · 도형에 단 댓글(요소 앵커)
    ss = out_dir / "shapes.pptx"
    export_pptx.export(_shape_sample_deck(), ss)
    sd = extract(ss, out_dir / "shapes", images=False)
    sdeck = to_deck(sd, "imp-shape", out_dir / "shapes")
    els = sdeck["slides"][0]["elements"]
    rect = next((e for e in els if e["type"] == "rect"), {})
    ell = next((e for e in els if e["type"] == "ellipse"), {})
    arr = next((e for e in els if e["type"] == "arrow"), {})
    cm = (sdeck["slides"][0].get("comments") or [{}])[0]
    checks += [
        ("빈 사각형", rect.get("fill") == "#336699" and rect.get("stroke") == "#FF0000" and rect.get("strokeWidth") == 2 and rect.get("strokeDash") == "dash"
         and [rect.get(k) for k in "xywh"] == [100, 100, 200, 120]),
        ("빈 타원 반투명", ell.get("fill") == "#FFCC0080" and "stroke" not in ell),
        ("화살표", [arr.get(k) for k in ("x1", "y1", "x2", "y2")] == [100, 400, 500, 300] and arr.get("head") == "end" and arr.get("width") == 2),
        ("빈 도형 댓글 = 요소 앵커", (cm.get("anchor") or {}).get("el") == rect.get("id") and rect.get("id") is not None),
    ]
    # 표 열 정렬 · 글 색 · 인라인 색 왕복(우리 export → 가져오기 → 덱) - PG-197
    src_t = _align_sample_deck()["slides"][0]["elements"][0]
    ap = out_dir / "align.pptx"
    export_pptx.export(_align_sample_deck(), ap)
    at = next((e for e in to_deck(extract(ap, out_dir / "align", images=False), "imp-align", out_dir / "align")["slides"][0]["elements"] if e["type"] == "table"), {})
    checks += [
        ("표 열 정렬 왕복", at.get("align") == src_t["align"]),
        ("표 글 색 왕복", at.get("color") == src_t["color"] and "headColor" not in at),
        ("표 칸 글 인라인 색 · 굵게 왕복", at.get("rows") == src_t["rows"]),
        ("표 칸 채움 왕복(정렬·색과 함께)", at.get("cellFill") == src_t["cellFill"]),
    ]
    # 표 스타일(tableStyles.xml) - 머리 행 · 줄무늬 · 전체 채움과 글 색을 칸 값으로 · 칸 채움 · run 색이 스타일보다 앞선다
    sp = out_dir / "tstyle.pptx"
    th = _make_style_sample(sp)
    st_t = next((i for i in extract(sp, out_dir / "tstyle", images=False)["slides"][0]["shapes"] if i["kind"] == "table"), {})
    head_fill = "#" + _hsl_mod(th.scheme("accent1"), [("lumMod", 0.75)])
    checks += [
        ("표 스타일 머리 행 켬 · 글 색", st_t.get("header") is True and st_t.get("headColor") == "#" + th.scheme("bg1") and st_t.get("color") == "#222222"),
        ("표 스타일 채움(머리 · 줄무늬 · 전체 · 칸 채움 우선)", st_t.get("headFill") == head_fill
         and st_t.get("cellFill") == [[1, 0, "#EEEEEE"], [1, 1, "#EEEEEE"], [2, 0, "#FFFFFF"], [2, 1, "#123456"]]),
        ("표 스타일 굵게(머리 행 기본) · run 색 우선", st_t.get("rows") == [["머리1", "머리2"], ["a", "b"], ["[[#00AA00|c]]", "d"]]),
        ("표 열 정렬 다수 · 다른 칸 수", st_t.get("align") == ["", "center"] and st_t.get("alignMixed") == 1),
    ]

    # 머리 행 표 왕복 - export 는 firstRow 표지 없이 머리 칸을 채움 · 굵게 · 글 색으로 쓴다(머리 아래 선 없음 · 본문 행 아래 rule) → 가져오기가 머리 행으로 되읽는가
    def rt(el, name):  # 표 요소 하나 → export → 가져오기 → 덱 표 요소
        p = out_dir / f"{name}.pptx"
        export_pptx.export({"id": name, "title": name, "slides": [{"id": "s01", "elements": [json.loads(json.dumps(el))]}]}, p)
        d = to_deck(extract(p, out_dir / name, images=False), name, out_dir / name)
        return next((e for e in d["slides"][0]["elements"] if e["type"] == "table"), {})
    KEYS = ("header", "headColor", "headFill", "color", "rows", "cellFill", "align", "rule", "borders", "merge")
    hd = {"id": "t1", "type": "table", "x": 100, "y": 100, "w": 600, "h": 160, "headFill": "#336699", "headColor": "#FFFFFF", "color": "#112233",
          "rule": "#CCCCCC", "rows": [["이름", "값"], ["a", "[[#FF0000|1]]"], ["b", "2"]]}
    h1 = rt(hd, "rt-head1")
    h2 = rt(h1, "rt-head2")
    bd = rt({**hd, "borders": [[1, 0, "R", "#00AA00", 2]]}, "rt-headbd")
    s1 = to_deck(extract(sp, out_dir / "tstyle", images=False), "rt-st", out_dir / "tstyle")["slides"][0]["elements"][0]
    s2 = rt(s1, "rt-st2")
    s3 = rt(s2, "rt-st3")
    checks += [
        ("ⓐ 머리 행 표 왕복(header · headColor · headFill · color · rule · 칸 글)", h1.get("header", True) is True and all(h1.get(k) == hd.get(k) for k in ("headColor", "headFill", "color", "rule", "rows"))
         and "cellFill" not in h1 and "borders" not in h1),
        ("ⓑ 머리 행 표 두 번 왕복 안정", all(h2.get(k) == h1.get(k) for k in KEYS)),
        ("ⓒ 보이는 칸 선이 있는 머리 행 표는 header false(그대로)", bd.get("header") is False and any(b[:3] == [1, 0, "R"] for b in bd.get("borders") or [])),
        ("ⓓ 표 스타일 가져온 덱 → export → 가져오기 값 유지 · 다시 돌려도 안정",
         all(s2.get(k) == s1.get(k) for k in ("header", "headColor", "headFill", "color", "rows", "cellFill", "align")) and all(s3.get(k) == s2.get(k) for k in KEYS)),
    ]
    # 1단계 - 글 서식 왕복(우리 export → 가져오기 → 덱): run 표기 · 요소 서식 · 링크 · 글 속 별
    tsrc = _text_sample_deck()
    tp = out_dir / "text.pptx"
    export_pptx.export(json.loads(json.dumps(tsrc)), tp)
    tdoc = extract(tp, out_dir / "text", images=False)
    tdk = to_deck(tdoc, "imp-text", out_dir / "text")

    def at(deck, si, el):  # 원래 요소와 같은 자리의 가져온 요소
        return next((e for e in deck["slides"][si]["elements"] if e.get("x") == el["x"] and e.get("y") == el["y"]), {})
    srcs = tsrc["slides"][0]["elements"]
    got = [at(tdk, 0, e) for e in srcs]
    TK = ("size", "color", "align", "valign", "lineHeight", "pad", "face", "bold", "link")
    checks += [
        ("글 run 서식 왕복(기울임 · 밑줄 · 취소선 · 위/아래 첨자 · 글자색 · 형광 · 색+형광 · 굵게)", _same_text(got[0].get("text"), srcs[0]["text"])),
        ("글 요소 서식 왕복(크기 · 색 · 가운데 · 가운데 맞춤 · 줄 간격 · 여백 · 글꼴)", all(got[0].get(k) == srcs[0].get(k) for k in TK)),
        ("글자 링크 왕복(URL · 슬라이드 번호) · 도형 링크", _same_text(got[1].get("text"), srcs[1]["text"]) and got[1].get("link") == srcs[1]["link"] and "face" not in got[1]),
        ("굵은 글 · 빈 줄 · 오른쪽 · 아래 맞춤 왕복", _same_text(got[2].get("text"), srcs[2]["text"]) and all(got[2].get(k) == srcs[2].get(k) for k in TK)),
        ("글 속 별은 막아서(표기 아님) 왕복", _same_text(got[3].get("text"), srcs[3]["text"]) and " " in got[3].get("text", "")),
    ]
    export_pptx.export(json.loads(json.dumps(tdk)), out_dir / "text2.pptx")
    td2 = to_deck(extract(out_dir / "text2.pptx", out_dir / "text2", images=False), "imp-text2", out_dir / "text2")
    checks.append(("글 서식 두 번 왕복 안정", all(at(td2, 0, e).get("text") == at(tdk, 0, e).get("text") and all(at(td2, 0, e).get(k) == at(tdk, 0, e).get(k) for k in TK) for e in srcs)))
    # 1단계 - PowerPoint 꼴 상속 · 테마 글꼴 · 자동 맞춤 · 줄바꿈 · 형광 · 도형 슬라이드 이동 · 경고(동영상 · 자유형)
    xp = out_dir / "text-ppt.pptx"
    xth = _make_text_sample(xp)
    xd = extract(xp, out_dir / "text-ppt", images=False)
    xs1, xs2 = xd["slides"][0]["shapes"], xd["slides"][1]["shapes"]
    ttl = next((i for i in xs1 if i.get("role") == "title"), {})
    bdy = next((i for i in xs1 if i.get("role") == "body"), {})
    thm = next((i for i in xs1 if i["kind"] == "text" and not i.get("role") and "Theme" in i["paragraphs"][0]["text"]), {})
    fit = next((i for i in xs1 if i["kind"] == "text" and not i.get("role") and "자동" in i["paragraphs"][0]["text"]), {})
    jump = next((i for i in xs2 if i["kind"] == "text"), {})
    checks += [
        ("상속 글자 크기(마스터 titleStyle 44pt · bodyStyle 32pt)", ttl.get("pt") == 44 and bdy.get("pt") == 32),
        ("테마 글꼴(+mj-lt) · a:br 줄바꿈 · 형광", (thm.get("textStyle") or {}).get("face") == xth.fonts.get("mj-lt")
         and _same_text(thm["paragraphs"][0]["text"], "[[bg:#FFFF00|Theme major]]\nsecond") if thm else False),
        ("자동 맞춤 fontScale 50% → 20pt", fit.get("pt") == 20),
        ("도형 클릭 슬라이드 이동 → link #1", jump.get("link") == "#1"),
        ("경고: 동영상 · 자유형 도형", "슬라이드 2: 동영상·소리 1개는 가져오지 못했습니다" in xd["warnings"]
         and "슬라이드 2: 자유형(사용자 지정 모양) 도형 1개는 가져오지 못했습니다" in xd["warnings"]),
    ]
    # 2단계 - 도형 · 그림 · 묶음 · 차트 · 배경 · 구분 왕복(우리 export → 가져오기 → 덱)
    from common import REPO as _repo
    (out_dir / "pic.png").write_bytes(_PNG1)
    pic = (out_dir / "pic.png").resolve().relative_to(_repo.resolve()).as_posix()
    ssrc = _shape2_sample_deck(pic)
    export_pptx.export(json.loads(json.dumps(ssrc)), out_dir / "shape2.pptx")
    sdk = to_deck(extract(out_dir / "shape2.pptx", out_dir / "shape2"), "imp-shape2", out_dir / "shape2", img_dir=out_dir / "shape2-assets")
    se = {e["id"]: e for s_ in ssrc["slides"] for e in s_["elements"]}

    def g2(si, el):  # 같은 자리 · 같은 종류의 가져온 요소
        return next((e for e in sdk["slides"][si]["elements"] if e.get("x") == el["x"] and e.get("y") == el["y"] and e["type"] == el["type"]), {})

    def same(a, b, keys):
        return all(a.get(k) == b.get(k) for k in keys)
    SK = ("fill", "stroke", "strokeWidth", "strokeDash", "rot", "flipH", "flipV", "shadow", "effect", "effectLevel", "effectColor", "radius", "color", "size")
    ga6 = g2(0, se["a6"])
    gk = ga6.get("children") or []
    checks += [
        ("글 든 사각형(채움 · 점선 테두리 · 반경 · 회전 · 그림자 기본)", same(g2(0, se["a1"]), se["a1"], SK) and _same_text(g2(0, se["a1"]).get("text"), se["a1"]["text"])),
        ("글 든 타원(광선 수준 3 · 색)", same(g2(0, se["a2"]), se["a2"], SK) and _same_text(g2(0, se["a2"]).get("text"), "타원")),
        ("글 든 프리셋 별(반투명 채움 · 좌우 뒤집기 · 부드러운 가장자리 1)", same(g2(0, se["a3"]), se["a3"], SK + ("shape",))),
        ("글 상자 회전 · 그림자 값", same(g2(0, se["a4"]), se["a4"], SK)),
        ("그림 자르기 · 투명도 · 테두리 · 대체 텍스트 · 회전 · 상하 뒤집기 · 둥근 자르기 3 · 흑백 · 그림자", same(g2(0, se["a5"]), se["a5"], ("crop", "opacity", "border", "alt", "rot", "flipV", "effect", "effectLevel", "tone", "shadow"))),
        ("그림 원 자르기", g2(0, se["a7"]).get("effect") == "circle"),
        ("묶음 유지(회전 · 자식 상대 좌표 · 글 든 자식)", ga6.get("rot") == 20 and [[c["type"], c["x"], c["y"], c["w"], c["h"], c.get("fill")] for c in gk]
         == [[c["type"], c["x"], c["y"], c["w"], c["h"], c.get("fill")] for c in se["a6"]["children"]] and _same_text(gk[1].get("text") if len(gk) > 1 else "", "안")),
        ("차트 100% 누적 가로 · 값 표시 · 범례 아래 · 계열 색", same(g2(1, se["c1"]), se["c1"], ("chart", "categories", "series", "colors", "legend", "labels"))),
        ("차트 콤보 · 선 계열 · 보조 축", same(g2(1, se["c2"]), se["c2"], ("chart", "series", "colors", "lineSeries", "secondaryAxis", "legend"))),
        ("배경 단색 · 구분(섹션)", sdk["slides"][0].get("bg") == "#FFEEDD" and [s_.get("section") for s_ in sdk["slides"]] == ["첫 구분", "둘째 구분"]),
    ]
    # 2단계 - PowerPoint 꼴: 스타일 참조 글 도형 · 차트 든 묶음 풀기 · 4:3 · 그라데이션 배경 경고
    th2 = _make_ppt2_sample(out_dir / "ppt2.pptx")
    p2 = extract(out_dir / "ppt2.pptx", out_dir / "ppt2", images=False)
    p2d = to_deck(p2, "imp-ppt2", out_dir / "ppt2")
    p2e = p2d["slides"][0]["elements"]
    sty = next((e for e in p2e if "스타일" in str(e.get("text"))), {})
    checks += [
        ("스타일 참조 글 도형 → rect(채움 = fillRef accent1 · 글 색 = fontRef lt1)", sty.get("type") == "rect" and sty.get("fill") == "#" + th2.scheme("accent1")
         and sty.get("color") == "#" + th2.scheme("lt1") and isinstance(sty.get("stroke"), str)),
        ("차트 든 묶음은 풀어서(차트 · 글 따로)", {e["type"] for e in p2e} >= {"chart", "text"} and not any(e["type"] == "group" for e in p2e)
         and next((e for e in p2e if e["type"] == "chart"), {}).get("chart") == "pie"),
        ("경고: 4:3 · 무늬 배경 1장(선형 그라데이션은 옮김)", any(w.startswith("4:3 슬라이드를 16:9") for w in p2["warnings"])
         and any(w.startswith("무늬 · 방사형(경로) 그라데이션 배경 1장") for w in p2["warnings"])
         and len(((p2d["slides"][0].get("bg") or {}).get("gradient") or {}).get("stops") or []) == 2 and "bg" not in p2d["slides"][1]),
        ("문단마다 다른 앞 간격 → 가장 흔한 값 + 경고", next((e for e in p2d["slides"][1]["elements"] if e["type"] == "text"), {}).get("spaceBefore") == 8
         and any(w.startswith("문단마다 서식") for w in p2["warnings"])),
        ("그림 대체 텍스트 - 파일 이름은 버리고 사람이 쓴 글은 옮김", [e.get("alt") for e in p2["slides"][1]["shapes"] if e["kind"] == "image"] == [None, "회사 로고 그림"]),
        ("파일 이름 꼴 판정", all(_file_name_alt(s_) for s_ in ("image1.png", "C:\\a b\\photo 1.JPG", "/x/y/그림.tiff", "chart.emf"))
         and not any(_file_name_alt(s_) for s_ in ("회사 로고", "a cat on the mat.png", "줄\n바꿈.png", "png"))),
    ]
    # 4단계 - 문단 서식 · 글머리 5단계 · 배경 · 글자 단위 크기 · 표 칸 별 왕복(우리 export → 가져오기 → 덱 · 두 번 안정)
    psrc = _para_sample_deck(pic)

    def rt_deck(deck, name):
        export_pptx.export(json.loads(json.dumps(deck)), out_dir / f"{name}.pptx")
        d = extract(out_dir / f"{name}.pptx", out_dir / name)
        return to_deck(d, name, out_dir / name, img_dir=out_dir / f"{name}-assets"), d
    pk1, pd1 = rt_deck(psrc, "para1")
    pk2, _pd2 = rt_deck(pk1, "para2")

    def pe(deck, si, el):
        return next((e for e in deck["slides"][si]["elements"] if e.get("x") == el["x"] and e.get("y") == el["y"] and e["type"] == el["type"]), {})
    pse = [s_["elements"] for s_ in psrc["slides"]]
    BK = ("items", "marker", "subMarker", "start", "spaceBefore", "indentLeft", "size", "subSize")
    PK = ("align", "spaceBefore", "spaceAfter", "indentLeft", "indentFirst", "size")
    b4 = pe(pk1, 0, pse[0][3])
    from common import runs as _runs
    cell = (pe(pk1, 1, pse[1][3]).get("rows") or [[""]])[0]
    checks += [
        ("글머리 5단계 왕복(수준 · 기본 기호 - 글 앞 ● 없음)", same(pe(pk1, 0, pse[0][0]), pse[0][0], BK)),
        ("글머리 번호 marker · start · subMarker · 앞 간격 · 왼쪽 들여쓰기 왕복", same(pe(pk1, 0, pse[0][1]), pse[0][1], BK)),
        ("글머리 기호 marker(■) · 항목 bullet:false 왕복 · 하위 없으면 subSize · subColor · subMarker 없음", same(pe(pk1, 0, pse[0][2]), pse[0][2], BK)
         and not any(k in pe(pk1, 0, pse[0][2]) for k in ("subSize", "subColor", "subMarker"))),
        ("글머리 가. 번호(글자 그대로) · 하위 글 앞 번호 → subMarker", b4.get("marker") == "가." and b4.get("subMarker") == "1." and b4.get("items") == ["첫", "둘", {"text": "셋", "sub": ["하위 번호", "둘"]}]),
        ("글머리 두 번 왕복 안정", all(same(pe(pk2, 0, e), pe(pk1, 0, e), BK) for e in pse[0])),
        ("문단 서식 왕복(양쪽 맞춤 · 앞뒤 간격 · 들여쓰기 · 첫 줄)", same(pe(pk1, 1, pse[1][0]), pse[1][0], PK) and _same_text(pe(pk1, 1, pse[1][0]).get("text"), "가\n나")),
        ("글 든 사각형 문단 서식 왕복", same(pe(pk1, 1, pse[1][1]), pse[1][1], PK)),
        ("글자 단위 크기 왕복([[sz:N|…]] · 색 · 형광과 한 꼴)", _same_text(pe(pk1, 1, pse[1][2]).get("text"), pse[1][2]["text"])),
        ("문단 서식 · 글자 크기 두 번 왕복 안정", all(same(pe(pk2, 1, e), pe(pk1, 1, e), PK + ("text", "rows")) for e in pse[1])),
        ("표 칸 글의 별 · == · [[ 는 막혀서 왕복(표기 아님)", [mark_unesc(c) for c in cell] == ["x *y* z", "a ==b== [[c]]"]
         and all(not st for c in cell for _t, st in _runs(c))),
        ("배경 투명 단색 · 그라데이션 왕복", pk1["slides"][0].get("bg") == psrc["slides"][0]["bg"] and pk1["slides"][1].get("bg") == psrc["slides"][1]["bg"]),
        ("배경 그림 → 덱 그림 파일 · 두 번 안정", str((pk1["slides"][2].get("bg") or {}).get("image", "")).endswith(".png")
         and (_repo / pk1["slides"][2]["bg"]["image"]).is_file() and Path(pk2["slides"][2]["bg"]["image"]).name == Path(pk1["slides"][2]["bg"]["image"]).name
         and [s_.get("bg") for s_ in pk2["slides"][:2]] == [s_.get("bg") for s_ in pk1["slides"][:2]]),
        ("글자 크기 · 배경 경고 없음", not any(("글자 크기" in w or "배경" in w or "문단마다" in w) for w in pd1["warnings"])),
        ("차트 크기 정수", all(isinstance(e.get("size", 0), int) for s_ in sdk["slides"] for e in s_["elements"] if e["type"] == "chart")),
    ]
    # PowerPoint 꼴 번호 목록 - 같은 startAt 을 모든 문단에 · startAt 없음 · 하위는 상위가 바뀌면 다시 시작 · 덱에 없는 형식 · 가운데 buNone(끊김)
    _make_ppt_numbering(out_dir / "pptnum.pptx")
    nkd = to_deck(extract(out_dir / "pptnum.pptx", out_dir / "pptnum", images=False), "imp-pptnum", out_dir / "pptnum")
    nk = nkd["slides"][0]["elements"]
    off4 = [e for e in nkd["slides"][1]["elements"] if e["type"] == "bullets"]
    OFFI = ["가", "나", {"text": "설명 문단", "bullet": False}, "다", "라"]
    nb = {tuple(e[k] for k in "xy"): e for e in nk if e["type"] == "bullets"}
    na, nbb, nr, nn = (nb.get(k, {}) for k in ((48, 48), (480, 48), (48, 384), (480, 384)))
    checks += [
        ("PowerPoint 꼴 번호(모든 문단 startAt=5 · 하위 a) 다시 시작) → marker · start · subMarker", na.get("marker") == "1." and na.get("start") == 5 and na.get("subMarker") == "a)"
         and na.get("items") == ["첫째", {"text": "둘째", "sub": ["빨강", "초록"]}, {"text": "셋째", "sub": ["파랑", "노랑"]}, "넷째"]),
        ("PowerPoint 꼴 번호(startAt 없음) → marker", nbb.get("marker") == "1)" and "start" not in nbb and nbb.get("items") == ["가", "나", "다"]),
        ("로마 숫자 번호 형식 → marker I.(글 앞에 번호 없음)", nr.get("marker") == "I." and nr.get("items") == ["로마 하나", "로마 둘", "로마 셋"]),
        ("가운데 buNone = 그 항목만 글머리 없음({bullet: false}) · 뒤 번호는 1부터 - marker 1.", nn.get("marker") == "1." and nn.get("items") == ["앞", {"text": "번호 없음", "bullet": False}, "뒤"]),
        ("PowerPoint 로 글머리를 끈 문단(pPr 없음 · indent 만 · buNone) → 항목 {bullet: false} · 번호 · 기호 목록은 marker 로(글에 번호 · 기호 없음)",
         len(off4) == 4 and all(e.get("items") == OFFI for e in off4) and [e.get("marker") for e in off4] == ["1.", "1.", "\u2022", "\u2022"]),
    ]
    # 표 배경(tblBg - Themed Style 1 - Accent 1) → 칸 채움에 합성. 기대 = PowerPoint 실측 PNG 의 칸 가운데 색(native2_2.png - 띠 #608AA2 · 본문 #8AA0B2 · 띠 #54829C, ±2)
    _make_tblbg_sample(out_dir / "tblbg.pptx")
    tbg = next((i for i in extract(out_dir / "tblbg.pptx", out_dir / "tblbg", images=False)["slides"][0]["shapes"] if i["kind"] == "table"), {})
    fby = {}
    for r_, c_, col_ in tbg.get("cellFill") or []:
        fby.setdefault(r_, set()).add(col_)

    def near(a, b, tol=2):
        return len(a) == 7 and all(abs(int(a[k:k + 2], 16) - int(b[k:k + 2], 16)) <= tol for k in (1, 3, 5))
    checks.append(("표 배경(tblBg · 테마 그라데이션) 위에 띠 채움 합성 = PowerPoint 실측(행 1 · 2 · 3)", tbg.get("headFill") == "#156082"
                   and all(len(fby.get(r_, ())) == 1 and near(next(iter(fby[r_])), want) for r_, want in ((1, "#608AA2"), (2, "#8AA0B2"), (3, "#54829C")))))
    # 3단계 - 마스터 · 레이아웃의 보이는 도형을 그 슬라이드 맨 아래에(잠금) · showMasterSp=0 · 같은 그림은 파일 하나
    _make_master_sample(out_dir / "master.pptx")
    md = extract(out_dir / "master.pptx", out_dir / "master")
    mk = to_deck(md, "imp-master", out_dir / "master", img_dir=out_dir / "master-assets")
    m1, m2, m3 = (sl["elements"] for sl in mk["slides"])
    checks += [
        ("마스터 띠 · 레이아웃 로고 → 맨 아래 잠긴 요소(마스터 → 레이아웃 → 슬라이드 순)", [e["type"] for e in m1] == ["rect", "image", "text"] and m1[0].get("locked") and m1[1].get("locked")
         and not m1[2].get("locked") and m1[0].get("fill") == "#003366" and [m1[0][k] for k in "xywh"] == [0, 0, 1280, 48]),
        ("레이아웃 showMasterSp=0 → 마스터 띠 뺌", not any(e["type"] == "rect" for e in m2)),
        ("슬라이드 showMasterSp=0 → 둘 다 뺌", not any(e.get("locked") for e in m3)),
        ("마스터 그림은 파일 하나를 같이 씀", len({e["src"] for sl in mk["slides"] for e in sl["elements"] if e["type"] == "image"}) == 1),
        ("빈 자리 표시자는 경고하지 않음", md["warnings"] == []),
    ]
    # 프리셋 기하 도형 43종 왕복(빈 도형 · 글 든 도형 - prst 이름 그대로 · 자리 · 크기 · 경고 없음)
    gsrc = {"id": "geom", "title": "geom", "slides": [{"id": "s01", "elements": [
        {"id": f"g{i:02d}", "type": "shape", "shape": k, "x": 20 + (i % 9) * 140, "y": 20 + (i // 9) * 140, "w": 120, "h": 100, "fill": "#336699", "stroke": "#000000",
         **({"text": "가", "color": "#FFFFFF"} if i % 2 else {})} for i, k in enumerate(PRESET_GEOM)]}]}
    gk, gd = rt_deck(gsrc, "geom1")
    gel = gk["slides"][0]["elements"]
    checks += [
        ("프리셋 기하 43종 왕복(shape 이름 · 자리 · 크기 · 글)", len(gel) == 43 and all(e.get("type") == "shape" and e.get("shape") == o["shape"] and [e.get(k) for k in "xywh"] == [o[k] for k in "xywh"]
                                                       and _same_text(e.get("text") or "", o.get("text") or "") for e, o in zip(gel, gsrc["slides"][0]["elements"]))),
        ("프리셋 기하 - 사각형으로 바꿨다는 경고 없음", not any("사각형" in w for w in gd["warnings"])),
    ]
    # tint · shade = 선형 RGB 섞기(PowerPoint 실측 - 검정 tint 40% #CBCBCB · 20% #E7E7E7) · lumMod/lumOff 는 HSL 그대로
    checks.append(("tint · shade 선형 RGB(검정 tint 40% CBCBCB · 20% E7E7E7 · 흰색 shade 50% BCBCBC · lumMod 75% 그대로)",
                   [_hsl_mod("000000", [("tint", 0.4)]), _hsl_mod("000000", [("tint", 0.2)]), _hsl_mod("FFFFFF", [("shade", 0.5)]), _hsl_mod("4472C4", [("lumMod", 0.75)])]
                   == ["CBCBCB", "E7E7E7", "BCBCBC", "2F5597"]))
    # 선 - 모양 9종 · 화살촉 종류 · 크기(양 끝 따로) · 꺾인 · 굽은 연결선(가로 · 세로 먼저) · 도형 테두리 모양 왕복(두 번 안정)
    dl = ["dash", "dot", "sysDash", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot"]
    lsrc = {"id": "lines", "title": "lines", "slides": [{"id": "s01", "elements": [
        *({"id": f"d{i}", "type": "line", "x1": 40, "y1": 40 + i * 30, "x2": 400, "y2": 40 + i * 30, "color": "#000000", "width": 2, "head": "none", "dash": d} for i, d in enumerate(dl)),
        {"id": "a1", "type": "arrow", "x1": 500, "y1": 40, "x2": 900, "y2": 40, "color": "#000000", "width": 2, "head": "both", "arrowStart": {"type": "stealth", "size": "sm"}, "arrowEnd": {"type": "oval", "size": "lg"}},
        {"id": "a2", "type": "arrow", "x1": 500, "y1": 90, "x2": 900, "y2": 90, "color": "#000000", "width": 2, "head": "both", "arrowStart": {"type": "diamond", "size": "med"}, "arrowEnd": {"type": "arrow", "size": "med"}},
        {"id": "a3", "type": "arrow", "x1": 500, "y1": 140, "x2": 900, "y2": 140, "color": "#000000", "width": 2, "head": "end"},
        {"id": "r1", "type": "arrow", "x1": 100, "y1": 300, "x2": 400, "y2": 500, "color": "#000000", "width": 2, "head": "end", "route": "elbow"},
        {"id": "r2", "type": "line", "x1": 900, "y1": 300, "x2": 500, "y2": 600, "color": "#000000", "width": 2, "head": "none", "route": "elbowV"},
        {"id": "r3", "type": "arrow", "x1": 100, "y1": 650, "x2": 400, "y2": 550, "color": "#000000", "width": 2, "head": "end", "route": "curved"},
        {"id": "r4", "type": "line", "x1": 1000, "y1": 300, "x2": 1200, "y2": 600, "color": "#000000", "width": 2, "head": "none", "route": "curvedV"},
        {"id": "b1", "type": "rect", "x": 1000, "y": 40, "w": 200, "h": 100, "stroke": "#000000", "strokeWidth": 2, "strokeDash": "lgDashDot"}]}]}
    lk1, ld1 = rt_deck(lsrc, "lines1")
    lk2, _ = rt_deck(lk1, "lines2")
    LK = ("type", "x1", "y1", "x2", "y2", "dash", "head", "arrowStart", "arrowEnd", "route")

    def lm(deck, el):
        return next((e for e in deck["slides"][0]["elements"] if e.get("type") == el["type"] and all(abs((e.get(k) or 0) - el[k]) <= 1 for k in ("x1", "y1", "x2", "y2"))), {}) if "x1" in el else \
            next((e for e in deck["slides"][0]["elements"] if e.get("type") == el["type"]), {})
    lse = lsrc["slides"][0]["elements"]
    checks += [
        ("선 모양 7종 왕복(prstDash 그대로)", [lm(lk1, e).get("dash") for e in lse[:7]] == dl),
        ("화살촉 종류 · 크기 양 끝 따로 왕복 · 옛 삼각 머리는 head 만", all(lm(lk1, e).get(k) == e.get(k) for e in lse[7:10] for k in ("head", "arrowStart", "arrowEnd"))),
        ("꺾인 · 굽은 연결선(가로 · 세로 먼저) 왕복 - 끝점 · 경로", all(same(lm(lk1, e), e, LK) for e in lse[10:14])),
        ("도형 테두리 모양 lgDashDot 왕복", lm(lk1, lse[14]).get("strokeDash") == "lgDashDot"),
        ("선 두 번 왕복 안정", all(same(lm(lk2, e), lm(lk1, e), LK + ("strokeDash",)) for e in lse)),
    ]
    bad = [n for n, ok in checks if not ok]
    print("selftest: " + ("모두 통과 " + str([n for n, _ in checks]) if not bad else "실패 " + str(bad)))
    return 0 if not bad else 1


CHART_MAP = {"COLUMN_CLUSTERED": "column", "COLUMN_STACKED": "stackedColumn", "COLUMN_STACKED_100": "stackedColumn", "BAR_CLUSTERED": "bar", "BAR_STACKED": "bar",
             "LINE": "line", "LINE_MARKERS": "line", "LINE_STACKED": "line", "AREA": "area", "AREA_STACKED": "area", "PIE": "pie", "PIE_EXPLODED": "pie", "DOUGHNUT": "doughnut", "DOUGHNUT_EXPLODED": "doughnut"}


def _roman(n):
    out = ""
    for v, s in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + s, n - v
    return out


def _auto_label(m, n):
    """자동 번호 종류(덱 marker 종류 또는 덱에 없는 PPTX buAutoNum type) · 번호 → 글 앞에 적을 번호 글자. 덱 9형식은 num_label,
    그 밖은 type 이름(arabic · alphaLc · alphaUc · romanLc · romanUc + Period · ParenR · ParenBoth · Plain)으로 만든다(로마 숫자 Period · ParenR 는 덱 형식 i. · i) · I. · I) - 그 밖 꼴은 글로 남는다)."""
    lab = num_label(m, n)
    if lab:
        return lab
    mm = re.match(r"(arabic|alphaLc|alphaUc|romanLc|romanUc)(Period|ParenR|ParenBoth|Plain|Minus)?", str(m or ""))
    if not mm:
        return f"{n}."
    a = chr(96 + n) if 1 <= n <= 26 else str(n)
    core = {"arabic": str(n), "alphaLc": a, "alphaUc": a.upper(), "romanLc": _roman(n).lower(), "romanUc": _roman(n)}[mm.group(1)]
    return {"ParenR": f"{core})", "ParenBoth": f"({core})", "Plain": core, "Minus": f"- {core}"}.get(mm.group(2), f"{core}.")


def _list_items(full, bold=False):
    """글머리 문단들 → (덱 bullets items - {text, sub} 중첩으로 수준 0~4, 요소 필드 {marker, subMarker, start}). common.bullet_rows 의 반대.
    항목(수준 0) · 하위(수준 1)의 글머리가 모두 같은 규칙이면 요소 marker · subMarker 로 - 번호는 이어질 때만(항목은 start 부터, 하위는 상위마다 1부터),
    기본 기호(●/–)는 적지 않는다. 그 밖(2단계 아래 · 섞인 글머리)은 번호 · 기호를 글 앞에 적어 덱의 자동 감지(bullet_num)가 받게 한다.
    수준은 한 번에 한 단계까지만 내려간다(첫 항목은 0)."""
    rows, prev = [], -1
    for p in full:
        lvl = min(max(0, int(p.get("level") or 0)), len(BULLET_LVL) - 1, prev + 1)
        prev = lvl
        if p.get("marker"):
            lab = ("auto", p["marker"], int(p.get("start") or 1))
        elif "bullet" in p:
            lab = ("none", None, None) if p["bullet"] is None else ("char", p["bullet"], None)
        else:
            lab = ("char", BULLET_LVL[lvl][0], None)  # 문단에 글머리 설정이 없음(상속) - 기본 기호
        rows.append([lvl, lab, 0, p])
    # 자동 번호의 실제 번호(PowerPoint 규칙) - 같은 수준에서 이어진 같은 (type, startAt) 문단은 startAt, startAt+1, … 로 센다.
    # 더 얕은 수준 문단이 끼면 그 아래 수준은 다시 시작, 같은 수준에 다른 글머리(기호 · buNone · 다른 type · 다른 startAt)가 끼면 끊김 = 새 목록.
    # 우리 export 꼴(문단마다 startAt 이 순번대로 5, 6, 7)은 문단마다 키가 달라 그대로 startAt, PowerPoint 꼴(모두 5 또는 startAt 없음 = 1)은 5, 6, 7 이 된다
    prev_key, run = [None] * len(BULLET_LVL), [0] * len(BULLET_LVL)
    for r in rows:
        lvl, lab = r[0], r[1]
        key = (lab[1], lab[2]) if lab[0] == "auto" else None
        run[lvl] = run[lvl] + 1 if key is not None and prev_key[lvl] == key else 0
        prev_key[lvl] = key
        prev_key[lvl + 1:] = [None] * (len(prev_key) - lvl - 1)
        if key is not None:
            r[1] = ("auto", lab[1], lab[2] + run[lvl])
    cnt, brk = [0] * len(BULLET_LVL), [False] * len(BULLET_LVL)
    for r in rows:  # 수준별 순번 - 하위는 상위 항목마다 다시 1부터 · 글머리 없음(buNone) 항목 뒤는 다시 1부터(bullet_rows 의 {bullet: false} 와 같다)
        cnt[r[0]] += 1
        cnt[r[0] + 1:] = [0] * (len(cnt) - r[0] - 1)
        brk[r[0] + 1:] = [False] * (len(brk) - r[0] - 1)
        r[2] = cnt[r[0]]
        r.append(brk[r[0]])  # r[4] = 이 수준에서 앞에 끊김(buNone)이 있었나 - 있으면 start 를 더하지 않는다
        if r[1][0] == "none":
            cnt[r[0]], brk[r[0]] = 0, True

    def pick(L):  # 수준 L 의 글머리 규칙 → (marker 값 | "" = 기본, 시작 번호) · 못 맞추면 None. 글머리 없음(buNone) 문단은 항목 {bullet: false} 로 따로 둔다
        g0 = [(lab, n, ab) for lvl, lab, n, _p, ab in rows if lvl == L]
        if not g0:
            return "", 1
        if {lab[0] for lab, _n, _ab in g0} == {"none"}:
            return "none", 1
        g = [(lab, n) for lab, n, _ab in g0 if lab[0] != "none"]
        after = [ab for lab, _n, ab in g0 if lab[0] != "none"]
        kinds = {lab[0] for lab, _n in g}
        if kinds == {"auto"} and len({lab[1] for lab, _n in g}) == 1 and g[0][0][1] in NUM_STYLES:
            off = g[0][0][2] - g[0][1]
            if (off == 0 or (L == 0 and off > 0)) and all(lab[2] == n + (0 if ab else off) for (lab, n), ab in zip(g, after)):
                return g[0][0][1], off + 1
        if kinds == {"char"}:
            cs = {lab[1] for lab, _n in g}
            c = next(iter(cs))
            if len(cs) == 1 and c == BULLET_LVL[L][0]:
                return "", 1
            if len(cs) == 1 and c not in NUM_STYLES:
                return c, 1
            for st in (s for s, v in NUM_STYLES.items() if v is None):  # 글자 그대로 쓰는 번호(가.) - buChar 로 쓰인다
                off = 0 if L else max(0, next((k for k in range(1, 100) if num_label(st, k) == g[0][0][1]), 1) - g[0][1])
                if all(lab[1] == num_label(st, n + off) for lab, n in g):
                    return st, off + 1
        return None
    rule = [pick(0), pick(1)]
    fields = {}
    if rule[0] and rule[0][0]:
        fields["marker"] = rule[0][0]
        if rule[0][1] > 1:
            fields["start"] = rule[0][1]
    if rule[1] and rule[1][0]:
        fields["subMarker"] = rule[1][0]
    items, path = [], []
    for lvl, lab, _n, p, _ab in rows:
        t = p.get("ltext", p["text"])
        t = mark_wrap("**", t, "**") if bold else t  # 덱 글머리에는 굵게 필드가 없다 - 모두 굵으면 항목마다 **…**
        if lab[0] == "none" and not (lvl <= 1 and rule[lvl] and rule[lvl][0] == "none"):
            t = {"text": t, "bullet": False}  # 목록 가운데 글머리 없는 문단(buNone) - 그 항목만 기호 없음 · 뒤 번호는 1부터(PowerPoint 와 같다)
        elif lvl > 1 or rule[lvl] is None:
            if lab[0] == "auto":
                t = _auto_label(lab[1], lab[2]) + " " + t
            elif lab[0] == "char" and lab[1] != BULLET_LVL[lvl][0]:
                t = f"{lab[1]} {t}"
        if lvl == 0:
            lst = items
        else:
            up = path[lvl - 1]
            if isinstance(up[-1], str):
                up[-1] = {"text": up[-1]}
            lst = up[-1].setdefault("sub", [])
        lst.append(t)
        path = path[:lvl] + [lst]
    return items, fields


def _px_size(pt):
    """pt → 덱 글자 px(× 4/3). 반올림해 정수(export 는 px × 0.75 pt 로 쓴다 - 정수 px 는 왕복해도 같다)."""
    v = round(float(pt) * 4 / 3, 1)
    return int(round(v)) if abs(v - round(v)) < 0.06 else v


TEXT_DEF = {  # 요소 종류별 글 서식 기본값(export_pptx do_box · do_shape · fill_markup_text · do_bullets 와 같다) - 같으면 적지 않는다
    "text": {"align": "left", "valign": "top", "lineHeight": 1.4, "wrap": True},
    "rect": {"align": "left", "valign": "middle", "lineHeight": 1.2, "wrap": True},
    "ellipse": {"align": "center", "valign": "middle", "lineHeight": 1.2, "wrap": False},
    "shape": {"align": "center", "valign": "middle", "lineHeight": 1.2, "wrap": True},
    "bullets": {"valign": "top", "lineHeight": 1.55},
}


def _face_field(face):
    """글꼴 이름 → (필드, 값) - 덱 글꼴 세트의 역할 글꼴과 같은 이름이면 역할(본문 = 적지 않음 · heading · mono), 아니면 face."""
    try:
        from common import cur_fonts
        fs = cur_fonts()
    except Exception:  # noqa: BLE001
        fs = {}
    for role in ("body", "heading", "mono"):
        f = fs.get(role) or {}
        if face in (f.get("latin"), f.get("ea")):
            return (None, None) if role == "body" else ("font", role)
    return "face", face


def _apply_text(el, ts):
    """추출한 글 서식(textStyle) → 덱 요소 필드(색 · 굵게 · 글꼴 · 정렬 · 세로 맞춤 · 줄 간격 · 여백 · 줄 바꿈). 요소 종류 기본값과 같으면 적지 않는다.
    여백은 export_pptx.text_pad 의 반대 - 둥근 사각형 · 타원은 PowerPoint 글 영역이 안으로 들어간 만큼 더한다."""
    if not ts:
        return el
    t = "rect" if el["type"] == "text" and el.get("fill") else el["type"]
    d = TEXT_DEF.get(el["type"] if el["type"] == "text" else t, TEXT_DEF["text"])
    if ts.get("color"):
        el["color"] = ts["color"]
    if ts.get("bold") and el["type"] != "bullets":
        el["bold"] = True
    if ts.get("face"):
        k, v = _face_field(ts["face"])
        if k:
            el[k] = v
    for key in ("align", "valign", "wrap"):
        if key in d and ts.get(key) is not None and ts[key] != d[key]:
            el[key] = ts[key]
    lh = ts.get("lineHeight")
    if lh and abs(float(lh) - d["lineHeight"]) > 0.005:
        el["lineHeight"] = lh
    for k, v in (ts.get("listPara" if el["type"] == "bullets" else "para") or {}).items():  # 문단 서식(spaceBefore · spaceAfter · indentLeft · indentFirst) - 0 은 적지 않았다
        el[k] = v
    pad = ts.get("pad")
    if pad and len(pad) == 4:
        w, h = float(el.get("w") or 0), float(el.get("h") or 0)
        if t == "ellipse":
            ix, iy = w * 0.14645, h * 0.14645
        elif t == "rect" and el.get("radius"):
            from common import radius as _radius
            ix = iy = 0.29289 * _radius(el.get("radius"), w, h)
        else:
            ix = iy = 0
        # 여백 0 = export 가 글 영역 안쪽 차이보다 작은 여백을 0 으로 깎은 것(text_pad 의 max(0, …)) - 되돌릴 수 없어 덱 기본(0)으로 둔다
        p = [round(v + d, 2) if v > 0 else 0 for v, d in zip(pad, (iy, ix, iy, ix))]
        p = [int(v) if v == int(v) else v for v in p]
        if any(p):
            el["pad"] = p
    return el


def _apply_shape(el, it):
    """추출한 도형 서식(_shape_style · _pic_style) → 덱 요소 필드: 채움 · 테두리(stroke · strokeWidth · strokeDash) · 회전 · 뒤집기 · 그림자 · 효과(광선 · 부드러운 가장자리 · 둥근/원 자르기)."""
    fill = it.get("fill")
    if fill and fill != "none" and el["type"] != "image":
        el["fill"] = fill
    ln = it.get("line")
    if isinstance(ln, list) and el["type"] != "image":
        el["stroke"], el["strokeWidth"] = ln[0], ln[1]
        if ln[2]:
            el["strokeDash"] = ln[2]
    for key in ("rot", "flipH", "flipV", "shadow", "effect", "effectLevel", "effectColor"):
        if it.get(key):
            el[key] = it[key]
    return el


def to_deck(doc, deck_id, out_dir, title=None, img_dir=None):
    """추출 결과(doc) → 덱 JSON. 글 상자는 text(글머리·수준이 있으면 bullets), 표 → table, 그림 → image(assets/import/<id>/), 차트 → chart, 프리셋 도형 → shape.
    위치·크기는 box(1280×720 기준) 그대로, 글자 크기는 pt × 4/3. 레이아웃 규칙(디자인 토큰·역할)은 세션이 뒤에 다듬는다."""
    import shutil
    import time
    img_dir = Path(img_dir) if img_dir else REPO / "assets" / "import" / deck_id  # 시험은 산출물 폴더(out/) 안으로 - 작업 공간 assets 를 어지르지 않게
    slides = []
    tw = _Warn()  # 덱으로 옮기며 잃은 것 - 추출 경고(doc warnings) 뒤에 덧붙인다
    for s in doc["slides"]:
        els = []
        n = 0

        def nid():
            nonlocal n
            n += 1
            return f"e{n:02d}"
        def conv(it, els):
            """추출 항목 하나 → 덱 요소(els 에 덧붙임). 묶음은 자식을 같은 규칙으로 바꿔 묶음 상자 기준 좌표로."""
            k, box = it["kind"], it.get("box") or [40, 40, 400, 100]
            x, y, w, h = (int(round(v)) for v in box)
            w, h = max(8, w), max(8, h)
            before = len(els)
            if k == "text":
                ps = it.get("paragraphs") or []
                size = _px_size(it["pt"]) if it.get("pt") else (28 if it.get("role") in ("title", "title?") else 20)
                full = [p for p in ps if p.get("text")]
                has_bu = any(p.get("marker") or p.get("bullet") for p in full)  # 문단에 직접 적힌 글머리(buChar · buAutoNum) - 한 항목짜리 목록도 목록
                listy = (has_bu or any(p.get("level", 0) > 0 for p in full)) and it.get("role") not in ("title", "title?") and (len(full) > 1 or has_bu)
                ts = it.get("textStyle") or {}
                known = "fill" in it or "line" in it  # 글 도형의 채움 · 선을 읽은 추출(2단계) - 옛 slides.json 은 전처럼 토큰 색
                vis = known and (it.get("fill") not in (None, "none") or isinstance(it.get("line"), list))
                text = "\n".join(p["text"] for p in ps)
                if not listy and ts.get("paraMixed"):
                    tw.add("paraMixed")
                if listy:
                    if vis or it.get("shape"):  # 덱 글머리에는 채움 · 모양이 없다 - 도형(글 없음)을 뒤에 깔고 그 위에 글머리 목록(두 요소)
                        conv({**it, "kind": "shape", "prst": it.get("prst") if it.get("prst") in ("rect", "roundRect", "ellipse") or it.get("shape") else "rect"}, els)
                    items, lf = _list_items(full, bool(ts.get("bold")))
                    lpt = ts.get("listPt") or [None, None]
                    top = [p["pt"] for p in full if p.get("pt") and not p.get("level")]
                    sub = [p["pt"] for p in full if p.get("pt") and p.get("level")]
                    size = _px_size(lpt[0]) if lpt[0] else _px_size(max(set(top), key=top.count)) if top else size
                    sub_pt = lpt[1] or (max(set(sub), key=sub.count) if sub else None)
                    has_sub = any(p.get("level") for p in full)  # 하위 항목이 없으면 subSize · subColor · subMarker 를 적지 않는다(쓰이지 않는 필드)
                    el = {"id": nid(), "type": "bullets", "x": x, "y": y, "w": w, "h": h, "items": items, "size": size,
                          **({"subSize": _px_size(sub_pt) if sub_pt else max(11, int(size * 0.85))} if has_sub else {}), **lf}
                    if not has_sub:
                        el.pop("subMarker", None)
                    _apply_text(el, ts)
                    lc = ts.get("listColor") or [None, None]
                    if lc[0]:
                        el["color"] = lc[0]  # 항목 글 색 · 하위 글 색(subColor)이 따로 - 글의 다른 색은 그 기준으로 [[#…|…]]
                    if lc[1] and has_sub:
                        el["subColor"] = lc[1]
                    dots = [p["buClr"] for p in full if p.get("buClr") and not p.get("level") and not p.get("marker")]
                    if dots:
                        el["dot"] = max(set(dots), key=dots.count)  # 기호 글머리 색(번호 글머리는 글 색)
                    if ts.get("listParaMixed"):
                        tw.add("paraMixed")
                    els.append(el)
                elif it.get("shape"):
                    el = {"id": nid(), "type": "shape", "shape": it["shape"], "x": x, "y": y, "w": w, "h": h, "text": text, "size": size}
                    if not known:
                        el.update({"fill": "primary-container", "color": "on-primary-container"})
                    _apply_shape(el, it)
                    _apply_text(el, ts)
                    els.append(el)
                elif vis and it.get("role") in (None, "title?"):  # 글이 든 사각형 · 둥근 사각형 · 타원(그 밖 모양은 사각형으로 - shapeApprox) - 자리 표시자는 글 상자(채움 포함)로
                    el = {"id": nid(), "type": "ellipse" if it.get("prst") == "ellipse" else "rect", "x": x, "y": y, "w": w, "h": h, "text": text, "size": size}
                    if it.get("adj") and it.get("prst") == "roundRect":
                        el["radius"] = round(min(0.5, it["adj"]) * min(w, h), 1)
                    _apply_shape(el, it)
                    _apply_text(el, ts)
                    els.append(el)
                else:
                    el = {"id": nid(), "type": "text", "x": x, "y": y, "w": w, "h": h, "text": text, "size": size}
                    if it.get("role") in ("title", "title?"):
                        el["role"] = "title"
                        if not ts:
                            el["bold"] = True  # 옛 추출 결과(글 서식을 읽지 않던 slides.json) - 전처럼 제목은 굵게
                    if not known and it.get("prst") == "roundRect":
                        el["fill"] = "surface-container"
                        el["radius"] = "r-m"
                    elif vis and it.get("prst") == "roundRect" and it.get("adj"):
                        el["radius"] = round(min(0.5, it["adj"]) * min(w, h), 1)
                    _apply_shape(el, it)
                    _apply_text(el, ts)
                    els.append(el)
            elif k == "table" and it.get("rows"):
                rows = [[str(c) for c in r] for r in it["rows"]]
                el = {"id": nid(), "type": "table", "x": x, "y": y, "w": w, "h": h, "rows": rows, "colW": [1] * max(1, len(rows[0])),
                      "size": int(round(float(it["pt"]) * 4 / 3)) if it.get("pt") else 16}
                if it.get("colW") and len(it["colW"]) == len(rows[0]) and all(v > 0 for v in it["colW"]):
                    el["colW"], el["colMode"] = list(it["colW"]), "manual"  # 원본 열 폭(px) 그대로 - 자동 맞춤이 다시 나누지 않게
                if it.get("rowH") and len(it["rowH"]) == len(rows) and all(v > 0 for v in it["rowH"]):
                    el["rowH"] = list(it["rowH"])
                for key in ("header", "rule", "merge", "borders", "cellFill", "align", "color", "headColor", "headFill"):  # 병합 · 칸 선 · 칸 채움 · 열 정렬 · 글 색(_table)
                    if key in it:
                        el[key] = it[key]
                els.append(el)
            elif k == "image" and it.get("file"):
                src = Path(out_dir) / it["file"]
                if src.is_file():
                    img_dir.mkdir(parents=True, exist_ok=True)
                    dst = img_dir / src.name
                    if not dst.exists():
                        shutil.copy2(src, dst)
                    el = {"id": nid(), "type": "image", "x": x, "y": y, "w": w, "h": h, "src": dst.resolve().relative_to(REPO.resolve()).as_posix()}
                    for key in ("crop", "opacity", "border", "alt", "tone", "frameColor", "frameWidth"):  # 자르기 · 투명도 · 테두리 · 대체 텍스트 · 톤 · 액자 색 · 두께(_pic_style)
                        if it.get(key) is not None:
                            el[key] = it[key]
                    _apply_shape(el, it)
                    els.append(el)
            elif k == "chart" and it.get("series"):
                if it.get("deck"):  # 차트 부품에서 읽은 덱 chart 필드(_chart_deck)
                    el = {"id": nid(), "type": "chart", "x": x, "y": y, "w": w, "h": h, **it["deck"]}
                else:
                    kind = CHART_MAP.get(str(it.get("type") or "").upper(), "column")
                    el = {"id": nid(), "type": "chart", "chart": kind, "x": x, "y": y, "w": w, "h": h, "categories": it.get("categories") or [], "series": [{"name": sr.get("name") or f"계열 {i + 1}", "values": sr.get("values") or []} for i, sr in enumerate(it["series"])], "size": 14}
                    if it.get("title"):
                        el["title"] = it["title"]
                els.append(el)
            elif k == "shape" and (it.get("shape") or it.get("prst") in ("rect", "roundRect", "ellipse")):
                # 글자 없는 도형 - 프리셋(화살표·별…)은 shape, 사각형·둥근 사각형은 rect(radius), 타원은 ellipse. 채움·테두리·회전·뒤집기·효과는 원본(_shape_style)
                if it.get("shape"):
                    el = {"id": nid(), "type": "shape", "shape": it["shape"], "x": x, "y": y, "w": w, "h": h, "text": ""}
                else:
                    el = {"id": nid(), "type": "ellipse" if it["prst"] == "ellipse" else "rect", "x": x, "y": y, "w": w, "h": h}
                    if it.get("adj"):
                        el["radius"] = round(min(0.5, it["adj"]) * min(w, h), 1)
                if "fill" not in it and "line" not in it:
                    el["fill"] = "primary-container"  # 옛 추출 결과(채움을 읽지 않던 slides.json)
                _apply_shape(el, it)
                els.append(el)
            elif k == "line" and it.get("pts") and isinstance(it.get("line"), list):
                (x1, y1, x2, y2), ln, hd = (int(round(v)) for v in it["pts"]), it["line"], it.get("heads") or [False, False]
                head = "both" if hd[0] and hd[1] else "start" if hd[0] else "end" if hd[1] else "none"
                el = {"id": nid(), "type": "arrow" if head != "none" else "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "color": ln[0], "width": ln[1], "head": head}
                if ln[2]:
                    el["dash"] = ln[2]
                if it.get("route"):
                    el["route"] = it["route"]  # 꺾인 · 굽은 연결선(common.LINE_ROUTES)
                for e, key in zip(it.get("ends") or [], ("arrowStart", "arrowEnd")):  # 삼각 · 크게(옛 head 와 같은 꼴)가 아니면 화살촉 종류 · 크기를 적는다
                    if e and e.get("type") in ARROW_TYPES and not (e["type"] == "triangle" and e.get("w") == "lg" and e.get("len") == "lg"):
                        el[key] = {"type": e["type"], "size": e.get("len") if e.get("len") in ARROW_SIZES else "med"}
                els.append(el)
            elif k == "smartart" and it.get("texts"):
                els.append({"id": nid(), "type": "bullets", "x": x, "y": y, "w": w, "h": h, "items": list(it["texts"]), "size": 18})
            elif k == "group":
                kids = []
                for c in it.get("children") or []:
                    conv(c, kids)
                if len(kids) == 1:
                    els.append(kids[0])
                elif kids:
                    bx = [min(c.get("x", 0) for c in kids), min(c.get("y", 0) for c in kids)]
                    gx, gy = (x, y) if it.get("box") else bx
                    for c in kids:  # 자식 좌표 = 묶음 상자 기준(덱 group)
                        if c["type"] in ("line", "arrow"):
                            c["x1"], c["x2"], c["y1"], c["y2"] = c["x1"] - gx, c["x2"] - gx, c["y1"] - gy, c["y2"] - gy
                        else:
                            c["x"], c["y"] = c["x"] - gx, c["y"] - gy
                    el = {"id": nid(), "type": "group", "x": gx, "y": gy, "w": w, "h": h, "children": kids}
                    for key in ("rot", "flipH", "flipV"):
                        if it.get(key):
                            el[key] = it[key]
                    els.append(el)
            if len(els) > before:
                if it.get("link") and els[-1]["type"] not in ("line", "arrow"):
                    els[-1]["link"] = it["link"]  # 도형 클릭 이동(선 제외 모든 요소)
                if it.get("master"):
                    for e in els[before:]:
                        e["locked"] = True  # 마스터 · 레이아웃에서 온 로고 · 띠 - 장마다 복사본이라 잘못 옮기지 않게 잠근다(편집기에서 풀 수 있다)
            elif k == "chart":
                tw.add("chartLost", s["n"])
            elif k in ("text", "table", "line") or (k == "shape" and not it.get("role")) or (k == "image" and it.get("file")):
                tw.add("dropped", s["n"])  # 빈 자리 표시자(글 없는 제목 자리 등)는 잃은 것이 아니다
        for it in s["shapes"]:
            conv(it, els)
        sl = {"id": f"s{s['n']:02d}", "layout": "import", "elements": els}
        if s.get("notes"):
            sl["notes"] = s["notes"]
        if s.get("comments"):  # 댓글 - 오른쪽 위가 댓글 자리와 맞는 요소에 다시 단다(내보낸 덱을 다시 읽으면 같은 요소)
            import pptx_comments
            sl["comments"] = pptx_comments.to_threads(s["comments"], {e["id"]: pptx_comments.el_box(e) for e in els if not e.get("locked")}, sl["id"])
        if s.get("hidden"):
            sl["hidden"] = True
        for key in ("bg", "section"):  # 배경(단색 · 투명도 · 그라데이션 · 그림) · 구분(섹션)
            if s.get(key):
                sl[key] = s[key]
        bgi = sl.get("bg") if isinstance(sl.get("bg"), dict) else {}
        if bgi.get("image"):  # 배경 그림 - 그림 요소와 같이 img_dir 에 복사하고 덱 경로(작업 공간 기준)로. 파일이 없으면(--no-images) 배경을 뺀다
            src = Path(out_dir) / bgi["image"]
            if src.is_file():
                img_dir.mkdir(parents=True, exist_ok=True)
                dst = img_dir / src.name
                if not dst.exists():
                    shutil.copy2(src, dst)
                sl["bg"] = {"image": dst.resolve().relative_to(REPO.resolve()).as_posix()}
            else:
                del sl["bg"]
        slides.append(sl)
    extra = [w for w in tw.lines() if w not in (doc.get("warnings") or [])]
    doc["warnings"] = list(doc.get("warnings") or []) + extra
    return {"id": deck_id, "title": title or Path(doc["source"]).stem, "part": "day1", "version": 1, "updated": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "source": {"pptx": doc["source"], "importedAt": time.strftime("%Y-%m-%dT%H:%M:%S"), "note": "import_pptx --deck 로 변환 - 위치·크기·글·표·그림·차트·서식은 원본(덱 모형에 있는 것), 색은 #RRGGBB"}, "slides": slides}


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    ap = argparse.ArgumentParser(description="PPTX 내용 추출 → slides.md · slides.json · images/ (작업 공간 out/import/<이름>/)")
    ap.add_argument("file", nargs="?", help="PPTX 파일(요청 첨부 out/attach/<덱>/….pptx 등)")
    ap.add_argument("--out", help="결과 폴더(작업 공간 안). 기본 out/import/<파일 이름>/")
    ap.add_argument("--no-images", action="store_true", help="그림 파일을 쓰지 않는다(목록만)")
    ap.add_argument("--json", action="store_true", help="요약을 JSON 한 줄로")
    ap.add_argument("--selftest", action="store_true", help="견본 PPTX 를 만들어 추출을 점검")
    ap.add_argument("--deck", help="분석 결과를 바로 덱으로 - decks/<id>.json (영문·숫자·-·_). 글·글머리·표·그림·차트·도형 요소, 그림은 assets/import/<id>/")
    ap.add_argument("--force", action="store_true", help="--deck: 같은 이름의 덱이 있어도 덮어쓴다")
    ap.add_argument("--title", help="--deck: 덱 제목(기본 파일 이름)")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest(a.out or (OUT / ".studio" / "import-selftest")))
    if not a.file:
        ap.error("PPTX 파일을 준다")
    src = Path(a.file)
    out = Path(a.out) if a.out else OUT / "import" / src.stem
    doc = run(src, out, images=not a.no_images, as_json=a.json or bool(a.deck))
    if a.deck:
        import re as _re
        if not _re.fullmatch(r"[A-Za-z0-9_-]{1,64}", a.deck):
            sys.exit("--deck 은 영문·숫자·-·_ 로")
        dst = DECKS / f"{a.deck}.json"
        if dst.exists() and not a.force:
            sys.exit(f"덱이 이미 있다: {dst} - 다른 이름을 주거나 --force")
        deck = to_deck(doc, a.deck, out, a.title)
        (out / "slides.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")  # to_deck 이 덧붙인 경고까지(서버가 응답 warnings 로 읽는다)
        DECKS.mkdir(parents=True, exist_ok=True)
        text = json.dumps(deck, ensure_ascii=False, indent=1) + "\n"
        if dst.exists():
            # --force 로 있는 덱을 덮는다 - 전에는 백업도 원장 줄도 없이 덮어, 서버가 꺼져 있으면 직전 상태(사람이 고친 것)를 되살릴 길이 없었다.
            # 직전 판을 .history 에 남기고 원장에 한 줄 적는다(편집기 기록 탭에서 되돌릴 수 있다)
            import shutil
            import ledger
            h = DECKS / ".history" / a.deck
            h.mkdir(parents=True, exist_ok=True)
            name = ledger.backup_name(h, "-import")
            shutil.copy2(dst, h / name)
            data = dst.read_bytes()
            before = {**ledger.meta(dst, data), "backup": name}
            try:
                old_obj = json.loads(data.decode("utf-8"))
            except ValueError:
                old_obj = None
            ledger.atomic_write(dst, text)
            try:
                ledger.record(a.deck, old_obj, before, deck, ledger.meta(dst), "external", "exact", "import",
                              {"note": ("import_pptx --deck --force · " + src.name)[:200]})
            except Exception as e:  # noqa: BLE001
                print(f"경고: 변경 원장을 쓰지 못했다 - {e}", file=sys.stderr)
        else:
            dst.write_text(text, encoding="utf-8", newline="\n")
        nel = sum(len(s["elements"]) for s in deck["slides"])
        if a.json:
            print(json.dumps({"ok": True, "deck": a.deck, "path": _rel(dst), "slides": len(deck["slides"]), "elements": nel, "warnings": doc.get("warnings") or []}, ensure_ascii=False))
        else:
            print(f"덱: {_rel(dst)} (슬라이드 {len(deck['slides'])}장 · 요소 {nel}개) - 편집기에서 열어 다듬거나 세션에 '레이아웃 고치기'를 요청한다. 색·글꼴은 템플릿 기본값")


if __name__ == "__main__":
    main()
