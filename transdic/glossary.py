"""Glossary hai chieu cho van ban cong nghe phan mem.

Dinh dang v6:
    {"version": 6, "terms": [{"en": "...", "vi": ["...", "..."], "note": "..."}]}

Van ban goc duoc thay thuat ngu bang token QX..ZQ truoc khi dich, sau do
khoi phuc theo dung chieu. Van ban v5 (source/target) van nap duoc.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from .protection import TokenTable

SOURCE = "source"
TARGET = "target"

_WS = re.compile(r"[\s\u00a0]+")


@dataclass
class Term:
    """Mot thuat ngu: en la tieng Anh, vi la danh sach bien the tieng Viet."""

    en: str
    vi: list[str] = field(default_factory=list)
    note: str = ""

    def __init__(
        self,
        en: str | None = None,
        vi: str | Sequence[str] | None = None,
        note: str = "",
        *,
        source: str | None = None,
        target: str | None = None,
    ) -> None:
        # Tuong thich code cu: Term(source, target) va Term(source=..., target=...).
        if source is not None:
            en = source
        if target is not None:
            vi = target
        self.en = (en or "").strip()
        if vi is None:
            variants: list[str] = []
        elif isinstance(vi, str):
            variants = [vi.strip()] if vi.strip() else []
        else:
            variants = [str(item).strip() for item in vi if str(item).strip()]
        # Giu thu tu, bo trung.
        self.vi = list(dict.fromkeys(variants))
        self.note = (note or "").strip()

    @property
    def source(self) -> str:
        """Ten cu cua cot tieng Anh."""
        return self.en

    @property
    def target(self) -> str:
        """Ban dich uu tien cu (tuong thich v5)."""
        return self.vi[0] if self.vi else ""


@dataclass
class Protection:
    """Ket qua thay the thuat ngu trong mot doan van ban."""

    text: str
    token_ids: set[int]
    table: TokenTable
    terms: list["Term"] = field(default_factory=list)

    def missing(self, translated: str) -> list[int]:
        return self.table.missing(translated, self.token_ids)

    def restore(self, translated: str) -> str:
        return self.table.restore(translated)


@dataclass
class _Candidate:
    start: int
    end: int
    term: Term
    replacement: str


class Glossary:
    """Tap thuat ngu, loc theo linh vuc, ho tro ca hai chieu dich."""

    def __init__(
        self,
        terms: list[Term] | None = None,
        enabled_domains: set[str] | None = None,
    ) -> None:
        self.terms: list[Term] = []
        for term in terms or []:
            self.add(term)
        self.enabled_domains: set[str] | None = (
            set(enabled_domains) if enabled_domains is not None else None
        )

    def __len__(self) -> int:
        return len(self.terms)

    def add(self, term: Term) -> None:
        if term.en:
            self.terms.append(term)

    def remove(self, index: int) -> None:
        del self.terms[index]

    def domains(self) -> list[str]:
        return sorted({term.note for term in self.terms if term.note})

    def set_enabled_domains(self, domains: Sequence[str] | None) -> None:
        self.enabled_domains = set(domains) if domains is not None else None

    def enabled_terms(self) -> list[Term]:
        if self.enabled_domains is None:
            return list(self.terms)
        return [
            term
            for term in self.terms
            if not term.note or term.note in self.enabled_domains
        ]

    # ------------------------------------------------------------------ nap

    @classmethod
    def load(
        cls,
        path: Path,
        enabled_domains: Sequence[str] | None = None,
    ) -> "Glossary":
        """Doc glossary v6 hoac v5/v1. Thieu file thi tra ve glossary rong."""
        if not path.exists():
            return cls(enabled_domains=enabled_domains)
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls(enabled_domains=enabled_domains)

        terms: list[Term] = []
        for item in raw.get("terms", []):
            if not isinstance(item, dict):
                continue
            if item.get("en"):
                en = str(item["en"]).strip()
                vi = item.get("vi", [])
            elif item.get("source") and item.get("target"):
                # v5 / v1: source la tieng Anh, target la tieng Viet.
                en = str(item["source"]).strip()
                vi = item["target"]
            else:
                continue
            terms.append(Term(en, vi, note=str(item.get("note", ""))))
        return cls(terms, enabled_domains=enabled_domains)

    def save(self, path: Path) -> None:
        payload = {
            "version": 6,
            "terms": [
                {"en": term.en, "vi": term.vi, "note": term.note}
                for term in self.terms
            ],
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # --------------------------------------------------------------- khop

    def protect(
        self,
        text: str,
        direction: str,
        table: TokenTable | None = None,
    ) -> Protection:
        """An cac thuat ngu khop duoc thanh token.

        direction = "en"/SOURCE khi van ban goc la tieng Anh,
        "vi"/TARGET khi van ban goc la tieng Viet.
        """
        if not self.terms or not text:
            return Protection(text, set(), table or TokenTable())

        table = table or TokenTable()
        # Chuan hoa NFC + khoang trang truoc khi lay vi tri de cat chuoi.
        text = _normalize(text)
        candidates = self._candidates(text, direction)
        if not candidates:
            return Protection(text, set(), table)

        pieces: list[str] = []
        token_ids: set[int] = set()
        matched_terms: list[Term] = []
        last = 0
        for candidate in candidates:
            pieces.append(text[last:candidate.start])
            token = table.add(
                text[candidate.start:candidate.end],
                replacement=candidate.replacement,
                kind="glossary",
            )
            token_ids.add(len(table.entries) - 1)
            matched_terms.append(candidate.term)
            pieces.append(token)
            last = candidate.end
        pieces.append(text[last:])

        return Protection(
            text="".join(pieces),
            token_ids=token_ids,
            table=table,
            terms=matched_terms,
        )

    def lookup(self, text: str, direction: str) -> list[Term]:
        """Cac thuat ngu xuat hien trong van ban (de hien thi goi y)."""
        found: list[Term] = []
        for candidate in self._candidates(text, direction):
            if candidate.term not in found:
                found.append(candidate.term)
        return found

    def _candidates(self, text: str, direction: str) -> list[_Candidate]:
        side = "en" if direction in ("en", SOURCE) else "vi"
        text = _normalize(text)
        raw: list[_Candidate] = []

        for term in self.enabled_terms():
            if side == "en":
                variants = [term.en]
                replacement = term.vi[0] if term.vi else ""
            else:
                variants = term.vi
                replacement = term.en
            if not replacement:
                continue
            for variant in variants:
                if not variant:
                    continue
                pattern = _pattern_for(variant, side)
                for match in pattern.finditer(text):
                    raw.append(
                        _Candidate(match.start(), match.end(), term, replacement)
                    )

        if not raw:
            return []

        # Cum dai nhat thang truoc, khong phu thuoc thu tu file.
        raw.sort(key=lambda c: (-(c.end - c.start), c.start))
        chosen: list[_Candidate] = []
        for candidate in raw:
            if all(
                candidate.end <= other.start or candidate.start >= other.end
                for other in chosen
            ):
                chosen.append(candidate)
        chosen.sort(key=lambda c: c.start)
        return chosen


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    return _WS.sub(" ", text).strip()


def _pattern_for(term: str, side: str) -> re.Pattern:
    """Tao regex khop ca cum, khong khop ben trong tu khac."""
    term = _normalize(term)
    if side == "en":
        body = _english_body(term)
        # Tieng Anh dung \b theo yeu cau.
        return re.compile(rf"\b{body}\b", re.IGNORECASE | re.UNICODE)

    body = re.escape(term).replace(r"\ ", r"[\s\u00a0]+")
    # Tieng Viet khong dung \b: tu xay ranh gioi theo chu/số Unicode.
    return re.compile(
        rf"(?<![^\W_]){body}(?![^\W_])",
        re.IGNORECASE | re.UNICODE,
    )


def _english_body(term: str) -> str:
    """Escape term va cho phep so nhieu don gian o tu cuoi."""
    parts = re.split(r"(\s+)", term)
    last_word = max(
        (index for index, part in enumerate(parts) if part.strip()),
        default=-1,
    )
    fragments: list[str] = []
    for index, part in enumerate(parts):
        if part.isspace():
            fragments.append(r"[\s\u00a0]+")
        elif index == last_word:
            # _plural_word da tra ve regex fragment, khong escape lan hai.
            fragments.append(_plural_word(part))
        else:
            fragments.append(re.escape(part))
    return "".join(fragments)


def _plural_word(word: str) -> str:
    """So nhieu don gian: requirement(s), case(s), story/stories.

    TODO: chua xu ly bat quy tac (analysis/analyses, child/children...).
    """
    if not word.isalpha() or len(word) < 2:
        return re.escape(word)
    lower = word.lower()
    if lower.endswith("y") and word[-2].lower() not in "aeiou":
        return re.escape(word[:-1]) + r"(?:y|ies)"
    if lower.endswith(("s", "x", "z", "ch", "sh")):
        return re.escape(word) + r"(?:es)?"
    return re.escape(word) + r"(?:s)?"
