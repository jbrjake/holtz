#!/usr/bin/env python3
"""Sahjhan primer — injects resume context on UserPromptSubmit.

When there's an active non-terminal Sahjhan run, this hook:
1. Checks for terminated audit (daemon died)
2. Checks that enforcement can still reach and authenticate to the daemon
3. Injects current protocol state as additional context

If the daemon is dead and the init PID confirms death, writes a
terminated marker and injects a termination message. No restart
attempts — a new daemon has a new key, the old ledger is sealed.

This hook deliberately does NOT record `context_reset`. It used to, on every
UserPromptSubmit — but UserPromptSubmit fires on ordinary typed messages and on
automated background-task notifications, neither of which resets anything, so
the awaiting_clear -> fix_loop gate opened with the full pre-reset context
intact (#79). That event now comes from session_start.py, where the host tells
us a reset actually happened.
"""
from __future__ import annotations

import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))

from _common import (  # noqa: E402
    ARM_WORD,
    BOUNDARY_MESSAGE,
    DAEMON_CLEANUP_STATES,
    DISARM_WORD,
    ENDED_BY_UPDATE,
    ENDED_WITH_DAEMON,
    IN_HOOK,
    SEAL_BROKEN,
    TERMINATED_MESSAGE,
    DaemonError,
    _daemon_request,
    _get_daemon_socket_path,
    _write_terminated_marker,
    audit_data_dir,
    exit_ok,
    exit_warn,
    lost_run_pid,
    nothing_under_way,
    read_event,
    read_status_cache_state,
    resolve_config_dir,
    run_is_over,
    run_was_ended,
)
from _protocol_cache import BOUNDARY_REFUSED, format_state_line, parse_status_text  # noqa: E402
from _protocol_cache import read_cache as read_enforcement_cache
from _resolve import ensure_sahjhan  # noqa: E402

ENFORCEMENT_FAILURE_MESSAGE = (
    "⛔ ENFORCEMENT FAILURE — STOP IMMEDIATELY\n\n"
    "The sahjhan daemon is unreachable or rejected this hook. Restricted "
    "events cannot be recorded, which means protocol gates are permanently "
    "blocked for this session.\n\n"
    "This is an unrecoverable state. Do NOT attempt to:\n"
    "- Reset the ledger (sahjhan reset)\n"
    "- Modify .sahjhan/ contents directly\n"
    "- Work around the blocked gate\n\n"
    "Report this failure to the user and wait for instructions."
)

# The word every degraded notice carries. One name, so a test asserts the fact
# rather than a reason's prose, and so the three paths cannot drift into three
# spellings of the same condition.
DEGRADED = "SAHJHAN PRIMER DEGRADED"


def _degraded(
    reason: str, boundary_refusal: str, enforcement_failed: bool
) -> str:
    """The notice that says the primer could not find out, and why (item 17).

    Composes rather than exits, so the three call sites each read as the exit
    they are and this stays a plain function of its inputs.

    All three degrade paths used to `exit_ok()`, which emits no
    `additionalContext` at all — the *same* thing the primer emits when there
    is genuinely nothing to say (no audit here, a terminal run). So "I have
    nothing for you" and "I could not find out" were byte-identical, in the
    hook whose entire job is re-injecting state after a `/clear`, and the
    `awaiting_clear → resume` design depends on it.

    The two health facts ride along because they are known by now: item 37
    moves their checks ahead of everything that can hang, so a degrade path
    that dropped them would be computing the answer and discarding it, which
    is the failure this is fixing one layer down.
    """
    message = f"{DEGRADED}: {reason}"
    if boundary_refusal:
        message += "\n\n" + BOUNDARY_MESSAGE.format(reason=boundary_refusal)
    if enforcement_failed:
        message += "\n\n" + ENFORCEMENT_FAILURE_MESSAGE
    return message


