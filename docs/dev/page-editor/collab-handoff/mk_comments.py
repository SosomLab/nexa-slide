# 댓글(MS 식 comments · 개발 feat/comments 387b1d9) 화면 시나리오 → studio/tests/scenarios/comments_{slide,page,sheet,misc}_test.json
# 세 화면 같은 순서: ① 탭 · 숫자 ② 달기(Ctrl+Alt+M · 오른쪽 클릭 · 더보기) ③ 답글 · 고치기 · 삭제 확인 · 해결 · 해결된 것 보기 · 화면 표지 · 이름
# ④ 표지 → 스레드 · 카드 → 그 자리 ⑤ 실행 취소 ⑥ 슬라이드 고유 ⑦ 페이지 고유 ⑧ 시트 고유 ⑨ 동시 저장 병합(API) ⑩ 내보내기 ⑪ 원장 ⑫ 좁은 탭 줄 ⑬ 영어
# 단계 이름에 '(info)' = 판정 없이 덤프. 실행: clipx_run.py comments_slide_test comments_page_test comments_sheet_test comments_misc_test (한 번에 하나씩)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"

# ---------------------------------------------------------------- 공용 도우미(단계마다 다시 선언 - 각 단계 js 는 따로 도는 함수)
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const PN='%PANEL%';
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})});(t||document.activeElement||document).dispatchEvent(ev);return ev;};
const altM=()=>KD('m',{ctrlKey:true,altKey:true,code:'KeyM'});
const cards=()=>qa(PN+' .nx-cmt-card[data-t]'); const card=(id)=>q(PN+' .nx-cmt-card[data-t="'+id+'"]');
const cb=(id,c)=>{const k=card(id); return k&&k.querySelector('[data-c="'+c+'"]');};
const draft=()=>q(PN+' .nx-cmt-card.new');
const setTa=(ta,v)=>{ta.focus(); ta.value=v; ta.dispatchEvent(new Event('input',{bubbles:true}));};
const post=async(t)=>{ if(!await until(()=>q(PN+' textarea[data-d="new"]'),3000)) return false; setTa(q(PN+' textarea[data-d="new"]'),t); q(PN+' [data-c="post"]').click(); await w(700); return true; };
const reply=async(id,t)=>{const ta=q(PN+' textarea[data-d="r:'+id+'"]'); if(!ta) return false; setTa(ta,t); cb(id,'reply').click(); await w(700); return true;};
const dlg=()=>q('.nx-dlg-back'); const dlgText=()=>(q('.nx-dlg-back .nx-dlg-text')||{}).textContent||'';
const dlgAns=async(ok,v)=>{ if(!await until(()=>dlg(),3000)) return false; const i=q('.nx-dlg-back .nx-dlg-in'); if(i&&v!=null){i.value=v; i.dispatchEvent(new Event('input',{bubbles:true}));} q('.nx-dlg-back [data-nx="'+(ok?'ok':'cancel')+'"]').click(); await w(600); return true; };
const menuL=()=>qa('.menu button').map(b=>b.textContent.trim());
const menuClick=async(l)=>{ const b=qa('.menu button').find(x=>x.textContent.includes(l)); if(!b) return false; b.click(); await w(500); return true; };
const menuEsc=async()=>{ if(q('.menu')){ KD('Escape',{},document.body); await w(200);} };
const toastT=()=>(q('#toast')||{}).textContent||'';
const marks=()=>qa('#cmtMarks .nx-cmt-mark');
const cnt=()=>{const c=q('#cmtCnt'); return c&&getComputedStyle(c).display!=='none'&&!c.hidden?c.textContent.trim():'';};
const byText=(L,t)=>(L||[]).find(x=>x.text===t)||null;
const CE=(type,dt,t)=>{const ev=new ClipboardEvent(type,{clipboardData:dt||new DataTransfer(),bubbles:true,cancelable:true});(t||document.activeElement||document.body).dispatchEvent(ev);return ev;};
const copyEv=async(type,t)=>{const dt=new DataTransfer();const ev=CE(type||'copy',dt,t);await w(300);return {p:dt.getData('text/plain'),h:dt.getData('text/html'),pd:ev.defaultPrevented};};
const zipHas=async(url,re)=>{const b=new Uint8Array(await (await fetch(url)).arrayBuffer()); const s=new TextDecoder('latin1').decode(b); return {n:b.length,hit:(s.match(re)||[]).slice(0,4)};};
const ledger=async(id)=>{const j=await (await fetch('/api/changes/'+id+'?limit=6')).json(); return (j.entries||[]).map(e=>J({kind:e.kind,origin:e.origin,items:e.items,fields:e.fields,summary:e.summary}).slice(0,600));};
const tabsFit=(sel)=>{const T=q(sel); const tr=T.getBoundingClientRect(); const bs=[...T.children].filter(b=>b.tagName==='BUTTON'); const out=bs.filter(b=>{const r=b.getBoundingClientRect(); return r.right>tr.right+1||r.left<tr.left-1||r.width<12||b.scrollWidth>b.clientWidth+1;}).map(b=>b.textContent.trim()); return {out,rows:[...new Set(bs.map(b=>Math.round(b.getBoundingClientRect().top)))].length,sw:T.scrollWidth,cw:T.clientWidth,w:Math.round(tr.width),labels:bs.map(b=>b.textContent.trim()),btn:bs.map(b=>{const r=b.getBoundingClientRect(), c=b.querySelector('.cnt'); return {t:b.textContent.trim(),w:Math.round(r.width),sw:b.scrollWidth,cnt:c?{id:c.id,txt:c.textContent,hidden:c.hidden,disp:getComputedStyle(c).display,inl:c.style.display}:null};})};};
const hangul=(root,skip)=>{const out=[]; const sk=new Set(skip||[]); const add=(s)=>{s=String(s||'').trim(); if(s&&/[가-힣]/.test(s)&&![...sk].some(x=>s.includes(x))) out.push(s);};
  for(const el of root.querySelectorAll('.nx-cmt-head,.nx-cmt-bar,.nx-cmt-where,.nx-cmt-acts,.nx-cmt-row,.nx-cmt-empty,.nx-cmt-lost-h,.nx-cmt-reply button,.nx-cmt-badge')){ for(const n of el.childNodes) if(n.nodeType===3) add(n.textContent); for(const c of el.querySelectorAll('button,label,b,span')) for(const n of c.childNodes) if(n.nodeType===3) add(n.textContent);}
  for(const el of root.querySelectorAll('[title],[placeholder]')){ add(el.getAttribute('title')); add(el.getAttribute('placeholder')); } return [...new Set(out)];};
