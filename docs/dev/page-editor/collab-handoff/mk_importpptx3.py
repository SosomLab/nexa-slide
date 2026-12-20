# PPTX 가져오기 1~3단계(fb0d661 글 서식 · 경고 / 098a6ea 도형 · 그림 · 묶음 · 차트 · 배경 · 구분 / 0e28f70 마스터 · 레이아웃 도형) → studio/tests/scenarios/importpptx3_test.json
# 본보기 = mk_importpptx.py(importpptx_test) - 시험 PPTX 를 이 생성기에서 python-pptx + lxml 로 만들어 base64 로 시나리오에 넣고(저장소에 바이너리 없음)
# 슬라이드 편집기 ☰ › '새 덱…' › 'PowerPoint(.pptx)에서 가져오기'(POST /api/decks import → server._import_pptx → import_pptx --deck)로 연다.
#   견본 A importpptx3.pptx(16:9 · 3장 · 경고 없음) - 1장 글 서식(기울임 · 밑줄 · 취소선 · 위/아래 첨자 · 색 · 형광 · URL/슬라이드 링크 · 줄바꿈 · 쪽 번호 · 테마 글꼴 · 정렬 · 세로 맞춤 · 도형 링크)
#     · 배경 단색 · 2장 글 든 둥근 사각형(채움 · 선 · 회전) · 자른 그림 · 돌린 그림 · 묶음 · 3장 100% 누적 가로 · 콤보(보조 축) 차트 · 구분 3개 · 마스터 띠 · 레이아웃 로고
#   견본 B importwarn.pptx(동영상 + OLE) → 새 문서 창 '그대로 옮기지 못한 것' 목록 + [열기] · 견본 C import43.pptx(4:3) → 경고 문구
#   ① A 가져오기(창이 바로 닫힘) + 1장 글 모형 · 화면 run ② B 경고 창 ③ 둥근 사각형 ④ 그림 ⑤ 묶음 선택 · 이동 ⑥ 마스터 잠금 ⑦ 차트 ⑧ 배경 · 구분 ⑨ C 4:3 경고
#   ⑩ A 를 PPTX 로 내보내 다시 가져와 요소 수 · 주요 값 유지 ⑪ 정리
# 기대값(EXPECT) = 이 파일의 PPTX 를 import_pptx.extract → to_deck 에 직접 넣어(서버 없이) 실측한 값. --check 로 다시 대조한다.
# 실행: clipx_run.py importpptx3_test (다른 full 검증이 5667 · testlock 을 쓰는 동안에는 돌리지 않는다)
# 정적 확인: python mk_importpptx3.py --check  (NEXA_SLIDE_WORKSPACE 없으면 <저장소>/example · 임시 폴더는 tmpfiles)
#           python mk_importpptx3.py --pptx <폴더>  (견본 PPTX 셋만 쓴다)
import base64
import io
import json
import os
import struct
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "importpptx3_test.json"
NAME_A, NAME_B, NAME_C, NAME_RT = "importpptx3.pptx", "importwarn.pptx", "import43.pptx", "importpptx3-rt.pptx"
PX = 9525
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
_C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
SECTIONS = ["도입", "도형", "차트"]
MAJOR_FONT = "Georgia"  # 테마 제목 글꼴(+mj-lt) - 덱 역할 글꼴과 겹치지 않는 이름 → face 로 남는다
LINK_URL, EL_URL = "https://example.com/a", "https://example.com/el"
BG1 = "FFF5E6"
BAND, LOGO = (0, 0, 1280, 40), (1180, 672, 80, 40)  # 마스터 띠 · 레이아웃 로고(px)


