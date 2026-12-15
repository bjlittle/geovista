.. include:: ../common.txt

.. _gv-developer-packaging:
.. _tippy-gv-developer-packaging:

:fa:`box-archive` Packaging
===========================

.. readingtime::

.. |Pixi| image:: https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/prefix-dev/pixi/main/assets/badge/v0.json
   :target: https://pixi.prefix.dev
.. |SPEC0| image:: https://img.shields.io/badge/SPEC-0-green?labelColor=%23004811&color=%235CA038
   :target: https://scientific-python.org/specs/spec-0000/

|Pixi| |SPEC0|

.. image:: ../_static/images/pixi-banner.svg
   :align: center
   :target: https://pixi.prefix.dev
   :alt: Pixi

.. raw:: html

   <hr>

.. note::
   :class: margin, dropdown, toggle-shown

   We follow *Scientific Python Ecosystem Coordination* (`SPEC`_)
   recommendation for *Minimum Supported Dependencies* (`SPEC 0`_), and
   typically support the latest **2-3** distributions of ``python``.

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`

Package management is orchestrated and performed by `pixi`_. It needs ``pixi``
0.84.2 or later, as :toml:`requires-pixi` in the :toml:`[tool.pixi.workspace]`
table declares, since an older one misreads the :bash:`pixi.lock` file. An older
``pixi`` stops with an error naming that version, and :bash:`pixi self-update`
installs a newer one.

Our ``pixi`` :term:`environments <Environment>`, :term:`features <Feature>`,
and :term:`tasks <Task>` are defined within the :bash:`pyproject.toml` manifest.

``pixi`` offers `fast`_, reproducible, cross-platform environment management that
enables us to `resolve`_ and provision robust, consistent environments
blended with packages from both ``conda`` and ``PyPI`` ecosystems.

We offer several similar **collections** of ``pixi`` environments for each
supported distribution of ``python``. Each environment within a collection belongs
to the same `solve-group`_ i.e., environments within the **same** solve-group
have their **dependencies resolved at the same time**, which means that all
those environments share the exact same dependencies but may also include
additional dependencies compatible within the solve-group.

.. tip::
   :class: dropdown, toggle-shown

   We've adopted the following format convention to help clarify each type of
   ``pixi`` component:

   - :guilabel:`environment-name`
   - ``{feature-name}``
   - ``task-name``
   - :guilabel:`&s&o&l&v&e&-&g&r&o&u&p&-&n&a&m&e`


.. _gv-developer-packaging-pixi-solve-groups:
.. _tippy-gv-developer-packaging-pixi-solve-groups:

:fa:`group-arrows-rotate` Pixi Solve-Groups
-------------------------------------------

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`

Our ``pixi`` **environments** are organized into collections by `solve-group`_.
See the :toml:`[tool.pixi.environments]` table defined in the :bash:`pyproject.toml`
manifest.

The **primary** solve-group is called :guilabel:`&d&e&f&a&u&l&t` and will always
contain the **latest** supported distribution of ``python``. This is denoted by
the ``{py}`` feature which represents the **latest** distribution of ``python``
as recommended by `SPEC 0`_.

.. table:: Pixi :guilabel:`&d&e&f&a&u&l&t` Solve-Group
   :align: center
   :widths: 1 2 5

   +----------------------+-----------------------------+--------------------------------------------------+
   | Environment          | Features                    | Description                                      |
   +======================+=============================+==================================================+
   | :guilabel:`default`  | ``{default}``, ``{py}``     | This environment contains the **core**           |
   |                      |                             | dependencies of ``geovista`` along with the      |
   |                      |                             | **latest** supported distribution of ``python``. |
   |                      |                             | See the :toml:`[tool.pixi.dependencies]` table   |
   |                      |                             | in the :bash:`pyproject.toml` manifest.          |
   +----------------------+-----------------------------+--------------------------------------------------+
   | :guilabel:`devs`     | ``{default}``, ``{devs}``,  | As per the :guilabel:`default` environment plus  |
   |                      | ``{py}``                    | additional **development** dependencies.         |
   +----------------------+-----------------------------+--------------------------------------------------+
   | :guilabel:`docs`     | ``{default}``, ``{devs}``,  | As per the :guilabel:`devs` environment plus     |
   |                      | ``{docs}``, ``{py}``        | additional **documentation** dependencies.       |
   +----------------------+-----------------------------+--------------------------------------------------+
   | :guilabel:`geovista` | ``{default}``, ``{devs}``,  | This environment is the **union** of all         |
   |                      | ``{docs}``, ``{geovista}``, | environments in the :guilabel:`&d&e&f&a&u&l&t`   |
   |                      | ``{py}``, ``{test}``        | solve-group.                                     |
   +----------------------+-----------------------------+--------------------------------------------------+
   | :guilabel:`test`     | ``{default}``, ``{devs}``,  | As per the :guilabel:`devs` environment plus     |
   |                      | ``{py}``, ``{test}``        | additional **test** dependencies.                |
   +----------------------+-----------------------------+--------------------------------------------------+

