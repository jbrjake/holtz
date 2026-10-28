---
id: ho-2tnnskn
title: Make $CLAUDE_PLUGIN_ROOT reach the agent's Bash
category: fixes
seq: 17
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f6-the-plugin-root-is-empty-in-the-agent-shell
verify: "all(exists tests/test_plugin_root_reaches_bash.py, contains tests/test_plugin_root_reaches_bash.py /def test_/)"
status: done
created: 2026-10-22T18:05Z
---
Claude Code 2.1.305 left `$CLAUDE_PLUGIN_ROOT` empty in the agent's shell. The
skill's literal Step 0 command failed (`can't open file
'/skills/holtz/scripts/boundary_check.py'`). For the rest of the run the
orchestrator exported the root by hand on every command and wrote it into
every subagent brief. Gate commands that expand it from the caller's
environment, such as `audit_complete`'s `snapshot_compare` in
`transitions.toml`, fail the same way for an agent that forgets.

Find the supported way for a plugin to set a variable in the agent's shell,
subagents included. Verify it against the installed binary and then by running
it, never from docs alone. If there is no supported way, that is a question
for Jon before anything changes in what the skill teaches.

## log
- 2026-10-22T18:05Z created
- 2026-10-28T18:02Z open→doing — claimed by claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)
- 2026-10-28T18:08Z doing→done — verify exit 0 @ 26f09b1+1

## comments
- 2026-10-28T18:08Z [claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)] Done in 26f09b1. Supported route: a SessionStart hook appends export lines to $CLAUDE_ENV_FILE, and Claude Code sources them before each Bash command. Established on 2.1.312 by reading the binary (its own deny text names this route) and by a probe plugin run with claude -p --plugin-dir: without the hook the root was empty in main and subagent Bash; with it, both printed the root into files read afterwards. session_start.py writes export CLAUDE_PLUGIN_ROOT=<quoted> first thing on every source. 8 subprocess tests, RED first, 3 predicted mutations. Residuals named in the commit: harness half only probed on 2.1.312, and the variable is shell-wide, so another plugin expanding $CLAUDE_PLUGIN_ROOT in Bash reads holtz's root.
