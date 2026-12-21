# 시트 XLSX 충실도(6e48cb2 · b458219 · 7017c2d · 578119c · 305329a · d79792a · 244eb9a · 5629a7a · 85e5762) → studio/tests/scenarios/xlsxfid_test.json
#   ① 칸 링크(셀 키 link · linkTip · Ctrl+K · 오른쪽 메뉴 '링크…' · Ctrl+클릭 · 파랑 #0563C1 밑줄) ② 정렬 확장(indent · rot · shrink · distributed · 도구줄 ⇤ ⇥)
#   ③ 탭 색 · 숨기기 · 숨긴 시트 › · 머리글 표시 · 확대 비율 ④ 채움 무늬 · 그라데이션 · 대각선 · 이중 테두리 · 첨자 · 이중 밑줄
#   ⑤ 데이터 유효성 전 종류(창 · 중지/경고/정보 · #dvTip · td.dvx) ⑥ 페이지 설정 ⑦ 시트 보호 · 잠금 칸 ⑧ 행 그룹(윤곽) ⑨ XLSX 왕복
# 덱 = zxlsxfid(이 시나리오 전용 · 탭 S1 S2 S3 P). 끝에 덱(과 가져온 문서)을 지운다(휴지통). 서버 API 만 - Office 를 띄우지 않는다(그림 없는 통합 문서).
# ⑨ 기대값은 끝 상태 문서를 파이썬 export_xlsx.export → sheet_import.to_doc(asset_root 없음)로 실측한 값(2026-12-21 · 59ff091 뒤) - 완전히 같음(탭 키 전부 · id · size 만 뺌):
#   B2 align left 안 붙음(글 칸 들여쓰기) · 숨긴 행(그룹)에 rows 높이 안 생김 · 그라데이션 deg 0 · 대각선 w 1 은 '적지 않는 꼴'이라 덱 JSON 에서도 뺀다(편집기 꼴). 경고 없음.
# 쪽: P0 덱 만들기 → P1 ⓪~⑨ → P2 ⑩ 정리
#   python mk_xlsxfid.py [--out <json>]
import copy
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "xlsxfid_test.json"

LONG = "아주 긴 글자를 칸에 맞춰 줄입니다"
CELLS = {
    "A1": "목차",  # ① Ctrl+K → link #S2!B2
    "C1": {"v": "툴팁", "link": "https://example.com/a", "linkTip": "예제 사이트"},
    "B2": "들여쓰기",  # ② 셀 서식 창 indent 2 · rot 45 · 도구줄 ⇥ ⇤
    "B3": LONG,  # ② 셀에 맞춤
    "B4": {"v": "균등", "align": "distributed", "valign": "middle"},
    "D1": {"v": "무늬", "pat": {"t": "darkHorizontal", "fg": "#FF0000", "bg": "#FFFF00"}},
    "D2": {"v": "회색", "pat": {"t": "gray125", "fg": "#000000", "bg": "#FFFFFF"}},
    "D3": {"v": "그라데", "grad": {"stops": [[0, "#FF0000"], [1, "#0000FF"]]}},  # deg 0 · w 1 = 기본값(적지 않는 꼴 - 59ff091)
    "D4": {"v": "대각", "diag": {"down": True, "c": "#00B050"}},
    "D5": {"v": "이중", "bd": {"b": {"c": "#000000", "w": 2.25, "dbl": True}}},
    "D6": {"v": "첨자", "va": "super", "u": "double"},
    "C4": 1,  # ⑦ 잠긴 칸
    "C5": 1,  # ⑦ 셀 서식 → 보호 → 잠금 끔
}
VALID = [  # ⑤ E1:E5 정수 1~10(중지)은 창으로 더한다
    {"range": "F1:F3", "type": "decimal", "op": "le", "v1": 100, "error": {"title": "확인", "text": "100 이하 권장", "style": "warning"}},
    {"range": "G1:G3", "type": "textLength", "op": "le", "v1": 3, "error": {"style": "information"}},
]
PW = {"allow": [], "pw": {"legacy": "CC1A"}}
DECK = {"id": "zxlsxfid", "title": "XLSX 충실도", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "S1", "zoom": 90, "cells": CELLS, "validations": VALID},
    {"id": "t02", "name": "S2", "cells": {"B2": "여기"}},
    {"id": "t03", "name": "S3", "cells": {"A1": "숨김"}},
    {"id": "t04", "name": "P", "cells": {"A1": "암호"}, "protect": PW},
]}
SS = ["xf_imp"]

# 끝 상태(①~⑧ 뒤) - ⑨ 에서 화면 문서와 견준다
DV_E = {"range": "E1:E5", "type": "whole", "v1": 1, "v2": 10, "prompt": {"title": "정수", "text": "1~10"}}
PRINT = {"landscape": True, "paper": 9, "titleRows": "1:2"}
PROT = {"allow": ["selectLockedCells", "selectUnlockedCells"]}
OUTLINE = {"rows": {"2": 1, "3": 2, "4": 2, "5": 1}, "closedRows": ["6"]}
FIN = copy.deepcopy(DECK)
s1 = FIN["sheets"][0]
s1["cells"].update({"A1": {"v": "목차", "link": "#S2!B2"}, "B1": "예제", "B2": {"v": "들여쓰기", "indent": 2, "rot": 45}, "B3": {"v": LONG, "shrink": True},
                    "E1": 7, "F2": 150, "G1": "abcd", "C5": {"v": 42, "unlock": True}})