def _png(w=40, h=20):
    """왼쪽 반 빨강 · 오른쪽 반 파랑 PNG(자르기가 보이게) - Pillow 없이"""
    raw = b"".join(b"\x00" + b"".join(b"\xff\x00\x00" if x < w // 2 else b"\x00\x00\xff" for x in range(w)) for _ in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


PNG = _png()


def P(v):
    from pptx.util import Emu
    return Emu(int(round(v * PX)))


def _rezip(blob, patch=None):
    """zip 을 날짜 고정으로 다시 쓴다(patch = {부품 이름: fn(글) → 글}). 차트 내장 워크북(.xlsx)은 안쪽 zip 과 문서 속성 시각도 고정 - 다시 만들어도 같은 바이트"""
    import re
    zin = zipfile.ZipFile(io.BytesIO(blob))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if patch and info.filename in patch:
                data = patch[info.filename](data.decode("utf-8")).encode("utf-8")
            elif info.filename.endswith(".xlsx"):
                data = _rezip(data, {"docProps/core.xml": lambda t: re.sub(r"(<dcterms:(?:created|modified)[^>]*>)[^<]*", r"\g<1>2026-12-21T00:00:00Z", t)})
            zi = zipfile.ZipInfo(info.filename, date_time=(2026, 12, 21, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)
    return out.getvalue()


def _save(prs, patch=None):
    """저장 → 바이트(_rezip - 테마 글꼴 등 손질 · 날짜 고정)"""
    buf = io.BytesIO()
    prs.save(buf)
    return _rezip(buf.getvalue(), patch)


def _wide(prs):
    prs.slide_width, prs.slide_height = P(1280), P(720)


def _run(p, text, color="222222", size=18, **st):
    from lxml import etree
    from pptx.dml.color import RGBColor
    from pptx.util import Pt
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color)
    if st.get("i"):
        r.font.italic = True
    if st.get("u"):
        r.font.underline = True
    if st.get("b"):
        r.font.bold = True
    rpr = r._r.get_or_add_rPr()
    rpr.set("lang", "ko-KR")
    if st.get("strike"):
        rpr.set("strike", "sngStrike")
    if st.get("baseline"):
        rpr.set("baseline", str(st["baseline"]))
    if st.get("hl"):
        etree.SubElement(etree.SubElement(rpr, f"{_A}highlight"), f"{_A}srgbClr").set("val", st["hl"])
    if st.get("latin"):
        etree.SubElement(rpr, f"{_A}latin").set("typeface", st["latin"])
    if st.get("url"):
        r.hyperlink.address = st["url"]
    if st.get("jump") is not None:
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT
        src, dst = st["jump"]
        rid = src.part.relate_to(dst.part, RT.SLIDE)
        h = etree.SubElement(rpr, f"{_A}hlinkClick")
        h.set(f"{_R}id", rid)
        h.set("action", "ppaction://hlinksldjump")
    return r


def _sections(prs, names):
    """presentation.xml extLst 에 p14:sectionLst - 구분마다 슬라이드 하나"""
    from lxml import etree
    root = prs._element
    ext_lst = root.find(f"{_P}extLst")
    if ext_lst is None:
        ext_lst = etree.SubElement(root, f"{_P}extLst")
    ext = etree.SubElement(ext_lst, f"{_P}ext")
    ext.set("uri", "{521415D9-36F7-43E2-AB2F-B90AF26B5E84}")
    lst = etree.SubElement(ext, f"{{{P14}}}sectionLst", nsmap={"p14": P14})
    ids = [s.slide_id for s in prs.slides]
    for k, (nm, sid) in enumerate(zip(names, ids)):
        sec = etree.SubElement(lst, f"{{{P14}}}section")
        sec.set("name", nm)
        sec.set("id", "{%08X-0000-4000-8000-%012X}" % (k + 1, k + 1))
        etree.SubElement(etree.SubElement(sec, f"{{{P14}}}sldIdLst"), f"{{{P14}}}sldId").set("id", str(sid))


def _combo(chart_part_el):
    """세로 막대 두 계열 → 둘째 계열을 선 차트(보조 축)로 옮긴 콤보(barChart + lineChart, 축 id 가 다름)"""
    import copy
    from lxml import etree
    pa = chart_part_el.find(f".//{_C}plotArea")
    bar = pa.find(f"{_C}barChart")
    sers = bar.findall(f"{_C}ser")
    line = etree.Element(f"{_C}lineChart")
    etree.SubElement(line, f"{_C}grouping").set("val", "standard")
    etree.SubElement(line, f"{_C}varyColors").set("val", "0")
    s2 = sers[1]
    bar.remove(s2)
    for t in ("invertIfNegative",):
        x = s2.find(f"{_C}{t}")
        if x is not None:
            s2.remove(x)
    mk = etree.Element(f"{_C}marker")
    etree.SubElement(mk, f"{_C}symbol").set("val", "none")
    cat = s2.find(f"{_C}cat")
    (cat if cat is not None else s2.find(f"{_C}tx")).addprevious(mk)
    line.append(s2)
    etree.SubElement(line, f"{_C}marker").set("val", "1")
    etree.SubElement(line, f"{_C}axId").set("val", "50001")
    etree.SubElement(line, f"{_C}axId").set("val", "50002")
    bar.addnext(line)
    cat_ax, val_ax = pa.find(f"{_C}catAx"), pa.find(f"{_C}valAx")
    cat2, val2 = copy.deepcopy(cat_ax), copy.deepcopy(val_ax)
    cat2.find(f"{_C}axId").set("val", "50001")
    cat2.find(f"{_C}crossAx").set("val", "50002")
    d = cat2.find(f"{_C}delete")
    if d is not None:
        d.set("val", "1")
    val2.find(f"{_C}axId").set("val", "50002")
    val2.find(f"{_C}crossAx").set("val", "50001")
    ap = val2.find(f"{_C}axPos")
    if ap is not None:
        ap.set("val", "r")
    g = val2.find(f"{_C}majorGridlines")
    if g is not None:
        val2.remove(g)
    cr = val2.find(f"{_C}crosses")
    if cr is not None:
        cr.set("val", "max")
    val_ax.addnext(cat2)
    cat2.addnext(val2)


def build_a():
    """견본 A - 16:9 · 3장 · 마스터 띠 · 레이아웃(빈 화면) 로고 · 구분 3개 · 1장 배경 단색 · 테마 제목 글꼴 Georgia"""
    from lxml import etree
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.util import Emu
    prs = Presentation()
    _wide(prs)
    lay = prs.slide_layouts[6]
    mas = lay.slide_master
    s1, s2, s3 = (prs.slides.add_slide(lay) for _ in range(3))
    # 마스터 띠 · 레이아웃 로고 - 1장에 만든 뒤 마스터 · 레이아웃 spTree 로 옮긴다(_make_master_sample 과 같은 방법)
    band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, P(BAND[0]), P(BAND[1]), P(BAND[2]), P(BAND[3]))
    band.fill.solid()
    band.fill.fore_color.rgb = RGBColor(0x00, 0x33, 0x66)
    band.line.fill.background()
    band.name = "마스터 띠"
    mas.shapes._spTree.append(band._element)
    logo = s1.shapes.add_picture(io.BytesIO(PNG), P(LOGO[0]), P(LOGO[1]), P(LOGO[2]), P(LOGO[3]))
    logo.name = "로고"
    blip = logo._element.find(f".//{_A}blip")
    img_part = s1.part.related_part(blip.get(f"{_R}embed"))
    blip.set(f"{_R}embed", lay.part.relate_to(img_part, RT.IMAGE))
    lay.shapes._spTree.append(logo._element)
    # 1장 - 서식 많은 글 상자(가운데 · 세로 가운데 · 18pt · 기준 색 222222)
    tb = s1.shapes.add_textbox(P(60), P(70), P(900), P(150))
    tb.name = "서식 글"
    tf = tb.text_frame
    tf.word_wrap = True
    tf._txBody.find(f"{_A}bodyPr").set("anchor", "ctr")
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    for t, kw in (("보통 ", {}), ("기울임", {"i": 1}), (" ", {}), ("밑줄", {"u": 1}), (" ", {}), ("취소", {"strike": 1}), (" x", {}), ("2", {"baseline": 30000}),
                  (" H", {}), ("2", {"baseline": -25000}), ("O ", {}), ("빨강", {"color": "FF0000"}), (" ", {}), ("형광", {"hl": "FFFF00"}), (" ", {}),
                  ("누리집", {"url": LINK_URL}), (" ", {}), ("둘째 장", {"jump": (s1, s2)})):
        _run(p, t, **kw)
    p.add_line_break()
    _run(p, "쪽 ")
    fld = etree.SubElement(p._p, f"{_A}fld")
    fld.set("id", "{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}")
    fld.set("type", "slidenum")
    rp = etree.SubElement(fld, f"{_A}rPr")
    rp.set("lang", "ko-KR")
    rp.set("sz", "1800")
    etree.SubElement(etree.SubElement(rp, f"{_A}solidFill"), f"{_A}srgbClr").set("val", "222222")
    etree.SubElement(fld, f"{_A}t").text = "‹#›"
    end = p._p.find(f"{_A}endParaRPr")
    if end is not None:
        p._p.remove(end)
        p._p.append(end)
    # 테마 제목 글꼴(+mj-lt) · 오른쪽 · 아래 맞춤 · 굵게 · 21pt(28px) · 색 336699
    t2 = s1.shapes.add_textbox(P(60), P(250), P(600), P(80))
    t2.name = "테마 글꼴"
    t2.text_frame._txBody.find(f"{_A}bodyPr").set("anchor", "b")
    p2 = t2.text_frame.paragraphs[0]
    p2.alignment = PP_ALIGN.RIGHT
    _run(p2, "Theme Georgia", color="336699", size=21, b=1, latin="+mj-lt")
    # 도형 클릭 링크(요소 link)
    t3 = s1.shapes.add_textbox(P(60), P(360), P(400), P(60))
    t3.name = "링크 글"
    _run(t3.text_frame.paragraphs[0], "누르면 이동")
    t3.click_action.hyperlink.address = EL_URL
    s1.background.fill.solid()
    s1.background.fill.fore_color.rgb = RGBColor.from_string(BG1)
    # 2장 - 글 든 둥근 사각형 · 자른 그림 · 돌린 그림 · 묶음
    rr = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, P(60), P(80), P(300), P(140))
    rr.name = "둥근 글"
    rr.fill.solid()
    rr.fill.fore_color.rgb = RGBColor(0x33, 0x66, 0x99)
    rr.line.color.rgb = RGBColor(0xFF, 0x00, 0x00)
    rr.line.width = Emu(19050)
    rr.rotation = 15
    _run(rr.text_frame.paragraphs[0], "둥근 글", color="FFFFFF")
    pc = s2.shapes.add_picture(io.BytesIO(PNG), P(420), P(80), P(240), P(180))
    pc.name = "자른 그림"
    pc.crop_left, pc.crop_right = 0.25, 0.25
    pc._element.find(f".//{_P}cNvPr").set("descr", "자른 그림 설명")
    pr = s2.shapes.add_picture(io.BytesIO(PNG), P(760), P(80), P(200), P(100))
    pr.name = "돌린 그림"
    pr.rotation = 30
    grp = s2.shapes.add_group_shape()
    grp.name = "묶음"
    g1 = grp.shapes.add_shape(MSO_SHAPE.RECTANGLE, P(60), P(320), P(140), P(120))
    g1.fill.solid()
    g1.fill.fore_color.rgb = RGBColor(0xAA, 0x00, 0x00)
    g1.line.fill.background()
    g2 = grp.shapes.add_shape(MSO_SHAPE.OVAL, P(220), P(320), P(140), P(120))
    g2.fill.solid()
    g2.fill.fore_color.rgb = RGBColor(0x00, 0x00, 0xAA)
    g2.line.fill.background()
    _run(g2.text_frame.paragraphs[0], "안", color="FFFFFF")
    # 3장 - 100% 누적 가로 막대(범례 아래) · 콤보(세로 막대 + 선 보조 축)
    cd = CategoryChartData()
    cd.categories = ["가", "나", "다"]
    cd.add_series("A", (1, 2, 3))
    cd.add_series("B", (3, 2, 1))
    c1 = s3.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED_100, P(60), P(80), P(560), P(320), cd)
    c1.name = "백분율 가로"
    c1.chart.has_legend = True
    c1.chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    c1.chart.legend.include_in_layout = False
    cd2 = CategoryChartData()
    cd2.categories = ["1월", "2월", "3월"]
    cd2.add_series("매출", (10, 20, 30))
    cd2.add_series("비율", (0.1, 0.5, 0.9))
    c2 = s3.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, P(660), P(80), P(560), P(320), cd2)
    c2.name = "콤보"
    c2.chart.has_legend = True
    c2.chart.legend.position = XL_LEGEND_POSITION.RIGHT
    c2.chart.legend.include_in_layout = False
    _combo(c2.chart._chartSpace)
    _sections(prs, SECTIONS)
    return _save(prs, {"ppt/theme/theme1.xml": _major_font})


