#!/usr/bin/env python3
"""도형 '모양'의 공용 규칙(파이썬 쪽) - 페이지 개체 · 시트 도형이 같은 표기 · 같은 검사 · 같은 DrawingML 을 쓴다(화면 쪽 = nexa-shape.js · page-render.js objectSvg).

채우기(fill) 표기 - 슬라이드 요소(common.fill_spec)와 같다:
    "#RRGGBB" | "#RRGGBBAA"(끝 두 자리 = 불투명도) | 화면이 받는 색 이름(페이지 토큰)        단색
    {"gradient": {"angle": 도, "stops": [색, 색, …] 또는 [[위치 0~1, 색], …]}}              선형 그라데이션
        angle 0 = 왼 → 오 · 90 = 위 → 아래(시계 방향 - PowerPoint a:lin 과 같다) · 색만 적으면 고른 간격 · 정지점 2 ~ 8개

그림 테두리(border) 표기 - 도형 선(line)과 같은 구조(nexa-shape.js bdash · bc · bw · balpha · page-render.js borderCss):
    {"c": 색?, "w": 굵기 pt(0 < w ≤ 20)?, "dash": "solid" | "dash" | "dot"?}      필드가 없으면 테두리 없음(도형 line 과 반대)

그림자(shadow) 표기 - 슬라이드 요소와 같다(render.js shadowCss · export_pptx.apply_shadow · page-render.js shadowCss · nexa-shape.js sh* 칸):
    true | {"blur": px 0~100?, "dx": px -100~100?, "dy": px -100~100?, "color": "#RRGGBB"?, "alpha": 0~1?}
        단위 = px(96dpi) · true 와 빠진 키 = 기본값(blur 6 · dx 2 · dy 3 · #000000 · 0.3) · 색 토큰은 받지 않는다

그림 효과(effect · effectLevel) 표기 - 슬라이드 그림과 같은 이름 · 같은 값(render.js effectCss · export_pptx.apply_effect · page-render.js effectCss · nexa-shape.js 효과 칸):
    effect: "round"(둥근 모서리) | "circle"(원) | "softEdge"(부드러운 가장자리) · effectLevel: 1 | 2 | 3(없으면 2 · circle 은 쓰지 않는다)
        수준별 px(96dpi) = round 8/16/32 · softEdge 6/12/24 - 페이지 · 시트 그림만(도형은 거절 · 슬라이드의 frame · glow 는 페이지 · 시트에 없다)

그림 자르기(crop) 표기 - 슬라이드 그림과 같다(render.js elImage · export_pptx.do_image · page-render.js cropBox · cropImgCss · nexa-shape.js 자르기 칸):
    crop: [왼, 위, 오른, 아래] - 각 0 ~ 0.95 비율(숫자) · 왼 + 오른 < 1 · 위 + 아래 < 1 · 키 없음 = 자르지 않음(넷 다 0 이면 키를 지운다)
        원본 그림의 그 비율만큼을 잘라 내고 남은 부분을 상자에 채운다(PowerPoint crop · DrawingML a:srcRect 와 같은 뜻) - 페이지 · 시트 그림만(도형은 거절)

그림 투명도(opacity) 표기 - 슬라이드 그림과 같다(page-render.js objectEl · sheet.js renderDrawings · nexa-shape.js 투명도 칸):
    opacity: 숫자 0 이상 1 미만 = 그 불투명도(CSS opacity) · 1 또는 키 없음 = 불투명 - DrawingML a:blip 안 a:alphaModFix amt = round(opacity × 100000)
        페이지 · 시트 그림만(도형은 거절 - 도형의 투명도는 색 #RRGGBBAA · check_opacity · alpha_mod_xml)

화살표 머리 방향(head) 표기 - 슬라이드 선 · 화살표와 같은 이름 · 같은 값(render.js lineSvg · export_pptx.style_line · page-render.js objectSvg · nexa-shape.js 머리 칸):
    head: "none"(머리 없음) | "start"(시작에만) | "end"(끝에만) | "both"(양쪽) · 키 없음 = "end"(전부터의 화살표 - "end" 를 고르면 키를 지운다)
        DrawingML a:ln 안 a:headEnd(시작) · a:tailEnd(끝) type="triangle" - 페이지 · 시트의 화살표 도형(shape arrow)만(선 · 다른 도형 · 그림은 거절 · check_head · head_of · arrow_ends_xml)
"""
import math
import re

