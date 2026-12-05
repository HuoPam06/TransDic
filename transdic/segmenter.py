"""Tach van ban thanh tung cau de dich, giu nguyen dinh dang goc.

Model NMT nho dich tung cau chinh xac hon nhieu so voi dich ca doan dai,
va viec tach cau con cho phep hien ket qua dan dan ra giao dien.
"""

from __future__ import annotations

import re

# Cac tu viet tat khong danh dau ket thuc cau.
_ABBREVIATIONS = {
    # tieng Anh
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "vs", "etc", "eg", "ie",
    "no", "fig", "figs", "al", "inc", "ltd", "co", "corp", "dept", "est",
    "approx", "min", "max", "avg", "vol", "ch", "sec", "art", "para", "ref",
    "eq", "cf", "ca", "ed", "eds", "pp", "p", "jan", "feb", "mar", "apr",
    "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec", "mt", "ft",
    "kg", "km", "cm", "mm", "ml", "hr", "hrs", "secs", "yr", "yrs",
    "p.m", "a.m", "u.s", "u.k", "e.g", "i.e", "ph.d", "b.sc", "m.sc",
    "approx", "esp", "incl", "excl", "assoc", "bros", "mfg", "univ",
    # tieng Viet
    "tp", "ths", "ts", "gs", "pgs", "nxb", "tr", "q", "h", "tx", "tt",
}

# Dau ket thuc cau + phan duoi theo sau (ngoac kep, dau ngoac) + khoang trang.
_BOUNDARY = re.compile(r"([.!?\u2026]+[\"')\]\u201d\u2019]*)(\s*)")

# Tim tu ngay truoc dau cham de kiem tra viet tat.
_WORD_BEFORE = re.compile(r"([^\W\d_][\w.\-]*)$", re.UNICODE)

TEXT = "text"
SEP = "sep"

# Ky tu mo dau mot cau moi khi khong co khoang trang phia truoc.
_OPENERS = "\"'([\u201c\u2018"


def _split_line(line: str) -> list[tuple[str, str]]:
    """Tach mot dong thanh cac doan (loai, noi dung).

    Xu ly ca truong hop van ban copy tu PDF khong co dau cach sau dau cham:
    "practice.This is" van duoc tach thanh hai cau.
    """
    if not line:
        return []

    segments: list[tuple[str, str]] = []
    start = 0

    for match in _BOUNDARY.finditer(line):
        punct_end = match.end(1)
        gap = match.group(2)
        word_match = _WORD_BEFORE.search(line[: match.start(1)])
        token = word_match.group(1).rstrip(".").lower() if word_match else ""

        # "Dr." / "e.g." / "TP." khong phai ket thuc cau.
        if token in _ABBREVIATIONS:
            continue
        # Chu cai viet tat ten rieng: "J. Smith"
        if len(token) == 1 and token.isalpha():
            continue
        # So thu tu dau dong: "1. Muc mot"
        if token.isdigit() and not line[: match.start(1)].strip():
            continue

        if not gap:
            # Khong co khoang trang: chi tach khi cau moi bat dau bang chu hoa.
            following = line[match.end() : match.end() + 1]
            if not following or not (
                following.isupper() or following in _OPENERS
            ):
                continue

        chunk = line[start:punct_end]
        if chunk.strip():
            segments.append((TEXT, chunk))
        elif chunk:
            segments.append((SEP, chunk))
        segments.append((SEP, gap))
        start = match.end()

    if start < len(line):
        rest = line[start:]
        segments.append((TEXT, rest) if rest.strip() else (SEP, rest))

    return segments


def split_segments(text: str) -> list[tuple[str, str]]:
    """Chia van ban thanh danh sach (loai, noi dung), giu nguyen moi ky tu.

    Ghep lai toan bo noi dung se ra dung van ban goc.
    """
    if not text:
        return []

    segments: list[tuple[str, str]] = []
    for index, line in enumerate(text.split("\n")):
        if index:
            segments.append((SEP, "\n"))
        segments.extend(_split_line(line))
    return segments


def is_translatable(chunk: str) -> bool:
    """Doan co chu cai that su moi can dich (bo qua so, ky hieu, khoang trang)."""
    return any(ch.isalpha() for ch in chunk)


def join_segments(segments: list[tuple[str, str]]) -> str:
    return "".join(chunk for _, chunk in segments)
