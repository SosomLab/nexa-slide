# PPTX 가져오기 4단계(18f585f - 문단 서식 · 글머리 5단계 · 배경 · 글자 단위 크기 · 표 칸 표기 막기) → studio/tests/scenarios/importpptx4_test.json
# 본보기 = mk_importpptx3.py(importpptx3_test) - 시험 PPTX 를 이 생성기에서 python-pptx + lxml 로 만들어 base64 로 시나리오에 넣고(저장소에 바이너리 없음)
# 슬라이드 편집기 ☰ › '새 덱…' › 'PowerPoint(.pptx)에서 가져오기'(POST /api/decks import → server._import_pptx → import_pptx --deck)로 연다.
#   견본 A importpptx4.pptx(16:9 · 4장 · 경고 없음)
#     1장(배경 단색 #112233 불투명도 50%) - 5단계 글머리(수준 0 번호 1. startAt 5 · 수준 1~4 기호 – ● – ») · '가.' 글머리(buChar 가. 나. 다.) + 하위 a) 번호
#     2장(배경 선형 그라데이션 45° #FF0000 → #0000FF 50%) - 양쪽 맞춤 · 앞 6pt · 뒤 12pt · 왼쪽 24px · 내어쓰기 -24px 글 · 한 문단 안 크기 섞임(18 · 24 · 12pt) · 표 칸 a*b · x == y · [[c]]
#     3장(배경 그림) - 글 상자 하나
#     4장(8763d1e) - PowerPoint 꼴 번호(상위 모두 arabicPeriod startAt=5 · 하위 alphaLcParenR startAt 없음) · romanUcPeriod 목록(0b8d7f7 부터 marker 'I.')
#     5장(c4f692d · 1415120) - 번호 1. ~ 10.(PowerPoint 꼴 · startAt 없음 - 글 시작 x 가 모두 같음) · 가운데 buNone 목록(앞 · 번호 없음 · 뒤 → 항목 {bullet: false})
#   견본 B importpara-warn.pptx(무늬 배경 + 문단마다 정렬이 다른 글) → 새 문서 창 경고 두 줄 + [열기]
#   ① A 가져오기(창이 바로 닫힘) + 글머리 덱 값 · 화면 기호 · 글 시작 ①-2 4장 PowerPoint 꼴 번호 → marker · start · subMarker / 로마 숫자 글 앞 ①-3 5장 1.~10. · buNone
#   ② 문단 서식 덱 값 · 화면(첫 문단 앞 간격 0 - d5c0fa3) ③ 크기 섞임 [[sz:…]] · 화면 run font-size
#   ④ 배경 셋 덱 값 · 캔버스 · 썸네일 ⑤ B 경고 창 ⑥ 내보내기 → 다시 가져오기 2회(2회째 = 1회째) ⑦ 표 칸 표기 막기 ⑧ 정리
# 기대값(EXPECT) = 이 파일의 PPTX 를 import_pptx.extract → to_deck 에 직접 넣고, export_pptx.export 로 두 번 왕복해(서버 없이) 실측한 값.
#   화면 값(기호 · 글 시작 px · 배경 CSS)은 render.js 를 node 로 직접 불러 실측(--measure 가 함께 찍는다). --check 로 다시 대조한다.
# 실행: clipx_run.py importpptx4_test (다른 full 검증이 5667 · testlock 을 쓰는 동안에는 돌리지 않는다)
# 정적 확인: python mk_importpptx4.py --check    (NEXA_SLIDE_WORKSPACE 없으면 <저장소>/example · 임시 폴더는 tmpfiles)
#           python mk_importpptx4.py --measure  (가져온 덱 · 왕복 1 · 2 를 JSON 으로 찍는다 - 기대값을 다시 맞출 때)
#           python mk_importpptx4.py --pptx <폴더>  (견본 PPTX 둘만 쓴다)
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
OUT = SC / "importpptx4_test.json"
NAME_A, NAME_B, NAME_RT1, NAME_RT2 = "importpptx4.pptx", "importpara-warn.pptx", "importpptx4-rt1.pptx", "importpptx4-rt2.pptx"
PX = 9525
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"


