---
id: ho-2begf18
title: Settle when a stale sweep is owed and teach only that
category: fixes
parent: ho-epbm8fs
seq: 34
verify: contains tests/test_stale_sweep.py /def test_[a-z0-9_]*cadence_matches_the_gate/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f6-stale-sweeps-are-taught-as-owed-after-the-gate-stops-asking
status: done
created: 2026-12-23T18:06Z
---
35 sweeps, 4,420 verdicts, 8 findings retired, about a tenth of the run's tokens.
`pattern_analysis_overdue` had been false since round 8, and
`phase-fix-loop.md` still teaches the sweep as owed, at three cadences
(`:104`, `:181`, `:183`). `:183` also stops all fixing while it runs.

Open, the owner's call: once per window, only over files changed since the last
sweep, or only before the final sweep. A script can settle "code unchanged"
without an agent. Whether two dry pattern rounds should end the obligation for
the rest of the run is part of the same choice.

Done when one cadence is taught and a test ties it to the query that enforces it.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T20:39Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T20:58Z doing→done — verify exit 0 @ 14e3a6b+15

## comments
- 2026-12-24T20:33Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] RULED (Jon, 2026-12-24, in session). Asked when a stale sweep is owed, with the suggestion of one sweep, just before the final sweep, against once per window or only over changed files. His words: 'one sweep just before the final is fine.'
- 2026-12-24T20:54Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] RULED (Jon, 2026-12-24, in session). His D8 (2026-08-22) had a stale sweep replace each owed pattern round past round 8. Asked what a run owes after round 8 now that the one sweep sits just before the final sweep: 'Nothing more' (pattern rounds stop at 8, or earlier after two in a row that find nothing), over keeping rounds owed until two find nothing. The amplification breaker's lack of input after round 8 stays with ho-74y3ak5.
