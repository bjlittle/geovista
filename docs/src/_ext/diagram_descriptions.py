# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Give each diagram its alt text as the description a screen reader reads.

sphinxcontrib-mermaid keeps a diagram's ``:alt:`` on its node, but its HTML
builder writes none of it into the page. This extension writes it into the
diagram as ``accDescr``, which Mermaid draws into the SVG as its ``desc``, the
description that the SVG's ``aria-describedby`` names (docs spec §3.9).

"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sphinxcontrib.mermaid import mermaid

if TYPE_CHECKING:
    from docutils import nodes
    from sphinx.application import Sphinx

#: The line that opens and closes a diagram's front matter.
FRONT = "---"


def described(code: str, alt: str) -> str:
    """Write ``alt`` into a diagram as its description.

    It goes on the line after the one naming the diagram's type, past the front
    matter sphinxcontrib-mermaid writes and any blank or comment line, joined
    onto one line, as Mermaid reads ``accDescr:`` to the end of its line.

    Parameters
    ----------
    code : str
        The diagram, as sphinxcontrib-mermaid gives it to Mermaid.
    alt : str
        The diagram's alt text.

    Returns
    -------
    str
        The diagram with its description, or as it was if it names no type.

    """
    lines = code.split("\n")
    at = 0
    while at < len(lines):
        line = lines[at].strip()
        if line == FRONT:
            ends = [n for n in range(at + 1, len(lines)) if lines[n].strip() == FRONT]
            if not ends:
                break
            at = ends[0] + 1
        elif not line or line.startswith("%%"):
            at += 1
        else:
            lines.insert(at + 1, "  accDescr: " + " ".join(alt.split()))
            return "\n".join(lines)
    return code


def describe(app: Sphinx, doctree: nodes.document) -> None:  # noqa: ARG001
    """Describe each diagram on a page that has alt text.

    Parameters
    ----------
    app : Sphinx
        The Sphinx application.
    doctree : nodes.document
        The page, as it has just been read.

    """
    for node in doctree.findall(mermaid):
        if alt := node.get("alt"):
            node["code"] = described(node["code"], alt)


def setup(app: Sphinx) -> dict[str, Any]:
    """Describe each diagram as its page is read.

    Parameters
    ----------
    app : Sphinx
        The Sphinx application.

    Returns
    -------
    dict
        The extension's metadata.

    """
    app.setup_extension("sphinxcontrib.mermaid")
    app.connect("doctree-read", describe)
    return {"version": "0.1", "parallel_read_safe": True, "parallel_write_safe": True}
