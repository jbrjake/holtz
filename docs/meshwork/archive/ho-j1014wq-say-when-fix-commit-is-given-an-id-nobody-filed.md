---
id: ho-j1014wq
title: Say when fix_commit is given an id nobody filed
category: fixes
parent: ho-zbavnmz
seq: 67
verify: contains tests/test_fix_loop_eligibility.py /def test_[a-z0-9_]*unknown_id/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f31-fix_commit-misnames-an-unknown-id
status: done
created: 2026-12-23T18:40Z
---
`fix_commit`'s first gate (`transitions.toml:144`) asks whether the id is
`user_reachable`. An id that was never filed fails it too, so the refusal says
"only user_reachable findings are fix-loop eligible … re-file it". A fixer in
tqdm run 2 passed a commit hash and concluded its finding was graded wrong.

`merge_finding` and `defer` already have a "finding must exist" gate to copy.

Done when an unknown id is refused as unknown.

## log
- 2026-12-23T18:40Z created
- 2026-12-26T01:48Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-26T01:48Z doing→done — verify exit 0 @ c936dbc+9
