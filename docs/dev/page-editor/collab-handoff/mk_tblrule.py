# PG-202 붙여넣은 표 선 - 빈 자리가 있을 때만 rule 없이 칸 선(개발 1c2180b · 2bba55d) → studio/tests/scenarios/tblrule_test.json
# 규칙: NexaClip.bdEdges(cells) → {any, all, one}(맞닿은 두 변을 합친 '보이는 선'). htmlTable 은 any && !all 일 때만 rule = null →
#       studio.js tableObjEl 이 격자(gridLines)를 끄고 선 있는 변만 칸 bd · 아래 선 없는 칸은 B ["", 0](본문 행 아래 기본 선을 이긴다).
#       모든 자리에 선이 있으면 전처럼 rule = 가장 많은 색 + 다른 변만 bd · 선이 하나도 없으면 전과 같음. 범위 = 슬라이드 붙여넣기(여기서는 Ctrl+V).
#   ①  웹 표 2×2 - 한 칸(0,0)에만 border:1px solid red → 격자 끔 · rule 없음 · 0,0 네 변 빨강 1 · 나머지 칸 bd = {B:["",0]} · 화면 0,0 둘레만 빨강 · 다른 자리 선 없음
#   ②  Word 기본 표(MsoTableGrid · 모든 칸 solid windowtext 1pt · 맞닿은 변 한쪽 none) → 격자 켬 · rule #000000 · 칸 bd 에 선(굵기 > 0) 없음 · 화면 모든 자리 검정 1px(전과 같음)
#   ③  Excel 꼴(.5pt windowtext 모든 칸 + 합계 행 위 1.5pt #FF0000) → 격자 켬 · rule #000000 · 합계 행 칸 T 만 빨강 2 bd · 화면 그 자리만 빨강 2 · 나머지 검정 1(전과 같음)
#   ④  머리 행 아래 선만 있는 3×2 표 → 격자 끔 · rule 없음 · 머리 칸 B 검정 bd · 본문 칸 {B:["",0]} · 화면 머리 아래 자리만 선 · 본문 행 사이 · 둘레 선 없음
#   ⑤  ① · ④ 를 슬라이드 2 · 3 에 붙여 저장 → POST /api/export/ztblrule 의 slide2 · slide3.xml 표 - 칸마다 네 변이 화면과 같은 선(a:ln w = px × 9525 · 그 색 · prstDash solid) · 선 없는 변 = <a:ln w="0"><a:noFill/></a:ln>
#   ⑥  정리 - ztblrule 지움(POST /api/decks delete) · 덱 목록 글에 "ztblrule" 없음(404 조회는 콘솔 오류로 잡혀 쓰지 않음)
# 기대값(칸 bd · 그린 변)은 nexa-clip.js htmlTable(가짜 DOM - clip_gaps10_check.js 의 것) → studio.js tableObjEl → Render.tableEdges 를 node 로 실측해 적었다
#   (python mk_tblrule.py --cases <파일> 로 HTML 을 꺼내 측정 스크립트에 넣음). 화면 판정 = 칸 div(.rs-cell) 의 계산 테두리(getComputedStyle) - render.js 는 맞닿은 변을
#   한 번만 그리므로(위 칸 B 또는 아래 칸 T) 자리마다 두 칸 값을 합쳐 본다.
# 도우미는 mk_objpastebd 와 같이 다른 생성기의 산출물에서 떼어 온다: 슬라이드 = clip224 PG-160a 앞부분 + tableedges SB · ZIP. 가짜 클립보드(DataTransfer paste)만 - Office · 사용자 클립보드를 건드리지 않는다.
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SC = ROOT / "studio" / "tests" / "scenarios"
OUT = SC / "tblrule_test.json"
DECK = "ztblrule"

# ---------------------------------------------------------------- 밖에서 온 HTML(가짜 클립보드)
# ① 웹 표 - 한 칸에만 선
WEB_HTML = ('<meta charset="utf-8"><table style="border-collapse:collapse"><tbody>'
            '<tr><td style="border:1px solid red">웹가</td><td>웹나</td></tr>'
            '<tr><td>웹다</td><td>웹라</td></tr></tbody></table>')
