# 시트 함수 2순위(141 → 237개 · c921866) → studio/tests/scenarios/fnp2_test.json
#   새 함수 96개: 수학(SIGN EXP LN LOG GCD FACT COMBIN PERMUT 삼각 …) · 통계(PERCENTILE QUARTILE VAR STDEV.P MODE CORREL FORECAST RANK.AVG …)
#            재무(PMT PV FV NPER RATE IPMT PPMT NPV IRR SLN DB DDB CUMIPMT …) · 날짜(NETWORKDAYS.INTL WORKDAY.INTL YEARFRAC ISOWEEKNUM DAYS360)
#            글(CHAR CODE UNICHAR UNICODE CLEAN FIXED DOLLAR NUMBERVALUE T ARRAYTOTEXT VALUETOTEXT) · 정보(ISFORMULA ISREF ERROR.TYPE TYPE ISNONTEXT SHEET SHEETS CELL)
#   자동 완성(#acBox · sheetx.js acUpdate) 항목 글 = 'F(인수) 설명' - 기대 문구는 이 생성기가 studio/sheetx.js 의 FN_HELP 를 읽어 만든다
#   (FN_HELP 에서 SIGN 부터 끝까지 = 새 96개). 인수 안내(3503a21 뒤) = .sig 서명만(studio/sheetfnargs.js sigText · 지금 인수 <b>) + .ad 지금 인수 설명
#   (인수 없는 함수는 FN_HELP 설명) - 대표 몇 개는 node 로 확인한 글 그대로, 96개 전부는 화면 안 NexaFnArgs 와 대조한다(HELPX · XP). 시트 화면은 i18n 범위 제한(data-i18n-scope="#help, #toast, .nxc-back" - PG-172)이라 en 에서도 #acBox 문구는 한국어 그대로.
# 덱 = zfnp2(이 시나리오 전용 · 탭 F - A1:C3 = 1~9 · D1:D4 = -1000 · 300 · 400 · 500). 끝에 덱을 지운다(휴지통). XLSX 가져오기는 그림이 없는 통합 문서라 Excel 을 띄우지 않는다.
# 기대값은 studio/sheetcalc.js(node)와 studio/sheet_calc.py 로 같은 값을 확인했다(수식 칸 결과에는 fmt 가 붙지 않아 화면 글 = generalNum).
#   화면 글(일반 = NexaNumFmt.general)은 7d7c345 뒤 유효 10자리(Excel 실측) - node 로 다시 실측(2026-12-21): 29970.8971 · 0.08896339469 · 2.581988897.
# 언어: 덱 만들 때 localStorage nexa-lang 원래 값을 sessionStorage fnp2_lang0 에 적어 두고, ⓒ 는 ?lang=en 으로 연다(i18n.js 가 nexa-lang=en 저장).
#       ⓒ 끝 단계와 ⓔ 정리에서 원래 값으로 되돌린다(없었으면 지움) - mk_comments ⑬ · mk_fxbar ⑩ 와 같은 방법.
# 쪽: P0 덱 만들기 → P1 ⓐ ⓑ → P2(en) ⓒ · 언어 되돌림 → P3 ⓓ → P4 ⓔ 정리
#   python mk_fnp2.py [--out <json>]
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "fnp2_test.json"

# FN_HELP(studio/sheetx.js) - 새 96개(SIGN ~ CELL)의 [이름, 인수, 설명]
_src = (ROOT / "studio" / "sheetx.js").read_text(encoding="utf-8")
_a = _src.index("const FN_HELP = {")
_b = _src.index("\n  };", _a)
_un = lambda s: s.replace('\\"', '"').replace("\\\\", "\\")
HELP = [(m.group(1) or m.group(2), _un(m.group(3)), _un(m.group(4)))
        for m in re.finditer(r'(?:"([A-Z0-9.]+)"|([A-Z][A-Z0-9.]*)):\s*\["((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)"\]', _src[_a:_b])]
