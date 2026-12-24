# -*- coding: utf-8 -*-
"""덱 비교 - 두 덱(옛것·새것)을 장·요소 단위로 비교해 변경 탭 항목을 만든다.

0.15.3 까지 편집기(studio.js diffDeck)에 JS 로 있던 규칙을 그대로 옮긴 것. 0.16.0 부터 비교는 서버(여기) 한 곳에서만 하고
편집기는 결과를 그리기만 한다. 규칙을 바꾸면 tests/fixtures/deckdiff 의 golden 과 check_changes.py 로 확인한다.

    diff_deck(old, new) → [{sid, idx, kind: 추가|수정|이동|삭제, moved: [a, b]|None, title, els: [{id, kinds, before, after, gone?}], extra, gone?}]

규칙
  - 장·요소는 id 로 짝을 맞춘다. 값 비교는 canon()(키 정렬 · 정수값 float → int) 문자열 동치 - JS 의 JSON.stringify 비교와 달리
    키 순서만 다른 같은 객체(build 가 쓴 덱을 편집기가 다시 저장)는 변경으로 보지 않는다(의도된 개선).
  - 요소 키: GEO → "위치·크기", TXT → "글자"(첫 TXT 키의 전→후 60자), src → "그림", 그 밖 → "모양". id 는 비교하지 않는다.
  - 장 이동 = 양쪽에 있는 장을 옛 순서로 늘어놓았을 때 새 순서의 최장 증가 부분 수열(엄격, patience) 밖의 장만.
    els 나 extra 가 있으면 kind 는 "수정"(moved 는 따로 남김), 없으면 "이동".
  - 댓글(슬라이드 slide.comments → extra · 페이지 doc.comments → deck_fields · 시트 셀 cm → 셀 kinds)은 모두 '댓글' 낱말.
    슬라이드 · 페이지는 무엇이 바뀌었는지(추가 · 답글 · 해결 · 다시 열기 · 고침 · 답글 삭제 · 삭제)를 '댓글(추가 · 답글)' 꼴로 붙인다.
    페이지 글(runs)의 댓글 표지 cm 만 바뀐 것은 블록 수정으로 세지 않는다(strip_runs_cm 으로 벗기고 견준다 - 표 칸 포함).
  - extra = 노트 · 레이아웃 · 바탕 · 부 순서 고정. 항목 순서 = 새 덱 순서(추가·수정·이동) 뒤에 옛 덱 순서(삭제, gone).
"""
import json
import re

from common import plain

GEO = ("x", "y", "w", "h", "x1", "y1", "x2", "y2", "z", "rot")
TXT = ("text", "rows", "header", "items", "code", "lines", "cells", "label", "title", "sub")
SHORT = 60
MAX_ELS = 200  # 한 장의 요소 변경이 이보다 많으면 앞 200개만 남기고 truncated 를 적는다
_MISSING = object()


def _norm(v):
    """정수값 float 를 int 로(329.0 → 329). JS 는 1.0 을 "1" 로 쓰므로 표기 차이를 없앤다."""
    if isinstance(v, float):
        return int(v) if v.is_integer() else v
    if isinstance(v, list):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        return {k: _norm(x) for k, x in v.items()}
    return v


