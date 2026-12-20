# 0.26.11 붙여넣은 표 객체의 칸 선 = 칸 bd(개발 3cf37f4 · PG-134 ⑤ ⑥ · DR-P51) → studio/tests/scenarios/objpastebd_test.json
# 규칙: 슬라이드에 새 표 객체로 붙이는 칸 선은 덧씌우기 borders 가 아니라 칸 bd { 변: [색, 굵기 px, 종류?] } (NexaClip.bdCells · tableObj · studio.js tableObjEl).
#       고른 칸에 붙이기(cellsPasteBlock)는 붙인 칸 bd 의 변을 그 칸을 콕 집은 덧씌우기에서 뺀다(줄 전체 항목 · 다른 칸 항목은 남김) · 렌더 표 · 옛 문서(표 객체 + borders)는 그대로.
#   ①  Excel 꼴 HTML(칸마다 선이 다름 · 0,0 아래·오른 빨강 1.5pt · 1,1 아래·오른 파랑 1.5pt · 나머지 .5pt windowtext) → 새 표 객체 칸 bd · borders 없음 · 격자 켬 · 화면에서 아래 · 오른 변까지 보임
#   ②  Word 꼴 HTML(MsoTableGrid · 0,1 아래·오른 #C00000 2.25pt) → 칸 bd [#C00000, 3] · borders 없음 · 화면 3px
#   ③  페이지 표(c11 아래·오른 1.5pt #C00000 · c22 아래·오른 2.25pt 파랑 대시) 칸 범위 복사 → 슬라이드 → 칸 bd(대시는 셋째 자리) · 화면
#   ④  시트 B2:C3(B2 아래·오른 1.5pt 빨강 · C3 아래·오른 2.25pt 파랑 대시) 복사 → PowerPoint 고유 형식 본문(tableObj) 칸 bd · 슬라이드 붙이기 칸 bd · 화면
#   ⑤  옛 덧씌우기(borders)가 있는 격자 켠 표 객체 칸에 선 있는 칸(같은 슬라이드 다른 표의 칸 복사) 붙이기 → 그 칸의 겹친 변은 덧씌우기에서 빠지고 칸 bd 로 · 줄 전체 · 다른 칸 항목은 남음 / 선 없는 칸 붙이기 = 덧씌우기 그대로
#   ⑦  붙인 표(①)에 공용 테두리 창 - 한 변(아래)만 · '없음'(오른쪽) · '지우기'
#   ⑥  내보낸 PPTX 에 붙인 칸 선(lnB · lnR · 맞닿은 칸 같은 ln)
# 창에는 '이 변만'(each:<변>) 단추가 없다 - each 는 nexa_border_check 단위 시험만(cellBorderApply 직접). 여기의 '한 변만' = 창의 '아래'(그 변만 덧씌우기).
# 도우미는 다른 생성기의 산출물에서 떼어 온다(만들 때 읽음): 슬라이드 = clip224 PG-160a 앞부분 + tableedges SB · ZIP / 페이지 = clip224 PG-160b 앞부분 / 시트 = sheetbd ⑧a 앞부분.
#   그래서 clip224 · tableedges · sheetbd 생성기를 먼저 돌린 뒤 이것을 돌린다.
# 덱 = zopb(슬라이드) · zopbpg(페이지) · zopbsh(시트) - 이 시나리오 전용. 마지막 테두리 설정 · 복사 PNG 설정은 처음에 적어 두고 끝에 되돌린다.
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "objpastebd_test.json"


def step_of(name, prefix):
    d = json.loads((SC / name).read_text(encoding="utf-8"))
    for p in d["pages"]:
        for s in p["steps"]:
            if s["name"].startswith(prefix):
                return s["js"]
    raise SystemExit("없음 " + name + " " + prefix)


def cut(js, mark):
    i = js.find(mark); assert i > 0, mark; return js[:i]