.. seealso::
   :class: dropdown, toggle-shown

   The :bash:`pixi info` command provides key information about the system, environments,
   solve-groups, dependencies and tasks in the workspace.

Given the above :guilabel:`&d&e&f&a&u&l&t` solve-group we have the following
inheritance relationship between its environments:

.. mermaid::
   :align: center
   :caption: Environment Hierarchy for :guilabel:`&d&e&f&a&u&l&t` Solve-Group
   :config: {"theme": "base", "themeVariables": {"lineColor": "#F8B229", "nodeBorder": "#2569E9", "primaryColor": "#DCE7FC", "secondaryColor": "#F4DDFF"}, "flowchart": {"useMaxWidth": false}}

   graph LR
      default(["`**default**`"])
      devs(["`**devs**`"])
      docs(["`**docs**`"])
      test(["`**test**`"])
      geovista(["`**geovista**`"])
      default -. "`*core*`" .-> devs
      devs ---> docs
      devs ---> test
      docs ---> geovista
      test ---> geovista

.. note::
   :class: dropdown, toggle-shown

   As its name suggests, the :guilabel:`default` environment is used
   **by default** when no explicit environment name is specified to ``pixi``.
   e.g., the :bash:`pixi shell` command starts a shell with the :guilabel:`default`
   environment activated, whereas the :bash:`pixi shell -e devs` command will
   activate the :guilabel:`devs` environment instead.

Several **secondary** solve-groups are available, each of which are named
after the distribution of ``python`` that they support e.g., :guilabel:`&p&y&3&1&3`.

The number of different ``python`` distribution solve-groups on offer at any
given time is dictated by `SPEC 0`_.

The generic :guilabel:`&p&y&3&x&x` solve-group is used here as a convenience to
represent each of the different ``python`` distribution solve-groups available,
all of which are **identical** in structure and content apart from the specific
distribution of ``python`` that they support.

Also note that each :guilabel:`&p&y&3&x&x` solve-group will always contain the
similarly named ``{py3xx}`` feature e.g., the :guilabel:`&p&y&3&1&3` solve-group
will contain the ``{py313}`` feature which in turn defines the ``python=3.13``
dependency to be included in all ``py313`` environments.

.. table:: Pixi :guilabel:`&p&y&3&x&x` Solve-Groups
   :align: center
   :widths: 2 2 6

   +----------------------------+-----------------------------+-----------------------------------------------+
   | Environment                | Feature                     | Description                                   |
   +============================+=============================+===============================================+
   | :guilabel:`devs-py3xx`     | ``{default}``, ``{devs}``,  | As per the :guilabel:`py3xx` environment      |
   |                            | ``{py3xx}``                 | plus additional **development** dependencies. |
   +----------------------------+-----------------------------+-----------------------------------------------+
   | :guilabel:`docs-py3xx`     | ``{default}``, ``{devs}``,  | As per the :guilabel:`devs-py3xx` environment |
   |                            | ``{docs}`` , ``{py3xx}``    | plus additional **documentation**             |
   |                            |                             | dependencies.                                 |
   +----------------------------+-----------------------------+-----------------------------------------------+
   | :guilabel:`geovista-py3xx` | ``{default}``, ``{devs}``,  | This environment is the **union** of all      |
   |                            | ``{docs}``, ``{geovista}``, | environments in the same                      |
   |                            | ``{py3xx}``, ``{test}``     | :guilabel:`&p&y&3&x&x` solve-group.           |
   +----------------------------+-----------------------------+-----------------------------------------------+
   | :guilabel:`py3xx`          | ``{default}``, ``{py3xx}``  | This environment contains the **core**        |
   |                            |                             | dependencies of ``geovista`` along with       |
   |                            |                             | ``python`` distribution ``py3xx`` e.g.,       |
   |                            |                             | ``py313``.                                    |
   +----------------------------+-----------------------------+-----------------------------------------------+
   | :guilabel:`test-py3xx`     | ``{default}``, ``{devs}``,  | As per the :guilabel:`devs-py3xx` environment |
   |                            | ``{py3xx}``, ``{test}``     | plus additional **test** dependencies.        |
   +----------------------------+-----------------------------+-----------------------------------------------+

.. attention::
   :class: dropdown

   The generic :guilabel:`&p&y&3&x&x` solve-group does **not** exist, neither does
   the generic ``{py3xx}`` feature.

Given the above :guilabel:`&p&y&3&x&x` solve-group we have the following
inheritance relationship between its environments:

.. mermaid::
   :align: center
   :caption: Environment Hierarchy for :guilabel:`&p&y&3&x&x` Solve-Group
   :config: {"theme": "base", "themeVariables": {"lineColor": "#F8B229", "nodeBorder": "#2569E9", "primaryColor": "#DCE7FC", "secondaryColor": "#F4DDFF"}, "flowchart": {"useMaxWidth": false}}

   graph LR
      py3xx(["`**py3xx**`"])
      devs(["`**devs-py3xx**`"])
      docs(["`**docs-py3xx**`"])
      test(["`**test-py3xx**`"])
      geovista(["`**geovista-py3xx**`"])
      py3xx --> |"`*core*`"| devs
      devs --> docs
      devs --> test
      docs --> geovista
      test --> geovista

Two environments belong to no solve-group at all. The :guilabel:`floors` and
:guilabel:`floors-docs` environments resolve each **direct** dependency at the
**lowest** release its floor admits, and each transitive dependency at its
newest, against the **oldest** supported distribution of ``python``. The
``tests floors`` check of the :ref:`tippy-gv-developer-testing-continuous-integration`
runs the suite in :guilabel:`floors`, which tests the minimum versions of the
``pixi`` dependencies that the suite needs, and the weekly
:ref:`build of the documentation at its floors <tippy-gv-developer-documentation-continuous-integration>`
runs in :guilabel:`floors-docs` (floors spec §4.1).

.. table:: Pixi Floors Environments
   :align: center
   :widths: 2 2 6

   +-------------------------+-----------------------------+-----------------------------------------------+
   | Environment             | Features                    | Description                                   |
   +=========================+=============================+===============================================+
   | :guilabel:`floors`      | ``{default}``, ``{devs}``,  | As per the :guilabel:`test-py3xx` environment |
   |                         | ``{py3xx}``, ``{test}``     | for the **oldest** ``{py3xx}`` feature, with  |
   |                         |                             | each direct dependency solved at its floor.   |
   +-------------------------+-----------------------------+-----------------------------------------------+
   | :guilabel:`floors-docs` | ``{default}``, ``{devs}``,  | As per the :guilabel:`docs` environment for   |
   |                         | ``{docs}``, ``{py3xx}``     | the **oldest** ``{py3xx}`` feature, with each |
   |                         |                             | direct dependency solved at its floor.        |
   +-------------------------+-----------------------------+-----------------------------------------------+

Each declares :toml:`solve-strategy = "lowest-direct"` and no solve-group, since a
group shared with environments solved at their newest would solve it with them.
Each is locked in :bash:`pixi.lock` like any other. Raising a floor above the
version locked makes ``pixi lock`` re-solve it, but lowering one does not, since
the version locked still satisfies the floor, so follow a lowered floor with
:bash:`pixi update --environment floors <package>`, or ``floors-docs`` for a floor
of the documentation. The weekly ``pixi update`` of the `ci-locks.yml`_ workflow
moves only their transitive dependencies. Where two floors cannot be resolved
together, the solve lifts one above its floor rather than failing, and the lock
shows the version it was lifted to.


:fa:`gears` Pixi Features
-------------------------

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`

A ``pixi`` :term:`environment <Environment>` is defined by combining one or
more :term:`features <Feature>`. For further details see this ``pixi`` `tutorial`_
on how to create and use features in a multi-environment scenario.

Our features are defined under the :toml:`[tool.pixi.feature]` tables in the
:bash:`pyproject.toml` manifest.

Each named `feature table`_ e.g., :toml:`[tool.pixi.feature.devs]`, may contain
various fields, such as :toml:`dependencies`, :toml:`pypi-dependencies`,
:toml:`pypi-options`, :toml:`system-requirements`, :toml:`activation`, :toml:`platforms`,
:toml:`channels`, :toml:`channel-priority`, :toml:`target` and :toml:`tasks`.

.. table:: Pixi Features
   :align: center
   :widths: 1 2 6

   +----------------+---------------------------------------+----------------------------------------------------+
   | Feature        | TOML Table                            | Description                                        |
   +================+=======================================+====================================================+
   | ``{default}``  | :toml:`[tool.pixi.dependencies]`      | This feature is used to define the **core**        |
   |                |                                       | :toml:`dependencies` and :toml:`tasks` of          |
   |                |                                       | ``geovista``. Note that the ``{default}`` feature  |
   |                |                                       | is `automatically included`_ in all environments   |
   |                |                                       | by ``pixi``.                                       |
   +----------------+---------------------------------------+----------------------------------------------------+
   | ``{devs}``     | :toml:`[tool.pixi.feature.devs]`      | This feature is used to define the **development** |
   |                |                                       | :toml:`dependencies` and                           |
   |                |                                       | :toml:`pypi-dependencies`. Note that an            |
   |                |                                       | **editable** install of ``geovista`` is performed  |
   |                |                                       | by the ``{devs}`` feature.                         |
   +----------------+---------------------------------------+----------------------------------------------------+
   | ``{docs}``     | :toml:`[tool.pixi.feature.docs]`      | This feature is used to define the                 |
   |                |                                       | **documentation** :toml:`dependencies`,            |
   |                |                                       | :toml:`pypi-dependencies` and :toml:`tasks`.       |
   +----------------+---------------------------------------+----------------------------------------------------+
   | ``{geovista}`` | :toml:`[tool.pixi.feature.geovista]`  | This feature is only used to define :toml:`tasks`. |
   +----------------+---------------------------------------+----------------------------------------------------+
   | ``{py3xx}``    | :toml:`[tools.pixi.feature.py3xx]`    | This feature is used to explicitly define the      |
   |                |                                       | distribution of ``python`` supported e.g.,         |
   |                |                                       | ``py313``. Note that the :toml:`dependencies` of   |
   |                |                                       | this feature additionally includes the ``pip``     |
   |                |                                       | package. The number of different ``python``        |
   |                |                                       | distributions supported is governed by             |
   |                |                                       | `SPEC 0`_.                                         |
   +----------------+---------------------------------------+----------------------------------------------------+
   | ``{test}``     | :toml:`[tool.pixi.feature.test]`      | This feature is used to define the **test**        |
   |                |                                       | :toml:`dependencies`, :toml:`pypi-dependencies`    |
   |                |                                       | and :toml:`tasks`.                                 |
   +----------------+---------------------------------------+----------------------------------------------------+


.. _gv-developer-packaging-pixi-tasks:
.. _tippy-gv-developer-packaging-pixi-tasks:

:fa:`clapperboard` Pixi Tasks
-----------------------------

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`