WEB_TSV = "웹가\t웹나\n웹다\t웹라"
# ② Word 기본 표(삽입 › 표 - 모든 칸 단색 windowtext 1pt · mso-border-alt .5pt · 맞닿은 변은 한쪽만 적음)
PAD = "padding:0cm 5.4pt 0cm 5.4pt"
WB = "border:solid windowtext 1.0pt;mso-border-alt:solid windowtext .5pt"
def wtd(t, more=""):
    return f"<td width=200 valign=top style='width:150.0pt;{WB}{more};{PAD}'><p class=MsoNormal>{t}</p></td>"
WD_HTML = ('<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta name=ProgId content=Word.Document>'
           '<meta name=Generator content="Microsoft Word 15"></head><body><!--StartFragment-->'
           "<table class=MsoTableGrid border=1 cellspacing=0 cellpadding=0 style='border-collapse:collapse;border:none;mso-border-alt:solid windowtext .5pt'>"
           "<tr>" + wtd("워드가") + wtd("워드나", ";border-left:none;mso-border-left-alt:solid windowtext .5pt") + "</tr>"
           "<tr>" + wtd("워드다", ";border-top:none;mso-border-top-alt:solid windowtext .5pt") + wtd("워드라", ";border-top:none;border-left:none;mso-border-top-alt:solid windowtext .5pt;mso-border-left-alt:solid windowtext .5pt") + "</tr>"
           "</table><!--EndFragment--></body></html>")
WD_TSV = "워드가\t워드나\r\n워드다\t워드라\r\n"
# ③ Excel 꼴 - 얇은 검정 모든 칸(class) + 합계 행 위 굵은 빨강
XL_HTML = ('<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta name=ProgId content=Excel.Sheet>'
           '<meta name=Generator content="Microsoft Excel 15"><style><!--.xl65{border:.5pt solid windowtext;}\n'
           '.xl66{border-top:1.5pt solid #FF0000;border-right:.5pt solid windowtext;border-bottom:.5pt solid windowtext;border-left:.5pt solid windowtext;}--></style></head>'
           '<body><table border=0 cellpadding=0 cellspacing=0><!--StartFragment-->'
           '<tr><td class=xl65>품목</td><td class=xl65>수량</td></tr>'
           '<tr><td class=xl65>사과</td><td class=xl65>3</td></tr>'
           '<tr><td class=xl66>합계</td><td class=xl66>3</td></tr><!--EndFragment--></table></body></html>')
XL_TSV = "품목\t수량\r\n사과\t3\r\n합계\t3\r\n"
# ④ 머리 행 아래 선만
HD_HTML = ('<meta charset="utf-8"><table style="border-collapse:collapse"><tbody>'
           '<tr><td style="border-bottom:1pt solid #000000">머리가</td><td style="border-bottom:1pt solid #000000">머리나</td></tr>'
           '<tr><td>본문다</td><td>본문라</td></tr><tr><td>본문마</td><td>본문바</td></tr></tbody></table>')
HD_TSV = "머리가\t머리나\n본문다\t본문라\n본문마\t본문바"

if len(sys.argv) > 2 and sys.argv[1] == "--cases":  # 실측용 HTML 꺼내기
    Path(sys.argv[2]).write_text(json.dumps({"web": WEB_HTML, "word": WD_HTML, "excel": XL_HTML, "head": HD_HTML}, ensure_ascii=False), encoding="utf-8", newline="\n")
    print("cases", sys.argv[2])
    sys.exit(0)


def clip(p, h):
    return "{p:" + json.dumps(p, ensure_ascii=False) + ",h:" + json.dumps(h, ensure_ascii=False) + "}"


WEB, WD, XL, HD = clip(WEB_TSV, WEB_HTML), clip(WD_TSV, WD_HTML), clip(XL_TSV, XL_HTML), clip(HD_TSV, HD_HTML)


def step_of(name, prefix):
    d = json.loads((SC / name).read_text(encoding="utf-8"))
    for p in d["pages"]:
        for s in p["steps"]:
            if s["name"].startswith(prefix):
                return s["js"]
    raise SystemExit("없음 " + name + " " + prefix)


