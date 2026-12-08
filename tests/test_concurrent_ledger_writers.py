"""Concurrent ledger writers record no protocol violation (tqdm run-1, §F1).

One agent's parallel tool calls run several `sahjhan event finding` writers at
once, and every other tool call writes a `bash_command` event through
`post_tool_hook.py` and then runs `manifest verify` through `bash_guard.py`.
Each `finding` re-renders STATUS.md, PUNCHLIST.md and PUNCHLIST-ARCHIVE.md and
seals their hashes in the manifest; each `event` loads the manifest before it
appends and saves it after. sahjhan 0.28.2 held no lock across any of that, so
a run with nothing written outside sahjhan recorded permanent
`protocol_violation`s in two shapes:

- a verify that reads a rendered file between its write and its seal;
- an event that renders nothing, but loaded the manifest before another
  writer sealed, saving the old hashes back over that seal.

The engine serializes both from 0.28.3 (holtz#ho-0mvwg8q). These tests drive
the real binary, the real config and the real hooks by subprocess, and are red
on 0.28.2.
"""
from __future__ import annotations

import itertools
import json
import os
import subprocess
import sys
import threading
from collections.abc import Callable, Iterator

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS_DIR = os.path.join(REPO_ROOT, "enforcement", "hooks")

sys.path.insert(0, os.path.join(REPO_ROOT, "tests"))
from hook_runner import run_hook  # noqa: E402

pytestmark = [pytest.mark.slow, pytest.mark.integration, pytest.mark.hook_e2e]

#: Parallel `finding` writers per wave, one agent message's worth. A wave on a
#: small ledger is over in tens of milliseconds, sooner than a hook reaches its
#: own `sahjhan` call, so the writers send wave after wave for as long as the
#: hooks run, as tqdm run-1's agents did.
WAVE = 10
#: PostToolUse chains beside the waves, and the Bash calls each one makes.
CHAIN_LOOPS = 4
CHAIN_CALLS = 5
#: Rounds of findings, one at a time, beside `bash_command` recorders, each
#: round verified once quiet.
SEAL_ROUNDS = 20
SEAL_FINDINGS = 10
RECORDERS = 6


