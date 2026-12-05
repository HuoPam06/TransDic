"""So sanh tung thuat ngu glossary: ban tho vs co bao ve (Anh -> Viet)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

SAMPLES = [
    "He was treated for acute myocardial infarction.",
    "Myocardial infarction is a medical emergency.",
    "Cardiac enzymes were measured on admission.",
    "Coronary angiography showed a blocked artery.",
    "The electrocardiogram showed an irregular rhythm.",
    "Echocardiography revealed a damaged valve.",
    "Hypertension is common in older adults.",
    "Hypotension can cause dizziness.",
    "Blood pressure should be checked regularly.",
    "The heart rate increased during exercise.",
    "Troponin levels were elevated.",
    "Diabetes mellitus requires long-term management.",
    "The adverse event was reported to the authorities.",
    "The antibiotic was given intravenously.",
    "The medical device was recalled.",
    "The repository contains the source code.",
    "The pull request was approved by two reviewers.",
    "The database is backed up every night.",
    "Encryption protects sensitive data.",
    "The contract includes a force majeure clause.",
    "Confidentiality must be maintained at all times.",
    "The tolerance is plus or minus five percent.",
    "Apply a torque of twenty newton meters.",
    "The bearing was damaged by heat.",
    "The weld failed under stress.",
    "Cash flow improved in the second quarter.",
    "Amortization is calculated over five years.",
    "Equity increased after the investment.",
]


def main() -> int:
    engine = TranslatorEngine(MODEL)
    engine.load()
    glossary = Glossary.load(
        Path(__file__).resolve().parent.parent / "data" / "glossary.json"
    )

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
