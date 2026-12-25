import ast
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
        self.assertEqual(["someone/sl-sinhala-ai-checkpoint"], metadata["dataset_sources"])
        self.assertTrue(metadata["is_private"])
