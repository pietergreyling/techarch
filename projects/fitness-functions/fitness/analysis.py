"""Static analysis of a Python package, using only the standard library.

Each helper measures one architectural characteristic. The fitness functions in
``tests/test_fitness_functions.py`` turn those measurements into pass/fail checks.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

ImportGraph = dict[str, set[str]]


def discover_modules(package_dir: Path) -> dict[str, Path]:
    """Map dotted module names to files for every module in the package."""
    package_dir = Path(package_dir)
    modules: dict[str, Path] = {}
    for path in sorted(package_dir.rglob("*.py")):
        parts = list(path.relative_to(package_dir.parent).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        modules[".".join(parts)] = path
    return modules


def _resolve_relative(module: str, is_package: bool, level: int, target: str | None) -> str:
    base = module.split(".") if is_package else module.split(".")[:-1]
    if level > 1:
        base = base[: len(base) - (level - 1)]
    return ".".join(base + ([target] if target else []))


def _imported_names(tree: ast.AST, module: str, is_package: bool) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            source = (
                _resolve_relative(module, is_package, node.level, node.module)
                if node.level
                else node.module or ""
            )
            names.add(source)
            # "from pkg import sub" may import a submodule rather than a name.
            names.update(f"{source}.{alias.name}" for alias in node.names)
    return names


def build_import_graph(package_dir: Path) -> ImportGraph:
    """Return which modules of the package import which other modules of the package."""
    modules = discover_modules(package_dir)
    graph: ImportGraph = {name: set() for name in modules}
    for name, path in modules.items():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for imported in _imported_names(tree, name, path.name == "__init__.py"):
            if imported in modules and imported != name:
                graph[name].add(imported)
    return graph


def find_cycles(graph: ImportGraph) -> list[list[str]]:
    """Return every group of modules that import each other, directly or indirectly.

    Uses Tarjan's strongly connected components algorithm.
    """
    index: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    cycles: list[list[str]] = []

    def visit(node: str) -> None:
        index[node] = lowlink[node] = len(index)
        stack.append(node)
        on_stack.add(node)
        for neighbour in sorted(graph.get(node, ())):
            if neighbour not in index:
                visit(neighbour)
                lowlink[node] = min(lowlink[node], lowlink[neighbour])
            elif neighbour in on_stack:
                lowlink[node] = min(lowlink[node], index[neighbour])
        if lowlink[node] == index[node]:
            component: list[str] = []
            while True:
                member = stack.pop()
                on_stack.discard(member)
                component.append(member)
                if member == node:
                    break
            if len(component) > 1:
                cycles.append(sorted(component))

    for node in sorted(graph):
        if node not in index:
            visit(node)
    return sorted(cycles)


def layer_of(module: str, package: str) -> str | None:
    """Return the layer (first sub-package) a module belongs to, if any."""
    parts = module.split(".")
    if parts[0] != package or len(parts) < 2:
        return None
    return parts[1]


def layer_violations(
    graph: ImportGraph, package: str, allowed: dict[str, set[str]]
) -> list[tuple[str, str]]:
    """Return (importer, imported) pairs that break the layering rules.

    ``allowed`` maps each layer to the other layers it may import from. A layer
    may always import from itself. Modules in a layer missing from ``allowed``
    are reported too, so a new layer cannot appear without a rule.
    """
    violations: list[tuple[str, str]] = []
    for importer, imports in graph.items():
        source = layer_of(importer, package)
        if source is None:
            continue
        for imported in imports:
            target = layer_of(imported, package)
            if target is None or target == source:
                continue
            if target not in allowed.get(source, set()):
                violations.append((importer, imported))
    return sorted(violations)


@dataclass(frozen=True)
class FunctionComplexity:
    module: str
    name: str
    line: int
    complexity: int


_BRANCHES = (
    ast.If,
    ast.IfExp,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.ExceptHandler,
    ast.Assert,
    ast.match_case,
)


def cyclomatic_complexity(function: ast.AST) -> int:
    """Approximate McCabe complexity: one, plus one per decision point.

    Nested functions count towards the function that contains them.
    """
    complexity = 1
    for node in ast.walk(function):
        if isinstance(node, _BRANCHES):
            complexity += 1
        elif isinstance(node, ast.BoolOp):
            complexity += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            complexity += 1 + len(node.ifs)
    return complexity


def function_complexities(package_dir: Path) -> list[FunctionComplexity]:
    """Measure the complexity of every function and method in the package."""
    results: list[FunctionComplexity] = []
    for module, path in discover_modules(package_dir).items():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                results.append(
                    FunctionComplexity(module, node.name, node.lineno, cyclomatic_complexity(node))
                )
    return results


def module_line_counts(package_dir: Path) -> dict[str, int]:
    """Count the lines in each module of the package."""
    return {
        module: len(path.read_text(encoding="utf-8").splitlines())
        for module, path in discover_modules(package_dir).items()
    }
