# 시트 차트 · 셀 단위 삽입 · 표 → 범위 필터 · 칸 일부 글자 서식(feat/sheet-chart - b1899b8 시트 차트 · 48b487c XLSX 차트 · cfa8d1b 표 → 범위 필터 지움 ·
#   36b6e4e 셀 단위 삽입·삭제 · ab7e866 runs 왕복) → studio/tests/scenarios/sheetchart_test.json
#   ① S1 탭 A1(한 칸 = 이어진 데이터 A1:C4) → 도구줄 📊 차트 ▾ 세로 막대 → drawings[0] · SVG 막대 6 · #chartRng 자리 · 칸 메뉴 넣기 › 차트 넣기… · 차트 오른쪽 클릭 메뉴
#   ② 실제 키로 B2 999 → SVG 다시 그림 · 실행 취소 → 처음 막대
#   ③ 틀 고정 C3 → 차트 층 10 · #chartRng 조각 4개 · 같은 프레임 스크롤 sweep(panelayers 방식) / 실제 마우스로 끌기 · 크기 → 실행 취소
#   ④ 속성 패널 - 종류 · 제목 · 범위(소문자 a1:b4) · 행/열 바꾸기 · 계열 색 → 되돌리면 처음과 같음
#   ⑤ 열 B 전체 Ctrl++ → range A1:D4 · at E1(서버 sheet_struct 도 같음) → B 열 채우면 막대 9
#   ⑥ 행·열 ▾ 셀 삽입…(창 - 기본 아래로 밀기 · 0.26.40): A1:D1(차트 범위 열 전체 → A2:D5) · B3:C3(일부 열 → 범위 그대로) · 병합 I7:J7 에 걸치면 알림(막음) - 서버 저장본도 같음 · 실행 취소
#   ⑦ XLSX 내보내기(브라우저에서 zip 풀어 chart1.xml c:f = 'S1'!$B$1 … · 앵커) / 다시 가져오기 = 같은 차트 개체 · runs 그대로
#   ⑧ 표 탭 Ctrl+L → 요약 행 → 필터로 3행 가림 → 범위로 변환 → 필터 없음(머리 ▼ 0) · 3행 다시 보임 · SUBTOTAL = 10
#   ⑨ 서식 탭 runs 칸 화면 span · 글을 바꾸면 runs 버림(같은 글은 그대로) / 코드로 만든 rich text xlsx(base64) 서버 가져오기 → runs · 내보내기 → 다시 가져오기 runs 그대로
#   ⑩ 정리
# 덱 = zsheetchart(이 시나리오 전용 · 탭 S1 표 서식). 서버 API + 화면 - /api/clip-* 은 쓰지 않는다.
# ⚠ Office: ⑦-2(차트가 든 XLSX 다시 가져오기)는 그리기 파트가 있어 서버 sheet_import.import_drawings 가 Excel(COM)을 띄울 수 있다 -
#   서버를 NEXA_SLIDE_NO_OFFICE=1 로 띄워 돌린다(verify.py 기본은 켬 · clipx_run.py 는 부른 셸 환경을 물려받으므로 NEXA_SLIDE_NO_OFFICE=1 을 주고 부른다).
#   --no-office-step 이면 ⑦-2 를 빼고 만든다. ⑨ 의 rich text xlsx 는 그리기 파트가 없어 Excel 을 띄우지 않는다.
# 기대값(2026-12-21 · 서버 · 브라우저 없이): SVG(막대 높이 · 글 · 선 · 점) = node 로 sheetchart.js rangeData + svg(render.js elChart) 실측 ·
#   구조 작업 칸 · 범위 = sheet_struct.apply 실측(insertCols · insertCellsDown) · chart1.xml c:f · 앵커 · 다시 가져오기 = sheet_chart.add_chart(xlsxwriter in_memory ·
#   export_xlsx 와 같은 mdw 8 · 행 22px) → sheet_import.import_xlsx(BytesIO) 실측 · runs = 아래 RICH_XLSX → sheet_import.import_xlsx 실측 ·
#   runs 내보내기 → 다시 가져오기는 실측 안 함(export_xlsx.export 가 OS 임시 폴더를 쓴다 - 코드 + 충실도 시험 rich_check 근거) · 화면 span = sheet.js runsHtml 코드.
# 쪽: P0 덱 만들기 → P1 ⓪~⑨ → P2 ⑩ 정리
#   python mk_sheetchart.py [--out <json>] [--no-office-step]
import base64
import io
import json
import sys
import zipfile
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "sheetchart_test.json"
NO_OFFICE_STEP = "--no-office-step" in sys.argv
DID = "zsheetchart"

# ---------------------------------------------------------------- 덱(처음 상태)
T0 = {"A1": "분기", "B1": "매출", "C1": "비용", "A2": "1분기", "B2": 100, "C2": 50, "A3": "2분기", "B3": 200, "C3": 80, "A4": "3분기", "B4": 300, "C4": 120}
T3 = {"A1": "품목", "B1": "수량", "A2": "사과", "B2": 3, "A3": "배", "B3": 5, "A4": "감", "B4": 2}
RUNS = {"A1": {"v": "굵게 보통 빨강", "runs": [{"t": "굵게", "b": True}, {"t": " 보통 "}, {"t": "빨강", "i": True, "c": "#FF0000"}]},
        "A2": {"v": "밑줄취소큰글2", "runs": [{"t": "밑줄취소", "u": True, "s": True}, {"t": "큰글", "size": 16, "font": "Arial"}, {"t": "2", "sup": True}]},
        "A3": "그냥 글"}  # RICH_XLSX 를 sheet_import.import_xlsx 로 읽은 칸(실측)
DECK = {"id": DID, "title": "시트 차트", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t1", "name": "S1", "size": {"rows": 200, "cols": 60}, "cells": {**T0, "H7": "병합"}, "merges": ["H7:I7"]},
    {"id": "t2", "name": "표", "cells": T3},
    {"id": "t3", "name": "서식", "cols": {"A": 240}, "cells": RUNS},  # A 열을 넓혀 글이 넘치지 않게(넘침 조각은 runs 없이 한 덩어리 - sheet.js runsHtml)
]}
SS = ["sc_imp", "sc_rich", "sc_rich2"]

# ---------------------------------------------------------------- 차트 기대
D1 = {"type": "chart", "id": "chart1", "chart": "column", "range": "A1:C4", "at": "D1", "dx": 16, "dy": 0, "w": 480, "h": 288}  # 넣기(sheetchart.js insert)
D5 = {**D1, "range": "A1:D4", "at": "E1"}  # ⑤ 열 B 삽입 뒤(sheet_struct.apply insertCols 실측 = sheet.js shiftAxis)
KINDS = ["▮▮세로 막대", "▮누적 세로 막대", "▮%세로 100%", "▬가로 막대", "▬▬누적 가로", "▬%가로 100%", "⟋꺾은선", "◢영역", "▮⟋콤보 막대+선", "◔원형", "◎도넛"]  # render.js CHART_KINDS 아이콘+이름
KEYS = ["column", "stackedColumn", "stackedColumn100", "bar", "stackedBar", "stackedBar100", "line", "area", "combo", "pie", "doughnut"]
AX = ["0", "100", "200", "300"]
CAT = ["1분기", "2분기", "3분기"]


def sv(bars=None, lrect=0, poly=0, circ=0, texts=None, w=480, h=288):  # SVG 요약(node 실측) - 막대 = rx 없는 rect 의 height · 범례 표식 = rx 있는 rect
    return {"bars": bars or [], "lrect": lrect, "poly": poly, "circ": circ, "texts": texts or [], "w": str(w), "h": str(h)}


SV1 = sv(["77.47", "38.73", "154.93", "61.97", "232.4", "92.96"], 2, texts=["매출", "비용", *AX, *CAT])
SV2 = sv(["232.17", "11.62", "46.48", "18.59", "69.72", "27.89"], 2, texts=["매출", "비용", "0", "200", "400", "600", "800", "1,000", *CAT])
SV4A = sv(lrect=2, poly=2, circ=6, texts=["매출", "비용", *AX, *CAT])
SV4B = sv(lrect=2, poly=2, circ=6, texts=["매출 추이", "매출", "비용", *AX, *CAT])
SV4C = sv(lrect=0, poly=1, circ=3, texts=["매출 추이", *AX, *CAT])
SV4D = sv(lrect=3, poly=3, circ=3, texts=["매출 추이", *CAT, *AX, "매출"])
SV5A = sv(["77.47", "38.73", "154.93", "61.97", "232.4", "92.96"], 3, texts=["계열 1", "매출", "비용", *AX, *CAT])
SV5B = sv(["23.24", "77.47", "38.73", "30.99", "154.93", "61.97", "38.73", "232.4", "92.96"], 3, texts=["이익", "매출", "비용", *AX, *CAT])
SV6B = sv(["34.86", "116.2", "58.1", "92.96", "46.48", "232.4", "139.44"], 3, texts=["이익", "매출", "비용", "0", "50", "100", "150", "200", *CAT])

