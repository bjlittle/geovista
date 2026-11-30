# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for :func:`geovista.config._cache_root`."""

from __future__ import annotations

from pathlib import Path

from platformdirs import user_cache_dir
import pytest

from geovista.config import _cache_root

NAME = "XDG_CACHE_HOME"


def test_absolute(monkeypatch, tmp_path):
    """Test an absolute path is the root."""
    monkeypatch.setenv(NAME, str(tmp_path))
    assert _cache_root() == tmp_path


@pytest.mark.parametrize("value", ["", " ", "relative/dir"])
def test_invalid(monkeypatch, value):
    """Test an empty or relative path is ignored, as the XDG specification asks."""
    monkeypatch.delenv(NAME, raising=False)
    expected = _cache_root()
    monkeypatch.setenv(NAME, value)
    assert _cache_root() == expected
    assert expected.is_absolute()


def test_unset(monkeypatch):
    """Test the platform cache directory is the root when the variable is unset."""
    monkeypatch.delenv(NAME, raising=False)
    assert _cache_root() == Path(user_cache_dir())
