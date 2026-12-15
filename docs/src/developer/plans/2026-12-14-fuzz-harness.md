# Property Tests and Fuzzing: The Fuzzing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Land row 2 of fuzz spec §9: the `fuzz` feature and environment, the Atheris harness that fuzzes every property, its two tasks, `ci-fuzz.yml`, and the developer page's account of them, which verifies fuzz spec §2 decisions 2, 5 and 6, with §2 decision 7 signed off in review. It earns the Fuzzing check of {issue}`3079`, and leaves that issue open.

**Architecture:** `fuzz/harness.py` lists the Hypothesis tests of the property modules and fuzzes each in a child process of its own, under Atheris with `geovista` instrumented, handing libFuzzer the test's `fuzz_one_input`. A failing input is replayed in a fresh process through the `replay` profile of row 1 and then `pytest`, whose smallest example goes into a report. `ci-fuzz.yml` runs the harness weekly for a time and on each pull request for a fixed number of inputs, and a weekly failure opens or comments on an issue.

**Tech Stack:** Python, Atheris (libFuzzer), Hypothesis, pytest, pixi, GitHub Actions, Sphinx.

**Spec:** `docs/src/developer/specs/2026-12-12-fuzzing-design.md` (`fuzz spec §…`): §2 decisions 2, 5, 6 and 7, §4.1 (`atheris` and the `fuzz` environment), §4.5, §4.6, §4.7, §4.8 (sections 1, 4 and 6), §6 and §9 row 2.

## Global Constraints

- **The unit tests never import `atheris`** (fuzz spec §4.5): it is imported only inside the harness's child, and `tests/` loads the harness without it.
- **Scorecard counts `import atheris` in a `.py` file** (fuzz spec §3.4), so that text stays in `fuzz/harness.py`.
- **`atheris` comes from PyPI, never conda-forge**, into a `fuzz` feature, and joins no pip extra (fuzz spec §4.1).
- **Budgets** (fuzz spec §2 decision 5): weekly, 120 seconds a property from a random seed; a pull request, 2,000 inputs a property from seed 1.
- **Reported, never required** (fuzz spec §2 decision 7): nothing here touches the required checks of `main`.
- **Properties are found, never listed** (fuzz spec §4.5): a new property is fuzzed with no change to the harness or the workflow.
- Warnings are errors, under the harness as under `pytest`. Every pixi run is `pixi run --frozen -e <env> …`, and a direct `pytest` is prefixed `PYVISTA_OFF_SCREEN=true`. Fragments credit ``(:user:`claude`)`` (workflow rule 4.9). Each action is pinned to a commit, and the workflow sets `permissions: {}` (`tests/test_ci_permissions.py`).

## Calls Made in This Plan

{user}`bjlittle` confirmed on 2026-12-14 that row 2 is bounded (workflow rule 2.7), with Calls 1 to 6. The rest are mine.

