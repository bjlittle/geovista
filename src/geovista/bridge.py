# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Transform structured grids and unstructured meshes to PyVista format.

This module provides the :class:`~geovista.bridge.Transform` factory class for
transforming rectilinear, curvilinear, and unstructured geospatial data
into geolocated :mod:`pyvista` mesh instances.

Notes
-----
.. versionadded:: 0.1.0

- :doc:`pyvista:user-guide/what-is-a-mesh`

"""

from __future__ import annotations

import pathlib
from typing import TYPE_CHECKING, cast
import warnings

import lazy_loader as lazy

from .common import (
    GV_FIELD_CRS,
    GV_FIELD_NAME,
    GV_FIELD_ZSCALE,
    ZLEVEL_SCALE,
    VectorLike,
    _missing,
    _missing_and_named,
    _missing_positions,
    _named,
    _refuse_multiple_zlevel,
    _to_cartesian,
    _vectors_to_cartesian,
    cast_UnstructuredGrid_to_PolyData,
    nan_mask,
    to_cartesian,
)
from .crs import WGS84, CRSLike, to_wkt
from .globe import (
    _carried_heights,
    _for_points,
    _heights,
    _on_globe,
    _record_heights,
    _refuse_zlevel,
    _resolve,
)
from .transform import _coordinates, transform_points

if TYPE_CHECKING:
    from collections.abc import Sequence

    import numpy as np
    from numpy.typing import ArrayLike
    import pyproj
    import pyvista as pv

    from .globe import Globe
    from .units import Quantity

# lazy import third-party dependencies
np = lazy.load("numpy")
pv = lazy.load("pyvista")
pyproj = lazy.load("pyproj")
rio = lazy.load("rasterio")

__all__ = [
    "BRIDGE_CLEAN",
    "NAME_CELLS",
    "NAME_POINTS",
    "NAME_VECTORS",
    "RIO_SIEVE_SIZE",
    "PathLike",
    "Shape",
    "Transform",
]

type PathLike = str | pathlib.Path
"""Type alias for an asset file path."""

type Shape = tuple[int, ...]
"""Type alias for a tuple of integers."""

# constants
BRIDGE_CLEAN: bool = False
"""Whether mesh cleaning performed by the bridge."""

NAME_CELLS: str = "cell_data"
"""Default array name for data on the mesh cells."""

NAME_POINTS: str = "point_data"
"""Default array name for data on the mesh points."""

NAME_VECTORS: str = "vector_data"
"""Default array name for mesh vectors."""

RIO_SIEVE_SIZE: int = 800
"""The default size of the :func:`rasterio.features.sieve` filter."""


class Transform:  # numpydoc ignore=PR01
    """Build a mesh from spatial points, connectivity, data and CRS metadata.

    Notes
    -----
    .. versionadded:: 0.1.0

    """

    @staticmethod
    def _as_compatible_data(
        data: ArrayLike,
        n_points: int,
        n_cells: int,
        /,
        *,
        rgb: bool = False,
    ) -> np.ndarray:
        """Ensure data is compatible with the number of mesh points or cells.

        Note that masked values will be filled with NaNs.

        Parameters
        ----------
        data : ArrayLike
            The intended data payload of the mesh.
        n_points : int
            The number of nodes in the mesh.
        n_cells : int
            The number of cells in the mesh.
        rgb : bool, default=False
            Whether the data is an ``RGB`` or ``RGBA`` image.

        Returns
        -------
        ndarray
            The verified data.

        Notes
        -----
        .. versionadded:: 0.1.0

        """
        if data is not None:
            data = np.asanyarray(data)

            if rgb and data.ndim < 2:
                emsg = f"RGB/RGBA image data must be at least 2D, got {data.ndim}D."
                raise ValueError(emsg)

            # the colour channels cannot be inferred once no value is left
            channels = data.shape[-1] if rgb else 1
            size = data.size // channels

            if size not in (n_points, n_cells):
                emsg = (
                    f"Require mesh data with either '{n_points:,d}' points or "
                    f"'{n_cells:,d}' cells, got '{data.size:,d}' values."
                )
                raise ValueError(emsg)

            data = nan_mask(np.ravel(data))

            if rgb:
                # reshape to be (N, 3) or (N, 4) for RGB or RGBA image data
                data = data.reshape(size, channels)

        return data

    @classmethod
    def _associate(
        cls,
        data: ArrayLike,
        n_points: int,
        n_cells: int,
        /,
        *,
        rgb: bool = False,
        kept: np.ndarray | None = None,
    ) -> tuple[np.ndarray, bool]:
        """Verify data for the points or the cells of a mesh, and say which.

        Data given for each face stays on the cells left of them once a face is
        dropped, however many points the mesh has. Data that fits both the points
        and the cells is for the points.

        Parameters
        ----------
        data : ArrayLike
            The intended data payload of the mesh.
        n_points : int
            The number of points in the mesh.
        n_cells : int
            The number of cells in the mesh.
        rgb : bool, default=False
            Whether the data is an ``RGB`` or ``RGBA`` image.
        kept : ndarray, optional
            An ``(M,)`` boolean array that is ``True`` for each of the ``M`` faces
            given that became a cell of the mesh. Data that fits neither the points
            nor the cells, but has a value for each face given, keeps those of the
            cells.

        Returns
        -------
        tuple of ndarray and bool
            The verified data, and whether it is for the cells of the mesh.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        array = np.asanyarray(data)

        # an image of too few dimensions is left for the verification to refuse
        if kept is not None and not (rgb and array.ndim < 2):
            channels = array.shape[-1] if rgb else 1
            size = array.size // channels
            if size == kept.size and size not in (n_points, n_cells):
                cells = array.reshape(size, channels)[kept]
                return cls._as_compatible_data(cells, n_points, n_cells, rgb=rgb), True

        result = cls._as_compatible_data(array, n_points, n_cells, rgb=rgb)
        size = len(result) if rgb else result.size
        return result, size != n_points

    @staticmethod
    def _refuse_missing_bounds(xs: ArrayLike, ys: ArrayLike, /) -> None:
        """Refuse a missing bound, or an infinite one, in either axis.

        A bound is missing when it is masked or NaN, which leaves a gap in its axis.

        Parameters
        ----------
        xs : ArrayLike
            The x-axis bounds, with any ``pint`` quantity read already.
        ys : ArrayLike
            The y-axis bounds, with any ``pint`` quantity read already.

        Raises
        ------
        ValueError
            If a bound is masked, NaN or infinite.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        for name, kind, values in (("xs", "x-axis", xs), ("ys", "y-axis", ys)):
            if n_missing := np.count_nonzero(_missing(values, name=name)):
                emsg = (
                    f"Require an {kind} array with no masked or NaN bounds, "
                    f"got '{n_missing:,d}'."
                )
                raise ValueError(emsg)

    @staticmethod
    def _as_contiguous_1d(
        xs: ArrayLike, ys: ArrayLike
    ) -> tuple[np.ndarray, np.ndarray]:
        """Construct contiguous 1D x-axis and y-axis bounds arrays.

        Verify and return a contiguous (N+1,) x-axis and (M+1,) y-axis
        bounds array, that will be then used afterwards to build a (M, N)
        contiguous quad-mesh consisting of M*N faces. A masked or NaN bound is a
        gap in its axis, so neither array may have one. An infinite bound is
        refused too.

        Parameters
        ----------
        xs : ArrayLike
            A (N+1,) or (N, 2) x-axis array i.e., N-faces in the x-axis.
        ys : ArrayLike
            A (M+1,) or (M, 2) y-axis array i.e., M-faces in the y-axis.

        Returns
        -------
        tuple of ndarray
            The x-values and y-values as contiguous 1D bounds arrays.

        Notes
        -----
        .. versionadded:: 0.1.0

        """
        xs, ys = np.asanyarray(xs), np.asanyarray(ys)

        if xs.ndim not in (1, 2) or (xs.ndim == 2 and xs.shape[1] != 2):
            emsg = (
                "Require a 1D '(N+1,)' x-axis array, or 2D '(N, 2)' "
                f"x-axis array, got {xs.ndim}D '{xs.shape}'."
            )
            raise ValueError(emsg)

        if ys.ndim not in (1, 2) or (ys.ndim == 2 and ys.shape[1] != 2):
            emsg = (
                "Require a 1D '(M+1,)' y-axis array, or 2D '(M, 2)' "
                f"y-axis array, got {ys.ndim}D '{ys.shape}'."
            )
            raise ValueError(emsg)

        if xs.ndim == 1 and xs.size < 2:
            emsg = (
                "Require a 1D x-axis array with minimal shape '(2,)' i.e., "
                "one face with two x-value bounds."
            )
            raise ValueError(emsg)

        if ys.ndim == 1 and ys.size < 2:
            emsg = (
                "Require a 1D y-axis array with minimal shape '(2,)' i.e., "
                "one face with two y-value bounds."
            )
            raise ValueError(emsg)

        # a missing bound is a gap in its axis, and would pass for contiguous below
        Transform._refuse_missing_bounds(xs, ys)

        def _contiguous(bnds: np.ndarray, kind: str) -> np.ndarray:
            """Verify and construct a contiguous bounds array.

            Parameters
            ----------
            bnds : ndarray
                The bounds array.
            kind : str
                The kind of bounds array e.g., 'x-axis' or 'y-axis'.

            Returns
            -------
            ndarray
                The contiguous bounds array.

            """
            left, right = bnds[:-1, 1], bnds[1:, 0]

            if not np.allclose(left, right):
                emsg = (
                    f"The {kind} bounds array, shape '{bnds.shape}', is not contiguous."
                )
                raise ValueError(emsg)

            parts = ([bnds[0, 0]], left, [bnds[-1, -1]])

            return np.concatenate(parts)

        if xs.ndim == 2:
            xs = _contiguous(xs, "x-axis") if xs.size > 2 else xs[0]

        if ys.ndim == 2:
            ys = _contiguous(ys, "y-axis") if ys.size > 2 else ys[0]

        return xs, ys

    @staticmethod
    def _create_connectivity_m1n1(shape: Shape) -> np.ndarray:
        """Create 2D quad-mesh connectivity from node `shape`.

        The connectivity ordering of the quad-mesh face nodes (points) is
        anti-clockwise, as follows:

            3---2
            |   |
            0---1

        Assumes that the associated face node spatial coordinates are
        appropriately ordered.

        Parameters
        ----------
        shape : Shape
            The shape of the 2D mesh nodes.

        Returns
        -------
        ndarray
            The connectivity array of the face-to-node offsets (zero based).

        Notes
        -----
        ..versionadded:: 0.1.0

        For VTK Quadrilateral cell type node ordering see
        https://examples.vtk.org/site/VTKBook/05Chapter5/#54-cell-types.

        """
        # sanity check - internally this should always be the case
        assert len(shape) == 2

        npts = np.prod(shape)
        idxs = np.arange(npts, dtype=np.uint32).reshape(shape)

        nodes_c0 = np.ravel(idxs[1:, :-1]).reshape(-1, 1)
        nodes_c1 = np.ravel(idxs[1:, 1:]).reshape(-1, 1)
        nodes_c2 = np.ravel(idxs[:-1, 1:]).reshape(-1, 1)
        nodes_c3 = np.ravel(idxs[:-1, :-1]).reshape(-1, 1)

        return np.hstack([nodes_c0, nodes_c1, nodes_c2, nodes_c3])

    @staticmethod
    def _create_connectivity_mn4(shape: Shape) -> np.ndarray:
        """Create 2D quad-mesh connectivity from face `shape`.

        The connectivity ordering of the quad-mesh face nodes (points) is
        anti-clockwise, as follows:

            3---2
            |   |
            0---1

        Assumes that the associated face node spatial coordinates are
        appropriately ordered.

        Parameters
        ----------
        shape : Shape
            The shape of the 2D mesh faces.

        Returns
        -------
        ndarray
            The connectivity array of face-to-node offsets (zero-based).

        Notes
        -----
        ..versionadded:: 0.1.0

        For VTK Quadrilateral cell type node ordering see
        https://examples.vtk.org/site/VTKBook/05Chapter5/#54-cell-types.

        """
        # sanity check - internally this should always be the case
        assert len(shape) == 2

        # we know that we can only be dealing with a quad mesh
        npts = np.prod(shape) * 4

        return np.arange(npts, dtype=np.uint32).reshape(-1, 4)

    @staticmethod
    def _drop_missing_faces(
        connectivity: np.ndarray, mask: np.ndarray, /
    ) -> tuple[np.ndarray, np.ndarray]:
        """Drop the faces of the connectivity that use a missing point.

        Such a face would have a vertex with no position. Note that a warning is
        raised for the faces that are dropped.

        Parameters
        ----------
        connectivity : ndarray
            The ``(M, N)`` zero-based connectivity of the ``M`` faces. An index
            that the connectivity masks is no use of its point.
        mask : ndarray
            The boolean mask of the points, which is ``True`` for each point with
            no position.

        Returns
        -------
        tuple of ndarray
            The connectivity of the faces that remain, and an ``(M,)`` boolean
            array that is ``True`` for each of them.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        uses = np.isin(np.ma.getdata(connectivity), np.flatnonzero(mask))
        uses &= ~np.ma.getmaskarray(connectivity)
        kept = ~uses.any(axis=1)

        if not np.all(kept):
            n_dropped = kept.size - np.sum(kept)
            many = n_dropped > 1
            noun, verb, be = ("faces", "use", "are") if many else ("face", "uses", "is")
            wmsg = (
                f"geovista connectivity defines {n_dropped:,} {noun} that {verb} "
                f"a missing point, which {be} dropped."
            )
            # warn where from_unstructured, or the constructor, was called
            warnings.warn(wmsg, stacklevel=4)
            connectivity = connectivity[kept]

        return connectivity, kept

    @staticmethod
    def _transform_present(
        xs: np.ndarray, ys: np.ndarray, crs: CRSLike, mask: np.ndarray | None, /
    ) -> tuple[np.ndarray, np.ndarray]:
        """Transform the points to WGS84, apart from those that are missing.

        The values of a missing point mean nothing, and may lie outside the domain
        of the `crs`. It is given the position of the first point that is present,
        where it cannot stretch the bounds of the mesh.

        Parameters
        ----------
        xs : ndarray
            The 1D x-values of the points, in canonical `crs` units.
        ys : ndarray
            The 1D y-values of the points, in canonical `crs` units.
        crs : CRSLike
            The Coordinate Reference System of the `xs` and `ys`.
        mask : ndarray or None
            The boolean mask of the points, which is ``True`` for each point to
            leave out of the transform. Every point is transformed when ``None``.

        Returns
        -------
        tuple of ndarray
            The longitudes and latitudes of the points.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        if mask is None:
            transformed = transform_points(src_crs=crs, tgt_crs=WGS84, xs=xs, ys=ys)
        else:
            keep = ~mask
            points = transform_points(
                src_crs=crs, tgt_crs=WGS84, xs=xs[keep], ys=ys[keep]
            )
            transformed = np.zeros((xs.size, 3), dtype=points.dtype)
            transformed[keep] = points
            if keep.any():
                transformed[mask] = points[0]

        return transformed[:, 0], transformed[:, 1]

    @staticmethod
    def _verify_2d(xs: np.ndarray, ys: np.ndarray) -> None:
        """Ensure compatible quad-mesh dimensionality and shape.

        Verify the fitness of the provided x-values and y-values to create
        a (M, N) quad-mesh consisting of M*N faces.

        Parameters
        ----------
        xs : ndarray
            A (M+1, N+1) or (M, N, 4) x-axis array.
        ys : ndarray
            A (M+1, N+1) or (M, N, 4) y-axis array.

        Notes
        -----
        .. versionadded:: 0.1.0

        """
        if xs.shape != ys.shape:
            emsg = (
                "Require x-values and y-values with the same shape, got "
                f"'{xs.shape}' and '{ys.shape}' respectively."
            )
            raise ValueError(emsg)

        if xs.ndim not in (2, 3) or (xs.ndim == 3 and xs.shape[2] != 4):
            emsg = (
                "Require 2D x-values with shape '(M+1, N+1)', or 3D "
                f"x-values with shape '(M, N, 4)', got {xs.ndim}D with "
                f"shape '{xs.shape}'."
            )
            raise ValueError(emsg)

        if xs.ndim == 2 and (xs.shape[0] < 2 or xs.shape[1] < 2):
            emsg = (
                "Require a quad-mesh with at least one face and four "
                "points/vertices i.e., minimal shape '(2, 2)', got "
                f"x-values/y-values with shape '{xs.shape}'."
            )
            raise ValueError(emsg)

    @staticmethod
    def _verify_indices(connectivity: np.ndarray, n_points: int) -> None:
        """Ensure each index of the connectivity names one of the points.

        An index that names no point would have VTK read beyond the points (#3088).

        Parameters
        ----------
        connectivity : ndarray
            The connectivity, once its start index is applied. A masked index is
            not a vertex, and is skipped.
        n_points : int
            The number of points given.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        indices = np.ma.compressed(connectivity)
        outside = (indices < 0) | (indices >= n_points)
        if np.any(outside):
            emsg = (
                "Require each connectivity index to name one of the "
                f"{n_points:,d} points given, from 0 to {n_points - 1:,d}, got "
                f"'{indices[outside][0]}'."
            )
            raise ValueError(emsg)

    @staticmethod
    def _verify_connectivity(connectivity: Shape) -> None:
        """Ensure compatible 2D connectivity.

        The connectivity shape must be 2D and contain at least the minimal number of
        indices to construct a mesh with a single triangular face.

        Parameters
        ----------
        connectivity : Shape
            The 2D shape of the connectivity, which must be at least (1, 3)
            for the minimal mesh consisting of one triangular face.

        Notes
        -----
        .. versionadded:: 0.1.0

        """
        if len(connectivity) != 2:
            emsg = (
                "Require a 2D '(M, N)' connectivity array, defining the "
                "N indices for each of the M-faces of the mesh, got "
                f"{len(connectivity)}D connectivity array with shape "
                f"'{connectivity}'."
            )
            raise ValueError(emsg)

        if connectivity[1] < 3:
            emsg = (
                "Require a connectivity array defining at least 3 vertices "
                "per mesh face (triangles) i.e., minimal shape '(M, 3)', got "
                f"connectivity with shape '{connectivity}'."
            )
            raise ValueError(emsg)

    @classmethod
    def from_1d(
        cls,
        xs: ArrayLike | Quantity,
        ys: ArrayLike | Quantity,
        /,
        *,
        data: ArrayLike | None = None,
        name: str | None = None,
        crs: CRSLike | None = None,
        rgb: bool | None = False,
        globe: Globe | None = None,
        zlevel: int | None = None,
        zscale: float | None = None,
        height: ArrayLike | Quantity | None = None,
        depth: ArrayLike | Quantity | None = None,
        vertical_units: str | None = None,
        clean: bool | None = None,
    ) -> pv.PolyData:
        """Build a quad-faced mesh from contiguous 1D x-values and y-values.

        This allows the construction of a uniform or rectilinear quad-faced
        ``(M, N)`` mesh grid, where the mesh has ``M``-faces in the y-axis, and
        ``N``-faces in the x-axis, resulting in a mesh consisting of ``M*N`` faces.

        The provided `xs` and `ys` will be projected from their `crs` to
        geographic longitude and latitude values.

        A masked or NaN value in `xs` or `ys` is a gap in its axis, and is refused,
        as is an infinite one.

        Parameters
        ----------
        xs : ArrayLike or pint.Quantity
            A 1D array of x-values, in canonical `crs` units, defining the
            contiguous face x-value boundaries of the mesh. Creating a mesh
            with ``N``-faces in the `crs` x-axis requires a ``(N+1,)`` array.
            Alternatively, a ``(N, 2)`` contiguous bounds array may be provided.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `ys` as a quantity too.
        ys : ArrayLike or pint.Quantity
            A 1D array of y-values, in canonical `crs` units, defining the
            contiguous face y-value boundaries of the mesh. Creating a mesh
            with ``M``-faces in the `crs` y-axis requires a ``(M+1,)`` array.
            Alternatively, a ``(M, 2)`` contiguous bounds array may be provided.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `xs` as a quantity too.
        data : ArrayLike, optional
            Data to be optionally attached to the mesh. The size of the data
            must match either the shape of the fully formed mesh points
            ``(M+1)*(N+1)``,
            or the number of mesh faces, ``M*N`` (but see the `rgb` parameter).
        name : str, optional
            The name of the optional data array to be attached to the mesh. If
            `data` is provided but with no `name`, defaults to either
            :data:`NAME_POINTS` or :data:`NAME_CELLS`.
        crs : CRSLike, optional
            The Coordinate Reference System of the provided `xs` and `ys`. May
            be anything accepted by :meth:`pyproj.crs.CRS.from_user_input`. Defaults
            to ``EPSG:4326`` i.e., ``WGS 84``.
        rgb : bool, default=False
            Whether `data` is an ``RGB`` or ``RGBA`` image. When ``rgb=True``,
            `data` is expected to have an extra dimension for the colour
            channels (length ``3`` or ``4``).
        globe : :class:`~geovista.globe.Globe`, optional
            The globe the mesh is built on, which it records. Defaults to
            ``Globe()``.
        zlevel : int, default=0
            The z-axis level. Used in combination with the `zscale` to offset the
            render radius of the `globe` by a proportional amount i.e.,
            ``render_radius * zlevel * zscale``.
        zscale : float, optional
            The proportional multiplier for z-axis `zlevel`. Defaults to
            :data:`~geovista.common.ZLEVEL_SCALE`.
        height : ArrayLike or pint.Quantity, optional
            The height of each point above mean sea level, in the order of the
            points as point `data` is, or one height for the whole mesh. A plain
            number is in metres, unless `vertical_units` names another unit,
            and a ``pint`` quantity carries its own. A masked or NaN height is
            missing, and drawn at sea level. It is never given with a `zlevel`
            other than 0, and is stored as :data:`~geovista.common.GV_POINT_HEIGHT`.
        depth : ArrayLike or pint.Quantity, optional
            The depth of each point below mean sea level, positive downward, in
            the forms of `height`, which it negates. It is never given with
            `height`.
        vertical_units : str, optional
            The CF unit string of a `height` or `depth` given as plain numbers,
            read by :func:`geovista.units.to_metres`.
        clean : bool, optional
            Specify whether to merge duplicate points, remove unused points,
            and/or remove degenerate cells in the resultant mesh. See
            :meth:`pyvista.PolyDataFilters.clean`. Defaults to
            :data:`BRIDGE_CLEAN`.

        Returns
        -------
        PolyData
            The quad-faced spherical mesh.

        Notes
        -----
        .. versionadded:: 0.1.0

        """
        xs, ys = cls._as_contiguous_1d(*_coordinates(xs, ys, crs))
        mxs, mys = np.meshgrid(xs, ys, indexing="xy")
        return Transform.from_2d(
            mxs,
            mys,
            data=data,
            name=name,
            crs=crs,
            globe=globe,
            zlevel=zlevel,
            zscale=zscale,
            height=height,
            depth=depth,
            vertical_units=vertical_units,
            clean=clean,
            rgb=rgb,
        )

    @classmethod
    def _connectivity_2d(cls, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
        """Create the connectivity of the quad-faces of a 2D mesh.

        Parameters
        ----------
        xs : ndarray
            The ``(M+1, N+1)`` or ``(M, N, 4)`` x-values of the mesh.
        ys : ndarray
            The y-values of the mesh, in the shape of `xs`.

        Returns
        -------
        ndarray
            The ``(M*N, 4)`` zero-based connectivity of the quad-faces.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        cls._verify_2d(xs, ys)
        shape, ndim = xs.shape, xs.ndim

        points_shape: tuple[int, int]
        if ndim == 2:
            # we have shape (M+1, N+1)
            rows, cols = points_shape = shape
            cells_shape = (rows - 1, cols - 1)
        else:
            # we have shape (M, N, 4)
            rows, cols = cells_shape = shape[:-1]
            points_shape = (rows + 1, cols + 1)

        # generate connectivity (topology) map of indices into the geometry
        connectivity: np.ndarray = (
            cls._create_connectivity_m1n1(points_shape)
            if ndim == 2
            else cls._create_connectivity_mn4(cells_shape)
        )
        return connectivity

    @classmethod
    def from_2d(
        cls,
        xs: ArrayLike | Quantity,
        ys: ArrayLike | Quantity,
        /,
        *,
        data: ArrayLike | None = None,
        name: str | None = None,
        crs: CRSLike | None = None,
        rgb: bool | None = False,
        globe: Globe | None = None,
        zlevel: int | None = None,
        zscale: float | None = None,
        height: ArrayLike | Quantity | None = None,
        depth: ArrayLike | Quantity | None = None,
        vertical_units: str | None = None,
        clean: bool | None = None,
    ) -> pv.PolyData:
        """Build a quad-faced mesh from 2D x-values and y-values.

        This allows the construction of a uniform, rectilinear or curvilinear
        quad-faced ``(M, N)`` mesh grid, where the mesh has ``M``-faces in the y-axis,
        and ``N``-faces in the x-axis, resulting in a mesh consisting of ``M*N`` faces.

        The provided `xs` and `ys` define the four vertices of each quad-face
        in the mesh for the native `crs`, which will then be projected to
        geographic longitude and latitude values.

        A quad-face with a missing vertex, one whose x or y value is masked or NaN,
        is dropped, with a warning, and `data` with a value for each quad-face
        keeps only the values of the faces that remain. An infinite x or y value is
        refused.

        Parameters
        ----------
        xs : ArrayLike or pint.Quantity
            A 2D array of x-values, in canonical `crs` units, defining the
            face x-value boundaries of the mesh. Creating a ``(M, N)`` mesh
            requires a ``(M+1, N+1)`` x-axis array. Alternatively, a ``(M, N, 4)``
            array may be provided.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `ys` as a quantity too.
        ys : ArrayLike or pint.Quantity
            A 2D array of y-values, in canonical `crs` units, defining the
            face y-value boundaries of the mesh. Creating a ``(M, N)`` mesh
            requires a ``(M+1, N+1)`` y-axis array. Alternatively, a ``(M, N, 4)``
            array may be provided.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `xs` as a quantity too.
        data : ArrayLike, optional
            Data to be optionally attached to the mesh. The size of the data
            must match either the shape of the fully formed mesh points
            ``(M+1)*(N+1)``,
            or the number of mesh faces, ``M*N`` (but see the `rgb` parameter).
        name : str, optional
            The name of the optional data array to be attached to the mesh. If
            `data` is provided but with no `name`, defaults to either
            :data:`NAME_POINTS` or :data:`NAME_CELLS`.
        crs : CRSLike, optional
            The Coordinate Reference System of the provided `xs` and `ys`. May
            be anything accepted by :meth:`pyproj.crs.CRS.from_user_input`. Defaults
            to ``EPSG:4326`` i.e., ``WGS 84``.
        rgb : bool, default=False
            Whether `data` is an ``RGB`` or ``RGBA`` image. When ``rgb=True``,
            `data` is expected to have an extra dimension for the colour
            channels (length ``3`` or ``4``).
        globe : :class:`~geovista.globe.Globe`, optional
            The globe the mesh is built on, which it records. Defaults to
            ``Globe()``.
        zlevel : int, default=0
            The z-axis level. Used in combination with the `zscale` to offset the
            render radius of the `globe` by a proportional amount i.e.,
            ``render_radius * zlevel * zscale``.
        zscale : float, optional
            The proportional multiplier for z-axis `zlevel`. Defaults to
            :data:`~geovista.common.ZLEVEL_SCALE`.
        height : ArrayLike or pint.Quantity, optional
            The height of each point above mean sea level, in the order of the
            points as point `data` is, or one height for the whole mesh. A plain
            number is in metres, unless `vertical_units` names another unit,
            and a ``pint`` quantity carries its own. A masked or NaN height is
            missing, and drawn at sea level. It is never given with a `zlevel`
            other than 0, and is stored as :data:`~geovista.common.GV_POINT_HEIGHT`.
        depth : ArrayLike or pint.Quantity, optional
            The depth of each point below mean sea level, positive downward, in
            the forms of `height`, which it negates. It is never given with
            `height`.
        vertical_units : str, optional
            The CF unit string of a `height` or `depth` given as plain numbers,
            read by :func:`geovista.units.to_metres`.
        clean : bool, optional
            Specify whether to merge duplicate points, remove unused points,
            and/or remove degenerate cells in the resultant mesh. See
            :meth:`pyvista.PolyDataFilters.clean`. Defaults to
            :data:`BRIDGE_CLEAN`.

        Returns
        -------
        PolyData
            The quad-faced spherical mesh.

        Notes
        -----
        .. versionadded:: 0.1.0

        """
        xs, ys = map(np.asanyarray, _coordinates(xs, ys, crs))
        connectivity = cls._connectivity_2d(xs, ys)

        return Transform.from_unstructured(
            xs,
            ys,
            connectivity=connectivity,
            data=data,
            name=name,
            crs=crs,
            globe=globe,
            zlevel=zlevel,
            zscale=zscale,
            height=height,
            depth=depth,
            vertical_units=vertical_units,
            clean=clean,
            rgb=rgb,
        )

    @staticmethod
    def _warn_dropped(missing: np.ndarray, named: list[str], /) -> None:
        """Warn that a point cloud drops its missing points, counting them.

        Parameters
        ----------
        missing : ndarray of bool
            ``True`` for each point given that is missing, at least one of them.
        named : list of str
            The names of the coordinates masked or NaN.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        count, total = int(np.count_nonzero(missing)), missing.size
        where = f"where {_named(named)} masked or NaN"

        if count == total:
            wmsg = (
                f"geovista dropped every point of the point cloud ({total:,}), "
                f"{where}, so it has no points."
            )
        else:
            wmsg = (
                f"geovista dropped {count:,} of {total:,} points from the point "
                f"cloud, {where}."
            )

        # the caller of from_points, through _drop_missing
        warnings.warn(wmsg, stacklevel=4)

    @classmethod
    def _drop_missing(
        cls,
        xs: np.ndarray,
        ys: np.ndarray,
        /,
        *,
        data: ArrayLike | None,
        heights: np.ndarray | None,
        zlevel: int | ArrayLike | None,
    ) -> tuple[
        np.ndarray,
        np.ndarray,
        slice | np.ndarray,
        ArrayLike | None,
        np.ndarray | None,
        int | ArrayLike | None,
    ]:
        """Drop the missing points of a cloud, with their entry in each array for them.

        A point is missing when its x or y value is masked or NaN, and an infinite
        value is refused (positions spec §4.1). The points are paired in order, as
        the transform pairs them, so points of different sizes are left to the
        transform to refuse. A cloud has no topology, so once a point is dropped,
        the points and each array given for them are taken as one sequence
        (positions spec §4.5). An array of another count is refused before the
        warning, as it is when no point is missing, and never paired with the
        points kept.

        Parameters
        ----------
        xs : ndarray
            The x-values of the points, with any ``pint`` quantity read already.
        ys : ndarray
            The y-values of the points, with any ``pint`` quantity read already.
        data : ArrayLike, optional
            The data of the points.
        heights : ndarray, optional
            The heights of the points, one for each point given.
        zlevel : int or ArrayLike, optional
            The z-levels of the points.

        Returns
        -------
        ndarray
            The x-values of the points kept, or `xs` when none is missing.
        ndarray
            The y-values of the points kept, or `ys` when none is missing.
        slice or ndarray of bool
            ``True`` for each point given that is kept, in C order, or a slice of
            every point when none is missing.
        ArrayLike or None
            The `data` of the points kept.
        ndarray or None
            The `heights` of the points kept.
        int or ArrayLike or None
            The `zlevel` of the points kept.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        every = slice(None)
        if xs.size != ys.size:
            return xs, ys, every, data, heights, zlevel

        missing, named = _missing_and_named(
            xs.ravel(), ys.ravel(), x_name="xs", y_name="ys"
        )
        if not np.any(missing):
            return xs, ys, every, data, heights, zlevel

        kept = ~missing
        data = cls._cut_points(data, missing.size, kept)
        zlevel = cls._cut_zlevel(zlevel, xs.shape, kept)
        cls._warn_dropped(missing, named)

        # a list holding None reads as floats, and the values under a mask go
        xs = np.asarray(np.ma.getdata(xs), dtype=float).ravel()[kept]
        ys = np.asarray(np.ma.getdata(ys), dtype=float).ravel()[kept]
        if heights is not None:
            heights = heights[kept]

        return xs, ys, kept, data, heights, zlevel

    @classmethod
    def _cut_points(
        cls, values: ArrayLike | None, n_points: int, kept: np.ndarray, /
    ) -> np.ndarray | None:
        """Keep the values of the points kept, given one value for each point.

        Parameters
        ----------
        values : ArrayLike, optional
            The values, one for each point given.
        n_points : int
            The number of points given.
        kept : ndarray of bool
            ``True`` for each point given that is kept, in C order.

        Returns
        -------
        ndarray or None
            The values of the points kept, raveled, with any masked value as NaN.

        Raises
        ------
        ValueError
            If `values` are not one for each point given, as when no point is
            missing.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        if values is None:
            return None

        # a point cloud has a cell for each point, so it is checked as one
        array = cls._as_compatible_data(values, n_points, n_points)
        result: np.ndarray = array.ravel()[kept]
        return result

    @staticmethod
    def _cut_zlevel(
        zlevel: int | ArrayLike | None, shape: tuple[int, ...], kept: np.ndarray, /
    ) -> int | ArrayLike | None:
        """Keep the z-levels of the points kept, from an array of them.

        Parameters
        ----------
        zlevel : int or ArrayLike, optional
            The z-levels, which are cut only when there is more than one.
        shape : tuple of int
            The shape of the points given.
        kept : ndarray of bool
            ``True`` for each point given that is kept, in C order.

        Returns
        -------
        int or ArrayLike or None
            The z-levels of the points kept, raveled, or `zlevel` as given.

        Raises
        ------
        ValueError
            If `zlevel` does not broadcast to the `shape` of the points given, as
            when no point is missing.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        if zlevel is None or np.size(zlevel) == 1:
            return zlevel

        try:
            levels = np.broadcast_to(np.asanyarray(zlevel), shape)
        except ValueError as err:
            # the refusal of _to_cartesian, for the points given
            emsg = (
                f"Cannot broadcast zlevel with shape {np.atleast_1d(zlevel).shape} "
                f"to longitude/latitude shape {shape}."
            )
            raise ValueError(emsg) from err

        result: np.ndarray = levels.ravel()[kept]
        return result

    @staticmethod
    def _attach_vectors(mesh: pv.PolyData, name: str, vectors: np.ndarray, /) -> None:
        """Attach vectors to a point cloud, as its active vectors.

        Parameters
        ----------
        mesh : PolyData
            The point cloud, which may have no points.
        name : str
            The name of the vectors.
        vectors : ndarray
            The vectors, a row of three components for each point.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        if mesh.n_points:
            mesh[name] = vectors
        else:
            # pyvista refuses an empty array of three components, so a cloud
            # with no points takes its vectors from VTK instead
            mesh.GetPointData().AddArray(pv.convert_array(vectors, name=name))

        mesh.set_active_vectors(name)

    @classmethod
    def from_points(
        cls,
        xs: ArrayLike | Quantity,
        ys: ArrayLike | Quantity,
        /,
        *,
        data: ArrayLike | None = None,
        name: str | None = None,
        crs: CRSLike | None = None,
        globe: Globe | None = None,
        zlevel: int | ArrayLike | None = None,
        zscale: float | None = None,
        height: ArrayLike | Quantity | None = None,
        depth: ArrayLike | Quantity | None = None,
        vertical_units: str | None = None,
        clean: bool | None = None,
        vectors: VectorLike | None = None,
        vectors_crs: CRSLike | None = None,
        vectors_name: str | None = None,
    ) -> pv.PolyData:
        """Build a point-cloud mesh from x-values, y-values and z-levels.

        Note that optional mesh `data` or `vectors` must be in the same order
        as the spatial points.

        Parameters
        ----------
        xs : ArrayLike or pint.Quantity
            A 1D, 2D or 3D array of point-cloud x-values, in canonical `crs` units.
            Must have the same shape as the `ys`.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `ys` as a quantity too.
            A point whose `xs` or `ys` is masked or NaN is missing. It is dropped
            with a warning, along with its entries in `data`, `vectors`, the heights
            and a `zlevel` array (positions spec §4.5). An infinite value is refused.
        ys : ArrayLike or pint.Quantity
            A 1D, 2D or 3D array of point-cloud y-values, in canonical `crs` units.
            Must have the same shape as the `xs`.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `xs` as a quantity too.
            A missing point is dropped, as for `xs`.
        data : ArrayLike, optional
            Data to be optionally attached to the mesh points defined by
            `xs` and `ys`.
        name : str, optional
            The name of the optional data array to be attached to the mesh. If `data`
            is provided but with no `name`, defaults to :data:`NAME_POINTS`.
        crs : CRSLike, optional
            The Coordinate Reference System of the provided `xs` and `ys`. May
            be anything accepted by :meth:`pyproj.crs.CRS.from_user_input`. Defaults
            to ``EPSG:4326`` i.e., ``WGS 84``.
        globe : :class:`~geovista.globe.Globe`, optional
            The globe the mesh is built on, which it records. Defaults to
            ``Globe()``.
        zlevel : int or ArrayLike, default=0
            The z-axis level. Used in combination with the `zscale` to offset the
            render radius of the `globe` by a proportional amount i.e.,
            ``render_radius * zlevel * zscale``.
            If `zlevel` is not a scalar, then its shape must match or broadcast
            with the shape of the `xs` and `ys`.
        zscale : float, optional
            The proportional multiplier for z-axis `zlevel`. Defaults to
            :data:`~geovista.common.ZLEVEL_SCALE`.
        height : ArrayLike or pint.Quantity, optional
            The height of each point above mean sea level, in the order of the
            points as point `data` is, or one height for the whole mesh. A plain
            number is in metres, unless `vertical_units` names another unit,
            and a ``pint`` quantity carries its own. A masked or NaN height is
            missing, and drawn at sea level. It is never given with a `zlevel`
            other than 0, and is stored as :data:`~geovista.common.GV_POINT_HEIGHT`.
        depth : ArrayLike or pint.Quantity, optional
            The depth of each point below mean sea level, positive downward, in
            the forms of `height`, which it negates. It is never given with
            `height`.
        vertical_units : str, optional
            The CF unit string of a `height` or `depth` given as plain numbers,
            read by :func:`geovista.units.to_metres`.
        clean : bool, optional
            Specify whether to merge duplicate points. See
            :meth:`pyvista.PolyDataFilters.clean`. Defaults to
            :data:`BRIDGE_CLEAN`. A cloud with no points is left as built,
            with its arrays.
        vectors : VectorLike, optional
            A tuple of 2 or 3 arrays of the same shape as `xs` and `ys`.
            These give eastward (``U``), northward (``V``) and optionally
            upward (``W``) vector components, which are converted to an ``[N, 3]``
            array of 3D vectors and attached to the resultant mesh, see
            `vectors_name`. This can be used to generate glyphs (such as arrows)
            and streamlines.
        vectors_crs : CRSLike, optional
            The Coordinate Reference System of the provided `vectors`. May be anything
            accepted by :meth:`pyproj.crs.CRS.from_user_input`. Defaults to the same
            as `crs`.  Note that `vectors_crs` only specifies horizontal orientation
            of the vectors. Their magnitudes are always spatial distance, and the
            vertical component is always radial (i.e., "upwards").
        vectors_name : str, optional
            The name of the vectors array to be attached to the mesh. If
            `vectors` is provided but with no `vectors_name`, defaults to
            :data:`NAME_VECTORS`.

        Returns
        -------
        PolyData
            The point-cloud mesh with optional vectors attached.

        Notes
        -----
        .. versionadded:: 0.2.0

        """
        xs, ys = map(np.atleast_1d, _coordinates(xs, ys, crs))

        if clean is None:
            clean = BRIDGE_CLEAN

        globe = _resolve(globe)
        radius = globe.render_radius
        zscale = ZLEVEL_SCALE if zscale is None else float(zscale)

        # the heights of the points, refused before any point is transformed
        heights = _heights(height, depth, vertical_units, crs=crs)
        if heights is not None:
            _refuse_zlevel(zlevel)
            heights = _for_points(heights, xs.size, 0)
            # a cloud with heights carries no z-level (heights spec §4.3)
            zlevel = None

        # vectors carry no z-level array, which is refused as given, before any
        # point is dropped (positions spec §8 item 4)
        if vectors is not None:
            _refuse_multiple_zlevel(zlevel)

        # a missing point is dropped before any point is transformed, with its
        # entry in every array given for each point (positions spec §4.5)
        given = xs.shape
        xs, ys, kept, data, heights, zlevel = cls._drop_missing(
            xs, ys, data=data, heights=heights, zlevel=zlevel
        )

        if crs is None:
            crs = WGS84

        # a point cloud has no topology, so points of any shape are transformed
        # to WGS84 as one sequence, then given the shape of the xs back for a
        # zlevel array to broadcast against
        shape = xs.shape
        xs, ys = xs.ravel(), ys.ravel()
        transformed = transform_points(src_crs=crs, tgt_crs=WGS84, xs=xs, ys=ys)
        lons = transformed[:, 0].reshape(shape)
        lats = transformed[:, 1].reshape(shape)

        # convert lat/lon to cartesian xyz, at the heights of the points if given
        if heights is None:
            xyz = _to_cartesian(lons, lats, radius=radius, zlevel=zlevel, zscale=zscale)
        else:
            xyz = _on_globe(globe, lons, lats, heights)

        # create the point-cloud mesh
        mesh = pv.PolyData(xyz)

        # attach the pyproj crs serialized as ogc wkt
        to_wkt(mesh, WGS84)

        # record the globe the cloud is built on, and the zscale of its levels,
        # or the heights of its points, which encode no level
        globe.to_mesh(mesh)
        if heights is None:
            mesh.field_data[GV_FIELD_ZSCALE] = np.array([zscale])
        else:
            _record_heights(mesh, heights)

        # attach any optional data to the mesh
        if data is not None:
            data = cls._as_compatible_data(data, mesh.n_points, mesh.n_cells)

            if not name:
                name = NAME_POINTS

            mesh.field_data[GV_FIELD_NAME] = np.array([name])
            mesh[name] = data

        if vectors is not None:
            # TODO @pp-mo: This section is very long, consider refactor
            if not vectors_name:
                vectors_name = NAME_VECTORS

            # a caller may pass anything at runtime, and something without a
            # length, such as a scalar or a generator, is no tuple of components
            try:
                n_components = len(vectors)
            except TypeError:
                n_components = 0

            if n_components not in (2, 3):
                emsg = "'vectors' must be an iterable of 2 or 3 array-likes."
                raise ValueError(emsg)

            # each component follows the points, so it must have their shape before
            # both are taken as one sequence, or a component of the right size
            # but another layout would land its values on the wrong points
            components = [np.asanyarray(component) for component in vectors]
            if any(component.shape != given for component in components):
                shapes = [component.shape for component in components]
                emsg = (
                    "Cannot build vectors, each component of 'vectors' requires the "
                    f"shape of 'xs' {given}, got {shapes}."
                )
                raise ValueError(emsg)

            # unpack vector components to UVW, one for each point in sequence,
            # without those of the points dropped
            components = [component.ravel()[kept] for component in components]
            us, vs = components[:2]
            ws = components[2] if len(components) == 3 else np.zeros_like(us)

            if vectors_crs is None:
                # Vectors CRS defaults to points CRS
                # NOTE: vectors may have a different CRS than the input points.
                # The only likely usage is for true-lat-lon winds with locations on a
                # rotated grid or similar, but we probably do need to support that.
                vectors_crs = crs

            # sanity check the vectors crs
            vectors_crs = pyproj.CRS.from_user_input(vectors_crs)

            if vectors_crs == WGS84:
                vector_xs = lons.ravel()
                vector_ys = lats.ravel()
                post_rotate_matrix = None
            else:
                # The supplied UVW vectors are for a "different" orientation
                # than standard lat-lon, so will need rotating afterwards.
                # We can only do this for specific CRS types where we know how
                # to find its pole.
                axis_info = getattr(vectors_crs, "axis_info", [])
                valid = len(axis_info) >= 2 and all(
                    hasattr(x, "name") for x in axis_info
                )

                if valid:
                    axis_names = [axis.name for axis in axis_info]
                    valid = axis_names[:2] == ["Longitude", "Latitude"]

                if not valid:
                    msg = (
                        "Cannot determine wind directions : Target CRS type is not "
                        f"supported for grid orientation decoding : {vectors_crs}."
                    )
                    raise ValueError(msg)

                # For a CRS with longitude and latitude axes, its axes determine the
                # east-wards and north-wards directions of surface-oriented vectors.
                # This means we can calculate the xyz vectors for the input points in
                # vector coordinates, and afterwards rotate them to the display.
                # TODO @pp-mo: Support other common cases as needed, for example OSGB
                #              or Mercator. There may be no general solution.

                # Calculate post-rotate matrix, so "vectors @= post_rotate_matrix"
                # transform the equivalent of the x,y,z basis vectors
                bases_x = np.array([0, 90, 0])
                bases_y = np.array([0, 0, 90])
                transformed_bases = transform_points(
                    src_crs=vectors_crs, tgt_crs=WGS84, xs=bases_x, ys=bases_y
                )
                cartesian_bases = to_cartesian(
                    transformed_bases[:, 0], transformed_bases[:, 1]
                )
                post_rotate_matrix = np.array(cartesian_bases).T

                # We will also need points as lons+lats **in the vector CRS** to
                # calculate the vectors (i.e., oriented to "its" northward + eastward).
                vector_xs = xs
                vector_ys = ys

                if vectors_crs != crs:
                    transformed = transform_points(
                        src_crs=crs, tgt_crs=vectors_crs, xs=xs, ys=ys
                    )
                    vector_xs, vector_ys = transformed[:, 0], transformed[:, 1]

            xx, yy, zz = _vectors_to_cartesian(
                lons=vector_xs,
                lats=vector_ys,
                vectors=(us, vs, ws),
                radius=radius,
                zlevel=zlevel,
                zscale=zscale,
            )
            mesh_vectors = np.vstack((xx, yy, zz)).T

            if post_rotate_matrix is not None:
                # At this point, vectors are correct xyz's for the original points
                # in 'vector_crs', but not ready for plotting since the "true"
                # point locations are different : hence apply "post-rotation".
                # TODO @pp-mo: Replace np.dot with '@' when masked-array multiply bug
                #              bug is fixed, see https://github.com/numpy/numpy/issues/14992
                mesh_vectors = np.dot(post_rotate_matrix, mesh_vectors.T).T

            cls._attach_vectors(mesh, vectors_name, mesh_vectors)

        # clean the mesh, unless it has no points to merge, since VTK then drops
        # every array of the cloud
        if clean and mesh.n_points:
            mesh.clean(inplace=True)

        return mesh

    @classmethod
    def from_tiff(
        cls,
        fname: PathLike,
        /,
        *,
        name: str | None = None,
        band: int = 1,
        rgb: bool | None = False,
        sieve: bool | None = False,
        size: int | None = None,
        extract: bool | None = False,
        globe: Globe | None = None,
        zlevel: int | None = None,
        zscale: float | None = None,
        clean: bool | None = None,
    ) -> pv.PolyData:
        """Build a quad-faced mesh from the GeoTIFF.

        Note that the GeoTIFF data will be located on the ``points``
        of the resultant mesh.

        Parameters
        ----------
        fname : PathLike
            The file path to the GeoTIFF.
        name : str, optional
            The name of the GeoTIFF data array to be attached to the mesh.
            Defaults to :data:`NAME_POINTS`. Note that ``{units}`` may be
            used as a placeholder for the units of the data array e.g.,
            ``"Elevation / {units}"``.
        band : int, default=1
            The band index to read from the GeoTIFF. Note that the `band`
            index is one-based.
        rgb : bool, default=False
            Specify whether to read the GeoTIFF as an ``RGB`` or ``RGBA`` image.
            When ``rgb=True``, the `band` index is ignored.
        sieve : bool, default=False
            Specify whether to sieve the GeoTIFF mask to remove small connected
            regions. See :func:`rasterio.features.sieve` for more information.
        size : int, optional
            The size of the `sieve` filter. Defaults to :data:`RIO_SIEVE_SIZE`.
        extract : bool, default=False
            Specify whether to extract cells from the mesh with no masked points.
        globe : :class:`~geovista.globe.Globe`, optional
            The globe the mesh is built on, which it records. Defaults to
            ``Globe()``.
        zlevel : int, default=0
            The z-axis level. Used in combination with the `zscale` to offset the
            render radius of the `globe` by a proportional amount i.e.,
            ``render_radius * zlevel * zscale``.
        zscale : float, optional
            The proportional multiplier for z-axis `zlevel`. Defaults to
            :data:`~geovista.common.ZLEVEL_SCALE`.
        clean : bool, optional
            Specify whether to merge duplicate points, remove unused points,
            and/or remove degenerate cells in the resultant mesh. See
            :meth:`pyvista.PolyDataFilters.clean`. Defaults to
            :data:`BRIDGE_CLEAN`.

        Returns
        -------
        PolyData
            The GeoTIFF spherical mesh.

        Notes
        -----
        .. versionadded:: 0.5.0

        .. attention:: Optional package dependency :mod:`rasterio` is required.

        Examples
        --------
        >>> from geovista import GeoPlotter, Transform
        >>> from geovista.pantry import fetch_raster
        >>> from geovista.pantry.textures import natural_earth_1

        Render the GeoTIFF ``RGB`` image as a geolocated mesh.

        First, :func:`rasterio.features.sieve` the GeoTIFF image to remove several
        unwanted masked regions within the interior of the image, due to a lack of
        dynamic range in the ``uint8`` image data. Then, extract the mesh to remove
        cells with no masked points.

        >>> fname = fetch_raster("bahamas_rgb.tif")
        >>> mesh = Transform.from_tiff(fname, rgb=True, sieve=True, extract=True)

        Now render the result:

        >>> p = GeoPlotter()
        >>> _ = p.add_mesh(mesh, rgb=True)
        >>> p.view_poi()
        >>> _ = p.add_base_layer(texture=natural_earth_1(), zlevel=0)
        >>> _ = p.add_coastlines(color="white")
        >>> p.show()

        """
        try:
            import rasterio as rio  # noqa: PLC0415
        except ImportError:
            emsg = (
                "Optional dependency 'rasterio' is required to read GeoTIFF files. "
                "Use pip or conda to install."
            )
            raise ImportError(emsg) from None

        if isinstance(fname, str):
            fname = pathlib.Path(fname)

        fname = fname.resolve(strict=True)

        if size is None:
            size = RIO_SIEVE_SIZE

        with rio.open(fname, mode="r") as src:
            count = src.count

            if rgb:
                if count not in [3, 4]:
                    plural = "s" if count > 1 else ""
                    emsg = (
                        f"Require a GeoTIFF with 3 or 4 bands to read as "
                        f"an RGB or RGBA image, only {count} band{plural} "
                        "available."
                    )
                    raise ValueError(emsg)
            elif band < 1 or band > count:
                if count == 1:
                    emsg = f"Require a band index of 1, got '{band}'."
                else:
                    emsg = (
                        f"Require a band index in the closed interval [1, {count}], "
                        f"got '{band}'."
                    )
                raise ValueError(emsg)

            if name is not None:
                name = str(name)
                if "{units}" in name:
                    units = str(src.units[0] if rgb else src.units[band - 1])
                    name = name.format(units=units)

            masked = bool(extract)
            data = src.read(masked=masked) if rgb else src.read(band, masked=masked)

            if extract:
                # ignore the mask on the alpha channel, if present
                masks = np.ma.getmaskarray(data)
                mask = masks[0] & masks[1] & masks[2] if rgb else masks
                # ensure there is masked data prior to extracting unmasked points
                extract = bool(np.sum(mask) > 0)
                data = np.ma.getdata(data)

            if rgb:
                data = np.dstack(list(data)).reshape(-1, count)

            # transform from pixel offsets to crs coordinates
            cols, rows = np.meshgrid(
                np.arange(src.width), np.arange(src.height), indexing="xy"
            )
            # rasterio 1.4.0 (regression) expects 1D arrays, fixed in 1.4.1
            # see https://github.com/rasterio/rasterio/issues/3191, though the
            # rasterio stubs accept an int or a sequence of them, and refuse an
            # array (typing spec §8 item 7)
            coords = rio.transform.xy(
                src.transform,
                cast("Sequence[int]", rows.flatten()),
                cast("Sequence[int]", cols.flatten()),
            )

            # ensure we have arrays, rather than a list of arrays
            xs, ys = np.asanyarray(coords[0]), np.asanyarray(coords[1])

            # ensure shape is maintained (rasterio 1.4.1 regression)
            if xs.shape != src.shape:
                xs = xs.reshape(src.shape)

            if ys.shape != src.shape:
                ys = ys.reshape(src.shape)

            # rasterio's crs is no CRSLike, but its wkt is, and the crs is None
            # for a geotiff without one, which the rasterio stubs leave out
            crs = src.crs.to_wkt() if src.crs else None

            # create the geotiff mesh
            mesh = cls.from_2d(
                xs,
                ys,
                data=data,
                name=name,
                crs=crs,
                rgb=rgb,
                globe=globe,
                zlevel=zlevel,
                zscale=zscale,
                clean=clean,
            )

            if extract:
                if sieve:
                    from rasterio.features import sieve as riosieve  # noqa: PLC0415

                    # convert boolean mask to conform to GDAL RFC 15 for sieve
                    # see https://gdal.org/en/stable/development/rfc/rfc15_nodatabitmask.html
                    dtype = np.dtype(src.dtypes[0])
                    muint = 2 ** (dtype.itemsize * 8) - 1
                    mask = (~mask * muint).astype(dtype)
                    mask = riosieve(mask, size=size)
                    # convert back to boolean mask
                    mask = ~mask.astype(bool)

                # extract cells with no masked points
                mesh = mesh.extract_points(~np.ravel(mask), adjacent_cells=False)
                mesh = cast_UnstructuredGrid_to_PolyData(mesh)

            return mesh

    @classmethod
    def from_unstructured(
        cls,
        xs: ArrayLike | Quantity,
        ys: ArrayLike | Quantity,
        /,
        *,
        connectivity: ArrayLike | Shape | None = None,
        data: ArrayLike | None = None,
        start_index: int | None = None,
        name: str | None = None,
        crs: CRSLike | None = None,
        rgb: bool | None = False,
        globe: Globe | None = None,
        zlevel: int | None = None,
        zscale: float | None = None,
        height: ArrayLike | Quantity | None = None,
        depth: ArrayLike | Quantity | None = None,
        vertical_units: str | None = None,
        clean: bool | None = None,
    ) -> pv.PolyData:
        """Build a mesh from unstructured 1D x-values and y-values.

        The `connectivity` defines the topology of faces within the
        unstructured mesh. This is represented in terms of indices into the
        provided `xs` and `ys` mesh geometry.

        Note that any optional mesh `data` provided must be in the same order
        as the mesh face `connectivity`, or in the same order as the points
        described by `xs` and `ys` (data can only be attached to points or cells).

        A point is missing when its x or y value is masked or NaN. A face of a
        connectivity array that uses one is dropped, with a warning, while a face of
        a shape leaves it out. The point stays in the mesh, on the first point
        present, so data given for each point still fits. An infinite x or y value is
        refused.

        Parameters
        ----------
        xs : ArrayLike or pint.Quantity
            A 1D array of x-values, in canonical `crs` units, defining the
            vertices of each face in the mesh.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `ys` as a quantity too.
        ys : ArrayLike or pint.Quantity
            A 1D array of y-values, in canonical `crs` units, defining the
            vertices of each face in the mesh.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `xs` as a quantity too.
        connectivity : ArrayLike or Shape, optional
            Defines the topology of each face in the unstructured mesh in terms
            of indices into the provided `xs` and `ys` mesh geometry
            arrays. The `connectivity` is a 2D ``(M, N)`` array, where ``M`` is
            the number of mesh faces, and ``N`` is the number of nodes per
            face. Alternatively, an ``(M, N)`` tuple defining the connectivity
            shape may be provided instead, given that the `xs` and `ys` define
            ``M*N`` points (at most) in the mesh geometry. If no connectivity is
            provided, and the `xs` and `ys` are 2D, then their shape is used
            to determine the connectivity. Also, note that masked connectivity
            may be used to define a mesh consisting of different shaped faces. A
            face that is left with fewer than three vertices is dropped, with a
            warning. Each index that is not masked must name one of the points
            given, once `start_index` is applied, or ``ValueError`` is raised.
        data : ArrayLike, optional
            Data to be optionally attached to the mesh face or nodes. Should any
            face be dropped, data with a value for each face of the `connectivity`
            keeps only the values of the faces that remain.
        start_index : int, default=0
            Specify the base index of the provided `connectivity` in the
            closed interval [0, 1]. For example, if `start_index=1`, then
            the `start_index` will be subtracted from the `connectivity`
            to result in 0-based indices into the provided mesh geometry.
            If no `start_index` is provided, then it will be determined
            from the `connectivity`.
        name : str, optional
            The name of the optional data array to be attached to the mesh. If
            `data` is provided but with no `name`, defaults to either
            :data:`NAME_POINTS` or :data:`NAME_CELLS`.
        crs : CRSLike, optional
            The Coordinate Reference System of the provided `xs` and `ys`. May
            be anything accepted by :meth:`pyproj.crs.CRS.from_user_input`. Defaults
            to ``EPSG:4326`` i.e., ``WGS 84``.
        rgb : bool, default=False
            Whether `data` is an ``RGB`` or ``RGBA`` image. When ``rgb=True``,
            `data` is expected to have an extra dimension for the colour
            channels (length ``3`` or ``4``).
        globe : :class:`~geovista.globe.Globe`, optional
            The globe the mesh is built on, which it records. Defaults to
            ``Globe()``.
        zlevel : int, default=0
            The z-axis level. Used in combination with the `zscale` to offset the
            render radius of the `globe` by a proportional amount i.e.,
            ``render_radius * zlevel * zscale``.
        zscale : float, optional
            The proportional multiplier for z-axis `zlevel`. Defaults to
            :data:`~geovista.common.ZLEVEL_SCALE`.
        height : ArrayLike or pint.Quantity, optional
            The height of each point above mean sea level, in the order of the
            points as point `data` is, or one height for the whole mesh. A plain
            number is in metres, unless `vertical_units` names another unit,
            and a ``pint`` quantity carries its own. A masked or NaN height is
            missing, and drawn at sea level. It is never given with a `zlevel`
            other than 0, and is stored as :data:`~geovista.common.GV_POINT_HEIGHT`.
        depth : ArrayLike or pint.Quantity, optional
            The depth of each point below mean sea level, positive downward, in
            the forms of `height`, which it negates. It is never given with
            `height`.
        vertical_units : str, optional
            The CF unit string of a `height` or `depth` given as plain numbers,
            read by :func:`geovista.units.to_metres`.
        clean : bool, optional
            Specify whether to merge duplicate points, remove unused points,
            and/or remove degenerate cells in the resultant mesh. See
            :meth:`pyvista.PolyDataFilters.clean`. Defaults to
            :data:`BRIDGE_CLEAN`.

        Returns
        -------
        PolyData
            The ``(M*N)``-faced spherical mesh.

        Notes
        -----
        .. versionadded:: 0.1.0

        """
        mesh, _ = cls._unstructured(
            xs,
            ys,
            connectivity=connectivity,
            data=data,
            start_index=start_index,
            name=name,
            crs=crs,
            rgb=rgb,
            globe=globe,
            zlevel=zlevel,
            zscale=zscale,
            height=height,
            depth=depth,
            vertical_units=vertical_units,
            clean=clean,
        )
        return mesh

    @classmethod
    def _unstructured(
        cls,
        xs: ArrayLike | Quantity,
        ys: ArrayLike | Quantity,
        /,
        *,
        connectivity: ArrayLike | Shape | None = None,
        data: ArrayLike | None = None,
        start_index: int | None = None,
        name: str | None = None,
        crs: CRSLike | None = None,
        rgb: bool | None = False,
        globe: Globe | None = None,
        zlevel: int | None = None,
        zscale: float | None = None,
        height: ArrayLike | Quantity | None = None,
        depth: ArrayLike | Quantity | None = None,
        vertical_units: str | None = None,
        clean: bool | None = None,
    ) -> tuple[pv.PolyData, np.ndarray]:
        """Build a mesh from unstructured points, and the faces given that it kept.

        This is the body of :meth:`from_unstructured`. The constructor builds through
        it too, since it attaches data later, to the faces that remain.

        Parameters
        ----------
        xs : ArrayLike or pint.Quantity
            As for :meth:`from_unstructured`.
        ys : ArrayLike or pint.Quantity
            As for :meth:`from_unstructured`.
        connectivity : ArrayLike or Shape, optional
            As for :meth:`from_unstructured`.
        data : ArrayLike, optional
            As for :meth:`from_unstructured`.
        start_index : int, optional
            As for :meth:`from_unstructured`.
        name : str, optional
            As for :meth:`from_unstructured`.
        crs : CRSLike, optional
            As for :meth:`from_unstructured`.
        rgb : bool, optional
            As for :meth:`from_unstructured`.
        globe : Globe, optional
            As for :meth:`from_unstructured`.
        zlevel : int, optional
            As for :meth:`from_unstructured`.
        zscale : float, optional
            As for :meth:`from_unstructured`.
        height : ArrayLike or pint.Quantity, optional
            As for :meth:`from_unstructured`.
        depth : ArrayLike or pint.Quantity, optional
            As for :meth:`from_unstructured`.
        vertical_units : str, optional
            As for :meth:`from_unstructured`.
        clean : bool, optional
            As for :meth:`from_unstructured`.

        Returns
        -------
        tuple of PolyData and ndarray
            The mesh, and an ``(M,)`` boolean array that is ``True`` for each of the
            ``M`` faces of the `connectivity` that the mesh kept.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        if rgb is None:
            rgb = False

        if clean is None:
            clean = BRIDGE_CLEAN

        xs, ys = map(np.asanyarray, _coordinates(xs, ys, crs))
        shape = xs.shape

        if ys.shape != shape:
            emsg = (
                "Require x-values and y-values with the same shape, got "
                f"'{shape}' and '{ys.shape}' respectively."
            )
            raise ValueError(emsg)

        if xs.size < 3:
            emsg = (
                "Require a mesh to have at least one face with three "
                "points/vertices i.e., minimal shape '(3,)', got "
                f"x-values/y-values with shape '{shape}'."
            )
            raise ValueError(emsg)

        # a point whose x or y value is masked or NaN has no position, so it is
        # left out of every face and out of the transform, and an infinite value is
        # refused at its index as given (positions spec §4.6)
        missing = _missing_positions(xs, ys, x_name="xs", y_name="ys").ravel()
        mask: np.ndarray | None = missing if np.any(missing) else None

        # flatten the points to 1D with shape (M,)
        xs, ys = xs.ravel(), ys.ravel()

        if connectivity is None:
            # default to the shape of the points
            connectivity = shape

        connectivity_array: np.ndarray
        if isinstance(connectivity, tuple):
            ignore_start_index = True
            npts = np.prod(connectivity)
            dtype = np.uint32

            if npts != xs.size:
                emsg = (
                    f"Connectivity with shape '{connectivity}' requires "
                    f"'{npts:,d}' x-values/y-values, but only "
                    f"'{xs.size:,d}' have been provided."
                )
                raise ValueError(emsg)

            # generate connectivity array
            connectivity_array = np.arange(npts, dtype=dtype).reshape(connectivity)
            if mask is not None:
                connectivity_array = np.ma.masked_array(
                    connectivity_array, mask=mask.reshape(connectivity)
                )
        else:
            ignore_start_index = False
            # copy connectivity to avoid memory corruption within vtk
            connectivity_array = np.asanyarray(connectivity).copy()

        cls._verify_connectivity(connectivity_array.shape)

        if not ignore_start_index:
            # the smallest index is a numpy integer, or masked if every index is
            base = connectivity_array.min() if start_index is None else start_index

            if base not in [0, 1]:
                emsg = (
                    "Require a 'start_index' in the closed interval [0, 1], got "
                    f"'{base}'."
                )
                raise ValueError(emsg)

            if base:
                connectivity_array -= base

        cls._verify_indices(connectivity_array, xs.size)

        # the faces given that are still in the mesh
        n_given = connectivity_array.shape[0]
        kept = np.ones(n_given, dtype=bool)

        if mask is not None:
            # a face that uses a missing point is dropped, which leaves the faces of
            # a shape alone, as their missing points have left them already
            connectivity_array, kept = cls._drop_missing_faces(connectivity_array, mask)

        if isinstance(connectivity_array, np.ma.MaskedArray) and np.ma.is_masked(
            connectivity_array
        ):
            # create face connectivity from masked vertex indices, thus
            # supporting varied mesh face geometry e.g., triangular, quad,
            # pentagon (et al) cells within a single mesh.
            n_faces = connectivity_array.shape[0]
            n_vertices = np.ma.sum(~connectivity_array.mask, axis=1)
            # ensure at least three vertices per face
            valid_faces_mask = n_vertices > 2
            if not np.all(valid_faces_mask):
                n_invalid = n_faces - np.sum(valid_faces_mask)
                noun, verb = ("faces", "are") if n_invalid > 1 else ("face", "is")
                wmsg = (
                    f"geovista masked connectivity defines {n_invalid:,} {noun} "
                    f"with fewer than three vertices, which {verb} dropped."
                )
                # warn where from_unstructured, or the constructor, was called
                warnings.warn(wmsg, stacklevel=3)
                n_vertices = n_vertices[valid_faces_mask]
                connectivity_array = connectivity_array[valid_faces_mask]
                kept[kept] = valid_faces_mask
            stacked = np.ma.hstack(
                [n_vertices.reshape(-1, 1), connectivity_array]
            ).ravel()
            faces = stacked[~stacked.mask].data
        else:
            # create face connectivity serialization e.g., for a quad-mesh,
            # each face we have (4, V0, V1, V2, V3), where "4" is the number
            # of vertices defining the face, followed by the four indices (Vn)
            # specifying each of the face vertices in an anti-clockwise order
            # into the mesh geometry.
            n_faces, n_vertices = connectivity_array.shape
            faces = np.hstack(
                [
                    np.broadcast_to(
                        np.array([n_vertices], dtype=np.int8), (n_faces, 1)
                    ),
                    connectivity_array,
                ]
            )

        # the heights of the points, for the faces given before any is dropped
        heights = _heights(height, depth, vertical_units, crs=crs)
        if heights is not None:
            _refuse_zlevel(zlevel)
            heights = _for_points(heights, xs.size, n_given)

        if crs is None:
            crs = WGS84

        # transform spatial points to WGS84, apart from the missing ones
        xs, ys = cls._transform_present(xs, ys, crs, mask)

        globe = _resolve(globe)
        zscale = ZLEVEL_SCALE if zscale is None else float(zscale)
        zlevel = 0 if zlevel is None else int(zlevel)

        # convert lat/lon to cartesian xyz, at the heights of the points if given,
        # else lifted from the render radius by the z-level, which the globe the
        # mesh records never includes
        if heights is None:
            geometry = _to_cartesian(
                xs, ys, radius=globe.render_radius, zlevel=zlevel, zscale=zscale
            )
        else:
            geometry = _on_globe(globe, xs, ys, heights)

        # create the mesh
        mesh = pv.PolyData(geometry, faces=faces)

        # attach the pyproj crs serialized as ogc wkt
        to_wkt(mesh, WGS84)

        # record the globe the mesh is built on, and the heights of its points
        globe.to_mesh(mesh)
        if heights is not None:
            _record_heights(mesh, heights)

        # attach any optional data to the mesh
        if data is not None:
            data, for_cells = cls._associate(
                data, mesh.n_points, mesh.n_cells, rgb=rgb, kept=kept
            )
            if not name:
                name = NAME_CELLS if for_cells else NAME_POINTS

            # pyvista refuses an empty array of colours, so attach none when no
            # face is left to carry one
            if data.size or not rgb:
                mesh.field_data[GV_FIELD_NAME] = np.array([name])
                # by its association, as pyvista puts data that fits both on
                # the points
                (mesh.cell_data if for_cells else mesh.point_data)[name] = data

        # clean the mesh
        if clean:
            mesh.clean(inplace=True)

        return mesh, kept

    @classmethod
    def to_structured_grid(
        cls,
        xs: ArrayLike | Quantity,
        ys: ArrayLike | Quantity,
        zs: ArrayLike,
        /,
        *,
        data: ArrayLike | None = None,
        name: str | None = None,
        crs: CRSLike | None = None,
        globe: Globe | None = None,
        vertical_units: str | None = None,
    ) -> pv.StructuredGrid:
        """Build a structured grid from contiguous 1D spatial coordinates.

        The 3D structured grid consists of cubic voxel cells which are
        constructed from the 1D spatial coordinates defining the bounds of
        the cells in each dimension.

        Parameters
        ----------
        xs : ArrayLike or pint.Quantity
            The 1D array of x-values, in canonical `crs` units, defining the
            x-axis cell bounds of the grid.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `ys` as a quantity too.
        ys : ArrayLike or pint.Quantity
            The 1D array of y-values, in canonical `crs` units, defining the
            y-axis cell bounds of the grid.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `xs` as a quantity too.
        zs : ArrayLike or pint.Quantity
            The 1D array of heights above mean sea level defining the bounds of
            the layers of the grid, each finite, spaced as given. A plain number
            is in metres, unless `vertical_units` names another unit, and a
            ``pint`` quantity carries its own. A grid of depths gives their
            negation.
        data : ArrayLike | None, optional
            Data to be optionally attached to the structured grid cells or points.
            Note that the expected data dimensionality is ``(Z, Y, X)`` order.
        name : str | None, optional
            The name of the optional data array to be attached to the grid. If
            `data` is provided but with no `name`, defaults to either
            :data:`NAME_POINTS` or :data:`NAME_CELLS`.
        crs : CRSLike, optional
            The Coordinate Reference System of the provided spatial coordinates.
            May be anything accepted by :meth:`pyproj.crs.CRS.from_user_input`.
            Defaults to ``EPSG:4326`` i.e., ``WGS 84``.
        globe : :class:`~geovista.globe.Globe`, optional
            The globe the mesh is built on, which it records. Defaults to
            ``Globe()``.
        vertical_units : str, optional
            The CF unit string of `zs` given as plain numbers, read by
            :func:`geovista.units.to_metres`.

        Returns
        -------
        StructuredGrid
            The spherical structured grid.

        Raises
        ------
        ValueError
            If a value of `xs` or `ys` is masked, NaN or infinite, as the grid has a
            point at each.

        Notes
        -----
        .. versionadded:: 0.6.0

        """
        xs, ys = _coordinates(xs, ys, crs)

        # the grid has a point at every value of xs and ys, so none may be missing
        cls._refuse_missing_bounds(xs, ys)

        # the levels are heights, each a coordinate, so none may be missing
        heights = _heights(zs, None, vertical_units, crs=crs)
        xs, ys, zs = np.atleast_1d(xs), np.atleast_1d(ys), np.atleast_1d(heights)

        if np.any(missing := np.isnan(zs)):
            index = int(np.flatnonzero(missing)[0])
            emsg = (
                "Require finite heights in 'zs', as each level is a coordinate, "
                f"got {zs.flat[index]} at index {index}."
            )
            raise ValueError(emsg)

        if xs.size < 2 or ys.size < 2 or zs.size < 2:
            emsg = (
                "Require at least two points per dimension to create a "
                f"minimal structured grid voxel, got '{xs.size=}', "
                f"'{ys.size=}' and '{zs.size=}'."
            )
            raise ValueError(emsg)

        if xs.ndim != 1 or ys.ndim != 1 or zs.ndim != 1:
            emsg = (
                "Require 1D 'xs', 'ys' and 'zs', got "
                f"'{xs.ndim}D', '{ys.ndim}D' and {zs.ndim}D'."
            )
            raise ValueError(emsg)

        # TODO @bjlittle: add foreign crs to WGS84 support
        if crs is None:
            crs = WGS84

        # TODO @bjlittle: add foreign crs to WGS84 support,
        #                 require to enable 3D transforms
        if crs != WGS84:
            emsg = (
                "Only spatial coordinates with a 'WGS84' CRS are supported"
                "at the moment."
            )
            raise ValueError(emsg)

        globe = _resolve(globe)

        # (M,), (N,), (P,) -> gives shapes (M, N, P)
        xv, yv, zv = np.meshgrid(xs, ys, zs, indexing="ij")
        shape = xv.shape

        # convert lat/lon to cartesian xyz, at the height of each level
        xyz = _on_globe(globe, xv, yv, zv)

        # create the grid
        grid = pv.StructuredGrid(
            xyz[:, 0].reshape(shape), xyz[:, 1].reshape(shape), xyz[:, 2].reshape(shape)
        )

        # attach the pyproj crs serialized as ogc wkt, the globe, and the heights,
        # in the order of the grid's points, which is fortran order
        to_wkt(grid, WGS84)
        globe.to_mesh(grid)
        _record_heights(grid, zv.ravel(order="F"))

        if data is not None:
            data = cls._as_compatible_data(data, grid.n_points, grid.n_cells)

            if not name:
                name = NAME_POINTS if data.size == grid.n_points else NAME_CELLS

            grid.field_data[GV_FIELD_NAME] = np.array([name])
            grid[name] = data

        return grid

    def __init__(
        self,
        xs: ArrayLike | Quantity,
        ys: ArrayLike | Quantity,
        /,
        *,
        connectivity: ArrayLike | Shape | None = None,
        start_index: int | None = None,
        crs: CRSLike | None = None,
        globe: Globe | None = None,
        zlevel: int | None = None,
        zscale: float | None = None,
        height: ArrayLike | Quantity | None = None,
        depth: ArrayLike | Quantity | None = None,
        vertical_units: str | None = None,
        clean: bool | None = None,
    ) -> None:
        """Build a mesh from spatial points, connectivity, data and CRS metadata.

        Convenience factory to build multiple identical meshes but with different face
        or node data.

        Parameters
        ----------
        xs : ArrayLike or pint.Quantity
            A 1D array of x-values, in canonical `crs` units, defining the
            vertices of each face in the mesh.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `ys` as a quantity too.
        ys : ArrayLike or pint.Quantity
            A 1D array of y-values, in canonical `crs` units, defining the
            vertices of each face in the mesh.
            A ``pint`` quantity, from any registry, carries its own units, and is read
            in those of the `crs`. Give `xs` as a quantity too.
        connectivity : ArrayLike or Shape, optional
            Defines the topology of each face in the unstructured mesh in terms
            of indices into the provided `xs` and `ys` mesh geometry
            arrays. The `connectivity` is a 2D ``(M, N)`` array, where ``M`` is
            the number of mesh faces, and ``N`` is the number of nodes per
            face. Alternatively, an ``(M, N)`` tuple defining the connectivity
            shape may be provided instead, given that the `xs` and `ys` define
            ``M*N`` points (at most) in the mesh geometry. If no connectivity is
            provided, and the `xs` and `ys` are 2D, then their shape is used
            to determine the connectivity.  Also, note that masked connectivity
            may be used to define a mesh consisting of different shaped faces.
        start_index : int, default=0
            Specify the base index of the provided `connectivity` in the
            closed interval [0, 1]. For example, if `start_index=1`, then
            the `start_index` will be subtracted from the `connectivity`
            to result in 0-based indices into the provided mesh geometry.
            If no `start_index` is provided, then it will be determined
            from the `connectivity`.
        crs : CRSLike, optional
            The Coordinate Reference System of the provided `xs` and `ys`. May
            be anything accepted by :meth:`pyproj.crs.CRS.from_user_input`. Defaults
            to ``EPSG:4326`` i.e., ``WGS 84``.
        globe : :class:`~geovista.globe.Globe`, optional
            The globe the mesh is built on, which it records. Defaults to
            ``Globe()``.
        zlevel : int, default=0
            The z-axis level. Used in combination with the `zscale` to offset the
            render radius of the `globe` by a proportional amount i.e.,
            ``render_radius * zlevel * zscale``.
        zscale : float, optional
            The proportional multiplier for z-axis `zlevel`. Defaults to
            :data:`~geovista.common.ZLEVEL_SCALE`.
        height : ArrayLike or pint.Quantity, optional
            The height of each point above mean sea level, in the order of the
            points as point `data` is, or one height for the whole mesh. A plain
            number is in metres, unless `vertical_units` names another unit,
            and a ``pint`` quantity carries its own. A masked or NaN height is
            missing, and drawn at sea level. It is never given with a `zlevel`
            other than 0, and is stored as :data:`~geovista.common.GV_POINT_HEIGHT`.
        depth : ArrayLike or pint.Quantity, optional
            The depth of each point below mean sea level, positive downward, in
            the forms of `height`, which it negates. It is never given with
            `height`.
        vertical_units : str, optional
            The CF unit string of a `height` or `depth` given as plain numbers,
            read by :func:`geovista.units.to_metres`.
        clean : bool, optional
            Specify whether to merge duplicate points, remove unused points,
            and/or remove degenerate cells in the resultant mesh. See
            :meth:`pyvista.PolyDataFilters.clean`. Defaults to
            :data:`BRIDGE_CLEAN`. Each mesh is cleaned after its data is attached,
            so the data follows its points and cells.

        Notes
        -----
        .. versionadded:: 0.1.0

        """
        xs, ys = map(np.asanyarray, _coordinates(xs, ys, crs))
        globe = _resolve(globe)

        # the faces given that the mesh kept, so that data given for each face is
        # cut later, as from_unstructured cuts it; from_1d drops no face
        kept: np.ndarray | None = None

        # each mesh is cleaned once its data is attached, as from_unstructured
        # cleans it, so that the data follows its points and cells
        self._clean = BRIDGE_CLEAN if clean is None else clean

        if connectivity is None and (xs.ndim <= 1 or ys.ndim <= 1):
            mesh = self.from_1d(
                xs,
                ys,
                crs=crs,
                globe=globe,
                zlevel=zlevel,
                zscale=zscale,
                height=height,
                depth=depth,
                vertical_units=vertical_units,
                clean=False,
            )
        else:
            if connectivity is None:
                # the quad-faces of the points, as from_2d builds them, which
                # takes no start index
                connectivity, start_index = self._connectivity_2d(xs, ys), None
            mesh, kept = self._unstructured(
                xs,
                ys,
                connectivity=connectivity,
                start_index=start_index,
                crs=crs,
                globe=globe,
                clean=False,
                zlevel=zlevel,
                zscale=zscale,
                height=height,
                depth=depth,
                vertical_units=vertical_units,
            )

        self._mesh = mesh
        self._kept = kept
        self._globe = globe
        self._n_points = mesh.n_points
        self._n_cells = mesh.n_cells

    def __call__(
        self, *, data: ArrayLike | None = None, name: str | None = None
    ) -> pv.PolyData:
        """Build the mesh and attach the provided `data` to faces or nodes.

        Parameters
        ----------
        data : ArrayLike, optional
            Data to be optionally attached to the mesh face or nodes, with a value
            for each point given or each face given. Should any face be dropped,
            data with a value for each face given keeps only the values of the
            faces that remain. When the transform was built with `clean`, the mesh
            is cleaned after the data is attached.
        name : str, optional
            The name of the optional data array to be attached to the mesh. If
            `data` is provided but with no `name`, defaults to either
            :data:`NAME_POINTS` or :data:`NAME_CELLS`.

        Returns
        -------
        PolyData
            The spherical mesh.

        Notes
        -----
        ..versionadded:: 0.1.0

        """
        for_cells = False
        if data is not None:
            data, for_cells = self._associate(
                data, self._n_points, self._n_cells, kept=self._kept
            )

        mesh = pv.PolyData()
        mesh.copy_structure(self._mesh)
        # the structure keeps no field data, so the mesh is given its CRS and globe
        mesh.field_data[GV_FIELD_CRS] = self._mesh.field_data[GV_FIELD_CRS]
        self._globe.to_mesh(mesh)

        # nor any point data, so the mesh is given its heights too
        heights = _carried_heights(self._mesh)
        if heights is not None:
            _record_heights(mesh, heights)

        if data is not None:
            if not name:
                name = NAME_CELLS if for_cells else NAME_POINTS

            mesh.field_data[GV_FIELD_NAME] = np.array([name])
            (mesh.cell_data if for_cells else mesh.point_data)[name] = data

        if self._clean:
            mesh.clean(inplace=True)

        return mesh
