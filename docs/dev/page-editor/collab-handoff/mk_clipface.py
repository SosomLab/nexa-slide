# clipface_ui_test.json 만들기(0.25.211 골라 붙여넣기 '원본 글꼴 유지' · PG-140) - clipx_test 의 준비 · 도우미를 빌려 덱 이름만 바꾼다
# python mk_clipface.py  (page-collab worktree 기준 경로)
import json
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
src = json.loads((SC / "clipx_test.json").read_text(encoding="utf-8"))
REN = [("zclippage", "zclfpage"), ("zclipsheet", "zclfsheet"), ("zclips", "zclface")]


def ren(s):
    for a, b in REN:
        s = s.replace(a, b)
    return s


def step(prefix):
    return next(s for p in src["pages"] for s in p["steps"] if s["name"].startswith(prefix))["js"]


def pre(prefix, cut):
    js = step(prefix)
    return ren(js[:js.index(cut)])


make = ren(step("클립 시험 문서 만들기"))
SPRE = pre("⑩c", "await goS(2)")
PPRE = pre("⑩g", "\n\nawait esc(); await caretIn('b02',0);")
XPRE = pre("⑩i", "const png=await mkPng(80,40); rdSet(")

# 칸 글꼴: 가 · 다 = Nanum Gothic(가장 많음 → style.face) · 나 = Pretendard(칸 face) · 라 = 글꼴 없음(표 글꼴을 따름)
TBLF = ("<table><tr><td style=\"font-family:'Nanum Gothic',sans-serif\">가</td><td style=\"font-family:Pretendard\">나</td></tr>"
        "<tr><td><span style=\"font-family:&quot;Nanum Gothic&quot;\">다</span></td><td>라</td></tr></table>")
DEFS = "const TBLF=%s, TSVF='가\\t나\\n다\\t라';\nconst WEB='<table><tr><td>웹1</td><td>웹2</td></tr><tr><td>웹3</td><td>웹4</td></tr></table>', WEBT='웹1\\t웹2\\n웹3\\t웹4';\n" % json.dumps(TBLF, ensure_ascii=False)
DEFS += "const cellOf=(t,r,c)=>{const x=t.rows[r].cells[c];return x&&typeof x==='object'?x:{v:x};}; const ffIs=(ff,n)=>String(ff).replace(/[\"']/g,'').startsWith(n+',');\n"

