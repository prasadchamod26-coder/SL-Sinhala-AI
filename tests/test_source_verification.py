import tempfile
import unittest
from pathlib import Path

from app.source_discovery import SOURCE_CATALOG
from app.source_verification import verify_source_candidate, verify_source_catalog, verify_catalog_file


class SourceVerificationTests(unittest.TestCase):
    def test_valid_candidate_passes_metadata_only_and_stays_unapproved(self):
        candidate = next(item for item in SOURCE_CATALOG
                         if item["source_id"] == "openslr-slr52-sinhala")
        result = verify_source_candidate(candidate)
        self.assertTrue(result["checks_passed"])
        self.assertEqual(result["status"], "candidate_requires_human_approval")
        self.assertFalse(result["rights_verified"])
        self.assertFalse(result["privacy_review"])
        self.assertFalse(result["training_eligible"])
        self.assertFalse(result["legal_determination_made"])

    def test_unavailable_source_is_not_presented_as_ingestable(self):
        candidate = next(item for item in SOURCE_CATALOG
                         if item["source_id"] == "lirneasia-facebook-decade-corpora")
        result = verify_source_candidate(candidate)
        self.assertFalse(result["checks_passed"])
        self.assertEqual(result["status"], "unavailable_not_eligible_for_review")
        self.assertTrue(any("not currently available" in item for item in result["findings"]))
        self.assertFalse(result["training_eligible"])

    def test_mixed_and_restricted_licences_are_not_cleared(self):
        for candidate in (item for item in SOURCE_CATALOG if item["license"] in {"mixed", "restricted_agreement"}):
            result = verify_source_candidate(candidate)
            self.assertFalse(result["checks_passed"])
            self.assertIn("licence", " ".join(result["findings"]))

    def test_rejects_http_credentials_and_bad_evidence_urls(self):
        candidate = dict(SOURCE_CATALOG[1], url="http://example.org/data",
                         evidence_url="https://user:pass@example.org/license")
        result = verify_source_candidate(candidate)
        self.assertFalse(result["checks_passed"])
        self.assertTrue(any("source URL" in item for item in result["findings"]))
        self.assertTrue(any("evidence URL" in item for item in result["findings"]))

    def test_commercial_use_must_match_licence_profile(self):
        candidate = dict(SOURCE_CATALOG[1], commercial_use="unrestricted")
        result = verify_source_candidate(candidate)
        self.assertFalse(result["checks_passed"])
        self.assertTrue(any("commercial-use" in item for item in result["findings"]))

    def test_verification_report_never_overwrites_existing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "catalog.json"
            output = Path(folder) / "report.json"
            import json
            source.write_text(json.dumps({"candidates": SOURCE_CATALOG}), encoding="utf-8")
            output.write_text("preserve prior report", encoding="utf-8")
            result = verify_catalog_file(source, output)
            self.assertEqual(result["output_write"]["status"], "blocked")
            self.assertEqual(output.read_text(encoding="utf-8"), "preserve prior report")

    def test_catalog_never_approves_any_candidate(self):
        result = verify_source_catalog(SOURCE_CATALOG)
        self.assertEqual(result["candidate_count"], len(SOURCE_CATALOG))
        self.assertFalse(result["rights_verified"])
        self.assertFalse(result["training_eligible"])
        self.assertTrue(all(item["human_approval_required"] for item in result["results"]))


if __name__ == "__main__":
    unittest.main()
