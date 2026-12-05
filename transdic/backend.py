"""Lop backend dich, tach phan goi model khoi pipeline.

Hien tai chi co NLLB-200 qua CTranslate2. Sau nay co the them backend khac
(ViAI Translate v2 da chuyen sang CTranslate2...) ma khong sua pipeline.
"""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Sequence

import ctranslate2

from .settings import TranslationSettings
from .tokenizer import NllbTokenizer

ENG = "eng_Latn"
VIE = "vie_Latn"

LANGUAGES = {
    "en": ("English", ENG),
    "vi": ("Tiếng Việt", VIE),
}


class TranslationBackend(ABC):
    """Interface toi thieu ma pipeline can."""

    @property
    @abstractmethod
    def is_ready(self) -> bool:
        ...

    @abstractmethod
    def load(self) -> None:
        ...

    @abstractmethod
    def unload(self) -> None:
        ...

    @abstractmethod
    def translate_batch(
        self,
        texts: Sequence[str],
        source: str,
        target: str,
        settings: TranslationSettings,
    ) -> list[str]:
        """Dich mot lo van ban, tra ve dung thu tu."""


class CTranslate2Backend(TranslationBackend):
    """NLLB-200 1.3B int8 tren CPU."""

    def __init__(self, model_dir: Path, threads: int | None = None) -> None:
        self.model_dir = Path(model_dir)
        self.threads = threads
        self._tokenizer: NllbTokenizer | None = None
        self._translator: ctranslate2.Translator | None = None
        self._lock = threading.Lock()
        self._ready = threading.Event()

    @property
    def is_ready(self) -> bool:
        return self._ready.is_set()

    def load(self) -> None:
        if self._ready.is_set():
            return
        with self._lock:
            if self._ready.is_set():
                return
            if not (self.model_dir / "model.bin").exists():
                raise FileNotFoundError(f"Không tìm thấy model tại {self.model_dir}")
            self._tokenizer = NllbTokenizer(self.model_dir)
            self._translator = ctranslate2.Translator(
                str(self.model_dir),
                device="cpu",
                compute_type="int8",
                inter_threads=1,
                intra_threads=self.threads or 0,
            )
            self._ready.set()

    def unload(self) -> None:
        with self._lock:
            self._translator = None
            self._tokenizer = None
            self._ready.clear()

    def translate_batch(
        self,
        texts: Sequence[str],
        source: str,
        target: str,
        settings: TranslationSettings,
    ) -> list[str]:
        if not texts:
            return []
        self.load()
        assert self._tokenizer is not None and self._translator is not None

        src_lang = LANGUAGES[source][1]
        tgt_lang = LANGUAGES[target][1]

        # Moi van ban co the thanh nhieu chunk neu vuot gioi han token.
        jobs: list[tuple[int, list[str]]] = []
        for index, text in enumerate(texts):
            for chunk in self._encode_chunks(text, src_lang, settings.max_input_tokens):
                jobs.append((index, chunk))

        if not jobs:
            return [""] * len(texts)

        source_lengths = [max(1, len(tokens) - 2) for _, tokens in jobs]
        if settings.max_decoding_length is not None:
            max_output = int(settings.max_decoding_length)
        else:
            factor = settings.max_decoding_length_factor
            max_output = min(
                settings.max_decoding_length_cap,
                max(
                    settings.min_decoding_length,
                    int(max(source_lengths) * factor) + 8,
                ),
            )
        min_output = min(settings.min_decoding_length, max_output)

        results = self._translator.translate_batch(
            [tokens for _, tokens in jobs],
            target_prefix=[[tgt_lang]] * len(jobs),
            beam_size=int(settings.beam_size),
            no_repeat_ngram_size=int(settings.no_repeat_ngram_size),
            repetition_penalty=float(settings.repetition_penalty),
            length_penalty=float(settings.length_penalty),
            max_decoding_length=max_output,
            min_decoding_length=min_output,
        )

        outputs: dict[int, list[str]] = {}
        for (index, _), result in zip(jobs, results):
            tokens = result.hypotheses[0]
            if tokens and tokens[0] == tgt_lang:
                tokens = tokens[1:]
            outputs.setdefault(index, []).append(self._tokenizer.decode(tokens))

        return [" ".join(outputs.get(index, [])) for index in range(len(texts))]

    def _encode_chunks(
        self, text: str, src_lang: str, max_tokens: int
    ) -> list[list[str]]:
        """Ma hoa va chia nho theo ranh gioi tu neu vuot gioi han model."""
        assert self._tokenizer is not None
        tokens = self._tokenizer.encode(text, src_lang)
        if len(tokens) <= max_tokens:
            return [tokens]

        chunks: list[list[str]] = []
        remaining = tokens
        while remaining:
            if len(remaining) <= max_tokens:
                chunks.append(remaining)
                break
            head = remaining[:max_tokens]
            cut = len(head)
            for back in range(len(head) - 1, max(len(head) - 80, 0), -1):
                if head[back].startswith("\u2581"):
                    cut = back
                    break
            chunks.append(head[:cut])
            remaining = remaining[cut:]
        return chunks
