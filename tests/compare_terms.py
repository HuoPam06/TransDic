"""Thu tung cap thuat ngu: ban tho vs co bao ve, ca hai chieu."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary, Term

MODEL = Path(r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8")

# (cau nguon, chieu, thuat ngu source, thuat ngu target)
CASES = [
    ("The patient had acute myocardial infarction.", "en", "acute myocardial infarction", "nhồi máu cơ tim cấp"),
    ("Bệnh nhân nhập viện vì nhồi máu cơ tim cấp.", "vi", "acute myocardial infarction", "nhồi máu cơ tim cấp"),
    ("Kết quả xét nghiệm cho thấy men tim tăng cao gấp ba lần bình thường.", "vi", "cardiac enzymes", "men tim"),
    ("The test results showed elevated cardiac enzymes.", "en", "cardiac enzymes", "men tim"),
    ("The company's cash flow has improved markedly.", "en", "cash flow", "dòng tiền"),
    ("Dòng tiền của công ty đã cải thiện rõ rệt.", "vi", "cash flow", "dòng tiền"),
    ("Vui lòng khởi động lại máy chủ sau khi cập nhật.", "vi", "server", "máy chủ"),
    ("Please restart the server after the update.", "en", "server", "máy chủ"),
    ("Thời hạn thanh toán là ba mươi ngày kể từ ngày xuất hóa đơn.", "vi", "invoice", "hóa đơn"),
    ("The payment term is thirty days from the invoice date.", "en", "invoice", "hóa đơn"),
    ("Sinh viên sẽ bị trừ điểm nếu nộp muộn.", "vi", "lose points", "bị trừ điểm"),
    ("Students will lose points if they submit late.", "en", "lose points", "bị trừ điểm"),
]


def main() -> int:
    engine = TranslatorEngine(MODEL)
    engine.load()

    for source_text, direction, src_term, tgt_term in CASES:
        target = "vi" if direction == "en" else "en"
        raw = engine.translate(source_text, direction, target, beam_size=4, use_glossary=False)
        glossary = Glossary([Term(src_term, tgt_term)])
        glos = engine.translate(
            source_text, direction, target, beam_size=4, glossary=glossary, use_glossary=True
        )
        print(f"[{direction}->{target}] {source_text}")
        print(f"  RAW: {raw.text}")
        print(f"  GLS: {glos.text}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
