"""Stage 5 tests for auditable, fail-closed reviewed-data intake."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from app.research_corpus import import_reviewed_research, verify_import_manifest


def reviewed_record(index=1):
    return {
        "source_id": f"approved-synthetic-{index}",
        "url": "https://example.invalid/approved-synthetic-fixture",
        "license": "owned",
        "language": "si-LK",
        "text": f"මෙය අවසර පරීක්ෂණ සඳහා සකස් කළ කෘත්‍රිම සිංහල වාක්‍යය අංක {index} යි.",
        "quality_score": 0.95,
        "privacy_review": True,
        "privacy_notes": "Synthetic fixture; no real personal data.",
        "rights_verified": True,
        "rights_evidence": "Author-written synthetic test fixture only.",
        "content_review": True,
        "review_status": "approved_for_corpus",
    }


class StageFiveIntakeTests(unittest.TestCase):
    def test_import_writes_manifest_and_verifies_hashes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, output = root / "source.jsonl", root / "import.jsonl"
            source.write_text(
                "".join(json.dumps(reviewed_record(i), ensure_ascii=False) + "\n" for i in range(3)),
                encoding="utf-8",
            )
            result = import_reviewed_research(source, output)
            self.assertEqual(result["status"], "passed")
            self.assertTrue(result["manifest_verified"])
            self.assertEqual(verify_import_manifest(output)["record_count"], 3)
            manifest = json.loads(Path(result["manifest_path"]).read_text(encoding="utf-8"))
            self.assertFalse(manifest["contains_corpus_text"])
            self.assertEqual(manifest["license_counts"], {"owned": 3})
            self.assertEqual(len(manifest["output_sha256"]), 64)
            command = [
                sys.executable, "main.py", "verify-import-manifest", str(output),
            ]
            checked = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
            self.assertIn('"status": "passed"', checked.stdout)

    def test_tampered_import_is_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, output = root / "source.jsonl", root / "import.jsonl"
            source.write_text(json.dumps(reviewed_record(), ensure_ascii=False) + "\n", encoding="utf-8")
            result = import_reviewed_research(source, output)
            self.assertEqual(result["status"], "passed")
            output.write_text(output.read_text(encoding="utf-8") + "tampered\n", encoding="utf-8")
            self.assertEqual(verify_import_manifest(output)["status"], "invalid")

    def test_existing_manifest_blocks_import_without_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, output = root / "source.jsonl", root / "import.jsonl"
            manifest = root / "import.jsonl.manifest.json"
            source.write_text(json.dumps(reviewed_record(), ensure_ascii=False) + "\n", encoding="utf-8")
            manifest.write_text("keep-me", encoding="utf-8")
            result = import_reviewed_research(source, output)
            self.assertEqual(result["status"], "blocked")
            self.assertFalse(output.exists())
            self.assertEqual(manifest.read_text(encoding="utf-8"), "keep-me")

    def test_unapproved_record_never_writes_output_or_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, output = root / "source.jsonl", root / "import.jsonl"
            item = reviewed_record()
            item["review_status"] = "hold"
            source.write_text(json.dumps(item, ensure_ascii=False) + "\n", encoding="utf-8")
            result = import_reviewed_research(source, output)
            self.assertEqual(result["status"], "rejected")
            self.assertFalse(output.exists())
            self.assertFalse(Path(str(output) + ".manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
