# 0.26.10 import_pptx - PPTX 표 병합 · 칸 선 · 칸 채움 · 칸 글(문단 · 굵게) · 빈 도형 · 연결선(화살 머리) · 빈 도형 댓글(요소 앵커) → studio/tests/scenarios/importpptx_test.json
# 시험 PPTX 는 python-pptx 없이 zipfile + XML 로 만든다(build_pptx) - 시나리오 JSON 에 base64 로 넣고 브라우저에서 File 로 만들어 올린다.
#   ① 시작 화면(home.html #new) 'PPT 파일 고르기' → /api/project attach → 계획 명령에 --pptx-import (작업 공간을 실제로 만들지는 않는다 - 새 서버가 뜨므로.
#      만든 뒤의 init_workspace --pptx-import → import_pptx --deck 은 pptx_start_test.py 가 본다 - 두 경로 모두 import_pptx --deck · to_deck 하나)
#   ② 슬라이드 편집기 ☰ › '새 덱…' › 'PowerPoint(.pptx)에서 가져오기' → POST /api/decks {action: import} → server._import_pptx → import_pptx --deck → 새 덱이 열림
#   ③ 덱 데이터 = EXPECT(아래 - python 으로 import_pptx.extract · to_deck 을 직접 돌려 맞춘 값) · ④ 화면(rs-cell) 병합 · 선(맞닿은 변 한 번) · 채움 · 굵게 · 두 문단
#   ⑤ 빈 도형 · 선이 요소로 있고 고를 수 있음 · ⑥ 댓글이 빈 사각형 요소에 붙음(anchor.el · 화면 표지가 그 요소 오른쪽 위) · ⑦ 가져온 덱 지우기(휴지통)
# 실행: clipx_run.py importpptx_test (다른 full 검증이 5667 · testlock 을 쓰는 동안에는 돌리지 않는다)
# 정적 확인: python mk_importpptx.py --pptx <경로> 로 PPTX 만 따로 쓸 수 있다(import_pptx 함수로 직접 읽어 EXPECT 와 대조할 때).
import base64
import io
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "importpptx_test.json"
FILE_NAME = "importpptx.pptx"
PX = 9525  # px → EMU (1280 px = 12192000 EMU)

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
CT = "application/vnd.openxmlformats-officedocument.presentationml."
P188 = "http://schemas.microsoft.com/office/powerpoint/2018/8/main"
PC = "http://schemas.microsoft.com/office/powerpoint/2013/main/command"
AUTHOR_ID = "{7B0C6A1E-2D4F-4C3B-9E1A-5F6D7C8B9A01}"
CM_ID = "{3E9D2B7A-6C1F-4A8E-B5D4-0F1E2D3C4B5A}"
COMMENT_TEXT = "빈 상자에 단 댓글"

# 표 4행 × 3열 · 열 192px · 행 48px · 자리 (64, 96)
TBL = dict(x=64, y=96, colw=192, rowh=48, nr=4, nc=3)
RECT = dict(x=800, y=96, w=200, h=120)
ELL = dict(x=1040, y=96, w=160, h=160)
CXN = dict(x1=800, y1=400, x2=1100, y2=300)


def _rels(items):
    return HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(
        f'<Relationship Id="{i}" Type="{t}" Target="{g}"/>' for i, t, g in items) + "</Relationships>"


def _srgb(v, alpha=None):
    return f'<a:srgbClr val="{v}">' + (f'<a:alpha val="{alpha}"/>' if alpha is not None else "") + "</a:srgbClr>"


def _ln(tag, rgb=None, w=9525, dash=None):
    """칸 선 하나 - rgb None = noFill(선 없음)"""
    if rgb is None:
        return f'<a:{tag} w="12700"><a:noFill/></a:{tag}>'
    return f'<a:{tag} w="{w}"><a:solidFill>{_srgb(rgb)}</a:solidFill>' + (f'<a:prstDash val="{dash}"/>' if dash else "") + f"</a:{tag}>"


def _run(t, bold=False):
    b = ' b="1"' if bold else ""
    return f'<a:r><a:rPr lang="ko-KR" sz="1400"{b}/><a:t>{t}</a:t></a:r>'