"""

CLICK = lambda target_js, btn="left", dx=None, dy=None: (
    "const d=" + target_js + "; if(!d) return '[]'; const r=d.getBoundingClientRect(); const x=" + ("r.left+r.width/2" if dx is None else dx) + ", y=" + ("r.top+r.height/2" if dy is None else dy) + ";"
    " return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mouseMoved',x,y}},{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'" + btn + "',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'" + btn + "',clickCount:1},wait:450}]);")
KEY = lambda key, code, vk, mods=0: [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}},
                                     {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk, "modifiers": mods}, "wait": 500}]
TEXT = lambda t: [{"method": "Input.insertText", "params": {"text": t}, "wait": 500}]

# ---------------------------------------------------------------- 준비 - 덱 만들기(force PUT)
SLIDE = {"id": "zcmt", "title": "댓글 슬라이드", "slides": [
    {"id": "s1", "elements": [{"id": "t1", "type": "text", "x": 100, "y": 100, "w": 300, "h": 60, "text": "댓글 글 상자", "size": 24},
                              {"id": "r1", "type": "rect", "x": 500, "y": 300, "w": 200, "h": 120, "fill": "#CCCCCC"}]},
    {"id": "s2", "elements": [{"id": "t2", "type": "text", "x": 100, "y": 100, "w": 300, "h": 60, "text": "둘째 장", "size": 24}]}]}
PAGE_BLOCKS = [{"id": "b01", "type": "p", "runs": [{"t": "가나다 라마바 사아자"}]}, {"id": "b02", "type": "p", "runs": [{"t": "둘째 문단 글"}]},
               {"id": "b03", "type": "p", "runs": [{"t": "끝 문단 글"}]},
               {"id": "tt1", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [{"id": "c11", "blocks": [{"id": "q11", "type": "p", "runs": [{"t": "갑을"}]}]}, {"id": "c12", "blocks": [{"id": "q12", "type": "p", "runs": [{"t": "병정"}]}]}]}]},
               {"id": "b04", "type": "p", "runs": [{"t": "마지막 문단"}]}]
PAGE_OBJS = [{"id": "PB", "type": "shape", "shape": "rect", "anchor": "b01", "rel": "page", "x": 100, "y": 150, "w": 50, "h": 20, "line": {"c": "#333333", "w": 1}, "blocks": [{"id": "pq2", "type": "p", "runs": [{"t": "글상자 안"}]}]}]
SEED = {"id": "cs1", "author": "씨앗", "at": "2026-12-01T00:00:00Z", "text": "정렬 시험"}
SHEET = {"id": "zcmtsheet", "title": "댓글 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {
    "A1": "머리", "A2": {"v": 3, "cm": SEED}, "A3": 1, "A4": 2, "B2": {"v": "메모칸", "note": "원래 메모"}, "C3": "c", "D3": "d", "E3": "e"}}]}
TH = {"id": "c0", "author": "처음", "at": "2026-12-01T00:00:00Z", "text": "처음 스레드"}
MSLIDE = {"id": "zcmtm", "title": "병합 슬라이드", "slides": [{"id": "s1", "elements": [{"id": "t1", "type": "text", "x": 100, "y": 100, "w": 300, "h": 60, "text": "글"}], "comments": [dict(TH, anchor={"el": "t1", "x": 400, "y": 100})]}]}
MSHEET = {"id": "zcmtms", "title": "병합 시트", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "S", "cells": {"C3": {"v": "c", "cm": TH}}}]}

SETUP = (r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version;
const page={...tp,id:'zcmtpage',title:'댓글 페이지',blocks:%s,objects:%s}; delete page.comments;
const mpage={...tp,id:'zcmtmp',title:'병합 페이지',blocks:[{id:'b01',type:'p',runs:[{t:'하나 둘 셋 넷'}]}],objects:[]}; delete mpage.comments;
const st=[await put('zcmt',%s), await put('zcmtpage',page), await put('zcmtsheet',%s), await put('zcmtm',%s), await put('zcmtmp',mpage), await put('zcmtms',%s)];
sessionStorage.setItem('cmt_lang0', localStorage.getItem('nexa-lang')||'');
localStorage.setItem('nexa-author','시험자'); localStorage.removeItem('nexa-cmtResolved'); localStorage.removeItem('nexa-cmtMarks');
return st.every(x=>x===200)||JSON.stringify(st);""" % (json.dumps(PAGE_BLOCKS, ensure_ascii=False), json.dumps(PAGE_OBJS, ensure_ascii=False), json.dumps(SLIDE, ensure_ascii=False),
                                                      json.dumps(SHEET, ensure_ascii=False), json.dumps(MSLIDE, ensure_ascii=False), json.dumps(MSHEET, ensure_ascii=False)))
SETUP_PAGE = {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "댓글 시험 문서 만들기(zcmt · zcmtpage · zcmtsheet · 병합용 zcmtm · zcmtmp · zcmtms) · 작성자 = 시험자", "js": SETUP}]}

