#!/usr/bin/env python3
"""Daemon lifecycle — detects daemon death and terminates audit.

PreToolUse hook that:
- Detects active audit (docs/holtz/.sahjhan/ exists)
- Allows read-only tools through unconditionally (Read, Glob, Grep,
  ToolSearch, Agent, etc.) — they don't need the daemon
- Allows recovery Bash commands (sahjhan daemon start/stop) through
- Checks terminated marker (fast path for already-dead audits)
- Verifies the init-PID daemon is still alive
- If dead: writes terminated marker, blocks write-path tools
- Never restarts the daemon — the user's `holtz-start` does

The daemon holds the lens quiz bank only in memory, and the bank is writable
only in recon. Without it no further lens can complete, so a run whose daemon
died is over. The ledger itself is intact, and a new daemon can write to it.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))

from _common import (  # noqa: E402
    TERMINATED_MESSAGE,
    _write_terminated_marker,
    audit_data_dir,
    exit_block,
    exit_ok,
    lost_run_pid,
    read_event,
)
from _shell_norm import shell_segments  # noqa: E402

# Tools that don't need the daemon — read-only or infrastructure.
# These must never be blocked, even when the audit is terminated.
_PASSTHROUGH_TOOLS = frozenset({
    "Read", "Glob", "Grep", "ToolSearch", "Agent", "LSP",
    "TaskCreate", "TaskUpdate", "TaskGet", "TaskList", "TaskOutput",
    "WebFetch", "WebSearch", "SendMessage",
})

# Pattern matching sahjhan daemon start/stop commands, with optional
# nohup prefix, --config-dir flag, and shell redirections.
# Anchored with \A and terminated by an end-of-segment lookahead so that
# `rm -rf /tmp/x && sahjhan daemon start` does NOT match — the recovery
# exemption is for genuine recovery commands, not arbitrary work chained
# around them. Trailing redirects, background &, and inline assignments
# are still allowed since they're part of the recovery invocation itself.
_DAEMON_RECOVERY_RE = re.compile(
    r"\A\s*(?:nohup\s+)?(?:(?:env\s+)?\S+=\S+\s+)*"
    r"(?:\\)?sahjhan\s+(?:--config-dir\s+\S+\s+)?daemon\s+(?:start|stop)"
    r"(?:\s+\S+)*\s*\Z"
)


def _is_recovery_command(event: dict) -> bool:
    """Check if a Bash event is a sahjhan daemon start/stop command.

    Requires that every segment matches the recovery pattern. A single
    chained segment that does anything else converts the whole command
    into "arbitrary work disguised as recovery" and is denied.

    Segmentation is ``_shell_norm``'s, which is what makes that sentence
    true of ``&``. The trailing ``\\Z`` cannot enforce it alone: the
    pattern ends ``(?:\\s+\\S+)*``, so an unsplit ``sahjhan daemon start &
    rm -rf x`` reads as the recovery command with three extra arguments
    and this allowlist — live for every Bash call — returns True.
    """
    if event.get("tool_name") != "Bash":
        return False
    cmd = event.get("tool_input", {}).get("command", "")
    segments = shell_segments(cmd)
    if not segments:
        return False
    return all(_DAEMON_RECOVERY_RE.match(seg) for seg in segments)


def main() -> None:
    event = read_event()
    cwd = event.get("cwd", os.getcwd())
    tool_name = event.get("tool_name", "")

    data_dir = audit_data_dir(cwd)
    if not os.path.isdir(data_dir):
        exit_ok("PreToolUse")

    # Read-only tools pass through unconditionally — they don't need
    # the daemon and blocking them bricks the session (issue #55).
    if tool_name in _PASSTHROUGH_TOOLS:
        exit_ok("PreToolUse")

    # Already terminated — check for recovery commands, then block.
    terminated = os.path.join(data_dir, "terminated")
    if os.path.isfile(terminated):
        if _is_recovery_command(event):
            exit_ok("PreToolUse")
        exit_block(TERMINATED_MESSAGE)

    # Check init PID
    init_pid = lost_run_pid(cwd)
    if init_pid is None:
        # Alive, never tracked, or gone with no run under way.
        exit_ok("PreToolUse")

    # The daemon died with a run under way. Audit is over.
    _write_terminated_marker(cwd, init_pid, detected_by="_daemon_lifecycle")
    if _is_recovery_command(event):
        exit_ok("PreToolUse")
    exit_block(f"{TERMINATED_MESSAGE} (Daemon PID {init_pid}.)")


if __name__ == "__main__":
    main()
