# -*- coding: utf-8 -*-
"""큰 XLSX 가져오기 흘려 읽기(0.26.72 · PG-233) 시험 - Excel · 서버 · 파일 없이(xlsx 는 메모리에서 만든다).

① 동일성 - sheet_import.import_xlsx 를 흘려 읽기(_stream_cells · _stream_si)로 부른 결과와, 같은 자리를 옛 구현(통째로 ET.fromstring - 아래 _ref_*)으로
  바꿔 부른 결과가 한 글자도 같은가(탭 · 경고 · 기본 글꼴 · stats). 사례: 병합 · 숨긴 행/열 · 높이 · 윤곽 · 수식 · 공유 수식 · 배열 · 인라인 글 ·
  날짜 · 오류 값 · r 없는 행/칸 · 한도 밖 칸 · 한도 밖 참조(farRef) · 조건부 서식(x14 확장) · 데이터 유효성 · 하이퍼링크 · 서식 있는 글 · xml:space ·
  스파크라인 · 행/칸 안 확장(extLst) · 4096 행 넘는 시트(행 추리기) · 공유 문자열 표 사이의 다른 요소. 한도 = 기본 · 전부 · 작은 한도 둘.
② 안쪽 - _stream_cells 가 내주는 칸 차례 = ET.iter 차례 · 다 돈 뒤의 트리에 c 가 없고 높이 · 숨김 · 윤곽 행은 남음 · _stream_si 차례.
③ 몇 값 고정(스냅숏) - farRef · 공유 수식 · 서식 있는 글 runs · 스파크라인 경고.
④ 메모리 - 3만 행 × 20열 시트(기본 한도) 가져오기의 tracemalloc 최대값이 상한 아래(옛 구현은 이 입력에서 300MB 넘게 - 시트 트리).

    python3 studio/tests/xlsx_stream_import_test.py
"""
import io
import json
import os
import sys
import tracemalloc
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

os.environ["NEXA_SLIDE_NO_OFFICE"] = "1"  # import_xlsx 는 Office 를 부르지 않지만(도형 길은 to_doc 의 asset_root 쪽) - 혹시라도 띄우지 않게
STUDIO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(STUDIO))
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))  # common 을 불러오려면 작업 공간이 있어야 한다(읽기만)
import sheet_import as si  # noqa: E402

N = si.N
n = bad = 0
MEM_CAP_MB = 150  # ④ 상한 - 흘려 읽기 실측 약 40MB · 옛 구현 약 350MB(기기 차이에 여유)


def eq(name, got, want):
    global n, bad
    n += 1
    ok = got == want
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} {name}" + ("" if ok else f" :: {str(got)[:300]!r} != {str(want)[:300]!r}"))


# ---- 옛 구현(0.26.71 까지) - 시트 · 공유 문자열을 통째로 트리로 올리고 훑었다
def _ref_stream_cells(z, part, box):
    x = ET.fromstring(z.read(part))
    yield from x.iter(N + "c")
    box.append(x)


def _ref_stream_si(z, part):
    yield from ET.fromstring(z.read(part)).iter(N + "si")


# ---- 메모리 xlsx
S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
WS_T = RNS + "/worksheet"
X14 = "http://schemas.microsoft.com/office/spreadsheetml/2009/9/main"
XM = "http://schemas.microsoft.com/office/excel/2006/main"
STYLES = (f'<?xml version="1.0"?><styleSheet xmlns="{S}"><numFmts count="1"><numFmt numFmtId="164" formatCode="yyyy-mm-dd"/></numFmts>'
          '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="14"/><color rgb="FFFF0000"/><name val="Arial"/></font></fonts>'
          '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFFFFF00"/></patternFill></fill></fills>'
          '<borders count="2"><border/><border><left style="thin"/><right style="medium"><color rgb="FF00FF00"/></right><top/><bottom style="double"/></border></borders>'
          '<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/><xf numFmtId="164" fontId="0" fillId="0" borderId="0"/>'
          '<xf numFmtId="4" fontId="1" fillId="2" borderId="1"><alignment horizontal="center" wrapText="1"/></xf></cellXfs>'
          '<dxfs count="1"><dxf><font><b/></font></dxf></dxfs></styleSheet>')