_names = [h[0] for h in HELP]
NEW = HELP[_names.index("SIGN"):]
assert len(HELP) == 237 and len(NEW) == 96 and all(h[2] for h in NEW), (len(HELP), len(NEW))
H = {h[0]: h for h in HELP}
ITEM = lambda f: "%s(%s) %s" % H[f]
# 인수 안내(3503a21 뒤) - .sig = 서명만(studio/sheetfnargs.js sigText · 지금 인수만 <b>) · .ad = 지금 인수 '이름 - 설명'(인수가 없으면 FN_HELP 설명).
#   아래 기대는 node 로 sheetfnargs.js 를 불러 complete · sigText · sigParts 로 확인한 값(2026-12-21). 화면 안에서도 NexaFnArgs(XP)와 대조한다.
HELPX = {
    "=NETWORKDAYS.INTL(": {"sig": "NETWORKDAYS.INTL(시작 날짜, 끝 날짜, [주말], [휴일])", "b": ["시작 날짜"], "ad": "시작 날짜 - 첫 날"},
    "=PMT(0.05/12,": {"sig": "PMT(이율, 기간 수, 현재 가치, [미래 가치], [납입 시점])", "b": ["기간 수"], "ad": "기간 수 - 전체 납입 횟수"},
    "=CELL(": {"sig": "CELL(정보 유형, [참조])", "b": ["정보 유형"], "ad": "정보 유형 - 구할 정보(따옴표 안)"},
    "=IRR(D1:D4,": {"sig": "IRR(값, [추정값])", "b": ["[추정값]"], "ad": "추정값 - 처음 어림 수익률 - 생략하면 0.1"},
    "=PMT(": {"sig": "PMT(이율, 기간 수, 현재 가치, [미래 가치], [납입 시점])", "b": ["이율"], "ad": "이율 - 기간당 이율(연 5% 월 납입이면 5%/12)"},
}
# 화면 HLP() 의 JSON.stringify 와 같은 꼴(키 순서 sig · b · ad · 공백 없음)을 JS 글 상수로
GX = lambda t: json.dumps(json.dumps(HELPX[t], ensure_ascii=False, separators=(",", ":")), ensure_ascii=False)

BASE = {"A1": 1, "B1": 2, "C1": 3, "A2": 4, "B2": 5, "C2": 6, "A3": 7, "B3": 8, "C3": 9, "D1": -1000, "D2": 300, "D3": 400, "D4": 500}
DECK = {"id": "zfnp2", "title": "함수 2순위", "kind": "sheet", "slides": [], "sheets": [{"id": "t01", "name": "F", "cells": BASE}]}
SS = ["fn2_imp"]

# ⓐ 새 함수 대표 - (칸, 수식, 값, 화면 글)
NEWF = [
    ("G1", "=PMT(0.05/12,36,-1000000)", 29970.8971046656, "29970.8971"),
    ("G2", "=IRR(D1:D4)", 0.0889633946933447, "0.08896339469"),
    ("G3", "=PERCENTILE(A1:C3,0.9)", 8.2, "8.2"),
    ("G4", '=NETWORKDAYS.INTL("2026-12-01","2026-12-31",1)', 23, "23"),
    ("G5", '=CELL("address",B3)', "$B$3", "$B$3"),
    ("G6", "=DOLLAR(1234.5)", "₩1,235", "₩1,235"),
    ("G7", "=STDEV.P(A1:C3)", 2.58198889747161, "2.581988897"),
    ("G8", "=FIXED(1234.567,1)", "1,234.6", "1,234.6"),
    ("G9", "=ERROR.TYPE(1/0)", 2, "2"),
]
SPLIT = ("I1", '=TEXTSPLIT("a,b,c",",")')

