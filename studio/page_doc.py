# -*- coding: utf-8 -*-
"""페이지 문서(kind = "page") - 새 문서 · 형식 검사 · 정규화 · 스타일 풀기. 형식은 docs/dev/page-editor/design.md 3절.

    new_page(i, title, template=None)   새 문서(dict)
    validate(doc)                        형식이 맞으면 None, 아니면 이유(글)
    normalize(doc)                       사본을 정규화(runs 합치기 · 빠진 id 채우기 · 기본값)
    resolve_style(doc, name)             스타일 상속(based)을 풀어 한 벌로
    text_blocks(doc)                     글이 든 것(문단 · 목록 항목 · 표 셀 안 문단)을 차례로 - (경로, 블록)
    footnotes(doc) · endnotes(doc)       각주 · 미주를 문서 순서로 - [(번호, 글)] (미주 번호 글 = roman(번호) - i, ii …)

글 조각(run)의 규칙은 화면 nexa-text.js 와 같다(MARKS · 꺼진 서식 키 없음 · 같은 서식의 이웃은 합침) - 같은 사례로 맞춘다.
"""
import copy
import datetime as dt
import re

import shape_style

MARKS = ("b", "i", "u", "s", "c", "hl", "sup", "sub", "ds", "caps", "sp", "uc", "font", "size", "link", "ruby", "fn", "en", "img", "cm", "ref", "seq", "fnr", "enr")
NOTE_MARKS = ("b", "i", "u", "s", "c", "hl", "sup", "sub", "ds", "link")  # 각주 · 미주 글(fnr · enr)의 서식 - fn · en 글과 글자까지 같을 때만(다르면 정규화가 뗀다)
ATOMS = ("img", "ref", "seq")  # 글 한 글자(OBJ)짜리 조각 - 그림 · 상호 참조 필드 {to, show?: text | page} · 캡션 번호 필드(이름) - nexa-text.js 와 같다
BM_RE = re.compile(r"^[^\W\d]\w{0,39}$")  # 책갈피 이름(문단 bm) - 글자나 _ 로 시작 · 글자 · 숫자 · _ 40자 이하(Word 책갈피 규칙)
REF_SHOW = ("text", "page", "label")  # label = 캡션의 레이블 + 번호만(대상 문단의 글을 첫 캡션 번호까지 - Word 가 "그림 1"만 감싼 책갈피로 거는 참조)
SEQ_RE = re.compile(r"^[^\W\d]\w{0,19}$")  # 캡션 번호 이름(그림 · 표 · Figure …)
# ds = 이중 취소선(s 와 함께 켜지 않는다) · caps = "all"(모두 대문자) | "small"(작은 대문자) · sp = 자간(pt · 음수 = 좁게) · uc = 밑줄 색(#RRGGBB) - nexa-text.js 와 같은 표
# cm = 댓글 범위 - 스레드 id 를 공백으로 이은 정렬된 글("c1 c7" = 겹침). 문서 최상위 comments[] 의 스레드와 짝(nexa-text.js · 공용 nexa-comments.js)
CM_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}( [A-Za-z0-9_-]{1,40})*$")
BOOL = {"b", "i", "s", "sup", "sub", "ds"}
# 글자처럼 놓인 그림(Word 의 '텍스트 줄 안') = 글 조각 {t: OBJ, img: {src, w(mm)?, h(mm)?, alt?}} - 글은 늘 OBJ 한 글자, 이웃과 합치지 않는다
OBJ = "￼"
BLOCK_TYPES = ("p", "table", "image", "break", "endnotes", "toc")
# toc = 자동 목차 {id, type: "toc", levels?: 1~6(기본 3), title?: 글(없으면 "목차" · "" = 제목 없음)} - 본문 맨 위 단계에만. 항목은 저장하지 않고 그릴 때 본문의 제목 문단(h1~h{levels})에서 만든다(toc_entries)
TOC_LEVELS = 3
TOC_TITLE = "목차"  # endnotes = 문서 끝 미주 묶음(본문 맨 위 단계에 하나 - normalize 가 맨 끝에 두고 미주가 없으면 뺀다)
LIST_KINDS = ("bullet", "number", "check")
# 목록 번호 꼴(Word numFmt 이름 그대로) · 단계별 기본(1. → a. → i. 돌려 쓰기) - 목록 list 의 선택 필드(있을 때만 · 없으면 전과 같다):
#   fmt = NUM_FMTS 하나 · pat = 번호 글 꼴(Word lvlText - %1~%9 = 그 단계의 번호, 예: "%1)" "(%1)" "%1.%2.") · start = 시작 값(0~9999 - 목록 머리 · 새로 시작에서)
#   multi = true(다단계 번호 1. → 1.1. → 1.1.1. - 모든 단계가 숫자 · fmt/pat 보다 먼저) · cont = true(앞 목록에 이어 매기기 - 끊긴 뒤에도 같은 번호를 이어 센다)
#   bullet = 글머리 글자(1~2자 · 없으면 단계별 • ◦ ▪)
NUM_FMTS = ("decimal", "lowerLetter", "upperLetter", "lowerRoman", "upperRoman", "ganada", "chosung", "decimalEnclosedCircle")
LEVEL_FMTS = ("decimal", "lowerLetter", "lowerRoman")
PAT_RE = re.compile(r"^(?:[^%]|%[1-9]){1,20}$")
# 개체(objects) - 본문 위에 떠 있는 도형·글 상자(PG-103). Word 와 같은 방식: 본문 문단 하나에 매이고(anchor = 그 문단 id),
#   자리는 그 문단이 놓인 쪽의 왼쪽 위(rel "page") 또는 그 문단의 왼쪽 위(rel "para")에서 잰 x·y(mm). 문단이 다른 쪽으로 가면 따라간다.
#   {id, type: "shape", shape, anchor, rel, x, y, w, h, fill?, line?: {c, w(pt), dash}|None, flip?(선이 오른쪽 위로), z?: "front"|"behind",
#    blocks?: 안의 글(문단들 - 선에는 없다), valign?: "top"|"middle"|"bottom", pad?(mm)}
#   그림 개체 {type: "image", src, …, border?: {c, w(pt), dash}} - 테두리(없으면 테두리 없음 · shape_style.check_line)
#     · effect?: "round" | "circle" | "softEdge" | "frame" | "glow" · effectLevel?: 1 | 2 | 3 · effectColor? · frameColor? · frameWidth? - 그림 효과(슬라이드 그림과 같은 표기 · shape_style.check_effect)
#     · tone?: "gray" | "blur" | "dim" | "sepia" - 그림 톤(0.26.63 · 슬라이드 그림과 같은 표기 · shape_style.check_tone)
#   닫힌 도형의 effect?: "glow" | "softEdge" · effectLevel? · effectColor? - 도형 효과(0.26.63 · 슬라이드 도형과 같은 표기 · 선 · 화살표에는 없다)
#     · crop?: [왼, 위, 오른, 아래] 비율 0~0.95 - 그림 자르기(슬라이드 그림과 같은 표기 · shape_style.check_crop · 도형에는 없다)
#     · opacity?: 0~1(1 미만 = 그 불투명도 · shape_style.check_opacity) · alt?: 글(대체 텍스트 - DOCX descr) - 그림 개체만
#   화살표 도형(shape arrow)의 head?: "none" | "start" | "end" | "both" - 머리 방향(슬라이드 화살표와 같은 표기 · 없으면 end · shape_style.check_head · 선 · 다른 도형 · 그림에는 없다)
OBJ_SHAPES = shape_style.shape_kinds("page")  # rect · round · ellipse · line · arrow · bracket-l · bracket-r · brace-l · brace-r(목록은 shape_style.SHAPE_KINDS 한 곳)
OBJ_LINES = shape_style.shape_kinds("page", "line")  # line · arrow
OBJ_DASH = shape_style.DASHES  # 선 모양 - 0.26.62 부터 슬라이드와 같은 9가지(shape_style.DASHES · common.LINE_DASHES)
SIZES = {"A4": (210, 297), "A5": (148, 210), "B5": (182, 257), "Letter": (215.9, 279.4), "Legal": (215.9, 355.6)}  # mm(세로 방향 기준)
ALIGN = ("left", "center", "right", "justify", "distribute")  # distribute = 배분 정렬(마지막 줄까지 양쪽 - Word jc distribute)
# 문단이 직접 정한 서식(있을 때만 - 없으면 스타일 그대로). 검사 = (최소, 최대) · True = 켬만(끄려면 필드를 뺀다)
#   before · after = 문단 앞 · 뒤 간격(pt) · lineExact = 줄 간격 고정(pt) · lineMin = 줄 간격 최소(pt) - line(배수)과 함께 쓰지 않는다(lineExact > lineMin > line 차례로 하나만 쓰인다)
#   right = 오른쪽 들여쓰기(mm) · firstCh = 첫 줄 들여쓰기(글자 - 음수 = 내어쓰기 · first(mm)보다 먼저) · keepNext = 다음 문단과 함께 · keepLines = 줄 나눔 금지
PARA_NUM = {"before": (0, 200), "after": (0, 200), "lineExact": (1, 500), "lineMin": (1, 500), "right": (-100, 200), "firstCh": (-20, 20)}
PARA_FLAG = ("keepNext", "keepLines")
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")

