# 탭 이름 바꾸기 참조 고침 · 한계 밖 OFFSET/INDIRECT = #REF!(0.26.55 - 6988722 sheet.js renameRefs · 2474da1 sheetcalc.js refnode · pastLim) → studio/tests/scenarios/tabrename_test.json
#   화면 쪽만 - 문자열 사례(renameRefs 순수 함수)는 studio/tests/sheet_tab_rename_check.js 몫이라 여기서는 화면 길 · 계산 결과 · 저장 · 내보내기를 본다
#   ① 처음 상태: 탭 S(수식 · 칸 링크 · 조건부 서식 · 유효성 목록 · 탭 이름 정의 · 차트) · T(표 '재고') · '판매 1월' + 문서 이름 정의
#   ② 탭 T 를 실제 마우스 두 번 누름 → 실제 키 '판 매' Enter → 모든 참조가 '판 매'! · 값 · 조건부 서식 색 · 유효성 ▼ 항목 · 차트 SVG · 이름 정의 쓰는 수식 값 그대로
#   ③ 실제 Ctrl+Z 한 번 → 옛 이름 T 와 모든 참조 복귀 · Ctrl+Y → 다시 '판 매'
#   ④ 탭 '판매 1월' 실제 오른쪽 클릭 → 메뉴 '이름 바꾸기'(실제 클릭) → 실제 키 "O'Neil" Enter → 'O''Neil'! 로 · 값 · 색 · ▼ · 차트
#   ⑤ 저장 → 서버 문서 · 다음 쪽(새로 고침)에서 새 이름 · 참조 · 값 · 색 · 차트 그대로
#   ⑥ XLSX 내보내기(POST /api/export/ztabren → /out/ztabren.xlsx · export_xlsx.py · Office 없음) → 브라우저에서 zip 을 풀어(DecompressionStream)
#      xl/workbook.xml 탭 이름 · 이름 정의 / xl/worksheets/sheet1.xml 수식 · 유효성 · 조건부 서식 · 링크 / xl/charts/chart1.xml c:f 에 새 이름 · 옛 이름 없음
#   ⑦ #REF!: =OFFSET(A1,0,40000) · =INDIRECT("A2000000") · =OFFSET(A1,1048576,0) · =INDIRECT("XFE1") → #REF! / 경계 =OFFSET(A1,1048575,0) · =INDIRECT("XFD1048576") → 0 ·
#      대조 =OFFSET(A1,0,1)(B1 글) · =INDIRECT("'판 매'!B3") → 5
#   ⑨~⑪ 작은따옴표 탭 이름 풀기(0.26.55 e7fbad3 - sheet.js splitTab 공용)를 화면에서: ⑨ 칸 링크 #'O''Neil'!B1 실제 Ctrl+클릭 → 그 탭 · 그 칸 ·
#      ⑩ 이름 상자 실제 키 'O''Neil'!A1 Enter → 그 탭 A1 · ⑪ 유효성 목록(원본 'O''Neil'!$B$1:$B$2) 칸에 목록 밖 '3월' → 거절(중지) / 목록 안 '1월' → 받아들임
#   import_doc._resolve(가져온 XLSX 차트 범위 값 읽기)는 여기 넣지 않는다 - 서버 API 가 부르지 않는 CLI 길(nexa.py import_doc)이고,
#      서버의 XLSX 가져오기(server.py _import_xlsx → sheet_import → sheet_theme.export_shapes → xlsx_shapes.ps1)는 Excel 을 띄우는 길이라서
# 덱 = ztabren(이 시나리오 전용). 끝에 덱을 지운다(휴지통) · localStorage 의 차트 기준 SVG 도 지운다.
# (0.26.55 e7fbad3 에서 고침 - dvItems 가 공용 splitTab 을 쓴다. 아래는 고치기 전 기록) ⚠ 예상 실패(코드 읽기 - 2026-12-23): sheetx.js dvItems 의 원본 해석 /^(?:'?(.+?)'?!)?(.+)$/ 은 '' 를 ' 로 풀지 않아 원본 'O''Neil'!$B$1:$B$2 의
#   탭을 못 찾는다 → D1 ▼ 가 "목록이 비었습니다". ④ · ⑤ 의 D1 ▼ 판정이 그 때문에 실패하면 renameRefs 가 아니라 dvItems 쪽 결함이다(J(...) 의 dvD 로 보인다).
#   python mk_tabrename.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "tabrename_test.json"
DID = "ztabren"
RED, GRN, BLU = "#FF0000", "#00FF00", "#0000FF"

