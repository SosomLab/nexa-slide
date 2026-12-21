# -*- coding: utf-8 -*-
"""시트 차트(탭 drawings 의 {type: "chart"}) - XLSX 내보내기(XlsxWriter 네이티브 차트)와 가져오기(차트 XML → 차트 개체).

모형은 슬라이드 차트 요소의 필드(chart · title · legend · labels · colors · numFmt · lineSeries · secondaryAxis · axisTitle · catTitle · axisMax · grid · size …)에
시트 것(range · byRow · at · dx · dy · w · h)을 더한 것 - 화면은 sheetchart.js(render.js elChart 로 그린다). 범위 → 계열 규칙은 sheetchart.js rangeData 와 같다:
  계열이 열(기본): 첫 열 = 범주 · 첫 행 = 계열 이름 / byRow: 첫 행 = 범주 · 첫 열 = 계열 이름. 한 줄짜리 범위는 범주 없음(1, 2, 3…).
내보내기는 계열을 시트 범위 참조로 써서 엑셀에서 고칠 수 있는 차트가 된다(숨긴 행 · 열은 엑셀이 뺀다 - plotVisOnly). 범위가 없는 차트(가져온 값만)는 내보내지 못한다.
가져오기는 clip_paste._chart(PowerPoint 붙여넣기 · 덱 가져오기와 같은 차트 XML 읽기)를 다시 쓰고, 계열 참조가 한 덩어리 범위면 range 로 · 아니면 값 그대로.
"""
import re
import xml.etree.ElementTree as ET

PALETTE = ["#4472C4", "#ED7D31", "#A5A5A5", "#FFC000", "#5B9BD5", "#70AD47", "#264478", "#9E480E", "#636363", "#997300"]  # sheetchart.js PALETTE 와 같다(엑셀 기본 테마 강조 색)
FIELDS = ("chart", "title", "legend", "labels", "colors", "numFmt", "numFmt2", "lineSeries", "secondaryAxis", "axisTitle", "axisTitle2", "catTitle", "axisMax", "axisMax2", "grid", "size")
# 덱 차트 종류 → XlsxWriter (type, subtype). 콤보 = 세로 막대 + 꺾은선(combine)
XL = {"column": ("column", None), "stackedColumn": ("column", "stacked"), "stackedColumn100": ("column", "percent_stacked"),
      "bar": ("bar", None), "stackedBar": ("bar", "stacked"), "stackedBar100": ("bar", "percent_stacked"),
      "line": ("line", None), "area": ("area", None), "pie": ("pie", None), "doughnut": ("doughnut", None), "combo": ("column", None)}
_REF = re.compile(r"^\s*(?:(?:'((?:[^']|'')+)'|([^'!:]+))!)?\$?([A-Za-z]{1,3})\$?(\d+)(?::\$?([A-Za-z]{1,3})\$?(\d+))?\s*$")


def col_index(letters):
    n = 0
    for ch in letters.upper():
        n = n * 26 + ord(ch) - 64
    return n - 1


def col_name(c):
    s, c = "", c + 1
    while c > 0:
        c, m = divmod(c - 1, 26)
        s = chr(65 + m) + s
    return s


def split_ref(s):
    """'A1:D6' · '$A$1:$D$6' · '탭!A1:D6' · "'내 탭'!A1:D6" → {sheet, r1, c1, r2, c2} | None (sheetchart.js splitRef 와 같다)."""
    m = _REF.match(str(s or ""))
    if not m:
        return None
    sheet = m.group(1).replace("''", "'") if m.group(1) is not None else (m.group(2).strip() if m.group(2) is not None else None)
    a = (int(m.group(4)) - 1, col_index(m.group(3)))
    b = (int(m.group(6)) - 1, col_index(m.group(5))) if m.group(5) else a
    if a[0] < 0 or b[0] < 0:
        return None
    return {"sheet": sheet, "r1": min(a[0], b[0]), "c1": min(a[1], b[1]), "r2": max(a[0], b[0]), "c2": max(a[1], b[1])}


