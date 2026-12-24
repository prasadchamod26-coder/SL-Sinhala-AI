import hashlib
import unittest
from app.gmail_gateway import classify_permission_reply, validate_send_approval


class GmailGatewayTests(unittest.TestCase):
    def test_explicit_commercial_training_reply_is_only_a_candidate(self):
        result = classify_permission_reply(
            "We hereby grant permission for commercial AI training on this dataset."
        )
        self.assertEqual(result["candidate_signal"], "explicit_scope_candidate")
        self.assertTrue(result["human_evidence_review_required"])
        self.assertFalse(result["permission_granted"])

    def test_denial_overrides_positive_language(self):
        result = classify_permission_reply(
            "We grant permission for commercial AI training on this dataset, but do not permit reuse."
        )
        self.assertEqual(result["candidate_signal"], "negative_or_restricted")
        self.assertFalse(result["permission_granted"])

    def test_incomplete_scope_is_ambiguous(self):
        result = classify_permission_reply("We grant permission to use the resource.")
        self.assertEqual(result["candidate_signal"], "ambiguous_or_incomplete")

    def test_send_approval_binds_exact_message_content(self):
        payload = {"schema_version": 1, "decision": "approve_send_one_message", "source_id": "source-1",
                   "to": "owner@example.org", "subject": "Permission",
                   "body": "Please confirm permission.", "approved_by": "owner",
                   "approved_at": "2026-12-24T10:00:00+05:30"}
        canonical = "\n".join((payload["source_id"], payload["to"].lower(), payload["subject"], payload["body"]))
        payload["message_sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
        self.assertTrue(validate_send_approval(payload))
        payload["body"] = "Changed after approval."
        self.assertFalse(validate_send_approval(payload))


if __name__ == "__main__":
    unittest.main()
