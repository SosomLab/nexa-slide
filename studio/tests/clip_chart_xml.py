"""차트 받기 시험 표본 - PowerPoint 가 쓰는 꼴의 차트 부품 XML(규격대로 손으로 만든 것 · 글과 값은 가짜).

python-pptx 가 만드는 차트와 다른 점을 담는다: mc:AlternateContent · c:extLst · 계열 순서(c:order)가 문서 순서와 다름 · 테마 색(schemeClr + lumMod) ·
제목이 글 조각 여러 개 · 계열마다 c:dLbls · 숫자 범주(numRef) · 여러 단계 범주(multiLvlStrRef) · 보조 축 · 원형 조각 색(c:dPt) · 3차원 막대.
clip_paste_check.py 가 꾸러미의 chart1.xml 을 이것으로 바꿔 끼워 clip_paste._chart 를 확인한다.
"""
NS = ('xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:c14="http://schemas.microsoft.com/office/drawing/2007/8/2/chart" xmlns:c16r2="http://schemas.microsoft.com/office/drawing/2015/06/chart"')
HEAD = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<c:chartSpace %s><c:date1904 val="0"/><c:lang val="ko-KR"/><c:roundedCorners val="0"/>'
        '<mc:AlternateContent><mc:Choice Requires="c14"><c14:style val="102"/></mc:Choice><mc:Fallback><c:style val="2"/></mc:Fallback></mc:AlternateContent>' % NS)
TAIL = ('<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr/></a:pPr><a:endParaRPr lang="ko-KR"/></a:p></c:txPr>'
        '<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>')
EXT = '<c:extLst><c:ext uri="{C3380CC4-5D6E-409C-BE32-E72D297353CC}" xmlns:c16="http://schemas.microsoft.com/office/drawing/2014/chart"><c16:uniqueId val="{00000000-0000-0000-0000-000000000000}"/></c:ext></c:extLst>'


def _str(ref, vals):
    return '<c:strRef><c:f>%s</c:f><c:strCache><c:ptCount val="%d"/>%s</c:strCache></c:strRef>' % (
        ref, len(vals), "".join('<c:pt idx="%d"><c:v>%s</c:v></c:pt>' % (i, v) for i, v in enumerate(vals) if v is not None))


def _num(ref, vals, fmt="General"):
    return '<c:numRef><c:f>%s</c:f><c:numCache><c:formatCode>%s</c:formatCode><c:ptCount val="%d"/>%s</c:numCache></c:numRef>' % (
        ref, fmt, len(vals), "".join('<c:pt idx="%d"><c:v>%s</c:v></c:pt>' % (i, v) for i, v in enumerate(vals) if v is not None))


def _fill(scheme, mod=None):
    return '<a:solidFill><a:schemeClr val="%s">%s</a:schemeClr></a:solidFill>' % (scheme, '<a:lumMod val="%d"/>' % mod if mod else "")


def _ser(idx, order, name, cats, vals, sppr="", extra="", cat_xml=None):
    return ('<c:ser><c:idx val="%d"/><c:order val="%d"/><c:tx>%s</c:tx>%s%s<c:cat>%s</c:cat><c:val>%s</c:val>%s</c:ser>'
            % (idx, order, _str("Sheet1!$%s$1" % "BCDE"[idx], [name]), "<c:spPr>%s</c:spPr>" % sppr if sppr else "", extra,
               cat_xml or _str("Sheet1!$A$2:$A$%d" % (len(cats) + 1), cats), _num("Sheet1!$%s$2:$%s$%d" % ("BCDE"[idx], "BCDE"[idx], len(vals) + 1), vals), EXT))


def _axes(cat_id="111", val_id="222", grid=True, fmt="General", linked="1", sz=1197, title=None, cat_title=None, cat_tag="catAx", pos="l", extra=""):
    tx = '<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="%d" b="0"/></a:pPr><a:endParaRPr lang="ko-KR"/></a:p></c:txPr>' % sz
    ttl = lambda t: ('<c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR"/><a:t>%s</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>' % t) if t else ""  # noqa: E731
    return ('<c:%s><c:axId val="%s"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="b"/>%s<c:numFmt formatCode="General" sourceLinked="1"/>'
            '<c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>%s<c:crossAx val="%s"/><c:crosses val="autoZero"/><c:auto val="1"/></c:%s>'
            '<c:valAx><c:axId val="%s"/><c:scaling><c:orientation val="minMax"/>%s</c:scaling><c:delete val="0"/><c:axPos val="%s"/>%s%s<c:numFmt formatCode="%s" sourceLinked="%s"/>'
            '<c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>%s<c:crossAx val="%s"/><c:crosses val="autoZero"/><c:crossBetween val="between"/></c:valAx>'
            % (cat_tag, cat_id, ttl(cat_title), tx, val_id, cat_tag, val_id, extra, pos, "<c:majorGridlines/>" if grid else "", ttl(title), fmt, linked, tx, cat_id))


