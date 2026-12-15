# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Tests of the fuzzing of the property tests (fuzz spec §2 decisions 2, 5 and 6)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys
import textwrap
import time
import tomllib
from typing import TYPE_CHECKING, Any

import pytest
import yaml

from tests.properties.test_suite import NOT_PROPERTIES

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import ModuleType

#: The repository root.
ROOT = Path(__file__).parents[1]

#: The harness that fuzzes the properties (fuzz spec §4.5).
HARNESS = ROOT / "fuzz" / "harness.py"

#: What ``pytest`` prints of a property that failed: the code around the failure,
#: then its error lines, the failing case among them.
FAILED = """\
tests/properties/test_geodesic.py:209: in test_npoints_valid_input
    no_nan(lats)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

values = (90.0,)

>       assert not (np.asarray(values, dtype=float) > 45).any(), "broken"
E       AssertionError: broken
E       Failing test case: test_npoints_valid_input(
E           ends=(180.0, 90.0, 180.0, 90.0),
E           include_start=False,
E       )
E       Draw 1 (npts): 1

tests/properties/checks.py:99: AssertionError
Results (0.88s):
         1 failed
"""


def _pixi() -> dict:
    """Return the manifest's ``pixi`` table."""
    with (ROOT / "pyproject.toml").open("rb") as fh:
        return tomllib.load(fh)["tool"]["pixi"]


def test_the_fuzz_environment():
    """Atheris comes from PyPI alone, into the environments that fuzz.

    fuzz spec §2 decision 5: the ``fuzz`` feature takes ``atheris`` from PyPI, as
    conda-forge has only 3.0.0, and no pip extra names it.

    """
    pixi = _pixi()
    fuzz = pixi["feature"]["fuzz"]
    assert "atheris" in fuzz["pypi-dependencies"]
    assert "atheris" not in fuzz.get("dependencies", {})
    for path in sorted((ROOT / "requirements").glob("pypi-*.txt")):
        assert "atheris" not in path.read_text(), f"{path.name} names atheris"
    for name in ("fuzz", "geovista"):
        assert "fuzz" in pixi["environments"][name]["features"], name


def test_atheris_installs_only_where_pypi_has_its_wheels():
    """The exported conda environment still installs off linux-64.

    PyPI has wheels of ``atheris`` for manylinux x86-64 alone, and no sdist. pip
    resolves the ``pip:`` section of ``requirements/geovista.yml`` as one, so
    without a marker nothing in it installs elsewhere, ``geovista`` included.

    """
    marker = "platform_machine == 'x86_64' and sys_platform == 'linux'"
    with (ROOT / "requirements" / "geovista.yml").open() as fh:
        environment = yaml.safe_load(fh)
    (pip,) = (
        entry["pip"] for entry in environment["dependencies"] if isinstance(entry, dict)
    )
    (line,) = (entry for entry in pip if entry.startswith("atheris"))
    assert line.endswith(f"; {marker}")


@pytest.fixture(scope="module")
def harness() -> ModuleType:
    """Load the harness from its path, as nothing imports it as a module."""
    spec = importlib.util.spec_from_file_location("harness", HARNESS)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _collected() -> list[str]:
    """Return the node ids ``pytest`` collects from the property modules.

    ``-qq`` lists them one to a line, as ``addopts`` passes ``-v``.

    """
    modules = [
        str(path.relative_to(ROOT))
        for path in sorted((ROOT / "tests" / "properties").glob("test_*.py"))
        if path.name not in NOT_PROPERTIES
    ]
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "pytest", "--collect-only", "-qq", *modules],
        capture_output=True,
        check=True,
        cwd=ROOT,
        text=True,
    )
    return sorted(line for line in result.stdout.split("\n") if "::" in line)


def test_the_harness_fuzzes_every_property(harness):
    """The harness fuzzes each property that ``pytest`` collects, and no other test.

    fuzz spec §2 decision 2: Atheris fuzzes the property tests themselves, so a
    new one is fuzzed with no change to the harness. A property ``pytest``
    collects as parametrized has no node id the harness can fuzz, and fails here.

    """
    collected = _collected()
    assert len(collected) == 20
    assert harness.targets() == collected


def test_the_unit_tests_never_import_atheris(harness):
    """Listing the properties leaves ``atheris`` unimported (fuzz spec §4.5)."""
    harness.targets()
    assert "atheris" not in sys.modules