s1.update({"headers": False, "validations": VALID + [DV_E], "print": PRINT, "protect": PROT, "outline": OUTLINE, "hiddenRows": ["2", "3", "4", "5"]})
FIN["sheets"][2].update({"tabColor": "#FF0000", "hidden": True})
IMP = copy.deepcopy(FIN)  # 가져온 쪽 = 끝 상태 그대로(59ff091 뒤 실측 - 차이 없음)

PK = ["v", "link", "linkTip", "indent", "rot", "shrink", "align", "valign", "pat", "grad", "diag", "bd", "va", "u", "unlock", "hideF"]
TK = ["name", "hidden", "tabColor", "headers", "zoom", "print", "protect", "outline", "hiddenRows", "validations", "rows", "cols", "hiddenCols"]  # rows = 숨긴 행 높이(옛 29px)가 생기면 잡는다



def proj(d):  # JS PD 와 같은 투영(값이 있는 키만 · 칸은 PK 만)
    res = []
    for s in d["sheets"]:
        t = {k: s[k] for k in TK if k in s}
        t["cells"] = {k: {kk: (c if isinstance(c, dict) else {"v": c})[kk] for kk in PK if (c if isinstance(c, dict) else {"v": c}).get(kk) is not None} for k, c in s["cells"].items()}
        res.append(t)
    return res


MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zxlsxfid',__DECK__);
for (const k of __SS__) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-zxlsxfid');
return a===200||'put '+a;""".replace("__DECK__", json.dumps(DECK, ensure_ascii=False)).replace("__SS__", json.dumps(SS))

# 공용 - 모든 단계(pre · js) 앞에 붙인다(mk_numfmt · mk_fnp1 과 같은 도우미 + 메뉴 · 탭 메뉴 · 알림)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#xData')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED();
const SK=(o)=>Array.isArray(o)?o.map(SK):o&&typeof o==='object'?Object.keys(o).sort().reduce((a,k)=>(a[k]=SK(o[k]),a),{}):o; const JK=(o)=>J(SK(o));
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const SH=(id)=>S.deck.sheets[TI(id||'t01')];
const raw=(k,id)=>{const s=SH(id); const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(k,id)=>{const c=raw(k,id); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const rc=(k)=>{const m=k.match(/^([A-Z])(\d+)$/); return [+m[2]-1, m[1].charCodeAt(0)-65];};
const td=(k)=>{const [r,c]=rc(k); return q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');};
const CV=(k)=>{const e=td(k); return e&&e.querySelector('.cv');};
const SPN=(k)=>{const e=td(k); return e&&e.querySelector('.cv span');};
const CS=(e)=>e?getComputedStyle(e):{};
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(300); } return X.sheet().id===id; };
const sel=async(k)=>{ if(S.edit) X.endEdit(true); const [r,c]=rc(k); X.selectCell(r,c); await w(150); };
const put=async(k,t)=>{ await sel(k); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const srv=async(id)=>await (await fetch('/api/deck/'+(id||'zxlsxfid'),{cache:'no-store'})).json();
const TOAST=()=>{const t=q('#toast'); return t?t.textContent:null;};
const clrT=()=>{const t=q('#toast'); if(t){ t.textContent=''; t.classList.remove('show'); }};
const closeM=()=>qa('.menu').forEach(m=>m.remove());
const lastMenu=()=>{const ms=qa('.menu:not(.nx-color)'); return ms[ms.length-1]||null;};
const MENU=()=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].map(b=>b.textContent):null;};
const MBTN=(t)=>{const m=lastMenu(); return m?[...m.querySelectorAll('button[data-i]')].find(b=>b.textContent.replace(/^✓ /,'').replace(/›$/,'')===t)||null:null;};
const MCLICK=async(t)=>{const b=MBTN(t); if(b) b.click(); await w(250); return !!b;};
const dataM=async()=>{ closeM(); if(S.edit) X.endEdit(true); q('#xData').click(); await w(250); return MENU(); };
const tabM=async(id)=>{ closeM(); const b=q('#tabs [data-ti="'+TI(id)+'"]'); b.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:60,clientY:300})); await w(250); return MENU(); };
const LINK='rgb(5, 99, 193)';
const LOCKED="보호된 시트의 잠긴 칸입니다 - 탭 오른쪽 메뉴 '시트 보호 해제' 뒤에 고치세요";
"""

# ---------------------------------------------------------------- P1
S0 = r"""await tab('t01'); await saved(); const c1=td('C1');
const r={tabs:S.deck.sheets.map(s=>s.name), z:N.zoom(), A1:V('A1'), c1t:c1&&c1.getAttribute('title'), c1c:CS(SPN('C1')).color, c1u:CS(CV('C1')).textDecorationLine, b4:CS(CV('B4')).textAlignLast, b4w:CV('B4')&&CV('B4').classList.contains('wrap'),
 nx:typeof NexaSheetX.dvDialog+typeof NexaSheetX.group+typeof NexaSheetX.fold+typeof NexaSheetX.showLevel+typeof NexaSheetX.dvVerdict};
return (J(r.tabs)===J(['S1','S2','S3','P'])&&Math.abs(r.z-0.9)<0.01&&r.A1==='목차'&&r.c1t==='예제 사이트 - Ctrl+클릭 = 링크로 이동'&&r.c1c===LINK&&/underline/.test(r.c1u)&&r.b4==='justify'&&r.b4w&&r.nx==='functionfunctionfunctionfunctionfunction')||J(r);"""