# ================================================================ 슬라이드
SL0 = H.replace("%PANEL%", "#tab-cmts") + r"""await until(()=>window.NexaStudioLink&&window.NexaComments&&q('#stage [data-id="t1"]')&&q('#tab-cmts .nx-cmt'),15000); await w(200);
const S=NexaStudioLink.S; const CM=()=>(S.deck.slides[S.cur].comments||[]); const T=(id)=>CM().find(t=>t.id===id)||null; const undo=async()=>{q('#undoBtn').click(); await w(500);};
const saved=async()=>{await until(()=>!S.dirty,10000); await w(300);};
"""
EL = lambda i: "document.querySelector('#stage [data-id=\"" + i + "\"]')"
STAGE_AT = lambda sx, sy: CLICK("document.querySelector('#stage')", "right", f"r.left+r.width*{sx}/1280", f"r.top+r.height*{sy}/720")
SL = [
    dict(name="①s 댓글 탭(.tabs [data-tab=cmts]) - 숫자 숨김 · 누르면 패널 · '댓글이 없습니다' 안내",
         js=SL0 + "const b=q('.tabs .chip[data-tab=\"cmts\"]'); if(!b) return 'no tab'; b.click(); await w(300); const p=q('#tab-cmts'); const on=getComputedStyle(p).display!=='none'; const empty=(q('#tab-cmts .nx-cmt-empty')||{}).textContent||''; return on&&cnt()===''&&/댓글이 없습니다/.test(empty)||J({on,cnt:cnt(),empty});"),
    dict(name="  (준비) 글 상자 t1 고르기(실제 클릭)", cdpJs=CLICK(EL("t1")), js=SL0 + "return S.sel==='t1'||J({sel:S.sel});"),
    dict(name="②s Ctrl+Alt+M → 새 댓글 칸(어디 = 글 상자) → 달기 → slide.comments 1 · anchor.el t1 · 작성자 시험자 · 탭 숫자 1 · 표지 1",
         js=SL0 + "altM(); await w(400); const d=draft(); const lab=d&&d.textContent.slice(0,40); await post('첫 댓글'); const t=byText(CM(),'첫 댓글'); window.__t1=t&&t.id; await w(300);\n"
            "return !!d&&t&&t.anchor&&t.anchor.el==='t1'&&t.author==='시험자'&&cnt()==='1'&&marks().length===1||J({d:!!d,lab,t,cnt:cnt(),marks:marks().length});"),
    dict(name="②s 도형 r1 오른쪽 클릭 → 메뉴 '새 댓글' → 달기 → anchor.el r1", cdpJs=CLICK(EL("r1"), "right"),
         js=SL0 + "await until(()=>q('.menu'),2000); const L=menuL(); const ok=await menuClick('새 댓글'); await post('도형 댓글'); const t=byText(CM(),'도형 댓글'); window.__t2=t&&t.id; return ok&&t&&t.anchor.el==='r1'||J({L,ok,t});"),
    dict(name="②s 빈 자리(1150,650) 오른쪽 클릭 → 메뉴 = '새 댓글' 하나 → 달기 → anchor {x≈1150,y≈650} 요소 없음", cdpJs=STAGE_AT(1150, 650),
         js=SL0 + "await until(()=>q('.menu'),2000); const L=menuL(); const ok=await menuClick('새 댓글'); await post('빈 자리 댓글'); const t=byText(CM(),'빈 자리 댓글'); window.__t3=t&&t.id; const a=t&&t.anchor||{};\n"
            "return ok&&L.length===1&&!a.el&&Math.abs(a.x-1150)<12&&Math.abs(a.y-650)<12||J({L,ok,a});"),
    dict(name="②s 고른 것 없이 더보기(#moreBtn) '새 댓글' → 달기 → 슬라이드 왼쪽 위 자리 · 탭 숫자 4",
         js=SL0 + "KD('Escape',{},document.body); await w(200); S.sel=null; q('#moreBtn').click(); await w(300); const L=menuL().filter(x=>/댓글/.test(x)); const ok=await menuClick('새 댓글'); await post('더보기 댓글'); const t=byText(CM(),'더보기 댓글'); window.__t4=t&&t.id;\n"
            "return ok&&t&&!t.anchor.el&&cnt()==='4'||J({L,ok,t,cnt:cnt()});"),
    dict(name="③s 답글 달기 → replies 1(작성자 시험자) · 카드에 답글 줄",
         js=SL0 + "const ok=await reply(window.__t1,'답글 하나'); const t=T(window.__t1); const rp=card(window.__t1)&&card(window.__t1).querySelectorAll('.nx-cmt-item.reply').length; return ok&&t.replies&&t.replies.length===1&&t.replies[0].author==='시험자'&&rp===1||J({ok,t,rp});"),
    dict(name="③s 내 글 고치기 → 저장 → 글 바뀜",
         js=SL0 + "const b=cb(window.__t1,'edit'); if(!b) return 'no edit'; b.click(); await w(300); const ta=q(PN+' textarea[data-d=\"e\"]'); if(!ta) return 'no edit box'; setTa(ta,'첫 댓글 고침'); q(PN+' [data-c=\"esave\"]').click(); await w(600); return T(window.__t1).text==='첫 댓글 고침'||J(T(window.__t1));"),
    dict(name="③s 이름 단추 → '다른이' → 남의 글에는 고치기 없음 · 삭제는 누구나(남의 스레드 첫 글 · 남의 답글 모두 '삭제') · 다시 '시험자'",
         js=SL0 + "q(PN+' [data-c=\"me\"]').click(); const d1=await dlgAns(true,'다른이'); await w(300); const nm=(q(PN+' [data-c=\"me\"]')||{}).textContent; const k=card(window.__t1); const ed=k?k.querySelectorAll('[data-c=\"edit\"]').length:-1; const rdel=k?k.querySelectorAll('.nx-cmt-item.reply [data-c=\"del\"]').length:-1; const tdel=k?k.querySelectorAll('.nx-cmt-item:not(.reply) [data-c=\"del\"]').length:-1;\n"
            "q(PN+' [data-c=\"me\"]').click(); await dlgAns(true,'시험자'); await w(300); const back=localStorage.getItem('nexa-author');\n"
            "window.__other={nm,ed,rdel,tdel,toast:toastT()}; return d1&&nm==='다른이'&&ed===0&&rdel===1&&tdel===1&&back==='시험자'||J({d1,nm,ed,rdel,tdel,back,toast:toastT()});"),
    dict(name="③s 답글 삭제 - 확인 창 '이 답글을 지울까요?' → 취소면 그대로 · 지우기면 사라짐",
         js=SL0 + "const del=()=>card(window.__t1).querySelector('.nx-cmt-item.reply [data-c=\"del\"]'); if(!del()) return 'no del'; del().click(); await until(()=>dlg(),3000); const tx=dlgText(); await dlgAns(false); const n1=(T(window.__t1).replies||[]).length;\n"
            "del().click(); await dlgAns(true); const n2=(T(window.__t1).replies||[]).length; return /이 답글을 지울까요/.test(tx)&&n1===1&&n2===0||J({tx,n1,n2});"),
    dict(name="③s 해결 → 목록 · 표지에서 숨김 · 숫자 3 → '해결된 댓글 보기' = 카드 .done · 표지 .done → 다시 열기",
         js=SL0 + "const id=window.__t2; const m0=marks().length; cb(id,'resolve').click(); await w(600); const r1=!!T(id).resolved, hid=!card(id), c1=cnt(), m1=marks().length; const sr=()=>q(PN+' input[data-c=\"showres\"]'); const lbl=sr().closest('label').textContent.trim();\n"
            "sr().click(); await w(400); const shown=!!card(id)&&card(id).classList.contains('done'), m2=marks().length, md=marks().some(m=>m.classList.contains('done'));\n"
            "const ro=cb(id,'reopen'); ro&&ro.click(); await w(600); const r2=!!T(id).resolved; sr().click(); await w(300);\n"
            "return r1&&hid&&c1==='3'&&m1===m0-1&&/1/.test(lbl)&&shown&&m2===m0&&md&&!r2||J({r1,hid,c1,m0,m1,lbl,shown,m2,md,r2});"),
    dict(name="③s 화면 표지 끔 → 표지 0 · localStorage nexa-cmtMarks=0 → 켬 → 다시 보임",
         js=SL0 + "const m=()=>q(PN+' input[data-c=\"marks\"]'); const m0=marks().length; m().click(); await w(300); const m1=marks().length, ls=localStorage.getItem('nexa-cmtMarks'); m().click(); await w(300); const m2=marks().length; return m0>0&&m1===0&&ls==='0'&&m2===m0||J({m0,m1,ls,m2});"),
    dict(name="④s 도형 댓글 표지를 실제로 누르면 → 그 카드 강조(.on)", cdpJs=CLICK("document.querySelector('#cmtMarks .nx-cmt-mark[data-t=\"'+window.__t2+'\"]')"),
         js=SL0 + "const k=card(window.__t2); return !!k&&k.classList.contains('on')||J({on:cards().filter(c=>c.classList.contains('on')).map(c=>c.dataset.t),t2:window.__t2,marks:marks().map(m=>m.dataset.t)});"),
    dict(name="④s 카드의 '어디' 단추(go) → 그 요소 고름(reveal)",
         js=SL0 + "KD('Escape',{},document.body); await w(200); const g=cb(window.__t1,'go'); if(!g) return 'no go'; g.click(); await w(400); return S.sel==='t1'||J({sel:S.sel});"),
    dict(name="④s 카드 본문(글)을 누르면 → 강조(.on) + 그 요소 고름(reveal · S.sel r1)",
         js=SL0 + "KD('Escape',{},document.body); await w(200); const tx=card(window.__t2).querySelector('.nx-cmt-text'); tx.click(); await w(400); const on=card(window.__t2).classList.contains('on'); return on&&S.sel==='r1'||J({on,sel:S.sel});"),
    dict(name="⑤s 실행 취소 한 단계 - 새 댓글 달기 → Ctrl+Z 단추 1회로 없어짐 · 해결 → 1회로 풀림",
         js=SL0 + "const n0=CM().length; altM(); await w(300); await post('취소할 댓글'); const n1=CM().length; await undo(); const n2=CM().length, gone=!byText(CM(),'취소할 댓글');\n"
            "cb(window.__t1,'resolve').click(); await w(500); const r1=!!T(window.__t1).resolved; await undo(); const r2=!!T(window.__t1).resolved;\n"
            "return n1===n0+1&&n2===n0&&gone&&r1&&!r2||J({n0,n1,n2,gone,r1,r2});"),
    dict(name="⑥s 요소 r1 지우기(Delete) → 그 댓글은 그 자리 좌표 {x,y}(요소 없음) · 표지 남음 · '슬라이드 위 자리' → 실행 취소로 요소 · 댓글 원래대로",
         cdpJs=CLICK(EL("r1")), cdp=KEY("Delete", "Delete", 46),
         js=SL0 + "const gone=!S.deck.slides[0].elements.some(e=>e.id==='r1'); const a=J(T(window.__t2)&&T(window.__t2).anchor); const mk=!!q('#cmtMarks .nx-cmt-mark[data-t=\"'+window.__t2+'\"]'); const lab=(cb(window.__t2,'go')||{}).textContent||''; const lost=!!q(PN+' .nx-cmt-lost');\n"
            "await undo(); const back=S.deck.slides[0].elements.some(e=>e.id==='r1'); const a2=J(T(window.__t2)&&T(window.__t2).anchor);\n"
            "return gone&&/\"x\":700/.test(a)&&/\"y\":300/.test(a)&&!/\"el\"/.test(a)&&mk&&/슬라이드 위 자리/.test(lab)&&!lost&&back&&/\"el\":\"r1\"/.test(a2)||J({gone,a,mk,lab,lost,back,a2});"),
    dict(name="⑪s 변경 원장(/api/changes/zcmt) - 댓글만 바뀐 저장이 '댓글' 종류로 보인다",
         js=SL0 + "await saved(); const L=await ledger('zcmt'); return L.some(x=>/댓글/.test(x))||J(L.slice(0,4));"),
    dict(name="⑩s PPTX 내보내기(POST /api/export/zcmt) → 파일에 ppt/comments/modernComment · authors 파트",
         js=SL0 + "await saved(); const r=await fetch('/api/export/zcmt',{method:'POST'}); const j=await r.json().catch(()=>null); if(!r.ok||!j||!j.url) return J({st:r.status,j}); const z=await zipHas(j.url,/ppt[/]comments[/]modernComment|ppt[/]authors[.]xml/g); return z.hit.length>=2||J({j,z});"),
    dict(name="⑫s 좁은 패널(240px) - 탭 5개 줄이 넘치지 않음(숫자 보임)",
         js=SL0 + "document.documentElement.style.setProperty('--rightW','240px'); await w(500); const f=tabsFit('#right .tabs'); document.documentElement.style.removeProperty('--rightW'); await w(300); return f.out.length===0&&f.sw<=f.cw+1&&(f.side==null||f.side<=250)||J(f);"),
    dict(name="⑥s 발표(F5 단추) - 발표 화면에 댓글 글 · 표지 없음 · Ctrl+Alt+M 무시 → Esc",
         js=SL0 + "q('#presentBtn').click(); await until(()=>q('#present.show'),3000); await w(500); const P=q('#present'); const txt=P.innerText; const mk=P.querySelectorAll('.nx-cmt-mark').length; altM(); await w(300); const dr=!!draft(); KD('Escape',{},document.body); await w(400); const closed=!q('#present.show');\n"
            "return !/첫 댓글|도형 댓글|🗨/.test(txt)&&mk===0&&!dr&&closed||J({txt:txt.slice(0,200),mk,dr,closed});"),
]
PRINT = [
    dict(name="⑥s 인쇄 화면(print.html?deck=zcmt) - 댓글 글 · 표지 · 🗨 없음",
         js="await new Promise(r=>setTimeout(r,1500)); const t=document.body.innerText; return !/첫 댓글|도형 댓글|빈 자리 댓글|🗨/.test(t)&&!document.querySelector('.nx-cmt-mark')||JSON.stringify({t:t.slice(0,300)});"),
]