1. **The weekly run fuzzes one property per core**, `--jobs` defaulting to `os.cpu_count()`: 20 properties at 120 seconds is 40 minutes one after another, about 10 on a hosted runner's 4 cores. A pull request's run uses the same pool.
2. **`ci-fuzz.yml` runs on every pull request, with no path filter**, as `ci-benchmarks.yml` does.
3. **The harness fuzzes the property modules**: each `tests/properties/test_*.py` not in `NOT_PROPERTIES` of `tests/properties/test_suite.py`, which it imports, and in each, every module-level function that `hypothesis.internal.detection.is_hypothesis_test` accepts.
4. **The `fuzz` feature joins `geovista` alone** of the existing environments, as §4.1 says, not `geovista-py313` or `geovista-py314`.
5. **§2 decision 7 is `✍️ signed off`** by {user}`bjlittle` in review, as bench spec §2 decision 4 was, since the required checks of `main` are a setting no test can read.
6. **§2 decision 6 is verified by a test that reads the workflow**: its report step runs only on `schedule`, so no run before the merge can open the issue.
7. **`atheris = ">=3.1.0,<4"`** under `[tool.pixi.feature.fuzz.pypi-dependencies]`, with the comment that conda-forge has only 3.0.0 and PyPI's wheels are `manylinux` x86-64 for CPython 3.12 to 3.14. The environment is `fuzz = { features = ["devs", "fuzz", "py314", "test"], solve-group = "default" }`, unsuffixed and so on the newest Python, as `tests/test_python_support.py` asks.
8. **Where things go.** Each property's inputs and log go in `.fuzz/<module stem>/<test>/` (`crash-*` from libFuzzer's `-artifact_prefix`, and `fuzz.log`), the report in `.fuzz/report.md`, and the examples in row 1's `.hypothesis/replay`. `.gitignore` gains `.fuzz/`, and `MANIFEST.in` gains `prune fuzz` after `prune docs`.
9. **The child** is `python fuzz/harness.py --child <node id>`: inside `atheris.instrument_imports(include=["geovista"])` it imports `geovista` and the property module, then applies the unit tests' warning filters, each entry of `[tool.pytest.ini_options].filterwarnings` in order through `_pytest.config.parse_warning_filter(entry, escape=False)` and `warnings.filterwarnings`, as `pytest` applies them; then `atheris.Setup` and `atheris.Fuzz` with the test's `hypothesis.fuzz_one_input`.
10. **libFuzzer's flags**: weekly `-max_total_time=<seconds>` and no `-seed`, so libFuzzer draws one; a pull request `-runs=2000 -seed=1`. Its other defaults stand, and the job's `timeout-minutes: 60` bounds a hang.
11. **The replay** is `python fuzz/harness.py --replay <crash path>`, in a process without `atheris`: it reads the node id from the path's two parents, imports `tests.properties.conftest`, loads the `replay` profile *before* importing the property module, since a test takes its settings when decorated and on GitHub Actions the `ci` profile keeps no database; hands the input to `fuzz_one_input`, expecting it to raise; then runs `python -m pytest --hypothesis-profile=replay <node id>`. The report keeps, for each failure, the `Falsifying example:` block `pytest` prints and its `E ` lines; where there are none, as when the replay passes or dies of a signal, it says so with the exit code.
12. **`ci-fuzz.yml`** has one job, `fuzz`, on `ubuntu-latest`, scheduled `"47 2 * * 2"` (Tuesdays, clear of the other weekly runs), with `ci-floors.yml`'s `env`, `defaults` and report step. Two steps run the harness: `pixi run --frozen -e fuzz fuzz --runs 2000` if `github.event_name == 'pull_request'`, and `pixi run --frozen -e fuzz fuzz` otherwise. On `failure()` a step appends `.fuzz/report.md` to `$GITHUB_STEP_SUMMARY`, and another uploads `.fuzz` and `.hypothesis/replay` as the artifact `fuzz`, with `include-hidden-files: true`, as `actions/upload-artifact` leaves out hidden directories otherwise. Its concurrency is `ci-benchmarks.yml`'s, cancelling a pull request's run only.
13. **The tests are `tests/test_ci_fuzz.py`**, which declares no `CHECK`, as `tests/test_ci_floors.py` and `tests/test_benchmarks.py` declare none. It loads the harness with `importlib.util.spec_from_file_location`, and reads the workflow with PyYAML, under which `on:` is the key `True`.
14. **The page.** Section 4, ":fa:`gears` How They Run" (`gears` is already branded in `color.css`), goes between "Following pyvista" and "Writing a Property", with labels `gv-developer-fuzzing-running` and its `tippy-` twin and a `Pixi Tasks` table of `fuzz` and `fuzz-replay`. `FEATURE_PAGES` maps `"fuzz": "fuzzing"`. The Testing page's CI table gains a `ci-fuzz.yml` row with its badge, as every test workflow has one; §4.8 does not ask for it, so the pull request names it (workflow rule 1.2).
15. **One fragment**, `<pr>.contributor.rst`, as `atheris` reaches no user. The branch is `tests/fuzz-harness`; this plan is the first commit of a draft pull request labelled `agentic`, `type: testing` and `type: gha`, which marks the row in progress (workflow rules 2.3, 2.4) and names {issue}`3079` without closing it (workflow rule 4.4).

## Review Focus

1. **A failure on the weekly run, where the `ci` profile keeps no database**, must still reach the report with its smallest example. Step 5 of Task 2 runs the broken harness under `CI=true`; Task 5 sees it on GitHub.
2. **A property that cannot run outside `pytest`**, one taking a fixture or parametrized, would fail every input under Atheris. `test_every_property_runs_outside_pytest` and the node ids of `test_the_harness_fuzzes_every_property` (Task 2).
3. **An artifact uploaded empty**, its hidden directories dropped. `test_a_weekly_failure_is_reported` (Task 4), and Task 5 replays the downloaded artifact.
4. **One failing property stopping the rest.** Step 5 of Task 2 breaks one condition and sees the other properties still fuzzed and the exit name each failure.
5. **A crash that is no Python exception**, a signal such as {issue}`3088`'s, which `pytest` cannot shrink. `test_the_report_names_a_failure_it_cannot_shrink` (Task 2).

