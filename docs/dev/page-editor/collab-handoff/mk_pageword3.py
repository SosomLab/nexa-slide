# Word 충실도 3(개발 feat/page-word-3 0f11086 - a0493f2 책갈피·링크·참조·캡션 · e955677 목록 start · 7aa9529 스타일 창·서식 복사 · 396804c 쪽 배경·테두리 ·
#   7a24eec 표 칸 여백·세로 글 · 2d38182 기호 창 · e7d6645 각주 서식 · 0f11086 글자 수)   페이지 편집기 화면 시나리오 → studio/tests/scenarios/pageword3_test.json
# ① 도구줄 [삽입](data-act=xref - 84adbfb 에서 [참조] 이름이 [삽입] 으로 · 항목 이름 그대로): 책갈피…(p1 '목표') → 상호 참조 - 글(r1 → 목표) · 쪽 번호(r2 → 제목 h1b = 2쪽) · 문서 안 링크(lk '여기를' → #목표) · 캡션 번호 그림 n 두 번(cap1 · cap2 = 1 · 2)
#    → p1 끝에 실제 입력 ' 고침' → r1 필드 값이 바뀜 · 필드 · 링크 실제 Ctrl+누르기 → 캐럿이 p1 머리
#    → 레이블 참조(abc674a show label): cap1 끝에 실제 입력 ' 구조도' · 책갈피 '구조도' · r1 에 상호 참조 - 글('그림 1 구조도') → 편집기 insertField 로 show label 로 바꿈(메뉴 없음) → '그림 1' · 저장본 · ⑩ 왕복 유지 · document.xml _RefL_cap1
# ② 스타일 창(#selStyle 끝 항목 '스타일 관리…' - 84adbfb 에서 [스타일…] 단추를 없앰): 새 스타일(st1 → s1 '강조 문단') → st2 도 s1(#selStyle) → 창에서 크기 14 · 색 #c00000 적용 → 두 문단 모두 14pt · 빨강 → 지우기(두 문단 본문으로) → 실행 취소(되돌아옴)
# ③ 🖌 서식 복사(data-act=paint): 한 번(f2 Gamma) · 두 번 = 계속(Delta · Epsilon, 그 뒤 실제 Esc 로 끝) · 한 번 + 실제로 그냥 누르기(f3 의 Zeta 낱말 전체) - 글자 굵게 · 색 + 문단 가운데
# ④ 쪽 설정(data-act=setup): 쪽 배경색 #fff2cc · 쪽 테두리 이중선 1.5pt #1f4e79 → --paper · 종이 장 바탕 · 쪽마다 .pg-pgborder(NexaPage.pageBorderCss 실측) · 인쇄 규칙(print-color-adjust) 덤프
# ⑤ 표 칸 메뉴(오른쪽 단추 contextmenu) › 모양 › 칸 글 세로로(c11 dir vert · writing-mode) · 칸 여백…(c12 '1, 2, 3, 4' → pads · td padding)
# ⑥ 기호 창([삽입] › 기호… - 84adbfb 에서 Ω 단추를 없앰): 화살표 → · 수학 ± · 원문자 ① 이어 넣기(창은 열린 채) → y1 '기호:→±①' · 최근 탭 ①±→ · Esc 닫기 (localStorage nexa-symbols-recent 는 처음 값으로 되돌림)
# ⑦ 각주 글 서식(굵게 · 기울임 · 색 · 링크) 든 DOCX(아래 docx() 가 zip 으로 XML 직접)를 가져오기 → fnr · 둘째 각주는 서식 없음(fnr 없음) → 고정 id zpageword3fn 으로 옮겨 열기 → 쪽 아래 각주(#fnotes .pg-fnote)가 서식째
# ⑧ 아래 칩 #pageInfo → 글자 수 창(쪽 · 낱말 · 글자 · 문단 · 표 칸) · 표 칸 끔 · 각주 켬 = NexaPage.countText 실측값 (localStorage nexa-page-count 되돌림)
# ⑨ [목록…] 창: n1~n3 에 시작 3 → n1 에만 start 3(n2 · n3 없음 - e955677 fixStarts) · 머리 3. 4. 5.
# ⑩ 편집기 문서 = 모형(MODEL) · DOCX 왕복(POST /api/export → import) = 기대값(export_docx.build → import_docx.read 실측) · 각주 문서(zpageword3fn)도 왕복
# ⑪ 정리 - zpageword3 · zpageword3fn · 가져온 문서 지우기(휴지통) · /api/decks 목록 글에 없음 · localStorage 두 키 처음 값으로
# 기대값 실측(2026-12-21 f4857d7 · 재실측 abc674a/795b320 - label 단계 · COUNT8 · EXP10 · 서버 · 브라우저 · Word 없이): page_doc · export_docx.build → import_docx.read(BytesIO) · node page-render.js(pageBorderCss · countText · markers) · nexa-symbols.js(pushRecent)
# 뺀 것: 실제 인쇄(window.print) - @page · 인쇄 CSS 규칙 덤프까지 · 줄 번호(화면에 그리지 않음) · 행 cantSplit · 표 스타일 굽기(가져오기 전용 - page_docx_fidelity_test 가 덮음)
# 실행: clipx_run.py pageword3_test   ·   생성: python mk_pageword3.py [--out <json>]
import base64
import io
import json
import sys
import zipfile
from pathlib import Path

SC = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
DECK = "zpageword3"
FNDECK = "zpageword3fn"
TITLE = "Word 충실도 3 시험"
OBJ = "￼"


# ---------------------------------------------------------------- 시험 문서
def P_(i, t, **kw):
    return {"id": i, "type": "p", "runs": [{"t": t}] if t else [], **kw}


def CELL(i, t):
    return {"id": i, "blocks": [P_(i + "p", t)]}


NUM = {"kind": "number", "level": 0}
BLOCKS = [P_("h1a", "1장 참조 시험", style="h1"), P_("p1", "목표 문단 글"), P_("r1", "참조 글: "), P_("r2", "참조 쪽: "), P_("lk", "여기를 누르면 목표로"), P_("cap1", ""), P_("cap2", ""),
          {"id": "br1", "type": "break", "kind": "page"},
          P_("h1b", "2장 둘째 쪽", style="h1"), P_("st1", "스타일 문단 하나"), P_("st2", "스타일 문단 둘"),
          {"id": "f1", "type": "p", "runs": [{"t": "Alpha", "b": True, "c": "#c00000"}, {"t": " Beta"}], "align": "center"}, P_("f2", "Gamma Delta Epsilon"), P_("f3", "Zeta Eta"),
          {"id": "t1", "type": "table", "cols": [80, 80], "rows": [{"id": "t1r1", "cells": [CELL("c11", "칸 하나"), CELL("c12", "칸 둘")]}, {"id": "t1r2", "cells": [CELL("c21", "칸 셋"), CELL("c22", "칸 넷")]}]},
          P_("y1", "기호:"), {"id": "fnp", "type": "p", "runs": [{"t": "각주 자리", "fn": "본문 각주 글"}, {"t": " 뒤 글"}]},
          P_("n1", "번호 하나", list=dict(NUM)), P_("n2", "번호 둘", list=dict(NUM)), P_("n3", "번호 셋", list=dict(NUM)), P_("z9", "끝 문단")]
STYLE_S1 = {"name": "강조 문단", "based": "body", "color": "#c00000", "size": 14}
PAGE_AFTER = {"bg": "#fff2cc", "border": {"w": 1.5, "c": "#1f4e79", "dash": "double", "space": 24}}
SYMS = ["→", "±", "①"]  # 화살표 · 수학 · 원문자 탭에 든 글자(nexa-symbols.js SETS - data-ch 로 누른다)


def model_main():
    """①~⑨ 를 마친 뒤 기대하는 문서(page.js 동작을 읽고 정한 값 - ⑧ ⑩ 기대값 실측의 입력)"""
    bs = json.loads(json.dumps(BLOCKS))
    B, R = {b["id"]: b for b in bs}, {"b": True, "c": "#c00000"}
    B["p1"].update(runs=[{"t": "목표 문단 글 고침"}], bm="목표")
    B["r1"]["runs"].append({"t": OBJ, "ref": {"to": "목표"}})
    B["r2"]["runs"].append({"t": OBJ, "ref": {"to": "h1b", "show": "page"}})
    B["lk"]["runs"] = [{"t": "여기를", "link": "#목표"}, {"t": " 누르면 목표로"}]
    for k in ("cap1", "cap2"):
        B[k]["runs"] = [{"t": "그림 "}, {"t": OBJ, "seq": "그림"}]
    B["cap1"]["runs"].append({"t": " 구조도"})  # ① 레이블 참조 - 캡션 뒤 글 · 책갈피 '구조도'(레이블 참조는 '그림 1' 까지만)
    B["cap1"]["bm"] = "구조도"
    B["r1"]["runs"].append({"t": OBJ, "ref": {"to": "구조도", "show": "label"}})
    B["st1"]["style"] = B["st2"]["style"] = "s1"
    B["f2"].update(runs=[{"t": "Gamma", **R}, {"t": " "}, {"t": "Delta", **R}, {"t": " "}, {"t": "Epsilon", **R}], align="center")
    B["f3"].update(runs=[{"t": "Zeta", **R}, {"t": " Eta"}], align="center")
    B["t1"]["rows"][0]["cells"][0]["dir"] = "vert"
    B["t1"]["rows"][0]["cells"][1]["pads"] = {"t": 1, "r": 2, "b": 3, "l": 4}
    B["y1"]["runs"] = [{"t": "기호:" + "".join(SYMS)}]
    B["n1"]["list"]["start"] = 3
    return {"blocks": bs, "styles_add": {"s1": STYLE_S1}, "page": PAGE_AFTER}


