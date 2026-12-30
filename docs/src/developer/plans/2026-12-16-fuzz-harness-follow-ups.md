# Property Tests and Fuzzing: The Harness's Follow-Ups Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Land row 4 of fuzz spec §9: the harness keeps `geovista` instrumented while it fuzzes, so a module imported as a property runs is instrumented too ({issue}`3099`), a run naming properties clears their inputs alone, keeping the rest of `.fuzz` and their entries in the report ({issue}`3098`), and a replay that finds several failures is reported by the smallest of them ({issue}`3131`). It settles fuzz spec §8 items 2, 3 and 6, and closes the three issues.

**Architecture:** `_child` calls `atheris.Fuzz` inside `atheris.instrument_imports`, so the import hook stays on while libFuzzer runs, and atheris registers the counters of code it instruments late (spike 3 of §3.3). `main` clears the whole of `.fuzz` for a run of every property, and only the named properties' directories otherwise; each failing property's entry in the report goes in its own directory, and `.fuzz/report.md` is rebuilt from every entry present. The `replay` profile raises only the smallest of the failures a replay finds, so `pytest` prints it in the `E ` lines that `smallest()` reads.

**Tech Stack:** Python, Atheris (libFuzzer), Hypothesis, pytest, pixi, Sphinx.

**Spec:** `docs/src/developer/specs/2026-12-12-fuzzing-design.md` (`fuzz spec §…`): §3.3, §4.4, §4.5, §4.8 (section 6), §8 items 2, 3 and 6, and §9 row 4.

## Global Constraints

- **The unit tests never import `atheris`** (fuzz spec §4.5): a stand-in goes in `sys.modules` through `monkeypatch`, which removes it after the test.
- **Scorecard counts `import atheris` in a `.py` file** (fuzz spec §3.4), so that text stays in `fuzz/harness.py`.
- **Budgets, the workflow and the tasks are unchanged** (fuzz spec §2 decision 5, §4.6, §4.7).
- **Properties are found, never listed** (fuzz spec §4.5).
- Every pixi run is `pixi run --frozen -e <env> …`, and a direct `pytest` is prefixed `PYVISTA_OFF_SCREEN=true`. A spec citation in code stays on one line. Fragments credit ``(:user:`claude`)`` (workflow rule 4.9).

## Calls Made in This Plan

{user}`bjlittle` confirmed on 2026-12-15 that row 4 is bounded (workflow rule 2.7), with Calls 1 to 5, and added Call 10 on 2026-12-30. The rest are mine.

1. **The import hook stays on while libFuzzer runs** ({issue}`3099`): `_filter_warnings`, `atheris.Setup` and `atheris.Fuzz` move inside the `with` block of `_child`. Importing every `geovista` module inside the block would load 15 that no property reaches, `geovista.qt` and `geovista.geoplotter` among them. Spike 3 goes in §3.3.
2. **What a run clears** ({issue}`3098`): a run given no node ids clears `.fuzz` whole, as now; a run given node ids clears each one's `artifacts(node)` alone.
3. **The report**: each failing property's entry goes in `artifacts(node) / "report.md"`, and `.fuzz/report.md` is rebuilt after every run from every entry present. The run's output and exit code cover only the properties it fuzzed.
4. **The tests are in `tests/test_ci_fuzz.py`**, with a stand-in `atheris` for Call 1.
5. **The spec and the page**: §4.5 gains a sentence for each, §8 items 2 and 3 are resolved, and section 6 of the fuzzing page says that a run naming properties keeps the rest. No §2 decision is added, so none awaits a sign-off.
6. **An entry is the text the report holds today**, ``\n## `<node>`\n\n```text\n<report>\n```\n``. `.fuzz/report.md` is `# Fuzz Failures\n` and the entries of `sorted(OUT.glob("*/*/report.md"))`, which is node order, and it is removed when no entry is left. `main` writes the entries after the pool finishes, so `_fuzz` keeps its signature.
7. **A node id that `targets()` doesn't list is refused** before anything is cleared, through the parser's `error` (exit 2): a node id now names a directory to delete, and `test_x.py::../..` would name one outside `.fuzz`.
8. **An artifact from before this row holds no entries**, so a run naming properties over one rebuilds the report without the others' failures; their inputs stay, and `fuzz-replay` prints each again. Only row 2's pull request runs have uploaded one.
9. **One fragment**, `<pr>.contributor.rst`. The branch is `tests/fuzz-harness-follow-ups`; this plan is the first commit of a draft pull request labelled `agentic` and `type: testing`, which marks row 4 in progress and closes {issue}`3098`, {issue}`3099` and {issue}`3131` (workflow rules 2.3, 2.4). The spike's code goes in a comment on it (workflow rule 2.9).
10. **The misreported replay joins the row** ({issue}`3131`): the first two weekly runs reported `test_from_unstructured_valid_input` in {issue}`3118` as "exited 1, showing no failure", as its replay found two failures, which `pytest` prints as an `ExceptionGroup` in `|` lines, with no `E ` line for `smallest()` to read. It becomes §8 item 6, owed by row 4, in this plan's commit.
11. **The `replay` profile sets `report_multiple_bugs=False`**, so a replay raises only the failure with the smallest example, which `pytest` prints in `E ` lines as it prints one failure. Parsing the `|` lines instead would tie the report to how `pytest` and Hypothesis lay out a group. The report then gives one failure for each property, where {issue}`3131` asked for each failure; another shows once the first is fixed, as `fuzz-replay` shows them one at a time too.

