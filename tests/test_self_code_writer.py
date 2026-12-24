import json
import tempfile
import unittest
from pathlib import Path

from app.agent import SeedAgent
from app.memory import Memory
from app.self_code_writer import write_self_code_drafts


class SelfCodeWriterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "app").mkdir()
        self.source_path = self.root / "app" / "sample.py"

    def tearDown(self):
        self.temp.cleanup()

    def test_writes_candidate_code_report_without_changing_source(self):
        original = "def collect(items=[]):\n    items.append(1)\n    return items\n"
        self.source_path.write_text(original, encoding="utf-8")

        result = write_self_code_drafts(self.root)

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["candidate_bundle_count"], 1)
        self.assertFalse(result["project_source_modified"])
        self.assertFalse(result["candidate_executed"])
        self.assertFalse(result["candidate_applied"])
        self.assertTrue(result["human_review_required"])
        self.assertEqual(self.source_path.read_text(encoding="utf-8"), original)

        report = json.loads((self.root / result["report_path"]).read_text(encoding="utf-8"))
        candidate = report["bundles"][0]["files"][0]["candidate_source"]
        self.assertIn("def collect(items=None):", candidate)
        self.assertIn("if items is None:", candidate)
        self.assertEqual(report["code_writer"]["mode"], "bounded_static_diagnostic_to_candidate_code")

    def test_reports_when_no_supported_code_issue_exists(self):
        self.source_path.write_text("def collect(items):\n    return list(items)\n", encoding="utf-8")
        result = write_self_code_drafts(self.root)
        self.assertEqual(result["candidate_bundle_count"], 0)
        self.assertEqual(result["supported_rules"], ["mutable_default_argument"])

    def test_rejects_report_path_outside_project(self):
        self.source_path.write_text("value = 1\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            write_self_code_drafts(self.root, "../outside.json")

    def test_chat_request_runs_self_code_drafter(self):
        original = "def collect(items=[]):\n    return items\n"
        self.source_path.write_text(original, encoding="utf-8")
        agent = SeedAgent(Memory(self.root / "core.db"), project_root=str(self.root))

        reply = agent.handle("මගේ කේතය ලියලා වැඩිදියුණු කරන්න")

        self.assertIn("candidate code bundle 1ක්", reply)
        self.assertIn("self-code-draft-latest.json", reply)
        self.assertIn("මිනිස් සමාලෝචනය", reply)
        self.assertEqual(self.source_path.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
