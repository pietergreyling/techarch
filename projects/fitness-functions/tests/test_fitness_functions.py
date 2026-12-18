"""Architecture fitness functions for ``sample_app``.

Each test guards one architectural characteristic. A failure means the code has
drifted from the intended architecture, not that a feature is broken.
"""

from pathlib import Path

import pytest

from fitness.analysis import (
    build_import_graph,
    find_cycles,
    function_complexities,
    layer_violations,
    module_line_counts,
)

PACKAGE = "sample_app"
PACKAGE_DIR = Path(__file__).resolve().parent.parent / PACKAGE

# Dependencies point inwards: infrastructure -> application -> domain.
ALLOWED_LAYER_IMPORTS = {
    "domain": set(),
    "application": {"domain"},
    "infrastructure": {"application", "domain"},
}
MAX_CYCLOMATIC_COMPLEXITY = 10
MAX_MODULE_LINES = 300


@pytest.fixture(scope="module")
def import_graph():
    return build_import_graph(PACKAGE_DIR)


def test_layers_only_depend_inwards(import_graph):
    violations = layer_violations(import_graph, PACKAGE, ALLOWED_LAYER_IMPORTS)
    assert not violations, "Imports that break the layering rules:\n" + "\n".join(
        f"  {importer} -> {imported}" for importer, imported in violations
    )


def test_no_cyclic_dependencies(import_graph):
    cycles = find_cycles(import_graph)
    assert not cycles, "Modules that import each other:\n" + "\n".join(
        "  " + " <-> ".join(cycle) for cycle in cycles
    )


def test_functions_stay_simple():
    too_complex = [
        f for f in function_complexities(PACKAGE_DIR) if f.complexity > MAX_CYCLOMATIC_COMPLEXITY
    ]
    assert not too_complex, (
        f"Functions above complexity {MAX_CYCLOMATIC_COMPLEXITY}:\n"
        + "\n".join(f"  {f.module}.{f.name} (line {f.line}): {f.complexity}" for f in too_complex)
    )


def test_modules_stay_small():
    too_long = {
        module: lines
        for module, lines in module_line_counts(PACKAGE_DIR).items()
        if lines > MAX_MODULE_LINES
    }
    assert not too_long, f"Modules above {MAX_MODULE_LINES} lines: {too_long}"