def _major_font(xml):
    import re
    return re.sub(r'(<a:majorFont><a:latin typeface=")[^"]*(")', lambda m: m.group(1) + MAJOR_FONT + m.group(2), xml, count=1)


def build_b():
    """견본 B - 16:9 · 1장 · 글 상자 + 동영상 + OLE(포함 개체) → 경고 두 줄"""
    from pptx import Presentation
    prs = Presentation()
    _wide(prs)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(P(60), P(60), P(600), P(60))
    _run(tb.text_frame.paragraphs[0], "경고 견본")
    s.shapes.add_movie(io.BytesIO(b"\x00\x00\x00\x18ftypmp42"), P(60), P(200), P(320), P(180), poster_frame_image=io.BytesIO(PNG), mime_type="video/mp4")
    s.shapes.add_ole_object(io.BytesIO(b"PK\x03\x04 not really an xlsx"), "Excel.Sheet.12", P(500), P(200), P(240), P(160))
    return _save(prs)


def build_c():
    """견본 C - 4:3(python-pptx 기본 10 × 7.5 인치) · 1장 · 글 상자 → 4:3 경고"""
    from pptx import Presentation
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(P(60), P(60), P(600), P(60))
    _run(tb.text_frame.paragraphs[0], "4:3 견본")
    return _save(prs)


