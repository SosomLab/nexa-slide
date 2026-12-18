# -*- coding: utf-8 -*-
"""페이지 댓글 ↔ DOCX 시험 - export_docx 의 comments.xml · commentsExtended.xml · commentsIds.xml · commentsExtensible.xml · people.xml · 본문 범위 표시와
import_docx 왕복 · page_doc 검사. 시각은 시간대를 넣어(tz) 이 기기 시간대에 기대지 않는다.
    python studio/tests/comments_docx_test.py
Word 로 실제로 열어 보는 확인은 따로(Office 가 있을 때 - 댓글 창에 스레드 · 답글 · 해결이 보이고 복구 경고가 없는지)."""
import copy
import datetime as dt
import io
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_docx as X  # noqa: E402
import import_docx as I  # noqa: E402
import page_doc as P  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
W15 = "{http://schemas.microsoft.com/office/word/2012/wordml}"
fails, n = [], 0


def check(name, ok, got=None):
    global n
    n += 1
    if not ok:
        fails.append(name)
        print(f"FAIL {name}" + (f" - {got!r}" if got is not None else ""))


def th(i, text, author="홍길동", at="2026-12-18T05:06:07.123Z", **kw):
    return {"id": i, "author": author, "at": at, "text": text, **kw}


doc = P.normalize({"id": "cd", "title": "댓글 시험", "kind": "page",
                   "page": {"size": "A4", "header": {"blocks": [{"id": "hd", "type": "p", "runs": [{"t": "머리말", "cm": "c1"}]}]}},
                   "blocks": [
                       {"id": "p1", "type": "p", "runs": [{"t": "가"}, {"t": "나", "cm": "c1"}, {"t": "다", "cm": "c1 c2"}, {"t": "라", "cm": "c2"}, {"t": "마바", "cm": "c3"}]},
                       {"id": "p2", "type": "p", "runs": [{"t": "사아", "cm": "c3"}, {"t": "자"}, {"t": "링크", "link": "https://example.com", "cm": "c5"}]},
                       {"id": "t1", "type": "table", "cols": [50, 50], "rows": [{"id": "r1", "cells": [
                           {"id": "k1", "blocks": [{"id": "q1", "type": "p", "runs": [{"t": "칸 "}, {"t": "글", "cm": "c4"}]}]},
                           {"id": "k2", "blocks": [{"id": "q2", "type": "p", "runs": [{"t": "옆 칸"}]}]}]}]},
                       {"id": "p3", "type": "p", "runs": [{"t": "끝 문단"}]},
                   ],
                   "comments": [
                       th("c1", "첫 댓글 & <꺾쇠> \"따옴표\""),
                       th("c2", "겹친 댓글", author="Kim Min"),
                       th("c3", "두 문단에 걸친 댓글\n둘째 줄"),
                       th("c4", "표 칸 안"),
                       th("c5", "해결된 질문", resolved=True, replies=[th("r1", "답 하나", author="이영희"), th("r2", "답 둘")]),
                       th("c6", "위치 없음(글을 다 지움)", anchor={"cm": "c6", "block": "p2", "quote": "지운 글"}),
                   ]})
check("문서 형식(댓글 포함)", P.validate(doc) is None, P.validate(doc))
KST, EST = dt.timezone(dt.timedelta(hours=9)), dt.timezone(dt.timedelta(hours=-5))
data = X.build(doc, tz=KST)
z = zipfile.ZipFile(io.BytesIO(data))
names = z.namelist()
for part in ("word/comments.xml", "word/commentsExtended.xml", "word/commentsIds.xml", "word/commentsExtensible.xml", "word/people.xml"):
    check(f"파트 {part}", part in names)
xml = {k: z.read(k).decode("utf-8") for k in names if k.endswith(".xml") or k.endswith(".rels")}
for k, v in xml.items():
    try:
        ET.fromstring(v.encode("utf-8"))
    except ET.ParseError as e:
        check(f"XML 형식 {k}", False, str(e))
