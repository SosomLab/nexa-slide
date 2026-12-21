# -*- coding: utf-8 -*-
"""DOCX 충실도 시험 - Word 에서 자주 쓰는데 가져오기/내보내기에서 잃던 것.  python studio/tests/page_docx_fidelity_test.py
가져오기 = 코드로 만든 DOCX XML 견본(서버 · Word 없이) · 내보내기 = 왕복(우리 문서 → export → import = 같은 값)."""
import io
import struct
import sys
import zipfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_docx as X  # noqa: E402
import import_docx as I  # noqa: E402
import page_doc as P  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
fails, n = [], 0


def check(name, ok, got=None):
    global n
    n += 1
    if not ok:
        fails.append(name)
        print(f"FAIL {name}" + (f" - {got!r}" if got is not None else ""))


NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" '
      'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"')


def png(w, h):
    raw = b"".join(b"\x00" + b"\xcc\x55\x3d" * w for _ in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def docx(body, styles="", numbering="", rels="", parts=None, sect="", doc_extra=""):
    """본문 XML(w:body 안) → .docx 바이트. rels = document.xml.rels 의 Relationship 들 · parts = {zip 이름: 바이트|글}."""
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {NS}>{doc_extra}<w:body>{body}{sect}</w:body></w:document>')
        z.writestr("word/_rels/document.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + rels + "</Relationships>")
        if styles:
            z.writestr("word/styles.xml", f'<?xml version="1.0"?><w:styles {NS}>{styles}</w:styles>')
        if numbering:
            z.writestr("word/numbering.xml", f'<?xml version="1.0"?><w:numbering {NS}>{numbering}</w:numbering>')
        for k, x in (parts or {}).items():
            z.writestr(k, x)
    return bio.getvalue()


def imp(body, **kw):
    doc, images, warn = I.read(docx(body, **kw), images=True, doc_id="t", title="t")
    return doc, images, warn


def texts(doc):
    return [P.runs_text(b.get("runs")) for b in doc["blocks"] if b.get("type") == "p"]


def run(t, rpr=""):
    return f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{t}</w:t></w:r>'


def para(inner, ppr=""):
    return f'<w:p>{"<w:pPr>" + ppr + "</w:pPr>" if ppr else ""}{inner}</w:p>'


def fld(instr, result):
    return (f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {instr} </w:instrText></w:r>'
            f'<w:r><w:fldChar w:fldCharType="separate"/></w:r>{result}<w:r><w:fldChar w:fldCharType="end"/></w:r>')


# ================================================================ 1부 - 가져오기에서 글이 통째로 사라지던 것
# 1. 콘텐츠 컨트롤(sdt) - 본문 수준 · 문단 안 수준 · 표 행 수준
d, _, w = imp('<w:sdt><w:sdtPr><w:alias w:val="표지"/></w:sdtPr><w:sdtContent>' + para(run("표지 제목")) + para(run("부제")) + '</w:sdtContent></w:sdt>'
              + para(run("앞 ") + '<w:sdt><w:sdtContent>' + run("컨트롤 안") + '</w:sdtContent></w:sdt>' + run(" 뒤"))
              + '<w:tbl><w:tblGrid><w:gridCol w:w="2000"/></w:tblGrid><w:sdt><w:sdtContent><w:tr><w:tc>' + para(run("칸 글")) + '</w:tc></w:tr></w:sdtContent></w:sdt></w:tbl>')
check("sdt 본문 수준 - 안의 문단을 그대로", texts(d)[:3] == ["표지 제목", "부제", "앞 컨트롤 안 뒤"], texts(d))
tb = next((b for b in d["blocks"] if b["type"] == "table"), None)
check("sdt 로 감싼 표 행도 읽는다", tb is not None and P.runs_text(tb["rows"][0]["cells"][0]["blocks"][0]["runs"]) == "칸 글", tb)

# 2. 필드 - 결과 글을 남긴다(DATE · REF · SEQ · NUMPAGES · PAGEREF · MERGEFIELD) · PAGE 는 전처럼(본문 결과는 버림) · HYPERLINK 는 링크
d, _, w = imp(para(run("날짜: ") + fld("DATE \\@ \"yyyy-MM-dd\"", run("2026-12-21")))
              + para(run("그림 ") + fld("SEQ 그림 \\* ARABIC", run("3")) + run(" · 참조 ") + fld("REF _Ref1 \\h", run("표 2"))
                     + run(" · ") + fld("PAGEREF _Ref1 \\h", run("7")) + run(" · 총 ") + fld("NUMPAGES", run("12")))
              + para('<w:fldSimple w:instr=" MERGEFIELD 이름 ">' + run("«이름»") + '</w:fldSimple>' + run(" 님"))
              + para(run("쪽 ") + fld("PAGE", run("5")))
              + para(fld('HYPERLINK "https://example.com/a"', run("예제 링크", '<w:rStyle w:val="Hyperlink"/>'))))
tx = texts(d)
check("DATE 필드 결과", tx[0] == "날짜: 2026-12-21", tx)
check("SEQ → 캡션 번호 필드 · 없는 책갈피의 REF · PAGEREF · NUMPAGES 결과 글", tx[1] == "그림 " + P.OBJ + " · 참조 표 2 · 7 · 총 12" and {"t": P.OBJ, "seq": "그림"} in d["blocks"][1]["runs"], tx)
check("fldSimple(MERGEFIELD) 결과", tx[2] == "«이름» 님", tx)
check("본문 PAGE 결과는 전처럼 버린다", tx[3] == "쪽 ", tx)
lk = [r for r in d["blocks"][4]["runs"] if r.get("link")]
check("HYPERLINK 필드 → 링크", lk and lk[0]["link"] == "https://example.com/a" and lk[0]["t"] == "예제 링크", d["blocks"][4]["runs"])
# 목차 필드(문단을 넘어 이어짐) - 결과 문단들이 모두 남고, 명령 글은 남지 않는다
d, _, _ = imp(para(f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-3" \\h \\z \\u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                   + '<w:hyperlink w:anchor="_Toc1">' + run("1. 서론") + fld("PAGEREF _Toc1 \\h", run("1")) + '</w:hyperlink>')
              + para('<w:hyperlink w:anchor="_Toc2">' + run("2. 본론") + fld("PAGEREF _Toc2 \\h", run("3")) + '</w:hyperlink>')
              + para('<w:r><w:fldChar w:fldCharType="end"/></w:r>') + para(run("본문 시작")))
tx = texts(d)
check("목차 필드 구간 → toc 블록(결과 문단은 버린다 - 12)", tx == ["본문 시작"] and d["blocks"][0]["type"] == "toc", (tx, d["blocks"][0]))

# 3. 기호 · 이동 · smartTag · customXml · 수식 · 차트 · 숨김 글
d, _, w = imp(para(run("가") + '<w:r><w:sym w:font="Symbol" w:char="F061"/></w:r><w:r><w:sym w:font="Wingdings" w:char="F0FC"/></w:r><w:r><w:sym w:font="Webdings" w:char="0041"/></w:r>')
              + para('<w:moveFrom>' + run("옛 자리") + '</w:moveFrom>' + '<w:moveTo>' + run("새 자리") + '</w:moveTo>')
              + para('<w:smartTag w:uri="urn:x" w:element="place"><w:smartTagPr/>' + run("서울") + '</w:smartTag><w:customXml w:element="x">' + run(" 시청") + '</w:customXml>')
              + para(run("식: ") + '<m:oMath><m:r><m:t>x</m:t></m:r><m:sSup><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:oMath>')
              + para(run("보임") + run("숨김", "<w:vanish/>")))
tx = texts(d)
check("w:sym - Symbol α · Wingdings ✓ · 모르는 글꼴은 코드 문자", tx[0] == "가α✓A", tx)
check("moveTo 는 받아들이고 moveFrom 은 버린다", tx[1] == "새 자리", tx)
check("smartTag · customXml 안 글", tx[2] == "서울 시청", tx)
check("수식 m:oMath → 한 줄 글", tx[3] == "식: xy2", tx)
check("숨김 글(w:vanish)은 버린다", tx[4] == "보임", tx)
check("경고 - 수식 · 숨김 · 기호", any("수식 1개" in x for x in w) and any("숨김 글 1곳" in x for x in w) and any("기호 글꼴 문자 1개" in x for x in w), w)
# 차트(줄 안) - 미리 보기 그림이 없으면 자리 글, 포함 개체(OLE)는 VML 미리 보기 그림으로
CHART = ('<w:r><w:drawing><wp:inline><wp:extent cx="1800000" cy="900000"/><wp:docPr id="1" name="Chart 1"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
         '<c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="rId9"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
OLE = '<w:r><w:object><v:shape id="o1" style="width:72pt;height:36pt"><v:imagedata r:id="rIdP" o:title=""/></v:shape></w:object></w:r>'
d, ims, w = imp(para(run("앞 ") + CHART + run(" 뒤")) + para(run("개체 ") + OLE),
                rels='<Relationship Id="rIdP" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/p.png"/>',
                parts={"word/media/p.png": png(4, 2)})
tx = texts(d)
check("차트 → [차트] 자리 글", tx[0] == "앞 [차트] 뒤", tx)
im = [r for r in d["blocks"][1]["runs"] if r.get("img")]
check("포함 개체 → 미리 보기 그림(글 조각 그림 · 72pt = 25.4mm)", im and im[0]["img"].get("w") == 25.4 and im[0]["img"].get("h") == 12.7 and len(ims) == 1, d["blocks"][1]["runs"])
check("경고 - 자리 글 · 미리 보기", any("[차트]" in x for x in w) and any("미리 보기 그림" in x for x in w), w)
# SmartArt 를 mc:AlternateContent 로(Fallback 미리 보기 그림 있음)
SA = ('<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wp:inline><wp:extent cx="3600000" cy="1800000"/><wp:docPr id="2" name="Diagram"/><a:graphic>'
      '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/diagram"/></a:graphic></wp:inline></w:drawing></mc:Choice>'
      '<mc:Fallback><w:pict><v:shape style="width:100pt;height:50pt"><v:imagedata r:id="rIdP"/></v:shape></w:pict></mc:Fallback></mc:AlternateContent></w:r>')
d, ims, w = imp(para(SA), rels='<Relationship Id="rIdP" Type="x/image" Target="media/p.png"/>', parts={"word/media/p.png": png(4, 2)})
check("SmartArt(AlternateContent) - 그림만 있는 문단은 그림 블록(Fallback 미리 보기)", d["blocks"][0]["type"] == "image" and d["blocks"][0]["src"].startswith("import-"), d["blocks"])

# 4. 경고 보강 - 조용히 버리던 것을 종류별로
SECT = ('<w:sectPr><w:headerReference w:type="first" r:id="rIdH"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/>'
        '<w:pgBorders><w:top w:val="single" w:sz="4"/></w:pgBorders><w:lnNumType w:countBy="1"/><w:cols w:num="6"/><w:titlePg/></w:sectPr>')
d, _, w = imp(para(run("탭") , '<w:tabs><w:tab w:val="left" w:pos="2000"/></w:tabs><w:pBdr><w:top w:val="single" w:sz="4"/></w:pBdr>')
              + para('<w:hyperlink w:anchor="없는곳">' + run("1장으로", '<w:rFonts w:ascii="Arial" w:eastAsia="바탕"/>') + '</w:hyperlink><w:bookmarkStart w:id="0" w:name="장1"/><w:bookmarkEnd w:id="0"/>'
                     '<w:bookmarkStart w:id="1" w:name="장-2"/><w:bookmarkEnd w:id="1"/>')
              + '<w:tbl><w:tblPr><w:tblStyle w:val="G1"/><w:tblpPr w:leftFromText="180" w:vertAnchor="text"/></w:tblPr><w:tblGrid><w:gridCol w:w="2000"/></w:tblGrid><w:tr><w:tc>' + para(run("x")) + '</w:tc></w:tr></w:tbl>',
              sect=SECT, doc_extra='<w:background w:color="FFF2CC"/>',
              styles='<w:style w:type="table" w:styleId="G1"><w:name w:val="Grid Table 4"/><w:tblStylePr w:type="firstRow"><w:tcPr><w:tcBorders><w:bottom w:val="single" w:sz="12"/></w:tcBorders></w:tcPr><w:rPr><w:b/></w:rPr></w:tblStylePr></w:style>')
for key, frag in (("탭", "탭 위치 1곳"), ("문단 테두리", "문단 테두리 1곳"), ("문서 안 링크", "문서 안 링크"), ("책갈피", "책갈피 1개"), ("글꼴", "글꼴 이름 1곳"),
                  ("떠 있는 표", "떠 있는 표 1개"), ("표 스타일", "조건부 서식"), ("쪽 테두리", "쪽 테두리"), ("줄 번호", "줄 번호"),
                  ("5단", "5단 이상")):
    check(f"경고 - {key}", any(frag in x for x in w), w)
check("쪽 배경색 · 쪽 테두리(위 변만 → 네 변 · 경고) · 줄 번호는 옮긴다(3-3)", d["page"].get("bg") == "#fff2cc" and d["page"].get("border") == {"w": 0.5, "c": "#000000", "space": 0, "from": "text"}
      and d["page"].get("lineNum") == {"by": 1} and not any("배경" in x for x in w), (d["page"].get("bg"), d["page"].get("border"), d["page"].get("lineNum"), w))
check("5단 이상 → 4단", (d["page"].get("columns") or {}).get("count") == 4, d["page"].get("columns"))

# 5. 제목 4~9 - 제목 4~6 은 살리고 7~9 는 6 으로
STY = "".join(f'<w:style w:type="paragraph" w:styleId="Heading{k}"><w:name w:val="heading {k}"/><w:pPr><w:outlineLvl w:val="{k - 1}"/></w:pPr></w:style>' for k in range(1, 10))
d, _, w = imp("".join(para(run(f"제목{k}"), f'<w:pStyle w:val="Heading{k}"/>') for k in (1, 3, 4, 5, 6, 7, 9)), styles=STY)
check("제목 4~6 살림 · 7~9 → 6", [b.get("style") for b in d["blocks"]] == ["h1", "h3", "h4", "h5", "h6", "h6", "h6"], [b.get("style") for b in d["blocks"]])
check("문서 스타일에 h4~h6 정의", all(k in d["styles"] for k in ("h4", "h5", "h6")), list(d["styles"]))
check("경고 - 제목 7~9", any("제목 7~9 2곳" in x for x in w), w)
check("검사 통과", P.validate(d) is None, P.validate(d))

# ================================================================ 2부
import re  # noqa: E402
import xml.etree.ElementTree as ET  # noqa: E402

WN = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def build(blocks, page=None, styles=None, **kw):
    doc = P.new_page("x", "x", {"blocks": blocks, **({"page": page} if page else {}), **({"styles": styles} if styles else {})})
    for k, v in kw.items():
        doc[k] = v
    return doc, X.build(doc)


def part(data, name):
    return zipfile.ZipFile(io.BytesIO(data)).read(name).decode("utf-8")


def back(data):
    return I.read(data, images=False, doc_id="b", title="b")


# 9. 스타일 - Word 내장 제목 스타일 · 제목 4~6 · 사용자 스타일 풀기
doc, data = build([{"id": "a", "type": "p", "style": "h1", "runs": [{"t": "하나"}]}, {"id": "b", "type": "p", "style": "h4", "runs": [{"t": "넷"}]},
                   {"id": "c", "type": "p", "style": "h6", "runs": [{"t": "여섯"}]}, {"id": "d", "type": "p", "style": "title", "runs": [{"t": "제목"}]},
                   {"id": "e", "type": "p", "style": "quote", "runs": [{"t": "인용"}]}, {"id": "f", "type": "p", "style": "caption", "runs": [{"t": "캡션"}]}],
                  styles={"h2": {"name": "장 제목", "based": "h1", "size": 15}})
sx = ET.fromstring(part(data, "word/styles.xml"))
sts = {s.get(f"{WN}styleId"): s for s in sx.findall(f"{WN}style")}
check("내장 스타일 id - Heading1~6 · Title · Quote · Caption", all(k in sts for k in ("Normal", "Heading1", "Heading4", "Heading6", "Title", "Quote", "Caption")), sorted(sts))
check("내장 이름 heading 4 · 개요 수준 3", sts["Heading4"].find(f"{WN}name").get(f"{WN}val") == "heading 4" and sts["Heading4"].find(f"{WN}pPr/{WN}outlineLvl").get(f"{WN}val") == "3")
check("이름을 바꾼 제목 2 → 별칭(aliases)", sts["Heading2"].find(f"{WN}aliases") is not None and sts["Heading2"].find(f"{WN}aliases").get(f"{WN}val") == "장 제목")
check("본문 pStyle 도 내장 id", re.findall(r'<w:pStyle w:val="([^"]+)"/>', part(data, "word/document.xml")) == ["Heading1", "Heading4", "Heading6", "Title", "Quote", "Caption"])
d2, _, _ = back(data)
check("왕복 - 스타일이 그대로", [b.get("style") for b in d2["blocks"] if b["type"] == "p"][:6] == ["h1", "h4", "h6", "title", "quote", "caption"], [b.get("style") for b in d2["blocks"]])
# 가져오기 - 사용자 문단 스타일 · 문자 스타일의 서식을 문단 · 글 조각에 풀어 남긴다(기본 Normal 은 풀지 않는다)
STY2 = ('<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:pPr><w:jc w:val="both"/></w:pPr><w:rPr><w:color w:val="111111"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Note"><w:name w:val="My Note"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/><w:shd w:val="clear" w:fill="EEEEEE"/></w:pPr>'
        '<w:rPr><w:b/><w:color w:val="C00000"/><w:sz w:val="28"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Note2"><w:name w:val="My Note 2"/><w:basedOn w:val="Note"/><w:rPr><w:i/></w:rPr></w:style>'
        '<w:style w:type="character" w:styleId="Mark"><w:name w:val="Mark"/><w:rPr><w:u w:val="double"/></w:rPr></w:style>'
        '<w:style w:type="character" w:styleId="Hyperlink"><w:name w:val="Hyperlink"/><w:rPr><w:color w:val="0563C1"/><w:u w:val="single"/></w:rPr></w:style>')
d, _, _ = imp(para(run("노트") + run("표시", '<w:rStyle w:val="Mark"/>'), '<w:pStyle w:val="Note2"/>') + para(run("보통") + run("링크", '<w:rStyle w:val="Hyperlink"/>')), styles=STY2)
b0, b1 = d["blocks"][0], d["blocks"][1]
# Word 충실도 3-2 - 사용자 스타일은 이름 · 서식 정의째 문서 styles 로(문단은 그 스타일을 참조) · 모형 스타일이 못 받는 서식만 문단 · 글 조각에 푼다
check("사용자 스타일 → 문서 스타일(기준 스타일까지 하나로 · based body)", d["styles"].get("Note2") == {"name": "My Note 2", "based": "body", "bold": True, "italic": True, "color": "#c00000", "size": 14.0, "align": "center", "fill": "#eeeeee"}, d["styles"].get("Note2"))
check("사용자 스타일 - 문단은 스타일 참조 · 정렬 · 음영은 문단에 풀지 않음", b0.get("style") == "Note2" and "align" not in b0 and "fill" not in b0, b0)
check("사용자 스타일 - 글자 서식은 스타일이 받고 · 문자 스타일(밑줄 두 줄)은 글 조각에", b0["runs"] == [{"t": "노트"}, {"t": "표시", "u": "double"}], b0["runs"])
check("쓰지 않은 사용자 스타일(Note)은 더하지 않는다", "Note" not in d["styles"], list(d["styles"]))
STY3 = ('<w:style w:type="paragraph" w:styleId="본문강조"><w:name w:val="본문 강조"/><w:pPr><w:spacing w:before="240" w:after="120" w:line="360" w:lineRule="auto"/><w:ind w:left="567" w:firstLine="283"/></w:pPr>'
        '<w:rPr><w:u w:val="single"/><w:spacing w:val="20"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Fix"><w:name w:val="Fix"/><w:pPr><w:spacing w:line="300" w:lineRule="exact"/><w:ind w:hanging="283"/></w:pPr></w:style>')
d, _, _ = imp(para(run("가"), '<w:pStyle w:val="본문강조"/>') + para(run("나"), '<w:pStyle w:val="본문강조"/><w:jc w:val="right"/><w:spacing w:before="0"/>') + para(run("다"), '<w:pStyle w:val="Fix"/>'), styles=STY3)
k0 = d["blocks"][0].get("style")
check("한글 스타일 id → 쓸 수 있는 이름(u1) · Word 이름은 name", k0 == "u1" and d["styles"]["u1"] == {"name": "본문 강조", "based": "body", "before": 12.0, "after": 6.0, "line": 1.5, "indent": 10.0, "first": 5.0}, (k0, d["styles"].get("u1")))
check("스타일이 못 받는 글자 서식(밑줄 · 자간)은 글 조각에", d["blocks"][0]["runs"] == [{"t": "가", "u": True, "sp": 1.0}], d["blocks"][0]["runs"])
check("문단이 직접 정한 값(정렬 · 앞 간격 0)은 문단에 남는다", d["blocks"][1].get("align") == "right" and d["blocks"][1].get("before") == 0 and d["blocks"][1]["style"] == "u1", d["blocks"][1])
check("고정 줄 간격 · 내어쓰기는 스타일이 못 받아 문단에", d["blocks"][2].get("style") == "Fix" and d["blocks"][2].get("lineExact") == 15.0 and d["blocks"][2].get("first") == -5.0 and d["styles"]["Fix"] == {"name": "Fix", "based": "body"}, (d["blocks"][2], d["styles"].get("Fix")))
_, rdata = build(d["blocks"], styles=d["styles"])
check("왕복 - 사용자 스타일이 Word 스타일로 나가고 다시 그 스타일로", re.search(r'w:styleId="u1"><w:name w:val="본문 강조"/>', part(rdata, "word/styles.xml")) is not None and back(rdata)[0]["blocks"][0].get("style") == "u1", part(rdata, "word/styles.xml")[-900:])
check("기본 Normal · 링크 문자 스타일은 풀지 않는다", b1["runs"] == [{"t": "보통링크"}] and "align" not in b1, b1)

# 6. 문단 - 앞/뒤 간격 · 줄 간격 고정/최소 · 오른쪽 들여쓰기 · 첫 줄(mm · 글자) · 배분 정렬 · 다음 문단과 함께 · 줄 나눔 금지
PB = [{"id": "p1", "type": "p", "runs": [{"t": "가"}], "before": 12, "after": 3.5, "lineExact": 18, "right": 10, "firstCh": 2, "align": "distribute", "keepNext": True},
      {"id": "p2", "type": "p", "runs": [{"t": "나"}], "after": 0, "lineMin": 14, "first": -5, "indent": 10, "keepLines": True},
      {"id": "p3", "type": "p", "runs": [{"t": "다"}], "line": 1.2, "firstCh": -1.5}]
doc, data = build(PB)
check("문단 필드 검사 통과", P.validate(doc) is None, P.validate(doc))
dx = part(data, "word/document.xml")
check("pPr 순서 - keepNext → spacing(before · after · exact) → ind(right · firstLineChars) → jc distribute",
      '<w:pPr><w:keepNext/><w:spacing w:before="240" w:after="70" w:line="360" w:lineRule="exact"/><w:ind w:right="567" w:firstLineChars="200"/><w:jc w:val="distribute"/></w:pPr>' in dx, dx[:600])
check("pPr - keepLines · atLeast · 내어쓰기 mm · hangingChars", '<w:keepLines/>' in dx and 'w:after="0" w:line="280" w:lineRule="atLeast"' in dx and 'w:hanging="283"' in dx and 'w:hangingChars="150"' in dx, dx)
d2, _, _ = back(data)
keys = ("before", "after", "lineExact", "lineMin", "line", "right", "firstCh", "first", "indent", "align", "keepNext", "keepLines")
got = [{k: b[k] for k in keys if k in b} for b in d2["blocks"] if b["type"] == "p"][:3]
want = [{k: b[k] for k in keys if k in b} for b in PB]
check("왕복 - 문단 서식이 그대로", got == want, got)
for bad in ({"before": -1}, {"lineExact": 0}, {"firstCh": 30}, {"keepNext": False}, {"align": "middle"}):
    e = P.validate(P.normalize({**P.new_page("v", "v"), "blocks": [{"id": "z", "type": "p", "runs": [], **bad}]}))
    check(f"문단 필드 검사 - 틀린 값 거절 {bad}", e is not None, e)
_, plain = build([{"id": "q", "type": "p", "runs": [{"t": "보통"}]}, {"id": "r", "type": "p", "line": 1.5, "first": 4, "runs": [{"t": "줄"}]}])
px = part(plain, "word/document.xml")
check("새 필드가 없으면 전과 같은 글", '<w:p><w:r><w:t xml:space="preserve">보통</w:t></w:r></w:p>' in px and '<w:pPr><w:spacing w:line="360" w:lineRule="auto"/><w:ind w:firstLine="227"/></w:pPr>' in px, px)

# 7. 글자 - 이중 취소선 · 작은/모두 대문자 · 자간 · 밑줄 종류 + 색 · 형광(Word 16색 = highlight · 그 밖 = shd)
RUNS = [{"t": "두줄", "ds": True}, {"t": "작은", "caps": "small"}, {"t": "모두", "caps": "all", "b": True}, {"t": "넓게", "sp": 2}, {"t": "좁게", "sp": -0.5},
        {"t": "물결", "u": "wave", "uc": "#ff0000"}, {"t": "노랑", "hl": "#ffff00"}, {"t": "연노랑", "hl": "#fff59d"}]
doc, data = build([{"id": "c1", "type": "p", "runs": RUNS}])
check("글자 서식 검사 통과", P.validate(doc) is None, P.validate(doc))
dx = part(data, "word/document.xml")
for name, frag in (("이중 취소선", "<w:dstrike/>"), ("작은 대문자", "<w:smallCaps/>"), ("모두 대문자 - b 뒤", "<w:b/><w:bCs/><w:caps/>"), ("자간 2pt", '<w:spacing w:val="40"/>'),
                   ("자간 -0.5pt", '<w:spacing w:val="-10"/>'), ("밑줄 물결 + 색", '<w:u w:val="wave" w:color="FF0000"/>'), ("Word 형광 yellow", '<w:highlight w:val="yellow"/>'),
                   ("그 밖 형광은 음영", 'w:fill="FFF59D"')):
    check(f"내보내기 - {name}", frag in dx, dx[:900])
d2, _, _ = back(data)
check("왕복 - 글자 서식이 그대로", d2["blocks"][0]["runs"] == P.norm_runs(RUNS), d2["blocks"][0]["runs"])
for bad in ({"caps": "x"}, {"sp": 200}, {"uc": "red"}):
    e = P.validate(P.normalize({**P.new_page("v", "v"), "blocks": [{"id": "z", "type": "p", "runs": [{"t": "a", **bad}]}]}))
    check(f"글자 서식 검사 - 틀린 값 거절 {bad}", e is not None, e)
check("MARKS - nexa-text.js 와 같은 표", '"ds", "caps", "sp", "uc"' in (Path(__file__).resolve().parents[1] / "nexa-text.js").read_text(encoding="utf-8") and P.MARKS[8:12] == ("ds", "caps", "sp", "uc"))
check("이중 취소선은 켜짐 값(BOOL) · 0 자간은 뺀다", P.norm_runs([{"t": "a", "ds": 1, "sp": 0}]) == [{"t": "a", "ds": True}], P.norm_runs([{"t": "a", "ds": 1, "sp": 0}]))

# 8. 목록 - 번호 꼴 · 시작 값 · 이어 매기기/새로 시작 · 글머리 모양 · 다단계 번호
def LI(i, kind, lv=0, **kw):
    return {"id": i, "type": "p", "list": {"kind": kind, "level": lv, **kw}, "runs": [{"t": i}]}


LB = [LI("a1", "number", fmt="upperRoman", pat="(%1)", start=3), LI("a2", "number", fmt="upperRoman", pat="(%1)"), LI("a3", "number", 1, fmt="ganada", pat="%2)"),
      {"id": "x1", "type": "p", "runs": [{"t": "끊김"}]},
      LI("b1", "number", fmt="upperRoman", pat="(%1)", cont=True), LI("b2", "number", fmt="decimalEnclosedCircle", pat="%1", restart=True),
      {"id": "x2", "type": "p", "runs": [{"t": "끊김"}]},
      LI("c1", "number", multi=True), LI("c2", "number", 1, multi=True), LI("c3", "number", 2, multi=True),
      {"id": "x3", "type": "p", "runs": [{"t": "끊김"}]},
      LI("d1", "bullet", bullet="✓"), LI("d2", "bullet", 1, bullet="➢"), LI("d3", "bullet", 2), LI("e1", "number")]
doc, data = build(LB)
check("목록 필드 검사 통과", P.validate(doc) is None, P.validate(doc))
mk = P.list_markers(doc["blocks"])
check("머리 기호 - 꼴 · 시작 · 이어 · 새로 · 다단계 · 글머리", [mk[k] for k in ("a1", "a2", "a3", "b1", "b2", "c1", "c2", "c3", "d1", "d2", "d3", "e1")]
      == ["(III)", "(IV)", "가)", "(V)", "①", "1.", "1.1.", "1.1.1.", "✓", "➢", "▪", "1."], mk)
nx = part(data, "word/numbering.xml")
check("numbering - 꼴 · lvlText · 시작 값 덮어쓰기", '<w:numFmt w:val="upperRoman"/><w:lvlText w:val="(%1)"/>' in nx and '<w:numFmt w:val="ganada"/><w:lvlText w:val="%2)"/>' in nx
      and '<w:startOverride w:val="3"/>' in nx and '<w:lvlText w:val="%1.%2.%3."/>' in nx and '<w:lvlText w:val="✓"/>' in nx, nx[-1500:])
d2, _, _ = back(data)
lk = ("kind", "level", "fmt", "pat", "start", "multi", "cont", "restart", "bullet")
got = {b["id"]: {k: b["list"][k] for k in lk if k in b["list"]} for b in d2["blocks"] if b.get("list")}
order = [b["id"] for b in d2["blocks"] if b.get("list")]
want = [{k: b["list"][k] for k in lk if k in b["list"]} for b in LB if b.get("list")]
got_l = [got[i] for i in order]
check("왕복 - 목록 필드(시작 값은 그 단계를 처음 세는 문단에만 · 다단계는 모든 단계에 multi)", got_l == want, got_l)
check("왕복 - 머리 기호가 같다", list(P.list_markers(d2["blocks"]).values()) == [mk[b["id"]] for b in LB if b.get("list")], P.list_markers(d2["blocks"]))
# 시작 3 목록 → 다른 문단 → 앞 목록에 이어(cont) 쓴 문단들 → export → import = 원래 list 값(cont 문단에 start 가 붙지 않는다) · 두 번 돌려도 같다
SC = [LI("q1", "number", start=3), LI("q2", "number"), LI("q3", "number", 1), {"id": "qx", "type": "p", "runs": [{"t": "사이 글"}]},
      LI("q4", "number", cont=True), LI("q5", "number"), LI("q6", "number", 1), {"id": "qy", "type": "p", "runs": [{"t": "끝"}]}]
lists = lambda bs: [b.get("list") for b in bs if b.get("list")]  # noqa: E731
_, sc1 = build(SC)
r1 = back(sc1)[0]
_, sc2 = build(r1["blocks"])
r2 = back(sc2)[0]
check("왕복 - start 3 목록 · cont 로 이은 목록 = 원래 list 값(2회 안정)", lists(r1["blocks"]) == lists(SC) and lists(r2["blocks"]) == lists(SC), (lists(r1["blocks"]), lists(r2["blocks"])))
check("왕복 - 머리 기호도 같다", list(P.list_markers(r2["blocks"]).values()) == list(P.list_markers(SC).values()) == ["3.", "4.", "a.", "5.", "6.", "a."], P.list_markers(r2["blocks"]))
# 기본 목록만 있는 문서의 numbering 은 전과 같은 글(꼴 abstract 1~4 · 시작 1)
_, plain = build([LI("p1", "number"), LI("p2", "bullet")])
check("기본 목록 - 새 abstractNum 없음", 'w:abstractNumId="10"' not in part(plain, "word/numbering.xml") and '<w:startOverride w:val="1"/>' in part(plain, "word/numbering.xml"))
# Word 가 만든 번호 정의 - Symbol 글머리 · 같은 정의(abstractNum)의 다른 numId(덮어쓰기 없음 = 이어 셈 · 있음 = 새로)
NUMX = ('<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val=""/><w:rPr><w:rFonts w:ascii="Symbol" w:hAnsi="Symbol"/></w:rPr></w:lvl>'
        '<w:lvl w:ilvl="1"><w:numFmt w:val="bullet"/><w:lvlText w:val=""/><w:rPr><w:rFonts w:ascii="Wingdings"/></w:rPr></w:lvl></w:abstractNum>'
        '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1)"/></w:lvl>'
        '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1.%2."/></w:lvl></w:abstractNum>'
        '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num><w:num w:numId="3"><w:abstractNumId w:val="1"/></w:num>'
        '<w:num w:numId="4"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="5"/></w:lvlOverride></w:num>')
np_ = lambda t, nid, lv=0: para(run(t), f'<w:numPr><w:ilvl w:val="{lv}"/><w:numId w:val="{nid}"/></w:numPr>')  # noqa: E731
d, _, w = imp(np_("가", 1) + np_("나", 1, 1) + np_("하나", 2) + np_("둘", 2, 1) + para(run("끊김")) + np_("셋", 3) + np_("넷", 4), numbering=NUMX)
ls_ = [b.get("list") for b in d["blocks"] if b.get("list")]
check("Word 글머리 - Symbol  → 기본(•) · Wingdings Ø → ➢", ls_[0] == {"kind": "bullet", "level": 0} and ls_[1].get("bullet") == "➢", ls_[:2])
check("다단계 정의 → multi · 같은 정의 다른 numId(덮어쓰기 없음) → cont · 덮어쓰기 → 새로 + 시작 5",
      ls_[2].get("multi") and ls_[4].get("cont") is True and ls_[5].get("start") == 5 and ls_[5].get("restart") is True, ls_)
mk = P.list_markers(d["blocks"])
check("Word 번호 머리 기호", [mk[b["id"]] for b in d["blocks"] if b.get("list")][2:] == ["1.", "1.1.", "2.", "5."], mk)

d, _, _ = imp(para(run("x")), sect='<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:titlePg/></w:sectPr>')
check("첫 쪽 다르게(titlePg) → page.first(참조가 없으면 빈 머리말)", isinstance(d["page"].get("first"), dict) and d["page"]["first"]["header"]["blocks"] == [], d["page"].get("first"))

# 10 · 11. 쪽 번호 꼴 · 시작 번호 · n / N · 머리말 자리 표시 · 첫 쪽 / 짝수 쪽 머리말
HP = lambda i, t, al=None: {"id": i, "type": "p", "runs": [{"t": t}], **({"align": al} if al else {})}  # noqa: E731
pg = {"header": {"blocks": [HP("h1", "{title} · {date}")]}, "footer": {"blocks": [HP("f1", "{page}쪽 / 전체 {pages}쪽", "right")]},
      "number": {"show": True, "pos": "footer-center", "fmt": "upperRoman", "start": 3, "total": True},
      "first": {"header": {"blocks": []}, "footer": {"blocks": [HP("ff1", "표지")]}, "number": False},
      "even": {"header": {"blocks": [HP("eh1", "짝수 쪽 {page}")]}, "footer": {"blocks": []}}}
doc, data = build([HP("b1", "본문")], page=pg)
doc["title"] = "보고서"
data = X.build(doc)
check("머리말 갈래 · 쪽 번호 필드 검사 통과", P.validate(doc) is None, P.validate(doc))
z = zipfile.ZipFile(io.BytesIO(data))
dx = part(data, "word/document.xml")
check("sectPr - 갈래 참조 · pgNumType(꼴 · 시작) · titlePg", 'w:type="first"' in dx and 'w:type="even"' in dx and '<w:pgNumType w:fmt="upperRoman" w:start="3"/>' in dx and "<w:titlePg/>" in dx, dx[-900:])
check("settings - evenAndOddHeaders", "<w:evenAndOddHeaders/>" in part(data, "word/settings.xml"))
hx = "".join(part(data, n) for n in z.namelist() if n.startswith("word/header") or n.startswith("word/footer"))
check("자리 표시 → 필드(TITLE · DATE · PAGE · NUMPAGES) · n / N 쪽 번호", " TITLE " in hx and 'DATE \\@ "yyyy-MM-dd"' in hx and hx.count(" NUMPAGES ") >= 2 and "보고서" in hx, hx[:600])
check("첫 쪽 꼬리말에는 쪽 번호를 넣지 않는다(number false)", sum(1 for n in z.namelist() if n.startswith("word/footer")) == 3)
d2, _, w2 = back(data)
p2 = d2["page"]
check("왕복 - 쪽 번호(꼴 · 시작 · n / N)", p2.get("number") == {"show": True, "pos": "footer-center", "total": True, "fmt": "upperRoman", "start": 3}, p2.get("number"))
check("왕복 - 머리말 자리 표시", P.runs_text(p2["header"]["blocks"][0]["runs"]) == "{title} · {date}" and P.runs_text(p2["footer"]["blocks"][0]["runs"]) == "{page}쪽 / 전체 {pages}쪽", (p2["header"], p2["footer"]))
check("왕복 - 첫 쪽 · 짝수 쪽 머리말", P.runs_text(p2["first"]["footer"]["blocks"][0]["runs"]) == "표지" and p2["first"]["header"]["blocks"] == [] and "number" not in p2["first"]
      and P.runs_text(p2["even"]["header"]["blocks"][0]["runs"]) == "짝수 쪽 {page}", (p2.get("first"), p2.get("even")))
check("쪽 번호 글 - page_label", [P.page_label(4, f) for f in (None, "lowerRoman", "upperRoman", "lowerLetter", "upperLetter", "dash")] == ["4", "iv", "IV", "d", "D", "- 4 -"])
for bad in ({"number": {"show": True, "pos": "footer-center", "fmt": "x"}}, {"first": {"header": 1}}, {"even": {"number": True}}):
    e = P.validate(P.normalize({**P.new_page("v", "v"), "page": {**P.DEFAULT_PAGE, **bad}}))
    check(f"쪽 설정 검사 - 틀린 값 거절 {list(bad)}", e is not None, e)
_, plain = build([HP("b1", "본문")], page={"footer": {"blocks": [HP("f1", "꼬리")]}, "number": {"show": True, "pos": "footer-right"}})
check("갈래 · 꼴이 없으면 전과 같은 글(footer1 · default · pgNumType/titlePg 없음)", "word/footer1.xml" in zipfile.ZipFile(io.BytesIO(plain)).namelist() and "pgNumType" not in part(plain, "word/document.xml")
      and "titlePg" not in part(plain, "word/document.xml") and "evenAndOdd" not in part(plain, "word/settings.xml"))

# 12. 자동 목차 - 모형 검사 · 항목 · export(sdt + TOC 필드 + 결과 문단 + _Toc 책갈피 + PAGEREF + 스타일 + updateFields) · import 왕복 · Word 목차 가져오기
H_ = lambda i, lv, t: {"id": i, "type": "p", "style": f"h{lv}", "runs": [{"t": t}]}  # noqa: E731
TB = [{"id": "toc", "type": "toc", "levels": 2}, H_("s1", 1, "서론"), {"id": "p1", "type": "p", "runs": [{"t": "본문"}]}, H_("s2", 2, "배경 & 목적"), H_("s3", 3, "세부")]
doc, data = build(TB)
check("목차 검사 통과 · 항목(수준 2 까지)", P.validate(doc) is None and P.toc_entries(doc, 2) == [("s1", 1, "서론"), ("s2", 2, "배경 & 목적")], (P.validate(doc), P.toc_entries(doc, 2)))
for bad in ({"levels": 7}, {"title": 3}):
    e = P.validate(P.normalize({**P.new_page("v", "v"), "blocks": [{"id": "z", "type": "toc", **bad}]}))
    check(f"목차 검사 - 틀린 값 거절 {bad}", e is not None, e)
e = P.validate(P.normalize({**P.new_page("v", "v"), "blocks": [{"id": "t", "type": "table", "cols": [1], "rows": [{"id": "r", "cells": [{"id": "c", "blocks": [{"id": "z", "type": "toc"}]}]}]}]}))
check("목차 검사 - 표 칸 안은 거절", e is not None and "본문 맨 위" in e, e)
dx = part(data, "word/document.xml")
check("export - 목차 콘텐츠 컨트롤 · TOC \\o 1-2 · 제목 '목차'", '<w:docPartGallery w:val="Table of Contents"/>' in dx and 'TOC \\o "1-2" \\h \\z \\u' in dx and '<w:pStyle w:val="TOCHeading"/>' in dx and ">목차<" in dx, dx[:1200])
check("export - 결과 문단(TOC1 · TOC2 · 점선 오른쪽 탭 · 링크 · PAGEREF) · 수준 3 은 빼고", '<w:pStyle w:val="TOC1"/>' in dx and '<w:pStyle w:val="TOC2"/>' in dx and '<w:pStyle w:val="TOC3"/>' not in dx
      and 'w:leader="dot"' in dx and '<w:hyperlink w:anchor="_Toc100000001"' in dx and "PAGEREF _Toc100000002 \\h" in dx and "배경 &amp; 목적" in dx, dx)
check("export - 제목에 _Toc 책갈피(수준 2 까지)", '<w:bookmarkStart w:id="100000" w:name="_Toc100000001"/>' in dx and '<w:bookmarkEnd w:id="100001"/>' in dx and "_Toc100000003" not in dx, dx)
check("export - 필드 끝은 마지막 항목 문단에 · begin/end 짝", dx.count('w:fldCharType="begin"') == dx.count('w:fldCharType="end"') and "<w:p><w:r><w:fldChar w:fldCharType=\"end\"/></w:r></w:p>" not in dx)
sx = part(data, "word/styles.xml")
check("export - 스타일 TOC Heading(개요 9) · toc 1~6", 'w:styleId="TOCHeading"' in sx and '<w:outlineLvl w:val="9"/>' in sx and 'w:styleId="TOC6"' in sx and '<w:name w:val="toc 1"/>' in sx)
check("export - 쪽 번호를 모르면 updateFields", '<w:updateFields w:val="true"/>' in part(data, "word/settings.xml"))
full = X.build(doc, toc_pages={"s1": "1", "s2": "2"})
check("export - 쪽 번호(toc_pages)가 다 있으면 결과로 채우고 updateFields 없음", "updateFields" not in part(full, "word/settings.xml") and '<w:t xml:space="preserve">2</w:t>' in part(full, "word/document.xml"))
part_ = X.build(doc, toc_pages={"s1": "1"})
check("export - 쪽 번호를 일부만 받으면 받은 것만 채우고 updateFields(Word 가 다시 셈)", "updateFields" in part(part_, "word/settings.xml")
      and re.search(r'PAGEREF _Toc100000001 \\h </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t xml:space="preserve">1</w:t>', part(part_, "word/document.xml")) is not None
      and re.search(r'PAGEREF _Toc100000002 \\h </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t xml:space="preserve"></w:t>', part(part_, "word/document.xml")) is not None)
full2 = X.build(doc, toc_pages={"s1": "iii", "s2": "- 4 -", "s3": "9"})
check("export - 다 받으면(남는 id 는 무시) 꼴 그대로 · updateFields 없음", "updateFields" not in part(full2, "word/settings.xml") and ">- 4 -</w:t>" in part(full2, "word/document.xml") and ">iii</w:t>" in part(full2, "word/document.xml"))
check("export - PDF 용(update_fields=False)은 updateFields 없음", "updateFields" not in part(X.build(doc, update_fields=False), "word/settings.xml"))
_, plain = build([H_("s1", 1, "서론")])
check("목차가 없으면 전과 같은 글(책갈피 · TOC 스타일 · updateFields 없음)", "bookmarkStart" not in part(plain, "word/document.xml") and "TOCHeading" not in part(plain, "word/styles.xml") and "updateFields" not in part(plain, "word/settings.xml"))
d2, _, w2 = back(data)
check("왕복 - toc 블록(수준 2 · 제목 기본) · 결과 문단은 버림 · 제목 문단은 그대로", [(b["type"], b.get("levels"), b.get("title")) for b in d2["blocks"][:1]] == [("toc", 2, None)]
      and [P.runs_text(b.get("runs")) for b in d2["blocks"] if b["type"] == "p"][:4] == ["서론", "본문", "배경 & 목적", "세부"], d2["blocks"])
check("왕복 - _Toc 책갈피 · 목차 링크는 경고하지 않는다", not any("책갈피" in x or "문서 안 링크" in x for x in w2), w2)
doc3, data3 = build([{"id": "toc", "type": "toc", "title": ""}, H_("s1", 1, "하나")])
check("왕복 - 제목 없음(title \"\")", back(data3)[0]["blocks"][0] == {"id": back(data3)[0]["blocks"][0]["id"], "type": "toc", "title": ""}, back(data3)[0]["blocks"][0])
doc4, data4 = build([{"id": "toc", "type": "toc", "title": "차례", "levels": 4}, H_("s1", 1, "하나")])
check("왕복 - 제목 글 · 수준 4", {k: back(data4)[0]["blocks"][0].get(k) for k in ("type", "title", "levels")} == {"type": "toc", "title": "차례", "levels": 4}, back(data4)[0]["blocks"][0])
# Word 가 만든 목차 - 콘텐츠 컨트롤 없는 TOC 필드 구간(문단 셋에 걸침) → toc 블록 하나(제목 없음) · 결과 글은 버린다
d, _, w = imp(para(f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-4" \\h \\z \\u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                   + '<w:hyperlink w:anchor="_Toc1">' + run("1. 서론") + fld("PAGEREF _Toc1 \\h", run("1")) + '</w:hyperlink>')
              + para('<w:hyperlink w:anchor="_Toc2">' + run("2. 본론") + fld("PAGEREF _Toc2 \\h", run("3")) + '</w:hyperlink>')
              + para('<w:r><w:fldChar w:fldCharType="end"/></w:r>') + para('<w:bookmarkStart w:id="0" w:name="_Toc1"/>' + run("본문 시작") + '<w:bookmarkEnd w:id="0"/>'))
check("Word TOC 필드 구간 → toc 블록(수준 4 · 제목 없음) · 결과 문단 버림", [(b["type"], b.get("levels"), b.get("title")) for b in d["blocks"]][:2] == [("toc", 4, ""), ("p", None, None)]
      and texts(d) == ["본문 시작"] and not any("책갈피" in x for x in w), (d["blocks"], w))

# 목차 블록의 병합(한 쪽은 수준 · 다른 쪽은 제목) · 변경 비교 이름
import deckmerge as DM  # noqa: E402
base = P.new_page("m", "m", {"blocks": [{"id": "toc", "type": "toc"}, H_("s1", 1, "하나")]})
ours, theirs = __import__("copy").deepcopy(base), __import__("copy").deepcopy(base)
ours["blocks"][0]["levels"] = 2
theirs["blocks"][0]["title"] = "차례"
mg, cf = DM.merge3(base, ours, theirs)
check("병합 - 목차 수준 · 제목을 따로 고치면 둘 다", mg["blocks"][0] == {"id": "toc", "type": "toc", "levels": 2, "title": "차례"} and not cf, (mg["blocks"][0], cf))

# ================================================================ Word 충실도 3-1 - 책갈피 · 문서 안 링크 · 상호 참조(REF · PAGEREF) · 캡션 번호(SEQ)
O = P.OBJ
XB = [H_("h1", 1, "서론"), {"id": "c1", "type": "p", "style": "caption", "bm": "구조도", "runs": [{"t": "그림 "}, {"t": O, "seq": "그림"}, {"t": " 구조"}]},
      {"id": "r1", "type": "p", "runs": [{"t": "보라", "link": "#구조도"}, {"t": " "}, {"t": O, "ref": {"to": "구조도"}, "b": True}, {"t": " · "}, {"t": O, "ref": {"to": "h1", "show": "page"}},
                                        {"t": " · "}, {"t": "제목", "link": "#h1"}, {"t": " 그림 "}, {"t": O, "seq": "그림"}]}]
check("검사 - 책갈피 · 상호 참조 · 캡션 번호 통과", P.validate(P.new_page("v", "v", {"blocks": XB})) is None, P.validate(P.new_page("v", "v", {"blocks": XB})))
for bad, why in (({"id": "z", "type": "p", "bm": "1a", "runs": []}, "책갈피 이름(숫자로 시작)"), ({"id": "z", "type": "p", "runs": [{"t": O, "ref": {"to": "a", "show": "x"}}]}, "ref show"),
                 ({"id": "z", "type": "p", "runs": [{"t": "가", "ref": {"to": "a"}}]}, "ref 글은 OBJ"), ({"id": "z", "type": "p", "runs": [{"t": O, "seq": "1"}]}, "seq 이름")):
    check(f"검사 - 틀린 것 막음: {why}", P.validate({**P.new_page("v", "v"), "blocks": [bad]}) is not None)
check("link_targets - bm 문단 + 블록 id 로 가리킨 제목(_Ref_)", P.link_targets(P.new_page("v", "v", {"blocks": XB})) == {"c1": "구조도", "h1": "_Ref_h1"})
doc, data = build(XB)
dx = part(data, "word/document.xml")
check("export - 책갈피(bm · 제목은 _Ref_ 이름)", '<w:bookmarkStart w:id="200000" w:name="구조도"/>' in dx and 'w:name="_Ref_h1"' in dx and '<w:bookmarkEnd w:id="200001"/>' in dx, dx)
check("export - 문서 안 링크 = hyperlink w:anchor", '<w:hyperlink w:anchor="구조도" w:history="1">' in dx and '<w:hyperlink w:anchor="_Ref_h1" w:history="1">' in dx)
check("export - REF 필드(결과 = 대상 글 · 캡션 번호는 번호로 · 서식)", " REF 구조도 \\h " in dx and "<w:b/><w:bCs/></w:rPr><w:t xml:space=\"preserve\">그림 1 구조</w:t>" in dx, dx)
check("export - PAGEREF 필드(결과 모름 = 빈 글) · SEQ 필드(번호)", " PAGEREF _Ref_h1 \\h " in dx and " SEQ 그림 \\* ARABIC " in dx and '<w:t xml:space="preserve">2</w:t>' in dx, dx)
check("export - 쪽 번호 참조 값을 모르면 updateFields · 알면 없음", "updateFields" in part(data, "word/settings.xml") and "updateFields" not in part(X.build(doc, toc_pages={"h1": "3"}), "word/settings.xml"))
check("export - 넘겨받은 쪽 번호가 PAGEREF 결과로", '<w:t xml:space="preserve">3</w:t>' in part(X.build(doc, toc_pages={"h1": "3"}), "word/document.xml"))
_, plain = build([{"id": "q", "type": "p", "runs": [{"t": "보통", "link": "https://x.y"}]}])
check("책갈피 · 참조가 없으면 전과 같은 글(bookmarkStart 없음)", "bookmarkStart" not in part(plain, "word/document.xml") and "r:id=" in part(plain, "word/document.xml"))
r, _, w = back(data)
rb = {b["id"]: b for b in r["blocks"]}
bl = [b for b in r["blocks"] if b.get("type") == "p"]
check("왕복 - 책갈피(bm) · 숨은 _Ref_ 책갈피도 가리키는 것이라 살림", [b.get("bm") for b in bl] == ["_Ref_h1", "구조도", None], [b.get("bm") for b in bl])
rr = [x for x in bl[2]["runs"]]
check("왕복 - 문서 안 링크 · REF(굵게) · PAGEREF · SEQ = 필드 조각", [x.get("link") for x in rr if x.get("link")] == ["#구조도", "#_Ref_h1"] and {"t": O, "b": True, "ref": {"to": "구조도"}} in rr
      and {"t": O, "ref": {"to": "_Ref_h1", "show": "page"}} in rr and {"t": O, "seq": "그림"} in rr and bl[1]["runs"][1] == {"t": O, "seq": "그림"}, rr)
check("왕복 - 책갈피 · 링크 · 상호 참조 경고 없음", not any("책갈피" in x or "링크" in x or "상호 참조" in x for x in w), w)
check("왕복 - 참조 값이 같다(글)", P.block_text(r, P.ref_target(r, "구조도")) == "그림 1 구조")
# Word 가 만든 꼴 - fldSimple REF · 숨은 _Ref 책갈피 · 가리키지 않는 _ 책갈피는 버림 · 번호 참조(\r)는 글 · 없는 책갈피 REF 는 글 + 경고 · 필드 꼴 HYPERLINK \l
d, _, w = imp(para('<w:bookmarkStart w:id="1" w:name="_Ref555"/>' + run("표 ") + fld("SEQ 표 \\* ARABIC", run("1")) + '<w:bookmarkEnd w:id="1"/><w:bookmarkStart w:id="2" w:name="_Hidden9"/><w:bookmarkEnd w:id="2"/>')
              + para(run("앞 ") + '<w:fldSimple w:instr=" REF _Ref555 \\h "><w:r><w:t>표 1</w:t></w:r></w:fldSimple>' + run(" · ") + fld("REF _Ref555 \\r \\h", run("3.2"))
                     + run(" · ") + fld("REF 없음 \\h", run("옛 값")) + run(" · ") + fld('HYPERLINK \\l "_Ref555"', run("가기"))))
ps = [b for b in d["blocks"] if b["type"] == "p"]
check("Word 꼴 - 숨은 _Ref 책갈피(가리킴) 살림 · 가리키지 않는 _ 책갈피 버림", ps[0].get("bm") == "_Ref555" and ps[0]["runs"] == [{"t": "표 "}, {"t": O, "seq": "표"}], ps[0])
check("Word 꼴 - fldSimple REF → 필드 · \\r 번호 참조 · 없는 책갈피는 결과 글 · HYPERLINK \\l → 링크", ps[1]["runs"] == [{"t": "앞 "}, {"t": O, "ref": {"to": "_Ref555"}}, {"t": " · 3.2 · 옛 값 · "}, {"t": "가기", "link": "#_Ref555"}], ps[1]["runs"])
check("Word 꼴 - 결과 글로 옮긴 상호 참조 경고(2곳)", any("상호 참조 2곳" in x for x in w), w)
d, _, w = imp(para(run("가") + '<w:bookmarkStart w:id="1" w:name="장1"/><w:bookmarkEnd w:id="1"/>'), )
check("사람이 단 책갈피(가리키는 것 없어도) 살림 · 경고 없음", d["blocks"][0].get("bm") == "장1" and not any("책갈피" in x for x in w), (d["blocks"], w))
check("변경 비교 이름 - 책갈피", '"bm": "책갈피"' in (Path(__file__).resolve().parents[1] / "deckdiff.py").read_text(encoding="utf-8"))

# ================================================================ Word 충실도 3-3 - 쪽 배경색 · 쪽 테두리 · 줄 번호
PG3 = {"bg": "#fdf6e3", "border": {"w": 1.5, "c": "#1f4e79", "dash": "double", "space": 20}, "lineNum": {"by": 5, "start": 3, "restart": "continuous", "dist": 4}}
check("검사 - 쪽 배경 · 테두리 · 줄 번호 통과", P.validate(P.new_page("v", "v", {"page": PG3})) is None, P.validate(P.new_page("v", "v", {"page": PG3})))
for bad, why in (({"bg": "red"}, "bg #RRGGBB"), ({"border": {"w": 9, "c": "#000000"}}, "테두리 굵기"), ({"border": {"w": 1, "c": "#000000", "dash": "wave"}}, "테두리 모양"),
                 ({"border": {"w": 1, "c": "#000000", "from": "page"}}, "from 은 text 만"), ({"lineNum": {"by": 0}}, "줄 번호 by"), ({"lineNum": {"by": 1, "restart": "page"}}, "줄 번호 restart")):
    check(f"검사 - 틀린 것 막음: {why}", P.validate(P.new_page("v", "v", {"page": bad})) is not None)
doc, data = build([{"id": "a", "type": "p", "runs": [{"t": "가"}]}], page=PG3)
dx, sx = part(data, "word/document.xml"), part(data, "word/settings.xml")
check("export - w:background(본문 앞) · displayBackgroundShape(settings 맨 앞)", '<w:background w:color="FDF6E3"/><w:body>' in dx and "<w:displayBackgroundShape/><w:defaultTabStop" in sx, (dx[:400], sx[:300]))
check("export - pgBorders(쪽 가장자리 · 네 변 · 이중 · 1.5pt=12 · 색 · 24 대신 20) · pgMar 뒤", '<w:gutter="0"/>' not in dx and 'w:gutter="0"/><w:pgBorders w:offsetFrom="page"><w:top w:val="double" w:sz="12" w:space="20" w:color="1F4E79"/>' in dx and dx.count('w:val="double" w:sz="12"') == 4, dx[-700:])
check("export - lnNumType(5줄마다 · 시작 3 = start 2 · 4mm · 이어서) · pgBorders 뒤", '</w:pgBorders><w:lnNumType w:countBy="5" w:start="2" w:distance="227" w:restart="continuous"/>' in dx, dx[-400:])
_, plain = build([{"id": "a", "type": "p", "runs": [{"t": "가"}]}])
check("쪽 배경 · 테두리 · 줄 번호가 없으면 전과 같은 글", all(x not in part(plain, "word/document.xml") + part(plain, "word/settings.xml") for x in ("background", "pgBorders", "lnNumType", "displayBackgroundShape")))
r, _, w = back(data)
check("왕복 - 쪽 배경 · 테두리 · 줄 번호 같은 값", {k: r["page"].get(k) for k in ("bg", "border", "lineNum")} == PG3, ({k: r["page"].get(k) for k in ("bg", "border", "lineNum")}, w))
check("왕복 - 경고는 줄 번호(화면에 안 그림)만", [x for x in w if "쪽 테두리" in x or "배경" in x] == [] and any("줄 번호" in x for x in w), w)
_, d2 = build([{"id": "a", "type": "p", "runs": [{"t": "가"}]}], page={"border": {"w": 0.5, "c": "#000000", "space": 4, "from": "text"}})
check("export - 본문에서 재는 테두리(offsetFrom text)", '<w:pgBorders w:offsetFrom="text"><w:top w:val="single" w:sz="4" w:space="4" w:color="000000"/>' in part(d2, "word/document.xml") and back(d2)[0]["page"]["border"] == {"w": 0.5, "c": "#000000", "space": 4, "from": "text"})

# ================================================================ Word 충실도 3-4 - 표: 행 나눔(cantSplit) · 표 스타일 조건부 서식 굽기 · 네 변 칸 여백 · 칸 글 방향
TB4 = [{"id": "t", "type": "table", "cols": [50, 50], "rows": [
    {"id": "r1", "cantSplit": True, "cells": [{"id": "c1", "pads": {"t": 1, "r": 2, "b": 3, "l": 4}, "blocks": [{"id": "p1", "type": "p", "runs": [{"t": "가"}]}]},
                                               {"id": "c2", "dir": "vert", "blocks": [{"id": "p2", "type": "p", "runs": [{"t": "세로"}]}]}]},
    {"id": "r2", "cells": [{"id": "c3", "blocks": [{"id": "p3", "type": "p", "runs": [{"t": "다"}]}]}, {"id": "c4", "blocks": [{"id": "p4", "type": "p", "runs": [{"t": "라"}]}]}]}]}]
check("검사 - cantSplit · pads · dir 통과", P.validate(P.new_page("v", "v", {"blocks": TB4})) is None, P.validate(P.new_page("v", "v", {"blocks": TB4})))
for path, val, why in ((("rows", 0, "cantSplit"), False, "cantSplit false"), (("rows", 0, "cells", 0, "pads"), {"t": 1}, "pads 네 변"), (("rows", 0, "cells", 1, "dir"), "up", "dir")):
    bb = __import__("copy").deepcopy(TB4)
    o = bb[0]
    for k in path[:-1]:
        o = o[k]
    o[path[-1]] = val
    check(f"검사 - 틀린 것 막음: {why}", P.validate(P.new_page("v", "v", {"blocks": bb})) is not None)
doc, data = build(TB4)
dx = part(data, "word/document.xml")
check("export - cantSplit(trPr 맨 앞) · 없는 행은 없음", "<w:trPr><w:cantSplit/></w:trPr>" in dx and dx.count("cantSplit") == 1, dx)
check("export - 네 변 칸 여백 tcMar(위 왼쪽 아래 오른쪽 차례) · 세로 textDirection tbRl", '<w:tcMar><w:top w:w="57" w:type="dxa"/><w:left w:w="227" w:type="dxa"/><w:bottom w:w="170" w:type="dxa"/><w:right w:w="113" w:type="dxa"/></w:tcMar>' in dx
      and '<w:textDirection w:val="tbRl"/>' in dx, dx)
r, _, w = back(data)
rt = r["blocks"][0]
check("왕복 - cantSplit · pads · dir 같은 값", rt["rows"][0].get("cantSplit") is True and "cantSplit" not in rt["rows"][1] and rt["rows"][0]["cells"][0].get("pads") == {"t": 1.0, "r": 2.0, "b": 3.0, "l": 4.0}
      and rt["rows"][0]["cells"][1].get("dir") == "vert", rt["rows"])
_, plain = build([{"id": "t", "type": "table", "cols": [100], "rows": [{"id": "r", "cells": [{"id": "c", "pad": 2, "blocks": []}]}]}])
check("cantSplit · pads · dir 가 없으면 전과 같은 글", all(x not in part(plain, "word/document.xml") for x in ("cantSplit", "textDirection")) and part(plain, "word/document.xml").count('w:w="113" w:type="dxa"') == 4)
# 표 스타일 조건부 서식 → 칸 값(tblLook 이 켠 것만 · 겹침 차례 · 칸 제 채움 · 글 조각 제 서식이 먼저)
TS = ('<w:style w:type="table" w:styleId="GT4"><w:name w:val="Grid Table 4 Accent 1"/><w:tcPr><w:shd w:val="clear" w:fill="FAFAFA"/></w:tcPr>'
      '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/><w:color w:val="FFFFFF"/></w:rPr><w:tcPr><w:shd w:val="clear" w:fill="4472C4"/></w:tcPr></w:tblStylePr>'
      '<w:tblStylePr w:type="lastRow"><w:rPr><w:i/></w:rPr></w:tblStylePr>'
      '<w:tblStylePr w:type="firstCol"><w:rPr><w:b/></w:rPr></w:tblStylePr>'
      '<w:tblStylePr w:type="band1Horz"><w:tcPr><w:shd w:val="clear" w:fill="D9E2F3"/></w:tcPr></w:tblStylePr>'
      '<w:tblStylePr w:type="band2Vert"><w:tcPr><w:shd w:val="clear" w:fill="EEEEEE"/></w:tcPr><w:rPr><w:rFonts w:ascii="Arial"/></w:rPr></w:tblStylePr></w:style>')
tc = lambda t, extra="": f'<w:tc><w:tcPr><w:tcW w:w="2000" w:type="dxa"/>{extra}</w:tcPr>{para(run(t))}</w:tc>'  # noqa: E731
def tbl(look, rows):
    return (f'<w:tbl><w:tblPr><w:tblStyle w:val="GT4"/>{look}</w:tblPr><w:tblGrid><w:gridCol w:w="2000"/><w:gridCol w:w="2000"/></w:tblGrid>'
            + "".join("<w:tr>" + "".join(rw) + "</w:tr>" for rw in rows) + "</w:tbl>")
d, _, w = imp(tbl('<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>',
                  [[tc("머리"), tc("머리2")], [tc("가"), tc("나", '<w:shd w:val="clear" w:fill="FFFF00"/>')], [tc("다"), tc("라")], [tc("마"), tc("바")]]), styles=TS)
R = d["blocks"][0]["rows"]
cell = lambda i, j: (R[i]["cells"][j].get("fill"), R[i]["cells"][j]["blocks"][0]["runs"])  # noqa: E731
check("표 스타일 - 첫 행 = 채움 + 흰 굵은 글(모서리 · 첫 열 굵게 겹침)", cell(0, 0) == ("#4472c4", [{"t": "머리", "b": True, "c": "#ffffff"}]) and cell(0, 1) == ("#4472c4", [{"t": "머리2", "b": True, "c": "#ffffff"}]), (cell(0, 0), cell(0, 1)))
check("표 스타일 - 가로 줄무늬(머리 행 뺀 홀수 행) · 칸 제 채움이 먼저 · 첫 열 굵게", cell(1, 0) == ("#d9e2f3", [{"t": "가", "b": True}]) and cell(1, 1) == ("#ffff00", [{"t": "나"}]) and cell(2, 1) == ("#fafafa", [{"t": "라"}]), (cell(1, 0), cell(1, 1), cell(2, 1)))
check("표 스타일 - 켜지 않은 마지막 행 · 세로 줄무늬는 굽지 않음 · 경고 없음(rFonts 는 세로 줄무늬라 셈)", cell(3, 1) == ("#d9e2f3", [{"t": "바"}]) and any("조건부 서식" in x and "1곳" in x for x in w), (cell(3, 1), w))
d, _, w = imp(tbl('<w:tblLook w:firstRow="0" w:lastRow="1" w:firstColumn="0" w:noHBand="1" w:noVBand="1"/>', [[tc("가"), tc("나")], [tc("다"), tc("라")]]), styles=TS)
R = d["blocks"][0]["rows"]
check("표 스타일 - tblLook 속성(첫 행 끔 · 마지막 행 켬 · 줄무늬 끔) → 마지막 행 기울임 · 나머지 표 전체 채움", cell(0, 0) == ("#fafafa", [{"t": "가"}]) and cell(1, 1) == ("#fafafa", [{"t": "라", "i": True}]), (cell(0, 0), cell(1, 1)))
d, _, w = imp(tbl("", [[tc("가", '<w:textDirection w:val="btLr"/><w:tcMar><w:top w:w="57" w:type="dxa"/><w:start w:w="113" w:type="dxa"/></w:tcMar>'), tc("나")]]), styles=TS)
c0 = d["blocks"][0]["rows"][0]["cells"][0]
check("칸 글 방향 btLr → 세로 + 경고 · 일부 변만 적은 칸 여백 → pads(나머지 0)", c0.get("dir") == "vert" and c0.get("pads") == {"t": 1.0, "r": 0, "b": 0, "l": 2.0} and any("아래에서 위로" in x for x in w), (c0, w))
check("tblLook 없음 = Word 기본(첫 행 · 첫 열)", cell(0, 0)[0] == "#4472c4" if False else d["blocks"][0]["rows"][0]["cells"][1].get("fill") == "#4472c4", d["blocks"][0]["rows"][0]["cells"])

# ================================================================ Word 충실도 3-6 - 각주 · 미주 글의 서식(fnr · enr)
FR = [{"t": "굵은", "b": True}, {"t": " 글 "}, {"t": "기울임", "i": True}, {"t": " "}, {"t": "링크", "link": "https://example.com/a", "u": True}, {"t": " · "}, {"t": "안", "link": "#h1"}]
FT = "".join(x["t"] for x in FR)
NB = [H_("h1", 1, "서론"), {"id": "p", "type": "p", "runs": [{"t": "본문", "fn": FT, "fnr": FR}, {"t": " 둘", "en": "미주 굵게", "enr": [{"t": "미주 "}, {"t": "굵게", "b": True}]}]}]
check("검사 - fnr · enr 통과 · 글이 다르면 막음", P.validate(P.new_page("v", "v", {"blocks": NB})) is None
      and P.validate({**P.new_page("v", "v"), "blocks": [{"id": "z", "type": "p", "runs": [{"t": "가", "fn": "x", "fnr": [{"t": "y"}]}]}]}) is not None)
check("정규화 - 글이 다른 fnr 은 뗀다(nexa-text 와 같다)", P.norm_runs([{"t": "가", "fn": "다른", "fnr": FR}]) == [{"t": "가", "fn": "다른"}] and P.norm_runs([{"t": "가", "fn": FT, "fnr": FR}])[0]["fnr"] == FR)
doc, data = build(NB)
fx, ex = part(data, "word/footnotes.xml"), part(data, "word/endnotes.xml")
check("export - 각주 글 서식(굵게 · 기울임 · 밖 링크 · 문서 안 링크)", '<w:r><w:rPr><w:b/><w:bCs/></w:rPr><w:t xml:space="preserve">굵은</w:t></w:r>' in fx and '<w:i/>' in fx
      and '<w:hyperlink r:id="rId1" w:history="1">' in fx and '<w:hyperlink w:anchor="_Ref_h1" w:history="1">' in fx, fx[-1200:])
check("export - 각주 부분 관계 파일(밖 링크) · 미주 굵게", 'Target="https://example.com/a" TargetMode="External"' in part(data, "word/_rels/footnotes.xml.rels") and "<w:b/>" in ex
      and "word/_rels/endnotes.xml.rels" not in zipfile.ZipFile(io.BytesIO(data)).namelist())
_, plain = build([{"id": "p", "type": "p", "runs": [{"t": "본문", "fn": "그냥 각주"}]}])
check("서식 없는 각주는 전과 같은 글", '<w:footnoteRef/></w:r><w:r><w:t xml:space="preserve"> </w:t></w:r><w:r><w:t xml:space="preserve">그냥 각주</w:t></w:r>' in part(plain, "word/footnotes.xml")
      and "footnotes.xml.rels" not in " ".join(zipfile.ZipFile(io.BytesIO(plain)).namelist()))
r, _, w = back(data)
rr = [x for x in r["blocks"][1]["runs"]]
fr_back = next(x for x in rr if x.get("fn"))
check("왕복 - 각주 글 · 서식 같은 값(밑줄 포함 · 문서 안 링크는 _Ref_ 책갈피 이름으로)", fr_back.get("fn") == FT and fr_back.get("fnr") == FR[:-1] + [{"t": "안", "link": "#_Ref_h1"}], fr_back)
check("왕복 - 미주 서식", next(x for x in rr if x.get("en")).get("enr") == [{"t": "미주 "}, {"t": "굵게", "b": True}], rr)
_, plain_b = build([{"id": "p", "type": "p", "runs": [{"t": "본문", "fn": "그냥 각주"}]}])
check("왕복 - 서식 없는 각주는 fnr 없음", "fnr" not in back(plain_b)[0]["blocks"][0]["runs"][0], back(plain_b)[0]["blocks"][0]["runs"])

# ================================================================ 실제 Word 대조 결함(feat/page-word-fix)
# D1 · D3 · D4 - 스타일: 문서 제목은 개요 수준을 물려받지 않음 · 기본 스타일 이름 Normal + 별칭 · 제목 pPr 차례(keepNext → spacing → outlineLvl)
_, sd = build([{"id": "t", "type": "p", "style": "title", "runs": [{"t": "문서 제목"}]}, H_("h1", 1, "개요")],
              styles={**P.DEFAULT_STYLES, "big": {"name": "큰 제목", "based": "h2", "size": 30}, "note": {"name": "노트", "based": "body"}})
sx = part(sd, "word/styles.xml")
stl = lambda sid: re.search(r'<w:style [^>]*w:styleId="' + sid + r'">.*?</w:style>', sx).group(0)  # noqa: E731
check("D1 - Title 은 개요 수준 9(본문) · 0 아님", '<w:outlineLvl w:val="9"/>' in stl("Title") and 'w:val="0"' not in stl("Title"), stl("Title"))
check("D1 - 제목을 바탕으로 한 사용자 스타일도 9 · Quote · Caption · 본문 바탕 스타일은 개요 수준 없음", '<w:outlineLvl w:val="9"/>' in stl("big") and all("outlineLvl" not in stl(x) for x in ("Quote", "Caption", "note", "Normal")), stl("big"))
check("D3 - 기본 스타일 이름 Normal + 별칭 본문", '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:aliases w:val="본문"/>' in sx, stl("Normal")[:200])
h1x = stl("Heading1")
check("D4 - 제목 pPr 차례 keepNext → spacing → outlineLvl", re.search(r"<w:pPr><w:keepNext/><w:spacing [^>]*/><w:outlineLvl w:val=\"0\"/></w:pPr>", h1x) is not None, h1x)
r3, _, _ = back(sd)
check("D3 - 새 꼴(Normal + 별칭) · 제목 스타일 왕복(사용자 스타일 big 만 새로)", [b.get("style") for b in r3["blocks"]] == ["title", "h1"] and "Normal" not in r3["styles"] and "body" in r3["styles"], (list(r3["styles"]), [b.get("style") for b in r3["blocks"]]))
OLDN = '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="본문"/><w:rPr><w:sz w:val="21"/></w:rPr></w:style>'
d, _, _ = imp(para(run("옛 꼴 본문")), styles=OLDN)
check("D3 - 옛 꼴(이름 본문) Normal 도 기본 스타일로(사용자 스타일 아님)", "style" not in d["blocks"][0] and not any(k not in P.DEFAULT_STYLES for k in d["styles"]), (d["blocks"][0], list(d["styles"])))
# D2 - Word 상호 참조: 한 문단에 숨은 책갈피 둘(_Ref…654 = "그림 1"만 · _Ref…655 = 문단 전체) → 별칭 · REF 는 label · PAGEREF 는 그대로
W11 = (para('<w:bookmarkStart w:id="4" w:name="_Ref248730654"/><w:bookmarkStart w:id="5" w:name="_Ref248730655"/>' + run("그림 ")
            + '<w:fldSimple w:instr=" SEQ 그림 \\* ARABIC "><w:r><w:t>1</w:t></w:r></w:fldSimple><w:bookmarkEnd w:id="4"/>' + run(" 구조도") + '<w:bookmarkEnd w:id="5"/>', '<w:pStyle w:val="Caption"/>')
       + para(run("참조: ") + fld("REF _Ref248730654 \\h", run("그림 ") + run("1")) + run(" 를 보라 · 쪽 ") + fld("PAGEREF _Ref248730655 \\h", run("1"))
              + run(" · 전체 ") + fld("REF _Ref248730655 \\h", run("그림 1 구조도"))))
d, _, w = imp(W11, styles='<w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="caption"/></w:style>')
cap, rp = d["blocks"][0], d["blocks"][1]
refs = [x["ref"] for x in rp["runs"] if x.get("ref")]
check("D2 - 문단 전체 책갈피를 bm 으로 · 레이블 책갈피는 별칭", cap.get("bm") == "_Ref248730655", cap)
check("D2 - REF(그림 1만) → show label · PAGEREF · REF(전체) 는 같은 대상", refs == [{"to": "_Ref248730655", "show": "label"}, {"to": "_Ref248730655", "show": "page"}, {"to": "_Ref248730655"}], refs)
check("D2 - 레이블 값 = 그림 1 · 전체 값 = 그림 1 구조도 · 경고 없음", P.block_text(d, cap, None, True) == "그림 1" and P.block_text(d, cap) == "그림 1 구조도" and not any("상호 참조" in x or "책갈피" in x for x in w), w)
xd = X.build(d, toc_pages={cap["id"]: "1"})
dx = part(xd, "word/document.xml")
check("D2 - export 에 [참조 없음] 없음 · PAGEREF 대상 살아 있음 · 레이블은 따로 감싼 책갈피(첫 캡션 번호 뒤에서 닫음)", "참조 없음" not in dx and " PAGEREF _Ref248730655 \\h " in dx
      and re.search(r'<w:bookmarkStart w:id="(\d+)" w:name="_RefL_[^"]+"/>.*?SEQ 그림.*?<w:fldChar w:fldCharType="end"/></w:r><w:bookmarkEnd w:id="\1"/>', dx) is not None
      and re.search(r" REF _RefL_\S+ \\h .*?<w:t xml:space=\"preserve\">그림 1</w:t>", dx) is not None, dx[-2500:])
r2, _, w2 = back(xd)
refs2 = [x["ref"] for x in r2["blocks"][1]["runs"] if x.get("ref")]
check("D2 - 왕복 뒤에도 label · page · 글 참조가 같은 문단으로", refs2 == refs and r2["blocks"][0].get("bm") == "_Ref248730655", (refs2, r2["blocks"][0].get("bm"), w2))
d, _, w = imp(para('<w:bookmarkStart w:id="1" w:name="_Ref1"/><w:bookmarkStart w:id="2" w:name="_Ref2"/>' + run("앞 ") + '<w:bookmarkEnd w:id="2"/>' + run("뒤") + '<w:bookmarkEnd w:id="1"/>')
              + para(fld("REF _Ref2 \\h", run("앞")) + run(" ") + '<w:hyperlink w:anchor="_Ref2">' + run("가기") + "</w:hyperlink>"))
r_ = [x for x in d["blocks"][1]["runs"]]
check("D2 - 문단 일부만 감싼 책갈피(가리키지 않는 _Ref1 은 버림)의 글 참조 → 그 문단 bm · 문단 전체 글 + 경고", d["blocks"][0].get("bm") == "_Ref2" and r_[0].get("ref") == {"to": "_Ref2"} and r_[-1].get("link") == "#_Ref2" and any("상호 참조 1곳" in x for x in w), (r_, w))

# 레이블 참조 왕복 안정 - bm 없는 캡션(블록 id 로 가리킴) · bm 있는 캡션 · 레이블만 / 레이블 + 쪽 번호. export → import → export → import 의 1회째 = 2회째
def _rt_sum(doc, data):
    dx = part(data, "word/document.xml")
    return ([b.get("bm") for b in doc["blocks"]], [r["ref"] for b in doc["blocks"] for r in b.get("runs", []) if r.get("ref")],
            re.findall(r'<w:bookmark(?:Start|End)[^>]*/>|<w:instrText[^>]*>[^<]*</w:instrText>', dx))
for bm_, with_page in ((None, True), (None, False), ("구조도", True), ("구조도", False)):
    cap_ = {"id": "cap1", "type": "p", "style": "caption", "runs": [{"t": "그림 "}, {"t": O, "seq": "그림"}, {"t": " 구조도"}], **({"bm": bm_} if bm_ else {})}
    to_ = bm_ or "cap1"
    d0 = P.new_page("x", "x", {"blocks": [cap_, {"id": "r", "type": "p", "runs": [{"t": "보라 "}, {"t": O, "ref": {"to": to_, "show": "label"}}]
                                              + ([{"t": " 쪽 "}, {"t": O, "ref": {"to": to_, "show": "page"}}] if with_page else [])}]})
    x1 = X.build(d0)
    r1 = back(x1)[0]
    x2 = X.build(r1)
    r2 = back(x2)[0]
    x3 = X.build(r2)
    s1, s2 = _rt_sum(r1, x2), _rt_sum(r2, x3)
    want_bm = bm_ or "_Ref_cap1"
    check(f"레이블 참조 왕복 안정(bm {bm_ or '없음'} · 쪽 번호 참조 {'있음' if with_page else '없음'}) - 1회째 = 2회째 · 책갈피 이름이 굴러가지 않음",
          s1 == s2 and _rt_sum(d0, x1)[2] == s1[2] and s1[0][0] == want_bm and all(f["to"] == want_bm for f in s1[1]) and s1[1][0]["show"] == "label"
          and f'w:name="_RefL_{"구조도" if bm_ else "cap1"}"' in part(x2, "word/document.xml"), (s1, s2))
# 앞 판이 내보낸 꼴(레이블 책갈피 _RefL_x 하나뿐) - 그것을 문단 bm 으로 쓰지 않고 _Ref_x 로 · 참조는 label
d, _, w = imp(para('<w:bookmarkStart w:id="1" w:name="_RefL_cap1"/>' + run("그림 ") + '<w:fldSimple w:instr=" SEQ 그림 \\* ARABIC "><w:r><w:t>1</w:t></w:r></w:fldSimple><w:bookmarkEnd w:id="1"/>' + run(" 끝"))
              + para(fld("REF _RefL_cap1 \\h", run("그림 1"))))
check("레이블 책갈피뿐인 문단 → bm _Ref_cap1 · 참조 label", d["blocks"][0].get("bm") == "_Ref_cap1" and d["blocks"][1]["runs"][0].get("ref") == {"to": "_Ref_cap1", "show": "label"}, (d["blocks"], w))

print()
print(f"실패 {len(fails)} / {n}" if fails else f"전부 통과 ({n}사례)")
sys.exit(1 if fails else 0)
