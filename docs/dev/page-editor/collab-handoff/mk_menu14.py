# PG-195 · DR-P29 - 오른쪽 클릭 메뉴 처음 화면 ≤ 14(페이지 표 칸 · 시트 칸 · 슬라이드 표 칸) → studio/tests/scenarios/menu14_test.json
# 덱: zm14(슬라이드) · zm14pg(페이지) · zm14sh(시트) - 이 시나리오 전용. 슬라이드 도우미는 clip224_ui_test 의 PG-160a 앞부분(만들 때 읽어 옴)
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "menu14_test.json"

src = json.loads((SC / "clip224_ui_test.json").read_text(encoding="utf-8"))
def body(prefix, cut):
    for p in src["pages"]:
        for s in p["steps"]:
            if s["name"].startswith(prefix):
                js = s["js"]; i = js.find(cut); assert i > 0, (prefix, cut); return js[:i] + "\n"
    raise SystemExit("없음 " + prefix)
SLP = body("PG-160a", "\nawait goS(1);").replace("zc24slide", "zm14")

# 공용 - 메뉴 단추 이름(✓ · 단축키 · › 를 뺀 글) · 처음 화면 목록(돌아가기 '‹' 제외) · 묶음 열기 · 항목 누르기 · 메뉴 닫기
MENU = r"""
const lab=(b)=>{const s=[...b.querySelectorAll('span')].filter(x=>!x.classList.contains('k')).map(x=>x.textContent.trim()).filter(Boolean); return s.length?s[s.length-1]:b.textContent.replace('›','').trim();};
const items=()=>[...document.querySelectorAll('.menu button:not([data-back])')].map(lab);
const groups=()=>[...document.querySelectorAll('.menu button[data-sub]')].map(lab);
const openG=async(n)=>{const g=[...document.querySelectorAll('.menu button[data-sub]')].find(b=>lab(b)===n); if(g){ g.click(); await new Promise(r=>setTimeout(r,300)); } return !!g;};
const hasBack=()=>!!document.querySelector('.menu button[data-back]');
const pickI=async(t)=>{const b=[...document.querySelectorAll('.menu button')].find(b=>lab(b)===t); if(!b) return 'no item '+t; if(b.disabled) return 'disabled '+t; b.click(); await new Promise(r=>setTimeout(r,450)); return true;};
const closeM=async()=>{if(document.querySelector('.menu')){ document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); await new Promise(r=>setTimeout(r,150)); }};
const kbOf=()=>{const m=document.querySelector('.menu'); const kb=m&&m.querySelector('button.kb'); return {open:!!m,kb:kb?lab(kb):null,back:hasBack()};};
"""

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'메뉴 14',slides:[{id:'s1',elements:[{id:'e1',type:'table',x:60,y:60,w:480,h:180,rows:[['H1','H2','H3'],['a','b','c'],['d','e','f']]}]}]};
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version; const P=(id,x)=>({id,type:'p',runs:[{t:x}]}); const C=(id,x)=>({id,blocks:[P('p'+id,x)]});
const pg={...tp,id:'zm14pg',title:'메뉴 14 페이지',objects:[],blocks:[P('p01','첫'),{id:'tq',type:'table',cols:[50,50],rows:[{id:'q0',cells:[C('k1','가'),C('k2','1')]},{id:'q1',cells:[C('k3','나'),C('k4','2')]},{id:'q2',cells:[C('k5','다'),C('k6','3')]}]},P('p02','끝')]};
const sh={title:'메뉴 14 시트',kind:'sheet',slides:[],sheets:[{id:'t01',name:'가',cells:{A1:'지역',B1:'값',A2:'서울',B2:10}}]};
const a=await put('zm14',sl), b=await put('zm14pg',pg), c=await put('zm14sh',sh); return a===200&&b===200&&c===200||JSON.stringify({a,b,c});"""

# ---------------------------------------------------------------- 페이지 표 칸
PH = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaPageEditor&&NexaPageEditor.S&&NexaPageEditor.S.deck&&q('#ed td[data-id="k1"]'),15000); await w(300);
const PS=NexaPageEditor.S; const TB=()=>PS.deck.blocks.find(b=>b.id==='tq'); const RO=()=>J(TB().rows.map(r=>r.id));
""" + MENU + r"""
const ctxCell=async(cid)=>{await closeM(); const td=q('#ed td[data-id="'+cid+'"]'); if(!td) return null; td.scrollIntoView({block:'center'}); await w(200); const r=td.getBoundingClientRect(), x=r.left+5, y=r.top+5;
 td.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:x,clientY:y,button:2})); td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:x,clientY:y,button:2})); await w(400); return items();};
"""
CTRLZ = [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": "z", "code": "KeyZ", "windowsVirtualKeyCode": 90, "nativeVirtualKeyCode": 90, "modifiers": 2}, "wait": 20},
         {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": "z", "code": "KeyZ", "windowsVirtualKeyCode": 90, "nativeVirtualKeyCode": 90, "modifiers": 2}, "wait": 300}]


def KEY(k, code, vk):
    return [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk}, "wait": 20},
            {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": k, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk}, "wait": 120}]


PG = [
    ("① 페이지 표 칸(k1) 오른쪽 클릭 → 처음 화면 ≤ 14 · 묶음 = 고르기 · 칸 · 모양 · 표 · '새 댓글' 있음 · 칸 나누기… · 정렬 · 머리글 행 · 표 지우기는 처음 화면에 없음",
     PH + "const top=await ctxCell('k1'); if(!top) return 'no k1'; const g=groups(); await closeM();\n"
     "const moved=['칸 나누기…','이 열로 정렬 - 오름차순','이 열로 정렬 - 내림차순','머리글 행','표 지우기'].filter(x=>top.includes(x));\n"
     "return top.length<=14&&J(g)===J(['고르기','칸','모양','표'])&&top.includes('새 댓글')&&!moved.length||J({n:top.length,top,g,moved});", None),
    ("② '칸 ›' 열기 → 하위 = '칸 나누기…' · '이 열로 정렬 - 오름차순 / 내림차순' · '‹ 칸' 돌아가기",
     PH + "await ctxCell('k1'); const ok0=await openG('칸'); const sub=items(); const bk=q('.menu button[data-back]'); const bt=bk?bk.textContent.trim():null; await closeM();\n"
     "return ok0&&sub.includes('칸 나누기…')&&sub.includes('이 열로 정렬 - 오름차순')&&sub.includes('이 열로 정렬 - 내림차순')&&/^‹\\s*칸$/.test(bt||'')||J({ok0,sub,bt});", None),
    ("③ '모양 ›' → '머리글 행' → 첫 행 head 켜짐(NexaPageEditor.S)",
     PH + "const h0=!!TB().rows[0].head; await ctxCell('k1'); const g=await openG('모양'); const r=await pickI('머리글 행'); await w(300); const h1=TB().rows[0].head===true;\n"
     "return !h0&&g&&r===true&&h1||J({h0,g,r,h1,row0:TB().rows[0]});", None),
    ("  (Ctrl+Z → head 꺼짐)",
     PH + "await w(400); return !TB().rows[0].head||J(TB().rows[0]);", CTRLZ),
    ("④ '표 ›' → '행 아래로 옮기기' → 행 차례 q1 · q0 · q2",
     PH + "const r0=RO(); await ctxCell('k1'); const g=await openG('표'); const r=await pickI('행 아래로 옮기기'); await w(300); const r1=RO();\n"
     "return r0===J(['q0','q1','q2'])&&g&&r===true&&r1===J(['q1','q0','q2'])||J({r0,g,r,r1});", None),
    ("  (Ctrl+Z → 행 차례 처음)",
     PH + "await w(400); return RO()===J(['q0','q1','q2'])||RO();", CTRLZ),
    ("⑤ 키보드 - 메뉴 열자마자 End → 마지막 '새 댓글' 짚음(짚은 것이 없어도 - 0.26.3)",
     PH + "await w(300); const s=kbOf(); return s.open&&s.kb==='새 댓글'||J(s);",
     {"cdpJs": PH + "await ctxCell('k1'); return '[]';", "cdp": KEY("End", "End", 35)}),
    ("  (↑ → '표' 묶음 짚음)",
     PH + "await w(300); const s=kbOf(); return s.open&&s.kb==='표'&&!s.back||J(s);", KEY("ArrowUp", "ArrowUp", 38)),
    ("  (→ → 하위 열림 · 첫 켜진 항목 짚음 · ‹ 돌아가기 있음)",
     PH + "await w(350); const s=kbOf(); const first=qa('.menu button[data-i]:not(:disabled):not([data-back])')[0]; return s.open&&s.back&&!!s.kb&&first&&s.kb===lab(first)||J({s,first:first&&lab(first)});", KEY("ArrowRight", "ArrowRight", 39)),
    ("  (← → 바깥 메뉴로 · '표' 짚음)",
     PH + "await w(350); const s=kbOf(); return s.open&&!s.back&&s.kb==='표'||J(s);", KEY("ArrowLeft", "ArrowLeft", 37)),
    ("  (Escape → 메뉴 닫힘)",
     PH + "await w(300); return !q('.menu')||J(kbOf());", KEY("Escape", "Escape", 27)),
    ("⑤b 메뉴 열자마자 Home → 첫 켜진 항목 짚음(0.26.3)",
     PH + "await w(300); const s=kbOf(); const first=qa('.menu button[data-i]:not(:disabled):not([data-back])')[0]; return s.open&&!!first&&s.kb===lab(first)||J({s,first:first&&lab(first)});",
     {"cdpJs": PH + "await ctxCell('k1'); return '[]';", "cdp": KEY("Home", "Home", 36)}),
    ("  (Escape → 메뉴 닫힘)",
     PH + "await w(300); return !q('.menu')||J(kbOf());", KEY("Escape", "Escape", 27)),
]

# ---------------------------------------------------------------- 시트 칸
SH = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.ready&&NexaSheet.ready(),15000); await w(300); const N=window.NexaSheet, X=N.x; const DR=()=>(X.sheet().drawings||[]).length;
""" + MENU + r"""
const ctxB2=async()=>{await closeM(); X.selectCell(1,1); await w(200); const td=q('#grid td[data-r="1"][data-c="1"]'); if(!td) return null; td.scrollIntoView({block:'center'}); await w(200); const r=td.getBoundingClientRect();
 td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+5,clientY:r.top+5,button:2})); await w(400); return items();};
