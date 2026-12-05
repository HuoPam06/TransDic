"""Do chat luong dich Viet -> Anh tren nhieu cau mau.

Chay: python tests/bench_vi_en.py [model_dir]
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary

SAMPLES = [
    # (tieng Viet, goi y nghia dung de doi chieu bang mat)
    "Bệnh nhân nhập viện vì đau ngực trái, khó thở và vã mồ hôi.",
    "Kết quả xét nghiệm cho thấy men tim tăng cao gấp ba lần bình thường.",
    "Bác sĩ chỉ định chụp mạch vành và theo dõi điện tâm đồ liên tục.",
    "Hệ thống sẽ tự động sao lưu dữ liệu mỗi đêm lúc hai giờ sáng.",
    "Vui lòng khởi động lại máy chủ sau khi cập nhật tệp cấu hình.",
    "Lỗi này xảy ra do thư viện phụ thuộc chưa được cài đặt đúng phiên bản.",
    "Bên bán có trách nhiệm bồi thường thiệt hại nếu vi phạm hợp đồng.",
    "Thời hạn thanh toán là ba mươi ngày kể từ ngày xuất hóa đơn.",
    "Dung sai cho phép của chi tiết này là cộng trừ năm phần trăm.",
    "Mối hàn phải được kiểm tra bằng siêu âm trước khi lắp ráp.",
    "Dòng tiền của công ty đã cải thiện rõ rệt trong quý vừa qua.",
    "Chúng tôi cần đánh giá lại rủi ro trước khi ký kết.",
    "Hôm qua trời mưa rất to nên tôi ở nhà đọc sách.",
    "Anh ấy nói rằng sẽ đến vào lúc bảy giờ tối nay.",
    "Sinh viên phải nộp bài trước hạn, nếu không sẽ bị trừ điểm.",
]


def main() -> int:
    model_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        r"D:\OpenCode\TransDic\models\nllb-1.3b-ct2-int8"
    )
    print(f"MODEL: {model_dir}\n")

    engine = TranslatorEngine(model_dir)
    engine.load()

    glossary = Glossary.load(
        Path(__file__).resolve().parent.parent / "data" / "glossary.json"
    )
    print(f"glossary terms: {len(glossary)}\n")

    total_time = 0.0
    for index, sample in enumerate(SAMPLES, 1):
        result = engine.translate(
            sample, "vi", "en", beam_size=4, glossary=glossary, use_glossary=True
        )
        total_time += result.elapsed
        print(f"[{index:02d}] VI: {sample}")
        print(f"     EN: {result.text}")
        print(f"     ({result.elapsed:.2f}s)")
        print()

    print(f"Tong thoi gian: {total_time:.2f}s cho {len(SAMPLES)} cau")
    return 0


if __name__ == "__main__":
    sys.exit(main())
