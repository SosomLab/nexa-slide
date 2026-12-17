# 색 · 투명도 · 글꼴 · 크기 지정 공용화(0.25.245 · 개발 f5545a3 · d3ba579 · 4390050 · df6a83a) → studio/tests/scenarios/colorunify_test.json
# 세 화면(슬라이드 · 페이지 · 시트)에서 분리형 색 단추(왼쪽 = 마지막 색 · ▾ = 색 창) · 종류별 마지막 색(localStorage nexa-last-colors) · #hex · 최근 색 ·
# 투명도(#rrggbbaa) · 크기 칸(pt · ▲▼) · 페이지 제목 글꼴(heading ↔ 저장 title) · 슬라이드 그림 투명도(0 = 불투명) · 선 모양 · 표 테두리 마지막 설정 재적용.
# 요소 고르기는 실제 마우스(CDP) - 슬라이드 고르기 함수는 밖에 없다. 단계 이름에 '(info)' = 판정 없이 덤프.
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "colorunify_test.json"

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const C=()=>window.NexaColor; const LC=()=>{try{return JSON.parse(localStorage.getItem('nexa-last-colors')||'{}');}catch(e){return {};}}; const RC=()=>{try{return JSON.parse(localStorage.getItem('nexa-recent-colors')||'[]');}catch(e){return [];}};
const dlg=()=>q('.menu.nx-color'); const openMore=async(b)=>{ b.click(); await w(300); return dlg(); }; const pick=async(v)=>{ const d=dlg(); const b=d&&[...d.querySelectorAll('button[data-nc]')].find(x=>String(x.dataset.nc).toLowerCase()===String(v).toLowerCase()); if(!b) return false; b.click(); await w(300); return true; };
const hexIn=async(v)=>{ const d=dlg(); const i=d&&d.querySelector('input.nx-hex[data-nc-hex]'); if(!i) return null; i.focus(); i.value=v; i.dispatchEvent(new Event('input',{bubbles:true})); i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true})); await w(300); return i; };
const closeDlg=async()=>{ if(C()&&C().busy()) { C().close(); await w(150); } };
"""

SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'색 공용화',slides:[{id:'s1',elements:[
 {id:'t1',type:'text',x:60,y:40,w:400,h:60,text:'글자 색 시험',size:24},
 {id:'r1',type:'rect',x:60,y:140,w:200,h:120,fill:'#CCCCCC',stroke:'#333333',strokeWidth:2},
 {id:'tb1',type:'table-obj',x:320,y:140,w:360,h:120,cols:[{w:1},{w:1}],style:{gridLines:true,header:false},rows:[{cells:['a','b']},{cells:['c','d']}]},
 {id:'im1',type:'image',x:740,y:140,w:160,h:120,src:'assets/images/t.png'}]}]};
const a=await put('zcolor',sl); localStorage.removeItem('nexa-last-colors'); localStorage.removeItem('nexa-recent-colors'); return a===200||JSON.stringify({a});"""

# 슬라이드 - 요소 가운데 실제 클릭(CDP) · 표 칸은 (r,c) 칸 가운데
CLICK = lambda sel, mods=0: ("const d=document.querySelector('" + sel + "'); const r=d.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2;"
                             " return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1,modifiers:" + str(mods) + "}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1,modifiers:" + str(mods) + "},wait:350}]);")
EL = lambda i: "#stage [data-id=\\\"" + i + "\\\"]"
SL0 = H + "await until(()=>window.NexaStudioLink&&window.NexaColor&&q('#stage [data-id=\"t1\"]'),15000); await w(200); const S=window.NexaStudioLink.S; const E=(id)=>S.deck.slides[0].elements.find(e=>e.id===id); const undo=async()=>{q('#undoBtn').click(); await w(400);};\n"

