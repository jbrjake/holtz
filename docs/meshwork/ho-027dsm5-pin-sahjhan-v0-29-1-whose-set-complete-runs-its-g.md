---
id: ho-027dsm5
title: "Pin sahjhan v0.29.1, whose set complete runs its gates"
parent: ho-07tawnn
category: fixes
seq: 16
relates: [ho-esqb98f, ho-1xz2eb6]
needs: [ho-t3xyg02, ho-2g0agqs]
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f1-completing-a-lens-runs-none-of-its-gates
verify: contains enforcement/hooks/_resolve.py /SAHJHAN_VERSION = "0\.29\.1"/
status: open
created: 2026-12-24T01:33Z
---
Adopts asks ho-esqb98f and ho-1xz2eb6, both answered by sahjhan v0.29.1.

Move the pin with `scripts/vendor-sahjhan.sh 0.29.1`. Check every vendored
binary against the release's SHA256SUMS, and `bin/sahjhan --version` itself.

Two things land first. `SUMMARY.md` has to be on a render trigger the engine
has, because 0.29.1 refuses to load the config otherwise, on every command,
`hook eval` included. The tests have to stop writing `state_transition` by hand.

## log
- 2026-12-24T01:33Z created