def _png(w=32, h=18):
    """위 반 초록 · 아래 반 노랑 PNG(배경 그림) - Pillow 없이"""
    raw = b"".join(b"\x00" + (b"\x00\xaa\x00" if y < h // 2 else b"\xff\xdd\x00") * w for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


PNG = _png()


def P(v):
    from pptx.util import Emu
    return Emu(int(round(v * PX)))


def _rezip(blob):
    """zip 을 날짜 고정으로 다시 쓴다 - 다시 만들어도 같은 바이트"""
    zin = zipfile.ZipFile(io.BytesIO(blob))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for info in zin.infolist():
            zi = zipfile.ZipInfo(info.filename, date_time=(2026, 12, 21, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, zin.read(info.filename))
    return out.getvalue()


def _save(prs):
    buf = io.BytesIO()
    prs.save(buf)
    return _rezip(buf.getvalue())


def _wide(prs):
    prs.slide_width, prs.slide_height = P(1280), P(720)


def _E(tag, parent=None, **attr):
    from lxml import etree
    e = etree.SubElement(parent, f"{_A}{tag}") if parent is not None else etree.Element(f"{_A}{tag}")
    for k, v in attr.items():
        e.set(k, str(v))
    return e


def _clr(parent, rgb, alpha=None):
    c = _E("srgbClr", parent, val=rgb)
    if alpha is not None:
        _E("alpha", c, val=alpha)
    return c


def _para(txb, text, pt=18, lvl=None, marL=None, indent=None, algn=None, bef=None, aft=None, bu=None, runs=None, end_pt=None):
    """a:p 하나 - pPr(lvl · marL · indent(px) · algn · spcBef/spcAft(pt) · 글머리 bu = ("auto", type, startAt|None) | ("char", 글자) | ("none",) = buNone) + run(글 · pt) · endParaRPr.
    runs = [(글, pt)] 를 주면 run 여럿(한 문단 안 크기 섞임)"""
    p = _E("p", txb)
    attr = {k: v for k, v in (("lvl", lvl), ("marL", None if marL is None else marL * PX), ("indent", None if indent is None else indent * PX), ("algn", algn)) if v is not None}
    if attr or bef or aft or bu:
        ppr = _E("pPr", p, **attr)
        if bef:
            _E("spcPts", _E("spcBef", ppr), val=int(bef * 100))
        if aft:
            _E("spcPts", _E("spcAft", ppr), val=int(aft * 100))
        if bu and bu[0] == "auto":
            _E("buFont", ppr, typeface="+mj-lt")
            a = _E("buAutoNum", ppr, type=bu[1])
            if bu[2]:
                a.set("startAt", str(bu[2]))
        elif bu and bu[0] == "char":
            _E("buFont", ppr, typeface="Arial")
            _E("buChar", ppr, char=bu[1])
        elif bu and bu[0] == "none":
            _E("buNone", ppr)
    for t, z in (runs or [(text, pt)]):
        r = _E("r", p)
        rpr = _E("rPr", r, lang="ko-KR", sz=int(z * 100), dirty="0")
        _clr(_E("solidFill", rpr), "222222")
        _E("t", r).text = t
    end = _E("endParaRPr", p, lang="ko-KR", sz=int((end_pt or pt) * 100), dirty="0")
    _clr(_E("solidFill", end), "222222")
    return p


def _box(slide, name, x, y, w, h):
    """빈 글 상자(문단 없음) → txBody(문단은 _para 로 붙인다)"""
    tb = slide.shapes.add_textbox(P(x), P(y), P(w), P(h))
    tb.name = name
    tb.text_frame.word_wrap = True
    txb = tb.text_frame._txBody
    for p in txb.findall(f"{_A}p"):
        txb.remove(p)
    return txb


def _bg(slide, fill):
    """슬라이드 p:bg/p:bgPr 에 채움 요소 하나(fill = lxml a:* 요소) - p:cSld 맨 앞"""
    from lxml import etree
    csld = slide._element.find(f"{_P}cSld")
    old = csld.find(f"{_P}bg")
    if old is not None:
        csld.remove(old)
    bg = etree.Element(f"{_P}bg")
    pr = etree.SubElement(bg, f"{_P}bgPr")
    pr.append(fill)
    _E("effectLst", pr)
    csld.insert(0, bg)


# 견본 값(px · pt)
BUL = dict(x=60, y=60, w=560, h=420)
# 번호 문단은 문단마다 startAt 을 순번대로 적는다(5 · 6 / 1 · 2 - export_pptx 가 쓰는 꼴). PowerPoint 꼴(문단마다 같은 startAt · startAt 없음)은
# 18f585f 가 marker 로 읽지 못하고 글 앞에 '5. ' '5. ' / 'a) ' 'a) ' 를 붙인다(실측 - 회신에 제품 이상으로 적음) - 이 시나리오는 그 경로를 단언하지 않는다
BUL5 = [("첫째", 0, ("auto", "arabicPeriod", 5)), ("둘째", 1, ("char", "–")), ("셋째", 2, ("char", "●")), ("넷째", 3, ("char", "–")),
        ("다섯째", 4, ("char", "»")), ("여섯째", 0, ("auto", "arabicPeriod", 6))]
BUL_MARL = [30, 54, 78, 102, 126]  # 수준별 marL px(내어쓰기 = 각 수준 글머리 폭)
BUL_HANG = [30, 22, 22, 22, 22]
KOR = dict(x=660, y=60, w=560, h=260)
KOR_P = [("사과", 0, ("char", "가.")), ("배", 0, ("char", "나.")), ("빨강", 1, ("auto", "alphaLcParenR", 1)), ("초록", 1, ("auto", "alphaLcParenR", 2)),
         ("감", 0, ("char", "다."))]
PARA = dict(x=60, y=60, w=560, h=220)
PARA_T = ["양쪽 맞춤 첫 문단 - 길게 써서 두 줄로 넘어가는 글입니다. 내어쓰기라 둘째 줄이 더 안쪽에서 시작합니다.", "둘째 문단도 같은 서식입니다."]
SIZES = dict(x=60, y=320, w=900, h=80)
SIZE_RUNS = [("보통 ", 18), ("큰", 24), (" 중간 ", 18), ("작은", 12)]
TBL = dict(x=660, y=60, w=480, h=120)
TBL_ROWS = [["a*b", "x == y"], ["[[c]]", "**d**"]]
PIC_T = dict(x=60, y=60, w=600, h=80)
# 4장 - PowerPoint 꼴 번호 목록(8763d1e): 상위 문단마다 같은 arabicPeriod startAt=5 · 하위(lvl 1) alphaLcParenR startAt 없음(상위가 바뀌면 다시 a) 부터) /
# romanUcPeriod(startAt 없음) - 0b8d7f7 부터 덱 marker 'I.'(전에는 덱에 없는 형식이라 글 앞에 'I. ' 'II. ' 'III. ')
PPN = dict(x=60, y=60, w=560, h=420)
PPN_P = [("하나", 0, ("auto", "arabicPeriod", 5)), ("빨강", 1, ("auto", "alphaLcParenR", None)), ("초록", 1, ("auto", "alphaLcParenR", None)),
         ("둘", 0, ("auto", "arabicPeriod", 5)), ("파랑", 1, ("auto", "alphaLcParenR", None)), ("노랑", 1, ("auto", "alphaLcParenR", None)),
         ("셋", 0, ("auto", "arabicPeriod", 5))]
ROM = dict(x=660, y=60, w=560, h=260)
ROM_P = [("로마 하나", 0, ("auto", "romanUcPeriod", None)), ("로마 둘", 0, ("auto", "romanUcPeriod", None)), ("로마 셋", 0, ("auto", "romanUcPeriod", None))]
# 5장(c4f692d · 1415120) - PowerPoint 꼴 번호 1. ~ 10.(startAt 없음) / 가운데 buNone(앞 · 번호 없음 · 뒤 - 뒤는 다시 1.)
NUM = dict(x=60, y=40, w=560, h=640)
NUM_P = [(f"항목 {k}", 0, ("auto", "arabicPeriod", None)) for k in range(1, 11)]
NBN = dict(x=660, y=60, w=560, h=260)
NBN_P = [("앞", 0, ("auto", "arabicPeriod", None)), ("번호 없음", 0, ("none",)), ("뒤", 0, ("auto", "arabicPeriod", None))]
BG1 = ("112233", 50000)  # 단색 + 불투명도 50%
BG2 = (2700000, [(0, "FF0000", None), (100000, "0000FF", 50000)])  # 선형 45° · 끝 색 50%


def build_a():
    """견본 A - 16:9 · 5장(글머리 · 문단 서식/크기 섞임/표 · 그림 배경 · PowerPoint 꼴 번호 · 1.~10. 와 buNone) · 경고 없음"""
    from pptx import Presentation
    prs = Presentation()
    _wide(prs)
    lay = prs.slide_layouts[6]
    s1, s2, s3, s4, s5 = (prs.slides.add_slide(lay) for _ in range(5))
    # 1장 - 5단계 글머리 · 가. 글머리
    txb = _box(s1, "글머리 5단계", **BUL)
    for t, lvl, bu in BUL5:
        _para(txb, t, 18, lvl=lvl or None, marL=BUL_MARL[lvl], indent=-BUL_HANG[lvl], bu=bu)
    txb = _box(s1, "가 글머리", **KOR)
    for t, lvl, bu in KOR_P:
        _para(txb, t, 18, lvl=lvl or None, marL=BUL_MARL[lvl], indent=-BUL_HANG[lvl], bu=bu)
    f = _E("solidFill")
    _clr(f, BG1[0], BG1[1])
    _bg(s1, f)
    # 2장 - 문단 서식 · 크기 섞임 · 표
    txb = _box(s2, "문단 서식", **PARA)
    for t in PARA_T:
        _para(txb, t, 18, marL=24, indent=-24, algn="just", bef=6, aft=12)
    txb = _box(s2, "크기 섞임", **SIZES)
    _para(txb, None, runs=SIZE_RUNS, end_pt=18)
    gf = s2.shapes.add_table(2, 2, P(TBL["x"]), P(TBL["y"]), P(TBL["w"]), P(TBL["h"]))
    gf.name = "표기 칸"
    for i, row in enumerate(TBL_ROWS):
        for j, v in enumerate(row):
            gf.table.cell(i, j).text = v
    g = _E("gradFill", rotWithShape="1")
    gl = _E("gsLst", g)
    for pos, rgb, al in BG2[1]:
        _clr(_E("gs", gl, pos=pos), rgb, al)
    _E("lin", g, ang=BG2[0], scaled="0")
    _bg(s2, g)
    # 3장 - 그림 배경
    txb = _box(s3, "그림 배경 글", **PIC_T)
    _para(txb, "그림 배경", 24)
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.parts.image import ImagePart
    img = ImagePart.new(prs.part.package, __import__("pptx.parts.image", fromlist=["Image"]).Image.from_blob(PNG))
    rid = s3.part.relate_to(img, RT.IMAGE)
    bf = _E("blipFill", dpi="0", rotWithShape="1")
    _E("blip", bf).set(f"{_R}embed", rid)
    _E("fillRect", _E("stretch", bf))
    _bg(s3, bf)
    # 4장 - PowerPoint 꼴 번호 목록(문단마다 같은 startAt · startAt 없음) · 덱에 없는 로마 숫자
    for nm, box, paras in (("PowerPoint 번호", PPN, PPN_P), ("로마 번호", ROM, ROM_P)):
        txb = _box(s4, nm, **box)
        for t, lvl, bu in paras:
            _para(txb, t, 18, lvl=lvl or None, marL=BUL_MARL[lvl], indent=-BUL_HANG[lvl], bu=bu)
    # 5장 - 번호 1. ~ 10. · 가운데 buNone(그 문단은 marL 0 · indent 0 - PowerPoint 의 글머리 없음 문단)
    for nm, box, paras in (("번호 열", NUM, NUM_P), ("글머리 없음 가운데", NBN, NBN_P)):
        txb = _box(s5, nm, **box)
        for t, lvl, bu in paras:
            nb = bu[0] == "none"
            _para(txb, t, 18, marL=0 if nb else BUL_MARL[lvl], indent=0 if nb else -BUL_HANG[lvl], bu=bu)
    return _save(prs)


WARN_T = ["왼쪽 문단", "가운데 문단", "가운데 문단 둘"]


def build_b():
    """견본 B - 16:9 · 1장 · 무늬 배경(pattFill) + 문단마다 정렬이 다른 글(왼쪽 · 가운데 · 가운데) → 경고 두 줄"""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    prs = Presentation()
    _wide(prs)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    txb = _box(s, "섞인 문단", 60, 60, 600, 200)
    for t, al in zip(WARN_T, (None, "ctr", "ctr")):
        _para(txb, t, 18, algn=al)
    s.background.fill.patterned()
    s.background.fill.fore_color.rgb = RGBColor(0x33, 0x66, 0x99)
    s.background.fill.back_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    return _save(prs)


def _ctx():
    os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(ROOT / "example"))
    sys.path.insert(0, str(ROOT / "studio"))
    import tmpfiles
    import import_pptx as ip
    import export_pptx as ep
    return tmpfiles, ip, ep


def decks(d, ip, ep):
    """견본 A · B 를 가져온 덱 + A 를 두 번 왕복(export → import)한 덱 - (docA, deckA, docB, deckB, [(doc, deck) rt1, rt2])"""
    ip.REPO = ep.REPO = d  # 그림 src(작업 공간 기준)를 임시 폴더 기준으로 - 작업 공간 assets 를 어지르지 않게

    def deck_of(name, data):
        f = d / f"{name}.pptx"
        f.write_bytes(data)
        doc = ip.extract(f, d / name)
        return doc, ip.to_deck(doc, "chk-" + name, d / name, img_dir=d / "assets" / name)
    da, ka = deck_of("a", build_a())
    db, kb = deck_of("b", build_b())
    rts, cur = [], ka
    for k in (1, 2):
        ep.export(json.loads(json.dumps(cur)), d / f"rt{k}.pptx")
        doc, cur = deck_of(f"rt{k}", (d / f"rt{k}.pptx").read_bytes())
        rts.append((doc, cur))
    return da, ka, db, kb, rts




# 기대값 - build_a · b 를 import_pptx.extract → to_deck 에 직접 넣고(서버 없이 · NEXA_SLIDE_WORKSPACE=example) export_pptx.export 로 두 번 왕복해 실측한 값.
# 화면 값(*Scr · bgCss)은 render.js 를 node 로 불러 실측(--check 가 node 가 있으면 다시 대조). face · role · lineHeight · pad 는 작업 공간 글꼴 · 제목 추정에 따라 달라질 수 있어 단언하지 않는다.
ESC_ROWS = [["a* b", "x =​= y"], ["[​[c]​]", "* * d* *"]]  # mark_esc 막음 글자(U+200A · U+200B)가 든 칸 값 - 빼면 TBL_ROWS
EXPECT = {
    "kinds": [["bullets", "bullets"], ["text", "text", "table"], ["text"], ["bullets", "bullets"], ["bullets", "bullets"]],
    "bul5": {"type": "bullets", "x": BUL["x"], "y": BUL["y"], "w": BUL["w"], "h": BUL["h"], "size": 24, "subSize": 24, "marker": "1.", "start": 5,
             "items": [{"text": "첫째", "sub": [{"text": "둘째", "sub": [{"text": "셋째", "sub": [{"text": "넷째", "sub": ["다섯째"]}]}]}]}, "여섯째"]},
    "bul5Scr": {"glyphs": ["5.", "–", "●", "–", "»", "6."], "pads": [33, 48, 72, 96, 120, 33]},  # 번호 '5.' 은 글머리 폭이 넓어져 글 시작 33(numHang)
    "kor": {"type": "bullets", "x": KOR["x"], "y": KOR["y"], "w": KOR["w"], "h": KOR["h"], "size": 24, "subSize": 24, "marker": "가.", "subMarker": "a)",
            "items": ["사과", {"text": "배", "sub": ["빨강", "초록"]}, "감"]},
    "korScr": {"glyphs": ["가.", "나.", "a)", "b)", "다."], "pads": [44, 44, 61, 61, 44]},
    "ppn": {"type": "bullets", "x": PPN["x"], "y": PPN["y"], "w": PPN["w"], "h": PPN["h"], "size": 24, "subSize": 24, "marker": "1.", "start": 5, "subMarker": "a)",
            "items": [{"text": "하나", "sub": ["빨강", "초록"]}, {"text": "둘", "sub": ["파랑", "노랑"]}, "셋"]},
    "ppnScr": {"glyphs": ["5.", "a)", "b)", "6.", "a)", "b)", "7."], "pads": [33, 61, 61, 33, 61, 61, 33]},  # 하위 a) 는 상위마다 다시
    # 0b8d7f7 - romanUcPeriod → marker 'I.'(AUTONUM_TO_MARKER 로마 네 꼴) · 글 앞 번호 없음 · start · subMarker 없음
    "rom": {"type": "bullets", "x": ROM["x"], "y": ROM["y"], "w": ROM["w"], "h": ROM["h"], "marker": "I.", "items": ["로마 하나", "로마 둘", "로마 셋"]},
    "romNo": ["start", "subMarker"],
    # 화면(render.js 실측): 기호 칸 I. II. III. 모두(numLabel romanOf) · 글 시작은 수준마다 가장 넓은 번호(III.) 폭 하나(1415120 levelHangs) 59px 셋 - 전에는 번호마다 33 · 46 · 59
    "romScr": {"glyphs": ["I.", "II.", "III."], "pads": [59, 59, 59]},
    # 5장(c4f692d · 1415120) - 1. ~ 10. = marker '1.'(start 없음) · 글 시작 46px 열 개(levelHangs = '10.' 폭) / 가운데 buNone = 항목 {text, bullet: false} · 뒤는 다시 1.
    "num10": {"type": "bullets", "x": NUM["x"], "y": NUM["y"], "w": NUM["w"], "h": NUM["h"], "size": 24, "marker": "1.", "items": [t for t, _l, _b in NUM_P]},
    "num10Scr": {"glyphs": [f"{k}." for k in range(1, 11)], "pads": [46] * 10},
    "nbn": {"type": "bullets", "x": NBN["x"], "y": NBN["y"], "w": NBN["w"], "h": NBN["h"], "size": 24, "marker": "1.", "items": ["앞", {"text": "번호 없음", "bullet": False}, "뒤"]},
    "nbnScr": {"glyphs": ["1.", "1."], "pads": [33, 0, 33]},  # 글머리 없음 문단(kind off)은 목록 왼쪽 끝(요소 indentLeft · 없으면 0) - PowerPoint 실측(4340e8c)
    "num10No": ["start", "subMarker"],
    "para": {"type": "text", "x": PARA["x"], "y": PARA["y"], "w": PARA["w"], "h": PARA["h"], "size": 24, "text": "\n".join(PARA_T),
             "align": "justify", "spaceBefore": 8, "spaceAfter": 16, "indentLeft": 24, "indentFirst": -24},  # 6pt = 600/75 = 8px · 12pt = 16px · marL 24 · indent -24
    "paraScr": {"n": 2, "ta": "justify", "mt": ["0px", "8px"], "mb": "16px", "pl": "24px", "ti": "-24px"},  # d5c0fa3 - 첫 문단은 앞 간격 0(PowerPoint 와 같다)
    "sizes": {"type": "text", "x": SIZES["x"], "y": SIZES["y"], "w": SIZES["w"], "h": SIZES["h"], "size": 24, "text": "보통 [[sz:32|큰]] 중간 [[sz:16|작은]]"},
    "sizesScr": [["보통", "24px"], ["큰", "32px"], ["중간", "24px"], ["작은", "16px"]],  # 요소 크기 = 문단 끝 크기 18pt(24px) · 24pt → 32px · 12pt → 16px
    "bg": [{"color": "#" + BG1[0], "alpha": 0.5}, {"gradient": {"angle": 45, "stops": [[0, "#FF0000"], [1, "#0000FF", 0.5]]}}, "image"],
    "bgCss": ["background:rgba(17,34,51,0.5)", "background:linear-gradient(135deg, #FF0000 0%, rgba(0,0,255,0.5) 100%)", "') center / cover no-repeat"],
    "bgImgW": 32,
    "table": {"type": "table", "x": TBL["x"], "y": TBL["y"], "w": TBL["w"], "h": TBL["h"], "rows": ESC_ROWS},
    "tablePlain": TBL_ROWS,
    "warnB": ["무늬 · 방사형(경로) 그라데이션 배경 1장은 버렸습니다(배경은 단색 · 선형 그라데이션 · 그림)",
              "문단마다 서식(정렬 · 앞뒤 간격 · 들여쓰기)이 다른 글 1개는 가장 많이 쓴 값 하나로 맞췄습니다"],
    "b": {"type": "text", "text": "\n".join(WARN_T), "align": "center"},  # 왼쪽 1 · 가운데 2 → 가장 많이 쓴 값
    # ⑥ 왕복 - 첫 왕복(A → rt1)에서 달라지는 키(실측: 0b8d7f7 뒤 로마 목록은 marker 로 받아 dot 차이 없음 · '가.' 목록 dot #222222 · 표 header true · rule · color · headColor · headFill = export 가 쓴 덱 기본 표 꼴을 되읽음).
    #   개발 쪽 예상(글 앞 번호 → marker · 색 토큰 → hex · gap/subGap · 소수 간격 반올림)은 이 견본에선 생기지 않음(글 앞 번호 없음 · 색은 처음부터 hex · 간격 정수).
    #   2회째(rt1 → rt2)는 id · src · 그림 경로(덱 id 폴더)만 빼고 모두 같아야 한다.
    "rt1Skip": ["id", "src", "dot", "header", "rule", "color", "headColor", "headFill"],
    "rt2Skip": ["id", "src"],
}


def scenario(b64a, b64b):
    X = json.dumps(EXPECT, ensure_ascii=False)
    PRE = (r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o,f)=>JSON.stringify(o,f);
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
const ld=(k)=>sessionStorage.getItem(k);
const KD=(key,o)=>document.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})}));
const esc=async()=>{if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); KD('Escape'); await w(150); KD('Escape'); await w(150);};
const openImport=async(file)=>{const lb=q('[data-dk="list"]'); if(!lb) return 'no deck list button';
 lb.click(); await w(400); const nb=qa('.menu button').find(b=>/새 덱/.test(b.textContent)); if(!nb) return J({menu:qa('.menu button').map(b=>b.textContent.trim())});
 nb.click(); if(!await until(()=>q('.nd-back .nd-kinds button'),8000)) return 'no new-doc dialog';
 const kb=q('.nd-back .nd-kinds button.on'); if(!kb||kb.dataset.kind!=='deck'){ const d=q('.nd-back .nd-kinds [data-kind="deck"]'); if(!d) return 'no deck kind'; d.click(); }
 if(!await until(()=>q('.nd-back #ndFile')&&q('.nd-back #ndImport'),8000)) return 'no import button';
 setFileOf(q('.nd-back #ndFile'),file); return '';};
