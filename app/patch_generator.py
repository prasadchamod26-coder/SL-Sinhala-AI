"""Package human-authored candidate source into a reviewable patch bundle.

This module does not invent source code, write project files, or execute candidates.
"""
from __future__ import annotations

import difflib
import hashlib
from pathlib import Path
from typing import Any

from app.patch_review import validate_candidate_changes


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_candidate_bundle(
    changes: dict[str, str], project_root: str | Path = "."
) -> dict[str, Any]:
    """Create hashes and unified diffs for explicitly supplied full-file candidates."""
    validation = validate_candidate_changes(changes, project_root)
    if validation.get("status") != "passed":
        raise ValueError("Candidate failed static validation; no bundle was created.")

    root = Path(project_root).resolve()
    files = []
    for relative, candidate in sorted(changes.items()):
        original = (root / relative).read_text(encoding="utf-8")
        diff = "".join(difflib.unified_diff(
            original.splitlines(keepends=True),
            candidate.splitlines(keepends=True),
            fromfile=f"a/{relative}",
            tofile=f"b/{relative}",
        ))
        files.append({
            "path": relative,
            "base_sha256": _sha256(original),
            "candidate_sha256": _sha256(candidate),
            "diff": diff,
            "candidate_source": candidate,
            "change_status": "changed" if original != candidate else "unchanged",
        })

    return {
        "bundle_version": "1",
        "status": "ready_for_human_review",
        "creation_mode": "human_supplied_candidate_packaged_by_local_tool",
        "files": files,
        "validation": validation,
        "safety": {
            "project_files_modified": False,
            "candidate_executed": False,
            "candidate_applied": False,
            "automatic_merge": False,
            "human_approval_required": True,
        },
        "review_checklist": [
            "Inspect every unified diff and confirm the intended behavior.",
            "Confirm the base file hashes still match the reviewed branch.",
            "Run focused tests and the complete test suite in the candidate workflow.",
            "Review security implications and rollback plan before merging.",
        ],
    }


def save_candidate_bundle(memory, bundle: dict[str, Any]) -> int:
    """Store a validated review bundle in the existing approval queue."""
    safety = bundle.get("safety", {})
    if bundle.get("status") != "ready_for_human_review":
        raise ValueError("Only ready candidate bundles can be queued.")
    if safety.get("candidate_applied") is not False or safety.get("candidate_executed") is not False:
        raise ValueError("Candidate safety flags are invalid.")
    if safety.get("human_approval_required") is not True:
        raise ValueError("Human approval is mandatory.")
    return memory.request_approval("review_candidate_bundle", {
        "title": "Review candidate patch bundle",
        "bundle": bundle,
        "requires_human_approval": True,
        "apply_automatically": False,
    })
