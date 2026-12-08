#!/usr/bin/env python3
"""Keep a subagent's spilled command output out of reach once it stops.

A Bash result too large to inline is written to the session's
`tool-results/` directory, and the tool response names the file as
`persistedOutputPath`. The orchestrator and its subagents share that
directory, and the quiz-generation subagent's spills carry the bank's answers.

- **PostToolUse (Bash).** A call carrying `agent_id` (a subagent's) that
  spilled is recorded, one path per line, under the boundary directory's
  `spills/<agent_id>` — only while `holtz-start`'s boundary is up.
- **SubagentStop.** Every path that subagent recorded gets a `Read(...)` deny
  rule (`sandbox_control.deny_reads`), and the record is consumed. The rule is
  session-wide, which is why it waits for the stop: the subagent keeps its own
  spills while it runs.

The orchestrator's calls carry no `agent_id`, so its own spills stay readable.
`holtz-stop` takes the rules back out and discards records still pending.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))

from _common import boundary_dir, exit_ok, exit_warn, read_event  # noqa: E402
from sandbox_control import SPILLS_DIR, deny_reads, is_armed  # noqa: E402

_AGENT_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


def _record_path(cwd: str, agent_id: str) -> str:
    return os.path.join(boundary_dir(cwd), SPILLS_DIR, agent_id)


def _agent_id(event: dict) -> str | None:
    agent_id = event.get("agent_id")
    return agent_id if isinstance(agent_id, str) and _AGENT_ID.match(agent_id) else None


def record_spill(event: dict) -> str | None:
    """Note a subagent's spilled Bash output for its SubagentStop. Returns a warning."""
    agent_id = _agent_id(event)
    response = event.get("tool_response")
    path = response.get("persistedOutputPath") if isinstance(response, dict) else None
    if agent_id is None or not (isinstance(path, str) and os.path.isabs(path)):
        return None
    cwd = event.get("cwd") or os.getcwd()
    if not is_armed(cwd):
        return None
    record = _record_path(cwd, agent_id)
    try:
        os.makedirs(os.path.dirname(record), mode=0o700, exist_ok=True)
        with open(record, "a", encoding="utf-8") as fh:
            fh.write(path + "\n")
    except OSError as exc:
        return f"could not record {path} for agent {agent_id}, so it stays readable: {exc}"
    return None


def deny_spills(event: dict) -> str | None:
    """Deny reads of everything the stopping subagent spilled. Returns a warning."""
    agent_id = _agent_id(event)
    if agent_id is None:
        return None
    cwd = event.get("cwd") or os.getcwd()
    record = _record_path(cwd, agent_id)
    try:
        with open(record, encoding="utf-8") as fh:
            paths = [line.strip() for line in fh if line.strip()]
    except FileNotFoundError:
        return None
    except OSError as exc:
        return f"could not read agent {agent_id}'s spill record, so its spills stay readable: {exc}"
    try:
        deny_reads(cwd, paths)
        os.remove(record)
    except OSError as exc:
        return f"could not deny reads of agent {agent_id}'s {len(paths)} spills: {exc}"
    return None


def main() -> None:
    event = read_event()
    name = event.get("hook_event_name")
    warning = None
    if name == "PostToolUse" and event.get("tool_name") == "Bash":
        warning = record_spill(event)
    elif name == "SubagentStop":
        warning = deny_spills(event)
    if warning:
        exit_warn(f"spill_guard: {warning}")
    exit_ok()


if __name__ == "__main__":
    main()
