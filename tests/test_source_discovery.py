import tempfile
import unittest
from pathlib import Path

from app.source_discovery import discover_sources


class SourceDiscoveryTests(unittest.TestCase):
    def test_discovers_sinhala_candidates_without_approving_them(self):
        result = discover_sources()
        self.assertEqual(result["status"], "completed")
        self.assertGreaterEqual(result["candidate_count"], 4)
        self.assertTrue(all(item["language"] == "si-LK" for item in result["candidates"]))
        self.assertTrue(all(item["training_eligible"] is False for item in result["candidates"]))
        self.assertTrue(all(item["rights_verified"] is False for item in result["candidates"]))
        wiki = next(item for item in result["candidates"] if item["source_id"] == "wikimedia-sinhala-wikipedia-current-dump")
        self.assertEqual(wiki["license"], "cc-by-sa")
        self.assertIn("share-alike", " ".join(wiki["restrictions"]))

    def test_commercial_filter_excludes_mixed_and_restricted_licences(self):
        result = discover_sources(commercial_only=True)
        ids = {item["source_id"] for item in result["candidates"]}
        self.assertNotIn("sinhala-1.5b-mixed-corpus", ids)
        self.assertNotIn("ldc-lorelei-sinhala-2025", ids)
        self.assertTrue(result["excluded"])

    def test_modality_filter_returns_only_text_sources(self):
        result = discover_sources(modality="text")
        self.assertTrue(result["candidates"])
        self.assertTrue(all(item["modality"] == "text" for item in result["candidates"]))

    def test_catalog_flags_unavailable_and_low_readiness_sources(self):
        result = discover_sources()
        by_id = {item["source_id"]: item for item in result["candidates"]}
        excluded_by_id = {item["source_id"]: item for item in result["excluded"]}
        self.assertNotIn("lirneasia-facebook-decade-corpora", by_id)
        self.assertEqual(excluded_by_id["lirneasia-facebook-decade-corpora"]["reason"],
                         "corpus files removed from public access")
        common = by_id["mozilla-common-voice-spontaneous-sinhala-6"]
        self.assertEqual(common["validated_transcriptions"], 0)
        self.assertEqual(common["untranscribed_clips"], 58)
        self.assertEqual(common["speaker_count"], 1)
        openslr = by_id["openslr-slr52-sinhala"]
        self.assertEqual(openslr["utterance_count_approx"], 185000)
        self.assertEqual(openslr["license_version"], "CC BY-SA 4.0")
        wiki = by_id["wikimedia-sinhala-wikipedia-current-dump"]
        self.assertEqual(wiki["availability_status"], "legacy_dump_endpoint_migration_required")

    def test_commercial_filter_excludes_unavailable_corpus_files(self):
        result = discover_sources(commercial_only=True)
        ids = {item["source_id"] for item in result["candidates"]}
        self.assertNotIn("lirneasia-facebook-decade-corpora", ids)
        self.assertTrue(any(item["source_id"] == "lirneasia-facebook-decade-corpora"
                            for item in result["excluded"]))

    def test_writes_machine_readable_catalog(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "reports" / "sources.json"
            result = discover_sources(commercial_only=True, output_path=path)
            self.assertTrue(path.is_file())
            self.assertEqual(result["candidate_count"], len(__import__("json").loads(path.read_text(encoding="utf-8"))["candidates"]))


if __name__ == "__main__":
    unittest.main()
