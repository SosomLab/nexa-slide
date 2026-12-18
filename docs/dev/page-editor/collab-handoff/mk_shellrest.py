# PG-012 나머지(0.25.244 · 개발 cc66227 .pp · fc1ff10 .pseg · 77f98a7 .nx-tabs · 3a0ffad CSS 순서 · 1280529 페이지 도구줄 .ib) → studio/tests/scenarios/shellrest_test.json
# 세 화면(슬라이드 · 페이지 · 시트)의 계산 스타일을 모아 localStorage 'zsr' 에 두고 마지막 화면에서 비교한다.
# 화면에 없는 꼴(.pp · .pseg · 변경 칩)은 옆 패널 안에 잠깐 만든 요소로 잰다(공용 규칙이 실제로 이기는지 - 화면 <style> 과 nexa-side.css 순서 포함).
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "shellrest_test.json"

H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const TP=['height','padding-top','padding-right','padding-bottom','padding-left','background-color','color','font-weight','font-size','border-top-width','border-radius'];
const ST=(e,ps)=>{ if(!e) return null; const c=getComputedStyle(e); const o={}; for(const p of (ps||TP)) o[p]=c.getPropertyValue(p); return o; };
const SAVE=(k,v)=>{ const a=JSON.parse(localStorage.getItem('zsr')||'{}'); a[k]=v; localStorage.setItem('zsr',J(a)); };
const LOAD=()=>JSON.parse(localStorage.getItem('zsr')||'{}');
const DIFF=(a,b)=>{ if(!a||!b) return ['없음']; return Object.keys(a).filter(k=>a[k]!==b[k]).map(k=>k+':'+a[k]+'≠'+b[k]); };
const tmp=(html,host)=>{ const d=document.createElement('div'); d.style.cssText='position:fixed;left:0;top:0;width:360px;visibility:hidden;z-index:-1'; d.innerHTML=html; (host||document.body).appendChild(d); return d; };
const FORM=(host)=>{ const d=tmp('<div class="pp"><label>이름</label><input type="text"><label>색</label><input type="color"><div class="pseg"><button>가</button><button class="on">나</button></div></div><div class="chg-h"><span>x</span><button class="chip sm chg-tg">t</button></div><div class="chg-fold"><span class="hint">h</span><button class="chip sm">f</button></div>',host);
  const pp=d.querySelector('.pp'), bs=d.querySelectorAll('.pseg button'); const o={col0:getComputedStyle(pp).gridTemplateColumns.split(' ')[0], color:ST(d.querySelector('input[type=color]'),['width','height']).width, seg:ST(bs[0],['height','padding-top','padding-left','background-color','color','border-top-width','border-radius','font-weight']), segOn:ST(bs[1],['background-color','color']), tg:ST(d.querySelector('.chg-tg'),['padding-top','padding-left']), fold:ST(d.querySelector('.chg-fold .chip'),['padding-top','padding-left'])}; d.remove(); return o; };
