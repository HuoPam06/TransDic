"""Tai model ve may. Chi can mot lan, sau do chay offline."""

from __future__ import annotations

import socket
from pathlib import Path
from typing import Callable

FILES = ["*.bin", "*.json", "*.model", "*.txt", "LICENSE", "README.md"]


class DownloadError(Exception):
    pass


def has_model(model_dir: Path) -> bool:
    return (Path(model_dir) / "model.bin").exists()


def model_size_mb(model_dir: Path) -> float:
    path = Path(model_dir) / "model.bin"
    return path.stat().st_size / 1024 / 1024 if path.exists() else 0.0


def check_network(host: str = "huggingface.co", port: int = 443) -> bool:
    try:
        socket.create_connection((host, port), timeout=8).close()
        return True
    except OSError:
        return False


def download(
    model_dir: Path,
    repo: str,
    progress: Callable[[str], None] | None = None,
    cancel: "object | None" = None,
) -> None:
    """Tai model. Nem DownloadError neu that bai."""
    model_dir = Path(model_dir)

    if has_model(model_dir):
        if progress:
            progress("Model đã có sẵn")
        return

    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:  # pragma: no cover - loi cai dat
        raise DownloadError(
            "Thiếu thư viện huggingface_hub. Chạy: pip install -r requirements.txt"
        ) from exc

    if progress:
        progress("Đang kiểm tra kết nối mạng…")
    if not check_network():
        raise DownloadError(
            "Không có kết nối mạng.\n\n"
            "Cần mạng một lần duy nhất để tải model.\n"
            "Nếu máy không có mạng, hãy chép thư mục models/ từ máy khác sang."
        )

    if progress:
        progress(f"Đang tải model {repo}. Vui lòng chờ…")

    try:
        snapshot_download(repo, local_dir=str(model_dir), allow_patterns=FILES)
    except Exception as exc:  # noqa: BLE001 - bao loi cho nguoi dung
        raise DownloadError(f"Tải model thất bại:\n\n{exc}") from exc

    if not has_model(model_dir):
        raise DownloadError("Tải xong nhưng không tìm thấy model.bin.")

    if progress:
        progress("Tải xong")
