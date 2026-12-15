# PG-101 단 사이 틈 클릭 시나리오 → studio/tests/scenarios/gap101_test.json
# 덱 zgap101 · zgap101b(editor_ui_test.py 고정물). 누르기는 실제 마우스(CDP Input.dispatchMouseEvent) - 커서 = 블록 id · 블록 앞부터의 글자 수
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios" / "gap101_test.json"
P = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const J=(o)=>JSON.stringify(o);
await until(()=>q('#ed > [data-id]'),15000); await w(300);
const B=(id)=>q('#ed > [data-id="'+id+'"]'); const R=(id)=>B(id).getBoundingClientRect();
const car=()=>{const s=getSelection(); if(!s.rangeCount) return null; const r=s.getRangeAt(0); const n=r.startContainer.nodeType===1?r.startContainer:r.startContainer.parentElement; const blk=n.closest('#ed > [data-id]'); if(!blk) return {out:n.id||n.className};
 const pre=document.createRange(); pre.selectNodeContents(blk); pre.setEnd(r.startContainer,r.startOffset); return {id:blk.dataset.id, off:pre.toString().length, len:blk.textContent.length, part:!!n.closest('.pg-colpart')};};
"""
CLICK = r"""const pt=(%s); const x=pt[0], y=pt[1];
return JSON.stringify([{method:'Input.dispatchMouseEvent',params:{type:'mousePressed',x,y,button:'left',clickCount:1}},{method:'Input.dispatchMouseEvent',params:{type:'mouseReleased',x,y,button:'left',clickCount:1},wait:300}]);"""


def click(expr):
    return P + CLICK % expr


def step(name, at, check, dump=False):
    s = {"name": name, "cdpJs": click(at), "js": P + "await w(200); const c=car(); return (" + check + ")||J(c);"}
    if dump:
        s["dump"] = True
        s["js"] = P + "await w(200); return 'INFO '+J(car());"
    return s


GAP1 = "(R('a1').right+R('a4').left)/2"   # 2단 틈 가운데 x
Y_A1 = "(R('a1').top+R('a1').bottom)/2"
G31 = "(R('c1').right+R('c3').left)/2"   # 3단 첫 틈(왼 단 글 오른쪽 끝이 아니라 단 오른쪽 - 블록은 단 너비)
G32 = "(R('c3').right+R('c5').left)/2"
Y_C1 = "(R('c1').top+R('c1').bottom)/2"
pg1 = [
    step("① 2단 같은 높이 - 틈 왼쪽 절반 → 왼쪽 단 그 줄 끝(a1 끝)", f"[{GAP1}-3, {Y_A1}]", "c&&c.id==='a1'&&c.off===c.len"),
    step("  틈 오른쪽 절반 → 오른쪽 단 그 줄 처음(a4 처음)", f"[{GAP1}+3, {Y_A1}]", "c&&c.id==='a4'&&c.off===0"),
    step("② 너비가 다른 3단 - 첫 틈 왼쪽 절반 → 왼 단 c1 끝", f"[{G31}-2, {Y_C1}]", "c&&c.id==='c1'&&c.off===c.len"),
    step("  첫 틈 오른쪽 절반 → 가운데 단 c3 처음", f"[{G31}+2, {Y_C1}]", "c&&c.id==='c3'&&c.off===0"),
    step("  둘째 틈 왼쪽 절반 → 가운데 단 c3 끝", f"[{G32}-2, {Y_C1}]", "c&&c.id==='c3'&&c.off===c.len"),
    step("  둘째 틈 오른쪽 절반 → 오른 단 c5 처음", f"[{G32}+2, {Y_C1}]", "c&&c.id==='c5'&&c.off===0"),
    step("  왼 단 글이 끝난 아래(가운데 단 c35 높이) 첫 틈 왼쪽 절반 → 왼 단 마지막 줄 끝(c1 끝)", f"[{G31}-2, (R('c35').top+R('c35').bottom)/2]", "c&&c.id==='c1'&&c.off===c.len"),
    step("⑤ 3단 구역 아래 1단 구역의 왼쪽 여백 → 예전 규칙(d1)", "[q('#ed').getBoundingClientRect().left-8, (R('d1').top+R('d1').bottom)/2]", "c&&c.id==='d1'"),
    step("⑥ (info) 2단 구역 왼쪽 단 안 문단 사이 빈 자리(a1 과 a2 사이) - 이제 단 규칙", "[(R('a1').left+R('a1').right)/2, (R('a1').bottom+R('a2').top)/2]", "", dump=True),
    step("⑥ (info) 3단 오른 단 c5 아래 빈 자리(가운데 단 c37 높이) - 오른 단 마지막 줄로?", f"[(R('c5').left+R('c5').right)/2, (R('c37').top+R('c37').bottom)/2]", "", dump=True),
]
# ③ 나뉜 문단 - e1 의 꼬리 조각(.pg-colpart)이 오른쪽 단 위에 있다
TAIL = "(()=>{const t=B('e1').querySelector('.pg-colpart'); const r=t.getClientRects()[0]; return r;})()"
pg2 = [
    {"name": "③ 준비 - e1 이 단 경계에서 나뉨(.pg-colpart 있음)", "js": P + "return !!B('e1').querySelector('.pg-colpart')||'나뉘지 않음';"},
    step("  꼬리 조각 첫 줄 높이 · 틈 오른쪽 절반 → 꼬리 조각(오른쪽 단) 처음", f"[(()=>{{const t={TAIL}; return (R('e1').right+t.left)/2+3;}})(), (()=>{{const t={TAIL}; return (t.top+t.bottom)/2;}})()]", "c&&c.id==='e1'&&c.part"),
    step("  같은 높이 · 틈 왼쪽 절반 → 머리 조각(왼쪽 단) 그 줄 끝(꼬리 아님)", f"[(()=>{{const t={TAIL}; return (R('e1').right+t.left)/2-3;}})(), (()=>{{const t={TAIL}; return (t.top+t.bottom)/2;}})()]", "c&&c.id==='e1'&&!c.part&&c.off>0"),
]
# (info) 고른 조각이 표(글 아님)면 gapPick 은 그대로 둔다 - 그때 브라우저가 커서를 어디에 놓는지
pg3 = [step("⑥ 표가 있는 왼쪽 단 · 틈 왼쪽 절반(표 둘째 행 높이) → 표(t1) 안 · #ed 뿌리 아님 · 옆 단(g3) 아님(그 높이의 행 고르기)", "[(R('t1').right+R('g3').left)/2-3, (()=>{const r=B('t1').rows[1].getBoundingClientRect(); return (r.top+r.bottom)/2;})()]", "c&&c.id==='t1'"),
       step("  틈 오른쪽 절반 → 오른쪽 단 g3 처음(전과 같음)", "[(R('t1').right+R('g3').left)/2+3, (()=>{const r=B('t1').rows[1].getBoundingClientRect(); return (r.top+r.bottom)/2;})()]", "c&&c.id==='g3'&&c.off===0")]
doc = {"base": "http://127.0.0.1:5667", "timeout": 300, "pages": [
    {"url": "/studio/page.html?deck=zgap101", "wait": 2500, "steps": pg1},
    {"url": "/studio/page.html?deck=zgap101b", "wait": 2500, "steps": pg2},
    {"url": "/studio/page.html?deck=zgap101c", "wait": 2500, "steps": pg3}]}
OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("ok", OUT)