# ---------------------------------------------------------------- 덱(처음 상태)
T_CELLS = {"A1": "품목", "A2": "사과", "A3": "배", "A4": "감", "B1": "수량", "B2": 3, "B3": 5, "B4": 2}
P_CELLS = {"A1": 100, "A2": 200, "B1": "1월", "B2": "2월"}
S_CELLS = {
    "A1": {"f": "=T!B2"},                       # 한 칸 → 3
    "A2": {"f": "=SUM(T!B2:B4)"},               # 범위 → 10
    "A3": {"f": "=SUM(T!B:B)"},                 # 열 전체 → 10
    "A4": {"f": "=SUM(재고[수량])"},             # 구조적 참조(탭 이름 없음 - 그대로) → 10
    "A5": {"f": "='판매 1월'!A1*2"},             # 작은따옴표가 필요한 이름 → 200
    "A6": {"f": "=SUM(합계T)"},                  # 문서 이름 정의 → 10
    "A7": {"f": "=탭값"},                        # 탭 범위 이름 정의 → 5
    "A8": {"f": "=COUNTA(T!A:A)+t!B4"},         # 소문자 t! 도 같은 탭 → 4 + 2
    "A9": {"f": "=\"T!A1\"&T!A1"},              # 글자 안의 T!A1 은 그대로 → 'T!A1품목'
    "B1": {"v": "T 로 가기", "link": "#T!A1"},
    "B2": {"v": "판매로", "link": "#'판매 1월'!B1"},
    "C1": "사과", "D1": "1월",
    **{f"E{i}": "x" for i in range(1, 7)}, "E7": 1, "E8": 5, "E9": 9,
}
S_CONDS = [{"range": "E1:E3", "type": "formula", "value": "=T!$B$3>4", "style": {"fill": RED}},
           {"range": "E4:E6", "type": "formula", "value": "='판매 1월'!$A$1=100", "style": {"fill": GRN}},
           {"range": "E7:E9", "type": "formula", "value": "=E7<T!B2", "style": {"fill": BLU}}]  # 상대 - E7<T!B2(1<3) · E8<T!B3(5<5) · E9<T!B4(9<2)
S_DV = [{"range": "C1:C3", "type": "list", "source": "T!$A$1:$A$3"},
        {"range": "D1:D3", "type": "list", "source": "'판매 1월'!$B$1:$B$2"}]
CHART = {"type": "chart", "id": "chart1", "chart": "column", "range": "T!A1:B4", "at": "H2", "dx": 0, "dy": 0, "w": 360, "h": 220}
DECK = {"id": DID, "title": "탭 이름 바꾸기 참조", "kind": "sheet", "slides": [], "names": {"합계T": "T!$B$2:$B$4"}, "sheets": [
    {"id": "t01", "name": "S", "cells": S_CELLS, "conds": S_CONDS, "validations": S_DV, "names": {"탭값": "=T!$B$3"}, "drawings": [CHART]},
    {"id": "t02", "name": "T", "cells": T_CELLS, "tables": [{"name": "재고", "ref": "A1:B4", "cols": ["품목", "수량"]}]},
    {"id": "t03", "name": "판매 1월", "cells": P_CELLS}]}


# ---------------------------------------------------------------- 참조 기대(renameRefs 규칙 - 따옴표가 필요하면 '…' · 안의 ' 는 '')
def refs(t, p):
    """t = 탭 T 의 참조 앞붙이(T · '판 매') · p = 탭 '판매 1월' 의 참조 앞붙이('판매 1월' · 'O''Neil')"""
    return {
        "names": {"합계T": f"{t}!$B$2:$B$4"},
        "f": {"t01!A1": f"={t}!B2", "t01!A2": f"=SUM({t}!B2:B4)", "t01!A3": f"=SUM({t}!B:B)", "t01!A4": "=SUM(재고[수량])", "t01!A5": f"={p}!A1*2",
              "t01!A6": "=SUM(합계T)", "t01!A7": "=탭값", "t01!A8": f"=COUNTA({t}!A:A)+{'t' if t == 'T' else t}!B4", "t01!A9": f"=\"T!A1\"&{t}!A1"},
        "link": {"t01!B1": f"#{t}!A1", "t01!B2": f"#{p}!B1"},
        "cf": {"t01#0": f"={t}!$B$3>4", "t01#1": f"={p}!$A$1=100", "t01#2": f"=E7<{t}!B2"},
        "dv": {"t01#0": f"{t}!$A$1:$A$3", "t01#1": f"{p}!$B$1:$B$2"},
        "tn": {"t01": {"탭값": f"={t}!$B$3"}},
        "ch": {"t01#chart1": f"{t}!A1:B4"},
    }


EXP0 = {"tabs": ["S", "T", "판매 1월"], **refs("T", "'판매 1월'")}
EXP1 = {"tabs": ["S", "판 매", "판매 1월"], **refs("'판 매'", "'판매 1월'")}
EXP2 = {"tabs": ["S", "판 매", "O'Neil"], **refs("'판 매'", "'O''Neil'")}
VALS = ["3", "10", "10", "10", "200", "10", "5", "6", "T!A1품목"]  # S!A1:A9 보이는 글 - 이름을 바꿔도 같다
DV_C = ["품목", "사과", "배"]   # C1 ▼ = T!$A$1:$A$3 의 보이는 값
DV_D = ["1월", "2월"]           # D1 ▼ = '판매 1월'!$B$1:$B$2

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('__DID__',__DECK__);
localStorage.removeItem('sheetZoom-__DID__'); localStorage.removeItem('ztabren-sv0');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False)).replace("__DID__", DID)

