.. include:: ../common.txt

.. _gv-developer-checks:
.. _tippy-gv-developer-checks:

:fa:`shield-halved` Repository Checks
=====================================

If a check has failed, find it below. Each section says what the check holds
the repository to, why, and whether there is a way to declare an exception.

``geovista`` holds its own repository to a handful of rules that no third-party
tool knows about. A failure of any of them ends with a link to its section on
this page.

.. note::
   :class: dropdown

   This page covers the checks ``geovista`` wrote itself. Exceptions to
   third-party tools, such as a ``# noqa`` comment, a type-ignore comment, a
   ``filterwarnings`` entry or a ``nitpick_ignore_regex`` pattern, are
   documented by those tools, and may join this page later, as
   row 2 of checks spec §4 describes.


Where It Failed
---------------

.. rubric:: A Test Failed

.. list-table::
    :header-rows: 1
    :widths: 35 65

    * - Check
      - Where an Exception Goes
    * - :ref:`Image Marker <tippy-gv-developer-checks-image-marker>`
      - ``EXEMPT`` in :bash:`tests/test_image_marker.py`
    * - :ref:`Reading-Time Banner <tippy-gv-developer-checks-reading-time-banner>`
      - ``EXEMPT`` in :bash:`tests/docs/test_readingtime_coverage.py`
    * - :ref:`Strict Typing <tippy-gv-developer-checks-strict-typing>`
      - ``RELAXED`` in :bash:`tests/test_ci_typing.py`
    * - :ref:`Python Support <tippy-gv-developer-checks-python-support>`
      - none
    * - :ref:`Dependency Ceilings <tippy-gv-developer-checks-dependency-ceilings>`
      - none
    * - :ref:`Dependency Floors <tippy-gv-developer-checks-dependency-floors>`
      - none
    * - :ref:`Parallel-Safe Extensions <tippy-gv-developer-checks-parallel-safe-extensions>`
      - none
    * - :ref:`Specification Conventions <tippy-gv-developer-checks-spec-conventions>`
      - none
    * - :ref:`Projection Coverage <tippy-gv-developer-checks-projection-coverage>`
      - none
    * - :ref:`README Examples <tippy-gv-developer-checks-readme-examples>`
      - none
    * - :ref:`Pixi Task Tables <tippy-gv-developer-checks-pixi-task-tables>`
      - none
    * - :ref:`Workflow Rules <tippy-gv-developer-checks-workflow-rules>`
      - none
    * - :ref:`Token Permissions <tippy-gv-developer-checks-token-permissions>`
      - none
    * - :ref:`Tooltip References <tippy-gv-developer-checks-tooltip-references>`
      - none
    * - :ref:`Repository Checks <tippy-gv-developer-checks-repository-checks>`
      - none

.. rubric:: A CI Job Failed

.. list-table::
    :header-rows: 1
    :widths: 35 65

    * - Check
      - Where an Exception Goes
    * - :ref:`Changelog Fragment <tippy-gv-developer-checks-changelog-fragment>`
      - the ``skip-changelog`` label
    * - :ref:`Specification Statuses <tippy-gv-developer-checks-spec-statuses>`
      - none
    * - :ref:`Specification Renumbering <tippy-gv-developer-checks-spec-renumbering>`
      - none


.. _gv-developer-checks-image-marker:
.. _tippy-gv-developer-checks-image-marker:

Image Marker
------------

**The rule:** Every test that renders, by showing, plotting, screenshotting or
exporting a scene, carries ``@pytest.mark.image``, on the test, its class or
its module.

**Why:** Rendering needs a display or a GPU, and without one it can crash the
process, taking its ``pytest-xdist`` worker with it. ``pytest -m "not image"``
is how a contributor without either runs the suite, which is only safe if every
test that draws is marked. CI renders under a virtual display, so a missing
marker never fails a test there.

**What enforces it:** :bash:`tests/test_image_marker.py`, which reads the source
of every test module, in every run of the unit tests.

**When it fails:** The message names each test that renders unmarked. Add the
marker. Two other faults are reported too: a test marked ``example`` but not
``image``, as the gallery image tests are a subset of the image tests, so mark
it ``image`` as well; and an entry in ``EXEMPT`` naming a test that no longer
exists, which you remove.

**Declaring an exception:** A test that only appears to draw goes in ``EXEMPT``
in :bash:`tests/test_image_marker.py`, with the reason as its value. A reviewer
will ask about it.

**More:** :ref:`Image test markers <tippy-gv-developer-testing-image-tests-markers>`.


.. _gv-developer-checks-reading-time-banner:
.. _tippy-gv-developer-checks-reading-time-banner:

Reading-Time Banner
-------------------

**The rule:** Every page a reader reads from start to finish opens with one
``readingtime`` banner, after its title and before its first section.

**Why:** The banner tells a reader how long the page will take. A page without
one would be ambiguous between a page that needs none and a page nobody got
round to.

