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
PPTX 를 덱 JSON 으로 자동 변환하지는 않는다 - 세션이 내용을 읽고 slide_types·layout_samples 로 알맞은 장을 고른다.
"""
import argparse
import os
import base64
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DECKS, OUT, REPO, WORKSPACE  # noqa: E402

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
AUTONUM_TO_MARKER = {"arabicPeriod": "1.", "arabicParenR": "1)", "arabicParenBoth": "(1)", "alphaLcPeriod": "a.", "alphaLcParenR": "a)", "alphaUcPeriod": "A.", "alphaUcParenR": "A)", "circleNumDbPlain": "①"}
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
        pPr = p._p.find(f"{_A}pPr")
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


def _paragraphs(tf):
    """글 상자의 문단 → ([{level, text}], 가장 큰 글자 pt) - 빈 문단은 뺀다.
    굵은 run 은 **…**(덱의 인라인 강조와 같은 표기, 앞뒤 공백은 밖에), 줄바꿈(수직 탭)은 \\n. 글자 크기는 run 에 직접 적힌 것만 본다."""
    out, size = [], None
    for p in tf.paragraphs:
        parts = []
        for r in p.runs:
            t = r.text
            if not t:
                continue
            if r.font.size is not None:
                size = max(size or 0, r.font.size.pt)
            if r.font.bold and t.strip():
                core = t.strip()
                lead, trail = t[:len(t) - len(t.lstrip())], t[len(t.rstrip()):]
                t = f"{lead}**{core}**{trail}"
            parts.append(t)
        text = "".join(parts).replace("\x0b", "\n").strip() or p.text.replace("\x0b", "\n").strip()
        if text:
            row = {"level": p.level or 0, "text": text}
            bu = _bullet(p)
            if bu:
                row.update(bu)  # marker(자동 번호 → 덱 marker)·bullet(글자 글머리) - 덱 bullets 로 옮길 때 marker/subMarker 또는 글 앞 기호로
            out.append(row)
    return out, size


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
PRST_CLR = {"black": "000000", "white": "FFFFFF", "red": "FF0000", "green": "008000", "blue": "0000FF", "yellow": "FFFF00", "gray": "808080"}
_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"


class _Theme:
    """첫 마스터의 테마 색표(clrScheme) · 색 대응(clrMap) · 선 굵기 목록(lnStyleLst). 못 읽으면 Office 기본 색."""

    DEFAULT = {"dk1": "000000", "lt1": "FFFFFF", "dk2": "44546A", "lt2": "E7E6E6", "accent1": "4472C4", "accent2": "ED7D31", "accent3": "A5A5A5",
               "accent4": "FFC000", "accent5": "5B9BD5", "accent6": "70AD47", "hlink": "0563C1", "folHlink": "954F72"}

    def __init__(self, prs=None):
        self.colors, self.map, self.ln_w = dict(self.DEFAULT), {"bg1": "lt1", "tx1": "dk1", "bg2": "lt2", "tx2": "dk2"}, [6350, 12700, 19050]
        self.tbl_styles = {}  # 표 스타일 정의(tableStyles.xml - _tbl_styles)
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
        except Exception:  # noqa: BLE001 - 테마가 없거나 깨짐 → 기본 색
            pass

    def scheme(self, name):
        return self.colors.get(self.map.get(name, name))


def _hsl_mod(rgb, mods):
    """RRGGBB 의 밝기 변형 - tint(흰색 쪽) · shade(검은색 쪽) · lumMod · lumOff(HSL 의 L). 근사(PowerPoint 와 1~2 단계 차이 날 수 있음)."""
    import colorsys
    r, g, b = (int(rgb[i:i + 2], 16) / 255 for i in (0, 2, 4))
    for k, v in mods:
        if k == "tint":
            r, g, b = (x + (1 - x) * (1 - v) for x in (r, g, b))
        elif k == "shade":
            r, g, b = (x * v for x in (r, g, b))
    lm = next((v for k, v in mods if k == "lumMod"), None)
    lo = next((v for k, v in mods if k == "lumOff"), None)
    if lm is not None or lo is not None:
        h, lum, s = colorsys.rgb_to_hls(r, g, b)
        lum = min(1.0, max(0.0, lum * (lm if lm is not None else 1) + (lo or 0)))
        r, g, b = colorsys.hls_to_rgb(h, lum, s)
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
            elif mt in ("lumMod", "lumOff", "tint", "shade"):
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
    for i in range(nr):
        for j in range(nc):
            if area[i][j][:2] != (i, j):
                continue  # 합친 칸에 덮인 칸 - 원점 칸 값을 쓴다
            p = tcpr(i, j)
            if p is not None and p.find(f"{_A}noFill") is not None:
                continue  # 칸이 채움 없음을 적었다 - 스타일 채움보다 앞선다
            col = (_color(p.find(f"{_A}solidFill"), theme) if p is not None else None) or sty(i)[0]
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
        return
    f, unsupported = _fill(sp_pr, style, theme)
    if f is not None:
        item["fill"] = f
    if unsupported:
        item["fillSkipped"] = unsupported
    v = _line_style(sp_pr, style, theme)
    item["line"] = v if v is not None else "none"
    if item.get("prst") == "roundRect":
        gd = el.find(f".//{_A}prstGeom/{_A}avLst/{_A}gd")
        try:
            adj = int((gd.get("fmla") or "val 16667").split()[-1]) if gd is not None else 16667
        except ValueError:
            adj = 16667
        item["adj"] = adj / 100000
    try:
        if sh.rotation:
            item["rot"] = round(sh.rotation, 2)
    except Exception:  # noqa: BLE001
        pass
    eff = sp_pr.find(f"{_A}effectLst") if sp_pr is not None else None
    if eff is not None and len(eff):
        item["effectSkipped"] = True  # 그림자·빛 등 - 옮기지 않는다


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


def _walk(shapes, xf, sn, images, scale, items, theme=None):
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    theme = theme or _Theme()
    for sh in shapes:
        st = sh.shape_type
        if st == MSO_SHAPE_TYPE.GROUP:
            _walk(sh.shapes, xf.child(sh), sn, images, scale, items, theme)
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
        elif st == MSO_SHAPE_TYPE.PICTURE or (sh.is_placeholder and hasattr(sh, "image") and role == "picture"):
            try:
                rec = images.add(sh.image, sn, sum(1 for i in items if i["kind"] == "image") + 1)
            except Exception as e:  # noqa: BLE001 - 연결된(외부) 그림 등
                item.update({"kind": "image", "file": None, "note": f"그림을 꺼내지 못함: {e}"})
            else:
                item.update({"kind": "image", "file": rec["file"], "px": rec["px"]})
                crop = [getattr(sh, f"crop_{k}", 0) or 0 for k in ("left", "top", "right", "bottom")]
                if any(abs(c) > 0.001 for c in crop):
                    item["crop"] = [round(c, 3) for c in crop]
        elif _is_diagram(sh):
            item["kind"] = "smartart"
            item["texts"] = _smartart_texts(sh) or []
        elif st == MSO_SHAPE_TYPE.MEDIA:
            item["kind"] = "media"
        elif st in (MSO_SHAPE_TYPE.EMBEDDED_OLE_OBJECT, MSO_SHAPE_TYPE.LINKED_OLE_OBJECT):
            item["kind"] = "ole"
        if getattr(sh, "has_text_frame", False) and sh.has_text_frame:
            paras, size = _paragraphs(sh.text_frame)
            if paras:
                if item["kind"] == "shape":
                    item["kind"] = "text"  # shape(프리셋 종류)은 그대로 남겨 글이 든 도형임을 알린다
                item["paragraphs"] = paras
                if size:
                    item["pt"] = size
        if item["kind"] == "shape" and not item.get("role"):
            tag = sh._element.tag.split("}")[-1]
            if tag not in ("sp", "cxnSp") or box is None or not (item.get("shape") or item.get("prst") in EMPTY_SHAPES or tag == "cxnSp"):
                continue  # 글 없는 사용자 도형(custGeom)·잉크 등은 뺀다 - 기본 도형(사각형·타원·선)과 덱 shape 프리셋(화살표·별…)은 요소로
            _shape_style(sh, item, theme)
            if item["kind"] == "line":
                x, y, w, h = item["box"]
                fh, fv = item.pop("flip")
                item["pts"] = [x + w if fh else x, y + h if fv else y, x if fh else x + w, y if fv else y + h]
                if not item.get("line"):
                    continue  # 보이지 않는 선
            elif item.get("fill") == "none" and item.get("line") == "none" and not item.get("fillSkipped"):
                continue  # 채움도 선도 없는 빈 글 상자
        items.append(item)


def extract(src, out_dir, images=True):
    """PPTX → {source, slideSize, count, slides:[…]} 를 돌려주고 그림을 out_dir/images/ 에 쓴다."""
    from pptx import Presentation
    prs = Presentation(str(src))
    scale = SLIDE_W / prs.slide_width if prs.slide_width else 1 / 9525
    imgs = _Images(out_dir / "images", images)
    theme = _Theme(prs)
    doc = {"source": str(src), "slideSize": [SLIDE_W, round(prs.slide_height * scale)], "count": len(prs.slides), "slides": []}
    for n, sld in enumerate(prs.slides, 1):
        items = []
        _walk(sld.shapes, _Xf(), n, imgs, scale, items, theme)
        title = None
        try:
            if sld.shapes.title is not None:
                title = sld.shapes.title.text_frame.text.replace("\x0b", " ").strip() or None
        except Exception:  # noqa: BLE001
            title = None
        if not title:
            t = next((i for i in items if i.get("role") == "title" and i.get("paragraphs")), None)
            if t is None:  # 제목 자리가 없는 덱(글 상자만) - 위쪽 1/3 안에서 글자가 가장 큰 글 상자를 제목으로 추정
                top = [i for i in items if i["kind"] == "text" and i.get("pt") and i.get("box") and i["box"][1] < doc["slideSize"][1] / 3]
                t = max(top, key=lambda i: i["pt"], default=None)
                if t is not None:
                    t["role"] = "title?"
            title = " ".join(p["text"] for p in t["paragraphs"]).replace("**", "") if t else None
        notes = None
        try:
            if sld.has_notes_slide and sld.notes_slide.notes_text_frame is not None:
                notes = sld.notes_slide.notes_text_frame.text.replace("\x0b", "\n").strip() or None
        except Exception:  # noqa: BLE001
            notes = None
        s = {"n": n, "layout": sld.slide_layout.name if sld.slide_layout is not None else None, "title": title, "shapes": items, "notes": notes}
        if sld._element.get("show") == "0":
            s["hidden"] = True
        doc["slides"].append(s)
    try:  # 댓글(최신 · 옛 형식) - 읽지 못해도 나머지 가져오기는 그대로
        import pptx_comments
        for s, cms in zip(doc["slides"], pptx_comments.read(prs)):
            if cms:
                s["comments"] = cms
    except Exception as e:  # noqa: BLE001
        print(f"  ! 댓글을 읽지 못했습니다: {e}", file=sys.stderr)
    doc["images"] = {"saved": imgs.saved, "unconverted": imgs.skipped}
    return doc


def _md_cell(t):
    return t.replace("|", "\\|").replace("\n", " ")


def to_markdown(doc):
    L = [f"# {Path(doc['source']).name} - 슬라이드 {doc['count']}장", "",
         "도형 box 는 [x, y, w, h] (1280×720 기준). 그림은 images/ 아래 - 덱 image 요소의 src 에 그 경로를 쓴다.", ""]
    for s in doc["slides"]:
        head = f"## 슬라이드 {s['n']}" + (f" - {s['title']}" if s.get("title") else "") + (" (숨김)" if s.get("hidden") else "")
        L += [head, f"- 레이아웃: {s.get('layout') or '-'}"]
        for it in s["shapes"]:
            box = f" box {it['box']}" if it.get("box") else ""
            k = it["kind"]
            if k == "text":
                role = it.get("role") or it.get("name") or "글"
                L.append(f"- **{role}**" + (f" {it['pt']:g}pt" if it.get("pt") else "") + box + (f" · 도형 {it['shape']}(덱 shape 요소)" if it.get("shape") else ""))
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
        for it in s["shapes"]:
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
         and any(p["level"] == 1 and p["text"] == "둘째 수준" for i in s2["shapes"] for p in i.get("paragraphs", []))),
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
    bad = [n for n, ok in checks if not ok]
    print("selftest: " + ("모두 통과 " + str([n for n, _ in checks]) if not bad else "실패 " + str(bad)))
    return 0 if not bad else 1


CHART_MAP = {"COLUMN_CLUSTERED": "column", "COLUMN_STACKED": "stackedColumn", "COLUMN_STACKED_100": "stackedColumn", "BAR_CLUSTERED": "bar", "BAR_STACKED": "bar",
             "LINE": "line", "LINE_MARKERS": "line", "LINE_STACKED": "line", "AREA": "area", "AREA_STACKED": "area", "PIE": "pie", "PIE_EXPLODED": "pie", "DOUGHNUT": "doughnut", "DOUGHNUT_EXPLODED": "doughnut"}


def _marker_label(m):
    """단락 marker(덱 marker 종류)·start → 글 앞에 적을 번호 글자("3." 같은) - 덱의 자동 감지가 받는 꼴"""
    st, n = m.get("marker"), int(m.get("start") or 1)
    if not st:
        return ""
    if st == "①":
        return chr(0x2460 + n - 1) if 1 <= n <= 20 else f"({n})"
    a = chr(96 + n) if 1 <= n <= 26 else str(n)
    return {"1.": f"{n}.", "1)": f"{n})", "(1)": f"({n})", "a.": f"{a}.", "a)": f"{a})", "A.": f"{a.upper()}.", "A)": f"{a.upper()})"}.get(st, f"{n}.")


def to_deck(doc, deck_id, out_dir, title=None):
    """추출 결과(doc) → 덱 JSON. 글 상자는 text(글머리·수준이 있으면 bullets), 표 → table, 그림 → image(assets/import/<id>/), 차트 → chart, 프리셋 도형 → shape.
    위치·크기는 box(1280×720 기준) 그대로, 글자 크기는 pt × 4/3. 레이아웃 규칙(디자인 토큰·역할)은 세션이 뒤에 다듬는다."""
    import shutil
    import time
    img_dir = REPO / "assets" / "import" / deck_id
    slides = []
    for s in doc["slides"]:
        els = []
        n = 0

        def nid():
            nonlocal n
            n += 1
            return f"e{n:02d}"
        for it in s["shapes"]:
            k, box = it["kind"], it.get("box") or [40, 40, 400, 100]
            x, y, w, h = (int(round(v)) for v in box)
            w, h = max(8, w), max(8, h)
            if k == "text":
                ps = it.get("paragraphs") or []
                size = int(round(float(it["pt"]) * 4 / 3)) if it.get("pt") else (28 if it.get("role") in ("title", "title?") else 20)
                listy = any(p.get("level", 0) > 0 or p.get("marker") or p.get("bullet") for p in ps) and it.get("role") not in ("title", "title?") and len(ps) > 1
                if listy:
                    items = []
                    for p in ps:
                        pre = (_marker_label(p) + " ") if p.get("marker") else (f"{p['bullet']} " if p.get("bullet") else "")
                        t = pre + p["text"]
                        if p.get("level", 0) > 0 and items:
                            last = items[-1]
                            if isinstance(last, str):
                                items[-1] = last = {"text": last, "sub": []}
                            last["sub"].append(t)
                        else:
                            items.append(t)
                    els.append({"id": nid(), "type": "bullets", "x": x, "y": y, "w": w, "h": h, "items": items, "size": size, "subSize": max(11, int(size * 0.85))})
                elif it.get("shape"):
                    els.append({"id": nid(), "type": "shape", "shape": it["shape"], "x": x, "y": y, "w": w, "h": h, "text": "\n".join(p["text"] for p in ps), "size": size, "fill": "primary-container", "color": "on-primary-container"})
                else:
                    el = {"id": nid(), "type": "text", "x": x, "y": y, "w": w, "h": h, "text": "\n".join(p["text"] for p in ps), "size": size}
                    if it.get("role") in ("title", "title?"):
                        el["role"] = "title"
                        el["bold"] = True
                    if it.get("prst") == "roundRect":
                        el["fill"] = "surface-container"
                        el["radius"] = "r-m"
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
                    els.append({"id": nid(), "type": "image", "x": x, "y": y, "w": w, "h": h, "src": dst.resolve().relative_to(REPO.resolve()).as_posix()})
            elif k == "chart" and it.get("series"):
                kind = CHART_MAP.get(str(it.get("type") or "").upper(), "column")
                el = {"id": nid(), "type": "chart", "chart": kind, "x": x, "y": y, "w": w, "h": h, "categories": it.get("categories") or [], "series": [{"name": sr.get("name") or f"계열 {i + 1}", "values": sr.get("values") or []} for i, sr in enumerate(it["series"])], "size": 14}
                if it.get("title"):
                    el["title"] = it["title"]
                els.append(el)
            elif k == "shape" and (it.get("shape") or it.get("prst") in ("rect", "roundRect", "ellipse")):
                # 글자 없는 도형 - 프리셋(화살표·별…)은 shape, 사각형·둥근 사각형은 rect(radius), 타원은 ellipse. 채움·테두리·회전은 원본(_shape_style)
                if it.get("shape"):
                    el = {"id": nid(), "type": "shape", "shape": it["shape"], "x": x, "y": y, "w": w, "h": h, "text": ""}
                else:
                    el = {"id": nid(), "type": "ellipse" if it["prst"] == "ellipse" else "rect", "x": x, "y": y, "w": w, "h": h}
                    if it.get("adj"):
                        el["radius"] = round(min(0.5, it["adj"]) * min(w, h), 1)
                fill = it.get("fill")
                if fill is None and "fill" not in it and "line" not in it:
                    fill = "primary-container"  # 옛 추출 결과(채움을 읽지 않던 slides.json)
                if fill and fill != "none":
                    el["fill"] = fill
                ln = it.get("line")
                if isinstance(ln, list):
                    el["stroke"], el["strokeWidth"] = ln[0], ln[1]
                    if ln[2]:
                        el["strokeDash"] = ln[2]
                if it.get("rot"):
                    el["rot"] = it["rot"]
                els.append(el)
            elif k == "line" and it.get("pts") and isinstance(it.get("line"), list):
                (x1, y1, x2, y2), ln, hd = (int(round(v)) for v in it["pts"]), it["line"], it.get("heads") or [False, False]
                head = "both" if hd[0] and hd[1] else "start" if hd[0] else "end" if hd[1] else "none"
                el = {"id": nid(), "type": "arrow" if head != "none" else "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "color": ln[0], "width": ln[1], "head": head}
                if ln[2]:
                    el["dash"] = ln[2]
                els.append(el)
            elif k == "smartart" and it.get("texts"):
                els.append({"id": nid(), "type": "bullets", "x": x, "y": y, "w": w, "h": h, "items": list(it["texts"]), "size": 18})
        sl = {"id": f"s{s['n']:02d}", "layout": "import", "elements": els}
        if s.get("notes"):
            sl["notes"] = s["notes"]
        if s.get("comments"):  # 댓글 - 오른쪽 위가 댓글 자리와 맞는 요소에 다시 단다(내보낸 덱을 다시 읽으면 같은 요소)
            import pptx_comments
            sl["comments"] = pptx_comments.to_threads(s["comments"], {e["id"]: pptx_comments.el_box(e) for e in els}, sl["id"])
        if s.get("hidden"):
            sl["hidden"] = True
        slides.append(sl)
    return {"id": deck_id, "title": title or Path(doc["source"]).stem, "part": "day1", "version": 1, "updated": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "source": {"pptx": doc["source"], "importedAt": time.strftime("%Y-%m-%dT%H:%M:%S"), "note": "import_pptx --deck 로 변환 - 위치·크기·글·표·그림·차트는 원본, 색·글꼴은 템플릿 기본"}, "slides": slides}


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
            print(json.dumps({"ok": True, "deck": a.deck, "path": _rel(dst), "slides": len(deck["slides"]), "elements": nel}, ensure_ascii=False))
        else:
            print(f"덱: {_rel(dst)} (슬라이드 {len(deck['slides'])}장 · 요소 {nel}개) - 편집기에서 열어 다듬거나 세션에 '레이아웃 고치기'를 요청한다. 색·글꼴은 템플릿 기본값")


if __name__ == "__main__":
    main()
