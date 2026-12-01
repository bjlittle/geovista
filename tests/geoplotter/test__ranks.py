# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for the layers of a scene and their ranks (layers spec §4.1)."""

from __future__ import annotations

import gc
from typing import TYPE_CHECKING
import weakref

import pytest
import pyvista as pv

from geovista.bridge import Transform
from geovista.geodesic import line
from geovista.geoplotter import GeoPlotter

if TYPE_CHECKING:
    from vtkmodules.vtkRenderingCore import vtkProp


def _cells() -> pv.PolyData:
    """Return a small mesh of polygons, with a CRS."""
    return Transform.from_1d([0, 10, 20], [0, 10, 20])


def _line() -> pv.PolyData:
    """Return a mesh of lines, with a CRS."""
    return line([-10, 10], [0, 0])


def _rank(plotter: GeoPlotter, actor: vtkProp) -> int:
    """Return the rank of an actor."""
    return plotter._ranks()[actor]


def test_ranks_count_from_the_base():
    """Test the base layer has rank 0, those above it count up, below down.

    Holds layers spec §2 decision 3.
    """
    plotter = GeoPlotter()
    base = plotter.add_base_layer()
    first = plotter.add_mesh(_cells())
    second = plotter.add_mesh(_cells())
    coast = plotter.add_mesh(_line())
    under = plotter.add_mesh(_cells(), depth=500)
    ranks = plotter._ranks()
    assert [ranks[actor] for actor in (under, base, first, second, coast)] == [
        -1,
        0,
        1,
        2,
        3,
    ]


def test_no_base_layer():
    """Test a scene with no base layer counts as if one sat in its tier."""
    plotter = GeoPlotter()
    first = plotter.add_mesh(_cells())
    under = plotter.add_mesh(_cells(), depth=500)
    assert (_rank(plotter, under), _rank(plotter, first)) == (-1, 1)


def test_the_order_added():
    """Test layers of one tier keep the order they were added.

    Holds layers spec §2 decision 3.
    """
    plotter = GeoPlotter()
    first = plotter.add_mesh(_cells())
    second = plotter.add_mesh(_cells())
    assert _rank(plotter, first) < _rank(plotter, second)


def test_above_and_below():
    """Test a layer placed above or below another lands right next to it.

    Holds layers spec §2 decision 3.
    """
    plotter = GeoPlotter()
    first = plotter.add_mesh(_cells())
    second = plotter.add_mesh(_cells())
    over = plotter.add_mesh(_cells(), above=first)
    under = plotter.add_mesh(_cells(), below=first)
    ranks = plotter._ranks()
    assert [ranks[actor] for actor in (under, first, over, second)] == [1, 2, 3, 4]


def test_above_another_tier_is_refused():
    """Test a layer cannot be placed next to one of another tier.

    Holds layers spec §2 decision 3.
    """
    plotter = GeoPlotter()
    coast = plotter.add_mesh(_line())
    count = len(plotter.actors)
    with pytest.raises(ValueError, match="'lines'"):
        _ = plotter.add_mesh(_cells(), above=coast)
    assert len(plotter.actors) == count


def test_above_and_below_refused():
    """Test a layer cannot be placed both above and below."""
    plotter = GeoPlotter()
    first = plotter.add_mesh(_cells())
    with pytest.raises(ValueError, match="not both"):
        _ = plotter.add_mesh(_cells(), above=first, below=first)


def test_above_an_actor_not_in_the_scene_is_refused():
    """Test a layer cannot be placed next to an actor the scene does not hold."""
    plotter = GeoPlotter()
    other = GeoPlotter().add_mesh(_cells())
    count = len(plotter.actors)
    with pytest.raises(ValueError, match="not a layer of the scene"):
        _ = plotter.add_mesh(_cells(), above=other)
    assert len(plotter.actors) == count


def test_the_graticule_is_one_layer():
    """Test a graticule's lines share one rank, and its labels another.

    Holds layers spec §2 decision 8.
    """
    plotter = GeoPlotter()
    before = set(plotter.actors.values())
    plotter.add_graticule(show_labels=True)
    drawn = [actor for actor in plotter.actors.values() if actor not in before]
    tiers = {plotter._tier_of(actor) for actor in drawn}
    assert tiers == {"lines", "labels"}
    ranks = {plotter._tier_of(actor): _rank(plotter, actor) for actor in drawn}
    assert len({_rank(plotter, actor) for actor in drawn}) == 2
    assert ranks["lines"] < ranks["labels"]


