"""Chan doan placeholder bi mat va thu cac dinh dang thay the."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ctranslate2

from transdic.tokenizer import NllbTokenizer

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

CASES = [
    ("[1] của công ty đã cải thiện rõ rệt trong quý vừa qua.", "cash flow"),
    ("Thời hạn thanh toán là ba mươi ngày kể từ ngày xuất [1].", "invoice"),
    ("Sinh viên phải nộp bài trước hạn, nếu không sẽ [1].", "lose points"),
    ("Kết quả xét nghiệm cho thấy [1] tăng cao gấp ba lần bình thường.", "cardiac enzymes"),
    ("[1] phải được kiểm tra bằng siêu âm trước khi lắp ráp.", "weld"),
]

FORMATS = {
    "bracket": "[1]",
    "double": "[[1]]",
    "brace": "{{1}}",
    "angle": "<1>",
    "sentinel": "XQZ1XQZ",
    "hash": "#1#",
}


def translate(tok, tr, text: str) -> str:
    tokens = tok.encode(text, "vie_Latn")
    result = tr.translate_batch(
        [tokens],
        target_prefix=[["eng_Latn"]],
        beam_size=4,
        repetition_penalty=1.15,
        max_decoding_length=512,
    )
    out = result[0].hypotheses[0]
    if out and out[0] == "eng_Latn":
        out = out[1:]
    return tok.decode(out)


def main() -> int:
    tok = NllbTokenizer(MODEL)
    tr = ctranslate2.Translator(str(MODEL), device="cpu", compute_type="int8", intra_threads=8)

    for name, marker in FORMATS.items():
        print(f"=== {name} ({marker}) ===")
        pattern = re.compile(re.escape(marker).replace("1", r"\d+"))
        for source, term in CASES:
            text = source.replace("[1]", marker)
            out = translate(tok, tr, text)
            kept = bool(pattern.search(out))
            print(f"  {'GIU ' if kept else 'MAT '} {out}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
