# -*- coding: utf-8 -*-
"""import_docx.py 시험 - 내보낸 .docx 를 다시 가져오면 같은 구조가 나오는지(왕복).  python studio/tests/page_import_test.py
Word 가 만든 문서의 가져오기는 따로(협업 세션의 Word 시험) - 여기는 우리 내보내기와의 왕복만 본다."""
import io
import struct
import sys
import zipfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_docx as X  # noqa: E402
import import_docx as I  # noqa: E402
import page_doc as P  # noqa: E402
import page_templates as PT  # noqa: E402

fails, n = [], 0


def check(name, ok, got=None):
    global n
    n += 1
    if not ok:
        fails.append(name)
        print(f"FAIL {name}" + (f" - {got!r}" if got is not None else ""))


def png(w, h):
    raw = b"".join(b"\x00" + b"\xcc\x55\x3d" * w for _ in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def shape(blocks):
    """비교용 꼴 - id 와 기본값을 뺀 구조."""
    out = []
    for b in blocks:
        if b["type"] == "p":
            x = {"p": [{k: v for k, v in r.items()} for r in b["runs"]]}
            for k in ("style", "align", "list", "indent", "line"):
                if b.get(k) is not None:
                    x[k] = b[k]
            out.append(x)
        elif b["type"] == "table":
            out.append({"table": [[{"span": (c.get("colspan", 1), c.get("rowspan", 1)), "fill": c.get("fill"), "valign": c.get("valign"), "border": c.get("border"), "blocks": shape(c["blocks"])} for c in r["cells"]] for r in b["rows"]],
                        "head": [bool(r.get("head")) for r in b["rows"]], "cols": [round(c) for c in b["cols"]],
                        "width": b.get("width"), "align": b.get("align"), "h": [r.get("h") for r in b["rows"]]})  # 표 너비·정렬 · 행 최소 높이 · 칸 세로 정렬(5c4f9b2)
        elif b["type"] == "image":
            out.append({"image": round(b.get("w", 0)), "align": b.get("align")})
        else:
            out.append({"break": b.get("kind", "page")})
    return out


sys.stdout.reconfigure(encoding="utf-8", errors="replace")
L = lambda i, kind, lv=0, **kw: {"id": i, "type": "p", "list": {"kind": kind, "level": lv, **kw}, "runs": [{"t": i}]}  # noqa: E731
src = P.normalize({"id": "d1", "title": "왕복 시험", "kind": "page",
                   "page": {"size": "B5", "orient": "landscape", "margin": {"t": 20, "r": 15, "b": 22, "l": 18},
                            "header": {"blocks": [{"id": "hd1", "type": "p", "align": "right", "runs": [{"t": "머리말 글"}]}]}, "number": {"show": True, "pos": "footer-center"}},
                   "blocks": [
                       {"id": "b0", "type": "p", "style": "title", "runs": [{"t": "문서 제목"}]},
                       {"id": "b1", "type": "p", "style": "h1", "runs": [{"t": "제목 & <꺾쇠>"}]},
                       {"id": "b2", "type": "p", "align": "justify", "indent": 10, "line": 2, "runs": [
                           {"t": "보통 "}, {"t": "굵게", "b": True}, {"t": "기울임", "i": True}, {"t": "밑줄", "u": "double"}, {"t": "취소", "s": True},
                           {"t": "색", "c": "#c8553d"}, {"t": "형광", "hl": "#ffff00"}, {"t": "2", "sup": True}, {"t": "크게", "size": 14},
                           {"t": "링크", "link": "https://example.com/?a=1&b=2"}, {"t": "漢字", "ruby": "한자"}, {"t": "줄\n바꿈\t탭"}]},
                       {"id": "b3", "type": "p", "style": "h2", "align": "center", "runs": [{"t": "작은 제목"}]},
                       L("n1", "number"), L("n2", "number", 1), L("u1", "bullet"), L("u2", "bullet", 2), L("c1", "check"), L("c2", "check", done=True),
                       {"id": "q1", "type": "p", "style": "quote", "runs": [{"t": "인용 글"}]},
                       {"id": "t1", "type": "table", "cols": [30, 30, 40], "width": 60, "align": "center", "rows": [
                           {"id": "r1", "head": True, "cells": [{"id": "c11", "blocks": [{"id": "p11", "type": "p", "runs": [{"t": "머리 1"}]}]}, {"id": "c12", "colspan": 2, "blocks": [{"id": "p12", "type": "p", "runs": [{"t": "머리 2-3"}]}]}]},
                           {"id": "r2", "h": 12, "cells": [{"id": "c21", "rowspan": 2, "fill": "#eeeeee", "border": {"top": "thick", "left": "none"}, "blocks": [{"id": "p21", "type": "p", "runs": [{"t": "세로 병합"}]}]}, {"id": "c22", "valign": "bottom", "blocks": [{"id": "p22", "type": "p", "runs": []}]}, {"id": "c23", "valign": "middle", "border": {"top": "none", "right": "thick", "bottom": "thick", "left": "none"}, "blocks": [{"id": "p23", "type": "p", "runs": [{"t": "가", "b": True}]}]}]},
                           {"id": "r3", "cells": [{"id": "c32", "blocks": [{"id": "p32", "type": "p", "runs": [{"t": "나"}]}]}, {"id": "c33", "border": {"bottom": "thick"}, "blocks": [{"id": "p33", "type": "p", "runs": [{"t": "다"}]}]}]}]},
                       {"id": "im1", "type": "image", "src": "assets/a.png", "w": 60},
                       {"id": "br1", "type": "break"},
                       {"id": "b9", "type": "p", "runs": [{"t": "둘째 쪽"}]},
                   ]})
data = X.build(src, images={"assets/a.png": (png(4, 2), 400, 200)})
doc, images, warn = I.read(data, doc_id="back")
check("가져온 문서 - 형식 통과·kind page", P.validate(doc) is None and doc["kind"] == "page", P.validate(doc))
check("제목 - 문서 정보의 제목", doc["title"] == "왕복 시험", doc["title"])
check("쪽 설정 - 용지·방향·여백", doc["page"]["size"] == "B5" and doc["page"]["orient"] == "landscape" and doc["page"]["margin"] == {"t": 20, "r": 15, "b": 22, "l": 18}, doc["page"])
check("머리말 글·정렬 · 쪽 번호 위치", [P.runs_text(b["runs"]) for b in doc["page"]["header"]["blocks"]] == ["머리말 글"] and doc["page"]["header"]["blocks"][0].get("align") == "right"
      and doc["page"]["number"] == {"show": True, "pos": "footer-center"} and doc["page"]["footer"]["blocks"] == [], doc["page"])
a, b = shape(src["blocks"]), shape(doc["blocks"])
check("블록 수·종류가 같다", [list(x)[0] for x in a] == [list(x)[0] for x in b], [list(x)[0] for x in b])
for k, (x, y) in enumerate(zip(a, b)):
    check(f"블록 {k}({list(x)[0]}) 왕복", x == y, {"보냄": x, "받음": y})
check("그림 바이트를 꺼낸다", len(images) == 1 and list(images.values())[0][:4] == b"\x89PNG")
check("옮기지 못한 것 없음(경고 0)", warn == [], warn)
# 다시 내보내도 같은 구조(가져오기 → 내보내기 → 가져오기)
doc2, _, _ = I.read(X.build(doc, images={next(iter(images)): (png(4, 2), 400, 200)}), doc_id="back2")
check("두 번 왕복해도 같다", shape(doc2["blocks"]) == shape(doc["blocks"]))
# 칸별 테두리(PG-123) 가져오기 규칙 - 보통 굵기(sz 8 이하)는 표의 테두리 그대로라 옮기지 않는다 · val none 도 없음
_zin = zipfile.ZipFile(io.BytesIO(data)); _bio = io.BytesIO()
with zipfile.ZipFile(_bio, "w", zipfile.ZIP_DEFLATED) as _zo:
    for _it in _zin.infolist():
        _b = _zin.read(_it.filename)
        if _it.filename == "word/document.xml":
            _b = _b.decode("utf-8").replace('<w:bottom w:val="single" w:sz="12"', '<w:bottom w:val="single" w:sz="4"').replace('<w:top w:val="nil"/>', '<w:top w:val="none"/>').encode("utf-8")
        _zo.writestr(_it, _b)
_d3, _, _ = I.read(_bio.getvalue(), doc_id="back3")
_t3 = [b for b in _d3["blocks"] if b["type"] == "table"][0]
_bs = [c.get("border") for r_ in _t3["rows"] for c in r_["cells"]]
check("칸 테두리 가져오기 - sz 4 아래 굵게는 버림 · val none 은 없음 · 나머지 그대로", {"top": "thick", "left": "none"} in _bs and {"top": "none", "right": "thick", "left": "none"} in _bs and not any(b and list(b) == ["bottom"] for b in _bs), _bs)

# 템플릿 11종 왕복 - 글이 빠지지 않는다
for name in PT.names():
    t = P.new_page("t-" + name, "제목", PT.load(name, "제목", "2026-11-26"))
    back, _, w = I.read(X.build(t), doc_id="b-" + name)
    text = lambda d: "|".join(P.runs_text(x["runs"]) for _, x in P.text_blocks({"blocks": d["blocks"], "page": {}}))  # noqa: E731
    check(f"템플릿 {name} - 본문 글이 그대로", text(t) == text(back), None)
    check(f"템플릿 {name} - 표·목록 수가 그대로", [sum(1 for x in d["blocks"] if x["type"] == "table") for d in (t, back)][0] == sum(1 for x in back["blocks"] if x["type"] == "table")
          and sum(1 for x in t["blocks"] if x.get("list")) == sum(1 for x in back["blocks"] if x.get("list")), w)
# 떠 있는 글 상자·도형 - Word 가 쓰는 꼴(AlternateContent 안에 새 형식과 옛 형식이 같이 있다)
NSX = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
       'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" xmlns:v="urn:schemas-microsoft-com:vml"')
