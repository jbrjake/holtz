#!/usr/bin/env python3
"""Run the lint command recon recorded, for the gates that need a clean lint.

`set complete perspective` and `converge` call this. Recon records the command
in `toolchain_recorded`, or `none` for a project with no linter, which passes.
`verify_suite.py` reads the interpreter off the same event through
`recorded_toolchain`.

`--can-run` is `recon_complete`'s question: would these gates be able to use
what was recorded? Nothing recorded after recon counts, so a command that cannot
start would otherwise be found when it can no longer be corrected. Lint errors
pass it. They are for the run to fix.

The agent chose the command, so it runs only in the agent's sandboxed shell. A
hook runs outside the sandbox, and `sahjhan status` evaluates gates: a hook that
asks for status sets `_common.IN_HOOK`, and this fails without running anything.

Usage, from the project directory::

    python3 run_lint.py [--can-run]
"""
from __future__ import annotations

import argparse
import os
import re
import signal
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _ledger_query import IN_RECON, _hooks_dir, query_ledger, sahjhan_target  # noqa: E402

#: What recon records as the lint command of a project that has no linter.
NO_LINTER = "none"

#: The seconds a lint gate gives the command, and the fewer `--can-run` gives it,
#: so that a busier machine later does not turn a passing linter into a slow one.
#: Both are under the gates' own `timeout`, which would kill this and not the
#: linter.
GATE_LIMIT = 60
RECON_LIMIT = 30

#: How a shell, an interpreter or a launcher says that there was nothing to run.
_NOTHING_TO_RUN = re.compile(
    r"No module named|not found|No such file or directory|No rule to make target"
)

#: How much of a linter's report a refusal repeats. sahjhan shows only the tail
#: of a gate's output, and reads it once the command has ended, so a report that
#: fills the pipe would never end. The verdict goes last, to be in that tail.
_SHOWN = 4000

#: The first bytes of a compiled executable: ELF; Mach-O in both widths and byte
#: orders; a universal binary.
_EXECUTABLE_MAGIC = (
    b"\x7fELF",
    b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe",
    b"\xca\xfe\xba\xbe",
)


def recorded_toolchain(cwd: str) -> tuple[dict | None, str]:
    """The last toolchain recorded before the run left recon.

    Returns ``(row, "")``, or ``(None, problem)``.
    """
    binary, config_dir, problem = sahjhan_target(cwd)
    if binary is None or config_dir is None:
        return None, f"cannot reach the ledger: {problem}"
    rows, problem = query_ledger(
        binary,
        config_dir,
        cwd,
        "SELECT lint, python FROM events WHERE type='toolchain_recorded' "
        f"AND {IN_RECON} ORDER BY seq DESC LIMIT 1",
    )
    if rows is None:
        return None, problem
    if not rows:
        return None, "recon has recorded no lint command and interpreter"
    return rows[0], ""


def interpreter_problem(python: str, cwd: str) -> str | None:
    """Why an interpreter is not a compiled executable, or None.

    `suite_courier.py` records no green from one that is not. Read, never run:
    the courier runs outside the sandbox. A bare name like ``python3`` resolves
    through the agent's PATH, which a hook cannot see, so only a named path is
    inspected. A file with no ``#!`` is refused too — ``sh`` runs one as a script.
    """
    if os.sep not in python:
        return None
    try:
        with open(os.path.realpath(os.path.join(cwd, python)), "rb") as fh:
            head = fh.read(4)
    except OSError as exc:
        return f"the interpreter {python} cannot be read ({exc})."
    if not head.startswith(_EXECUTABLE_MAGIC):
        return f"the interpreter {python} is not a compiled executable."
    return None


def _run(command: str | list[str], cwd: str, limit: int) -> tuple[int | None, str, str]:
    """``(exit code, stdout, stderr)``, the code None if it outlasted ``limit``.

    In a session of its own, so that stopping it stops what it started.
    """
    proc = subprocess.Popen(
        command, shell=isinstance(command, str), cwd=cwd, start_new_session=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace",
    )
    try:
        out, err = proc.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return None, "", ""
    return proc.returncode, out, err


def lint_problem(lint: str, cwd: str) -> str | None:
    """Why the lint gate fails, or None. Prints what the linter reported."""
    code, out, err = _run(lint, cwd, GATE_LIMIT)
    if code is None:
        return f"`{lint}` did not finish in {GATE_LIMIT} seconds"
    if code == 0:
        return None
    print((err + out).strip()[-_SHOWN:], file=sys.stderr)
    return f"`{lint}` exited {code}"


def unusable(lint: str, python: str, cwd: str) -> str | None:
    """Why a later gate could not use this toolchain, or None."""
    if os.sep in python:
        if problem := interpreter_problem(python, cwd):
            return problem
        code, _out, err = _run([python, "-m", "pytest", "--version"], cwd, RECON_LIMIT)
        if code != 0:
            return f"{python} does not run pytest: {err.strip()[-300:]}"
    if lint == NO_LINTER:
        return None
    code, out, err = _run(lint, cwd, RECON_LIMIT)
    if code is None:
        return f"`{lint}` did not finish in {RECON_LIMIT} seconds"
    # A linter that ran has something on stdout to say why it failed.
    nothing_ran = code and not out.strip() and _NOTHING_TO_RUN.search(err)
    if code in (126, 127) or nothing_ran:
        return f"`{lint}` did not start: {err.strip()[-300:]}"
    return None


def _in_hook() -> bool:
    sys.path.insert(0, _hooks_dir())
    from _common import IN_HOOK  # noqa: PLC0415

    return bool(os.environ.get(IN_HOOK))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the lint command recon recorded")
    parser.add_argument(
        "--can-run", action="store_true",
        help="exit 0 if the recorded command and interpreter start, whatever lint reports",
    )
    args = parser.parse_args(argv)

    if _in_hook():
        print("FAIL: a hook runs outside the sandbox, so lint was not run", file=sys.stderr)
        return 1

    cwd = os.getcwd()
    toolchain, problem = recorded_toolchain(cwd)
    if toolchain is None:
        print(f"FAIL: {problem} (`sahjhan event toolchain_recorded`)", file=sys.stderr)
        return 1
    lint, python = str(toolchain["lint"]), str(toolchain["python"])

    if args.can_run:
        if why := unusable(lint, python, cwd):
            print(f"FAIL: {why}", file=sys.stderr)
            return 1
        print("PASS: the recorded lint command and interpreter run")
        return 0

    if lint == NO_LINTER:
        print("PASS: recon recorded no linter, so lint is not checked")
        return 0
    if why := lint_problem(lint, cwd):
        print(f"FAIL: {why}", file=sys.stderr)
        return 1
    print(f"PASS: `{lint}`")
    return 0


if __name__ == "__main__":
    sys.exit(main())