# ---------------------------------------------------------------- 구조 작업 기대(sheet_struct.apply 실측)
T5 = {"A1": "분기", "C1": "매출", "D1": "비용", "A2": "1분기", "C2": 100, "D2": 50, "A3": "2분기", "C3": 200, "D3": 80, "A4": "3분기", "C4": 300, "D4": 120, "I7": "병합"}
T5B = {**T5, "B1": "이익", "B2": 30, "B3": 40, "B4": 50}
T6A = {"A2": "분기", "C2": "매출", "D2": "비용", "A3": "1분기", "C3": 100, "D3": 50, "A4": "2분기", "C4": 200, "D4": 80, "A5": "3분기", "C5": 300, "D5": 120, "I7": "병합",
       "B2": "이익", "B3": 30, "B4": 40, "B5": 50}  # A1:D1 아래로 밀기
T6B = {"A1": "분기", "C1": "매출", "D1": "비용", "A2": "1분기", "C2": 100, "D2": 50, "A3": "2분기", "C4": 200, "D3": 80, "A4": "3분기", "C5": 300, "D4": 120, "I7": "병합",
       "B1": "이익", "B2": 30, "B4": 40, "B5": 50}  # B3:C3 아래로 밀기
MERGE6 = ["I7:J7"]

# ---------------------------------------------------------------- ⑦ XLSX 기대(add_chart in_memory + import_xlsx 실측)
CF = ["'S1'!$B$1", "'S1'!$A$2:$A$4", "'S1'!$B$2:$B$4", "'S1'!$C$1", "'S1'!$A$2:$A$4", "'S1'!$C$2:$C$4", "'S1'!$D$1", "'S1'!$A$2:$A$4", "'S1'!$D$2:$D$4"]
FROM = ["4", "152400", "0", "0"]  # at E1 · dx 16px(×9525) · dy 0 - from(col · colOff · row · rowOff)

# ---------------------------------------------------------------- ⑨ rich text 견본 xlsx(코드로 만든 XML - 바이트는 여기서 · 날짜 고정이라 늘 같은 글)
_CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
       '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
       '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
       '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
       '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
       '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>')
_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
_WB = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
       'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="서식" sheetId="1" r:id="rId1"/></sheets></workbook>')
_WBR = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
_SH = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
       '<row r="1"><c r="A1" t="s"><v>0</v></c></row><row r="2"><c r="A2" t="s"><v>1</v></c></row><row r="3"><c r="A3" t="s"><v>2</v></c></row></sheetData></worksheet>')


def _rpr(extra, sz="11", color='<color theme="1"/>', font="Calibri"):  # 엑셀이 쓰는 꼴 - 조각마다 글꼴 전부(기본과 같은 크기 · 글꼴 · 테마 글자색은 가져오기가 적지 않는다)
    return f'<rPr>{extra}<sz val="{sz}"/>{color}<rFont val="{font}"/><family val="2"/></rPr>'


_RED, _SUP = '<color rgb="FFFF0000"/>', '<vertAlign val="superscript"/>'
_SS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="3" uniqueCount="3">'
       + '<si><r>' + _rpr('<b/>') + '<t>굵게</t></r><r>' + _rpr('') + '<t xml:space="preserve"> 보통 </t></r><r>' + _rpr('<i/>', color=_RED) + '<t>빨강</t></r></si>'
       + '<si><r>' + _rpr('<u/><strike/>') + '<t>밑줄취소</t></r><r>' + _rpr('', sz='16', font='Arial') + '<t>큰글</t></r><r>' + _rpr(_SUP) + '<t>2</t></r></si>'
       + '<si><t>그냥 글</t></si></sst>')
_STY = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="1"><font><sz val="11"/><color theme="1"/><name val="Calibri"/><family val="2"/><scheme val="minor"/></font></fonts>'
        '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


def rich_xlsx():
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as z:
        for n, s in [("[Content_Types].xml", _CT), ("_rels/.rels", _RELS), ("xl/workbook.xml", _WB), ("xl/_rels/workbook.xml.rels", _WBR),
                     ("xl/worksheets/sheet1.xml", _SH), ("xl/sharedStrings.xml", _SS), ("xl/styles.xml", _STY)]:
            zi = zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, s.encode("utf-8"))
    return bio.getvalue()


RICH_B64 = base64.b64encode(rich_xlsx()).decode("ascii")
# 화면 - sheet.js runsHtml 꼴(조각마다 span · 서식 없는 조각은 글 그대로)
HTML_A1 = '<span style="font-weight:700">굵게</span> 보통 <span style="font-style:italic;color:#FF0000">빨강</span>'
HTML_A2 = ('<span style="text-decoration:underline line-through">밑줄취소</span><span style="font-size:16pt;font-family:\'Arial\'">큰글</span>'
           '<span style="vertical-align:super;font-size:smaller">2</span>')


def jd(o):
    return json.dumps(o, ensure_ascii=False)


def sub(js, **kw):
    for k, v in kw.items():
        js = js.replace("__" + k + "__", v if isinstance(v, str) and k.startswith("S_") else jd(v))
    return js


