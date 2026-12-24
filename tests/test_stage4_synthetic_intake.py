"""Stage 4 preparation tests using synthetic, author-written Sinhala only.

These tests do not download, copy, or claim permission for any third-party corpus.
"""
import json
import tempfile
import unittest
from pathlib import Path

from app.research_corpus import import_reviewed_research
from app.dataset import prepare_corpus, verify_prepared_dataset


def synthetic_reviewed_record(index):
    return {
        "source_id": f"synthetic-si-{index}",
        "url": "https://example.invalid/synthetic-author-written-test",
        "license": "owned",
        "language": "si-LK",
        "text": f"මෙය කෘත්‍රිම පරීක්ෂණ දත්ත අංක {index} සඳහා ලියූ සිංහල වාක්‍යයකි.",
        "quality_score": 0.95,
        "privacy_review": True,
        "privacy_notes": "Synthetic author-written text; contains no real person's data.",
        "rights_verified": True,
        "rights_evidence": "Synthetic test fixture authored for this test; not a third-party corpus.",
        "content_review": True,
        "review_status": "approved_for_corpus",
    }


class StageFourPreparationTests(unittest.TestCase):
    def test_synthetic_records_pass_review_bridge_and_dataset_pipeline(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            research = root / "synthetic-research.jsonl"
            reviewed = root / "reviewed-synthetic.jsonl"
            output = root / "prepared-synthetic"

            research.write_text(
                "".join(
                    json.dumps(synthetic_reviewed_record(i), ensure_ascii=False) + "\n"
                    for i in range(12)
                ),
                encoding="utf-8",
            )

            imported = import_reviewed_research(research, reviewed)
            self.assertEqual(imported["status"], "passed")
            self.assertEqual(imported["imported"], 12)

            prepared = prepare_corpus(reviewed, output)
            self.assertEqual(prepared["status"], "passed")
            self.assertEqual(prepared["accepted_records"], 12)
            self.assertEqual(prepared["split_counts"], {
                "train": 10, "validation": 1, "test": 1
            })
            self.assertEqual(verify_prepared_dataset(output)["status"], "passed")

            manifest = json.loads(
                (output / "dataset_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["accepted_records"], 12)
            self.assertEqual(manifest["language"], "si-LK")
            self.assertTrue(all(
                (output / f"{name}.jsonl").is_file()
                for name in ("train", "validation", "test")
            ))

    def test_synthetic_fixture_does_not_authorize_third_party_source(self):
        item = synthetic_reviewed_record(1)
        item["rights_verified"] = False
        item["rights_evidence"] = ""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            research = root / "research.jsonl"
            reviewed = root / "reviewed.jsonl"
            research.write_text(
                json.dumps(item, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            result = import_reviewed_research(research, reviewed)
            self.assertEqual(result["status"], "rejected")
            self.assertFalse(reviewed.exists())


if __name__ == "__main__":
    unittest.main()
