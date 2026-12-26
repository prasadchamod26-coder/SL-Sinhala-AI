import tempfile
import unittest
from pathlib import Path

from app.agent import SeedAgent
from app.memory import Memory


class AgentMemoryRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.memory = Memory(Path(self.temp_dir.name) / "memory.db")
        self.agent = SeedAgent(self.memory, project_root=self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_explicit_memory_search_command(self):
        self.memory.remember("project", "SL Sinhala AI හි ප්‍රධාන අරමුණ සිංහල භාෂා AI එකක් ගොඩනැගීමයි")
        reply = self.agent.handle("මතකයෙන් සොයන්න: SL Sinhala AI අරමුණ")
        self.assertIn("අදාළ සුරැකි මතක", reply)
        self.assertIn("වචන-ගැළපීම", reply)

    def test_fallback_uses_relevant_memory_without_claiming_understanding(self):
        self.memory.remember("project", "මගේ ව්‍යාපෘතියේ නම SL Sinhala AI")
        reply = self.agent.handle("මගේ ව්‍යාපෘතියේ නම මොකක්ද?")
        self.assertIn("SL Sinhala AI", reply)
        self.assertIn("තවම පුළුල් භාෂා අවබෝධයෙන්", reply)


if __name__ == "__main__":
    unittest.main()