def quote_sheet(n):
    return n if re.fullmatch(r"[A-Za-z_À-￿][\w.À-￿]*", n) and not re.fullmatch(r"[A-Za-z]{1,3}\d+", n) else "'" + n.replace("'", "''") + "'"


def ref_text(g):
    a, b = f"{col_name(g['c1'])}{g['r1'] + 1}", f"{col_name(g['c2'])}{g['r2'] + 1}"
    body = a if a == b else f"{a}:{b}"
    return f"{quote_sheet(g['sheet'])}!{body}" if g.get("sheet") else body


def series_refs(g, by_row=False):
    """범위 → (범주 (r1, c1, r2, c2) | None, [(이름 칸 (r, c) | None, 값 (r1, c1, r2, c2))]) - sheetchart.js rangeData 의 머리 규칙(숨김은 엑셀이 뺀다)."""
    rows, cols = list(range(g["r1"], g["r2"] + 1)), list(range(g["c1"], g["c2"] + 1))
    lines, pts = (rows, cols) if by_row else (cols, rows)
    has_cat, has_name = len(lines) >= 2, len(pts) >= 2
    cat_line, ser_lines, vp = (lines[0] if has_cat else None), (lines[1:] if has_cat else lines), (pts[1:] if has_name else pts)

    def span(line):  # 한 줄(계열 · 범주)의 값 칸 범위
        return (line, vp[0], line, vp[-1]) if by_row else (vp[0], line, vp[-1], line)
    if not vp:
        return None, []
    cat = span(cat_line) if cat_line is not None else None
    out = []
    for ln in ser_lines:
        nm = ((ln, pts[0]) if by_row else (pts[0], ln)) if has_name else None
        out.append((nm, span(ln)))
    return cat, out


def combo_lines(d, names):
    """콤보 - 선으로 그릴 계열 번호(render.js comboLines 와 같다: 이름 또는 0부터 번호 · 기본 마지막 · 전부 선이면 마지막만)."""
    if (d.get("chart") or "column") != "combo" or len(names) < 2:
        return set()
    raw = d.get("lineSeries")
    if raw is None or raw == "":
        return {len(names) - 1}
    out = set()
    for v in raw if isinstance(raw, list) else [raw]:
        if str(v) in names:
            out.add(names.index(str(v)))
        elif re.fullmatch(r"\d+", str(v).strip()) and int(v) < len(names):
            out.add(int(v))
    return out if out and len(out) < len(names) else {len(names) - 1}


def _xf(code):
    """차트 숫자 형식 → Excel 이 받는 꼴(칸 형식과 같은 numfmt.to_excel)."""
    import numfmt
    return numfmt.to_excel(str(code))