rels = xml["word/_rels/document.xml.rels"]
check("관계 comments", 'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"' in rels)
check("관계 commentsExtended", 'Type="http://schemas.microsoft.com/office/2011/relationships/commentsExtended" Target="commentsExtended.xml"' in rels)
check("관계 people", 'Type="http://schemas.microsoft.com/office/2011/relationships/people" Target="people.xml"' in rels)
ct = xml["[Content_Types].xml"]
check("콘텐츠 타입 comments", '<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>' in ct)
check("콘텐츠 타입 commentsExtended", '<Override PartName="/word/commentsExtended.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.commentsExtended+xml"/>' in ct)
check("관계 commentsIds", 'Type="http://schemas.microsoft.com/office/2016/09/relationships/commentsIds" Target="commentsIds.xml"' in rels)
check("관계 commentsExtensible", 'Type="http://schemas.microsoft.com/office/2018/08/relationships/commentsExtensible" Target="commentsExtensible.xml"' in rels)
check("콘텐츠 타입 commentsIds", '<Override PartName="/word/commentsIds.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.commentsIds+xml"/>' in ct)
check("콘텐츠 타입 commentsExtensible", '<Override PartName="/word/commentsExtensible.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.commentsExtensible+xml"/>' in ct)
check("콘텐츠 타입 people", '<Override PartName="/word/people.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.people+xml"/>' in ct)

# 본문 범위 - Word id 0..7(스레드 6 + 답글 2) 마다 Start · End · 참조가 정확히 하나씩
body = xml["word/document.xml"]
starts, ends, refs = (re.findall(p, body) for p in (r'<w:commentRangeStart w:id="(\d+)"/>', r'<w:commentRangeEnd w:id="(\d+)"/>', r'<w:commentReference w:id="(\d+)"/>'))
want = [str(i) for i in range(8)]
check("RangeStart 하나씩", sorted(starts, key=int) == want, starts)
check("RangeEnd 하나씩", sorted(ends, key=int) == want, ends)
check("참조 하나씩", sorted(refs, key=int) == want, refs)
check("참조 run = CommentReference 스타일", body.count('<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:commentReference') == 8)
for i in want:  # 각 id 의 Start 가 End 앞
    check(f"id {i} Start < End", body.index(f'<w:commentRangeStart w:id="{i}"/>') < body.index(f'<w:commentRangeEnd w:id="{i}"/>'))
check("머리말에는 범위 없음", "comment" not in xml.get("word/header1.xml", ""))
check("링크 밖에 범위(hyperlink 안에 넣지 않는다)", re.search(r"<w:hyperlink[^>]*>(?:(?!</w:hyperlink>).)*commentRange", body) is None)
# 답글(5 · 6)은 스레드(4)와 같은 범위 - 셋이 같은 자리에서 시작
s4 = body.index('<w:commentRangeStart w:id="4"/>')
check("답글은 스레드와 같은 범위(나란히 시작)", body[s4:s4 + 120].count("commentRangeStart") == 3)
# 겹침 - 0(c1)이 1(c2)보다 먼저 열리고 먼저 닫힌다
check("겹친 범위 순서", body.index('w:commentRangeStart w:id="0"') < body.index('w:commentRangeStart w:id="1"') < body.index('w:commentRangeEnd w:id="0"') < body.index('w:commentRangeEnd w:id="1"'))
# 위치 없음(c6 = id 7)은 p2 문단 머리에 점 범위
p2 = re.search(r'<w:p>(?:(?!</w:p>).)*?사아', body).group(0)
check("위치 없음 → 달 때 문단 머리 점 범위", '<w:commentRangeStart w:id="7"/><w:commentRangeEnd w:id="7"/>' in p2, p2[:200])

