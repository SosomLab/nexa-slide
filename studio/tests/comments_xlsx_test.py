# -*- coding: utf-8 -*-
"""시트 셀 댓글(cm) ↔ XLSX 스레드 댓글 왕복 시험(xlsx_comments.py · export_xlsx · sheet_import).
스레드 2개 · 답글 · 해결 · 한글 · 작성자 2명 · 메모만 있는 칸은 메모 그대로 → 내보내고 다시 읽어 같은지, zip 파트 · 관계 · 콘텐츠 타입 · 자리표 작성자,
같은 문서를 두 번 내보내면 같은 파트, 댓글 없는 문서는 후처리가 아무것도 바꾸지 않는지. Excel 은 띄우지 않는다(가져오기는 import_xlsx 만)."""
import copy
import os
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tmpfiles  # noqa: E402
TMP = tmpfiles.process_dir("cmt-xlsx")  # 시험이 끝나면 지운다
(TMP / "nexa-slide.json").write_text("{}", encoding="utf-8")
os.environ["NEXA_SLIDE_WORKSPACE"] = str(TMP)
import export_xlsx  # noqa: E402
import sheet_import  # noqa: E402
import xlsx_comments  # noqa: E402

FAILS = []


def check(name, ok, got=None):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got}"))
    if not ok:
        FAILS.append(name)


T1 = {"id": "c1a2b3c4d5", "author": "김철수", "at": "2026-12-18T05:01:02.345Z", "text": "이 값 맞나요?\n둘째 줄",
      "replies": [{"id": "r1", "author": "Lee", "at": "2026-12-18T06:00:00.000Z", "text": "네, 확인했습니다 <&>"}]}
T2 = {"id": "c9", "author": "Lee", "at": "2026-12-18T07:00:00.000Z", "text": "해결된 댓글", "resolved": True}
DOC = {"id": "cmtdoc", "kind": "sheet", "title": "댓글", "slides": [], "sheets": [
    {"id": "t01", "name": "데이터", "cells": {"A1": "제목", "B3": {"v": 10, "cm": T1}, "C2": {"v": "메모 칸", "note": "그냥 메모"}}},
    {"id": "t02", "name": "둘째", "cells": {"A1": 1, "D4": {"cm": T2}}},
]}


def export(doc, name):
    out = TMP / name
    export_xlsx.export(copy.deepcopy(doc), out, macros=False)
    return out


out = export(DOC, "c.xlsx")
z = zipfile.ZipFile(out)
names = set(z.namelist())
tcs = sorted(n for n in names if n.startswith("xl/threadedComments/"))
check("스레드 파트 - 탭마다 하나", tcs == ["xl/threadedComments/threadedComment1.xml", "xl/threadedComments/threadedComment2.xml"], tcs)
check("사람 파트", "xl/persons/person.xml" in names)
ct = z.read("[Content_Types].xml").decode()
check("콘텐츠 타입 - 스레드 · 사람", ct.count(xlsx_comments.CT_TC) == 2 and 'PartName="/xl/persons/person.xml" ContentType="application/vnd.ms-excel.person+xml"' in ct)
wr = z.read("xl/_rels/workbook.xml.rels").decode()
check("통합 문서 관계 - person", xlsx_comments.REL_PERSON in wr and 'Target="persons/person.xml"' in wr)
ids = re.findall(r'Id="(rId\d+)"', wr)
check("통합 문서 관계 - rId 겹치지 않음", len(ids) == len(set(ids)), ids)
for n in (1, 2):
    sr = z.read(f"xl/worksheets/_rels/sheet{n}.xml.rels").decode()
    check(f"sheet{n} 관계 - threadedComment · 옛 comments 둘 다", xlsx_comments.REL_TC in sr and f"../threadedComments/threadedComment{n}.xml" in sr and "/comments" in sr, sr)
tc1 = z.read("xl/threadedComments/threadedComment1.xml").decode()
gid = xlsx_comments.thread_guid("cmtdoc", "t01", T1)
check("스레드 - ref · id(GUID) · 답글 parentId", f'ref="B3"' in tc1 and f'id="{gid}"' in tc1 and f'parentId="{gid}"' in tc1 and tc1.count("<threadedComment ") == 2, tc1[:400])
check("스레드 - dT 꼴 · 이스케이프 · 한글", 'dT="2026-12-18T05:01:02.34"' in tc1 and "&lt;&amp;&gt;" in tc1 and "이 값 맞나요?" in tc1)
tc2 = z.read("xl/threadedComments/threadedComment2.xml").decode()
check("해결 = done=\"1\"", 'done="1"' in tc2 and 'done="1"' not in tc1)
pp = z.read("xl/persons/person.xml").decode()
check("사람 2명 · providerId None", pp.count("<person ") == 2 and 'displayName="김철수"' in pp and 'displayName="Lee"' in pp and 'providerId="None"' in pp, pp)
cms = [n for n in names if re.fullmatch(r"xl/comments\d+\.xml", n)]
legacy = "".join(z.read(n).decode() for n in cms)
check("자리표 - 작성자 tc={스레드 GUID}", f"<author>tc={gid}</author>" in legacy, legacy[:300])
check("자리표 - [Threaded comment] 글 · 메모는 그대로", "[Threaded comment]" in legacy and "그냥 메모" in legacy)
z.close()

