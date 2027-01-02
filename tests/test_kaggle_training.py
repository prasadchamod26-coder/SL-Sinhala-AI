import ast
import bz2
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(f"kaggle_{name}", ROOT / "kaggle" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class KaggleTrainingTests(unittest.TestCase):
    def test_wiki_markup_is_removed(self):
        text = "{{Infobox|{{a}}}}\n'''ශ්‍රී ලංකාව''' [[ඉන්දියානු සාගරය|සාගරයේ]] පිහිටි ලස්සන දිවයිනකි.<ref>x</ref>"
        result = load("train").clean_wikitext(text)
        self.assertEqual(1, len(result))
        self.assertNotRegex(result[0], r"[\[\]{}'<>]|Infobox")

    def test_english_lines_are_dropped(self):
        self.assertEqual([], load("train").clean_wikitext("This is a long English sentence that should not be kept."))

    def test_extra_source_that_fails_is_skipped_and_reported(self):
        page = ("<mediawiki><page><ns>0</ns><id>1</id><revision><text>"
                + "මෙය සිංහල පොතක ඇති දිගු වාක්‍යයක් වන අතර එය පුහුණුවට භාවිතා කළ හැක."
                + "</text></revision></page></mediawiki>")
        with tempfile.TemporaryDirectory() as folder:
            dump = Path(folder) / "books.xml.bz2"
            dump.write_bytes(bz2.compress(page.encode("utf-8")))
            texts, characters = load("train").read_extra(
                {"books": str(dump), "missing": str(Path(folder) / "none.bz2")})
        self.assertEqual(1, len(texts))
        self.assertEqual({"books": len(texts[0]), "missing": None}, characters)

    def test_only_a_model_at_least_as_good_is_released(self):
        spec = importlib.util.spec_from_file_location("release_gate", ROOT / "tools" / "release_gate.py")
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        good = {"validation_loss": 1.6, "exam": {"marks_percent": 85}, "reasoning": {"marks_percent": 80}}
        self.assertTrue(gate.passes(good))
        self.assertFalse(gate.passes({**good, "validation_loss": 1.8}))
        self.assertFalse(gate.passes({**good, "reasoning": {"marks_percent": 40}}))

    def test_build_makes_one_self_contained_script(self):
        build = load("build").build
        with tempfile.TemporaryDirectory() as folder:
            build("someone", folder, resume=True)
            script = (Path(folder) / "train.py").read_text(encoding="utf-8")
            metadata = json.loads((Path(folder) / "kernel-metadata.json").read_text())
        ast.parse(script)
        self.assertNotIn("from app.", script)
        self.assertIn("class SinhalaTokenizer", script)
        self.assertIn("EXPECT_CHECKPOINT = True", script)
        self.assertEqual(["someone/sl-sinhala-ai-checkpoint-v2"], metadata["dataset_sources"])
        self.assertTrue(metadata["is_private"])
