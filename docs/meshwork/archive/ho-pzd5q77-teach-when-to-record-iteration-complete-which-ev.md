---
id: ho-pzd5q77
title: "Teach when to record iteration_complete, which every lens's completion needs twice"
category: fixes
discovered-from: ho-xegeyr9
seq: 8
docs:
  - skills/holtz/references/phase-fix-loop.md#step-14-lens-rotation
verify: contains skills/holtz/references/phase-fix-loop.md iteration_complete
status: done
created: 2026-12-07T15:44Z
parent: ho-0mp00zf
---
`set complete perspective` (`enforcement/transitions.toml:538-539`) requires
at least two `iteration_complete` events for the lens, and 120 s since the
last one. The only place any skill file names the event is the
quick-reference example at `skills/holtz/SKILL.md:171`. No phase document says
what counts as an iteration or when to record one; the run learns it from the
gate's refusal ("two clean iterations required for stability — record each
with `sahjhan event iteration_complete`").

Checked with `git grep iteration_complete -- skills agents enforcement/scripts
enforcement/hooks hooks commands`: one hit, `SKILL.md:171`.

What an iteration *is* (one fix batch per lens? one `/clear` window?) is not
written down anywhere this session found. Read `git log -S iteration_complete`
for the intent before teaching it, and put any ambiguity to the owner.

## log
- 2026-12-07T15:44Z created
- 2026-12-07T18:57Z open→doing — claimed by claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)
- 2026-12-07T19:03Z doing→done — verify exit 0 @ a9c0913+1

## comments
- 2026-12-07T18:57Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] Owner, 2026-12-07, in session, chose from three options: "Sweep + its fixes (Recommended)". The option read: one iteration = one sweep of the current lens plus the Step 10 fixes for what it found, ending with the suite green; record iteration_complete then; for the second, sweep the lens again over what the fixes changed; no extra /clear; skill file + order test. Rejected: one /clear window per iteration; dropping the two-iteration and 120 s conjuncts.
- 2026-12-07T19:03Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] Done in a9c0913 (v0.170.46): Step 14 records iteration_complete after a lens sweep's findings are fixed and the suite is green, and says set complete perspective needs two, 120 s apart, with a second sweep over what the fixes changed. Contract tests in tests/test_taught_gate_lists.py read the count and spacing from transitions.toml. The taught string was run against sahjhan 0.28.3 on a fresh ledger: recorded, exit 0. Full suite and CI not run.
