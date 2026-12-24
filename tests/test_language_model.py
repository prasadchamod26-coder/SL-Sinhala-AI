import json, tempfile, unittest
from pathlib import Path
from app.language_model import BigramLanguageModel, read_texts, train_and_evaluate
from app.tokenizer import SinhalaTokenizer

class BigramModelTests(unittest.TestCase):
    def test_trains_and_assigns_probabilities(self):
        tokenizer = SinhalaTokenizer.train(["සිංහල", "සිංහල"])
        model = BigramLanguageModel.train(["සිංහල", "සිංහල"], tokenizer)
        ids = tokenizer.encode("සිංහල")
        self.assertGreater(model.probability(ids[0], ids[1]), 0)
        self.assertAlmostEqual(sum(model.probability(ids[0], i) for i in model.allowed_ids), 1.0)

    def test_evaluation_returns_perplexity(self):
        tokenizer = SinhalaTokenizer.train(["සිංහල භාෂාව", "සිංහල වචන"])
        model = BigramLanguageModel.train(["සිංහල භාෂාව", "සිංහල වචන"], tokenizer)
        metrics = model.evaluate(["සිංහල භාෂාව"], tokenizer)
        self.assertGreater(metrics["tokens"], 0)
        self.assertGreaterEqual(metrics["perplexity"], 1.0)
        self.assertIn("unknown_token_rate", metrics)
        self.assertGreaterEqual(metrics["unknown_token_rate"], 0.0)

    def test_save_and_load_preserves_counts(self):
        tokenizer = SinhalaTokenizer.train(["සිංහල"])
        model = BigramLanguageModel.train(["සිංහල"], tokenizer)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.json"
            model.save(path)
            loaded = BigramLanguageModel.load(path)
            self.assertEqual(dict(model.counts), dict(loaded.counts))
            self.assertEqual(loaded.vocabulary, tokenizer.tokens)

    def test_training_pipeline_requires_all_three_splits(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); data = root / "data"; data.mkdir()
            rows = {
                "train.jsonl": [{"text": "සිංහල පුහුණු දත්ත වාක්‍යය"}],
                "validation.jsonl": [{"text": "සිංහල තහවුරු දත්ත වාක්‍යය"}],
                "test.jsonl": [{"text": "සිංහල පරීක්ෂණ දත්ත වාක්‍යය"}],
            }
            for name, records in rows.items():
                (data / name).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in records), encoding="utf-8")
            result = train_and_evaluate(data, root / "out")
            self.assertEqual(result["training_records"], 1)
            self.assertEqual(result["tokenizer_type"], "unicode_grapheme")
            self.assertTrue((root / "out" / "model.json").exists())
            self.assertTrue((root / "out" / "metrics.json").exists())

if __name__ == "__main__":
    unittest.main()
