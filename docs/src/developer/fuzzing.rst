.. include:: ../common.txt

.. _gv-developer-fuzzing:
.. _tippy-gv-developer-fuzzing:

:fa:`dice` Property Tests and Fuzzing
=====================================

.. readingtime::

:fa:`file-code` **Reference:**

- :bash:`tests/properties` :fa:`folder`
- :doc:`specs/2026-12-12-fuzzing-design`

The unit tests check the inputs someone thought to write down. The property tests
check what ``geovista`` does with any input it may be given, and run with the unit
tests on every pull request.


.. _gv-developer-fuzzing-what:
.. _tippy-gv-developer-fuzzing-what:

:fa:`circle-info` What They Are
-------------------------------

A property test states what must hold for every input, and a tool generates the
inputs. When one fails, the tool shrinks it to the smallest input that still fails,
which is usually the one worth reading. The idea began with QuickCheck, for Haskell,
which :cite:t:`claessen-2000` describe. ``geovista`` uses `Hypothesis`_, whose
design :cite:t:`maciver-2019` set out. As :cite:t:`maciver-2020` explain, Hypothesis
shrinks the choices that made an input rather than the input itself, so that each
smaller input is still one its strategy could have drawn.

A fuzzer runs a program on large numbers of machine-made inputs and watches for a
crash. :cite:t:`miller-1990` started the practice when they fed random characters to
UNIX utilities and crashed a quarter to a third of them. A coverage-guided fuzzer,
such as `libFuzzer`_ or `Atheris`_ for Python, keeps each input that reaches code no
earlier input reached, and mutates it further. :cite:t:`manes-2021` survey the field,
and :cite:t:`zeller-2024` teach it with code that runs.

A fuzzer on its own reports only a crash. A property also says what the answer must
be, so it catches a wrong answer that raises nothing. ``geovista`` joins the two, as
Atheris drives its property tests.


.. _gv-developer-fuzzing-why:
.. _tippy-gv-developer-fuzzing-why:

:fa:`magnifying-glass` Why geovista Uses Them
---------------------------------------------

Two inputs nobody wrote down, both reaching public functions, turned up in December
2026.

- A point count below its minimum failed inside ``pyproj``, with an error that named
  no argument (:issue:`3081`). The smallest, ``BBox(xs, ys, c=1).mesh``, raised
  ``GeodError: inv_intermediate: npts and del_s are mutually exclusive``.
  :pull:`3083` refuses such a count with a ``ValueError`` that names it. An Atheris
  spike for :issue:`3079` found this within minutes.
- A latitude beyond ±90° raises nothing, and the answer is wrong (:issue:`3082`).
  ``Transform.from_points([0, 0], [80, 100])`` puts both points at latitude 80, the
  second on the opposite meridian. The fuzzer could not have found this, as it
  watched only for exceptions. A property can, by stating that such a latitude is
  refused, which row 3 of fuzz spec §9 adds (fuzz spec §8 item 1).

Writing the properties found two more, both fixed in :pull:`3087`.
``geodesic.npoints_by_idx`` let an ``IndexError`` escape for an index it could not
read (:issue:`3086`). ``Transform.from_unstructured`` accepted a connectivity index
past its points, so the mesh read memory beyond them, and a large one crashed the
interpreter (:issue:`3088`).

:issue:`3079` asks for the Fuzzing check of `OpenSSF Scorecard`_, which scores
``geovista`` 0 of 10. The check looks for a fuzzer, such as Atheris, and does not
see Hypothesis in Python, so the property tests alone leave it at 0. The issue also
asks that what is added be worth having on its own merits.


.. _gv-developer-fuzzing-pyvista:
.. _tippy-gv-developer-fuzzing-pyvista:

:fa:`users` Following pyvista
-----------------------------

``geovista`` follows ``pyvista``'s tooling where it can (workflow rule 1.5), so it
writes its properties with Hypothesis too. ``pyvista`` lists ``hypothesis`` among its
test dependencies and uses it across `its tests`_, for its filters, geometric objects,
readers and themes among others. It runs no fuzzer.


.. _gv-developer-fuzzing-running:
.. _tippy-gv-developer-fuzzing-running:

:fa:`gears` How They Run
------------------------

The property tests run with the unit tests on every pull request, under Hypothesis's
``ci`` profile, and are required as the unit tests are.

