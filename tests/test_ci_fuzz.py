# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Tests of the fuzzing of the property tests (fuzz spec §2 decisions 2, 5 and 6)."""

from __future__ import annotations

from pathlib import Path
import tomllib

#: The repository root.
ROOT = Path(__file__).parents[1]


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