def _tc(paras, attrs="", lines="", fill=""):
    """칸 - paras = [[(글, 굵게?)…]…] (문단마다 run 목록). tcPr 자식 순서 = lnL · lnR · lnT · lnB · 채움"""
    body = "".join("<a:p>" + "".join(_run(t, b) for t, b in p) + "</a:p>" for p in paras) or "<a:p/>"
    return f'<a:tc{attrs}><a:txBody><a:bodyPr/><a:lstStyle/>{body}</a:txBody><a:tcPr>{lines}{fill}</a:tcPr></a:tc>'


def _table_xml():
    t = TBL
    P = lambda s: [[(s, False)]]  # noqa: E731
    G, R, B = "00AA00", "FF0000", "0000FF"
    green_r = _ln("lnR", G, 28575)  # 합친 칸(0,0 2×2)의 오른쪽 변 = 바닥 칸 (0,1) · (1,1) 의 lnR + 맞은편 (0,2) · (1,2) 의 lnL 이 같은 값
    green_l = _ln("lnL", G, 28575)
    rows = [
        [_tc(P("합친 칸"), ' rowSpan="2" gridSpan="2"', fill=f"<a:solidFill>{_srgb('DDEEFF')}</a:solidFill>"),
         _tc([], ' rowSpan="2" hMerge="1"', green_r),
         _tc([[("굵게", True)]], "", green_l)],
        [_tc([], ' gridSpan="2" vMerge="1"'),
         _tc([], ' hMerge="1" vMerge="1"', green_r),
         _tc([[("첫 줄", False)], [("둘째 줄", False)]], "", green_l)],
        [_tc(P("가"), "", _ln("lnB", R, 19050)),  # 실선 2px - 아래 칸 (3,0) lnT 와 같은 값 → 위 칸이 한 번만
         _tc(P("나"), "", _ln("lnB", B, 9525, "dash")),  # 긴 점선 1px
         _tc(P("다"), "", _ln("lnB", None))],  # noFill = 선 없음
        [_tc(P("라"), "", _ln("lnT", R, 19050)),
         _tc(P("마"), "", fill=f"<a:solidFill>{_srgb('FFF2CC')}</a:solidFill>"),
         _tc(P("바"), "", fill='<a:solidFill><a:schemeClr val="accent1"><a:lumMod val="20000"/><a:lumOff val="80000"/></a:schemeClr></a:solidFill>')],  # 테마 색 + 밝기 변형
    ]
    grid = "".join(f'<a:gridCol w="{t["colw"] * PX}"/>' for _ in range(t["nc"]))
    trs = "".join(f'<a:tr h="{t["rowh"] * PX}">' + "".join(r) + "</a:tr>" for r in rows)
    return (f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="4" name="표 1"/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{t["x"] * PX}" y="{t["y"] * PX}"/><a:ext cx="{t["colw"] * t["nc"] * PX}" cy="{t["rowh"] * t["nr"] * PX}"/></p:xfrm>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1" bandRow="1"/>'
            f"<a:tblGrid>{grid}</a:tblGrid>{trs}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>")


def _xfrm(x, y, w, h, flip=""):
    return f'<a:xfrm{flip}><a:off x="{x * PX}" y="{y * PX}"/><a:ext cx="{w * PX}" cy="{h * PX}"/></a:xfrm>'


def _slide_xml():
    r, e, c = RECT, ELL, CXN
    rect = (f'<p:sp><p:nvSpPr><p:cNvPr id="5" name="빈 사각형"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>{_xfrm(r["x"], r["y"], r["w"], r["h"])}'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill>{_srgb("336699")}</a:solidFill>'
            f'<a:ln w="19050"><a:solidFill>{_srgb("FF0000")}</a:solidFill><a:prstDash val="dash"/></a:ln></p:spPr></p:sp>')
    ell = (f'<p:sp><p:nvSpPr><p:cNvPr id="6" name="빈 타원"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>{_xfrm(e["x"], e["y"], e["w"], e["h"])}'
           f'<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom><a:solidFill>{_srgb("FFCC00", 50000)}</a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>')
    x, y = min(c["x1"], c["x2"]), min(c["y1"], c["y2"])
    w, h = abs(c["x2"] - c["x1"]), abs(c["y2"] - c["y1"])
    cxn = (f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="7" name="화살 연결선"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr>{_xfrm(x, y, w, h, " flipV=\"1\"")}'
           f'<a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom><a:ln w="19050"><a:solidFill>{_srgb("000000")}</a:solidFill><a:tailEnd type="triangle"/></a:ln></p:spPr></p:cxnSp>')
    return (HEAD + f'<p:sld {NS}><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
            + _table_xml() + rect + ell + cxn + "</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>")