# 기대값 - build_a · b · c 를 import_pptx.extract → to_deck 에 직접 넣어(서버 없이 · NEXA_SLIDE_WORKSPACE=example) 실측한 값(--check 가 다시 대조).
# face 는 테마 제목 글꼴(Georgia) 하나만 본다 - 나머지 글의 face(테마 본문 동아시아 글꼴 '맑은 고딕')는 작업 공간 역할 글꼴에 따라 생략될 수 있다.
RICH_TEXT = ("보통 *기울임* __밑줄__ ~~취소~~ x^{2} H_{2}O [[#FF0000|빨강]] [[bg:#FFFF00|형광]] [[link:" + LINK_URL + "|누리집]] [[link:#2|둘째 장]]\n쪽 {page}")
EXPECT = {
    "url": LINK_URL, "face": MAJOR_FONT, "richText": RICH_TEXT,  # richText = 막음 글자(U+200A · U+200B)를 뺀 글
    "kinds": [["rect", "image", "text", "text", "text"], ["rect", "image", "rect", "image", "image", "group"], ["rect", "image", "chart", "chart"]],
    "rich": {"type": "text", "x": 60, "y": 70, "w": 900, "h": 150, "size": 24, "color": "#222222", "align": "center", "valign": "middle", "lineHeight": 1.2, "pad": [4.8, 9.6, 4.8, 9.6]},
    "theme": {"type": "text", "x": 60, "y": 250, "w": 600, "h": 80, "size": 28, "color": "#336699", "bold": True, "face": MAJOR_FONT, "align": "right", "valign": "bottom"},
    "elink": {"type": "text", "x": 60, "y": 360, "w": 400, "h": 60, "link": EL_URL},
    "rrect": {"type": "rect", "x": 60, "y": 80, "w": 300, "h": 140, "fill": "#336699", "stroke": "#FF0000", "strokeWidth": 2, "rot": 15, "radius": 23.3, "color": "#FFFFFF", "size": 24},
    "crop": {"type": "image", "x": 420, "y": 80, "w": 240, "h": 180, "crop": [0.25, 0, 0.25, 0], "alt": "자른 그림 설명"},
    "rotpic": {"type": "image", "x": 760, "y": 80, "w": 200, "h": 100, "rot": 30},
    "group": {"type": "group", "x": 60, "y": 320, "w": 300, "h": 120},
    "kids": [{"type": "rect", "x": 0, "y": 0, "w": 140, "h": 120, "fill": "#AA0000"}, {"type": "ellipse", "x": 160, "y": 0, "w": 140, "h": 120, "fill": "#0000AA", "color": "#FFFFFF"}],
    "band": {"type": "rect", "x": BAND[0], "y": BAND[1], "w": BAND[2], "h": BAND[3], "fill": "#003366", "locked": True},
    "logo": {"type": "image", "x": LOGO[0], "y": LOGO[1], "w": LOGO[2], "h": LOGO[3], "locked": True},
    "bar100": {"type": "chart", "x": 60, "y": 80, "w": 560, "h": 320, "chart": "stackedBar100", "categories": ["가", "나", "다"],
               "series": [{"name": "A", "values": [1, 2, 3]}, {"name": "B", "values": [3, 2, 1]}], "legend": "bottom"},
    "combo": {"type": "chart", "x": 660, "y": 80, "w": 560, "h": 320, "chart": "combo", "categories": ["1월", "2월", "3월"],
              "series": [{"name": "매출", "values": [10, 20, 30]}, {"name": "비율", "values": [0.1, 0.5, 0.9]}], "lineSeries": [1], "secondaryAxis": True, "legend": "right"},
    "bg": ["#" + BG1, "#FFFFFF", "#FFFFFF"],  # 2 · 3장 = 마스터 bgRef(bg1) 단색
    "section": SECTIONS,
    "warnB": ["슬라이드 1: 동영상·소리 1개는 가져오지 못했습니다", "슬라이드 1: 포함 개체(OLE) 1개는 가져오지 못했습니다"],
    "warnC": "4:3 슬라이드를 16:9 덱 폭(1280)에 맞춰 옮겼습니다 - 높이가 960px 라 아래쪽은 장(720) 밖으로 나갈 수 있습니다",
    "c43": {"type": "text", "x": 80, "y": 80, "w": 800, "h": 80},  # 4:3 - 폭 960 → 1280 환산(× 4/3)
    # ⑩ 왕복(덱 A → POST /api/export → 같은 가져오기) 뒤 같아야 하는 키 - 개발 쪽 '왕복에서 달라지는 것'(색 토큰 → hex · 차트 colors/size 기본값 명시 · locked ·
    #    액자 효과 · 묶음 자식 효과/링크 · bullets 수준 …)과 src · id 는 뺀다. 실측: 그 밖 차이는 {page} → '1'(쪽 번호 필드가 글로 나감 - 아래 RT_PAGE)뿐
    "rtSlide": ["bg", "section"],
    "rtEl": ["type", "x", "y", "w", "h", "text", "size", "color", "bold", "align", "valign", "lineHeight", "pad", "face", "link", "fill", "stroke", "strokeWidth",
             "rot", "radius", "crop", "alt", "chart", "categories", "series", "lineSeries", "secondaryAxis", "legend"],
    "rtKid": ["type", "x", "y", "w", "h", "fill", "text", "color"],
}
RT_PAGE = True  # 실측: export 가 {page} 를 장 번호 글('1')로 써서 다시 가져오면 필드가 아니다 - 단언은 {page} 를 장 번호로 바꿔 비교


def scenario(b64a, b64b, b64c):
    X = json.dumps(EXPECT, ensure_ascii=False)
    PRE = (r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const MIME='application/vnd.openxmlformats-officedocument.presentationml.presentation';
const mkFileOf=(b,n)=>{const u8=Uint8Array.from(atob(b),c=>c.charCodeAt(0)); return new File([u8],n,{type:MIME});};
const setFileOf=(inp,f)=>{const dt=new DataTransfer(); dt.items.add(f); inp.files=dt.files; inp.dispatchEvent(new Event('change',{bubbles:true}));};
const X=""" + X + r""";
const S=window.NexaStudioLink.S; await until(()=>S.deck&&S.deck.slides,15000);
const els=()=>(S.deck.slides[S.cur]||{}).elements||[];
const E=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const nz=(t)=>String(t==null?'':t).replace(/[ ​]/g,'');
const pick=(o,ks)=>{const r={}; for(const k of ks) r[k]=o?o[k]:undefined; return r;};
const same=(a,b)=>J(a)===J(b);
const diff=(o,want)=>{const ks=Object.keys(want); const bad=ks.filter(k=>!same(o?o[k]:undefined,want[k])); return bad.length?{got:pick(o,bad),want:pick(want,bad)}:null;};
const byText=(s)=>els().find(e=>nz(e.text).includes(s));
const ld=(k)=>sessionStorage.getItem(k);
const down=async(id)=>{const el=E(id); if(!el) return false; const r=el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:r.left+r.width/2,clientY:r.top+r.height/2,pointerId:1,isPrimary:true})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1})); await w(250); return true;};
const KD=(key,o)=>document.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})}));
const esc=async()=>{if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); KD('Escape'); await w(150); KD('Escape'); await w(150);};
const openImport=async(file)=>{const lb=q('[data-dk="list"]'); if(!lb) return 'no deck list button';
 lb.click(); await w(400); const nb=qa('.menu button').find(b=>/새 덱/.test(b.textContent)); if(!nb) return J({menu:qa('.menu button').map(b=>b.textContent.trim())});
 nb.click(); if(!await until(()=>q('.nd-back .nd-kinds button'),8000)) return 'no new-doc dialog';
 const kb=q('.nd-back .nd-kinds button.on'); if(!kb||kb.dataset.kind!=='deck'){ const d=q('.nd-back .nd-kinds [data-kind="deck"]'); if(!d) return 'no deck kind'; d.click(); }
 if(!await until(()=>q('.nd-back #ndFile')&&q('.nd-back #ndImport'),8000)) return 'no import button';
 setFileOf(q('.nd-back #ndFile'),file); return '';};
const goDeck=async(id,n)=>{if(!id) return false; if(!(S.id===id&&S.cur===n-1)) location.hash=id+'/'+n; return await until(()=>S.id===id&&S.cur===n-1&&els().length&&E(els()[els().length-1].id),15000);};
const probe=(id0,mark)=>{const rec={fr:[]}; let on=true; const tick=()=>{if(!on) return; if(S.id!==id0&&rec.fr.length<3){const h=q('#host'); rec.fr.push({id:S.id,nw:!!h&&h.textContent.includes(mark)});} requestAnimationFrame(tick);}; requestAnimationFrame(tick); return [rec,()=>{on=false;}];};
const watchDlg=()=>{const st={open:false,warn:''}; let on=true; const tick=()=>{if(!on) return; const ok=q('.nd-back #ndOk'); if(ok&&ok.textContent.trim()==='열기'){st.open=true; st.warn=(q('#ndErr')||{}).textContent||'';} requestAnimationFrame(tick);}; requestAnimationFrame(tick); return [st,()=>{on=false;}];};
""")
    A = "window.__A='" + b64a + "';\n"
    B = "window.__B='" + b64b + "';\n"
    C = "window.__C='" + b64c + "';\n"
    deck_a = r"""const ida=ld('i3_a'); if(!ida) return 'no deck A id';
