import json
import tempfile
import unittest
from pathlib import Path

from app.feature_drafter import (\n    FEATURE_TEMPLATES, build_feature_draft, validate_feature_source, write_feature_draft,\n)
from app.agent import SeedAgent
from app.memory import Memory


class FeatureDrafterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_builds_allowlisted_syntax_checked_feature_snapshot(self):
        draft = build_feature_draft("normalize-whitespace")
        self.assertEqual(draft["status"], "draft_ready_for_human_review")
        self.assertEqual(draft["syntax_check"], "passed")\n        self.assertEqual(draft["ast_safety_check"], "passed")\n        self.assertEqual(draft["safety_findings"], [])
        self.assertIn("def normalize_whitespace", draft["candidate_source"])
        self.assertFalse(draft["source_file_created"])
        self.assertFalse(draft["candidate_executed"])
        self.assertFalse(draft["candidate_applied"])
        self.assertTrue(draft["human_approval_required"])


    def test_all_fixed_templates_pass_static_ast_review(self):
        for name, source in FEATURE_TEMPLATES.items():
            with self.subTest(feature=name):
                result = validate_feature_source(source, name)
                self.assertTrue(result["passed"], result["findings"])
                self.assertEqual(result["findings"], [])

    def test_static_review_rejects_imports_and_blocked_calls(self):
        unsafe = "import os\\ndef slugify(value):\\n    return os.system(value)\\n"
        result = validate_feature_source(unsafe, "slugify")
        self.assertFalse(result["passed"])
        self.assertTrue(any("import_not_allowed" in item for item in result["findings"]))
        self.assertTrue(any("method_not_allowlisted" in item for item in result["findings"]))

    def test_static_review_rejects_dynamic_execution_and_wrong_function(self):
        unsafe = "def slugify(value):\\n    return eval(value)\\n"
        result = validate_feature_source(unsafe, "slugify")
        self.assertFalse(result["passed"])
        self.assertIn("blocked_call: eval", result["findings"])
        wrong_name = validate_feature_source("def other(value):\\n    return value\\n", "slugify")
        self.assertIn("unexpected_top_level_functions", wrong_name["findings"])

    def test_rejects_unrecognized_feature_instead_of_inventing_code(self):
        with self.assertRaisesRegex(ValueError, "Unsupported feature"):
            build_feature_draft("arbitrary_network_client")

    def test_writes_report_but_never_candidate_python_file(self):
        result = write_feature_draft("slugify", self.root)
        self.assertEqual(result["status"], "completed")
        report = json.loads((self.root / result["report_path"]).read_text(encoding="utf-8"))
        self.assertEqual(report["drafts"][0]["feature_name"], "slugify")
        self.assertFalse(report["safety"]["project_source_modified"])
        self.assertFalse((self.root / "app/generated_features/slugify.py").exists())

    def test_rejects_report_path_outside_project(self):
        with self.assertRaises(ValueError):
            write_feature_draft("clamp", self.root, "../outside.json")

    def test_agent_chat_creates_feature_draft_from_explicit_template(self):
        agent = SeedAgent(Memory(self.root / "core.db"), project_root=str(self.root))
        reply = agent.handle("feature: count_words")
        self.assertIn("count_words", reply)
        self.assertIn("feature-draft-latest.json", reply)
        self.assertIn("මිනිස් සමාලෝචනය", reply)
        self.assertFalse((self.root / "app/generated_features/count_words.py").exists())

    def test_agent_lists_templates_without_feature_name(self):
        agent = SeedAgent(Memory(self.root / "core.db"), project_root=str(self.root))
        reply = agent.handle("feature:")
        self.assertIn("normalize_whitespace", reply)
        self.assertIn("slugify", reply)


if __name__ == "__main__":
    unittest.main()