def _theme_xml():
    clr = [("dk1", '<a:sysClr val="windowText" lastClr="000000"/>'), ("lt1", '<a:sysClr val="window" lastClr="FFFFFF"/>')] + [
        (k, _srgb(v)) for k, v in (("dk2", "44546A"), ("lt2", "E7E6E6"), ("accent1", "4472C4"), ("accent2", "ED7D31"), ("accent3", "A5A5A5"), ("accent4", "FFC000"),
                                   ("accent5", "5B9BD5"), ("accent6", "70AD47"), ("hlink", "0563C1"), ("folHlink", "954F72"))]
    font = '<a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/>'
    solid = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    return (HEAD + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="시험 테마"><a:themeElements>'
            '<a:clrScheme name="Office">' + "".join(f"<a:{k}>{v}</a:{k}>" for k, v in clr) + "</a:clrScheme>"
            f'<a:fontScheme name="Office"><a:majorFont>{font}</a:majorFont><a:minorFont>{font}</a:minorFont></a:fontScheme>'
            '<a:fmtScheme name="Office"><a:fillStyleLst>' + solid * 3 + "</a:fillStyleLst><a:lnStyleLst>"
            + "".join(f'<a:ln w="{w}">{solid}</a:ln>' for w in (6350, 12700, 19050)) + "</a:lnStyleLst>"
            "<a:effectStyleLst>" + "<a:effectStyle><a:effectLst/></a:effectStyle>" * 3 + "</a:effectStyleLst>"
            "<a:bgFillStyleLst>" + solid * 3 + "</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>")


def build_pptx():
    """시험 PPTX 바이트 - 마스터 · 레이아웃 · 테마 · 슬라이드 1장 · 최신 댓글(빈 사각형 오른쪽 위 = 요소 앵커) · 작성자"""
    sp_tree0 = '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree>'
    cmap = 'bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"'
    files = {
        "[Content_Types].xml": HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        f'<Override PartName="/ppt/presentation.xml" ContentType="{CT}presentation.main+xml"/>'
        f'<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="{CT}slideMaster+xml"/>'
        f'<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="{CT}slideLayout+xml"/>'
        f'<Override PartName="/ppt/slides/slide1.xml" ContentType="{CT}slide+xml"/>'
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        '<Override PartName="/ppt/comments/modernComment_100_1.xml" ContentType="application/vnd.ms-powerpoint.comments+xml"/>'
        '<Override PartName="/ppt/authors.xml" ContentType="application/vnd.ms-powerpoint.authors+xml"/></Types>',
        "_rels/.rels": _rels([("rId1", RT + "officeDocument", "ppt/presentation.xml")]),
        "ppt/presentation.xml": HEAD + f'<p:presentation {NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        '<p:sldIdLst><p:sldId id="256" r:id="rId2"/></p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
        "ppt/_rels/presentation.xml.rels": _rels([("rId1", RT + "slideMaster", "slideMasters/slideMaster1.xml"), ("rId2", RT + "slide", "slides/slide1.xml"),
                                                  ("rId3", RT + "theme", "theme/theme1.xml"), ("rId4", "http://schemas.microsoft.com/office/2018/10/relationships/authors", "authors.xml")]),
        "ppt/slideMasters/slideMaster1.xml": HEAD + f'<p:sldMaster {NS}><p:cSld>{sp_tree0}</p:cSld><p:clrMap {cmap}/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>',
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": _rels([("rId1", RT + "slideLayout", "../slideLayouts/slideLayout1.xml"), ("rId2", RT + "theme", "../theme/theme1.xml")]),
        "ppt/slideLayouts/slideLayout1.xml": HEAD + f'<p:sldLayout {NS} type="blank"><p:cSld name="빈 화면">{sp_tree0}</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>',
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": _rels([("rId1", RT + "slideMaster", "../slideMasters/slideMaster1.xml")]),
        "ppt/theme/theme1.xml": _theme_xml(),
        "ppt/slides/slide1.xml": _slide_xml(),
        "ppt/slides/_rels/slide1.xml.rels": _rels([("rId1", RT + "slideLayout", "../slideLayouts/slideLayout1.xml"),
                                                   ("rId2", "http://schemas.microsoft.com/office/2018/10/relationships/comments", "../comments/modernComment_100_1.xml")]),
        "ppt/comments/modernComment_100_1.xml": HEAD + f'<p188:cmLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="{RT[:-1]}" xmlns:p188="{P188}">'
        f'<p188:cm id="{CM_ID}" authorId="{AUTHOR_ID}" created="2026-12-19T00:00:00.000">'
        f'<pc:sldMkLst xmlns:pc="{PC}"><pc:docMk/><pc:sldMk cId="1" sldId="256"/></pc:sldMkLst>'
        f'<p188:pos x="{(RECT["x"] + RECT["w"]) * PX}" y="{RECT["y"] * PX}"/>'  # 빈 사각형의 오른쪽 위 = 요소 앵커(pptx_comments.to_threads)
        f'<p188:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>{COMMENT_TEXT}</a:t></a:r></a:p></p188:txBody></p188:cm></p188:cmLst>',
        "ppt/authors.xml": HEAD + f'<p188:authorLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="{RT[:-1]}" xmlns:p188="{P188}">'
        f'<p188:author id="{AUTHOR_ID}" name="점검" initials="점" userId="점검" providerId="None"/></p188:authorLst>',
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 19, 0, 0, 0))  # 날짜 고정 - 다시 만들어도 같은 바이트
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, text.encode("utf-8"))
    return buf.getvalue()