def base_doc(m, i=DECK, title=TITLE):
    """측정용 - MAKE 와 같은 바탕(zzcmpage = page_doc.new_page) 에 모형을 얹은 문서"""
    import page_doc  # 측정 때만(생성에는 안 쓴다)
    d = page_doc.new_page("zzcmpage", "공용 동작 페이지")
    d = {**d, "id": i, "title": title, "blocks": m["blocks"], "objects": []}
    pg = {**d["page"], "header": {"blocks": []}, "footer": {"blocks": []}, "number": {"show": False, "pos": "footer-center"}, "first": None}
    pg.pop("even", None)
    pg.update(m.get("page") or {})
    d["page"] = pg
    d["styles"] = {**d["styles"], **(m.get("styles") or {}), **(m.get("styles_add") or {})}
    return d


# 요약(⑩ - 화면 JS sumD 와 같은 꼴 · 측정에 쓴다). 스타일은 이름으로(가져오면 id 가 바뀔 수 있다) · 객체 값은 키 정렬 JSON
DEF_STYLES = ["body", "h1", "h2", "h3", "h4", "h5", "h6", "title", "quote", "caption"]
LK = ["kind", "level", "fmt", "pat", "start", "multi", "cont", "restart", "bullet"]


def _fx(o):
    if isinstance(o, float) and o.is_integer():
        return int(o)
    if isinstance(o, dict):
        return {k: _fx(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_fx(v) for v in o]
    return o


def _cj(o):
    return json.dumps(_fx(o), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sv(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (dict, list)):
        return _cj(v)
    return str(_fx(v))


def summ_doc(d):
    st = d.get("styles") or {}
    name = lambda k: (st[k].get("name") or k) if k and k in st else k  # noqa: E731
    txt = lambda b: "".join(r.get("t", "") for r in b.get("runs") or [])  # noqa: E731

    def sb(b):
        if b.get("type") == "p":
            r = {"t": txt(b)}
            if b.get("style"):
                r["style"] = name(b["style"])
            for k in ("align", "bm"):
                if k in b:
                    r[k] = b[k]
            if b.get("list"):
                r["list"] = {k: b["list"][k] for k in LK if k in b["list"]}
            r["runs"] = ["&".join(k + "=" + _sv(x[k]) for k in sorted(x)) for x in b.get("runs") or []]
            return r
        if b.get("type") == "table":
            return {"table": [[{"t": "|".join(txt(x) for x in c.get("blocks") or []), **{k: c[k] for k in ("pad", "pads", "dir") if k in c}} for c in row.get("cells") or []] for row in b.get("rows") or []]}
        return {"type": b.get("type"), "kind": b.get("kind") or ""}
    cust = [{**{k: s[k] for k in ("name", "color", "size", "bold", "italic", "align") if k in s}, **({"based": name(s["based"])} if s.get("based") else {})}
            for k, s in st.items() if k not in DEF_STYLES]
    pg = d.get("page") or {}
    return _fx({"blocks": [sb(b) for b in d.get("blocks") or [] if b.get("type") != "endnotes"], "styles": cust, "page": {k: pg[k] for k in ("bg", "border") if k in pg}})


# ---------------------------------------------------------------- ⑦ 가져올 DOCX(zip 으로 XML 직접 · 날짜 고정 - 생성할 때마다 같은 바이트) - 각주 글에 서식 · 링크
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CT = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
      '<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/></Types>')
PK = '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
RELS = PK + f'<Relationship Id="rId1" Type="{RT}/officeDocument" Target="word/document.xml"/></Relationships>'
DRELS = PK + f'<Relationship Id="rIdS" Type="{RT}/styles" Target="styles.xml"/><Relationship Id="rIdF" Type="{RT}/footnotes" Target="footnotes.xml"/></Relationships>'
FRELS = PK + f'<Relationship Id="rIdL" Type="{RT}/hyperlink" Target="https://example.com/fn" TargetMode="External"/></Relationships>'


def run(t, rpr=""):
    return f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{t}</w:t></w:r>'


def para(inner, ppr=""):
    return f'<w:p>{"<w:pPr>" + ppr + "</w:pPr>" if ppr else ""}{inner}</w:p>'


FREF = lambda i: f'<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteReference w:id="{i}"/></w:r>'  # noqa: E731
FNOTE_REF = '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/></w:r>'
FOOTNOTES = (f'<?xml version="1.0" encoding="UTF-8"?><w:footnotes {NS}>'
             '<w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>'
             '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>'
             '<w:footnote w:id="1">' + para(FNOTE_REF + run(" 각주 ") + run("굵게", "<w:b/>") + run(" · ") + run("기울임", "<w:i/>") + run(" · ") + run("빨강", '<w:color w:val="FF0000"/>')
                                         + run(" · ") + '<w:hyperlink r:id="rIdL">' + run("링크") + '</w:hyperlink>') + '</w:footnote>'
             '<w:footnote w:id="2">' + para(FNOTE_REF + run(" 그냥 각주")) + '</w:footnote></w:footnotes>')


def docx(body):
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as z:
        def put(name, s):
            z.writestr(zipfile.ZipInfo(name, date_time=(2026, 12, 21, 0, 0, 0)), s.encode("utf-8"), zipfile.ZIP_DEFLATED)
        put("[Content_Types].xml", CT)
        put("_rels/.rels", RELS)
        put("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {NS}><w:body>{body}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                                 '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr></w:body></w:document>')
        put("word/_rels/document.xml.rels", DRELS)
        put("word/styles.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:styles {NS}><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style></w:styles>')
        put("word/footnotes.xml", FOOTNOTES)
        put("word/_rels/footnotes.xml.rels", FRELS)
    return bio.getvalue()


DOCX7 = base64.b64encode(docx(para(run("본문 하나") + FREF(1) + run(" 뒤")) + para(run("본문 둘") + FREF(2)))).decode("ascii")

# ---------------------------------------------------------------- 기대값(실측 2026-12-21 f4857d7 - 메모리 · 서버 · 브라우저 · Word 없이)
EXP_FN_TXT = "각주 굵게 · 기울임 · 빨강 · 링크"
# ⑩ 편집기 문서 요약 = 모형 요약(스타일 이름만 있으면 된다 - 기본 스타일 정의는 요약에 안 든다)
MODEL10 = summ_doc({"blocks": model_main()["blocks"], "styles": {"body": {"name": "본문"}, "h1": {"name": "제목 1", "based": "body"}, "s1": STYLE_S1}, "page": PAGE_AFTER})
# ⑩ 왕복 = 모형과 세 곳만 다르다(export_docx.build → import_docx.read 실측):
#   ㉠ 제목을 블록 id 로 가리킨 쪽 번호 참조 → 내보낼 때 숨은 책갈피 _Ref_h1b 로 감싸고, 가져오면 h1b.bm = '_Ref_h1b' · ref.to = '_Ref_h1b'(a0493f2 설계 - '가리키는 숨은 _Ref…')
#   ㉡ 여러 글자에 건 각주(fnp '각주 자리') → Word 각주는 자리 하나라 가져오면 마지막 글자 '리' 에만 fn(번호 자리는 같다)
#   쪽 번호 참조의 결과 글은 편집기가 쪽 번호를 넘기지 않아('{}') 비고 settings updateFields 가 켜진다 - 가져온 모형에는 영향 없음
EXP10 = json.loads(json.dumps(MODEL10))
for _b in EXP10["blocks"]:
    if _b.get("t") == "참조 쪽: " + OBJ:
        _b["runs"][1] = _b["runs"][1].replace('"to":"h1b"', '"to":"_Ref_h1b"')
    if _b.get("t") == "2장 둘째 쪽":
        _b["bm"] = "_Ref_h1b"
    if _b.get("t") == "각주 자리 뒤 글":
        _b["runs"] = ["t=각주 자", "fn=본문 각주 글&t=리", "t= 뒤 글"]
_FNR = [{"t": "각주 "}, {"t": "굵게", "b": True}, {"t": " · "}, {"t": "기울임", "i": True}, {"t": " · "}, {"t": "빨강", "c": "#ff0000"}, {"t": " · "}, {"t": "링크", "link": "https://example.com/fn"}]
# ⑦ 가져온 각주 문서 요약 - 각주 1 = fn 글 + fnr(서식 조각) · 각주 2 = fn 글만(서식 없음 → fnr 없음) · 각주는 참조 앞 마지막 글자에. 경고 없음
EXP7 = {"blocks": [{"t": "본문 하나 뒤", "runs": ["t=본문 하", f"fn={EXP_FN_TXT}&fnr={_cj(_FNR)}&t=나", "t= 뒤"]}, {"t": "본문 둘", "runs": ["t=본문 ", "fn=그냥 각주&t=둘"]}], "styles": [], "page": {}}
EXP10FN = EXP7  # 각주 문서 왕복 = 가져온 그대로(실측)
#   ㉢ 레이블 참조(r1 → 책갈피 '구조도' show label) = 왕복해도 {to:'구조도',show:'label'} · cap1.bm '구조도' 그대로(문단 전체 책갈피 = bm · 레이블 책갈피는 별칭 - abc674a 실측)
#      document.xml = cap1 에 bookmarkStart '구조도'(문단 전체) 안쪽으로 '_RefL_구조도'(머리부터 SEQ 뒤까지) · r1 = REF _RefL_구조도 \h. 두 번째 왕복도 같은 요약(실측 73ef3fc - 레이블 책갈피 이름은 문단 책갈피 이름에서)
LABEL_TXT, FULL_TXT = "그림 1", "그림 1 구조도"  # cap1 의 레이블 참조 값 · 글 참조 값 - 화면 NexaPage.blockText(…, label) = 서버 page_doc.block_text(label=True) 실측
DOCX10_NEED = ['w:name="_RefL_구조도"', 'REF _RefL_구조도 \\h', 'w:name="구조도"']  # ⑩ 내보낸 document.xml 에 든 글(export_docx.build 실측)
# ④ NexaPage.pageBorderCss(모형) - node 실측(쪽 가장자리에서 24pt = 8.4672mm · 이중선은 최소 1.5pt)
BORDER_CSS = {"top": "8.4672mm", "right": "8.4672mm", "bottom": "8.4672mm", "left": "8.4672mm", "border": "1.5pt double #1f4e79"}
# ⑧ NexaPage.countText(모형, {cells, notes}) - node 실측. t/f = 표 칸 · 각주 포함 여부
COUNT8 = {"tf": {"chars": 157, "noSpace": 122, "words": 54, "paras": 23, "cells": 4}, "ff": {"chars": 144, "noSpace": 113, "words": 46, "paras": 19, "cells": 0},
          "ft": {"chars": 151, "noSpace": 118, "words": 49, "paras": 20, "cells": 0}, "tt": {"chars": 164, "noSpace": 127, "words": 57, "paras": 24, "cells": 4}}  # cap1 ' 구조도' 로 +4 · +3 · +1(node 재실측)
MARK9 = ["3.", "4.", "5."]  # NexaPage.markers(모형) - node 실측

# ---------------------------------------------------------------- 공용 도우미
H = r"""const w=(n)=>new Promise(r=>setTimeout(r,n)); const q=(s)=>document.querySelector(s); const qa=(s)=>[...document.querySelectorAll(s)]; const J=(o)=>JSON.stringify(o);
const pick=(o,ks)=>{const r={}; for(const k of ks) if(o&&o[k]!==undefined) r[k]=o[k]; return r;};
const CJ=(o)=>o!==null&&typeof o==='object'?(Array.isArray(o)?'['+o.map(CJ).join(',')+']':'{'+Object.keys(o).sort().filter(k=>o[k]!==undefined).map(k=>J(k)+':'+CJ(o[k])).join(',')+'}'):J(o);
const nr=(rs)=>(rs||[]).map(r=>Object.keys(r).sort().map(k=>k+'='+(r[k]!==null&&typeof r[k]==='object'?CJ(r[k]):String(r[k]))).join('&'));
const txt=(b)=>(b.runs||[]).map(r=>r.t||'').join('');
const LK=['kind','level','fmt','pat','start','multi','cont','restart','bullet'], DEFS=['body','h1','h2','h3','h4','h5','h6','title','quote','caption'];
const sumD=(d)=>{const st=d.styles||{}; const nm=(k)=>k&&st[k]?(st[k].name||k):k;
  const sb=(b)=>{ if(b.type==='p'){const r={t:txt(b)}; if(b.style) r.style=nm(b.style); for(const k of ['align','bm']) if(b[k]!==undefined) r[k]=b[k]; if(b.list) r.list=pick(b.list,LK); r.runs=nr(b.runs); return r;}
    if(b.type==='table') return {table:(b.rows||[]).map(row=>(row.cells||[]).map(c=>({t:(c.blocks||[]).map(txt).join('|'),...pick(c,['pad','pads','dir'])})))}; return {type:b.type,kind:b.kind||''}; };
  const cust=Object.entries(st).filter(([k])=>!DEFS.includes(k)).map(([k,s])=>({...pick(s,['name','color','size','bold','italic','align']),...(s.based?{based:nm(s.based)}:{})}));
  return {blocks:(d.blocks||[]).filter(b=>b.type!=='endnotes').map(sb), styles:cust, page:pick(d.page||{},['bg','border'])};};
const post=async(body)=>{const r=await fetch('/api/decks',{method:'POST',headers:{'Content-Type':'application/json'},body:J(body)}); let j=null; try{j=await r.json();}catch(e){} return j||{st:r.status};};
const del=async(id)=>!!(await post({action:'delete',id})).ok;
const getDeck=async(id)=>await (await fetch('/api/deck/'+id,{cache:'no-store'})).json();
const b64e=(buf)=>{const u=new Uint8Array(buf); let s=''; for(let i=0;i<u.length;i+=0x8000) s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000)); return btoa(s);};
const keepImp=(id)=>{const a=JSON.parse(sessionStorage.getItem('pw3_imp')||'[]'); a.push(id); sessionStorage.setItem('pw3_imp',J(a));};
const dropImp=(id)=>{const a=JSON.parse(sessionStorage.getItem('pw3_imp')||'[]').filter(x=>x!==id); sessionStorage.setItem('pw3_imp',J(a));};
const diff=(g,e)=>{const out=[]; const walk=(a,b,p)=>{ if(CJ(a)===CJ(b)) return; if(a&&b&&typeof a==='object'&&typeof b==='object'&&out.length<6){ for(const k of new Set([...Object.keys(a),...Object.keys(b)])) walk(a[k],b[k],p+'.'+k); } else if(out.length<6) out.push({at:p,got:a,want:b}); }; walk(g,e,''); return out;};
"""
PGW = r"""const E=NexaPageEditor, S=E.S; const B=()=>S.deck.blocks; const blk=(id)=>B().find(b=>b.id===id); const el=(id)=>q('#ed > [data-id="'+id+'"]');
const sel=async(id,a,id2,f)=>{E.ed.focus(); E.ed.select({id,off:a},{id:id2||id,off:f==null?a:f}); document.dispatchEvent(new Event('selectionchange')); await w(250);};
const dlg=()=>q('.dlg-back .dlg'); const dq=(s)=>q('.dlg-back '+s);
const tool=async(act)=>{const b=q('#tools [data-act="'+act+'"]'); if(!b) throw new Error('도구줄에 '+act+' 없음'); b.click(); if(!await until(()=>dlg(),3000)) throw new Error(act+' 창이 안 열림 · 알림 '+((q('#toast')||{}).textContent||'')); await w(150); return dlg().getAttribute('aria-label');};
const styleMgr=async()=>{const ss=q('#selStyle'); if(!ss) throw new Error('도구줄에 #selStyle 없음'); const o=[...ss.options].find(x=>x.textContent.trim()==='스타일 관리…'); if(!o) throw new Error('#selStyle 에 스타일 관리… 없음: '+[...ss.options].map(x=>x.textContent).join(' | ')); ss.value=o.value; ss.dispatchEvent(new Event('change',{bubbles:true})); if(!await until(()=>dlg(),3000)) throw new Error('스타일 창이 안 열림 · 알림 '+((q('#toast')||{}).textContent||'')); await w(150); return dlg().getAttribute('aria-label');};
const setv=(s,v)=>{const x=dq(s); if(!x) throw new Error('창에 '+s+' 없음'); if(x.type==='checkbox') x.checked=!!v; else x.value=String(v); x.dispatchEvent(new Event('input',{bubbles:true})); x.dispatchEvent(new Event('change',{bubbles:true}));};
const okDlg=async()=>{dq('.foot .btn.primary').click(); await w(500); const e=(dq('.err')||{}).textContent||''; if(dlg()) throw new Error('창이 안 닫힘: '+e); await w(300);};
const saved=async()=>{await until(()=>!S.dirty,10000); await w(300);};
const menuBtn=(t,exact)=>qa('.menu:not(.nx-sym) button').find(b=>exact?b.textContent.trim()===t:b.textContent.includes(t))||null;
const menuPath=async(path)=>{ for(const t of path){ const b=await until(()=>menuBtn(t,t.endsWith('…')),3000); if(!b) throw new Error('메뉴에 '+t+' 없음: '+qa('.menu:not(.nx-sym) button').map(x=>x.textContent.trim()).join(' | ')); b.click(); await w(300);} };
const xref=async(path)=>{const b=q('#tools [data-act="xref"]'); if(!b) throw new Error('도구줄에 xref 없음'); b.click(); await menuPath(path);};
const withPrompt=async(ans,fn)=>{const op=window.prompt; let asked=null; window.prompt=(t,v)=>{asked=t; return ans;}; try{ await fn(); await w(400);} finally { window.prompt=op; } return asked;};
const fld=(id,k)=>qa('#ed [data-id="'+id+'"] .nt-fld')[k||0]||null;
const mk=(id)=>{const e=q('#ed > [data-id="'+id+'"]'); return e?e.dataset.marker:null;};
const caret=()=>{const s=E.ed.selection(); return s?[s.a.id,s.a.off,s.f.id,s.f.off]:null;};
const paintBtn=()=>q('#tools [data-act="paint"]');
const painting=()=>({on:!!(paintBtn()&&paintBtn().classList.contains('on')), body:document.body.classList.contains('pg-painting')});
const mouseup=async()=>{q('#ed').dispatchEvent(new MouseEvent('mouseup',{bubbles:true,cancelable:true,button:0})); await w(300);};
const rgb=(e)=>e?getComputedStyle(e).color:null;
"""
PG0 = H + r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('#ed [data-id="h1a"]'),20000); await w(300);
""" + PGW
PGF = H + r"""await until(()=>window.NexaPageEditor&&document.body.dataset.ready==='1'&&q('#ed [data-fn]'),20000); await w(300);
""" + PGW
BARE = H

KEY = lambda key, code, vk, mods=0: [{"method": "Input.dispatchKeyEvent", "params": {"type": "rawKeyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}, "wait": 30},  # noqa: E731
                                     {"method": "Input.dispatchKeyEvent", "params": {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": mods}, "wait": 400}]
ESC = KEY("Escape", "Escape", 27)
INS = lambda t, wait=600: [{"method": "Input.insertText", "params": {"text": t}, "wait": wait}]  # noqa: E731
J_ = lambda o: json.dumps(o, ensure_ascii=False)  # noqa: E731

MAKE = (r"""const put=async(id,d)=>(await fetch('/api/deck/'+id+'?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)})).status;
const tp=await (await fetch('/api/deck/zzcmpage')).json(); delete tp.version;
const pg={...(tp.page||{}),header:{blocks:[]},footer:{blocks:[]},number:{show:false,pos:'footer-center'},first:null}; delete pg.even;
const d={...tp,id:'%s',title:%s,blocks:%s,objects:[],page:pg}; delete d.comments;
sessionStorage.removeItem('pw3_imp');
if(sessionStorage.getItem('pw3_ls')===null) sessionStorage.setItem('pw3_ls',JSON.stringify({sym:localStorage.getItem('nexa-symbols-recent'),cnt:localStorage.getItem('nexa-page-count')}));
const st=await put('%s',d); return st===200||JSON.stringify({st});""" % (DECK, J_(TITLE), J_(BLOCKS), DECK))


def step(name, js, pre=None, cdp=None, cdpjs=None, dump=False, base=None, timeout=None):
    s = {"name": name}
    if pre:
        s["pre"] = (base or PG0) + pre
    if cdpjs:
        s["cdpJs"] = (base or PG0) + cdpjs
    if cdp:
        s["cdp"] = cdp
    s["js"] = (base or PG0) + js
    if dump:
        s["dump"] = True
    if timeout:
        s["timeout"] = timeout
    return s


# 실제 마우스 누르기(요소의 지금 자리 - cdpJs). mods 2 = Ctrl
CLICK_AT = r"""const P=(type,x,y,o)=>({method:'Input.dispatchMouseEvent',params:Object.assign({type,x,y,button:type==='mouseMoved'?'none':'left',buttons:0,clickCount:1,modifiers:%d},o||{}),wait:80});
const clickAt=(x,y)=>J([P('mouseMoved',x,y),P('mousePressed',x,y,{buttons:1}),{...P('mouseReleased',x,y),wait:700}]);
"""

# ① 참조
S1A = r"""await sel('p1',2); const asked=await withPrompt('목표',()=>xref(['책갈피…']));
const r={asked:!!asked, bm:blk('p1').bm, bmOnly:B().filter(b=>b.bm).map(b=>b.id)};
return r.asked&&r.bm==='목표'&&J(r.bmOnly)===J(['p1'])||J(r);"""
S1B = r"""await sel('r1',txt(blk('r1')).length); await xref(['상호 참조 - 글','책갈피 목표 - 목표 문단 글']);
await until(()=>fld('r1')&&fld('r1').dataset.v==='목표 문단 글',4000);
const r={runs:nr(blk('r1').runs), v:fld('r1')&&fld('r1').dataset.v, ref:fld('r1')&&[fld('r1').dataset.ref,fld('r1').dataset.show]};
return J(r.runs)===J(['t=참조 글: ','ref={"to":"목표"}&t=%s'])&&r.v==='목표 문단 글'&&J(r.ref)===J(['목표','text'])||J(r);""" % OBJ
S1C = r"""await sel('r2',txt(blk('r2')).length); await xref(['상호 참조 - 쪽 번호','제목 1 · 2장 둘째 쪽']);
await until(()=>fld('r2')&&fld('r2').dataset.v==='2',6000);
const pbox=qa('#covers .pg-pagebox'); const pageOf=(e)=>{let k=-1; const y=e.getBoundingClientRect().top+1; pbox.forEach((b,i)=>{ if(b.getBoundingClientRect().top<=y+0.5) k=i; }); return k;};
const r={runs:nr(blk('r2').runs), v:fld('r2')&&fld('r2').dataset.v, show:fld('r2')&&fld('r2').dataset.show, pg:pageOf(el('h1b'))+1, pages:S.pages};
return J(r.runs)===J(['t=참조 쪽: ','ref={"show":"page","to":"h1b"}&t=%s'])&&r.v==='2'&&r.show==='page'&&r.pg===2||J(r);""" % OBJ
S1D = r"""await sel('lk',0,'lk',3); await xref(['문서 안 링크','책갈피 목표 - 목표 문단 글']); await w(300);
const a=q('#ed > [data-id="lk"] .nt-link'); const r={runs:nr(blk('lk').runs), link:a&&a.dataset.link, t:a&&a.textContent};
return J(r.runs)===J(['link=#목표&t=여기를','t= 누르면 목표로'])&&r.link==='#목표'&&r.t==='여기를'||J(r);"""
S1E = r"""await sel('cap1',0); await xref(['캡션 번호 - 그림 n']); await sel('cap2',0); await xref(['캡션 번호 - 그림 n']);
await until(()=>fld('cap2')&&fld('cap2').dataset.v==='2',4000);
const r={c1:nr(blk('cap1').runs), c2:nr(blk('cap2').runs), v:[fld('cap1')&&fld('cap1').dataset.v, fld('cap2')&&fld('cap2').dataset.v], seq:[fld('cap1')&&fld('cap1').dataset.seq], shown:[el('cap1').textContent]};
const W=['t=그림 ','seq=그림&t=%s'];
return J(r.c1)===J(W)&&J(r.c2)===J(W)&&J(r.v)===J(['1','2'])&&r.seq[0]==='그림'||J(r);""" % OBJ
S1F_PRE = r"""await sel('p1',txt(blk('p1')).length); return true;"""
S1F = r"""const ok=await until(()=>fld('r1')&&fld('r1').dataset.v==='목표 문단 글 고침',4000);
const r={t:txt(blk('p1')), bm:blk('p1').bm, v:fld('r1')&&fld('r1').dataset.v, v2:fld('r2')&&fld('r2').dataset.v};
return !!ok&&r.t==='목표 문단 글 고침'&&r.bm==='목표'&&r.v2==='2'||J(r);"""
S1G_CDP = CLICK_AT % 2 + r"""await sel('z9',1); const f=fld('r1'); f.scrollIntoView({block:'center'}); await w(300); const b=f.getBoundingClientRect(); return clickAt(Math.round(b.left+b.width/2),Math.round(b.top+b.height/2));"""
S1G = r"""await w(300); const r={c:caret(), focus:!!(document.activeElement&&document.activeElement.closest&&document.activeElement.closest('#ed'))};
return J(r.c)===J(['p1',0,'p1',0])||J(r);"""
S1H_CDP = CLICK_AT % 2 + r"""await sel('z9',1); const a=q('#ed > [data-id="lk"] .nt-link'); a.scrollIntoView({block:'center'}); await w(300); const b=a.getBoundingClientRect(); return clickAt(Math.round(b.left+b.width/2),Math.round(b.top+b.height/2));"""
# ① 레이블 참조(show label) - 캡션 뒤 글 · 책갈피 · 글 참조(전체 글) → label 로 바꿈(메뉴가 없어 편집기 insertField 로 그 조각을 바꾼다 - putField 와 같은 길)
S1I_PRE = r"""await sel('cap1',txt(blk('cap1')).length); return true;"""
S1I = r"""const FULL=%s;
await until(()=>/ 구조도$/.test(txt(blk('cap1'))),4000); await sel('cap1',0); const asked=await withPrompt('구조도',()=>xref(['책갈피…']));
await sel('r1',txt(blk('r1')).length); await xref(['상호 참조 - 글','책갈피 구조도 - '+FULL]);
await until(()=>fld('r1',1)&&fld('r1',1).dataset.v===FULL,4000); const f=fld('r1',1);
const r={asked:!!asked, cap:nr(blk('cap1').runs), bm:blk('cap1').bm, runs:nr(blk('r1').runs), v:f&&f.dataset.v, show:f&&f.dataset.show};
return r.asked&&J(r.cap)===J(['t=그림 ','seq=그림&t=%s','t= 구조도'])&&r.bm==='구조도'&&J(r.runs)===J(['t=참조 글: ','ref={"to":"목표"}&t=%s','ref={"to":"구조도"}&t=%s'])&&r.v===FULL&&r.show==='text'||J(r);""" % (J_(FULL_TXT), OBJ, OBJ, OBJ)
S1J = r"""const LAB=%s, FULL=%s, W=['t=참조 글: ','ref={"to":"목표"}&t=%s','ref={"show":"label","to":"구조도"}&t=%s'];
const at=txt(blk('r1')).length-1; await sel('r1',at,'r1',at+1); E.ed.insertField({ref:{to:'구조도',show:'label'}});
await until(()=>fld('r1',1)&&fld('r1',1).dataset.show==='label'&&fld('r1',1).dataset.v===LAB,4000); await w(300); const f=fld('r1',1);
const r={runs:nr(blk('r1').runs), v:f&&f.dataset.v, show:f&&f.dataset.show, v0:fld('r1')&&fld('r1').dataset.v, n:qa('#ed [data-id="r1"] .nt-fld').length,
  bt:[NexaPage.blockText(S.deck,blk('cap1'),null,true), NexaPage.blockText(S.deck,blk('cap1'))], fv:NexaPage.fieldValue(S.deck,blk('r1').runs[2])};
await saved(); const sv=((await getDeck('%s')).blocks||[]).find(b=>b.id==='r1'); r.srv=sv?nr(sv.runs):null;
return J(r.runs)===J(W)&&r.v===LAB&&r.show==='label'&&r.v0==='목표 문단 글 고침'&&r.n===2&&J(r.bt)===J([LAB,FULL])&&r.fv===LAB&&J(r.srv)===J(W)||J(r);""" % (J_(LABEL_TXT), J_(FULL_TXT), OBJ, OBJ, DECK)

# ② 스타일 창
S2A = r"""await sel('st1',1); const lab=await styleMgr(); const n0=dq('#syList').options.length;
const asked=await withPrompt('강조 문단',async()=>{ dq('#syNew').click(); await until(()=>S.deck.styles.s1,3000); });
const r={lab, asked:!!asked, n0, s1:S.deck.styles.s1, st1:blk('st1').style, list:dq('#syList').value, name:dq('#syName').value, use:(dq('#syUse')||{}).textContent, del:dq('#syDel').disabled, opt:qa('#selStyle option').some(o=>o.value==='s1')};
dq('#syClose').click(); await w(300);
return lab==='스타일'&&r.asked&&J(r.s1)===J({name:'강조 문단',based:'body'})&&r.st1==='s1'&&r.list==='s1'&&r.name==='강조 문단'&&/1개/.test(r.use)&&!r.del&&r.opt&&!dlg()||J(r);"""
S2B = r"""await sel('st2',1); const ss=q('#selStyle'); ss.value='s1'; ss.dispatchEvent(new Event('change',{bubbles:true})); await w(300);
await sel('st1',1); await styleMgr(); const now=dq('#syList').value, use=(dq('#syUse')||{}).textContent;
setv('#sy_size',14); setv('#syColor','#c00000'); dq('#syOk').click(); await w(500); dq('#syClose').click(); await w(400);
const st=(id)=>({fs:el(id).style.fontSize, c:rgb(el(id))});
const r={now, use, s1:CJ(S.deck.styles.s1), st2:blk('st2').style, a:st('st1'), b:st('st2'), h:st('h1b').fs, closed:!dlg()};
return now==='s1'&&/2개/.test(use)&&r.s1===CJ(%s)&&r.st2==='s1'&&r.a.fs==='14pt'&&r.b.fs==='14pt'&&r.a.c==='rgb(192, 0, 0)'&&r.b.c==='rgb(192, 0, 0)'&&r.h!=='14pt'&&r.closed||J(r);""" % J_(STYLE_S1)
S2C = r"""await sel('st1',1); await styleMgr(); const now=dq('#syList').value; dq('#syDel').click(); await w(500);
const after=dq('#syList').value, toast=(q('#toast')||{}).textContent||''; dq('#syClose').click(); await w(400);
const r={now, after, s1:S.deck.styles.s1||null, st:[blk('st1').style||null, blk('st2').style||null], fs:[el('st1').style.fontSize, el('st2').style.fontSize], c:rgb(el('st1')), opt:qa('#selStyle option').some(o=>o.value==='s1'), toast};
return now==='s1'&&after==='body'&&!r.s1&&J(r.st)===J([null,null])&&r.fs[0]!=='14pt'&&r.fs[1]!=='14pt'&&r.c!=='rgb(192, 0, 0)'&&!r.opt&&/쓰던 문단 2개/.test(toast)||J(r);"""
S2D = r"""const u=q('#tools [data-act="undo"]'); u.click(); await until(()=>S.deck.styles.s1&&blk('st1').style==='s1',4000); await w(400);
const r={s1:CJ(S.deck.styles.s1), st:[blk('st1').style, blk('st2').style], fs:[el('st1').style.fontSize, el('st2').style.fontSize], c:rgb(el('st2'))}; await saved();
return r.s1===CJ(%s)&&J(r.st)===J(['s1','s1'])&&J(r.fs)===J(['14pt','14pt'])&&r.c==='rgb(192, 0, 0)'||J(r);""" % J_(STYLE_S1)

# ③ 서식 복사
S3A = r"""await sel('f1',2); paintBtn().click(); await w(450); const p0=painting();
await sel('f2',0,'f2',5); await mouseup(); const p1=painting();
const r={p0, p1, runs:nr(blk('f2').runs), al:blk('f2').align||null, sp:(()=>{const s=[...el('f2').querySelectorAll('span')].find(x=>x.textContent==='Gamma'); return s?{fw:s.style.fontWeight,c:getComputedStyle(s).color}:null;})()};
return r.p0.on&&r.p0.body&&!r.p1.on&&!r.p1.body&&J(r.runs)===J(['b=true&c=#c00000&t=Gamma','t= Delta Epsilon'])&&r.al==='center'&&r.sp&&r.sp.fw==='700'&&r.sp.c==='rgb(192, 0, 0)'||J(r);"""
S3B_PRE = r"""await sel('f1',2); const b=paintBtn(); b.click(); b.click(); b.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true})); await w(450); const p0=painting();
await sel('f2',6,'f2',11); await mouseup(); const p1=painting(); await sel('f2',12,'f2',19); await mouseup(); const p2=painting();
window.__pw3=J({p0,p1,p2,runs:nr(blk('f2').runs)}); return p0.on&&p1.on&&p2.on;"""
S3B = r"""await w(300); const r={...JSON.parse(window.__pw3||'{}'), p3:painting()};
return r.p0&&r.p0.on&&r.p1.on&&r.p2.on&&!r.p3.on&&!r.p3.body&&J(r.runs)===J(['b=true&c=#c00000&t=Gamma','t= ','b=true&c=#c00000&t=Delta','t= ','b=true&c=#c00000&t=Epsilon'])||J(r);"""
S3C_CDP = CLICK_AT % 0 + r"""await sel('f1',2); paintBtn().click(); await w(450); if(!painting().on) throw new Error('붓이 안 켜짐');
const e=el('f3'); e.scrollIntoView({block:'center'}); await w(300); const tn=[...e.querySelectorAll('span')].find(s=>s.textContent==='Zeta Eta').firstChild;
const rg=document.createRange(); rg.setStart(tn,1); rg.setEnd(tn,2); const b=rg.getBoundingClientRect(); return clickAt(Math.round(b.left+b.width/2),Math.round(b.top+b.height/2));"""
S3C = r"""await w(400); const r={runs:nr(blk('f3').runs), al:blk('f3').align||null, p:painting(), f1:nr(blk('f1').runs)}; await saved();
return J(r.runs)===J(['b=true&c=#c00000&t=Zeta','t= Eta'])&&r.al==='center'&&!r.p.on&&J(r.f1)===J(['b=true&c=#c00000&t=Alpha','t= Beta'])||J(r);"""

# ④ 쪽 배경 · 테두리
S4 = r"""const BD=%s;
await sel('p1',0); const lab=await tool('setup'); setv('#psBg','#FFF2CC'); setv('#psBd','double'); setv('#psBdW',1.5); setv('#psBdC','#1F4E79'); await okDlg();
await until(()=>qa('#covers .pg-pagebox .pg-pgborder').length===S.pages,6000); await w(300);
const pg=S.deck.page, boxes=qa('#covers .pg-pagebox'), bds=qa('#covers .pg-pagebox .pg-pgborder');
const near=(a,b)=>Math.abs(parseFloat(a)-parseFloat(b))<0.01;
const one=(d)=>({pos:d.style.position, t:near(d.style.top,BD.top), r:near(d.style.right,BD.right), b:near(d.style.bottom,BD.bottom), l:near(d.style.left,BD.left), bs:d.style.borderTopStyle, bw:d.style.borderTopWidth, bc:d.style.borderTopColor});
const r={lab, bg:pg.bg, border:CJ(pg.border), paper:q('#paper').style.getPropertyValue('--paper').trim(), sheet:getComputedStyle(q('.pg-sheet')).backgroundColor, mask:getComputedStyle(q('#covers .pg-mask')).backgroundColor,
  n:[boxes.length,bds.length,S.pages], each:bds.map(one)};
await saved(); const srv=(await getDeck('%s')).page||{};
const okE=r.each.every(x=>x.pos==='absolute'&&x.t&&x.r&&x.b&&x.l&&x.bs==='double'&&x.bw==='1.5pt'&&x.bc==='rgb(31, 78, 121)');
return lab==='쪽 설정'&&r.bg==='#fff2cc'&&r.border===CJ(%s)&&r.paper==='#fff2cc'&&r.sheet==='rgb(255, 242, 204)'&&r.mask==='rgb(255, 242, 204)'&&r.n[0]===r.n[1]&&r.n[1]===r.n[2]&&r.n[2]>=2&&okE&&srv.bg==='#fff2cc'&&CJ(srv.border)===r.border||J({...r,srv:{bg:srv.bg,border:srv.border}});"""
S4I = r"""const rules=[]; for(const sh of document.styleSheets){ let rs=[]; try{ rs=[...sh.cssRules]; }catch(e){} for(const x of rs){ if(x.selectorText&&/pg-pgborder/.test(x.selectorText)) rules.push(x.cssText.slice(0,200)); } }
const pp=(q('#pg-print')||{}).textContent||''; return J({pages:S.pages, pgPrint:pp.slice(0,600), borderRules:rules, printAdjust:rules.some(t=>/print-color-adjust:\s*exact/.test(t))});"""

# ⑤ 표 칸 메뉴
CTX = r"""const ctxCell=async(cid)=>{ const td=q('#ed td[data-id="'+cid+'"]'); if(!td) throw new Error('칸 '+cid+' 없음'); td.scrollIntoView({block:'center'}); await w(200); const b=td.getBoundingClientRect(), x=b.left+8, y=b.top+8;
  td.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:x,clientY:y,button:2})); if(!await until(()=>menuBtn('모양'),3000)) throw new Error('칸 메뉴가 안 뜸'); };
