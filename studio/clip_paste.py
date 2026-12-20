#!/usr/bin/env python3
"""PowerPoint 에서 복사한 도형(클립보드 "Art::GVML ClipFormat") → 슬라이드 요소 - 편집기 붙여넣기의 반대 방향(clip_native.py 는 슬라이드 → PowerPoint).

왜: PowerPoint 가 도형을 복사하면 클립보드에 그림(PNG · SVG · 메타파일)과 자기 형식(Art::GVML - OPC zip 안 <lc:lockedCanvas>)만 올리고
HTML · 글은 올리지 않는다. 브라우저는 그 고유 형식을 읽을 수 없어 붙여넣기가 그림이 된다 - 서버(이 PC)가 클립보드에서 그 형식을 읽어 요소로 바꿔 준다.

'이 PC 의 사용자가 지금 붙여넣는 것인가'는 브라우저가 붙여넣기에서 받은 그림(또는 글)의 해시가 이 PC 클립보드의 그것과 같은지로 가른다(proof_ok) -
다른 기기에서 편집하는 사람은 이 PC 클립보드의 내용을 모르므로 같은 해시를 낼 수 없다(서버 PC 의 클립보드를 남에게 내주지 않는다).
Chromium 은 붙여넣기 이벤트의 image/png 로 클립보드의 "PNG" 형식을 그대로 넘긴다(다시 굽지 않음) - 같은 바이트. 끝의 IEND 뒤 군더더기(GlobalSize 올림)는 양쪽 다 잘라 비교한다.

변환 규칙은 export_pptx 의 반대다(px = EMU / 9525 · 글자 px = pt / 0.75 · 줄 간격 = spcPts / 글자 pt):
  a:sp  prstGeom rect · roundRect → rect(radius) · ellipse → ellipse · 그 밖 프리셋(PRST_TO_SHAPE) → shape · 채움 · 테두리 없는 글 = text
  a:cxnSp(·선 프리셋) → line / arrow(headEnd = 시작 · tailEnd = 끝 머리) · a:pic → image(그림은 media 로 돌려줘 서버가 작업 공간에 저장)
  a:grpSp → group(자식은 묶음 상자 기준 · 묶음 안 묶음은 펼침) · 표(graphicFrame a:tbl) → table-obj · 차트(c:chart → 차트 부품의 저장된 값) → chart · 그 밖은 뺀다(skipped).
테마 색(schemeClr)은 같이 온 clipboard/theme/theme1.xml 로 풀고 lumMod · lumOff · tint · shade · alpha 를 적용한다.
표준 라이브러리만 쓴다(서버 프로세스 안에서 부른다).

    python clip_paste.py <gvml.zip>     # 변환 결과 JSON(시험 · 점검용 - 그림은 이름과 크기만)
"""
import colorsys, hashlib, io, json, math, os, posixpath, re, struct, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from markup_esc import mark_edges, mark_esc, mark_italic, mark_join, mark_wrap  # noqa: E402 - 표기 막기 규칙(common 을 들이지 않는다 - 서버가 쓴다)

FORMAT_SHAPES = "Art::GVML ClipFormat"
FORMAT_TABLE = "Art::Table ClipFormat"   # 표 하나만 복사했을 때 - a:graphic 아래 a:tbl(자리 없음)
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
LC = "{http://schemas.openxmlformats.org/drawingml/2006/lockedCanvas}"
PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
PX = 9525
MAX_UNZIP = 60 * 1024 * 1024   # 풀어 쓰는 크기 상한(그림 포함) - 압축 폭탄 막기
MAX_ELS = 400
PRST_TO_SHAPE = {  # import_pptx.PRST_TO_SHAPE 와 같은 표(render.js SHAPES / export_pptx SHAPE_PRESETS 의 반대) - 서버가 python-pptx 를 들이지 않게 여기 따로 둔다
    "triangle": "triangle", "rtTriangle": "rtTriangle", "diamond": "diamond", "parallelogram": "parallelogram", "trapezoid": "trapezoid", "pentagon": "pentagon",
    "hexagon": "hexagon", "octagon": "octagon", "rightArrow": "rightArrow", "leftArrow": "leftArrow", "upArrow": "upArrow", "downArrow": "downArrow",
    "leftRightArrow": "leftRightArrow", "chevron": "chevron", "homePlate": "homePlate", "star5": "star5", "plus": "plus",
    "wedgeRectCallout": "callout", "wedgeRoundRectCallout": "roundCallout", "can": "can", "cube": "cube",
    "flowChartProcess": "flowChartProcess", "flowChartDecision": "flowChartDecision", "flowChartDocument": "flowChartDocument", "flowChartInputOutput": "flowChartInputOutput",
}
# 프리셋 기하 도형 43종 - 덱 이름 = prst 그대로(common.PRESET_GEOM 의 키와 같다 - common 을 들이지 않아 이름만 따로 적는다)
PRST_TO_SHAPE.update({k: k for k in (
    "upDownArrow bentArrow uturnArrow stripedRightArrow notchedRightArrow rightArrowCallout flowChartTerminator flowChartMultidocument flowChartPredefinedProcess "
    "flowChartManualInput flowChartPreparation flowChartConnector flowChartOffpageConnector flowChartOnlineStorage flowChartMagneticDisk flowChartDelay flowChartMerge "
    "flowChartCollate wedgeEllipseCallout cloudCallout borderCallout1 star4 star6 star8 star16 irregularSeal1 ribbon2 wave frame donut noSmoking heart lightningBolt "
    "moon cloud arc pie chord mathPlus mathMinus mathMultiply mathDivide mathEqual").split()})
LINE_PRST = ("line", "straightConnector1", "bentConnector2", "bentConnector3", "curvedConnector3")
ALIGN = {"l": "left", "ctr": "center", "r": "right", "just": "left", "dist": "center"}
VALIGN = {"t": "top", "ctr": "middle", "b": "bottom"}
IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}


# ---------------------------------------------------------------- 이 PC 의 붙여넣기인가
def png_core(data):
    """PNG 바이트를 IEND 조각 끝까지 자른다(클립보드 메모리 크기 올림으로 붙는 군더더기를 뺀다). PNG 가 아니면 그대로."""
    if not data or data[:8] != b"\x89PNG\r\n\x1a\n":
        return data or b""
    i = 8
    while i + 8 <= len(data):
        n = struct.unpack(">I", data[i:i + 4])[0]
        t = data[i + 4:i + 8]
        i += 12 + n
        if t == b"IEND":
            return data[:i]
    return data


def norm_text(t):
    return (t or "").replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def proof_ok(clip, png_sha=None, text_sha=None):
    """브라우저가 붙여넣기에서 받은 그림 · 글의 해시가 이 PC 클립보드의 것과 같은가. 글은 4글자 이상일 때만 증거로 친다(짧은 글은 짐작할 수 있다)."""
    if png_sha and clip.get("PNG") and sha(png_core(clip["PNG"])) == png_sha:
        return True
    t = clip.get("text")
    if text_sha and t is not None and len(norm_text(t).strip()) >= 4 and sha(norm_text(t).encode("utf-8")) == text_sha:
        return True
    return False


EXTRA_FORMATS = {"HTML": "HTML Format", "XLS": "XML Spreadsheet", "XLSN": "NexaSlide XML Spreadsheet"}  # 필요할 때만 더 읽는 형식(Word 의 그림 주소 확인 · Excel 의 수식 · 우리 시트가 Excel 몫이 아니게 실은 XML)
WORD_IMG_EXT = (".png", ".jpg", ".jpeg", ".gif")
WORD_IMG_MAX = 20 * 1024 * 1024


def _temp_roots():
    """OS 임시 폴더 후보(서버가 다른 TEMP 로 떠도 사용자 임시 폴더를 찾게) - 읽기 확인용, 만들지 않는다."""
    import tempfile
    out = []
    for d in (tempfile.gettempdir(), os.environ.get("TEMP"), os.environ.get("TMP"),
              os.path.join(os.environ.get("LOCALAPPDATA") or "", "Temp") if os.environ.get("LOCALAPPDATA") else None):
        if d:
            try:
                p = Path(d).resolve()
            except OSError:
                continue
            if p not in out:
                out.append(p)
    return out


