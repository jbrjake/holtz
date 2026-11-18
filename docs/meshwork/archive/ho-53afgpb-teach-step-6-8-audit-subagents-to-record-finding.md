---
id: ho-53afgpb
title: Teach Step 6–8 audit subagents to record findings directly
category: fixes
seq: 125
discovered-from: ho-vy66enb
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f1-concurrent-finding-writes-record-permanent-violations
verify: lacks skills/holtz/references/phase-audit.md /writes findings directly to a temp file/
status: done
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
- 2026-11-17T23:51Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-17T23:58Z doing→done — verify exit 0 @ e536935+5
- 2026-11-18T00:01Z done→open
- 2026-11-18T00:04Z open→done — verify exit 0 @ 3860286+1

## comments
- 2026-11-18T00:04Z [claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)] Closed by 3860286. A close ran at 17:5x against the working tree after pre-commit refused that commit (the README badge count was off by one); it was reopened and closed again once 3860286 landed.
