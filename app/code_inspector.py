"""Read-only Python source inventory and heuristic risk checks.

This module parses source with ast. It never imports or executes inspected code.
Findings are indicators for human review, not proof of vulnerabilities.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

from app.code_graph import build_code_graph

_ALLOWED_ROOT_FILES = {"main.py"}
_ALLOWED_DIRS = {"app", "config", "tests"}

_SECRET_PATTERNS = (
    ("possible_api_key", re.compile(r"(?i)\b(api[_-]?key|access[_-]?token)\s*=\s*['\"][^'\"]{12,}['\"]")),
    ("possible_private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
)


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
            try:
                candidate.resolve().relative_to(root)
            except ValueError:
                continue
            files.append(candidate)
    return files


class _RiskVisitor(ast.NodeVisitor):
    """Conservative AST heuristics; deliberately does not infer program intent."""

    def __init__(self) -> None:
        self.findings: list[dict[str, Any]] = []

    def add(self, node: ast.AST, rule_id: str, severity: str, confidence: str, message: str) -> None:
        self.findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "confidence": confidence,
            "line": getattr(node, "lineno", None),
            "message": message,
            "manual_review_required": True,
        })

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._check_mutable_defaults(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._check_mutable_defaults(node)
        self.generic_visit(node)

    def _check_mutable_defaults(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        defaults = list(node.args.defaults) + [value for value in node.args.kw_defaults if value is not None]
        for default in defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.add(node, "mutable_default_argument", "medium", "high",
                         "Function has a mutable list/dict/set default that may be shared across calls.")

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            self.add(node, "bare_except", "medium", "high",
                     "Bare except catches all exceptions, including process-control exceptions.")
        elif isinstance(node.type, ast.Name) and node.type.id in {"Exception", "BaseException"}:
            self.add(node, "broad_exception", "low" if node.type.id == "Exception" else "medium", "high",
                     f"Catching {node.type.id} broadly can hide unexpected failures.")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = self._call_name(node.func)
        if name in {"eval", "exec"}:
            self.add(node, "dynamic_code_execution", "high", "high",
                     f"Use of {name} can execute dynamically supplied code; verify input trust and necessity.")
        elif name in {"os.system", "os.popen"}:
            self.add(node, "shell_command_execution", "high", "high",
                     f"Use of {name} invokes an operating-system command; review command construction.")
        elif name in {"subprocess.run", "subprocess.call", "subprocess.Popen"}:
            shell_true = any(keyword.arg == "shell" and isinstance(keyword.value, ast.Constant)
                             and keyword.value.value is True for keyword in node.keywords)
            if shell_true:
                self.add(node, "subprocess_shell_true", "high", "high",
                         "Subprocess call enables shell=True; review command injection exposure.")
        elif name in {"pickle.load", "pickle.loads"}:
            self.add(node, "pickle_deserialization", "high", "high",
                     "Pickle can execute code during deserialization; only load fully trusted data.")
        self.generic_visit(node)

    @staticmethod
    def _call_name(node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            prefix = _RiskVisitor._call_name(node.value)
            return f"{prefix}.{node.attr}" if prefix else node.attr
        return ""


def _static_findings(tree: ast.Module, source: str) -> list[dict[str, Any]]:
    visitor = _RiskVisitor()
    visitor.visit(tree)
    lines = source.splitlines()
    for rule_id, pattern in _SECRET_PATTERNS:
        for line_number, line in enumerate(lines, start=1):
            if pattern.search(line):
                visitor.findings.append({
                    "rule_id": rule_id,
                    "severity": "high",
                    "confidence": "medium",
                    "line": line_number,
                    "message": "Possible hard-coded credential pattern detected; value is intentionally not displayed.",
                    "manual_review_required": True,
                })
    return sorted(visitor.findings, key=lambda item: (item["line"] or 0, item["rule_id"]))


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
    """Return a JSON-safe, read-only inventory and heuristic findings."""
    project_root = Path(root).resolve()
    if not project_root.is_dir():
        raise ValueError(f"Project root is not a directory: {root}")
    results: list[dict[str, Any]] = []
    all_findings: list[dict[str, Any]] = []
    for path in _source_files(project_root):
        relative = path.relative_to(project_root).as_posix()
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=relative)
            details = _describe(tree)
            findings = _static_findings(tree, source)
            all_findings.extend([{**finding, "path": relative} for finding in findings])
            results.append({
                "path": relative,
                "status": "parsed",
                "line_count": len(source.splitlines()),
                "finding_count": len(findings),
                "findings": findings,
                **details,
            })
        except SyntaxError as exc:
            results.append({
                "path": relative,
                "status": "syntax_error",
                "error": {"message": exc.msg, "line": exc.lineno, "offset": exc.offset},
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
        "report_version": "1.1",
        "project_root": str(project_root),
        "mode": "read_only_static_ast_and_heuristics",
        "execution_performed": False,
        "files_scanned": len(results),
        "files_parsed": parsed,
        "files_with_errors": errors,
        "finding_count": len(all_findings),
        "findings": all_findings,
        "status": "passed" if errors == 0 else "completed_with_errors",
        "files": results,
        **build_code_graph(project_root, results),
    }
