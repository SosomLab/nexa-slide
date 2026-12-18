# -*- coding: utf-8 -*-
"""슬라이드 댓글 ↔ PPTX 왕복 시험(pptx_comments.py · export_pptx · import_pptx).
    python3 studio/tests/comments_pptx_test.py
- 스레드 2개(요소에 단 것 · 좌표) · 답글 · 해결 · 한글 · 여러 줄 · 작성자 2명 → PPTX(최신 댓글) → 다시 읽어 같은가
- zip 안 파트 · 관계 · 콘텐츠 타입 · cm 자식 순서 · 댓글 달린 슬라이드만 p14:creationId
- 댓글이 없는 덱은 댓글 파트 · creationId 를 넣지 않는다(바이트 회귀는 engine_regress.py 가 본다)
- 옛 형식(ppt/comments/comment1.xml + commentAuthors.xml · p15 답글)도 읽는다"""
import copy
import os
import sys
import zipfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
os.environ.setdefault("NEXA_SLIDE_WORKSPACE", str(STUDIO.parent / "example"))
sys.path.insert(0, str(STUDIO))
import export_pptx  # noqa: E402
import import_pptx  # noqa: E402
import pptx_comments as PC  # noqa: E402
import tmpfiles  # noqa: E402
from lxml import etree  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {detail}"))
    if not ok:
        FAILS.append(name)


DECK = {"id": "cmt-test", "title": "댓글 시험", "slides": [
    {"id": "s01", "elements": [{"id": "e01", "type": "text", "x": 96, "y": 120, "w": 480, "h": 80, "text": "제목 글", "size": 32},
                               {"id": "e02", "type": "rect", "x": 700, "y": 300, "w": 200, "h": 120, "fill": "surface-container"}],
     "comments": [
         {"id": "c1", "author": "홍길동", "at": "2026-12-18T01:02:03.456Z", "text": "제목을 더 짧게\n두 줄째 <&> \"따옴표\"", "anchor": {"el": "e01", "x": 576, "y": 120},
          "replies": [{"id": "r1", "author": "Kim Lee", "at": "2026-12-18T02:00:00.000Z", "text": "네, 고치겠습니다"}]},
         {"id": "c2", "author": "Kim Lee", "at": "2026-12-18T03:00:00.000Z", "text": "여기 빈 자리 확인", "resolved": True, "anchor": {"x": 1000, "y": 600}},
     ]},
    {"id": "s02", "elements": [{"id": "e01", "type": "text", "x": 96, "y": 120, "w": 480, "h": 80, "text": "둘째 장", "size": 28}]},
]}

