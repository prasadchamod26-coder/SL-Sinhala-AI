import json
import tempfile
import unittest
from pathlib import Path

try:
    import torch
except ImportError:
    torch = None


@unittest.skipIf(torch is None, "PyTorch optional dependency not installed")
class NeuralModelTests(unittest.TestCase):
    def test_tiny_gru_training_pipeline_and_generation(self):
        from app.neural_model import generate_text, train_neural_model

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data = root / "data"
            data.mkdir()
            splits = {
                "train.jsonl": ["සිංහල භාෂාව ඉගෙන ගනිමු", "අපේ රට ශ්‍රී ලංකාවයි"],
                "validation.jsonl": ["සිංහල වචන භාවිතා කරමු"],
                "test.jsonl": ["අද අපි සිංහල ලියමු"],
            }
            for name, texts in splits.items():
                rows = "".join(
                    json.dumps({"text": value}, ensure_ascii=False) + "\n"
                    for value in texts
                )
                (data / name).write_text(rows, encoding="utf-8")

            result = train_neural_model(
                data,
                root / "model",
                epochs=1,
                batch_size=2,
                sequence_length=12,
                embedding_dim=8,
                hidden_size=12,
            )

            self.assertEqual(result["model_type"], "character_gru")
            self.assertGreaterEqual(result["test"]["perplexity"], 1)
            self.assertEqual(result["tokenizer_type"], "unicode_grapheme")
            self.assertIn("unknown_token_rate", result["test"])
            self.assertTrue((root / "model" / "neural_model.pt").exists())
            self.assertTrue((root / "model" / "neural_metrics.json").exists())

            generated = generate_text(
                root / "model",
                "සිංහල",
                max_new_tokens=5,
                temperature=0,
                top_k=5,
            )
            self.assertTrue(generated.startswith("සිංහල"))
            self.assertGreaterEqual(len(generated), len("සිංහල"))


if __name__ == "__main__":
    unittest.main()