TX = '<w:txbxContent><w:p><w:r><w:t>글</w:t></w:r><w:r><w:t xml:space="preserve"> 상자 글</w:t></w:r></w:p><w:p><w:r><w:rPr><w:b/></w:rPr><w:t>둘째 줄</w:t></w:r></w:p></w:txbxContent>'
body = (f'<w:p><w:r><w:t>앞 문단</w:t></w:r><w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wp:anchor><wps:wsp><wps:txbx>{TX}</wps:txbx></wps:wsp></wp:anchor></w:drawing></mc:Choice>'
        f'<mc:Fallback><w:pict><v:shape><v:textbox>{TX}</v:textbox></v:shape></w:pict></mc:Fallback></mc:AlternateContent></w:r></w:p>'
        '<w:p><w:r><w:drawing><wp:anchor><wps:wsp/></wp:anchor></w:drawing></w:r></w:p><w:p><w:r><w:t>뒤 문단</w:t></w:r></w:p>')
bio = io.BytesIO()
with zipfile.ZipFile(bio, "w") as zz:
    zz.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {NSX}><w:body>{body}</w:body></w:document>')
tb, _, tw = I.read(bio.getvalue(), doc_id="tb")
texts = [P.runs_text(x["runs"]) for x in tb["blocks"] if x["type"] == "p"]
check("글 상자 - 글을 문단으로 꺼낸다(한 번만 · 순서)", texts == ["앞 문단", "글 상자 글", "둘째 줄", "뒤 문단"], texts)
check("글 상자 - 안의 서식 유지", tb["blocks"][2]["runs"] == [{"t": "둘째 줄", "b": True}], tb["blocks"][2])
check("글 상자·떠 있는 도형 - 경고", any("글 상자" in w for w in tw) and any("떠 있는" in w for w in tw), tw)

# 배치용 표(테두리 없음 · 칸 사이 세로선만) 왕복
for kind in ("none", "inner-v"):
    lay = P.normalize({"id": "l", "title": "t", "kind": "page", "blocks": [{"id": "t", "type": "table", "cols": [67, 33], "border": kind, "rows": [{"id": "r", "cells": [
        {"id": "a", "blocks": [{"id": "pa", "type": "p", "runs": [{"t": "왼쪽", "ruby": "S"}]}]}, {"id": "b", "blocks": [{"id": "pb", "type": "p", "list": {"kind": "number", "level": 0}, "runs": [{"t": "오른쪽"}]}]}]}]}]})
    xml = zipfile.ZipFile(io.BytesIO(X.build(lay))).read("word/document.xml").decode("utf-8")
    back, _, _ = I.read(X.build(lay), doc_id="lb")
    tb2 = back["blocks"][0]
    check(f"배치용 표 {kind} - DOCX 테두리·왕복", ('<w:top w:val="none"' in xml) and (('<w:insideV w:val="single"' in xml) == (kind == "inner-v")) and tb2.get("border") == kind
          and tb2["rows"][0]["cells"][0]["blocks"][0]["runs"] == [{"t": "왼쪽", "ruby": "S"}] and tb2["rows"][0]["cells"][1]["blocks"][0].get("list", {}).get("kind") == "number" and [round(c) for c in tb2["cols"]] == [67, 33], tb2)
check("표 border 값 검사", "border" in (P.validate({**P.normalize({"kind": "page", "blocks": []}), "blocks": [{"id": "t", "type": "table", "cols": [1], "border": "dotted", "rows": [{"id": "r", "cells": [{"id": "c", "blocks": []}]}]}]}) or ""))

# 문단 음영(회색 상자) 왕복 - 줄 간격·정렬과 같이 있을 때 pPr 순서
sh = P.normalize({"id": "s", "title": "t", "kind": "page", "blocks": [{"id": "a", "type": "p", "style": "h2", "fill": "#e6e6e6", "line": 2, "align": "center", "indent": 5, "runs": [{"t": "상자"}]},
                                                                  {"id": "b", "type": "p", "list": {"kind": "bullet", "level": 0}, "fill": "#ffeecc", "runs": [{"t": "목록 음영"}]}]})
sx = zipfile.ZipFile(io.BytesIO(X.build(sh))).read("word/document.xml").decode("utf-8")
order = [sx.index(k) for k in ("<w:pStyle", '<w:shd w:val="clear" w:color="auto" w:fill="E6E6E6"', "<w:spacing", "<w:ind", "<w:jc")]
sb, _, _ = I.read(X.build(sh), doc_id="sb")
check("문단 음영 - pPr 순서(pStyle·shd·spacing·ind·jc)", order == sorted(order), order)
check("문단 음영 - 왕복", sb["blocks"][0].get("fill") == "#e6e6e6" and sb["blocks"][0].get("line") == 2 and sb["blocks"][1].get("fill") == "#ffeecc" and sb["blocks"][1]["list"]["kind"] == "bullet", sb["blocks"])

# 거절
for bad_name, payload in (("zip 이 아님", b"not a zip"), ("docx 가 아닌 zip", (lambda: (lambda bio: (zipfile.ZipFile(bio, "w").writestr("a.txt", "x"), bio.getvalue())[1])(io.BytesIO()))())):
    try:
        I.read(payload)
        check(f"거절: {bad_name}", False)
    except ValueError:
        check(f"거절: {bad_name}", True)