const goDeck=async(id,n)=>{if(!id) return false; if(!(S.id===id&&S.cur===n-1)) location.hash=id+'/'+n; return await until(()=>S.id===id&&S.cur===n-1&&els().length&&E(els()[els().length-1].id),15000);};
const watchDlg=()=>{const st={open:false,warn:''}; let on=true; const tick=()=>{if(!on) return; const ok=q('.nd-back #ndOk'); if(ok&&ok.textContent.trim()==='열기'){st.open=true; st.warn=(q('#ndErr')||{}).textContent||'';} requestAnimationFrame(tick);}; requestAnimationFrame(tick); return [st,()=>{on=false;}];};
const importNoWarn=async(file,title)=>{const id0=S.id; const [dl,stopD]=watchDlg(); const e=await openImport(file); if(e){ stopD(); return {e}; }
 const opened=await until(()=>!q('.nd-back')&&S.id&&S.id!==id0&&S.deck&&S.deck.title===title&&S.cur===0&&els().length&&E(els()[els().length-1].id),40000);
 await w(200); stopD(); return {opened:!!opened,id:S.id,dl,err:(q('#ndErr')||{}).textContent||''};};
const glyphs=(id)=>{const h=E(id).innerHTML; return [...h.matchAll(/class="rs-bu"[^>]*>([^<]*)</g)].map(m=>m[1]);};
const pads=(id)=>{const h=E(id).innerHTML; return [...h.matchAll(/class="rs-p" style="[^"]*padding-left:([\d.]+)px/g)].map(m=>+m[1]);};
const hostBg=()=>{const s=q('#host .rs-slide'); return s?s.getAttribute('style')||'':'';};
const thumbBg=(i)=>{const s=q('#left .thumb[data-i="'+i+'"] .rs-slide'); const h2=(n)=>(+n).toString(16).padStart(2,'0').toUpperCase(); return s?(s.getAttribute('style')||'').replace(/rgb\((\d+), (\d+), (\d+)\)/g,(m,r,g,b)=>'#'+h2(r)+h2(g)+h2(b)).replace(/rgba\([^)]*\)/g,m=>m.replace(/ /g,'')).replace(/background: /g,'background:'):'';};
const getDeck=async(id)=>await (await fetch('/api/deck/'+encodeURIComponent(id),{cache:'no-store'})).json();
const exportOf=async(id)=>{const ex=await (await fetch('/api/export/'+encodeURIComponent(id),{method:'POST'})).json(); if(!ex.url) return null; const buf=new Uint8Array(await (await fetch(ex.url)).arrayBuffer()); return buf[0]===0x50&&buf[1]===0x4b?buf:null;};
const canon=(d,skip)=>JSON.parse(J((d.slides||[]).map(s=>({bg:s.bg??null,section:s.section??null,elements:s.elements||[]})),(k,v)=>skip.includes(k)?undefined:(k==='image'&&typeof v==='string'?v.split('/').pop():v)));
const deepDiff=(a,b,p,out)=>{if(out.length>=12) return out; if(same(a,b)) return out; if(a&&b&&typeof a==='object'&&typeof b==='object'){ for(const k of new Set([...Object.keys(a),...Object.keys(b)])) deepDiff(a[k],b[k],p+'.'+k,out); return out; } out.push([p,a,b]); return out;};
""")
    A = "window.__A='" + b64a + "';\n"
    B = "window.__B='" + b64b + "';\n"
    deck_a = r"""const ida=ld('i4_a'); if(!ida) return 'no deck A id';
