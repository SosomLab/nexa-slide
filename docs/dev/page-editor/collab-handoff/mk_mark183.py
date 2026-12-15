# mark183_ui_test.json 만들기(PG-183 표기 막음 - feat/markup-esc fb6135f~2794f3b 검증)
#   ① 글 편집에서 `a *b* c` 를 쳐 저장 → 덱 글은 막힌 글(별 뒤 U+200A) · 화면 기울임 없음 · 보이는 글 `a *b* c`
#   ② 굵게 a 바로 뒤 기울임 b → 둘 다 남음(덱 표기를 풀면 a 굵게 · b 기울임 · 화면도)
#   ③ `*강조*입니다` · `가*x*나` = 화면 기울임(한글이 붙어도) · `[[빨강|글]]` = 글 그대로(토큰 글자는 [#A-Za-z0-9_-])
#   ④ 막힌 글이 든 줄을 열면 편집 상자에 U+200A · U+200B 없음 · 손대지 않고 닫으면 덱 그대로(헛저장 없음)
#   ⑤ `{page}` 줄을 고쳐 저장해도 쪽 번호 자리 유지(막지 않음 - 화면 '쪽 1X')
#   PPTX · ⑥(clip_paste · import_doc) = chk_mark183.py(이 시나리오 다음에)
# 실행: python.exe mk_mark183.py → clipx_run.py mark183_ui_test → python.exe chk_mark183.py
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
E = lambda i, y, t: {"id": i, "type": "text", "x": 60, "y": y, "w": 760, "h": 60, "text": t, "size": 20}  # noqa: E731
DECK = {"id": "zm83", "title": "표기 막음 183", "slides": [{"id": "s1", "elements": [
    E("e1", 30, "시작"), E("e2", 110, "시작"), E("e3", 190, "*강조*입니다 가*x*나 [[빨강|글]]"),
    E("e4", 270, "별 * 표*  [[​x|y]]"), E("e5", 350, "쪽 {page}")]}]}

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zm83',%s);
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zm83"]'),15000);
return (a===200&&!!ok)||JSON.stringify({a,ok:!!ok});""" % json.dumps(DECK, ensure_ascii=False)

HELP = r"""const tick=(ms)=>new Promise(r=>setTimeout(r,ms||200));const J=JSON.stringify;
const deck=async()=>await (await fetch('/api/deck/zm83',{cache:'no-store'})).json();
const txt=async(id)=>((await deck()).slides[0].elements.find(e=>e.id===id)||{}).text;
const open=async(id)=>{document.querySelector('[data-sel="'+id+'"]').click();await tick(300);document.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));return await until(()=>document.querySelector('#stage .editor'),3000);};
const close=async(ed)=>{ed.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await until(()=>!document.querySelector('#stage .editor'),3000);};
const pick=(ed,k,a,b)=>{const p=ed.querySelectorAll('.nt-p')[k];const w=document.createTreeWalker(p,4);let n,pos=0,sa=null,sb=null,last=null;while((n=w.nextNode())){const e=pos+n.data.length;if(!sa&&a<=e)sa=[n,a-pos];if(!sb&&b<=e)sb=[n,b-pos];pos=e;last=n;}if(!sa)sa=last?[last,last.data.length]:[p,0];if(!sb)sb=sa;getSelection().setBaseAndExtent(sa[0],sa[1],sb[0],sb[1]);};
const bi=(ed,t,d)=>ed.dispatchEvent(new InputEvent('beforeinput',{inputType:t,data:d,bubbles:true,cancelable:true}));
const key=(ed,k)=>ed.dispatchEvent(new KeyboardEvent('keydown',{key:k,ctrlKey:true,bubbles:true,cancelable:true}));
const ZW=/[ ​]/g, vis=(s)=>String(s==null?'':s).replace(/ /g,'⟨A⟩').replace(/​/g,'⟨B⟩');
// 화면에 그려진 요소의 글 조각 [글, i?, b?] (막음 글자는 빼고 · 빈 조각 뺌)
const segs=(id)=>{const r=document.querySelector('#host .rs-el[data-id="'+id+'"]'); if(!r) return null; const w=document.createTreeWalker(r,4), o=[]; let n; while((n=w.nextNode())){const t=n.data.replace(ZW,''); if(!t.trim()) continue; const cs=getComputedStyle(n.parentElement); o.push([t,cs.fontStyle==='italic'?'i':'',+cs.fontWeight>=600?'b':'']);} return o;};
const shown=(id)=>(segs(id)||[]).map(x=>x[0]).join('');
const itals=(id)=>(segs(id)||[]).filter(x=>x[1]).map(x=>x[0].trim());
const pairs=(t)=>NexaText.fromPairs(Render.runs(t)).map(r=>[r.t,r.b?'b':'',r.i?'i':'']);
const saved=async(id,f)=>{let t;await until(async()=>{t=await txt(id);return f(t);},6000);return t;};
"""

STEPS = [
    ("① 글 편집에서 'a *b* c' 를 쳐 저장 → 덱 글은 막힌 글(별 뒤 U+200A · 풀면 'a *b* c') · 표기를 풀어도 기울임 없음 · 화면 기울임 없음 · 보이는 글 'a *b* c'",
     r"""const ed=await open('e1'); pick(ed,0,0,2); bi(ed,'insertText','a *b* c'); await tick(150); await close(ed);