---

### Task 1: The `fuzz` Feature and Environment

**Files:**
- Modify: `pyproject.toml`, `pixi.lock`, `.gitignore`, and whatever `ci-locks.yml`'s exports rewrite
- Create: `tests/test_ci_fuzz.py`

- [ ] **Step 1: Write `test_the_fuzz_environment`** (fuzz spec §2 decision 5): `atheris` is a key of the manifest's `feature.fuzz.pypi-dependencies` and not of `feature.fuzz.dependencies`; no `requirements/pypi-*.txt` names it; `fuzz` is among the features of the `fuzz` and `geovista` environments. Run `PYVISTA_OFF_SCREEN=true pixi run --frozen -e geovista pytest -q tests/test_ci_fuzz.py`. Expected: FAIL.
- [ ] **Step 2: Add the feature and environment of Calls 4 and 7**, then `pixi lock`, `pixi list -e fuzz atheris` (3.1.0), and `.fuzz/` in `.gitignore`. Re-run `ci-locks.yml`'s two `export` commands for its environment, and keep what they change.
- [ ] **Step 3: Break each clause** (workflow rule 2.6): `atheris` under `dependencies`; a line of it in `requirements/pypi-optional-test.txt`; `fuzz` dropped from `geovista`. Each fails Step 1's test; revert.
- [ ] **Step 4: Run** Step 1's command and `tests/test_python_support.py tests/test_dependency_ceilings.py tests/test_dependency_floors.py tests/test_floors.py`. Expected: PASS.
- [ ] **Step 5: Commit** `build: add the fuzz environment`.

### Task 2: The Harness

**Files:**
- Create: `fuzz/harness.py`
- Modify: `MANIFEST.in`, `tests/test_ci_fuzz.py`

**Interfaces:**
- Produces, in `fuzz/harness.py`: `SECONDS = 120`; `SEED = 1`; `OUT: Path` (`<root>/.fuzz`); `REPORT: Path` (`OUT / "report.md"`); `targets() -> list[str]`, sorted node ids `tests/properties/<module>::<test>`; `flags(*, seconds: int | None = None, runs: int | None = None) -> list[str]`, libFuzzer's budget flags of Call 10; `smallest(output: str, code: int) -> str`, the report entry of Call 11; `main(argv: list[str] | None = None) -> int`. The command line: `[--seconds N | --runs N] [--jobs N] [node id ...]` fuzzes, `--list` prints `targets()`, `--replay PATH` replays, and `--child NODE` is the child of Call 9. It exits 1 if any property failed, naming each on `stderr`, after fuzzing every one.

- [ ] **Step 1: Write the tests.**
  - `test_the_harness_fuzzes_every_property` (fuzz spec §2 decision 2, §6): `targets()` equals the node ids `python -m pytest --collect-only -q` prints for the property modules of Call 3, so a property the harness misses, or one `pytest` collects as parametrized, fails.
  - `test_the_unit_tests_never_import_atheris` (fuzz spec §4.5): after loading the harness and calling `targets()`, `"atheris" not in sys.modules`.
  - `test_scorecard_finds_atheris` (fuzz spec §3.4, §6): a `fuzz/*.py` holds the text `import atheris`.
  - `test_every_property_runs_outside_pytest`: each target's `hypothesis.fuzz_one_input` returns, without raising, for `b""`, `bytes(256)` and `b"\xff" * 256`.
  - `test_the_budgets` (fuzz spec §2 decision 5): `flags(runs=2000)` holds `-runs=2000` and `-seed=1`; `flags(seconds=SECONDS)` holds `-max_total_time=120` and no `-seed=`; `SECONDS == 120`.
  - `test_the_report_keeps_the_smallest_example` (fuzz spec §2 decision 6): given a canned `pytest` output, `smallest(output, 1)` holds its `Falsifying example:` block and its `E ` lines, and none of its other lines.
  - `test_the_report_names_a_failure_it_cannot_shrink`: `smallest("", -11)` and `smallest(<a passing run's output>, 0)` say the input did not replay, with the code.

  Run Task 1's command. Expected: FAIL, as there is no harness.