"""
    warn_dialog = r"""
const shown=await until(()=>q('.nd-back')&&q('#ndOk')&&q('#ndOk').textContent.trim()==='열기',40000);
const html=(q('#ndErr')||{}).innerHTML||'', txt=(q('#ndErr')||{}).textContent||'', still=S.id===id0;
"""
    steps = [
        {"name": f"① 견본 A({NAME_A} · 3장) ☰ › '새 덱…' › 'PowerPoint(.pptx)에서 가져오기' → 경고 없음 = 창이 [열기] 없이 바로 닫히고 새 덱이 열림(PG-198 - 덱이 바뀐 첫 프레임에 이미 새 글) · "
                 "장별 요소 종류(마스터 띠 · 로고가 맨 앞) · 1장 서식 글 모형(글 = 기울임 · 밑줄 · 취소선 · 위/아래 첨자 · [[#FF0000|빨강]] · [[bg:#FFFF00|형광]] · URL/슬라이드 링크 · 줄바꿈 · {page} · 크기 24 · 색 #222222 · 가운데 · 세로 가운데) · "
                 "테마 글꼴 글(face Georgia · 오른쪽 · 아래 · 굵게 · 28 · #336699) · 도형 링크(link) + 화면 run(기울임 · 밑줄 · 취소선 · 첨자 위치 · 빨강 · 형광 배경 · a.rs-a 두 링크 · '쪽 1' · data-link · Georgia)",
         "js": A + PRE + r"""
const id0=S.id; ['i3_a','i3_b','i3_c','i3_rt'].forEach(k=>sessionStorage.removeItem(k));
const [pr,stopP]=probe(id0,'기울임'); const [dl,stopD]=watchDlg();
const e=await openImport(mkFileOf(window.__A,'""" + NAME_A + r"""')); if(e){ stopP(); stopD(); return e; }
const opened=await until(()=>!q('.nd-back')&&S.id&&S.id!==id0&&S.deck&&S.deck.title==='""" + NAME_A[:-5] + r"""'&&S.cur===0&&els().length&&E(els()[els().length-1].id),40000);
await w(200); stopP(); stopD();
if(!opened) return J({opened,id:S.id,title:S.deck&&S.deck.title,err:(q('#ndErr')||{}).textContent,dl});
sessionStorage.setItem('i3_a',S.id);
const kinds=S.deck.slides.map(s=>(s.elements||[]).map(x=>x.type));
const r=byText('기울임'), t=byText('Theme Georgia'), l=byText('누르면 이동'); const bad={};
if(!same(kinds,X.kinds)) bad.kinds=kinds;
if(dl.open) bad.dlg=dl;
if(!pr.fr[0]||!pr.fr[0].nw) bad.first=pr.fr;
const d1=diff(r,X.rich); if(d1) bad.rich=d1; if(!r||nz(r.text)!==X.richText) bad.richText=r&&nz(r.text);
const d2=diff(t,X.theme); if(d2) bad.theme=d2; const d3=diff(l,X.elink); if(d3) bad.elink=d3;
if(Object.keys(bad).length) return J(bad);
await until(()=>E(r.id)&&E(r.id).querySelector('a.rs-a'),8000);
const R=E(r.id); const sp=[...R.querySelectorAll('span')].filter(s=>!s.querySelector('span'));
const one=(x)=>sp.find(s=>nz(s.textContent)===x); const twos=sp.filter(s=>nz(s.textContent)==='2');
const it=one('기울임'), un=one('밑줄'), st=one('취소'), rd=one('빨강'), hl=one('형광');
const a1=R.querySelector('a.rs-a[data-link="'+X.url+'"]'), a2=R.querySelector('a.rs-a[data-link="#2"]');
const m={it:it&&it.style.fontStyle,un:un&&un.style.textDecoration,st:st&&st.style.textDecoration,sup:twos.map(s=>s.style.top),rd:rd&&rd.style.color,hl:hl&&hl.style.background,
 a1:a1&&nz(a1.textContent),a2:a2&&nz(a2.textContent),page:nz(R.textContent).includes('쪽 1'),elink:E(l.id)?E(l.id).dataset.link:null,face:!!E(t.id)&&E(t.id).innerHTML.includes(X.face)};
const ok=m.it==='italic'&&/underline/.test(m.un||'')&&/line-through/.test(m.st||'')&&m.sup.includes('-0.45em')&&m.sup.includes('0.2em')&&m.rd==='rgb(255, 0, 0)'&&/rgb\(255, 255, 0\)/.test(m.hl||'')
 &&m.a1==='누리집'&&m.a2==='둘째 장'&&m.page&&m.elink===X.elink.link&&m.face;
return ok||J(m);"""},
        {"name": f"② 견본 B({NAME_B} - 동영상 + OLE) 가져오기 → 새 문서 창이 닫히지 않고 '가져왔습니다. 그대로 옮기지 못한 것:' + '· 슬라이드 1: 동영상·소리 1개는 …' · '· 슬라이드 1: 포함 개체(OLE) 1개는 …' · 단추 [열기] · "
                 "덱은 아직 그대로 → [열기] 누르면 창이 닫히고 importwarn 덱(글 상자 1개)이 열림(첫 프레임에 새 글 - drawNow)",
         "js": B + PRE + deck_a + r"""