SL = [
    dict(name="  (info) 슬라이드 처음 - 마지막 색 · ftb 분리형 단추", js=SL0 + "return J({last:LC(),def:C().LAST_DEF,main:qa('#ftb .nx-cb-main').map(b=>b.dataset.f||b.dataset.ncbLast)});", dump=True),
    dict(name="  (준비) 글 상자 t1 고르기", cdpJs=CLICK(EL("t1")), js=SL0 + "return S.sel==='t1'||J({sel:S.sel});"),
    dict(name="① 슬라이드 글자색 왼쪽 단추 = 창 없이 마지막 색(기본 #ff0000) · ▾ → 색 창에서 표준 #00B050 → 글자색 · 다음 왼쪽 값 · 마지막 색 text 저장",
         js=SL0 + "const L=q('#ftb .nx-cb-main[data-f=\"color\"]'), M=q('#ftb .nx-cb-more[data-f=\"color\"]'); if(!L||!M) return J({L:!!L,M:!!M}); const c0=E('t1').color; L.click(); await w(400); const busy=C().busy(); const c1=E('t1').color;\n"
            "const d=await openMore(q('#ftb .nx-cb-more[data-f=\"color\"]')); const sv=(x)=>typeof x==='string'?x:(x&&(x.v||x.value||x[1]||x[0])); const sw=(C().STD||[]).map(sv); const dl=d?[...d.children].map(c=>c.className+':'+c.querySelectorAll('button[data-nc]').length):null; const ok2=await pick(sw[5]); const c2=E('t1').color, lt=LC().text; await undo(); await undo();\n"
            "window.__std=sw[5]; return !busy&&/^#ff0000$/i.test(c1)&&ok2&&String(c2).toLowerCase()===String(sw[5]).toLowerCase()&&String(lt).toLowerCase()===String(sw[5]).toLowerCase()||J({c0,c1,busy,sw,dl,ok2,c2,lt});"),
    dict(name="④ 슬라이드 색 창 #hex - 틀린 값 Enter = 빨간 테두리(.bad) · 적용 안 됨 / #123456 Enter = 글자색 · 최근 색 맨 앞",
         js=SL0 + "const M=q('#ftb .nx-cb-more[data-f=\"color\"]'); await openMore(M); const c0=E('t1').color; const i=await hexIn('zz12'); const bad=i&&i.classList.contains('bad'), bc=i&&getComputedStyle(i).borderTopColor; const c1=E('t1').color; await hexIn('#123456'); const c2=E('t1').color, rc=RC(); await closeDlg(); await undo();\n"
            "return bad&&c1===c0&&String(c2).toLowerCase()==='#123456'&&String(rc[0]).toLowerCase()==='#123456'||J({bad,bc,c0,c1,c2,rc});"),
    dict(name="  (준비) 도형 r1 고르기", cdpJs=CLICK(EL("r1")), js=SL0 + "return S.sel==='r1'||J({sel:S.sel});"),
    dict(name="② 슬라이드 도형 채움 ▾ → 투명도 50 적용 → fill = #rrggbb80 · 실행 취소 1회로 원래 #CCCCCC",
         js=SL0 + "const M=q('#ftb .nx-cb-more[data-f=\"fill\"]')||q('[data-ns-more=\"fill\"]'); if(!M) return 'no fill more'; const f0=E('r1').fill; const d=await openMore(M); const n=d&&d.querySelector('input[data-nc-alphan]'); if(!n) { await closeDlg(); return 'no alpha'; } n.value='50'; n.dispatchEvent(new Event('input',{bubbles:true})); n.dispatchEvent(new Event('change',{bubbles:true})); await w(150); const ok=d.querySelector('[data-nc-alphaok]'); ok&&ok.click(); await w(400); const f1=E('r1').fill; await closeDlg(); await undo(); const f2=E('r1').fill;\n"
            "return /^#[0-9a-f]{6}80$/i.test(f1)&&f2===f0||J({f0,f1,f2});"),
    dict(name="②b 슬라이드 도형 선 ▾ → 투명도 50 → stroke #rrggbb80 · 실행 취소 1회",
         js=SL0 + "const M=q('#ftb .nx-cb-more[data-f=\"stroke\"]')||q('[data-ns-more=\"lc\"]'); if(!M) return 'no stroke more'; const s0=E('r1').stroke; const d=await openMore(M); const n=d&&d.querySelector('input[data-nc-alphan]'); if(!n) { await closeDlg(); return 'no alpha'; } n.value='50'; n.dispatchEvent(new Event('input',{bubbles:true})); n.dispatchEvent(new Event('change',{bubbles:true})); await w(150); d.querySelector('[data-nc-alphaok]').click(); await w(400); const s1=E('r1').stroke; await closeDlg(); await undo(); const s2=E('r1').stroke;\n"
            "return /^#[0-9a-f]{6}80$/i.test(s1)&&s2===s0||J({s0,s1,s2});"),
    dict(name="⑧ 슬라이드 선 모양 왼쪽 단추 = 마지막 설정(3pt 점선) 재적용 → strokeWidth 4 · strokeDash · 실행 취소",
         js=SL0 + "C().setPick('lstyle',{w:3,dash:'dash'}); await w(100); const L=q('#ftb .nx-cb-main[data-f=\"lstyle\"]')||q('[data-ns-lstyle]'); if(!L) return 'no lstyle'; const e0=J([E('r1').strokeWidth,E('r1').strokeDash]); L.click(); await w(400); const e1=[E('r1').strokeWidth,E('r1').strokeDash]; await undo(); const e2=J([E('r1').strokeWidth,E('r1').strokeDash]);\n"
            "return e1[0]===4&&/dash/.test(String(e1[1]))&&e2===e0||J({e0,e1,e2});"),
    dict(name="  (준비) 그림 im1 고르기", cdpJs=CLICK(EL("im1")), js=SL0 + "return S.sel==='im1'||J({sel:S.sel});"),
    dict(name="⑦ 슬라이드 그림 투명도 칸 - 30 = opacity 0.7 · 0 = 불투명(opacity 없음)",
         js=SL0 + "const F=()=>q('#ftb [data-f=\"opacity\"]')||q('[data-opacity]'); if(!F()) return 'no opacity field'; const set=async(v)=>{ const f=F(); f.value=v; f.dispatchEvent(new Event('input',{bubbles:true})); f.dispatchEvent(new Event('change',{bubbles:true})); await w(400); }; await set('30'); const a=E('im1').opacity; await set('0'); const b=E('im1').opacity; const shown=q('#ftb [data-f=\"opacity\"]')?q('#ftb [data-f=\"opacity\"]').value:null;\n"
            "return a===0.7&&b===undefined||J({a,b,shown});"),
    dict(name="  (준비) 글 상자 t1 다시 고르기", cdpJs=CLICK(EL("t1")), js=SL0 + "return S.sel==='t1'||J({sel:S.sel});"),
    dict(name="⑤ 슬라이드 크기 칸 - 11 입력 Enter → size 14.67(px) · ▲ = 목록 다음 값 · 실행 취소",
         js=SL0 + "const box=q('#ftb .nx-size'); if(!box) return 'no size'; const i=box.querySelector('input.nx-size-in'); const s0=E('t1').size; i.focus(); i.value='11'; i.dispatchEvent(new Event('input',{bubbles:true})); i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true})); i.dispatchEvent(new Event('change',{bubbles:true})); await w(400); const s1=E('t1').size;\n"
            "q('#ftb .nx-size [data-nsz=\"1\"]').click(); await w(400); const s2=E('t1').size, iv=q('#ftb .nx-size input.nx-size-in').value; await undo(); await undo(); const s3=E('t1').size;\n"
            "return s1===14.67&&s2>s1&&s3===s0||J({s0,s1,s2,iv,s3});"),
    dict(name="  (준비) 표 칸 (0,0) 누르기", cdpJs=CLICK(EL("tb1") + " .rs-cell"), js=SL0 + "return J({sel:S.sel,cell:S.cell&&[...S.cell.set]});", dump=True),
    dict(name="  (준비) 표 칸 (0,0) 한 번 더 누르기(칸 고르기)", cdpJs=CLICK(EL("tb1") + " .rs-cell"), js=SL0 + "return J({sel:S.sel,cell:S.cell&&[...S.cell.set]});", dump=True),
    dict(name="  (준비) 표 칸 (1,1) Shift+누르기(범위)", cdpJs="const t=[...document.querySelectorAll('#stage [data-id=\"tb1\"] .rs-cell')]; const d=t[t.length-1]; const r=d.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2; return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1,modifiers:8}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1,modifiers:8},wait:350}]);",
         js=SL0 + "return J({sel:S.sel,cell:S.cell&&[...S.cell.set]});", dump=True),
    dict(name="③ 슬라이드 표 칸 4개 고른 채 칸 채움 왼쪽 단추 한 번 = 네 칸 모두 마지막 칸 색(cell) · 실행 취소 1회",
         js=SL0 + "C().setLast('cell','#FFC000'); await w(100); const L=q('#ftb .nx-cb-main[data-f=\"cfill\"]'); if(!L) return J({no:'cfill',cell:S.cell&&[...S.cell.set]}); const F=()=>E('tb1').rows.flatMap(r=>r.cells.map(c=>typeof c==='object'&&c?c.fill||null:null)); const f0=J(F()); L.click(); await w(400); const f1=F(); await undo(); const f2=J(F());\n"
            "return f1.length===4&&f1.every(x=>String(x).toLowerCase()==='#ffc000')&&f2===f0||J({f0,f1,f2,cell:S.cell&&[...S.cell.set]});"),
    dict(name="⑧b 슬라이드 표 테두리 왼쪽 단추 = 마지막 설정(모든 변 2pt 빨강) 재적용 · 실행 취소",
         js=SL0 + "C().setBorder({where:'all',w:2,c:'#FF0000',dash:'solid'}); await w(100); const L=q('#ftb [data-f=\"cbdlast\"]'); if(!L) return 'no cbdlast'; const b0=J(E('tb1').borders||null)+J(E('tb1').rows); L.click(); await w(400); const b1=J(E('tb1').borders||null)+J(E('tb1').rows); await undo(); const b2=J(E('tb1').borders||null)+J(E('tb1').rows);\n"
            "return b1!==b0&&/ff0000/i.test(b1)&&b2===b0||J({b0,b1,b2});"),
    dict(name="  (정리) 저장 기다림", js=SL0 + "await until(()=>!S.dirty,10000); return J({last:LC(),recent:RC()});", dump=True),
]

