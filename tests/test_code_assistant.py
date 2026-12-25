import unittest

from tools.code_assistant import parse, paths


class CodeAssistantTests(unittest.TestCase):
    def test_names_cannot_leave_the_generated_folder(self):
        for name in ("../x", "a/b", "A", ""):
            with self.assertRaises(ValueError):
                paths(name)

    def test_two_python_blocks_are_accepted(self):
        reply = "```python\nx = 1\n```\n```python\nimport unittest\ndef test_x():\n    pass\n```"
        self.assertEqual("x = 1\n", parse(reply)[0])

    def test_broken_or_missing_code_is_refused(self):
        for reply in ("no code", "```python\ndef (\n```\n```python\nimport unittest\n```"):
            with self.assertRaises((ValueError, SyntaxError)):
                parse(reply)
