"""Run the report's 326 h claim checker probe without model calls."""

import argparse
import json
from pathlib import Path

from src.agents.synthesis import verify_claims

ROOT = Path(__file__).resolve().parents[1]


def probe() -> dict:
    cards = (ROOT / "data/corpus/cards.jsonl").read_text(encoding="utf-8").splitlines()
    stop_card = next(card for card in map(json.loads, cards) if card["chunk_id"] == "prov_stop")
    cases = (
        ("The test stopped at the instrument limit at 326 h.", True),
        ("The specimen physically failed at 326 h.", False),
    )
    results = []
    for text, consistent in cases:
        claim = {"text": text, "citations": [stop_card["chunk_id"]], "data": []}
        accepted, _ = verify_claims([claim], [stop_card], [])
        results.append({"claim": text, "consistent_with_card": consistent, "accepted": bool(accepted)})
    return {"source_id": stop_card["chunk_id"], "cases": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write the probe results as JSON")
    args = parser.parse_args()
    text = json.dumps(probe(), indent=2) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
