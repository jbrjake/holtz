#!/usr/bin/env python3
"""Sahjhan stop hook — blocks stop in non-terminal audit states.

A turn still ends while the session's background agents run: their
completions wake the session, and the next turn end is checked again.

Stop hook. Three enforcement layers:
1. Terminated marker: fast-path allow when daemon death already detected.
2. Daemon liveness: PID check, writes marker if dead, allows stop.
3. Cache-based state check: reads enforcement state from daemon
   (no subprocess, no timeout — fixes issue #24). Freshness gate
   only blocks when enforcement is fresh (recent sahjhan activity).

Before it blocks, or warns of a stale run, it asks the engine whether it still
takes commands on the run. An update to holtz ends a run made before it, and
holding the turn for a run no command can advance would hold it for good.

Falls back to WARN if sahjhan config is unavailable during an
active audit. See: holtz issue #19.
"""
from __future__ import annotations

import contextlib
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))

from _common import (  # noqa: E402
    ENDED_BY_UPDATE,
    SEAL_BROKEN,
    _read_init_pid,
    _write_terminated_marker,
    audit_data_dir,
    daemon_is_done,
    exit_stop_allow,
    exit_stop_block,
    exit_stop_warn,
    lost_run_pid,
    read_event,
    read_status_cache_state,
    resolve_config_dir,
    run_is_over,
    run_was_ended,
)
from _common import (
    STOP_ALLOWED_STATES as _STOP_ALLOWED_STATES,
)
from _protocol_cache import is_enforcement_fresh, read_cache  # noqa: E402
from _resolve import ensure_sahjhan, sahjhan_binary  # noqa: E402


def _try_stop_daemon(cwd: str) -> None:
    """Best-effort daemon stop for session cleanup."""
    binary = ensure_sahjhan()
    if binary is None:
        return
    config_dir, _ = resolve_config_dir(cwd)
    with contextlib.suppress(OSError, subprocess.TimeoutExpired):
        subprocess.run(
            [binary, "--config-dir", config_dir, "daemon", "stop"],
            capture_output=True,
            text=True,
            timeout=5,
            cwd=cwd,
        )


_ESCAPE = (
    "If this audit cannot be completed, the user can type holtz-stop, which "
    "stops the daemon and ends the audit; the next stop attempt then goes through."
)


def _running_background_agents(event: dict) -> list[dict]:
    """The subagents Claude Code reports in flight for this session.

    The Stop event's ``background_tasks`` lists the session's running and
    pending backgrounded work, each entry labelled by ``type`` (``subagent``
    for an Agent call). Each agent's completion wakes the session with a new
    turn, so ending this turn does not abandon the audit. An event without the
    field reports none.
    """
    tasks = event.get("background_tasks")
    if not isinstance(tasks, list):
        return []
    return [
        task for task in tasks
        if isinstance(task, dict)
        and task.get("type") == "subagent"
        and task.get("status") in ("running", "pending")
    ]


def _allow_while_agents_run(event: dict, state: str) -> None:
    """Let the turn end, saying why, when background agents are in flight."""
    count = len(_running_background_agents(event))
    if count:
        agents = "1 background agent" if count == 1 else f"{count} background agents"
        exit_stop_warn(
            f"Holtz audit in state '{state}': this turn ends while {agents} "
            "run; the session resumes as each one finishes."
        )


def _has_active_audit(cwd: str) -> bool:
    """Check if there's an active Sahjhan audit (data dir exists)."""
    return os.path.isdir(audit_data_dir(cwd))


def _allow_if_the_run_is_over(cwd: str, config_dir: str, state: str) -> None:
    """Let the turn end when the run it is held for can go no further.

    The user ended it, which the primer reports, or the engine refuses it. The
    engine is asked only on the way to a block or the stale warning, so any
    other turn end costs no subprocess, and only of a binary already here: a
    turn end is no time to download one. A check that cannot run, or a refusal
    for any other reason, leaves the block or the warning standing.
    """
    if run_was_ended(cwd):
        exit_stop_allow()
    binary = sahjhan_binary()
    if not os.path.isfile(binary):
        return
    try:
        result = subprocess.run(
            [binary, "--config-dir", config_dir, "status", "--no-gates"],
            capture_output=True, text=True, timeout=5, cwd=cwd,
        )
    except (OSError, subprocess.TimeoutExpired):
        return
    if result.returncode != 0 and SEAL_BROKEN in result.stderr:
        exit_stop_warn(run_is_over(state, config_dir, ENDED_BY_UPDATE))