def word_image(url, html):
    """Word 가 클립보드 HTML 에 적은 그림 주소(file:///C:/…/Temp/msohtmlclip1/01/clip_image001.png) → (바이트, 확장자) 또는 None.
    이 PC 클립보드 HTML(html)에 그 주소가 그대로 있고, OS 임시 폴더 아래 msohtmlclip* 폴더의 그림(png·jpg·gif · 20MB 이하)일 때만 - 그 밖의 파일은 읽지 않는다."""
    import urllib.parse
    if not isinstance(url, str) or not url.lower().startswith("file:") or not html:
        return None
    raw = urllib.parse.unquote(url)
    if url not in html and raw not in html:
        return None
    path = urllib.parse.unquote(urllib.parse.urlparse(url).path or "")
    if re.match(r"^/[A-Za-z]:", path):
        path = path[1:]
    try:
        p = Path(path).resolve()
    except (OSError, ValueError):
        return None
    if p.suffix.lower() not in WORD_IMG_EXT:
        return None
    ok = False
    for root in _temp_roots():
        try:
            rel = p.relative_to(root)
        except ValueError:
            continue
        if len(rel.parts) >= 2 and rel.parts[0].lower().startswith("msohtmlclip"):
            ok = True
            break
    if not ok or not p.is_file() or p.stat().st_size > WORD_IMG_MAX:
        return None
    return p.read_bytes(), (".jpg" if p.suffix.lower() == ".jpeg" else p.suffix.lower())


SS = "urn:schemas-microsoft-com:office:spreadsheet"
XLS_MAX = 40 * 1024 * 1024


def xls_formulas(data):
    """Excel 이 복사할 때 올리는 XML Spreadsheet → {"formulas": [[행, 열, "=R1C1 수식"], …], "texts": [[행, 열, 글], …], "rows": n, "cols": n}.
    texts = Excel 이 글로 가진 칸(ss:Type="String") - HTML 에는 글 칸 표시가 없을 때가 많아 '2026-03-27' · '1' 같은 글 칸이 날짜 · 숫자로 바뀌는 것을 막는다.
    행·열은 복사한 범위의 왼쪽 위 기준 0부터(ss:Index · MergeAcross 를 따라 센다). 수식은 R1C1 그대로 - 붙일 자리를 아는 화면이 A1 로 바꾼다.
    HTML 에는 수식이 없어(계산값만) 이 형식에서 수식만 가져온다. DOCTYPE · ENTITY 는 거절."""
    if not data or len(data) > XLS_MAX:
        raise ValueError("크기")
    b = data.split(b"\x00", 1)[0]
    if b"<!DOCTYPE" in b[:4096] or b"<!ENTITY" in b:
        raise ValueError("DOCTYPE")
    root = ET.fromstring(b)
    q = lambda n: f"{{{SS}}}{n}"  # noqa: E731
    ws = root.find(q("Worksheet"))
    tb = ws.find(q("Table")) if ws is not None else None
    if tb is None:
        raise ValueError("표 없음")
    out, texts, r, maxc = [], [], -1, 0
    for row in tb.findall(q("Row")):
        ri = row.get(q("Index"))
        r = int(ri) - 1 if ri and ri.isdigit() else r + 1
        c = -1
        for cell in row.findall(q("Cell")):
            ci = cell.get(q("Index"))
            c = int(ci) - 1 if ci and ci.isdigit() else c + 1
            f = cell.get(q("Formula"))
            if f and f.startswith("=") and len(f) < 8192:
                out.append([r, c, f])
            d = cell.find(q("Data"))
            if not f and d is not None and d.get(q("Type")) == "String" and len(texts) < 100000:
                t = "".join(d.itertext())
                if t.strip() and len(t) < 8192:
                    texts.append([r, c, t])
            span = cell.get(q("MergeAcross"))
            last = c + (int(span) if span and span.isdigit() else 0)
            maxc = max(maxc, last + 1)
            c = last
        if len(out) > 100000:
            raise ValueError("수식이 너무 많다")
    return {"formulas": out, "texts": texts, "rows": r + 1, "cols": maxc}


def clipboard_read(tries=12, extra=()):
    """이 PC 클립보드에서 필요한 형식만 읽는다(읽기만) → {"GVML": bytes?, "PNG": bytes?, "text": str?, "formats": n} 또는 None(Windows 아님 · 잠김).
    extra = ("HTML", "XLS") 중 더 읽을 것 - HTML 은 CF_HTML 바이트(UTF-8), XLS 는 Excel 의 XML Spreadsheet 바이트."""
    if os.name != "nt":
        return None
    import ctypes, time
    from ctypes import wintypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]; u.RegisterClipboardFormatW.restype = wintypes.UINT
    u.OpenClipboard.argtypes = [wintypes.HWND]; u.OpenClipboard.restype = wintypes.BOOL
    u.GetClipboardData.argtypes = [wintypes.UINT]; u.GetClipboardData.restype = wintypes.HANDLE
    u.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]; u.IsClipboardFormatAvailable.restype = wintypes.BOOL
    u.CountClipboardFormats.restype = ctypes.c_int
    k.GlobalLock.argtypes = [wintypes.HGLOBAL]; k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    k.GlobalSize.argtypes = [wintypes.HGLOBAL]; k.GlobalSize.restype = ctypes.c_size_t
    want = {"GVML": u.RegisterClipboardFormatW(FORMAT_SHAPES), "TABLE": u.RegisterClipboardFormatW(FORMAT_TABLE), "PNG": u.RegisterClipboardFormatW("PNG"), "text": 13}
    for name in extra or ():
        if name in EXTRA_FORMATS:
            want[name] = u.RegisterClipboardFormatW(EXTRA_FORMATS[name])
    for _ in range(tries):
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return None
    out = {}
    try:
        out["formats"] = u.CountClipboardFormats()
        for key, fmt in want.items():
            if not fmt or not u.IsClipboardFormatAvailable(fmt):
                continue
            h = u.GetClipboardData(fmt)
            p = k.GlobalLock(h) if h else None
            if not p:
                continue
            try:
                n = k.GlobalSize(h)
                if n > 80 * 1024 * 1024:
                    continue
                b = ctypes.string_at(p, n)
            finally:
                k.GlobalUnlock(h)
            if key == "text":
                s = b.decode("utf-16-le", "replace")
                out[key] = s.split("\x00", 1)[0]
            else:
                out[key] = b
    finally:
        u.CloseClipboard()
    return out


# ---------------------------------------------------------------- 색
def _hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(v)))) for v in rgb)


def _rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


SYS_DEFAULT = {"windowText": "000000", "window": "FFFFFF"}
PRESET = {"black": "000000", "white": "FFFFFF", "red": "FF0000", "green": "008000", "blue": "0000FF", "yellow": "FFFF00", "gray": "808080"}


class Theme:
    """clipboard/theme/theme1.xml 의 색 체계 + clrMap(tx1 → dk1 …)."""

    def __init__(self, xml_bytes):
        self.scheme, self.map = {}, {"tx1": "dk1", "bg1": "lt1", "tx2": "dk2", "bg2": "lt2"}
        if not xml_bytes:
            return
        try:
            root = _xml(xml_bytes)
        except ValueError:
            return
        cs = root.find(f".//{A}clrScheme")
        if cs is not None:
            for c in cs:
                name = c.tag.replace(A, "")
                v = None
                for x in c:
                    if x.tag == f"{A}srgbClr":
                        v = x.get("val")
                    elif x.tag == f"{A}sysClr":
                        v = x.get("lastClr") or SYS_DEFAULT.get(x.get("val"), "000000")
                if v:
                    self.scheme[name] = v.upper()
        cm = root.find(f".//{A}clrMap")
        if cm is not None:
            self.map.update({k: v for k, v in cm.attrib.items()})

    def color(self, node, ph=None):
        """색 노드(srgbClr · schemeClr · sysClr · prstClr · scrgbClr) → ("#RRGGBB", 불투명도 0~1) 또는 None."""
        if node is None:
            return None
        tag = node.tag.replace(A, "")
        if tag == "srgbClr":
            base = node.get("val") or "000000"
        elif tag == "schemeClr":
            v = node.get("val")
            if v == "phClr":
                return ph
            base = self.scheme.get(self.map.get(v, v)) or self.scheme.get(v) or "000000"
        elif tag == "sysClr":
            base = node.get("lastClr") or SYS_DEFAULT.get(node.get("val"), "000000")
        elif tag == "prstClr":
            base = PRESET.get(node.get("val"), "000000")
        elif tag == "scrgbClr":
            base = "%02X%02X%02X" % tuple(int(round(min(100000, int(node.get(k) or 0)) / 100000 * 255)) for k in ("r", "g", "b"))
        else:
            return None
        rgb, alpha = _rgb(base), 1.0
        h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
        hls = False
        for m in node:
            t, val = m.tag.replace(A, ""), int(m.get("val") or 0) / 100000
            if t == "alpha":
                alpha = val
            elif t == "lumMod":
                if not hls:
                    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb)); hls = True
                l = l * val
            elif t == "lumOff":
                if not hls:
                    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb)); hls = True
                l = l + val
            else:
                if hls:
                    rgb = [v * 255 for v in colorsys.hls_to_rgb(h, max(0, min(1, l)), s)]; hls = False
                if t == "tint":
                    rgb = [v + (255 - v) * (1 - val) for v in rgb]
                elif t == "shade":
                    rgb = [v * val for v in rgb]
        if hls:
            rgb = [v * 255 for v in colorsys.hls_to_rgb(h, max(0, min(1, l)), s)]
        return (_hex(rgb), max(0.0, min(1.0, alpha)))


