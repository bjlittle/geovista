# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for the ``geovista download`` command."""

from __future__ import annotations

from click.testing import CliRunner
import pytest

from geovista.cache import CACHE
from geovista.cli import main
from geovista.config import resources


@pytest.fixture
def cache(monkeypatch, tmp_path):
    """Build a cache in use at version ``2026.9.0``, reached by relative links.

    ``links/geovista`` is a relative link to the cache root ``store/geovista``,
    which holds the version in use, an older ``2026.10.2``, and ``2025.1.0``,
    a relative link to ``store/old/2025.1.0``. ``resources`` names a decoy
    cache, and the working directory is one where both relative links resolve
    to decoys. Nothing named decoy may be deleted.
    """
    store = tmp_path / "store" / "geovista"
    (store / "2026.9.0").mkdir(parents=True)
    (store / "2026.10.2").mkdir()
    (tmp_path / "store" / "old" / "2025.1.0").mkdir(parents=True)
    (store / "2025.1.0").symlink_to("../old/2025.1.0")
    (tmp_path / "links").mkdir()
    (tmp_path / "links" / "geovista").symlink_to("../store/geovista")

    for decoy in ["xdg/geovista/2025.1.0", "cwd/old/2025.1.0", "cwd/store/geovista"]:
        (tmp_path / decoy).mkdir(parents=True)
    (tmp_path / "cwd" / "here").mkdir()

    monkeypatch.setitem(resources, "cache_dir", tmp_path / "xdg" / "geovista")
    monkeypatch.setattr(CACHE, "path", tmp_path / "links" / "geovista" / "2026.9.0")
    monkeypatch.chdir(tmp_path / "cwd" / "here")
    return tmp_path


def assert_decoys_kept(root):
    """Assert that no decoy of the ``cache`` fixture was deleted."""
    assert (root / "xdg" / "geovista" / "2025.1.0").is_dir()
    assert (root / "cwd" / "old" / "2025.1.0").is_dir()
    assert (root / "cwd" / "store" / "geovista").is_dir()


def test_tidy(cache):
    """Tidy deletes every version but the one in use, following links from theirs."""
    result = CliRunner().invoke(main, ["download", "--tidy"], input="y\n")

    assert result.exit_code == 0, result.output
    assert str(cache / "links" / "geovista") in result.output
    store = cache / "store" / "geovista"
    assert (store / "2026.9.0").is_dir()
    assert not (store / "2026.10.2").exists()
    assert not (store / "2025.1.0").is_symlink()
    assert not (cache / "store" / "old" / "2025.1.0").exists()
    assert_decoys_kept(cache)


def test_clean(cache):
    """Clean deletes the cache root in use, following its link from its own folder."""
    result = CliRunner().invoke(main, ["download", "--clean"], input="y\n")

    assert result.exit_code == 0, result.output
    assert str(cache / "links" / "geovista") in result.output
    assert not (cache / "links" / "geovista").is_symlink()
    assert not (cache / "store" / "geovista").exists()
    assert_decoys_kept(cache)


@pytest.mark.parametrize(
    "layout",
    [
        {"2026.9.0": "2026.10.2", "2026.10.2/data": None},
        {"2026.9.0": "2026.8.0", "2026.8.0": "2026.7.0", "2026.7.0/data": None},
        {"2026.9.0": "old/2026.9.0", "old/2026.9.0/data": None},
        {"2026.9.0": "stash/link", "stash/link": "../../store", "../store/data": None},
        {"2026.9.0/data": None, "2025.1.0": "2026.9.0/data"},
    ],
    ids=["sibling", "chain", "nested", "through", "into"],
)
def test_tidy_keeps_data_in_use(monkeypatch, tmp_path, layout):
    """Tidy keeps what the version in use reaches, and every link on the way."""
    root = tmp_path / "geovista"
    (root / "2025.6.0").mkdir(parents=True)
    for name, link in layout.items():
        path = root / name
        if link is None:
            path.mkdir(parents=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.symlink_to(link)
    monkeypatch.setattr(CACHE, "path", root / "2026.9.0")

    result = CliRunner().invoke(main, ["download", "--tidy"], input="y\n")

    assert result.exit_code == 0, result.output
    assert (root / "2026.9.0" / "data").is_dir()
    assert not (root / "2025.6.0").exists()
