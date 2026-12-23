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

    def test_detects_common_static_risks_without_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            (root / "app" / "risks.py").write_text(
                "def shared(items=[]):\n    return items\n"
                "def run(user_input):\n    eval(user_input)\n"
                "    try:\n        pass\n    except:\n        pass\n"
                "    import subprocess\n    subprocess.run(user_input, shell=True)\n",
                encoding="utf-8",
            )
            report = inspect_project(root)
            rules = {item["rule_id"] for item in report["findings"]}
            self.assertTrue({
                "mutable_default_argument", "dynamic_code_execution",
                "bare_except", "subprocess_shell_true",
            }.issubset(rules))
            self.assertFalse(report["execution_performed"])

    def test_secret_finding_never_echoes_value(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "app").mkdir()
            secret = "THIS_IS_A_FAKE_LONG_TOKEN_12345"
            (root / "app" / "config_sample.py").write_text(
                f'api_key = "{secret}"\n', encoding="utf-8"
            )
            report = inspect_project(root)
            rendered = str(report)
            self.assertIn("possible_api_key", rendered)
            self.assertNotIn(secret, rendered)


if __name__ == "__main__":
    unittest.main()
