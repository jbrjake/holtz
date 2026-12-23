---
id: ho-74y3ak5
title: Give the amplification breaker an input after round 8
category: fixes
parent: ho-epbm8fs
seq: 36
relates: [ho-2begf18, ho-924z5nk]
verify: contains tests/test_amplification_breaker.py /def test_[a-z0-9_]*after_round_eight/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f7-the-amplification-breaker-stopped-reading-anything-after-round-8
status: open
created: 2026-12-23T18:06Z
---
`amplification_diverging` reads the last three `pattern_analysis_complete` rows.
From round 9 the skill runs stale sweeps in place of rounds, so its inputs stop
changing. In tqdm run 2 nine windows in a row filed more than they closed (156
against 78) and it stayed false. It also counts from the start of the fix loop,
so an old backlog being closed hides new growth.

Read the breaker's plan and rulings before proposing anything
(`docs/superpowers/plans/`, D4 and D7 in `enforcement/protocol.toml`'s comments).
The design is the owner's call.

Done when a test replays windows shaped like those nine, after round 8, and the
breaker reports divergence.

## log
- 2026-12-23T18:06Z created
