# -*- coding: utf-8 -*-
"""슬라이드 댓글(slide.comments) ↔ PPTX 댓글 - export_pptx · import_pptx 가 쓴다(공용 모델 = studio/nexa-comments.js 머리 주석).

내보내기 = PowerPoint 365 최신 댓글(modern comments, [MS-PPTX] p188):
    ppt/authors.xml                                   p188:authorLst / p188:author(id GUID · name · initials · userId · providerId="None")
    ppt/comments/modernComment_<sldId 16진>_<cId 16진 8자리>.xml   p188:cmLst / p188:cm(id · authorId · created · status="resolved"?)
        cm = pc:sldMkLst(pc:docMk · pc:sldMk cId sldId) → p188:pos(x, y EMU) → p188:replyLst(p188:reply …) → p188:txBody(a:bodyPr · a:lstStyle · a:p…)
    관계: 슬라이드 → 댓글 파트 http://schemas.microsoft.com/office/2018/10/relationships/comments
          presentation → authors  http://schemas.microsoft.com/office/2018/10/relationships/authors
    콘텐츠 타입(Override): application/vnd.ms-powerpoint.comments+xml · application/vnd.ms-powerpoint.authors+xml (python-pptx 가 파트마다 넣는다)
    댓글이 달린 슬라이드에만 p:extLst 에 p188:commentRel(r:id = 댓글 관계) → p14:creationId(sldMk 의 cId) 차례로 넣는다(PowerPoint 16 이 쓰는 꼴).
    가져오기는 파트 이름 · cId 에 기대지 않고 관계로만 찾는다(PowerPoint 가 다시 저장하면 modernComment_<sld>_0.xml · cId="0" 으로 바뀐다). 댓글이 없는 덱은 아무것도 바꾸지 않는다(바이트 회귀 0).
    요소에 단 댓글은 그 요소의 오른쪽 위 점을 pos 로(PowerPoint 의 도형 표지 ac:deMkLst 대신 - 가져올 때 그 점이 오른쪽 위인 요소로 되돌린다).

가져오기 = 최신(modern) 과 옛 형식(ppt/comments/commentN.xml + ppt/commentAuthors.xml · p:cmLst) 둘 다.
    read(prs) → [슬라이드마다 [{author, at, text, resolved?, replies[], pos: (x px, y px) | None}]]
    to_threads(raw, boxes) → slide.comments(요소 상자 {id: (x, y, w, h)} 로 오른쪽 위가 맞는 요소에 다시 단다)
"""
import datetime
import uuid
import zlib
from xml.sax.saxutils import escape as _xesc

PX = 9525  # px → EMU
P188 = "http://schemas.microsoft.com/office/powerpoint/2018/8/main"
PC = "http://schemas.microsoft.com/office/powerpoint/2013/main/command"
P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
P15 = "http://schemas.microsoft.com/office/powerpoint/2012/main"
RT_COMMENTS = "http://schemas.microsoft.com/office/2018/10/relationships/comments"
RT_AUTHORS = "http://schemas.microsoft.com/office/2018/10/relationships/authors"
RT_LEGACY_COMMENTS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
RT_LEGACY_AUTHORS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/commentAuthors"
CT_COMMENTS = "application/vnd.ms-powerpoint.comments+xml"
CT_AUTHORS = "application/vnd.ms-powerpoint.authors+xml"
CREATION_EXT = "{BB962C8B-B14F-4D97-AF65-F5344CB8AC3E}"  # p14:creationId 의 확장 uri(PowerPoint 가 쓰는 값)
COMMENT_REL_EXT = "{6950BFC3-D8DA-4A85-94F7-54DA5524770B}"  # p188:commentRel(r:id = 그 장의 댓글 관계) - PowerPoint 가 creationId 앞에 둔다
NS_ID = uuid.UUID("6f1c3b52-9a57-4c1e-9b0f-6e6578612d73")  # 댓글 · 작성자 GUID 를 같은 입력이면 같게(내보낼 때마다 바이트가 같게)
LEGACY_UNIT = 96 / 576  # 옛 댓글 p:pos 단위(1/576 인치 - 확인 필요) → px
XML_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
NSDECL = f'xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p188="{P188}"'