# 슬라이드 앞부분(stub · goS · EL · E · undo · esc · pasteWait · undoTo · keep/load · up · srt)
SLP_TE = cut(step_of("clip224_ui_test.json", "PG-160a"), "\nawait goS(1);").replace("zc24slide", "zte") + "\n"
SLP = cut(step_of("clip224_ui_test.json", "PG-160a"), "\nawait goS(1);").replace("zc24slide", "zopb") + "\n"
# 창 · 칸 고르기 · 칸 div · 계산 스타일(SD · is · near · none · RED · BLUE) = tableedges SB
TE1 = step_of("tableedges_test.json", "① ")
assert TE1.startswith(SLP_TE)
SB = TE1[len(SLP_TE):TE1.index("await goS(1); await esc(); await w(200); const a=SD('e1',0,0)")]
# PPTX 풀기(files · txt · grid · NOF) = tableedges ⑥
TE6 = step_of("tableedges_test.json", "⑥ ")
ZIP = TE6[TE6.index("\nconst ex=await"):TE6.index("const g1=grid(")].replace("/api/export/zte", "/api/export/zopb")
assert "/api/export/zopb" in ZIP
# 페이지 앞부분(rngCopy · caretIn · tables · keep)
PGP = cut(step_of("clip224_ui_test.json", "PG-160b"), "\nconst c=load('TB160')") + "\n"
# 시트 앞부분(COMMON stub(__CN) · SH0 - sel · ED · copyEv · snap)
SHP = cut(step_of("sheetbd_test.json", "⑧a"), "const s0=snap(); await sel(1,1,2,2); await last(")

# 이 시나리오의 슬라이드 도우미 - cbd = 표 객체 칸 bd 를 [행, 열, 변, 색(대문자), 굵기, 종류?] 목록으로 · has = 꼭 있어야 할 것 + 허용(맞닿은 이웃의 같은 선)만
SX = r"""
const GREEN='rgb(0, 255, 0)', DRED='rgb(192, 0, 0)';
const cbd=(t)=>{const o=[];((t&&t.rows)||[]).forEach((r,i)=>((r&&r.cells)||[]).forEach((x,j)=>{if(x&&typeof x==='object'&&x.bd&&typeof x.bd==='object') for(const k of Object.keys(x.bd)){const v=x.bd[k]; if(Array.isArray(v)) o.push([i,j,k,up(v[0]),...v.slice(1)]);}}));return o;};
const has=(bs,need,allow)=>{const A=new Set([...need,...(allow||[])].map(x=>J(x))), B=new Set(bs.map(x=>J(x))); return need.every(x=>B.has(J(x)))&&bs.every(x=>A.has(J(x)));};
const NT=async(c)=>{await esc(); localStorage.removeItem('nexa-clip'); const r=await pasteWait(c,1,8000); const t=r.nw.find(e=>e.type==='table-obj')||{}; await w(300); return {...r,t};};
"""
SL0 = SLP + SB + SX

RD2 = "['#FF0000',2]"
SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const RD=['#FF0000',2];
const sl={title:'붙여넣은 표 칸 선',slides:[
 {id:'s1',elements:[]},
 {id:'s2',elements:[
   {id:'eo',type:'table-obj',x:60,y:60,w:400,h:120,cols:[{w:1},{w:1}],style:{gridLines:true,header:false},borders:[[0,0,'TBLR','#00FF00',1],[null,0,'L','#0000FF',1],[1,1,'T','#00FF00',1]],rows:[{cells:['a','b']},{cells:['c','d']}]},
   {id:'es',type:'table-obj',x:60,y:340,w:400,h:120,cols:[{w:1},{w:1}],style:{gridLines:true,header:false},rows:[{cells:[{v:'x',bd:{B:RD,R:RD}},'y']},{cells:['z','w']}]}]},
 {id:'s3',elements:[]}]};
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version;
const P=(id,t)=>({id,type:'p',runs:[{t}]});
const CB=(id,t,border)=>({id,...(border?{border}:{}),blocks:[P('q'+id,t)]});
const RB={bottom:{w:1.5,c:'#C00000'},right:{w:1.5,c:'#C00000'}}, BB={bottom:{w:2.25,c:'#0000FF',dash:'dash'},right:{w:2.25,c:'#0000FF',dash:'dash'}};
const pg={...tp,id:'zopbpg',title:'붙여넣은 표 칸 선 페이지',objects:[],blocks:[P('p01','첫'),P('p02','둘'),
 {id:'tpb',type:'table',cols:[50,50],rows:[{id:'r0',cells:[CB('c11','가',RB),CB('c12','나')]},{id:'r1',cells:[CB('c21','다'),CB('c22','라',BB)]}]},P('p03','셋')]};
