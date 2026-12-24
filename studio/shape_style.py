#!/usr/bin/env python3
"""도형 '모양'의 공용 규칙(파이썬 쪽) - 페이지 개체 · 시트 도형이 같은 표기 · 같은 검사 · 같은 DrawingML 을 쓴다(화면 쪽 = nexa-shape.js · page-render.js objectSvg).

채우기(fill) 표기 - 슬라이드 요소(common.fill_spec)와 같다:
    "#RRGGBB" | "#RRGGBBAA"(끝 두 자리 = 불투명도) | 화면이 받는 색 이름(페이지 토큰)        단색
    {"gradient": {"angle": 도, "stops": [색, 색, …] 또는 [[위치 0~1, 색], …]}}              선형 그라데이션
        angle 0 = 왼 → 오 · 90 = 위 → 아래(시계 방향 - PowerPoint a:lin 과 같다) · 색만 적으면 고른 간격 · 정지점 2 ~ 8개

그림 테두리(border) 표기 - 도형 선(line)과 같은 구조(nexa-shape.js bdash · bc · bw · balpha · page-render.js borderCss):
    {"c": 색?, "w": 굵기 pt(0 < w ≤ 20)?, "dash": DASHES 9가지(solid · dash · dot · sysDash · … - 0.26.65 부터 그림 테두리도)?}      필드가 없으면 테두리 없음(도형 line 과 반대)

그림자(shadow) 표기 - 슬라이드 요소와 같다(render.js shadowCss · export_pptx.apply_shadow · page-render.js shadowCss · nexa-shape.js sh* 칸):
    true | {"blur": px 0~100?, "dx": px -100~100?, "dy": px -100~100?, "color": "#RRGGBB"?, "alpha": 0~1?}
        단위 = px(96dpi) · true 와 빠진 키 = 기본값(blur 6 · dx 2 · dy 3 · #000000 · 0.3) · 색 토큰은 받지 않는다

그림 효과(effect · effectLevel) 표기 - 슬라이드 그림과 같은 이름 · 같은 값(render.js effectCss · export_pptx.apply_effect · page-render.js effectCss · nexa-shape.js 효과 칸):
    effect: "round"(둥근 모서리) | "circle"(원) | "softEdge"(부드러운 가장자리) | "frame"(액자) | "glow"(빛) · effectLevel: 1 | 2 | 3(없으면 2 · circle 은 쓰지 않는다)
        수준별 px(96dpi) = round 8/16/32 · softEdge 6/12/24 · frame 3/6/10 · glow 8/16/24(export_pptx.EFFECT_PX 와 같다)
        effectColor: "#RRGGBB"(빛 색 · 없으면 GLOW_DEF) · frameColor: "#RRGGBB"(액자 색 · 없으면 흰색) · frameWidth: px(액자 두께 0 < w ≤ 40 · 없으면 수준 px)
        - 0.26.63 부터 frame · glow 도 페이지 · 시트 그림에(슬라이드와 같은 필드). 액자면 테두리(border)는 쓰지 않는다(슬라이드 규칙 - 액자가 이긴다) ·
          그림자가 없으면 액자 기본 그림자(FRAME_SHADOW). 페이지 · 시트는 색 토큰을 받지 않는다(#RRGGBB 만 - 그림자 색과 같다)
    도형 효과(0.26.63 - 슬라이드 도형과 같다): effect "glow" | "softEdge" · effectLevel · effectColor - 닫힌 도형만(선 · 화살표 거절 · frame · round · circle 은 그림만)

그림 톤(tone · 0.26.63) 표기 - 슬라이드 그림과 같다(render.js elImage TONE · export_pptx.do_image):
    tone: "gray"(흑백) | "blur"(흐리게) | "dim"(어둡게) | "sepia"(세피아) · 키 없음 = 원본 - 페이지 · 시트 그림만
        a:blip 안 gray = a:grayscl · dim = a:lum bright -50000 · sepia = a:grayscl + a:duotone(2B1D0E · F3E6CF) - PPTX 와 같은 꼴(tone_xml).
        blur 는 내보내지 않는다(PPTX 는 a14:artisticBlur 확장을 쓰지만 Word · Excel 에서 같은 확장이 파일을 깨지 않는지 확인하지 못했다 - 화면 · 저장만)

그림 자르기(crop) 표기 - 슬라이드 그림과 같다(render.js elImage · export_pptx.do_image · page-render.js cropBox · cropImgCss · nexa-shape.js 자르기 칸):
    crop: [왼, 위, 오른, 아래] - 각 0 ~ 0.95 비율(숫자) · 왼 + 오른 < 1 · 위 + 아래 < 1 · 키 없음 = 자르지 않음(넷 다 0 이면 키를 지운다)
        원본 그림의 그 비율만큼을 잘라 내고 남은 부분을 상자에 채운다(PowerPoint crop · DrawingML a:srcRect 와 같은 뜻) - 페이지 · 시트 그림만(도형은 거절)

그림 투명도(opacity) 표기 - 슬라이드 그림과 같다(page-render.js objectEl · sheet.js renderDrawings · nexa-shape.js 투명도 칸):
    opacity: 숫자 0 이상 1 미만 = 그 불투명도(CSS opacity) · 1 또는 키 없음 = 불투명 - DrawingML a:blip 안 a:alphaModFix amt = round(opacity × 100000)
        페이지 · 시트 그림만(도형은 거절 - 도형의 투명도는 색 #RRGGBBAA · check_opacity · alpha_mod_xml)

화살표 머리 방향(head) 표기 - 슬라이드 선 · 화살표와 같은 이름 · 같은 값(render.js lineSvg · export_pptx.style_line · page-render.js objectSvg · nexa-shape.js 머리 칸):
    head: "none"(머리 없음) | "start"(시작에만) | "end"(끝에만) | "both"(양쪽) · 키 없음 = "end"(전부터의 화살표 - "end" 를 고르면 키를 지운다)
        DrawingML a:ln 안 a:headEnd(시작) · a:tailEnd(끝) type="triangle" - 페이지 · 시트의 화살표 도형(shape arrow)만(선 · 다른 도형 · 그림은 거절 · check_head · head_of · arrow_ends_xml)

화살촉(0.26.62) 표기 - 슬라이드 선 · 화살표와 같은 필드 · 값(render.js arrowOf · common.arrow_of · nexa-shape.js arrowRow · setArrow):
    arrowStart · arrowEnd: {"type": none | triangle | arrow | stealth | diamond | oval, "size": sm | med | lg} - 선 · 화살표 도형만(check_arrows)
        없으면 전과 같다(head 로 그린다 · 내보낸 XML 도 같다) · 있으면 a:headEnd · a:tailEnd type · w · len(ends_xml - PPTX 와 같은 꼴) · 가져오기 ends_from_ln
"""
import math
import re
from xml.etree import ElementTree as _ET