def cut(js, mark):
    i = js.find(mark); assert i > 0, mark; return js[:i]


# 슬라이드 앞부분(stub · goS · EL · E · undo · esc · pasteWait · undoTo · up · srt)
SLP_TE = cut(step_of("clip224_ui_test.json", "PG-160a"), "\nawait goS(1);").replace("zc24slide", "zte") + "\n"
SLP = cut(step_of("clip224_ui_test.json", "PG-160a"), "\nawait goS(1);").replace("zc24slide", DECK) + "\n"
# 칸 div · 계산 테두리(TD · SD · is · near · none · RED · BLUE) = tableedges SB
TE1 = step_of("tableedges_test.json", "① ")
assert TE1.startswith(SLP_TE)
SB = TE1[len(SLP_TE):TE1.index("await goS(1); await esc(); await w(200); const a=SD('e1',0,0)")]
# PPTX 풀기(files · txt · grid · NOF) = tableedges ⑥
TE6 = step_of("tableedges_test.json", "⑥ ")
ZIP = TE6[TE6.index("\nconst ex=await"):TE6.index("const g1=grid(")].replace("/api/export/zte", "/api/export/" + DECK)
assert "/api/export/" + DECK in ZIP

# 이 시나리오 도우미
#  cbd  = 표 객체 칸 bd 를 [행, 열, 변, 색(대문자), 굵기, 종류?] 목록(정렬 글)으로
#  scr  = 화면 자리별 보이는 선 - H[i][j] = 가로 자리(i = 0..nr · 위 칸 B 또는 아래 칸 T) · V[i][j] = 세로 자리(j = 0..nc) · 값 [rgb 또는 '', 굵기 px(반올림)]
#  same = 화면 자리 값이 기대(색 이름 → rgb)와 같은가 · NT = Ctrl+V(가짜 DataTransfer) → 새 표 객체
SX = r"""
const BLK='rgb(0, 0, 0)';
const CL={R:RED,K:BLK,'':''};
const cbd=(t)=>{const o=[];((t&&t.rows)||[]).forEach((r,i)=>((r&&r.cells)||[]).forEach((x,j)=>{if(x&&typeof x==='object'&&x.bd&&typeof x.bd==='object') for(const k of Object.keys(x.bd)){const v=x.bd[k]; if(Array.isArray(v)) o.push([i,j,k,up(v[0]),...v.slice(1)]);}}));return srt(o);};
const scr=(t)=>{const el=EL(t.id), nr=el.rows.length, nc=el.cols.length, sd=[]; for(let i=0;i<nr;i++){sd.push([]); for(let j=0;j<nc;j++) sd[i].push(SD(t.id,i,j));}
 if(sd.some(r=>r.some(x=>!x))) return null; const pk=(...vs)=>{const v=vs.find(x=>x&&x.w>0); return v?[v.c,Math.round(v.w)]:['',0];};
 const H=[], V=[]; for(let i=0;i<=nr;i++){H.push([]); for(let j=0;j<nc;j++) H[i].push(i===0?pk(sd[0][j].T):i===nr?pk(sd[nr-1][j].B):pk(sd[i-1][j].B,sd[i][j].T));}
 for(let i=0;i<nr;i++){V.push([]); for(let j=0;j<=nc;j++) V[i].push(j===0?pk(sd[i][0].L):j===nc?pk(sd[i][nc-1].R):pk(sd[i][j-1].R,sd[i][j].L));} return {H,V};};
const want=(m)=>m.map(r=>r.map(([c,w])=>[CL[c],Math.round(w)]));
const same=(s,H,V)=>!!s&&J(s.H)===J(want(H))&&J(s.V)===J(want(V));
const NT=async(c)=>{await esc(); localStorage.removeItem('nexa-clip'); const r=await pasteWait(c,1,8000); const t=r.nw.find(e=>e.type==='table-obj')||{}; await w(300); return {...r,t};};
"""
SL0 = SLP + SB + SX