const sh={id:'zopbsh',title:'붙여넣은 표 칸 선 시트',kind:'sheet',slides:[],sheets:[{id:'t01',name:'S',cells:{
 B2:{v:'가',bd:{b:{c:'#FF0000',w:1.5},r:{c:'#FF0000',w:1.5}}},C2:'나',B3:'다',C3:{v:'라',bd:{b:{c:'#0000FF',w:2.25,dash:'dash'},r:{c:'#0000FF',w:2.25,dash:'dash'}}}}}]};
const a=await put('zopb',sl), b=await put('zopbpg',pg), c=await put('zopbsh',sh);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
if(localStorage.getItem('zopb_last')==null) localStorage.setItem('zopb_last', localStorage.getItem('nexa-last-colors')==null?'\u0000':localStorage.getItem('nexa-last-colors'));
if(localStorage.getItem('zopb_png')==null) localStorage.setItem('zopb_png', localStorage.getItem('nexa-clipPng')==null?'\u0000':localStorage.getItem('nexa-clipPng'));
localStorage.setItem('nexa-clipPng','0');
return a===200&&b===200&&c===200||JSON.stringify({a,b,c});"""

# ---------------------------------------------------------------- 밖에서 온 HTML(가짜 클립보드)
XS = ".5pt solid windowtext"
def xtd(t, top=XS, right=XS, bottom=XS, left=XS):
    return f'<td style="border-top:{top};border-right:{right};border-bottom:{bottom};border-left:{left}">{t}</td>'
R15, B15 = "1.5pt solid #FF0000", "1.5pt solid #0000FF"
XL_HTML = ('<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet>'
           '<meta name=Generator content="Microsoft Excel 15"></head><body><!--StartFragment--><table border=0 cellpadding=0 cellspacing=0>'
           '<tr>' + xtd("가", right=R15, bottom=R15) + xtd("나", left=R15) + '</tr>'
           '<tr>' + xtd("다", top=R15) + xtd("라", right=B15, bottom=B15) + '</tr></table><!--EndFragment--></body></html>')
XL_TSV = "가\t나\r\n다\t라\r\n"
PAD = "padding:0cm 5.4pt 0cm 5.4pt"
WD_HTML = ('<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta name=ProgId content=Word.Document>'
           '<meta name=Generator content="Microsoft Word 15"></head><body><!--StartFragment-->'
           "<table class=MsoTableGrid border=1 cellspacing=0 cellpadding=0 style='border-collapse:collapse;border:none;mso-border-alt:solid windowtext .5pt'>"
           f"<tr><td width=200 valign=top style='width:150pt;border:solid windowtext 1.0pt;{PAD}'><p class=MsoNormal>워드가</p></td>"
           f"<td width=200 valign=top style='width:150pt;border:solid windowtext 1.0pt;border-left:none;border-bottom:solid #C00000 2.25pt;border-right:solid #C00000 2.25pt;{PAD}'><p class=MsoNormal>워드나</p></td></tr>"
           f"<tr><td width=200 valign=top style='width:150pt;border:solid windowtext 1.0pt;border-top:none;{PAD}'><p class=MsoNormal>워드다</p></td>"
           f"<td width=200 valign=top style='width:150pt;border-top:none;border-left:none;border-bottom:solid windowtext 1.0pt;border-right:solid windowtext 1.0pt;{PAD}'><p class=MsoNormal>워드라</p></td></tr>"
           "</table><!--EndFragment--></body></html>")
WD_TSV = "워드가\t워드나\r\n워드다\t워드라\r\n"
XL = "{p:" + json.dumps(XL_TSV) + ",h:" + json.dumps(XL_HTML, ensure_ascii=False) + "}"
WD = "{p:" + json.dumps(WD_TSV, ensure_ascii=False) + ",h:" + json.dumps(WD_HTML, ensure_ascii=False) + "}"

# 기대(①): 0,0 아래·오른 빨강 2px · 1,1 아래·오른 파랑 2px · 맞닿은 이웃의 같은 선(0,1 L · 1,0 T)은 허용
XL_NEED = "[[0,0,'B','#FF0000',2],[0,0,'R','#FF0000',2],[1,1,'B','#0000FF',2],[1,1,'R','#0000FF',2]]"
XL_ALLOW = "[[0,1,'L','#FF0000',2],[1,0,'T','#FF0000',2]]"
# 기대(③ · ④): 0,0 아래·오른 2px · 1,1 아래·오른 3px 대시 · 이웃 같은 선 허용
def need2(c0):
    return f"[[0,0,'B','{c0}',2],[0,0,'R','{c0}',2],[1,1,'B','#0000FF',3,'dash'],[1,1,'R','#0000FF',3,'dash']]"
def allow2(c0):
    return f"[[0,1,'L','{c0}',2],[1,0,'T','{c0}',2]]"

# 화면: 새 표 id 로 0,0 · 1,1 아래 · 오른 변 굵기 · 색(격자 켠 표에서도 보임)
def seen(c0, w0, c1, w1):
    return ("const a=SD(t.id,0,0), d=SD(t.id,1,1); const vis=!!a&&!!d&&is(a.B," + w0 + "," + c0 + ")&&is(a.R," + w0 + "," + c0 + ")&&is(d.B," + w1 + "," + c1 + ")&&is(d.R," + w1 + "," + c1 + ");\n")

SL = [
    ("① Excel 꼴 HTML(0,0 아래·오른 빨강 1.5pt · 1,1 아래·오른 파랑 1.5pt · 나머지 .5pt windowtext) → 슬라이드 1 Ctrl+V → 새 표 객체 · 격자 켬 · style.rule #000000 · 칸 bd = 0,0 {B,R: [#FF0000, 2]} · 1,1 {B,R: [#0000FF, 2]}(이웃 같은 선 0,1 L · 1,0 T 허용) · borders 키 없음 · 화면 0,0 · 1,1 아래 · 오른 변 2px 그 색 · 실행 취소",
     SL0 + "await goS(1); const {pd,nw,ids0,t}=await NT(" + XL + "); if(!t.id) return J({pd,nw:nw.map(e=>e.type)}); const bs=cbd(t);\n"
     "const okM=t.style&&t.style.gridLines===true&&up(t.style.rule)==='#000000'&&!('borders' in t)&&has(bs," + XL_NEED + "," + XL_ALLOW + ");\n"
     + seen("RED", "2", "BLUE", "2") +
     "const back=await undoTo(ids0); return (pd&&okM&&vis&&back)||J({pd,okM,vis,style:t.style,cbd:bs,borders:t.borders,a,d,back});"),
    ("② Word 꼴 HTML(MsoTableGrid · 1pt windowtext · 0,1 아래·오른 #C00000 2.25pt) → 새 표 객체 · 칸 bd 0,1 {B,R: [#C00000, 3]} · #C00000 선은 0,1 B·R(+ 이웃 1,1 T 허용)뿐 · borders 키 없음 · 화면 0,1 아래 · 오른 3px #C00000 · 실행 취소",
     SL0 + "await goS(1); const {pd,nw,ids0,t}=await NT(" + WD + "); if(!t.id) return J({pd,nw:nw.map(e=>e.type)}); const bs=cbd(t), red=bs.filter(x=>x[3]==='#C00000');\n"
     "const okM=t.style&&t.style.gridLines===true&&!('borders' in t)&&has(red,[[0,1,'B','#C00000',3],[0,1,'R','#C00000',3]],[[1,1,'T','#C00000',3]]);\n"
     "const b=SD(t.id,0,1); const vis=!!b&&is(b.B,3,DRED)&&is(b.R,3,DRED);\n"
     "const back=await undoTo(ids0); return (pd&&okM&&vis&&back)||J({pd,okM,vis,style:t.style,cbd:bs,borders:t.borders,b,back});"),
    ("③b 페이지 표 칸 범위(OPP) → 슬라이드 1 Ctrl+V → 새 표 객체 · 칸 bd 0,0 {B,R: [#C00000, 2]} · 1,1 {B,R: [#0000FF, 3, dash]}(이웃 같은 선 허용) · 다른 선 없음 · borders 키 없음 · 화면 아래 · 오른 변 · 실행 취소",
     SL0 + "const c=load('OPP'); if(!c) return 'no OPP'; await goS(1); await esc(); const r=await pasteWait(c,1,8000); const t=r.nw.find(e=>e.type==='table-obj')||{}; await w(300); if(!t.id) return J({pd:r.pd,nw:r.nw.map(e=>e.type)}); const bs=cbd(t);\n"
     "const okM=t.style&&t.style.gridLines===true&&!('borders' in t)&&has(bs," + need2("#C00000") + "," + allow2("#C00000") + ");\n"
     + seen("DRED", "2", "BLUE", "3") +
     "const back=await undoTo(r.ids0); return (r.pd&&okM&&vis&&back)||J({pd:r.pd,okM,vis,style:t.style,cbd:bs,borders:t.borders,a,d,back});"),
    ("④b 시트 범위(OPX) → 슬라이드 1 Ctrl+V → 새 표 객체 · 칸 bd 0,0 {B,R: [#FF0000, 2]} · 1,1 {B,R: [#0000FF, 3, dash]}(이웃 같은 선 허용) · 다른 선 없음(빈 선 '' 0 은 허용) · 격자 · rule 없음(PG-202 - 모든 자리에 보이는 선이 아니면 표 선으로 올리지 않음) · borders 키 없음 · 화면 아래 · 오른 변 · 실행 취소",
     SL0 + "const c=load('OPX'); if(!c) return 'no OPX'; await goS(1); await esc(); const r=await pasteWait(c,1,8000); const t=r.nw.find(e=>e.type==='table-obj')||{}; await w(300); if(!t.id) return J({pd:r.pd,nw:r.nw.map(e=>e.type)}); const bs=cbd(t);\n"
     "const okM=t.style&&!t.style.gridLines&&!t.style.rule&&!('borders' in t)&&bs.filter(x=>x[3]==='').every(x=>x[4]===0)&&has(bs.filter(x=>x[3]!=='')," + need2("#FF0000") + "," + allow2("#FF0000") + ");\n"
     + seen("RED", "2", "BLUE", "3") +
     "const back=await undoTo(r.ids0); return (r.pd&&okM&&vis&&back)||J({pd:r.pd,okM,vis,style:t.style,cbd:bs,borders:t.borders,a,d,back});"),
    ("⑤a 옛 덧씌우기 표 객체 eo(격자 켬 · borders [0,0,TBLR,초록] · [null,0,L,파랑] · [1,1,T,초록]) 0,0 에 es 0,0 칸(칸 bd 아래·오른 빨강 2) 복사 → 붙이기 → eo 0,0 칸 bd 에 B·R 빨강 · 0,0 을 콕 집은 항목에서 붙인 bd 의 변이 빠짐 · [null,0,L,파랑] · [1,1,T,초록] 그대로 · 새 요소 없음 · 화면 0,0 아래·오른 빨강 2 · 왼쪽 파랑 1(줄 전체 항목) · 실행 취소 1회로 처음",
     SL0 + "await goS(2); const s0=J(EL('eo')); if(!await selT('es')) return 'no select es'; await tapCell('es',0,0); const k1=keys(); window.__W=[]; const c=await copyEv(); const rec=LSC()||{};\n"
     "if(!await selT('eo')) return 'no select eo'; await tapCell('eo',0,0); const k2=keys(); const ids0=ids(); const pd=await pasteEv(c,document.body); await w(400); const el=EL('eo'), c00=el.rows[0].cells[0], bd=(c00&&typeof c00==='object'&&c00.bd)||{};\n"
     "const ks=Object.keys(bd).join(''), bs=el.borders||[]; const mine=bs.filter(x=>x[0]===0&&x[1]===0);\n"
     "const okM=J(bd.B)===J(" + RD2 + ")&&J(bd.R)===J(" + RD2 + ")&&mine.every(x=>![...String(x[2])].some(s=>ks.includes(s)))&&bs.some(x=>J(x)===J([null,0,'L','#0000FF',1]))&&bs.some(x=>J(x)===J([1,1,'T','#00FF00',1]))&&newEls(ids0).length===0;\n"
     "const a=SD('eo',0,0); const vis=!!a&&is(a.B,2,RED)&&is(a.R,2,RED)&&is(a.L,1,BLUE);\n"
     "await undo(1); await w(300); const back=J(EL('eo'))===s0;\n"
     "return (c.pd&&rec.part==='cells'&&J(k1)===J(['0,0'])&&J(k2)===J(['0,0'])&&pd&&okM&&vis&&back)||J({k1,k2,part:rec.part,pd,c00,borders:bs,a,back});"),
    ("⑤b 선 없는 칸(es 1,1 'w') 을 eo 0,0 에 붙이기 → eo borders 그대로(지울 변 없음) · 0,0 칸 bd 없음 · 실행 취소 1회로 처음",
     SL0 + "await goS(2); const s0=J(EL('eo')), b0=J(EL('eo').borders); if(!await selT('es')) return 'no select es'; await tapCell('es',1,1); const c=await copyEv();\n"
     "if(!await selT('eo')) return 'no select eo'; await tapCell('eo',0,0); const pd=await pasteEv(c,document.body); await w(400); const el=EL('eo'), c00=el.rows[0].cells[0];\n"
     "const ok=pd&&J(el.borders)===b0&&!(c00&&typeof c00==='object'&&c00.bd)&&(typeof c00==='object'?c00.v:c00)==='w';\n"
     "await undo(1); await w(300); const back=J(EL('eo'))===s0; return (ok&&back)||J({pd,c00,borders:el.borders,back});"),
    ("⑦a 붙인 표(①) 0,0 에 테두리 창 '아래'만 1.5pt 파랑 → 덧씌우기 [0,0,B,#0000FF,2] 하나 · 칸 bd B·R 빨강 그대로 · 화면 0,0 아래 = 파랑 2 · 오른 = 빨강 2(붙인 선 남음) · 실행 취소로 처음",
     SL0 + "await goS(1); const {pd,ids0,t}=await NT(" + XL + "); if(!t.id) return J({pd}); if(!await selT(t.id)) return 'no select'; await tapCell(t.id,0,0); const ks=keys();\n"
     "const st=await viaDlg(OPEN,{where:'bottom',w:1.5,c:'#0000FF',dash:'solid'}); await w(300); const el=EL(t.id), bs=el.borders||[], c00=el.rows[0].cells[0];\n"
     "const okM=bs.length===1&&bs[0][0]===0&&bs[0][1]===0&&bs[0][2]==='B'&&up(bs[0][3])==='#0000FF'&&+bs[0][4]===2&&bs[0].length===5&&J(c00.bd&&c00.bd.B)===J(" + RD2 + ")&&J(c00.bd&&c00.bd.R)===J(" + RD2 + ");\n"
     "const a=SD(t.id,0,0); const vis=!!a&&is(a.B,2,BLUE)&&is(a.R,2,RED);\n"
     "const back=await undoTo(ids0); return (J(ks)===J(['0,0'])&&typeof st==='object'&&okM&&vis&&back)||J({ks,st,borders:bs,c00,a,back});"),
    ("⑦b 붙인 표(①) 0,0 에 테두리 창 모양 '없음' · 오른쪽 → 덧씌우기 [0,0,R,'',0] · 화면 0,0 오른쪽 · 0,1 왼쪽 선 없음 · 붙인 아래 변(빨강 2)은 남음 · 실행 취소로 처음",
     SL0 + "await goS(1); const {pd,ids0,t}=await NT(" + XL + "); if(!t.id) return J({pd}); if(!await selT(t.id)) return 'no select'; await tapCell(t.id,0,0); const ks=keys();\n"
     "const st=await viaDlg(OPEN,{where:'right',w:1.5,c:'#FF0000',dash:'none'}); await w(300); const el=EL(t.id), bs=el.borders||[];\n"
     "const okM=bs.some(x=>x[0]===0&&x[1]===0&&String(x[2]).includes('R')&&+x[4]===0);\n"
     "const a=SD(t.id,0,0), b=SD(t.id,0,1); const vis=!!a&&!!b&&none(a.R)&&none(b.L)&&is(a.B,2,RED);\n"
     "const back=await undoTo(ids0); return (J(ks)===J(['0,0'])&&typeof st==='object'&&st.dash==='none'&&okM&&vis&&back)||J({ks,st,borders:bs,a,b,back});"),
    ("⑦d 붙인 표(①) 0,0 에 테두리 창 '아래'만 0.75pt(1px) 파랑 - 이웃 1,0 T 는 붙인 빨강 2(더 굵음) → 덧씌우기 [0,0,B,#0000FF,1] · 이웃 1,0 칸 bd T 지워짐(9c8a79f) · 0,0 칸 bd R 빨강 그대로 · 화면 0,0 아래 = 파랑 1(굵은 이웃에 지지 않음) · 1,0 위 선 따로 안 그림 · 오른 = 빨강 2 · 실행 취소로 처음",
     SL0 + "await goS(1); const {pd,ids0,t}=await NT(" + XL + "); if(!t.id) return J({pd}); if(!await selT(t.id)) return 'no select'; await tapCell(t.id,0,0); const ks=keys();\n"
     "const st=await viaDlg(OPEN,{where:'bottom',w:0.75,c:'#0000FF',dash:'solid'}); await w(300); const el=EL(t.id), bs=el.borders||[], c00=el.rows[0].cells[0], c10=el.rows[1].cells[0];\n"
     "const okM=bs.some(x=>x[0]===0&&x[1]===0&&String(x[2]).includes('B')&&up(x[3])==='#0000FF'&&+x[4]===1)&&!(c10&&typeof c10==='object'&&c10.bd&&c10.bd.T)&&J(c00.bd&&c00.bd.R)===J(" + RD2 + ");\n"
     "const a=SD(t.id,0,0), e=SD(t.id,1,0); const vis=!!a&&!!e&&is(a.B,1,BLUE)&&is(a.R,2,RED)&&!(e.T&&e.T.c===RED);\n"
     "const back=await undoTo(ids0); return (J(ks)===J(['0,0'])&&typeof st==='object'&&okM&&vis&&back)||J({ks,st,borders:bs,c00,c10,a,e,back});"),
    ("⑦c 붙인 표(①) 0,0 에 테두리 창 '지우기' → 0,0 칸 bd 없음 · 맞닿은 이웃(0,1 L · 1,0 T)의 붙인 변도 없음 · borders 없음 · 1,1 칸 bd(파랑) 그대로 · 화면 0,0 아래 · 오른 = 격자 1px(빨강 아님) · 실행 취소로 처음",
     SL0 + "await goS(1); const {pd,ids0,t}=await NT(" + XL + "); if(!t.id) return J({pd}); if(!await selT(t.id)) return 'no select'; await tapCell(t.id,0,0); const ks=keys();\n"
     "const st=await viaDlg(OPEN,{where:'clear',w:1.5,c:'#FF0000',dash:'solid'}); await w(300); const el=EL(t.id), bs=cbd(el);\n"
     "const okM=!el.borders&&!bs.some(x=>(x[0]===0&&x[1]===0)||(x[0]===0&&x[1]===1&&x[2]==='L')||(x[0]===1&&x[1]===0&&x[2]==='T'))&&bs.some(x=>J(x)===J([1,1,'B','#0000FF',2]))&&bs.some(x=>J(x)===J([1,1,'R','#0000FF',2]));\n"
     "const a=SD(t.id,0,0); const vis=!!a&&near(a.B,1)&&a.B.c!==RED&&near(a.R,1)&&a.R.c!==RED;\n"
     "const back=await undoTo(ids0); return (J(ks)===J(['0,0'])&&typeof st==='object'&&okM&&vis&&back)||J({ks,st,borders:el.borders,cbd:bs,a,back});"),
    ("⑥ 내보낸 PPTX - 슬라이드 3 에 ① 붙이고 저장 → slide3.xml 표 0,0 lnB · lnR = FF0000 w 19050(2px) · 1,1 lnB · lnR = 0000FF 19050 · 맞닿은 칸 같은 ln(0,0 B = 1,0 T · 0,0 R = 0,1 L) · 실행 취소",
     SL0 + "await goS(3); const {pd,ids0,t}=await NT(" + XL + "); if(!t.id) return J({pd}); await esc(); await until(()=>!S.dirty,10000); await w(500);" + ZIP +
     "const g=grid(await txt('ppt/slides/slide3.xml')); if(!g) return J({files:Object.keys(files).length,g:false});\n"
     "const L=(v,c)=>!!v&&/w=\"19050\"/.test(v)&&new RegExp(c,'i').test(v);\n"
     "const ok=L(g[0][0].B,'FF0000')&&L(g[0][0].R,'FF0000')&&L(g[1][1].B,'0000FF')&&L(g[1][1].R,'0000FF')&&g[1][0].T===g[0][0].B&&g[0][1].L===g[0][0].R;\n"
     "const back=await undoTo(ids0); await until(()=>!S.dirty,10000); return (pd&&ok&&back)||J({pd,c00:g[0][0],c01L:g[0][1].L,c10T:g[1][0].T,c11:g[1][1],back});"),
    ("  (정리) 마지막 테두리 설정 · 복사 PNG 설정 · 클립 기록 되돌림",
     r"""const R=(k,s)=>{const v=localStorage.getItem(s); if(v==null) return; if(v==='\u0000') localStorage.removeItem(k); else localStorage.setItem(k,v); localStorage.removeItem(s);};
