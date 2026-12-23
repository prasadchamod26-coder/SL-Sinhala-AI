import tempfile
import unittest
from pathlib import Path

from app.patch_review import validate_candidate_changes, save_candidate_for_approval
from app.memory import Memory


class PatchReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "app").mkdir()
        (self.root / "app" / "sample.py").write_text("value = 1\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_candidate_is_static_only(self):
        report = validate_candidate_changes({"app/sample.py": "value = 2\n"}, self.root)
        self.assertEqual(report["status"], "passed")
        self.assertFalse(report["candidate_applied"])
        self.assertFalse(report["candidate_executed"])
        self.assertEqual((self.root / "app" / "sample.py").read_text(), "value = 1\n")

    def test_invalid_syntax_is_rejected(self):
        report = validate_candidate_changes({"app/sample.py": "def broken(:\n"}, self.root)
        self.assertEqual(report["status"], "rejected")
        self.assertEqual(report["results"][0]["status"], "syntax_error")

    def test_rejects_path_traversal_and_disallowed_files(self):
        for path in ("../outside.py", "app/../../outside.py", "README.md", "/tmp/a.py", "app\\x.py"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    validate_candidate_changes({path: "x = 1"}, self.root)

    def test_rejects_new_or_missing_targets(self):
        with self.assertRaises(ValueError):
            validate_candidate_changes({"app/new.py": "x = 1"}, self.root)

    def test_rejects_too_many_files(self):
        changes = {f"app/{i}.py": "x = 1" for i in range(21)}
        with self.assertRaises(ValueError):
            validate_candidate_changes(changes, self.root)

    def test_only_valid_candidates_enter_approval_queue(self):
        report = validate_candidate_changes({"app/sample.py": "value = 3\n"}, self.root)
        memory = Memory(self.root / "memory.sqlite")
        approval_id = save_candidate_for_approval(memory, {"app/sample.py": "value = 3\n"}, report)
        self.assertGreater(approval_id, 0)
        pending = memory.pending_approvals()
        self.assertEqual(pending[0]["action"], "review_candidate_patch")


if __name__ == "__main__":
    unittest.main()