if(S.id!==ida) return 'deck A not open '+S.id;
await esc(); const id0=S.id; const [pr,stopP]=probe(id0,'경고 견본');
const e=await openImport(mkFileOf(window.__B,'""" + NAME_B + r"""')); if(e){ stopP(); return e; }""" + warn_dialog + r"""
const lines=X.warnB.map(x=>txt.includes('· '+x));
if(!shown||!/<b>가져왔습니다\.<\/b>/.test(html)||!/그대로 옮기지 못한 것/.test(txt)||lines.includes(false)||!still){ stopP(); return J({shown,html:html.slice(0,600),lines,still}); }
q('#ndOk').click();
const opened=await until(()=>!q('.nd-back')&&S.id!==id0&&S.deck&&S.deck.title==='""" + NAME_B[:-5] + r"""'&&E((els()[0]||{}).id),20000);
await w(200); stopP();
if(opened) sessionStorage.setItem('i3_b',S.id);
const kinds=els().map(x=>x.type);
return (opened&&same(kinds,['text'])&&!!pr.fr[0]&&pr.fr[0].nw)||J({opened,id:S.id,title:S.deck&&S.deck.title,kinds,fr:pr.fr});"""},
        {"name": "③ 덱 A 2장 - 글 든 둥근 사각형 = 요소 하나(rect · 채움 #336699 · 선 #FF0000 2 · 회전 15 · 반경 23.3 · 글 '둥근 글' 흰색 24) · 같은 자리에 다른 요소 없음 · 화면 rotate(15deg) · 눌러 고를 수 있음",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,2)) return 'cannot open A/2 '+J({id:S.id,cur:S.cur});
await esc();
const r=byText('둥근 글'); const d=diff(r,X.rrect); const at=els().filter(e=>e.x===60&&e.y===80); const tx=r&&nz(r.text);
const el=r&&E(r.id); const tf=el?el.style.transform:''; const dom=!!el&&nz(el.textContent).includes('둥근 글');
let sel=false; if(r){ await down(r.id); sel=S.sel===r.id; } await esc();
return (!d&&tx==='둥근 글'&&at.length===1&&/rotate\(15deg\)/.test(tf)&&dom&&sel)||J({d,tx,at:at.map(e=>e.type),tf,dom,sel});"""},
        {"name": "④ 덱 A 2장 - 자른 그림(crop [0.25,0,0.25,0] · 대체 텍스트) · 돌린 그림(rot 30) 모형 + 화면: 그림이 실제로 읽힘(naturalWidth 40) · 자른 그림 = overflow hidden 안에서 img left -120px · 폭 480px · 높이 180px · alt · 돌린 그림 rotate(30deg)",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,2)) return 'cannot open A/2 '+J({id:S.id,cur:S.cur});
const ims=els().filter(e=>e.type==='image'&&!e.locked); const c=ims.find(e=>e.crop), r=ims.find(e=>e.rot);
const d1=diff(c,X.crop), d2=diff(r,X.rotpic); if(d1||d2) return J({d1,d2,ims});
const ok1=await until(()=>{const i=E(c.id)&&E(c.id).querySelector('img.rs-img'); return i&&i.complete&&i.naturalWidth>0;},10000);
const ci=E(c.id).querySelector('img.rs-img'), box=ci&&ci.parentElement;
const m={ok1,left:ci&&ci.style.left,width:ci&&ci.style.width,height:ci&&ci.style.height,ov:box&&box.style.overflow,nw:ci&&ci.naturalWidth,alt:ci&&ci.alt,tf:E(r.id)&&E(r.id).style.transform};
const ok=!!ok1&&m.left==='-120px'&&m.width==='480px'&&m.height==='180px'&&m.ov==='hidden'&&m.nw===40&&m.alt===X.crop.alt&&/rotate\(30deg\)/.test(m.tf||'');
return ok||J(m);"""},
        {"name": "⑤ 덱 A 2장 - 묶음 유지(group 60,320 300×120 · 자식 rect #AA0000 · ellipse #0000AA '안' 상대 좌표) · 화면 자식 2개 · 자식을 누르면 묶음이 선택됨(group_test 와 같은 판정 - S.sel = 묶음 · [묶음 풀기] 단추) · → 키로 묶음 x+1(자식 상대 좌표 그대로) · ← 로 되돌림",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,2)) return 'cannot open A/2 '+J({id:S.id,cur:S.cur});
await esc(); if(S.mode!=='edit'){ KD('e'); await w(200); }
const g=els().find(e=>e.type==='group'); const d=diff(g,X.group);
const kd=X.kids.map((k,i)=>diff(((g||{}).children||[])[i],k)).filter(Boolean); const kt=g&&g.children&&g.children[1]?nz(g.children[1].text):null;
if(d||kd.length||kt!=='안') return J({d,kd,kt});
const nk=E(g.id)?E(g.id).querySelectorAll(':scope > .rs-el').length:0;
await down(g.children[0].id); const sel=S.sel===g.id, ung=!!q('[data-act="ungroup"]');
const gx=()=>els().find(e=>e.id===g.id); const x0=gx().x, ch0=J(gx().children.map(c=>[c.x,c.y]));
KD('ArrowRight'); const mv=await until(()=>gx().x===x0+1,3000); const ch1=J(gx().children.map(c=>[c.x,c.y])); const dl=E(g.id)?E(g.id).style.left:'';
KD('ArrowLeft'); const back=await until(()=>gx().x===x0,3000);
await esc();
return (nk===2&&sel&&ung&&!!mv&&ch1===ch0&&dl===(x0+1)+'px'&&!!back)||J({nk,sel,ung,mv,ch0,ch1,dl,back,mode:S.mode,selId:S.sel});"""},
        {"name": "⑥ 마스터 띠(rect 0,0 1280×40 #003366) · 레이아웃 로고(그림 1180,672 80×40)가 세 장 모두 맨 아래(요소 0 · 1)에 locked · 슬라이드 요소는 잠기지 않음 · 화면(3장) 맨 아래 두 요소가 그 둘 · 로고 그림 읽힘",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,3)) return 'cannot open A/3 '+J({id:S.id,cur:S.cur});
const bad=[];
S.deck.slides.forEach((s,i)=>{const es=s.elements||[]; const d1=diff(es[0],X.band), d2=diff(es[1],X.logo); if(d1||d2) bad.push([i,d1,d2]); const lk=es.slice(2).filter(e=>e.locked).map(e=>e.id); if(lk.length) bad.push([i,'locked',lk]);});
const es=els(); const top=qa('#host > .rs-slide > .rs-el').map(n=>n.dataset.id);
const dom=top[0]===es[0].id&&top[1]===es[1].id;
const img=await until(()=>{const i=E(es[1].id)&&E(es[1].id).querySelector('img'); return i&&i.complete&&i.naturalWidth>0;},10000);
return (!bad.length&&dom&&!!img)||J({bad,top:top.slice(0,3),ids:es.slice(0,2).map(e=>e.id),img});"""},
        {"name": "⑦ 덱 A 3장 - 차트: 100% 누적 가로(stackedBar100 · 범례 아래 · 계열 A/B) · 콤보(combo · 선 계열 [1] · 보조 축 · 범례 오른쪽) 모형 값 + 화면 svg",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,3)) return 'cannot open A/3 '+J({id:S.id,cur:S.cur});
const cs=els().filter(e=>e.type==='chart'); const b=cs.find(c=>c.chart==='stackedBar100'), c=cs.find(c=>c.chart==='combo');
const d1=diff(b,X.bar100), d2=diff(c,X.combo); if(d1||d2) return J({d1,d2,got:cs.map(x=>x.chart)});
const sv=await until(()=>E(b.id)&&E(b.id).querySelector('svg')&&E(c.id)&&E(c.id).querySelector('svg'),8000);
return !!sv||'chart svg missing';"""},
        {"name": "⑧ 덱 A - 배경 단색(1장 #FFF5E6 · 2 · 3장 마스터 bgRef #FFFFFF) · 구분(section 도입 · 도형 · 차트) 모형 + 1장 화면 배경 rgb(255, 245, 230)",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,1)) return 'cannot open A/1 '+J({id:S.id,cur:S.cur});