MAKE = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const a=await put('zfnp2',%s);
for (const k of %s) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-zfnp2');
if(sessionStorage.getItem('fnp2_lang0')===null) sessionStorage.setItem('fnp2_lang0',JSON.stringify(localStorage.getItem('nexa-lang')));
return a===200||'put '+a;""" % (json.dumps(DECK, ensure_ascii=False), json.dumps(SS))

# 언어 되돌림(ⓒ 끝 · ⓔ 정리) - fnp2_lang0 = JSON(원래 nexa-lang · 없었으면 null)
LANG_BACK = r"""const s0=sessionStorage.getItem('fnp2_lang0'); let back='skip';
if(s0!==null){ const o=JSON.parse(s0); if(o===null) localStorage.removeItem('nexa-lang'); else localStorage.setItem('nexa-lang',o); sessionStorage.removeItem('fnp2_lang0'); back=o; }
"""

# 공용 - 모든 단계(pre · cdpJs · js) 앞에 붙인다(mk_fnp1 과 같은 도우미)
PRE = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
await until(()=>window.NexaSheet&&NexaSheet.S&&NexaSheet.S.deck&&q('#xCalc')&&document.body.dataset.ready==='1',15000);
const N=NexaSheet, X=N.x, S=N.S, ED=()=>X.ED();
const TI=(id)=>S.deck.sheets.findIndex(s=>s.id===id);
const raw=(id,k)=>{const s=S.deck.sheets[TI(id)]; const c=s&&s.cells[k]; return c===undefined?null:c;};
const V=(id,k)=>{const c=raw(id,k); return c&&typeof c==='object'?(c.v===undefined?null:c.v):c;};
const td=(r,c)=>q('#grid td[data-r="'+r+'"][data-c="'+c+'"]');
const TX=(r,c)=>{const e=td(r,c); return e?e.textContent.trim():null;};
const rc=(k)=>{const m=k.match(/^([A-Z])(\d+)$/); return [+m[2]-1, m[1].charCodeAt(0)-65];};
const TXK=(k)=>{const [r,c]=rc(k); return TX(r,c);};
const near=(a,b)=>typeof a==='number'&&typeof b==='number'?Math.abs(a-b)<=1e-9*Math.max(1,Math.abs(a),Math.abs(b)):a===b;
const KD=(t,key,o)=>{const ev=new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true,composed:true,...(o||{})}); (t||document.activeElement||document.body).dispatchEvent(ev); return ev;};
const tab=async(id)=>{ const i=TI(id); if(S.ti!==i){ X.switchTab(i); await until(()=>X.sheet().id===id,5000); await w(300); } return X.sheet().id===id; };
const put=async(r,c,t)=>{ if(S.edit) X.endEdit(true); X.selectCell(r,c); await w(60); X.startEdit('enter',t); await w(80); KD(ED(),'Enter'); await w(350); };
const putK=async(k,t)=>{ const [r,c]=rc(k); await put(r,c,t); };
const saved=async()=>{ await until(()=>!S.dirty,10000); await w(300); return !S.dirty; };
const srv=async(id)=>await (await fetch('/api/deck/'+(id||'zfnp2'),{cache:'no-store'})).json();
const sc=(d,id,k)=>{const s=(d.sheets||[]).find(x=>x.id===id||x.name===id); return s&&s.cells?s.cells[k]:undefined;};
const sv=(d,id,k)=>{const c=sc(d,id,k); return c&&typeof c==='object'?(c.v===undefined?null:c.v):(c===undefined?null:c);};
const sf=(d,id,k)=>{const c=sc(d,id,k); return c&&typeof c==='object'&&c.f?c.f:null;};
const ssp=(d,id,k)=>{const c=sc(d,id,k); return c&&typeof c==='object'&&c.sp?c.sp:null;};
const ACB=()=>q('#acBox');
const ACV=()=>{const b=ACB(); return !!b&&!b.hidden;};
const ACI=()=>ACB()?[...ACB().querySelectorAll('.it[data-ac]')].map(x=>x.dataset.ac):[];
const ACT=(f)=>{const e=ACB()&&[...ACB().querySelectorAll('.it[data-ac]')].find(x=>x.dataset.ac===f); return e?e.textContent:null;};
const SIG=()=>{const e=ACB()&&ACB().querySelector('.sig'); return e?e.textContent:null;};
const acType=async(t)=>{ if(S.edit) X.endEdit(false); X.selectCell(10,0); await w(60); X.startEdit('enter',t); ED().dispatchEvent(new Event('input',{bubbles:true})); await w(200); return {vis:ACV(), items:ACI()}; };
const SIGB=()=>{const e=ACB()&&ACB().querySelector('.sig'); return e?[...e.querySelectorAll('b')].map(b=>b.textContent):null;};
const AD=()=>{const e=ACB()&&ACB().querySelector('.ad'); return e?e.textContent:null;};
const HLP=()=>({sig:SIG(), b:SIGB(), ad:AD()});
const XP=(t,d)=>{const F=window.NexaFnArgs; if(!F) return null; const r=F.complete(t,t.length,{}), a=r.arg, I=a&&F.info(a.fn); if(!I) return null; const cur=r.slot>=0?I.args[r.slot]:null; return {sig:F.sigText(a.fn,r.slot), b:F.sigParts(a.fn,r.slot).filter(p=>p.on).map(p=>p.t), ad:cur&&cur.d?cur.n+' - '+cur.d:(d||null), na:I.args.length};};
const XEQ=(h,x)=>!!(h&&x&&h.sig===x.sig&&J(h.b)===J(x.b)&&h.ad===x.ad);
const helpAll=async(L)=>{ const bad=[]; for(const [f,a,d] of L){ const r1=await acType('='+f); const it=ACT(f); const r2=await acType('='+f+'('); const h=HLP(), x=XP('='+f+'(',d);
 if(!r1.vis||it!==f+'('+a+') '+d||!d||!r2.vis||!x||!h.sig||!h.sig.startsWith(f+'(')||!h.ad||!h.b||h.b.length!==(x.na?1:0)||!XEQ(h,x)) bad.push({f,vis:r1.vis,it,h,x}); }
 X.endEdit(false); await w(200); X.focusGrid(); return bad; };
"""

