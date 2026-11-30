# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests that the loaders of :mod:`geovista.pantry.data` share nothing."""

from __future__ import annotations

import subprocess
import sys

from geovista.pantry import data

#: Edits one mesh of a sample, then builds another. It runs outside pytest,
#: since geovista disables its caches when pytest is imported.
EDIT_ONE_MESH = """
import numpy as np
from geovista.pantry import meshes

mesh = meshes.lam_pacific()
original = np.array(mesh.active_scalars)
mesh.active_scalars[:] = 0
assert np.array_equal(meshes.lam_pacific().active_scalars, original)
"""


def test_not_cached():
    """No loader caches its sample, which every caller could then change."""
    cached = [name for name, obj in vars(data).items() if hasattr(obj, "cache_info")]
    assert cached == []


def test_meshes_share_no_data():
    """Editing the data of one sample mesh leaves the next mesh as it was."""
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-c", EDIT_ONE_MESH],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
