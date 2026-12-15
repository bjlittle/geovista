# Copyright (c) 2021, GeoVista Contributors.
#
# This file is part of GeoVista and is distributed under the 3-Clause BSD license.
# See the LICENSE file in the package root directory for licensing details.

"""Fuzz the property tests under Atheris (fuzz spec §4.5).

Each Hypothesis test of the property modules is fuzzed in a process of its own,
since libFuzzer cannot start twice in one, with ``geovista`` instrumented so that
Atheris steers by its coverage. An input that fails a test is replayed through
``pytest``, which shrinks it, and the smallest example goes in a report.

Run ``python fuzz/harness.py`` to fuzz every property for 120 seconds, or
``--runs N`` for N inputs each from a fixed seed, and ``--replay PATH`` to replay
an input that failed.

"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import contextlib
import importlib
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import textwrap
import tomllib
from typing import TYPE_CHECKING, Any
import warnings

from _pytest.config import parse_warning_filter
from hypothesis import settings
from hypothesis.internal.detection import is_hypothesis_test

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

#: The repository root.
ROOT = Path(__file__).resolve().parents[1]

#: The directory of the property tests.
PROPERTIES = ROOT / "tests" / "properties"

#: Where each property's failing inputs and log go, one directory each.
OUT = ROOT / ".fuzz"

#: The report of the failures, each by its smallest example.
REPORT = OUT / "report.md"

#: The seconds each property is fuzzed for by default (fuzz spec §2 decision 5).
SECONDS = 120

#: The seed of a run of a fixed number of inputs, whose result never varies.
SEED = 1

#: The seconds an input may run before libFuzzer fails it as a hang, far inside the
#: job's limit, as libFuzzer's own default of 20 minutes is not.
TIMEOUT = 60

#: The seconds a replay has to shrink a failing input, as one can shrink into an input
#: that hangs, which libFuzzer's timeout does not cover.
SHRINK = 300

#: The prefixes libFuzzer gives an input that failed.
FAILURES = ("crash-", "leak-", "oom-", "timeout-")

#: The ANSI escapes of coloured output, as ``PY_COLORS`` asks of ``pytest``.
COLOUR = re.compile(r"\x1b\[[0-9;]*m")

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _parser() -> argparse.ArgumentParser:
    """Return the parser of the command line."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    budget = parser.add_mutually_exclusive_group()
    budget.add_argument(
        "--seconds",
        type=int,
        default=SECONDS,
        help=f"fuzz each property for this long, from a random seed ({SECONDS})",
    )
    budget.add_argument(
        "--runs", type=int, help=f"fuzz each property for this many inputs, seed {SEED}"
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=os.cpu_count() or 1,
        help="the properties to fuzz at once (one for each core)",
    )
    parser.add_argument("--list", action="store_true", help="list the properties")
    parser.add_argument(
        "--replay", type=Path, help="replay an input that failed, through pytest"
    )
    parser.add_argument("--child", help=argparse.SUPPRESS)
    parser.add_argument("nodes", nargs="*", help="the properties to fuzz (all)")
    return parser


def flags(argv: Sequence[str]) -> list[str]:
    """Return libFuzzer's flags for the budget of a command line.

    Parameters
    ----------
    argv : sequence of str
        The arguments of the command line.

    Returns
    -------
    list of str
        ``-runs`` and ``-seed`` for a number of inputs, otherwise
        ``-max_total_time``, from the seed libFuzzer draws, and ``-timeout``.

    """
    args = _parser().parse_args(argv)
    if args.runs is not None:
        return [f"-runs={args.runs}", f"-seed={SEED}", f"-timeout={TIMEOUT}"]
    return [f"-max_total_time={args.seconds}", f"-timeout={TIMEOUT}"]


