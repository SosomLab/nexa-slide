"""같은 바이트의 파일 찾기(0.26.74 · 용량 1차) - 그림을 저장하기 전에 같은 폴더에 바이트가 같은 파일이 있으면 그 파일을 다시 쓴다.

쓰는 곳: server.py 그림 올리기(api_post_image) · PowerPoint 도형 붙여넣기 안 그림(api_post_clip_paste) · Word 그림(api_post_clip_file) ·
다이어그램 PNG(api_post_mermaid - .mmd 짝까지 같을 때만 · accept). 새 파일일 때의 이름 규칙은 부르는 쪽 그대로다.

폴더 전체를 매번 해시하지 않는다: 크기가 같은 파일만 후보로 삼고, 후보의 sha256 은 (경로 · 크기 · mtime)으로 프로세스 안에 기억한다(_SHA).
기억한 해시가 다르면 그 후보는 읽지 않고, 그 밖의 후보는 읽어 바이트를 직접 견준다(기억이 낡았을 때도 틀린 파일을 주지 않게).
"""
import hashlib
import os
import threading
from collections import OrderedDict
from pathlib import Path

_SHA, _LOCK, _KEEP = OrderedDict(), threading.Lock(), 2048  # (경로, 크기, mtime_ns) → sha256 · 오래된 것부터 버린다


def _known(key):
    with _LOCK:
        h = _SHA.get(key)
        if h is not None:
            _SHA.move_to_end(key)
        return h


def _remember(key, h):
    with _LOCK:
        _SHA[key] = h
        while len(_SHA) > _KEEP:
            _SHA.popitem(last=False)


def same_bytes_path(folder, data, suffix=None, accept=None):
    """folder 바로 아래에서 data 와 바이트가 같은 파일의 경로(Path) 또는 None.
    suffix(예: ".png")를 주면 확장자가 같은 파일만(대소문자 무시) · 숨김(.으로 시작) 파일은 보지 않는다 · accept(경로) 가 False 면 그 후보는 건너뛴다.
    여럿이면 이름 차례로 첫 것(같은 입력에 늘 같은 답). 폴더가 없거나 읽지 못하면 None(부르는 쪽이 전처럼 새로 쓴다)."""
    n = len(data)
    if not n:
        return None
    suffix = (suffix or "").lower()
    cands = []
    try:
        with os.scandir(folder) as it:
            for e in it:
                if e.name.startswith(".") or suffix and not e.name.lower().endswith(suffix):
                    continue
                try:
                    if not e.is_file(follow_symlinks=False):
                        continue
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                if st.st_size == n:
                    cands.append((e.name, st.st_mtime_ns))
    except OSError:
        return None
    if not cands:
        return None
    want = hashlib.sha256(data).digest()
    for name, mt in sorted(cands):
        p = Path(folder) / name
        key = (str(p), n, mt)
        h = _known(key)
        if h is not None and h != want:  # 기억한 해시가 다르면 읽지 않는다
            continue
        try:
            b = p.read_bytes()
        except OSError:
            continue
        if h is None:
            _remember(key, hashlib.sha256(b).digest())
        if b != data:
            continue
        if accept is None or accept(p):
            return p
    return None
