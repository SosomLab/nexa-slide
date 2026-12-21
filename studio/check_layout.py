# -*- coding: utf-8 -*-
"""레이아웃 검사 — 덱 JSON 만 읽어 슬라이드마다 겹침·넘침·최소 글자 크기·슬라이드 밖·고정폭 정렬을 찾는다 (DB·서버 불필요).

    python3 studio/check_layout.py --workspace <작업 공간> ch00            # 사람이 읽는 목록, ERROR 가 있으면 종료 코드 1
    python3 studio/check_layout.py --workspace <작업 공간> ch00 --json     # JSON(편집기·세션용)
    python3 studio/check_layout.py --workspace <작업 공간>                 # 모든 덱

규칙 (id 는 Genspark check_slide_layout 형식을 본떴다 — research 노트 7절)
    t1.overlap.text-text     글자가 있는 두 요소의 "글자 영역"이 겹침          ERROR(작은 쪽의 10% 이상) / WARNING
    t1.overlap.text-crosses-border  글자 영역이 도형(면·테두리 있는 상자) 경계에 걸침(일부만 안)   WARNING
    t2.cutoff.container      글자 영역이 그것을 담은 도형 밖으로 나감(글자 시작점이 들어 있는 가장 작은 도형 기준)   WARNING
    t2.cutoff.spill          글자가 상자보다 김(줄 수 추정) · 줄바꿈 없는 줄이 폭을 넘음   ERROR(15% 이상) / WARNING
    t3.offslide              요소가 슬라이드(1280×720) 밖으로 나감               ERROR
    t4.font.min              글자 크기가 역할별 최소 pt 보다 작음(pt = px × 0.75)  ERROR
    t5.mono.align            실행계획(plan)의 | 열 위치가 줄마다 다름(강조 표시를 뺀 원문 기준)   WARNING
    t6.contrast.low          글자색과 바탕(요소 채우기, 없으면 슬라이드 배경)의 명도 대비 < 3:1(WCAG 큰 글씨 기준)   WARNING
    t7.alt.missing           그림(image)에 대체 텍스트(alt)가 없음 - 접근성   INFO

기준값(최소 pt)은 템플릿(templates/<이름>/template.json "check")에 있다. 작업 공간은 제외 대상만 고른다:
    nexa-slide.json  "check": {"ignore": ["t5.mono.align"], "ignoreSlides": {"ch00": ["s12"]}}

추정의 한계: 줄바꿈은 어절 단위(keep-all)로 글꼴 폭을 재서 흉내 낸다(Pillow 가 있으면 실제 글꼴). 표·글머리 높이는 근사.
화면·PPT 의 최종 확인은 compare.py(PowerPoint 렌더 대조)로 한다.
"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import palette  # noqa: E402
from common import CELL_PADX, CONFIG, DECKS, TEMPLATE, code_lines, color, font_role, load_deck, plain, safe_id, table_grid, text_width, use_fonts  # noqa: E402

W, H = 1280, 720
CHK = CONFIG.get("check", {})  # 작업 공간은 제외 대상(ignore·ignoreSlides)만 고른다 — 기준값은 템플릿
MIN_PT = {"default": 9, "footnotes": 7, **TEMPLATE.get("check", {}).get("minFontPt", {})}
IGNORE = set(CHK.get("ignore", []))
IGNORE_SLIDES = CHK.get("ignoreSlides", {})
TEXT_TYPES = ("text", "pill", "rect", "ellipse", "shape")
_PLAN_MARK = re.compile(r"\[\[(?:ok:|warn:)?(.+?)\]\]")


def _pad(el, d=0):
    p = el.get("pad", d)
    if isinstance(p, (int, float)):
        return [p] * 4
    p = list(p) + [0] * (4 - len(p))
    return p


def _wrap_count(line, size, bold, mono, width):
    """한 단락이 width 안에서 몇 줄이 되는지 — 어절 단위로 채운다(keep-all). 한 어절이 폭보다 길면 그 안에서 끊긴다."""
    if width <= 0:
        return 1
    words = plain(line).split(" ")
    n, cur = 1, 0.0
    sp = text_width(" ", size, bold, mono)
    for w in words:
        ww = text_width(w, size, bold, mono)
        add = ww if cur == 0 else sp + ww
        if cur + add <= width + 0.5:
            cur += add
        elif cur == 0:  # 어절 하나가 폭보다 김
            k = math.ceil(ww / width)
            n += k - 1
            cur = ww - (k - 1) * width
        else:
            n += 1
            cur = ww
            if ww > width:
                k = math.ceil(ww / width)
                n += k - 1
                cur = ww - (k - 1) * width
    return n


def text_extent(el):
    """글자 요소의 실제 글자 영역 [x, y, w, h] 과 필요한 높이·넓이 — 상자 안 정렬(align·valign)을 따른다."""
    t = el["type"]
    size = float(el.get("size") or 20)
    lh = float(el.get("lineHeight") or (1.4 if t == "text" else 1.2))
    bold = bool(el["bold"]) if "bold" in el else t == "pill"
    mono = font_role(el.get("font")) == "mono"  # "code" 도 고정폭(render.js fontRole 와 같은 규칙)
    wrap = el["wrap"] if "wrap" in el else t in ("text", "rect", "shape")
    align = el.get("align") or ("center" if t in ("pill", "ellipse", "shape") else "left")
    valign = el.get("valign") or ("top" if t == "text" else "middle")
    from common import text_pad_effective
    pt, pr, pb, pl = text_pad_effective(el)  # 도형 글 영역 들여넣기 포함(편집기·PPTX 와 같다)
    ox = oy = 0
    bw, bh = el["w"], el["h"]
    if t == "shape":  # 도형의 글 영역(프리셋 글 상자) - 상자 전체가 아니다
        from common import shape_text_rect
        l0, t0, r0, b0 = shape_text_rect(el.get("shape"), float(el["w"]), float(el["h"]))
        ox, oy, bw, bh = l0, t0, r0 - l0, b0 - t0
    iw, ih = bw - pl - pr, bh - pt - pb
    lines = str(el.get("text") or "").split("\n")
    from common import para_spec
    ps = para_spec(el)  # 문단 앞 · 뒤 간격 · 들여쓰기(있을 때만 더한다 - 없으면 전과 같은 값)
    ind = ps["marL"] + max(0.0, ps["first"])
    widths = [text_width(ln, size, bold, mono) + ind if ind else text_width(ln, size, bold, mono) for ln in lines]
    n = sum(_wrap_count(ln, size, bold, mono, iw - ind if ind else iw) for ln in lines) if wrap else len(lines)
    need_h = n * size * lh + ps["before"] * max(0, len(lines) - 1) + ps["after"] * len(lines) if ps["before"] or ps["after"] else n * size * lh  # 첫 문단 앞 간격 없음(PowerPoint)
    need_w = max(widths) if widths else 0
    cw = min(need_w, iw) if wrap else need_w
    ch = need_h
    x0 = el["x"] + ox + pl + {"left": 0, "center": (iw - cw) / 2, "right": iw - cw}.get(align, 0)
    y0 = el["y"] + oy + pt + {"top": 0, "middle": (ih - ch) / 2, "bottom": ih - ch}.get(valign, 0)
    return [x0, y0, cw, ch], need_h, need_w, iw, ih, wrap


def _inter(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return (x1, y1, x2 - x1, y2 - y1) if x2 > x1 and y2 > y1 else None


TABLE_LINE = 1.4  # 표 칸의 줄 간격 - render.js elTable · export_pptx do_table 과 같은 값
TABLE_ROW_PAD = 4  # 줄 높이에 더하는 위아래 여유(px)


def table_row_need(el):
    """표(table · plan-table)의 행마다 **칸의 글이 다 들어가는 데 필요한 높이**(px)와 지금 행 높이 → (need[], rowH[]).
    한 기준: 행 높이 = max(모델, 이 값). 빌드(build_deck)·글자 배율(scale_fonts)이 이 값으로 행을 늘리고, 검사(t2.cutoff.cell)가 이 값으로 넘침을 잡는다.
    줄 수 = 칸 너비(열 너비 - 좌우 여백)에서 어절 단위로 나눈 줄(지금 글꼴 세트의 글꼴 파일로 잰다) · 줄 높이 = 글자 크기 × 1.4"""
    g = table_grid(el)
    size = float(g["size"])
    need = []
    for row in g["cells"]:
        n = max((sum(_wrap_count(ln, size, c["bold"], c["font"] == "mono", g["colW"][j] - 2 * CELL_PADX) for ln in str(c["text"] or "").split("\n")) for j, c in enumerate(row)), default=1)
        need.append(n * size * TABLE_LINE + TABLE_ROW_PAD)
    return need, list(g["rowH"])


def table_auto_cols(el):
    """이 표의 열 너비를 엔진이 정하는가 - type table 이고 colMode 가 "manual" 이 아니며(없으면 자동) 병합 칸이 없을 때.
    사용자가 열 경계를 끌면 편집기가 colMode "manual" 을 적는다(그 뒤로는 건드리지 않는다). 메뉴 "열 너비 자동"이 그 표시를 지운다"""
    return el.get("type") == "table" and el.get("colMode") != "manual" and not el.get("merge") and bool(el.get("rows"))


def table_col_fit(el):
    """표의 열 너비를 **내용에 맞춰** 나눈다 → 열마다 px(합 = 표 너비) 또는 None(자동이 아님 · 잴 수 없음).
    짧은 열(글이 한 줄에 다 들어가는 열)은 그 폭만큼만, 남는 너비는 글이 긴 열에 글 양(한 줄로 쓴 폭)에 비례해 준다 - 줄 수가 고르게 줄어 표가 가장 낮아진다.
    어떤 열도 "가장 긴 낱말 + 좌우 여백"보다 좁아지지 않는다(낱말 가운데에서 끊기지 않게). 글꼴은 지금 글꼴 세트의 파일로 잰다(행 높이 맞춤과 같은 측정)"""
    if not table_auto_cols(el):
        return None
    g = table_grid(el)
    size, cells, total = float(g["size"]), g["cells"], float(sum(g["colW"]))
    nc = len(g["colW"])
    if nc < 2 or total <= 0:
        return None
    pad = 2 * CELL_PADX + 2
    nat, low = [0.0] * nc, [0.0] * nc
    for row in cells:
        for j, c in enumerate(row[:nc]):
            mono = c["font"] == "mono"
            for ln in str(c["text"] or "").split("\n"):
                t = plain(ln)
                nat[j] = max(nat[j], text_width(t, size, c["bold"], mono))
                for wd in t.split():
                    low[j] = max(low[j], text_width(wd, size, c["bold"], mono))
    nat = [max(n, size) + pad for n in nat]  # 빈 열도 글자 하나만큼은
    low = [min(max(m, size) + pad, n) for m, n in zip(low, nat)]
    if sum(nat) <= total:  # 모두 한 줄에 들어간다 - 남는 너비를 글 양에 비례해 나눠 준다
        out = [n * total / sum(nat) for n in nat]
    else:
        # 좁은 열부터 "제 폭"을 주고(남은 열들의 평균 몫보다 작으면), 나머지는 글 양에 비례 - 다만 가장 긴 낱말보다 좁지 않게(모자라면 다른 열에서 덜어 온다)
        order, fixed, left = sorted(range(nc), key=lambda j: nat[j]), {}, total
        for k, j in enumerate(order):
            if nat[j] <= left / (nc - k):
                fixed[j] = nat[j]
                left -= nat[j]
            else:
                break
        rest = [j for j in range(nc) if j not in fixed]
        out = [fixed.get(j, 0.0) for j in range(nc)]
        for _ in range(nc):  # 낱말 폭 아래로 내려간 열을 그 폭에 묶고 나머지를 다시 나눈다
            wsum = sum(nat[j] for j in rest)
            for j in rest:
                out[j] = left * nat[j] / wsum if wsum else left / max(len(rest), 1)
            short = [j for j in rest if out[j] < low[j] - 0.5]
            if not short or len(short) == len(rest):
                break
            for j in short:
                out[j] = low[j]
                left -= low[j]
                rest.remove(j)
    px = [max(1, round(v)) for v in out]
    px[px.index(max(px))] += round(total) - sum(px)  # 반올림 차이는 가장 넓은 열에
    return px


def _issue(rule, sev, slide, n, els, box, msg, **detail):
    return {"rule": rule, "severity": sev, "slide": slide["id"], "n": n, "elements": els,
            "box": [round(v) for v in box] if box else None, "message": msg, "detail": detail}


def _snip(el):
    return plain(str(el.get("text") or "")).replace(chr(10), " ")[:60]


def _contains(outer, inner, tol=1):
    return (inner[0] >= outer[0] - tol and inner[1] >= outer[1] - tol and
            inner[0] + inner[2] <= outer[0] + outer[2] + tol and inner[1] + inner[3] <= outer[1] + outer[3] + tol)


_lum = palette.lum  # 상대 휘도(WCAG) - 공식은 palette.py 한 곳에(템플릿 마법사의 대비 경고와 같은 값)


def contrast(fg, bg):
    """토큰·#hex 두 색의 대비(1~21). 색이 아니면 None."""
    return palette.contrast(color(fg), color(bg))