MAX_STOPS = 8
DASHES = ("solid", "dash", "dot")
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


IMAGE_EFFECTS = ("round", "circle", "softEdge")  # 페이지 · 시트 그림 효과(슬라이드의 frame · glow 는 없다)
EFFECT_PX = {"softEdge": (6, 12, 24), "round": (8, 16, 32)}  # 수준 1~3 의 px - export_pptx.EFFECT_PX · render.js EFFECT_PX 와 같다


def check_effect(o, where=""):
    """그림 효과 effect · effectLevel 검사 → 오류 글 또는 None(둘 다 없으면 None). where = 오류 글 앞에 붙일 자리"""
    pre = f"{where}: " if where else ""
    if "effect" in o and o["effect"] not in IMAGE_EFFECTS:
        return f"{pre}effect = {' | '.join(IMAGE_EFFECTS)}"
    if "effectLevel" in o:
        lv = o["effectLevel"]
        if "effect" not in o:
            return f"{pre}effectLevel 은 effect 가 있을 때만"
        if not isinstance(lv, int) or isinstance(lv, bool) or not 1 <= lv <= 3:
            return f"{pre}effectLevel = 1 | 2 | 3(정수)"
    return None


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


def effects_xml(shadow, effect=None, level=None):
    """그림자 + 그림 효과(softEdge) → 한 <a:effectLst> 글 · 둘 다 없으면 "".
    DrawingML effectLst 자식 순서(…, outerShdw, prstShdw, reflection, softEdge)대로 그림자 뒤에 a:softEdge rad(px × 9525 EMU - export_pptx.E 와 같은 반올림).
    softEdge 가 없으면 shadow_xml(shadow) 와 글자까지 같다"""
    sh = shadow_xml(shadow)
    if effect != "softEdge":
        return sh
    soft = f'<a:softEdge rad="{int(round(float(effect_px(effect, level)) * _EMU_PX))}"/>'
    if sh:
        return sh[:-len("</a:effectLst>")] + soft + "</a:effectLst>"
    return f"<a:effectLst>{soft}</a:effectLst>"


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


LN_DASH = {"dash": "dash", "dot": "sysDot"}  # 점선 표기 → DrawingML a:prstDash(DOCX 도형 선 · 그림 테두리 · XLSX 그림 테두리 같은 값)


def line_xml(b, rgb):
    """그림 테두리(border {c, w, dash}) → DrawingML a:ln 글(굵기 pt × 12700 · 단색 · 투명도 · 점선) - 페이지 DOCX 그림 · 시트 XLSX 그림이 같이 쓴다.
    rgb(색 글 | None) → ("RRGGBB" | None, a:alpha 요소 글 또는 "") - 색을 모르면(None) 기본 검정 #333333(불투명)."""
    dash = f'<a:prstDash val="{LN_DASH[b["dash"]]}"/>' if b.get("dash") in LN_DASH else ""
    lc, lc_a = rgb(b.get("c"))
    val, a = (lc, lc_a) if lc else ("333333", "")
    clr = f'<a:srgbClr val="{val}">{a}</a:srgbClr>' if a else f'<a:srgbClr val="{val}"/>'
    return f'<a:ln w="{int(float(b.get("w", 1)) * 12700)}"><a:solidFill>{clr}</a:solidFill>{dash}</a:ln>'


def grad_fill_xml(angle, stops):
    """DrawingML a:gradFill - stops = [(위치 0~1, "RRGGBB", a:alpha 요소 글 또는 ""), …]"""
    gs = "".join(f'<a:gs pos="{round(p * 100000)}"><a:srgbClr val="{rgb}">{a}</a:srgbClr></a:gs>' if a else f'<a:gs pos="{round(p * 100000)}"><a:srgbClr val="{rgb}"/></a:gs>'
                 for p, rgb, a in stops)
    return f'<a:gradFill rotWithShape="1"><a:gsLst>{gs}</a:gsLst><a:lin ang="{round(angle % 360 * 60000)}" scaled="0"/></a:gradFill>'