def targets() -> list[str]:
    """Return the node ids of the properties, which are what is fuzzed.

    A property is a Hypothesis test of a module of :data:`PROPERTIES` that is not
    among ``NOT_PROPERTIES``.

    Returns
    -------
    list of str
        The node ids, sorted, as ``pytest`` names them.

    """
    suite = importlib.import_module("tests.properties.test_suite")
    nodes = []
    for path in sorted(PROPERTIES.glob("test_*.py")):
        if path.name in suite.NOT_PROPERTIES:
            continue
        module = importlib.import_module(f"tests.properties.{path.stem}")
        nodes.extend(
            f"{path.relative_to(ROOT).as_posix()}::{name}"
            for name, test in vars(module).items()
            if name.startswith("test_")
            and is_hypothesis_test(test)
            and test.__module__ == module.__name__
        )
    return sorted(nodes)


def load(node: str) -> Callable[..., Any]:
    """Import a property by its node id.

    Parameters
    ----------
    node : str
        The node id, as ``tests/properties/test_geodesic.py::test_line_any_input``.

    Returns
    -------
    callable
        The Hypothesis test.

    """
    path, name = node.split("::")
    module = importlib.import_module(".".join(Path(path).with_suffix("").parts))
    return getattr(module, name)


def artifacts(node: str) -> Path:
    """Return the directory of a property's failing inputs and log.

    Parameters
    ----------
    node : str
        The node id.

    Returns
    -------
    Path
        ``.fuzz/<module stem>/<test>``.

    """
    path, name = node.split("::")
    return OUT / Path(path).stem / name


def _node(failure: Path) -> str:
    """Return the node id of a failing input, from its directory."""
    test = failure.resolve().parent
    return (
        f"{PROPERTIES.relative_to(ROOT).as_posix()}/{test.parent.name}.py::{test.name}"
    )


def _filter_warnings() -> None:
    """Make warnings errors, as the unit tests do, ignoring what they ignore."""
    with (ROOT / "pyproject.toml").open("rb") as fh:
        entries = tomllib.load(fh)["tool"]["pytest"]["ini_options"]["filterwarnings"]
    for entry in entries:
        warnings.filterwarnings(*parse_warning_filter(entry, escape=False))


def smallest(output: str, code: int, log: Path) -> str:
    """Return the report of a replay: its error and the failing case.

    Parameters
    ----------
    output : str
        What the replay printed.
    code : int
        Its exit code, negative for the signal that ended it.
    log : Path
        The fuzzer's log, named when the replay shows no error.

    Returns
    -------
    str
        The lines of the error ``pytest`` shows, with the smallest example
        Hypothesis found, or how the replay ended if it shows none.

    """
    lines = COLOUR.sub("", output).split("\n")
    errors = [line[1:] for line in lines if line.startswith("E ")]
    if errors:
        return textwrap.dedent("\n".join(errors)).strip("\n")
    if code < 0:
        ended = f"died of signal {-code}"
    elif code == 0:
        ended = "did not fail"
    else:
        ended = f"exited {code}, showing no failure"
    return f"The replay of the input {ended}. See {log}."


def _child(node: str, budget: list[str]) -> None:
    """Fuzz one property, in this process, until its budget is spent."""
    # imported here alone, as the unit tests load this module and never import
    # atheris (fuzz spec §4.5)
    import atheris  # noqa: PLC0415

    with atheris.instrument_imports(include=["geovista"]):
        test = load(node)
    _filter_warnings()
    prefix = f"-artifact_prefix={artifacts(node)}/"
    atheris.Setup([sys.argv[0], *budget, prefix], test.hypothesis.fuzz_one_input)
    atheris.Fuzz()


