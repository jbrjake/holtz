---
id: ho-w0gs9mn
title: Have the orchestrator write Justine's SUMMARY.md from her final report
category: fixes
seq: 16
parent: "ho-z4x8jgy"
docs:
  - docs/superpowers/plans/2026-10-22-tqdm-run-1-postmortem.md#f5-the-harness-refuses-the-justine-summary-file
verify: lacks skills/holtz/references/phase-audit.md /Report completion by writing docs\/holtz\/justine\/SUMMARY\.md/
status: open
created: 2026-10-22T18:05Z
---
Claude Code 2.1.305 refused Justine's `Write` of
`docs/holtz/justine/SUMMARY.md` with `Subagents should return findings as text,
not write report files.` Three skill files tell her to write it: the dispatch
prompt (`references/phase-audit.md:15`), `references/justine-skill.md:54` and
`references/status-file-format.md:42`. `justine-skill.md:151` also reads the
file's existence as "a prior run completed".

First establish, against the installed binary, what the harness keys the
refusal on: file name, extension, directory, or every Write from a background
subagent. If the trigger is narrow enough for holtz to avoid, raise that before
choosing. Otherwise the default is that Justine returns the summary as her
final report and the orchestrator writes `SUMMARY.md` from it, so the
prior-run check still finds it.

A skill-file change means contract tests and `python scripts/contract_gate.py`
in the same commit, typed `fix:`.

## log
- 2026-10-22T18:05Z created