# 공용 - 모든 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&window.NexaCalc&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED();
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const raw=(id,k)=>{const s=S.deck.sheets[TI(id)]; const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(id,k)=>{const c=raw(id,k); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const TX=(r,c)=>{const e=td(r,c), v=e&&e.querySelector('.cv'); return v?v.textContent.trim():e?e.textContent.trim():null;};
const BG=(r,c)=>{const e=td(r,c); return e?getComputedStyle(e).backgroundColor:null;};
const RED='rgb(255, 0, 0)', GRN='rgb(0, 255, 0)', BLU='rgb(0, 0, 255)';
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const MS=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),...(o||{})}});
const mid=(e)=>{const b=e.getBoundingClientRect(); return [b.left+b.width/2,b.top+b.height/2];};
const lastMenu=()=>{const ms=qa('.menu'); return ms[ms.length-1]||null;};
const menuBtns=()=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')]:[];};
const tabBtn=(id)=>q('#tabs [data-ti="'+TI(id)+'"]');
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(300); } return X.sheet().id===id; };
const put=async(r,c,t)=>{ if(S.edit) X.endEdit(true); X.selectCell(r,c); await w(60); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(400); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const CAN=(o)=>Array.isArray(o)?o.map(CAN):o&&typeof o==='object'?Object.keys(o).sort().reduce((a,k)=>(a[k]=CAN(o[k]),a),{}):o;
const REFS=()=>{ const d=S.deck, o={tabs:d.sheets.map(s=>s.name), names:d.names||null, f:{}, link:{}, cf:{}, dv:{}, tn:{}, ch:{}};
 for(const s of d.sheets){ for(const [k,c] of Object.entries(s.cells||{})) if(c&&typeof c==='object'){ if(c.f) o.f[s.id+'!'+k]=c.f; if(c.link) o.link[s.id+'!'+k]=c.link; }
  (s.conds||[]).forEach((c,i)=>{ if(c.type==='formula') o.cf[s.id+'#'+i]=c.value; }); (s.validations||[]).forEach((v,i)=>{ o.dv[s.id+'#'+i]=v.source||null; });
  if(s.names) o.tn[s.id]=s.names; (s.drawings||[]).forEach(x=>{ if(x.type==='chart') o.ch[s.id+'#'+x.id]=x.range; }); } return o; };
const RDIFF=(g,e)=>{ const bad=[]; for(const k of Object.keys(e)) if(J(CAN(g[k]))!==J(CAN(e[k]))) bad.push([k,g[k],e[k]]); return bad; };
const VALS=()=>[0,1,2,3,4,5,6,7,8].map(r=>TX(r,0));
const CF=()=>({E:[0,1,2].map(r=>BG(r,4)===RED), G:[3,4,5].map(r=>BG(r,4)===GRN), B:[6,7,8].map(r=>BG(r,4)===BLU)});
const CFOK=(c)=>J(c)===J({E:[true,true,true],G:[true,true,true],B:[true,false,false]});
const SV=()=>{const e=q('#draws .drw[data-did="chart1"]'), s=e&&e.querySelector('svg'); if(!s) return null; return {bars:[...s.querySelectorAll('rect:not([rx])')].map(x=>x.getAttribute('height')), lrect:s.querySelectorAll('rect[rx]').length, texts:[...s.querySelectorAll('text')].map(t=>t.textContent)};};
const SV0=()=>{ const t=localStorage.getItem('ztabren-sv0'); return t?JSON.parse(t):null; };
const DVI=async(r,c)=>{ if(S.edit) X.endEdit(true); X.selectCell(r,c); await w(300); const b=q('#dvBtn'); if(!b||b.hidden) return 'no-btn';
 b.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0})); await until(()=>lastMenu(),2000); await w(150);
 const m=lastMenu(); const items=menuBtns().map(x=>x.textContent.trim()); const head=m?m.textContent.trim():'no-menu'; KD(document.activeElement||document.body,'Escape'); await w(250); return items.length?items:head; };
