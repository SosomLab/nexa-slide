"""reqtab_common_test.json 생성 - 0.25.206(fac47bf) 세 편집기 요청 탭 공통 구성. 실행: python mk_reqtab.py <worktree>"""
import json, sys

W = sys.argv[1]

PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
const cs=(el,ps)=>{if(!el)return null;const c=getComputedStyle(el);return Object.fromEntries(ps.map(p=>[p,c[p]]));};
const R=(el)=>el?el.getBoundingClientRect():null; const H=(el)=>el?Math.round(R(el).height):null;
const vis=(el)=>!!el&&R(el).width>0&&R(el).height>0;
// 세 화면이 같아야 하는 값(너비는 옆 칸 폭이 화면마다 달라 빼고 높이 · 글자 · 여백 · 테두리만)
const metrics=()=>({
  head: cs(q('h3.req-head'),['fontSize','fontWeight','paddingTop','paddingRight','paddingBottom','paddingLeft','marginTop','marginBottom']),
  compose: cs(q('.compose'),['paddingTop','paddingRight','paddingBottom','paddingLeft','borderBottomWidth','borderBottomStyle','borderBottomColor','rowGap','borderTopWidth','borderLeftWidth','borderRightWidth','boxShadow']),
  tgt: cs(q('.compose .tgt'),['fontSize','minHeight','color']),
  text: {...cs(q('#reqText'),['minHeight','fontSize','lineHeight','paddingTop','paddingRight','paddingBottom','paddingLeft','borderTopLeftRadius','borderTopWidth']), h:H(q('#reqText'))},
  att: {...cs(q('.compose .req-acts > .att-btn'),['fontSize','borderTopLeftRadius','paddingLeft','paddingRight']), h:H(q('.compose .req-acts > .att-btn'))},
  hold: {...cs(q('#reqHold'),['fontSize','fontWeight','borderTopLeftRadius','paddingLeft','paddingRight','backgroundColor','color']), h:H(q('#reqHold'))},
  send: {...cs(q('#reqSend'),['fontSize','fontWeight','borderTopLeftRadius','paddingLeft','paddingRight','backgroundColor','color']), h:H(q('#reqSend'))},
  filter: {...cs(q('#reqFilter'),['paddingTop','paddingLeft','paddingRight','display']), h:H(q('#reqFilter'))},
  more: q('#reqMore')?{...cs(q('#reqMore'),['fontSize','borderTopLeftRadius','paddingLeft']), h:H(q('#reqMore'))}:null,
  list: cs(q('#reqList'),['paddingTop','paddingRight','paddingBottom','paddingLeft','overflowY'])
});
// 한 화면 안의 배치 규칙(값 비교와 따로) - 첨부 왼쪽 끝 · 모아 두기 · 바로 보내기 오른쪽 끝 · 순서 · 높이 28 · 글자 12.5 · 입력 칸 72/13 · 목록 머리 40 · 더보기 28 오른쪽 끝 · 모아 두기만 강조색
const layout=()=>{
  const acts=R(q('.compose .row.req-acts')), att=R(q('.compose .req-acts > .att-btn')), hold=R(q('#reqHold')), send=R(q('#reqSend')), fl=R(q('#reqFilter')), more=q('#reqMore')&&vis(q('#reqMore'))?R(q('#reqMore')):null;
  const m=metrics(), bad=[];
  if(!acts||!att||!hold||!send) return {bad:['단추 줄 없음'],m};
  if(Math.abs(att.left-acts.left)>1.5) bad.push('첨부가 왼쪽 끝이 아님 '+(att.left-acts.left));
  if(!(att.right<=hold.left&&hold.right<=send.left)) bad.push('순서 첨부<모아 두기<바로 보내기 아님');
  if(Math.abs(send.right-acts.right)>1.5) bad.push('바로 보내기가 오른쪽 끝이 아님 '+(acts.right-send.right));
  if(Math.abs(hold.top-send.top)>1||Math.abs(att.top-hold.top)>1) bad.push('단추 셋이 한 줄이 아님');
  for(const k of ['att','hold','send']){ if(m[k].h!==28) bad.push(k+' 높이 '+m[k].h); if(m[k].fontSize!=='12.5px') bad.push(k+' 글자 '+m[k].fontSize); }
  if(!q('#reqHold').classList.contains('primary')||q('#reqSend').classList.contains('primary')) bad.push('주 단추(primary)가 모아 두기만이 아님');
  if(m.hold.backgroundColor===m.send.backgroundColor) bad.push('모아 두기 · 바로 보내기 색이 같음');
  if(m.text.minHeight!=='72px'||m.text.fontSize!=='13px') bad.push('입력 칸 '+m.text.minHeight+'/'+m.text.fontSize);
  if(m.filter.h!==40) bad.push('목록 머리 높이 '+m.filter.h);
  if(more){ if(m.more.h!==28) bad.push('더보기 높이 '+m.more.h); if(Math.abs((fl.right-parseFloat(m.filter.paddingRight))-more.right)>1.5) bad.push('더보기가 오른쪽 끝이 아님 '+(fl.right-parseFloat(m.filter.paddingRight)-more.right)); }
  if(m.list.overflowY!=='auto') bad.push('목록 overflow-y '+m.list.overflowY);
  return {bad,m,more:!!more};
};
const save=(k,v)=>localStorage.setItem('rqtab_'+k,J(v)); const load=(k)=>{try{return JSON.parse(localStorage.getItem('rqtab_'+k)||'null');}catch(e){return null;}};
"""


def step(name, body):
    return {"name": name, "js": PRE + "\n" + body}


MK = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zrqslide',{"id":"zrqslide","title":"요청 탭 공통(슬라이드)","slides":[{"id":"s1","elements":[{"id":"e1","type":"text","x":64,"y":64,"w":600,"h":64,"text":"첫 장","size":20}]},{"id":"s2","elements":[{"id":"e2","type":"text","x":64,"y":64,"w":600,"h":64,"text":"둘째 장","size":20}]}]});
const b=await put('zrqsheet',{"id":"zrqsheet","title":"요청 탭 공통(시트)","kind":"sheet","slides":[],"sheets":[{"id":"t01","name":"S","cells":{"A1":"가","B1":"나"}}]});
const tp=await (await fetch('/api/deck/zzcmpage')).json(); const pg={...tp,id:'zrqpage',title:'요청 탭 공통(페이지)',blocks:[{"id":"w01","type":"p","runs":[{"t":"첫 문단"}]}],objects:[]}; delete pg.version;
const c=await put('zrqpage',pg);
['slide','sheet','page'].forEach(k=>localStorage.removeItem('rqtab_'+k));
const ok=await until(async()=>document.querySelector('#deckTabs button[data-deck="zrqslide"]'),15000);
return (a===200&&b===200&&c===200&&!!ok)||J({a,b,c,ok:!!ok});"""

