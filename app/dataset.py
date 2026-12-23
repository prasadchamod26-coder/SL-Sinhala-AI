"""Auditable Sinhala corpus ingestion and deterministic dataset preparation.

Uses only the Python standard library. It does not scrape sources or assume
that publicly visible text is licensed for model training.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Iterable

ALLOWED_LICENSES = {
    "public_domain",
    "cc0",
    "cc-by",
    "cc-by-sa",
    "owned",
    "permission_granted",
}
REQUIRED_FIELDS = {"id", "text", "source", "license", "language", "quality_score", "privacy_review"}
SINHALA_RE = re.compile(r"[\u0D80-\u0DFF]")
SPACE_RE = re.compile(r"\s+")


class CorpusValidationError(ValueError):
    """Raised when corpus input cannot be safely processed."""


def normalize_text(text: str) -> str:
    """Normalize Unicode Sinhala text without altering its wording."""
    return SPACE_RE.sub(" ", unicodedata.normalize("NFC", text)).strip()


def _record_errors(record: object, line_number: int) -> list[str]:
    prefix = f"line {line_number}"
    if not isinstance(record, dict):
        return [f"{prefix}: record must be a JSON object"]

    errors = [f"{prefix}: missing field '{key}'" for key in sorted(REQUIRED_FIELDS - record.keys())]
    if errors:
        return errors

    for field in ("id", "text", "source", "license", "language"):
        if not isinstance(record[field], str) or not record[field].strip():
            errors.append(f"{prefix}: '{field}' must be a non-empty string")

    if isinstance(record.get("text"), str):
        cleaned = normalize_text(record["text"])
        if len(cleaned) < 20:
            errors.append(f"{prefix}: text must contain at least 20 characters")
        if not SINHALA_RE.search(cleaned):
            errors.append(f"{prefix}: text does not contain Sinhala characters")

    if record.get("language") != "si-LK":
        errors.append(f"{prefix}: language must be 'si-LK' for this corpus")

    if record.get("license") not in ALLOWED_LICENSES:
        errors.append(f"{prefix}: license is not on the approved allowlist")

    score = record.get("quality_score")
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1:
        errors.append(f"{prefix}: quality_score must be a number from 0 to 1")
    elif score < 0.7:
        errors.append(f"{prefix}: quality_score below minimum threshold 0.7")

    if record.get("privacy_review") is not True:
        errors.append(f"{prefix}: privacy_review must be true")

    return errors


def load_jsonl(path: Path) -> tuple[list[dict], list[str]]:
    records: list[dict] = []
    errors: list[str] = []
    path = Path(path)
    with path.open("r", encoding="utf-8") as stream:
        for line_number, raw in enumerate(stream, 1):
            if not raw.strip():
                continue
            try:
                record = json.loads(raw)
            except json.JSONDecodeError as exc:
                errors.append(f"line {line_number}: invalid JSON ({exc.msg})")
                continue
            errors.extend(_record_errors(record, line_number))
            if isinstance(record, dict):
                records.append(record)
    return records, errors


def validate_records(records: Iterable[dict]) -> dict:
    errors: list[str] = []
    valid: list[dict] = []
    seen_ids: set[str] = set()
    seen_text: set[str] = set()
    duplicates = 0

    for index, record in enumerate(records, 1):
        record_errors = _record_errors(record, index)
        if record_errors:
            errors.extend(record_errors)
            continue

        record_id = record["id"].strip()
        text = normalize_text(record["text"])
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if record_id in seen_ids:
            errors.append(f"record {index}: duplicate id '{record_id}'")
            continue
        if digest in seen_text:
            duplicates += 1
            continue

        seen_ids.add(record_id)
        seen_text.add(digest)
        cleaned = dict(record)
        cleaned["id"] = record_id
        cleaned["text"] = text
        cleaned["text_sha256"] = digest
        valid.append(cleaned)

    return {
        "valid_records": valid,
        "errors": errors,
        "duplicate_texts_removed": duplicates,
        "input_count": len(list(records)) if not isinstance(records, list) else len(records),
    }


def split_records(records: list[dict], train: float = 0.8, validation: float = 0.1) -> dict[str, list[dict]]:
    if not 0 < train < 1 or not 0 <= validation < 1 or train + validation >= 1:
        raise ValueError("split ratios must be positive and leave a non-empty test ratio")
    output = {"train": [], "validation": [], "test": []}
    for record in records:
        # Stable per-record split so reruns are reproducible.
        bucket = int(hashlib.sha256(record["text_sha256"].encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
        if bucket < train:
            split = "train"
        elif bucket < train + validation:
            split = "validation"
        else:
            split = "test"
        output[split].append(record)
    return output


def prepare_corpus(input_path: Path, output_dir: Path) -> dict:
    raw_records, parse_errors = load_jsonl(input_path)
    report = validate_records(raw_records)
    report["errors"] = parse_errors + report["errors"]
    report["parsed_records"] = len(raw_records)
    report["accepted_records"] = len(report["valid_records"])
    report["rejected_or_invalid_records"] = len(raw_records) - report["accepted_records"]
    report["license_counts"] = dict(Counter(r["license"] for r in report["valid_records"]))
    report["split_counts"] = {}

    if report["errors"]:
        report["status"] = "rejected"
        report["note"] = "No dataset splits were written because validation errors were found."
        return report

    splits = split_records(report["valid_records"])
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in splits.items():
        target = output_dir / f"{name}.jsonl"
        with target.open("w", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        report["split_counts"][name] = len(rows)

    report["status"] = "passed"
    report["note"] = "Only validated, deduplicated records were exported."
    report.pop("valid_records", None)
    report_path = output_dir / "validation_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