def _guid(*parts):
    return "{" + str(uuid.uuid5(NS_ID, "\u0001".join(str(p) for p in parts))).upper() + "}"


def _created(at):
    """ISO(UTC) → PowerPoint created 꼴 '2026-12-18T01:02:03.456'(시간대 없음 = UTC)."""
    t = _parse_at(at) or datetime.datetime.now(datetime.timezone.utc)
    ms = t.microsecond // 1000
    return t.strftime("%Y-%m-%dT%H:%M:%S") + (f".{ms:03d}" if ms else "")  # 밀리초가 0 이면 PowerPoint 처럼 뺀다


def _parse_at(s):
    if not s:
        return None
    s = str(s).strip().replace("Z", "+00:00")
    try:
        t = datetime.datetime.fromisoformat(s)
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=datetime.timezone.utc)
    return t.astimezone(datetime.timezone.utc)


def _iso(s):
    """PPTX 시각 → 공용 모델 at(ISO UTC, 밀리초 · Z)."""
    t = _parse_at(s)
    if t is None:
        return None
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"


def _initials(name):
    w = [x for x in str(name).replace("_", " ").split() if x]
    if not w:
        return "?"
    return (w[0][0] + (w[1][0] if len(w) > 1 else "")).upper()


def _txbody(text):
    paras = str(text or "").replace("\r\n", "\n").split("\n")
    ps = "".join(f'<a:p><a:r><a:rPr lang="ko-KR"/><a:t>{_xesc(p)}</a:t></a:r></a:p>' if p else '<a:p><a:endParaRPr lang="ko-KR"/></a:p>' for p in paras)
    return f"<p188:txBody><a:bodyPr/><a:lstStyle/>{ps}</p188:txBody>"


def el_box(el):
    """요소 상자(x, y, w, h) - 선 · 화살표는 끝점으로."""
    if el.get("type") in ("line", "arrow") and "x1" in el:
        xs, ys = (float(el.get("x1") or 0), float(el.get("x2") or 0)), (float(el.get("y1") or 0), float(el.get("y2") or 0))
        return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    return float(el.get("x") or 0), float(el.get("y") or 0), float(el.get("w") or 0), float(el.get("h") or 0)


def anchor_point(anchor, slide):
    """anchor → 슬라이드 좌표 (x, y) px - 요소가 있으면 그 오른쪽 위, 없으면 남긴 x, y, 그것도 없으면 왼쪽 위."""
    a = anchor if isinstance(anchor, dict) else {}
    if a.get("el"):
        el = next((e for e in slide.get("elements", []) if isinstance(e, dict) and e.get("id") == a["el"]), None)
        if el is not None:
            x, y, w, _ = el_box(el)
            return x + w, y
    try:
        return float(a["x"]), float(a["y"])
    except (KeyError, TypeError, ValueError):
        return 24.0, 48.0


def _threads(slide):
    out = []
    for t in slide.get("comments") or []:
        if isinstance(t, dict) and str(t.get("text") or "").strip():
            out.append(t)
    return out


def has_comments(deck):
    return any(_threads(s) for s in deck.get("slides", []))


