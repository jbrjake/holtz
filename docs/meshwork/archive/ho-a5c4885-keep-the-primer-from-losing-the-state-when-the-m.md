---
id: ho-a5c4885
title: Keep the primer from losing the state when the machine is busy
category: fixes
parent: ho-zbavnmz
seq: 66
verify: contains tests/test_primer_degrades_loudly.py /def test_[a-z0-9_]*timeout_falls_back/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f30-the-primer-loses-the-state-when-the-machine-is-busy
status: done
created: 2026-12-23T18:40Z
---
`primer.py:192` gives `sahjhan status` 5 seconds. With agents running test suites
it timed out 62 times in 14 sessions of tqdm run 2, and told the orchestrator
"Protocol state is unknown". No harm was found. `status-cache.json` holds the
current state and the Stop hook already falls back to it.

Done when a timed-out `status` still gives the state from the cache, marked as
such, and a missing cache still says unknown.

## log
- 2026-12-23T18:40Z created
- 2026-12-26T01:22Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-26T01:22Z doing→done — verify exit 0 @ b6dd205+12
