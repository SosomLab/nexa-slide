# 시트 표시 형식 엔진(b6a979a · c791701 - studio/nexa-numfmt.js = studio/numfmt.py) → studio/tests/scenarios/numfmt_test.json
#   엑셀 숫자 서식 코드: 구역 1~4 · 조건 · 색 [Red] [파랑] [빨강] · 0 # ? · 천 단위 · % · 지수 · 분수 · "…" \x _x *x @ · 회계 · 날짜/시간(aaaa · [h] · 오전/오후)
#   sheet.js fmtShow(o) = {text,color} - 형식 색이 칸 글자색보다 앞섬(조건부 서식 글자색이 있으면 그것) · FMTS 8 → 25 · TEXT 함수(날짜로 못 보이면 #VALUE!)
#   슬라이드에 넣는 시트 범위(GET /api/sheet-range - sheet_link.py display)도 같은 엔진(numfmt.py)
# 덱 = znumfmt(이 시나리오 전용 · 탭 N). 끝에 덱을 지운다(휴지통). 서버 API 만 - Office 를 띄우지 않는다.
# 기대값은 node 로 nexa-numfmt.js · sheetcalc.js 를 직접 불러, 시트 범위는 파이썬 sheet_link.range_data 로 실측한 값(2026-12-21).
#   7d7c345 뒤 다시 실측: * 채움 글자를 한 번 넣는다(회계 ' ₩ 1,234 ' - 옛 ' ₩1,234 ') · 90984f9 FMTS '시간 오전/오후 h:mm' 코드 = [$-412]AM/PM h:mm(화면 같음).
# 쪽: P0 덱 만들기 → P1 ①~⑩ → P2 ⑪ 정리
#   python mk_numfmt.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "numfmt_test.json"

RED = "#,##0;[Red]-#,##0"
F2 = '[파랑]0;[빨강]0;"영"'
ACC = '_-"₩"* #,##0_-;-"₩"* #,##0_-;_-"₩"* "-"_-;_-@_-'
WON = "₩#,##0;[Red]-₩#,##0"
CELLS = {
    "A1": {"v": -1234, "color": "#008000"},  # ① 형식은 도구줄 #fmtSel 로 넣는다 · 칸 글자색 초록
    "A2": {"v": -1234, "fmt": RED},  # 칸 글자색 없음 - 형식 색 빨강
    "B1": {"v": 3, "fmt": F2}, "B2": {"v": -3, "fmt": F2}, "B3": {"v": 0, "fmt": F2},
    "C1": {"v": 0.5625, "fmt": "h:mm"}, "C2": {"v": 0.5625, "fmt": "오전/오후 h:mm"}, "C3": {"v": 0.5625, "fmt": "[h]:mm"}, "C4": {"v": 1.5, "fmt": "[h]:mm"},
    "D1": {"v": 46376, "fmt": 'yyyy"년" m"월" d"일" aaaa'},
    "E1": {"v": 1234, "fmt": ACC}, "E2": {"v": -1234, "fmt": ACC}, "E3": {"v": 0, "fmt": ACC}, "E4": {"v": "abc", "fmt": ACC},
    "F1": {"v": 1.5, "fmt": "# ?/?"}, "F2": {"v": 12345, "fmt": "0.00E+00"},
    "H1": 1234.5,  # ⑧ 옆 패널에서 형식
    "H2": {"v": 1234.5, "fmt": "#,##0.00"},  # ⑧ 셀 서식 창(Ctrl+1)에서 형식
    "H3": 1234.5,  # 기본 글자색 기준 칸(형식 없음)
}
DECK = {"id": "znumfmt", "title": "표시 형식", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "N", "cells": CELLS}]}

