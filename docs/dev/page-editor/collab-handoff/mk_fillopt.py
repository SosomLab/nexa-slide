# 시트 자동 채우기 옵션 · 빠른 채우기(개발 2a4a23f · studio/sheetfill.js + sheet.js fillOpt*) → studio/tests/scenarios/fillopt_test.json
#   끌어 채우기 · 두 번 누르기 뒤 채운 범위 오른쪽 아래 #fillOptBtn(Alt+Shift+F10) · 메뉴 = 셀 복사 · 연속 데이터 채우기(연속이 될 수 있을 때만) · 서식만 · 서식 없이
#   · (날짜) 일/평일/월/연 단위 · 빠른 채우기 · 고르면 채우기 전 칸으로 되돌린 뒤 그 방식으로 다시 채움(기록 안 넣음 · Ctrl+Z 한 번에 채우기 전)
#   · 다음 편집 · 범위 밖 선택 · Esc · 탭 전환 때 사라짐 · 틀 고정 사분면 층(#selLay .pq) · Ctrl+E 빠른 채우기 · 못 찾으면 알림 "빠른 채우기 패턴을 찾지 못했습니다"
# 채우기 핸들 끌기 · 단추 · 메뉴 항목 누르기 · 키는 모두 CDP 실제 입력(Input.dispatchMouseEvent · Input.dispatchKeyEvent) - mk_panelayers.py 의 drag 와 같은 방식
#   (cdpJs 가 지금 자리를 재어 이벤트 목록을 돌려준다).
# 덱 = zfillopt(이 시나리오 전용 · 경우마다 탭 하나 - 탭을 바꾸면 단추가 사라지므로 경우끼리 섞이지 않는다). 끝에 덱을 지운다.
#   python mk_fillopt.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "fillopt_test.json"

