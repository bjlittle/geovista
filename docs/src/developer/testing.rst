.. include:: ../common.txt

.. _gv-developer-testing:
.. _tippy-gv-developer-testing:

:fa:`flask-vial` Testing
========================

.. readingtime::

.. |codecov| image:: https://codecov.io/gh/bjlittle/geovista/branch/main/graph/badge.svg?token=RVVXGP1SD3
   :target: https://codecov.io/gh/bjlittle/geovista

|codecov|

Here we provide some high-level guidelines for contributors on how-to test
``geovista`` with `pytest`_, along with a summary of the automated quality assurance
infrastructure.

.. note::
   :class: dropdown, toggle-shown

   The unit tests are not bundled within the ``geovista`` package distributed
   on ``conda-forge`` or ``PyPI``.


.. _gv-developer-testing-continuous-integration:
.. _tippy-gv-developer-testing-continuous-integration:

:fab:`github` Continuous Integration
------------------------------------

.. |ci-test| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-tests.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-tests.yml
.. |ci-docs| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-tests-docs.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-tests-docs.yml
.. |ci-lock| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-tests-lock.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-tests-lock.yml
.. |ci-pypi| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-tests-pypi.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-tests-pypi.yml
.. |ci-floors| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-floors.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-floors.yml
.. |ci-fuzz| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-fuzz.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-fuzz.yml
.. |ci-spec| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-spec-status.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-spec-status.yml

:fa:`file-code` **Reference:**

- :bash:`.github/workflows` :fa:`folder`
- :bash:`pyproject.toml`
- :bash:`requirements` :fa:`folder`
- :bash:`tests` :fa:`folder`

.. note::
   :class: dropdown, toggle-shown

   We follow *Scientific Python Ecosystem Coordination* (`SPEC`_)
   recommendation for *Minimum Supported Dependencies* (`SPEC 0`_), and
   typically support the latest **2-3** distributions of ``python``.


The following testing workflows are available:

