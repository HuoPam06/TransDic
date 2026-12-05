"""Kiem tra glossary co lam hong chieu Anh -> Viet khong."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

SAMPLES = [
    "The company's equity has increased.",
    "The amortization cost is calculated annually.",
    "Confidentiality is a top priority.",
    "The new deployment is stable.",
    "The repository was updated last night.",
    "The database failed after the upgrade.",
    "Data is encrypted before sending.",
    "The doctor prescribed antibiotics.",
    "Medical devices must be maintained regularly.",
    "The patient has diabetes mellitus.",
    "The adverse event was reported.",
    "The torque of the bolt is twenty newton meters.",
    "The bearing must be lubricated.",
    "The blood pressure and heart rate are stable.",
]


def main() -> int:
    engine = TranslatorEngine(MODEL)
    engine.load()
    glossary = Glossary.load(Path(__file__).resolve().parent.parent / "data" / "glossary.json")

    for sample in SAMPLES:
        raw = engine.translate(sample, "en", "vi", beam_size=4, use_glossary=False).text
        glos = engine.translate(
            sample, "en", "vi", beam_size=4, glossary=glossary, use_glossary=True
        ).text
        mark = "  " if raw == glos else "* "
        print(f"{mark}{sample}")
        print(f"   RAW: {raw}")
        print(f"   GLS: {glos}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