def _hex(c):
    return c if isinstance(c, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", c) else None


def add_chart(wb, ws, d, find, text_at):
    """탭 ws 에 차트 개체 d 를 엑셀 차트로 넣는다 - 넣었으면 True.
    find(탭 이름 | None) → (엑셀 시트 이름, 탭 dict) | None · text_at(탭, r, c) → 계열 이름 글(보이는 값)."""
    from xlsxwriter.utility import xl_cell_to_rowcol
    g = split_ref(d.get("range")) if isinstance(d.get("range"), str) else None
    hit = find(g["sheet"]) if g else None
    if not g or not hit or not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]*", str(d.get("at") or "")):
        return False
    wsname, tab = hit
    kind = d.get("chart") if d.get("chart") in XL else "column"
    cat, sers = series_refs(g, bool(d.get("byRow")))
    if not sers:
        return False
    names = [(str(text_at(tab, *nm)).strip() if nm else "") or f"계열 {i + 1}" for i, (nm, _) in enumerate(sers)]
    pie = kind in ("pie", "doughnut")
    typ, sub = XL[kind]
    main = wb.add_chart({"type": typ, **({"subtype": sub} if sub else {})})
    lines = combo_lines(d, names)
    sec = bool(lines) and bool(d.get("secondaryAxis"))
    line = wb.add_chart({"type": "line"}) if lines else None
    own = d.get("colors") if isinstance(d.get("colors"), list) else []
    col = lambda i: _hex(own[i] if i < len(own) else None) or PALETTE[i % len(PALETTE)]  # noqa: E731 - 빈 자리는 화면과 같은 기본 색
    size = d.get("size") if isinstance(d.get("size"), (int, float)) and d.get("size") > 0 else None
    font = {"size": round(size * 0.75 * 0.85, 1)} if size else None  # 눈금 · 값 표시 = 글자 × 0.85(render.js elChart)
    font9 = {"size": round(size * 0.75 * 0.9, 1)} if size else None  # 범례 · 범주 눈금 = 글자 × 0.9(render.js · clip_paste._chart 가 거꾸로 읽는 규칙)
    for i, (nm, v) in enumerate(sers):
        s = {"values": [wsname, *v], "name": [wsname, *nm] if nm else names[i]}
        if cat:
            s["categories"] = [wsname, *cat]
        is_line = i in lines or kind == "line"
        if pie:
            n = v[2] - v[0] + 1 if not d.get("byRow") else v[3] - v[1] + 1
            s["points"] = [{"fill": {"color": col(k)}, "border": {"color": "#FFFFFF"}} for k in range(n)]
        elif is_line:
            s["line"] = {"color": col(i), "width": 2.25}
            s["marker"] = {"type": "circle", "size": 5, "fill": {"color": col(i)}, "border": {"color": col(i)}}
        else:
            s["fill"] = {"color": col(i)}
            if kind == "area":
                s["fill"]["transparency"] = 70
        if d.get("labels"):
            s["data_labels"] = {"percentage": True} if pie else {"value": True, **({"num_format": _xf(d["numFmt2" if sec and i in lines else "numFmt"])} if d.get("numFmt2" if sec and i in lines else "numFmt") else {})}
            if font:
                s["data_labels"]["font"] = font
        if i in lines:
            if sec:
                s["y2_axis"] = True
            line.add_series(s)
        else:
            main.add_series(s)
    if line is not None:
        if sec:
            y2 = {}
            if d.get("axisTitle2"):
                y2["name"] = str(d["axisTitle2"])
            if d.get("numFmt2"):
                y2["num_format"] = _xf(d["numFmt2"])
            if isinstance(d.get("axisMax2"), (int, float)) and d["axisMax2"] > 0:
                y2["max"] = d["axisMax2"]
            if font:
                y2["num_font"] = font
            line.set_y2_axis(y2)
        main.combine(line)
    if d.get("title"):
        main.set_title({"name": str(d["title"]), **({"name_font": {"size": round(size * 0.75 * 1.15, 1), "bold": True}} if size else {})})
    else:
        main.set_title({"none": True})  # 제목 없음 - 엑셀이 계열 하나짜리에 계열 이름을 제목으로 세우지 않게(화면과 같다)
    legend = d.get("legend") or ("bottom" if len(sers) > 1 or pie else "none")
    main.set_legend({"none": True} if legend == "none" else {"position": "right" if legend == "right" else "bottom", **({"font": font9} if font9 else {})})
    if not pie:
        y = {}
        if d.get("axisTitle"):
            y["name"] = str(d["axisTitle"])
        if d.get("numFmt"):
            y["num_format"] = _xf(d["numFmt"])
        if isinstance(d.get("axisMax"), (int, float)) and d["axisMax"] > 0 and kind not in ("stackedColumn100", "stackedBar100"):
            y["max"] = d["axisMax"]
        if d.get("grid") is False:
            y["major_gridlines"] = {"visible": False}
        if font:
            y["num_font"] = font
        horiz = kind in ("bar", "stackedBar", "stackedBar100")  # XlsxWriter 가로 막대는 x_axis = 값 축 · y_axis = 범주 축
        (main.set_x_axis if horiz else main.set_y_axis)(y)
        x = {}
        if d.get("catTitle"):
            x["name"] = str(d["catTitle"])
        if font:
            x["num_font"] = font9
        if x:
            (main.set_y_axis if horiz else main.set_x_axis)(x)
    w, h = max(40, int(float(d.get("w") or 480))), max(40, int(float(d.get("h") or 288)))
    main.set_size({"width": w, "height": h})
    r0, c0 = xl_cell_to_rowcol(d["at"])
    ws.insert_chart(r0, c0, main, {"x_offset": max(0, int(d.get("dx", 0) or 0)), "y_offset": max(0, int(d.get("dy", 0) or 0)), "object_position": 1})
    return True


