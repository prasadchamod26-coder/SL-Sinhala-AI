"""Read-only validation of proposed Python source snapshots.

This module never writes candidate content to the project or executes it.
"""
import ast
from pathlib import Path, PurePosixPath
from typing import Any

ALLOWED_ROOTS = ("main.py", "app/", "config/", "tests/")
MAX_FILE_BYTES = 200_000
MAX_TOTAL_BYTES = 500_000
MAX_FILES = 20
MAX_LINES = 5_000


def _safe_relative_path(value: str) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        return False
    normalized = path.as_posix()
    if not normalized.endswith(".py"):
        return False
    return normalized == "main.py" or normalized.startswith(("app/", "config/", "tests/"))


def validate_candidate_changes(
    changes: dict[str, str], project_root: str | Path = "."
) -> dict[str, Any]:
    """Statically validate full-file candidate contents without applying them."""
    if not isinstance(changes, dict) or not changes:
        raise ValueError("Candidate must contain at least one path and source string.")
    if len(changes) > MAX_FILES:
        raise ValueError(f"Candidate exceeds the {MAX_FILES}-file limit.")

    root = Path(project_root).resolve()
    results = []
    total_bytes = 0
    for relative, source in sorted(changes.items()):
        if not _safe_relative_path(relative):
            raise ValueError(f"Unsafe or disallowed target path: {relative}")
        if not isinstance(source, str):
            raise ValueError(f"Candidate source must be text: {relative}")

        target = root / relative
        # Candidate snapshots may only replace existing regular source files.
        if not target.exists() or target.is_symlink() or not target.is_file():
            raise ValueError(f"Target must be an existing regular file: {relative}")
        try:
            target.resolve().relative_to(root)
        except ValueError as exc:
            raise ValueError(f"Target escapes project root: {relative}") from exc

        encoded = source.encode("utf-8")
        total_bytes += len(encoded)
        if len(encoded) > MAX_FILE_BYTES:
            raise ValueError(f"Candidate file exceeds size limit: {relative}")
        if len(source.splitlines()) > MAX_LINES:
            raise ValueError(f"Candidate file exceeds line limit: {relative}")
        try:
            ast.parse(source, filename=relative)
            status, error = "passed", None
        except SyntaxError as exc:
            status = "syntax_error"
            error = {
                "message": exc.msg,
                "line": exc.lineno,
                "offset": exc.offset,
            }
        results.append({"path": relative, "status": status, "error": error})

    if total_bytes > MAX_TOTAL_BYTES:
        raise ValueError(f"Candidate exceeds total size limit of {MAX_TOTAL_BYTES} bytes.")
    passed = all(item["status"] == "passed" for item in results)
    return {
        "status": "passed" if passed else "rejected",
        "files_checked": len(results),
        "total_bytes": total_bytes,
        "results": results,
        "candidate_applied": False,
        "candidate_executed": False,
        "human_approval_required": True,
    }


def save_candidate_for_approval(memory, changes: dict[str, str], report: dict[str, Any]) -> int:
    """Queue a statically valid candidate for a human decision; never apply it."""
    if report.get("status") != "passed":
        raise ValueError("Only candidates that pass static validation can be queued.")
    if report.get("candidate_applied") is not False or report.get("candidate_executed") is not False:
        raise ValueError("Candidate safety flags are invalid.")
    details = {
        "title": "Review statically validated Python candidate",
        "action": "review_candidate_patch",
        "changes": changes,
        "validation": report,
        "requires_human_approval": True,
        "apply_automatically": False,
    }
    return memory.request_approval("review_candidate_patch", details)