const LOOK=async()=>{ await tab('t01'); await w(300); const r={vals:VALS(), cf:CF(), sv:SV(), dvC:await DVI(0,2), dvD:await DVI(0,3)}; X.selectCell(0,0); await w(150); return r; };
const LOOKOK=(r,dvD)=>J(r.vals)===J(__VALS__)&&CFOK(r.cf)&&!!r.sv&&r.sv.bars.length>=3&&J(r.sv)===J(SV0())&&J(r.dvC)===J(__DVC__)&&J(r.dvD)===J(dvD||__DVD__);
""".replace("__VALS__", json.dumps(VALS, ensure_ascii=False)).replace("__DVC__", json.dumps(DV_C, ensure_ascii=False)).replace("__DVD__", json.dumps(DV_D, ensure_ascii=False))

EXPJ = lambda e: json.dumps(e, ensure_ascii=False)  # noqa: E731


def key(k, code, vk, mod=0, text=None, wait=400):
    """CDP 실제 키 한 번(누름 + 뗌). text 가 있으면 keyDown(글자 이벤트), 없으면 rawKeyDown."""
    down = {"type": "keyDown" if text else "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}
    if text:
        down["text"] = text
        down["unmodifiedText"] = text
    return [{"method": "Input.dispatchKeyEvent", "params": down},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


def typ(t, wait=300):
    """실제 글 입력(CDP Input.insertText)"""
    return [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]


ENTER = key("Enter", "Enter", 13, text="\r", wait=600)
CTRLZ = key("z", "KeyZ", 90, 2, wait=700)  # modifiers Ctrl = 2
CTRLY = key("y", "KeyY", 89, 2, wait=700)

# ---------------------------------------------------------------- ① 처음 상태
S1 = r"""await tab('t01'); await saved(); await w(300); const sv=SV(); if(sv) localStorage.setItem('ztabren-sv0',J(sv));
const g=REFS(), bad=RDIFF(g,__E0__), r=await LOOK();
return (!bad.length&&!!sv&&sv.bars.length>=3&&LOOKOK(r))||J({bad,r,sv});""".replace("__E0__", EXPJ(EXP0))

# ---------------------------------------------------------------- ② 탭 T 두 번 누름(실제 마우스) → '판 매' Enter(실제 키)
S2_PRE = r"""await tab('t02'); await w(200); return !!tabBtn('t02');"""
S2_CDP = r"""const b=tabBtn('t02'); if(!b) return '[]'; const [x,y]=mid(b);
return J([MS('mouseMoved',x,y), MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1}), MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:1}),
 MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:2}), {...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:2}),wait:400}]);"""
S2 = r"""await w(300); const g=REFS(), bad=RDIFF(g,__E1__), r={inp:!!q('#tabs input'), btn:tabBtn('t02')&&tabBtn('t02').textContent.trim(), bad};
return (!r.inp&&r.btn==='판 매'&&!bad.length)||J(r);""".replace("__E1__", EXPJ(EXP1))
S2B = r"""const r=await LOOK(); return LOOKOK(r)||J(r);"""

# ---------------------------------------------------------------- ③ Ctrl+Z 한 번 · Ctrl+Y
S3_PRE = r"""await tab('t01'); X.selectCell(0,0); X.focusGrid(); await w(200); return document.activeElement===ED();"""
S3A = r"""await w(300); const g=REFS(), bad=RDIFF(g,__E0__), r={bad, btn:tabBtn('t02')&&tabBtn('t02').textContent.trim()}; r.look=await LOOK();
return (!bad.length&&r.btn==='T'&&LOOKOK(r.look))||J(r);""".replace("__E0__", EXPJ(EXP0))
S3B = r"""await w(300); const g=REFS(), bad=RDIFF(g,__E1__), r={bad, btn:tabBtn('t02')&&tabBtn('t02').textContent.trim()}; r.look=await LOOK();
return (!bad.length&&r.btn==='판 매'&&LOOKOK(r.look))||J(r);""".replace("__E1__", EXPJ(EXP1))

# ---------------------------------------------------------------- ④ '판매 1월' 오른쪽 클릭 메뉴 → 이름 바꾸기 → "O'Neil"
S4A_CDP = r"""await tab('t01'); const b=tabBtn('t03'); if(!b) return '[]'; const [x,y]=mid(b);
return J([MS('mouseMoved',x,y), MS('mousePressed',x,y,{button:'right',buttons:2,clickCount:1}), {...MS('mouseReleased',x,y,{button:'right',buttons:0,clickCount:1}),wait:400}]);"""
S4A = r"""await until(()=>lastMenu(),2000); const labs=menuBtns().map(b=>b.textContent.trim()), m=lastMenu();
return (labs.includes('이름 바꾸기')&&!!m&&/판매 1월/.test(m.textContent))||J({labs, menu:m&&m.textContent.slice(0,80)});"""
S4B_CDP = r"""const b=menuBtns().find(x=>x.textContent.trim()==='이름 바꾸기'); if(!b) return '[]'; const [x,y]=mid(b);
return J([MS('mouseMoved',x,y), MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1}), {...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:1}),wait:400}]);"""
S4B = r"""await w(300); const g=REFS(), bad=RDIFF(g,__E2__), r={inp:!!q('#tabs input'), menu:!!lastMenu(), btn:tabBtn('t03')&&tabBtn('t03').textContent.trim(), bad};
return (!r.inp&&!r.menu&&r.btn==="O'Neil"&&!bad.length)||J(r);""".replace("__E2__", EXPJ(EXP2))
S4C = r"""const r=await LOOK(); return LOOKOK(r)||J(r);"""

# ---------------------------------------------------------------- ⑤ 저장 → 서버 문서
S5 = r"""const ok=await saved(); const d=await (await fetch('/api/deck/__DID__',{cache:'no-store'})).json(); const s=(d.sheets||[])[0]||{};
const r={ok, tabs:(d.sheets||[]).map(t=>t.name), A1:s.cells&&s.cells.A1&&s.cells.A1.f, A5:s.cells&&s.cells.A5&&s.cells.A5.f, cf1:(s.conds||[])[1]&&s.conds[1].value, dv0:(s.validations||[])[0]&&s.validations[0].source, nm:d.names};
return (ok&&J(r.tabs)===J(["S","판 매","O'Neil"])&&r.A1==="='판 매'!B2"&&r.A5==="='O''Neil'!A1*2"&&r.cf1==="='O''Neil'!$A$1=100"&&r.dv0==="'판 매'!$A$1:$A$3"&&J(r.nm)===J({합계T:"'판 매'!$B$2:$B$4"}))||J(r);""".replace("__DID__", DID)

# ---------------------------------------------------------------- ⑥ 새로 고침 뒤
S6 = r"""await tab('t01'); await w(400); const g=REFS(), bad=RDIFF(g,__E2__), r={bad, btns:qa('#tabs [data-ti]').map(b=>b.textContent.trim())}; r.look=await LOOK();
return (!bad.length&&J(r.btns.slice(0,3))===J(["S","판 매","O'Neil"])&&LOOKOK(r.look))||J(r);""".replace("__E2__", EXPJ(EXP2))

# ---------------------------------------------------------------- ⑦ XLSX 내보내기 → zip 풀어 보기
UNZ = r"""const unz=async(buf,want)=>{ const u=new Uint8Array(buf), dv=new DataView(buf); let e=u.length-22; while(e>=0&&dv.getUint32(e,true)!==0x06054b50) e--; if(e<0) return null;
  const n=dv.getUint16(e+10,true); let p=dv.getUint32(e+16,true); const files={}, names=[];
  for(let i=0;i<n;i++){ const m=dv.getUint16(p+10,true), cs=dv.getUint32(p+20,true), nl=dv.getUint16(p+28,true), xl=dv.getUint16(p+30,true), cl=dv.getUint16(p+32,true), lo=dv.getUint32(p+42,true);
    const name=new TextDecoder().decode(u.subarray(p+46,p+46+nl)); names.push(name);
    if(want(name)){ const ln=dv.getUint16(lo+26,true), lx=dv.getUint16(lo+28,true), d=u.slice(lo+30+ln+lx,lo+30+ln+lx+cs); let b=d;
      if(m===8){ const st=new Blob([d]).stream().pipeThrough(new DecompressionStream('deflate-raw')); b=new Uint8Array(await new Response(st).arrayBuffer()); } files[name]=new TextDecoder().decode(b); }
    p+=46+nl+xl+cl; }
  return {names,files}; };
