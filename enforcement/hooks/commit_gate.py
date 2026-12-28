#!/usr/bin/env python3
"""Commit gate — blocks git commits when protocol obligations are pending.

PreToolUse hook for Bash. Reads the enforcement cache and decides:
- BLOCK git commit when prior commits are unregistered
- BLOCK all non-sahjhan Bash when stall threshold exceeded
- INJECT terse directive when soft obligations exist (pattern check due)
- ALLOW everything else silently
"""
from __future__ import annotations

import os
import shlex
import sys

sys.path.insert(0, os.path.dirname(__file__))

from _common import (  # noqa: E402
    audit_abandoned,
    exit_block,
    exit_boundary_missing,
    exit_ok,
    exit_warn,
    read_event,
    resolve_config_dir,
    run_was_ended,
)
from _protocol_cache import (  # noqa: E402
    compute_obligations,
    contains_sahjhan_cmd,
    event_actor,
    format_block,
    format_injection,
    is_enforcement_fresh,
    is_fix_loop_state,
    is_git_commit,
    is_sahjhan_cmd,
    pending_commits_for,
    read_cache_with_boundary,
)
from _registered_commits import commit_message  # noqa: E402
from _shell_norm import shell_segments  # noqa: E402


def _is_test_cmd(cmd: str) -> bool:
    """Detect test/pytest commands that should always be allowed.

    Checks each segment of a chained command so that ``cd /project &&
    pytest`` is recognized. Segmentation is ``_shell_norm``'s.
    """
    return any(
        seg.startswith(("pytest", "python -m pytest"))
        for seg in shell_segments(cmd)
    )


