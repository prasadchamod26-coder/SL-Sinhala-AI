import re
import unittest

from app.reasoning import (copy_names, EXAM_NAMES, exam_problems, final_answer, held_out, sit_reasoning_exam,
                           training_examples)


def solve(prompt):
    a, b = map(int, re.findall(r"\d+", prompt))
    names = re.findall(r"(\S+) ගාව", prompt)
    if names:
        return f" x\nපිළිතුර: {names[0] if a > b else names[1]}\n"
    return f" x\nපිළිතුර: {a - b if 'දුන්නා' in prompt else a + b}\n"


class ReasoningTest(unittest.TestCase):
    def test_exam_is_never_practised(self):
        for text in training_examples(count=300):
            a, b = map(int, re.findall(r"\d+", text.split("\n")[0]))
            self.assertFalse(held_out(a, b))
            self.assertFalse(any(name in text for name in EXAM_NAMES))
        for _, prompt, _ in exam_problems():
            self.assertTrue(held_out(*map(int, re.findall(r"\d+", prompt))))

    def test_answers_are_correct_and_marked(self):
        scores = sit_reasoning_exam(solve)
        self.assertEqual(100.0, scores["marks_percent"])
        self.assertEqual("20/20", scores["compare"])
        self.assertEqual(0.0, sit_reasoning_exam(lambda prompt: "වවව")["marks_percent"])

    def test_training_uses_many_names_but_no_exam_name(self):
        names = copy_names()
        self.assertGreater(len(set(names)), 500)
        self.assertFalse(set(names) & set(EXAM_NAMES))
        text = "".join(training_examples())
        self.assertFalse([name for name in EXAM_NAMES if name in text])

    def test_only_the_answer_line_counts(self):
        self.assertEqual("7", final_answer(" 3 + 4 = 7\nපිළිතුර: 7"))
        self.assertEqual("", final_answer(" 3 + 4 = 7"))


if __name__ == "__main__":
    unittest.main()
