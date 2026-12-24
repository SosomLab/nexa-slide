# -*- coding: utf-8 -*-
"""페이지 문서(kind page) JSON → Word .docx - 표준 라이브러리 zip + XML 을 직접 쓴다(Word·Pages 에서 열린다).

    python3 studio/export_docx.py <id>              # → out/<id>.docx
    python3 studio/export_docx.py <id> --out x.docx

형식은 docs/dev/page-editor/design.md 3절. 대응: 쪽 설정 → sectPr · 스타일 → styles.xml(상속 basedOn) · 문단 → w:p(pStyle·정렬·들여쓰기) ·
글 조각 → w:r(rPr) · 목록(문단 속성) → numbering.xml 의 numPr · 표 → w:tbl(gridSpan·vMerge·머리글 행 반복) · 그림 → 글자처럼(inline) ·
쪽 나누기 → w:br · 머리말·꼬리말·쪽 번호(PAGE 필드) · 링크 · 윗주(w:ruby) ·
댓글(doc.comments + 글 조각 cm) → word/comments.xml · commentsExtended.xml(답글 · 해결) · people.xml + 본문 commentRangeStart/End · commentReference.
화면(page-render.js)과 같은 규칙을 쓴다: 스타일 풀기·목록 번호 꼴(1. a. i.)·쪽 상자는 page_doc.py 에 있고 화면은 그것과 맞춘다.
build(doc, …) 는 파일을 읽지 않는 순수 함수다(그림 바이트는 images 로 받는다) - 시험이 구조를 본다(tests/page_docx_test.py).
"""
import argparse
import hashlib
import io
import math
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import page_doc  # noqa: E402
import shape_style  # noqa: E402

TW = 1440 / 25.4      # mm → twip(1/20 pt)
EMU = 36000           # mm → EMU
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"')
PRST = {"rect": "rect", "round": "roundRect", "ellipse": "ellipse", "line": "line", "arrow": "line",
        "bracket-l": "leftBracket", "bracket-r": "rightBracket", "brace-l": "leftBrace", "brace-r": "rightBrace"}  # 개체 모양 → Word 기본 도형
DASH = shape_style.LN_DASH  # 선 모양 → a:prstDash(dash · dot 은 전과 같은 값 · 0.26.62 부터 슬라이드와 같은 9가지)
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
DEFAULT_FONTS = {"body": "맑은 고딕", "title": "맑은 고딕", "heading": "맑은 고딕", "mono": "Consolas"}
DEFAULT_COLORS = {"accent": "C8553D", "muted": "7A756D", "ink": "1F1F1F"}
UNDERLINE = {"double": "double", "dot": "dotted", "dash": "dash", "wave": "wave"}
# Word 형광(w:highlight) 색 - 이 색이면 형광으로, 아니면 음영(w:shd)으로 낸다(import_docx.HIGHLIGHT 의 거꾸로 + 검정)
HIGHLIGHT = {"ffff00": "yellow", "00ff00": "green", "00ffff": "cyan", "ff00ff": "magenta", "0000ff": "blue", "ff0000": "red", "000080": "darkBlue", "008080": "darkCyan",
             "008000": "darkGreen", "800080": "darkMagenta", "800000": "darkRed", "808000": "darkYellow", "808080": "darkGray", "c0c0c0": "lightGray", "000000": "black"}
JC = {"left": "left", "center": "center", "right": "right", "justify": "both", "distribute": "distribute"}
LIST_INDENT = 6  # mm - 화면 page-render.js 와 같다
IMG_TYPES = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif"}
# 스타일 → Word 내장 스타일 id · 이름(Word 의 탐색 창 · 자동 목차 · 스타일 갤러리가 알아본다 - 이름은 Word 가 제 언어로 보인다). 그 밖의 스타일은 키 그대로(사용자 스타일)
STYLE_ID = {"body": "Normal", "title": "Title", "quote": "Quote", "caption": "Caption", **{f"h{k}": f"Heading{k}" for k in range(1, 7)}}
STYLE_NAME = {"body": "Normal", "title": "Title", "quote": "Quote", "caption": "caption", **{f"h{k}": f"heading {k}" for k in range(1, 7)}}


def _sid(name):
    """스타일 키 → Word styleId(내장 스타일이면 그 id)"""
    return escape(STYLE_ID.get(name, name), {'"': "&quot;"})


def tw(mm):
    return int(round(mm * TW))


class Ctx:
    """토큰 → 값. fonts = {역할: 글꼴 이름} · colors = {토큰: RRGGBB}. 모르는 색 이름은 무시(검정)."""

    def __init__(self, fonts=None, colors=None, images=None, tz=None):
        self.tz = tz                   # 댓글 w:date 의 지역 시간대(None = 이 기기 - Word 와 같다 · 시험이 넣는다)
        self.fonts = {**DEFAULT_FONTS, **(fonts or {})}
        self.colors = {**DEFAULT_COLORS, **(colors or {})}
        self.images = images or {}     # src → (bytes, 너비 px, 높이 px)
        self.rels = []                 # (rId, type, target, external)
        self.media = {}                # 파일 이름 → bytes
        self.media_rid = {}            # (그림 바이트 sha256, 확장자) → 관계 id - 같은 그림은 media 파트 하나를 같이 쓴다(media_rel · 0.26.74)
        self.nums = []                 # numbering 인스턴스 [(numId, abstractId, 단계별 시작 값 9개)]
        self.abs = {}                  # 번호 꼴이 기본과 다른 목록 - 단계 꼴 9개(튜플) → abstractNum id(10 부터) · 글머리 글자 → (abstractNum id, numId)
        self.last_num = None           # 마지막 번호 목록 인스턴스(numId) - 앞 목록에 이어 매기기(list.cont)가 다시 쓴다
        self.pic = 0
        self.notes = []                # 각주 글(문서 순서) - 번호 = 색인 + 1(Word 의 각주 id 는 2 부터: 0·1 은 구분선)
        self.enotes = []               # 미주 글(문서 순서) - 각주와 같이 id 는 2 부터(0·1 은 구분선) · 번호 꼴은 settings 의 endnotePr(lowerRoman)
        self.no_notes = 0              # 0 보다 크면 각주·미주를 받지 않는 자리(머리말·꼬리말·글 상자 안) - 글 뒤에 [주: …] · [미주: …] 로 푼다
        self.sect = None               # 본문을 내보내는 동안의 구역 정보 {inner: 용지·여백, refs: 머리말·꼬리말 참조(첫 구역에만), cols: 지금 구역의 단, n: 낸 구역 수}
        self.objs = {}                 # 문단 id → 그 문단에 매인 개체들
        self.style_ids = set()
        self.width = None              # 지금 내보내는 블록들이 놓인 너비(mm) - 글자처럼 놓인 그림이 넘지 않게(_blocks 가 정한다)
        self.toc_marks = {}            # 목차가 가리키는 제목 문단 id → (_Toc 책갈피 이름, 책갈피 id) - 문서에 목차가 있을 때만
        self.toc_entries = []          # 목차 항목 [(블록 id, 수준, 글)] - page_doc.toc_entries(가장 깊은 목차 수준)
        self.toc_pages = {}            # 제목 블록 id → 쪽 번호 글(편집기가 넘겨 주면 PAGEREF 결과로 · 없으면 빈 결과 + updateFields)
        self.hf = 0                    # 머리말·꼬리말을 내보내는 중(자리 표시 {page} 등 → 필드)
        self.title = ""                # 문서 제목({title} 필드의 결과 글)
        self.bm_marks = {}             # 책갈피로 감쌀 문단 id → (이름, 책갈피 id) - 문단 bm · 상호 참조 · 문서 안 링크의 대상(page_doc.link_targets). 없으면 전과 바이트까지 같다
        self.doc = None                # 내보내는 문서(상호 참조 값 · 캡션 번호)
        self.seqs = {}                 # 캡션 번호 (블록 id, 조각 위치) → 번호(page_doc.seq_numbers)
        self.cur_bid = None            # 지금 내보내는 문단 id(_para 가 정한다 - 캡션 번호를 찾는다)
        self.label_marks = {}          # 레이블 참조의 대상 문단 id → (책갈피 이름, id) - 문단 머리부터 첫 캡션 번호까지 감싼다(REF 가 "그림 1"만 보이게)
        self.label_open = set()        # 지금 문단에서 아직 닫지 않은 레이블 책갈피
        self.cm = None                 # 댓글 - 문서에 스레드가 있을 때만 dict(_cm_prepare). None 이면 댓글 없는 문서와 바이트까지 같다

    def font(self, f):
        return self.fonts.get(f, f)

    def color(self, c):
        if not isinstance(c, str):
            return None
        if c in self.colors:
            return self.colors[c].lstrip("#").upper()
        m = re.fullmatch(r"#?([0-9a-fA-F]{6})([0-9a-fA-F]{2})?", c.strip())  # "#RRGGBBAA" = 색 부분만(DOCX 음영·글자색에는 투명도가 없다 - PG-194)
        if m:
            return m.group(1).upper()
        m = re.fullmatch(r"#?([0-9a-fA-F]{3})", c.strip())
        return "".join(ch * 2 for ch in m.group(1)).upper() if m else None

    def color_alpha(self, c):
        """색 → (RRGGBB, a:alpha 요소 글). "#RRGGBBAA" 의 끝 두 자리 = 불투명도(슬라이드와 같은 표기) - 불투명이면 요소 글은 빈 글"""
        m = re.fullmatch(r"#?([0-9a-fA-F]{6})([0-9a-fA-F]{2})", c.strip()) if isinstance(c, str) and c not in self.colors else None
        if not m:
            return self.color(c), ""
        a = round(int(m.group(2), 16) / 255 * 100000)
        return m.group(1).upper(), (f'<a:alpha val="{a}"/>' if a < 100000 else "")

    def rel(self, typ, target, external=False):
        rid = f"rId{len(self.rels) + 10}"
        self.rels.append((rid, typ, target, external))
        return rid

    def media_rel(self, raw, name):
        """그림 media 파트 + 관계 id - 바이트가 같은 그림(같은 확장자)은 처음 넣은 파트와 관계 id 를 다시 쓴다(0.26.74 - 같은 그림을 여러 번 놓아도 파일에 한 번).
        새 그림이면 전처럼 word/media/<name> 을 넣고 관계를 더한다 - 겹치는 그림이 없는 문서는 전과 바이트까지 같다."""
        key = (hashlib.sha256(raw).digest(), name.rsplit(".", 1)[-1])
        rid = self.media_rid.get(key)
        if rid is None:
            self.media[name] = raw
            rid = self.media_rid[key] = self.rel("http://schemas.openxmlformats.org/officeDocument/2006/relationships/image", f"media/{name}")
        return rid


def _rpr(m, ctx, style=False):
    """글자 속성 - m 은 글 조각(run)의 서식 또는 풀린 스타일. style=True 면 스타일의 키 이름(bold·italic·color·font·size)."""
    b, i = (m.get("bold"), m.get("italic")) if style else (m.get("b"), m.get("i"))
    font, size, color = m.get("font"), m.get("size"), (m.get("color") if style else m.get("c"))
    x = []
    if font:
        f = ctx.font(font)  # 글꼴 이름, 또는 {latin, ea} - 영문과 한글(동아시아) 글꼴을 따로 준다
        la, ea = (f.get("latin") or f.get("ea"), f.get("ea") or f.get("latin")) if isinstance(f, dict) else (f, f)
        la, ea = escape(str(la), {'"': "&quot;"}), escape(str(ea), {'"': "&quot;"})
        x.append(f'<w:rFonts w:ascii="{la}" w:hAnsi="{la}" w:eastAsia="{ea}" w:cs="{la}"/>')
    if b:
        x.append("<w:b/><w:bCs/>")
    if i:
        x.append("<w:i/><w:iCs/>")
    # rPr 안의 순서(스키마): rFonts → b → i → caps · smallCaps → strike · dstrike → color → spacing → sz → highlight → u → shd → vertAlign
    if not style and m.get("caps") in ("all", "small"):
        x.append("<w:caps/>" if m["caps"] == "all" else "<w:smallCaps/>")
    if not style and m.get("s"):
        x.append("<w:strike/>")
    elif not style and m.get("ds"):  # 이중 취소선
        x.append("<w:dstrike/>")
    c = ctx.color(color)
    if c:
        x.append(f'<w:color w:val="{c}"/>')
    if not style and isinstance(m.get("sp"), (int, float)) and not isinstance(m.get("sp"), bool) and m["sp"]:  # 자간(pt → 1/20 pt)
        x.append(f'<w:spacing w:val="{int(round(m["sp"] * 20))}"/>')
    if size:
        hp = int(round(float(size) * 2))
        x.append(f'<w:sz w:val="{hp}"/><w:szCs w:val="{hp}"/>')
    if not style:
        hl = ctx.color(m.get("hl"))
        word_hl = HIGHLIGHT.get(hl.lower()) if hl else None  # Word 형광 16색과 같은 색이면 형광(w:highlight), 아니면 음영(w:shd)
        if word_hl:
            x.append(f'<w:highlight w:val="{word_hl}"/>')
        if m.get("u"):
            uc = ctx.color(m.get("uc"))
            x.append(f'<w:u w:val="{UNDERLINE.get(m["u"], "single")}"' + (f' w:color="{uc}"' if uc else "") + "/>")
        if hl and not word_hl:
            x.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{hl}"/>')
        if m.get("sup") or m.get("sub"):
            x.append(f'<w:vertAlign w:val="{"superscript" if m.get("sup") else "subscript"}"/>')
    return "<w:rPr>" + "".join(x) + "</w:rPr>" if x else ""


def _text(t):
    """글 → w:t · 줄바꿈 w:br · 탭 w:tab."""
    out = []
    for part in re.split(r"(\n|\t)", t):
        if part == "\n":
            out.append("<w:br/>")
        elif part == "\t":
            out.append("<w:tab/>")
        elif part:
            out.append(f'<w:t xml:space="preserve">{escape(part)}</w:t>')
    return "".join(out)