A ``pixi`` :term:`task <Task>` is a custom `cross-platform workflow command`_
that is defined as part of a :term:`feature <Feature>` within an
:term:`environment <Environment>`.

All our tasks are defined within the :bash:`pyproject.toml` manifest.

Tasks expose a convenient and easy to use entry-point to commands that allow
streamlined and automated custom workflows.

The following tasks are defined for each of our features:

.. table:: Pixi Tasks
   :align: center
   :widths: 1 1 6

   +----------------+--------------------------------+---------------------------------------------------------------------------------------+
   | Feature        | Task                           | Description                                                                           |
   +================+================================+=======================================================================================+
   | ``{default}``  | ``download``                   | Download and cache offline assets.                                                    |
   |                |                                |                                                                                       |
   |                |                                | This task calls the :ref:`tippy-gv-reference-cli-download` command. Provide optional  |
   |                |                                | argument ``all``, ``clean``, ``doc-images``, ``dry-run``, ``images``, ``list``,       |
   |                |                                | ``natural-earth``, ``operational``, ``pantry``, ``rasters``, ``unit-images`` or       |
   |                |                                | ``verify``. Defaults to ``all`` e.g.,                                                 |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run download operational                                                    |
   |                |                                |                                                                                       |
   +----------------+--------------------------------+---------------------------------------------------------------------------------------+
   | ``{docs}``     | ``clean``                      | Purge all `sphinx-autoapi`_, `sphinx-gallery`_ `sphinx-tags`_, carousel, and other    |
   |                |                                | `sphinx-build`_ artifacts e.g.,                                                       |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run clean                                                                   |
   |                |                                |                                                                                       |
   |                |                                | This task is an alias for the :bash:`make clean` command.                             |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``clean-all``                  | Perform both the ``clean`` and ``clean-cache`` tasks e.g.,                            |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run clean-all                                                               |
   |                |                                |                                                                                       |
   |                |                                | This task is an alias for the :bash:`make clean-all` command.                         |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``clean-cache``                | Purge the `myst-nb`_ Jupyter cache. See `myst-nb configuration`_ for further details  |
   |                |                                | e.g.,                                                                                 |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run clean-cache                                                             |
   |                |                                |                                                                                       |
   |                |                                | This task is an alias for the :bash:`make clean-cache` command.                       |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``doctest``                    | Execute `sphinx.ext.doctest`_ to test code snippets within the documentation i.e.,    |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run doctest                                                                 |
   |                |                                |                                                                                       |
   |                |                                | Note that the ``clean`` task is called prior to running this task.                    |
   |                |                                |                                                                                       |
   |                |                                | This task is an alias for the :bash:`make doctest` command.                           |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``fetch-inventories``          | Refresh the vendored `intersphinx`_ fallback inventories e.g.,                        |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run fetch-inventories                                                       |
   |                |                                |                                                                                       |
   |                |                                | Each inventory is the local fallback consulted only when its remote counterpart       |
   |                |                                | cannot be reached. See                                                                |
   |                |                                | :ref:`tippy-gv-developer-documentation-cross-references-intersphinx`.                 |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``make``                       | Build the documentation.                                                              |
   |                |                                |                                                                                       |
   |                |                                | Provide optional argument ``html``, ``html-docstring``, ``html-docstring-inline``,    |
   |                |                                | ``html-gallery``, ``html-inline`` or ``html-noplot``. Defaults to ``html-noplot``     |
   |                |                                | e.g.,                                                                                 |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run make html-gallery                                                       |
   |                |                                |                                                                                       |
   |                |                                | Note that the ``clean`` task is called prior to running this task.                    |
   |                |                                |                                                                                       |
   |                |                                | This task is an alias for the :bash:`make` command.                                   |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``serve-html``                 | Build the documentation and start a local ``HTTP`` server on port ``11000`` to view   |
   |                |                                | the rendered documentation. This is necessary in order to support interactive scenes. |
   |                |                                |                                                                                       |
   |                |                                | Note that the ``clean`` and ``make`` tasks are called prior to running this task.     |
   |                |                                |                                                                                       |
   |                |                                | Defaults to passing ``html-noplot`` to the ``make`` task. Override this behaviour by  |
   |                |                                | providing an alternative optional argument as per the ``make`` task e.g.,             |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run serve-html html                                                         |
   |                |                                |                                                                                       |
   |                |                                | This task is an alias for the :bash:`make serve-html` command.                        |
   +----------------+--------------------------------+---------------------------------------------------------------------------------------+
   | ``{fuzz}``     | ``fuzz``                       | Fuzz every property test under Atheris, for 120 seconds each from a random seed,      |
   |                |                                | or for ``--runs`` inputs each from seed 1, as a pull request does e.g.,               |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run fuzz --runs 2000                                                        |
   |                |                                |                                                                                       |
   |                |                                | See :ref:`tippy-gv-developer-fuzzing-running`.                                        |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``fuzz-replay``                | Replay an input that failed the fuzzer through ``pytest``, which prints its smallest  |
   |                |                                | example e.g.,                                                                         |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run fuzz-replay .fuzz/<module>/<test>/crash-<hash>                          |
   |                |                                |                                                                                       |
   +----------------+--------------------------------+---------------------------------------------------------------------------------------+
   | ``{geovista}`` | ``tests-docs``                 | Perform documentation image tests of ``pyvista-plot`` directive static scenes e.g.,   |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run tests-docs                                                              |
   |                |                                |                                                                                       |
   |                |                                | This task calls :bash:`pytest --doc_mode` to perform the documentation image tests    |
   |                |                                | using the `pytest-pyvista`_ plugin. Refer to the :toml:`[tool.pytest.ini_options]`    |
   |                |                                | table entry in the :bash:`pyproject.toml` manifest for default configuration options. |
   |                |                                |                                                                                       |
   |                |                                | Note that the ``tests-clean``, ``download doc-images`` and                            |
   |                |                                | ``make html-docstring-inline`` tasks are called prior to running this task.           |
   |                |                                |                                                                                       |
   |                |                                | This task is only available in the :guilabel:`geovista` and                           |
   |                |                                | :guilabel:`geovista-py3xx` environments.                                              |
   |                |                                |                                                                                       |
   |                |                                | .. note::                                                                             |
   |                |                                |    :class: dropdown                                                                   |
   |                |                                |                                                                                       |
   |                |                                |    Failed image tests are captured via the ``pytest-pyvista`` plugin option           |
   |                |                                |    ``--failed_image_dir`` within the :bash:`test_images_failed` directory for         |
   |                |                                |    analysis and investigation.                                                        |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``tests-docs-browser``         | Perform browser tests of the documentation theme chrome e.g.,                         |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run tests-docs-browser                                                      |
   |                |                                |                                                                                       |
   |                |                                | This task calls :bash:`pytest tests/docs` to drive a headless ``chromium`` browser    |
   |                |                                | over the built documentation using `playwright`_.                                     |
   |                |                                |                                                                                       |
   |                |                                | Provide an optional documentation build target argument, which is built               |
   |                |                                | first. Defaults to ``html-noplot`` e.g.,                                              |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run tests-docs-browser html-gallery                                         |
   |                |                                |                                                                                       |
   |                |                                | A non-empty second argument passes ``--browser-strict``, which fails rather than      |
   |                |                                | skips a test whose prerequisite is missing. The tests run in parallel, one worker per |
   |                |                                | CPU core, each launching its own browser over the one build. The optional third       |
   |                |                                | argument is the number of workers, where ``0`` runs them serially in a single process |
   |                |                                | e.g.,                                                                                 |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run tests-docs-browser html-noplot "" 0                                     |
   |                |                                |                                                                                       |
   |                |                                | Note that the ``make`` task is called prior to running this task.                     |
   |                |                                |                                                                                       |
   |                |                                | This task is only available in the :guilabel:`geovista` and                           |
   |                |                                | :guilabel:`geovista-py3xx` environments.                                              |
   |                |                                |                                                                                       |
   |                |                                | .. attention::                                                                        |
   |                |                                |    :class: dropdown                                                                   |
   |                |                                |                                                                                       |
   |                |                                |    The default ``html-noplot`` target carries no gallery carousel, so the             |
   |                |                                |    carousel tests skip. See                                                           |
   |                |                                |    :ref:`tippy-gv-developer-testing-browser-tests-prerequisites` for further          |
   |                |                                |    details.                                                                           |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``tests-docs-browser-install`` | Install the ``chromium`` browser required by the ``tests-docs-browser``               |
   |                |                                | task e.g.,                                                                            |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run tests-docs-browser-install                                              |
   |                |                                |                                                                                       |
   |                |                                | This is a one-off, as `playwright`_ manages the browser separately from its           |
   |                |                                | ``python`` bindings.                                                                  |
   |                |                                |                                                                                       |
   |                |                                | This task is only available in the :guilabel:`geovista` and                           |
   |                |                                | :guilabel:`geovista-py3xx` environments.                                              |
   +----------------+--------------------------------+---------------------------------------------------------------------------------------+
   | ``{test}``     | ``check-spec-status``          | Check the work each design specification status cites against GitHub e.g.,            |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run check-spec-status                                                       |
   |                |                                |                                                                                       |
   |                |                                | Provide the number of a pull request to check as that pull request, which a status    |
   |                |                                | may cite while it is still open, or ``drift`` to also report a status the work has    |
   |                |                                | moved past. See :ref:`tippy-gv-developer-specs`.                                      |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``check-spec-renumbering``     | Check the specification citations against a renumbered section e.g.,                  |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run check-spec-renumbering                                                  |
   |                |                                |                                                                                       |
   |                |                                | Provide ``fix`` to rewrite the citations of moved sections in place, or ``audit`` to  |
   |                |                                | compare every citation with its specification when it was written. See                |
   |                |                                | :ref:`tippy-gv-developer-checks-spec-renumbering`.                                    |
   |                |                                |                                                                                       |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``benchmarks``                 | Perform the benchmarks under CodSpeed, without memray e.g.,                           |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run benchmarks                                                              |
   |                |                                |                                                                                       |
   |                |                                | Run locally, it measures wall time. In CI, CodSpeed counts instructions under         |
   |                |                                | Valgrind instead. See :ref:`tippy-gv-developer-testing-benchmarks`.                   |
   |                |                                |                                                                                       |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``benchmarks-memory``          | Perform the benchmarks under memray, holding each to its memory ceiling e.g.,         |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run benchmarks-memory                                                       |
   |                |                                |                                                                                       |
   |                |                                | See :ref:`tippy-gv-developer-testing-benchmarks`.                                     |
   |                |                                |                                                                                       |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``tests-clean``                | Purge both the documentation and unit test image caches, along with any images        |
   |                |                                | generated from previous test sessions e.g.,                                           |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run tests-clean                                                             |
   |                |                                |                                                                                       |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``tests-unit``                 | Perform the unit tests.                                                               |
   |                |                                |                                                                                       |
   |                |                                | This task calls the ``pytest`` command. Defaults to executing all unit tests          |
   |                |                                | discoverable from the :bash:`geovista` root directory.                                |
   |                |                                |                                                                                       |
   |                |                                | Accepts a valid ``pytest`` marker expression as an optional argument. Refer to the    |
   |                |                                | :toml:`[tool.pytest.ini_options]` table entry in the :bash:`pyproject.toml` manifest  |
   |                |                                | for configured ``markers`` e.g.,                                                      |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run tests-unit "not image"                                                  |
   |                |                                |                                                                                       |
   |                |                                | Runs the unit tests in parallel, one worker per CPU core (see                         |
   |                |                                | :ref:`tippy-gv-developer-testing-unit-tests-parallel`). Accepts the number of workers |
   |                |                                | as an optional second argument, where ``0`` runs them serially in a single process    |
   |                |                                | e.g.,                                                                                 |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run tests-unit "not image" 0                                                |
   |                |                                |                                                                                       |
   |                |                                | Note that the ``tests-clean`` task is called prior to running this task.              |
   |                |                                |                                                                                       |
   |                |                                | .. note::                                                                             |
   |                |                                |    :class: dropdown                                                                   |
   |                |                                |                                                                                       |
   |                |                                |    Failed :ref:`tippy-gv-developer-testing-image-tests` are captured via the          |
   |                |                                |    ``pytest-pyvista`` plugin option ``--failed_image_dir`` (see                       |
   |                |                                |    :ref:`Image Tests Generation <tippy-gv-developer-testing-image-tests-generation>`) |
   |                |                                |    within the :bash:`test_images_failed` directory for analysis and investigation.    |
   |                +--------------------------------+---------------------------------------------------------------------------------------+
   |                | ``verification-report``        | Report each design specification's decisions, roadmap and open items, and where each  |
   |                |                                | decision is cited e.g.,                                                               |
   |                |                                |                                                                                       |
   |                |                                | .. code:: console                                                                     |
   |                |                                |                                                                                       |
   |                |                                |    $ pixi run verification-report                                                     |
   |                |                                |                                                                                       |
   |                |                                | Provide a specification's prefix, such as ``heights``, to report that                 |
   |                |                                | specification alone. The report is a view of the ledger, never a check: it            |
   |                |                                | exits 0 whatever it finds. See :ref:`tippy-gv-developer-specs-decisions`.             |
   |                |                                |                                                                                       |
   +----------------+--------------------------------+---------------------------------------------------------------------------------------+

