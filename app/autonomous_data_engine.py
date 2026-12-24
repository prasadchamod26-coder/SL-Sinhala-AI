"""Fail-closed orchestration for the approved Sinhala corpus pipeline.

The engine automates safe local processing. It never treats public visibility,
a licence label, or its own checks as human/legal approval.
"""
import json
from datetime import datetime
from pathlib import Path

from app.autonomous_sinhala_learning import run_autonomous_learning_cycle
from app.dataset import prepare_corpus, verify_prepared_dataset
from app.research_corpus import import_reviewed_research, verify_import_manifest
from app.automated_privacy_legal_review import build_privacy_legal_report


def _valid_timestamp(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except ValueError:
        return False


def validate_stage3_gate(path):
    """Validate a human-supplied project-level approval record; never create one."""
    target = Path(path)
    if target.is_symlink() or not target.is_file():
        return {"status": "blocked", "reason": "stage_3_human_approval_record_missing"}
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"status": "blocked", "reason": "stage_3_approval_record_unreadable"}
    required = ("reviewer", "reviewer_role", "evidence_reference", "scope")
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        return {"status": "blocked", "reason": "invalid_stage_3_approval_schema"}
    if payload.get("decision") != "approved_by_human":
        return {"status": "blocked", "reason": "stage_3_not_human_approved"}
    if any(not isinstance(payload.get(key), str) or not payload[key].strip()
           for key in required):
        return {"status": "blocked", "reason": "stage_3_approval_evidence_incomplete"}
    if payload.get("scope") != "initial_sinhala_corpus":
        return {"status": "blocked", "reason": "stage_3_approval_scope_mismatch"}
    if not _valid_timestamp(payload.get("reviewed_at")):
        return {"status": "blocked", "reason": "stage_3_review_timestamp_invalid"}
    if payload.get("independent_review_confirmed") is not True:
        return {"status": "blocked", "reason": "independent_review_not_confirmed"}
    if payload.get("project_owner_acceptance") is not True:
        return {"status": "blocked", "reason": "project_owner_acceptance_missing"}
    return {
        "status": "passed",
        "reviewer": payload["reviewer"],
        "reviewed_at": payload["reviewed_at"],
        "scope": payload["scope"],
        "notice": "Human attestation recorded; this software check does not authenticate the reviewer or replace legal advice.",
    }


def run_autonomous_data_engine(
    registry_path="data/research/source-registry.jsonl",
    discovery_report_path="reports/autonomous-sinhala-learning-latest.json",
    approval_path="data/approvals/stage-3-project-approval.json",
    reviewed_records_path="data/approved/research-records.jsonl",
    imported_path="data/corpus/approved-corpus.jsonl",
    prepared_dir="data/training-ready",
    report_path="reports/autonomous-data-engine-latest.json",
    limit=5,
):
    """Discover continuously; process only records behind the human approval gates."""
    discovery = run_autonomous_learning_cycle(
        registry_path=registry_path,
        report_path=discovery_report_path,
        limit=limit,
    )
    privacy_review = build_privacy_legal_report(registry_path=registry_path)
    gate = validate_stage3_gate(approval_path)
    result = {
        "automated_privacy_legal_review": {
            "status": privacy_review.get("status"),
            "source_count": privacy_review.get("source_count"),
            "risk_counts": privacy_review.get("risk_counts"),
            "privacy_review_complete_count": privacy_review.get("privacy_review_complete_count"),
            "legal_approval_count": privacy_review.get("legal_approval_count"),
            "collection_authorized_count": privacy_review.get("collection_authorized_count"),
            "all_sources_blocked_pending_human_review": privacy_review.get("all_sources_blocked_pending_human_review"),
        },
        "status": "blocked_at_stage_3",
        "engine": "fail_closed_autonomous_sinhala_data_engine_v1",
        "discovery": {
            "status": discovery.get("status"),
            "discovered_this_run": discovery.get("discovered_this_run", 0),
            "registry_total": discovery.get("registry_total", 0),
        },
        "stage_3_gate": gate,
        "stages": {
            "1_source_discovery": "automated",
            "2_licence_metadata_screening": "automated_preliminary_only",
            "3_privacy_legal_approval": "human_approval_required",
            "4_approved_data_acquisition": "blocked_until_stage_3_and_source_permissions",
            "5_import": "blocked",
            "6_to_12_corpus_processing": "blocked",
        },
        "datasets_downloaded": 0,
        "training_started": False,
        "rights_verified_by_automation": False,
        "privacy_approved_by_automation": False,
        "training_eligible": False,
    }
    if gate["status"] != "passed":
        result["block_reason"] = gate["reason"]
    else:
        reviewed = Path(reviewed_records_path)
        if reviewed.is_symlink() or not reviewed.is_file():
            result["status"] = "waiting_for_approved_records"
            result["block_reason"] = "approved_research_records_file_missing"
        else:
            imported = import_reviewed_research(reviewed, imported_path)
            result["import"] = imported
            if imported.get("status") != "passed":
                result["status"] = "blocked_at_stage_4_or_5"
                result["block_reason"] = imported.get("reason", "approved_record_validation_failed")
            else:
                import_audit = verify_import_manifest(imported_path)
                result["import_audit"] = import_audit
                if import_audit.get("status") != "passed":
                    result["status"] = "blocked_at_stage_5"
                    result["block_reason"] = "import_manifest_verification_failed"
                else:
                    prepared = prepare_corpus(imported_path, prepared_dir)
                    result["preparation"] = {
                        key: value for key, value in prepared.items()
                        if key != "valid_records"
                    }
                    if prepared.get("status") == "passed":
                        audit = verify_prepared_dataset(prepared_dir)
                        result["final_audit"] = audit
                        result["status"] = (
                            "training_ready_corpus_created"
                            if audit.get("status") == "passed"
                            else "blocked_at_stage_11"
                        )
                        result["stages"].update({
                            "4_approved_data_acquisition": "human-approved_records_supplied",
                            "5_import": "completed",
                            "6_normalization": "completed",
                            "7_quality_validation": "completed",
                            "8_deduplication": "completed",
                            "9_train_validation_test_split": "completed",
                            "10_safe_export": "completed",
                            "11_final_dataset_audit": audit.get("status"),
                            "12_training_ready_corpus": (
                                "completed" if audit.get("status") == "passed" else "blocked"
                            ),
                        })
                    else:
                        result["status"] = "blocked_at_stage_6_to_10"
                        result["block_reason"] = prepared.get("note", "corpus_preparation_failed")
    report = Path(report_path)
    if report.is_symlink():
        raise ValueError("refusing symlink report")
    report.parent.mkdir(parents=True, exist_ok=True)
    temporary = report.with_name(report.name + ".tmp")
    if temporary.is_symlink():
        raise ValueError("refusing symlink temporary report")
    temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    temporary.replace(report)
    result["report_path"] = str(report)
    result["notice"] = (
        "Automation can discover sources and process explicitly approved local records. "
        "It cannot grant rights, authenticate legal approval, send permission requests, "
        "or download unapproved datasets. Model training is deliberately not started."
    )
    return result