# ① 실제 키 Ctrl+K(CDP) - window.prompt 를 바꿔 두면 NexaDialog.prompt 가 그 함수를 부른다(묻지 않음)
S1A_PRE = r"""await tab('t01'); closeM(); await sel('A1'); X.focusGrid(); await w(100); window.__op=window.prompt; window.__pq=[]; window.prompt=(m,d)=>{window.__pq.push(m); return '#S2!B2';}; window.__u=S.undo.length; return document.activeElement===ED()||'focus';"""
S1A = r"""await w(300); window.prompt=window.__op; const a1=td('A1');
const r={pq:window.__pq.length, link:(raw('A1')||{}).link, v:V('A1'), du:S.undo.length-window.__u, col:CS(SPN('A1')).color, u:CS(CV('A1')).textDecorationLine, t:a1&&a1.getAttribute('title')};
return (r.pq===1&&r.link==='#S2!B2'&&r.v==='목차'&&r.du===1&&r.col===LINK&&/underline/.test(r.u)&&r.t==='#S2!B2 - Ctrl+클릭 = 링크로 이동')||J(r);"""

S1B = r"""await tab('t01'); await sel('A1');
td('A1').dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:30,clientY:120})); await w(300); const m1=MENU(); closeM();
await sel('A1'); td('A1').dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,button:0,ctrlKey:true})); await w(400);
const r={m1:!!m1&&m1.some(t=>t.startsWith('링크 고치기…')), jump:X.sheet().id, cur:[S.cur.r,S.cur.c]};
await tab('t01'); await sel('B1'); const op=window.prompt; let n=0;
window.prompt=()=>(++n===1?'https://example.com':'예제'); N.insertLink(); await w(400); r.n=n; r.B1=JK(raw('B1')); r.b1c=CS(SPN('B1')).color;
await sel('B1'); td('B1').dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:90,clientY:120})); await w(300); r.m2=(MENU()||[]).filter(t=>/^링크/.test(t)); closeM();
await sel('B1'); window.prompt=()=>''; N.insertLink(); await w(400); window.prompt=op; r.B1b=raw('B1'); r.b1c2=CS(SPN('B1')).color;
const ok=r.m1&&r.jump==='t02'&&J(r.cur)===J([1,1])&&r.n===2&&r.B1===JK({v:'예제',link:'https://example.com'})&&r.b1c===LINK&&r.m2.length===1&&r.m2[0].startsWith('링크 고치기…')
 &&(r.B1b==='예제'||JK(r.B1b)===JK({v:'예제'}))&&r.b1c2!==LINK;
return ok||J(r);"""

# ② 셀 서식 창(N.formatDialog = Ctrl+1 과 같은 길) - 맞춤 줄의 들여쓰기 · 글 회전 · 셀에 맞춤
S2 = r"""await tab('t01'); const u0=S.undo.length; const r={};
const dlg=async(k,fn)=>{ await sel(k); N.formatDialog(); await w(250); const d=q('.fmtDlg'); if(!d) return false; const g=(x)=>d.querySelector('[data-k="'+x+'"]'); fn(g); d.querySelector('[data-d="ok"]').click(); await w(400); return !q('.fmtDlg'); };
r.d1=await dlg('B2',(g)=>{ r.has=['indent','rot','vert','shrink','va','lock','hideF'].every(x=>!!g(x)); r.al=[...g('align').options].map(o=>o.value).join(','); g('indent').value='2'; g('rot').value='45'; });
r.d2=await dlg('B3',(g)=>{ g('shrink').checked=true; });
r.B2=JK(raw('B2')); r.B3=JK(raw('B3')); r.tf=SPN('B2')&&SPN('B2').style.transform; r.pl=CV('B2')&&CV('B2').style.paddingLeft;
const fs=CV('B3')&&CV('B3').style.fontSize; r.fs=fs; r.def=X.defSize();
await sel('B2'); q('#tools [data-t="indInc"]').click(); await w(300); r.i1=(raw('B2')||{}).indent; r.pl1=CV('B2')&&CV('B2').style.paddingLeft;
q('#tools [data-t="indDec"]').click(); await w(300); r.i2=(raw('B2')||{}).indent; r.du=S.undo.length-u0;
r.bt=[q('#tools [data-t="indDec"]'),q('#tools [data-t="indInc"]')].map(b=>b?b.textContent:null);
return (r.has&&r.al===',left,center,right,fill,justify,distributed'&&r.d1&&r.d2&&r.B2===JK({v:'들여쓰기',indent:2,rot:45})&&r.B3===JK({v:__LONG__,shrink:true})
 &&r.tf==='rotate(-45deg)'&&r.pl==='22px'&&/pt$/.test(r.fs||'')&&parseFloat(r.fs)<r.def&&r.i1===3&&r.pl1==='31px'&&r.i2===2&&r.du===4&&J(r.bt)===J(['⇤','⇥']))||J(r);""".replace("__LONG__", json.dumps(LONG, ensure_ascii=False))