SLIDE_OPEN = r"""const S=window.NexaStudioLink.S; await until(()=>S.id==='zrqslide'&&S.deck&&S.deck.slides,15000);
q('[data-tab="reqs"]').click(); await w(400); const tab=q('#tab-reqs');
const L=layout(); save('slide',L.m);
const tc=cs(tab,['display','flexDirection','overflowY','overflow']);
const scrollers=[...tab.querySelectorAll('*')].filter(e=>e.id!=='reqText'&&e.id!=='reqList'&&['auto','scroll'].includes(getComputedStyle(e).overflowY)).map(e=>e.id||e.className);
const compBorder=L.m.compose.borderTopWidth==='0px'&&L.m.compose.borderLeftWidth==='0px'&&L.m.compose.borderRightWidth==='0px'&&L.m.compose.boxShadow==='none';
const t1=q('#reqTarget').textContent.trim();
const bad=[...L.bad]; if(tc.display!=='flex'||tc.flexDirection!=='column') bad.push('#tab-reqs 가 flex 세로 아님 '+J(tc)); if(tc.overflowY==='auto'||tc.overflowY==='scroll') bad.push('#tab-reqs 가 스크롤함');
if(scrollers.length) bad.push('목록 말고 스크롤하는 것 '+J(scrollers)); if(!compBorder) bad.push('입력 틀 카드 테두리 남음'); if(t1!=='슬라이드 1') bad.push('대상 '+t1);
if(q('#reqTitle').textContent.trim()!=='AI 요청') bad.push('제목 '+q('#reqTitle').textContent);
return !bad.length||J({bad,m:L.m,tc});"""

