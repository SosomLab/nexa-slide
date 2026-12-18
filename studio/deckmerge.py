# -*- coding: utf-8 -*-
"""덱·시트 문서 3-way 병합 - 동시 편집 1단계(docs/collab.md 4절 1단계).

    merged, conflicts = merge3(base, ours, theirs, prefer="ours")

base   = 보낸 쪽이 고치기 시작한 버전(편집기가 읽은 판, AI 사본을 만든 판)
ours   = 지금 저장하려고 보낸 문서
theirs = 지금 파일(그 사이 다른 사람·AI·빌드가 저장한 것)
prefer = 같은 단위를 양쪽이 다르게 고쳤을 때 이기는 쪽. 서버는 사람끼리면 나중 저장(ours), AI 저장이면 사람(theirs).

병합 단위(서로 다른 단위를 고치면 둘 다 남는다)
- 슬라이드 덱: 덱 속성 → 장(id) → 장 속성 · 요소(id) → 요소 속성. 위치·크기(x·y·w·h·rot)는 한 묶음.
- 시트 문서: 탭(id) → 탭 속성(cols·rows 는 열·행마다) · 셀(키) → 셀 내용(f 가 있으면 f, 없으면 v) · 서식 키마다.
  계산값 v 는 내용과 같이 움직이고(수식 셀은 화면이 다시 계산), 서식은 키마다 따로 병합한다.
- 댓글(슬라이드 slide.comments · 페이지 doc.comments): 스레드(id) → 스레드 속성 · 답글(id). 두 사람이 동시에 다른 댓글 · 답글을 달아도 둘 다 남는다.
  시트 셀 댓글(셀 키 cm = 스레드 하나)도 같은 스레드 규칙(답글 id 마다 · resolved · text 는 값 하나). 같은 칸에 두 쪽이 따로 새 스레드를 달면
  prefer 쪽이 스레드, 다른 쪽의 첫 글 · 답글은 그 답글로 붙는다(sheetcmt.js save 와 같다 - 글을 잃지 않게).
  한쪽이 스레드를 지우고 다른 쪽이 고치면(답글 등) 장 · 요소 목록처럼 수정이 이긴다. 병합 뒤 한 칸에 메모(note)와 스레드가 함께 남으면
  메모를 스레드의 답글로 접는다(xlsx_comments.fold_note - 가져오기 · 내보내기와 같은 규칙).
- 순서(장·요소·탭): 한쪽만 순서를 바꿨으면 그쪽, 아니면 theirs. 한쪽만 더한 항목은 그쪽 목록에서 바로 앞 항목 뒤에 넣는다.
- 삭제 대 수정: 수정이 이긴다(데이터를 잃지 않는 쪽) - 충돌로 남긴다. 양쪽이 같은 id 를 새로 만들면 속성 병합.
충돌 = [{"path": "slides/s01/elements/e03/text", "kept": "ours"|"theirs", "ours": …, "theirs": …}] - 진 값은 원장·알림에 남긴다.
입력은 고치지 않는다(복사해 쓴다). 화면 쪽 같은 규칙은 nexa-merge.js(있다면)와 tests/deckmerge_cases.json 으로 맞춘다."""
import copy

MISSING = object()  # 없는 키·항목
GEOM = ("x", "y", "w", "h", "rot")  # 요소의 위치·크기 - 한 묶음
SKIP_TOP = ("updated",)  # 저장할 때 서버가 새로 넣는 값 - 병합하지 않는다


def _eq(a, b):
    if a is MISSING or b is MISSING:
        return a is b
    return a == b


def _cm_chars(runs):
    """글 조각 → 글자마다 (글자, 댓글 표지를 뺀 서식(JSON 글), 댓글 id 집합). 조각 꼴이 아니면 None."""
    import json
    out = []
    for r in runs:
        if not isinstance(r, dict) or not isinstance(r.get("t"), str):
            return None
        key = json.dumps({k: v for k, v in r.items() if k not in ("t", "cm")}, sort_keys=True, ensure_ascii=False)
        ids = frozenset(r["cm"].split()) if isinstance(r.get("cm"), str) else frozenset()
        out += [(ch, key, ids, "img" in r) for ch in r["t"]]
    return out


