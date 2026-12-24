"""Autonomous, fail-closed planner for Sinhala data research and learning.

This module plans the next safe actions from the curated source catalogue.
It does not crawl, contact owners, download data, grant rights, or start training.
"""
from app.source_discovery import SOURCE_CATALOG
from app.source_verification import verify_source_candidate


def build_sinhala_learning_plan(catalog=None):
    """Build a deterministic work queue; every source remains unapproved."""
    candidates = list(SOURCE_CATALOG if catalog is None else catalog)
    queue = []
    for source in candidates:
        check = verify_source_candidate(source)
        source_id = source.get("source_id", "unknown")
        findings = list(check.get("findings", []))
        if check.get("status") == "unavailable_not_eligible_for_review":
            next_action = "wait_for_source_availability"
            priority = "deferred"
        elif not check.get("checks_passed"):
            next_action = "resolve_metadata_or_licence_findings"
            priority = "high" if source.get("priority", "").startswith("high") else "normal"
        else:
            next_action = "prepare_rights_and_privacy_review"
            priority = "high" if source.get("priority", "").startswith("high") else "normal"
        queue.append({
            "source_id": source_id,
            "title": source.get("title", ""),
            "source_url": source.get("url", ""),
            "evidence_url": source.get("evidence_url", ""),
            "language": source.get("language", "unknown"),
            "modality": source.get("modality", "unknown"),
            "declared_license": source.get("license", "unknown"),
            "priority": priority,
            "metadata_check_status": check.get("status", "invalid"),
            "findings": findings,
            "next_action": next_action,
            "required_steps": [
                "identify_and_verify_rightsholder",
                "obtain_written_commercial_training_permission_or_confirm_applicable_open_terms",
                "review_source_provenance_and_third_party_rights",
                "complete_privacy_and_personal_data_review",
                "obtain_independent_human_approval",
                "only_then_prepare_a_human_reviewed_research_extract",
            ],
            "rights_verified": False,
            "privacy_review": False,
            "training_eligible": False,
            "external_contact_sent": False,
            "download_authorized": False,
        })
    priority_order = {"high": 0, "normal": 1, "deferred": 2}
    queue.sort(key=lambda item: (priority_order.get(item["priority"], 3), item["source_id"]))
    return {
        "status": "completed",
        "planner": "deterministic_autonomous_research_queue_v1",
        "candidate_count": len(queue),
        "high_priority_count": sum(item["priority"] == "high" for item in queue),
        "human_approval_required_for_external_actions": True,
        "automatic_download_enabled": False,
        "automatic_training_enabled": False,
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
        "queue": queue,
        "next_safe_actions": [
            "review_high_priority_source_owners_and_public_contact_routes",
            "prepare_permission_request_drafts_for_human_approval",
            "record_replies_and_attach_source_specific_evidence",
            "complete_independent_privacy_and_legal_review",
        ],
        "notice": (
            "This is an autonomous planning queue, not autonomous web discovery or legal approval. "
            "No messages were sent and no data was downloaded. External contact, agreements, "
            "payments, downloads and training remain human-gated."
        ),
    }