"""
SHS = [
    ("⑥ 시트 칸(B2) 오른쪽 클릭 → 처음 화면 ≤ 14 · '넣기' 묶음 있음 · '도형 넣기 - 사각형' 은 처음 화면에 없음 → '넣기 ›' = 그림 넣기… · 도형 5 · 글 상자 넣기",
     SH + "const top=await ctxB2(); if(!top) return 'no B2'; const g=groups(); const ok0=await openG('넣기'); const sub=items(); await closeM(); const shp=sub.filter(x=>/^도형 넣기 - /.test(x));\n"
     "return top.length<=14&&g.includes('넣기')&&!top.includes('도형 넣기 - 사각형')&&ok0&&sub.includes('그림 넣기…')&&shp.length===5&&shp.includes('도형 넣기 - 사각형')&&sub.includes('글 상자 넣기')||J({n:top.length,top,g,sub});", None),
    ("  ('넣기 ›' → '도형 넣기 - 사각형' → 도형 하나 생김)",
     SH + "const n0=DR(); window.__d0=n0; await ctxB2(); await openG('넣기'); const r=await pickI('도형 넣기 - 사각형'); await w(300); const n1=DR(); const d=(X.sheet().drawings||[])[n1-1];\n"
     "return r===true&&n1===n0+1&&d&&d.type==='shape'||J({r,n0,n1,d});", None),
    ("  (Ctrl+Z → 도형 없음)",
     SH + "if(document.activeElement&&/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) document.activeElement.blur(); document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',ctrlKey:true,bubbles:true,cancelable:true})); await w(400); return DR()===window.__d0||J({n:DR(),d0:window.__d0});", None),
    ("⑥b 시트 B2 메뉴 열자마자 End → 마지막 켜진 항목 짚음 · 격자 현재 칸은 B2 그대로(0.26.3)",
     SH + "await w(300); const s=kbOf(); const bs=qa('.menu button[data-i]:not(:disabled):not([data-back])'); const last=bs[bs.length-1]; const cur=N.S.cur; return s.open&&!!last&&s.kb===lab(last)&&cur.r===1&&cur.c===1||J({s,last:last&&lab(last),cur});",
     {"cdpJs": SH + "await ctxB2(); return '[]';", "cdp": KEY("End", "End", 35)}),
    ("  (Home → 첫 켜진 항목 · 격자 B2 그대로)",
     SH + "await w(300); const s=kbOf(); const first=qa('.menu button[data-i]:not(:disabled):not([data-back])')[0]; const cur=N.S.cur; return s.open&&!!first&&s.kb===lab(first)&&cur.r===1&&cur.c===1||J({s,first:first&&lab(first),cur});", KEY("Home", "Home", 36)),
    ("  (Escape → 메뉴 닫힘)",
     SH + "await w(300); return !q('.menu')||J(kbOf());", KEY("Escape", "Escape", 27)),
]

# ---------------------------------------------------------------- 슬라이드 표 칸
SB = r"""
const TD=(id,r,c)=>{const t=E(id)&&E(id).querySelector('table'); return t&&t.rows[r]&&t.rows[r].cells[c]||null;};
const pd=(el,o)=>{const r=el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:0,pointerId:1,isPrimary:true,...(o||{})})); window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:1}));};
const selRows=async(id,a,b)=>{await esc(); await down(id); await w(250); const g=(r)=>q('#ov .tgut.row[data-r="'+r+'"]'); if(!g(a)) return 'no gutter'; pd(g(a)); await w(250); if(b!=null&&b!==a){pd(g(b),{shiftKey:true}); await w(250);} return S.cell&&S.cell.id===id?S.cell.set.size:0;};
const selCell=async(id,r,c)=>{const n=await selRows(id,r,r); S.cell={id,set:new Set([r+','+c]),anchor:[r,c]}; return n;};
const cellMenu=async(id,r,c)=>{const td=TD(id,r,c)||E(id); const rr=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:rr.left+rr.width/2,clientY:rr.top+rr.height/2,button:2})); await w(300); return items();};
""" + MENU
SL = [
    ("⑦ 슬라이드 표 칸(e1 1,1) 오른쪽 클릭 → 처음 화면 ≤ 14 · '새 댓글' 있음 · '이 요소에 요청 메모' 는 처음 화면에 없고 '표 ›' 안에 있음",
     SLP + SB + "await goS(1); await selCell('e1',1,1); const top=await cellMenu('e1',1,1); const g=groups(); const ok0=await openG('표'); const sub=items(); await closeM(); await esc();\n"
     "return top.length<=14&&top.includes('새 댓글')&&!top.includes('이 요소에 요청 메모')&&ok0&&sub.includes('이 요소에 요청 메모')||J({n:top.length,top,g,sub});", None),
    ("⑦b 슬라이드 표 칸 메뉴 열자마자 End → 마지막 켜진 항목 짚음(0.26.3)",
     SLP + SB + "await w(300); const s=kbOf(); const bs=qa('.menu button[data-i]:not(:disabled):not([data-back])'); const last=bs[bs.length-1]; return s.open&&!!last&&s.kb===lab(last)||J({s,last:last&&lab(last)});",
     {"cdpJs": SLP + SB + "await goS(1); await selCell('e1',1,1); await cellMenu('e1',1,1); return '[]';", "cdp": KEY("End", "End", 35)}),
    ("  (Home → 첫 켜진 항목)",
     SLP + SB + "await w(300); const s=kbOf(); const first=qa('.menu button[data-i]:not(:disabled):not([data-back])')[0]; return s.open&&!!first&&s.kb===lab(first)||J({s,first:first&&lab(first)});", KEY("Home", "Home", 36)),
    ("  (Escape → 메뉴 닫힘)",
     SLP + SB + "await w(300); const m=!document.querySelector('.menu'); await esc(); return m||J(kbOf());", KEY("Escape", "Escape", 27)),
]


def steps(lst):
    out = []
    for n, js, extra in lst:
        s = {"name": n, "js": js}
        if isinstance(extra, list):
            s["cdp"] = extra
        elif isinstance(extra, dict):
            s.update(extra)
        out.append(s)
    return out

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zm14(슬라이드 표 3×3) · zm14pg(페이지 표 3행 × 2열) · zm14sh(시트)", "js": SETUP}]},
    {"url": "/studio/page.html?deck=zm14pg", "wait": 3000, "steps": steps(PG)},
    {"url": "/studio/sheet.html?deck=zm14sh", "wait": 2500, "steps": steps(SHS)},
    {"url": "/studio/#zm14/1", "wait": 3000, "steps": steps(SL)},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