# 가져온 덱의 기대값 - import_pptx.extract → to_deck 을 직접 돌려 맞춘 값(정적 확인). 요소 순서 = spTree 순서(표 · 사각형 · 타원 · 화살표)
EXPECT = {
    "table": {
        "x": 64, "y": 96, "w": 576, "h": 192,
        "rows": [["합친 칸", "", "**굵게**"], ["", "", "첫 줄\n둘째 줄"], ["가", "나", "다"], ["라", "마", "바"]],
        "colW": [192, 192, 192], "colMode": "manual", "rowH": [48, 48, 48, 48], "size": 19,
        "header": False, "rule": "#00000000", "merge": [[0, 0, 2, 2]],
        "borders": [[0, 0, "R", "#00AA00", 3], [2, 0, "B", "#FF0000", 2], [2, 1, "B", "#0000FF", 1, "dash"]],
        "cellFill": [[0, 0, "#DDEEFF"], [3, 1, "#FFF2CC"], [3, 2, "__ACCENT1_LUM__"]],
    },
    "rect": {"type": "rect", "x": 800, "y": 96, "w": 200, "h": 120, "fill": "#336699", "stroke": "#FF0000", "strokeWidth": 2, "strokeDash": "dash"},
    "ellipse": {"type": "ellipse", "x": 1040, "y": 96, "w": 160, "h": 160, "fill": "#FFCC0080"},
    "arrow": {"type": "arrow", "x1": 800, "y1": 400, "x2": 1100, "y2": 300, "color": "#000000", "width": 2, "head": "end"},
}
ACCENT1_LUM = "#DAE3F3"  # accent1 4472C4 · lumMod 0.2 · lumOff 0.8 (import_pptx._hsl_mod - 정적 확인으로 맞춘 값)
EXPECT["table"]["cellFill"][2][2] = ACCENT1_LUM


