---
id: ho-jrx4g3e
title: Teach when the fix loop hands over to lens rotation
category: fixes
parent: ho-c3wabwr
discovered-from: ho-nkq5p22
relates: [ho-pzd5q77, ho-hf99yex]
seq: 55
verify: contains tests/test_taught_gate_lists.py /def test_[a-z0-9_]*step_14_entry/
docs:
  - skills/holtz/references/phase-fix-loop.md#step-14-lens-rotation
status: done
created: 2026-12-09T19:11Z
---

Nothing in `phase-fix-loop.md` or `step-10-fix-loop.md` says when Step 10
stops and Step 14 begins. Step 10 "works `user_reachable` findings" and its
output rules say "Nothing else until convergence". The diagram's only route
into a lens sweep is `lens_clean -> mark -> all_done -> lens_rotate`. `mark`
is `set complete perspective`, whose gate (`enforcement/transitions.toml:538`)
needs two `iteration_complete` events for the current lens, and only a Step
14 sweep records those. Read literally, the files say to clear the whole
worklist before sweeping any lens.

tqdm run 2 (holtz 0.170.51, `docs/holtz/runs/1/ledger.jsonl` in that
checkout) did exactly that. The last HIGH closed at the window-5 boundary
(2026-12-09T01:54Z), with 0 CRITICAL, 0 HIGH, 90 MEDIUM and 52 LOW open.
Windows 6-12 went to MEDIUM and LOW findings (open 142 -> 74), and window 13
started the same way. The ledger has no `iteration_complete`, `quiz_posed`
or `lens_rotate`; STATUS.md reads `Perspectives (0/13)`. The skill lets
every LOW and half of the MEDIUMs be deferred (`step-10-fix-loop.md`,
Priority Deferral), and convergence does not need them closed ("CONVERGED
(MEDIUM/LOW may still be open)"). #73's quiz is posed only in a lens sweep
(`transitions.toml:543-544`). The owner had to ask the session why it was
still fixing, which the owner ruled makes run 2 a failed run (comment).

The fix teaches when the hand-over happens and where the remaining
MEDIUM/LOW findings go: fixed inside the lens iterations, deferred, or left
open. Ask the owner before choosing. Test it the way
`tests/test_taught_gate_lists.py` tests the other taught sequences, on the
doc's own text and line order.

## log
- 2026-12-09T19:11Z created
- 2026-12-25T05:50Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-25T05:50Z doing→done — verify exit 0 @ d5a293b+12

## comments
- 2026-12-09T19:11Z [claude (90b3354c-5e0a-422d-890d-57b5d4eceb16)] Owner, 2026-12-09, in session, verbatim, after asking the tqdm session why it was still fixing MEDIUM and LOW findings with 0 of 13 lenses passed: "i asked the session why it's doing this, so it will probably finish up now, but from your perspective this should be considered a failed run because i should never need to prompt like this"
- 2026-12-23T18:07Z [claude (e77145ab-711c-48e1-8f47-f93993ef61ca)] From the run 2 transcripts (postmortem F1, F5, F13). The hand-over point is dated: at 2026-12-09T01:37:14Z (fc2cafa3 L1275) findings.py printed 0 CRITICAL and 0 HIGH at any reachability, which met the findings half of every lens's gate; the agent noted it and dispatched MEDIUMs for six more windows. Two more texts push the same way: phase-fix-loop.md:41 'Take findings in punchlist order' has no stopping point, and the diagram's lens_clean node sends a lens with no quiz to iteration_boundary, so after /clear the run is back in the fix loop. What follows the hand-over is broken too: ho-6psdjah.
- 2026-12-25T05:26Z [claude (cab6a435-0819-4f94-abd6-012c3cb511f6)] Owner, 2026-12-25, in session. Put to them: Holtz hands over to lens rotation once no CRITICAL and no user-reachable HIGH is open; what happens to the MEDIUM and LOW findings left? Chose "Leave them open (Recommended)": "Go straight to the lenses. This matches your README ('nothing: it can stay open') and is the shortest run. They stay listed in the punchlist at the end."
