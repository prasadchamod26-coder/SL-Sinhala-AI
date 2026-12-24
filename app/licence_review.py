"""Structured human licence/rights review; never grants legal or training approval."""
from datetime import datetime
from urllib.parse import urlsplit

from app.source_discovery import SOURCE_CATALOG
from app.safe_output import write_json_new

REVIEW_DIMENSIONS = (
    "licence_identity_and_version",
    "copyright_and_database_rights",
    "commercial_use",
    "adaptation_and_derivatives",
    "attribution_and_notice",
    "share_alike_or_copyleft",
    "redistribution_and_access",
    "text_and_data_mining_or_model_training",
    "third_party_and_imported_material",
    "source_provenance_and_scope",
)
ALLOWED_DECISIONS = {"recommend_for_independent_approval", "reject", "hold_for_clarification"}


def _https(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = urlsplit(value.strip())
        return parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not parsed.password and parsed.port in (None, 443)
    except ValueError:
        return False


def _aware(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except ValueError:
        return False


def build_licence_review_template(source_id):
    source = next((item for item in SOURCE_CATALOG if item.get("source_id") == source_id), None)
    if source is None:
        raise ValueError("source_id is not in the curated source catalog")
    return {
        "schema_version": 1,
        "source_id": source_id,
        "source_title": source["title"],
        "source_url": source["url"],
        "catalogue_licence": source.get("license"),
        "catalogue_licence_version": source.get("license_version"),
        "catalogue_evidence_url": source.get("evidence_url"),
        "catalogue_evidence_checked_at": source.get("evidence_checked_at"),
        "catalogue_evidence_level": source.get("evidence_level"),
        "intended_use": "commercial_model_training_and_related_products",
        "reviewer": None,
        "reviewer_role": None,
        "reviewed_at": None,
        "dimensions": [
            {"dimension": key, "finding": None, "evidence_url": None, "reviewed": False}
            for key in REVIEW_DIMENSIONS
        ],
        "decision": "not_reviewed",
        "decision_notes": None,
        "review_complete": False,
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
        "independent_legal_or_rights_approval_required": True,
        "notice": "Worksheet only. Completeness is not a legal opinion, rights verification, privacy approval, or permission to train.",
    }


def validate_licence_review(payload):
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
    source = next((item for item in SOURCE_CATALOG if item.get("source_id") == payload.get("source_id")), None)
    if source is None:
        errors.append("source_id must match a curated catalogue entry")
    else:
        expected = {
            "source_title": source.get("title"),
            "source_url": source.get("url"),
            "catalogue_licence": source.get("license"),
            "catalogue_licence_version": source.get("license_version"),
            "catalogue_evidence_url": source.get("evidence_url"),
            "catalogue_evidence_checked_at": source.get("evidence_checked_at"),
            "catalogue_evidence_level": source.get("evidence_level"),
        }
        for field, value in expected.items():
            if payload.get(field) != value:
                errors.append(f"{field} must match the source catalogue")
    for field in ("reviewer", "reviewer_role", "decision_notes"):
        if not isinstance(payload.get(field), str) or not payload[field].strip():
            errors.append(f"{field} must be a non-empty string")
    if not _aware(payload.get("reviewed_at")):
        errors.append("reviewed_at must include a timezone")
    if payload.get("intended_use") != "commercial_model_training_and_related_products":
        errors.append("intended_use must state the reviewed intended use")
    if payload.get("decision") not in ALLOWED_DECISIONS:
        errors.append("decision must be a permitted review recommendation")
    rows = payload.get("dimensions")
    if not isinstance(rows, list):
        errors.append("dimensions must be a list")
        rows = []
    indexed = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("dimension") not in REVIEW_DIMENSIONS:
            errors.append("each dimension must use a known review dimension")
            continue
        key = row["dimension"]
        if key in indexed:
            errors.append(f"duplicate review dimension: {key}")
        indexed[key] = row
        if row.get("reviewed") is not True:
            errors.append(f"{key} has not been reviewed")
        if not isinstance(row.get("finding"), str) or not row["finding"].strip():
            errors.append(f"{key} needs a written finding")
        if not _https(row.get("evidence_url")):
            errors.append(f"{key} needs a credential-free HTTPS evidence URL")
    for key in REVIEW_DIMENSIONS:
        if key not in indexed:
            errors.append(f"missing review dimension: {key}")
    if payload.get("rights_verified") is True or payload.get("privacy_review") is True or payload.get("training_eligible") is True:
        errors.append("review input cannot self-grant rights, privacy, or training approval")
    complete = not errors
    decision = payload.get("decision")
    status = ("review_complete_pending_independent_approval" if complete and decision == "recommend_for_independent_approval"
              else "review_complete_rejected" if complete and decision == "reject"
              else "review_complete_on_hold" if complete and decision == "hold_for_clarification"
              else "incomplete_or_invalid")
    return {
        "status": status,
        "errors": errors,
        "review_complete": complete,
        "source_id": payload.get("source_id"),
        "decision": decision if complete else "not_accepted",
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
        "independent_approval_required": True,
        "legal_determination_made": False,
        "notice": "This validator checks worksheet completeness only. An authorized independent reviewer must determine rights and privacy; training remains blocked.",
    }


def write_licence_review_template(source_id, output_path):
    return write_json_new(output_path, build_licence_review_template(source_id))
