# -*- coding: utf-8 -*-
"""시험이 띄운 server.py 가 정말 떴는지 - 남은 옛 서버에 붙어 진행하지 않게(2026-12-08: 중단한 pageui 의 서버가 5667 을 쥐어,
새 서버는 포트를 못 잡고 끝났는데 시험은 옛 서버에 붙어 돌았다).

- `port_busy(port)` - 띄우기 전에 이미 누가 듣고 있으면 True(그 자리에서 실패로 드러낸다).
- `wait_up(proc, url, tries=60)` - 기다리는 동안 proc.poll() 이 None 이 아니면(새 서버가 끝남) 바로 (False, 이유) · 응답하면 (True, "").
"""
import socket
import time
import urllib.request


def port_busy(port, host="127.0.0.1"):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, int(port))) == 0


def wait_up(proc, url, tries=60, every=0.5):
    for _ in range(tries):
        rc = proc.poll()
        if rc is not None:
            return False, f"새 서버가 끝남(rc {rc}) - 포트를 못 잡았거나 시작 오류"
        try:
            urllib.request.urlopen(url, timeout=2).read()
            if proc.poll() is None:
                return True, ""
        except Exception:  # noqa: BLE001
            pass
        time.sleep(every)
    return False, f"{tries * every:.0f}초 안에 응답 없음"
