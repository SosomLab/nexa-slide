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

FORMAT = "Art::Table ClipFormat"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/clipboard/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>'
      '<Override PartName="/clipboard/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="clipboard/drawings/drawing1.xml"/></Relationships>')
DRAW_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/></Relationships>')
CLR_MAP = dict(bg1="lt1", tx1="dk1", bg2="lt2", tx2="dk2", accent1="accent1", accent2="accent2", accent3="accent3", accent4="accent4",
               accent5="accent5", accent6="accent6", hlink="hlink", folHlink="folHlink")
TABLE_TYPES = ("table", "table-obj")   # plan-table 은 표 옆에 도형(콜아웃)이 붙어 표 하나로 옮길 수 없다


def table_package(el, page=1, font_preset=None):
    """표 요소(table · table-obj) → 패키지 바이트. python-pptx 가 없으면 ImportError."""
    import common, export_pptx as X
    from lxml import etree
    from pptx import Presentation
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    if not isinstance(el, dict) or el.get("type") not in TABLE_TYPES:
        raise ValueError("type")
    prs = Presentation()
    prs.slide_width, prs.slide_height = X.E(1280), X.E(720)
    common.use_fonts(font_preset or None)
    try:
        s = prs.slides.add_slide(prs.slide_layouts[6])
        X._CUR["part"] = s.part
        X._RUN_LINKS.clear()
        gf = X.do_table(s, el, page)[0]
    finally:
        common.use_fonts(None)
    g = copy.deepcopy(gf._element.graphic)
    for tag in ("hlinkClick", "hlinkMouseOver"):   # 링크는 슬라이드 파트의 관계(r:id)를 가리킨다 - 패키지에는 그 관계가 없다
        for h in list(g.iter("{%s}%s" % (A, tag))):
            h.getparent().remove(h)
    etree.cleanup_namespaces(g)
    drawing = etree.tostring(g, xml_declaration=True, encoding="UTF-8", standalone=True)
    # 테마: 기본 서식 파일의 테마 요소를 clipboardTheme 으로(표의 색 · 글꼴은 모두 직접 적혀 있어 실제로 참조되지는 않는다)
    src = etree.fromstring(prs.slide_masters[0].part.part_related_by(RT.THEME).blob)
    theme = etree.Element("{%s}clipboardTheme" % A, nsmap={"a": A})
    theme.append(copy.deepcopy(src.find("{%s}themeElements" % A)))
    etree.SubElement(theme, "{%s}clrMap" % A, **CLR_MAP)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT)
        z.writestr("_rels/.rels", RELS)
        z.writestr("clipboard/drawings/drawing1.xml", drawing)
        z.writestr("clipboard/theme/theme1.xml", etree.tostring(theme, xml_declaration=True, encoding="UTF-8", standalone=True))
        z.writestr("clipboard/drawings/_rels/drawing1.xml.rels", DRAW_RELS)
    return buf.getvalue()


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
        data = table_package(req.get("el"), page, req.get("fontPreset"))
    except ImportError as e:
        return say({"ok": False, "why": "pptx", "detail": str(e)[:200]}, 3)
    except ValueError:
        return say({"ok": False, "why": "type"}, 2)
    except Exception as e:
        return say({"ok": False, "why": "error", "detail": "%s: %s" % (type(e).__name__, str(e)[:200])}, 2)
    if out:
        with open(out, "wb") as f:
            f.write(data)
        return say({"ok": True, "bytes": len(data), "out": out})
    r = clipboard_add(FORMAT, data, marker)
    return say({"ok": r == "ok", "bytes": len(data), **({} if r == "ok" else {"why": r})}, 0 if r == "ok" else 4)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
