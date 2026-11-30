import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.agents.evidence import assess, normalize_needs, repair, select_docs
from src.tools import search_docs


class EvidenceTest(unittest.TestCase):
    def test_normalize_strings_and_objects(self):
        needs = normalize_needs(["regime boundaries 95 245", {"kind": "data", "stage": 8, "metric": "p99"}])
        self.assertEqual(needs[0]["kind"], "doc")
        self.assertEqual(needs[1]["kind"], "data")

    def test_select_prefers_boundary_card(self):
        docs = search_docs("wear regime boundaries 95 245 stage-to-hour", 5)
        needs = normalize_needs([
            {"kind": "doc", "query": "wear regime boundaries 95 245"},
            {"kind": "doc", "query": "stage to hour table 190 h"},
        ])
        picked = [d["chunk_id"] for d in select_docs(needs, docs)]
        self.assertIn("paper_regimes", picked)

    def test_repair_adds_missing_card(self):
        docs = search_docs("unrelated lubrication topic", 2)
        needs = normalize_needs([{"kind": "doc", "query": "stage 1 partial circumference excluded"}])
        out_docs, _, report = repair(needs, docs, [])
        self.assertIn("prov_stage1", [d["chunk_id"] for d in out_docs])
        self.assertTrue(report["added_cards"])


if __name__ == "__main__":
    unittest.main()
