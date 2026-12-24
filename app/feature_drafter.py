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


def build_feature_draft(feature_name: str) -> dict[str, Any]:
    """Build a syntax-checked source snapshot from a fixed allowlist."""
    if not isinstance(feature_name, str):
        raise ValueError("Feature name must be text.")
    name = feature_name.strip().lower().replace("-", "_").replace(" ", "_")
    name = {"whitespace": "normalize_whitespace", "word_count": "count_words"}.get(name, name)
    if name not in FEATURE_TEMPLATES:
        raise ValueError("Unsupported feature. Choose one of: " + ", ".join(sorted(FEATURE_TEMPLATES)))
    source = FEATURE_TEMPLATES[name]
    ast.parse(source, filename=f"{name}.py")
    return {
        "feature_name": name,
        "target_path": f"app/generated_features/{name}.py",
        "status": "draft_ready_for_human_review",
        "candidate_source": source,
        "candidate_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "syntax_check": "passed",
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