"""
    steps = [
        {"name": f"① 견본 A({NAME_A} · 4장) ☰ › '새 덱…' › 'PowerPoint(.pptx)에서 가져오기' → 경고 없음 = 창이 [열기] 없이 바로 닫히고 새 덱이 열림 · 장별 요소 종류 · "
                 "1장 5단계 글머리 = bullets(items sub 4번 중첩 · marker '1.' · start 5 · subMarker 없음 · 크기 24/24) + 화면 기호 5. – ● – » 6. · 글 시작 33 · 48 · 72 · 96 · 120 · 33px / "
                 "'가.' 글머리 = bullets(marker '가.' · subMarker 'a)' · 배 아래 빨강 · 초록) + 화면 기호 가. 나. a) b) 다. · 글 시작 44 · 44 · 61 · 61 · 44px",
         "js": A + PRE + r"""
['i4_a','i4_b','i4_rt1','i4_rt2'].forEach(k=>sessionStorage.removeItem(k));
const r=await importNoWarn(mkFileOf(window.__A,'""" + NAME_A + r"""'),'""" + NAME_A[:-5] + r"""'); if(r.e) return r.e;
if(!r.opened) return J({r,title:S.deck&&S.deck.title});
sessionStorage.setItem('i4_a',S.id);
const kinds=S.deck.slides.map(s=>(s.elements||[]).map(x=>x.type)); const bad={};
if(!same(kinds,X.kinds)) bad.kinds=kinds;
if(r.dl.open) bad.dlg=r.dl;
const bl=els().filter(e=>e.type==='bullets'); const b5=bl.find(e=>e.x===X.bul5.x), bk=bl.find(e=>e.x===X.kor.x);
const d1=diff(b5,X.bul5), d2=diff(bk,X.kor); if(d1) bad.bul5=d1; if(d2) bad.kor=d2; if(b5&&'subMarker' in b5) bad.sub=b5.subMarker;
if(Object.keys(bad).length) return J(bad);
await until(()=>E(b5.id)&&E(bk.id)&&glyphs(b5.id).length===6&&glyphs(bk.id).length===5,8000);
const m={g5:glyphs(b5.id),p5:pads(b5.id),gk:glyphs(bk.id),pk:pads(bk.id)};
return (same(m.g5,X.bul5Scr.glyphs)&&same(m.p5,X.bul5Scr.pads)&&same(m.gk,X.korScr.glyphs)&&same(m.pk,X.korScr.pads))||J(m);"""},
        {"name": "①-2 덱 A 4장 PowerPoint 꼴 번호(8763d1e) - 상위 세 문단 모두 buAutoNum arabicPeriod startAt=5 · 그 사이 하위(lvl 1) alphaLcParenR startAt 없음 두 문단씩 → "
                 "덱 bullets marker '1.' · start 5 · subMarker 'a)' · items 에 번호 글 없음(하나{빨강 · 초록} · 둘{파랑 · 노랑} · 셋) + 화면 기호 5. a) b) 6. a) b) 7.(하위는 상위마다 다시 a) · 글 시작 33 · 61 · 61 · 33 · 61 · 61 · 33px / "
                 "romanUcPeriod 목록(0b8d7f7) → marker 'I.' · items 글 앞 번호 없음(로마 하나 · 로마 둘 · 로마 셋) · start/subMarker 없음 + 화면 기호 칸 I. II. III. 모두 · 글 시작 59 · 59 · 59px(1415120 - 가장 넓은 III. 폭 하나)",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,4)) return 'cannot open A/4 '+J({id:S.id,cur:S.cur});
await esc();
const bl=els().filter(e=>e.type==='bullets'); const bn=bl.find(e=>e.x===X.ppn.x), br=bl.find(e=>e.x===X.rom.x); const bad={};
const d1=diff(bn,X.ppn), d2=diff(br,X.rom); if(d1) bad.ppn=d1; if(d2) bad.rom=d2; if(br){ const ex=X.romNo.filter(k=>k in br); if(ex.length) bad.romKeys=pick(br,ex); }
if(Object.keys(bad).length) return J(bad);
await until(()=>E(bn.id)&&E(br.id)&&glyphs(bn.id).length===7&&glyphs(br.id).length===3,8000);
const m={gn:glyphs(bn.id),pn:pads(bn.id),gr:glyphs(br.id),pr:pads(br.id)};
return (same(m.gn,X.ppnScr.glyphs)&&same(m.pn,X.ppnScr.pads)&&same(m.gr,X.romScr.glyphs)&&same(m.pr,X.romScr.pads))||J(m);"""},
        {"name": "①-3 덱 A 5장(c4f692d · 1415120) - PowerPoint 꼴 번호 열 문단(arabicPeriod · startAt 없음) → 덱 bullets marker '1.' · items 항목 1 ~ 항목 10(글 앞 번호 없음) · start/subMarker 없음 + "
                 "화면 기호 1. ~ 10. · 글 시작 46px 열 개(levelHangs = '10.' 폭) · 화면에서 잰 글 x 열 개가 모두 같음 / "
                 "가운데 buNone(앞 · 번호 없음 · 뒤) → marker '1.' · items ['앞', {text:'번호 없음', bullet:false}, '뒤'] + 화면 기호 1. · 1.(뒤는 다시 1부터 · 가운데 기호 없음) · 글 시작 33 · 0 · 33px(4340e8c - PowerPoint 실측: 글머리 끈 문단은 목록 왼쪽 끝)",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,5)) return 'cannot open A/5 '+J({id:S.id,cur:S.cur});
