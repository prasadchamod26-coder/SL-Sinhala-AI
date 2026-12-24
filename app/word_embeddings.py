"""Local Sinhala word-level distributional embeddings (skip-gram with negative sampling).

These vectors encode co-occurrence patterns, not verified meanings or reasoning.
They require a reviewed, permitted corpus for meaningful training.
"""
import json
import math
import random
import re
from collections import Counter
from pathlib import Path
import unicodedata

from app.language_model import read_texts

SPECIAL_WORDS = ["<pad>", "<unk>"]
SINHALA_OR_LATIN_WORD = re.compile(r"[\u0D80-\u0DFF\u200C\u200D]+|[A-Za-z0-9]+")


def tokenize_words(text):
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    normalized = unicodedata.normalize("NFC", text)
    return SINHALA_OR_LATIN_WORD.findall(normalized)


def build_vocabulary(texts, min_frequency=1):
    if isinstance(min_frequency, bool) or not isinstance(min_frequency, int) or min_frequency < 1:
        raise ValueError("min_frequency must be a positive integer")
    counts = Counter(token for text in texts for token in tokenize_words(text))
    words = [word for word, count in counts.items()
             if count >= min_frequency and word not in SPECIAL_WORDS]
    words.sort(key=lambda word: (-counts[word], word))
    return SPECIAL_WORDS + words


def build_context_pairs(texts, word_to_id, window_size=2):
    if isinstance(window_size, bool) or not isinstance(window_size, int) or window_size < 1:
        raise ValueError("window_size must be a positive integer")
    pairs = []
    unknown = 0
    total = 0
    for text in texts:
        ids = []
        for word in tokenize_words(text):
            total += 1
            token_id = word_to_id.get(word, 1)
            unknown += token_id == 1
            ids.append(token_id)
        for center_index, center in enumerate(ids):
            if center in (0, 1):
                continue
            left = max(0, center_index - window_size)
            right = min(len(ids), center_index + window_size + 1)
            for context_index in range(left, right):
                if context_index == center_index:
                    continue
                context = ids[context_index]
                if context not in (0, 1):
                    pairs.append((center, context))
    return pairs, {"tokens": total, "unknown_tokens": unknown,
                   "unknown_token_rate": unknown / max(total, 1)}


