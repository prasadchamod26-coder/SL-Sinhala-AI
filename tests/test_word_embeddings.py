import json
import tempfile
import unittest
from pathlib import Path

from app.word_embeddings import build_context_pairs, build_vocabulary, tokenize_words


class SinhalaWordEmbeddingTests(unittest.TestCase):
    def test_tokenize_words_normalizes_and_keeps_sinhala_words(self):
        tokens = tokenize_words("සිංහල භාෂාව, ශ්‍රී ලංකාව!")
        self.assertEqual(tokens, ["සිංහල", "භාෂාව", "ශ්‍රී", "ලංකාව"])\n        self.assertEqual(tokenize_words("සිංහල\u200dභාෂාව"), ["සිංහල\u200dභාෂාව"])

    def test_vocabulary_is_deterministic(self):
        texts = ["සිංහල භාෂාව සිංහල", "භාෂාව අපේ"]
        self.assertEqual(build_vocabulary(texts), build_vocabulary(reversed(texts)))

    def test_context_pairs_respect_window_and_unknowns(self):
        vocab = build_vocabulary(["අපි සිංහල ඉගෙන ගනිමු"])
        mapping = {word: index for index, word in enumerate(vocab)}
        pairs, coverage = build_context_pairs(["අපි සිංහල ඉගෙන ගනිමු"], mapping, window_size=1)
        self.assertEqual(len(pairs), 6)
        self.assertEqual(coverage["unknown_tokens"], 0)
        self.assertEqual(coverage["unknown_token_rate"], 0.0)

    def test_unknown_words_are_counted_and_omitted_from_pairs(self):
        vocab = build_vocabulary(["අපි සිංහල"])
        mapping = {word: index for index, word in enumerate(vocab)}
        pairs, coverage = build_context_pairs(["අපි අලුත් සිංහල"], mapping)
        self.assertEqual(coverage["unknown_tokens"], 1)
        self.assertGreater(coverage["unknown_token_rate"], 0)
        self.assertTrue(all(1 not in pair for pair in pairs))

    def test_training_requires_all_three_splits_and_writes_artifacts(self):
        try:
            import torch
        except ImportError:
            self.skipTest("PyTorch optional dependency not installed")
        from app.word_embeddings import train_word_embeddings, nearest_neighbors

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data = root / "data"
            data.mkdir()
            splits = {
                "train.jsonl": ["සිංහල භාෂාව ඉගෙන ගනිමු", "අපි සිංහල භාෂාව කතා කරමු"],
                "validation.jsonl": ["සිංහල භාෂාව හොඳයි"],
                "test.jsonl": ["අපි භාෂාව ඉගෙන ගනිමු"],
            }
            for name, texts in splits.items():
                (data / name).write_text("".join(
                    json.dumps({"text": text}, ensure_ascii=False) + "\n" for text in texts
                ), encoding="utf-8")
            output = root / "model"
            metrics = train_word_embeddings(
                data, output, embedding_dim=8, window_size=1,
                negatives=2, epochs=1, batch_size=4,
            )
            self.assertEqual(metrics["model_type"], "sinhala_skipgram_negative_sampling")
            self.assertGreater(metrics["test"]["positive_pairs"], 0)
            self.assertTrue((output / "word_embeddings.pt").is_file())
            self.assertTrue((output / "word_embedding_metrics.json").is_file())
            self.assertEqual(nearest_neighbors(output, "සිංහල")["status"], "found")
            self.assertEqual(nearest_neighbors(output, "නොදන්නා")["status"], "out_of_vocabulary")


if __name__ == "__main__":
    unittest.main()
