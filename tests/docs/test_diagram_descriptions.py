# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Tests that a diagram's alt text reaches the reader as its description.

The extension is ``docs/src/_ext/diagram_descriptions.py``. sphinxcontrib-mermaid
keeps a diagram's ``:alt:`` on its node but writes none of it into the HTML, so the
extension writes it into the diagram as ``accDescr``, which Mermaid draws into the
SVG as the description its ``aria-describedby`` names (docs spec §3.9).

A small project is built here to read what the extension writes, and the real
build through ``html_root``, which skips without one, and fails under
``--browser-strict``.

"""

from __future__ import annotations

import html
import importlib.util
import io
from pathlib import Path
import re
import sys
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import ModuleType
    from typing import NoReturn

EXT = Path(__file__).parents[2] / "docs" / "src" / "_ext"

#: What sphinxcontrib-mermaid writes before a diagram without a ``:config:``.
SETTINGS = "---\nconfig:\n  theme: default\n---\n"

#: A diagram drawn in a figure, as the HTML builder writes it.
FIGURE = re.compile(
    r'<figure\b[^>]*>\s*<pre\b[^>]*\bclass="mermaid"[^>]*>(.*?)</pre>', re.DOTALL
)

#: Any diagram, as the HTML builder writes it.
PRE = re.compile(r'<pre\b[^>]*\bclass="mermaid"[^>]*>(.*?)</pre>', re.DOTALL)

#: A diagram's description, as Mermaid reads it.
DESCRIPTION = re.compile(r"^\s*accDescr: (\S.*)$", re.MULTILINE)


@pytest.fixture(scope="module")
def descriptions(require: Callable[[str], NoReturn]) -> ModuleType:
    """Load the extension by path, or skip without sphinx."""
    try:
        import sphinx  # noqa: F401, PLC0415
        import sphinxcontrib.mermaid  # noqa: F401, PLC0415
    except ImportError:
        require("sphinx and sphinxcontrib-mermaid are needed")
    found = importlib.util.spec_from_file_location(
        "diagram_descriptions", EXT / "diagram_descriptions.py"
    )
    module = importlib.util.module_from_spec(found)
    sys.modules[found.name] = module
    found.loader.exec_module(module)
    return module


def build(src: Path, out: Path, page: str) -> str:
    """Build a project of one page, returning the page's HTML."""
    from sphinx.application import Sphinx  # noqa: PLC0415
    from sphinx.util.docutils import docutils_namespace  # noqa: PLC0415

    src.mkdir()
    # "app" silences a node registered twice, as a build in this process without
    # docutils_namespace leaves sphinx's own nodes registered.
    (src / "conf.py").write_text(
        'extensions = ["myst_parser", "diagram_descriptions"]\n'
        'suppress_warnings = ["app"]\n',
        encoding="utf-8",
    )
    (src / "index.md").write_text(page, encoding="utf-8")
    warning = io.StringIO()
    with pytest.MonkeyPatch.context() as patch, docutils_namespace():
        patch.syspath_prepend(str(EXT))
        app = Sphinx(
            str(src),
            str(src),
            str(out / "html"),
            str(out / "doctrees"),
            "html",
            status=io.StringIO(),
            warning=warning,
        )
        app.build()
    assert not warning.getvalue(), warning.getvalue()
    return (out / "html" / "index.html").read_text(encoding="utf-8")


def test_the_description_follows_the_line_naming_the_diagram(descriptions):
    """It goes after the diagram's type, below the front matter."""
    code = SETTINGS + "flowchart LR\n  a --> b"

    assert descriptions.described(code, "Two boxes.") == (
        SETTINGS + "flowchart LR\n  accDescr: Two boxes.\n  a --> b"
    )


def test_a_description_over_several_lines_is_joined_onto_one(descriptions):
    """Mermaid reads ``accDescr:`` to the end of its line."""
    code = "flowchart LR\n  a --> b"

    assert descriptions.described(code, " Two\n   boxes,  a to b. ") == (
        "flowchart LR\n  accDescr: Two boxes, a to b.\n  a --> b"
    )


def test_blank_and_comment_lines_before_the_type_are_passed_over(descriptions):
    """The type is the first line that is neither blank nor a comment."""
    code = SETTINGS + "\n%% the states\nstateDiagram-v2\n  [*] --> a"

    assert descriptions.described(code, "One state.") == (
        SETTINGS + "\n%% the states\nstateDiagram-v2\n  accDescr: One state.\n"
        "  [*] --> a"
    )


@pytest.mark.usefixtures("descriptions")
def test_the_built_page_carries_the_alt_text_of_each_diagram(tmp_path):
    """A diagram with alt text is described in the HTML, and one without is not."""
    page = (
        "# Page\n\n"
        "```{mermaid}\n:alt: Two boxes, a to b.\n:caption: A demo\n\n"
        "flowchart LR\n  a --> b\n```\n\n"
        "```{mermaid}\nerDiagram\n  A ||--o{ B : has\n```\n"
    )

    built = build(tmp_path / "src", tmp_path / "out", page)

    described, plain = (html.unescape(code) for code in PRE.findall(built))
    assert "flowchart LR\n  accDescr: Two boxes, a to b.\n  a --> b" in described
    assert "accDescr" not in plain


def test_every_diagram_of_a_specification_carries_its_description(html_root):
    """Each specification's diagrams are drawn in figures, each described."""
    pages = sorted((html_root / "developer" / "specs").glob("*.html"))
    figures = {
        page.name: FIGURE.findall(page.read_text(encoding="utf-8")) for page in pages
    }
    undescribed = [
        f"{name}: diagram {number}"
        for name, codes in figures.items()
        for number, code in enumerate(codes, start=1)
        if not DESCRIPTION.search(html.unescape(code))
    ]

    assert any(figures.values()), "no specification draws a diagram in a figure"
    assert not undescribed, (
        "sphinxcontrib-mermaid drops :alt:, and diagram_descriptions did not "
        "write it as accDescr:\n" + "\n".join(undescribed)
    )
