# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for :class:`geovista.geoplotter.GeoPlotterBase`."""

from __future__ import annotations

import pytest
import pyvista as pv

from geovista.geoplotter import GeoPlotter, GeoPlotterBase
from geovista.globe import Globe


def test_runtime_base_is_object():
    """The plotter base mypy sees never reaches runtime (typing spec §3.5)."""
    assert GeoPlotterBase.__bases__ == (object,)


def test_geoplotter_mro():
    """GeoPlotter still finds its own methods before pyvista's."""
    mro = GeoPlotter.__mro__

    assert mro.index(GeoPlotterBase) < mro.index(pv.Plotter)


def test_the_default_globe():
    """Test a scene is drawn on the default globe unless given another."""
    assert GeoPlotter().globe == Globe()


def test_a_given_globe():
    """Test a scene reports the globe it is given."""
    globe = Globe(render_radius=2, exaggeration=20)
    assert GeoPlotter(globe=globe).globe is globe


def test_the_globe_cannot_be_set():
    """Test the globe of a scene cannot be replaced.

    Holds heights spec §2 decision 7.
    """
    p = GeoPlotter()
    with pytest.raises(AttributeError):
        p.globe = Globe(render_radius=2)  # type: ignore[misc]


def test_a_number_is_not_a_globe():
    """Test a number given as the globe is refused."""
    with pytest.raises(TypeError, match=r"geovista\.Globe"):
        GeoPlotter(globe=2)


#: The built-in tiers, bottom to top (layers spec §2 decision 3).
TIERS = ("subsurface", "base", "data", "lines", "labels")


def test_tiers_default():
    """Test a scene has the built-in tiers, bottom to top, and no alias.

    Holds layers spec §2 decision 3.
    """
    plotter = GeoPlotter()
    assert plotter.tiers == TIERS
    assert dict(plotter.tier_aliases) == {}


def test_tiers_given():
    """Test a scene takes the whole order of its tiers at once.

    Holds layers spec §2 decision 4.
    """
    assert GeoPlotter(tiers=["base", "data"]).tiers == ("base", "data")


@pytest.mark.parametrize(
    ("tiers", "match"),
    [(["data", "lines"], "must hold 'base'"), (["base", "data", "base"], "twice")],
)
def test_tiers_refused(tiers, match):
    """Test an order without the base tier, or naming a tier twice, is refused."""
    with pytest.raises(ValueError, match=match):
        _ = GeoPlotter(tiers=tiers)


def test_tier_aliases_read_only():
    """Test the aliases a scene reports cannot be changed through it."""
    plotter = GeoPlotter()
    with pytest.raises(TypeError):
        plotter.tier_aliases["sea"] = "base"  # type: ignore[index]


def test_tiers_refused_leaves_no_plotter():
    """Test a plotter refused its tiers is closed, not left behind."""
    from pyvista.plotting.plotter import _ALL_PLOTTERS  # noqa: PLC0415

    count = len(_ALL_PLOTTERS)
    with pytest.raises(ValueError, match="must hold 'base'"):
        _ = GeoPlotter(tiers=["data"])
    assert len(_ALL_PLOTTERS) == count
