#!/usr/bin/env python3
"""시트 문서의 형식 검사(지금은 탭의 도형 drawings[type shape] 만) - 서버 저장 · save_deck 이 같은 함수를 쓴다.

도형 필드(docs/sheets.md): type "shape" · id(글 · 탭 안에서 겹치지 않게) · shape(rect | round | ellipse | line | arrow) · at(칸 주소) · dx·dy(px) · w·h(px)
 · fill("#RRGGBB" | "#RRGGBBAA") · line(null = 선 없음 | {c, w(pt 0~20), dash: solid | dash | dot | sysDash | sysDot | dashDot | lgDash | lgDashDot | lgDashDotDot - 0.26.62}) · rot(도) · radius(px ≥ 0 · rect | round) · shadow(true | {blur, dx, dy, color, alpha} px - shape_style.check_shadow) · text(글)
 · flip(true · 선·화살표) · head(none | start | end | both - 화살표만 · 머리 방향 · 없으면 end · shape_style.check_head) · arrowStart · arrowEnd({type, size} - 선 · 화살표 · 0.26.62 · shape_style.check_arrows). 선·화살표는 채움·회전·모서리·그림자·글이 없고 w·h 는 한쪽이 0 이어도 된다(둘 다 0 은 안 됨).
그림(type image · 옛 문서의 type 없는 항목)은 테두리 border({c: #RRGGBB | #RRGGBBAA, w(pt 0 < w ≤ 20), dash} - 없으면 테두리 없음) · 그림자 shadow(도형과 같은 표기)
· 효과 effect(round | circle | softEdge | frame | glow) · effectLevel(1 | 2 | 3) · effectColor · frameColor · frameWidth(shape_style.check_effect) · 톤 tone(gray | blur | dim | sepia - 0.26.63) · 자르기 crop([왼, 위, 오른, 아래] 비율 0~0.95 - shape_style.check_crop)
· 투명도 opacity(0~1 - 1 미만 = 그 불투명도 · shape_style.check_opacity)만 검사하고,
모르는 종류는 검사하지 않는다(전부터 있던 문서를 막지 않는다). 닫힌 도형의 효과 effect(glow | softEdge · 0.26.63)는 check_effect(shape) 로 본다. 도형의 모르는 필드도 막지 않는다(border · crop · opacity · tone 은 그림 것이라 거절 · head 는 화살표 것이라 그 밖의 도형 · 그림은 거절).
"""
import re

import shape_style

