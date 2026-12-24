"""Auditable local learning cycles; candidates are never activated automatically."""
import hashlib
import json
import math
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from app.dataset import prepare_corpus, verify_prepared_dataset
from app.neural_model import train_neural_model
from app.language_model import read_texts
from app.tokenizer import TOKENIZER_TYPES


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_metric_item(label, item):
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
    unknown = item.get("unknown_tokens")
    rate = item.get("unknown_token_rate")
    if isinstance(unknown, bool) or not isinstance(unknown, int) or unknown < 0:
        raise ValueError(f"{label} unknown_tokens must be a non-negative integer")
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not math.isfinite(rate) or not 0 <= rate <= 1:
        raise ValueError(f"{label} unknown_token_rate must be between 0 and 1")


def _validate_metrics(metrics, expected_epochs):
    if not isinstance(metrics, dict) or metrics.get("model_type") != "character_gru":
        raise ValueError("trainer returned an unsupported model type")
    history = metrics.get("history")
    if not isinstance(history, list) or len(history) != expected_epochs:
        raise ValueError("training history does not match the requested epoch count")
    for index, epoch in enumerate(history, 1):
        if not isinstance(epoch, dict) or epoch.get("epoch") != index:
            raise ValueError("training history epoch sequence is invalid")
        loss = epoch.get("training_average_nll")
        if isinstance(loss, bool) or not isinstance(loss, (int, float)) or not math.isfinite(loss) or loss < 0:
            raise ValueError(f"epoch {index} training_average_nll must be finite and non-negative")
        _validate_metric_item(f"epoch {index} validation", epoch.get("validation"))
    test = metrics.get("test")
    _validate_metric_item("test", test)
    return history[-1]["validation"], test


def run_learning_cycle(corpus_path, workspace, *, epochs=3, batch_size=16,
                       sequence_length=64, embedding_dim=48, hidden_size=64,
                       learning_rate=0.003, seed=42, tokenizer_type="unicode_grapheme"):
    """Validate a licensed corpus and train an isolated, review-only GRU candidate."""
    corpus_path = Path(corpus_path)
    workspace = Path(workspace)
    if not corpus_path.is_file():
        return {"status": "blocked", "reason": "corpus file does not exist"}
    if min(epochs, batch_size, sequence_length, embedding_dim, hidden_size) < 1 or learning_rate <= 0:
        raise ValueError("training parameters must be positive")
    if tokenizer_type not in TOKENIZER_TYPES:
        raise ValueError("unsupported tokenizer type")

    parameters = {
        "epochs": epochs, "batch_size": batch_size, "sequence_length": sequence_length,
        "embedding_dim": embedding_dim, "hidden_size": hidden_size,
        "learning_rate": learning_rate, "seed": seed, "tokenizer_type": tokenizer_type,
    }
    corpus_hash = _sha256(corpus_path)
    candidate_id = hashlib.sha256(
        (corpus_hash + json.dumps(parameters, sort_keys=True)).encode("utf-8")
    ).hexdigest()[:16]
    candidate_dir = workspace / "candidates" / candidate_id
    if candidate_dir.is_symlink():
        return {"status": "blocked", "reason": "candidate path is a symlink"}
    if candidate_dir.exists():
        return {"status": "candidate_exists", "candidate_id": candidate_id,
                "candidate_dir": str(candidate_dir), "activated": False}

    prepared_dir = workspace / "prepared"
    report = prepare_corpus(corpus_path, prepared_dir)
    if report.get("status") != "passed":
        return {"status": "rejected", "validation": report}

    integrity = verify_prepared_dataset(prepared_dir)
    if integrity.get("status") != "passed":
        return {
            "status": "blocked",
            "reason": "prepared dataset integrity verification failed",
            "integrity": integrity,
            "validation": report,
        }

    split_counts = report.get("split_counts", {})
    if any(split_counts.get(name, 0) < 1 for name in ("train", "validation", "test")):
        return {
            "status": "blocked",
            "reason": "corpus must populate train, validation and test splits before training",
            "validation": report,
        }

    for name in ("train", "validation", "test"):
        read_texts(prepared_dir / f"{name}.jsonl")

    candidate_dir.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = Path(tempfile.mkdtemp(prefix=f".{candidate_id}.", dir=candidate_dir.parent))
    try:
        metrics = train_neural_model(
            prepared_dir, staging_dir, epochs=epochs, batch_size=batch_size,
            sequence_length=sequence_length, embedding_dim=embedding_dim,
            hidden_size=hidden_size, learning_rate=learning_rate, seed=seed,
            tokenizer_type=tokenizer_type,
        )
        validation, test = _validate_metrics(metrics, epochs)

        required_files = ("vocab.json", "neural_model.pt", "neural_metrics.json")
        for name in required_files:
            artifact = staging_dir / name
            if artifact.is_symlink() or not artifact.is_file() or artifact.stat().st_size == 0:
                raise ValueError(f"trainer did not create a non-empty regular artifact: {name}")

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
            "artifact_sha256": {name: _sha256(staging_dir / name) for name in required_files},
            "warning": "Research candidate only; not a conversational LLM and not active until separately reviewed.",
        }
        (staging_dir / "candidate_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        os.replace(staging_dir, candidate_dir)
    except Exception:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    return {
        "status": "candidate_ready",
        "candidate_id": candidate_id,
        "candidate_dir": str(candidate_dir),
        "activated": False,
        "validation_metrics": validation,
        "test_metrics": test,
        "manifest": str(candidate_dir / "candidate_manifest.json"),
    }
