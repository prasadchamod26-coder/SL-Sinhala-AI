"""Automated privacy and legal-risk triage for Sinhala data sources.

This is a metadata-only screening and review-packet generator, not legal advice,
a lawful-basis determination, consent verification, or approval. It never clears
a source for collection, download, processing, or training.
"""
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from app.source_discovery import SOURCE_CATALOG

RISK_RULES = {
    "personal_identifiers": ("personal data", "phone number", "email address", "national id",
                             "nic", "address", "identifier", "user id", "speaker id"),
    "sensitive_or_high_impact": ("health", "medical", "religion", "ethnicity", "political",
                                 "criminal", "financial", "biometric", "voiceprint"),
    "speech_and_voice": ("audio", "speech", "voice", "speaker", "asr", "tts"),
    "conversations_and_user_content": ("conversation", "chat", "facebook", "social media",
                                        "user-generated", "forum", "comment"),
    "children_or_vulnerable_people": ("child", "children", "minor", "student", "patient",
                                       "refugee", "victim"),
    "location_and_tracking": ("gps", "location", "geolocation", "tracking", "coordinates"),
    "public_official_or_political_context": ("parliament", "hansard", "political", "election",
                                               "government", "court", "gazette"),
    "third_party_or_derived_content": ("upstream", "third-party", "re-upload", "reupload",
                                        "derived", "aggregate", "news", "publisher"),
    "access_or_contract_restrictions": ("restricted", "subscription", "contract", "gated",
                                         "acceptance of access conditions", "written authorization"),
}

REVIEW_QUESTIONS = [
    "Identify the data controller, processor, publisher and actual rights holder for this exact dataset and version.",
    "Document the applicable Sri Lankan privacy law and any other jurisdictional laws; obtain qualified legal review where needed.",
    "Identify every personal-data field and data-subject group, including children or vulnerable people.",
    "Record the specific lawful basis for each processing purpose; do not infer consent from public availability.",
    "For audio/voice, verify collection notice, consent scope, speaker rights and explicit prohibition of identity inference or voice cloning where applicable.",
    "Assess sensitive data, political opinions, health information, identifiers, location data and re-identification risks.",
    "Check upstream publishers, third-party content, platform terms, dataset-card terms and item-level notices.",
    "Define purpose limitation, minimisation, redaction/pseudonymisation, access control, retention and deletion procedures.",
    "Assess cross-border transfers, subprocessors, security controls, incident response and data-subject request handling.",
    "Document whether model training, commercial use, model release and output redistribution are each separately covered.",
    "Record evidence references, reviewer identity/qualification, review date, scope, limitations and unresolved risks.",
]

