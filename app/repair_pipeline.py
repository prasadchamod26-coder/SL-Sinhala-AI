"""Orchestrate narrow static repair drafts into human-review bundles.

Only explicitly supported rules are drafted. Project files are never modified
and candidate code is never executed or applied.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.code_drafter import draft_mutable_default_repair
from app.code_inspector import inspect_project
from app.patch_generator import build_candidate_bundle, save_candidate_bundle


SUPPORTED_RULES = {"mutable_default_argument"}


def build_repair_draft_report(project_root: str | Path = ".") -> dict[str, Any]:
    """Build review bundles for supported findings; refuse unsupported files whole."""
    root = Path(project_root).resolve()
    inspection = inspect_project(root)
    findings_by_path: dict[str, list[dict[str, Any]]] = {}
    for item in inspection.get("files", []):
        if item.get("status") != "parsed":
            continue
        for finding in item.get("findings", []):
            if finding.get("rule_id") in SUPPORTED_RULES:
                findings_by_path.setdefault(item["path"], []).append(finding)

    bundles = []
    refused = []
    for relative, findings in sorted(findings_by_path.items()):
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError:
            refused.append({"path": relative, "reason": "Target escaped project root."})
            continue
        if target.is_symlink() or not target.is_file():
            refused.append({"path": relative, "reason": "Target is not a regular source file."})
            continue

        original = target.read_text(encoding="utf-8")
        candidate = original
        drafts = []
        try:
            # Work bottom-up so inserted lines cannot invalidate earlier AST line numbers.
            for finding in sorted(findings, key=lambda item: item.get("line", 0), reverse=True):
                draft = draft_mutable_default_repair(candidate, finding["line"])
                candidate = draft["candidate_source"]
                drafts.append({
                    "line": finding["line"],
                    "function": draft["function"],
                    "parameter": draft["parameter"],
                    "template": draft["template"],
                    "candidate_parsed": draft["candidate_parsed"],
                    "human_approval_required": True,
                })
            bundle = build_candidate_bundle({relative: candidate}, root)
            bundle["draft_pipeline"] = {
                "mode": "static_finding_to_narrow_draft",
                "draft_count": len(drafts),
                "drafts": list(reversed(drafts)),
                "unsupported_rules_ignored": True,
                "human_approval_required": True,
            }
            bundles.append(bundle)
        except (ValueError, KeyError, OSError) as exc:
            refused.append({
                "path": relative,
                "reason": str(exc),
                "drafts_discarded_for_file": True,
            })

    return {
        "status": "completed",
        "inspection_status": inspection["status"],
        "files_scanned": inspection["files_scanned"],
        "supported_rule_ids": sorted(SUPPORTED_RULES),
        "bundle_count": len(bundles),
        "refused_file_count": len(refused),
        "bundles": bundles,
        "refused": refused,
        "project_files_modified": False,
        "candidate_code_executed": False,
        "candidate_applied": False,
        "automatic_repair": False,
        "human_approval_required": True,
    }


def queue_repair_draft_bundles(
    memory, report: dict[str, Any], project_root: str | Path = "."
) -> list[int]:
    """Queue generated bundles for explicit human review; never apply them."""
    if report.get("project_files_modified") is not False:
        raise ValueError("Repair pipeline must not modify project files.")
    if report.get("candidate_code_executed") is not False:
        raise ValueError("Repair pipeline must not execute candidate code.")
    if report.get("candidate_applied") is not False or report.get("human_approval_required") is not True:
        raise ValueError("Repair pipeline safety requirements are invalid.")
    return [save_candidate_bundle(memory, bundle, project_root) for bundle in report.get("bundles", [])]
