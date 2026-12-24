import tempfile
import unittest
from pathlib import Path

from app.licence_review import (
    REVIEW_DIMENSIONS, build_licence_review_template,
    validate_licence_review, write_licence_review_template,
)


class LicenceReviewTests(unittest.TestCase):
    def complete(self):
        payload = build_licence_review_template("openslr-slr52-sinhala")
        payload.update({
            "reviewer": "Reviewer A",
            "reviewer_role": "Authorized rights reviewer",
            "reviewed_at": "2026-12-24T14:00:00+05:30",
            "decision": "recommend_for_independent_approval",
            "decision_notes": "Recommend separate independent legal review.",
        })
        payload["dimensions"] = [
            {"dimension": key, "finding": "Reviewed; unresolved obligations documented.",
             "evidence_url": "https://openslr.org/52/", "reviewed": True}
            for key in REVIEW_DIMENSIONS
        ]
        return payload

    def test_template_is_blank_and_unapproved(self):
        payload = build_licence_review_template("openslr-slr52-sinhala")
        self.assertEqual(len(payload["dimensions"]), len(REVIEW_DIMENSIONS))
        self.assertFalse(payload["rights_verified"])
        self.assertFalse(payload["privacy_review"])
        self.assertFalse(payload["training_eligible"])
        self.assertTrue(all(row["reviewed"] is False for row in payload["dimensions"]))

    def test_complete_review_only_recommends_independent_approval(self):
        result = validate_licence_review(self.complete())
        self.assertTrue(result["review_complete"])
        self.assertEqual(result["status"], "review_complete_pending_independent_approval")
        self.assertFalse(result["rights_verified"])
        self.assertFalse(result["training_eligible"])
        self.assertTrue(result["independent_approval_required"])

    def test_reject_and_hold_decisions_remain_unapproved(self):
        for decision, expected in (
            ("reject", "review_complete_rejected"),
            ("hold_for_clarification", "review_complete_on_hold"),
        ):
            payload = self.complete()
            payload["decision"] = decision
            result = validate_licence_review(payload)
            self.assertTrue(result["review_complete"])
            self.assertEqual(result["status"], expected)
            self.assertFalse(result["training_eligible"])

    def test_missing_evidence_fails_closed(self):
        payload = self.complete()
        payload["dimensions"][0]["evidence_url"] = "http://example.org/license"
        result = validate_licence_review(payload)
        self.assertFalse(result["review_complete"])
        self.assertTrue(any("HTTPS evidence URL" in error for error in result["errors"]))

    def test_missing_dimension_fails_closed(self):
        payload = self.complete()
        payload["dimensions"].pop()
        result = validate_licence_review(payload)
        self.assertFalse(result["review_complete"])
        self.assertTrue(any("missing review dimension" in error for error in result["errors"]))

    def test_catalogue_evidence_snapshot_cannot_be_changed(self):
        payload = self.complete()
        payload["catalogue_evidence_url"] = "https://example.org/other-licence"
        result = validate_licence_review(payload)
        self.assertFalse(result["review_complete"])
        self.assertTrue(any("catalogue_evidence_url must match" in error for error in result["errors"]))

    def test_input_cannot_self_approve(self):
        payload = self.complete()
        payload["rights_verified"] = True
        result = validate_licence_review(payload)
        self.assertFalse(result["review_complete"])
        self.assertFalse(result["rights_verified"])
        self.assertFalse(result["training_eligible"])

    def test_unknown_source_rejected(self):
        with self.assertRaises(ValueError):
            build_licence_review_template("unknown-source")

    def test_template_writer_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "review.json"
            path.write_text("keep me", encoding="utf-8")
            result = write_licence_review_template("openslr-slr52-sinhala", path)
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(path.read_text(encoding="utf-8"), "keep me")


if __name__ == "__main__":
    unittest.main()