def column():
    """묶은 세로 막대 - 계열 셋(문서 순서 ≠ c:order) · 테마 색 · 제목(글 조각 둘) · 범례 아래 · 둘째 계열만 값 표시 · 빈 값."""
    cats = ["가 항목", "나 항목", "다 항목", "라 항목"]
    sers = (_ser(2, 2, "셋째", cats, [7, 8, 9, 10], _fill("accent3")) + _ser(0, 0, "첫째", cats, [1.5, None, 3, 4], _fill("accent1"))
            + _ser(1, 1, "둘째", cats, [10, 20, 30, 40], _fill("accent2", 75000), '<c:dLbls><c:spPr><a:noFill/></c:spPr><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/></c:dLbls>'))
    return (HEAD + '<c:chart><c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR" b="1"/><a:t>분기 </a:t></a:r><a:r><a:rPr lang="ko-KR"/><a:t>실적</a:t></a:r></a:p></c:rich></c:tx>'
            '<c:overlay val="0"/></c:title><c:autoTitleDeleted val="0"/><c:plotArea><c:layout/><c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>'
            + sers + '<c:dLbls><c:showLegendKey val="0"/><c:showVal val="0"/></c:dLbls><c:gapWidth val="219"/><c:overlap val="-27"/><c:axId val="111"/><c:axId val="222"/></c:barChart>'
            + _axes() + '</c:plotArea><c:legend><c:legendPos val="b"/><c:overlay val="0"/></c:legend><c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>' + TAIL)


def combo():
    """세로 막대 + 선(보조 축) - 선 계열은 둘째 그림 영역 · 선 색은 a:ln · 축 제목 · 숫자 형식 · 고정 최댓값 · 범례 없음 · 숫자 범주."""
    years = _num("Sheet1!$A$2:$A$4", [2023, 2024, 2025])
    bar = _ser(0, 0, "매출", [], [100, 150, 220], _fill("accent1"), cat_xml=years)
    line = _ser(1, 1, "성장률", [], [0.1, 0.5, 0.47], '<a:ln w="28575" cap="rnd">%s<a:round/></a:ln>' % _fill("accent2"), '<c:marker><c:symbol val="none"/></c:marker>', cat_xml=years)
    return (HEAD + '<c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout/><c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>' + bar
            + '<c:gapWidth val="219"/><c:axId val="111"/><c:axId val="222"/></c:barChart><c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>' + line
            + '<c:marker val="1"/><c:axId val="333"/><c:axId val="444"/></c:lineChart>'
            + _axes(grid=False, fmt="#,##0", linked="0", title="매출(억)", cat_title="연도", extra='<c:max val="300"/>')
            + _axes("333", "444", grid=False, fmt="0%", linked="0", pos="r").replace("<c:delete val=\"0\"/><c:axPos val=\"b\"/>", "<c:delete val=\"1\"/><c:axPos val=\"b\"/>")
            + '</c:plotArea><c:plotVisOnly val="1"/></c:chart>' + TAIL)


def pie():
    """원형 - 조각 색(c:dPt · 테마 색) · 백분율 표시 · 범례 오른쪽(legendPos 없음 = 규격 기본값) · 제목은 글 없이(계열 이름이 제목)."""
    cats = ["국내", "해외", "기타"]
    dpt = "".join('<c:dPt><c:idx val="%d"/><c:bubble3D val="0"/><c:spPr>%s</c:spPr></c:dPt>' % (i, _fill("accent%d" % (i + 1))) for i in range(3))
    return (HEAD + '<c:chart><c:title><c:overlay val="0"/></c:title><c:autoTitleDeleted val="0"/><c:plotArea><c:layout/><c:pieChart><c:varyColors val="1"/>'
            + _ser(0, 0, "비중", cats, [60, 30, 10], "", dpt) + '<c:dLbls><c:showLegendKey val="0"/><c:showVal val="0"/><c:showPercent val="1"/></c:dLbls><c:firstSliceAng val="0"/></c:pieChart>'
            '</c:plotArea><c:legend><c:overlay val="0"/><c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="1080"/></a:pPr><a:endParaRPr lang="ko-KR"/></a:p></c:txPr></c:legend>'
            '<c:plotVisOnly val="1"/></c:chart>' + TAIL)


def bar3d_multilevel():
    """3차원 누적 가로 막대(평면으로) · 여러 단계 범주(첫 단계 = 가장 안쪽) · 날짜 축 없음 · 범례 위(→ 아래로)."""
    lvl = ('<c:multiLvlStrRef><c:f>Sheet1!$A$2:$B$4</c:f><c:multiLvlStrCache><c:ptCount val="3"/><c:lvl><c:pt idx="0"><c:v>1월</c:v></c:pt><c:pt idx="1"><c:v>2월</c:v></c:pt>'
           '<c:pt idx="2"><c:v>3월</c:v></c:pt></c:lvl><c:lvl><c:pt idx="0"><c:v>1분기</c:v></c:pt></c:lvl></c:multiLvlStrCache></c:multiLvlStrRef>')
    return (HEAD + '<c:chart><c:autoTitleDeleted val="1"/><c:view3D><c:rotX val="15"/><c:rotY val="20"/></c:view3D><c:plotArea><c:layout/><c:bar3DChart><c:barDir val="bar"/><c:grouping val="stacked"/>'
            '<c:varyColors val="0"/>' + _ser(0, 0, "A", [], [1, 2, 3], _fill("accent1"), cat_xml=lvl) + _ser(1, 1, "B", [], [4, 5, 6], _fill("accent2"), cat_xml=lvl)
            + '<c:gapWidth val="150"/><c:shape val="box"/><c:axId val="111"/><c:axId val="222"/><c:axId val="0"/></c:bar3DChart>' + _axes()
            + '</c:plotArea><c:legend><c:legendPos val="t"/></c:legend><c:plotVisOnly val="1"/></c:chart>' + TAIL)
