---
id: ho-11bxrtg
title: "Pin sahjhan v0.29.2, whose ledger create seals to its config"
status: done
category: fixes
parent: ho-07tawnn
relates: [ho-2ahqnhv]
verify: contains enforcement/hooks/_resolve.py /SAHJHAN_VERSION = "0\.29\.2"/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f1-completing-a-lens-runs-none-of-its-gates
seq: 1
created: 2026-12-24T14:41Z
---

Adopts ask ho-2ahqnhv, answered by sahjhan v0.29.2 (sj-evjq5h4): `ledger create`
seals the ledger it makes to its config, as `init` does.

Move the pin with `scripts/vendor-sahjhan.sh 0.29.2`. Check every vendored
binary against the release's SHA256SUMS, and `bin/sahjhan --version` itself.

`TestNonVacuity` in `tests/test_lens_scoped_completion.py` reads a run ledger
under a second config, which a sealed ledger refuses. It needs a run made under
its derived config. That lands with the pin or before it.

A run is refused once holtz's `enforcement/` changes under it, so an upgrade
reaches every project with an audit in it. Two cases to run with the real
hooks and daemon before the pin lands: an upgrade between two audits, and one
in the middle of an audit.

## log
- 2026-12-24T14:41Z created
- 2026-12-24T14:45Z open→doing — claimed by claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
- 2026-12-24T14:54Z doing→done — verify exit 0 @ 3f7fe1b+14

## comments
- 2026-12-24T14:54Z [claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)] Vendored with scripts/vendor-sahjhan.sh 0.29.2; all four binaries match the release SHA256SUMS. The two upgrade cases were driven through every registered hook with a real daemon, 0.29.1 against 0.29.2; what they found is ho-m0q2r0j. 57 test files that touch the changed hooks pass on it, 2155 tests.