# ---------------------------------------------------------------- 가져오기
XD = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
RN = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _ser_refs(root):
    """차트 XML → 계열마다 (이름 참조, 범주 참조, 값 참조) - clip_paste._chart 와 같은 계열 고르기 · 차례(c:order)."""
    import clip_paste as cp
    pa = root.find(f"{C}chart/{C}plotArea")
    plots = [(cp.CHART_PLOTS[ch.tag.replace(C, "")], ch) for ch in (pa if pa is not None else []) if ch.tag.replace(C, "") in cp.CHART_PLOTS]
    if not plots:
        return []
    bars, lines = [p for k, p in plots if k == "bar"], [p for k, p in plots if k == "line"]
    use = bars + lines if bars and lines else [p for k, p in plots if k == plots[0][0]]
    found = []
    for p in use:
        for s in p.findall(f"{C}ser"):
            found.append((cp._i(cp._cv(s, "order"), len(found)), len(found), s))
    found.sort(key=lambda t: t[:2])

    def f(s, tag):
        e = s.find(f"{C}{tag}")
        x = e.find(f".//{C}f") if e is not None else None
        return (x.text or "").strip() if x is not None and x.text else None
    return [(f(s, "tx"), f(s, "cat"), f(s, "val")) for _, _, s in found[:cp.MAX_CHART_SER]]


def derive_range(refs):
    """계열 참조들이 한 덩어리 범위(첫 열 = 범주 · 첫 행 = 계열 이름, 또는 행 방향)면 (범위 {sheet, r1…}, byRow) | None."""
    if not refs:
        return None
    vals = [split_ref(v) for _, _, v in refs]
    if any(v is None for v in vals) or len({(v["sheet"] or "").lower() for v in vals}) != 1:
        return None
    sheet = vals[0]["sheet"]
    names = [split_ref(n) if n else None for n, _, _ in refs]
    cats = {c for _, c, _ in refs if c}
    cat = split_ref(next(iter(cats))) if len(cats) == 1 else None
    if len(cats) > 1 or (cats and cat is None) or any(n is None for n in names):
        return None
    same = lambda g: (g["sheet"] or "").lower() == (sheet or "").lower()  # noqa: E731
    if any(not same(n) or n["r1"] != n["r2"] or n["c1"] != n["c2"] for n in names) or (cat and not same(cat)):
        return None
    v0 = vals[0]
    for by_row in (False, True):
        a, b = ("r", "c") if by_row else ("c", "r")  # a = 계열이 늘어서는 쪽 · b = 범주 쪽
        if not all(v[a + "1"] == v[a + "2"] == v0[a + "1"] + i and v[b + "1"] == v0[b + "1"] and v[b + "2"] == v0[b + "2"] for i, v in enumerate(vals)):
            continue
        if not all(n[a + "1"] == v[a + "1"] and n[b + "1"] == v0[b + "1"] - 1 for n, v in zip(names, vals)):
            continue
        if cat is not None:
            if not (cat[a + "1"] == cat[a + "2"] == v0[a + "1"] - 1 and cat[b + "1"] == v0[b + "1"] and cat[b + "2"] == v0[b + "2"]):
                continue
        elif len(vals) > 1:
            continue  # 범주 없이 계열 여럿 - 우리 규칙(첫 줄 = 범주)으로 나타낼 수 없다
        if by_row:
            g = {"sheet": sheet, "r1": v0["r1"] - (1 if cat is not None else 0), "c1": v0["c1"] - 1, "r2": vals[-1]["r2"], "c2": v0["c2"]}
        else:
            g = {"sheet": sheet, "r1": v0["r1"] - 1, "c1": v0["c1"] - (1 if cat is not None else 0), "r2": v0["r2"], "c2": vals[-1]["c2"]}
        if g["r1"] < 0 or g["c1"] < 0:
            continue
        return g, by_row
    return None