def write(prs, deck):
    """덱의 slide.comments → PPTX 최신 댓글 파트. 댓글이 없으면 아무것도 하지 않는다. 돌려주는 값 = 넣은 스레드 수."""
    if not has_comments(deck):
        return 0
    from lxml import etree
    from pptx.opc.package import Part
    from pptx.opc.packuri import PackURI
    from pptx.oxml.ns import qn
    package = prs.part.package
    authors = {}  # 이름 → GUID(나온 차례)

    def author_id(name):
        name = str(name or "사용자")
        if name not in authors:
            authors[name] = _guid("author", name)
        return authors[name]

    n = 0
    did = str(deck.get("id") or "")
    for s, sld in zip(deck["slides"], prs.slides):
        ts = _threads(s)
        if not ts:
            continue
        sld_id = sld.slide_id
        cid = (zlib.crc32(f"{did}/{s.get('id')}".encode("utf-8")) & 0x7FFFFFFF) or 1
        cms = []
        for t in ts:
            x, y = anchor_point(t.get("anchor"), s)
            reps = "".join(
                f'<p188:reply id="{_guid("reply", did, s.get("id"), t.get("id"), r.get("id"), i)}" authorId="{author_id(r.get("author"))}" created="{_created(r.get("at"))}">{_txbody(r.get("text"))}</p188:reply>'
                for i, r in enumerate(t.get("replies") or []) if isinstance(r, dict) and str(r.get("text") or "").strip())
            st = ' status="resolved"' if t.get("resolved") else ""
            cms.append(f'<p188:cm id="{_guid("cm", did, s.get("id"), t.get("id"))}" authorId="{author_id(t.get("author"))}" created="{_created(t.get("at"))}"{st}>'
                       f'<pc:sldMkLst xmlns:pc="{PC}"><pc:docMk/><pc:sldMk cId="{cid}" sldId="{sld_id}"/></pc:sldMkLst>'
                       f'<p188:pos x="{int(round(x * PX))}" y="{int(round(y * PX))}"/>'
                       + (f"<p188:replyLst>{reps}</p188:replyLst>" if reps else "")
                       + f"{_txbody(t.get('text'))}</p188:cm>")
            n += 1
        xml = f"{XML_HEAD}<p188:cmLst {NSDECL}>{''.join(cms)}</p188:cmLst>"
        part = Part(PackURI(f"/ppt/comments/modernComment_{sld_id:X}_{cid:08X}.xml"), CT_COMMENTS, package, xml.encode("utf-8"))
        rid = sld.part.relate_to(part, RT_COMMENTS)
        _set_slide_ext(sld._element, rid, cid, qn, etree)
    lst = "".join(f'<p188:author id="{g}" name="{_xesc(nm, {chr(34): "&quot;"})}" initials="{_xesc(_initials(nm), {chr(34): "&quot;"})}" userId="{_xesc(nm, {chr(34): "&quot;"})}" providerId="None"/>'
                  for nm, g in authors.items())
    apart = Part(PackURI("/ppt/authors.xml"), CT_AUTHORS, package, f"{XML_HEAD}<p188:authorLst {NSDECL} xmlns:p=\"{NS_P}\">{lst}</p188:authorLst>".encode("utf-8"))
    prs.part.relate_to(apart, RT_AUTHORS)
    return n


def _set_slide_ext(sld_el, rid, cid, qn, etree):
    """슬라이드 p:extLst(마지막 자식)에 p188:commentRel(r:id) → p14:creationId 차례로 - PowerPoint 16 이 쓰는 꼴 그대로(네임스페이스는 그 요소에 선언)."""
    ext_lst = sld_el.find(qn("p:extLst"))
    if ext_lst is None:
        ext_lst = etree.SubElement(sld_el, qn("p:extLst"))
    for ext in ext_lst.findall(qn("p:ext")):
        if ext.get("uri") in (CREATION_EXT, COMMENT_REL_EXT):
            ext_lst.remove(ext)
    ext = etree.SubElement(ext_lst, qn("p:ext"))
    ext.set("uri", COMMENT_REL_EXT)
    etree.SubElement(ext, f"{{{P188}}}commentRel", nsmap={"p188": P188}).set(qn("r:id"), rid)
    ext = etree.SubElement(ext_lst, qn("p:ext"))
    ext.set("uri", CREATION_EXT)
    etree.SubElement(ext, f"{{{P14}}}creationId", nsmap={"p14": P14}).set("val", str(cid))


# ---------------------------------------------------------------- 가져오기
def _text(el):
    """txBody(a:p…) 또는 p:text → 글(문단 = 줄)."""
    if el is None:
        return ""
    if el.tag == f"{{{NS_P}}}text":
        return (el.text or "").replace("\r\n", "\n")
    lines = []
    for p in el.iter(f"{{{NS_A}}}p"):
        lines.append("".join(t.text or "" for t in p.iter(f"{{{NS_A}}}t")))
    return "\n".join(lines)


def _xml(blob):
    from lxml import etree
    return etree.fromstring(blob, parser=etree.XMLParser(resolve_entities=False, no_network=True))


def _rel_parts(part, rt):
    return [r.target_part for r in part.rels.values() if r.reltype == rt and not r.is_external]


