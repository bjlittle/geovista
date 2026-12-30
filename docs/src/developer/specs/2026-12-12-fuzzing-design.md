# Property Tests and Fuzzing Specification

```{readingtime}
```

> **Living document.** This specification is maintained alongside the code, not archived
> behind it. It states how `geovista` checks what its public API does with any input it
> may be given: property tests that run with the unit tests, and a fuzzer that runs the
> same tests each week. Read it as current; the roadmap states what has actually landed.

- **Date:** 2026-12-12 (originated; maintained since)
- **Status:** living design specification
- **Citation prefix:** `fuzz spec §…`
- **Scope:** property tests of the `bridge` constructors and the `geodesic` entry points,
  the coordinate strategies they draw from, the Atheris harness and the workflow that
  fuzzes them, and the developer guide's page on them
- **Lineage:** **fuzz spec**
- **Children:** none
- **Published:** in the specifications index

(fuzz-spec-1)=
## 1. Purpose

The unit tests check the inputs someone thought to write down. An input nobody wrote down
can still reach a public function, and two of them turned up in December 2026. A `BBox`
with `c` below 2, or `npoints` asked for no points, failed inside `pyproj` with a
`SystemError`, a `ZeroDivisionError` or a `GeodError` that named neither argument
({issue}`3081`, fixed by {pull}`3083`). A latitude beyond ±90° is worse: nothing fails,
and the answer is wrong. `geodesic` returns NaN for it, and `Transform.from_points`
carries it over the pole ({issue}`3082`).

A fuzzer found the first, in a spike run for {issue}`3079` (§3.3). That issue asks for the
Fuzzing check of OpenSSF Scorecard, which scored 0 of 10 and held `geovista`'s score at
9.1, and asks that a harness be worth having rather than one that only satisfies the
check. The second was found by hand, since the spike watched only for exceptions.

This specification gives `geovista` property tests, which state what must hold for every
input rather than for a few chosen ones, and run with the unit tests on every pull
request. A fuzzer runs the same tests each week, steering by the code it reaches, and a
failure it finds opens an issue. A page of the developer guide explains both.

(fuzz-spec-2)=
## 2. Decisions

1. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **A property checks what a
   call returns, not only what it raises.** Each property states two things of the call it
   tests. Whatever it is given, the call returns, or raises `ValueError` or `TypeError` as
   `geovista` does to refuse an argument, and any other exception fails. Given a valid
   input, the call returns, and its result meets a stated condition, such as holding no
   NaN that it was not given. The first alone is what the spike of 2026-12-09 checked
   (§3.3). It found {issue}`3081`, then reached no new code after a few minutes, and could
   never have found {issue}`3082`, where a bad latitude gives a wrong answer and no
   error. Chosen by {user}`bjlittle` on 2026-12-12, over checking exceptions alone.
2. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **The properties are
   Hypothesis tests, and Atheris fuzzes the same tests.** Each property is written once,
   as a test under `tests/properties/` that Hypothesis runs, and the harness of §4.5 hands
   each test's `fuzz_one_input` to Atheris, which steers by the coverage it measures. The
   second spike found that Atheris reaches as much code through Hypothesis as on its own,
   once the strategies draw the special values of §2 decision 4, and finds every failure
   sooner (§3.3). Hypothesis also shrinks a failure to its smallest input, and draws
   plausible coordinates where Atheris's own decoder almost never does. `pyvista` uses
   Hypothesis in its unit tests (§3.2), and workflow rule 1.5 asks us to follow it. Chosen
   by {user}`bjlittle` on 2026-12-12, over a harness of Atheris alone and over
   ClusterFuzzLite (§5).
3. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **The unit tests run the
   properties on every pull request, and run them the same way each time.** On GitHub
   Actions, Hypothesis loads its built-in `ci` profile, which derandomises it, turns off
   its deadline and its example database, and prints the blob that replays a failure. A
   pull request's result then never changes from one run to the next, and
   `pytest --hypothesis-profile=ci` reproduces it locally. Searching for new inputs is the
   weekly run's job (§2 decision 5).
4. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **The coordinate strategies
   draw the special values on purpose.** Every property draws its coordinates from one
   module of strategies, which mixes Hypothesis's floats with ±inf, NaN, ±90, ±180 and 0.
   Fed bytes by Atheris, Hypothesis drew no infinite value from 200,000 random byte
   strings, so the refusal of an infinite coordinate (positions spec §4.1) went unexplored
   until the special values were added (§3.3).
5. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **Atheris runs weekly, for a
   fixed time on each property, in a pixi environment of its own.** `atheris` comes from
   PyPI, as conda-forge has only 3.0.0, into a `fuzz` feature; pixi builds only for
   `linux-64`, where its wheels are. The weekly run fuzzes each property for 120 seconds,
   longer than the second spike needed to find every failure. A pull request fuzzes each
   property for 2,000 inputs from seed 1, a few seconds each at the spikes' speeds, so a
   change that breaks the harness fails on its own pull request, with a result that does
   not vary.
6. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **A failure of the weekly run
   opens an issue that shows its shrunk example.** The job replays each failing input
   through `pytest`, so that Hypothesis prints its smallest form, and opens an issue
   labelled `bot`, or comments on the open one, as `ci-floors.yml` does. The failing
   inputs are uploaded with the run, to replay locally.
7. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **The fuzzing is reported,
   never required.** Neither the job's check on a pull request nor the weekly run joins
   the required checks of `main`, as with the benchmarks (bench spec §2 decision 4). The
   property tests are unit tests, and are required as the unit tests are.
8. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **The properties cover the
   `bridge` constructors and the `geodesic` entry points, and leave out `crs.from_wkt`.**
   These read what a caller passes in, and the first spike found its gap among them.
   `from_wkt` reached 7 edges of `geovista`'s code in 5 minutes, since its parser is
   PROJ's, in C++, which OSS-Fuzz already fuzzes as its `proj4` project.
9. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **A known defect waits in an
   open item, never in a failing or skipped property.** A property that a reported defect
   would fail lands with the fix, so the unit tests and the weekly run stay green on
   `main`, and each failure they report is new. {issue}`3082` is the first (§8 item 1),
   as {user}`bjlittle` agreed on 2026-12-12.
10. **🤝 Agreed** (2026-12-12, {user}`bjlittle`, {pull}`3085`) — **A page of the developer
    guide explains the property tests and the fuzzing, and how to work with them.** It
    says what each technique is, with references for the curious, why `geovista` uses
    them, how they follow `pyvista`, how they run, and how to write a property and
    reproduce a failure (§4.8). Chosen by {user}`bjlittle` on 2026-12-12, over a section of
    the Testing page.

(fuzz-spec-3)=
## 3. What Exists Today

(fuzz-spec-3-1)=
### 3.1 In `geovista`

There are no property tests and no fuzzer. Neither `hypothesis` nor `atheris` appears in
`pyproject.toml`, `requirements/` or `.github/`, though `.gitignore` already ignores
`.hypothesis/`. Pixi builds every environment for `linux-64` alone.

`pytest`'s configuration turns every warning into an error (`filterwarnings = "error"`),
and collects every module under `tests/` for its doctests (`--doctest-modules`), so a
module there that imports a package missing from the `test` environment fails the
collection.

A scheduled workflow that fails reports itself: each job of `ci-floors.yml` opens an issue
labelled `bot` and `new: issue` when its weekly run fails, or comments on the issue already
open under the same title.

