---
id: ho-mprnsxf
title: Fix what went wrong when tqdm run 2 finished
category: functional
seq: 48
github: 91
discovered-from: ho-nkq5p22
relates: [ho-nkq5p22, ho-9sszgx6, ho-c3wabwr]
docs:
  - skills/holtz/references/phase-finalize.md#step-20-finalize
verify: children done
status: done
created: 2026-12-23T15:55Z
parent: ho-btsj8aa
---
GitHub: https://github.com/jbrjake/holtz/issues/91, filed 2026-12-23 from tqdm
run 2 (holtz 0.170.51, sahjhan 0.29.0). The run reached `converged` at 2026-12-23T04:47:28Z and `finalized` at 15:38:16Z.
`SUMMARY.md` was never written, and the next tool call was refused with
`AUDIT TERMINATED`.

Checked here on 2026-12-23, on holtz f5d1d72 and sahjhan v0.29.0: the three
defects the issue describes are in the code, and its finding counts match the
run's ledger. One child per defect, and one ask to sahjhan.

## log
- 2026-12-23T15:55Z created
- 2026-12-25T05:42Z open→done — verify exit 0 @ 392ca5c+12
