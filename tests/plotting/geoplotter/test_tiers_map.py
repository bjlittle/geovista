# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Rendered tests of the bias by rank on a map (layers spec §4.5, §6)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pytest
from vtkmodules.vtkRenderingCore import vtkMapper

from geovista.bridge import Transform
from geovista.geoplotter import GeoPlotter

if TYPE_CHECKING:
    import pyvista as pv

pytestmark = pytest.mark.image

#: A map, on which row 1 brings the bias.
ROBINSON = "+proj=robin"


def _seen(plotter: GeoPlotter) -> list[int]:
    """Record VTK's polygon-offset mode inside each of a plotter's renders."""
    seen: list[int] = []

    def record(*_: object) -> None:
        seen.append(vtkMapper.GetResolveCoincidentTopology())

    # after the plotter's own start observer, and before its own end observer
    plotter.render_window.AddObserver("StartEvent", record, -1.0)
    plotter.render_window.AddObserver("EndEvent", record, 1.0)
    return seen


def _cells() -> pv.PolyData:
    """Return a small mesh of polygons, with a CRS."""
    return Transform.from_1d([0, 10, 20], [0, 10, 20])


@pytest.mark.parametrize(("crs", "mode"), [(ROBINSON, 1), (None, 0)])
def test_the_mode_is_scoped(crs, mode):
    """Test polygon offset is on inside a map's render alone, and off after it."""
    plotter = GeoPlotter(crs=crs, off_screen=True)
    plotter.add_mesh(_cells())
    seen = _seen(plotter)
    _ = plotter.screenshot(return_img=True)
    plotter.close()
    assert seen
    assert set(seen) == {mode}
    assert vtkMapper.GetResolveCoincidentTopology() == 0


def _red(image: np.ndarray) -> np.ndarray:
    """Return where an image is the data layer's red."""
    return (image[..., 0] > 200) & (image[..., 1] < 50) & (image[..., 2] < 50)


def _bleed(elevation: float, ranks: dict[str, int] | None = None) -> tuple[int, int]:
    """Return the base layer's pixels inside the data layer's footprint, and its size.

    A 5° grid in ``"data"`` over C48 in ``"base"`` on Robinson, in flat unlit
    colours with anti-aliasing off (layers spec §3, §6). `ranks` replaces the
    scene's own, to show the test sees bleed without them.
    """
    plotter = GeoPlotter(crs=ROBINSON, off_screen=True, window_size=(800, 800))
    plotter.disable_anti_aliasing()
    # the data is drawn first, and the last drawn wins at the same depth, so
    # only its tier puts the data over the base layer
    grid = Transform.from_1d(np.arange(-60, 61, 5), np.arange(-30, 31, 5))
    data = plotter.add_mesh(grid, color="red", lighting=False)
    # at z = 0, as the data, so that only the bias keeps them apart
    base = plotter.add_base_layer(
        resolution="c48", zlevel=0, color="blue", lighting=False
    )
    if ranks is not None:
        plotter._ranks = lambda: {base: ranks["base"], data: ranks["data"]}  # type: ignore[method-assign]
    plotter.view_xy()
    plotter.camera.elevation = elevation
    plotter.reset_camera_clipping_range()
    scene = plotter.screenshot(return_img=True)
    base.visibility = False
    # a screenshot alone returns the last image drawn
    plotter.render()
    footprint = _red(plotter.screenshot(return_img=True))
    plotter.close()
    return int(np.sum(footprint & ~_red(scene))), int(np.sum(footprint))


@pytest.mark.parametrize("elevation", [0.0, -60.0])
def test_no_bleed(elevation):
    """Test the base layer shows nowhere inside the data layer's footprint."""
    bleed, footprint = _bleed(elevation)
    assert footprint > 10_000
    assert bleed == 0


@pytest.mark.parametrize("elevation", [0.0, -60.0])
def test_bleed_without_the_bias(elevation):
    """Test the scene of test_no_bleed bleeds with no rank between its layers."""
    bleed, _ = _bleed(elevation, ranks={"base": 0, "data": 0})
    assert bleed > 0


def test_a_layer_added_after_show_renders_in_order():
    """Test a layer added after the first show is drawn in its place at once.

    Adding a mesh renders the scene, which must happen after the layer is ranked.
    """
    grid = Transform.from_1d(np.arange(-30, 31, 5), np.arange(-20, 21, 5))
    plotter = GeoPlotter(crs="+proj=eqc", off_screen=True, window_size=(500, 400))
    plotter.disable_anti_aliasing()
    plotter.add_mesh(grid, color="blue", lighting=False)
    plotter.view_xy()
    plotter.show(auto_close=False, interactive=False)
    plotter.add_mesh(grid, color="red", lighting=False)
    immediate = plotter.screenshot(return_img=True)
    plotter.close()
    assert np.sum(_red(immediate)) > 10_000
