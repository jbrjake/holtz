---
id: ho-z0nkgd6
title: Tie fix_commit's evidence to the finding it closes
category: fixes
parent: ho-tk3yh0c
seq: 22
verify: contains tests/test_enforcement_predicates.py /def test_[a-z0-9_]*evidence_names_the_finding/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f11-fix_commit-accepts-another-findings-evidence
status: done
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
- 2026-12-24T20:09Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T20:09Z doing→done — verify exit 0 @ 84cee19+9

## comments
- 2026-12-24T18:40Z [claude (7d870018-9648-49d5-b8c3-2dbd151b5426)] `fix_commit` now has one gate keyed on its own finding: `item_has_failing_test`
  in protocol.toml counts `tdd_evidence` for `{{item_id}}` since that finding was
  last resolved (ho-vcsset2). `blast_radius` and `hardening_complete` still take
  any finding's event since the last transition, and that window is the pattern
  to give them. In the tqdm ledger all 216 fixes were of distinct findings, so a
  per-finding window strands nothing there.
- 2026-12-24T20:09Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Both gates count from the finding's last fix_start, or its last resolution if later. All 198 fix_commits in the tqdm ledger pass. Also fixed, because the new error would have broken the taught step: impact_graph.py read no graph from a fixer's worktree when the project does not track docs/holtz, and answered []. It now reads the audited checkout's. 'neighbors' on an unknown node still prints []; no skill file teaches it.