# comments.xml
cx = ET.fromstring(xml["word/comments.xml"].encode("utf-8"))
cs = cx.findall(W + "comment")
check("w:comment 8개", len(cs) == 8, len(cs))
check("작성자 · w:date = 지역 시각 + Z(Word 꼴 · KST) · 머리글자", (cs[0].get(W + "author"), cs[0].get(W + "date"), cs[0].get(W + "initials")) == ("홍길동", "2026-12-18T14:06:07Z", "홍"), (cs[0].get(W + "author"), cs[0].get(W + "date"), cs[0].get(W + "initials")))
check("영문 이름 머리글자", cs[1].get(W + "initials") == "KM", cs[1].get(W + "initials"))
check("특수 문자 글", "".join(t.text or "" for t in cs[0].iter(W + "t")) == '첫 댓글 & <꺾쇠> "따옴표"')
check("여러 줄 = 문단 여럿", len(cs[2].findall(W + "p")) == 2)
check("첫 문단에 annotationRef", cs[0].find(f"{W}p/{W}r/{W}annotationRef") is not None)
pids = [p.get(W14 + "paraId") for c in cs for p in c.findall(W + "p")]
check("paraId 하나뿐 · 8자리 16진 · 80000000 미만", len(set(pids)) == len(pids) and all(re.fullmatch(r"[0-9A-F]{8}", p) and int(p, 16) < 0x80000000 for p in pids), pids)
ex = ET.fromstring(xml["word/commentsExtended.xml"].encode("utf-8")).findall(W15 + "commentEx")
last = [c.findall(W + "p")[-1].get(W14 + "paraId") for c in cs]
check("commentEx 8개 · paraId = 댓글 마지막 문단", [e.get(W15 + "paraId") for e in ex] == last)
check("답글 paraIdParent = 스레드", ex[5].get(W15 + "paraIdParent") == last[4] and ex[6].get(W15 + "paraIdParent") == last[4] and ex[4].get(W15 + "paraIdParent") is None)
check("해결 = done 1(스레드와 그 답글 - Word 꼴)", [e.get(W15 + "done") for e in ex] == ["0", "0", "0", "0", "1", "1", "1", "0"])
W16CID, W16CEX = "{http://schemas.microsoft.com/office/word/2016/wordml/cid}", "{http://schemas.microsoft.com/office/word/2018/wordml/cex}"
cid = ET.fromstring(xml["word/commentsIds.xml"].encode("utf-8")).findall(W16CID + "commentId")
check("commentsIds - paraId = 마지막 문단 · durableId 같음", [(e.get(W16CID + "paraId"), e.get(W16CID + "durableId")) for e in cid] == [(p, p) for p in last])
cex = ET.fromstring(xml["word/commentsExtensible.xml"].encode("utf-8")).findall(W16CEX + "commentExtensible")
check("commentsExtensible - dateUtc = 정확한 UTC", [(e.get(W16CEX + "durableId"), e.get(W16CEX + "dateUtc")) for e in cex] == [(p, "2026-12-18T05:06:07Z") for p in last])
check("w:date 시간대 - 이 기기 시간대가 아닌 EST", ET.fromstring(zipfile.ZipFile(io.BytesIO(X.build(doc, tz=EST))).read("word/comments.xml")).find(W + "comment").get(W + "date") == "2026-12-18T00:06:07Z")
people = ET.fromstring(xml["word/people.xml"].encode("utf-8")).findall(W15 + "person")
check("people - 작성자마다 하나", [p.get(W15 + "author") for p in people] == ["홍길동", "Kim Min", "이영희"])
check("people presenceInfo None", all(p.find(W15 + "presenceInfo").get(W15 + "providerId") == "None" for p in people))
st = xml["word/styles.xml"]
check("스타일 CommentReference · CommentText", 'w:styleId="CommentReference"' in st and 'w:styleId="CommentText"' in st)

# 왕복 - 내보내고 다시 읽으면 스레드 · 답글 · 해결 · 걸친 글이 같다
back, _, warn = I.read(data, tz=EST)  # dateUtc 가 있으면 w:date(지역 시각)와 tz 는 쓰지 않는다
check("다시 읽은 문서 형식", P.validate(back) is None, P.validate(back))
bc = back.get("comments") or []
check("스레드 6개", len(bc) == 6, len(bc))


