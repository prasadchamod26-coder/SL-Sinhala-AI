"""Deterministic, evidence-linked repair planning; never edits or executes code."""
from __future__ import annotations
from typing import Any


def _steps_for(rule_id: str, source: str) -> tuple[str, list[str], list[str]]:
    if rule_id == "python_syntax_error":
        return ("Restore valid Python syntax", [
            "Inspect the reported line and nearby syntax.",
            "Prepare the smallest syntax correction on a separate candidate branch.",
            "Run focused tests, then the complete unit-test suite.",
        ], ["python -m unittest discover -s tests -v"])
    if rule_id == "source_read_error":
        return ("Resolve source inspection read failure", [
            "Check file existence, regular-file status and permissions.",
            "Check UTF-8 encoding without modifying the original file.",
            "Re-run static inspection after the file is readable.",
        ], ["python main.py inspect-code"])
    if source == "static_data_flow_heuristic":
        return ("Review possible external-input data flow", [
            "Trace the reported value from its source to the sensitive sink.",
            "Verify input validation, context-appropriate encoding and sanitization.",
            "If reachable, design a focused regression test before changing code.",
            "Submit the smallest candidate change for human review.",
        ], ["python -m unittest discover -s tests -v"])
    if rule_id == "dynamic_code_execution":
        return ("Review dynamic code execution pattern", [
            "Inspect whether eval or exec can receive externally controlled data.",
            "Consider a fixed operation or explicit allowlist instead of dynamic execution.",
            "Add regression tests for rejected untrusted input.",
            "Review the complete candidate diff before approval.",
        ], ["python -m unittest discover -s tests -v"])
    if rule_id in {"shell_command_execution", "subprocess_shell_true"}:
        return ("Review operating-system command boundary", [
            "Inspect command construction and whether shell parsing is enabled.",
            "Prefer argument arrays and a fixed executable allowlist where feasible.",
            "Add tests for hostile arguments and unexpected executable names.",
            "Require human review before accepting a change.",
        ], ["python -m unittest discover -s tests -v"])
    if rule_id == "pickle_deserialization":
        return ("Review serialized-data trust boundary", [
            "Identify the origin and integrity guarantees of the serialized input.",
            "Do not deserialize untrusted pickle content; consider a data-only format.",
            "Add tests for malformed and untrusted input.",
            "Review migration and compatibility implications before changing storage.",
        ], ["python -m unittest discover -s tests -v"])
    if rule_id in {"possible_api_key", "possible_private_key"}:
        return ("Review possible embedded credential", [
            "Do not copy any detected credential-like value into reports or logs.",
            "Confirm whether a real credential is present without exposing its value.",
            "If genuine, revoke or rotate it and move secret handling to an approved secret store.",
            "Review repository history and access controls with the owner.",
        ], ["python -m unittest discover -s tests -v"])
    if rule_id == "mutable_default_argument":
        return ("Review mutable function default", [
            "Check whether the default object is mutated or shared across calls.",
            "If unintended, use a None default and initialize inside the function.",
            "Add a regression test proving calls do not share mutable state.",
        ], ["python -m unittest discover -s tests -v"])
    if rule_id in {"broad_exception", "bare_except"}:
        return ("Review broad exception handling", [
            "Identify the exceptions expected at this boundary.",
            "Catch specific exception types and preserve useful error context.",
            "Add tests for expected failures and unexpected exceptions.",
        ], ["python -m unittest discover -s tests -v"])
    return ("Manually investigate static finding", [
        "Inspect the exact source location and containing function.",
        "Check reachability, input trust boundaries and existing safeguards.",
        "Write a focused failing regression test if the issue is confirmed.",
        "Only then prepare a minimal candidate change for human review.",
    ], ["python -m unittest discover -s tests -v"])


def build_repair_plans(diagnostic_cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Turn diagnostic signals into cautious plans; no root cause is assumed."""
    if not isinstance(diagnostic_cases, list):
        raise ValueError("Diagnostic cases must be a list.")
    plans = []
    for case in diagnostic_cases:
        if not isinstance(case, dict):
            raise ValueError("Every diagnostic case must be an object.")
        path, rule_id = case.get("path"), case.get("rule_id")
        if not isinstance(path, str) or not path or not isinstance(rule_id, str) or not rule_id:
            raise ValueError("Each diagnostic case needs a non-empty path and rule_id.")
        title, steps, tests = _steps_for(rule_id, str(case.get("source", "")))
        severity = case.get("severity", "low")
        if severity not in {"critical", "high", "medium", "low", "info"}:
            severity = "low"
        plans.append({
            "plan_id": f"repair:{case.get('case_id', path + ':' + rule_id)}",
            "diagnostic_case_id": case.get("case_id"),
            "title": title, "target": path, "line": case.get("line"),
            "rule_id": rule_id, "severity": severity,
            "evidence": str(case.get("evidence", "No detailed evidence supplied.")),
            "root_cause_status": "unconfirmed_requires_human_investigation",
            "steps": steps, "suggested_tests": tests,
            "risk_controls": [
                "Do not edit the main branch directly.",
                "Do not execute generated or unreviewed candidate code.",
                "Require explicit human approval before applying any change.",
                "Review test results and preserve a rollback path.",
            ],
            "requires_human_approval": True, "automatic_repair": False,
            "source_modified": False, "code_executed": False,
        })
    return plans


def save_repair_plans(memory, plans: list[dict[str, Any]]) -> list[int]:
    """Store plans in the existing approval queue; never apply a repair."""
    approval_ids = []
    for plan in plans:
        if plan.get("requires_human_approval") is not True or plan.get("automatic_repair") is not False:
            raise ValueError("Repair plans must remain human-approved and non-automatic.")
        approval_ids.append(memory.request_approval("review_repair_plan", plan))
    return approval_ids
