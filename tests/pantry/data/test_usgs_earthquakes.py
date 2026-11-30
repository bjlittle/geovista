# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for :func:`geovista.pantry.data.usgs_earthquakes`."""

from __future__ import annotations

import pytest

from geovista.pantry.data import usgs_earthquakes


def test_sample():
    """Test the sample reads its points, keeping each of magnitude 2.5 or more.

    Any warning the read raises fails this test, as the suite makes warnings
    errors, so it also guards the parquet engine against deprecation.

    """
    sample = usgs_earthquakes()

    assert sample.lons.shape == sample.lats.shape == sample.zlevel.shape
    assert sample.data.shape == sample.lons.shape
    assert sample.lons.size > 0
    assert (sample.data >= 2.5).all()


@pytest.mark.parametrize("missing", ["pandas", "pyarrow"])
def test_missing_dependency(mocker, missing):
    """Test each optional dependency the sample needs is named when it is absent."""
    from importlib.util import find_spec  # noqa: PLC0415

    _ = mocker.patch(
        "geovista.pantry.data.find_spec",
        side_effect=lambda name: None if name == missing else find_spec(name),
    )
    emsg = "Optional dependencies 'pandas' and 'pyarrow' are required"

    with pytest.raises(ImportError, match=emsg):
        _ = usgs_earthquakes()