const cellOf=(cid)=>{ for(const row of blk('t1').rows) for(const c of row.cells) if(c.id===cid) return c; return null; };
"""
S5A = CTX + r"""await ctxCell('c11'); await menuPath(['모양','칸 글 세로로']); await w(400);
const td=q('#ed td[data-id="c11"]'); const r={dir:cellOf('c11').dir, wm:td&&td.style.writingMode, cwm:td&&getComputedStyle(td).writingMode, other:cellOf('c12').dir||null};
await ctxCell('c11'); await menuPath(['모양']); const on=(menuBtn('칸 글 세로로')||{}).textContent||''; document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); await w(300);
return r.dir==='vert'&&r.wm==='vertical-rl'&&r.cwm==='vertical-rl'&&!r.other&&/^✓/.test(on.trim())&&!q('.menu:not(.nx-sym)')||J({...r,on,menu:!!q('.menu:not(.nx-sym)')});"""
S5B = CTX + r"""await ctxCell('c12'); const asked=await withPrompt('1, 2, 3, 4',()=>menuPath(['모양','칸 여백 (위 · 오른쪽 · 아래 · 왼쪽)…'])); await w(300);
const td=q('#ed td[data-id="c12"]'); const r={asked:!!asked, pads:CJ(cellOf('c12').pads), pad:cellOf('c12').pad, css:td&&td.style.padding, c11:CJ(pick(cellOf('c11'),['pad','pads','dir']))}; await saved();
return r.asked&&r.pads===CJ({t:1,r:2,b:3,l:4})&&r.pad===undefined&&r.css==='1mm 2mm 3mm 4mm'&&r.c11===CJ({dir:'vert'})||J(r);"""

# ⑥ 기호 창
S6 = r"""const SY=%s;
localStorage.removeItem('nexa-symbols-recent'); await sel('y1',txt(blk('y1')).length);
await xref(['기호…']); const box=await until(()=>q('.menu.nx-sym'),3000); if(!box) return '기호 창이 안 뜸';
const tab0=(q('.nx-sym .nx-sym-tabs button.on')||{}).textContent; const tabs=qa('.nx-sym .nx-sym-tabs button').map(b=>b.textContent);
const pickCh=async(tab,ch)=>{ const tb=qa('.nx-sym .nx-sym-tabs button').find(b=>b.textContent===tab); tb.click(); await w(150); const b=q('.nx-sym .nx-sym-grid button[data-ch="'+ch+'"]'); if(!b) throw new Error('기호 '+ch+' 없음'); b.click(); await w(250); };
await pickCh('화살표',SY[0]); await pickCh('수학',SY[1]); await pickCh('원문자',SY[2]);
const stillOpen=NexaSymbols.isOpen(); const t=txt(blk('y1')); const c=caret();
const rec=NexaSymbols.recent(); const tb=qa('.nx-sym .nx-sym-tabs button').find(b=>b.textContent==='최근'); tb.click(); await w(150); const grid=qa('.nx-sym .nx-sym-grid button').map(b=>b.dataset.ch);
window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true})); await w(300);
const r={tab0, tabs:tabs.length, stillOpen, t, c, rec, grid, closed:!NexaSymbols.isOpen()&&!q('.nx-sym'), ls:localStorage.getItem('nexa-symbols-recent')};
const o=JSON.parse(sessionStorage.getItem('pw3_ls')||'{}'); if(o.sym===null||o.sym===undefined) localStorage.removeItem('nexa-symbols-recent'); else localStorage.setItem('nexa-symbols-recent',o.sym); await saved();
const RC=[SY[2],SY[1],SY[0]];
return r.tab0==='화살표'&&r.tabs===9&&r.stillOpen&&r.t==='기호:'+SY.join('')&&J(r.c)===J(['y1',6,'y1',6])&&J(r.rec)===J(RC)&&J(r.grid)===J(RC)&&r.closed&&r.ls===J(RC)||J(r);""" % J_(SYMS)

# ⑦ 각주 서식 DOCX 가져오기 → 고정 id 로 옮김
S7A = r"""const EXP=%s;
await saved(); const im=await post({action:'import',name:'%s.docx',title:'%s 각주',data:'%s'}); const id=im&&im.id; if(!id) return J({im}); keepImp(id);
const d=await getDeck(id); const got=sumD(d);
const put=await fetch('/api/deck/%s?force=1',{method:'PUT',headers:{'Content-Type':'application/json'},body:J({...d,id:'%s',version:undefined})}); const ok1=await del(id); if(ok1) dropImp(id);
return put.status===200&&ok1&&CJ(got)===CJ(EXP)&&!(im.warnings||[]).length||J({put:put.status,ok1,warn:im.warnings,diff:diff(got,EXP)});""" % ("%s", DECK, DECK, DOCX7, FNDECK, FNDECK)
S7B = r"""await until(()=>qa('#fnotes .pg-fnote').length===2,8000); await w(300);
const ns=qa('#fnotes .pg-fnote'); const f1=ns[0], f2=ns[1]; const sp=(n,t)=>[...n.querySelectorAll('span')].find(s=>s.textContent===t&&!s.querySelector('span'))||null;
const r={n:ns.length, sup:ns.map(n=>(n.querySelector('sup')||{}).textContent), t:ns.map(n=>n.textContent), b:sp(f1,'굵게')&&sp(f1,'굵게').style.fontWeight, i:sp(f1,'기울임')&&sp(f1,'기울임').style.fontStyle,
  c:sp(f1,'빨강')&&getComputedStyle(sp(f1,'빨강')).color, ln:sp(f1,'링크')&&[sp(f1,'링크').dataset.link, sp(f1,'링크').classList.contains('nt-link')], plain2:!f2.querySelector('span'), page:(f1.closest('.pg-fnotes')||{dataset:{}}).dataset.page};
