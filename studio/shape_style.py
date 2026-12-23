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

화살촉(0.26.62) 표기 - 슬라이드 선 · 화살표와 같은 필드 · 값(render.js arrowOf · common.arrow_of · nexa-shape.js arrowRow · setArrow):
    arrowStart · arrowEnd: {"type": none | triangle | arrow | stealth | diamond | oval, "size": sm | med | lg} - 선 · 화살표 도형만(check_arrows)
        없으면 전과 같다(head 로 그린다 · 내보낸 XML 도 같다) · 있으면 a:headEnd · a:tailEnd type · w · len(ends_xml - PPTX 와 같은 꼴) · 가져오기 ends_from_ln
"""
import math
import re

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
