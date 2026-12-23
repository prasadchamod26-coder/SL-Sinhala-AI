import json, tempfile, unittest
from pathlib import Path
from app.tokenizer import SinhalaTokenizer, SPECIAL_TOKENS

class SinhalaTokenizerTests(unittest.TestCase):
    def test_reserved_ids_are_stable(self):
        tok = SinhalaTokenizer.train(["අම්මා සිංහල"])
        self.assertEqual(tok.tokens[:4], SPECIAL_TOKENS)
        self.assertEqual((tok.pad_id, tok.unk_id, tok.bos_id, tok.eos_id), (0, 1, 2, 3))

    def test_sinhala_round_trip_preserves_combining_marks(self):
        text = "සිංහල භාෂාව"
        tok = SinhalaTokenizer.train([text])
        self.assertEqual(tok.decode(tok.encode(text)), text)

    def test_unknown_codepoint_maps_to_unk(self):
        tok = SinhalaTokenizer.train(["සිංහල"])
        ids = tok.encode("සිංහල🙂", add_special_tokens=False)
        self.assertEqual(ids[-1], tok.unk_id)

    def test_training_order_is_deterministic(self):
        a = SinhalaTokenizer.train(["අඅබ", "බඅ"])
        b = SinhalaTokenizer.train(["බඅ", "අඅබ"])
        self.assertEqual(a.tokens, b.tokens)

    def test_save_and_load(self):
        tok = SinhalaTokenizer.train(["මගේ සිංහල දත්ත"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "vocab.json"
            tok.save(path)
            loaded = SinhalaTokenizer.load(path)
            self.assertEqual(loaded.tokens, tok.tokens)
            self.assertEqual(loaded.decode(loaded.encode("මගේ සිංහල දත්ත")), "මගේ සිංහල දත්ත")

    def test_jsonl_corpus_requires_text_records(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "corpus.jsonl"
            path.write_text(json.dumps({"text": "සිංහල දත්ත"}, ensure_ascii=False) + "\n", encoding="utf-8")
            self.assertEqual(SinhalaTokenizer.from_jsonl(path).decode(
                SinhalaTokenizer.from_jsonl(path).encode("සිංහල දත්ත")), "සිංහල දත්ත")

if __name__ == "__main__":
    unittest.main()