def merge_runs_cm(b, o, t):
    """같은 문단의 글을 두 쪽이 서식 · 글은 같게 두고 댓글 표지(cm)만 다르게 고쳤으면 글자마다 합친다 - 아니면 None(값 하나 규칙으로).
    글자마다 = 두 쪽에 다 있는 id + 한쪽이 새로 단 id(기준에 없던 것). 한쪽이 뗀 id(기준에 있던 것)는 뗀다. 기준의 글이 다르면 기준 없이 합집합."""
    import json
    if not isinstance(o, list) or not isinstance(t, list):
        return None
    co, ct = _cm_chars(o), _cm_chars(t)
    if co is None or ct is None or [x[:2] for x in co] != [x[:2] for x in ct]:
        return None
    cb = _cm_chars(b) if isinstance(b, list) else None
    if cb is None or [x[:2] for x in cb] != [x[:2] for x in co]:
        cb = [(None, None, frozenset(), False)] * len(co)
    out = []
    for (ch, key, io, img), (_, _, it, _), (_, _, ib, _) in zip(co, ct, cb):
        ids = (io & it) | (io - ib) | (it - ib)
        cm = " ".join(sorted(ids))
        if out and not img and not out[-1][3] and out[-1][1] == key and out[-1][2] == cm:
            out[-1][0] += ch
        else:
            out.append([ch, key, cm, img])
    return [{"t": s, **json.loads(key), **({"cm": cm} if cm else {})} for s, key, cm, _ in out]


