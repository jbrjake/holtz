#!/usr/bin/env python3
"""Sahjhan post-tool hook — records tool use and evaluates monitors.

PostToolUse hook. Calls `sahjhan hook eval`, which evaluates the edit
accumulation warning in fix_loop and the stall monitors, then records the
tool's own event: ``file_read`` for Read, ``source_edit`` for Edit, Write and
NotebookEdit, ``file_search`` for Grep, with data from tool_input (line spans
for Read, lines_changed for Edit, etc.), and ``bash_command`` for Bash — a
lens-quiz staging call's without its command line. This hook is the one
writer of those events; hooks.toml asks the engine to auto-record none of
them.

A missing binary, a failed subprocess or a reply it cannot read is a warning
during a fresh audit (``exit_enforcement_error``) and an allow outside one —
never a silent skip, since that stops the records the stall and
edit-accumulation predicates count.
"""
from __future__ import annotations

import os
import subprocess
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(__file__))

from _common import (  # noqa: E402
    exit_boundary_missing,
    exit_enforcement_error,
    exit_ok,
    exit_warn,
    read_event,
    read_hook_eval,
    resolve_config_dir,
    write_target,
)
from _protocol_cache import (  # noqa: E402
    event_actor,
    is_enforcement_fresh,
    read_cache_with_boundary,
)
from _resolve import ensure_sahjhan  # noqa: E402

#: The event each tool's use records.
TOOL_EVENTS = {
    "Read": "file_read",
    "Edit": "source_edit",
    "Write": "source_edit",
    "NotebookEdit": "source_edit",
    "Grep": "file_search",
}


def _enrich_tool_event(
    record: dict[str, Any], tool_name: str, tool_input: dict[str, Any],
) -> dict[str, Any]:
    """Enrich a tool event's record with data from the tool event.

    Returns a new dict with enriched fields. Does not mutate the input.
    """
    fields = dict(record.get("fields", {}))
    event_type = record.get("event_type", "")
    fields["tool"] = tool_name

    if event_type == "file_read" and tool_name == "Read":
        offset = tool_input.get("offset", "1")
        limit = tool_input.get("limit", "")
        try:
            start = int(offset) if offset else 1
            fields["line_start"] = str(start)
            if limit:
                fields["line_end"] = str(start + int(limit) - 1)
        except (ValueError, TypeError):
            pass

    elif event_type == "source_edit":
        if tool_name == "Edit":
            old_string = tool_input.get("old_string", "")
            if old_string:
                fields["lines_changed"] = str(old_string.count("\n") + 1)
            fields["edit_type"] = "partial"
        elif tool_name == "Write":
            fields["edit_type"] = "full_file"
        elif tool_name == "NotebookEdit":
            fields["edit_type"] = "partial"

    elif event_type == "file_search" and tool_name == "Grep":
        pattern = tool_input.get("pattern", "")
        search_path = tool_input.get("path", "")
        if pattern:
            fields["pattern"] = pattern
        if search_path:
            fields["search_path"] = search_path

    return {"event_type": event_type, "fields": fields}


#: The script the quiz-generation subagent stages each lens-quiz question with.
#: Its command line is the question — text, options, answer, anchor, keywords.
QUIZ_STAGE_SCRIPT = "quiz_stage.py"

#: What a staging call records in place of its command line. The bank lives in
#: the vault because the ledger can be read with `cat` (#73).
QUIZ_STAGE_WITHHELD = f"{QUIZ_STAGE_SCRIPT} (arguments withheld; the quiz bank stays in the vault)"


def _build_bash_event(tool_input: dict[str, Any]) -> dict[str, Any]:
    """Build a bash_command event from Bash tool_input.

    A command that names ``quiz_stage.py`` anywhere is recorded as
    ``QUIZ_STAGE_WITHHELD`` — the whole line, not the script's own arguments,
    since a variable set earlier in the line can carry the question too.
    """
    command = tool_input.get("command", "")
    if QUIZ_STAGE_SCRIPT in command:
        command = QUIZ_STAGE_WITHHELD
    return {"event_type": "bash_command", "fields": {"command": command}}


