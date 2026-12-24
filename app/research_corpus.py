"""Human-reviewed bridge from research extracts to the validated training corpus."""
import hashlib
import json
from collections import Counter
from pathlib import Path

from app.dataset import ALLOWED_LICENSES, record_errors


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_import_manifest(output_path, manifest_path=None):
    """Verify an imported JSONL file against its non-content audit manifest."""
    output_path = Path(output_path)
    manifest_path = Path(manifest_path) if manifest_path else output_path.with_suffix(
        output_path.suffix + ".manifest.json"
    )
    if output_path.is_symlink() or manifest_path.is_symlink():
        return {"status": "invalid", "reason": "symlink paths are not accepted"}
    if not output_path.is_file() or not manifest_path.is_file():
        return {"status": "invalid", "reason": "import output or audit manifest is missing"}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"status": "invalid", "reason": "audit manifest is unreadable"}
    if not isinstance(manifest, dict) or manifest.get("format_version") != 1:
        return {"status": "invalid", "reason": "unsupported audit manifest format"}
    if manifest.get("output_sha256") != _sha256(output_path):
        return {"status": "invalid", "reason": "import output SHA-256 mismatch"}
    if manifest.get("record_count") != sum(
        1 for line in output_path.read_text(encoding="utf-8").splitlines() if line.strip()
    ):
        return {"status": "invalid", "reason": "import output record count mismatch"}
    return {"status": "passed", "record_count": manifest["record_count"]}


def import_reviewed_research(input_path, output_path, manifest_path=None):
    """Import only individually human-approved records; never fetch or infer permissions.

    A sidecar manifest records hashes, source IDs, and licence counts without storing
    corpus text. Both outputs are exclusive-created and rolled back together on failure.
    """
    input_path, output_path = Path(input_path), Path(output_path)
    manifest_path = Path(manifest_path) if manifest_path else output_path.with_suffix(
        output_path.suffix + ".manifest.json"
    )
    if input_path.is_symlink() or not input_path.is_file():
        return {"status": "blocked", "reason": "input must be an existing regular file, not a symlink", "imported": 0}
    if output_path.resolve() == input_path.resolve() or manifest_path.resolve() in (
        input_path.resolve(), output_path.resolve()
    ):
        return {"status": "blocked", "reason": "input, output and manifest paths must be distinct",
                "imported": 0, "output_written": False}
    existing = [str(path) for path in (output_path, manifest_path) if path.exists() or path.is_symlink()]
    if existing:
        return {"status": "blocked", "reason": "destination exists; refusing to overwrite",
                "imported": 0, "output_written": False, "existing_outputs": existing}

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
                "id": item.get("source_id"), "text": item.get("text"),
                "source": item.get("url"), "license": license_id,
                "language": item.get("language"), "quality_score": item.get("quality_score"),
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
        return {"status": "rejected", "errors": errors, "imported": 0, "output_written": False}
    if not rows:
        return {"status": "blocked", "reason": "no reviewed research records found",
                "imported": 0, "output_written": False}

    output_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    output_created = manifest_created = False
    try:
        with output_path.open("x", encoding="utf-8", newline="\n") as stream:
            output_created = True
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        manifest = {
            "format_version": 1,
            "record_count": len(rows),
            "source_ids": [row["id"] for row in rows],
            "license_counts": dict(sorted(Counter(row["license"] for row in rows).items())),
            "input_sha256": _sha256(input_path),
            "output_sha256": _sha256(output_path),
            "contains_corpus_text": False,
            "notice": "Audit metadata only; this manifest does not itself grant rights or privacy approval.",
        }
        with manifest_path.open("x", encoding="utf-8", newline="\n") as stream:
            manifest_created = True
            stream.write(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    except FileExistsError:
        if output_created:
            output_path.unlink(missing_ok=True)
        if manifest_created:
            manifest_path.unlink(missing_ok=True)
        return {"status": "blocked", "reason": "destination appeared during import; created files rolled back",
                "imported": 0, "output_written": False}
    except Exception:
        if output_created:
            output_path.unlink(missing_ok=True)
        if manifest_created:
            manifest_path.unlink(missing_ok=True)
        raise
    return {
        "status": "passed", "imported": len(rows), "output_path": str(output_path),
        "manifest_path": str(manifest_path), "output_written": True,
        "manifest_verified": verify_import_manifest(output_path, manifest_path)["status"] == "passed",
        "notice": "Import completed. Corpus validation and train/validation/test preparation are still required.",
    }