SLIDE_TARGET = r"""const S=window.NexaStudioLink.S; const KD=(key)=>document.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true}));
const t1=q('#reqTarget').textContent.trim(); const r2=q('#rail [data-i="1"]')||[...document.querySelectorAll('#rail .th, #rail .thumb')][1];
if(r2) r2.click(); else { document.activeElement&&document.activeElement.blur&&document.activeElement.blur(); KD('PageDown'); }
await until(()=>S.cur===1,4000); await w(300); const t2=q('#reqTarget').textContent.trim();
const r1=q('#rail [data-i="0"]')||[...document.querySelectorAll('#rail .th, #rail .thumb')][0]; if(r1) r1.click(); else { document.activeElement&&document.activeElement.blur&&document.activeElement.blur(); KD('PageUp'); } await until(()=>S.cur===0,4000); await w(300); const t3=q('#reqTarget').textContent.trim();
return (t1==='슬라이드 1'&&t2==='슬라이드 2'&&t3==='슬라이드 1')||J({t1,t2,t3,cur:S.cur,rail:!!r2});"""

SLIDE_ATTACH = r"""q('[data-tab="reqs"]').click(); await w(200);
const btn=q('#tab-reqs .compose [data-attach="tab"]'), f=q('#attFile'); if(!btn||!f) return J({btn:!!btn,f:!!f});
const cv=document.createElement('canvas'); cv.width=4; cv.height=4; const g=cv.getContext('2d'); g.fillStyle='#c33'; g.fillRect(0,0,4,4);
const blob=await new Promise(r=>cv.toBlob(r,'image/png'));
let picked=0; f.click=function(){picked++; const dt=new DataTransfer(); dt.items.add(new File([blob],'rqtab.png',{type:'image/png'})); this.files=dt.files; if(this.onchange) this.onchange(new Event('change'));};
const n0=(q('#reqAtt')||{children:[]}).children.length;
btn.click(); const ok=await until(()=>q('#reqAtt')&&q('#reqAtt').children.length>n0&&/rqtab|png|img/i.test(q('#reqAtt').innerHTML),8000);
const html=(q('#reqAtt')||{}).innerHTML||''; delete f.click;
const x=q('#reqAtt [data-attx], #reqAtt .x, #reqAtt button'); if(x) { x.click(); await w(300); }
return (picked===1&&!!ok)||J({picked,ok:!!ok,n0,html:html.slice(0,300)});"""

SLIDE_KEYS = r"""const S=window.NexaStudioLink.S; q('[data-tab="reqs"]').click(); await w(200);
const T='rqtab-'+String(Date.now()).slice(-6); const ta=q('#reqText'); const typ=(v)=>{ta.value=v; ta.dispatchEvent(new Event('input',{bubbles:true}));};
const RQ=(t)=>(S.reqs||[]).find(r=>r.text===t);
ta.focus(); typ(T+' 모음'); ta.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true})); const d1=await until(()=>RQ(T+' 모음')&&RQ(T+' 모음').status==='draft',5000);
typ(T+' 단추'); q('#reqHold').click(); const d2=await until(()=>RQ(T+' 단추')&&RQ(T+' 단추').status==='draft',5000);
const empty=ta.value==='';
return (!!d1&&!!d2&&empty)||J({d1:!!d1,d2:!!d2,empty,reqs:(S.reqs||[]).filter(r=>String(r.text).startsWith(T)).map(r=>[r.text,r.status])});"""

SHEET = r"""await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck,15000); const b=q('[data-stab="reqs"]'); if(b) b.click(); await w(400);
const L=layout(); save('sheet',L.m); const bad=[...L.bad]; if(q('#reqTitle')&&q('#reqTitle').textContent.trim()!=='AI 요청') bad.push('제목 '+q('#reqTitle').textContent);
return !bad.length||J({bad,m:L.m});"""

PAGE = r"""await until(()=>q('#sp-reqs')&&q('#reqText'),15000); const b=q('[data-stab="reqs"]'); if(b) b.click(); await w(400);
const L=layout(); save('page',L.m); return !L.bad.length||J({bad:L.bad,m:L.m});"""

