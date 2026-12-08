# 페이지 편집기 - 지금 상태

> 무인 개발 규칙 = [../autodev.md](../autodev.md) · 설계 = [design.md](design.md) · 결정 = [decisions.md](decisions.md) · 할 일 = [TODO.md](TODO.md) · 경과 = [../journal/](../journal/)
> 작업판 = `out/status/now.md`(저장소 main 트리) · 한 화면 보기 = `python studio/devstatus.py [--watch]` · 검증 = `python studio/tests/verify.py --level quick|full`

## 다음 세션 시작점

(2026-12-07 · main = 이 문서를 넣은 병합 = 0.25.171 · 운영 반영은 개발 세션 재시작 뒤) **진행 중인 작업 없음** - 브랜치 `feat/page-editor`(개발, worktree `.claude/worktrees/page-editor`) · `feat/page-collab`(협업, `.claude/worktrees/page-collab`)은 병합 뒤 main 에 맞춘다(협업 브랜치는 협업 세션이, 개발 브랜치는 개발 세션이). 12-01 저녁(0.25.104) 뒤 main 병합은 아래 "최근 main 에 들어간 것" 표(0.25.105 3ddf3e6 ~ 0.25.135 a8012d3). 12-01 저녁 판 시작점 문단(0.25.69 ~ 0.25.104 병합 목록 · 운영 재시작 시각 등)은 [journal 2026-12-04](../journal/2026-12-04.md) 끝 "STATUS 시작점에서 옮긴 것"으로 옮겼다.

- **12-07 밤 상황**(사용자 지시 23:3x "내용 정리 후 진행사항 최신화 · commit · main 병합 · push" - 개발 세션이 `feat/page-editor` 를 직접 main 에 병합. **full 검증 전 병합**이다 - 아래 '검증 상태'대로 협업 세션이 main 기준으로 이어서 검증한다. 운영 서버 재시작은 병합 뒤 개발 세션이):
  - **사람 변경 보존**(사용자 사고 = 글상자를 고친 뒤 AI 저장이 원복 - 원장 `req-mrp` 19:22:55 AI → 19:24:24 사용자 → 19:25:21 AI 가 요청 때 읽어 둔 옛 내용으로 통째 저장):
    - 4aefc50 서버 보호 `server._human_since` · `_guard_human`(origin=claude 저장에서 '그 내용이 나온 판 · 요청 시각 뒤의 사람 저장'을 원장에서 찾아 첫 저장 직전 백업을 기준본으로 3-way 병합 · 같은 곳은 사람이 이김 · 원장 `evidence.guard` · 응답 `guard` · save_deck 안내) + 원장 `after.updated` + 슬라이드 `endEdit`(편집 중 병합 저장으로 S.deck 이 바뀌어도 지금 문서의 같은 장 · id 요소에 씀).
    - 5fa4533 페이지 한글 조합 중에는 밖의 저장을 다시 읽지 않음(follower `editing`).
    - 04200d3 설계 보완 = AI 가 덱 파일을 직접 쓴 것도 같은 보호(`detect` - 합쳐 다시 쓰고 원래 내용은 `-raw` 백업 · 출처 모르는 밖의 쓰기는 그대로) · 사람이 지운 요소는 AI 가 고쳐도 되살리지 않음(`deckmerge.merge3 keep_delete`) · 기준 백업이 없으면 덮지 않고 409 `guard-no-base` · 항목 없는 편집기 저장(quiet)도 사람 저장 · 병합 기준본이 기억에 없으면 원장 백업에서(`_ledger_base` - 편집기 409 no-base 감소) · `agents/turn_prompt.md` 규칙.
    - 59feb7b `build_deck` 사람 편집 검사 확대(장 속성 · 덱 설정 · 순서 · last-build 가 없으면 원장의 편집기 저장).
    - **남은 길**(아직 안 막음 · 0.25.168 뒤): 제안 받기(prefer ours) · 슬라이드/페이지 '되돌리기'가 force · AI 의 decks 직접 쓰기 권한(`agents/permissions.json` - 결정 대기). (막은 것: 백업 50개 상한 = f803640 ·  시트 행 · 열 = 6a5a469 · 요청 전 저장 · 페이지 '밖의 것 다시 읽기' = fa5801b · d312cf9 · import_pptx --force = 5ef42dc)
  - **공통화 묶음 120~122**(PG-133 · 134): 3e21226 그림 효과 · 1b352be 페이지 표 병합 결함 2건 · e232506 그림 자르기 · 66fd69f 시트 그림 투명도 + 페이지 대체 텍스트 · 3491af2 화살표 머리 · 980d34a 표 열 너비 · 행 높이 고르게(evenSizes) · e4d54cf 페이지 표 열 옮기기 · 8cbaff2 가져오기가 공용 그림 · 도형 속성을 읽음 · 247a066 그림 '원래 크기' · 5a4e8b3 도형 바꾸기(swapShape).
  - **뺀 것**: fb79200(시트 선 · 화살표 XLSX 내보내기)은 "Excel 로 열어 확인해야 병합" 조건이 풀리지 않아 abd6463 으로 되돌린 채 병합 - 확인되면 abd6463 을 되돌려 다시 넣는다(결정 대기).
  - **검증 상태**(병합 시점): 개발 세션 = 전 파일 py_compile · node --check · check_parity(example 모두 같음) · deckmerge 21 + nexa-merge 21 · 격리 시나리오 guard 13/13(5731) · keep 13/13 · build 8/8. 협업 세션 = 4aefc50 · 5fa4533 만 cherry-pick 한 full(verify 20261207-230730) 진행 중 - guard_human_test 13/13 · guardedit_test · merge_save · race · collab_sim · ledger 단독 통과 · runall 21/76 시점 실패 1(sheetfz_test 넘침 ⑧ - 흔들림 의심 · 단독 재실행 예정). **04200d3 · 59feb7b · 묶음 120~122 는 full 을 거치지 않았다** - 협업 세션이 main 기준으로 시험 추가 · 탐침 · full 을 이어서 하고, 실패가 나오면 main 에서 고친다. CHANGELOG · TODO · decisions(DP) · collab.md · change-ledger.md 갱신도 협업 세션 몫으로 남아 있다.
  - **검증 상태**(main 기준 · 협업 세션): 4aefc50 · 5fa4533 만 먼저 돌린 full(20261207-230730)은 runall 시간 상한(3600초)에 걸려 '한 번에 통과' 아님(76 묶음 모두 한 번씩은 통과 · sheetfz 흔들림) → 상한 5400초(ffa233d) 뒤 main 9a6bc76 + fa5801b · 6a5a469 · 5ef42dc · d312cf9 + 시험(humanguard · humankeep · buildedits · impforce · guardedit · guardreq · merge_save 재시작 · pagetblmerge · nexashape · shapestyle · evenSizes · naturalSize) 한 full 20261208-034827(af72232 · 5단계 PASS · runall 82/82 · regress same 32 · 앞선 full 20261208-022541 의 sheetfz_test 넘침 ⑧ 간헐 실패는 고정 대기를 조건 대기로 바꾼 시나리오 수정 af72232 · 단독 5/5 OK 로 해결) → **main 병합** = 0.25.168 · 0.25.169.
  - **시험의 고정 대기 → 조건 대기**(같은 종류 두 번째 - 절차로 올림): 부하(다른 저장소 pytest) 아래 full 에서 고정 · 짧은 대기 단계가 흔들렸다 - 시트 sheetfz_test 넘침 ⑧(af72232) · 허브 smoke_run.py 세션 시작 창 · 승인 대기 알림(묶음 123 full 20261208-065229 · /api/agent 답이 8초를 넘김). 새 시험 · 고치는 시험은 `until`/최대 30초 조건 대기 + 실패 때 상태 JSON 을 돌려준다(고정 setTimeout 뒤 한 번 보기 금지 · 기대값은 그대로).
    - sheetfz 넘침 ⑧-1 세 번째 실패(full 20261208-103923 · 덤프 cur=A1 · edit null · act editor → ⑧-2 가 A1 을 'x' 로 덮은 연쇄로 ⑧-3 · Delete · ⑨ 도 실패). 가설(개발 세션 · 미확정): 잰 좌표와 누른 때 사이에 격자 위 띠 `#engNotice` · `#banner` 가 비동기로 떠 #gridWrap 이 밀려 클릭이 격자 밖에 떨어짐(onGridDown 에는 B1 을 눌렀는데 A1 이 남는 분기가 없다). 시험 보강: 누르기 전 elementFromPoint 가 B1 안인지 최대 5초 확인 · 아니면 클릭 없이 {miss · gridTop · eng · banner · scrollTop} 로 실패 · ⑧-2 는 선택이 B1 일 때만 키. 다음 실패 때 이 덤프로 띠 원인 여부를 가른다.

