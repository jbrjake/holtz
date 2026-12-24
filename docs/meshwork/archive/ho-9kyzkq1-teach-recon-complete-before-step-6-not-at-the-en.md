---
id: ho-9kyzkq1
title: "Teach recon_complete before Step 6, not at the end of it"
category: fixes
parent: ho-96d8n26
seq: 21
verify: contains tests/test_taught_gate_lists.py /def test_[a-z0-9_]*recon_complete_precedes/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f20-one-file-teaches-recon_complete-after-the-findings-it-forbids
status: done
created: 2026-12-23T18:06Z
---
`phase-audit.md` Step 6 files audit findings in item 5 and runs `transition
recon_complete` in item 7. The gate refuses once an audit-phase finding exists,
and the finding cannot be withdrawn, so a run that follows this file has to start
over. `SKILL.md:141` has the order right. tqdm run 2 followed that one.

Done when a test on `phase-audit.md`'s own line order finds the transition before
the first audit finding is filed.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T18:00Z open→doing — claimed by claude (7d870018-9648-49d5-b8c3-2dbd151b5426)
- 2026-12-24T18:00Z doing→done — verify exit 0 @ 5b50bc8+4
