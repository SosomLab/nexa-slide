# -*- coding: utf-8 -*-
"""인라인 강조 겹치기 시험 - common.runs(Python) 과 render.js runs(node) 가 겹친 표기에서 같은 결과(글자·bold·color·underline·italic)를 내는지."""
import json
import subprocess
import sys
from pathlib import Path

import testlock  # noqa: F401 - 이 PC 에서 시험은 한 번에 하나(고정 포트·임시 폴더를 같이 쓴다, testlock.py)
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
import os
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))  # common 은 작업 공간이 있어야 읽힌다 - 엔진의 example
sys.path.insert(0, str(STUDIO))
from common import mark_esc, mark_unesc, runs  # noqa: E402
from markup_esc import mark_italic, mark_join, mark_wrap  # noqa: E402

CASES = [
    "보통 **굵게** 보통",
    "[[s1|**굵은 색 글자**]] 뒤",
    "**[[s1|색]] 굵게** 끝",
    "**==강조== 안 __밑줄__**",
    "[[#FF0000|*기울임 색*]]",
    "__[[s2|밑줄 색]]__",
    "앞 **굵게 [[s1|색 *기울임*]] 끝** 뒤 {page}",
    "**a** [[s1|b]] 평범 ==c==",
    # 0.22.11 - 취소선 · 위/아래 첨자 · 글자 링크 · 형광펜(겹치기 포함)
    "~~취소~~ 그대로 m^{2} CO_{2}",
    "[[link:https://example.com/a?b=1|문서]] [[link:#3|3장]] [[url:#s07|id]]",
    "[[bg:s1|형광]] **[[bg:#FFFF00|~~굵은 취소~~]]** a_b 2^10",
    # ea0091e - 글자색 + 형광을 한 표기로(글자별 색 · [[색,bg:색|글]])
    "앞 [[s1,bg:#FFFF00|색+형광]] [[#c00000|빨강]] [[bg:s2|형광만]] **[[#123456,bg:s1|굵게 둘 다]]** 뒤",
    # F8 - 서식 있는 붙여넣기가 만드는 꼴(NexaClip.slideText): 기울임 앞뒤 폭 없는 빈칸(한글 \w 가 JS · Python 에서 달라도 같게) · 굵게+기울임 · 표기 글자로 끝나는 밑줄
    "보통 **굵게** \u200b*기울임*\u200b __밑줄__ [[#C00000|빨강]] [[bg:#FFFF00|형광]] ~~취소~~ m^{2} 끝_",
    "한글\u200b*기울임*\u200b한글 **\u200b*굵기울*\u200b** c___\u200b__ [[link:https://x.com/a|링크]] a*\u200ab",
    # PG-183 - 낱말 글자는 [A-Za-z0-9_](화면 기준): 비ASCII 글자에 붙은 *…* 도 기울임 · [[비ASCII|…]] 는 글 · 막은 글자 · 표기 생성이 넣는 U+200B
    "*강조*입니다", "가*x*나", "[[빨강|글]]", "café*x*", "a *\u200ab*\u200a c", "**a**\u200b*b*\u200bc", "**a***b*",
    "\u200b*x*\u200b*\u200a\u200b*y*\u200b", "[[#C00000|글]] ==a== x^{2} H_{2}O", "{\u200bpage} 쪽 {page}", "__a_\u200b__ =\u200b=b=\u200b=",
]
EXPECT = {
    "*강조*입니다": [("강조", {"italic": True}), ("입니다", {})],
    "가*x*나": [("가", {}), ("x", {"italic": True}), ("나", {})],
    "[[빨강|글]]": [("[[빨강|글]]", {})],
    "café*x*": [("café", {}), ("x", {"italic": True})],
    "a *\u200ab*\u200a c": [("a *\u200ab*\u200a c", {})],
    "**a**\u200b*b*\u200bc": [("a", {"bold": True}), ("\u200b", {}), ("b", {"italic": True}), ("\u200bc", {})],
    "**a***b*": [("a", {"bold": True}), ("*b*", {})],
    "{\u200bpage} 쪽 {page}": [("{\u200bpage} 쪽 3", {})],
    "[[s1|**굵은 색 글자**]] 뒤": [("굵은 색 글자", {"bold": True, "color": "s1"}), (" 뒤", {})],
    "**[[s1|색]] 굵게** 끝": [("색", {"bold": True, "color": "s1"}), (" 굵게", {"bold": True}), (" 끝", {})],
    "~~취소~~ 그대로 m^{2} CO_{2}": [("취소", {"strike": True}), (" 그대로 m", {}), ("2", {"sup": True}), (" CO", {}), ("2", {"sub": True})],
    "[[link:https://example.com/a?b=1|문서]] [[link:#3|3장]] [[url:#s07|id]]": [("문서", {"link": "https://example.com/a?b=1"}), (" ", {}), ("3장", {"link": "#3"}), (" ", {}), ("id", {"link": "#s07"})],
    "[[bg:s1|형광]] **[[bg:#FFFF00|~~굵은 취소~~]]** a_b 2^10": [("형광", {"bg": "s1"}), (" ", {}), ("굵은 취소", {"bg": "#FFFF00", "bold": True, "strike": True}), (" a_b 2^10", {})],
    "앞 [[s1,bg:#FFFF00|색+형광]] [[#c00000|빨강]] [[bg:s2|형광만]] **[[#123456,bg:s1|굵게 둘 다]]** 뒤": [("앞 ", {}), ("색+형광", {"color": "s1", "bg": "#FFFF00"}), (" ", {}), ("빨강", {"color": "#c00000"}), (" ", {}), ("형광만", {"bg": "s2"}), (" ", {}), ("굵게 둘 다", {"bold": True, "color": "#123456", "bg": "s1"}), (" 뒤", {})],
}
# PG-183 - NexaText.toMarkup(runs → 표기)이 만든 표기를 common.runs(Python)로 읽어도 render.js 로 읽은 것과 같고 원래 runs 와 같아야 한다(막음 글자 제외)
TM_CASES = [
    [{"t": "a *b* c ==d== [[s1|e]] H_{2} x^{2} ~~f~~ __g__ **h**"}],
    [{"t": "a", "b": True}, {"t": "b", "i": True}, {"t": "c"}],
    [{"t": "가"}, {"t": "x", "i": True}, {"t": "나"}],
    [{"t": "강조", "i": True}, {"t": "입니다"}],
    [{"t": "앞 "}, {"t": "기 울", "i": True}, {"t": " 뒤"}],
    [{"t": "가", "b": True, "i": True}, {"t": "*별*", "b": True}],
    [{"t": "a_", "u": True}, {"t": "b="}, {"t": "=c", "b": True, "c": "primary"}],
    [{"t": "[x]", "c": "s1"}, {"t": "]"}, {"t": "y", "hl": "#FFF59D"}],
    [{"t": "x"}, {"t": "2", "sup": True}, {"t": "_", "sub": True}, {"t": "~", "s": True}, {"t": "~"}],
    [{"t": "앞 "}, {"t": "가", "s": True, "i": True, "c": "s1"}],
    [{"t": "문서", "b": True, "link": "https://a.b/c"}, {"t": "!"}],
    [{"t": "{\u200bpage} 쪽 "}, {"t": "{page}", "b": True}],
    [{"t": "한글", "c": "#C00000", "hl": "#FFF59D"}, {"t": "*!"}],
]
# 막음 · 표기 생성 공용 규칙 - render.js(markEsc · markUnesc · markJoin · markWrap · markItalic) = markup_esc.py
ESC_CASES = ["a*b", "==x== __u__ _{s} ~~t~~ [[c|d]] ^{e} {page}", "x_y [a] ~b", "*\u200a* \u200b", "끝*", "", "a__{page}^{page}"]
JOIN_CASES = [["**a**", "\u200b*b*\u200b", "c"], ["x=", "=y"], ["a_", "_b", "~", "~"], ["[x]", "]", "[[s1|y]]"], ["", "*", "*"]]
WRAP_CASES = [["__", "a_", "__"], ["**", "a", "**"], ["[[s1|", "a]", "]]"], ["==", "a=", "=="], ["^{", "a}", "}"], ["**", "", "**"]]
ITAL_CASES = ["가", " 가 나 ", "a*\u200ab", "   ", "x=\u200b=y"]
fails = []


