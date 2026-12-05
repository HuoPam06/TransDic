"""Thu bao ve dong tu va beam 8 cho chieu Anh -> Viet."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ctranslate2

from transdic.tokenizer import NllbTokenizer

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

CASES = [
    ("Tighten the bolt to twenty newton meters of torque.", [("bolt", "bu lông"), ("tighten", "siết chặt"), ("tighten the bolt", "siết chặt bu lông"), ("newton meters", "niutơn mét")]),
    ("He has had diabetes mellitus for ten years.", [("diabetes mellitus", "đái tháo đường"), ("has had", "bị")]),
    ("This restaurant is famous for its grilled fish and fresh spring rolls.", [("spring rolls", "chả giò"), ("spring roll", "chả giò")]),
]


def translate(tok, tr, text: str, beam: int) -> str:
    tokens = tok.encode(text, "eng_Latn")
    result = tr.translate_batch(
        [tokens],
        target_prefix=[["vie_Latn"]],
        beam_size=beam,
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

    for source, terms in CASES:
        print(f"### {source}")
        for beam in (4, 8):
            print(f"  RAW b{beam}: {translate(tok, tr, source, beam)}")
        for term, viet in terms:
            protected = source.replace(term, "XQZ1XQZ")
            out = translate(tok, tr, protected, 4).replace("XQZ1XQZ", viet)
            print(f"  [{term} -> {viet}] {out}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