S_STEPS = [
    ("① 글꼴 섞인 HTML 표(Excel 꼴) Ctrl+V → 표 객체 · face 없음(덱 글꼴 - DR-P48 그대로) · 실행 취소",
     r"""await goS(2); await esc(); const ids0=ids(); const pd=await pasteEv({p:TSVF,h:TBLF},document.body); const nw=newEls(ids0); const t=nw[0];
const ok=nw.length===1&&t.type==='table-obj'&&!/"face"/.test(J(t)); await undo(); const back=ids().length===ids0.length;
return (pd&&ok&&back)||J({pd,nw,back});"""),
    ("② Ctrl+Alt+V(글꼴 있는 표) → 단추 default · face('원본 글꼴 유지') · picture · text - face 가 표로 바로 다음",
     r"""await goS(2); await esc(); rdSet({'text/html':TBLF,'text/plain':TSVF}); altV(); const op=await until(()=>dlg(),4000); const bs=dlgBtns();
const lab=(q('.nxc-back .nxc-list button[data-v="face"]')||{}).textContent||''; KD('Escape'); await w(400); const closed=!dlg();
return (!!op&&bs[0]==='default'&&bs[1]==='face'&&bs.includes('text')&&/원본 글꼴 유지/.test(lab)&&closed)||J({op:!!op,bs,lab,closed});"""),
    ("③ [원본 글꼴 유지] → 표 객체 style.face = 가장 많은 글꼴(Nanum Gothic) · 다른 칸(나)만 칸 face Pretendard · 글꼴 없는 칸(라)은 face 없음 · .rs-cell 글꼴이 '이름', … 로 시작 · 실행 취소 한 번",
     r"""await goS(2); await esc(); const ids0=ids(); rdSet({'text/html':TBLF,'text/plain':TSVF}); altV(); const ok0=await pick('face'); await w(300); const nw=newEls(ids0); const t=nw[0]||{};
const st=(t.style||{}).face, c00=cellOf(t,0,0), c01=cellOf(t,0,1), c10=cellOf(t,1,0), c11=cellOf(t,1,1);
const cs=[...((E(t.id)||document).querySelectorAll('.rs-cell'))].map(e=>getComputedStyle(e).fontFamily||e.style.fontFamily||'');
const ffn=(i)=>{const e=(E(t.id)||document).querySelectorAll('.rs-cell')[i];if(!e)return '';const f=[e,...e.querySelectorAll('*')].map(x=>x.style.fontFamily).find(Boolean);return f||getComputedStyle(e).fontFamily;};
const ok=ok0&&nw.length===1&&t.type==='table-obj'&&st==='Nanum Gothic'&&!c00.face&&c01.face==='Pretendard'&&!c10.face&&!c11.face&&ffIs(ffn(0),'Nanum Gothic')&&ffIs(ffn(1),'Pretendard');
await undo(); const back=ids().length===ids0.length;
return (ok&&back)||J({ok0,n:nw.length,type:t.type,st,cells:[c00,c01,c10,c11],ff:[ffn(0),ffn(1)],back});"""),
    ("④a 글꼴 없는 웹 표 Ctrl+Alt+V → 단추 default · picture · text 그대로(face 없음)",
     r"""await goS(2); await esc(); rdSet({'text/html':WEB,'text/plain':WEBT}); altV(); const op=await until(()=>dlg(),4000); const bs=dlgBtns(); KD('Escape'); await w(400);
return (!!op&&!bs.includes('face')&&bs[0]==='default'&&!dlg())||J({op:!!op,bs});"""),
    ("⑤ 저장 → PPTX 내보내기 한 장의 표 칸 a:latin typeface = Nanum Gothic · Pretendard(원본 글꼴 유지로 붙인 표 · 끝에 지움)",
     r"""await goS(2); await esc(); const ids0=ids(); rdSet({'text/html':TBLF,'text/plain':TSVF}); altV(); await pick('face'); await w(300); const t=newEls(ids0)[0]||{};
await until(()=>!S.dirty,8000); await w(900);
const r=await (await fetch('/api/export/zclface',{method:'POST'})).json(); if(!r.url){await undo();return 'export '+J(r);}
const buf=await (await fetch(r.url,{cache:'no-store'})).arrayBuffer();
const zipRead=async(buf,name)=>{const u=new Uint8Array(buf),dv=new DataView(buf);let e=u.length-22;while(e>=0&&dv.getUint32(e,true)!==0x06054b50)e--;if(e<0)return null;let p=dv.getUint32(e+16,true);const n=dv.getUint16(e+10,true);
  for(let i=0;i<n;i++){const m=dv.getUint16(p+10,true),cs=dv.getUint32(p+20,true),fl=dv.getUint16(p+28,true),xl=dv.getUint16(p+30,true),cl=dv.getUint16(p+32,true),lo=dv.getUint32(p+42,true);const nm=new TextDecoder().decode(u.subarray(p+46,p+46+fl));
    if(nm===name){const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true),data=u.subarray(s0,s0+cs);if(m===0)return new TextDecoder().decode(data);return await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();}p+=46+fl+xl+cl;}return null;};
const xml=await zipRead(buf,'ppt/slides/slide2.xml')||''; const tbl=xml.slice(xml.indexOf('<a:tbl>'));
const ok=tbl.includes('<a:latin typeface="Nanum Gothic"')&&tbl.includes('<a:latin typeface="Pretendard"')&&tbl.includes('<a:ea typeface="Pretendard"');
await undo(); await until(()=>!S.dirty,8000); const back=ids().length===ids0.length;
return (ok&&back)||J({type:t.type,n:xml.length,hasTbl:xml.includes('<a:tbl>'),faces:[...new Set((tbl.match(/typeface="[^"]*"/g)||[]))].slice(0,10),back});"""),
    ("⑥ 실행 취소 - [원본 글꼴 유지] 붙인 표가 Ctrl+Z 한 번에 사라지고 다시 실행(Ctrl+Y)으로 돌아옴(face 그대로)",
     r"""await goS(2); await esc(); const ids0=ids(); rdSet({'text/html':TBLF,'text/plain':TSVF}); altV(); await pick('face'); await w(300); const t=newEls(ids0)[0]||{}; const j=J(t);
KD('z',{ctrlKey:true,code:'KeyZ'}); await w(450); const gone=ids().length===ids0.length; KD('y',{ctrlKey:true,code:'KeyY'}); await w(450); const t2=els().find(e=>e.id===t.id); const again=!!t2&&J(t2)===j;
await undo(); await until(()=>!S.dirty,8000); await w(300); return (gone&&again&&ids().length===ids0.length)||J({gone,again,t:j.slice(0,200)});"""),
]

P_STEP = ("④b 페이지 Ctrl+Alt+V(글꼴 있는 표) → 단추 default · text 그대로(그림 없는 클립 · 원본 글꼴 유지 없음 - 슬라이드만)",
          r"""await esc(); await caretIn('b02',0); rdSet({'text/html':TBLF,'text/plain':TSVF}); altV(); const op=await until(()=>dlg(),3000); const bs=dlgBtns(); KD('Escape'); await w(400);
return (!!op&&J(bs)===J(['default','text']))||J({op:!!op,bs});""")
X_STEP = ("④c 시트 Ctrl+Alt+V(글꼴 있는 표) → 단추 default · fmt · formula · transpose · skip · text(그림 없는 클립 · 원본 글꼴 유지 없음 · 0.25.224 PG-165 서식만 · 수식만 · 행/열 바꿈 · 빈 칸 건너뛰기 더함)",
          r"""await focusG(24,4); rdSet({'text/html':TBLF,'text/plain':TSVF}); altV(ED()); const op=await until(()=>dlg(),3000); const bs=dlgBtns(); KD('Escape'); await w(400);
return (!!op&&J(bs)===J(['default','fmt','formula','transpose','skip','add','sub','mul','div','text']))||J({op:!!op,bs});""")

doc = {"base": "http://127.0.0.1:5667", "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "원본 글꼴 시험 문서 만들기(슬라이드 zclface · 페이지 zclfpage · 시트 zclfsheet - clipx 와 같은 꼴)", "js": make}]},
    {"url": "/studio/#zclface/2", "wait": 2500, "steps": [{"name": n, "js": SPRE + DEFS + "\n" + js} for n, js in S_STEPS]},
    {"url": "/studio/page.html?deck=zclfpage", "wait": 2500, "steps": [{"name": P_STEP[0], "js": PPRE + DEFS + "\n" + P_STEP[1]}]},
    {"url": "/studio/sheet.html?deck=zclfsheet", "wait": 2500, "steps": [{"name": X_STEP[0], "js": XPRE + DEFS + "\n" + X_STEP[1]}]},
]}
out = SC / "clipface_ui_test.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", out)
