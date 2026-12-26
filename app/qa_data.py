"""Question-answer pairs taken from the first sentence of encyclopedia articles.

Only definition sentences ("X යනු ...") are used, so every answer is text a person
wrote, not a translation or another model's output.
"""
import random
import re

QUESTION, ANSWER = "ප්‍රශ්නය: ", "පිළිතුර:"
DEFINITION = re.compile(r"^(.{2,60}?)\s+යනු[,\s]")


def definition_pair(article):
    """(question, answer) from an article's opening sentence, or None."""
    sentence = article.split("\n", 1)[0].split(". ", 1)[0].strip().rstrip(".")
    found = DEFINITION.match(sentence)
    if not found or any(mark in sentence for mark in "|{}[]=<>"):
        return None
    term = " ".join(re.sub(r"\([^()]*\)", " ", found.group(1)).split()).strip(" ,")
    if len(term) < 2 or any(mark in term for mark in "():;") or not 5 <= len(sentence.split()) <= 40:
        return None
    return f"{term} යනු කුමක්ද?", sentence + "."


def definition_pairs(articles):
    return [pair for pair in map(definition_pair, articles) if pair]


def prompt(question):
    return f"{QUESTION}{question}\n{ANSWER}"


def training_text(pairs):
    return "".join(f"{prompt(question)} {answer}\n" for question, answer in pairs)


def review_set(learned, unseen, each=10, seed=0):
    """Questions for the owner to judge: from learned articles and from new ones."""
    chooser = random.Random(seed)
    return [(source, question, answer)
            for source, pairs in (("learned", learned), ("unseen", unseen))
            for question, answer in chooser.sample(pairs, min(each, len(pairs)))]