await esc();
const bl=els().filter(e=>e.type==='bullets'); const bt=bl.find(e=>e.x===X.num10.x), bz=bl.find(e=>e.x===X.nbn.x); const bad={};
const d1=diff(bt,X.num10), d2=diff(bz,X.nbn); if(d1) bad.num10=d1; if(d2) bad.nbn=d2; if(bt){ const ex=X.num10No.filter(k=>k in bt); if(ex.length) bad.numKeys=pick(bt,ex); }
if(Object.keys(bad).length) return J(bad);
await until(()=>E(bt.id)&&E(bz.id)&&glyphs(bt.id).length===10&&glyphs(bz.id).length===2,8000);
const tx=(id)=>{const el=E(id), r0=el.getBoundingClientRect(), sc=r0.width/els().find(e=>e.id===id).w; return [...el.querySelectorAll('.rs-p')].map(p=>{const bu=p.querySelector('.rs-bu'), g=document.createRange(); g.selectNodeContents(p); if(bu) g.setStartAfter(bu); const rc=g.getClientRects()[0]; return rc?Math.round((rc.left-r0.left)/sc*100)/100:null;});};
const m={gt:glyphs(bt.id),pt:pads(bt.id),gz:glyphs(bz.id),pz:pads(bz.id),xt:tx(bt.id)};
const sameX=m.xt.length===10&&m.xt.every(v=>v!=null&&Math.abs(v-m.xt[0])<0.6);
return (same(m.gt,X.num10Scr.glyphs)&&same(m.pt,X.num10Scr.pads)&&sameX&&same(m.gz,X.nbnScr.glyphs)&&same(m.pz,X.nbnScr.pads))||J(m);"""},
        {"name": "② 덱 A 2장 문단 서식 글 - 덱 align 'justify' · spaceBefore 8(6pt) · spaceAfter 16(12pt) · indentLeft 24 · indentFirst -24(내어쓰기) · 두 문단 글 그대로 + "
                 "화면 .rs-p 둘 모두 text-align justify · margin-bottom 16px · padding-left 24px · text-indent -24px · margin-top 은 둘째만 8px(첫 문단 0 - d5c0fa3 PowerPoint 는 첫 문단 spcBef 를 그리지 않는다)",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,2)) return 'cannot open A/2 '+J({id:S.id,cur:S.cur});
await esc();
const t=els().find(e=>e.type==='text'&&e.x===X.para.x&&e.y===X.para.y); const d=diff(t,X.para); if(d) return J(d);
const ps=[...E(t.id).querySelectorAll('.rs-p')], cs=ps.map(p=>getComputedStyle(p));
const m={n:ps.length,v:cs.map(c=>[c.textAlign,c.marginTop,c.marginBottom,c.paddingLeft,c.textIndent])}; const P=X.paraScr;
return (m.n===P.n&&m.v.every((v,i)=>same(v,[P.ta,P.mt[i],P.mb,P.pl,P.ti])))||J(m);"""},
        {"name": "③ 덱 A 2장 크기 섞인 글(한 문단 18 · 24 · 18 · 12pt) - 덱 size 24(문단 끝 크기) · 글 '보통 [[sz:32|큰]] 중간 [[sz:16|작은]]' + 화면 run 글자 크기 보통 24px · 큰 32px · 중간 24px · 작은 16px",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,2)) return 'cannot open A/2 '+J({id:S.id,cur:S.cur});
