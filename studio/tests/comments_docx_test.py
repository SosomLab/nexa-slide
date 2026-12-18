# -*- coding: utf-8 -*-
"""페이지 댓글 ↔ DOCX 시험 - export_docx 의 comments.xml · commentsExtended.xml · people.xml · 본문 범위 표시와 import_docx 왕복 · page_doc 검사.
    python studio/tests/comments_docx_test.py
Word 로 실제로 열어 보는 확인은 따로(Office 가 있을 때 - 댓글 창에 스레드 · 답글 · 해결이 보이고 복구 경고가 없는지)."""
import copy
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
data = X.build(doc)
z = zipfile.ZipFile(io.BytesIO(data))
names = z.namelist()
for part in ("word/comments.xml", "word/commentsExtended.xml", "word/people.xml"):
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
check("작성자 · 시각(UTC 초까지 Z) · 머리글자", (cs[0].get(W + "author"), cs[0].get(W + "date"), cs[0].get(W + "initials")) == ("홍길동", "2026-12-18T05:06:07Z", "홍"), (cs[0].get(W + "author"), cs[0].get(W + "date"), cs[0].get(W + "initials")))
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
check("해결 = done 1(스레드만)", [e.get(W15 + "done") for e in ex] == ["0", "0", "0", "0", "1", "0", "0", "0"])
people = ET.fromstring(xml["word/people.xml"].encode("utf-8")).findall(W15 + "person")
check("people - 작성자마다 하나", [p.get(W15 + "author") for p in people] == ["홍길동", "Kim Min", "이영희"])
check("people presenceInfo None", all(p.find(W15 + "presenceInfo").get(W15 + "providerId") == "None" for p in people))
st = xml["word/styles.xml"]
check("스타일 CommentReference · CommentText", 'w:styleId="CommentReference"' in st and 'w:styleId="CommentText"' in st)

# 왕복 - 내보내고 다시 읽으면 스레드 · 답글 · 해결 · 걸친 글이 같다
back, _, warn = I.read(data)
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

print(f"\n{'전부 통과' if not fails else f'실패 {len(fails)}'} ({n}개)")
sys.exit(1 if fails else 0)
