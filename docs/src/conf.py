# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Configuration file for the Sphinx documentation builder.

This file only contains a selection of the most common options. For a full
list see the documentation:
https://www.sphinx-doc.org/en/master/usage/configuration.html

Notes
-----
.. versionadded:: 0.1.0

"""

# -- Path setup --------------------------------------------------------------

# If extensions (or modules to document with api docs) are in another directory,
# add these directories to sys.path here. If the directory is relative to the
# documentation root, use os.path.abspath to make it absolute, like shown here.
#
# import sys                                # noqa: ERA001
# sys.path.insert(0, os.path.abspath('.'))  # noqa: ERA001
from __future__ import annotations

import ast
import contextlib
import datetime as dt
import importlib
from importlib.metadata import version as get_version
import os
from pathlib import Path
import pkgutil
import re
import shutil
import subprocess
import sys
import textwrap
from typing import TYPE_CHECKING
from urllib.parse import quote

import pyvista
from pyvista.plotting.utilities.sphinx_gallery import DynamicScraper
from sphinx.util import logging
from sphinx.util.console import colorize

from geovista.cache import CACHE
from geovista.config import _env_flag

if TYPE_CHECKING:
    from collections.abc import Iterable

    from autoapi.mappers.python.objects import (
        PythonAttribute,
        PythonData,
        PythonFunction,
        PythonMethod,
        PythonModule,
        PythonPackage,
        PythonProperty,
    )
    from sphinx.application import Sphinx
    from sphinx.config import Config
    from sphinx.environment import BuildEnvironment

    # this is a type alias
    Mapper = (
        PythonAttribute
        | PythonData
        | PythonFunction
        | PythonMethod
        | PythonModule
        | PythonPackage
        | PythonProperty
    )

# ahead of the environment rather than behind it: the modules in "_ext" are
# imported by bare top-level name, so appending would let an installed package
# of the same name win over the extension the build is asking for. It is also
# exported, as each parallel sphinx-gallery worker imports "gallery_scenes".
EXT_DIR = str(Path(__file__).parent.absolute() / "_ext")
sys.path.insert(0, EXT_DIR)
os.environ["PYTHONPATH"] = os.pathsep.join(
    filter(None, [EXT_DIR, os.environ.get("PYTHONPATH")])
)

CACHE_BASE_DIR: Path = CACHE.abspath / "tests" / "docs"
"""Target directory containing documentation reference image cache"""

GALLERY_DIRS: str = "generated/gallery"
"""sphinx-gallery target output directory"""


def autolog(message: str, section: str | None = None, color: str | None = None) -> None:
    """Log the diagnostics `message` with optional `section` prefix.

    Parameters
    ----------
    message : str
        The diagnostics message.
    section : str, optional
        The prefix text for the diagnostics message.
    color : str, optional
        The color of the `section` prefix text.

    """
    if color is None:
        color = "brown"

    section = colorize(color, colorize("bold", f"[{section}] ")) if section else ""
    msg = f"{colorize(color, section)}{colorize('darkblue', f'{message}')}"
    logger.info(msg)


def sphx_glr(root: str) -> list[str]:
    """Generate ``sphinx-gallery`` thumbnail URLs relative to the `root` package.

    Recursively searches down from the `root` to find all child (leaf) modules.

    Parameters
    ----------
    root : str
        The name (dot notation) of the top level package to search under.
        e.g., ``geovista.examples``.

    Returns
    -------
    list of str
        The list of thumbnail URLs, relative to the `root` and submodules.

    Notes
    -----
    The URLs are regular expressions matched by ``sphinx-tippy`` with
    ``re.match`` against the raw ``href`` of a page, which is bare
    (``clouds.html``) between the examples of one gallery section and
    directory-prefixed (``domain/clouds.html``) from the gallery landing page.
    Both shapes are therefore generated, and both are anchored at the end so
    that a deliberate ``tippy-gv-`` fragment still opts its target back in.

    """
    mods: list[str] = []
    pkgs: list[str] = []

    for info in pkgutil.iter_modules(importlib.import_module(root).__path__):
        name = f"{root}.{info.name}"
        if info.ispkg:
            container = pkgs
        else:
            container = mods
            name = f"{name}.html$"
        container.append(name)

    mods.extend(f"{pkg}/[^#]*.html$" for pkg in pkgs)
    mods = [name.split(f"{root}.")[1] for name in mods]

    for pkg in pkgs:
        mods.extend(sphx_glr(pkg))

    return mods


logger = logging.getLogger("sphinx-geovista")


# -- General configuration ---------------------------------------------------
# See https://www.sphinx-doc.org/en/master/config.html#general-configuration

# Add any Sphinx extension module names here, as strings. They can be
# extensions coming with Sphinx (named 'sphinx.ext.*') or your custom
# ones.
extensions = [
    "geovista_citation_xrefs",
    "geovista_ledger",
    "geovista_status",
    "geovista_roadmap_diagrams",
    "intersphinx_resilience",
    "gallery_scenes",
    "numpydoc",
    "parallel_build",
    "readingtime",
    "scene_footprint",
    "diagram_descriptions",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "autoapi.extension",
    "sphinx.ext.doctest",
    "sphinx.ext.duration",
    "sphinx.ext.extlinks",
    "sphinx.ext.intersphinx",
    "sphinx.ext.todo",
    "sphinx.ext.viewcode",
    "sphinx_changelog",
    "sphinx_click",
    "sphinx_copybutton",
    "sphinx_design",
    "sphinx_gallery.gen_gallery",
    "sphinx_llms_txt",
    "sphinx_tags",
    "sphinx_tippy",
    "sphinx_togglebutton",
    "sphinxcontrib.bibtex",
    "sphinxcontrib.mermaid",
    "pyvista.ext.plot_directive",
    "pyvista.ext.viewer_directive",
    "myst_nb",
    "sphinx_vtk_xref",
]

# Add any paths that contain templates here, relative to this directory.
templates_path = ["_templates"]

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
# This pattern also affects html_static_path and html_extra_path.
exclude_patterns = [
    "**.ipynb_checkpoints",
    ".DS_Store",
    "_autoapi_templates",
    "_build",
    "Thumbs.db",
    # a plan records what was intended before implementation and is not updated
    # afterwards, so a published one would be wrong by design (docs spec §3.1)
    "developer/plans/**",
    "reference/generated/api/index.rst",
    "generated/gallery/**/*.ipynb",
]

# The file extensions of source files.
source_suffix = {
    ".rst": "restructuredtext",
    ".ipynb": "myst-nb",
}

# The master toctree document.
root_doc = "index"

# Sphinx document translation with sphinx gettext feature uses these settings:
locale_dirs = ["locale/"]
gettext_compact = False


# -- Project information -----------------------------------------------------
# See https://www.sphinx-doc.org/en/master/config.html#project-information

project = "GeoVista"
now = dt.datetime.now(dt.UTC)
copyright_years = f"2021 - {now.year}"
copyright = f"{copyright_years}, {project} Contributors"  # noqa: A001
# Explicitly unset to save rendering by sphinx as an additional line on the
# page footer, thus minimising the footer footprint. Instead, append "author"
# to "copyright".
author = ""

on_rtd = os.environ.get("READTHEDOCS") == "True"
rtd_version = os.environ.get("READTHEDOCS_VERSION")

if rtd_version is not None:
    # Make rtd_version safe for use in shields.io badges.
    rtd_version = rtd_version.replace("_", "__")
    rtd_version = rtd_version.replace("-", "--")
    rtd_version = quote(rtd_version)

# branch, tag, external (for pull requests) or unknown.
rtd_version_type = os.environ.get("READTHEDOCS_VERSION_TYPE")

# get the short commit sha.
rev_parse = subprocess.run(
    ["git", "rev-parse", "--short", "HEAD"],  # noqa: S607
    capture_output=True,
    text=True,
    check=True,
)
commit_sha = rev_parse.stdout.strip()

# the evidence of each specification's Verification table links into the tag of
# a release, or the commit of any other build (ledger spec §2 decision 18)
geovista_ledger_source = importlib.import_module("geovista_ledger").source(
    os.environ,
    subprocess.run(
        ["git", "rev-parse", "HEAD"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip(),
)

if on_rtd:
    # https://www.sphinx-doc.org/en/master/usage/restructuredtext/directives.html#including-content-based-on-tags
    # https://www.sphinx-doc.org/en/master/usage/configuration.html#conf-tags
    tags.add("on_rtd")  # noqa: F821

# The full version, including alpha/beta/rc tags
version = release = get_version("geovista")

rst_epilog = f"""
.. |gv_version| replace:: v{version}
.. |build_date| replace:: ({now.strftime("%Y-%m-%d")})
"""

# docs src directory
docs_src_dir = Path(__file__).resolve().parent
docs_cache_dir = docs_src_dir.parent / "image_cache"
docs_images_dir = docs_src_dir / "_static" / "images"
root_dir = docs_src_dir.parents[1]
package_src_dir = root_dir / "src"
package_dir = package_src_dir / "geovista"

# prepare to download image cache for each image test
if docs_cache_dir.is_dir() and not docs_cache_dir.is_symlink():
    # remove directory which may have been created by pytest-pyvista
    # when plugin is bootstrapped by pytest
    shutil.rmtree(str(docs_cache_dir))

if docs_cache_dir.is_symlink() and (
    not docs_cache_dir.exists() or docs_cache_dir.readlink() != CACHE_BASE_DIR
):
    # detected a broken symlink or non-latest version of cache
    docs_cache_dir.unlink()

if not docs_cache_dir.exists():
    CACHE_BASE_DIR.mkdir(parents=True, exist_ok=True)
    # create the symbolic link to the pooch cache
    docs_cache_dir.symlink_to(CACHE_BASE_DIR)

autolog(f"{docs_src_dir=}", section="General")
autolog(f"{docs_cache_dir=}", section="General")
autolog(f"{docs_images_dir=}", section="General")
autolog(f"{root_dir=}", section="General")
autolog(f"{package_src_dir=}", section="General")
autolog(f"{package_dir=}", section="General")


# -- sphinx-tags options -----------------------------------------------------
# See https://sphinx-tags.readthedocs.io/en/latest/index.html

tags_badge_colors = {
    "component:*": "primary",
    "domain:*": "secondary",
    "experimental 🧪": "warning",
    "filter:*": "success",
    "load:*": "dark",
    "plot:*": "danger",
    "projection:*": "warning",
    "resolution:*": "danger",
    "sample:*": "dark",
    "style:*": "light",
    "version:*": "secondary",
    "widget:*": "info",
}

tags_create_tags = True
tags_create_badges = True
tags_index_head = "Themed content tags:"  # tags landing page intro text
tags_intro_text = "🏷 Tags:"  # prefix text for a tags list
tags_overview_title = r""".. _tippy-gv-tagoverview:

:fa:`tags` Tags"""  # title for the tags landing page
tags_output_dir = "tags"
tags_page_header = "Tagged content:"  # tag sub-page, header text
tags_page_title = ":fa:`tags` Tag"  # tag sub-page, title appended with the tag name


# -- sphinx-tippy options ----------------------------------------------------
# See https://github.com/sphinx-extensions2/sphinx-tippy

tippy_enable_wikitips = False
tippy_enable_doitips = False
tippy_rtd_urls = [
    "http://localhost:11000",
    "http://0.0.0.0:11000",
    "http://127.0.0.1:11000",
    "http://localhost:8888",
    "http://0.0.0.0:8888",
    "http://127.0.0.1:8888",
]
# "headerlink" and "sd-stretched-link" are the extension's own defaults, and this
# setting replaces rather than extends them, so both have to be restated. Dropping
# "sd-stretched-link" matters here: sphinx-design builds a card from a zero-size
# anchor stretched over the whole card body by an "::after" rule, so hovering
# anywhere on a card is hovering that anchor. Without it, the tutorials index card
# for region manifold extraction raises a tooltip carrying the page heading and its
# opening paragraph. NB the extension applies these at runtime, in the emitted
# javascript, rather than when it collects tips, so a skipped anchor still has a
# tip generated for it and simply never has one attached.
tippy_skip_anchor_classes = (
    "headerlink",
    "sd-sphinx-override",
    "sd-stretched-link",
)
tippy_skip_urls = [
    ".*#gv-.*",
    ".*#tagoverview",
]
tippy_anchor_parent_selector = "article.bd-article"
tippy_props = {"theme": "light"}

# The tooltip runtime, vendored and pinned rather than fetched from unpkg by every
# reader of every page. The extension defaults to "@popperjs/core@2" and "tippy.js@6",
# which float on a major and take the tooltips away entirely when the CDN is
# unreachable. Named "_static"-relative; sphinx supplies its own cache-busting query.
# NB the directory is "_static/js/" and deliberately neither "_static/tippy/", where
# the extension writes its own generated per-page javascript, nor "_static/vendor/",
# which pydata-sphinx-theme already owns for its fontawesome bundle. Both bundles are
# MIT licensed, so each carries its upstream notice in a sibling "<bundle>.LICENSE.txt"
# that sphinx publishes with the site, the convention pydata-sphinx-theme itself
# follows for the bundles that it vendors.
tippy_js = (
    "js/popper.min.js",
    "js/tippy-bundle.umd.min.js",
)

# Skip generating tooltips for the sphinx-tags badges, whose tip carries only the
# heading of the tag page and so merely repeats the badge that raised it. The page
# is named for the tag slugged the way "sphinx-tags" slugs it, which is not the tag
# text - the unslugged "experimental 🧪" matched no URL at all. As with the gallery
# above, the href is bare between the tag pages themselves and dotted from every
# page carrying a badge, so both shapes are needed.
tag_slugs = [
    re.sub(r"[\s\W]+", "-", tag).lower().strip("-") for tag in tags_badge_colors
]
tippy_skip_urls.extend(rf"{slug}(-.*)?\.html$" for slug in tag_slugs)
tippy_skip_urls.append(rf"(\.\./)*{tags_output_dir}/[^#]*\.html$")

# skip generating tooltips for the sphinx-gallery thumbnails
tippy_skip_urls.extend(sphx_glr("geovista.examples"))


# -- sphinx-togglebutton options ---------------------------------------------
# See https://github.com/executablebooks/sphinx-togglebutton

togglebutton_hint = "Click to show"
togglebutton_hint_hide = "Click to hide"


# -- sphinxcontrib-bibtex options --------------------------------------------
# See https://sphinxcontrib-bibtex.readthedocs.io/en/latest/

bibtex_bibfiles = [
    str(docs_src_dir / "refs.bib"),
]


# -- sphinxcontrib-mermaid options -------------------------------------------
# See https://github.com/mgaitan/sphinxcontrib-mermaid

# What a diagram without a :config: of its own is drawn in, written as front
# matter before it: the roadmap diagrams' light theme, so it stays light on a
# dark page, at its own size and in their type (docs spec §3.9). Mermaid reads
# only the first front matter, so a diagram never opens with its own: it gives
# its settings as :config: and its title as :title:.
mermaid_config = {
    "theme": "default",
    "darkMode": False,
    "themeVariables": {"fontSize": "12px"},
    "flowchart": {"useMaxWidth": False},
    "sequence": {"useMaxWidth": False},
    "class": {"useMaxWidth": False},
    "state": {"useMaxWidth": False},
    "er": {"useMaxWidth": False},
}


# -- myst-nb options ---------------------------------------------------------
# See https://myst-nb.readthedocs.io/en/latest/configuration.html

nb_execution_mode = "cache"
nb_execution_raise_on_error = True
nb_execution_timeout = -1
nb_number_source_lines = True
nb_render_text_lexer = "python"


# -- nitpicky options --------------------------------------------------------
# See https://www.sphinx-doc.org/en/master/usage/configuration.html#confval-nitpicky

nitpicky = True
nitpick_ignore_regex = [
    (r"py:.*", r"Corners"),  # TBD: geovista.geodesic.PANEL_BBOX_BY_IDX
    (r"py:.*", r"h3.get_res0_cells"),  # no uber/h3 sphinx docs available
    (r"py:.*", r"scooby.Report"),  # no scooby sphinx docs available
    (r"py:.*", r"pv"),  # TBD: geovista.geoplotter, geovista.gridlines (lazy import)
    (r"py:class", r"numpy.typing.ArrayLike"),  # TBD: geovista.pantry.data (lazy import)
    (r"py:class", r"ArrayLike"),  # TBD: geovista.search (use of type)
    (r"py:class", r"numpy.typing.NDArray"),  # TBD: geovista.units (use of type)
    (r"py:class", r"np$"),  # TBD: geovista.units (lazy import)
    (r"py:mod", r"pyvistaqt"),  # no :mod:`pyvistaqt` inventory entry available
]


# -- sphinx.ext.todo options -------------------------------------------------
# See https://www.sphinx-doc.org/en/master/usage/extensions/todo.html
todo_include_todos = False
todo_emit_warnings = False  # set to True, to discover todos in the code


# -- numpydoc options --------------------------------------------------------
# See https://numpydoc.readthedocs.io/en/latest/index.html

numpydoc_attributes_as_param_list = True
numpydoc_class_members_toctree = False
numpydoc_show_class_members = False
numpydoc_use_plots = True
numpydoc_xref_aliases = {
    "Actor": "pyvista.Actor",
    "ArrayLike": "numpy.typing.ArrayLike",
    "BBox": "geovista.geodesic.BBox",
    "bool": ":class:`python:bool`",
    "CRSLike": "geovista.crs.CRSLike",
    "CloudPreference": "geovista.pantry.data.CloudPreference",
    "Corners": "geovista.geodesic.Corners",
    "Geod": "pyproj.geod.Geod",
    "Path": "pathlib.Path",
    "Preference": "geovista.common.Preference",
    "PolyData": "pyvista.PolyData",
    "StructuredGrid": "pyvista.StructuredGrid",
    "Texture": "pyvista.Texture",
    "Theme": "pyvista.plotting.themes.Theme",
    "VectorLike": "geovista.common.VectorLike",
}
numpydoc_xref_ignore = {"optional", "default", "of"}
numpydoc_xref_param_type = True


# -- autodoc options ---------------------------------------------------------
# See https://sphinx-autoapi.readthedocs.io/en/latest/how_to.html#how-to-include-type-annotations-as-types-in-rendered-docstrings
#     https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html

autodoc_typehints = "description"
autodoc_typehints_description_target = "documented"


# -- autoapi options ---------------------------------------------------------
# See https://sphinx-autoapi.readthedocs.io/en/latest/reference/config.html
#     https://github.com/readthedocs/sphinx-autoapi
#

autoapi_dirs = [
    package_src_dir,
]
autoapi_root = "reference/generated/api"
autoapi_template_dir = "_autoapi_templates"
autoapi_ignore = [
    str(package_dir / "_version.py"),
    str(package_dir / "__main__.py"),
    str(package_dir / "cli.py"),
    str(package_dir / "examples/*"),
]
autoapi_member_order = "groupwise"
autoapi_options = [
    "members",
    # "inherited-members",
    "undoc-members",
    # "private-members",
    "special-members",
    "show-inheritance",
    # "show-inheritance-diagram",
    "show-module-summary",
    "imported-members",
]

autoapi_python_class_content = "both"
autoapi_keep_files = True
autoapi_add_toctree_entry = False

autolog(f"{autoapi_dirs=}", section="autoapi")
autolog(f"{autoapi_ignore=}", section="autoapi")
autolog(f"{autoapi_root=}", section="autoapi")


# -- internationalization options --------------------------------------------
# See https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-internationalization

language = "en"


# -- pygments options --------------------------------------------------------
# See https://pygments.org/styles/
# See https://pygments.org/docs/lexers/#lexers-for-python-and-related-languages

# The name of the Pygments (syntax highlighting) style to use.
highlight_language = "python"
highlight_options = {
    "default": "python",
    "bash": "powershell",
    "python": "python",
}
pygments_style = "friendly"


# -- HTML output options -----------------------------------------------------
# See https://www.sphinx-doc.org/en/master/config.html#options-for-html-output

# The theme to use for HTML and HTML Help pages.  See the documentation for
# a list of builtin themes.

html_theme = "sphinx_book_theme"
html_logo = "_static/brand/geovista-title.svg"

html_context = {
    "github_url": "https://github.com",
    "github_user": "bjlittle",
    "github_repo": "geovista",
    "github_version": "main",
    "doc_path": "docs/src",
    # sidebar-version
    "on_rtd": on_rtd,
    "rtd_version": rtd_version,
    "rtd_version_type": rtd_version_type,
    "commit_sha": commit_sha,
}

html_sidebars = {
    "**": [
        "navbar-logo.html",
        "sidebar-version.html",
        "icon-links.html",
        "search-button-field.html",
        "sbt-sidebar-nav.html",
    ]
}

html_theme_options = {
    "extra_footer": f"Made with ❤️ and ☕ on {now.strftime('%b %d %Y')}.",
    "icon_links": [
        {
            "name": "GitHub Discussions",
            "url": "https://github.com/bjlittle/geovista/discussions",
            "icon": "fa fa-comments fa-fw",
        },
        {
            "name": "GitHub Issues",
            "url": "https://github.com/bjlittle/geovista/issues",
            "icon": "far fa-circle-dot fa-fw",
        },
        {
            "name": "GitHub PRs",
            "url": "https://github.com/bjlittle/geovista/pulls",
            "icon": "fa fa-code-pull-request fa-fw",
        },
        {
            "name": "Bluesky",
            "url": "https://bsky.app/profile/geovista.bsky.social",
            "icon": "fa-brands fa-bluesky",
        },
        {
            "name": "YouTube",
            "url": "https://www.youtube.com/@geovista_devs/videos",
            "icon": "fa-brands fa-youtube",
        },
        {
            "name": "PyVista",
            "url": "https://docs.pyvista.org",
            "icon": "fa-brands fa-python",
        },
    ],
    "max_navbar_depth": 3,
    "navigation_with_keys": False,
    "path_to_docs": "docs/src",
    "repository_branch": "main",
    "repository_url": "https://github.com/bjlittle/geovista",
    "show_navbar_depth": 1,
    "show_prev_next": True,
    "show_toc_level": 4,
    "toc_title": "On this page",
    "use_download_button": True,
    "use_edit_page_button": False,
    "use_fullscreen_button": True,
    "use_issues_button": False,
    "use_repository_button": True,
    "use_sidenotes": True,
    "use_source_button": False,
}

if on_rtd and rtd_version == "latest":
    html_theme_options["announcement"] = """
        ⚠️ Viewing <b>latest</b> development version. Released
        <a href="https://geovista.readthedocs.io/en/stable/">stable</a>
        version also available."""

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = [
    "_static",
]
html_css_files = [
    "color.css",
    "diagrams.css",
    "readingtime.css",
    "roadmap_diagrams.css",
    "style.css",
    "theme_overrides.css",
]
html_js_files = [
    "roadmap_diagrams.js",
    "sidebar_toggle.js",
]


# -- sphinx-sitemap ----------------------------------------------------------
# See https://sphinx-sitemap.readthedocs.io/en/latest/index.html

if on_rtd and rtd_version == "stable":
    extensions.append("sphinx_sitemap")

    html_baseurl = "https://geovista.readthedocs.io/en/stable/"

    sitemap_url_scheme = "{link}"
    sitemap_excludes = [
        "search.html",
        "genindex.html",
        "_modules/*",
        "py-modindex.html",
        "*/sg_execution_times.html",
    ]


# -- intersphinx options -----------------------------------------------------
# See https://www.sphinx-doc.org/en/master/usage/extensions/intersphinx.html

#: The directory of the vendored fallback inventories, relative to this file.
#: It carries one inventory per mapping below, named after it, refreshed by
#: ".github/scripts/inventories.py".
INVENTORY_DIR = "_inventory"

#: The documentation sets cross-referenced by intersphinx.
INTERSPHINX_URLS = {
    "cartopy": "https://cartopy.readthedocs.io/stable/",
    "geopy": "https://geopy.readthedocs.io/en/stable/",
    "matplotlib": "https://matplotlib.org/stable/",
    "numpy": "https://numpy.org/doc/stable/",
    "pint": "https://pint.readthedocs.io/en/stable/",
    "platformdirs": "https://platformdirs.readthedocs.io/en/stable/",
    "pooch": "https://www.fatiando.org/pooch/latest/",
    "pyproj": "https://pyproj4.github.io/pyproj/stable/",
    "python": "https://docs.python.org/3/",
    "pyvista": "https://docs.pyvista.org/",
    "pyvistaqt": "https://qt.pyvista.org/",
    "rasterio": "https://rasterio.readthedocs.io/en/stable/",
    "requests": "https://requests.readthedocs.io/en/stable/",
}

# each inventory is sought remotely first, so that a build always carries the
# current targets, and falls back on its vendored copy only when the remote
# cannot be reached. sphinx reports the failure of an earlier location at
# "info" rather than "warning" once a later one succeeds, so a fallback that
# is used leaves "--fail-on-warning" unaffected. see "intersphinx_resilience"
# for what happens when there is no usable fallback either
intersphinx_mapping = {
    name: (url, (None, f"{INVENTORY_DIR}/{name}.inv"))
    for name, url in INTERSPHINX_URLS.items()
}


# -- copybutton options ------------------------------------------------------
# See https://sphinx-copybutton.readthedocs.io/en/latest/

copybutton_prompt_text = r">>> |\.\.\. |\$"
copybutton_prompt_is_regexp = True
copybutton_line_continuation_character = "\\"


# -- doctest options ---------------------------------------------------------
# See https://www.sphinx-doc.org/en/master/usage/extensions/doctest.html#configuration

doctest_global_setup = "import geovista"


# -- extlinks options --------------------------------------------------------
# See https://www.sphinx-doc.org/en/master/usage/extensions/extlinks.html

extlinks = {
    "issue": ("https://github.com/bjlittle/geovista/issues/%s", "#%s"),
    "pull": ("https://github.com/bjlittle/geovista/pull/%s", "#%s"),
    "user": ("https://github.com/%s", "@%s"),
}


# -- numfig options ----------------------------------------------------------
# See https://www.sphinx-doc.org/en/master/usage/configuration.html#confval-numfig

numfig = True

numfig_format = {
    "code-block": "Listing %s:",
    "figure": "Fig. %s:",
    "section": "Section %s:",
    "table": "Table %s:",
}


# -- pyvista options ---------------------------------------------------------

# Manage errors
pyvista.set_error_output_file("errors.txt")

# Ensure that off-screen rendering is used for docs generation, including by
# each parallel sphinx-gallery worker, which is a fresh process that only sees
# the environment. A worker rendering on-screen blocks the build indefinitely.
pyvista.OFF_SCREEN = True
os.environ["PYVISTA_OFF_SCREEN"] = "true"

# Preferred plotting style for documentation, which is also exported for each
# parallel sphinx-gallery worker. geovista defers its default theme to this
# environment variable when it is set.
pyvista.set_plot_theme("geovista_document")
os.environ["PYVISTA_PLOT_THEME"] = "geovista_document"
pyvista.set_jupyter_backend(None)

# Necessary when building the sphinx gallery
pyvista.BUILDING_GALLERY = True
os.environ["PYVISTA_BUILDING_GALLERY"] = "true"

# Save figures in specified directory
pyvista_images_dir = docs_src_dir / "generated" / "images"
pyvista.FIGURE_PATH = str(pyvista_images_dir)
if not pyvista_images_dir.exists():
    pyvista_images_dir.mkdir(parents=True, exist_ok=True)

scraper = DynamicScraper()


# -- sphinx-gallery options --------------------------------------------------
# See https://sphinx-gallery.github.io/stable/configuration.html

sphinx_gallery_conf = {
    "default_thumb_file": str(docs_images_dir / "gallery-thumb.png"),
    "filename_pattern": "/.*",
    "ignore_pattern": "(__init__)|(clouds_stratify)|(fesom)|(synthetic)",
    "examples_dirs": str(package_dir / "examples"),
    "gallery_dirs": GALLERY_DIRS,
    "min_reported_time": 90,
    "write_computation_times": False,
    "matplotlib_animations": True,
    # see https://github.com/sphinx-gallery/sphinx-gallery/pull/195
    "plot_gallery": "'True'",
    "doc_module": "geovista",
    "image_scrapers": (scraper, "matplotlib"),
    "download_all_examples": False,
    "remove_config_comments": True,
    "within_subsection_order": "ExampleTitleSortKey",
    # render the examples in "gallery_scenes.STATIC" without an interactive
    # scene, alongside the default reset of the plotting modules
    "reset_modules": ("matplotlib", "seaborn", "gallery_scenes.reset"),
    "reset_modules_order": "both",
}

# sphinx-gallery only executes the examples of one sub-gallery at a time, and
# most hold no more than four, so more workers add memory but not speed. Note
# that a value of True defers to the sphinx-build --jobs option instead.
SPHX_GLR_WORKERS = 4

workers = min(SPHX_GLR_WORKERS, os.process_cpu_count() or 1)

if not _env_flag("GEOVISTA_SPHX_GLR_SERIAL") and workers > 1:
    sphinx_gallery_conf["parallel"] = workers
    msg = f"parallel build configured ({workers} workers)"
else:
    msg = "serial build configured"

autolog(msg, section="sphinx-gallery")


# -- pyvista-plot directive options ------------------------------------------

DIRECTIVE_NAME = "pyvista-plot"
DIRECTIVE = f".. {DIRECTIVE_NAME}::\n\n"
PATTERN = r"""(?P<prefix>.*)
              (?P<rubric>\.\.\ rubric::\ Examples?\n\n)
              (?P<examples>.*)
              (?P<postfix>(\.\.\ rubric::)?.*)"""
REGEX = re.compile(PATTERN, flags=re.DOTALL | re.MULTILINE | re.VERBOSE)

pyvista_plot_setup = """
from pyvista import set_plot_theme as __s_p_t
__s_p_t('geovista_document')
del __s_p_t
"""
pyvista_plot_cleanup = pyvista_plot_setup
pyvista_plot_skip_optional = False


def indent(block: str, amount: int = 3) -> str:
    """Indent the document text `block` by the specified amount.

    Honours indenting multi-lines within the `block`.

    """
    return "\n".join(
        " " * amount + line if line else line for line in block.split("\n")
    )


def geovista_skip_member(
    app: Sphinx,
    what: str,
    name: str,  # noqa: ARG001
    obj: Mapper,
    skip: bool,  # noqa: FBT001
    options: Iterable[str],  # noqa: ARG001
) -> bool:
    """Inject the ``pyvista-plot`` directive into the docstring.

    The directive will be injected between an ``Example`` or ``Examples`` rubric,
    and the associated text block of the rubric, which itself will be indented
    appropriately to belong to the scope of the injected directive.

    Note that the directive will be at the same level as the rubric.

    A private base is also dropped from a class, as the API reference can neither
    link it nor document it, e.g., the base ``GeoPlotterBase`` has for ``mypy``
    alone.

    """
    if what == "class":
        obj.bases = [
            base for base in obj.bases if not base.rpartition(".")[2].startswith("_")
        ]

    plot_docstring = app.builder.config.plot_docstring
    targets = ["class", "function", "method", "property", "module"]

    if not skip and plot_docstring and what in targets:
        match = REGEX.fullmatch(obj.docstring)
        if match is not None:
            examples = match.group("examples")
            if DIRECTIVE_NAME not in examples:
                prefix = match.group("prefix")
                rubric = match.group("rubric")
                postfix = match.group("postfix")
                new = f"{prefix}{rubric}{DIRECTIVE}{indent(examples)}{postfix}"
                obj.docstring = new

    return skip


def _bool_eval(*, arg: str | bool) -> bool:
    """Sanitise to a boolean only configuration."""
    if isinstance(arg, str):
        with contextlib.suppress(TypeError):
            arg = ast.literal_eval(arg.capitalize())

    return bool(arg)


def generate_carousel(
    app: Sphinx,
    fname: Path,
    ncards: int | None = None,
    margin: int | None = None,
    width: int | None = None,
) -> None:
    """Generate and write the gallery carousel RST file."""
    if ncards is None:
        ncards = 3

    if margin is None:
        margin = 4

    if width is None:
        width = "25%"

    base = Path(app.srcdir, *GALLERY_DIRS.split("/"))
    cards_by_link = {}

    # the carousel cards carry only a background image and no text. since
    # pydata-sphinx-theme 0.16 an empty card body is still rendered, which
    # paints over the image, so suppress it with bootstrap "display: none".
    # see https://github.com/bjlittle/geovista/issues/1247
    card = r""".. card::
    :img-background: {image}
    :link: {link}
    :link-type: ref
    :width: {width}
    :margin: {margin}
    :class-body: d-none