.. table:: Testing Workflows
   :widths: 1 3
   :align: center

   +-------------+---------------------------------------------------------------------------------------------------------------+
   | Workflow    | Description                                                                                                   |
   +=============+===============================================================================================================+
   | |ci-test|   | The `ci-tests.yml`_ :fab:`github` Action executes both the :ref:`tippy-gv-developer-testing-image-tests`      |
   |             | and :ref:`tippy-gv-developer-testing-unit-tests` for each `SPEC 0`_ supported distribution of ``python``.     |
   |             |                                                                                                               |
   |             | A `codecov`_ report is generated only for the **latest** supported distribution of ``python``.                |
   |             |                                                                                                               |
   |             | The ``tests floors`` job runs the same tests, without the image tests, in the locked                          |
   |             | :guilabel:`floors` environment, which solves each direct dependency at its floor on the                       |
   |             | **oldest** supported distribution of ``python`` (floors spec §4.1). Its check is required                     |
   |             | on ``main``, so the pull request that breaks a floor is the one that raises it                                |
   |             | (floors spec §2 decision 11). To run it locally:                                                              |
   |             |                                                                                                               |
   |             | .. code:: console                                                                                             |
   |             |                                                                                                               |
   |             |    $ pixi run --frozen -e floors tests-unit "not image"                                                       |
   |             |                                                                                                               |
   |             | When it fails on a bot's pull request, raise the floor where the fix can merge: on the                        |
   |             | branch of a dependabot pull request, as for a ceiling, and in a pull request merged                           |
   |             | ahead of the weekly lock pull request, whose branch `ci-locks.yml`_ rewrites each week.                       |
   |             |                                                                                                               |
   |             | Also see the testing :ref:`tippy-gv-developer-testing-pixi-workflow` :guilabel:`tests-unit` task.             |
   |             |                                                                                                               |
   |             | .. note::                                                                                                     |
   |             |    :class: dropdown                                                                                           |
   |             |                                                                                                               |
   |             |    Failed :ref:`tippy-gv-developer-testing-image-tests` are captured via the ``pytest-pyvista`` plugin option |
   |             |    ``--failed_image_dir`` (see :ref:`tippy-gv-developer-testing-image-tests-generation`), and uploaded and    |
   |             |    archived as a :fab:`github` `Workflow Artifact`_ for the CI job. The failed unit test images may then be   |
   |             |    downloaded for analysis and investigation.                                                                 |
   +-------------+---------------------------------------------------------------------------------------------------------------+
   | |ci-docs|   | The `ci-tests-docs.yml`_ :fab:`github` Action executes both the documentation image tests and the             |
   |             | :ref:`tippy-gv-developer-testing-browser-tests` for the **latest** `SPEC 0`_ supported distribution of        |
   |             | ``python``.                                                                                                   |
   |             |                                                                                                               |
   |             | Also see the documentation :ref:`tippy-gv-developer-documentation-pixi-workflow` :guilabel:`tests-docs`       |
   |             | task, and the testing :ref:`tippy-gv-developer-testing-pixi-workflow` :guilabel:`tests-docs-browser` task.    |
   |             |                                                                                                               |
   |             | .. note::                                                                                                     |
   |             |    :class: dropdown                                                                                           |
   |             |                                                                                                               |
   |             |    The :ref:`tippy-gv-developer-testing-browser-tests` require a built documentation site, so this job        |
   |             |    builds the :guilabel:`html-gallery` target: the cheapest build that renders the gallery, and therefore     |
   |             |    the only one carrying the carousel that the browser tests cover. It is run with the ``--browser-strict``   |
   |             |    option, so that a prerequisite which this job deliberately provides, but which quietly goes missing,       |
   |             |    fails rather than skips, which would leave the job green over lost coverage.                               |
   |             |                                                                                                               |
   |             |    When this job fails, it uploads the output of ``Xvfb`` as a :fab:`github` `Workflow Artifact`_.            |
   |             |    :bash:`xvfb-run` discards that output unless given ``-e``, so the job keeps it, and runs ``Xvfb`` with     |
   |             |    ``-audit 2`` to log each client that connects to or disconnects from the display.                          |
   +-------------+---------------------------------------------------------------------------------------------------------------+
   | |ci-lock|   | The `ci-tests-lock.yml`_ ``cron`` based :fab:`github` Action regularly schedules the execution of both the    |
   |             | :ref:`tippy-gv-developer-testing-image-tests` and :ref:`tippy-gv-developer-testing-unit-tests` for the        |
   |             | **latest** `SPEC 0`_ supported distribution of ``python``.                                                    |
   |             |                                                                                                               |
   |             | Prior to running the tests ``pixi`` performs an **ephemeral** refresh of the :bash:`pixi.lock` file based on  |
   |             | the :bash:`pyproject.toml` manifest and the **latest** package versions available from the ``conda`` and      |
   |             | ``PyPI`` ecosystems.                                                                                          |
   |             |                                                                                                               |
   |             | The purpose of this :fab:`github` Action is to preemptively test against the **latest** resolved ``python``   |
   |             | variant of the :guilabel:`geovista-py3xx` environment to uncover and highlight any issues prior to            |
   |             | refreshing the :bash:`pixi.lock` file with the scheduled `ci-locks.yml`_ :fab:`github` Action. See the        |
   |             | packaging :ref:`tippy-gv-developer-packaging-continuous-integration` section for further details.             |
   |             |                                                                                                               |
   |             | Any subsequent test failures will result in a bespoke :fab:`github` Issue being raised for contributors to    |
   |             | investigate referencing the :fab:`github` Action ``run-id`` of the failed job.                                |
   +-------------+---------------------------------------------------------------------------------------------------------------+
   | |ci-pypi|   | The `ci-tests-pypi.yml`_ ``cron`` based :fab:`github` Action regularly schedules the execution of both the    |
   |             | :ref:`tippy-gv-developer-testing-image-tests` and :ref:`tippy-gv-developer-testing-unit-tests` for the        |
   |             | **latest** `SPEC 0`_ supported distribution of ``python``.                                                    |
   |             |                                                                                                               |
   |             | Prior to running the tests ``pip`` installs the **latest** package dependencies from the ``PyPI`` ecosystem.  |
   |             | See the packaging :ref:`tippy-gv-developer-packaging-python-package-index` section for further details.       |
   |             |                                                                                                               |
   |             | The purpose of this :fab:`github` Action is to preemptively test against the **latest** resolved ``PyPI``     |
   |             | environment to uncover and highlight any issues prior to the scheduled :fab:`github` `dependabot.yml`_        |
   |             | orchestrated refresh of our ``PyPI`` package dependencies.                                                    |
   |             |                                                                                                               |
   |             | Any subsequent test failures will result in a bespoke :fab:`github` Issue being raised for contributors to    |
   |             | investigate referencing the :fab:`github` Action ``run-id`` of the failed job.                                |
   |             |                                                                                                               |
   |             | .. attention::                                                                                                |
   |             |    :class: dropdown                                                                                           |
   |             |                                                                                                               |
   |             |    `pyvista`_ performs a :fab:`github` ``pull-request`` integration test against the ``main`` branch of       |
   |             |    ``geovista`` using the ``PyPI`` ecosystem. This :fab:`github` Action provides a critical early warning     |
   |             |    of potential upstream issues that should be resolved as a priority.                                        |
   |             |                                                                                                               |
   +-------------+---------------------------------------------------------------------------------------------------------------+
   | |ci-floors| | The `ci-floors.yml`_ ``cron`` based :fab:`github` Action tests the ``pip`` floors each week. Its              |
   |             | ``floors pypi`` job installs ``.[test,exam]`` with ``uv`` under ``--resolution lowest-direct``, so that       |
   |             | each direct dependency is at its floor, on the **oldest** `SPEC 0`_ supported distribution of                 |
   |             | ``python``. It then runs the tests without the image tests (floors spec §4.3), and writes the versions        |
   |             | it installed to the job summary.                                                                              |
   |             |                                                                                                               |
   |             | The workflow also builds the documentation at its floors each week, as                                        |
   |             | :ref:`the documentation guide <tippy-gv-developer-documentation-continuous-integration>` describes.           |
   |             |                                                                                                               |
   |             | The ``pip`` side cannot be locked as the :guilabel:`floors` environment is, so a release on ``PyPI`` can      |
   |             | break a ``pip`` floor between runs. A failing scheduled run opens a :fab:`github` Issue titled                |
   |             | ``chore: pypi floors failure``, or comments on the open one. The likely cause is a ``pip`` floor that no      |
   |             | longer installs from ``PyPI``, or no longer passes the tests there, which fails the ``uv install`` or         |
   |             | ``tests floors pypi`` step. A failure at any other step more likely comes from the runner or the network, so  |
   |             | run the job again first. Raise the floor that fails on both sides, in its :bash:`requirements/pypi-*.txt`     |
   |             | file and its ``pixi`` table, in one commit, then run ``pixi lock`` (floors spec §4.2).                        |
   |             |                                                                                                               |
   |             | To run it by hand:                                                                                            |
   |             |                                                                                                               |
   |             | .. code:: console                                                                                             |
   |             |                                                                                                               |
   |             |    $ gh workflow run ci-floors.yml                                                                            |
   +-------------+---------------------------------------------------------------------------------------------------------------+
   | |ci-fuzz|   | The `ci-fuzz.yml`_ :fab:`github` Action fuzzes the property tests under Atheris each week and on every        |
   |             | ``pull-request``, as :ref:`tippy-gv-developer-fuzzing-running` describes. Its check is reported, never        |
   |             | required. A failing weekly run opens a :fab:`github` Issue titled ``chore: fuzz failure`` with the smallest   |
   |             | example of each failure, or comments on the open one.                                                         |
   |             |                                                                                                               |
   |             | To run it by hand:                                                                                            |
   |             |                                                                                                               |
   |             | .. code:: console                                                                                             |
   |             |                                                                                                               |
   |             |    $ gh workflow run ci-fuzz.yml                                                                              |
   +-------------+---------------------------------------------------------------------------------------------------------------+
   | |ci-spec|   | The `ci-spec-status.yml`_ :fab:`github` Action checks the work that each design specification status cites,   |
   |             | by asking :fab:`github` about each pull request and issue it references. See :ref:`tippy-gv-developer-specs`. |
   |             |                                                                                                               |
   |             | On a ``pull-request`` that changes a specification, it checks that a ``landed`` roadmap row cites merged      |
   |             | pull requests on its date, and that a **Resolved** or **Abandoned** item cites real work. A status may cite   |
   |             | the ``pull-request`` itself while it is still open.                                                           |
   |             |                                                                                                               |
   |             | Each night it also reports a status the work has moved past, such as an ``in progress`` row whose pull        |
   |             | request has merged. A finding raises a bespoke :fab:`github` Issue for contributors to investigate.           |
   |             |                                                                                                               |
   |             | On every ``pull-request`` it also writes the verification report of the specifications it changes to its      |
   |             | job summary, each with its diagram, as a view that never fails the ``pull-request``.                          |
   |             |                                                                                                               |
   |             | Also see the testing :ref:`tippy-gv-developer-testing-pixi-workflow` :guilabel:`check-spec-status` task.      |
   +-------------+---------------------------------------------------------------------------------------------------------------+


.. _gv-developer-testing-image-tests:
.. _tippy-gv-developer-testing-image-tests:

:fa:`images` Image Tests
------------------------

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`
- :bash:`src/geovista/examples` :fa:`folder`
- :bash:`tests/plotting` :fa:`folder`

This section outlines how to create and run our image tests, and also
highlights the key infrastructure that underpins it.


.. _gv-developer-testing-image-tests-markers:
.. _tippy-gv-developer-testing-image-tests-markers:

Markers
~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`

