---
id: ho-9yqaepa
title: Let a turn end while the orchestrator's background agents run
category: fixes
seq: 126
discovered-from: ho-gd2avc6
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f7-the-stop-hook-makes-the-orchestrator-busy-wait
verify: contains tests/test_sahjhan_integration.py /class TestTheStopHookLetsBackgroundAgentsFinish/
status: done
created: 2026-11-17T23:28Z
---
From ho-gd2avc6's decision (2026-11-17). The Stop hook blocks any turn end
while the audit is in a non-terminal state, background-agent completions
arrive only once a turn ends, and the harness refuses a foreground `sleep`,
so tqdm run-1's orchestrator spent about 31 minutes in `time.sleep` loops.
Let the turn end while agents the orchestrator dispatched are outstanding.
How the hook knows is the first thing to establish, against the installed
binary (what the Stop event carries; whether SubagentStop or the Agent
tool's PreToolUse/PostToolUse can keep the count). Also: the block's escape
names `! sahjhan daemon stop` while the arming banner names `holtz-stop`.

## log
- 2026-11-17T23:28Z created
- 2026-11-18T16:31Z open→done — verify exit 0 @ 2e51163+1

## comments
- 2026-11-18T16:31Z [claude (782879fb-9218-4316-8a1f-8ab93bc429b9)] Built in 2e51163 (0.170.38). The Stop event's background_tasks (2.1.327; observed in a headless probe as {type: subagent, status: running, agent_type, ...}) is how the hook knows; no SubagentStop count. A running or pending subagent ends the turn with a systemMessage on both block paths; the escape names holtz-stop. Unruled and not built: background shells, monitors and workflows still block a turn end (the probe showed a subagent's own backgrounded shell listed in the parent's background_tasks as type shell). Full suite not run; nothing pushed.
