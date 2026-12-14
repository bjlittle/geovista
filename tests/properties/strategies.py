# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""The coordinate strategies every property draws from (fuzz spec §4.2).

Each mixes Hypothesis's floats with special values, which it draws on purpose
(fuzz spec §2 decision 4), and lists them first, so that a failure shrinks towards
one.

"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from hypothesis import strategies as st

from geovista.geodesic import GEODESIC_NPTS

if TYPE_CHECKING:
    from hypothesis.strategies import SearchStrategy

#: The special values that :func:`coordinates` draws on purpose.
SPECIALS: tuple[float, ...] = (
    math.inf,
    -math.inf,
    math.nan,
    90.0,
    -90.0,
    180.0,
    -180.0,
    0.0,
)

#: The largest count drawn, so that one example stays quick.
COUNT_MAX: int = GEODESIC_NPTS


def coordinates() -> SearchStrategy[float]:
    """Draw any float, mixed with ±inf, NaN, ±90, ±180 and 0.

    Returns
    -------
    SearchStrategy
        The strategy.

    """
    return st.one_of(st.sampled_from(SPECIALS), st.floats())


def longitudes() -> SearchStrategy[float]:
    """Draw a finite longitude within ±360, mixed with ±180 and 0.

    Returns
    -------
    SearchStrategy
        The strategy.

    """
    return st.one_of(st.sampled_from((180.0, -180.0, 0.0)), st.floats(-360.0, 360.0))


def latitudes() -> SearchStrategy[float]:
    """Draw a finite latitude within ±90, mixed with ±90 and 0.

    Returns
    -------
    SearchStrategy
        The strategy.

    """
    return st.one_of(st.sampled_from((90.0, -90.0, 0.0)), st.floats(-90.0, 90.0))


def counts(minimum: int = -2) -> SearchStrategy[int]:
    """Draw a count, such as `c` or `npts`, from `minimum` to :data:`COUNT_MAX`.

    Parameters
    ----------
    minimum : int, default=-2
        The smallest count drawn. The default draws on both sides of the minimum
        of every count.

    Returns
    -------
    SearchStrategy
        The strategy.

    """
    return st.integers(min_value=minimum, max_value=COUNT_MAX)


@st.composite
def positions(
    draw: st.DrawFn, min_size: int = 1, max_size: int = 6
) -> tuple[list[float], list[float]]:
    """Draw valid longitudes and latitudes, as many of each.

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
