.. include:: ../common.txt

.. _gv-developer-documentation:
.. _tippy-gv-developer-documentation:

:fa:`square-pen` Documentation
==============================

.. readingtime::

Here we provide some high-level guidelines and best practice advice for authors and
contributors wishing to build and render the documentation.

.. _gv-developer-documentation-building:
.. _tippy-gv-developer-documentation-building:

:fa:`screwdriver-wrench` Building
---------------------------------

:fa:`file-code` **Reference:**

- :bash:`docs/Makefile`
- :bash:`docs/src/conf.py`

The documentation is built using `sphinx`_ to parse and render `reStructuredText`_
(:bash:`rst`) documents into ``HTML``.

We also use `myst-parser`_, a ``sphinx`` and `docutils`_ extension to parse and convert
:term:`MyST` to :bash:`rst`, and `myst-nb`_ to execute and convert
`Jupyter Notebooks`_ into ``sphinx`` documents.

The documentation is built using `sphinx-build`_ and the `GNU make`_ tool from within
the :bash:`docs` root directory e.g.,

.. code:: console

   $ cd docs
   $ make <make-task>

The following sections describe the ``make`` command tasks that are available.


:fa:`pump-medical` Hygiene
~~~~~~~~~~~~~~~~~~~~~~~~~~

Start afresh with confidence by performing documentation hygiene to purge various build artifacts.

.. table:: Housekeeping Tasks
   :align: center
   :widths: 1 3

   +-------------------------+----------------------------------------------------------------------------------+
   | Make Task               | Description                                                                      |
   +=========================+==================================================================================+
   | :guilabel:`clean`       | Purge all `sphinx-autoapi`_, `sphinx-gallery`_, `sphinx-tags`_, carousel, and    |
   |                         | other `sphinx-build`_ artifacts.                                                 |
   +-------------------------+----------------------------------------------------------------------------------+
   | :guilabel:`clean-all`   | Perform both the :guilabel:`clean` and :guilabel:`clean-cache` tasks.            |
   +-------------------------+----------------------------------------------------------------------------------+
   | :guilabel:`clean-cache` | Purge the `myst-nb`_ Jupyter cache. See `myst-nb configuration`_                 |
   |                         | for further details.                                                             |
   +-------------------------+----------------------------------------------------------------------------------+


.. _gv-developer-documentation-build:
.. _tippy-gv-developer-documentation-build:

:fa:`pen-to-square` Build
~~~~~~~~~~~~~~~~~~~~~~~~~

Build the documentation along with various controls to limit image creation. Note that building the documentation
static images and interactive scenes can be resource hungry and time consuming.

.. table:: Build Tasks
   :align: center
   :widths: 1 3

   +-----------------------------------+--------------------------------------------------------------------------+
   | Make Task                         | Description                                                              |
   +===================================+==========================================================================+
   | :guilabel:`html`                  | Build the full suite of documentation including all images and scenes.   |
   +-----------------------------------+--------------------------------------------------------------------------+
   | :guilabel:`html-docstring`        | Build the full suite of documentation with only the ``docstring`` images |
   |                                   | and scenes.                                                              |
   +-----------------------------------+--------------------------------------------------------------------------+
   | :guilabel:`html-docstring-inline` | Build the full suite of documentation with only the ``docstring`` and    |
   |                                   | inline images and scenes. See :guilabel:`html-docstring` and             |
   |                                   | :guilabel:`html-inline` tasks.                                           |
   +-----------------------------------+--------------------------------------------------------------------------+
   | :guilabel:`html-gallery`          | Build the full suite of documentation with only the `sphinx-gallery`_    |
   |                                   | images and scenes, which also includes the carousel.                     |
   +-----------------------------------+--------------------------------------------------------------------------+
   | :guilabel:`html-inline`           | Build the full suite of documentation with only inline documentation     |
   |                                   | images and scenes.                                                       |
   +-----------------------------------+--------------------------------------------------------------------------+
   | :guilabel:`html-noplot`           | Build the full suite of documentation with no static images and no       |
   |                                   | interactive scenes.                                                      |
   +-----------------------------------+--------------------------------------------------------------------------+
   | :guilabel:`html-tutorial`         | Build the full suite of documentation with only the tutorial notebooks.  |
   |                                   | images and scenes.                                                       |
   +-----------------------------------+--------------------------------------------------------------------------+


.. _gv-developer-documentation-gallery:
.. _tippy-gv-developer-documentation-gallery:

:fa:`images` Gallery
~~~~~~~~~~~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`docs/src/_ext/gallery_scenes.py`
- :bash:`docs/src/_ext/scene_footprint.py`
- :bash:`docs/src/conf.py`

The `sphinx-gallery`_ examples run in parallel, with up to four worker
processes and never more than the available CPUs. sphinx-gallery runs the
examples of one sub-gallery at a time, and most sub-galleries hold four
examples or fewer, so more workers would use more memory without making the
build any faster.

Set the :guilabel:`GEOVISTA_SPHX_GLR_SERIAL`
:ref:`environment variable <tippy-gv-reference-environment>` to ``true`` to run
the examples one at a time in the main process, e.g., when debugging an example.

.. attention::
   :class: dropdown

   Each worker is a new process, so it inherits the environment but not any
   state set within the build process. That is why :bash:`conf.py` exports
   ``PYVISTA_OFF_SCREEN`` and ``PYVISTA_PLOT_THEME`` as well as setting them
   in-process. A worker that renders on-screen opens a window under
   ``xvfb-run`` and waits on it until the build times out, as happened on
   Read the Docs, which calls ``sphinx-build`` directly rather than through
   the :bash:`Makefile`. A worker without the theme renders its examples with
   the default ``geovista`` theme instead of ``geovista_document``.

Most gallery examples show an interactive 3D scene, which ``pyvista`` exports
as a ``.vtksz`` file while building the gallery. Exporting a scene costs about
ten seconds of build time per 100 MB, and readers download the whole scene when
they open the page. The examples named in ``STATIC`` within
:bash:`docs/src/_ext/gallery_scenes.py` show a static image instead, and skip
the export altogether. Add an example there when its scene is large and adds
little over the image, and use the name the image tests use, e.g.,
``grid.reykjanes_contour``. A unit test rejects a name that matches no example.
The change also applies to an incremental build, which runs again each example
that has been added to or removed from ``STATIC`` since the last build.