# ---------------------------------------------------------------- 기대값(node 실측 - nexa-clip.js htmlTable → studio.js tableObjEl → Render.tableEdges)
# 칸 bd 목록(정렬 글 꼴 = cbd) · 화면 자리 H(nr+1 × nc) · V(nr × nc+1) 의 [색 R/K/'', 굵기 px(모형 값 - 화면은 반올림해 비교)]
# 실측(2026-12-21 · 1c2180b · 2bba55d): ① rule null · style {header,size} · ② rule #000000 · gridLines · 칸 bd 없음 · ③ rule #000000 · gridLines · 2,0 · 2,1 T [#FF0000,2] · ④ rule null · 머리 B [#000000,1.33] · 본문 B ['',0]
B0 = ["", 0]
R1, K1, R2 = ["R", 1], ["K", 1], ["R", 2]
# ① 웹 한 칸 빨강 1px
WEB_BD = [[0, 0, "B", "#FF0000", 1], [0, 0, "L", "#FF0000", 1], [0, 0, "R", "#FF0000", 1], [0, 0, "T", "#FF0000", 1],
          [0, 1, "B", "", 0], [1, 0, "B", "", 0], [1, 1, "B", "", 0]]
WEB_H = [[R1, B0], [R1, B0], [B0, B0]]
WEB_V = [[R1, R1, B0], [B0, B0, B0]]
# ② Word 기본 - 모든 자리 검정 1
WD_H = [[K1, K1]] * 3
WD_V = [[K1, K1, K1]] * 2
# ③ Excel - 모든 자리 검정 1 · 합계 행 위(H[2])만 빨강 2
XL_BD = [[2, 0, "T", "#FF0000", 2], [2, 1, "T", "#FF0000", 2]]
XL_H = [[K1, K1], [K1, K1], [R2, R2], [K1, K1]]
XL_V = [[K1, K1, K1]] * 3
# ④ 머리 행 아래만 검정
HD_BD = [[0, 0, "B", "#000000", 1.33], [0, 1, "B", "#000000", 1.33], [1, 0, "B", "", 0], [1, 1, "B", "", 0], [2, 0, "B", "", 0], [2, 1, "B", "", 0]]
HD_H = [[B0, B0], [["K", 1.33], ["K", 1.33]], [B0, B0], [B0, B0]]  # 1pt = 1.33px(화면은 반올림 1 · PPTX 는 int(1.33 × 9525))
HD_V = [[B0, B0, B0]] * 3


def bdj(lst):  # cbd 와 같은 정렬 글 꼴(JSON 배열의 JSON 글 정렬)
    return json.dumps(sorted(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in lst), ensure_ascii=False, separators=(",", ":"))


def mj(m):
    return json.dumps(m, separators=(",", ":"))


def chk(bd, H, V):
    return "const bs=cbd(t), okB=bs===" + json.dumps(bdj(bd), ensure_ascii=False) + f"; const s=scr(t), vis=same(s,{mj(H)},{mj(V)});\n"


SETUP = r"""const put=async(id,d)=>(await fetch('/api/deck/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const sl={title:'붙여넣은 표 선 규칙',slides:[{id:'s1',elements:[]},{id:'s2',elements:[]},{id:'s3',elements:[]}]};
const a=await put('""" + DECK + r"""',sl);
sessionStorage.clear(); localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
if(localStorage.getItem('ztr_png')==null) localStorage.setItem('ztr_png', localStorage.getItem('nexa-clipPng')==null?'\u0000':localStorage.getItem('nexa-clipPng'));
localStorage.setItem('nexa-clipPng','0');
return a===200||J({a});"""

FAIL = "J({pd,okS,okB,style:t.style,cbd:bs,borders:t.borders,scr:s,back})"

