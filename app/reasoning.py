"""Small step-by-step reasoning problems: addition, subtraction and comparison.

A program writes every example, so every answer is correct. The exam uses number
pairs and names that never appear in the training examples.
"""
import random

KINDS = ("add", "subtract", "compare")
TRAIN_NAMES = ["කමල්", "නිමල්", "සුනිල්", "අමාලි", "නදීශා", "රවී", "මාලා", "සමන්"]
EXAM_NAMES = ["පියල්", "දිලානි", "චමිඳු", "හිරුණි"]
# Comparison answers are a name copied from the question. With only a few names the model
# can memorise them instead of learning to copy, so training also uses many made-up ones.
NAME_STARTS = ["ක", "නි", "සු", "අ", "ර", "මා", "ස", "පි", "දි", "ච", "හි", "තා", "ග", "ල", "ජ", "වි"]
NAME_MIDDLES = ["", "ම", "ලා", "රු", "මි", "නී", "දී", "ස"]
NAME_ENDS = ["ල්", "න්", "නි", "ණි", "ඳු", "ර", "ලි", "කා", "ත්", "ය"]
ITEMS = ["අඹ", "පොත්", "පැන්සල්", "මල්", "බෝල", "කෙසෙල් ගෙඩි"]


def held_out(a, b):
    """Number pairs kept for the exam, in either order."""
    return (a + b) % 7 == 0


def copy_names(count=600, seed=3):
    """Real and made-up names for training. None of them is an exam name."""
    every = [start + middle + end for start in NAME_STARTS for middle in NAME_MIDDLES for end in NAME_ENDS]
    made_up = [name for name in every if name not in EXAM_NAMES and name not in TRAIN_NAMES]
    return TRAIN_NAMES + random.Random(seed).sample(made_up, count)


def example(kind, a, b, names, item):
    """(prompt, steps and answer, correct answer) for numbers a != b."""
    first, second = names
    if kind == "add":
        question = f"{first}ට {item} {a}යි තිබුණා. තව {b}ක් ලැබුණා. දැන් කීයද?"
        step, answer = f"{a} + {b} = {a + b}", str(a + b)
    elif kind == "subtract":
        a, b = max(a, b), min(a, b)
        question = f"{first}ට {item} {a}යි තිබුණා. {b}ක් දුන්නා. ඉතුරු කීයද?"
        step, answer = f"{a} - {b} = {a - b}", str(a - b)
    else:
        question = f"{first} ගාව {item} {a}යි. {second} ගාව {b}යි. වැඩියෙන් තියෙන්නේ කාටද?"
        step, answer = f"{a} {'>' if a > b else '<'} {b}", first if a > b else second
    return f"ප්‍රශ්නය: {question}\nපියවර:", f" {step}\nපිළිතුර: {answer}\n", answer


def _problems(seed, count, names, for_exam):
    chooser = random.Random(seed)
    for kind in KINDS:
        made = 0
        while made < count:
            a, b = chooser.sample(range(2, 100), 2)
            if held_out(a, b) == for_exam:
                made += 1
                yield kind, example(kind, a, b, chooser.sample(names, 2), chooser.choice(ITEMS))


def training_examples(count=12000, seed=1):
    examples = [prompt + solution for _, (prompt, solution, _) in _problems(seed, count, copy_names(), False)]
    random.Random(seed).shuffle(examples)
    return examples


def exam_problems(count=20, seed=2):
    return [(kind, prompt, answer) for kind, (prompt, _, answer) in _problems(seed, count, EXAM_NAMES, True)]


def final_answer(reply):
    lines = [line for line in reply.split("\n") if line.startswith("පිළිතුර:")]
    return lines[0].split(":", 1)[1].strip() if lines else ""


def sit_reasoning_exam(generate):
    """generate(prompt) returns the model's continuation. Only the final answer is marked."""
    right, total = dict.fromkeys(KINDS, 0), dict.fromkeys(KINDS, 0)
    for kind, prompt, answer in exam_problems():
        total[kind] += 1
        right[kind] += final_answer(generate(prompt)) == answer
    scores = {kind: f"{right[kind]}/{total[kind]}" for kind in KINDS}
    scores["marks_percent"] = round(100 * sum(right.values()) / sum(total.values()), 1)
    return scores