def _sahjhan(real_daemon, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(
        [real_daemon["binary"], "--config-dir", real_daemon["config_dir"], *args],
        capture_output=True, text=True, cwd=real_daemon["project_root"], timeout=60,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"sahjhan {' '.join(args)} exited {result.returncode}: {result.stderr}")
    return result


def _hook_env(real_daemon) -> dict[str, str]:
    return {**os.environ, "SAHJHAN_DAEMON_SOCKET": real_daemon["sock_path"], "CLAUDE_PLUGIN_ROOT": REPO_ROOT}


def _bash_event(real_daemon, command: str) -> dict:
    return {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_response": {"exit_code": 0, "output": ""},
        "cwd": real_daemon["project_root"],
    }


def _hook(real_daemon, name: str, command: str) -> dict:
    return run_hook(
        os.path.join(HOOKS_DIR, name), _bash_event(real_daemon, command),
        cwd=real_daemon["project_root"], env=_hook_env(real_daemon), timeout=60,
    )


def _start_run(real_daemon) -> None:
    """Run 1 active, past `run_start`, with the enforcement cache fresh."""
    _sahjhan(real_daemon, "ledger", "create", "--from", "run", "1", "--activate")
    _sahjhan(real_daemon, "transition", "run_start")
    _hook(real_daemon, "protocol_tracker.py", "sahjhan status")


def _finding_writer(real_daemon, n: int) -> subprocess.Popen:
    return subprocess.Popen(
        [real_daemon["binary"], "--config-dir", real_daemon["config_dir"],
         "event", "finding",
         "--field", "project=holtz", "--field", "run=1", "--field", "auditor=holtz",
         "--field", "phase=audit", "--field", "step=7", "--field", f"id=BH-{n:03d}",
         "--field", "severity=HIGH", "--field", "category=bug/logic",
         "--field", f"location=x.py:{n}", "--field", "perspective=component",
         "--field", "description=d", "--field", "predicted_by=1",
         "--field", "reachability=user_reachable"],
        cwd=real_daemon["project_root"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )


def _finish(writers: list[subprocess.Popen]) -> list[str]:
    """Wait for every writer; the failures, one line each."""
    failures = []
    for proc in writers:
        _out, err = proc.communicate(timeout=120)
        if proc.returncode != 0:
            failures.append(f"exit {proc.returncode}: {err.strip()}")
    return failures


def _waves(
    real_daemon, ids: Iterator[int], more: Callable[[], bool], limit: int | None = None, width: int = WAVE,
) -> list[str]:
    """Send waves of ``width`` parallel findings while ``more()``, at most ``limit``; the failures."""
    failures: list[str] = []
    for _ in itertools.count() if limit is None else range(limit):
        if not more():
            break
        failures += _finish([_finding_writer(real_daemon, next(ids)) for _ in range(width)])
    return failures


def _loop(target: Callable[[], None], calls: int | None = None, stop: threading.Event | None = None) -> threading.Thread:
    """A started thread running ``target`` ``calls`` times, or until ``stop`` is set."""

    def run() -> None:
        for _ in itertools.count() if calls is None else range(calls):
            if stop is not None and stop.is_set():
                return
            target()

    thread = threading.Thread(target=run)
    thread.start()
    return thread


def _events(real_daemon, event_type: str) -> list[dict]:
    result = _sahjhan(
        real_daemon, "query", f"SELECT * FROM events WHERE type='{event_type}'", "--format", "json",
    )
    return json.loads(result.stdout) if result.stdout.strip() else []


def _assert_clean(real_daemon, failures: list[str], recorded: int) -> None:
    """Every writer succeeded, every recorder's event landed, no violation, and the manifest verifies."""
    problems = []
    if failures:
        problems.append(f"{len(failures)} writer(s) failed, first: {failures[0]}")
    landed = len(_events(real_daemon, "bash_command"))
    if landed != recorded:
        problems.append(f"{landed} of {recorded} bash_command events landed")
    violations = [(v.get("file_path"), v.get("detail")) for v in _events(real_daemon, "protocol_violation")]
    if violations:
        problems.append(f"{len(violations)} protocol_violation(s), first: {violations[0]}")
    verify = _sahjhan(real_daemon, "manifest", "verify", check=False)
    if verify.returncode != 0:
        problems.append(f"manifest verify exited {verify.returncode}: {verify.stdout.strip()}")
    assert not problems, "with nothing written outside sahjhan:\n" + "\n".join(problems)


def test_parallel_findings_beside_the_post_tool_chain_record_no_violation(real_daemon) -> None:
    """Both shapes at once, as agents' parallel `finding` calls and other Bash calls produce them."""
    _start_run(real_daemon)

    def chain() -> None:
        _hook(real_daemon, "post_tool_hook.py", "cat README.md")
        _hook(real_daemon, "bash_guard.py", "cat README.md")

    loops = [_loop(chain, calls=CHAIN_CALLS) for _ in range(CHAIN_LOOPS)]
    failures = _waves(real_daemon, iter(range(1000)), lambda: any(loop.is_alive() for loop in loops))
    for loop in loops:
        loop.join()

    _assert_clean(real_daemon, failures, recorded=CHAIN_LOOPS * CHAIN_CALLS)


def test_a_recorder_beside_a_finding_does_not_save_old_hashes_over_its_seal(real_daemon) -> None:
    """The seal-overwrite shape alone: one renderer at a time, and no verify beside it.

    Each round sends findings one after another beside looping `bash_command`
    recorders, stops, lets the recorders finish, and only then runs
    `bash_guard`. No two renders overlap and no verify runs beside one, so a
    mismatch it finds is a recorder's manifest saved back over a seal.
    """
    _start_run(real_daemon)
    ids = iter(range(1000))
    failures: list[str] = []
    made: list[None] = []

    def record() -> None:
        _hook(real_daemon, "post_tool_hook.py", "cat README.md")
        made.append(None)

    for _ in range(SEAL_ROUNDS):
        stop = threading.Event()
        recorders = [_loop(record, stop=stop) for _ in range(RECORDERS)]
        failures += _waves(real_daemon, ids, lambda: True, limit=SEAL_FINDINGS, width=1)
        stop.set()
        for recorder in recorders:
            recorder.join()
        _hook(real_daemon, "bash_guard.py", "cat README.md")

    assert made, "no recorder ran, so none raced a seal"
    _assert_clean(real_daemon, failures, recorded=len(made))
