#!/usr/bin/env python3
"""표 요소 하나 → PowerPoint 고유 클립보드 형식("Art::Table ClipFormat")으로 만들어 Windows 클립보드에 덧붙인다.

왜: 브라우저가 클립보드에 올릴 수 있는 것은 글 · HTML · 그림뿐이고, PowerPoint 는 HTML 표를 붙일 때 기본값("대상 스타일 사용")으로
채움 · 글자색을 버린다. PowerPoint 가 자기 표를 복사할 때 올리는 형식을 같이 올려 두면 그냥 Ctrl+V 로 서식 있는 표가 붙는다.
형식(실측 2026-12-13 - 문서화되지 않음): OPC zip - clipboard/drawings/drawing1.xml(<a:graphic> 안에 PPTX 와 같은 <a:tbl>) +
clipboard/theme/theme1.xml(<a:clipboardTheme>). 표 XML 은 PPTX 내보내기(export_pptx.do_table)가 만드는 것을 그대로 쓴다.

서버(api_post_clip_native)가 먼저 clipboard_has 로 '이 PC 에서 한 복사인가'를 확인한 뒤 하위 프로세스로 부른다 - export_pptx 의 전역 상태(글꼴 · 링크)와 python-pptx 를 서버 프로세스에 들이지 않는다.
클립보드는 비우지 않는다: 브라우저가 올린 글 · HTML · 그림은 그대로 두고 형식 하나만 덧붙인다(그 HTML 에 이 복사의 표식이 남아 있을 때만).

    python clip_native.py <요청.json>            # { el, n, fontPreset, marker } → 클립보드에 덧붙임(marker = 클립보드의 HTML 에 있어야 하는 글 - 필수)
    python clip_native.py <요청.json> --out f    # 패키지만 파일로(시험 · 다른 OS)
출력(한 줄 JSON): { ok, bytes } 또는 { ok: false, why: platform | pptx | type | gone | busy | error, detail }
"""
import copy, io, json, os, sys, zipfile

FORMAT = "Art::Table ClipFormat"     # 표 하나
FORMAT_SHAPES = "Art::GVML ClipFormat"   # 도형 · 글 상자 · 선 · 그림 · 묶음(여러 개)
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
LC = "http://schemas.openxmlformats.org/drawingml/2006/lockedCanvas"
CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/clipboard/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>'
      '<Override PartName="/clipboard/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="clipboard/drawings/drawing1.xml"/></Relationships>')
DRAW_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/></Relationships>')
C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
CHART_CT = "application/vnd.openxmlformats-officedocument.drawingml.chart+xml"
CHART_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
              '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/package" Target="../embeddings/Microsoft_Excel_Sheet%d.xlsx"/></Relationships>')
CLR_MAP = dict(bg1="lt1", tx1="dk1", bg2="lt2", tx2="dk2", accent1="accent1", accent2="accent2", accent3="accent3", accent4="accent4",
               accent5="accent5", accent6="accent6", hlink="hlink", folHlink="folHlink")
TABLE_TYPES = ("table", "table-obj")   # plan-table 은 표 옆에 도형(콜아웃)이 붙어 표 하나로 옮길 수 없다


def _render(els, page, font_preset):
    """요소들을 임시 프레젠테이션의 빈 슬라이드 한 장에 PPTX 내보내기와 같은 순서 · 같은 규칙으로 그린다 → (prs, slide). 링크는 걸지 않는다."""
    import common, export_pptx as X
    from pptx import Presentation
    prs = Presentation()
    prs.slide_width, prs.slide_height = X.E(1280), X.E(720)
    common.use_fonts(font_preset or None)
    try:
        s = prs.slides.add_slide(prs.slide_layouts[6])
        X._CUR["part"] = s.part
        X._RUN_LINKS.clear()
        for _, el in sorted(enumerate(els), key=lambda t: (t[1].get("z", 0) if isinstance(t[1].get("z", 0), (int, float)) else 0, t[0])):
            h = X.HANDLERS.get(el.get("type"))
            if not h:
                continue
            res = h(s, el, page)
            for shp in (res if isinstance(res, list) else [res]):
                if shp is not None:
                    X.apply_xfrm(shp, el)
                    X.apply_shadow(shp, el)
                    X.apply_effect(shp, el)
                    shp.name = "%s %s" % (el.get("id"), el.get("type"))
    finally:
        common.use_fonts(None)
        X._RUN_LINKS.clear()
    return prs, s