class _M:
    def __init__(self, prefer, keep_delete=None):
        assert prefer in ("ours", "theirs"), prefer
        self.prefer, self.conflicts, self.keep_delete = prefer, [], keep_delete

    def val(self, path, b, o, t):
        """값 하나 - 한쪽만 바꿨으면 그쪽, 둘 다 같게 바꿨으면 그 값, 다르게 바꿨으면 prefer(충돌로 남김)."""
        if _eq(o, t):
            return o
        if _eq(o, b):
            return t
        if _eq(t, b):
            return o
        kept = self.prefer
        self.conflicts.append({"path": path, "kept": kept, "ours": None if o is MISSING else o, "theirs": None if t is MISSING else t})
        return o if kept == "ours" else t

    def keys(self, path, b, o, t, special=None, groups=()):
        """객체 키마다 val. special = {키: 함수(path, b, o, t)} 는 그 함수로, groups = 한 묶음으로 다룰 키들."""
        special = special or {}
        b, o, t = (x if isinstance(x, dict) else {} for x in (b, o, t))
        out, grouped = {}, {k for g in groups for k in g}
        for g in groups:  # 묶음 - 묶음 전체를 값 하나로
            pick = lambda d: tuple(d.get(k, MISSING) for k in g)  # noqa: E731
            n = len(self.conflicts)
            r = self.val(f"{path}/{'·'.join(g)}", pick(b), pick(o), pick(t))
            for c in self.conflicts[n:]:  # 충돌 기록에는 묶음을 {키: 값}(없는 키는 뺌)으로 - 원장·응답 JSON 에 MISSING 이 새지 않게
                for side, d in (("ours", o), ("theirs", t)):
                    c[side] = {k: d[k] for k in g if k in d}
            for k, v in zip(g, r):
                if v is not MISSING:
                    out[k] = v
        order = list(t) + [k for k in o if k not in t] + [k for k in b if k not in t and k not in o]
        for k in order:
            if k in grouped or k in out:
                continue
            bv, ov, tv = b.get(k, MISSING), o.get(k, MISSING), t.get(k, MISSING)
            r = special[k](f"{path}/{k}", bv, ov, tv) if k in special else self.val(f"{path}/{k}", bv, ov, tv)
            if r is not MISSING:
                out[k] = r
        return {k: out[k] for k in order + [k for k in out if k not in order] if k in out}

    def ilist(self, path, b, o, t, item):
        """id 가 있는 항목 목록(장·요소·탭) - 항목마다 item(path, b, o, t), 삭제 대 수정은 수정, 순서는 바꾼 쪽."""
        lists = [x if isinstance(x, list) else [] for x in (b, o, t)]
        if any(not isinstance(x, dict) or not x.get("id") for L in lists for x in L):  # id 없는 항목 - 목록 통째로 값 하나
            return self.val(path, b, o, t)
        bi, oi, ti = ({x["id"]: x for x in L} for L in lists)
        kept = {}
        for i in list(ti) + [i for i in oi if i not in ti] + [i for i in bi if i not in ti and i not in oi]:
            bx, ox, tx = bi.get(i, MISSING), oi.get(i, MISSING), ti.get(i, MISSING)
            p = f"{path}/{i}"
            if bx is MISSING:  # 새 항목 - 한쪽만이면 그것, 양쪽이 같은 id 로 만들었으면 속성 병합
                kept[i] = item(p, {}, ox, tx) if ox is not MISSING and tx is not MISSING else (ox if ox is not MISSING else tx)
            elif ox is MISSING and tx is MISSING:
                continue
            elif ox is MISSING or tx is MISSING:  # 한쪽이 지움 - 다른 쪽이 고치지 않았으면 지우고, 고쳤으면 고친 것을 남긴다
                other = tx if ox is MISSING else ox
                if _eq(other, bx):
                    continue
                if self.keep_delete == ("ours" if ox is MISSING else "theirs"):  # 지운 쪽을 지킨다(AI 저장 보호 - 사람이 지운 것을 AI 가 고쳐도 되살리지 않는다)
                    self.conflicts.append({"path": p, "kept": self.keep_delete, "ours": None if ox is MISSING else "(수정)", "theirs": None if tx is MISSING else "(수정)", "rule": "삭제 대 수정 - 삭제를 남김"})
                    continue
                self.conflicts.append({"path": p, "kept": "theirs" if ox is MISSING else "ours", "ours": None if ox is MISSING else "(수정)", "theirs": None if tx is MISSING else "(수정)", "rule": "삭제 대 수정 - 수정을 남김"})
                kept[i] = other
            else:
                kept[i] = item(p, bx, ox, tx)
        # 순서 - 양쪽에 다 있는 id 의 상대 순서를 한쪽만 바꿨으면 그쪽 목록이 기준
        ids_b, ids_o, ids_t = ([x["id"] for x in L] for L in lists)
        common = [i for i in ids_b if i in oi and i in ti]
        rel = lambda ids: [i for i in ids if i in common]  # noqa: E731
        moved_o, moved_t = rel(ids_o) != common, rel(ids_t) != common
        primary, other = (ids_o, ids_t) if moved_o and not moved_t else (ids_t, ids_o)
        seq = [i for i in primary if i in kept]
        for src in (other, ids_b):  # 기준 목록에 없는 항목(다른 쪽이 더했거나 수정이 이겨 살아난 것) - 그 목록의 바로 앞 항목 뒤에
            for n, i in enumerate(src):
                if i in kept and i not in seq:
                    prev = next((src[m] for m in range(n - 1, -1, -1) if src[m] in seq), None)
                    seq.insert(seq.index(prev) + 1 if prev else 0, i)
        return [copy.deepcopy(kept[i]) for i in seq]

    # ---- 슬라이드 덱
    def element(self, path, b, o, t):
        return self.keys(path, b, o, t, groups=(GEOM,))

    def slide(self, path, b, o, t):
        return self.keys(path, b, o, t, special={"elements": lambda p, *x: self.ilist(p, *(v if v is not MISSING else [] for v in x), self.element),
                                                 "comments": self._clst(self.thread)})

    # ---- 댓글(세 화면 같은 형식 - 공용 nexa-comments.js) - 스레드 id 마다, 답글도 id 마다(같은 스레드에 동시에 단 답글이 둘 다 남는다)
    def thread(self, path, b, o, t):
        return self.keys(path, b, o, t, special={"replies": self._clst(self.keys)})

    def _clst(self, item):
        """댓글 · 답글 목록 - 다 지워져 빈 목록이 되었고 한쪽이 키를 지웠으면(화면은 빈 목록을 키째 지운다) 키도 뺀다."""
        def f(p, b, o, t):
            r = self.ilist(p, *(v if v is not MISSING else [] for v in (b, o, t)), item)
            return MISSING if isinstance(r, list) and not r and (o is MISSING or t is MISSING) else r
        return f

    # ---- 시트 문서
    @staticmethod
    def _cell(raw):
        """셀 → (내용, 서식). 내용 = ("f", 수식, v) 또는 ("v", 값) · 빈 칸은 None. 서식 = 그 밖의 키들."""
        if raw is MISSING or raw is None:
            return None, {}
        o = raw if isinstance(raw, dict) else {"v": raw}
        fmt = {k: v for k, v in o.items() if k not in ("v", "f")}
        if o.get("f"):
            return ("f", o["f"], o.get("v")), fmt
        return (("v", o["v"]) if "v" in o else None), fmt

    def cell(self, path, b, o, t):
        (bc, bf), (oc, of), (tc, tf) = self._cell(b), self._cell(o), self._cell(t)
        key = lambda c: None if c is None else c[:2]  # noqa: E731 - 수식 셀은 수식으로 비교(계산값 v 는 다시 계산되므로)
        kc = self.val(f"{path}/내용", key(bc), key(oc), key(tc))
        content = None if kc is None else next(c for c in (oc, tc, bc) if c is not None and c[:2] == kc)
        if content is not None and content[0] == "f" and oc is not None and tc is not None and oc[:2] == tc[:2] == kc:
            # 같은 수식 - 계산값(v)은 캐시라 충돌로 치지 않고, 기준에서 바뀐 쪽(새로 계산한 쪽)을 쓴다
            bv = bc[2] if bc is not None and bc[:2] == kc else None
            content = ("f", kc[1], tc[2] if oc[2] == bv else oc[2])
        fmt = self.keys(path, bf, of, tf, special={"cm": self.cmcell})
        out = dict(fmt)
        if content is not None:
            if content[0] == "f":
                out["f"] = content[1]
                if content[2] is not None:
                    out["v"] = content[2]
            else:
                out["v"] = content[1]
        if isinstance(out.get("cm"), dict) and "note" in out:  # 메모와 스레드가 한 칸에 남았다 - 메모를 답글로 접는다
            import xlsx_comments
            xlsx_comments.fold_note(out)
        if not out:
            return MISSING
        return out["v"] if list(out) == ["v"] else out

    def cmcell(self, path, b, o, t):
        """시트 셀 댓글(cm = 스레드 하나) - 같은 스레드(id)면 thread 규칙(답글 id 마다), 두 쪽이 따로 새 스레드를 달았으면 하나로 묶는다. 그 밖은 값 하나."""
        th = lambda x: isinstance(x, dict) and isinstance(x.get("id"), str) and bool(x["id"])  # noqa: E731
        if th(o) and th(t):
            if o["id"] == t["id"]:
                return self.thread(path, b if th(b) and b["id"] == o["id"] else {}, o, t)
            if not th(b):
                main, other = (o, t) if self.prefer == "ours" else (t, o)
                out = copy.deepcopy(main)
                have = {r.get("id") for r in out.get("replies") or [] if isinstance(r, dict)}
                extra = [{k: other[k] for k in ("id", "author", "at", "text") if k in other}] + list(other.get("replies") or [])
                add = [copy.deepcopy(r) for r in extra if isinstance(r, dict) and r.get("id") not in have]
                if add:
                    out["replies"] = list(out.get("replies") or []) + add
                return out
        if th(b) and (o is MISSING) != (t is MISSING):  # 한쪽이 스레드를 지움 - 다른 쪽이 고쳤으면 수정이 이긴다(ilist 의 삭제 대 수정과 같다)
            other = t if o is MISSING else o
            if th(other) and other["id"] == b["id"] and not _eq(other, b):
                gone = "ours" if o is MISSING else "theirs"
                if self.keep_delete == gone:
                    self.conflicts.append({"path": path, "kept": gone, "ours": None if o is MISSING else "(수정)", "theirs": None if t is MISSING else "(수정)", "rule": "삭제 대 수정 - 삭제를 남김"})
                    return MISSING
                self.conflicts.append({"path": path, "kept": "theirs" if o is MISSING else "ours", "ours": None if o is MISSING else "(수정)", "theirs": None if t is MISSING else "(수정)", "rule": "삭제 대 수정 - 수정을 남김"})
                return copy.deepcopy(other)
        return self.val(path, b, o, t)

    def cells(self, path, b, o, t):
        b, o, t = (x if isinstance(x, dict) else {} for x in (b, o, t))
        out = {}
        for k in list(t) + [k for k in o if k not in t] + [k for k in b if k not in t and k not in o]:
            r = self.cell(f"{path}/{k}", b.get(k, MISSING), o.get(k, MISSING), t.get(k, MISSING))
            if r is not MISSING:
                out[k] = r
        return out

    def tab(self, path, b, o, t):
        one = lambda p, *x: self.keys(p, *(v if v is not MISSING else {} for v in x))  # noqa: E731 - 열 너비·행 높이는 열·행마다
        return self.keys(path, b, o, t, special={"cells": self.cells, "cols": one, "rows": one})

    # ---- 페이지 문서(kind page) - 블록(문단·표·그림)마다, 표는 행·칸·칸 안 블록까지 id 로 합친다
    #   문단의 글(runs)은 값 하나다 - 두 쪽이 같은 문단의 글을 고치면 충돌(prefer), 글과 문단 속성(정렬·스타일·목록)은 따로 합쳐진다
    def _lst(self, item):
        return lambda p, *x: self.ilist(p, *(v if v is not MISSING else [] for v in x), item)

    def pblock(self, path, b, o, t):
        return self.keys(path, b, o, t, special={"rows": self._lst(self.prow), "runs": self.pruns})

    def pruns(self, path, b, o, t):
        """문단의 글 - 값 하나. 다만 두 쪽이 댓글 표지(cm)만 다르게 고쳤으면 글자마다 합친다(동시에 단 댓글이 둘 다 남게)."""
        if not _eq(o, t) and not _eq(o, b) and not _eq(t, b):
            r = merge_runs_cm(None if b is MISSING else b, None if o is MISSING else o, None if t is MISSING else t)
            if r is not None:
                return r
        return self.val(path, b, o, t)

    def prow(self, path, b, o, t):
        return self.keys(path, b, o, t, special={"cells": self._lst(self.pcell)})

    def pcell(self, path, b, o, t):
        return self.keys(path, b, o, t, special={"blocks": self._lst(self.pblock)})

    def ppage(self, path, b, o, t):
        part = lambda p, *x: self.keys(p, *(v if v is not MISSING else {} for v in x), special={"blocks": self._lst(self.pblock)})  # noqa: E731
        return self.keys(path, *(v if v is not MISSING else {} for v in (b, o, t)), special={"header": part, "footer": part})

    def deck(self, b, o, t):
        b, o, t = (x if isinstance(x, dict) else {} for x in (b, o, t))
        lst = lambda item: (lambda p, *x: self.ilist(p, *(v if v is not MISSING else [] for v in x), item))  # noqa: E731
        if "page" in (b.get("kind"), o.get("kind"), t.get("kind")):
            one = lambda p, *x: self.keys(p, *(v if v is not MISSING else {} for v in x))  # noqa: E731 - 스타일은 이름마다
            res = self.keys("", {k: v for k, v in b.items() if k not in SKIP_TOP}, {k: v for k, v in o.items() if k not in SKIP_TOP},
                            {k: v for k, v in t.items() if k not in SKIP_TOP},
                            special={"blocks": lst(self.pblock), "objects": lst(self.element), "page": self.ppage, "styles": one, "comments": self._clst(self.thread)})
            for k in SKIP_TOP:
                if k in o:
                    res[k] = o[k]
            return res
        res = self.keys("", {k: v for k, v in b.items() if k not in SKIP_TOP}, {k: v for k, v in o.items() if k not in SKIP_TOP},
                        {k: v for k, v in t.items() if k not in SKIP_TOP}, special={"slides": lst(self.slide), "sheets": lst(self.tab)})
        for k in SKIP_TOP:
            if k in o:
                res[k] = o[k]
        return res


def merge3(base, ours, theirs, prefer="ours", keep_delete=None):
    """(병합 결과, 충돌 목록). 입력은 고치지 않는다. keep_delete = "ours"|"theirs" 면 그쪽이 지운 항목은 다른 쪽이 고쳤어도 지운 채로 둔다(기본 = 수정을 남김)."""
    m = _M(prefer, keep_delete)
    merged = m.deck(copy.deepcopy(base), copy.deepcopy(ours), copy.deepcopy(theirs))
    for c in m.conflicts:
        c["path"] = c["path"].lstrip("/")
    return merged, m.conflicts


def describe(conflicts, limit=8):
    """충돌을 사람이 읽을 한 줄씩 - 응답·원장·AI reply 에 쓴다."""
    out = []
    for c in conflicts[:limit]:
        who = "보낸 쪽" if c["kept"] == "ours" else "파일 쪽"
        out.append(f"{c['path']}: {c.get('rule') or '양쪽이 다르게 고침'} → {who} 값을 남김")
    if len(conflicts) > limit:
        out.append(f"… 외 {len(conflicts) - limit}건")
    return out
