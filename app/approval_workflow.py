"""Human-approval inbox and automatic resume coordinator.

Human decisions are supplied as evidence records. This module never fabricates
approval, sends external messages, or treats an email's wording as authenticated.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from app.autonomous_data_engine import run_autonomous_data_engine, validate_stage3_gate


def _read_json(path):
    target = Path(path)
    if target.is_symlink() or not target.is_file():
        raise ValueError("approval input must be a regular non-symlink file")
    payload = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("approval input must be a JSON object")
    return payload


def build_approval_packet(registry_path, output_path):
    registry = Path(registry_path)
    if registry.is_symlink():
        raise ValueError("refusing symlink registry")
    rows = []
    if registry.exists():
        for line in registry.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                rows.append({
                    "source_id": row.get("source_id") or row.get("url"),
                    "title": row.get("title", ""),
                    "source_url": row.get("url", ""),
                    "known_owner": row.get("source_owner", ""),
                    "verified_contact": row.get("contact_email", ""),
                    "contact_verified_by_human": row.get("contact_verified_by_human") is True,
                    "metadata": row.get("public_metadata", {}),
                    "required_human_evidence": [
                        "identity_and_authority_of_rightsholder",
                        "written_permission_for_commercial_ai_training_or_exact_applicable_licence",
                        "privacy_notice_and_lawful_basis",
                        "consent_or_other_valid_basis_for_personal_data_and_audio_if_applicable",
                        "retention_deletion_and_security_conditions",
                    ],
                    "permission_request_status": "draft_only_not_sent",
                    "download_authorized": False,
                    "training_eligible": False,
                })
    packet = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "review_packet_created",
        "source_count": len(rows),
        "sources": rows,
        "project_approval_file": "data/approvals/stage-3-project-approval.json",
        "source_approval_directory": "data/approvals/source-inbox/",
        "notice": "Review packet only. No contact was made and no source is approved.",
    }
    target = Path(output_path)
    if target.is_symlink():
        raise ValueError("refusing symlink output")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return packet


def validate_source_approval(payload, expected_source_id):
    required = ("rightsholder", "reviewer", "evidence_reference", "scope", "reviewed_at")
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        return {"status": "blocked", "reason": "invalid_source_approval_schema"}
    if payload.get("decision") != "approved_by_rightsholder":
        return {"status": "blocked", "reason": "rightsholder_permission_not_approved"}
    if payload.get("source_id") != expected_source_id:
        return {"status": "blocked", "reason": "source_id_mismatch"}
    if any(not isinstance(payload.get(k), str) or not payload[k].strip() for k in required):
        return {"status": "blocked", "reason": "source_approval_evidence_incomplete"}
    if payload.get("commercial_ai_training") is not True:
        return {"status": "blocked", "reason": "commercial_ai_training_not_explicitly_permitted"}
    if payload.get("privacy_review_passed") is not True:
        return {"status": "blocked", "reason": "privacy_review_not_approved"}
    if payload.get("scope") != "commercial_sinhala_ai_training":
        return {"status": "blocked", "reason": "source_approval_scope_mismatch"}
    try:
        stamp = datetime.fromisoformat(payload["reviewed_at"].replace("Z", "+00:00"))
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError
    except ValueError:
        return {"status": "blocked", "reason": "invalid_review_timestamp"}
    return {
        "status": "passed",
        "source_id": expected_source_id,
        "rightsholder": payload["rightsholder"],
        "evidence_reference": payload["evidence_reference"],
        "scope": payload["scope"],
        "notice": "Evidence fields are structurally complete; reviewer identity and underlying evidence still require human verification.",
    }


def run_approval_workflow(
    registry_path="data/research/source-registry.jsonl",
    project_approval_path="data/approvals/stage-3-project-approval.json",
    source_approval_dir="data/approvals/source-inbox",
    reviewed_records_path="data/approved/research-records.jsonl",
    report_path="reports/approval-resume-latest.json",
    **engine_options,
):
    packet = build_approval_packet(registry_path, "reports/human-approval-packet.json")
    project_gate = validate_stage3_gate(project_approval_path)
    required_ids = {item["source_id"] for item in packet["sources"]}
    source_dir = Path(source_approval_dir)
    source_results = []
    if source_dir.exists():
        if source_dir.is_symlink() or not source_dir.is_dir():
            raise ValueError("source approval inbox must be a regular directory")
        for approval_file in sorted(source_dir.glob("*.json")):
            payload = _read_json(approval_file)
            source_id = payload.get("source_id", "")
            if source_id not in required_ids:
                source_results.append({
                    "file": approval_file.name,
                    "source_id": source_id,
                    "status": "blocked",
                    "reason": "approval_source_not_in_registry",
                })
            else:
                source_results.append({
                    "file": approval_file.name,
                    **validate_source_approval(payload, source_id),
                })
    approval_counts = {}
    for item in source_results:
        if item.get("source_id"):
            approval_counts[item["source_id"]] = approval_counts.get(item["source_id"], 0) + 1
    for item in source_results:
        if item.get("source_id") in approval_counts and approval_counts[item["source_id"]] > 1:
            item["status"] = "blocked"
            item["reason"] = "duplicate_source_approval_records"
    passed_ids = {item["source_id"] for item in source_results if item["status"] == "passed"}
    missing_ids = sorted(required_ids - passed_ids)
    result = {
        "schema_version": 1,
        "status": "waiting_for_human_approval",
        "project_approval": project_gate,
        "source_approvals": source_results,
        "approved_source_count": len(passed_ids),
        "required_source_count": len(required_ids),
        "sources_missing_approval": missing_ids,
        "automatic_resume": False,
        "notice": "No approval is inferred from public metadata. Once project and source evidence pass, the existing safe data engine resumes automatically when an approved-records file is available.",
    }
    if project_gate.get("status") == "passed" and required_ids and not missing_ids:
        if not Path(reviewed_records_path).is_file():
            result["status"] = "waiting_for_authorized_records"
            result["next_action"] = "acquire_only_the_explicitly_approved_sources_and_prepare_reviewed_records"
        else:
            engine = run_autonomous_data_engine(
                registry_path=registry_path,
                approval_path=project_approval_path,
                reviewed_records_path=reviewed_records_path,
                report_path="reports/autonomous-data-engine-latest.json",
                **engine_options,
            )
            result["engine"] = engine
            result["status"] = engine.get("status", "engine_completed")
            result["automatic_resume"] = True
    elif not required_ids:
        result["status"] = "waiting_for_source_registry"
    target = Path(report_path)
    if target.is_symlink():
        raise ValueError("refusing symlink report")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result
