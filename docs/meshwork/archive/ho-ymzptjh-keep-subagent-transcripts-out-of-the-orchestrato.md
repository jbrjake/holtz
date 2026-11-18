---
id: ho-ymzptjh
title: Keep subagent transcripts out of the orchestrator's reach during an audit
category: fixes
seq: 127
discovered-from: ho-v3b4rqv
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f2-quiz-answers-reach-the-ledger-and-the-transcripts
verify: "all(contains tests/test_sahjhan_integration.py /class TestSubagentTranscriptsAreOutOfReach/, contains tests/test_sahjhan_integration.py /class TestSubagentSpillsAreOutOfReach/)"
status: done
created: 2026-11-17T23:28Z
blocked-reason:
---
From ho-v3b4rqv's decision (2026-11-17). The quiz-generation subagent's
transcript (`~/.claude/projects/<project>/<session>/subagents/agent-*.jsonl`)
and persisted tool outputs (`…/tool-results/`) hold the quiz bank's
questions and answers, and the orchestrator can read them, which answers the
quiz without re-reading the source (#73). Deny those reads during an audit:
for the file tools and for Bash. Check the paths against the installed
binary first, and whether `holtz-start`'s sandbox can carry a read-deny.

## log
- 2026-11-17T23:28Z created
- 2026-11-18T16:54Z open→blocked — Waits on the owner: deny all of tool-results/ during an audit, or only a subagent's spills per file (PostToolUse persistedOutputPath). Subagent transcripts are denied (d7764d2).
- 2026-11-18T18:04Z blocked→open
- 2026-11-18T18:04Z open→doing — claimed by claude (782879fb-9218-4316-8a1f-8ab93bc429b9)
- 2026-11-18T18:46Z doing→done — verify exit 0 @ 2474baf+1

## comments
- 2026-11-18T16:54Z [claude (782879fb-9218-4316-8a1f-8ab93bc429b9)] Half built in d7764d2 (0.170.39): holtz-start writes `Read(/<project dir>/*/subagents/**)` into permissions.deny, holtz-stop takes it out. Observed on 2.1.327 (macOS): Read, Grep and Glob refused; sandboxed Bash refused by the OS ("Operation not permitted"), including python open, os.listdir and grep -r from the parent; the `tasks/<agent id>.output` symlink the completion notice names refused both ways; a rule written mid-session by UserPromptSubmit takes effect in the same turn.
  
  Not built: persisted tool outputs. `<project dir>/<session>/tool-results/` is keyed on the root session id, so the orchestrator's own oversized-output spills land beside its subagents' ("Output too large (44KB). Full output saved to: …/tool-results/b….txt"). A blanket deny leaves the orchestrator a 2 KB preview of its own long commands. A subagent's PostToolUse event carries `agent_id` and `tool_response.persistedOutputPath` (observed), so a per-file deny of a subagent's spills is buildable. Asked the owner which, 2026-11-18. Also uncovered: background-shell output at `/private/tmp/claude-<uid>/<project>/<session>/tasks/<shell id>.output`; Linux (bubblewrap) reach of the glob, unverified.
  
  The verify (`class TestSubagentTranscriptsAreOutOfReach`) already passes and does not see the open half; do not close on it.
- 2026-11-18T17:59Z [claude (782879fb-9218-4316-8a1f-8ab93bc429b9)] Owner ruled 2026-11-18 (session 782879fb, AskUserQuestion): "Subagents' spills only" — a PostToolUse hook adds a Read() deny for each file a subagent's tool call spills (agent_id + tool_response.persistedOutputPath); holtz-stop removes them; the orchestrator keeps its own spills. Also ruled the same sitting: no push or release yet.
- 2026-11-18T18:27Z [claude (782879fb-9218-4316-8a1f-8ab93bc429b9)] Owner ruled 2026-11-18 (session 782879fb, AskUserQuestion), refining the earlier answer once a probe showed a permission rule is session-wide (the spilling subagent was refused its own spill on its next call): "When it stops" — SubagentStop denies every file that subagent spilled; it keeps its own spills while it runs.
- 2026-11-18T18:46Z [claude (782879fb-9218-4316-8a1f-8ab93bc429b9)] Done as ruled: transcripts d7764d2 (0.170.39), spills 2474baf (0.170.41). Not covered, by design or as residual: non-Bash spills (generic <tool_use_id>.txt route names no path to a hook); a subagent's background-shell output (/private/tmp/claude-<uid>/<project>/<session>/tasks/<id>.output); a subagent that never reaches SubagentStop; orchestrator reads while a background subagent runs (ruled); Linux/bubblewrap unverified (all observations macOS). Full suite not run; nothing pushed.
