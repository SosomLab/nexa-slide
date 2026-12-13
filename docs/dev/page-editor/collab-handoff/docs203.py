import sys, os
root, OK = sys.argv[1], sys.argv[2]

def rw(rel, fn):
    p = os.path.join(root, rel)
    s = open(p, encoding="utf-8").read()
    t = fn(s)
    assert t != s, rel
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(t)
    print("ok", rel)

CL = """## 0.25.203 - 2026-12-13 · 페이지 표 칸 범위를 PowerPoint 로 서식째 · 엑셀 붙여넣기 결함 고침(사용자 보고)

- **페이지 표 칸 범위 → PowerPoint 표 서식째** - 페이지 본문 표에서 칸 범위를 복사하면 PowerPoint 표 형식(Art::Table)에 칸 서식(채움 · 굵게 · 기울임 · 글자색 · 크기 · 가로 / 세로 맞춤) · 실제 열 너비 · 행 높이 · 병합이 실린다(전에는 값만 · 칸 120×28 고정 - 0.25.201 의 알려진 한계 · TODO PG-135). 칸 안 글 일부만 굵게처럼 섞인 서식은 싣지 않는다.
- **고침(사용자 보고) - 엑셀에서 붙인 칸 글이 Enter 친 것처럼 갈림** - 엑셀이 HTML 원문에서 긴 글과 줄바꿈(<br>) 뒤를 줄을 나눠 들여 적는 것을 그대로 읽어, 칸 글이 여러 줄로 갈리고 둘째 줄부터 앞에 빈칸이 붙었다. 이제 줄바꿈은 칸 안 줄바꿈(<br>)과 문단 경계에서만 · 원문의 줄바꿈 · 들여쓰기는 빈칸 하나 · 줄 앞뒤 빈칸은 뗌 · 띄어쓰기를 지키는 빈칸(&nbsp;)은 남긴다.
- **고침(사용자 보고) - 시트 안 복사 → 붙여넣기에서 합친 칸이 풀림** - 복사한 범위 안의 병합을 붙인 자리에 다시 합친다(다른 탭에 붙여도). 붙인 자리에 걸친 옛 병합은 지우고, 잘라내기면 원래 자리 병합을 없앤다. 병합이 없는 범위를 붙일 때는 붙인 자리 병합을 건드리지 않는다. 실행 취소 한 번.
- **고침(사용자 보고) - 엑셀의 이름 색을 못 읽음** - 엑셀은 기본 색을 이름(`color:white` · `red`)으로 적는데 #RRGGBB · rgb() 만 읽어 짙은 머리글의 흰 글자가 검게 붙었다. 이제 이름 색도 읽는다(공용 표 · `windowtext` 같은 시스템 색은 색 없음).
- 시험: OKSTR · 새 시나리오 clipcells_pg · sheetmergeclip_ui(9단계) · clipxls X7(9단계).

"""

rw("CHANGELOG.md", lambda s: s.replace("## 0.25.202 - 2026-12-13", CL.replace("OKSTR", OK) + "## 0.25.202 - 2026-12-13", 1))

OLD = "| S | - | 개 | ⬜ 열림 |"
def todo(s):
    i = s.index("| PG-135 |")
    j = s.index("\n", i)
    line = s[i:j]
    assert line.endswith(OLD), line[-60:]
    new = line[: -len(OLD)] + "| S | - | 개 | ✅ 끝 2026-12-13(35c9bac · 0.25.203 · 시험 clipcells_pg) |"
    return s[:i] + new + s[j:]
rw("docs/dev/page-editor/TODO.md", todo)

J = """
## 0.25.203 (협업 세션)

- 35c9bac(PG-135 · 페이지 칸 범위 → PowerPoint 표 서식째)를 병합, 사용자 보고 결함 53ecf72(엑셀 칸 글 줄 갈림) · 089cf64(시트 안 복사 병합 풀림 · 엑셀 이름 색)는 cherry-pick 으로 같이 실음.
- 새 시나리오 clipcells_pg_test · sheetmergeclip_ui_test · clipxls X7(nbsp 는 보통 빈칸으로 저장 - 개발 세션 확인). 기존 sheetx · sheetmerge · clipx · clippaste_ps 기대값은 바뀐 것 없음(clippaste_ps d① 은 이름만 정정).
- OKSTR
"""
rw("docs/dev/journal/2026-12-12.md", lambda s: s.rstrip("\n") + "\n" + J.replace("OKSTR", OK))