const t=await saved('e1',(x)=>x&&x!=='시작'); await until(()=>shown('e1')==='a *b* c',5000);
const ok=t.replace(ZW,'')==='a *b* c'&&t!=='a *b* c'&&!pairs(t).some(p=>p[2])&&itals('e1').length===0&&shown('e1')==='a *b* c';
return ok||J({t:vis(t),pairs:pairs(t),segs:segs('e1')});"""),
    ("② 굵게 a 바로 뒤 기울임 b(ab 를 치고 a 는 Ctrl+B · b 는 Ctrl+I) → 덱 표기를 풀면 a 굵게 · b 기울임 둘 다 · 화면도 a 굵게 · b 기울임",
     r"""const ed=await open('e2'); pick(ed,0,0,2); bi(ed,'insertText','ab'); await tick(100); pick(ed,0,0,1); key(ed,'b'); await tick(100); pick(ed,0,1,2); key(ed,'i'); await tick(150); await close(ed);
const t=await saved('e2',(x)=>x&&x!=='시작'); await until(()=>itals('e2').includes('b'),5000);
const p=pairs(t), sg=segs('e2')||[];
const ok=J(p)===J([['a','b',''],['b','','i']])&&sg.some(x=>x[0]==='a'&&x[2]==='b'&&!x[1])&&sg.some(x=>x[0]==='b'&&x[1]==='i');
return ok||J({t:vis(t),p,sg});"""),
    ("③ '*강조*입니다' · '가*x*나' = 화면 기울임(한글이 붙어도 - 화면 기준 · PPTX 는 chk_mark183) · '[[빨강|글]]' = 글 그대로(한글 토큰은 표기 아님)",
     r"""const t=await txt('e3'); const it=itals('e3'), s=shown('e3'), p=pairs(t);
const ok=it.includes('강조')&&it.includes('x')&&s.includes('[[빨강|글]]')&&s.includes('강조입니다')&&s.includes('가x나')&&p.some(q=>q[0]==='강조'&&q[2]==='i');
return ok||J({it,s,p});"""),
    ("④ 막힌 글(별 뒤 U+200A · [[ 사이 U+200B)이 든 줄을 열면 편집 상자에 U+200A · U+200B 없음 · 보이는 글 '별 *표* [[x|y]]' · 손대지 않고 닫으면 덱 글 · 판 그대로(헛저장 없음)",
     r"""const d0=await deck(), t0=(d0.slides[0].elements.find(e=>e.id==='e4')||{}).text, v0=d0.version;
const ed=await open('e4'); await tick(200); const et=ed.textContent; await close(ed); await tick(1500);
const d1=await deck(), t1=(d1.slides[0].elements.find(e=>e.id==='e4')||{}).text;
const ok=!/[ ​]/.test(et)&&et==='별 *표* [[x|y]]'&&t1===t0&&d1.version===v0&&J(d1.slides)===J(d0.slides);
return ok||J({et:vis(et),t0:vis(t0),t1:vis(t1),v0,v1:d1.version});"""),
    ("⑤ '쪽 {page}' 줄 끝에 X 를 쳐 저장 → 덱 글 '쪽 {page}X'({page} 를 막지 않음) · 화면 '쪽 1X'(쪽 번호 자리 유지)",
     r"""const ed=await open('e5'); pick(ed,0,99,99); bi(ed,'insertText','X'); await tick(150); await close(ed);
const t=await saved('e5',(x)=>x&&x!=='쪽 {page}'); await until(()=>shown('e5')==='쪽 1X',5000);
const ok=t==='쪽 {page}X'&&shown('e5')==='쪽 1X';
return ok||J({t:vis(t),s:shown('e5')});"""),
    ("(끝) 저장이 끝날 때까지 기다림 - chk_mark183.py 가 이 덱을 PPTX 로 내보낸다",
     r"""const ok=await until(async()=>{const d=await deck(); const e=d.slides[0].elements; return e[0].text!=='시작'&&e[1].text!=='시작'&&e[4].text==='쪽 {page}X';},8000); return !!ok||'덱이 다 저장되지 않음';"""),
]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "표기 막음 183 시험 덱 만들기(zm83 - 글 상자 5개)", "js": MAKE}]},
    {"url": "/studio/#zm83/1", "wait": 2500, "steps": [{"name": n, "js": HELP + js, "timeout": 60000} for n, js in STEPS]},
]}
out = SC / "mark183_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
print("ok", out)