const t=els().find(e=>e.type==='text'&&e.y===X.sizes.y); const d=diff(t,X.sizes); if(d) return J(d);
const sp=[...E(t.id).querySelectorAll('.rs-p span')].filter(s=>!s.querySelector('span'));
const got=X.sizesScr.map(([s])=>{const x=sp.find(n=>n.textContent.trim()===s); return [s,x?getComputedStyle(x).fontSize:null];});
return same(got,X.sizesScr)||J({got,sp:sp.map(s=>[s.textContent,s.getAttribute('style')])});"""},
        {"name": "④ 덱 A 배경 - 덱 bg 1장 {color #112233, alpha 0.5} · 2장 {gradient angle 45 · #FF0000 → #0000FF 50%} · 3장 {image: assets/…png} + "
                 "캔버스(#host .rs-slide) · 썸네일 background rgba(17,34,51,0.5) / linear-gradient(135deg, #FF0000 0%, rgba(0,0,255,0.5) 100%) / url('…그 경로') center / cover · 배경 그림이 실제로 읽힘(폭 32)",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,1)) return 'cannot open A/1 '+J({id:S.id,cur:S.cur});
const bgs=S.deck.slides.map(s=>s.bg??null); const img=(bgs[2]||{}).image;
if(!same(bgs.slice(0,2),X.bg.slice(0,2))||!/^assets\/.+\.png$/.test(img||'')) return J({bgs});
const want=[X.bgCss[0],X.bgCss[1],img+X.bgCss[2]]; const got=[];
for(let i=0;i<3;i++){ if(!await goDeck(ida,i+1)) return 'cannot open A/'+(i+1); await until(()=>hostBg().includes(want[i])&&thumbBg(i).includes(i===2?img:want[i]),8000); got.push([hostBg().includes(want[i]),thumbBg(i).includes(i===2?img:want[i])]); }
const u=(hostBg().match(/url\('([^']+)'\)/)||[])[1]; let nw=0;
if(u){ const im=new Image(); im.src=u; await until(()=>im.complete,8000); nw=im.naturalWidth; }
return (got.every(g=>g[0]&&g[1])&&nw===X.bgImgW)||J({got,want,u,nw,host:hostBg().slice(0,300),thumbs:[0,1,2].map(i=>thumbBg(i).slice(0,200))});"""},
        {"name": f"⑤ 견본 B({NAME_B} - 무늬 배경 + 문단마다 정렬이 다른 글) 가져오기 → 새 문서 창이 닫히지 않고 '가져왔습니다. 그대로 옮기지 못한 것:' + "
                 "'· 무늬 · 방사형(경로) 그라데이션 배경 1장은 버렸습니다(배경은 단색 · 선형 그라데이션 · 그림)' · '· 문단마다 서식(정렬 · 앞뒤 간격 · 들여쓰기)이 다른 글 1개는 가장 많이 쓴 값 하나로 맞췄습니다' · [열기] → "
                 "importpara-warn 덱(글 align center = 가장 많이 쓴 값 · 배경 없음)",
         "js": B + PRE + deck_a + r"""
if(!await goDeck(ida,1)) return 'cannot open A/1 '+J({id:S.id,cur:S.cur});
await esc(); const id0=S.id;
const e=await openImport(mkFileOf(window.__B,'""" + NAME_B + r"""')); if(e) return e;
const shown=await until(()=>q('.nd-back')&&q('#ndOk')&&q('#ndOk').textContent.trim()==='열기',40000);
const html=(q('#ndErr')||{}).innerHTML||'', txt=(q('#ndErr')||{}).textContent||'', still=S.id===id0;
const lines=X.warnB.map(x=>txt.includes('· '+x));
if(!shown||!/<b>가져왔습니다\.<\/b>/.test(html)||!/그대로 옮기지 못한 것/.test(txt)||lines.includes(false)||!still) return J({shown,txt:txt.slice(0,600),lines,still});
q('#ndOk').click();
const opened=await until(()=>!q('.nd-back')&&S.id!==id0&&S.deck&&S.deck.title==='""" + NAME_B[:-5] + r"""'&&E((els()[0]||{}).id),20000);
if(opened) sessionStorage.setItem('i4_b',S.id);
const t=els()[0]; const d=diff(t,X.b); const bg=S.deck.slides[0].bg??null;
return (opened&&els().length===1&&!d&&bg===null)||J({opened,id:S.id,title:S.deck&&S.deck.title,d,bg,n:els().length});"""},
        {"name": f"⑥ 왕복 2회 - 덱 A PPTX 내보내기(POST /api/export) → {NAME_RT1} 가져오기(경고 없음) → 그 덱을 다시 내보내 {NAME_RT2} 가져오기(경고 없음) · "
                 "서버 사본(GET /api/deck) 비교: rt1 = A(뺀 키: id · src · dot · 표 header/rule/color/headColor/headFill - 첫 왕복에서 덱 기본 값이 적힘 · 그림 경로는 파일 이름만) · "
                 "rt2 = rt1(id · src 만 뺌 = 2회째 안정) · 글머리 수준(5단계 중첩) · marker '1.' · start 5 · '가.' · subMarker 'a)' 유지 · rt2 4장 PowerPoint 꼴 번호(marker '1.' · start 5 · subMarker 'a)') · 로마 marker 'I.' 유지 · rt2 5장 1.~10. · 가운데 {bullet:false} 유지 · rt2 1장 화면 기호 · 글 시작이 ①과 같음",
         "js": PRE + deck_a + r"""
await esc();
const b1=await exportOf(ida); if(!b1) return 'export A failed';
const r1=await importNoWarn(new File([b1],'""" + NAME_RT1 + r"""',{type:MIME}),'""" + NAME_RT1[:-5] + r"""'); if(r1.e) return r1.e; if(!r1.opened) return J({r1});
sessionStorage.setItem('i4_rt1',r1.id); await until(()=>!S.dirty,10000);
const b2=await exportOf(r1.id); if(!b2) return 'export rt1 failed';
const r2=await importNoWarn(new File([b2],'""" + NAME_RT2 + r"""',{type:MIME}),'""" + NAME_RT2[:-5] + r"""'); if(r2.e) return r2.e; if(!r2.opened) return J({r2});
sessionStorage.setItem('i4_rt2',r2.id);
const bad={}; if(r1.dl.open) bad.dlg1=r1.dl.warn; if(r2.dl.open) bad.dlg2=r2.dl.warn;
const da=await getDeck(ida), d1=await getDeck(r1.id), d2=await getDeck(r2.id);
const x1=deepDiff(canon(da,X.rt1Skip),canon(d1,X.rt1Skip),'',[]), x2=deepDiff(canon(d1,X.rt2Skip),canon(d2,X.rt2Skip),'',[]);
if(x1.length) bad.rt1=x1; if(x2.length) bad.rt2=x2;
const bl=(d2.slides[0].elements||[]).filter(e=>e.type==='bullets'); const b5=bl.find(e=>e.x===X.bul5.x), bk=bl.find(e=>e.x===X.kor.x);
const k1=diff(b5,X.bul5), k2=diff(bk,X.kor); if(k1) bad.bul5=k1; if(k2) bad.kor=k2;
const b4=(d2.slides[3]||{}).elements||[]; const k3=diff(b4.find(e=>e.x===X.ppn.x),X.ppn), k4=diff(b4.find(e=>e.x===X.rom.x),X.rom); if(k3) bad.ppn=k3; if(k4) bad.rom=k4;
const b5s=(d2.slides[4]||{}).elements||[]; const k5=diff(b5s.find(e=>e.x===X.num10.x),X.num10), k6=diff(b5s.find(e=>e.x===X.nbn.x),X.nbn); if(k5) bad.num10=k5; if(k6) bad.nbn=k6;
if(Object.keys(bad).length) return J(bad);
await until(()=>E(b5.id)&&E(bk.id)&&glyphs(b5.id).length===6,8000);
const m={g5:glyphs(b5.id),p5:pads(b5.id),gk:glyphs(bk.id),pk:pads(bk.id)};
return (S.id===r2.id&&same(m.g5,X.bul5Scr.glyphs)&&same(m.p5,X.bul5Scr.pads)&&same(m.gk,X.korScr.glyphs)&&same(m.pk,X.korScr.pads))||J({id:S.id,m});"""},
        {"name": "⑦ 덱 A 2장 표 칸 글 a*b · x == y · [[c]] · **d** - 표기로 읽히지 않음: 덱 칸 값 = 막음 글자(U+200A · U+200B)를 넣은 글(빼면 원래 글 그대로) · "
                 "화면 칸 글 = 원래 글 그대로(별 · == · [[ ]] 가 보임) · 기울임 · 형광(mark) · 링크 없음 · 본문 행 칸 굵게 아님(머리 행은 머리 행 굵게)",
         "js": PRE + deck_a + r"""
if(!await goDeck(ida,2)) return 'cannot open A/2 '+J({id:S.id,cur:S.cur});
const t=els().find(e=>e.type==='table'); const d=diff(t,X.table); if(d) return J(d);
const plain=t.rows.map(r=>r.map(nz)); if(!same(plain,X.tablePlain)) return J({plain});
await until(()=>E(t.id)&&E(t.id).querySelectorAll('.rs-cell').length===4,8000);
const cs=[...E(t.id).querySelectorAll('.rs-cell')]; const tx=cs.map(c=>nz(c.textContent));
const sp=(c)=>[...c.querySelectorAll('span')]; const it=cs.some(c=>sp(c).some(s=>getComputedStyle(s).fontStyle==='italic')||c.querySelector('i,em,mark,a'));
const body=cs.slice(2).map(c=>sp(c).filter(s=>s.textContent.trim()).map(s=>getComputedStyle(s).fontWeight));
const m={tx,it,body};
return (same(tx,X.tablePlain.flat())&&!it&&body.every(ws=>ws.length&&ws.every(x=>+x<600)))||J(m);"""},
        {"name": "⑧ 정리 - 가져온 덱 넷(A · B · 왕복 1 · 2) 지우기(POST /api/decks delete → 휴지통) · /api/decks 목록에 남지 않음",
         "js": r"""const J=(o)=>JSON.stringify(o); const ks=['i4_rt2','i4_rt1','i4_b','i4_a']; const ids=ks.map(k=>sessionStorage.getItem(k)).filter(Boolean); const st=[];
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


def _canon(deck, skip):
    """왕복 비교용 - 장마다 {bg, section, elements} · skip 키를 빼고 그림 경로는 파일 이름만(시나리오 canon 과 같다)"""
    def walk(v):
        if isinstance(v, dict):
            return {k: (x.split("/")[-1] if k == "image" and isinstance(x, str) else walk(x)) for k, x in v.items() if k not in skip}
        if isinstance(v, list):
            return [walk(x) for x in v]
        return v
    return walk([{"bg": s.get("bg"), "section": s.get("section"), "elements": s.get("elements") or []} for s in deck["slides"]])


NODE_JS = r"""const path=require("path"),fs=require("fs");
const R=require(path.join(process.argv[2],"studio","render.js"));
R.setTokens({colors:{surface:"#FFFFFF",primary:"#002F7B","on-surface":"#1A1A1A"}});
globalThis.RENDER_BASE="/";
const d=JSON.parse(fs.readFileSync(process.argv[3],"utf8")); const out={els:{},bg:[]};
d.slides.forEach((s,i)=>{out.bg.push(R.renderSlide({...s,elements:[]},i+1));
 for(const e of s.elements){const h=R.renderElement(e,1);
  out.els[i+":"+e.x+","+e.y]={glyphs:[...h.matchAll(/class="rs-bu"[^>]*>([^<]*)</g)].map(m=>m[1]),pads:[...h.matchAll(/class="rs-p" style="[^"]*padding-left:([\d.]+)px/g)].map(m=>+m[1]),
   ps:[...h.matchAll(/class="rs-p" style="([^"]*)"/g)].map(m=>m[1]),fz:[...h.matchAll(/font-size:([\d.]+)px">([^<]*)</g)].map(m=>[m[2],m[1]+"px"])};}});
