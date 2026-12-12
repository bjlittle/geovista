# Property Tests and Fuzzing: The Property Tests Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Land row 1 of fuzz spec §9: `hypothesis` as a test dependency, the coordinate strategies, the two properties of each `bridge` constructor and `geodesic` entry point, their profiles in the unit tests, and the developer page without its account of the fuzzing, which verifies fuzz spec §2 decisions 1, 3, 4 and 8. It also fixes {issue}`3086`, which the properties found.

**Architecture:** `tests/properties/` holds the properties, a module of strategies they draw from, a module of the checks they share, and a `conftest.py` of profiles. Each property is a plain Hypothesis test that takes no fixture, so row 2's harness can call it outside `pytest`. On GitHub Actions Hypothesis loads its built-in `ci` profile, and the conftest turns the deadline off for a local run by re-registering the active `default` profile.

**Tech Stack:** Python, Hypothesis, pytest, `pyproj`, `pyvista`, Sphinx with `sphinxcontrib-bibtex` and `sphinx-design`.

**Spec:** `docs/src/developer/specs/2026-12-12-fuzzing-design.md` (`fuzz spec §…`): §2 decisions 1, 3, 4 and 8, §4.1 (`hypothesis` only), §4.2, §4.3, §4.4, §4.8 (without section 4), §6 and §9 row 1.

## Global Constraints

- **The contract** (fuzz spec §2 decision 1): given any input, a call returns or raises `ValueError` or `TypeError`, and any other exception fails; given a valid input, it returns and its result meets the condition of fuzz spec §4.3's table.
- **The specials** (fuzz spec §2 decision 4): `coordinates()` mixes Hypothesis's floats with ±inf, NaN, ±90, ±180 and 0; `longitudes()` draws finite floats within ±360 mixed with ±180 and 0; `latitudes()` finite floats within ±90 mixed with ±90 and 0.
- **The targets** (fuzz spec §2 decision 8): `geodesic.BBox(...).mesh`, `panel`, `wedge`, `npoints`, `npoints_by_idx`, `line`, and `Transform.from_points`, `from_1d`, `from_2d`, `from_unstructured`. `crs.from_wkt` is left out.
- **Nothing is said of a finite latitude beyond ±90°** until row 3 (fuzz spec §4.3): `coordinates()` draws one and the any-input property lets the call return.
- **A property takes no `pytest` fixture** (fuzz spec §4.3).
- Warnings are errors. Every pixi run is `pixi run --frozen -e geovista …`, and a direct `pytest` is prefixed `PYVISTA_OFF_SCREEN=true`. Fragments credit ``(:user:`claude`)`` (workflow rule 4.9). The pull request carries `agentic`, `type: testing` and `type: bug`, and closes {issue}`3086` only.

## Calls Made in This Plan

{user}`bjlittle` confirmed on 2026-12-12 that row 1 is bounded (workflow rule 2.7), and chose to fix {issue}`3086` in this row rather than defer it to an open item (fuzz spec §2 decision 9). The rest are mine, measured on `c07dd129` with Hypothesis 6.173.2 by two throwaway probes of every property at 3,000 and 2,000 examples each (`~/…/scratchpad/probe/test_probe*.py`, attached to the pull request).