def _theme(prs):
    """테마: 기본 서식 파일의 테마 요소를 clipboardTheme 으로(색 · 글꼴은 모두 직접 적혀 있어 실제로 참조되지는 않는다)."""
    from lxml import etree
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    src = etree.fromstring(prs.slide_masters[0].part.part_related_by(RT.THEME).blob)
    theme = etree.Element("{%s}clipboardTheme" % A, nsmap={"a": A})
    theme.append(copy.deepcopy(src.find("{%s}themeElements" % A)))
    etree.SubElement(theme, "{%s}clrMap" % A, **CLR_MAP)
    return etree.tostring(theme, xml_declaration=True, encoding="UTF-8", standalone=True)


def _zip(drawing, theme, media=(), charts=()):
    """패키지로 묶는다 - media = [(관계 id, 이름 "image1.png", 바이트, 내용 유형)] · charts = [(관계 id, 차트 XML 바이트, 내장 워크북 바이트 또는 None)].
    관계 id 는 부르는 쪽이 rId2 부터 겹치지 않게 준다(rId1 = 테마). 차트 = clipboard/charts/chart<n>.xml + 그 관계(rId1 → ../embeddings/Microsoft_Excel_Sheet<n>.xlsx)."""
    ct, rels = CT, DRAW_RELS
    exts, over, add = {}, "", ""
    for rid, name, _, ctype in media:
        exts.setdefault(name.rsplit(".", 1)[-1], ctype)
        add += '<Relationship Id="%s" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/%s"/>' % (rid, name)
    for k, (rid, _, xlsx) in enumerate(charts, 1):
        over += '<Override PartName="/clipboard/charts/chart%d.xml" ContentType="%s"/>' % (k, CHART_CT)
        add += '<Relationship Id="%s" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="../charts/chart%d.xml"/>' % (rid, k)
        if xlsx:
            exts.setdefault("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if exts or over:
        ct = ct.replace("<Override ", "".join('<Default Extension="%s" ContentType="%s"/>' % kv for kv in sorted(exts.items())) + over + "<Override ", 1)
        rels = rels.replace("</Relationships>", add + "</Relationships>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", RELS)
        z.writestr("clipboard/drawings/drawing1.xml", drawing)
        z.writestr("clipboard/theme/theme1.xml", theme)
        z.writestr("clipboard/drawings/_rels/drawing1.xml.rels", rels)
        for _, name, blob, _ in media:
            z.writestr("clipboard/media/" + name, blob)
        for k, (_, xml, xlsx) in enumerate(charts, 1):
            z.writestr("clipboard/charts/chart%d.xml" % k, xml)
            if xlsx:
                z.writestr("clipboard/charts/_rels/chart%d.xml.rels" % k, CHART_RELS % k)
                z.writestr("clipboard/embeddings/Microsoft_Excel_Sheet%d.xlsx" % k, xlsx)
    return buf.getvalue()


def _chart_part(part):
    """슬라이드의 차트 부품 → (차트 XML 바이트, 내장 워크북 바이트 또는 None). c:externalData 의 관계 id 는 rId1 로 맞춘다(워크북이 없으면 그 요소를 뺀다)."""
    from lxml import etree
    root = etree.fromstring(part.blob)
    xlsx = None
    for ext in root.findall("{%s}externalData" % C):
        try:
            xlsx = part.related_part(ext.get("{%s}id" % R)).blob
        except (KeyError, ValueError):
            xlsx = None
        if xlsx:
            ext.set("{%s}id" % R, "rId1")
        else:
            root.remove(ext)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True), xlsx


