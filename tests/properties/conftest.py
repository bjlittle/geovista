# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Hypothesis's profiles for the property tests (fuzz spec §4.4).

On GitHub Actions Hypothesis loads its own ``ci`` profile, which turns off its
deadline. Re-registering ``default`` turns it off for a local run too, and takes
effect only while ``default`` is the active profile, so that ``ci`` and a profile
given with ``--hypothesis-profile`` are left as they are. The ``replay`` profile
keeps an example database at :data:`REPLAY`, for the harness of fuzz spec §4.5.
``pytest`` reads this module only while collecting ``tests/properties``, so give that
path with ``--hypothesis-profile=replay``.

"""

from __future__ import annotations

from pathlib import Path

from hypothesis import settings
from hypothesis.database import DirectoryBasedExampleDatabase

#: Where the ``replay`` profile keeps its examples, which git ignores.
REPLAY: Path = Path(__file__).parents[2] / ".hypothesis" / "replay"

# a profile registered without a parent inherits the active one, which is "ci" on
# GitHub Actions, so both build on Hypothesis's own default
DEFAULT = settings.get_profile("default")

settings.register_profile("default", DEFAULT, deadline=None)
settings.register_profile(
    "replay", DEFAULT, deadline=None, database=DirectoryBasedExampleDatabase(REPLAY)
)