- [ ] **Step 2: Write `fuzz/harness.py`** to the Interfaces and Calls 1, 3, 8 to 11, with the copyright header and `from __future__ import annotations`; it puts the repository root on `sys.path`, and runs the children from a thread pool of `--jobs` workers, each writing its `fuzz.log`. Add `prune fuzz` to `MANIFEST.in`.
- [ ] **Step 3: Run** Task 1's command. Expected: PASS. Then break each clause: drop one module from `targets()`; `import atheris` at the top of the harness; reword the import; `-seed=2`; let `smallest` keep every line. Each fails its test; revert.
- [ ] **Step 4: Fuzz** with `pixi run --frozen -e fuzz python fuzz/harness.py --runs 2000`. Expected: exit 0, all 20 properties, libFuzzer's `cov:` above 0 in each log, in a few minutes.
- [ ] **Step 5: Break a condition**: make `checks.no_nan` also fail a point whose latitude is above 45. Run Step 4 under `CI=true`. Expected: exit 1, naming the valid-input properties that check it, the others fuzzed; `.fuzz/report.md` holds each one's `Falsifying example:`; `pixi run --frozen -e fuzz python fuzz/harness.py --replay <one crash path>` prints it again. Revert.
- [ ] **Step 6: Commit** `test: add the fuzz harness`.

### Task 3: The Tasks and the Developer Documentation

**Files:**
- Modify: `pyproject.toml`, `tests/test_pixi_tasks.py`, `docs/src/developer/fuzzing.rst`, `docs/src/developer/packaging.rst`, `docs/src/developer/testing.rst`

- [ ] **Step 1: Add the tasks** of fuzz spec §4.7 to the `fuzz` feature: `fuzz`, `cmd = "python fuzz/harness.py"`, "Fuzz every property under Atheris, for 120 seconds each, or for --runs inputs from seed 1"; and `fuzz-replay`, `cmd = "python fuzz/harness.py --replay"`, "Replay an input that failed the fuzzer through pytest, printing its smallest example". pixi appends what follows the task's name. Map `"fuzz": "fuzzing"` in `FEATURE_PAGES`.
- [ ] **Step 2: Write the page.** Section 1 ends "Here the two meet: Atheris drives the property tests." Section 4 (Call 14) tells how they run: with the unit tests on every pull request under the `ci` profile; under Atheris, each property in a process of its own with `geovista` instrumented, weekly for 120 seconds and on every pull request for 2,000 inputs from seed 1; reported and never required; and on a weekly failure, the job summary, the `fuzz` artifact and the `chore: fuzz failure` issue. Its `Pixi Tasks` table has both tasks. Section 6 adds reproducing a weekly failure: `gh run download <run id> --name fuzz` at the repository root, then `pixi run --frozen -e fuzz fuzz-replay .fuzz/<module>/<test>/crash-<hash>`. Humanize it.
- [ ] **Step 3: Add the task rows** to `packaging.rst`'s `Pixi Tasks` table, under the `fuzz` feature as its table groups them, and the `ci-fuzz.yml` row of Call 14 to `testing.rst`'s CI table, with a `|ci-fuzz|` badge and link defined as `|ci-floors|`'s are.
- [ ] **Step 4: Build** with the incremental strict build of `docs/AGENTS.md`'s command (`--fail-on-warning --keep-going`). Expected: no warning, and the `gears` glyph rendered.
- [ ] **Step 5: Run** `PYVISTA_OFF_SCREEN=true pixi run --frozen -e geovista pytest -q tests/test_pixi_tasks.py tests/docs/test_readingtime_coverage.py tests/docs/test_tooltip_references.py tests/test_renumbering.py`. Expected: PASS.
- [ ] **Step 6: Commit** `docs: tell how the fuzzing runs`.

### Task 4: The Workflow

**Files:**
- Create: `.github/workflows/ci-fuzz.yml`
- Modify: `tests/test_ci_fuzz.py`

