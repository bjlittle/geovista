# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""What the property tests cover, and how they run (fuzz spec §2 decisions 3 and 8)."""

from __future__ import annotations

import ast
import os
from pathlib import Path
import re
import subprocess
import sys

from hypothesis import settings

#: This directory.
HERE = Path(__file__).parent

#: The repository root, where ``pytest`` runs.
ROOT = HERE.parents[1]

#: The modules of this directory that hold no property.
NOT_PROPERTIES = ("test_checks.py", "test_strategies.py", "test_suite.py")

#: The targets of the properties, by the module that holds them
#: (fuzz spec §2 decision 8). ``crs.from_wkt`` is left out, as PROJ's parser is
#: fuzzed elsewhere.
TARGETS: dict[str, tuple[str, ...]] = {
    "test_bridge.py": ("from_points", "from_1d", "from_2d", "from_unstructured"),
    "test_geodesic.py": ("bbox", "panel", "wedge", "npoints", "npoints_by_idx", "line"),
}

#: The two properties of each target (fuzz spec §2 decision 1).
KINDS = ("any_input", "valid_input")

#: The property run on CI and locally, to compare the examples each draws.
NODE = "tests/properties/test_geodesic.py::test_npoints_any_input"

#: The variables that tell Hypothesis it runs on GitHub Actions.
CI_VARIABLES = ("CI", "GITHUB_ACTIONS", "TF_BUILD")

#: What starts each example in verbose output, "Trying example" at the floor and
#: "Test case" in later releases.
EXAMPLE = re.compile(r"(?:Trying example|Test case): ")


def _decorators(node: ast.FunctionDef) -> set[str]:
    """Return the names of the decorators of a function.

    Parameters
    ----------
    node : FunctionDef
        The function.

    Returns
    -------
    set of str
        The names, as ``given`` for both ``@given(...)`` and ``@hypothesis.given``.

    """
    names = set()
    for decorator in node.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        if isinstance(target, ast.Attribute):
            names.add(target.attr)
        elif isinstance(target, ast.Name):
            names.add(target.id)
    return names


def _properties() -> dict[str, dict[str, set[str]]]:
    """Return the properties of each module, with the names of their decorators.

    A property is a function named for one of :data:`KINDS`. Each module is parsed
    from its source, so none is imported.

    Returns
    -------
    dict
        The properties of each module, by the module's name.

    """
    found = {}
    for path in sorted(HERE.glob("test_*.py")):
        if path.name in NOT_PROPERTIES:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        found[path.name] = {
            node.name: _decorators(node)
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name.endswith(KINDS)
        }
    return found


def _examples(env: dict[str, str], *args: str) -> list[str]:
    """Run :data:`NODE` in a subprocess, and return the examples it tried.

    Parameters
    ----------
    env : dict
        The environment of the run.
    *args : str
        More arguments for ``pytest``.

    Returns
    -------
    list of str
        Each example tried, in order, each from its name to the bracket that
        closes it.

    """
    command = [sys.executable, "-m", "pytest", NODE, "-q", "-s"]
    command.extend(["--hypothesis-verbosity=verbose", *args])
    result = subprocess.run(  # noqa: S603
        command, capture_output=True, check=False, cwd=ROOT, env=env, text=True
    )
    assert result.returncode == 0, result.stdout + result.stderr
    examples = EXAMPLE.split(result.stdout)[1:]
    return [example[: example.index("\n)") + 2] for example in examples]


def test_every_target_has_both_properties():
    """Each target has both properties, as Hypothesis tests, and no more (#3079)."""
    expected = {
        name: {f"test_{target}_{kind}" for target in targets for kind in KINDS}
        for name, targets in TARGETS.items()
    }
    found = {
        name: {fn for fn, decorators in properties.items() if "given" in decorators}
        for name, properties in _properties().items()
    }
    assert found == expected


def test_no_property_sets_its_own_settings():
    """A property takes its settings from the profile, so ci derandomises it."""
    found = {
        (name, fn)
        for name, properties in _properties().items()
        for fn, decorators in properties.items()
        if "settings" in decorators
    }
    assert not found


def test_a_ci_run_is_reproduced_locally():
    """A run on CI draws the examples that --hypothesis-profile=ci draws locally.

    So a failure on CI is reproduced locally (fuzz spec §2 decision 3).
    """
    ci = {**os.environ, "CI": "true"}
    local = {k: v for k, v in os.environ.items() if k not in CI_VARIABLES}

    on_ci = _examples(ci)
    reproduced = _examples(local, "--hypothesis-profile=ci")

    assert on_ci
    assert reproduced == on_ci


def test_the_deadline_is_off():
    """No profile the properties run under has a deadline, so none flakes."""
    assert settings.default.deadline is None
