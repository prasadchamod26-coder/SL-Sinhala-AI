"""Human-review checklist generator for the Sinhala Wikipedia dump.

This module creates a blank review worksheet only. It does not fetch, parse,
approve, or admit Wikimedia content to the training corpus.
"""
import json
from pathlib import Path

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
            "Do not set training_eligible true until rights, privacy, content, "
            "and intended-use reviews are completed by an authorized human."
        ),
    }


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
