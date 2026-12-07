---
id: ho-384pnec
title: Return a blocked converge to fix_loop before Step 15 ends the iteration
status: open
category: fixes
discovered-from: ho-341g7s6
relates: [ho-0mp00zf]
verify: contains skills/holtz/references/phase-convergence.md /not converged for other reasons[^\n]*sweep_dirty[^\n]*iteration_boundary/
docs:
  - skills/holtz/references/phase-convergence.md#step-15-convergence-check
seq: 3
created: 2026-12-07T18:28Z
---

`phase-convergence.md` Step 15 item 7 reads: "If not converged for other
reasons: run `sahjhan ... ledger checkpoint --snapshot pre-clear` then
`sahjhan ... transition iteration_boundary`." The run is in `final_sweep`
there: items 2-5 put it there, and a refused `converge` leaves it there.

`iteration_boundary` has one transition, `from = "fix_loop"`
(`enforcement/transitions.toml:308`). From `final_sweep` the config declares
two edges only: `converge` (:574-576) and `sweep_dirty` (:614-616). No
transition uses a wildcard or list `from`. So the command item 7 teaches has
no edge from the state the run is in.

Every `converge` gate's `intent` names `sweep_dirty` as the way out, and the
protocol.toml comment at the converge conjuncts says "Every conjunct's escape
is `sweep_dirty`".

Found 2026-12-07 while moving the resweep into `final_sweep` (ho-341g7s6).
Checked against the config only; not run against the sahjhan binary.

The verify assumes the doc-only fix: item 7 runs `sweep_dirty` before
`iteration_boundary`. The alternative is a config edge
`final_sweep -> awaiting_clear`. The owner picks; reset the verify if the
pick is the edge.

## log
- 2026-12-07T18:28Z created