const bgs=S.deck.slides.map(s=>s.bg||null), secs=S.deck.slides.map(s=>s.section||null);
const bgd=await until(()=>q('#host .rs-slide')&&getComputedStyle(q('#host .rs-slide')).backgroundColor==='rgb(255, 245, 230)',8000);
return (same(bgs,X.bg)&&same(secs,X.section)&&!!bgd)||J({bgs,secs,bg:q('#host .rs-slide')&&getComputedStyle(q('#host .rs-slide')).backgroundColor});"""},
        {"name": f"⑨ 견본 C({NAME_C} - 4:3) 가져오기 → 창에 '· 4:3 슬라이드를 16:9 덱 폭(1280)에 맞춰 옮겼습니다 - 높이가 960px 라 …' + [열기] → import43 덱(글 상자 80,80 800×80 = × 4/3 환산)",
         "js": C + PRE + deck_a + r"""
if(!await goDeck(ida,1)) return 'cannot open A/1 '+J({id:S.id,cur:S.cur});
await esc(); const id0=S.id;
const e=await openImport(mkFileOf(window.__C,'""" + NAME_C + r"""')); if(e) return e;""" + warn_dialog + r"""
if(!shown||!/<b>가져왔습니다\.<\/b>/.test(html)||!txt.includes('· '+X.warnC)||!still) return J({shown,txt:txt.slice(0,600),still});
q('#ndOk').click();
const opened=await until(()=>!q('.nd-back')&&S.id!==id0&&S.deck&&S.deck.title==='""" + NAME_C[:-5] + r"""'&&E((els()[0]||{}).id),20000);
if(opened) sessionStorage.setItem('i3_c',S.id);
const d=diff(els()[0],X.c43);
return (opened&&els().length===1&&!d)||J({opened,id:S.id,title:S.deck&&S.deck.title,d,n:els().length});"""},
        {"name": f"⑩ 왕복 - 덱 A PPTX 내보내기(POST /api/export/<id>) → 그 PPTX({NAME_RT})를 같은 가져오기로 → 경고 없음(창 바로 닫힘) · 장 수 · 장별 요소 수 · bg · section · 요소 주요 값(종류 · 자리 · 글 · 크기 · 색 · 정렬 · 채움 · 선 · 회전 · 반경 · 자르기 · 대체 텍스트 · 차트 · 묶음 자식)이 덱 A 와 같음"
                 " (뺀 것: locked · src · id · 차트 colors/size · {page} 는 장 번호로 바꿔 비교 - 내보내기가 쪽 번호를 글로 씀)",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,1)) return 'cannot open A/1 '+J({id:S.id,cur:S.cur});
await esc(); await until(()=>!S.dirty,10000);
const orig=JSON.parse(J(S.deck.slides));
const ex=await (await fetch('/api/export/'+encodeURIComponent(ida),{method:'POST'})).json(); if(!ex.url) return J({ex});
const buf=new Uint8Array(await (await fetch(ex.url)).arrayBuffer()); if(buf[0]!==0x50||buf[1]!==0x4b) return 'export not zip '+buf.length;
const id0=S.id; const [dl,stopD]=watchDlg();
const e=await openImport(new File([buf],'""" + NAME_RT + r"""',{type:MIME})); if(e){ stopD(); return e; }
const opened=await until(()=>!q('.nd-back')&&S.id&&S.id!==id0&&S.deck&&S.deck.title==='""" + NAME_RT[:-5] + r"""'&&els().length&&E(els()[els().length-1].id),40000);
stopD(); if(opened) sessionStorage.setItem('i3_rt',S.id);
if(!opened) return J({opened,id:S.id,title:S.deck&&S.deck.title,err:(q('#ndErr')||{}).textContent,dl});
const B=S.deck.slides, bad=[]; if(dl.open) bad.push(['dlg',dl.warn]);
if(orig.length!==B.length) return J({n:[orig.length,B.length]});
const tv=(v,i)=>v==null?null:nz(v).split('{page}').join(String(i+1));
orig.forEach((sa,i)=>{const sb=B[i]; for(const k of X.rtSlide) if(!same(sa[k]??null,sb[k]??null)) bad.push([i,k,sa[k],sb[k]]);
 const ea=sa.elements||[], eb=sb.elements||[]; if(ea.length!==eb.length){ bad.push([i,'n',ea.length,eb.length]); return; }
 ea.forEach((a,j)=>{const b=eb[j]; for(const k of X.rtEl){ const va=k==='text'?tv(a[k],i):(a[k]??null), vb=k==='text'?tv(b[k],i):(b[k]??null); if(!same(va,vb)) bad.push([i,j,k,va,vb]); }
  (a.children||[]).forEach((c,m)=>{const d=(b.children||[])[m]||{}; for(const k of X.rtKid){ const va=k==='text'?tv(c[k],i):(c[k]??null), vb=k==='text'?tv(d[k],i):(d[k]??null); if(!same(va,vb)) bad.push([i,j,'kid'+m,k,va,vb]); }});});});
return !bad.length||J(bad.slice(0,12));"""},
        {"name": "⑪ 정리 - 가져온 덱 넷(A · B · C · 왕복) 지우기(POST /api/decks delete → 휴지통) · /api/decks 목록에 남지 않음",
         "js": r"""const J=(o)=>JSON.stringify(o); const ks=['i3_rt','i3_c','i3_b','i3_a']; const ids=ks.map(k=>sessionStorage.getItem(k)).filter(Boolean); const st=[];
for(const id of ids){ const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J({action:'delete',id})}); st.push(r.status); }
ks.forEach(k=>sessionStorage.removeItem(k));
const l=await (await fetch('/api/decks',{cache:'no-store'})).json(); const left=(Array.isArray(l)?l:[]).filter(d=>ids.includes(d.id)).map(d=>d.id+':'+d.title);
return (ids.length===4&&st.every(x=>x===200)&&!left.length)||('cleanup '+J({ids,st,left}));"""},
    ]
    return {"base": "http://127.0.0.1:5667", "timeout": 600, "ignoreErrors": "api/engine( |$)", "pages": [
        {"url": "/studio/#tbltest/1", "wait": 3000, "steps": steps},
    ]}


def _diff(o, want):
    return {k: [(o or {}).get(k), v] for k, v in want.items() if (o or {}).get(k) != v}


