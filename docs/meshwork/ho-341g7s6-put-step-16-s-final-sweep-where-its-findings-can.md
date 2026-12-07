---
id: ho-341g7s6
title: Put Step 16's final sweep where its findings can still send the run back
category: fixes
discovered-from: ho-xegeyr9
seq: 2
docs:
  - skills/holtz/references/phase-convergence.md#step-16-resweep
verify: lacks skills/holtz/references/phase-convergence.md /confirm_convergence.*Proceed to Step 16/
status: open
created: 2026-12-07T15:44Z
parent: ho-0mp00zf
handoff: |
  PRIORITY. The owner ruled on 2026-12-07 that the four children of
  ho-0mp00zf come first this session. The owner had been about to ask for
  release notes; do not start those until all four are done.
  
  Start here. Put this task's choice to the owner before writing code.
  phase-convergence.md runs `confirm_convergence` (final_sweep_clean ->
  converged) and then Step 16's resweep, and from `converged` the only
  edge
  is `finalize`. Ask whether the resweep should move inside `final_sweep`,
  before `converge`, where `sweep_dirty` can take its findings back.
  README.md's Convergence section already says "If that turns anything up,
  it's back to the fix loop."
  
  While waiting for the answer, work the other three: ho-hf99yex
  (phase-fix-loop.md's diagram, :276/:278), ho-8ycw2ke
  (transitions.toml:590-593, protocol.toml:502-505) and ho-pzd5q77
  (iteration_complete is taught nowhere). Each body has file:line evidence
  and a verify that is red now. The first two are skill files, so they are
  `fix:` commits with contract tests per CLAUDE.md. ho-8ycw2ke is
  comment-only
  but may need `scripts/enforcement_contract.py --write`.
  
  Draft any README change and show it to the owner before committing.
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