1. **`hypothesis >=6.117.0`, capped `<7` in `pixi` and `<6.174` in `pip`.** 6.116.0 added the built-in `ci` profile that §2 decision 3 relies on, and 6.117.0 made re-registering the active profile take effect, which the conftest relies on (Call 6); both were found by bisecting the wheels' `_settings.py`. conda-forge carries 6.117.0. If the properties fail in the `floors` environment at it, the floor rises to the lowest release under which they pass (floors spec §4.2), and the pull request names it.
2. **Which warning a property expects.** In an any-input property, a `UserWarning` whose message opens `geovista ` is expected, as `geovista` raises one for each input it repairs or drops (a dropped point, a dropped face, the fifth corner of a `BBox` that does not close it); any other warning fails. In a valid-input property, every warning fails. Both probes passed under these rules.
3. **What a valid input is, target by target.** `BBox`: 4 longitudes and 4 latitudes, `c` from `counts(2)`. `panel`: a name of `PANEL_NAMES` or an index 0 to 5. `wedge`: `lon1` from `longitudes()`, `lon2` that ± a width in the open interval (0, 180), assumed to stay in it after rounding. `npoints`: two positions, `npts` at or above its minimum, both flags drawn. `npoints_by_idx`: 1 to 6 positions, indices from `-n` to `n - 1`. `line`: 2 to 6 positions, less the two-point line whose ends wrap to one point, which `line` refuses. `from_points`: 1 to 8 positions. `from_1d`: 2 to 5 longitudes and latitudes, in any order. `from_2d` and `from_unstructured`: the grid of 2 to 5 sorted, distinct longitudes by 2 to 5 sorted, distinct latitudes, `from_unstructured` given the grid's cells as quads; a 3 × 3 `from_2d` of scattered positions with one at a pole is refused with `ValueError` ("Failed to unfold a mesh polar quad-cell"), a refusal the any-input property allows.
4. **What any input is.** Lists of 0 to 6 coordinates (8 for `from_points` and `from_unstructured`), with `xs` and `ys` of lengths drawn apart; `from_2d` arrays of shapes drawn apart, each axis 0 to 4; `from_unstructured` connectivity of 0 to 4 faces of 2 to 5 indices from −2 to `k + 1`; `npoints_by_idx` indices from `integers(-8, 8)`, `coordinates()` and `booleans()`; `panel` names from `integers(-8, 8)`, `text(max_size=8)` and `coordinates()`; counts from `counts()`, −2 to 64, and `npts` also `None` for `line`.
5. **The strategies list their specials first**, `one_of(sampled_from(...), floats(...))`, so a failure shrinks towards a special value. `COUNT_MAX` is 64, `GEODESIC_NPTS`: the slowest valid property took 7 ms an example at it.
6. **The profiles.** `tests/properties/conftest.py` re-registers `default` with `deadline=None`, which takes effect only while `default` is active, so the `ci` profile and one given with `--hypothesis-profile` are left as they are. It registers `replay` with `deadline=None` and a `DirectoryBasedExampleDatabase` at `.hypothesis/replay` under the repository root, which `.gitignore` already covers. Measured: since `pytest` imports this conftest only while collecting `tests/properties/`, `--hypothesis-profile=replay` needs that path on the command line, and fails loudly without it ("Profile 'replay' is not registered"); the page says so.
7. **§2 decision 3's test runs one property twice in a subprocess**: once with `CI=true`, as on GitHub Actions, and once with `CI` and `GITHUB_ACTIONS` removed and `--hypothesis-profile=ci`, each with `--hypothesis-verbosity=verbose -s`; the two runs' `Trying example` lines are equal and not empty. Hypothesis reads any `CI` as CI, so the local run removes it rather than set it false.
8. **§2 decision 8's test reads the property modules as text** (`ast`), never imports them, and holds the Hypothesis tests named `test_<target>_any_input` and `test_<target>_valid_input` to the targets, module by module, so a missing, extra or undecorated property fails, and so would one for `from_wkt`.
9. **The fix of {issue}`3086`** refuses, before reading a position: `lons` or `lats` not 1-D, or of different lengths, with `line`'s `ValueError`; an index that is not an integer, a bool included, with `TypeError`; an index outside `-n` to `n - 1`, with `ValueError`. Refusing mismatched lengths that return today widens the fix past the `IndexError`, and the pull request says so (workflow rule 1.2).
10. **The page in row 1** writes sections 1, 2, 3, 5, 6 and 7 of fuzz spec §4.8. Section 1 explains both techniques but leaves "Atheris drives the property tests" to row 2, as does section 6 its `fuzz-replay` half; row 1's section 6 reproduces a failure from the `ci` profile's blob and with `--hypothesis-profile=ci`. Its title glyph is Font Awesome's `dice`, its card sits between Packaging and Repository Checks, as the cards are alphabetical, and its toctree entry follows `testing`. Both bibliographies take `:filter: docname in docnames`, so each lists only what its page cites, which narrows the Documentation page's as §4.8 asks.
11. **Three fragments**: `3087.bugfix.rst` for {issue}`3086`, `3087.dependency.rst` for `hypothesis` in the `test` extra, and `3087.contributor.rst` for the property tests and the page. The branch is `tests/fuzz-property-tests`, and this plan is the first commit of draft pull request {pull}`3087`, which marks the row in progress (workflow rules 2.3, 2.4).

