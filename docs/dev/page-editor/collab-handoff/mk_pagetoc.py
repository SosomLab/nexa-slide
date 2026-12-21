# 자동 목차(개발 feat/page-toc - 54c9749 모형·화면 · f574106 DOCX · 87363f7 쪽 번호 채움 · c13912a)
#   페이지 편집기 화면 시나리오 → studio/tests/scenarios/pagetoc_test.json
# ① 제목 1~4 가 섞인 3쪽 문서에 도구줄 [삽입](data-act=xref) › 목차 넣기 › '제목 1~3 (기본)'(84adbfb - 목차 단추를 [삽입] 메뉴로 합침) → 블록 {id,type:'toc'} · .pg-toc tr.pg-toc-item 의 data-bid · data-lv · 글 ·
#    쪽 번호 칸 글 = 그 제목 블록이 화면에서 놓인 쪽(#covers .pg-pagebox 자리로 대조) = 1 1 1 2 2 3 3
# ② 쪽 설정(data-act=setup) 쪽 번호 아래 가운데 · 꼴 I · 시작 3 → 목차 번호 III III III IV IV V V = 그 쪽 .pg-num 글
# ③ 제목 글 고치기(실제 입력 Input.insertText) · 본문 문단을 제목 2 로(#selStyle) → 항목 바로 바뀜(글 · 새 항목 · 번호)
# ④ 실제 Enter + 글 42번 → 제목 2 로 → 항목 50개 → 목차가 쪽을 넘어 행(항목) 단위로 나뉨(tr.pg-gaprow · 행이 쪽 경계에 걸치지 않음) · 제목 행 되풀이 없음(tr.pg-headrep 0) · 모든 번호 = 화면 쪽
# ⑤ 항목 실제 클릭 → 캐럿이 그 제목 문단 머리 · 고른 블록 없음 · 제목이 화면 안
# ⑥ 속성 패널(목차 고름 → [data-toc] · 칸 data-tocn - 84adbfb 에서 표의 data-pt · data-ptn 과 나눔) 수준 4 · 1 · 3 · 제목 글 '차례' → 블록 · 항목 · 머리 행 / 실제 Del → 목차 지워짐 / 실행 취소 → 되돌아옴(같은 id · 제목 '차례' · 항목 50)
# ⑦ 편집기 경로 내보내기(#btnExport → 'Word 문서 (.docx)' - NexaExport.run) → 요청 본문 {tocPages} = 화면 번호(50개) · document.xml PAGEREF 결과 = 화면 번호 ·
#    settings.xml 에 updateFields 없음 · TOC \o "1-3" · 다시 가져오기(POST /api/decks import) = toc 블록 하나(title '차례') · 결과 문단 없음 · 블록 차례 같음
# ⑧ 목차 없는 문서(실제 Del 로 지운 뒤)의 내보내기 요청 = 본문 없음 · 슬라이드(index.html) · 시트(sheet.html) 내보내기 요청도 본문 없음(공용 nexa-export.js) - 서버 응답은 모의
# ⑨ 정리 - zpagetoc 와 가져온 문서 지우기(휴지통) · /api/decks 목록 글에 없음
# 기대값 실측(2026-12-21 · 서버 · 브라우저 · Word 없이): page_doc.toc_entries · export_docx.build(toc_pages=) → import_docx.read(BytesIO) · node page-render.js(tocEntries · pageLabel · tocExportBody)
# 실행: clipx_run.py pagetoc_test   ·   생성: python mk_pagetoc.py [--out <json>]
import json
import sys
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
DECK = "zpagetoc"
TITLE = "목차 시험"
MANY = 42  # ④ 에서 더하는 제목 2 수(앞 8 + 42 = 50 항목)


# ---------------------------------------------------------------- 시험 문서(3쪽 - 쪽 나누기 둘)
def P_(i, t, **kw):
    return {"id": i, "type": "p", "runs": [{"t": t}] if t else [], **kw}


BLOCKS = [P_("a0", "목차 시험 문서", style="title"), P_("a1", "머리 문단 - 이 뒤에 목차를 넣는다"),
          P_("h1a", "1장 시작", style="h1"), P_("p1", "첫 장 본문"), P_("h2a", "1.1 둘째 수준", style="h2"), P_("h3a", "1.1.1 셋째 수준", style="h3"), P_("h4a", "1.1.1.1 넷째 수준", style="h4"),
          {"id": "br1", "type": "break", "kind": "page"},
          P_("h1b", "2장 가운데", style="h1"), P_("p2", "둘째 장 본문"), P_("h2b", "2.1 둘째 장 절", style="h2"),
          {"id": "br2", "type": "break", "kind": "page"},
          P_("h1c", "3장 끝", style="h1"), P_("h3b", "3.0.1 셋째 장 셋째 수준", style="h3"), P_("x3", "제목으로 바꿀 문단"), P_("z9", "끝 문단")]
