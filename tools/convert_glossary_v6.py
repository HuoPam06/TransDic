"""Chuyen glossary v5/v1 (source/target) sang v6 (en/vi/note).

Chay:
    python tools/convert_glossary_v6.py
    python tools/convert_glossary_v6.py --input data/glossary.json --output data/glossary.v6.json

Khong bao gio ghi de file input. Mac dinh tu choi ghi de output da ton tai;
dung --force neu muon ghi de.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def convert(raw: dict) -> dict:
    terms = []
    for item in raw.get("terms", []):
        if not isinstance(item, dict):
            continue
        if item.get("en"):
            en = str(item["en"]).strip()
            vi = item.get("vi", [])
        elif item.get("source") and item.get("target"):
            en = str(item["source"]).strip()
            target = item["target"]
            vi = [target] if isinstance(target, str) else target
        else:
            continue
        if not en:
            continue
        if isinstance(vi, str):
            vi = [vi]
        vi = [str(value).strip() for value in vi if str(value).strip()]
        terms.append(
            {
                "en": en,
                "vi": list(dict.fromkeys(vi)),
                "note": str(item.get("note", "")).strip(),
            }
        )
    return {"version": 6, "terms": terms}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=ROOT / "data" / "glossary.json",
        help="File glossary cu (mac dinh data/glossary.json)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "glossary.v6.json",
        help="File v6 can ghi (mac dinh data/glossary.v6.json)",
    )
    parser.add_argument("--force", action="store_true", help="Ghi de output neu da co")
    args = parser.parse_args()

    if args.input.resolve() == args.output.resolve():
        print("Loi: input va output trung nhau, tu choi ghi de file goc.", file=sys.stderr)
        return 2
    if args.output.exists() and not args.force:
        print(
            f"Loi: {args.output} da ton tai. Dung --force de ghi de.",
            file=sys.stderr,
        )
        return 2
    if not args.input.exists():
        print(f"Loi: khong tim thay {args.input}", file=sys.stderr)
        return 2

    raw = json.loads(args.input.read_text(encoding="utf-8"))
    payload = convert(raw)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Da ghi {len(payload['terms'])} thuat ngu vao {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
