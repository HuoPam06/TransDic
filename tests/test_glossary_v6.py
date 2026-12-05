"""Kiem thu nhanh glossary v6 va pipeline (khong can model that).

Chay: python tests/test_glossary_v6.py
"""

from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from transdic.backend import TranslationBackend
from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary
from transdic.protection import LiteralProtector, TOKEN_RE, TokenTable
from transdic.settings import DEFAULT_ENABLED_DOMAINS, TranslationSettings

GLOSSARY_V6 = ROOT / "data" / "glossary.v6.json"
GLOSSARY_V5 = ROOT / "data" / "glossary.json"


class IdentityBackend(TranslationBackend):
    """Backend gia: tra ve nguyen van de kiem tra bao ve/khoi phuc."""

    def __init__(self) -> None:
        self.ready = False

    @property
    def is_ready(self) -> bool:
        return self.ready

    def load(self) -> None:
        self.ready = True

    def unload(self) -> None:
        self.ready = False

    def translate_batch(self, texts, source, target, settings):
        return list(texts)


class DroppingBackend(IdentityBackend):
    """Backend gia: lam mat moi token de kiem tra fallback."""

    def translate_batch(self, texts, source, target, settings):
        return [TOKEN_RE.sub("", text) for text in texts]


def make_glossary(enabled_domains=None) -> Glossary:
    return Glossary.load(GLOSSARY_V6, enabled_domains=enabled_domains)


class GlossaryV6Tests(unittest.TestCase):
    def test_01_forward_keeps_terms(self) -> None:
        glossary = make_glossary(DEFAULT_ENABLED_DOMAINS)
        table = TokenTable()
        protection = glossary.protect(
            "The product owner reviews the sprint backlog.", "en", table
        )
        self.assertEqual(len(protection.token_ids), 2)
        restored = table.restore(protection.text)
        self.assertIn("product owner", restored)
        self.assertIn("sprint backlog", restored)

    def test_02_reverse_keeps_terms(self) -> None:
        glossary = make_glossary(DEFAULT_ENABLED_DOMAINS)
        table = TokenTable()
        protection = glossary.protect(
            "Kiểm thử hồi quy được chạy sau mỗi lần thay đổi.", "vi", table
        )
        restored = table.restore(protection.text)
        self.assertIn("regression testing", restored)

    def test_03_reverse_variant(self) -> None:
        glossary = make_glossary(DEFAULT_ENABLED_DOMAINS)
        table = TokenTable()
        protection = glossary.protect("thu thập yêu cầu", "vi", table)
        self.assertEqual(table.restore(protection.text), "requirements elicitation")

    def test_04_longest_match_wins(self) -> None:
        glossary = make_glossary(DEFAULT_ENABLED_DOMAINS)
        table = TokenTable()
        protection = glossary.protect("non-functional requirement", "en", table)
        self.assertEqual(len(protection.token_ids), 1)
        self.assertEqual(table.restore(protection.text), "yêu cầu phi chức năng")

        all_terms = make_glossary(None)
        table = TokenTable()
        protection = all_terms.protect("acute myocardial infarction", "en", table)
        self.assertEqual(len(protection.token_ids), 1)
        self.assertEqual(table.restore(protection.text), "nhồi máu cơ tim cấp")

    def test_05_case_insensitive(self) -> None:
        glossary = make_glossary(DEFAULT_ENABLED_DOMAINS)
        table = TokenTable()
        protection = glossary.protect("Use Case", "en", table)
        self.assertEqual(len(protection.token_ids), 1)

    def test_06_no_partial_word(self) -> None:
        glossary = make_glossary(None)
        for text in ("testcases", "bolting", "bearington"):
            table = TokenTable()
            protection = glossary.protect(text, "en", table)
            self.assertEqual(protection.token_ids, set(), text)

    def test_07_domain_filter(self) -> None:
        without_mech = make_glossary(DEFAULT_ENABLED_DOMAINS)
        table = TokenTable()
        protection = without_mech.protect("The bearing of the argument", "en", table)
        self.assertEqual(protection.token_ids, set())

        with_mech = make_glossary(DEFAULT_ENABLED_DOMAINS + ["Cơ khí"])
        table = TokenTable()
        protection = with_mech.protect("The bearing of the argument", "en", table)
        self.assertEqual(len(protection.token_ids), 1)
        self.assertIn("vòng bi", table.restore(protection.text))

    def test_08_v5_compatible(self) -> None:
        glossary = Glossary.load(GLOSSARY_V5)
        self.assertGreater(len(glossary), 0)
        table = TokenTable()
        protection = glossary.protect("acute myocardial infarction", "en", table)
        self.assertEqual(
            table.restore(protection.text), "nhồi máu cơ tim cấp"
        )

    def test_09_plural_simple(self) -> None:
        glossary = make_glossary(DEFAULT_ENABLED_DOMAINS)
        table = TokenTable()
        protection = glossary.protect("functional requirements", "en", table)
        self.assertEqual(table.restore(protection.text), "yêu cầu chức năng")

    def test_10_literal_protection(self) -> None:
        table = TokenTable()
        protected = LiteralProtector().protect(
            "Call `getUserById()` at https://example.com/api", table
        )
        self.assertIn("`getUserById()`", table.restore(protected.text))
        self.assertIn("https://example.com/api", table.restore(protected.text))

    def test_11_numbers_and_acronyms(self) -> None:
        table = TokenTable()
        protected = LiteralProtector().protect("SRS version 2.1", table)
        restored = table.restore(protected.text)
        self.assertIn("SRS", restored)
        self.assertIn("2.1", restored)

    def test_12_token_loss_fallback(self) -> None:
        engine = TranslatorEngine(Path("."), backend=DroppingBackend())
        glossary = make_glossary(DEFAULT_ENABLED_DOMAINS)
        with self.assertLogs("transdic.pipeline", level=logging.WARNING) as captured:
            result = engine.translate(
                "The product owner reviews the sprint backlog.",
                "en",
                "vi",
                glossary=glossary,
            )
        self.assertTrue(result.text.strip())
        self.assertTrue(result.warnings)
        self.assertTrue(any("Token glossary" in line for line in captured.output))

    def test_13_structure_preserved(self) -> None:
        engine = TranslatorEngine(Path("."), backend=IdentityBackend())
        source = "- Alpha\n- Beta\n- Gamma"
        result = engine.translate(source, "en", "vi", use_glossary=False)
        lines = [line for line in result.text.splitlines() if line.strip()]
        self.assertEqual(lines, ["- Alpha", "- Beta", "- Gamma"])

    def test_14_no_terms_same_as_off(self) -> None:
        engine = TranslatorEngine(Path("."), backend=IdentityBackend())
        glossary = make_glossary(DEFAULT_ENABLED_DOMAINS)
        source = "This sentence has no glossary term at all."
        on = engine.translate(source, "en", "vi", glossary=glossary, use_glossary=True)
        off = engine.translate(source, "en", "vi", glossary=glossary, use_glossary=False)
        self.assertEqual(on.text, off.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