R('nexa-last-colors','zopb_last'); R('nexa-clipPng','zopb_png'); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
await until(()=>!NexaStudioLink.S.dirty,10000); return 'ok';""", True),
]

PG = [
    ("③a 페이지 표 tpb 네 칸(c11 아래·오른 1.5pt #C00000 · c22 아래·오른 2.25pt 파랑 대시) 칸 범위 복사 → 클립보드 HTML 에 1.5pt solid #C00000 · 2.25pt dashed #0000FF · 보관 OPP",
     PGP + "const c=await rngCopy('tpb',['c11','c12','c21','c22']); keep('OPP',c); return c.pd&&/1\\.5pt solid #C00000/i.test(c.h)&&/2\\.25pt dashed #0000FF/i.test(c.h)||J({pd:c.pd,h:(c.h||'').slice(-900)});"),
]

SH = [
    ("④a 시트 B2:C3(B2 아래·오른 1.5pt 빨강 · C3 아래·오른 2.25pt 파랑 대시) 복사 → PowerPoint 고유 형식 본문(clip-native · 가짜) els[0] = table-obj · 칸 bd 0,0 {B,R: [#FF0000, 2]} · 1,1 {B,R: [#0000FF, 3, dash]}(이웃 같은 선 허용) · borders 키 없음 · 보관 OPX",
     SHP + r"""const up=(v)=>String(v||'').toUpperCase();
