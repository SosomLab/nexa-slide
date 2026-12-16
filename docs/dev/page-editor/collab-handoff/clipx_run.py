# 시나리오 단독 1회씩 - editor_ui_test 의 fixture · 서버(5667) 그대로. 인자 = 시나리오 이름들
import importlib.util, subprocess, sys, time, urllib.request, re
sys.stdout.reconfigure(encoding="utf-8")
import pathlib
# T = 이 파일이 든 worktree 의 시험 - 다른 worktree 에서 돌려도 그 판 코드로(전에는 page-collab 경로 고정이라 다른 worktree 실행이 모두 page-collab 코드였음)
T = str(pathlib.Path(__file__).resolve().parents[4] / "studio" / "tests")
sp = importlib.util.spec_from_file_location("eut", T + r"\editor_ui_test.py")
E = importlib.util.module_from_spec(sp); sys.path.insert(0, T); sp.loader.exec_module(E)  # noqa: E702
NAMES = sys.argv[1:] or ["common_test"]
E.fixture()
srv = subprocess.Popen([sys.executable, str(E.STUDIO / "server.py"), "--workspace", str(E.WS), "--port", str(E.PORT)], env=E.ENV, cwd=str(E.WS), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{E.PORT}/api/decks", timeout=2).read(); break
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    for k, nm in enumerate(NAMES):
        t0 = time.time()
        r = subprocess.run(["node", T + r"\smoke.js", T + r"\scenarios\\" + nm + ".json"], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=T)
        res = [l for l in r.stdout.splitlines() if l.startswith(("OK", "FAIL", "## RESULT"))]
        print(f"== {nm} rc={r.returncode} {time.time() - t0:.1f}초")
        for l in res:
            print("  ", l[:2500])
finally:
    srv.terminate()
    try:
        srv.wait(5)
    except subprocess.TimeoutExpired:
        srv.kill()
