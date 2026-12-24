"""Bounded self-code drafting from static diagnostics; never applies candidates."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.repair_pipeline import build_repair_draft_report


def write_self_code_drafts(
    project_root: str | Path = ".",
    output_path: str = "reports/self-code-draft-latest.json",
) -> dict[str, Any]:
    """Inspect the project and save supported candidate code for human review.

    Currently the only automatic writer template repairs a simple mutable
    list/dict/set function default. It does not invent arbitrary features,
    modify project source, execute candidates, or queue/apply patches.
    """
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

    report = build_repair_draft_report(root)
    report["code_writer"] = {
        "mode": "bounded_static_diagnostic_to_candidate_code",
        "supported_rules": report.get("supported_rule_ids", []),
        "arbitrary_feature_generation": False,
        "project_source_modified": False,
        "candidate_executed": False,
        "candidate_applied": False,
        "human_review_required": True,
    }

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(destination)

    return {
        "status": "completed",
        "report_path": destination.relative_to(root).as_posix(),
        "files_scanned": report.get("files_scanned", 0),
        "candidate_bundle_count": report.get("bundle_count", 0),
        "refused_file_count": report.get("refused_file_count", 0),
        "supported_rules": report.get("supported_rule_ids", []),
        "project_source_modified": False,
        "candidate_executed": False,
        "candidate_applied": False,
        "human_review_required": True,
    }