# 머리말·꼬리말 갈래(DOCX 충실도 11) - page.first = 첫 쪽만 다르게 {header, footer, number?: 첫 쪽에도 쪽 번호} · page.even = 짝수 쪽 다르게 {header, footer}.
#   없거나 None 이면 모든 쪽이 기본 머리말·꼬리말(전과 같다). Word 의 titlePg · evenAndOddHeaders
HF_VARIANTS = ("first", "even")
# 쪽 번호(page.number)의 선택 필드 - fmt = 번호 꼴 · start = 첫 쪽 번호 · total = "n / N"(전체 쪽 수와 함께). 머리말·꼬리말 글의 자리 표시 {page} {pages} {date} {title}
PAGE_NUM_FMTS = ("decimal", "lowerRoman", "upperRoman", "lowerLetter", "upperLetter", "dash")
# 쪽 배경 · 쪽 테두리 · 줄 번호(Word 충실도 3-3) - 있을 때만. bg = "#RRGGBB" · border = {w: pt 0.25~6, c: "#RRGGBB", dash: single | double | dot | dash, space?: pt 0~31(기본 24), from?: "text"(본문에서 - 없으면 쪽 가장자리에서)}
#   lineNum = {by: 1~100(몇 줄마다), start?: 1~32767(첫 번호), restart?: "section" | "continuous"(없으면 쪽마다), dist?: mm 0~50(본문과 사이)} - 줄 번호는 화면에 그리지 않고 DOCX 로 오간다
PAGE_BORDER_DASH = ("single", "double", "dot", "dash")
LNNUM_RESTART = ("section", "continuous")
HF_FIELDS = ("page", "pages", "date", "title")
DEFAULT_PAGE = {"size": "A4", "orient": "portrait", "margin": {"t": 25, "r": 20, "b": 25, "l": 20},
                "header": {"blocks": []}, "footer": {"blocks": []}, "first": None, "number": {"show": False, "pos": "footer-center"}}
DEFAULT_STYLES = {
    "body": {"name": "본문", "font": "body", "size": 10.5, "line": 1.6, "after": 6},
    "h1": {"name": "제목 1", "based": "body", "font": "title", "size": 20, "bold": True, "before": 12, "after": 8, "next": "body"},
    "h2": {"name": "제목 2", "based": "h1", "size": 15, "before": 10, "after": 6},
    "h3": {"name": "제목 3", "based": "h1", "size": 12, "before": 8, "after": 4},
    "h4": {"name": "제목 4", "based": "h1", "size": 11, "before": 6, "after": 3},  # 제목 4~6 - Word 의 제목 4~6 과 짝(새 문서 · 가져온 문서에 들어간다 - 있던 문서는 그대로)
    "h5": {"name": "제목 5", "based": "h1", "size": 10.5, "before": 6, "after": 3},
    "h6": {"name": "제목 6", "based": "h1", "size": 10.5, "italic": True, "before": 6, "after": 3},
    "title": {"name": "문서 제목", "based": "h1", "size": 26, "align": "center", "after": 14},
    "quote": {"name": "인용", "based": "body", "indent": 8, "color": "muted", "italic": True},
    "caption": {"name": "캡션", "based": "body", "size": 9, "color": "muted", "align": "center"},
}


def _on(v):
    return not (v is None or v is False or v == "" or v == 0)


def norm_runs(runs):
    """nexa-text.js normalize 와 같다 - 빈 조각을 버리고, 꺼진 서식 키를 빼고, 서식이 같은 이웃을 합친다.
    그림 조각(img 가 dict)은 글이 늘 OBJ 한 글자이고 이웃과 합치지 않는다(값 비교라 같은 그림 둘도 합쳐질 수 있어 명시). 그림 없는 조각의 OBJ 글자는 지운다."""
    out = []
    for r in runs or []:
        if not isinstance(r, dict) or not isinstance(r.get("t"), str) or not r["t"]:
            continue
        m = {k: (True if k in BOOL else r[k]) for k in MARKS if _on(r.get(k))}
        if "img" in m and not isinstance(m["img"], dict):  # 그림 정보가 dict 가 아니면 그림이 아니다(글로 남는다)
            del m["img"]
        if "ref" in m and not (isinstance(m["ref"], dict) and isinstance(m["ref"].get("to"), str) and m["ref"]["to"]):  # 가리킬 곳이 없는 참조는 필드가 아니다
            del m["ref"]
        if "seq" in m and not isinstance(m["seq"], str):
            del m["seq"]
        for k, rk in (("fn", "fnr"), ("en", "enr")):  # 각주 · 미주 글과 어긋난 서식은 뗀다(nexa-text.js normalize 와 같다)
            if rk in m and not (isinstance(m[rk], list) and m.get(k) and "".join(x["t"] for x in note_runs(m[rk])) == m[k]):
                del m[rk]
        if "img" in m:  # 한 조각에 필드는 하나
            m.pop("ref", None)
            m.pop("seq", None)
        elif "ref" in m:
            m.pop("seq", None)
        if "cm" in m:  # 댓글 표지 - 정렬 · 중복 제거한 글 하나로(nexa-text.js normalize 와 같다)
            ids = sorted(set(m["cm"].split())) if isinstance(m["cm"], str) else []
            if ids:
                m["cm"] = " ".join(ids)
            else:
                del m["cm"]
        if any(k in m for k in ATOMS):
            out.append({"t": OBJ, **m})
            continue
        t = r["t"].replace(OBJ, "")
        if not t:
            continue
        if out and not any(k in out[-1] for k in ATOMS) and {k: v for k, v in out[-1].items() if k != "t"} == m:
            out[-1]["t"] += t
        else:
            out.append({"t": t, **m})
    return out


def note_runs(rs):
    """각주 · 미주 글의 서식 조각 - 글 + 허용 서식만(nexa-text.js noteRuns 와 같다)."""
    return [{"t": r["t"], **{k: r[k] for k in NOTE_MARKS if _on(r.get(k))}} for r in (rs if isinstance(rs, list) else []) if isinstance(r, dict) and isinstance(r.get("t"), str) and r["t"]]


def run_images(doc):
    """글자처럼 놓인 그림 조각 전부 - (경로, 조각). 본문 · 표 칸 · 머리말·꼬리말 · 글 상자 안."""
    for p, b in walk(doc):
        for r in b.get("runs") or [] if isinstance(b.get("runs"), list) else []:
            if isinstance(r, dict) and isinstance(r.get("img"), dict):
                yield p, r


def runs_text(runs):
    return "".join(r.get("t", "") for r in runs or [])


def _ids(doc):
    seen = set()
    for _, b in walk(doc):
        if isinstance(b.get("id"), str):
            seen.add(b["id"])
    return seen


def _new_id(seen, prefix="b"):
    n = len(seen) + 1
    while f"{prefix}{n:02d}" in seen:
        n += 1
    seen.add(f"{prefix}{n:02d}")
    return f"{prefix}{n:02d}"


