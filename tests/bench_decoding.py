"""Thu cac bo tham so giai ma khac nhau tren cung mot model."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ctranslate2

from transdic.tokenizer import NllbTokenizer

MODEL = Path(sys.argv[1] if len(sys.argv) > 1 else r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

SAMPLES = [
    "Bệnh nhân nhập viện vì đau ngực trái, khó thở và vã mồ hôi.",
    "Bác sĩ chỉ định chụp mạch vành và theo dõi điện tâm đồ liên tục.",
    "Dung sai cho phép của chi tiết này là cộng trừ năm phần trăm.",
    "Sinh viên phải nộp bài trước hạn, nếu không sẽ bị trừ điểm.",
]

CONFIGS = [
    ("beam4 rp1.15", dict(beam_size=4, repetition_penalty=1.15)),
    ("beam4 rp1.0", dict(beam_size=4, repetition_penalty=1.0)),
    ("beam5 rp1.0 lp1.0", dict(beam_size=5, repetition_penalty=1.0, length_penalty=1.0)),
    ("beam5 rp1.0 lp0.8", dict(beam_size=5, repetition_penalty=1.0, length_penalty=0.8)),
    ("beam5 rp1.0 lp1.2", dict(beam_size=5, repetition_penalty=1.0, length_penalty=1.2)),
    ("beam8 rp1.0 lp1.0", dict(beam_size=8, repetition_penalty=1.0, length_penalty=1.0)),
    ("beam8 ngram3", dict(beam_size=8, repetition_penalty=1.0, no_repeat_ngram_size=3)),
]


def main() -> int:
    tok = NllbTokenizer(MODEL)
    tr = ctranslate2.Translator(str(MODEL), device="cpu", compute_type="int8", intra_threads=8)

    for label, params in CONFIGS:
        print(f"=== {label} ===")
        for sample in SAMPLES:
            tokens = tok.encode(sample, "vie_Latn")
            result = tr.translate_batch(
                [tokens],
                target_prefix=[["eng_Latn"]],
                max_decoding_length=512,
                **params,
            )
            out = result[0].hypotheses[0]
            if out and out[0] == "eng_Latn":
                out = out[1:]
            print("  ", tok.decode(out))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
