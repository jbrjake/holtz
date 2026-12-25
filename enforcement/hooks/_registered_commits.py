"""Which charged commits the ledger knows about.

A commit made during a run is charged to the actor who made it until a
`finding_resolved` carries it. Two writers produce one: `transition fix_commit`
for a fix, and `hardening_batch_courier.py` for a hardening commit. Both
discharge by the rule here, so a commit is registered on one definition.
"""
from __future__ import annotations

import re
import subprocess

from _common import resolve_config_dir
from _protocol_cache import (
    Resolutions,
    pending_commits,
    pending_commits_discharged,
    registered_resolutions,
    same_commit,
)
from _resolve import ensure_sahjhan


def ledger_resolutions(cwd: str) -> Resolutions | None:
    """What the ledger says is registered, or None when it cannot be asked.

    Split from the discharge below because the two answer to different things:
    this is the ledger's answer and does not move when the enforcement blob
    does, whereas the buckets it is subtracted from are re-read on a
    ``version_conflict`` retry. Asking the ledger once and re-deriving the
    buckets per attempt keeps a retry from paying for a second query.
    """
    binary = ensure_sahjhan()
    if binary is None:
        return None
    config_dir, _ = resolve_config_dir(cwd)
    return registered_resolutions(binary, config_dir, cwd)


#: How `fix_commit`'s own gate identifies the commit it is registering:
#: ``git log -1 --format=%B | grep -q '{{item_id}}'``. `%B` and not `%s`
#: because `fixer-brief.md` passes the item id as a *second* ``-m``, so it
#: is in the body; the trailing ``--`` because a charged hash is a bare
#: revision and a file of the same name would otherwise make git ambiguous.
_MESSAGE_ARGV = ("git", "log", "-1", "--format=%B")

#: A charge is whatever `_parse_commit_hash` read out of `git commit`'s output,
#: including the literal ``unknown`` it falls back to. Only something shaped
#: like an abbreviation is worth handing to git.
_HASH = re.compile(r"[0-9a-f]{7,40}\Z")


def last_commit(places: list[str]) -> str:
    """The newest commit `git commit` made in any of ``places``, or ``""``.

    Read from HEAD's reflog, so a rebase or a checkout later on the same line
    does not change the answer.
    """
    newest = (0, "")
    for place in places:
        try:
            result = subprocess.run(
                ["git", "log", "-g", "-1", "--grep-reflog=^commit", "--format=%ct %h"],
                capture_output=True, text=True, timeout=5, cwd=place,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        made, _, commit_hash = result.stdout.strip().partition(" ")
        if result.returncode == 0 and _HASH.match(commit_hash):
            newest = max(newest, (int(made), commit_hash))
    return newest[1]


def commit_message(cwd: str, commit_hash: str) -> str:
    """``commit_hash``'s full message, or ``""`` when git cannot say.

    Every failure is the empty string, and the caller treats that as "no
    match": no repository, a pruned object, a hash that was never one. That is
    the safe direction here — an unanswerable question keeps the charge, and
    keeping a charge costs a nudge while losing one loses the gate.

    A rebase leaves the pre-rewrite commit unreachable, not absent, so this
    resolves it; and a linked worktree shares the object store with the main
    checkout, so the orchestrator's ``cwd`` can read a subagent's commit.
    """
    if not _HASH.match(commit_hash):
        return ""
    try:
        result = subprocess.run(
            [*_MESSAGE_ARGV, commit_hash, "--"],
            capture_output=True, text=True, timeout=5, cwd=cwd,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout if result.returncode == 0 else ""


def _rewritten_charges(
    cwd: str, cache: dict, resolutions: Resolutions
) -> list[str]:
    """Charges whose commit names a finding the ledger resolved (item 50).

    The tracker charges the hash `git commit` printed; the ledger stamps the
    hash at `HEAD` when the finding was resolved. `fixer-brief.md` puts a
    `git rebase` between those two moments — and in a three-wide loop the first
    subagent's merge moves the branch, so subagents 2 and 3 rebase every round —
    which makes them different strings for one commit. An amended hardening
    commit is the same case. What the rewrite does not change is the finding the
    message names, and neither writer registers a commit whose message does not
    name the finding, so the id is a key both ends already hold.

    Only the charges the hash match missed are looked up: the rest are already
    discharged and a git call for them would buy nothing. Re-run per
    ``version_conflict`` attempt rather than memoised, because the retry re-reads
    the buckets and may find charges this attempt never saw.
    """
    if not resolutions.findings:
        return []
    rewritten = []
    for commits in pending_commits(cache).values():
        for commit_hash in commits:
            if any(same_commit(commit_hash, r) for r in resolutions.commits):
                continue
            message = commit_message(cwd, commit_hash)
            if message and any(f in message for f in resolutions.findings):
                rewritten.append(commit_hash)
    return rewritten


def unregistered(
    cwd: str, cache: dict, resolutions: Resolutions
) -> dict[str, list[str]]:
    """The pending-commit buckets, minus whatever the ledger says is registered."""
    return pending_commits_discharged(
        cache, resolutions.commits, _rewritten_charges(cwd, cache, resolutions),
    )