## Review Focus

1. **A run on CI and its local reproduction draw the same examples**, and a property that set its own `derandomize` would break that. `test_a_ci_run_is_reproduced_locally` (Task 5).
2. **A NumPy integer index still works** after the fix, and a negative one. `test_index_kinds_accepted` (Task 1).
3. **The deadline is off in a local run**, where a slow first example would otherwise flake. `test_the_deadline_is_off` (Task 5).
4. **A valid input that warns**: a dropped-point warning in a valid property is a failure, not an expectation. `test_valid_input_warning_fails` (Task 2).
5. **The Documentation page's bibliography lists only its own citation** once six `internal` entries are added. Step 5 of Task 6 checks the built page.

---

### Task 1: `npoints_by_idx` Refuses What It Cannot Read

**Files:**
- Modify: `src/geovista/geodesic.py` (`npoints_by_idx`: body and `Raises`)
- Test: `tests/geodesic/test_npoints_by_idx.py`

- [ ] **Step 1: Write the failing tests.**
  - `test_positions_refused`, parametrized with `match`: `(5, 5)` and `([[0, 1], [2, 3]],) * 2` → `ValueError` matching `"1-D"`; `([0, 1, 2], [0])` → `ValueError` matching `r"Require the same number of longitudes \(3\) and latitudes \(1\)\."`.
  - `test_index_not_an_integer_refused`, parametrized over `0.0`, `"0"`, `True`, `None`, as `start_idx` and as `end_idx` → `TypeError` matching `"start_idx must be an integer"` or `"end_idx must be an integer"`.
  - `test_index_out_of_range_refused`, parametrized over `(lons=[0], idx=1)`, `([0, 1], -3)`, `([0, 1], 2)`, `([], 0)`, as either index → `ValueError` matching `rf"Require start_idx to index one of the {n} positions given, got {idx}\."` (or `end_idx`).
  - `test_index_kinds_accepted`: `np.int64(0)`, `np.int64(1)` and `-2`, `-1` on `[0, 10]`, `[0, 10]` return `npts` points.

  Run: `PYVISTA_OFF_SCREEN=true pixi run --frozen -e geovista pytest -q tests/geodesic/test_npoints_by_idx.py`
  Expected: FAIL, on `IndexError` and the returned mismatch.

- [ ] **Step 2: Refuse in `npoints_by_idx`**, after `_lonlats` and before `_missing_pair`, in the order of Call 9; the type check is `isinstance(idx, bool) or not isinstance(idx, numbers.Integral)`, as `globe._number` refuses a bool. Add to `Raises`: `TypeError` "If `start_idx` or `end_idx` is not an integer. A bool is not one."; and to `ValueError`, before the `npts` sentence, "If `lons` and `lats` are not 1-D, or give different numbers of values, or if `start_idx` or `end_idx` does not index one of the ``n`` positions, from ``-n`` to ``n - 1``."

- [ ] **Step 3: Run the tests.** The Step 1 command, plus `tests/geodesic`. Expected: PASS.

- [ ] **Step 4: Commit** `fix: refuse an index npoints_by_idx cannot read`.

### Task 2: `hypothesis`, the Strategies and the Checks

**Files:**
- Modify: `pyproject.toml` (`[tool.pixi.feature.test.dependencies]`), `requirements/pypi-optional-test.txt`, `pixi.lock`
- Create: `tests/properties/__init__.py`, `tests/properties/conftest.py`, `tests/properties/strategies.py`, `tests/properties/checks.py`
- Test: `tests/properties/test_strategies.py`, `tests/properties/test_checks.py`

