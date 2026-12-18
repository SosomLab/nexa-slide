# 슬라이드 표 칸 채움 투명도(0.25.249 · PG-194 · 개발 f8c7e5c) → studio/tests/scenarios/cellalpha_test.json
# 칸 채움(cfill) · 머리 행 채움(headFill) 색 창에 투명도 줄 → "#rrggbbaa" 저장 · 화면 = rgba 반투명(전에는 8자리가 검정) · 왼쪽 단추 = 마지막 칸 색(투명도 포함) 재적용.
# 시트 배경 왼쪽 단추는 마지막 칸 색이 8자리여도 6자리만(base6). 요소 · 칸 고르기는 실제 마우스(CDP). '(info)' = 판정 없이 덤프.
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "cellalpha_test.json"

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const C=()=>window.NexaColor; const LC=()=>{try{return JSON.parse(localStorage.getItem('nexa-last-colors')||'{}');}catch(e){return {};}};
const dlg=()=>q('.menu.nx-color'); const closeDlg=async()=>{ if(C()&&C().busy()) { C().close(); await w(150); } };
const alphaHex=async(more,pct,hex)=>{ more.click(); await w(350); const d=dlg(); if(!d) return 'no dlg'; const n=d.querySelector('input[data-nc-alphan]'); if(!n){ await closeDlg(); return 'no alpha row'; } n.value=String(pct); n.dispatchEvent(new Event('input',{bubbles:true})); await w(100);
  const i=d.querySelector('input.nx-hex[data-nc-hex]'); i.focus(); i.value=hex; i.dispatchEvent(new Event('input',{bubbles:true})); i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true})); await w(400); await closeDlg(); return 'ok'; };
const rgba=(el)=>el?getComputedStyle(el).backgroundColor:null;
"""

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'칸 채움 투명도',slides:[{id:'s1',elements:[
 {id:'t1',type:'text',x:60,y:40,w:400,h:60,text:'칸 채움 투명도 시험',size:24},
 {id:'tb1',type:'table-obj',x:320,y:160,w:420,h:150,cols:[{w:1},{w:1}],style:{gridLines:true,header:true},rows:[{header:true,cells:['머리 a','머리 b']},{cells:['a','b']},{cells:['c','d']}]}]}]};
const a=await put('zalpha',sl); localStorage.removeItem('nexa-last-colors'); return a===200||JSON.stringify({a});"""

CLICK = lambda sel, mods=0: ("const d=document.querySelector('" + sel + "'); const r=d.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2;"
                             " return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1,modifiers:" + str(mods) + "}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1,modifiers:" + str(mods) + "},wait:350}]);")
CELLN = lambda n, mods=0: ("const t=[...document.querySelectorAll('#stage [data-id=\"tb1\"] .rs-cell')]; const d=t[" + str(n) + "]; const r=d.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2;"
                           " return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1,modifiers:" + str(mods) + "}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1,modifiers:" + str(mods) + "},wait:350}]);")
EL = lambda i: "#stage [data-id=\\\"" + i + "\\\"]"
SL0 = H + ("await until(()=>window.NexaStudioLink&&window.NexaColor&&q('#stage [data-id=\"tb1\"]'),15000); await w(200); const S=window.NexaStudioLink.S; const E=(id)=>S.deck.slides[0].elements.find(e=>e.id===id); const undo=async()=>{q('#undoBtn').click(); await w(400);};\n"
           "const CELLS=()=>qa('#stage [data-id=\"tb1\"] .rs-cell'); const FILLS=()=>E('tb1').rows.slice(1).flatMap(r=>r.cells.map(c=>typeof c==='object'&&c?c.fill||null:null));\n")

