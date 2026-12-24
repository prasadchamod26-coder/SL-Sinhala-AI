"""Human-review checklist and completeness validator for the Sinhala Wikipedia dump.

This module never downloads content, determines legal rights, or approves training.
"""
import json
import re
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

from app.source_discovery import SOURCE_CATALOG

WIKIMEDIA_SOURCE_ID = "wikimedia-sinhala-wikipedia-current-dump"
REVIEW_ITEMS = (
    "Confirm the exact dump date, file name, and SHA-256 checksum.",
    "Review the applicable CC BY-SA version for each page/revision.",
    "Check page history, imported content, and page-level notices.",
    "Record title, page ID, revision ID, timestamp, and source URL.",
    "Review text for personal information, sensitive data, and privacy risks.",
    "Exclude talk pages, user pages, non-main namespaces, and non-text media.",
    "Review whether the intended model and commercial product meet attribution and share-alike obligations.",
    "Record the attribution method and a durable source/provenance record.",
    "Obtain qualified legal review where licence obligations are unclear.",
)


def build_wikimedia_review_template():
    """Return an unapproved, blank human-review worksheet."""
    source = next((item for item in SOURCE_CATALOG
                   if item.get("source_id") == WIKIMEDIA_SOURCE_ID), None)
    if source is None:
        raise ValueError("Wikimedia source candidate is not in the curated catalog")
    return {
        "schema_version": 1,
        "source_id": WIKIMEDIA_SOURCE_ID,
        "title": source["title"],
        "source_url": source["url"],
        "evidence_url": source["evidence_url"],
        "license": source["license"],
        "license_version": source.get("license_version"),
        "review_status": "awaiting_human_review",
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
        "approval_required": True,
        "human_reviewer": None,
        "reviewer_role": None,
        "reviewed_at": None,
        "dump_date": None,
        "dump_filename": None,
        "sha256": None,
        "review_items": [
            {"item": item, "completed": False, "evidence": None}
            for item in REVIEW_ITEMS
        ],
        "page_reviews": [],
        "decision": "not_reviewed",
        "decision_notes": None,
        "notice": (
            "Blank review worksheet only. No dump was downloaded or parsed. "
            "Completeness validation is not legal approval and never enables training."
        ),
    }


def _valid_https_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = urlsplit(value.strip())
        return (parsed.scheme == "https" and bool(parsed.hostname)
                and not parsed.username and not parsed.password
                and parsed.port in (None, 443))
    except ValueError:
        return False


