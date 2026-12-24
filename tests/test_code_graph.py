import tempfile
import unittest
from pathlib import Path

from app.code_inspector import inspect_project


class CodeGraphTests(unittest.TestCase):
    def test_builds_module_and_function_edges(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            (root / "app" / "helpers.py").write_text("def clean(value):\n    return value.strip()\n", encoding="utf-8")
            (root / "app" / "service.py").write_text("from app.helpers import clean\ndef handle(value):\n    return clean(value)\n", encoding="utf-8")
            report = inspect_project(root)
            self.assertIn({"from": "app.service", "to": "app.helpers"}, report["module_edges"])
            self.assertTrue(any(edge["from"] == "app.service.handle" and edge["to"] == "app.helpers.clean" for edge in report["function_call_edges"]))

    def test_flags_simple_external_input_to_sensitive_sink(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            (root / "app" / "handler.py").write_text("def handle():\n    value = input()\n    eval(value)\n", encoding="utf-8")
            report = inspect_project(root)
            self.assertEqual(len(report["flow_findings"]), 1)
            self.assertEqual(report["flow_findings"][0]["sink"], "eval")

    def test_no_flow_finding_for_constant_input_to_sink(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            (root / "app" / "sample.py").write_text("def run():\n    value = 'fixed expression'\n    eval(value)\n", encoding="utf-8")
            report = inspect_project(root)
            self.assertEqual(report["flow_findings"], [])

    def test_graph_analysis_does_not_execute_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            marker = root / "marker.txt"
            (root / "app" / "sample.py").write_text(f"open({str(marker)!r}, 'w').write('ran')\n", encoding="utf-8")
            inspect_project(root)
            self.assertFalse(marker.exists())



    def test_handles_annotated_attribute_assignment_and_tracks_taint(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            source = (
                "class Handler:\\n"
                "    def run(self):\\n"
                "        self.value: str = input()\\n"
                "        eval(self.value)\\n"
            )
            (root / "app" / "handler.py").write_text(source, encoding="utf-8")
            report = inspect_project(root)
            self.assertEqual(len(report["flow_findings"]), 1)
            self.assertEqual(report["flow_findings"][0]["sink"], "eval")

    def test_annotated_attribute_constant_does_not_create_taint(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            source = (
                "class Handler:\\n"
                "    def run(self):\\n"
                "        self.value: str = 'fixed expression'\\n"
                "        eval(self.value)\\n"
            )
            (root / "app" / "handler.py").write_text(source, encoding="utf-8")
            report = inspect_project(root)
            self.assertEqual(report["flow_findings"], [])

if __name__ == "__main__":
    unittest.main()
