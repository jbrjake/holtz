---
id: ho-341g7s6
title: Put Step 16's final sweep where its findings can still send the run back
category: fixes
discovered-from: ho-xegeyr9
seq: 2
docs:
  - skills/holtz/references/phase-convergence.md#step-16-resweep
verify: lacks skills/holtz/references/phase-convergence.md /confirm_convergence.*Proceed to Step 16/
status: done
created: 2026-12-07T15:44Z
parent: ho-0mp00zf
relates: [ho-hf99yex, ho-8ycw2ke, ho-pzd5q77]
---
`phase-convergence.md` Step 15 item 8 runs `confirm_convergence`
(`final_sweep_clean -> converged`) and then says "Proceed to Step 16". Step 16
re-runs Steps 6-8 over the files the run changed, widened two hops through the
impact graph. From `converged` the only edge is `finalize`
(`enforcement/transitions.toml:619-633`), so a finding the resweep turns up has
no transition back to `fix_loop`.

Step 15 item 6 teaches `sweep_dirty` "if the final sweep found new issues", but
between `final_sweep_start` and `converge` Step 15 teaches only the hardening
batch and the full-suite record. No sweep runs inside `final_sweep`, the one
state whose ungated exit (`sweep_dirty`) exists to take a sweep's findings
back. The state machine puts the sweep before `converge`; the skill file puts
it after.

No test asserts where Step 16 sits relative to `converge`:
`tests/test_worklist_lookup.py::TestTheResweepIsScoped` checks only the order
inside Step 16.

How to resolve it (move the resweep inside `final_sweep`, or something else) is
not decided. Put the choice to the owner before code.

## log
- 2026-12-07T15:44Z created
- 2026-12-07T18:18Z handoff by claude (70c8df64-fab8-497f-8e96-89ece8a45fba)
- 2026-12-07T18:23Z open→doing — claimed by claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)
- 2026-12-07T18:33Z doing→done — verify exit 0 @ 8e845fb+2

## comments
- 2026-12-07T18:23Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] Owner, 2026-12-07, in session, chose from three options: "Move it into final_sweep (Recommended)". The option read: skill file + an order test, no config change; Step 15 teaches hardening -> Step 16 resweep -> any finding filed -> sweep_dirty; otherwise full-suite record -> converge -> confirm_convergence -> Step 17. Rejected: also gating converge on a recorded resweep; keeping the order and adding a converged -> fix_loop edge. Evidence put to the owner: renders.toml:44-49 renders SUMMARY.md on_state converged, so Step 16 as taught (after confirm_convergence) cannot complete before SUMMARY.md renders, which phase-convergence.md:51 requires.
- 2026-12-07T18:33Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] Done in 8e845fb (v0.170.42): Step 15 item 4 runs the resweep inside final_sweep between the hardening batch and converge, sending findings back with sweep_dirty; item 8 hands converged to Step 17. Order test TestTheResweepRunsInsideTheFinalSweep (tests/test_worklist_lookup.py), RED on the unmodified doc, mutation-checked. Full suite and CI not run. Found alongside: item 7 teaches iteration_boundary from final_sweep, which has no such edge; filed ho-384pnec.
