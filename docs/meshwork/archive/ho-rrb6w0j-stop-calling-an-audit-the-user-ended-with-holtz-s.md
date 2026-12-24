---
id: ho-rrb6w0j
title: Stop calling an audit the user ended with holtz-stop an enforcement failure
status: done
category: fixes
parent: ho-mprnsxf
relates: [ho-qen8mje]
verify: contains tests/test_primer.py /def test_[a-z0-9_]*ended_by_holtz_stop/
docs:
  - docs/ARCHITECTURE.md#enforcement-hooks
seq: 10
created: 2026-12-24T15:20Z
---

After `holtz-stop` on an unfinished run, every later prompt in that project
carries the primer's `ENFORCEMENT FAILURE — STOP IMMEDIATELY ... Report this
failure to the user and wait`, though the receipt for `holtz-stop` said "this
project is yours again". Session start says the same through
`session_start.py`. Seen on sahjhan 0.29.1 and 0.29.2 through the registered
hooks: `ledger create`, `run_start`, `holtz-stop`, then any prompt.

`disarm()` removes `daemon-init-pid`, so the hooks find a run in `recon` and no
daemon, which is also what a broken install looks like. `nothing_under_way` in
`_common.py` is the question for a run that never started or has finished; this
one is a run the user ended. Something has to record that `holtz-stop` ended
it. The skill's resume list then needs a line for the next audit.

## log
- 2026-12-24T15:20Z created
- 2026-12-24T16:05Z open→doing — claimed by claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
- 2026-12-24T16:21Z doing→done — verify exit 0 @ 0718ade+24

## comments
- 2026-12-24T16:21Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] Same record: holtz-stop ends a run under way, and nothing_under_way counts an ended run as nothing to report. The skill's resume list treats SAHJHAN RUN ENDED as over.
