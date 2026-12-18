# -*- coding: utf-8 -*-
"""시트 셀 댓글(스레드 - 셀 키 cm, studio/sheetcmt.js) ↔ Excel 스레드 댓글(threaded comments) - export_xlsx · sheet_import 가 쓴다.

내보내기: XlsxWriter 는 스레드 댓글을 못 쓴다 → 셀마다 옛 메모(comments) 자리표를 write_comment 로 쓰고(작성자 = "tc={스레드 GUID}" -
  Excel 이 옛 메모와 스레드를 이 작성자 글로 잇는다 · 글 = Excel 이 남기는 "[Threaded comment] …" 안내 + 글 · 답글), 닫은 뒤 zip 을 고쳐(fx)
  xl/threadedComments/threadedCommentN.xml · xl/persons/person.xml · 시트/통합 문서 관계 · [Content_Types] 를 더한다.
  GUID 는 문서 · 탭 · 스레드/답글 id · 작성자 이름에서 정해진다(같은 문서를 다시 내보내면 같은 파일). 댓글이 없으면 아무것도 건드리지 않는다.
가져오기: read(z, sheet_part, rels) → {ref: 스레드} · is_placeholder(author, text) = 스레드의 옛 메모 자리표(note 로 넣지 않는다).
한 칸에 메모(note)와 댓글(cm)이 함께 오면(가져오기 · 내보내기 · 병합 - deckmerge.py · nexa-merge.js foldNote) fold_note 로 메모를 스레드의 답글로 접는다
  (답글 = {id: note_id(글), author: "메모", at: 스레드 at, text: 글} · id 는 글에서 정해져 어느 쪽이 접어도 같다) - 메모를 버리지 않는다.
"""
import datetime as dt
import re
import uuid
from xml.sax.saxutils import escape, quoteattr

NS_TC = "http://schemas.microsoft.com/office/spreadsheetml/2018/threadedcomments"
NS_X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_TC = "http://schemas.microsoft.com/office/2017/10/relationships/threadedComment"
REL_PERSON = "http://schemas.microsoft.com/office/2017/10/relationships/person"
CT_TC = "application/vnd.ms-excel.threadedcomments+xml"
CT_PERSON = "application/vnd.ms-excel.person+xml"
PERSON_PART = "xl/persons/person.xml"
_NS = uuid.UUID("6f1c3a52-9d3e-4c35-9b1e-7d2a0c5e8b41")  # 이 제품의 GUID 이름 공간(값은 아무것이나 - 바뀌지만 않으면 된다)
LEARN = ("[Threaded comment]\n\nYour version of Excel allows you to read this threaded comment; however, any edits to it will get removed "
         "if the file is opened in a newer version of Excel. Learn more: https://go.microsoft.com/fwlink/?linkid=870924\n\n")


def guid(*parts):
    """정해진 GUID "{XXXXXXXX-…}"(대문자 - Excel 이 쓰는 꼴)"""
    return "{" + str(uuid.uuid5(_NS, "\n".join(str(p) for p in parts))).upper() + "}"


def note_id(note):
    """메모 글 → 답글 id(FNV-1a 32비트 · 코드 포인트마다 - nexa-merge.js noteId 와 같은 값)"""
    h = 0x811C9DC5
    for ch in str(note):
        h = ((h ^ ord(ch)) * 0x01000193) & 0xFFFFFFFF
    return f"note-{h:08x}"


def fold_note(c):
    """셀 dict c 에 스레드(cm)와 메모(note)가 함께 있으면 메모를 답글로 접고 note 를 지운다(c 를 고쳐 돌려준다). 같은 id 답글이 이미 있으면 다시 넣지 않는다."""
    if not isinstance(c, dict) or not isinstance(c.get("cm"), dict) or "note" not in c:
        return c
    note = str(c.pop("note") or "").strip()
    if note:
        cm, rid = dict(c["cm"]), note_id(note)
        reps = [r for r in cm.get("replies") or [] if isinstance(r, dict)]
        if not any(r.get("id") == rid for r in reps):
            cm["replies"] = list(cm.get("replies") or []) + [{"id": rid, "author": "메모", "at": str(cm.get("at") or ""), "text": note}]
        c["cm"] = cm
    return c


