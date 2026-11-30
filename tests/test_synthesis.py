import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.agents.synthesis import verify_claims


class ClaimVerificationTest(unittest.TestCase):
    def setUp(self):
        self.docs = [
            {"chunk_id": "prov_stop", "doc": "provenance", "section": "End", "page": 2,
             "text": "The test stopped at 326 h because vibration exceeded the sensor range; this is an instrument limit."},
            {"chunk_id": "paper", "doc": "paper", "section": "Regimes", "page": 1,
             "text": "Nominal transitions are about 95 h and 245 h."},
        ]
        self.data = [
            {"stage": 8, "time_h": 80, "metric": "p99", "value": 4.64, "unit": "um"},
            {"stage": 30, "time_h": 326, "metric": "p99", "value": 18.12, "unit": "um"},
        ]

    def test_accepts_supported_claim(self):
        claims = [{"text": "The test stopped at 326 h at the sensor limit.", "citations": ["prov_stop"]}]
        ok, bad = verify_claims(claims, self.docs, self.data)
        self.assertEqual(len(ok), 1)
        self.assertEqual(bad, [])

    def test_rejects_hallucinated_number(self):
        claims = [{"text": "The transition is at 500 h.", "citations": ["paper"]}]
        ok, bad = verify_claims(claims, self.docs, self.data)
        self.assertEqual(ok, [])
        self.assertEqual(len(bad), 1)
        self.assertIn("numbers not in evidence", bad[0]["reason"])

    def test_accepts_data_claim(self):
        claims = [{"text": "Stage 8 p99 is 4.64 um.", "data": ["stage 8 p99"]}]
        ok, _ = verify_claims(claims, self.docs, self.data)
        self.assertEqual(len(ok), 1)

    def test_rejects_uncited_claim(self):
        ok, bad = verify_claims([{"text": "The bearing failed."}], self.docs, self.data)
        self.assertEqual(ok, [])
        self.assertEqual(bad[0]["reason"], "no citation or data reference")


if __name__ == "__main__":
    unittest.main()
