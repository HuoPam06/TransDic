"""So sanh ban dich co glossary va khong, tren cung bo cau benchmark."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench_vi_en import SAMPLES  # noqa: E402

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")


def main() -> int:
    engine = TranslatorEngine(MODEL)
    engine.load()
    glossary = Glossary.load(Path(__file__).resolve().parent.parent / "data" / "glossary.json")

    for index, sample in enumerate(SAMPLES, 1):
        raw = engine.translate(sample, "vi", "en", beam_size=4, use_glossary=False).text
        glos = engine.translate(
            sample, "vi", "en", beam_size=4, glossary=glossary, use_glossary=True
        ).text
        print(f"[{index:02}] {sample}")
        print(f"  RAW: {raw}")
        print(f"  GLS: {glos}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
