"""Pipeline dich: tien xu ly -> bao ve -> tach cau -> batch -> hau xu ly."""

from __future__ import annotations

import logging
import time
import threading
from dataclasses import dataclass, field
from typing import Callable

from .backend import TranslationBackend
from .glossary import Glossary, Protection
from .protection import (
    LiteralProtector,
    TokenTable,
    basic_normalize,
    capitalize_after_restore,
    clean_output,
    collapse_whitespace,
    fix_punctuation,
    has_translatable_text,
    looks_degenerate,
    match_initial_case,
)
from .segmenter import TEXT, split_segments
from .settings import TranslationSettings

logger = logging.getLogger(__name__)

Progress = Callable[[int, int], None]


@dataclass
class TranslationResult:
    text: str
    segments: int
    elapsed: float
    warnings: list[str] = field(default_factory=list)


class TranslationCancelled(Exception):
    """Nguoi dung bam Huy."""


@dataclass
class _Job:
    segment_index: int
    sub_index: int
    text: str
    original_text: str
    protection: Protection | None
    literal_ids: set[int]
    output: str = ""


class TranslationPipeline:
    def __init__(self, backend: TranslationBackend) -> None:
        self.backend = backend
        self.protector = LiteralProtector()

    def translate(
        self,
        text: str,
        source: str = "en",
        target: str = "vi",
        glossary: Glossary | None = None,
        use_glossary: bool = True,
        settings: TranslationSettings | None = None,
        progress: Progress | None = None,
        cancel: threading.Event | None = None,
    ) -> TranslationResult:
        started = time.perf_counter()
        settings = settings or TranslationSettings()

        if not text.strip():
            return TranslationResult("", 0, 0.0)

        self.backend.load()
        active_glossary = glossary if (glossary and use_glossary) else None
        warnings: list[str] = []

        # 1. Chuan hoa + bao ve code/URL/so/ten bien truoc khi tach cau.
        document = basic_normalize(text)
        table = TokenTable()
        literal = self.protector.protect(document, table)
        document = collapse_whitespace(literal.text)

        segments = split_segments(document)
        jobs, jobs_by_segment = self._build_jobs(
            segments, active_glossary, source, settings, table
        )

        if not jobs and not jobs_by_segment:
            return TranslationResult(
                text=table.restore(document),
                segments=0,
                elapsed=time.perf_counter() - started,
                warnings=warnings,
            )

        # 2. Dich theo batch, retry rieng cac cau loi.
        total = len(jobs)
        done = 0
        batch_size = max(1, int(settings.batch_size))
        for start in range(0, total, batch_size):
            if cancel is not None and cancel.is_set():
                raise TranslationCancelled()

            batch = jobs[start:start + batch_size]
            outputs = self.backend.translate_batch(
                [job.text for job in batch], source, target, settings
            )
            outputs = list(outputs) + [""] * (len(batch) - len(outputs))

            retry_tokens: list[_Job] = []
            retry_degenerate: list[_Job] = []
            retry_no_glossary: list[_Job] = []

            for job, output in zip(batch, outputs):
                output = clean_output(output)
                missing_literal = table.missing(output, job.literal_ids)
                if missing_literal:
                    message = (
                        "Token code/URL/số bị mất/biến dạng ở câu: "
                        f"{job.original_text!r}"
                    )
                    logger.warning(message)
                    warnings.append(message)
                    retry_tokens.append(job)
                elif job.protection is not None and job.protection.missing(output):
                    message = (
                        f"Token glossary bị mất/biến dạng ở câu: {job.original_text!r}"
                    )
                    logger.warning(message)
                    warnings.append(message)
                    retry_tokens.append(job)
                elif looks_degenerate(job.original_text, output):
                    message = f"Bản dịch lặp/rỗng, thử lại: {job.original_text!r}"
                    logger.warning(message)
                    warnings.append(message)
                    retry_degenerate.append(job)
                else:
                    job.output = output

            # Thu lai voi repetition_penalty=1.0: NLLB hay lam mat token khi
            # phat 1.15, nhat la token o cuoi cau.
            if retry_tokens:
                token_alt = settings.merged(
                    beam_size=5,
                    no_repeat_ngram_size=3,
                    repetition_penalty=1.0,
                )
                token_outputs = self.backend.translate_batch(
                    [job.text for job in retry_tokens], source, target, token_alt
                )
                token_outputs = list(token_outputs) + [""] * (
                    len(retry_tokens) - len(token_outputs)
                )
                for job, output in zip(retry_tokens, token_outputs):
                    output = clean_output(output)
                    still_missing = table.missing(output, job.literal_ids) or (
                        job.protection is not None
                        and job.protection.missing(output)
                    )
                    if still_missing:
                        retry_no_glossary.append(job)
                    else:
                        job.output = output

            if retry_degenerate:
                alt = settings.merged(
                    beam_size=5,
                    no_repeat_ngram_size=3,
                    repetition_penalty=max(1.2, float(settings.repetition_penalty)),
                )
                retry_outputs = self.backend.translate_batch(
                    [job.text for job in retry_degenerate], source, target, alt
                )
                retry_outputs = list(retry_outputs) + [""] * (
                    len(retry_degenerate) - len(retry_outputs)
                )
                for job, output in zip(retry_degenerate, retry_outputs):
                    output = clean_output(output)
                    if (
                        job.protection is not None
                        and job.protection.missing(output)
                    ) or looks_degenerate(job.original_text, output):
                        retry_no_glossary.append(job)
                    else:
                        job.output = output

            if retry_no_glossary:
                alt = settings.merged(beam_size=5, no_repeat_ngram_size=3)
                retry_outputs = self.backend.translate_batch(
                    [job.original_text for job in retry_no_glossary],
                    source,
                    target,
                    alt,
                )
                retry_outputs = list(retry_outputs) + [""] * (
                    len(retry_no_glossary) - len(retry_outputs)
                )
                for job, output in zip(retry_no_glossary, retry_outputs):
                    output = clean_output(output)
                    missing_literal = table.missing(output, job.literal_ids)
                    if missing_literal or looks_degenerate(job.original_text, output):
                        message = (
                            "Không khôi phục được code/URL/số sau khi dịch, "
                            f"giữ nguyên câu gốc: {job.original_text!r}"
                        )
                        logger.warning(message)
                        warnings.append(message)
                        output = job.original_text
                    job.output = output

            done += len(batch)
            if progress is not None:
                progress(done, total)

        for job in jobs:
            if not job.output:
                job.output = job.original_text

        # 3. Ghep lai theo dung thu tu dong/bullet, roi khoi phuc token.
        pieces: list[str] = []
        for index, (kind, chunk) in enumerate(segments):
            if kind != TEXT or index not in jobs_by_segment:
                pieces.append(chunk)
                continue

            merged = " ".join(
                job.output for job in sorted(jobs_by_segment[index], key=lambda j: j.sub_index)
            )
            merged = fix_punctuation(clean_output(merged))
            merged = match_initial_case(chunk, merged)
            # Khoi phuc va viet hoa theo tung cau: neu chi lam o cuoi ca van
            # ban thi cac cau sau bat dau bang thuat ngu se bi viet thuong.
            merged = table.restore(merged)
            merged = capitalize_after_restore(chunk, merged, table)
            leading = chunk[: len(chunk) - len(chunk.lstrip())]
            trailing = chunk[len(chunk.rstrip()):]
            pieces.append(f"{leading}{merged}{trailing}")

        final = "".join(pieces)
        # Phong khi con token nam ngoai cac doan TEXT (hiem).
        final = table.restore(final)
        return TranslationResult(
            text=final,
            segments=len(jobs_by_segment),
            elapsed=time.perf_counter() - started,
            warnings=warnings,
        )

    def _build_jobs(
        self,
        segments: list[tuple[str, str]],
        glossary: Glossary | None,
        source: str,
        settings: TranslationSettings,
        table: TokenTable,
    ) -> tuple[list[_Job], dict[int, list[_Job]]]:
        jobs: list[_Job] = []
        jobs_by_segment: dict[int, list[_Job]] = {}

        for index, (kind, chunk) in enumerate(segments):
            if kind != TEXT or not has_translatable_text(chunk):
                continue

            body = collapse_whitespace(chunk).strip()
            if not body:
                continue

            for sub_index, part in enumerate(
                _split_for_limit(body, settings.max_input_chars)
            ):
                if not has_translatable_text(part):
                    continue
                protection = (
                    glossary.protect(part, source, table)
                    if glossary is not None
                    else None
                )
                job_text = protection.text if protection is not None else part
                job = _Job(
                    segment_index=index,
                    sub_index=sub_index,
                    text=job_text,
                    original_text=part,
                    protection=protection,
                    literal_ids=table.ids_in(part),
                )
                # Doan chi con token (vi du ca cau la mot thuat ngu) khong can
                # goi model: khoi phuc thang se tranh hallucination.
                if not has_translatable_text(job_text):
                    job.output = job_text
                else:
                    jobs.append(job)
                jobs_by_segment.setdefault(index, []).append(job)

        return jobs, jobs_by_segment


def _split_for_limit(text: str, limit: int) -> list[str]:
    """Chia cau qua dai tai dau cau, han che cat giua cau."""
    limit = max(120, int(limit))
    if len(text) <= limit:
        return [text]

    parts: list[str] = []
    remaining = text
    while len(remaining) > limit:
        window = remaining[:limit]
        cut = -1
        for separator in ("; ", ": ", ", ", " — ", " – "):
            position = window.rfind(separator)
            if position > cut:
                cut = position + len(separator)
        if cut < limit // 3:
            position = window.rfind(" ")
            if position > 0:
                cut = position + 1
        if cut <= 0:
            cut = limit
        parts.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()

    if remaining:
        parts.append(remaining)
    return parts