def covered(d, tid):
    out = []
    for path, b in P.walk(d):
        if path and path[0] in ("header", "footer"):
            continue
        for r in b.get("runs") or [] if isinstance(b.get("runs"), list) else []:
            if tid in (r.get("cm") or "").split():
                out.append(r["t"])
    return "".join(out)


if len(bc) == 6:
    for a, b in zip(doc["comments"], bc):
        check(f"왕복 글 {a['id']}", (b["text"], b["author"]) == (a["text"], a["author"]), (b["text"], b["author"]))
        check(f"왕복 시각 {a['id']}", b["at"] == "2026-12-18T05:06:07Z", b["at"])
        check(f"왕복 해결 {a['id']}", bool(b.get("resolved")) == bool(a.get("resolved")))
        check(f"왕복 답글 {a['id']}", [(r["text"], r["author"]) for r in b.get("replies") or []] == [(r["text"], r["author"]) for r in a.get("replies") or []])
        check(f"왕복 걸친 글 {a['id']}", covered(back, b["id"]) == covered(doc, a["id"]), (covered(back, b["id"]), covered(doc, a["id"])))
        check(f"왕복 anchor.cm {a['id']}", (b.get("anchor") or {}).get("cm") == b["id"])
    check("위치 없음은 다시 읽어도 표지 없음 · 문단 자리는 남는다", covered(back, bc[5]["id"]) == "" and (bc[5].get("anchor") or {}).get("block"), bc[5].get("anchor"))
    check("겹침 표지 'cm1 cm2'", any(r.get("cm") == "cm1 cm2" for r in back["blocks"][0]["runs"]), back["blocks"][0]["runs"])
    check("anchor.quote = 걸친 글", (bc[2].get("anchor") or {}).get("quote") == "마바사아", bc[2].get("anchor"))
    check("머리말 표지는 옮기지 않는다", not any(r.get("cm") for b in back["page"]["header"]["blocks"] for r in b.get("runs") or []))
    # 두 번째 왕복 - 같은 꼴이 유지된다(문서 → docx → 문서 → docx → 문서)
    again, _, _ = I.read(X.build(back))
    check("두 번째 왕복 같음", [(t["text"], t.get("resolved"), len(t.get("replies") or []), covered(again, t["id"])) for t in again["comments"]]
          == [(t["text"], t.get("resolved"), len(t.get("replies") or []), covered(back, t["id"])) for t in bc])

# 댓글 없는 문서 - 파트 · 관계 · 콘텐츠 타입이 없고, comments: [] 도 키가 없는 것과 같은 출력(파트 이름 순서 · 바이트)
plain = {k: v for k, v in doc.items() if k != "comments"}
plain = P.normalize({**plain, "blocks": [{"id": "x1", "type": "p", "runs": [{"t": "댓글 없음"}]}], "page": {"size": "A4"}})


def parts(b):
    zz = zipfile.ZipFile(io.BytesIO(b))
    return [(i.filename, zz.read(i)) for i in zz.infolist()]


pp = parts(X.build(plain))
check("댓글 없는 문서 - 댓글 파트 없음", not any("comment" in nm or "people" in nm for nm, _ in pp))
check("댓글 없는 문서 - 콘텐츠 타입 · 관계 · 스타일에 댓글 없음", all(b"omment" not in data_ for nm, data_ in pp if nm in ("[Content_Types].xml", "word/_rels/document.xml.rels", "word/styles.xml")))
check("comments: [] = 키 없음(같은 파트 · 같은 바이트)", parts(X.build({**plain, "comments": []})) == pp)
check("스레드 없는 표지(cm)는 무시 - 파트 없음", parts(X.build(P.normalize({**plain, "blocks": [{"id": "x1", "type": "p", "runs": [{"t": "댓글 없음", "cm": "zz"}]}]}))) == pp)
check("Word 가 만든 댓글 없는 문서 읽기 - comments 키 없음", "comments" not in I.read(X.build(plain))[0])

