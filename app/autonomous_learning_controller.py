"""Autonomous controller for the 12-stage Sinhala learning pipeline.

The controller repeatedly discovers, evaluates, retries incomplete metadata, and
records source dispositions. It fails closed: public metadata never grants rights,
and no download, external contact, or model training occurs without authorization.
"""
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from app.autonomous_sinhala_learning import run_autonomous_learning_cycle
from app.automated_licence_screening import screen_source
from app.automated_privacy_legal_review import assess_source_privacy

STAGE_WEIGHTS = {
    "1_source_discovery": 5,
    "2_rights_screening": 10,
    "3_privacy_legal_review": 10,
    "4_authorized_acquisition": 15,
    "5_import": 8,
    "6_cleaning_normalization": 8,
    "7_quality_validation": 10,
    "8_deduplication": 6,
    "9_train_validation_test_split": 6,
    "10_safe_export": 8,
    "11_final_audit": 7,
    "12_training_ready_corpus": 7,
}


def _read_registry(path):
    target = Path(path)
    if target.is_symlink():
        raise ValueError("refusing symlink source registry")
    if not target.exists():
        return []
    if not target.is_file():
        raise ValueError("source registry must be a regular file")
    rows = []
    for number, line in enumerate(target.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or not isinstance(row.get("url"), str):
            raise ValueError("invalid source registry row %d" % number)
        rows.append(row)
    return rows


def _atomic_jsonl(path, rows):
    target = Path(path)
    if target.is_symlink():
        raise ValueError("refusing symlink source registry")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".sinhala-decisions-", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _atomic_json(path, payload):
    target = Path(path)
    if target.is_symlink():
        raise ValueError("refusing symlink controller report")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".sinhala-controller-", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def decide_source(record):
    """Choose retry, abandon, or human-evidence hold using conservative rules."""
    metadata = record.get("public_metadata")
    if not isinstance(metadata, dict) or metadata.get("metadata_error"):
        return {
            "decision": "retry",
            "reason": "public_metadata_missing_or_fetch_failed",
            "next_action": "retry_metadata_lookup_on_next_cycle",
        }
    if metadata.get("archived") is True or metadata.get("private") is True:
        return {
            "decision": "abandon",
            "reason": "source_archived_or_private",
            "next_action": "search_for_an_alternative_source",
        }
    if metadata.get("gated") is True:
        return {
            "decision": "hold_for_permission",
            "reason": "dataset_access_is_gated",
            "next_action": "identify_rightsholder_and_prepare_permission_request",
        }

    rights = screen_source({
        "source_id": record.get("source_id") or record.get("url"),
        "title": record.get("title", ""),
        "url": record["url"],
        "license": metadata.get("license") or metadata.get("license_spdx") or "not_recorded",
        "license_version": metadata.get("license_version", "not_recorded"),
        "commercial_use": metadata.get("commercial_use", "not_recorded"),
        "evidence_level": metadata.get("evidence_level", "metadata_only"),
        "evidence_url": metadata.get("evidence_url", ""),
        "notes": record.get("snippet", ""),
    })
    privacy = assess_source_privacy({
        **record,
        "source_id": record.get("source_id") or record.get("url"),
        "public_metadata": metadata,
    })
    return {
        "decision": "hold_for_human_evidence" if (
            rights.get("disposition") != "eligible_for_further_review"
            or privacy.get("privacy_risk") in ("high", "elevated", "unknown")
            or privacy.get("missing_evidence")
        ) else "candidate_for_authorization",
        "reason": "rights_and_privacy_evidence_not_fully_verified",
        "rights_disposition": rights.get("disposition"),
        "rights_blockers": rights.get("blockers", []),
        "privacy_risk": privacy.get("privacy_risk"),
        "privacy_missing_evidence": privacy.get("missing_evidence", []),
        "next_action": "verify_rightsholder_terms_and_privacy_evidence",
        "download_authorized": False,
        "training_eligible": False,
    }


def run_autonomous_learning_controller(
    registry_path="data/research/source-registry.jsonl",
    report_path="reports/autonomous-learning-controller-latest.json",
    limit=5,
    queries=None,
):
    """Run one resumable autonomous decision cycle across the 12-stage workflow."""
    discovery = run_autonomous_learning_cycle(
        registry_path=registry_path,
        report_path="reports/autonomous-sinhala-learning-latest.json",
        limit=limit,
        queries=queries,
    )
    records = _read_registry(registry_path)
    decisions = []
    now = datetime.now(timezone.utc).isoformat()
    for record in records:
        decision = decide_source(record)
        record["last_autonomous_decision"] = decision["decision"]
        record["last_autonomous_decision_at"] = now
        record["last_autonomous_reason"] = decision.get("reason", "")
        record["next_autonomous_action"] = decision.get("next_action", "")
        history = record.get("autonomous_decision_history", [])
        if not isinstance(history, list):
            history = []
        history.append({
            "at": now,
            "decision": decision["decision"],
            "reason": decision.get("reason", ""),
        })
        record["autonomous_decision_history"] = history[-20:]
        if decision["decision"] == "abandon":
            record["research_status"] = "abandoned"
        elif decision["decision"] == "retry":
            record["research_status"] = "metadata_review_incomplete"
        else:
            record["research_status"] = "awaiting_rights_privacy_evidence"
        decisions.append({
            "source_id": record.get("source_id") or record.get("url"),
            "title": record.get("title", ""),
            "url": record["url"],
            **decision,
        })
    _atomic_jsonl(registry_path, records)

    counts = {}
    for item in decisions:
        counts[item["decision"]] = counts.get(item["decision"], 0) + 1

    stage_status = {
        name: "not_completed" for name in STAGE_WEIGHTS
    }
    stage_status["1_source_discovery"] = (
        "completed" if discovery.get("status") == "completed" else "incomplete"
    )
    stage_status["2_rights_screening"] = "automated_screening_completed"
    stage_status["3_privacy_legal_review"] = "automated_triage_completed"
    result = {
        "schema_version": 1,
        "agent": "autonomous_sinhala_learning_controller_v1",
        "status": "completed" if discovery.get("status") == "completed" else "partial",
        "run_at": datetime.now(timezone.utc).isoformat(),
        "cycle_mode": "bounded_resumable_autonomous",
        "discovery": {
            "status": discovery.get("status"),
            "discovered_this_run": discovery.get("discovered_this_run", 0),
            "registry_total": len(records),
            "provider_errors": discovery.get("provider_errors", []),
        },
        "source_decisions": decisions,
        "decision_counts": counts,
        "stages": stage_status,
        "stage_weights": STAGE_WEIGHTS,
        "datasets_downloaded": 0,
        "external_messages_sent": 0,
        "training_started": False,
        "human_action_required_only_for": [
            "source-specific copyright_or_licence_permission",
            "privacy_or_lawful_basis_attestation",
            "permission_request_email_send",
            "contract_or_payment_or_external_commitment",
        ],
        "next_cycle": (
            "retry_incomplete_metadata_and_discover_alternatives; "
            "keep every unapproved source blocked"
        ),
        "notice": (
            "This controller autonomously discovers, evaluates, records retry/abandon/hold "
            "decisions and resumes on later runs. It does not infer permission from public "
            "availability, contact rights holders, download data or train a model without "
            "verified authorization."
        ),
    }
    _atomic_json(report_path, result)
    result["report_path"] = str(report_path)
    return result
