"""Thu cac kieu dat placeholder khac nhau de tim cach on dinh nhat."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ctranslate2

from transdic.tokenizer import NllbTokenizer

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

# (cau tieng Viet, cum tu tieng Viet can bao ve, ban dich tieng Anh dung)
CASES = [
    ("Dung sai cho phép của chi tiết này là cộng trừ năm phần trăm.", "Dung sai", "tolerance"),
    ("Mối hàn phải được kiểm tra bằng siêu âm trước khi lắp ráp.", "Mối hàn", "weld"),
    ("Sinh viên phải nộp bài trước hạn, nếu không sẽ bị trừ điểm.", "bị trừ điểm", "lose points"),
    ("Bệnh nhân nhập viện vì đau ngực trái, khó thở và vã mồ hôi.", "đau ngực trái", "left chest pain"),
    ("Bác sĩ chỉ định chụp mạch vành và theo dõi điện tâm đồ liên tục.", "chụp mạch vành", "coronary angiography"),
]

SCHEMES = {
    "plain": lambda t: t,
    "padded": lambda t: f" {t} ",
    "sentinel": lambda t: f" XQZ{t}XQZ ",
}


def translate(tok, tr, text: str) -> str:
    tokens = tok.encode(text, "vie_Latn")
    result = tr.translate_batch(
        [tokens], target_prefix=[["eng_Latn"]],
        beam_size=5, repetition_penalty=1.0, length_penalty=1.0,
        max_decoding_length=512,
    )
    out = result[0].hypotheses[0]
    if out and out[0] == "eng_Latn":
        out = out[1:]
    return tok.decode(out)


def main() -> int:
    tok = NllbTokenizer(MODEL)
    tr = ctranslate2.Translator(str(MODEL), device="cpu", compute_type="int8", intra_threads=8)

    for scheme_name, wrap in SCHEMES.items():
        print(f"=== {scheme_name} ===")
        for source, term_vi, term_en in CASES:
            marker = "[1]"
            protected = source.replace(term_vi, wrap(marker).strip(), 1)
            out = translate(tok, tr, protected)
            restored = out.replace(marker, term_en)
            kept = marker in out
            print(f"  {'GIU' if kept else 'MAT'} | {restored}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