# page_doc 검사 · 정규화
check("cm 정규화 - 정렬 · 중복 제거", P.norm_runs([{"t": "a", "cm": "c7 c1 c7"}, {"t": "b", "cm": "c1 c7"}]) == [{"t": "ab", "cm": "c1 c7"}])
check("cm 빈 글은 뺀다", P.norm_runs([{"t": "a", "cm": " "}]) == [{"t": "a"}])
bad = copy.deepcopy(doc)
bad["blocks"][0]["runs"][1]["cm"] = "c1,c2"
check("cm 형식 검사", P.validate(bad) is not None and "cm" in P.validate(bad), P.validate(bad))
for label, cs_ in (("목록 아님", {"x": 1}), ("id 없음", [{"text": "a"}]), ("글 아님", [{"id": "c1", "text": 3}]), ("id 중복", [th("c1", "a"), th("c1", "b")]),
                   ("답글 목록 아님", [th("c1", "a", replies={})]), ("답글 id 중복", [th("c1", "a", replies=[th("c1", "b")])]), ("anchor 객체 아님", [th("c1", "a", anchor="x")])):
    d2 = copy.deepcopy(doc)
    d2["comments"] = cs_
    check(f"comments 검사 - {label}", P.validate(d2) is not None, P.validate(d2))
check("cm_ids - 본문 · 칸(머리말 제외)", P.cm_ids(doc) == {"c1", "c2", "c3", "c4", "c5"}, P.cm_ids(doc))



def rezip(b, fn, drop=()):
    """docx 의 파트를 고쳐 다시 묶는다 - fn(이름, 글) → 글. drop = 뺄 파트."""
    src, out = zipfile.ZipFile(io.BytesIO(b)), io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zz:
        for i in src.infolist():
            if i.filename not in drop:
                zz.writestr(i.filename, fn(i.filename, src.read(i).decode("utf-8")))
    return out.getvalue()


# 시각 - dateUtc 가 없으면(Word 2016 전 · 다른 프로그램) w:date 를 지역 시각으로 읽어 UTC 로
no_cex = rezip(data, lambda nm, s: s.replace('Target="commentsExtensible.xml"', 'Target="none.xml"'), drop=("word/commentsExtensible.xml",))
check("dateUtc 없음 · KST 로 읽기 → UTC", I.read(no_cex, tz=KST)[0]["comments"][0]["at"] == "2026-12-18T05:06:07Z", I.read(no_cex, tz=KST)[0]["comments"][0]["at"])
check("dateUtc 없음 · EST 로 읽기 → 다른 UTC(시간대를 쓴다)", I.read(no_cex, tz=EST)[0]["comments"][0]["at"] == "2026-12-18T19:06:07Z", I.read(no_cex, tz=EST)[0]["comments"][0]["at"])

# 글 상자 안 댓글 - Word 가 버리므로 글 상자 안에는 범위를 만들지 않고 그 글 상자가 매인 문단 머리의 점 범위로(다시 읽으면 그 문단의 위치 없는 댓글)
bx = P.normalize({"id": "bx", "title": "글 상자", "kind": "page", "page": {"size": "A4"},
                  "blocks": [{"id": "a1", "type": "p", "runs": [{"t": "매인 문단"}]}, {"id": "a2", "type": "p", "runs": [{"t": "둘째", "cm": "k2"}]}],
                  "objects": [{"id": "o1", "type": "shape", "shape": "rect", "anchor": "a1", "rel": "para", "x": 10, "y": 0, "w": 40, "h": 20,
                               "blocks": [{"id": "ob", "type": "p", "runs": [{"t": "상자 "}, {"t": "글", "cm": "k1"}]}]}],
                  "comments": [th("k1", "글 상자 안"), th("k2", "본문")]})
