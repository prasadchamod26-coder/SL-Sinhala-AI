import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CommandLineTests(unittest.TestCase):
    def run_help(self, *arguments):
        return subprocess.run(
            [sys.executable, str(ROOT / "main.py"), *arguments, "--help"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        )

    def test_main_help_parses(self):
        result = self.run_help()
        self.assertIn("train-word-embeddings", result.stdout)
        self.assertIn("word-neighbors", result.stdout)

    def test_word_embedding_commands_have_help(self):
        train = self.run_help("train-word-embeddings")
        neighbors = self.run_help("word-neighbors")
        self.assertIn("--window-size", train.stdout)
        self.assertIn("--model-dir", neighbors.stdout)


if __name__ == "__main__":
    unittest.main()
