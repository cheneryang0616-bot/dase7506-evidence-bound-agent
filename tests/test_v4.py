from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.annotate_maintenance import corpus, main as annotation_main, packet, read_labels, report
from scripts.backtest_xjtu_sy import measurement_rows
from src.agents.common import normalize_plan
from src.answer import build
from src.llm import client
from src.score import _matches_evidence
from src.tools import ToolError, bracket_inspections, lookup_inspection, query_depth, search_docs
from src.tools.depth import valid_stages

ROOT = Path(__file__).resolve().parents[1]


class VersionedEvidenceTest(unittest.TestCase):
    def test_versions_expose_different_samples(self):
        with patch.dict(os.environ, {"EVIDENCE_DATA_PROFILE": "legacy"}):
            self.assertEqual(query_depth(30, "p99")["value"], 18.12)
            with self.assertRaises(ToolError):
                query_depth(3, "p99")
        with patch.dict(os.environ, {"EVIDENCE_DATA_PROFILE": "v4"}):
            self.assertEqual(valid_stages(), tuple(range(2, 31)))
            self.assertAlmostEqual(query_depth(30, "p99")["value"], 17.606707, places=6)
            with self.assertRaisesRegex(ToolError, "no_3d"):
                query_depth(1, "p99")
            with self.assertRaises(ToolError):
                query_depth(3, "profile_top10")
            for stage in valid_stages():
                p99, p999, maximum = [query_depth(stage, m)["value"] for m in ("p99", "p99_9", "max")]
                self.assertTrue(0 <= p99 <= p999 <= maximum)

    def test_temporal_status_and_boundaries(self):
        with patch.dict(os.environ, {"EVIDENCE_DATA_PROFILE": "v4"}):
            self.assertIsNone(lookup_inspection(1)["inspection_h"])
            self.assertEqual(lookup_inspection(18)["inspection_readme_raw_h"], 2210)
            self.assertEqual(lookup_inspection(30)["test_event"], "instrument_limit")
            self.assertEqual(bracket_inspections(95)["before"]["stage"], 9)
            self.assertEqual(bracket_inspections(245)["after"]["stage"], 22)
            self.assertEqual(bracket_inspections(326)["before"]["stage"], 30)
            with self.assertRaises(ToolError):
                bracket_inspections(327)
            with self.assertRaises(ToolError):
                lookup_inspection(True)

    def test_structured_bracket_survives_through_answer(self):
        with patch.dict(os.environ, {"EVIDENCE_DATA_PROFILE": "v4"}):
            plan = normalize_plan([{"tool": "bracket_inspections", "args": {"hour": 95}}])
            answer = build("Which inspections bracket 95 h?", {"plan": plan})
            self.assertIn("readme_time", answer["primary_citations"])
            self.assertTrue(_matches_evidence(answer["structured_evidence"][0], {"fields": {"before.stage": 9, "after.stage": 10}}))
            self.assertFalse(_matches_evidence(answer["structured_evidence"][0], {"fields": {"before.stage": 8, "after.stage": 10}}))

    def test_nsk_locator_points_to_pdf_page(self):
        with patch.dict(os.environ, {"EVIDENCE_DATA_PROFILE": "v4"}):
            docs = search_docs("NSK vibration standards operating conditions", k=5)
            card = next(row for row in docs if row["chunk_id"] == "nsk_vibration")
            self.assertEqual(card["page"], "E5")
            self.assertTrue(card["source_url"].endswith("#page=148"))


class StrictReplayTest(unittest.TestCase):
    def test_missing_entry_cannot_open_network_or_key_file(self):
        with tempfile.TemporaryDirectory() as folder:
            config = {"model": "example", "base_url": "https://example.com", "cache_dir": folder,
                      "strict_replay": True, "api_key_env": "TEST_SECRET"}
            with patch.object(client, "load_config", return_value=config), patch.object(client, "_load_dotenv") as dotenv, patch.object(client.urllib.request, "urlopen") as network:
                with client.trace_requests() as traces:
                    with self.assertRaisesRegex(RuntimeError, "strict replay cache miss"):
                        client.chat([{"role": "user", "content": "test"}])
                self.assertEqual(traces[0]["status"], "cache_miss")
                network.assert_not_called()
                dotenv.assert_not_called()


class NewCorpusTest(unittest.TestCase):
    def test_maintenance_packet_retains_no_reference_answers(self):
        self.assertEqual(len(corpus()), 30)
        self.assertTrue(all(record["source"]["license"] == "CC BY-SA 4.0" for record in corpus().values()))
        self.assertTrue(all(record["answerability"] is None for record in packet("test")["records"]))

    def test_independent_agreement_handles_constant_labels(self):
        record = {"answerability": "answerable", "evidence_groups": [["nsk_scope"]], "claims": ["claim"],
                  "expected_structured": []}
        stats = report({"q": record}, {"q": record})
        self.assertEqual(stats["answerability_agreement"], 1)
        self.assertIsNone(stats["cohens_kappa"])

    def test_ai_packet_freezes_with_provenance_and_no_human_reviewer(self):
        simulated = packet("test-generator")
        provenance = {"method": "ai_simulated", "evidence_packet": "test.zip"}
        simulated["annotation_provenance"] = provenance
        for record in simulated["records"]:
            record.update(answerability="insufficient_evidence", scope_note="Test fixture.")
        with tempfile.TemporaryDirectory() as folder:
            review = Path(folder) / "packet.json"
            frozen = Path(folder) / "frozen.json"
            review.write_text(json.dumps(simulated), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Use freeze-ai"):
                read_labels(review)
            with patch.object(sys, "argv", ["annotate", "freeze-ai", str(review), "--out", str(frozen)]):
                annotation_main()
            labels = json.loads(frozen.read_text(encoding="utf-8"))
        self.assertEqual(labels["annotation_status"], "ai_simulated")
        self.assertEqual(labels["annotator_ids"], [])
        self.assertEqual(labels["annotation_provenance"], provenance)
        self.assertEqual(labels["records"], simulated["records"])

    def test_rul_training_rows_exclude_endpoint_measurement(self):
        path = ROOT / "data/derived/xjtu_sy_condition1_features.json"
        rows = measurement_rows(json.loads(path.read_text(encoding="utf-8")))
        self.assertEqual(sum(map(len, rows.values())), 125)
        self.assertTrue(all(target > 0 for frames in rows.values() for _, _, target in frames))
