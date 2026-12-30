# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Properties of the :class:`geovista.bridge.Transform` constructors (fuzz spec §4.3).

Each target has two (fuzz spec §2 decision 1): given any input, the call returns or
refuses its argument, and given a valid input, it returns, and its result meets a
condition. Any input is drawn from a target's valid inputs as well as from any
coordinates, so that many of its examples get past the refusal of a position to the
checks that follow.

"""

from __future__ import annotations

from hypothesis import example, given
from hypothesis import strategies as st
import numpy as np

from geovista.bridge import Transform
from geovista.common import from_cartesian, wrap

from .checks import ATOL, POLE, no_nan, recovered, returns, returns_or_refuses
from .strategies import coordinates, latitudes, longitudes, positions


def _any(max_size: int) -> st.SearchStrategy[list[float]]:
    """Draw any coordinates, as any input.

    Parameters
    ----------
    max_size : int
        The most coordinates.

    Returns
    -------
    SearchStrategy
        The strategy.

    """
    return st.lists(coordinates(), max_size=max_size)


def _quads(shape: tuple[int, ...]) -> np.ndarray:
    """Return the connectivity of the cells of a grid of points, as quads.

    Parameters
    ----------
    shape : tuple of int
        The shape of the grid of points.

    Returns
    -------
    ndarray
        The connectivity, of one quad for each cell.

    """
    idx = np.arange(np.prod(shape)).reshape(shape)
    quads = [idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]]
    return np.stack(quads, axis=-1).reshape(-1, 4)


@st.composite
def _grid(draw: st.DrawFn) -> tuple[np.ndarray, np.ndarray]:
    """Draw the points of a valid grid, whose lines are sorted and distinct.

    Parameters
    ----------
    draw : DrawFn
        Hypothesis's draw.

    Returns
    -------
    tuple of ndarray
        The longitudes and the latitudes of the points, 2 to 5 by 2 to 5.

    """
    lons = draw(st.lists(longitudes(), min_size=2, max_size=5, unique=True))
    lats = draw(st.lists(latitudes(), min_size=2, max_size=5, unique=True))
    xs, ys = np.meshgrid(sorted(lons), sorted(lats))
    return xs, ys


@st.composite
def _any_2d(draw: st.DrawFn) -> tuple[np.ndarray, np.ndarray]:
    """Draw any coordinates as two arrays, each with its own shape.

    Parameters
    ----------
    draw : DrawFn
        Hypothesis's draw.

    Returns
    -------
    tuple of ndarray
        The two arrays, each axis of 0 to 4.

    """

    def array() -> np.ndarray:
        shape = draw(st.tuples(st.integers(0, 4), st.integers(0, 4)))
        size = shape[0] * shape[1]
        return np.reshape(
            draw(st.lists(coordinates(), min_size=size, max_size=size)), shape
        )

    return array(), array()


@st.composite
def _any_unstructured(draw: st.DrawFn) -> tuple[list[float], list[float], np.ndarray]:
    """Draw any connectivity, of valid points or of any coordinates.

    Parameters
    ----------
    draw : DrawFn
        Hypothesis's draw.

    Returns
    -------
    tuple
        The x-values, the y-values, and 0 to 4 faces of 2 to 5 indices, from -2
        to one past the points.

    """
    xs, ys = draw(st.one_of(positions(0, 8), st.tuples(_any(8), _any(8))))
    k = max(len(xs), len(ys))
    faces, vertices = draw(st.integers(0, 4)), draw(st.integers(2, 5))
    size = faces * vertices
    indices = draw(st.lists(st.integers(-2, k + 1), min_size=size, max_size=size))
    return xs, ys, np.reshape(indices, (faces, vertices))


#: The valid axes of a grid, in any order.
AXES = st.tuples(
    st.lists(longitudes(), min_size=2, max_size=5),
    st.lists(latitudes(), min_size=2, max_size=5),
)

#: The points of a valid grid.
GRID = _grid()

#: The points of a valid grid, flattened, and the connectivity of its cells.
UNSTRUCTURED = GRID.map(
    lambda grid: (grid[0].ravel(), grid[1].ravel(), _quads(grid[0].shape))
)


@given(lonlats=st.one_of(positions(1, 8), st.tuples(_any(8), _any(8))))
def test_from_points_any_input(lonlats):
    """``from_points`` returns or refuses any positions."""
    returns_or_refuses(Transform.from_points, *lonlats)


@given(lonlats=positions(1, 8))
@example(lonlats=([180.0, 180.0, 179.99922752364012], [90.0, 90.0, 0.0]))
def test_from_points_valid_input(lonlats):
    """``from_points`` keeps each latitude, and each longitude away from a pole.

    A longitude is compared as ``wrap`` gives it, which moves one within its tolerance
    of +180 to -180.

    """
    xs, ys = map(np.asarray, lonlats)
    lons, lats = from_cartesian(returns(Transform.from_points, xs, ys))[:, :2].T
    assert np.allclose(lats, ys, rtol=0, atol=ATOL)
    away = np.abs(ys) < POLE
    assert (np.abs((lons[away] - wrap(xs[away]) + 180) % 360 - 180) < ATOL).all()


@given(axes=st.one_of(AXES, st.tuples(_any(5), _any(5))))
def test_from_1d_any_input(axes):
    """``from_1d`` returns or refuses any axes."""
    returns_or_refuses(Transform.from_1d, *axes)


@given(axes=AXES)
@example(axes=([180.0, 179.99980956418324], [90.0, 0.0]))
def test_from_1d_valid_input(axes):
    """``from_1d`` builds a mesh without a NaN point, whose points are the grid's."""
    mesh = returns(Transform.from_1d, *axes)
    no_nan(mesh.points)
    recovered(mesh, *np.meshgrid(*axes))


@given(grid=st.one_of(GRID, _any_2d()))
def test_from_2d_any_input(grid):
    """``from_2d`` returns or refuses any points."""
    returns_or_refuses(Transform.from_2d, *grid)


@given(grid=GRID)
@example(grid=np.meshgrid([179.9995530072381, 180.0], [0.0, 90.0]))
def test_from_2d_valid_input(grid):
    """``from_2d`` builds a mesh without a NaN point, whose points are the grid's."""
    mesh = returns(Transform.from_2d, *grid)
    no_nan(mesh.points)
    recovered(mesh, *grid)


@given(args=st.one_of(UNSTRUCTURED, _any_unstructured()))
def test_from_unstructured_any_input(args):
    """``from_unstructured`` returns or refuses any points and connectivity."""
    xs, ys, connectivity = args
    returns_or_refuses(Transform.from_unstructured, xs, ys, connectivity=connectivity)


@given(args=UNSTRUCTURED)
@example(
    args=(
        [0.0, 179.99982848268712, 0.0, 179.99982848268712],
        [0.0, 0.0, 90.0, 90.0],
        [[0, 1, 3, 2]],
    )
)
def test_from_unstructured_valid_input(args):
    """``from_unstructured`` builds a mesh without a NaN point, of the grid's points."""
    xs, ys, connectivity = args
    mesh = returns(Transform.from_unstructured, xs, ys, connectivity=connectivity)
    no_nan(mesh.points)
    recovered(mesh, xs, ys)
