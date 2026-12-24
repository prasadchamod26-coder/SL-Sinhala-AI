"""Small, transparent grapheme-level bigram language-model baseline.

This statistical baseline validates the training/evaluation pipeline. It is
not a neural network or a capable conversational LLM.
"""
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from app.tokenizer import SinhalaTokenizer


class BigramLanguageModel:
    def __init__(self, vocabulary, counts=None, alpha=0.1):
        if alpha <= 0:
            raise ValueError("alpha must be greater than zero")
        self.vocabulary = list(vocabulary)
        if len(self.vocabulary) != len(set(self.vocabulary)):
            raise ValueError("vocabulary contains duplicate tokens")
        self.token_to_id = {token: i for i, token in enumerate(self.vocabulary)}
        self.alpha = float(alpha)
        self.counts = defaultdict(Counter)
        for previous, following_counts in (counts or {}).items():
            self.counts[int(previous)].update({int(k): int(v) for k, v in following_counts.items()})
        self.allowed_ids = [i for i, token in enumerate(self.vocabulary)
                            if token not in ("<pad>", "<bos>")]
        if not self.allowed_ids:
            raise ValueError("vocabulary has no prediction tokens")

    @classmethod
    def train(cls, texts, tokenizer, alpha=0.1):
        model = cls(tokenizer.tokens, alpha=alpha)
        for text in texts:
            ids = tokenizer.encode(text, add_special_tokens=True)
            for previous, following in zip(ids, ids[1:]):
                if following in model.allowed_ids:
                    model.counts[previous][following] += 1
        return model

    def probability(self, previous_id, next_id):
        if previous_id < 0 or previous_id >= len(self.vocabulary):
            raise ValueError("previous token id is outside vocabulary")
        if next_id not in self.allowed_ids:
            return 0.0
        row = self.counts.get(previous_id, {})
        total = sum(row.get(i, 0) for i in self.allowed_ids)
        return (row.get(next_id, 0) + self.alpha) / (
            total + self.alpha * len(self.allowed_ids))

    def evaluate(self, texts, tokenizer):
        negative_log_likelihood = 0.0
        token_count = 0
        unknown_tokens = sum(tokenizer.count_unknown_tokens(text) for text in texts)
        input_tokens = sum(len(tokenizer.encode(text, add_special_tokens=False)) for text in texts)
        for text in texts:
            ids = tokenizer.encode(text, add_special_tokens=True)
            for previous, following in zip(ids, ids[1:]):
                probability = self.probability(previous, following)
                if probability <= 0:
                    raise ValueError("model produced a zero probability")
                negative_log_likelihood -= math.log(probability)
                token_count += 1
        if token_count == 0:
            raise ValueError("evaluation split contains no next-token examples")
        average_loss = negative_log_likelihood / token_count
        return {
            "tokens": token_count,
            "negative_log_likelihood": negative_log_likelihood,
            "average_nll": average_loss,
            "perplexity": math.exp(min(average_loss, 700)),
            "unknown_tokens": unknown_tokens,
            "unknown_token_rate": unknown_tokens / max(input_tokens, 1),
        }

    def save(self, path):
        payload = {"format_version": 1, "model_type": "character_bigram",
                   "alpha": self.alpha, "vocabulary": self.vocabulary,
                   "counts": {str(previous): {str(token): count for token, count in row.items()}
                              for previous, row in self.counts.items()}}
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path):
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("format_version") != 1 or payload.get("model_type") != "character_bigram":
            raise ValueError("unsupported model format")
        return cls(payload["vocabulary"], payload["counts"], payload["alpha"])


def read_texts(path):
    texts = []
    with Path(path).open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON") from exc
            if not isinstance(row, dict) or not isinstance(row.get("text"), str):
                raise ValueError(f"{path}:{line_number}: expected string 'text'")
            texts.append(row["text"])
    if not texts:
        raise ValueError(f"{path}: no text records found")
    return texts


def train_and_evaluate(data_dir, output_dir, alpha=0.1, tokenizer_type="unicode_grapheme"):
    data_dir, output_dir = Path(data_dir), Path(output_dir)
    train_texts = read_texts(data_dir / "train.jsonl")
    validation_texts = read_texts(data_dir / "validation.jsonl")
    test_texts = read_texts(data_dir / "test.jsonl")
    tokenizer = SinhalaTokenizer.train(train_texts, tokenizer_type=tokenizer_type)
    model = BigramLanguageModel.train(train_texts, tokenizer, alpha=alpha)
    metrics = {
        "model_type": "character_bigram",
        "training_records": len(train_texts),
        "validation_records": len(validation_texts),
        "test_records": len(test_texts),
        "vocabulary_size": len(tokenizer.tokens),
        "tokenizer_type": tokenizer.tokenizer_type,
        "alpha": alpha,
        "validation": model.evaluate(validation_texts, tokenizer),
        "test": model.evaluate(test_texts, tokenizer),
        "warning": "Statistical baseline only; not a neural network or conversational LLM."
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    tokenizer.save(output_dir / "vocab.json")
    model.save(output_dir / "model.json")
    (output_dir / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return metrics
