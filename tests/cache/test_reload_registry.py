# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for :func:`geovista.cache.reload_registry`."""

from __future__ import annotations

from geovista.cache import CACHE, reload_registry


def test_fname(monkeypatch, tmp_path):
    """Test the registry is loaded from the given file."""
    monkeypatch.setattr(CACHE, "registry", {})
    fname = tmp_path / "registry.txt"
    fname.write_text("dummy.txt sha256:abc\n", encoding="utf-8")
    reload_registry(str(fname))
    assert CACHE.registry == {"dummy.txt": "sha256:abc"}


def test_default(monkeypatch):
    """Test the packaged registry is loaded by default."""
    expected = dict(CACHE.registry)
    monkeypatch.setattr(CACHE, "registry", {})
    reload_registry()
    assert expected
    assert CACHE.registry == expected
