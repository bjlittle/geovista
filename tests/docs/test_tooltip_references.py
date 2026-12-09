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

The links of the build are read, as a reference can be written in more ways
than a pattern over the sources keeps up with: a MyST role with any number of
backticks, a role with its domain, a label in upper case, which Sphinx folds to
lower, or a Markdown link to the label. One inside a literal block or inline
code renders no link at all. Each cross-reference is held to the conditions
the extension itself applies, so one fails here exactly when it would have had
a tooltip, but for naming a bare label.

These need a build, through ``html_root``, which skips without one and fails
under ``--browser-strict``, as the "test docs chrome" job of
``ci-tests-docs.yml`` runs them.

"""

from __future__ import annotations

from html.parser import HTMLParser
import re
from typing import TYPE_CHECKING

import pytest

from .test_tooltips import GUARDS

if TYPE_CHECKING:
    from pathlib import Path

#: The section of the repository checks page that documents this check.
CHECK = "tooltip-references"

#: The class of the body of a page, "tippy_anchor_parent_selector", and so the
#: only part of one the extension attaches a tip within.
ARTICLE = "bd-article"

#: The classes of a cross-reference, which a full URL, written out as a link of
#: its own, does not carry.
INTERNAL = frozenset({"reference", "internal"})

#: The "href" of a link to a bare "gv-" label, the pattern of "tippy_skip_urls"
#: that drops its tooltip, which the extension applies with "re.match".
BARE = re.compile(r".*#gv-")


class Links(HTMLParser):
    """Collect the "href" of each cross-reference that the extension can tip.

    That is each link inside the body of the page, with the classes of a
    cross-reference and none of those the extension refuses a tip.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        # the articles open from the body of the page inwards, so 0 is outside it
        self.depth = 0
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Enter an article, or collect a link in the body of the page."""
        values = dict(attrs)
        classes = set((values.get("class") or "").split())
        href = values.get("href")
        if tag == "article" and (self.depth or ARTICLE in classes):
            self.depth += 1
        elif (
            tag == "a"
            and self.depth
            and href is not None
            and INTERNAL.issubset(classes)
            and not classes.intersection(GUARDS)
        ):
            self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        """Leave an article."""
        if tag == "article" and self.depth:
            self.depth -= 1


def _links(html: str) -> list[str]:
    """Return the "href" of each cross-reference that the extension can tip."""
    links = Links()
    links.feed(html)
    links.close()
    return links.links


def _check(root: Path) -> None:
    """Fail on each link to a bare ``gv-`` label in the build under the root."""
    bare, read = [], 0
    for page in sorted(root.rglob("*.html")):
        links = _links(page.read_text(encoding="utf-8"))
        read += len(links)
        bare += [
            f"{page.relative_to(root).as_posix()}: {href}"
            for href in links
            if BARE.match(href)
        ]

    # a build that reads as having no links at all is one this gate cannot see
    assert read, f"no cross-reference found in the build at {root}"
    assert not bare, (
        "name the tippy-gv- label of the reference behind each link below, as "
        "conf.py drops the tooltip of every link to a bare gv- label:\n"
        + "\n".join(bare)
    )


def _page(*anchors: str) -> str:
    """Return a page whose article holds the anchors."""
    return f'<article class="bd-article">{"".join(anchors)}</article>'


def test_every_reference_names_a_tippy_label(html_root):
    """Each cross-reference in the build names a label whose link has a tooltip."""
    _check(html_root)


@pytest.mark.parametrize(
    "href",
    ["#gv-x", "page.html#gv-x", "../other/page.html#gv-x"],
    ids=["same-page", "sibling", "relative"],
)
def test_a_link_to_a_bare_label_is_found(href):
    """A cross-reference to a bare ``gv-`` label is found, from any page."""
    html = _page(f'<a class="reference internal" href="{href}">Text</a>')

    assert [link for link in _links(html) if BARE.match(link)] == [href]


def test_an_anchor_over_lines_is_read():
    """An anchor whose attributes run over lines is read whole."""
    html = _page('<a\n  class="reference internal"\n  href="#gv-x">Text</a>')

    assert _links(html) == ["#gv-x"]


def test_an_anchor_in_single_quotes_is_read():
    """An anchor is read however its attributes are quoted."""
    html = _page("<a href='#gv-x' class='internal reference'>Text</a>")

    assert _links(html) == ["#gv-x"]


def test_a_link_after_a_nested_article_is_read():
    """A link after an article nested inside the page's article is still in it."""
    html = _page(
        "<article>Nested</article>",
        '<a class="reference internal" href="#gv-x">Text</a>',
    )

    assert _links(html) == ["#gv-x"]


@pytest.mark.parametrize(
    "anchor",
    [
        '<a class="reference internal" href="#tippy-gv-x">Text</a>',
        '<a class="reference external" href="https://x.org/page.html#gv-x">URL</a>',
        '<a class="reference internal" href="page.html">Page</a>',
        "<pre>:ref:`gv-x`</pre>",
        "<code>{ref}`gv-x`</code>",
    ],
    ids=["tippy", "url", "page", "literal-block", "inline-literal"],
)
def test_a_tippy_link_a_url_or_a_literal_passes(anchor):
    """A ``tippy-gv-`` link, a full URL or a literal names no bare label."""
    assert [link for link in _links(_page(anchor)) if BARE.match(link)] == []


@pytest.mark.parametrize("guard", GUARDS)
def test_a_link_that_is_never_tipped_passes(guard):
    """A link of a class the extension refuses a tip has no tooltip to lose."""
    html = _page(f'<a class="{guard} reference internal" href="#gv-x">Card</a>')

    assert _links(html) == []


def test_a_link_outside_the_article_passes():
    """A link outside the article, such as in a sidebar, is never tipped."""
    html = '<nav><a class="reference internal" href="#gv-x">Text</a></nav>'

    assert _links(html + _page()) == []


def test_the_gate_names_each_link_to_a_bare_label(tmp_path):
    """The failure names the page and the ``href`` of each link."""
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "page.html").write_text(
        _page(
            '<a class="reference internal" href="#tippy-gv-x">Fine</a>',
            '<a class="reference internal" href="../index.html#gv-y">Bare</a>',
        ),
        encoding="utf-8",
    )

    with pytest.raises(AssertionError, match=r"sub/page\.html: \.\./index\.html#gv-y"):
        _check(tmp_path)


def test_the_gate_fails_where_it_reads_no_link(tmp_path):
    """A build with no cross-reference fails, as one this gate cannot read."""
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")

    with pytest.raises(AssertionError, match="no cross-reference found"):
        _check(tmp_path)