The following ``pytest`` markers are configured for image unit tests:

.. table:: Image Unit Test Markers
   :align: center
   :widths: 1 4

   +---------------------+-------------------------------------------------------------+
   | Marker              | Description                                                 |
   +=====================+=============================================================+
   | :guilabel:`image`   | Generic marker to be used on **all** image unit tests.      |
   +---------------------+-------------------------------------------------------------+
   | :guilabel:`example` | Specific marker only to be used on :ref:`tippy-gv-examples` |
   |                     | gallery unit tests.                                         |
   +---------------------+-------------------------------------------------------------+

.. seealso::
   :class: dropdown, toggle-shown

   For further details see the ``markers`` array entry in the :toml:`[tool.pytest.ini_options]`
   table of the :bash:`pyproject.toml` manifest.

The following marker expressions can be used for finer-grained control of unit test
selection for execution:

.. table:: Marker Expressions
   :align: center
   :widths: 3 4

   +-------------------------------------------+--------------------------------------------------------+
   | Marker Expression                         | Description                                            |
   +-------------------------------------------+--------------------------------------------------------+
   | :bash:`pytest -m image`                   | Execute all image unit tests.                          |
   +-------------------------------------------+--------------------------------------------------------+
   | :bash:`pytest -m "not image"`             | Execute all unit tests except the image unit tests.    |
   +-------------------------------------------+--------------------------------------------------------+
   | :bash:`pytest -m example`                 | Execute only the gallery unit tests.                   |
   +-------------------------------------------+--------------------------------------------------------+
   | :bash:`pytest -m "not example"`           | Execute all unit tests except the gallery unit tests.  |
   +-------------------------------------------+--------------------------------------------------------+
   | :bash:`pytest -m "image and not example"` | Execute all image unit tests that are not gallery unit |
   |                                           | tests.                                                 |
   +-------------------------------------------+--------------------------------------------------------+

.. seealso::
   :class: dropdown, toggle-shown

   Refer to the :ref:`tippy-gv-developer-testing-pixi-workflow` :guilabel:`tests-unit` task.

.. attention::
   :class: dropdown

   ``pytest`` must be executed from within the :bash:`geovista` root directory.

.. important::
   :class: dropdown, toggle-shown

   Mark every unit test that draws with ``image``. That includes any test that
   calls ``show``, ``screenshot``, ``render``, ``plot`` or an ``export_*``
   method, directly or through a helper or fixture. Rendering needs a display
   or a GPU, and crashes without one, so ``pytest -m "not image"`` is only safe
   on such a machine if the marker is never missing. Every test marked
   ``example`` must also be marked ``image``.

   The :bash:`tests/test_image_marker.py` unit test reads the source of every
   test module and fails on a test that breaks either rule.


.. _gv-developer-testing-image-tests-fixtures:
.. _tippy-gv-developer-testing-image-tests-fixtures:

Fixtures
~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`tests/conftest.py`

All image unit tests require to use the following ``pytest`` `fixtures`_:

.. table:: Image Unit Test Fixtures
   :align: center
   :widths: 1 4

   +------------------------+---------------------------------------------------------------------+
   | Fixture                | Description                                                         |
   +------------------------+---------------------------------------------------------------------+
   | ``plot_nodeid``        | This fixture generates the unique dotted ``nodeid`` to identify     |
   |                        | the unit test relative to the :bash:`tests` root directory e.g.,    |
   |                        | ``geodesic.test_BBox.test_outline`` is the ``nodeid`` of the        |
   |                        | :python:`test_outline` unit test defined within the                 |
   |                        | :bash:`test_BBox.py` file located within the :bash:`tests/geodesic` |
   |                        | directory.                                                          |
   |                        |                                                                     |
   |                        | The fixture also ensures that the baseline image for the unit       |
   |                        | test is available in the image cache. See                           |
   |                        | :ref:`tippy-gv-developer-testing-image-tests-caching` for           |
   |                        | further details.                                                    |
   +------------------------+---------------------------------------------------------------------+
   | ``verify_image_cache`` | The `pytest-pyvista`_ ``pytest`` plugin is used to perform the      |
   |                        | image comparison between a unit test baseline image (expected)      |
   |                        | against its `pyvista`_ rendered image (actual).                     |
   |                        |                                                                     |
   |                        | This fixture requires the unit test to call the                     |
   |                        | :meth:`~pyvista.Plotter.show` method as a hook so that it can       |
   |                        | initiate the image comparison.                                      |
   |                        |                                                                     |
   |                        | .. seealso::                                                        |
   |                        |    :class: dropdown                                                 |
   |                        |                                                                     |
   |                        |    For further details see :toml:`[tool.pytest.ini_options]` table  |
   |                        |    in the :bash:`pyproject.toml` manifest.                          |
   +------------------------+---------------------------------------------------------------------+


Template
~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`
- :bash:`tests/conftest.py`

Image unit tests should adopt the following usage pattern of
:ref:`tippy-gv-developer-testing-image-tests-markers` and
:ref:`tippy-gv-developer-testing-image-tests-fixtures` e.g.,

.. code-block:: python
   :linenos:
   :caption: Image Unit Test Template
   :emphasize-lines: 6, 7, 9, 12

   import pytest

   import geovista as gv


   @pytest.mark.image
   def test(plot_nodeid, verify_image_cache):
       """Single line doc-string."""
       verify_image_cache.test_name = plot_nodeid
       p = gv.GeoPlotter()
       ...
       p.show()

Note that:

- :bash:`line:  6` - The :python:`@pytest.mark.image` marker must always decorate
  the unit test
- :bash:`line:  7` - Both the :python:`plot_nodeid` and :python:`verify_image_cache`
  fixures are used
- :bash:`line:  9` - The :python:`verify_image_cache` fixure is configured with
  the name of the unit test baseline image
- :bash:`line: 12` - The :meth:`~pyvista.Plotter.show` method of the plotter is
  called to render the unit test scene and then invoke image comparison via the
  ``pytest-pyvista`` plugin configured by its :python:`verify_image_cache` fixture.
  Be aware that the :meth:`~pyvista.Plotter.show` method **must only be invoked once**
  within the unit test. However the test itself may be decorated with the
  :python:`@pytest.mark.parametrize` marker to execute it multiple times.



.. _gv-developer-testing-image-tests-caching:
.. _tippy-gv-developer-testing-image-tests-caching:

Caching
~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`
- :bash:`src/geovista/cache/__init__.py`
- :bash:`src/geovista/config.py`
- :bash:`src/geovista/tests/plotting/__init__.py`
- :bash:`src/geovista/tests/plotting/unit_image_cache` :fa:`folder`