# ================================================================ 페이지
PG0 = H.replace("%PANEL%", "#sp-cmts") + r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&window.NexaComments&&q('#sp-cmts .nx-cmt'),20000); await w(300);
const E=NexaPageEditor, S=E.S; const B=()=>S.deck.blocks; const blk=(id)=>B().find(b=>b.id===id); const CM=()=>S.deck.comments||[]; const T=(id)=>CM().find(t=>t.id===id)||null;
const cmRuns=(id)=>((blk(id)||{}).runs||[]).filter(r=>r.cm).map(r=>r.t+':'+r.cm);
const sel=async(id,a,f)=>{E.ed.focus(); E.ed.select({id,off:a},{id,off:f==null?a:f}); document.dispatchEvent(new Event('selectionchange')); await w(250);};
const undo=async(k)=>{for(let i=0;i<(k||1);i++){E.undo(); await w(400);}};
const css=()=>(q('#pg-cmt-css')||{}).textContent||'';
const rule=(id,v)=>css().split('}').some(r=>r.includes('"'+id+'"')&&r.includes(v));
const pasteBody=async(c)=>{const t=document.activeElement||document.body;const dt=new DataTransfer();if(c.p!=null)dt.setData('text/plain',c.p);if(c.h)dt.setData('text/html',c.h);const ev=CE('paste',dt,t);if(!ev.defaultPrevented){t.dispatchEvent(new InputEvent('beforeinput',{inputType:'insertFromPaste',dataTransfer:dt,bubbles:true,cancelable:true}));}await w(600);return ev.defaultPrevented;};
const saved=async()=>{await until(()=>!S.dirty,10000); await w(300);};
"""
PG = [
    dict(name="①p 댓글 탭(#sideTabs [data-stab=cmts]) - 숫자 숨김 · 누르면 패널 · '댓글이 없습니다'",
         js=PG0 + "const b=q('#sideTabs [data-stab=\"cmts\"]'); if(!b) return 'no tab'; b.click(); await w(300); const p=q('#sp-cmts'); const on=p.offsetParent!==null; const empty=(q('#sp-cmts .nx-cmt-empty')||{}).textContent||''; return on&&cnt()===''&&/댓글이 없습니다/.test(empty)||J({on,cnt:cnt(),empty});"),
    dict(name="②p b01 '가나다' 고르고 Ctrl+Alt+M → 달기 → doc.comments 1 · anchor {cm,block b01,quote} · 글 조각 cm · 보라 칠(--cmt-bg) · 표지 1 · 숫자 1",
         js=PG0 + "await sel('b01',0,3); altM(); await w(400); const d=!!draft(); await post('P1'); const t=byText(CM(),'P1'); window.__p1=t&&t.id; await w(400); const cr=cmRuns('b01');\n"
            "return d&&t&&t.anchor&&t.anchor.cm===t.id&&t.anchor.block==='b01'&&t.anchor.quote==='가나다'&&J(cr)===J(['가나다:'+t.id])&&rule(t.id,'var(--cmt-bg)')&&marks().length===1&&cnt()==='1'||J({d,t,cr,css:css().slice(0,300),m:marks().length,cnt:cnt()});"),
    dict(name="②p 커서만(b02 '둘째' 가운데) Ctrl+Alt+M → 그 낱말에 댓글",
         js=PG0 + "await sel('b02',1); altM(); await w(400); await post('P2'); const t=byText(CM(),'P2'); window.__p2=t&&t.id; const cr=cmRuns('b02'); return t&&J(cr)===J(['둘째:'+t.id])||J({t,cr});"),
    dict(name="②p 본문 오른쪽 클릭 = 브라우저 메뉴 그대로(preventDefault 아님 · 편집기 메뉴 없음)",
         js=PG0 + "const el=q('#ed [data-id=\"b01\"]'); const r=el.getBoundingClientRect(); const ev=new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+20,clientY:r.top+5,button:2}); el.dispatchEvent(ev); await w(300); const m=!!q('.menu'); await menuEsc(); return !ev.defaultPrevented&&!m||J({pd:ev.defaultPrevented,m});"),
    dict(name="②p b03 '끝' 고르고 더보기(#moreBtn) '새 댓글' → 달기",
         js=PG0 + "await sel('b03',0,1); q('#moreBtn').click(); await w(300); const L=menuL().filter(x=>/댓글/.test(x)); const ok=await menuClick('새 댓글'); await post('P3'); const t=byText(CM(),'P3'); window.__p3=t&&t.id; const cr=cmRuns('b03'); return ok&&t&&J(cr)===J(['끝:'+t.id])||J({L,ok,t,cr});"),
    dict(name="⑦p 겹친 댓글 - b01 [2,6] 에 P4 → 겹친 조각 cm = 두 id 정렬해 공백으로",
         js=PG0 + "await sel('b01',2,6); altM(); await w(400); await post('P4'); const t=byText(CM(),'P4'); window.__p4=t&&t.id; const cr=cmRuns('b01'); const both=[window.__p1,t&&t.id].sort().join(' ');\n"
            "return t&&cr.some(x=>x==='다:'+both)&&cr.some(x=>x.endsWith(':'+t.id))||J({cr,both});"),
    dict(name="⑦p 고른 스레드 진하게(--cmt-bg-on) · 해결된 것은 숨김 → '해결된 댓글 보기' 때 옅게(--cmt-bg-done) · 다시 열기",
         js=PG0 + "card(window.__p1).querySelector('.nx-cmt-text').click(); await w(400); const on=rule(window.__p1,'--cmt-bg-on'); const sp=q('#ed [data-cm~=\"'+window.__p1+'\"]'); const bgi=sp?getComputedStyle(sp).backgroundImage:'';\n"
            "cb(window.__p4,'resolve').click(); await w(500); const h1=!rule(window.__p4,'--cmt-bg'); const sr=()=>q(PN+' input[data-c=\"showres\"]'); sr().click(); await w(400); const d1=rule(window.__p4,'--cmt-bg-done');\n"
            "const ro=cb(window.__p4,'reopen'); ro&&ro.click(); await w(500); sr().click(); await w(300); const r2=!!T(window.__p4).resolved;\n"
            "return on&&/gradient/.test(bgi)&&h1&&d1&&!r2||J({on,bgi,h1,d1,r2,css:css().slice(0,500)});"),
    dict(name="⑦p 범위 끝에서 치면 밖(b02 '둘째|' 뒤 X - cm 없음)", pre=PG0 + "await sel('b02',2); return true;", cdp=TEXT("X"),
         js=PG0 + "const rs=(blk('b02').runs||[]); const x=rs.find(r=>r.t.includes('X')); window.__b02x=J(rs); return x&&!(x.cm||'').includes(window.__p2)&&cmRuns('b02').some(s=>s.startsWith('둘째:'))||J(rs);"),
    dict(name="⑦p 범위 가운데에서 치면 안(b02 '둘|째' 사이 Y - cm 안)", pre=PG0 + "await sel('b02',1); return true;", cdp=TEXT("Y"),
         js=PG0 + "const rs=(blk('b02').runs||[]); const y=rs.find(r=>r.t.includes('Y')); const ok=y&&(y.cm||'').includes(window.__p2); await undo(2); const back=cmRuns('b02'); return ok&&J(back)===J(['둘째:'+window.__p2])||J({rs,back});"),
    dict(name="④p P2 표지를 실제로 누르면 → 그 카드 강조(.on)", cdpJs=CLICK("document.querySelector('#cmtMarks .nx-cmt-mark[data-t=\"'+window.__p2+'\"]')"),
         js=PG0 + "const k=card(window.__p2); return !!k&&k.classList.contains('on')||J({on:cards().filter(c=>c.classList.contains('on')).map(c=>c.dataset.t),marks:marks().map(m=>m.dataset.t)});"),
    dict(name="④p 카드 '어디' 단추(go) → 그 범위를 고른다(reveal · b03 [0,1])",
         js=PG0 + "await sel('b04',0); cb(window.__p3,'go').click(); await w(800); const s=E.ed.selection&&E.ed.selection(); return s&&s.a.id==='b03'&&s.f.id==='b03'&&Math.min(s.a.off,s.f.off)===0&&Math.max(s.a.off,s.f.off)===1||J(s);"),
    dict(name="④p 카드 본문(글)을 누르면 → 강조(.on) + 그 범위를 고른다(reveal · P1 = b01 [0,3])",
         js=PG0 + "await sel('b04',0); card(window.__p1).querySelector('.nx-cmt-text').click(); await w(800); const on=card(window.__p1).classList.contains('on'); const s=E.ed.selection&&E.ed.selection(); return on&&s&&s.a.id==='b01'&&s.f.id==='b01'&&Math.min(s.a.off,s.f.off)===0&&Math.max(s.a.off,s.f.off)===3||J({on,s});"),
    dict(name="⑦p 댓글 글을 다 지우면(b03 '끝' Delete) → '위치 없음' 묶음 · go 꺼짐 → 실행 취소로 돌아옴", pre=PG0 + "await sel('b03',0,1); return true;", cdp=KEY("Delete", "Delete", 46),
         js=PG0 + "const cr=cmRuns('b03'); const L=q(PN+' .nx-cmt-lost'); const inL=!!(L&&L.querySelector('.nx-cmt-card[data-t=\"'+window.__p3+'\"]')); const g=L&&L.querySelector('.nx-cmt-card[data-t=\"'+window.__p3+'\"] [data-c=\"go\"]'); const lab=g?g.textContent:''; const dis=!!(g&&g.disabled);\n"
            "await undo(); const back=cmRuns('b03'); const L2=!!q(PN+' .nx-cmt-lost'); return cr.length===0&&inL&&dis&&/위치 없음/.test(lab)&&J(back)===J(['끝:'+window.__p3])&&!L2||J({cr,inL,dis,lab,back,L2,b03:blk('b03').runs});"),
    dict(name="⑦p 복사해 붙이면 댓글 표지는 따라가지 않는다(b01 [0,4] 복사 → b04 끝에 붙이기 → b04 cm 없음 · 스레드 수 그대로)",
         js=PG0 + "const n0=CM().length; await sel('b01',0,4); const c=await copyEv('copy'); const L=(blk('b04').runs||[]).map(r=>r.t).join('').length; await sel('b04',L); const pd=await pasteBody(c); const txt=(blk('b04').runs||[]).map(r=>r.t).join(''); const cr=cmRuns('b04'); const n1=CM().length; await undo();\n"
            "return /가나다/.test(txt)&&cr.length===0&&n1===n0||J({c:{p:c.p,h:(c.h||'').slice(0,120)},pd,txt,cr,n0,n1});"),
    dict(name="⑦p 잘라 붙이면 표지가 옮겨 간다(b02 '둘째' 잘라 → b04 끝 → b04 cm P2 · '위치 없음' 아님)",
         js=PG0 + "await sel('b02',0,2); const c=await copyEv('cut'); await w(300); const L=(blk('b04').runs||[]).map(r=>r.t).join('').length; await sel('b04',L); await pasteBody(c); const cr=cmRuns('b04'); const lost=!!q(PN+' .nx-cmt-lost'); const b02=cmRuns('b02'); await undo(2); const back=cmRuns('b02');\n"
            "return cr.some(x=>x.endsWith(':'+window.__p2))&&b02.length===0&&!lost&&J(back)===J(['둘째:'+window.__p2])||J({cut:c.p,cr,b02,lost,back});"),
    dict(name="⑤p 실행 취소 한 단계 - b04 '마지' 새 댓글 → E.undo 1회로 스레드 · 표지 없어짐",
         js=PG0 + "const n0=CM().length; await sel('b04',0,2); altM(); await w(400); await post('P되돌림'); const n1=CM().length, c1=cmRuns('b04'); await undo(); const n2=CM().length, c2=cmRuns('b04'); return n1===n0+1&&c1.length===1&&n2===n0&&c2.length===0||J({n0,n1,c1,n2,c2});"),
    dict(name="⑦p 인쇄 - @media print 에 #cmtMarks 숨김 · 칠 규칙은 @media screen · body.printing 이면 표지 숨김 · 칠 없음",
         js=PG0 + "const rules=[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules];}catch(e){return [];}}); const pr=rules.some(r=>r.media&&/print/.test(r.media.mediaText)&&/#cmtMarks/.test(r.cssText)); const scr=/^@media screen/.test(css());\n"
            "document.body.classList.add('printing'); await w(200); const md=getComputedStyle(q('#cmtMarks')).display; const sp=q('#ed [data-cm]'); const bg=sp?getComputedStyle(sp).backgroundImage:'-'; document.body.classList.remove('printing'); await w(200);\n"
            "return pr&&scr&&md==='none'&&bg==='none'||J({pr,scr,md,bg});"),
    dict(name="⑦p 표 칸(c11 '갑을')에 Ctrl+Alt+M → 칸 글 조각에 cm",
         js=PG0 + "await saved(); const td=q('#ed [data-id=\"c11\"]'); const host=(td&&td.querySelector('.pg-cell'))||td; if(!host) return 'no cell'; host.focus(); const pp=host.querySelector('[data-id=\"q11\"]')||host; const rg=document.createRange(); rg.selectNodeContents(pp); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange')); await w(400);\n"
            "altM(); await w(400); const d=!!draft(); const lab=d?draft().textContent.slice(0,40):''; await post('PT'); const t=byText(CM(),'PT'); window.__pt=t&&t.id; const cell=B().find(b=>b.id==='tt1').rows[0].cells[0]; const rs=J(cell.blocks[0].runs); await saved(); window.__ptL=(await ledger('zcmtpage'))[0]||'';\n"
            "return d&&t&&rs.includes(t.id)||J({d,lab,t,rs,toast:toastT()});"),
    dict(name="⑪p 표 칸에 댓글 단 저장의 원장 줄 - '댓글' 종류 · cm 표지만 바뀐 블록(tt1)을 '수정' 으로 세지 않음",
         js=PG0 + "const L=window.__ptL||''; return /댓글/.test(L)&&!/\"kind\":\"수정\"/.test(L)||L;"),
    dict(name="  (info) 표 칸 오른쪽 클릭 메뉴에 '새 댓글'",
         js=PG0 + "const td=q('#ed [data-id=\"c12\"]'); const r=td.getBoundingClientRect(); td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+10,clientY:r.top+8,button:2})); await w(300); const L=menuL().filter(x=>/댓글/.test(x)); await menuEsc(); return J(L);", dump=True),
    dict(name="⑦p 글 상자(PB '글상자 안')에 댓글 - 두 번 눌러 편집 → 글 고르고 Ctrl+Alt+M → 개체 blocks 에 cm",
         cdpJs="const d=document.querySelector('.pg-obj[data-id=\"PB\"]'); if(!d) return '[]'; const r=d.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2; return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:150},{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:2}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:2},wait:500}]);",
         js=PG0 + "const o=q('.pg-obj[data-id=\"PB\"]'); const ce=o&&(o.querySelector('[contenteditable=\"true\"]')||o.querySelector('.pg-obj-body')); if(!ce) return 'no editor'; const pp=ce.querySelector('[data-id=\"pq2\"]')||ce; ce.focus&&ce.focus(); const rg=document.createRange(); rg.selectNodeContents(pp); getSelection().removeAllRanges(); getSelection().addRange(rg); document.dispatchEvent(new Event('selectionchange')); await w(400);\n"
            "altM(); await w(400); const d=!!draft(); await post('PBOX'); const t=byText(CM(),'PBOX'); const ob=(S.deck.objects||[]).find(x=>x.id==='PB'); const rs=J(ob&&ob.blocks&&ob.blocks[0].runs); const lost=t&&!!(q(PN+' .nx-cmt-lost')&&q(PN+' .nx-cmt-lost').querySelector('[data-t=\"'+t.id+'\"]'));\n"
            "return d&&t&&rs.includes(t.id)&&!lost||J({d,t,rs,lost,ae:document.activeElement&&document.activeElement.className});"),
    dict(name="⑪p 변경 원장(/api/changes/zcmtpage) - 댓글 저장이 '댓글' 종류(날것 fields:[\"comments\"] 이면 실패)",
         js=PG0 + "await saved(); const L=await ledger('zcmtpage'); window.__pl=L.slice(0,2); return L.some(x=>/댓글/.test(x))&&!L.some(x=>/\"fields\":[[][^\\]]*\"comments\"/.test(x))||J(L.slice(0,4));"),
    dict(name="  (info) 페이지 원장 최근 두 줄(댓글이 어떻게 보이나)", js=PG0 + "return J(window.__pl||null).slice(0,1400);", dump=True),
    dict(name="⑩p DOCX 내보내기 → word/comments.xml · commentsExtended 파트",
         js=PG0 + "await saved(); const r=await fetch('/api/export/zcmtpage',{method:'POST'}); const j=await r.json().catch(()=>null); if(!r.ok||!j||!j.url) return J({st:r.status,j}); const z=await zipHas(j.url,/word[/]comments(Extended)?[.]xml/g); return z.hit.some(x=>x==='word/comments.xml')&&z.hit.some(x=>/Extended/.test(x))||J({j,z});"),
    dict(name="⑫p 좁은 패널(240px) - 탭 5개 줄이 넘치지 않음",
         js=PG0 + "const sd=q('#side'); const old=sd.style.width; document.documentElement.style.setProperty('--sideW','240px'); sd.style.setProperty('--sideW','240px'); await w(500); const f=tabsFit('#sideTabs'); f.side=Math.round(sd.getBoundingClientRect().width); document.documentElement.style.removeProperty('--sideW'); sd.style.removeProperty('--sideW'); await w(300); return f.out.length===0&&f.sw<=f.cw+1&&(f.side==null||f.side<=250)||J(f);"),
]

# ================================================================ 시트
SH0 = H.replace("%PANEL%", "#sp-cmts") + r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&NexaSheet.comments&&NexaSheet.comments()&&q('#sp-cmts .nx-cmt'),15000); await w(300);
const N=NexaSheet,X=N.x,S=N.S; const sh=()=>X.sheet(); const cm=(k)=>{const c=sh().cells[k]; return c&&typeof c==='object'?c.cm||null:null;}; const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const ED=()=>X.ED(); const focusG=async(r,c)=>{ED().focus();KD('Escape',{},ED());await w(100);X.selectCell(r,c);ED().focus();await w(200);};
const undo=async(k)=>{for(let i=0;i<(k||1);i++){const b=q('#undoBtn');if(b&&!b.disabled)b.click();await w(400);}};
const bef=(r,c)=>{const t=td(r,c); if(!t) return null; const s=getComputedStyle(t,'::before'); return {d:s.display,c:s.borderTopColor,w:s.borderTopWidth,cls:t.className};};
const pasteEv=async(c,t)=>{const dt=new DataTransfer();if(c.p!=null)dt.setData('text/plain',c.p);if(c.h)dt.setData('text/html',c.h);const ev=CE('paste',dt,t);await w(600);return ev.defaultPrevented;};
const saved=async()=>{await until(()=>!S.dirty,10000); await w(300);};
const PURPLE='rgb(124, 77, 219)';
"""
TD = lambda r, c: "document.querySelector('#grid td[data-r=\"" + str(r) + "\"][data-c=\"" + str(c) + "\"]')"
XS = [
    dict(name="①x 댓글 탭(#sideTabs [data-stab=cmts]) - 들어 있던 셀 댓글(A2) 1 → 숫자 1 · 누르면 패널에 'S!A2' 카드",
         js=SH0 + "const b=q('#sideTabs [data-stab=\"cmts\"]'); if(!b) return 'no tab'; b.click(); await w(300); const k=card('cs1'); const lab=k?(k.querySelector('[data-c=\"go\"]')||{}).textContent:''; return cnt()==='1'&&!!k&&/S!A2/.test(lab)||J({cnt:cnt(),lab,cards:cards().length});"),
    dict(name="②x C3 에서 Ctrl+Alt+M → 새 댓글(S!C3) → 셀 cm · td.cm · 보라 표지(--cmt) · 숫자 2",
         js=SH0 + "await focusG(2,2); altM(); await w(400); const d=draft(); const lab=d?d.textContent.slice(0,30):''; await post('S1'); const t=cm('C3'); window.__s1=t&&t.id; const b=bef(2,2);\n"
            "return /S!C3/.test(lab)&&t&&t.text==='S1'&&t.author==='시험자'&&/\\bcm\\b/.test(b.cls)&&b.c===PURPLE&&b.d!=='none'&&cnt()==='2'||J({lab,t,b,cnt:cnt()});"),
    dict(name="②x D3 칸 오른쪽 클릭 → 메뉴 '새 댓글' → 달기 → D3 cm", cdpJs=CLICK(TD(2, 3), "right"),
         js=SH0 + "await until(()=>q('.menu'),2000); const L=menuL().filter(x=>/댓글|메모/.test(x)); const ok=await menuClick('새 댓글'); await post('S2'); const t=cm('D3'); window.__s2=t&&t.id; return ok&&t&&t.text==='S2'||J({L,ok,t});"),
    dict(name="②x E3 에서 더보기(#moreBtn) '새 댓글' → E3 cm",
         js=SH0 + "await focusG(2,4); q('#moreBtn').click(); await w(300); const ok=await menuClick('새 댓글'); await post('S3'); const t=cm('E3'); window.__s3=t&&t.id; return ok&&t&&t.text==='S3'||J({ok,t});"),
    dict(name="②x 댓글 있는 칸(C3)에서 Ctrl+Alt+M → 새 스레드가 아니라 그 스레드 답글 칸으로(초점 r:<id>)",
         js=SH0 + "await focusG(2,2); const n0=cards().length; altM(); await w(500); const ae=document.activeElement&&document.activeElement.dataset?document.activeElement.dataset.d:''; return !draft()&&cards().length===n0&&ae==='r:'+window.__s1&&card(window.__s1).classList.contains('on')||J({dr:!!draft(),ae,n0,n1:cards().length});"),
    dict(name="⑧x 메모 칸(B2)에 Ctrl+Alt+M → 확인 '메모를 댓글로' → 취소면 그대로 · 바꾸기면 메모가 첫 글(note 없음) → 실행 취소 1회로 메모로",
         js=SH0 + "await focusG(1,1); altM(); await until(()=>dlg(),3000); const tx=dlgText(); await dlgAns(false); const c0=J(sh().cells.B2);\n"
            "await focusG(1,1); altM(); await dlgAns(true); await w(400); const c1=sh().cells.B2; const t=c1&&c1.cm; await undo(); const c2=sh().cells.B2;\n"
            "return /메모를 댓글로/.test(tx)&&/원래 메모/.test(c0)&&t&&t.text==='원래 메모'&&!c1.note&&c2&&c2.note==='원래 메모'&&!c2.cm||J({tx,c0,c1,c2});"),
    dict(name="⑧x 댓글 칸(C3)에서 Shift+F2 → 메모 창 대신 안내 토스트 · 메모 안 생김",
         js=SH0 + "await focusG(2,2); KD('F2',{shiftKey:true,code:'F2'},ED()); await w(500); const tt=toastT(); const d=!!dlg(); if(d) await dlgAns(false); const n=(sh().cells.C3||{}).note; return /댓글이 있습니다/.test(tt)&&!d&&!n||J({tt,d,n});"),
    dict(name="③x 답글 · 고치기 · 해결(td.cmd · 표지 숨김) → 해결된 것 보기(표지 보임) → 다시 열기",
         js=SH0 + "const id=window.__s1; await reply(id,'S1 답글'); const rp=(cm('C3').replies||[]).length; cb(id,'edit').click(); await w(300); setTa(q(PN+' textarea[data-d=\"e\"]'),'S1 고침'); q(PN+' [data-c=\"esave\"]').click(); await w(500); const tx=cm('C3').text;\n"
            "cb(id,'resolve').click(); await w(600); const r1=!!cm('C3').resolved, b1=bef(2,2); const sr=()=>q(PN+' input[data-c=\"showres\"]'); sr().click(); await w(400); const b2=bef(2,2); const ro=cb(id,'reopen'); ro&&ro.click(); await w(500); sr().click(); await w(300); const r2=!!cm('C3').resolved;\n"
            "return rp===1&&tx==='S1 고침'&&r1&&/cmd/.test(b1.cls)&&b1.d==='none'&&b2.d!=='none'&&!r2||J({rp,tx,r1,b1,b2,r2});"),
    dict(name="③x 화면 표지 끔 → body.cmtOff · 칸 표지 숨김 → 켬",
         js=SH0 + "const m=()=>q(PN+' input[data-c=\"marks\"]'); m().click(); await w(300); const off=document.body.classList.contains('cmtOff'), b1=bef(2,2); m().click(); await w(300); const b2=bef(2,2); return off&&b1.d==='none'&&b2.d!=='none'||J({off,b1,b2});"),
    dict(name="④x 칸 오른쪽 위 모서리(표지)를 실제로 누르면 → 그 칸 고름 · 그 스레드 강조",
         pre=SH0 + "await focusG(0,0); return true;", cdpJs=CLICK(TD(2, 3), "left", "r.right-4", "r.top+4"),
         js=SH0 + "const k=card(window.__s2); return S.cur.r===2&&S.cur.c===3&&!!k&&k.classList.contains('on')||J({cur:S.cur,on:cards().filter(c=>c.classList.contains('on')).map(c=>c.dataset.t),s2:window.__s2});"),
    dict(name="④x 카드 '어디' 단추(go) → 그 칸 고름(reveal)",
         js=SH0 + "await focusG(0,0); cb(window.__s3,'go').click(); await w(400); return S.cur.r===2&&S.cur.c===4||J(S.cur);"),
    dict(name="④x 카드 본문(글)을 누르면 → 강조(.on) + 그 칸 고름(reveal · S2 = D3)",
         js=SH0 + "await focusG(0,0); card(window.__s2).querySelector('.nx-cmt-text').click(); await w(500); const on=card(window.__s2).classList.contains('on'); return on&&S.cur.r===2&&S.cur.c===3||J({on,cur:S.cur});"),
    dict(name="⑤x 실행 취소 한 단계 - F6 새 댓글 → 되돌리기 1회로 없어짐",
         js=SH0 + "await focusG(5,5); altM(); await w(300); await post('임시'); const a=!!cm('F6'); await undo(); return a&&!cm('F6')||J({a,f6:sh().cells.F6});"),
    dict(name="⑧x 복사(C3) → C7 붙이기 = 값만(댓글 복제 안 함) · 잘라(D3) → D8 붙이기 = 댓글 이동 → 실행 취소",
         js=SH0 + "await focusG(2,2); const c=await copyEv('copy',ED()); await focusG(6,2); await pasteEv(c,ED()); const v7=J(sh().cells.C7), a3=!!cm('C3');\n"
            "await focusG(2,3); const k=await copyEv('cut',ED()); await focusG(7,3); await pasteEv(k,ED()); await w(300); const d8=cm('D8'), d3=cm('D3'); await undo(2); const back=cm('D3'), c7=sh().cells.C7;\n"
            "return /\"?c\"?/.test(v7)&&!/cm/.test(v7)&&a3&&d8&&d8.id===window.__s2&&!d3&&back&&back.id===window.__s2&&!c7||J({v7,a3,d8,d3,back,c7});"),
    dict(name="⑧x 행 삽입(3행 위) → 댓글이 C4 로 따라감 → 실행 취소",
         js=SH0 + "X.selectCell(2,0); X.shiftAxis('r',2,1); await w(500); const a=cm('C4'), b=cm('C3'); await undo(); const c=cm('C3'); return a&&a.id===window.__s1&&!b&&c&&c.id===window.__s1||J({a,b,c});"),
    dict(name="⑧x 정렬(A2:A4 오름차순) → 값 3 의 댓글(cs1)이 A4 로 따라감 → 실행 취소",
         js=SH0 + "X.selectRange({r1:1,c1:0,r2:3,c2:0}); await w(200); NexaSheetX.sortRange(false,false); await w(500); const v=['A2','A3','A4'].map(k=>{const x=sh().cells[k]; return x&&typeof x==='object'?x.v:x;}); const a4=cm('A4'); await undo(); const a2=cm('A2');\n"
            "return J(v)==='[1,2,3]'&&a4&&a4.id==='cs1'&&a2&&a2.id==='cs1'||J({v,a4,a2});"),
    dict(name="⑧x 탭 복제(탭 오른쪽 클릭 '복제') → 새 탭의 스레드 id 는 새로(원본과 다름) → 실행 취소",
         js=SH0 + "const tb=q('#tabs [data-ti=\"0\"]'); const r=tb.getBoundingClientRect(); tb.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:r.left+5,clientY:r.top+5,button:2})); await w(300); const ok=await menuClick('복제'); await w(400);\n"
            "const ss=S.deck.sheets; const ids=(s)=>Object.values(s.cells||{}).map(c=>c&&c.cm&&c.cm.id).filter(Boolean).sort(); const a=ss[0]&&ids(ss[0]), b=ss[1]&&ids(ss[1]); const pn=cards().length; await undo(); const n=S.deck.sheets.length;\n"
            "return ok&&ss.length===2&&a.length===b.length&&a.length>0&&!a.some(x=>b.includes(x))&&n===1||J({ok,a,b,pn,n});"),
    dict(name="⑧x 틀 고정(B4) - 고정 칸(A2 · C3)에도 보라 표지 → 실행 취소",
         js=SH0 + "X.mutate(()=>{sh().freeze='B4';}); await w(500); const a=bef(1,0), c=bef(2,2); await undo(); return /\\bcm\\b/.test(a.cls)&&/fz/.test(a.cls)&&a.d!=='none'&&a.c===PURPLE&&c.d!=='none'||J({a,c,fz:sh().freeze});"),
    dict(name="⑧x 확대 200% - 표지 보임 · 모서리 안쪽 18px 지점을 눌러도 스레드로(12px×배율)",
         pre=SH0 + "N.setZoom(2); await w(600); await focusG(0,0); X.scrollIntoView&&X.scrollIntoView(2,4); await w(300); return true;", cdpJs=CLICK(TD(2, 4), "left", "r.right-18", "r.top+6"),
         js=SH0 + "const b=bef(2,4); const k=card(window.__s3); const on=!!k&&k.classList.contains('on'); const cur=J(S.cur); N.setZoom(1); await w(400); return b&&b.d!=='none'&&on&&cur==='{\"r\":2,\"c\":4}'||J({b,on,cur,z:N.zoom()});"),
    dict(name="⑪x 변경 원장(/api/changes/zcmtsheet) - '댓글' 종류",
         js=SH0 + "await saved(); const L=await ledger('zcmtsheet'); return L.some(x=>/댓글/.test(x))||J(L.slice(0,4));"),
    dict(name="⑩x XLSX 내보내기 → xl/threadedComments · xl/persons 파트",
         js=SH0 + "await saved(); const r=await fetch('/api/export/zcmtsheet',{method:'POST'}); const j=await r.json().catch(()=>null); if(!r.ok||!j||!j.url) return J({st:r.status,j}); const z=await zipHas(j.url,/xl[/]threadedComments[/]threadedComment[0-9]*[.]xml|xl[/]persons[/]person[.]xml/g); return z.hit.some(x=>/threaded/.test(x))&&z.hit.some(x=>/person/.test(x))||J({j,z});"),
    dict(name="⑫x 좁은 패널(240px) - 탭 5개 줄이 넘치지 않음",
         js=SH0 + "document.documentElement.style.setProperty('--sideW','240px'); await w(500); const f=tabsFit('#sideTabs'); f.side=Math.round(q('#side').getBoundingClientRect().width); document.documentElement.style.removeProperty('--sideW'); await w(300); return f.out.length===0&&f.sw<=f.cw+1&&(f.side==null||f.side<=250)||J(f);"),
]

