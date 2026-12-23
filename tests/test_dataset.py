import json
import tempfile
import unittest
from pathlib import Path

from app.dataset import prepare_corpus, split_records, validate_records


def record(record_id="si-001", text="මෙය පරීක්ෂණය සඳහා භාවිත කරන සිංහල වාක්‍යයකි."):
    return {
        "id": record_id,
        "text": text,
        "source": "Author-written sample",
        "license": "owned",
        "language": "si-LK",
        "quality_score": 0.95,
        "privacy_review": True,
    }


class DatasetTests(unittest.TestCase):
    def test_accepts_valid_sinhala_record(self):
        result = validate_records([record()])
        self.assertEqual(len(result["valid_records"]), 1)
        self.assertEqual(result["errors"], [])

    def test_rejects_unapproved_license(self):
        item = record()
        item["license"] = "unknown"
        result = validate_records([item])
        self.assertTrue(any("allowlist" in error for error in result["errors"]))

    def test_rejects_unreviewed_privacy(self):
        item = record()
        item["privacy_review"] = False
        result = validate_records([item])
        self.assertTrue(any("privacy_review" in error for error in result["errors"]))

    def test_removes_duplicate_normalized_text(self):
        result = validate_records([record("one"), record("two", "  මෙය පරීක්ෂණය සඳහා භාවිත කරන සිංහල වාක්‍යයකි.  ")])
        self.assertEqual(len(result["valid_records"]), 1)
        self.assertEqual(result["duplicate_texts_removed"], 1)

    def test_split_is_deterministic_and_complete(self):
        rows = validate_records([record(f"id-{i}", f"සිංහල පරීක්ෂණ වාක්‍ය අංකය {i} සඳහා දත්ත මෙහි ඇත.") for i in range(30)])["valid_records"]
        first = split_records(rows)
        second = split_records(rows)
        self.assertEqual(first, second)
        self.assertEqual(sum(map(len, first.values())), 30)

    def test_invalid_file_writes_no_splits(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "input.jsonl"
            source.write_text(json.dumps(record(), ensure_ascii=False) + "\n" +
                              json.dumps({**record("bad"), "license": "unknown"}, ensure_ascii=False) + "\n",
                              encoding="utf-8")
            output = root / "prepared"
            report = prepare_corpus(source, output)
            self.assertEqual(report["status"], "rejected")
            self.assertFalse((output / "train.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