def _no_links(node):
    for tag in ("hlinkClick", "hlinkHover", "hlinkMouseOver"):   # 링크는 슬라이드 파트의 관계(r:id)를 가리킨다 - 패키지에는 그 관계가 없다
        for h in list(node.iter("{%s}%s" % (A, tag))):
            h.getparent().remove(h)


def table_package(el, page=1, font_preset=None):
    """표 요소(table · table-obj) → "Art::Table ClipFormat" 패키지 바이트. python-pptx 가 없으면 ImportError."""
    from lxml import etree
    if not isinstance(el, dict) or el.get("type") not in TABLE_TYPES:
        raise ValueError("type")
    prs, s = _render([el], page, font_preset)
    frames = [sh for sh in s.shapes if sh.has_table]
    if not frames:
        raise ValueError("type")
    g = copy.deepcopy(frames[0]._element.graphic)
    _no_links(g)
    _end_marks(g)
    etree.cleanup_namespaces(g)
    return _zip(etree.tostring(g, xml_declaration=True, encoding="UTF-8", standalone=True), _theme(prs))


def _gvml(node, keep_graphic):
    """슬라이드의 도형 XML(p:sp · p:cxnSp · p:pic · p:grpSp · p:graphicFrame) → 같은 내용의 DrawingML 도형(a:… - ECMA-376 의 CT_Gvml*).
    달라지는 것: 이름공간(p → a) · nvPr 없음 · 글은 a:txSp(a:txBody + a:useSpRect) 안에 · graphicFrame 은 graphic 다음에 xfrm. graphicFrame 은 keep_graphic 이 받는 것(표 · 차트)만. 옮길 수 없는 것 = None."""
    from lxml import etree
    q = lambda t: "{%s}%s" % (A, t)
    kind = etree.QName(node).localname

    def re_ns(src, name):   # 자식(a: 요소)은 그대로, 껍데기 이름만 a: 로
        out = etree.Element(q(name), dict(src.attrib))
        for ch in src:
            out.append(copy.deepcopy(ch))
        return out

    def nv(name):   # p:nvSpPr → a:nvSpPr(cNvPr + cNv…Pr - nvPr 는 없다)
        src, out = node.find("{%s}%s" % (P, name)), etree.Element(q(name))
        for ch in (src if src is not None else ()):
            ln = etree.QName(ch).localname
            if ln == "nvPr":
                continue
            c = etree.SubElement(out, q(ln), dict(ch.attrib))
            for g in ch:
                if etree.QName(g).namespace == A and etree.QName(g).localname != "extLst":
                    c.append(copy.deepcopy(g))
        return out

    def part(name, to=None):
        src = node.find("{%s}%s" % (P, name))
        return None if src is None else re_ns(src, to or name)
    out = etree.Element(q(kind))
    if kind == "sp":
        out.append(nv("nvSpPr"))
        out.append(part("spPr") if part("spPr") is not None else etree.Element(q("spPr")))
        tx = node.find("{%s}txBody" % P)
        if tx is not None:
            t = etree.SubElement(out, q("txSp"))
            t.append(re_ns(tx, "txBody"))
            etree.SubElement(t, q("useSpRect"))
        if part("style") is not None:
            out.append(part("style"))
    elif kind == "cxnSp":
        out.append(nv("nvCxnSpPr"))
        out.append(part("spPr") if part("spPr") is not None else etree.Element(q("spPr")))
        if part("style") is not None:
            out.append(part("style"))
    elif kind == "pic":
        if part("blipFill") is None:
            return None
        out.append(nv("nvPicPr"))
        out.append(part("blipFill"))
        out.append(part("spPr") if part("spPr") is not None else etree.Element(q("spPr")))
        if part("style") is not None:
            out.append(part("style"))
    elif kind == "grpSp":
        out.append(nv("nvGrpSpPr"))
        out.append(part("grpSpPr") if part("grpSpPr") is not None else etree.Element(q("grpSpPr")))
        n = 0
        for ch in node:
            if etree.QName(ch).localname in ("sp", "cxnSp", "pic", "grpSp", "graphicFrame"):
                g = _gvml(ch, keep_graphic)
                if g is not None:
                    out.append(g)
                    n += 1
        if not n:
            return None
    elif kind == "graphicFrame":
        g = node.find("{%s}graphic" % A)
        if g is None or not keep_graphic(g) or part("xfrm") is None:
            return None
        out.append(nv("nvGraphicFramePr"))
        out.append(copy.deepcopy(g))
        out.append(part("xfrm"))
    else:
        return None
    return out


