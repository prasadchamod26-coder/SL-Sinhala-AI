import json
import tempfile
import unittest
from pathlib import Path

from app.wikimedia_review import (
    REVIEW_ITEMS, build_wikimedia_review_template, write_wikimedia_review_template,
)


class WikimediaReviewTests(unittest.TestCase):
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

    def test_unknown_catalog_candidate_fails_closed(self):
        from unittest.mock import patch
        with patch("app.wikimedia_review.SOURCE_CATALOG", []):
            with self.assertRaises(ValueError):
                build_wikimedia_review_template()


if __name__ == "__main__":
    unittest.main()