.. seealso::
   :class: dropdown, toggle-shown

   The :bash:`pixi task list` command describes each task available within the workspace.

   Whereas the :bash:`pixi task list --summary` command enumerates the tasks available per environment.


.. _gv-developer-packaging-continuous-integration:
.. _tippy-gv-developer-packaging-continuous-integration:

:fab:`github` Continuous Integration
------------------------------------

:fa:`file-code` **Reference:**

- :bash:`.github/workflows` :fa:`folder`

.. |ci-locks| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-locks.yml/badge.svg
   :target: https://github.com/bjlittle/geovista/actions/workflows/ci-locks.yml
.. |ci-wheels| image:: https://github.com/bjlittle/geovista/actions/workflows/ci-wheels.yml/badge.svg
   :target: https://github.com/bjlittle/geovista/actions/workflows/ci-wheels.yml

The following packaging workflows are available:

.. table:: Packaging Workflows
   :align: center
   :widths: 1 4

   +-------------+-------------------------------------------------------------------------------------+
   | Workflow    | Description                                                                         |
   +=============+=====================================================================================+
   | |ci-locks|  | The `ci-locks.yml`_ ``cron`` based :term:`GHA workflow <GHA>` regularly schedules   |
   |             | ``pixi`` to refresh the :bash:`pixi.lock` file based on the :bash:`pyproject.toml`  |
   |             | manifest and the latest package versions available from the ``conda`` and ``PyPI``  |
   |             | ecosystems.                                                                         |
   |             |                                                                                     |
   |             | A failed run of the schedule opens an issue, or comments on the open one, quoting   |
   |             | the ``pixi`` error that names the environment it could not solve, since no          |
   |             | environment's lock moves until it is fixed.                                         |
   |             |                                                                                     |
   |             | Only the **latest** ``python`` variant of the :guilabel:`geovista-py3xx`            |
   |             | environment e.g., :guilabel:`geovista-py314`, will be exported to a ``conda``       |
   |             | explicit specification file (:bash:`.txt`) and also converted to an equivalent      |
   |             | explicit environment YAML file (:bash:`.yml`). These resources are available in the |
   |             | `requirements/locks`_ directory.                                                    |
   |             |                                                                                     |
   |             | Additionally, the :guilabel:`geovista-py3xx` environment will be exported           |
   |             | to the ``conda`` environment YAML file `requirements/geovista.yml`_ containing      |
   |             | only the top-level dependencies of that environment, as defined by its              |
   |             | :ref:`features <tippy-gv-developer-packaging-pixi-solve-groups>`.                   |
   +-------------+-------------------------------------------------------------------------------------+
   | |ci-wheels| | The `ci-wheels.yml`_ :term:`GHA workflow <GHA>` builds, tests and publishes the     |
   |             | source distribution (``sdist``) and binary ``wheel`` of ``geovista``.               |
   |             |                                                                                     |
   |             | We have adopted `PyPI Trusted Publishing`_ with `OpenID Connect (OIDC)`_ for secure |
   |             | deployments of assets.                                                              |
   |             |                                                                                     |
   |             | Note that the ``sdist`` and ``wheel`` assets are automatically published to         |
   |             | `Test PyPI`_ for each :fa:`code-pull-request` ``pull-request`` merged to the        |
   |             | ``main`` branch, and `PyPI`_ for each ``tag`` release.                              |
   |             |                                                                                     |
   |             | No ``tag`` release reaches `PyPI`_ until its ``test-floors`` job passes. It         |
   |             | installs the ``wheel`` with its ``test`` and ``exam`` extras at their floors, using |
   |             | ``uv`` on the **oldest** `SPEC 0`_ supported distribution of ``python``, and runs   |
   |             | the tests without the image tests (floors spec §4.3).                               |
   |             |                                                                                     |
   |             | To run it by hand before a release, which publishes nothing:                        |
   |             |                                                                                     |
   |             | .. code:: console                                                                   |
   |             |                                                                                     |
   |             |    $ gh workflow run ci-wheels.yml                                                  |
   |             |                                                                                     |
   |             | A failure is read from its run. Raise the floor that fails on both sides, in its    |
   |             | :bash:`requirements/pypi-*.txt` file and its ``pixi`` table, in one commit, then    |
   |             | run ``pixi lock`` (floors spec §4.2).                                               |
   +-------------+-------------------------------------------------------------------------------------+