def test_scorecard_finds_atheris():
    """A file of ``fuzz/`` imports Atheris, which Scorecard counts (fuzz spec §3.4)."""
    assert any(
        "import atheris" in path.read_text() for path in (ROOT / "fuzz").glob("*.py")
    )


def test_every_property_runs_outside_pytest(harness):
    """Each property runs from bytes alone, as the fuzzer hands it its input.

    A property that takes a fixture fails here, as nothing outside ``pytest``
    supplies one (fuzz spec §4.3).

    """
    for node in harness.targets():
        fuzz = harness.load(node).hypothesis.fuzz_one_input
        for buffer in (b"", bytes(256), b"\xff" * 256):
            fuzz(buffer)


def test_the_budgets(harness):
    """A weekly run fuzzes for a time from a random seed, a pull request for inputs.

    fuzz spec §2 decision 5: 120 seconds a property each week, and 2,000 inputs from
    seed 1 on a pull request, whose result then never varies. Either way, an input
    that runs for over a minute fails as a hang, long before the job's limit.

    """
    assert harness.flags([]) == ["-max_total_time=120", "-timeout=60"]
    assert harness.flags(["--runs", "2000"]) == ["-runs=2000", "-seed=1", "-timeout=60"]


#: The fuzzer's log of a property.
LOG = Path(".fuzz/test_geodesic/test_line_any_input/fuzz.log")


def test_the_report_keeps_the_smallest_example(harness):
    """The report keeps the error and the failing case, and nothing else.

    fuzz spec §2 decision 6: a failure is shown by its shrunk example.

    """
    assert harness.smallest(FAILED, 1, LOG) == (
        "AssertionError: broken\n"
        "Failing test case: test_npoints_valid_input(\n"
        "    ends=(180.0, 90.0, 180.0, 90.0),\n"
        "    include_start=False,\n"
        ")\n"
        "Draw 1 (npts): 1"
    )


def test_the_report_keeps_the_smallest_example_in_colour(harness):
    """The report reads the example from coloured output, as on GitHub Actions.

    fuzz spec §2 decision 6: the workflow sets ``PY_COLORS``, so ``pytest`` wraps
    each error line in ANSI escapes, which the report leaves out.

    """
    coloured = "\n".join(
        f"\x1b[1m\x1b[31m{line}\x1b[0m" if line.startswith("E ") else line
        for line in FAILED.split("\n")
    )
    assert harness.smallest(coloured, 1, LOG) == harness.smallest(FAILED, 1, LOG)


@pytest.mark.parametrize(
    ("output", "code", "says"),
    [
        ("", -11, "signal 11"),
        ("Results (0.88s):\n         1 passed\n", 0, "did not fail"),
        ("ERROR: file or directory not found\n", 4, "exited 4"),
    ],
)
def test_the_report_names_a_failure_it_cannot_shrink(harness, output, code, says):
    """A replay that shows no failure is reported as one, with how it ended.

    It names the replay, which may die before ``pytest`` runs, and points to the
    fuzzer's log, which holds libFuzzer's account of the failure.

    """
    report = harness.smallest(output, code, LOG)
    assert says in report
    assert "pytest" not in report
    assert report.endswith(f"See {LOG}.")


@pytest.mark.parametrize("name", ["timeout-1a2b", "oom-1a2b"])
def test_an_input_stopped_at_a_limit_is_reported_unreplayed(
    harness, monkeypatch, tmp_path, name
):
    """A hang or an exhausted memory is named from the log, never replayed.

    The replay would hang or exhaust the memory again, and on the weekly run hold the
    job until GitHub cancels it, skipping every step that reports the failure.

    """
    node = "tests/properties/test_line.py::test_line_any_input"
    commands: list[list[str]] = []

    def run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        commands.append(command)
        (harness.artifacts(node) / name).touch()
        return subprocess.CompletedProcess(command, 70, "", "")

    monkeypatch.setattr(harness, "OUT", tmp_path)
    monkeypatch.setattr(harness.subprocess, "run", run)
    _, report = harness._fuzz(node, ["--runs", "5"])
    assert len(commands) == 1, "the input was replayed"
    assert name in report
    assert "fuzz.log" in report