def norm(rs):
    return [[t, {k: v for k, v in sorted(st.items()) if v}] for t, st in rs]


py = {c: norm(runs(c, 3)) for c in CASES}
for c, exp in EXPECT.items():
    got = py[c]
    ok = got == norm(exp)
    print("OK  " if ok else "FAIL", "python", c, "" if ok else f"→ {got}")
    if not ok:
        fails.append(c)
js = f'''
const fs=require("fs"), vm=require("vm"); const src=fs.readFileSync({json.dumps(str(STUDIO / "render.js"))},"utf8");
const w={{document:{{createElement:()=>({{style:{{}}}}),querySelector:()=>null}},location:{{}},navigator:{{}}}}; w.window=w; w.self=w; vm.createContext(w); vm.runInContext(src,w);
const cases={json.dumps(CASES, ensure_ascii=False)};
const out={{}}; for (const c of cases) out[c]=w.Render.runs(c,3).map(([t,st])=>[t, Object.fromEntries(Object.entries(st).filter(([k,v])=>v).sort())]);
vm.runInContext(fs.readFileSync({json.dumps(str(STUDIO / "nexa-text.js"))},"utf8"),w); const R=w.Render, T=w.NexaText;
const tm={json.dumps(TM_CASES, ensure_ascii=False)}.map((rs)=>{{ const m=T.toMarkup(rs); return {{m, back:T.fromPairs(R.runs(m)), want:T.markupRuns(rs)}}; }});
const esc={{esc:{json.dumps(ESC_CASES, ensure_ascii=False)}.map((x)=>[R.markEsc(x), R.markUnesc(R.markEsc(x))]), join:{json.dumps(JOIN_CASES, ensure_ascii=False)}.map((l)=>R.markJoin(l)),
  wrap:{json.dumps(WRAP_CASES, ensure_ascii=False)}.map((a)=>R.markWrap(...a)), ital:{json.dumps(ITAL_CASES, ensure_ascii=False)}.map((x)=>R.markItalic(x))}};
console.log(JSON.stringify({{runs:out, tm, esc}}));
'''
r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", errors="replace")
try:
    jsall = json.loads(r.stdout.strip().splitlines()[-1])
    jsout = jsall["runs"]
