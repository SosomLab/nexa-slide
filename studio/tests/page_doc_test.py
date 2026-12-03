# -*- coding: utf-8 -*-
"""page_doc.py 시험 - 새 문서 · 검사 · 정규화 · 스타일 풀기.  python studio/tests/page_doc_test.py"""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import page_doc as P  # noqa: E402

fails = []
n = 0


def check(name, ok, got=None):
    global n
    n += 1
    if not ok:
        fails.append(name)
        print(f"FAIL {name}" + (f" - {got!r}" if got is not None else ""))


def bad(name, mutate, expect):
    d = copy.deepcopy(BASE)
    mutate(d)
    e = P.validate(d)
    check(f"거절: {name}", e is not None and expect in e, e)


sys.stdout.reconfigure(encoding="utf-8", errors="replace")
doc = P.new_page("rep1", "보고서")
check("새 문서 - 형식 통과", P.validate(doc) is None, P.validate(doc))
check("새 문서 - kind·slides·제목 문단", doc["kind"] == "page" and doc["slides"] == [] and doc["blocks"][0]["runs"] == [{"t": "보고서"}] and doc["blocks"][0]["style"] == "title", doc["blocks"])
check("새 문서 - 제목이 없으면 빈 제목 문단", P.new_page("x", "")["blocks"][0]["runs"] == [])
tpl = {"name": "report", "page": {"margin": {"t": 30, "r": 25, "b": 30, "l": 25}}, "styles": {"h1": {"based": "body", "size": 18}},
       "blocks": [{"type": "p", "style": "h1", "runs": [{"t": "가"}, {"t": "나"}]}]}
d2 = P.new_page("t1", "제목", tpl)
check("템플릿 - page·styles 덮어쓰기, id 채움, runs 합침", d2["page"]["margin"]["t"] == 30 and d2["page"]["size"] == "A4" and d2["styles"]["h1"]["size"] == 18
      and "h2" in d2["styles"] and d2["blocks"][0]["id"] and d2["blocks"][0]["runs"] == [{"t": "가나"}] and d2["template"] == "report" and P.validate(d2) is None, d2["blocks"])

BASE = P.normalize({"id": "d", "title": "t", "kind": "page", "blocks": [
    {"id": "b1", "type": "p", "style": "h1", "align": "center", "runs": [{"t": "제목", "b": True}, {"t": "", "i": True}, {"t": " 이어서", "b": 1}]},
    {"id": "i1", "type": "p", "list": {"kind": "number", "level": 0}, "runs": [{"t": "하나"}]},
    {"id": "i2", "type": "p", "list": {"kind": "number", "level": 1}, "runs": []},
    {"id": "b3", "type": "table", "cols": [40, 60], "rows": [
        {"id": "r1", "head": True, "cells": [{"id": "c1", "blocks": [{"id": "p1", "type": "p", "runs": [{"t": "머리"}]}]}, {"id": "c2", "blocks": []}]},
        {"id": "r2", "cells": [{"id": "c3", "colspan": 2, "blocks": [{"id": "p2", "type": "p", "runs": [{"t": "합친 칸", "c": "accent", "u": False}]}]}]}]},
    {"id": "b4", "type": "image", "src": "assets/a.png", "w": 80},
    {"id": "b5", "type": "break"},
]})
check("정규화 - 형식 통과", P.validate(BASE) is None, P.validate(BASE))
check("정규화 - runs 합치기·꺼진 서식 제거", BASE["blocks"][0]["runs"] == [{"t": "제목 이어서", "b": True}] and BASE["blocks"][3]["rows"][1]["cells"][0]["blocks"][0]["runs"] == [{"t": "합친 칸", "c": "accent"}], BASE["blocks"][0])
check("정규화 - 입력을 고치지 않는다·기본값", BASE["page"]["size"] == "A4" and "body" in BASE["styles"] and BASE["objects"] == [])
check("정규화 - 빈 본문에는 문단 하나", [b["type"] for b in P.normalize({"kind": "page", "blocks": []})["blocks"]] == ["p"])
ids = [b.get("id") for _, b in P.walk(BASE)]
check("walk - 블록·행·셀·셀 안 문단", ids == ["b1", "i1", "i2", "b3", "r1", "c1", "p1", "c2", "r2", "c3", "p2", "b4", "b5"], ids)
check("text_blocks - 글이 든 것만", [b["id"] for _, b in P.text_blocks(BASE)] == ["b1", "i1", "i2", "p1", "p2"])
check("id 채움 - 빠진 id 는 겹치지 않게", len({b["id"] for _, b in P.walk(P.normalize({"kind": "page", "blocks": [{"type": "p", "runs": []}, {"id": "b01", "type": "p", "runs": []}, {"type": "p", "runs": []}]}))}) == 3)