"""

    for root, _, files in base.walk():
        if root.name == "images":
            root_relative = root.relative_to(app.srcdir)
            link_relative = root.parent.relative_to(app.srcdir)

            for file in files:
                path = Path(file)
                if path.suffix == ".png":
                    # generate the card "img-background" filename
                    image = root_relative / path

                    # generate the card "link" reference
                    # remove numeric gallery image index e.g., "001"
                    parts = path.stem.split("_")[:-1]
                    link = parts[:2] + list(link_relative.parts) + parts[2:]

                    # enforce lower-case link, which resolves correctly
                    # for mixed case targets
                    link = f"{'_'.join(link)}.py".lower()

                    kwargs = {
                        "image": image,
                        "link": link,
                        "width": width,
                        "margin": margin,
                    }

                    cards_by_link[link] = card.format(**kwargs)

    # sort the cards by their link
    cards = [cards_by_link[link] for link in sorted(cards_by_link.keys())]
    cards = textwrap.indent("\n".join(cards), prefix=" " * 4)

    # now, create the card carousel
    carousel = f""".. card-carousel:: {ncards}

{cards}

.. rst-class:: center

    :fa:`images` Gallery Carousel

"""

    # finally, write the rst for the gallery carousel
    Path(app.srcdir, fname).write_text(carousel)


def geovista_builder_inited(app: Sphinx) -> None:
    """Configure geovista sphinx options."""
    plot_docstring = _bool_eval(arg=app.builder.config.plot_docstring)
    plot_gallery = _bool_eval(arg=app.builder.config.plot_gallery)
    plot_inline = _bool_eval(arg=app.builder.config.plot_inline)
    plot_tutorial = _bool_eval(arg=app.builder.config.plot_tutorial)

    # sanitise the config option from str to bool
    app.builder.config.plot_docstring = plot_docstring

    # report diagnostics
    autolog(f"{plot_docstring=}", section="GeoVista")
    autolog(f"{plot_gallery=}", section="GeoVista")
    autolog(f"{plot_inline=}", section="GeoVista")
    autolog(f"{plot_tutorial=}", section="GeoVista")


def geovista_carousel(
    app: Sphinx,
    env: BuildEnvironment,  # noqa: ARG001
    docnames: list[str],  # noqa: ARG001
) -> None:
    """Create the gallery carousel."""
    # create empty or truncate existing file
    fname = Path(app.srcdir, "gallery_carousel.txt")

    with fname.open("w"):
        pass

    if _bool_eval(arg=app.builder.config.plot_gallery):
        # only generate the carousel if we have a gallery
        generate_carousel(app, fname)


def geovista_execution_mode(
    app: Sphinx,  # noqa: ARG001
    config: Config,
) -> None:
    """Configure the myst-nb notebook execution mode from ``plot_tutorial``.

    Turning execution off is a change to a value whose change re-reads every
    document, so it is made as the configuration is read. Sphinx compares the
    configuration with the last build's before ``builder-inited``, so a change made
    there was stored with the environment, then read as changed on every later run,
    and no build was ever incremental (#2904).
    """
    if not _bool_eval(arg=config.plot_tutorial):
        # https://myst-nb.readthedocs.io/en/latest/configuration.html#execution
        config["nb_execution_mode"] = "off"


def geovista_plot_inline(
    app: Sphinx,  # noqa: ARG001
    config: Config,
) -> None:
    """Configure the pyvista plot directive skip optional option."""
    plot_inline = _bool_eval(arg=config.plot_inline)
    config["pyvista_plot_skip_optional"] = not plot_inline


def setup(app: Sphinx) -> None:
    """Configure sphinx application."""
    # we require the output of this extension
    app.setup_extension("sphinx_gallery.gen_gallery")
    # register geovista options
    app.add_config_value(name="plot_docstring", default="True", rebuild="html")
    app.add_config_value(name="plot_inline", default="True", rebuild="html")
    app.add_config_value(name="plot_tutorial", default="True", rebuild="html")
    # early configuration of geovista options, see
    # https://www.sphinx-doc.org/en/master/extdev/event_callbacks.html
    app.connect("builder-inited", geovista_builder_inited, priority=10)
    # register callback to configure the pyvista plot directive
    app.connect("config-inited", geovista_plot_inline)
    # register callback to configure the myst-nb notebook execution mode
    app.connect("config-inited", geovista_execution_mode)
    # register callback for the autoapi event
    app.connect("autoapi-skip-member", geovista_skip_member)
    # register callback to generate gallery carousel
    app.connect("env-before-read-docs", geovista_carousel)