ADD = [f"추가 제목 {k:02d}" for k in range(1, MANY + 1)]


def model(stage, toc_id="T"):
    """단계별 기대 문서(측정 입력 - 생성에는 안 쓴다). stage 1 = 목차 넣음 · 3 = 글 고침 · x3 제목 2 · 4 = 42 더함 · 6 = 제목 '차례'"""
    bs = json.loads(json.dumps(BLOCKS))
    i = [b["id"] for b in bs].index("a1")
    toc = {"id": toc_id, "type": "toc"}
    if stage >= 6:
        toc["title"] = "차례"
    bs[i + 1:i + 1] = [toc, {"id": "E", "type": "p", "runs": []}]
    if stage >= 3:
        for b in bs:
            if b["id"] == "h2a":
                b["runs"] = [{"t": "1.1 둘째 수준 고침"}]
            if b["id"] == "x3":
                b["style"] = "h2"
    if stage >= 4:
        bs += [P_(f"n{k:02d}", t, style="h2") for k, t in enumerate(ADD, 1)]
    return bs


# ---------------------------------------------------------------- 기대값(실측 - meas: page_doc.toc_entries = node NexaPage.tocEntries · node NexaPage.pageLabel)
EXP1 = [["h1a", 1, "1장 시작"], ["h2a", 2, "1.1 둘째 수준"], ["h3a", 3, "1.1.1 셋째 수준"], ["h1b", 1, "2장 가운데"], ["h2b", 2, "2.1 둘째 장 절"], ["h1c", 1, "3장 끝"], ["h3b", 3, "3.0.1 셋째 장 셋째 수준"]]
NO1 = ["1", "1", "1", "2", "2", "3", "3"]
NO2 = ["III", "III", "III", "IV", "IV", "V", "V"]  # pageLabel(3..5, 'upperRoman')
EXP3 = [["h1a", 1, "1장 시작"], ["h2a", 2, "1.1 둘째 수준 고침"], ["h3a", 3, "1.1.1 셋째 수준"], ["h1b", 1, "2장 가운데"], ["h2b", 2, "2.1 둘째 장 절"], ["h1c", 1, "3장 끝"],
        ["h3b", 3, "3.0.1 셋째 장 셋째 수준"], ["x3", 2, "제목으로 바꿀 문단"]]
NO3 = NO2 + ["V"]
EXP6_L4 = 51  # 수준 4 = 50 + h4a
EXP6_L1 = [["h1a", 1, "1장 시작"], ["h1b", 1, "2장 가운데"], ["h1c", 1, "3장 끝"]]
EXP7_SEQ_NOTE = "가져온 문서의 [종류, 스타일, 글] 차례 = 편집기 문서와 같다(toc 는 ['toc', title]) - 실측"

