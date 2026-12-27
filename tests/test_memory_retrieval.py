import tempfile
import unittest
from pathlib import Path

from app.memory import Memory


class MemoryRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.memory = Memory(Path(self.temp_dir.name) / "memory.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_finds_relevant_sinhala_memory(self):
        self.memory.remember("project", "SL Sinhala AI ව්‍යාපෘතියේ ප්‍රධාන ඉලක්කය ස්වාධීන සිංහල AI එකක් ගොඩනැගීමයි")
        self.memory.remember("note", "අද කාලගුණය ගැන සටහනක්")
        results = self.memory.search_memories("සිංහල AI ව්‍යාපෘතියේ ඉලක්කය")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["category"], "project")
        self.assertGreaterEqual(results[0]["relevance"], 0.25)

    def test_conjunct_words_stay_whole(self):
        self.memory.remember("note", "ශ්‍රේණිය ගැන සටහනක්")
        self.assertEqual(self.memory.search_memories("ශ්‍රී"), [])

    def test_common_words_alone_do_not_match(self):
        self.memory.remember("note", "මගේ බල්ලා කළුයි")
        self.assertEqual(self.memory.search_memories("මගේ ගම මොකක්ද"), [])

    def test_returns_empty_for_empty_or_unmatched_query(self):
        self.memory.remember("note", "කෘෂිකර්මය පිළිබඳ සටහනක්")
        self.assertEqual(self.memory.search_memories(""), [])
        self.assertEqual(self.memory.search_memories("සම්පූර්ණයෙන් වෙනස් මාතෘකාව"), [])

    def test_limits_results_and_rejects_non_string_query(self):
        for index in range(5):
            self.memory.remember("note", f"සිංහල ව්‍යාපෘති සටහන {index}")
        self.assertEqual(len(self.memory.search_memories("සිංහල ව්‍යාපෘතිය", limit=2)), 2)
        with self.assertRaises(TypeError):
            self.memory.search_memories(None)


if __name__ == "__main__":
    unittest.main()
