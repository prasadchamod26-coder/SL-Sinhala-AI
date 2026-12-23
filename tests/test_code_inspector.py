import tempfile
import unittest
from pathlib import Path

from app.code_inspector import inspect_project


class CodeInspectorTests(unittest.TestCase):
    def test_reports_functions_classes_and_imports(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            (root / "app" / "sample.py").write_text(
                'import json\n\nclass Brain:\n    """Core brain."""\n    def think(self, goal):\n        return goal\n',
                encoding="utf-8",
            )
            report = inspect_project(root)
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["files_scanned"], 1)
            item = report["files"][0]
            self.assertIn("json", item["imports"])
            self.assertEqual(item["classes"][0]["name"], "Brain")
            self.assertEqual(item["functions"][0]["name"], "think")
            self.assertFalse(report["execution_performed"])

    def test_reports_syntax_error_without_executing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            marker = root / "should_not_exist.txt"
            (root / "app" / "broken.py").write_text(
                f'open({str(marker)!r}, "w").write("executed")\ndef broken(:\n    pass\n',
                encoding="utf-8",
            )
            report = inspect_project(root)
            self.assertEqual(report["files_with_errors"], 1)
            self.assertEqual(report["files"][0]["status"], "syntax_error")
            self.assertFalse(marker.exists())

    def test_ignores_python_files_outside_allowlist(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "other").mkdir()
            (root / "other" / "ignored.py").write_text("x = 1\n", encoding="utf-8")
            report = inspect_project(root)
            self.assertEqual(report["files_scanned"], 0)

    def test_rejects_non_directory_root(self):
        with tempfile.TemporaryDirectory() as folder:
            file_path = Path(folder) / "file.txt"
            file_path.write_text("x", encoding="utf-8")
            with self.assertRaises(ValueError):
                inspect_project(file_path)


if __name__ == "__main__":
    unittest.main()
