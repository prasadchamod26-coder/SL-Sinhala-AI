"""Read-only Python source inventory for the SL Sinhala AI project.

This module parses source with ast. It never imports or executes inspected code.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

_ALLOWED_ROOT_FILES = {"main.py"}
_ALLOWED_DIRS = {"app", "config", "tests"}


def _source_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for name in sorted(_ALLOWED_ROOT_FILES):
        candidate = root / name
        if candidate.is_file() and not candidate.is_symlink():
            files.append(candidate)
    for dirname in sorted(_ALLOWED_DIRS):
        folder = root / dirname
        if not folder.is_dir() or folder.is_symlink():
            continue
        for candidate in sorted(folder.rglob("*.py")):
            if candidate.is_symlink() or not candidate.is_file():
                continue
            # Do not follow a nested symlink or allow a resolved path outside root.
            try:
                candidate.resolve().relative_to(root)
            except ValueError:
                continue
            files.append(candidate)
    return files


def _describe(tree: ast.Module) -> dict[str, Any]:
    imports: list[str] = []
    functions: list[dict[str, Any]] = []
    classes: list[dict[str, Any]] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * node.level + (node.module or "")
            imports.append(prefix)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append({
                "name": node.name,
                "kind": "async" if isinstance(node, ast.AsyncFunctionDef) else "function",
                "line_start": node.lineno,
                "line_end": getattr(node, "end_lineno", node.lineno),
                "signature": ast.unparse(node.args),
                "docstring": ast.get_docstring(node),
            })
        elif isinstance(node, ast.ClassDef):
            classes.append({
                "name": node.name,
                "line_start": node.lineno,
                "line_end": getattr(node, "end_lineno", node.lineno),
                "docstring": ast.get_docstring(node),
            })

    return {
        "imports": sorted(set(imports)),
        "functions": sorted(functions, key=lambda item: (item["line_start"], item["name"])),
        "classes": sorted(classes, key=lambda item: (item["line_start"], item["name"])),
    }


def inspect_project(root: str | Path = ".") -> dict[str, Any]:
    """Return a JSON-safe, read-only inventory of allowlisted project Python files."""
    project_root = Path(root).resolve()
    if not project_root.is_dir():
        raise ValueError(f"Project root is not a directory: {root}")

    results: list[dict[str, Any]] = []
    for path in _source_files(project_root):
        relative = path.relative_to(project_root).as_posix()
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=relative)
            details = _describe(tree)
            results.append({
                "path": relative,
                "status": "parsed",
                "line_count": len(source.splitlines()),
                **details,
            })
        except SyntaxError as exc:
            results.append({
                "path": relative,
                "status": "syntax_error",
                "error": {
                    "message": exc.msg,
                    "line": exc.lineno,
                    "offset": exc.offset,
                },
            })
        except UnicodeDecodeError as exc:
            results.append({
                "path": relative,
                "status": "read_error",
                "error": {"message": str(exc)},
            })

    parsed = sum(item["status"] == "parsed" for item in results)
    errors = len(results) - parsed
    return {
        "report_version": "1.0",
        "project_root": str(project_root),
        "mode": "read_only_static_ast",
        "execution_performed": False,
        "files_scanned": len(results),
        "files_parsed": parsed,
        "files_with_errors": errors,
        "status": "passed" if errors == 0 else "completed_with_errors",
        "files": results,
    }
