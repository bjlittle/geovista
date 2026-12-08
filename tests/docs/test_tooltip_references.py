# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Tests that every cross-reference names the ``tippy-gv-`` label of its target.

Each section of the documentation carries two labels on the same target,
``gv-<name>`` and ``tippy-gv-<name>``. ``conf.py`` skips the tooltip of every
link to a bare ``gv-`` label (``tippy_skip_urls``), so a reference naming one
renders a link with no tooltip, and no build warns of it. A reference names
the ``tippy-gv-`` label instead, in the pages, in the changelog fragments the
changelog page renders, and in the docstrings and gallery examples the build
reads from the package.

The sources are read as text, so nothing here needs ``sphinx`` and, unlike the
rest of ``tests/docs``, this module never skips.

"""

from __future__ import annotations

from pathlib import Path
import re
import sys

import pytest

#: The section of the repository checks page that documents this check.
CHECK = "tooltip-references"

#: The repository root, which the trees below are relative to.
ROOT = Path(__file__).parents[2]

#: The trees holding sources the documentation renders.
TREES = ("changelog", "docs/src", "src")

#: The trees holding no source as written: frozen and never built, for the
#: plans, or written by a build from sources read elsewhere in "TREES".
EXCLUDED = (
    "docs/src/developer/plans",  # frozen, and excluded by "conf.py"
    "docs/src/generated",  # written by sphinx-gallery, from "src/geovista/examples"
    "docs/src/reference/generated",  # written by sphinx-autoapi, from "src"
    "docs/src/tags",  # written by sphinx-tags
)

#: The suffixes of the sources a reference can be written in.
SUFFIXES = (".ipynb", ".md", ".py", ".rst", ".txt")

#: A role naming a bare "gv-" label, in reStructuredText or MyST, with or
#: without text of its own, such as ":ref:`gv-x`" or "{ref}`Text <gv-x>`". The
#: text may run over lines, as a role's may.
BARE = re.compile(
    r"(?::(?:num)?ref:|\{(?:num)?ref\})`(?:[^`<]*<)?(?P<label>gv-[^`<>\s]+)>?`"
)


def _sources(root: Path) -> list[Path]:
    """Return the sources under the root that the documentation renders."""
    excluded = [root / name for name in EXCLUDED]
    return sorted(
        path
        for tree in TREES
        for path in (root / tree).rglob("*")
        if path.suffix in SUFFIXES
        and path.is_file()
        and not any(path.is_relative_to(name) for name in excluded)
    )


def _bare(root: Path) -> list[str]:
    """Return each reference to a bare ``gv-`` label, as ``path:line: label``."""
    found = []
    for path in _sources(root):
        text = path.read_text(encoding="utf-8")
        # count LF alone, as a line break; str.splitlines also breaks on U+2028
        found += [
            f"{path.relative_to(root).as_posix()}:"
            f"{text.count(chr(10), 0, match.start()) + 1}: {match['label']}"
            for match in BARE.finditer(text)
        ]
    return found


def _write(root: Path, relative: str, text: str) -> None:
    """Write a source under the root, making its directories."""
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_every_reference_names_a_tippy_label():
    """Each cross-reference names a label whose link is given a tooltip."""
    assert _sources(ROOT), f"no documentation sources found under {ROOT}"
    bare = _bare(ROOT)

    assert not bare, (
        "name the tippy-gv- label of each reference below, as conf.py drops the "
        "tooltip of every link to a bare gv- label:\n" + "\n".join(bare)
    )


@pytest.mark.parametrize(
    "reference",
    [
        ":ref:`gv-x`",
        ":ref:`Text <gv-x>`",
        "{ref}`gv-x`",
        "{ref}`Text <gv-x>`",
        ":numref:`gv-x`",
        "{numref}`Figure %s <gv-x>`",
        ":ref:`Text over\n   two lines <gv-x>`",
    ],
    ids=["rst", "rst-text", "myst", "myst-text", "numref", "myst-numref", "wrapped"],
)
def test_a_reference_to_a_bare_label_is_found(tmp_path, reference):
    """A role naming a bare ``gv-`` label is named, with its line."""
    _write(tmp_path, "docs/src/page.rst", f"Title\n\nSee {reference}.\n")

    assert _bare(tmp_path) == ["docs/src/page.rst:3: gv-x"]


@pytest.mark.parametrize(
    "text",
    [
        ":ref:`tippy-gv-x`",
        ":ref:`Text <tippy-gv-x>`",
        "{ref}`tippy-gv-x`",
        "{ref}`gv- in its text <tippy-gv-x>`",
        ".. _gv-x:",
        "(gv-x)=",
        "https://geovista.readthedocs.io/en/latest/page.html#gv-x",
    ],
    ids=["rst", "rst-text", "myst", "myst-text", "rst-label", "myst-label", "url"],
)
def test_a_tippy_reference_or_a_label_passes(tmp_path, text):
    """A reference to a ``tippy-gv-`` label, a label itself or a URL passes."""
    _write(tmp_path, "docs/src/page.rst", f"{text}\n")

    assert _bare(tmp_path) == []


@pytest.mark.parametrize(
    "relative",
    [
        "changelog/1.contributor.rst",
        "docs/src/common.txt",
        "docs/src/page.md",
        "docs/src/tutorials/page.ipynb",
        "src/geovista/module.py",
    ],
)
def test_every_tree_and_suffix_is_read(tmp_path, relative):
    """The fragments, pages, notebooks and docstrings are all read."""
    _write(tmp_path, relative, "{ref}`gv-x`\n")

    assert _bare(tmp_path) == [f"{relative}:1: gv-x"]


@pytest.mark.parametrize("excluded", EXCLUDED)
def test_an_excluded_tree_is_not_read(tmp_path, excluded):
    """A plan, or a page a build writes, is left as it is."""
    _write(tmp_path, f"{excluded}/page.rst", ":ref:`gv-x`\n")

    assert _bare(tmp_path) == []


def test_a_line_separator_is_no_line_break(tmp_path):
    """Lines are counted on LF alone, so U+2028 in the text moves no reference."""
    _write(
        tmp_path, "docs/src/page.rst", "One\N{LINE SEPARATOR}still one\n:ref:`gv-x`\n"
    )

    assert _bare(tmp_path) == ["docs/src/page.rst:2: gv-x"]


def test_the_gate_fails_where_there_is_no_source(tmp_path, monkeypatch):
    """A tree with no source fails, rather than passing with nothing read."""
    monkeypatch.setattr(sys.modules[__name__], "ROOT", tmp_path)

    with pytest.raises(AssertionError, match="no documentation sources found"):
        test_every_reference_names_a_tippy_label()