The ``pytest-pyvista`` plugin performs the image comparison between a
unit test baseline image (expected) and rendered image (actual) via its
``verify_image_cache`` fixture.

Unit test baseline images are automatically fetched and cached by the `pooch`_
:data:`~geovista.cache.CACHE` manager on request by the ``plot_nodeid`` fixture.

.. seealso::
   :class: margin, dropdown, toggle-shown

   The :ref:`tippy-gv-reference-cli-download` command may be used to cache
   offline assets.

The :data:`~geovista.cache.CACHE` manager fetches assets for a specific
:data:`~geovista.cache.DATA_VERSION` release tag from the `geovista-data`_ repository
and stores them according to the :mod:`resource configuration <geovista.config>`
or the :guilabel:`GEOVISTA_CACHEDIR`
:ref:`environment variable <tippy-gv-reference-environment>`.

These cached assets are made available to the ``verify_image_cache`` fixture via
the :bash:`tests/plotting/unit_image_cache` symbolic-link, as configured
within the :toml:`[tool.pytest.ini_options]` table of the :bash:`pyproject.toml` manifest.

The :bash:`tests/plotting/unit_image_cache` symbolic-link to the :data:`~geovista.cache.CACHE`
manager image cache is automatically verified and managed by the :python:`tests.plotting` module.


.. _gv-developer-testing-image-tests-rendering:
.. _tippy-gv-developer-testing-image-tests-rendering:

Rendering
~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`
- :bash:`tests/plotting/test_examples.py`

CI renders the image tests with `llvmpipe`_, Mesa's software rasterizer, and the
baseline images match its output. The ``pixi`` environment carries the same Mesa
build. A hardware GPU, though, draws some scenes differently enough to exceed the
image tolerances, so generate and compare images with ``llvmpipe`` wherever you can.

To see which renderer VTK will use e.g.,

.. code:: console

   $ pixi run python -c "import pyvista as pv; print(pv.GPUInfo().renderer)"

If it names a hardware GPU, set the
`GALLIUM_DRIVER <https://docs.mesa3d.org/envvars.html>`__ environment variable to
select ``llvmpipe``, and run the command again to confirm it e.g.,

.. code:: console

   $ GALLIUM_DRIVER=llvmpipe pixi run python -c "import pyvista as pv; print(pv.GPUInfo().renderer)"
   llvmpipe (LLVM 23.1.3, 256 bits)

The variable only takes effect where the OpenGL driver in use is Mesa's. Where it
has no effect, rely on CI to compare images. If the command fails instead, VTK has
nothing to render with, so run under :bash:`xvfb-run -a`, as CI does.

A few gallery examples have image tolerances relaxed in CI only. These are the
``thresholds`` in :bash:`tests/plotting/test_examples.py`, applied when the
:guilabel:`CI` environment variable is ``true``. Set both variables to reproduce a
CI run e.g.,

.. code:: console

   $ CI=true GALLIUM_DRIVER=llvmpipe pixi run tests-unit "image"

The same applies to the documentation image tests of the :guilabel:`tests-docs`
task, see :ref:`tippy-gv-developer-documentation-pixi-workflow`.


.. _gv-developer-testing-image-tests-generation:
.. _tippy-gv-developer-testing-image-tests-generation:

Generation
~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`
- :bash:`src/geovista/cache/__init__.py`
- :bash:`src/geovista/cache/registry.txt`

Unit test rendered image (actual) generation is managed through the
``pytest-pyvista`` plugin.

For example, to serizalize all unit test rendered images to file within the
:bash:`test_images` directory e.g.,

.. code:: console

   $ pytest -m image --generated_image_dir test_images

To serialize both the baseline image (expected) and rendered image (actual) of
all unit test failures to file within the :bash:`test_images_failed` directory e.g.,

.. code:: console

   $ pytest -m image --failed_image_dir test_images_failed

.. attention::
   :class: dropdown

   ``pytest`` must be executed from within the :bash:`geovista` root directory.

Typically, we recommend the following:

- Use the ``--generated_image_dir`` option to capture the rendered image (actual)
  of any new or existing unit tests
- Use the ``--failed_image_dir`` option to capture and investigate any failed
  image unit tests

.. seealso::
   :class: dropdown, toggle-shown

   Refer to `pytest-pyvista`_ for further CLI and configuration options.

   Also see the :guilabel:`tests-unit` ``pixi`` :term:`task <Task>` in the
   following :ref:`tippy-gv-developer-testing-pixi-workflow` section, as a
   convenience.

To register a new baseline image for a unit test:

#. Generate the baseline image with ``llvmpipe`` (see
   :ref:`tippy-gv-developer-testing-image-tests-rendering`), using the
   ``--generated_image_dir`` option to the ``pytest-pyvista`` plugin
#. Add the new baseline image to the :bash:`assets/tests/unit` directory of the
   :fab:`github` `geovista-data`_ repository via a :fa:`code-pull-request` ``pull-request``
#. Once the :fa:`code-pull-request` ``pull-request`` has been reviewed and merged,
   a new ``geovista-data`` release will be tagged automatically
#. Update the :guilabel:`DATA_VERSION` within :bash:`geovista.cache` to the new
   ``geovista-data`` release version
#. Finally, update the :bash:`registry.txt` with the unit test baseline image
   name (relative to the :bash:`assets` directory) along with the hexadecimal
   ``SHA256SUM`` of the baseline image file contents

The `pooch`_ :data:`~geovista.cache.CACHE` manager will automatically download
and cache the new baseline image from the ``geovista-data`` repository
when re-running the unit test. Alternatively, download all the new assets for
the :guilabel:`DATA_VERSION` using the CLI e.g.,

.. code:: console

   $ geovista download --all --decompress


.. _gv-developer-testing-browser-tests:
.. _tippy-gv-developer-testing-browser-tests:

:fa:`window-maximize` Browser Tests
-----------------------------------

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`
- :bash:`docs` :fa:`folder`
- :bash:`tests/docs` :fa:`folder`

The browser unit tests drive a headless ``chromium`` browser over a **built**
documentation site using `playwright`_, in order to cover the theme chrome that is
assembled in the browser and is therefore beyond the reach of any other unit test
i.e., the primary and secondary sidebar toggles, the dialogs that they open, the
:ref:`tippy-gv-examples` gallery carousel, the
:ref:`tippy-gv-developer-documentation-cross-references-tooltips`, which are
attached to a page only once it has loaded, and the colours of the section cards,
which the theme switches between light and dark mode.

.. note::
   :class: dropdown, toggle-shown

   The browser unit tests deliberately assert on what a reader can **see and do**,
   rather than on the markup of any particular theme release, so that they survive
   a theme bump and report what actually broke.

