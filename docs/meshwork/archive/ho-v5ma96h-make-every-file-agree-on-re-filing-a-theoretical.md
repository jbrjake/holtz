---
id: ho-v5ma96h
title: Make every file agree on re-filing a theoretical finding
category: fixes
parent: ho-epbm8fs
seq: 56
verify: contains tests/test_theoretical_defer.py /def test_[a-z0-9_]*refiling_text/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f18-two-files-disagree-on-re-filing-a-theoretical-finding
status: done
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
- 2026-12-25T05:37Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-25T05:37Z doing→done — verify exit 0 @ 2f0b5bc+14

## comments
- 2026-12-25T05:26Z [claude (cab6a435-0819-4f94-abd6-012c3cb511f6)] Owner, 2026-12-25, in session: offered "Make re-filing reopen" as one answer to what the merge does with a more reachable grade, and did not choose it. A deferred id stays deferred, so this task corrects SKILL.md and phase-fix-loop.md to say file a new finding.
