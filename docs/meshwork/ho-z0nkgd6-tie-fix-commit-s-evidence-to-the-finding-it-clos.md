---
id: ho-z0nkgd6
title: Tie fix_commit's evidence to the finding it closes
category: fixes
parent: ho-ws1mcvk
seq: 22
verify: contains tests/test_enforcement_predicates.py /def test_[a-z0-9_]*evidence_names_the_finding/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f11-fix_commit-accepts-another-findings-evidence
status: open
created: 2026-12-23T18:06Z
---
`transitions.toml:163-164` take any `blast_radius` and `hardening_complete` since
the last transition. One of 198 commits passed on two other findings' events.
Every transition also voids the evidence of fixers in flight: 457 and 432 records
for 216 findings, and the rework path (`phase-fix-loop.md:80-83`) does not say to
re-record.

Filtering on `finding_id` and anchoring on that finding's `fix_start` would fix
both. Check it against reworked findings, and against `merge_finding`.

Also here: `impact_graph.py blast_radius` on an unknown node prints `[]` with exit
0, and the gate accepts `affected_count=0`. 14 events record 0. An unknown node
should be an error that says so.

Done when a sibling's evidence does not pass the gate, a sibling's commit does
not void one's own, and an unknown node exits non-zero.

## log
- 2026-12-23T18:06Z created