fs.writeFileSync(process.argv[4],JSON.stringify(out));
"""


def _screen(d, deck):
    """render.js(node)로 덱 A 를 그려 화면 기대값(기호 · 글 시작 · 문단 CSS · run 크기 · 배경 CSS)을 대조 - node 가 없으면 None"""
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        return None
    (d / "scr.js").write_text(NODE_JS, encoding="utf-8", newline="\n")
    (d / "deck.json").write_text(json.dumps(deck, ensure_ascii=False), encoding="utf-8", newline="\n")
    subprocess.run([node, str(d / "scr.js"), str(ROOT), str(d / "deck.json"), str(d / "scr.json")], check=True, timeout=60, stdin=subprocess.DEVNULL)
    o = json.loads((d / "scr.json").read_text(encoding="utf-8"))
    X = EXPECT
    e = o["els"]
    b5, bk = e.get(f"0:{BUL['x']},{BUL['y']}") or {}, e.get(f"0:{KOR['x']},{KOR['y']}") or {}
    pn, rm = e.get(f"3:{PPN['x']},{PPN['y']}") or {}, e.get(f"3:{ROM['x']},{ROM['y']}") or {}
    nt, nz = e.get(f"4:{NUM['x']},{NUM['y']}") or {}, e.get(f"4:{NBN['x']},{NBN['y']}") or {}
    pa, sz = e.get(f"1:{PARA['x']},{PARA['y']}") or {}, e.get(f"1:{SIZES['x']},{SIZES['y']}") or {}
    P = X["paraScr"]
    want_p = [f"text-align:{P['ta']}" + ("" if mt == "0px" else f";margin-top:{mt}") + f";margin-bottom:{P['mb']};padding-left:{P['pl']};text-indent:{P['ti']}" for mt in P["mt"]]
    fz = {t.strip(): v for t, v in sz.get("fz", []) if t.strip()}
    img = deck["slides"][2]["bg"]["image"]
    return {
        "bul5Scr": {} if [b5.get("glyphs"), b5.get("pads")] == [X["bul5Scr"]["glyphs"], X["bul5Scr"]["pads"]] else {"got": b5},
        "korScr": {} if [bk.get("glyphs"), bk.get("pads")] == [X["korScr"]["glyphs"], X["korScr"]["pads"]] else {"got": bk},
        "ppnScr": {} if [pn.get("glyphs"), pn.get("pads")] == [X["ppnScr"]["glyphs"], X["ppnScr"]["pads"]] else {"got": pn},
        "romScr": {} if [rm.get("glyphs"), rm.get("pads")] == [X["romScr"]["glyphs"], X["romScr"]["pads"]] else {"got": rm},
        "num10Scr": {} if [nt.get("glyphs"), nt.get("pads")] == [X["num10Scr"]["glyphs"], X["num10Scr"]["pads"]] else {"got": nt},
        "nbnScr": {} if [nz.get("glyphs"), nz.get("pads")] == [X["nbnScr"]["glyphs"], X["nbnScr"]["pads"]] else {"got": nz},
        "paraScr": {} if len(pa.get("ps", [])) == P["n"] and all(wp in s for wp, s in zip(want_p, pa["ps"])) else {"got": pa.get("ps")},
        "sizesScr": {} if all(fz.get(t, "24px") == v for t, v in X["sizesScr"]) else {"got": sz.get("fz")},  # 요소 크기 run 은 font-size 없음(상속 24px)
        "bgCss": [i for i, (h, wnt) in enumerate(zip(o["bg"], [X["bgCss"][0], X["bgCss"][1], img + X["bgCss"][2]])) if wnt not in h],
    }


def check():
    """정적 대조 - 견본을 import_pptx.extract → to_deck 에 직접 넣어 EXPECT 와 견주고, 덱 A 를 export_pptx.export → 다시 가져오기 두 번(서버 · Office 없음)"""
    tmpfiles, ip, ep = _ctx()
    X = EXPECT
    with tmpfiles.temp_dir("imp4chk") as d:
        da, ka, db, kb, rts = decks(d, ip, ep)
        sl = ka["slides"]
        els = lambda i: sl[i]["elements"]  # noqa: E731
        at = lambda i, x, y: next((e for e in els(i) if e.get("x") == x and e.get("y") == y), None)  # noqa: E731
        b5, bk = at(0, BUL["x"], BUL["y"]), at(0, KOR["x"], KOR["y"])
        bgs = [s.get("bg") for s in sl]
        tb = next((e for e in els(1) if e["type"] == "table"), {})
        nz = lambda t: t.replace(" ", "").replace("​", "")  # noqa: E731
        chk = {
            "warnA": da["warnings"],
            "kinds": {} if [[e["type"] for e in s["elements"]] for s in sl] == X["kinds"] else {"got": [[e["type"] for e in s["elements"]] for s in sl]},
            "bul5": _diff(b5, X["bul5"]), "bul5NoSub": {"subMarker": b5.get("subMarker")} if b5 and "subMarker" in b5 else {},
            "kor": _diff(bk, X["kor"]),
            "para": _diff(at(1, PARA["x"], PARA["y"]), X["para"]), "sizes": _diff(at(1, SIZES["x"], SIZES["y"]), X["sizes"]),
            "bg": {} if bgs[:2] == X["bg"][:2] and str((bgs[2] or {}).get("image", "")).endswith(".png") else {"got": bgs},
            "table": _diff(tb, X["table"]), "tablePlain": {} if [[nz(c) for c in r] for r in tb.get("rows", [])] == X["tablePlain"] else {"got": tb.get("rows")},
            "warnB": {} if db["warnings"] == X["warnB"] else {"got": db["warnings"]},
            "b": _diff(kb["slides"][0]["elements"][0], X["b"]), "bBg": kb["slides"][0].get("bg"),
            "rtWarn": [w for doc, _k in rts for w in doc["warnings"]],
        }
        c0, c1, c2 = _canon(ka, X["rt1Skip"]), _canon(rts[0][1], X["rt1Skip"]), None
        chk["rt1"] = {} if c0 == c1 else {"A": json.dumps(c0, ensure_ascii=False)[:300], "rt1": json.dumps(c1, ensure_ascii=False)[:300]}
        c1, c2 = _canon(rts[0][1], X["rt2Skip"]), _canon(rts[1][1], X["rt2Skip"])
        chk["rt2"] = {} if c1 == c2 else {"rt1": json.dumps(c1, ensure_ascii=False)[:300], "rt2": json.dumps(c2, ensure_ascii=False)[:300]}
        r2b = [e for e in rts[1][1]["slides"][0]["elements"] if e["type"] == "bullets"]
        p4, r4 = at(3, PPN["x"], PPN["y"]), at(3, ROM["x"], ROM["y"])
        chk["ppn"], chk["rom"] = _diff(p4, X["ppn"]), _diff(r4, X["rom"])
        chk["romNo"] = [k for k in X["romNo"] if r4 and k in r4]
        n5, z5 = at(4, NUM["x"], NUM["y"]), at(4, NBN["x"], NBN["y"])
        chk["num10"], chk["nbn"] = _diff(n5, X["num10"]), _diff(z5, X["nbn"])
        chk["num10No"] = [k for k in X["num10No"] if n5 and k in n5]
        s5 = rts[1][1]["slides"][4]["elements"]
        chk["rt2num"] = [x for x in (_diff(next((e for e in s5 if e["x"] == w["x"]), None), w) for w in (X["num10"], X["nbn"])) if x]
        s4 = rts[1][1]["slides"][3]["elements"]
        chk["rt2ppn"] = [x for x in (_diff(next((e for e in s4 if e["x"] == w["x"]), None), w) for w in (X["ppn"], X["rom"])) if x]
        chk["rt2bul"] = [_diff(next((e for e in r2b if e["x"] == w["x"]), None), w) for w in (X["bul5"], X["kor"]) if _diff(next((e for e in r2b if e["x"] == w["x"]), None), w)]
        scr = _screen(d, ka)
        if scr is None:
            print("  (node 없음 - 화면 기대값 대조는 건너뜀)")
        else:
            chk.update(scr)
    bad = []
    for k, v in chk.items():
        if v:
            bad.append(k)
            print("  ✗", k, json.dumps(v, ensure_ascii=False)[:600])
    print("check: " + ("모두 같음 " + str(len(chk)) + "항목" if not bad else "다름 " + str(bad)))
    return 0 if not bad else 1


def measure():
    tmpfiles, ip, ep = _ctx()
    with tmpfiles.temp_dir("imp4m") as d:
        da, ka, db, kb, rts = decks(d, ip, ep)
        out = {"warnA": da["warnings"], "A": ka, "warnB": db["warnings"], "B": kb,
               "rt1warn": rts[0][0]["warnings"], "rt1": rts[0][1], "rt2warn": rts[1][0]["warnings"], "rt2": rts[1][1]}
        print(json.dumps(out, ensure_ascii=False, indent=1))


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    if "--measure" in sys.argv:
        return measure()
    if "--check" in sys.argv:
        sys.exit(check())
    a, b = build_a(), build_b()
    if "--pptx" in sys.argv:
        p = Path(sys.argv[sys.argv.index("--pptx") + 1])
        p.mkdir(parents=True, exist_ok=True)
        for nm, data in ((NAME_A, a), (NAME_B, b)):
            (p / nm).write_bytes(data)
        print("pptx", p, len(a), len(b))
        return
    enc = lambda x: base64.b64encode(x).decode("ascii")  # noqa: E731
    doc = scenario(enc(a), enc(b))
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", OUT, f"steps {len(doc['pages'][0]['steps'])} · pptx {len(a)} · {len(b)} bytes")


if __name__ == "__main__":
    main()
