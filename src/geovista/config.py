# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Provide :mod:`geovista` resource configuration.

The :data:`resources` dictionary defines the options used to configure the
location of various :mod:`geovista` resources.

The following :data:`resources` dictionary keys are defined:

* ``cache_dir`` - The directory used to store :mod:`geovista.cache` assets.  The default
  configuration is based on the
  `XDG Base Directory Specification <https://specifications.freedesktop.org/basedir/latest/>`_
  i.e., ``${XDG_CACHE_HOME}/geovista``.  When ``XDG_CACHE_HOME`` is unset, empty or
  a relative path, the default is the ``geovista`` directory under
  :func:`platformdirs.user_cache_dir`.

The :data:`resources` dictionary ``cache_dir`` may be overridden at a package
**system** or **environment** level by creating a ``siteconfig.py`` file in the
:mod:`geovista` package installation root directory and defining an ``update_config``
function that updates the ``resources`` dictionary.  For example:

.. code-block:: python

        def update_config(resources: dict[str, str]) -> None:
            resources["cache_dir"] = "/var/cache/geovista"

The user may override both the default and package level configuration by defining an
``update_config`` function within a ``geovistaconfig``
`user site-packages <https://docs.python.org/3/library/site.html#site.USER_SITE>`_
module.

Notes
-----
.. versionadded:: 0.1.0

"""

from __future__ import annotations

import os
from pathlib import Path

from platformdirs import user_cache_dir

__all__ = ["GEOVISTA_DISABLE_PLOT_THEME", "GEOVISTA_IMAGE_TESTING", "resources"]


def _cache_root() -> Path:
    """Return the root directory of the default ``cache_dir``.

    This is ``XDG_CACHE_HOME`` when it is an absolute path, and otherwise
    :func:`platformdirs.user_cache_dir`. The
    `XDG Base Directory Specification <https://specifications.freedesktop.org/basedir/latest/>`_
    treats an empty or relative path as invalid, to be ignored.

    Returns
    -------
    Path
        The root directory of the default ``cache_dir``.

    Notes
    -----
    .. versionadded:: 0.6.0

    """
    root = Path(os.environ.get("XDG_CACHE_HOME", ""))
    if root.is_absolute():
        return root
    # an older platformdirs, such as the 4.3.8 floor, returns a relative
    # XDG_CACHE_HOME as given on Unix, where the XDG default is "~/.cache"
    fallback = Path(user_cache_dir())
    return fallback if fallback.is_absolute() else Path.home() / ".cache"


resources: dict[str, Path] = {"cache_dir": _cache_root() / __package__}
"""Resources configuration dictionary."""


try:
    # system level override of resources dictionary
    from .siteconfig import update_config

    update_config(resources)
except ImportError:
    pass

try:
    # user level override of resources dictionary
    from geovistaconfig import update_config

    update_config(resources)
except ImportError:
    pass


def _env_flag(name: str) -> bool:
    """Return whether the on/off environment variable `name` is on.

    It is on only when set to ``true``, in any case, as :mod:`pyvista` reads
    ``PYVISTA_OFF_SCREEN``.

    Parameters
    ----------
    name : str
        The name of the environment variable.

    Returns
    -------
    bool
        Whether the environment variable is on.

    Notes
    -----
    .. versionadded:: 0.6.0

    """
    return os.environ.get(name, "false").lower() == "true"


GEOVISTA_DISABLE_PLOT_THEME: bool = _env_flag("GEOVISTA_DISABLE_PLOT_THEME")
"""Environment variable to control plot theme override."""

GEOVISTA_IMAGE_TESTING: bool = _env_flag("GEOVISTA_IMAGE_TESTING")
"""Developer environment variable to control image testing render and theme."""