bad("kind", lambda d: d.update(kind="sheet"), "페이지 문서 아님")
bad("용지", lambda d: d["page"].update(size="A9"), "용지 크기")
bad("방향", lambda d: d["page"].update(orient="up"), "방향")
bad("여백", lambda d: d["page"]["margin"].update(t=-1), "여백")
bad("body 스타일 없음", lambda d: d["styles"].pop("body"), "body")
bad("없는 기준 스타일", lambda d: d["styles"].update(x={"based": "nope"}), "없는 기준 스타일")
bad("도는 기준 스타일", lambda d: d["styles"].update(a={"based": "b"}, b={"based": "a"}), "돈다")
bad("모르는 블록", lambda d: d["blocks"].append({"id": "z", "type": "video"}), "모르는 블록 종류")
bad("없는 스타일", lambda d: d["blocks"][0].update(style="nope"), "없는 스타일")
bad("정렬", lambda d: d["blocks"][0].update(align="middle"), "align")
bad("runs 형식", lambda d: d["blocks"][0].update(runs=[{"text": "x"}]), "글 조각")
bad("모르는 서식", lambda d: d["blocks"][0]["runs"].append({"t": "x", "blink": True}), "모르는 서식")
bad("목록 종류", lambda d: d["blocks"][1]["list"].update(kind="star"), "목록 kind")
bad("목록 단계", lambda d: d["blocks"][1]["list"].update(level=9), "level")
bad("표 열", lambda d: d["blocks"][3].update(cols=[]), "cols")
bad("표 칸 수 넘침", lambda d: d["blocks"][3]["rows"][0]["cells"][0].update(colspan=2), "넘는다")
bad("표 안의 표", lambda d: d["blocks"][3]["rows"][0]["cells"][1]["blocks"].append({"id": "t2", "type": "table", "cols": [1], "rows": [{"id": "rr", "cells": []}]}), "표 안의 표")
bad("그림 src", lambda d: d["blocks"][4].pop("src"), "src")
bad("나누기 종류", lambda d: d["blocks"][5].update(kind="line"), "나누기")
bad("id 중복", lambda d: d["blocks"][0].update(id="i2"), "id 중복")
bad("id 형식", lambda d: d["blocks"][0].update(id="a b"), "id 형식")
bad("머리말 블록", lambda d: d["page"].update(header={"blocks": [{"id": "h1x", "type": "nope"}]}), "모르는 블록 종류")

st = P.resolve_style(BASE, "h2")
check("스타일 풀기 - h2 → h1 → body", st["size"] == 15 and st["bold"] is True and st["font"] == "title" and st["line"] == 1.6 and "based" not in st and "name" not in st, st)
check("스타일 풀기 - 없는 이름은 body", P.resolve_style(BASE, "nope") == P.resolve_style(BASE, "body"))
L = lambda i, kind, lv=0, **kw: {"id": i, "type": "p", "list": {"kind": kind, "level": lv, **kw}, "runs": []}  # noqa: E731
mk = P.list_markers([L("a", "number"), L("b", "number"), L("c", "number", 1), L("d", "number", 1), L("e", "number", 2), L("f", "number"), L("g", "number", 1),
                     {"id": "x", "type": "p", "runs": []}, L("h", "number"), L("i", "bullet"), L("j", "bullet", 1), L("k", "check"), L("l", "check", done=True), L("m", "number", restart=True)])
