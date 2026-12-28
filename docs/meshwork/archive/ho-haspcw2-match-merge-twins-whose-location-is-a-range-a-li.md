---
id: ho-haspcw2
title: "Match merge twins whose location is a range, a list or prose"
category: fixes
parent: ho-96d8n26
seq: 44
verify: contains tests/test_merge_punchlists.py /def test_[a-z0-9_]*location_list/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f12-the-merge-misses-twins-it-should-match
status: done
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
- 2026-12-25T00:59Z handoff by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
- 2026-12-25T02:24Z handoff by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
- 2026-12-25T02:59Z handoff by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
- 2026-12-25T04:11Z open→doing — claimed by claude (6db27e46-b936-4c52-9a0b-097cb7982f68)
- 2026-12-25T04:28Z doing→done — verify exit 0 @ b38a084+13

## comments
- 2026-12-25T04:13Z [claude (6db27e46-b936-4c52-9a0b-097cb7982f68)] Replayed the whole tqdm run 2 merge (133 Holtz findings as of seq 1267, her 94 from
  `docs/holtz/archive/justine-2026-12-08/PUNCHLIST.md`) with a prototype. The replay of
  today's code gives the 8 agreements the run recorded, so the input is right.
  
  1. Location cannot tell twins from neighbours. BH-108 and BJ-024 are both
     `bug/state` at `std.py:663-677` and are different bugs. So "ranges match" and "no
     pair of different bugs matches" cannot both hold.
  2. Joining automatically on any overlap or within 5 lines finds 11 of the 28 and
     makes 13 pairs nobody joined by hand. By my reading 6 are different bugs:
     BH-252/BJ-035, BH-101/BJ-019, BH-110/BJ-004, BH-108/BJ-024, BH-297/BJ-008,
     BH-113/BJ-003. BH-101 also takes BJ-019 from its real twin BH-064.
  3. Today's rule already loses one. BH-210 (crash on unknown total, `rich.py:28-44`)
     was joined to BJ-054 (numeric `unit_scale` ignored, HIGH, `rich.py:32`). An
     agreement records nothing for her side, and no ledger row names BJ-054.
  4. Pairs to read if a reader confirms each: 47 in the same category (11 of the 28,
     all 8 of today's), 146 in any category (21 of the 28).
- 2026-12-25T04:16Z [claude (6db27e46-b936-4c52-9a0b-097cb7982f68)] Owner, in session. Asked "who decides they are the same bug" for a Holtz and a
  Justine finding at one place: chose "Merge agent confirms (Recommended)" — the script
  only lists pairs at the same place, the merge agent reads both descriptions and names
  the ones that are the same bug, and any pair it does not name stays as two findings.
  Asked whether it should also see pairs whose category differs: chose "Any category
  (Recommended)".
- 2026-12-25T04:28Z [claude (6db27e46-b936-4c52-9a0b-097cb7982f68)] Built as ruled. `--pairs` writes every same-place pair to
  `docs/holtz/justine/SAME-PLACE.md`; `--same BH-NNN:BJ-NNN ...` takes the ones the
  agent read as one bug; a run with pairs and no `--same` is refused; a name the file
  does not list is refused before anything is filed.
  
  Two of the protocol's rules changed with it, and neither was put to the owner on its
  own: several of her findings can now join one of his (BH-004 was both BJ-001 and
  BJ-084), and "same bug" is written down as "fixing Holtz's finding as he wrote it
  also fixes Justine's".
  
  Replay of tqdm run 2: 146 pairs, 21 of the 28 and all 8 of the run's agreements among
  them. 7 of the 28 are not at one place and still cannot be offered: BH-001/BJ-008,
  BH-067/BJ-003, BH-290/BJ-003, BH-107/BJ-083, BH-116/BJ-087, BH-116/BJ-088,
  BH-300/BJ-066.
  
  Two blind trials, a Sonnet agent each with the new protocol and that file and no
  answers: 38 and 39 pairs named, the second being the first plus BH-004/BJ-001. 17 and
  18 of the 21, 6 of the run's 7 right agreements, none of the 7 pairs read as different
  bugs (one of the 7, BH-210/BJ-054, is modelled in merge-examples.md). I read the 15
  nobody had joined: 14 hold, and BH-254/BJ-056 drops her note that the Tk and
  matplotlib bars ignore `delay` too. Both trials named it, the second with a rule
  against it in front of it.