def canon(v):
    """동치 비교용 문자열 - 키 정렬, 공백 없음, 한글 그대로."""
    if v is _MISSING:
        return None
    return json.dumps(_norm(v), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def short(v, n=SHORT):
    """글자 전→후 표시용 - 강조 표식을 벗기고 공백을 모아 n 자까지(넘치면 … )."""
    t = v if isinstance(v, str) else json.dumps(_norm("" if v is None else v), separators=(",", ":"), ensure_ascii=False)
    t = re.sub(r"\s+", " ", plain(t)).strip()
    return t[:n] + "…" if len(t) > n else t


def slide_title(s):
    els = s.get("elements") or []
    t = next((e for e in els if e.get("role") == "title"), None) or \
        next((e for e in els if e.get("type") == "text" and (e.get("size") or 20) >= 28), None)
    return plain(str(t.get("text") or "")).replace("\n", " ") if t else f"({s.get('layout') or '슬라이드'})"


def diff_el(a, b):
    kinds, before, after = [], "", ""
    keys = list(a.keys()) + [k for k in b.keys() if k not in a]
    for k in keys:
        if k == "id" or canon(a.get(k, _MISSING)) == canon(b.get(k, _MISSING)):
            continue
        if k in GEO:
            kind = "위치·크기"
        elif k in TXT:
            kind = "글자"
            if not before and not after:
                before, after = short(a.get(k)), short(b.get(k))
        elif k == "src":
            kind = "그림"
        else:
            kind = "모양"
        if kind not in kinds:
            kinds.append(kind)
    return {"kinds": kinds, "before": before, "after": after} if kinds else None


def _lis_stable(seq):
    """엄격 증가 patience LIS - 마지막 tails 원소에서 prev 로 역추적한 인덱스 집합(JS 와 같은 동률 선택)."""
    tails, prev = [], [-1] * len(seq)
    for i, v in enumerate(seq):
        lo, hi = 0, len(tails)
        while lo < hi:
            m = (lo + hi) >> 1
            if seq[tails[m]] < v:
                lo = m + 1
            else:
                hi = m
        prev[i] = tails[lo - 1] if lo else -1
        if lo == len(tails):
            tails.append(i)
        else:
            tails[lo] = i
    out, i = set(), (tails[-1] if tails else -1)
    while i >= 0:
        out.add(i)
        i = prev[i]
    return out


def _label(e):
    return short(e.get("text") or e.get("src") or e.get("type"))


def _block_text(b):
    """블록의 글 한 줄 - 문단은 글, 표는 칸의 글을 이어, 그림은 주소."""
    if not isinstance(b, dict):
        return ""
    if isinstance(b.get("runs"), list):
        return "".join("[그림]" if isinstance(r.get("img"), dict) else str(r.get("t", "")) for r in b["runs"] if isinstance(r, dict))  # 글자처럼 놓인 그림은 [그림]
    if b.get("type") == "table":
        return " | ".join(_block_text(x) for row in b.get("rows") or [] for c in row.get("cells") or [] for x in c.get("blocks") or [])
    if b.get("type") == "image":
        return f"[그림 {b.get('src', '')}]"
    return {"page": "[쪽 나누기]", "column": "[단 나누기]", "section": "[구역 나누기]"}.get(b.get("kind", "page"), "[나누기]") if b.get("type") == "break" else ""


def _rid(x):
    return x.get("id") if isinstance(x, dict) else None


def cmt_change(old, new):
    """댓글 스레드 목록 두 판 → '댓글(추가 · 답글 …)' | None(같음). 스레드 · 답글은 id 로 짝짓는다."""
    ol = [t for t in old if isinstance(t, dict)] if isinstance(old, list) else []
    nl = [t for t in new if isinstance(t, dict)] if isinstance(new, list) else []
    if canon(ol) == canon(nl):
        return None
    om, nm, what = {_rid(t): t for t in ol}, {_rid(t): t for t in nl}, []
    for i, t in nm.items():
        o = om.get(i)
        if o is None:
            what.append("추가")
            continue
        if bool(o.get("resolved")) != bool(t.get("resolved")):
            what.append("해결" if t.get("resolved") else "다시 열기")
        if canon(o.get("text")) != canon(t.get("text")):
            what.append("고침")
        orp, nrp = ({_rid(r): r for r in x.get("replies") or [] if isinstance(r, dict)} for x in (o, t))
        if any(k not in orp for k in nrp):
            what.append("답글")
        if any(k not in nrp for k in orp):
            what.append("답글 삭제")
        if any(k in nrp and canon(orp[k]) != canon(nrp[k]) for k in orp):
            what.append("고침")
    if any(i not in nm for i in om):
        what.append("삭제")
    what = list(dict.fromkeys(what))
    return f"댓글({' · '.join(what)})" if what else "댓글"


def strip_runs_cm(v):
    """글 조각(runs)의 댓글 표지 cm 을 벗긴 사본 - 벗기고 나서 서식이 같아진 이웃 조각은 잇는다. 블록 · 표 칸 · 글 상자 어디든(재귀).
    비교(diff_page) · 보기 전용 공유(server.share_filter_deck - 스레드 id 가 새지 않게)가 쓴다."""
    if isinstance(v, list):
        return [strip_runs_cm(x) for x in v]
    if not isinstance(v, dict):
        return v
    out = {k: strip_runs_cm(x) for k, x in v.items() if k != "runs"}
    if "runs" in v:
        runs = v["runs"]
        if isinstance(runs, list):
            res, cut = [], False
            for r in runs:
                if not isinstance(r, dict):
                    res.append(r)
                    continue
                had = "cm" in r
                r = {k: strip_runs_cm(x) for k, x in r.items() if k != "cm"}
                p = res[-1] if res else None
                if (had or cut) and isinstance(p, dict) and isinstance(p.get("t"), str) and isinstance(r.get("t"), str) and "img" not in p and "img" not in r \
                        and {k: x for k, x in p.items() if k != "t"} == {k: x for k, x in r.items() if k != "t"}:
                    res[-1] = {**p, "t": p["t"] + r["t"]}
                else:
                    res.append(r)
                cut = had
            out["runs"] = res
        else:
            out["runs"] = runs
    return {k: out[k] for k in v if k in out}


PAGE_KEYS = {"runs": "글", "style": "스타일", "align": "정렬", "list": "목록", "indent": "들여쓰기", "first": "첫 줄", "rows": "표 내용", "cols": "열 너비", "src": "그림", "w": "크기", "h": "크기", "caption": "캡션", "kind": "종류",
             "levels": "목차 수준", "title": "목차 제목", "before": "문단 앞 간격", "after": "문단 뒤 간격", "right": "오른쪽 들여쓰기", "keepNext": "다음 문단과 함께", "keepLines": "줄 나눔 금지", "bm": "책갈피"}


def diff_page(old, new):
    """페이지 문서(kind page) 비교 - 항목 = 본문 블록(문단·표·그림). 꼴은 diff_deck 과 같다:
    [{sid: 블록 id, idx, kind: 추가|수정|이동|삭제, moved, title: 그 블록의 글, els: [{id, kinds, before, after}], extra: [바뀐 속성 이름]}]
    쪽 설정·스타일·머리말은 덱 수준 키(deck_fields 의 page·styles)로 잡힌다."""
    ob, nb = [b for b in old.get("blocks") or [] if isinstance(b, dict)], [b for b in new.get("blocks") or [] if isinstance(b, dict)]
    om, nm = {b.get("id"): (b, i) for i, b in enumerate(ob)}, {b.get("id"): (b, i) for i, b in enumerate(nb)}
    oc = [b.get("id") for b in ob if b.get("id") in nm]
    npos = {b.get("id"): i for i, b in enumerate([b for b in nb if b.get("id") in om])}
    stable = {oc[i] for i in _lis_stable([npos[i] for i in oc])}
    items = []
    for i, b in enumerate(nb):
        bid = b.get("id")
        title = short(_block_text(b)) or f"({ {'toc': '목차'}.get(b.get('type'), b.get('type')) })"
        if bid not in om:
            items.append({"sid": bid, "idx": i, "kind": "추가", "moved": None, "title": title, "els": [], "extra": []})
            continue
        o, oi = om[bid]
        so, sb = strip_runs_cm(o), strip_runs_cm(b)  # 댓글 표지(cm)만 달라진 것은 블록 수정이 아니다(댓글은 deck_fields 의 '댓글')
        keys = [k for k in list(so) + [k for k in sb if k not in so] if k != "id" and canon(so.get(k, _MISSING)) != canon(sb.get(k, _MISSING))]
        els = []
        if "runs" in keys or "rows" in keys or "src" in keys:
            els.append({"id": bid, "kinds": ["수정"], "before": short(_block_text(o)), "after": short(_block_text(b))})
        extra = list(dict.fromkeys(PAGE_KEYS.get(k, k) for k in keys if k not in ("runs",)))
        moved = bid not in stable
        if keys or moved:
            items.append({"sid": bid, "idx": i, "kind": "수정" if keys else "이동", "moved": [oi + 1, i + 1] if moved else None, "title": title, "els": els, "extra": extra})
    for i, b in enumerate(ob):
        if b.get("id") not in nm:
            items.append({"sid": b.get("id"), "idx": i, "kind": "삭제", "moved": None, "title": short(_block_text(b)) or f"({b.get('type')})", "els": [], "extra": [], "gone": True})
    return items


def diff_deck(old, new, only=None):
    """only = {탭 id: {칸 키…}} - 칸 작업(op cell)만으로 바뀐 시트 저장(POST /api/ops)에서 그 칸만 견준다(나머지는 안 바뀜이 호출자 보증).
    결과는 전체 비교와 같다 - 같다고 장담할 수 없는 꼴(탭 순서·id 가 다름 · 정렬 동률 등)이면 전체 비교로 떨어진다."""
    if (new or {}).get("kind") == "page" or (old or {}).get("kind") == "page":
        return diff_page(old or {}, new or {})
    if (new or {}).get("kind") == "sheet" or (old or {}).get("kind") == "sheet":
        if only is not None:
            fast = _diff_sheet_only(old or {}, new or {}, only)
            if fast is not None:
                return fast
        return diff_sheet(old or {}, new or {})
    os_, ns = old.get("slides") or [], new.get("slides") or []
    om = {s.get("id"): (s, i) for i, s in enumerate(os_)}
    nm = {s.get("id"): (s, i) for i, s in enumerate(ns)}
    oc = [s.get("id") for s in os_ if s.get("id") in nm]
    npos = {s.get("id"): i for i, s in enumerate([s for s in ns if s.get("id") in om])}
    stable_idx = _lis_stable([npos[i] for i in oc])
    stable = {oc[i] for i in stable_idx}
    items = []
    for i, s in enumerate(ns):
        sid = s.get("id")
        if sid not in om:
            items.append({"sid": sid, "idx": i, "kind": "추가", "moved": None, "title": slide_title(s), "els": [], "extra": []})
            continue
        o, oi = om[sid]
        oe = {e.get("id"): e for e in (o.get("elements") or [])}
        ne = {e.get("id"): e for e in (s.get("elements") or [])}
        els = []
        for e in s.get("elements") or []:
            eid = e.get("id")
            if eid not in oe:
                els.append({"id": eid, "kinds": ["추가"], "before": "", "after": _label(e)})
            else:
                d = diff_el(oe[eid], e)
                if d:
                    els.append({"id": eid, **d})
        for e in o.get("elements") or []:
            if e.get("id") not in ne:
                els.append({"id": e.get("id"), "kinds": ["삭제"], "before": _label(e), "after": "", "gone": True})
        extra = []
        if [e.get("id") for e in (o.get("elements") or []) if e.get("id") in ne] != [e.get("id") for e in (s.get("elements") or []) if e.get("id") in oe]:
            extra.append("요소 순서")  # 겹침 순서(앞으로·뒤로) - 요소 값은 그대로라 els 에는 안 잡힌다
        if canon(o.get("notes") or "") != canon(s.get("notes") or ""):
            extra.append("노트")
        cw = cmt_change(o.get("comments"), s.get("comments"))
        if cw:
            extra.append(cw)  # 슬라이드 댓글 - '댓글(추가 · 답글 …)'
        for k, name in (("layout", "레이아웃"), ("bg", "바탕"), ("part", "부")):
            if canon(o.get(k, _MISSING)) != canon(s.get(k, _MISSING)):
                extra.append(name)
        moved = sid not in stable
        if els or extra or moved:
            it = {"sid": sid, "idx": i, "kind": "수정" if (els or extra) else "이동", "moved": [oi + 1, i + 1] if moved else None,
                  "title": slide_title(s), "els": els[:MAX_ELS], "extra": extra}
            if len(els) > MAX_ELS:
                it["truncated"] = len(els) - MAX_ELS
            items.append(it)
    for i, s in enumerate(os_):
        if s.get("id") not in nm:
            items.append({"sid": s.get("id"), "idx": i, "kind": "삭제", "moved": None, "title": slide_title(s), "els": [], "extra": [], "gone": True})
    return items


def deck_fields(old, new):
    """장 밖(덱 수준)에서 바뀐 키 - title·part·version·fontPreset 등. slides·updated 는 뺀다."""
    skip = {"slides", "sheets", "blocks", "updated"}
    keys = [k for k in old.keys() if k not in skip] + [k for k in new.keys() if k not in skip and k not in old]
    out = [k for k in keys if canon(old.get(k, _MISSING)) != canon(new.get(k, _MISSING))]
    if "comments" in out:  # 페이지 문서의 댓글(doc.comments) - 날것 키 대신 '댓글(추가 · 답글 …)'
        out[out.index("comments")] = cmt_change(old.get("comments"), new.get("comments")) or "댓글"
    return out


def summary(items):
    out = {"수정": 0, "추가": 0, "삭제": 0, "이동": 0}
    for it in items:
        out[it["kind"]] = out.get(it["kind"], 0) + 1
    return out


def summary_text(items):
    c = summary(items)
    return " · ".join(f"{c[k]}장 {k}" for k in ("수정", "추가", "삭제", "이동") if c.get(k))


# ---------- 시트 문서(kind: sheet) - 탭 = 장, 셀·그림 = 요소. 같은 항목 형식이라 원장·묶음·변경 탭을 그대로 쓴다 ----------
CELL_VAL = ("v", "f")
CELL_SKIP = ("v",)  # 수식 칸의 계산값만 바뀐 것은 따로 세지 않는다(수식이 같으면 "값"이 아니다)
TAB_EXTRA = (("cols", "열 너비"), ("rows", "행 높이"), ("merges", "병합"), ("hiddenCols", "열 숨김"), ("hiddenRows", "행 숨김"),
             ("freeze", "틀 고정"), ("filter", "필터"), ("cond", "조건부 서식"), ("valid", "유효성"), ("size", "크기"),
             ("grid", "눈금선"), ("hidden", "탭 숨김"), ("tables", "표"))


def _draw_id(d, i):
    """sheet.js drawId 와 같다 - id, 없으면 src 파일 이름(확장자 뺌), 그것도 없으면 img<순번>"""
    if d.get("id"):
        return str(d["id"])
    base = re.sub(r"\.[^.]+$", "", str(d.get("src") or "").split("/")[-1])
    return base or f"img{i + 1}"


def _cell_text(o):
    if o is None:
        return ""
    if not isinstance(o, dict):
        return short(o)
    if o.get("f"):
        return short(o["f"] if str(o["f"]).startswith("=") else "=" + str(o["f"]))
    return short(o.get("v", ""))


def diff_cell(a, b):
    """셀 두 판 - 종류(값·수식·서식·추가·삭제)와 글 전→후. 같으면 None"""
    oa, ob = _cell_norm(a), _cell_norm(b)
    if canon(oa) == canon(ob):
        return None
    if oa is None:
        return {"kinds": ["추가"], "before": "", "after": _cell_text(b)}
    if ob is None:
        return {"kinds": ["삭제"], "before": _cell_text(a), "after": ""}
    kinds = []
    if canon(oa.get("f", _MISSING)) != canon(ob.get("f", _MISSING)):
        kinds.append("수식")
    elif not ob.get("f") and canon(oa.get("v", _MISSING)) != canon(ob.get("v", _MISSING)):
        kinds.append("값")
    rest = [k for k in list(oa) + [k for k in ob if k not in oa] if k not in CELL_VAL and canon(oa.get(k, _MISSING)) != canon(ob.get(k, _MISSING))]
    if any(k == "note" for k in rest):
        kinds.append("메모")
    if any(k == "link" for k in rest):
        kinds.append("링크")
    if any(k == "cm" for k in rest):
        kinds.append("댓글")  # 셀 댓글(스레드 - sheetcmt.js)
    if any(k not in ("note", "link", "cm") for k in rest):
        kinds.append("서식")
    if not kinds:
        return None  # 수식 칸의 계산값(v)만 바뀜
    txt = bool({"값", "수식"} & set(kinds))
    return {"kinds": kinds, "before": _cell_text(a) if txt else "", "after": _cell_text(b) if txt else ""}


def _cell_sort(k):
    m = re.match(r"([A-Za-z]+)(\d+)$", k)
    if not m:
        return (1 << 30, 0)
    c = 0
    for ch in m.group(1).upper():
        c = c * 26 + ord(ch) - 64
    return (int(m.group(2)), c)


def diff_sheet(old, new):
    """시트 문서 비교 - 항목 = 탭(sid = 탭 id, title = 탭 이름), els = 셀(id = 칸 주소)·그림(id = 그림 id, kinds 에 "그림"),
    extra = 열 너비·병합·필터 등 탭 속성. 순서·이동 판정은 diff_deck 과 같다."""
    os_, ns = old.get("sheets") or [], new.get("sheets") or []
    om = {t.get("id"): (t, i) for i, t in enumerate(os_) if isinstance(t, dict)}
    nm = {t.get("id"): (t, i) for i, t in enumerate(ns) if isinstance(t, dict)}
    oc = [t.get("id") for t in os_ if isinstance(t, dict) and t.get("id") in nm]
    npos = {t.get("id"): i for i, t in enumerate([t for t in ns if isinstance(t, dict) and t.get("id") in om])}
    stable = {oc[i] for i in _lis_stable([npos[i] for i in oc])}
    items = []
    for i, t in enumerate(ns):
        if not isinstance(t, dict):
            continue
        sid = t.get("id")
        if sid not in om:
            items.append({"sid": sid, "idx": i, "kind": "추가", "moved": None, "title": str(t.get("name") or t.get("id") or ""), "els": [], "extra": []})
            continue
        o, oi = om[sid]
        a, b = o.get("cells") or {}, t.get("cells") or {}
        it = _sheet_tab_item(o, oi, t, i, sorted(set(a) | set(b), key=_cell_sort), sid not in stable)
        if it:
            items.append(it)
    for i, t in enumerate(os_):
        if isinstance(t, dict) and t.get("id") not in nm:
            items.append({"sid": t.get("id"), "idx": i, "kind": "삭제", "moved": None, "title": str(t.get("name") or t.get("id") or ""),
                          "els": [], "extra": [], "gone": True})
    return items


def _diff_sheet_only(old, new, only):
    """diff_sheet 를 only 의 탭·칸으로 한정 - 같은 결과를 장담할 수 있을 때만, 아니면 None(전체 비교로).
    조건: 양쪽 탭이 모두 dict · id 가 겹치지 않고 순서까지 같다(추가·삭제·이동 없음) · 한정 칸 키는 문자열이고 정렬 값이 서로 다르다(전체 비교의 동률 순서는 집합 순서라 재현 못 함).
    only 에 없는 탭·칸, 탭 속성은 안 바뀐 것으로 본다(호출자 보증 - 칸 작업만 얹었고 old 가 작업을 얹기 전 파일과 같은 내용)."""
    if not isinstance(only, dict):
        return None
    os_, ns = old.get("sheets") or [], new.get("sheets") or []
    if not isinstance(os_, list) or not isinstance(ns, list) or not all(isinstance(t, dict) for t in os_) or not all(isinstance(t, dict) for t in ns):
        return None
    ids = [t.get("id") for t in ns]
    try:
        if ids != [t.get("id") for t in os_] or len(set(ids)) != len(ids):
            return None
    except TypeError:  # 해시할 수 없는 id
        return None
    keys = {}
    for sid, ks in only.items():
        if not isinstance(ks, (set, frozenset, list, tuple)) or not all(isinstance(k, str) for k in ks):
            return None
        srt = [_cell_sort(k) for k in set(ks)]
        if len(set(srt)) != len(srt):
            return None
        keys[sid] = sorted(set(ks), key=_cell_sort)
    items = []
    for i, t in enumerate(ns):
        sid = t.get("id")
        if sid not in keys:
            continue
        it = _sheet_tab_item(os_[i], i, t, i, keys[sid], False)  # 순서가 같으니 이동 없음 · oi == i
        if it:
            items.append(it)
    return items


def _sheet_tab_item(o, oi, t, i, cell_keys, moved):
    """탭 한 쌍의 항목(바뀐 것이 없으면 None) - diff_sheet · _diff_sheet_only 공용. cell_keys = 견줄 칸 키(차례 그대로 els 에)"""
    sid, title = t.get("id"), str(t.get("name") or t.get("id") or "")
    a, b = o.get("cells") or {}, t.get("cells") or {}
    els = []
    for k in cell_keys:
        d = diff_cell(a.get(k), b.get(k))
        if d:
            els.append({"id": k, **d, **({"gone": True} if b.get(k) is None else {})})
    od = {_draw_id(d, j): d for j, d in enumerate(o.get("drawings") or []) if isinstance(d, dict)}
    nd = {_draw_id(d, j): d for j, d in enumerate(t.get("drawings") or []) if isinstance(d, dict)}
    for k, d in nd.items():
        if k not in od:
            els.append({"id": k, "kinds": ["그림", "추가"], "before": "", "after": short(d.get("src") or "")})
        elif canon(od[k]) != canon(d):
            geo = any(canon(od[k].get(x, _MISSING)) != canon(d.get(x, _MISSING)) for x in ("at", "dx", "dy", "w", "h"))
            els.append({"id": k, "kinds": ["그림", "위치·크기" if geo else "모양"], "before": "", "after": ""})
    for k, d in od.items():
        if k not in nd:
            els.append({"id": k, "kinds": ["그림", "삭제"], "before": short(d.get("src") or ""), "after": "", "gone": True})
    extra = [name for key, name in TAB_EXTRA if canon(o.get(key, _MISSING)) != canon(t.get(key, _MISSING))]
    if canon(o.get("name", _MISSING)) != canon(t.get("name", _MISSING)):
        extra.append("이름")
    if not (els or extra or moved):
        return None
    it = {"sid": sid, "idx": i, "kind": "수정" if (els or extra) else "이동", "moved": [oi + 1, i + 1] if moved else None,
          "title": title, "els": els[:MAX_ELS], "extra": extra}
    if len(els) > MAX_ELS:
        it["truncated"] = len(els) - MAX_ELS
    return it


def _cell_norm(raw):
    """셀 값 비교용 - 값만 있는 셀(1)과 {"v": 1} 을 같게 본다"""
    if raw is None:
        return None
    return raw if isinstance(raw, dict) else {"v": raw}


def cell_diff(old, new, limit=2000):
    """시트 문서 두 판의 바뀐 셀 - [{"tab", "name", "key", "before", "after"}] (before/after 는 셀 원래 모양, 없으면 None).
    요청 카드의 "AI 가 바꾼 셀 n개 · 보기 · 되돌리기"(/api/reqdiff)와 save_deck 출력에 쓴다. 탭은 id 로 짝짓는다."""
    out = []
    ot = {t.get("id"): t for t in (old or {}).get("sheets") or [] if isinstance(t, dict)}
    for t in (new or {}).get("sheets") or []:
        if not isinstance(t, dict):
            continue
        a = (ot.get(t.get("id")) or {}).get("cells") or {}
        b = t.get("cells") or {}
        for k in list(b) + [k for k in a if k not in b]:
            if _cell_norm(a.get(k)) != _cell_norm(b.get(k)):
                out.append({"tab": t.get("id"), "name": t.get("name", ""), "key": k, "before": a.get(k), "after": b.get(k)})
                if len(out) >= limit:
                    return out
    return out