MAKE = sub(r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put(__DID__,__DECK__);
for (const k of __SS__) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-'+__DID__);
return a===200||'put '+a;""", DID=DID, DECK=DECK, SS=SS)

# 공용 - 모든 단계 앞(mk_xlsx2 도우미 + 차트 · 사분면 층(mk_panelayers sweep) · zip 풀기)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o); const R2=(v)=>Math.round(v*100)/100;
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#grid tbody')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED(), DID=__DID__, W=q('#gridWrap'), TOL=1, Zm=()=>N.zoom();
const SK=(o)=>Array.isArray(o)?o.map(SK):o&&typeof o==='object'?Object.keys(o).sort().reduce((a,k)=>(a[k]=SK(o[k]),a),{}):o; const JK=(o)=>J(SK(o));
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const SH=(id)=>S.deck.sheets[id?TI(id):S.ti];
const raw=(k,id)=>{const s=SH(id); const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(k,id)=>{const c=raw(k,id); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const PC=(c)=>c&&typeof c==='object'?c:{v:c};
const PCS=(cs)=>{const o={}; for(const k of Object.keys(cs||{})) o[k]=PC(cs[k]); return o;};
const rc=(k)=>{const m=k.match(/^([A-Z])(\d+)$/); return [+m[2]-1, m[1].charCodeAt(0)-65];};
const tdn=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const td=(k)=>{const [r,c]=rc(k); return tdn(r,c);};
const CV=(k)=>{const e=td(k); return e&&e.querySelector('.cv');};
const CS=(e)=>e?getComputedStyle(e):{};
const box=(e)=>e.getBoundingClientRect();
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(300); } return X.sheet().id===id; };
const sel=async(k)=>{ if(S.edit) X.endEdit(true); const [r,c]=rc(k); X.selectCell(r,c); await w(150); };
const away=async()=>{ if(S.edit) X.endEdit(true); X.selectCell(9,6); await w(250); };
const put=async(k,t)=>{ await sel(k); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const srv=async(id)=>await (await fetch('/api/deck/'+(id||DID),{cache:'no-store'})).json();
const post=async(u,b)=>await (await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})})).json();
const TOAST=()=>{const t=q('#toast'); return t?t.textContent:null;};
const clrT=()=>{const t=q('#toast'); if(t){ t.textContent=''; t.classList.remove('show'); }};
const closeM=()=>qa('.menu').forEach(m=>m.remove());
const lastMenu=()=>{const ms=qa('.menu:not(.nx-color)'); return ms[ms.length-1]||null;};
const MENU=()=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].map(b=>b.textContent):null;};
const MHEAD=()=>{const m=lastMenu(), h=m&&m.querySelector('.h'); return h?h.textContent:null;};
const MBTN=(t)=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].find(b=>b.textContent.replace(/^✓ /,'').replace(/›$/,'')===t)||null:null;};
const MCLICK=async(t)=>{const b=MBTN(t); if(b) b.click(); await w(250); return !!b;};
const dataM=async()=>{ closeM(); if(S.edit) X.endEdit(true); q('#xData').click(); await w(250); return MENU(); };
const tool=async(t)=>{ closeM(); if(S.edit) X.endEdit(true); const b=q('#tools button[data-t="'+t+'"]'); if(!b) return null; b.click(); await w(250); return MENU(); };
const undo=async(n)=>{ for(let i=0;i<(n||1);i++){ q('#undoBtn').click(); await w(300); } };
const dr=(id)=>q('#draws .drw[data-did="'+(id||'chart1')+'"]');
const CD=()=>((SH('t1').drawings)||[])[0]||null;
const SV=(id)=>{const e=dr(id), s=e&&e.querySelector('svg'); if(!s) return null; return {bars:[...s.querySelectorAll('rect:not([rx])')].map(x=>x.getAttribute('height')), lrect:s.querySelectorAll('rect[rx]').length, poly:s.querySelectorAll('polyline').length, circ:s.querySelectorAll('circle').length, texts:[...s.querySelectorAll('text')].map(t=>t.textContent), w:s.getAttribute('width'), h:s.getAttribute('height')};};
const unsel=async()=>{ document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await w(250); return !(S.drawSel&&S.drawSel.size); };
const pick=async(id)=>{ const e=dr(id), b=box(e), cx=b.left+b.width/2, cy=b.top+b.height/2; e.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:cx,clientY:cy})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:cx,clientY:cy})); await w(300); return S.drawSel?[...S.drawSel]:[]; };
const se=()=>q('#drawHandle')||q('#drawHandles [data-nxh="se"]');
const rng=()=>{const e=q('#chartRng'); return e&&!e.hidden?e:null;};
const P1=(s)=>JK({cells:PCS(s.cells),drawings:s.drawings,merges:s.merges});
const scr=async(l,t)=>{ W.scrollLeft=l; W.scrollTop=t; W.dispatchEvent(new Event('scroll')); await w(300); };
const QQ=(e)=>{ const L=e&&e.parentElement; return L&&L.classList.contains('pq')?L.dataset.q:(L?'#'+L.id:'-'); };
const dQ=(r,c,fz)=>`${r<fz.r?1:0}${c<fz.c?1:0}`;
const split=(g,fz)=>{ const o=[]; for(const [r1,r2] of [[g.r1,Math.min(g.r2,fz.r-1)],[Math.max(g.r1,fz.r),g.r2]]) for(const [c1,c2] of [[g.c1,Math.min(g.c2,fz.c-1)],[Math.max(g.c1,fz.c),g.c2]]) if(r1<=r2&&c1<=c2) o.push({q:dQ(r1,c1,fz),r1,c1,r2,c2}); return o; };
const vis=(els)=>els.filter(e=>e&&!e.hidden&&getComputedStyle(e).display!=='none');
const byQ=(els)=>{ const o={}; for(const e of els) o[QQ(e)]=e; return o; };
const ltrb=(e,a,b)=>{ const x=box(e), A=box(a), B=box(b||a); return [x.left-A.left,x.top-A.top,x.right-B.right,x.bottom-B.bottom]; };
const absF=(e,qq)=>()=>{ const x=box(e); return [x.left+(qq[1]==='1'?0:W.scrollLeft), x.top+(qq[0]==='1'?0:W.scrollTop)]; };
const pieceSpecs=(els,g,fz,tag,ex)=>{ const pk=(qq)=>byQ(els)[qq]; return split(g,fz).flatMap(p=>[{k:tag+p.q, e:ex, f:()=>{ const e=pk(p.q), a=tdn(p.r1,p.c1), b=tdn(p.r2,p.c2); return e&&a&&b?ltrb(e,a,b):null; }}, {k:tag+p.q+'@abs', f:()=>{ const e=pk(p.q); return e?absF(e,p.q)():null; }}]); };
const SL=[0,37,150,300], ST=[0,53,200,420];
const sweep=async(specs)=>{ await scr(0,0); const base={}, bad=[];
  for(const s of specs){ const v=s.f(); if(!v){ bad.push({k:s.k,miss:'base'}); continue; } base[s.k]=v; if(s.e&&s.e.some((x,i)=>Math.abs(v[i]-x*Zm())>TOL)) bad.push({k:s.k,exp:s.e,got:v.map(R2)}); }
  const seen=[];
  for(const sl of SL) for(const st of ST){ W.scrollLeft=sl; W.scrollTop=st; const a=[W.scrollLeft,W.scrollTop]; seen.push(a);
    for(const s of specs){ if(!base[s.k]) continue; const v=s.f(); if(!v){ bad.push({k:s.k,sl:a[0],st:a[1],miss:1}); continue; } const d=v.map((x,i)=>R2(x-base[s.k][i])); if(Math.max(...d.map(Math.abs))>TOL) bad.push({k:s.k,sl:a[0],st:a[1],d}); } }
  await scr(0,0); const moved=seen.some(s=>s[0]>=100)&&seen.some(s=>s[1]>=150);
  return {ok:bad.length===0&&moved&&specs.length>0, nbad:bad.length, bad:bad.slice(0,8), moved, n:specs.length}; };
const unz=async(buf,want)=>{ const u=new Uint8Array(buf), dv=new DataView(buf); let e=u.length-22; while(e>=0&&dv.getUint32(e,true)!==0x06054b50) e--; if(e<0) return null;
  const n=dv.getUint16(e+10,true); let p=dv.getUint32(e+16,true); const files={}, names=[];
  for(let i=0;i<n;i++){ const m=dv.getUint16(p+10,true), cs=dv.getUint32(p+20,true), nl=dv.getUint16(p+28,true), xl=dv.getUint16(p+30,true), cl=dv.getUint16(p+32,true), lo=dv.getUint32(p+42,true);
    const name=new TextDecoder().decode(u.subarray(p+46,p+46+nl)); names.push(name);
    if(want.includes(name)){ const ln=dv.getUint16(lo+26,true), lx=dv.getUint16(lo+28,true), d=u.slice(lo+30+ln+lx,lo+30+ln+lx+cs); let b=d;
      if(m===8){ const st=new Blob([d]).stream().pipeThrough(new DecompressionStream('deflate-raw')); b=new Uint8Array(await new Response(st).arrayBuffer()); } files[name]=new TextDecoder().decode(b); }
    p+=46+nl+xl+cl; }
  return {names,files}; };
const b64=(buf)=>{ const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
""".replace("__DID__", jd(DID))
# 실제 마우스(CDP) - cdpJs 가 지금 자리를 재어 돌려준다(mk_panelayers 와 같은 꼴)
MS = r"""const M=(type,x,y,b)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),button:type==='mouseMoved'&&!b?'none':'left',buttons:b?1:0,clickCount:1,modifiers:0},wait:type==='mouseReleased'?400:40});
const mid=(e)=>{ const b=box(e); return [b.left+b.width/2,b.top+b.height/2]; };
const drag=(a,b,n)=>{ const ev=[M('mouseMoved',a[0],a[1],0),M('mousePressed',a[0],a[1],1)]; for(let i=1;i<=(n||6);i++) ev.push(M('mouseMoved',a[0]+(b[0]-a[0])*i/(n||6),a[1]+(b[1]-a[1])*i/(n||6),1)); ev.push(M('mouseReleased',b[0],b[1],0)); return J(ev); };
"""


def key(k, code, vk, mods=0, typ="rawKeyDown", text=None):
    d = {"type": typ, "key": k, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}
    if text:
        d["text"] = text
    up = {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}
    return [{"method": "Input.dispatchKeyEvent", "params": d, "wait": 40}, {"method": "Input.dispatchKeyEvent", "params": up, "wait": 200}]


TYPE999 = key("9", "Digit9", 57, 0, "keyDown", "9") * 3 + key("Enter", "Enter", 13)

# ---------------------------------------------------------------- P1
S0 = sub(r"""await tab('t1'); N.setZoom(1); await w(300); await saved(); const r={};
r.tabs=S.deck.sheets.map(s=>s.name); const C=window.NexaSheetChart; r.nx=C?['splitRef','refText','rangeData','dataOf','svg','html','ownRange','insert','menu','propsHtml','change','act','menuExtra'].filter(k=>typeof C[k]!=='function'):['NexaSheetChart'];
const b=q('#tools button[data-t="chart"]'); r.btn=b&&b.textContent; r.dr=(SH('t1').drawings||[]).length; r.u=S.undo.length; r.z=Zm(); r.rng=!rng();
return (J(r.tabs)===J(['S1','표','서식'])&&!r.nx.length&&r.btn==='📊 차트 ▾'&&r.dr===0&&r.z===1&&r.rng)||J(r);""")

# ① 넣기 - A1 한 칸 → 이어진 데이터 A1:C4 · 세로 막대 · 오른쪽 위 옆 칸 D1(+16px) · 480×288 · 고른 상태 · 범위 테두리
S1A = sub(r"""await tab('t1'); await unsel(); const u0=S.undo.length; const r={}; await sel('A1');
r.m=await tool('chart'); r.h=MHEAD(); clrT(); await MCLICK('▮▮세로 막대'); await w(500);
r.t=TOAST(); r.d=JK(SH().drawings); r.sel=S.drawSel?[...S.drawSel]:[]; r.du=S.undo.length-u0;
const e=dr('chart1'); r.cls=e?[e.classList.contains('chart'),e.classList.contains('on'),/A1:C4/.test(e.title)]:null; r.pos=e?ltrb(e,td('D1')).slice(0,2).map(R2):null; r.sv=JK(SV());
const cr=rng(); r.rng=cr?ltrb(cr,td('A1'),td('C4')).map(R2):null; r.rc=cr&&[CS(cr).borderTopColor,CS(cr).borderTopWidth,QQ(cr)]; r.px=qa('.q-chartRng').length;
await saved(); r.srv=JK((await srv()).sheets[0].drawings);
const near=(a,b)=>!!a&&a.every((v,i)=>Math.abs(v-b[i])<=TOL);
return (J(r.m)===J(__KINDS__)&&r.h==='차트 넣기 - 고른 범위로'&&r.t==='A1:C4 로 차트를 넣었습니다 - 값을 고치면 차트도 다시 그려집니다(속성 패널에서 종류 · 제목 · 범위)'
 &&r.d===JK([__D1__])&&J(r.sel)===J(['chart1'])&&r.du===1&&J(r.cls)===J([true,true,true])&&near(r.pos,[16,0])&&r.sv===JK(__SV1__)
 &&near(r.rng,[-1,-1,0,0])&&J(r.rc)===J(['rgb(123, 79, 196)','2px','00'])&&r.px===0&&r.srv===JK([__D1__]))||J(r);""", KINDS=KINDS, D1=D1, SV1=SV1)

# ① 칸 메뉴 넣기 › 차트 넣기… → 같은 종류 목록(넣지 않고 닫음) · 차트를 골라 오른쪽 클릭 → 차트 종류 › (지금 종류 ✓) · 행/열 바꾸기 · Esc → 고르기 풀림 · 범위 테두리 숨김
S1B = sub(r"""await tab('t1'); const r={}; const u0=S.undo.length;
const ctx=(e)=>{ const b=box(e); e.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:b.left+b.width/2,clientY:b.top+b.height/2,button:2})); };
await unsel(); await sel('A1'); closeM(); ctx(td('A1')); await w(250); r.cm=(MENU()||[]).includes('넣기›'); await MCLICK('넣기'); r.sub=MENU(); await MCLICK('차트 넣기…'); r.k=MENU(); r.kh=MHEAD(); closeM();
r.pk=await pick('chart1'); ctx(dr('chart1')); await w(300); r.dm=MENU(); r.has=['차트 종류›','행/열 바꾸기'].map(t=>(r.dm||[]).includes(t)); await MCLICK('차트 종류'); r.ks=MENU(); closeM();
r.n=(SH().drawings||[]).length; r.du=S.undo.length-u0; r.off=await unsel(); r.rngHid=!rng();
return (r.cm&&!!r.sub&&r.sub.includes('차트 넣기…')&&J(r.k)===J(__KINDS__)&&r.kh==='차트 넣기 - 고른 범위로'&&J(r.pk)===J(['chart1'])&&J(r.has)===J([true,true])
 &&!!r.ks&&r.ks.includes('✓ ▮▮세로 막대')&&r.ks.includes('⟋꺾은선')&&r.n===1&&r.du===0&&r.off&&r.rngHid)||J(r);""", KINDS=KINDS)

# ② 실제 키 999 + Enter 를 B2 에 → 값 999 · SVG 다시 그림(막대 높이 · 축 눈금 = node 실측) · 차트 모형 그대로 → 실행 취소 → 100 · 처음 막대
S2 = sub(r"""const r={}; await until(()=>V('B2')===999,3000); await w(300); r.v=V('B2'); r.sv=JK(SV()); r.d=JK(CD()); r.du=S.undo.length-window.__scU;
await saved(); r.srv=(await srv()).sheets[0].cells.B2;
await undo(1); await until(()=>V('B2')===100,3000); await w(300); r.v2=V('B2'); r.sv2=JK(SV());
return (r.v===999&&r.sv===JK(__SV2__)&&r.d===JK(__D1__)&&r.du===1&&(r.srv===999||(r.srv&&r.srv.v===999))&&r.v2===100&&r.sv2===JK(__SV1__))||J(r);""", SV1=SV1, SV2=SV2, D1=D1)
S2C = r"""await tab('t1'); await unsel(); await scr(0,0); X.selectCell(1,1); await w(200); window.__scU=S.undo.length; ED().focus(); await w(150); return '[]';"""

# ③ 틀 고정 C3(도구줄 ❄) → 차트(D1 · 위 띠) 층 .drw-q 10 · 고르면 #chartRng 조각 4개(11 첫 조각 · 덧 조각 .q-chartRng 3) · 같은 프레임 sweep(칸과의 차 그대로) · 다시 ❄ 로 풀기
S3A = r"""await tab('t1'); await unsel(); await scr(0,0); const r={}; X.selectCell(2,2); await w(200); await tool('freeze'); await w(600); r.fz=SH().freeze;
const FZ={r:2,c:2}; r.sel=await pick('chart1'); const e=dr('chart1'); r.lay=e&&e.closest('.drw-q')&&e.closest('.drw-q').dataset.q;
const ps=vis([q('#chartRng'),...qa('.q-chartRng')]), o=byQ(ps); r.n=ps.length; r.qs=Object.keys(o).sort(); r.first=QQ(q('#chartRng')); r.cl=qa('.q-chartRng').map(x=>[x.classList.contains('pq-x'),!!x.id]);
r.s=await sweep([{k:'chart', e:[16,0], f:()=>e&&tdn(0,3)?ltrb(e,tdn(0,3)).slice(0,2):null},{k:'chart@abs', f:absF(e,'10')},...pieceSpecs(ps,{r1:0,c1:0,r2:3,c2:2},FZ,'rng',[-1,-1,0,0])]);
await unsel(); r.hid=!rng()&&qa('.q-chartRng').filter(x=>!x.hidden).length===0; X.selectCell(2,2); await w(200); await tool('freeze'); await w(600); r.fz2=SH().freeze===undefined; r.lay2=dr('chart1').parentElement.id;
return (r.fz==='C3'&&J(r.sel)===J(['chart1'])&&r.lay==='10'&&r.n===4&&J(r.qs)===J(['00','01','10','11'])&&r.first==='11'&&r.cl.length===3&&r.cl.every(c=>c[0]&&!c[1])&&r.s.ok&&r.hid&&r.fz2&&r.lay2==='draws')||J(r);"""

# ③ 실제 마우스로 차트 가운데를 (+40, +24) 끌기 → 화면에서 그만큼(격자 8px 맞춤 ±8) · 크기 그대로 · at/dx/dy 가 놓인 자리와 맞음 · 고른 채 · 범위 테두리 A1:C4 그대로 · 실행 취소 1
S3B_CDP = r"""await tab('t1'); await unsel(); await scr(0,0); X.selectCell(5,1); await w(200); const e=dr('chart1'), b=box(e); window.__scD=[b.left,b.top]; window.__scU=S.undo.length; window.__scD0=JK(CD()); const m=mid(e); return drag(m,[m[0]+40,m[1]+24],6);"""
S3B = r"""await w(300); const e=dr('chart1'), b=box(e), a=window.__scD, d=CD(); const r={dx:R2(b.left-a[0]),dy:R2(b.top-a[1]),d:{at:d.at,dx:d.dx,dy:d.dy,w:d.w,h:d.h},sel:S.drawSel?[...S.drawSel]:[],du:S.undo.length-window.__scU};
r.fit=td(d.at)?ltrb(e,td(d.at)).slice(0,2).map((v,i)=>R2(v-[d.dx,d.dy][i])):null; const cr=rng(); r.rng=cr?ltrb(cr,td('A1'),td('C4')).map(R2):null;
return (Math.abs(r.dx-40)<=8&&Math.abs(r.dy-24)<=8&&d.w===480&&d.h===288&&!!r.fit&&r.fit.every(v=>Math.abs(v)<=TOL)&&J(r.sel)===J(['chart1'])&&r.du===1&&!!r.rng&&r.rng.every((v,i)=>Math.abs(v-[-1,-1,0,0][i])<=TOL))||J(r);"""

# ③ 실제 마우스로 오른쪽 아래 손잡이를 (+64, +32) 끌기 → w ≈ 544 · h ≈ 320(±8) · 화면 상자 = 모형 크기 · SVG 를 새 크기로 다시 그림(width · height 속성) · 막대 6 · 실행 취소 1 → 실행 취소 2번 = 처음 모형
S3C_CDP = r"""await w(200); window.__scU=S.undo.length; const H=se(); if(!H) return '[]'; const m=mid(H); return drag(m,[m[0]+64,m[1]+32],6);"""
S3C = r"""await w(400); const e=dr('chart1'), d=CD(), b=box(e); const r={w:d.w,h:d.h,box:[R2(b.width),R2(b.height)],sv:SV(),du:S.undo.length-window.__scU};
r.ok1=Math.abs(d.w-544)<=8&&Math.abs(d.h-320)<=8&&Math.abs(b.width-d.w*Zm())<=TOL&&Math.abs(b.height-d.h*Zm())<=TOL&&!!r.sv&&r.sv.w===String(d.w)&&r.sv.h===String(d.h)&&r.sv.bars.length===6&&r.du===1;
await undo(2); await w(300); r.back=JK(CD())===window.__scD0; r.sv2=JK(SV());
return (r.ok1&&r.back&&r.sv2===JK(__SV1__))||J(r);""".replace("__SV1__", jd(SV1))

# ④ 속성 패널 - 차트 고르고 속성 탭 → 제목 · 종류 11 · 범위 A1:C4 · 계열 열 · 계열 색 2 · 안내 / 종류 꺾은선 → 제목 '매출 추이' → 범위 a1:b4(→ A1:B4) → 행/열 바꾸기(byRow) → 되돌리기(제목 비움 · A1:C4 · 바꾸기 · 세로 막대) = 처음 모형 → 계열 2 색 #FF0000 → 실행 취소 → 처음
S4 = sub(r"""await tab('t1'); await unsel(); await scr(0,0); const u0=S.undo.length; const r={}; r.sel=await pick('chart1'); document.body.classList.remove('noside'); NexaSheetSide.showTab('props'); await w(400);
const B=()=>q('#sp-props'), F=(k)=>B().querySelector('[data-d="'+k+'"]'), hasF=()=>!!B()&&!!F('c-chart');
const set=async(k,v)=>{ const e=F(k); if(!e) return false; e.value=v; e.dispatchEvent(new Event('change',{bubbles:true})); await w(450); return true; };
const swap=async()=>{ const b=B().querySelector('[data-da="c-swap"]'); if(b) b.click(); await w(450); return !!b; };
r.ok0=hasF(); if(!r.ok0) return J(r);
r.h3=B().querySelector('h3').textContent; r.kinds=[...F('c-chart').options].map(o=>o.value); r.k0=F('c-chart').value; r.range=F('c-range').value; r.by=F('c-byRow').value; r.nc=B().querySelectorAll('[data-d="c-color"]').length;
r.hint=[...B().querySelectorAll('.hint')].map(x=>x.textContent).some(t=>t==='값은 A1:C4 에서 읽습니다(계산 결과 · 숨긴 행 · 열은 뺌).');
await set('c-chart','line'); r.a=[CD().chart,JK(SV())===JK(__SV4A__)];
await set('c-title','매출 추이'); r.b=[CD().title,JK(SV())===JK(__SV4B__)];
await set('c-range','a1:b4'); r.c=[CD().range,JK(SV())===JK(__SV4C__),F('c-range').value];
await swap(); r.d=[CD().byRow,F('c-byRow').value,JK(SV())===JK(__SV4D__)];
await set('c-title',''); await set('c-range','A1:C4'); await swap(); await set('c-chart','column'); r.back=JK(CD())===JK(__D1__); r.svb=JK(SV())===JK(__SV1__);
const ci=B().querySelector('[data-d="c-color"][data-i="1"]'); if(ci){ ci.value='#ff0000'; ci.dispatchEvent(new Event('change',{bubbles:true})); await w(450); }
r.col=JK(CD().colors); r.fills=[...dr('chart1').querySelectorAll('svg rect:not([rx])')].map(x=>x.getAttribute('fill'));
r.du=S.undo.length-u0; await undo(1); r.back2=JK(CD())===JK(__D1__); await saved(); r.srv=JK((await srv()).sheets[0].drawings)===JK([__D1__]); await unsel();
return (J(r.sel)===J(['chart1'])&&r.h3==='차트 chart1 · XLSX 는 엑셀 차트(편집 가능)'&&J(r.kinds)===J(__KEYS__)&&r.k0==='column'&&r.range==='A1:C4'&&r.by==='col'&&r.nc===2&&r.hint
 &&J(r.a)===J(['line',true])&&J(r.b)===J(['매출 추이',true])&&J(r.c)===J(['A1:B4',true,'A1:B4'])&&J(r.d)===J([true,'row',true])&&r.back&&r.svb
 &&r.col===JK(['#4472C4','#FF0000'])&&J(r.fills)===J(['#4472C4','#FF0000','#4472C4','#FF0000','#4472C4','#FF0000'])&&r.du===9&&r.back2&&r.srv)||J(r);""",
         SV4A=SV4A, SV4B=SV4B, SV4C=SV4C, SV4D=SV4D, SV1=SV1, D1=D1, KEYS=KEYS)

# ⑤ 열 B 전체 고르고 Ctrl++ → 칸 B→C · C→D · 병합 H7:I7 → I7:J7 · 차트 range A1:D4 · at D1 → E1 · 빈 B 열 = '계열 1'(값 없음) · 저장본(서버 sheet_struct insertCols) 같음 / B1:B4 에 이익 30 40 50 → 막대 9
S5 = sub(r"""await tab('t1'); await unsel(); const u0=S.undo.length; const r={}; await sel('B1'); X.selectRange({r1:0,c1:1,r2:X.G.rows-1,c2:1}); X.focusGrid(); await w(150);
KD(ED(),'+',{ctrlKey:true}); await w(500); r.d=JK(CD())===JK(__D5__); r.cells=JK(PCS(SH().cells))===JK(PCS(__T5__)); r.mg=J(SH().merges); r.sv=JK(SV())===JK(__SV5A__); r.du=S.undo.length-u0;
await saved(); r.srv=P1((await srv()).sheets[0])===P1(SH());
await put('B1','이익'); await put('B2','30'); await put('B3','40'); await put('B4','50'); await until(()=>V('B4')===50,3000); await w(300);
r.cells2=JK(PCS(SH().cells))===JK(PCS(__T5B__)); r.sv2=JK(SV()); r.d2=JK(CD())===JK(__D5__); await saved(); r.srv2=P1((await srv()).sheets[0])===P1(SH());
if(!r.d||!r.cells) r.got={d:CD(),cells:SH().cells};
return (r.d&&r.cells&&r.mg===J(__MG__)&&r.sv&&r.du===1&&r.srv&&r.cells2&&r.sv2===JK(__SV5B__)&&r.d2&&r.srv2)||J(r);""",
         D5=D5, T5=T5, T5B=T5B, SV5A=SV5A, SV5B=SV5B, MG=MERGE6)

# ⑥ 행·열 ▾ - A1:D1(차트 범위의 열 전체) → '셀 삽입…' 창 아래로 밀기 → 칸 아래로 · range A2:D5(sheet_struct 실측) · 막대 그대로 · 저장본 같음 → 실행 취소 → A1:D4 · 저장본도 되돌아감
S6A = sub(r"""await tab('t1'); await unsel(); const u0=S.undo.length; const r={}; X.selectRange({r1:0,c1:0,r2:0,c2:3}); await w(150);
r.m=await tool('rowcol'); r.h=MHEAD(); r.items=(r.m||[]).slice(0,8); clrT(); await MCLICK('셀 삽입…Ctrl++'); r.dlg=(q('.fmtDlg[data-insdel="ins"] input[name="insdelPick"]:checked')||{}).value||null; { const ok=q('.fmtDlg[data-insdel="ins"] [data-d="ok"]'); if(ok) ok.click(); } await w(500);
r.d=CD().range; r.cells=JK(PCS(SH().cells))===JK(PCS(__T6A__)); r.sv=JK(SV())===JK(__SV5B__); r.du=S.undo.length-u0; await saved(); r.srv=P1((await srv()).sheets[0])===P1(SH());
await undo(1); r.d2=JK(CD())===JK(__D5__); r.cells2=JK(PCS(SH().cells))===JK(PCS(__T5B__)); await saved(); r.srv2=P1((await srv()).sheets[0])===P1(SH());
if(!r.cells) r.got=SH().cells;
return (r.h==='셀 A1:D1'&&J(r.items)===J(['위에 행 1개 삽입','아래에 행 1개 삽입','왼쪽에 열 4개 삽입','오른쪽에 열 4개 삽입','행 1 삭제','열 A~D 삭제','셀 삽입…Ctrl++','셀 삭제…Ctrl+-'])&&r.dlg==='down'
 &&r.d==='A2:D5'&&r.cells&&r.sv&&r.du===1&&r.srv&&r.d2&&r.cells2&&r.srv2)||J(r);""", T6A=T6A, T5B=T5B, SV5B=SV5B, D5=D5)

# ⑥ B3:C3(차트 범위 열의 일부) 아래로 밀기 → B3 · C3 비고 아래 칸이 한 줄씩 · range A1:D4 그대로(통째로 든 참조만 옮긴다) · 차트가 빈 칸을 빼고 다시 그림(막대 7) · 저장본 같음 → 실행 취소
S6B = sub(r"""await tab('t1'); await unsel(); const u0=S.undo.length; const r={}; X.selectRange({r1:2,c1:1,r2:2,c2:2}); await w(150);
await tool('rowcol'); clrT(); await MCLICK('셀 삽입…Ctrl++'); r.dlg=(q('.fmtDlg[data-insdel="ins"] input[name="insdelPick"]:checked')||{}).value||null; { const ok=q('.fmtDlg[data-insdel="ins"] [data-d="ok"]'); if(ok) ok.click(); } await w(500);
r.d=JK(CD())===JK(__D5__); r.cells=JK(PCS(SH().cells))===JK(PCS(__T6B__)); r.sv=JK(SV()); r.du=S.undo.length-u0; await saved(); r.srv=P1((await srv()).sheets[0])===P1(SH());
await undo(1); r.cells2=JK(PCS(SH().cells))===JK(PCS(__T5B__)); r.sv2=JK(SV())===JK(__SV5B__); await saved(); r.srv2=P1((await srv()).sheets[0])===P1(SH());
if(!r.cells) r.got=SH().cells;
return (r.d&&r.cells&&r.sv===JK(__SV6B__)&&r.du===1&&r.srv&&r.cells2&&r.sv2&&r.srv2)||J(r);""", D5=D5, T6B=T6B, T5B=T5B, SV5B=SV5B, SV6B=SV6B)

# ⑥ I6 한 칸 아래로 밀기 - 병합 I7:J7 이 움직이는 칸(I 열)과 안 움직이는 칸(J 열)에 걸침 → 막고 알림(엑셀과 같다) · 칸 · 병합 · 실행 취소 그대로
S6C = sub(r"""await tab('t1'); await unsel(); const u0=S.undo.length, c0=JK(SH().cells); const r={}; X.selectCell(5,8); await w(150);
await tool('rowcol'); clrT(); await MCLICK('셀 삽입…Ctrl++'); r.dlg=(q('.fmtDlg[data-insdel="ins"] input[name="insdelPick"]:checked')||{}).value||null; { const ok=q('.fmtDlg[data-insdel="ins"] [data-d="ok"]'); if(ok) ok.click(); } await w(400);
r.t=TOAST(); r.same=JK(SH().cells)===c0; r.mg=J(SH().merges); r.du=S.undo.length-u0; r.dirty=S.dirty;
return (r.t==='병합 칸(I7:J7)에 걸쳐 있어 셀을 밀 수 없습니다 - 엑셀과 같이 막았습니다(행 · 열 전체로 하거나 범위를 바꾸세요)'&&r.same&&r.mg===J(__MG__)&&r.du===0)||J(r);""", MG=MERGE6)

# ⑦ XLSX 내보내기(서버 API) → 받은 zip 을 브라우저에서 풀어 차트 파트 1개 · chart1.xml 세로 막대 · 계열 참조 c:f 9개(이름 · 범주 · 값 = 시트 범위) · 그리기 앵커 from = E1 + 16px
S7A = sub(r"""await tab('t1'); await saved(); const r={}; const ex=await post('/api/export/'+DID); if(!ex.ok||!ex.url) return J({ex});
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer(); window.__scX=b64(buf);
const z=await unz(buf,['xl/charts/chart1.xml','xl/drawings/drawing1.xml']); if(!z) return 'zip 을 읽지 못함';
const cx=z.files['xl/charts/chart1.xml']||'', dx=z.files['xl/drawings/drawing1.xml']||'';
r.n=z.names.filter(n=>/^xl\/charts\/chart\d+\.xml$/.test(n)).length; r.f=[...cx.matchAll(/<c:f>(.*?)<\/c:f>/g)].map(m=>m[1]);
r.k=[/<c:barChart>/.test(cx),(cx.match(/<c:barDir val="(\w+)"/)||[])[1],(cx.match(/<c:grouping val="(\w+)"/)||[])[1]];
const fm=dx.match(/<xdr:from><xdr:col>(\d+)<\/xdr:col><xdr:colOff>(\d+)<\/xdr:colOff><xdr:row>(\d+)<\/xdr:row><xdr:rowOff>(\d+)<\/xdr:rowOff>/); r.from=fm?fm.slice(1):null;
r.gf=/<xdr:graphicFrame/.test(dx);
return (/\.xlsx(\?|$)/.test(ex.url)&&r.n===1&&J(r.f)===J(__CF__)&&J(r.k)===J([true,'col','clustered'])&&J(r.from)===J(__FROM__)&&r.gf)||J(r);""", CF=CF, FROM=FROM)

# ⑦-2 (Office 끔에서만 - 위 머리 주석) 그 바이트를 POST /api/decks import → 경고 없음 · S1 drawings = 지금 차트 개체 그대로(range A1:D4 · E1 · 16 · 480×288 - 실측) · 서식 탭 runs 그대로 → 가져온 문서 지움
S7B = sub(r"""const r={}; const data=window.__scX; if(!data) return 'no export bytes(⑦ 먼저)';
const im=await post('/api/decks',{action:'import',name:DID+'.xlsx',title:'시트 차트 왕복',data}); const id=im&&im.id; if(id) sessionStorage.setItem('sc_imp',id); const d=id?await srv(id):{};
r.ok=im&&im.ok; r.warn=im&&im.warnings; r.kind=d.kind; r.names=(d.sheets||[]).map(s=>s.name); const s1=(d.sheets||[])[0]||{}, s3=(d.sheets||[])[2]||{};
r.dr=JK(s1.drawings); r.runs=JK(s3.cells)===JK(__RUNS__); r.cells=JK(PCS(s1.cells))===JK(PCS(__T5B__));
if(!r.runs) r.gotRuns=s3.cells;
if(id){ const del=await post('/api/decks',{action:'delete',id}); r.del=!!del.ok; if(r.del) sessionStorage.removeItem('sc_imp'); }
return (r.ok&&r.kind==='sheet'&&Array.isArray(r.warn)&&!r.warn.length&&J(r.names)===J(['S1','표','서식'])&&r.dr===JK([__D5__])&&r.runs&&r.cells&&r.del)||J(r);""", RUNS=RUNS, T5B=T5B, D5=D5)

# ⑧ 표 탭 A1 Ctrl+L → 표1 A1:B4 · 필터 A1:B4 / 표 › 요약 행 켜기 → 표 A1:B5 · 필터 A1:B4(요약 행 뺌) / 필터로 3행 가림(filter.rows - 모형) / 표 › 범위로 변환 → 표 · 필터 없음(cfa8d1b) · 3행 다시 보임 · 머리 ▼ 0 · B5 =SUBTOTAL(109,$B$2:$B$4) = 10 · 저장본도
S8 = r"""await tab('t2'); await unsel(); const r={}; await sel('A1'); X.focusGrid(); await w(100); KD(ED(),'l',{ctrlKey:true}); await w(300); const dg=q('.tblDlg'); if(!dg) return 'no tblDlg';
r.ref=dg.querySelector('[data-k="ref"]').value; dg.querySelector('[data-t="ok"]').click(); await w(400); r.tb=J((SH().tables||[]).map(t=>[t.name,t.ref])); r.f1=(SH().filter||{}).ref;
await sel('A2'); await dataM(); await MCLICK('표'); r.tm=MENU(); clrT(); await MCLICK('요약 행 켜기'); await w(400); r.tb2=J((SH().tables||[]).map(t=>[t.ref,!!t.totals])); r.a5=V('A5'); r.b5f=(raw('B5')||{}).f; r.f2=(SH().filter||{}).ref;
X.mutate(()=>{ SH('t2').filter.rows=['3']; }); await w(400); r.hid=X.rowHidden(SH('t2'),2);
await sel('A2'); await dataM(); await MCLICK('표'); clrT(); await MCLICK('범위로 변환'); await w(500); r.t=TOAST();
r.tb3=SH().tables===undefined; r.flt=SH().filter===undefined; r.hid2=X.rowHidden(SH('t2'),2); r.b5f2=(raw('B5')||{}).f; await until(()=>V('B5')===10,4000); r.b5=V('B5');
await away(); r.btn=qa('#grid td .flt').length; r.row3=!!td('A3')&&box(td('A3')).height>5; await saved(); const sv=(await srv()).sheets[1]; r.srv=[sv.tables===undefined,sv.filter===undefined];
return (r.ref==='A1:B4'&&r.tb===J([['표1','A1:B4']])&&r.f1==='A1:B4'&&J(r.tm)===J(['‹ 표','표로 만들기…Ctrl+L','표 스타일›','요약 행 켜기','범위로 변환'])&&r.tb2===J([['A1:B5',true]])&&r.a5==='요약'
 &&r.b5f==='=SUBTOTAL(109,표1[수량])'&&r.f2==='A1:B4'&&r.hid===true&&r.t==='표 표1 를 범위로 바꿨습니다'&&r.tb3&&r.flt&&r.hid2===false&&r.b5f2==='=SUBTOTAL(109,$B$2:$B$4)'&&r.b5===10
 &&r.btn===0&&r.row3&&J(r.srv)===J([true,true]))||J(r);"""

# ⑨ 서식 탭 - runs 칸의 화면 = 조각마다 span(굵게 · 기울임 + 빨강 · 밑줄 + 취소선 · 16pt Arial · 위 첨자) · 보통 칸은 글 그대로 / A1 글을 바꾸면 runs 버림 · 실행 취소로 돌아옴 · A2 에 같은 글을 다시 넣으면 runs 그대로
S9A = sub(r"""await tab('t3'); await unsel(); await away(); const r={}; const H=(k)=>{ const c=CV(k), s=c&&c.querySelector(':scope > span'); return s?s.innerHTML:null; };
r.h1=H('A1'); r.h2=H('A2'); r.h3=H('A3'); const sp=(k,i)=>CS(CV(k).querySelectorAll(':scope > span > span')[i]);
r.cs=[sp('A1',0).fontWeight,sp('A1',1).fontStyle,sp('A1',1).color,sp('A2',0).textDecorationLine,sp('A2',2).verticalAlign];
const u0=S.undo.length; await put('A1','바뀐 글'); r.e1=[JK(PC(raw('A1'))),H('A1')]; await undo(1); await w(300); r.e2=[JK(raw('A1'))===JK(__A1__),H('A1')];
await put('A2','밑줄취소큰글2'); r.e3=[JK(raw('A2'))===JK(__A2__),H('A2')]; await saved(); r.srv=JK((await srv()).sheets[2].cells)===JK(__RUNS__);
return (r.h1===__H1__&&r.h2===__H2__&&r.h3==='그냥 글'&&J(r.cs)===J(['700','italic','rgb(255, 0, 0)','underline line-through','super'])
 &&J(r.e1)===J([JK({v:'바뀐 글'}),'바뀐 글'])&&J(r.e2)===J([true,__H1__])&&J(r.e3)===J([true,__H2__])&&r.srv)||J(r);""",
          A1=RUNS["A1"], A2=RUNS["A2"], RUNS=RUNS, H1=HTML_A1, H2=HTML_A2)

# ⑨ 코드로 만든 rich text xlsx(그리기 없음 - Excel 안 띄움) → POST /api/decks import → 탭 '서식' 칸 = runs(sheet_import 실측) · 경고 없음 → POST /api/export → 다시 import → 칸 그대로 · 공유 문자열에 <r><rPr> → 둘 다 지움
S9B = sub(r"""const r={}; const im=await post('/api/decks',{action:'import',name:'zrich.xlsx',title:'runs 견본',data:__B64__}); const id=im&&im.id; if(id) sessionStorage.setItem('sc_rich',id);
const d=id?await srv(id):{}; r.ok=im&&im.ok; r.warn=im&&im.warnings; r.names=(d.sheets||[]).map(s=>s.name); r.c1=JK(((d.sheets||[])[0]||{}).cells)===JK(__RUNS__); if(!r.c1) r.got1=((d.sheets||[])[0]||{}).cells;
let id2=null;
if(id){ const ex=await post('/api/export/'+id); r.ex=!!(ex&&ex.ok&&ex.url); if(r.ex){ const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer(); const z=await unz(buf,['xl/sharedStrings.xml']); r.rpr=!!z&&/<r><rPr><b\/>/.test(z.files['xl/sharedStrings.xml']||'');
  const im2=await post('/api/decks',{action:'import',name:'zrich2.xlsx',title:'runs 견본 왕복',data:b64(buf)}); id2=im2&&im2.id; if(id2) sessionStorage.setItem('sc_rich2',id2); const d2=id2?await srv(id2):{};
  r.warn2=im2&&im2.warnings; r.c2=JK(((d2.sheets||[])[0]||{}).cells)===JK(__RUNS__); if(!r.c2) r.got2=((d2.sheets||[])[0]||{}).cells; } }
const del=async(x,k)=>{ if(!x) return false; const o=await post('/api/decks',{action:'delete',id:x}); if(o.ok) sessionStorage.removeItem(k); return !!o.ok; };
r.del=[await del(id,'sc_rich'),await del(id2,'sc_rich2')];
return (r.ok&&Array.isArray(r.warn)&&!r.warn.length&&J(r.names)===J(['서식'])&&r.c1&&r.ex&&r.rpr&&Array.isArray(r.warn2)&&!r.warn2.length&&r.c2&&J(r.del)===J([true,true]))||J(r);""",
          B64=RICH_B64, RUNS=RUNS)

S10 = sub(r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const r={}; for (const k of __SS__){ const v=sessionStorage.getItem(k); r[k]=v?await del(v):true; sessionStorage.removeItem(k); }
r.main=await del(__DID__); localStorage.removeItem('sheetZoom-'+__DID__);
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"'+__DID__+'"')?'listed':'gone';
return (Object.values(r).filter(v=>v!=='gone').every(v=>v===true)&&r.left==='gone')||J(r);""", SS=SS, DID=DID)


def step(name, js, **k):
    if "cdpJs" in k:
        k["cdpJs"] = PRE + MS + k["cdpJs"]
    return dict({"name": name, "js": PRE + js}, **k)


BARE = PRE.split("\n")[0] + "\n"  # w · q · qa · J 만(시트 준비를 기다리지 않는 단계)


def bare(name, js):
    return {"name": name, "js": BARE + js}


SHEET = "/studio/sheet.html?deck=" + DID
P1 = [
    step("⓪ (준비) 탭 S1 표 서식 · NexaSheetChart 함수(splitRef … menuExtra) · 도구줄 '📊 차트 ▾' · S1 개체 없음 · 확대 1 · 범위 테두리 없음", S0),
    step("① S1 A1(한 칸 = 이어진 데이터 A1:C4) → 도구줄 📊 차트 ▾ [머리 '차트 넣기 - 고른 범위로' · 종류 11(render.js chartKinds)] › ▮▮세로 막대 → drawings [chart1 column A1:C4 · D1 +16,0 · 480×288] · 알림 · 고른 채(.on) · 실행 취소 1 · 화면 D1 칸 + 16px · SVG 막대 6(높이 = node 실측) · 범례 매출 비용 · #chartRng = A1:C4(왼쪽 위 1px · 보라 2px · 층 00) · 저장본 같음", S1A),
    step("① 칸 오른쪽 클릭 › 넣기 › 차트 넣기… → 같은 종류 목록(닫음) · 차트 골라 오른쪽 클릭 → '차트 종류 ›'(지금 ✓ 세로 막대 · 꺾은선 …) · '행/열 바꾸기' · 개체 수 · 실행 취소 그대로 · Esc → 고르기 풀림 · #chartRng 숨김", S1B),
    step("② 실제 키 9 9 9 Enter 로 B2 = 999 → SVG 다시 그림(막대 232.17 … · 눈금 0~1,000 - node 실측) · 차트 모형 그대로 · 실행 취소 1 · 저장본 999 / 실행 취소 → 100 · 처음 막대", S2, cdpJs=S2C, cdp=TYPE999),
    step("③ C3 에서 ❄ 틀 고정 → freeze C3 · 차트(D1 · 위 띠) 층 .drw-q 10 · 고르면 #chartRng 조각 4개(첫 조각 11 · 덧 조각 .q-chartRng pq-x 3) · 같은 프레임 스크롤 sweep(4×4) - 차트 ↔ D1 칸 +16,0 · 조각마다 칸 왼쪽 위 1px 그대로 · Esc 숨김 · ❄ 다시 → 고정 풀림 · 차트는 #draws 바로 아래", S3A),
    step("③ 실제 마우스로 차트 가운데를 (+40, +24) 끌기 → 화면 이동 ±8(격자 8px) · 480×288 그대로 · at/dx/dy = 놓인 자리 · 고른 채 · 범위 테두리 A1:C4 그대로 · 실행 취소 1", S3B, cdpJs=S3B_CDP),
    step("③ 실제 마우스로 오른쪽 아래 손잡이를 (+64, +32) 끌기 → 544×320(±8) · 화면 상자 = 모형 크기 · SVG width/height 를 새 크기로 다시 그림 · 막대 6 · 실행 취소 1 / 실행 취소 2번 → 처음 모형 · 처음 막대", S3C, cdpJs=S3C_CDP),
    step("④ 속성 패널(차트 고르고 속성 탭) - 머리 '차트 chart1 · XLSX 는 엑셀 차트(편집 가능)' · 종류 11 · 범위 A1:C4 · 계열 열 · 계열 색 2 · 안내 / 종류 꺾은선(선 2 · 점 6) → 제목 '매출 추이' → 범위 a1:b4 → A1:B4(선 1 · 범례 없음) → 행/열 바꾸기 byRow(선 3) → 되돌리기 = 처음 모형 · 처음 막대 / 계열 2 색 #FF0000 → colors · 막대 채움 → 실행 취소 → 처음 · 저장본 · 실행 취소 9", S4),
    step("⑤ 열 B 전체 고르고 Ctrl++ → 칸 B→C · C→D · 병합 I7:J7 · 차트 range A1:D4 · at E1(sheet_struct 실측) · 빈 B 열 '계열 1' · 막대 6 · 실행 취소 1 · 저장본(서버 insertCols) 같음 / B1:B4 이익 30 40 50 → 막대 9 · 범례 이익 매출 비용 · 저장본 같음", S5),
    step("⑥ A1:D1 → 행·열 ▾ [머리 '셀 A1:D1' · 첫 8개 = 위/아래 행 · 왼쪽/오른쪽 열 삽입 · 행/열 삭제 · 셀 삽입… · 셀 삭제…] › 셀 삽입… → 창 기본 아래로 밀기 확인 → 칸 한 줄 아래 · 차트 range A2:D5(범위 열 전체가 든 참조) · 막대 그대로 · 저장본(서버 shift_cells) 같음 / 실행 취소 → A1:D4 · 저장본도", S6A),
    step("⑥ B3:C3 → 행·열 ▾ 셀 삽입… → 창 아래로 밀기 확인 → B3 · C3 비고 B · C 아래 칸 한 줄씩 · range A1:D4 그대로(일부 열 - 엑셀과 같다) · 빈 칸 빼고 다시 그림(막대 7 · 눈금 0~200) · 저장본 같음 / 실행 취소 → 처음 칸 · 막대 9", S6B),
    step("⑥ I6 → 행·열 ▾ 셀 삽입… → 창 아래로 밀기 확인 → 병합 I7:J7 에 걸쳐 막음 · 알림 '병합 칸(I7:J7)에 걸쳐 있어 셀을 밀 수 없습니다 - 엑셀과 같이 막았습니다(…)' · 칸 · 병합 · 실행 취소 그대로", S6C),
    step("⑦ XLSX 내보내기(POST /api/export/zsheetchart) → 받은 zip 을 브라우저에서 풀어(DecompressionStream) 차트 파트 1개 · chart1.xml barChart col clustered · c:f 9개 = 'S1'!$B$1 · 'S1'!$A$2:$A$4 · 'S1'!$B$2:$B$4 … $D$2:$D$4(add_chart 실측) · 그리기 graphicFrame · 앵커 from = 열 4 · 152400(16px) · 행 0 · 0", S7A),
]
if not NO_OFFICE_STEP:
    P1.append(step("⑦-2 (서버 NEXA_SLIDE_NO_OFFICE=1 로 돌린다 - 차트 그리기 파트가 있어 아니면 Excel 이 뜰 수 있음) 내보낸 바이트를 POST /api/decks import → 경고 없음 · 탭 S1 표 서식 · S1 drawings = [chart1 column A1:D4 · E1 · 16,0 · 480×288](실측) · S1 칸 · 서식 runs 그대로 → 가져온 문서 지움", S7B))
P1 += [
    step("⑧ 표 탭 A1 Ctrl+L → 표1 A1:B4 · 필터 A1:B4 / 데이터 ▾ 표 › 요약 행 켜기 → 표 A1:B5 · A5 요약 · B5 =SUBTOTAL(109,표1[수량]) · 필터 A1:B4 / 필터로 3행 가림(filter.rows) / 표 › 범위로 변환 → 알림 · 표 없음 · 필터 없음(cfa8d1b) · 3행 다시 보임 · 머리 ▼ 0 · B5 =SUBTOTAL(109,$B$2:$B$4) = 10 · 저장본도 표 · 필터 없음", S8),
    step("⑨ 서식 탭 runs 칸 화면 = 조각마다 span(A1 굵게 · 기울임+빨강 / A2 밑줄+취소선 · 16pt Arial · 위 첨자 - sheet.js runsHtml) · A3 글 그대로 · 계산 스타일 / A1 글 바꾸면 runs 버림 → 실행 취소로 돌아옴 · A2 같은 글 다시 넣으면 runs 그대로 · 저장본 runs", S9A),
    step("⑨ 코드로 만든 rich text xlsx(base64 · 그리기 없음) → POST /api/decks import → 탭 '서식' · 칸 = runs(sheet_import 실측) · 경고 없음 → POST /api/export → sharedStrings 에 <r><rPr><b/> → 다시 import → 칸 그대로(write_rich_string 왕복) → 둘 다 지움", S9B),
]
P2 = [bare("⑩ 정리 - zsheetchart 와 남았으면 가져온 문서(XLSX 왕복 · runs 견본 둘) 지우기(휴지통) · 확대 기억 지움 · 덱 목록에 zsheetchart 없음", S10)]

doc = {"base": "http://127.0.0.1:5667", "timeout": 900, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "시트 차트 시험 시트 만들기(zsheetchart - 탭 S1 표 서식)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P2},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, sum(len(p["steps"]) for p in doc["pages"]))
