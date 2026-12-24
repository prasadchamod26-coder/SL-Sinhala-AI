"""Deterministic, fail-closed licence and rights screening for the curated Sinhala source catalogue.

This is an evidence triage tool, not legal advice or rights approval. It never clears a
source for ingestion or training. Every candidate remains blocked pending source-specific
human/rightsholder review.
"""
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from app.source_discovery import SOURCE_CATALOG

NONCOMMERCIAL_MARKERS = ("non-commercial", "noncommercial", "cc-by-nc", "nc-sa")
MIXED_MARKERS = ("mixed", "component")
UNKNOWN_MARKERS = ("unknown", "not_declared", "not_verified", "not_found", "not_confirmed")
CONTRACT_MARKERS = ("restricted_agreement", "contract", "subscription")
ITEM_MARKERS = ("item_specific", "item_level", "per_item", "item-level")
DERIVED_MARKERS = ("derived", "re-upload", "reupload", "aggregate", "upstream", "third-party")
SHARE_ALIKE_MARKERS = ("share_alike", "share-alike", "cc-by-sa")


def _text(record):
    fields = ("license", "license_version", "commercial_use", "evidence_level",
              "availability_status", "notes")
    return " ".join(str(record.get(key, "")) for key in fields).lower()


def screen_source(record):
    """Return a conservative, explainable screening result for one catalogue record."""
    if not isinstance(record, dict) or not record.get("source_id") or not record.get("url"):
        raise ValueError("source record must include source_id and url")
    text = _text(record)
    licence = str(record.get("license", "")).lower()
    commercial = str(record.get("commercial_use", "")).lower()
    availability = str(record.get("availability_status", "")).lower()
    blockers = []
    if "removed_from_public_access" in availability:
        disposition = "unavailable"
        blockers.append("source_files_not_available")
    elif any(marker in text for marker in NONCOMMERCIAL_MARKERS):
        disposition = "reject_commercial_use_pending_separate_permission"
        blockers.append("noncommercial_or_nc_component")
    elif any(marker in commercial for marker in CONTRACT_MARKERS) or "restricted_agreement" in licence:
        disposition = "hold_contract_review"
        blockers.append("contract_or_subscription_terms_required")
    elif licence in ("mixed", "per_dataset") or any(marker in commercial for marker in MIXED_MARKERS):
        disposition = "hold_component_level_review"
        blockers.append("component_licences_and_upstream_rights_unresolved")
    elif (licence in ("unknown", "unknown_not_declared", "not_declared",
                      "not_declared_on_inspected_page", "not_verified_on_inspected_model_page")
          or any(marker in commercial for marker in UNKNOWN_MARKERS)):
        disposition = "hold_rights_holder_clarification"
        blockers.append("licence_or_commercial_permission_not_established")
    elif any(marker in commercial for marker in ITEM_MARKERS) or any(marker in licence for marker in ITEM_MARKERS):
        disposition = "hold_item_level_review"
        blockers.append("item_level_rights_and_access_terms_required")
    else:
        disposition = "hold_source_authority_and_scope_review"
        blockers.append("publisher_authority_and_full_licence_scope_not_proven")

    if any(marker in text for marker in DERIVED_MARKERS):
        blockers.append("upstream_or_derivative_provenance_check")
    if any(marker in text for marker in SHARE_ALIKE_MARKERS):
        blockers.append("share_alike_obligations_need_review")
    if any(term in text for term in ("speaker", "voice", "audio", "conversation", "personal data", "privacy")):
        blockers.append("privacy_or_personal_data_review_separate")
    if any(term in text for term in ("attribution", "credit")):
        blockers.append("attribution_obligations_must_be_recorded")
    if not record.get("evidence_url"):
        blockers.append("primary_evidence_url_missing")

    return {
        "source_id": record["source_id"],
        "title": str(record.get("title", "")),
        "source_url": record["url"],
        "evidence_url": record.get("evidence_url", ""),
        "declared_license": record.get("license", "not_recorded"),
        "license_version": record.get("license_version", "not_recorded"),
        "commercial_use_claim": record.get("commercial_use", "not_recorded"),
        "evidence_level": record.get("evidence_level", "not_recorded"),
        "disposition": disposition,
        "blockers": sorted(set(blockers)),
        "rights_verified": False,
        "training_eligible": False,
        "download_authorized": False,
        "human_rightsholder_review_required": True,
    }


def build_licence_screening_report(catalog=None):
    """Screen the complete catalogue and summarise conservative dispositions."""
    records = SOURCE_CATALOG if catalog is None else catalog
    if not isinstance(records, (list, tuple)) or not records:
        raise ValueError("catalogue must be a non-empty list")
    results = [screen_source(item) for item in records]
    ids = [item["source_id"] for item in results]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate source_id in catalogue")
    counts = {}
    for item in results:
        counts[item["disposition"]] = counts.get(item["disposition"], 0) + 1
    return {
        "schema_version": 1,
        "status": "completed",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "screening_method": "deterministic_fail_closed_rules_v1",
        "catalogue_count": len(results),
        "screened_count": len(results),
        "disposition_counts": counts,
        "rights_verified_count": 0,
        "training_eligible_count": 0,
        "download_authorized_count": 0,
        "all_sources_blocked_pending_human_review": True,
        "results": results,
        "notice": (
            "Automated screening classifies public licence claims and known blockers only. "
            "It does not authenticate copyright ownership, legal authority, consent, privacy "
            "compliance or commercial AI-training permission. No source is cleared."
        ),
    }


def write_licence_screening_report(path, catalog=None):
    """Atomically write a screening report without following symlinks."""
    target = Path(path)
    if target.is_symlink():
        raise ValueError("refusing symlink report path")
    target.parent.mkdir(parents=True, exist_ok=True)
    report = build_licence_screening_report(catalog)
    fd, temporary = tempfile.mkstemp(prefix=".licence-screen-", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return report
