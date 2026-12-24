import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.autonomous_data_engine import validate_stage3_gate, run_autonomous_data_engine


class AutonomousDataEngineTests(unittest.TestCase):
    def test_missing_stage3_approval_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            result = validate_stage3_gate(Path(directory) / "missing.json")
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "stage_3_human_approval_record_missing")

    def test_stage3_approval_requires_independent_review_and_owner_acceptance(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "approval.json"
            payload = {
                "schema_version": 1,
                "decision": "approved_by_human",
                "reviewer": "Qualified independent reviewer",
                "reviewer_role": "Privacy/legal reviewer",
                "reviewed_at": "2026-12-24T10:00:00+05:30",
                "evidence_reference": "restricted-evidence-register-001",
                "scope": "initial_sinhala_corpus",
                "independent_review_confirmed": True,
                "project_owner_acceptance": False,
            }
            path.write_text(json.dumps(payload), encoding="utf-8")
            result = validate_stage3_gate(path)
        self.assertEqual(result["reason"], "project_owner_acceptance_missing")

    def test_valid_human_gate_is_only_attestation_not_legal_determination(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "approval.json"
            payload = {
                "schema_version": 1,
                "decision": "approved_by_human",
                "reviewer": "Qualified independent reviewer",
                "reviewer_role": "Privacy/legal reviewer",
                "reviewed_at": "2026-12-24T10:00:00+05:30",
                "evidence_reference": "restricted-evidence-register-001",
                "scope": "initial_sinhala_corpus",
                "independent_review_confirmed": True,
                "project_owner_acceptance": True,
            }
            path.write_text(json.dumps(payload), encoding="utf-8")
            result = validate_stage3_gate(path)
        self.assertEqual(result["status"], "passed")
        self.assertIn("does not authenticate", result["notice"])

    def test_engine_never_processes_data_without_stage3_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            discovery = {
                "status": "completed",
                "discovered_this_run": 2,
                "registry_total": 2,
            }
            with patch("app.autonomous_data_engine.run_autonomous_learning_cycle",
                       return_value=discovery), patch(
                "app.autonomous_data_engine.import_reviewed_research") as importer:
                result = run_autonomous_data_engine(
                    registry_path=root / "registry.jsonl",
                    discovery_report_path=root / "discovery.json",
                    approval_path=root / "missing-approval.json",
                    reviewed_records_path=root / "approved.jsonl",
                    imported_path=root / "imported.jsonl",
                    prepared_dir=root / "prepared",
                    report_path=root / "report.json",
                )
            importer.assert_not_called()
            self.assertEqual(result["status"], "blocked_at_stage_3")
            self.assertIn("automated_privacy_legal_review", result)
            self.assertTrue(result["automated_privacy_legal_review"]["all_sources_blocked_pending_human_review"])
            self.assertEqual(result["datasets_downloaded"], 0)
            self.assertFalse(result["training_started"])


if __name__ == "__main__":
    unittest.main()
