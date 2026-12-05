"""Bo may dich: NLLB-200 1.3B qua CTranslate2 (CPU, int8).

Toan bo xu ly chay tren may, khong goi mang. Pipeline nam o pipeline.py,
backend model nam o backend.py.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable

from .backend import CTranslate2Backend, LANGUAGES, TranslationBackend
from .glossary import Glossary
from .pipeline import (
    Progress,
    TranslationCancelled,
    TranslationPipeline,
    TranslationResult,
)
from .settings import TranslationSettings

__all__ = [
    "LANGUAGES",
    "TranslatorEngine",
    "TranslationCancelled",
    "TranslationResult",
    "Progress",
]

ProgressCallback = Callable[[int, int], None]


class TranslatorEngine:
    """Boc backend + pipeline, an toan khi goi tu nhieu luong."""

    def __init__(
        self,
        model_dir: Path,
        threads: int | None = None,
        backend: TranslationBackend | None = None,
    ) -> None:
        self.model_dir = Path(model_dir)
        self.threads = threads
        self.backend = backend or CTranslate2Backend(self.model_dir, threads)
        self.pipeline = TranslationPipeline(self.backend)

    # ------------------------------------------------------------------ nap

    @property
    def is_ready(self) -> bool:
        return self.backend.is_ready

    def load(self) -> None:
        self.backend.load()

    def unload(self) -> None:
        self.backend.unload()

    def switch_model(self, model_dir: Path) -> None:
        """Doi sang model khac: go model cu roi nap model moi."""
        target = Path(model_dir)
        if target == self.model_dir and self.is_ready:
            return
        self.backend.unload()
        self.model_dir = target
        if isinstance(self.backend, CTranslate2Backend):
            self.backend.model_dir = target
        self.backend.load()

    # -------------------------------------------------------------- dich

    def translate(
        self,
        text: str,
        source: str = "en",
        target: str = "vi",
        glossary: Glossary | None = None,
        use_glossary: bool = True,
        beam_size: int | None = None,
        progress: Progress | None = None,
        cancel: threading.Event | None = None,
        settings: TranslationSettings | None = None,
    ) -> TranslationResult:
        """Dich van ban, giu nguyen bo cuc dong va khoang trang."""
        active = settings or TranslationSettings()
        if beam_size is not None:
            active = active.merged(beam_size=beam_size)
        return self.pipeline.translate(
            text,
            source=source,
            target=target,
            glossary=glossary,
            use_glossary=use_glossary,
            settings=active,
            progress=progress,
            cancel=cancel,
        )