PG0 = H + "await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&window.NexaColor,20000); await w(600); const P=window.NexaPageEditor, S=P.S;\n"
PG = [
    dict(name="① 페이지 - 슬라이드에서 고른 마지막 글자색이 그대로(localStorage 공유) · 글자색 왼쪽 단추 막대 색 = 그 색",
         js=PG0 + "const L=q('#fmtMarks [data-mark-last=\"c\"]'); const bar=L&&L.querySelector('.nx-cb-bar'); const bc=bar&&getComputedStyle(bar).backgroundColor; const lt=LC().text; const hx=(c)=>{const m=String(c).match(/\\d+/g); return m?'#'+m.slice(0,3).map(x=>(+x).toString(16).padStart(2,'0')).join(''):c;};\n"
            "return !!L&&String(lt).toLowerCase()===String(window.__std||lt).toLowerCase()&&hx(bc).toLowerCase()===String(lt).toLowerCase().slice(0,7)||J({L:!!L,bc,lt});"),
    dict(name="  (info) 페이지 크기 칸 · 글꼴 칸 · 표 '선 적용'", js=PG0 + "const sz=q('#selSize'); return J({sizeBox:!!q('#tools .nx-size'),opts:sz?[...sz.options].map(o=>o.value).slice(0,20):null,font:q('#selFont')&&[...q('#selFont').options].map(o=>o.value).slice(0,6),bd:!!q('#side [data-bdlast]')});", dump=True),
]

