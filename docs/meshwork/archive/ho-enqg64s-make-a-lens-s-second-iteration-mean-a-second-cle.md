---
id: ho-enqg64s
title: Make a lens's second iteration mean a second clean sweep
category: fixes
parent: ho-07tawnn
seq: 28
relates: [ho-pzd5q77, ho-6psdjah]
verify: contains tests/test_lens_scoped_completion.py /def test_[a-z0-9_]*iteration_spacing/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f5-two-clean-iterations-need-not-be-clean-or-apart
status: done
created: 2026-12-23T18:06Z
---
Two faults in one gate pair (`transitions.toml:538-539`), plus a Stop hook that
punishes the wait.

- The count takes any two `iteration_complete` rows. In tqdm run 2 every lens
  recorded both with the sweep's findings open. `phase-fix-loop.md:242` says fix
  them first; `:250` says a lens is clean with MEDIUM and LOW open.
- `min_elapsed` measures from the last iteration, not between the two, so it is
  met by sleeping and blocks sweeps that were half an hour apart.
- `stop_hook.py:85` counts only `subagent` tasks as work in flight, so a turn
  cannot end on a background timer.

Open, the owner's call: what "clean" means for an iteration, and whether the
timer goes once an iteration is tied to a sweep.

Done when two back-to-back records do not satisfy the gate, two real sweeps need
no sleep, and lines 242 and 250 agree.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T20:33Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T20:36Z doing→done — verify exit 0 @ d008b09+8

## comments
- 2026-12-24T20:33Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] RULED (Jon, 2026-12-24, in session). Asked what makes a lens iteration clean, with the suggestion 'no CRITICAL or HIGH open from that sweep, the same line converge draws', each iteration tied to its own sweep, and the 120-second timer dropped. His words: 'yes same line as converge. and lose the timer.'
