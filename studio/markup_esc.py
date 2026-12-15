# -*- coding: utf-8 -*-
"""슬라이드 글 표기 막기 - 밖에서 온 글이 서식 표기(** == __ ~~ [[ ]] ^{ _{ *기울임* {page})로 읽히지 않게 (PG-183).

막음 규칙은 render.js Render.markEsc · Render.markUnesc 와 같다(한쪽을 고치면 다른 쪽도). 의존 모듈이 없다 -
서버가 들이는 clip_paste 는 common(작업 공간을 찾는다)을 들이지 않으므로 규칙을 이 파일 하나에 두고 common · clip_paste · import_doc 이 같이 쓴다.
"""
import re

_PAIR = re.compile(r"(=(?==)|_(?=[_{])|~(?=~)|\[(?=\[)|\](?=\])|\^(?=\{))")
_ZW = re.compile("[\u200a\u200b]")


def mark_esc(t):
    """글 → 표기로 읽히지 않는 글.
    별(*) 뒤에는 아주 좁은 공백(U+200A) - 기울임 표기는 '별 바로 뒤가 공백이 아닐 때'만 읽히고 폭 없는 공백(U+200B)은 공백이 아니라 `*\\u200b*` 가 기울임이 된다.
    나머지 겹친 표기 글자(== __ ~~ [[ ]] ^{ _{)와 {page} 는 사이에 폭 없는 공백(U+200B)."""
    t = str("" if t is None else t).replace("*", "*\u200a")
    t = _PAIR.sub("\\1\u200b", t)
    return t.replace("{page}", "{\u200bpage}")


def mark_unesc(t):
    """mark_esc 와 표기 생성(기울임 앞뒤 · 조각 경계의 U+200B)이 넣은 막음 글자를 뺀다 - 편집 상자 · 복사 글에 보이지 않게.
    별 뒤 U+200A 를 먼저 떼고 남은 U+200A · U+200B 를 모두 지운다(글에 원래 있던 두 글자도 같이 빠진다)."""
    return _ZW.sub("", str("" if t is None else t).replace("*\u200a", "*"))