**What enforces it:** :bash:`tests/docs/test_readingtime_coverage.py`, which
reads every page under :bash:`docs/src` as text, so a new page is covered the
day it lands. It needs neither ``sphinx`` nor a build, so it runs in every run of
the unit tests and never skips.

**When it fails:** Add the banner to the page named, or remove a second one.

**Declaring an exception:** A page that is navigated rather than read, such as
a landing page, a generated body, a lookup table or an include of another page,
goes in ``EXEMPT`` in :bash:`tests/docs/test_readingtime_coverage.py`, with the
reason as a comment beside it. ``EXCLUDED_DIRS`` is not for exceptions: it names
trees that ``sphinx`` does not publish as written.

**More:** :ref:`The readingtime directive <tippy-gv-developer-documentation-sphinx-directives-readingtime>`.


.. _gv-developer-checks-strict-typing:
.. _tippy-gv-developer-checks-strict-typing:

Strict Typing
-------------

**The rule:** ``mypy`` checks the whole package in strict mode. No override may
ignore a module's errors, nothing at the top of ``[tool.mypy]`` may silence one,
no module may configure ``mypy`` with a ``# mypy:`` comment, no gallery script may
carry a ``# type: ignore`` comment, and the only per-module relaxations of strict
mode are those listed in ``RELAXED``.

**Why:** The package became fully type checked one module at a time. A single
line of configuration could hand that coverage back, and nothing in a passing
``mypy`` run would show it.

**What enforces it:** :bash:`tests/test_ci_typing.py`, in every run of the unit
tests. It also holds :bash:`.github/workflows/ci-typing.yml` to running the
``mypy`` hook that ``pre-commit.ci`` skips.

**When it fails:** Fix the type error rather than silence it. Where the cause is
upstream, bind an annotated local, as the type coverage specification describes.
A gallery script is published as example code, so a defect it cannot fix is
suppressed in ``pyproject.toml`` and ``RELAXED``, never in the script.

A test named for a row of typing spec §4 fails when that row's trigger fires,
because an upstream release has brought what a cast, a typed local or an override
waits on. Land the row it names, withdrawing what that row's open items describe.
Row 8 fires on a ``pyvista`` floor of 0.50.0, row 9 on a typed ``lazy_loader`` or a
Python floor of 3.15, row 10 on stubs that take an array in
``rasterio.transform.xy``, and row 11 on any name of ``UNTYPED`` gaining
annotations. Withdraw that name from the override and from ``UNTYPED`` in
:bash:`tests/test_ci_typing.py`, and row 11 lands with the last.

**Declaring an exception:** A per-module relaxation goes in ``RELAXED`` in
:bash:`tests/test_ci_typing.py` and in ``pyproject.toml``, only with a reason the
type coverage specification gives. There is no exception to the other rules.

**More:** typing spec §6.


.. _gv-developer-checks-python-support:
.. _tippy-gv-developer-checks-python-support:

Python Support
--------------

**The rule:** Every place that states which versions of Python ``geovista``
supports agrees with the trove classifiers in ``pyproject.toml``.

**Why:** Support is stated in ten places: ``requires-python``, the ``pixi``
features and environments, the exported ``conda`` environment, the version
``mypy`` assumes, and the matrices of the workflows. Nothing else ties them
together, so a version bump that misses one leaves the repository advertising
one thing and testing another.

**What enforces it:** :bash:`tests/test_python_support.py`, in every run of the
unit tests.

**When it fails:** The message names the place that disagrees. Bring it into
line with the classifiers, then run ``pixi lock``.

**Declaring an exception:** None.

**More:** `SPEC 0`_, the support policy ``geovista`` follows.


.. _gv-developer-checks-dependency-ceilings:
.. _tippy-gv-developer-checks-dependency-ceilings:

Dependency Ceilings
-------------------

**The rule:** Every package in :bash:`requirements/pypi-*.txt` is also a ``pixi``
dependency in ``pyproject.toml``, and its ``pixi`` ceiling admits every version
its ``pip`` ceiling does.

**Why:** ``dependabot`` raises the ``pip`` ceilings and never touches the ``pixi``
ones, which have to follow by hand. A ``pixi`` ceiling left behind keeps the lock
on the old release, so CI never tests the version a ``pip`` user may install.
The ``pixi`` ceilings may be looser, since they pin the major version rather than
the minor, so a ``dependabot`` bump beneath one needs nothing more.

**What enforces it:** :bash:`tests/test_dependency_ceilings.py`, in every run of
the unit tests, including those on a ``dependabot`` pull request.

**When it fails:** The message names the package and both ceilings. Raise the
``pixi`` ceiling to match, on the same pull request, then run ``pixi update
<package>`` and confirm the new version with ``pixi list``. ``pixi lock`` alone
keeps the version already locked. A package conda-forge distributes under
another name, such as ``h3-py`` for ``h3``, goes in ``RENAMED`` in
:bash:`tests/conftest.py`. That is a mapping, not an exception.

