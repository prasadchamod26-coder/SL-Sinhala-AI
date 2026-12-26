import unittest

from app.qa_data import definition_pair, definition_pairs, prompt, review_set, training_text


class QuestionAnswerDataTest(unittest.TestCase):
    def test_takes_the_definition_sentence(self):
        article = "කොළඹ (ඉංග්‍රීසි: Colombo) යනු ශ්‍රී ලංකාවේ විශාලතම නගරය වේ. එය වරායකි.\nදෙවන ඡේදය."
        question, answer = definition_pair(article)
        self.assertEqual("කොළඹ යනු කුමක්ද?", question)
        self.assertTrue(answer.endswith("නගරය වේ."))
        self.assertNotIn("වරායකි", answer)

    def test_rejects_other_openings_and_leftover_markup(self):
        self.assertEqual([], definition_pairs([
            "මෙය හැඳින්වීමක් නොවන සාමාන්‍ය වාක්‍යයක් පමණක් වේ.",
            "නගරය | image = යනු ශ්‍රී ලංකාවේ විශාලතම නගරය වේ.",
            "ගස යනු ශාකයකි.",
        ]))

    def test_training_text_uses_the_same_prompt_as_answering(self):
        pair = ("ගස යනු කුමක්ද?", "ගස යනු කඳක් සහිත විශාල ශාකයකි.")
        self.assertEqual(f"{prompt(pair[0])} {pair[1]}\n", training_text([pair]))

    def test_review_set_labels_learned_and_unseen(self):
        learned = [(f"q{n}", "a") for n in range(30)]
        unseen = [(f"u{n}", "a") for n in range(4)]
        chosen = review_set(learned, unseen)
        self.assertEqual(14, len(chosen))
        self.assertEqual(10, sum(source == "learned" for source, _, _ in chosen))
        self.assertEqual(chosen, review_set(learned, unseen))


if __name__ == "__main__":
    unittest.main()
