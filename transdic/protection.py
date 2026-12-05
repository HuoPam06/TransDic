"""Bao ve cac span khong duoc dich va tien ich hau xu ly van ban.

Cac span nhu so, URL, email, duong dan, code, ten bien/ham va tu viet tat
duoc thay bang token QX0ZQ truoc khi dich, roi khoi phuc sau khi dich.
Token QX..ZQ co 3-gram khac nhau giua cac chi so nen song sot tot voi
no_repeat_ngram_size=3; XQZ..XQZ bi tach trong cung dieu kien.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# Token co the bi model chen khoang trang: "QX 3 ZQ".
# Dang QX0ZQ co 3-gram khac nhau giua cac chi so, nen song sot voi
# no_repeat_ngram_size=3 (XQZ0XQZ bi tach thanh "XQ Z1X QZ").
# Van doc duoc token XQZ..XQZ cu de tuong thich.
TOKEN_RE = re.compile(
    r"(?:QX\s*(\d{1,6})\s*ZQ|XQZ\s*(\d{1,6})\s*XQZ)", re.IGNORECASE
)


def _token_index(match: re.Match) -> int:
    return int(match.group(1) or match.group(2))

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_MULTI_SPACE = re.compile(r"[ \t]{2,}")
_BIDI_CONTROL = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]")

# Tu viet tat in hoa pho bien khong nen bao ve (tranh giu nguyen "THE", "AND"...).
_ACRONYM_STOP = {
    "THE", "AND", "FOR", "NOT", "YOU", "ALL", "ARE", "BUT", "CAN", "HAS",
    "WAS", "ONE", "OUR", "OUT", "USE", "VIA", "WHO", "WHY", "HOW", "ITS",
    "MAY", "NEW", "NOW", "SEE", "TWO", "WAY", "ANY", "DAY", "GET", "GOT",
    "MAN", "OWN", "SAY", "SHE", "TOO", "TRY", "YES", "OFF", "PER", "DUE",
    "ETC", "VS", "FIG", "TAB", "TBD", "N/A",
}


@dataclass
class TokenEntry:
    token: str
    original: str
    replacement: str
    kind: str = "literal"  # "literal" hoac "glossary"


@dataclass
class TokenTable:
    """Bang token dung chung cho ca mot lan dich (literal + glossary)."""

    entries: list[TokenEntry] = field(default_factory=list)

    def add(self, original: str, replacement: str | None = None, kind: str = "literal") -> str:
        token = f"QX{len(self.entries)}ZQ"
        self.entries.append(
            TokenEntry(
                token=token,
                original=original,
                replacement=original if replacement is None else replacement,
                kind=kind,
            )
        )
        return token

    def ids_in(self, text: str) -> set[int]:
        return {_token_index(m) for m in TOKEN_RE.finditer(text)}

    def missing(self, text: str, ids: set[int] | None = None) -> list[int]:
        present = self.ids_in(text)
        expected = ids if ids is not None else set(range(len(self.entries)))
        return sorted(expected - present)

    def restore(self, text: str) -> str:
        """Khoi phuc token theo chi so, ke ca khi model dao thu tu token."""
        if not self.entries:
            return text

        out: list[str] = []
        pos = 0
        for match in TOKEN_RE.finditer(text):
            index = _token_index(match)
            if not (0 <= index < len(self.entries)):
                continue
            entry = self.entries[index]
            out.append(text[pos:match.start()])

            current = "".join(out)
            prev = current[-1] if current else ""
            following = text[match.end():match.end() + 1]

            # Model doi khi dat dau cham truoc token thuat ngu o cuoi cau.
            if entry.kind == "glossary" and prev == "." and (
                not following or following.isspace()
            ):
                current = current[:-1]
                out = [current]
                prev = current[-1] if current else ""

            if prev and prev.isalnum() and entry.replacement[:1].isalnum():
                out.append(" ")
            out.append(entry.replacement)
            if following and following.isalnum() and entry.replacement[-1:].isalnum():
                out.append(" ")
            pos = match.end()

        out.append(text[pos:])
        # Khong gop khoang trang o day: phan da khoi phuc co the la code block
        # hoac duong dan can giu nguyen dinh dang.
        return "".join(out)


@dataclass
class LiteralProtection:
    text: str
    token_ids: set[int]


class LiteralProtector:
    """Tim va thay cac span khong duoc dich bang token."""

    # Thu tu khong quan trong: span dai nhat luon thang khi chong lan.
    PATTERNS: list[tuple[str, re.Pattern]] = [
        ("fenced_code", re.compile(r"(?:```|~~~)[^\n]*\n.*?(?:```|~~~)", re.S)),
        ("inline_code", re.compile(r"`[^`\n]+`")),
        ("url", re.compile(r"(?:https?://|ftp://|www\.)[^\s<>\"'`)\]]+", re.I)),
        ("email", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
        ("win_path", re.compile(r"(?<![\w])(?:[A-Za-z]:\\|\\\\)[^\s<>\"|?*]+")),
        ("unix_path", re.compile(r"(?<![\w])(?:\.{1,2}/|/)[^\s<>\"'`]+")),
        (
            "rel_path",
            re.compile(
                r"(?<![\w])(?:[\w.-]+[\\/])+[\w.-]+\.(?:py|js|ts|tsx|jsx|java|cpp|cc|"
                r"c|h|hpp|cs|json|yaml|yml|md|txt|xml|html|css|sql|sh|bat|ps1|log|"
                r"ini|cfg|toml|gradle|properties)(?![\w])",
                re.I,
            ),
        ),
        ("call", re.compile(r"(?<![\w.])[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\(\)")),
        ("camel", re.compile(r"(?<![\w])[a-z]+(?:[A-Z][a-z0-9]*)+(?![\w])")),
        ("snake", re.compile(r"(?<![\w])[A-Za-z]\w*_[A-Za-z0-9_]+(?![\w])")),
        (
            "acronym",
            re.compile(r"(?<![\w])[A-Z][A-Z0-9]*(?:[/&+-][A-Z0-9]+)*(?![\w])"),
        ),
        ("time", re.compile(r"(?<![\w])\d{1,2}:\d{2}(?::\d{2})?(?![\w])")),
        ("number", re.compile(r"(?<![\w])\d+(?:[.,]\d+)*(?:%|‰)?(?![\w])")),
    ]

    def protect(self, text: str, table: TokenTable) -> LiteralProtection:
        candidates: list[tuple[int, int, str]] = []

        for name, pattern in self.PATTERNS:
            for match in pattern.finditer(text):
                if name == "acronym":
                    if match.group(0).upper() in _ACRONYM_STOP:
                        continue
                    if len(match.group(0)) < 2:
                        continue
                if name == "number" and _is_list_marker(text, match):
                    continue
                candidates.append((match.start(), match.end(), name))

        # Cụm dài nhất thắng; cùng độ dài thì vị trí sớm hơn thắng.
        candidates.sort(key=lambda c: (-(c[1] - c[0]), c[0]))
        chosen: list[tuple[int, int, str]] = []
        for candidate in candidates:
            start, end, _ = candidate
            if all(end <= s or start >= e for s, e, _ in chosen):
                chosen.append(candidate)

        chosen.sort(key=lambda c: c[0])
        if not chosen:
            return LiteralProtection(text, set())

        pieces: list[str] = []
        token_ids: set[int] = set()
        last = 0
        for start, end, _ in chosen:
            pieces.append(text[last:start])
            token = table.add(text[start:end], kind="literal")
            token_ids.add(len(table.entries) - 1)
            pieces.append(token)
            last = end
        pieces.append(text[last:])
        return LiteralProtection("".join(pieces), token_ids)


def _is_list_marker(text: str, match: re.Match) -> bool:
    """So thu tu dau dong ("1. ", "2) ") khong phai so can bao ve."""
    line_start = text.rfind("\n", 0, match.start()) + 1
    if text[line_start:match.start()].strip():
        return False
    after = text[match.end():match.end() + 2]
    return after[:1] in ".)" and after[1:2].isspace()


def basic_normalize(text: str) -> str:
    """NFC, xuong dong thong nhat, bo ky tu dieu khien."""
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return _CONTROL.sub("", text)


def collapse_whitespace(text: str) -> str:
    """Gop khoang trang thua nhung giu thut le dau dong va xuong dong."""
    lines: list[str] = []
    for line in text.split("\n"):
        indent = line[: len(line) - len(line.lstrip(" \t"))]
        body = _MULTI_SPACE.sub(" ", line[len(indent):])
        lines.append((indent + body).rstrip(" \t"))
    return "\n".join(lines)


def has_translatable_text(text: str) -> bool:
    """Con chu cai that su sau khi bo token bao ve hay khong."""
    return any(ch.isalpha() for ch in TOKEN_RE.sub("", text))


def clean_output(text: str) -> str:
    """Bo ky tu dieu huong BIDI va khoang trang thua o dau/cuoi."""
    text = _BIDI_CONTROL.sub("", text)
    return _MULTI_SPACE.sub(" ", text).strip()


def fix_punctuation(text: str) -> str:
    """Sua khoang trang quanh dau cau; token da bao ve URL/so nen an toan."""
    text = re.sub(r"[ \t]+([,.;:!?])", r"\1", text)
    text = re.sub(r"([,;:])(?=[^\s\d])", r"\1 ", text)
    text = re.sub(r"\(\s+", "(", text)
    text = re.sub(r"\s+\)", ")", text)
    # "...": giu nguyen dau ba cham; chi gop hai dau cham lien nhau.
    text = re.sub(r"(?<!\.)\.\.(?!\.)", ".", text)
    return _tidy_spaces(text)


def match_initial_case(source: str, translated: str) -> str:
    """Viet hoa dau cau theo cau nguon; bo qua token/so o dau."""
    first_source = _first_alpha(source)
    if not first_source or not first_source.isupper():
        return translated

    token_spans = [(m.start(), m.end()) for m in TOKEN_RE.finditer(translated)]
    for index, char in enumerate(translated):
        if char.isspace():
            continue
        # Neu cau bat dau bang token, khong viet hoa tu giua cau.
        if any(start <= index < end for start, end in token_spans):
            return translated
        if not char.isalpha():
            return translated
        return translated[:index] + char.upper() + translated[index + 1:]
    return translated


def capitalize_after_restore(source: str, translated: str, table: TokenTable) -> str:
    """Viet hoa dau cau sau khi da khoi phuc token.

    Bo qua neu cau bat dau bang literal (URL, code, so...) de khong sua nham.
    """
    first_source = _first_alpha(source)
    if not first_source or not first_source.isupper():
        return translated

    start = len(translated) - len(translated.lstrip())
    for entry in table.entries:
        if entry.kind == "literal" and translated.startswith(entry.replacement, start):
            return translated

    for index in range(start, len(translated)):
        char = translated[index]
        if char.isspace():
            continue
        if not char.isalpha():
            return translated
        if char.islower():
            return translated[:index] + char.upper() + translated[index + 1:]
        return translated
    return translated


def _first_alpha(text: str) -> str:
    for char in TOKEN_RE.sub("", text):
        if char.isalpha():
            return char
        if not char.isspace():
            return ""
    return ""


def looks_degenerate(source: str, translated: str) -> bool:
    """Phat hien ban dich rong hoac lap tu bat thuong."""
    if not translated.strip():
        return True
    if not any(ch.isalpha() for ch in TOKEN_RE.sub("", translated)):
        return True

    words = re.findall(r"[^\W\d_]+", TOKEN_RE.sub("", translated).lower(), re.UNICODE)
    if len(words) >= 8:
        trigrams = [" ".join(words[i:i + 3]) for i in range(len(words) - 2)]
        if any(trigrams.count(t) >= 3 for t in set(trigrams)):
            return True
    if re.search(r"\b(\w+)(?:\s+\1){3,}\b", translated, re.I | re.UNICODE):
        return True
    if len(translated) > max(40, len(TOKEN_RE.sub("", source)) * 6):
        return True
    return False


def _tidy_spaces(text: str) -> str:
    text = _MULTI_SPACE.sub(" ", text)
    return re.sub(r"[ \t]+\n", "\n", text)