def _enforcement_status(cwd: str) -> tuple[bool, str]:
    """Probe the daemon over its socket without touching the ledger.

    Returns ``(healthy, boundary_refusal)``. The removed `context_reset` write
    used to prove health as a side effect: it failed loudly when the daemon was
    unreachable or when this hook's hash no longer matched trusted-callers.toml
    (which otherwise fails open and silently disables every gate).
    `enforcement_read` is the cheapest op behind the same peer-identity check,
    and it is a read — so keeping the signal costs no protocol state.

    A `not_found` refusal is healthy: the daemon authenticated this caller
    before dispatching the op, and an audit that hasn't written its cache yet
    simply has nothing stored. Only an authorization refusal is a failure.

    A `sandbox_required` refusal is neither — it is the daemon reporting that
    the boundary is down, which has a name and a one-word fix, and saying
    "enforcement is broken, report it and wait" for it would send the user
    hunting a bug that isn't there.
    """
    try:
        _daemon_request(_get_daemon_socket_path(cwd), {"op": "enforcement_read"})
    except DaemonError as exc:
        if exc.error == BOUNDARY_REFUSED:
            return False, exc.reason or BOUNDARY_REFUSED
        return exc.error != "auth_failed", ""
    except (OSError, ConnectionError, RuntimeError, ValueError):
        return False, ""
    return True, ""


def _refused_run(cwd: str, config_dir: str, healthy: bool) -> str:
    """What to say about a run whose config changed under it, or "" for nothing.

    Nothing is broken and nothing is unknown: an update to holtz ended the
    run. A finished one, or one that never started or that the user ended, is
    as silent here as it is on its own config.
    """
    state = read_status_cache_state(cwd)
    if state in DAEMON_CLEANUP_STATES or nothing_under_way(cwd):
        return ""
    return _run_ended(state or "unknown", config_dir, ENDED_BY_UPDATE, healthy=healthy)


def _run_ended(state: str, config_dir: str, why: str, *, healthy: bool) -> str:
    """The notice for a run that ended unfinished, with what comes next.

    What the next run needs first depends on whether a daemon serves these
    hooks: one the older plugin started refuses them, and only the user's two
    words replace it.
    """
    message = "SAHJHAN RUN ENDED: " + run_is_over(state, config_dir, why)
    if healthy:
        return message + " Do that when the user asks for an audit."
    return message + (
        " Before that, the user types `holtz-stop`, then `holtz-start`, "
        "each alone on its line. Tell them so if they ask for an audit."
    )


