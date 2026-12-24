import json
import tempfile
import unittest
from pathlib import Path

from app.automated_licence_screening import (
    build_licence_screening_report, screen_source, write_licence_screening_report,
)
from app.source_discovery import SOURCE_CATALOG


class AutomatedLicenceScreeningTests(unittest.TestCase):
    def test_screens_entire_catalogue_without_clearing_any_source(self):
        report = build_licence_screening_report()
        self.assertEqual(report["catalogue_count"], len(SOURCE_CATALOG))
        self.assertEqual(report["screened_count"], len(SOURCE_CATALOG))
        self.assertEqual(report["rights_verified_count"], 0)
        self.assertEqual(report["training_eligible_count"], 0)
        self.assertEqual(report["download_authorized_count"], 0)
        self.assertTrue(report["all_sources_blocked_pending_human_review"])
        self.assertTrue(all(row["human_rightsholder_review_required"] for row in report["results"]))

    def test_noncommercial_material_is_rejected_for_commercial_use(self):
        row = screen_source({
            "source_id": "nc", "url": "https://example.org/data",
            "license": "cc-by-nc-sa", "commercial_use": "not_allowed",
            "evidence_url": "https://example.org/license",
        })
        self.assertEqual(row["disposition"], "reject_commercial_use_pending_separate_permission")
        self.assertIn("noncommercial_or_nc_component", row["blockers"])
        self.assertFalse(row["training_eligible"])

    def test_unknown_license_is_held(self):
        row = screen_source({
            "source_id": "unknown", "url": "https://example.org/data",
            "license": "unknown_not_declared", "commercial_use": "unknown_hold",
            "evidence_url": "https://example.org",
        })
        self.assertEqual(row["disposition"], "hold_rights_holder_clarification")

    def test_mixed_component_dataset_is_held(self):
        row = screen_source({
            "source_id": "mixed", "url": "https://example.org/data",
            "license": "mixed", "commercial_use": "mixed_component_licences",
            "evidence_url": "https://example.org",
        })
        self.assertEqual(row["disposition"], "hold_component_level_review")

    def test_share_alike_and_speaker_privacy_are_separate_blockers(self):
        row = screen_source({
            "source_id": "audio", "url": "https://example.org/data",
            "license": "cc-by-sa", "commercial_use": "allowed_with_share_alike",
            "notes": "audio speaker identifiers and voice privacy",
            "evidence_url": "https://example.org",
        })
        self.assertIn("share_alike_obligations_need_review", row["blockers"])
        self.assertIn("privacy_or_personal_data_review_separate", row["blockers"])
        self.assertFalse(row["rights_verified"])

    def test_removed_source_is_unavailable(self):
        row = screen_source({
            "source_id": "gone", "url": "https://example.org/data",
            "license": "cc-by", "commercial_use": "allowed_with_attribution",
            "availability_status": "corpus_files_removed_from_public_access",
        })
        self.assertEqual(row["disposition"], "unavailable")

    def test_item_level_permission_is_explicitly_held(self):\n        row = screen_source({\n            "source_id": "item", "url": "https://example.org/book",\n            "license": "item_specific_copyright_or_permission",\n            "commercial_use": "hold_item_level_permission_required",\n            "evidence_url": "https://example.org/rights",\n        })\n        self.assertEqual(row["disposition"], "hold_item_level_review")\n\n    def test_duplicate_source_ids_fail(self):
        item = {"source_id": "dup", "url": "https://example.org"}
        with self.assertRaises(ValueError):
            build_licence_screening_report([item, item])

    def test_report_is_written_and_reloads_as_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            report = write_licence_screening_report(path)
            loaded = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(loaded["screened_count"], report["screened_count"])
        self.assertEqual(loaded["training_eligible_count"], 0)

    def test_symlink_report_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real = root / "real.json"
            real.write_text("{}", encoding="utf-8")
            link = root / "link.json"
            link.symlink_to(real)
            with self.assertRaises(ValueError):
                write_licence_screening_report(link)


if __name__ == "__main__":
    unittest.main()
