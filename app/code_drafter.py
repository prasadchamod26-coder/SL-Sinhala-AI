"""Narrow, review-only source drafting templates for confirmed code issues."""
from __future__ import annotations

import ast
from typing import Any


def _literal_only(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return all(_literal_only(item) for item in node.elts)
    if isinstance(node, ast.Dict):
        return all(key is not None and _literal_only(key) and _literal_only(value)
                   for key, value in zip(node.keys, node.values))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        return isinstance(node.operand, ast.Constant) and isinstance(
            node.operand.value, (int, float, complex)
        )
    return False


def _byte_offset(source_bytes: bytes, line: int, column: int) -> int:
    lines = source_bytes.splitlines(keepends=True)
    if line < 1 or line > len(lines):
        raise ValueError("AST source location is outside the supplied source.")
    return sum(len(item) for item in lines[:line - 1]) + column


def draft_mutable_default_repair(source: str, line: int) -> dict[str, Any]:
    """Draft a None-guard template for one simple literal mutable default.

    The returned source is a candidate snapshot only. It is never written or run.
    """
    if not isinstance(source, str) or not source:
        raise ValueError("Source must be a non-empty string.")
    if not isinstance(line, int) or isinstance(line, bool) or line < 1:
        raise ValueError("A positive function definition line is required.")

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise ValueError("Original source must parse before drafting.") from exc

    matches = [
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.lineno == line
    ]
    if len(matches) != 1:
        raise ValueError("Line must identify exactly one function definition.")

    function = matches[0]
    if not function.body or function.body[0].lineno == function.lineno:
        raise ValueError("One-line function suites are not supported.")

    first_statement = function.body[0]
    has_docstring = (
        isinstance(first_statement, ast.Expr)
        and isinstance(first_statement.value, ast.Constant)
        and isinstance(first_statement.value.value, str)
    )
    if has_docstring:
        if len(function.body) < 2:
            raise ValueError("A docstring-only function has no safe insertion point.")
        insertion_statement = function.body[1]
    else:
        insertion_statement = first_statement

    positional = list(function.args.posonlyargs) + list(function.args.args)
    defaults = function.args.defaults
    default_pairs = list(zip(positional[len(positional) - len(defaults):], defaults)) if defaults else []
    default_pairs.extend(
        (arg, value) for arg, value in zip(function.args.kwonlyargs, function.args.kw_defaults)
        if value is not None
    )
    mutable = [
        (arg, value) for arg, value in default_pairs
        if isinstance(value, (ast.List, ast.Dict, ast.Set))
    ]
    if len(mutable) != 1:
        raise ValueError("Drafting supports exactly one list, dict or set literal default in the function.")
    argument, default_node = mutable[0]
    if not _literal_only(default_node):
        raise ValueError("Mutable default contains non-literal expressions; manual review is required.")

    expression = ast.get_source_segment(source, default_node)
    if not expression:
        raise ValueError("Could not recover the exact default expression.")

    encoded = source.encode("utf-8")
    default_start = _byte_offset(encoded, default_node.lineno, default_node.col_offset)
    default_end = _byte_offset(encoded, default_node.end_lineno, default_node.end_col_offset)
    insertion = _byte_offset(encoded, insertion_statement.lineno, 0)

    lines = encoded.splitlines(keepends=True)
    newline = b"\r\n" if b"\r\n" in encoded else b"\n"
    first_line = lines[insertion_statement.lineno - 1]
    indent = first_line[:insertion_statement.col_offset]
    if any(byte not in (9, 32) for byte in indent):
        raise ValueError("Unsupported indentation before the function body.")
    name = argument.arg
    block = indent + f"if {name} is None:".encode("utf-8") + newline
    block += indent + b"    " + name.encode("utf-8") + b" = " + expression.encode("utf-8") + newline

    edits = [
        (default_start, default_end, b"None"),
        (insertion, insertion, block),
    ]
    candidate = encoded
    for start, end, replacement in sorted(edits, key=lambda item: item[0], reverse=True):
        candidate = candidate[:start] + replacement + candidate[end:]
    candidate_source = candidate.decode("utf-8")
    ast.parse(candidate_source)

    return {
        "status": "draft_ready_for_human_review",
        "template": "mutable_default_to_none_guard_v1",
        "target_line": line,
        "function": function.name,
        "parameter": name,
        "original_default": expression,
        "candidate_source": candidate_source,
        "candidate_parsed": True,
        "source_written": False,
        "candidate_executed": False,
        "human_approval_required": True,
        "semantic_review_warning": (
            "An explicitly supplied None now triggers a fresh collection; "
            "review whether this behavior is acceptable before approval."
        ),
    }
}