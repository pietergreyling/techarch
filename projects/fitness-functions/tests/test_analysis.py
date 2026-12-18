"""Checks that the analysis helpers detect violations, so a green run means something."""

import ast
from pathlib import Path

from fitness.analysis import (
    build_import_graph,
    cyclomatic_complexity,
    find_cycles,
    layer_violations,
)


def make_package(root: Path, files: dict[str, str]) -> Path:
    package_dir = root / "pkg"
    for relative, source in files.items():
        path = package_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    for directory in [package_dir, *[p for p in package_dir.rglob("*") if p.is_dir()]]:
        (directory / "__init__.py").touch()
    return package_dir


def test_detects_import_that_breaks_layering(tmp_path):
    package_dir = make_package(
        tmp_path,
        {
            "domain/model.py": "from pkg.infrastructure import db\n",
            "infrastructure/db.py": "",
        },
    )
    graph = build_import_graph(package_dir)
    rules = {"domain": set(), "infrastructure": {"domain"}}
    violations = layer_violations(graph, "pkg", rules)
    assert ("pkg.domain.model", "pkg.infrastructure.db") in violations
    assert all(importer == "pkg.domain.model" for importer, _ in violations)


def test_detects_layer_without_a_rule(tmp_path):
    package_dir = make_package(
        tmp_path,
        {"domain/model.py": "", "web/views.py": "from pkg.domain import model\n"},
    )
    graph = build_import_graph(package_dir)
    violations = layer_violations(graph, "pkg", {"domain": set()})
    assert ("pkg.web.views", "pkg.domain.model") in violations


def test_resolves_relative_imports(tmp_path):
    package_dir = make_package(
        tmp_path,
        {"a/one.py": "from ..b import two\nfrom . import three\n", "a/three.py": "", "b/two.py": ""},
    )
    graph = build_import_graph(package_dir)
    assert graph["pkg.a.one"] == {"pkg.a", "pkg.a.three", "pkg.b", "pkg.b.two"}


def test_detects_indirect_cycle(tmp_path):
    package_dir = make_package(
        tmp_path,
        {
            "a.py": "import pkg.b\n",
            "b.py": "import pkg.c\n",
            "c.py": "import pkg.a\n",
            "d.py": "import pkg.a\n",
        },
    )
    assert find_cycles(build_import_graph(package_dir)) == [["pkg.a", "pkg.b", "pkg.c"]]


def test_counts_decision_points():
    source = """
def f(items, flag):
    for item in items:
        if item and flag:
            return item
        elif item is None:
            continue
    return [x for x in items if x]
"""
    function = ast.parse(source).body[0]
    # 1 + for + if + "and" + elif + comprehension + comprehension "if"
    assert cyclomatic_complexity(function) == 7
