"""Xac dinh thu muc goc cua du lieu, chay tu ma nguon hay tu ban dong goi.

Khi dong goi bang PyInstaller, thu muc goc la noi chua file .exe, khong phai
thu muc package nhu khi chay tu ma nguon.
"""

from __future__ import annotations

import sys
from pathlib import Path


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _resource_dir() -> Path:
    """Thu muc chua tai nguyen chi doc (icon...).

    PyInstaller giai nen datas vao sys._MEIPASS (thuong la _internal).
    """
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


BASE_DIR = _base_dir()
RESOURCE_DIR = _resource_dir()

MODELS_DIR = BASE_DIR / "models"
DATA_DIR = BASE_DIR / "data"
# v6 la dinh dang moi; glossary.json cu van duoc doc neu chua co v6.
GLOSSARY_PATH = DATA_DIR / "glossary.v6.json"
LEGACY_GLOSSARY_PATH = DATA_DIR / "glossary.json"
SETTINGS_PATH = DATA_DIR / "settings.json"
ASSETS_DIR = RESOURCE_DIR / "assets"
ICON_PATH = ASSETS_DIR / "icon.png"

# Cac bien the model co the dung. Key duoc luu trong cai dat.
MODEL_VARIANTS: dict[str, dict[str, str]] = {
    "quality": {
        "label": "NLLB-200 1.3B",
        "dir": "nllb-1.3b-ct2-int8",
        "repo": "JustFrederik/nllb-200-1.3B-ct2-int8",
        "note": "Dịch chuẩn hơn, xử lý tốt cả hai chiều",
    },
}

DEFAULT_VARIANT = "quality"


def model_dir(variant: str) -> Path:
    info = MODEL_VARIANTS.get(variant) or MODEL_VARIANTS[DEFAULT_VARIANT]
    return MODELS_DIR / info["dir"]


def model_repo(variant: str) -> str:
    info = MODEL_VARIANTS.get(variant) or MODEL_VARIANTS[DEFAULT_VARIANT]
    return info["repo"]


def available_variants() -> list[str]:
    """Cac bien the da co model tren dia, theo thu tu uu tien."""
    found = [
        key
        for key, info in MODEL_VARIANTS.items()
        if (MODELS_DIR / info["dir"] / "model.bin").exists()
    ]
    return found or list(MODEL_VARIANTS)


def resolve_variant(preferred: str | None = None) -> str:
    """Chon bien the: uu tien cai dat, neu thieu model thi chuyen sang cai khac."""
    found = available_variants()
    if preferred in found:
        return preferred
    if DEFAULT_VARIANT in found:
        return DEFAULT_VARIANT
    return found[0]


def resolve_glossary_path() -> Path:
    """Uu tien glossary v6, sau do file cu, cuoi cung tao file rong."""
    if GLOSSARY_PATH.exists():
        return GLOSSARY_PATH
    if LEGACY_GLOSSARY_PATH.exists():
        return LEGACY_GLOSSARY_PATH
    return GLOSSARY_PATH


def ensure_data_dir() -> None:
    """Tao thu muc du lieu va file mac dinh neu thieu (ban cai dat lan dau)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not GLOSSARY_PATH.exists() and not LEGACY_GLOSSARY_PATH.exists():
        GLOSSARY_PATH.write_text(
            '{\n  "version": 6,\n  "terms": []\n}\n', encoding="utf-8"
        )
    if not SETTINGS_PATH.exists():
        from .settings import save_settings, TranslationSettings

        save_settings(TranslationSettings(), SETTINGS_PATH)