## Review Focus

1. **A node id naming a directory outside `.fuzz`** must delete nothing. `test_a_node_that_is_no_property_deletes_nothing` (Task 2).
2. **A property fixed and fuzzed again** must leave the report, and the report go once nothing is left in it. `test_a_run_of_some_properties_keeps_the_rest` and `test_a_report_with_no_failure_left_is_removed` (Task 2).
3. **The hook left on slowing every input**, as Hypothesis imports its own modules lazily under it. Steps 1 and 4 of Task 1 time a full run before and after.
4. **Failing properties finishing in any order** must give one report in node order. `test_a_run_of_some_properties_keeps_the_rest` checks the order (Task 2).
5. **A real failure, fixed and fuzzed again by its node id**, must keep the other properties' inputs on disk. Step 5 of Task 2 runs it under Atheris.

---

### Task 1: Instrument What `geovista` Imports as a Property Runs

**Files:**
- Modify: `fuzz/harness.py` (`_child`), `tests/test_ci_fuzz.py`, `docs/src/developer/specs/2026-12-12-fuzzing-design.md` (§3.3, §4.5)

- [ ] **Step 1: Time the run as it is**: `time pixi run --frozen -e fuzz python fuzz/harness.py --runs 2000`, keeping the wall time and each `.fuzz/*/*/fuzz.log`'s last `exec/s`.
- [ ] **Step 2: Write `test_the_fuzzer_runs_with_geovista_instrumented(harness, monkeypatch)`** (fuzz spec §4.5): a `types.ModuleType("atheris")` whose `instrument_imports(include)` is a context manager recording `include` and whether it is active, `Setup(argv, callback)` does nothing, and `Fuzz()` records whether the hook is active; `monkeypatch.setitem(sys.modules, "atheris", stand_in)`, then `harness._child("tests/properties/test_geodesic.py::test_line_any_input", ["--runs", "5"])`. Assert `include == ["geovista"]` and that `Fuzz` ran with the hook active, with the message "the fuzzer ran after the import hook ended". Run `PYVISTA_OFF_SCREEN=true pixi run --frozen -e geovista pytest -q tests/test_ci_fuzz.py`. Expected: that test FAILS with that message.
- [ ] **Step 3: Move** `_filter_warnings()`, `atheris.Setup` and `atheris.Fuzz()` inside the `with` block of `_child` (Call 1), under a one-line comment that a module `geovista` imports as the property runs is instrumented as it loads. Run Step 2's command. Expected: PASS, `test_the_unit_tests_never_import_atheris` included. Then move `Fuzz()` out again: the test fails; revert.
- [ ] **Step 4: Run** Step 1's command again. Expected: exit 0, all 20 properties, `cov:` above 0 in each log, and a wall time and `exec/s` within the spread of Step 1's.
- [ ] **Step 5: Write spike 3 into §3.3**: its opening says three spikes measured choices before they were made, the first two those of §2 and the third the instrumentation of §4.5; a paragraph "**The third spike** (2026-12-15)" gives its method (a toy package whose function imports, at each call, a module raising for an input starting with the 8 bytes `GEOVISTA`; Atheris 3.1.0, Python 3.14 from the `fuzz` environment, the same machine; up to 2,000,000 inputs from seeds 1 to 3) and results (the hook ended at import, as row 2's harness ends it: never found; the module imported inside the hook: 416 to 436 inputs; the hook left on: 437 to 498), why the harness keeps the hook on (Call 1), and that its code is attached to the pull request. §4.5's sentence on importing the property modules gains that `geovista` stays instrumented while they are fuzzed, so that a module it imports as it runs is instrumented as it loads (§3.3). Humanize both. Post the spike's `run.py` and toy package as a comment on the pull request.
- [ ] **Step 6: Run** `PYVISTA_OFF_SCREEN=true pixi run --frozen -e geovista pytest -q tests/test_ci_fuzz.py tests/test_spec_conventions.py tests/test_renumbering.py` and `pre-commit run --files` on the changed files. Expected: PASS.
- [ ] **Step 7: Commit** `test: keep geovista instrumented while a property is fuzzed`.

### Task 2: Keep the Inputs of the Properties a Run Leaves Out

**Files:**
- Modify: `fuzz/harness.py` (`main`), `tests/test_ci_fuzz.py`, `docs/src/developer/fuzzing.rst`, `docs/src/developer/specs/2026-12-12-fuzzing-design.md` (§4.5)

- [ ] **Step 1: Write the tests**, each with `monkeypatch.setattr` of `harness.OUT` to `tmp_path / ".fuzz"`, `harness.REPORT` to `OUT / "report.md"`, and `harness._fuzz` to a stand-in returning a canned report per node. A, B and C are three node ids of `targets()`, each starting with `crash-old` and an entry in its directory, and in `REPORT`.
  - `test_a_run_of_some_properties_keeps_the_rest` (fuzz spec §4.5): the stand-in fails A ("A broke") and passes B; `main(["--runs", "5", A, B]) == 1`. A's `crash-old` is gone and its entry holds "A broke"; B's directory holds neither; C's `crash-old` and entry are as they were; `REPORT` is `# Fuzz Failures\n`, A's entry, then C's; `stderr` names A and not C.
  - `test_a_report_with_no_failure_left_is_removed`: only A starts with an entry; the stand-in passes A; `main(["--runs", "5", A]) == 0`, and `REPORT` does not exist.
  - `test_a_run_of_every_property_clears_fuzz`: `.fuzz/test_gone/test_x/crash-1` exists; the stand-in passes every node; `main(["--runs", "5"]) == 0`, and `.fuzz/test_gone` is gone.
  - `test_a_node_that_is_no_property_deletes_nothing`: with `OUT` at `tmp_path / "a" / ".fuzz"`, the file `tmp_path / "a" / "keep" / "x"` exists; `main(["--runs", "5", "tests/properties/test_geodesic.py::../../keep"])` raises `SystemExit` with code 2, and the file is still there.

  Run Task 1's Step 2 command. Expected: the four FAIL.
- [ ] **Step 2: Change `main`** to Calls 2, 3, 6 and 7: refuse unknown node ids, clear what Call 2 says, write each failure's entry after the pool, then rebuild or remove `REPORT`. Its `stderr` lines and exit code stay as they are, over `failed` alone.
- [ ] **Step 3: Run** Task 1's Step 2 command. Expected: PASS. Then break each clause: clear `.fuzz` whole on a run given node ids; drop the refusal; write `REPORT` from `failed` alone; leave `REPORT` when no entry is left; name the kept failures on `stderr`. Each fails its test; revert.
- [ ] **Step 4: Write the page and the spec.** In section 6 of `fuzzing.rst`, after the paragraph on the replay: once the failure is fixed, give the property's node id to `fuzz` to check the fix; a run naming properties clears their inputs alone, so the artifact's other inputs, and their entries in `.fuzz/report.md`, stay, while a run of every property starts `.fuzz` afresh. §4.5's last paragraph says the same in a sentence. Humanize both, then run the incremental strict build of `AGENTS.md`'s command with `--fail-on-warning --keep-going`. Expected: no warning.
- [ ] **Step 5: Fuzz a real failure and its fix**: make `checks.no_nan` also fail a point whose latitude is above 45, as row 2's plan did, and run `pixi run --frozen -e fuzz python fuzz/harness.py --runs 2000`. Expected: exit 1, the valid-input properties that check it named. Revert the break, then fuzz one of them by its node id. Expected: exit 0; its directory is cleared; the others' `crash-*` inputs and entries stay, and `.fuzz/report.md` lists them alone.
- [ ] **Step 6: Run** `PYVISTA_OFF_SCREEN=true pixi run --frozen -e geovista pytest -q tests/test_ci_fuzz.py tests/test_spec_conventions.py tests/test_renumbering.py tests/test_pixi_tasks.py` and `pre-commit run --files` on the changed files. Expected: PASS.
- [ ] **Step 7: Commit** `test: keep the inputs of the properties a fuzz run leaves out`.

### Task 3: Report a Replay That Finds Several Failures

**Files:**
- Modify: `tests/properties/conftest.py`, `tests/test_ci_fuzz.py`, `docs/src/developer/specs/2026-12-12-fuzzing-design.md` (§4.4)

- [ ] **Step 1: Write `test_a_replay_raises_the_smallest_of_several_failures()`** (fuzz spec §4.5): import `tests.properties.conftest`, then decorate a function of `st.integers()` that asserts `n < 10` and `n > -10` with `settings(settings.get_profile("replay"), database=None, derandomize=True)` and `given`; calling it raises `AssertionError`, and not a `BaseExceptionGroup` (`pytest.raises(AssertionError)` and `not isinstance(excinfo.value, BaseExceptionGroup)`). Run Task 1's Step 2 command. Expected: it FAILS, an `ExceptionGroup` of the two raised.
- [ ] **Step 2: Add `report_multiple_bugs=False`** to the `replay` profile in `tests/properties/conftest.py` (Call 11), and a sentence to its docstring. Run Step 1's command. Expected: PASS. Remove it again: the test fails; restore.
- [ ] **Step 3: Replay a real pair**: `pixi run --frozen -e fuzz fuzz-replay <crash-0db7e73a…>`, the 29 Dec input of {issue}`3118`'s run 52497405977 (`gh run download 52497405977 -n fuzz`), on this branch, which is from before the fix of the bridge properties in {pull}`3132`. Expected: exit 1, one failure in `E ` lines with its `Failing test case`; and `harness.smallest` of that output gives the failure, not "showing no failure".
- [ ] **Step 4: Write §4.4**: its sentence on the `replay` profile says that it raises only the smallest failure a replay finds, so the report gives one for each property (Call 11). Humanize it.
- [ ] **Step 5: Run** Task 2's Step 6 command and `pre-commit run --files` on the changed files. Expected: PASS.
- [ ] **Step 6: Commit** `test: report a replay that finds several failures by the smallest`.

### Task 4: Close the Row

**Files:**
- Modify: `docs/src/developer/specs/2026-12-12-fuzzing-design.md` (§8 items 2, 3 and 6, §9 row 4)
- Create: `changelog/<pr>.contributor.rst`

- [ ] **Step 1: Push**, and see every check pass on the pull request, `ci-fuzz` naming all 20 properties.
- [ ] **Step 2: Resolve §8 items 2, 3 and 6** in the grammar of items spec §3.2: `**🏁 Resolved** (<date>, {pull}`<pr>` · 🔎 2026-12-15, {pull}`3097` · 🎫 {issue}`3098`)`, `3099` for item 3, and `🔎 2026-12-30, {pull}`<pr>` · 🎫 {issue}`3131`` for item 6, each item's text left as it was. Mark §9 row 4 `✅ landed (<date>, {pull}`<pr>`)`.
- [ ] **Step 3: Write the fragment** of Call 9, citing the fuzzing page by its `tippy-` label, and humanize it. Run `pixi run --frozen -e test python .github/scripts/changelog.py <pr> "changelog/<pr>.contributor.rst"` and the strict build again.
- [ ] **Step 4: Update `AGENTS.md`** with any reusable lesson the row taught, keeping it under 200 lines.
- [ ] **Step 5: Verify**: `pixi run --frozen -e test check-spec-status <pr>`, `pixi run --frozen -e test verification-report`, `pixi run --frozen -e geovista tests-unit "not image"`, and `pre-commit run --files` on every changed file. Expected: all pass.
- [ ] **Step 6: Commit** `docs: land row 4 of the fuzz spec`, push, and mark the pull request ready.