SL = [
    ("① 웹 표 2×2 · 0,0 칸에만 border:1px solid red → 슬라이드 1 Ctrl+V → 새 표 객체 · 격자 끔(gridLines 없음) · rule 없음 · 칸 bd = 0,0 {T,R,B,L: [#FF0000, 1]} · 0,1 · 1,0 · 1,1 {B: ['', 0]} · borders 없음 · 화면 0,0 둘레 네 자리만 빨강 1px · 나머지 자리 선 없음 · 실행 취소",
     SL0 + "await goS(1); const {pd,nw,ids0,t}=await NT(" + WEB + "); if(!t.id) return J({pd,nw:nw.map(e=>e.type)});\n"
     "const okS=!!t.style&&!('gridLines' in t.style)&&!('rule' in t.style)&&!('borders' in t);\n" + chk(WEB_BD, WEB_H, WEB_V) +
     "const back=await undoTo(ids0); return (pd&&okS&&okB&&vis&&back)||" + FAIL + ";"),
    ("② Word 기본 표(MsoTableGrid · 모든 칸 solid windowtext 1pt · 맞닿은 변 한쪽 none) → 슬라이드 1 Ctrl+V → 격자 켬 · rule #000000(전과 같음) · 칸 bd 에 굵기 > 0 인 선 없음(none 변 = [색, 0] 만 허용) · borders 없음 · 화면 모든 자리 검정 1px · 실행 취소",
     SL0 + "await goS(1); const {pd,nw,ids0,t}=await NT(" + WD + "); if(!t.id) return J({pd,nw:nw.map(e=>e.type)});\n"
     "const okS=!!t.style&&t.style.gridLines===true&&up(t.style.rule)==='#000000'&&!('borders' in t);\n"
     "const bs=cbd(t), okB=JSON.parse(bs).every(x=>+JSON.parse(x)[4]===0); const s=scr(t), vis=same(s," + mj(WD_H) + "," + mj(WD_V) + ");\n"
     "const back=await undoTo(ids0); return (pd&&okS&&okB&&vis&&back)||" + FAIL + ";"),
    ("③ Excel 꼴(.5pt windowtext 모든 칸 + 합계 행 위 1.5pt #FF0000 · 3×2) → 슬라이드 1 Ctrl+V → 격자 켬 · rule #000000(전과 같음) · 칸 bd = 2,0 · 2,1 {T: [#FF0000, 2]} 뿐 · borders 없음 · 화면 합계 행 위 자리 빨강 2px · 나머지 자리 검정 1px · 실행 취소",
     SL0 + "await goS(1); const {pd,nw,ids0,t}=await NT(" + XL + "); if(!t.id) return J({pd,nw:nw.map(e=>e.type)});\n"
     "const okS=!!t.style&&t.style.gridLines===true&&up(t.style.rule)==='#000000'&&!('borders' in t);\n" + chk(XL_BD, XL_H, XL_V) +
     "const back=await undoTo(ids0); return (pd&&okS&&okB&&vis&&back)||" + FAIL + ";"),
    ("④ 머리 행 아래 선만(1pt #000000 · 3×2) → 슬라이드 1 Ctrl+V → 격자 끔 · rule 없음 · 칸 bd = 머리 0,0 · 0,1 {B: [#000000, 1.33]} · 본문 칸 {B: ['', 0]} · borders 없음 · 화면 머리 아래 자리만 검정 1px · 본문 행 사이 · 둘레 · 세로 선 없음 · 실행 취소",
     SL0 + "await goS(1); const {pd,nw,ids0,t}=await NT(" + HD + "); if(!t.id) return J({pd,nw:nw.map(e=>e.type)});\n"
     "const okS=!!t.style&&!('gridLines' in t.style)&&!('rule' in t.style)&&!('borders' in t);\n" + chk(HD_BD, HD_H, HD_V) +
     "const back=await undoTo(ids0); return (pd&&okS&&okB&&vis&&back)||" + FAIL + ";"),
]

# ⑤ PPTX - 칸 (i,j) 네 변 기대 = 화면 자리 값(H · V)과 같다. 선 = w px×9525 · 그 색 · solid / 없음 = NOF
def cell_ln(H, V):
    nr, nc = len(V), len(H[0])
    col = {"R": "FF0000", "K": "000000"}
    o = []
    for i in range(nr):
        row = []
        for j in range(nc):
            d = {"T": H[i][j], "B": H[i + 1][j], "L": V[i][j], "R": V[i][j + 1]}
            row.append({k: ([col[c], int(w * 9525)] if w else None) for k, (c, w) in d.items()})
        o.append(row)
    return o


