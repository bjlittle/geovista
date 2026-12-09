# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for :func:`geovista.geodesic.line`."""

from __future__ import annotations

import numpy as np
import pytest

from geovista.bridge import Transform
from geovista.common import (
    _GV_GLOBE_FIELDS,
    GV_FIELD_CRS,
    GV_FIELD_RADIUS,
    RADIUS,
    ZLEVEL_SCALE,
    distance,
    to_cartesian,
)
from geovista.crs import WGS84, from_wkt
from geovista.geodesic import GEODESIC_NPTS, line
from geovista.globe import Globe
from geovista.pantry.meshes import lfric_orog

#: A render radius of 1, and the Earth's radius.
RADII = [1.0, 6378137.0]


@pytest.mark.parametrize(
    ("lons", "lats"),
    [(range(10), range(20)), (list(range(10)), list(range(20)))],
)
def test_lons_lats__size_unequal_fail(lons, lats):
    """Test trap of lons and lats containing different number of points each."""
    emsg = "Require the same number"
    with pytest.raises(ValueError, match=emsg):
        _ = line(lons, lats)


@pytest.mark.parametrize(
    ("lons", "lats"),
    [(0, 1), ([0], [1])],
)
def test_lons_lats__size_minimal_fail(lons, lats):
    """Test trap of not enough points to render a line."""
    emsg = "containing at least 2 longitude/latitude"
    with pytest.raises(ValueError, match=emsg):
        _ = line(lons, lats)


def test_lons_lats__loop_minimal_fail():
    """Test trap of a closed line (loop) not containing enough points."""
    lons = lats = [0, 0]
    emsg = "containing at least 3 longitude/latitude"
    with pytest.raises(ValueError, match=emsg):
        _ = line(lons, lats)


@pytest.mark.parametrize(
    ("nsamples", "npts"),
    [(2, None), (2, 64), (3, 128), (4, 256), (8, 512)],
)
def test_npts(nsamples, npts):
    """Test line containing various number of segments at increasing resolution."""
    lons = lats = range(nsamples)
    result = line(lons, lats, npts=npts)
    if npts is None:
        npts = GEODESIC_NPTS
    n_points = (nsamples - 1) * npts + 1
    assert result.n_points == n_points


@pytest.mark.parametrize(
    "nsamples",
    range(2, 11),
)
def test_contains_sample_points(lfric_sst, nsamples):
    """Test resulting line must contain the original sample points."""
    lons = lats = range(nsamples)
    result = line(lons, lats)
    # a line is lifted one z-level by default
    xyz = to_cartesian(lons, lats, zlevel=1)
    np.testing.assert_array_equal(xyz, result.points[::GEODESIC_NPTS])
    result = line(lons, lats, surface=lfric_sst)
    np.testing.assert_array_equal(xyz, result.points[::GEODESIC_NPTS])


@pytest.mark.parametrize(
    ("lons", "lats"),
    [
        (0, [90, 0, -90]),
        ([0], (90, 45, 0, -45, -90)),
        ([0, 90, 180], 0),
        ([0, 45, 90, 135, 180], [0]),
    ],
)
def test_auto_repeat(lons, lats):
    """Test the auto-repeat convenience for lons or lats generation."""
    result = line(lons, lats)
    lons, lats = np.asanyarray(lons), np.asanyarray(lats)
    n_samples = np.max([lons.size, lats.size])
    n_points = (n_samples - 1) * GEODESIC_NPTS + 1
    assert result.n_points == n_points


@pytest.mark.parametrize("lons", range(0, 405, 45))
@pytest.mark.parametrize("zlevel", range(-10, 11))
def test_zlevel(lons, zlevel):
    """Test line z-control with zlevel."""
    result = line(lons, [90, 0, -90], zlevel=zlevel)
    actual = distance(result)
    expected = RADIUS + RADIUS * zlevel * ZLEVEL_SCALE
    assert np.isclose(actual, expected)


@pytest.mark.parametrize("lons", range(0, 405, 45))
@pytest.mark.parametrize("zscale", np.linspace(-1, 1))
def test_zscale(lons, zscale):
    """Test line z-control with zscale."""
    result = line(lons, [90, 0, -90], zscale=zscale)
    actual = distance(result)
    expected = RADIUS + RADIUS * zscale
    assert np.isclose(actual, expected)


def test_field_data():
    """Test expected metadata populated within field-data."""
    result = line(0, [90, 0, -90])
    assert GV_FIELD_CRS in result.field_data
    assert GV_FIELD_RADIUS not in result.field_data
    assert from_wkt(result) == WGS84
    assert Globe.from_mesh(result) == Globe()


def test_close_none_is_open():
    """A close of None leaves the line open, as False does."""
    expected = line([0, 10, 20], [0, 10, 0])

    result = line([0, 10, 20], [0, 10, 0], close=None)

    np.testing.assert_array_equal(result.lines, expected.lines)


@pytest.mark.parametrize("radius", RADII)
def test_a_lifted_mesh_records_its_globe(radius):
    """Test a line, lifted by default, records its globe, not its lifted radius."""
    globe = Globe(render_radius=radius)
    result = line([0, 10], [0, 10], globe=globe)
    assert Globe.from_mesh(result) == globe
    np.testing.assert_allclose(
        distance(result, mean=False), radius * (1 + ZLEVEL_SCALE), rtol=1e-12
    )


def test_on_a_surface_records_its_globe():
    """Test a line on a surface records its globe, or none when it has none."""
    globe = Globe(render_radius=2)
    surface = Transform.from_1d([0.0, 10.0, 20.0], [0.0, 10.0], globe=globe)
    assert Globe.from_mesh(line([0, 10], [0, 10], surface=surface)) == globe
    warped = lfric_orog()
    for name in _GV_GLOBE_FIELDS:
        del warped.field_data[name]
    warped.compute_normals(cell_normals=False, point_normals=True, inplace=True)
    warped.warp_by_scalar(inplace=True, factor=2e-5)
    result = line([0, 10], [0, 10], surface=warped)
    assert not set(_GV_GLOBE_FIELDS) & set(result.field_data)


def test_radius_is_gone():
    """Test the radius keyword is refused."""
    with pytest.raises(TypeError, match="radius"):
        line([0, 10], [0, 10], radius=2.0)


@pytest.mark.parametrize("npts", [0, -1])
def test_too_few_points_fail(npts):
    """A point count below its minimum is refused, as npoints refuses it."""
    with pytest.raises(ValueError, match=rf"at least 1 for 'npts'.*got {npts}\."):
        line([-10, 10], [20, 30], npts=npts)