**Declaring an exception:** None.

**More:** :ref:`Dependabot <tippy-gv-developer-codecraft-dependabot>`.


.. _gv-developer-checks-dependency-floors:
.. _tippy-gv-developer-checks-dependency-floors:

Dependency Floors
-----------------

**The rule:** Every requirement in :bash:`requirements/pypi-*.txt` declares a
floor, equal to the floor of each ``pixi`` declaration of the same package in
``pyproject.toml``. Floors are compared as versions, so ``0.4`` and ``0.4.0``
agree. A ``pixi`` dependency with no ``pip`` counterpart, such as ``python``,
needs no ``pip`` floor.

**Why:** The ``tests floors`` check runs the suite on every pull request in the
``floors`` environment, which resolves the ``pixi`` floors. A ``pip`` floor that
differs promises users releases that no job installs, and a line without one
admits every release on PyPI. ``dependabot`` edits only the ``pip`` side, and has
moved floors before: its grouped bump in :pull:`2219` raised several to the
newest release, and :pull:`2226` then dropped most of them.

**What enforces it:** :bash:`tests/test_dependency_floors.py`, in every run of
the unit tests, including those on a ``dependabot`` pull request. A floor it
cannot read, written with ``>``, ``==``, ``~=`` or a wildcard, is reported
rather than passed over.

**When it fails:** The message names each package, and the files and tables
where its floor is missing or unreadable. Where its floors differ, it gives the
floor in each. Put back a floor that a ``dependabot`` pull request moved, on that
pull request. To raise a floor, raise it on both sides in one
commit and run ``pixi lock``. Lowering one also needs ``pixi update
--environment floors <package>``, since ``pixi lock`` keeps the version already
locked.

**Declaring an exception:** None.

**More:** :ref:`Dependabot <tippy-gv-developer-codecraft-dependabot>`, and
floors spec §4.4.


.. _gv-developer-checks-parallel-safe-extensions:
.. _tippy-gv-developer-checks-parallel-safe-extensions:

Parallel-Safe Extensions
------------------------

**The rule:** Every local ``sphinx`` extension, under :bash:`docs/src/_ext`,
declares that it is safe to read and to write in parallel.

**Why:** ``sphinx`` assumes an extension that does not declare it is unsafe, so
``sphinx-build --jobs``, as Read the Docs runs it, warns and reads serially,
which fails a build run with ``--fail-on-warning``.

**What enforces it:** :bash:`tests/docs/test_ext_parallel.py`, which discovers
the extensions, so a new one is covered the day it lands. It needs ``sphinx``, so
it skips in the unit test environments and runs where ``sphinx`` is installed: in
the :guilabel:`test docs chrome` job of ``ci-tests-docs.yml``, and locally with
``pixi run -e geovista``. Run it there before you push a change to an extension.

**When it fails:** Return ``parallel_read_safe`` and ``parallel_write_safe`` from
the extension's ``setup``.

**Declaring an exception:** None.

**More:** :ref:`Parallel builds <tippy-gv-developer-documentation-parallel>`.


.. _gv-developer-checks-spec-conventions:
.. _tippy-gv-developer-checks-spec-conventions:

Specification Conventions
-------------------------

**The rule:** The design specifications keep their conventions: every numbered
heading carries an anchor, a citation such as ``typing spec §3.2`` is written in
plain text, carries its section sign and names an anchor that exists, and a status
names the work that produced it. A specification in the ledger numbers its
decisions state first, with their provenance, and ends with a Verification table
of one row per decision. An Open Items section numbers its entries the same way,
each carrying the parts its state needs, in order, and naming a row of its own
roadmap that owes it. A row's order against another row is written in its
Scope cell, as ``· 🔗 after row 1``, in one of four relations, once, and never
in prose, and the orderings of every roadmap hold together: no cycle, no row
waiting on a candidate, and no status they contradict. A specification's figures sit in its own folder under
``figures/``, each shown with alt text and a caption, and each a PNG of 150 KB or
less.

**Why:** The repository cites the specifications by section, in code comments,
tests and documentation, so a reader following a citation has to land on the
section it means. An open item is follow-on work, and a reader needs to trust
that it still names the row that owes it and the issue that still tracks it.

**What enforces it:** :bash:`tests/test_spec_conventions.py`, which reads every
file in the repository as text, in every run of the unit tests. It reads them with
the citation grammar of :bash:`docs/src/_ext/geovista_citations.py`, which the
documentation build shares to link every citation it renders. The build's own
output is checked by :bash:`tests/docs/test_rendered_citations.py`.

**When it fails:** The message names the file, line and citation or heading at
fault. For the ledger, it names the decision or row, and says one of these:

- *its second section is not titled Decisions*: keep the decisions in a second
  section titled Decisions, which their citation names.
- *a decision is a bullet, not a numbered entry*, *holds no numbered decision* or
  *decisions are numbered …*: number them 1 to N, and add a new one at the end.
