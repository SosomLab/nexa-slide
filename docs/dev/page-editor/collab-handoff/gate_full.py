# 부하 기준(사용자 결정 2026-12-07 - CPU 조건 뺌): 다른 저장소 pytest 가 없을 때만 full 시작.
# 2시간이 넘으면 그대로 시작하고 '부하 중' 으로 적는다. 30초마다 한 줄 기록(gate.log).
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SP = Path(__file__).resolve().parent
LOG = SP / "gate.log"
TREE = Path(r"D:\Projects\kiros33\nexa-slide\.claude\worktrees\page-collab")
PY = Path.home() / ".pyenv/pyenv-win/versions/3.10.5/python.exe"
PS = ("$m=@(Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object { $_.CommandLine -like '*m4plan*pytest*' }).Count; "
      "$c=(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average; \"$m $c\"")


def probe():
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", PS], capture_output=True, text=True, timeout=60).stdout.split()
        return int(out[0]), float(out[1])
    except Exception:
        return -1, 100.0


def log(s):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + s + "\n")


t0, calm, why = time.time(), None, ""
while True:
    m, c = probe()
    ok = (m == 0) or (c < 30)
    if ok:
        calm = calm or time.time()
    else:
        calm = None
    log(f"pytest={m} cpu={c:.0f} calm={0 if not calm else int(time.time() - calm)}s")
    if m == 0:
        why = "다른 저장소 pytest 없음"
        break
    if time.time() - t0 >= 7200:
        why = "2시간 넘음 - 부하 중"
        break
    time.sleep(30)
log(f"START full ({why}) · 기다림 {int(time.time() - t0)}s")
print(f"gate: {why} · wait {int(time.time() - t0)}s", flush=True)
import os  # noqa: E402
env = dict(os.environ)
if "--lanes1" in sys.argv:  # editor_ui 갈래를 동시에 말고 차례로(NEXA_TEST_LANES=1 - 시나리오 · 기대값 · 시간 상한 그대로)
    env["NEXA_TEST_LANES"] = "1"
    log("NEXA_TEST_LANES=1")
r = subprocess.run([str(PY), "studio/tests/verify.py", "--level", "full"], cwd=str(TREE), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
out = r.stdout + r.stderr
(SP / "full83.log").write_text(out, encoding="utf-8")
m, c = probe()
log(f"END full · 끝날 때 pytest={m} cpu={c:.0f}")
print("\n".join(out.strip().splitlines()[-12:]))
print(f"end: pytest={m} cpu={c:.0f}")