D0 = 46052  # 2026-01-30(금) - sheetfill.js 시험과 같은 날
YMD = "yyyy-mm-dd"
FMT = {"b": True, "fill": "#FFCC00"}
DECK = {"id": "zfillopt", "title": "자동 채우기 옵션", "kind": "sheet", "slides": [], "sheets": [
    {"id": "t01", "name": "글", "cells": {"A1": "A", "A2": "B"}},
    {"id": "t02", "name": "숫자", "cells": {"A1": 1, "A2": 2}},
    {"id": "t03", "name": "날짜", "cells": {"A1": {"v": D0, "fmt": YMD}}},
    {"id": "t04", "name": "서식", "cells": {"A1": {"v": 1, **FMT}, "A2": {"v": 2, **FMT}, "A3": {"v": "x", "i": True}, "A5": 9}},
    {"id": "t05", "name": "빠른", "cells": {
        "A1": "홍길동", "A2": "김민수", "A3": "이순신", "B1": "홍",
        "D1": "John Smith", "D2": "Jane Doe", "D3": "Kim Minsu", "E1": "John",
        "G1": "apple", "G2": "banana", "G3": "kiwi", "H1": "red", "H2": "yellow",
        "J1": "홍길동", "J2": "김민수", "J3": "이순신", "K1": "길동",
        "M1": "seoul", "M2": "busan", "M3": "daegu", "N1": "SEOUL",
        "P1": "홍길동", "P2": "김민수", "Q1": "영업", "Q2": "개발", "R1": "홍길동 (영업)"}},
    {"id": "t06", "name": "고정", "freeze": "C4", "size": {"rows": 200, "cols": 60}, "cells": {"A1": 1, "E6": 7}},
    {"id": "t07", "name": "기본", "cells": {"A1": 5, "C1": 5, "E1": 1, "E2": 2, "E3": 3, "F1": 10}},
]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zfillopt',%s);
localStorage.removeItem('sheetZoom-zfillopt');
return a===200||'put '+a;""" % json.dumps(DECK, ensure_ascii=False)

# 공용 - 모든 시트 단계(pre · cdpJs · js) 앞에 붙인다
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s), qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&NexaSheet.S.deck.sheets&&q('#grid tbody')&&document.body.dataset.ready==='1',15000);
const N=window.NexaSheet, X=N.x, S=N.S, W=q('#gridWrap'), R1=(v)=>Math.round(v*10)/10;
const td=(r,c)=>q(`#grid td[data-r="${r}"][data-c="${c}"]`), box=(e)=>e.getBoundingClientRect();
const toTab=async(nm)=>{ const i=S.deck.sheets.findIndex(s=>s.name===nm); if(i<0) return false; if(S.ti!==i){ X.switchTab(i); await w(500); } return true; };
const scr=async(l,t)=>{ W.scrollLeft=l; W.scrollTop=t; W.dispatchEvent(new Event('scroll')); await w(250); };
const QQ=(e)=>{ const L=e&&e.parentElement; return L&&L.classList.contains('pq')?L.dataset.q:(L?'#'+L.id:'-'); };
const co=(k)=>X.cellObj(X.sheet(),k), raw=(k)=>{ const c=X.sheet().cells[k]; return c===undefined?null:c; };
const val=(k)=>{ const v=co(k).v; return v===undefined?null:v; }, vals=(ks)=>ks.map(val), keysOf=(k)=>Object.keys(co(k)).sort();
const btn=()=>q('#fillOptBtn'), bOn=()=>!!btn()&&!btn().hidden, H=()=>q('#fillHandle');
const ae=()=>{ const a=document.activeElement; return a?(a.id||a.tagName):null; };
const items=()=>qa('.menu button[data-i]').map(b=>{ const t=b.textContent.trim(); return {t:t.replace(/^✓\s*/,''), on:t.startsWith('✓')}; });
const labs=()=>items().map(x=>x.t), onL=()=>items().filter(x=>x.on).map(x=>x.t);
const toastT=()=>{ const t=q('#toast'); return t?{t:t.textContent,show:t.classList.contains('show')}:null; };
const sel=()=>[S.sel.r1,S.sel.c1,S.sel.r2,S.sel.c2];
const bPos=(r,c)=>{ const b=btn(), d=td(r,c); if(!b||!d) return null; const x=box(b), y=box(d); return {dx:R1(x.left-y.right), dy:R1(x.top-y.bottom), w:R1(x.width), h:R1(x.height)}; };
const near=(p)=>!!p&&p.dx>=-2&&p.dx<=4&&p.dy>=-2&&p.dy<=4&&p.w>=20&&p.h>=12;
const st=()=>({btn:bOn(), q:btn()?QQ(btn()):null, sel:sel(), u:S.undo.length, r:S.redo.length, menu:qa('.menu').length, foc:ae(), edit:!!S.edit, toast:toastT(), tab:X.sheet().name});
const ymd=(s)=>new Date(Date.UTC(1899,11,30)+Math.floor(s)*864e5).toISOString().slice(0,10), wd=(s)=>new Date(Date.UTC(1899,11,30)+Math.floor(s)*864e5).getUTCDay();
"""
# 실제 마우스(CDP) - cdpJs 가 지금 자리를 재어 돌려준다
MS = r"""const M=(type,x,y,b,m,cc,wt)=>({method:'Input.dispatchMouseEvent',params:{type,x:Math.round(x),y:Math.round(y),button:type==='mouseMoved'&&!b?'none':'left',buttons:b?1:0,clickCount:cc||1,modifiers:m||0},wait:wt!=null?wt:(type==='mouseReleased'?400:40)});
const mid=(e)=>{ const b=box(e); return [b.left+b.width/2,b.top+b.height/2]; };
const drag=(a,b,m,n)=>{ n=n||6; const ev=[M('mouseMoved',a[0],a[1],0,m),M('mousePressed',a[0],a[1],1,m)]; for(let i=1;i<=n;i++) ev.push(M('mouseMoved',a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n,1,m)); ev.push(M('mouseReleased',b[0],b[1],0,m)); return J(ev); };
const clk=(p)=>J([M('mouseMoved',p[0],p[1],0),M('mousePressed',p[0],p[1],1),M('mouseReleased',p[0],p[1],0)]);
const dbl=(p)=>J([M('mouseMoved',p[0],p[1],0),M('mousePressed',p[0],p[1],1,0,1,30),M('mouseReleased',p[0],p[1],0,0,1,60),M('mousePressed',p[0],p[1],1,0,2,30),M('mouseReleased',p[0],p[1],0,0,2,500)]);
const fillDrag=async(tab,g,r,c,m)=>{ await toTab(tab); await scr(0,0); X.selectRange(g); await w(200); X.focusGrid(); await w(80); const h=H(); window.__fo={u:S.undo.length,st:st(),hq:QQ(h),hh:!!h&&!h.hidden}; return h?drag(mid(h),mid(td(r,c)),m):'[]'; };
const openBtn=()=>{ window.__fo2={st:st()}; return bOn()?clk(mid(btn())):'[]'; };
const pickItem=(lab)=>{ const b=qa('.menu button[data-i]').find(x=>x.textContent.trim().replace(/^✓\s*/,'')===lab); window.__fo2={st:st(),lab,found:!!b,labs:labs(),u:S.undo.length}; return b?clk(mid(b)):'[]'; };
"""


def key(k, code, vk, mod=0, wait=350):
    """CDP 실제 키 한 번(rawKeyDown + keyUp)"""
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": 40},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mod}, "wait": wait}]


ESC = key("Escape", "Escape", 27)
CZ = key("z", "KeyZ", 90, 2, wait=500)  # Ctrl(2)
CE = key("e", "KeyE", 69, 2, wait=500)
ASF10 = key("F10", "F10", 121, 9, wait=400)  # Alt(1) + Shift(8)
DEL = key("Delete", "Delete", 46, wait=400)

STEPS = []


def step(name, js, pre=None, cdp_js=None, cdp=None, dump=False):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + pre
    if cdp_js:
        s["cdpJs"] = PRE + MS + cdp_js
    if cdp:
        s["cdp"] = cdp
    s["js"] = PRE + js
    if dump:
        s["dump"] = True
    STEPS.append(s)


OPEN = r"""return openBtn();"""
ESC_JS = r"""const s=st(); return (s.menu===0&&s.btn)||J({s});"""  # 메뉴만 닫히고 단추는 남는다
pick = lambda lab: "return pickItem(%s);" % json.dumps(lab, ensure_ascii=False)

# ---------------------------------------------------------------- 1 글(A · B) → A5 까지 끌기
step("1 [글] A1:A2(A · B) 고르고 채우기 핸들을 A5 까지 실제 끌기 → A3:A5 = A · B · A(셀 복사) · 선택 A1:A5 · #fillOptBtn 보임 · 층 00 · 자리 = A5 오른쪽 아래 바로 바깥 · 기록 +1",
     r"""await w(200); const p=window.__fo, s=st(), v=vals(['A3','A4','A5']), bp=bPos(4,0);
return (p.hh&&J(v)===J(['A','B','A'])&&J(s.sel)===J([0,0,4,0])&&s.btn&&s.q==='00'&&near(bp)&&s.u===p.u+1&&s.foc==='editor')||J({p,s,v,bp});""",
     cdp_js=r"""return await fillDrag('글',{r1:0,c1:0,r2:1,c2:0},4,0);""")
step("1 단추 실제 클릭 → 메뉴 = 셀 복사 · 서식만 채우기 · 서식 없이 채우기 · 빠른 채우기(글이라 '연속 데이터 채우기' 없음 · 날짜 단위 없음) · ✓ = 셀 복사(지금 적용된 것) · 초점 #editor 그대로 · 단추 남음",
     r"""await w(200); const p=window.__fo2, s=st(), L=labs(), on=onL();
return (p.st.btn&&s.menu===1&&J(L)===J(['셀 복사','서식만 채우기','서식 없이 채우기','빠른 채우기'])&&J(on)===J(['셀 복사'])&&s.btn&&s.foc==='editor')||J({p,s,L,on});""",
     cdp_js=OPEN)
step("1 실제 Esc → 메뉴만 닫힘(.menu 0) · 단추는 남음(메뉴의 Esc 는 격자로 넘어가지 않는다) · A3:A5 그대로",
     r"""const s=st(), v=vals(['A3','A4','A5']);
return (s.menu===0&&s.btn&&J(v)===J(['A','B','A']))||J({s,v});""",
     cdp=ESC)

# ---------------------------------------------------------------- 2 숫자 1 · 2 → 셀 복사 · Ctrl+Z
step("2 [숫자] A1:A2(1 · 2) → A5 까지 실제 끌기 → 3 · 4 · 5(연속 - 기존 기본 동작) · 단추 보임",
     r"""await w(200); const p=window.__fo, s=st(), v=vals(['A3','A4','A5']);
return (J(v)===J([3,4,5])&&J(s.sel)===J([0,0,4,0])&&s.btn&&s.u===p.u+1)||J({p,s,v});""",
     cdp_js=r"""return await fillDrag('숫자',{r1:0,c1:0,r2:1,c2:0},4,0);""")
step("2 단추 클릭 → 메뉴에 '연속 데이터 채우기'(✓) · 셀 복사 · 서식만 · 서식 없이 · 빠른 채우기 · 날짜 단위 없음",
     r"""await w(200); const s=st(), L=labs(), on=onL();
return (s.menu===1&&J(L)===J(['셀 복사','연속 데이터 채우기','서식만 채우기','서식 없이 채우기','빠른 채우기'])&&J(on)===J(['연속 데이터 채우기']))||J({p:window.__fo2,s,L,on});""",
     cdp_js=OPEN)
step("2 메뉴 '셀 복사' 실제 클릭 → A3:A5 = 1 · 2 · 1 · 기록 수 그대로(다시 채우기는 기록을 넣지 않는다) · 메뉴 닫힘 · 단추 남음 · 선택 A1:A5",
     r"""await w(200); const p=window.__fo2, s=st(), v=vals(['A1','A2','A3','A4','A5']);
return (p.found&&J(v)===J([1,2,1,2,1])&&s.u===p.u&&s.u===window.__fo.u+1&&s.menu===0&&s.btn&&J(s.sel)===J([0,0,4,0]))||J({p,s,v});""",
     cdp_js=pick("셀 복사"))
step("2 단추 다시 클릭 → ✓ 가 '셀 복사'로 옮겨 있음(지금 고른 것)",
     r"""await w(200); const s=st(), on=onL();
return (s.menu===1&&J(on)===J(['셀 복사']))||J({s,on,L:labs()});""",
     cdp_js=OPEN)
step("2 실제 Esc(메뉴 닫기) → 실제 Ctrl+Z 한 번 → A3:A5 빈 칸(채우기 전) · A1:A2 = 1 · 2 · 기록 수 = 채우기 전 · 단추 사라짐",
     r"""const s=st(), v=vals(['A1','A2']), e=['A3','A4','A5'].map(raw);
return (J(v)===J([1,2])&&J(e)===J([null,null,null])&&s.u===window.__fo.u&&!s.btn&&s.menu===0)||J({s,v,e,u0:window.__fo.u});""",
     cdp=ESC + CZ)

# ---------------------------------------------------------------- 3 날짜 한 칸 → 평일 단위
step("3 [날짜] A1(2026-01-30 금 · yyyy-mm-dd) → A4 까지 실제 끌기 → 일 단위 연속(01-31 · 02-01 · 02-02) · 단추 보임",
     r"""await w(200); const p=window.__fo, s=st(), d=['A2','A3','A4'].map(k=>ymd(val(k)));
return (J(d)===J(['2026-01-31','2026-02-01','2026-02-02'])&&s.btn&&s.u===p.u+1)||J({p,s,d,v:vals(['A2','A3','A4'])});""",
     cdp_js=r"""return await fillDrag('날짜',{r1:0,c1:0,r2:0,c2:0},3,0);""")
step("3 단추 클릭 → 메뉴 = 셀 복사 · 연속 데이터 채우기(✓) · 서식만 · 서식 없이 · 일 · 평일 · 월 · 연 단위 채우기 · 빠른 채우기",
     r"""await w(200); const s=st(), L=labs(), on=onL();
return (s.menu===1&&J(L)===J(['셀 복사','연속 데이터 채우기','서식만 채우기','서식 없이 채우기','일 단위 채우기','평일 단위 채우기','월 단위 채우기','연 단위 채우기','빠른 채우기'])&&J(on)===J(['연속 데이터 채우기']))||J({s,L,on});""",
     cdp_js=OPEN)
step("3 메뉴 '평일 단위 채우기' 클릭 → A2:A4 = 02-02 · 02-03 · 02-04(토 · 일 건너뜀 · 모두 월~금) · 표시 형식 yyyy-mm-dd 그대로 · 기록 수 그대로",
     r"""await w(200); const p=window.__fo2, s=st(), ks=['A2','A3','A4'], d=ks.map(k=>ymd(val(k))), dw=ks.map(k=>wd(val(k))), f=ks.map(k=>co(k).fmt);
return (p.found&&J(d)===J(['2026-02-02','2026-02-03','2026-02-04'])&&dw.every(x=>x>=1&&x<=5)&&f.every(x=>x==='yyyy-mm-dd')&&s.u===p.u&&s.btn)||J({p,s,d,dw,f});""",
     cdp_js=pick("평일 단위 채우기"))

# ---------------------------------------------------------------- 4 서식만 · 서식 없이
step("4 [서식] A1:A2(1 · 2 · 굵게 · 채우기 #FFCC00) → A5 까지 실제 끌기(A3 'x' 기울임 · A5 9 를 덮음) → 3 · 4 · 5 · 굵게 · 채우기",
     r"""await w(200); const p=window.__fo, s=st(), v=vals(['A3','A4','A5']), k=['A3','A4','A5'].map(keysOf);
return (J(v)===J([3,4,5])&&k.every(x=>J(x)===J(['b','fill','v']))&&s.btn&&s.u===p.u+1)||J({p,s,v,k});""",
     cdp_js=r"""return await fillDrag('서식',{r1:0,c1:0,r2:1,c2:0},4,0);""")
step("4 단추 클릭 → 메뉴 열림(서식만 · 서식 없이 있음)",
     r"""await w(200); const s=st(), L=labs();
return (s.menu===1&&L.includes('서식만 채우기')&&L.includes('서식 없이 채우기'))||J({s,L});""",
     cdp_js=OPEN)
step("4 '서식만 채우기' 클릭 → 값은 채우기 전 그대로(A3 'x' · A4 빈 값 · A5 9) · 서식 키 = b · fill(+ 값 있으면 v) · A3 의 기울임(i)은 덮여 없음 · 기록 수 그대로",
     r"""await w(200); const p=window.__fo2, s=st(), v=vals(['A3','A4','A5']), k=['A3','A4','A5'].map(keysOf), fl=['A3','A4','A5'].map(x=>co(x).fill);
return (p.found&&J(v)===J(['x',null,9])&&J(k)===J([['b','fill','v'],['b','fill'],['b','fill','v']])&&fl.every(x=>x==='#FFCC00')&&s.u===p.u&&s.btn)||J({p,s,v,k,fl});""",
     cdp_js=pick("서식만 채우기"))
step("4 단추 클릭 → ✓ = 서식만 채우기",
     r"""await w(200); const s=st(), on=onL();
return (s.menu===1&&J(on)===J(['서식만 채우기']))||J({s,on,L:labs()});""",
     cdp_js=OPEN)
step("4 '서식 없이 채우기' 클릭 → 값 = 끌어 놓은 그대로(3 · 4 · 5) · 서식 = 대상 칸의 원래 것(A3 기울임 i 만 · A4 · A5 서식 없음 · b · fill 없음) · 기록 수 그대로",
     r"""await w(200); const p=window.__fo2, s=st(), v=vals(['A3','A4','A5']), k=['A3','A4','A5'].map(keysOf);
return (p.found&&J(v)===J([3,4,5])&&J(k)===J([['i','v'],['v'],['v']])&&s.u===p.u&&s.btn)||J({p,s,v,k,raw:['A3','A4','A5'].map(raw)});""",
     cdp_js=pick("서식 없이 채우기"))

# ---------------------------------------------------------------- 5 빠른 채우기 - 메뉴 · Ctrl+E · 못 찾음
step("5 [빠른] A 열 이름(홍길동 · 김민수 · 이순신) · B1 '홍' → B3 까지 실제 끌기 → 글이라 셀 복사(홍 · 홍) · 단추 보임",
     r"""await w(200); const p=window.__fo, s=st(), v=vals(['B2','B3']);
return (J(v)===J(['홍','홍'])&&s.btn&&s.u===p.u+1)||J({p,s,v});""",
     cdp_js=r"""return await fillDrag('빠른',{r1:0,c1:1,r2:0,c2:1},2,1);""")
step("5 단추 클릭 → 메뉴에 '빠른 채우기'",
     r"""await w(200); const s=st(), L=labs();
return (s.menu===1&&L.includes('빠른 채우기'))||J({s,L});""",
     cdp_js=OPEN)
step("5 '빠른 채우기' 클릭 → B2:B3 = 김 · 이(이웃 A 열의 앞 1글자) · 기록 수 그대로 · 알림 없음",
     r"""await w(200); const p=window.__fo2, s=st(), v=vals(['B1','B2','B3']);
return (p.found&&J(v)===J(['홍','김','이'])&&s.u===p.u&&s.btn&&!(s.toast&&s.toast.show&&/빠른 채우기/.test(s.toast.t)))||J({p,s,v});""",
     cdp_js=pick("빠른 채우기"))
step("5 Ctrl+E(조각) - E2 고르고 실제 Ctrl+E → D 열 'John Smith' · E1 'John' 예시로 E2:E3 = Jane · Kim(첫 조각) · 기록 +1 · 단추 없음",
     r"""const p=window.__fo3, s=st(), v=vals(['E1','E2','E3']);
return (J(v)===J(['John','Jane','Kim'])&&s.u===p.u+1&&!s.btn)||J({p,s,v});""",
     pre=r"""await toTab('빠른'); X.selectCell(1,4); X.focusGrid(); await w(150); q('#toast').textContent=''; window.__fo3={u:S.undo.length,st:st()}; return true;""",
     cdp=CE)
step("5 Ctrl+E(뒤 글자) - K2 고르고 실제 Ctrl+E → J 열 이름 · K1 '길동' 예시로 K2:K3 = 민수 · 순신",
     r"""const p=window.__fo3, s=st(), v=vals(['K1','K2','K3']);
return (J(v)===J(['길동','민수','순신'])&&s.u===p.u+1)||J({p,s,v});""",
     pre=r"""await toTab('빠른'); X.selectCell(1,10); X.focusGrid(); await w(150); window.__fo3={u:S.undo.length,st:st()}; return true;""",
     cdp=CE)
step("5 Ctrl+E(대소문자) - N2 고르고 실제 Ctrl+E → M 열 'seoul' · N1 'SEOUL' 예시로 N2:N3 = BUSAN · DAEGU",
     r"""const p=window.__fo3, s=st(), v=vals(['N1','N2','N3']);
return (J(v)===J(['SEOUL','BUSAN','DAEGU'])&&s.u===p.u+1)||J({p,s,v});""",
     pre=r"""await toTab('빠른'); X.selectCell(1,13); X.focusGrid(); await w(150); window.__fo3={u:S.undo.length,st:st()}; return true;""",
     cdp=CE)
step("5 Ctrl+E(이어 붙이기) - R2 고르고 실제 Ctrl+E → P · Q 열 + R1 '홍길동 (영업)' 예시로 R2 = '김민수 (개발)'",
     r"""const p=window.__fo3, s=st(), v=vals(['R1','R2']);
return (J(v)===J(['홍길동 (영업)','김민수 (개발)'])&&s.u===p.u+1)||J({p,s,v});""",
     pre=r"""await toTab('빠른'); X.selectCell(1,17); X.focusGrid(); await w(150); window.__fo3={u:S.undo.length,st:st()}; return true;""",
     cdp=CE)
step("5 Ctrl+E(못 찾음) - G 열 과일 · H1 red · H2 yellow 에서 H3 고르고 실제 Ctrl+E → 알림 '빠른 채우기 패턴을 찾지 못했습니다' · H3 빈 칸 · 기록 수 그대로",
     r"""const p=window.__fo3, s=st(), h3=raw('H3');
return (s.toast&&s.toast.t==='빠른 채우기 패턴을 찾지 못했습니다'&&s.toast.show&&h3===null&&s.u===p.u)||J({p,s,h3});""",
     pre=r"""await toTab('빠른'); X.selectCell(2,7); X.focusGrid(); await w(150); q('#toast').textContent=''; q('#toast').classList.remove('show'); window.__fo3={u:S.undo.length,st:st()}; return true;""",
     cdp=CE)

# ---------------------------------------------------------------- 6 틀 고정 · 사라짐 · Alt+Shift+F10
step("6 [고정 C4] 모서리(고정 행 · 열) A1(1) → A3 실제 끌기 → 단추 층 11 · A3 오른쪽 아래 · 스크롤(100, 150)한 같은 동기 코드 안에서도 A3 칸과의 차가 그대로(±1)",
     r"""await w(200); const p=window.__fo, s=st(), a=bPos(2,0);
W.scrollLeft=100; W.scrollTop=150; const b=bPos(2,0), moved=[W.scrollLeft,W.scrollTop]; await scr(0,0); const s2=st();
const same=!!a&&!!b&&Math.abs(a.dx-b.dx)<=1&&Math.abs(a.dy-b.dy)<=1;
return (p.hq==='11'&&s.btn&&s.q==='11'&&near(a)&&same&&moved[0]>=100&&moved[1]>=150&&s2.btn&&vals(['A2','A3']).every(x=>x===1))||J({p,s,a,b,moved,s2,v:vals(['A2','A3'])});""",
     cdp_js=r"""return await fillDrag('고정',{r1:0,c1:0,r2:0,c2:0},2,0);""")
step("6 [고정] 본문 E6(7) → E8 실제 끌기 → 단추 층 00 · E8 오른쪽 아래 · 스크롤(0, 40) 뒤에도 E8 칸과의 차 그대로 · 단추 남음",
     r"""await w(200); const p=window.__fo, s=st(), a=bPos(7,4);
await scr(0,40); const b=bPos(7,4), s2=st(); await scr(0,0);
const same=!!a&&!!b&&Math.abs(a.dx-b.dx)<=1&&Math.abs(a.dy-b.dy)<=1;
return (s.btn&&s.q==='00'&&near(a)&&same&&s2.btn&&J(vals(['E7','E8']))===J([7,7]))||J({p,s,a,b,s2,v:vals(['E7','E8'])});""",
     cdp_js=r"""return await fillDrag('고정',{r1:5,c1:4,r2:5,c2:4},7,4);""")
step("6 채운 범위 밖 칸(G13) 실제 클릭 → 단추 사라짐 · 선택 G13",
     r"""await w(200); const p=window.__fo2, s=st();
return (p.st.btn&&!s.btn&&J(s.sel)===J([12,6,12,6]))||J({p,s});""",
     cdp_js=r"""window.__fo2={st:st()}; return clk(mid(td(12,6)));""")
step("6 다시 E6 → E8 채우고 실제 Esc → 단추 사라짐 · 값 그대로",
     r"""await w(200); const s=st();
return (!s.btn&&J(vals(['E7','E8']))===J([7,7]))||J({s,before:window.__fo,v:vals(['E7','E8'])});""",
     cdp_js=r"""return await fillDrag('고정',{r1:5,c1:4,r2:5,c2:4},7,4);""",
     cdp=ESC)
step("6 다시 E6 → E8 채우고 실제 Alt+Shift+F10 → 자동 채우기 옵션 메뉴 열림(셀 복사 · 연속 데이터 채우기 …) · 단추 남음",
     r"""await w(200); const s=st(), L=labs();
return (s.menu===1&&L.includes('셀 복사')&&L.includes('연속 데이터 채우기')&&L.includes('빠른 채우기')&&s.btn)||J({s,L,before:window.__fo});""",
     cdp_js=r"""return await fillDrag('고정',{r1:5,c1:4,r2:5,c2:4},7,4);""",
     cdp=ASF10)
step("6 실제 Esc(메뉴 닫기) → 다른 탭(기본)으로 바꾸면 단추 사라짐 · 돌아와도 없음",
     r"""await toTab('기본'); await w(200); const a=st(); await toTab('고정'); await w(200); const b=st();
return (!a.btn&&!b.btn&&a.menu===0)||J({a,b});""",
     cdp=ESC)
step("6 다시 E6 → E8 채우고 범위 안 E8 에서 실제 Delete(다음 편집) → 단추 사라짐 · E8 빈 칸",
     r"""await w(200); const s=st(), e8=raw('E8');
return (!s.btn&&e8===null&&s.u===window.__fo.u+2)||J({s,e8,before:window.__fo});""",
     cdp_js=r"""const ev=JSON.parse(await fillDrag('고정',{r1:5,c1:4,r2:5,c2:4},7,4)); ev.push(...JSON.parse(clk(mid(td(7,4))))); return J(ev);""",
     cdp=DEL)

# ---------------------------------------------------------------- 7 기본 동작 회귀
step("7 [기본] 숫자 한 칸 A1(5) → A4 실제 끌기 → 5 · 5 · 5(복사 - 기존 그대로) · 단추 보임",
     r"""await w(200); const p=window.__fo, s=st(), v=vals(['A2','A3','A4']);
return (J(v)===J([5,5,5])&&s.btn&&s.u===p.u+1)||J({p,s,v});""",
     cdp_js=r"""return await fillDrag('기본',{r1:0,c1:0,r2:0,c2:0},3,0);""")
step("7 단추 클릭 → ✓ = 셀 복사",
     r"""await w(200); const s=st(), on=onL();
return (s.menu===1&&J(on)===J(['셀 복사']))||J({s,on,L:labs()});""",
     cdp_js=OPEN)
step("7 실제 Esc → 메뉴 닫힘", ESC_JS, cdp=ESC)
step("7 숫자 한 칸 C1(5) → C4 를 Ctrl 누른 채 실제 끌기 → 6 · 7 · 8(반대 = 연속 - 기존 그대로)",
     r"""await w(200); const p=window.__fo, s=st(), v=vals(['C2','C3','C4']);
return (J(v)===J([6,7,8])&&s.btn&&s.u===p.u+1)||J({p,s,v});""",
     cdp_js=r"""return await fillDrag('기본',{r1:0,c1:2,r2:0,c2:2},3,2,2);""")
step("7 단추 클릭 → ✓ = 연속 데이터 채우기(Ctrl 끌기의 결과)",
     r"""await w(200); const s=st(), on=onL();
return (s.menu===1&&J(on)===J(['연속 데이터 채우기']))||J({s,on,L:labs()});""",
     cdp_js=OPEN)
step("7 실제 Esc → 메뉴 닫힘", ESC_JS, cdp=ESC)
step("7 F1(10) 고르고 채우기 핸들 실제 두 번 누르기 → 왼쪽 E 열 데이터 끝(E3)까지 F2:F3 = 10 · 10 · 단추 보임 · 선택 F1:F3",
     r"""await w(200); const p=window.__fo, s=st(), v=vals(['F2','F3']), f4=raw('F4');
return (J(v)===J([10,10])&&f4===null&&s.btn&&J(s.sel)===J([0,5,2,5])&&s.u===p.u+1)||J({p,s,v,f4});""",
     cdp_js=r"""await toTab('기본'); X.selectCell(0,5); await w(200); X.focusGrid(); const h=H(); window.__fo={u:S.undo.length,st:st()}; return h?dbl(mid(h)):'[]';""")

# 정리 - 덱 지움 · 목록에 없음
CLEAN = r"""const J=(o)=>JSON.stringify(o); localStorage.removeItem('sheetZoom-zfillopt');
const r={del:!!(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id:'zfillopt'})})).json()).ok};
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"zfillopt"')?'listed':'gone';
return (r.del&&r.left==='gone')||J(r);"""


SHEET = "/studio/sheet.html?deck=zfillopt"
doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "자동 채우기 옵션 시험 시트 만들기(zfillopt - 탭 글 · 숫자 · 날짜 · 서식 · 빠른 · 고정(C4) · 기본)", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": STEPS},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "정리 - 덱 zfillopt 지움 · /api/decks 목록에 없음", "js": CLEAN}]},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "steps", sum(len(p["steps"]) for p in doc["pages"]))
