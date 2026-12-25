---
id: ho-0m3my69
title: Keep Justine's reachability when the merge joins her finding to Holtz's
status: open
category: fixes
parent: ho-96d8n26
discovered-from: ho-haspcw2
verify: contains tests/test_merge_punchlists.py /def test_[a-z0-9_]*more_reachable/
docs:
  - skills/holtz/references/merge-protocol.md#same-bug
seq: 46
created: 2026-12-25T04:27Z
handoff: | # 2026-12-25T04:45Z claude (6db27e46-b936-4c52-9a0b-097cb7982f68)
  Not started. It needs one choice from the owner first, and it was put to
  them at the
  end of the 2026-12-24 session: check this task's comments for the
  answer.
  
  **The choice.** When Justine graded a bug more reachable than Holtz did
  and the two
  are joined: (a) re-file his id at her reachability, as `apply_merge`
  does for
  severity, or (b) keep such a pair out of `same_place_pairs`, so both
  stay.
  
  **Where.** `enforcement/scripts/merge_punchlists.py`: `apply_merge`
  builds `highest`
  per Holtz id and re-files with `replace(holtz_finding, severity=...)`.
  Order is
  `user_reachable`, `fault_injected`, `theoretical`. For (a),
  `severity_disagreements`
  only holds pairs whose severities differ, so a pair that differs in
  reachability alone
  needs its own path to the re-file, and the report should list it.
  
  **Check first for (a).** Whether re-filing an id that
  `theoretical_courier.py` has
  already deferred puts it back on the board. `open_theoretical_findings`
  and the
  openness queries exclude any id with a `finding_deferred`, whatever its
  latest filing
  says, so (a) may do nothing for `theoretical`. If so, (b) is right for
  that grade.
  
  **Tests.** `tests/test_merge_punchlists.py`: the `board` fixture runs
  the script on a
  real ledger, `_ONE_BUG` names the pair.
  `test_the_escalation_keeps_the_grading_that_routes_it`
  is the opposite case and must stay green.
  
  **State.** Full suite on 7648745: 4183 passed, 8 skipped, one process
  per file. Dev is
  not pushed and CI has not run on anything since the last push. The ask
  to sahjhan
  (refuse an event type the config does not declare, ho-m0ywync) is still
  unanswered.
---

A join keeps Holtz's finding as it is graded and drops Justine's. `apply_merge` in
`enforcement/scripts/merge_punchlists.py` raises his severity to hers and carries
his `reachability` over. So when he graded a bug `theoretical` and she showed a
user can reach it, the joined finding stays `theoretical`: it is already deferred,
and her proof is gone. `fault_injected` against `user_reachable` leaves the fix loop
the same way and waits for a hardening batch.

It happened once in tqdm run 2 among the pairs that are one bug: BH-073
(`fault_injected`) and BJ-094 (`user_reachable`), both LOW. 9 of the 146 pairs at one
place are graded that way; none has Holtz at `theoretical`.

Two ways to close it: re-file his id at her reachability, as severity is; or never
offer such a pair, so hers stays on the board. The first needs a check of what a
re-filed id does once `theoretical_courier.py` has deferred it.

Done when a pair he graded less reachable than she did ends as one open,
`user_reachable` finding, or as two.

## log
- 2026-12-25T04:27Z created
- 2026-12-25T04:45Z handoff by claude (6db27e46-b936-4c52-9a0b-097cb7982f68)