# ⑨ 슬라이드 연결 범위 A1:H4(머리줄 없음) - 끝 상태(①에서 A1 = 5 · ⑦ G1:G3 수식 · ⑧ H1 ₩ 형식 · H2 #,##0.0"원") 기준. 파이썬 sheet_link.range_data 실측
ROWS = [["5", "3", "13:30", "2026년 12월 20일 일요일", " ₩ 1,234 ", "1 1/2", "#VALUE!", "₩1,235"],
        ["-1,234", "3", "오후 1:30", "", "-₩ 1,234 ", "1.23E+04", "2026-12-20", "1,234.5원"],
        ["", "영", "13:30", "", " ₩ - ", "", "-1,234", "1234.5"],
        ["", "", "36:00", "", " abc ", "", "", ""]]

FMT_LABELS = ["일반", "숫자 0", "#,##0 (천 단위)", "#,##0.00", "0.0", "음수 빨강 #,##0", "0%", "0.0%", "통화 ₩#,##0", "통화 ₩ (음수 빨강)", "회계 ₩", "회계",
              "날짜 yyyy-mm-dd", "짧은 날짜 m/d", "긴 날짜 yyyy년 m월 d일", "긴 날짜 + 요일", "날짜 시간", "시간 h:mm", "시간 h:mm:ss", "시간 오전/오후 h:mm",
              "경과 시간 [h]:mm:ss", "분수 한 자리 # ?/?", "분수 두 자리 # ??/??", "지수 0.00E+00", "텍스트"]
SS = []

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('znumfmt',__DECK__);
localStorage.removeItem('sheetZoom-znumfmt');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False))