SH0 = H + "await until(()=>window.NexaSheet&&window.NexaColor&&q('#tools'),15000); await w(800);\n"
SH = [
    dict(name="⑨ 시트 글자색 · 배경 분리형 - 왼쪽 단추 [data-mark-last] 에 #colorBar · #fillBar · ▾ 는 [data-mark] · 막대 = 마지막 색",
         js=SH0 + "const a=q('#tools [data-mark-last=\"c\"]'), b=q('#tools [data-mark-last=\"hl\"]'); return a&&b&&a.querySelector('#colorBar')&&b.querySelector('#fillBar')&&q('#tools [data-mark=\"c\"]')&&q('#tools [data-mark=\"hl\"]')||J({a:!!a,b:!!b});"),
    dict(name="  (info) 시트 크기 칸 · 테두리 단추", js=SH0 + "const sz=q('#sizeSel'); return J({sizeBox:!!q('#tools .nx-size'),opts:sz?[...sz.options].map(o=>o.value).slice(0,20):null,bdl:!!q('#tools [data-t=\"borderlast\"]'),bd:!!q('#tools [data-t=\"border\"]')});", dump=True),
    dict(name="  (정리) 마지막 색 · 최근 색 지움", js=H + "localStorage.removeItem('nexa-last-colors'); localStorage.removeItem('nexa-recent-colors'); return 'ok';", dump=True),
]


