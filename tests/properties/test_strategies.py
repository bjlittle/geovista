# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for the coordinate strategies of the property tests (fuzz spec §4.2)."""

from __future__ import annotations

import functools
import math
from typing import TYPE_CHECKING

from hypothesis import find, given, settings
import numpy as np
import pytest

from .strategies import (
    COUNT_MAX,
    coordinates,
    counts,
    latitudes,
    longitudes,
    positions,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from hypothesis.strategies import SearchStrategy

#: The special values fuzz spec §2 decision 4 names.
SPECIALS_DECIDED = (math.inf, -math.inf, math.nan, 90.0, -90.0, 180.0, -180.0, 0.0)

#: Search the same way on every run.
SEARCH = settings(database=None, derandomize=True, max_examples=1000)

#: How many random byte strings to draw from, as a fuzzer feeds them in a moment.
BYTES = 2000


def same(value: float) -> Callable[[float], bool]:
    """Return a predicate true of `value` alone, NaN included.

    Parameters
    ----------
    value : float
        The value to find.

    Returns
    -------
    callable
        The predicate.

    """
    if math.isnan(value):
        return math.isnan
    return lambda x: x == value


@functools.cache
def drawn(strategy: Callable[[], SearchStrategy[float]]) -> tuple[float, ...]:
    """Return the values `strategy` draws from random bytes, as a fuzzer feeds it.

    Parameters
    ----------
    strategy : callable
        The function returning the strategy.

    Returns
    -------
    tuple of float
        The values drawn.

    """
    values = []

    @settings(database=None)
    @given(strategy())
    def record(value: float) -> None:
        values.append(value)

    rng = np.random.default_rng(0)
    for _ in range(BYTES):
        record.hypothesis.fuzz_one_input(rng.bytes(32))
    return tuple(values)


@pytest.mark.parametrize(
    ("strategy", "value"),
    [
        *[(coordinates, value) for value in SPECIALS_DECIDED],
        *[(longitudes, value) for value in (180.0, -180.0, 0.0)],
        *[(latitudes, value) for value in (90.0, -90.0, 0.0)],
    ],
    ids=lambda arg: getattr(arg, "__name__", str(arg)),
)
def test_draws_each_special_from_bytes(strategy, value):
    """Each strategy draws its special values on purpose (fuzz spec §2 decision 4).

    Hypothesis's own floats draw ±inf, NaN and 0 when Hypothesis searches, but
    almost never from the bytes a fuzzer feeds it, so these are drawn as Atheris
    draws them.
    """
    assert any(same(value)(x) for x in drawn(strategy))


@given(longitudes())
def test_longitudes(lon):
    """longitudes() draws finite floats within ±360."""
    assert math.isfinite(lon)
    assert abs(lon) <= 360


@given(latitudes())
def test_latitudes(lat):
    """latitudes() draws finite floats within ±90."""
    assert math.isfinite(lat)
    assert abs(lat) <= 90


def test_counts_cross_each_minimum():
    """counts() draws below the smallest minimum of a count, 1, and up to COUNT_MAX."""
    assert find(counts(), lambda n: n < 1, settings=SEARCH) < 1
    assert find(counts(), lambda n: n == COUNT_MAX, settings=SEARCH) == COUNT_MAX


@given(counts(2))
def test_counts_from_a_minimum(n):
    """counts(minimum) draws from the minimum to COUNT_MAX."""
    assert 2 <= n <= COUNT_MAX


@given(positions(2, 5))
def test_positions(lonlats):
    """positions() draws as many valid longitudes as latitudes, within its sizes."""
    lons, lats = lonlats
    assert 2 <= len(lons) == len(lats) <= 5
    assert all(math.isfinite(lon) and abs(lon) <= 360 for lon in lons)
    assert all(math.isfinite(lat) and abs(lat) <= 90 for lat in lats)