def _fill_hex(v):
    """채우기 값 중 대비를 잴 수 있는 단색 - 토큰·#hex·{color}. 그라데이션·투명도 낮은 것은 None"""
    if isinstance(v, dict):
        if v.get("gradient") or (v.get("alpha") is not None and float(v.get("alpha") or 1) < 0.6):
            return None
        v = v.get("color")
    if not isinstance(v, str) or not v:
        return None
    if v.startswith("#") and len(v) == 9 and int(v[7:9], 16) < 153:  # #RRGGBBAA 60% 미만
        return None
    return v


def check_slide(slide, n):
    # 자리표시 {page} 는 **그려질 값**(그 장의 쪽 번호 n - render.js · common.py 의 치환과 같다)으로 바꿔서 잰다.
    #   자리표시 글자 그대로(6글자) 재면 쪽 번호 꼬리표가 장마다 "한 줄 폭 넘침"으로 잡혀 진짜 경고가 묻힌다(engine-request #29)
    if any("{page}" in str(e.get("text") or "") for e in slide.get("elements", [])):
        slide = {**slide, "elements": [({**e, "text": e["text"].replace("{page}", str(n))} if isinstance(e.get("text"), str) and "{page}" in e["text"] else e)
                                       for e in slide.get("elements", [])]}
    out = []
    textual = []
    bg = slide.get("bg", "surface")
    if bg and not isinstance(bg, str):  # 배경 객체(그라데이션 · 그림) - 대비는 대표 색(단색 · 첫 정지점)으로, 그림이면 재지 않는다
        from common import bg_spec
        b = bg_spec(bg)
        bg = b["color"] if b["kind"] == "solid" else b["stops"][0][1] if b["kind"] == "gradient" else None
    for el in slide.get("elements", []):  # t6 대비 · t7 대체 텍스트
        t = el.get("type")
        if el.get("role") == "decor":
            continue
        box = [el.get("x", 0), el.get("y", 0), el.get("w", 0), el.get("h", 0)]
        if t == "image" and not str(el.get("alt") or "").strip() and not el.get("mermaid"):
            out.append(_issue("t7.alt.missing", "INFO", slide, n, [el["id"]], box, f"{el['id']}(image) 대체 텍스트 없음 - 속성 '대체 텍스트'"))
        if t in TEXT_TYPES and str(el.get("text") or "").strip():
            fg = el.get("color") or "on-surface"
            back = _fill_hex(el.get("fill")) if el.get("fill") else bg
            c = contrast(fg, back) if back else None
            if c is not None and c < 3.0:
                out.append(_issue("t6.contrast.low", "WARNING", slide, n, [el["id"]], box,
                                  f"{el['id']}({t}) 글자색 {fg} · 바탕 {back} 대비 {c:.1f}:1 < 3:1", ratio=round(c, 2), fg=fg, bg=back))
    # 장식(role "decor" — 템플릿 구조 부품의 테두리·흐린 쪽번호·띠)은 검사하지 않는다
    shapes = [e for e in slide.get("elements", []) if e.get("type") in ("rect", "ellipse", "pill") and (e.get("fill") or e.get("stroke"))
              and e.get("role") != "decor"]
    for el in slide.get("elements", []):
        t = el.get("type")
        if t in ("line", "arrow", "curve") or el.get("role") == "decor":
            continue
        box = [el.get("x", 0), el.get("y", 0), el.get("w", 0), el.get("h", 0)]
        # t3 슬라이드 밖
        if box[0] < -1 or box[1] < -1 or box[0] + box[2] > W + 1 or box[1] + box[3] > H + 1:
            out.append(_issue("t3.offslide", "ERROR", slide, n, [el["id"]], box,
                              f"{el['id']}({t}) 가 슬라이드 밖으로 나감", x=box[0], y=box[1], right=box[0] + box[2], bottom=box[1] + box[3]))
        # t4 최소 글자 크기
        sizes = []
        if t in TEXT_TYPES and el.get("text"):
            sizes.append(("", float(el.get("size") or (14 if t == "pill" else 20))))
        elif t == "bullets":
            sizes += [("", float(el.get("size") or 20))]
            if any(isinstance(i, dict) and i.get("sub") for i in el.get("items", [])):
                sizes.append(("하위 ", float(el.get("subSize") or 17)))
        elif t in ("table", "plan", "plan-table", "code"):
            sizes.append(("", float(el.get("size") or {"code": 15, "plan": 14}.get(t, 16))))
        elif t == "table-obj":  # 표 객체 - style.size 와 셀·행 단위 size 중 가장 작은 것
            st = el.get("style") or {}
            ss = [float(st.get("size") or 16)]
            for r in el.get("rows") or []:
                if isinstance(r, dict):
                    if r.get("size"):
                        ss.append(float(r["size"]))
                    for c in r.get("cells") or []:
                        if isinstance(c, dict) and c.get("size"):
                            ss.append(float(c["size"]))
            sizes.append(("", min(ss)))
        role = el.get("role") or "default"
        lim = MIN_PT.get(role, MIN_PT["default"])
        for label, px in sizes:
            if px * 0.75 + 1e-6 < lim:
                out.append(_issue("t4.font.min", "ERROR", slide, n, [el["id"]], box,
                                  f"{el['id']}({t}{'·' + role if role != 'default' else ''}) {label}글자 {px:g}px = {px * 0.75:g}pt < 최소 {lim:g}pt",
                                  px=px, pt=round(px * 0.75, 2), min_pt=lim, role=role))
        # t2 넘침 (글자 상자)
        if t in TEXT_TYPES and el.get("text"):
            ext, need_h, need_w, iw, ih, wrap = text_extent(el)
            textual.append((el, ext))
            if need_h > ih + 2:
                over = (need_h - ih) / max(ih, 1)
                out.append(_issue("t2.cutoff.spill", "ERROR" if over >= 0.15 else "WARNING", slide, n, [el["id"]], box,
                                  f"{el['id']}({t}) 글자 높이 {need_h:.0f}px > 상자 {ih:.0f}px (+{over:.0%})",
                                  need=round(need_h), have=round(ih), axis="y"))
            if not wrap and need_w > iw + 2:
                over = (need_w - iw) / max(iw, 1)
                out.append(_issue("t2.cutoff.spill", "ERROR" if over >= 0.15 else "WARNING", slide, n, [el["id"]], box,
                                  f"{el['id']}({t}) 한 줄 폭 {need_w:.0f}px > 상자 {iw:.0f}px (+{over:.0%})",
                                  need=round(need_w), have=round(iw), axis="x"))
        elif t in ("table", "plan-table"):  # t2 넘침(표 칸) - 칸의 글이 행 높이를 넘으면 화면에서 이웃 행과 겹친다(PowerPoint 는 행이 저절로 늘어 표가 길어진다)
            try:
                need, have = table_row_need(el)
            except Exception:  # noqa: BLE001 - 깨진 표는 다른 규칙이 잡는다
                need, have = [], []
            bad = [(i, nd, rh) for i, (nd, rh) in enumerate(zip(need, have)) if nd > rh + 2]
            if bad:
                i, nd, rh = max(bad, key=lambda x: x[1] - x[2])
                over = (nd - rh) / max(rh, 1)
                out.append(_issue("t2.cutoff.cell", "ERROR" if over >= 0.15 else "WARNING", slide, n, [el["id"]], box,
                                  f"{el['id']}({t}) 행 {len(bad)}개의 글이 행 높이를 넘침 - 가장 큰 것: {i + 1}행 글 {nd:.0f}px > 행 {rh:.0f}px (+{over:.0%}) · 행 높이를 글에 맞추거나(↕) 내용을 줄인다",
                                  need=round(nd), have=round(rh), axis="y", rows=[b[0] for b in bad]))
        elif t in ("code", "plan"):
            size = float(el.get("size") or (15 if t == "code" else 14))
            lh = float(el.get("lineHeight") or (1.6 if t == "code" else 1.5))
            nl = len(code_lines(el)) if t == "code" else len(str(el.get("text") or "").split("\n"))
            pad = 24 if t == "code" else sum(_pad(el, [16, 18, 16, 18])[0::2])
            need_h = nl * size * lh + pad
            if need_h > el["h"] + 2:
                over = (need_h - el["h"]) / max(el["h"], 1)
                out.append(_issue("t2.cutoff.spill", "ERROR" if over >= 0.15 else "WARNING", slide, n, [el["id"]], box,
                                  f"{el['id']}({t}) {nl}줄 높이 {need_h:.0f}px > 상자 {el['h']}px", need=round(need_h), have=el["h"], axis="y"))
            if t == "plan":  # t5 고정폭 정렬
                cols = []
                for ln in str(el.get("text") or "").split("\n"):
                    raw = _PLAN_MARK.sub(r"\1", ln)
                    if raw.lstrip().startswith("|"):
                        cols.append(tuple(i for i, c in enumerate(raw) if c == "|"))
                if len(set(cols)) > 1:
                    common = max(set(cols), key=cols.count)
                    bad = [i + 1 for i, c in enumerate(cols) if c != common]
                    out.append(_issue("t5.mono.align", "WARNING", slide, n, [el["id"]], box,
                                      f"{el['id']}(plan) | 열 위치가 다른 줄 {len(bad)}개 (표 줄 번호 {bad[:8]})", lines=bad))
    # t1 글자 영역 겹침 — 같은 슬라이드의 글자 요소 쌍
    for i in range(len(textual)):
        for j in range(i + 1, len(textual)):
            (a, ea), (b, eb) = textual[i], textual[j]
            hit = _inter(ea, eb)
            if not hit or hit[2] < 2 or hit[3] < 2:
                continue
            small = min(ea[2] * ea[3], eb[2] * eb[3]) or 1
            ratio = hit[2] * hit[3] / small
            out.append(_issue("t1.overlap.text-text", "ERROR" if ratio >= 0.10 else "WARNING", slide, n, [a["id"], b["id"]], hit,
                              f"{a['id']}·{b['id']} 글자 영역 겹침 {hit[2]:.0f}×{hit[3]:.0f}px ({ratio:.0%})", ratio=round(ratio, 3)))
    # t1 도형 경계 걸침 · t2 담은 도형 밖 — Genspark text-crosses-border / cutoff.spill(기하 비교) 대응
    for el, ext in textual:
        sx, sy = el["x"], el["y"]
        holders = []
        for sh in shapes:
            if sh is el:
                continue
            sb = [sh["x"], sh["y"], sh["w"], sh["h"]]
            starts_in = sb[0] - 1 <= sx <= sb[0] + sb[2] and sb[1] - 1 <= sy <= sb[1] + sb[3]
            if starts_in:  # 글자 시작점이 들어 있는 도형 = 글자를 담은 도형 후보
                holders.append(sb)
                continue
            hit = _inter(ext, sb)
            if hit and min(hit[2], hit[3]) >= 2 and not _contains(sb, ext) and not _contains(ext, sb):
                out.append(_issue("t1.overlap.text-crosses-border", "WARNING", slide, n, [el["id"], sh["id"]], hit,
                                  f'{el["id"]}({el["type"]}) "{_snip(el)}" ∩ {sh["id"]}({sh["type"]}) 경계 → '
                                  f"{hit[2]:.0f}×{hit[3]:.0f} at ({hit[0]:.0f},{hit[1]:.0f})"))
        if holders:
            hb = min(holders, key=lambda b: b[2] * b[3])
            cut_r = ext[0] + ext[2] - (hb[0] + hb[2])
            cut_b = ext[1] + ext[3] - (hb[1] + hb[3])
            if cut_r > 2 or cut_b > 2:
                out.append(_issue("t2.cutoff.container", "WARNING", slide, n, [el["id"]], ext,
                                  f'{el["id"]}({el["type"]}) "{_snip(el)}" 담은 도형 밖으로 ~{max(cut_r, cut_b):.0f}px',
                                  cut_right=round(cut_r), cut_bottom=round(cut_b)))
    return out


