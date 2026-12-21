# -*- coding: utf-8 -*-
"""표시 형식 엔진(numfmt.py) 시험 - numfmt_cases.json 의 사례(형식 · 값 · 기대 글 · 기대 색)를 비교한다.
화면 짝(nexa-numfmt.js)도 같은 사례 파일로 돌린다(numfmt_check.js - node 가 있으면 여기서 함께) - 두 곳의 규칙이 같아야 한다."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numfmt  # noqa: E402


class _Err:
    def __init__(self, code):
        self.code = code


def main():
    spec = json.loads((HERE / "numfmt_cases.json").read_text(encoding="utf-8"))
    fails, ok, unsure = [], 0, 0
    for k in spec["cases"]:
        v = k["v"]
        if isinstance(v, dict) and "err" in v:
            v = _Err(v["err"])
        r = numfmt.format(v, k["f"])
        want = k.get("c")
        unsure += 1 if k.get("unsure") else 0
        if r["text"] == k["t"] and r["color"] == want:
            ok += 1
        else:
            fails.append(k["f"])
            print(f"FAIL {k['f']!r} {k['v']!r} → {r['text']!r} {r['color'] or ''} (기대 {k['t']!r} {want or ''})")
    for fid, code in spec["builtin"]:
        if numfmt.builtin(fid) == code:
            ok += 1
        else:
            fails.append(f"builtin {fid}")
            print(f"FAIL builtin({fid}) → {numfmt.builtin(fid)!r}")
    for code, want in spec["isDate"]:
        if numfmt.is_date(code) == want:
            ok += 1
        else:
            fails.append(f"is_date {code}")
            print(f"FAIL is_date({code!r}) → {numfmt.is_date(code)}")
    print(f"numfmt(py): {ok} 통과 · {len(fails)} 실패 · 사례 {len(spec['cases'])}(unsure {unsure})")
    if shutil.which("node"):  # 화면 짝(nexa-numfmt.js)도 같은 사례로 - 두 곳 동일성
        r = subprocess.run(["node", str(HERE / "numfmt_check.js")], capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(r.stdout.strip())
        if r.returncode:
            fails.append("화면 표시 형식(nexa-numfmt.js)")
    else:
        print("node 없음 - nexa-numfmt.js 대조는 건너뜀")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
