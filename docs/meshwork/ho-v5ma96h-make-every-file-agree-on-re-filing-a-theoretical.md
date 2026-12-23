---
id: ho-v5ma96h
title: Make every file agree on re-filing a theoretical finding
category: fixes
parent: ho-epbm8fs
seq: 56
verify: contains tests/test_theoretical_defer.py /def test_[a-z0-9_]*refiling_text/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f18-two-files-disagree-on-re-filing-a-theoretical-finding
status: open
created: 2026-12-23T18:06Z
---
`SKILL.md:41` and `phase-fix-loop.md:33` say re-filing under the same id as
`user_reachable` puts the finding back on the board. `punchlist-format.md:52` says
the id stays deferred and to file a new one. The ledger does the second: BH-703
was re-filed and never came back.

Correct the first two, unless the owner wants the behaviour they describe.

Done when a test ties the text of all three to what the queries do.

## log
- 2026-12-23T18:06Z created
