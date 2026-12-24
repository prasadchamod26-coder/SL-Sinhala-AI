import unittest

from app.sinhala_learning_agent import build_sinhala_learning_plan
from app.source_discovery import SOURCE_CATALOG


class SinhalaLearningAgentTests(unittest.TestCase):
    def test_builds_queue_for_every_catalogued_source(self):
        result = build_sinhala_learning_plan()
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["candidate_count"], len(SOURCE_CATALOG))
        self.assertEqual(len(result["queue"]), len(SOURCE_CATALOG))

    def test_never_approves_rights_privacy_or_training(self):
        result = build_sinhala_learning_plan()
        self.assertFalse(result["rights_verified"])
        self.assertFalse(result["privacy_review"])
        self.assertFalse(result["training_eligible"])
        for item in result["queue"]:
            self.assertFalse(item["rights_verified"])
            self.assertFalse(item["privacy_review"])
            self.assertFalse(item["training_eligible"])
            self.assertFalse(item["download_authorized"])

    def test_external_actions_are_not_performed(self):
        result = build_sinhala_learning_plan()
        self.assertTrue(result["human_approval_required_for_external_actions"])
        self.assertFalse(result["automatic_download_enabled"])
        self.assertFalse(result["automatic_training_enabled"])
        self.assertTrue(all(not item["external_contact_sent"] for item in result["queue"]))

    def test_unavailable_source_is_deferred(self):
        result = build_sinhala_learning_plan()
        item = next(row for row in result["queue"]
                    if row["source_id"] == "lirneasia-facebook-decade-corpora")
        self.assertEqual(item["next_action"], "wait_for_source_availability")
        self.assertEqual(item["priority"], "deferred")

    def test_queue_is_deterministic_and_has_required_review_steps(self):
        first = build_sinhala_learning_plan()
        second = build_sinhala_learning_plan()
        self.assertEqual(first["queue"], second["queue"])
        for item in first["queue"]:
            self.assertEqual(len(item["required_steps"]), 6)
            self.assertIn("obtain_independent_human_approval", item["required_steps"])


if __name__ == "__main__":
    unittest.main()