Once the build has finished, :bash:`docs/src/_ext/scene_footprint.py` rewrites
every ``.vtksz`` scene it exported, gallery and docstring plots alike. The
exporter writes a texture as raw pixels and every point as float64, so each
scene with the base layer's 7,020 x 3,510 texture carried about 39 MB of it,
and a full build came to 1.7 GB, over the 1,024 MB that Read the Docs allows
for the HTML of a build. The extension resamples a texture wider than
``MAX_WIDTH``, 2,048 pixels, to that width, and stores points as float32, which
took the scenes from 1,693 MB to 535 MB. A static image keeps the full
texture, since only the exported scene is rewritten.


.. _gv-developer-documentation-parallel:
.. _tippy-gv-developer-documentation-parallel:

:fa:`truck-fast` Parallel Build
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`.readthedocs.yml`
- :bash:`docs/src/_ext/parallel_build.py`

Read the Docs runs ``sphinx-build`` with ``--jobs``, so it reads the pages in
parallel, with one process for each available CPU. Most of a full build outside
the gallery is spent reading, as that is when the docstring and inline plots
render and the tutorial notebook runs. The :bash:`Makefile` targets still read
the pages one at a time.

Reading in parallel needs more memory, and some extensions build different
documentation in parallel. The :bash:`parallel_build` extension makes up for
each of them:

- `sphinx-gallery`_ keeps its idle worker processes, and their memory, for five
  minutes after running the examples. Beside the processes reading the pages
  and the kernel running the tutorial notebook, that was more than Read the
  Docs allows, so the workers are stopped before the pages are read.
- ``sphinx-tippy`` collects the tooltips of a page as it writes the page, so a
  page written by a worker process would lose them. The pages are written one
  at a time instead, which costs little, while still being read in parallel.
- ``sphinx.ext.viewcode`` would render the source of a third-party module that
  a re-exported object resolves to, such as ``pooch.core``, and would link the
  source of a module back to its objects by whichever module the merged reads
  reached first. Linking each module back by its own name also fixes the links
  of ``geovista.themes``, which a serial build gets wrong.
- ``sphinx-llms-txt`` would list some pages in the order in which the parallel
  reads are merged, rather than the sorted order of a serial build.

:bash:`tests/docs/test_parallel_build.py` builds a small project in parallel,
with and without the extension. Once a test of the build without it fails,
the upstream behaviour has changed and that part of the extension can go.

.. attention::
   :class: dropdown

   An extension that declares itself safe for parallel reading and writing may
   still change the documentation in a parallel build, without a warning. Before
   adding an extension, compare the files and contents of a build with
   ``--jobs 2`` against those of a serial build.


:fab:`readme` Render
~~~~~~~~~~~~~~~~~~~~

How-to serve the rendered documentation for inspection in a local browser.

.. table:: Render Tasks
   :align: center
   :widths: 1 3

   +------------------------+-------------------------------------------------------------------------------------+
   | Make Task              | Description                                                                         |
   +========================+=====================================================================================+
   | :guilabel:`serve-html` | Start a local ``HTTP`` server on port ``11000`` to view the rendered documentation. |
   |                        | This is necessary in order to support interactive scenes.                           |
   +------------------------+-------------------------------------------------------------------------------------+


:fa:`vial-circle-check` Test
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Perform documentation quality assurance.

.. table:: Test Tasks
   :align: center
   :widths: 1 4

   +-----------------------+----------------------------------------------------------------------------------+
   | Make Task             | Description                                                                      |
   +=======================+==================================================================================+
   | :guilabel:`doctest`   | Execute `sphinx.ext.doctest`_ to test code snippets within the documentation.    |
   +-----------------------+----------------------------------------------------------------------------------+


.. _gv-developer-documentation-branding:
.. _tippy-gv-developer-documentation-branding:

:fa:`heart-circle-check` Branding
---------------------------------

:fa:`file-code` **Reference:**

- :bash:`docs/src/_static` :fa:`folder`
- :bash:`docs/src/conf.py`

Our icons are provided by `Font Awesome`_. Font Awesome (Free) is licensed under the
`Creative Commons Attribution 4.0 International License`_ (CC BY 4.0).

Static icon assets are located in the :bash:`docs/src/_static/images/icons` directory,
along with the Font Awesome :bash:`LICENSE.txt` file. Refer to the :bash:`docs/src/conf.py`
for asset configuration details.

Other branding assets are available from the `geovista-media`_ repository.

Branding colours (``RGB``) are defined in :bash:`docs/src/_static/color.css`:

- :octicon:`square-fill;2em;gv-text-main` ``#80d050`` (``128``, ``208``, ``80``)
  is the **primary** colour (``gv-text-main``)
- :octicon:`square-fill;2em;gv-text-comp` ``#7f2faf`` (``127``, ``47``, ``175``)
  is the **complementary** colour (``gv-text-comp``)


.. _gv-developer-documentation-branding-badge:
.. _tippy-gv-developer-documentation-branding-badge:

:fa:`shield-halved` Badge
~~~~~~~~~~~~~~~~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`docs/assets/badge/v0.json`

Our `shields.io`_ badge asset is encoded as a `JSON Endpoint Response`_.

The badge logo is based on the public domain `Earth Grid Symbol SVG Vector`_,
which is freely available and distributed under a `CC0-1.0`_ licence.

.. rst-class:: center

    |geovista-badge|

