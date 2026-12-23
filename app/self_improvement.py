"""Human-reviewed code improvement proposals; never edits or executes source."""
from __future__ import annotations
from typing import Any
from app.diagnostics import build_diagnostic_cases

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
        {"title": "Create evidence-backed diagnostic cases", "reason": "Static signals are prioritized with source evidence and related code context; root causes remain unconfirmed.", "risk": "low", "needs_human_approval": True},
        {"title": "Create reviewable code-change proposals", "reason": "Detected issues can be recorded for human review without changing files.", "risk": "low", "needs_human_approval": True},
    ]

def build_improvement_proposals(report: dict[str, Any]) -> list[dict[str, Any]]:
    cases = report.get("diagnostic_cases")
    if cases is None:
        cases = build_diagnostic_cases(report)
    proposals = []
    for case in cases:
        path = str(case.get("path", ""))
        proposals.append({
            "title": f"Review {case.get('rule_id', 'diagnostic')} in {path}",
            "target": path,
            "reason": str(case.get("evidence", "Static diagnostic signal.")),
            "suggested_action": " ".join(case.get("next_checks", [])),
            "risk": case.get("severity", "low"),
            "confidence": case.get("confidence", "low"),
            "priority": case.get("priority"),
            "diagnostic_case_id": case.get("case_id"),
            "related_context": case.get("related_context", {}),
            "root_cause_status": case.get("root_cause_status", "unconfirmed_static_signal"),
            "requires_human_approval": True,
            "source": case.get("source", "static_diagnostic"),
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
