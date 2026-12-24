"""Conservative metadata/evidence checks for curated Sinhala source candidates.

This module checks completeness and consistency only. It cannot determine legal
rights, privacy compliance, provenance truth, or training eligibility.
"""
import json
from pathlib import Path
from urllib.parse import urlsplit

SUPPORTED_LICENSES = {
    "cc0": "CC0",
    "cc-by": "CC BY",
    "cc-by-sa": "CC BY-SA",
}
COMMERCIAL_USE = {
    "cc0": {"allowed_with_dataset_restrictions"},
    "cc-by": {"allowed_with_attribution"},
    "cc-by-sa": {"allowed_with_share_alike_and_attribution"},
}


def _https_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = urlsplit(value.strip())
        return (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
            and parsed.port in (None, 443)
        )
    except ValueError:
        return False


def verify_source_candidate(source):
    """Return auditable metadata findings; never grants rights or training approval."""
    if not isinstance(source, dict):
        return {
            "source_id": None,
            "status": "rejected",
            "checks_passed": False,
            "findings": ["candidate must be a JSON object"],
            "rights_verified": False,
            "privacy_review": False,
            "training_eligible": False,
            "human_approval_required": True,
        }

    findings = []
    source_id = source.get("source_id")
    for field in ("source_id", "title", "language", "modality", "license",
                  "commercial_use", "evidence_url", "url"):
        if not isinstance(source.get(field), str) or not source[field].strip():
            findings.append(f"{field} must be a non-empty string")

    if source.get("language") != "si-LK":
        findings.append("language must be si-LK")
    if not _https_url(source.get("url")):
        findings.append("source URL must be a credential-free HTTPS URL on port 443")
    if not _https_url(source.get("evidence_url")):
        findings.append("evidence URL must be a credential-free HTTPS URL on port 443")

    availability = source.get("availability_status")
    if availability == "corpus_files_removed_from_public_access":
        findings.append("source corpus files are not currently available for ingestion")

    license_id = source.get("license")
    if license_id not in SUPPORTED_LICENSES:
        findings.append("licence is mixed, restricted, or not in the verifier's supported canonical set")
    elif source.get("commercial_use") not in COMMERCIAL_USE[license_id]:
        findings.append("commercial-use declaration does not match the canonical licence profile")

    restrictions = source.get("restrictions")
    if not isinstance(restrictions, list) or not restrictions or not all(
        isinstance(item, str) and item.strip() for item in restrictions
    ):
        findings.append("restrictions must be a non-empty list of explanatory strings")

    return {
        "source_id": source_id,
        "availability_status": availability,
        "status": ("unavailable_not_eligible_for_review" if availability == "corpus_files_removed_from_public_access"
                  else "candidate_requires_human_approval" if not findings else "needs_metadata_repair"),
        "checks_passed": not findings,
        "findings": findings,
        "licence_label": SUPPORTED_LICENSES.get(license_id),
        "evidence_url_syntax_valid": _https_url(source.get("evidence_url")),
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
        "human_approval_required": True,
        "legal_determination_made": False,
        "notice": "Metadata checks do not verify the truth or legal sufficiency of evidence. A qualified human must review source terms, provenance, privacy and intended use.",
    }


def verify_source_catalog(candidates):
    if not isinstance(candidates, list):
        raise ValueError("candidates must be a list")
    results = [verify_source_candidate(item) for item in candidates]
    return {
        "status": "completed",
        "candidate_count": len(results),
        "metadata_checks_passed": sum(item["checks_passed"] for item in results),
        "human_approval_count": len(results),
        "results": results,
        "rights_verified": False,
        "training_eligible": False,
        "notice": "No source is legally cleared, privacy-approved, downloaded, or admitted to training by this verifier.",
    }


def verify_catalog_file(input_path, output_path=None):
    payload = json.loads(Path(input_path).read_text(encoding="utf-8"))
    candidates = payload.get("candidates") if isinstance(payload, dict) else None
    result = verify_source_catalog(candidates)
    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result["output_path"] = str(path)
    return result