def scenario(b64):
    X = json.dumps(EXPECT, ensure_ascii=False)
    PRE = (r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const MIME='application/vnd.openxmlformats-officedocument.presentationml.presentation';
const mkFile=()=>{const u8=Uint8Array.from(atob(window.__B64),c=>c.charCodeAt(0)); return new File([u8],'""" + FILE_NAME + r"""',{type:MIME});};
const setFile=(inp)=>{const dt=new DataTransfer(); dt.items.add(mkFile()); inp.files=dt.files; inp.dispatchEvent(new Event('change',{bubbles:true}));};
""")
    B64 = "window.__B64='" + b64 + "';\n"
    # 슬라이드 편집기 도우미 - S · 요소 · 화면 요소 · 표 칸(rs-cell)을 left/top(덱 좌표)로 찾기 · 누르기
    SL = PRE + "const X=" + X + r""";
const S=window.NexaStudioLink.S; await until(()=>S.deck&&S.deck.slides,15000);
{const iid=sessionStorage.getItem('imp_id'); if(iid) await until(()=>S.id===iid&&S.deck&&S.deck.title==='importpptx',15000);}
const els=()=>(S.deck.slides[S.cur]||{}).elements||[]; const EL=(t)=>els().find(e=>e.type===t);
const E=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const cellAt=(tid,l,t)=>{const h=E(tid); if(!h) return null; return [...h.querySelectorAll('.rs-cell')].find(c=>parseFloat(c.style.left)===l&&parseFloat(c.style.top)===t)||null;};
const down=async(id)=>{const el=E(id); if(!el) return false; const r=el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:r.left+r.width/2,clientY:r.top+r.height/2,pointerId:1,isPrimary:true})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1})); await w(250); return true;};
const KD=(key,o)=>document.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})}));
const esc=async()=>{if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) document.activeElement.blur(); KD('Escape'); await w(150); KD('Escape'); await w(150);};
const pick=(o,ks)=>{const r={}; for(const k of ks) r[k]=o?o[k]:undefined; return r;};
const same=(a,b)=>J(a)===J(b);
"""
    home = [
        {"name": "① 시작 화면 'PPT 파일로 시작' - PPT 파일 고르기(importpptx.pptx) → 올림(/api/project attach) → 이름 · 크기 표시 · 시작용 내용 꺼짐 · 제목 = 파일 이름 · 계획 명령에 --pptx-import · ✕ 로 빼면 명령에서 빠지고 시작용 내용 다시 켜짐",
         "js": B64 + PRE + r"""
const ld=await until(()=>q('#pptFile')&&q('#cmdInit')&&q('#cmdInit').textContent.trim(),15000); if(!ld) return 'home not ready '+J({hash:location.hash,cmd:(q('#cmdInit')||{}).textContent});
const t0=q('#fTitle'); if(t0){ t0.value=''; t0.dispatchEvent(new Event('input',{bubbles:true})); }
setFile(q('#pptFile'));
const up=await until(()=>/importpptx\.pptx · \d+KB/.test(q('#pptName').textContent),15000); const nm=q('#pptName').textContent, st=q('#fStarter').disabled, ti=q('#fTitle').value, clr=!q('#pptClear').hidden;
const pl=await until(()=>/--pptx-import/.test(q('#cmdInit').textContent),8000); const cmd=q('#cmdInit').textContent;
q('#pptClear').click(); const gone=await until(()=>!/--pptx-import/.test(q('#cmdInit').textContent),8000); const st2=q('#fStarter').disabled, nm2=q('#pptName').textContent;
const ok=up&&st===true&&ti==='importpptx'&&clr&&pl&&/new-attach/.test(cmd)&&gone&&st2===false&&/고르지 않음/.test(nm2);
return ok||J({up,nm,st,ti,clr,pl,cmd:cmd.slice(0,400),gone,st2,nm2});"""},
    ]
    steps = [
        {"name": "② 슬라이드 편집기 ☰ › '새 덱…' › 종류 슬라이드 · 'PowerPoint(.pptx)에서 가져오기'(importpptx.pptx) → POST /api/decks import(server._import_pptx → import_pptx --deck) → 창이 닫히고 새 덱(제목 importpptx · 1장 · 요소 4개)이 열림",
         "js": B64 + SL + r"""