def _alive(pid: int) -> bool:
    """Return whether a process runs, counting an unreaped one as gone."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
    except FileNotFoundError:
        return False
    return stat.rsplit(")", 1)[1].split()[0] != "Z"


def test_a_replay_that_hangs_is_stopped_with_its_pytest(harness, monkeypatch, tmp_path):
    """A replay that runs past its limit is stopped, its ``pytest`` with it.

    A crash input can shrink into one that hangs, which libFuzzer's timeout does not
    cover, and the weekly job would then hang until GitHub cancels it, skipping every
    step that reports the failure. The report names the input and the fuzzer's log.

    """
    node = "tests/properties/test_line.py::test_line_any_input"
    out = tmp_path / "out"
    pid = tmp_path / "pytest.pid"
    stand_in = tmp_path / "harness.py"
    stand_in.write_text(
        textwrap.dedent(
            f"""\
            import subprocess, sys, time
            from pathlib import Path
            if "--child" in sys.argv:
                here = Path({str(out)!r}) / "test_line" / "test_line_any_input"
                (here / "crash-1a2b").touch()
                sys.exit(77)
            # the replay's pytest, which inherits its output
            sleeper = [sys.executable, "-c", "import time; time.sleep(20)"]
            Path({str(pid)!r}).write_text(str(subprocess.Popen(sleeper).pid))
            time.sleep(20)
            """
        )
    )
    monkeypatch.setattr(harness, "OUT", out)
    monkeypatch.setattr(harness, "__file__", str(stand_in))
    monkeypatch.setattr(harness, "SHRINK", 1, raising=False)
    start = time.monotonic()
    _, report = harness._fuzz(node, ["--runs", "5"])
    assert time.monotonic() - start < 10, "the replay ran to its end"
    assert "crash-1a2b" in report
    assert "fuzz.log" in report
    end = time.monotonic() + 5
    while _alive(int(pid.read_text())) and time.monotonic() < end:
        time.sleep(0.1)
    assert not _alive(int(pid.read_text())), "the replay's pytest outlived it"


def test_a_replay_of_a_missing_input_fails(harness, monkeypatch):
    """A replay of an input that isn't there fails, and never runs the property.

    Run afresh, the property passes, so a mistyped path or a misplaced artifact would
    seem to verify a fix.

    """

    def run(*_args: object, **_kwargs: object) -> None:
        pytest.fail("the property ran")

    monkeypatch.setattr(harness.subprocess, "run", run)
    missing = harness.OUT / "test_geodesic" / "test_npoints_valid_input" / "crash-0"
    with pytest.raises(FileNotFoundError):
        harness.replay(missing)


#: The workflow that fuzzes the properties (fuzz spec §4.6).
WORKFLOW = ROOT / ".github" / "workflows" / "ci-fuzz.yml"

#: The commands that fuzz, on a pull request and otherwise (fuzz spec §2 decision 5).
FUZZ = {
    "${{ github.event_name == 'pull_request' }}": (
        "pixi run --frozen -e fuzz fuzz --runs 2000"
    ),
    "${{ github.event_name != 'pull_request' }}": "pixi run --frozen -e fuzz fuzz",
}

#: The condition of the report, which a weekly run's failure alone meets.
WEEKLY_FAILURE = "${{ failure() && github.event_name == 'schedule' }}"


def _workflow() -> dict:
    """Return the workflow, whose ``on`` PyYAML reads as the key ``True``."""
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _steps() -> list[dict]:
    """Return the steps of the workflow's one job."""
    (job,) = _workflow()["jobs"].values()
    return job["steps"]


def _uses(steps: list[dict], action: str) -> dict:
    """Return the one step that uses the action."""
    (step,) = [step for step in steps if step.get("uses", "").startswith(f"{action}@")]
    return step


def test_the_workflow_runs_weekly_and_on_each_pull_request():
    """Every pull request fuzzes briefly from a fixed seed, and each week for longer.

    fuzz spec §2 decision 5: the weekly run fuzzes each property for 120 seconds
    from a random seed, which is the harness's default, and a pull request for
    2,000 inputs from seed 1. Every pull request runs it, as nothing filters
    their paths or branches.

    """
    on = _workflow()[True]
    assert set(on) == {"pull_request", "schedule", "workflow_dispatch"}
    assert not set(on["pull_request"] or {}) & {
        "branches",
        "branches-ignore",
        "paths",
        "paths-ignore",
    }
    assert [entry["cron"] for entry in on["schedule"]]
    steps = _steps()
    fuzz = {
        step.get("if"): step["run"].strip()
        for step in steps
        if step.get("run", "").startswith("pixi run")
    }
    assert fuzz == FUZZ
    pixi = _uses(steps, "prefix-dev/setup-pixi")["with"]
    assert pixi["environments"] == "fuzz"
    assert pixi["frozen"] is True