def _note_body(t, rs, ctx, rels):
    """각주 · 미주 글 → 글 조각 XML. 서식 조각(fnr · enr)이 있으면 조각마다 서식 · 링크(문서 안 = w:anchor · 밖 = 그 부분의 관계 rels 에 더함), 없으면 전과 같은 한 조각."""
    if not rs:
        return f'<w:r><w:t xml:space="preserve">{escape(t)}</w:t></w:r>'
    out = []
    for r in page_doc.note_runs(rs):
        x = f'<w:r>{_rpr(r, ctx)}{_text(r["t"])}</w:r>'
        lk = r.get("link") if isinstance(r.get("link"), str) else None
        if lk and lk.startswith("#"):
            name = _anchor(ctx, lk[1:])
            if name:
                x = f'<w:hyperlink w:anchor="{escape(name)}" w:history="1">{x}</w:hyperlink>'
        elif lk:
            rid = f"rId{len(rels) + 1}"
            rels.append((rid, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", lk, True))
            x = f'<w:hyperlink r:id="{rid}" w:history="1">{x}</w:hyperlink>'
        out.append(x)
    return "".join(out)


def _anchor(ctx, to):
    """문서 안 링크 · 상호 참조의 대상 → 책갈피 이름(대상이 없으면 None)."""
    t = page_doc.ref_target(ctx.doc, to) if ctx.doc is not None else None
    mk = ctx.bm_marks.get(t.get("id")) if t is not None else None
    return mk[0] if mk else None


def _runs(runs, ctx):
    out, pos, bid = [], 0, ctx.cur_bid
    cs = ctx.cm["scope"] if ctx.cm else None  # 댓글 범위 - 이 블록 목록에서 그 댓글의 첫 표지 조각 앞에 RangeStart, 마지막 표지 조각 뒤에 RangeEnd + 참조
    for j, r in enumerate(runs or []):
        rpr = _rpr(r, ctx)
        at, pos = pos, pos + len(r.get("t") or "")
        im = r.get("img") if isinstance(r.get("img"), dict) else None
        if isinstance(r.get("ref"), dict):  # 상호 참조 - REF(글) · PAGEREF(쪽 번호) 필드. 결과 = 편집기가 그린 값(글은 대상 문단의 글 · 쪽은 넘겨받은 값)
            name, t = _anchor(ctx, r["ref"]["to"]), page_doc.ref_target(ctx.doc, r["ref"]["to"])
            page, lab = r["ref"].get("show") == "page", r["ref"].get("show") == "label"
            if lab and t is not None and t.get("id") in ctx.label_marks:
                name = ctx.label_marks[t.get("id")][0]
            val = (ctx.toc_pages.get(t.get("id"), "") if page else page_doc.block_text(ctx.doc, t, ctx.seqs, lab)) if t is not None else ""
            x = _field(f"{'PAGEREF' if page else 'REF'} {name} \\h", val, rpr) if name else f'<w:r>{rpr}<w:t xml:space="preserve">{escape(val or "[참조 없음]")}</w:t></w:r>'
        elif isinstance(r.get("seq"), str):  # 캡션 번호 - SEQ 필드(이름마다 문서 순서 번호)
            x = _field(f"SEQ {r['seq']} \\* ARABIC", str(ctx.seqs.get((bid, at), 1)), rpr)
            if bid in ctx.label_open:  # 레이블 책갈피는 첫 캡션 번호 뒤에서 닫는다
                ctx.label_open.discard(bid)
                x += f'<w:bookmarkEnd w:id="{ctx.label_marks[bid][1]}"/>'
        elif im:  # 글자처럼 놓인 그림 - 문단 안 그 자리의 wp:inline(그림 블록과 같은 run). 너비는 지금 칸·본문 너비를 넘지 않게
            x = _pic_run(im.get("src") or "", im.get("w"), im.get("h"), im.get("alt"), ctx, getattr(ctx, "width", None) or 1000) or                 f'<w:r><w:rPr><w:color w:val="999999"/></w:rPr><w:t>[그림 없음: {escape(str(im.get("src") or ""))}]</w:t></w:r>'
        elif r.get("ruby"):  # 윗주(루비) - 본문 글 위에 작은 글
            hps = int(round(float(r.get("size") or 10.5)))  # 윗주 크기 = 본문의 절반(반 포인트 단위라 pt 값 그대로)
            x = (f'<w:r>{rpr}<w:ruby><w:rubyPr><w:rubyAlign w:val="center"/><w:hps w:val="{hps}"/><w:hpsRaise w:val="{hps * 2 - 2}"/><w:hpsBaseText w:val="{hps * 2}"/>'
                 f'<w:lid w:val="ko-KR"/></w:rubyPr><w:rt><w:r><w:rPr><w:sz w:val="{hps}"/></w:rPr><w:t>{escape(str(r["ruby"]))}</w:t></w:r></w:rt>'
                 f'<w:rubyBase><w:r>{rpr}{_text(r["t"])}</w:r></w:rubyBase></w:ruby></w:r>')
        else:
            x = (_hf_fields(r["t"], rpr, ctx) if ctx.hf else None) or f'<w:r>{rpr}{_text(r["t"])}</w:r>'
        if r.get("fn"):  # 각주 - 이 글 조각 바로 뒤에 번호. 각주를 받지 않는 자리에서는 글로 푼다
            if ctx.no_notes:
                x += f'<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t xml:space="preserve">[주: {escape(str(r["fn"]))}]</w:t></w:r>'
            else:
                ctx.notes.append((str(r["fn"]), r.get("fnr")))
                x += f'<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteReference w:id="{len(ctx.notes) + 1}"/></w:r>'
        if r.get("en"):  # 미주 - 각주와 같은 자리(각주가 같이 걸리면 각주 번호 뒤). 글은 Word 가 문서 끝에 모은다(묶음 블록은 내보내지 않는다)
            if ctx.no_notes:
                x += f'<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t xml:space="preserve">[미주: {escape(str(r["en"]))}]</w:t></w:r>'
            else:
                ctx.enotes.append((str(r["en"]), r.get("enr")))
                x += f'<w:r><w:rPr><w:rStyle w:val="EndnoteReference"/><w:vertAlign w:val="superscript"/></w:rPr><w:endnoteReference w:id="{len(ctx.enotes) + 1}"/></w:r>'
        if isinstance(r.get("link"), str) and r["link"].startswith("#"):  # 문서 안 링크 - 책갈피로(대상이 없으면 글만)
            name = _anchor(ctx, r["link"][1:])
            if name:
                x = f'<w:hyperlink w:anchor="{escape(name)}" w:history="1">{x}</w:hyperlink>'
        elif r.get("link"):
            rid = ctx.rel("http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", str(r["link"]), True)
            x = f'<w:hyperlink r:id="{rid}" w:history="1">{x}</w:hyperlink>'
        if cs is not None:
            x = _cm_starts(ctx, cs, (cs["k"], j)) + x + _cm_ends(ctx, cs, (cs["k"], j))
        out.append(x)
    return "".join(out)


def _ppr(b, ctx, num=None, style_ids=None):
    """문단 속성 - 스타일 · 목록 · 정렬 · 들여쓰기(스타일에 있는 것은 스타일이 낸다 - 여기는 문단이 직접 정한 것만)."""
    # pPr 안의 순서(스키마): pStyle → keepNext → keepLines → numPr → shd → spacing → ind → jc
    x = []
    isnum = lambda k: isinstance(b.get(k), (int, float)) and not isinstance(b.get(k), bool)  # noqa: E731
    st = b.get("style")
    if st and (style_ids is None or st in style_ids) and st != "body":
        x.append(f'<w:pStyle w:val="{_sid(st)}"/>')
    if b.get("keepNext") is True:  # 다음 문단과 함께
        x.append("<w:keepNext/>")
    if b.get("keepLines") is True:  # 줄 나눔 금지(문단을 쪽에서 나누지 않는다)
        x.append("<w:keepLines/>")
    if num:
        x.append(f'<w:numPr><w:ilvl w:val="{num[1]}"/><w:numId w:val="{num[0]}"/></w:numPr>')
    fill = ctx.color(b.get("fill"))
    if fill:  # 문단 음영
        x.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>')
    sp = []  # 문단이 직접 정한 앞 · 뒤 간격(pt) · 줄 간격(고정 pt > 최소 pt > 배수 - 하나만)
    for k in ("before", "after"):
        if isnum(k) and b[k] >= 0:
            sp.append(f'w:{k}="{int(round(b[k] * 20))}"')
    if isnum("lineExact") and b["lineExact"] > 0:
        sp.append(f'w:line="{int(round(b["lineExact"] * 20))}" w:lineRule="exact"')
    elif isnum("lineMin") and b["lineMin"] > 0:
        sp.append(f'w:line="{int(round(b["lineMin"] * 20))}" w:lineRule="atLeast"')
    elif isnum("line") and b["line"] > 0:
        sp.append(f'w:line="{int(round(b["line"] * 240))}" w:lineRule="auto"')
    if sp:
        x.append("<w:spacing " + " ".join(sp) + "/>")
    ind = []
    if b.get("indent") is not None and not num:
        ind.append(f'w:left="{tw(b["indent"])}"')
    elif num and b.get("indent"):
        ind.append(f'w:left="{tw(b["indent"] + (num[1] + 1) * LIST_INDENT)}" w:hanging="{tw(LIST_INDENT)}"')
    if isnum("right") and b["right"]:  # 오른쪽 들여쓰기(mm)
        ind.append(f'w:right="{tw(b["right"])}"')
    if isnum("firstCh") and b["firstCh"]:  # 첫 줄 들여쓰기 · 내어쓰기(글자 - 1/100 글자 단위)
        ind.append(f'w:firstLineChars="{int(round(b["firstCh"] * 100))}"' if b["firstCh"] > 0 else f'w:hangingChars="{int(round(-b["firstCh"] * 100))}"')
    elif b.get("first") is not None:
        ind.append(f'w:firstLine="{tw(b["first"])}"' if b["first"] >= 0 else f'w:hanging="{tw(-b["first"])}"')
    if ind:
        x.append("<w:ind " + " ".join(ind) + "/>")
    if b.get("align") in JC:
        x.append(f'<w:jc w:val="{JC[b["align"]]}"/>')
    return "<w:pPr>" + "".join(x) + "</w:pPr>" if x else ""


def _para(b, ctx, num=None, style_ids=None):
    objs = "".join(_object(o, ctx) for o in ctx.objs.pop(b.get("id"), []))  # 이 문단에 매인 개체(도형·글 상자)는 문단 맨 앞의 떠 있는 그림으로
    pts = _cm_points(ctx, b.get("id")) if ctx.cm else ""  # 위치 없는 댓글(표지가 다 지워진 것) - 그 문단 머리에 점 범위로
    mk = ctx.toc_marks.get(b.get("id")) if b.get("id") else None  # 목차가 가리키는 제목 - _Toc 책갈피로 감싼다(PAGEREF · 링크의 대상)
    bs, be = (f'<w:bookmarkStart w:id="{mk[1]}" w:name="{mk[0]}"/>', f'<w:bookmarkEnd w:id="{mk[1]}"/>') if mk else ("", "")
    um = ctx.bm_marks.get(b.get("id")) if b.get("id") and ctx.bm_marks else None  # 책갈피(문단 bm · 상호 참조 · 문서 안 링크의 대상) - 목차 책갈피 안쪽에
    if um:
        bs, be = bs + f'<w:bookmarkStart w:id="{um[1]}" w:name="{escape(um[0])}"/>', f'<w:bookmarkEnd w:id="{um[1]}"/>' + be
    lm = ctx.label_marks.get(b.get("id")) if b.get("id") and ctx.label_marks else None  # 레이블 참조의 대상 - 머리부터 첫 캡션 번호까지(_runs 가 닫는다)
    if lm:
        bs += f'<w:bookmarkStart w:id="{lm[1]}" w:name="{escape(lm[0])}"/>'
        ctx.label_open.add(b.get("id"))
    ctx.cur_bid = b.get("id")
    body = _runs(b.get("runs"), ctx)
    if lm and b.get("id") in ctx.label_open:  # 캡션 번호가 없으면 문단 끝에서
        ctx.label_open.discard(b.get("id"))
        body += f'<w:bookmarkEnd w:id="{lm[1]}"/>'
    return f"<w:p>{_ppr(b, ctx, num, style_ids)}{bs}{objs}{pts}{body}{be}</w:p>"


# ---------------------------------------------------------------- 자동 목차(DOCX 충실도 12) - toc 블록 → 콘텐츠 컨트롤(docPartGallery "Table of Contents") 안의 TOC 필드 + 결과 문단
#   결과 문단 = 제목마다 TOC1~6 스타일 · 오른쪽 탭(점선 채움) · _Toc 책갈피로 가는 링크 + PAGEREF 필드. 쪽 번호 결과는 toc_pages(있으면 - 편집기의 쪽 나눔 값)로,
#   없으면 비워 두고 settings 의 updateFields 로 Word 가 열 때 갱신하게 한다(Word PDF 변환 경로는 render_docx.ps1 이 목차를 직접 갱신)
def _toc(b, ctx, width_mm):
    lv = b.get("levels") if isinstance(b.get("levels"), int) and 1 <= b["levels"] <= 6 else page_doc.TOC_LEVELS
    title = page_doc.TOC_TITLE if "title" not in b else str(b.get("title") or "")
    head = f'<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t xml:space="preserve">{escape(title)}</w:t></w:r></w:p>' if title else ""
    begin = (f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-{lv}" \\h \\z \\u </w:instrText></w:r>'
             '<w:r><w:fldChar w:fldCharType="separate"/></w:r>')
    end = '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    ps = []
    for bid, level, text in [e for e in ctx.toc_entries if e[1] <= lv]:
        name = ctx.toc_marks[bid][0]
        link = (f'<w:hyperlink w:anchor="{name}" w:history="1"><w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r><w:r><w:tab/></w:r>'
                + _field(f"PAGEREF {name} \\h", str(ctx.toc_pages.get(bid, ""))) + "</w:hyperlink>")
        ps.append(f'<w:p><w:pPr><w:pStyle w:val="TOC{level}"/><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{tw(width_mm)}"/></w:tabs></w:pPr>{begin if not ps else ""}{link}</w:p>')
    if ps:
        ps[-1] = ps[-1][:-len("</w:p>")] + end + "</w:p>"  # 필드 끝은 마지막 항목 문단 끝에(빈 문단을 더하지 않는다 - Word 와 같다)
    else:
        ps = [f"<w:p>{begin}{end}</w:p>"]
    return ('<w:sdt><w:sdtPr><w:docPartObj><w:docPartGallery w:val="Table of Contents"/><w:docPartUnique/></w:docPartObj></w:sdtPr><w:sdtContent>'
            + head + "".join(ps) + "</w:sdtContent></w:sdt>")


def _toc_styles(doc):
    """목차 스타일(문서에 같은 이름이 없을 때만) - TOC Heading(목차 제목 · 개요 수준 9 = 목차에 안 든다) · toc 1~6(5mm 씩 들여쓰기)."""
    have = set(doc.get("styles") or {})
    based = "Heading1" if "h1" in have else "Normal"
    out = []
    if "TOCHeading" not in have:
        out.append(f'<w:style w:type="paragraph" w:styleId="TOCHeading"><w:name w:val="TOC Heading"/><w:basedOn w:val="{based}"/><w:next w:val="Normal"/><w:uiPriority w:val="39"/>'
                   '<w:unhideWhenUsed/><w:qFormat/><w:pPr><w:outlineLvl w:val="9"/></w:pPr></w:style>')
    for k in range(1, 7):
        if f"TOC{k}" not in have:
            out.append(f'<w:style w:type="paragraph" w:styleId="TOC{k}"><w:name w:val="toc {k}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="39"/>'
                       f'<w:unhideWhenUsed/><w:pPr><w:spacing w:after="60"/><w:ind w:left="{tw((k - 1) * 5)}"/></w:pPr></w:style>')
    return "".join(out)


# ---------------------------------------------------------------- 댓글(Word comments) - 공용 nexa-comments.js 스레드 ↔ comments.xml · commentsExtended.xml · people.xml
#   Word id = 스레드 순서대로 0, 1, … (스레드 다음에 그 답글). 답글도 Word 처럼 같은 범위에 자기 RangeStart/End/참조를 둔다.
#   범위는 블록 목록(본문 · 표 칸 · 글 상자) 안에서 닫는다 - 표 칸 · 글 상자는 제 목록이라 바깥 범위와 섞이지 않는다. 한 id 는 처음 나온 목록에서만 낸다.
CM_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
CMX_REL = "http://schemas.microsoft.com/office/2011/relationships/commentsExtended"
PEOPLE_REL = "http://schemas.microsoft.com/office/2011/relationships/people"
CMID_REL = "http://schemas.microsoft.com/office/2016/09/relationships/commentsIds"
CMEX_REL = "http://schemas.microsoft.com/office/2018/08/relationships/commentsExtensible"
W16CID_NS = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:w16cid="http://schemas.microsoft.com/office/word/2016/wordml/cid" mc:Ignorable="w16cid"'
W16CEX_NS = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:w16cex="http://schemas.microsoft.com/office/word/2018/wordml/cex" mc:Ignorable="w16cex"'
CM_NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
         'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" mc:Ignorable="w14"')
W15_NS = ('xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml" mc:Ignorable="w15"')
CM_REF = '<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:commentReference w:id="{}"/></w:r>'


def _cm_prepare(doc, ctx):
    """문서의 댓글 스레드 → ctx.cm. 스레드가 없으면 None 그대로(댓글 없는 문서는 출력이 전과 같다)."""
    threads = [t for t in doc.get("comments") or [] if isinstance(t, dict) and isinstance(t.get("id"), str) and isinstance(t.get("text"), str)]
    if not threads:
        return
    items, wid = [], {}
    for t in threads:
        reps = [r for r in t.get("replies") or [] if isinstance(r, dict) and isinstance(r.get("text"), str)]
        wid[t["id"]] = [len(items) + k for k in range(1 + len(reps))]
        items += [(t, t)] + [(r, t) for r in reps]
    marked, boxed = set(), {}  # 본문 · 표 칸의 표지 / 글 상자 안의 표지(스레드 id → 그 글 상자가 매인 문단)
    for p, b in page_doc.walk(doc):
        if p and p[0] in ("header", "footer"):
            continue
        for r in b.get("runs") or [] if isinstance(b.get("runs"), list) else []:
            for i in r.get("cm").split() if isinstance(r, dict) and isinstance(r.get("cm"), str) else []:
                if p and p[0] == "objects":
                    o = next((x for x in doc.get("objects") or [] if x.get("id") == p[1]), None)
                    if o and o.get("anchor"):
                        boxed.setdefault(i, o["anchor"])
                else:
                    marked.add(i)
    texts = [b["id"] for p, b in page_doc.walk(doc) if not (p and p[0] in ("header", "footer", "objects")) and isinstance(b.get("runs"), list)]
    first = next((b["id"] for b in doc["blocks"] if isinstance(b.get("runs"), list)), texts[0] if texts else None)
    point = {}
    for t in threads:  # 표지가 본문 · 칸에 없는 스레드 - 글 상자 안에만 있으면 그 글 상자가 매인 문단 머리(Word 는 글 상자 안 댓글을 버린다 - 각주와 같은 취급),
        if t["id"] in marked:  # 아예 없으면(달린 글을 다 지웠다) 달 때의 문단(anchor.block) 머리, 없으면 본문 첫 문단 머리에 점 범위로
            continue
        if t["id"] in boxed:
            point.setdefault(boxed[t["id"]], []).append(t["id"])
            continue
        a = t.get("anchor") if isinstance(t.get("anchor"), dict) else {}
        at = a.get("block") if a.get("block") in texts else first
        if at:
            point.setdefault(at, []).append(t["id"])
    ctx.cm = {"items": items, "wid": wid, "point": point, "done": set(), "scope": None, "off": 0, "tz": ctx.tz}


def _cm_scope(ctx, blocks):
    """블록 목록 하나의 댓글 범위 - 댓글 id 마다 첫 · 마지막 표지 조각 자리(블록 순번, 조각 순번)."""
    if not ctx.cm or ctx.cm["off"]:
        return None
    first, last = {}, {}
    for k, b in enumerate(blocks or []):
        for j, r in enumerate(b.get("runs") or [] if b.get("type") == "p" else []):
            for i in (r.get("cm") or "").split() if isinstance(r.get("cm"), str) else []:
                if i in ctx.cm["wid"]:
                    first.setdefault(i, (k, j))
                    last[i] = (k, j)
    inv = lambda d: {p: sorted((i for i in d if d[i] == p), key=lambda i: ctx.cm["wid"][i][0]) for p in set(d.values())}  # noqa: E731
    return {"starts": inv(first), "ends": inv(last), "opened": set(), "k": None}


def _cm_starts(ctx, cs, at):
    out = []
    for i in cs["starts"].get(at, ()):
        if i in ctx.cm["done"]:  # 다른 목록(앞의 표 칸 등)에서 이미 낸 id - 같은 id 를 두 번 내지 않는다
            continue
        ctx.cm["done"].add(i)
        cs["opened"].add(i)
        out += [f'<w:commentRangeStart w:id="{n}"/>' for n in ctx.cm["wid"][i]]
    return "".join(out)


def _cm_ends(ctx, cs, at):
    out = []
    for i in cs["ends"].get(at, ()):
        if i in cs["opened"]:
            cs["opened"].discard(i)
            out += [f'<w:commentRangeEnd w:id="{n}"/>' + CM_REF.format(n) for n in ctx.cm["wid"][i]]
    return "".join(out)


def _cm_points(ctx, bid):
    out = []
    if ctx.cm["off"]:
        return ""
    for i in ctx.cm["point"].pop(bid, []):
        if i in ctx.cm["done"]:
            continue
        ctx.cm["done"].add(i)
        ns = ctx.cm["wid"][i]
        out += [f'<w:commentRangeStart w:id="{n}"/>' for n in ns] + [f'<w:commentRangeEnd w:id="{n}"/>' + CM_REF.format(n) for n in ns]
    return "".join(out)


def _cm_date(at, tz=None):
    """ISO 시각 → (w:date, dateUtc). Word 는 w:date 에 **지역 시각 + Z** 를 쓰고(KST 14:41 → 14:41:00Z) 정확한 UTC 는 commentsExtensible 의 dateUtc 에 둔다.
    tz = 지역 시간대(None = 이 기기). 시간대 없는 값은 UTC 로 본다. 못 읽으면 (None, None) - 속성을 쓰지 않는다."""
    import datetime as dt
    try:
        d = dt.datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    except ValueError:
        return None, None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    utc = d.astimezone(dt.timezone.utc)
    loc = utc.astimezone(tz) if tz is not None else utc.astimezone()
    return loc.strftime("%Y-%m-%dT%H:%M:%SZ"), utc.strftime("%Y-%m-%dT%H:%M:%SZ")


def _cm_parts(ctx):
    """{zip 이름: XML} - comments.xml · commentsExtended.xml · commentsIds.xml · commentsExtensible.xml · people.xml(Word 16 이 쓰는 꼴). 관계는 ctx.rel 로 더한다."""
    q = lambda s: escape(str(s), {'"': "&quot;"})  # noqa: E731
    cms, exs, last, people, pid, utcs = [], [], {}, [], [0], {}

    def para_id():
        pid[0] += 1
        return f"{0x10000000 + pid[0]:08X}"  # w14:paraId - 7FFFFFFF 보다 작은 16진 8자리, 이 문서에서 하나뿐
    for n, (it, t) in enumerate(ctx.cm["items"]):
        who = str(it.get("author") or "사용자")
        if who not in people:
            people.append(who)
        ini = "".join(w[0] for w in who.split())[:3]
        date, utcs[n] = _cm_date(it.get("at"), ctx.cm.get("tz"))
        ps = []
        for k, line in enumerate(str(it["text"]).replace("\r\n", "\n").split("\n")):
            ref = '<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:annotationRef/></w:r>' if k == 0 else ""
            body = _text(line)
            ps.append([para_id(), f'<w:pPr><w:pStyle w:val="CommentText"/></w:pPr>{ref}' + (f"<w:r>{body}</w:r>" if body else "")])
        last[n] = ps[-1][0]
        attrs = f'w:id="{n}" w:author="{q(who)}"' + (f' w:date="{date}"' if date else "") + (f' w:initials="{q(ini)}"' if ini else "")
        cms.append(f"<w:comment {attrs}>" + "".join(f'<w:p w14:paraId="{p}">{x}</w:p>' for p, x in ps) + "</w:comment>")
    for n, (it, t) in enumerate(ctx.cm["items"]):
        root = ctx.cm["wid"][t["id"]][0]
        parent = f' w15:paraIdParent="{last[root]}"' if it is not t else ""
        exs.append(f'<w15:commentEx w15:paraId="{last[n]}"{parent} w15:done="{1 if t.get("resolved") else 0}"/>')  # 해결 = 스레드와 그 답글 모두 done 1(Word 꼴)
    ctx.rel(CM_REL, "comments.xml")
    ctx.rel(CMX_REL, "commentsExtended.xml")
    ctx.rel(CMID_REL, "commentsIds.xml")
    ctx.rel(CMEX_REL, "commentsExtensible.xml")
    ctx.rel(PEOPLE_REL, "people.xml")
    n_all = range(len(ctx.cm["items"]))  # durableId = 마지막 문단 paraId(Word 도 우리 paraId 를 그대로 durableId 로 둔다)
    return {
        "word/comments.xml": XML + f"<w:comments {CM_NS}>" + "".join(cms) + "</w:comments>",
        "word/commentsExtended.xml": XML + f"<w15:commentsEx {W15_NS}>" + "".join(exs) + "</w15:commentsEx>",
        "word/commentsIds.xml": XML + f"<w16cid:commentsIds {W16CID_NS}>" + "".join(f'<w16cid:commentId w16cid:paraId="{last[n]}" w16cid:durableId="{last[n]}"/>' for n in n_all) + "</w16cid:commentsIds>",
        "word/commentsExtensible.xml": XML + f"<w16cex:commentsExtensible {W16CEX_NS}>" + "".join(
            f'<w16cex:commentExtensible w16cex:durableId="{last[n]}" w16cex:dateUtc="{utcs[n]}"/>' for n in n_all if utcs[n]) + "</w16cex:commentsExtensible>",
        "word/people.xml": XML + f"<w15:people {W15_NS}>" + "".join(f'<w15:person w15:author="{q(p)}"><w15:presenceInfo w15:providerId="None" w15:userId="{q(p)}"/></w15:person>' for p in people) + "</w15:people>",
    }


CM_TYPES = {"word/comments.xml": "comments", "word/commentsExtended.xml": "commentsExtended", "word/commentsIds.xml": "commentsIds",
            "word/commentsExtensible.xml": "commentsExtensible", "word/people.xml": "people"}


def _cm_styles(doc):
    """댓글 스타일(문서에 같은 이름이 없을 때만) - 참조 표시(문자) · 댓글 글(문단)."""
    have = set(doc.get("styles") or {})
    out = []
    if "CommentReference" not in have:
        out.append('<w:style w:type="character" w:styleId="CommentReference"><w:name w:val="annotation reference"/><w:uiPriority w:val="99"/><w:semiHidden/><w:unhideWhenUsed/>'
                   '<w:rPr><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr></w:style>')
    if "CommentText" not in have:
        out.append('<w:style w:type="paragraph" w:styleId="CommentText"><w:name w:val="annotation text"/><w:basedOn w:val="Normal"/><w:uiPriority w:val="99"/><w:unhideWhenUsed/>'
                   '<w:rPr><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:style>')
    return "".join(out)


def _srgb(val, alpha=""):
    """a:srgbClr - 투명도(a:alpha 요소 글)가 있으면 안에 넣고, 없으면 닫힌 요소로"""
    return f'<a:srgbClr val="{val}">{alpha}</a:srgbClr>' if alpha else f'<a:srgbClr val="{val}"/>'


def _flip_attrs(o):
    """닫힌 도형 · 글 상자 · 그림의 좌우 · 상하 뒤집기 → a:xfrm 속성 글(flipH="1" · flipV="1" - 슬라이드 PPTX apply_xfrm 과 같은 속성) · 없으면 ""(전과 같은 글)"""
    return (' flipH="1"' if o.get("flipH") is True else "") + (' flipV="1"' if o.get("flipV") is True else "")


def _docpr(o, ctx, attrs):
    """wp:docPr - 개체 링크(link - 0.26.61)가 있으면 안에 a:hlinkClick(관계 hyperlink · 슬라이드 PPTX 의 개체 링크와 같은 요소) · 없으면 전과 같은 닫힌 요소.
    주소 = 바깥 관계(External) · 문서 안 "#대상" = 그 책갈피 이름(_anchor - 글자 링크 w:hyperlink w:anchor 와 같은 책갈피)의 "#이름" 관계(External - Word · LibreOffice 가 따라간다) ·
    대상이 없으면 · 선 · 화살표 · 못 쓰는 값이면 링크 없이"""
    lk = shape_style.link_safe(o.get("link"))
    if lk and lk.startswith("#"):
        name = _anchor(ctx, lk[1:])
        lk = "#" + name if name else None
    if not lk or o.get("shape") in page_doc.OBJ_LINES:
        return f"<wp:docPr {attrs}/>"
    return f"<wp:docPr {attrs}>{shape_style.hlink_xml(ctx.rel(shape_style.HLINK_REL, lk, True))}</wp:docPr>"


def _object(o, ctx):
    """개체 → 떠 있는 도형(wp:anchor + wps:wsp). 자리 = 쪽의 왼쪽 위(rel page) 또는 매인 문단의 왼쪽 위(rel para)에서 잰 mm."""
    if o.get("type") == "image":
        return _object_image(o, ctx)
    ctx.pic += 1
    shape = o.get("shape")
    lined = shape in page_doc.OBJ_LINES
    cx, cy = int(o["w"] * EMU), int(o["h"] * EMU)
    para = o.get("rel") == "para"
    grad = shape_style.gradient(o.get("fill")) if not lined else None  # 그라데이션 채움(공용 표기 - shape_style.py)
    fill, fill_a = ctx.color_alpha(o.get("fill")) if not lined and isinstance(o.get("fill"), str) else (None, "")
    fill_xml = f"<a:solidFill>{_srgb(fill, fill_a)}</a:solidFill>" if fill else "<a:noFill/>"
    if grad:
        gs = [(p,) + tuple(ctx.color_alpha(c)) for p, c in grad[1]]
        if all(rgb for _, rgb, _ in gs):
            fill_xml = shape_style.grad_fill_xml(grad[0], gs)
    ln = o.get("line", {}) if "line" in o else {}
    if ln is None:
        line = "<a:ln><a:noFill/></a:ln>"
    else:
        dash = f'<a:prstDash val="{DASH[ln["dash"]]}"/>' if ln.get("dash") in DASH else ""
        tail = shape_style.ends_xml(o) if lined else ""  # 화살표 머리(head - 시작 a:headEnd · 끝 a:tailEnd) · 없거나 end 면 전과 같은 tailEnd 글 · 화살촉을 고른 선 · 화살표는 type · w · len(0.26.62)
        lc, lc_a = ctx.color_alpha(ln.get("c"))
        line = f'<a:ln w="{int(float(ln.get("w", 1)) * 12700)}"><a:solidFill>{_srgb(lc or "333333", lc_a if lc else "")}</a:solidFill>{dash}{tail}</a:ln>'
    text = ""
    if o.get("blocks") and not lined:
        ctx.no_notes += 1
        if ctx.cm:
            ctx.cm["off"] += 1  # 글 상자 안 댓글은 Word 가 버린다 - 범위를 만들지 않는다(_cm_prepare 가 매인 문단 머리의 점 범위로 옮겼다)
        text = f'<wps:txbx><w:txbxContent>{_blocks(o["blocks"], ctx, max(5, o["w"]), ctx.style_ids)}</w:txbxContent></wps:txbx>'
        ctx.no_notes -= 1
        if ctx.cm:
            ctx.cm["off"] -= 1
    pad = int(float(o.get("pad", 1.5)) * EMU)
    anchor = {"middle": "ctr", "bottom": "b"}.get(o.get("valign"), "t")
    # 회전(a:xfrm rot = 도 × 60000 · 글 상자의 글도 같이 돈다) · 둥근 모서리(roundRect 의 adj = 반지름 / 짧은 변 × 100000 · 최대 50000) · 그림자(a:effectLst/a:outerShdw - shape_style.shadow_xml · PPTX 와 같은 기본값)
    rot = 0 if lined else round(float(o.get("rot", 0)) % 360 * 60000)
    xattr = (f' rot="{rot}"' if rot else "") + (' flipV="1"' if lined and o.get("flip") else "") + ("" if lined else _flip_attrs(o))  # 닫힌 도형 · 글 상자의 좌우 · 상하 뒤집기(0.26.59) - 선의 기울기 flip(flipV)과 섞지 않는다
    prst, av = PRST[shape], "<a:avLst/>"
    if shape in ("rect", "round") and "radius" in o:
        adj = int(min(50000, max(0, float(o["radius"]) / max(0.01, min(o["w"], o["h"])) * 100000)))
        prst, av = ("roundRect", f'<a:avLst><a:gd name="adj" fmla="val {adj}"/></a:avLst>') if adj > 0 else ("rect", "<a:avLst/>")
    shadow = shape_style.shape_fx_xml(o) if not lined else ""  # 그림자(true = 전과 같은 고정 글 · 객체 = {blur, dx, dy, color, alpha} px) + 도형 효과(glow · softEdge - 0.26.63 · 없으면 전과 같은 글)
    dp = _docpr(o, ctx, f'id="{ctx.pic}" name="Shape {ctx.pic}"')  # 개체 링크(0.26.61)가 있으면 안에 a:hlinkClick
    return (f'<w:r><w:drawing><wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="{251658240 + ctx.pic}" behindDoc="{1 if o.get("z") == "behind" else 0}" locked="0" layoutInCell="1" allowOverlap="1">'
            f'<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="{"column" if para else "page"}"><wp:posOffset>{int(o["x"] * EMU)}</wp:posOffset></wp:positionH>'
            f'<wp:positionV relativeFrom="{"paragraph" if para else "page"}"><wp:posOffset>{int(o["y"] * EMU)}</wp:posOffset></wp:positionV>'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/>{dp}<wp:cNvGraphicFramePr/>'
            f'<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"><wps:wsp>{"<wps:cNvCnPr/>" if lined else "<wps:cNvSpPr/>"}'
            f'<wps:spPr><a:xfrm{xattr}><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="{prst}">{av}</a:prstGeom>'
            f'{fill_xml}{line}{shadow}</wps:spPr>{text}'
            f'<wps:bodyPr rot="0" vert="horz" wrap="square" lIns="{pad}" tIns="{pad}" rIns="{pad}" bIns="{pad}" anchor="{anchor}"><a:noAutofit/></wps:bodyPr>'
            f'</wps:wsp></a:graphicData></a:graphic></wp:anchor></w:drawing></w:r>')


def _object_image(o, ctx):
    """떠 있는 그림 → wp:anchor + pic:pic(글 앞 = behindDoc 0 · 글 뒤 = 1 · 둘러싸기 없음). 그림 파일이 없으면 내보내지 않는다(본문 그림과 달리 자리 표시 글을 둘 문단이 없다)."""
    src = o.get("src") or ""
    data = ctx.images.get(src)
    if not data:
        return ""
    ext = src.rsplit(".", 1)[-1].lower() if "." in src else "png"
    ext = ext if ext in IMG_TYPES else "png"
    ctx.pic += 1
    name = f"image{ctx.pic}.{ext}"
    rid = ctx.media_rel(data[0], name)
    cx, cy = int(o["w"] * EMU), int(o["h"] * EMU)
    para = o.get("rel") == "para"
    square = para and o.get("wrap") == "square"  # 옆으로 흐름 - 단의 왼쪽/오른쪽 끝에 붙이고 글이 옆으로(정사각형 둘러싸기)
    topbottom = para and not square and o.get("wrap") == "topbottom"
    wrap = '<wp:wrapSquare wrapText="bothSides"/>' if square else "<wp:wrapTopAndBottom/>" if topbottom else "<wp:wrapNone/>"
    fy = float_y(o) if square or topbottom else 0
    # 세로 자리 = 편집기가 그리는 자리(max(0, y) + floatY - 돌린 그림의 둘러싸기 상자가 매인 문단 위로 넘치지 않게 내린 자리 · PG-196). floatY 가 0 이면 전과 같은 값(글자 그대로)
    pos_v = int((max(0.0, float(o["y"])) + fy) * EMU) if fy > 0 else int(o["y"] * EMU)
    dist = wrap_dist(square, topbottom)  # 글-그림 간격 - 편집기(page-render.js WRAP_GAP)와 같게 · 글 앞/뒤(둘러싸기 없음)는 0(전과 같은 글)
    pos_h = (f'<wp:positionH relativeFrom="column"><wp:align>{"right" if o.get("side") == "right" else "left"}</wp:align></wp:positionH>' if square
             else f'<wp:positionH relativeFrom="{"column" if para else "page"}"><wp:posOffset>{int(o["x"] * EMU)}</wp:posOffset></wp:positionH>')
    alt = escape(str(o.get("alt") or ""), {'"': "&quot;"})
    # 회전·그림자 - 도형(_object)과 같은 값(a:xfrm rot = 도 × 60000 · a:effectLst/a:outerShdw)
    rot = round(float(o.get("rot", 0)) % 360 * 60000)
    xattr = (f' rot="{rot}"' if rot else "") + _flip_attrs(o)  # 뒤집기(0.26.59) - 도형과 같은 속성(둘러싸기 상자는 뒤집기와 무관)
    ee = rot_effect_extent(o["w"], o["h"], rot / 60000) if rot else (0, 0)  # 돌린 외곽 상자만큼 둘러싸기 상자를 넓힌다(돌리지 않은 그림은 0 - 전과 같은 글)
    amt = shape_style.blip_fx_xml(o)  # 그림 투명도(a:alphaModFix) + 톤(0.26.63 - a:grayscl · a:lum · a:duotone · blur 는 내보내지 않는다) - a:blip 안(시트 XLSX 그림과 같은 글) · 없으면 ""
    # 그림자 + 그림 효과 - 도형과 같은 그림자(shape_style.shadow_xml) 뒤에 부드러운 가장자리(a:softEdge) · 둥근 모서리 · 원은 prstGeom(슬라이드 그림 export_pptx.apply_effect 와 같은 값 ·
    #   수준 px 는 슬라이드와 같은 px(96dpi) - 개체 크기 mm 를 px 로 바꿔 adj 를 낸다) · 효과가 없으면 전과 같은 글
    eff, elv = o.get("effect"), o.get("effectLevel")
    geom = shape_style.effect_geom_xml(eff, elv, float(o["w"]) * 96 / 25.4, float(o["h"]) * 96 / 25.4) or '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
    # 그림 테두리(도형 선과 같은 a:ln - 굵기 pt × 12700 · 색 · 투명도 · 점선 · 없으면 넣지 않는다) + 그림자 + 효과(빛 a:glow · 액자 = 테두리 대신 액자 선 + 기본 그림자 - 0.26.63) - 시트 XLSX 그림과 같은 조립(shape_style.pic_fx_xml)
    line, shadow = shape_style.pic_fx_xml(o, ctx.color_alpha), ""
    dp = _docpr(o, ctx, f'id="{ctx.pic}" name="Picture {ctx.pic}" descr="{alt}"')  # 개체 링크(0.26.61)가 있으면 안에 a:hlinkClick
    crop = shape_style.src_rect_xml(o)  # 그림 자르기 - blipFill 의 a:blip 뒤 · a:stretch 앞에 a:srcRect(슬라이드 export_pptx.do_image 의 crop 과 같은 뜻) · 없으면 "" (전과 같은 글)
    return (f'<w:r><w:drawing><wp:anchor distT="{dist[0]}" distB="{dist[1]}" distL="{dist[2]}" distR="{dist[3]}" simplePos="0" relativeHeight="{251658240 + ctx.pic}" behindDoc="{1 if o.get("z") == "behind" else 0}" locked="0" layoutInCell="1" allowOverlap="1">'
            f'<wp:simplePos x="0" y="0"/>{pos_h}'
            f'<wp:positionV relativeFrom="{"paragraph" if para else "page"}"><wp:posOffset>{pos_v}</wp:posOffset></wp:positionV>'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="{ee[0]}" t="{ee[1]}" r="{ee[0]}" b="{ee[1]}"/>{wrap}{dp}<wp:cNvGraphicFramePr/>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{ctx.pic}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill>{f"<a:blip r:embed={chr(34)}{rid}{chr(34)}>{amt}</a:blip>" if amt else f"<a:blip r:embed={chr(34)}{rid}{chr(34)}/>"}{crop}<a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm{xattr}><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'{geom}{line}{shadow}</pic:spPr></pic:pic></a:graphicData></a:graphic></wp:anchor></w:drawing></w:r>')


WRAP_GAP = 1.5  # mm - 편집기 page-render.js WRAP_GAP 과 같은 값


def wrap_dist(square, topbottom):
    """떠 있는 그림의 글-그림 간격 (distT, distB, distL, distR) EMU - 편집기와 같은 자리(PG-196).
    옆으로 흐름(square): 편집기는 그림 자리(::before float)를 둘러싸기 상자 너비 + WRAP_GAP×2 로 잡고 단 끝에 붙여 글 쪽으로 3mm(distL/distR)를 띄우고,
    아래는 둘러싸기 상자 아래 끝 + WRAP_GAP(distB) · 위는 띄우지 않는다(distT 0).
    위아래(topbottom): 편집기 reserveOf 는 둘러싸기 상자 아래 끝 + WRAP_GAP 까지 비우고 위는 띄우지 않는다 → distB 만.
    (distT 를 두면 y = 0 그림에서 Word 가 앞 문단 마지막 줄을 그림 아래로 밀어 편집기와 달라진다.) 그 밖(글 앞 · 글 뒤)은 0."""
    gap = int(round(WRAP_GAP * EMU))
    if square:
        return 0, gap, 2 * gap, 2 * gap
    if topbottom:
        return 0, gap, 0, 0
    return 0, 0, 0, 0


def _r_js(v, k):
    """JS Math.round(v * k) / k 와 같은 반올림(0.5 는 올림)"""
    return math.floor(v * k + 0.5) / k


def wrap_dy(w, h, deg):
    """편집기 page-render.js wrapBox(w, h, rot).dy 와 같은 값(mm · 0.01 반올림) - 둘러싸기 상자가 돌리기 전 상자보다 위아래로 넓어진 길이(음수 = 좁아짐)"""
    a = float(deg) % 360
    if not a:
        return 0.0
    r = math.radians(a)
    c, s = abs(math.cos(r)), abs(math.sin(r))
    w, h = float(w), float(h)
    H = w * s + h * c
    sw = 45 <= a < 135 or 225 <= a < 315
    return math.floor((max(w if sw else h, H) - h) * 50 + 0.5) / 100 + 0.0  # JS half(v) = Math.round(v * 50) / 100


def float_y(o):
    """편집기 page-render.js floatY 와 같은 값(mm) - 돌린 옆으로 흐름 · 위아래 그림(rel para)을 둘러싸기 상자 위 끝이 매인 문단 꼭대기보다 올라가지 않게 내리는 길이.
    내보내기는 세로 자리를 y + 이 값(편집기가 그리는 자리)으로 써서 Word 와 화면이 같게 한다(Word 는 쪽 가운데 문단이면 그림을 두고 앞 문단 줄을 비켜 가게 하므로
    저장 값 y 그대로 쓰면 화면과 최대 수십 mm 어긋난다). 돌리지 않은 그림 · 0° · 180° · y 가 충분히 큰 그림은 0(전과 같은 값)"""
    rot = o.get("rot")
    if not isinstance(rot, (int, float)) or isinstance(rot, bool) or not rot or o.get("type", "image") != "image" or o.get("rel") != "para" or o.get("wrap") not in ("square", "topbottom"):
        return 0.0
    v = wrap_dy(o.get("w") or 0, o.get("h") or 0, rot) - max(0.0, float(o.get("y") or 0))
    return _r_js(v, 100) if v > 0 else 0.0


def rot_effect_extent(w, h, deg):
    """돌린 그림의 wp:effectExtent (좌우 EMU, 위아래 EMU) - 외곽 상자는 편집기 page-render.js rotBox · 둘러싸기 상자(기준 상자 + 이 값)는 wrapBox 와 같은 식.
    자리(wp:posOffset)는 Word 도 돌리기 전 w×h 상자 기준이라(가운데가 같다 - Word 16.0 PDF 대조) 따로 환산하지 않는다. 맞춤(wp:align left/right)은 Word 가 기준 상자 + 이 값을
    단 끝에 붙인다 - 편집기는 같은 상자(wrapBox)를 단 끝에 붙여 그린다(page.js drawObjects).
    가운데 기준으로 돌린 외곽 상자 = 가로 |w·cos| + |h·sin| · 세로 |w·sin| + |h·cos| · 한쪽으로 넓어진 길이 = (외곽 - 기준 상자) / 2 (mm · 0.01 반올림).
    기준 상자 = Word 의 레이아웃 상자: 45° ≤ r < 135° · 225° ≤ r < 315° 이면 Word 가 스스로 가로세로를 바꿔 h×w 로 잡고(그래서 90°·270° 는 0), 그 밖은 w×h.
    (Word 가 다시 매긴 값과 견줌 - 30×15mm: 30° l/r 19050·63500 t/b 247650·241300 · 90°·270° ≈ 0 · 315° l/r 0·25400 t/b 304800·317500 - Word 는 좌우·위아래가 조금 비대칭)
    Word 는 둘러싸기(글 흐름)를 extent + effectExtent 상자로 하므로 0 이면 45° 근처에서 돌리기 전 상자로 글을 흘려 그림이 글을 가린다.
    좁아지는 쪽(예: 넓은 그림을 90° - 음수)은 0 으로 둔다(음수 effectExtent 는 Word 가 받지 않을 수 있다 - 글이 조금 떨어질 뿐 가리지 않는다).
    Word 가 스스로 매기는 값에 맞춰(Word 16.0 대조 - 위아래가 이론값보다 각각 0.5~0.75pt 크고 0.25pt = 3175 EMU 단위) 위아래에 9525 EMU(0.75pt)를 더하고
    좌우·위아래를 3175 의 배수로 올린다. 90° 의 배수(0 · 90 · 180 · 270)는 외곽 = 기준 상자라 0 그대로(돌리지 않은 그림과 같은 글)."""
    a = float(deg) % 360
    if a % 90 == 0:
        return 0, 0
    r = math.radians(a)
    c, s = abs(math.cos(r)), abs(math.sin(r))
    w, h = float(w), float(h)
    W, H = w * c + h * s, w * s + h * c
    if 45 <= a < 135 or 225 <= a < 315:
        w, h = h, w  # Word 가 가로세로를 바꿔 잡는 범위

    def half(v, pad=0):
        e = max(0, int(round(math.floor(v * 50 + 0.5) / 100 * EMU))) + pad  # Math.round 과 같은 반올림(편집기 page-render.js wrapBox 와 같은 0.01mm)
        return -(-e // 3175) * 3175  # 0.25pt 단위로 올림
    return half(W - w), half(H - h, 9525)


def _pic_run(src, w, h, alt, ctx, width_mm):
    """그림 한 개의 run(<w:r><w:drawing><wp:inline>…) - 그림 블록(_image)과 글자처럼 놓인 그림(_runs 의 img 조각)이 같이 쓴다.
    w·h = mm(없으면 그림 원래 크기 96dpi · h 가 없으면 비율대로). 너비는 width_mm 를 넘지 않게(줄이면 높이도 비율대로). 그림 파일이 없으면 None."""
    data = ctx.images.get(src)
    if not data:
        return None
    raw, pw, ph = data
    ext = src.rsplit(".", 1)[-1].lower() if "." in src else "png"
    ext = ext if ext in IMG_TYPES else "png"
    ctx.pic += 1
    name = f"image{ctx.pic}.{ext}"
    rid = ctx.media_rel(raw, name)
    ww = min(float(w or (pw * 25.4 / 96)), width_mm)       # 본문 너비를 넘지 않게
    hh = float(h) if h and w and float(w) <= width_mm else ww * (ph / pw if pw else 1)
    cx, cy = int(ww * EMU), int(hh * EMU)
    alt = escape(str(alt or ""), {'"': "&quot;"})
    return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{ctx.pic}" name="Picture {ctx.pic}" descr="{alt}"/>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{ctx.pic}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')


def _image(b, ctx, width_mm):
    src = b.get("src") or ""
    pic = _pic_run(src, b.get("w"), b.get("h"), b.get("alt"), ctx, width_mm)
    if not pic:
        return f'<w:p><w:r><w:rPr><w:color w:val="999999"/></w:rPr><w:t>[그림 없음: {escape(src)}]</w:t></w:r></w:p>'
    jc = JC.get(b.get("align") or "center", "center")
    out = f'<w:p><w:pPr><w:jc w:val="{jc}"/></w:pPr>{pic}</w:p>'
    if b.get("caption"):
        out += f'<w:p><w:pPr><w:pStyle w:val="Caption"/></w:pPr><w:r><w:t xml:space="preserve">{escape(str(b["caption"]))}</w:t></w:r></w:p>'
    return out


def _table(b, ctx, width_mm, style_ids):
    cols = b["cols"]
    total = sum(cols) or 1
    pct = b.get("width")  # 표 너비 = 본문 너비의 %(없으면 100) · 100 보다 작으면 align(center | right)으로 놓는다
    pct = pct if isinstance(pct, (int, float)) and not isinstance(pct, bool) and 10 <= pct < 100 else 100
    widths = [max(1, int(tw(width_mm * pct / 100) * c / total)) for c in cols]
    jc = f'<w:jc w:val="{b["align"]}"/>' if pct < 100 and b.get("align") in ("center", "right") else ""
    ind = b.get("indent")  # 왼쪽에서 들여쓰기(mm) - 왼쪽 정렬 표만. 본문 너비 표(100%)는 들여쓴 만큼 좁힌 절대 너비로 적는다(오른쪽 끝이 본문에 맞게)
    ind = float(ind) if isinstance(ind, (int, float)) and not isinstance(ind, bool) and ind > 0 and not jc and b.get("align") not in ("center", "right") else 0
    ind = min(ind, max(0, width_mm - 10))
    fit = bool(ind) and width_mm * pct / 100 + ind > width_mm + 0.05  # 너비 + 들여쓰기가 본문을 넘는다(본문 너비 표 포함) - 본문 오른쪽 끝까지만(화면과 같다)
    if fit:
        widths = [max(1, int(tw(width_mm - ind) * c / total)) for c in cols]
    tblw = f'<w:tblW w:w="{tw(width_mm - ind)}" w:type="dxa"/>' if fit else f'<w:tblW w:w="{round(pct * 50)}" w:type="pct"/>'
    tblind = f'<w:tblInd w:w="{tw(ind)}" w:type="dxa"/>' if ind else ""
    border = b.get("border", "all")  # all | none(배치용 표) | inner-v(칸 사이 세로선만 - 단 구분선)
    isnum = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)  # noqa: E731
    tl = b.get("line") if isinstance(b.get("line"), dict) else {}  # 표의 선 굵기(pt → 1/8 pt)·색
    lsz = max(2, round(float(tl["w"]) * 8)) if isnum(tl.get("w")) and tl["w"] > 0 else 4
    lcol = ctx.color(tl.get("c")) or "8A8A8A"
    line = lambda s: ((f'<w:%s w:val="single" w:sz="{lsz}" w:space="0" w:color="{lcol}"/>') if border == "all" or (border == "inner-v" and s == "insideV") else '<w:%s w:val="none" w:sz="0" w:space="0" w:color="auto"/>') % s  # noqa: E731
    pad = b.get("pad")  # 칸 여백(mm · 네 변 같게) - 없으면 전과 같은 기본(좌우 100dxa)
    mar = ("".join(f'<w:{sd} w:w="{tw(pad)}" w:type="dxa"/>' for sd in ("top", "left", "bottom", "right")) if isnum(pad) and pad >= 0
           else '<w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/>')
    head_fill = ctx.color(b.get("headFill")) or "F0F0F0"
    body_i = 0  # 머리글 행을 뺀 행 번호 - 줄무늬(band)는 짝수 번째(둘째·넷째 …)에 바탕
    x = [f'<w:tbl><w:tblPr>{tblw}{jc}{tblind}<w:tblBorders>'
         + "".join(line(s) for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
         + f'</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar>{mar}</w:tblCellMar></w:tblPr><w:tblGrid>'
         + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>"]
    carry = {}  # 열 번호 → [남은 행 수, 칸 수] - 위에서 내려온 세로 병합
    for row in b["rows"]:
        rh = row.get("h")  # 행의 최소 높이(mm) - 글이 많으면 Word 도 늘린다(atLeast)
        trpr = ("<w:cantSplit/>" if row.get("cantSplit") is True else "") + (f'<w:trHeight w:val="{tw(rh)}" w:hRule="atLeast"/>' if isinstance(rh, (int, float)) and not isinstance(rh, bool) and rh > 0 else "") + ("<w:tblHeader/>" if row.get("head") else "")
        x.append("<w:tr>" + (f"<w:trPr>{trpr}</w:trPr>" if trpr else ""))
        banded = b.get("band") is True and not row.get("head") and body_i % 2 == 1
        if not row.get("head"):
            body_i += 1
        col, cells = 0, list(row.get("cells") or [])
        while col < len(cols):
            if col in carry:  # 세로로 이어지는 칸 - 빈 칸에 vMerge(continue)
                left, span = carry[col]
                w = sum(widths[col:col + span])
                x.append(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>' + (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "") + "<w:vMerge/></w:tcPr><w:p/></w:tc>")
                if left <= 1:
                    del carry[col]
                else:
                    carry[col] = [left - 1, span]
                col += span
                continue
            if not cells:
                x.append(f'<w:tc><w:tcPr><w:tcW w:w="{widths[col]}" w:type="dxa"/></w:tcPr><w:p/></w:tc>')  # 칸이 모자라면 빈 칸으로 채운다
                col += 1
                continue
            c = cells.pop(0)
            span = max(1, min(int(c.get("colspan", 1)), len(cols) - col))
            rs = max(1, int(c.get("rowspan", 1)))
            w = sum(widths[col:col + span])
            pr = [f'<w:tcW w:w="{w}" w:type="dxa"/>']
            if span > 1:
                pr.append(f'<w:gridSpan w:val="{span}"/>')
            if rs > 1:
                pr.append('<w:vMerge w:val="restart"/>')
                carry[col] = [rs - 1, span]
            cb = c.get("border") if isinstance(c.get("border"), dict) else None
            if cb:  # 칸별 테두리 - none = 선 없음 · thick = 굵게(1.5pt). tcPr 안의 순서: tcW → gridSpan → vMerge → tcBorders → shd → vAlign
                def side(s):
                    v = cb.get(s)
                    if v == "none":
                        return '<w:%s w:val="nil"/>' % s
                    if v == "thick":
                        return '<w:%s w:val="single" w:sz="12" w:space="0" w:color="333333"/>' % s
                    if isinstance(v, dict):  # 굵기·색·종류를 적은 변
                        val = {"dash": "dashed", "dot": "dotted", "double": "double"}.get(v.get("dash"), "single")
                        wpt = float(v["w"]) if isnum(v.get("w")) and v["w"] > 0 else (2.25 if val == "double" else 0.5)
                        return f'<w:{s} w:val="{val}" w:sz="{max(2, round(wpt * 8))}" w:space="0" w:color="{ctx.color(v.get("c")) or "333333"}"/>'
                    return ""
                sides = "".join(side(s) for s in ("top", "left", "bottom", "right"))
                if sides:
                    pr.append(f"<w:tcBorders>{sides}</w:tcBorders>")
            fill = ctx.color(c.get("fill")) or (head_fill if row.get("head") and border == "all" else "F5F5F5" if banded else None)
            if fill:
                pr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>')
            pds = c.get("pads") if isinstance(c.get("pads"), dict) else None
            if pds:  # 네 변이 다른 칸 여백(Word 충실도 3-4) - pad 보다 먼저
                pr.append("<w:tcMar>" + "".join(f'<w:{s} w:w="{tw(pds.get(k, 0))}" w:type="dxa"/>' for s, k in (("top", "t"), ("left", "l"), ("bottom", "b"), ("right", "r"))) + "</w:tcMar>")
            elif isnum(c.get("pad")) and 0 <= c["pad"] <= 10:  # 그 칸만의 여백 - tcMar 는 shd 뒤 · vAlign 앞
                cm = tw(c["pad"])
                pr.append("<w:tcMar>" + "".join(f'<w:{s} w:w="{cm}" w:type="dxa"/>' for s in ("top", "left", "bottom", "right")) + "</w:tcMar>")
            if c.get("dir") == "vert":  # 칸 글 방향 - 세로(위에서 아래 · 오른쪽 줄부터) · tcMar 뒤 vAlign 앞
                pr.append('<w:textDirection w:val="tbRl"/>')
            if c.get("valign") in ("middle", "bottom"):
                pr.append(f'<w:vAlign w:val="{"center" if c["valign"] == "middle" else "bottom"}"/>')
            body = _blocks(c.get("blocks") or [], ctx, w / TW - 4, style_ids, head=bool(row.get("head")) and border == "all") or "<w:p/>"
            if not body.rstrip().endswith(("</w:p>", "<w:p/>")):
                body += "<w:p/>"  # 칸은 문단으로 끝나야 한다
            x.append("<w:tc><w:tcPr>" + "".join(pr) + "</w:tcPr>" + body + "</w:tc>")
            col += span
        x.append("</w:tr>")
    return "".join(x) + "</w:tbl>"


def _blocks(blocks, ctx, width_mm, style_ids, head=False):
    keep, ctx.width = getattr(ctx, "width", None), width_mm  # 이 블록들이 놓인 너비(mm) - 글자처럼 놓인 그림(_runs)이 넘지 않게
    cm_keep = ctx.cm["scope"] if ctx.cm else None
    if ctx.cm:  # 댓글 범위는 블록 목록마다(표 칸 · 글 상자는 제 목록 - 바깥 범위와 섞이지 않는다)
        ctx.cm["scope"] = _cm_scope(ctx, blocks)
    try:
        return _blocks_in(blocks, ctx, width_mm, style_ids, head)
    finally:
        ctx.width = keep
        if ctx.cm:
            ctx.cm["scope"] = cm_keep


def _blocks_in(blocks, ctx, width_mm, style_ids, head):
    out, prev, cur = [], None, None
    for k_, b in enumerate(blocks or []):
        t = b.get("type")
        if ctx.cm and ctx.cm["scope"] is not None:
            ctx.cm["scope"]["k"] = k_  # 댓글 범위 자리(블록 순번) - _runs 가 조각 순번과 같이 본다
        ls = b.get("list") if t == "p" else None
        if ls:
            kind = ls.get("kind")
            if prev is None or ls.get("restart") or (kind == "number" and prev.get("kind") != "number" and cur is None):
                cur = None
            if kind == "number":
                if prev is None and ls.get("cont") and ctx.last_num:
                    cur = ctx.last_num  # 앞 목록에 이어 매기기 - 끊기기 전 번호 인스턴스를 다시 쓴다(Word 가 번호를 이어 센다)
                elif cur is None or prev is None or ls.get("restart"):
                    cur = len(ctx.nums) + 10  # 번호 목록은 이어진 묶음마다 새 번호 인스턴스(시작 값부터 다시)
                    levels = _num_levels(blocks, k_)
                    ctx.nums.append((cur, _abs_id(ctx, levels), [x[2] for x in levels]))
                ctx.last_num = cur
                num = (cur, min(8, ls.get("level", 0)))
            else:
                num = (1 if kind == "bullet" else 3, min(8, ls.get("level", 0)))
                if kind == "check" and ls.get("done"):
                    num = (4, num[1])
                elif kind == "bullet" and isinstance(ls.get("bullet"), str) and ls["bullet"] and ls["bullet"] != "•◦▪"[num[1] % 3]:  # 글머리 글자를 바꾼 목록 - 그 글자의 번호 정의
                    if ls["bullet"] not in ctx.abs:
                        ctx.abs[ls["bullet"]] = (10 + len(ctx.abs), 1000 + len(ctx.abs))
                    num = (ctx.abs[ls["bullet"]][1], num[1])
            prev = ls
        else:
            num, prev, cur = None, None, None
        if t == "p":
            if head and not b.get("runs"):
                out.append("<w:p/>")
            else:
                bb = b if not head else {**b, "runs": [{**r, "b": True} for r in b.get("runs") or []]}
                out.append(_para(bb, ctx, num, style_ids))
        elif t == "table":
            out.append(_table(b, ctx, width_mm, style_ids))
            out.append("<w:p/>")  # 표 뒤에는 문단이 있어야 한다(표가 맨 끝이거나 표가 이어질 때)
        elif t == "image":
            out.append(_image(b, ctx, width_mm))
        elif t == "toc":  # 자동 목차
            out.append(_toc(b, ctx, width_mm))
        elif t == "endnotes":  # 문서 끝 미주 묶음 - Word 가 미주를 문서 끝에 스스로 놓으므로 아무것도 내지 않는다
            continue
        elif t == "break":
            kind = b.get("kind", "page")
            if kind == "section":  # 구역 나누기 - 여기까지의 구역을 닫는 빈 문단(그 구역의 단 설정을 갖는다), 다음 구역은 이어서(continuous) 시작한다
                if ctx.sect is not None and not ctx.no_notes:
                    out.append('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/><w:rPr><w:sz w:val="2"/></w:rPr>' + _sect(ctx) + "</w:pPr></w:p>")
                    c = b.get("columns") or {}
                    ctx.sect["cols"] = {"count": c.get("count", 1), "gap": c.get("gap", 8), "line": bool(c.get("line")), "widths": page_doc.col_ratio(c)}
                continue
            out.append(f'<w:p><w:r><w:br w:type="{"column" if kind == "column" else "page"}"/></w:r></w:p>')
    return "".join(out)


PG_BORDER_VAL = {"single": "single", "double": "double", "dot": "dotted", "dash": "dashed"}


def _pg_borders(page):
    """쪽 테두리(page.border) → w:pgBorders(네 변 같게) - 없으면 "". 자리 = 쪽 가장자리에서 space pt(기본 24) · from text 면 본문에서."""
    b = page.get("border")
    if not isinstance(b, dict):
        return ""
    sz = max(2, min(96, int(round(float(b.get("w") or 0.5) * 8))))  # 1/8 pt
    val, c, sp = PG_BORDER_VAL.get(b.get("dash"), "single"), str(b.get("c") or "#000000").lstrip("#").upper(), int(round(float(b.get("space", 24 if b.get("from") != "text" else 4))))
    side = lambda k: f'<w:{k} w:val="{val}" w:sz="{sz}" w:space="{sp}" w:color="{c}"/>'  # noqa: E731
    return f'<w:pgBorders w:offsetFrom="{"text" if b.get("from") == "text" else "page"}">' + "".join(side(k) for k in ("top", "left", "bottom", "right")) + "</w:pgBorders>"


def _ln_num(page):
    """줄 번호(page.lineNum) → w:lnNumType - 없으면 "". start 는 Word 처럼 (첫 번호 - 1) 로 적는다(1 이면 적지 않음)."""
    ln = page.get("lineNum")
    if not isinstance(ln, dict):
        return ""
    st = int(ln.get("start") or 1)
    rs = {"section": "newSection", "continuous": "continuous"}.get(ln.get("restart"))
    return (f'<w:lnNumType w:countBy="{int(ln.get("by") or 1)}"' + (f' w:start="{st - 1}"' if st != 1 else "") + (f' w:distance="{tw(ln["dist"])}"' if ln.get("dist") else "")
            + (f' w:restart="{rs}"' if rs else "") + "/>")


def _sect(ctx):
    """지금 구역의 w:sectPr - 용지·여백은 문서 것, 단은 구역 것. 머리말·꼬리말 참조는 첫 구역에만(뒤 구역은 물려받는다), 둘째 구역부터는 이어서 시작."""
    s = ctx.sect
    c = s["cols"] or {}
    cols = f'<w:cols w:num="{c["count"]}"{" w:sep=" + chr(34) + "1" + chr(34) if c.get("line") else ""} w:space="{tw(c.get("gap", 8))}"/>' if c.get("count", 1) > 1 else ""  # w:sep = 단 사이 구분선
    if c.get("count", 1) > 1 and c.get("widths"):  # 너비가 다른 단 - equalWidth 0 + 단마다 w:col(너비 · 다음 단과의 간격). 같은 너비면 위의 출력 그대로
        n, gap, r = c["count"], c.get("gap", 8), c["widths"]
        avail = s.get("cw", 0) - (n - 1) * gap
        each = "".join(f'<w:col w:w="{tw(avail * v / sum(r))}"{" w:space=" + chr(34) + str(tw(gap)) + chr(34) if k < n - 1 else ""}/>' for k, v in enumerate(r))
        cols = cols[:-2] + f' w:equalWidth="0">{each}</w:cols>'
    pgnum = s.get("pgfmt", "") if s["n"] else s.get("pgnum", "")  # 쪽 번호 꼴(모든 구역) · 첫 쪽 번호(첫 구역만)
    title_pg = "<w:titlePg/>" if s.get("titlePg") and not s["n"] else ""  # 첫 쪽 다르게 - 첫 구역만(뒤 구역은 이어서 시작)
    x = f'<w:sectPr>{s["refs"]}{"<w:type w:val=" + chr(34) + "continuous" + chr(34) + "/>" if s["n"] else ""}{s["inner"]}{pgnum}{cols}{title_pg}</w:sectPr>'
    s["refs"] = ""
    s["n"] += 1
    return x


def _based_on_heading(doc, name):
    """스타일의 기준 사슬에 제목 1~6 이 있나(그 자신은 빼고) - 있으면 Word 에서 개요 수준을 물려받는다."""
    styles, seen, cur = doc.get("styles") or {}, {name}, (doc.get("styles") or {}).get(name, {}).get("based")
    while cur and cur in styles and cur not in seen:
        if re.fullmatch(r"h[1-6]", cur):
            return True
        seen.add(cur)
        cur = styles[cur].get("based")
    return False


def _styles(doc, ctx):
    body = page_doc.resolve_style(doc, "body")
    x = [XML, f"<w:styles {NS}><w:docDefaults><w:rPrDefault>{_rpr(body, ctx, True) or '<w:rPr/>'}</w:rPrDefault><w:pPrDefault><w:pPr/></w:pPrDefault></w:docDefaults>"]
    for name, st in (doc.get("styles") or {}).items():
        sid = _sid(name)
        own = {k: v for k, v in st.items() if k not in ("based", "name")} if name != "body" else body
        ppr = []
        if st.get("next") and st["next"] in doc["styles"]:
            ppr_next = f'<w:next w:val="{_sid(st["next"])}"/>'
        else:
            ppr_next = ""
        lvl = {f"h{k}": k - 1 for k in range(1, 7)}.get(name)
        if lvl is not None:
            ppr.append("<w:keepNext/>")  # 제목 - 다음 문단과 붙인다(pPr 차례: keepNext 가 맨 앞 · 개요 수준은 jc 뒤)
        sfill = ctx.color(own.get("fill"))
        if sfill:
            ppr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{sfill}"/>')
        before, after, line = own.get("before"), own.get("after"), own.get("line")
        if before is not None or after is not None or line is not None:
            sp = []
            if before is not None:
                sp.append(f'w:before="{int(round(before * 20))}"')
            if after is not None:
                sp.append(f'w:after="{int(round(after * 20))}"')
            if line is not None:
                sp.append(f'w:line="{int(round(line * 240))}" w:lineRule="auto"')
            ppr.append("<w:spacing " + " ".join(sp) + "/>")
        if own.get("indent") is not None or own.get("first") is not None:
            ind = []
            if own.get("indent") is not None:
                ind.append(f'w:left="{tw(own["indent"])}"')
            if own.get("first") is not None:
                ind.append(f'w:firstLine="{tw(own["first"])}"')
            ppr.append("<w:ind " + " ".join(ind) + "/>")
        if own.get("align") in JC:
            ppr.append(f'<w:jc w:val="{JC[own["align"]]}"/>')
        if lvl is not None:
            ppr.append(f'<w:outlineLvl w:val="{lvl}"/>')  # 제목 - 개요 수준(목차 · 탐색 창)
        elif name != "body" and _based_on_heading(doc, name):
            ppr.append('<w:outlineLvl w:val="9"/>')  # 제목을 바탕으로 한 스타일(문서 제목 등) - 개요 수준을 물려받지 않게(본문 수준 · Word 내장 Title 과 같게 목차 · 탐색 창에 안 들어감)
        based = "" if name == "body" else f'<w:basedOn w:val="{_sid(st.get("based", "body"))}"/>'
        default = ' w:default="1"' if name == "body" else ""
        own_name = st.get("name") or name  # 내장 스타일은 Word 이름(heading 1 …) + 문서의 이름이 기본과 다르면 별칭(aliases)으로 남긴다
        wname = STYLE_NAME.get(name, own_name)
        alias = f'<w:aliases w:val="{escape(own_name, {chr(34): "&quot;"})}"/>' if name in STYLE_NAME and (name == "body" or own_name != (page_doc.DEFAULT_STYLES.get(name) or {}).get("name")) else ""  # 기본 스타일 = 이름 Normal + 별칭(본문)
        x.append(f'<w:style w:type="paragraph"{default} w:styleId="{sid}"><w:name w:val="{escape(wname, {chr(34): "&quot;"})}"/>{alias}{based}{ppr_next}<w:qFormat/>'
                 + ("<w:pPr>" + "".join(ppr) + "</w:pPr>" if ppr else "") + _rpr(own, ctx, True) + "</w:style>")
    if ctx.cm:
        x.append(_cm_styles(doc))
    if ctx.toc_marks is not None and any(isinstance(b, dict) and b.get("type") == "toc" for b in doc.get("blocks") or []):
        x.append(_toc_styles(doc))
    x.append("</w:styles>")
    return "".join(x)


DEFAULT_LEVELS = tuple((page_doc.LEVEL_FMTS[lv % 3], f"%{lv + 1}.", 1) for lv in range(9))


def _num_levels(blocks, k):
    """번호 목록 묶음(blocks[k] 부터 - 끊기거나 새로 시작하기 전까지)의 단계별 (numFmt, lvlText, 시작 값) 9개 - 단계마다 처음 나온 문단의 꼴(없는 단계는 기본 · 다단계면 다단계 꼴)."""
    seen, multi = {}, False
    for j in range(k, len(blocks)):
        b = blocks[j] if isinstance(blocks[j], dict) else {}
        ls = b.get("list") if b.get("type") == "p" else None
        if not ls or (j > k and ls.get("restart")):
            break
        if ls.get("kind") != "number":
            continue
        lv = min(8, ls.get("level", 0))
        multi = multi or bool(ls.get("multi"))
        if lv not in seen:
            seen[lv] = ("decimal" if ls.get("multi") else ls.get("fmt") or page_doc.LEVEL_FMTS[lv % 3], page_doc.list_pat(ls, lv), ls.get("start", 1) if isinstance(ls.get("start"), int) else 1)
    return tuple(seen.get(lv) or (("decimal", page_doc.list_pat({"multi": True}, lv), 1) if multi else DEFAULT_LEVELS[lv]) for lv in range(9))


def _abs_id(ctx, levels):
    """단계 꼴 9개 → abstractNum id - 기본 꼴이면 2(전과 같은 글), 아니면 꼴마다 하나(10 부터)."""
    if tuple((f, t) for f, t, _ in levels) == tuple((f, t) for f, t, _ in DEFAULT_LEVELS):
        return 2
    key = tuple((f, t) for f, t, _ in levels)
    if key not in ctx.abs:
        ctx.abs[key] = (10 + len(ctx.abs), None)
    return ctx.abs[key][0]


def _numbering(ctx):
    def lvl(lv, fmt, text, start=1):
        left, hang = tw((lv + 1) * LIST_INDENT), tw(LIST_INDENT)
        return (f'<w:lvl w:ilvl="{lv}"><w:start w:val="{start}"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{escape(text, {chr(34): "&quot;"})}"/><w:lvlJc w:val="left"/>'
                f'<w:pPr><w:ind w:left="{left}" w:hanging="{hang}"/></w:pPr></w:lvl>')

    def lvls(kind):
        out = []
        for lv in range(9):
            left, hang = tw((lv + 1) * LIST_INDENT), tw(LIST_INDENT)
            if kind == "number":
                fmt = ("decimal", "lowerLetter", "lowerRoman")[lv % 3]
                out.append(f'<w:lvl w:ilvl="{lv}"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="%{lv + 1}."/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{left}" w:hanging="{hang}"/></w:pPr></w:lvl>')
            else:
                ch = {"bullet": "•◦▪"[lv % 3], "check": "☐", "done": "☑"}[kind]
                out.append(f'<w:lvl w:ilvl="{lv}"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="{ch}"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{left}" w:hanging="{hang}"/></w:pPr></w:lvl>')
        return "".join(out)
    x = [XML, f"<w:numbering {NS}>"]
    for aid, kind in ((1, "bullet"), (2, "number"), (3, "check"), (4, "done")):
        x.append(f'<w:abstractNum w:abstractNumId="{aid}"><w:multiLevelType w:val="hybridMultilevel"/>{lvls(kind)}</w:abstractNum>')
    for key, (aid, bnid) in ctx.abs.items():  # 꼴이 기본과 다른 번호 목록 · 글머리 글자를 바꾼 목록
        body = "".join(lvl(lv, "bullet", key) for lv in range(9)) if isinstance(key, str) else "".join(lvl(lv, f, t) for lv, (f, t) in enumerate(key))
        x.append(f'<w:abstractNum w:abstractNumId="{aid}"><w:multiLevelType w:val="{"multilevel" if not isinstance(key, str) and any("%1" in t for _, t in key[1:]) else "hybridMultilevel"}"/>{body}</w:abstractNum>')
    for nid, aid in ((1, 1), (3, 3), (4, 4)):
        x.append(f'<w:num w:numId="{nid}"><w:abstractNumId w:val="{aid}"/></w:num>')
    for key, (aid, bnid) in ctx.abs.items():
        if bnid:
            x.append(f'<w:num w:numId="{bnid}"><w:abstractNumId w:val="{aid}"/></w:num>')
    for nid, aid, starts in ctx.nums:  # 번호 목록 묶음마다 - 모든 단계를 시작 값(기본 1)부터 다시
        x.append(f'<w:num w:numId="{nid}"><w:abstractNumId w:val="{aid}"/>' + "".join(f'<w:lvlOverride w:ilvl="{lv}"><w:startOverride w:val="{starts[lv]}"/></w:lvlOverride>' for lv in range(9)) + "</w:num>")
    x.append("</w:numbering>")
    return "".join(x)


PAGE_FMT = {"lowerRoman": "lowerRoman", "upperRoman": "upperRoman", "lowerLetter": "lowerLetter", "upperLetter": "upperLetter", "dash": "numberInDash"}


def _field(instr, result, rpr=""):
    """복합 필드 한 개의 run 들(begin · 명령 · separate · 결과 · end)."""
    return (f'<w:r>{rpr}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{rpr}<w:instrText xml:space="preserve"> {escape(instr)} </w:instrText></w:r>'
            f'<w:r>{rpr}<w:fldChar w:fldCharType="separate"/></w:r><w:r>{rpr}<w:t xml:space="preserve">{escape(result)}</w:t></w:r><w:r>{rpr}<w:fldChar w:fldCharType="end"/></w:r>')


def _page_number(pos, number=None):
    jc = {"left": "left", "center": "center", "right": "right"}[pos.rsplit("-", 1)[-1] if "-" in pos else "center"]
    if not (number or {}).get("total"):
        return (f'<w:p><w:pPr><w:jc w:val="{jc}"/></w:pPr><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')
    return f'<w:p><w:pPr><w:jc w:val="{jc}"/></w:pPr>{_field("PAGE", "1")}<w:r><w:t xml:space="preserve"> / </w:t></w:r>{_field("NUMPAGES", "1")}</w:p>'  # n / N


HF_RE = re.compile(r"\{(page|pages|date|title)\}")


def _hf_fields(t, rpr, ctx):
    """머리말·꼬리말 글의 자리 표시 → 필드 - {page} PAGE · {pages} NUMPAGES · {date} DATE(yyyy-MM-dd) · {title} TITLE(문서 제목). 자리 표시가 없으면 None."""
    if not HF_RE.search(t):
        return None
    import datetime as dt
    out = []
    for k, part in enumerate(HF_RE.split(t)):
        if k % 2 == 0:
            if part:
                out.append(f"<w:r>{rpr}{_text(part)}</w:r>")
        else:
            instr, res = {"page": ("PAGE", "1"), "pages": ("NUMPAGES", "1"), "date": ('DATE \\@ "yyyy-MM-dd"', dt.date.today().isoformat()),
                          "title": ("TITLE", getattr(ctx, "title", "") or "")}[part]
            out.append(_field(instr, res, rpr))
    return "".join(out)


def build(doc, fonts=None, colors=None, images=None, tz=None, toc_pages=None, update_fields=True):
    """페이지 문서 → .docx 바이트. images = {src: (bytes, 너비 px, 높이 px)}.
    toc_pages = {제목 블록 id: 쪽 번호 글}(목차 PAGEREF 결과 - 모두 있으면 updateFields 를 넣지 않는다) · update_fields = 목차가 있을 때 Word 가 열며 필드를 갱신하게(PDF 변환은 끈다)."""
    doc = page_doc.normalize(doc)
    e = page_doc.validate(doc)
    if e:
        raise ValueError("페이지 형식 아님 - " + e)
    ctx = Ctx(fonts, colors, images, tz)
    _cm_prepare(doc, ctx)
    box = page_doc.page_box(doc)
    page = doc["page"]
    style_ids = ctx.style_ids = set(doc["styles"])
    for o in doc.get("objects") or []:
        ctx.objs.setdefault(o["anchor"], []).append(o)
    tocs = [b for b in doc["blocks"] if isinstance(b, dict) and b.get("type") == "toc"]
    ctx.doc = doc
    ctx.bm_marks = {bid: (name, 200000 + k) for k, (bid, name) in enumerate(page_doc.link_targets(doc).items())}
    ctx.seqs = page_doc.seq_numbers(doc)
    # 레이블 책갈피 이름은 문단 전체 책갈피 이름에서 만든다(_Ref_x → _RefL_x · 사람 책갈피 구조도 → _RefL_구조도) - 블록 id 는 가져올 때 바뀌므로 쓰지 않는다(왕복마다 같은 이름)
    lab = lambda full: ("_RefL_" + re.sub(r"\W", "_", full[5:] if full.startswith("_Ref_") else full))[:40]  # noqa: E731
    ctx.label_marks = {bid: (lab(ctx.bm_marks[bid][0] if bid in ctx.bm_marks else "_Ref_" + str(bid)), 300000 + k) for k, bid in enumerate(page_doc.label_targets(doc))}
    ctx.toc_pages = {k: str(v) for k, v in (toc_pages or {}).items()}
    prefs = {page_doc.ref_target(doc, r["ref"]["to"]).get("id") for b in page_doc.body_blocks(doc) for r in b.get("runs") or []
             if isinstance(r.get("ref"), dict) and r["ref"].get("show") == "page" and page_doc.ref_target(doc, r["ref"]["to"]) is not None}  # 쪽 번호 참조의 대상
    if tocs:  # 목차 - 가장 깊은 수준까지의 제목에 _Toc 책갈피(이름 · id 는 차례로 - 같은 문서면 같은 글)
        ctx.toc_entries = page_doc.toc_entries(doc, max(x.get("levels", page_doc.TOC_LEVELS) for x in tocs))
        ctx.toc_marks = {bid: (f"_Toc{100000001 + k}", 100000 + k) for k, (bid, _, _) in enumerate(ctx.toc_entries)}
        ctx.toc_pages = {k: str(v) for k, v in (toc_pages or {}).items()}
    number = page.get("number") or {}
    parts, refs = {}, []
    ctx.title = str(doc.get("title") or "")
    # 머리말·꼬리말 - 기본(default) + 갈래(첫 쪽 first · 짝수 쪽 even - 있을 때만). 갈래는 비어 있어도 낸다(첫 쪽만 비우기 = Word 의 '첫 쪽 다르게' 빈 머리말)
    variants = [("default", page)] + [(v, page[v]) for v in page_doc.HF_VARIANTS if isinstance(page.get(v), dict)]
    nfile = {"header": 0, "footer": 0}
    for var, src in variants:
        for part, tag in (("header", "hdr"), ("footer", "ftr")):
            blocks = (src.get(part) or {}).get("blocks") or [] if isinstance(src.get(part), dict) or src.get(part) is None else []
            ctx.no_notes += 1
            ctx.hf += 1  # 머리말 글의 자리 표시 {page} {pages} {date} {title} → 필드
            if ctx.cm:
                ctx.cm["off"] += 1  # 머리말·꼬리말은 댓글을 받지 않는다(Word 와 같다)
            inner = _blocks(blocks, ctx, box["cw"], style_ids)
            if ctx.cm:
                ctx.cm["off"] -= 1
            ctx.hf -= 1
            ctx.no_notes -= 1
            if number.get("show") and str(number.get("pos") or "footer-center").startswith(part) and (var != "first" or src.get("number") is True):
                inner += _page_number(str(number.get("pos") or "footer-center"), number)
            if inner or var != "default":
                nfile[part] += 1
                fname = f"{part}{nfile[part]}.xml"
                rid = ctx.rel(f"http://schemas.openxmlformats.org/officeDocument/2006/relationships/{part}", fname)
                parts[f"word/{fname}"] = XML + f"<w:{tag} {NS}>{inner or '<w:p/>'}</w:{tag}>"
                refs.append(f'<w:{part}Reference w:type="{var}" r:id="{rid}"/>')
    orient = ' w:orient="landscape"' if page.get("orient") == "landscape" else ""
    pc = page.get("columns") or {}
    pfmt = PAGE_FMT.get(number.get("fmt")) if number.get("fmt") not in (None, "decimal") else None  # 쪽 번호 꼴 · 첫 쪽 번호(w:pgNumType - start 는 첫 구역에만)
    pst = number.get("start") if isinstance(number.get("start"), int) and not isinstance(number.get("start"), bool) and number["start"] != 1 else None
    ctx.sect = {"refs": "".join(refs), "n": 0, "titlePg": isinstance(page.get("first"), dict),
                "pgnum": (f'<w:pgNumType{" w:fmt=" + chr(34) + pfmt + chr(34) if pfmt else ""}{" w:start=" + chr(34) + str(pst) + chr(34) if pst is not None else ""}/>' if pfmt or pst is not None else ""),
                "pgfmt": (f'<w:pgNumType w:fmt="{pfmt}"/>' if pfmt else ""), "cw": box["cw"], "cols": {"count": pc.get("count", 1), "gap": pc.get("gap", 8), "line": bool(pc.get("line")), "widths": page_doc.col_ratio(pc)},
                "inner": (f'<w:pgSz w:w="{tw(box["w"])}" w:h="{tw(box["h"])}"{orient}/>'
                          f'<w:pgMar w:top="{tw(box["t"])}" w:right="{tw(box["r"])}" w:bottom="{tw(box["b"])}" w:left="{tw(box["l"])}" w:header="{tw(min(12.5, box["t"] / 2))}" w:footer="{tw(min(12.5, box["b"] / 2))}" w:gutter="0"/>'
                          + _pg_borders(page) + _ln_num(page))}
    body = _blocks(doc["blocks"], ctx, box["cw"], style_ids)  # 구역 나누기를 만나면 그때까지의 구역을 닫는다(_sect) - 머리말·꼬리말을 먼저 만들어야 첫 구역이 참조를 갖는다
    sect = _sect(ctx)
    bgc = str(page.get("bg") or "").lstrip("#").upper()  # 쪽 배경색 - w:background(본문 앞) + settings displayBackgroundShape(Word 가 화면 · 인쇄에 보이게)
    document = XML + f"<w:document {NS}>{'<w:background w:color=' + chr(34) + bgc + chr(34) + '/>' if bgc else ''}<w:body>{body}{sect}</w:body></w:document>"
    note_rels = {}  # 각주 · 미주 부분의 관계 파일(밖 링크가 있을 때만)
    if ctx.notes:  # 각주 부분 - id 0·1 은 본문과 각주 사이 구분선(Word 가 요구한다), 2 부터가 각주
        fref = '<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteRef/></w:r><w:r><w:t xml:space="preserve"> </w:t></w:r>'
        fn_rels = []  # 각주 부분의 관계(밖 링크) - 있을 때만 word/_rels/footnotes.xml.rels
        notes = "".join(f'<w:footnote w:id="{k + 2}"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/></w:pPr>{fref}{_note_body(t, rs, ctx, fn_rels)}</w:p></w:footnote>' for k, (t, rs) in enumerate(ctx.notes))
        if fn_rels:
            note_rels["word/_rels/footnotes.xml.rels"] = fn_rels
        parts["word/footnotes.xml"] = XML + (f'<w:footnotes {NS}><w:footnote w:type="separator" w:id="0"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>'
                                             f'<w:footnote w:type="continuationSeparator" w:id="1"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>{notes}</w:footnotes>')
        ctx.rel("http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes", "footnotes.xml")
    if ctx.enotes:  # 미주 부분 - 각주와 같은 꼴(id 0·1 = 구분선)
        eref = '<w:r><w:rPr><w:rStyle w:val="EndnoteReference"/><w:vertAlign w:val="superscript"/></w:rPr><w:endnoteRef/></w:r><w:r><w:t xml:space="preserve"> </w:t></w:r>'
        en_rels = []
        enotes = "".join(f'<w:endnote w:id="{k + 2}"><w:p><w:pPr><w:pStyle w:val="EndnoteText"/></w:pPr>{eref}{_note_body(t, rs, ctx, en_rels)}</w:p></w:endnote>' for k, (t, rs) in enumerate(ctx.enotes))
        if en_rels:
            note_rels["word/_rels/endnotes.xml.rels"] = en_rels
        parts["word/endnotes.xml"] = XML + (f'<w:endnotes {NS}><w:endnote w:type="separator" w:id="0"><w:p><w:r><w:separator/></w:r></w:p></w:endnote>'
                                            f'<w:endnote w:type="continuationSeparator" w:id="1"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:endnote>{enotes}</w:endnotes>')
        ctx.rel("http://schemas.openxmlformats.org/officeDocument/2006/relationships/endnotes", "endnotes.xml")
    cm_parts = _cm_parts(ctx) if ctx.cm else {}  # 댓글 부분 - 관계를 ctx.rels 에 더하므로 rels 를 만들기 전에
    rels = [("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles", "styles.xml", False),
            ("rId2", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering", "numbering.xml", False),
            ("rId3", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings", "settings.xml", False)] + ctx.rels
    rel_xml = lambda items: XML + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(  # noqa: E731
        f'<Relationship Id="{i}" Type="{t}" Target="{escape(g, {chr(34): "&quot;"})}"' + (' TargetMode="External"' if ext else "") + "/>" for i, t, g, ext in items) + "</Relationships>"
    exts = sorted({n.rsplit(".", 1)[-1] for n in ctx.media})
    types = (XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/>' + "".join(f'<Default Extension="{x}" ContentType="{IMG_TYPES[x]}"/>' for x in exts)
             + '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
             '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
             '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
             '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
             + "".join(f'<Override PartName="/{n}" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{"footnotes" if "footnotes" in n else "endnotes" if "endnotes" in n else "header" if "header" in n else "footer"}+xml"/>' for n in parts)
             + "".join(f'<Override PartName="/{n}" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{CM_TYPES[n]}+xml"/>' for n in cm_parts)
             + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
    core = (XML + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f'<dc:title>{escape(str(doc.get("title") or ""))}</dc:title><dc:creator>nexa-slide</dc:creator></cp:coreProperties>')
    # 미주가 있으면 번호 꼴 = 로마자 소문자 · 자리 = 문서 끝(Word 기본과 같지만 적어 둔다 - 화면 i, ii … 와 맞춘다). 구분선 미주(0·1)를 settings 에서도 가리킨다(Word 가 만드는 꼴)
    enpr = ('<w:endnotePr><w:pos w:val="docEnd"/><w:numFmt w:val="lowerRoman"/><w:endnote w:id="0"/><w:endnote w:id="1"/></w:endnotePr>' if ctx.enotes else "")
    eo = "<w:evenAndOddHeaders/>" if isinstance(page.get("even"), dict) else ""
    # 목차 쪽 번호를 모르면(편집기 값이 없으면) Word 가 열 때 필드를 갱신하게 - settings 순서: characterSpacingControl → updateFields → endnotePr
    upd = '<w:updateFields w:val="true"/>' if (tocs or prefs) and update_fields and not all(b in ctx.toc_pages for b in [*ctx.toc_marks, *prefs]) else ""  # 쪽 번호 참조도 값을 모르면  # 짝수 쪽 머리말 다르게(settings 순서: defaultTabStop → evenAndOddHeaders → characterSpacingControl)
    settings = XML + f'<w:settings {NS}>{"<w:displayBackgroundShape/>" if bgc else ""}<w:defaultTabStop w:val="{tw(10)}"/>{eo}<w:characterSpacingControl w:val="doNotCompress"/>{upd}{enpr}<w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rel_xml([("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument", "word/document.xml", False),
                                           ("rId2", "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml", False)]))
        z.writestr("docProps/core.xml", core)
        z.writestr("word/document.xml", document)
        z.writestr("word/_rels/document.xml.rels", rel_xml(rels))
        z.writestr("word/styles.xml", _styles(doc, ctx))
        z.writestr("word/numbering.xml", _numbering(ctx))
        z.writestr("word/settings.xml", settings)
        for name, xml in parts.items():
            z.writestr(name, xml)
        for name, items in note_rels.items():
            z.writestr(name, rel_xml(items))
        for name, xml in cm_parts.items():
            z.writestr(name, xml)
        for name, data in ctx.media.items():
            z.writestr(f"word/media/{name}", data)
    return buf.getvalue()


def _collect_images(doc, root):
    """문서의 그림 파일을 읽는다 {src: (bytes, w px, h px)} - 작업 공간 밖 경로·없는 파일은 뺀다(문서에는 '그림 없음' 으로 나간다)."""
    out = {}
    root = Path(root).resolve()
    floats = [(None, o) for o in (doc.get("objects") or []) if isinstance(o, dict)]  # 떠 있는 그림 개체의 파일도 같이 읽는다
    inline = [(None, {"type": "image", "src": r["img"].get("src")}) for _, r in page_doc.run_images(doc)]  # 글자처럼 놓인 그림(글 조각 img)도
    for _, b in [*page_doc.walk(doc), *floats, *inline]:
        src = b.get("src") if b.get("type") == "image" else None
        if not isinstance(src, str) or src in out or re.match(r"^(https?:|data:)", src):
            continue
        p = (root / src).resolve()
        if root not in p.parents or not p.is_file():
            continue
        try:
            from PIL import Image
            with Image.open(p) as im:
                w, h = im.size
            out[src] = (p.read_bytes(), w, h)
        except Exception:  # noqa: BLE001 - 읽지 못하는 그림은 뺀다
            continue
    return out


def export(doc, out, fonts=None, colors=None, root=None, update_fields=True, toc_pages=None):
    """파일로 쓴다 - out 경로를 돌려준다. update_fields=False = Word PDF 변환용(목차 갱신은 render_docx.ps1 이 한다 - 열 때 묻는 창이 자동화를 막지 않게)."""
    from common import WORKSPACE
    images = _collect_images(doc, root or WORKSPACE)
    data = build(doc, fonts, colors, images, toc_pages=toc_pages, update_fields=update_fields)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_bytes(data)
    # Windows 에서는 방금 내려받는 중이거나(서버가 읽는 중) Word·백신이 쥐고 있는 파일을 바꿔치기 못 한다 - 점점 길게 다시 시도(모두 약 9초)
    import time
    for k in range(10):
        try:
            tmp.replace(out)
            break
        except PermissionError:
            if k == 9:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(0.2 * (k + 1))
    return out


def workspace_tokens():
    """작업 공간 토큰에서 글꼴·색을 꺼낸다(없으면 기본값) - 화면이 쓰는 것과 같은 tokens."""
    try:
        from common import resolve_tokens
        t = resolve_tokens()
    except Exception:  # noqa: BLE001
        return {}, {}
    return token_maps(t)


# 페이지 스타일이 쓰는 이름 → 템플릿 토큰 이름(화면 page.js 의 TOKEN_ALIAS 와 같다)
COLOR_ALIAS = {"accent": "primary", "muted": "on-surface-variant", "ink": "on-surface"}
FONT_ALIAS = {"title": "heading"}


def token_maps(t):
    """템플릿 토큰(tokens.json) → (글꼴 {역할: {latin, ea}}, 색 {이름: #RRGGBB}) - 별칭(accent·muted·ink · title)을 채운다."""
    fonts = {}
    for k, v in (t.get("fonts") or {}).items():
        if isinstance(v, dict) and (v.get("latin") or v.get("ea")):
            fonts[k] = {"latin": v.get("latin") or v.get("ea"), "ea": v.get("ea") or v.get("latin")}
        elif isinstance(v, str) and v:
            fonts[k] = v.split(",")[0].strip().strip("\"'")
    for alias, name in FONT_ALIAS.items():
        if name in fonts and alias not in fonts:
            fonts[alias] = fonts[name]
    colors = {k: v for k, v in (t.get("colors") or {}).items() if isinstance(v, str) and re.fullmatch(r"#?[0-9a-fA-F]{6}", v)}
    for alias, name in COLOR_ALIAS.items():
        if name in colors and alias not in colors:
            colors[alias] = colors[name]
    return fonts, colors


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from common import OUT, load_deck, safe_id  # -W <작업 공간> 을 읽고 인자에서 뺀다 - 인자를 읽기 전에
    ap = argparse.ArgumentParser(description="페이지 문서 → docx")
    ap.add_argument("id")
    ap.add_argument("--out")
    ap.add_argument("--toc-pages", help="목차 쪽 번호 JSON 파일 {제목 블록 id: 글} - 편집기가 매긴 값(서버가 넘긴다). 항목이 다 있으면 PAGEREF 결과로 채우고 updateFields 를 넣지 않는다")
    ap.add_argument("--for-pdf", action="store_true", help="Word PDF 변환용 - 목차가 있어도 updateFields 를 넣지 않는다(render_docx.ps1 이 목차를 갱신)")
    a = ap.parse_args()
    safe_id(a.id)
    doc = load_deck(a.id)
    if doc.get("kind") != "page":
        sys.exit(f"페이지 문서가 아니다: {a.id} (kind = {doc.get('kind') or 'deck'})")
    fonts, colors = workspace_tokens()
    toc_pages = None
    if a.toc_pages:
        import json
        try:
            got = json.loads(Path(a.toc_pages).read_text(encoding="utf-8"))
            toc_pages = {str(k): str(v) for k, v in got.items()} if isinstance(got, dict) else None
        except (OSError, ValueError):
            toc_pages = None  # 못 읽으면 쪽 번호 없이(updateFields) - 내보내기는 그대로
    out = export(doc, Path(a.out) if a.out else OUT / f"{a.id}.docx", fonts, colors, update_fields=not a.for_pdf, toc_pages=toc_pages)
    print(out)
    for m in shape_style.export_notes(doc.get("objects")):  # 그대로 옮기지 못한 것(흐림 톤 그림 - 0.26.65) - 서버가 응답 warnings 로
        print(shape_style.NOTICE + m)


if __name__ == "__main__":
    main()
