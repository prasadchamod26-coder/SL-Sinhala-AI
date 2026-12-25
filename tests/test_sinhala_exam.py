import unittest

from app.sinhala_exam import grammar_questions, sit_exam, text_questions

# every sentence ends differently, so that completion questions have wrong options
TEXTS = [f"මෙය පරීක්ෂණ වාක්‍යයක් ලෙස ලියන ලද අංක{n}" for n in range(100)]


class SinhalaExamTests(unittest.TestCase):
    def test_paper_has_one_hundred_well_formed_questions(self):
        order, completion = text_questions(TEXTS)
        questions = grammar_questions() + order + completion
        self.assertEqual(100, len(questions))
        for options in questions:
            self.assertEqual(len(options), len(set(options)))

    def test_marking(self):
        right = {options[0] for options in grammar_questions()}
        scores = sit_exam(lambda text: 0.0 if text in right else 1.0, [])
        self.assertEqual("32/32", scores["grammar"])
        self.assertEqual(100.0, scores["marks_percent"])
        self.assertEqual(0.0, sit_exam(lambda text: 1.0, [])["marks_percent"])
