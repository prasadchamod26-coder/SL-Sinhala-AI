import json
import tempfile
import unittest
from pathlib import Path

from app.research_corpus import import_reviewed_research


def reviewed_record():
    return {
        "source_id": "si-source-1",
        "url": "https://example.org/sinhala",
        "license": "cc-by",
        "language": "si-LK",
        "text": "මෙය මිනිස් සමාලෝචනය කළ සිංහල පුහුණු දත්ත වාක්‍යයකි.",
        "quality_score": 0.92,
        "privacy_review": True,
        "privacy_notes": "No personal data; reviewed by a human.",
        "rights_verified": True,
        "rights_evidence": "https://example.org/license",
        "content_review": True,
        "review_status": "approved_for_corpus",
    }


class ResearchCorpusTests(unittest.TestCase):
    def test_imports_only_human_approved_records(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "research.jsonl"
            output = root / "corpus" / "reviewed.jsonl"
            source.write_text(json.dumps(reviewed_record(), ensure_ascii=False) + "\\n", encoding="utf-8")
            result = import_reviewed_research(source, output)
            self.assertEqual(result["status"], "passed")
            self.assertEqual(result["imported"], 1)
            rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(rows[0]["id"], "si-source-1")
            self.assertEqual(rows[0]["rights_evidence"], "https://example.org/license")

    def test_unreviewed_record_is_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "research.jsonl"
            output = root / "reviewed.jsonl"
            item = reviewed_record()
            item["content_review"] = False
            source.write_text(json.dumps(item, ensure_ascii=False) + "\\n", encoding="utf-8")
            result = import_reviewed_research(source, output)
            self.assertEqual(result["status"], "rejected")
            self.assertFalse(output.exists())

    def test_missing_rights_evidence_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "research.jsonl"
            output = root / "reviewed.jsonl"
            item = reviewed_record()
            item["rights_evidence"] = ""
            source.write_text(json.dumps(item, ensure_ascii=False) + "\\n", encoding="utf-8")
            result = import_reviewed_research(source, output)
            self.assertEqual(result["status"], "rejected")
            self.assertFalse(output.exists())

    def test_unapproved_license_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "research.jsonl"
            output = root / "reviewed.jsonl"
            item = reviewed_record()
            item["license"] = "CC-BY-4.0"
            source.write_text(json.dumps(item, ensure_ascii=False) + "\\n", encoding="utf-8")
            result = import_reviewed_research(source, output)
            self.assertEqual(result["status"], "rejected")
            self.assertFalse(output.exists())

    def test_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "research.jsonl"
            output = root / "reviewed.jsonl"
            source.write_text(json.dumps(reviewed_record(), ensure_ascii=False) + "\\n", encoding="utf-8")
            output.write_text("keep this existing data\\n", encoding="utf-8")
            result = import_reviewed_research(source, output)
            self.assertEqual(result["status"], "blocked")
            self.assertFalse(result["output_written"])
            self.assertEqual(output.read_text(encoding="utf-8"), "keep this existing data\\n")

    def test_input_and_output_cannot_be_the_same_file(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "research.jsonl"
            source.write_text(json.dumps(reviewed_record(), ensure_ascii=False) + "\\n", encoding="utf-8")
            original = source.read_text(encoding="utf-8")
            result = import_reviewed_research(source, source)
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(source.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