# ================================================================ 동시 저장 병합(API) · 영어 화면
MG = H.replace("%PANEL%", "#x") + r"""const get=async(id)=>await (await fetch('/api/deck/'+id)).json();
const putm=async(id,d,base)=>{const r=await fetch('/api/deck/'+id+'?base='+encodeURIComponent(base)+'&merge=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:J(d)}); let j=null; try{j=await r.json();}catch(e){} return {st:r.status,merged:j&&j.merged,conf:j&&j.conflicts&&j.conflicts.length,err:j&&(j.error||j.reason)};};
const cl=(o)=>{const x=JSON.parse(J(o)); delete x.version; return x;};
const R=(id,t)=>({id,author:t,at:'2026-12-18T01:00:00Z',text:t+' 글'});
"""
MS = [
    dict(name="⑨ 슬라이드 두 창 동시(같은 기준판) - A 새 댓글 · B 새 댓글 둘 다 · 같은 스레드에 A 답글 · B 답글 둘 다",
         js=MG + "const d0=await get('zcmtm'); const v0=(await (await fetch('/api/version/zcmtm')).json()).deck; const A=cl(d0), B=cl(d0); A.slides[0].comments.push({...R('cA','갑'),anchor:{x:10,y:10}}); A.slides[0].comments[0].replies=[R('rA','갑')]; B.slides[0].comments.push({...R('cB','을'),anchor:{x:20,y:20}}); B.slides[0].comments[0].replies=[R('rB','을')];\n"
            "const a=await putm('zcmtm',A,v0), b=await putm('zcmtm',B,v0); const d1=await get('zcmtm'); const cs=d1.slides[0].comments||[]; const ids=cs.map(t=>t.id).sort(); const rs=((cs.find(t=>t.id==='c0')||{}).replies||[]).map(r=>r.id).sort();\n"
            "return J(ids)===J(['c0','cA','cB'])&&J(rs)===J(['rA','rB'])||J({a,b,ids,rs});"),
    dict(name="⑨ 시트 두 창 동시 - 같은 칸(C3) 스레드에 A · B 답글 둘 다 · 다른 칸(D3 · E3) 새 댓글 둘 다",
         js=MG + "const d0=await get('zcmtms'); const v0=(await (await fetch('/api/version/zcmtms')).json()).deck; const A=cl(d0), B=cl(d0); const ca=A.sheets[0].cells, cb2=B.sheets[0].cells; ca.C3.cm.replies=[R('rA','갑')]; cb2.C3.cm.replies=[R('rB','을')]; ca.D3={v:'d',cm:R('cA','갑')}; cb2.E3={v:'e',cm:R('cB','을')};\n"
            "const a=await putm('zcmtms',A,v0), b=await putm('zcmtms',B,v0); const d1=await get('zcmtms'); const c=d1.sheets[0].cells; const rs=((c.C3&&c.C3.cm&&c.C3.cm.replies)||[]).map(r=>r.id).sort();\n"
            "return J(rs)===J(['rA','rB'])&&c.D3&&c.D3.cm&&c.E3&&c.E3.cm||J({a,b,rs,D3:c.D3,E3:c.E3});"),
    dict(name="⑨ 페이지 두 창 동시 - 같은 문단(b01)의 다른 범위에 A · B 댓글 → 스레드 둘 다 남음(표지는 아래 info)",
         js=MG + "const d0=await get('zcmtmp'); const v0=(await (await fetch('/api/version/zcmtmp')).json()).deck; const A=cl(d0), B=cl(d0); A.blocks[0].runs=[{t:'하나',cm:'cA'},{t:' 둘 셋 넷'}]; A.comments=[{...R('cA','갑'),anchor:{cm:'cA',block:'b01',quote:'하나'}}]; B.blocks[0].runs=[{t:'하나 둘 '},{t:'셋',cm:'cB'},{t:' 넷'}]; B.comments=[{...R('cB','을'),anchor:{cm:'cB',block:'b01',quote:'셋'}}];\n"
            "const a=await putm('zcmtmp',A,v0), b=await putm('zcmtmp',B,v0); const d1=await get('zcmtmp'); window.__mp={a,b,runs:d1.blocks[0].runs}; const ids=(d1.comments||[]).map(t=>t.id).sort(); return J(ids)===J(['cA','cB'])||J({a,b,ids,runs:d1.blocks[0].runs});"),
    dict(name="  (info) 페이지 같은 문단 동시 댓글 병합 뒤 b01 글 조각(표지 둘 다 남았나 · 아니면 한쪽 '위치 없음')", js=MG + "return J(window.__mp||null);", dump=True),
]
EN_SKIP = ["시험자", "씨앗", "처음", "첫 댓글", "도형 댓글", "빈 자리 댓글", "더보기 댓글", "정렬 시험", "S1", "S2", "S3", "P1", "P2", "P3", "P4", "PT", "PBOX", "가나다", "둘째", "갑을", "글상자", "댓글 글 상자"]
EN = lambda pre, tab, more: (pre + "await w(800); const b=q('" + tab + "'); b&&b.click(); await w(500); const P=q(PN); const head=(P.querySelector('.nx-cmt-head')||{}).textContent||''; const bar=(P.querySelector('.nx-cmt-bar')||{}).textContent||''; const tabT=b?b.textContent.trim():'';"
                             " const left=hangul(P," + json.dumps(EN_SKIP, ensure_ascii=False) + ").concat(b&&/[가-힣]/.test(b.title)?['tab title: '+b.title]:[]);"
                             " q('" + more + "').click(); await w(300); const ml=menuL().filter(x=>/comment|댓글/i.test(x)); await menuEsc();"
                             " return /Comments/.test(tabT)&&/Comments/.test(head)&&/New comment/.test(head)&&/Show resolved/.test(bar)&&/Markers/.test(bar)&&ml.some(x=>/New comment/.test(x))&&left.length===0||J({tabT,head,bar,ml,left});")