def test_a_failure_writes_its_examples_and_uploads_its_inputs(tmp_path, run_step):
    """A failed run shows each smallest example and keeps the inputs to replay.

    fuzz spec §2 decision 6: the examples go to the job summary, and the failing
    inputs and the example database to the ``fuzz`` artifact, which holds hidden
    directories only when told to.

    """
    steps = _steps()
    (summary,) = [
        step for step in steps if "GITHUB_STEP_SUMMARY" in step.get("run", "")
    ]
    assert summary["if"] == "${{ failure() }}"
    report = tmp_path / ".fuzz" / "report.md"
    report.parent.mkdir()
    report.write_text("# Fuzz Failures\n\nbroken\n", encoding="utf-8")
    written = tmp_path / "summary.md"
    result = run_step(summary, {"GITHUB_STEP_SUMMARY": str(written)})
    assert result.returncode == 0, result.stderr
    assert written.read_text(encoding="utf-8") == report.read_text(encoding="utf-8")

    upload = _uses(steps, "actions/upload-artifact")
    assert upload["if"] == "${{ failure() }}"
    assert upload["with"]["name"] == "fuzz"
    assert upload["with"]["path"].split() == [".fuzz", ".hypothesis/replay"]
    assert upload["with"]["include-hidden-files"] is True


#: The run a weekly failure's report links.
RUN = "https://github.com/bjlittle/geovista/actions/runs/1"


def _report_failure(
    tmp_path: Path,
    stub: Callable[[str, str], None],
    run_step: Callable[
        [dict[str, Any], dict[str, str]], subprocess.CompletedProcess[str]
    ],
    open_issue: str = "",
) -> tuple[list[str], str]:
    """Run the step reporting a weekly failure against a stand-in ``gh``.

    Returns the arguments of each call of ``gh``, and the body it was given.

    """
    (step,) = [step for step in _steps() if "gh issue" in step.get("run", "")]
    assert step["if"] == WEEKLY_FAILURE
    log, body = tmp_path / "gh.log", tmp_path / "body.md"
    stub(
        "gh",
        f'printf "%s\\n" "$*" >> "{log}"\n'
        f'if [ "$1 $2" = "issue list" ]; then printf "%s" "{open_issue}"; fi\n'
        "for ((i = 1; i < $#; i++)); do\n"
        '  if [ "${!i}" = "--body-file" ]; then j=$((i + 1)); '
        f'cp "${{!j}}" "{body}"; fi\n'
        "done",
    )
    env = {"GH_TOKEN": "token", "REPO": "bjlittle/geovista", "RUN_URL": RUN}
    result = run_step(step, env)
    assert result.returncode == 0, result.stderr
    calls = log.read_text(encoding="utf-8").splitlines()
    return calls, body.read_text(encoding="utf-8")


@pytest.mark.parametrize("open_issue", ["", "42"])
def test_a_weekly_failure_is_reported(tmp_path, stub, run_step, open_issue):
    """A weekly failure opens an issue with its examples, or comments on the open one.

    fuzz spec §2 decision 6: as ``ci-floors.yml`` does, the issue is titled
    ``chore: fuzz failure`` and labelled ``bot``, and its body holds the smallest
    examples and the link to the run. A pull request reports in its own checks.

    """
    report = tmp_path / ".fuzz" / "report.md"
    report.parent.mkdir()
    report.write_text("# Fuzz Failures\n\nbroken\n", encoding="utf-8")
    calls, text = _report_failure(tmp_path, stub, run_step, open_issue)
    assert "chore: fuzz failure" in calls[0]
    if open_issue:
        assert calls[1].startswith(f"issue comment {open_issue} ")
    else:
        assert calls[1].startswith("issue create ")
        assert "--title chore: fuzz failure" in calls[1]
        assert "--label bot" in calls[1]
    assert "broken" in text
    assert RUN in text


def test_a_weekly_failure_before_the_report_says_so(tmp_path, stub, run_step):
    """A job that fails before the fuzzing writes its report says to rerun it first.

    Its cause then more likely lies with the runner or the network than with a
    property, and there is no example to show.

    """
    _, text = _report_failure(tmp_path, stub, run_step)
    assert "failed before the fuzzing wrote its report" in text
    assert "Run the job again first." in text
    assert RUN in text
