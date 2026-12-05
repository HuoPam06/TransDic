"""Benchmark Anh -> Viet: ban tho, co glossary, va beam 8."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

SAMPLES = [
    # Y khoa
    "The patient was admitted with acute myocardial infarction and elevated cardiac enzymes.",
    "The doctor ordered coronary angiography and continuous electrocardiogram monitoring.",
    "Her blood pressure dropped sharply after the surgery, so the nurse called the doctor.",
    "The antibiotic did not work because the bacteria were resistant to it.",
    "He has had diabetes mellitus for ten years and now suffers from kidney failure.",
    # Ky thuat
    "The weld must be examined by ultrasound before assembly.",
    "The tolerance of this part is plus or minus five percent.",
    "Tighten the bolt to twenty newton meters of torque.",
    "The bearing must be lubricated every three months.",
    # CNTT
    "Please restart the server after updating the configuration file.",
    "The deployment failed because a dependency was missing.",
    "Never store passwords in plain text; always use encryption.",
    # Phap ly / tai chinh
    "The seller shall be liable for damages if the contract is breached.",
    "The payment term is thirty days from the invoice date.",
    "Either party may terminate this agreement with thirty days written notice.",
    # Doi thuong
    "It rained heavily yesterday, so I stayed home and read a book.",
    "She said she would arrive at seven tonight, but she never came.",
    "The meeting was postponed until next Monday because the manager was ill.",
    "This restaurant is famous for its grilled fish and fresh spring rolls.",
    "I have been learning English for three years but I still make mistakes.",
]


def show(engine: TranslatorEngine, glossary: Glossary, sample: str) -> None:
    raw = engine.translate(sample, "en", "vi", beam_size=4, use_glossary=False).text
    glos = engine.translate(
        sample, "en", "vi", beam_size=4, glossary=glossary, use_glossary=True
    ).text
    beam8 = engine.translate(
        sample, "en", "vi", beam_size=8, glossary=glossary, use_glossary=True
    ).text
    print(f"EN : {sample}")
    print(f" 4  : {raw}")
    print(f" 4+G: {glos}")
    print(f" 8+G: {beam8}")
    print()


def main() -> int:
    engine = TranslatorEngine(MODEL)
    engine.load()
    glossary = Glossary.load(
        Path(__file__).resolve().parent.parent / "data" / "glossary.json"
    )
    print(f"glossary terms: {len(glossary)}\n")
    for index, sample in enumerate(SAMPLES, 1):
        print(f"[{index:02}]")
        show(engine, glossary, sample)
    return 0


if __name__ == "__main__":
    sys.exit(main())
