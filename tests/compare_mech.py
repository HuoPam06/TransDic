"""Thu them thuat ngu co khi: bolt, nut, screw."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary, Term

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

CASES = [
    ("The bolt is loose.", "bolt", "bu lông"),
    ("Remove the bolt and nut.", "bolt", "bu lông"),
    ("Remove the bolt and nut.", "nut", "đai ốc"),
    ("The screws are too tight.", "screw", "vít"),
    ("Tighten the bolt to twenty newton meters.", "bolt", "bu lông"),
]


def main() -> int:
    engine = TranslatorEngine(MODEL)
    engine.load()
    for source, en, vi in CASES:
        raw = engine.translate(source, "en", "vi", beam_size=4, use_glossary=False).text
        glos = engine.translate(
            source,
            "en",
            "vi",
            beam_size=4,
            glossary=Glossary([Term(en, vi)]),
            use_glossary=True,
        ).text
        print(f"EN : {source}  [{en} -> {vi}]")
        print(f"  RAW: {raw}")
        print(f"  GLS: {glos}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