# 다시 읽기
tabs, warns, _ = sheet_import.import_xlsx(str(out))
c = {t["name"]: t["cells"] for t in tabs}
b3 = c["데이터"].get("B3")
check("가져오기 - 값 · 댓글", isinstance(b3, dict) and b3.get("v") == 10 and isinstance(b3.get("cm"), dict) and "note" not in b3, b3)
cm = b3["cm"]
check("가져오기 - 첫 글 · 작성자 · 시각", cm["text"] == T1["text"] and cm["author"] == "김철수" and cm["at"][:19] == T1["at"][:19], cm)
check("가져오기 - 답글", len(cm.get("replies") or []) == 1 and cm["replies"][0]["text"] == "네, 확인했습니다 <&>" and cm["replies"][0]["author"] == "Lee", cm.get("replies"))
check("가져오기 - 해결", c["둘째"]["D4"]["cm"].get("resolved") is True and "resolved" not in cm)
check("가져오기 - 메모만 있는 칸은 메모", c["데이터"]["C2"].get("note") == "그냥 메모" and "cm" not in c["데이터"]["C2"], c["데이터"]["C2"])
check("가져오기 - 자리표는 메모가 아니다", all("note" not in v for k, v in c["데이터"].items() if isinstance(v, dict) and k != "C2") and "note" not in c["둘째"]["D4"])

# 다시 내보내기 - 같은 문서 = 같은 파트(GUID 가 정해진다)
out2 = export(DOC, "c2.xlsx")
with zipfile.ZipFile(out) as a, zipfile.ZipFile(out2) as b:
    same = all(a.read(n) == b.read(n) for n in a.namelist() if n.startswith(("xl/threadedComments/", "xl/persons/")) or re.fullmatch(r"xl/comments\d+\.xml", n))
check("두 번 내보내기 - 스레드 · 사람 · 자리표 같음", same)

# 가져온 문서를 다시 내보내고 읽어도 같은 글
doc2 = {"id": "back", "kind": "sheet", "title": "x", "slides": [], "sheets": [{"id": f"t{i}", "name": t["name"], "cells": t["cells"]} for i, t in enumerate(tabs)]}
tabs3, _, _ = sheet_import.import_xlsx(str(export(doc2, "c3.xlsx")))
strip = lambda x: {k: v for k, v in x.items() if k not in ("id",)}  # noqa: E731
c3 = {t["name"]: t["cells"] for t in tabs3}
a1, a3 = c["데이터"]["B3"]["cm"], c3["데이터"]["B3"]["cm"]
check("두 번 왕복 - 같은 스레드", strip(a1) | {"replies": [strip(r) for r in a1["replies"]]} == strip(a3) | {"replies": [strip(r) for r in a3["replies"]]}, (a1, a3))

# 댓글 없는 문서 - 후처리가 아무것도 하지 않는다
plain = copy.deepcopy(DOC)
for t in plain["sheets"]:
    for k, v in list(t["cells"].items()):
        if isinstance(v, dict) and "cm" in v:
            v.pop("cm")
p = export(plain, "p.xlsx")
with zipfile.ZipFile(p) as zp:
    nm = zp.namelist()
    check("댓글 없는 문서 - 스레드 · 사람 파트 없음", not any(n.startswith(("xl/threadedComments", "xl/persons")) for n in nm) and "threadedcomments" not in zp.read("[Content_Types].xml").decode())
before = p.read_bytes()
xlsx_comments.fx(p, [], "x")
check("댓글 없는 문서 - fx 가 파일을 건드리지 않는다", p.read_bytes() == before)
# 한 칸에 메모와 댓글 - 메모를 버리지 않고 스레드의 답글(작성자 "메모")로 접는다(가져오기 · 내보내기 · 병합 같은 규칙)
both = {"id": "both", "kind": "sheet", "title": "둘", "slides": [], "sheets": [{"id": "t01", "name": "탭", "cells": {"B2": {"v": 1, "note": "칸 메모", "cm": T2}}}]}
tb, _, _ = sheet_import.import_xlsx(str(export(both, "both.xlsx")))
bc = tb[0]["cells"].get("B2")
nr = (bc.get("cm") or {}).get("replies") or [] if isinstance(bc, dict) else []
check("메모 + 댓글 내보내기 → 가져오기 - 메모는 답글(작성자 '메모')로 · note 없음", isinstance(bc, dict) and "note" not in bc and any(r.get("author") == "메모" and r.get("text") == "칸 메모" for r in nr), bc)
fc = xlsx_comments.fold_note({"v": 1, "note": " 칸 메모 ", "cm": {"id": "c1", "author": "갑", "at": "A", "text": "질문"}})
check("fold_note - 답글 id 는 글에서 · at 은 스레드 at · 두 번 접어도 하나", fc == {"v": 1, "cm": {"id": "c1", "author": "갑", "at": "A", "text": "질문", "replies": [{"id": xlsx_comments.note_id("칸 메모"), "author": "메모", "at": "A", "text": "칸 메모"}]}}
      and len(xlsx_comments.fold_note({**fc, "note": "칸 메모"})["cm"]["replies"]) == 1, fc)
check("fold_note - 메모만 있는 칸은 그대로", xlsx_comments.fold_note({"v": 1, "note": "x"}) == {"v": 1, "note": "x"})
check("자리표 판정",xlsx_comments.is_placeholder("tc={AB}", "x") and xlsx_comments.is_placeholder("", "[Threaded comment]\n…") and not xlsx_comments.is_placeholder("Kim", "메모"))

print(f"\n{'통과' if not FAILS else '실패'} - 실패 {len(FAILS)}")
sys.exit(1 if FAILS else 0)