.. tab-set::

    .. tab-item:: html

        .. code:: html

            <a href="https://geovista.readthedocs.io/en/latest/" >
            <img alt="geovista-badge" src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/bjlittle/geovista/main/docs/assets/badge/v0.json" />
            </a>

    .. tab-item:: markdown
        :selected:

        .. code:: markdown

            [![geovista-badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/bjlittle/geovista/main/docs/assets/badge/v0.json)](https://geovista.readthedocs.io/en/latest/)

    .. tab-item:: rst

        .. code:: rst

            .. |geovista-badge| image:: https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/bjlittle/geovista/main/docs/assets/badge/v0.json
                :target: https://geovista.readthedocs.io/en/latest/


.. _gv-developer-documentation-branding-logo:
.. _tippy-gv-developer-documentation-branding-logo:

:fa:`paintbrush` Logo
~~~~~~~~~~~~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`docs/src/_static/brand/geovista-logo.svg`

.. figure:: ../_static/brand/geovista-logo.svg
   :align: center
   :alt: GeoVista Logo
   :width: 25%

   GeoVista Logo

The ``geovista`` logo takes its inspiration from `The Great Wave off Kanagawa`_
(c. 1830-1832) by `Katsushika Hokusai`_, the influential Japanese `ukiyo-e`_
woodblock print artist. The logo palette is primarily sampled from the painting,
and also includes all four classical elements of *earth* (:fa:`mountain`),
*water* (:fa:`water`), *air* (:fa:`wind`), and *fire* (:fa:`fire`),
reflecting the theme of nature woven throughout the ``geovista`` documentation.


:fa:`pencil` Logo Font
~~~~~~~~~~~~~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`docs/src/_static/brand/geovista-title.svg`
- :bash:`docs/src/_static/fonts/la-machine-company.ttf`

The ``geovista`` logo title is rendered using the `La Machine Company`_ TrueType font.

.. figure:: ../_static/brand/geovista-title.svg
   :align: center
   :alt: GeoVista Logo Title
   :width: 25%

   GeoVista Logo Title


.. _gv-developer-documentation-continuous-integration:
.. _tippy-gv-developer-documentation-continuous-integration:

:fab:`github` Continuous Integration
------------------------------------

:fa:`file-code` **Reference:**

- :bash:`.github/workflows` :fa:`folder`

.. |ci-docs| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-docs.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-docs.yml
.. |ci-floors| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-floors.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-floors.yml
.. |ci-images| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-tests-docs.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-tests-docs.yml
.. |ci-inv| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-inventories.yml/badge.svg
    :target: https://github.com/bjlittle/geovista/actions/workflows/ci-inventories.yml
.. |ci-rtd| image:: https://img.shields.io/badge/docs-passing-4BC51D
    :target: https://geovista.readthedocs.io/en/latest/?badge=latest

The following documentation workflows are available:

.. table:: Documentation Workflows
   :align: center
   :widths: 1 3

   +-------------+----------------------------------------------------------------------------------+
   | Workflow    | Description                                                                      |
   +=============+==================================================================================+
   | |ci-docs|   | The `ci-docs.yml`_ :fab:`github` Action executes                                 |
   |             | `sphinx.ext.doctest`_ to test *doctest-style* and *code-output-style* blocks     |
   |             | within the documentation, for the **latest** `SPEC 0`_ supported distribution    |
   |             | of ``python``.                                                                   |
   |             |                                                                                  |
   |             | Also see the documentation :ref:`tippy-gv-developer-documentation-pixi-workflow` |
   |             | :guilabel:`doctest` task.                                                        |
   +-------------+----------------------------------------------------------------------------------+
   | |ci-floors| | The `ci-floors.yml`_ ``cron`` based :fab:`github` Action builds the              |
   |             | documentation at its floors each week. Its ``floors docs`` job builds            |
   |             | :guilabel:`html-noplot` in the :guilabel:`floors-docs` environment, each direct  |
   |             | dependency at its floor on the **oldest** `SPEC 0`_ supported distribution of    |
   |             | ``python``, and fails on a warning, as the builds of the ``make`` task do        |
   |             | (floors spec §4.3).                                                              |
   |             |                                                                                  |
   |             | A failing scheduled run opens a :fab:`github` Issue titled                       |
   |             | ``chore: docs floors failure``, or comments on the open one. Its likely cause is |
   |             | a floor under which the documentation no longer builds, or builds with a         |
   |             | warning. Raise that floor on both sides, in its :bash:`requirements/pypi-*.txt`  |
   |             | file and its ``pixi`` table, in one commit, then run ``pixi lock``               |
   |             | (floors spec §4.2).                                                              |
   |             |                                                                                  |
   |             | To run it by hand:                                                               |
   |             |                                                                                  |
   |             | .. code:: console                                                                |
   |             |                                                                                  |
   |             |    $ gh workflow run ci-floors.yml                                               |
   +-------------+----------------------------------------------------------------------------------+
   | |ci-images| | The `ci-tests-docs.yml`_ :fab:`github` Action builds the documentation using the |
   |             | ``make`` command task :guilabel:`html-docstring-inline` and then performs        |
   |             | image testing of ``pyvista-plot`` directive static scenes, for the **latest**    |
   |             | `SPEC 0`_ supported distribution of ``python``.                                  |
   |             |                                                                                  |
   |             | Also see the :ref:`make build tasks <tippy-gv-developer-documentation-build>`    |
   |             | for further details.                                                             |
   +-------------+----------------------------------------------------------------------------------+
   | |ci-inv|    | The `ci-inventories.yml`_ ``cron`` based :fab:`github` Action monthly refreshes  |
   |             | the vendored `intersphinx`_ fallback inventories, raising a                      |
   |             | :fa:`code-pull-request` ``pull-request`` when any of them has moved on.          |
   |             |                                                                                  |
   |             | Also see the documentation :ref:`tippy-gv-developer-documentation-pixi-workflow` |
   |             | :guilabel:`fetch-inventories` task.                                              |
   +-------------+----------------------------------------------------------------------------------+
   | |ci-rtd|    | The `.readthedocs.yml`_ workflow builds and publishes our documentation on the   |
   |             | `ReadtheDocs`_ (RTD) platform.                                                   |
   |             |                                                                                  |
   |             | See the `Versions`_ section for each ``tag`` release of the documentation hosted |
   |             | on RTD along with the :guilabel:`latest` render of the ``main`` branch, and a    |
   |             | :guilabel:`stable` render of the latest ``tag`` release.                         |
   |             |                                                                                  |
   |             | Refer to the `Builds`_ section for a render of the documentation for each        |
   |             | :fa:`code-pull-request` ``pull-request``.                                        |
   +-------------+----------------------------------------------------------------------------------+

.. note::
   :class: dropdown, toggle-shown

   Our documentation workflows build against the **latest** `SPEC 0`_ supported
   distribution of ``python`` alone, whereas the
   :ref:`testing workflows <tippy-gv-developer-testing-continuous-integration>`
   cover every one of them. A single distribution is enough to show that the
   documentation toolchain works, and the latest is where a documentation
   dependency, or the ``chromium`` build that the
   :ref:`tippy-gv-developer-testing-browser-tests` require, first falls behind.

   :bash:`tests/test_python_support.py` holds the ``ci-docs.yml`` and
   ``ci-tests-docs.yml`` matrices to this, so a `SPEC 0`_ bump that misses either
   of them fails.


.. _gv-developer-documentation-copyright-and-license:
.. _tippy-gv-developer-documentation-copyright-and-license:

:fa:`file-contract` Copyright & License
---------------------------------------

:fa:`file-code` **Reference:**

- :bash:`LICENSE`
- :bash:`pyproject.toml`

Source code must contain the following copyright and license preamble at the top of the file:

.. code::

   # Copyright (c) 2021, GeoVista Contributors.
   #
   # This file is part of GeoVista and is distributed under the 3-Clause BSD license.
   # See the LICENSE file in the package root directory for licensing details.

Quality assurance of preamble compliance is provided by the `ruff`_ preview rule
`CPY001`_ (``flake8-copyright``).

Configuration of this `single preview rule`_ is defined in the :bash:`pyproject.toml` manifest.
For further details refer to the following TOML tables:

* :toml:`[tool.ruff.lint]`
* :toml:`[tool.ruff.lint.flake8-copyright]`
* :toml:`[tool.ruff.lint.per-file-ignores]`


.. _gv-developer-documentation-title-style:
.. _tippy-gv-developer-documentation-title-style:

:fa:`spell-check` Title Style
-----------------------------

Hand-authored page and section titles use Chicago Manual of Style headline style,
with one deviation, the same rule as the `tephpy title style`_:

- Capitalize the first and last words, all major words, and prepositions of four
  letters or more.
- Lowercase articles, coordinating conjunctions, the infinitive "to", and
  prepositions of three letters or fewer.

The deviation is the length threshold. The Chicago Manual of Style lowercases a
preposition however long it is, whereas ``geovista`` capitalizes the longer ones, as
in "Where geovista Departs From pyvista", while keeping the short ones down, as in
"What Changes in transform_mesh". Both parts of a hyphenated compound are
capitalized, as in "Reading-Time Banner".

Keep the literal case of code and API identifiers, filenames, paths and commands;
of project names, such as ``geovista``, ``pyvista`` and ``pixi``; and of acronyms
and scientific symbols. The rule applies to page titles, section titles, rubrics,
card titles, table titles, table column headers and link text that names a section.
It does not apply to generated API pages, numpydoc section headers, changelog
entries, or anything that is a full sentence, such as captions and admonition text,
which use sentence case.


.. _gv-developer-documentation-cross-references:
.. _tippy-gv-developer-documentation-cross-references:

:fa:`up-right-from-square` Cross-References
-------------------------------------------

:fa:`file-code` **Reference:**

- :bash:`docs/src/common.txt`

Arbitrary locations are cross-referenced using ``reStructuredText`` labels and the ``sphinx``
`:ref: <https://www.sphinx-doc.org/en/master/usage/referencing.html#cross-referencing-arbitrary-locations>`__
role.

For consistency, the following structure is recommended for our labels:

- A label should be prefixed with ``gv-`` to indicate inclusion within the
  ``geovista`` namespace.
- The ``gv-`` prefix should then be followed by the name of the file
  containing the label, with hyphens replacing spaces and special characters,
  and all characters in lower case e.g., ``gv-next-steps`` for the
  :bash:`docs/src/next_steps.rst` document. Include the sub-directory structure in
  the label if the file is not in the :bash:`docs/src` directory, e.g.,
  ``gv-developer-towncrier`` for the :bash:`docs/src/developer/towncrier.rst`
  document.
- If appropriate, the label should then be followed by the title of the section
  or subsection it's referencing, with hyphens replacing spaces and special
  characters, and all characters in lower case e.g.,
  ``gv-developer-documentation-cross-references`` for the
  :ref:`tippy-gv-developer-documentation-cross-references` section in this
  ``docs/src/developer/documentation.rst`` document. If the label doesn't proceed
  a section or subsection title, then use a suitable description that is concise
  and uniquely identifies the location within the document. Avoid using
  abbreviations or acronyms unless strictly necessary.

.. tip::
   :class: dropdown, toggle-shown

   A label prefixed with ``tippy-gv-`` instead of ``gv-`` will have a
   `sphinx-tippy`_ tooltip rendered for each of its cross-reference links e.g.,
   hover over this
   :ref:`tippy-gv-developer-documentation-cross-references` tooltip enabled link
   :fa:`arrow-pointer`:fa:`computer-mouse`

A top-level label **must** be present on the **first line** of a document.

An `include directive`_ may be used on the first line of a document providing
convenient access to common project references e.g.,

.. code:: rst

   .. include:: common.txt

Where the :bash:`common.txt` file is located in the :bash:`docs/src` directory.

Otherwise, the top-level label **must** follow the `include directive`_ e.g., the
``docs/src/developer/documentation.rst`` document has the following preamble:

.. code:: rst

   .. include:: ../common.txt

   .. _gv-developer-documentation:
   .. _tippy-gv-developer-documentation:

   :fa:`square-pen` Documentation
   ==============================

To cross-reference a ``figure`` or a ``table`` use the ``:name:`` option to
create the label, ensuring to append its title (or similar) for uniqueness e.g.,
the :bash:`docs/src/overview.rst` document has the following
:ref:`figure <tippy-gv-overview-ecosystem-geovista-ecosystem>` within
its :ref:`tippy-gv-overview-ecosystem` section:

.. code:: rst

    .. figure:: _static/images/ecosystem.png
        :align: center
        :alt: GeoVista Ecosystem
        :name: tippy-gv-overview-ecosystem-geovista-ecosystem

        Ecosystem of ``geovista``

.. hint::
   :class: dropdown, toggle-shown

   To support accessibility best practice use the ``:alt:`` option for both
   ``image`` and ``figure`` directives.


.. _gv-developer-documentation-cross-references-intersphinx:
.. _tippy-gv-developer-documentation-cross-references-intersphinx:

:fa:`box-archive` Intersphinx
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`.github/scripts/inventories.py`
- :bash:`docs/src/_inventory` :fa:`folder`
- :bash:`docs/src/conf.py`

Cross-references into the documentation of another project are resolved by
`intersphinx`_, which downloads an inventory of targets from each project in
the ``INTERSPHINX_URLS`` mapping of :bash:`docs/src/conf.py`.

Since ``geovista`` builds its documentation in ``nitpicky`` mode with
``--fail-on-warning``, every one of those projects would otherwise be a hard
build dependency: a site that is briefly unavailable fails the build, both for
the inventory it could not download *and* for each cross-reference that
inventory would have resolved.

To avoid this, a copy of each inventory is **vendored** in the
:bash:`docs/src/_inventory` directory and offered to `intersphinx`_ as a
fallback location. A build always prefers the remote inventory, so it carries
the current targets; the vendored copy is consulted only when the remote cannot
be reached, and ``sphinx`` does not warn when a later location succeeds.

.. important::
   :class: dropdown, toggle-shown

   Adding a project to ``INTERSPHINX_URLS`` **must** be accompanied by its
   vendored inventory. Refresh them with:

   .. code:: console

      $ pixi run -e docs fetch-inventories

   Then commit whichever :bash:`*.inv` files have changed. The
   :bash:`ci-inventories.yml` workflow runs the same task monthly and raises a
   pull-request when an inventory has moved on.

Should every location for an inventory fail, say for a project added without a
vendored fallback, the :bash:`intersphinx_resilience` extension disables
``nitpicky`` mode for the remainder of the build, reporting the failure without
failing on it. The documentation is then built, but unresolved cross-references
go unreported, so treat a degraded build as a warning to refresh the
inventories rather than a pass.


.. _gv-developer-documentation-cross-references-tooltips:
.. _tippy-gv-developer-documentation-cross-references-tooltips:

:fa:`comments` Tooltips
~~~~~~~~~~~~~~~~~~~~~~~

:fa:`file-code` **Reference:**

- :bash:`docs/src/_static/js` :fa:`folder`
- :bash:`docs/src/conf.py`
- :bash:`tests/docs/test_tooltips.py`

A `sphinx-tippy`_ tooltip previews the target of a link without following it.
Which links are given one is settled twice over, by two ``conf.py`` settings
that behave quite differently:

.. table:: Tooltip Skip Settings
   :align: center
   :widths: 2 5

   +-------------------------------+---------------------------------------------------------------+
   | Setting                       | Description                                                   |
   +===============================+===============================================================+
   | ``tippy_skip_urls``           | Regular expressions matched against the ``href`` of a link    |
   |                               | as the tooltip is **generated**. A link skipped here has no   |
   |                               | tooltip in the payload of the page at all.                    |
   +-------------------------------+---------------------------------------------------------------+
   | ``tippy_skip_anchor_classes`` | Class names consulted in the browser as the tooltip is        |
   |                               | **attached**. A link skipped here still has a tooltip         |
   |                               | generated for it, and merely never has one shown.             |
   +-------------------------------+---------------------------------------------------------------+

.. attention::
   :class: dropdown, toggle-shown

   A ``tippy_skip_urls`` pattern is applied with :python:`re.match` against the
   ``href`` exactly as it was written into the page, which is bare between
   sibling pages (``clouds.html``) and directory-prefixed from anywhere else
   (``../generated/gallery/domain/clouds.html``). A pattern for one shape
   silently misses the other, so :bash:`conf.py` generates both, anchored at
   the end so that a deliberate ``tippy-gv-`` fragment may still opt its target
   back in.

.. attention::
   :class: dropdown, toggle-shown

   ``tippy_skip_anchor_classes`` **replaces** the extension defaults of
   ``headerlink`` and ``sd-stretched-link`` rather than extending them, so both
   must be restated alongside any addition. Dropping ``sd-stretched-link`` is
   what allows a ``sphinx-design`` card to raise a tooltip carrying the heading
   and opening paragraph of the page that it links to, since such a card is an
   anchor stretched over the whole card body.

Tooltips are skipped for the `sphinx-gallery`_ thumbnails, which render a
tooltip of their own that a second one would collide with, and for the
`sphinx-tags`_ badges, whose tooltip repeats the text of the badge that raised
it.

They are also skipped for every link to a bare ``gv-`` label. Each section
carries a ``tippy-gv-`` label too, on the same target, so a cross-reference
names that one instead, as the
:ref:`Tooltip References <tippy-gv-developer-checks-tooltip-references>` check
requires.

The ``tippy.js`` and ``popper`` runtime bundles are **vendored** in the
:bash:`docs/src/_static/js` directory, since the extension otherwise loads them
from a third-party ``CDN`` on every page, leaving a reader with no tooltips at
all when that host cannot be reached.

.. seealso::
   :class: dropdown, toggle-shown

   The :bash:`tests/docs/test_tooltips.py` unit tests hold all of the above in
   place, inspecting the built payload of each page for the static behaviour
   and driving a browser for the rest. See
   :ref:`tippy-gv-developer-testing-browser-tests` for further details.


.. _gv-developer-documentation-sphinx-directives:
.. _tippy-gv-developer-documentation-sphinx-directives:

:fa:`plug` Sphinx Directives
----------------------------

:fa:`file-code` **Reference:**

- :bash:`docs/src/_ext` :fa:`folder`
- :bash:`docs/src/conf.py`

The following custom ``sphinx`` `reStructuredText`_ (:bash:`rst`) directives
are available to documentation authors.

.. _gv-developer-documentation-sphinx-directives-readingtime:
.. _tippy-gv-developer-documentation-sphinx-directives-readingtime:

:fa:`toggle-off` :bash:`readingtime`
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Usage:

.. code:: console

   .. readingtime:: [<duration>|<wpm>]

Calculates an *estimated* reading time of an entire page based on the
number of words and a default *words-per-minute* reading heuristic for
technical documents.

The words are counted on the *parsed* page rather than in its source, so
directive names, option lines, link targets, comments and substitution
definitions do not inflate the estimate, and a body generated by another
directive is included in it. A substitution is counted where it expands,
once per use.

The default rate is ``150`` words-per-minute. :cite:t:`brysbaert-2019` puts
most adults between ``175`` and ``300`` words-per-minute on English
non-fiction, averaging ``238``; these pages are pitched below that band
because they alternate prose with code and output that a reader works through
line by line.

Accepts an optional ``<duration>`` reading time (in minutes), a literal
reading time to be quoted rather than calculated. Reach for it on a page whose
estimate is wrong for a reason the word count cannot see, such as a tutorial
whose reader stops to run every snippet. On a page the count gets right it is
a figure that has to be revised by hand every time the page changes.

The directive then creates a branded :bash:`readingtime` banner in-situ e.g.,

.. code:: console

   .. readingtime:: 5

Generates the banner:

.. readingtime:: 5

Alternatively, provide an optional *words-per-minute* to override
the directive default when calculating the reading time estimation e.g.,

.. code:: console

   .. readingtime:: 1000wpm

Generates the following banner, using ``1,000`` words-per-minute to calculate
the estimate to read this :ref:`tippy-gv-developer-documentation` page:

.. readingtime:: 1000wpm

.. note::
   :class: dropdown, toggle-shown

   A default *words-per-minute* value will always be used to generate a reading
   time for a directive with no arguments i.e., ``.. readingtime::``.

.. warning::
   :class: dropdown, toggle-shown

   Any other argument fails the build. Quietly falling back on the default
   would publish an estimate the author never asked for, and nothing would
   say that the argument had been misspelled.

Every page a reader reads start to finish opens with a banner, placed at column
zero after the title and before the first section heading. A page carries
exactly one. The two live examples above sit well below the first heading of
this page, which is what makes them demonstrations and not banners.

A page that is **navigated** rather than read carries none: the site root and
the section landing pages, the reference pages whose body a directive
generates, the release notes, the lookup tables
(:ref:`tippy-gv-reference-glossary`, :ref:`tippy-gv-reference-bindings`,
:ref:`tippy-gv-reference-environment` and :ref:`tippy-gv-reference-about`), and
:ref:`tippy-gv-developer-towncrier`, whose body is an include of a page that
carries the banner already. Putting a duration on a glossary invites a reader
to treat it as a chapter.

.. important::
   :class: dropdown, toggle-shown

   Those pages are named in ``EXEMPT`` in
   :bash:`tests/docs/test_readingtime_coverage.py`, each with the reason
   beside it, and the gate there holds every other page to the rule. It
   derives the pages it governs from :bash:`docs/src` rather than listing
   them, so a new page is covered from the day it lands. Adding one means
   adding the banner or adding the reason.


.. _gv-developer-documentation-theme:
.. _tippy-gv-developer-documentation-theme:

:fa:`palette` Theme
-------------------

:fa:`file-code` **Reference:**

- :bash:`docs/src/_static` :fa:`folder`
- :bash:`docs/src/conf.py`
- :bash:`tests/docs` :fa:`folder`

The documentation is rendered with `sphinx-book-theme`_, which is layered upon
`pydata-sphinx-theme`_. Note that ``sphinx-book-theme`` pins ``pydata-sphinx-theme``
to an **exact** version, so the pair of them only ever move together.

.. attention::
   :class: dropdown, toggle-shown

   :bash:`docs/src/_static/sidebar_toggle.js` is a **workaround**, not a feature.

   ``sphinx-book-theme`` renders a second primary and secondary sidebar toggle and
   hides the ``pydata-sphinx-theme`` pair, yet both themes bind their handlers to
   the **first** match i.e., the hidden one. That leaves the visible buttons inert
   and both sidebars unreachable on a narrow viewport. The shim forwards clicks to
   the bound button of each pair, and self-retires once only one button remains.

   It also closes the primary dialog at :python:`(min-width: 992px)`, since the
   dialog inherits the classes of the sidebar, and therefore its wide-viewport
   collapsed state, which would otherwise strand the dialog open but invisible over
   a page that it blocks.

   The two halves retire on different schedules, so **re-check both on every theme
   bump**.

The theme chrome is assembled in the browser and so is beyond the reach of the
:ref:`tippy-gv-developer-testing-image-tests`, which compare ``pyvista`` scenes
rather than page furniture. It is instead covered by the
:ref:`tippy-gv-developer-testing-browser-tests`, which exercise both sidebars
either side of the ``992`` pixel theme breakpoint, and across a resize through it.


.. _gv-developer-documentation-pixi-workflow:
.. _tippy-gv-developer-documentation-pixi-workflow:

:fa:`lines-leaning` Pixi Workflow
---------------------------------

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`

.. admonition:: Pixi Environment

   Documentation ``pixi`` :term:`tasks <Task>` are available in the
   :guilabel:`docs`, :guilabel:`geovista` and :guilabel:`py3xx` variant of
   those ``pixi`` environments e.g., :guilabel:`geovista-py313`. See
   :ref:`tippy-gv-developer-packaging` for further details.

The documentation may be built and rendered using
`pixi run <https://pixi.prefix.dev/latest/reference/cli/pixi/run/>`__ tasks, all of
which **do not** require to be executed from within the :bash:`docs` root directory, unlike
the above :ref:`tippy-gv-developer-documentation-building` ``make`` command tasks e.g.,

.. code:: console

   $ pixi run <pixi-task>

.. table:: Pixi Tasks
   :align: center
   :widths: 1 3

   +----------------------------------------+-------------------------------------------------------------------------------------+
   | Pixi Task                              | Description                                                                         |
   +========================================+=====================================================================================+
   | :guilabel:`clean`                      | Purge all `sphinx-autoapi`_, `sphinx-gallery`_, `sphinx-tags`_, carousel, and       |
   |                                        | other `sphinx-build`_ artifacts.                                                    |
   +----------------------------------------+-------------------------------------------------------------------------------------+
   | :guilabel:`clean-all`                  | Perform both the :guilabel:`clean` and :guilabel:`clean-cache` tasks.               |
   +----------------------------------------+-------------------------------------------------------------------------------------+
   | :guilabel:`clean-cache`                | Purge the `myst-nb`_ Jupyter cache. See `myst-nb configuration`_                    |
   |                                        | for further details.                                                                |
   +----------------------------------------+-------------------------------------------------------------------------------------+
   | :guilabel:`doctest`                    | Execute `sphinx.ext.doctest`_ to test code snippets within the documentation.       |
   |                                        |                                                                                     |
   |                                        | Note that the :guilabel:`clean` task is called prior to running this task.          |
   +----------------------------------------+-------------------------------------------------------------------------------------+
   | :guilabel:`fetch-inventories`          | Refresh the vendored `intersphinx`_ fallback inventories in the                     |
   |                                        | :bash:`docs/src/_inventory` directory. See                                          |
   |                                        | :ref:`tippy-gv-developer-documentation-cross-references-intersphinx`.               |
   +----------------------------------------+-------------------------------------------------------------------------------------+
   | :guilabel:`make`                       | Build the documentation using ``html-noplot`` by default. Pass either ``html``,     |
   |                                        | ``html-docstring``, ``html-docstring-inline``, ``html-gallery``, ``html-inline``    |
   |                                        | or ``html-tutorial`` as an argument to override the default ``html-noplot``         |
   |                                        | behaviour.                                                                          |
   |                                        |                                                                                     |
   |                                        | Note that the :guilabel:`clean` task is called prior to running this task.          |
   +----------------------------------------+-------------------------------------------------------------------------------------+
   | :guilabel:`serve-html`                 | Build the documentation using ``html-noplot`` by default and start a local          |
   |                                        | ``HTTP`` server on port ``11000`` to view the rendered documentation. This is       |
   |                                        | necessary in order to support interactive scenes. Pass either ``html``,             |
   |                                        | ``html-docstring``, ``html-docstring-inline``, ``html-gallery``, ``html-inline``    |
   |                                        | or ``html-tutorial`` as an argument to override the default ``html-noplot``         |
   |                                        | behaviour.                                                                          |
   |                                        |                                                                                     |
   |                                        | Note that the :guilabel:`clean` and :guilabel:`make` tasks are called prior to      |
   |                                        | running this task.                                                                  |
   +----------------------------------------+-------------------------------------------------------------------------------------+
   | :guilabel:`tests-docs`                 | Perform documentation image tests of ``pyvista-plot`` directive static scenes e.g., |
   |                                        |                                                                                     |
   |                                        | .. code:: console                                                                   |
   |                                        |                                                                                     |
   |                                        |    $ pixi run tests-docs                                                            |
   |                                        |                                                                                     |
   |                                        | This task calls :bash:`pytest --doc_mode` to perform the documentation image tests  |
   |                                        | using the `pytest-pyvista`_ plugin. Refer to the :toml:`[tool.pytest.ini_options]`  |
   |                                        | table entry in the :bash:`pyproject.toml` manifest for default configuration        |
   |                                        | options.                                                                            |
   |                                        |                                                                                     |
   |                                        | Note that the :guilabel:`tests-clean`, :guilabel:`download` and :guilabel:`make`    |
   |                                        | tasks are called prior to running this task. See                                    |
   |                                        | :ref:`Packaging <tippy-gv-developer-packaging-pixi-tasks>` for further details.     |
   |                                        |                                                                                     |
   |                                        | This task is only available in the :guilabel:`geovista` and                         |
   |                                        | :guilabel:`geovista-py3xx` environments.                                            |
   |                                        |                                                                                     |
   |                                        | .. note::                                                                           |
   |                                        |    :class: dropdown                                                                 |
   |                                        |                                                                                     |
   |                                        |    Failed image tests are captured via the ``pytest-pyvista`` plugin option         |
   |                                        |    ``--failed_image_dir`` within the :bash:`test_images_failed` directory for       |
   |                                        |    analysis and investigation.                                                      |
   +----------------------------------------+-------------------------------------------------------------------------------------+
   | :guilabel:`tests-docs-browser`         | Perform browser tests of the documentation theme chrome e.g.,                       |
   |                                        |                                                                                     |
   |                                        | .. code:: console                                                                   |
   |                                        |                                                                                     |
   |                                        |    $ pixi run tests-docs-browser                                                    |
   |                                        |                                                                                     |
   |                                        | This task calls :bash:`pytest tests/docs` to drive a headless ``chromium`` browser  |
   |                                        | over the built documentation using `playwright`_.                                   |
   |                                        |                                                                                     |
   |                                        | Accepts a documentation build target as an optional argument, which is              |
   |                                        | built first. Defaults to ``html-noplot`` e.g.,                                      |
   |                                        |                                                                                     |
   |                                        | .. code:: console                                                                   |
   |                                        |                                                                                     |
   |                                        |    $ pixi run tests-docs-browser html-gallery                                       |
   |                                        |                                                                                     |
   |                                        | A non-empty second argument passes ``--browser-strict``, which fails rather than    |
   |                                        | skips a test whose prerequisite is missing. The tests run in parallel, one worker   |
   |                                        | per CPU core, each launching its own browser over the one build. The optional third |
   |                                        | argument is the number of workers, where ``0`` runs them serially in a single       |
   |                                        | process e.g.,                                                                       |
   |                                        |                                                                                     |
   |                                        | .. code:: console                                                                   |
   |                                        |                                                                                     |
   |                                        |    $ pixi run tests-docs-browser html-noplot "" 0                                   |
   |                                        |                                                                                     |
   |                                        | Note that the :guilabel:`make` task is called prior to running this task.           |
   |                                        |                                                                                     |
   |                                        | This task is only available in the :guilabel:`geovista` and                         |
   |                                        | :guilabel:`geovista-py3xx` environments. See                                        |
   |                                        | :ref:`Testing <tippy-gv-developer-testing-browser-tests>` for further               |
   |                                        | details.                                                                            |
   |                                        |                                                                                     |
   |                                        | .. attention::                                                                      |
   |                                        |    :class: dropdown                                                                 |
   |                                        |                                                                                     |
   |                                        |    The default ``html-noplot`` target sets :python:`plot_gallery = False`,          |
   |                                        |    which leaves the gallery carousel with nothing to render, so the                 |
   |                                        |    carousel tests skip. Only ``html-gallery``, or another plotting                  |
   |                                        |    target, covers them.                                                             |
   |                                        |                                                                                     |
   +----------------------------------------+-------------------------------------------------------------------------------------+
   | :guilabel:`tests-docs-browser-install` | Install the ``chromium`` browser required by the                                    |
   |                                        | :guilabel:`tests-docs-browser` task e.g.,                                           |
   |                                        |                                                                                     |
   |                                        | .. code:: console                                                                   |
   |                                        |                                                                                     |
   |                                        |    $ pixi run tests-docs-browser-install                                            |
   |                                        |                                                                                     |
   |                                        | This is a one-off, as `playwright`_ manages the browser separately from             |
   |                                        | its ``python`` bindings.                                                            |
   |                                        |                                                                                     |
   |                                        | This task is only available in the :guilabel:`geovista` and                         |
   |                                        | :guilabel:`geovista-py3xx` environments.                                            |
   +----------------------------------------+-------------------------------------------------------------------------------------+

.. tip::
   :class: dropdown, toggle-shown

   Apply the ``--frozen`` option to avoid `pixi`_ checking and updating the :bash:`pixi.lock` file.

   E.g., To only build the ``Gallery`` examples and serve the rendered documentation:

   .. code:: console

      $ pixi run --frozen serve-html html-gallery


.. _gv-developer-documentation-tagging:
.. _tippy-gv-developer-documentation-tagging:

:fa:`tags` Tagging
------------------

:fa:`file-code` **Reference:**

- :bash:`docs/src/conf.py`

Themed content :ref:`tippy-gv-tagoverview` are supported using `sphinx-tags`_.

Tags provide a simple and intuitive way to group and filter content, improving
discoverability and browsing. This allows users to easily explore or quickly
find related topics and content.

:ref:`Gallery Examples <tippy-gv-examples>` must contain one or more content
tags using the ``tags`` directive to highlight noteworthy topics demonstrated
within the example e.g.,

.. code:: rst

    .. tags::

       component: manifold, filter: contour

A tag consists of a lower-case ``category: topic`` pair, where:

* ``category`` is a domain area of interest,
* ``topic`` is a specific subject within that domain, and
* a colon (``:``) separates each of the above tag components

Single word tags are preferred. However, consider using a hyphen (``-``) to
separate a multi-word ``category`` or ``topic`` within a tag e.g.,
``data-type: point-cloud``.

Endeavour to group tags of the same ``category`` on the same line, ordered
alphabetically by ``topic``. Note that multiple tags must be separated by a
comma (``,``).

Tags may span multiple contiguous lines, ordered alphabetically by ``category``
e.g.,

.. code:: rst

   .. tags::

      component: coastlines, component: manifold, component: texture,
      filter: threshold,
      render: camera, render: subplots,
      sample: unstructured,
      style: opacity

.. table:: Content Tags
   :align: center
   :widths: 1 2 2

   +------------------------+----------------------------------------------------+------------------------------------------------+
   | Category               | Topic                                              | Description                                    |
   +========================+====================================================+================================================+
   | :guilabel:`component`  | ``coastlines``, ``graticule``, ``manifold``,       | Content that demonstrates the use of a         |
   |                        | ``texture``, ``vectors``                           | specific feature.                              |
   +------------------------+----------------------------------------------------+------------------------------------------------+
   | :guilabel:`domain`     | ``meteorology``, ``oceanography``, ``orography``,  | Content that is relevant to a specific         |
   |                        | ``seismology``, ``volcanology``                    | scientific domain or discipline.               |
   +------------------------+----------------------------------------------------+------------------------------------------------+
   | :guilabel:`filter`     | ``cast``, ``contour``, ``extrude``, ``glyph``,     | Content that demonstrates the use of           |
   |                        | ``threshold``, ``triangulate``, ``warp``           | specific `filtering`_ techniques.              |
   +------------------------+----------------------------------------------------+------------------------------------------------+
   | :guilabel:`load`       | ``curvilinear``, ``geotiff``, ``grid``,            | Demonstrates use of the :mod:`geovista.bridge` |
   |                        | ``points``, ``rectilinear``, ``unstructured``,     | to load various types of geospatial data.      |
   |                        | ``vectors``                                        |                                                |
   +------------------------+----------------------------------------------------+------------------------------------------------+
   | :guilabel:`plot`       | ``anti-aliasing``, ``camera``, ``log-scale``       | Content that showcases various `plotting`_     |
   |                        | ``subplots``                                       | techniques.                                    |
   +------------------------+----------------------------------------------------+------------------------------------------------+
   | :guilabel:`projection` | ``crs``, ``transform``                             | Content that demonstrates the use of           |
   |                        |                                                    | geospatial projections or transformations.     |
   +------------------------+----------------------------------------------------+------------------------------------------------+
   | :guilabel:`resolution` | ``high``                                           | Content using high-resolution or high-volume   |
   |                        |                                                    | geospatial data.                               |
   +------------------------+----------------------------------------------------+------------------------------------------------+
   | :guilabel:`sample`     | ``curvilinear``, ``geotiff``, ``grid``,            | Content that leverages the convenience of      |
   |                        | ``points``, ``rectilinear``, ``unstructured``,     | pre-canned geospatial sample data available    |
   |                        | ``vectors``                                        | from the :mod:`geovista.pantry`.               |
   +------------------------+----------------------------------------------------+------------------------------------------------+
   | :guilabel:`style`      | ``colormap``, ``lighting``, ``opacity``,           | Content that includes customization of         |
   |                        | ``shading``                                        | various render styles and aesthetics.          |
   +------------------------+----------------------------------------------------+------------------------------------------------+
   | :guilabel:`widget`     | ``checkbox``, ``logo``, ``north-arrow``            | Content that demonstrates the use of           |
   |                        |                                                    | interactive `widgets`_.                        |
   +------------------------+----------------------------------------------------+------------------------------------------------+

.. note::
   :class: dropdown, toggle-shown

   Experimental features may be tagged with :bdg-warning:`experimental 🧪`


.. _gv-developer-documentation-references:
.. _tippy-gv-developer-documentation-references:

:fa:`quote-left` References
---------------------------

.. comment

   ⚠️ the works this page cites, kept out of the community publications list
   on the "About" page by the "internal" keyword in "docs/src/refs.bib", and
   filtered to this page's citations, as other pages cite "internal" works too


.. bibliography::
   :filter: docname in docnames


.. comment

   🔗 URL resources in alphabetical order:


.. _Builds: https://app.readthedocs.org/projects/geovista/builds/
.. _CC0-1.0: https://www.svgrepo.com/page/licensing/#CC0
.. _CPY001: https://docs.astral.sh/ruff/rules/missing-copyright-notice/
.. _Creative Commons Attribution 4.0 International License: https://creativecommons.org/licenses/by/4.0/
.. _Earth Grid Symbol SVG Vector: https://www.svgrepo.com/svg/52614/earth-grid-symbol
.. _Font Awesome: https://fontawesome.com/
.. _GNU make: https://www.gnu.org/software/make/
.. _JSON Endpoint Response: https://shields.io/badges/endpoint-badge
.. _Jupyter Notebooks: https://jupyter.org/
.. _Katsushika Hokusai: https://en.wikipedia.org/wiki/Hokusai
.. _La Machine Company: https://www.dafont.com/la-machine-company.font
.. _ReadtheDocs: https://app.readthedocs.org/projects/geovista/
.. _The Great Wave off Kanagawa: https://en.wikipedia.org/wiki/The_Great_Wave_off_Kanagawa
.. _Versions: https://app.readthedocs.org/projects/geovista/
.. _ci-docs.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-docs.yml
.. _ci-floors.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-floors.yml
.. _ci-inventories.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-inventories.yml
.. _ci-tests-docs.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-tests-docs.yml
.. _filtering: https://docs.pyvista.org/examples/01-filter/
.. _include directive: https://docutils.sourceforge.io/docs/ref/rst/directives.html#include
.. _intersphinx: https://www.sphinx-doc.org/en/master/usage/extensions/intersphinx.html
.. _myst-nb configuration: https://myst-nb.readthedocs.io/en/latest/configuration.html
.. _playwright: https://playwright.dev/python/
.. _plotting: https://docs.pyvista.org/examples/02-plot/#
.. _pydata-sphinx-theme: https://pydata-sphinx-theme.readthedocs.io/en/stable/
.. _.readthedocs.yml: https://github.com/bjlittle/geovista/blob/main/.readthedocs.yml
.. _shields.io: https://shields.io/
.. _single preview rule: https://docs.astral.sh/ruff/preview/#selecting-single-preview-rules
.. _sphinx linkcheck builder: https://www.sphinx-doc.org/en/master/usage/builders/index.html#sphinx.builders.linkcheck.CheckExternalLinksBuilder
.. _sphinx-book-theme: https://sphinx-book-theme.readthedocs.io/en/stable/
.. _tephpy title style: https://tephpy.readthedocs.io/en/latest/developer/docs-style.html#title-style
.. _ukiyo-e: https://en.wikipedia.org/wiki/Ukiyo-e
.. _widgets: https://docs.pyvista.org/examples/03-widgets/
