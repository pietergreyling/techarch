## Architecture Fitness Functions Experiments

This experiment shows architecture fitness functions working on a small Python
application. Everything here uses the Python standard library, plus `pytest` to
run the checks.

### What a fitness function is

*Building Evolutionary Architectures* defines an architectural fitness function
as any mechanism that provides an objective integrity assessment of some
architecture characteristic. In practice it is an automated check that answers
one question about the architecture with a pass or a fail.

A unit test asks "does this feature behave correctly?". A fitness function asks
"does the system still have the shape we decided it should have?". Architecture
decisions such as "the domain must not depend on the database" are easy to state
and easy to erode one commit at a time. A fitness function turns the decision
into something that is checked on every change, so drift is caught when it
happens and not months later in a review.

### How a fitness function works

Every fitness function has the same three parts:

1. **A characteristic** that matters to the architecture, such as layering,
   coupling, complexity, performance or security.
2. **A measurement** that turns the characteristic into data. Here the
   measurements come from static analysis of the source code.
3. **A threshold or rule** that the measurement is judged against, which gives
   an objective pass or fail.

The book also classifies fitness functions along a few dimensions:

| Dimension | Options | In this experiment |
| --- | --- | --- |
| Scope | *Atomic* checks one characteristic in isolation. *Holistic* checks several together. | Atomic |
| Cadence | *Triggered* runs on an event such as a commit. *Continual* runs constantly, such as production monitoring. | Triggered |
| Result | *Static* has a fixed threshold. *Dynamic* shifts with context, such as load. | Static |
| Invocation | *Automated* or *manual*. | Automated |

Together, a system's fitness functions describe the architecture it is meant to
keep. When one fails there are two honest responses: fix the code, or decide the
architecture should change and update the rule on purpose.

### What is in this folder

| Path | Purpose |
| --- | --- |
| `sample_app/` | The subject: a small layered application with `domain`, `application` and `infrastructure` layers. |
| `fitness/analysis.py` | The measurements: import graph, cycle detection, layer rules, cyclomatic complexity and module size. |
| `tests/test_fitness_functions.py` | The fitness functions: each test applies a rule or threshold to one measurement. |
| `tests/test_analysis.py` | Tests of the measurements themselves, proving they detect violations. |

### The fitness functions

| Fitness function | Characteristic | Measurement | Rule |
| --- | --- | --- | --- |
| `test_layers_only_depend_inwards` | Layering | Imports between layers, read from the syntax tree of each module | `domain` imports no other layer. `application` may import `domain`. `infrastructure` may import both. |
| `test_no_cyclic_dependencies` | Coupling | Strongly connected components of the import graph | No group of modules may import each other, directly or indirectly. |
| `test_functions_stay_simple` | Maintainability | Approximate cyclomatic complexity of every function | No function above 10. |
| `test_modules_stay_small` | Maintainability | Lines per module | No module above 300 lines. |

The rules and thresholds are constants at the top of
`tests/test_fitness_functions.py`.

### Running them

From this folder:

```
pip install -r requirements.txt
pytest
```

### Seeing one fail

Add this line to `sample_app/domain/order.py`, which makes the domain depend on
the infrastructure:

```python
from sample_app.infrastructure import order_repository
```

Run `pytest` again. Two fitness functions fail and name the offending modules:
the layering rule is broken, and the new import also closes a dependency cycle.

```
AssertionError: Imports that break the layering rules:
  sample_app.domain.order -> sample_app.infrastructure
  sample_app.domain.order -> sample_app.infrastructure.order_repository

AssertionError: Modules that import each other:
  sample_app.application.place_order <-> sample_app.domain.order <-> sample_app.infrastructure.order_repository
```

Remove the line to return to a passing state.

### Limits

- The analysis is static. It reads `import` statements, so imports made
  dynamically at run time are not seen.
- The complexity figure is an approximation of McCabe's measure, and nested
  functions count towards the function that contains them.
- All four functions are atomic, triggered and static. Holistic and continual
  fitness functions, such as performance under load, are not covered yet.
