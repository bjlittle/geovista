# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Tests that every diagram the documentation draws opens with one front matter at most.

sphinxcontrib-mermaid writes the settings of ``mermaid_config`` as front matter
before each diagram without a ``:config:``, and Mermaid reads only the first front
matter it is given. A diagram whose body opens with front matter of its own is
then lost while the build passes, since the reader's browser draws the diagram
(docs spec §8 item 9). Mermaid 11.12.1 fails to parse a flowchart, a state diagram
or an entity relationship diagram that does, and shows its error graphic on the
page. It draws a gitGraph without the settings of its own front matter. So the
built HTML is read, as only it holds the text Mermaid is given.

The checks of a tree run on small pages written here, and on the real build
through ``html_root``, which skips without one, and fails under
``--browser-strict``.
"""

from __future__ import annotations

from html.parser import HTMLParser
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

#: A diagram's settings, as Mermaid reads them: a line of three dashes, then
#: everything up to the next.
FRONT = "---"

#: What opens a Mermaid comment or directive, which Mermaid drops once it has
#: taken the first front matter.
COMMENT = "%%"

#: What sphinxcontrib-mermaid writes before a diagram without a ``:config:``.
SETTINGS = "---\nconfig:\n  theme: default\n---\n"


class Scan(HTMLParser):
    """Collect the text of each ``pre`` of the ``mermaid`` class on a page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.texts: list[str] = []
        self.inside = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Open a diagram at a ``pre`` of the ``mermaid`` class."""
        if tag == "pre" and "mermaid" in (dict(attrs).get("class") or "").split():
            self.inside = True
            self.texts.append("")

    def handle_endtag(self, tag: str) -> None:
        """Close a diagram at the end of its ``pre``."""
        if tag == "pre":
            self.inside = False

    def handle_data(self, data: str) -> None:
        """Keep the text inside a diagram."""
        if self.inside:
            self.texts[-1] += data


def diagrams(html: str) -> list[str]:
    """Read the text of every diagram on a page, as Mermaid is given it."""
    scan = Scan()
    scan.feed(html)
    scan.close()
    return [text.strip() for text in scan.texts]


def front_matters(code: str) -> int:
    """Count the front matters a diagram's text opens with.

    Blank lines between them are passed over, and so are comments and directives,
    since Mermaid drops both after taking the first front matter, leaving the next
    at the head of the diagram.
    """
    lines = [line.strip() for line in code.strip().split("\n")]
    count, at = 0, 0
    while at < len(lines) and lines[at] == FRONT:
        if FRONT not in lines[at + 1 :]:
            break
        count += 1
        at = lines.index(FRONT, at + 1) + 1
        while at < len(lines) and (not lines[at] or lines[at].startswith(COMMENT)):
            at += 1
    return count


def check(root: Path) -> tuple[int, list[str]]:
    """Count the diagrams under ``root``, and find each with a second front matter."""
    drawn, faults = 0, []
    for path in sorted(root.rglob("*.html")):
        text = path.read_text(encoding="utf-8")
        if "mermaid" not in text:
            continue
        for number, code in enumerate(diagrams(text), start=1):
            drawn += 1
            if (count := front_matters(code)) > 1:
                name = path.relative_to(root).as_posix()
                faults.append(
                    f"{name}: diagram {number} opens with {count} front matters"
                )
    return drawn, faults


def page(tmp_path: Path, name: str, body: str) -> Path:
    """Write a page of ``body`` under ``tmp_path``."""
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<html><body>{body}</body></html>", encoding="utf-8")
    return path


def pre(code: str, attributes: str = 'class="mermaid"') -> str:
    """Write a diagram's text as sphinxcontrib-mermaid writes it into a page."""
    return f"<pre {attributes}>\n        {code}</pre>"


def test_a_diagram_with_one_front_matter_has_one():
    """The settings sphinxcontrib-mermaid writes are one front matter."""
    assert front_matters(SETTINGS + "flowchart LR\n  a --> b\n") == 1


def test_a_diagram_with_no_front_matter_has_none():
    """A diagram's text that opens with its type has no front matter."""
    assert front_matters("flowchart LR\n  a --> b\n") == 0


def test_a_diagram_opening_with_its_own_front_matter_has_two():
    """A body's own front matter after the settings is a second, blank lines or not."""
    own = "---\ntitle: A demo\n---\nflowchart LR\n  a --> b\n"

    assert front_matters(SETTINGS + own) == 2
    assert front_matters(SETTINGS + "\n\n" + own) == 2


def test_a_comment_before_a_second_front_matter_does_not_hide_it():
    """Mermaid drops comments and directives after the first, so they hide nothing."""
    own = "---\ntitle: A demo\n---\nflowchart LR\n  a --> b\n"

    assert front_matters(SETTINGS + "%% Diagram metadata\n" + own) == 2
    assert front_matters(SETTINGS + '\n%%{init: {"theme": "base"}}%%\n\n' + own) == 2


def test_a_line_of_dashes_inside_a_diagram_is_no_front_matter():
    """Only the lines opening a diagram can be its front matter."""
    assert front_matters(SETTINGS + "flowchart LR\n  a --> b\n---\nc\n---\n") == 1


def test_only_the_text_of_a_mermaid_pre_is_a_diagram():
    """A ``pre`` of another class, and text around a diagram, are not read."""
    body = pre("flowchart LR", 'class="literal-block"') + "<p>---</p>"
    body += pre(SETTINGS + "flowchart LR\n  a --&gt; b")

    assert diagrams(body) == [SETTINGS + "flowchart LR\n  a --> b"]


def test_a_tree_of_diagrams_with_one_front_matter_passes(tmp_path):
    """Every diagram opening with one front matter at most is no fault."""
    page(tmp_path, "a.html", pre(SETTINGS + "flowchart LR"))
    page(tmp_path, "deeper/b.html", pre("flowchart LR") + pre(SETTINGS + "erDiagram"))

    drawn, faults = check(tmp_path)

    assert drawn == 3
    assert faults == []


def test_the_report_names_each_page_and_diagram_at_fault(tmp_path):
    """A fault names its page, relative to the root, and which of its diagrams."""
    twice = pre(SETTINGS + "---\ntitle: A demo\n---\nflowchart LR")
    page(tmp_path, "deeper/b.html", pre(SETTINGS + "flowchart LR") + twice)

    _, faults = check(tmp_path)

    assert faults == ["deeper/b.html: diagram 2 opens with 2 front matters"]


def test_the_report_names_a_diagram_with_a_comment_before_its_own(tmp_path):
    """A comment between the settings and a diagram's own front matter is no cover."""
    hidden = pre(
        SETTINGS + "%% Diagram metadata\n---\ntitle: A demo\n---\nflowchart LR"
    )
    page(tmp_path, "a.html", hidden)

    _, faults = check(tmp_path)

    assert faults == ["a.html: diagram 1 opens with 2 front matters"]


def test_no_built_diagram_opens_with_a_second_front_matter(html_root):
    """No diagram the documentation draws opens with front matter of its own."""
    _, faults = check(html_root)

    assert not faults, (
        "Mermaid reads only the first front matter, so these draw nothing or lose "
        "their own settings: give a diagram's settings as :config: and its title as "
        ":title:\n" + "\n".join(faults)
    )


def test_the_build_draws_some_diagram(html_root):
    """The real build draws diagrams, so the check above is not vacuous."""
    drawn, _ = check(html_root)

    assert drawn, f"no diagram found under {html_root}"