# ③ 탭 메뉴 - 탭 색(공용 색 창 #hex 칸 + Enter · 최근/마지막 색 기억은 되돌려 둔다) · 숨기기 · 숨긴 시트 › · 마지막 보이는 탭 · 머리글 표시
S3 = r"""await tab('t01'); const LR=['nexa-recent-colors','nexa-last-colors'].map(k=>[k,localStorage.getItem(k)]); const r={};
r.m=await tabM('t03'); await MCLICK('탭 색…'); await w(250); const hx=q('.nx-color [data-nc-hex]'); r.hx=!!hx;
if(hx){ hx.value='#ff0000'; hx.dispatchEvent(new Event('input',{bubbles:true})); KD(hx,'Enter'); await w(300); }
for(const [k,v] of LR){ if(v==null) localStorage.removeItem(k); else localStorage.setItem(k,v); }
r.tc=SH('t03').tabColor; const tb=q('#tabs [data-ti="2"]'); r.ts=tb&&tb.getAttribute('style');
await tabM('t03'); await MCLICK('숨기기'); r.hid=SH('t03').hidden; r.cls=q('#tabs [data-ti="2"]').classList.contains('hid');
r.m3=await tabM('t03'); r.m1=await tabM('t01'); r.sub=MBTN('숨긴 시트')?(await MCLICK('숨긴 시트'),MENU()):null; closeM();
X.mutate(()=>{ SH('t02').hidden=true; SH('t04').hidden=true; }); await w(300);
await tabM('t01'); const hb=MBTN('숨기기'); r.last=hb?hb.disabled:'none'; await MCLICK('숨긴 시트'); r.sub2=MENU(); await MCLICK('S2 숨기기 취소'); r.s2=SH('t02').hidden||false;
X.mutate(()=>{ delete SH('t04').hidden; }); await w(300);
r.mh=await tabM('t01'); await MCLICK('행·열 머리글 표시(엑셀)'); r.hd=SH('t01').headers; r.mh2=await tabM('t01'); closeM(); r.th=qa('#grid th[data-col]').length>0;
const has=(m,t)=>!!m&&m.includes(t);
return (has(r.m,'탭 색…')&&has(r.m,'페이지 설정…')&&has(r.m,'시트 보호…')&&has(r.m,'숨기기')&&r.hx&&r.tc==='#FF0000'&&/#FF0000/.test(r.ts||'')&&r.hid===true&&r.cls
 &&has(r.m3,'숨기기 취소')&&has(r.m1,'숨긴 시트›')&&J(r.sub)===J(['‹ 숨긴 시트','S3 숨기기 취소'])&&r.last===true&&J(r.sub2)===J(['‹ 숨긴 시트','S2 숨기기 취소','S3 숨기기 취소','P 숨기기 취소'])&&r.s2===false&&!SH('t04').hidden
 &&has(r.mh,'✓ 행·열 머리글 표시(엑셀)')&&r.hd===false&&has(r.mh2,'행·열 머리글 표시(엑셀)')&&r.th)||J(r);"""

# ④ 채움 무늬 · 그라데이션 · 대각선 · 이중선 · 첨자 · 이중 밑줄(덱 JSON 으로 넣은 칸의 그리기)
S4 = r"""await tab('t01'); const bg=(k)=>CS(td(k)).backgroundColor, bi=(k)=>CS(CV(k)).backgroundImage;
const r={d1:[bg('D1'),bi('D1')], d2:[bg('D2'),bi('D2')], d3:[bg('D3'),bi('D3')], d4:bi('D4'), d5:[td('D5')&&td('D5').style.backgroundImage, CS(td('D5')).borderBottomColor],
 d6:[SPN('D6')&&SPN('D6').style.fontSize, SPN('D6')&&SPN('D6').style.top, CS(CV('D6')).textDecorationLine, CS(CV('D6')).textDecorationStyle]};
return (r.d1[0]==='rgb(255, 255, 0)'&&/repeating-linear-gradient/.test(r.d1[1])&&/rgb\(255, 0, 0\)/.test(r.d1[1])
 &&r.d2[0]==='rgb(223, 223, 223)'&&r.d2[1]==='none'
 &&r.d3[0]==='rgb(255, 0, 0)'&&/linear-gradient\(90deg, rgb\(255, 0, 0\) 0%, rgb\(0, 0, 255\) 100%\)/.test(r.d3[1])
 &&/linear-gradient\(to (right bottom|bottom right)/.test(r.d4)&&/rgb\(0, 176, 80\)/.test(r.d4)
 &&/linear-gradient\((180deg, )?rgb/.test(r.d5[0]||'')&&r.d5[1]==='rgba(0, 0, 0, 0)'
 &&r.d6[0]==='0.7em'&&r.d6[1]==='-0.45em'&&/underline/.test(r.d6[2])&&r.d6[3]==='double')||J(r);"""

# ⑤ 데이터 ▾ 메뉴 정리 + 데이터 유효성 검사 창(E1:E5 정수 1~10 · 입력 메시지)
# 최상위 14개(sheetx.js dataMenu - 6259ffb: 정렬… · 표 › · 이동 옵션… · 조건부 서식 › 더함 · 필터 없는 탭)
DMENU = ['필터 켜기 (Ctrl+Shift+L)', '필터 지우기(모든 조건)', '다시 적용', '정렬…', '중복된 항목 제거…', '텍스트 나누기…(한 열 → 여러 열)', '숨기기›', '표›', '그룹›',
         '데이터 유효성 검사…', '드롭다운 목록 만들기·고치기…', '유효성 지우기(고른 범위)', '이동 옵션…', '조건부 서식›']