**Interfaces:**
- Produces, in `strategies.py`: `SPECIALS: tuple[float, ...] = (inf, -inf, nan, 90.0, -90.0, 180.0, -180.0, 0.0)`; `COUNT_MAX: int = 64`; `coordinates() -> SearchStrategy[float]`; `longitudes() -> SearchStrategy[float]`; `latitudes() -> SearchStrategy[float]`; `counts(minimum: int = -2) -> SearchStrategy[int]`, integers from `minimum` to `COUNT_MAX`.
- Produces, in `checks.py`: `returns_or_refuses(fn: Callable[..., object], /, *args, **kwargs) -> None` (Call 2's any-input rules: `ValueError` and `TypeError` are swallowed, warnings are errors but for `geovista`'s); `returns(fn: Callable[..., T], /, *args, **kwargs) -> T` (every warning an error); `ATOL: float = 1e-4`; `no_nan(values: ArrayLike) -> None`; `recovered(mesh: pv.PolyData, xs: ArrayLike, ys: ArrayLike) -> None`, asserting each point of `mesh`, through `from_cartesian`, is one of the given positions: latitude within `ATOL`, longitude within `ATOL` modulo 360 unless its latitude is beyond ±89.99.
- Produces, in `conftest.py`: the profiles of Call 6, `REPLAY = <repo>/.hypothesis/replay`.

- [ ] **Step 1: Add `hypothesis = ">=6.117.0,<7"`** to the `test` feature, in name order, and `hypothesis >=6.117.0,<6.174` to `requirements/pypi-optional-test.txt`; `pixi lock`. Confirm `pixi list --frozen -e test hypothesis` shows 6.173.x and `pixi list --frozen -e floors hypothesis` 6.117.0.
- [ ] **Step 2: Write the failing tests.**
  - `test_strategies.py`: `test_coordinates_draw_each_special`, parametrized over `SPECIALS`, finds each with `hypothesis.find(coordinates(), ..., settings=settings(database=None, derandomize=True, max_examples=1000))`, NaN by `math.isnan`, the rest by `==`; `test_longitudes` (`@given(longitudes())`: finite, within ±360) and `test_longitudes_draw_each_special` (±180, 0); the same pair for `latitudes` (±90, 0); `test_counts_cross_each_minimum` finds a count below 1 and one of `COUNT_MAX`.
  - `test_checks.py`: `test_refusals_pass` (`returns_or_refuses` of a function raising `ValueError`, then `TypeError`); `test_other_errors_fail` (`IndexError` propagates); `test_geovista_warning_expected`; `test_other_warning_fails` (`RuntimeWarning` raises); `test_valid_input_warning_fails` (`returns` of a function warning `"geovista dropped …"` raises).
  Run: `PYVISTA_OFF_SCREEN=true pixi run --frozen -e geovista pytest -q tests/properties`. Expected: FAIL, on import.
- [ ] **Step 3: Write `strategies.py`, `checks.py` and `conftest.py`** to the interfaces and Calls 2, 5 and 6, with module docstrings citing fuzz spec §4.2 to §4.4.
- [ ] **Step 4: Run the tests**, in `geovista` and then `floors`: `pixi run --frozen -e floors pytest -q tests/properties` (with `PYVISTA_OFF_SCREEN=true`). Expected: PASS in both, or the floor rises as Call 1 says.
- [ ] **Step 5: Run** `pixi run --frozen -e geovista pytest -q tests/test_dependency_ceilings.py tests/test_dependency_floors.py`. Expected: PASS.
- [ ] **Step 6: Commit** `test: add hypothesis and the coordinate strategies`.

### Task 3: The `geodesic` Properties

**Files:**
- Test: `tests/properties/test_geodesic.py`

**Interfaces:**
- Consumes: Task 2's strategies and checks.
- Produces: `test_<target>_any_input` and `test_<target>_valid_input` for `bbox`, `panel`, `wedge`, `npoints`, `npoints_by_idx`, `line`, each `@given(...)` with no `@settings` (Call 8 and §2 decision 3 read them).

- [ ] **Step 1: Write the twelve properties** to Calls 3 and 4 and fuzz spec §4.3's conditions: `BBox`, `panel`, `wedge`, no NaN in `.mesh.points`; `npoints`, `npoints_by_idx`, `len(lons) == len(lats) == npts`, none NaN, `abs(lat) <= 90`; `line`, no NaN point and each latitude of `from_cartesian(mesh)` within ±90.
- [ ] **Step 2: Show each failing (workflow rule 2.6, fuzz spec §6)**, each change made in the working tree only: with Task 1's fix undone (`git checkout c07dd129 -- src/geovista/geodesic.py`), `test_npoints_by_idx_any_input` fails with `IndexError`; with the `c < 2` refusal of {pull}`3083` removed from `BBox`, `test_bbox_any_input` fails inside `pyproj`, as the second spike showed of `c7117dd2`; with `npoints` returning one point fewer, and with a NaN written into `BBox`'s points, the valid properties fail. Record each in the pull request with its shrunk example, and restore the file.
- [ ] **Step 3: Run** `PYVISTA_OFF_SCREEN=true pixi run --frozen -e geovista pytest -q tests/properties/test_geodesic.py`, and again with `--hypothesis-profile=ci`. Expected: PASS.
- [ ] **Step 4: Commit** `test: add the geodesic properties`.