The :bash:`tests/docs` directory also carries unit tests of the ``sphinx``
configuration itself, which require no browser. Some build a throwaway
documentation set in-process, such as those covering the
:ref:`tippy-gv-developer-documentation-cross-references-intersphinx` fallback
behaviour; others read the built site directly, such as those covering which
links are given a
:ref:`tooltip <tippy-gv-developer-documentation-cross-references-tooltips>`.
They share the skip-or-require guard described below, and the whole directory is
selected for execution instead of the :guilabel:`browser` marker, so that all of
them are covered by the same :fab:`github` Action.

The :bash:`tests/docs/test_readingtime_coverage.py` gate is the one module there
with nothing to skip on. It reads the documentation sources as text, needing
neither a browser nor a build nor ``sphinx`` itself, and holds every published
page to the
:ref:`banner rule <tippy-gv-developer-documentation-sphinx-directives-readingtime>`.
The pages it governs are derived from :bash:`docs/src` rather than listed, so a
page is covered from the day it lands.


.. _gv-developer-testing-browser-tests-prerequisites:
.. _tippy-gv-developer-testing-browser-tests-prerequisites:

Prerequisites
~~~~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`
- :bash:`requirements/pypi-optional-test.txt`
- :bash:`tests/docs/conftest.py`

The browser unit tests require the following:

.. table:: Browser Unit Test Prerequisites
   :align: center
   :widths: 1 4

   +-------------------------+------------------------------------------------------------------------------------------+
   | Prerequisite            | Description                                                                              |
   +=========================+==========================================================================================+
   | ``playwright``          | The ``python`` bindings that drive the browser, which are sourced from                   |
   |                         | ``PyPI`` rather than ``conda-forge``, as the ``conda-forge`` package of the              |
   |                         | same name provides the ``node`` command line interface but no ``python``                 |
   |                         | bindings.                                                                                |
   |                         |                                                                                          |
   |                         | Declared in the :toml:`[tool.pixi.feature.test.pypi-dependencies]` table of              |
   |                         | the :bash:`pyproject.toml` manifest, and in                                              |
   |                         | :bash:`requirements/pypi-optional-test.txt`.                                             |
   +-------------------------+------------------------------------------------------------------------------------------+
   | ``chromium``            | The browser itself, which ``playwright`` manages separately from its                     |
   |                         | ``python`` bindings. Install it once with the                                            |
   |                         | :guilabel:`tests-docs-browser-install` ``pixi`` :term:`task <Task>`.                     |
   +-------------------------+------------------------------------------------------------------------------------------+
   | A documentation build   | The tests are performed against the :bash:`docs/_build/html` site, which is              |
   |                         | opened over ``file://``: no web server is required. See                                  |
   |                         | :ref:`tippy-gv-developer-documentation-building` for further details.                    |
   +-------------------------+------------------------------------------------------------------------------------------+

Each of the above is guarded by a ``pytest`` `fixture <fixtures_>`__ that **skips**
rather than fails when its prerequisite is unavailable, so a plain ``pytest`` run
remains unaffected for contributors who have neither ``playwright`` nor a
documentation build.

That is the wrong default for `ci-tests-docs.yml`_, which installs every
prerequisite and builds the gallery deliberately, and so would report success
having silently stopped covering anything. The ``--browser-strict`` option
**requires** each prerequisite instead e.g.,

.. code:: console

   $ pytest tests/docs --browser-strict

.. note::
   :class: dropdown

   ``pytest`` honours the ``pytest_addoption`` hook only within the test root
   :bash:`tests/conftest.py`, which is therefore where the ``--browser-strict``
   option is registered, not alongside the browser unit tests that
   consume it.

.. seealso::
   :class: dropdown, toggle-shown

   Refer to the :ref:`tippy-gv-developer-testing-pixi-workflow`
   :guilabel:`tests-docs-browser-install` and :guilabel:`tests-docs-browser` tasks,
   which satisfy the ``chromium`` and documentation build prerequisites
   respectively.

.. attention::
   :class: dropdown, toggle-shown

   The default :guilabel:`html-noplot` documentation build target sets
   :python:`plot_gallery = False`, which leaves the :ref:`tippy-gv-examples` gallery
   carousel with nothing to render, so the carousel unit tests **skip**, or **fail**
   under ``--browser-strict``. Only the :guilabel:`html-gallery` target, or another
   plotting target, covers them, and rendering the gallery thumbnails requires a
   display.

   Exactly like the :ref:`tippy-gv-developer-testing-image-tests`, the carousel is
   therefore only meaningfully exercised by the `ci-tests-docs.yml`_ :fab:`github`
   Action. See :ref:`tippy-gv-developer-testing-continuous-integration` for further
   details.


.. _gv-developer-testing-browser-tests-markers:
.. _tippy-gv-developer-testing-browser-tests-markers:

Markers
~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`

The following ``pytest`` marker is configured for browser unit tests:

.. table:: Browser Unit Test Markers
   :align: center
   :widths: 1 4

   +-----------------------+-------------------------------------------------------------------------------------+
   | Marker                | Description                                                                         |
   +=======================+=====================================================================================+
   | :guilabel:`browser`   | Generic marker to be used on **all** documentation theme chrome unit                |
   |                       | tests.                                                                              |
   +-----------------------+-------------------------------------------------------------------------------------+

The marker is applied to an entire test module with a :python:`pytestmark` global
e.g.,

.. code-block:: python
   :linenos:
   :caption: Browser Unit Test Marker
   :emphasize-lines: 3

   import pytest

   pytestmark = pytest.mark.browser

A module that mixes browser and non-browser unit tests, such as
:bash:`tests/docs/test_tooltips.py`, decorates each browser unit test with
:python:`@pytest.mark.browser` instead, so that the marker expressions below
still select the remainder.

The following marker expressions can be used for finer-grained control of unit test
selection for execution:

.. table:: Browser Marker Expressions
   :align: center
   :widths: 3 4

   +-------------------------------------+------------------------------------------------------------+
   | Marker Expression                   | Description                                                |
   +=====================================+============================================================+
   | :bash:`pytest -m browser`           | Execute all browser unit tests.                            |
   +-------------------------------------+------------------------------------------------------------+
   | :bash:`pytest -m "not browser"`     | Execute all unit tests except the browser unit             |
   |                                     | tests.                                                     |
   +-------------------------------------+------------------------------------------------------------+

.. seealso::
   :class: dropdown, toggle-shown

   For further details see the ``markers`` array entry in the
   :toml:`[tool.pytest.ini_options]` table of the :bash:`pyproject.toml` manifest.

.. attention::
   :class: dropdown

   ``pytest`` must be executed from within the :bash:`geovista` root directory.


.. _gv-developer-testing-browser-tests-fixtures:
.. _tippy-gv-developer-testing-browser-tests-fixtures:

Fixtures
~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`tests/docs/conftest.py`

The following ``pytest`` `fixtures`_ are available to browser unit tests:

.. table:: Browser Unit Test Fixtures
   :align: center
   :widths: 1 4

   +------------------+--------------------------------------------------------------------------------------------+
   | Fixture          | Description                                                                                |
   +==================+============================================================================================+
   | ``browser``      | A launched headless ``chromium`` browser, shared for the duration of the test session and  |
   |                  | closed on teardown. Under ``pytest-xdist`` each worker is a session of its own, and so     |
   |                  | launches its own browser.                                                                  |
   +------------------+--------------------------------------------------------------------------------------------+
   | ``goto``         | A factory that opens a built page at a given viewport width, defaulting                    |
   |                  | to :bash:`index.html` e.g., :python:`page = goto(390)`.                                    |
   |                  |                                                                                            |
   |                  | The factory waits for the theme chrome to **settle** before handing the                    |
   |                  | page back, and closes every page that it opened on teardown.                               |
   |                  |                                                                                            |
   |                  | .. attention::                                                                             |
   |                  |    :class: dropdown                                                                        |
   |                  |                                                                                            |
   |                  |    Both themes inject their toggles from ``JavaScript`` *after* the page                   |
   |                  |    has loaded, so the chrome is not final the moment the page is ready.                    |
   |                  |    The factory therefore polls until the toggle count stops changing,                      |
   |                  |    rather than pausing for a fixed delay, since a delay tuned on a developer               |
   |                  |    machine is apt to be too short on a loaded CI runner.                                   |
   +------------------+--------------------------------------------------------------------------------------------+
   | ``html_root``    | The root directory of the documentation build, :bash:`docs/_build/html`.                   |
   +------------------+--------------------------------------------------------------------------------------------+
   | ``api_page``     | The path of a built API reference page, relative to ``html_root``.                         |
   |                  |                                                                                            |
   |                  | Such a page carries a secondary *On this page* sidebar with enough                         |
   |                  | entries to be worth revealing, which the landing page does not.                            |
   +------------------+--------------------------------------------------------------------------------------------+
   | ``require``      | A guard for a prerequisite that only a unit test itself can detect,                        |
   |                  | such as the gallery carousel, which **skips** or, under                                    |
   |                  | ``--browser-strict``, **fails** e.g.,                                                      |
   |                  |                                                                                            |
   |                  | :python:`require("no gallery carousel in this build")`.                                    |
   +------------------+--------------------------------------------------------------------------------------------+


.. _gv-developer-testing-browser-tests-helpers:
.. _tippy-gv-developer-testing-browser-tests-helpers:

Helpers
~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`tests/docs/_theme.py`

The :bash:`tests/docs/_theme.py` module provides the helpers that browser unit tests
use to interrogate the theme chrome, such as :python:`click_visible` to activate a
toggle, :python:`dialog` to report the state of a sidebar dialog, and
:python:`sidebar_offset` to distinguish a sidebar that collapses in place from one
that opens as a dialog.

Both themes render a **duplicate** of each toggle and hide one of them, so "the
button" is ambiguous: the helpers consistently act upon the one that a reader can
actually see.

.. attention::
   :class: dropdown

   The ``sphinx-design`` :python:`sd-stretched-link` class covers its card through
   an :python:`::after` overlay, so the bounding rectangle of the anchor itself is
   no more than its text. Click coverage must therefore be verified by hit-testing
   with :python:`document.elementFromPoint`, and **not** by comparing rectangles.

   A carousel also deliberately hangs its cards past its own clipping edge, so only
   those cards lying wholly inside the clipping rectangle can be hit-tested. Assert
   that at least one card qualifies, otherwise the unit test passes vacuously.


.. _gv-developer-testing-pixi-workflow:
.. _tippy-gv-developer-testing-pixi-workflow:

:fa:`lines-leaning` Pixi Workflow
---------------------------------

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`

.. admonition:: Pixi Environment
   :class: dropdown, toggle-shown

   The testing ``pixi`` :term:`tasks <Task>` are available in the :guilabel:`test`,
   :guilabel:`geovista` and :guilabel:`py3xx` variant of those ``pixi`` environments
   e.g., :guilabel:`geovista-py313`, and in the :guilabel:`floors` environment. See :ref:`tippy-gv-developer-packaging`
   for further details.

Testing may be performed using the convenience of
`pixi run <https://pixi.prefix.dev/latest/reference/cli/pixi/run/>`__ tasks, which
**do not** require to be executed from within :bash:`geovista` root directory
e.g.,

.. code:: console

   $ pixi run <pixi-task>

