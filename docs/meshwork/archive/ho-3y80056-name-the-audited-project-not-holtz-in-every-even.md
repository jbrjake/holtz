---
id: ho-3y80056
title: "Name the audited project, not holtz, in every event the skill and hooks record"
category: fixes
parent: ho-c3wabwr
discovered-from: ho-nkq5p22
seq: 70
verify: "all(lacks skills/holtz/SKILL.md /project=holtz/, lacks skills/holtz/references/phase-fix-loop.md /project=holtz/, lacks skills/holtz/references/phase-audit.md /project=holtz/, lacks skills/holtz/references/step-10-fix-loop.md /project=holtz/, lacks skills/holtz/references/phase-recon.md /project=holtz/, lacks skills/holtz/references/phase-merge.md /project=holtz/, lacks skills/holtz/references/phase-finalize.md /project=holtz/, lacks enforcement/hooks.toml /project=holtz/, lacks enforcement/hooks/session_start.py /\"project\": \"holtz\"/)"
docs:
  - skills/holtz/SKILL.md#sahjhan-enforcement-quick-reference
status: done
created: 2026-12-09T19:11Z
---
tqdm run 2's STATUS.md reads `**Project:** holtz`. Commit 4cec72e made the
STATUS.md and SUMMARY.md headers print the `project` of the latest event
carrying a project and a run (`enforcement/templates/status.md.tera:5`,
`summary.md.tera:8`), on the premise that every event carries the audited
project. The skill teaches the literal `--field project=holtz` in 28 command
templates: SKILL.md 12, phase-fix-loop.md 9, phase-audit.md 3, and one each
in step-10-fix-loop.md, phase-recon.md, phase-merge.md and
phase-finalize.md. `enforcement/hooks.toml:55`'s TDD block message teaches it
too, and `session_start.py:173` writes `"project": "holtz"` into every
`context_reset`. In the run-2 ledger through seq 9920
(2026-12-09T19:10Z), 1,434 events carry `project=holtz` and 280 carry
`tqdm`: 171 `suite_green`, 92 of 166 `finding_resolved`, 8
`stale_sweep_complete`, 8 `pattern_analysis_complete` and 1
`quiz_bank_generated`. The v0.170.51 handoff on ho-nkq5p22 predicted
run 2 would show `**Project:** tqdm`.

`merge_punchlists._CONTEXT_SQL` reads the run's project by the same rule, so
the merge context is affected too. Check that before and after.

Open: where the skill gets the audited project's name for its templates. One
option is a name recon records once, which session_start.py can then read.
The design is the owner's call; ask before building. `auditor=holtz` is
correct (the auditor is holtz or justine) and stays.

## log
- 2026-12-09T19:11Z created
- 2026-12-26T01:52Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-26T01:52Z doing→done — verify exit 0 @ 10038c7+27

## comments
- 2026-12-26T01:22Z [claude (cab6a435-0819-4f94-abd6-012c3cb511f6)] Owner, 2026-12-26, in session. Asked where the taught commands get the audited project's name: chose "The folder name (Recommended)": "Commands say project=<project>, defined once as the project's folder name, matching what the six hooks already record. The orchestrator passes it to fixers, whose worktree folders have other names." Asking sahjhan to fill project, run and auditor in itself was offered and not chosen.
