"""Kiem thu chat luong voi model NLLB that (13 tinh huong bat buoc).

Chay: python tests/test_translation_quality.py
Tu dong bo qua neu chua tai model.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary
from transdic.settings import DEFAULT_ENABLED_DOMAINS, TranslationSettings

MODEL = ROOT / "models" / "nllb-1.3b-ct2-int8"
GLOSSARY_V6 = ROOT / "data" / "glossary.v6.json"
GLOSSARY_V5 = ROOT / "data" / "glossary.json"


@unittest.skipUnless((MODEL / "model.bin").exists(), "chua co model NLLB")
class TranslationQualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = TranslatorEngine(MODEL)
        cls.engine.load()
        cls.settings = TranslationSettings()
        cls.glossary = Glossary.load(
            GLOSSARY_V6, enabled_domains=DEFAULT_ENABLED_DOMAINS
        )
        cls.glossary_all = Glossary.load(GLOSSARY_V6, enabled_domains=None)
        cls.glossary_v5 = Glossary.load(GLOSSARY_V5)

    def translate(self, text: str, source: str, target: str, glossary) -> str:
        return self.engine.translate(
            text,
            source,
            target,
            glossary=glossary,
            settings=self.settings,
        ).text

    def test_01_en_vi_agile_terms(self) -> None:
        out = self.translate(
            "The product owner reviews the sprint backlog.", "en", "vi", self.glossary
        ).lower()
        self.assertIn("product owner", out)
        self.assertIn("sprint backlog", out)

    def test_02_vi_en_regression_testing(self) -> None:
        out = self.translate(
            "Kiểm thử hồi quy được chạy sau mỗi lần thay đổi.",
            "vi",
            "en",
            self.glossary,
        ).lower()
        self.assertIn("regression testing", out)

    def test_03_vi_en_variant(self) -> None:
        out = self.translate(
            "thu thập yêu cầu", "vi", "en", self.glossary
        ).lower()
        self.assertIn("requirements elicitation", out)

    def test_04_longest_phrase(self) -> None:
        out = self.translate(
            "non-functional requirement", "en", "vi", self.glossary
        )
        self.assertIn("yêu cầu phi chức năng", out)
        self.assertNotIn("yêu cầu chức năng (", out)

        out = self.translate(
            "acute myocardial infarction", "en", "vi", self.glossary_all
        )
        self.assertIn("nhồi máu cơ tim cấp", out)

    def test_05_case_insensitive(self) -> None:
        out = self.translate("Use Case", "en", "vi", self.glossary).lower()
        self.assertIn("use case", out)

    def test_06_no_partial_word(self) -> None:
        for text in ("testcases", "bolting"):
            protection = self.glossary_all.protect(text, "en")
            self.assertEqual(protection.token_ids, set(), text)

    def test_07_domain_filter(self) -> None:
        out = self.translate(
            "The bearing of the argument", "en", "vi", self.glossary
        ).lower()
        self.assertNotIn("vòng bi", out)

        out = self.translate(
            "The bearing of the argument", "en", "vi", self.glossary_all
        ).lower()
        self.assertIn("vòng bi", out)

    def test_08_v5_file_still_loads(self) -> None:
        out = self.translate(
            "acute myocardial infarction", "en", "vi", self.glossary_v5
        )
        self.assertIn("nhồi máu cơ tim cấp", out)

    def test_09_token_loss_does_not_crash(self) -> None:
        # Da kiem tra fallback bang backend gia trong test_glossary_v6.py.
        # O day chi xac nhan cau co token van dich duoc.
        out = self.translate(
            "The product owner reviews the sprint backlog.", "en", "vi", self.glossary
        )
        self.assertTrue(out.strip())

    def test_10_code_and_url_protected(self) -> None:
        out = self.translate(
            "Call `getUserById()` at https://example.com/api", "en", "vi", self.glossary
        )
        self.assertIn("`getUserById()`", out)
        self.assertIn("https://example.com/api", out)

    def test_11_numbers_and_acronyms(self) -> None:
        out = self.translate("SRS version 2.1", "en", "vi", self.glossary)
        self.assertIn("SRS", out)
        self.assertIn("2.1", out)

    def test_12_bullet_structure(self) -> None:
        out = self.translate(
            "- First item\n- Second item\n- Third item", "en", "vi", self.glossary
        )
        bullets = [line for line in out.splitlines() if line.strip().startswith("- ")]
        self.assertEqual(len(bullets), 3)

    def test_13_no_terms_same_as_glossary_off(self) -> None:
        source = "This sentence has no glossary term at all."
        on = self.engine.translate(
            source, "en", "vi", glossary=self.glossary, use_glossary=True
        ).text
        off = self.engine.translate(
            source, "en", "vi", glossary=self.glossary, use_glossary=False
        ).text
        self.assertEqual(on, off)

    def test_14_fenced_code_preserved(self) -> None:
        source = "Before.\n```python\ndef hello(name):\n    print(name)\n```\nAfter."
        out = self.translate(source, "en", "vi", self.glossary)
        self.assertIn("```python\ndef hello(name):\n    print(name)\n```", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
