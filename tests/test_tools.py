import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.tools import ToolError, query_depth, search_docs


class DepthToolTest(unittest.TestCase):
    def test_known_value(self):
        out = query_depth(8, "p99")
        self.assertEqual(out["value"], 4.64)
        self.assertEqual(out["time_h"], 80)
        self.assertEqual(out["unit"], "um")

    def test_rejects_unknown_stage(self):
        with self.assertRaises(ToolError):
            query_depth(10, "p99")

    def test_rejects_unknown_metric(self):
        with self.assertRaises(ToolError):
            query_depth(8, "rms")


class DocsToolTest(unittest.TestCase):
    def test_stop_reason(self):
        hits = search_docs("why did the test stop at 326 h sensor range", 3)
        self.assertEqual(hits[0]["chunk_id"], "prov_stop")

    def test_regime_boundary(self):
        hits = search_docs("wear regime boundaries 95 245", 3)
        self.assertEqual(hits[0]["chunk_id"], "paper_regimes")

    def test_empty_query_rejected(self):
        with self.assertRaises(ValueError):
            search_docs("  ")


if __name__ == "__main__":
    unittest.main()
