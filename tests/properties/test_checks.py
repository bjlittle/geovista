# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for the checks the property tests share (fuzz spec §2 decision 1)."""

from __future__ import annotations

from typing import TYPE_CHECKING
import warnings

import numpy as np
import pytest
import pyvista as pv

from geovista.bridge import Transform

from .checks import ATOL, no_nan, recovered, returns, returns_or_refuses

if TYPE_CHECKING:
    from collections.abc import Callable


def raising(error: Exception) -> Callable[[], None]:
    """Return a function that raises `error`.

    Parameters
    ----------
    error : Exception
        The error to raise.

    Returns
    -------
    callable
        The function.

    """

    def fn() -> None:
        raise error

    return fn


def warning(message: str, category: type[Warning] = UserWarning) -> Callable[[], int]:
    """Return a function that warns `message`, then returns 1.

    Parameters
    ----------
    message : str
        The message of the warning.
    category : type, default=UserWarning
        The category of the warning.

    Returns
    -------
    callable
        The function.

    """

    def fn() -> int:
        warnings.warn(message, category, stacklevel=2)
        return 1

    return fn


@pytest.mark.parametrize("error", [ValueError, TypeError])
def test_refusals_pass(error):
    """A call that refuses its argument passes the any-input check."""
    returns_or_refuses(raising(error("refused")))


def test_other_errors_fail():
    """Any other error fails the any-input check."""
    with pytest.raises(IndexError, match="escaped"):
        returns_or_refuses(raising(IndexError("escaped")))


def test_geovista_warning_expected():
    """A warning of geovista's own is expected of any input."""
    returns_or_refuses(warning("geovista dropped 1 point"))


def test_other_warning_fails():
    """Any other warning fails the any-input check."""
    with pytest.raises(RuntimeWarning, match="invalid value"):
        returns_or_refuses(warning("invalid value encountered", RuntimeWarning))


def test_valid_input_warning_fails():
    """A valid input warns of nothing, not even with geovista's own warning."""
    with pytest.raises(UserWarning, match="geovista dropped"):
        returns(warning("geovista dropped 1 point"))


def test_returns_the_result():
    """returns() gives back what the call returns."""
    assert returns(lambda a, b=0: a + b, 1, b=2) == 3


def test_no_nan():
    """no_nan() passes values without NaN, and fails one with it."""
    no_nan([0.0, 1.0])
    with pytest.raises(AssertionError, match="NaN"):
        no_nan([0.0, np.nan])


def test_recovered():
    """recovered() passes the positions a mesh was built from, and fails others."""
    xs, ys = [10.0, 20.0], [30.0, -45.0]
    mesh = Transform.from_points(xs, ys)
    recovered(mesh, xs, ys)
    with pytest.raises(AssertionError, match="none of the positions"):
        recovered(mesh, xs, [30.0 + 2 * ATOL, -45.0])
    with pytest.raises(AssertionError, match="none of the positions"):
        recovered(mesh, [10.0 + 2 * ATOL, 20.0], ys)


def test_recovered_fails_a_collapsed_mesh():
    """recovered() fails a mesh whose points all sit at one of the positions given."""
    xs, ys = [10.0, 20.0], [30.0, -45.0]
    mesh = Transform.from_points(xs, ys)
    mesh.points[:] = mesh.points[0]
    with pytest.raises(AssertionError, match="none of the points"):
        recovered(mesh, xs, ys)


def test_recovered_fails_an_empty_mesh():
    """recovered() fails a mesh with no points, since it keeps no position given."""
    with pytest.raises(AssertionError, match="none of the points"):
        recovered(pv.PolyData(), [10.0], [30.0])


def test_recovered_ignores_longitude_at_a_pole():
    """A longitude is not checked beyond ±89.99, where it is lost."""
    mesh = Transform.from_points([10.0], [89.995])
    recovered(mesh, [100.0], [89.995])


def test_recovered_at_the_antimeridian():
    """A longitude that geovista wraps to -180 is recovered there, and no other is."""
    mesh = Transform.from_points([179.9998], [0.0])
    recovered(mesh, [179.9998], [0.0])
    with pytest.raises(AssertionError, match="none of the positions"):
        recovered(mesh, [179.99], [0.0])