.. _gv-developer-packaging-python-package-index:
.. _tippy-gv-developer-packaging-python-package-index:

:fab:`python` Python Package Index
----------------------------------

:fa:`file-code` **Reference:**

- :bash:`pyproject.toml`
- :bash:`requirements` :fa:`folder`

``PyPI`` package dependencies are configured in the :bash:`pyproject.toml` manifest
under the :toml:`[tool.setuptools.dynamic]` and
:toml:`[tool.setuptools.dynamic.optional-dependencies]` table entries.

Version management of our ``PyPI`` dependencies is orchestrated by :fab:`github`
`Dependabot`_. Refer to the ``package-ecosystem: "pip"`` key entry in the
`.github/dependabot.yml`_ file for further details.

The :fab:`github` `Dependabot`_ service is regularly scheduled to check the
versions of our dependencies and automatically increment them using maximum
capping pins via a :fa:`code-pull-request` ``pull-request`` in response to the
latest available package updates within the ``PyPI`` ecosystem.

Every requirement also carries a floor, as in ``numpy >=2.2.6,<2.6``, equal to the
floor of its ``pixi`` declaration, which the
:ref:`Dependency Floors <tippy-gv-developer-checks-dependency-floors>` check holds
(floors spec §4.4). A floor moves on both sides in one commit, followed by
``pixi lock``. Lowering one also needs ``pixi update --environment floors
<package>``, since ``pixi lock`` keeps the version already locked.