# ---------------------------------------------------------------- 페이지 · 시트 (clipx_test 의 준비 · 도우미를 빌림 - zclippage · zclipsheet)
SRC = json.loads((OUT.parent / "clipx_test.json").read_text(encoding="utf-8"))
def _pre(prefix, cut):
    js = next(s for p in SRC["pages"] for s in p["steps"] if s["name"].startswith(prefix))["js"]
    return js[:js.index(cut)]
PPRE = _pre("⑩e ", "await esc(); await caretIn('b02',0);")  # 이 단계들은 H 도우미를 쓰지 않음(빌린 준비와 이름이 겹침)
XPRE = _pre("⑩h ", "await focusG(19,4);")  # 이 단계들은 H 도우미를 쓰지 않음(빌린 준비와 이름이 겹침)
SELP = r"""const selPara=async(bid)=>{ await esc(); await caretIn(bid,0); const el=q('#ed [data-id="'+bid+'"]'); const rg=document.createRange(); rg.selectNodeContents(el); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange')); await w(300); };
const runs=(bid)=>J((B().find(b=>b.id===bid)||{}).runs);
const sizeIn=async(v,host)=>{ const i=q((host||'#tools')+' .nx-size input.nx-size-in'); i.focus(); i.value=v; i.dispatchEvent(new Event('input',{bubbles:true})); i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true})); i.dispatchEvent(new Event('change',{bubbles:true})); await w(400); };
"""
PG2 = [
    dict(name="⑤p 페이지 크기 - 글을 고른 채 ▲ = 목록 첫 값(크기 없던 글 → 8) · 목록에 없는 13 을 목록 칸 값으로 → 글 size 13(pt) · 실행 취소", js=PPRE + SELP + "await selPara('b01'); const r0=runs('b01'); const up=q('#tools .nx-size [data-nsz=\"1\"]'); up.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); up.click(); await w(400); const r1=runs('b01'); let k=0; while(k<3&&runs('b01')!==r0){await undo();k++;}\n"
         "await selPara('b01'); const s=q('#selSize'); if(![...s.options].some(o=>o.value==='13')){const o=document.createElement('option'); o.value='13'; o.textContent='13'; s.appendChild(o);} s.value='13'; s.dispatchEvent(new Event('change',{bubbles:true})); await w(400); const r2=runs('b01'); while(k<6&&runs('b01')!==r0){await undo();k++;} return /\"size\":8/.test(r1)&&/\"size\":13/.test(r2)&&runs('b01')===r0||J({r0,r1,r2,k});"),
    dict(name="  (준비) 페이지 b01 글 고르기", js=PPRE + SELP + "await selPara('b01'); window.__r0=runs('b01'); return J({sel:String(getSelection())});", dump=True),
    dict(name="  (info) 페이지 크기 입력 칸을 실제 마우스로 누르기만 → 초점 · 선택",
         cdpJs="const i=document.querySelector('#tools .nx-size input.nx-size-in'); const r=i.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2; return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:300}]);",
         js=PPRE + SELP + "const a=document.activeElement; return J({ae:a&&(a.id||a.className||a.tagName),sel:String(getSelection()).slice(0,40),runs:runs('b01')});", dump=True),
    dict(name="  (준비) 페이지 b01 글 다시 고르기", js=PPRE + SELP + "await selPara('b01'); return J({sel:String(getSelection()),r:runs('b01'),r0:window.__r0});", dump=True),
    dict(name="⑤p2 페이지 크기 입력 칸을 실제 마우스로 누르고 Ctrl+A · 13 · Enter(실제 키) → Enter 뒤 초점 = 입력 칸(.nx-size-in) · b01 글 그대로 · runs size 13 · 실행 취소(잡아 둔 범위에 setMarkAt - e9792a3)",
         cdpJs="const i=document.querySelector('#tools .nx-size input.nx-size-in'); const r=i.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2; const K=(t,key,code,vk,mods)=>({method:'Input.dispatchKeyEvent',params:{type:t,key,code,windowsVirtualKeyCode:vk,modifiers:mods||0}});"
               " return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:200},K('rawKeyDown','a','KeyA',65,2),K('keyUp','a','KeyA',65,2),{method:'Input.insertText',params:{text:'13'},wait:100},K('rawKeyDown','Enter','Enter',13),K('keyUp','Enter','Enter',13),{method:'Input.dispatchKeyEvent',params:{type:'char',text:'\\r'},wait:500}]);",
         js=PPRE + SELP + "const ae0=document.activeElement&&(document.activeElement.id||document.activeElement.className); const t0=B().slice(0,4).map(b=>b.id+':'+J(b.runs||'')).join(' | '); const r1=runs('b01'); const iv=q('#tools .nx-size input.nx-size-in').value, sv=q('#selSize').value; let k=0; while(k<3&&runs('b01')!==window.__r0){await undo();k++;} const txt1=(JSON.parse(r1||'[]')).map(x=>x.t).join(''); return ae0==='nx-size-in'&&txt1==='첫 문단'&&/\"size\":13/.test(r1)&&iv==='13'&&runs('b01')===window.__r0||J({r0:window.__r0,r1,iv,sv,k,ae0,t0,ae:document.activeElement&&(document.activeElement.id||document.activeElement.className),txt:B().slice(0,3).map(b=>b.id+':'+J(b.runs||'')).join(' | ')});"),
    dict(name="⑥ 페이지 제목 글꼴 - 글꼴 칸 heading → 저장 값 font title · 다시 고르면 칸 표시 heading · 실행 취소 1회", js=PPRE + SELP + "await selPara('b01'); const r0=runs('b01'); const f=q('#selFont'); f.value='heading'; f.dispatchEvent(new Event('change',{bubbles:true})); await w(400); const r1=runs('b01'); await selPara('b01'); const shown=q('#selFont').value; let k=0; while(k<3&&runs('b01')!==r0){await undo();k++;} return /\"font\":\"title\"/.test(r1)&&shown==='heading'&&k===1||J({r0,r1,shown,k});"),
    dict(name="⑧p 페이지 표 tt1 칸 범위 2×2 + 속성 탭 '선 적용' 왼쪽 단추 = 마지막 테두리(모든 변 2 · 빨강) 재적용 · 실행 취소 1회", js=PPRE + SELP + "await esc(); const td=q('#ed [data-id=\"c11\"]'); const host=(td&&td.querySelector('.pg-cell'))||td; host.focus(); const pp=host.querySelector('[data-id]')||host; const rg=document.createRange(); rg.selectNodeContents(pp); rg.collapse(true); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange')); await w(300);\n"
         "S.csel={tid:'tt1',ids:['c11','c12','c21','c22'],a:'c11'}; const tb=q('#sideTabs [data-stab=props]'); tb&&tb.click(); await w(500); window.NexaColor.setBorder({where:'all',w:2,c:'#FF0000',dash:'solid'}); await w(100); const L=q('#side [data-bdlast]'); const t0=J(tables().find(t=>t.id==='tt1')); if(L){L.click(); await w(500);} const t1=J(tables().find(t=>t.id==='tt1')); let k=0; while(k<3&&J(tables().find(t=>t.id==='tt1'))!==t0){await undo();k++;} S.csel=null;\n"
         "return L&&t0!==t1&&(t1.match(/ff0000/gi)||[]).length>=16&&k===1||J({L:!!L,changed:t0!==t1,t1:t1.slice(0,600),k});"),
]
XS2 = [
    dict(name="⑤s ③s ⑧s 시트 E20 - 크기 칸 13(목록에 없음) → size 13 · 배경 왼쪽 단추 = 마지막 칸 색 #FFC000 · 테두리 왼쪽 단추(E20:F21 · 모든 변) → bd · 실행 취소로 원래대로", js=XPRE + "await focusG(19,4); const c0=J(sh().cells.E20||null); await (async()=>{ const i=q('#tools .nx-size input.nx-size-in'); i.focus(); i.value='13'; i.dispatchEvent(new Event('input',{bubbles:true})); i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true})); i.dispatchEvent(new Event('change',{bubbles:true})); await w(400); })(); const c1=J(sh().cells.E20||null);\n"
         "await focusG(19,4); window.NexaColor.setLast('cell','#FFC000'); await w(100); q('#tools [data-mark-last=\"hl\"]').click(); await w(400); const c2=J(sh().cells.E20||null);\n"
         "window.NexaColor.setBorder({where:'all',w:2,c:'#FF0000',dash:'solid'}); X.selectRange({r1:19,c1:4,r2:20,c2:5}); await w(200); const bl=q('#tools [data-t=\"borderlast\"]'); bl&&bl.click(); await w(400); const c3=J(sh().cells.E20||null), f3=J(sh().cells.F21||null), bd=J(sh().borders||null).slice(0,300);\n"
         "let k=0; while(k<6&&J(sh().cells.E20||null)!==c0){await undo();k++;} const back=J(sh().cells.E20||null)===c0; return c1==='{\"size\":13}'&&/\"fill\":\"#FFC000\"/i.test(c2)&&/\"bd\":/.test(c3)&&/\"bd\":/.test(f3)&&back||J({c0,c1,c2,c3,f3,bd,k,back});"),
]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zcolor(글 t1 · 도형 r1 · 표 객체 tb1 2×2 · 그림 im1) · 마지막 색 · 최근 색 지움", "js": SETUP}]},
    {"url": "/studio/#zcolor/1", "wait": 3000, "steps": SL},
    {"url": "/studio/page.html?deck=zzcmpage", "wait": 3000, "steps": PG},
    {"url": "/studio/sheet.html?deck=zzcmsheet", "wait": 3000, "steps": SH},
    SRC["pages"][0],
    {"url": "/studio/page.html?deck=zclippage", "wait": 3000, "steps": PG2},
    {"url": "/studio/sheet.html?deck=zclipsheet", "wait": 3000, "steps": XS2},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