SST = (f'<?xml version="1.0"?><sst xmlns="{S}"><si><t>plain</t></si><si><t xml:space="preserve">  공백  </t></si>'
       '<si><r><t>Bold</t></r><r><rPr><b/><color rgb="FF0000FF"/></rPr><t xml:space="preserve"> part</t></r></si>'
       '<si><t>한글 &amp; &lt;x&gt;</t><rPh sb="0" eb="1"><t>かな</t></rPh></si><extLst><ext uri="u"/></extLst><si><t/></si></sst>')


def rels(items):
    return f'<?xml version="1.0"?><Relationships xmlns="{PR}">' + "".join(
        f'<Relationship Id="{i}" Type="{t}" Target="{g}"' + (' TargetMode="External"' if x else "") + "/>" for i, t, g, x in items) + "</Relationships>"


def book(sheets, sst=SST, extra=None):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        sh = "".join(f'<sheet name="{nm}" sheetId="{k + 1}"' + (f' state="{st}"' if st else "") + f' r:id="rId{k + 1}"/>' for k, (nm, _, st) in enumerate(sheets))
        z.writestr("xl/workbook.xml", f'<?xml version="1.0"?><workbook xmlns="{S}" xmlns:r="{RNS}"><sheets>{sh}</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", rels([(f"rId{k + 1}", WS_T, f"worksheets/sheet{k + 1}.xml", False) for k in range(len(sheets))]))
        for k, (_, x, _) in enumerate(sheets):
            z.writestr(f"xl/worksheets/sheet{k + 1}.xml", x)
        if sst is not None:
            z.writestr("xl/sharedStrings.xml", sst)
        z.writestr("xl/styles.xml", STYLES)
        for p, t in (extra or {}).items():
            z.writestr(p, t)
    return b.getvalue()


def ws(before, rows, after=""):
    return f'<?xml version="1.0"?><worksheet xmlns="{S}" xmlns:r="{RNS}" xmlns:x14="{X14}" xmlns:xm="{XM}">{before}<sheetData>{rows}</sheetData>{after}</worksheet>'


ROWS1 = ('<row r="1" ht="30" customHeight="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s" s="2"><v>1</v></c><c r="C1" t="s"><v>2</v></c><c r="D1" t="s"><v>3</v></c><c r="E1" t="s"><v>9</v></c></row>'
         '<row r="2" hidden="1" outlineLevel="1"><c r="A2" s="1"><v>45000</v></c><c r="B2" t="b"><v>1</v></c><c r="C2" t="e"><v>#N/A</v></c><c r="D2" t="str"><f>"a"&amp;"b"</f><v>ab</v></c>'
         '<c r="E2"><v>1E+20</v></c><c r="F2"><v>-3.5e-7</v></c><c r="G2"><v>12345678901234567</v></c><c r="H2"><v>abc</v></c></row>'
         '<row r="3" outlineLevel="1" collapsed="1"><c r="A3" t="inlineStr"><is><t xml:space="preserve"> in </t></is></c><c r="B3" t="inlineStr"><is><r><t>r</t></r><r><t>s</t></r></is></c>'
         '<c r="C3"><f t="shared" ref="C3:C5" si="0">A3+B$2*$A$1</f><v>1</v></c><c r="D3"><f>_xlfn.TEXTJOIN(",",TRUE,A1:B1)</f><v>x</v></c>'
         '<c r="E3" cm="1"><f t="array" ref="E3:E4">_xlfn.SEQUENCE(2)</f><v>1</v></c><c r="F3"><f t="array" ref="F3">SUM(A1:A2*1)</f><v>5</v></c>'
         '<c r="G3"><f>A9000+1</f><v>7</v></c><c r="H3"><f>SUM(A1:HZ2)</f></c><c r="I3"><f>"A9000"&amp;B1</f><v>s</v></c></row>'
         '<row r="5" ht="12" customHeight="1"><c r="C4"><f t="shared" si="0"/><v>2</v></c><c r="E4"><v>2</v></c><c t="s"><v>0</v></c><c r="Z5"/><c r="AA5" s="2"/></row>'
         '<row><c r="C5"><f t="shared" si="0"/><v>3</v></c><c r="D5"><f t="shared" si="7"/><v>9</v></c></row>'
         '<row r="7" ht="20"><c r="A7"><v>7</v><extLst><ext uri="u"><x14:foo/></ext></extLst></c><c r="B7"><v>8</v></c></row>'
         '<row r="8" hidden="true"><c r="A8"><f>Two!A6000</f><v>1</v></c><c r="GR8"><v>far</v></c><c r="HA8" t="s"><v>0</v></c></row>'
         '<row r="6000"><c r="A6000"><v>9</v></c></row><row r="1048576"><c r="XFD1048576"><v>1</v></c></row>')
BEFORE1 = ('<sheetPr codeName="One"><tabColor rgb="FF00B050"/><outlinePr summaryBelow="0"/></sheetPr>'
           '<sheetViews><sheetView showGridLines="0" zoomScale="85" workbookViewId="0"><pane xSplit="1" ySplit="1" topLeftCell="B2" state="frozen"/></sheetView></sheetViews>'
           '<sheetFormatPr defaultRowHeight="15" defaultColWidth="10"/>'
           '<cols><col min="1" max="1" width="20" customWidth="1"/><col min="2" max="3" width="5" hidden="1"/><col min="4" max="4" width="9" outlineLevel="1"/><col min="5" max="16384" width="12" customWidth="1"/></cols>')
AFTER1 = ('<autoFilter ref="A1:I8"/><mergeCells count="2"><mergeCell ref="A10:B11"/><mergeCell ref="D10:F10"/></mergeCells>'
          '<conditionalFormatting sqref="A1:A20"><cfRule type="cellIs" dxfId="0" priority="2" operator="greaterThan"><formula>5</formula></cfRule>'
          '<cfRule type="aboveAverage" priority="4" stdDev="1"/></conditionalFormatting>'
          '<conditionalFormatting sqref="C1:C9"><cfRule type="dataBar" priority="5"><dataBar><cfvo type="min"/><cfvo type="max"/><color rgb="FF638EC6"/></dataBar>'
          '<extLst><ext uri="{B025F937-C7B1-47D3-B67F-A62EFF666E3E}"><x14:id>{1}</x14:id></ext></extLst></cfRule></conditionalFormatting>'
          '<dataValidations count="1"><dataValidation type="list" allowBlank="1" sqref="A12:A14"><formula1>"a,b,c"</formula1></dataValidation></dataValidations>'
          '<hyperlinks><hyperlink ref="A1" r:id="rIdH1" tooltip="tip"/><hyperlink ref="B12:C13" location="Two!A1"/></hyperlinks>'
          '<pageMargins left="0.5" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>'
          '<extLst><ext uri="{78C0D931-6437-407d-A8EE-F0AAD7539E65}"><x14:conditionalFormattings><x14:conditionalFormatting><x14:cfRule type="dataBar" id="{1}">'
          '<x14:dataBar><x14:cfvo type="autoMin"/><x14:cfvo type="autoMax"/><x14:negativeFillColor rgb="FFFF0000"/></x14:dataBar></x14:cfRule></x14:conditionalFormatting></x14:conditionalFormattings></ext>'
          '<ext uri="{05C60535-1F16-4fd2-B633-F4F36F0B64E0}"><x14:sparklineGroups><x14:sparklineGroup><x14:sparklines><x14:sparkline><xm:f>One!A1:E1</xm:f><xm:sqref>M1</xm:sqref></x14:sparkline>'
          '</x14:sparklines></x14:sparklineGroup></x14:sparklineGroups></ext></extLst>')
TWO = ws("", '<row r="1"><c r="A1"><f>One!A9000*2</f><v>3</v></c><c r="B1"><f>$IP$1+1</f><v>4</v></c></row>' + "".join(f'<row r="{r}" hidden="1"><c r="A{r}"><v>{r}</v></c></row>' for r in range(2, 9)))
HL = {"xl/worksheets/_rels/sheet1.xml.rels": rels([("rIdH1", RNS + "/hyperlink", "https://example.com/a?b=1&amp;c=2", True)])}


def many_rows(cnt):
    """4096 행 넘게 - 행 속성(윤곽 · 접힘 · 높이 · 숨김) · r 없는 행 · 행 안 확장 · 칸 안 확장이 흩어져 있다"""
    out = []
    for r in range(1, cnt + 1):
        a = (f' outlineLevel="{1 + r % 3}"' if r % 7 == 0 else "") + (' collapsed="1"' if r % 13 == 0 else "") \
            + ((' ht="18"' + (' customHeight="1"' if r % 22 == 0 else "")) if r % 11 == 0 else "") + (' hidden="1"' if r % 17 == 0 else "") + (' spans="1:3"' if r % 5 == 0 else "")
        cs = f'<c r="A{r}"><v>{r}</v></c><c r="B{r}" t="s"><v>{r % 5}</v></c>' if r % 3 else ""
        if r % 2500 == 0:
            cs += f'<c r="C{r}"><v>1</v><extLst><ext uri="u"><x14:cellX/></ext></extLst></c>'
        if r % 1000 == 0:
            cs += '<extLst><ext uri="r"><x14:sparklineGroups><x14:sparklineGroup><x14:sparklines><x14:sparkline/></x14:sparklines></x14:sparklineGroup></x14:sparklineGroups></ext></extLst>'
        out.append(f'<row r="{r}"{a}>{cs}</row>' if (r % 4 or a) else f"<row>{cs}</row>")
    return "".join(out)


CASES = {
    "섞음": book([("One", ws(BEFORE1, ROWS1, AFTER1), None), ("Two", TWO, None), ("숨김", ws("", '<row r="1"><c r="A1" t="s"><v>3</v></c></row>'), "veryHidden"),
                ("빈", ws("", ""), "hidden")], extra=HL),
    "뒤 탭이 잘림": book([("Two", TWO, None), ("One", ws(BEFORE1, ROWS1, AFTER1), None)]),
    "공유 문자열 · 서식 없음": book([("A", ws("", '<row r="1"><c r="A1" t="inlineStr"><is><t>x</t></is></c><c r="B1"><v>1</v></c></row>'), None)], sst=None),
    "빈 공유 문자열 표": book([("A", ws("", '<row r="1"><c r="A1" t="s"><v>0</v></c></row>'), None)], sst=f'<?xml version="1.0"?><sst xmlns="{S}"/>'),
    "행 밖 칸": book([("A", ws("", "").replace("<sheetData></sheetData>", '<sheetData><c r="A1"><v>1</v></c></sheetData>'), None)]),
    "행 12000": book([("M", ws('<sheetFormatPr defaultRowHeight="15"/>', many_rows(12000), AFTER1), None), ("Two", TWO, None)], extra=HL),
}
LIMS = [(si.MAX_ROWS, si.MAX_COLS), si.FULL_LIMITS, (3, 3), (100, 8)]


def run(data, lim, ref=False):
    keep = si._stream_cells, si._stream_si
    if ref:
        si._stream_cells, si._stream_si = _ref_stream_cells, _ref_stream_si
    try:
        st = []
        tabs, warns, font = si.import_xlsx(io.BytesIO(data), max_rows=lim[0], max_cols=lim[1], stats=st)
        return json.dumps([tabs, warns, font, st], ensure_ascii=False)
    finally:
        si._stream_cells, si._stream_si = keep


# ---- ① 동일성
for name, data in CASES.items():
    for lim in LIMS:
        eq(f"① {name} {lim} - 흘려 읽기 = 옛 구현", run(data, lim), run(data, lim, ref=True))

# ---- ② 안쪽 함수
z = zipfile.ZipFile(io.BytesIO(CASES["행 12000"]))
box = []
got = [(c.get("r"), len(c)) for c in si._stream_cells(z, "xl/worksheets/sheet1.xml", box)]
full = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
eq("② _stream_cells 차례 = ET.iter 차례", got, [(c.get("r"), len(c)) for c in full.iter(N + "c")])
x = box[0]
eq("② 다 돈 뒤 - 남은 c 는 다른 이름공간 요소가 든 칸뿐", [c.get("r") for c in x.iter(N + "c")], [c.get("r") for c in full.iter(N + "c") if any(not d.tag.startswith(N) for d in c.iter())])
keep_rows = lambda t: [dict(r.attrib) for r in t.iter(N + "row") if any(a in r.attrib for a in si._ROW_KEEP)]  # noqa: E731
eq("② 높이 · 숨김 · 윤곽 행은 그대로(차례 · 속성)", keep_rows(x), keep_rows(full))
eq("② 행 추리기 - 남길 것 없는 행은 뗐다", len(list(x.iter(N + "row"))) < len(list(full.iter(N + "row"))), True)
eq("② sheetData 밖 요소 그대로", [e.tag for e in x if e.tag != N + "sheetData"], [e.tag for e in full if e.tag != N + "sheetData"])
foreign = lambda t: sum(1 for e in t.iter() if not e.tag.startswith(N))  # noqa: E731
eq("② 다른 이름공간 요소 수 그대로(스파크라인 · x14 조건부 서식이 훑는다)", foreign(x), foreign(full))
z2 = zipfile.ZipFile(io.BytesIO(CASES["섞음"]))
eq("② _stream_si 차례 · 글 = ET.iter", ["".join(t.text or "" for t in s.iter(N + "t")) for s in si._stream_si(z2, "xl/sharedStrings.xml")],
   ["".join(t.text or "" for t in s.iter(N + "t")) for s in ET.fromstring(z2.read("xl/sharedStrings.xml")).iter(N + "si")])

# ---- ③ 몇 값 고정
tabs, warns, _ = si.import_xlsx(io.BytesIO(CASES["섞음"]))
c1 = tabs[0]["cells"]
eq("③ 한도 밖 참조 표지 farRef", c1.get("G3"), {"v": 7, "f": "=A9000+1", "farRef": "=A9000+1"})
eq("③ 공유 수식 풀기", c1.get("C4"), {"v": 2, "f": "=A4+B$2*$A$1"})
eq("③ 공유 문자열 · 링크", c1.get("A1"), {"v": "plain", "link": "https://example.com/a?b=1&c=2", "linkTip": "tip"})
eq("③ 서식 있는 글 runs", bool(c1.get("C1", {}).get("runs")), True)
eq("③ xml:space 공백 그대로", c1.get("B1", {}).get("v"), "  공백  ")
eq("③ 높이 · 숨김 행", (tabs[0].get("rows"), tabs[0].get("hiddenRows")), ({"1": 40, "5": 16}, ["2", "8"]))
eq("③ 경고 - 스파크라인 · 잘림", [w for w in warns if "스파크라인" in w or "넘는 칸" in w],
   ["One: 5000행·200열을 넘는 칸 3개는 옮기지 않았다(원본 1,048,576행 × 16,384열)", "One: 스파크라인 1개는 옮기지 않았다"])

# ---- ④ 메모리 - 3만 행 × 20열(기본 한도 5000 행만 옮긴다)
b = io.BytesIO()
with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as zz:
    zz.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
    zz.writestr("xl/workbook.xml", f'<?xml version="1.0"?><workbook xmlns="{S}" xmlns:r="{RNS}"><sheets><sheet name="Big" sheetId="1" r:id="rId1"/></sheets></workbook>')
    zz.writestr("xl/_rels/workbook.xml.rels", rels([("rId1", WS_T, "worksheets/sheet1.xml", False)]))
    zz.writestr("xl/styles.xml", STYLES)
    zz.writestr("xl/sharedStrings.xml", f'<?xml version="1.0"?><sst xmlns="{S}">' + "".join(f"<si><t>글 {i}</t></si>" for i in range(5000)) + "</sst>")
    cn = [chr(65 + i) for i in range(20)]
    with zz.open("xl/worksheets/sheet1.xml", "w") as f:
        f.write(f'<?xml version="1.0"?><worksheet xmlns="{S}"><sheetData>'.encode())
        for r in range(1, 30001):
            f.write((f'<row r="{r}">' + "".join(
                (f'<c r="{cn[c]}{r}" t="s"><v>{(r + c) % 5000}</v></c>' if c % 3 == 0 else f'<c r="{cn[c]}{r}"><f>A{r}+{c}</f><v>{r}</v></c>' if c % 3 == 1
                 else f'<c r="{cn[c]}{r}" s="2"><v>{r * c}</v></c>') for c in range(20)) + "</row>").encode())
        f.write(b"</sheetData></worksheet>")
data = b.getvalue()
del b
tracemalloc.start()
tabs, warns, _ = si.import_xlsx(io.BytesIO(data))
peak = tracemalloc.get_traced_memory()[1] / 1048576
tracemalloc.stop()
eq("④ 큰 시트 - 옮긴 칸 수(5000 행 × 20)", len(tabs[0]["cells"]), 100000)
eq(f"④ 큰 시트 - 최대 메모리 {peak:.0f}MB < {MEM_CAP_MB}MB", peak < MEM_CAP_MB, True)

print(f"\n{n - bad}/{n} 통과")
sys.exit(1 if bad else 0)
