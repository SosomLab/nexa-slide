# -*- coding: utf-8 -*-
"""실행기 하위 명령 목록 - python3 nexa.py help. AI 세션(엔진 문서를 읽지 못하는 웹 세션 포함)이 쓸 수 있는 명령을 한눈에."""
import sys

COMMANDS = [
    ("start | stop | restart | status | url", "편집기 서버 시작·중지·상태·주소"),
    ("draft_deck <덱> [--element <id>] [--slide <id>] [--range B2:D5]", "덱 사본(out/.studio/draft-<덱>.json)을 만들고 경로·줄 번호를 알려 준다 → 사본을 Edit 로 고친다(시트 문서면 --slide 탭 --range 범위)"),
    ("save_deck <덱> --from <사본> --request <요청 id> --note \"…\"", "사본을 덱으로 저장(변경 원장에 Claude 로, 백업·충돌 검사). 덱 파일을 직접 덮어쓰지 않는다"),
    ("request_status <덱> <요청 id> working|done|open [--reply \"…\" | --reply-file <파일>]", "요청의 상태·답 쓰기(요청 파일을 직접 고치지 않는다 - 서버가 있으면 서버가 쓴다)"),
    ("layout_samples [--json]", "레이아웃 21종과 필드 예시(새 슬라이드를 만들 때 구조 참고)"),
    ("slide_types [낱말]", "내용 성격에 맞는 슬라이드 유형 고르기(레이아웃·필드 구조)"),
    ("build_deck <덱> --force", "content/<덱>.json → decks/<덱>.json 빌드"),
    ("check_layout <덱>", "레이아웃 검사(겹침·넘침·최소 글자·슬라이드 밖) - ERROR 0 목표"),
    ("scale_fonts <덱> --ratio 1.2 [--role body,title] [--dry-run]", "덱 전체 글자 크기를 비율로 키우고 상자 높이·세로 배치를 다시 잡는다(바닥을 넘치면 그 장만 비율을 낮춤)"),
    ("export_pptx <덱>", "PPTX 내보내기 → out/<덱>.pptx"),
    ("export_xlsx <시트 문서>", "시트 문서(kind sheet) xlsx 내보내기 → out/<id>.xlsx"),
    ("export_docx <페이지 문서> [--out 파일]", "페이지 문서(kind page) Word 문서 내보내기 → out/<id>.docx"),
    ("import_docx <파일.docx> [--title …]", "Word 문서 → 페이지 문서(문단·글자 서식·목록·표·그림·머리말) - decks/<새 id>.json"),
    ("import_docx <파일.docx> --blocks", "Word 첨부 → 페이지 블록(JSON)만 꺼내기(문서는 만들지 않음) → out/import/<이름>/page.json - 있는 페이지 문서에 서식째 넣을 때"),
    ("sheet_import <파일.xlsx> [--title …]", "엑셀 파일 → 시트 문서(값·수식·서식·병합·틀 고정) - decks/<새 id>.json"),
    ("sheet_link <시트 문서> <탭> <범위> [--as chart]", "시트 범위 → 슬라이드 표·차트 데이터와 link(JSON) - 요소에 넣으면 원본이 바뀔 때 편집기가 따라 고친다"),
    ("sheet_calc <시트 문서> [--cell 탭!B3]", "시트 수식 계산 - 오류 셀(#DIV/0! 등)·순환 참조 찾기, 한 칸 값 보기(수식을 고친 뒤 확인)"),
    ("sheet_theme list|show <이름>|import <샘플.xlsx>… --name <이름>", "시트 테마(색·셀 스타일·표지/이력/개요/요약/목록 틀·로고) 목록·보기·샘플 엑셀에서 만들기 → assets/sheet-themes/<이름>/"),
    ("set_fonts <세트>", "글꼴 세트 고르기(인자 없이 = 목록)"),
    ("set_fonts <세트> --from <보통.ttf> [--bold <굵게.ttf>] [--family \"이름\"]", "fonts/ 에 넣어 둔 글꼴 파일(.ttf·.otf)로 글꼴 세트를 만들고 고른다(회사 서체) - nexa-slide.json 을 손으로 고치지 않는다"),
    ("set_template [<이름>] [--json]", "템플릿(디자인) 목록 보기·고르기 - 바꾼 뒤 서버 재시작(사용자에게 안내) → build_deck --force"),
    ("fetch_asset <https 주소> --to assets/…|fonts/… [--brand logo] [--preset <세트>] [--force]", "공개 웹의 그림(png·jpg·svg → assets/)·글꼴(ttf·otf → fonts/) 가져오기 - 웹 검색 허용 세션만. image src 에 https 주소를 직접 쓰지 않는다(PPTX 에서 빠진다). --brand logo 는 nexa-slide.json brand.logo 로 지정, 글꼴은 --preset <세트> 로 글꼴 세트를 만들어 고른다(굵은 파일은 --weight bold). 글꼴 주소가 zip 묶음이면 안의 .ttf·.otf 를 꺼낸다(여러 개면 --member <이름·낱말>, --preset 이면 굵은 파일도 같이)"),
    ("deck list|create <id> [--title …] [--kind sheet]|rename <id> <새 id>|retitle <id> \"제목\"|delete <id>", "덱 관리 - 추가·이름(id)·제목·삭제(휴지통 decks/.trash/). 편집기 덱 탭의 ＋·오른쪽 클릭과 같다"),
    ("import_doc <파일> [--out <폴더>]", "첨부 Word(.docx)·Excel(.xlsx/.xlsm)·PDF 의 글·제목·목록·표·시트·차트 값·그림 → out/import/<이름>/content.md·.json, images/"),
    ("import_pptx <파일.pptx> [--out <폴더>]", "첨부 PPTX 의 글·표·차트·노트 → out/import/<이름>/slides.md·.json, 그림 → images/ (Read 로 못 여는 PPTX 를 꺼낼 때)"),
    ("watch_requests --stream", "수동 세션용 요청 감시(웹 세션 중에는 거절된다)"),
    ("help", "이 목록"),
]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    print("python3 nexa.py <명령> …   (작업 공간 폴더에서, cwd 기준)")
    for cmd, desc in COMMANDS:
        print(f"  {cmd:62s} {desc}")
    print("요청 처리 규약: request_status <덱> <id> working → draft_deck → Edit 사본 → save_deck --from --request → content 반영 → request_status <덱> <id> done --reply")


if __name__ == "__main__":
    main()