check("글 상자 문서 형식", P.validate(bx) is None, P.validate(bx))
bxd = zipfile.ZipFile(io.BytesIO(X.build(bx, tz=KST))).read("word/document.xml").decode("utf-8")
txbx = re.search(r"<w:txbxContent>.*?</w:txbxContent>", bxd).group(0)
check("글 상자 안에는 범위 · 참조 없음", "comment" not in txbx, txbx[:200])
p1 = bxd[bxd.index("</w:drawing>"):bxd.index("매인 문단")]  # 매인 문단의 글 상자(도형 run) 뒤 ~ 그 문단의 글 앞
check("글 상자 댓글 → 매인 문단 머리 점 범위", '<w:commentRangeStart w:id="0"/><w:commentRangeEnd w:id="0"/>' in p1, p1[:300])
check("본문 댓글은 그대로 범위", re.search(r'<w:commentRangeStart w:id="1"/><w:r><w:t xml:space="preserve">둘째</w:t></w:r><w:commentRangeEnd w:id="1"/>', bxd) is not None)
bb = I.read(X.build(bx, tz=KST))[0]
check("다시 읽으면 매인 문단의 위치 없는 댓글", [(t["text"], (t.get("anchor") or {}).get("block") == bb["blocks"][0]["id"]) for t in bb["comments"]][0] == ("글 상자 안", True), bb["comments"])

# 문단 밖(표 · 행 층위)의 범위 표시 - Word 는 </w:tc> 와 </w:tr> 사이에 Start 를 쓰기도 한다(D_word_edited) → 다음 글 자리부터
tb = P.normalize({"id": "tb", "title": "표 밖", "kind": "page", "page": {"size": "A4"},
                  "blocks": [{"id": "t1", "type": "table", "cols": [100], "rows": [{"id": "r1", "cells": [{"id": "k1", "blocks": [{"id": "q1", "type": "p", "runs": [{"t": "칸글"}]}]}]}]},
                             {"id": "z1", "type": "p", "runs": [{"t": "해", "cm": "w1"}, {"t": "결 뒤"}]},
                             {"id": "z2", "type": "p", "runs": [{"t": "끝", "cm": "w2"}]}],
                  "comments": [th("w1", "행 층위에서 시작"), th("w2", "본문 층위 끝")]})


def move_marks(nm, s):
    if nm != "word/document.xml":
        return s
    s = s.replace('<w:commentRangeStart w:id="0"/>', "").replace("</w:tc></w:tr>", '</w:tc><w:commentRangeStart w:id="0"/></w:tr>')  # 행 층위로 옮김
    e = '<w:commentRangeEnd w:id="1"/>'
    s = s.replace(e, "")
    return s.replace("</w:p><w:sectPr>", "</w:p>" + e + "<w:sectPr>")  # 본문 층위(문단 사이)로 옮김


tbd = rezip(X.build(tb, tz=KST), move_marks)
tbx = zipfile.ZipFile(io.BytesIO(tbd)).read("word/document.xml").decode("utf-8")
check("옮긴 XML - 행 층위 Start · 본문 층위 End 가 있다", '</w:tc><w:commentRangeStart w:id="0"/></w:tr>' in tbx and '</w:p><w:commentRangeEnd w:id="1"/><w:sectPr>' in tbx)
tr_ = I.read(tbd, tz=KST)[0]
check("행 층위 Start → 표 뒤 첫 글부터 cm 표지", covered(tr_, "cm1") == "해", covered(tr_, "cm1"))
check("행 층위 Start → quote", (tr_["comments"][0].get("anchor") or {}).get("quote") == "해", tr_["comments"][0].get("anchor"))
check("칸 글에는 표지 없음", covered(tr_, "cm1") and not any(r.get("cm") for r in tr_["blocks"][0]["rows"][0]["cells"][0]["blocks"][0]["runs"]))
check("본문 층위 End → 앞 글까지", covered(tr_, "cm2") == "끝", covered(tr_, "cm2"))

print(f"\n{'전부 통과' if not fails else f'실패 {len(fails)}'} ({n}개)")
sys.exit(1 if fails else 0)