# ---------------------------------------------------------------- 공용 도우미
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const pick=(o,ks)=>{const r={}; for(const k of ks) if(o&&o[k]!==undefined) r[k]=o[k]; return r;};
const post=async(body)=>{const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J(body)}); let j=null; try{j=await r.json();}catch(e){} return j||{st:r.status};};
const del=async(id)=>!!(await post({action:'delete',id})).ok;
const getDeck=async(id)=>await (await fetch('/api/deck/'+id,{cache:'no-store'})).json();
const b64e=(buf)=>{const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s);};
const keepImp=(id)=>{const a=JSON.parse(sessionStorage.getItem('ptc_imp')||'[]'); a.push(id); sessionStorage.setItem('ptc_imp',J(a));};
const dropImp=(id)=>{const a=JSON.parse(sessionStorage.getItem('ptc_imp')||'[]').filter(x=>x!==id); sessionStorage.setItem('ptc_imp',J(a));};
const menuBtn=(t)=>qa('.menu button').find(b=>b.textContent.includes(t))||null;
const hook=(mock)=>{ if(!window.__ptc){ window.__ptc={req:[],dl:[]}; const of=window.fetch; window.fetch=(u,o)=>{ const s=String(u&&u.url||u); if(s.includes('/api/export/')){ const h=(o&&o.headers)||{}; window.__ptc.req.push({u:s.replace(/^.*\/api\/export\//,''),m:(o&&o.method)||'GET',body:o&&o.body!==undefined?o.body:null,ct:h['Content-Type']||null}); const m=window.__ptcMock; if(m) return new Promise(r=>setTimeout(()=>r(new Response(J(m),{status:200,headers:{'Content-Type':'application/json'}})),300)); } return of(u,o); };
  const oc=HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click=function(){ if(this.hasAttribute('download')&&this.style.display==='none'){ window.__ptc.dl.push({href:this.getAttribute('href'),name:this.getAttribute('download')}); return; } return oc.call(this); }; }
  window.__ptc.req=[]; window.__ptc.dl=[]; window.__ptcMock=mock||null; };
"""
PG0 = H + r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('#ed [data-id="h1a"]'),20000); await w(300);
const E=NexaPageEditor, S=E.S; const B=()=>S.deck.blocks; const blk=(id)=>B().find(b=>b.id===id); const el=(id)=>q('#ed > [data-id="'+id+'"]');
const sel=async(id,a,id2,f)=>{E.ed.focus(); E.ed.select({id,off:a},{id:id2||id,off:f==null?a:f}); document.dispatchEvent(new Event('selectionchange')); await w(250);};
const dlg=()=>q('.dlg-back .dlg'); const dq=(s)=>q('.dlg-back '+s);
const tool=async(act)=>{const b=q('#tools [data-act="'+act+'"]'); if(!b) throw new Error('도구줄에 '+act+' 없음'); b.click(); if(!await until(()=>dlg(),3000)) throw new Error(act+' 창이 안 열림 · 알림 '+((q('#toast')||{}).textContent||'')); await w(150); return dlg().getAttribute('aria-label');};
const setv=(s,v)=>{const x=dq(s); if(!x) throw new Error('창에 '+s+' 없음'); if(x.type==='checkbox') x.checked=!!v; else x.value=String(v); x.dispatchEvent(new Event('input',{bubbles:true})); x.dispatchEvent(new Event('change',{bubbles:true}));};
const okDlg=async()=>{dq('.foot .btn.primary').click(); await w(500); const e=(dq('.err')||{}).textContent||''; if(dlg()) throw new Error('창이 안 닫힘: '+e); await w(300);};
const saved=async()=>{await until(()=>!S.dirty,10000); await w(300);};
const txt=(b)=>(b.runs||[]).map(r=>r.t||'').join('');
const tocEl=()=>q('#ed > .pg-toc'); const tocB=()=>B().filter(b=>b.type==='toc');
const items=()=>qa('#ed > .pg-toc tr.pg-toc-item').map(tr=>({bid:tr.dataset.bid, lv:+tr.dataset.lv, t:((tr.querySelector('.pg-toc-txt')||{}).textContent||''), no:(tr.lastElementChild||{}).textContent||''}));
const ent=()=>items().map(i=>[i.bid,i.lv,i.t]); const nos=()=>items().map(i=>i.no);
const boxes=()=>qa('#covers .pg-pagebox');
const pageAt=(y)=>{let k=-1; boxes().forEach((b,i)=>{ if(b.getBoundingClientRect().top<=y+0.5) k=i; }); return k;};
const pageOf=(e)=>e?pageAt(e.getBoundingClientRect().top+1):-1;
const numOf=(k)=>{const b=boxes()[k]; const n=b&&b.querySelector('.pg-num'); return n?n.textContent.split(' / ')[0].trim():String(k+1);};
const pgBad=()=>items().map(i=>({bid:i.bid,got:i.no,k:pageOf(el(i.bid)),want:numOf(pageOf(el(i.bid)))})).filter(x=>x.k<0||x.got!==x.want);
const stable=async(ms)=>{let a='',n=0; const t0=Date.now(); while(Date.now()-t0<(ms||8000)){ const b=J(items())+'|'+boxes().length; if(b===a){ if(++n>=5) return true; } else {a=b; n=0;} await w(120);} return false;};
const ptab=async()=>{const t=q('#sideTabs [data-stab="props"]'); if(t&&!t.classList.contains('on')){ t.click(); await until(()=>q('#sideTabs [data-stab="props"].on'),3000); await w(200);} };
const pickToc=async()=>{const t=tocEl(); if(!t) throw new Error('목차 요소 없음'); const h=t.querySelector('tr.pg-toc-head td')||t; h.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true})); await w(200); await ptab(); return await until(()=>q('#sp-props [data-toc] select[data-tocn="levels"]'),3000);};
"""
BARE = H

KEY = lambda key, code, vk, mods=0, text=None: [  # noqa: E731
    {"method": "Input.dispatchKeyEvent", "params": {"type": "keyDown" if text else "rawKeyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods, **({"text": text} if text else {})}, "wait": 20},
    {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}, "wait": 120}]
INS = lambda t, wait=60: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
ENTER = KEY("Enter", "Enter", 13, text="\r")
DELETE = KEY("Delete", "Delete", 46)

MAKE = (r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version;
const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
const d={...tp,id:'%s',title:%s,blocks:%s,objects:[],page:pg}; delete d.comments;
sessionStorage.removeItem('ptc_imp');
const st=await put('%s',d); return st===200||JSON.stringify({st});""" % (DECK, json.dumps(TITLE, ensure_ascii=False), json.dumps(BLOCKS, ensure_ascii=False), DECK))


def step(name, js, pre=None, cdp=None, cdpjs=None, base=None, timeout=None):
    s = {"name": name}
    if pre:
        s["pre"] = (base or PG0) + pre
    if cdpjs:
        s["cdpJs"] = (base or PG0) + cdpjs
    if cdp:
        s["cdp"] = cdp
    s["js"] = (base or PG0) + js
    if timeout:
        s["timeout"] = timeout
    return s


J_ = lambda o: json.dumps(o, ensure_ascii=False)  # noqa: E731

# ① 목차 넣기
S1 = r"""const EXP=%s, NO=%s;
await sel('a1',2); const tb0=q('#tools [data-act="xref"]'); if(!tb0) return '도구줄에 xref(삽입) 없음'; tb0.click();
const mt=await until(()=>menuBtn('목차 넣기'),3000); if(!mt) return J({menu:qa('.menu button').map(b=>b.textContent)}); mt.click(); await w(300);
const mb=await until(()=>menuBtn('제목 1~3'),3000); if(!mb) return J({menu:qa('.menu button').map(b=>b.textContent)}); const labs=qa('.menu button:not([data-back])').map(b=>b.textContent.trim()); mb.click();
await until(()=>tocEl()&&items().length,5000); await stable(); await saved();
const bs=B(), i=bs.findIndex(b=>b.type==='toc'), t=bs[i]||{};
const r={labs, keys:Object.keys(t).sort(), at:bs[i-1]&&bs[i-1].id, next:bs[i+1]&&bs[i+1].type==='p'&&!txt(bs[i+1]), n:tocB().length, head:((tocEl()||document).querySelector('tr.pg-toc-head')||{}).textContent, ent:ent(), nos:nos(), bad:pgBad(), pages:boxes().length, ce:(tocEl()||{}).contentEditable};
return J(r.labs)===J(['제목 1~2','제목 1~3 (기본)','제목 1~4','제목 1~6'])&&J(r.keys)===J(['id','type'])&&r.at==='a1'&&r.next&&r.n===1&&r.head==='목차'&&J(r.ent)===J(EXP)&&J(r.nos)===J(NO)&&!r.bad.length&&r.pages===3&&r.ce==='false'||J(r);""" % (J_(EXP1), J_(NO1))

# ② 쪽 번호 꼴 · 시작
S2 = r"""const NO=%s;
await sel('p1',0); const lab=await tool('setup'); setv('#psNum','footer-center'); setv('#psNumFmt','upperRoman'); setv('#psNumStart',3); await okDlg();
await until(()=>items().length&&items()[0].no==='III',6000); await stable(); await saved();
const r={lab, num:pick(S.deck.page.number,['show','pos','fmt','start']), nos:nos(), bad:pgBad(), pgn:boxes().map((b,k)=>numOf(k))};
return lab==='쪽 설정'&&J(r.num)===J({show:true,pos:'footer-center',fmt:'upperRoman',start:3})&&J(r.nos)===J(NO)&&!r.bad.length&&J(r.pgn)===J(['III','IV','V'])||J(r);""" % J_(NO2)

# ③ 제목 고치기 · 더하기
S3_PRE = r"""await sel('h2a',txt(blk('h2a')).length); return true;"""
S3 = r"""const EXP=%s, NO=%s;
const a=await until(()=>items().some(i=>i.bid==='h2a'&&i.t==='1.1 둘째 수준 고침'),2000); const t1=txt(blk('h2a'));
await sel('x3',1); const ss=q('#selStyle'); if(!ss) return 'selStyle 없음'; ss.value='h2'; ss.dispatchEvent(new Event('change',{bubbles:true}));
const b=await until(()=>items().some(i=>i.bid==='x3'),2000); await stable(); await saved();
const r={a:!!a, t1, b:!!b, st:blk('x3').style, ent:ent(), nos:nos(), bad:pgBad()};
return r.a&&t1==='1.1 둘째 수준 고침'&&r.b&&r.st==='h2'&&J(r.ent)===J(EXP)&&J(r.nos)===J(NO)&&!r.bad.length||J(r);""" % (J_(EXP3), J_(NO3))

# ④ 항목 40개 넘게 - 행 단위 쪽 넘김
S4_PRE = r"""await sel('z9',txt(blk('z9')).length); return true;"""
S4_CDP = [c for t in ADD for c in ENTER + INS(t)]
S4 = r"""const ADD=%s, N0=%d;
const iz=B().findIndex(b=>b.id==='z9'); const nb=B().slice(iz+1).filter(b=>b.type==='p'); const typed=nb.map(txt);
if(J(typed)!==J(ADD)) return J({typed});
E.ed.focus(); E.ed.select({id:nb[0].id,off:0},{id:nb[nb.length-1].id,off:txt(nb[nb.length-1]).length}); document.dispatchEvent(new Event('selectionchange')); await w(250);
const ss=q('#selStyle'); ss.value='h2'; ss.dispatchEvent(new Event('change',{bubbles:true}));
await until(()=>items().length===N0+ADD.length,8000); await stable(15000); await saved();
const T=tocEl(), rows=qa('#ed > .pg-toc tr.pg-toc-item');
const rp=rows.map(tr=>{const b=tr.getBoundingClientRect(); return [pageAt(b.top+0.5),pageAt(b.bottom-0.5)];});
const r={n:items().length, st:nb.every(b=>blk(b.id).style==='h2'), lastIds:J(items().slice(N0).map(i=>[i.bid,i.lv,i.t]))===J(nb.map(b=>[b.id,2,txt(b)])),
  gap:T.querySelectorAll('tr.pg-gaprow').length, rep:T.querySelectorAll('tr.pg-headrep').length, head:T.querySelectorAll('tr.pg-toc-head').length,
  tp:[...new Set(rp.map(x=>x[0]))], split:rp.filter(x=>x[0]!==x[1]).length, mono:rp.every((x,k)=>!k||x[0]>=rp[k-1][0]), bad:pgBad(), pages:boxes().length};
return r.n===N0+ADD.length&&r.st&&r.lastIds&&r.gap>=1&&r.rep===0&&r.head===1&&r.tp.length>=2&&!r.split&&r.mono&&!r.bad.length||J({...r,bad:r.bad.slice(0,6)});""" % (J_(ADD), len(EXP3))

# ⑤ 항목 클릭 → 그 제목으로
S5_CDP = r"""const it=qa('#ed > .pg-toc tr.pg-toc-item').find(tr=>tr.dataset.bid==='h1c'); if(!it) return '[]'; it.scrollIntoView({block:'center'}); await w(300);
const t=it.querySelector('.pg-toc-txt').getBoundingClientRect(), x=Math.round(t.left+Math.min(20,t.width/2)), y=Math.round(t.top+t.height/2);
const P=(type,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x,y,button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:0},o||{}),wait:60});
return J([P('mouseMoved'),P('mousePressed',{buttons:1}),{...P('mouseReleased'),wait:600}]);"""
S5 = r"""await w(300); const s=E.ed.selection(); const h=el('h1c').getBoundingClientRect();
const r={s:s&&[s.a.id,s.a.off,s.f.id,s.f.off], pick:S.pick||null, vis:h.top>=0&&h.bottom<=innerHeight, foc:document.activeElement===q('#ed')||!!(document.activeElement&&document.activeElement.closest&&document.activeElement.closest('#ed'))};
return J(r.s)===J(['h1c',0,'h1c',0])&&!r.pick&&r.vis&&r.foc||J(r);"""

# ⑥ 속성 패널 · Del · 실행 취소
S6A = r"""const L1=%s, N=%d, N4=%d;
if(!await pickToc()) return J({pick:S.pick,tab:(q('#sideTabs .on')||{}).dataset, props:(q('#sp-props')||{}).textContent});
const tid=tocB()[0].id; const sp=()=>q('#sp-props [data-toc]');
const ch=async(n,v)=>{const x=q('#sp-props [data-toc] [data-tocn="'+n+'"]'); if(!x) throw new Error('속성 '+n+' 없음'); x.value=String(v); x.dispatchEvent(new Event('change',{bubbles:true})); await w(300); await stable();};
const r={pt:sp()&&sp().dataset.toc===tid, lv0:q('#sp-props [data-tocn="levels"]').value, ti0:q('#sp-props [data-tocn="title"]').value};
await ch('levels',4); r.l4={b:pick(blk(tid),['levels','title']), n:items().length, h4:items().filter(i=>i.lv===4).map(i=>i.bid)};
await ch('levels',1); r.l1={b:pick(blk(tid),['levels']), ent:ent(), lvs:tocEl().dataset.levels};
await ch('levels',3); r.l3={has:'levels' in blk(tid), n:items().length};
await ch('title','차례'); r.ti={b:pick(blk(tid),['title']), head:(tocEl().querySelector('tr.pg-toc-head')||{}).textContent}; r.bad=pgBad(); await saved();
return r.pt&&r.lv0==='3'&&r.ti0==='목차'&&J(r.l4.b)===J({levels:4})&&r.l4.n===N4&&J(r.l4.h4)===J(['h4a'])&&J(r.l1.b)===J({levels:1})&&J(r.l1.ent)===J(L1)&&r.l1.lvs==='1'
  &&!r.l3.has&&r.l3.n===N&&J(r.ti.b)===J({title:'차례'})&&r.ti.head==='차례'&&!r.bad.length||J(r);""" % (J_(EXP6_L1), len(EXP3) + MANY, EXP6_L4)
S6B_PRE = r"""window.__tid=tocB()[0].id; if(!await pickToc()) throw new Error('목차를 못 고름'); if(document.activeElement&&document.activeElement.blur) document.activeElement.blur(); await w(150); return S.pick===window.__tid;"""
S6B = r"""await w(300); const r={n:tocB().length, el:!!tocEl(), pick:S.pick||null, a1:!!blk('a1')&&!!blk('h1a')};
return r.n===0&&!r.el&&!r.pick&&r.a1||J(r);"""
S6C = r"""const N=%d; const u=q('#tools [data-act="undo"]'); if(!u) return 'undo 단추 없음'; u.click();
await until(()=>tocEl()&&items().length===N,5000); await stable(); await saved(); const t=tocB()[0]||{};
const r={n:tocB().length, id:t.id===window.__tid, b:pick(t,['type','levels','title']), at:(B()[B().indexOf(t)-1]||{}).id, items:items().length, head:(tocEl().querySelector('tr.pg-toc-head')||{}).textContent, bad:pgBad()};
return r.n===1&&r.id&&J(r.b)===J({type:'toc',title:'차례'})&&r.at==='a1'&&r.items===N&&r.head==='차례'&&!r.bad.length||J(r);""" % (len(EXP3) + MANY)

# ⑦ 편집기 경로 DOCX 내보내기 → PAGEREF · updateFields · 다시 가져오기
S7 = r"""await saved(); hook(null);
q('#btnExport').click(); const mb=await until(()=>menuBtn('Word 문서 (.docx)'),3000); if(!mb) return J({menu:qa('.menu button').map(b=>b.textContent)}); mb.click();
if(!await until(()=>window.__ptc.dl.length,60000)) return J({req:window.__ptc.req, toast:(q('#toast')||{}).textContent});
const rq=window.__ptc.req[0]||{}, dl=window.__ptc.dl[0]; let body=null; try{ body=JSON.parse(rq.body); }catch(e){}
const dom={}; for(const i of items()) dom[i.bid]=i.no;
const zipRead=async(buf,name)=>{const u=new Uint8Array(buf),dv=new DataView(buf);let e=u.length-22;while(e>=0&&dv.getUint32(e,true)!==0x06054b50)e--;if(e<0)return null;let p=dv.getUint32(e+16,true);const n=dv.getUint16(e+10,true);
  for(let i=0;i<n;i++){const m=dv.getUint16(p+10,true),cs=dv.getUint32(p+20,true),fl=dv.getUint16(p+28,true),xl=dv.getUint16(p+30,true),cl=dv.getUint16(p+32,true),lo=dv.getUint32(p+42,true);const nm=new TextDecoder().decode(u.subarray(p+46,p+46+fl));
    if(nm===name){const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true),data=u.subarray(s0,s0+cs);if(m===0)return new TextDecoder().decode(data);return await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();}p+=46+fl+xl+cl;}return null;};
const buf=await (await fetch(dl.href,{cache:'no-store'})).arrayBuffer();
const doc=await zipRead(buf,'word/document.xml')||'', st=await zipRead(buf,'word/settings.xml')||'';
const xd=new DOMParser().parseFromString(doc,'application/xml'), WN='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
const hl=[...xd.getElementsByTagNameNS(WN,'hyperlink')].filter(h=>/^_Toc/.test(h.getAttributeNS(WN,'anchor')||''));
const refs=hl.map(h=>{const ts=[...h.getElementsByTagNameNS(WN,'t')].map(t=>t.textContent); const ins=[...h.getElementsByTagNameNS(WN,'instrText')].map(t=>t.textContent).join(''); return [ts[0], ts[ts.length-1], /PAGEREF _Toc\d+ \\h/.test(ins)];});
const want=items().map(i=>[i.t,i.no,true]);
const r={req:{u:rq.u,m:rq.m,ct:rq.ct}, bodyOk:!!body&&J(Object.keys(body))===J(['tocPages'])&&J(body.tocPages)===J(dom), nKeys:body&&body.tocPages?Object.keys(body.tocPages).length:-1,
  name:dl.name, refsOk:J(refs)===J(want), nRef:refs.length, upd:/updateFields/.test(st), toc:/TOC \\o "1-3" \\h \\z \\u/.test(doc), heading:doc.includes('<w:t xml:space="preserve">차례</w:t>')};
const im=await post({action:'import',name:'%s.docx',title:'%s 왕복',data:b64e(buf)}); const id=im&&im.id; if(!id) return J({r,im});
keepImp(id); const d=await getDeck(id); const ok1=await del(id); if(ok1) dropImp(id);
const seq=(bs)=>(bs||[]).map(b=>b.type==='toc'?['toc',b.title===undefined?null:b.title,b.levels||3]:b.type==='p'?['p',b.style||'',txt(b)]:[b.type,b.kind||'']);
const gs=seq(d.blocks), ws=seq(B()); r.imp={same:J(gs)===J(ws), toc:(d.blocks||[]).filter(b=>b.type==='toc').map(b=>pick(b,['type','levels','title'])), res:(d.blocks||[]).filter(b=>b.type==='p'&&/^(TOC|toc)/.test(b.style||'')).length, ok1};
if(!r.imp.same){ const k=gs.findIndex((x,i)=>J(x)!==J(ws[i])); r.imp.at=k; r.imp.got=gs.slice(Math.max(0,k-1),k+3); r.imp.want=ws.slice(Math.max(0,k-1),k+3); r.imp.len=[gs.length,ws.length]; }
return rq.u==='%s'&&rq.m==='POST'&&rq.ct==='application/json'&&r.bodyOk&&r.nKeys===%d&&/\.docx$/.test(dl.name)&&r.refsOk&&!r.upd&&r.toc&&r.heading&&r.imp.same&&J(r.imp.toc)===J([{type:'toc',title:'차례'}])&&!r.imp.res&&ok1||J({...r,refs:r.refsOk?undefined:refs.slice(0,4),want:r.refsOk?undefined:want.slice(0,4)});""" % (DECK, DECK, DECK, len(EXP3) + MANY)

# ⑧ 목차 없는 문서 · 슬라이드 · 시트 - 내보내기 요청 본문 없음(서버 응답은 모의)
S8A = r"""await w(300); const r={n:tocB().length, el:!!tocEl()}; if(r.n||r.el) return J(r); await saved();
hook({ok:true,url:'/out/%s.docx?v=mock',name:'mock.docx'});
q('#btnExport').click(); const mb=await until(()=>menuBtn('Word 문서 (.docx)'),3000); if(!mb) return 'menu 없음'; mb.click();
await until(()=>window.__ptc.dl.length,8000); const rq=window.__ptc.req; r.req=rq; r.dl=window.__ptc.dl.length; r.tb=NexaPage.tocExportBody(S.deck,{h1a:'1'}); window.__ptcMock=null;
return rq.length===1&&rq[0].u==='%s'&&rq[0].body===null&&rq[0].ct===null&&r.dl===1&&r.tb===null||J(r);""" % (DECK, DECK)
SLIDE = r"""await until(()=>document.body.dataset.ready==='1'&&window.NexaStudioLink&&NexaStudioLink.S.deck&&q('#exportBtn'),20000); await w(500);
hook({ok:true,url:'/out/zzcmslide.pptx?v=mock'});
q('#exportBtn').click(); const mb=await until(()=>menuBtn('PPTX 내보내기 (편집 가능한 도형)'),3000); if(!mb) return J({menu:qa('.menu button').map(b=>b.textContent)}); mb.click();
await until(()=>window.__ptc.dl.length,8000); const rq=window.__ptc.req; window.__ptcMock=null;
return rq.length===1&&rq[0].u==='zzcmslide'&&rq[0].body===null&&rq[0].ct===null&&window.__ptc.dl.length===1||J({rq,dl:window.__ptc.dl});"""
SHEET = r"""await until(()=>document.body.dataset.ready==='1'&&window.NexaSheet&&q('#exportBtn'),20000); await w(500);
hook({ok:true,url:'/out/zzcmsheet.xlsx?v=mock'});
q('#exportBtn').click(); const mb=await until(()=>menuBtn('엑셀 내보내기 (.xlsx)'),3000); if(!mb) return J({menu:qa('.menu button').map(b=>b.textContent)}); mb.click();
await until(()=>window.__ptc.dl.length,8000); const rq=window.__ptc.req; window.__ptcMock=null;
return rq.length===1&&rq[0].u==='zzcmsheet'&&rq[0].body===null&&rq[0].ct===null&&window.__ptc.dl.length===1||J({rq,dl:window.__ptc.dl});"""

# ⑨ 정리
S9 = r"""const imp=JSON.parse(sessionStorage.getItem('ptc_imp')||'[]'); const r={imp:[]}; for(const id of imp) r.imp.push(await del(id));
r.main=await del('%s'); sessionStorage.removeItem('ptc_imp');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"%s"')||imp.some(id=>lst.includes('"'+id+'"'))||/%s 왕복/.test(lst);
return r.main&&r.imp.every(Boolean)&&!r.left||J(r);""" % (DECK, DECK, DECK)


def build():
    pg_url = f"/studio/page.html?deck={DECK}"
    N = len(EXP3) + MANY
    P1 = [
        step("① 도구줄 [삽입](data-act=xref) › 목차 넣기 › 수준 메뉴 '제목 1~2 · 1~3 (기본) · 1~4 · 1~6' 중 1~3 → a1 뒤에 블록 {id,type:'toc'} + 빈 문단 · 머리 행 '목차' · 항목(data-bid · data-lv · 글) = 제목 1~3 일곱 개 · "
             "쪽 번호 칸 = 제목 블록이 화면에서 놓인 쪽(#covers .pg-pagebox) = 1 1 1 2 2 3 3 · 3쪽 · 목차 글 편집 불가", S1),
        step("② 쪽 설정 - 쪽 번호 아래 가운데 · 꼴 I · 시작 3 → 목차 번호 III III III IV IV V V = 그 쪽 꼬리말 .pg-num 글", S2),
        step("③ h2a 끝에서 실제 입력 ' 고침' → 항목 글 바로 '1.1 둘째 수준 고침' · x3 를 제목 2 로(#selStyle) → 항목 하나 더(x3 · 수준 2 · V) · 번호 = 화면 쪽", S3, pre=S3_PRE, cdp=INS(" 고침", 600)),
        step(f"④ z9 끝에서 실제 Enter + 글 {MANY}번 → 범위를 제목 2 로 → 항목 {N}개 · 목차가 쪽을 넘어 행 단위로 나뉨(tr.pg-gaprow · 쪽 경계에 걸친 행 없음 · 쪽 차례 그대로) · 제목 행 되풀이 없음(pg-headrep 0) · "
             "모든 번호 = 그 제목이 놓인 쪽의 꼬리말 번호", S4, pre=S4_PRE, cdp=S4_CDP, timeout=90000),
        step("⑤ 목차 항목 '3장 끝' 실제 클릭 → 캐럿이 h1c 머리(0) · 고른 블록 없음 · 제목이 화면 안 · 초점 본문", S5, cdpjs=S5_CDP),
        step(f"⑥ 목차 고름(mousedown) → 속성 패널 [data-toc] 수준 3 · 제목 '목차' → 수준 4(항목 {EXP6_L4} · h4a 수준 4) → 수준 1(제목 1 셋) → 수준 3(levels 필드 없음 · {N}) → 제목 글 '차례'(머리 행 · title)", S6A),
        step("⑥ 목차 고르고 초점을 뺀 뒤 실제 Delete → 목차 블록 · 요소 없음 · 다른 블록 그대로", S6B, pre=S6B_PRE, cdp=DELETE),
        step(f"⑥ 실행 취소(도구줄 ↶) → 목차가 같은 id 로 a1 뒤에 · title '차례' · 항목 {N} · 번호 = 화면 쪽", S6C),
        step(f"⑦ 편집기 내보내기(#btnExport → 'Word 문서 (.docx)' - NexaExport.run · 받기는 가로챔) → 요청 본문 {{tocPages}} = 화면 번호 {N}개 · document.xml 목차 링크마다 PAGEREF 결과 = 화면 번호 · "
             "settings.xml 에 updateFields 없음 · TOC \\o \"1-3\" · 머리 '차례' → 다시 가져오기 = toc 블록 하나(title '차례') · 결과 문단 없음 · 블록 차례(종류 · 스타일 · 글) 같음 · 가져온 문서는 바로 지움", S7, timeout=120000),
        step("⑧ 목차 고르고 실제 Delete → 목차 없는 문서의 내보내기 요청(서버 응답 모의) = 본문 없음 · Content-Type 없음 · tocExportBody = null", S8A, pre=S6B_PRE, cdp=DELETE),
    ]
    return {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": f"목차 시험 문서 만들기({DECK} - zzcmpage 를 본뜸 · 제목 1~4 · 쪽 나누기 둘 = 3쪽)", "js": MAKE}]},
        {"url": pg_url, "wait": 3000, "steps": P1},
        {"url": "/studio/index.html#zzcmslide", "wait": 3000, "steps": [step("⑧ 슬라이드 내보내기(#exportBtn → 'PPTX 내보내기 (편집 가능한 도형)' · 서버 응답 모의) 요청 = 본문 없음 · Content-Type 없음(공용 nexa-export.js)", SLIDE, base=BARE)]},
        {"url": "/studio/sheet.html?deck=zzcmsheet", "wait": 3000, "steps": [step("⑧ 시트 내보내기(#exportBtn → '엑셀 내보내기 (.xlsx)' · 서버 응답 모의) 요청 = 본문 없음 · Content-Type 없음", SHEET, base=BARE)]},
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [step(f"⑨ 정리 - {DECK} · 남은 가져온 문서 지우기(POST /api/decks delete → 휴지통) · /api/decks 목록 글에 없음", S9, base=BARE)]},
    ]}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "pagetoc_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