- [ ] **Step 1: Write the tests.**
  - `test_the_workflow_runs_weekly_and_on_each_pull_request` (fuzz spec §2 decision 5, §4.6): the triggers are `schedule`, `workflow_dispatch` and `pull_request`, with no `paths` or `branches`; the step run on `pull_request` runs `pixi run --frozen -e fuzz fuzz --runs 2000`, and the other runs `pixi run --frozen -e fuzz fuzz` with nothing after it; `setup-pixi` installs `fuzz` with `frozen: true`.
  - `test_a_weekly_failure_is_reported` (fuzz spec §2 decision 6): on `failure()`, a step appends `.fuzz/report.md` to `$GITHUB_STEP_SUMMARY` and one uploads `.fuzz` and `.hypothesis/replay` with `include-hidden-files: true`; the report step runs on `failure()` of a `schedule` alone, names `chore: fuzz failure`, comments on the open issue of that title, or creates one with `--label bot`, and its body holds `.fuzz/report.md` and the run's link.

  Expected: FAIL, as there is no workflow.
- [ ] **Step 2: Write `ci-fuzz.yml`** to Calls 2 and 12, with `permissions: {}` and the job's `contents: read` and `issues: write` under the comment `tests/test_ci_permissions.py` asks for, and the actions pinned as `ci-floors.yml` and `ci-benchmarks.yml` pin them. The report's guide link is the page's `gv-developer-fuzzing-reproducing` section.
- [ ] **Step 3: Run** the tests and `pre-commit run --files .github/workflows/ci-fuzz.yml` (`zizmor`). Expected: PASS. Then break each clause: add `paths:`; `--runs 200`; drop `include-hidden-files`; let the report run on `pull_request`; drop `--label bot`. Each fails its test; revert.
- [ ] **Step 4: Run** `PYVISTA_OFF_SCREEN=true pixi run --frozen -e geovista pytest -q tests/test_ci_permissions.py tests/test_ci_fuzz.py`. Expected: PASS.
- [ ] **Step 5: Commit** `ci: fuzz the properties weekly and on each pull request`.

### Task 5: Prove the Workflow on Its Pull Request

- [ ] **Step 1: Push**, and watch `ci-fuzz` on the pull request. Expected: success, its log naming all 20 properties (fuzz spec §6).
- [ ] **Step 2: Push Task 2 Step 5's broken condition** as a commit of its own. Expected: `ci-fuzz` fails; its summary shows each `Falsifying example:`; the report step is skipped; the `fuzz` artifact holds `.fuzz` and `.hypothesis/replay`, and replaying it locally after `gh run download` prints the same example.
- [ ] **Step 3: Revert** that commit with `git revert`, push, and see `ci-fuzz` pass again. Record both runs, and every break of Tasks 1, 2 and 4, in a comment on the pull request (workflow rule 2.6).

### Task 6: Close the Row

**Files:**
- Modify: `docs/src/developer/specs/2026-12-12-fuzzing-design.md` (§9 row 2, §11)
- Create: `changelog/<pr>.contributor.rst`

- [ ] **Step 1: Ask {user}`bjlittle`** to confirm that neither `ci-fuzz`'s check nor its weekly run is among the required checks of `main` (Call 5).
- [ ] **Step 2: Mark §11's rows**: §2 decisions 2, 5 and 6 `✅ verified (<date>, {pull}`<pr>`)`, with `tests/test_ci_fuzz.py` as evidence of each; §2 decision 7 `✍️ signed off (<date>, {user}`bjlittle`, {pull}`<pr>`)`, "Checked in review that neither `ci-fuzz`'s `fuzz` check nor its weekly run is among the required checks of `main`."; and §9 row 2 `✅ landed (<date>, {pull}`<pr>`)`.
- [ ] **Step 3: Write the fragment** of Call 15, citing the page by its documented path, and humanize it; run `pixi run --frozen -e test python .github/scripts/changelog.py <pr> "changelog/<pr>.contributor.rst"` and the strict build again.
- [ ] **Step 4: Update `AGENTS.md`** with any reusable lesson the row taught, such as `upload-artifact`'s hidden files, if it bit; keep it under 200 lines.
- [ ] **Step 5: Verify**: `pixi run --frozen -e test check-spec-status <pr>`, `pixi run --frozen -e test verification-report`, `pixi run --frozen -e geovista tests-unit "not image"`, `pre-commit run --files` on every changed file. Expected: all hold, all pass.
- [ ] **Step 6: Commit** `docs: land row 2 of the fuzz spec`, and mark the pull request ready.