def _cstr(c):
    """("#RRGGBB", 불투명도) → 덱 색 문자열(#RRGGBB 또는 #RRGGBBAA)."""
    if not c:
        return None
    hx, a = c
    return hx if a >= 0.999 else hx + "%02X" % int(round(a * 255))


def _color_child(node):
    if node is None:
        return None
    for c in node:
        if c.tag.replace(A, "") in ("srgbClr", "schemeClr", "sysClr", "prstClr", "scrgbClr"):
            return c
    return None


# ---------------------------------------------------------------- XML
def _xml(b):
    if b"<!DOCTYPE" in b[:2048] or b"<!ENTITY" in b:   # 외부 · 확장 엔티티를 들이지 않는다
        raise ValueError("DOCTYPE")
    try:
        return ET.fromstring(b)
    except ET.ParseError as e:
        raise ValueError(str(e))


def _i(v, d=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return d


def _px(emu):
    return round(_i(emu) / PX, 2)


class _Xf:
    """묶음 안 좌표 → 바깥 좌표(EMU). x' = ox + (x - cx) * sx."""

    def __init__(self, ox=0, oy=0, cx=0, cy=0, sx=1.0, sy=1.0):
        self.ox, self.oy, self.cx, self.cy, self.sx, self.sy = ox, oy, cx, cy, sx, sy

    def pt(self, x, y):
        return self.ox + (x - self.cx) * self.sx, self.oy + (y - self.cy) * self.sy

    def child(self, xfrm):
        if xfrm is None:
            return self
        off, ext, cho, che = (xfrm.find(f"{A}{t}") for t in ("off", "ext", "chOff", "chExt"))
        if off is None or ext is None:
            return self
        ox, oy = self.pt(_i(off.get("x")), _i(off.get("y")))
        cx, cy = (_i(cho.get("x")), _i(cho.get("y"))) if cho is not None else (_i(off.get("x")), _i(off.get("y")))
        cw = _i(che.get("cx")) if che is not None and _i(che.get("cx")) else _i(ext.get("cx"))
        ch = _i(che.get("cy")) if che is not None and _i(che.get("cy")) else _i(ext.get("cy"))
        return _Xf(ox, oy, cx, cy, _i(ext.get("cx")) / cw * self.sx if cw else self.sx, _i(ext.get("cy")) / ch * self.sy if ch else self.sy)


def _box(xfrm, xf):
    """도형 xfrm → (x, y, w, h) px(바깥 좌표) · rot(도) · flipH · flipV."""
    if xfrm is None:
        return None
    off, ext = xfrm.find(f"{A}off"), xfrm.find(f"{A}ext")
    if off is None or ext is None:
        return None
    x, y = xf.pt(_i(off.get("x")), _i(off.get("y")))
    w, h = _i(ext.get("cx")) * xf.sx, _i(ext.get("cy")) * xf.sy
    return {"x": round(x / PX, 2), "y": round(y / PX, 2), "w": round(w / PX, 2), "h": round(h / PX, 2),
            "rot": _i(xfrm.get("rot")) / 60000, "flipH": xfrm.get("flipH") in ("1", "true"), "flipV": xfrm.get("flipV") in ("1", "true")}


# ---------------------------------------------------------------- 채움 · 선
def _fill(sppr, style, th):
    """spPr 의 채움 → 덱 fill(색 · #RRGGBBAA · 그라데이션) | None(채우지 않음). spPr 에 채움이 없으면 style 의 fillRef."""
    if sppr is not None:
        if sppr.find(f"{A}noFill") is not None:
            return None
        sf = sppr.find(f"{A}solidFill")
        if sf is not None:
            return _cstr(th.color(_color_child(sf)))
        gf = sppr.find(f"{A}gradFill")
        if gf is not None:
            stops = []
            for g in gf.iter(f"{A}gs"):
                c = th.color(_color_child(g))
                if c:
                    stops.append([round(_i(g.get("pos")) / 100000, 4), c[0]] + ([round(c[1], 3)] if c[1] < 0.999 else []))
            lin = gf.find(f"{A}lin")
            if len(stops) >= 2:
                return {"gradient": {"angle": round(_i(lin.get("ang")) / 60000, 2) if lin is not None else 90, "stops": stops}}
            return stops[0][1] if stops else None
        if sppr.find(f"{A}blipFill") is not None or sppr.find(f"{A}pattFill") is not None:
            return None
    if style is not None:
        fr = style.find(f"{A}fillRef")
        if fr is not None and _i(fr.get("idx")) > 0:
            return _cstr(th.color(_color_child(fr)))
    return None


def _line(ln, style, th, shape=True):
    """a:ln → {color, width(px), dash} | None(선 없음). spPr 에 ln 이 없으면 style 의 lnRef(기본 0.75pt)."""
    col, width, dash = None, None, None
    if ln is not None:
        if ln.find(f"{A}noFill") is not None:
            return None
        sf = ln.find(f"{A}solidFill")
        if sf is not None:
            col = _cstr(th.color(_color_child(sf)))
        gf = ln.find(f"{A}gradFill")
        if col is None and gf is not None:
            g = gf.find(f".//{A}gs")
            col = _cstr(th.color(_color_child(g))) if g is not None else None
        if ln.get("w"):
            width = _i(ln.get("w")) / PX
        pd = ln.find(f"{A}prstDash")
        if pd is not None and pd.get("val") not in (None, "solid"):
            dash = "dot" if "Dot" in pd.get("val") or pd.get("val") == "dot" else "dash"
    if col is None and style is not None:
        lr = style.find(f"{A}lnRef")
        if lr is not None and _i(lr.get("idx")) > 0:
            col = _cstr(th.color(_color_child(lr)))
    if col is None:
        return None
    return {"color": col, "width": round(width if width is not None else 12700 / PX, 2), "dash": dash}


def _shadow(sppr):
    sh = sppr.find(f"{A}effectLst/{A}outerShdw") if sppr is not None else None
    if sh is None:
        return None
    dist, ang = _i(sh.get("dist")) / PX, _i(sh.get("dir")) / 60000
    c = _color_child(sh)
    o = {"blur": round(_i(sh.get("blurRad")) / PX, 1), "dx": round(dist * math.cos(math.radians(ang)), 1), "dy": round(dist * math.sin(math.radians(ang)), 1)}
    if c is not None and c.tag == f"{A}srgbClr":
        o["color"] = "#" + (c.get("val") or "000000").upper()
        al = c.find(f"{A}alpha")
        if al is not None:
            o["alpha"] = round(_i(al.get("val")) / 100000, 2)
    return o


# ---------------------------------------------------------------- 글
def raw_text(t):
    """밖에서 온 글을 덱 서식 표기로 읽히지 않게 - markup_esc.mark_esc(studio.js rawText · Render.markEsc 와 같은 규칙 · PG-183)."""
    return mark_esc(t or "")


def _mark_run(t, ital, u, b, strike, color):
    """글 조각 하나 → 슬라이드 글 표기(u 밑줄 · ital 기울임 · b 굵게 · strike 취소선 · color 글자색 | None) - 글은 먼저 막고(raw_text) 앞뒤 빈칸은 표기 밖에 둔다.
    빈칸은 str.strip 이 아니라 mark_edges 로 뗀다 - strip 은 별 뒤 막음 글자(U+200A)도 떼어 `**a***` 처럼 표기가 깨졌다(PG-183).
    기울임은 양쪽에 U+200B(앞뒤 글자가 낱말 글자 · 별이어도 읽히게) · 감싸기는 안 글이 닫는 표기 첫 글자로 끝나면 U+200B(render.js markItalic · markWrap 과 같다)."""
    lead, core, trail = mark_edges(raw_text(t))
    if not core:
        return lead + trail
    if u:
        core = mark_wrap("__", core, "__")
    if ital:
        it = mark_italic(core)
        core = it if it is not None else core
    if b:
        core = mark_wrap("**", core, "**")
    if strike:
        core = mark_wrap("~~", core, "~~")
    if color:
        core = mark_wrap(f"[[{color}|", core, "]]")
    return lead + core + trail


def _defrpr(txbody):
    """lstStyle 의 1수준 기본 글자 속성(크기 · 색 · 굵게) - run 에 없을 때 쓴다."""
    return txbody.find(f"{A}lstStyle/{A}lvl1pPr/{A}defRPr")


_FACE_BAD = re.compile(r"['\"\\;{}<>\x00-\x1f\x7f]")


def face_name(v):
    """run 의 글꼴 이름(a:latin · a:ea typeface) → 덱 face 로 쓸 이름 | "" - 테마 참조(+mn-lt · +mj-ea 처럼 + 로 시작)는 이름이 아니라 버린다(덱 글꼴).
    정리 규칙은 common.font_face · render.js fontFace 와 같다(앞뒤 빈칸을 뗀 뒤 1~64자 · 따옴표 · 역슬래시 · ;{}<> · 제어 문자 금지) - 서버가 common 을 들이지 않게 여기 따로 둔다."""
    if not isinstance(v, str) or _FACE_BAD.search(v):
        return ""
    s = v.strip(" \u00a0\u3000")
    return s if 1 <= len(s) <= 64 and not s.startswith("+") else ""


def _text(txbody, th, font_ref=None, face=False):
    """txBody → {text(인라인 표기), size, color, bold, italic, align, valign, pad, wrap, lineHeight} 또는 None(글 없음).
    face=True(골라 붙여넣기의 '원본 글꼴 유지')면 face = 글자 수가 가장 많은 run 의 글꼴 이름(a:latin, 없으면 a:ea · 테마 참조는 뺀다)도."""
    if txbody is None:
        return None
    bp = txbody.find(f"{A}bodyPr")
    dflt = _defrpr(txbody)
    paras, runs_all = [], []
    for p in txbody.findall(f"{A}p"):
        rs = []
        for r in p:
            t = r.tag.replace(A, "")
            if t == "r":
                rp = r.find(f"{A}rPr")
                rs.append((r.findtext(f"{A}t") or "", rp))
            elif t == "br":
                rs.append(("\n", None))
            elif t == "fld":
                rs.append((r.findtext(f"{A}t") or "", r.find(f"{A}rPr")))
        paras.append((p, rs))
        runs_all += [x for x in rs if x[0] and x[0] != "\n"]
    if not any(t.strip() for t, _ in runs_all):
        return None

    def rattr(rp, key):
        v = rp.get(key) if rp is not None else None
        if v is None and dflt is not None:
            v = dflt.get(key)
        return v

    def rcolor(rp):
        sf = rp.find(f"{A}solidFill") if rp is not None else None
        if sf is None and dflt is not None:
            sf = dflt.find(f"{A}solidFill")
        c = th.color(_color_child(sf)) if sf is not None else None
        if c is None and font_ref is not None:
            c = th.color(_color_child(font_ref))
        return _cstr(c) if c else None

    sizes = [_i(rattr(rp, "sz")) for t, rp in runs_all if rattr(rp, "sz")]
    weighted = {}
    for (t, rp) in runs_all:
        s = _i(rattr(rp, "sz"))
        if s:
            weighted[s] = weighted.get(s, 0) + len(t)
    size_h = max(weighted, key=weighted.get) if weighted else (sizes[0] if sizes else 1800)
    cw = {}
    for t, rp in runs_all:
        c = rcolor(rp)
        if c:
            cw[c] = cw.get(c, 0) + len(t)
    base_color = max(cw, key=cw.get) if cw else None
    bold_all = all(rattr(rp, "b") in ("1", "true") for t, rp in runs_all if t.strip())
    lines, align, lnh = [], None, None
    for p, rs in paras:
        ppr = p.find(f"{A}pPr")
        if align is None and ppr is not None and ppr.get("algn"):
            align = ALIGN.get(ppr.get("algn"))
        if lnh is None and ppr is not None:
            sp = ppr.find(f"{A}lnSpc/{A}spcPts")
            pc = ppr.find(f"{A}lnSpc/{A}spcPct")
            if sp is not None and size_h:
                lnh = round(_i(sp.get("val")) / size_h, 3)
            elif pc is not None:
                lnh = round(_i(pc.get("val")) / 100000 * 1.2, 3)
        out = []
        for t, rp in rs:
            if t == "\n":
                out.append("\n")
                continue
            if not t:
                continue
            ital, c = rattr(rp, "i") in ("1", "true"), rcolor(rp)
            flags = (rattr(rp, "u") not in (None, "none"), rattr(rp, "b") in ("1", "true") and not bold_all,
                     rattr(rp, "strike") not in (None, "noStrike"), c if c and base_color and c != base_color else None)
            # 기울임 표기의 안 글에는 별을 둘 수 없다 - 별 글자만 기울임 없이 나눈다(NexaText.toMarkup 과 같은 규칙 · PG-183)
            for piece in (re.split(r"(\*+)", t) if ital and "*" in t else [t]):
                if piece:
                    out.append(_mark_run(piece, ital and piece[0] != "*", *flags))
        lines.append(mark_join(out))   # 조각 경계의 표기 글자가 붙어 잘못 읽히지 않게 U+200B(render.js markJoin)
    o = {"text": "\n".join(lines).rstrip("\n"), "size": round(size_h / 100 / 0.75, 1)}
    if face:
        def rface(rp):   # run → 이름 | ""(테마 참조 · 글꼴 없음 = 덱 글꼴). run 의 latin → ea → lstStyle 기본의 latin → ea 순서로 처음 있는 것
            for src in (rp, dflt):
                for k in ("latin", "ea"):
                    f = src.find(f"{A}{k}") if src is not None else None
                    if f is not None and f.get("typeface"):
                        return face_name(f.get("typeface"))
            return ""
        fw = {}
        for t, rp in runs_all:
            nm = rface(rp)
            fw[nm] = fw.get(nm, 0) + len(t)
        best = max(fw, key=fw.get) if fw else ""
        if best:   # 덱 글꼴(테마 참조)인 글자가 가장 많으면 face 없음
            o["face"] = best
    if base_color:
        o["color"] = base_color
    if bold_all:
        o["bold"] = True
    o["align"] = align or "left"
    if bp is not None:
        o["valign"] = VALIGN.get(bp.get("anchor") or "t", "top")
        ins = [bp.get(k) for k in ("tIns", "rIns", "bIns", "lIns")]
        dflt_ins = (45720, 91440, 45720, 91440)
        o["pad"] = [round((_i(v) if v is not None else d) / PX, 1) for v, d in zip(ins, dflt_ins)]
        o["wrap"] = bp.get("wrap") != "none"
    else:
        o["valign"], o["pad"], o["wrap"] = "top", [4.8, 9.6, 4.8, 9.6], True
    if lnh:
        o["lineHeight"] = lnh
    return o


# ---------------------------------------------------------------- 도형 → 요소
class _Ctx:
    def __init__(self, z, rels, th):
        self.z, self.rels, self.th = z, rels, th
        self.media, self.skipped, self.n = {}, [], 0

    def blob(self, rid):
        tgt = self.rels.get(rid)
        if not tgt:
            return None, None
        name = posixpath.normpath(posixpath.join("clipboard/drawings", tgt))
        ext = posixpath.splitext(name)[1].lower()
        try:
            data = self.z.read(name)
        except KeyError:
            return None, None
        return data, ext


def _sp(node, xf, ctx):
    """a:sp → 요소 하나(또는 None)."""
    sppr = node.find(f"{A}spPr")
    style = node.find(f"{A}style")
    b = _box(sppr.find(f"{A}xfrm") if sppr is not None else None, xf)
    if not b:
        return None
    geom = sppr.find(f"{A}prstGeom")
    prst = geom.get("prst") if geom is not None else ("custGeom" if sppr.find(f"{A}custGeom") is not None else "rect")
    if prst in LINE_PRST:
        return _cxn(node, xf, ctx)
    fill = _fill(sppr, style, ctx.th)
    ln = _line(sppr.find(f"{A}ln"), style, ctx.th)
    if prst == "custGeom" and fill is None and ln is not None:   # 채움 없는 자유형 = 꺾은선(덱 curve - export_pptx.do_curve 의 반대)
        cv = _curve(sppr, b, ln)
        if cv is not None:
            return cv
    tx = node.find(f"{A}txSp/{A}txBody")
    if tx is None:
        tx = node.find(f"{A}txBody")
    fref = style.find(f"{A}fontRef") if style is not None else None
    t = _text(tx, ctx.th, fref, ctx.face)
    el = {"x": b["x"], "y": b["y"], "w": b["w"], "h": b["h"]}
    if prst in ("rect", "roundRect", "snip1Rect", "round1Rect", "round2SameRect", "flowChartAlternateProcess") or prst not in PRST_TO_SHAPE and prst != "ellipse":
        el["type"] = "rect"
        if prst == "roundRect":
            gd = geom.find(f"{A}avLst/{A}gd") if geom is not None else None
            adj = _i((gd.get("fmla") or "val 16667").split()[-1], 16667) if gd is not None else 16667
            el["radius"] = round(min(b["w"], b["h"]) * adj / 100000, 1)
        if prst not in ("rect", "roundRect"):
            ctx.skipped.append(f"모양 {prst} → 사각형")
    elif prst == "ellipse":
        el["type"] = "ellipse"
    else:
        el["type"], el["shape"] = "shape", PRST_TO_SHAPE[prst]
    if el["type"] == "rect" and fill is None and ln is None and not el.get("radius"):
        el["type"] = "text"   # 채움 · 테두리 없는 상자 = 글 상자
        if t is None:
            return None    # 보이지 않는 빈 상자
    if fill is not None:
        el["fill"] = fill
    if ln is not None:
        el["stroke"] = ln["color"]
        el["strokeWidth"] = ln["width"]
        if ln["dash"]:
            el["strokeDash"] = ln["dash"]
    if t is not None:
        el.update(t)
        if el["type"] == "ellipse" and "pad" in el:   # export_pptx.text_pad 의 반대 - 도형 글 영역이 안으로 들어간 만큼 더한다
            ix, iy = b["w"] * 0.14645, b["h"] * 0.14645
            p = el["pad"]
            el["pad"] = [round(p[0] + iy, 1), round(p[1] + ix, 1), round(p[2] + iy, 1), round(p[3] + ix, 1)]
        elif el.get("radius"):
            i2 = 0.29289 * el["radius"]
            el["pad"] = [round(v + i2, 1) for v in el["pad"]]
        if el["type"] in ("rect", "ellipse", "shape") and "lineHeight" not in el:
            el["lineHeight"] = 1.2
    for k in ("rot", "flipH", "flipV"):
        if b[k]:
            el[k] = round(b[k], 2) if k == "rot" else True
    sh = _shadow(sppr)
    if sh:
        el["shadow"] = sh
    return el


def _curve(sppr, b, ln):
    """custGeom 의 경로 하나(moveTo · lnTo · 베지어는 8점으로 나눔) → curve {points(상자 기준 px), color, width, head}. 경로가 둘 이상이거나 닫혔으면 None."""
    paths = sppr.findall(f"{A}custGeom/{A}pathLst/{A}path")
    if len(paths) != 1 or b["rot"]:
        return None
    p = paths[0]
    pw, ph = _i(p.get("w")) or b["w"] * PX, _i(p.get("h")) or b["h"] * PX
    sx, sy = b["w"] / pw if pw else 0, b["h"] / ph if ph else 0
    pts = []
    for seg in p:
        t = seg.tag.replace(A, "")
        q = [(_i(c.get("x")) * sx, _i(c.get("y")) * sy) for c in seg.findall(f"{A}pt")]
        if t in ("moveTo", "lnTo") and q:
            if t == "moveTo" and pts:
                return None
            pts.append(q[0])
        elif t in ("cubicBezTo", "quadBezTo") and q and pts:
            p0 = pts[-1]
            for k in range(1, 9):
                u = k / 8
                if t == "cubicBezTo" and len(q) == 3:
                    x = (1 - u) ** 3 * p0[0] + 3 * (1 - u) ** 2 * u * q[0][0] + 3 * (1 - u) * u * u * q[1][0] + u ** 3 * q[2][0]
                    y = (1 - u) ** 3 * p0[1] + 3 * (1 - u) ** 2 * u * q[0][1] + 3 * (1 - u) * u * u * q[1][1] + u ** 3 * q[2][1]
                elif len(q) == 2:
                    x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * q[0][0] + u * u * q[1][0]
                    y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * q[0][1] + u * u * q[1][1]
                else:
                    return None
                pts.append((x, y))
        elif t == "close":
            return None
        else:
            return None
    if len(pts) < 2:
        return None
    if b["flipH"]:
        pts = [(b["w"] - x, y) for x, y in pts]
    if b["flipV"]:
        pts = [(x, b["h"] - y) for x, y in pts]
    lnode = sppr.find(f"{A}ln")
    tail = lnode.find(f"{A}tailEnd") if lnode is not None else None
    el = {"type": "curve", "x": b["x"], "y": b["y"], "w": b["w"], "h": b["h"], "points": [[round(x, 1), round(y, 1)] for x, y in pts],
          "color": ln["color"], "width": ln["width"], "head": "end" if tail is not None and tail.get("type") not in (None, "none") else "none"}
    return el


def _cxn(node, xf, ctx):
    """a:cxnSp(또는 선 프리셋의 a:sp) → line / arrow."""
    sppr = node.find(f"{A}spPr")
    style = node.find(f"{A}style")
    b = _box(sppr.find(f"{A}xfrm") if sppr is not None else None, xf)
    if not b:
        return None
    x1, y1, x2, y2 = b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]
    if b["flipH"]:
        x1, x2 = x2, x1
    if b["flipV"]:
        y1, y2 = y2, y1
    if b["rot"]:   # 선의 회전 - 가운데를 축으로 끝점을 돌린다
        cx, cy, a = (x1 + x2) / 2, (y1 + y2) / 2, math.radians(b["rot"])
        rot = lambda x, y: (round(cx + (x - cx) * math.cos(a) - (y - cy) * math.sin(a), 2), round(cy + (x - cx) * math.sin(a) + (y - cy) * math.cos(a), 2))  # noqa: E731
        (x1, y1), (x2, y2) = rot(x1, y1), rot(x2, y2)
    ln_node = sppr.find(f"{A}ln") if sppr is not None else None
    ln = _line(ln_node, style, ctx.th) or {"color": "#000000", "width": 1.33, "dash": None}
    head_s = ln_node is not None and (ln_node.find(f"{A}headEnd") is not None and ln_node.find(f"{A}headEnd").get("type") not in (None, "none"))
    head_e = ln_node is not None and (ln_node.find(f"{A}tailEnd") is not None and ln_node.find(f"{A}tailEnd").get("type") not in (None, "none"))
    head = "both" if head_s and head_e else "start" if head_s else "end" if head_e else "none"
    el = {"type": "arrow" if head != "none" else "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "color": ln["color"], "width": ln["width"]}
    if head != "none":
        el["head"] = head
    if ln["dash"]:
        el["dash"] = ln["dash"]
    _line_box(el)
    return el


def _line_box(el):
    el["x"], el["y"] = min(el["x1"], el["x2"]), min(el["y1"], el["y2"])
    el["w"], el["h"] = abs(el["x2"] - el["x1"]), abs(el["y2"] - el["y1"])


def _pic(node, xf, ctx):
    sppr = node.find(f"{A}spPr")
    b = _box(sppr.find(f"{A}xfrm") if sppr is not None else None, xf)
    blip = node.find(f"{A}blipFill/{A}blip")
    if not b or blip is None:
        return None
    data, ext = ctx.blob(blip.get(f"{R}embed"))
    svg = None
    for e in blip.iter():
        if e.tag.endswith("}svgBlip"):
            svg = ctx.blob(e.get(f"{R}embed"))
    if svg and svg[0] and svg[1] == ".svg":
        data, ext = svg
    if not data or ext not in IMG_EXT:
        ctx.skipped.append(f"그림 형식 {ext or '?'}")
        return None
    nv = node.find(f"{A}nvPicPr/{A}cNvPr")
    if nv is not None and TABLE_PIC.match(str(nv.get("name") or "").strip()):
        # PowerPoint 는 표를 다른 도형과 같이 복사하면 GVML 에 표를 그림(a:pic · 이름 '표 n')으로 싣는다 - 그림은 넣되 알린다(P3 · 0.25.213)
        ctx.skipped.append("표(그림으로 붙음 - 표만 따로 복사하면 표로)")
    ctx.n += 1
    key = f"m{ctx.n}{ext}"
    ctx.media[key] = data
    el = {"type": "image", "x": b["x"], "y": b["y"], "w": b["w"], "h": b["h"], "media": key}
    sr = node.find(f"{A}blipFill/{A}srcRect")
    if sr is not None and any(sr.get(k) for k in ("l", "t", "r", "b")):
        el["crop"] = [round(max(0, min(0.95, _i(sr.get(k)) / 100000)), 4) for k in ("l", "t", "r", "b")]
    am = blip.find(f"{A}alphaModFix")
    if am is not None and am.get("amt"):
        el["opacity"] = round(_i(am.get("amt")) / 100000, 3)
    for k in ("rot", "flipH", "flipV"):
        if b[k]:
            el[k] = round(b[k], 2) if k == "rot" else True
    descr = node.find(f"{A}nvPicPr/{A}cNvPr")
    if descr is not None and descr.get("descr"):
        el["alt"] = descr.get("descr")[:500]
    return el


def _table(node, xf, ctx):
    """graphicFrame 안 a:tbl → table-obj(칸 글 · 채움 · 글자색 · 굵게 · 기울임 · 맞춤 · 크기 · 병합 · 열 너비 · 행 높이)."""
    tbl = node.find(f"{A}graphic/{A}graphicData/{A}tbl")
    xfrm = node.find(f"{A}xfrm")
    b = _box(xfrm, xf)
    if tbl is None or not b:
        return None
    cols = [_i(g.get("w")) for g in tbl.findall(f"{A}tblGrid/{A}gridCol")]
    rows_x = tbl.findall(f"{A}tr")
    if not cols or not rows_x:
        return None
    sizes, faces = {}, {}
    grid = []
    for tr in rows_x:
        row = []
        for tc in tr.findall(f"{A}tc"):
            if tc.get("hMerge") in ("1", "true") or tc.get("vMerge") in ("1", "true"):
                row.append("")
                continue
            t = _text(tc.find(f"{A}txBody"), ctx.th, None, ctx.face) or {"text": "", "size": None}
            c = {"v": t["text"]}
            if t.get("face"):
                c["face"] = t["face"]
                faces[t["face"]] = faces.get(t["face"], 0) + 1
            pr = tc.find(f"{A}tcPr")
            f = _fill(pr, None, ctx.th) if pr is not None else None
            if isinstance(f, str):
                c["fill"] = f
            if t.get("color"):
                c["color"] = t["color"]
            if t.get("bold"):
                c["bold"] = True
            if t.get("align") and t["align"] != "left":
                c["align"] = t["align"]
            if pr is not None and pr.get("anchor") in ("t", "b"):   # 가운데(ctr)는 표 객체의 기본(export_pptx.do_table)이라 적지 않는다
                c["valign"] = VALIGN[pr.get("anchor")]
            if t.get("size"):
                c["size"] = t["size"]
                sizes[t["size"]] = sizes.get(t["size"], 0) + 1
            rs, cs = _i(tc.get("rowSpan"), 1), _i(tc.get("gridSpan"), 1)
            if rs > 1 or cs > 1:
                c["span"] = [rs, cs]
            row.append(c)
        grid.append(row)
    base = max(sizes, key=sizes.get) if sizes else 14
    cmost = {}
    for r in grid:
        for c in r:
            if isinstance(c, dict) and c.get("color"):
                cmost[c["color"]] = cmost.get(c["color"], 0) + 1
    base_color = max(cmost, key=cmost.get) if cmost else None
    base_face = max(faces, key=faces.get) if faces else None   # 가장 많은 글꼴 = 표 전체(style.face) · 다른 칸만 칸 face(덱 JSON 이 칸마다 같은 값으로 부풀지 않게)
    rows = []
    for tr, r in zip(rows_x, grid):
        cells = []
        for c in r:
            if isinstance(c, dict):
                if c.get("size") == base:
                    c.pop("size")
                if base_color and c.get("color") == base_color:
                    c.pop("color")
                if base_face and c.get("face") == base_face:
                    c.pop("face")
                cells.append(c["v"] if list(c) == ["v"] else c)
            else:
                cells.append(c)
        rows.append({"h": max(1, round(_i(tr.get("h")) / PX)), "cells": cells})
    style = {"header": False, "size": base, "gridLines": True}
    if base_color:
        style["color"] = base_color
    if base_face:
        style["face"] = base_face
    return {"type": "table-obj", "x": b["x"], "y": b["y"], "w": b["w"], "h": b["h"], "cols": [{"w": max(1, round(w / PX))} for w in cols], "rows": rows, "style": style}


# ---------------------------------------------------------------- 차트
CHART_PLOTS = {"barChart": "bar", "bar3DChart": "bar", "lineChart": "line", "line3DChart": "line", "areaChart": "area", "area3DChart": "area",
               "pieChart": "pie", "pie3DChart": "pie", "ofPieChart": "pie", "doughnutChart": "doughnut"}   # 덱 차트로 옮길 수 있는 종류(3차원은 평면으로) - 분산형 · 방사형 · 거품형 · 주식형 · 표면형은 뺀다
CHART_BAR = {("col", "clustered"): "column", ("col", "standard"): "column", ("col", "stacked"): "stackedColumn", ("col", "percentStacked"): "stackedColumn100",
             ("bar", "clustered"): "bar", ("bar", "standard"): "bar", ("bar", "stacked"): "stackedBar", ("bar", "percentStacked"): "stackedBar100"}
MAX_CHART_PTS, MAX_CHART_SER = 400, 40
ON = ("1", "true")


def _cv(node, name):
    """c:<name val="…"/> 의 val(없으면 None)."""
    x = node.find(f"{C}{name}") if node is not None else None
    return x.get("val") if x is not None else None


def _chart_pts(ref):
    """c:tx · c:cat · c:val 에 저장된 값(strCache · numCache · strLit · numLit · 여러 단계 범주는 첫 단계) → (점 수, {번호: 글})."""
    if ref is None:
        return 0, {}
    cache = count = None
    for path in (f"{C}strRef/{C}strCache", f"{C}numRef/{C}numCache", f"{C}strLit", f"{C}numLit", f"{C}multiLvlStrRef/{C}multiLvlStrCache"):
        cache = ref.find(path)
        if cache is not None:
            count = _i(_cv(cache, "ptCount"))
            if path.endswith("multiLvlStrCache"):
                cache = cache.find(f"{C}lvl")
            break
    if cache is None:
        return 0, {}
    pts = {}
    for pt in cache.findall(f"{C}pt"):
        i, v = _i(pt.get("idx"), -1), pt.find(f"{C}v")
        if 0 <= i < MAX_CHART_PTS and v is not None and v.text is not None:
            pts[i] = v.text
    return min(MAX_CHART_PTS, max(count or 0, max(pts) + 1 if pts else 0)), pts


def _chart_num(t):
    try:
        v = float(t)
    except (TypeError, ValueError):
        return None
    if v != v or v in (float("inf"), float("-inf")):
        return None
    return int(v) if v == int(v) and abs(v) < 1e15 else v


def _chart_text(node):
    """제목(c:title) 안의 글 - 직접 적은 글(c:tx/c:rich)만. 없으면 ""."""
    tx = node.find(f"{C}tx") if node is not None else None
    if tx is None:
        return ""
    return str("".join(t.text or "" for t in tx.iter(f"{A}t")).strip())[:200]


def _chart_color(sppr, th, line=False):
    src = (sppr.find(f"{A}ln") if line else sppr) if sppr is not None else None
    sf = src.find(f"{A}solidFill") if src is not None else None
    c = th.color(_color_child(sf)) if sf is not None else None
    return c[0] if c else ""


def _chart_size(node):
    """c:txPr 의 기본 글자 크기(pt) 또는 None."""
    tp = node.find(f"{C}txPr") if node is not None else None
    for d in (tp.iter(f"{A}defRPr") if tp is not None else ()):
        if _i(d.get("sz")) > 0:
            return _i(d.get("sz")) / 100
    return None


def _chart(node, xf, ctx):
    """graphicFrame 안 c:chart(차트 부품을 가리키는 관계) → chart 요소(export_pptx.do_chart 의 반대).
    값은 차트 부품에 저장된 것(c:strCache · c:numCache)을 쓴다 - 내장 워크북은 열지 않는다(연결이 끊긴 차트도 보이는 그대로 옮겨진다).
    종류: 막대(세로 · 가로 · 누적 · 100%) · 선 · 영역 · 원 · 도넛 · 세로 막대 + 선(콤보 - 선의 축이 다르면 보조 축). 그 밖(분산형 · 방사형 …)은 뺀다(skipped → 화면은 그림으로).
    같이 옮기는 것: 제목 · 범례 자리 · 값 표시 · 계열 색(원형은 조각 색) · 눈금선 · 축 제목 · 숫자 형식 · 축 최댓값 · 글자 크기."""
    b = _box(node.find(f"{A}xfrm"), xf)
    ref = node.find(f"{A}graphic/{A}graphicData/{C}chart")
    data = ctx.blob(ref.get(f"{R}id"))[0] if ref is not None else None
    root = None
    if b and data:
        try:
            root = _xml(data)
        except ValueError:
            root = None
    chart = root.find(f"{C}chart") if root is not None else None
    pa = chart.find(f"{C}plotArea") if chart is not None else None
    if pa is None:
        ctx.skipped.append("차트")
        return None
    plots, odd = [], []
    for ch in pa:
        name = ch.tag.replace(C, "")
        if name in CHART_PLOTS:
            plots.append((CHART_PLOTS[name], ch))
        elif name.endswith("Chart"):
            odd.append(name)
    if not plots:
        ctx.skipped.append("차트(옮길 수 없는 종류)")
        return None
    bars, lines = [p for k, p in plots if k == "bar"], [p for k, p in plots if k == "line"]
    base = plots[0][0]
    combo = bool(bars and lines)
    use = bars + lines if combo else [p for k, p in plots if k == base]
    if combo:
        kind = "combo"
    elif base == "bar":
        kind = CHART_BAR.get((_cv(use[0], "barDir") or "col", _cv(use[0], "grouping") or "clustered"), "column")
    else:
        kind = base
    found = []
    for p in use:
        for s in p.findall(f"{C}ser"):
            found.append((_i(_cv(s, "order"), len(found)), len(found), s, p))
    found.sort(key=lambda t: t[:2])
    if len(use) < len(plots) or odd or len(found) > MAX_CHART_SER:
        ctx.skipped.append("차트의 일부 계열")
    found = found[:MAX_CHART_SER]
    rows, cat_pts, n = [], {}, 0
    for _, _, s, p in found:
        tx = s.find(f"{C}tx")
        name = _chart_pts(tx)[1].get(0) if tx is not None else None
        if name is None and tx is not None and tx.find(f"{C}v") is not None:
            name = tx.find(f"{C}v").text
        cnt, vals = _chart_pts(s.find(f"{C}val"))
        ccnt, cats = _chart_pts(s.find(f"{C}cat"))
        if cats and not cat_pts:
            cat_pts = cats
        n = max(n, cnt, ccnt)
        rows.append((str(str(name or "").strip())[:120], vals, s, p))
    if not rows or not n:
        ctx.skipped.append("차트(데이터 없음)")
        return None
    pie = kind in ("pie", "doughnut")
    el = {"type": "chart", "chart": kind, "x": b["x"], "y": b["y"], "w": max(b["w"], 40), "h": max(b["h"], 40),
          "categories": [str(str(cat_pts.get(k, "" if cat_pts else k + 1)))[:120] for k in range(n)],
          "series": [{"name": nm or f"계열 {i + 1}", "values": [_chart_num(v.get(k)) for k in range(n)]} for i, (nm, v, _, _) in enumerate(rows)]}
    th = ctx.th
    if pie:
        dp = {_i(_cv(d, "idx"), -1): _chart_color(d.find(f"{C}spPr"), th) for d in rows[0][2].findall(f"{C}dPt")}
        cols = [dp.get(k, "") for k in range(n)]
    else:
        cols = []
        for _, _, s, p in rows:
            is_line = any(p is x for x in lines)
            sp = s.find(f"{C}spPr")
            cols.append(_chart_color(sp, th, True) if is_line else _chart_color(sp, th))
    while cols and not cols[-1]:
        cols.pop()
    if cols:
        el["colors"] = cols
    if combo:
        el["lineSeries"] = [i for i, r in enumerate(rows) if any(r[3] is x for x in lines)]
        ax = lambda p: sorted(a.get("val") or "" for a in p.findall(f"{C}axId"))  # noqa: E731
        if ax(lines[0]) != ax(bars[0]):
            el["secondaryAxis"] = True
    title = chart.find(f"{C}title")
    if title is not None:
        t = _chart_text(title)
        if not t and _cv(chart, "autoTitleDeleted") not in ON and len(rows) == 1:   # 글을 적지 않은 제목 = PowerPoint 는 계열 이름을 보인다(계열이 하나일 때)
            t = el["series"][0]["name"]
        if t:
            el["title"] = t
    lg = chart.find(f"{C}legend")
    el["legend"] = "none" if lg is None else "right" if (_cv(lg, "legendPos") or "r") in ("r", "tr", "l") else "bottom"   # legendPos 가 없으면 오른쪽(규격 기본값)
    for d in [x for p in use for x in p.iter(f"{C}dLbls")]:
        if _cv(d, "delete") not in ON and (_cv(d, "showVal") in ON or _cv(d, "showPercent") in ON):
            el["labels"] = True
            break
    size = _chart_size(root)
    cat_ax = next((a for t in ("catAx", "dateAx") for a in pa.findall(f"{C}{t}")), None)
    if size is None and _chart_size(cat_ax):
        size = _chart_size(cat_ax) / 0.9   # 내보내기 규칙: 범주 눈금 = 차트 글자 × 0.9
    if size is None and _chart_size(lg):
        size = _chart_size(lg) / 0.9
    if size:
        el["size"] = max(8, min(40, round(size / 0.75, 1)))
    if not pie:
        ids = lambda p: {a.get("val") for a in p.findall(f"{C}axId")}  # noqa: E731
        vals = pa.findall(f"{C}valAx")
        own = lambda p: next((a for a in vals if _cv(a, "axId") in ids(p)), None)  # noqa: E731
        prim = own(use[0]) if own(use[0]) is not None else (vals[0] if vals else None)

        def auto_max(idx):
            """그 축의 계열들로 내보내기가 스스로 잡는 최댓값(export_pptx._chart_axis 와 같은 규칙) - 이것과 같은 최댓값은 '고정'으로 옮기지 않는다(데이터를 고치면 다시 맞춰지게)."""
            vs = [[v for v in el["series"][i]["values"]] for i in idx]
            if kind in ("stackedColumn", "stackedBar"):
                flat = [sum(max(0.0, r[k] or 0.0) for r in vs) for k in range(n)]
            else:
                flat = [v for r in vs for v in r if v is not None]
            hi, lo = max(flat + [0]), min(flat + [0])
            span = max(hi - lo, 1e-9)
            p = 10 ** math.floor(math.log10(span / 5))
            step = next((k * p for k in (1, 2, 5, 10) if span / (k * p) <= 5.5), 10 * p)
            return math.ceil(hi / step) * step

        def axis(a, suffix, idx):
            if a is None:
                return
            nf = a.find(f"{C}numFmt")
            code = (nf.get("formatCode") or "") if nf is not None else ""
            if code and code != "General":
                el["numFmt" + suffix] = code[:60]
            t = _chart_text(a.find(f"{C}title"))
            if t:
                el["axisTitle" + suffix] = t
            mx = _chart_num(_cv(a.find(f"{C}scaling"), "max"))
            if mx and idx and abs(mx - auto_max(idx)) > 1e-9 * max(1.0, abs(mx)):
                el["axisMax" + suffix] = mx
        line_idx = el.get("lineSeries") or []
        axis(prim, "", [i for i in range(len(rows)) if not (el.get("secondaryAxis") and i in line_idx)])
        if prim is not None and prim.find(f"{C}majorGridlines") is None:
            el["grid"] = False
        if el.get("secondaryAxis"):
            sec = own(lines[0])
            if sec is not None and sec is not prim:
                axis(sec, "2", line_idx)
        t = _chart_text(cat_ax.find(f"{C}title")) if cat_ax is not None else ""
        if t:
            el["catTitle"] = t
    return el

MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
TABLE_PIC = re.compile(r"^(표|Table)\s*\d+$", re.I)
READ_TAGS = {f"{A}{t}" for t in ("sp", "cxnSp", "pic", "graphicFrame", "grpSp")}


def _alt_pick(node):
    """mc:AlternateContent → 읽을 갈래(Choice 의 자식이 우리가 읽는 도형이면 Choice, 아니면 Fallback) | None(둘 다 못 읽음)."""
    for br in [*node.findall(f"{MC}Choice"), *node.findall(f"{MC}Fallback")]:
        if any(ch.tag in READ_TAGS for ch in br):
            return br
    return None


def _walk(parent, xf, ctx, out, depth=0):
    for node in parent:
        tag = node.tag.replace(A, "")
        if len(out) >= MAX_ELS:
            ctx.skipped.append("요소가 너무 많음")
            return
        el = None
        if node.tag == f"{MC}AlternateContent":  # 새 판 도형 + 옛 판 대체(0.25.213 - 전에는 조용히 버림)
            br = _alt_pick(node)
            if br is None:
                ctx.skipped.append("개체(읽을 수 없는 대체 내용)")
            else:
                _walk(br, xf, ctx, out, depth)
            continue
        if tag == "sp":
            el = _sp(node, xf, ctx)
        elif tag == "cxnSp":
            el = _cxn(node, xf, ctx)
        elif tag == "pic":
            el = _pic(node, xf, ctx)
        elif tag == "graphicFrame":
            gd = node.find(f"{A}graphic/{A}graphicData")
            uri = gd.get("uri") if gd is not None else ""
            if uri.endswith("/table"):
                el = _table(node, xf, ctx)
                if el is not None and depth:   # 표는 묶음에 넣지 않는다 - 바깥으로
                    ctx.tables.append(el)
                    el = None
            elif uri.endswith("/chart"):
                el = _chart(node, xf, ctx)
                if el is not None and depth:   # 차트도 묶음에 넣지 않는다(덱 묶음에 차트는 못 들어간다) - 바깥으로
                    ctx.tables.append(el)
                    el = None
            else:
                ctx.skipped.append("개체")
        elif tag == "grpSp":
            gpr = node.find(f"{A}grpSpPr")
            gx = gpr.find(f"{A}xfrm") if gpr is not None else None
            kids = []
            _walk(node, xf.child(gx), ctx, kids, depth + 1)
            if depth:   # 묶음 안 묶음은 펼친다(덱 묶음은 한 겹)
                out.extend(kids)
                continue
            if len(kids) == 1:
                el = kids[0]
            elif kids:
                el = _group(kids)
        if el is not None:
            out.append(el)


def _group(kids):
    """절대 좌표 자식들 → group(자식 좌표 = 묶음 상자 기준). 표는 들어오지 않는다."""
    x = min(k["x"] for k in kids)
    y = min(k["y"] for k in kids)
    w = max(k["x"] + k["w"] for k in kids) - x
    h = max(k["y"] + k["h"] for k in kids) - y
    for k in kids:
        if k["type"] in ("line", "arrow"):
            k["x1"] -= x; k["x2"] -= x; k["y1"] -= y; k["y2"] -= y
            _line_box(k)
        else:
            k["x"] -= x; k["y"] -= y
    return {"type": "group", "x": x, "y": y, "w": w, "h": h, "children": kids}


def convert(data, face=False):
    """GVML 패키지(zip 바이트) → {els, media{이름: 바이트}, skipped[...]}. 형식이 아니면 ValueError.
    face=True 면 글 상자 · 도형 · 표 칸에 원본 글꼴 이름(face)도 싣는다(골라 붙여넣기의 '원본 글꼴 유지') - 아니면 전과 같은 결과."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("zip 아님")
    if sum(i.file_size for i in z.infolist()) > MAX_UNZIP:
        raise ValueError("너무 크다")
    names = set(z.namelist())
    draw = "clipboard/drawings/drawing1.xml"
    if draw not in names:
        cand = [n for n in names if n.startswith("clipboard/drawings/") and n.endswith(".xml")]
        if not cand:
            raise ValueError("drawing 없음")
        draw = sorted(cand)[0]
    root = _xml(z.read(draw))
    rels = {}
    rel_name = posixpath.join(posixpath.dirname(draw), "_rels", posixpath.basename(draw) + ".rels")
    theme = None
    if rel_name in names:
        for r in _xml(z.read(rel_name)).iter(f"{PR}Relationship"):
            rels[r.get("Id")] = r.get("Target") or ""
            if (r.get("Type") or "").endswith("/theme"):
                tn = posixpath.normpath(posixpath.join(posixpath.dirname(draw), r.get("Target") or ""))
                theme = z.read(tn) if tn in names else None
    if theme is None:
        tn = next((n for n in names if n.startswith("clipboard/theme/") and n.endswith(".xml")), None)
        theme = z.read(tn) if tn else None
    ctx = _Ctx(z, rels, Theme(theme))
    ctx.tables = []
    ctx.face = bool(face)
    canvas = root.find(f".//{LC}lockedCanvas")
    if canvas is None:
        tbl = root.find(f".//{A}tbl")
        if tbl is not None:   # 표 형식 꾸러미(Art::Table - a:graphic 바로 아래 표 · 자리 없음) - graphicFrame 으로 싸서 같은 길로. 자리는 왼쪽 위에서 1인치
            graphic = root if root.tag == f"{A}graphic" else root.find(f".//{A}graphic")
            if graphic is None:
                raise ValueError("표 형식")
            w = sum(_i(g.get("w")) for g in tbl.findall(f"{A}tblGrid/{A}gridCol"))
            h = sum(_i(r.get("h")) for r in tbl.findall(f"{A}tr"))
            frame = ET.Element("frame")
            xfrm = ET.SubElement(frame, f"{A}xfrm")
            ET.SubElement(xfrm, f"{A}off", x="914400", y="914400")
            ET.SubElement(xfrm, f"{A}ext", cx=str(max(w, 9525)), cy=str(max(h, 9525)))
            frame.append(graphic)
            t = _table(frame, _Xf(), ctx)
            if not t:
                raise ValueError("표 형식")
            return {"els": [t], "media": ctx.media, "skipped": ctx.skipped}
        raise ValueError("lockedCanvas 없음")
    gpr = canvas.find(f"{A}grpSpPr")
    xf = _Xf().child(gpr.find(f"{A}xfrm") if gpr is not None else None)
    # lockedCanvas 의 xfrm 은 off 0 · chOff = 원래 자리 - 원래 슬라이드 좌표를 지키려고 바깥 변환은 쓰지 않는다(크기 비율만 같으면 그대로)
    xf = _Xf(sx=xf.sx, sy=xf.sy, cx=0, cy=0) if gpr is not None else _Xf()
    els = []
    _walk(canvas, xf, ctx, els)
    els.extend(ctx.tables)
    return {"els": els, "media": ctx.media, "skipped": ctx.skipped}


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) < 2:
        print("사용: python clip_paste.py <gvml.zip>")
        return 2
    with open(argv[1], "rb") as f:
        r = convert(f.read())
    r["media"] = {k: len(v) for k, v in r["media"].items()}
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
