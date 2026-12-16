# -*- coding: utf-8 -*-
"""헤드리스 Chrome 이 찍은 그림(/api/clip-png)에서 '찍기 실패' 표식을 읽는다 - 표준 라이브러리만(서버는 Pillow 에 기대지 않는다).

화면(page.js shotMark · slide.html shotMark)은 그릴 것이 없을 때(쪽 · 장 번호가 범위 밖 · 쪽 사본 · 슬라이드를 그리지 못함)
흰 판 위 화면 왼쪽 위(0, 0)에 CSS 1px 칸 세 개를 가로로 남긴다. --screenshot 은 그림만 돌려주므로(제목 · DOM 을 못 읽는다)
Chrome 을 한 번 더 띄우지 않고 그 그림의 첫 줄 픽셀로 결과를 받는다.
  칸 0 = (78, 88, 83)              표식("NXS")
  칸 1 = (종류, 165, 90)           종류 40 = 범위 밖 · 120 = 그리지 못함
  칸 2 = (hi*4+2, lo*4+2, 128)     전체 쪽 · 장 수 = hi*64 + lo(0 ~ 4095 · 4 간격이라 ±1 이 흔들려도 읽힌다)
표식이 없으면(정상 그림 · 표식을 남기지 않는 옛 화면) None - 그 그림을 그대로 쓴다. 표식이 실제 내용과 겹칠 확률은 무시할 만하다(세 칸 색이 모두 맞아야).
"""
import struct
import zlib

MAGIC = (78, 88, 83)
KIND = {40: "range", 120: "err"}
TOL = 4  # 색 허용 오차(색 관리 · 반올림)


def first_row(data, upto):
    """PNG 바이트 → 첫 줄 앞쪽 upto 픽셀의 [(r, g, b, a)] | None(PNG 아님 · 8비트 RGB/RGBA 가 아님 · 인터레이스 · 깨짐).
    첫 줄은 위 줄이 0 이라 다섯 필터 모두 왼쪽 픽셀만 보면 풀린다(Up = 그대로 · Average = 왼쪽 절반 · Paeth = 왼쪽)."""
    if not isinstance(data, (bytes, bytearray)) or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, idat, ihdr = 8, [], None
    try:
        while pos + 8 <= len(data):
            ln, typ = struct.unpack(">I4s", data[pos:pos + 8])
            body = data[pos + 8:pos + 8 + ln]
            pos += 12 + ln
            if typ == b"IHDR":
                ihdr = struct.unpack(">IIBBBBB", body[:13])
            elif typ == b"IDAT":
                idat.append(bytes(body))
            elif typ == b"IEND":
                break
        if not ihdr or not idat:
            return None
        w, _h, depth, ctype, _c, _f, inter = ihdr
        if depth != 8 or ctype not in (2, 6) or inter != 0:
            return None
        bpp = 4 if ctype == 6 else 3
        n = max(0, min(int(upto), w))
        raw = zlib.decompressobj().decompress(b"".join(idat), 1 + n * bpp)
    except (struct.error, zlib.error, ValueError):
        return None
    if len(raw) < 1 + n * bpp:
        return None
    ft, row = raw[0], bytearray(raw[1:1 + n * bpp])
    if ft > 4:
        return None
    for i in range(len(row)):
        left = row[i - bpp] if i >= bpp else 0
        if ft in (1, 4):  # Sub · Paeth(위 · 왼쪽 위가 0 이면 예측 = 왼쪽)
            row[i] = (row[i] + left) & 255
        elif ft == 3:  # Average
            row[i] = (row[i] + left // 2) & 255
    return [tuple(row[i * bpp:i * bpp + 3]) + ((row[i * bpp + 3],) if bpp == 4 else (255,)) for i in range(n)]


def read_mark(data, scale=1):
    """그림의 표식 → {"kind": "range" | "err", "total": 수} | None. scale = 찍을 때의 --force-device-scale-factor(CSS 1px = scale 픽셀 - 칸 가운데를 읽는다)."""
    s = max(1, int(scale or 1))
    px = first_row(data, 3 * s)
    if not px or len(px) < 3 * s:
        return None
    c0, c1, c2 = (px[i * s + s // 2] for i in range(3))
    near = lambda v, want: abs(v - want) <= TOL  # noqa: E731
    if not all(near(v, m) for v, m in zip(c0[:3], MAGIC)) or c0[3] < 250:
        return None
    if not (near(c1[1], 165) and near(c1[2], 90) and near(c2[2], 128)):
        return None
    kind = next((k for v, k in KIND.items() if near(c1[0], v)), None)
    if not kind:
        return None
    total = (round((c2[0] - 2) / 4) & 63) * 64 + (round((c2[1] - 2) / 4) & 63)
    return {"kind": kind, "total": total}


def reason(mark, unit, no):
    """표식 → 사용자에게 보일 까닭 한 줄(화면 흰 판의 글과 같은 말). unit = "page"(쪽) | "slide"(장) · no = 요청한 번호(1부터)."""
    if not mark:
        return None
    if mark["kind"] == "range":
        u = "쪽" if unit == "page" else "장"
        return f"{no}{u}이 없습니다(전체 {mark['total']}{u})"
    return "쪽 사본을 만들지 못했습니다" if unit == "page" else "슬라이드를 그리지 못했습니다"
