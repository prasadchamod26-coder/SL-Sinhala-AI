"""Evidence-backed, read-only diagnosis for static code inspection reports."""
from __future__ import annotations

from typing import Any


_SEVERITY = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}


def _related_context(path: str, report: dict[str, Any]) -> dict[str, list[str]]:
    module = path[:-3].replace("/", ".") if path.endswith(".py") else path.replace("/", ".")
    functions = [
        item.get("id", "") for item in report.get("function_nodes", [])
        if item.get("module") == module and item.get("id")
    ]
    connected = set()
    for edge in report.get("function_call_edges", []):
        if edge.get("from") in functions:
            connected.add(edge.get("to", ""))
        if edge.get("to") in functions:
            connected.add(edge.get("from", ""))
    return {
        "module": [module],
        "functions": sorted(set(functions)),
        "connected_functions": sorted(item for item in connected if item),
    }


def build_diagnostic_cases(report: dict[str, Any]) -> list[dict[str, Any]]:
    """Correlate static findings into traceable cases; never infer a confirmed root cause."""
    if not isinstance(report, dict) or not isinstance(report.get("files", []), list):
        raise ValueError("Malformed inspection report: files must be a list")
    cases: list[dict[str, Any]] = []

    def add(path: str, rule: str, severity: str, confidence: str,
            line: Any, evidence: str, source: str, next_checks: list[str]) -> None:
        context = _related_context(path, report)
        cases.append({
            "case_id": f"{path}:{line if line is not None else 'unknown'}:{rule}",
            "path": path,
            "line": line,
            "rule_id": rule,
            "severity": severity if severity in _SEVERITY else "low",
            "confidence": confidence if confidence in {"high", "medium", "low"} else "low",
            "evidence": evidence,
            "source": source,
            "related_context": context,
            "root_cause_status": "unconfirmed_static_signal",
            "next_checks": next_checks,
            "human_review_required": True,
        })

    for item in report.get("files", []):
        if not isinstance(item, dict):
            continue
        path = str(item.get("path", ""))
        status = item.get("status")
        if status == "syntax_error":
            error = item.get("error") if isinstance(item.get("error"), dict) else {}
            add(path, "python_syntax_error", "high", "high", error.get("line"),
                str(error.get("message", "Parser reported a syntax error.")),
                "static_ast_parser",
                ["Inspect the reported line and nearby syntax.", "Run the full test suite after a human-reviewed correction."])
        elif status == "read_error":
            error = item.get("error") if isinstance(item.get("error"), dict) else {}
            add(path, "source_read_error", "medium", "medium", None,
                str(error.get("message", "Source file could not be read.")),
                "source_reader",
                ["Check file encoding and permissions.", "Re-run inspection after the file is readable."])
        findings = item.get("findings", [])
        if isinstance(findings, list):
            for finding in findings:
                if not isinstance(finding, dict):
                    continue
                rule = str(finding.get("rule_id", "static_heuristic"))
                add(path, rule, str(finding.get("severity", "low")),
                    str(finding.get("confidence", "low")), finding.get("line"),
                    str(finding.get("message", "Static heuristic finding.")),
                    "static_heuristic",
                    ["Inspect the exact source line and surrounding function.",
                     "Confirm whether the pattern is reachable and whether safeguards already exist."])

    for finding in report.get("flow_findings", []):
        if not isinstance(finding, dict):
            continue
        path = str(finding.get("path", ""))
        sink = str(finding.get("sink", "sensitive operation"))
        add(path, str(finding.get("rule_id", "possible_data_flow")),
            str(finding.get("severity", "medium")),
            str(finding.get("confidence", "low")), finding.get("line"),
            f"{finding.get('message', 'Possible external input flow')} Sink: {sink}.",
            "static_data_flow_heuristic",
            ["Trace the value from source to sink manually.",
             "Check validation, encoding and sanitization semantics.",
             "Add a focused regression test if the risk is confirmed."])

    cases.sort(key=lambda item: (
        -_SEVERITY.get(item["severity"], 0), item["path"],
        item["line"] if isinstance(item["line"], int) else 0, item["rule_id"]
    ))
    for index, case in enumerate(cases, start=1):
        case["priority"] = index
    return cases