def _record_event(
    binary: str,
    config_dir: str,
    cwd: str,
    event_type: str,
    fields: dict[str, str],
) -> None:
    """Record an event via sahjhan CLI. Best-effort: a write that cannot run
    or times out is named on stderr, and the hook goes on."""
    cmd = [binary, "--config-dir", config_dir, "event", event_type]
    for k, v in fields.items():
        cmd.extend(["--field", f"{k}={v}"])
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=5, cwd=cwd)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"post_tool_hook: {event_type} not recorded: {type(exc).__name__}",
              file=sys.stderr)


def main() -> None:
    event = read_event()
    tool_name = event.get("tool_name", event.get("tool", ""))
    tool_input = event.get("tool_input", {})
    file_path = write_target(tool_input)
    cwd = event.get("cwd", os.getcwd())

    cache, boundary, _version = read_cache_with_boundary(cwd)

    # A warning rather than a block: PostToolUse fires after the work is
    # done, so refusing here undoes nothing. The PreToolUse side is what
    # actually stops the run; this makes sure the reason reaches the model
    # even when the blocked call was one that never fires a PreToolUse gate.
    if boundary:
        exit_boundary_missing(boundary, "PostToolUse")

    # Stale enforcement: skip event recording for abandoned audits
    if not is_enforcement_fresh(cache):
        exit_ok()

    binary = ensure_sahjhan()
    if binary is None:
        exit_enforcement_error(cwd, "Sahjhan binary unavailable", "PostToolUse")

    config_dir, config_found = resolve_config_dir(cwd)
    if not config_found:
        exit_enforcement_error(cwd, "Enforcement config not found", "PostToolUse")

    # Which actor is asking, passed exactly as `pre_tool_hook` passes it. No
    # PostToolUse rule templates `{{agent_id}}` yet; without the flag the
    # first one to do so would bind the empty orchestrator bucket for every
    # actor, and nothing would say so.
    cmd = [binary, "--config-dir", config_dir, "--json",
           "hook", "eval", "--event", "PostToolUse",
           "--agent-id", event_actor(event)]
    if tool_name:
        cmd.extend(["--tool", tool_name])
    if file_path:
        cmd.extend(["--file", file_path])

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=5, cwd=cwd,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        exit_enforcement_error(
            cwd, f"Hook eval subprocess failed: {type(exc).__name__}", "PostToolUse",
        )

    eval_data, failure = read_hook_eval(result.stdout, result.returncode, result.stderr)
    if eval_data is None:
        exit_enforcement_error(cwd, failure, "PostToolUse")

    # The tool's own event. An auto-record in the reply is one the engine has
    # appended already, so it is not recorded again.
    event_type = TOOL_EVENTS.get(tool_name)
    if event_type:
        base = {} if event_type == "file_search" else {"file_path": file_path}
        enriched = _enrich_tool_event(
            {"event_type": event_type, "fields": base}, tool_name, tool_input,
        )
        _record_event(
            binary, config_dir, cwd,
            enriched["event_type"], enriched["fields"],
        )

    if tool_name == "Bash":
        bash_event = _build_bash_event(tool_input)
        _record_event(
            binary, config_dir, cwd,
            bash_event["event_type"], bash_event["fields"],
        )

    # Surface warnings
    decision = eval_data.get("decision", "allow")
    if decision == "warn":
        messages = eval_data.get("messages", [])
        monitor_warnings = eval_data.get("monitor_warnings", [])
        warnings = [m["message"] for m in messages if m.get("action") == "warn"]
        warnings.extend(w["message"] for w in monitor_warnings)
        if warnings:
            exit_warn(" | ".join(warnings), "PostToolUse")

    exit_ok()


if __name__ == "__main__":
    main()
