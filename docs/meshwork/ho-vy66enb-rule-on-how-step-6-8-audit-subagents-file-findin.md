---
id: ho-vy66enb
title: Rule on how Step 6–8 audit subagents file findings
category: rulings
labels: [owner-call]
seq: 115
parent: "ho-z4x8jgy"
relates: ["ho-0mvwg8q"]
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f1-concurrent-finding-writes-record-permanent-violations
status: open
created: 2026-10-22T18:05Z
verify: contains docs/meshwork/ho-vy66enb-rule-on-how-step-6-8-audit-subagents-file-findin.md /^- 2026-\d\d-\d\d owner ruled/
---
A candidate item, unruled. The skill gives two answers. SKILL.md's first
HARD-GATE says "Record findings via Sahjhan IMMEDIATELY … `sahjhan event
finding` for each item." `references/phase-audit.md:53` says Step 7 subagents
write findings to a temp file and the orchestrator merges them. Run-1's
orchestrator followed the HARD-GATE and briefed ten subagents to file directly.

Once the sahjhan ask lands, direct filing is safe, and it keeps the HARD-GATE's
reason: held findings are lost when context compacts. Which shape does the
skill teach for Steps 6–8, including Step 8's cross-file lens subagents?
Either answer is a skill-file change with contract tests.

Closes on a dated line the owner appends to this file.

## log
- 2026-10-22T18:05Z created