def walk(doc):
    """id 를 갖는 것 전부를 문서 순서로 - (경로, 객체). 블록 · 표의 행 · 셀 · 셀 안 블록 · 머리말·꼬리말 블록 · 개체와 그 안의 블록."""
    def blocks(bs, path):
        for b in bs or []:
            if not isinstance(b, dict):
                continue
            p = path + (b.get("id"),)
            yield p, b
            if b.get("type") == "table":
                for row in b.get("rows") or []:
                    if not isinstance(row, dict):
                        continue
                    yield p + (row.get("id"),), row
                    for c in row.get("cells") or []:
                        if isinstance(c, dict):
                            yield p + (row.get("id"), c.get("id")), c
                            yield from blocks(c.get("blocks"), p + (row.get("id"), c.get("id")))
    yield from blocks(doc.get("blocks"), ())
    page = doc.get("page") or {}
    for part in ("header", "footer"):
        yield from blocks((page.get(part) or {}).get("blocks"), (part,))
    for var in HF_VARIANTS:  # 첫 쪽 · 짝수 쪽 머리말·꼬리말 - 경로 머리는 기본과 같은 header · footer(머리말 규칙 - 각주 · 댓글을 받지 않는다 - 이 그대로 걸린다)
        v = page.get(var) if isinstance(page.get(var), dict) else {}
        for part in ("header", "footer"):
            yield from blocks((v.get(part) or {}).get("blocks") if isinstance(v.get(part), dict) else None, (part, var))
    for o in doc.get("objects") if isinstance(doc.get("objects"), list) else []:
        if isinstance(o, dict):
            yield ("objects", o.get("id")), o
            yield from blocks(o.get("blocks"), ("objects", o.get("id")))


def anchors(doc):
    """개체가 매일 수 있는 문단 = 본문 맨 위 단계의 문단 id 들(문서 순서)."""
    return [b["id"] for b in doc.get("blocks") or [] if isinstance(b, dict) and b.get("type") == "p" and isinstance(b.get("id"), str)]


def footnotes(doc):
    """각주를 문서 순서로 - [(번호(1부터), 각주 글)]. 본문(표 칸 포함)의 글 조각 fn 만 센다(머리말·꼬리말·개체 안은 Word 가 각주를 받지 않는다)."""
    out = []
    for path, b in walk(doc):
        if path and path[0] in ("header", "footer", "objects"):
            continue
        for r in b.get("runs") or [] if isinstance(b.get("runs"), list) else []:
            if isinstance(r, dict) and r.get("fn"):
                out.append((len(out) + 1, r["fn"]))
    return out


def endnotes(doc):
    """미주를 문서 순서로 - [(번호(1부터), 미주 글)]. 각주와 같이 본문(표 칸 포함)의 글 조각 en 만 센다(화면 page-render.js endnoteList 와 같다)."""
    out = []
    for path, b in walk(doc):
        if path and path[0] in ("header", "footer", "objects"):
            continue
        for r in b.get("runs") or [] if isinstance(b.get("runs"), list) else []:
            if isinstance(r, dict) and isinstance(r.get("en"), str) and r["en"]:
                out.append((len(out) + 1, r["en"]))
    return out


def roman(n):
    """미주 번호 글 - 1 → i · 4 → iv(목록 셋째 단계 번호의 꼴에서 점을 뺀 것 · 화면 NexaPage.roman)"""
    return _number(n, 2)[:-1]


def toc_entries(doc, levels=TOC_LEVELS):
    """목차 항목 - 본문 맨 위 단계의 제목 문단(스타일 h1~h{levels} · 글이 있는 것) [(블록 id, 수준 1~6, 글)]. 화면 page-render.js tocEntries 와 같다."""
    out = []
    for b in doc.get("blocks") or []:
        if not isinstance(b, dict) or b.get("type") != "p":
            continue
        m = re.fullmatch(r"h([1-6])", str(b.get("style") or ""))
        t = " ".join(runs_text(b.get("runs")).replace(OBJ, "").split())
        if m and int(m.group(1)) <= levels and t:
            out.append((b.get("id"), int(m.group(1)), t))
    return out


def body_blocks(doc):
    """본문의 글 블록을 문서 순서로 - 맨 위 단계 문단 · 표 칸 안 문단(머리말 · 꼬리말 · 개체 안은 뺀다). 상호 참조 · 캡션 번호가 쓴다."""
    for path, b in walk(doc):
        if path and path[0] in ("header", "footer", "objects"):
            continue
        if isinstance(b.get("runs"), list):
            yield b


def bookmarks(doc):
    """책갈피 이름 → 블록 id(문단 bm - 본문 · 표 칸. 같은 이름이 둘이면 앞의 것)."""
    out = {}
    for b in body_blocks(doc):
        if isinstance(b.get("bm"), str) and b["bm"] not in out:
            out[b["bm"]] = b.get("id")
    return out


def ref_target(doc, to):
    """상호 참조 · 문서 안 링크(#…)의 대상 블록 - 책갈피 이름이 먼저, 없으면 블록 id(제목으로 가기). 없으면 None. 화면 NexaPage.refTarget 과 같다."""
    by_id = None
    for b in body_blocks(doc):
        if b.get("bm") == to:
            return b
        if by_id is None and b.get("id") == to:
            by_id = b
    return by_id


def seq_numbers(doc):
    """캡션 번호 - (블록 id, 조각 위치) → 번호(이름마다 문서 순서로 1 부터). 화면 NexaPage.seqNumbers 와 같다."""
    count, out = {}, {}
    for b in body_blocks(doc):
        pos = 0
        for r in b.get("runs") or []:
            if isinstance(r, dict) and isinstance(r.get("seq"), str):
                count[r["seq"]] = count.get(r["seq"], 0) + 1
                out[(b.get("id"), pos)] = count[r["seq"]]
            pos += len(r.get("t") or "") if isinstance(r, dict) else 0
    return out


def block_text(doc, b, seqs=None, label=False):
    """블록의 보이는 글 - 캡션 번호는 그 번호로, 그림 · 상호 참조 자리 글자는 뺀다(상호 참조의 '글' 값). 빈칸은 하나로 · 앞뒤 빈칸 없음.
    label = 첫 캡션 번호까지만(레이블 + 번호 - 상호 참조 show label · 캡션 번호가 없으면 글 전체)."""
    seqs = seq_numbers(doc) if seqs is None else seqs
    out, pos = [], 0
    for r in b.get("runs") or []:
        if isinstance(r.get("seq"), str):
            out.append(str(seqs.get((b.get("id"), pos), "")))
            if label:
                break
        elif not any(k in r for k in ("img", "ref")):
            out.append(r.get("t") or "")
        pos += len(r.get("t") or "")
    return " ".join("".join(out).replace(OBJ, "").split())


def label_targets(doc):
    """레이블 참조(ref show label)가 가리키는 블록 id 들(문서 순서) - 내보낼 때 첫 캡션 번호까지만 감싸는 책갈피를 따로 단다."""
    out = []
    for b in body_blocks(doc):
        for r in b.get("runs") or []:
            if isinstance(r.get("ref"), dict) and r["ref"].get("show") == "label":
                t = ref_target(doc, r["ref"]["to"])
                if t is not None and t.get("id") not in out:
                    out.append(t.get("id"))
    return out


def link_targets(doc):
    """책갈피를 달아 내보낼 블록 id → 책갈피 이름 - bm 이 있는 문단 전부 + 상호 참조 · 문서 안 링크가 블록 id 로 가리키는 문단(이름 = _Ref_ + id).
    화면이 가리킬 수 있는 것은 DOCX 에서도 가리킬 수 있게(export_docx 가 bookmarkStart/End 로 감싼다)."""
    out = {}
    for b in body_blocks(doc):
        if isinstance(b.get("bm"), str):
            out.setdefault(b.get("id"), b["bm"])
    for t in [ref_target(doc, x) for x in label_targets(doc)]:  # 레이블 참조의 대상도 문단 전체 책갈피를 단다(레이블 책갈피 이름이 그 이름에서 나온다)
        if t is not None and t.get("id") not in out:
            out[t.get("id")] = "_Ref_" + re.sub(r"\W", "_", str(t.get("id")))[:35]
    names = set(out.values())
    for b in body_blocks(doc):
        for r in [x for r0 in b.get("runs") or [] for x in [r0, *note_runs(r0.get("fnr")), *note_runs(r0.get("enr"))]]:  # 각주 · 미주 글의 링크도
            to = r["ref"]["to"] if isinstance(r.get("ref"), dict) else (r["link"][1:] if isinstance(r.get("link"), str) and r["link"].startswith("#") else None)
            if not to or to in names:
                continue
            t = ref_target(doc, to)
            if t is not None and t.get("id") not in out:
                out[t.get("id")] = "_Ref_" + re.sub(r"\W", "_", str(t.get("id")))[:35]
    for o in doc.get("objects") if isinstance(doc.get("objects"), list) else []:  # 떠 있는 개체의 링크(0.26.61 - 그림 · 도형 link "#대상")가 가리키는 문단도
        lk = o.get("link") if isinstance(o, dict) else None
        to = lk[1:] if isinstance(lk, str) and lk.startswith("#") else None
        if not to or to in names:
            continue
        t = ref_target(doc, to)
        if t is not None and t.get("id") not in out:
            out[t.get("id")] = "_Ref_" + re.sub(r"\W", "_", str(t.get("id")))[:35]
    return out


