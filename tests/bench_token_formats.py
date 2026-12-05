"""Thu cac dinh dang token bao ve tren NLLB that de chon dang on dinh nhat.

Chay: python tests/bench_token_formats.py [model_dir]

Muc tieu: tim dang token it bi model lam mat / bien dang nhat, dung cho
glossary va cac span khong duoc dich (code, URL, so...).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ctranslate2

from transdic.tokenizer import NllbTokenizer

MODEL = Path(
    sys.argv[1]
    if len(sys.argv) > 1
    else r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8"
)

# (van ban, vi tri chen token, ngon ngu nguon)
CASES = [
    ("The product owner reviews the sprint backlog.", "the sprint backlog", "eng_Latn"),
    ("Call getUserById() at https://example.com/api.", "getUserById()", "eng_Latn"),
    ("SRS version 2.1 defines the functional requirement.", "2.1", "eng_Latn"),
    ("Kiểm thử hồi quy được chạy sau mỗi lần thay đổi.", "Kiểm thử hồi quy", "vie_Latn"),
    ("Sinh viên phải nộp bài trước hạn.", "nộp bài", "vie_Latn"),
    ("Chụp mạch vành và theo dõi điện tâm đồ liên tục.", "chụp mạch vành", "vie_Latn"),
]

FORMATS = {
    "unicode_brackets": ("⟦T0⟧", "⟦T0⟧"),
    "double_brackets": ("[[T0]]", "[[T0]]"),
    "underscores": ("__T0__", "__T0__"),
    "xtx": ("XT0X", "XT0X"),
    "xqz": ("XQZ0XQZ", "XQZ0XQZ"),
    # Dang dang dung: 3-gram khac nhau giua cac chi so nen khong bi
    # no_repeat_ngram_size=3 tach nhu XQZ..XQZ.
    "qxzq": ("QX0ZQ", "QX0ZQ"),
}


def normalize_token(text: str) -> str:
    """Bo khoang trang/case de kiem tra token con song sot."""
    return re.sub(r"\s+", "", text).lower()


def translate(tok: NllbTokenizer, tr: ctranslate2.Translator, text: str, src: str) -> str:
    tokens = tok.encode(text, src)
    result = tr.translate_batch(
        [tokens],
        target_prefix=[["vie_Latn" if src == "eng_Latn" else "eng_Latn"]],
        beam_size=5,
        no_repeat_ngram_size=3,
        repetition_penalty=1.1,
        max_decoding_length=256,
    )
    out = result[0].hypotheses[0]
    if out and out[0] in ("eng_Latn", "vie_Latn"):
        out = out[1:]
    return tok.decode(out)


def main() -> int:
    tok = NllbTokenizer(MODEL)
    tr = ctranslate2.Translator(
        str(MODEL), device="cpu", compute_type="int8", intra_threads=8
    )

    print(f"MODEL: {MODEL}\n")
    scores: dict[str, int] = {name: 0 for name in FORMATS}
    valid_cases = [case for case in CASES if case[1] in case[0]]

    for name, (marker, _) in FORMATS.items():
        print(f"=== {name} ({marker}) ===")
        for source, span, src in valid_cases:
            protected = source.replace(span, marker, 1)
            out = translate(tok, tr, protected, src)
            exact = marker in out
            loose = normalize_token(marker) in normalize_token(out)
            if loose:
                scores[name] += 1
            print(f"  {'GIU ' if exact else ('MEM ' if loose else 'MAT ')} {out}")
        print()

    print("=== TONG KET (khop sau khi bo khoang trang/case) ===")
    for name, score in sorted(scores.items(), key=lambda kv: -kv[1]):
        print(f"  {name:16} {score}/{len(valid_cases)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
