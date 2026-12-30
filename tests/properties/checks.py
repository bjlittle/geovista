# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""The checks the property tests share (fuzz spec §2 decision 1, §4.3).

Given any input, a call returns or refuses its argument with ``ValueError`` or
``TypeError``. Given a valid input, it returns, and its result meets a condition.

"""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING
import warnings

import numpy as np

from geovista.common import from_cartesian, wrap

if TYPE_CHECKING:
    from collections.abc import Callable

    from numpy.typing import ArrayLike
    import pyvista as pv

#: The errors with which ``geovista`` refuses an argument.
REFUSALS: tuple[type[Exception], ...] = (ValueError, TypeError)

#: The tolerance, in degrees, of a position recovered from a mesh.
ATOL: float = 1e-4

#: The latitude beyond which a longitude is not checked, as it is lost at a pole.
POLE: float = 89.99


def returns_or_refuses(
    fn: Callable[..., object], /, *args: object, **kwargs: object
) -> None:
    """Call `fn` with any input, which it must return from or refuse.

    A warning that ``geovista`` raises for an input it repairs or drops opens with
    "geovista ", and is expected. Any other warning fails, as does any exception but
    a refusal.

    Parameters
    ----------
    fn : callable
        The call.
    *args : object
        Its positional arguments.
    **kwargs : object
        Its keyword arguments.

    """
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        warnings.filterwarnings("ignore", message="geovista ", category=UserWarning)
        with contextlib.suppress(REFUSALS):
            fn(*args, **kwargs)


def returns[T](fn: Callable[..., T], /, *args: object, **kwargs: object) -> T:
    """Call `fn` with a valid input, which must return without a warning.

    Parameters
    ----------
    fn : callable
        The call.
    *args : object
        Its positional arguments.
    **kwargs : object
        Its keyword arguments.

    Returns
    -------
    object
        What the call returns.

    """
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return fn(*args, **kwargs)


def no_nan(values: ArrayLike) -> None:
    """Assert that no value is NaN.

    Parameters
    ----------
    values : ArrayLike
        The values.

    """
    assert not np.isnan(np.asarray(values, dtype=float)).any(), "NaN from a valid input"


def recovered(mesh: pv.PolyData, xs: ArrayLike, ys: ArrayLike) -> None:
    """Assert that the points of `mesh` are exactly the positions given.

    Each point is one of the positions given, and each position is one of the
    points, so a mesh that drops or merges a position fails. A latitude is
    recovered within :data:`ATOL`, and a longitude within it modulo 360, unless its
    latitude is beyond :data:`POLE`. A longitude is compared as
    :func:`geovista.common.wrap` gives it, which moves one within its tolerance of
    +180 to -180.

    Parameters
    ----------
    mesh : PolyData
        The mesh built from the positions.
    xs : ArrayLike
        The longitudes given.
    ys : ArrayLike
        The latitudes given.

    """
    given = np.column_stack([wrap(np.ravel(xs)), np.ravel(ys)]).astype(float)
    points = from_cartesian(mesh)[:, np.newaxis, :2]
    # match[i, j] is whether point i is position j
    dlat = np.abs(given[:, 1] - points[..., 1])
    dlon = np.abs((given[:, 0] - points[..., 0] + 180) % 360 - 180)
    match = (dlat < ATOL) & ((dlon < ATOL) | (np.abs(given[:, 1]) > POLE))
    stray = points[~match.any(axis=1), 0]
    assert not stray.size, f"points {stray.tolist()} are none of the positions given"
    lost = given[~match.any(axis=0)]
    assert not lost.size, f"positions {lost.tolist()} are none of the points"