### Task 4: The `bridge` Properties

**Files:**
- Test: `tests/properties/test_bridge.py`

**Interfaces:**
- Consumes: Task 2's strategies and checks.
- Produces: the two properties of `from_points`, `from_1d`, `from_2d`, `from_unstructured`, as Task 3's.

- [ ] **Step 1: Write the eight properties** to Calls 3 and 4: `from_points`, each position's latitude through `from_cartesian` within `ATOL`, and its longitude modulo 360 where `abs(lat) < 89.99`; `from_1d`, `from_2d`, `from_unstructured`, `no_nan` and `recovered` against the grid of positions given.
- [ ] **Step 2: Show each failing**: with `from_points` moving each latitude by 1e-3, and `from_1d` dropping its last point's longitude by 1°, the valid properties fail; with `from_unstructured` raising `IndexError` for an index past its positions, its any-input property fails. Record and revert.
- [ ] **Step 3: Run** as Task 3 Step 3, for `test_bridge.py`. Expected: PASS.
- [ ] **Step 4: Commit** `test: add the bridge properties`.

### Task 5: What Runs, and How

**Files:**
- Test: `tests/properties/test_suite.py`

**Interfaces:**
- Produces: `TARGETS: dict[str, tuple[str, ...]] = {"test_bridge.py": ("from_points", "from_1d", "from_2d", "from_unstructured"), "test_geodesic.py": ("bbox", "panel", "wedge", "npoints", "npoints_by_idx", "line")}`.

- [ ] **Step 1: Write the tests.**
  - `test_every_target_has_both_properties` (fuzz spec §2 decision 8, Call 8): for each `tests/properties/test_*.py` but `test_checks.py`, `test_strategies.py` and `test_suite.py`, the set of `@given` functions named `test_*_any_input` or `test_*_valid_input` equals `TARGETS[name]`'s, and the set of modules equals `TARGETS`'s keys.
  - `test_a_ci_run_is_reproduced_locally` (fuzz spec §2 decision 3, Call 7), on `test_geodesic.py::test_npoints_any_input`.
  - `test_the_deadline_is_off`: `settings.default.deadline is None`.
- [ ] **Step 2: Break each clause (workflow rule 2.6).** Delete one property, drop one `@given`, add `test_crs.py` with `test_from_wkt_any_input`: the first fails. Put `@settings(derandomize=False)` on `test_npoints_any_input`, and re-register `ci` with `derandomize=False` in the conftest: the second fails. Remove the conftest's `default` line: the third fails locally. Record each, and revert.
- [ ] **Step 3: Run** `pixi run --frozen -e geovista tests-unit "not image"`. Expected: PASS.
- [ ] **Step 4: Commit** `test: hold the properties to their targets and the ci profile`.

### Task 6: The Developer Page

**Files:**
- Create: `docs/src/developer/fuzzing.rst`, `docs/src/_static/images/icons/fuzzing.svg`
- Modify: `docs/src/refs.bib`, `docs/src/developer/index.rst`, `docs/src/developer/documentation.rst` (its `bibliography`), `docs/src/developer/testing.rst` (Unit Tests), `docs/src/_static/color.css`

