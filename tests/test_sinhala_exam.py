import unittest

from app.sinhala_exam import PHRASES, PRACTICE_PHRASES, grammar_questions, practice_sentences, sit_exam, text_questions

# every sentence ends differently, so that completion questions have wrong options
TEXTS = [f"මෙය පරීක්ෂණ වාක්‍යයක් ලෙස ලියන ලද අංක{n}" for n in range(100)]


class SinhalaExamTests(unittest.TestCase):
    def test_paper_is_well_formed(self):
        order, completion = text_questions(TEXTS)
        questions = grammar_questions() + order + completion
        self.assertEqual(132, len(questions))
        for options in questions:
            self.assertEqual(len(options), len(set(options)))

    def test_practice_never_contains_exam_words(self):
        self.assertFalse({stem for _, stem in PHRASES} & {stem for _, stem in PRACTICE_PHRASES})
        self.assertFalse({word for word, _ in PHRASES} & {word for word, _ in PRACTICE_PHRASES})
        exam = {option for options in grammar_questions() for option in options}
        self.assertFalse(exam & set(practice_sentences()))

    def test_marking(self):
        right = {options[0] for options in grammar_questions()}
        scores = sit_exam(lambda text: 0.0 if text in right else 1.0, [])
        self.assertEqual("64/64", scores["grammar"])
        self.assertEqual(100.0, scores["marks_percent"])
        self.assertEqual(0.0, sit_exam(lambda text: 1.0, [])["marks_percent"])
