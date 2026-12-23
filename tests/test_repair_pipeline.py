import tempfile
import unittest
from pathlib import Path

from app.memory import Memory
from app.repair_pipeline import build_repair_draft_report, queue_repair_draft_bundles


class RepairPipelineTests(unittest.TestCase):
    def test_builds_human_review_bundle_from_supported_finding(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "app" / "sample.py"
            target.parent.mkdir()
            original = "def collect(items=[]):\n    items.append(1)\n    return items\n"
            target.write_text(original, encoding="utf-8")

            report = build_repair_draft_report(root)

            self.assertEqual(report["bundle_count"], 1)
            bundle = report["bundles"][0]
            candidate = bundle["files"][0]["candidate_source"]
            self.assertIn("def collect(items=None):", candidate)
            self.assertIn("if items is None:", candidate)
            self.assertEqual(target.read_text(encoding="utf-8"), original)
            self.assertFalse(report["project_files_modified"])
            self.assertFalse(report["candidate_code_executed"])
            self.assertTrue(report["human_approval_required"])

    def test_refuses_entire_file_when_draft_is_unsupported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "app" / "sample.py"
            target.parent.mkdir()
            original = "def collect(items=[], options={}):\n    return items, options\n"
            target.write_text(original, encoding="utf-8")

            report = build_repair_draft_report(root)

            self.assertEqual(report["bundle_count"], 0)
            self.assertEqual(report["refused_file_count"], 1)
            self.assertTrue(report["refused"][0]["drafts_discarded_for_file"])
            self.assertEqual(target.read_text(encoding="utf-8"), original)

    def test_queues_bundles_only_for_human_review(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "app" / "sample.py"
            target.parent.mkdir()
            target.write_text("def collect(items=[]):\n    return items\n", encoding="utf-8")
            report = build_repair_draft_report(root)
            memory = Memory(root / "core.db")

            ids = queue_repair_draft_bundles(memory, report, root)

            self.assertEqual(len(ids), 1)
            pending = memory.pending_approvals()
            self.assertEqual(pending[0]["action"], "review_candidate_bundle")


if __name__ == "__main__":
    unittest.main()