# ---------------------------------------------------------------- P1
S0 = r"""await tab('t01'); await saved(); const r={mode:N.calcMode(), A1:V('t01','A1'), D1:V('t01','D1'), D1tx:TX(0,3), n:NexaCalc.FUNCS.length,
 miss:%s.filter(f=>!NexaCalc.FUNCS.includes(f))};
return (r.mode==='auto'&&r.A1===1&&r.D1===-1000&&r.D1tx==='-1000'&&r.n===237&&!r.miss.length)||J(r);""" % json.dumps([h[0] for h in NEW])

SA = r"""const L=%s;
await tab('t01'); const u0=S.undo.length; for(const [k,f] of L) await putK(k,f); await w(300);
const bad=[]; for(const [k,f,v,tx] of L){ const got=V('t01',k), t=TXK(k), ff=(raw('t01',k)||{}).f; if(!near(got,v)||t!==tx||ff!==f) bad.push({k,f,ff,got,t,v,tx,fmt:(raw('t01',k)||{}).fmt||null}); }
const du=S.undo.length-u0; await saved(); const d=await srv(); const sbad=L.filter(([k,f,v])=>!near(sv(d,'t01',k),v)||sf(d,'t01',k)!==f).map(x=>({k:x[0],v:sv(d,'t01',x[0]),f:sf(d,'t01',x[0])}));
return (!bad.length&&du===L.length&&!sbad.length)||J({bad,du,sbad});""" % json.dumps([list(x) for x in NEWF], ensure_ascii=False)