S5A = r"""await tab('t01'); const r={}; r.m=await dataM(); closeM();
X.selectRange({r1:0,c1:4,r2:4,c2:4}); await w(150); await dataM(); await MCLICK('데이터 유효성 검사…'); await w(200);
const d=q('.fmtDlg'); r.dlg=!!d; if(!d) return J(r); const g=(k)=>d.querySelector('[data-k="'+k+'"]');
r.head=d.querySelector('b').textContent; r.types=[...g('type').options].map(o=>o.value).join(',');
g('type').value='whole'; g('type').dispatchEvent(new Event('change',{bubbles:true})); r.l1=g('l1').textContent; r.v2h=g('v2W').hidden; r.drop=g('dropW').hidden;
g('v1').value='1'; g('v2').value='10'; g('pt').value='정수'; g('px').value='1~10'; clrT(); d.querySelector('[data-d="ok"]').click(); await w(400);
r.gone=!q('.fmtDlg'); r.dv=JK((SH().validations||[]).find(x=>x.range==='E1:E5')||null); r.t=TOAST(); r.n=(SH().validations||[]).length;
await sel('E1'); await w(200); const tip=q('#dvTip'); r.tip=tip&&!tip.hidden?tip.textContent:null; r.btn=!!q('#dvBtn')&&!q('#dvBtn').hidden;
await sel('A3'); await w(200); r.tip2=!q('#dvTip')||q('#dvTip').hidden;
const has=(t)=>!!r.m&&r.m.includes(t);
return (J(r.m)===J(__DM__)&&!has('고른 행 숨기기')&&!r.m.some(t=>/드롭다운 지우기/.test(t))
 &&r.dlg&&r.head==='데이터 유효성 검사 - S1!E1:E5'&&r.types==='any,whole,decimal,list,date,time,textLength,custom'&&r.l1==='최솟값'&&!r.v2h&&r.drop
 &&r.gone&&r.dv===JK(__DV__)&&r.t==='E1:E5 에 데이터 유효성을 걸었습니다'&&r.n===3&&r.tip==='정수\n1~10'&&!r.btn&&r.tip2)||J(r);""".replace("__DV__", json.dumps(DV_E, ensure_ascii=False)).replace(
    "__DM__", json.dumps(DMENU, ensure_ascii=False))

S5B = r"""await tab('t01'); clrT(); const u0=S.undo.length; await put('E1','15'); await w(200);
const r={edit:S.edit?[S.edit.r,S.edit.c]:null, val:ED().value, v:V('E1'), t:TOAST(), du:S.undo.length-u0};
X.endEdit(false); await w(200); await put('E1','7'); r.v2=V('E1'); r.edit2=!!S.edit; r.dvx=td('E1').classList.contains('dvx');
return (J(r.edit)===J([0,4])&&r.val==='15'&&r.v===null&&r.t==='데이터 유효성 - 이 칸에는 정수 1 ~ 10 사이만 넣을 수 있습니다'&&r.v2===7&&!r.edit2&&!r.dvx)||J(r);"""

S5C = r"""await tab('t01'); const oc=window.confirm; const msgs=[]; const r={};
window.confirm=(m)=>{msgs.push(m); return false;}; await put('F1','150'); await w(300); r.F1=V('F1'); r.c1=msgs.slice();
window.confirm=(m)=>{msgs.push(m); return true;}; await put('F2','150'); await w(300); r.F2=V('F2'); r.n=msgs.length;
window.confirm=oc; clrT(); await put('G1','abcd'); await w(200); r.G1=V('G1'); r.t=TOAST(); r.edit=!!S.edit;
await w(200); r.dvx=['F2','G1','F1','E1'].map(k=>td(k).classList.contains('dvx'));
return (r.F1===null&&J(r.c1)===J(['100 이하 권장\n\n계속할까요?'])&&r.F2===150&&r.n===2&&r.G1==='abcd'&&r.t==='데이터 유효성 - 이 칸에는 글 길이 ≤ 3만 넣을 수 있습니다'&&!r.edit&&J(r.dvx)===J([true,true,false,false]))||J(r);"""

# ⑥ 탭 메뉴 '페이지 설정…' - 가로 · A4(9) · 반복할 행 1:2 (여백은 기본 그대로 - cm ↔ 인치 반올림이 기본과 0.005 안)
S6 = r"""await tab('t01'); await tabM('t01'); await MCLICK('페이지 설정…'); await w(200); const r={}; let d=q('.fmtDlg'); r.dlg=!!d; if(!d) return J(r);
let g=(k)=>d.querySelector('[data-k="'+k+'"]'); r.head=d.querySelector('b').textContent; r.papers=[...g('paper').options].map(o=>o.value).join(',');
g('or').value='l'; g('paper').value='9'; g('titleRows').value='1:2'; d.querySelector('[data-d="ok"]').click(); await w(400);
r.gone=!q('.fmtDlg'); r.p=JK(SH().print||null);
await tabM('t01'); await MCLICK('페이지 설정…'); await w(200); d=q('.fmtDlg'); g=(k)=>d.querySelector('[data-k="'+k+'"]'); r.back=d?[g('or').value,g('paper').value,g('titleRows').value,g('mt').value]:null; if(d) KD(g('area'),'Escape'); await w(200); r.gone2=!q('.fmtDlg');
return (r.head==='페이지 설정 - S1'&&r.papers===',9,8,11,12,13,1,5'&&r.gone&&r.p===JK(__PRINT__)&&J(r.back)===J(['l','9','1:2','1.91'])&&r.gone2)||J(r);""".replace("__PRINT__", json.dumps(PRINT, ensure_ascii=False))

# ⑦ 셀 서식 → 보호(잠금 끔 C5) · 탭 메뉴 '시트 보호…'
S7A = r"""await tab('t01'); const r={}; await sel('C5'); N.formatDialog(); await w(250); let d=q('.fmtDlg'); r.dlg=!!d; if(!d) return J(r);
r.lock=d.querySelector('[data-k="lock"]').checked; d.querySelector('[data-k="lock"]').checked=false; d.querySelector('[data-d="ok"]').click(); await w(400); r.C5=JK(raw('C5'));
r.m=await tabM('t01'); await MCLICK('시트 보호…'); await w(200); d=q('.fmtDlg'); r.dlg2=!!d; if(!d) return J(r);
r.head=d.querySelector('b').textContent; r.on=qa('.fmtDlg input[type=checkbox]').filter(x=>x.checked).map(x=>x.dataset.k); r.cnt=qa('.fmtDlg input[type=checkbox]').length;
clrT(); d.querySelector('[data-d="ok"]').click(); await w(400); r.p=JK(SH().protect||null); r.t=TOAST(); r.m2=await tabM('t01'); closeM();
return (r.lock===true&&r.C5===JK({v:1,unlock:true})&&r.m.includes('시트 보호…')&&r.head==='시트 보호 - S1'&&J(r.on)===J(['selectLockedCells','selectUnlockedCells'])&&r.cnt===15
 &&r.p===JK(__PROT__)&&r.t==='"S1" 을 보호했습니다 - 잠긴 칸은 고칠 수 없습니다'&&r.m2.includes('시트 보호 해제')&&!r.m2.includes('시트 보호…'))||J(r);""".replace("__PROT__", json.dumps(PROT))