def _hardening_route(cwd: str, commits: list[str]) -> str:
    """How to register a commit that hardens `fault_injected` findings, or "".

    `fix_commit` refuses those findings, so naming it would be no way out. The
    batch is one commit per module naming every open finding in it, so a commit
    that names some of them is amended to hold the rest first — `--amend` is not
    a second commit, and this gate allows it.

    "" too when the ledger or git cannot say: the caller then names `fix_commit`,
    which is right for every other commit.
    """
    # Imported here because it loads the merge's parsers, and this hook runs on
    # every Bash call.
    sys.path.insert(0, os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
    from hardening_batch import TAUGHT_PREFIX, board  # noqa: PLC0415

    state, _problem = board(cwd)
    if state is None:
        return ""
    for commit in commits:
        message = commit_message(cwd, commit)
        for module, ids in state.modules.items():
            if not any(item in message for item in ids):
                continue
            rest = [item for item in ids if item not in message]
            amend = (
                f"it names only part of {module}'s fault_injected findings. Put "
                f"{', '.join(rest)} in the same commit with `git commit --amend`, then "
                if rest else ""
            )
            return (
                f"{amend}run {TAUGHT_PREFIX} --module {shlex.quote(module)} "
                "as its own Bash call before committing again."
            )
    return ""


def main() -> None:
    event = read_event()
    cmd = event.get("tool_input", {}).get("command", "")
    cwd = event.get("cwd", os.getcwd())
    config_dir, _ = resolve_config_dir(cwd)

    cache, boundary, _version = read_cache_with_boundary(cwd)

    # Before the sahjhan-command allowance, not after it. Without the
    # boundary the daemon serves nothing restricted, but `transition`,
    # `event` and `set` write the ledger straight to disk — so allowing them
    # through would let the run keep advancing while the enforcement that is
    # supposed to be gating it does nothing. The escape is not a command:
    # the user types `holtz-start`, which is a prompt, not a tool call.
    #
    # Unless the run is already over. Then that ordering costs what it was
    # buying: `_daemon_lifecycle` runs ahead of this hook, blocks a terminated
    # audit with a message that names the situation, and exempts `sahjhan
    # daemon start`/`stop` so the human can recover — and this gate revoked
    # the exemption. `audit_abandoned` is checked here rather than the
    # ordering being swapped, because freshness is False for a live audit too
    # (item 41).
    if boundary and not audit_abandoned(cwd):
        exit_boundary_missing(boundary)

    # Sahjhan commands are always allowed
    if is_sahjhan_cmd(cmd):
        exit_ok("PreToolUse")

    # Stale enforcement, or a run the user ended: pass through without blocking
    if not is_enforcement_fresh(cache) or run_was_ended(cwd):
        exit_ok("PreToolUse")

    # Unconditional: in fix_loop, git commit requires prior fix_commit
    # registration — of *this actor's* own commits (P0.3, D41). A sibling fix
    # subagent's pending commit is not evidence about this caller.
    #
    # The escape below is reachable by whichever actor this blocks, which it
    # was not before sahjhan 0.25.0/0.26.0. `fix_commit`'s two tree-reading
    # gates and its `finding_resolved` emit are anchored on the caller, so a
    # fix subagent blocked on a second commit registers the first one from its
    # own worktree: the gates read the tree holding the commit, and the emit
    # stamps that tree's hash — which is the hash the tracker charged, so this
    # charge is what discharges. The orchestrator's path is unchanged; it calls
    # from the project root, where caller and project anchor are the same
    # directory (sahjhan#46, #48; item 43).
    #
    # `item_id` is positional and required — the CLI refuses a bare
    # `transition fix_commit` — so it is named in the escape rather than left
    # for the reader to discover from a second error.
    if cache and is_fix_loop_state(cache) and is_git_commit(cmd):
        commits = pending_commits_for(cache, event_actor(event))
        if commits:
            exit_block(
                f"BLOCKED: {len(commits)} unregistered commit(s): "
                f"{', '.join(commits)}. Register from the tree holding the "
                f"commit — " + (
                    _hardening_route(cwd, commits)
                    or f"run sahjhan --config-dir {config_dir} transition "
                       f"fix_commit BH-NNN, where BH-NNN is the finding that "
                       f"commit fixes, before committing again."
                )
            )

    # Same actor the tracker charged, so what this reads is this caller's own
    # command history and not the run's aggregate traffic (P3.2).
    obligations = compute_obligations(
        cache, config_dir=config_dir, actor=event_actor(event),
    )

    if not obligations:
        exit_ok("PreToolUse")

    # Pattern analysis is owed at the batch boundary, not at every commit:
    # `iteration_boundary` and `set complete perspective` both gate on
    # `pattern_analysis_overdue`, which is how a run cannot reach a /clear or a
    # finished lens without the round. A commit is not a boundary — it lands
    # between a fix that is already written, verified and green and the ledger
    # entry naming it, so stopping there buys nothing and interrupts the cycle
    # to run a 17.9-min median analysis on top of an uncommitted tree. It stays
    # a soft obligation here, which is what `compute_obligations` emits.

    blocks_commit = any(o.get("blocks_commit") for o in obligations)
    blocks_all = any(o.get("blocks_all") for o in obligations)
    injection = format_injection(obligations, cache)

    # Hard block: stall threshold exceeded (overrides test allowance).
    # Exception: a line that runs a sahjhan enforcement subcommand — even
    # wrapped, e.g. ``cd repo && sahjhan status | head`` — is the legitimate
    # way to re-sync and clear the stall. The stall block is a nudge, not a
    # security gate, so let it through (never a git commit). #70 item 1.
    if blocks_all:
        if contains_sahjhan_cmd(cmd) and not is_git_commit(cmd):
            exit_ok("PreToolUse")
        exit_block(format_block(obligations, "blocks_all"))

    # Test commands are allowed unless stall threshold exceeded
    if _is_test_cmd(cmd):
        exit_ok("PreToolUse")

    # Hard block: git commit with unregistered prior commits
    if is_git_commit(cmd) and blocks_commit:
        exit_block(format_block(obligations, "blocks_commit"))

    # Soft injection: obligations exist but don't block this command
    if injection:
        exit_warn(injection, "PreToolUse")

    exit_ok("PreToolUse")


if __name__ == "__main__":
    main()
