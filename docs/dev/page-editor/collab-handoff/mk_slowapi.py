# PG-117 재현 시나리오 - fmlref · sheetbig 사본에 slowApi(/api/version · /api/requests 를 3초 늦춤 - smoke.js)를 붙인다. 원본을 고치면 다시 만든다.
# 시트 init 이 loadDeck 뒤 await(요청 · 판)를 기다린 다음에야 입력 리스너를 달던 틈(e5f3790 전)에서 둘 다 실패 · 고친 뒤 통과(2026-12-16 협업 확인)
import json
from pathlib import Path

D = Path(__file__).resolve().parents[4] / "studio" / "tests" / "scenarios"
for n in ("fmlref", "sheetbig"):
    s = json.loads((D / f"{n}_test.json").read_text(encoding="utf-8"))
    s["slowApi"] = {"pattern": "/api/version|/api/requests", "ms": 3000}
    (D / f"slowapi_{n}_test.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("ok", f"slowapi_{n}_test.json")
