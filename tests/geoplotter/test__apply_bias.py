# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for the bias by rank on a map (layers spec §4.1, §4.5)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pytest
from vtkmodules.vtkCommonCore import reference

from geovista.bridge import Transform
from geovista.common import ZTRANSFORM_FACTOR
from geovista.geoplotter import GeoPlotter

if TYPE_CHECKING:
    import pyvista as pv

#: A map, on which row 1 brings the bias.
ROBINSON = "+proj=robin"


def _offsets(actor: pv.Actor) -> tuple[float, float, float]:
    """Return an actor's relative polygon, line and point offset units."""
    mapper = actor.GetMapper()
    factor, polygon = reference(0.0), reference(0.0)
    mapper.GetRelativeCoincidentTopologyPolygonOffsetParameters(factor, polygon)
    line = reference(0.0)
    mapper.GetRelativeCoincidentTopologyLineOffsetParameters(factor, line)
    point = reference(0.0)
    mapper.GetRelativeCoincidentTopologyPointOffsetParameter(point)
    return float(polygon), float(line), float(point)


def _cells() -> pv.PolyData:
    """Return a small mesh of polygons, with a CRS."""
    return Transform.from_1d([0, 10, 20], [0, 10, 20])


def test_on_a_map():
    """Test each layer is pulled nearer by its rank times 256, or pushed away."""
    plotter = GeoPlotter(crs=ROBINSON)
    base = plotter.add_base_layer()
    data = plotter.add_mesh(_cells())
    coast = plotter.add_coastlines()
    under = plotter.add_mesh(_cells(), depth=500)
    plotter._apply_bias()
    assert _offsets(base) == (0, 0, 0)
    assert _offsets(data) == (-256, -256, -256)
    assert _offsets(coast) == (-512, -512, -512)
    assert _offsets(under) == (256, 256, 256)


def test_on_the_globe():
    """Test nothing is offset on the globe, where the bias waits for row 2."""
    plotter = GeoPlotter()
    actors = [plotter.add_base_layer(), plotter.add_mesh(_cells())]
    actors.append(plotter.add_coastlines())
    plotter._apply_bias()
    assert all(_offsets(actor) == (0, 0, 0) for actor in actors)


def test_the_map_lifts_are_zero():
    """Test the graticule lines are drawn at z = 0 on a map."""
    plotter = GeoPlotter(crs=ROBINSON)
    plotter.add_graticule(show_labels=False)
    actors = list(plotter.actors.values())
    for actor in actors:
        z = np.asarray(actor.GetMapper().GetInput().GetPoints().GetData())[:, 2]
        assert np.allclose(z, 0)


@pytest.mark.parametrize("method", ["add_meridians", "add_parallels"])
def test_the_labels_keep_their_lift(mocker, method):
    """Test the graticule labels' anchors keep their lift on a map."""
    plotter = GeoPlotter(crs=ROBINSON)
    spy = mocker.spy(plotter, "_add_graticule_labels")
    getattr(plotter, method)(show_labels=True)
    assert spy.call_args.kwargs["zlevel"] == ZTRANSFORM_FACTOR


def test_a_given_zlevel_keeps_its_lift():
    """Test a zlevel given on a map still lifts the layer, which is still biased."""
    plotter = GeoPlotter(crs=ROBINSON)
    coast = plotter.add_coastlines(zlevel=2)
    plotter._apply_bias()
    z = np.asarray(coast.GetMapper().GetInput().GetPoints().GetData())[:, 2]
    assert np.all(z > 0)
    assert _offsets(coast)[1] == -256


def test_the_globe_keeps_a_given_offset():
    """Test an offset a user gives a layer on the globe is left as it is."""
    plotter = GeoPlotter()
    actor = plotter.add_mesh(_cells())
    actor.GetMapper().SetRelativeCoincidentTopologyPolygonOffsetParameters(0.0, -7.0)
    plotter._apply_bias()
    assert _offsets(actor)[0] == -7