# 공용 - 모든 단계(pre · js) 앞에 붙인다(mk_fnp1 과 같은 도우미 + 칸 글자색)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED();
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const raw=(k)=>{const s=S.deck.sheets[TI('t01')]; const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(k)=>{const c=raw(k); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const FM=(k)=>{const c=raw(k); return c&&typeof c==='object'&&c.fmt?c.fmt:null;};
const rc=(k)=>{const m=k.match(/^([A-Z])(\d+)$/); return [+m[2]-1, m[1].charCodeAt(0)-65];};
const td=(k)=>{const [r,c]=rc(k); return q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');};
const SP=(k)=>{const e=td(k); const s=e&&e.querySelector('.cv span'); return s?s.textContent:null;};
const TXK=(k)=>{const s=SP(k); return s==null?null:s.trim();};
const CLR=(k)=>{const e=td(k); const s=e&&e.querySelector('.cv span'); return s?getComputedStyle(s).color:null;};
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const sel=async(k)=>{ if(S.edit) X.endEdit(true); const [r,c]=rc(k); X.selectCell(r,c); await w(150); };
const put=async(k,t)=>{ await sel(k); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const srv=async()=>await (await fetch('/api/deck/znumfmt',{cache:'no-store'})).json();
const sc=(d,k)=>{const s=(d.sheets||[]).find(x=>x.id==='t01'); const c=s&&s.cells&&s.cells[k]; return c===undefined?null:c;};
const RED='rgb(255, 0, 0)', BLUE='rgb(0, 0, 255)', GREEN='rgb(0, 128, 0)';
const BASE=()=>CLR('H3');
"""

# ---------------------------------------------------------------- P1
S0 = r"""await saved(); const r={tab:X.sheet().name, A1:V('A1'), H3:TXK('H3'), base:BASE(), nf:typeof NexaNumFmt, fs:typeof N.fmtShow, n:X.FMTS.length};
return (r.tab==='N'&&r.A1===-1234&&r.H3==='1234.5'&&r.base&&r.base!==RED&&r.base!==BLUE&&r.base!==GREEN&&r.nf==='object'&&r.fs==='function'&&r.n===25)||J(r);"""

S1A = r"""await sel('A1'); const fs=q('#fmtSel'); const has=[...fs.options].some(o=>o.value==='__RED__');
fs.value='__RED__'; fs.dispatchEvent(new Event('change',{bubbles:true})); await w(400); X.focusGrid();
const r={has, fmt:FM('A1'), color:raw('A1').color, t:TXK('A1'), c:CLR('A1'), A2:TXK('A2'), A2c:CLR('A2'), sh:N.fmtShow(raw('A1'))};
return (r.has&&r.fmt==='__RED__'&&r.color==='#008000'&&r.t==='-1,234'&&r.c===RED&&r.A2==='-1,234'&&r.A2c===RED&&r.sh.text==='-1,234'&&r.sh.color==='#ff0000')||J(r);""".replace("__RED__", RED)

S1B = r"""await put('A1','5'); await saved(); const d=await srv();
const r={v:V('A1'), fmt:FM('A1'), t:TXK('A1'), c:CLR('A1'), srv:sc(d,'A1')};
return (r.v===5&&r.fmt==='__RED__'&&r.t==='5'&&r.c===GREEN&&r.srv&&r.srv.v===5&&r.srv.fmt==='__RED__'&&r.srv.color==='#008000')||J(r);""".replace("__RED__", RED)

S2 = r"""const r={B1:[TXK('B1'),CLR('B1')], B2:[TXK('B2'),CLR('B2')], B3:[TXK('B3'),CLR('B3')], base:BASE()};
return (r.B1[0]==='3'&&r.B1[1]===BLUE&&r.B2[0]==='3'&&r.B2[1]===RED&&r.B3[0]==='영'&&r.B3[1]===r.base)||J(r);"""

S3 = r"""const r={C1:TXK('C1'), C2:TXK('C2'), C3:TXK('C3'), C4:TXK('C4')};
return (r.C1==='13:30'&&r.C2==='오후 1:30'&&r.C3==='13:30'&&r.C4==='36:00')||J(r);"""

S4 = r"""const r={D1:TXK('D1'), v:V('D1')};
return (r.D1==='2026년 12월 20일 일요일'&&r.v===46376)||J(r);"""

S5 = r"""const ACC=__ACC__; const it=X.FMTS.find(x=>x[0]===ACC);
const r={label:it&&it[1], E1:SP('E1'), E2:SP('E2'), E3:SP('E3'), E4:SP('E4'), t:[TXK('E1'),TXK('E2'),TXK('E3'),TXK('E4')]};
return (r.label==='회계 ₩'&&r.E1===' ₩ 1,234 '&&r.E2==='-₩ 1,234 '&&r.E3===' ₩ - '&&r.E4===' abc '&&J(r.t)===J(['₩ 1,234','-₩ 1,234','₩ -','abc']))||J(r);""".replace("__ACC__", json.dumps(ACC, ensure_ascii=False))

S6 = r"""const r={F1:TXK('F1'), F2:TXK('F2')};
return (r.F1==='1 1/2'&&r.F2==='1.23E+04')||J(r);"""

S7 = r"""await put('G1','=TEXT(-1,"yyyy-mm-dd")'); await put('G2','=TEXT(46376,"yyyy-mm-dd")'); await put('G3','=TEXT(-1234,"#,##0;[Red]-#,##0")'); await w(200);
const r={G1:[V('G1'),TXK('G1')], G2:[V('G2'),TXK('G2')], G3:[V('G3'),TXK('G3'),CLR('G3')], base:BASE(), f:(raw('G1')||{}).f};
return (r.f==='=TEXT(-1,"yyyy-mm-dd")'&&r.G1[0]==='#VALUE!'&&r.G1[1]==='#VALUE!'&&r.G2[0]==='2026-12-20'&&r.G2[1]==='2026-12-20'&&r.G3[0]==='-1,234'&&r.G3[1]==='-1,234'&&r.G3[2]!==RED)||J(r);"""

# ⑧ 셀 서식 창 - 실제 키 Ctrl+1(CDP)
S8A_PRE = r"""qa('.fmtDlg').forEach(x=>x.remove()); await sel('H2'); X.focusGrid(); await w(150); window.__nf={u:S.undo.length}; return !q('.fmtDlg')||'dlg';"""
S8A = r"""const dlg=q('.fmtDlg'); if(!dlg) return J({dlg:false, act:document.activeElement&&document.activeElement.id});
const g=(k)=>dlg.querySelector('[data-k="'+k+'"]'); const P=()=>g('prev').textContent; const r={head:dlg.querySelector('b').textContent, fmt0:g('fmt').value, sel0:g('fmtp').value, p0:P(), n:g('fmtp').options.length};
g('fmtp').value='0.00E+00'; g('fmtp').dispatchEvent(new Event('change',{bubbles:true})); await w(100); r.fmt1=g('fmt').value; r.p1=P();
g('fmtp').value='__RED__'; g('fmtp').dispatchEvent(new Event('change',{bubbles:true})); await w(100); r.p2=P();
g('fmt').value='[h]:mm'; g('fmt').dispatchEvent(new Event('input',{bubbles:true})); await w(100); r.p3=P();
g('fmt').value='#,##0.0"원"'; g('fmt').dispatchEvent(new Event('input',{bubbles:true})); await w(100); r.p4=P();
KD(g('fmt'),'Enter'); await w(400); r.gone=!q('.fmtDlg'); r.fm=FM('H2'); r.t=TXK('H2'); r.du=S.undo.length-window.__nf.u;
return (/N!H2$/.test(r.head)&&r.fmt0==='#,##0.00'&&r.sel0==='#,##0.00'&&r.p0==='보기: 1,234.50'&&r.n===26&&r.fmt1==='0.00E+00'&&r.p1==='보기: 1.23E+03'&&r.p2==='보기: 1,235'
 &&r.p3==='보기: 29628:00'&&r.p4==='보기: 1,234.5원'&&r.gone&&r.fm==='#,##0.0"원"'&&r.t==='1,234.5원'&&r.du===1)||J(r);""".replace("__RED__", RED)

S8B = r"""await sel('H1'); const ns=document.body.classList.contains('noside'); window.__ns=ns; document.body.classList.remove('noside');
NexaSheetSide.showTab('props'); await w(300); NexaSheetSide.renderProps(true); await w(200);
const box=q('#sp-props'), g=(k)=>box.querySelector('[data-p="'+k+'"]'), P=()=>{const e=g('prev'); return e?e.textContent:null;};
const r={p0:P(), n:g('fmtp')?g('fmtp').options.length:null};
g('fmt').value='0.0%'; g('fmt').dispatchEvent(new Event('input',{bubbles:true})); await w(150); r.p1=P(); r.fm1=FM('H1');
const s=g('fmtp'); s.value='__WON__'; s.dispatchEvent(new Event('input',{bubbles:true})); await w(400); r.p2=P(); r.fm2=FM('H1'); r.t=TXK('H1'); r.c=CLR('H1');
if(ns) document.body.classList.add('noside'); X.focusGrid();
return (r.p0==='보기: 1234.5'&&r.n===26&&r.p1==='보기: 123450.0%'&&r.fm1===null&&r.p2==='보기: ₩1,235'&&r.fm2==='__WON__'&&r.t==='₩1,235'&&r.c===BASE())||J(r);""".replace("__WON__", WON)

S9 = r"""const W=__ROWS__; await saved();
const res=await (await fetch('/api/sheet-range?deck=znumfmt&tab=N&range=A1:H4&header=0',{cache:'no-store'})).json(); const rows=res.rows||[];
const bad=[]; const cols='ABCDEFGH';
for(let i=0;i<4;i++) for(let j=0;j<8;j++){ const k=cols[j]+(i+1), a=(rows[i]||[])[j], s=SP(k)==null?'':SP(k); if(a!==W[i][j]||s!==W[i][j]) bad.push({k,api:a,scr:s,want:W[i][j]}); }
return (rows.length===4&&!bad.length)||J({bad,rows:rows.length,err:res.error||null});""".replace("__ROWS__", json.dumps(ROWS, ensure_ascii=False))

S10 = r"""const L=__LABELS__; await sel('A4'); await w(150);
const fs=q('#fmtSel'), lab=[...fs.options].map(o=>o.textContent), vals=[...fs.options].map(o=>o.value);
const r={n:X.FMTS.length, fsn:fs.options.length, same:J(lab.slice(0,25))===J(L)&&lab[25]==='직접 입력…'&&vals[25]==='__custom', cur:fs.value,
 inBar:!!fs.closest('#tools'), inMore:!!fs.closest('.nx-morepop'), vis:fs.offsetWidth>0, multi:fs.multiple||fs.size>1, uniq:new Set(X.FMTS.map(x=>x[0])).size};
const ap=X.FMTS.find(x=>x[1]==='시간 오전/오후 h:mm'); r.ap=ap?[ap[0],NexaNumFmt.text(0.5625,ap[0]),NexaNumFmt.text(0.25,ap[0])]:null;
const more=q('#tools .nx-more'); r.moreHidden=more?more.hidden:true;
N.formatDialog(); await w(200); const d=q('.fmtDlg'), ds=d&&d.querySelector('[data-k="fmtp"]'); r.dlg=ds?[...ds.options].map(o=>o.textContent):null;
if(d) KD(d.querySelector('[data-k="fmt"]'),'Escape'); await w(200); r.dlgGone=!q('.fmtDlg');
return (r.n===25&&r.uniq===25&&r.fsn===26&&r.same&&r.cur===''&&J(r.ap)===J(['[$-412]AM/PM h:mm','오후 1:30','오전 6:00'])&&!r.multi&&(r.vis||r.inMore)&&(r.inMore?!r.moreHidden:r.inBar)
 &&r.dlg&&r.dlg.length===26&&J(r.dlg.slice(0,25))===J(L)&&r.dlg[25]==='직접 입력'&&r.dlgGone)||J(r);""".replace("__LABELS__", json.dumps(FMT_LABELS, ensure_ascii=False))

S11 = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const b=await del('znumfmt'); localStorage.removeItem('sheetZoom-znumfmt');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"znumfmt"')?'listed':'gone';
return (b&&left==='gone')||J({b,left});"""


def step(name, js, pre=None, cdp=None, dump=False):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + pre
    if cdp:
        s["cdp"] = cdp
    s["js"] = PRE + js
    if dump:
        s["dump"] = True
    return s


BARE = PRE.split("\n")[0] + "\n"  # w · q · qa · J 만(시트 준비를 기다리지 않는 단계)


def bare(name, js):
    return {"name": name, "js": BARE + js}


def keys(key, code, vk, mod):
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": 600}]


SHEET = "/studio/sheet.html?deck=znumfmt"
P1 = [
    step("(준비) 탭 N · A1 -1234 · H3 화면 '1234.5' · 기본 글자색(H3)은 빨강·파랑·초록 아님 · NexaNumFmt · NexaSheet.fmtShow 있음 · 형식 목록 FMTS 25개", S0),
    step("① A1(-1234 · 칸 글자색 초록 #008000)에 도구줄 #fmtSel '음수 빨강 #,##0'(#,##0;[Red]-#,##0) → 화면 '-1,234' 빨강(형식 색이 칸 글자색보다 앞섬 · 칸 color 는 그대로) · A2(글자색 없음) '-1,234' 빨강 · fmtShow {text '-1,234', color #ff0000}", S1A),
    step("① A1 값을 5 로(편집 칸 입력) → 화면 '5' · 칸 원래 글자색 초록 rgb(0,128,0) · 형식 유지 · 서버 사본 v 5 · fmt · color 그대로", S1B),
    step("② '[파랑]0;[빨강]0;\"영\"' - B1 3 → 파란 '3' · B2 -3 → 빨간 '3'(음수 구역에 - 없음) · B3 0 → '영'(기본 글자색)", S2),
    step("③ 시간 - 0.5625 'h:mm' 13:30 · '오전/오후 h:mm' 오후 1:30 · '[h]:mm' 13:30 / 1.5 '[h]:mm' 36:00", S3),
    step("④ 날짜 - 46376 'yyyy\"년\" m\"월\" d\"일\" aaaa' → '2026년 12월 20일 일요일'", S4),
    step("⑤ 회계 ₩(FMTS '회계 ₩' 항목의 코드) - 1234 ' ₩ 1,234 ' · -1234 '-₩ 1,234 ' · 0 ' ₩ - ' · 'abc' ' abc '(칸 글 그대로 - 앞뒤 _- 공백 · * 채움 글자(빈칸)는 한 번 - 7d7c345 Excel 실측 맞춤)", S5),
    step("⑥ 분수 1.5 '# ?/?' → '1 1/2' · 지수 12345 '0.00E+00' → '1.23E+04'", S6),
    step("⑦ TEXT - '=TEXT(-1,\"yyyy-mm-dd\")' 값·화면 '#VALUE!' · '=TEXT(46376,\"yyyy-mm-dd\")' '2026-12-20' · '=TEXT(-1234,\"#,##0;[Red]-#,##0\")' '-1,234'(글 결과 - 빨강 아님)", S7),
    step("⑧ 셀 서식 창 - H2(1234.5 · #,##0.00)에서 실제 키 Ctrl+1(CDP) → 창 'N!H2' · 형식 칸 '#,##0.00' · '보기: 1,234.50' · 목록 26(25 + 직접 입력) / 목록 '지수' → '보기: 1.23E+03' · '음수 빨강' → '보기: 1,235' / 직접 '[h]:mm' → '보기: 29628:00' · '#,##0.0\"원\"' → '보기: 1,234.5원' · Enter → 창 닫힘 · 칸 '1,234.5원' · 실행 취소 1",
         S8A, pre=S8A_PRE, cdp=keys("1", "Digit1", 49, 2)),
    step("⑧ 옆 패널 속성 탭 - H1(1234.5 · 형식 없음) '보기: 1234.5' · 목록 26 / 형식 칸에 '0.0%' 입력 중 → '보기: 123450.0%'(아직 칸에 안 들어감) / 목록 '통화 ₩ (음수 빨강)' → '보기: ₩1,235' · 칸 fmt · 화면 '₩1,235'(양수 - 기본 글자색)", S8B),
    step("⑨ 슬라이드에 넣는 시트 범위 GET /api/sheet-range?deck=znumfmt&tab=N&range=A1:H4&header=0 의 표 글 = 시트 화면 칸 글(앞뒤 공백까지) = 기대(일반 숫자 '1234.5' · 형식 숫자 · 회계 · 시간 · 날짜 · TEXT · #VALUE!)", S9),
    step("⑩ 형식 목록 - FMTS 25개(코드 중복 없음) · 도구줄 #fmtSel 보기 26(25 + '직접 입력…') · 이름 차례 그대로 · '시간 오전/오후 h:mm' 코드 = '[$-412]AM/PM h:mm'(90984f9 - 0.5625 '오후 1:30' · 0.25 '오전 6:00') · 빈 칸 A4 = '일반' · 한 줄 select(여러 줄 아님 - 펼침 목록의 높이·스크롤은 브라우저 기본) · 도구줄에 보이거나 ⋯ 넘침 창 안 / 셀 서식 창 목록도 26(25 + '직접 입력') · Esc 로 닫힘", S10),
]
P2 = [bare("⑪ 정리 - znumfmt 지우기(POST /api/decks delete → 휴지통) · 덱 목록에 znumfmt 없음", S11)]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "표시 형식 시험 시트 만들기(znumfmt - 탭 N · A1:H3 형식 칸)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P2},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
