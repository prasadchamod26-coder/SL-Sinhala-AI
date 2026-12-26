"""Exam version 2. A fixed multiple-choice exam: a model passes a question if it finds the right option most likely.

Grammar: written-Sinhala subject and verb agreement. Word order and completion are made from
held-out Wikipedia sentences, so they need no hand-written answers. In every question the
first option is the correct one.
"""
import random

SUBJECTS = [("මම", "මි"), ("අපි", "මු"), ("ඔහු", "යි"), ("ඔවුහු", "ති")]
PHRASES = [("ගෙදර", "ය"), ("බත්", "ක"), ("වතුර", "බො"), ("පොත", "කියව"),
           ("ලියුම", "ලිය"), ("අහස", "බල"), ("පිට්ටනියේ", "දුව"), ("කේක්", "හද")]


# Words between subject and verb make agreement harder. None of the verbs below are practised.
DISTANCE = ["", "හෙට උදේ තනියම "]

# Extra training sentences. Their verbs and objects never appear in the exam, so marks show
# whether the model learned the rule and not the questions.
PRACTICE_PHRASES = [("සිංදු", "ගය"), ("නැටුම්", "නට"), ("මල්", "කඩ"), ("රෙදි", "සෝද"),
                    ("එළවළු", "විකුණ"), ("ගීත", "අස"), ("චිත්‍ර", "අඳි"), ("වැඩ", "කර"),
                    ("කෑම", "උය"), ("දොර", "වස")]
PRACTICE_TIMES = ["", "අද ", "දැන් ", "නිතරම ", "ඉක්මනින් ", "සවස ", "පසුව සතුටින් "]


def grammar_questions():
    questions = []
    for middle in DISTANCE:
        for subject, ending in SUBJECTS:
            for object_word, stem in PHRASES:
                forms = [ending] + [other for _, other in SUBJECTS if other != ending]
                questions.append([f"{subject} {middle}{object_word} {stem}{form}." for form in forms])
    return questions


def practice_sentences():
    return [f"{subject} {time}{object_word} {stem}{ending}."
            for subject, ending in SUBJECTS for time in PRACTICE_TIMES
            for object_word, stem in PRACTICE_PHRASES]


def sentences_from(texts):
    for text in texts:
        for part in text.replace("\n", ". ").split(". "):
            words = part.strip(" .").split()
            if 6 <= len(words) <= 16:
                yield words


def text_questions(texts, count=34, seed=0):
    """Return (word_order, completion) question lists."""
    pool = list(sentences_from(texts))
    chooser = random.Random(seed)
    chooser.shuffle(pool)
    endings = sorted({words[-1] for words in pool})
    order, completion = [], []
    for words in pool:
        right = " ".join(words) + "."
        if len(order) < count:
            places = [i for i in range(len(words) - 1) if words[i] != words[i + 1]]
            if places:  # only two neighbouring words change places
                i = chooser.choice(places)
                swapped = words[:i] + [words[i + 1], words[i]] + words[i + 2:]
                order.append([right, " ".join(swapped) + "."])
        elif len(completion) < count:
            # wrong endings that look like the right one are the hardest to reject
            for length in (2, 1, 0):
                alike = [word for word in endings if word != words[-1] and word.endswith(words[-1][len(words[-1]) - length:])]
                if len(alike) >= 3:
                    break
            wrong = chooser.sample(alike, 3) if len(alike) >= 3 else []
            if len(wrong) == 3:
                completion.append([right] + [" ".join(words[:-1] + [word]) + "." for word in wrong])
        else:
            break
    return order, completion


def sit_exam(loss_of_sentence, validation_texts):
    """loss_of_sentence(text) is the model's mean loss on it; lower means more likely."""
    order, completion = text_questions(validation_texts)
    sections = {"grammar": grammar_questions(), "word_order": order, "completion": completion}
    scores, correct, total = {}, 0, 0
    for name, questions in sections.items():
        right = 0
        for options in questions:
            losses = [loss_of_sentence(option) for option in options]
            right += losses[0] < min(losses[1:])
        scores[name] = f"{right}/{len(questions)}"
        correct, total = correct + right, total + len(questions)
    scores["version"] = 2
    scores["marks_percent"] = round(100 * correct / total, 1) if total else 0.0
    return scores
