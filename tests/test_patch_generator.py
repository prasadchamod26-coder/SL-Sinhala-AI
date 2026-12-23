import tempfile
import unittest
from pathlib import Path

from app.patch_generator import build_candidate_bundle, save_candidate_bundle


class CandidateBundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "app").mkdir()
        (self.root / "app" / "sample.py").write_text("value = 1\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_builds_diff_and_hashes_without_modifying_source(self):
        bundle = build_candidate_bundle({"app/sample.py": "value = 2\n"}, self.root)
        item = bundle["files"][0]
        self.assertIn("-value = 1", item["diff"])
        self.assertIn("+value = 2", item["diff"])
        self.assertNotEqual(item["base_sha256"], item["candidate_sha256"])
        self.assertFalse(bundle["safety"]["project_files_modified"])
        self.assertEqual((self.root / "app/sample.py").read_text(), "value = 1\n")

    def test_rejects_invalid_candidate(self):
        with self.assertRaises(ValueError):
            build_candidate_bundle({"app/sample.py": "def broken(:\n"}, self.root)

    def test_bundle_records_human_supplied_origin(self):
        bundle = build_candidate_bundle({"app/sample.py": "value = 3\n"}, self.root)
        self.assertEqual(bundle["creation_mode"], "human_supplied_candidate_packaged_by_local_tool")
        self.assertTrue(bundle["safety"]["human_approval_required"])

    def test_queue_requires_human_review(self):
        class MemoryStub:
            def __init__(self):
                self.calls = []
            def request_approval(self, action, details):
                self.calls.append((action, details))
                return 17
        memory = MemoryStub()
        bundle = build_candidate_bundle({"app/sample.py": "value = 4\n"}, self.root)
        self.assertEqual(save_candidate_bundle(memory, bundle), 17)
        self.assertEqual(memory.calls[0][0], "review_candidate_bundle")
        self.assertFalse(memory.calls[0][1]["apply_automatically"])


if __name__ == "__main__":
    unittest.main()