def _defaults(d, el):
    """기본값과 같은 필드는 적지 않는다(우리가 내보낸 차트를 다시 읽으면 같은 모형 - 화면 기본과 같은 것: 범례 · 엑셀 기본 색 · 콤보의 마지막 계열 선)."""
    pie = el["chart"] in ("pie", "doughnut")
    if d.get("legend") == ("bottom" if len(el["series"]) > 1 or pie else "none"):
        d.pop("legend")
    cols = d.get("colors")
    if isinstance(cols, list):
        cols = [c if c and c.upper() != PALETTE[i % len(PALETTE)] else None for i, c in enumerate(cols)]
        while cols and cols[-1] is None:
            cols.pop()
        if cols:
            d["colors"] = cols
        else:
            d.pop("colors")
    if d.get("lineSeries") == [len(el["series"]) - 1]:
        d.pop("lineSeries")


class _Ctx:
    """clip_paste._chart 가 쓰는 꼴(blob · th · skipped) - 통합 문서의 차트 파트를 읽는다."""

    def __init__(self, z, rels, th):
        self.z, self.rels, self.th, self.skipped = z, rels, th, []

    def blob(self, rid):
        p = self.rels.get(rid)
        return (self.z.read(p), ".xml") if p and p in self.z.namelist() else (None, None)