def main() -> None:
    event = read_event()
    cwd = event.get("cwd", os.getcwd())
    config_dir, _ = resolve_config_dir(cwd)

    # No active run — allow stop
    if not _has_active_audit(cwd):
        exit_stop_allow()

    # Terminated audit — always allow stop
    terminated = os.path.join(audit_data_dir(cwd), "terminated")
    if os.path.isfile(terminated):
        _try_stop_daemon(cwd)
        exit_stop_allow()

    # Daemon liveness check: if the daemon is dead, the audit is
    # over (its quiz answers went with it). Allow stop and write marker
    # so future checks fast-path. Fixes issue #45 (stop loop escape).
    lost_pid = lost_run_pid(cwd)
    if lost_pid is not None:
        _write_terminated_marker(cwd, lost_pid, detected_by="stop_hook")
        exit_stop_allow()
    if _read_init_pid(cwd) is None:
        # No daemon PID file → daemon was never started or already cleaned.
        # No session key to protect → allow stop.
        exit_stop_allow()

    # Read enforcement cache directly (no subprocess, no timeout)
    cache = read_cache(cwd)

    if cache is None:
        # Daemon is alive but enforcement cache is unreachable (e.g., auth
        # failure — sahjhan #26). Fall back to status-cache.json file.
        file_state = read_status_cache_state(cwd)
        if file_state is not None:
            if file_state in _STOP_ALLOWED_STATES:
                if daemon_is_done(cwd, file_state):
                    _try_stop_daemon(cwd)
                exit_stop_allow()
            # Non-terminal state confirmed by file — block with guidance
            _allow_while_agents_run(event, file_state)
            _allow_if_the_run_is_over(cwd, config_dir, file_state)
            exit_stop_block(
                f"Audit is in state '{file_state}' (from status-cache.json fallback). "
                "You must complete the audit protocol before stopping. "
                + _ESCAPE
            )
        # Both caches unavailable — warn instead of block to avoid
        # infinite loop (issue #48 bug 1). The user can decide.
        exit_stop_warn(
            "Sahjhan data directory exists but enforcement state is unavailable "
            "(daemon cache and status-cache.json both unreadable). "
            f"Run `sahjhan --config-dir {config_dir} status` to check audit state."
        )

    current_state = cache.get("state", "")

    # Terminal or idle — allow stop
    if current_state in _STOP_ALLOWED_STATES:
        if daemon_is_done(cwd, current_state):
            _try_stop_daemon(cwd)
        exit_stop_allow()

    # Before freshness: agents that work for half an hour without a sahjhan
    # command leave the cache stale and the run alive.
    _allow_while_agents_run(event, current_state)
    _allow_if_the_run_is_over(cwd, config_dir, current_state)

    # Non-terminal state: check freshness
    # No daemon cleanup here: `finalized` is in _STOP_ALLOWED_STATES, so this
    # is a stale non-terminal audit, and the daemon may still hold a session
    # key for a potential resume.
    if not is_enforcement_fresh(cache):
        exit_stop_warn(
            f"Holtz audit in state '{current_state}' is stale: no sahjhan "
            "command has run recently, so its checks are off. To carry on, run "
            f"`sahjhan --config-dir {config_dir} status`, which turns them back "
            "on. To end the audit, the user types holtz-stop."
        )

    # Active audit, non-terminal state — block. If the file-based cache
    # disagrees with the daemon, say so: a persistent mismatch is the #57
    # signature (stale daemon state on a pre-0.14.0 sahjhan binary), and
    # diagnosing it from message-format differences alone is brutal.
    mismatch_note = ""
    file_state = read_status_cache_state(cwd)
    if file_state is not None and file_state != current_state:
        mismatch_note = (
            f" NOTE: status-cache.json says '{file_state}' while the daemon "
            f"says '{current_state}' — if this mismatch persists across "
            "turns, the sahjhan binary predates the ledger-state overlay "
            "(v0.14.0) and should be upgraded."
        )
    # #69: offer the reversible pause. From fix_loop the agent can yield the
    # turn to answer a user question without abandoning the run — this
    # preserves the daemon/session key, unlike `holtz-stop`.
    pause_hint = ""
    if current_state == "fix_loop":
        pause_hint = (
            "\nTo pause and answer a user question without losing the session, run: "
            f"sahjhan --config-dir {config_dir} transition pause "
            "(resume later with `sahjhan transition resume`)."
        )
    exit_stop_block(
        f"Audit is in state '{current_state}' which is not terminal. "
        "You must complete the audit protocol before stopping. "
        + _ESCAPE
        + pause_hint
        + mismatch_note
    )


if __name__ == "__main__":
    main()
