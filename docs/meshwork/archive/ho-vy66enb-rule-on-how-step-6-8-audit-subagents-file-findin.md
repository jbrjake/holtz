---
id: ho-vy66enb
title: Rule on how Step 6–8 audit subagents file findings
category: rulings
labels: [owner-call]
seq: 115
parent: "ho-z4x8jgy"
relates: [ho-0mvwg8q, ho-w0gs9mn]
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f1-concurrent-finding-writes-record-permanent-violations
status: done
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

- 2026-11-17 owner ruled: delegated, "they seem like decisions you can make, some of them?" (session `6c8e018e`). Decided by the session: subagents record findings directly with sahjhan event finding, as SKILL.md's HARD-GATE says; phase-audit.md's temp-file route goes; built as ho-53afgpb.

## log
- 2026-10-22T18:05Z created
- 2026-11-17T23:28Z open→done — verify exit 0 @ 9ba246d+29

## comments
- 2026-10-28T17:48Z [claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)] Input from ho-w0gs9mn's probe of Claude Code 2.1.312. The Write tool refuses any subagent Write whose basename matches /^(REPORT|SUMMARY|FINDINGS|ANALYSIS).*\.md$/i ('Subagents should return findings as text, not write report files'). phase-audit.md Step 7 tells test-audit subagents to write findings 'directly to a temp file' and names no file. A subagent that picks findings-batch1.md, or FINDINGS.md, is refused. If the ruling keeps file writes, the skill file has to name the file outside that pattern.
