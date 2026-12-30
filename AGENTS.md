# GeoVista Project Guidelines

## How We Work

@docs/src/developer/workflow.md

Follow its 👥 and 🤖 rules, never act on a 👩 one, and add a new workflow rule there (rule 7.1).

## Architecture

`units.py` is the only `pint` user; `benchmarks/` holds CodSpeed and memray benchmarks, never unit tests (bench spec).

## Build and Test

Package manager: **pixi** (conda-forge). Environments defined in `pyproject.toml` under `[tool.pixi.*]`.

```bash
pixi run -e test tests-unit              # Run unit tests
pixi run -e test tests-unit "image"      # Image comparison tests only
pixi run -e test tests-unit "not image"  # Skip image tests
pixi run -e docs make                    # Build docs (html-noplot)
pixi run -e docs serve-html              # Build + serve docs locally
pixi run -e geovista tests-docs-browser  # Browser tests of the docs chrome
pixi run download                        # Fetch offline assets
```

**`geovista` is the superset environment** — development, testing, docs and all; prefer `pixi run -e geovista ...`.
⚠️ **A new pixi task gets a row in the task tables of its pages**: `docs/src/developer/packaging.rst` always, and the page its feature maps to in `FEATURE_PAGES` of `tests/test_pixi_tasks.py`, which enforces both.

**Use `--frozen` to reproduce CI.** Every CI job runs `pixi run --frozen`,
which resolves strictly from `pixi.lock` — so `pixi run --frozen -e <env>`
locally is CI's environment, *if* `<env>` is CI's: the test jobs run
`test-py313`/`test-py314`, whose lock can differ from `geovista`'s (rasterio
1.5.1 against 1.5.2, #2599). After editing a dependency, run `pixi lock`
*first*, or `--frozen` silently keeps running the previous environment. ⚠️ Pass `--frozen` everywhere: a local pixi older than CI's (setup-pixi installs the latest) can read the lock as stale and rewrite it. `requires-pixi` (`>=0.84.2`, #2976) stops one too old to read today's lock; raise it, and `LOCK_PIXI` in `tests/test_floors.py`, when a newer CI pixi writes a lock an older one misreads, and `git checkout -- pixi.lock` if one slips through.

