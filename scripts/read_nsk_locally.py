"""Locate an NSK evidence card and optionally inspect the matching page in a local PDF."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("card", help="NSK card ID, for example nsk_vibration")
    parser.add_argument("--local-pdf", type=Path, help="an authorized local copy of the linked NSK edition")
    parser.add_argument("--term", help="case-insensitive local text lookup on the verified page")
    args = parser.parse_args()
    if args.term and not args.local_pdf:
        parser.error("--term requires --local-pdf")
    rows = map(json.loads, (ROOT / "data/corpus/cards_v4_overrides.jsonl").read_text(encoding="utf-8").splitlines())
    card = next((row for row in rows if row["chunk_id"] == args.card and row.get("pdf_page")), None)
    if card is None:
        parser.error(f"unknown NSK card {args.card!r}")
    print(f"{card['source_title']} · {card['page']} · PDF page {card['pdf_page']}\n{card['source_url']}")
    if args.local_pdf:
        if hashlib.sha256(args.local_pdf.read_bytes()).hexdigest() != card["source_sha256"]:
            parser.error("the local PDF does not match the pinned NSK edition")
        if args.term:
            try:
                from pypdf import PdfReader
            except ImportError:
                parser.error("local text lookup requires pypdf")
            page = PdfReader(args.local_pdf).pages[card["pdf_page"] - 1]
            haystack = " ".join((page.extract_text() or "").casefold().split())
            print(f"Local page contains the search term: {'yes' if args.term.casefold() in haystack else 'no'}")


if __name__ == "__main__":
    main()
