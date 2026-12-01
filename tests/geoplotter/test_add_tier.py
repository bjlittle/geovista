# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for :meth:`geovista.geoplotter.GeoPlotterBase.add_tier`."""

from __future__ import annotations

import pytest

from geovista.geoplotter import GeoPlotter

#: A refusal names the tiers, by their own names (layers spec §4.1).
NAMED = r"'subsurface', 'base', 'data', 'lines', 'labels'"


def test_above():
    """Test a tier is inserted above another.

    Holds layers spec §2 decision 4.
    """
    plotter = GeoPlotter()
    plotter.add_tier("ice", above="base")
    assert plotter.tiers == ("subsurface", "base", "ice", "data", "lines", "labels")


def test_below():
    """Test a tier is inserted below another.

    Holds layers spec §2 decision 4.
    """
    plotter = GeoPlotter()
    plotter.add_tier("ice", below="data")
    assert plotter.tiers == ("subsurface", "base", "ice", "data", "lines", "labels")


def test_names_an_alias():
    """Test a neighbour named by an alias is its tier."""
    plotter = GeoPlotter()
    plotter.alias_tier("sea", "base")
    plotter.add_tier("ice", above="sea")
    assert plotter.tiers == ("subsurface", "base", "ice", "data", "lines", "labels")


@pytest.mark.parametrize(
    ("name", "kwargs", "match"),
    [
        ("data", {"above": "base"}, "already"),
        ("sea", {"above": "base"}, "already"),
        ("ice", {"above": "base", "below": "data"}, "one of"),
        ("ice", {}, "one of"),
        ("ice", {"above": "magma"}, NAMED),
    ],
)
def test_refused(name, kwargs, match):
    """Test a tier is refused a taken name, both or neither neighbour, or none."""
    plotter = GeoPlotter()
    plotter.alias_tier("sea", "base")
    with pytest.raises(ValueError, match=match):
        plotter.add_tier(name, **kwargs)
    assert plotter.tiers == ("subsurface", "base", "data", "lines", "labels")
