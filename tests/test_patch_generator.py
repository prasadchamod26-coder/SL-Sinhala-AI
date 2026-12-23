import tempfile
import unittest
from pathlib import Path

from app.patch_generator import (
    build_candidate_bundle, save_candidate_bundle, verify_candidate_bundle_integrity,
)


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

    def test_integrity_check_rejects_stale_base_before_queueing(self):
        bundle = build_candidate_bundle({"app/sample.py": "value = 5\n"}, self.root)
        (self.root / "app" / "sample.py").write_text("value = 99\n", encoding="utf-8")
        report = verify_candidate_bundle_integrity(bundle, self.root)
        self.assertEqual(report["status"], "rejected")
        self.assertFalse(report["results"][0]["base_hash_matches"])

        class MemoryStub:
            def request_approval(self, action, details):
                raise AssertionError("Stale bundle must never enter approval queue.")
        with self.assertRaisesRegex(ValueError, "stale"):
            save_candidate_bundle(MemoryStub(), bundle, self.root)

    def test_integrity_check_detects_tampered_candidate_snapshot(self):
        bundle = build_candidate_bundle({"app/sample.py": "value = 6\n"}, self.root)
        bundle["files"][0]["candidate_source"] = "value = 7\n"
        report = verify_candidate_bundle_integrity(bundle, self.root)
        self.assertEqual(report["status"], "rejected")
        self.assertFalse(report["results"][0]["candidate_hash_matches"])

    def test_integrity_check_rejects_tampered_diff(self):
        bundle = build_candidate_bundle({"app/sample.py": "value = 8\\n"}, self.root)
        bundle["files"][0]["diff"] = "forged diff"
        report = verify_candidate_bundle_integrity(bundle, self.root)
        self.assertEqual(report["status"], "rejected")
        self.assertFalse(report["results"][0]["diff_matches"])

    def test_integrity_check_revalidates_candidate_syntax(self):
        bundle = build_candidate_bundle({"app/sample.py": "value = 9\\n"}, self.root)
        bundle["files"][0]["candidate_source"] = "def broken(:\\n"
        with self.assertRaises(ValueError):
            verify_candidate_bundle_integrity(bundle, self.root)

    def test_integrity_check_rejects_duplicate_paths(self):
        bundle = build_candidate_bundle({"app/sample.py": "value = 10\\n"}, self.root)
        bundle["files"].append(dict(bundle["files"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify_candidate_bundle_integrity(bundle, self.root)

    def test_queue_requires_human_review(self):
        class MemoryStub:
            def __init__(self):
                self.calls = []
            def request_approval(self, action, details):
                self.calls.append((action, details))
                return 17
        memory = MemoryStub()
        bundle = build_candidate_bundle({"app/sample.py": "value = 4\n"}, self.root)
        self.assertEqual(save_candidate_bundle(memory, bundle, self.root), 17)
        self.assertEqual(memory.calls[0][0], "review_candidate_bundle")
        self.assertFalse(memory.calls[0][1]["apply_automatically"])


if __name__ == "__main__":
    unittest.main()
