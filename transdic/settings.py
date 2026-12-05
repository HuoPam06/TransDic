"""Cau hinh dich co the chinh trong data/settings.json.

Cac gia tri o day la mac dinh hop ly cho tai lieu cong nghe phan mem.
File thieu hoac hong thi dung mac dinh, khong lam app dung.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

DEFAULT_ENABLED_DOMAINS = [
    "CNPM",
    "Agile",
    "Thiết kế",
    "Kiểm thử",
    "Quy trình",
    "Quản lý dự án",
]

# Cac linh vuc da biet; linh vuc khac van co the bat bang tay trong settings.
KNOWN_DOMAINS = [
    "CNPM",
    "Agile",
    "Thiết kế",
    "Kiểm thử",
    "Quy trình",
    "Quản lý dự án",
    "Tim mạch",
    "Xét nghiệm",
    "Sinh hiệu",
    "Dược lâm sàng",
    "Pháp lý",
    "Cơ khí",
    "Tài chính",
]


@dataclass
class TranslationSettings:
    # Giai ma
    beam_size: int = 5
    no_repeat_ngram_size: int = 3
    # Nhe (1.1) de giam lap ma khong lam mat token QX..ZQ o cuoi cau.
    repetition_penalty: float = 1.1
    length_penalty: float = 1.0
    # None = tinh theo do dai cau nguon.
    max_decoding_length: int | None = None
    max_decoding_length_factor: float = 2.5
    max_decoding_length_cap: int = 512
    min_decoding_length: int = 1
    # Tien xu ly / chia lo
    max_input_tokens: int = 480
    max_input_chars: int = 800
    batch_size: int = 16
    # Glossary
    use_glossary: bool = True
    enabled_domains: list[str] = field(
        default_factory=lambda: list(DEFAULT_ENABLED_DOMAINS)
    )

    def merged(self, **overrides) -> "TranslationSettings":
        data = asdict(self)
        data.update({key: value for key, value in overrides.items() if value is not None})
        return TranslationSettings(**data)


def load_settings(path: Path | None = None) -> TranslationSettings:
    """Doc settings.json; thieu file hoac loi thi tra ve mac dinh."""
    if path is None or not path.exists():
        return TranslationSettings()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return TranslationSettings()
    if not isinstance(raw, dict):
        return TranslationSettings()

    known = {item.name for item in fields(TranslationSettings)}
    data = {key: value for key, value in raw.items() if key in known}
    try:
        settings = TranslationSettings(**data)
    except (TypeError, ValueError):
        return TranslationSettings()

    if not isinstance(settings.enabled_domains, list):
        settings.enabled_domains = list(DEFAULT_ENABLED_DOMAINS)
    settings.enabled_domains = [str(item) for item in settings.enabled_domains]
    return settings


def save_settings(settings: TranslationSettings, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(asdict(settings), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