def _end_marks(node):
    """문단 끝 표식(a:endParaRPr)을 그 문단의 마지막 글자 서식과 같게 - 표식에 색 · 굵게가 없으면 PowerPoint 가 칸 · 도형 글 전체의 글꼴을 '섞임'으로 읽고
    (TextRange.Font.Color 가 검정 · 붙인 뒤 끝에 이어 친 글이 기본 서식) 사람이 보기에도 서식이 풀린 것처럼 된다. 클립보드 패키지에만 - PPTX 내보내기는 그대로(회귀 비교 대상)."""
    for p in node.iter("{%s}p" % A):
        end = p.find("{%s}endParaRPr" % A)
        runs = [r for r in p.findall("{%s}r" % A) if r.find("{%s}rPr" % A) is not None]
        if end is None or not runs:
            continue
        mark = copy.deepcopy(runs[-1].find("{%s}rPr" % A))
        mark.tag = "{%s}endParaRPr" % A
        for h in [c for c in mark if c.tag.split("}")[-1] in ("hlinkClick", "hlinkHover", "hlinkMouseOver")]:
            mark.remove(h)
        p.replace(end, mark)


def shapes_package(els, page=1, font_preset=None):
    """요소들(도형 · 글 상자 · 선 · 그림 · 묶음 · 표 · 차트) → "Art::GVML ClipFormat" 패키지 바이트(슬라이드 좌표 그대로 - 붙이면 같은 자리에 놓인다).
    차트는 차트 부품(clipboard/charts) + 내장 워크북(clipboard/embeddings)을 같이 싣는다 - PowerPoint 에서 데이터를 고칠 수 있는 차트. 옮길 것이 하나도 없으면 ValueError."""
    from lxml import etree
    els = [e for e in (els or []) if isinstance(e, dict)]
    if not els:
        raise ValueError("type")
    prs, s = _render(els, page, font_preset)
    q = lambda t: "{%s}%s" % (A, t)
    graphic = etree.Element(q("graphic"), nsmap={"a": A})
    data = etree.SubElement(graphic, q("graphicData"), uri=LC)
    root = etree.SubElement(data, "{%s}lockedCanvas" % LC, nsmap={"lc": LC})
    nv = etree.SubElement(root, q("nvGrpSpPr"))
    etree.SubElement(nv, q("cNvPr"), id="0", name="")
    etree.SubElement(nv, q("cNvGrpSpPr"))
    xf = etree.SubElement(etree.SubElement(root, q("grpSpPr")), q("xfrm"))
    for tag, at in (("off", ("x", "y")), ("ext", ("cx", "cy")), ("chOff", ("x", "y")), ("chExt", ("cx", "cy"))):
        etree.SubElement(xf, q(tag), **{k: "0" for k in at})
    is_table = lambda g: (g.find(q("graphicData")) is not None and g.find(q("graphicData")).get("uri", "").endswith(("/table", "/chart")))   # 표 · 차트
    n = 0
    for ch in s.shapes._spTree:
        if etree.QName(ch).localname in ("sp", "cxnSp", "pic", "grpSp", "graphicFrame"):
            g = _gvml(ch, is_table)
            if g is not None:
                root.append(g)
                n += 1
    if not n:
        raise ValueError("type")
    _no_links(root)
    _end_marks(root)
    # 그림 · 차트: 슬라이드 파트의 관계(r:embed · c:chart 의 r:id)를 패키지의 부품으로 옮긴다. 그 밖의 관계는 지운다(차트 부품을 못 옮긴 차트 틀은 뺀다)
    media, charts, seen = [], [], {}
    for node in list(root.iter()):
        for key in [k for k in node.attrib if k.startswith("{%s}" % R)]:
            rid, new = node.attrib[key], None
            try:
                p = s.part.related_part(rid)
            except (KeyError, ValueError):   # 없는 관계 · 바깥을 가리키는 관계
                p = None
            ctype = str(getattr(p, "content_type", "")) if p is not None else ""
            if ctype.startswith("image/") or ctype == CHART_CT:
                if rid not in seen:
                    seen[rid] = "rId%d" % (len(media) + len(charts) + 2)
                    if ctype == CHART_CT:
                        charts.append((seen[rid],) + _chart_part(p))
                    else:
                        ext = str(p.partname).rsplit(".", 1)[-1].lower()
                        media.append((seen[rid], "image%d.%s" % (len(media) + 1, ext), p.blob, p.content_type))
                new = seen[rid]
            if new:
                node.attrib[key] = new
            else:
                del node.attrib[key]
    for c in list(root.iter("{%s}chart" % C)):
        if c.get("{%s}id" % R) is None:   # graphicFrame > graphic > graphicData > c:chart
            frame = c.getparent().getparent().getparent()
            frame.getparent().remove(frame)
    if not any(etree.QName(ch).localname in ("sp", "cxnSp", "pic", "grpSp", "graphicFrame") for ch in root):
        raise ValueError("type")
    # 묶음 머리의 상자 = 쪽 전체(off 0 · chOff 0 · ext = chExt = 쪽 크기). PowerPoint 는 이 형식을 붙일 때 묶음 머리의 상자를 쪽 가운데에 놓는다 -
    # 크기 0 이면 쪽의 절반만큼, 자식들의 경계 상자면 그 상자가 가운데로 밀린다(실제 PowerPoint 로 확인 2026-12-13). 쪽 전체로 적어야 원래 자리에 붙는다
    size = {"cx": str(int(prs.slide_width)), "cy": str(int(prs.slide_height))}
    xf.find(q("ext")).attrib.update(size)
    xf.find(q("chExt")).attrib.update(size)
    etree.cleanup_namespaces(graphic, keep_ns_prefixes=["a", "lc"])
    return _zip(etree.tostring(graphic, xml_declaration=True, encoding="UTF-8", standalone=True), _theme(prs), media, charts)


