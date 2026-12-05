"""Thu cac cach dich thuat ngu gay loi ngu phap."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary, Term

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

CASES = [
    # (cau, chieu, target, [(source_term, target_term), ...])
    (
        "Kết quả xét nghiệm cho thấy men tim tăng cao gấp ba lần bình thường.",
        "vi",
        "en",
        [
            ("men tim", "cardiac enzymes"),
            ("men tim", "cardiac enzyme levels"),
            ("men tim tăng cao", "elevated cardiac enzymes"),
            ("men tim tăng cao", "cardiac enzymes were elevated"),
            ("men tim tăng cao gấp ba lần bình thường", "cardiac enzymes were three times higher than normal"),
        ],
    ),
    (
        "Sinh viên phải nộp bài trước hạn, nếu không sẽ bị trừ điểm.",
        "vi",
        "en",
        [
            ("bị trừ điểm", "lose points"),
            ("bị trừ điểm", "have points deducted"),
            ("bị trừ điểm", "be penalized"),
            ("bị trừ điểm", "lose marks"),
            ("bị trừ điểm", "be marked down"),
        ],
    ),
    (
        "Sinh viên sẽ bị trừ điểm nếu nộp muộn.",
        "vi",
        "en",
        [
            ("bị trừ điểm", "lose points"),
            ("bị trừ điểm", "have points deducted"),
            ("bị trừ điểm", "be penalized"),
        ],
    ),
]


def main() -> int:
    engine = TranslatorEngine(MODEL)
    engine.load()

    for source_text, direction, target, variants in CASES:
        print(f"### {source_text}")
        raw = engine.translate(source_text, direction, target, beam_size=4, use_glossary=False)
        print(f"  RAW: {raw.text}")
        for src_term, tgt_term in variants:
            # Term luon la (tieng Anh, tieng Viet) de dung cho ca hai chieu.
            glossary = Glossary([Term(tgt_term, src_term)])
            glos = engine.translate(
                source_text, direction, target, beam_size=4, glossary=glossary, use_glossary=True
            )
            print(f"  [{tgt_term}] {glos.text}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
