# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Tests of the fuzzing of the property tests (fuzz spec §2 decisions 2, 5 and 6)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys
import tomllib
from typing import TYPE_CHECKING

import pytest

from tests.properties.test_suite import NOT_PROPERTIES

if TYPE_CHECKING:
    from types import ModuleType

#: The repository root.
ROOT = Path(__file__).parents[1]

#: The harness that fuzzes the properties (fuzz spec §4.5).
HARNESS = ROOT / "fuzz" / "harness.py"

#: What ``pytest`` prints of a property that failed: the code around the failure,
#: then its error lines, the failing case among them.
FAILED = """\
tests/properties/test_geodesic.py:209: in test_npoints_valid_input
    no_nan(lats)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

values = (90.0,)

>       assert not (np.asarray(values, dtype=float) > 45).any(), "broken"
E       AssertionError: broken
E       Failing test case: test_npoints_valid_input(
E           ends=(180.0, 90.0, 180.0, 90.0),
E           include_start=False,
E       )
E       Draw 1 (npts): 1

tests/properties/checks.py:99: AssertionError
Results (0.88s):
         1 failed
"""


def _pixi() -> dict:
    """Return the manifest's ``pixi`` table."""
    with (ROOT / "pyproject.toml").open("rb") as fh:
        return tomllib.load(fh)["tool"]["pixi"]


def test_the_fuzz_environment():
    """Atheris comes from PyPI alone, into the environments that fuzz.

    fuzz spec §2 decision 5: the ``fuzz`` feature takes ``atheris`` from PyPI, as
    conda-forge has only 3.0.0, and no pip extra names it.

    """
    pixi = _pixi()
    fuzz = pixi["feature"]["fuzz"]
    assert "atheris" in fuzz["pypi-dependencies"]
    assert "atheris" not in fuzz.get("dependencies", {})
    for path in sorted((ROOT / "requirements").glob("pypi-*.txt")):
        assert "atheris" not in path.read_text(), f"{path.name} names atheris"
    for name in ("fuzz", "geovista"):
        assert "fuzz" in pixi["environments"][name]["features"], name


@pytest.fixture(scope="module")
def harness() -> ModuleType:
    """Load the harness from its path, as nothing imports it as a module."""
    spec = importlib.util.spec_from_file_location("harness", HARNESS)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _collected() -> list[str]:
    """Return the node ids ``pytest`` collects from the property modules.

    ``-qq`` lists them one to a line, as ``addopts`` passes ``-v``.

    """
    modules = [
        str(path.relative_to(ROOT))
        for path in sorted((ROOT / "tests" / "properties").glob("test_*.py"))
        if path.name not in NOT_PROPERTIES
    ]
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "pytest", "--collect-only", "-qq", *modules],
        capture_output=True,
        check=True,
        cwd=ROOT,
        text=True,
    )
    return sorted(line for line in result.stdout.split("\n") if "::" in line)


def test_the_harness_fuzzes_every_property(harness):
    """The harness fuzzes each property that ``pytest`` collects, and no other test.

    fuzz spec §2 decision 2: Atheris fuzzes the property tests themselves, so a
    new one is fuzzed with no change to the harness. A property ``pytest``
    collects as parametrized has no node id the harness can fuzz, and fails here.

    """
    collected = _collected()
    assert len(collected) == 20
    assert harness.targets() == collected


def test_the_unit_tests_never_import_atheris(harness):
    """Listing the properties leaves ``atheris`` unimported (fuzz spec §4.5)."""
    harness.targets()
    assert "atheris" not in sys.modules


def test_scorecard_finds_atheris():
    """A file of ``fuzz/`` imports Atheris, which Scorecard counts (fuzz spec §3.4)."""
    assert any(
        "import atheris" in path.read_text() for path in (ROOT / "fuzz").glob("*.py")
    )


def test_every_property_runs_outside_pytest(harness):
    """Each property runs from bytes alone, as the fuzzer hands it its input.

    A property that takes a fixture fails here, as nothing outside ``pytest``
    supplies one (fuzz spec §4.3).

    """
    for node in harness.targets():
        fuzz = harness.load(node).hypothesis.fuzz_one_input
        for buffer in (b"", bytes(256), b"\xff" * 256):
            fuzz(buffer)


def test_the_budgets(harness):
    """A weekly run fuzzes for a time from a random seed, a pull request for inputs.

    fuzz spec §2 decision 5: 120 seconds a property each week, and 2,000 inputs from
    seed 1 on a pull request, whose result then never varies.

    """
    assert harness.flags([]) == ["-max_total_time=120"]
    assert harness.flags(["--runs", "2000"]) == ["-runs=2000", "-seed=1"]


def test_the_report_keeps_the_smallest_example(harness):
    """The report keeps the error and the failing case, and nothing else.

    fuzz spec §2 decision 6: a failure is shown by its shrunk example.

    """
    assert harness.smallest(FAILED, 1) == (
        "AssertionError: broken\n"
        "Failing test case: test_npoints_valid_input(\n"
        "    ends=(180.0, 90.0, 180.0, 90.0),\n"
        "    include_start=False,\n"
        ")\n"
        "Draw 1 (npts): 1"
    )


@pytest.mark.parametrize(
    ("output", "code", "says"),
    [
        ("", -11, "signal 11"),
        ("Results (0.88s):\n         1 passed\n", 0, "did not fail"),
        ("ERROR: file or directory not found\n", 4, "exited 4"),
    ],
)
def test_the_report_names_a_failure_it_cannot_shrink(harness, output, code, says):
    """A replay that shows no failure is reported as one, with how it ended."""
    assert says in harness.smallest(output, code)