CMP = r"""const s=load('slide'), t=load('sheet'), p=load('page'); if(!s||!t||!p) return J({slide:!!s,sheet:!!t,page:!!p});
const diff=[]; const walk=(a,b,c,path)=>{ if(a&&typeof a==='object'){ for(const k of new Set([...Object.keys(a||{}),...Object.keys(b||{}),...Object.keys(c||{})])) walk(a&&a[k],b&&b[k],c&&c[k],path+'.'+k); return; }
  if(!(a===b&&b===c)) diff.push(path+' 슬라이드='+a+' 시트='+b+' 페이지='+c); };
// 남긴 차이(단언에서 뺌): '전체' 체크 · 페이지 목록 머리 글 · 시트 추천 칩 - 재지 않는다. 더보기(#reqMore)는 셋 다 있을 때만 비교
const strip=(m)=>{const o=JSON.parse(J(m)); if(!(s.more&&t.more&&p.more)) delete o.more; return o;};
walk(strip(s),strip(t),strip(p),'');
return !diff.length||J(diff);"""

END_SLIDE = r"""const S=window.NexaStudioLink.S; const ok=await until(()=>!S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""
END_SHEET = r"""const ok=await until(()=>!(window.NexaSheet&&NexaSheet.S&&NexaSheet.S.dirty),15000); return ok?true:'dirty 가 풀리지 않음';"""

d = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [step("요청 탭 공통 시험 문서 만들기(zrqslide 슬라이드 2장 · zrqsheet 시트 · zrqpage 페이지)", MK)]},
    {"url": "/studio/#zrqslide/1", "wait": 2500, "steps": [
        step("S1 슬라이드 요청 탭 - 배치(첨부 왼쪽 끝 · 모아 두기 < 바로 보내기 오른쪽 끝 · 높이 28 · 글자 12.5 · 모아 두기만 강조색) · 입력 칸 72/13 · 목록 머리 40 · 더보기 28 오른쪽 끝 · #tab-reqs flex 세로 · 목록만 스크롤 · 입력 틀 카드 테두리 없음 · 대상 '슬라이드 1' · 제목 'AI 요청'", SLIDE_OPEN),
        step("S2 장을 바꾸면 대상 줄이 따라 바뀜(슬라이드 1 → 2 → 1)", SLIDE_TARGET),
        step("S3 ＋ 첨부(단추가 studio.js 끼워 넣기 → index.html 로 옮김 · 회귀 자리) → 파일 고르기(#attFile.click) 한 번 · 고른 그림이 #reqAtt 에 붙음", SLIDE_ATTACH),
        step("S4 Enter = 모아 두기(초안) · [모아 두기] 단추 = 초안 · 입력 칸 비움(바로 보내기 · Ctrl+Enter 는 slidereq_test 가 본다)", SLIDE_KEYS),
        step("(쪽 끝) 늦춰 저장이 끝날 때까지", END_SLIDE)]},
    {"url": "/studio/sheet.html?deck=zrqsheet", "wait": 2500, "steps": [
        step("T1 시트 요청 탭 - 같은 배치 규칙(S1 과 같은 단언) · 제목 'AI 요청' · 값 저장", SHEET),
        step("(쪽 끝) 늦춰 저장이 끝날 때까지", END_SHEET)]},
    {"url": "/studio/page.html?deck=zrqpage", "wait": 2500, "steps": [
        step("P1 페이지 요청 탭 - 같은 배치 규칙 · 값 저장", PAGE),
        step("C1 세 화면 값이 같다 - 제목 줄(글자 · 여백) · 입력 틀(여백 · 아래 선) · 대상 줄 · 입력 칸(min-height 72 · 13 · 여백 · 둥근 모서리) · 첨부 · 모아 두기 · 바로 보내기(높이 · 글자 · 색) · 목록 머리(높이 40) · 더보기 · 목록(여백 · overflow-y). 뺀 차이: 슬라이드 '전체' 체크 없음 · 페이지 목록 머리 글 · 시트 추천 칩", CMP)]},
]}
out = W + "/studio/tests/scenarios/reqtab_common_test.json"
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print(out)