return r.n===2&&J(r.sup)===J(['1','2'])&&J(r.t)===J(['1%s','2그냥 각주'])&&r.b==='700'&&r.i==='italic'&&r.c==='rgb(255, 0, 0)'&&J(r.ln)===J(['https://example.com/fn',true])&&r.plain2&&r.page==='1'||J(r);""" % EXP_FN_TXT

# ⑧ 글자 수 창
S8 = r"""const C=%s;
localStorage.removeItem('nexa-page-count'); const chip=q('#pageInfo'); if(!chip) return 'pageInfo 없음'; chip.click(); if(!await until(()=>dlg()&&dlg().getAttribute('aria-label')==='글자 수',3000)) return '글자 수 창이 안 뜸';
const rd=()=>{const ls=qa('.dlg-back #wcGrid label').map(x=>x.textContent), vs=qa('.dlg-back #wcGrid div').map(x=>+x.textContent.replace(/,/g,'')); const o={}; ls.forEach((k,i)=>o[k]=vs[i]); return o;};
const want=(c,cells)=>({'쪽':S.pages,'낱말':c.words,'글자 (공백 포함)':c.chars,'글자 (공백 제외)':c.noSpace,'문단':c.paras,...(cells?{'표 칸':c.cells}:{})});
const r={def:[dq('#wcCells').checked,dq('#wcNotes').checked]}; r.a=rd();
setv('#wcCells',false); r.b=rd(); setv('#wcNotes',true); r.c=rd(); setv('#wcCells',true); r.d=rd(); r.ls=localStorage.getItem('nexa-page-count');
dq('#wcClose').click(); await w(300); r.closed=!dlg(); r.live=[NexaPage.countText(S.deck,{cells:true,notes:false}).chars, NexaPage.countText(S.deck,{cells:true,notes:true}).chars];
const o=JSON.parse(sessionStorage.getItem('pw3_ls')||'{}'); if(o.cnt===null||o.cnt===undefined) localStorage.removeItem('nexa-page-count'); else localStorage.setItem('nexa-page-count',o.cnt);
const ok=J(r.def)===J([true,false])&&J(r.a)===J(want(C.tf,true))&&J(r.b)===J(want(C.ff,false))&&J(r.c)===J(want(C.ft,false))&&J(r.d)===J(want(C.tt,true))&&r.a['쪽']===2&&r.ls===J({cells:true,notes:true})&&r.closed;
return ok||J({...r,C});"""

# ⑨ 목록 시작 값
S9 = r"""const MK=%s;
await sel('n1',0,'n3',2); const lab=await tool('listfmt'); setv('#liStart',3); await okDlg(); await w(300);
const r={lab, l:['n1','n2','n3'].map(i=>pick(blk(i).list,LK)), m:['n1','n2','n3'].map(mk)}; await saved();
return lab==='목록'&&J(r.l)===J([{kind:'number',level:0,start:3},{kind:'number',level:0},{kind:'number',level:0}])&&J(r.m)===J(MK)||J(r);"""

# ⑩ 편집기 문서 = 모형 · DOCX 왕복
S10A = r"""const EXP=%s; await saved(); const got=sumD(await getDeck('%s')); const live=sumD(S.deck);
return CJ(got)===CJ(EXP)&&CJ(live)===CJ(EXP)||J({srv:diff(got,EXP),live:diff(live,EXP)});"""
S10B = r"""const EXP=%s, ID='%s', NEED=%s;
const zipRead=async(buf,name)=>{const u=new Uint8Array(buf),dv=new DataView(buf);let e=u.length-22;while(e>=0&&dv.getUint32(e,true)!==0x06054b50)e--;if(e<0)return null;let p=dv.getUint32(e+16,true);const n=dv.getUint16(e+10,true);
  for(let i=0;i<n;i++){const m=dv.getUint16(p+10,true),cs=dv.getUint32(p+20,true),fl=dv.getUint16(p+28,true),xl=dv.getUint16(p+30,true),cl=dv.getUint16(p+32,true),lo=dv.getUint32(p+42,true);const nm=new TextDecoder().decode(u.subarray(p+46,p+46+fl));
    if(nm===name){const s0=lo+30+dv.getUint16(lo+26,true)+dv.getUint16(lo+28,true),data=u.subarray(s0,s0+cs);if(m===0)return new TextDecoder().decode(data);return await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();}p+=46+fl+xl+cl;}return null;};