check("목록 머리 기호 - 번호(단계별·끊기면 다시)·글머리·확인란", mk == {"a": "1.", "b": "2.", "c": "a.", "d": "b.", "e": "i.", "f": "3.", "g": "a.", "h": "1.", "i": "•", "j": "◦", "k": "☐", "l": "☑", "m": "1."}, mk)
box = P.page_box(BASE)
check("쪽 상자 - A4 세로", (box["w"], box["h"], box["cw"], box["ch"]) == (210, 297, 170, 247), box)
land = copy.deepcopy(BASE); land["page"]["orient"] = "landscape"
check("쪽 상자 - 가로", (P.page_box(land)["w"], P.page_box(land)["cw"]) == (297, 257), P.page_box(land))
check("runs 규칙 - nexa-text 와 같은 결과", P.norm_runs([{"t": "가", "b": False}, {"t": ""}, {"t": "나"}, {"t": "다", "b": 1}, {"t": "라", "b": True, "i": None}]) == [{"t": "가나"}, {"t": "다라", "b": True}])

# 개체(도형·글 상자) - 본문 문단에 매인다
OB = copy.deepcopy(BASE)
OB["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "가"}]}, {"id": "t1", "type": "table", "cols": [100], "rows": [{"id": "r1", "cells": [{"id": "c1", "blocks": [{"id": "cp", "type": "p", "runs": []}]}]}]}]
O = lambda **kw: {"id": "o1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 20, "w": 30, "h": 10, **kw}  # noqa: E731
def ob(*objs):  # noqa: E302
    d = copy.deepcopy(OB); d["objects"] = list(objs); return d  # noqa: E702
check("개체 - 기본 도형 통과", P.validate(ob(O())) is None, P.validate(ob(O())))
check("개체 - 안의 글(문단) · 선·채움·뒤로 통과", P.validate(ob(O(fill="#eee", line={"c": "accent", "w": 2, "dash": "dot"}, z="behind", rel="para", valign="bottom", pad=2, blocks=[{"id": "ot", "type": "p", "runs": [{"t": "글"}]}]))) is None)
for name, o, word in [("모르는 모양", O(shape="star"), "shape"), ("없는 문단에 매임", O(anchor="nope"), "anchor"), ("칸 안 문단에는 못 맴", O(anchor="cp"), "anchor"), ("표에는 못 맴", O(anchor="t1"), "anchor"),
                      ("크기 없음", O(w=0, h=0), "w·h"), ("자리 글자", O(x="10"), "x·y"), ("선 굵기 범위", O(line={"w": 99}), "line"), ("선에 글", O(shape="line", blocks=[]), "선에는"),
                      ("모르는 종류", O(type="chart"), "개체 종류"), ("rel", O(rel="sheet"), "rel")]:
    e = P.validate(ob(o))
    check(f"개체 거절 - {name}", isinstance(e, str) and word in e, e)
check("개체 - id 는 블록과 겹치면 안 된다", "중복" in str(P.validate(ob(O(id="p1")))), P.validate(ob(O(id="p1"))))
nz = P.normalize(ob(O(anchor="gone"), {"type": "shape", "shape": "line", "anchor": "p1", "x": 0, "y": 0, "w": 10, "h": 0}))
check("개체 정규화 - 매인 문단이 없어지면 첫 문단에 · 빠진 id 채움", nz["objects"][0]["anchor"] == "p1" and isinstance(nz["objects"][1].get("id"), str) and P.validate(nz) is None, nz["objects"])
check("개체 - walk 가 개체와 그 안의 블록을 돈다", [p for p, _ in P.walk(ob(O(blocks=[{"id": "ot", "type": "p", "runs": []}])))][-2:] == [("objects", "o1"), ("objects", "o1", "ot")])

# 표 너비·정렬 · 행 높이 · 칸 세로 정렬(5c4f9b2)
def tb(**kw):  # noqa: E302
    d = copy.deepcopy(OB); t = d["blocks"][1]  # noqa: E702
    t.update(kw.get("t", {})); t["rows"][0].update(kw.get("r", {})); t["rows"][0]["cells"][0].update(kw.get("c", {}))  # noqa: E702
    return P.validate(d)
check("표 - width 10 · 60 · 100 · align center/right · 행 h 12 · 칸 valign top/middle/bottom 통과",
      all(tb(t={"width": w, **({"align": a} if a else {})}, r={"h": h}, c={"valign": va}) is None for w, a, h, va in [(10, "center", 12, "top"), (60, "right", 0.5, "middle"), (100, None, 30, "bottom")]),
      [tb(t={"width": w, **({"align": a} if a else {})}, r={"h": h}, c={"valign": va}) for w, a, h, va in [(10, "center", 12, "top"), (60, "right", 0.5, "middle"), (100, None, 30, "bottom")]])
for name, kw, word in [("width 9", {"t": {"width": 9}}, "width"), ("width 101", {"t": {"width": 101}}, "width"), ("width 글자", {"t": {"width": "60"}}, "width"), ("width 참거짓", {"t": {"width": True}}, "width"),
                       ("행 h 0", {"r": {"h": 0}}, "행 h"), ("행 h 음수", {"r": {"h": -3}}, "행 h"), ("행 h 글자", {"r": {"h": "12"}}, "행 h"),
                       ("칸 valign center", {"c": {"valign": "center"}}, "valign"), ("칸 valign 없는 값", {"c": {"valign": "top-left"}}, "valign"),
                       ("표 align 없는 값", {"t": {"width": 60, "align": "middle"}}, "align")]:
    e = tb(**kw)
    check(f"표 거절 - {name}", isinstance(e, str) and word in e, e)

# 칸별 테두리(PG-123) - border = {top|right|bottom|left: none | thick}
check("표 - 칸 border 통과(네 변 · 한 변 · 빈 dict)", all(tb(c={"border": b}) is None for b in [{"top": "none", "right": "thick", "bottom": "thick", "left": "none"}, {"bottom": "thick"}, {}]),
      [tb(c={"border": b}) for b in [{"top": "none", "right": "thick", "bottom": "thick", "left": "none"}, {"bottom": "thick"}, {}]])
for name, bd in [("모르는 변", {"middle": "none"}), ("모르는 값", {"top": "thin"}), ("값 None", {"left": None}), ("dict 아님(글자)", "thick"), ("dict 아님(목록)", ["top"])]:
    e = tb(c={"border": bd})
    check(f"표 거절 - 칸 border {name}", isinstance(e, str) and "border" in e, e)

# 떠 있는 그림 개체(d1dc664) - type image · src · wrap(none | topbottom - 그림만)
IM = lambda **kw: {"id": "o1", "type": "image", "src": "assets/a.png", "anchor": "p1", "x": 10, "y": 20, "w": 30, "h": 20, **kw}  # noqa: E731
check("그림 개체 - 통과(쪽 기준 · 글 뒤 · 설명 · 문단 기준 위아래 wrap topbottom · wrap none)",
      all(P.validate(ob(o)) is None for o in [IM(), IM(z="behind", alt="설명"), IM(rel="para", wrap="topbottom"), IM(wrap="none")]),
      [P.validate(ob(o)) for o in [IM(), IM(z="behind", alt="설명"), IM(rel="para", wrap="topbottom"), IM(wrap="none")]])
for name, o, word in [("src 없음", {k: v for k, v in IM().items() if k != "src"}, "src"), ("src 빈 글", IM(src=""), "src"), ("src 글자 아님", IM(src=3), "src"),
                      ("그림에 글", IM(blocks=[{"id": "ot", "type": "p", "runs": []}]), "글"), ("wrap 모르는 값", IM(wrap="tight"), "wrap"), ("side 모르는 값", IM(rel="para", wrap="square", side="center"), "side"), ("도형에 side", O(side="right"), "side"),
                      ("도형에 wrap", O(wrap="topbottom"), "wrap"), ("크기 없음", IM(w=0, h=0), "w·h")]:
    e = P.validate(ob(o))
    check(f"그림 개체 거절 - {name}", isinstance(e, str) and word in e, e)

# 글자처럼 놓인 그림(글 조각 img) - {t: U+FFFC, img: {src, w?, h?, alt?}}
OBJ = P.OBJ
GI = {"src": "assets/a.png", "w": 20}
check("그림 조각 정규화 - 같은 그림 둘도 합치지 않는다 · 글은 U+FFFC 한 글자 · 그림 없는 U+FFFC 는 지움 · dict 아닌 img 는 글",
      P.norm_runs([{"t": "앞", "b": True}, {"t": OBJ, "img": GI}, {"t": OBJ, "img": GI}, {"t": "xx", "img": GI}, {"t": "가" + OBJ + "나"}, {"t": OBJ}, {"t": "다", "img": "z"}])
      == [{"t": "앞", "b": True}, {"t": OBJ, "img": GI}, {"t": OBJ, "img": GI}, {"t": OBJ, "img": GI}, {"t": "가나다"}])
# JS(nexa-text normalize)와 같은 결과 - 같은 입력을 node 로 돌려 견준다
import json  # noqa: E402
import subprocess  # noqa: E402
CASES = [[{"t": "앞", "b": True}, {"t": OBJ, "img": GI}, {"t": OBJ, "img": GI}, {"t": "뒤", "b": True}], [{"t": "xx", "img": GI}, {"t": "가" + OBJ}, {"t": OBJ}, {"t": "다", "img": "z"}, {"t": "라"}],
         [{"t": OBJ, "img": {"src": "b.png"}, "i": True, "u": False}, {"t": "가", "i": True}], [{"t": "가", "b": False}, {"t": ""}, {"t": "나"}, {"t": "다", "b": 1}],
         [{"t": "가", "en": "미주", "fn": "각주", "b": True}, {"t": "나", "en": "미주", "fn": "각주", "b": True}, {"t": "다", "en": "다른"}, {"t": "라", "en": ""}, {"img": GI, "t": OBJ, "en": "x"}]]
nexa_text = str(Path(__file__).resolve().parents[1] / "nexa-text.js").replace("\\", "/")
try:
    js = subprocess.run(["node", "-e", f"require({json.dumps(nexa_text)}); const c = JSON.parse(require('fs').readFileSync(0, 'utf8')); process.stdout.write(JSON.stringify(c.map((r) => globalThis.NexaText.normalize(r))));"],
                        input=json.dumps(CASES), capture_output=True, text=True, encoding="utf-8", timeout=30)
    got = json.loads(js.stdout)
except Exception as ex:  # noqa: BLE001
    got = f"node 실행 실패: {ex}"
check("그림 조각 정규화 - JS(nexa-text)와 Py 가 같다(키 순서까지)", got == [P.norm_runs(c) for c in CASES] and json.dumps(got, ensure_ascii=False) == json.dumps([P.norm_runs(c) for c in CASES], ensure_ascii=False), got)
GP = copy.deepcopy(OB)
GP["blocks"][0]["runs"] = [{"t": "가"}, {"t": OBJ, "img": {"src": "assets/a.png", "w": 20, "h": 10, "alt": "설명"}}, {"t": "나"}]
GP["blocks"][1]["rows"][0]["cells"][0]["blocks"][0]["runs"] = [{"t": OBJ, "img": {"src": "assets/b.png"}}]
GP["page"]["header"] = {"blocks": [{"id": "h1", "type": "p", "runs": [{"t": OBJ, "img": {"src": "assets/c.png", "w": 10}}, {"t": "머리"}]}]}
check("그림 조각 - 통과(본문 · 표 칸 · 머리말 · w·h·alt 있음/없음)", P.validate(GP) is None, P.validate(GP))
check("그림 조각 - run_images 가 본문·표 칸·머리말의 그림을 다 찾는다", sorted(r["img"]["src"] for _, r in P.run_images(GP)) == ["assets/a.png", "assets/b.png", "assets/c.png"], list(P.run_images(GP)))
check("그림 조각 - 정규화 뒤에도 그대로(normalize)", P.normalize(GP)["blocks"][0]["runs"] == GP["blocks"][0]["runs"], P.normalize(GP)["blocks"][0]["runs"])
for name, r, word in [("src 없음", {"t": OBJ, "img": {"w": 10}}, "src"), ("src 빈 글", {"t": OBJ, "img": {"src": " "}}, "src"), ("src 글자 아님", {"t": OBJ, "img": {"src": 3}}, "src"),
                      ("w 0", {"t": OBJ, "img": {"src": "a.png", "w": 0}}, "w·h"), ("h 음수", {"t": OBJ, "img": {"src": "a.png", "h": -1}}, "w·h"), ("w 글자", {"t": OBJ, "img": {"src": "a.png", "w": "20"}}, "w·h"),
                      ("w 참거짓", {"t": OBJ, "img": {"src": "a.png", "w": True}}, "w·h"), ("alt 글자 아님", {"t": OBJ, "img": {"src": "a.png", "alt": 1}}, "alt"),
                      ("모르는 키", {"t": OBJ, "img": {"src": "a.png", "x": 1}}, "모르는 키"), ("img dict 아님", {"t": OBJ, "img": "a.png"}, "img"),
                      ("글이 두 글자", {"t": OBJ + OBJ, "img": {"src": "a.png"}}, "U+FFFC"), ("글이 다른 글자", {"t": "가", "img": {"src": "a.png"}}, "U+FFFC")]:
    d = copy.deepcopy(OB)
    d["blocks"][0]["runs"] = [r]
    e = P.validate(d)
    check(f"그림 조각 거절 - {name}", isinstance(e, str) and word in e, e)
# 옆으로 흐름(2cf1c00) - wrap square · side left | right(그림만)
check("그림 개체 - 옆으로 흐름 통과(wrap square · side 없음 · left · right)",
      all(P.validate(ob(o)) is None for o in [IM(rel="para", wrap="square"), IM(rel="para", wrap="square", side="left"), IM(rel="para", wrap="square", side="right")]),
      [P.validate(ob(o)) for o in [IM(rel="para", wrap="square"), IM(rel="para", wrap="square", side="left"), IM(rel="para", wrap="square", side="right")]])

# 너비가 다른 단(columns.widths - PG-101) - 단 수만큼의 양수 비율 · 어느 단도 15% 이상 · 1단이면 보지 않음 · 모두 같으면 정규화가 지운다
def colw(c, where="page"):  # noqa: E302
    d = P.new_page("cw", "단 너비")
    if where == "page":
        d["page"]["columns"] = c
    else:
        d["blocks"] = [{"id": "p1", "type": "p", "runs": []}, {"id": "s1", "type": "break", "kind": "section", "columns": c}, {"id": "p2", "type": "p", "runs": []}]
    return d
_ok = [{"count": 2, "widths": [2, 1]}, {"count": 3, "gap": 6, "widths": [2, 1, 1]}, {"count": 4, "widths": [2, 1, 1, 1]}, {"count": 2, "widths": [1.5, 1]}]
check("단 너비 - 통과(2:1 · 2:1:1 · 2:1:1:1 · 소수) · 문서와 구역 나누기 둘 다", all(P.validate(colw(c)) is None and P.validate(colw(c, "sec")) is None for c in _ok),
      [(P.validate(colw(c)), P.validate(colw(c, "sec"))) for c in _ok])
_bad = [({"count": 2, "widths": [2]}, "widths"), ({"count": 2, "widths": [2, 0]}, "widths"), ({"count": 2, "widths": [2, -1]}, "widths"), ({"count": 2, "widths": "2,1"}, "widths"),
        ({"count": 2, "widths": [True, 1]}, "widths"), ({"count": 3, "widths": [6, 1, 1]}, "15%"), ({"count": 2, "widths": [9, 1]}, "15%")]
check("단 너비 - 거절(길이 · 0 · 음수 · 글 · bool · 15% 보다 좁은 단)", all(isinstance(P.validate(colw(c, w)), str) and word in P.validate(colw(c, w)) for c, word in _bad for w in ("page", "sec")),
      [P.validate(colw(c)) for c, _ in _bad])
_n1 = P.normalize(colw({"count": 2, "widths": [1, 1]})); _n2 = P.normalize(colw({"count": 1, "widths": [2, 1]})); _n3 = P.normalize(colw({"count": 2, "widths": [2, 1]}))
_n4 = P.normalize(colw({"count": 3, "widths": [1, 1, 1]}, "sec"))
check("단 너비 - 정규화: 모두 같으면 지움 · 1단이면 지움(검사도 통과) · 다르면 그대로 · 구역 나누기도",
      "widths" not in _n1["page"]["columns"] and "widths" not in _n2["page"]["columns"] and P.validate(colw({"count": 1, "widths": [2, 1]})) is None
      and _n3["page"]["columns"]["widths"] == [2, 1] and "widths" not in _n4["blocks"][1]["columns"], (_n1["page"], _n2["page"], _n3["page"], _n4["blocks"][1]))
check("단 너비 - columns_of 는 다른 너비일 때만 widths", [c.get("widths") for _, c in P.columns_of(colw({"count": 2, "widths": [2, 1]}, "sec"))] == [None, [2, 1]]
      and "widths" not in P.columns_of(colw({"count": 2, "widths": [1, 1]}))[0][1] and P.col_ratio({"count": 2, "widths": [1, 2]}) == [1, 2] and P.col_ratio({"count": 1, "widths": [1, 2]}) is None)

# 개체 회전 · 모서리 · 그림자(e7081d5 - 슬라이드 요소와 같은 이름·뜻)
def objd(**kw):  # noqa: E302
    d = P.new_page("ob", "개체")
    o = {"id": "o1", "type": "shape", "shape": kw.pop("shape", "rect"), "anchor": d["blocks"][0]["id"], "x": 10, "y": 10, "w": 40, "h": 20}
    o.update(kw); d["objects"] = [o]
    return d


_okv = [dict(rot=30), dict(rot=-90), dict(rot=3600), dict(rot=12.5), dict(radius=4), dict(radius=0), dict(shape="round", radius=1000), dict(shadow=True), dict(shape="ellipse", rot=45, shadow=True)]
check("개체 회전·모서리·그림자 - 통과(rot -3600~3600 · 소수 · radius rect/round 0~1000 · shadow true · 타원 회전·그림자)", all(P.validate(objd(**k)) is None for k in _okv), [P.validate(objd(**k)) for k in _okv])
_badv = [dict(rot=3601), dict(rot="30"), dict(rot=True), dict(shape="line", rot=10), dict(shape="arrow", rot=10), dict(radius=-1), dict(radius=1001), dict(shape="ellipse", radius=3),
         dict(radius="4"), dict(shadow=False), dict(shadow="yes"), dict(shape="line", shadow=True), dict(shape="arrow", shadow=True)]
check("개체 회전·모서리·그림자 - 거절(범위 밖 · 글 · bool · 선·화살표 회전·그림자 · radius 음수·1000 넘음·타원 · shadow false/글)", all(isinstance(P.validate(objd(**k)), str) for k in _badv),
      [(k, P.validate(objd(**k))) for k in _badv if not isinstance(P.validate(objd(**k)), str)])

# 그림 개체 투명도(ee68a60) - opacity 0~1 은 그림 개체만(도형은 색 #RRGGBBAA)
def imgd(**kw):  # noqa: E302
    d = P.new_page("ob", "그림")
    o = {"id": "g1", "type": "image", "src": "assets/a.png", "anchor": d["blocks"][0]["id"], "x": 10, "y": 10, "w": 40, "h": 20}
    o.update(kw); d["objects"] = [o]
    return d


_oko = [imgd(opacity=0.4), imgd(opacity=0), imgd(opacity=1), imgd(opacity=0.25, rot=30, shadow=True), objd(fill="#ff000080", line={"c": "#0000ff40"})]
check("투명도 - 통과(그림 opacity 0.4 · 0 · 1 · 회전·그림자와 같이 / 도형 채움·선 #RRGGBBAA)", all(P.validate(d) is None for d in _oko), [P.validate(d) for d in _oko])
_bado = [imgd(opacity=1.5), imgd(opacity=-0.1), imgd(opacity="0.5"), objd(opacity=0.5)]
check("투명도 - 거절(opacity 1 넘음 · 음수 · 글 · 도형의 opacity)", all(isinstance(P.validate(d), str) for d in _bado), [P.validate(d) for d in _bado])

# 표 5차 필드(bundle45 · ba54b84) - 표 line{c,w} · pad(mm) · band(true) · headFill · 칸 border 변 = none | thick | {w, c, dash}
def tbd(t=None, c=None):  # noqa: E302
    d = P.new_page("tb", "표 5차")
    tb = {"id": "t5", "type": "table", "cols": [50, 50], "rows": [{"id": "r0", "head": True, "cells": [{"id": "a", "blocks": []}, {"id": "b", "blocks": []}]},
                                                                  {"id": "r1", "cells": [{"id": "c", "blocks": [], **(c or {})}, {"id": "d", "blocks": []}]}], **(t or {})}
    d["blocks"] = [tb]
    return d


_ok5 = [tbd({"line": {"c": "#1F4E79", "w": 1.5}}), tbd({"line": {"w": 0.25}}), tbd({"line": {"w": 6}}), tbd({"line": {}}), tbd({"pad": 0}), tbd({"pad": 10}), tbd({"pad": 2.5}), tbd({"band": True}), tbd({"headFill": "#ddeeff"}),
        tbd(c={"border": {"top": "none", "left": "thick", "bottom": {"w": 2, "c": "#ff0000", "dash": "dash"}, "right": {"dash": "double"}}}), tbd(c={"border": {"top": {"dash": "dot"}, "bottom": {"dash": "solid", "w": 0.25}}}), tbd(c={"border": {}})]
check("표 5차 - 통과(line 색·굵기 0.25~6 · 빈 line · pad 0~10 · band true · headFill · 칸 변 none/thick/{w,c,dash solid|dash|dot|double} · 빈 border)", all(P.validate(d) is None for d in _ok5), [P.validate(d) for d in _ok5])
_bad5 = [tbd({"line": {"w": 0.2}}), tbd({"line": {"w": 6.5}}), tbd({"line": {"c": "red"}}), tbd({"line": {"x": 1}}), tbd({"line": "thick"}), tbd({"line": {"w": True}}), tbd({"pad": -1}), tbd({"pad": 11}), tbd({"pad": "2"}),
         tbd({"band": False}), tbd({"band": 1}), tbd({"headFill": "#ddd"}), tbd({"headFill": "blue"}),
         tbd(c={"border": {"top": "dash"}}), tbd(c={"border": {"top": {"w": 7}}}), tbd(c={"border": {"top": {"dash": "wave"}}}), tbd(c={"border": {"top": {"c": "#12345"}}}), tbd(c={"border": {"top": {"q": 1}}}), tbd(c={"border": {"middle": "none"}}), tbd(c={"border": "none"})]
check("표 5차 - 거절(line 굵기 범위 밖·글 색·모르는 키·글·bool · pad 음수·10 넘음·글 · band false·1 · headFill 3자리·이름 · 칸 변 모르는 값·굵기 7·dash wave·색 5자리·모르는 키·모르는 변·글)",
      all(isinstance(P.validate(d), str) for d in _bad5), [i for i, d in enumerate(_bad5) if not isinstance(P.validate(d), str)])

# 표 들여쓰기(bundle56 · b48ec57) - indent = 0 초과 100 이하(mm)
_i56 = lambda v: P.validate({**P.new_page("i", "i"), "blocks": [{"id": "t", "type": "table", "cols": [50, 50], "indent": v, "rows": [{"id": "r", "cells": [{"id": "a", "blocks": []}, {"id": "b", "blocks": []}]}]}]})  # noqa: E731
check("표 indent - 통과(0.5 · 20 · 100 · 12.5) / 거절(0 · 음수 · 100 넘음 · 글 · bool)",
      all(_i56(v) is None for v in (0.5, 20, 100, 12.5)) and all(isinstance(_i56(v), str) for v in (0, -5, 101, "20", True)),
      {str(v): _i56(v) for v in (0.5, 20, 100, 0, -5, 101, "20", True)})

# 칸마다 여백 형식 검사(bundle57 · 57e396d) - pad 0 · 2.5 · 10 통과 · 음수 · 10 초과 · 글 · bool · None 거절
def _v57(pad):  # noqa: E302
    d = P.new_page("v57", "칸 여백")
    d["blocks"] = [{"id": "t", "type": "table", "cols": [100], "rows": [{"id": "r", "cells": [{"id": "c", "pad": pad, "blocks": []}]}]}]
    return P.validate(d)
_g57 = {repr(v): _v57(v) for v in (0, 2.5, 10, -1, 10.5, "3", True, None)}  # noqa: E305
check("칸 pad - 0 · 2.5 · 10 통과 · -1 · 10.5 · '3' · True · None 거절(칸 pad 는 0~10)",
      all(_g57[k] is None for k in ("0", "2.5", "10")) and all(_g57[k] and "칸 pad" in _g57[k] for k in ("-1", "10.5", "'3'", "True", "None")), _g57)

print(f"\n실패 {len(fails)}" if fails else f"\n전부 통과 ({n}사례)")
sys.exit(1 if fails else 0)