def check():
    """정적 대조 - 견본을 import_pptx.extract → to_deck 에 직접 넣어 EXPECT 와 견주고, 덱 A 를 export_pptx.export → 다시 가져와 왕복 키를 본다(서버 · Office 없음)"""
    os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(ROOT / "example"))
    sys.path.insert(0, str(ROOT / "studio"))
    import tmpfiles
    import import_pptx as ip
    import export_pptx as ep
    nz = lambda t: None if t is None else str(t).replace(" ", "").replace("​", "")  # noqa: E731
    bad = []
    with tmpfiles.temp_dir("imp3chk") as d:
        ip.REPO = ep.REPO = d  # 그림 src(작업 공간 기준)를 임시 폴더 기준으로 - 작업 공간 assets 를 어지르지 않게

        def deck_of(name, data):
            f = d / f"{name}.pptx"
            f.write_bytes(data)
            doc = ip.extract(f, d / name)
            return doc, ip.to_deck(doc, "chk-" + name, d / name, img_dir=d / "assets" / name)
        X = EXPECT
        da, ka = deck_of("a", build_a())
        sl = ka["slides"]
        els = lambda i: sl[i]["elements"]  # noqa: E731
        txt = lambda i, s: next((e for e in els(i) if s in (nz(e.get("text")) or "")), None)  # noqa: E731
        r = txt(0, "기울임")
        g = next((e for e in els(1) if e["type"] == "group"), {})
        chk = {
            "warnA": [da["warnings"], []] if da["warnings"] else {},
            "kinds": {} if [[e["type"] for e in s["elements"]] for s in sl] == X["kinds"] else {"got": [[e["type"] for e in s["elements"]] for s in sl]},
            "rich": _diff(r, X["rich"]), "richText": {} if r and nz(r["text"]) == X["richText"] else {"got": r and nz(r["text"])},
            "theme": _diff(txt(0, "Theme Georgia"), X["theme"]), "elink": _diff(txt(0, "누르면 이동"), X["elink"]),
            "rrect": _diff(txt(1, "둥근 글"), X["rrect"]),
            "crop": _diff(next((e for e in els(1) if e.get("crop")), None), X["crop"]),
            "rotpic": _diff(next((e for e in els(1) if e["type"] == "image" and e.get("rot")), None), X["rotpic"]),
            "group": _diff(g, X["group"]), "kids": [_diff(c, k) for c, k in zip(g.get("children") or [], X["kids"]) if _diff(c, k)],
            "master": [[i, _diff(s["elements"][0], X["band"]), _diff(s["elements"][1], X["logo"])] for i, s in enumerate(sl)
                       if _diff(s["elements"][0], X["band"]) or _diff(s["elements"][1], X["logo"]) or any(e.get("locked") for e in s["elements"][2:])],
            "bar100": _diff(next((e for e in els(2) if e.get("chart") == "stackedBar100"), None), X["bar100"]),
            "combo": _diff(next((e for e in els(2) if e.get("chart") == "combo"), None), X["combo"]),
            "bg": {} if [s.get("bg") for s in sl] == X["bg"] else {"got": [s.get("bg") for s in sl]},
            "section": {} if [s.get("section") for s in sl] == X["section"] else {"got": [s.get("section") for s in sl]},
        }
        db, _ = deck_of("b", build_b())
        chk["warnB"] = {} if db["warnings"] == X["warnB"] else {"got": db["warnings"]}
        dc, kc = deck_of("c", build_c())
        chk["warnC"] = {} if dc["warnings"] == [X["warnC"]] else {"got": dc["warnings"]}
        chk["c43"] = _diff(kc["slides"][0]["elements"][0], X["c43"])
        # ⑩ 왕복
        ep.export(json.loads(json.dumps(ka)), d / "rt.pptx")
        drt = ip.extract(d / "rt.pptx", d / "rt")
        krt = ip.to_deck(drt, "chk-rt", d / "rt", img_dir=d / "assets" / "rt")
        rtb = [["warn", drt["warnings"]]] if drt["warnings"] else []

        def val(o, k, i):  # 왕복 비교 값 - 글은 막음 글자를 빼고 {page} 를 장 번호로(RT_PAGE)
            v = o.get(k)
            return (None if v is None else nz(v).replace("{page}", str(i + 1))) if k == "text" else v
        if len(sl) != len(krt["slides"]):
            rtb.append(["slides", len(sl), len(krt["slides"])])
        for i, (sa, sb) in enumerate(zip(sl, krt["slides"])):
            rtb += [[i, k, sa.get(k), sb.get(k)] for k in X["rtSlide"] if sa.get(k) != sb.get(k)]
            ea, eb = sa["elements"], sb["elements"]
            if len(ea) != len(eb):
                rtb.append([i, "n", len(ea), len(eb)])
                continue
            for j, (a, b) in enumerate(zip(ea, eb)):
                rtb += [[i, j, k, a.get(k), b.get(k)] for k in X["rtEl"] if val(a, k, i) != val(b, k, i)]
                for m, (c, e2) in enumerate(zip(a.get("children") or [], b.get("children") or [])):
                    rtb += [[i, j, "kid", m, k] for k in X["rtKid"] if val(c, k, i) != val(e2, k, i)]
        chk["roundtrip"] = rtb
        chk["pageField"] = {} if any("{page}" in (e.get("text") or "") for e in sl[0]["elements"]) and not any("{page}" in (e.get("text") or "") for e in krt["slides"][0]["elements"]) else {"note": "RT_PAGE 다시 볼 것"}
        # 본보기 견본(importpptx_test) - 새 코드로도 요소 4개 · 경고 없음
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import mk_importpptx as mk1
        do, ko = deck_of("old", mk1.build_pptx())
        chk["importpptx_test"] = {} if len(ko["slides"][0]["elements"]) == 4 and do["warnings"] == [] else {"n": len(ko["slides"][0]["elements"]), "warnings": do["warnings"]}
    for k, v in chk.items():
        if v:
            bad.append(k)
            print("  ✗", k, json.dumps(v, ensure_ascii=False).replace(" ", "~").replace("​", "^")[:600])
    print("check: " + ("모두 같음 " + str(len(chk)) + "항목" if not bad else "다름 " + str(bad)))
    return 0 if not bad else 1


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    if "--check" in sys.argv:
        sys.exit(check())
    a, b, c = build_a(), build_b(), build_c()
    if "--pptx" in sys.argv:
        p = Path(sys.argv[sys.argv.index("--pptx") + 1])
        p.mkdir(parents=True, exist_ok=True)
        for nm, data in ((NAME_A, a), (NAME_B, b), (NAME_C, c)):
            (p / nm).write_bytes(data)
        print("pptx", p, len(a), len(b), len(c))
        return
    enc = lambda x: base64.b64encode(x).decode("ascii")  # noqa: E731
    doc = scenario(enc(a), enc(b), enc(c))
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", OUT, f"steps {len(doc['pages'][0]['steps'])} · pptx {len(a)} · {len(b)} · {len(c)} bytes")


if __name__ == "__main__":
    main()
