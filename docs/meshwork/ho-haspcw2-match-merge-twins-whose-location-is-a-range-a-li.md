---
id: ho-haspcw2
title: "Match merge twins whose location is a range, a list or prose"
category: fixes
parent: ho-ws1mcvk
seq: 44
verify: contains tests/test_merge_punchlists.py /def test_[a-z0-9_]*location_list/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f12-the-merge-misses-twins-it-should-match
status: open
created: 2026-12-23T18:06Z
---
`parse_location` reads one path and one trailing line. "`a.py:39` and `a.py:51`"
becomes a path with a backtick in it, `std.py:10, 20` has no line, and a range
keeps only its start. The run's one CRITICAL (BJ-063) missed its twin (BH-006)
that way. The merge joined 8 pairs; at least 28 more were joined later by hand.

11 of the 28 are parsing. 7 have the same lines and a different category, which
`merge-protocol.md:55` rules out on purpose; whether to list those as candidates
for the merge agent is the owner's call.

`hardening_batch.py` imports the same parser: see the hardening task.

Done when lists, "and", and overlapping ranges match in a test built from the
pairs above.

## log
- 2026-12-23T18:06Z created
