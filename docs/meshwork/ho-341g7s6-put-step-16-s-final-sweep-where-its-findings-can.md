---
id: ho-341g7s6
title: Put Step 16's final sweep where its findings can still send the run back
category: fixes
discovered-from: ho-xegeyr9
seq: 120
docs:
  - skills/holtz/references/phase-convergence.md#step-16-resweep
verify: lacks skills/holtz/references/phase-convergence.md /confirm_convergence.*Proceed to Step 16/
status: open
created: 2026-12-07T15:44Z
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