- *opens with no state*, *carries no date, user and pull* or *is retired with no
  agreement*: open the entry with ``🤝 Agreed`` and its date, ``{user}`` and
  ``{pull}``, as in the specifications index's :ref:`tippy-gv-developer-specs-decisions`.
  A retired one adds ``; agreed`` and its original date and ``{pull}``.
- *its last section is not titled Verification* or *holds no ledger*: end the
  specification with a Verification section whose table is headed ``Decision``,
  ``Row``, ``Status`` and ``Evidence`` (owner spec §4.1).
- *is written in 3 cells, and a row holds 4*: the row is missing its Row cell, as
  rows were written before it. Add the row of the roadmap that owns the decision,
  second, as ``| §2 decision 7 | row 2 of §9 | ⏳ pending | |``.
- *a row names …*, *has a second row*, *is out of order* or *has no row*: give the
  table one row per decision, in order, each opening with its decision's citation,
  ``§2 decision 3``. A row written with a bare number is told the citation to write
  (ledger spec §2 decision 17).
- *is not a ledger state*, *is pending, and carries more*, *carries no date …* or
  *… which is not a date*: open the Status cell with a state of ledger spec §3.4,
  carrying what it asks, with dates a calendar holds.
- *is signed off, and says nothing of what was checked*: say in the Evidence cell
  what the reviewer checked.
- *is retired in one section and not the other*: retire it in both.
- *is not a test file*, *does not exist*, *is verified by nothing* or *does not
  cite decision N*: name the test file under ``tests/`` that exercises the
  decision, and cite the decision in it.
- *replaced by …, no decision* or *…, which is not in force*: cite the decision in
  force that replaced it.
- *is owned by no row*: name in the Row cell the one row of the specification's
  own roadmap that delivers the decision, the first by whose landing the whole
  decision holds (owner spec §4.2). Only a retired decision may leave it empty.
- *is owned by more than one row*: name one row, never a range or two; a later
  row that exercises the decision adds evidence instead (owner spec §2 decision 3).
- *is owned by …, which names no row*, *… which does not exist* or *… which is
  another specification's*: name a row of the decision's own roadmap, as
  ``row 2 of §9``. Work in another specification's row is owned by a row of this
  roadmap landing with it (owner spec §2 decision 6).
- *is pending, and owned by …, which has landed*: a row cannot land while a
  decision it owns is pending. In its pull request, verify the decision, sign it
  off, retire it, or move it to a later row, which may be a ``💡 candidate`` for
  work waiting outside the project (owner spec §4.3).
- *is pending, and its Evidence names a row*: move the row into the Row column,
  and leave the Evidence cell empty until the decision is delivered.
- *is verified, and owned by …, which has neither landed nor is in progress*, or
  the same for a decision signed off: the owner is the row whose pull request
  delivered it. Name that row, or, when no row of the roadmap did, add one and
  land it in the same pull request (owner spec §2 decision 11).
- *carries ⬅️ …, which is not a row, date and pull* or *moved from row N, which
  does not exist*: write a move after the owner as ``⬅️``, the row it left, the
  move's date and its ``{pull}`` (owner spec §4.4).

For an open item, it names the item, and says one of these:

- ``'❓ Open' is not a status``, or the same for another state of
  items spec §3.2: the specification is named in ``UNITEMED``, so its items are
  read in the grammar of docs spec §3.6. Every specification has left that list,
  so take it out, and write its items in the grammar of items spec §3.2.
- *it has no Open Items section*, *a heading inside Open Items, under which
  items go unread*, *a second Open Items section, whose items go unread*, *an
  item is a bullet, not a numbered entry*, *an item written after its list has
  ended* or *items are numbered …*: keep every item in one unbroken numbered
  list, under one Open Items section with no subsection, numbered 1 to N with
  a new one appended at the end.
- *opens with no state* or *has no title*: open the entry with its state in
  bold, a dash, then its title in bold, as the specifications index's
  :ref:`tippy-gv-developer-specs-items` shows.
- *carries '…', which is no part*: remove the stray text, or give it the emoji
  of the part it was meant to be.
- *carries no 🔎*, *was found with no date and pull*, *carries no 🎯* or *carries
  no 🎫*, *is settled, and still carries 🎯*, *carries 🎫 …, which is no issue*,
  *carries … twice*, *carries its parts out of order*, *graduates with no date,
  pull and row*, *is settled with no date and reference*, or *carries …, which
  is not a date*: carry the parts items spec §3.2 asks of the item's state, in
  order, each with what it needs.
- *is owed by …, which names no row*, *… is another specification's*, *… does
  not exist* or *… has landed*: point 🎯 at a row of the item's own roadmap
  that has not landed.
- *carries N ⬅️, and must settle or graduate instead*, *is open, and carries
  ⬅️: it is deferred*, *is deferred, and carries no ⬅️*, or *carries ⬅️ …,
  which is not a row, date and pull*: an open item carries no ⬅️, a deferred
  one carries one or two, each naming a row, a date and a pull request.
