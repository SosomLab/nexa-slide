#!/usr/bin/env python3
"""도형 '모양'의 공용 규칙(파이썬 쪽) - 페이지 개체 · 시트 도형이 같은 표기 · 같은 검사 · 같은 DrawingML 을 쓴다(화면 쪽 = nexa-shape.js · page-render.js objectSvg).

채우기(fill) 표기 - 슬라이드 요소(common.fill_spec)와 같다:
    "#RRGGBB" | "#RRGGBBAA"(끝 두 자리 = 불투명도) | 화면이 받는 색 이름(페이지 토큰)        단색
    {"gradient": {"angle": 도, "stops": [색, 색, …] 또는 [[위치 0~1, 색], …]}}              선형 그라데이션
        angle 0 = 왼 → 오 · 90 = 위 → 아래(시계 방향 - PowerPoint a:lin 과 같다) · 색만 적으면 고른 간격 · 정지점 2 ~ 8개

그림 테두리(border) 표기 - 도형 선(line)과 같은 구조(nexa-shape.js bdash · bc · bw · balpha · page-render.js borderCss):
    {"c": 색?, "w": 굵기 pt(0 < w ≤ 20)?, "dash": "solid" | "dash" | "dot"?}      필드가 없으면 테두리 없음(도형 line 과 반대)
"""
MAX_STOPS = 8
DASHES = ("solid", "dash", "dot")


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
