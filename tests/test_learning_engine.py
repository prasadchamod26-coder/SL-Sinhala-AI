import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.learning_engine import run_learning_cycle


def corpus_record(index):
    return {
        "id": f"owned-{index}",
        "text": f"සිංහල භාෂා ඉගෙනුම් පරීක්ෂණ වාක්‍ය අංකය {index} සඳහා අන්තර්ගතය.",
        "source": "Author-written test corpus",
        "license": "owned",
        "language": "si-LK",
        "quality_score": 0.95,
        "privacy_review": True,
        "rights_verified": True,
        "rights_evidence": "Author-created original test text",
        "privacy_notes": "No personal data; synthetic test fixture.",
    }


class LearningEngineTests(unittest.TestCase):
    def _write_corpus(self, path, count=120):
        path.write_text(
            "".join(json.dumps(corpus_record(i), ensure_ascii=False) + "\n" for i in range(count)),
            encoding="utf-8",
        )

    def _fake_trainer(self, data_dir, output_dir, **kwargs):
        output_dir.mkdir(parents=True, exist_ok=True)
        for name in ("vocab.json", "neural_model.pt", "neural_metrics.json"):
            (output_dir / name).write_text("test-artifact", encoding="utf-8")
        return {
            "model_type": "character_gru",
            "history": [{"epoch": 1, "validation": {
                "tokens": 40, "average_nll": 2.0, "perplexity": 7.4,
            }}],
            "test": {"tokens": 30, "average_nll": 2.1, "perplexity": 8.2},
        }

    def test_cycle_creates_review_only_candidate(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            corpus = root / "corpus.jsonl"
            self._write_corpus(corpus)
            with patch("app.learning_engine.train_neural_model", side_effect=self._fake_trainer):
                result = run_learning_cycle(corpus, root / "learning", epochs=1)
            self.assertEqual(result["status"], "candidate_ready")
            self.assertFalse(result["activated"])
            manifest = json.loads(Path(result["manifest"]).read_text(encoding="utf-8"))
            self.assertEqual(manifest["status"], "awaiting_human_review")
            self.assertFalse(manifest["activated"])
            self.assertEqual(set(manifest["artifact_sha256"]), {
                "vocab.json", "neural_model.pt", "neural_metrics.json"
            })

    def test_rejected_corpus_never_starts_training(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            corpus = root / "corpus.jsonl"
            bad = corpus_record(1)
            bad["license"] = "unknown-license"
            corpus.write_text(json.dumps(bad, ensure_ascii=False) + "\n", encoding="utf-8")
            with patch("app.learning_engine.train_neural_model") as trainer:
                result = run_learning_cycle(corpus, root / "learning")
            self.assertEqual(result["status"], "rejected")
            trainer.assert_not_called()

    def test_invalid_training_metrics_are_not_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            corpus = root / "corpus.jsonl"
            self._write_corpus(corpus)

            def invalid_trainer(data_dir, output_dir, **kwargs):
                output_dir.mkdir(parents=True, exist_ok=True)
                for name in ("vocab.json", "neural_model.pt", "neural_metrics.json"):
                    (output_dir / name).write_text("artifact", encoding="utf-8")
                return {
                    "model_type": "character_gru",
                    "history": [{"validation": {"tokens": 0, "average_nll": 2.0, "perplexity": 7.4}}],
                    "test": {"tokens": 20, "average_nll": 2.0, "perplexity": 7.4},
                }

            with patch("app.learning_engine.train_neural_model", side_effect=invalid_trainer):
                with self.assertRaisesRegex(ValueError, "token count"):
                    run_learning_cycle(corpus, root / "learning", epochs=1)

    def test_existing_candidate_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            corpus = root / "corpus.jsonl"
            self._write_corpus(corpus)
            workspace = root / "learning"
            with patch("app.learning_engine.train_neural_model", side_effect=self._fake_trainer):
                first = run_learning_cycle(corpus, workspace, epochs=1)
                second = run_learning_cycle(corpus, workspace, epochs=1)
            self.assertEqual(first["candidate_id"], second["candidate_id"])
            self.assertEqual(second["status"], "candidate_exists")


if __name__ == "__main__":
    unittest.main()