def thread_of(cm):
    """셀 cm → 내보낼 스레드(글이 있는 dict) | None"""
    return cm if isinstance(cm, dict) and str(cm.get("text") or "").strip() else None


def thread_guid(doc_key, sheet_id, cm):
    return guid("thread", doc_key, sheet_id, cm.get("id") or "")


def legacy_text(cm):
    """옛 메모 자리표 글 - Excel 이 스레드 댓글을 저장할 때 남기는 꼴(댓글을 모르는 Excel 은 이 글을 읽기 전용으로 보인다)"""
    s = LEARN + "Comment:\n    " + str(cm.get("text") or "")
    for r in cm.get("replies") or []:
        if isinstance(r, dict) and str(r.get("text") or "").strip():
            s += "\nReply:\n    " + str(r["text"])
    return s


def is_placeholder(author, text):
    """옛 메모가 스레드 댓글의 자리표인가(가져올 때 note 로 넣지 않는다)"""
    return str(author or "").startswith("tc=") or str(text or "").lstrip().startswith("[Threaded comment]")


def _dt(at):
    """ISO 시각(UTC) → Excel dT "YYYY-MM-DDTHH:MM:SS.cc" | None"""
    try:
        t = dt.datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if t.tzinfo:
        t = t.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return t.strftime("%Y-%m-%dT%H:%M:%S") + f".{t.microsecond // 10000:02d}"


def _iso(dT):
    """Excel dT → ISO 시각(UTC · 밀리초 · Z) | "" """
    try:
        t = dt.datetime.fromisoformat(str(dT).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return ""
    if t.tzinfo:
        t = t.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return t.strftime("%Y-%m-%dT%H:%M:%S") + f".{t.microsecond // 1000:03d}Z"


def _person(name):
    return guid("person", name)


def _tc_xml(items, doc_key, persons):
    """한 탭의 스레드들 → threadedComment 파트 글. items = [(탭 id, ref, cm)]"""
    out = []
    for sid, ref, cm in items:
        tid = thread_guid(doc_key, sid, cm)
        posts = [(cm, None)] + [(r, tid) for r in cm.get("replies") or [] if isinstance(r, dict) and str(r.get("text") or "").strip()]
        for i, (p, parent) in enumerate(posts):
            who = str(p.get("author") or "사용자")
            persons.setdefault(who, _person(who))
            pid = tid if parent is None else guid("reply", doc_key, sid, cm.get("id") or "", p.get("id") or i)
            d = _dt(p.get("at"))
            attrs = f' ref={quoteattr(ref)}' + (f' dT="{d}"' if d else "") + f' personId="{persons[who]}" id="{pid}"' + (f' parentId="{parent}"' if parent else "")
            if parent is None and cm.get("resolved"):
                attrs += ' done="1"'
            out.append(f"<threadedComment{attrs}><text>{escape(str(p.get('text') or ''))}</text></threadedComment>")
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n<ThreadedComments xmlns="{NS_TC}" xmlns:x="{NS_X}">'
            + "".join(out) + "</ThreadedComments>")


def _person_xml(persons):
    body = "".join(f'<person displayName={quoteattr(n)} id="{g}" userId={quoteattr(n)} providerId="None"/>' for n, g in persons.items())
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n<personList xmlns="{NS_TC}" xmlns:x="{NS_X}">{body}</personList>'


def _add_rel(xml, typ, target):
    """관계 파트 글에 관계 하나 더하기 → (새 글, rId)"""
    n = max([int(x) for x in re.findall(r'Id="rId(\d+)"', xml)] or [0]) + 1
    rel = f'<Relationship Id="rId{n}" Type="{typ}" Target="{target}"/>'
    return xml.replace("</Relationships>", rel + "</Relationships>", 1), f"rId{n}"


def _empty_rels():
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>')


