"""Read-only dependency graph and simple taint-flow hints."""
from __future__ import annotations
import ast
from pathlib import Path
from typing import Any

def _name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return ""

class _Collector(ast.NodeVisitor):
    def __init__(self, module: str):
        self.module = module
        self.scope: list[str] = []
        self.functions: list[dict[str, Any]] = []
        self.calls: list[dict[str, Any]] = []
    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.scope.append(node.name)
        for child in node.body: self.visit(child)
        self.scope.pop()
    def _function(self, node):
        ident = ".".join([self.module, *self.scope, node.name])
        self.functions.append({"id": ident, "name": node.name, "module": self.module, "line": node.lineno})
        self.scope.append(node.name)
        for child in node.body: self.visit(child)
        self.scope.pop()
    visit_FunctionDef = _function
    visit_AsyncFunctionDef = _function
    def visit_Call(self, node: ast.Call) -> None:
        if self.scope:
            self.calls.append({"caller": ".".join([self.module, *self.scope]), "callee": _name(node.func), "line": node.lineno})
        self.generic_visit(node)

class _Flow(ast.NodeVisitor):
    SOURCES = {"input", "request.args.get", "request.form.get", "request.get_json"}
    SINKS = {"eval", "exec", "os.system", "os.popen", "subprocess.run", "subprocess.call", "subprocess.Popen", "cursor.execute", "connection.execute"}
    def __init__(self, module: str, function: str):
        self.module, self.function = module, function
        self.tainted: set[str] = set()
        self.findings: list[dict[str, Any]] = []
    def source(self, node):
        return isinstance(node, ast.Call) and _name(node.func) in self.SOURCES
    def tainted_expr(self, node):
        for child in ast.walk(node):
            if isinstance(child, ast.Name) and child.id in self.tainted:
                return True
            if isinstance(child, ast.Attribute):
                name = _name(child)
                if name and name in self.tainted:
                    return True
        return False
    def visit_Assign(self, node):
        tainted = self.source(node.value) or self.tainted_expr(node.value)
        for target in node.targets:
            if isinstance(target, ast.Name):
                if tainted: self.tainted.add(target.id)
                else: self.tainted.discard(target.id)
        self.visit(node.value)
    def visit_AnnAssign(self, node):
        if node.value is not None:
            target_name = _name(node.target)
            tainted = self.source(node.value) or self.tainted_expr(node.value)
            if target_name:
                if tainted: self.tainted.add(target_name)
                else: self.tainted.discard(target_name)
            self.visit(node.value)
    def visit_Call(self, node: ast.Call):
        sink = _name(node.func)
        args = list(node.args) + [kw.value for kw in node.keywords]
        if sink in self.SINKS and any(self.source(arg) or self.tainted_expr(arg) for arg in args):
            self.findings.append({
                "rule_id": "possible_untrusted_data_to_sensitive_sink",
                "severity": "high" if sink in {"eval", "exec", "os.system", "os.popen", "subprocess.run", "subprocess.call", "subprocess.Popen"} else "medium",
                "confidence": "low", "path": self.module.replace(".", "/") + ".py",
                "function": self.function, "line": node.lineno, "sink": sink,
                "message": "A value resembling external input may reach a sensitive operation in this function.",
                "manual_review_required": True,
            })
        self.generic_visit(node)
    def visit_FunctionDef(self, node): return
    def visit_AsyncFunctionDef(self, node): return

def build_code_graph(root: str | Path, file_records: list[dict[str, Any]]) -> dict[str, Any]:
    project_root = Path(root).resolve()
    trees = {}
    modules = []
    for record in file_records:
        if record.get("status") != "parsed": continue
        path = record.get("path", "")
        module = path[:-3].replace("/", ".") if path.endswith(".py") else path.replace("/", ".")
        if module.endswith(".__init__"): module = module[:-9]
        try: tree = ast.parse((project_root / path).read_text(encoding="utf-8"), filename=path)
        except (OSError, UnicodeDecodeError, SyntaxError): continue
        trees[module] = (path, tree)
        modules.append({"id": module, "path": path})
    collectors = []
    flow_findings = []
    for module, (_, tree) in trees.items():
        collector = _Collector(module)
        collector.visit(tree)
        collectors.append(collector)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                flow = _Flow(module, node.name)
                for statement in node.body: flow.visit(statement)
                flow_findings.extend(flow.findings)
    defs = [item for c in collectors for item in c.functions]
    calls = [item for c in collectors for item in c.calls]
    by_name = {}
    for item in defs: by_name.setdefault(item["name"], []).append(item["id"])
    edges = set()
    for call in calls:
        short = call["callee"].split(".")[-1]
        matches = by_name.get(short, [])
        if len(matches) == 1: edges.add((call["caller"], matches[0], call["line"]))
    module_edges = set()
    for module, (_, tree) in trees.items():
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                target = node.module
                if target in trees: module_edges.add((module, target))
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in trees: module_edges.add((module, alias.name))
    return {
        "graph_mode": "static_best_effort_ast",
        "module_nodes": sorted(modules, key=lambda x: x["id"]),
        "module_edges": [{"from": a, "to": b} for a, b in sorted(module_edges)],
        "function_nodes": sorted(defs, key=lambda x: x["id"]),
        "function_call_edges": [{"from": a, "to": b, "line": line} for a, b, line in sorted(edges)],
        "flow_findings": sorted(flow_findings, key=lambda x: (x["path"], x["line"])),
        "graph_limitations": [
            "Dynamic imports, reflection, callbacks, decorators and runtime dispatch are not resolved.",
            "Function call matching is best-effort; ambiguous names are omitted.",
            "Data-flow checks are intraprocedural and track simple assignments only; aliases, containers, return values, interprocedural flow and sanitizers are not modeled.",
            "Findings are review hints, not proof of a vulnerability; no finding does not prove safety.",
        ],
    }
