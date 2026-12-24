import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.autonomous_sinhala_learning import run_autonomous_learning_cycle, _metadata_for


class AutonomousSinhalaLearningTests(unittest.TestCase):
    def candidate(self):
        return {
            "title": "owner/sinhala-corpus",
            "url": "https://github.com/owner/sinhala-corpus",
            "snippet": "Sinhala text corpus",
            "provider": "GitHub",
            "resource_type": "repository_candidate",
            "query": "Sinhala corpus",
            "licence": "not_checked",
            "owner_verified": False,
            "rights_verified": False,
            "privacy_review": False,
            "training_eligible": False,
            "download_authorized": False,
        }

    def test_cycle_persists_candidate_and_never_approves_or_downloads(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Path(directory) / "registry.jsonl"
            report = Path(directory) / "report.json"
            search = {"status": "completed", "candidate_count": 1,
                      "candidates": [self.candidate()], "provider_errors": []}
            metadata = {"kind": "github_repository_metadata", "license_spdx": "MIT"}
            with patch("app.autonomous_sinhala_learning.search_public_sinhala_sources",
                       return_value=search), patch(
                "app.autonomous_sinhala_learning._metadata_for", return_value=metadata
            ):
                result = run_autonomous_learning_cycle(registry, report, 1)
            self.assertEqual(result["registry_total"], 1)
            row = json.loads(registry.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(row["research_status"], "metadata_reviewed")
            self.assertEqual(row["public_metadata"]["license_spdx"], "MIT")
            self.assertFalse(row["rights_verified"])
            self.assertFalse(row["privacy_review"])
            self.assertFalse(row["training_eligible"])
            self.assertFalse(row["download_authorized"])
            self.assertEqual(row["permission_request_draft"]["status"], "draft_only_not_sent")
            self.assertEqual(result["datasets_downloaded"], 0)
            self.assertFalse(result["training_started"])

    def test_cycle_resumes_and_deduplicates_existing_registry(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Path(directory) / "registry.jsonl"
            report = Path(directory) / "report.json"
            search = {"status": "completed", "candidate_count": 1,
                      "candidates": [self.candidate()], "provider_errors": []}
            with patch("app.autonomous_sinhala_learning.search_public_sinhala_sources",
                       return_value=search), patch(
                "app.autonomous_sinhala_learning._metadata_for",
                return_value={"kind": "metadata"}
            ) as metadata:
                run_autonomous_learning_cycle(registry, report, 1)
                run_autonomous_learning_cycle(registry, report, 1)
            self.assertEqual(len(registry.read_text(encoding="utf-8").splitlines()), 1)
            self.assertEqual(metadata.call_count, 1)

    def test_incomplete_metadata_is_retried_on_later_cycle(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Path(directory) / "registry.jsonl"
            report = Path(directory) / "report.json"
            search = {"status": "completed", "candidate_count": 1,
                      "candidates": [self.candidate()], "provider_errors": []}
            with patch("app.autonomous_sinhala_learning.search_public_sinhala_sources",
                       return_value=search), patch(
                "app.autonomous_sinhala_learning._metadata_for",
                side_effect=[{"metadata_error": "network_unavailable"},
                             {"kind": "github_repository_metadata", "license_spdx": "MIT"}]
            ) as metadata:
                run_autonomous_learning_cycle(registry, report, 1)
                run_autonomous_learning_cycle(registry, report, 1)
            self.assertEqual(metadata.call_count, 2)
            row = json.loads(registry.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(row["public_metadata"]["license_spdx"], "MIT")

    def test_metadata_fetch_rejects_untrusted_hosts(self):
        result = _metadata_for({"url": "https://example.com/dataset"})
        self.assertEqual(result["kind"], "unsupported_public_metadata")
        self.assertEqual(result["metadata_error"], "host_not_supported")

    def test_report_refresh_does_not_overwrite_registry_history(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Path(directory) / "registry.jsonl"
            report = Path(directory) / "report.json"
            search = {"status": "completed", "candidate_count": 0,
                      "candidates": [], "provider_errors": []}
            with patch("app.autonomous_sinhala_learning.search_public_sinhala_sources",
                       return_value=search):
                run_autonomous_learning_cycle(registry, report, 1)
                run_autonomous_learning_cycle(registry, report, 1)
            self.assertTrue(report.is_file())
            self.assertEqual(registry.read_text(encoding="utf-8"), "")


if __name__ == "__main__":
    unittest.main()