def test_the_graticule_takes_tier_and_below():
    """Test a graticule's lines go to the tier given, next to another layer.

    Holds layers spec §2 decision 8.
    """
    plotter = GeoPlotter()
    first = plotter.add_mesh(_cells())
    before = set(plotter.actors.values())
    assert plotter.add_graticule(tier="data", below=first, show_labels=False) is None
    drawn = [actor for actor in plotter.actors.values() if actor not in before]
    assert {plotter._tier_of(actor) for actor in drawn} == {"data"}
    assert all(_rank(plotter, actor) < _rank(plotter, first) for actor in drawn)


def test_add_tier_shifts_the_ranks():
    """Test a layer in a tier added below the data comes before it.

    Holds layers spec §2 decision 4.
    """
    plotter = GeoPlotter()
    first = plotter.add_mesh(_cells())
    plotter.add_tier("ice", below="data")
    ice = plotter.add_mesh(_cells(), tier="ice")
    assert (_rank(plotter, ice), _rank(plotter, first)) == (1, 2)


def test_a_replaced_layer_leaves_the_order():
    """Test an actor replaced through its name holds no rank."""
    plotter = GeoPlotter()
    old = plotter.add_mesh(_cells(), name="mine")
    other = plotter.add_mesh(_cells())
    new = plotter.add_mesh(_cells(), name="mine")
    ranks = plotter._ranks()
    assert old not in ranks
    assert (ranks[other], ranks[new]) == (1, 2)


def test_an_empty_mesh_adds_no_layer():
    """Test drawing nothing consumes no rank."""
    plotter = GeoPlotter()
    assert plotter.add_mesh(pv.PolyData()) is None
    first = plotter.add_mesh(_cells())
    assert _rank(plotter, first) == 1


def test_a_missing_default_tier_is_refused():
    """Test a layer whose default tier the scene lacks is refused, until aliased.

    Holds layers spec §2 decision 4.
    """
    plotter = GeoPlotter(tiers=["base", "data"])
    count = len(plotter.actors)
    with pytest.raises(ValueError, match="alias_tier"):
        _ = plotter.add_coastlines()
    assert len(plotter.actors) == count
    plotter.alias_tier("lines", "data")
    coast = plotter.add_coastlines()
    assert plotter._tier_of(coast) == "data"


def test_layers_in_a_subplot():
    """Test a layer in a second subplot keeps its rank, and can be placed next to."""
    plotter = GeoPlotter(shape=(1, 2))
    plotter.subplot(0, 1)
    first = plotter.add_mesh(_cells())
    over = plotter.add_mesh(_cells(), above=first)
    assert (_rank(plotter, first), _rank(plotter, over)) == (1, 2)


def test_a_missing_labels_tier_is_refused():
    """Test a graticule's labels with no tier to go to are refused, with the hint."""
    plotter = GeoPlotter(tiers=["base", "lines"])
    with pytest.raises(ValueError, match="alias_tier"):
        plotter.add_graticule(show_labels=True)


def test_an_untiered_actor_is_refused():
    """Test an actor drawn by an inherited method is refused as an anchor."""
    plotter = GeoPlotter()
    text = plotter.add_text("title")
    with pytest.raises(ValueError, match="drawn in one of its tiers"):
        _ = plotter.add_mesh(_cells(), above=text)


def test_a_closed_scene_holds_no_actor():
    """Test the layers keep no actor alive once the scene is closed.

    An actor freed later, by the garbage collector, runs the Python observers
    a scene's export attached to it while the collector is running.
    """
    plotter = GeoPlotter()
    actor = weakref.ref(plotter.add_mesh(_cells()))
    plotter.close()
    gc.collect()
    assert actor() is None


def test_auxiliary_actors_join_their_call():
    """Test the vertices pyvista draws for a mesh join its layer, in its tier."""
    plotter = GeoPlotter(tiers=["base", "custom"])
    plotter.add_mesh(_cells(), tier="custom", show_vertices=True)
    plotter = GeoPlotter()
    plotter.add_mesh(_cells(), tier="lines", show_vertices=True)
    actors = list(plotter.actors.values())
    assert len(actors) == 2
    assert {plotter._tier_of(actor) for actor in actors} == {"lines"}
    assert len({_rank(plotter, actor) for actor in actors}) == 1


def test_the_graticule_needs_no_labels_tier_when_labels_are_off(mocker):
    """Test a graticule whose labels default to off needs no labels tier."""
    mocker.patch("geovista.geoplotter.gvc.GEOVISTA_IMAGE_TESTING", new=True)
    plotter = GeoPlotter(tiers=["base", "lines"])
    assert plotter.add_graticule() is None
