"""Human-reviewed code improvement proposals; never edits or executes source."""
from __future__ import annotations

from typing import Any

ALLOWED_TARGET_PREFIXES = ("app/", "config/", "tests/")
ALLOWED_ROOT_FILES = {"main.py"}


def _safe_target(target: str) -> bool:
    normalized = target.replace("\\", "/").strip()
    if normalized.startswith("/") or ".." in normalized.split("/"):
        return False
    return normalized in ALLOWED_ROOT_FILES or normalized.startswith(ALLOWED_TARGET_PREFIXES)


def review_capabilities():
    return [
        {"title": "Inspect project source code", "reason": "Static AST inventory and heuristic checks identify structure and selected risk patterns.", "risk": "low", "needs_human_approval": False},
        {"title": "Create reviewable code-change proposals", "reason": "Detected issues can be recorded for human review without changing files.", "risk": "low", "needs_human_approval": True},
        {"title": "Add isolated testing before code changes", "reason": "Proposed changes must pass tests before a human considers applying them.", "risk": "medium", "needs_human_approval": True},
    ]


def build_improvement_proposals(report: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert parser errors and heuristic findings into cautious review proposals."""
    proposals = []
    for item in report.get("files", []):
        path = item.get("path", "")
        if item.get("status") == "syntax_error":
            error = item.get("error", {})
            proposals.append({
                "title": f"Review syntax error in {path}", "target": path,
                "reason": f"Static parser reported: {error.get('message', 'syntax error')} at line {error.get('line', 'unknown')}.",
                "suggested_action": "Ask a developer to inspect and correct the reported syntax error.",
                "risk": "medium", "requires_human_approval": True, "source": "static_ast_inspection",
            })
        elif item.get("status") == "read_error":
            proposals.append({
                "title": f"Review unreadable source file {path}", "target": path,
                "reason": item.get("error", {}).get("message", "Source file could not be read."),
                "suggested_action": "Check the file encoding and permissions manually.",
                "risk": "low", "requires_human_approval": True, "source": "static_ast_inspection",
            })
        for finding in item.get("findings", []):
            proposals.append({
                "title": f"Review {finding.get('rule_id', 'static finding')} in {path}",
                "target": path,
                "reason": f"{finding.get('message', 'Static heuristic finding')} Line: {finding.get('line', 'unknown')}.",
                "suggested_action": "Manually inspect the surrounding code; this heuristic is not proof of a defect.",
                "risk": finding.get("severity", "low"),
                "confidence": finding.get("confidence", "low"),
                "requires_human_approval": True,
                "source": "static_heuristic",
            })
    for finding in report.get("flow_findings", []):
        target = str(finding.get("path", ""))
        proposals.append({
            "title": f"Review possible data flow to {finding.get('sink', 'sensitive sink')} in {target}",
            "target": target,
            "reason": f"{finding.get('message', 'Possible external input flow')} Line: {finding.get('line', 'unknown')}.",
            "suggested_action": "Trace the value manually, confirm trust boundaries, and verify validation or sanitization.",
            "risk": finding.get("severity", "medium"),
            "confidence": finding.get("confidence", "low"),
            "requires_human_approval": True,
            "source": "static_data_flow_heuristic",
        })
    return proposals


def save_improvement_proposals(memory, proposals: list[dict[str, Any]]) -> list[int]:
    approval_ids = []
    for proposal in proposals:
        target = str(proposal.get("target", ""))
        if not _safe_target(target):
            raise ValueError(f"Target is outside the code-inspection allowlist: {target}")
        if proposal.get("requires_human_approval") is not True:
            raise ValueError("Every code-change proposal must require human approval.")
        approval_ids.append(memory.request_approval("review_code_improvement", proposal))
    return approval_ids
