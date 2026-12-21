# -*- coding: utf-8 -*-
"""page_render_check.js 가 부른다 - 표준 입력의 페이지 문서를 page_doc.py 규칙으로 풀어 JSON 으로 찍는다(화면 규칙과 맞춰 보기)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import copy  # noqa: E402
import import_docx  # noqa: E402
import page_doc as P  # noqa: E402

d = json.loads(sys.stdin.buffer.read().decode("utf-8"))
sys.stdout.reconfigure(encoding="utf-8")
f = d.get("fields") or {"blocks": []}  # 책갈피 · 상호 참조 · 캡션 번호 사례(따로 둔 문서)
tos = ["구조도", "칸_1", "f1", "f4", "없음", "머리"]
stripped = copy.deepcopy(d["blocks"] + (d.get("listx") or []))  # listx = 시작 값이 여러 문단에 든 옛 꼴 사례
import_docx._strip_starts(stripped)  # 가져오기의 시작 값 정리 - 화면 fixStarts 와 같은 규칙인지


def _ref(t):
    b = P.ref_target(f, t)
    return [b["id"], P.block_text(f, b)] if b else None


print(json.dumps({"markers": P.list_markers(d["blocks"]), "box": P.page_box(d),
                  "styles": {k: P.resolve_style(d, k) for k in ["body", "h1", "h2", "nope"]},
                  "endnotes": [[P.roman(k), t] for k, t in P.endnotes(d)],
                  "toc": [list(x) for x in P.toc_entries(d, 6)], "toc2": [list(x) for x in P.toc_entries(d, 2)],
                  "seqs": {f"{k[0]}|{k[1]}": n for k, n in P.seq_numbers(f).items()}, "bms": P.bookmarks(f), "stripped": stripped, "refs": [_ref(t) for t in tos],
                  "bmre": [bool(P.BM_RE.match(t)) for t in ["구조도", "_Ref123", "a1", "1a", "a-b", "a b", "x" * 40, "x" * 41]]}, ensure_ascii=False))