def text_blocks(doc):
    """글(runs)이 든 것만 - 문단(목록 문단 포함) · 셀 안 문단."""
    for p, b in walk(doc):
        if isinstance(b.get("runs"), list):
            yield p, b


def new_page(i, title, template=None):
    """새 페이지 문서. template = 템플릿 dict(page · styles · blocks 를 덮어쓴다)."""
    t = template or {}
    doc = {"id": i, "title": title or i, "kind": "page", "version": 1,
           "updated": dt.datetime.now().isoformat(timespec="seconds"), "slides": [],
           "page": {**copy.deepcopy(DEFAULT_PAGE), **copy.deepcopy(t.get("page") or {})},
           "styles": {**copy.deepcopy(DEFAULT_STYLES), **copy.deepcopy(t.get("styles") or {})},
           "blocks": copy.deepcopy(t.get("blocks")) or [{"id": "b01", "type": "p", "style": "title", "runs": [{"t": title}] if title else []},
                                                         {"id": "b02", "type": "p", "runs": []}],
           "objects": []}
    if t.get("name"):
        doc["template"] = t["name"]
    return normalize(doc)


def normalize(doc):
    """사본을 정규화 - runs 합치기 · 빠진 id 채우기 · page·styles 기본값. 형식이 틀린 것은 고치지 않는다(validate 가 알린다)."""
    d = copy.deepcopy(doc)
    d.setdefault("kind", "page")
    d.setdefault("slides", [])
    d["page"] = {**copy.deepcopy(DEFAULT_PAGE), **(d.get("page") if isinstance(d.get("page"), dict) else {})}
    if not isinstance(d.get("styles"), dict) or not d["styles"]:
        d["styles"] = copy.deepcopy(DEFAULT_STYLES)
    if "body" not in d["styles"]:
        d["styles"]["body"] = copy.deepcopy(DEFAULT_STYLES["body"])
    if not isinstance(d.get("blocks"), list):
        d["blocks"] = []
    if not isinstance(d.get("objects"), list):
        d["objects"] = []
    seen = _ids(d)
    _norm_columns(d["page"].get("columns"))
    for _, b in walk(d):
        if b.get("type") == "break":
            _norm_columns(b.get("columns"))
        if not isinstance(b.get("id"), str) or not b["id"]:
            b["id"] = _new_id(seen)
        if isinstance(b.get("runs"), list):
            b["runs"] = norm_runs(b["runs"])
    if not d["blocks"]:  # 빈 문서도 칠 자리는 하나 있다
        d["blocks"] = [{"id": _new_id(seen), "type": "p", "runs": []}]
    # 미주 묶음 - 미주가 있으면 본문 맨 끝에 하나(있던 것은 그 id 를 지켜 옮긴다), 없으면 뺀다. 묶음 앞에는 칠 문단이 있게(편집기 syncEndnotes 와 같다)
    old = [b for b in d["blocks"] if isinstance(b, dict) and b.get("type") == "endnotes"]
    if old or endnotes(d):
        rest = [b for b in d["blocks"] if not (isinstance(b, dict) and b.get("type") == "endnotes")]
        if endnotes(d):
            if not rest or not (isinstance(rest[-1], dict) and isinstance(rest[-1].get("runs"), list)):
                rest.append({"id": _new_id(seen), "type": "p", "runs": []})
            rest.append({"id": old[0]["id"], "type": "endnotes"} if old else {"id": "endnotes" if "endnotes" not in seen else _new_id(seen, "en"), "type": "endnotes"})
        d["blocks"] = rest or [{"id": _new_id(seen), "type": "p", "runs": []}]
    # 매인 문단이 지워진 개체 - 버리지 않고 첫 문단에 다시 맨다(문단이 하나도 없으면 그대로 두고 validate 가 알린다)
    ok = anchors(d)
    for o in d["objects"]:
        if isinstance(o, dict) and ok and o.get("anchor") not in ok:
            o["anchor"] = ok[0]
    return d


def _check_runs(runs, where):
    if not isinstance(runs, list):
        return f"{where}: runs 는 목록"
    for r in runs:
        if not isinstance(r, dict) or not isinstance(r.get("t"), str):
            return f"{where}: 글 조각은 {{t: 글, …}}"
        for k in r:
            if k != "t" and k not in MARKS:
                return f"{where}: 모르는 서식 {k}"
        if "fn" in r and (not isinstance(r["fn"], str) or not r["fn"].strip() or len(r["fn"]) > 2000):
            return f"{where}: 각주(fn)는 글(1~2000자)"
        if "en" in r and (not isinstance(r["en"], str) or not r["en"].strip() or len(r["en"]) > 2000):
            return f"{where}: 미주(en)는 글(1~2000자)"
        for k, rk in (("fn", "fnr"), ("en", "enr")):
            if rk in r:
                rs = r[rk]
                if not (isinstance(rs, list) and rs and all(isinstance(x, dict) and isinstance(x.get("t"), str) and set(x) <= {"t", *NOTE_MARKS} for x in rs)) or "".join(x["t"] for x in rs) != r.get(k):
                    return f"{where}: {rk} 는 {k} 글과 같은 글의 조각 목록(서식 {', '.join(NOTE_MARKS)})"
        if "img" in r:
            e = _check_img(r["img"], r["t"])
            if e:
                return f"{where}: {e}"
        if "ref" in r:
            f = r["ref"]
            if not (isinstance(f, dict) and isinstance(f.get("to"), str) and 1 <= len(f["to"]) <= 40 and set(f) <= {"to", "show"} and f.get("show", "text") in REF_SHOW) or r["t"] != OBJ:
                return f"{where}: 상호 참조 ref 는 {{to: 책갈피 이름 | 블록 id, show?: text | page | label}} 이고 글은 OBJ 한 글자"
        if "seq" in r and (not isinstance(r["seq"], str) or not SEQ_RE.match(r["seq"]) or r["t"] != OBJ):
            return f"{where}: 캡션 번호 seq 는 이름(글자로 시작 20자 이하)이고 글은 OBJ 한 글자"
        if "cm" in r and (not isinstance(r["cm"], str) or not CM_RE.match(r["cm"])):
            return f"{where}: 댓글 표지(cm)는 공백으로 이은 id 글"
        if "caps" in r and r["caps"] not in ("all", "small"):
            return f"{where}: caps = all | small"
        if "sp" in r and not (isinstance(r["sp"], (int, float)) and not isinstance(r["sp"], bool) and -20 <= r["sp"] <= 100):
            return f"{where}: 자간 sp 는 -20~100(pt)"
        if "uc" in r and not (isinstance(r["uc"], str) and re.fullmatch(r"#[0-9a-fA-F]{6}", r["uc"])):
            return f"{where}: 밑줄 색 uc 는 #RRGGBB"
    return None


def cm_ids(doc):
    """본문 · 표 칸 · 글 상자에 달린 댓글 표지 id 전부(머리말·꼬리말은 댓글을 받지 않는다)."""
    out = set()
    for path, b in walk(doc):
        if path and path[0] in ("header", "footer"):
            continue
        for r in b.get("runs") or [] if isinstance(b.get("runs"), list) else []:
            if isinstance(r, dict) and isinstance(r.get("cm"), str):
                out.update(r["cm"].split())
    return out