The [first Scorecard run on `main`](https://github.com/bjlittle/geovista/pull/3075#issuecomment-7532057997)
scored `geovista` 9.1, with the Fuzzing check at 0 ({issue}`3079`).

(fuzz-spec-3-2)=
### 3.2 In `pyvista`

As read on 2026-12-12, at commit `7e0fff04` of `pyvista`'s `main`, `pyvista` lists
`hypothesis` among its test dependencies and imports it in 12 of its test modules,
`tests/conftest.py` among them. They cover, among others, its filters, geometric objects
and sources, readers and themes, and most of their `@settings` suppress the health check
on function-scoped fixtures. It runs no fuzzer: there is no `.clusterfuzzlite` directory
and no module importing `atheris`.

(fuzz-spec-3-3)=
### 3.3 The Spikes

Two spikes measured the choices of §2 before they were made, as workflow rule 2.9 asks.
Both instrumented `geovista` alone, on a 22-core WSL2 machine, under Python 3.14 from the
`geovista` environment's lock and Atheris 3.1.0 from PyPI. Both treated `ValueError` and
`TypeError` as a proper refusal.

**The first spike** (2026-12-09) fuzzed each target with Atheris alone for 5 minutes, in
parallel, for 2,725,067 runs in all, watching for any other exception. The four `Transform`
constructors, `from_points`, `from_1d`, `from_2d` and `from_unstructured`, raised nothing
else in 0.4 to 1 million runs each, and reached no new code after a few minutes, at
about 200 edges. `crs.from_wkt` reached 7 edges. `BBox(...).mesh` found the point counts
of {issue}`3081`. Testing that by hand found {issue}`3082`: a `BBox` with a corner at
latitude 100 gave 131,070 NaN points of 132,098. Its harness was not kept.

**The second spike** (2026-12-12) compared two harnesses on the same property checks, run
against `c7117dd2`, from before {pull}`3083`, with Hypothesis 6.173.2. One drew its inputs
with Atheris's `FuzzedDataProvider`, and the other through Hypothesis strategies, handing
each test's `fuzz_one_input` to Atheris. Both drew any float, 1 to 8 points, and `c` from
−4 to 64. The `BBox` checks failed a finite corner beyond ±90° that was accepted, and any
NaN from finite corners within ±90°. The `from_points` checks required a latitude within
±90°, and a round trip through `from_cartesian` that returned each latitude, and each
longitude away from the poles, within 1e-4°. Each pairing ran for three seeds of 5
minutes, all twelve at once:

| Against `c7117dd2` | Atheris alone | Hypothesis through Atheris | Adding the special values |
|---|---|---|---|
| `BBox`, edges reached | 148 to 149 | 137 to 138 | 148 within 10 s, on each seed |
| `from_points`, edges reached | 190 | 179 to 189 | not run |
| `from_points`, inputs a second | 777 to 840 | 595 to 681 | not comparable |
| `BBox`, every failure found by the slowest seed | 138 s | 67 s | 25 s |

The last column ran three seeds for 60 seconds, three at once, so its speed is not
comparable with the others, while its edges are. Every run found every kind of failure:
the latitude of {issue}`3082` within 5 seconds, and the three errors of {issue}`3081`.

Replaying each corpus under `coverage` named the gaps. Hypothesis's `BBox` gap was one
path, the refusal of an infinite coordinate: fed bytes, Hypothesis drew no infinite value
from 200,000 random byte strings, and NaN from 0.03% of them, where `ConsumeFloat` gave
0.76% and 0.39%. `ConsumeFloat` spreads its values over the whole range of a double,
though, so only 3.14% of them fell within ±90, mostly 0.0 from an exhausted input, against
22% from Hypothesis. The harness of Atheris alone never explored the round trip beyond the
single point (0, 0), and Hypothesis's corpus reached `from_cartesian`'s branches. Adding
±inf, NaN, ±90, ±180 and 0 to Hypothesis's floats closed its gap (§2 decision 4).

Run as unit tests, derandomised with 100 examples, the same properties found the four
`BBox` failures in 1.6 seconds and shrank each to its smallest input: a latitude of 91,
and `c` of −1, 0 and 1. The latitude of `from_points` took 0.6 seconds. On `main` at
`59c927a6`, after {pull}`3083`, only the latitude failures of {issue}`3082` remained. The
spike's code is attached to {pull}`3085`.

(fuzz-spec-3-4)=
### 3.4 What Scorecard Reads

Scorecard's Fuzzing check looks for the project in OSS-Fuzz, for ClusterFuzzLite, or for
fuzz functions in a language it knows. Its documentation lists Go, and property-based
testing libraries for Haskell, JavaScript, TypeScript and Erlang, but not Python. The
source of v5.7.0, the version that scored `geovista`, counts any `.py` file that contains
`import atheris` ({issue}`3079`). It does not see Hypothesis in Python, so the property
tests alone would leave the check at 0.

(fuzz-spec-4)=
## 4. Design

(fuzz-spec-4-1)=
### 4.1 The Dependencies and Environments

`hypothesis` joins `[tool.pixi.feature.test.dependencies]`, and
`requirements/pypi-optional-test.txt` with the same floor and ceiling, as
`tests/test_dependency_ceilings.py` and `tests/test_dependency_floors.py` require. It is on
conda-forge, at 6.173.2 when this was written.

`atheris` joins a new `fuzz` feature as a PyPI dependency. conda-forge has only 3.0.0,
and PyPI's 3.1.0 has wheels for CPython 3.12 to 3.14 on `manylinux` x86-64 alone, so it
joins no pip extra, which every platform installs. The feature joins the `geovista`
environment, which holds everything, and a new `fuzz` environment of the `devs`, `test`,
`fuzz` and newest Python features, which the workflow installs.

(fuzz-spec-4-2)=
### 4.2 The Coordinate Strategies

`tests/properties/strategies.py` holds the strategies every property draws from:

| Strategy | Draws |
|---|---|
| `coordinates()` | any float, mixed with ±inf, NaN, ±90, ±180 and 0 |
| `longitudes()` | finite floats within ±360, mixed with ±180 and 0 |
| `latitudes()` | finite floats within ±90, mixed with ±90 and 0 |

A property draws `coordinates()` to check what a call raises, and `longitudes()` and
`latitudes()` for a valid input, whose result it checks. Counts such as `c` and `npts`
are drawn from a range wide enough to cross each minimum and bounded above, so that one
example stays quick. Longitudes stop at ±360, since a longitude of 1e15 degrees keeps too
few digits of its angle for a round trip to check.

(fuzz-spec-4-3)=
### 4.3 The Properties

The properties are tests named `test_<module>.py` under `tests/properties/`, one module
for each `geovista` module they cover. Each target has two, as §2 decision 1 sets out:

- **Any input.** Drawn from `coordinates()` and the counts' wide ranges, the call returns
  or raises `ValueError` or `TypeError`. The input is also drawn from the target's valid
  inputs, since an input of arbitrary coordinates is mostly refused at the first check.
  Drawn from `coordinates()` alone, five of the six `geodesic` properties still passed
  with the refusals of {issue}`3081` removed.
- **A valid input.** Drawn from `longitudes()`, `latitudes()` and counts at or above
  their minimum, the call returns, and its result meets the conditions below.

| Target | A valid input's result |
|---|---|
| `geodesic.BBox(...).mesh`, `panel`, `wedge` | no NaN point |
| `geodesic.npoints`, `npoints_by_idx` | the number of points asked for, none NaN, each latitude within ±90° |
| `geodesic.line` | no NaN point, each latitude within ±90° |
| `Transform.from_points` | each position recovered through `from_cartesian`: its latitude within 1e-4°, and its longitude within 1e-4° away from a pole |
| `Transform.from_1d`, `from_2d`, `from_unstructured` | no NaN point, and the round trip of `from_points` wherever the constructor keeps the given positions as its points |

A property takes no `pytest` fixture, since the harness calls it outside `pytest`; what it
needs, it draws or builds itself. A warning that `geovista` documents for an input, such
as the one for a dropped point (positions spec §4.5), is expected where the input calls
for it. Any other warning fails, as `filterwarnings = "error"` makes it fail elsewhere in
the unit tests.

Until row 3 of §9 lands, neither property says anything of a finite latitude beyond ±90°:
`coordinates()` draws one, and the call returns. Row 3 adds a third property to each
target the rule covers, that such a latitude is refused with `ValueError` (§8 item 1).

(fuzz-spec-4-4)=
### 4.4 In the Unit Tests

The properties are collected with the rest of `tests/` and run in every job that runs the
unit tests. On GitHub Actions, Hypothesis loads its `ci` profile itself (§2 decision 3).
`tests/properties/conftest.py` turns off Hypothesis's deadline for a local run too, as the
`ci` profile does, so that a slow example fails neither, and registers a `replay` profile,
which keeps an example database in a directory, for §4.5.

(fuzz-spec-4-5)=
### 4.5 The Harness

The harness is `fuzz/harness.py`, outside `tests/`, so that the unit tests never import
`atheris`. It imports the property modules with `geovista` instrumented, and fuzzes every
test it finds there that Hypothesis runs, so a new property is fuzzed with no change to
the harness or the workflow. libFuzzer cannot start twice in one process, so each test is
fuzzed in a process of its own:

- for a time, with a random seed, on the weekly run;
- for 2,000 inputs, from seed 1, on a pull request.

The harness applies the unit tests' warning filters once `geovista` is imported, so that a
property passes or fails the same way under both. When a test fails, libFuzzer saves the
input that failed it. The harness hands that input once more to `fuzz_one_input` under the
`replay` profile, which writes it to the example database, then runs the test with
`pytest --hypothesis-profile=replay`, which replays it, shrinks it and prints the
smallest example. It fuzzes every test before it exits, and exits non-zero if any failed,
naming each.

(fuzz-spec-4-6)=
### 4.6 The Workflow

`.github/workflows/ci-fuzz.yml` runs weekly on a `schedule`, on `workflow_dispatch` and on
`pull_request`, in one job that installs the `fuzz` environment with
`prefix-dev/setup-pixi` and `--frozen`. A run of a pull request is cancelled by a newer
one. Each action is pinned to a commit, as `zizmor` requires. The workflow sets
`permissions: {}`, and the job has `contents: read`, and `issues: write` for the report,
each with the comment `tests/test_ci_permissions.py` asks for.

When a run fails, the job writes each failure's smallest example to its summary, and
uploads the failing inputs and the example database as an artifact. A weekly run that
fails opens an issue titled `chore: fuzz failure` with the examples and a link to the
run, or comments on the issue already open under that title (§2 decision 6).

(fuzz-spec-4-7)=
### 4.7 The Tasks

Two tasks join the `fuzz` feature:

| Task | Runs |
|---|---|
| `fuzz` | `python fuzz/harness.py`, fuzzing every property for the seconds given, 120 by default, or for the number of inputs given, from a fixed seed |
| `fuzz-replay` | the replay of §4.5, for an input given by its path |

Each gets its row on the `packaging` page and on the page of §4.8, and `FEATURE_PAGES` in
`tests/test_pixi_tasks.py` maps the `fuzz` feature to that page. `MANIFEST.in` prunes
`fuzz`, as it prunes `benchmarks`, so `check-manifest` passes.

(fuzz-spec-4-8)=
### 4.8 The Developer Page

`docs/src/developer/fuzzing.rst`, titled "Property Tests and Fuzzing", joins the developer
guide after Testing, with a card on its index. It opens with its reading time, and its
sections are:

1. **What they are.** A property test states what must hold for every input, and its
   tool generates inputs and shrinks a failure to its smallest form, an idea that began
   with QuickCheck. A fuzzer runs a program on vast numbers of machine-made inputs, and a
   coverage-guided one, such as libFuzzer and Atheris, keeps the inputs that reach new
   code. Here the two meet: Atheris drives the property tests.
2. **Why `geovista` uses them.** {issue}`3081` and {issue}`3082`, with their smallest
   examples, and the Fuzzing check of {issue}`3079`.
3. **Following `pyvista`.** `pyvista` runs Hypothesis in its unit tests (§3.2), which
   `geovista` follows, and `geovista` adds a fuzzer, which `pyvista` does not run.
4. **How they run.** With the unit tests on every pull request, and under Atheris each
   week and briefly on every pull request, with an issue for a weekly failure.
5. **Writing a property.** The strategies of §4.2 and the two properties of §4.3, with an
   example.
6. **Reproducing a failure.** From a pull request's reproduce blob, or from a weekly run's
   artifact with `fuzz-replay`.
7. **References.**

Its references are BibTeX entries in `docs/src/refs.bib`, each tagged `internal` and cited
with `:cite:t:`, as the Documentation page cites its reading rate:

- Claessen and Hughes, "QuickCheck: a lightweight tool for random testing of Haskell
  programs", ICFP 2000, doi:10.1145/351240.351266;
- MacIver, Hatfield-Dodds and many contributors, "Hypothesis: A new approach to
  property-based testing", JOSS 4(43), 2019, doi:10.21105/joss.01891;
- MacIver and Donaldson, "Test-Case Reduction via Test-Case Generation: Insights from the
  Hypothesis Reducer", ECOOP 2020, doi:10.4230/LIPIcs.ECOOP.2020.13;
- Miller, Fredriksen and So, "An empirical study of the reliability of UNIX utilities",
  Communications of the ACM 33(12), 1990, doi:10.1145/96267.96279;
- Manes et al., "The Art, Science, and Engineering of Fuzzing: A Survey", IEEE
  Transactions on Software Engineering 47(11), 2021, doi:10.1109/TSE.2019.2946563;
- Zeller et al., *The Fuzzing Book*, <https://www.fuzzingbook.org/>.

It links the documentation of Hypothesis, Atheris and libFuzzer, Scorecard's Fuzzing
check, and `pyvista`'s tests. The Documentation page's bibliography lists every entry
tagged `internal`, so its filter is narrowed to the entries it cites, or the new ones
would show there too. The Testing page's Unit Tests section points to the new page.

Row 1 of §9 writes the page without section 4's account of the fuzzing, which row 2 adds,
and row 3 adds the latitude property to section 5's example.

(fuzz-spec-4-9)=
### 4.9 What This Design Leaves Alone

- **`crs.from_wkt`**, and every other path into PROJ's parsers, which OSS-Fuzz fuzzes
  (§2 decision 8).
- **Plotting and rendering.** `GeoPlotter` draws what it is given, and the image tests
  check what it draws.
- **Keeping a corpus between runs.** Each weekly run starts from nothing, as the spikes
  did, and both reached all the code they would find within a minute or two.
- **Counts large enough to exhaust memory.** The strategies bound `c` and `npts` above.
- **The other `geovista` modules.** A property of another module is added as any test is,
  and the harness fuzzes it with no change (§4.5).

(fuzz-spec-5)=
## 5. Alternatives Considered

- **Checking exceptions alone.** The smallest harness, and the one the first spike ran.
  It finds a crash, and never a wrong answer such as {issue}`3082` (§2 decision 1).
- **A harness of Atheris alone**, decoding its own inputs with `FuzzedDataProvider`. One
  dependency, and the closest to the first spike. Nothing would run on a pull request,
  the properties would live outside the tests, and a failure would arrive as bytes. Its
  floats are almost never a plausible coordinate, so matching Hypothesis would need input
  shaping written by hand, which is what strategies already are (§3.3).
- **ClusterFuzzLite**, around either harness. It fuzzes briefly on each pull request and
  reports a crash to code scanning, but builds in a Docker image of its own, apart from
  the locked pixi environment every other job uses, and the spikes showed a short
  scheduled run is enough.
- **Hypothesis alone.** The property tests without a fuzzer catch everything the spikes
  found, but Scorecard does not see Hypothesis in Python (§3.4), and nothing would search
  beyond the derandomised examples.
- **OSS-Fuzz.** It runs a project's harness continuously, but accepts a project with "a
  significant user base and/or" one "critical to the global IT infrastructure", and
  reports through its own tracker.
- **The latitude property marked `xfail`.** It would land the property before the fix,
  but libFuzzer stops a test at its first failure, so a known one would end that test's
  fuzzing within seconds each week and hide any other failure behind it
  (§2 decision 9).

(fuzz-spec-6)=
## 6. Testing

- A property is shown to work by breaking it, as workflow rule 2.6 asks: the pull request
  that adds one shows it failing on a commit with the defect it guards, as the second
  spike showed of `BBox` on `c7117dd2` (§3.3), or with the condition it checks broken on
  purpose.
- A test reads the harness's list of fuzz targets and holds it to the Hypothesis tests
  that `pytest` collects under `tests/properties/`, so a property cannot go unfuzzed.
- A test reads `fuzz/` and finds `import atheris` in a `.py` file, which is what
  Scorecard counts (§3.4).
- `tests/test_ci_permissions.py` holds the workflow's permissions,
  `tests/test_pixi_tasks.py` each new task to its rows, and
  `tests/test_dependency_ceilings.py` and `tests/test_dependency_floors.py` the pins of
  `hypothesis`.
- The workflow is its own test: row 2 of §9 lands only once a run of it on its pull
  request has fuzzed every property, and a run with a condition broken on purpose has
  failed with its smallest example in the job summary.

(fuzz-spec-7)=
## 7. Scope

In scope are the two dependencies and the `fuzz` feature and environment, the strategies,
the properties of §4.3, the harness, its two tasks, `ci-fuzz.yml`, the `MANIFEST.in`
entry, the developer page and its references, and their tests. So is the latitude rule
that §8 item 1 owes to row 3 of §9. Out of scope are the paths of §4.9, making the fuzzing
a required check (§2 decision 7), and fixing a defect the fuzzing finds after this
specification's rows have landed, which is raised as an issue as any bug is.

(fuzz-spec-8)=
## 8. Open Items

Each carries the grammar of items spec §3.2.

1. **❓ Open** (🔎 2026-12-12, {pull}`3085` · 🎯 row 3 of §9 · 🎫 {issue}`3082`) — **A
   latitude beyond ±90° is accepted silently.** `geodesic` returns NaN for it, and
   `Transform.from_points` carries it over the pole, so that a point at latitude 100 lands
   at 80 on the opposite meridian. The first spike found it by hand, and both harnesses of
   the second within seconds (§3.3). The positions spec leaves a position given out of
   range to a later rule (positions spec §4.8), and that rule settles three questions
   first: where the check falls for a projected `crs`, whose `ys` are in metres; whether a
   latitude just past 90 from rounding is refused, allowed or clamped; and which
   constructors it covers, with the radians that `npoints` accepts.

2. **❓ Open** (🔎 2026-12-15, {pull}`3097` · 🎯 row 4 of §9 · 🎫 {issue}`3098`) — **A run of
   some properties deletes the saved inputs of all.** The harness clears `.fuzz` at the
   start of every run, so fuzzing a fixed property again loses the rest of a downloaded
   `fuzz` artifact, and its report.

3. **❓ Open** (🔎 2026-12-15, {pull}`3097` · 🎯 row 4 of §9 · 🎫 {issue}`3099`) — **A module
   `geovista` imports at call time is not instrumented.** `atheris.instrument_imports`
   covers only the modules imported while the harness loads a property, so libFuzzer gets
   no coverage from one such as `geovista.core`, which `geovista.transform` imports as it
   runs. No property reaches one yet.

4. **❓ Open** (🔎 2026-12-15, {pull}`3097` · 🎯 row 5 of §9 · 🎫 {issue}`3100`) — **`atheris`
   has no wheels for CPython 3.15.** The `fuzz` and `geovista` environments track the
   newest Python, so they won't solve on 3.15 until `atheris` publishes wheels for it
   ([google/atheris#114](https://github.com/google/atheris/issues/114)), unless the `fuzz`
   feature stays on 3.14 meanwhile.

5. **❓ Open** (🔎 2026-12-15, {pull}`3097` · 🎯 row 6 of §9 · 🎫 {issue}`3101`) —
   **`ci-locks.yml` adds the marker of `atheris`.** pixi's `env-markers` would carry it
   from the manifest into `requirements/geovista.yml`, but SchemaStore's pixi schema,
   which `validate-pyproject` reads, is at pixi 0.81 and lacks the key, which pixi added
   in 0.86.

6. **❓ Open** (🔎 2026-12-30, {pull}`3133` · 🎯 row 4 of §9 · 🎫 {issue}`3131`) — **A replay
   that finds several failures is reported as showing none.** Hypothesis raises the failures
   as an `ExceptionGroup`, which `pytest` prints in lines starting with `|`. The harness
   builds its report from the lines starting with `E `, so it finds none. The first two
   weekly runs reported `test_from_unstructured_valid_input` this way in {issue}`3118`.

(fuzz-spec-9)=
## 9. Roadmap

| # | Scope | Status |
|---|---|---|
| 1 | The property tests: `hypothesis` (§4.1), the strategies (§4.2), the properties of the `bridge` constructors and the `geodesic` entry points (§4.3, §4.4), and the developer page (§4.8) | ✅ landed (2026-12-14, {pull}`3087`) |
| 2 | The fuzzing: the `fuzz` feature and environment (§4.1), the harness (§4.5), the workflow (§4.6), the tasks (§4.7), and the page's account of them (§4.8) · 🔗 after row 1 | ✅ landed (2026-12-15, {pull}`3097`) |
| 3 | Latitudes beyond ±90°: the rule refusing them, added to the positions spec, the fix in `geodesic` and `bridge`, and the properties that check it (§4.3, §8 item 1) · 🔗 after row 1 | 📋 not started |
| 4 | The harness's follow-ups: a run of some properties keeps the inputs of the rest, the modules `geovista` imports at call time are instrumented, and a replay that finds several failures is reported (§4.5, §8 items 2, 3 and 6) · 🔗 after row 2 | 🚧 in progress ({pull}`3133`) |
| 5 | The `fuzz` feature on CPython 3.15 (§4.1, §8 item 4) | 💡 candidate: `atheris` publishes wheels for CPython 3.15 |
| 6 | The marker of `atheris` moved into the manifest's `env-markers`, and the edit in `ci-locks.yml` withdrawn (§4.1, §8 item 5) | 💡 candidate: SchemaStore's pixi schema has `env-markers` |

Statuses follow docs spec §3.6. Each row lands in a pull request of its own. Row 1 is
worth having on its own: its properties catch {issue}`3081` on every pull request. Row 2
earns the Fuzzing check of {issue}`3079`, and fuzzes the properties as they stand when it
lands. Row 3 owes §8 item 1. Its pull request first adds the rule to the positions spec,
a small amendment that may share the pull request (workflow rule 2.1), with the decision
and the row the positions spec needs for it, then fixes {issue}`3082` and adds the
property, so the rule, its fix and its check land together.

Row 4 owes §8 items 2 and 3, which the review of row 2 left, and item 6, which the first
weekly runs found. Rows 5 and 6 owe §8 items 4 and 5, and wait on other projects, `atheris`
and SchemaStore, so each is a `candidate` (items spec §2 decision 8), revisited by hand.

(fuzz-spec-10)=
## 10. References

- {issue}`3079`, which asks for the Fuzzing check, {issue}`3081` and {pull}`3083`, which
  the first spike found and fixed, and {issue}`3082`, which §8 item 1 tracks.
- workflow rule 1.5, which points the choice of tools at `pyvista`'s, and workflow rule
  2.9, which asks for the spikes.
- Hypothesis's `fuzz_one_input`, which hands a test to a fuzzer:
  <https://hypothesis.readthedocs.io/en/latest/reference/api.html#hypothesis.core.HypothesisHandle.fuzz_one_input>
- Atheris: <https://github.com/google/atheris>
- libFuzzer: <https://llvm.org/docs/LibFuzzer.html>
- Scorecard's checks, the Fuzzing check among them:
  <https://github.com/ossf/scorecard/blob/main/docs/checks.md>
- OSS-Fuzz's project for PROJ: <https://github.com/google/oss-fuzz/tree/master/projects/proj4>
- `pyvista`'s tests: <https://github.com/pyvista/pyvista/tree/main/tests>
- The sources of §4.8, cited on the developer page.

(fuzz-spec-11)=
## 11. Verification

Each row follows ledger spec §3.4.

| Decision | Row | Status | Evidence |
|---|---|---|---|
| §2 decision 1 | row 1 of §9 | ✅ verified (2026-12-14, {pull}`3087`) | `tests/properties/test_geodesic.py`, `tests/properties/test_bridge.py`, `tests/properties/test_checks.py` |
| §2 decision 2 | row 2 of §9 | ✅ verified (2026-12-15, {pull}`3097`) | `tests/test_ci_fuzz.py` |
| §2 decision 3 | row 1 of §9 | ✅ verified (2026-12-14, {pull}`3087`) | `tests/properties/test_suite.py`, `tests/test_ci_tests.py` |
| §2 decision 4 | row 1 of §9 | ✅ verified (2026-12-14, {pull}`3087`) | `tests/properties/test_strategies.py` |
| §2 decision 5 | row 2 of §9 | ✅ verified (2026-12-15, {pull}`3097`) | `tests/test_ci_fuzz.py` |
| §2 decision 6 | row 2 of §9 | ✅ verified (2026-12-15, {pull}`3097`) | `tests/test_ci_fuzz.py` |
| §2 decision 7 | row 2 of §9 | ✍️ signed off (2026-12-15, {user}`bjlittle`, {pull}`3097`) | Checked in review that neither the `fuzz properties` check of `ci-fuzz.yml` nor its weekly run is among the required checks of `main`. |
| §2 decision 8 | row 1 of §9 | ✅ verified (2026-12-14, {pull}`3087`) | `tests/properties/test_suite.py` |
| §2 decision 9 | row 3 of §9 | ⏳ pending | |
| §2 decision 10 | row 2 of §9 | ✍️ signed off (2026-12-15, {user}`bjlittle`, {pull}`3097`) | Checked in review that the page says what each technique is, with references, why `geovista` uses them, how they follow `pyvista`, how they run, and how to write a property and reproduce a failure. |