const cbd=(t)=>{const o=[];((t&&t.rows)||[]).forEach((r,i)=>((r&&r.cells)||[]).forEach((x,j)=>{if(x&&typeof x==='object'&&x.bd&&typeof x.bd==='object') for(const k of Object.keys(x.bd)){const v=x.bd[k]; if(Array.isArray(v)) o.push([i,j,k,up(v[0]),...v.slice(1)]);}}));return o;};
const has=(bs,need,allow)=>{const A=new Set([...need,...(allow||[])].map(x=>J(x))), B=new Set(bs.map(x=>J(x))); return need.every(x=>B.has(J(x)))&&bs.every(x=>A.has(J(x)));};
window.__CN=[]; await sel(1,1,2,2); ED().focus(); await w(100); const c=await copyEv(ED()); await until(()=>(window.__CN||[]).length,4000);
sessionStorage.setItem('clipx_OPX',J({c:{p:c.p,h:c.h},rec:localStorage.getItem('nexa-clip')}));
const nb=(window.__CN||[])[0], el=nb&&(nb.els||[])[0], bs=cbd(el);
const okN=!!el&&el.type==='table-obj'&&!('borders' in el)&&has(bs,""" + need2("#FF0000") + "," + allow2("#FF0000") + r""");
return (c.pd&&okN)||J({pd:c.pd,native:el?{type:el.type,cbd:bs,borders:el.borders}:nb,h:(c.h||'').slice(0,600)});"""),
]


def steps(lst):
    out = []
    for x in lst:
        s = {"name": x[0], "js": x[1]}
        if len(x) > 2 and x[2]:
            s["dump"] = True
        out.append(s)
    return out


doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - zopb(1 빈 장 · 2 옛 덧씌우기 표 객체 eo + 칸 bd 원본 es · 3 빈 장) · zopbpg(페이지 표 tpb) · zopbsh(시트 B2 · C3 칸 선) · 마지막 설정 · 복사 PNG 끔", "js": SETUP}]},
    {"url": "/studio/page.html?deck=zopbpg", "wait": 3000, "steps": steps(PG)},
    {"url": "/studio/sheet.html?deck=zopbsh", "wait": 3000, "steps": steps(SH)},
    {"url": "/studio/#zopb/1", "wait": 3000, "steps": steps(SL)},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
