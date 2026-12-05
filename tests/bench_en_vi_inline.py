"""Thu cac cach dua thuat ngu vao cau nguon cho chieu Anh -> Viet."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ctranslate2

from transdic.tokenizer import NllbTokenizer

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

# (cau tieng Anh, cum tieng Anh, ban dich tieng Viet)
CASES = [
    ("He has had diabetes mellitus for ten years and now suffers from kidney failure.", "diabetes mellitus", "đái tháo đường"),
    ("The patient has hypertension and hypotension.", "hypertension", "tăng huyết áp"),
    ("The doctor prescribed an antibiotic for the infection.", "antibiotic", "kháng sinh"),
    ("Tighten the bolt to twenty newton meters of torque.", "bolt", "bu lông"),
    ("Tighten the bolt to twenty newton meters of torque.", "torque", "mô-men xoắn"),
    ("This restaurant is famous for its grilled fish and fresh spring rolls.", "spring rolls", "chả giò"),
    ("The weld must be examined by ultrasound before assembly.", "weld", "mối hàn"),
    ("The tolerance of this part is plus or minus five percent.", "tolerance", "dung sai cho phép"),
]


def translate(tok, tr, text: str) -> str:
    tokens = tok.encode(text, "eng_Latn")
    result = tr.translate_batch(
        [tokens],
        target_prefix=[["vie_Latn"]],
        beam_size=4,
        repetition_penalty=1.15,
        max_decoding_length=512,
    )
    out = result[0].hypotheses[0]
    if out and out[0] == "vie_Latn":
        out = out[1:]
    return tok.decode(out)


def main() -> int:
    tok = NllbTokenizer(MODEL)
    tr = ctranslate2.Translator(str(MODEL), device="cpu", compute_type="int8", intra_threads=8)

    for source, term, viet in CASES:
        raw = translate(tok, tr, source)
        sentinel = translate(tok, tr, source.replace(term, f"XQZ1XQZ")).replace("XQZ1XQZ", viet)
        inline = translate(tok, tr, source.replace(term, viet))
        print(f"EN : {source}  [{term}]")
        print(f"  RAW: {raw}")
        print(f"  SEN: {sentinel}")
        print(f"  INL: {inline}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