with tmpfiles.temp_dir("cmtpptx") as d:
    out = Path(d) / "c.pptx"
    export_pptx.export(copy.deepcopy(DECK), out)
    z = zipfile.ZipFile(out)
    names = z.namelist()
    cm_parts = [n for n in names if n.startswith("ppt/comments/modernComment_")]
    check("파트 - ppt/authors.xml", "ppt/authors.xml" in names, names)
    check("파트 - 댓글 파트 하나(댓글 달린 장만)", len(cm_parts) == 1 and cm_parts[0].startswith("ppt/comments/modernComment_100_"), cm_parts)
    ct = z.read("[Content_Types].xml").decode("utf-8")
    check("콘텐츠 타입 - comments Override", f'PartName="/{cm_parts[0]}" ContentType="{PC.CT_COMMENTS}"' in ct if cm_parts else False, ct[-600:])
    check("콘텐츠 타입 - authors Override", f'PartName="/ppt/authors.xml" ContentType="{PC.CT_AUTHORS}"' in ct)
    srels = z.read("ppt/slides/_rels/slide1.xml.rels").decode("utf-8")
    check("관계 - 슬라이드 1 → 댓글 파트", PC.RT_COMMENTS in srels and ("../comments/" + cm_parts[0].split("/")[-1]) in srels, srels)
    check("관계 - 슬라이드 2 에는 없음", PC.RT_COMMENTS not in z.read("ppt/slides/_rels/slide2.xml.rels").decode("utf-8"))
    prels = z.read("ppt/_rels/presentation.xml.rels").decode("utf-8")
    check("관계 - presentation → authors", PC.RT_AUTHORS in prels and 'Target="authors.xml"' in prels, prels)
    s1, s2 = z.read("ppt/slides/slide1.xml").decode("utf-8"), z.read("ppt/slides/slide2.xml").decode("utf-8")
    cid = cm_parts[0].rsplit("_", 1)[1].split(".")[0] if cm_parts else ""
    check("creationId - 댓글 달린 장만 · 파트 이름의 cId 와 같다", "creationId" in s1 and f'val="{int(cid, 16)}"' in s1 and "creationId" not in s2, s1[-300:])
    check("creationId - p:extLst 가 p:sld 의 마지막 자식", etree.fromstring(z.read("ppt/slides/slide1.xml"))[-1].tag.endswith("}extLst"))
    _ext = etree.fromstring(z.read("ppt/slides/slide1.xml"))[-1]
    _rid = next((r.split('Id="')[1].split('"')[0] for r in srels.split("<Relationship ")[1:] if PC.RT_COMMENTS in r), None)
    check("commentRel - creationId 앞 · r:id = 댓글 관계(PowerPoint 16 꼴)", [e.get("uri") for e in _ext] == [PC.COMMENT_REL_EXT, PC.CREATION_EXT]
          and _ext[0][0].tag == f"{{{PC.P188}}}commentRel" and _ext[0][0].get(f"{{{PC.NS_R}}}id") == _rid and _rid,
          [(e.get("uri"), [dict(c.attrib) for c in e]) for e in _ext])
    check("commentRel - 네임스페이스 선언 꼴(p188 은 그 요소에)", f'<p188:commentRel xmlns:p188="{PC.P188}" r:id="{_rid}"/>' in s1, s1[-400:])
    cmx = etree.fromstring(z.read(cm_parts[0]))
    cms = cmx.findall(f"{{{PC.P188}}}cm")
    check("cm 2개", len(cms) == 2)
    order = [etree.QName(c).localname for c in cms[0]]
    check("cm 자식 순서 - sldMkLst · pos · replyLst · txBody", order == ["sldMkLst", "pos", "replyLst", "txBody"], order)
    mk = cms[0].find(f"{{{PC.PC}}}sldMkLst/{{{PC.PC}}}sldMk")
    check("sldMk - sldId 256 · cId", mk is not None and mk.get("sldId") == "256" and mk.get("cId") == str(int(cid, 16)))
    pos = cms[0].find(f"{{{PC.P188}}}pos")
    check("pos - 요소 오른쪽 위(EMU)", pos.get("x") == str(576 * 9525) and pos.get("y") == str(120 * 9525), dict(pos.attrib))
    check("status - 해결된 것만 resolved", cms[1].get("status") == "resolved" and cms[0].get("status") is None)
    check("created - 시간대 없는 UTC 밀리초", cms[0].get("created") == "2026-12-18T01:02:03.456", cms[0].get("created"))
    check("created - 밀리초 0 이면 뺀다(PowerPoint 와 같다)", cms[0].find(f"{{{PC.P188}}}replyLst")[0].get("created") == "2026-12-18T02:00:00", cms[0].find(f"{{{PC.P188}}}replyLst")[0].get("created"))
    au = etree.fromstring(z.read("ppt/authors.xml"))
    al = au.findall(f"{{{PC.P188}}}author")
    check("authors - 2명 · id · name · initials · userId · providerId", len(al) == 2 and {a.get("name") for a in al} == {"홍길동", "Kim Lee"}
          and all(a.get("id", "").startswith("{") and a.get("initials") and a.get("userId") and a.get("providerId") == "None" for a in al), [dict(a.attrib) for a in al])
    ids = {a.get("name"): a.get("id") for a in al}
    check("authorId 연결", cms[0].get("authorId") == ids["홍길동"] and cms[0].find(f"{{{PC.P188}}}replyLst")[0].get("authorId") == ids["Kim Lee"])
    z.close()

    # 같은 덱을 두 번 내보내면 댓글 파트가 바이트까지 같다(GUID · cId 가 입력으로 정해진다)
    out2 = Path(d) / "c2.pptx"
    export_pptx.export(copy.deepcopy(DECK), out2)
    with zipfile.ZipFile(out2) as z2, zipfile.ZipFile(out) as z1:
        check("두 번 내보내기 - 댓글 · 작성자 파트 같음", all(z1.read(n) == z2.read(n) for n in cm_parts + ["ppt/authors.xml", "ppt/slides/slide1.xml"]))

    # 다시 읽기(import_pptx.extract → to_deck)
    doc = import_pptx.extract(out, Path(d) / "x", images=False)
    deck = import_pptx.to_deck(doc, "cmt-back", Path(d) / "x")
    got = deck["slides"][0].get("comments") or []
    check("가져오기 - 장 1 스레드 2개 · 장 2 없음", len(got) == 2 and not deck["slides"][1].get("comments"), got)
    if len(got) == 2:
        a, b = got
        el_ids = {e["id"]: e for e in deck["slides"][0]["elements"]}
        tgt = el_ids.get((a.get("anchor") or {}).get("el"))
        check("가져오기 - 요소에 단 댓글은 그 요소(같은 상자)로", tgt is not None and (tgt["x"], tgt["y"], tgt["w"], tgt["h"]) == (96, 120, 480, 80), (a.get("anchor"), tgt))
        check("가져오기 - 좌표 댓글", b.get("anchor") == {"x": 1000, "y": 600}, b.get("anchor"))
        src = DECK["slides"][0]["comments"]
        same = lambda t: {k: t.get(k) for k in ("author", "at", "text", "resolved")} | {"replies": [{k: r[k] for k in ("author", "at", "text")} for r in t.get("replies") or []]}  # noqa: E731
        check("가져오기 - 작성자 · 시각 · 글(한글 · 여러 줄 · 특수 문자) · 해결 · 답글 같음", [same(t) for t in got] == [same(t) for t in src], [same(t) for t in got])
        check("가져오기 - 공용 모델 꼴(id · author · at · text · anchor)", all(t["id"] and t["author"] and t["at"].endswith("Z") for t in got))
    # PowerPoint 가 다시 저장한 꼴 - 파트 이름 modernComment_100_0.xml · cId="0" · commentRel 없음이어도 관계로만 찾는다
    ren = Path(d) / "ren.pptx"
    with zipfile.ZipFile(out) as zi, zipfile.ZipFile(ren, "w", zipfile.ZIP_DEFLATED) as zo:
        old_nm = cm_parts[0]
        for it in zi.infolist():
            b = zi.read(it.filename)
            nm = "ppt/comments/modernComment_100_0.xml" if it.filename == old_nm else it.filename
            if it.filename == old_nm:
                b = b.replace(f'cId="{int(cid, 16)}"'.encode(), b'cId="0"')
            elif it.filename in ("[Content_Types].xml", "ppt/slides/_rels/slide1.xml.rels"):
                b = b.replace(old_nm.split("/")[-1].encode(), b"modernComment_100_0.xml")
            elif it.filename == "ppt/slides/slide1.xml":
                b = b.replace(b"creationId", b"creationIdX")
            zo.writestr(nm, b)
    doc_r = import_pptx.extract(ren, Path(d) / "z", images=False)
    got_r = import_pptx.to_deck(doc_r, "ren", Path(d) / "z")["slides"][0].get("comments") or []
    check("가져오기 - 파트 이름 _0 · cId 0 이어도 관계로 읽는다", [(t["author"], t["text"], len(t.get("replies") or [])) for t in got_r] == [(t["author"], t["text"], len(t.get("replies") or [])) for t in got], got_r)
    md = import_pptx.to_markdown(doc)
    check("가져오기 - 마크다운에 댓글 · 답글", "**댓글** (홍길동)" in md and "답글 (Kim Lee)" in md and "해결됨" in md)

    # 댓글이 없는 덱 - 댓글 파트 · creationId 를 넣지 않는다
    plain = copy.deepcopy(DECK)
    for s in plain["slides"]:
        s.pop("comments", None)
    out3 = Path(d) / "p.pptx"
    export_pptx.export(plain, out3)
    with zipfile.ZipFile(out3) as z3:
        nm = z3.namelist()
        check("댓글 없는 덱 - 댓글 · 작성자 파트 없음", not any("comment" in n.lower() or n == "ppt/authors.xml" for n in nm), nm)
        check("댓글 없는 덱 - creationId 없음 · 관계 없음", "creationId" not in z3.read("ppt/slides/slide1.xml").decode("utf-8") and "authors" not in z3.read("ppt/_rels/presentation.xml.rels").decode("utf-8"))
        with zipfile.ZipFile(out) as z1:
            check("댓글 없는 장(2)의 XML 은 댓글 있는 덱과 같다", z1.read("ppt/slides/slide2.xml") == z3.read("ppt/slides/slide2.xml"))
    check("빈 글 댓글만 있으면 아무것도 넣지 않는다", PC.has_comments({"slides": [{"comments": [{"text": "  "}]}]}) is False)

    # 옛 형식 - commentAuthors.xml + comment1.xml(p15 답글)
    from pptx import Presentation
    from pptx.opc.package import Part
    from pptx.opc.packuri import PackURI
    prs = Presentation()
    sld = prs.slides.add_slide(prs.slide_layouts[6])
    P = PC.NS_P
    auth = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:cmAuthorLst xmlns:p="{P}"><p:cmAuthor id="0" name="옛 작성자" initials="옛" lastIdx="2" clrIdx="0"/><p:cmAuthor id="1" name="Old Two" initials="OT" lastIdx="1" clrIdx="1"/></p:cmAuthorLst>'
    cml = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:cmLst xmlns:p="{P}" xmlns:p15="{PC.P15}">'
           '<p:cm authorId="0" dt="2020-01-02T03:04:05.678" idx="1"><p:pos x="576" y="1152"/><p:text>옛 댓글</p:text></p:cm>'
           '<p:cm authorId="1" dt="2020-01-02T04:00:00.000" idx="1"><p:pos x="576" y="1152"/><p:text>옛 답글</p:text>'
           '<p:extLst><p:ext uri="{C676402C-5697-4E1C-873F-D02D1690AC5C}"><p15:threadingInfo timeZoneBias="0"><p15:parentCm authorId="0" idx="1"/></p15:threadingInfo></p:ext></p:extLst></p:cm>'
           '</p:cmLst>')
    pa = Part(PackURI("/ppt/commentAuthors.xml"), "application/vnd.openxmlformats-officedocument.presentationml.commentAuthors+xml", prs.part.package, auth.encode("utf-8"))
    prs.part.relate_to(pa, PC.RT_LEGACY_AUTHORS)
    pc = Part(PackURI("/ppt/comments/comment1.xml"), "application/vnd.openxmlformats-officedocument.presentationml.comments+xml", prs.part.package, cml.encode("utf-8"))
    sld.part.relate_to(pc, PC.RT_LEGACY_COMMENTS)
    old = Path(d) / "old.pptx"
    prs.save(str(old))
    doc2 = import_pptx.extract(old, Path(d) / "y", images=False)
    th = import_pptx.to_deck(doc2, "old", Path(d) / "y")["slides"][0].get("comments") or []
    check("옛 형식 - 스레드 1 · 답글 1 · 작성자 · 시각", len(th) == 1 and th[0]["author"] == "옛 작성자" and th[0]["text"] == "옛 댓글" and th[0]["at"] == "2020-01-02T03:04:05.678Z"
          and [(r["author"], r["text"]) for r in th[0].get("replies") or []] == [("Old Two", "옛 답글")], th)
    check("옛 형식 - 자리(1/576 인치 → px)", th and th[0]["anchor"] == {"x": 96, "y": 192}, th and th[0].get("anchor"))

print(f"\n{'실패 ' + str(len(FAILS)) + '개: ' + ', '.join(FAILS) if FAILS else '모두 통과'}")
sys.exit(1 if FAILS else 0)
