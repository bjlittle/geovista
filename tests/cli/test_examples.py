# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for the ``geovista examples`` command."""

from __future__ import annotations

import importlib
from types import ModuleType, SimpleNamespace

from click.testing import CliRunner
import pytest

from geovista.cli import EXAMPLES, _groups, main

PREFIX = "geovista.examples."


@pytest.fixture
def ran(mocker):
    """Stub each example module, and return the scripts whose main ran, in order."""
    scripts: list[str] = []
    real = importlib.import_module

    def stub(name: str, package: str | None = None) -> ModuleType | SimpleNamespace:
        if not name.startswith(PREFIX):
            return real(name, package)
        script = name.removeprefix(PREFIX)

        def run() -> None:
            scripts.append(script)
            if script == "broken":
                msg = "missing optional dependency"
                raise ImportError(msg)

        return SimpleNamespace(__doc__=f"doc of {script}", main=run)

    mocker.patch("geovista.cli.importlib.import_module", side_effect=stub)
    return scripts


@pytest.mark.parametrize("args", [["--all"], ["--run", "all"]])
def test_run_all(ran, args):
    """Test every example runs in order, each counted out of all of them."""
    result = CliRunner().invoke(main, ["examples", *args])
    assert result.exit_code == 0, result.output
    scripts = EXAMPLES[1:]
    assert ran == scripts
    assert f"Running example {scripts[0]!r} (1 of {len(scripts)}) ..." in result.output
    assert "All done!" in result.output


def test_run_group(ran):
    """Test only the examples of a group run, each counted out of the group."""
    group = _groups()[1]
    scripts = [script for script in EXAMPLES[1:] if script.startswith(group)]
    result = CliRunner().invoke(main, ["examples", "--run-group", group])
    assert result.exit_code == 0, result.output
    assert ran == scripts
    expected = f"Running {group!r} example {scripts[-1]!r} ({len(scripts)} of"
    assert f"{expected} {len(scripts)}) ..." in result.output


def test_verbose(ran):
    """Test --verbose prints the docstring of each example before it runs."""
    group = _groups()[1]
    result = CliRunner().invoke(main, ["examples", "--run-group", group, "-v"])
    assert result.exit_code == 0, result.output
    assert all(f"doc of {script}" in result.output for script in ran)


def test_import_error(ran, mocker):
    """Test an ImportError from an example warns, and the rest still run."""
    mocker.patch("geovista.cli.EXAMPLES", [EXAMPLES[0], "broken", "fine"])
    with pytest.warns(UserWarning, match="missing optional dependency"):
        result = CliRunner().invoke(main, ["examples", "--all"])
    assert result.exit_code == 0, result.output
    assert ran == ["broken", "fine"]