S7B = r"""await tab('t01'); const u0=S.undo.length; const r={};
clrT(); await put('C4','99'); r.a=[V('C4'),!!S.edit,TOAST()];
await sel('C4'); clrT(); KD(ED(),'Delete'); await w(250); r.b=[V('C4'),TOAST()];
await sel('C4'); clrT(); KD(ED(),'b',{ctrlKey:true}); await w(250); r.c=[J(raw('C4')),TOAST()];
await sel('C4'); clrT(); N.formatDialog(); await w(250); r.d=[!!q('.fmtDlg'),TOAST()]; qa('.fmtDlg').forEach(x=>x.remove());
await put('C5','42'); r.e=JK(raw('C5')); r.du=S.undo.length-u0;
const pw0=JK(SH('t04').protect); r.mp=await tabM('t04'); clrT(); await MCLICK('시트 보호 해제'); await w(200); r.pt=TOAST(); r.pw=JK(SH('t04').protect)===pw0&&pw0===JK(__PW__);
const L=LOCKED;
return (J(r.a)===J([1,false,L])&&J(r.b)===J([1,L])&&J(r.c)===J(['1',L])&&J(r.d)===J([false,L])&&r.e===JK({v:42,unlock:true})&&r.du===1
 &&r.mp.includes('시트 보호 해제')&&r.pt==='암호가 있어 해제할 수 없습니다 - 엑셀에서 암호로 해제하세요(보호는 그대로 둡니다)'&&r.pw)||J(r);""".replace("__PW__", json.dumps(PW))

# ⑧ 데이터 ▾ 그룹 › - 행 2~5 묶기 · 접기 · 펴기 · 3~4 한 수준 더 · 수준까지 보이기 · 끝에 다시 접음(⑨ 왕복 대상)
S8 = r"""await tab('t01'); const r={}; const OL=()=>JK(SH().outline||null), HR=()=>J(SH().hiddenRows||null);
const grp=async(t)=>{ await dataM(); await MCLICK('그룹'); const m=MENU(); await MCLICK(t); return m; };
X.selectRange({r1:1,c1:0,r2:4,c2:0}); await w(150); r.gm=await grp('행 그룹'); r.o1=OL(); const th=q('#grid th[data-row="1"]'); r.th=th?[th.getAttribute('title'),th.style.boxShadow]:null;
X.selectCell(2,0); await w(150); await grp('행 그룹 접기'); r.o2=OL(); r.h2=HR(); r.cur=S.cur.r; r.thHid=!q('#grid th[data-row="2"]');
await grp('행 그룹 펴기'); r.o3=OL(); r.h3=HR();
X.selectRange({r1:2,c1:0,r2:3,c2:0}); await w(150); await grp('행 그룹'); r.o4=OL();
await dataM(); await MCLICK('그룹'); await MCLICK('행 수준까지 보이기'); r.lv=MENU(); await MCLICK('수준 2'); r.h5=HR();
await dataM(); await MCLICK('그룹'); await MCLICK('행 수준까지 보이기'); await MCLICK('수준 1'); r.h6=HR();
await dataM(); await MCLICK('그룹'); await MCLICK('행 수준까지 보이기'); await MCLICK('수준 3'); r.h7=HR();
X.selectCell(1,0); await w(150); await grp('행 그룹 접기'); r.o8=OL(); r.h8=HR(); closeM();
const L4=J(['2','3','4','5']);
return (J(r.gm)===J(['‹ 그룹','행 그룹','열 그룹','행 그룹 해제','열 그룹 해제','행 그룹 접기','행 그룹 펴기','열 그룹 접기','열 그룹 펴기','행 수준까지 보이기›','열 수준까지 보이기›'])
 &&r.o1===JK({rows:{'2':1,'3':1,'4':1,'5':1}})&&!!r.th&&r.th[0]==='그룹 수준 1'&&/2px 0px 0px/.test(r.th[1]||'')
 &&r.o2===JK({rows:{'2':1,'3':1,'4':1,'5':1},closedRows:['6']})&&r.h2===L4&&r.cur===5&&r.thHid
 &&r.o3===JK({rows:{'2':1,'3':1,'4':1,'5':1}})&&r.h3==='null'&&r.o4===JK({rows:{'2':1,'3':2,'4':2,'5':1}})
 &&J(r.lv)===J(['‹ 행 수준까지 보이기','수준 1','수준 2','수준 3'])&&r.h5===J(['3','4'])&&r.h6===L4&&r.h7==='null'
 &&r.o8===JK(__OL__)&&r.h8===L4)||J(r);""".replace("__OL__", json.dumps(OUTLINE))