EXP5 = r"""
const LN=(v,e)=>e?(!!v&&new RegExp('w="'+e[1]+'"').test(v)&&new RegExp('srgbClr val="'+e[0]+'"','i').test(v)&&/prstDash val="solid"/.test(v)&&!/noFill/.test(v)):v===NOF;
const bad=(g,X)=>{const o=[]; if(!g||g.length!==X.length) return ['size']; X.forEach((r,i)=>r.forEach((e,j)=>{for(const k of 'TBLR'){ const v=g[i]&&g[i][j]&&g[i][j][k]; if(!LN(v,e[k])) o.push([i,j,k,v,e[k]]); }})); return o;};
"""
SL.append(
    ("⑤ 내보낸 PPTX - 슬라이드 2 에 ① · 슬라이드 3 에 ④ 붙여 저장 → POST /api/export/ztblrule → slide2 · slide3.xml 표 칸마다 lnT · lnB · lnL · lnR = 화면과 같은 자리만 실선(w = px × 9525 · FF0000 / 000000 · prstDash solid) · 나머지 변 <a:ln w=\"0\"><a:noFill/></a:ln> · 실행 취소 두 번",
     SL0 + "await goS(2); const A=await NT(" + WEB + "); if(!A.t.id) return J({pd:A.pd,nw:A.nw.map(e=>e.type)});\n"
     "await goS(3); const B=await NT(" + HD + "); if(!B.t.id) return J({pd:B.pd,nw:B.nw.map(e=>e.type)});\n"
     "await esc(); await until(()=>!S.dirty,10000); await w(500);" + ZIP + EXP5 +
     "const g2=grid(await txt('ppt/slides/slide2.xml')), g3=grid(await txt('ppt/slides/slide3.xml'));\n"
     "const b2=bad(g2," + json.dumps(cell_ln(WEB_H, WEB_V)) + "), b3=bad(g3," + json.dumps(cell_ln(HD_H, HD_V)) + ");\n"
     "const back3=await undoTo(B.ids0); await goS(2); const back2=await undoTo(A.ids0); await until(()=>!S.dirty,10000);\n"
     "return (A.pd&&B.pd&&!b2.length&&!b3.length&&back2&&back3)||J({files:Object.keys(files).length,g2:!!g2,g3:!!g3,b2:b2.slice(0,6),b3:b3.slice(0,6),back2,back3});"))
SL.append(("  (쪽 끝) 늦춰 저장이 끝날 때까지 기다림 · 복사 PNG 설정 · 클립 기록 되돌림",
           r"""const v=localStorage.getItem('ztr_png'); if(v!=null){ if(v==='\u0000') localStorage.removeItem('nexa-clipPng'); else localStorage.setItem('nexa-clipPng',v); localStorage.removeItem('ztr_png'); }
localStorage.removeItem('nexa-clip'); localStorage.removeItem('nexa-clipNative');
const ok=await until(()=>!NexaStudioLink.S.dirty,15000); return ok?true:'dirty 가 풀리지 않음';"""))

CLEAN = r"""const del=async(id)=>(await (await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'delete',id})})).json()).ok;
const a=await del('@D'); localStorage.removeItem('nexa-clip');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); const left=lst.includes('"@D"')?'listed':'gone';
return (a&&left==='gone')||J({a,left});""".replace("@D", DECK)

doc = {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "덱 만들기 - " + DECK + "(빈 장 셋) · 복사 PNG 끔", "js": SETUP}]},
    {"url": "/studio/#" + DECK + "/1", "wait": 3000, "steps": [{"name": n, "js": js} for n, js in SL]},
    {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": "⑥ 정리 - " + DECK + " 지우기(POST /api/decks delete → 휴지통) · 덱 목록 글에 " + DECK + " 없음(404 조회는 콘솔 오류로 잡혀 쓰지 않음)", "js": CLEAN}]},
]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT, sum(len(p["steps"]) for p in doc["pages"]))
