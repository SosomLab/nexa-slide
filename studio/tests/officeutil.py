# -*- coding: utf-8 -*-
"""시험이 Office(Word · Excel · PowerPoint)를 띄워도 되는지 - 한 곳에서 판정한다(DR-P26).

- verify.py --level quick|full 은 기본으로 자식에 NEXA_SLIDE_NO_OFFICE=1 을 준다(`--office` 를 주면 뺀다).
- 변수가 "1" 이면 Office 를 띄우는 자리는 `skip(무엇)` 으로 `SKIP <무엇> (NO_OFFICE)` 한 줄을 남기고 건너뛴다 - 실패로 세지 않는다.
  run_all 이 이 줄을 세어 '건너뜀 N(Office)' 로 보이고, verify 요약(summary.md)의 runall 메모에 옮긴다.
- 기대값은 그대로다 - 건너뛰기만 한다. 내보내기(DOCX · PPTX · XLSX · PDF)를 건드린 변경은 `verify.py --level full --office` 로 한 번 더 돌린다.
"""
import os

MARK = "(NO_OFFICE)"


def office_ok():
    """Office 를 띄워도 되면 True(변수 NEXA_SLIDE_NO_OFFICE 가 "1" 이 아니면)."""
    return os.environ.get("NEXA_SLIDE_NO_OFFICE") != "1"


def skip(what):
    """건너뛴 자리를 한 줄로 남긴다 - run_all 이 센다."""
    print(f"SKIP {what} {MARK}", flush=True)
