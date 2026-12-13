# slideface_ui_test.json 만들기(0.25.210 슬라이드 글꼴 이름 face) - python mk_slideface.py → studio/tests/scenarios/slideface_ui_test.json
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\Projects\kiros33\nexa-slide\.claude\worktrees\page-collab\studio\tests\scenarios\slideface_ui_test.json")
DECK = {"id": "zslface", "title": "글꼴 이름", "slides": [{"id": "s1", "elements": [
    {"id": "X", "type": "text", "x": 60, "y": 40, "w": 400, "h": 60, "text": "글 X", "size": 24},
    {"id": "X2", "type": "text", "x": 60, "y": 120, "w": 400, "h": 60, "text": "글 X2", "size": 24},
    {"id": "X3", "type": "text", "x": 60, "y": 200, "w": 400, "h": 60, "text": "글 X3", "size": 24, "font": "mono"},
    {"id": "T1", "type": "table", "x": 60, "y": 320, "w": 480, "h": 120, "rows": [["머리 1", "머리 2"], ["a", "b"]], "colW": [1, 1], "size": 16},
    {"id": "T2", "type": "table-obj", "x": 640, "y": 320, "w": 400, "h": 120, "face": "Old Face", "cols": [{"w": 1}, {"w": 1}],
     "rows": [{"h": 60, "header": True, "cells": ["항목", "내용"]}, {"h": 60, "cells": ["가", "나"]}], "style": {}},
    {"id": "B", "type": "bullets", "x": 640, "y": 40, "w": 400, "h": 200, "size": 20, "items": ["첫째", "둘째"]}]}]}

PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const KD=(key,o,t)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,...(o||{})});(t||document).dispatchEvent(ev);return ev;};
const S=window.NexaStudioLink.S; await until(()=>S.id==='zslface'&&S.deck&&S.deck.slides,10000);
if(S.id!=='zslface'){location.hash='#zslface/1';await until(()=>S.id==='zslface',10000);}
const els=()=>S.deck.slides[S.cur].elements||[]; const el=(id)=>els().find(x=>x.id===id); const E=(id)=>q('#host .rs-el[data-id="'+id+'"]');
const esc=async()=>{if(document.activeElement&&/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName))document.activeElement.blur();if(S.mode!=='edit'){KD('e');await w(150);}KD('Escape');await w(150);KD('Escape');await w(150);};
const down=async(id,o)=>{const e=E(id),r=e.getBoundingClientRect();e.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:r.left+6,clientY:r.top+6,...(o||{})}));window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true}));await w(300);};
const sels=()=>[S.sel,...(S.multi||[])].filter(Boolean);
const pick=async(id)=>{await esc();await down(id);return S.sel===id;};
const PD=(x,y,o)=>{const t=document.elementFromPoint(x,y)||document.body;t.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y,...(o||{})}));};
const PU=(x,y)=>window.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y}));
const pt=(id,fx,fy)=>{const b=E(id).getBoundingClientRect();return [b.left+b.width*fx,b.top+b.height*fy];};
const pickCell=async(id,fx,fy)=>{await esc();const b0=E(id).getBoundingClientRect();PD(b0.left+4,b0.top+4);PU(b0.left+4,b0.top+4);await w(250);if(S.sel!==id)return false;const [x1,y1]=pt(id,fx,fy);PD(x1,y1);await w(60);PU(x1,y1);await w(350);return !!(S.cell&&S.cell.id===id);};
const ROLES=['body','heading','mono'];
const fsel=(f)=>q('#ftb select[data-f="'+f+'"]'); const psel=()=>q('#tab-props select[data-fontpick]');
const names=(s)=>[...((s||{}).options||[])].filter(o=>o.value&&!o.disabled&&!ROLES.includes(o.value)).map(o=>o.value);
const choose=async(s,v)=>{if(!s)return false;s.value=v;s.dispatchEvent(new Event('change',{bubbles:true}));await w(450);return true;};
const undo=async()=>{KD('z',{ctrlKey:true,code:'KeyZ'});await w(450);};
await until(()=>Array.isArray(S.fontCat),8000);
const NM=()=>{const n=NexaFormat.fontNames(S.tokens,S.fontCat,'',[]);return [n[0],n[1]||n[0]];};  // 글꼴 고르기의 이름 목록과 같은 차례(고른 요소가 없어도)
const ffIs=(ff,n)=>String(ff).replace(/["']/g,'').startsWith(n+',');  // 브라우저는 한 단어 이름의 따옴표를 뗀다
"""

STEPS = [
    ("① 글 요소(X) 고름 → 서식 막대 글꼴 고르기 = 본문 · 제목 · 고정폭 → 구분(disabled) → 이름들(value 빈 것 없음) · 이름 고르면 X.face = 그 이름(font 그대로) · .rs-box fontFamily 가 '이름', … 로 시작",
     r"""const ok0=await pick('X'); const s=fsel('font'); if(!s) return 'no ftb font select'; const o=[...s.options];
const head=o.slice(0,3).map(x=>x.value), dis=o.findIndex(x=>x.disabled), nm=names(s), emp=o.filter(x=>x.value==='').length;
const [N1]=NM(); el('X').font='heading'; await choose(s,N1); const x=el('X'), ff=(E('X').querySelector('.rs-box')||{style:{}}).style.fontFamily||'';
const ok=ok0&&J(head)===J(ROLES)&&dis===3&&nm.length>=2&&emp===0&&x.face===N1&&x.font==='heading'&&ffIs(ff,N1);
return ok||J({ok0,head,dis,n:nm.length,emp,x,ff});"""),
    ("② 역할 '제목' 고르면 face 가 지워지고 font=heading · '본문' 이면 font 도 지워짐",
     r"""await pick('X'); await choose(fsel('font'),'heading'); const a=J(el('X')); const okA=!('face' in el('X'))&&el('X').font==='heading';
await choose(fsel('font'),'body'); const x=el('X'); const okB=!('face' in x)&&!('font' in x);
return (okA&&okB)||J({a,x});"""),
    ("③ 표 객체(T2) 고름(칸 안 고름) → 이름 고르면 style.face = 그 이름 · 요소의 face(Old Face) 는 지워짐",
     r"""const ok0=await pick('T2'); const noCell=!S.cell; const [N1]=NM(); await choose(fsel('font'),N1); const t=el('T2');
return (ok0&&noCell&&t.style&&t.style.face===N1&&!('face' in t))||J({ok0,noCell,t:{face:t.face,style:t.style}});"""),
    ("④ 표 칸 고름 → 서식 막대 칸 글꼴(cfont) 이름 → 그 칸 {v, face} · 옛 표(T1)는 표 객체로 바뀜 · 역할(고정폭) 고르면 칸 face 지워지고 font=mono",
     r"""const [N1,N2]=NM(); const c2=await pickCell('T2',0.25,0.75); const s2=fsel('cfont'); await choose(s2,N2); const t2=el('T2'), k2=t2.rows[1].cells[0];
const okA=c2&&!!s2&&k2&&typeof k2==='object'&&k2.v==='가'&&k2.face===N2;
const c1=await pickCell('T1',0.25,0.75); await choose(fsel('cfont'),N1); const t1=el('T1'), k1=t1.type==='table-obj'&&t1.rows[1].cells[0];
const okB=c1&&t1.type==='table-obj'&&k1&&k1.v==='a'&&k1.face===N1;
await choose(fsel('cfont'),'mono'); const k1b=el('T1').rows[1].cells[0]; const okC=k1b&&!('face' in k1b)&&k1b.font==='mono';
return (okA&&okB&&okC)||J({okA,c2,s2:!!s2,k2,okB,c1,t1type:t1.type,k1,okC,k1b});"""),
    ("⑤ 속성 패널 글꼴 고르기(data-fontpick) - X2 에 이름 → X2.face · X(face 없음) + X2 함께 고르면 첫 option '섞임'(disabled · 골라짐) + [data-mixed=\"face\"] · 이름 고르면 둘 다 그 이름",
     r"""const [N1,N2]=NM(); await pick('X2'); const p=psel(); if(!p) return 'no props fontpick'; await choose(p,N1); const okA=el('X2').face===N1;
await esc(); await down('X'); await down('X2',{ctrlKey:true}); const two=sels().length===2; const p2=psel(), f0=p2&&p2.options[0];
const mixed=!!f0&&f0.disabled&&f0.selected&&/섞임/.test(f0.textContent)&&!!q('#tab-props [data-mixed="face"]');
await choose(p2,N2); const okC=el('X').face===N2&&el('X2').face===N2;
return (okA&&two&&mixed&&okC)||J({okA,two,sels:sels(),f0:f0&&[f0.value,f0.disabled,f0.selected,f0.textContent],mx:!!q('#tab-props [data-mixed="face"]'),X:el('X'),X2:el('X2')});"""),
    ("⑥ 서식 복사 Ctrl+Shift+C/V - X2(이름) → X3 에 face 복사 · 이름 없는 X3 의 서식을 X 에 → X 의 face 지워짐",
     r"""const [N1]=NM(); await pick('X2'); await choose(fsel('font'),N1); await pick('X3'); await choose(fsel('font'),'mono');
await pick('X2'); KD('C',{ctrlKey:true,shiftKey:true,code:'KeyC'}); await w(250); await down('X3'); KD('V',{ctrlKey:true,shiftKey:true,code:'KeyV'}); await w(400); const a=J(el('X3')); const okA=el('X3').face===N1;
await esc(); await choose((await pick('X3'),fsel('font')),'mono'); const noFace=!('face' in el('X3'));
await pick('X3'); KD('C',{ctrlKey:true,shiftKey:true,code:'KeyC'}); await w(250); await down('X'); KD('V',{ctrlKey:true,shiftKey:true,code:'KeyV'}); await w(400); await esc();
const okB=noFace&&!('face' in el('X'))&&el('X').font==='mono';
return (okA&&okB)||J({a,noFace,X:el('X'),X3:el('X3')});"""),
    ("⑦ 각 변경이 Ctrl+Z 한 번에 되돌아감 - 서식 막대 이름 · 역할 · 표 객체 이름 · 칸 글꼴(옛 표 → 표 객체 포함) · 속성 패널 여러 개",
     r"""const [N1,N2]=NM(); const bad=[]; const one=async(tag,ids,act)=>{const b=J(ids.map(el));await act();const mid=J(ids.map(el));await undo();const a=J(ids.map(el));if(mid===b||a!==b)bad.push(tag+(mid===b?' 바뀌지 않음':' 안 돌아감'));};
await one('이름',['X'],async()=>{await pick('X');await choose(fsel('font'),N2);});
await one('역할',['X2'],async()=>{await pick('X2');await choose(fsel('font'),'heading');});
await one('표 객체',['T2'],async()=>{await pick('T2');await choose(fsel('font'),N2);});
await one('칸',['T2'],async()=>{await pickCell('T2',0.75,0.75);await choose(fsel('cfont'),N1);});
const p0=J(S.deck); await esc(); const B0=J(el('B')); await one('글머리',['B'],async()=>{await pick('B');await choose(fsel('font'),N1);});
await one('여러 개',['X','X2'],async()=>{await esc();await down('X');await down('X2',{ctrlKey:true});await choose(psel(),N1);});
await esc(); return !bad.length||J(bad);"""),
    ("⑧ 저장 - 서버 덱에 face 유지(X2 · T2 style · 칸) · PPTX 내보내기 한 장의 XML 에 X2 이름이 a:latin · a:ea · a:cs typeface 로",
     r"""const [N1]=NM(); await esc(); await until(()=>!S.dirty,8000); await w(900);
const d=await (await fetch('/api/deck/zslface',{cache:'no-store'})).json(); const g=(id)=>d.slides[0].elements.find(x=>x.id===id);
const okS=g('X2').face===N1&&g('T2').style.face===N1&&typeof g('T2').rows[1].cells[0]==='object'&&!!g('T2').rows[1].cells[0].face&&g('T1').type==='table-obj';
const r=await (await fetch('/api/export/zslface',{method:'POST'})).json(); if(!r.url) return 'export '+J(r);
const buf=await (await fetch(r.url,{cache:'no-store'})).arrayBuffer();
const zipRead=async(buf,name)=>{const u=new Uint8Array(buf),dv=new DataView(buf);let e=u.length-22;while(e>=0&&dv.getUint32(e,true)!==0x06054b50)e--;if(e<0)return null;let p=dv.getUint32(e+16,true);const n=dv.getUint16(e+10,true);
  for(let i=0;i<n;i++){const m=dv.getUint16(p+10,true),cs=dv.getUint32(p+20,true),fl=dv.getUint16(p+28,true),xl=dv.getUint16(p+30,true),cl=dv.getUint16(p+32,true),lo=dv.getUint32(p+42,true);const nm=new TextDecoder().decode(u.subarray(p+46,p+46+fl));
    if(nm===name){const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true),data=u.subarray(s0,s0+cs);if(m===0)return new TextDecoder().decode(data);return await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();}p+=46+fl+xl+cl;}return null;};
const xml=await zipRead(buf,'ppt/slides/slide1.xml')||''; const tri=['latin','ea','cs'].every(k=>xml.includes('<a:'+k+' typeface="'+N1+'"'));
return (okS&&tri)||J({okS,X2:g('X2'),T2s:g('T2').style,c:g('T2').rows[1].cells[0],T1:g('T1').type,url:r.url,n:xml.length,faces:[...new Set((xml.match(/typeface="[^"]*"/g)||[]))].slice(0,12)});"""),
]

REOPEN = ("⑧' 다시 열기 - 새로 연 편집기에서 X2 · T2 style · 칸 face 그대로 · 화면 X2 글꼴이 그 이름으로 시작",
          r"""const [N1]=NM(); const x2=el('X2'), t2=el('T2'), ff=(E('X2').querySelector('.rs-box')||{style:{}}).style.fontFamily||'';
return (x2.face===N1&&t2.style.face===N1&&!!t2.rows[1].cells[0].face&&ffIs(ff,N1))||J({x2,ts:t2.style,c:t2.rows[1].cells[0],ff});""")

make = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zslface',%s);
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zslface"]'),15000);
return (a===200&&!!ok)||JSON.stringify({a,ok:!!ok});""" % json.dumps(DECK, ensure_ascii=False)

doc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "글꼴 이름 시험 덱 만들기(zslface - X · X2 · X3 글 · T1 표 · T2 표 객체(face Old Face) · B 글머리)", "js": make}]},
    {"url": "/studio/#zslface/1", "wait": 2500, "steps": [{"name": n, "js": PRE + "\n" + js} for n, js in STEPS]},
    {"url": "/studio/?re=1#zslface/1", "wait": 2500, "steps": [{"name": REOPEN[0], "js": PRE + "\n" + REOPEN[1]}]},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