def main() -> None:
    event = read_event()
    cwd = event.get("cwd", os.getcwd())

    # `sandbox_control.py` runs on this same prompt and is settling the state
    # this hook would report. It also blocks the prompt, so no model reads it.
    if (event.get("prompt") or "").strip() in (ARM_WORD, DISARM_WORD):
        exit_ok()

    # No active run — nothing to inject. Check this BEFORE ensure_sahjhan()
    # so projects without an audit don't trigger the ~100MB binary download.
    data_dir = audit_data_dir(cwd)
    if not os.path.isdir(data_dir):
        exit_ok()

    # Terminated audit — inject termination message, skip everything else.
    # Also precedes the binary bootstrap so a terminated audit doesn't pay
    # the download cost to announce its own death.
    terminated = os.path.join(data_dir, "terminated")
    if os.path.isfile(terminated):
        exit_warn(TERMINATED_MESSAGE, "UserPromptSubmit")

    # Item 37 — both of these now run BEFORE anything that can hang.
    #
    # They used to sit after the `sahjhan status` subprocess, so a status that
    # timed out or exited non-zero skipped the terminated-marker write and the
    # `auth_failed` probe entirely: the hook whose job is reporting daemon
    # death stayed silent in exactly the case where the daemon died during a
    # slow status. Neither needs the binary or the ledger — the death check
    # reads a pid file and the probe opens a socket — so nothing forced them
    # to wait behind the bootstrap and the subprocess.
    #
    # Death is checked directly rather than inferred from a failed write, so a
    # daemon that dies between turns is caught on the next prompt whether or
    # not anything happened to need the socket.
    init_pid = lost_run_pid(cwd)
    if init_pid is not None:
        _write_terminated_marker(cwd, init_pid, detected_by="primer")
        exit_warn(TERMINATED_MESSAGE, "UserPromptSubmit")
    healthy, boundary_refusal = _enforcement_status(cwd)
    enforcement_failed = not healthy and not boundary_refusal

    binary = ensure_sahjhan()
    if binary is None:
        exit_warn(_degraded(
            "the sahjhan binary is unavailable — bootstrap failed, or a recent "
            "failure is suppressing retries. Protocol state cannot be read.",
            boundary_refusal, enforcement_failed,
        ), "UserPromptSubmit")

    config_dir, _ = resolve_config_dir(cwd)

    # Get current status
    try:
        cmd = [binary, "--config-dir", config_dir, "status"]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=5,
            cwd=cwd,
            env={**os.environ, IN_HOOK: "1"},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        # Named, not collapsed: these two call for opposite responses — a
        # timeout says the machine was loaded or the engine is wedged, an
        # OSError says the binary or its path is wrong — and a handler that
        # reports neither is why three sessions could not falsify anything
        # about the load-flaky primer tests. The timeout above is unchanged.
        #
        # Agents running test suites are enough load to time it out, so the
        # state sahjhan wrote at the last transition is given instead.
        cached = read_status_cache_state(cwd)
        state = (
            f"The state is '{cached}' by status-cache.json, which sahjhan writes at "
            f"every transition. Run `{binary} --config-dir {config_dir} status` for "
            "the rest."
            if cached else "Protocol state is unknown."
        )
        exit_warn(_degraded(
            f"`sahjhan status` did not complete ({type(exc).__name__}). {state}",
            boundary_refusal, enforcement_failed,
        ), "UserPromptSubmit")

    if result.returncode != 0:
        if SEAL_BROKEN in result.stderr:
            notice = _refused_run(cwd, config_dir, healthy)
            if notice:
                exit_warn(notice, "UserPromptSubmit")
            exit_ok()
        exit_warn(_degraded(
            f"`sahjhan status` exited {result.returncode}. Protocol state is "
            "unknown — the ledger or the config may be unreadable.",
            boundary_refusal, enforcement_failed,
        ), "UserPromptSubmit")

    status = parse_status_text(result.stdout)

    current_state = status.get("current_state", "")
    is_terminal = status.get("terminal", False)

    if is_terminal or not current_state:
        exit_ok()

    # An audit armed once and never started, its daemon gone: nothing to
    # resume and nothing failed. `holtz-start` arms it again. A daemon that
    # answers, if only to refuse, still has something to say below.
    if enforcement_failed and nothing_under_way(cwd):
        exit_ok()

    # Armed again after the run was ended: the ledger still reads as a run to
    # resume, and it is not one.
    if run_was_ended(cwd):
        message = _run_ended(current_state, config_dir, ENDED_WITH_DAEMON, healthy=True)
        if boundary_refusal:
            message += "\n\n" + BOUNDARY_MESSAGE.format(reason=boundary_refusal)
        exit_warn(message, "UserPromptSubmit")

    run_number = status.get("run_number", "0")
    if run_number == "0":
        # Fallback: read sahjhan's active-ledger marker directly
        active_file = os.path.join(data_dir, "active-ledger")
        try:
            with open(active_file, encoding="utf-8") as f:
                run_number = f.read().strip().replace("run-", "") or "0"
        except OSError:
            pass

    # Build resume context
    perspective = status.get("current_perspective", "unknown")
    available = status.get("available_transitions", [])

    context = (
        f"SAHJHAN RESUME CONTEXT — Run {run_number}\n"
        f"Current state: {current_state}\n"
        f"Active perspective: {perspective}\n"
    )
    if available:
        context += f"Available transitions: {', '.join(available)}\n"

    # Add lens priming if in audit/fix_loop with active perspective
    if current_state in ("audit", "fix_loop") and perspective != "unknown":
        context += f"\nLens: {perspective}. Quiz on exit. Failures restart."

    # #69: paused for a human — keep conversing, session is preserved.
    if current_state == "awaiting_human":
        context += (
            "\nPAUSED (awaiting_human): you yielded the turn to answer the user. "
            "Keep replying while they converse — the daemon and session key are "
            "preserved. When they're ready to continue the audit, run "
            f"`{binary} --config-dir {config_dir} transition resume`."
        )

    context += (
        f"\nRun `{binary} --config-dir {config_dir} status` for full state. "
        f"Run `{binary} --config-dir {config_dir} gate check <transition>` "
        f"to see what gates are blocking."
    )

    # Append enforcement state line if cache exists
    state_line = format_state_line(read_enforcement_cache(cwd))
    if state_line:
        context += "\n" + state_line

    if boundary_refusal:
        context += "\n\n" + BOUNDARY_MESSAGE.format(reason=boundary_refusal)

    if enforcement_failed:
        context += "\n\n" + ENFORCEMENT_FAILURE_MESSAGE

    context += f"\nSahjhan binary: {binary}"
    if run_number != "0":
        context += f"\nActive ledger: run-{run_number}"

    exit_warn(context, "UserPromptSubmit")


if __name__ == "__main__":
    main()