# 페이지 · 시트 = 화면 번역은 범위 제한(PG-172 - 한국어 허용). 대신 그 화면이 쓰는 댓글 문구가 사전(I18N.t)으로 영어가 나오는지만 본다
CMT_STR = ["댓글", "새 댓글", "＋ 새 댓글", "답글", "✓ 해결", "해결됨", "다시 열기", "고치기", "삭제", "취소", "저장", "댓글 달기", "위치 없음", "이름 정하기",
           "해결된 댓글 보기", "화면 표지", "댓글이 없습니다", "해결되지 않은 댓글이 없습니다", "고른 곳에 ＋ 새 댓글 (Ctrl+Alt+M · 오른쪽 클릭 메뉴)",
           "댓글 (Ctrl+Enter = 달기 · Esc = 취소)", "답글 (Ctrl+Enter = 달기)", "내 글 고치기", "이 답글 지우기", "이 댓글과 답글 지우기", "그곳으로",
           "달린 곳이 사라졌습니다 - 필요 없으면 지우세요", "다시 열어 목록에 보이게", "해결 - 목록에서 숨긴다(해결된 댓글 보기로 다시 본다)",
           "고른 요소나 자리에 댓글 (Ctrl+Alt+M)", "해결한 댓글도 목록 · 화면에 보인다", "댓글이 달린 곳에 말풍선 표지를 보인다(발표 · 인쇄 · 내보내기에는 나오지 않는다)",
           "댓글에 보일 내 이름 바꾸기", "달린 요소 · 글 · 셀이 지워져 자리를 알 수 없는 댓글 - 읽고 지울 수 있다", "댓글을 달 곳을 고르세요",
           "댓글에 보일 이름 - 처음 한 번만 묻습니다(댓글 패널의 이름 단추로 바꿀 수 있습니다)", "댓글에 보일 이름", "이 답글을 지울까요?", "이 댓글을 지울까요?",
           "이 댓글과 답글 2개를 지울까요?", "다른 곳으로 옮겨 쓰던 새 댓글을 닫았습니다"]