- *graduates with no 🎫 for its row to cite*, or *graduates to …, which does
  not cite …*, *… names no row*, *… is another specification's* or *… does not
  exist*: graduate to a row of the item's own roadmap that cites the item's
  issue. *… which had landed on …, before its graduation*: graduate to a row
  still to be done, adding one if need be.
- ``item N cites {issue}`M`, as … does``: give the item its own issue; one
  issue tracks one item.
- *carries no section sign at all* or *is a near-miss citation*: write the
  citation the message gives, with its section sign where the grammar reads
  it.

For a roadmap row, it says ``row '…' is not numbered as a row``: write its first
cell as a plain number, ``1``, or with a letter, ``1a``, for a row split in two.
A citation names a row by that cell, so ``**1**``, ``~~1~~`` or ``1.`` names
nothing (items spec §3.1). When it says ``'not started' is not a
status: write 📋 not started``, or the same for ``in progress`` or ``candidate``,
give the state its emoji: ``🚧 in progress``, ``📋 not started`` or
``💡 candidate``, as ledger spec §2 decision 16 agreed.

For an ordering between rows, when it says *… is no ordering*, *… names no
row*, *… name one row*, *… row N does not exist* or *… only before takes a
release*, write one of ``after``, ``before``, ``with`` or ``with or after`` and
one row of the roadmap, or ``before`` and a release. When it says *… within one
roadmap, the later row writes it*, write ``after`` on the later row instead.
When it says *… is written twice*, keep the ordering on the row its reason
belongs to and delete the other. When it says *… orders rows in prose* or
*… in its scope*, move the ordering into its row's Scope cell after a
``· 🔗``, and leave only the reason in the prose, or reword it if it orders a
row against something that is not a row, such as an issue. When it says
*… outside an opener*, put a space either side of the dot (order spec §4.1).

When it says *… closes a cycle through …*, no order of landing meets the
orderings between the rows it names: find the one that is wrong, and reverse or
delete it. When it says *… is not started, and waits on …, a candidate*, make
the waiting row a candidate too, with a trigger of its own, or order it against
another row. When it says *… is in progress* or *… is landed, but …, which it
lands after, has not landed*, *… has landed, but …*, *… is in progress, but …
has not begun*, *… landed on …, before …* or *… landed in the same pull request
as …*, correct the status, or the ordering if it no longer holds: two rows
landing in one pull request are ``with`` each other. When it says *row N lands
with …, which has not landed*, *… which has landed without it*, *… which landed
in another pull request* or *… but neither names the pull request they landed
in*, land the two rows in one pull request, and name it in both statuses
(order spec §4.5). When it says *… land together, as their orderings loop, but
in no one pull request*, the rows each land no later than the other, so one pull
request lands them all: correct the statuses, or the ordering that closes the
loop.

**Declaring an exception:** None for the conventions. A specification not yet
brought into the ledger is named in ``UNLEDGERED``, beside the row of
ledger spec §8 that brings it in. That list is not an exception either: the test
fails if the row lands while the specification is still named, so the list cannot
outlive its work. ``UNITEMED`` named, the same way, each specification whose open
items were not yet in the grammar of items spec §3.2. Row 4 of items spec §8
emptied it, and a test keeps it empty.

**More:** docs spec §3.5, items spec §3.7, order spec §4.5.


.. _gv-developer-checks-projection-coverage:
.. _tippy-gv-developer-checks-projection-coverage:

Projection Coverage
-------------------

**The rule:** Every projection method PROJ offers, and every projection class of
``cartopy``, is recorded as working or failing on a global mesh, and its outcome
changes only when that record does.

**Why:** No release may break a projection that works today, by
crs spec §2 decision 12. The record shows which projections ``geovista`` handles,
and stops that set shrinking by accident while the seam and transform code is
rebuilt.

**What enforces it:** :bash:`tests/transform/test_projection_coverage.py`, in
every run of the unit tests. Each projection takes a global 5° mesh through
``transform_mesh``, and is measured for an exception, coordinates that are not
finite or run away, folded cells and torn cells.

**When it fails:** Move a projection that now works from ``FAILS`` to ``WORKS``,
or from ``CARTOPY_FAILS`` to ``CARTOPY_WORKS``. One that no longer works is a
regression to fix. Measure a projection that a new release of PROJ or
``cartopy`` adds into the record, and put an operation that is not a projection
in ``NOT_PROJECTIONS``. A method newer than the PROJ that ``pyproj``'s wheels
bundle also goes in ``SINCE``, with the version of PROJ it arrived in.

**Declaring an exception:** None. ``PARAMETERS`` gives a method the parameters
PROJ needs to build it, which is no exception to the rule.

**More:** crs spec §6.


.. _gv-developer-checks-readme-examples:
.. _tippy-gv-developer-checks-readme-examples:

README Examples
---------------

**The rule:** Every ``python`` block in :bash:`README.md` runs as a script of
its own, without raising or warning.

**Why:** The README is the project's front page on GitHub and its long
description on PyPI, so its examples are the first ``geovista`` code most users
copy. Nothing else runs them, and one imported a sample that did not exist
until :issue:`782` reported it. The globe roadmap changes the public API over
several rows, and each row updates the README in the same pull request.

**What enforces it:** :bash:`tests/test_readme_examples.py`, in every run of the
unit tests. Each block is a test of its own, run off screen in a fresh
namespace, with the pantry's data from the cache. Every block renders, so each
test is marked ``image`` and runs with the image tests.

**When it fails:** The test's id names the block by its number and the heading
above it, and the traceback names the line of :bash:`README.md` that failed.
Bring the example up to date with the API in the same pull request. A warning
fails the test too, since the unit tests treat warnings as errors.

**Declaring an exception:** None. A block that is not a complete example, such
as a command for a shell, is fenced with its own language, as the README's
``shell`` blocks are.

**More:** globe spec §9.


.. _gv-developer-checks-pixi-task-tables:
.. _tippy-gv-developer-checks-pixi-task-tables:

Pixi Task Tables
----------------

**The rule:** Every ``pixi`` task in ``pyproject.toml`` has a row in the
"Pixi Tasks" table of the packaging page, and in the table of the page for its
feature. That page is the documentation page for the ``docs`` and ``geovista``
features, and the testing page for the ``test`` feature and the default tasks.
No row names a task that no longer exists, and each row on the packaging page
sits under a feature that declares its task. Task names are local to a feature,
so when two features declare the same name, each needs its own row.

**Why:** The tables are written by hand, and nothing else ties them to the
manifest. ``check-spec-renumbering`` had no row on either page from the
citation links work until :pull:`2792` added one, and ``verification-report``
nearly shipped without one.

**What enforces it:** :bash:`tests/test_pixi_tasks.py`, which reads the manifest
and the three pages as text, in every run of the unit tests.

**When it fails:** The message names the task and the page. For a row on the
packaging page under no feature or the wrong one, it also names the features
that declare the task. Add or correct the row.
A new feature with tasks also needs an entry in ``FEATURE_PAGES``, naming the
page that documents them. A page may list a task of another feature as well, as
the testing page lists the browser tests of the documentation.

**Declaring an exception:** None.

**More:** :ref:`Pixi tasks <tippy-gv-developer-packaging-pixi-tasks>` on the packaging
page.


.. _gv-developer-checks-workflow-rules:
.. _tippy-gv-developer-checks-workflow-rules:

Workflow Rules
--------------

**The rule:** The :ref:`How We Work <tippy-gv-developer-workflow>` page numbers its
sections in order, as ``## 2. Title``, and each rule within its section, as
``### 2.4 👥 Title``, marked 👥 for everyone, 👩 for people only or 🤖 for AI
agents only. Each rule opens with its status: ``🤝 Agreed`` with the date, who
agreed it and the pull request or issue where, or ``🗄️ Retired`` with the same
for its retirement and then when and where it was agreed. The root
``AGENTS.md`` imports the page on a line of its own.

**Why:** Agents and people follow the same rules only if both can read them.
The rules lived in one agent's memory on one machine, where no other session,
contributor or tool could see them. The import puts the page in front of every
agent session, and a status on every rule says where to look for why it holds.

**What enforces it:** :bash:`tests/test_workflow_rules.py`, which reads the page
and ``AGENTS.md`` as text, in every run of the unit tests. The page's reader is
:bash:`.github/scripts/workflow_rules.py`, which the
:ref:`renumber guard <tippy-gv-developer-checks-spec-renumbering>` shares, to hold each
rule to its number from one revision to the next.

**When it fails:** The message names the line and the rule. Give a heading its
number and mark, or a rule its status. A rule numbered out of order was added
in the wrong place, or one before it was deleted or moved: a new rule goes at
the end of its section, and one that no longer holds is retired in place.

**Declaring an exception:** None.

**More:** workflow rules 7.1 and 7.2 on the
:ref:`How We Work <tippy-gv-developer-workflow>` page.


.. _gv-developer-checks-token-permissions:
.. _tippy-gv-developer-checks-token-permissions:

Token Permissions
-----------------

**The rule:** Every workflow in :bash:`.github/workflows` sets
``permissions: {}`` at the top level, and each job grants the permissions it
needs in its own ``permissions`` block.

**Why:** Permissions granted at the top level reach every job in the workflow,
including any added later. A workflow with no top-level block gives each job
that sets no permissions of its own the repository's default token. With
nothing granted at the top, a job has only the access it asks for. `SPEC 8`_
asks for this, and the OpenSSF Scorecard scores it under Token-Permissions.

**What enforces it:** :bash:`tests/test_ci_permissions.py`, which reads each
workflow's top level, in every run of the unit tests.