SA2 = r"""await tab('t01'); const u0=S.undo.length; await putK('%s',%s); await w(300);
const g=(k)=>({v:V('t01',k), t:TXK(k), sp:(raw('t01',k)||{}).sp||null, f:(raw('t01',k)||{}).f||null});
const r={I1:g('I1'), J1:g('J1'), K1:g('K1'), L1:g('L1'), I2:g('I2'), du:S.undo.length-u0};
await saved(); const d=await srv(); r.srv={I1:sv(d,'t01','I1'), I1f:sf(d,'t01','I1'), J1:sv(d,'t01','J1'), J1sp:ssp(d,'t01','J1')};
return (r.I1.v==='a'&&r.I1.t==='a'&&r.I1.f===%s&&r.J1.v==='b'&&r.J1.t==='b'&&r.J1.sp==='I1'&&!r.J1.f&&r.K1.v==='c'&&r.K1.t==='c'&&r.K1.sp==='I1'
 &&r.L1.v===null&&r.L1.t===''&&r.I2.v===null&&r.du===1&&r.srv.I1==='a'&&r.srv.I1f===%s)||J(r);""" % (SPLIT[0], json.dumps(SPLIT[1]), json.dumps(SPLIT[1]), json.dumps(SPLIT[1]))

# ⓑ 실제 입력(CDP Input.insertText) - 편집 칸에 '=' 만 넣어 두고 'NETWORKDAYS.I' 를 친다 → input 이벤트로 자동 완성
SB1_PRE = r"""await tab('t01'); if(S.edit) X.endEdit(false); X.selectCell(10,0); await w(80); X.startEdit('enter','='); await w(150); return document.activeElement===ED()||'focus '+(document.activeElement&&document.activeElement.id);"""
SB1_CDP = [{"method": "Input.insertText", "params": {"text": "NETWORKDAYS.I"}, "wait": 500}]
SB1 = r"""const r={v:ED().value, edit:!!S.edit, vis:ACV(), items:ACI(), tx:ACT('NETWORKDAYS.INTL')};
KD(ED(),'Tab'); await w(250); r.v2=ED().value; r.sig=HLP(); r.x=XP(r.v2); r.vis2=ACV(); r.items2=ACI();
X.endEdit(false); await w(200); r.A11=raw('t01','A11'); X.focusGrid();
return (r.v==='=NETWORKDAYS.I'&&r.edit&&r.vis&&J(r.items)===J(['NETWORKDAYS.INTL'])&&r.tx===%s
 &&r.v2==='=NETWORKDAYS.INTL('&&r.vis2&&!r.items2.length&&J(r.sig)===%s&&XEQ(r.sig,r.x)&&r.A11===null)||J(r);""" % (json.dumps(ITEM("NETWORKDAYS.INTL"), ensure_ascii=False), GX("=NETWORKDAYS.INTL("))

