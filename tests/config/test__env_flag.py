# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Unit-tests for :func:`geovista.config._env_flag`."""

from __future__ import annotations

import pytest

from geovista.config import _env_flag

NAME = "GEOVISTA_TEST_ENV_FLAG"


@pytest.mark.parametrize("value", ["true", "True", "TRUE"])
def test_on(monkeypatch, value):
    """Test the flag is on for true, in any case."""
    monkeypatch.setenv(NAME, value)
    assert _env_flag(NAME) is True


@pytest.mark.parametrize("value", ["", "0", "1", "yes", "on", "false", " true"])
def test_off(monkeypatch, value):
    """Test the flag is off for any other value."""
    monkeypatch.setenv(NAME, value)
    assert _env_flag(NAME) is False


def test_unset(monkeypatch):
    """Test the flag is off when the variable is unset."""
    monkeypatch.delenv(NAME, raising=False)
    assert _env_flag(NAME) is False