**When it fails:** The message names each workflow whose top level is anything
but ``permissions: {}``, including one that grants only read access. Set
``permissions: {}`` at its top, and move each grant to the jobs that use it,
with a comment saying why.

**Declaring an exception:** None.

**More:** `SPEC 8`_, on securing the release process, and
:ref:`OpenSSF Scorecard <tippy-gv-developer-codecraft-scorecard>`.


.. _gv-developer-checks-tooltip-references:
.. _tippy-gv-developer-checks-tooltip-references:

Tooltip References
------------------

**The rule:** Every cross-reference names the ``tippy-gv-`` label of its
target, never the bare ``gv-`` label, in the pages, the changelog fragments,
and the docstrings and gallery examples of the package.

**Why:** Every section carries both labels, on the same target, and
``tippy_skip_urls`` in :bash:`docs/src/conf.py` skips the tooltip of any link
to a bare ``gv-`` label. A reference naming one renders a link with no
tooltip, and no build warns of it. Tooltips help most on the changelog page,
where a fragment often links to the page it changed. The bare label stays as
the anchor of a URL written out in full, such as the one at the end of each
check's failure message.

**What enforces it:** :bash:`tests/docs/test_tooltip_references.py`, which
reads the links of a documentation build. A pattern over the sources would
miss a reference written in a rarer form, such as a MyST role with two
backticks or a label in upper case, and would trip on an example in a literal
block, which renders no link. Each cross-reference is held to the conditions
``sphinx-tippy`` applies: it sits in a page's article, and carries no class
the extension skips, as a card's link does. It needs a build, so it skips
without one. It runs in the :guilabel:`test docs chrome` job of
``ci-tests-docs.yml``, and locally with ``pixi run -e geovista`` once the
documentation is built.

**When it fails:** The message names the page and the ``href`` of each link
to a bare ``gv-`` label. Find the reference by its label in the page's
source, and put ``tippy-`` in front of the label. A link on the changelog page
comes from a fragment, and one on an API page from a docstring. The check also
fails when it finds no cross-reference at all, as a build it could not read.

**Declaring an exception:** None.

**More:** :ref:`Tooltips <tippy-gv-developer-documentation-cross-references-tooltips>`,
on the settings that decide which links have one.


.. _gv-developer-checks-repository-checks:
.. _tippy-gv-developer-checks-repository-checks:

Repository Checks
-----------------

**The rule:** Every check that declares ``CHECK`` has a row and a section on
this page, and every row and section belongs to a check that declares it.

**Why:** This page is only useful while it is complete and true. A check added
without a section would fail with a link to nothing, and a check removed would
leave a section describing a rule nobody enforces.

**What enforces it:** :bash:`tests/test_repository_checks.py`, which reads every
``CHECK`` under :bash:`tests` and :bash:`.github/scripts`, and this page, as
text, in every run of the unit tests.

**When it fails:** Add a row and a section for a new check, or remove those of a
check that has gone. A section carries both of its labels,
``gv-developer-checks-<name>`` and ``tippy-gv-developer-checks-<name>``. The
gate also fails when a ``CHECK`` is not a literal string assigned at the top of
its module, since it reads the source rather than running it; when a name is not lower-case words joined by
hyphens, since it becomes the stem of the labels; and when two modules declare
the same name, since one module enforces one check.

**Declaring an exception:** None.

**More:** checks spec §3.4.


.. _gv-developer-checks-changelog-fragment:
.. _tippy-gv-developer-checks-changelog-fragment:

Changelog Fragment
------------------

**The rule:** Every pull request adds a ``towncrier`` news fragment, named
``<PR>.<type>.rst`` for its own number and a configured type, that carries a
``:user:`` attribution.

**Why:** The changelog of each release is built from the fragments, so a change
without one is missing from the release notes.

**What enforces it:** :bash:`.github/scripts/changelog.py`, which
``ci-changelog.yml`` runs on every pull request.

**When it fails:** Add the fragment the message asks for, or correct its name or
type.

**Declaring an exception:** A maintainer adds the ``skip-changelog`` label to a
pull request that needs no entry. Bots and automated services get it
automatically.

**More:** The quality assurance section of the :ref:`changelog guidelines <tippy-gv-developer-towncrier>`.


.. _gv-developer-checks-spec-statuses:
.. _tippy-gv-developer-checks-spec-statuses:

Specification Statuses
----------------------

**The rule:** Every status in a specification that cites work cites work that
exists and did what the status says: a ``landed`` row cites merged pull
requests on its date, and a **Resolved** item cites real work. In a ledger, every
pull request a decision cites has merged, a verified or retired row is dated by
its pull request's merge, and a signed-off row's reviewer added the
``signed-off`` label to the pull request it cites, which still carries it. An
open item's issue exists, carries the ``spec: open item`` label, and every pull
request it cites (found, moved or settled) has merged, or is the pull request
being checked.