# CLI --blocks - 문서를 만들지 않고 블록(JSON)만 꺼낸다(요청 첨부를 있는 문서에 넣을 때). 임시 작업 공간에서
import json as _json  # noqa: E402
import subprocess as _sp  # noqa: E402
import tmpfiles as _tmp  # noqa: E402
import export_docx as _X  # noqa: E402
import page_doc as _P  # noqa: E402
with _tmp.temp_dir("nx-impblk-") as _d:
    _ws = Path(_d) / "slides"
    (_ws / "decks").mkdir(parents=True)
    (_ws / "nexa-slide.json").write_text('{"title": "t"}', encoding="utf-8")
    _src = _P.new_page("s", "첨부 문서")
    _src["blocks"] = [{"id": "a", "type": "p", "style": "h1", "runs": [{"t": "첨부 제목"}]}, {"id": "b", "type": "p", "runs": [{"t": "굵은 ", "b": True}, {"t": "글"}]}]
    (_ws / "첨부 파일.docx").write_bytes(_X.build(_src))
    _r = _sp.run([sys.executable, str(Path(__file__).resolve().parents[1] / "import_docx.py"), "-W", str(_ws), str(_ws / "첨부 파일.docx"), "--blocks"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    _out = _ws / "out" / "import" / "첨부_파일" / "page.json"
    _j = _json.loads(_out.read_text(encoding="utf-8")) if _out.is_file() else {}
    _bs = _j.get("blocks") or []
    check("CLI --blocks - out/import/<이름>/page.json 에 블록(서식 유지) · 덱은 만들지 않는다",
          _r.returncode == 0 and len(_bs) == 2 and _bs[0].get("style") == "h1" and _bs[1]["runs"][0] == {"t": "굵은 ", "b": True} and not list((_ws / "decks").glob("*.json")) and "styles" in _j,
          (_r.returncode, _r.stdout[-300:], _r.stderr[-300:], _bs))

# 각주 왕복 - 내보낸 각주가 바로 앞 글자의 fn 으로 돌아온다
import export_docx as _X2  # noqa: E402
import page_doc as _P2  # noqa: E402
_fd = _P2.new_page("f", "각주")
_fd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문장 끝", "fn": "첫째 각주"}, {"t": " 뒤 글"}]}, {"id": "p2", "type": "p", "runs": [{"t": "둘", "fn": "둘째"}]}]
_rd, _, _rw = I.read(_X2.build(_fd), doc_id="g", title="각주")
_r1 = _rd["blocks"][0]["runs"]
check("각주 왕복 - 앞 글자에 fn · 나머지 글은 그대로 · 경고 없음",
      "".join(r["t"] for r in _r1) == "첫 문장 끝 뒤 글" and [r.get("fn") for r in _r1 if r.get("fn")] == ["첫째 각주"] and next(r for r in _r1 if r.get("fn"))["t"].endswith("끝")
      and _rd["blocks"][1]["runs"][0].get("fn") == "둘째" and not any("각주" in w for w in _rw) and _P2.validate(_P2.normalize(_rd)) is None, (_r1, _rd["blocks"][1], _rw))

# 미주 왕복(PG-105) - 내보낸 미주가 바로 앞 글자의 en 으로 · 글·순서 그대로 · 묶음 블록은 끝에 하나 · 같은 글자의 각주와 함께
_ed = _P2.new_page("e", "미주")
_ed["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문장 끝", "en": "첫째 미주", "fn": "같은 자리 각주"}, {"t": " 뒤 글"}]},
                 {"id": "t1", "type": "table", "cols": [100], "rows": [{"id": "r1", "cells": [{"id": "c1", "blocks": [{"id": "cp", "type": "p", "runs": [{"t": "칸 글", "en": "칸 미주"}]}]}]}]},
                 {"id": "p2", "type": "p", "runs": [{"t": "둘", "en": "셋째 미주"}]}]
_erd, _, _erw = I.read(_X2.build(_ed), doc_id="h", title="미주")
_er1 = _erd["blocks"][0]["runs"]
_ecell = _erd["blocks"][1]["rows"][0]["cells"][0]["blocks"][0]["runs"]
check("미주 왕복 - 앞 글자에 en(각주와 같은 글자) · 글·순서 그대로 · 묶음 블록 끝에 하나 · 경고 없음 · 형식 검사 통과",
      "".join(r["t"] for r in _er1) == "첫 문장 끝 뒤 글" and [(r["t"], r.get("en"), r.get("fn")) for r in _er1 if r.get("en")] == [("끝", "첫째 미주", "같은 자리 각주")]
      and [r.get("en") for r in _ecell if r.get("en")] == ["칸 미주"] and [x for _, x in _P2.endnotes(_erd)] == ["첫째 미주", "칸 미주", "셋째 미주"]
      and [b["type"] for b in _erd["blocks"]].count("endnotes") == 1 and _erd["blocks"][-1]["type"] == "endnotes" and not any("미주" in w for w in _erw) and _P2.validate(_erd) is None,
      (_er1, _ecell, [b["type"] for b in _erd["blocks"]], _erw))

# 다단 왕복 - 구역마다의 단이 구역 나누기(columns)로 돌아온다
_cd = _P2.new_page("c", "다단")
_cd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "한 단 머리글"}]}, {"id": "s1", "type": "break", "kind": "section", "columns": {"count": 2, "gap": 10}},
                 {"id": "p2", "type": "p", "runs": [{"t": "두 단 본문"}]}, {"id": "s2", "type": "break", "kind": "section", "columns": {"count": 1}}, {"id": "p4", "type": "p", "runs": [{"t": "다시 한 단"}]}]
_cr, _, _cw = I.read(_X2.build(_cd), doc_id="g", title="다단")
_shape = [(b["type"], b.get("kind"), (b.get("columns") or {}).get("count"), "".join(r["t"] for r in b.get("runs") or [])) for b in _cr["blocks"]]
check("다단 왕복 - 문단 · 구역 나누기(2단, 간격 10) · 문단 · 구역 나누기(1단) · 문단 · 쪽 나누기는 생기지 않는다",
      _shape == [("p", None, None, "한 단 머리글"), ("break", "section", 2, ""), ("p", None, None, "두 단 본문"), ("break", "section", 1, ""), ("p", None, None, "다시 한 단")]
      and _cr["blocks"][1]["columns"].get("gap") == 10 and "columns" not in _cr["page"] and not any("단" in w for w in _cw) and _P2.validate(_P2.normalize(_cr)) is None, (_shape, _cr["page"].get("columns"), _cw))
_c2 = _P2.new_page("c2", "두 단"); _c2["page"]["columns"] = {"count": 2, "gap": 6}
_c2r, _, _ = I.read(_X2.build(_c2), doc_id="g2", title="두 단")
check("다단 왕복 - 문서 전체 2단은 page.columns 로", _c2r["page"].get("columns") == {"count": 2, "gap": 6} and not any(b["type"] == "break" for b in _c2r["blocks"]), _c2r["page"].get("columns"))

# 개체(도형·글 상자) 왕복 - 내보낸 떠 있는 도형이 개체로 돌아온다(자리·크기·모양·선·채움·안의 글·글 뒤)
_od = _P2.new_page("o", "개체")
_od["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "p2", "type": "p", "runs": [{"t": "둘째 문단"}]}]
_od["objects"] = [
    {"id": "o1", "type": "shape", "shape": "ellipse", "anchor": "p2", "rel": "page", "x": 30, "y": 40, "w": 50, "h": 20, "line": {"c": "#C8553D", "w": 1.5, "dash": "dash"}},
    {"id": "o2", "type": "shape", "shape": "rect", "anchor": "p2", "rel": "para", "x": 5, "y": -3, "w": 60, "h": 25, "fill": "#EEEEEE", "line": None, "z": "behind", "valign": "middle",
     "blocks": [{"id": "ot", "type": "p", "runs": [{"t": "상자 글", "b": True}]}]},
    {"id": "o3", "type": "shape", "shape": "arrow", "anchor": "p1", "x": 20, "y": 60, "w": 40, "h": 10, "flip": True},
    {"id": "o4", "type": "shape", "shape": "brace-l", "anchor": "p1", "x": 10, "y": 80, "w": 4, "h": 30}]
_or, _, _ow = I.read(_X2.build(_od), doc_id="g", title="개체")
_ob = {o["shape"]: o for o in _or.get("objects") or []}
_pid = {"".join(r["t"] for r in b.get("runs") or []): b["id"] for b in _or["blocks"] if b["type"] == "p"}
check("개체 왕복 - 4개 · 모양 · 매인 문단 · 형식 검사 통과 · 글 상자 글이 본문으로 새지 않는다",
      set(_ob) == {"ellipse", "rect", "arrow", "brace-l"} and _ob["ellipse"]["anchor"] == _pid["둘째 문단"] and _ob["arrow"]["anchor"] == _pid["첫 문단"]
      and _P2.validate(_P2.normalize(_or)) is None and [b for b in _or["blocks"] if b["type"] == "p" and "상자 글" in "".join(r["t"] for r in b["runs"])] == [], (_or.get("objects"), _pid, _ow))
check("개체 왕복 - 쪽 기준 자리·크기 · 선 색·굵기·점선", (_ob["ellipse"]["rel"], _ob["ellipse"]["x"], _ob["ellipse"]["y"], _ob["ellipse"]["w"], _ob["ellipse"]["h"]) == ("page", 30, 40, 50, 20)
      and _ob["ellipse"]["line"] == {"c": "#C8553D", "w": 1.5, "dash": "dash"}, _ob["ellipse"])
check("개체 왕복 - 문단 기준(음수) · 채움 · 선 없음 · 글 뒤 · 안의 글(굵게) · 세로 가운데", _ob["rect"]["rel"] == "para" and _ob["rect"]["y"] == -3 and _ob["rect"]["fill"] == "#EEEEEE" and _ob["rect"]["line"] is None
      and _ob["rect"].get("z") == "behind" and _ob["rect"].get("valign") == "middle" and _ob["rect"]["blocks"][0]["runs"] == [{"t": "상자 글", "b": True}], _ob["rect"])
check("개체 왕복 - 화살표(끝 화살촉)·위로 뒤집기 · 중괄호", _ob["arrow"].get("flip") is True and "blocks" not in _ob["arrow"] and (_ob["brace-l"]["w"], _ob["brace-l"]["h"]) == (4, 30), (_ob["arrow"], _ob["brace-l"]))
check("개체 왕복 - 옮긴 도형에는 '옮기지 않았다' 경고가 없다", not any("옮기지" in w or "글만" in w for w in _ow), _ow)

# 개체 회전 · 모서리 · 그림자 왕복(e7081d5) - rot · radius(rect 는 round 로 돌아옴 - 둥근 사각 도형) · shadow · 선 굵기
_rd = _P2.new_page("r", "회전")
_rd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}]
_rd["objects"] = [{"id": "r1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 10, "w": 50, "h": 20, "rot": 30, "radius": 4, "shadow": True, "line": {"w": 1.75},
                   "blocks": [{"id": "rt", "type": "p", "runs": [{"t": "돌린 상자"}]}]},
                  {"id": "r2", "type": "shape", "shape": "ellipse", "anchor": "p1", "x": 10, "y": 40, "w": 30, "h": 20, "rot": 270},
                  {"id": "r3", "type": "shape", "shape": "round", "anchor": "p1", "x": 60, "y": 70, "w": 40, "h": 20}]