T = lambda f: json.dumps(ITEM(f), ensure_ascii=False)
SB2 = r"""await tab('t01'); const r={};
r.pmt=await acType('=PMT'); r.pmtT=ACT('PMT');
r.nw=await acType('=NETWORKDAYS'); r.nwT=ACT('NETWORKDAYS.INTL');
r.pc=await acType('=PERCENTI'); r.pcT=[ACT('PERCENTILE'),ACT('PERCENTILE.EXC'),ACT('PERCENTILE.INC')];
r.sd=await acType('=STDEV.'); r.sdT=ACT('STDEV.P');
r.et=await acType('=ERROR.'); r.etT=ACT('ERROR.TYPE');
r.in=await acType('=SUM(A1,DOL'); r.inT=ACT('DOLLAR');
r.sig=await acType('=PMT(0.05/12,'); r.sigT=HLP(); r.sigX=XP('=PMT(0.05/12,'); r.sigI=ACI();
r.sig2=await acType('=CELL('); r.sig2T=HLP(); r.sig2X=XP('=CELL(');
r.sig3=await acType('=IRR(D1:D4,'); r.sig3T=HLP(); r.sig3X=XP('=IRR(D1:D4,');
X.endEdit(false); await w(200); for(let i=0;i<15&&ACV();i++) await w(100); r.A11=raw('t01','A11'); r.gone=!ACV(); X.focusGrid();
return (r.pmt.vis&&J(r.pmt.items)===J(['PMT'])&&r.pmtT===%s
 &&r.nw.vis&&J(r.nw.items)===J(['NETWORKDAYS','NETWORKDAYS.INTL'])&&r.nwT===%s
 &&r.pc.vis&&J(r.pc.items)===J(['PERCENTILE','PERCENTILE.EXC','PERCENTILE.INC'])&&J(r.pcT)===J([%s,%s,%s])
 &&r.sd.vis&&J(r.sd.items)===J(['STDEV.P','STDEV.S'])&&r.sdT===%s
 &&r.et.vis&&J(r.et.items)===J(['ERROR.TYPE'])&&r.etT===%s
 &&r.in.vis&&J(r.in.items)===J(['DOLLAR'])&&r.inT===%s
 &&r.sig.vis&&!r.sigI.length&&J(r.sigT)===%s&&XEQ(r.sigT,r.sigX)&&r.sig2.vis&&J(r.sig2T)===%s&&XEQ(r.sig2T,r.sig2X)&&r.sig3.vis&&J(r.sig3T)===%s&&XEQ(r.sig3T,r.sig3X)
 &&r.A11===null&&r.gone)||J(r);""" % (T("PMT"), T("NETWORKDAYS.INTL"), T("PERCENTILE"), T("PERCENTILE.EXC"), T("PERCENTILE.INC"), T("STDEV.P"), T("ERROR.TYPE"), T("DOLLAR"),
                                     GX("=PMT(0.05/12,"), GX("=CELL("), GX("=IRR(D1:D4,"))

NEWL = json.dumps([list(h) for h in NEW], ensure_ascii=False)
SB3 = r"""await tab('t01'); const L=%s; const bad=await helpAll(L); for(let i=0;i<15&&ACV();i++) await w(100); const A11=raw('t01','A11');
return (L.length===96&&!bad.length&&A11===null&&!ACV())||J({n:L.length,nbad:bad.length,bad:bad.slice(0,8),A11});""" % NEWL

# ---------------------------------------------------------------- P2(en)
SC1 = r"""await tab('t01'); const en={eff:window.I18N&&I18N.effective(), scoped:window.I18N&&I18N.scoped, ls:localStorage.getItem('nexa-lang'), keep:sessionStorage.getItem('fnp2_lang0')!==null};
const r={en}; r.nw=await acType('=NETWORKDAYS'); r.nwT=ACT('NETWORKDAYS.INTL'); r.sig=await acType('=PMT('); r.sigT=HLP(); r.sigX=XP('=PMT(');
r.G1=V('t01','G1'); r.G6t=TXK('G6');
const L=%s; const bad=await helpAll(L); r.nbad=bad.length; r.bad=bad.slice(0,8); r.A11=raw('t01','A11');
return (en.eff==='en'&&en.scoped===true&&en.ls==='en'&&en.keep&&r.nw.vis&&J(r.nw.items)===J(['NETWORKDAYS','NETWORKDAYS.INTL'])&&r.nwT===%s&&r.sig.vis&&J(r.sigT)===%s&&XEQ(r.sigT,r.sigX)
 &&near(r.G1,%s)&&r.G6t==='₩1,235'&&!bad.length&&r.A11===null)||J(r);""" % (NEWL, T("NETWORKDAYS.INTL"), GX("=PMT("), json.dumps(NEWF[0][2]))

SC2 = LANG_BACK + r"""const now=localStorage.getItem('nexa-lang');
return (back!=='skip'&&(now!=='en'||back==='en'))||J({back, now});"""