def _load_registry(path):
    if path is None:
        return []
    target = Path(path)
    if target.is_symlink():
        raise ValueError("refusing symlink source registry")
    if not target.is_file():
        return []
    rows = []
    for number, line in enumerate(target.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("registry row %d must be an object" % number)
        rows.append(row)
    return rows

def assess_source_privacy(record):
    """Classify metadata signals conservatively; unknown evidence remains a blocker."""
    if not isinstance(record, dict) or not record.get("source_id") or not record.get("url"):
        raise ValueError("source record must include source_id and url")
    text_parts = []
    for key in ("title", "modality", "language", "notes", "commercial_use",
                "availability_status", "evidence_level"):
        value = record.get(key, "")
        text_parts.append(str(value))
    # Include nested public metadata and provenance fields without fetching content.
    for key in ("public_metadata", "provenance", "metadata", "dataset_card_metadata"):
        value = record.get(key, {})
        if isinstance(value, dict):
            text_parts.extend(str(item) for item in value.values())
        elif isinstance(value, (list, tuple)):
            text_parts.extend(str(item) for item in value)
    for key in ("restrictions", "tags", "fields", "columns", "data_fields"):
        value = record.get(key, [])
        if isinstance(value, (list, tuple)):
            text_parts.extend(str(item) for item in value)
        elif isinstance(value, str):
            text_parts.append(value)
    searchable = " ".join(text_parts).lower()
    signals = sorted(name for name, markers in RISK_RULES.items()
                     if any(marker in searchable for marker in markers))
    missing = []
    if not record.get("privacy_notice") and not record.get("privacy_policy_url"):
        missing.append("privacy_notice_or_policy_not_verified")
    if not record.get("lawful_basis_evidence"):
        missing.append("lawful_basis_not_documented")
    if not record.get("consent_evidence") and any(
        signal in signals for signal in ("speech_and_voice", "conversations_and_user_content")
    ):
        missing.append("consent_or_other_lawful_basis_for_source_content_not_verified")
    if not record.get("retention_policy"):
        missing.append("retention_and_deletion_policy_not_documented")
    if not record.get("data_controller"):
        missing.append("data_controller_identity_not_verified")
    if not record.get("security_controls"):
        missing.append("security_controls_not_documented")
    if not record.get("cross_border_assessment"):
        missing.append("cross_border_transfer_assessment_not_documented")

    high = {
        "sensitive_or_high_impact", "speech_and_voice",
        "children_or_vulnerable_people", "location_and_tracking",
        "conversations_and_user_content",
    }
    if high.intersection(signals):
        risk = "high"
    elif signals:
        risk = "elevated"
    else:
        risk = "unknown"
        missing.append("source_content_and_field_inventory_not_verified")
    return {
        "source_id": record["source_id"],
        "title": str(record.get("title", "")),
        "source_url": record["url"],
        "privacy_risk": risk,
        "risk_signals": signals,
        "missing_evidence": sorted(set(missing)),
        "required_human_reviews": [
            "privacy_and_data_protection_review",
            "data_controller_and_lawful_basis_review",
            "copyright_and_third_party_content_review",
            "security_and_retention_review",
        ],
        "recommended_controls": [
            "Do not collect or download until source-specific approval is recorded.",
            "Minimise fields; exclude direct identifiers unless strictly necessary and separately approved.",
            "Redact or pseudonymise personal data before any permitted model-development use.",
            "Keep audio/voice, sensitive data, children and political-context records blocked pending specialist review.",
            "Keep provenance, access restrictions, retention and deletion evidence with every record.",
        ],
        "privacy_review_complete": False,
        "legal_approval": False,
        "lawful_basis_verified": False,
        "collection_authorized": False,
        "training_eligible": False,
        "human_review_required": True,
    }

def build_privacy_legal_report(catalog=None, registry_path=None):
    records = list(SOURCE_CATALOG if catalog is None else catalog)
    records.extend(_load_registry(registry_path))
    if not records:
        raise ValueError("at least one source record is required")
    seen = set()
    results = []
    for record in records:
        assessed = assess_source_privacy(record)
        key = assessed["source_id"]
        if key in seen:
            # A reused ID pointing at a different URL is a catalogue integrity error.
            prior = next(item for item in results if item["source_id"] == key)
            if prior["source_url"] != assessed["source_url"]:
                raise ValueError("duplicate source_id maps to different source URLs")
            # Merge duplicate catalogue/registry evidence conservatively by keeping
            # the richer signal set and all missing evidence.
            prior["risk_signals"] = sorted(set(prior["risk_signals"] + assessed["risk_signals"]))
            prior["missing_evidence"] = sorted(set(prior["missing_evidence"] + assessed["missing_evidence"]))
            if "high" in (prior["privacy_risk"], assessed["privacy_risk"]):
                prior["privacy_risk"] = "high"
            elif "elevated" in (prior["privacy_risk"], assessed["privacy_risk"]):
                prior["privacy_risk"] = "elevated"
        else:
            seen.add(key)
            results.append(assessed)
    counts = {}
    for item in results:
        counts[item["privacy_risk"]] = counts.get(item["privacy_risk"], 0) + 1
    return {
        "schema_version": 1,
        "status": "completed",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "method": "metadata_only_conservative_privacy_legal_triage_v1",
        "source_count": len(results),
        "risk_counts": counts,
        "privacy_review_complete_count": 0,
        "legal_approval_count": 0,
        "lawful_basis_verified_count": 0,
        "collection_authorized_count": 0,
        "training_eligible_count": 0,
        "all_sources_blocked_pending_human_review": True,
        "review_questions": REVIEW_QUESTIONS,
        "results": results,
        "notice": (
            "This automated report identifies metadata risk signals and missing evidence only. "
            "It does not determine legal compliance, establish a lawful basis, verify consent, "
            "authenticate a reviewer, or approve collection, processing, commercial use or training."
        ),
    }

def write_privacy_legal_report(path, catalog=None, registry_path=None):
    target = Path(path)
    if target.is_symlink():
        raise ValueError("refusing symlink report path")
    target.parent.mkdir(parents=True, exist_ok=True)
    report = build_privacy_legal_report(catalog, registry_path)
    fd, temporary = tempfile.mkstemp(prefix=".privacy-legal-", dir=str(target.parent))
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
