# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for :func:`geovista.geodesic.npoints_by_idx`."""

from __future__ import annotations

import numpy as np
import pytest

from geovista.geodesic import npoints_by_idx

#: Three points along a geodesic, as longitudes and latitudes.
LONS, LATS = [-10.0, 0.0, 10.0], [20.0, 25.0, 30.0]


def test_npts_none_is_the_default():
    """An npts of None is the GEODESIC_NPTS default its docstring promises."""
    expected = npoints_by_idx(LONS, LATS, start_idx=0, end_idx=1)

    result = npoints_by_idx(LONS, LATS, start_idx=0, end_idx=1, npts=None)

    np.testing.assert_array_equal(result, expected)


@pytest.mark.parametrize("convert", [tuple, np.array], ids=["tuple", "array"])
def test_lists(convert):
    """Lists are the points given in any other array_like (typing spec §3.3)."""
    expected = npoints_by_idx(
        convert(LONS), convert(LATS), start_idx=0, end_idx=2, npts=5
    )

    result = npoints_by_idx(LONS, LATS, start_idx=0, end_idx=2, npts=5)

    np.testing.assert_array_equal(result, expected)


def test_too_few_points_fail():
    """A point count below its minimum is refused, as npoints refuses it."""
    with pytest.raises(ValueError, match=r"at least 1 for 'npts'.*got 0\."):
        npoints_by_idx([-10, 10], [20, 30], start_idx=0, end_idx=1, npts=0)


@pytest.mark.parametrize(
    ("lons", "lats", "match"),
    [
        (5, 5, "1-D"),
        ([[0, 1], [2, 3]], [[0, 1], [2, 3]], "1-D"),
        (
            [0, 1, 2],
            [0],
            r"Require the same number of longitudes \(3\) and latitudes \(1\)\.",
        ),
    ],
    ids=["scalar", "2d", "different-lengths"],
)
def test_positions_refused(lons, lats, match):
    """Positions that are not two 1-D arrays of one length are refused (#3086)."""
    with pytest.raises(ValueError, match=match):
        npoints_by_idx(lons, lats, start_idx=0, end_idx=0)


@pytest.mark.parametrize("name", ["start_idx", "end_idx"])
@pytest.mark.parametrize("idx", [0.0, "0", True, np.True_, None])
def test_index_not_an_integer_refused(name, idx):
    """An index that is not an integer, a bool among them, is refused (#3086)."""
    kwargs = {"start_idx": 0, "end_idx": 1, name: idx}
    with pytest.raises(TypeError, match=rf"{name} must be an integer, got {idx!r}\."):
        npoints_by_idx([-10, 10], [20, 30], **kwargs)


@pytest.mark.parametrize(
    ("lons", "start_idx", "end_idx", "name", "idx"),
    [
        ([0], 1, 0, "start_idx", 1),
        ([0], 0, 1, "end_idx", 1),
        ([0, 1], -3, 0, "start_idx", -3),
        ([0, 1], 0, 2, "end_idx", 2),
        ([], 0, 0, "start_idx", 0),
    ],
)
def test_index_out_of_range_refused(lons, start_idx, end_idx, name, idx):
    """An index outside -n to n - 1 for n positions is refused (#3086)."""
    n = len(lons)
    match = rf"Require {name} to index one of the {n} positions given, got {idx}\."
    with pytest.raises(ValueError, match=match):
        npoints_by_idx(lons, lons, start_idx=start_idx, end_idx=end_idx)


def test_index_kinds_accepted():
    """A NumPy integer, a 0-d array and a negative index read what a plain one does."""
    expected = npoints_by_idx([0, 10], [0, 10], start_idx=0, end_idx=1, npts=3)

    numpy = npoints_by_idx(
        [0, 10], [0, 10], start_idx=np.int64(0), end_idx=np.int64(1), npts=3
    )
    array = npoints_by_idx(
        [0, 10], [0, 10], start_idx=np.array(0), end_idx=np.array(1), npts=3
    )
    negative = npoints_by_idx([0, 10], [0, 10], start_idx=-2, end_idx=-1, npts=3)

    np.testing.assert_array_equal(numpy, expected)
    np.testing.assert_array_equal(array, expected)
    np.testing.assert_array_equal(negative, expected)
    assert len(expected[0]) == 3
