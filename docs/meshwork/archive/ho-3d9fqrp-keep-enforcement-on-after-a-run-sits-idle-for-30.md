---
id: ho-3d9fqrp
title: Keep enforcement on after a run sits idle for 30 minutes
category: fixes
parent: ho-zbavnmz
seq: 16
relates: [ho-kwfxx7s, ho-fjtbqef]
verify: "all(lacks enforcement/hooks/stop_hook.py /Consider cleaning up/, contains tests/test_protocol_enforcement.py /def test_[a-z0-9_]*stale_cache_compound_line/)"
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f2-enforcement-switches-off-after-a-30-minute-break
status: done
created: 2026-12-23T18:06Z
---
After 30 minutes without a sahjhan command the cache is stale and the TDD gate,
commit gate, bash guard, event recording and Stop block all stand down.
`protocol_tracker.py:516` returns on a stale cache before the
`contains_sahjhan_cmd` branch (`:541`), so a resume typed as part of a longer
shell line does not bring them back. In tqdm run 2 that left 86, 96 and 110 Bash
calls unrecorded after three resumes.

`stop_hook.py:193` tests freshness before it looks for running agents, and tells
the user to consider deleting `docs/holtz/.sahjhan/`, the live audit. It did so
six times on a live or just-converged run.

Done when a sahjhan command inside a compound line refreshes a stale cache; the
Stop hook, on a stale cache with agents running, says what it says on a fresh
one; and no hook message suggests deleting audit state. Editing a daemon-calling
hook needs `scripts/hash-trusted-callers.sh`.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T18:04Z handoff by claude (7d870018-9648-49d5-b8c3-2dbd151b5426)
- 2026-12-24T19:44Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T19:44Z doing→done — verify exit 0 @ 433d3cc+7

## comments
- 2026-12-24T19:44Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Replayed over the 15,536 Bash calls in the tqdm transcripts: calls made while the cache was stale drop from 423 to 34, most of them the resuming call itself. The cache still goes stale after 30 minutes with no sahjhan command, and a window that opens with other commands stays unguarded until one runs. A line that commits and runs sahjhan now charges the commit first and re-syncs second, on a fresh cache as well as a stale one; before, 'git commit && sahjhan transition fix_commit' left the commit it registered charged.
