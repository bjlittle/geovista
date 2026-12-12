# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Properties of the :mod:`geovista.geodesic` entry points (fuzz spec §4.3).

Each target has two: given any input, the call returns or refuses its argument, and
given a valid input, it returns, and its result meets a condition. Any input is drawn
from a target's valid inputs as well as from any coordinates, so that half its examples
get past the refusal of a position to the checks that follow, such as those of a count.

"""

from __future__ import annotations

from hypothesis import assume, given
from hypothesis import strategies as st
import numpy as np

from geovista import geodesic
from geovista.common import from_cartesian, wrap

from .checks import no_nan, returns, returns_or_refuses
from .strategies import coordinates, counts, latitudes, longitudes

#: Any number of coordinates, as any input.
ANY_COORDINATES = st.lists(coordinates(), max_size=6)

#: Any index, as any input.
ANY_INDEX = st.one_of(st.integers(-8, 8), coordinates(), st.booleans())


def _minimum(include_start: bool, include_end: bool) -> int:  # noqa: FBT001
    """Return the smallest `npts` of npoints, given which ends are included.

    Parameters
    ----------
    include_start : bool
        Whether the start-point is included.
    include_end : bool
        Whether the end-point is included.

    Returns
    -------
    int
        The minimum.

    """
    return 2 if include_start and include_end else 1


@st.composite
def _lonlats(
    draw: st.DrawFn, min_size: int = 1, max_size: int = 6
) -> tuple[list[float], list[float]]:
    """Draw valid longitudes and latitudes of one length.

    Parameters
    ----------
    draw : DrawFn
        Hypothesis's draw.
    min_size : int, default=1
        The fewest positions.
    max_size : int, default=6
        The most positions.

    Returns
    -------
    tuple of list
        The longitudes and the latitudes.

    """
    n = draw(st.integers(min_size, max_size))
    lons = draw(st.lists(longitudes(), min_size=n, max_size=n))
    lats = draw(st.lists(latitudes(), min_size=n, max_size=n))
    return lons, lats


@st.composite
def _wedge(draw: st.DrawFn) -> tuple[float, float]:
    """Draw the longitudes of a valid wedge, less than 180 degrees wide.

    Parameters
    ----------
    draw : DrawFn
        Hypothesis's draw.

    Returns
    -------
    tuple of float
        The two longitudes.

    """
    lon1 = draw(longitudes())
    width = draw(st.floats(0, 180, exclude_min=True, exclude_max=True))
    lon2 = lon1 + draw(st.sampled_from([1, -1])) * width
    assume(0 < abs(lon1 - lon2) < 180)
    return lon1, lon2


@st.composite
def _by_idx(draw: st.DrawFn) -> tuple[list[float], list[float], int, int]:
    """Draw valid positions, and two indices of them.

    Parameters
    ----------
    draw : DrawFn
        Hypothesis's draw.

    Returns
    -------
    tuple
        The longitudes, the latitudes, and the start and end indices.

    """
    lons, lats = draw(_lonlats())
    n = len(lons)
    return lons, lats, draw(st.integers(-n, n - 1)), draw(st.integers(-n, n - 1))


def _not_one_point(lonlats: tuple[list[float], list[float]]) -> bool:
    """Return whether a line is not two positions at one point, which line refuses.

    Parameters
    ----------
    lonlats : tuple of list
        The longitudes and the latitudes.

    Returns
    -------
    bool
        Whether the line is valid.

    """
    lons, lats = lonlats
    wrapped = wrap(np.asarray(lons))
    one_point = np.isclose(wrapped[0], wrapped[-1]) and np.isclose(lats[0], lats[-1])
    return not (len(lons) == 2 and one_point)


#: The valid corners of a bounding-box.
CORNERS = _lonlats(4, 4)

#: The valid names of a panel.
PANELS = st.sampled_from([*geodesic.PANEL_NAMES, *range(geodesic.N_PANELS)])

#: The valid longitudes of a wedge.
WEDGES = _wedge()

#: The valid ends of a geodesic.
ENDS = st.tuples(longitudes(), latitudes(), longitudes(), latitudes())

#: Valid positions and two indices of them.
BY_IDX = _by_idx()

#: The valid positions of a line.
LINES = _lonlats(2, 6).filter(_not_one_point)


@given(
    corners=st.one_of(CORNERS, st.tuples(ANY_COORDINATES, ANY_COORDINATES)),
    c=counts(),
)
def test_bbox_any_input(corners, c):
    """``BBox`` returns or refuses any corners and any c."""
    returns_or_refuses(lambda: geodesic.BBox(*corners, c=c).mesh)


@given(corners=CORNERS, c=counts(2))
def test_bbox_valid_input(corners, c):
    """``BBox`` of four corners builds a mesh without a NaN point."""
    no_nan(returns(lambda: geodesic.BBox(*corners, c=c).mesh).points)


@given(
    name=st.one_of(PANELS, st.integers(-8, 8), st.text(max_size=8), coordinates()),
    c=counts(),
)
def test_panel_any_input(name, c):
    """``panel`` returns or refuses any name and any c."""
    returns_or_refuses(lambda: geodesic.panel(name, c=c).mesh)


@given(name=PANELS, c=counts(2))
def test_panel_valid_input(name, c):
    """``panel`` of a panel name or index builds a mesh without a NaN point."""
    no_nan(returns(lambda: geodesic.panel(name, c=c).mesh).points)


@given(lons=st.one_of(WEDGES, st.tuples(coordinates(), coordinates())), c=counts())
def test_wedge_any_input(lons, c):
    """``wedge`` returns or refuses any longitudes and any c."""
    returns_or_refuses(lambda: geodesic.wedge(*lons, c=c).mesh)


@given(lons=WEDGES, c=counts(2))
def test_wedge_valid_input(lons, c):
    """``wedge`` narrower than 180 degrees builds a mesh without a NaN point."""
    no_nan(returns(lambda: geodesic.wedge(*lons, c=c).mesh).points)


@given(
    ends=st.one_of(ENDS, st.tuples(*[coordinates()] * 4)),
    npts=counts(),
    include_start=st.booleans(),
    include_end=st.booleans(),
)
def test_npoints_any_input(ends, npts, include_start, include_end):
    """``npoints`` returns or refuses any ends and any npts."""
    returns_or_refuses(
        geodesic.npoints,
        *ends,
        npts=npts,
        include_start=include_start,
        include_end=include_end,
    )


@given(
    ends=ENDS, include_start=st.booleans(), include_end=st.booleans(), data=st.data()
)
def test_npoints_valid_input(ends, include_start, include_end, data):
    """``npoints`` gives the points asked for, none NaN, each latitude within ±90."""
    npts = data.draw(counts(_minimum(include_start, include_end)), label="npts")
    lons, lats = returns(
        geodesic.npoints,
        *ends,
        npts=npts,
        include_start=include_start,
        include_end=include_end,
    )
    assert len(lons) == len(lats) == npts
    no_nan(lons)
    no_nan(lats)
    assert (np.abs(lats) <= 90).all()


@given(
    args=st.one_of(
        BY_IDX, st.tuples(ANY_COORDINATES, ANY_COORDINATES, ANY_INDEX, ANY_INDEX)
    ),
    npts=counts(),
)
def test_npoints_by_idx_any_input(args, npts):
    """``npoints_by_idx`` returns or refuses any positions, indices and npts."""
    returns_or_refuses(geodesic.npoints_by_idx, *args, npts=npts)


@given(
    args=BY_IDX, include_start=st.booleans(), include_end=st.booleans(), data=st.data()
)
def test_npoints_by_idx_valid_input(args, include_start, include_end, data):
    """``npoints_by_idx`` gives the points asked for, none NaN, latitudes within ±90."""
    npts = data.draw(counts(_minimum(include_start, include_end)), label="npts")
    lons, lats = returns(
        geodesic.npoints_by_idx,
        *args,
        npts=npts,
        include_start=include_start,
        include_end=include_end,
    )
    assert len(lons) == len(lats) == npts
    no_nan(lons)
    no_nan(lats)
    assert (np.abs(lats) <= 90).all()


@given(
    lonlats=st.one_of(LINES, st.tuples(ANY_COORDINATES, ANY_COORDINATES)),
    npts=st.one_of(st.none(), counts()),
)
def test_line_any_input(lonlats, npts):
    """``line`` returns or refuses any positions and any npts."""
    returns_or_refuses(geodesic.line, *lonlats, npts=npts)


@given(lonlats=LINES, npts=st.one_of(st.none(), counts(2)))
def test_line_valid_input(lonlats, npts):
    """``line`` builds a mesh without a NaN point, each latitude within ±90."""
    mesh = returns(geodesic.line, *lonlats, npts=npts)
    no_nan(mesh.points)
    assert (np.abs(from_cartesian(mesh)[:, 1]) <= 90).all()