- [ ] **Step 1: Add the six references of fuzz spec §4.8 to `refs.bib`**, each `keywords = {internal}`, keyed `claessen-2000`, `maciver-2019`, `maciver-2020`, `miller-1990`, `manes-2021`, `zeller-2024`, with the DOIs §4.8 gives; MacIver and Donaldson's full title ends "(Tool Insights Paper)", pages 13:1–13:27, LIPIcs volume 166; Manes et al. are Manes, Han, Han, Cha, Egele, Schwartz and Woo, pages 2312–2331; Claessen and Hughes pages 268–279; Miller, Fredriksen and So pages 32–44. The Fuzzing Book is a `@misc` with its URL and the year it was read.
- [ ] **Step 2: Write `fuzzing.rst`**: labels `gv-developer-fuzzing` and `tippy-gv-developer-fuzzing`, title `:fa:`dice` Property Tests and Fuzzing`, `.. readingtime::`, and the sections of Call 10, each citing with `:cite:t:` and ending in a `.. bibliography::` with `:filter: docname in docnames`. Section 2 gives {issue}`3081`'s smallest example (`BBox` of `c=1`, fixed by {pull}`3083`), {issue}`3082`'s (latitude 100 from `from_points` landing at 80 across the pole), and the Fuzzing check of {issue}`3079`. Section 3 links `pyvista`'s tests and says it runs Hypothesis and no fuzzer. Section 5 walks `test_npoints_valid_input`. Section 6 shows `pytest --hypothesis-profile=ci tests/properties/test_geodesic.py`, the `@reproduce_failure` blob, and the `replay` path rule of Call 6. Humanize it.
- [ ] **Step 3: Wire it in**: a card in `developer/index.rst` between Packaging and Repository Checks, `:img-top: ../_static/images/icons/fuzzing.svg`, text "Property tests and fuzzing."; `fuzzing` after `testing` in the toctree; `fuzzing.svg` from Font Awesome Free 6.7.2's `svgs/solid/dice.svg`, its comment kept and `fill="#80d050"` set, as `testing.svg` is; `.fa-dice,` in `color.css`'s list, in name order; and in `testing.rst`'s Unit Tests section, a sentence pointing to :ref:`tippy-gv-developer-fuzzing` for the property tests.
- [ ] **Step 4: Change `documentation.rst`'s filter** to `:filter: docname in docnames`, and its comment to say why.
- [ ] **Step 5: Build** with the incremental strict build of `docs/AGENTS.md`'s command (`--fail-on-warning --keep-going`). Expected: no warning; `_build/html/developer/documentation.html` lists only Brysbaert's entry; `fuzzing.html` lists the six and renders the `fa-dice` glyph.
- [ ] **Step 6: Run** `pixi run --frozen -e geovista pytest -q tests/docs/test_readingtime_coverage.py tests/docs/test_tooltip_references.py tests/test_renumbering.py`. Expected: PASS.
- [ ] **Step 7: Commit** `docs: add the property tests and fuzzing page`.

### Task 7: Close the Row

**Files:**
- Modify: `docs/src/developer/specs/2026-12-12-fuzzing-design.md` (§9 row 1, §11), `tests/AGENTS.md`
- Create: `changelog/3087.bugfix.rst`, `changelog/3087.dependency.rst`, `changelog/3087.contributor.rst`

- [ ] **Step 1: Mark §11's rows** for §2 decisions 1, 3, 4 and 8 `✅ verified (<date>, {pull}`3087`)`, with evidence `tests/properties/test_geodesic.py`, `tests/properties/test_bridge.py`, `tests/properties/test_checks.py` (decision 1), `tests/properties/test_suite.py` (decisions 3 and 8) and `tests/properties/test_strategies.py` (decision 4); and §9 row 1 `✅ landed (<date>, {pull}`3087`)`.
- [ ] **Step 2: Update `tests/AGENTS.md`'s Directory Structure**: three directories are not modules, adding `properties/`, the property tests of fuzz spec §4.3, one `test_<module>.py` for each module they cover. Keep it under 200 lines.
- [ ] **Step 3: Write the fragments** of Call 11, citing the page by its documented path and {issue}`3086`, and humanize them; run `pixi run --frozen -e test python .github/scripts/changelog.py 3087 "changelog/3087.bugfix.rst,changelog/3087.contributor.rst,changelog/3087.dependency.rst"` and the strict build again.
- [ ] **Step 4: Verify**: `pixi run --frozen -e test check-spec-status 3087`, `pixi run --frozen -e test verification-report`, `pixi run --frozen -e geovista tests-unit "not image"`, `pre-commit run --files` on every changed file. Expected: all hold, all pass.
- [ ] **Step 5: Commit** `docs: land row 1 of the fuzz spec`, and mark the pull request ready.
