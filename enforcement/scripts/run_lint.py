#!/usr/bin/env python3
"""Run the lint command recon recorded, for the gates that need a clean lint.

`set complete perspective` and `converge` call this. Recon records the command
in `toolchain_recorded`, or `none` for a project with no linter, which passes.
`verify_suite.py` reads the interpreter off the same event through
`recorded_toolchain`.

The agent chose the command, so it runs only in the agent's sandboxed shell. A
hook runs outside the sandbox, and `sahjhan status` evaluates gates: a hook that
asks for status sets `_common.IN_HOOK`, and this fails without running anything.

Usage, from the project directory::

    python3 run_lint.py
"""
from __future__ import annotations

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _ledger_query import IN_RECON, _hooks_dir, query_ledger, sahjhan_target  # noqa: E402

#: What recon records as the lint command of a project that has no linter.
NO_LINTER = "none"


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
        return None, "recon records one with `sahjhan event toolchain_recorded`, and did not"
    return rows[0], ""


def _in_hook() -> bool:
    sys.path.insert(0, _hooks_dir())
    from _common import IN_HOOK  # noqa: PLC0415

    return bool(os.environ.get(IN_HOOK))


def main() -> int:
    if _in_hook():
        print("FAIL: a hook runs outside the sandbox, so lint was not run", file=sys.stderr)
        return 1

    cwd = os.getcwd()
    toolchain, problem = recorded_toolchain(cwd)
    if toolchain is None:
        print(f"FAIL: no lint command: {problem}", file=sys.stderr)
        return 1

    lint = str(toolchain["lint"])
    if lint == NO_LINTER:
        print("PASS: recon recorded no linter, so lint is not checked")
        return 0

    print(f"run_lint: running {lint}", file=sys.stderr, flush=True)
    # A blocked transition shows the tail of its gate's stderr, and linters
    # report on stdout.
    code = subprocess.run(lint, shell=True, cwd=cwd, stdout=sys.stderr).returncode
    if code:
        print(f"FAIL: `{lint}` exited {code}", file=sys.stderr)
        return 1
    print(f"PASS: `{lint}`")
    return 0


if __name__ == "__main__":
    sys.exit(main())
