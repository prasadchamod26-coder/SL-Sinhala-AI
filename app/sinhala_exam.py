"""A fixed multiple-choice exam: a model passes a question if it finds the right option most likely.

Grammar: written-Sinhala subject and verb agreement. Word order and completion are made from
held-out Wikipedia sentences, so they need no hand-written answers. In every question the
first option is the correct one.
"""
import random

SUBJECTS = [("මම", "මි"), ("අපි", "මු"), ("ඔහු", "යි"), ("ඔවුහු", "ති")]
PHRASES = [("ගෙදර", "ය"), ("බත්", "ක"), ("වතුර", "බො"), ("පොත", "කියව"),
           ("ලියුම", "ලිය"), ("අහස", "බල"), ("පිට්ටනියේ", "දුව"), ("කේක්", "හද")]


def grammar_questions():
    questions = []
    for subject, ending in SUBJECTS:
        for object_word, stem in PHRASES:
            forms = [ending] + [other for _, other in SUBJECTS if other != ending]
            questions.append([f"{subject} {object_word} {stem}{form}." for form in forms])
    return questions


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
            shuffled = words[:]
            chooser.shuffle(shuffled)
            if shuffled != words:
                order.append([right, " ".join(shuffled) + "."])
        elif len(completion) < count:
            wrong = [word for word in chooser.sample(endings, min(4, len(endings))) if word != words[-1]][:3]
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
    scores["marks_percent"] = round(100 * correct / total, 1) if total else 0.0
    return scores