.. attention::
   :class: dropdown

   Updates to the ``PyPI`` maximum capping pins may require to be manually
   reflected in the :bash:`pyproject.toml` manifest for similar ``pixi`` managed
   ``conda`` dependencies.

   Track native :fab:`github` `Dependabot`_ support for ``pixi`` in
   `dependabot/dependabot-core issue#2227`_ 🤞

.. attention::
   :class: dropdown

   A ``conda-forge`` package of the same name is not always the ``python`` one.

   A tool shipping both a ``node`` and a ``python`` distribution may be packaged on
   ``conda-forge`` as the ``node`` command line interface alone, with no ``python``
   bindings. The ``conda`` package then installs cleanly, and the subsequent
   :python:`import` raises a :exc:`ModuleNotFoundError`. `playwright`_, required by
   the :ref:`tippy-gv-developer-testing-browser-tests`, is the case in point.

   Such a dependency belongs in the :toml:`pypi-dependencies` table of its
   :term:`feature <Feature>`, along with the appropriate
   :bash:`requirements/pypi-optional-*.txt` file.


.. _OpenID Connect (OIDC): https://openid.net/developers/how-connect-works/
.. _PyPI Trusted Publishing: https://docs.pypi.org/trusted-publishers/
.. _.github/dependabot.yml: https://github.com/bjlittle/geovista/blob/main/.github/dependabot.yml
.. _automatically included: https://pixi.prefix.dev/latest/tutorials/multi_environment/#default
.. _ci-locks.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-locks.yml
.. _ci-wheels.yml: https://github.com/bjlittle/geovista/blob/main/.github/workflows/ci-wheels.yml
.. _cross-platform workflow command: https://pixi.prefix.dev/latest/workspace/advanced_tasks/
.. _dependabot/dependabot-core issue#2227: https://github.com/dependabot/dependabot-core/issues/2227#issuecomment-1709069470
.. _fast: https://prefix.dev/blog/sharded_repodata
.. _feature table: https://pixi.prefix.dev/latest/reference/pixi_manifest/#the-feature-table
.. _intersphinx: https://www.sphinx-doc.org/en/master/usage/extensions/intersphinx.html
.. _myst-nb configuration: https://myst-nb.readthedocs.io/en/latest/configuration.html
.. _playwright: https://playwright.dev/python/
.. _requirements/geovista.yml: https://github.com/bjlittle/geovista/blob/main/requirements/geovista.yml
.. _requirements/locks: https://github.com/bjlittle/geovista/tree/main/requirements/locks
.. _resolve: https://pixi.prefix.dev/latest/workspace/environment/#solving-environments
.. _solve-group: https://pixi.prefix.dev/latest/workspace/multi_environment/#feature-environment-set-definitions
.. _tutorial: https://pixi.prefix.dev/latest/tutorials/multi_environment/