def clipboard_add(name, data, marker=None, tries=12):
    """클립보드를 비우지 않고 형식 하나를 덧붙인다 → "ok" | "gone"(표식이 든 HTML 이 더는 없음 - 그 사이 다른 것을 복사했다) | "busy" | "platform".
    marker 가 있으면 지금 클립보드의 HTML 에 그 글이 있을 때만 쓴다(다른 프로그램에서 새로 복사한 것에 엉뚱한 표가 붙지 않게)."""
    if os.name != "nt":
        return "platform"
    import ctypes, time
    from ctypes import wintypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]; u.RegisterClipboardFormatW.restype = wintypes.UINT
    u.OpenClipboard.argtypes = [wintypes.HWND]; u.OpenClipboard.restype = wintypes.BOOL
    u.GetClipboardData.argtypes = [wintypes.UINT]; u.GetClipboardData.restype = wintypes.HANDLE
    u.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]; u.SetClipboardData.restype = wintypes.HANDLE
    k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]; k.GlobalAlloc.restype = wintypes.HGLOBAL
    k.GlobalLock.argtypes = [wintypes.HGLOBAL]; k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    k.GlobalSize.argtypes = [wintypes.HGLOBAL]; k.GlobalSize.restype = ctypes.c_size_t
    k.GlobalFree.argtypes = [wintypes.HGLOBAL]
    fmt = u.RegisterClipboardFormatW(name) if data is not None else 0
    if data is not None and not fmt:
        return "busy"
    for _ in range(tries):   # 다른 프로그램(브라우저)이 잠깐 열어 두고 있을 수 있다
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return "busy"
    try:
        if marker:
            h = u.GetClipboardData(u.RegisterClipboardFormatW("HTML Format"))
            p = k.GlobalLock(h) if h else None
            try:
                html = ctypes.string_at(p, k.GlobalSize(h)) if p else b""
            finally:
                if p:
                    k.GlobalUnlock(h)
            if marker.encode("utf-8") not in html:
                return "gone"
        if data is None:   # 확인만(clipboard_has)
            return "ok"
        h = k.GlobalAlloc(0x0002, len(data))   # GMEM_MOVEABLE
        if not h:
            return "busy"
        p = k.GlobalLock(h)
        if not p:
            k.GlobalFree(h)
            return "busy"
        ctypes.memmove(p, data, len(data))
        k.GlobalUnlock(h)
        if not u.SetClipboardData(fmt, h):
            k.GlobalFree(h)   # 실패하면 소유권이 넘어가지 않았다
            return "busy"
        return "ok"
    finally:
        u.CloseClipboard()