⚠️ **But `pixi lock` alone will not raise a version ceiling, nor follow a lowered floor.** It only
re-solves when the lock is *invalid*, and an already-locked version still
satisfies a widened max-pin — so bumping a ceiling and running `pixi lock`
leaves the old version in place, and the suite then silently tests nothing new.
Use `pixi update <pkg>` (`--environment floors` for a lowered floor, #2974), confirm with `pixi list -e <env> <pkg>`, and apply the
same bump to `requirements/pypi-*.txt`, which `pixi` neither reads nor updates.
The reverse is gated: `tests/test_dependency_ceilings.py` fails a dependabot PR
whose pip ceiling outruns the pixi one, so mirror the bump on that same PR. A floor moves on both sides in one commit, then `pixi lock`: `tests/test_dependency_floors.py` holds each pip floor to its pixi one.

⚠️ **A max-pin cannot see a renamed distribution.** `vtk-xref` became `sphinx-vtk-xref`
(#2541), so `pixi update` and dependabot offered nothing for five months of fixes
under the new name. A long-still pin is a smell — check PyPI.

⚠️ **A conda-forge package of the same name is not always the Python one.** Tools
shipping both a Node and a Python distribution (`playwright`) are packaged there as
the *Node* CLI, without bindings, so `import <pkg>` raises `ModuleNotFoundError`.
Check with a real import; such packages belong in `pypi-dependencies`.

**Install the hooks and let them gate commits, not CI:** `pixi run -e devs
pre-commit install`, then `pre-commit run --files <paths>` before pushing.
⚠️ The hook calls a bare `pre-commit`, absent from `PATH` outside the
environment, so `git commit` aborts with "`pre-commit` not found" — commit
through it instead: `pixi run --frozen -e geovista git commit ...`.
⚠️ `validate-pyproject` checks `[tool.pixi]` against SchemaStore's pixi schema, which
lags pixi (0.81 against `env-markers`, added in 0.86, #3097), so a newer manifest key
fails the hook and `pre-commit.ci` even though pixi takes it. Run the hook before relying on one.

⚠️ **`mypy` checks the whole package, and no override may ignore a module.**
The hook is `local`, running `pixi run --frozen -e geovista mypy` in the locked
environment where third-party types are real; `pre-commit.ci` has no `pixi`, so
`ci-typing.yml` carries it. The typing ratchet is retired, and
`tests/test_ci_typing.py` refuses any `ignore_errors` override, so meet an upstream
defect with a typed local and a typing spec §8 item instead. A `name?` in a message
is an unbound annotation, so grep for its text. `pyproj` types are thin, so returning
one from a `-> bool` trips `no-any-return`; bind an annotated local first.

⚠️ **Probe for a renderer before trusting a local image run**, as hosts differ:
`pixi run -e geovista python -c "import pyvista as pv; print(pv.GPUInfo().renderer)"`.
If it fails, `xvfb-run -a` renders as CI does (apt `xvfb`; the env ships Mesa). For EGL with
no X, set `__EGL_VENDOR_LIBRARY_FILENAMES` to the env's `share/glvnd/egl_vendor.d/50_mesa.json`,
but its FXAA warning fails `plotter_manifold`. A GPU misses some baselines, so match CI with
`CI=true GALLIUM_DRIVER=llvmpipe` (renderer and tolerances). Warnings are errors: warn rarely.
A `screenshot` after a scene changes returns the last image: `render()` first, and reset the
clipping range after moving the camera, or a pixel count measures nothing (#3063).

⚠️ **A suite that skips is a suite that passes.** Where a test guards itself on
a prerequisite — a display, a browser, a built artefact — CI must *require* that
prerequisite rather than inherit the local skip, or a regression that removes it
silently drops the coverage and the job still exits 0. `tests/docs` does this
with `--browser-strict`; follow the pattern for any new guarded suite.

⚠️ **`bash -l {0}` drops errexit.** Enable it, or keep the real check last.
**Six workflows set `PY_COLORS`**, so `pytest` output captured in CI carries ANSI escapes
that a local run lacks: strip them before parsing it (#3097).
**Git path gates need `-z`, NUL splitting and `--no-renames`** (#2789, #2791).
Capture bytes, then decode with `surrogateescape`: text mode changes CR to LF (#2824).
Split on NUL or LF, never `str.splitlines()` (U+2028, #2823).

⚠️ **On `issues`, `issue_comment` and `pull_request_target`, `github.ref` is the
default or base branch**, so key `concurrency` on the issue or PR number. Suppress
zizmor's `dangerous-triggers` inline, with why the trigger is safe beside it (#2636).
**Every workflow sets `permissions: {}` at the top**, and each job grants what it needs,
with a comment saying why: SPEC 8 asks for it, OpenSSF Scorecard scores it (#3059), and
`tests/test_ci_permissions.py` enforces it.

⚠️ **Every `docs` build task wipes the build first.** `make` and `doctest`
both `depends-on` `clean`, and `serve-html`, `tests-docs` and
`tests-docs-browser` all chain through `make` — so `pixi run -e docs make` is
never incremental, and running the browser tests destroys the build you were
inspecting; `tests-unit` tests that build too, so never rebuild it mid-run. For an incremental rebuild, invoke sphinx directly:

```bash
cd docs && pixi run -e docs sphinx-build -b html \
  -D plot_docstring=False -D plot_gallery=False \
  -D plot_inline=False -D plot_tutorial=False \
  -d _build/doctrees src _build/html
```

⚠️ **`nitpick_ignore_regex` entries are prefix matches.** Sphinx applies them
with `re.match`, anchored at the start only, so `(r"py:mod", r"pyvista")` also
silenced `pyvistaqt` and every other target sharing that prefix. An entry can
equally outlive its cause and silence nothing, while still masking a future
regression: drop it once the upstream inventory gains the target (#2555).

## Code Style

- **Formatter/Linter**: ruff, 88 characters (`pyproject.toml`, `[tool.ruff]`)
- **Type checking**: mypy strict mode (`[tool.mypy]`)
- **Docstrings**: NumPy style, validated by numpydoc. Record a new public API
  with `.. versionadded:: X.Y.Z` under `Notes`; the `.. versionchanged::`
  directive is **not** used in this project. Get the next version from
  `geovista.__version__` (setuptools-scm), not by guessing.
- **`__all__`**: the API documentation is generated by sphinx-autoapi, which honours
  a module's `__all__`. A new public name — **constants included**, not just classes
  and functions — must be added there to be rendered; ruff (`RUF022`) checks its order.
- **Name, don't pair by position**: key a value by its name (a dict keyed by the field constant, keyword arguments, `functools.partial(Cls, key=...)`), never `zip` names ordered in one module with values ordered in another (#2761).

### Copyright Header and Required Import

Every Python file must begin with this header, and include `from __future__ import annotations` (enforced by ruff):

```python
# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.
```

## Conventions

- **Versioning and license**: `setuptools-scm` (no manual version file edits); BSD-3-Clause.
- **Changelog**: towncrier fragments in `changelog/` — one `.rst` file per PR per change type, named `{PR_NUMBER}.{TYPE}.rst`. See `pyproject.toml` `[tool.towncrier]` for valid types. ⚠️ `ci-changelog.yml` requires one *touched* file to be named for **your** PR, so a PR that only edits pre-existing fragments fails it until you add the `skip-changelog` label. Run the same check locally, as CI does, with `pixi run --frozen -e test python .github/scripts/changelog.py <PR> "changelog/a.rst,changelog/b.rst"` — the fragments are one **comma-separated** argument of repo-relative paths, and either space-separating them or dropping the `changelog/` prefix raises a bare `FileNotFoundError` on the concatenation. ⚠️ The docs render unreleased fragments on the changelog page, so a fragment's cross-reference must resolve: cite the documented path (`geovista.globe.Globe`, never the re-export `geovista.Globe`) and a page's `tippy-gv-` label, for its tooltip, and rerun the strict docs build after writing one (#2761).
- **`agentic` label**: `ci-label.yml` adds it only for `agent*`/`ai*` branches, never the
  `docs/`, `deps/`, `tests/` prefixes used here, so pass `--label agentic` (workflow rule 4.1).
- **Python support**: SPEC 0 — drop a minor version three years after its release.
  Ten places declare it, so bump the classifiers, let `tests/test_python_support.py`
  name the rest, then `pixi lock` and re-run the `ci-locks.yml` exports. ⚠️ The
  test, wheel and PyPI matrices span every version, while the unsuffixed pixi
  environments, the docs workflows and the coverage report track the **newest**
  alone, and `mypy`'s `python_version`, the `floors` and `floors-docs` environments and the `floors-pypi` action the **oldest**, so a bump missing any of them leaves that one behind.
- **Dependencies**: core deps in `requirements/pypi-core.txt`; optional groups in `requirements/pypi-optional-*.txt`, each line carrying its pixi floor (`>=F,<C`). Pixi deps mirrored in `pyproject.toml`, each capped below its next major version, or its next minor before 1.0 (`>=5.0.4,<6`, `>=0.3.1,<0.4`).
- **CRS coordinates**: PROJ gives and takes geographic axes declared in radians in degrees. Reuse `geovista.transform._angles` for effective angular units, rather than the declared unit factor (#2841). `np.vstack` discards masks even when it returns a `MaskedArray`; fill missing mesh positions with NaN before arithmetic (#2844). `wrap` moves a longitude within `180 * WRAP_RTOL` (0.0018°) of +180 to −180 in every WGS84 mesh, so compare a round-tripped longitude as `wrap` gives it (#3132).
- **On/off environment variables** are read with `geovista.config._env_flag`, on only for `true` in any case, as `pyvista` reads `PYVISTA_OFF_SCREEN` (#3042).
- **VTK's coincident-topology mode is process-wide** (`vtkMapper.SetResolveCoincidentTopology*`): set globally it moved five globe baselines, so `GeoPlotter` switches it on for a map's render alone, from render-window observers (#3063).
- **Use `pyvista`'s current names, not deprecated ones**: `pyvista` runs this suite against its `main` on every
  pull request, and a deprecated name such as `ren_win` (now `render_window`, pyvista#9380) fails it (#3067).
- **Release every actor a plotter holds in `close()`**: `pyvista` keeps no Python actor of its own, so one
  held past `close()` is freed by the garbage collector, running `trame`'s export observers mid-collection;
  the gallery's workers segfaulted (#3063). Only an `html-gallery` build runs that path.
- **Mesh data**: attach it by association, `mesh.point_data[name]` or `mesh.cell_data[name]`, never `mesh[name]`, which puts data that fits both on the points; and clean a mesh after its data is attached, as cleaning reorders cells, putting lines before polygons (#2908).
- **A spec citation in code stays on one line** (`fuzz spec §2 decision 4`): the renumbering checks read a wrapped one as no citation. A test named as a decision's `✅ verified` evidence cites that decision on a line, which the build links to; `tests/test_spec_conventions.py` and `tests/docs/test_geovista_ledger.py` fail otherwise.

## Subdirectory Guides

- [docs/AGENTS.md](docs/AGENTS.md) — documentation build, Sphinx extensions, adding pages/tutorials
- [tests/AGENTS.md](tests/AGENTS.md) — test structure, fixtures, image tests, pytest config

## ⚠️ Meta-Instruction: Auto-Update Rule

- **Trigger**: You MUST automatically update this `AGENTS.md` file if a new structural pattern, critical bug fix, or persistent repository rule is established during this session. A rule of *how we work* (process, review, labels, attribution) goes on `docs/src/developer/workflow.md` instead.
- **Constraint 1**: Keep the file under 200 lines. Delete obsolete rules to make room for new ones.
- **Constraint 2**: Do not ask for user permission before updating. Make the edit as your final step, and name it in the pull request (workflow rule 1.2).
- **Constraint 3**: Only log global, reusable lessons. Do not log temporary or component-specific fixes.

---

**Last Updated**: 30 December 2026