def _valid_timezone_datetime(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except ValueError:
        return False


def validate_wikimedia_review(payload):
    """Check worksheet completeness while keeping rights/privacy/training unapproved."""
    errors = []
    if not isinstance(payload, dict):
        return {
            "status": "rejected", "errors": ["review must be a JSON object"],
            "review_complete": False, "rights_verified": False,
            "privacy_review": False, "training_eligible": False,
            "independent_approval_required": True,
        }

    if payload.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    source = next((item for item in SOURCE_CATALOG if item.get("source_id") == WIKIMEDIA_SOURCE_ID), None)
    if source is None or payload.get("source_id") != WIKIMEDIA_SOURCE_ID:
        errors.append("source_id must identify the curated Sinhala Wikipedia dump")
    if source is not None:
        catalog_fields = {
            "title": "title",
            "source_url": "url",
            "evidence_url": "evidence_url",
            "license": "license",
        }
        for review_field, catalog_field in catalog_fields.items():
            if payload.get(review_field) != source.get(catalog_field):
                errors.append(f"{review_field} must match the curated source catalog")
    if not isinstance(payload.get("human_reviewer"), str) or not payload["human_reviewer"].strip():
        errors.append("human_reviewer must identify the reviewer")
    if not isinstance(payload.get("reviewer_role"), str) or not payload["reviewer_role"].strip():
        errors.append("reviewer_role must describe the reviewer's authority or role")
    if not _valid_timezone_datetime(payload.get("reviewed_at")):
        errors.append("reviewed_at must be an ISO-8601 timestamp with timezone")
    try:
        date.fromisoformat(payload.get("dump_date", ""))
    except (TypeError, ValueError):
        errors.append("dump_date must be an ISO date (YYYY-MM-DD)")
    filename = payload.get("dump_filename")
    if (not isinstance(filename, str) or not filename.strip()
            or Path(filename).name != filename or "/" in filename or "\\" in filename):
        errors.append("dump_filename must be a plain file name without path components")
    if not isinstance(payload.get("sha256"), str) or not re.fullmatch(r"[0-9a-fA-F]{64}", payload["sha256"]):
        errors.append("sha256 must contain exactly 64 hexadecimal characters")

    items = payload.get("review_items")
    if not isinstance(items, list):
        errors.append("review_items must be a list")
    else:
        by_name = {}
        for entry in items:
            if isinstance(entry, dict) and isinstance(entry.get("item"), str):
                by_name[entry["item"]] = entry
        for required in REVIEW_ITEMS:
            item = by_name.get(required)
            if item is None:
                errors.append(f"missing review item: {required}")
            elif item.get("completed") is not True:
                errors.append(f"review item is not completed: {required}")
            elif not isinstance(item.get("evidence"), str) or not item["evidence"].strip():
                errors.append(f"review item needs evidence: {required}")

    pages = payload.get("page_reviews")
    if not isinstance(pages, list) or not pages:
        errors.append("page_reviews must contain at least one individually reviewed page/revision")
    else:
        seen = set()
        for index, page in enumerate(pages, 1):
            prefix = f"page_reviews[{index}]"
            if not isinstance(page, dict):
                errors.append(f"{prefix} must be an object")
                continue
            for field in ("title", "page_id", "revision_id", "revision_timestamp",
                          "license_version", "attribution_record"):
                if not isinstance(page.get(field), str) or not page[field].strip():
                    errors.append(f"{prefix}.{field} must be a non-empty string")
            if not _valid_https_url(page.get("source_url")):
                errors.append(f"{prefix}.source_url must be a credential-free HTTPS URL")
            if not _valid_timezone_datetime(page.get("revision_timestamp")):
                errors.append(f"{prefix}.revision_timestamp must be an ISO-8601 timestamp with timezone")
            page_id = page.get("page_id")
            revision_id = page.get("revision_id")
            if isinstance(page_id, str) and isinstance(revision_id, str):
                key = (page_id, revision_id)
                if key in seen:
                    errors.append(f"{prefix} duplicates a page/revision already listed")
                seen.add(key)
            if page.get("privacy_reviewed") is not True:
                errors.append(f"{prefix}.privacy_reviewed must be true")
            if isinstance(page.get("namespace"), bool) or page.get("namespace") != 0:
                errors.append(f"{prefix}.namespace must be 0 (main namespace)")
            if not isinstance(page.get("decision"), str) or page.get("decision") not in {"include", "exclude"}:
                errors.append(f"{prefix}.decision must be include or exclude")

    decision = payload.get("decision")
    if not isinstance(decision, str) or decision not in {"recommend_for_independent_review", "reject"}:
        errors.append("decision must be recommend_for_independent_review or reject")
    if decision == "recommend_for_independent_review" and (
        not isinstance(payload.get("decision_notes"), str) or not payload["decision_notes"].strip()
    ):
        errors.append("decision_notes are required for a recommendation")

    complete = not errors
    status = ("review_complete_pending_independent_approval" if complete and decision == "recommend_for_independent_review"
              else "rejected_by_reviewer" if complete else "incomplete_or_invalid")
    return {
        "status": status,
        "errors": errors,
        "review_complete": complete,
        "reviewer": payload.get("human_reviewer"),
        "decision": decision if complete else "not_accepted",
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
        "independent_approval_required": True,
        "legal_determination_made": False,
        "notice": (
            "This validator checks required fields and review evidence only. "
            "It does not verify the truth or legal sufficiency of evidence, grant rights, "
            "approve privacy compliance, or admit content to training. A separate authorized "
            "reviewer must independently approve any next step."
        ),
    }


def validate_wikimedia_review_file(input_path, output_path=None):
    payload = json.loads(Path(input_path).read_text(encoding="utf-8"))
    result = validate_wikimedia_review(payload)
    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result["output_path"] = str(path)
    return result


def write_wikimedia_review_template(output_path):
    """Write a new worksheet without overwriting an existing review."""
    path = Path(output_path)
    if path.exists() or path.is_symlink():
        return {"status": "blocked", "reason": "refusing to overwrite existing review file",
                "output_written": False}
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(build_wikimedia_review_template(), ensure_ascii=False, indent=2) + "\n"
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
    except FileExistsError:
        return {"status": "blocked", "reason": "review file already exists",
                "output_written": False}
    return {"status": "created", "output_path": str(path), "output_written": True,
            "training_eligible": False, "approval_required": True}
