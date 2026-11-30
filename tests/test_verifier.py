import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.agents.verifier import check


class VerifierTest(unittest.TestCase):
    def test_numeric_needs_depth(self):
        errs = check("What is the p99 depth at stage 8?", [], refuse=False)
        self.assertTrue(any("query_depth" in e for e in errs))

    def test_numeric_ok(self):
        plan = [{"tool": "query_depth", "args": {"stage": 8, "metric": "p99"}}]
        self.assertEqual(check("What is the p99 depth at stage 8?", plan), [])

    def test_doc_needs_search(self):
        errs = check("Why did the test stop?", [], refuse=False)
        self.assertTrue(any("search_docs" in e for e in errs))

    def test_unsupported_requires_refusal(self):
        plan = [{"tool": "search_docs", "args": {"query": "remaining life", "k": 3}}]
        errs = check("How much remaining life is left?", plan, refuse=False)
        self.assertTrue(any("refuse" in e for e in errs))

    def test_structured_data_need(self):
        needs = [{"kind": "data", "stage": 15, "metric": "p99"}]
        plan = [{"tool": "query_depth", "args": {"stage": 8, "metric": "p99"}}]
        errs = check("Compare stage 8 and stage 15 p99", plan, needs=needs)
        self.assertTrue(any("R1b data need" in e for e in errs))

    def test_distinct_doc_needs(self):
        needs = [{"kind": "doc", "query": "regime boundaries"}, {"kind": "doc", "query": "stage hour table"}]
        plan = [{"tool": "search_docs", "args": {"query": "everything", "k": 3}}]
        errs = check("Which regime is stage 15 in?", plan, needs=needs)
        self.assertTrue(any("distinct searches" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
