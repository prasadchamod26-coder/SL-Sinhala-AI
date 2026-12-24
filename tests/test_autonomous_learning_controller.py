import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.autonomous_learning_controller import decide_source, run_autonomous_learning_controller


class AutonomousLearningControllerTests(unittest.TestCase):
    def test_missing_metadata_is_retried(self):
        result = decide_source({"url": "https://example.org/data"})
        self.assertEqual(result["decision"], "retry")

    def test_archived_source_is_abandoned(self):
        result = decide_source({
            "url": "https://github.com/example/data",
            "public_metadata": {"archived": True},
        })
        self.assertEqual(result["decision"], "abandon")

    def test_gated_dataset_is_held_for_permission(self):
        result = decide_source({
            "url": "https://huggingface.co/datasets/example/data",
            "public_metadata": {"gated": True},
        })
        self.assertEqual(result["decision"], "hold_for_permission")

    def test_metadata_never_grants_download_or_training(self):
        result = decide_source({
            "url": "https://si.wikipedia.org/wiki/Test",
            "public_metadata": {"kind": "wikipedia_page_metadata"},
        })
        self.assertFalse(result.get("download_authorized", False))
        self.assertFalse(result.get("training_eligible", False))
        self.assertNotEqual(result["decision"], "approved")

    def test_controller_writes_auditable_decision_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            registry = root / "registry.jsonl"
            registry.write_text(
                '{"url":"https://github.com/example/old","title":"old",'
                '"public_metadata":{"archived":true}}\\n',
                encoding="utf-8",
            )
            report = root / "report.json"
            with patch(
                "app.autonomous_learning_controller.run_autonomous_learning_cycle",
                return_value={"status": "completed", "discovered_this_run": 1},
            ):
                result = run_autonomous_learning_controller(
                    registry_path=registry, report_path=report
                )
            self.assertTrue(report.is_file())
            self.assertEqual(result["stages"]["1_source_discovery"], "completed")
            self.assertEqual(result["stages"]["4_authorized_acquisition"], "not_completed")
            self.assertFalse(result["training_started"])
            saved = registry.read_text(encoding="utf-8")
            self.assertIn('"last_autonomous_decision": "abandon"', saved)
            self.assertIn('"research_status": "abandoned"', saved)


if __name__ == "__main__":
    unittest.main()