def _check_comments(cs):
    """댓글 스레드 목록(공용 nexa-comments.js 형식) - [{id, author, at, text, resolved?, replies?: [{id, author, at, text}], anchor?}]."""
    if not isinstance(cs, list):
        return "comments 는 목록"
    seen = set()
    for k, t in enumerate(cs):
        w = f"comments[{k}]"
        items = [t] + (t.get("replies") if isinstance(t, dict) and isinstance(t.get("replies"), list) else [])
        if not isinstance(t, dict) or ("replies" in t and not isinstance(t["replies"], list)):
            return f"{w}: 댓글은 {{id, author, at, text, replies?}}"
        for x in items:
            if not isinstance(x, dict) or not isinstance(x.get("id"), str) or not ID_RE.match(x["id"]):
                return f"{w}: id 는 글(영문 · 숫자 · _ - 40자)"
            if x["id"] in seen:
                return f"{w}: id 중복 {x['id']}"
            seen.add(x["id"])
            if not isinstance(x.get("text"), str) or len(x["text"]) > 20000:
                return f"{w}: text 는 글(20000자 이하)"
            for key in ("author", "at"):
                if key in x and not isinstance(x[key], str):
                    return f"{w}: {key} 는 글"
        if "anchor" in t and not isinstance(t["anchor"], dict):
            return f"{w}: anchor 는 객체"
    return None


def _check_img(im, t):
    """글자처럼 놓인 그림 {src, w?, h?, alt?} - src 는 비지 않은 글, w·h 는 양수(mm 2000 이하), 조각의 글은 OBJ 한 글자."""
    pos = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v <= 2000  # noqa: E731
    if not isinstance(im, dict):
        return "그림 조각(img)은 {src, w?, h?, alt?}"
    if t != OBJ:
        return "그림 조각의 글(t)은 U+FFFC 한 글자"
    for k in im:
        if k not in ("src", "w", "h", "alt"):
            return f"그림 조각에 모르는 키 {k}"
    if not isinstance(im.get("src"), str) or not im["src"].strip():
        return "그림 조각은 src 가 있어야 한다"
    if ("w" in im and not pos(im["w"])) or ("h" in im and not pos(im["h"])):
        return "그림 조각의 w·h 는 양수(mm)"
    if "alt" in im and not isinstance(im["alt"], str):
        return "그림 조각의 alt 는 글"
    return None


def _check_columns(c, where):
    """단 설정 {count 1~4, gap(mm 0~50)?, line(단 사이 구분선)?, widths(단마다 너비 비율)?} - 문서(page.columns)와 구역 나누기(break kind section 의 columns)가 같이 쓴다."""
    if not isinstance(c, dict) or not isinstance(c.get("count"), int) or isinstance(c.get("count"), bool) or not 1 <= c["count"] <= 4:
        return f"{where}: columns = {{count: 1~4, gap?: mm}}"
    if "gap" in c and (not isinstance(c["gap"], (int, float)) or isinstance(c["gap"], bool) or not 0 <= c["gap"] <= 50):
        return f"{where}: 단 간격 gap 은 mm(0~50)"
    if "line" in c and not isinstance(c["line"], bool):
        return f"{where}: 단 사이 구분선 line 은 true/false"
    if "widths" in c and c["count"] > 1:  # 단마다 너비 비율(PG-101) - 단 수만큼의 양수, 어느 단도 단 자리(본문 - 간격)의 15% 보다 좁지 않게. 1단이면 보지 않는다(정규화가 지운다)
        w = c["widths"]
        if not isinstance(w, list) or len(w) != c["count"] or any(not isinstance(x, (int, float)) or isinstance(x, bool) or not 0 < x <= 1000 for x in w):
            return f"{where}: 단 너비 비율 widths 는 단 수({c['count']}개)만큼의 양수 목록"
        if min(w) / sum(w) < 0.15 - 1e-9:
            return f"{where}: 단 너비 비율 widths - 어느 단도 15% 보다 좁을 수 없다"
    return None


def col_ratio(c):
    """단 너비 비율 - 단이 여럿이고 단 수만큼의 양수이며 모두 같지는 않을 때만 그 목록, 아니면 None(같은 너비). page-render.js colRatio 와 같은 규칙."""
    if not isinstance(c, dict) or not isinstance(c.get("count"), int) or c["count"] < 2:
        return None
    w = c.get("widths")
    if not isinstance(w, list) or len(w) != c["count"] or any(not isinstance(x, (int, float)) or isinstance(x, bool) or x <= 0 for x in w) or len(set(w)) == 1:
        return None
    return list(w)


def _norm_columns(c):
    """정규화 - 1단이거나 모두 같은 비율이면 widths 를 지운다(같은 너비 = widths 없음)."""
    if isinstance(c, dict) and "widths" in c and isinstance(c.get("count"), int):
        w = c["widths"]
        if c["count"] < 2 or (isinstance(w, list) and len(w) == c["count"] and w and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in w) and len(set(w)) == 1):
            del c["widths"]


def columns_of(doc):
    """구역별 단 설정 - [(시작 블록 색인, {count, gap, widths?})]. 첫 구역 = page.columns(없으면 1단), 구역 나누기 블록 뒤부터 그 블록의 columns."""
    page = doc.get("page") or {}
    norm = lambda c: {"count": c.get("count", 1) if isinstance(c, dict) else 1, "gap": c.get("gap", 8) if isinstance(c, dict) else 8, **({"widths": col_ratio(c)} if col_ratio(c) else {})}  # noqa: E731
    out = [(0, norm(page.get("columns")))]
    for k, b in enumerate(doc.get("blocks") or []):
        if isinstance(b, dict) and b.get("type") == "break" and b.get("kind") == "section":
            out.append((k + 1, norm(b.get("columns"))))
    return out