def check_deck(deck_id):
    deck = load_deck(deck_id)
    skip = set(IGNORE_SLIDES.get(deck_id, []))
    issues = []
    for n, s in enumerate(deck.get("slides", []), 1):
        if s.get("id") in skip:
            continue
        use_fonts(s.get("fontPreset") or deck.get("fontPreset"))  # 글자 폭을 그 장의 글꼴로 잰다
        issues += [dict(i, deck=deck_id) for i in check_slide(s, n) if i["rule"] not in IGNORE]
    use_fonts(None)
    order = {"ERROR": 0, "WARNING": 1, "INFO": 2}
    issues.sort(key=lambda i: (i["n"], order[i["severity"]], i["rule"]))
    return {"deck": deck_id, "slides": len(deck.get("slides", [])), "issues": issues,
            "errors": sum(i["severity"] == "ERROR" for i in issues), "warnings": sum(i["severity"] == "WARNING" for i in issues), "infos": sum(i["severity"] == "INFO" for i in issues),
            "minFontPt": MIN_PT, "template": TEMPLATE["name"]}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ids = args or sorted(p.stem for p in DECKS.glob("*.json") if not p.name.endswith(".requests.json"))
    results = []
    for i in ids:
        if not safe_id(i) or not (DECKS / f"{i}.json").exists():
            sys.exit(f"덱 없음: {i}")
        results.append(check_deck(i))
    if "--json" in sys.argv:
        print(json.dumps(results if len(results) > 1 else results[0], ensure_ascii=False, indent=1))
    else:
        for r in results:
            print(f"[{r['deck']}] 슬라이드 {r['slides']}장 · ERROR {r['errors']} · WARNING {r['warnings']}  (템플릿 {r['template']} · 최소 pt {r['minFontPt']})")
            for i in r["issues"]:
                print(f"  {i['n']:>3}({i['slide']}) {i['severity']:<7} {i['rule']:<22} {i['message']}")
    return 1 if any(r["errors"] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