Atheris fuzzes the same tests. :bash:`fuzz/harness.py` fuzzes each property in a
process of its own, with ``geovista`` instrumented so that Atheris steers by the code of
``geovista`` each input reaches (fuzz spec §2 decision 2). The `ci-fuzz.yml`_ workflow
runs the harness:

- each week, for 120 seconds on each property from a random seed, fuzzing one property
  on each core;
- on every pull request, for 2,000 inputs on each property from seed 1, so the result is
  the same on every run, and a change that breaks the harness fails on its own pull
  request (fuzz spec §2 decision 5).

Its check is reported and never required, as with the benchmarks
(fuzz spec §2 decision 7). When an input fails a property, the harness replays it
through ``pytest``, which shrinks it and prints the smallest example. A failed run
writes each example to its job summary, and uploads the failing inputs and the example
database as its ``fuzz`` artifact. A weekly run that fails also opens a :fab:`github`
Issue titled ``chore: fuzz failure``, or comments on the one already open
(fuzz spec §2 decision 6).

The ``fuzz`` environment installs ``atheris`` from PyPI, for ``linux-64`` alone, and has
two tasks:

.. table:: Pixi Tasks
   :align: center
   :widths: 1 3

   +--------------------------+--------------------------------------------------------------------------------------+
   | Pixi Task                | Description                                                                          |
   +==========================+======================================================================================+
   | :guilabel:`fuzz`         | Fuzz every property under Atheris for 120 seconds each, from a random seed. The      |
   |                          | failing inputs and a log of each property go under :bash:`.fuzz`, and the smallest   |
   |                          | example of each failure in :bash:`.fuzz/report.md`. Give ``--runs`` to fuzz each     |
   |                          | property for that many inputs from seed 1, as a pull request does, ``--seconds`` to  |
   |                          | fuzz for another time, ``--jobs`` to set how many are fuzzed at once, or node ids to |
   |                          | fuzz only those e.g.,                                                                |
   |                          |                                                                                      |
   |                          | .. code:: console                                                                    |
   |                          |                                                                                      |
   |                          |    $ pixi run --frozen -e fuzz fuzz --runs 2000                                      |
   |                          |                                                                                      |
   +--------------------------+--------------------------------------------------------------------------------------+
   | :guilabel:`fuzz-replay`  | Replay an input that failed the fuzzer through ``pytest``, which prints its smallest |
   |                          | example e.g.,                                                                        |
   |                          |                                                                                      |
   |                          | .. code:: console                                                                    |
   |                          |                                                                                      |
   |                          |    $ pixi run --frozen -e fuzz fuzz-replay \                                         |
   |                          |        .fuzz/test_geodesic/test_npoints_valid_input/crash-<hash>                     |
   |                          |                                                                                      |
   +--------------------------+--------------------------------------------------------------------------------------+


.. _gv-developer-fuzzing-writing:
.. _tippy-gv-developer-fuzzing-writing:

:fa:`pencil` Writing a Property
-------------------------------

The properties live in :bash:`tests/properties`, one ``test_<module>.py`` for each
module of ``geovista`` they cover. Each target, such as ``geodesic.npoints``, has
two (fuzz spec §2 decision 1):

- ``test_<target>_any_input``: given any input, the call returns or refuses it with
  ``ValueError`` or ``TypeError``. Any other exception fails, as does any warning
  that is not one of ``geovista``'s own.
- ``test_<target>_valid_input``: given a valid input, the call returns, and its
  result meets a condition, such as having no NaN point.

They draw from the strategies of :bash:`tests/properties/strategies.py`:

.. table:: Strategies
   :align: center
   :widths: 1 3

   +-------------------+---------------------------------------------------------------+
   | Strategy          | Draws                                                         |
   +===================+===============================================================+
   | ``coordinates()`` | any float, mixed with ±inf, NaN, ±90, ±180 and 0              |
   +-------------------+---------------------------------------------------------------+
   | ``longitudes()``  | finite floats within ±360, mixed with ±180 and 0              |
   +-------------------+---------------------------------------------------------------+
   | ``latitudes()``   | finite floats within ±90, mixed with ±90 and 0                |
   +-------------------+---------------------------------------------------------------+
   | ``positions()``   | as many valid longitudes as latitudes                         |
   +-------------------+---------------------------------------------------------------+
   | ``counts()``      | integers from a minimum, -2 unless given, to ``GEODESIC_NPTS``|
   +-------------------+---------------------------------------------------------------+

