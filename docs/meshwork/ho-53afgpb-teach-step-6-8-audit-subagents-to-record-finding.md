---
id: ho-53afgpb
title: Teach Step 6–8 audit subagents to record findings directly
category: fixes
seq: 125
discovered-from: ho-vy66enb
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f1-concurrent-finding-writes-record-permanent-violations
verify: lacks skills/holtz/references/phase-audit.md /writes findings directly to a temp file/
status: open
created: 2026-11-17T23:28Z
---
From ho-vy66enb's decision (2026-11-17). SKILL.md's HARD-GATE says to record
each finding with `sahjhan event finding` as it is found; phase-audit.md:53
says Step 7 subagents write findings to a temp file for the orchestrator to
merge. Make the skill files say the first everywhere, Step 8's cross-file
lens subagents included. Safe since sahjhan 0.28.3 serializes render and
seal (ho-0mvwg8q). Skill-file change: contract tests and
`python scripts/contract_gate.py` in the same commit, typed `fix:`.

## log
- 2026-11-17T23:28Z created
