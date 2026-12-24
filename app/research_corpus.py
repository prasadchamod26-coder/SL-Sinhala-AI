"""Human-reviewed bridge from research extracts to the validated training corpus."""
import json
from pathlib import Path

from app.dataset import ALLOWED_LICENSES, record_errors


def import_reviewed_research(input_path, output_path):
    """Convert only explicitly human-approved research records into corpus JSONL.

    Every record must be individually marked as content-reviewed and approved.
    This function never fetches the web or infers a licence, quality score, or consent.
    Existing destination files are never overwritten.
    """
    input_path, output_path = Path(input_path), Path(output_path)
    if not input_path.is_file():
        return {"status": "blocked", "reason": "research records file does not exist", "imported": 0}
    if output_path.exists():
        return {"status": "blocked", "reason": "output file already exists; refusing to overwrite",
                "imported": 0, "output_written": False}
    if input_path.resolve() == output_path.resolve():
        return {"status": "blocked", "reason": "input and output paths must be different", "imported": 0,
                "output_written": False}
    rows, errors, seen = [], [], set()
    for line_number, line in enumerate(input_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
            if not isinstance(item, dict):
                raise ValueError("record must be a JSON object")
            if item.get("review_status") != "approved_for_corpus":
                raise ValueError("review_status must be approved_for_corpus")
            if item.get("content_review") is not True:
                raise ValueError("content_review must be explicitly true")
            license_id = item.get("license")
            if license_id not in ALLOWED_LICENSES:
                raise ValueError("license must use an approved canonical identifier")
            corpus_row = {
                "id": item.get("source_id"),
                "text": item.get("text"),
                "source": item.get("url"),
                "license": license_id,
                "language": item.get("language"),
                "quality_score": item.get("quality_score"),
                "privacy_review": item.get("privacy_review"),
                "rights_verified": item.get("rights_verified"),
                "rights_evidence": item.get("rights_evidence"),
                "privacy_notes": item.get("privacy_notes"),
            }
            row_errors = record_errors(corpus_row, line_number)
            if row_errors:
                raise ValueError("; ".join(row_errors))
            if corpus_row["id"] in seen:
                raise ValueError("duplicate source_id in reviewed research records")
            seen.add(corpus_row["id"])
            rows.append(corpus_row)
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            errors.append({"line": line_number, "reason": str(exc)})
    if errors:
        return {"status": "rejected", "errors": errors, "imported": 0,
                "output_written": False}
    if not rows:
        return {"status": "blocked", "reason": "no reviewed research records found",
                "imported": 0, "output_written": False}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with output_path.open("x", encoding="utf-8", newline="\n") as stream:
            created = True
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    except FileExistsError:
        return {"status": "blocked", "reason": "output file already exists; refusing to overwrite",
                "imported": 0, "output_written": False}
    except Exception:
        if created:
            output_path.unlink(missing_ok=True)
        raise
    return {"status": "passed", "imported": len(rows), "output_path": str(output_path),
            "output_written": True,
            "notice": "Imported records still require corpus validation and train/validation/test preparation."}