except Exception:  # noqa: BLE001
    print("FAIL render.js 실행", (r.stderr or r.stdout)[-300:]); fails.append("node"); jsall, jsout = {}, {}
for c in CASES:
    if c not in jsout:
        continue
    ok = jsout[c] == py[c]
    print("OK  " if ok else "FAIL", "parity", c, "" if ok else f"\n   py={py[c]}\n   js={jsout[c]}")
    if not ok:
        fails.append(c)
KEYS = {"bold": "b", "italic": "i", "underline": "u", "strike": "s", "sup": "sup", "sub": "sub", "color": "c", "bg": "hl", "link": "link"}


def as_text_runs(rs):
    """common.runs 결과 → NexaText runs 꼴(fromPairs 와 같게 - 막음 글자는 빼되 막아 둔 {\u200bpage} 는 그대로 · 이웃 같은 서식은 합침)."""
    out = []
    for t, st in rs:
        t = mark_unesc(t.replace("{\u200bpage}", "\u0001")).replace("\u0001", "{\u200bpage}")
        r = {KEYS[k]: v for k, v in st.items() if v and k in KEYS}
        if not t:
            continue
        if out and {k: v for k, v in out[-1].items() if k != "t"} == r:
            out[-1]["t"] += t
        else:
            out.append({"t": t, **r})
    return out


def same(a, b):
    return json.dumps(a, sort_keys=True, ensure_ascii=False) == json.dumps(b, sort_keys=True, ensure_ascii=False)


for k, x in enumerate(jsall.get("tm", [])):
    py_back = as_text_runs(runs(x["m"]))
    ok = same(x["back"], x["want"]) and same(py_back, x["want"])
    print("OK  " if ok else "FAIL", "toMarkup 왕복(JS · Python)", repr(x["m"]), "" if ok else f"\n   want={x['want']}\n   js={x['back']}\n   py={py_back}")
    if not ok:
        fails.append(f"toMarkup {k}")
E = jsall.get("esc", {})
if E:
    for name, got, want in [("markEsc · markUnesc", [[mark_esc(x), mark_unesc(mark_esc(x))] for x in ESC_CASES], E["esc"]),
                            ("markJoin", [mark_join(lst) for lst in JOIN_CASES], E["join"]),
                            ("markWrap", [mark_wrap(*a) for a in WRAP_CASES], E["wrap"]),
                            ("markItalic", [mark_italic(x) for x in ITAL_CASES], E["ital"])]:
        ok = got == want
        print("OK  " if ok else "FAIL", "막음 규칙 render.js = markup_esc.py:", name, "" if ok else f"\n   py={got}\n   js={want}")
        if not ok:
            fails.append(name)
print("실패:", fails or "없음")
sys.exit(1 if fails else 0)