def read_charts(z, tabs, warnings, rels_of, offset_px):
    """탭마다 그리기 파트의 차트(graphicFrame → c:chart)를 차트 개체로 탭 drawings 에 더한다. 읽은 차트 수.
    tab["_chartNames"] · tab["_chartAt"] = 읽은 차트의 개체 이름(cNvPr name) · 앵커 칸 - Excel 이 필요한지 판정(sheet_import.needs_excel)하고,
    Excel 로 그림을 떠내는 가져오기가 그 차트를 다시 그림으로 넣지 않게(sheet_import._import_shapes · chart_done)."""
    import clip_paste as cp
    th = cp.Theme(z.read("xl/theme/theme1.xml") if "xl/theme/theme1.xml" in z.namelist() else None)
    total = 0
    for tab in tabs:
        part = tab.get("_part")
        drw = next(("xl/" + r.get("Target").replace("../", "") for r in rels_of(z, part) if r.get("Type", "").endswith("/drawing")), None) if part else None
        if not drw or drw not in z.namelist():
            continue
        rels = {r.get("Id"): "xl/" + r.get("Target").replace("../", "") for r in rels_of(z, drw)}
        lit, part_ser = 0, 0
        for anc in ET.fromstring(z.read(drw)):
            gf = anc.find(XD + "graphicFrame")
            graphic = gf.find(A + "graphic") if gf is not None else None
            cref = graphic.find(f"{A}graphicData/{C}chart") if graphic is not None else None
            if cref is None:
                continue
            node = ET.Element("gf")
            xf = ET.SubElement(node, A + "xfrm")
            ET.SubElement(xf, A + "off", x="0", y="0")
            ET.SubElement(xf, A + "ext", cx="952500", cy="952500")
            node.append(graphic)
            ctx = _Ctx(z, rels, th)
            try:
                el = cp._chart(node, cp._Xf(), ctx)
            except Exception:  # noqa: BLE001 - 못 읽는 차트는 전처럼(그림 · 경고)
                el = None
            if not el:
                continue
            pos = _anchor(anc, tab, offset_px)
            if not pos:
                continue
            cpath = rels.get(cref.get(RN + "id"))
            try:
                root = ET.fromstring(z.read(cpath))
            except Exception:  # noqa: BLE001
                continue
            have = {str(d.get("id")) for d in tab.get("drawings") or []}
            k = 1
            while f"chart{k}" in have:
                k += 1
            d = {"type": "chart", "id": f"chart{k}", "chart": el["chart"]}
            got = derive_range(_ser_refs(root))
            if got:
                g, by_row = got
                if g["sheet"] is not None and g["sheet"].lower() == str(tab.get("name") or "").lower():
                    g = {**g, "sheet": None}
                d["range"] = ref_text(g)
                if by_row:
                    d["byRow"] = True
            else:
                d["categories"], d["series"] = el["categories"], el["series"]
                lit += 1
            for f in FIELDS:
                if f != "chart" and f in el:
                    d[f] = el[f]
            pa = root.find(f"{C}chart/{C}plotArea")
            vax = pa.findall(f"{C}valAx") if pa is not None else []
            nf = vax[0].find(f"{C}numFmt") if vax else None
            if "range" in d and nf is not None and nf.get("sourceLinked") in ("1", "true"):
                d.pop("numFmt", None)  # 칸 형식을 따르는 축 - 범위에서 읽으면 칸 형식이 그대로 나온다(고정 형식으로 남기지 않는다)
            _defaults(d, el)
            d.update(pos)
            name = gf.find(f"{XD}nvGraphicFramePr/{XD}cNvPr")
            tab.setdefault("_chartNames", []).append(name.get("name") if name is not None else "")
            tab.setdefault("_chartAt", []).append(pos["at"])  # 이름이 없거나 겹칠 때 Excel 목록과 자리(앵커 칸)로 맞춘다(sheet_import.chart_done)
            tab.setdefault("drawings", []).append(d)
            part_ser += bool(ctx.skipped)
            total += 1
        if lit:
            warnings.append(f"{tab['name']}: 차트 {lit}개는 계열이 한 덩어리 범위가 아니어서 값만 옮겼다 - 속성에서 데이터 범위를 적으면 칸 값으로 그리고 엑셀로도 내보낸다")
        if part_ser:
            warnings.append(f"{tab['name']}: 차트 {part_ser}개는 일부 계열(다른 종류 · 40개 넘음)을 옮기지 않았다")
    return total


def _anchor(anc, tab, offset_px):
    """앵커(twoCellAnchor · oneCellAnchor · absoluteAnchor) → {at, dx, dy, w, h} px | None."""
    tag = anc.tag.replace(XD, "")
    if tag == "absoluteAnchor":
        p, e = anc.find(XD + "pos"), anc.find(XD + "ext")
        if p is None or e is None:
            return None
        return {"at": "A1", "dx": int(p.get("x") or 0) // 9525, "dy": int(p.get("y") or 0) // 9525, "w": max(40, int(e.get("cx") or 0) // 9525), "h": max(40, int(e.get("cy") or 0) // 9525)}
    fr = anc.find(XD + "from")
    if fr is None:
        return None
    c0, r0 = int(fr.find(XD + "col").text), int(fr.find(XD + "row").text)
    dx, dy = int(fr.find(XD + "colOff").text) // 9525, int(fr.find(XD + "rowOff").text) // 9525
    to, ext = anc.find(XD + "to"), anc.find(XD + "ext")
    if to is not None:
        x0, y0 = offset_px(tab, r0, c0)
        x1, y1 = offset_px(tab, int(to.find(XD + "row").text), int(to.find(XD + "col").text))
        w = x1 + int(to.find(XD + "colOff").text) // 9525 - x0 - dx
        h = y1 + int(to.find(XD + "rowOff").text) // 9525 - y0 - dy
    elif ext is not None and ext.get("cx"):
        w, h = int(ext.get("cx")) // 9525, int(ext.get("cy")) // 9525
    else:
        return None
    return {"at": f"{col_name(c0)}{r0 + 1}", "dx": dx, "dy": dy, "w": max(40, w), "h": max(40, h)}
