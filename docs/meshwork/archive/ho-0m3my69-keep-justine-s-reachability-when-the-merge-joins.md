---
id: ho-0m3my69
title: Keep Justine's reachability when the merge joins her finding to Holtz's
status: done
category: fixes
parent: ho-96d8n26
discovered-from: ho-haspcw2
verify: contains tests/test_merge_punchlists.py /def test_[a-z0-9_]*more_reachable/
docs:
  - skills/holtz/references/merge-protocol.md#same-bug
seq: 46
created: 2026-12-25T04:27Z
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
- 2026-12-25T05:26Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-25T05:30Z doing→done — verify exit 0 @ 8bd3463+10

## comments
- 2026-12-25T05:26Z [claude (cab6a435-0819-4f94-abd6-012c3cb511f6)] Owner, 2026-12-25, in session. Asked what a join does when Justine graded the bug more reachable than Holtz: chose "Raise his, or keep both (Recommended)": "If his finding is still open, re-file it at her reachability, the way severity already works. If his is already closed or auto-deferred as theoretical, file hers as its own finding, since raising his would do nothing." The option "Make re-filing reopen" (change the queries so a re-filed deferred finding is open again) was offered and not chosen, so a deferred id stays deferred.