**Why:** A status is how a reader learns what has happened, and one citing the
wrong pull request, or one that never merged, misleads them. An open item left
to drift after its issue closes is a gap nobody is tracking any more.

**What enforces it:** :bash:`.github/scripts/check_status_references.py`, which
``ci-spec-status.yml`` runs on every pull request that changes a specification,
again when a label is added or removed, and each night, when it also reports a
status the work has moved past. Its ``status references`` job reports on every
pull request, so that it can be a required check.

**When it fails:** Correct the status, or the work it cites. For a ledger:

- *has not merged*, on a decision or a row: cite the pull request that merged the
  decision or its evidence.
- *verified on …, but … merged on …* or *retired on …, but … merged on …*: date the
  row by the day its pull request merged.
- *carries no signed-off label*: the reviewer the row names adds ``signed-off`` to
  the pull request the row cites. An agent never does. Adding the label to a pull
  request that has already merged re-runs that pull request's check, not the
  current one's, so re-run ``status references`` on the current pull request.
- *the signed-off label on … was added by …, not …*: the reviewer the row names
  adds it themselves, or the row names whoever did sign it off.
- *signed off on …, but the label was added on …*: date the row by the day the
  label was added.

For an open item:

- *is not a pull request*, *does not exist*, *is an issue* or *is a pull
  request*: cite the kind of work each part asks for, a pull request for 🔎, ⬅️
  and a terminal state, and an issue for 🎫.
- *has not merged*: cite a pull request that has merged, or wait, since the
  pull request being checked may still be open.
- *moved on …, but … merged on …*: date the ⬅️ by the day its pull request
  merged.
- *is still open* or *closed without merging*: a settled item's pull request
  must have merged; an issue it cites instead may still be open.
- *… is not a date*: date it with a date a calendar holds.
- ``{issue}`N` carries no spec: open item label``: add the label to the issue
  the item cites. An agent may.
- ``❓ Open, but {issue}`N` has closed`` or
  ``⏭️ Deferred, but {issue}`N` has closed`` (nightly ``drift``): settle or move
  the item, since its issue has closed.
- ``{issue}`N` carries the spec: open item label, and no item cites it``
  (nightly ``drift``): write the gap into a specification as an open item
  citing the issue, or remove the label if it tracks something else. An issue
  that an open pull request names is passed over, as the one writing its item
  does until it merges, so name the issue in the description of the pull request
  that raises it.

Run the check before pushing, with the number of your pull request:

.. code:: console

   $ pixi run -e test check-spec-status 1234

**Declaring an exception:** None.

**More:** :ref:`Statuses <tippy-gv-developer-specs-statuses>`,
:ref:`Open Items <tippy-gv-developer-specs-items>`.


.. _gv-developer-checks-spec-renumbering:
.. _tippy-gv-developer-checks-spec-renumbering:

Specification Renumbering
-------------------------

**The rule:** A pull request that moves or removes a section of a specification
also updates every citation of it, and never renumbers a numbered item or a
roadmap row.

**Why:** A citation is a section number. Insert a section, and every section
after it takes a new number, so a citation written against the old one still
resolves, to whatever that number names now, and every other check passes. Items
and rows are cited by number too, as ``§8 item 9`` and ``row 5 of §10`` are, so
they are only ever appended. So are the rules of the
:ref:`How We Work <tippy-gv-developer-workflow>` page, cited as ``workflow rule 2.4``:
each rule on the base branch keeps its number, its agreement and a title like
the one it had, and a retired rule stays retired.

**What enforces it:** :bash:`.github/scripts/check_renumbering.py`, which
``ci-citations.yml`` runs on every pull request. It pairs each section of a
changed specification with its counterpart on the base branch, by title, then by
its text, so a renamed section is still found, and reports each line the pull
request did not touch that cites a section which moved or went. It also follows
each line the pull request changed from where it was written on the branch, which
finds a citation older than a renumber merged since. Each night it audits every
citation in the repository the same way, as a backstop, and opens an issue.

**When it fails:** Each line names a citation, what it was written against, and
what became of that section. Rewrite the citations of moved sections in place,
then review the diff:

.. code:: console

   $ pixi run -e test check-spec-renumbering fix

A citation of a removed section is left for you to point elsewhere or delete. A
section renamed and rewritten in the same pull request cannot be recognised, and
reads as removed: if it is the same section, check each citation of it, and the
line you touch passes. An
item or row that moved goes back to its number, and the new one is appended; one
that stopped applying is marked so in place, and a row that splits takes letter
suffixes, as ``6a`` and ``6b``.

An item with no bold title, such as a step of a procedure, is frozen only once
something cites it, and is paired by its text rather than its title. So a cited
step that is deleted, or reworded too far to recognise, reads
``was removed, or reworded past recognition``: restore it under its number,
keeping enough of its wording to be recognised, or mark it in place as no longer
applying.

**Declaring an exception:** None.

**More:** citation spec §4.5.
