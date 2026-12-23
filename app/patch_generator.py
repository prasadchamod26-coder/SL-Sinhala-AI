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


def verify_candidate_bundle_integrity(
    bundle: dict[str, Any], project_root: str | Path = "."
) -> dict[str, Any]:
    """Revalidate paths, syntax, hashes and diff before a bundle is trusted."""
    if not isinstance(bundle, dict) or bundle.get("status") != "ready_for_human_review":
        raise ValueError("Only ready candidate bundles can be verified.")
    safety = bundle.get("safety")
    if not isinstance(safety, dict) or any(
        safety.get(key) is not False
        for key in ("project_files_modified", "candidate_executed", "candidate_applied", "automatic_merge")
    ) or safety.get("human_approval_required") is not True:
        raise ValueError("Candidate bundle safety flags are invalid.")
    files = bundle.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("Candidate bundle must contain file records.")

    changes: dict[str, str] = {}
    seen: set[str] = set()
    for item in files:
        if not isinstance(item, dict):
            raise ValueError("Malformed candidate bundle file record.")
        relative = item.get("path")
        candidate = item.get("candidate_source")
        if not isinstance(relative, str) or relative in seen:
            raise ValueError("Candidate bundle contains a missing or duplicate path.")
        if not isinstance(candidate, str):
            raise ValueError("Candidate source is missing from bundle.")
        seen.add(relative)
        changes[relative] = candidate

    validation = validate_candidate_changes(changes, project_root)
    # The validator reports syntax errors as status="rejected" rather than
    # raising. Convert that result into a hard failure here so invalid source
    # can never be treated as an eligible review bundle.
    if validation.get("status") != "passed":
        raise ValueError("Candidate failed static validation; bundle integrity check rejected it.")

    root = Path(project_root).resolve()
    results = []
    for item in files:
        relative = item["path"]
        candidate = item["candidate_source"]
        target = root / relative
        current = target.read_text(encoding="utf-8")
        expected_diff = "".join(difflib.unified_diff(
            current.splitlines(keepends=True),
            candidate.splitlines(keepends=True),
            fromfile=f"a/{relative}",
            tofile=f"b/{relative}",
        ))
        base_matches = _sha256(current) == item.get("base_sha256")
        candidate_matches = _sha256(candidate) == item.get("candidate_sha256")
        diff_matches = expected_diff == item.get("diff")
        status_matches = item.get("change_status") == (
            "changed" if current != candidate else "unchanged"
        )
        results.append({
            "path": relative,
            "base_hash_matches": base_matches,
            "candidate_hash_matches": candidate_matches,
            "diff_matches": diff_matches,
            "change_status_matches": status_matches,
        })
    passed = all(
        all(value for key, value in item.items() if key != "path")
        for item in results
    )
    return {
        "status": "passed" if passed else "rejected",
        "files_checked": len(results),
        "validation_status": validation.get("status"),
        "results": results,
        "candidate_applied": False,
        "candidate_executed": False,
    }


def save_candidate_bundle(
    memory, bundle: dict[str, Any], project_root: str | Path = "."
) -> int:
    """Store a validated, current-base review bundle in the approval queue."""
    safety = bundle.get("safety", {})
    if bundle.get("status") != "ready_for_human_review":
        raise ValueError("Only ready candidate bundles can be queued.")
    if safety.get("candidate_applied") is not False or safety.get("candidate_executed") is not False:
        raise ValueError("Candidate safety flags are invalid.")
    if safety.get("human_approval_required") is not True:
        raise ValueError("Human approval is mandatory.")
    integrity = verify_candidate_bundle_integrity(bundle, project_root)
    if integrity["status"] != "passed":
        raise ValueError("Candidate bundle is stale or its contents have changed; rebuild it before queueing.")
    return memory.request_approval("review_candidate_bundle", {
        "title": "Review candidate patch bundle",
        "bundle": bundle,
        "requires_human_approval": True,
        "apply_automatically": False,
    })
