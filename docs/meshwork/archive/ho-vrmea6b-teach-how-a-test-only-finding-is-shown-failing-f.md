---
id: ho-vrmea6b
title: Teach how a test-only finding is shown failing first
category: fixes
parent: ho-epbm8fs
seq: 53
verify: contains skills/holtz/references/step-10-fix-loop.md /mutant/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f28-a-test-only-finding-cannot-follow-the-fast-path
status: done
created: 2026-12-23T18:40Z
---
`step-10-fix-loop.md:40` sends `test/*` findings to the Fast Path, whose first
step (`:53`) is "Write failing test. Verify it fails". A new test for correct code
passes. tqdm run 2 closed 65 such findings; its own fixer protocol had the test
fail on a mutant and recorded that as `test_failed_before_fix`, which reads as if
it failed on the real tree.

Teach the mutant rule. Open, the owner's call: whether the event gets a field
that names the mutant.

Done when the Fast Path has a `test/*` branch that can be followed as written.

## log
- 2026-12-23T18:40Z created
- 2026-12-26T01:52Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-26T01:52Z doing→done — verify exit 0 @ 10038c7+29

## comments
- 2026-12-26T01:22Z [claude (cab6a435-0819-4f94-abd6-012c3cb511f6)] Owner, 2026-12-26, in session. Asked whether the ledger should name what was broken when a test-only finding is shown failing on a mutant: chose "Add a 'mutant' field (Recommended)": "An optional field on the failing-test event naming the deliberate break, such as 'std.py:88 return True removed'."