_rr, _, _rw = I.read(_X2.build(_rd), doc_id="r", title="회전")
_rb = sorted(_rr.get("objects") or [], key=lambda o: (o["y"], o["x"]))
check("개체 회전·모서리·그림자 왕복 - rot 30 · radius 4(rect → round) · shadow · 선 1.75 · 글 / 타원 rot 270 · 그림자 없음 / round 기본(adj 16667)은 radius 없음 · 형식 검사 통과",
      len(_rb) == 3 and _rb[0].get("rot") == 30 and abs((_rb[0].get("radius") or 0) - 4) < 0.05 and _rb[0].get("shadow") is True and _rb[0]["shape"] == "round" and (_rb[0].get("line") or {}).get("w") == 1.75
      and _rb[1]["shape"] == "ellipse" and _rb[1].get("rot") == 270 and "shadow" not in _rb[1] and _rb[2]["shape"] == "round" and "radius" not in _rb[2] and _P2.validate(_P2.normalize(_rr)) is None,
      [{k: o.get(k) for k in ("shape", "rot", "radius", "shadow", "line", "y")} for o in _rb])

# 그림 개체 회전 · 그림자 왕복(f93b9bc)
_gr = _P2.new_page("gr", "돌린 그림")
_gr["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}]
_gr["objects"] = [{"id": "g1", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 30, "y": 40, "w": 50, "h": 25, "rot": 30, "shadow": True},
                  {"id": "g2", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "x": 5, "y": 2, "w": 40, "h": 20, "rot": 270, "wrap": "topbottom"}]
_grb = _X2.build(_gr, images={"assets/a.png": (png(4, 2), 400, 200)})
_grr, _, _grw = I.read(_grb, doc_id="gr", title="돌린 그림")
_gro = sorted([o for o in _grr.get("objects") or [] if o.get("type") == "image"], key=lambda o: o["w"], reverse=True)
check("그림 개체 회전·그림자 왕복 - 30° · 그림자 / 270° · 위아래(그림자 없음) · 형식 검사 통과",
      len(_gro) == 2 and _gro[0].get("rot") == 30 and _gro[0].get("shadow") is True and _gro[1].get("rot") == 270 and "shadow" not in _gro[1] and _gro[1].get("wrap") == "topbottom"
      and _P2.validate(_P2.normalize(_grr)) is None, [{k: o.get(k) for k in ("w", "rot", "shadow", "wrap")} for o in _gro])

# 좌우 · 상하 뒤집기 왕복(0.26.59) - 닫힌 도형 · 글 상자 · 그림의 flipH · flipV(a:xfrm 속성) · 선의 기울기 flip(flipV)은 그대로 다른 필드
_fl = _P2.new_page("fl", "뒤집기")
_fl["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}]
_fl["objects"] = [{"id": "f1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 10, "w": 50, "h": 20, "flipH": True, "rot": 30},
                  {"id": "f2", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 40, "w": 40, "h": 20, "flipV": True, "blocks": [{"id": "ft", "type": "p", "runs": [{"t": "뒤집은 상자"}]}]},
                  {"id": "f3", "type": "shape", "shape": "arrow", "anchor": "p1", "x": 10, "y": 70, "w": 40, "h": 10, "flip": True},
                  {"id": "f4", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 80, "y": 100, "w": 50, "h": 25, "flipH": True, "flipV": True}]
check("뒤집기 - 형식 검사 통과(닫힌 도형 · 글 상자 · 그림 flipH · flipV · 선 flip) · 선에 flipH 는 막음",
      _P2.validate(_P2.normalize(_fl)) is None and _P2.validate(_P2.normalize({**_fl, "objects": [{**_fl["objects"][2], "flipH": True}]})) is not None, _P2.validate(_P2.normalize(_fl)))
_flr, _, _ = I.read(_X2.build(_fl, images={"assets/a.png": (png(4, 2), 400, 200)}), doc_id="fl", title="뒤집기")
_flo = sorted(_flr.get("objects") or [], key=lambda o: (o["y"], o["x"]))
check("뒤집기 왕복 - 도형 flipH(+rot 30) · 글 상자 flipV(글 그대로) · 화살표 flip(flipH · flipV 없음) · 그림 flipH + flipV · 형식 검사 통과",
      [(o.get("type"), o.get("flipH"), o.get("flipV"), o.get("flip"), o.get("rot")) for o in _flo] == [("shape", True, None, None, 30), ("shape", None, True, None, None), ("shape", None, None, True, None), ("image", True, True, None, None)]
      and _flo[1]["blocks"][0]["runs"][0]["t"] == "뒤집은 상자" and _P2.validate(_P2.normalize(_flr)) is None,
      [{k: o.get(k) for k in ("type", "shape", "flipH", "flipV", "flip", "rot")} for o in _flo])

# 돌린 그림 자리 왕복(Word 규칙) - Word 도 wp:posOffset 을 돌리기 전 w×h 상자 기준으로 쓰므로(가운데가 같다 - Word 16.0 PDF 대조) 내보내기 · 가져오기 모두 환산 없이 같은 값.
#   가로세로 바꿈 범위(45 ≤ r < 135 · 225 ≤ r < 315)와 경계 · 넓은 · 세로로 긴 그림 · 위아래 · 옆으로 흐름(왼쪽/오른쪽) · 쪽 기준 글 앞
_rw = _P2.new_page("rw", "돌린 그림 자리")
_rw["blocks"], _rw["objects"], _rwk = [], [], {}
for _i, ((_w, _h), _r, _how) in enumerate([(s, r, how) for s in ((30, 15), (15, 30)) for r in (30, 44.9, 45, 90, 134.9, 135, 225, 270, 315) for how in ("topbottom", "left", "right", "page")]):
    _pid, _alt = f"p{_i}", f"rw{_i}"
    _rw["blocks"].append({"id": _pid, "type": "p", "runs": [{"t": "돌린 그림 자리 시험 문단 " * 4}]})
    _o = {"id": f"g{_i}", "type": "image", "src": "assets/a.png", "anchor": _pid, "w": _w, "h": _h, "rot": _r, "alt": _alt}
    _o.update({"topbottom": {"rel": "para", "wrap": "topbottom", "x": 40, "y": 3}, "left": {"rel": "para", "wrap": "square", "x": 0, "y": 2},
               "right": {"rel": "para", "wrap": "square", "side": "right", "x": 0, "y": 2}, "page": {"rel": "page", "x": 30.5, "y": 120.2}}[_how])
    _rw["objects"].append(_o)
    _rwk[_alt] = _o
_rwr, _, _ = I.read(_X2.build(_rw, images={"assets/a.png": (png(4, 2), 400, 200)}), doc_id="rw", title="돌린 그림 자리")
# 세로 자리는 저장 값 y 가 아니라 **그려지는 자리(max(0, y) + floatY)** 로 견준다(PG-196): 내보내기가 posOffset 을 편집기가 그리는 자리(y + floatY)로 쓰므로
#   다시 가져오면 y 가 그 값이 되고, 그 y 에서는 둘러싸기 상자가 이미 문단 안이라 floatY 가 0(또는 0.05 안의 반올림 몫)이 되어 화면 자리는 같다.
#   floatY 가 0 인 그림(y 가 충분히 크거나 · 세로가 줄어드는 각도 · 쪽 기준)은 y 도 그대로. 가져오기는 0.1mm 로 반올림하므로 ±0.06 안
_KEYS = ("rel", "wrap", "side", "x", "w", "h", "rot")
_drawn = lambda o: max(0.0, float(o.get("y") or 0)) + _X2.float_y(o)  # noqa: E731
_rwbad = [(a, {k: o.get(k) for k in _KEYS + ("y",)}, {k: _rwk[a].get(k) for k in _KEYS + ("y",)}) for o in _rwr.get("objects") or [] for a in [o.get("alt")]
          if a in _rwk and (any(o.get(k) != _rwk[a].get(k) for k in _KEYS) or abs(_drawn(o) - _drawn(_rwk[a])) > 0.06 or (not _X2.float_y(_rwk[a]) and o.get("y") != _rwk[a].get("y")))]
check(f"돌린 그림 자리 왕복 - {len(_rwk)}개(넓은·세로로 긴 × 30 · 44.9 · 45 · 90 · 134.9 · 135 · 225 · 270 · 315 × 위아래 · 옆 왼쪽/오른쪽 · 쪽 기준) x · w · h · rot · 배치 그대로 · 그려지는 세로 자리(y + floatY) 같음 · floatY 0 이면 y 도 그대로",
      not _rwbad and sum(1 for o in _rwr.get("objects") or [] if o.get("alt") in _rwk) == len(_rwk), _rwbad[:4])
_rwmv = sorted({a for o in _rwr.get("objects") or [] for a in [o.get("alt")] if a in _rwk and _X2.float_y(_rwk[a])})
check("돌린 그림 자리 왕복 - 내린 그림(floatY > 0)은 다시 가져온 뒤 floatY ≤ 0.05(다시 내리지 않음 - 두 번 왕복해도 자리 불변)",
      len(_rwmv) > 10 and all(_X2.float_y(o) <= 0.05 for o in _rwr.get("objects") or [] if o.get("alt") in _rwmv), len(_rwmv))
_rwr2, _, _ = I.read(_X2.build(_rwr, images={o["src"]: (png(4, 2), 400, 200) for o in _rwr.get("objects") or []}), doc_id="rw2", title="돌린 그림 자리 2")
_rwy1 = {o.get("alt"): (o.get("y"), round(_drawn(o), 2)) for o in _rwr.get("objects") or []}
_rwy2 = {o.get("alt"): (o.get("y"), round(_drawn(o), 2)) for o in _rwr2.get("objects") or []}
check("돌린 그림 자리 두 번째 왕복 - y · 그려지는 자리 모두 첫 왕복과 같음(고정점)", _rwy1 == _rwy2, [(k, _rwy1.get(k), _rwy2.get(k)) for k in _rwy1 if _rwy1.get(k) != _rwy2.get(k)][:4])

# 개체 투명도 왕복(ee68a60) - 채움·선 #RRGGBBAA · 그림 opacity
_ta = _P2.new_page("ta", "투명도")
_ta["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}]
_ta["objects"] = [{"id": "s1", "type": "shape", "shape": "rect", "anchor": "p1", "x": 10, "y": 10, "w": 50, "h": 20, "fill": "#ff000080", "line": {"c": "#0000ff40"}},
                  {"id": "s2", "type": "shape", "shape": "ellipse", "anchor": "p1", "x": 10, "y": 40, "w": 30, "h": 20, "fill": "#00ff00"},
                  {"id": "g1", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 30, "y": 80, "w": 50, "h": 25, "opacity": 0.4},
                  {"id": "g2", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 100, "y": 80, "w": 40, "h": 20}]
_tar, _, _taw = I.read(_X2.build(_ta, images={"assets/a.png": (png(4, 2), 400, 200)}), doc_id="ta", title="투명도")
_tas = sorted([o for o in _tar.get("objects") or [] if o.get("type") == "shape"], key=lambda o: o["y"])
_tai = sorted([o for o in _tar.get("objects") or [] if o.get("type") == "image"], key=lambda o: o["w"], reverse=True)
check("개체 투명도 왕복 - 채움 #FF000080 · 선 #0000FF40 · 6자리 채움은 6자리 · 그림 opacity 0.4 · 없는 그림은 없음 · 형식 검사 통과",
      len(_tas) == 2 and _tas[0].get("fill") == "#FF000080" and (_tas[0].get("line") or {}).get("c") == "#0000FF40" and _tas[1].get("fill") == "#00FF00"
      and len(_tai) == 2 and _tai[0].get("opacity") == 0.4 and "opacity" not in _tai[1] and _P2.validate(_P2.normalize(_tar)) is None,
      ([{k: o.get(k) for k in ("fill", "line")} for o in _tas], [o.get("opacity") for o in _tai]))

# 떠 있는 그림 왕복(d1dc664) - 쪽 기준 글 앞 · 문단 기준 글 뒤 · 위아래 → 그림 개체(자리·크기·z·wrap·설명 · 매인 문단)
_fi = _P2.new_page("fi", "떠 있는 그림")
_fi["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "첫 문단"}]}, {"id": "p2", "type": "p", "runs": [{"t": "둘째 문단"}]}]
_fi["objects"] = [{"id": "g1", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "page", "x": 30, "y": 40, "w": 50, "h": 25, "alt": "앞 그림"},
                  {"id": "g2", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "x": 5, "y": 2, "w": 40, "h": 20, "z": "behind"},
                  {"id": "g3", "type": "image", "src": "assets/a.png", "anchor": "p2", "rel": "para", "x": 0, "y": 0, "w": 60, "h": 30, "wrap": "topbottom"},
                  {"id": "g4", "type": "image", "src": "assets/a.png", "anchor": "p1", "rel": "para", "x": 0, "y": 0, "w": 30, "h": 20, "wrap": "square"},  # 옆으로 흐름(2cf1c00)
                  {"id": "g5", "type": "image", "src": "assets/a.png", "anchor": "p2", "rel": "para", "x": 0, "y": 4, "w": 25, "h": 15, "wrap": "square", "side": "right"}]
_fr, _fimg, _fw = I.read(_X2.build(_fi, images={"assets/a.png": (png(4, 2), 400, 200)}), doc_id="fg", title="떠 있는 그림")
_fpid = {b["id"]: "".join(r["t"] for r in b.get("runs") or []) for b in _fr["blocks"] if b["type"] == "p"}
_fs = lambda o: {k: o.get(k) for k in ("type", "rel", "x", "y", "w", "h", "z", "wrap", "side", "alt")} | {"anchor": _fpid.get(o.get("anchor"))}  # noqa: E731
_want = [_fs({**o, "anchor": o["anchor"]}) | {"anchor": {"p1": "첫 문단", "p2": "둘째 문단"}[o["anchor"]], "rel": o.get("rel", "page")} for o in _fi["objects"]]
_got = [_fs(o) for o in _fr.get("objects") or []]
_key = lambda o: (o["anchor"], o["w"])  # noqa: E731 - 가져오면 문서 차례(매인 문단 순)로 온다
check("떠 있는 그림 왕복 - 5개 · 자리·크기·글 뒤·위아래·옆으로 흐름(왼쪽·오른쪽 side)·설명·매인 문단 같음(매인 문단·너비 순)", sorted(_got, key=_key) == sorted(_want, key=_key), {"보냄": _want, "받음": _got})
check("떠 있는 그림 왕복 - 그림 파일을 꺼냄 · 본문에 그림 블록이 생기지 않음 · 형식 검사 통과 · 둘러싸기 경고 없음",
      len(_fimg) >= 1 and all((o.get("src") or "") in _fimg for o in _fr.get("objects") or []) and not [b for b in _fr["blocks"] if b["type"] == "image"]
      and _P2.validate(_P2.normalize(_fr)) is None and not any("둘러싸기" in w for w in _fw), (list(_fimg), _fw, _P2.validate(_P2.normalize(_fr))))

# 글자처럼 놓인 그림 왕복 - 글이 있는 문단의 inline 그림은 그 자리의 글 조각(img)으로 · 그림만 있는 문단은 지금처럼 그림 블록
_O = _P2.OBJ
_ir = _P2.new_page("ir", "글자처럼")
_ir["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "앞 "}, {"t": _O, "img": {"src": "assets/a.png", "w": 20, "h": 10, "alt": "줄 안"}}, {"t": " 뒤", "b": True}]},
                 {"id": "i1", "type": "image", "src": "assets/a.png", "w": 40},
                 {"id": "p2", "type": "p", "runs": [{"t": "끝"}]}]
_irr, _irimg, _ = I.read(_X2.build(_ir, images={"assets/a.png": (png(4, 2), 400, 200)}), doc_id="ir", title="글자처럼")
_irp = [b for b in _irr["blocks"] if b["type"] == "p"]
_seq = [("img", r["img"].get("w"), r["img"].get("h"), r["img"].get("alt")) if r.get("img") else (r["t"], bool(r.get("b"))) for r in (_irp[0]["runs"] if _irp else [])]
check("글자처럼 왕복 - 한 문단 안 글 + 그림 + 글(크기 20×10 · 설명 · 뒤 글 굵게)", _seq == [("앞 ", False), ("img", 20.0, 10.0, "줄 안"), (" 뒤", True)], _seq)
check("글자처럼 왕복 - 그림만 있는 문단은 그림 블록 그대로(높이 h 를 붙이지 않음)", [b["type"] for b in _irr["blocks"]] == ["p", "image", "p"] and "h" not in _irr["blocks"][1], [(b["type"], b.get("w"), b.get("h")) for b in _irr["blocks"]])
check("글자처럼 왕복 - 그림 파일을 꺼냄(글 조각의 src 도) · 형식 검사 통과", (_irp[0]["runs"][1]["img"]["src"] if len(_irp[0]["runs"]) > 1 and _irp[0]["runs"][1].get("img") else None) in _irimg and _P2.validate(_irr) is None,
      (list(_irimg), _P2.validate(_irr)))
with _tmp.temp_dir("nexa-irun-imp-") as _wsd:  # 작업 공간 경로로 바꾸기 - 블록 그림과 글 조각 그림 모두
    I.save_images(_irr, _irimg, _wsd, "ir")
    _srcs = [_irr["blocks"][1]["src"], _irp[0]["runs"][1]["img"]["src"]]
    check("글자처럼 왕복 - save_images 가 글 조각 그림의 src 도 작업 공간 경로로", all(s.startswith("assets/images/ir-") and (Path(_wsd) / s).is_file() for s in _srcs), _srcs)
_tt, _, _ = I.read(_X2.build({**_ir, "title": ""}, images={"assets/a.png": (png(4, 2), 400, 200)}), doc_id="ir2")
check("글자처럼 왕복 - 제목이 없으면 첫 문단 글에서(그림 자리 글자는 빼고)", _P2.OBJ not in _tt["title"], _tt["title"])
# 옆으로 흐름 가져오기 규칙(2cf1c00) - 빽빽하게(wrapTight) · 투과(wrapThrough)도 square · 맞춤이 없으면 가로 자리 60mm 넘으면 오른쪽 · x 는 0
_zb = zipfile.ZipFile(io.BytesIO(_X2.build(_fi, images={"assets/a.png": (png(4, 2), 400, 200)}))); _bo = io.BytesIO()
_SQ = '<wp:wrapSquare wrapText="bothSides"/>'
_tight = '<wp:wrapTight wrapText="bothSides"><wp:wrapPolygon edited="0"><wp:start x="0" y="0"/><wp:lineTo x="0" y="21600"/><wp:lineTo x="21600" y="21600"/><wp:lineTo x="0" y="0"/></wp:wrapPolygon></wp:wrapTight>'
_thru = '<wp:wrapThrough wrapText="bothSides"><wp:wrapPolygon edited="0"><wp:start x="0" y="0"/><wp:lineTo x="0" y="21600"/><wp:lineTo x="21600" y="21600"/><wp:lineTo x="0" y="0"/></wp:wrapPolygon></wp:wrapThrough>'
with zipfile.ZipFile(_bo, "w", zipfile.ZIP_DEFLATED) as _zo:
    for _it in _zb.infolist():
        _b = _zb.read(_it.filename)
        if _it.filename == "word/document.xml":
            _t = _b.decode("utf-8")
            _t = _t.replace(_SQ, _tight, 1).replace(_SQ, _thru)
            _t = _t.replace("<wp:align>right</wp:align>", "<wp:posOffset>2520000</wp:posOffset>").replace("<wp:align>left</wp:align>", "<wp:posOffset>360000</wp:posOffset>")
            _b = _t.encode("utf-8")
        _zo.writestr(_it, _b)
_tr, _, _tw = I.read(_bo.getvalue(), doc_id="ft", title="빽빽")
_sqs = sorted([(o.get("wrap"), o.get("side"), o.get("x"), o.get("w")) for o in _tr.get("objects") or [] if o.get("wrap") == "square"], key=lambda t: t[3])
check("옆으로 흐름 가져오기 - wrapTight · wrapThrough 도 square · 맞춤 없이 70mm → 오른쪽 · 10mm → 왼쪽(side 없음) · x 0 · 형식 검사 통과",
      _sqs == [("square", "right", 0.0, 25.0), ("square", None, 0.0, 30.0)] and _P2.validate(_P2.normalize(_tr)) is None, (_sqs, _tw))

# 너비가 다른 단 왕복(PG-101) - w:col 너비들 → 비율(가장 좁은 단 = 1) · 같은 너비면 widths 없음
_wd = _P2.new_page("w", "단 너비"); _wd["page"]["columns"] = {"count": 2, "gap": 8, "widths": [2, 1]}
_wd["blocks"] = [{"id": "p1", "type": "p", "runs": [{"t": "넓은 단"}]}, {"id": "s1", "type": "break", "kind": "section", "columns": {"count": 3, "gap": 6, "widths": [1, 1, 2]}},
                 {"id": "p2", "type": "p", "runs": [{"t": "세 단"}]}, {"id": "s2", "type": "break", "kind": "section", "columns": {"count": 2, "gap": 8}}, {"id": "p3", "type": "p", "runs": [{"t": "같은 두 단"}]}]
_wr, _, _ww = I.read(_X2.build(_P2.normalize(_wd)), doc_id="w", title="단 너비")
_wsec = [b.get("columns") for b in _wr["blocks"] if b.get("type") == "break" and b.get("kind") == "section"]
check("단 너비 왕복 - 문서 2:1 · 구역 3단 1:1:2 · 같은 너비 2단은 widths 없음 · 형식 검사 통과",
      _wr["page"].get("columns", {}).get("widths") == [2, 1] and [c.get("widths") for c in _wsec] == [[1, 1, 2], None] and [c["count"] for c in _wsec] == [3, 2]
      and _P2.validate(_P2.normalize(_wr)) is None, (_wr["page"].get("columns"), _wsec, _ww))

# 구역이 여럿이고 머리말·꼬리말 참조가 앞 구역에만 있는 문서(ece03ac) - Word 는 '앞과 같게'인 구역에 참조를 적지 않는다 → 마지막 구역에서 못 찾으면 앞 구역으로 거슬러 찾는다.
# (우리 내보내기도 참조를 첫 구역에만 적는다 - 마지막 sectPr 에 있으면 앞으로 옮겨 같은 꼴을 만들고, 구역마다 참조 수로 그 꼴인지 본다)
import re as _re  # noqa: E402
_hs = _P2.new_page("hs", "구역 머리말")
_hs["page"]["header"] = {"blocks": [{"id": "h1", "type": "p", "runs": [{"t": "앞 구역 머리말"}]}]}
_hs["page"]["footer"] = {"blocks": [{"id": "f1", "type": "p", "runs": [{"t": "앞 구역 꼬리말"}]}]}
_hs["page"]["number"] = {"show": True, "pos": "footer-right"}
_hs["blocks"] = [{"id": "s1", "type": "p", "runs": [{"t": "첫 구역 글"}]}, {"id": "sb", "type": "break", "kind": "section", "columns": {"count": 2}}, {"id": "s2", "type": "p", "runs": [{"t": "둘째 구역 글"}]}]
_zh = zipfile.ZipFile(io.BytesIO(_X2.build(_hs))); _ho = io.BytesIO(); _moved = []
with zipfile.ZipFile(_ho, "w", zipfile.ZIP_DEFLATED) as _zo:
    for _it in _zh.infolist():
        _b = _zh.read(_it.filename)
        if _it.filename == "word/document.xml":
            _t = _b.decode("utf-8")
            _secs = [m.start() for m in _re.finditer(r"<w:sectPr\b", _t)]
            _last = _secs[-1]; _lend = _t.index("</w:sectPr>", _last)
            _refs = _re.findall(r"<w:(?:header|footer)Reference\b[^>]*/>", _t[_last:_lend])
            _moved = _refs
            _body = _t[_last:_lend]
            for _r in _refs:
                _body = _body.replace(_r, "", 1)
            _t = _t[:_last] + _body + _t[_lend:]
            _first = _secs[0]; _open = _t.index(">", _first) + 1
            _t = _t[:_open] + "".join(_refs) + _t[_open:]
            _s2 = [m.start() for m in _re.finditer(r"<w:sectPr\b", _t)]
            _refN = [len(_re.findall(r"<w:(?:header|footer)Reference\b", _t[x:_t.index("</w:sectPr>", x)])) for x in _s2]  # 구역마다 참조 수(앞 → 마지막)
            _b = _t.encode("utf-8")
        _zo.writestr(_it, _b)
_hd, _, _hw = I.read(_ho.getvalue(), doc_id="hs2", title="구역 머리말")
_ht = [P.runs_text(b["runs"]) for b in (_hd["page"].get("header") or {}).get("blocks") or []]
_ft = [P.runs_text(b["runs"]) for b in (_hd["page"].get("footer") or {}).get("blocks") or []]
check("구역 머리말 - 마지막 구역에 참조가 없고 앞 구역에만 있어도 머리말 · 꼬리말 · 쪽 번호가 들어온다(거슬러 찾기)",
      len(_secs) == 2 and _refN[0] >= 2 and _refN[-1] == 0 and _ht == ["앞 구역 머리말"] and "앞 구역 꼬리말" in "".join(_ft) and (_hd["page"].get("number") or {}).get("show") is True,
      {"secs": len(_secs), "refs": _refN, "moved": len(_moved), "header": _ht, "footer": _ft, "number": _hd["page"].get("number"), "warn": _hw})

# 표 5차 왕복(bundle45 · ba54b84) - line · pad · 칸 변 개체는 그대로 · 줄무늬·머리글 색은 칸 바탕(fill)으로 돌아온다(DOCX 에 band 표시가 없다 - 모양은 같다)
import export_docx as _X5  # noqa: E402
_C5 = lambda i, **k: {"id": i, "blocks": [{"id": "p" + i, "type": "p", "runs": [{"t": i}]}], **k}  # noqa: E731
_t5 = {"id": "t5", "type": "table", "cols": [30, 70], "line": {"c": "#1f4e79", "w": 1.5}, "pad": 2, "band": True, "headFill": "#ddeeff",
       "rows": [{"id": "r0", "head": True, "cells": [_C5("h0"), _C5("h1")]}] + [{"id": f"r{r}", "cells": [_C5(f"a{r}", **({"border": {"top": {"w": 2, "c": "#ff0000", "dash": "dash"}, "left": "thick", "bottom": "none", "right": {"w": 2.25, "c": "#333333", "dash": "double"}}} if r == 1 else {})), _C5(f"b{r}")]} for r in range(1, 5)]}
_b5, _, _w5 = I.read(_X5.build(P.normalize({"id": "d5", "title": "표 5차", "kind": "page", "blocks": [_t5]})), doc_id="d5b")
_r5 = next(b for b in _b5["blocks"] if b["type"] == "table")
check("표 5차 왕복 - line {1.5pt · #1f4e79} · pad 2 · 칸 변(dash 빨강 2pt · thick · none · double) 그대로 · 머리글 행 유지 · 경고 없음",
      _r5.get("line") == {"w": 1.5, "c": "#1f4e79"} and _r5.get("pad") == 2 and _r5["rows"][1]["cells"][0].get("border") == _t5["rows"][1]["cells"][0]["border"] and [bool(r.get("head")) for r in _r5["rows"]] == [True, False, False, False, False] and not _w5,
      {"line": _r5.get("line"), "pad": _r5.get("pad"), "border": _r5["rows"][1]["cells"][0].get("border"), "warn": _w5})
check("표 5차 왕복 - 머리글 색 · 줄무늬는 표 속성으로 되읽는다(headFill #ddeeff · band · 칸 채움 없음 - 0.25.114 부터, 전에는 칸 바탕으로 돌아왔다)",
      _r5.get("headFill") == "#ddeeff" and _r5.get("band") is True and not any(c.get("fill") for r in _r5["rows"] for c in r["cells"]),
      {"headFill": _r5.get("headFill"), "band": _r5.get("band"), "fills": [[c.get("fill") for c in r["cells"]] for r in _r5["rows"]]})
_t0 = {"id": "t0", "type": "table", "cols": [50, 50], "rows": [{"id": "s0", "head": True, "cells": [_C5("x0"), _C5("x1")]}, {"id": "s1", "cells": [_C5("y0"), _C5("y1")]}]}
_b0, _, _ = I.read(_X5.build(P.normalize({"id": "d0", "title": "기본 표", "kind": "page", "blocks": [_t0]})), doc_id="d0b")
_r0 = next(b for b in _b0["blocks"] if b["type"] == "table")
check("표 5차 왕복 - 새 필드 없는 표는 line · pad · band · headFill · 칸 fill·border 가 생기지 않는다",
      not any(k in _r0 for k in ("line", "pad", "band", "headFill")) and not any(c.get("fill") or c.get("border") for r in _r0["rows"] for c in r["cells"]), {k: _r0.get(k) for k in ("line", "pad", "band", "headFill")})

# 머리글 색 · 줄무늬 접기(bundle48 · 6735d23 _fold_table_fills) - 접을 것 · 접지 않을 것 · 두 번 왕복 같음 · 알려진 한계
def _f48(extra=None, rows=4, head=True, fills=None):  # noqa: E302
    rs = [{"id": f"r{i}", **({"head": True} if head and i == 0 else {}), "cells": [_C5(f"a{i}"), _C5(f"b{i}")]} for i in range(rows)]
    for (ri, ci), v in (fills or {}).items():
        rs[ri]["cells"][ci]["fill"] = v
    t = {"id": "t", "type": "table", "cols": [50, 50], **(extra or {}), "rows": rs}
    def one(tb):  # noqa: E306
        b, _, w = I.read(_X5.build(P.normalize({"id": "d", "title": "접기", "kind": "page", "blocks": [tb]})), doc_id="db")
        return next(x for x in b["blocks"] if x["type"] == "table"), w
    a, w = one(t)
    b2, _ = one(a)
    k = lambda x: ({q: x.get(q) for q in ("border", "line", "band", "headFill")}, [[c.get("fill") for c in r["cells"]] for r in x["rows"]])  # noqa: E731
    return k(a), k(b2) == k(a), w
_STY48 = {"기본": {}, "줄무늬": {"band": True, "headFill": "#dbe5f1", "line": {"c": "#bbbbbb"}}, "옅은 선": {"line": {"c": "#bbbbbb"}}, "굵은 선": {"line": {"c": "#333333", "w": 1}}, "선 없음": {"border": "none"}}  # noqa: E305
_s48 = {n: _f48(v) for n, v in _STY48.items()}
check("접기 - 표 스타일 5가지: 왕복 뒤 border · line · band · headFill 이 보낸 것과 같고(칸 채움 없음) 두 번 왕복해도 같음",
      all(r[0][0] == {q: v.get(q) for q in ("border", "line", "band", "headFill")} and not any(any(row) for row in r[0][1]) and r[1] and not r[2] for r, v in zip(_s48.values(), _STY48.values())),
      {n: r[0] for n, r in _s48.items()})
_n1 = _f48(fills={(2, 0): "#eeeeee"})
_n2 = _f48(fills={(0, 0): "#ff0000", (0, 1): "#00ff00"})
_n3 = _f48({"band": True}, rows=5, fills={})
_n3m = _f48({"band": True}, rows=5)
_n4 = _f48(fills={(2, 0): "#f5f5f5"})
check("접지 않음 - 한 칸만 회색(그 칸 fill 그대로 · band 없음) · 머리글 칸 색이 서로 다름(칸 fill 그대로 · headFill 없음) · 본문 둘째 행의 한 칸만 #f5f5f5(band 아님)",
      _n1[0][1][2][0] == "#eeeeee" and not _n1[0][0]["band"] and _n2[0][1][0] == ["#ff0000", "#00ff00"] and not _n2[0][0]["headFill"] and _n4[0][1][2][0] == "#f5f5f5" and not _n4[0][0]["band"] and _n1[1] and _n2[1] and _n4[1],
      {"한 칸": _n1[0], "머리글 다름": _n2[0], "한 칸 f5": _n4[0]})
_m48 = _f48({"band": True, "headFill": "#ddeeff"}, rows=6)
_h48 = _f48({"headFill": "#ddeeff"}, head=False)
check("접기 - 머리글 없는 표 + band 는 band(머리글 없으니 headFill 없음) · 머리글 행 + headFill + band 6행 = 둘 다 접힘 · 두 번 왕복 같음",
      _m48[0][0]["band"] is True and _m48[0][0]["headFill"] == "#ddeeff" and not any(any(r) for r in _m48[0][1]) and _m48[1] and _h48[0][0]["headFill"] is None and _h48[1],
      {"6행": _m48[0], "머리글 없음": _h48[0]})
_k1 = _f48({"band": True}, rows=2)
_k2 = _f48({}, rows=6, fills={(i, j): "#f5f5f5" for i in (2, 4) for j in (0, 1)})
_k3 = _f48({"border": "none", "headFill": "#dbe5f1"})
check("알려진 한계 - 본문 1행 band 는 사라짐(보이는 차이 없음) · 손으로 둘째·넷째 행을 #f5f5f5 로 칠한 표는 band 로 읽힘(모양 같음) · 선 없음 표의 headFill 은 내보내기에서 안 칠해 사라짐(전과 같음)",
      _k1[0][0]["band"] is None and _k2[0][0]["band"] is True and not any(any(r) for r in _k2[0][1]) and _k3[0][0]["headFill"] is None and _k3[0][0]["border"] == "none",
      {"1행": _k1[0], "손으로": _k2[0], "선 없음": _k3[0]})

# 표 들여쓰기 왕복(bundle56 · b48ec57) - 우리 indent 그대로 · Word 의 작은 tblInd(음수 · 0.5mm 미만 · pct 형식 · 100mm 넘음)는 들여쓰기로 안 읽음
import re as _re56  # noqa: E402
_d56 = P.normalize({"id": "d", "title": "들여쓰기", "kind": "page", "blocks": [{"id": "t", "type": "table", "cols": [50, 50], "indent": 20, "rows": [{"id": "r", "cells": [_C5("a"), _C5("b")]}]}]})
_r56 = next(b for b in I.read(_X5.build(_d56), doc_id="x")[0]["blocks"] if b["type"] == "table")
def _w56(ins):  # noqa: E302
    base = _X5.build(P.normalize({"id": "d", "title": "w", "kind": "page", "blocks": [{"id": "t", "type": "table", "cols": [50, 50], "rows": [{"id": "r", "cells": [_C5("a"), _C5("b")]}]}]}))
    z = zipfile.ZipFile(io.BytesIO(base)); x = z.read("word/document.xml").decode()
    x = _re56.sub(r"(<w:tblW [^>]*/>)", lambda m: m.group(1) + ins, x, count=1)
    buf = io.BytesIO(); zo = zipfile.ZipFile(buf, "w")
    for n_ in z.namelist():
        zo.writestr(n_, x if n_ == "word/document.xml" else z.read(n_))
    zo.close()
    return next(b for b in I.read(buf.getvalue(), doc_id="y")[0]["blocks"] if b["type"] == "table").get("indent")
_ws56 = {k: _w56(v) for k, v in {"음수": '<w:tblInd w:w="-108" w:type="dxa"/>', "0.35mm": '<w:tblInd w:w="20" w:type="dxa"/>', "pct": '<w:tblInd w:w="500" w:type="pct"/>', "105.8mm": '<w:tblInd w:w="6000" w:type="dxa"/>', "20mm": '<w:tblInd w:w="1134" w:type="dxa"/>'}.items()}  # noqa: E305
check("표 indent 왕복 20 그대로 · Word tblInd 음수 · 0.35mm · pct · 105.8mm 는 안 읽음 · 1134(20mm)는 20",
      _r56.get("indent") == 20 and _ws56 == {"음수": None, "0.35mm": None, "pct": None, "105.8mm": None, "20mm": 20.0}, {"rt": _r56.get("indent"), "word": _ws56})

# 표 들여쓰기 2(bundle56b · f476c3d) - Word 의 가운데 · 오른쪽 정렬 표(jc)는 tblInd 를 안 읽음(워드도 무시)
_wc56 = {k: _w56(v) for k, v in {"center": '<w:jc w:val="center"/><w:tblInd w:w="1134" w:type="dxa"/>', "right": '<w:jc w:val="right"/><w:tblInd w:w="1134" w:type="dxa"/>', "left": '<w:jc w:val="left"/><w:tblInd w:w="1134" w:type="dxa"/>'}.items()}
check("표 indent 가져오기 - jc center · right 면 tblInd 무시 · left 는 20mm", _wc56 == {"center": None, "right": None, "left": 20.0}, _wc56)

# 칸마다 여백 왕복(bundle57 · 57e396d) - 우리 pad 그대로(0 · 2.5 · 10 · 합친 칸) · Word tcMar 네 변이 다르면 · dxa 가 아닌 값(글자)이면 안 읽음 · 10mm 넘으면 10
_d57 = P.normalize({"id": "d", "title": "칸 여백", "kind": "page", "blocks": [{"id": "t", "type": "table", "cols": [25, 25, 25, 25], "rows": [
    {"id": "r0", "cells": [dict(_C5("a"), pad=0), dict(_C5("b"), pad=2.5), dict(_C5("c"), pad=10), _C5("d")]}, {"id": "r1", "cells": [dict(_C5("e"), pad=4, colspan=2), _C5("f"), _C5("g")]}]}]})
_r57 = next(b for b in I.read(_X5.build(_d57), doc_id="x")[0]["blocks"] if b["type"] == "table")
_rp57 = [[c.get("pad") for c in r["cells"]] for r in _r57["rows"]]
def _w57(mar):  # noqa: E302
    base = _X5.build(P.normalize({"id": "d", "title": "w", "kind": "page", "blocks": [{"id": "t", "type": "table", "cols": [50, 50], "rows": [{"id": "r", "cells": [_C5("a"), _C5("b")]}]}]}))
    z = zipfile.ZipFile(io.BytesIO(base)); x = z.read("word/document.xml").decode()
    x = _re56.sub(r"(<w:tcW [^>]*/>)", lambda m: m.group(1) + "<w:tcMar>" + mar + "</w:tcMar>", x, count=1)
    buf = io.BytesIO(); zo = zipfile.ZipFile(buf, "w")
    for n_ in z.namelist():
        zo.writestr(n_, x if n_ == "word/document.xml" else z.read(n_))
    zo.close()
    return next(b for b in I.read(buf.getvalue(), doc_id="y")[0]["blocks"] if b["type"] == "table")["rows"][0]["cells"][0].get("pad")
_side57 = lambda t, l, b, r: f'<w:top w:w="{t}" w:type="dxa"/><w:left w:w="{l}" w:type="dxa"/><w:bottom w:w="{b}" w:type="dxa"/><w:right w:w="{r}" w:type="dxa"/>'  # noqa: E731
_ws57 = {"같음 170": _w57(_side57(170, 170, 170, 170)), "다름": _w57(_side57(0, 108, 0, 108)), "두 변만": _w57('<w:left w:w="170" w:type="dxa"/><w:right w:w="170" w:type="dxa"/>'), "1000(17.6mm)": _w57(_side57(1000, 1000, 1000, 1000)), "글자": _w57(_side57("x", "x", "x", "x"))}  # noqa: E305
check("칸 pad 왕복 0 · 2.5 · 10 · 없음 · 합친 칸 4 그대로 · Word tcMar 네 변 같음 170 → 3.0 · 다름 · 두 변만 · 글자 → 안 읽음 · 1000 → 10",
      _rp57 == [[0, 2.5, 10, None], [4, None, None]] and _ws57 == {"같음 170": 3.0, "다름": None, "두 변만": None, "1000(17.6mm)": 10, "글자": None}, {"rt": _rp57, "word": _ws57})

print(f"\n실패 {len(fails)}" if fails else f"\n전부 통과 ({n}사례)")
sys.exit(1 if fails else 0)
