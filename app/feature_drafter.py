"""Deterministic allowlisted Python feature drafts for human review."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from typing import Any

FEATURE_TEMPLATES = {
    "slugify": '''"""Small, dependency-free text slug helper."""
import re


def slugify(value: str) -> str:
    """Convert text to a lowercase, hyphen-separated slug."""
    if not isinstance(value, str):
        raise TypeError("value must be a string")
    normalized = value.strip().lower()
    return re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")
''',
    "normalize_whitespace": '''"""Whitespace normalization helper."""


def normalize_whitespace(value: str) -> str:
    """Collapse runs of whitespace and trim the result."""
    if not isinstance(value, str):
        raise TypeError("value must be a string")
    return " ".join(value.split())
''',
    "clamp": '''"""Numeric range helper."""


def clamp(value: float, minimum: float, maximum: float) -> float:
    """Return value bounded inclusively by minimum and maximum."""
    if minimum > maximum:
        raise ValueError("minimum must not exceed maximum")
    return max(minimum, min(value, maximum))
''',
    "count_words": '''"""Simple whitespace-delimited word counter."""


def count_words(value: str) -> int:
    """Count whitespace-delimited words in a string."""
    if not isinstance(value, str):
        raise TypeError("value must be a string")
    return len(value.split())
''',
}


_FORBIDDEN_NODE_NAMES = {
    "AsyncFunctionDef", "AsyncFor", "AsyncWith", "Await", "ClassDef",
    "Delete", "Global", "Lambda", "Nonlocal", "Try", "While", "With",
    "Yield", "YieldFrom", "NamedExpr",
}
_BLOCKED_CALL_NAMES = {
    "__import__", "compile", "eval", "exec", "execfile", "getattr",
    "globals", "input", "locals", "open", "setattr", "vars",
}
_ALLOWED_CALL_NAMES = {
    "bool", "float", "int", "isinstance", "len", "max", "min",
    "str", "TypeError", "ValueError",
}
_ALLOWED_METHOD_CALLS = {"join", "lower", "split", "strip"}
_ALLOWED_IMPORTS = {"slugify": {"re"}}


def validate_feature_source(source: str, expected_name: str) -> dict[str, Any]:
    """Statically review a candidate without importing or executing it."""
    try:
        tree = ast.parse(source, filename=f"{expected_name}.py")
    except (SyntaxError, TypeError, ValueError) as exc:
        return {"passed": False, "findings": [f"syntax_error: {type(exc).__name__}"]}

    findings: list[str] = []
    top_level_functions = [
        node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    if top_level_functions != [expected_name]:
        findings.append("unexpected_top_level_functions")

    for node in ast.walk(tree):
        if type(node).__name__ in _FORBIDDEN_NODE_NAMES:
            findings.append(f"forbidden_construct: {type(node).__name__}")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.ImportFrom):
                findings.append("relative_or_from_import_not_allowed")
            else:
                for alias in node.names:
                    if alias.name not in _ALLOWED_IMPORTS.get(expected_name, set()):
                        findings.append(f"import_not_allowed: {alias.name}")
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                call_name = node.func.id
                if call_name in _BLOCKED_CALL_NAMES:
                    findings.append(f"blocked_call: {call_name}")
                elif call_name not in _ALLOWED_CALL_NAMES:
                    findings.append(f"call_not_allowlisted: {call_name}")
            elif isinstance(node.func, ast.Attribute):
                attribute = node.func.attr
                is_re_sub = (
                    expected_name == "slugify"
                    and attribute == "sub"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "re"
                )
                if attribute in _BLOCKED_CALL_NAMES:
                    findings.append(f"blocked_call: {attribute}")
                elif not is_re_sub and attribute not in _ALLOWED_METHOD_CALLS:
                    findings.append(f"method_not_allowlisted: {attribute}")
            else:
                findings.append("dynamic_call_not_allowed")

    unique_findings = sorted(set(findings))
    return {"passed": not unique_findings, "findings": unique_findings}


def build_feature_draft(feature_name: str) -> dict[str, Any]:
    """Build a syntax-checked source snapshot from a fixed allowlist."""
    if not isinstance(feature_name, str):
        raise ValueError("Feature name must be text.")
    name = feature_name.strip().lower().replace("-", "_").replace(" ", "_")
    name = {"whitespace": "normalize_whitespace", "word_count": "count_words"}.get(name, name)
    if name not in FEATURE_TEMPLATES:
        raise ValueError("Unsupported feature. Choose one of: " + ", ".join(sorted(FEATURE_TEMPLATES)))
    source = FEATURE_TEMPLATES[name]
    review = validate_feature_source(source, name)
    if not review["passed"]:
        raise ValueError("Feature template failed static safety review: " + "; ".join(review["findings"]))
    return {
        "feature_name": name,
        "target_path": f"app/generated_features/{name}.py",
        "status": "draft_ready_for_human_review",
        "candidate_source": source,
        "candidate_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "syntax_check": "passed",
        "ast_safety_check": "passed",
        "safety_findings": review["findings"],
        "source_file_created": False,
        "candidate_executed": False,
        "candidate_applied": False,
        "human_approval_required": True,
        "generation_mode": "fixed_allowlisted_template",
    }


def write_feature_draft(
    feature_name: str,
    project_root: str | Path = ".",
    output_path: str = "reports/feature-draft-latest.json",
) -> dict[str, Any]:
    """Persist only a JSON review report; never write candidate Python source."""
    root = Path(project_root).resolve()
    if not root.is_dir():
        raise ValueError("Project root must be an existing directory.")
    if not isinstance(output_path, str) or not output_path.strip():
        raise ValueError("A non-empty report path is required.")
    requested = root / output_path
    if requested.is_symlink():
        raise ValueError("Report destination must not be a symlink.")
    destination = requested.resolve()
    try:
        destination.relative_to(root)
    except ValueError as exc:
        raise ValueError("Report destination must remain inside the project root.") from exc
    temporary = destination.with_name(destination.name + ".tmp")
    if temporary.is_symlink():
        raise ValueError("Temporary report path must not be a symlink.")
    draft = build_feature_draft(feature_name)
    report = {
        "status": "completed",
        "draft_count": 1,
        "drafts": [draft],
        "safety": {
            "project_source_modified": False,
            "candidate_executed": False,
            "candidate_applied": False,
            "human_approval_required": True,
        },
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(destination)
    return {
        "status": "completed",
        "report_path": destination.relative_to(root).as_posix(),
        "feature_name": draft["feature_name"],
        "project_source_modified": False,
        "candidate_executed": False,
        "candidate_applied": False,
        "human_approval_required": True,
    }


def review_feature_draft(
    project_root: str | Path = ".",
    report_path: str = "reports/feature-draft-latest.json",
) -> dict[str, Any]:
    """Revalidate a saved report against the fixed template allowlist and digest."""
    root = Path(project_root).resolve()
    if not root.is_dir():
        raise ValueError("Project root must be an existing directory.")
    if not isinstance(report_path, str) or not report_path.strip():
        raise ValueError("A non-empty report path is required.")

    requested = root / report_path
    if requested.is_symlink():
        raise ValueError("Draft report must not be a symlink.")
    report_file = requested.resolve()
    try:
        report_file.relative_to(root)
    except ValueError as exc:
        raise ValueError("Draft report must remain inside the project root.") from exc
    if not report_file.is_file():
        raise ValueError("Draft report was not found.")

    try:
        report = json.loads(report_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Draft report is unreadable or invalid JSON.") from exc

    if not isinstance(report, dict) or report.get("status") != "completed":
        raise ValueError("Draft report has an invalid top-level status.")
    drafts = report.get("drafts")
    if report.get("draft_count") != 1 or not isinstance(drafts, list) or len(drafts) != 1:
        raise ValueError("Draft report must contain exactly one draft.")

    draft = drafts[0]
    if not isinstance(draft, dict):
        raise ValueError("Draft entry must be an object.")
    name = draft.get("feature_name")
    if not isinstance(name, str) or name not in FEATURE_TEMPLATES:
        raise ValueError("Draft feature is not in the approved template allowlist.")
    source = draft.get("candidate_source")
    if not isinstance(source, str):
        raise ValueError("Draft candidate source is missing.")
    digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
    if digest != draft.get("candidate_sha256"):
        raise ValueError("Draft source digest does not match the saved report.")
    if source != FEATURE_TEMPLATES[name]:
        raise ValueError("Draft source differs from the current approved template.")

    ast_review = validate_feature_source(source, name)
    if not ast_review["passed"]:
        raise ValueError("Draft failed AST safety review: " + "; ".join(ast_review["findings"]))

    safety = report.get("safety")
    if not isinstance(safety, dict):
        raise ValueError("Draft safety metadata is missing.")
    required_false = ("project_source_modified", "candidate_executed", "candidate_applied")
    if any(safety.get(key) is not False for key in required_false):
        raise ValueError("Draft safety metadata does not confirm a non-executed, unapplied draft.")
    if safety.get("human_approval_required") is not True:
        raise ValueError("Human approval must remain required.")
    if any(draft.get(key) is not False for key in ("source_file_created", "candidate_executed", "candidate_applied")):
        raise ValueError("Draft entry reports an unsafe side effect.")
    if draft.get("human_approval_required") is not True:
        raise ValueError("Draft entry does not require human approval.")

    return {
        "status": "verified",
        "report_path": report_file.relative_to(root).as_posix(),
        "feature_name": name,
        "digest_check": "passed",
        "allowlist_check": "passed",
        "ast_safety_check": "passed",
        "candidate_executed": False,
        "candidate_applied": False,
        "human_approval_required": True,
    }