PAGE_STR = ["문서", "문단"]
SHEET_STR = ["이 칸의 메모를 댓글로 바꿉니다 - 메모 글이 댓글의 첫 글이 되고 메모는 없어집니다(한 칸에 메모와 댓글을 함께 둘 수 없습니다)", "댓글로 바꾸기",
             "이 칸에는 댓글이 있습니다 - 메모와 댓글은 한 칸에 함께 둘 수 없습니다(댓글 탭에서 답글을 다세요)"]
ENDICT = lambda pre, tab, extra: (pre + "await w(800); if(!window.I18N||!I18N.t) return 'no I18N.t'; const b=q('" + tab + "'); const tt=b?b.title:''; const L=" + json.dumps(CMT_STR + extra, ensure_ascii=False) + ".concat(tt?[tt]:[]);"
                                  " const bad=L.filter(k=>{const v=I18N.t(k); return !v||v===k||/[가-힣]/.test(v);}); return {eff:I18N.effective&&I18N.effective()}.eff==='en'&&bad.length===0||J({eff:I18N.effective&&I18N.effective(),bad});")
ENS = [
    {"url": "/studio/?lang=en#zcmt/1", "wait": 3000, "steps": [dict(name="⑬s 영어 - 슬라이드 댓글 탭 · 패널 · 더보기 항목 · 남은 한글 문구 없음", js=EN(SL0, ".tabs .chip[data-tab=\"cmts\"]", "#moreBtn"))]},
    {"url": "/studio/page.html?deck=zcmtpage&lang=en", "wait": 3000, "steps": [dict(name="⑬p 영어 - 페이지 화면은 그대로(PG-172) · 페이지가 쓰는 댓글 문구(탭 title 포함)가 I18N.t 로 영어", js=ENDICT(PG0, "#sideTabs [data-stab=\"cmts\"]", PAGE_STR))]},
    {"url": "/studio/sheet.html?deck=zcmtsheet&lang=en", "wait": 3000, "steps": [dict(name="⑬x 영어 - 시트 화면은 그대로(PG-172) · 시트가 쓰는 댓글 문구(탭 title '(Excel 댓글로 내보낸다 …)' · 메모→댓글 확인 · Shift+F2 안내 포함)가 I18N.t 로 영어", js=ENDICT(SH0, "#sideTabs [data-stab=\"cmts\"]", SHEET_STR))]},
    {"url": "/studio/sheet.html?deck=zcmtsheet&lang=ko", "wait": 2500, "steps": [dict(name="  (정리) 한국어로 되돌림 · nexa-lang 원래 값", js="const o=sessionStorage.getItem('cmt_lang0')||''; if(o) localStorage.setItem('nexa-lang',o); else localStorage.removeItem('nexa-lang'); return JSON.stringify({lang:localStorage.getItem('nexa-lang'),ko:document.documentElement.lang});", dump=True)]},
]


def out(name, pages):
    p = SC / f"{name}.json"
    p.write_text(json.dumps({"base": "http://127.0.0.1:5667", "timeout": 600, "pages": pages}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return p, sum(len(x["steps"]) for x in pages)


for nm, pages in [
    ("comments_slide_test", [SETUP_PAGE, {"url": "/studio/#zcmt/1", "wait": 3000, "steps": SL}, {"url": "/studio/print.html?deck=zcmt", "wait": 3000, "steps": PRINT}]),
    ("comments_page_test", [SETUP_PAGE, {"url": "/studio/page.html?deck=zcmtpage", "wait": 3000, "steps": PG}]),
    ("comments_sheet_test", [SETUP_PAGE, {"url": "/studio/sheet.html?deck=zcmtsheet", "wait": 3000, "steps": XS}]),
    ("comments_misc_test", [SETUP_PAGE, {"url": "/studio/#tbltest/1", "wait": 2500, "steps": MS}] + ENS),
]:
    p, n = out(nm, pages)
    print("ok", p.name, n, "단계")