# ⑨ 끝 상태 = 기대(①~⑧ 누적) → XLSX 내보내기(POST /api/export) → 가져오기(POST /api/decks import) → 가져온 문서 = 실측 기대 · 경고 없음 → 가져온 문서 지움
S9 = r"""const EL=__EL__, EI=__EI__; const PK=__PK__, TK=__TK__;
const PC=(c)=>{const o=c&&typeof c==='object'?c:{v:c}; const x={}; for(const k of PK) if(o[k]!==undefined&&o[k]!==null) x[k]=o[k]; return x;};
const PT=(s)=>{const x={}; for(const k of TK) if(s[k]!==undefined) x[k]=s[k]; x.cells={}; for(const k of Object.keys(s.cells||{})) x.cells[k]=PC(s.cells[k]); return x;};
const PD=(d)=>SK((d.sheets||[]).map(PT));
const diff=(a,b)=>{const out=[]; for(let i=0;i<Math.max(a.length,b.length);i++){ const x=a[i]||{}, y=b[i]||{}; for(const k of new Set([...Object.keys(x),...Object.keys(y)])){ if(k==='cells'){ for(const c of new Set([...Object.keys(x.cells||{}),...Object.keys(y.cells||{})])) if(J((x.cells||{})[c])!==J((y.cells||{})[c])) out.push(i+'.'+c+' '+J((x.cells||{})[c])+' ≠ '+J((y.cells||{})[c])); } else if(J(x[k])!==J(y[k])) out.push(i+'.'+k+' '+J(x[k])+' ≠ '+J(y[k])); } } return out;};
const b64=(buf)=>{ const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
await tab('t01'); await saved(); const r={};
const svr=await srv(); const loc=PD(S.deck), sv=PD(svr); r.dl=diff(loc,SK(EL)); r.ds=diff(sv,SK(EL));
const ex=await (await fetch('/api/export/zxlsxfid',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); if(!ex.ok||!ex.url) return J({ex,r});
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer();
const im=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'import',name:'zxlsxfid.xlsx',title:'XLSX 충실도 왕복',data:b64(buf)})})).json();
const id=im&&im.id; if(id) sessionStorage.setItem('xf_imp',id); const d=id?await srv(id):{};
r.url=ex.url; r.imOk=im&&im.ok; r.warn=im&&im.warnings; r.kind=d.kind; r.di=diff(PD(d),SK(EI));
const FT=(s)=>{const x={}; for(const k of Object.keys(s)) if(k!=='id'&&k!=='size') x[k]=s[k]; x.cells={}; for(const k of Object.keys(s.cells||{})){ const c=s.cells[k]; x.cells[k]=c&&typeof c==='object'?c:{v:c}; } return x;};
r.df=diff(SK((d.sheets||[]).map(FT)),SK((svr.sheets||[]).map(FT)));
if(id){ const del=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json(); r.del=!!del.ok; if(r.del) sessionStorage.removeItem('xf_imp'); }
return (!r.dl.length&&!r.ds.length&&/\.xlsx(\?|$)/.test(r.url)&&r.imOk&&r.kind==='sheet'&&Array.isArray(r.warn)&&!r.warn.length&&!r.di.length&&!r.df.length&&r.del)||J(r);""".replace(
    "__EL__", json.dumps(proj(FIN), ensure_ascii=False)).replace("__EI__", json.dumps(proj(IMP), ensure_ascii=False)).replace("__PK__", json.dumps(PK)).replace("__TK__", json.dumps(TK))