- **12-05 상황**(사용자 지시 08:0x "내용 정리 후 진행사항 최신화 · commit · main 병합 · push"):
  - **운영 반영**(개발 세션이 병합마다 재시작): 0.25.137(요청 방식 · nexa-zoom · nexa-dialog) · 0.25.138(세션 권한 등록 화면 🔑 · 요청 방식 2단계 · 위험 창 처음 초점 [취소]) · 0.25.139(찾기 통일 - 세 화면 옵션 Aa · ab · .* · 바꾸기 공용 규칙) · 0.25.140(요청 칸 단추 id 세 화면 같게 · 슬라이드 찾기 창 Esc) · 0.25.141(슬라이드 '모아 둔 요청' 막대 · 아래 막대 [취소] 확인) · 0.25.142(슬라이드 찾기 미리 채우기 · 편집 중 Ctrl+F) · 0.25.143(단축키 도움말 세 화면 F1) · 0.25.144(개체 겹침 순서 단축키 세 화면 · 페이지 화면 겹침) · 0.25.145(페이지 되돌린 뒤 개체 키) · 0.25.146(표 칸 · 글상자 되돌린 뒤 이어 치기) · 0.25.147(버려진 칸 · 글상자 편집기 정리) · 0.25.148(지운 칸 편집기 정리) · 0.25.149(Ctrl+S 공용) · 0.25.150(편집 중 Ctrl+S · Ctrl+Shift/Alt+S 저장 안 함) · 0.25.151(편집 화면 링크 Ctrl+클릭) · 0.25.152(이어진 표 조각 열 고르기) · 0.25.153(최근 쓴 색) · 0.25.154(다단 표 조각 고르기) · 0.25.155(반복 머리글 두 번 누르기) · 0.25.156(편집 화면 링크 알림) · 0.25.157(실행 취소 키 공용) · 0.25.158(옆 패널 요청 칸 스타일 공용) · 0.25.159(스타일 정리) · 0.25.160(칸 편집기 정리) · 0.25.161(여러 요소 순서 고침 · 개체 계산 공용) · 0.25.162(개체 키 판정 공용) · 0.25.163(고르기 계산 공용 · attach 격자 옵션) · 0.25.164(슬라이드 크기 조절 계산 공용) · 0.25.165(개체 조작 기준 통일 - 그림 비율 · 잠긴 요소 · 시트/페이지 격자) · 0.25.166(단축키 표 영어 · 그라데이션 · 그림 테두리 · 표 공용 계산 1단계) · 0.25.167(표 병합 결함 · 셀 복사/붙여넣기 · 그림자 값 공용).
  - bundle82(091a845 · 슬라이드 '모아 둔 요청' 막대 - 시트 · 페이지와 같게) = 탐침 통과(격리 5697 · 요소 · 영역 메모 · 탭 요청 수 · 다른 장 · 좁은 패널 · [지우기] 확인) · full 1~3회차 실패(runall 72 · 70 · 70/73 - 회차마다 다른 건 · 모두 '아직 없음 / 늦음' 계열 · 같은 PC 의 다른 저장소 pytest 부하 06:49~ · 단 1회차 05:21 은 그 전) · 3회차 뒤 smoke · e4 단독 실행은 통과 · 4회차 (07:36 · 다른 저장소 pytest 2개 계속 · 부하 중) 실패 runall 70/73(smoke 3 · editor 덱 탭 줄 ② · pageui) → 보류(코드는 main 에 넣지 않음) → 아래 bundle83 으로 병합.
  - bundle83(0.25.141) = bundle82(091a845 슬라이드 '모아 둔 요청' 막대 + a46b301 시험) + 1caa758(아래 막대 [취소] 확인 - DP-P56) + 5f50c0f · cb3d04c(덱 탭 줄 - scrollIntoView · 터치패드로 옮긴 자리도 사용자 이동) + 시험 보강(reloadrace · tplrec · page_ui 머리 사유 반환 · 덱 탭 오른쪽 클릭 자리 멈춤 대기 · run_all 시험 Chrome 누수 · SLOW 기록) · full 1회차(08:41) pageui 확대 ③ '페이지 못 읽음'(대기 없이 E.S - 시험 결함) · 2회차(09:39) common_test 덱 탭 오른쪽 클릭 no item(덱 탭 moved 판정 - 소스 결함 5f50c0f) → 보강 뒤 3회차(editor 갈래 차례로 NEXA_TEST_LANES=1) · 부하 기준(다른 저장소 pytest 없음 / CPU < 30% 5분 · 상한 2시간)을 맞춘 뒤 full 3회차(10:31 · 다른 저장소 pytest 없음 · editor 갈래 차례로) PASS - runall 73/73 · regress 30/30 같음(20261205-103153) → **main 병합**.
  - bundle84(0.25.142) = 76158c9(슬라이드 찾기 - 고른 글 미리 채우기) + 9db39ee(글 상자 · 표 칸 편집 중 Ctrl+F · H) · 탐침(격리 5697 · 실제 입력 7경우 통과 - 낱말 · 두 줄 · 81자 · 편집 시작 · 고친 글 · 표 칸 · 고른 글 없음) · full(부하 gate · editor 갈래 차례로) 5/5 PASS · runall 73/73(11:39~12:24) → **main 병합**.
  - bundle85(0.25.143) = df9a7dc(단축키 도움말 공용 nexa-keys.js) + d9399ba(도움말이 초점을 가져가지 않음 · ENGINE_UI 보강 · 페이지 Alt+클릭 문구) · 탐침 1회차(격리 5697 · 실제 입력) 결함 = 슬라이드 글 상자 · 시트 칸 편집 중 F1 → 편집 끝(초점을 창으로 옮겨 blur → endEdit) · ENGINE_UI 에 nexa-keys.js 빠짐 → d9399ba 뒤 2회차 다섯 자리(슬라이드 글 상자 · 시트 칸 · 시트 격자 · 페이지 본문 · 표 칸) 모두 통과 · full(부하 gate · editor 갈래 차례로) 5/5 PASS · runall 73/73(12:55~13:44) → **main 병합**.
  - bundle86(0.25.144) = 36661ba(겹침 순서 단축키 공용 - NexaObjects order 훅 · 페이지 objOrder 여럿 · 시트 drawOrder) + 3b10e9f(페이지 drawObjects 가 레이어마다 목록 순서로 DOM 을 다시 놓음 · 시트 drawOrder 바뀔 것 없으면 그대로) · 탐침 1회차(격리 5697 · 실제 입력) 결함 = 페이지는 목록만 바뀌고 화면 겹침은 그대로(메뉴도 같음 - 전부터) · 시트 끝 no-op 이 알림 · 실행 취소 단계를 만듦 → 3b10e9f 뒤 2회차(키 · 메뉴 · 실행 취소/다시 실행 · 글 뒤 레이어 · 여러 쪽 · 글상자 입력 중 초점 · 시트 속성 단추) 모두 통과 · full(부하 gate · editor 갈래 차례로) 5/5 PASS · runall 73/73(13:58~14:47) → **main 병합**.
  - **관찰 → 고침(0.25.145 · 7391493 / 0.25.146 · 6983a15)**: 페이지에서 Ctrl+Z 뒤 개체 키가 본문으로 가던 것 · 글상자 · 표 칸 안에서 되돌린 뒤 초점이 빠져 이어 친 글자가 버려지던 것.
  - **관찰 → 고침(0.25.146 · 0708086)**: 1.2초 안에 다른 칸 · 글상자로 옮겨 친 글이 한 실행 취소 단계로 묶이던 것 · 표를 되돌려 없앤 뒤에도 S.cell 이 남던 것(둘 다 전부터).
  - bundle87(0.25.145) = 7391493(페이지 undo · redo 뒤 고른 개체가 있고 초점이 #ed 안이면 blur - 바로 + setTimeout 0) · 탐침(격리 5697 · 실제 입력 · 7391493 과 main f644101 나란히): 고치기 전 main 은 Ctrl+Z 직후 초점 #ed → 개체 키가 본문으로(Delete 가 본문 첫 글자를 지움) · 수정판은 초점 BODY → Ctrl+] · 화살표 · Ctrl+D · Delete 모두 개체에. 본문 치기 · 개체 옮김과 섞인 되돌리기 · 찾기 칸은 main 과 같음 · full(부하 gate · editor 갈래 차례로) 5/5 PASS · runall 73/73(15:11~16:00 · 2768초) → **main 병합**.
  - bundle88(0.25.146) = 6983a15(기록에 '글을 치던 자리' {k: cell | box, id, s} 를 적고 되돌린 뒤 다시 그린 그 칸 · 글상자 편집기에 초점 · 캐럿을 돌려줌) + 0708086(실행 취소 묶음은 같은 자리에서만 · 되돌린 뒤 S.cell · 글상자 id 비움 - bundle89 를 합침) + 822f814(글상자 id 를 S.boxId 로) · 1회차 full 실패(4/5 · pageui) = 6983a15 가 글상자 id 를 본문 상자 치수 S.box 에 덮어써 글상자를 누른 뒤 넣는 개체 x · y = null → 저장 400 → 다음 이동 316초 → 1200초 상한(격리 재현: 수정판 FAIL · main 20/20) → 822f814 · 탐침(격리 5697 · 실제 입력 · 6983a15 와 main af84d4c 나란히 · 7항목): 칸 · 글상자 · 번갈아 고친 칸 · 새로 만든 표 · 글상자(만들기까지 되돌림) 모두 초점 · 캐럿 유지 · 이어 치기 됨 / main 은 Z 직후(글상자는 16ms 뒤 300ms 사이) BODY 로 빠짐 · 옮겨 치기 탐침(b89 · 6항목 · 키 간격 0.2초): 칸↔칸 · 본문→칸 · 칸→글상자 · 글상자→본문 모두 따로 되돌려짐 · 같은 자리 'abc' 는 한 번에 · 1.5초 쉬면 끊김 · 표를 없앤 뒤 S.cell null · 본문 치수 S.box 는 내내 그대로 · 칸 채우기 · Ctrl+B · 행 넣기 되돌리기 그대로 · 개체 시험 격리 20/20 · 본문 되돌리기 · 개체 키(bundle87)는 그대로 · Ctrl+Z 처리 3~10ms · 콘솔 오류 0 · full(부하 gate · editor 갈래 차례로) 5/5 PASS · runall 73/73(17:17~18:02 · 2640초) → **main 병합**.
  - bundle90(0.25.147) = 6fabddd(옛 칸 편집기는 새 표가 끼워진 뒤 옛 host 가 문서에서 빠졌으면 destroy · 글상자는 요소를 갈아 끼우거나 지울 때 destroy) · 탐침(격리 5697 · 실제 입력 · main 7e8163c 와 나란히 · document 의 selectionchange 듣개 순증을 add/remove 짝으로 셈): 칸 (a·Z)×20 · 행 넣기 ×5 · 글상자 (b·Z)×10 · 다시 ×20 = 수정판 5 → 15(새 칸 수만큼만) → 15 / main 643 · 두 쪽 60행 표 120 고정 / main 1320 · 그 뒤 칸 치기 · Ctrl+B · Enter · 글상자 되돌린 뒤 초점 · 밖 변경 poll · 칸 합치기와 되돌리기 · 글상자 복제 · 순서(destroy 안 함) · 지우기(듣개 1→0) · 되돌려 살린 뒤 편집 모두 정상 · 개체 시험 격리 20/20 · full(부하 gate · editor 갈래 차례로) 5/5 PASS · runall 73/73(18:25~19:15 · 2871초) → **main 병합**.
  - **남은 것(개발 세션 · 다음에)**: ~~지워진 칸(행 · 열 · 표 지우기)의 편집기는 cellEds 에 남는다~~(0.25.148 고침) · 표 안의 표 · 칸 나누기(대화 상자) 뒤는 이번 탐침에서 안 봄.
  - bundle91(0.25.148) = 9147baa(afterChange 끝 sweepCells - 300ms 모아 cellEds 중 host 가 문서에서 빠진 칸은 destroy(지금 cur 이면 destroy 는 건너뜀) 뒤 목록에서 뺌) · 탐침(격리 5697 · 실제 입력 · main 32578ba 와 나란히 · selectionchange 듣개 순증 vs 화면 칸 수): 3×3 행 지우기 → 열 지우기 → 칸 합치기 = 9/9 → 6/6 → 4/4 → 3/3 · 표 지우기 0/0(main 9/0) · Ctrl+Z ×3 뒤 돌아온 칸 · Z+Y 뒤 치기 · 캐럿 둔 행 지우기(오류 0) · 70행 표를 본문 Enter 로 다음 쪽으로 밀고 되올려도 듣개 140/140 고정 · 밀린 칸에 치기 · Ctrl+B · 칸 미주 · 속성 탭 칸 채우기 뒤 초점 유지 모두 정상 · full(부하 gate · editor 갈래 차례로) 5/5 PASS · runall 73/73(19:24~20:13 · 2791초) → **main 병합**.
  - bundle92(0.25.149) = 46aa9eb(NexaShell.keys({save}) - document bubble keydown · defaultPrevented · Alt · Shift 면 빠짐 · Ctrl/Cmd+S → preventDefault + save · 세 편집기가 겁니다) · 탐침(격리 5697 · 실제 키 · main 43b805f 와 나란히 · 키 직전 제목을 바꿔 키 뒤 1.5초 PUT 수 + 창 bubble defaultPrevented): 페이지 개체 고름 · 속성 탭 입력 칸 · 찾기 창 · 쪽 설정 창 / 시트 칸 편집 중(이어서 Enter 한 값도 저장) · 옆 패널 · 셀 서식 창 / 슬라이드 발표 중 = 수정판 막힘 + PUT 1 · main 안 막힘 + 0 · 본문 · 칸 · 격자 · 그림 · 슬라이드 평소 · 글 편집 중 = 둘 다 1(중복 없음) · 매크로 칸 = 매크로 적용 쪽 1 · 변경 없을 때 0 · 오류 0 · full(부하 gate · editor 갈래 차례로) 5/5 PASS · runall 73/73(20:33~21:20 · 2701초) → **main 병합**.
  - ~~**관찰(전부터 · 개발 세션 판단)**: 페이지 본문 · 슬라이드는 Shift · Alt 를 보지 않아 Ctrl+Shift+S · Ctrl+Alt+S 도 저장한다~~(0.25.150 고침 - 시트 격자도 Shift 를 보지 않았음 · 03a4747). 슬라이드 옆 패널 입력 칸의 Ctrl+S 는 0.25.150 탐침에서 봄(1번). **정정**: bundle92 의 '슬라이드 글 편집 중 Ctrl+S 1번' 은 편집 상자에 초점이 가기 전에 키를 누른 탓 - 편집이 자리 잡은 뒤에는 main 도 저장 0 · 브라우저 저장 창(편집 상자 keydown 의 stopPropagation) → 0.25.150 고침(6b9a2bb).
  - bundle93(0.25.150) = ffefded(page.js 글상자 body keydown · onKey 칸 · 본문 / studio.js onKey 의 Ctrl+S 에 `!e.shiftKey && !e.altKey`) + 6b9a2bb(studio.js findKey - 글 · 표 칸 편집 중 Ctrl+S(Shift · Alt 없음) → preventDefault → endEdit(true) → save) + 03a4747(sheet.js 격자 onKey `lk === "s" && !e.shiftKey`) · 탐침(격리 5697 · 실제 키 · main 50d9b20 과 나란히 · 키 직전 제목을 바꿔 키 뒤 1.5초 PUT 수 + defaultPrevented - 슬라이드 편집 중은 편집 상자에 단 듣개로): Ctrl+Shift+S · Ctrl+Alt+S = 페이지 본문 · 선택 있는 본문 · 표 칸 · 글상자 / 시트 격자 / 슬라이드 평소 · 글 편집 중 모두 dp false · PUT 0 · 글 · 칸 값 그대로(main 은 페이지 · 슬라이드 · 시트 Ctrl+Shift+S 저장) · 슬라이드 글 상자(서식 있는 글) · 표 칸 · 글머리 편집 0.8초 뒤 글자 + Ctrl+S = dp true · PUT 1 · 서버 덱에 친 글 · 편집 끝 · 개체 골라진 채(main 은 PUT 0 · 편집 계속) · 안 고치고 Ctrl+S = 오류 0 · Ctrl+S 회귀 = bundle92 표 그대로 · 슬라이드 옆 패널 입력 칸(bundle92 에서 못 봄) = 둘 다 1번 · full(부하 gate · editor 갈래 차례로) 1차 72/73(PG-122 ② 새 문서 창 간헐 - 위 줄) · 2차 PASS(73/73 · regress 30 same · 기준 50d9b20) → **main 병합**.
  - **PG-122 ② 재발(1차 full)**: 2026-12-05 23:30 full 의 pageui 에서 새 문서 창 "슬라이드 - 템플릿 칸 …" 이 [[],null,null](창의 덱 칸 · 가져오기 단추가 안 그려짐 · 로그 out/verify/20261205-233047) - 이 묶음 변경과 무관한 곳 · 같은 소스 격리 3회 통과 · pageui 는 23:56~00:16 쯤 돌아 개발 세션 재시작(00:2x)과 안 겹침 · 기대값 그대로 full 2차 → 통과. 통과 기준은 한 번에 73/73 이나 **이번 묶음만 사용자 결정(2026-12-06 00:4x '2차 통과하면 병합')으로 2차 통과로 병합**(재시도 규칙을 일반으로 들인 것 아님).
  - **관찰(개발 세션 판단)**: 슬라이드 표의 colW 가 비율([1,1])인 덱은 칸 편집 중 Ctrl+S 에 PUT 이 2번 - 첫 PUT 은 colW 그대로, 약 0.75초 뒤 너비를 재 mm 값으로 한 번 더(두 본문 차이 = colW · updated 뿐 · 중복 저장 아님). Esc 로 끝내면 정규화가 먼저 끝나 1번. mm colW 덱은 1번(시험 덱 pgsave).
  - bundle96(0.25.151) = dcd3600(studio.js onDown - Ctrl/Cmd(Shift · Alt 없음 · pick 모드 · 손잡이 아님)로 #stage [data-link] 를 누르면 followEdit: #번호 · #id → goSlide · http(s) · mailto → window.open · 그 밖 = 알림 / data-link '[object Object]'(시트 연결)는 링크 아님 - 발표 followLink 도 / HELP '링크' 줄) · 탐침(격리 5697 · 실제 Ctrl+클릭 · main 642f4e7 과 나란히 · window.open 가로채기): 운영 덱처럼 머리 오른쪽 위 작은 글 링크 3개 한 줄(#3 · #s07 · https) · 요소 링크 · 글머리 · 표 칸 글 링크 = 이동(레일 강조 · 썸네일 보임) · 새 탭 / #999 · javascript: = 알림만 / 링크 없는 요소 Ctrl+클릭 · 링크 요소 Shift+클릭 · 고른 표의 링크 없는 칸 Ctrl+클릭 = 전처럼 / 글 편집 중 = 이동 없음 · 편집 유지 / 시트 연결 표 = 선택 · 발표에서 새 탭 없음(main 은 '[object Object]' 탭) / 발표 링크 회귀 없음 · i18n_check · i18n_scan rc 0.
  - bundle97(0.25.152) = bc1fad8(page.js bindTableEdges edgeAt - 열 구역 = 조각마다의 위 가장자리(pg-gaprow 다음 행 top · 위 14px ~ 아래 3px) / 표 contextmenu - pg-headrep 칸은 b.rows[_hk].cells[cellIndex] 의 메뉴) · 탐침(1단 · 머리글 행 있는 70행 표 3쪽 · 머리글 없는 표 · 머리글 칸 합친 표 · 2단 구역 표 · main 과 나란히): 둘째 · 셋째 조각 위 -13 · -5 · +1px = 커서 ↓ · 그 열 71칸(사본 제외) · 끌기 · Shift+클릭(다른 조각까지) · 모서리 = 표 전체 · 머리글 없는 표 = 열 70칸(main 은 모두 안 됨) / 첫 조각 열 · 행 · 이어진 조각 행 회귀 없음 / 빈 행(높이 226~237px) 한가운데 · 맨 위 +1 · 앞 조각 마지막 행 아래 선 -2 · 조각 위 -15 = 열 구역 아님 / 이어진 조각에서 열 지우기 · 넣기 · 너비 끌기 · 칸 합치기 → 표 전체 반영 · Ctrl+Z / 머리글 사본 칸 오른쪽 클릭 = 원래 칸 메뉴(열 넣기 = 원래 C 오른쪽 · '머리글 행' 끄기 → 사본 0 → Ctrl+Z) · 머리글 칸 합친 표의 cellIndex 대응 맞음.
  - bundle95(0.25.153) = cf841bb + 4e2d268(최근 줄 클래스를 .nx-recent 로 - 표준 색 견본을 세는 .nx-pal 에 안 걸리게 · 모양은 css 로 같게) · cf841bb(nexa-color.js 최근 쓴 색 - localStorage nexa-recent-colors 8개 · 표준 색 다음 .nx-pal.nx-recent · opts.recent · opts.z / page.js 표 칸 선 색 입력 → 공용 색 창 / sheet.js 셀 서식 창 글자색 · 채우기 → 공용 색 창 z 120 · 닫을 때 색 창도) · 탐침(실제 클릭 · 색 값 입력만 JS): 페이지 직접 #123456 → 최근 · 다시 열면 줄 · 표준 색은 안 남음 · 시트 · 슬라이드에서도 같은 줄 · 9개째에 가장 오래된 것 빠짐 · 최근 색 누름 = 직접 고른 것과 같은 결과(시트 대문자 hex) / 페이지 선 색 → 공용 창 · [선 적용 바깥] → 4변 #123456 / 시트 서식 창 - 색 창이 대화 상자 위 · 지정 켬 · 끔 · 확인 → fill 대문자 · Esc = 색 창만 · 색 창 띄운 채 취소 = 둘 다 닫힘(main 은 공용 창 안 뜸).
  - bundle98(0.25.154) = 3fdb2c8(page.js bindTableEdges - fragsOf(tb) 조각 상자(빈 행에서 끊고 pg-colfirst 에서 새 조각) · 조각마다 왼쪽 22px = 행 · 위 14~3px = 열 · 모서리 = 표 전체 · 다단 표는 표 상자로 미리 거르지 않음 - bc1fad8 의 tops 를 바꿈) + df1f160(rowAt 에 x - 그 행의 가로 범위에 드는 행 먼저) · 탐침(2단 구역 · 머리글 있는 50행 C · 머리글 없는 D · 다음 쪽까지 이어지는 160행 E · main 과 나란히): 둘째 단 조각 위 = 열(51 · 사본 제외) · 모서리 = 표 전체 · 둘째 단 끌기 A→C · 첫 단 A → 둘째 단 C Shift · 머리글 없는 표 · 다음 쪽 조각 = 모두 됨(main 은 둘째 단에서 안 됨) / **결함 1건 잡고 고침**: 3fdb2c8 에서 둘째 단 조각 왼쪽 행 고르기가 같은 높이의 첫 단 행을 고름(누른 행 29 → a 2 · 32 → a 5 - rowAt 이 y 만 봄) → df1f160 뒤 a 29 · 32 · 둘째 단 끌기 29~32 · 첫 단 · 1단 행 · 끌기 회귀 없음 / bundle97 탐침 a~h 전부 회귀 없음(빈 행 · 앞 조각 마지막 행 아래 선은 구역 아님) / mousemove 평균 0.27ms(1단 70행 위 · 표 6개 · tr 495) · 0.21ms(2단 위).
  - 네 묶음 full(부하 gate · editor 갈래 차례로) 20261206-031551 PASS - pycompile · nodecheck · parity PASS · runall 73/73 · regress same 30/30(기준 642f4e7) · 한 번에 통과 → **main 병합**.
  - **관찰(개발 세션 판단)**: ① ~~2단 구역의 표 - 둘째 단으로 옮긴 조각의 위 열 · 왼쪽 행 고르기는 안 됨~~(0.25.154 고침 · bundle98). ② ~~새 HELP 줄 '<kbd>Ctrl</kbd>+클릭 = 링크로 이동 …' 은 en.js 에 없음~~(0.25.155 에 넣음 · bundle99). ③ 첫 full(20261206-020608 · 세 묶음) runall 71/73 FAIL → 병합 안 함: editor textcolor '글자색 ⑤'(hlStd 17) · '공용 색 창 ⑩' · pageui '옆 패널 ⑩-4' = 최근 줄이 `.nx-pal:not(.pal)` 에 걸림(4e2d268 로 고침 · 시험 기대값 그대로) / pageui '처음 탭 = 요청' 등 3건 = 협업 세션 새 시험 recent_color_steps 가 속성 탭을 눌러 pageSideTab 이 기억되어 같은 시나리오 뒤 화면이 속성 탭으로 시작(시험 끝에 [요청] 탭으로 되돌려 고침). 시나리오마다 Chrome 프로필이 새것이라 실행 사이에는 남지 않는다.
  - bundle99(0.25.155) = 63ebca2(page.js tableEl dblclick - tr.pg-headrep 칸이면 b.rows[_hk].cells[cellIndex] 로 focusCellById · scrollIntoView(center) · 알림) · 탐침(격리 5697 · 실제 두 번 누르기 · main 89ba676 과 나란히): a 1단 110행 표(사본 3) 둘째 · 셋째 쪽 사본 → Th1 · Th2 초점 · 캐럿 · 화면 안 · 알림 · 'Z' → 원래 칸과 사본 3곳 'Z머리B' · Ctrl+Z 되돌림 / b 머리글 합친 표(AB · C) → PhC · PhAB / c 2단 구역 옆 단 사본 → Ch1 / d 사본 한 번 누르기 = 반응 없음 · 본문 칸 두 번 = 낱말 'T5' 고르기(main 과 같음) / e 머리글 2행 표(사본 _hk 0,1 되풀이) 둘째 머리글 사본 → Hg0 / f 두 번 누른 뒤 원래 머리글 칸 끌기 = 칸 범위 3 · 사본 행 경계 끌기 = 열 너비 바뀜(bindColDrag) · Ctrl+Z 되돌림 - 모두 main 과 같음 · 콘솔 오류 없음(main 은 두 번 눌러도 반응 없음) · en.js(개발 세션 SEM 승인) '링크' 줄 두 조각 '+클릭 = 링크로 이동(다른 장 · 웹 주소) · 링크가 걸린 요소를 선택에 더하려면' · '+클릭' - 겹치는 키 없음 · i18n_check rc 0 · i18n_scan 에서 두 조각 빠짐.
  - full 20261206-041910 PASS - pycompile · nodecheck · parity PASS · runall 73/73 · regress same 30/30(기준 89ba676) · 한 번에 통과 → **main 병합**.
  - **관찰**: 새 알림 '반복된 머리글 행입니다 - 원래 머리글 칸으로 옮겼습니다(…)' 는 en.js 에 없음 - page.html 은 i18n 을 싣지 않으므로 넣지 않아도 된다(개발 세션 답).
  - bundle100(0.25.156) = e0f25df(studio.js keydown/keyup capture - body.lnk = Ctrl/Cmd && !S.editing · window blur 에 뗌 · #stage mouseover 에서 [data-link] 에 title(이미 있으면 그대로 · [object Object] 제외) / index.html `body.lnk #stage [data-link] { cursor: pointer }`) · 탐침(격리 5697 · 실제 키 · 마우스 · main 36363bf 와 나란히): a Ctrl 누름 → 요소 링크 · 글 속 링크 조각 pointer · 링크 없는 요소 auto · 뗌 → auto / b 창 blur(합성) · Ctrl+S · Ctrl+Z 뒤 Ctrl 뗌 → 남지 않음 / c 글 편집 중 → 안 붙음 / d title - 요소 링크 · 글 조각 · 표 칸 링크 · 시트 연결 표 없음 · 미리 있던 title 그대로 · 속성 칸에서 링크 #3 → #4 = title #4 · 링크 지움 = title 없음(요소를 다시 그림) · 저장된 덱 JSON 에 없음 / e #stage 는 #present 안에 없음(#presentStage 따로) - 발표 중 Ctrl 에 body.lnk 는 붙지만 CSS 가 #stage 한정이라 발표 링크 커서 = main 과 같음 / f 장 이동 · 덱 바꿈 뒤 #stage 같은 요소 · 새 덱 링크에도 title / g 영어 화면에서 title 이 한국어로 남음 → en.js patterns 2개(개발 세션 SEM 승인 - 이 묶음 한정) 'Ctrl+click = go to slide $1' · 'Ctrl+click = open $1' - i18n_check rc 0 · i18n_scan 은 머무를 때 생기는 title 을 원래 잡지 않음 · 콘솔 오류 없음.
  - full 20261206-052014 PASS - pycompile · nodecheck · parity PASS · runall 73/73 · regress same 30/30(기준 36363bf) · 한 번에 통과 → **main 병합**.
  - bundle101(0.25.157) = 6ddacac(nexa-shell.js keys({save, undo, redo, busy}) - Ctrl+Z / Ctrl+Y · Ctrl+Shift+Z · defaultPrevented · Alt · 조합 중 · input/textarea/select/contenteditable/.dlg/.nd-box 안 · busy() 면 빠짐 / 페이지 document 처리기 → 공용 · 슬라이드 onKey Z/Y 두 줄 → 공용(busy = 글 편집 · 발표 · 추가 창 · 도움말) · 시트 격자 밖도 공용(실행 뒤 focusGrid · busy = 칸 편집)) · 탐침(격리 5697 · 실제 키 · main ece586f 와 나란히 · 실행 취소 스택 S.undo/S.redo 길이): a 슬라이드 → 세 번(u3) 뒤 Ctrl+Z · Y · Shift+Z 한 번씩 / b 글 편집 중 · 속성 입력 칸 · 발표 · 추가 패널 · 단축키 도움말 · 찾기 · 명령 창 = 문서 그대로 / c 표 칸 편집 · 노트 = main 과 같음 / d 시트 격자 한 번씩 · 칸 편집 · 이름 상자 · 서식 창 = 문서 그대로 / e 옆 패널 탭 · 도구 단추 초점에서 실행 취소 · 다시 실행 · 초점 #editor(main 은 안 됨 - 의도) / f 페이지 본문 · 표 칸 · 글상자 · 개체 고름 · 패널 초점 = main 과 같음 / g Ctrl+S · Ctrl+Shift+S = main 과 같음 · **바뀐 것**: 슬라이드 Ctrl+Alt+Z 가 main 에서는 실행 취소(옛 onKey 가 Alt 를 안 봄) → 아무 일 없음(개발 세션 기대값대로).
  - full verify 20261206-064615 · pycompile · nodecheck · parity PASS · runall 73/73 PASS(3312초) · regress same 30/30(기준 ece586f) → **main 병합**.
  - bundle102(0.25.158) = 4dbd6f1(nexa-side.css 에 #sideSplit · hover · body.noside #side · #side .compose/.tgt/.row/.hint · #reqText · #reqFilter · #reqList · .req cursor/hover · #reqHint .warn - page.html · sheet.html 의 같은 규칙 지움 · 페이지 #reqText 의 font: inherit 는 빠졌지만 계산 글꼴은 같음 · 시트 .tgt b(고정폭) · .req.cur · 페이지 .tgt b 는 각 화면에 남김) · 탐침(격리 5697 · 실제 마우스 · main 4194199 와 나란히 · 시트 · 페이지 각각): a 요청 탭 계산 값(선택자 17개 × 속성 39개 · 상자) / b 손잡이 hover 배경 · 커서 · 왼쪽으로 80 끌기(392 → 472) · 끈 뒤 hover 풀림 · ▤ 숨김/다시 / c 요청 카드 hover 테두리 · 시트 카드 누름 .cur 외곽선 2px 파랑 · 요청 칸 초점 · 글 넣음 / d 탭 4개(속성 · 요청 · 기록 · 변경) 누름 - 탭 크기 107×30 · 알약 · 패널 상자 → **fix 와 main 출력이 바이트까지 같음** · 콘솔 오류 없음.
  - 1차 full(verify 20261206-075900) = runall 72/73 FAIL - smoke_run.py:82 허브 서버 작업 카드 'landed false 면 전과 같음'(고정 6.5초 안에 다시 그려지지 않아 앞 단계 'main 에 반영됨' 이 남음) · 원인 = 허브 주기 갱신 live() 5초가 앞 차례가 안 끝나면(liveBusy) 건너뛰어 부하 때 10초까지 밀림(loadEngine 은 매번 다시 그림 - 제품 결함 아님 · smoke 단독은 통과) → 병합 보류 · 사용자 결정 = 시험을 고친 뒤 full 이 한 번에 통과하면 병합 → smoke_run.py:82 고정 6.5초 → 같은 기대값을 250ms 마다 보며 상한 30초(넘으면 FAIL) · smoke 단독 3회 통과(70초씩).
  - 2차 full verify 20261206-094449 · pycompile · nodecheck · parity PASS · runall 73/73 PASS(3020초) · regress same 30/30(기준 4194199) → **main 병합**.
  - 시험 고침(판 번호 없음 · 사용자 지시) = smoke_run.py:81 엔진 카드 landed true 흉내 단계의 고정 6.5초 → 82 단계와 같은 방식(같은 기대값을 250ms 마다 · 상한 30초 · 넘으면 FAIL · JSON 에 waited) · smoke 단독 3회 통과(67 · 65 · 65초) · 같은 파일에 남은 주기 갱신 고정 대기(고치지 않음 · 목록만): 80 '주기 갱신: 서버 작업 카드에 승인 대기 반영' 5.5초(허브 live() 5초) · 79 '승인 대기 알림: 메뉴 배지 · 탭 제목 · 토스트' 1.5초(menu.js notice - 처음 1.5초 뒤 · 그 뒤 10초마다).
  - full verify 20261206-111102 · pycompile · nodecheck · parity PASS · runall 73/73 PASS(3096초) · regress same 30/30(기준 afec9be) → **main 병합**.
  - smoke 고침(판 번호 없음 · 사용자 지시) = 80 '주기 갱신: 서버 작업 카드에 승인 대기 반영' 고정 5.5초 → 250ms 마다 · 상한 30초(단독 3회 통과) · 80 고침 full(verify 20261206-134109)이 smoke 첫 화면 앞 5단계 실패(첫 그리기가 고정 2.5초 안에 안 끝남 - 최근 목록은 GET /api/home 한 번 뒤 그림 · 부하 때 늦은 응답 · 제품 결함 아님)로 병합 보류 → 첫 단계 '최근 작업 항목 있음'도 #recent .ritem 이 생길 때까지(상한 30초) · 단독 3회 통과 → 묶음과 한 번의 full.
  - 묶음 bundle103~109(0.25.159 · 0.25.160 · 0.25.161) = 8215b80 까지(c36975a .hint · #sessDlg .row → nexa-shell.css / a03c10c 슬라이드 아래 탭 · #chartDlg 선택자 묶음 / 3ac4189 sweepCells 를 onMerged · restore · reloadExternal · 내 것 버리기 뒤에도 · 편집 중 편집기는 표에 남김 / 6a809b6 NexaObjects.bounds · align · distribute / 20ca704 zorder 끝에 막힌 여러 요소 그대로 / 1abc747 NexaObjects.reorder(페이지 · 시트 · 슬라이드) / 8215b80 NexaObjects.moveBy(attach.calc · 슬라이드 onMove)) · 탐침(격리 5697 · 실제 마우스 · 키 · main 46f877f 와 나란히): 스타일 = 세 화면 .hint 전부 · 세션 창 줄 · 아래 탭 보통/최대화 · 차트 창 → fix = main 바이트 같음 / 칸 편집기 = 밖에서 행 지움 · 기록 되돌리기 뒤 듣개 = 남은 칸 2(main 4 - 의도) · 칸 나누기/합치기 되풀이 양쪽 칸 수 · 칸 편집 중 밖의 변경 = 오류 없음 · 초점 유지 · 이어 친 글 저장 / 정렬 = 요소 하나 6종 · 5개(잠김 · 선 포함) 6종 · 분배 · 같은 크기 + 실행 취소 → main 과 같음 / 순서 = 14경우 중 다른 곳은 맨 아래 둘 Ctrl+[ 뿐(main BACD · fix ABCD = 고친 결함) · 페이지 · 시트 order_steps 양쪽 통과 / 끌기 = 슬라이드(그냥 · Shift · Ctrl · 안내선 · 선 · 여럿) · 페이지 개체 · 시트 그림 놓은 좌표 main 과 같음 · 못 본 것: 슬라이드 격자 8px 끌기 · PPTX 내보내기(저장된 덱 순서 = 화면까지).
  - full (verify 20261206-163824 · 050af3f + 시험 · runall 73/73 · regress same 30 · 한 번에 통과) → **main 병합**.
  - **bundle110(개체 키 판정 공용 · 241deed · 아직 main 에 안 들어감)**: 탐침(격리 5697 · main 87eba27 과 나란히 787줄 - 다른 곳은 슬라이드 자판 배열 경우뿐 = 의도) · 시험(nexa_objects_check keyCmd 7사례 · page_ui_test 자판 배열 2단계) 통과 → full 1차(20261206-182157) runall 71/73(editor sheetlink '시트에서 표 넣기' 고정 400 · 500ms · pageui page_scn 1200초 넘김 - 마지막 쪽에서 전체가 상한을 살짝 넘김 · 두 묶음 단독 재실행 통과 = 재현 안 됨) → 사용자 결정 12-06: "시험 고친 뒤 full · 한 번에 통과 시 병합" → 시험 고침(sheetlink 고정 대기 5곳 → 조건까지 · page_scn → page_scn_a/b 로 나눔(pgimgrun 앞 · 쪽 · 단계 · 기대값 · 상한 그대로) + 쪽별 시각 TIME 줄 · 시간 초과 때 서버 로그 끝 20줄 · 콘솔 오류) → full 2차(20261206-212716) 72/73(새 문서 창 시험 도우미 ND_J 의 고정 500ms - 종류를 처음 고를 때 목록을 서버에서 받은 뒤 그림) → ND_J 고침(칸이 그려질 때까지 · 상한 30초 · 기대값 그대로) · pageui 단독 1437초 통과(a 45쪽 624초 · b 46쪽 610초) → full 3차(20261206-234356) = runall TIMEOUT 3664초(상한 3600 · 73묶음 중 49개에서 잘림) · pageui '새 문서 ⑦ Excel 가져오기' timeout({"r":"timeout","t0":5} - t0 = 원본 탭 수) · 고친 시험 셋(sheetlink · page_scn_a/b · ND_J)은 통과 · regress same 30 - 관문이 ②(CPU < 30% 5분)로 열려 다른 저장소 pytest 2개와 처음부터 끝까지 같이 돎 → 병합 안 함 · full 보류 → 사용자 명시 지시로 4차 full → 아래. 조사(읽기만): ⑦ 은 앞의 내보내기(export_xlsx 하위 프로세스 상한 120초) 실패 → url 없는 채 가져오기로 올림 → 서버 거절 → 창이 오류를 띄운 채 120초 대기로 추정(실패 덤프에 오류 글이 없어 확인 못 함) · 진단 보강을 미커밋으로 넣음(page_ui_test newdoc ⑥⑦ - exportOf 가 응답 요약 ok · status · url · 오류 글 · ms 를 돌려줌 · url 이 없으면 가져오기로 넘기지 않고 바로 {"r":"export-failed"} · 실패 덤프에 ex · ndErr · ms · 판정 · 기대값 · 상한 그대로 · 문법 확인만 · 실행 안 함). 작업 트리 = page-collab 8fbdbb3 + 시험 5파일 미커밋(nexa_objects_check.js · page_ui_test.py · run_all.py · smoke.js · scenarios/sheetlink_test.json).
  - bundle111(0.25.163) = f994ff9(9d03883 NexaObjects.pick · marquee · marqueePick - 공용 attach 누름 · 슬라이드 toggleSel · 고무줄 / 1ddddc8 attach o.place · o.snapTol 옵션) · 탐침(격리 5697 · main 207acae 과 나란히 117줄 모두 같음): 세 화면 누름 · Shift/Ctrl 더하기 · 빼기 · 여럿 중 하나 누름(그것만) · 같은 것 다시 누름 · 손잡이 위 Shift(고름 · 크기 그대로) / 슬라이드 고무줄(그냥 · Shift 더하기 · 걸친 것 제외 · 잠긴 요소 포함 · 빈 곳 누르고 놓기 = 풀림 · Shift 빈 곳 = 그대로 · 선 · 토스트 개수) / 세 화면 끌기(그냥 · 안내선 근처 · 여럿 · 실행 취소 수) · 한계: 끌기 탐침 순서상 Shift · Ctrl 끌기는 두 트리 모두 움직이지 않아 좌표 비교는 못 함.
  - 요청 뒤 고정 대기 36곳(사용자 승인 방식 - 개발 세션 전달) = 고침 23(common_test 20: 슬라이드 · 시트 · 페이지 요청 방식 ①② · 모아 둔 것 보내기 전 막대 · [지우기] 뒤 · 대상 표시 ① · 장 이동 · 막대 [취소] ③④⑥ / page_ui_test 3: 글자처럼 ⑥-2 · ⑥-3 저장 뒤 '저장됨' · 옆 패널 ⑩ 그림 넣은 뒤 그림 상자) · 그대로 13(안 일어남 확인 4 - [취소] Enter 뒤 그대로 2개(세 화면 · 슬라이드는 막대 [취소] ⑤ 도) · 클릭 준비 2 - cdpJs 탭 연 뒤 · '내 편집 그대로' 3 - 이미 until 뒤 · 초점 · 치던 글 그대로 + 판정 뒤 칸 비우기 2 · page_ui ⑩-15 put 뒤 350ms - 서버 요청 아님 · 기다릴 값이 값마다 다름 · opsave 2초 - 다시 저장 안 함 · 작업 수 1~2) - 방식: 고정 대기는 최소 대기로 남기고 그 뒤 판정부를 250ms 마다 · 상한 30초로 되풀이(첫 판정 시각 = 전과 같음 · 판정부에 클릭이 있으면 그 앞 조건만).
  - full (verify 20261207-033323 · f994ff9 + 시험 · 관문 ① 다른 저장소 pytest 없음 · 대기 2초 · runall 73/73 3067초 · page_scn_a 597.1초 · page_scn_b 601.7초 · regress same 30 · 한 번에 통과) → **main 병합**.
  - **PG-112 진행**(개체 계산 공용 · nexa-objects.js): ① reorder ✅ · ② align/distribute ✅ · moveBy ✅(0.25.161) · ③ keyCmd ✅(0.25.162) · ⑥ 고르기 계산 ✅(0.25.163) · ⑤ attach 옵션 ✅(0.25.163) · ④ 크기 계산 ✅(슬라이드 resizeEdges 0.25.164 · 그림 비율 = 더 많이 끈 쪽 · 시트/페이지 끈 변 격자 snapEdges 0.25.165) · ⑦ 선택 상태 동기화 · ⑧ attach 배선 · ⑨ 옛 코드 삭제 ⬜.
  - **12-06 full 14번 요약**(gate.log · verify summary): 통과 8(runall 2924 ~ 3312초) · 간헐 실패 5(시험 고정 대기) · 시간 초과 1(bundle110 3차) - 오후 runall 3224 ~ 3436초로 상한 3600초까지 여유 160 ~ 380초 · 다른 저장소 pytest 가 12:04 뒤 길게 떠 관문 대기 13 ~ 94분.
  - bundle110(0.25.162) = 8fbdbb3(241deed NexaObjects.keyCmd · attach.onKey 가 씀 · 슬라이드 Ctrl+]/[ 한 줄) · 탐침(격리 5697 · 실제 키 · main 87eba27 과 나란히 787줄): 페이지 obj2_steps · order_steps(페이지 · 시트) 양쪽 OK / 키 14종 × 슬라이드 6경우 · 페이지 · 시트 각 3경우 → 다른 곳은 슬라이드 자판 배열 경우뿐(key '*' · 'ü' + code Bracket* → fix 순서 바뀜 · main 그대로 = 의도) · Ctrl+← 1px · Shift+↓ 8px · 실행 취소 수 같음 / 입력 칸(docTitle · nameBox) · 편집 중(페이지 본문 · 시트 칸) 키 → 양쪽 개체 그대로 · 양쪽 같은 옛 동작: 이미 맨 위인 선에 Ctrl+] = 순서 그대로인데 실행 취소 +1 · 슬라이드 Alt+화살표도 1px · 못 본 것: 시트 그림 고른 채 칸 편집에 들어갈 때 고름 상태(덤프 선택자 틀림).
  - 1차 full(verify 20261206-182157) runall 71/73 - editor sheetlink '시트에서 표 넣기'(고정 400 · 500ms 안에 표가 안 붙음) · pageui page_scn 1200초 넘김(마지막 쪽 newdoc_on 에서 - 전체가 상한을 살짝 넘김) → 병합 보류 · fix 로 두 묶음만 다시 = 둘 다 통과(재현 안 됨) → 사용자 결정: 시험 두 곳 고친 뒤 full 한 번 = sheetlink 고정 대기 5곳 → 조건까지(250ms · 상한 30초 · waited 기록 · 단독 3회 통과) / page_scn → page_scn_a · page_scn_b(pgimgrun 앞에서 나눔 · 쪽 · 단계 · 순서 · 기대값 · 상한 그대로 · 저장소 넘김 짝은 같은 쪽) · scenario() 가 쪽마다 걸린 초를 TIME 줄로 · 시간 초과면 서버 로그 끝 20줄(Server 로그 → tmpfiles 파일) · smoke TIMEOUT 줄에 콘솔 오류 · run_all 이 TIME 줄을 runall 기록에(묶음 수 73 그대로) · 단독: 1차 자리 pgside = a 243.9초 · b 987.9초(쏠림) → pgimgrun = a 45쪽 597.4초 · b 46쪽 611.3초 · 2차 full(verify 20261206-212716) runall 72/73 - pageui 새 문서 창 '슬라이드 - 템플릿 칸' [[],null,null](시험 도우미 ND_J 의 kind() 고정 500ms - 종류를 처음 고를 때 목록을 서버에서 받은 뒤 그림) → 병합 보류 → ND_J 고침(openNew = 창 · 종류 칩 · 처음 칸까지 / kind(k) = 그 종류의 칸 · 가져오기 단추 accept 까지 · 250ms · 상한 30초 · 기대값 그대로) · pageui 단독 1437초 통과(a 624.4 · b 609.8초) · 3차 full(verify 20261206-234356) runall TIMEOUT 3664초(상한 3600 · 49/73 · 관문 ② CPU 조건으로 열려 다른 저장소 pytest 2개와 같이 돎) · pageui '새 문서 ⑦ Excel 가져오기' timeout · 고친 셋 통과 → 병합 안 함 · full 보류 → 진단 보강(newdoc ⑥⑦ - 내보내기 응답 요약 ex · url 없으면 바로 export-failed · 덤프에 ex · ndErr · ms · 판정 · 상한 그대로) → 사용자 명시 지시 12-07 '바로 full 진행'(관문 기준 그대로) → 4차 full.
  - full (verify 20261207-015723 · 75b2e86 + 시험 · 관문 ① 다른 저장소 pytest 없음 · 대기 1초 · runall 73/73 3204초 · page_scn_a 605.2초 · page_scn_b 606.9초 · regress same 30 · 한 번에 통과) → **main 병합**.
  - 시험 안정화 2차(판 번호 없음 · 사용자 '아침 8시까지 계속 진행' · 개발 세션 지시) - 클릭 뒤 판정 직전 고정 대기(≥200ms) 421곳(page_ui 78 · common 76 · slidedrag 50 · smoke 30 · textcolor 25 · 그 밖) 중 키워드로 고른 (가) 후보 62곳을 읽어 실제 (가)(클릭이 서버 요청을 부르고 그 결과를 판정) 18곳 → 고침 7(smoke [세션 시작] 창 · 시작 요청 배지 / image Ctrl+V 그림 올림 · reqhist [보류] · [더보기] · sheetreq [더보기](판정부에 클릭 → 앞 조건만) · ux2 다른 덱에서 가져오기 - bundle111 B 와 같은 방식: 고정 대기는 최소 대기 · 판정부 250ms · 상한 30초 · 기대값 그대로) · 그대로 11(엔진 안내 저장 실패 3 · sheetstructstale (iii) = 안 일어남 확인 / common 내보내기 6 = 이미 until 뒤 · 판정부 부수 효과 / reqhist Esc = 판정 뒤 클릭) · 나머지 후보는 (나) 타이머 · (다) 그리기 한 박자(손대지 않음) · 단독 (image 7.0 · reqhist 6.8 · sheetreq 14.0 · ux2 6.1초 · smoke 전부 통과 약 60초) · full (verify 20261207-044441 · 8cf53f8 + 시험 · 관문 ① 대기 726초 · runall 73/73 2843초 · regress same 30 · 한 번에 통과) → main 병합.
  - bundle112(0.25.164) = 5046603(NexaObjects.resizeEdges - 슬라이드 onMove 크기 조절 12줄 → 한 호출 · 개발 세션 대조 무작위 198,344건 같음) · 코드 대조: 그림 모서리(keep = !Shift · 너비 기준) · 도형 Shift · 돌린 요소 keep 분기 · min 4 · 반올림이 옛 줄과 같음 · 탐침(격리 5697 · main 8b33f47 과 나란히 315줄 같음 - 차이는 탐침 덱의 없는 그림 404 줄 시각 값뿐): 도형 · 글 · 그림 · 돌린 요소(30°) · 묶음(자식 비율) × 손잡이 se · nw · e · n · ne · sw × 그냥 · Shift · Ctrl → 실행 취소 · 시험: nexa_objects_check resizeEdges 5사례(격자 변 · 그림 너비 기준 · 도형 Shift = resize keep · 돌린 요소 = resizeRot 반올림 · 격자 안 씀 · 최소 4 / 기본 1) 56/56 · slidedrag 단독 OK 101.7초 · full (verify 20261207-054404 · da9e696 + 시험 · 관문 ① 대기 1초 · runall 73/73 2799초 · regress same 30 · 한 번에 통과) → **main 병합**.
  - bundle113(0.25.165) = c961a07(개체 조작 기준 통일 - 사용자 결정 2026-12-07: ① 그림 모서리 비율 = 더 많이 끈 쪽 ② 잠긴 요소는 복제 · 순서에서 뺌 ③ 시트 · 페이지 떠 있는 개체 격자 · resizeEdges by 옵션 없앰 · 새 snapEdges) + 3167e14(시험 기대값) · 탐침 3차(격리 5697 · main 과 나란히 - b113 · b113b · b113c): 슬라이드 그림 se (+10,+60) → 350×197(옛 179×101) · 잠긴 C 포함 Ctrl+D 2개(옛 3) · Ctrl+] / 맨 앞 / 메뉴에서 C 제자리 · 잠긴 C 하나면 아무것도 안 함(실행 취소 기록 0) · Delete 그대로 / 시트 r1 · 그림 p1 끈 변 8px(392 · 400 · 72 · 216 · 920) · 확대 150% 옮기기 744,112 · 모서리(비율) · 돌린 개체 · Ctrl 은 main 과 같음 / 페이지 A · 그림 · 문단에 매인 N 끈 변 종이 정수 mm · R(30°) 크기 조절 main 과 같음 · 옮기기는 격자 뒤 안내선(A 오른쪽 70.4 · P 오른쪽 150.3)에 붙음 · 확인 못 함: 슬라이드 복제 단추(여럿 · 잠김 고름에서 안 보임) · 시트 150% 손잡이 끌기(탐침 좌표가 머리글에 걸림 - fix · main 같음) · 고친 기대값 = nexa_objects_check 그림 모서리(se (+4,+30) 104×52 → 160×80 · ①) · sheetx 그림 e(+20) w 183 = 오른쪽 변 504(③) · page_ui 같이 끌기 +10 ±0.3 → 누른 개체 정수 mm · 같은 이동량(③) · 결정과 무관하게 달라진 것 없음 · full (verify 20261207-140428 · 3167e14 · 새 관문 ① 대기 727초 · runall 73/73 3143초 · regress same 30 · 한 번에 통과) → **main 병합**.
  - bundle114~117(0.25.166 · 한 full) = bcb1db1(PG-132 i18n 범위 제한 · en.keys.js) + 5e4987f · d908d13 · 09751b7(PG-133 그라데이션 채움 · 그림 테두리 - 페이지 · 시트 · 슬라이드 · DOCX/XLSX/PPTX) + be040be(PG-134 nexa-table.js 1단계) · 탐침(격리 5697 · main 과 나란히): b114 세 화면 × en/ko - 시트 · 페이지 데이터 글 그대로 · F1 한글 0(main 211 · 159 · 슬라이드 117) · #help 밖 · 제목 · lang · confirm 그대로 · ☰ 언어 고르기 없음(슬라이드는 있음) · en.keys 짧은 낱말 안 샘 / b115 그라데이션 켜기 · 방향 · 단색 되돌림 · 실행 취소 한 단계씩 · 기존 슬라이드 그라데이션이 공용 칸에 · 그림 테두리 실선 → 굵기 → 점선 → 없음(화면 크기 그대로 · 둥근 그림 반경 따라감 · 액자 칸 없음 · 액자에 border 넣어도 PPTX 는 액자만) · DOCX pic:spPr a:ln(25400 · alpha · sysDot) · XLSX · PPTX a:ln · a:gradFill / b116 페이지 · 시트 붙여넣기 · 복사 12경우 main 과 글자까지 같음 · 확인 못 함: 페이지 표 칸 경로의 ①② · 시트 그림 오른쪽 메뉴 테두리 항목 · 서식 복사 · 영어 화면 도형 선 칸 문구 · Office 로 열기(COM 금지) - 다음 시험 묶음(s1/s2 · b3 검사를 studio/tests 로)에서 · full verify 20261207-215048(page-collab b748f9b · 114~119 + a8c20dd 한 번) - pycompile · nodecheck · parity PASS · runall 75/75(3277초) · regress same 32/32(기준 699b6d4 · 대기 864초) → **main 병합**.
  - bundle118 · 119(0.25.167 · 114~117 과 한 full) = ba87668(표 병합 결함 · PG-134 2단계) + 697a8c2(시트 · 페이지 병합 범위 공용 · 동작 같음) + 77c35cd(슬라이드 표 셀 복사 · 붙여넣기) + 0b727c0(그림자 값 공용 · 시트 그림 그림자 · PG-133 ④) + a8c20dd(engine_regress 내장 xlsx 시각 무시) · 탐침(격리 5697 · main 나란히 · 결함 확정 0): 렌더 표 · 표 객체 A~I 고침 확인(main 은 틀린 동작 재현 · H 는 main 도 같음) · 병합 없는 표 · PPTX gridSpan/rowSpan main 과 같음 · 시트 · 페이지 범위 main 과 같음 · 셀 복사 내용 · 채우기 · 잘림 · 권한 알림 · 시트→슬라이드 됨 · 그림자 세 화면 값 · true · 끄기 · Ctrl+Z · 줄 넘침 없음 · 액자 칸 · DOCX/XLSX/PPTX 값 반영 / 확인 못 함: 슬라이드→시트/페이지 · 페이지→슬라이드 붙이기 · DOCX/XLSX 의 true·없음 XML main 대조 · 의심(회귀 아님 · main 같음): 시트 도형 우클릭 '그림자' · 페이지 표 Shift+누름이 합친 칸 끝점에서 안 잡힘 · full verify 20261207-215048(page-collab b748f9b · 114~119 + a8c20dd 한 번) - pycompile · nodecheck · parity PASS · runall 75/75(3277초) · regress same 32/32(기준 699b6d4 · 대기 864초) → **main 병합**.
  - **다음 묶음 대기**: 120(3e21226 · 1b352be · e232506 · 66fd69f · 3491af2 · 980d34a · e4d54cf - 그림 효과 · 페이지 표 병합 결함 · 그림 자르기 · 시트 그림 투명도 · 대체 텍스트 · 화살표 머리 · 표 고르게 · 페이지 열 옮기기) · 121(8cbaff2 · 247a066 - 가져오기 · 원래 크기) · 115 · 117 시험 옮기기(s1/s2 · b3) · fb79200 은 결정 대기.
  - **풀지 못한 것**: fmlref '고른 조각 미리 보기' 간헐(원인 모름 - 실패 때 덤프 4항목을 넣어 둠 · 재발 대기) · reloadrace 슬라이드 null(덱을 읽기 전에 Ctrl+H 가 간 것으로 봄 - 위 보강으로 확인).
  - **결정 대기 추가**: 아래 표 - 찾기 창 모양 기준 · 확대 UI 위치 · 슬라이드 찾기 '자리 수 vs 일치 수' · 슬라이드 요청 탭 통째 공용화 · 시트 찾기 미리 채우기(DP-P57).
  - **관찰 → 원인 확인 · 고치지 않음(DP-P58)**: 페이지에서 낱말을 더블클릭하면 빈칸 · 문단 끝(줄바꿈)만 골라지는 경우 = **Chrome 기본 동작**. 낱말 마지막 글자의 오른쪽 절반을 누르면 캐럿이 낱말 끝 경계에 잡히고 그 오른쪽 조각을 고른다(한 글자 낱말에서 잘 보임). 배율(1 · 폭 맞춤 · 0.75 · 1.25) · 블록 DOM(텍스트 노드 1개 · 클릭 전후 같음)과 무관하고 긴 문단에서도 같다. 편집기 밖 일반 div · contenteditable 에서도 똑같이 난다(격리 탐침 · 실제 입력). 시험에서 낱말을 더블클릭할 때는 글자 왼쪽 1/4 또는 마지막이 아닌 글자를 누른다.
- **12-01 밤 ~ 12-04 main 에 들어간 것 - 흐름별**(근거 = CHANGELOG · git log):
  - **시트 도형(PG-129 · 0.25.105 ~ 0.25.109)**: 선 · 화살표 → 엑셀에서도 제 모양(타원 · 둥근 모서리 · 회전 · 투명도 · 그림자) → Shift 끌기 각도 유지 → 돌린 도형 손잡이 → 저장 형식 검사(3ddf3e6 · 77e18a9 · d9d34c6 · 822509a · 5fc774b).
  - **페이지 표 관리(PG-130 · 0.25.111 · 0.25.113 ~ 0.25.122)**: 워드식 고르기 · 키 · 클립보드 · 격자 넣기 · 정렬 · 합친 칸 · 테두리 및 음영 → 행 높이 끌기 · 표 스타일 → Word 머리글 색 · 줄무늬 → 합친 칸 복사 → 위 표와 합치기 → 내용에 맞춤 → 행 · 표 옮기기 → 떨어진 칸 고르기 · 표 들여쓰기 → 칸마다 여백(d9232fb ~ 65f9e04).
  - **메뉴 묶음 · 키 이동(0.25.119 · 0.25.120 · 0.25.123 · 0.25.124)**: 표 메뉴 묶음 5개 → 공용 메뉴 Esc 닫기 · 묶음 하위 위치 → ↓ ↑ Home End Enter → ← → 시트 메뉴를 Esc 로 닫은 뒤 화살표가 셀로(8d68bf5 · 9f2e4eb · 170b6ba · a2ea512).
  - **속성 공용 칸 · 공용화(PG-109 · PG-112 · 0.25.110 · 0.25.112 · 0.25.125 · 0.25.126)**: 회전 손잡이 rotator 하나 → 도형 속성 칸 · 개체 메뉴 · 슬라이드 회전 손잡이 → 슬라이드 면 · 테두리 → 선 · 화살표 속성 · 숫자 칸 Enter(7610955 · e3b3d7d · 21a52dc · ae32b14).
  - **안내선(0.25.127 · 0.25.128 · 0.25.129)**: 슬라이드 끌기 안내선 계산 공용화(guideSnap) → 페이지 · 시트에도 안내선 · 붙음 → 붙음 값(c46db5c · 363eb5a · 6fe89d8).
  - **덱 탭(0.25.129)**: 끌어서 좌우 이동 · 휠을 세 화면 같게(6fe89d8 · 사용자 지시).
  - **머리줄 배치 1단계(0.25.130)**: 세 화면 같게 · 페이지 ☰ 앱 메뉴 · 시트 '← 편집기' 뺌(3b976d4).
  - **승인 대기 전달(0.25.131)**: 승인이 필요한 엔진 요청을 수동 세션에서 확인 · 승인/거부 · 페이지 제목 칸 Enter · Esc(026b01a · 사용자 지시).
  - **시트 틀 고정(0.25.132 ~ 0.25.135)**: 고정 칸에서도 긴 글 넘침(조각) · 고정 머리글 필터 단추 → 유효성 ▼ → 참조 테두리 · 요청 범위 · AI 변경 칸 · 함께 보는 사람 표시(data-pin) → 큰 글자 위 잘림 · 짧은 글 넘침 어림(8b26279 · d0ae457 · 9403445 · a8012d3 · 사용자 화면).
  - **세션 권한 굳히기 + engine-request #33(0.25.133 · 0.25.134)**: 세션 설정 파일을 작업 공간 밖(사용자 폴더 `hub/.studio/wsettings`)으로 · 보호 파일 deny · 엔진 쪽 가드(sessguard) · 실행기 허용 목록 → 추가 읽기 폴더 · 도구 실행(`nexa.py tool` · sha256 고정 · 접근 로그) · 등록부 `session_grants.py` · 전역 스위치(d0ae457 · 9403445 · 설계 = [session-hardening.md](../session-hardening.md)).
- **다음 일**(할 일 = [TODO.md](TODO.md) · 0.25.135 뒤):
  1. **공통화 잔여**(PG-109 · PG-112 · PG-130) - 슬라이드 크기 계산 한 길(resizeRot) → 슬라이드 선택 · 끌기를 attach 로(11-27 보류를 다시 올림 - TODO PG-112) · 슬라이드 서식 줄 · ~~불러오기/내보내기 공용화(PG-011 · PG-013)~~(0.25.136) · 속성 칸 '섞임' 표시 · 표 안의 표 · 표 넣기 격자 키.
  2. **PG-129 잔여** - 시트 도형 선 · 화살표 → XLSX drawing.
  3. **PG-012 공용 스타일 나머지** - 대화 상자 · 슬라이드 옆 패널 탭 · 변경 목록 · 페이지 도구줄 `.btn` · `.pp`·`.pseg`·이름 칸 너비.
  4. **PG-081** 원장 · 변경 탭 · 제안 나머지.
- **알려진 한계**(남은 것만):
  - 시트: 틀 고정 넘침은 조각 방식이라 가로 스크롤 때 스크롤 쪽 조각이 밀려 나감(엑셀과 같음) · 참조 테두리 등 data-pin 표시는 사분면을 걸친 범위를 나눠 그리지 않음(첫 칸 기준) · XLSX 시트 선 · 화살표 빠짐(도형은 0.25.106 부터 제 모양) · 엑셀 도형 가져오기 없음.
  - 세션: 세션이 install_fonts 를 못 부름(글꼴 설치는 터미널) · 이미 만든 작업 공간은 `update_launcher` 를 해야 실행기 허용 목록이 걸림(운영 2곳은 12-04 갱신함) · 웹 세션 거절은 환경 변수 기준(권한 경계는 Bash 허용 범위 - [session-hardening.md](../session-hardening.md) §3).
  - 페이지 · 공용: 배치 그림을 돌려도 글이 비켜 가는 자리는 돌리기 전 상자 · 테마 색(토큰)에는 투명도를 줄 수 없음 · 창(쪽 설정) 안을 누르면 고른 개체가 풀림 · 표 안의 표는 알림으로 막음 · 표 넣기 격자 칸은 키로 못 고름 · 단 사이 틈 클릭이 같은 높이의 옆 단 문단으로 감(PG-101) · 너비가 다른 단의 표 행 나눔(통째로) · 바탕색 · 테두리 · 윗주 · 그림이 든 문단은 단 경계에서 안 나뉨 · 글 상자 안 미주 · 도구줄 단추 메뉴(확대 · 테마 · ⋯) 뒤 초점이 그 단추에 남음(0.25.104 때 관찰 - 그 뒤 다시 보지 않음).
- **간헐 실패**: PG-114 · PG-115 · PG-117 · PG-119 · PG-120 · PG-122 는 재발 덤프 대기(다시 나오면 덤프 줄을 그대로 개발 세션에). PG-115 의 "배포 상태 읽기도 재시도로 바꿀지"는 재발 덤프를 본 뒤 개발 세션이 정한다. 병합한 판은 모두 full 통과(실패한 판은 병합하지 않음 - 12-02 ~ 12-03 full 실패 13번은 고친 뒤 다시 돌림 · 12-04 는 여섯 번 모두 통과 · 마지막 20261204-051743 runall 72/72 · regress 30/30 같음).
- **결정 대기** - 사용자 입력이 있어야 하는 것은 아래 "결정 대기" 표에 모았다. 추천안으로 정해 진행한 것은 [decisions.md](decisions.md) 의 DP-P26 ~ P53(바꾸려면 알려 주세요).
- 협업 흐름: 개발 커밋을 `git merge origin/feat/page-editor`(엔진 쪽은 `origin/engine-dev`)로 받아 실제 마우스 · 키 · 휠로 main 과 대조(격리 5697 · main 사본 대조) → 시험을 쓰고 새 단계를 full 과 같은 환경에서 먼저 돌림 → `verify.py --level full`(약 36분 - runall 72묶음 약 34분) → main 에 `--no-ff` 병합 · push → feat/page-collab 을 main 에 맞춤.
- 시험 쓸 때 주의: pageui 문서 id 에 `pgtbl` · `pgsgid` · `pgreqid` · `pgcolid` · `pgfnid` · `pgglid` · `pgo2id` 를 넣지 않는다(URL 치환) · 옆 패널 처음 값은 보임(0.25.75) - 접힌 패널에서 시작할 단계는 `nexaPageSide` = "0", 패널 · 탭을 바꾼 단계는 끝에 `nexaPageSide` · `nexa-pageSideTab` 을 지운다 · 시트 `x.selectCell` 은 격자에 초점을 주지 않아 F2 가 안 먹는다(실제 클릭으로 고른다) · 웹 세션 실제 턴 탐침의 작업 공간은 `Temp\claude\…` 밖(`Temp\nexa-*`)에 · **권한 변경은 실제 턴의 편집 흐름(덱을 고쳐 저장)까지 돌려 확인**(12-04 상태 폴더 deny 결함에서 배움).
- 운영: 개발 세션이 병합마다 운영 트리를 받아 재시작한다(2026-11-28 사용자 허용) · 운영 작업 공간 2곳 실행기 갱신(update_launcher)은 12-04 개발 세션이 사용자에게 물은 뒤 함.

## 결정 대기

닫힌 것: 숨김 해제·운영 서버 재시작 시점·허브 스위치 = DR-P13(2026-11-26 기본 켬, 끄기 = `experimental.page: false` · `NEXA_SLIDE_EXPERIMENTAL=-page`) - D-P02 · D-P03 · DP-P03 · DP-P09 닫음. 작업판·검증 기록 위치는 DP-P18 로 번호를 붙였다(그렇게 쓰는 중). 2026-11-29 사용자 결정(개발 세션이 전달): 단어 아래 주석 = 낱말 풀이 표로 확정(DR-P15 - D-P01 닫음) · 글 범위에 붙는 도형은 나중으로 미룸(DR-P16 - D-P04 닫음) · 페이지 문서 공개 = 이미 기본 켬(DR-P13 그대로 - 운영 작업 공간 설정 응답의 experimental 에 page 확인 2026-11-29, 운영 허브는 인증이 필요해 확인 못 함). DP-P10 사후 확인(무인 세션의 위험 명령 ask → deny)도 닫음 - 사용자 결정 2026-11-29(개발 세션이 전달): 배포 스크립트는 "실행만 차단"으로 좁힘 · 운영 서버 재시작은 2026-11-28 사용자 허용.
추천안으로 정해 진행한 것 = [decisions.md](decisions.md) 의 DP-P01~P58(DP-P24 는 DR-P17 로 확정 · 바꾸려면 알려 주세요).

| 무엇 | 선택지 | 추천안 | 막힌 범위 |
|---|---|---|---|
| 밖의 변경을 받은 뒤 Ctrl+Z 의미 | 지금 = '내 편집 되돌리기'(같은 칸이면 밖 글이 내 편집 전 글로 덮임 · 세 편집기 공통) · 바꾸기 = 같은 칸의 밖 글은 남기고 내 편집만 거둠 | 사용자 결정(실행 취소 의미 변경) | 동시 편집 중 실행 취소 |
| 시트 그림 화면(비율 유지 contain) ↔ XLSX(늘임) 어긋남 | 그대로(원래 있던 것) · 화면을 늘임으로 · XLSX 를 비율 유지로 | 결정 대기(개발 세션은 고치지 않음) | 시트 그림 모양 |
| 슬라이드 · 페이지 '직전으로 / 되돌리기'가 force=1 | 지금 = 그 사이 다른 창의 저장을 알림 없이 덮는다(시트는 병합 저장) · 바꾸기 = 시트처럼 병합 저장으로 통일 | 시트처럼 병합 저장으로 통일(개발 세션 추천) | 사람 변경 보존 · 되돌리기 |
| 제안 받기가 prefer ours | 지금 = 제안 뒤 사람이 고친 같은 요소를 제안 값이 이기고 받은 뒤 4초 토스트로만 알림 · 바꾸기 = 받기 전 미리 보기에 '그 사이 바뀐 곳'을 보이고 고르게 | 미리 보기에서 고르게(개발 세션 추천) | 제안 받기 |
| AI 의 덱 파일 직접 쓰기 권한(`agents/permissions.json` 의 `Edit/Write(./**)`) | 그대로(서버 보호가 뒤에서 받침) · `decks/*.json` 직접 쓰기 deny | deny(저장은 save_deck 만) - 기존 AI 흐름이 깨지는지 확인 뒤 | 사람 변경 보존 |
| fb79200 시트 선 · 화살표 XLSX 내보내기(abd6463 으로 되돌려 둠) | Excel 로 열어 확인 뒤 다시 넣기 · 그대로 빼 두기 | 사용자가 Excel 로 열어 확인 뒤 다시 넣기(세션은 Excel 을 띄우지 않는다) | 시트 XLSX |
| `sheet_import.py`(XLSX 가져오기)가 안에서 Excel COM(`sheet_theme.export_shapes`)을 띄움 - 세션이 XLSX 가져오기를 돌리면 Excel 이 뜬다(Excel 금지 규칙과 충돌 · 2026-12-08 묶음 120~122 탐침 때 두 번 뜸) | COM 없이 도는 스위치를 둠 · 그대로(세션은 `_pic_props` 등 하위 함수만 부름) | 개발 세션 판단 대기 | 세션의 XLSX 가져오기 확인 |
| 페이지 rect+radius 도형이 DOCX 왕복 뒤 shape `round` 로 돌아옴(2026-12-08 탐침 관찰 · 묶음 120~122 와 관계없어 보임) | 왕복을 맞춤 · 그대로(보기는 같음) | 개발 세션 판단 대기 | 페이지 DOCX 왕복 |
| i18n.md 3절과 코드 차이 | docs/dev/i18n.md 3절은 '#host · .rs-slide · .pv-vp 안은 엔진이 건드리지 않는다'고 적었지만 i18n.js 에는 그런 제외가 없음 - 영어 UI 에서 슬라이드 본문 글이 사전 낱말과 통째로 같으면 바뀔 수 있음 (bundle114 탐침 A-③ 때 확인 · 바뀌면 별도 결함) | 문서를 코드에 맞춤 / 코드에 제외를 넣음 | - | 영어 UI(PG-132 다음) |
| D-P05 Word 원본의 2단계 이상 목록 가져오기 | 사람이 Word 에서 만든 2단계 목록 문서(.docx) 하나를 주면 그것으로 확인 | - | 가져오기 품질(미확인 - 이 PC 의 Word 자동화는 ilvl 0 만 만든다) |
| PG-107 해설지 템플릿 완성 | 예시 PDF 를 받아 나란히 비교 · 또는 배치용 표 대신 2:1 단으로 | 예시 PDF 가 오면 비교(그 전에는 보류) | 해설지 템플릿 |
| PG-124 인쇄를 슬라이드·시트로 | 페이지에서 더 써 본 뒤 정함(DR-P18 ⏸) | - | 슬라이드·시트 인쇄 |
| PG-128 좁은 창의 도구줄 단추 우선순위 | 지금은 뒤에서부터 ⋯ 창으로 · 자주 쓰는 단추를 남기려면 어떤 단추를 먼저 남길지(선호) | 사용자 선호를 받으면 반영 | 좁은 창의 도구줄 |
| codex 세션 빈틈 | codex 세션에는 권한 파일이 없어 실행기 · .env 를 고칠 수 있음 - 막을지(그 경로도 deny 를 둘지) · 지금처럼 claude 세션만 굳힐지 | - | codex 웹 세션 권한 |
| 로컬 직접 접속 = 관리자(`_can_allow_web`) | 허브를 거치지 않은 127.0.0.1 접속을 관리자로 보는 것을 막을지 · 둘지 | - | 웹 세션 허용 판정 |
| 찾기 창 모양 기준 | 슬라이드 떠 있는 창 · 페이지 찾기 줄 · 시트 찾기 상자가 다르다(옵션 · 바꾸기 규칙은 0.25.139 에 같게) - 어느 모양으로 맞출지 | - | 찾기 통일 3단계 |
| 확대 UI 위치 | nexa-zoom(0.25.137) 확대 · 축소 단추를 어디에 둘지(머리줄 · 아래 상태줄 · 화면마다 지금 자리) | - | 확대 UI 통일 |
| 슬라이드 찾기 '자리 수 vs 일치 수' | 찾기 창의 수는 글이 든 자리 수 · 바꾸기 알림은 바꾼 곳 수 - 하나로 맞출지 | - | 슬라이드 찾기 표시 |
| 슬라이드 요청 탭 통째 공용화 | 슬라이드 요청 탭을 시트 · 페이지의 NexaReqPanel 로 옮길지 - 메모 · 영역 · 슬라이드 필터 때문에 확장점 3개가 필요 | - | 요청 패널 공용화 마지막 단계 |
| 시트 찾기 미리 채우기 | 슬라이드 · 페이지는 고른 글로 덮어쓰고 시트는 찾을 칸이 비었을 때만 채운다(DP-P57) - 시트도 덮어쓰기로 맞출지 | 그대로(DP-P57) | 시트 찾기 |
| 낱말 더블클릭 | 끝 글자 오른쪽 절반을 눌러도 그 낱말을 고르게 브라우저 기본과 다르게 맞출지 - 맞춘다면 공용 글 칸 전체(페이지 · 시트 칸 · 슬라이드 글 상자 · 요청 칸) | 그대로(DP-P58) | 글 칸 낱말 고르기 |
| 머리줄 2단계 | 시트 테마 · 글꼴 칩 자리 · ↶↷ 자리 · id 이름 통일 · 슬라이드 탭 기호 | - | 머리줄 배치 2단계(0.25.130 다음) |
| 남은 '요청 뒤 고정 대기' 36곳 | 시험에서 서버 요청 뒤 판정 직전 고정 대기(200ms~2초)가 남은 곳 = scenarios/common_test.json 31(요청 칸 보내기 · 모아 둔 요청 · 대화 상자 확인 뒤 서버 요청 목록 다시 읽기 - 슬라이드 15 · 시트 8 · 페이지 8) · page_ui_test.py 3(3302 · 3304 E.save 뒤 800ms · 3683 그림 PUT 뒤 500ms) · scenarios/opsave_test.json 1(2초) - 한꺼번에 '조건이 될 때까지'로 고칠지 · 실패할 때마다 고칠지 | - | full 간헐 실패(오늘 full 다섯 번 중 세 번이 고정 대기 하나씩) · **2026-12-07 bundle111(0.25.163)에서 23곳 고침 · 13곳 그대로(이유 = journal 12-07) - 같은 방식 사용자 승인(개발 세션 전달)** |
| 슬라이드 개체 키를 시트 · 페이지와 맞출지 | 이미 맨 위(아래)인 요소에 Ctrl+] 를 누르면 순서는 그대로인데 실행 취소 기록이 하나 생김 · 슬라이드는 Ctrl+화살표 · Alt+화살표도 1px 이동(시트 · 페이지 개체는 아무것도 안 함) | - | 개체 키 통일(PG-112) |
| 세 화면 개체 키 차이 | 복제 어긋남(슬라이드 16px · 시트 12px · 페이지 5mm) · 개체 Ctrl+C/X/V · Ctrl+A · Ctrl+G(묶기) 유무 · 슬라이드 키 처리에 IME 조합 가드 없음 - 어디로 맞출지 | - | 개체 키 통일(PG-112) |
| 페이지 · 시트 고무줄 선택 | 빈 곳에서 끌어 여러 개체를 고르는 고무줄 선택을 페이지 · 시트에도 넣을지 · 시작 조작(빈 곳 끌기 · Shift 끌기 등) | - | 고르기 통일(PG-112 ⑥ 뒤) |
| 임시 폴더 정리 | 이 PC 의 OS 임시 폴더 항목 6,554개 - 정리할지(시험 · 엔진 이름이 아닌 것 포함) | - | 로그온 속도(docs/dev/temp-files-design.md) |

(2026-12-07 낮: full 관문 기준 · 잠긴 요소와 개체 명령 · 그림 모서리 비율 기준 · 크기 조절 변 격자 맞춤 네 줄을 닫음 - 사용자 결정 = pytest 없을 때만(CPU 조건 뺌) · 잠긴 것은 복제 · 순서에서 뺌 · 더 많이 끈 쪽 · 시트/페이지는 떠 있는 개체에만 격자(0.25.165) / i18n.md 3절과 코드 차이 한 줄을 더함)
(2026-12-07 아침 추가: 잠긴 요소와 개체 명령 · 그림 모서리 비율 기준 · 크기 조절 변 격자 맞춤 세 줄(attach 배선 조사) - 기존 줄은 그대로)
(2026-12-07 새벽 추가: full 관문 기준 한 줄 - 기존 줄은 그대로)
(2026-12-06 밤 추가: 요청 뒤 고정 대기 36곳 · 슬라이드 개체 키 맞추기 · 세 화면 개체 키 차이 · 페이지 · 시트 고무줄 선택 · 임시 폴더 정리 다섯 줄 - 기존 줄은 그대로)
(2026-12-05 확인: 찾기 창 모양 · 확대 UI 위치 · 자리 수 vs 일치 수 · 요청 탭 통째 공용화 네 줄을 더함 · #33 등록 화면(0.25.138 에 화면을 만듦 - 사용자 지시)과 창 없는 WINWORD(12-05 확인 때 떠 있지 않음) 두 줄을 닫음)
(2026-12-04 확인: 위 표의 아래 다섯 줄을 더함 - 세션 권한 굳히기 · #33 · 머리줄 1단계 뒤에 남은 것. 그 밖의 설계 판단은 추천안으로 진행해 DP-P44 ~ P53 에 적음)

닫음(2026-11-30 사용자 결정 - 개발 세션이 전달): **DP-P24 → DR-P17** 페이지 인쇄는 지금 방식(모든 문서 쪽 사본) 유지 · **PG-124 → DR-P18** 인쇄를 슬라이드·시트로는 페이지에서 더 써 본 뒤(⏸) · **DR-P19** 그림 '글자처럼'은 지금 만든다(PG-126).

## 최근 main 에 들어간 것

| 날짜 | ID | 한 줄 | 커밋 |
|---|---|---|---|
| 2026-12-08 | 묶음 124(0.25.171) | 백업 상한이 보호 기준본을 지우지 않게 f803640 · 페이지 제안 블록 단위 45ed695 · 시험 ledgerpin · backuppin · proposal_page · full 20261208-115323(24c4646 · 5단계 PASS · runall 87/87 · regress same 32 · 앞선 20261208-103923 은 sheetfz ⑧-1 간헐 실패 → 누를 자리 확인 보강 24c4646) | (병합 커밋) |
| 2026-12-08 | 묶음 123(0.25.170) | 덮개 층 우클릭 7c7e933 · NEXA_SLIDE_NO_OFFICE 5fcd3ff · 시험 ctxover · nooffice · smoke 조건 대기 · full 20261208-075629 통과(83/83 · same 32) | (병합 커밋) |
| 2026-12-08 | 사람 변경 보존 · 공통화 검증 | main 기준 full 한 번 통과 · 시험 추가 · 문서(0.25.168 · 0.25.169) | (병합 커밋) |
| 2026-12-07 | 사람 변경 보존 · 공통화(PG-133 · 134) | AI 저장 보호(_guard_human) · 직접 쓰기 보호 · build_deck 검사 확대 · 그림 효과/자르기/투명도/원래 크기 · 화살표 머리 · 표 고르게/열 옮기기 · 도형 바꾸기(full 전 병합 - 사용자 지시) | (병합 커밋) |
| 2026-12-07 | 공통화(PG-133 · 134) | 표 병합 결함 · 셀 복사/붙여넣기 · 그림자 값 공용(0.25.167) | (병합 커밋) |
| 2026-12-07 | 공통화(PG-132 · 133 · 134) | 단축키 표 영어 · 그라데이션 채움 · 그림 테두리(세 화면 · 내보내기) · 표 공용 계산 1단계(0.25.166) | (병합 커밋) |
| 2026-12-07 | 개체 · 공용화(PG-112) | 개체 조작 기준 통일 - 그림 비율 · 잠긴 요소 · 시트/페이지 격자(0.25.165) | (병합 커밋) |
| 2026-12-07 | 개체 · 공용화(PG-112) | 슬라이드 크기 조절 계산 공용 resizeEdges(0.25.164) | (병합 커밋) |
| 2026-12-07 | 개체 · 공용화(PG-112) | 고르기 계산 공용 · 공용 끌기 격자 · 붙음 범위 옵션 · 요청 뒤 고정 대기 23곳 고침(0.25.163) | (병합 커밋) |
| 2026-12-06 | 개체 · 공용화(PG-112) | 개체 키 판정 공용 · 슬라이드 순서 키를 자판 배열과 무관하게(0.25.162) | (병합 커밋) |
| 2026-12-06 | 순서 · 결함 | 슬라이드에서 끝에 붙은 여러 요소를 골라 앞으로/뒤로 보내면 고른 요소끼리 순서가 뒤바뀌던 것 고침 · 정렬 · 순서 · 끌기 계산 공용(0.25.161) | (병합 커밋) |
| 2026-12-06 | 페이지 · 정리 | 표가 편집 없이 다시 그려질 때도 사라진 칸의 편집기를 바로 정리(0.25.160) | (병합 커밋) |
| 2026-12-06 | 스타일 · 공용화(PG-012) | 도움 글 · 세션 창 줄 · 슬라이드 아래 탭 · 차트 창 바탕막 규칙 정리 - 화면 변화 없음(0.25.159) | (병합 커밋) |
| 2026-12-06 | 스타일 · 공용화(PG-012) | 시트 · 페이지 옆 패널의 손잡이 · 숨김 · 요청 칸 규칙을 nexa-side.css 한 곳으로 - 화면 변화 없음(0.25.158) | (병합 커밋) |
| 2026-12-06 | 단축키 · 공용화 | 실행 취소 · 다시 실행 키를 세 편집기 공용 처리로 · 시트는 격자 밖에서도 실행 취소 · 슬라이드 Ctrl+Alt+Z 는 아무 일 없음(0.25.157) | (병합 커밋) |
| 2026-12-06 | 링크 · 사용자 요청 | 슬라이드 편집 화면 - Ctrl 누름 = 링크 위 손 모양 · 링크에 머무르면 갈 곳 말풍선(영어 화면 포함)(0.25.156) | (병합 커밋) |
| 2026-12-06 | 표 · Word 대조 | 페이지 - 반복된 머리글 행을 두 번 누르면 원래 머리글 칸으로(알림 · 고친 글은 모든 쪽에) · 영어 도움말 '링크' 줄(0.25.155) | (병합 커밋) |
| 2026-12-06 | 표 · 사용자 보고 | 페이지 - 다단 구역에서 옆 단으로 넘어간 표 조각도 가장자리로 행 · 열 · 표 전체 고르기(0.25.154) | (병합 커밋) |
| 2026-12-06 | 색 · PG-127 | 공용 색 창 '최근 쓴 색'(세 편집기 공용) · 페이지 표 칸 선 색 · 시트 셀 서식 창 색도 공용 색 창(0.25.153) | (병합 커밋) |
| 2026-12-06 | 표 · 사용자 보고 | 페이지 - 쪽을 넘어 이어진 표 조각에서도 열 · 표 전체 고르기 · 반복 머리글 칸 오른쪽 클릭 메뉴(0.25.152) | (병합 커밋) |
| 2026-12-06 | 링크 · 사용자 요청 | 슬라이드 편집 화면에서 링크 Ctrl+클릭 = 이동(다른 장 · 새 탭) · 시트 연결 표가 빈 탭을 열던 것 막음(0.25.151) | (병합 커밋) |
| 2026-12-05 | 단축키 · PG-012 | 슬라이드 글 · 표 칸 편집 중 Ctrl+S 저장 · Ctrl+Shift/Alt+S 는 세 편집기 모두 저장하지 않음(0.25.150) | (병합 커밋) |
| 2026-12-05 | 단축키 · PG-012 | Ctrl+S 를 공용 NexaShell.keys 한 곳에서 - 세 편집기 어디서나(개체를 고른 뒤 · 패널 · 창 · 시트 칸 편집 중 · 발표 중) 저장 · 브라우저 저장 창 막음(0.25.149) | (병합 커밋) |
| 2026-12-05 | 편집 · 성능 | 페이지 - 행 · 열 · 표를 지우거나 칸을 합쳐 화면에서 빠진 칸의 편집기도 정리(0.25.148) | (병합 커밋) |
| 2026-12-05 | 편집 · 성능 | 페이지 - 다시 그려져 버려진 표 칸 · 글상자 편집기를 정리 - 되돌리기 · 표 고치기마다 selectionchange 듣개가 쌓이던 것(20번이면 100개)(0.25.147) | (병합 커밋) |
| 2026-12-05 | 편집 · 되돌리기 | 페이지 - 표 칸 · 글상자 안에서 Ctrl+Z · Ctrl+Y 한 뒤에도 초점 · 캐럿이 그 자리에 남아 이어 친 글자가 들어감 - 전에는 초점이 빠져 버려짐 · 빠르게 옮겨 친 글은 자리마다 따로 되돌림(0.25.146) | (병합 커밋) |
| 2026-12-05 | 개체 · PG-112 | 페이지 - 개체를 고른 채 Ctrl+Z · Ctrl+Y 한 뒤에도 개체 키(Delete · 화살표 · Ctrl+D · Ctrl+])가 개체에 감 - 전에는 본문으로 가 Delete 가 글자를 지움(0.25.145) | (병합 커밋) |
| 2026-12-05 | 개체 · PG-112 | 겹침 순서 단축키(Ctrl+] · Ctrl+[ · Alt)를 공용 NexaObjects 로 - 페이지 개체 · 시트 그림에도 · 페이지 순서를 바꾸면 화면 겹침도 바뀜 · 시트 끝 no-op 없음(0.25.144) | (병합 커밋) |
| 2026-12-05 | 단축키 · PG-012 | 단축키 도움말을 공용 nexa-keys.js 로 - 시트 · 페이지에도 F1 · ☰ [단축키] · 초점을 가져가지 않아 편집 중에도 이어 침(0.25.143) | (병합 커밋) |
| 2026-12-05 | 찾기 · PG-012 | 슬라이드 찾기/바꾸기가 고른 글(한 줄 · 80자 이하)을 찾을 칸에 미리 넣음 · 글 상자 · 표 칸 편집 중에도 Ctrl+F · H(0.25.142 · DP-P57) | (병합 커밋) |
| 2026-12-05 | 요청 · PG-012 | 슬라이드 '모아 둔 요청' 표시를 시트 · 페이지와 같은 막대로(#reqDrafts · #reqDraftMsg · #reqDraftSend · #reqDraftDrop 지우기 확인) · 아래 막대 [취소]는 덱 전체를 지울 때만 확인(0.25.141) | (병합 커밋) |
| 2026-12-05 | 요청 · 찾기 · PG-012 | 슬라이드 요청 칸 단추 id 를 공용 패널과 같게(#reqHold · #reqSend · #reqDraftSend) · 슬라이드 찾기 창 옵션 단추 초점에서 Esc 닫힘(0.25.140) | (병합 커밋) |
| 2026-12-05 | 찾기 · PG-012 | 찾기 통일 - 페이지 · 시트 찾기 옵션 Aa · ab · .* · 바꾸기 공용 규칙 NexaSearch.exact(세 화면) · 시작 페이지 복사 실패 창 공용(0.25.139) | (병합 커밋) |
| 2026-12-05 | 세션 권한 · 요청 · PG-012 | 세션 권한 등록 화면(🔑 · 사용자 지시) · 요청 방식 2단계(슬라이드 RQ · 페이지 요청 문단 띠) · 위험 확인 창 처음 초점 [취소] · 덱 탭 폭 변화 튕김 · 탭 제목 · 내 제목 바꾸기 알림(0.25.138) | (병합 커밋) |
| 2026-12-05 | PG-012 · PG-013 · 요청 | 공통화 - 요청 방식(Enter = 모아 두기 · 사용자 결정) · 확대·축소 nexa-zoom · 확인·입력 대화 상자 nexa-dialog(공용 · 세 화면 · 관리 화면 50곳) · 작업 공간 새 탭 · 슬라이드 Ctrl+F(0.25.137) | (병합 커밋) |
| 2026-12-04 | PG-011 · PG-013 · PG-109 | 공통화 - 내보내기 nexa-export · 문서 읽기 NexaDoc.read/accept · 패널 크기 띠 공용 · 시트 서식 단추 공용 + 취소선 · .spin 공용 · 덱 탭 줄 튕김 고침(0.25.136) | (이 병합) |
| 2026-12-04 | 시트 | 큰 글자 위 잘림 · 짧은 글 넘침 어림(사용자 화면 · 0.25.135) | a8012d3 |
| 2026-12-04 | 시트 · 엔진 | 참조 테두리 · 요청 범위 · AI 변경 칸 · 함께 보는 사람 표시도 틀 고정 칸을 따라감 · session_grants -W 뒤(0.25.134) | 9403445 |
| 2026-12-04 | 엔진 · 시트 | 웹 세션 권한 굳히기 · 추가 읽기 폴더 · 도구 실행(engine-request #33) · 시트 유효성 ▼ 틀 고정(0.25.133) | d0ae457 |
| 2026-12-04 | 시트 | 틀 고정 칸에서도 긴 글 넘침 · 고정된 머리글의 필터 단추가 스크롤을 따라감(사용자 지시 · 0.25.132) | 8b26279 |
| 2026-12-04 | 엔진 요청 · PG-112 | 승인 대기 요청을 수동 세션에서도 확인 · 승인(사용자 지시) · 페이지 제목 칸 Enter · Esc(0.25.131) | 026b01a |
| 2026-12-03 | PG-109 · PG-112 | 머리줄 배치 세 화면 같게 1단계 · 페이지 ☰ 앱 메뉴 · 시트 '← 편집기' 뺌(0.25.130) | 3b976d4 |
| 2026-12-03 | PG-109 · PG-112 | 덱 탭 끌기 · 휠 세 화면 같게(사용자 지시) · 안내선 붙음 값(0.25.129) | 6fe89d8 |
| 2026-12-03 | PG-109 · PG-112 | 끌기 안내선·붙음을 페이지 · 시트에도(공통화 9단계) · /api/version 400(0.25.128) | 363eb5a |
| 2026-12-03 | PG-109 · PG-112 | 슬라이드 끌기 안내선 계산 공용화(공통화 8단계 ①) · 안내선 회귀 시험(0.25.127) | c46db5c |
| 2026-12-03 | PG-109 · PG-112 | 슬라이드 선·화살표 속성 공용 칸(공통화 7단계) · 숫자 칸 Enter(0.25.126) | ae32b14 |
| 2026-12-03 | PG-109 · PG-112 | 슬라이드 면·테두리를 공용 도형 속성 칸으로(공통화 6단계 · 0.25.125) | 21a52dc |
| 2026-12-03 | PG-109 | 시트 메뉴를 Esc 로 닫은 뒤 화살표가 셀로(menuAfterEsc · 0.25.124) | a2ea512 |
| 2026-12-03 | PG-130 · PG-109 | 공용 메뉴 키 이동(↓ ↑ Home End Enter → ← · 0.25.123) | 170b6ba |
| 2026-12-03 | PG-130 | 표 칸마다 여백(0.25.122) | 65f9e04 |
| 2026-12-03 | PG-130 | 떨어진 칸 여러 개 고르기(Ctrl+누름) · 표 들여쓰기(0.25.121) | f59cf0b |
| 2026-12-03 | PG-130 · PG-109 | 공용 메뉴 Esc 닫기 · 묶음 하위 위치 · 묶음 뒤 초점(0.25.120) | 9f2e4eb |
| 2026-12-02 | PG-130 · PG-109 | 표 메뉴 묶음 5개 · 공용 메뉴 묶음 항목(0.25.119) | 8d68bf5 |
| 2026-12-02 | PG-130 | 행 · 표 위아래로 옮기기(Alt+Shift+↑/↓ · 0.25.118) | b6af192 |
| 2026-12-02 | PG-130 | 표 '내용에 맞춤' · 엑셀 가져오기 Excel 잔류 고침(0.25.117) | ffdf8c9 |
| 2026-12-02 | PG-130 | 위 표와 합치기(표 나누기의 반대 · 0.25.116) | cb4d053 |
| 2026-12-02 | PG-130 | 복사한 표의 합친 칸을 새 표에서 그대로 · 범위 복사 HTML 에 colspan · rowspan(0.25.115) | f6dd3e2 |
| 2026-12-02 | PG-130 | Word 가져오기 - 표 머리글 색 · 줄무늬를 표 속성으로 · 스타일 켜짐 값 비교(0.25.114) | 651e22a |
| 2026-12-02 | PG-130 · PG-109 | 고침 - 표 칸 빈 자리 누름 · 끌기 중 Esc · 슬라이드 메뉴 그라데이션 표시 · 잠긴 요소 메뉴(0.25.113) | 1e69654 |
| 2026-12-02 | PG-109 · PG-130 | 도형 속성 칸 · 개체 메뉴 · 슬라이드 회전 손잡이 공통화 · 표 행 높이 끌기 · 표 스타일(0.25.112) | e3b3d7d |
| 2026-12-02 | PG-130 | 페이지 표 워드식 1~5차(고르기 · 키 · 클립보드 · 격자 넣기 · 정렬 · 합친 칸 작업 · 테두리 및 음영 · 0.25.111) | d9232fb |
| 2026-12-02 | PG-109 | 회전 손잡이를 공용 rotator 하나로(동작 같음 · 0.25.110) | 7610955 |
| 2026-12-01 | PG-129 | 시트 도형 저장 형식 검사(편집기 · save_deck · 0.25.109) | 5fc774b |
| 2026-12-01 | PG-129 | 시트에서 돌린 도형의 손잡이를 잡을 수 있게(0.25.108) | 822509a |
| 2026-12-01 | PG-129 | 선 · 화살표 Shift 끌기 = 각도 유지(시트 · 페이지 · 0.25.107) | d9d34c6 |
| 2026-12-01 | PG-129 | 시트 도형을 엑셀에서도 제 모양(타원 · 둥근 모서리 · 회전 · 투명도 · 그림자) · 여럿 고른 문구(0.25.106) | 77e18a9 |
| 2026-12-01 | PG-129 | 시트 도형 선 · 화살표(넣기 · 끝 손잡이 · 속성 · XLSX 는 빠짐) · 0 높이 선이 안 그려지던 것 고침(0.25.105) | 3ddf3e6 |
| 2026-11-30 | - | 서버 작업 카드 - 커밋 내용이 이미 main 에 있으면 'main 에 반영됨 · 배포 불필요' · 완료 요청 자동 적용됨(0.25.82) | 62161ca |
| 2026-11-30 | PG-012 | 공용 스타일 nexa-shell.css 1차(슬라이드 · 시트 공통 규칙 - 보이는 변화는 꽉 찬 서식 줄의 구분선 1px 하나 · DP-P31)(0.25.81) | 924ccbd |
| 2026-11-30 | PG-101 | 너비가 다른 단에서도 긴 문단을 단 경계에서 나눔(꼬리 조각은 그 단 너비로 다시 줄바꿈 · 표는 여전히 통째로)(0.25.80) | 228db74 |
| 2026-11-30 | #32 | 슬라이드 서식 줄(#ftb) 높이 고정 - 표 칸을 골라 넘쳐도 무대 · 맞춤 배율 그대로 · verify.py 정규식 백스페이스 바로잡음(0.25.79) | c63086d |
| 2026-11-30 | PG-105 | 긴 미주 묶음을 표로(쪽을 넘어 행 단위로 · 제목 되풀이) · Word 가져오기 구역별 머리말 거슬러 찾기(0.25.78) | 3f514e7 |
| 2026-11-30 | PG-101 | 너비가 다른 단(columns.widths · 쪽 설정·[단] 메뉴 · 1~4단 · DOCX equalWidth 0 왕복 · 너비가 다른 구역은 문단·표를 통째로 · DP-P30)(0.25.77) | 9456d5d |
| 2026-11-30 | PG-105 PG-103 | 미주(글 조각 en · 끝 묶음 블록 · 번호 i, ii · DOCX 왕복 · DP-P28) · 목록 문단에도 옆으로 흐름(DP-P29) · nexa-text 다시 그리기(넣고 뺀 문단만)(0.25.76) | 16bc923 |
| 2026-11-30 | #31 | 쪽 미리보기 키보드(↑↓ · PageUp/Down · Home/End) · ⚠ 페이지 오른쪽 패널 처음 값 = 보임(0.25.75 · 엔진 요청 #31 · engine-dev f723d4b) | 4ba87dc |
| 2026-11-30 | PG-126 | 그림 '글자처럼'(줄 안 그림 조각 U+FFFC · 표 칸·글 상자 안 그림 · DOCX inline 왕복 · DP-P27)(0.25.74) | afff225 |
| 2026-11-30 | PG-103 | 그림 배치 '옆으로 흐름'(wrap square · 왼쪽/오른쪽 · DOCX wrapSquare 왕복 · DP-P26) · 쪽 미리보기 배지 깜빡임 고침(0.25.73) | c6fefd1 |
| 2026-11-30 | PG-125 | 페이지 쪽 미리보기 배지 - 요청N · 처리N · 변경N(슬라이드 미리보기와 같은 모양)(0.25.72) | 01b04aa |
| 2026-11-30 | PG-123 | 페이지 표 3차 - 행/열/표 통째 고르기 · 칸별 테두리(기본 · 바깥 굵게 · 아래 굵게 · 없음) · DOCX tcBorders 왕복(0.25.71) | 5986613 |
| 2026-11-30 | PG-125 | 페이지 쪽 미리보기 레일 · 슬라이드 미리보기 접기(◧ · Ctrl+Shift+\) · 글 요소 편집 상자 글꼴(엔진 요청 #30)(0.25.70) | 6b08c35 |
| 2026-11-30 | - | 페이지 그림 붙여넣기 · 배치 4가지(떠 있는 그림 · DOCX 왕복) · 표 열 경계 끌기 · 여러 칸 고르기·합치기 · 머리줄 메뉴(페이지·시트) · 그림 공용 nexa-image(0.25.69) | c5f227e |
| 2026-11-29 | - | 세 편집기 머리줄 ▤ · 오른쪽 패널 폭 · 페이지 표 속성(너비·정렬·행 높이·세로 맞춤) · 슬라이드 덱 탭 공용화 · 페이지 화면 색 · 넘친 칸 편집(0.25.68) | 3f75587 |
| 2026-11-29 | - | ⚠ 표 열 너비 자동(colMode - 기존 표는 자동) · 글꼴 빈 글자(화면 unicode-range · PPTX 맑은 고딕 조각) · /api/fittables · 슬라이드 표 손잡이·칸 편집 상자 · 슬라이드 옆 패널 nexa-side(0.25.67) | 1e09942 |
| 2026-11-29 | - | scale_fonts --fit-tables · 서버로 저장할 때 죽던 결함(0.25.66) | 231bbde |
| 2026-11-29 | - | 페이지·시트 덱 탭 막대(nexa-decktabs) · 시트 옆 패널 nexa-side · 표 행 높이를 글에 맞춤(t2.cutoff.cell) · 쪽 번호 자리표시 검사(0.25.65) | bf9b68a |
| 2026-11-29 | - | 페이지 옆 패널(속성·요청·기록·변경) · 실시간 연결 다시 붙기 · 시작 페이지 유형 표시(0.25.64) | ec51436 |
| 2026-11-29 | - | ☰ 덱 목록을 세 편집기에서 같게 · "새 덱…" 하나(0.25.63) | e81ca28 |
| 2026-11-29 | - | 종류 이름을 슬라이드·시트·페이지로 · 홈 ＋ 새 페이지(0.25.62) | b82276f |
| 2026-11-29 | - | 페이지: 배율을 바꾸면 쪽 나눔을 처음부터 다시 잰다(150% → 100% 뒤 다단 배치가 달라지던 것) | bfa8277 |
| 2026-11-29 | - | 페이지: 단 사이 구분선(columns.line · [단] 메뉴 · 인쇄 · DOCX w:sep 왕복) | 592a738 |
| 2026-11-29 | - | 페이지: 다단 표의 머리글 행 되풀이 · 머리글 칸을 고치면 사본도 따라 바뀜(1단 쪽 넘김 사본 포함) | d10c451 |
| 2026-11-29 | - | 페이지: 구역 나누기 블록은 늘 한 단(표시 줄이 본문 너비 · 다단 → 다단에서도 단 균형) | 5692aa7 |
| 2026-11-29 | - | 페이지: 구역 나누기로 끝나는 다단 구역의 마지막 쪽에서 단 높이를 고르게 | ea33a0e |
| 2026-11-29 | - | 페이지: 다단 구역의 표를 단 경계에서 행 단위로 나눔 · 인쇄·PDF(화면 그대로)를 모든 문서에서 쪽 사본 방식으로(DP-P24) | d128c66 |
| 2026-11-29 | - | 다시 읽는 사이 저장까지 끝난 편집이 화면에서 덮이던 것(NexaDoc.readMark · 세 편집기) · 요청 패널은 판을 먼저 읽음 · 배포 상태 읽기 재시도 | 45ab5ae |
| 2026-11-29 | - | 페이지: 쪽 사본 인쇄를 그 쪽에 보이는 블록·층만 복제 | 42c6ba4 |
| 2026-11-28 | - | 페이지: 인쇄 뒤 화면 매체로 돌아올 때까지 쪽 나눔을 쉬고 돌아온 뒤 다시 잰다 | 4904aa8 |
| 2026-11-28 | - | 페이지: 다단 구역이 있는 문서의 인쇄·PDF(화면 그대로)를 화면과 같게(쪽 사본 방식 · PG-110 2단계 · DP-P23) | 18ee2f7 |
| 2026-11-28 | - | 시트 선택 표시(상자가 격자선 위에 · 범위는 테두리 하나 + 기준 칸 구멍 · 놓친 mouseup 에 선택이 늘던 것) · 페이지 인쇄는 쪽 나누기 블록만 쪽을 넘김 | 1f65693 |
| 2026-11-28 | - | 페이지: 다단 구역에서 각주가 달린 문단도 단 경계에서 나눈다 | 12cddaa |
| 2026-11-28 | - | 페이지: 다단 구역의 문단을 단 경계에서 나눈다(PG-101 2차 · DP-P22) | aedf9a4 |
| 2026-11-28 | - | 슬라이드 고르기·화살표·범위 고르기를 공용 기준 함수로(여럿 중 하나 누르면 그것만) · 지워진 문서로 나가던 변경 목록·검사 요청의 404(?gone=ok) | e4d6b07 |
| 2026-11-28 | - | 원장 재생 검사가 백업 이름 중복을 따로 알림(backup.dup) | 1f9d185 |
| 2026-11-28 | - | 연달아 저장하면 백업 이름이 겹쳐 앞 백업을 덮던 결함(ledger.backup_name) · 시트 수식 조각 미리 보기 보강 | 4506710 |
| 2026-11-28 | - | 다시 읽기 직전에 지워진 문서는 404 대신 '없어졌다'로(?gone=ok · 세 편집기) · 슬라이드 끌기·글 편집 실행 취소 기록도 공용 모듈로 | eda2d10 |
| 2026-11-28 | - | 실행 취소·다시 실행 공용 모듈 NexaDoc.history(세 편집기) · 상태 파일 읽기 재시도 procutil.read_json(e4 간헐 후보 수정) | 05426bf |
| 2026-11-28 | - | 페이지 편집기에 실시간 연결(밖의 저장 즉시 반영 · 함께 보는 사람 칩·문단 띠 · 지워지면 연결 끊기) | 016e80d |
| 2026-11-28 | - | 시트: 다시 읽는 사이 옮긴 선택을 옛 칸으로 되돌리지 않음 · 읽는 사이 편집이 덮일 수 있던 틈 | 3276734 |
| 2026-11-28 | - | 페이지 편집기도 공용 밖의 변경 따라가기 NexaDoc.follower(세 편집기 같은 기준) + 문서(0.25.41) | 01f5482 |
| 2026-11-28 | - | 밖의 변경 따라가기 공용 모듈 NexaDoc.follower(슬라이드·시트) · 주소 해시의 덱이 목록에 없을 때 알림 | c7e9da6 |
| 2026-11-28 | - | 슬라이드 끌기 수식키를 공용 기준으로(Shift = 한 축 · Ctrl = 격자 끄기 · 도형 Shift 비율) · 요청 id 겹침 고침 | d8cdc98 |
| 2026-11-27 | - | 공용 저장 nexa-doc(페이지·시트·슬라이드) · 개체 조작 nexa-objects(페이지 개체·시트 그림) · 다시 읽기 직전 판 확인 | 8d74ae8 |
| 2026-11-27 | - | 지운 덱을 다시 읽어 404 나던 것 고침(판 "0" 판정) + 문서(DR-P14 같은 기준 하나 · PG-112) | 0491ebe |
| 2026-11-27 | - | 다시 읽기 사이 편집 유실 고침(시트·슬라이드) · 지운 덱 404 · 시트 먼 행 그리기 · 수식 줄 Esc · 간헐 실패 대기 방식 + reloadrace_test + 문서 | d2223db |
| 2026-11-27 | - | 시트 축소 배율에서 선택 상자 어긋남 고침(measureGrid) · deck_test 실패 덤프 + 문서 | 577d22e |
| 2026-11-27 | - | 공용 요청 패널 nexa-reqpanel(페이지·시트) · 시트 틀 고정(engine-request #28) · smoke 환경 오류 재시도 + 문서 | ea99d2a |
| 2026-11-27 | - | 공용 글자 서식 단추 nexa-format.js · 낱말 풀이 표 · 현행화 어긋남 6건 수정(가져오기 경고 · --blocks 개체 · pageflowui 기본 · 4단 · 안내 문구) | c0be3a7 |
| 2026-11-27 | - | 문서 전체 현행화(기능·API·시험·CHANGELOG·STATUS·design·decisions·TODO) | 55747ac |
| 2026-11-27 | PG-108 | 슬라이드 글 편집 중 서식 줄(굵게·기울임·밑줄·취소선·첨자·강조 색·형광) · opsave 판정 시점 고정 · 아침 보고 | 4975c27 |
| 2026-11-27 | PG-022 PG-103 PG-108 | 새 문서 창 세 종류(템플릿 + 파일 가져오기) · 시작용 내용·PowerPoint 가져오기 API · Word 도형·글 상자 → 개체 · 슬라이드 표 칸 nexa-text | c2ac0b9 |
| 2026-11-27 | PG-101 PG-108 | 다단 1차(구역·단 나누기 · DOCX w:cols) · 인쇄 준비 보강 · 템플릿 각주 예시 · 슬라이드 글 편집 nexa-text · 시험 서버 누수 정리 | 78a652f |
| 2026-11-26 | PG-102 PG-103 PG-081 PG-105 PG-054 | 실시간 쪽 나눔 · 도형·글 상자 · AI 요청 패널 · 각주 · 인쇄 = 화면 쪽 나눔 · 덱 전환 저장 경합 · 엑셀 가져오기 · `import_docx --blocks` | aa5e2c5 |
| 2026-11-26 | PG-090 | 페이지 문서 숨김 해제(기본 켬 · DR-P13) · DOCX 내보내기 파일 잠금 재시도 | 5189d9a |
| 2026-11-26 | PG-042 | 페이지 편집기 확대·축소(폭 맞춤·50~200%)·글자 수 | 45d7d5e |
| 2026-11-26 | PG-100 | 아침 보고 · 결정 기록 DP-P07~P14·D-P04·D-P05 · 2단계 설계 메모 | 86cd7cc |
| 2026-11-26 | PG-082 | 밖의 변경 뒤 실행 취소 · 표 칸 초점 · 임시 폴더 재시도 | 2c08706 |
| 2026-11-26 | PG-082 | 밖의 변경 따라가기 | 9740cb8 |
| 2026-11-26 | PG-090 | 문단 음영 · pages.md | cf3c412 |
| 2026-11-26 | PG-082 | 작업 저장 차단 · 배치용 표 2단 · 해설지 템플릿 · collab_sim 페이지 덱 | f437f35 |
| 2026-11-26 | PG-043 PG-051 PG-104 PG-106 | 서식 · 링크 · 찾기 · 칸 합치기 · 윗주 · Word 가져오기 | 38c2db4 |
| 2026-11-26 | PG-061 PG-070 PG-021 | Chrome PDF · 템플릿 토큰 · 첫 문서 페이지 · 홈 단추 | 95e851d |
| 2026-11-26 | PG-010 PG-022 PG-023 PG-040~042 PG-051~053 PG-060~062 PG-070 PG-080 | 공용 뼈대 · 새 문서 대화 상자 · 페이지 편집기 · 표 · 그림 · DOCX/PDF · 템플릿 · 병합·diff | a890c88 |
| 2026-11-26 | PG-001~003 PG-030~032 | 무인 체계 · nexa-text 모델·입력·한글 조합 시험 | 1b1dfb6 |
| 2026-11-25 | PG-004 | 설계·결정·백로그 · `/autodev` | 5d8e3c0 |
