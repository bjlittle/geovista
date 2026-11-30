# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-test for :func:`geovista.geometry.coastlines`."""

from __future__ import annotations

import subprocess
import sys

import numpy as np
import pytest

from geovista.common import (
    COASTLINES_RESOLUTION,
    GV_FIELD_RADIUS,
    ZLEVEL_SCALE,
    distance,
)
from geovista.geometry import coastlines
from geovista.globe import Globe


def test_defaults(mocker):
    """Test expected defaults are honoured."""
    mesh = mocker.MagicMock()
    _ = mocker.patch("geovista.geometry.fetch_coastlines", return_value=mesh)
    _ = mocker.patch("geovista.geometry.resize")
    result = coastlines()
    assert result is mesh.copy.return_value

    from geovista.geometry import fetch_coastlines  # noqa: PLC0415

    fetch_coastlines.assert_called_once_with(resolution=COASTLINES_RESOLUTION)

    from geovista.geometry import resize  # noqa: PLC0415

    resize.assert_called_once_with(
        mesh, globe=Globe(), zlevel=1, zscale=None, inplace=True
    )


def test_resize_kwarg_pass_thru(mocker):
    """Test kwargs are passed thru to :func:`geovista.core.resize`."""
    mesh = mocker.MagicMock()
    resolution = mocker.sentinel.resolution
    globe = Globe(render_radius=2)
    zscale = mocker.sentinel.zscale
    zlevel = mocker.sentinel.zlevel
    _ = mocker.patch("geovista.geometry.fetch_coastlines", return_value=mesh)
    _ = mocker.patch("geovista.geometry.resize")
    kwargs = {"globe": globe, "zscale": zscale, "zlevel": zlevel}
    result = coastlines(resolution=resolution, **kwargs)
    assert result is mesh.copy.return_value

    from geovista.geometry import fetch_coastlines  # noqa: PLC0415

    fetch_coastlines.assert_called_once_with(resolution=resolution)

    from geovista.geometry import resize  # noqa: PLC0415

    resize.assert_called_once_with(mesh, **kwargs, inplace=True)


def test_fetch_exception(mocker):
    """Test coastlines are loaded on cache fetch failure."""
    mesh = mocker.MagicMock()
    _ = mocker.patch("geovista.geometry.fetch_coastlines", side_effect=ValueError)
    _ = mocker.patch("geovista.geometry.load_coastlines", return_value=mesh)
    _ = mocker.patch("geovista.geometry.resize")
    result = coastlines()
    assert result is mesh.copy.return_value

    from geovista.geometry import fetch_coastlines  # noqa: PLC0415

    assert fetch_coastlines.call_count == 1

    from geovista.geometry import load_coastlines  # noqa: PLC0415

    load_coastlines.assert_called_once_with(resolution=COASTLINES_RESOLUTION)

    from geovista.geometry import resize  # noqa: PLC0415

    assert resize.call_count == 1


@pytest.mark.parametrize("radius", [1.0, 6378137.0])
def test_a_lifted_mesh_records_its_globe(radius):
    """Test the coastlines, lifted by default, record their globe."""
    globe = Globe(render_radius=radius)
    result = coastlines(globe=globe)
    assert Globe.from_mesh(result) == globe
    assert GV_FIELD_RADIUS not in result.field_data
    np.testing.assert_allclose(
        distance(result, mean=False), radius * (1 + ZLEVEL_SCALE), rtol=1e-6
    )


def test_each_call_returns_its_own_mesh():
    """Moving the mesh of one call leaves the mesh of the next as it was."""
    # outside pytest, since geovista disables its caches when pytest is imported
    script = """
import numpy as np
from geovista.geometry import coastlines

mesh = coastlines(resolution="110m")
original = np.array(mesh.points)
mesh.translate((0, 0, 1e6), inplace=True)
assert np.array_equal(coastlines(resolution="110m").points, original)
"""
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-c", script], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
