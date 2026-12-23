import ast
import unittest

from app.code_drafter import draft_mutable_default_repair


class CodeDrafterTests(unittest.TestCase):
    def test_drafts_list_default_without_writing_or_executing(self):
        source = "def collect(items=[]):\n    items.append(1)\n    return items\n"
        result = draft_mutable_default_repair(source, 1)
        self.assertIn("def collect(items=None):", result["candidate_source"])
        self.assertIn("if items is None:\n        items = []", result["candidate_source"])
        self.assertIsNotNone(ast.parse(result["candidate_source"]))
        self.assertFalse(result["source_written"])
        self.assertFalse(result["candidate_executed"])
        self.assertTrue(result["human_approval_required"])

    def test_preserves_docstring_and_inserts_guard_after_it(self):
        source = (
            'def collect(items=[]):\n'
            '    """Collect values safely."""\n'
            '    items.append(1)\n'
            '    return items\n'
        )
        result = draft_mutable_default_repair(source, 1)
        candidate = result["candidate_source"]
        self.assertIn('    """Collect values safely."""\n    if items is None:', candidate)
        self.assertLess(candidate.index('"""Collect values safely."""'), candidate.index("if items is None:"))
        self.assertEqual(ast.get_docstring(ast.parse(candidate).body[0]), "Collect values safely.")

    def test_refuses_docstring_only_function(self):
        source = 'def collect(items=[]):\n    """No executable statements."""\n'
        with self.assertRaises(ValueError):
            draft_mutable_default_repair(source, 1)

    def test_supports_dict_and_set_literals(self):
        for literal in ("{}", "{1, 2}"):
            with self.subTest(literal=literal):
                source = f"def build(value={literal}):\n    return value\n"
                result = draft_mutable_default_repair(source, 1)
                self.assertIn(f"value = {literal}", result["candidate_source"])

    def test_maps_trailing_positional_default_to_correct_parameter(self):
        source = "def build(first, second=[]):\n    return second\n"
        result = draft_mutable_default_repair(source, 1)
        self.assertIn("def build(first, second=None):", result["candidate_source"])
        self.assertIn("if second is None:", result["candidate_source"])

    def test_supports_keyword_only_default(self):
        source = "def build(*, items=[]):\n    return items\n"
        result = draft_mutable_default_repair(source, 1)
        self.assertIn("def build(*, items=None):", result["candidate_source"])
        self.assertIn("if items is None:", result["candidate_source"])

    def test_preserves_crlf_newlines(self):
        source = "def build(items=[]):\r\n    return items\r\n"
        result = draft_mutable_default_repair(source, 1)
        self.assertIn("\r\n", result["candidate_source"])
        self.assertNotIn("\n", result["candidate_source"].replace("\r\n", ""))

    def test_refuses_non_literal_mutable_default(self):
        source = "def build(items=[factory()]):\n    return items\n"
        with self.assertRaises(ValueError):
            draft_mutable_default_repair(source, 1)

    def test_refuses_multiple_mutable_defaults(self):
        source = "def build(items=[], options={}):\n    return items, options\n"
        with self.assertRaises(ValueError):
            draft_mutable_default_repair(source, 1)

    def test_refuses_wrong_line_and_invalid_source(self):
        with self.assertRaises(ValueError):
            draft_mutable_default_repair("def build(items=[]):\n    return items\n", 2)
        with self.assertRaises(ValueError):
            draft_mutable_default_repair("def broken(:\n", 1)


if __name__ == "__main__":
    unittest.main()
