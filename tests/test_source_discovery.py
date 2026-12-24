import tempfile
import unittest
from pathlib import Path

from app.source_discovery import discover_sources


class SourceDiscoveryTests(unittest.TestCase):
    def test_discovers_sinhala_candidates_without_approving_them(self):
        result = discover_sources()
        self.assertEqual(result["status"], "completed")
        self.assertGreaterEqual(result["candidate_count"], 4)
        self.assertTrue(all(
            item["language"] in {"si-LK", "si-en"} or item["language"].startswith("multilingual-si")
            for item in result["candidates"]
        ))
        self.assertTrue(all(item["training_eligible"] is False for item in result["candidates"]))
        self.assertTrue(all(item["rights_verified"] is False for item in result["candidates"]))
        hansard = next(item for item in result["candidates"] if item["source_id"] == "sl-parliamentary-hansard-17-26")
        self.assertEqual(hansard["license"], "apache-2.0")
        self.assertFalse(hansard["rights_verified"])
        self.assertFalse(hansard["privacy_review"])
        self.assertFalse(hansard["training_eligible"])
        self.assertIn("hold_pending", hansard["commercial_use"])
        serendip = next(item for item in result["candidates"] if item["source_id"] == "serendip-cpt-sinhala")
        self.assertEqual(serendip["license"], "cc-by")
        self.assertNotEqual(serendip["reported_rows_in_card"], serendip["viewer_rows_visible"])
        raw = next(item for item in result["candidates"] if item["source_id"] == "sinhala-nlp-sinhala-corpus")
        self.assertEqual(raw["license"], "unknown_not_declared")
        nsina = next(item for item in result["candidates"] if item["source_id"] == "sinhala-nlp-nsina")
        self.assertEqual(nsina["article_count"], 506932)
        self.assertIn("hold_pending", nsina["commercial_use"])
        diverse = next(item for item in result["candidates"] if item["source_id"] == "minuri-diverse-sinhala-dataset")
        self.assertEqual(diverse["high_confidence_rows"], 7706748)
        commons = next(item for item in result["candidates"] if item["source_id"] == "heymeowcat-sinhala-commons")
        self.assertEqual(commons["license"], "mixed")
        for item in (serendip, raw, nsina, diverse, commons):
            self.assertFalse(item["training_eligible"])
            self.assertFalse(item["rights_verified"])
        tts = next(item for item in result["candidates"] if item["source_id"] == "openslr-slr30-sinhala-tts")
        self.assertEqual(tts["audio_archive_size_mb"], 699)
        self.assertFalse(tts["training_eligible"])
        asr = next(item for item in result["candidates"] if item["source_id"] == "sinhaspeech-sinhala-asr-aggregated")
        self.assertEqual(asr["examples_approx"], 154828)
        self.assertIn("not count as independent", " ".join(asr["restrictions"]))
        dictionary = next(item for item in result["candidates"] if item["source_id"] == "sinhala-dictionary-gplv3")
        self.assertEqual(dictionary["word_list_version_count"], 72981)
        ukc = next(item for item in result["candidates"] if item["source_id"] == "sinhala-ukc-lexicon")
        self.assertEqual(ukc["license"], "cc-by-nc-sa")
        ner = next(item for item in result["candidates"] if item["source_id"] == "sin-glue-sinhala-ner")
        self.assertEqual(ner["examples"], 5000)
        sts = next(item for item in result["candidates"] if item["source_id"] == "sin-glue-sinhala-sts")
        self.assertEqual(sts["examples"], 5000)
        parallel = next(item for item in result["candidates"] if item["source_id"] == "wmt19-sinhala-english-parallel")
        self.assertEqual(parallel["opensubtitles_sentence_pairs"], 601164)
        library = next(item for item in result["candidates"] if item["source_id"] == "national-library-sri-lanka-digital-library")
        self.assertEqual(library["sinhala_books_reported"], 300)
        for item in (tts, asr, dictionary, ukc, ner, sts, parallel, library):
            self.assertFalse(item["training_eligible"])
            self.assertFalse(item["rights_verified"])
        index = next(item for item in result["candidates"] if item["source_id"] == "lk-datasets-discovery-index")
        self.assertEqual(index["dataset_count"], 26)
        pos = next(item for item in result["candidates"] if item["source_id"] == "sinhala-pos-data-nlpc-uom")
        self.assertEqual(pos["annotated_word_count"], 253636)
        qa = next(item for item in result["candidates"] if item["source_id"] == "sqad-sinhala-question-answering")
        self.assertEqual(qa["qa_pairs_approx"], 110000)
        thesis = next(item for item in result["candidates"] if item["source_id"] == "iit-sinhala-qa-thesis-dataset")
        self.assertEqual(thesis["qa_pairs_reported"], 16000)
        hansard_ocr = next(item for item in result["candidates"] if item["source_id"] == "sinhala-hansard-trilingual-ocr-derived")
        self.assertEqual(hansard_ocr["total_rows"], 353769)
        gazettes = next(item for item in result["candidates"] if item["source_id"] == "sri-lanka-extraordinary-gazettes-archive")
        self.assertEqual(gazettes["coverage_start_year"], 2010)
        ocr = next(item for item in result["candidates"] if item["source_id"] == "sinhala-pali-historical-ocr-dataset")
        self.assertEqual(ocr["test_pages"], 480)
        for item in (index, pos, qa, thesis, hansard_ocr, gazettes, ocr):
            self.assertFalse(item["training_eligible"])
            self.assertFalse(item["rights_verified"])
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
            self.assertEqual(result["output_write"]["status"], "created")

    def test_existing_catalog_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sources.json"
            path.write_text("preserve existing report", encoding="utf-8")
            result = discover_sources(output_path=path)
            self.assertEqual(result["output_write"]["status"], "blocked")
            self.assertEqual(path.read_text(encoding="utf-8"), "preserve existing report")

    def test_catalog_output_symlink_is_never_followed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "important.txt"
            target.write_text("preserve target", encoding="utf-8")
            link = root / "sources.json"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are unavailable on this platform")
            result = discover_sources(output_path=link)
            self.assertEqual(result["output_write"]["status"], "blocked")
            self.assertEqual(target.read_text(encoding="utf-8"), "preserve target")


if __name__ == "__main__":
    unittest.main()
