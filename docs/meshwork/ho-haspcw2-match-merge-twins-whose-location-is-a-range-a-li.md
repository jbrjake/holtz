---
id: ho-haspcw2
title: "Match merge twins whose location is a range, a list or prose"
category: fixes
parent: ho-96d8n26
seq: 44
verify: contains tests/test_merge_punchlists.py /def test_[a-z0-9_]*location_list/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f12-the-merge-misses-twins-it-should-match
status: open
created: 2026-12-23T18:06Z
handoff: | # 2026-12-25T02:24Z claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
  Not started. The parsing half needs no ruling.
  
  **One question is held for the owner and leads `prime`:** whether an
  affected
  suite run may include just the test that names a changed README
  (ho-earbrhv). Put
  it first.
  
  **Where.** `enforcement/scripts/merge_punchlists.py`: `parse_location`
  returns
  one path, one line, one symbol. `same_bug` compares them,
  `_sort_key`-style
  ordering near line 252 and the candidate scan near line 296 use `.line`,
  and
  lines 314 to 320 use `.path`.
  
  **Shape.** A location is several places, each a path with a line span.
  Keep
  `parse_location` returning the first place, because
  `hardening_batch.py:106`
  takes `.path` from it and ho-rhq909x fixes what it does with prose. Add
  a
  function that returns them all, and have `same_bug` match when any place
  of one
  is on the same path as, and overlaps or is within `LINE_PROXIMITY` of,
  any place
  of the other.
  
  **Build the test from the real pairs.** They are in tqdm's ledger
  (`~/Documents/3rd-party-code/tqdm/docs/holtz/runs/1/ledger.jsonl`,
  `finding`
  rows; the pairs joined later by hand are the duplicate deferrals).
  Spellings seen:
  "`a.py:39` and `a.py:51`", `std.py:10, 20`, `keras.py:55-95`, and prose
  after the
  line. BJ-063 and BH-006 are the CRITICAL that was missed. Replay all of
  them before
  and after and say how many of the 28 now match, and that no pair of
  different bugs
  does: a wrong merge loses a finding, which is worse than a missed twin.
  
  **Owner's call, not needed to start:** 7 pairs have the same lines and a
  different
  category. `merge-protocol.md:55` rules that out on purpose.
  
  **State.** dev is at v0.171.6. The full suite passed on c362129: 4103
  passed, 8
  skipped, one process per file. Nothing is pushed and CI has not run.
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
- 2026-12-25T00:59Z handoff by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
- 2026-12-25T02:24Z handoff by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