"""

SL0 = H + "await until(()=>q('#right .tabs > button')&&window.NexaStudioLink,15000); await w(400); const TB=()=>qa('#right .tabs > button'); const S=window.NexaStudioLink.S;\n"
SL = [
    dict(name="  (준비) 비교 값 지움", js=H + "localStorage.removeItem('zsr'); return 'ok';", dump=True),
    dict(name="  (info) 슬라이드 탭 줄 · 고른 탭 · 안 고른 탭 · 배지", js=SL0 +
         "const row=q('#right .tabs'); const on=TB().find(b=>b.classList.contains('on')), off=TB().find(b=>!b.classList.contains('on')); const cnt=q('#reqCnt'); const d0=cnt.style.display; cnt.style.display=''; cnt.textContent='3'; const bd=ST(cnt,['background-color','color','font-size','font-weight','border-radius']); cnt.style.display=d0; cnt.textContent='';\n"
         "const v={row:ST(row,['gap','padding-top','padding-right','padding-bottom','padding-left','display']),on:ST(on),off:ST(off),badge:bd}; SAVE('slide',v); return J(v);", dump=True),
    dict(name="① 슬라이드 탭 = 공용 모양 - 높이 30 · padding 1px 4px · 바탕 rgb(236, 232, 232) · 고른 탭 rgb(31, 27, 27) + 700 · 줄 gap 3(0.26.0 댓글 탭 - 51a7632) · padding 10 10 6(71a26d4) · 배지 #BA1A1A 10.5px 700",
         js=SL0 + "const v=LOAD().slide; const ok=v.on.height==='30px'&&v.off.height==='30px'&&v.off['padding-top']==='1px'&&v.off['padding-left']==='4px'&&v.off['background-color']==='rgb(236, 232, 232)'&&v.on['background-color']==='rgb(31, 27, 27)'&&v.on['font-weight']==='700'&&v.row.gap==='3px'&&v.row['padding-top']==='10px'&&v.row['padding-right']==='10px'&&v.row['padding-bottom']==='6px'&&v.badge['background-color']==='rgb(186, 26, 26)'&&v.badge['font-size']==='10.5px'&&v.badge['font-weight']==='700'; return ok||J(v);"),
    dict(name="② 슬라이드 탭 전환 - 다섯(댓글 탭 · 0.26.0)을 차례로 누르면 그 탭만 .on · 그 패널만 보임 · 속성으로 돌아옴",
         js=SL0 + "const res=[]; for(const b of TB()){ b.click(); await w(250); const k=b.dataset.tab; const p=q('#tab-'+k); res.push([k,b.classList.contains('on'),TB().filter(x=>x.classList.contains('on')).length,!!p&&getComputedStyle(p).display!=='none']); } TB()[0].click(); await w(200);\n"
            "return res.length===5&&res.some(r=>r[0]==='cmts')&&res.every(r=>r[1]&&r[2]===1&&r[3])||J(res);"),
    dict(name="  (info) 슬라이드 서식 줄 단추(#ftb .ib) · 켠 상태 · 슬라이드 속성 폼(.pp) 임시 요소", js=SL0 +
         "const b=q('#ftb .ib')||q('header .ib'); const st=ST(b); b.classList.add('on'); const on=ST(b,['background-color','color']); b.classList.remove('on'); const f=FORM(q('#right')); const v={ib:st,ibOn:on,form:f}; SAVE('slideIb',v); return J(v);", dump=True),
]

PG0 = H + "await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('#sideTabs > button'),20000); await w(600); const TB=()=>qa('#sideTabs > button');\n"
PG = [
    dict(name="  (info) 페이지 탭 · 도구줄 단추 · 폼", js=PG0 +
         "const row=q('#sideTabs'); const on=TB().find(b=>b.classList.contains('on')), off=TB().find(b=>!b.classList.contains('on')); const tb=qa('#tools button.ib').filter(b=>b.getBoundingClientRect().width>0); const b=tb[0]; const ib=ST(b); b.classList.add('on'); const ibOn=ST(b,['background-color','color']); b.classList.remove('on');\n"
         "const v={row:ST(row,['gap','padding-top','padding-right','padding-bottom','padding-left','display']),on:ST(on),off:ST(off),nIb:qa('#tools button.ib').length,nVis:tb.length,nBtn:qa('#tools button.btn').length,ib,ibOn,toolsH:Math.round(q('#tools').getBoundingClientRect().height*10)/10,form:FORM(q('#side'))}; SAVE('page',v); return J(v);", dump=True),
    dict(name="③ 페이지 탭 = 슬라이드 탭과 계산 스타일이 같음(고른 탭 · 안 고른 탭 · 줄)",
         js=PG0 + "const a=LOAD(); const d=[...DIFF(a.slide.on,a.page.on),...DIFF(a.slide.off,a.page.off),...DIFF(a.slide.row,a.page.row)]; return d.length===0||J(d);"),
    dict(name="④ 페이지 .pp 첫 칸 76px · 색 칸 36px · .pseg 단추 공용 모양(테두리 0 · 바탕 rgb(236, 232, 232) · 고른 것 rgb(31, 27, 27) 흰 글자) · 변경 칩 padding 3px 10px",
         js=PG0 + "const f=LOAD().page.form; return f.col0==='76px'&&f.color==='36px'&&f.seg['border-top-width']==='0px'&&f.seg['background-color']==='rgb(236, 232, 232)'&&f.segOn['background-color']==='rgb(31, 27, 27)'&&f.segOn.color==='rgb(255, 255, 255)'&&f.tg['padding-top']==='3px'&&f.tg['padding-left']==='10px'&&f.fold['padding-top']==='3px'&&f.fold['padding-left']==='10px'||J(f);"),
    dict(name="⑤ 페이지 도구줄 단추 = 공용 .ib(.btn 없음 · 높이 30 · 테두리 0) · 켠 상태 = 슬라이드 서식 줄 .ib 켠 상태와 같은 색",
         js=PG0 + "const a=LOAD(), p=a.page, s=a.slideIb; const d=DIFF(s.ibOn,p.ibOn); return p.nIb>5&&p.nBtn===0&&p.ib.height==='30px'&&p.ib['border-top-width']==='0px'&&d.length===0||J({nIb:p.nIb,nVis:p.nVis,nBtn:p.nBtn,ib:p.ib,d,s:s.ibOn,pOn:p.ibOn});"),
    dict(name="  (info) 페이지 도구줄 - 기본 창 · 넘침 ⋯(.nx-more)으로 옮긴 항목 수 · 종이 위치", js=PG0 + "const T=q('#tools'), P=q('#tools .nx-morepop'); return J({iw:innerWidth,cw:T.clientWidth,sw:T.scrollWidth,h:T.getBoundingClientRect().height,inMore:P?P.children.length:-1,paperTop:Math.round(q('#paper').getBoundingClientRect().top)});", dump=True),
    dict(name="⑥ 페이지 도구줄 - 좁은 창(1000)에서 넘친 단추는 ⋯(.nx-more)으로 · 줄은 가로로 넘치지 않음 · 높이 48 그대로 · ⋯ 를 누르면 옮긴 단추가 .ib 모양으로 보임",
         cdp=[{"method": "Emulation.setDeviceMetricsOverride", "params": {"width": 1000, "height": 800, "deviceScaleFactor": 1, "mobile": False}, "wait": 700}],
         js=PG0 + "const T=q('#tools'), M=q('#tools .nx-more'), P=q('#tools .nx-morepop'); const mr=M&&M.getBoundingClientRect(); const n=P?P.children.length:0; M.click(); await w(300); const shown=P&&getComputedStyle(P).display!=='none'; const ib=P?[...P.querySelectorAll('button.ib')].length:0; document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); await w(200);\n"
            "return mr&&mr.width>0&&n>0&&T.scrollWidth<=T.clientWidth+1&&Math.abs(T.getBoundingClientRect().height-48)<=0.5&&shown&&ib>0&&P.querySelectorAll('button.btn').length===0||J({m:mr&&[mr.left,mr.width],n,sw:T.scrollWidth,cw:T.clientWidth,shown,ib});"),
    dict(name="  (정리) 창 크기 원래대로", cdp=[{"method": "Emulation.clearDeviceMetricsOverride", "params": {}, "wait": 600}], js="return 'ok';", dump=True),
]

SH0 = H + "await until(()=>q('#sideTabs > button')&&q('#side'),15000); await w(800); const TB=()=>qa('#sideTabs > button');\n"
SH = [
    dict(name="  (info) 시트 탭 · 폼", js=SH0 +
         "const row=q('#sideTabs'); const on=TB().find(b=>b.classList.contains('on')), off=TB().find(b=>!b.classList.contains('on')); const v={row:ST(row,['gap','padding-top','padding-right','padding-bottom','padding-left','display']),on:ST(on),off:ST(off),form:FORM(q('#side'))}; SAVE('sheet',v); return J(v);", dump=True),
    dict(name="⑦ 시트 탭 = 슬라이드 · 페이지 탭과 같음",
         js=SH0 + "const a=LOAD(); const d=[...DIFF(a.slide.on,a.sheet.on),...DIFF(a.slide.off,a.sheet.off),...DIFF(a.slide.row,a.sheet.row)]; return d.length===0||J(d);"),
    dict(name="⑧ 시트 폼 = 페이지 폼과 같음(.pp 76px · 색 칸 36px · .pseg · 고른 것 · 변경 칩 3px 10px)",
         js=SH0 + "const a=LOAD(); const f=a.sheet.form, g=a.page.form; const d=[...(f.col0!==g.col0?['col0:'+f.col0+'≠'+g.col0]:[]),...(f.color!==g.color?['color']:[]),...DIFF(g.seg,f.seg),...DIFF(g.segOn,f.segOn),...DIFF(g.tg,f.tg),...DIFF(g.fold,f.fold)]; return f.col0==='76px'&&d.length===0||J({d,f});"),
    dict(name="⑨ 시트 실제 속성 탭 - 셀을 고르고 속성 탭 → .pp 첫 칸 76px",
         js=SH0 + "q('#sideTabs [data-stab=props]').click(); await w(400); const pp=q('#side .pp'); const c=pp?getComputedStyle(pp).gridTemplateColumns.split(' ')[0]:null; q('#sideTabs [data-stab=reqs]').click(); await w(200); return c==='76px'||J({c,has:!!pp});"),
    dict(name="  (정리) 비교 값 지움", js=H + "localStorage.removeItem('zsr'); return 'ok';", dump=True),
]

doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 3000, "steps": SL},
    {"url": "/studio/page.html?deck=zzcmpage", "wait": 3000, "steps": PG},
    {"url": "/studio/sheet.html?deck=zzcmsheet", "wait": 3000, "steps": SH},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