def fx(out, threads, doc_key):
    """닫힌 xlsx 에 스레드 댓글 파트를 더한다. threads = [(시트 번호 1…(sheetN.xml), 탭 id, ref, cm)] - 비었으면 파일을 건드리지 않는다"""
    if not threads:
        return
    import io
    import zipfile
    from pathlib import Path
    by_sheet = {}
    for n, sid, ref, cm in threads:
        by_sheet.setdefault(n, []).append((sid, ref, cm))
    zin = zipfile.ZipFile(out)
    names = set(zin.namelist())
    new = {}  # 파트 이름 → 글
    persons = {}
    for k, (n, items) in enumerate(sorted(by_sheet.items()), 1):
        part = f"xl/threadedComments/threadedComment{k}.xml"
        new[part] = _tc_xml(items, doc_key, persons)
        rp = f"xl/worksheets/_rels/sheet{n}.xml.rels"
        rx = zin.read(rp).decode("utf-8") if rp in names else _empty_rels()
        new[rp], _ = _add_rel(rx, REL_TC, f"../threadedComments/threadedComment{k}.xml")
    new[PERSON_PART] = _person_xml(persons)
    wr = "xl/_rels/workbook.xml.rels"
    new[wr], _ = _add_rel(zin.read(wr).decode("utf-8"), REL_PERSON, "persons/person.xml")
    ct = zin.read("[Content_Types].xml").decode("utf-8")
    ov = "".join(f'<Override PartName="/{p}" ContentType="{CT_TC}"/>' for p in sorted(new) if p.startswith("xl/threadedComments/"))
    ov += f'<Override PartName="/{PERSON_PART}" ContentType="{CT_PERSON}"/>'
    new["[Content_Types].xml"] = ct.replace("</Types>", ov + "</Types>", 1)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            zout.writestr(info, new.pop(info.filename).encode("utf-8") if info.filename in new else zin.read(info.filename))
        for name in sorted(new):  # 새 파트(스레드 · 사람 · 관계가 없던 시트의 관계)
            zout.writestr(name, new[name].encode("utf-8"))
    zin.close()
    Path(out).write_bytes(buf.getvalue())


# ---------------------------------------------------------------- 가져오기
def _short(g, pre):
    h = re.sub(r"[^0-9a-f]", "", str(g or "").lower())
    return pre + (h[:10] or uuid.uuid4().hex[:10])


def persons_of(z, wb_rels):
    """통합 문서 관계 → {person id: 표시 이름}"""
    import xml.etree.ElementTree as ET
    out = {}
    for r in wb_rels:
        if not r.get("Type", "").endswith("/person"):
            continue
        t = r.get("Target", "")
        p = t.lstrip("/") if t.startswith("/") else "xl/" + t
        if p not in z.namelist():
            continue
        for e in ET.fromstring(z.read(p)).iter(f"{{{NS_TC}}}person"):
            out[e.get("id")] = e.get("displayName") or e.get("userId") or ""
    return out


def read(z, sheet_rels, persons):
    """시트 관계(목록) → {ref: 스레드 cm}. 답글(parentId)은 그 스레드의 replies 로 · done="1" = 해결"""
    import xml.etree.ElementTree as ET
    out, by_id = {}, {}
    for rel in sheet_rels:
        if not rel.get("Type", "").endswith("/threadedComment"):
            continue
        p = "xl/" + rel.get("Target", "").replace("../", "")
        if p not in z.namelist():
            continue
        items = list(ET.fromstring(z.read(p)).iter(f"{{{NS_TC}}}threadedComment"))
        for e in items:  # 첫 글 먼저(답글이 앞에 와도)
            if e.get("parentId"):
                continue
            ref = e.get("ref")
            txt = "".join(t.text or "" for t in e.iter(f"{{{NS_TC}}}text"))
            if not ref or not txt.strip() or ref in out:
                continue
            cm = {"id": _short(e.get("id"), "c"), "author": persons.get(e.get("personId"), "") or "사용자", "at": _iso(e.get("dT")), "text": txt}
            if e.get("done") in ("1", "true"):
                cm["resolved"] = True
            out[ref] = cm
            by_id[e.get("id")] = cm
        for e in items:
            par = by_id.get(e.get("parentId")) if e.get("parentId") else None
            txt = "".join(t.text or "" for t in e.iter(f"{{{NS_TC}}}text"))
            if par is None or not txt.strip():
                continue
            par.setdefault("replies", []).append({"id": _short(e.get("id"), "r"), "author": persons.get(e.get("personId"), "") or "사용자", "at": _iso(e.get("dT")), "text": txt})
    for cm in out.values():
        if not cm["at"]:
            cm.pop("at")
        for r in cm.get("replies") or []:
            if not r["at"]:
                r.pop("at")
    return out
