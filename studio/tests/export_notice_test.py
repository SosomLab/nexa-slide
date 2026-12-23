# -*- coding: utf-8 -*-
"""내보내기 알림(0.26.65) 시험 - 흐림 톤(tone blur) 그림은 DOCX · XLSX 에 톤 없이 나간다 → 그 수를 알린다.
보는 것: shape_style.export_notes(페이지 objects · 시트 drawings - 그림만 · 수) · export_docx · export_xlsx main 이 'notice: …' 줄을 낸다(원문) ·
  server.export_warnings(로그 → {"warnings": […]} | {} - 원문에서 함수만 떼어 돌린다 · 서버를 띄우지 않는다) · DOCX · XLSX 응답에 붙는다(원문).
서버 · Office · 임시 폴더 없음.
  python studio/tests/export_notice_test.py"""
import ast
import re
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO))
import shape_style as SS  # noqa: E402

fails, n = [], 0


def check(name, ok, got=None):
    global n
    n += 1
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f" → {got!r}"))
    if not ok:
        fails.append(name)


# ---- 1. shape_style.export_notes
PAGE = [{"type": "image", "tone": "blur"}, {"type": "image", "tone": "gray"}, {"type": "image", "tone": "blur", "effect": "frame"}, {"type": "shape", "shape": "rect", "tone": "blur"}, {"type": "image"}]
SHEET = [{"src": "a.png", "tone": "blur"}, {"type": "image", "tone": "blur"}, {"type": "chart", "tone": "blur"}, {"type": "shape", "tone": "blur"}]
got = [SS.export_notes(PAGE), SS.export_notes(SHEET), SS.export_notes([{"type": "image", "tone": "gray"}]), SS.export_notes(None), SS.export_notes([]), SS.export_notes(["x", None])]
check("export_notes - 그림(type image · 시트는 type 없음도)의 흐림 톤 수 · 도형 · 차트 · 다른 톤 뺌 · 없으면 []",
      got == [["흐림 톤 그림 2개는 톤 없이 내보냈습니다"], ["흐림 톤 그림 2개는 톤 없이 내보냈습니다"], [], [], [], []], got)
check("blip_fx_xml - 흐림 톤은 여전히 내보내지 않는다(알림의 전제)", SS.blip_fx_xml({"tone": "blur"}) == "" and SS.blip_fx_xml({"tone": "gray"}) != "")

# ---- 2. 내보내기 main 이 알림 줄을 낸다(원문)
ed = (STUDIO / "export_docx.py").read_text(encoding="utf-8")
ex = (STUDIO / "export_xlsx.py").read_text(encoding="utf-8")
check("export_docx · export_xlsx main - 파일 줄 뒤에 shape_style.NOTICE + 글(페이지 objects · 시트 모든 탭 drawings)",
      SS.NOTICE == "notice: "
      and 'print(out)\n    for m in shape_style.export_notes(doc.get("objects")):' in ed and ed.count("print(shape_style.NOTICE + m)") == 1
      and 'print(f"{out.suffix[1:]}: {out}")\n    for m in shape_style.export_notes([d for t in doc.get("sheets") or [] if isinstance(t, dict) for d in t.get("drawings") or []]):' in ex
      and ex.count("print(shape_style.NOTICE + m)") == 1)

# ---- 3. server.export_warnings(함수만 떼어 돌린다) · 응답에 붙는 자리
sv = (STUDIO / "server.py").read_text(encoding="utf-8")
fn = next(x for x in ast.parse(sv).body if isinstance(x, ast.FunctionDef) and x.name == "export_warnings")
ns = {"re": re}
exec(compile(ast.Module(body=[fn], type_ignores=[]), "server.export_warnings", "exec"), ns)
W = ns["export_warnings"]
log = "D:/out/p.docx\nnotice: 흐림 톤 그림 2개는 톤 없이 내보냈습니다\n다른 줄 notice: 아님\nnotice:   둘째  "
got = [W(log), W("xlsx: D:/out/s.xlsx"), W(""), W(None), len(W("\n".join(["notice: x"] * 30))["warnings"])]
check("export_warnings - 줄 머리 'notice: ' 만 · 앞뒤 공백 뗌 · 없으면 {}(전과 같은 응답) · 20개까지",
      got == [{"warnings": ["흐림 톤 그림 2개는 톤 없이 내보냈습니다", "둘째"]}, {}, {}, {}, 20], got)
check("server - DOCX(PDF 아닌) · XLSX 성공 응답에 **export_warnings(log) · PPTX · CSV 응답은 그대로",
      '"name": export_name(i, ".docx"), **export_warnings(log)})' in sv and '"macros": f.suffix == ".xlsm", **export_warnings(log)})' in sv and sv.count("**export_warnings(log)") == 2)

print(f"\n{'실패 ' + str(len(fails)) if fails else '통과'} {n - len(fails)}/{n}")
sys.exit(1 if fails else 0)