def train_word_embeddings(data_dir, output_dir, embedding_dim=64, window_size=2,
                          min_frequency=1, negatives=5, epochs=5, batch_size=256,
                          learning_rate=0.003, seed=42):
    try:
        import torch
        from torch import nn
    except ImportError as exc:
        raise RuntimeError("Install requirements-ml.txt to train word embeddings.") from exc
    integer_params = (embedding_dim, window_size, min_frequency, negatives, epochs, batch_size)
    if any(isinstance(value, bool) or not isinstance(value, int) or value < 1 for value in integer_params):
        raise ValueError("integer training parameters must be positive")
    if not math.isfinite(learning_rate) or learning_rate <= 0:
        raise ValueError("learning_rate must be finite and positive")

    random.seed(seed)
    torch.manual_seed(seed)
    data_dir, output_dir = Path(data_dir), Path(output_dir)
    model_path = output_dir / "word_embeddings.pt"
    metrics_path = output_dir / "word_embedding_metrics.json"
    if model_path.exists() or metrics_path.exists():
        raise FileExistsError("refusing to overwrite an existing word-embedding artifact")
    train_texts = read_texts(data_dir / "train.jsonl")
    validation_texts = read_texts(data_dir / "validation.jsonl")
    test_texts = read_texts(data_dir / "test.jsonl")
    vocabulary = build_vocabulary(train_texts, min_frequency)
    word_to_id = {word: index for index, word in enumerate(vocabulary)}
    train_pairs, _ = build_context_pairs(train_texts, word_to_id, window_size)
    validation_pairs, validation_coverage = build_context_pairs(validation_texts, word_to_id, window_size)
    test_pairs, test_coverage = build_context_pairs(test_texts, word_to_id, window_size)
    if len(vocabulary) < 4:
        raise ValueError("training corpus must contain at least two distinct words")
    if not train_pairs or not validation_pairs or not test_pairs:
        raise ValueError("train, validation and test splits must each contain known word-context pairs")

    class SkipGram(nn.Module):
        def __init__(self):
            super().__init__()
            self.center = nn.Embedding(len(vocabulary), embedding_dim)
            self.context = nn.Embedding(len(vocabulary), embedding_dim)
            nn.init.uniform_(self.center.weight, -0.5 / embedding_dim, 0.5 / embedding_dim)
            nn.init.zeros_(self.context.weight)

        def forward(self, centers, contexts, negative_contexts):
            center_vectors = self.center(centers)
            positive_vectors = self.context(contexts)
            negative_vectors = self.context(negative_contexts)
            positive_scores = (center_vectors * positive_vectors).sum(dim=1)
            negative_scores = torch.bmm(negative_vectors, center_vectors.unsqueeze(2)).squeeze(2)
            return positive_scores, negative_scores

    model = SkipGram()
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate)
    generator = torch.Generator().manual_seed(seed)

    def evaluate(pairs, coverage):
        model.eval()
        positive_total = 0.0
        negative_total = 0.0
        count = 0
        with torch.no_grad():
            for start in range(0, len(pairs), batch_size):
                batch = pairs[start:start + batch_size]
                centers = torch.tensor([pair[0] for pair in batch], dtype=torch.long)
                contexts = torch.tensor([pair[1] for pair in batch], dtype=torch.long)
                negative_contexts = torch.randint(2, len(vocabulary), (len(batch), negatives),
                                                  generator=generator)
                negative_contexts = torch.where(
                    negative_contexts == contexts.unsqueeze(1),
                    2 + ((negative_contexts - 2 + 1) % (len(vocabulary) - 2)),
                    negative_contexts)
                positive_scores, negative_scores = model(centers, contexts, negative_contexts)
                positive_total += float(torch.nn.functional.softplus(-positive_scores).sum().item())
                negative_total += float(torch.nn.functional.softplus(negative_scores).sum().item())
                count += len(batch)
        return {
            "positive_pairs": count,
            "positive_loss": positive_total / max(count, 1),
            "negative_loss_per_sample": negative_total / max(count * negatives, 1),
            **coverage,
        }

    history = []
    for epoch in range(epochs):
        model.train()
        order = list(range(len(train_pairs)))
        random.Random(seed + epoch).shuffle(order)
        total_loss = 0.0
        seen = 0
        for start in range(0, len(order), batch_size):
            batch = [train_pairs[index] for index in order[start:start + batch_size]]
            centers = torch.tensor([pair[0] for pair in batch], dtype=torch.long)
            contexts = torch.tensor([pair[1] for pair in batch], dtype=torch.long)
            negative_contexts = torch.randint(2, len(vocabulary), (len(batch), negatives),
                                              generator=generator)
            negative_contexts = torch.where(
                negative_contexts == contexts.unsqueeze(1),
                2 + ((negative_contexts - 2 + 1) % (len(vocabulary) - 2)),
                negative_contexts)
            positive_scores, negative_scores = model(centers, contexts, negative_contexts)
            loss = (torch.nn.functional.softplus(-positive_scores).mean()
                    + torch.nn.functional.softplus(negative_scores).mean())
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            total_loss += float(loss.item()) * len(batch)
            seen += len(batch)
        history.append({
            "epoch": epoch + 1,
            "training_loss": total_loss / max(seen, 1),
            "validation": evaluate(validation_pairs, validation_coverage),
        })

    test_metrics = evaluate(test_pairs, test_coverage)
    output_dir.mkdir(parents=True, exist_ok=True)
    config = {
        "format_version": 1, "model_type": "sinhala_skipgram_negative_sampling",
        "vocabulary_size": len(vocabulary), "embedding_dim": embedding_dim,
        "window_size": window_size, "negative_samples": negatives,
        "min_frequency": min_frequency, "seed": seed,
    }
    torch.save({"config": config, "vocabulary": vocabulary,
                "state_dict": model.state_dict()}, output_dir / "word_embeddings.pt")
    metrics = {
        **config, "training_records": len(train_texts),
        "validation_records": len(validation_texts), "test_records": len(test_texts),
        "training_pairs": len(train_pairs), "validation_pairs": len(validation_pairs),
        "test_pairs": len(test_pairs), "epochs": epochs, "batch_size": batch_size,
        "learning_rate": learning_rate, "history": history, "test": test_metrics,
        "warning": "Distributional word vectors reflect co-occurrence, not verified semantics or conversational reasoning.",
    }
    metrics_path.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return metrics


def nearest_neighbors(model_dir, word, limit=10):
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError("Install requirements-ml.txt to inspect word embeddings.") from exc
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be a positive integer")
    checkpoint = torch.load(Path(model_dir) / "word_embeddings.pt",
                            map_location="cpu", weights_only=True)
    config = checkpoint.get("config", {})
    vocabulary = checkpoint.get("vocabulary", [])
    if (config.get("model_type") != "sinhala_skipgram_negative_sampling"
            or config.get("vocabulary_size") != len(vocabulary)
            or len(vocabulary) < 3 or len(vocabulary) != len(set(vocabulary))):
        raise ValueError("invalid word-embedding checkpoint metadata")
    if word not in vocabulary:
        return {"word": word, "status": "out_of_vocabulary", "neighbors": []}
    state = checkpoint.get("state_dict", {})
    weights = state.get("center.weight")
    if weights is None or tuple(weights.shape) != (len(vocabulary), config.get("embedding_dim")):
        raise ValueError("word-embedding weights do not match checkpoint metadata")
    vectors = torch.nn.functional.normalize(weights.float(), p=2, dim=1)
    similarities = torch.mv(vectors, vectors[vocabulary.index(word)])
    similarities[vocabulary.index(word)] = -torch.inf
    similarities[0] = -torch.inf
    similarities[1] = -torch.inf
    neighbor_count = min(limit, max(len(vocabulary) - 3, 0))
    return {
        "word": word, "status": "found",
        "neighbors": [{"word": vocabulary[index], "cosine_similarity": float(similarities[index].item())}
                      for index in torch.topk(similarities, neighbor_count).indices.tolist()] if neighbor_count else [],
    }