# ---------------------------------------------------------------- P3 ⓓ XLSX 왕복(서버 API · Office 없음 - fnp1 ⓕ 와 같은 길)
KEYS = [x[0] for x in NEWF] + ["I1", "J1", "K1", "D1", "D2", "D3", "D4", "A1", "C3"]
SD = r"""const KS=%s;
const b64=(buf)=>{ const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s); };
await tab('t01'); await saved(); const ex=await (await fetch('/api/export/zfnp2',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); if(!ex.ok||!ex.url) return J({ex});
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer();
const im=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'import',name:'zfnp2.xlsx',title:'함수 2 왕복',data:b64(buf)})})).json();
const id=im&&im.id; if(id) sessionStorage.setItem('fn2_imp',id); const d=id?await srv(id):{}; const S0=(d.sheets||[])[0]||{};
const bad=[]; for(const k of KS){ const a=V('t01',k), b=sv(d,S0.id,k), fa=(raw('t01',k)||{}).f||null, fb=sf(d,S0.id,k); if(!near(a,b)||fa!==fb) bad.push({k,a,b,fa,fb}); }
const r={url:ex.url, imOk:im&&im.ok, id, warn:im&&im.warnings, kind:d.kind, tab:S0.name, bad, spJ:ssp(d,S0.id,'J1'), spK:ssp(d,S0.id,'K1')};
if(id){ const del=await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json(); r.del=!!del.ok; if(r.del) sessionStorage.removeItem('fn2_imp'); }
return (/\.xlsx(\?|$)/.test(r.url)&&r.imOk&&r.kind==='sheet'&&r.tab==='F'&&!bad.length&&r.spJ==='I1'&&r.spK==='I1'&&r.del)||J(r);""" % json.dumps(KEYS)