def read(prs):
    """PPTX 댓글 → 슬라이드마다 [{author, at, text, resolved?, replies, pos}] (pos = (x px, y px) | None). 최신 · 옛 형식 둘 다."""
    m_auth, l_auth = {}, {}
    for p in _rel_parts(prs.part, RT_AUTHORS):
        for a in _xml(p.blob).iter(f"{{{P188}}}author"):
            m_auth[a.get("id")] = a.get("name") or ""
    for p in _rel_parts(prs.part, RT_LEGACY_AUTHORS):
        for a in _xml(p.blob).iter(f"{{{NS_P}}}cmAuthor"):
            l_auth[a.get("id")] = a.get("name") or ""
    out = []
    for sld in prs.slides:
        items = []
        for p in _rel_parts(sld.part, RT_COMMENTS):
            for cm in _xml(p.blob).findall(f"{{{P188}}}cm"):
                pos = cm.find(f"{{{P188}}}pos")
                reps = []
                rl = cm.find(f"{{{P188}}}replyLst")
                for r in (rl.findall(f"{{{P188}}}reply") if rl is not None else []):
                    reps.append({"author": m_auth.get(r.get("authorId"), ""), "at": _iso(r.get("created")), "text": _text(r.find(f"{{{P188}}}txBody"))})
                it = {"author": m_auth.get(cm.get("authorId"), ""), "at": _iso(cm.get("created")), "text": _text(cm.find(f"{{{P188}}}txBody")), "replies": reps,
                      "pos": (int(pos.get("x", 0)) / PX, int(pos.get("y", 0)) / PX) if pos is not None else None}
                if cm.get("status") in ("resolved", "closed"):
                    it["resolved"] = True
                items.append(it)
        for p in _rel_parts(sld.part, RT_LEGACY_COMMENTS):
            byidx, order = {}, []
            for cm in _xml(p.blob).findall(f"{{{NS_P}}}cm"):
                pos = cm.find(f"{{{NS_P}}}pos")
                it = {"author": l_auth.get(cm.get("authorId"), ""), "at": _iso(cm.get("dt")), "text": _text(cm.find(f"{{{NS_P}}}text")), "replies": [],
                      "pos": (int(pos.get("x", 0)) * LEGACY_UNIT, int(pos.get("y", 0)) * LEGACY_UNIT) if pos is not None else None}
                par = next(iter(cm.iter(f"{{{P15}}}parentCm")), None)  # 옛 형식의 답글(PowerPoint 2013+ p15:threadingInfo)
                key = (cm.get("authorId"), cm.get("idx"))
                if par is not None and (par.get("authorId"), par.get("idx")) in byidx:
                    byidx[(par.get("authorId"), par.get("idx"))]["replies"].append({k: it[k] for k in ("author", "at", "text")})
                    continue
                byidx[key] = it
                order.append(it)
            items.extend(order)
        out.append(items)
    return out


def to_threads(raw, boxes, slide_key=""):
    """read() 의 한 슬라이드 → slide.comments. boxes = {요소 id: (x, y, w, h)} - 오른쪽 위가 pos 와 2px 안이면 그 요소에 단다."""
    out = []
    for i, c in enumerate(raw or []):
        if not str(c.get("text") or "").strip():
            continue
        t = {"id": "c" + uuid.uuid5(NS_ID, f"{slide_key}/{i}/{c.get('at')}/{c.get('text')}").hex[:10], "author": c.get("author") or "사용자",
             "at": c.get("at") or _iso(datetime.datetime.now(datetime.timezone.utc).isoformat()), "text": str(c["text"])}
        if c.get("resolved"):
            t["resolved"] = True
        reps = [{"id": "r" + uuid.uuid5(NS_ID, f"{t['id']}/{k}").hex[:10], "author": r.get("author") or "사용자", "at": r.get("at") or t["at"], "text": str(r.get("text") or "")}
                for k, r in enumerate(c.get("replies") or []) if str(r.get("text") or "").strip()]
        if reps:
            t["replies"] = reps
        if c.get("pos"):
            x, y = round(c["pos"][0]), round(c["pos"][1])
            hit = next((eid for eid, (bx, by, bw, bh) in boxes.items() if abs(bx + bw - c["pos"][0]) <= 2 and abs(by - c["pos"][1]) <= 2), None)
            t["anchor"] = {"el": hit, "x": x, "y": y} if hit else {"x": x, "y": y}
        else:
            t["anchor"] = {"x": 24, "y": 48}
        out.append(t)
    return out