SL = [
    dict(name="  (준비) 표 tb1 고르기(요소)", cdpJs=CLICK(EL("tb1")), js=SL0 + "return S.sel==='tb1'||J({sel:S.sel});"),
    dict(name="① 머리 행 채움 ▾ → 색 창에 투명도 줄 · 50% + #002f7b → style.headFill = #002f7b80 · 머리 칸 배경 rgba(0, 47, 123, 0.5)(검정 아님) · 실행 취소 1회",
         js=SL0 + "const M=q('#ftb .nx-cb-more[data-f=\"headFill\"]')||q('#ftb [data-f=\"headFill\"]'); if(!M) return J({no:'headFill',ftb:qa('#ftb [data-f]').map(b=>b.dataset.f)}); const h0=E('tb1').style.headFill; const r=await alphaHex(M,50,'#002f7b'); await w(300); const h1=E('tb1').style.headFill; const bg=rgba(CELLS()[0]); await undo(); const h2=E('tb1').style.headFill;\n"
            "return r==='ok'&&/^#002f7b80$/i.test(h1)&&/rgba\\(0, 47, 123, 0\\.5\\d*\\)/.test(bg)&&h2===h0||J({r,h0,h1,bg,h2});"),
    dict(name="  (준비) 본문 칸 (1,0) 누르기", cdpJs=CELLN(2), js=SL0 + "return J({sel:S.sel,cell:S.cell&&[...S.cell.set]});", dump=True),
    dict(name="  (준비) 본문 칸 (1,0) 한 번 더(칸 고르기)", cdpJs=CELLN(2), js=SL0 + "return J({sel:S.sel,cell:S.cell&&[...S.cell.set]});", dump=True),
    dict(name="  (준비) 본문 칸 (2,1) Shift+누르기(본문 2×2)", cdpJs=CELLN(5, 8), js=SL0 + "return J({sel:S.sel,cell:S.cell&&[...S.cell.set]});", dump=True),
    dict(name="② 칸 채움 ▾ → 투명도 50% + #ff0000 → 본문 네 칸 fill = #ff000080 · 칸 배경 rgba(255, 0, 0, 0.5)(검정 아님) · 마지막 칸 색(cell) = #ff000080",
         js=SL0 + "const M=q('#ftb .nx-cb-more[data-f=\"cfill\"]'); if(!M) return J({no:'cfill',cell:S.cell&&[...S.cell.set]}); const r=await alphaHex(M,50,'#ff0000'); await w(300); const f=FILLS(); const bg=CELLS().slice(2).map(rgba); const lc=LC().cell; window.__f0=null;\n"
            "return r==='ok'&&f.length===4&&f.every(x=>/^#ff000080$/i.test(x))&&bg.every(x=>/rgba\\(255, 0, 0, 0\\.5\\d*\\)/.test(x))&&/^#ff000080$/i.test(lc)||J({r,f,bg,lc});"),
    dict(name="③ 실행 취소 1회 → 칸 채움 없음 · 왼쪽 단추(마지막 칸 색) 한 번 = 네 칸 #ff000080 다시(투명도 그대로) · 실행 취소",
         js=SL0 + "await undo(); const f0=J(FILLS()); const L=q('#ftb .nx-cb-main[data-f=\"cfill\"]'); if(!L) return 'no cfill main'; L.click(); await w(400); const f1=FILLS(); const bg=rgba(CELLS()[5]); await undo(); const f2=J(FILLS());\n"
            "return f0===J([null,null,null,null])&&f1.every(x=>/^#ff000080$/i.test(x))&&/rgba\\(255, 0, 0, 0\\.5\\d*\\)/.test(bg)&&f2===f0||J({f0,f1,bg,f2});"),
    dict(name="④ 투명도 0%(불투명) + #00b050 → 칸 fill = 6자리 #00b050(8자리 FF 아님) · 배경 rgb(0, 176, 80) · 실행 취소",
         js=SL0 + "const M=q('#ftb .nx-cb-more[data-f=\"cfill\"]'); const r=await alphaHex(M,0,'#00b050'); await w(300); const f=FILLS(); const bg=rgba(CELLS()[2]); await undo();\n"
            "return r==='ok'&&f.every(x=>/^#00b050$/i.test(x))&&bg==='rgb(0, 176, 80)'||J({r,f,bg});"),
    dict(name="  (정리) 저장 기다림 · 마지막 칸 색을 #ff000080 으로", js=SL0 + "C().setLast('cell','#ff000080'); await until(()=>!S.dirty,10000); return J({last:LC()});", dump=True),
]

SH0 = H + "await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#tools'),15000); await w(600); const N=window.NexaSheet, X=N.x, S=N.S; const sh=()=>S.deck.sheets[0]; const undo=async()=>{q('#undoBtn').click(); await w(400);};\n"
SH = [
    dict(name="⑤ 시트 배경 왼쪽 단추 - 마지막 칸 색이 #ff000080 이어도 칸 fill = 6자리(#FF0000 · 투명도 버림) · 막대 색 rgb(255, 0, 0) · 실행 취소",
         js=SH0 + "C().setLast('cell','#ff000080'); await w(100); X.selectCell(30,6); await w(300); const k='G31'; const c0=J(sh().cells[k]||null); const L=q('#tools [data-mark-last=\"hl\"]'); if(!L) return 'no hl main'; L.click(); await w(400); const c1=sh().cells[k]||null; const fill=c1&&c1.fill; let n=0; while(n<4&&J(sh().cells[k]||null)!==c0){await undo();n++;}\n"
            "return /^#ff0000$/i.test(fill||'')&&J(sh().cells[k]||null)===c0||J({c0,c1,n});"),
]

doc = {"base": "http://127.0.0.1:5667", "timeout": 400, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zalpha(글 t1 · 표 객체 tb1 머리 + 2×2) · 마지막 색 지움", "js": SETUP}]},
    {"url": "/studio/#zalpha/1", "wait": 3000, "steps": SL},
    {"url": "/studio/sheet.html?deck=zzcmsheet", "wait": 3000, "steps": SH},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