def _check_blocks(bs, where, styles, depth=0):
    if not isinstance(bs, list):
        return f"{where}: blocks 는 목록"
    for b in bs:
        if not isinstance(b, dict):
            return f"{where}: 블록은 객체"
        w = f"{where} {b.get('id')}"
        if b.get("type") not in BLOCK_TYPES:
            return f"{w}: 모르는 블록 종류 {b.get('type')}"
        if "style" in b and b["style"] not in styles:
            return f"{w}: 없는 스타일 {b['style']}"
        if "align" in b and b["align"] not in ALIGN:
            return f"{w}: align = {' | '.join(ALIGN)}"
        t = b["type"]
        if t == "p":
            e = _check_runs(b.get("runs"), w)
            if e:
                return e
            if "bm" in b and not (isinstance(b["bm"], str) and BM_RE.match(b["bm"])):
                return f"{w}: 책갈피 bm 은 글자나 _ 로 시작하는 40자 이하 이름(글자 · 숫자 · _)"
            for k, (lo, hi) in PARA_NUM.items():
                if k in b and not (isinstance(b[k], (int, float)) and not isinstance(b[k], bool) and lo <= b[k] <= hi):
                    return f"{w}: {k} 는 {lo}~{hi} 의 수"
            for k in PARA_FLAG:
                if k in b and b[k] is not True:
                    return f"{w}: {k} = true(끄려면 필드를 뺀다)"
            if "list" in b:  # 목록은 문단의 속성이다(Word 의 번호 매기기와 같다) - 이어진 목록 문단이 한 목록
                ls = b["list"]
                if not isinstance(ls, dict) or ls.get("kind") not in LIST_KINDS:
                    return f"{w}: 목록 kind = {' | '.join(LIST_KINDS)}"
                if not isinstance(ls.get("level", 0), int) or isinstance(ls.get("level", 0), bool) or not 0 <= ls.get("level", 0) <= 8:
                    return f"{w}: 목록 level 은 0~8"
                if "fmt" in ls and ls["fmt"] not in NUM_FMTS:
                    return f"{w}: 목록 fmt = {' | '.join(NUM_FMTS)}"
                if "pat" in ls and not (isinstance(ls["pat"], str) and PAT_RE.match(ls["pat"]) and "%" in ls["pat"]):
                    return f"{w}: 목록 pat 은 %1~%9 가 든 20자 이하 글(예: \"%1)\")"
                if "start" in ls and not (isinstance(ls["start"], int) and not isinstance(ls["start"], bool) and 0 <= ls["start"] <= 9999):
                    return f"{w}: 목록 start 는 0~9999"
                if "bullet" in ls and not (isinstance(ls["bullet"], str) and 1 <= len(ls["bullet"]) <= 2 and ls["bullet"].strip()):
                    return f"{w}: 목록 bullet 은 1~2 글자"
                for k in ("multi", "cont", "restart", "done"):
                    if k in ls and not isinstance(ls[k], bool):
                        return f"{w}: 목록 {k} 는 true/false"
        elif t == "table":
            if depth:
                return f"{w}: 표 안의 표는 지원하지 않는다"
            cols, rows = b.get("cols"), b.get("rows")
            if not isinstance(cols, list) or not cols or any(not isinstance(c, (int, float)) or c <= 0 for c in cols):
                return f"{w}: cols 는 양수 너비 목록"
            if not isinstance(rows, list) or not rows:
                return f"{w}: rows 는 비지 않은 목록"
            if b.get("border", "all") not in ("all", "none", "inner-v"):
                return f"{w}: 표 border = all | none | inner-v"
            num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)  # noqa: E731
            if "width" in b and not (num(b["width"]) and 10 <= b["width"] <= 100):
                return f"{w}: 표 width 는 10~100(본문 너비의 %)"
            hexc = lambda x: isinstance(x, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", x) is not None  # noqa: E731
            ln = b.get("line")  # 표의 선 - 색 · 굵기(pt). 적지 않으면 기본(.5pt 회색)
            if ln is not None and (not isinstance(ln, dict) or any(k not in ("c", "w") for k in ln) or ("c" in ln and not hexc(ln["c"])) or ("w" in ln and not (num(ln["w"]) and 0.25 <= ln["w"] <= 6))):
                return f"{w}: 표 line = {{c: #RRGGBB, w: 0.25~6(pt)}}"
            if "pad" in b and not (num(b["pad"]) and 0 <= b["pad"] <= 10):
                return f"{w}: 표 pad 는 0~10(mm · 칸 여백)"
            if "indent" in b and not (num(b["indent"]) and 0 < b["indent"] <= 100):
                return f"{w}: 표 indent 는 0 초과 100 이하(mm · 왼쪽에서 들여쓰기 - 없애려면 필드를 뺀다)"
            if "band" in b and b["band"] is not True:
                return f"{w}: 표 band = true(줄무늬 - 끄려면 필드를 뺀다)"
            if "headFill" in b and not hexc(b["headFill"]):
                return f"{w}: 표 headFill = #RRGGBB(머리글 행 바탕)"
            for row in rows:
                if not isinstance(row, dict) or not isinstance(row.get("cells"), list):
                    return f"{w}: 행은 {{id, cells}}"
                if "h" in row and not (num(row["h"]) and row["h"] > 0):
                    return f"{w}: 행 h 는 양수(mm · 최소 높이)"
                if "cantSplit" in row and row["cantSplit"] is not True:
                    return f"{w}: 행 cantSplit = true(행을 쪽에서 나누지 않음 - Word · 끄려면 필드를 뺀다)"
                span = 0
                for c in row["cells"]:
                    if not isinstance(c, dict):
                        return f"{w}: 셀은 객체"
                    cs, rs = c.get("colspan", 1), c.get("rowspan", 1)
                    if not isinstance(cs, int) or not isinstance(rs, int) or cs < 1 or rs < 1:
                        return f"{w}: colspan·rowspan 은 1 이상의 정수"
                    if c.get("valign", "top") not in ("top", "middle", "bottom"):
                        return f"{w}: 칸 valign = top | middle | bottom"
                    if "pad" in c and not (num(c["pad"]) and 0 <= c["pad"] <= 10):
                        return f"{w}: 칸 pad 는 0~10(mm · 그 칸의 여백 - 표의 칸 여백을 따르려면 필드를 뺀다)"
                    pd = c.get("pads")  # 네 변이 다른 칸 여백(mm) - 있으면 pad 보다 먼저
                    if pd is not None and not (isinstance(pd, dict) and set(pd) == {"t", "r", "b", "l"} and all(num(x) and 0 <= x <= 10 for x in pd.values())):
                        return f"{w}: 칸 pads = {{t, r, b, l}}(mm 0~10 - 네 변 모두)"
                    if c.get("dir", "vert") != "vert":
                        return f"{w}: 칸 dir = vert(세로쓰기 - 위에서 아래 · 오른쪽 줄부터)"
                    bd = c.get("border")
                    side_ok = lambda v: v in ("none", "thick") or (isinstance(v, dict) and all(k in ("w", "c", "dash") for k in v) and ("w" not in v or (num(v["w"]) and 0.25 <= v["w"] <= 6))  # noqa: E731
                                                                    and ("c" not in v or hexc(v["c"])) and v.get("dash", "solid") in ("solid", "dash", "dot", "double"))
                    if bd is not None and (not isinstance(bd, dict) or any(k not in ("top", "right", "bottom", "left") or not side_ok(v) for k, v in bd.items())):
                        return f"{w}: 칸 border = {{top|right|bottom|left: none | thick | {{w(pt 0.25~6), c(#RRGGBB), dash(solid|dash|dot|double)}}}}(적지 않은 변은 표의 테두리 그대로)"
                    span += cs
                    e = _check_blocks(c.get("blocks", []), w, styles, depth + 1)
                    if e:
                        return e
                if span > len(cols):
                    return f"{w}: 행의 칸 수({span})가 열 수({len(cols)})를 넘는다"
        elif t == "image":
            if not isinstance(b.get("src"), str) or not b["src"]:
                return f"{w}: 그림은 src 필요"
        elif t == "toc":  # 자동 목차 - 본문 맨 위 단계에서만
            if depth or where != "본문":
                return f"{w}: 목차(toc)는 본문 맨 위 단계에만"
            if "levels" in b and not (isinstance(b["levels"], int) and not isinstance(b["levels"], bool) and 1 <= b["levels"] <= 6):
                return f"{w}: 목차 levels 는 1~6"
            if "title" in b and not (isinstance(b["title"], str) and len(b["title"]) <= 100):
                return f"{w}: 목차 title 은 100자 이하 글"
        elif t == "endnotes":  # 미주 묶음 - 본문 맨 위 단계에서만(표 칸·머리말·글 상자 안 금지 - validate 가 머리말·개체 쪽도 본다). 자리는 normalize 가 맨 끝으로
            if depth or where != "본문":
                return f"{w}: 미주 묶음(endnotes)은 본문 맨 위 단계에만"
            if sum(1 for x in bs if isinstance(x, dict) and x.get("type") == "endnotes") > 1:
                return f"{w}: 미주 묶음(endnotes)은 하나만"
        elif t == "break":
            if b.get("kind", "page") not in ("page", "column", "section"):
                return f"{w}: 나누기 kind = page | column | section"
            if "columns" in b:
                e = _check_columns(b["columns"], w)
                if e or b.get("kind") != "section":
                    return e or f"{w}: columns 는 구역 나누기(kind section)에만"
    return None


def _check_objects(objs, anchor_ids, styles):
    if objs is None:
        return None
    if not isinstance(objs, list):
        return "objects 는 목록"
    num = lambda v, lo, hi: isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi  # noqa: E731
    for o in objs:
        if not isinstance(o, dict):
            return "개체는 객체"
        w = f"개체 {o.get('id')}"
        is_img = o.get("type") == "image"  # 떠 있는 그림 - 자리·크기·앞뒤는 도형과 같은 필드, 모양 대신 src
        if o.get("type") not in ("shape", "image"):
            return f"{w}: 모르는 개체 종류 {o.get('type')}"
        if is_img and (not isinstance(o.get("src"), str) or not o["src"]):
            return f"{w}: 그림 개체는 src 가 있어야 한다"
        if is_img and "blocks" in o:
            return f"{w}: 그림 개체에는 글을 넣을 수 없다"
        if o.get("wrap", "none") not in ("none", "topbottom", "square") or ("wrap" in o and not is_img):
            return f"{w}: wrap = none | topbottom(위아래로 글을 밀어낸다) | square(글이 옆으로 흐른다) - 그림 개체만 · rel para 일 때"
        if o.get("side", "left") not in ("left", "right") or ("side" in o and not is_img):
            return f"{w}: side = left | right(wrap square 인 그림이 놓이는 쪽)"
        if not is_img and o.get("shape") not in OBJ_SHAPES:
            return f"{w}: shape = {' | '.join(OBJ_SHAPES)}"
        if o.get("anchor") not in anchor_ids:
            return f"{w}: anchor 는 본문 문단의 id"
        if o.get("rel", "page") not in ("page", "para"):
            return f"{w}: rel = page | para"
        if not num(o.get("x"), -1000, 2000) or not num(o.get("y"), -1000, 2000):
            return f"{w}: x·y(mm)"
        if not num(o.get("w"), 0, 2000) or not num(o.get("h"), 0, 2000) or (o["w"] == 0 and o["h"] == 0):
            return f"{w}: w·h(mm, 둘 다 0 은 안 됨)"
        fe = shape_style.check_fill(o.get("fill"), lambda c: True)  # 색(글 - 토큰 · #색) 또는 그라데이션
        if fe:
            return f"{w}: {fe}"
        ln = o.get("line")
        if ln is not None and (not isinstance(ln, dict) or ("c" in ln and not isinstance(ln["c"], str)) or ("w" in ln and not num(ln["w"], 0, 20)) or ln.get("dash", "solid") not in OBJ_DASH):
            return f"{w}: line = {{c, w(pt 0~20), dash: {' | '.join(OBJ_DASH)}}}"
        if "border" in o:  # 그림 테두리 - 그림 개체만(도형은 line) · 구조는 line 과 같다(shape_style.check_line)
            if not is_img:
                return f"{w}: border 는 그림 개체만(도형의 선은 line)"
            be = shape_style.check_line(o["border"], lambda c: bool(c))  # 색(글 - 토큰 · #색)
            if be:
                return f"{w}: border: {be}"
        if any(k in o for k in shape_style.FX_KEYS):  # 효과 - 그림(round · circle · softEdge · frame · glow) · 닫힌 도형(glow · softEdge - 0.26.63) · 수준 1~3 · 색 · 액자 두께(shape_style.check_effect)
            if not is_img and o.get("shape") in OBJ_LINES:
                return f"{w}: effect 는 그림 · 닫힌 도형만(선·화살표에는 쓰지 않는다)"
            ee = shape_style.check_effect(o, w, shape=not is_img)
            if ee:
                return ee
        if "tone" in o:  # 그림 톤(gray · blur · dim · sepia - 0.26.63 · 슬라이드 그림과 같은 표기 · shape_style.check_tone) - 그림 개체만
            if not is_img:
                return f"{w}: tone 은 그림 개체만(도형에는 쓰지 않는다)"
            te = shape_style.check_tone(o, w)
            if te:
                return te
        if "crop" in o:  # 그림 자르기([왼, 위, 오른, 아래] 비율) - 그림 개체만 · 슬라이드 그림과 같은 표기(shape_style.check_crop)
            if not is_img:
                return f"{w}: crop 은 그림 개체만(도형에는 쓰지 않는다)"
            ce = shape_style.check_crop(o, w)
            if ce:
                return ce
        if "head" in o:  # 화살표 머리 방향(none · start · end · both) - 화살표 도형만 · 슬라이드 화살표와 같은 표기(shape_style.check_head)
            if is_img or o.get("shape") != "arrow":
                return f"{w}: head 는 화살표(shape arrow)만"
            he = shape_style.check_head(o, w)
            if he:
                return he
        if "arrowStart" in o or "arrowEnd" in o:  # 화살촉 종류 · 크기(0.26.62 - 선 · 화살표만 · 슬라이드와 같은 표기 · shape_style.check_arrows)
            if is_img or o.get("shape") not in OBJ_LINES:
                return f"{w}: arrowStart · arrowEnd 는 선 · 화살표만"
            ae = shape_style.check_arrows(o, w)
            if ae:
                return ae
        if o.get("z", "front") not in ("front", "behind"):
            return f"{w}: z = front | behind"
        if o.get("valign", "top") not in ("top", "middle", "bottom"):
            return f"{w}: valign = top | middle | bottom"
        if "pad" in o and not num(o["pad"], 0, 50):
            return f"{w}: pad(mm 0~50)"
        # 회전 · 둥근 모서리 · 그림자 - 슬라이드 요소의 rot · radius · shadow 와 같은 뜻(선·화살표에는 없다 - 기울기는 flip)
        lined = o.get("shape") in OBJ_LINES
        if "rot" in o and (lined or not num(o["rot"], -3600, 3600)):
            return f"{w}: rot(도 · 시계 방향 · 선·화살표에는 쓰지 않는다)"
        for fk in ("flipH", "flipV"):  # 좌우 · 상하 뒤집기(0.26.59 - 슬라이드와 같은 필드 · 켤 때만 true · 선·화살표의 기울기는 flip)
            if fk in o and (lined or o[fk] is not True):
                return f"{w}: {fk} = true(닫힌 도형 · 글 상자 · 그림만 · 선·화살표는 flip)"
        if "link" in o:  # 개체 링크(0.26.61 - 슬라이드 요소 link 와 같은 표기 · shape_style.check_link) - 선 · 화살표에는 없다
            if lined:
                return f"{w}: link 는 선·화살표에는 쓰지 않는다"
            le = shape_style.check_link(o["link"], w)
            if le:
                return le
        if "radius" in o and (o.get("shape") not in ("rect", "round") or not num(o["radius"], 0, 1000)):
            return f"{w}: radius(mm 0~1000 · rect | round 만)"
        if "opacity" in o and (not is_img or shape_style.check_opacity(o)):  # 그림 투명도(0~1) - 시트 그림과 같은 검사(shape_style.check_opacity)
            return f"{w}: opacity(0~1 · 그림 개체만 - 도형의 투명도는 색 #RRGGBBAA)"
        if "shadow" in o:  # true | {blur, dx, dy, color, alpha}(px · shape_style.check_shadow - 슬라이드 · 시트와 같은 표기)
            if lined:
                return f"{w}: shadow 는 선·화살표에는 쓰지 않는다"
            se = shape_style.check_shadow(o["shadow"], w)
            if se:
                return se
        if "blocks" in o:
            if o["shape"] in OBJ_LINES:
                return f"{w}: 선에는 글을 넣을 수 없다"
            e = _check_blocks(o["blocks"], w, styles, 1)
            if e:
                return e
    return None


def validate(doc):
    """형식이 맞으면 None, 아니면 첫 문제(글). 서버 저장·save_deck 검사가 쓴다."""
    if not isinstance(doc, dict) or doc.get("kind") != "page":
        return "페이지 문서 아님(kind = page)"
    page = doc.get("page")
    if not isinstance(page, dict):
        return "page(쪽 설정) 필요"
    size = page.get("size")
    if not (size in SIZES or (isinstance(size, dict) and all(isinstance(size.get(k), (int, float)) and 50 <= size[k] <= 2000 for k in ("w", "h")))):
        return f"용지 크기 = {' | '.join(SIZES)} 또는 {{w, h}}(mm)"
    if page.get("orient") not in ("portrait", "landscape"):
        return "방향 = portrait | landscape"
    m = page.get("margin")
    if not isinstance(m, dict) or any(not isinstance(m.get(k), (int, float)) or not 0 <= m[k] <= 150 for k in "trbl"):
        return "여백은 t·r·b·l(mm, 0~150)"
    if page.get("columns") is not None:
        e = _check_columns(page["columns"], "page")
        if e:
            return e
    styles = doc.get("styles")
    if not isinstance(styles, dict) or "body" not in styles:
        return "styles 에 body 필요"
    for name, st in styles.items():
        if not ID_RE.match(str(name)) or not isinstance(st, dict):
            return f"스타일 이름·형식: {name}"
        seen, cur = {name}, st
        while cur.get("based"):
            if cur["based"] not in styles:
                return f"스타일 {name}: 없는 기준 스타일 {cur['based']}"
            if cur["based"] in seen:
                return f"스타일 {name}: 기준 스타일이 돈다"
            seen.add(cur["based"])
            cur = styles[cur["based"]]
    e = _check_blocks(doc.get("blocks"), "본문", styles)
    if e:
        return e
    for part in ("header", "footer"):
        hb = page.get(part)
        if hb is not None:
            if not isinstance(hb, dict):
                return f"{part} 는 {{blocks}}"
            e = _check_blocks(hb.get("blocks", []), part, styles)
            if e:
                return e
    for var in HF_VARIANTS:
        hv = page.get(var)
        if hv is None:
            continue
        if not isinstance(hv, dict) or any(k not in ("header", "footer", "number") for k in hv) or ("number" in hv and not isinstance(hv["number"], bool)):
            return f"page.{var} = {{header?: {{blocks}}, footer?: {{blocks}}{', number?: true/false' if var == 'first' else ''}}}"
        if var != "first" and "number" in hv:
            return f"page.{var}: number 는 첫 쪽(first)만"
        for part in ("header", "footer"):
            hb = hv.get(part)
            if hb is not None:
                if not isinstance(hb, dict):
                    return f"page.{var}.{part} 는 {{blocks}}"
                e = _check_blocks(hb.get("blocks", []), part, styles)
                if e:
                    return e
    hexc = lambda x: isinstance(x, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", x) is not None  # noqa: E731
    isnum = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)  # noqa: E731
    if "bg" in page and not hexc(page["bg"]):
        return "쪽 배경 bg 는 #RRGGBB"
    pb = page.get("border")
    if pb is not None and not (isinstance(pb, dict) and set(pb) <= {"w", "c", "dash", "space", "from"} and isnum(pb.get("w")) and 0.25 <= pb["w"] <= 6 and hexc(pb.get("c"))
                               and pb.get("dash", "single") in PAGE_BORDER_DASH and (not isnum(pb.get("space", 0)) or 0 <= pb.get("space", 0) <= 31) and isnum(pb.get("space", 0)) and pb.get("from", "text") == "text"):
        return "쪽 테두리 border = {w: 0.25~6(pt), c: #RRGGBB, dash?: single | double | dot | dash, space?: 0~31(pt), from?: text}"
    ln = page.get("lineNum")
    if ln is not None and not (isinstance(ln, dict) and set(ln) <= {"by", "start", "restart", "dist"} and isinstance(ln.get("by"), int) and not isinstance(ln.get("by"), bool) and 1 <= ln["by"] <= 100
                               and (isinstance(ln.get("start", 1), int) and 1 <= ln.get("start", 1) <= 32767) and ln.get("restart", "section") in LNNUM_RESTART and isnum(ln.get("dist", 0)) and 0 <= ln.get("dist", 0) <= 50):
        return "줄 번호 lineNum = {by: 1~100, start?: 1~32767, restart?: section | continuous, dist?: 0~50(mm)}"
    num = page.get("number")
    if isinstance(num, dict):
        if "fmt" in num and num["fmt"] not in PAGE_NUM_FMTS:
            return f"쪽 번호 fmt = {' | '.join(PAGE_NUM_FMTS)}"
        if "start" in num and not (isinstance(num["start"], int) and not isinstance(num["start"], bool) and 0 <= num["start"] <= 9999):
            return "쪽 번호 start 는 0~9999"
        if "total" in num and not isinstance(num["total"], bool):
            return "쪽 번호 total 은 true/false"
    e = _check_objects(doc.get("objects"), set(anchors(doc)), styles)
    if e:
        return e
    if doc.get("comments") is not None:
        e = _check_comments(doc["comments"])
        if e:
            return e
    ids = [b.get("id") for _, b in walk(doc)]
    bad = [x for x in ids if not isinstance(x, str) or not ID_RE.match(x)]
    if bad:
        return f"id 형식 아님: {bad[0]!r}"
    dup = {x for x in ids if ids.count(x) > 1}
    if dup:
        return f"id 중복: {sorted(dup)[0]}"
    return None


def list_markers(blocks):
    """목록 문단의 머리 기호 {id: 글} - 번호는 이어진 목록 문단 안에서 단계별로 센다(목록이 끊기거나 restart 면 시작 값부터 · cont 면 끊기기 전 번호에 이어).
    화면 page-render.js markers 와 같은 규칙. 글머리 = bullet 또는 • ◦ ▪ 를 단계마다 돌려 쓰고, 번호 = list_fmt(fmt · pat · multi - 없으면 1. → a. → i. 차례)."""
    out, counts, fmts, prev, saved = {}, {}, {}, None, None
    for b in blocks or []:
        ls = b.get("list") if isinstance(b, dict) and b.get("type") == "p" else None
        if not ls:
            if prev is not None:
                saved = (counts, fmts)  # 끊기기 전 번호 - 다음 목록이 cont 면 이어 센다
            counts, fmts, prev = {}, {}, None
            continue
        lv = ls.get("level", 0)
        if prev is None and ls.get("cont") and saved:
            counts, fmts = dict(saved[0]), dict(saved[1])
        elif prev is None or ls.get("restart"):
            counts, fmts = {}, {}
        for k in [k for k in counts if k > lv]:  # 더 깊은 단계의 번호는 얕은 단계로 돌아오면 다시 센다
            del counts[k]
        if ls["kind"] == "number":
            counts[lv] = counts[lv] + 1 if lv in counts else ls.get("start", 1) if isinstance(ls.get("start"), int) else 1
            fmts[lv] = "decimal" if ls.get("multi") else ls.get("fmt") or LEVEL_FMTS[lv % 3]
            out[b["id"]] = list_label(ls, lv, counts, fmts)
        elif ls["kind"] == "check":
            out[b["id"]] = "☑" if ls.get("done") else "☐"
        else:
            out[b["id"]] = ls.get("bullet") or "•◦▪"[lv % 3]
        prev = ls
    return out


def list_pat(ls, lv):
    """번호 글 꼴(Word lvlText) - multi = "%1.%2." · pat · 없으면 "%{단계+1}." """
    if ls.get("multi"):
        return ".".join(f"%{k + 1}" for k in range(lv + 1)) + "."
    return ls.get("pat") or f"%{lv + 1}."


def list_label(ls, lv, counts, fmts):
    """번호 머리 글 - 꼴(list_pat)의 %k 를 k-1 단계의 번호(그 단계의 번호 꼴)로. 아직 세지 않은 윗 단계는 1."""
    return re.sub(r"%([1-9])", lambda m: fmt_num(counts.get(int(m.group(1)) - 1, 1), fmts.get(int(m.group(1)) - 1) or LEVEL_FMTS[(int(m.group(1)) - 1) % 3]), list_pat(ls, lv))


GANADA = "가나다라마바사아자차카타파하"
CHOSUNG = "ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ"


def fmt_num(n, fmt):
    """번호 n 을 꼴 fmt(NUM_FMTS)로 - 화면 page-render.js fmtNum 과 같다."""
    if fmt in ("lowerLetter", "upperLetter"):
        s = ""
        while n > 0:
            n, r = divmod(n - 1, 26)
            s = chr(97 + r) + s
        return s.upper() if fmt == "upperLetter" else s
    if fmt in ("lowerRoman", "upperRoman"):
        s = _number(n, 2)[:-1] if n > 0 else str(n)
        return s.upper() if fmt == "upperRoman" else s
    if fmt in ("ganada", "chosung") and n > 0:
        t = GANADA if fmt == "ganada" else CHOSUNG
        return t[(n - 1) % len(t)]
    if fmt == "decimalEnclosedCircle" and 1 <= n <= 20:
        return chr(0x2460 + n - 1)
    return str(n)


def page_label(n, fmt=None):
    """쪽 번호 글 - fmt(PAGE_NUM_FMTS)에 따라 1 · i · I · a · A · - 1 -. 화면 page.js pageLabel 과 같다."""
    if fmt == "dash":
        return f"- {n} -"
    return fmt_num(n, fmt) if fmt in ("lowerRoman", "upperRoman", "lowerLetter", "upperLetter") else str(n)


def _number(n, level):
    kind = level % 3
    if kind == 0:
        return f"{n}."
    if kind == 1:
        s = ""
        while n > 0:
            n, r = divmod(n - 1, 26)
            s = chr(97 + r) + s
        return s + "."
    out = ""
    for v, t in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out += t
            n -= v
    return out + "."


def resolve_style(doc, name):
    """스타일의 상속(based)을 풀어 한 벌로 - 없는 이름은 body. 화면 page-render.js 의 styleOf 와 같은 규칙."""
    styles = doc.get("styles") or DEFAULT_STYLES
    chain, cur, seen = [], name if name in styles else "body", set()
    while cur and cur in styles and cur not in seen:
        seen.add(cur)
        chain.append(styles[cur])
        cur = styles[cur].get("based")
    out = {}
    for st in reversed(chain):
        out.update({k: v for k, v in st.items() if k not in ("based", "name")})
    return out


def page_box(doc):
    """쪽 크기와 본문 영역(mm) - {w, h, t, r, b, l, cw, ch}."""
    page = {**DEFAULT_PAGE, **(doc.get("page") or {})}
    size = page["size"]
    w, h = SIZES[size] if size in SIZES else (size["w"], size["h"])
    if page.get("orient") == "landscape":
        w, h = h, w
    m = {**DEFAULT_PAGE["margin"], **(page.get("margin") or {})}
    return {"w": w, "h": h, **{k: m[k] for k in "trbl"}, "cw": w - m["l"] - m["r"], "ch": h - m["t"] - m["b"]}
