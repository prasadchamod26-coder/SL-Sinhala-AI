import json
import tempfile
import unittest
from pathlib import Path

from app.automated_privacy_legal_review import (
    assess_source_privacy, build_privacy_legal_report, write_privacy_legal_report,
)
from app.source_discovery import SOURCE_CATALOG


class AutomatedPrivacyLegalReviewTests(unittest.TestCase):
    def test_audio_and_conversation_data_are_high_risk_and_blocked(self):
        result = assess_source_privacy({
            "source_id": "voice-chat", "url": "https://example.org/data",
            "title": "Sinhala speaker conversation audio corpus",
            "modality": "audio_and_transcripts",
        })
        self.assertEqual(result["privacy_risk"], "high")
        self.assertIn("speech_and_voice", result["risk_signals"])
        self.assertFalse(result["privacy_review_complete"])
        self.assertFalse(result["collection_authorized"])
        self.assertFalse(result["training_eligible"])

    def test_public_official_material_still_requires_privacy_review(self):
        result = assess_source_privacy({
            "source_id": "hansard", "url": "https://example.org/hansard",
            "title": "Parliamentary Hansard speeches with named speakers",
            "modality": "text",
        })
        self.assertIn("public_official_or_political_context", result["risk_signals"])
        self.assertTrue(result["human_review_required"])
        self.assertFalse(result["legal_approval"])

    def test_unknown_metadata_does_not_become_low_risk_or_approved(self):
        result = assess_source_privacy({
            "source_id": "unknown", "url": "https://example.org/data",
            "title": "Sinhala text",
        })
        self.assertEqual(result["privacy_risk"], "unknown")
        self.assertIn("lawful_basis_not_documented", result["missing_evidence"])
        self.assertFalse(result["collection_authorized"])

    def test_catalogue_report_covers_every_source_and_approves_none(self):
        report = build_privacy_legal_report()
        self.assertEqual(report["source_count"], len(SOURCE_CATALOG))
        self.assertEqual(report["privacy_review_complete_count"], 0)
        self.assertEqual(report["legal_approval_count"], 0)
        self.assertEqual(report["lawful_basis_verified_count"], 0)
        self.assertEqual(report["collection_authorized_count"], 0)
        self.assertEqual(report["training_eligible_count"], 0)
        self.assertTrue(report["all_sources_blocked_pending_human_review"])

    def test_registry_is_included_and_duplicate_sources_are_merged(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Path(directory) / "registry.jsonl"
            registry.write_text(json.dumps({
                "source_id": SOURCE_CATALOG[0]["source_id"],
                "url": SOURCE_CATALOG[0]["url"],
                "title": "audio speaker voice metadata",
                "modality": "audio",
            }) + "\n", encoding="utf-8")
            report = build_privacy_legal_report(registry_path=registry)
        self.assertEqual(report["source_count"], len(SOURCE_CATALOG))
        row = next(item for item in report["results"]
                   if item["source_id"] == SOURCE_CATALOG[0]["source_id"])
        self.assertEqual(row["privacy_risk"], "high")
        self.assertIn("speech_and_voice", row["risk_signals"])

    def test_nested_metadata_signals_are_included(self):
        result = assess_source_privacy({
            "source_id": "nested", "url": "https://example.org/data",
            "title": "Sinhala dataset",
            "public_metadata": {"description": "contains speaker identifiers and health data"},
        })
        self.assertEqual(result["privacy_risk"], "high")
        self.assertIn("sensitive_or_high_impact", result["risk_signals"])
        self.assertIn("speech_and_voice", result["risk_signals"])

    def test_duplicate_source_id_with_different_urls_fails(self):
        records = [
            {"source_id": "same", "url": "https://example.org/a", "title": "Sinhala"},
            {"source_id": "same", "url": "https://example.org/b", "title": "Sinhala"},
        ]
        with self.assertRaises(ValueError):
            build_privacy_legal_report(records)

    def test_report_is_written_as_valid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "privacy-report.json"
            report = write_privacy_legal_report(path)
            loaded = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(loaded["source_count"], report["source_count"])
        self.assertTrue(loaded["all_sources_blocked_pending_human_review"])

    def test_symlink_report_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real = root / "real.json"
            real.write_text("{}", encoding="utf-8")
            link = root / "link.json"
            link.symlink_to(real)
            with self.assertRaises(ValueError):
                write_privacy_legal_report(link)


if __name__ == "__main__":
    unittest.main()