The special values come first, so that a failure shrinks towards one of them. An
any-input property draws from the target's valid inputs as well as from any coordinates,
since most arbitrary inputs are refused before they reach the code worth testing. The
helpers of :bash:`tests/properties/checks.py` hold the two properties to their rules:
``returns_or_refuses`` for any input, and ``returns``, ``no_nan`` and ``recovered``
for a valid one.

This is the valid-input property of ``geodesic.npoints``:

.. literalinclude:: ../../../tests/properties/test_geodesic.py
   :language: python
   :pyobject: test_npoints_valid_input

It draws the two ends of a geodesic from valid longitudes and latitudes, whether to
include each end, and then a number of points no smaller than those ends require.
``returns`` fails the test on any exception or warning, and the asserts state the
result: the number of points asked for, no NaN, and each latitude within ±90°.

A property takes no ``pytest`` fixture, and sets no ``@settings`` of its own, so the
profile decides how it runs. A new target needs both properties and an entry in
``TARGETS`` of :bash:`tests/properties/test_suite.py`, which checks that each target
has both.


.. _gv-developer-fuzzing-reproducing:
.. _tippy-gv-developer-fuzzing-reproducing:

:fa:`retweet` Reproducing a Failure
-----------------------------------

On GitHub Actions, Hypothesis runs under its ``ci`` profile, which draws the same
examples on every run, as they depend only on the test. The same profile, given
locally, draws them again:

.. code:: console

   $ pixi run --frozen -e geovista pytest --hypothesis-profile=ci tests/properties/test_geodesic.py

A failure under ``ci`` also prints a blob, such as:

.. code:: text

   You can reproduce this test case by temporarily adding
   @reproduce_failure('6.173.2', b'AEEAQQBBAA==') as a decorator on your test function

Adding that decorator to the failing test replays the one example, under the same
version of Hypothesis. Remove it once the failure is fixed.

Locally, the default profile keeps each failing example in :bash:`.hypothesis` and
tries it first on the next run, so a fix is checked against the example that found
the failure. The ``replay`` profile keeps its examples in a database of its own,
:bash:`.hypothesis/replay`, apart from those of local runs. It is registered by
:bash:`tests/properties/conftest.py`, which ``pytest`` imports only while collecting
that directory, so give the directory on the command line:

.. code:: console

   $ pixi run --frozen -e geovista pytest --hypothesis-profile=replay tests/properties

Without it, ``pytest`` stops with "Profile 'replay' is not registered".

A failure under Atheris, weekly or on a pull request, is replayed from the run's
``fuzz`` artifact. An input is a string of bytes, which the run's strategies and
version of Hypothesis turn into an example, so check out the run's commit first: a
change since then may turn it into a different example that passes. Then download the
artifact at the root of the repository, so that its inputs land in :bash:`.fuzz`, and
give an input's path to ``fuzz-replay``:

.. code:: console

   $ git checkout $(gh run view <run id> --json headSha --jq .headSha)
   $ gh run download <run id> --name fuzz
   $ pixi run --frozen -e fuzz fuzz-replay .fuzz/<module>/<test>/crash-<hash>

The replay prints the smallest example, as the job summary did, and keeps it in
:bash:`.hypothesis/replay`, where the ``replay`` profile tries it first while you fix
the failure.


.. _gv-developer-fuzzing-references:
.. _tippy-gv-developer-fuzzing-references:

:fa:`quote-left` References
---------------------------

.. comment

   ⚠️ the works this page cites, kept out of the community publications list
   on the "About" page by the "internal" keyword in "docs/src/refs.bib"


.. bibliography::
   :filter: docname in docnames


.. comment

   🔗 URL resources in alphabetical order:


.. _Atheris: https://github.com/google/atheris
.. _ci-fuzz.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-fuzz.yml
.. _Hypothesis: https://hypothesis.readthedocs.io/
.. _OpenSSF Scorecard: https://github.com/ossf/scorecard/blob/main/docs/checks.md#fuzzing
.. _its tests: https://github.com/pyvista/pyvista/tree/main/tests
.. _libFuzzer: https://llvm.org/docs/LibFuzzer.html
