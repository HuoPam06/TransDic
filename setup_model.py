"""Tai model dich ve may (chi can chay MOT lan).

Sau khi tai xong, ung dung chay hoan toan offline.
Tai model NLLB-200 1.3B (chat luong cao).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from transdic.paths import MODEL_VARIANTS, MODELS_DIR  # noqa: E402

FILES = ["*.bin", "*.json", "*.model", "*.txt", "LICENSE", "README.md"]


def probe(url: str) -> bool:
    """Kiem tra co mang khong, de bao loi ro rang thay vi treo."""
    import socket

    try:
        socket.create_connection(("huggingface.co", 443), timeout=8).close()
        return True
    except OSError:
        return False


def main() -> int:
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        print("Thieu thu vien. Chay: pip install -r requirements.txt")
        return 1

    missing = [
        (key, info)
        for key, info in MODEL_VARIANTS.items()
        if not (MODELS_DIR / info["dir"] / "model.bin").exists()
    ]
    if not missing:
        print(f"Tat ca model da co san tai {MODELS_DIR}")
        return 0

    if not probe("https://huggingface.co"):
        print("Khong co ket noi mang. Can tai model mot lan truoc khi dung offline.")
        return 1

    for key, info in missing:
        target = MODELS_DIR / info["dir"]
        print(f"Dang tai {info['label']} ({info['repo']})... chi mot lan.")
        snapshot_download(info["repo"], local_dir=str(target), allow_patterns=FILES)
        print(f"  -> {target}")

    print(f"Xong. Model luu tai: {MODELS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
