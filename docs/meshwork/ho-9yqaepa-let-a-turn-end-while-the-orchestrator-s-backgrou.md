---
id: ho-9yqaepa
title: Let a turn end while the orchestrator's background agents run
category: fixes
seq: 126
discovered-from: ho-gd2avc6
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f7-the-stop-hook-makes-the-orchestrator-busy-wait
verify: contains tests/test_sahjhan_integration.py /class TestTheStopHookLetsBackgroundAgentsFinish/
status: open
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