# ---------------------------------------------------------------- P4 ⓔ 정리
SE = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const imp=sessionStorage.getItem('fn2_imp'); const a=imp?await del(imp):true; const b=await del('zfnp2');
for (const k of %s) sessionStorage.removeItem(k); localStorage.removeItem('sheetZoom-zfnp2');
""" % json.dumps(SS) + LANG_BACK + r"""const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"zfnp2"')?'listed':'gone';
const lang=localStorage.getItem('nexa-lang');
return (a&&b&&left==='gone'&&sessionStorage.getItem('fnp2_lang0')===null)||J({a,b,left,imp,back,lang});"""


def step(name, js, pre=None, cdp_js=None, cdp=None, dump=False):
    s = {"name": name}
    if pre:
        s["pre"] = PRE + pre
    if cdp_js:
        s["cdpJs"] = PRE + cdp_js
    if cdp:
        s["cdp"] = cdp
    s["js"] = PRE + js
    if dump:
        s["dump"] = True
    return s


BARE = PRE.split("\n")[0] + "\n"  # w · q · qa · J 만(시트 준비를 기다리지 않는 단계)


def bare(name, js, cdp=None, dump=False):
    s = {"name": name}
    if cdp:
        s["cdp"] = cdp
    s["js"] = BARE + js
    if dump:
        s["dump"] = True
    return s


SHEET = "/studio/sheet.html?deck=zfnp2"
P1 = [
    step("(준비) 열면 자동 계산 · 탭 F A1=1 · D1 -1000(화면 '-1000') · NexaCalc.FUNCS 237개 · 새 함수 96개(FN_HELP SIGN~CELL) 이름 모두 있음", S0),
    step("ⓐ 새 함수 대표(편집 칸 입력 → Enter) - PMT(0.05/12,36,-1000000) 29970.8971 · IRR(D1:D4) 0.08896339469 · PERCENTILE(A1:C3,0.9) 8.2 · NETWORKDAYS.INTL(2026-12-01~31,1) 23 · CELL(\"address\",B3) $B$3 · DOLLAR(1234.5) ₩1,235 · STDEV.P 2.581988897 · FIXED(1234.567,1) 1,234.6 · ERROR.TYPE(1/0) 2 - 값 · 화면 글 · 수식 원문 · 실행 취소 9번 · 서버 사본 값·수식 같음", SA),
    step("ⓐ TEXTSPLIT 가로 넘침 - I1 '=TEXTSPLIT(\"a,b,c\",\",\")' → I1 a · J1 b · K1 c(J1·K1 sp=I1 · 수식 없음) · L1 · I2 빈칸 · 실행 취소 1번 · 서버 사본 I1 값·수식", SA2),
    step("ⓑ 자동 완성 - A11 편집 칸 '=' 에 실제 글 입력(CDP insertText 'NETWORKDAYS.I') → #acBox [NETWORKDAYS.INTL] · 항목 글 = FN_HELP / Tab → '=NETWORKDAYS.INTL(' · .sig 서명 'NETWORKDAYS.INTL(시작 날짜, 끝 날짜, [주말], [휴일])'(굵게 '시작 날짜') · .ad '시작 날짜 - 첫 날' · NexaFnArgs 와 같음 / 편집 취소 → A11 빈칸",
         SB1, pre=SB1_PRE, cdp=SB1_CDP),
    step("ⓑ 자동 완성 - '=PMT' [PMT] · '=NETWORKDAYS' [NETWORKDAYS · NETWORKDAYS.INTL] · '=PERCENTI' [PERCENTILE · .EXC · .INC] · '=STDEV.' [STDEV.P · STDEV.S] · '=ERROR.' [ERROR.TYPE] · 인수 안에서 '=SUM(A1,DOL' [DOLLAR] - 항목 글 = FN_HELP / 인수 안내 '=PMT(0.05/12,'(굵게 '기간 수') · '=CELL('(굵게 '정보 유형') · '=IRR(D1:D4,'(굵게 '[추정값]') - .sig 서명 · .ad 인수 설명이 sheetfnargs 자료 · NexaFnArgs 와 같음 · 취소 뒤 A11 빈칸 · 상자 닫힘", SB2),
    step("ⓑ 새 함수 96개 전부 - '=이름' 항목 글 'F(인수) 설명' 이 FN_HELP 와 같고 설명이 비지 않음 · '=이름(' .sig 서명(F( 로 시작) · 굵게 첫 인수(인수 없으면 없음) · .ad 비지 않음 - NexaFnArgs(sigText · sigParts · 인수 설명 / 인수 없으면 FN_HELP 설명)와 같음", SB3),
]
P2 = [
    step("ⓒ 영어(?lang=en) - I18N.effective en · scoped(시트 = 범위 제한 PG-172) · nexa-lang=en / 자동 완성 '=NETWORKDAYS' · 인수 안내 '=PMT(' 한국어 그대로(.sig 서명 · 굵게 '이율' · .ad '이율 - …') · 값 G1 · 화면 G6 ₩1,235 · 새 함수 96개 항목(FN_HELP)·인수 안내(NexaFnArgs) 모두 비지 않고 같음", SC1),
    bare("  (정리) 언어 되돌림 - localStorage nexa-lang 을 덱 만들 때 적어 둔 원래 값으로(없었으면 지움)", SC2, dump=True),
]
P3 = [step("ⓓ XLSX 왕복(서버 API · Office 없음) - POST /api/export/zfnp2 → POST /api/decks import → 새 문서 탭 F · G1:G9 · TEXTSPLIT I1(수식)·J1·K1(값 + sp=I1) · D1:D4 · A1 · C3 값과 수식이 화면과 같음 · 가져온 문서는 바로 지움", SD)]
P4 = [bare("ⓔ 정리 - zfnp2(와 남았으면 가져온 문서) 지우기(POST /api/decks delete → 휴지통) · 덱 목록에 zfnp2 없음 · 언어가 아직 안 돌아갔으면 되돌림", SE)]

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "함수 2순위 시험 시트 만들기(zfnp2 - 탭 F · A1:C3 = 1~9 · D1:D4 현금 흐름) · 원래 표시 언어 적어 두기", "js": MAKE}]},
    {"url": SHEET, "wait": 2500, "steps": P1},
    {"url": SHEET + "&lang=en", "wait": 2500, "steps": P2},
    {"url": SHEET, "wait": 2500, "steps": P3},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": P4},
]}
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out, "new", len(NEW))