.. table:: Pixi Tasks
   :align: center
   :widths: 2 3

   +----------------------------------------+------------------------------------------------------------------+
   | Pixi Task                              | Description                                                      |
   +========================================+==================================================================+
   | :guilabel:`download`                   | Download and cache offline assets.                               |
   |                                        |                                                                  |
   |                                        | This task calls the :ref:`tippy-gv-reference-cli-download`       |
   |                                        | command. Provide optional argument ``all``, ``clean``,           |
   |                                        | ``doc-images``, ``dry-run``, ``images``, ``list``,               |
   |                                        | ``natural-earth``, ``operational``, ``pantry``, ``rasters``,     |
   |                                        | ``unit-images`` or ``verify``. Defaults to ``all`` e.g.,         |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run download rasters                                   |
   |                                        |                                                                  |
   +----------------------------------------+------------------------------------------------------------------+
   | :guilabel:`check-spec-status`          | Check the work each design specification status cites against    |
   |                                        | GitHub. See :ref:`tippy-gv-developer-specs` e.g.,                |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run check-spec-status                                  |
   |                                        |                                                                  |
   |                                        | Provide the number of a pull request to check as that pull       |
   |                                        | request, which a status may cite while it is still open, or      |
   |                                        | ``drift`` to also report a status the work has moved past e.g.,  |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run check-spec-status drift                            |
   |                                        |                                                                  |
   +----------------------------------------+------------------------------------------------------------------+
   | :guilabel:`check-spec-renumbering`     | Check the specification citations against a renumbered           |
   |                                        | section. See :ref:`tippy-gv-developer-checks-spec-renumbering`   |
   |                                        | e.g.,                                                            |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run check-spec-renumbering                             |
   |                                        |                                                                  |
   |                                        | Provide ``fix`` to rewrite the citations of moved sections in    |
   |                                        | place, or ``audit`` to compare every citation with its           |
   |                                        | specification when it was written e.g.,                          |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run check-spec-renumbering fix                         |
   |                                        |                                                                  |
   +----------------------------------------+------------------------------------------------------------------+
   | :guilabel:`benchmarks`                 | Perform the benchmarks under CodSpeed, without memray. See       |
   |                                        | :ref:`tippy-gv-developer-testing-benchmarks` e.g.,               |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run benchmarks                                         |
   |                                        |                                                                  |
   +----------------------------------------+------------------------------------------------------------------+
   | :guilabel:`benchmarks-memory`          | Perform the benchmarks under memray, holding each to its memory  |
   |                                        | ceiling e.g.,                                                    |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run benchmarks-memory                                  |
   |                                        |                                                                  |
   +----------------------------------------+------------------------------------------------------------------+
   | :guilabel:`tests-clean`                | Purge both the documentation and unit test image caches,         |
   |                                        | along with any images generated from previous test sessions      |
   |                                        | e.g.,                                                            |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run tests-clean                                        |
   |                                        |                                                                  |
   +----------------------------------------+------------------------------------------------------------------+
   | :guilabel:`tests-unit`                 | Perform the unit tests.                                          |
   |                                        |                                                                  |
   |                                        | This task calls the ``pytest`` command. Defaults to executing    |
   |                                        | all unit tests discoverable from the :bash:`geovista` root       |
   |                                        | directory.                                                       |
   |                                        |                                                                  |
   |                                        | Accepts a valid ``pytest`` marker expression as an optional      |
   |                                        | argument. Refer to the :toml:`[tool.pytest.ini_options]`         |
   |                                        | table entry in the :bash:`pyproject.toml` manifest for           |
   |                                        | configured ``markers`` e.g.,                                     |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run tests-unit "not image"                             |
   |                                        |                                                                  |
   |                                        | Runs the unit tests in parallel, one worker per CPU core (see    |
   |                                        | :ref:`tippy-gv-developer-testing-unit-tests-parallel`). Accepts  |
   |                                        | the number of workers as an optional second argument, where      |
   |                                        | ``0`` runs them serially in a single process e.g.,               |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run tests-unit "not image" 0                           |
   |                                        |                                                                  |
   |                                        | Note that the :guilabel:`tests-clean` task is called prior to    |
   |                                        | running this task.                                               |
   |                                        |                                                                  |
   |                                        | .. note::                                                        |
   |                                        |    :class: dropdown                                              |
   |                                        |                                                                  |
   |                                        |    Failed :ref:`tippy-gv-developer-testing-image-tests` are      |
   |                                        |    automatically captured via the ``pytest-pyvista`` plugin      |
   |                                        |    option ``--failed_image_dir`` (see                            |
   |                                        |    :ref:`tippy-gv-developer-testing-image-tests-generation`)     |
   |                                        |    and available within the :bash:`test_images_failed`           |
   |                                        |    directory for analysis and investigation.                     |
   |                                        |                                                                  |
   |                                        |    Additionally all generated images are captured via the        |
   |                                        |    ``--generated_image_dir`` plugin option and are available     |
   |                                        |    within the :bash:`test_images` directory.                     |
   +----------------------------------------+------------------------------------------------------------------+
   | :guilabel:`tests-docs-browser`         | Perform the browser unit tests.                                  |
   |                                        |                                                                  |
   |                                        | This task calls the ``pytest`` command for the                   |
   |                                        | :bash:`tests/docs` directory.                                    |
   |                                        |                                                                  |
   |                                        | Accepts an optional documentation build target as                |
   |                                        | an argument, which is built first. Defaults to                   |
   |                                        | ``html-noplot`` e.g.,                                            |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run tests-docs-browser html-gallery                    |
   |                                        |                                                                  |
   |                                        | A non-empty second argument additionally                         |
   |                                        | passes the ``--browser-strict`` option, which                    |
   |                                        | requires rather than skips each prerequisite                     |
   |                                        | e.g.,                                                            |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run tests-docs-browser html-gallery strict             |
   |                                        |                                                                  |
   |                                        | .. attention::                                                   |
   |                                        |    :class: dropdown                                              |
   |                                        |                                                                  |
   |                                        |    The default ``html-noplot`` target carries no                 |
   |                                        |    gallery carousel, so the carousel unit tests                  |
   |                                        |    skip. See                                                     |
   |                                        |    :ref:`tippy-gv-developer-testing-browser-tests-prerequisites` |
   |                                        |    for further details.                                          |
   |                                        |                                                                  |
   +----------------------------------------+------------------------------------------------------------------+
   | :guilabel:`tests-docs-browser-install` | Install the ``chromium`` browser required by the                 |
   |                                        | :ref:`tippy-gv-developer-testing-browser-tests` e.g.,            |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run tests-docs-browser-install                         |
   |                                        |                                                                  |
   |                                        | This is a one-off, as ``playwright`` manages the                 |
   |                                        | browser separately from its ``python`` bindings.                 |
   +----------------------------------------+------------------------------------------------------------------+
   | :guilabel:`verification-report`        | Report each design specification's decisions, roadmap and open   |
   |                                        | items, and where each decision is cited. See                     |
   |                                        | :ref:`tippy-gv-developer-specs-decisions` e.g.,                  |
   |                                        |                                                                  |
   |                                        | .. code:: console                                                |
   |                                        |                                                                  |
   |                                        |    $ pixi run verification-report                                |
   |                                        |                                                                  |
   |                                        | Provide a specification's prefix, such as ``heights``, to        |
   |                                        | report that specification alone. It is never a check: it         |
   |                                        | exits 0 whatever it finds.                                       |
   |                                        |                                                                  |
   +----------------------------------------+------------------------------------------------------------------+

.. tip::
   :class: dropdown, toggle-shown

   Apply the ``--frozen`` option to avoid `pixi`_ checking and updating the :toml:`pixi.lock` file.

   E.g., To execute all non-image based unit tests:

   .. code:: console

      $ pixi run --frozen tests-unit "not image"


.. _gv-developer-testing-unit-tests:
.. _tippy-gv-developer-testing-unit-tests:

:fa:`vial-circle-check` Unit Tests
----------------------------------

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`
- :bash:`tests` :fa:`folder`

The unit tests are located within the :bash:`tests` root directory and are
organised into sub-directories, typically one for each ``geovista`` top-level
module or sub-package.

The exceptions to this rule are :bash:`tests/plotting`, which contains the
:ref:`tippy-gv-developer-testing-image-tests`, :bash:`tests/docs`, which
contains the :ref:`tippy-gv-developer-testing-browser-tests`, and
:bash:`tests/properties`, which contains the property tests explained on the
:ref:`tippy-gv-developer-fuzzing` page.

To execute all unit tests:

.. code:: console

   $ pytest

.. seealso::
   :class: dropdown, toggle-shown

   Refer to the :ref:`tippy-gv-developer-testing-pixi-workflow` :guilabel:`tests-unit` task.

.. attention::
   :class: dropdown

   ``pytest`` must be executed from within the :bash:`geovista` root directory.

Finer-grained control of unit test can be achieved by using our ``pytest``
:ref:`image <tippy-gv-developer-testing-image-tests-markers>` and
:ref:`browser <tippy-gv-developer-testing-browser-tests-markers>` markers.


.. _gv-developer-testing-unit-tests-parallel:
.. _tippy-gv-developer-testing-unit-tests-parallel:

Parallel Testing
~~~~~~~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`.github/workflows` :fa:`folder`
- :bash:`pyproject.toml`
- :bash:`src/geovista/cache/__init__.py`

The :guilabel:`tests-unit` task and continuous integration both spread the unit
tests over several worker processes with the `pytest-xdist`_ plugin, which is
several times faster than a serial run on a multi-core machine:

.. code:: console

   $ pytest --numprocesses auto --dist worksteal

Plain ``pytest`` still runs serially, which suits debugging with ``--pdb`` or
stopping at the first failure with ``-x``. To run the task serially, pass ``0``
as its second argument.

The :guilabel:`tests-docs-browser` task runs the
:ref:`tippy-gv-developer-testing-browser-tests` in parallel too, and takes the
number of workers as its third argument.

Each worker is a separate process with its own module state, and takes the next
free test as it finishes one. A unit test must pass whatever order the tests run
in, and must not rely on another test having run first in the same process.

.. attention::
   :class: dropdown

   All workers share the :data:`~geovista.cache.CACHE`. When it starts empty,
   for example after a :data:`~geovista.cache.DATA_VERSION` bump, several
   workers may request the same asset at once. ``geovista`` decompresses each
   asset into a temporary file and renames it into place, so a worker never
   reads a partly written file. Workers may still download the same asset more
   than once; run the :guilabel:`download` task first to avoid that.


.. _gv-developer-testing-benchmarks:
.. _tippy-gv-developer-testing-benchmarks:

:fa:`gauge-high` Benchmarks
---------------------------

:fa:`file-code` **Reference:**

- :bash:`.github/workflows/ci-benchmarks.yml`
- :bash:`benchmarks` :fa:`folder`
- :bash:`pyproject.toml`

The benchmarks measure the speed and the memory of ``geovista``'s computation,
and live in the :bash:`benchmarks` root directory, apart from the unit tests,
which never collect them. The benchmarks specification, bench spec §2, records
why each choice was made.

The `ci-benchmarks.yml`_ workflow runs them on every pull request and every push
to ``main``, in two jobs:

- ``codspeed benchmarks`` runs them under `CodSpeed`_ in simulation mode, which
  counts the CPU instructions each one runs under Valgrind. A count does not move
  with the load on a shared runner, so CodSpeed compares each pull request with
  the result stored for its base commit, and comments on the pull request with
  what changed.
- ``memory ceilings`` runs them under `memray`_, through the `pytest-memray`_
  plugin, and fails a benchmark whose peak memory passes its ceiling.

Neither job is a required check. A regression is reported on the pull request
that causes it, including one caused by a change to :toml:`pixi.lock`, and the
maintainer decides whether it merges (bench spec §2 decision 4).

CodSpeed reports in two places on a pull request. Its comment lists each
benchmark that got faster or slower than on the base commit, by how much, and
links each to its page on CodSpeed, where a flame graph shows which calls the
difference lies in. Its check, ``CodSpeed Performance Analysis``, fails when a
benchmark slows past CodSpeed's threshold. A failing check never blocks the
merge. Look into the cause, and if the slowdown is the price of the change, as
it was in :pull:`2912`, say so in the pull request, so the maintainer can weigh
it. A new benchmark is listed as new, and is compared from the next commit of
``main`` on.

To run them locally:

.. code:: console

   $ pixi run benchmarks
   $ pixi run benchmarks-memory

Without Valgrind, the :guilabel:`benchmarks` task measures wall time, which is
enough to compare two branches on one machine. Both tasks run OpenMP on a single
thread, as the workflow does. OpenBLAS picks its kernel for the CPU, and the
buffers it sets up on the first matrix product depend on that kernel, so
:bash:`benchmarks/conftest.py` makes that product before any benchmark runs. A
ceiling measured on one machine then holds on any runner.

.. _gv-developer-testing-benchmarks-adding:
.. _tippy-gv-developer-testing-benchmarks-adding:

Adding a Benchmark
~~~~~~~~~~~~~~~~~~

A benchmark is a test in :bash:`benchmarks/test_<module>.py`, one module for
each ``geovista`` module it measures. It hands the call it measures to the
``benchmark`` fixture, and carries its memory ceiling:

.. code:: python

   @pytest.mark.limit_memory("22 MB")
   def test_line(benchmark, line):
       """Build a geodesic line through 2,000 vertices."""
       result = benchmark(geodesic.line, *line)
       assert result.n_points > line[0].size

Build its input in a fixture of :bash:`benchmarks/conftest.py`, outside the
measured call, and from a seeded generator where it is random. Download nothing,
and render nothing.

The ceiling is the benchmark's measured peak plus 20%, rounded up to a whole
MiB (bench spec §2 decision 5). To measure it, give the benchmark a generous
placeholder, such as ``limit_memory("1 GB")``, and run:

.. code:: console

   $ pixi run benchmarks-memory

Read the benchmark's peak from the "📦 Total memory allocated" line under its
"Allocation results for" heading in the report, add 20%, and round up.
``pytest-memray`` reads ``MB`` as 1024² bytes, a MiB. A benchmark with no ceiling
is refused when ``--memray`` is given, naming it. A change that rightly raises a
peak raises its ceiling in the same pull request, where the review sees it.

The task passes ``--trace-python-allocators``, so memray counts the objects
Python allocates. Without it, memray sees the arenas Python's own allocator
takes from the system a mebibyte at a time, and a benchmark's peak then depends
on the arenas the benchmarks before it left free: one run alone could breach a
ceiling it keeps in the full run.


.. comment

   🔗 URL resources in alphabetical order:


.. _Workflow Artifact: https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts
.. _ci-benchmarks.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-benchmarks.yml
.. _ci-floors.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-floors.yml
.. _ci-fuzz.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-fuzz.yml
.. _ci-locks.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-locks.yml
.. _ci-spec-status.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-spec-status.yml
.. _ci-tests.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-tests.yml
.. _ci-tests-docs.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-tests-docs.yml
.. _ci-tests-lock.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-tests-lock.yml
.. _ci-tests-pypi.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-tests-pypi.yml
.. _CodSpeed: https://codspeed.io/
.. _codecov: https://app.codecov.io/gh/bjlittle/geovista
.. _dependabot.yml: https://github.com/bjlittle/geovista/blob/main/.github/dependabot.yml
.. _fixtures: https://docs.pytest.org/en/stable/how-to/fixtures.html#how-to-fixtures
.. _memray: https://bloomberg.github.io/memray/
.. _playwright: https://playwright.dev/python/
.. _pytest-memray: https://pytest-memray.readthedocs.io/
.. _pytest-xdist: https://pytest-xdist.readthedocs.io/