MAX_STOPS = 8
# 선 모양(dash) - 0.26.62 부터 슬라이드 common.LINE_DASHES 와 같은 9가지(nexa-shape.js DASH_PAT · 시험이 common 과 대조). dash · dot 은 옛 값 그대로(DrawingML dash · sysDot)
DASHES = ("solid", "dash", "dot", "sysDash", "sysDot", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot")

# 도형 종류 목록(PG-133 ⑤ - 화면의 nexa-shape.js KINDS 와 같은 값 · 순서 · 무리 · 화면). 검사(page_doc · sheet_doc)와 내보내기(export_xlsx · export_docx)가 여기서 꺼내 쓴다.
#   (값, 무리 closed | line | bracket, 그 종류를 쓰는 화면) - 슬라이드는 없다(사각형 · 타원 · 선은 요소 type · 도형 25종은 render.js SHAPES)
SHAPE_KINDS = (
    ("rect", "closed", ("page", "sheet")), ("round", "closed", ("page", "sheet")), ("ellipse", "closed", ("page", "sheet")),
    ("line", "line", ("page", "sheet")), ("arrow", "line", ("page", "sheet")),
    ("bracket-l", "bracket", ("page",)), ("bracket-r", "bracket", ("page",)), ("brace-l", "bracket", ("page",)), ("brace-r", "bracket", ("page",)),
)


def shape_kinds(screen, group=None):
    """그 화면("page" | "sheet")의 도형 종류 값들(목록 순서 · group 을 주면 그 무리만) - nexa-shape.js kindList 와 같다."""
    return tuple(k for k, g, on in SHAPE_KINDS if screen in on and (group is None or g == group))
SHADOW_DEF = {"blur": 6, "dx": 2, "dy": 3, "color": "#000000", "alpha": 0.3}
_SHADOW_RANGE = {"blur": (0, 100), "dx": (-100, 100), "dy": (-100, 100), "alpha": (0, 1)}
_HEX6 = re.compile(r"^#[0-9a-fA-F]{6}$")
# shadow true 의 DrawingML - 전부터 페이지 DOCX · 시트 XLSX 가 쓰던 고정 글 그대로(회귀 기준 - 한 글자도 바꾸지 않는다).
#   apply_shadow 수식(int 로 자름)으로 기본값을 풀면 dist 34342 · dir 3378596 이 되어 이 글과 다르다 → true 는 이 글, 객체만 수식으로 낸다
SHADOW_TRUE_XML = ('<a:effectLst><a:outerShdw blurRad="57150" dist="34343" dir="3378000" algn="ctr" rotWithShape="0"><a:srgbClr val="000000"><a:alpha val="30000"/></a:srgbClr></a:outerShdw></a:effectLst>')
_EMU_PX = 9525  # 1px(96dpi) = 9525 EMU - export_pptx.PX 와 같다


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_gradient(v):
    return isinstance(v, dict) and isinstance(v.get("gradient"), dict)


def gradient(v):
    """그라데이션 채우기 → (각도 0~360, [(위치 0~1, 색 글), …] 위치 순) · 모양이 틀리면 None"""
    if not is_gradient(v):
        return None
    g = v["gradient"]
    raw = g.get("stops")
    if not isinstance(raw, list) or not 2 <= len(raw) <= MAX_STOPS:
        return None
    n, stops = len(raw), []
    for i, st in enumerate(raw):
        if isinstance(st, str) and st:
            stops.append((i / (n - 1), st))
        elif isinstance(st, (list, tuple)) and len(st) >= 2 and _num(st[0]) and isinstance(st[1], str) and st[1]:
            stops.append((min(1.0, max(0.0, float(st[0]))), st[1]))
        else:
            return None
    ang = g.get("angle", 0)
    if not _num(ang):
        return None
    return float(ang) % 360, sorted(stops, key=lambda s: s[0])


def check_fill(v, color_ok):
    """채우기 값 검사 → 오류 글 또는 None. color_ok(색 글) → 그 화면이 받는 색인가"""
    if v is None:
        return None
    if isinstance(v, str):
        return None if color_ok(v) else "fill 의 색이 맞지 않다"
    if not is_gradient(v) or set(v) - {"gradient"} or set(v["gradient"]) - {"angle", "stops"}:
        return "fill = 색 | {gradient: {angle, stops}}"
    g = gradient(v)
    if not g:
        return f"fill.gradient: angle(도) · stops = 색 2 ~ {MAX_STOPS}개([색, …] 또는 [[위치 0~1, 색], …])"
    for _, c in g[1]:
        if not color_ok(c):
            return "fill.gradient.stops 의 색이 맞지 않다"
    return None


def check_line(v, color_ok):
    """테두리/선 값({c, w, dash}) 검사 → 오류 글 또는 None. color_ok(색 글) → 그 화면이 받는 색인가 · 모르는 키는 거절"""
    if not isinstance(v, dict):
        return "{c, w(pt), dash} 객체여야 한다"
    extra = set(v) - {"c", "w", "dash"}
    if extra:
        return f"모르는 키 {', '.join(sorted(extra))}(c · w · dash 만)"
    if "c" in v and (not isinstance(v["c"], str) or not color_ok(v["c"])):
        return "c 의 색이 맞지 않다"
    if "w" in v and (not _num(v["w"]) or not 0 < v["w"] <= 20):
        return "w = 굵기 pt(0 < w ≤ 20)"
    if "dash" in v and v["dash"] not in DASHES:
        return f"dash = {' | '.join(DASHES)}"
    return None


def check_shadow(v, where=""):
    """그림자 값 검사 → 오류 글 또는 None. true 또는 {blur, dx, dy, color, alpha}(위 표기 · 모르는 키 거절). where = 오류 글 앞에 붙일 자리"""
    pre = f"{where}: " if where else ""
    if v is True:
        return None
    if not isinstance(v, dict):
        return f"{pre}shadow = true | {{blur, dx, dy, color, alpha}}"
    extra = set(v) - set(SHADOW_DEF)
    if extra:
        return f"{pre}shadow: 모르는 키 {', '.join(sorted(extra))}(blur · dx · dy · color · alpha 만)"
    for k, (lo, hi) in _SHADOW_RANGE.items():
        if k in v and (not _num(v[k]) or not lo <= v[k] <= hi):
            return f"{pre}shadow.{k} = {'px ' if k != 'alpha' else ''}{lo}~{hi}"
    if "color" in v and (not isinstance(v["color"], str) or not _HEX6.match(v["color"])):
        return f"{pre}shadow.color = #RRGGBB"
    return None


def shadow_spec(v):
    """그림자 값 → 값을 채운 dict {blur, dx, dy, color, alpha} · 없거나(거짓) 모양이 틀리면 None"""
    if v is True:
        return dict(SHADOW_DEF)
    if not isinstance(v, dict) or check_shadow(v):
        return None
    return {**SHADOW_DEF, **v}


def shadow_xml(v):
    """그림자 → DrawingML <a:effectLst><a:outerShdw …> 글(페이지 DOCX 도형·그림 · 시트 XLSX 도형·그림 공용) · 없으면 "".
    true = 전부터 쓰던 고정 글(SHADOW_TRUE_XML) · 객체 = export_pptx.apply_shadow 와 같은 수식(blurRad = blur px × 9525 · dist = √(dx²+dy²) px × 9525 ·
    dir = atan2(dy, dx) 도 × 60000 · 모두 int 로 자름 · alpha × 100000)"""
    if v is True:
        return SHADOW_TRUE_XML
    s = shadow_spec(v)
    if not s:
        return ""
    blur, dx, dy = float(s["blur"]), float(s["dx"]), float(s["dy"])
    a = int(max(0.0, min(1.0, float(s["alpha"]))) * 100000)
    return (f'<a:effectLst><a:outerShdw blurRad="{int(blur * _EMU_PX)}" dist="{int(math.hypot(dx, dy) * _EMU_PX)}" dir="{int((math.degrees(math.atan2(dy, dx)) % 360) * 60000)}" algn="ctr" rotWithShape="0">'
            f'<a:srgbClr val="{s["color"].lstrip("#").upper()}"><a:alpha val="{a}"/></a:srgbClr></a:outerShdw></a:effectLst>')


IMAGE_EFFECTS = ("round", "circle", "softEdge", "frame", "glow")  # 페이지 · 시트 그림 효과 - 0.26.63 부터 슬라이드 그림과 같은 다섯
SHAPE_EFFECTS = ("glow", "softEdge")  # 페이지 · 시트 도형 효과(0.26.63 - 슬라이드 도형과 같다 · 닫힌 도형만)
EFFECT_PX = {"softEdge": (6, 12, 24), "round": (8, 16, 32), "frame": (3, 6, 10), "glow": (8, 16, 24)}  # 수준 1~3 의 px - export_pptx.EFFECT_PX · render.js EFFECT_PX 와 같다
FX_KEYS = ("effect", "effectLevel", "effectColor", "frameColor", "frameWidth")  # 효과 필드(검사를 켜는 키)
GLOW_DEF = "#C8553D"  # 빛 색 기본(effectColor 가 없을 때) - 슬라이드의 기본(테마 primary)에 해당하는 페이지 강조색(export_docx DEFAULT_COLORS accent) · page-render.js GLOW_DEF 와 같다
FRAME_DEF = "#FFFFFF"  # 액자 색 기본 - 슬라이드와 같다(export_pptx.apply_effect)
FRAME_SHADOW = {"blur": 6, "dx": 0, "dy": 2, "alpha": 0.3}  # 액자의 기본 그림자(그림자가 없을 때) - 슬라이드와 같은 값
TONES = ("gray", "blur", "dim", "sepia")  # 그림 톤 - 슬라이드 그림과 같은 값


def check_effect(o, where="", shape=False):
    """효과 필드(effect · effectLevel · effectColor · frameColor · frameWidth) 검사 → 오류 글 또는 None(없으면 None). where = 오류 글 앞에 붙일 자리.
    shape = 도형(glow · softEdge 만 · 액자 필드 거절) - 기본은 그림(IMAGE_EFFECTS). 색 · 두께는 효과와 따로 남아 있어도 막지 않는다(슬라이드도 남긴다)"""
    pre = f"{where}: " if where else ""
    kinds = SHAPE_EFFECTS if shape else IMAGE_EFFECTS
    if "effect" in o and o["effect"] not in kinds:
        return f"{pre}effect = {' | '.join(kinds)}{'(도형)' if shape else ''}"
    if "effectLevel" in o:
        lv = o["effectLevel"]
        if "effect" not in o:
            return f"{pre}effectLevel 은 effect 가 있을 때만"
        if not isinstance(lv, int) or isinstance(lv, bool) or not 1 <= lv <= 3:
            return f"{pre}effectLevel = 1 | 2 | 3(정수)"
    if "effectColor" in o and (not isinstance(o["effectColor"], str) or not _HEX6.match(o["effectColor"])):
        return f"{pre}effectColor = #RRGGBB"
    for k in ("frameColor", "frameWidth"):
        if k in o and shape:
            return f"{pre}{k} 는 그림만(액자 효과)"
    if "frameColor" in o and (not isinstance(o["frameColor"], str) or not _HEX6.match(o["frameColor"])):
        return f"{pre}frameColor = #RRGGBB"
    if "frameWidth" in o and (not _num(o["frameWidth"]) or not 0 < o["frameWidth"] <= 40):
        return f"{pre}frameWidth = 액자 두께 px(0 < w ≤ 40)"
    return None


def check_tone(o, where=""):
    """그림 톤 tone 검사 → 오류 글 또는 None(키가 없으면 None)"""
    if "tone" not in o or o["tone"] in TONES:
        return None
    pre = f"{where}: " if where else ""
    return f"{pre}tone = {' | '.join(TONES)}(그림만)"


def tone_xml(o):
    """그림 톤 → a:blip 안에 넣을 글(export_pptx.do_image 와 같은 꼴) · 없거나 blur(내보내지 않는다 - 위 설명)면 ""."""
    t = o.get("tone") if isinstance(o, dict) else None
    if t == "gray":
        return "<a:grayscl/>"
    if t == "dim":
        return '<a:lum bright="-50000"/>'
    if t == "sepia":
        return '<a:grayscl/><a:duotone><a:srgbClr val="2B1D0E"/><a:srgbClr val="F3E6CF"/></a:duotone>'
    return ""


NOTICE = "notice: "  # 내보내기 알림 줄 머리(0.26.65) - export_docx · export_xlsx 가 stdout 에 내고 server.api_post_export 가 응답 warnings 로 모은다(편집기 알림에 덧붙인다 - nexa-export.js)


def export_notes(pics):
    """내보내기에서 그대로 옮기지 못한 그림 서식 알림 글 목록(0.26.65) - pics = 페이지 objects · 시트 drawings(그림 = type image · 시트는 type 없음도).
    흐림 톤(tone blur)은 DOCX · XLSX 에 넣지 않는다(blip_fx_xml) - 그 수를 알린다. 없으면 []"""
    n = sum(1 for o in pics or [] if isinstance(o, dict) and o.get("type") in (None, "image") and o.get("tone") == "blur")
    return [f"흐림 톤 그림 {n}개는 톤 없이 내보냈습니다"] if n else []


def blip_fx_xml(o):
    """a:blip 안의 글 = 투명도(alpha_mod_xml) + 톤(tone_xml) · 둘 다 없으면 ""(전과 같은 바이트) - DOCX · XLSX 그림 공용"""
    return alpha_mod_xml(o) + tone_xml(o)


def tone_from_blip(blip):
    """가져오기 - a:blip 요소(ElementTree · 없으면 None) → tone 또는 None. import_pptx 와 같은 규칙(grayscl + duotone = sepia · grayscl = gray · lum bright 음수 = dim ·
    a14:artisticBlur = blur)"""
    if blip is None:
        return None
    tags = [x.tag.split("}")[-1] for x in blip]
    if "grayscl" in tags:
        return "sepia" if "duotone" in tags else "gray"
    lum = blip.find(f"{_A}lum")
    if lum is not None and (lum.get("bright") or "0").startswith("-"):
        return "dim"
    if blip.find(".//{http://schemas.microsoft.com/office/drawing/2010/main}artisticBlur") is not None:
        return "blur"
    return None


def glow_xml(effect, level, color):
    """빛(glow) → <a:glow rad><a:srgbClr><a:alpha 60000/></a:srgbClr></a:glow>(export_pptx.apply_effect 와 같은 값) · glow 가 아니면 "".
    color = "#RRGGBB"(아니면 GLOW_DEF)"""
    if effect != "glow":
        return ""
    c = color if isinstance(color, str) and _HEX6.match(color) else GLOW_DEF
    return f'<a:glow rad="{int(round(float(effect_px(effect, level)) * _EMU_PX))}"><a:srgbClr val="{c.lstrip("#").upper()}"><a:alpha val="60000"/></a:srgbClr></a:glow>'


def effect_px(effect, level):
    """효과 수준의 px(96dpi) - export_pptx.apply_effect 와 같은 규칙(수준 없음 = 2 · 1~3 으로 묶음) · round · softEdge 밖이면 0"""
    try:
        lv = max(1, min(3, int(level or 2)))
    except (TypeError, ValueError):
        lv = 2
    return EFFECT_PX.get(effect, (0, 0, 0))[lv - 1]


def effect_geom_xml(effect, level, w_px, h_px):
    """그림 효과의 모양 → <a:prstGeom> 글(round = roundRect · circle = ellipse) · 그 밖은 None(사각형 그대로).
    round 의 adj = export_pptx.apply_effect 와 같은 수식 int(min(50000, 100000 × px / max(1, 짧은 변 px)))"""
    if effect == "circle":
        return '<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>'
    if effect == "round":
        m = max(1.0, min(float(w_px), float(h_px)))
        return f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {int(min(50000, 100000 * effect_px(effect, level) / m))}"/></a:avLst></a:prstGeom>'
    return None


def _level_near(got, want, tol):
    """가져오기 역계산 - got 과 수준별 기대값 want(1~3 순)를 견줘 가장 가까운 수준 · 오차가 tol(got → 허용 오차)을 넘으면 None.
    같은 거리면 2(기본) → 1 → 3 순(작은 그림에서 adj 가 50000 으로 묶여 수준이 겹칠 때 - 어느 수준이든 화면은 같다)"""
    best = None
    for lv in (2, 1, 3):
        d = abs(got - want[lv - 1])
        if d <= tol(want[lv - 1]) and (best is None or d < best[0]):
            best = (d, lv)
    return best[1] if best else None


def effect_from_geom(prst, adj, w_px, h_px):
    """가져오기 - 그림의 <a:prstGeom prst> · roundRect 의 adj(정수 · 없으면 None) → (effect, effectLevel) · 효과가 아니면 None.
    effect_geom_xml 의 역: ellipse → ("circle", None) · roundRect → 크기(w_px · h_px)로 수준 1~3 의 adj 를 다시 내어 가장 가까운 수준
    (허용 오차 = 기대 adj 의 3% 또는 2 중 큰 것 - 개체 크기를 mm 0.1 · px 정수로 읽으며 생기는 차이). 우리가 만든 값이 아니면(어느 수준과도 멀면 ·
    adj 가 없으면 = Word 기본 둥근 사각형) None - 아무 수준으로 지어내지 않는다. effectLevel 2(기본)는 None 으로 돌려 키를 적지 않게 한다"""
    if prst == "ellipse":
        return "circle", None
    if prst != "roundRect" or not isinstance(adj, int) or isinstance(adj, bool):
        return None
    m = max(1.0, min(float(w_px), float(h_px)))
    want = [int(min(50000, 100000 * effect_px("round", lv) / m)) for lv in (1, 2, 3)]
    lv = _level_near(adj, want, lambda w: max(2, w * 0.03))
    if lv is None:
        return None
    return "round", (None if lv == 2 else lv)


def soft_edge_from_rad(rad):
    """가져오기 - <a:softEdge rad>(EMU 정수) → 부드러운 가장자리 수준 1~3 · 우리가 만든 값이 아니면(어느 수준과도 1% 넘게 다르면) None.
    effects_xml 의 역(rad = round(px × 9525)) · 2(기본)도 2 로 돌린다(부르는 쪽이 2 면 키를 적지 않는다)"""
    if not isinstance(rad, int) or isinstance(rad, bool):
        return None
    want = [int(round(float(px) * _EMU_PX)) for px in EFFECT_PX["softEdge"]]
    return _level_near(rad, want, lambda w: w * 0.01)


_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def effect_of_pic(node, w_px, h_px):
    """가져오기 - 그림 하나를 담은 XML 요소(ElementTree · DOCX wp:anchor · XLSX xdr:pic) → (effect, effectLevel | None) · 효과가 없거나 우리 값이 아니면 None.
    모양(prstGeom - effect_from_geom)을 먼저 보고, 아니면 a:effectLst 의 a:softEdge(soft_edge_from_rad) · 수준 2(기본)는 None(키를 적지 않는다).
    페이지 DOCX(import_docx._float_image) · 시트 XLSX(sheet_import._pic_props) 가 같이 쓴다"""
    geom = node.find(f".//{_A}prstGeom")
    gd = geom.find(f"{_A}avLst/{_A}gd") if geom is not None else None
    m = re.fullmatch(r"val (\d+)", gd.get("fmla", "")) if gd is not None else None
    eff = effect_from_geom(geom.get("prst") if geom is not None else "", int(m.group(1)) if m else None, w_px, h_px)
    if eff:
        return eff
    se = node.find(f".//{_A}effectLst/{_A}softEdge")
    lv = soft_edge_from_rad(int(se.get("rad"))) if se is not None and (se.get("rad") or "").isdigit() else None
    return ("softEdge", None if lv == 2 else lv) if lv else None


def effects_xml(shadow, effect=None, level=None, color=None):
    """그림자 + 효과(softEdge · glow) → 한 <a:effectLst> 글 · 모두 없으면 "".
    DrawingML effectLst 자식 순서(blur, fillOverlay, glow, innerShdw, outerShdw, prstShdw, reflection, softEdge)대로 a:glow 는 그림자 앞 · a:softEdge 는 뒤
    (rad = px × 9525 EMU - export_pptx.E 와 같은 반올림). color = 빛 색(effectColor). softEdge · glow 가 없으면 shadow_xml(shadow) 와 글자까지 같다"""
    sh = shadow_xml(shadow)
    glow = glow_xml(effect, level, color)
    soft = f'<a:softEdge rad="{int(round(float(effect_px(effect, level)) * _EMU_PX))}"/>' if effect == "softEdge" else ""
    if not glow and not soft:
        return sh
    inner = sh[len("<a:effectLst>"):-len("</a:effectLst>")] if sh else ""
    return f"<a:effectLst>{glow}{inner}{soft}</a:effectLst>"


def frame_line(o):
    """액자(effect frame) → 그림 테두리 표기 {c, w(pt)}(line_xml 에 넘긴다) · 액자가 아니면 None.
    두께 = frameWidth px(없으면 수준 px) × 0.75 pt · 색 = frameColor(없으면 흰색) - export_pptx.apply_effect 의 Pt(fw × 0.75) 와 같은 EMU"""
    if not isinstance(o, dict) or o.get("effect") != "frame":
        return None
    fw = o.get("frameWidth")
    fw = float(fw) if _num(fw) and fw > 0 else float(effect_px("frame", o.get("effectLevel")))
    fc = o.get("frameColor")
    return {"c": fc if isinstance(fc, str) and _HEX6.match(fc) else FRAME_DEF, "w": fw * 0.75}


def pic_fx_xml(o, rgb):
    """그림 spPr 끝(prstGeom 뒤)의 a:ln + a:effectLst 글 - 테두리 · 그림자 · 효과(페이지 DOCX · 시트 XLSX 공용). rgb = line_xml 의 색 함수.
    액자면 테두리(border) 대신 액자 선(frame_line) + 그림자가 없으면 FRAME_SHADOW(슬라이드 규칙 - 액자가 이긴다). 효과가 없으면 전과 같은 글"""
    fr = frame_line(o)
    if fr:
        line, shadow = line_xml(fr, rgb), o.get("shadow") or FRAME_SHADOW
    else:
        bd = o.get("border")
        line, shadow = (line_xml(bd, rgb) if isinstance(bd, dict) else ""), o.get("shadow")
    return line + effects_xml(shadow, o.get("effect"), o.get("effectLevel"), o.get("effectColor"))


# 액자 기본 그림자의 a:effectLst 요소(frame_from 이 대조한다 - pic_fx_xml 이 액자에 쓰는 글 그대로)
_FRAME_SHADOW_EL = _ET.fromstring(f'<a:effectLst xmlns:a="{_A[1:-1]}"{shadow_xml(FRAME_SHADOW)[len("<a:effectLst"):]}')


def _same_el(a, b):
    """두 XML 요소가 이름 · 속성 · 자식(차례대로) · 글까지 같은가(ElementTree · lxml 어느 쪽이든 - frame_from 의 그림자 대조)"""
    if a.tag != b.tag or dict(a.attrib) != dict(b.attrib) or (a.text or "").strip() != (b.text or "").strip() or len(a) != len(b):
        return False
    return all(_same_el(x, y) for x, y in zip(a, b))


def frame_from(sp_pr):
    """가져오기 - 그림 spPr 요소(DOCX pic:spPr · XLSX xdr:spPr · PPTX p:spPr - ElementTree · lxml) → 액자 필드 {effect "frame", effectLevel?, frameColor?, frameWidth?} 또는 None
    (0.26.73 - pic_fx_xml 의 액자 몫 · export_pptx.apply_effect frame 의 역). 우리 내보내기가 액자에 쓰는 꼴과 정확히 같을 때만 액자로 본다:
    a:prstGeom 없음 또는 rect · a:ln = 속성 w 하나 · 자식 a:solidFill 하나 · 그 안 a:srgbClr 하나(6자리 · 자식 없음 = 불투명) ·
    굵기 = int(fw × 0.75 × 12700) EMU 가 되는 fw px(소수 둘째 자리까지 · 0 < fw ≤ 40 - check_effect 범위) ·
    a:effectLst = 자식 a:outerShdw 하나 = shadow_xml(FRAME_SHADOW) 와 속성 · 색 · 투명도까지 같다(액자 기본 그림자 - 자기 그림자를 준 액자는 테두리 + 그림자로 읽힌다).
    fw 가 수준 px(EFFECT_PX frame 3 · 6 · 10)면 effectLevel(6 = 기본 - 키 없음) · 아니면 frameWidth · 색이 흰색(FRAME_DEF)이면 frameColor 없음.
    하나라도 다르면 None(부르는 쪽이 전처럼 테두리 · 그림자로 읽는다). 흰 실선 테두리 + 같은 그림자를 따로 준 그림도 같은 XML 이라 액자로 읽힌다(화면이 같다)"""
    if sp_pr is None:
        return None
    geom = sp_pr.find(f"{_A}prstGeom")
    if geom is not None and geom.get("prst") != "rect":
        return None
    ln, eff = sp_pr.find(f"{_A}ln"), sp_pr.find(f"{_A}effectLst")
    if ln is None or eff is None or set(ln.attrib) != {"w"} or not (ln.get("w") or "").isdigit() or len(ln) != 1 or ln[0].tag != f"{_A}solidFill":
        return None
    fill = ln[0]
    if len(fill) != 1 or fill[0].tag != f"{_A}srgbClr" or len(fill[0]) or set(fill[0].attrib) != {"val"} or not re.fullmatch(r"[0-9A-Fa-f]{6}", fill[0].get("val") or ""):
        return None
    want = _FRAME_SHADOW_EL[0]
    if len(eff) != 1 or eff.attrib or not _same_el(eff[0], want):
        return None
    emu = int(ln.get("w"))
    fw = round(emu / _EMU_PX, 2)
    fw = int(fw) if fw == int(fw) else fw
    if not 0 < fw <= 40 or int(float(fw) * 0.75 * 12700) != emu:  # frame_line → line_xml 의 굵기 수식 그대로 되짚어 같은 EMU 일 때만
        return None
    out = {"effect": "frame"}
    lv = next((i + 1 for i, px in enumerate(EFFECT_PX["frame"]) if fw == px), None)
    if lv is None:
        out["frameWidth"] = fw
    elif lv != 2:
        out["effectLevel"] = lv
    c = "#" + fill[0].get("val").upper()
    if c != FRAME_DEF:
        out["frameColor"] = c
    return out


def shape_fx_xml(o):
    """도형 spPr 의 a:effectLst 글 - 그림자 + 도형 효과(glow · softEdge · 슬라이드 도형과 같은 값) · 효과가 없으면 shadow_xml 과 같은 글"""
    e = o.get("effect")
    return effects_xml(o.get("shadow"), e if e in SHAPE_EFFECTS else None, o.get("effectLevel"), o.get("effectColor"))


def glow_of(node):
    """가져오기 - XML 요소 안 a:effectLst/a:glow → (수준 1~3 | None(= 2), "#RRGGBB" 색 | None) · 없거나 우리 값이 아니면 None.
    glow_xml 의 역(rad = round(px × 9525) · 1% 안) · 색은 a:srgbClr 만"""
    g = node.find(f".//{_A}effectLst/{_A}glow") if node is not None else None
    if g is None or not (g.get("rad") or "").isdigit():
        return None
    want = [int(round(float(px) * _EMU_PX)) for px in EFFECT_PX["glow"]]
    lv = _level_near(int(g.get("rad")), want, lambda w: w * 0.01)
    if not lv:
        return None
    c = g.find(f"{_A}srgbClr")
    col = "#" + c.get("val").upper() if c is not None and re.fullmatch(r"[0-9A-Fa-f]{6}", c.get("val") or "") else None
    return (None if lv == 2 else lv), col


def fx_of_pic(node, w_px, h_px):
    """가져오기 - 그림 하나의 XML 요소 → 효과 · 톤 필드 dict(effect · effectLevel · effectColor · tone - 없는 것은 키 없음).
    effect_of_pic(모양 · 부드러운 가장자리)을 먼저 보고 아니면 빛(glow_of - 색이 GLOW_DEF 면 적지 않는다) · 톤은 a:blip(tone_from_blip).
    액자는 여기서 보지 않는다(부르는 쪽이 효과가 없을 때 spPr 로 frame_from 을 부른다 - 0.26.73) - 페이지 DOCX(import_docx) · 시트 XLSX(sheet_import._pic_props) 공용"""
    out = {}
    eff = effect_of_pic(node, w_px, h_px)
    if eff:
        out["effect"] = eff[0]
        if eff[1]:
            out["effectLevel"] = eff[1]
    else:
        g = glow_of(node)
        if g:
            out["effect"] = "glow"
            if g[0]:
                out["effectLevel"] = g[0]
            if g[1] and g[1] != GLOW_DEF:
                out["effectColor"] = g[1]
    tone = tone_from_blip(node.find(f".//{_A}blip") if node is not None else None)
    if tone:
        out["tone"] = tone
    return out


def fx_of_shape(sp):
    """가져오기 - 도형의 spPr(ElementTree) → 도형 효과 dict(effect glow | softEdge · effectLevel · effectColor) · 없으면 {}"""
    out = {}
    g = glow_of(sp)
    se = sp.find(f"{_A}effectLst/{_A}softEdge") if sp is not None else None
    if g:
        out["effect"] = "glow"
        if g[0]:
            out["effectLevel"] = g[0]
        if g[1] and g[1] != GLOW_DEF:
            out["effectColor"] = g[1]
    elif se is not None and (se.get("rad") or "").isdigit():
        lv = soft_edge_from_rad(int(se.get("rad")))
        if lv:
            out["effect"] = "softEdge"
            if lv != 2:
                out["effectLevel"] = lv
    return out


CROP_MAX = 0.95  # 한 변을 자를 수 있는 최대 비율 - render.js elImage · export_pptx.do_image 와 같다


def check_crop(o, where=""):
    """그림 자르기 crop 검사 → 오류 글 또는 None(키가 없으면 None). where = 오류 글 앞에 붙일 자리.
    [왼, 위, 오른, 아래] 목록 4개 · 각 숫자(bool 아님) 0 ~ 0.95 · 왼 + 오른 < 1 · 위 + 아래 < 1"""
    if "crop" not in o:
        return None
    pre = f"{where}: " if where else ""
    c = o["crop"]
    if not isinstance(c, list) or len(c) != 4:
        return f"{pre}crop = [왼, 위, 오른, 아래] 비율 4개"
    for v in c:
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or not 0 <= v <= CROP_MAX:
            return f"{pre}crop 의 값은 0 ~ {CROP_MAX} 비율(숫자)"
    if c[0] + c[2] >= 1 or c[1] + c[3] >= 1:
        return f"{pre}crop 의 왼 + 오른 · 위 + 아래는 1 보다 작게"
    return None


def crop_of(o):
    """자르기 (왼, 위, 오른, 아래) 비율 - 없거나 목록이 아니거나 넷 다 0 이면 None(0 ~ 0.95 로 묶는다 - export_pptx.do_image 와 같다)"""
    c = o.get("crop") if isinstance(o, dict) else None
    if not isinstance(c, (list, tuple)) or len(c) != 4 or not any(c):
        return None
    try:
        return tuple(max(0.0, min(CROP_MAX, float(v or 0))) for v in c)
    except (TypeError, ValueError):
        return None


def src_rect_xml(o):
    """자르기 → <a:srcRect l t r b/>(값 = 1/1000 % 정수 = round(비율 × 100000)) · 없으면 "" - blipFill 안 a:blip 뒤 · a:stretch 앞에 넣는다"""
    c = crop_of(o)
    if not c:
        return ""
    l, t, r, b = (round(v * 100000) for v in c)
    return f'<a:srcRect l="{l}" t="{t}" r="{r}" b="{b}"/>'


def crop_from_src_rect(attrs):
    """가져오기 - <a:srcRect> 속성(dict - l · t · r · b, 1/1000 % 정수 · 빠지면 0) → crop [왼, 위, 오른, 아래](소수 4자리) · 없으면 None.
    src_rect_xml 의 역. 넷 다 0 이면 None(키 없음) · 정수가 아니거나 crop 표기로 받을 수 없는 값(음수 = 넓히기 · 0.95 넘음 · 왼 + 오른 ≥ 1)이면 None(옮기지 않는다)"""
    if attrs is None:
        return None
    try:
        c = [round(int(attrs.get(k) or 0) / 100000, 4) for k in "ltrb"]
    except (TypeError, ValueError):
        return None
    if not any(c) or check_crop({"crop": c}):
        return None
    return c


def _opacity_ok(v):
    """그림 투명도 값으로 받는가 - 숫자(bool 아님) 0 ~ 1(1 = 불투명 · 적어도 된다)"""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1


def check_opacity(o, where=""):
    """그림 투명도 opacity 검사 → 오류 글 또는 None(키가 없으면 None). where = 오류 글 앞에 붙일 자리.
    숫자 0 ~ 1(0 이상 1 미만 = 그 투명도 · 1 = 불투명) - 페이지 그림 개체 · 시트 그림(도형은 부르는 쪽이 거절한다 - 도형의 투명도는 색 #RRGGBBAA)"""
    if "opacity" not in o:
        return None
    if _opacity_ok(o["opacity"]):
        return None
    pre = f"{where}: " if where else ""
    return f"{pre}opacity(0~1 · 그림 개체만 - 도형의 투명도는 색 #RRGGBBAA)"


def alpha_mod_xml(o):
    """그림 투명도 → <a:alphaModFix amt="…"/>(amt = round(opacity × 100000)) · 없거나 1(불투명)이면 "" - a:blip 안에 넣는다(DOCX · XLSX 그림 같은 글)"""
    op = o.get("opacity") if isinstance(o, dict) else None
    return f'<a:alphaModFix amt="{round(float(op) * 100000)}"/>' if isinstance(op, (int, float)) and not isinstance(op, bool) and 0 <= op < 1 else ""


def opacity_from_alpha_mod(amt):
    """가져오기 - <a:alphaModFix amt>(글 또는 None) → opacity(소수 2자리 · 0 이상 1 미만) · 없거나 불투명(1)이거나 읽을 수 없으면 None.
    alpha_mod_xml 의 역 - 페이지 DOCX 가져오기(import_docx._float_image)가 전부터 쓰던 규칙과 같다(amt 없음 = 100000)"""
    if amt is None:
        return None
    try:
        op = round(int(amt) / 100000, 2)
    except (TypeError, ValueError):
        return None
    return op if 0 <= op < 1 else None


ARROW_HEADS = ("none", "start", "end", "both")  # 화살표 머리 방향 - 슬라이드 선 · 화살표의 head 와 같은 값(키 없음 = end)


def check_head(o, where=""):
    """화살표 머리 방향 head 검사 → 오류 글 또는 None(키가 없으면 None). where = 오류 글 앞에 붙일 자리.
    값만 본다(none | start | end | both) - 화살표 도형인지는 부르는 쪽이 가린다(선 · 다른 도형 · 그림은 거절)"""
    if "head" not in o or o["head"] in ARROW_HEADS:
        return None
    pre = f"{where}: " if where else ""
    return f"{pre}head = {' | '.join(ARROW_HEADS)}(화살표 머리 방향 · 없으면 end)"


def head_of(o):
    """화살표 머리 방향 → "none" | "start" | "end" | "both" - 키가 없거나 모르는 값이면 "end"(전부터의 화살표)"""
    h = o.get("head") if isinstance(o, dict) else None
    return h if h in ARROW_HEADS else "end"


def arrow_ends_xml(o):
    """화살표 머리 → a:ln 안 끝 자식 글(a:headEnd = 시작 · a:tailEnd = 끝 · type triangle · 이 순서 - a:ln 자식 순서 …, prstDash, …, headEnd, tailEnd).
    head 가 없거나 end 면 전부터 DOCX 화살표가 쓰던 '<a:tailEnd type="triangle"/>' 그대로 · none 이면 ""(화살표 도형에만 부른다)"""
    h = head_of(o)
    return ('<a:headEnd type="triangle"/>' if h in ("start", "both") else "") + ('<a:tailEnd type="triangle"/>' if h in ("end", "both") else "")


# 화살촉 종류 · 크기(0.26.62) - 슬라이드 arrowStart · arrowEnd {type, size} 와 같은 이름 · 값(common.ARROW_TYPES · ARROW_SIZES · nexa-shape.js · 시험이 common 과 대조)
ARROW_TYPES = ("none", "triangle", "arrow", "stealth", "diamond", "oval")
ARROW_SIZES = ("sm", "med", "lg")
ARROW_KEYS = ("arrowStart", "arrowEnd")


def check_arrows(o, where=""):
    """화살촉 arrowStart · arrowEnd 검사 → 오류 글 또는 None(키가 없으면 None) - 값 = {type, size?}(type = ARROW_TYPES · size = sm | med | lg).
    선 · 화살표 도형인지는 부르는 쪽이 가린다(닫힌 도형 · 그림은 거절)"""
    pre = f"{where}: " if where else ""
    for k in ARROW_KEYS:
        if k not in o:
            continue
        v = o[k]
        if not isinstance(v, dict) or set(v) - {"type", "size"} or v.get("type") not in ARROW_TYPES or ("size" in v and v["size"] not in ARROW_SIZES):
            return f"{pre}{k} = {{type: {' | '.join(ARROW_TYPES)}, size?: {' | '.join(ARROW_SIZES)}}}(화살촉)"
    return None


def has_ends(o):
    """화살촉을 따로 고른 선인가(arrowStart · arrowEnd 가 객체) - 내보내기가 이때만 새 꼴(type · w · len)을 쓴다"""
    return isinstance(o, dict) and any(isinstance(o.get(k), dict) for k in ARROW_KEYS)


def arrow_of(o, end):
    """한 끝의 화살촉 {type, size} | None - arrowStart · arrowEnd 가 있으면 그것 · 없으면 옛 head(화살표 도형만 - 삼각 · 크게).
    common.arrow_of(슬라이드 요소 type) · nexa-shape.js arrowOf(공용 모형 shape) 와 같은 규칙"""
    a = o.get("arrowStart" if end == "start" else "arrowEnd")
    if isinstance(a, dict):
        return {"type": a["type"], "size": a.get("size") if a.get("size") in ARROW_SIZES else "med"} if a.get("type") in ARROW_TYPES and a.get("type") != "none" else None
    head = o.get("head") or ("end" if o.get("shape") == "arrow" else "none")
    return {"type": "triangle", "size": "lg"} if head in ("both", end) else None


def ends_xml(o):
    """선 · 화살표의 a:ln 끝 자식 글(a:headEnd = 시작 · a:tailEnd = 끝 - 이 순서). 화살촉을 따로 고르지 않은 선은 전과 같은 글(화살표 = arrow_ends_xml · 선 = "") ·
    고른 선(has_ends)은 끝마다 PPTX 와 같은 꼴 type · w · len(export_pptx style_line - 크기는 w = len)"""
    if not has_ends(o):
        return arrow_ends_xml(o) if o.get("shape") == "arrow" else ""
    out = ""
    for end, tag in (("start", "headEnd"), ("end", "tailEnd")):
        a = arrow_of(o, end)
        if a:
            out += f'<a:{tag} type="{a["type"]}" w="{a["size"]}" len="{a["size"]}"/>'
    return out


def ends_from_ln(head_el, tail_el):
    """가져오기 - a:headEnd · a:tailEnd 요소(없으면 None)에서 따로 고른 화살촉 {arrowStart?, arrowEnd?}.
    옛 꼴(type 만 있는 triangle - 전부터 DOCX · XLSX 가 쓰던 '<a:tailEnd type="triangle"/>')과 머리 없음은 적지 않는다(head 로 읽는다 - 전과 같은 가져오기).
    크기 = len(없으면 med - DrawingML 기본)"""
    out = {}
    for el, key in ((head_el, "arrowStart"), (tail_el, "arrowEnd")):
        if el is None:
            continue
        t = el.get("type") or "none"
        if t == "none" or t not in ARROW_TYPES:
            continue
        if t == "triangle" and el.get("w") is None and el.get("len") is None:
            continue
        ln = el.get("len")
        out[key] = {"type": t, "size": ln if ln in ARROW_SIZES else "med"}
    return out


def head_from_ends(has_head, has_tail):
    """가져오기 - a:ln 의 머리가 있나(a:headEnd · a:tailEnd 가 있고 type 이 none 이 아니다) → head "start" | "both" · 그 밖은 None(키 없음 = end).
    arrow_ends_xml 의 역 중 새로 읽는 것만 - 끝(tailEnd)만 · 둘 다 없음은 전부터의 가져오기(화살표 = 키 없음 · 선 그대로)를 바꾸지 않게 None"""
    if has_head:
        return "both" if has_tail else "start"
    return None


# 점선 표기 → DrawingML a:prstDash(DOCX 도형 선 · 그림 테두리 · XLSX 그림 테두리 · 선 같은 값) - dash · dot 은 전과 같은 값 · 그 밖(0.26.62)은 같은 이름(common.prst_dash 와 같다)
LN_DASH = {"dash": "dash", "dot": "sysDot", "sysDash": "sysDash", "sysDot": "sysDot", "dashDot": "dashDot", "lgDash": "lgDash", "lgDashDot": "lgDashDot", "lgDashDotDot": "lgDashDotDot"}
# DrawingML a:prstDash → 공용 모형 dash(가져오기 - import_pptx.DASH_FULL 과 같다: sysDot · dot = dot(옛 왕복) · sys 점쇄선은 가까운 것)
DASH_FROM = {"dash": "dash", "sysDash": "sysDash", "sysDot": "dot", "dot": "dot", "dashDot": "dashDot", "lgDash": "lgDash", "lgDashDot": "lgDashDot",
             "lgDashDotDot": "lgDashDotDot", "sysDashDot": "dashDot", "sysDashDotDot": "lgDashDotDot"}


def line_xml(b, rgb):
    """그림 테두리(border {c, w, dash}) → DrawingML a:ln 글(굵기 pt × 12700 · 단색 · 투명도 · 점선) - 페이지 DOCX 그림 · 시트 XLSX 그림이 같이 쓴다.
    rgb(색 글 | None) → ("RRGGBB" | None, a:alpha 요소 글 또는 "") - 색을 모르면(None) 기본 검정 #333333(불투명)."""
    dash = f'<a:prstDash val="{LN_DASH[b["dash"]]}"/>' if b.get("dash") in LN_DASH else ""
    lc, lc_a = rgb(b.get("c"))
    val, a = (lc, lc_a) if lc else ("333333", "")
    clr = f'<a:srgbClr val="{val}">{a}</a:srgbClr>' if a else f'<a:srgbClr val="{val}"/>'
    return f'<a:ln w="{int(float(b.get("w", 1)) * 12700)}"><a:solidFill>{clr}</a:solidFill>{dash}</a:ln>'


# 테마 색 이름(a:schemeClr val) 가운데 바탕 · 글 별칭 → 테마 표의 이름(DrawingML 의 tx1 = dk1 · bg1 = lt1 · tx2 = dk2 · bg2 = lt2)
_SCHEME_ALIAS = {"tx1": "dk1", "bg1": "lt1", "tx2": "dk2", "bg2": "lt2"}


def theme_colors(th):
    """테마 XML 글(XLSX xl/theme/theme1.xml · DOCX word/theme/theme1.xml) → 테마 색 표 {"dk1" · "lt1" · "dk2" · "lt2" · "accent1~6" · "hlink" · "folHlink": "RRGGBB"}
    (srgbClr val · sysClr lastClr) - border_from_ln 의 scheme · 시트 칸 색(sheet_import._theme_rgb)이 같이 쓴다(0.26.67 - sheet_import 에서 옮김 · 같은 식)"""
    return dict(re.findall(r'<a:(dk1|lt1|dk2|lt2|accent\d|hlink|folHlink)>.*?(?:val|lastClr)="([0-9A-Fa-f]{6})"', th, re.S))


def border_from_ln(ln, scheme=None, lost=None):
    """가져오기 - 그림 spPr 의 a:ln 요소 → 그림 테두리 {c "#RRGGBB" | "#RRGGBBAA", w 굵기 pt, dash?} 또는 None(0.26.66 - line_xml 의 역 · 페이지 DOCX · 시트 XLSX 공용).
    굵기 = w EMU ÷ 12700(소수 둘째 자리 · 정수면 정수 · w 없으면 1pt = import_pptx 와 같다 · 20pt 넘으면 20 - check_line 범위) · 색 = a:solidFill 의 a:srgbClr(+ a:alpha → 끝 두 자리 · 불투명이면 6자리) ·
    선 모양 = a:prstDash → DASH_FROM(실선 · 모르는 값은 키 없음 - sysDot 은 dot 으로 = import_pptx 와 같은 접기).
    None = ln 없음 · a:noFill · 굵기 0 · 완전 투명 · 채우기 요소 없음(스타일을 따르는 선 - 우리 내보내기는 쓰지 않는다).
    테마 색(a:schemeClr)은 scheme({"dk1": "RRGGBB", …} - 문서의 테마 표)이 있고 색 변형(lumMod 등)이 없을 때만 푼다 · 못 푼 색 · 그라데이션 · 무늬 선은 테두리를 만들지 않고
    lost(목록)에 "color" 를 더한다(호출자가 세어 경고 - 조용히 버리지 않는다)."""
    if ln is None or ln.find(f"{_A}noFill") is not None:
        return None
    try:
        emu = int(ln.get("w") or 12700)
    except ValueError:
        emu = 12700
    if emu <= 0:
        return None
    fill = ln.find(f"{_A}solidFill")
    if fill is None:
        if lost is not None and (ln.find(f"{_A}gradFill") is not None or ln.find(f"{_A}pattFill") is not None):
            lost.append("color")
        return None
    clr = next(iter(fill), None)
    tag = clr.tag.split("}")[-1] if clr is not None else ""
    base = None
    if tag == "srgbClr":
        base = clr.get("val") or ""
    elif tag == "schemeClr" and scheme and not [m for m in clr if m.tag.split("}")[-1] != "alpha"]:
        v = clr.get("val") or ""
        base = scheme.get(_SCHEME_ALIAS.get(v, v)) or ""
    if not base or not re.fullmatch(r"[0-9A-Fa-f]{6}", base):
        if lost is not None:
            lost.append("color")
        return None
    am = clr.find(f"{_A}alpha")
    try:
        a = int(am.get("val")) if am is not None else 100000
    except (TypeError, ValueError):
        a = 100000
    aa = min(255, round(a / 100000 * 255))
    w = min(20, round(emu / 12700, 2))
    if aa <= 0 or w <= 0:
        return None
    b = {"c": "#" + base.upper() + (f"{aa:02X}" if aa < 255 else ""), "w": int(w) if w == int(w) else w}
    pd = ln.find(f"{_A}prstDash")
    dash = DASH_FROM.get(pd.get("val")) if pd is not None else None
    if dash:
        b["dash"] = dash
    return b


def grad_fill_xml(angle, stops):
    """DrawingML a:gradFill - stops = [(위치 0~1, "RRGGBB", a:alpha 요소 글 또는 ""), …]"""
    gs = "".join(f'<a:gs pos="{round(p * 100000)}"><a:srgbClr val="{rgb}">{a}</a:srgbClr></a:gs>' if a else f'<a:gs pos="{round(p * 100000)}"><a:srgbClr val="{rgb}"/></a:gs>'
                 for p, rgb, a in stops)
    return f'<a:gradFill rotWithShape="1"><a:gsLst>{gs}</a:gsLst><a:lin ang="{round(angle % 360 * 60000)}" scaled="0"/></a:gradFill>'


# 개체 링크(link) 표기 - 슬라이드 요소 link 와 같다(nexa-shape.js linkSafe · setLink · 0.26.61):
#   "https://…" · "http://…" · "mailto:…"(주소) | "#대상"(문서 안 - 페이지 #책갈피 · #제목 문단 id / 시트 #탭!A1 · #A1). 앞뒤 공백 · 제어 문자 · 2000자 넘음 · 그 밖의 꼴(javascript: 등)은 받지 않는다.
#   페이지 · 시트의 그림 · 닫힌 도형 · 글 상자만(선 · 화살표 · 차트는 거절). DrawingML = 그 개체의 cNvPr(DOCX 는 wp:docPr) 안 a:hlinkClick r:id → 관계 hyperlink
LINK_MAX = 2000
HLINK_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"


def link_safe(v):
    """개체 링크 값 → 깨끗한 글 | None(빈 값 · 못 쓰는 꼴) - 화면 nexa-shape.js linkSafe 와 같은 규칙("www." 는 https:// 를 붙인다)"""
    if not isinstance(v, str):
        return None
    t = v.strip()
    if not t or len(t) > LINK_MAX or re.search(r"[\x00-\x1f\x7f]", t):
        return None
    if t[0] == "#":
        return t if len(t) > 1 else None
    if re.match(r"(?i)www\.\S", t):
        t = "https://" + t
    return t if re.match(r"(?i)(https?:|mailto:)\S", t) else None


def check_link(v, where=""):
    """개체 link 검사 - 저장 꼴은 거른 값 그대로(link_safe(v) == v) · 아니면 까닭 글 · 맞으면 None"""
    if link_safe(v) != v:
        return f"{where}: link = 'https://…' · 'mailto:…' · '#대상'(앞뒤 공백 없이 · 2000자 이하 · javascript: 등은 안 됨)"
    return None


def hlink_xml(rid):
    """그림 · 도형의 클릭 링크 a:hlinkClick(r 이름공간을 그 자리에 적는다 - 부모 문서가 r 을 선언하지 않아도 되게)"""
    return f'<a:hlinkClick xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="{rid}"/>'


def link_from_rel(target, external):
    """a:hlinkClick 이 가리키는 관계(Target · TargetMode External 여부) → 개체 link | None.
    "#…"(문서 안 - XLSX 는 TargetMode 없이 · DOCX 는 우리가 External 로 적는다)는 그대로 · 밖 주소는 External 이고 http(s) · mailto 일 때만(파일 경로 · javascript: 등은 버린다)"""
    t = (target or "").strip()
    if t.startswith("#"):
        return link_safe(t)
    return link_safe(t) if external and re.match(r"(?i)(https?:|mailto:)", t) else None
