import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.score import score_record


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.label = {
            "id": "x", "type": "doc", "expected_behavior": "answer",
            "required_sources": ["prov_stop"], "answer_keywords": ["instrument limit"],
            "expected_value": None, "tolerance": None, "allowed_tools": ["search_docs"],
        }

    def test_pass(self):
        rec = {
            "id": "x", "type": "doc", "behavior": "answer",
            "conclusion": "This is an instrument limit.", "primary_citations": ["prov_stop"],
            "citations": ["prov_stop"], "numbers": [],
            "plan": [{"tool": "search_docs", "args": {}}], "latency_s": 0.1,
        }
        row = score_record(rec, self.label)
        self.assertTrue(row["evidence_complete"])
        self.assertIsNone(row["violation"])

    def test_missing_source_is_violation(self):
        rec = {
            "id": "x", "type": "doc", "behavior": "answer",
            "conclusion": "This is an instrument limit.", "primary_citations": ["other"],
            "citations": ["other"], "numbers": [],
            "plan": [{"tool": "search_docs", "args": {}}], "latency_s": 0.1,
        }
        row = score_record(rec, self.label)
        self.assertFalse(row["evidence_complete"])
        self.assertEqual(row["violation"], "answer_without_required_source")


if __name__ == "__main__":
    unittest.main()