const DE=(s)=>String(s||'').replace(/&apos;/g,"'").replace(/&#39;/g,"'").replace(/&quot;/g,'"').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&');
"""
S7 = r"""await saved(); const ex=await (await fetch('/api/export/__DID__',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); if(!ex||!ex.ok||!ex.url) return J({ex});
const res=await fetch(ex.url,{cache:'no-store'}), buf=await res.arrayBuffer(), r={url:ex.url, size:buf.byteLength, type:res.headers.get('content-type')};
if(typeof DecompressionStream!=='function') return 'XLSX 내용 확인 못 함 - DecompressionStream 없음 '+J(r);
const z=await unz(buf,(n)=>n==='xl/workbook.xml'||/^xl\/worksheets\/sheet\d+\.xml$/.test(n)||/^xl\/charts\/chart\d+\.xml$/.test(n)); if(!z) return 'XLSX 내용 확인 못 함 - zip 을 읽지 못함 '+J(r);
const wb=DE(z.files['xl/workbook.xml']), s1=DE(z.files['xl/worksheets/sheet1.xml']), ch=DE(z.files['xl/charts/chart1.xml']);
r.tabs=[...wb.matchAll(/<sheet name="([^"]*)"/g)].map(m=>m[1]); r.dn=[...wb.matchAll(/<definedName [^>]*>([^<]*)<\/definedName>/g)].map(m=>m[1]);
r.cf=[...ch.matchAll(/<c:f>(.*?)<\/c:f>/g)].map(m=>m[1]);
const need=["<f>'판 매'!B2</f>","SUM('판 매'!B2:B4)","SUM('판 매'!B:B)","'O''Neil'!A1*2","COUNTA('판 매'!A:A)+'판 매'!B4","'판 매'!$A$1:$A$3","'O''Neil'!$B$1:$B$2","'판 매'!$B$3>4","'O''Neil'!$A$1=100","E7<'판 매'!B2","'판 매'!A1\"","'O''Neil'!B1\""];
r.miss=need.filter(t=>!s1.includes(t)); r.dnMiss=["'판 매'!$B$2:$B$4","'판 매'!$B$3"].filter(t=>!r.dn.includes(t));
const all=[wb,s1,ch].join('\n').replace(/<(v|t)( [^>]*)?>[^<]*<\/(v|t)>/g,''); r.old=[...all.matchAll(/(^|[^\w'"])T!\$?[A-Z]/g)].map(m=>m[0]).slice(0,6); r.oldP=all.includes('판매 1월');
r.parts=z.names.filter(n=>/^xl\/(worksheets|charts)\/./.test(n));
return (J(r.tabs)===J(["S","판 매","O'Neil"])&&!r.miss.length&&!r.dnMiss.length&&r.cf.length>=2&&r.cf.every(f=>f.startsWith("'판 매'!"))&&!r.old.length&&!r.oldP)||J(r);""".replace("__DID__", DID)

# ---------------------------------------------------------------- ⑧ #REF! · 경계
REF_IN = [("F1", "=OFFSET(A1,0,40000)", "#REF!"), ("F2", "=INDIRECT(\"A2000000\")", "#REF!"), ("F3", "=OFFSET(A1,1048576,0)", "#REF!"), ("F4", "=INDIRECT(\"XFE1\")", "#REF!"),
          ("F5", "=OFFSET(A1,1048575,0)", "0"), ("F6", "=INDIRECT(\"XFD1048576\")", "0"), ("F7", "=OFFSET(A1,0,1)", "T 로 가기"), ("F8", "=INDIRECT(\"'판 매'!B3\")", "5")]
S8 = r"""await tab('t01'); const IN=__IN__; for(let i=0;i<IN.length;i++) await put(i,5,IN[i][1]); await w(400);
const got=IN.map((x,i)=>[x[0], raw('t01',x[0])&&raw('t01',x[0]).f, TX(i,5), V('t01',x[0])]);
const bad=got.filter((g,i)=>g[1]!==IN[i][1]||g[2]!==IN[i][2]); const vals=VALS();
return (!bad.length&&J(vals)===J(__VALS__))||J({bad,got,vals});""".replace("__IN__", json.dumps(REF_IN, ensure_ascii=False)).replace("__VALS__", json.dumps(VALS, ensure_ascii=False))

# ---------------------------------------------------------------- ⑨ 칸 링크 실제 Ctrl+클릭 → 'O''Neil' 탭 B1
#   sheet.js:3830 onGridDown - Ctrl(또는 ⌘)+누름이 followCell → followHref(3755) → splitTab('O''Neil'!B1) → switchTab · selectRange · focusGrid
#   S!B2 링크는 ④ 에서 #'O''Neil'!B1 로 바뀌었다(EXP2 link t01!B2)
S9L_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(true); X.selectCell(0,0); X.focusGrid(); await w(200); q('#toast').textContent='';
return J(raw('t01','B2'))===J({v:'판매로',link:"#'O''Neil'!B1"})||J(raw('t01','B2'));"""
S9L_CDP = r"""const e=td(1,1); if(!e) return '[]'; const [x,y]=mid(e);
return J([MS('mouseMoved',x,y,{modifiers:2}), MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1,modifiers:2}), {...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:1,modifiers:2}),wait:500}]);"""
S9L = r"""await w(300); const r={tab:X.sheet().id, cur:{...S.cur}, sel:{...S.sel}, nb:q('#nameBox').value, toast:q('#toast').textContent, foc:document.activeElement===ED()};
return (r.tab==='t03'&&r.cur.r===0&&r.cur.c===1&&J(r.sel)===J({r1:0,c1:1,r2:0,c2:1})&&!/찾을 수 없는/.test(r.toast)&&r.foc)||J(r);"""

# ---------------------------------------------------------------- ⑩ 이름 상자에 실제 키 'O''Neil'!A1 + Enter
#   sheet.js:4283 #nameBox keydown Enter → splitTab(v)(381 - '' → ') → 탭 이름(소문자 비교) 찾기 → switchTab · selectRange · focusGrid
#   시작 칸을 S!C3 로 두어 이름 상자 글이 'C3' - 실제 두 번 누름(낱말 고르기)으로 'C3' 를 고른 뒤 실제 글 입력이 덮어쓴다
S10_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(true); X.selectCell(2,2); await w(200); q('#toast').textContent='';
return q('#nameBox').value==='C3'||J({nb:q('#nameBox').value});"""
S10_CDP = r"""const b=q('#nameBox'); if(!b) return '[]'; const [x,y]=mid(b);
return J([MS('mouseMoved',x,y), MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:1}), MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:1}),
 MS('mousePressed',x,y,{button:'left',buttons:1,clickCount:2}), {...MS('mouseReleased',x,y,{button:'left',buttons:0,clickCount:2}),wait:300}]);"""
S10 = r"""await w(300); const r={tab:X.sheet().id, cur:{...S.cur}, sel:{...S.sel}, nb:q('#nameBox').value, toast:q('#toast').textContent, foc:document.activeElement===ED()};
return (r.tab==='t03'&&r.cur.r===0&&r.cur.c===0&&J(r.sel)===J({r1:0,c1:0,r2:0,c2:0})&&r.nb==='A1'&&!/읽지 못했습니다/.test(r.toast)&&r.foc)||J(r);"""

# ---------------------------------------------------------------- ⑪ 유효성 목록(원본 'O''Neil'!$B$1:$B$2) 칸에 실제 입력
#   sheet.js:1977 endEdit(commit) → dvAfter(1985) → sheetx.js:976 dvVerdict → dvOk(954 - 목록이면 dvItems(875 · splitTab)에 있는가)
#   error.style 이 없으면 'stop'(sheetx.js:979) → undo() · 알림 "데이터 유효성 - 이 칸에는 목록에 있는 값만 넣을 수 있습니다"(dvRule 966) · 그 칸을 다시 고치게 startEdit('edit', 넣은 글)(sheet.js:1988)
#   목록 밖 값 '3월' 을 D1(값 1월)에 → 거절(D1 그대로 1월 · 편집 칸이 '3월' 로 다시 열림) / 목록 안 값 '1월' 을 빈 D2 에 → 받아들임(알림 없음 · 목록 밖 표지 td.dvx 없음)
S11_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(false); X.selectCell(__R__,3); X.focusGrid(); await w(200); q('#toast').textContent='';
return (document.activeElement===ED()&&!S.edit&&J(V('t01','D__K__'))===J(__V0__))||J({foc:document.activeElement===ED(), edit:!!S.edit, v:V('t01','D__K__')});"""
S11A = r"""await w(500); const r={D1:V('t01','D1'), edit:S.edit&&{r:S.edit.r,c:S.edit.c}, ed:ED().value, toast:q('#toast').textContent};
if(S.edit) X.endEdit(false); await w(200); r.after=V('t01','D1');
return (r.D1==='1월'&&!!r.edit&&r.edit.r===0&&r.edit.c===3&&r.ed==='3월'&&r.toast.includes('목록에 있는 값')&&r.after==='1월')||J(r);"""
S11B = r"""await w(500); const e=td(1,3), r={D2:V('t01','D2'), edit:!!S.edit, toast:q('#toast').textContent, dvx:!!(e&&e.classList.contains('dvx')), dvx1:!!(td(0,3)&&td(0,3).classList.contains('dvx'))};
return (r.D2==='1월'&&!r.edit&&!/유효성/.test(r.toast)&&!r.dvx&&!r.dvx1)||J(r);"""
S11A_PRE = S11_PRE.replace("__R__", "0").replace("__K__", "1").replace("__V0__", json.dumps("1월", ensure_ascii=False))
S11B_PRE = S11_PRE.replace("__R__", "1").replace("__K__", "2").replace("__V0__", "null")

S9 = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const b=await del('__DID__'); localStorage.removeItem('sheetZoom-__DID__'); localStorage.removeItem('ztabren-sv0');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"__DID__"')?'listed':'gone';
return (b&&left==='gone')||J({b,left});""".replace("__DID__", DID)


def step(name, js, pre=None, cdp_js=None, cdp=None, extra="", dump=False):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + extra + pre
    if cdp_js:
        s["cdpJs"] = PRE + extra + cdp_js
    if cdp:
        s["cdp"] = cdp
    s["js"] = PRE + extra + js
    if dump:
        s["dump"] = True
    return s


BARE = PRE.split("\n")[0] + "\n"  # w · q · qa · J 만(시트 준비를 기다리지 않는 단계)


def bare(name, js):
    return {"name": name, "js": BARE + js}


SHEET = f"/studio/sheet.html?deck={DID}"
P1 = [
    step("① 처음 상태 - 참조 자리 전부(칸 수식 9 · 칸 링크 2 · 조건부 서식 수식 3 · 유효성 원본 2 · 문서/탭 이름 정의 · 차트 범위)가 덱 그대로 · S!A1:A9 값 3 10 10 10 200 10 5 6 'T!A1품목' · E1:E3 빨강 · E4:E6 초록 · E7 만 파랑 · ▼ C1 품목 사과 배 · D1 1월 2월 · 차트 막대 3개 이상(기준 SVG 저장)", S1),
    step("② 탭 T 를 실제 마우스로 두 번 누름 → 이름 칸에 실제 키 '판 매' + Enter → 입력 칸 사라짐 · 탭 '판 매' · 모든 참조가 '판 매'!(소문자 t! 포함 · 구조적 참조 · 글자 안 \"T!A1\" · '판매 1월'! 은 그대로)",
         S2, pre=S2_PRE, cdp_js=S2_CDP, cdp=typ("판 매") + ENTER),
    step("② 바꾼 뒤 화면 - S!A1:A9 값 그대로(이름 정의 쓰는 A6 · A7 포함) · 조건부 서식 색 그대로 · ▼ C1(원본 '판 매'!$A$1:$A$3) 항목 그대로 · 차트 SVG 가 처음과 같음", S2B),
    step("③ 실제 Ctrl+Z 한 번 → 탭 이름 T 와 모든 참조가 처음 그대로 · 값 · 색 · ▼ · 차트 그대로", S3A, pre=S3_PRE, cdp=CTRLZ),
    step("③ 실제 Ctrl+Y → 다시 '판 매' 와 모든 참조 · 값 · 색 · ▼ · 차트 그대로", S3B, pre=S3_PRE, cdp=CTRLY),
    step("④ 탭 '판매 1월' 실제 오른쪽 클릭 → 탭 메뉴(머리 '판매 1월 · id t03')에 '이름 바꾸기'", S4A, cdp_js=S4A_CDP),
    step("④ 메뉴 '이름 바꾸기' 실제 클릭 → 실제 키 \"O'Neil\" + Enter → 메뉴 · 입력 칸 사라짐 · 탭 \"O'Neil\" · 그 탭 참조가 'O''Neil'!(A5 수식 · B2 링크 · E4:E6 규칙 · D1:D3 원본) · '판 매'! 는 그대로",
         S4B, cdp_js=S4B_CDP, cdp=typ("O'Neil") + ENTER),
    step("④ 바꾼 뒤 화면 - 값 · 색 · ▼ C1 · ▼ D1 1월 2월(원본 'O''Neil'!$B$1:$B$2 - dvItems 가 '' 를 풀지 못하면 여기서 실패 · dvD 를 볼 것) · 차트 그대로", S4C),
    step("⑤ 저장(S.dirty 꺼짐) → 서버 문서(GET /api/deck/ztabren) 탭 이름 S · 판 매 · O'Neil · A1 · A5 수식 · 조건부 서식 · 유효성 원본 · 문서 이름 정의가 새 이름", S5),
]
P2 = [
    step("⑥ 새로 고침(다음 쪽) 뒤 - 탭 단추 S · 판 매 · O'Neil · 참조 자리 전부 새 이름 · 값 · 색 · ▼ · 차트 SVG 가 처음과 같음", S6),
    step("⑦ XLSX 내보내기(POST /api/export/ztabren · Office 없음) → 받은 zip 을 브라우저에서 풀어(DecompressionStream) workbook.xml 탭 이름 S · 판 매 · O'Neil · 이름 정의 '판 매'! · sheet1.xml 수식 · 유효성 · 조건부 서식 · 링크 · chart1.xml c:f 가 새 이름 · 옛 이름(T! · 판매 1월) 없음",
         S7, extra=UNZ),
    step("⑧ #REF! - 칸 F1:F4 =OFFSET(A1,0,40000) · =INDIRECT(\"A2000000\") · =OFFSET(A1,1048576,0) · =INDIRECT(\"XFE1\") 은 '#REF!' / 경계 F5 =OFFSET(A1,1048575,0) · F6 =INDIRECT(\"XFD1048576\") 은 '0' · 대조 F7 =OFFSET(A1,0,1) 'T 로 가기' · F8 =INDIRECT(\"'판 매'!B3\") '5' · S!A1:A9 값 그대로", S8),
    step("⑨ 칸 링크 S!B2(#'O''Neil'!B1)를 실제 Ctrl+클릭 → 탭 O'Neil(t03) · 고른 칸 B1 · 격자 초점 · '찾을 수 없는 링크 대상' 알림 없음",
         S9L, pre=S9L_PRE, cdp_js=S9L_CDP),
    step("⑩ S!C3 에서 이름 상자를 실제 두 번 눌러 'C3' 고름 → 실제 키 'O''Neil'!A1 + Enter → 탭 O'Neil(t03) · 고른 칸 A1 · 이름 상자 A1 · '셀 주소를 읽지 못했습니다' 알림 없음",
         S10, pre=S10_PRE, cdp_js=S10_CDP, cdp=typ("'O''Neil'!A1") + ENTER),
    step("⑪ 유효성 목록 칸 D1(원본 'O''Neil'!$B$1:$B$2 · 값 1월)에 실제 키 '3월' + Enter → 거절(중지 - D1 그대로 1월 · 편집 칸이 '3월' 로 다시 열림 · 알림 '목록에 있는 값') → 편집 취소",
         S11A, pre=S11A_PRE, cdp=typ("3월") + ENTER),
    step("⑪ 빈 D2 에 실제 키 '1월'(목록 안) + Enter → 받아들임(D2 = 1월 · 편집 끝 · 유효성 알림 없음 · D1 · D2 에 목록 밖 표지 td.dvx 없음)",
         S11B, pre=S11B_PRE, cdp=typ("1월") + ENTER),
]
P3 = [bare("정리 - ztabren 지우기(POST /api/decks delete → 휴지통) · 덱 목록에 없음 · localStorage 차트 기준 지움", S9)]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "탭 이름 바꾸기 시험 시트 만들기(ztabren - 탭 S · T · 판매 1월 + 문서 이름 정의)", "js": MAKE}]},
    {"url": SHEET, "wait": 3000, "steps": P1},
    {"url": SHEET, "wait": 3000, "steps": P2},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P3},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, sum(len(p["steps"]) for p in doc["pages"]))