S10 = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const imp=sessionStorage.getItem('xf_imp'); const a=imp?await del(imp):true; const b=await del('zxlsxfid');
for (const k of __SS__) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-zxlsxfid');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"zxlsxfid"')?'listed':'gone';
return (a&&b&&left==='gone')||J({a,b,left,imp});""".replace("__SS__", json.dumps(SS))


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


SHEET = "/studio/sheet.html?deck=zxlsxfid"
P1 = [
    step("⓪ (준비) 탭 S1 S2 S3 P · 첫 탭 zoom 90 → 확대 0.9(기억한 배율 없음) · C1 칸 링크(linkTip) title '예제 사이트 - Ctrl+클릭 = 링크로 이동' · 파랑 rgb(5,99,193) 밑줄 · B4 균등 분할(text-align-last justify · .cv.wrap) · NexaSheetX dvDialog · group · fold · showLevel · dvVerdict", S0),
    step("① A1('목차')에서 실제 키 Ctrl+K(CDP · window.prompt '#S2!B2') → 물음 1번(값 있는 칸은 보일 글을 묻지 않음) · cells.A1.link '#S2!B2' · v 그대로 · 실행 취소 1 · 글 파랑 rgb(5,99,193) · .cv 밑줄 · title '#S2!B2 - Ctrl+클릭 = 링크로 이동'",
         S1A, pre=S1A_PRE, cdp=keys("k", "KeyK", 75, 2)),
    step("① 오른쪽 메뉴에 '링크 고치기…' · A1 Ctrl+mousedown → 탭 S2 · B2 선택 / 빈 칸 B1 링크(insertLink · 물음 2번 - 주소 · 보일 글) → {v '예제', link https://example.com} · 파랑 · 메뉴 '링크 고치기…' / 주소를 비우면 link 지움(v '예제' 남음 · 파랑 아님)", S1B),
    step("② 셀 서식 창 맞춤 - 가로 목록 일반·왼쪽·가운데·오른쪽·채우기·양쪽 맞춤·균등 분할 · 들여쓰기/글 회전/세로 쌓기/셀에 맞춤/첨자/잠금/수식 숨김 칸 / B2 들여쓰기 2 · 회전 45 → {indent 2, rot 45} · span transform rotate(-45deg) · .cv padding-left 22px / B3 셀에 맞춤 → shrink · .cv font-size(pt) < 기본 크기 / 도구줄 ⇥ → indent 3(31px) · ⇤ → 2 · 실행 취소 4", S2),
    step("③ 탭 메뉴(S3) 탭 색… → 색 창 #hex 'ff0000' Enter → tabColor '#FF0000' · 탭 띠(box-shadow) / 숨기기 → hidden true · 탭 .hid · 메뉴 '숨기기 취소' · S1 메뉴 '숨긴 시트 ›' [S3 숨기기 취소] / S2·P 도 숨기면 S1 '숨기기' 꺼짐 · 숨긴 시트 › S2 숨기기 취소 / '✓ 행·열 머리글 표시(엑셀)' 누름 → headers false · 메뉴 ✓ 없음 · 화면 머리글은 그대로", S3),
    step("④ 덱 JSON 칸 그리기 - D1 무늬 darkHorizontal(td 바탕 노랑 · .cv repeating-linear-gradient 빨강) · D2 gray125 → 섞은 단색 rgb(223,223,223) · D3 그라데이션 0° → td 빨강 · .cv linear-gradient(90deg, 빨강 0%, 파랑 100%) · D4 대각선 down(to right bottom · #00B050) · D5 이중선(td background-image 180deg 띠 · 아래 선 투명) · D6 위 첨자(span .7em · top -.45em) · 이중 밑줄(.cv underline double)", S4),
    step("⑤ 데이터 ▾ 최상위 14개(필터 켜기·지우기·다시 적용 · 정렬… · 중복 제거… · 텍스트 나누기… · 숨기기 › · 표 › · 그룹 › · 데이터 유효성 검사… · 드롭다운… · 유효성 지우기 · 이동 옵션… · 조건부 서식 ›)(옛 '고른 행 숨기기' · '드롭다운 지우기' 없음) / E1:E5 고르고 창 → 제목 'S1!E1:E5' · 제한 대상 8종 · 정수 → 최솟값·최댓값 · 드롭다운 칸 숨김 / 1~10 · 입력 메시지 '정수' '1~10' → validations 3개(E1:E5 {type whole, v1 1, v2 10, prompt}) · 알림 / E1 고르면 #dvTip '정수\\n1~10'(▼ 단추 없음) · 다른 칸이면 숨김", S5A),
    step("⑤ 중지 - E1 에 15 → 되돌림(v 없음) · 같은 칸 다시 편집('15') · 알림 '데이터 유효성 - 이 칸에는 정수 1 ~ 10 사이만 넣을 수 있습니다' / 취소 뒤 7 → 들어감 · td.dvx 아님", S5B),
    step("⑤ 경고(F1:F3 소수 ≤ 100 · warning) - 확인창(window.confirm) '100 이하 권장\\n\\n계속할까요?' 아니요 → F1 되돌림 / 예 → F2 150 남음 · 정보(G1:G3 글 길이 ≤ 3 · information) - 'abcd' 남고 알림만 · td.dvx = F2 · G1(규칙 밖 값 표지)", S5C),
    step("⑥ 탭 메뉴 '페이지 설정…' - 제목 '페이지 설정 - S1' · 용지 목록(기본 · A4 9 · A3 8 · A5 11 · B4 12 · B5 13 · Letter 1 · Legal 5) / 가로 · A4 · 반복할 행 1:2 → print {landscape, paper 9, titleRows '1:2'}(여백 기본은 저장 안 함) / 다시 열면 그대로 · 위 여백 1.91(cm) · Esc 닫힘", S6),
    step("⑦ 셀 서식 → 보호 '잠금'(기본 켬) 끔 → C5 unlock / 탭 메뉴 '시트 보호…' → 창 15항목(잠긴·잠기지 않은 셀 선택만 켬) → protect {allow[2]} · 알림 · 메뉴가 '시트 보호 해제'로", S7A),
    step("⑦ 잠긴 칸 C4 - 입력 · Delete · Ctrl+B · 셀 서식 창 모두 막힘 + 알림 '보호된 시트의 잠긴 칸입니다 …' / 잠금 푼 C5 는 42 로 고쳐짐(실행 취소 1) / 암호 있는 탭 P '시트 보호 해제' → 알림 '암호가 있어 해제할 수 없습니다 …' · protect 그대로", S7B),
    step("⑧ 데이터 ▾ 그룹 › - 행 2~5 '행 그룹' → outline.rows 2~5 수준 1 · 행 머리 title '그룹 수준 1' · 왼쪽 띠 2px / 접기 → hiddenRows 2~5 · closedRows ['6'] · 요약 행(6)으로 / 펴기 → 둘 다 없음 / 3~4 한 번 더 → 수준 2 / 수준까지 보이기 › 2 → 3·4 숨김 · 1 → 2~5 · 3 → 없음 / 다시 접기(⑨ 대상)", S8),
    step("⑨ XLSX 왕복(서버 API · Office 없음) - 끝 상태(화면 · 저장본) = ①~⑧ 기대 / POST /api/export/zxlsxfid → POST /api/decks import → 경고 없음 · 4탭 링크 · linkTip · 정렬 · 무늬 · 그라데이션 · 대각선 · 이중선 · 첨자 · 이중 밑줄 · 잠금 · 유효성 3종 · print · protect(pw) · outline · 숨김 행 · 탭 색 · 숨김 탭 · 머리글 · zoom 완전히 같음(탭 키 전부 - id · size 만 뺌 · B2 align 없음 · 숨긴 행 rows 높이 없음 · 59ff091 실측) · 가져온 문서는 바로 지움", S9),
]
P2 = [bare("⑩ 정리 - zxlsxfid(와 남았으면 가져온 문서) 지우기(POST /api/decks delete → 휴지통) · 덱 목록에 zxlsxfid 없음", S10)]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "XLSX 충실도 시험 시트 만들기(zxlsxfid - 탭 S1 S2 S3 P)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P2},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
