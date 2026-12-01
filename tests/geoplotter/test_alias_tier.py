# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for :meth:`geovista.geoplotter.GeoPlotterBase.alias_tier`."""

from __future__ import annotations

import pytest

from geovista.geoplotter import GeoPlotter

#: A refusal names the tiers, by their own names (layers spec §4.1).
NAMED = r"'subsurface', 'base', 'data', 'lines', 'labels'"


def test_alias():
    """Test an alias names its tier.

    Holds layers spec §2 decision 4.
    """
    plotter = GeoPlotter()
    plotter.alias_tier("sea", "base")
    assert plotter._tier("sea") == "base"
    assert dict(plotter.tier_aliases) == {"sea": "base"}


def test_alias_of_an_alias():
    """Test an alias of an alias names the same tier, reported by its own name.

    Holds layers spec §2 decision 4.
    """
    plotter = GeoPlotter()
    plotter.alias_tier("sea", "base")
    plotter.alias_tier("ocean", "sea")
    assert plotter._tier("ocean") == "base"
    assert dict(plotter.tier_aliases) == {"sea": "base", "ocean": "base"}


def test_unknown_name_refused():
    """Test a name that is neither a tier nor an alias is refused, naming the tiers.

    Holds layers spec §2 decision 4.
    """
    with pytest.raises(ValueError, match=NAMED):
        _ = GeoPlotter()._tier("magma")


@pytest.mark.parametrize(
    ("alias", "tier", "match"), [("data", "base", "is a tier"), ("sea", "magma", NAMED)]
)
def test_refused(alias, tier, match):
    """Test an alias is refused a tier's name, or a tier that is not one."""
    plotter = GeoPlotter()
    with pytest.raises(ValueError, match=match):
        plotter.alias_tier(alias, tier)
    assert dict(plotter.tier_aliases) == {}
