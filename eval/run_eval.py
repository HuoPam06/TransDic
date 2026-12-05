"""Chay bo mau danh gia dich va xuat JSON/CSV de nguoi doc cham bang mat.

Khong tu dong cham diem: file ket qua chi gom ban goc, ban dich, tham chieu
neu co, thoi gian va canh bao.

Chay:
    python eval/run_eval.py
    python eval/run_eval.py --limit 5 --beam 1
    python eval/run_eval.py --model models/nllb-1.3b-ct2-int8 --out eval/out
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from transdic.engine import TranslatorEngine
from transdic.glossary import Glossary
from transdic.paths import (
    DEFAULT_VARIANT,
    LEGACY_GLOSSARY_PATH,
    model_dir,
    resolve_glossary_path,
    resolve_variant,
)
from transdic.settings import TranslationSettings, load_settings

SAMPLES = ROOT / "eval" / "samples.json"
DEFAULT_OUT = ROOT / "eval" / "out"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=Path, default=SAMPLES)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--model",
        type=Path,
        default=None,
        help="Thu muc model CTranslate2 (mac dinh theo bien the dang co)",
    )
    parser.add_argument(
        "--glossary",
        type=Path,
        default=None,
        help="File glossary (mac dinh data/glossary.v6.json hoac file cu)",
    )
    parser.add_argument("--beam", type=int, default=None, help="Ghi de beam_size")
    parser.add_argument(
        "--limit", type=int, default=0, help="Chi chay N mau moi chieu (0 = tat ca)"
    )
    parser.add_argument(
        "--no-glossary", action="store_true", help="Tat glossary de so sanh"
    )
    return parser.parse_args()


def pick_model(explicit: Path | None) -> Path:
    if explicit is not None:
        return explicit
    variant = resolve_variant(DEFAULT_VARIANT)
    return model_dir(variant)


def main() -> int:
    args = parse_args()
    if not args.samples.exists():
        print(f"Loi: khong tim thay {args.samples}", file=sys.stderr)
        return 2

    payload = json.loads(args.samples.read_text(encoding="utf-8"))
    glossary_path = args.glossary or resolve_glossary_path()
    if not glossary_path.exists() and LEGACY_GLOSSARY_PATH.exists():
        glossary_path = LEGACY_GLOSSARY_PATH

    settings_path = ROOT / "data" / "settings.json"
    settings = load_settings(settings_path)
    if args.beam is not None:
        settings = settings.merged(beam_size=args.beam)

    glossary = (
        Glossary.load(glossary_path, enabled_domains=settings.enabled_domains)
        if glossary_path.exists()
        else None
    )

    model_path = pick_model(args.model)
    if not (model_path / "model.bin").exists():
        print(f"Loi: khong tim thay model tai {model_path}", file=sys.stderr)
        return 2

    engine = TranslatorEngine(model_path)
    print(f"Model   : {model_path}")
    print(f"Glossary: {glossary_path} ({len(glossary) if glossary else 0} thuat ngu)")
    print(f"Settings: beam={settings.beam_size}, domains={settings.enabled_domains}")
    engine.load()

    rows: list[dict] = []
    directions = (("en_vi", "en", "vi"), ("vi_en", "vi", "en"))
    for key, source, target in directions:
        samples = payload.get(key, [])
        if args.limit > 0:
            samples = samples[: args.limit]
        print(f"\n== {source} -> {target}: {len(samples)} mau ==")
        for index, sample in enumerate(samples, 1):
            text = sample.get("source", "")
            started = time.perf_counter()
            try:
                result = engine.translate(
                    text,
                    source,
                    target,
                    glossary=glossary,
                    use_glossary=not args.no_glossary,
                    settings=settings,
                )
                output = result.text
                warnings = result.warnings
            except Exception as exc:  # noqa: BLE001 - ghi lai de xem lai
                output = ""
                warnings = [f"{type(exc).__name__}: {exc}"]
            elapsed = time.perf_counter() - started
            rows.append(
                {
                    "id": sample.get("id", f"{key}-{index:02d}"),
                    "direction": f"{source}->{target}",
                    "source": text,
                    "reference": sample.get("reference", ""),
                    "output": output,
                    "elapsed_s": round(elapsed, 3),
                    "warnings": " | ".join(warnings),
                }
            )
            preview = output.replace("\n", " ")[:90]
            print(f"  [{index:02d}] {elapsed:5.2f}s  {preview}")

    args.out.mkdir(parents=True, exist_ok=True)
    json_path = args.out / "results.json"
    csv_path = args.out / "results.csv"

    json_path.write_text(
        json.dumps(
            {
                "model": str(model_path),
                "glossary": str(glossary_path),
                "beam_size": settings.beam_size,
                "use_glossary": not args.no_glossary,
                "rows": rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "id",
                "direction",
                "source",
                "reference",
                "output",
                "elapsed_s",
                "warnings",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nDa ghi {len(rows)} dong:")
    print(f"  {json_path}")
    print(f"  {csv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