await saved(); const ex=await (await fetch('/api/export/'+ID,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); if(!ex||!ex.ok||!ex.url) return J({ex});
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer(); const xd=NEED.length?(await zipRead(buf,'word/document.xml')||''):''; const miss=NEED.filter(s=>!xd.includes(s));
const im=await post({action:'import',name:ID+'.docx',title:ID+' 왕복',data:b64e(buf)}); const id=im&&im.id; if(!id) return J({im});
keepImp(id); const d=await getDeck(id); const ok1=await del(id); if(ok1) dropImp(id);
const got=sumD(d); return /\.docx(\?|$)/.test(ex.url)&&ok1&&CJ(got)===CJ(EXP)&&!miss.length||J({url:ex.url,ok1,miss,diff:diff(got,EXP),warn:im.warnings});"""

# ⑩ 두 번째 왕복 - 1회째 결과를 다시 내보내고 가져와도 요약이 그대로(각주 마지막 글자 · _Ref_ 책갈피 정규화가 더 바뀌지 않음)
S10C = r"""const ID='%s';
const rt=async(src,tag)=>{const ex=await (await fetch('/api/export/'+src,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); if(!ex||!ex.ok||!ex.url) return {err:J({tag,ex})};
const buf=await (await fetch(ex.url,{cache:'no-store'})).arrayBuffer(); const im=await post({action:'import',name:src+'.docx',title:ID+' 왕복'+tag,data:b64e(buf)}); const id=im&&im.id; if(!id) return {err:J({tag,im})}; keepImp(id); return {id,d:await getDeck(id)};};
await saved(); const a=await rt(ID,'1'); if(a.err) return a.err; const b=await rt(a.id,'2'); if(b.err){ if(await del(a.id)) dropImp(a.id); return b.err; }
const s1=sumD(a.d), s2=sumD(b.d); const o1=await del(a.id); if(o1) dropImp(a.id); const o2=await del(b.id); if(o2) dropImp(b.id);
return o1&&o2&&CJ(s1)===CJ(s2)||J({o1,o2,diff:diff(s2,s1)});"""

# ⑪ 정리
S11 = r"""const imp=JSON.parse(sessionStorage.getItem('pw3_imp')||'[]'); const r={imp:[]}; for(const id of imp) r.imp.push(await del(id));
r.main=await del('%s'); r.fn=await del('%s'); sessionStorage.removeItem('pw3_imp');
const o=JSON.parse(sessionStorage.getItem('pw3_ls')||'{}'); for(const [k,v] of [['nexa-symbols-recent',o.sym],['nexa-page-count',o.cnt]]){ if(v===null||v===undefined) localStorage.removeItem(k); else localStorage.setItem(k,v); }
r.ls=[localStorage.getItem('nexa-symbols-recent')===(o.sym===undefined?null:o.sym), localStorage.getItem('nexa-page-count')===(o.cnt===undefined?null:o.cnt)]; sessionStorage.removeItem('pw3_ls');
const lst=await (await fetch('/api/decks',{cache:'no-store'})).text(); r.left=lst.includes('"%s"')||lst.includes('"%s"')||imp.some(id=>lst.includes('"'+id+'"'))||/%s (각주|왕복)|%s 왕복/.test(lst);
return r.main&&r.fn&&r.imp.every(Boolean)&&r.ls.every(Boolean)&&!r.left||J(r);""" % (DECK, FNDECK, DECK, FNDECK, DECK, FNDECK)


def build():
    if EXP10 is None:
        raise SystemExit("기대값(EXP*) 이 비었다 - 실측해 채운 뒤 생성")
    pg_url, fn_url = f"/studio/page.html?deck={DECK}", f"/studio/page.html?deck={FNDECK}"
    P1 = [
        step("① 도구줄 [삽입](data-act=xref) → '책갈피…'(이름 물음 '목표') → p1.bm = '목표' · 책갈피는 p1 하나", S1A),
        step("① [삽입] › 상호 참조 - 글 › '책갈피 목표 - 목표 문단 글' → r1 끝에 필드 조각 {ref:{to:'목표'}} · .nt-fld data-ref=목표 · data-show=text · data-v='목표 문단 글'", S1B),
        step("① [삽입] › 상호 참조 - 쪽 번호 › '제목 1 · 2장 둘째 쪽' → r2 에 {ref:{to:'h1b',show:'page'}} · data-v = '2'(h1b 가 놓인 화면 쪽)", S1C),
        step("① lk '여기를' 고르고 [삽입] › 문서 안 링크 › 책갈피 목표 → 조각 link '#목표' · .nt-link data-link", S1D),
        step("① 빈 문단 cap1 · cap2 에 [삽입] › 캡션 번호 - 그림 n → 각 ['그림 ', {seq:'그림'}] · 번호 data-v 1 · 2", S1E),
        step("① p1 끝에 실제 입력 ' 고침' → r1 상호 참조 값이 '목표 문단 글 고침' 으로 바뀜 · 쪽 번호 참조 2 그대로", S1F, pre=S1F_PRE, cdp=INS(" 고침")),
        step("① r1 의 상호 참조 필드를 실제 Ctrl+누르기 → 캐럿이 p1 머리(0)", S1G, cdpjs=S1G_CDP),
        step("① lk 의 문서 안 링크 '여기를' 실제 Ctrl+누르기 → 캐럿이 p1 머리(0)", S1G, cdpjs=S1H_CDP),
        step("① 레이블 참조 준비 - cap1 끝에 실제 입력 ' 구조도' · [삽입] › 책갈피…(이름 '구조도') · r1 끝에 [삽입] › 상호 참조 - 글 › '책갈피 구조도 - 그림 1 구조도' → data-show text · data-v '그림 1 구조도'(캡션 전체 글)",
             S1I, pre=S1I_PRE, cdp=INS(" 구조도")),
        step(f"① 레이블 참조(show label - abc674a · 메뉴 없음 → 편집기 E.ed.insertField 로 그 조각을 바꿈) → r1 조각 {{ref:{{to:'구조도',show:'label'}}}} · data-show label · data-v '{LABEL_TXT}'(레이블 + 번호만) = "
             f"NexaPage.blockText(…, label) = 서버 page_doc.block_text(label=True) 실측 · 글 참조였을 때 '{FULL_TXT}' · 첫 필드 그대로 · 서버 저장본도 label", S1J),
        step("② 스타일 창(#selStyle › '스타일 관리…') - st1 에서 '새 스타일 (지금 문단에서)' · 이름 '강조 문단' → styles.s1 {name,based:'body'} · st1.style = s1 · 목록 고름 s1 · '쓰는 문단 1개' · 지우기 켬 · 도구줄 #selStyle 에 s1", S2A),
        step("② st2 도 #selStyle 로 s1 → 창 다시 열기(쓰는 문단 2개) · 크기 14 · 색 #c00000 [적용] → s1 정의 · st1 · st2 모두 font-size 14pt · 색 rgb(192,0,0) (h1b 는 그대로)", S2B),
        step("② 창에서 s1 [지우기] → 스타일 없음 · st1 · st2 는 본문(style 없음 · 14pt 아님) · 알림 '쓰던 문단 2개' · #selStyle 에서 빠짐", S2C),
        step("② 실행 취소(도구줄 ↶) → s1 정의 · st1 · st2 = s1 · 14pt · 빨강으로 되돌아옴", S2D),
        step("③ 🖌 서식 복사(data-act=paint) 한 번 - f1 'Alpha'(굵게 · #c00000 · 가운데)에서 잡고 f2 'Gamma' 고름 → Gamma 굵게 · 빨강 · f2 가운데 · 붓 꺼짐(.on · body.pg-painting 없음)", S3A),
        step("③ 🖌 두 번 누르기(dblclick = 계속) → Delta · Epsilon 차례로 붙임(붓 켜진 채) → 실제 Esc → 붓 꺼짐", S3B, pre=S3B_PRE, cdp=ESC),
        step("③ 🖌 한 번 + f3 'Zeta' 가운데를 실제로 그냥 누르기 → 낱말 Zeta 전체에 굵게 · 빨강 · f3 가운데 · 붓 꺼짐 · 원본 f1 그대로", S3C, cdpjs=S3C_CDP),
        step(f"④ 쪽 설정(data-act=setup) - 쪽 배경색 #FFF2CC · 쪽 테두리 이중선 1.5pt #1F4E79 → page.bg '#fff2cc' · border {{w:1.5,c:'#1f4e79',dash:'double',space:24}} · #paper --paper · 종이 장 · 여백 가림막 바탕 rgb(255,242,204) · "
             f"쪽마다 .pg-pgborder(자리 = NexaPage.pageBorderCss 실측 · double 1.5pt rgb(31,78,121)) · 서버 사본", S4 % (J_(BORDER_CSS), DECK, J_(PAGE_AFTER["border"]))),
        step("  (info) 인쇄 - #pg-print @page · .pg-pgborder 의 print-color-adjust: exact 규칙", S4I, dump=True),
        step("⑤ 표 칸 c11 메뉴(contextmenu) › 모양 › '칸 글 세로로' → c11.dir = 'vert' · td writing-mode vertical-rl · 다시 열면 ✓", S5A),
        step("⑤ 표 칸 c12 메뉴 › 모양 › '칸 여백 (위 · 오른쪽 · 아래 · 왼쪽)…' 물음 '1, 2, 3, 4' → c12.pads {t:1,r:2,b:3,l:4}(pad 없음) · td padding '1mm 2mm 3mm 4mm'", S5B),
        step(f"⑥ 기호 창([삽입] › 기호… · 최근 비움 → 처음 탭 '화살표') - 화살표 {SYMS[0]} · 수학 {SYMS[1]} · 원문자 {SYMS[2]} 이어 누르기 → 창 열린 채 · y1 '기호:{''.join(SYMS)}' · 캐럿 6 · "
             f"최근(localStorage) = {SYMS[2]}{SYMS[1]}{SYMS[0]} · 최근 탭 같은 차례 · Esc 닫힘 · localStorage 처음 값으로", S6),
        step(f"⑦ 각주 글 서식 DOCX(각주 1 = 굵게 · 기울임 · 빨강 · 바깥 링크 / 각주 2 = 서식 없음) 가져오기(POST /api/decks import) → fn · fnr(각주 1 만) · 경고 없음 → {FNDECK} 로 옮기고(PUT) 가져온 것은 지움", S7A % J_(EXP7)),
    ]
    P2 = [step("⑦ 각주 문서 열기 → 쪽 아래 각주(#fnotes .pg-fnote) 둘 · 번호 1 2 · 각주 1 이 서식째(굵게 700 · 기울임 · 빨강 rgb(255,0,0) · 링크 .nt-link data-link) · 각주 2 는 글만", S7B, base=PGF)]
    P3 = [
        step("⑧ 아래 칩 #pageInfo 누르기 → 글자 수 창(쪽 · 낱말 · 글자 공백 포함/제외 · 문단 · 표 칸) · 처음 = 표 칸 켬 · 각주 끔 → 표 칸 끔 → 각주 켬 → 표 칸 켬 = NexaPage.countText(모형) 실측 · 쪽 2 · "
             "nexa-page-count 기억 → 처음 값으로", S8 % J_(COUNT8)),
        step("⑨ [목록…] 창 - n1~n3 고르고 시작 3 → n1 에만 start 3 · n2 · n3 는 start 없음(e955677 fixStarts) · 머리 3. 4. 5.", S9 % J_(MARK9)),
        step("⑩ 편집기 문서(S.deck) · 서버 사본 = 모형 요약(문단 글 · 스타일 이름 · 정렬 · 책갈피 · 목록 · 조각(ref · seq · link · fn) · 표 칸 pads/dir · 사용자 스타일 · 쪽 bg/border)", S10A % (J_(MODEL10), DECK)),
        step("⑩ DOCX 왕복 - POST /api/export/zpageword3 → .docx → import → 요약 = export_docx.build → import_docx.read 실측(책갈피 · REF/PAGEREF/SEQ 필드 · 레이블 참조 show label 유지 · 문서 안 링크 · 사용자 스타일 · 칸 여백 · 세로 글 · 쪽 배경 · 테두리 · 각주 · 목록 start) · "
             "document.xml 에 레이블 책갈피 _RefL_구조도 · REF _RefL_구조도 · 문단 책갈피 구조도 · 가져온 것은 지움",
             S10B % (J_(EXP10), DECK, J_(DOCX10_NEED)), timeout=120000),
        step("⑩ DOCX 두 번째 왕복 - 1회째 가져온 문서를 다시 내보내고 가져와도 요약이 1회째와 같음(각주 한 자리 · _Ref_ 책갈피가 더 바뀌지 않음) · 가져온 것은 지움",
             S10C % DECK, timeout=180000),
        step(f"⑩ 각주 문서({FNDECK}) DOCX 왕복 → 각주 글 서식(fnr) · 링크 그대로(실측)", S10B % (J_(EXP10FN), FNDECK, "[]"), timeout=120000),
    ]
    return {"base": "http://127.0.0.1:5667", "timeout": 600, "pages": [
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [{"name": f"Word 충실도 3 시험 문서 만들기({DECK} - zzcmpage 를 본뜸 · 쪽 나누기 하나 = 2쪽 · 표 · 각주 · 목록) · localStorage 두 키 처음 값 적어 둠", "js": MAKE}]},
        {"url": pg_url, "wait": 3000, "steps": P1},
        {"url": fn_url, "wait": 3000, "steps": P2},
        {"url": pg_url, "wait": 3000, "steps": P3},
        {"url": "/studio/#tbltest/1", "wait": 2500, "steps": [step(f"⑪ 정리 - {DECK} · {FNDECK} · 남은 가져온 문서 지우기(POST /api/decks delete → 휴지통) · /api/decks 목록 글에 없음 · localStorage nexa-symbols-recent · nexa-page-count 처음 값", S11, base=BARE)]},
    ]}


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SC / "pageword3_test.json"
    doc = build()
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", out.name, sum(len(p["steps"]) for p in doc["pages"]), "단계")