const id0=S.id; sessionStorage.removeItem('imp_id');
const lb=q('[data-dk="list"]'); if(!lb) return 'no deck list button';
lb.click(); await w(400); const nb=qa('.menu button').find(b=>/새 덱/.test(b.textContent)); if(!nb) return J({menu:qa('.menu button').map(b=>b.textContent.trim())});
nb.click(); if(!await until(()=>q('.nd-back .nd-kinds button'),8000)) return 'no new-doc dialog';
const kb=q('.nd-back .nd-kinds button.on'); if(!kb||kb.dataset.kind!=='deck'){ const d=q('.nd-back .nd-kinds [data-kind="deck"]'); if(!d) return 'no deck kind'; d.click(); }
if(!await until(()=>q('.nd-back #ndFile')&&q('.nd-back #ndImport'),8000)) return 'no import button';
const lab=q('.nd-back #ndImport').textContent.trim(), acc=q('.nd-back #ndFile').getAttribute('accept');
const reqs=[]; const f0=window.fetch; window.fetch=async(u,o)=>{const s=String(u&&u.url||u); if(s.includes('/api/decks')&&o&&o.body){ try{ const b=JSON.parse(o.body); reqs.push({action:b.action,name:b.name}); }catch(e){} } return f0(u,o);};
setFile(q('.nd-back #ndFile'));
const opened=await until(()=>!q('.nd-back')&&S.id&&S.id!==id0&&S.deck&&S.deck.title==='importpptx'&&E((els()[0]||{}).id),40000); window.fetch=f0;
const err=(q('#ndErr')||{}).textContent||'';
if(opened) sessionStorage.setItem('imp_id',S.id);
const n=S.deck.slides.length, kinds=els().map(e=>e.type);
const ok=opened&&/PowerPoint/.test(lab)&&acc==='.pptx'&&reqs.some(r=>r.action==='import'&&r.name==='importpptx.pptx')&&n===1&&same(kinds,['table','rect','ellipse','arrow']);
return ok||J({opened,lab,acc,reqs,err,id0,id:S.id,title:S.deck&&S.deck.title,n,kinds});"""},
        {"name": "③ 가져온 표 데이터 - 병합 [[0,0,2,2]] · 덮인 칸 '' · 칸 글 두 문단 = '첫 줄\\n둘째 줄' · 굵게 = **굵게** · 칸 선(합친 칸 오른쪽 녹색 3px · (2,0) 아래 빨강 2px 한 번 · (2,1) 아래 파랑 1px dash · noFill 은 없음) · 칸 채움(테마 색 밝기 변형 포함) · header false · rule 투명 · colMode manual · rowH · 글자 19px",
         "js": SL + r"""
if(!sessionStorage.getItem('imp_id')||S.id!==sessionStorage.getItem('imp_id')) return 'imported deck not open '+S.id;
const t=EL('table'); if(!t) return 'no table';
const ks=Object.keys(X.table); const got=pick(t,ks); const bad=ks.filter(k=>!same(got[k],X.table[k]));
const once=!(t.borders||[]).some(b=>b[0]===3&&b[1]===0&&String(b[2]).includes('T'));
return !bad.length&&once||J({bad,got:pick(t,bad),want:pick(X.table,bad),once});"""},
        {"name": "④ 가져온 표 화면(rs-cell) - 칸 9개(12 - 덮인 3) · 합친 칸 384×96 · 채움 #DDEEFF · 오른쪽 3px 녹색 실선 · 맞은편 (0,2) 왼쪽 선 없음 · (2,0) 아래 2px 빨강 · (3,0) 위 선 없음(한 번만) · (2,1) 아래 dashed · (2,2) 아래 투명 · (3,1) 채움 · 굵게 · 두 문단",
         "js": SL + r"""
await until(()=>{const x=EL('table'); return x&&E(x.id)&&cellAt(x.id,384,0)&&E(x.id).querySelectorAll(".rs-cell").length===9;},15000);
const t=EL('table'); if(!t||!E(t.id)) return 'no table on screen';
const all=[...E(t.id).querySelectorAll('.rs-cell')];
const c00=cellAt(t.id,0,0), c02=cellAt(t.id,384,0), c12=cellAt(t.id,384,48), c20=cellAt(t.id,0,96), c21=cellAt(t.id,192,96), c22=cellAt(t.id,384,96), c30=cellAt(t.id,0,144), c31=cellAt(t.id,192,144);
if(![c00,c02,c12,c20,c21,c22,c30,c31].every(Boolean)) return J({cells:all.map(c=>[c.style.left,c.style.top,c.style.width,c.style.height])});
const s=(c)=>c.style; const rgb=(c,k)=>s(c)[k];
const m={n:all.length,mw:s(c00).width,mh:s(c00).height,mbg:s(c00).backgroundColor,mr:[s(c00).borderRightWidth,s(c00).borderRightStyle,s(c00).borderRightColor],l02:s(c02).borderLeftWidth,
 b20:[s(c20).borderBottomWidth,s(c20).borderBottomStyle,s(c20).borderBottomColor],t30:s(c30).borderTopWidth,b21:[s(c21).borderBottomStyle,s(c21).borderBottomColor],b22:s(c22).borderBottomColor,bg31:s(c31).backgroundColor,
 bold:/<(b|strong)[\s>]|font-weight:\s*(bold|[6-9]00)/.test(c02.innerHTML)&&!/\*\*/.test(c02.textContent), two:(c12.querySelector('.rs-ct')||c12).textContent.replace(/​/g,'')};
