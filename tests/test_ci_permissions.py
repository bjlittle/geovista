# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Tests that no workflow grants its jobs a permission at the top level.

Every workflow sets ``permissions: {}`` at the top, so that each job starts
with no access, and grants what it needs in its own ``permissions`` block. A
grant at the top reaches every job of the workflow, including one added later,
and a workflow with no top-level block hands any job without one of its own the
repository's default token. SPEC 8 asks for this, and the OpenSSF Scorecard's
Token-Permissions check scores it (#3059, #3073).

"""

from __future__ import annotations

from pathlib import Path
import sys

import pytest
import yaml

#: The section of the repository checks page that documents this check.
CHECK = "token-permissions"

#: The workflows, as GitHub reads them.
WORKFLOWS = Path(__file__).parents[1] / ".github" / "workflows"


def _workflows(directory: Path) -> list[Path]:
    """Return the workflows in the directory, under either suffix GitHub reads."""
    return sorted([*directory.glob("*.yml"), *directory.glob("*.yaml")])


def _granting(directory: Path) -> list[str]:
    """Return the workflows in the directory whose top level is not ``{}``."""
    return [
        path.name
        for path in _workflows(directory)
        if yaml.safe_load(path.read_text(encoding="utf-8")).get("permissions") != {}
    ]


def test_every_workflow_grants_nothing_at_the_top_level():
    """Each workflow leaves its permissions to its jobs."""
    assert _workflows(WORKFLOWS), f"no workflows found in {WORKFLOWS}"
    granting = _granting(WORKFLOWS)

    assert not granting, (
        f"set 'permissions: {{}}' at the top of {', '.join(granting)}, and grant "
        "each job what it needs in its own 'permissions' block"
    )


@pytest.mark.parametrize(
    "top",
    [
        "",
        "permissions: read-all\n",
        "permissions: write-all\n",
        "permissions:\n  contents: read\n",
        "permissions:\n  issues: write\n",
        "permissions:\n",
    ],
    ids=["absent", "read-all", "write-all", "read", "write", "null"],
)
def test_a_workflow_granting_at_the_top_level_is_found(tmp_path, top):
    """A top level that is anything but ``{}`` is named, a read grant too."""
    job = "jobs:\n  job:\n    runs-on: ubuntu-latest\n    steps:\n      - run: 'true'\n"
    (tmp_path / "granting.yaml").write_text(f"on: push\n{top}{job}", encoding="utf-8")

    assert _granting(tmp_path) == ["granting.yaml"]


def test_a_workflow_granting_per_job_passes(tmp_path):
    """A job may grant what it needs beneath an empty top level."""
    (tmp_path / "per-job.yml").write_text(
        "on: push\npermissions: {}\njobs:\n  job:\n    runs-on: ubuntu-latest\n"
        "    permissions:\n      issues: write\n    steps:\n      - run: 'true'\n",
        encoding="utf-8",
    )

    assert _granting(tmp_path) == []


@pytest.mark.parametrize("name", ["valid.yml", "valid.yaml"])
def test_the_gate_reads_a_workflow_under_either_suffix(tmp_path, monkeypatch, name):
    """GitHub reads both suffixes, so the gate counts and checks both."""
    (tmp_path / name).write_text(
        "on: push\npermissions: {}\njobs:\n  job:\n    runs-on: ubuntu-latest\n"
        "    steps:\n      - run: 'true'\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(sys.modules[__name__], "WORKFLOWS", tmp_path)

    test_every_workflow_grants_nothing_at_the_top_level()


def test_the_gate_fails_where_there_is_no_workflow(tmp_path, monkeypatch):
    """A directory with no workflow fails, rather than passing with none checked."""
    monkeypatch.setattr(sys.modules[__name__], "WORKFLOWS", tmp_path)

    with pytest.raises(AssertionError, match="no workflows found"):
        test_every_workflow_grants_nothing_at_the_top_level()
