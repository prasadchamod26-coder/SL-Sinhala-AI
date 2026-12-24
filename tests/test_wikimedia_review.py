import json
import tempfile
import unittest
from pathlib import Path

from app.wikimedia_review import (
    REVIEW_ITEMS, build_wikimedia_review_template, validate_wikimedia_review,
    validate_wikimedia_review_file, write_wikimedia_review_template,
)


class WikimediaReviewTests(unittest.TestCase):
    def complete_review(self):
        payload = build_wikimedia_review_template()
        payload.update({
            "human_reviewer": "Reviewer A",
            "reviewer_role": "Authorized data reviewer",
            "reviewed_at": "2026-12-24T10:00:00+05:30",
            "dump_date": "2026-12-01",
            "dump_filename": "siwiki-20261201-pages-articles.xml.bz2",
            "sha256": "a" * 64,
            "decision": "recommend_for_independent_review",
            "decision_notes": "Recommend a separate rights and privacy approval.",
        })
        payload["review_items"] = [
            {"item": item, "completed": True, "evidence": f"Evidence for: {item}"}
            for item in REVIEW_ITEMS
        ]
        payload["page_reviews"] = [{
            "title": "සිංහල",
            "page_id": "123",
            "revision_id": "456",
            "revision_timestamp": "2026-11-30T12:00:00Z",
            "source_url": "https://si.wikipedia.org/wiki/සිංහල",
            "license_version": "CC BY-SA 4.0",
            "attribution_record": "Title, author, URL, licence and revision recorded.",
            "privacy_reviewed": True,
            "namespace": 0,
            "decision": "include",
        }]
        return payload

    def test_template_is_blank_and_never_approves_training(self):
        result = build_wikimedia_review_template()
        self.assertEqual(result["license"], "cc-by-sa")
        self.assertEqual(result["review_status"], "awaiting_human_review")
        self.assertFalse(result["rights_verified"])
        self.assertFalse(result["privacy_review"])
        self.assertFalse(result["training_eligible"])
        self.assertTrue(result["approval_required"])
        self.assertEqual(len(result["review_items"]), len(REVIEW_ITEMS))
        self.assertTrue(all(item["completed"] is False for item in result["review_items"]))
        self.assertEqual(result["page_reviews"], [])

    def test_complete_review_passes_completeness_only_and_stays_unapproved(self):
        result = validate_wikimedia_review(self.complete_review())
        self.assertTrue(result["review_complete"])
        self.assertEqual(result["status"], "review_complete_pending_independent_approval")
        self.assertFalse(result["rights_verified"])
        self.assertFalse(result["privacy_review"])
        self.assertFalse(result["training_eligible"])
        self.assertTrue(result["independent_approval_required"])
        self.assertFalse(result["legal_determination_made"])

    def test_untrusted_input_flags_never_grant_approval(self):
        payload = self.complete_review()
        payload.update({"rights_verified": True, "privacy_review": True,
                        "training_eligible": True})
        result = validate_wikimedia_review(payload)
        self.assertTrue(result["review_complete"])
        self.assertFalse(result["rights_verified"])
        self.assertFalse(result["privacy_review"])
        self.assertFalse(result["training_eligible"])

    def test_modified_source_identity_or_license_is_rejected(self):
        payload = self.complete_review()
        payload["license"] = "cc0"
        result = validate_wikimedia_review(payload)
        self.assertFalse(result["review_complete"])
        self.assertTrue(any("license must match" in item for item in result["errors"]))
        self.assertFalse(result["training_eligible"])

    def test_incomplete_review_is_rejected(self):
        payload = self.complete_review()
        payload["review_items"][0]["evidence"] = ""
        result = validate_wikimedia_review(payload)
        self.assertFalse(result["review_complete"])
        self.assertTrue(any("needs evidence" in item for item in result["errors"]))
        self.assertFalse(result["training_eligible"])

    def test_rejects_bad_hash_filename_and_timezone(self):
        payload = self.complete_review()
        payload.update({"sha256": "not-a-hash", "dump_filename": "../dump.xml",
                        "reviewed_at": "2026-12-24T10:00:00"})
        result = validate_wikimedia_review(payload)
        self.assertFalse(result["review_complete"])
        self.assertTrue(any("sha256" in item for item in result["errors"]))
        self.assertTrue(any("dump_filename" in item for item in result["errors"]))
        self.assertTrue(any("timezone" in item for item in result["errors"]))

    def test_rejects_duplicate_revisions_and_non_main_namespace(self):
        payload = self.complete_review()
        payload["page_reviews"].append(dict(payload["page_reviews"][0], namespace=1))
        result = validate_wikimedia_review(payload)
        self.assertFalse(result["review_complete"])
        self.assertTrue(any("duplicates" in item for item in result["errors"]))
        self.assertTrue(any("namespace" in item for item in result["errors"]))

    def test_reject_decision_is_recorded_without_approval(self):
        payload = self.complete_review()
        payload["decision"] = "reject"
        result = validate_wikimedia_review(payload)
        self.assertTrue(result["review_complete"])
        self.assertEqual(result["status"], "rejected_by_reviewer")
        self.assertFalse(result["training_eligible"])

    def test_non_object_fails_closed(self):
        result = validate_wikimedia_review([])
        self.assertEqual(result["status"], "rejected")
        self.assertFalse(result["training_eligible"])

    def test_writes_new_template(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.json"
            result = write_wikimedia_review_template(path)
            self.assertEqual(result["status"], "created")
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertFalse(payload["training_eligible"])

    def test_refuses_to_overwrite_existing_review(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.json"
            path.write_text('{"human_reviewer":"existing"}', encoding="utf-8")
            result = write_wikimedia_review_template(path)
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")),
                             {"human_reviewer": "existing"})

    def test_review_file_cli_helper_writes_validation_report(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "review.json"
            output = Path(folder) / "report.json"
            source.write_text(json.dumps(self.complete_review()), encoding="utf-8")
            result = validate_wikimedia_review_file(source, output)
            self.assertEqual(result["status"], "review_complete_pending_independent_approval")
            self.assertTrue(output.exists())

    def test_unknown_catalog_candidate_fails_closed(self):
        from unittest.mock import patch
        with patch("app.wikimedia_review.SOURCE_CATALOG", []):
            with self.assertRaises(ValueError):
                build_wikimedia_review_template()


if __name__ == "__main__":
    unittest.main()