const ok=m.n===9&&m.mw==='384px'&&m.mh==='96px'&&m.mbg==='rgb(221, 238, 255)'&&m.mr[0]==='3px'&&m.mr[1]==='solid'&&m.mr[2]==='rgb(0, 170, 0)'&&!m.l02
 &&m.b20[0]==='2px'&&m.b20[1]==='solid'&&m.b20[2]==='rgb(255, 0, 0)'&&!m.t30&&m.b21[0]==='dashed'&&m.b21[1]==='rgb(0, 0, 255)'&&/rgba\(0, 0, 0, 0\)|transparent/.test(m.b22)&&m.bg31==='rgb(255, 242, 204)'&&m.bold&&m.two==='첫 줄\n둘째 줄';
return ok||J(m);"""},
        {"name": "⑤ 빈 도형 · 선이 요소로 - 사각형(채움 #336699 · 빨강 2px dash) · 타원(#FFCC0080 · 테두리 없음) · 화살표(800,400→1100,300 · 검정 2px · 머리 end) · 화면에 있고 하나씩 눌러 고를 수 있음",
         "js": SL + r"""
const out={}; const bad=[];
for(const k of ['rect','ellipse','arrow']){ const e=EL(k); if(!e){ bad.push(k+':none'); continue; } const ks=Object.keys(X[k]); const g=pick(e,ks); const d=ks.filter(x=>!same(g[x],X[k][x])); if(d.length) bad.push(k+':'+J({got:pick(e,d),want:pick(X[k],d)})); if(k==='ellipse'&&e.stroke) bad.push('ellipse stroke '+e.stroke);
 await esc(); const dom=!!E(e.id); const dn=await down(e.id); out[k]={id:e.id,dom,sel:S.sel}; if(!dom||!dn||S.sel!==e.id) bad.push(k+':select '+J(out[k])); }
await esc();
return !bad.length||J({bad,out});"""},
        {"name": "⑥ 빈 사각형에 단 PPTX 댓글 → 그 요소 앵커(anchor.el = 사각형 id) · 글 · 작성자 '점검' · 화면 표지(#cmtMarks · style left/top = 덱 좌표)가 사각형 오른쪽 위(±4px)",
         "js": SL + r"""
localStorage.removeItem('nexa-cmtMarks');
const r=EL('rect'); const cs=S.deck.slides[S.cur].comments||[]; const c=cs[0]||{};
const a=c.anchor||{}; const mk=await until(()=>q('#cmtMarks .nx-cmt-mark[data-t="'+c.id+'"]'),5000);
const m=q('#cmtMarks .nx-cmt-mark[data-t="'+c.id+'"]');
const dx=m&&r?Math.round(parseFloat(m.style.left)-(r.x+r.w)):null, dy=m&&r?Math.round(parseFloat(m.style.top)-r.y):null;
const ok=!!r&&cs.length===1&&a.el===r.id&&c.text==='""" + COMMENT_TEXT + r"""'&&c.author==='점검'&&!!mk&&Math.abs(dx)<=4&&Math.abs(dy)<=4;
return ok||J({rid:r&&r.id,n:cs.length,c,mk:!!mk,dx,dy});"""},
        {"name": "⑦ 정리 - 가져온 덱 지우기(POST /api/decks delete → 휴지통)",
         "js": r"""const id=sessionStorage.getItem('imp_id'); if(!id) return true;
const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})}); sessionStorage.removeItem('imp_id');
return r.status===200||('delete '+r.status);"""},
    ]
    return {"base": "http://127.0.0.1:5667", "timeout": 600, "ignoreErrors": "api/engine( |$)", "pages": [
        {"url": "/studio/home.html#new", "wait": 2000, "steps": home},
        {"url": "/studio/#tbltest/1", "wait": 3000, "steps": steps},
    ]}


def main():
    data = build_pptx()
    if "--pptx" in sys.argv:
        p = Path(sys.argv[sys.argv.index("--pptx") + 1])
        p.write_bytes(data)
        print("pptx", p, len(data))
        return
    doc = scenario(base64.b64encode(data).decode("ascii"))
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", OUT, f"pptx {len(data)} bytes")


if __name__ == "__main__":
    main()