def replay(failure: Path) -> int:
    """Replay a failing input through ``pytest``, which prints its smallest form.

    The input goes to the property once more under the ``replay`` profile, which
    keeps it in that profile's database, and ``pytest`` replays and shrinks it
    from there.

    Parameters
    ----------
    failure : Path
        The input, as libFuzzer saved it.

    Returns
    -------
    int
        The exit code of ``pytest``.

    """
    # read first, as the property passes when run afresh
    data = failure.read_bytes()
    # the property tests' conftest registers the "replay" profile
    importlib.import_module("tests.properties.conftest")
    node = _node(failure)
    # a test takes its settings as it is decorated, and on GitHub Actions the "ci"
    # profile keeps no database, so the profile is loaded before the import
    settings.load_profile("replay")
    test = load(node)
    _filter_warnings()
    # the input fails, as it did under the fuzzer, and is kept as it does
    with contextlib.suppress(Exception):
        test.hypothesis.fuzz_one_input(data)
    command = [sys.executable, "-m", "pytest", "--hypothesis-profile=replay", node]
    return subprocess.run(command, check=False, cwd=ROOT).returncode  # noqa: S603


def _fuzz(node: str, budget: list[str]) -> tuple[str, str | None]:
    """Fuzz a property in a process of its own.

    Parameters
    ----------
    node : str
        The node id.
    budget : list of str
        The harness's own arguments of the budget, ``--runs`` or ``--seconds``.

    Returns
    -------
    tuple of str and (str or None)
        The node id, and the report of its failure, or None if it passed.

    """
    here = artifacts(node)
    here.mkdir(parents=True, exist_ok=True)
    log = here / "fuzz.log"
    with log.open("w") as fh:
        command = [sys.executable, __file__, "--child", node, *budget]
        code = subprocess.run(  # noqa: S603
            command, check=False, cwd=ROOT, stderr=subprocess.STDOUT, stdout=fh
        ).returncode
    if code == 0:
        return node, None
    failures = sorted(
        (path for path in here.iterdir() if path.name.startswith(FAILURES)),
        key=lambda path: path.stat().st_mtime,
    )
    if not failures:
        return node, f"The fuzzer exited {code}, saving no input. See {log}."
    if failures[-1].name.startswith(("timeout-", "oom-")):
        # a replay would hang or exhaust the memory again
        return node, f"libFuzzer stopped {failures[-1]} at its limit. See {log}."
    command = [sys.executable, __file__, "--replay", str(failures[-1])]
    # a session of its own, so that a replay stopped at its limit takes its pytest along
    with subprocess.Popen(  # noqa: S603
        command,
        cwd=ROOT,
        start_new_session=True,
        stderr=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as process:
        try:
            stdout, stderr = process.communicate(timeout=SHRINK)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            return node, (
                f"The replay of {failures[-1]} ran past {SHRINK} seconds, shrinking "
                f"it. See {log}."
            )
    return node, smallest(stdout + stderr, process.returncode, log)


def main(argv: Sequence[str] | None = None) -> int:
    """Fuzz the properties, list them, or replay a failure.

    Parameters
    ----------
    argv : sequence of str, optional
        The arguments of the command line, by default those given.

    Returns
    -------
    int
        0 if every property passed, otherwise 1, or the exit code of a replay.

    """
    argv = sys.argv[1:] if argv is None else list(argv)
    args = _parser().parse_args(argv)
    if args.child:
        _child(args.child, flags(argv))
        return 0
    if args.replay:
        return replay(args.replay)
    nodes = args.nodes or targets()
    if args.list:
        print("\n".join(nodes))
        return 0

    budget = (
        ["--runs", str(args.runs)]
        if args.runs is not None
        else ["--seconds", str(args.seconds)]
    )
    shutil.rmtree(OUT, ignore_errors=True)
    failed = {}
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for node, report in pool.map(lambda node: _fuzz(node, budget), nodes):
            print(f"{'FAILED' if report else 'passed'} {node}", flush=True)
            if report:
                failed[node] = report

    if not failed:
        return 0
    with REPORT.open("w") as fh:
        fh.write("# Fuzz Failures\n")
        for node, report in failed.items():
            fh.write(f"\n## `{node}`\n\n```text\n{report}\n```\n")
    for node in failed:
        print(f"FAILED {node}", file=sys.stderr)
    print(f"The smallest example of each failure is in {REPORT}.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
