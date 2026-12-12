# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Tests of what the unit tests of ``ci-tests.yml`` collect."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

#: The repository root, where ``ci-tests.yml`` runs ``pytest``.
ROOT = Path(__file__).parents[1]

#: The property tests (fuzz spec §4.3).
PROPERTIES = ROOT / "tests" / "properties"


def test_the_unit_tests_collect_the_properties():
    """CI runs every property module on each pull request (fuzz spec §2 decision 3).

    The modules are read from the collection of the ``not image`` job, so that an
    ignore, a ``norecursedirs`` or a marker that drops one fails here, where a test
    under ``tests/properties`` would be dropped with it.
    """
    command = [sys.executable, "-m", "pytest", "--collect-only", "-qq"]
    command.extend(["-m", "not image"])
    result = subprocess.run(  # noqa: S603
        command, capture_output=True, check=False, cwd=ROOT, text=True
    )
    assert result.returncode == 0, result.stdout + result.stderr
    collected = {line.partition("::")[0] for line in result.stdout.splitlines()}
    expected = {
        path.relative_to(ROOT).as_posix() for path in PROPERTIES.glob("test_*.py")
    }
    assert expected
    assert expected <= collected