SHAPES = shape_style.shape_kinds("sheet")  # rect · round · ellipse · line · arrow(목록은 shape_style.SHAPE_KINDS 한 곳)
LINES = shape_style.shape_kinds("sheet", "line")  # line · arrow
DASH = shape_style.DASHES  # 도형 선 모양 - 0.26.62 부터 슬라이드와 같은 9가지(shape_style.DASHES · 칸 테두리는 BD_DASH 따로)
_CELL = re.compile(r"^[A-Za-z]{1,3}[1-9][0-9]{0,6}$")
_COLOR = re.compile(r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")


def _num(v, lo, hi):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi


def check_shape(d, where):
    """도형 하나 → 오류 글 또는 None"""
    w = f"{where} 도형 {d.get('id') or '(id 없음)'}"
    if not isinstance(d.get("id"), str) or not d["id"].strip():
        return f"{where} 도형: id(글)가 있어야 한다"
    if d.get("shape") not in SHAPES:
        return f"{w}: shape = {' | '.join(SHAPES)}"
    lined = d["shape"] in LINES
    if "at" in d and (not isinstance(d["at"], str) or not _CELL.match(d["at"])):
        return f"{w}: at 은 칸 주소(예 B3)"
    for k in ("dx", "dy"):
        if k in d and not _num(d[k], -100000, 100000):
            return f"{w}: {k}(px)"
    for k in ("w", "h"):
        if k in d and not _num(d[k], 0, 100000):
            return f"{w}: {k}(px 0 이상)"
    if lined:
        if not d.get("w") and not d.get("h"):
            return f"{w}: 선은 w·h 가 둘 다 0 일 수 없다"
        for k in ("fill", "rot", "radius", "shadow", "text", "flipH", "flipV", "link"):  # 좌우 · 상하 뒤집기 · 개체 링크(0.26.61)는 닫힌 도형 · 그림만(선의 기울기는 flip)
            if k in d:
                return f"{w}: 선·화살표에는 {k} 를 쓰지 않는다"
        if "line" in d and d["line"] is None:
            return f"{w}: 선·화살표의 line 은 없앨 수 없다"
    else:
        for k in ("w", "h"):
            if k in d and d[k] <= 0:
                return f"{w}: {k} 는 0 보다 커야 한다"
        if "flip" in d:
            return f"{w}: flip 은 선·화살표만"
    if "fill" in d and (d["fill"] is None or shape_style.check_fill(d["fill"], lambda c: bool(_COLOR.match(c)))):
        return f"{w}: fill = #RRGGBB | #RRGGBBAA | {{gradient: {{angle, stops: [색, …]}}}}"
    ln = d.get("line")
    if ln is not None:
        if not isinstance(ln, dict):
            return f"{w}: line = {{c, w, dash}} 또는 null"
        if "c" in ln and (not isinstance(ln["c"], str) or not _COLOR.match(ln["c"])):
            return f"{w}: line.c = #RRGGBB | #RRGGBBAA"
        if "w" in ln and not _num(ln["w"], 0, 20):
            return f"{w}: line.w(pt 0~20)"
        if ln.get("dash", "solid") not in DASH:
            return f"{w}: line.dash = {' | '.join(DASH)}"
    if "rot" in d and not _num(d["rot"], -3600, 3600):
        return f"{w}: rot(도)"
    if "radius" in d and (d["shape"] not in ("rect", "round") or not _num(d["radius"], 0, 100000)):
        return f"{w}: radius(px 0 이상 · rect | round 만)"
    if "shadow" in d:
        e = shape_style.check_shadow(d["shadow"], w)
        if e:
            return e
    if "flip" in d and d["flip"] is not True:
        return f"{w}: flip = true"
    for k in ("flipH", "flipV"):  # 좌우 · 상하 뒤집기(0.26.59 - 슬라이드와 같은 필드 · 켤 때만 true)
        if k in d and d[k] is not True:
            return f"{w}: {k} = true"
    if "text" in d and not isinstance(d["text"], str):
        return f"{w}: text 는 글"
    if "link" in d:  # 개체 링크(0.26.61 - 슬라이드 요소 · 페이지 개체와 같은 표기 · shape_style.check_link)
        e = shape_style.check_link(d["link"], w)
        if e:
            return e
    if "border" in d:
        return f"{w}: border 는 그림만(도형의 선은 line)"
    if any(k in d for k in shape_style.FX_KEYS):  # 도형 효과(glow · softEdge · 수준 · 빛 색 - 0.26.63 · 슬라이드 도형 · 페이지 도형과 같은 표기) - 닫힌 도형만
        if lined:
            return f"{w}: 선·화살표에는 effect 를 쓰지 않는다"
        e = shape_style.check_effect(d, w, shape=True)
        if e:
            return e
    if "tone" in d:
        return f"{w}: tone 은 그림만(도형에는 쓰지 않는다)"
    if "crop" in d:
        return f"{w}: crop 은 그림만(도형에는 쓰지 않는다)"
    if "opacity" in d:
        return f"{w}: opacity 는 그림만(도형의 투명도는 채움 · 선 색 #RRGGBBAA)"
    if "head" in d:  # 화살표 머리 방향 - 화살표만 · 페이지 · 슬라이드 화살표와 같은 표기(shape_style.check_head)
        if d["shape"] != "arrow":
            return f"{w}: head 는 화살표(shape arrow)만"
        e = shape_style.check_head(d, w)
        if e:
            return e
    if "arrowStart" in d or "arrowEnd" in d:  # 화살촉 종류 · 크기(0.26.62 - 선 · 화살표만 · 페이지 · 슬라이드와 같은 표기 · shape_style.check_arrows)
        if d["shape"] not in ("line", "arrow"):
            return f"{w}: arrowStart · arrowEnd 는 선 · 화살표(shape line | arrow)만"
        e = shape_style.check_arrows(d, w)
        if e:
            return e
    return None


BD_DASH = (None, "solid", "dash", "dot")


def check_bd(bd):
    """칸 테두리(셀 키 bd) → 오류 글 또는 None - 변 객체 {c, w(pt), dash} 만 가볍게 본다(색 글 · "line" · true 등 옛 꼴은 그대로 받는다).
    w 는 0 이상 수 · dash 는 dash | dot(| solid) · c 는 글"""
    if not isinstance(bd, dict):
        return None
    for k, v in bd.items():
        if not isinstance(v, dict):
            continue
        if "w" in v and not _num(v["w"], 0, 20):
            return f"bd.{k}.w 는 0~20 의 수(pt)"
        if v.get("dash") not in BD_DASH:
            return f"bd.{k}.dash 는 dash | dot"
        if "c" in v and v["c"] is not None and not isinstance(v["c"], str):
            return f"bd.{k}.c 는 색 글(팔레트 이름 · #RRGGBB)"
    return None


CHART_KINDS = ("column", "stackedColumn", "stackedColumn100", "bar", "stackedBar", "stackedBar100", "line", "area", "combo", "pie", "doughnut")  # render.js chartKinds 와 같다


def check_chart(d):
    """시트 차트 개체의 꼴 - 오류 글 | None."""
    if d.get("chart") is not None and d.get("chart") not in CHART_KINDS:
        return f"chart 는 {' · '.join(CHART_KINDS)} 중 하나"
    if "range" in d and not isinstance(d["range"], str):
        return "range 는 글(예: A1:D6 · '탭'!A1:D6)"
    if "series" in d and not isinstance(d["series"], list):
        return "series 는 목록([{name, values}])"
    if "colors" in d and not (isinstance(d["colors"], list) and all(c is None or isinstance(c, str) for c in d["colors"])):
        return "colors 는 색 글의 목록(null = 기본 색)"
    return None


def validate(deck):
    """시트 문서 → 오류 글 또는 None. 탭마다 drawings 가 목록인지, 도형이 형식에 맞는지, 도형 id 가 탭 안에서 겹치지 않는지 · 칸 테두리 bd 의 변 객체 꼴"""
    for i, t in enumerate(deck.get("sheets") or []):
        if isinstance(t, dict) and isinstance(t.get("cells"), dict):
            for ref, c in t["cells"].items():
                if isinstance(c, dict) and "bd" in c:
                    e = check_bd(c["bd"])
                    if e:
                        return f"탭 {t.get('name') or t.get('id') or i + 1} 칸 {ref}: {e}"
                if isinstance(c, dict) and "farRef" in c and not isinstance(c["farRef"], str):  # 한도 밖 참조 표지(PG-232) = 가져온 수식 글
                    return f"탭 {t.get('name') or t.get('id') or i + 1} 칸 {ref}: farRef 는 수식 글"
        if not isinstance(t, dict) or "drawings" not in t:
            continue
        where = f"탭 {t.get('name') or t.get('id') or i + 1}"
        ds = t["drawings"]
        if not isinstance(ds, list):
            return f"{where}: drawings 는 목록"
        seen = set()
        for d in ds:
            if not isinstance(d, dict):
                return f"{where}: drawings 의 항목은 객체"
            if d.get("type") == "chart":  # 차트 - 종류 · 데이터 범위 · 계열(범위가 없을 때)의 꼴만(나머지 필드는 슬라이드 차트와 같은 뜻 · sheet_chart.py)
                e = check_chart(d)
                if e:
                    return f"{where} 차트 {d.get('id') or '(id 없음)'}: {e}"
                continue
            if d.get("type") != "shape":
                if d.get("type") in (None, "image") and "border" in d:  # 그림 테두리만 본다(그림의 다른 필드는 전처럼 막지 않는다)
                    e = shape_style.check_line(d["border"], lambda c: bool(_COLOR.match(c)))
                    if e:
                        return f"{where} 그림 {d.get('id') or '(id 없음)'}: border: {e}"
                if d.get("type") in (None, "image") and "shadow" in d:  # 그림 그림자 - 도형과 같은 표기
                    e = shape_style.check_shadow(d["shadow"], f"{where} 그림 {d.get('id') or '(id 없음)'}")
                    if e:
                        return e
                if d.get("type") in (None, "image") and any(k in d for k in shape_style.FX_KEYS):  # 그림 효과(액자 · 빛 · 색 · 두께 0.26.63) - 페이지 그림 개체 · 슬라이드 그림과 같은 표기
                    e = shape_style.check_effect(d, f"{where} 그림 {d.get('id') or '(id 없음)'}")
                    if e:
                        return e
                if d.get("type") in (None, "image") and "tone" in d:  # 그림 톤(0.26.63) - 페이지 그림 개체 · 슬라이드 그림과 같은 표기
                    e = shape_style.check_tone(d, f"{where} 그림 {d.get('id') or '(id 없음)'}")
                    if e:
                        return e
                if d.get("type") in (None, "image") and "crop" in d:  # 그림 자르기 - 페이지 그림 개체 · 슬라이드 그림과 같은 표기
                    e = shape_style.check_crop(d, f"{where} 그림 {d.get('id') or '(id 없음)'}")
                    if e:
                        return e
                if d.get("type") in (None, "image") and "opacity" in d:  # 그림 투명도 - 페이지 그림 개체 · 슬라이드 그림과 같은 표기
                    e = shape_style.check_opacity(d, f"{where} 그림 {d.get('id') or '(id 없음)'}")
                    if e:
                        return e
                if d.get("type") in (None, "image") and "rot" in d and not _num(d["rot"], -3600, 3600):  # 그림 회전(0.26.59) - 도형과 같은 표기(도 · 시계 방향)
                    return f"{where} 그림 {d.get('id') or '(id 없음)'}: rot(도)"
                if d.get("type") in (None, "image") and any(k in d and d[k] is not True for k in ("flipH", "flipV")):  # 그림 뒤집기 - 도형과 같은 표기
                    return f"{where} 그림 {d.get('id') or '(id 없음)'}: flipH · flipV = true"
                if d.get("type") in (None, "image") and "link" in d:  # 그림 개체 링크(0.26.61) - 도형과 같은 표기
                    e = shape_style.check_link(d["link"], f"{where} 그림 {d.get('id') or '(id 없음)'}")
                    if e:
                        return e
                if d.get("type") in (None, "image") and "head" in d:  # 화살표 머리 방향은 화살표 도형만(그림에는 없다)
                    return f"{where} 그림 {d.get('id') or '(id 없음)'}: head 는 화살표(shape arrow)만"
                continue
            e = check_shape(d, where)
            if e:
                return e
            if d["id"] in seen:
                return f"{where}: 도형 id '{d['id']}' 가 겹친다"
            seen.add(d["id"])
    return None