def clipboard_has(marker):
    """이 PC 의 클립보드 HTML 에 그 글(복사의 표식)이 지금 있는가 → True | False | None(알 수 없음 - Windows 가 아니거나 클립보드가 잠김). 읽기만 한다.
    서버가 '이 복사는 이 PC 의 브라우저에서 한 것인가'를 가르는 데 쓴다 - 표식(id)은 복사할 때마다 새로 뽑는 난수라, 이 PC 의 클립보드에 그것이 있으면
    그 복사를 한 브라우저가 이 PC 에 있다(주소 줄이 127.0.0.1 이든 터널 · 공개 주소든). 다른 기기에서 편집하는 사람의 복사는 여기에 없다."""
    r = clipboard_add(None, None, marker) if marker else "gone"
    return True if r == "ok" else False if r == "gone" else None


def main(argv):
    def say(o, code=0):
        print(json.dumps(o, ensure_ascii=False))
        return code
    if len(argv) < 2:
        return say({"ok": False, "why": "error", "detail": "요청 파일이 없다"}, 2)
    try:
        with open(argv[1], encoding="utf-8") as f:
            req = json.load(f)
    except Exception as e:
        return say({"ok": False, "why": "error", "detail": "요청을 읽지 못함: %s" % type(e).__name__}, 2)
    out = argv[argv.index("--out") + 1] if "--out" in argv and argv.index("--out") + 1 < len(argv) else None
    if not out and os.name != "nt":
        return say({"ok": False, "why": "platform"}, 3)
    marker = req.get("marker")
    if not out and not (isinstance(marker, str) and len(marker) >= 4):   # 표식 없이는 쓰지 않는다 - 남의 복사에 엉뚱한 표가 붙지 않게
        return say({"ok": False, "why": "error", "detail": "marker 가 필요하다"}, 2)
    try:
        page = int(req.get("n") or 1)
        els = req.get("els") if isinstance(req.get("els"), list) else [req.get("el")]
        one = len(els) == 1 and isinstance(els[0], dict) and els[0].get("type") in TABLE_TYPES   # 표 하나 = 표 형식(칸을 고쳐 쓸 수 있는 표) · 그 밖 = 도형 형식
        name = FORMAT if one else FORMAT_SHAPES
        data = table_package(els[0], page, req.get("fontPreset")) if one else shapes_package(els, page, req.get("fontPreset"))
    except ImportError as e:
        return say({"ok": False, "why": "pptx", "detail": str(e)[:200]}, 3)
    except ValueError:
        return say({"ok": False, "why": "type"}, 2)
    except Exception as e:
        return say({"ok": False, "why": "error", "detail": "%s: %s" % (type(e).__name__, str(e)[:200])}, 2)
    if out:
        with open(out, "wb") as f:
            f.write(data)
        return say({"ok": True, "bytes": len(data), "format": name, "out": out})
    r = clipboard_add(name, data, marker)
    return say({"ok": r == "ok", "bytes": len(data), "format": name, **({} if r == "ok" else {"why": r})}, 0 if r == "ok" else 4)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
