import json
import tempfile
import unittest
from pathlib import Path

from app.approval_workflow import validate_source_approval, build_approval_packet, run_approval_workflow


class ApprovalWorkflowTests(unittest.TestCase):
    def valid(self):
        return {
            "schema_version": 1, "decision": "approved_by_rightsholder",
            "source_id": "https://example.org/sinhala", "rightsholder": "Publisher",
            "reviewer": "Independent reviewer", "evidence_reference": "permission-letter-01",
            "scope": "commercial_sinhala_ai_training", "reviewed_at": "2026-12-24T10:00:00+05:30",
            "commercial_ai_training": True, "privacy_review_passed": True,
        }

    def test_explicit_scope_and_commercial_permission_required(self):
        payload = self.valid()
        self.assertEqual(validate_source_approval(payload, payload["source_id"])["status"], "passed")
        payload["commercial_ai_training"] = False
        self.assertEqual(validate_source_approval(payload, payload["source_id"])["reason"],
                         "commercial_ai_training_not_explicitly_permitted")

    def test_source_mismatch_rejected(self):
        self.assertEqual(validate_source_approval(self.valid(), "other")["reason"],
                         "source_id_mismatch")

    def test_packet_does_not_claim_permission_or_send_email(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "registry.jsonl"
            registry.write_text(json.dumps({"url": "https://example.org/sinhala",
                "title": "Sinhala corpus"}) + "\n", encoding="utf-8")
            packet = build_approval_packet(registry, root / "packet.json")
            self.assertEqual(packet["source_count"], 1)
            self.assertEqual(packet["sources"][0]["permission_request_status"], "draft_only_not_sent")
            self.assertFalse(packet["sources"][0]["download_authorized"])

    def test_unregistered_source_approval_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "registry.jsonl"
            registry.write_text(json.dumps({"source_id": "known", "url": "https://example.org/data"}) + "\n", encoding="utf-8")
            inbox = root / "inbox"
            inbox.mkdir()
            approval = self.valid()
            approval["source_id"] = "unknown"
            (inbox / "unknown.json").write_text(json.dumps(approval), encoding="utf-8")
            result = run_approval_workflow(
                registry_path=registry,
                project_approval_path=root / "missing-project.json",
                source_approval_dir=inbox,
                report_path=root / "report.json",
            )
            self.assertEqual(result["source_approvals"][0]["reason"], "approval_source_not_in_registry")
            self.assertEqual(result["approved_source_count"], 0)

    def test_duplicate_source_approval_records_are_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "registry.jsonl"
            registry.write_text(json.dumps({"source_id": "known", "url": "https://example.org/data"}) + "\n", encoding="utf-8")
            inbox = root / "inbox"
            inbox.mkdir()
            approval = self.valid()
            approval["source_id"] = "known"
            (inbox / "one.json").write_text(json.dumps(approval), encoding="utf-8")
            (inbox / "two.json").write_text(json.dumps(approval), encoding="utf-8")
            result = run_approval_workflow(
                registry_path=registry,
                project_approval_path=root / "missing-project.json",
                source_approval_dir=inbox,
                report_path=root / "report.json",
            )
            self.assertEqual(result["approved_source_count"], 0)
            self.assertTrue(all(item["reason"] == "duplicate_source_approval_records"
                                for item in result["source_approvals"]))

    def test_no_approval_means_no_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "registry.jsonl"
            registry.write_text(json.dumps({"url": "https://example.org/sinhala"}) + "\n", encoding="utf-8")
            result = run_approval_workflow(
                registry_path=registry,
                project_approval_path=root / "missing-project.json",
                source_approval_dir=root / "inbox",
                report_path=root / "report.json",
            )
            self.assertFalse(result["automatic_resume"])
            self.assertEqual(result["status"], "waiting_for_human_approval")


if __name__ == "__main__":
    unittest.main()
