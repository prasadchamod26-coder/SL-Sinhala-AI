"""Auditable local learning cycles; candidates are never activated automatically."""
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from app.dataset import prepare_corpus
from app.neural_model import train_neural_model
from app.language_model import read_texts


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_metrics(metrics):
    if not isinstance(metrics, dict) or metrics.get("model_type") != "character_gru":
        raise ValueError("trainer returned an unsupported model type")
    history = metrics.get("history")
    if not isinstance(history, list) or not history:
        raise ValueError("training history is missing")
    validation = history[-1].get("validation") if isinstance(history[-1], dict) else None
    test = metrics.get("test")
    for label, item in (("validation", validation), ("test", test)):
        if not isinstance(item, dict):
            raise ValueError(f"{label} metrics are missing")
        tokens = item.get("tokens")
        loss = item.get("average_nll")
        perplexity = item.get("perplexity")
        if isinstance(tokens, bool) or not isinstance(tokens, int) or tokens <= 0:
            raise ValueError(f"{label} token count must be a positive integer")
        if isinstance(loss, bool) or not isinstance(loss, (int, float)) or not math.isfinite(loss) or loss < 0:
            raise ValueError(f"{label} average_nll must be finite and non-negative")
        if isinstance(perplexity, bool) or not isinstance(perplexity, (int, float)) or not math.isfinite(perplexity) or perplexity < 1:
            raise ValueError(f"{label} perplexity must be finite and at least 1")
    return validation, test


def run_learning_cycle(corpus_path, workspace, *, epochs=3, batch_size=16,
                       sequence_length=64, embedding_dim=48, hidden_size=64,
                       learning_rate=0.003, seed=42):
    """Validate a licensed corpus and train an isolated, review-only GRU candidate."""
    corpus_path = Path(corpus_path)
    workspace = Path(workspace)
    if not corpus_path.is_file():
        return {"status": "blocked", "reason": "corpus file does not exist"}
    if min(epochs, batch_size, sequence_length, embedding_dim, hidden_size) < 1 or learning_rate <= 0:
        raise ValueError("training parameters must be positive")

    prepared_dir = workspace / "prepared"
    report = prepare_corpus(corpus_path, prepared_dir)
    if report.get("status") != "passed":
        return {"status": "rejected", "validation": report}

    split_counts = report.get("split_counts", {})
    if any(split_counts.get(name, 0) < 1 for name in ("train", "validation", "test")):
        return {
            "status": "blocked",
            "reason": "corpus must populate train, validation and test splits before training",
            "validation": report,
        }

    # Verify the actual files too; never trust only the summary counts.
    for name in ("train", "validation", "test"):
        read_texts(prepared_dir / f"{name}.jsonl")

    parameters = {
        "epochs": epochs, "batch_size": batch_size, "sequence_length": sequence_length,
        "embedding_dim": embedding_dim, "hidden_size": hidden_size,
        "learning_rate": learning_rate, "seed": seed,
    }
    corpus_hash = _sha256(corpus_path)
    candidate_id = hashlib.sha256(
        (corpus_hash + json.dumps(parameters, sort_keys=True)).encode("utf-8")
    ).hexdigest()[:16]
    candidate_dir = workspace / "candidates" / candidate_id
    if candidate_dir.exists():
        return {"status": "candidate_exists", "candidate_id": candidate_id,
                "candidate_dir": str(candidate_dir), "activated": False}

    candidate_dir.parent.mkdir(parents=True, exist_ok=True)
    metrics = train_neural_model(
        prepared_dir, candidate_dir, epochs=epochs, batch_size=batch_size,
        sequence_length=sequence_length, embedding_dim=embedding_dim,
        hidden_size=hidden_size, learning_rate=learning_rate, seed=seed,
    )
    validation, test = _validate_metrics(metrics)

    required_files = ("vocab.json", "neural_model.pt", "neural_metrics.json")
    missing = [name for name in required_files if not (candidate_dir / name).is_file()]
    if missing:
        raise ValueError("trainer did not create required artifacts: " + ", ".join(missing))

    manifest = {
        "format_version": 1,
        "candidate_id": candidate_id,
        "status": "awaiting_human_review",
        "activated": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "corpus_sha256": corpus_hash,
        "corpus_records": report.get("accepted_records", 0),
        "license_counts": report.get("license_counts", {}),
        "split_counts": split_counts,
        "training_parameters": parameters,
        "validation_metrics": validation,
        "test_metrics": test,
        "artifact_sha256": {name: _sha256(candidate_dir / name) for name in required_files},
        "warning": "Research candidate only; not a conversational LLM and not active until separately reviewed.",
    }
    (candidate_dir / "candidate_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "status": "candidate_ready",
        "candidate_id": candidate_id,
        "candidate_dir": str(candidate_dir),
        "activated": False,
        "validation_metrics": validation,
        "test_metrics": test,
        "manifest": str(candidate_dir / "candidate_manifest.json"),
    }
