---
id: ho-3mqszng
title: Settle what sends a final sweep back
category: fixes
parent: ho-96d8n26
seq: 51
relates: [ho-341g7s6]
verify: lacks skills/holtz/references/phase-convergence.md /If it filed any finding/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f14-one-rule-says-any-finding-dirties-the-final-sweep-and-the-next-says-it-need-not
status: done
created: 2026-12-23T18:06Z
---
Step 15.4 sends any finding to `sweep_dirty`; Step 15.5's gate lets MEDIUM and LOW
stay open. In tqdm run 2 the last extra round was for two LOWs in a 23-line
delta.

"Any finding filed -> sweep_dirty" is the text of the route the owner chose on
2026-12-07 (ho-341g7s6), so this is his call. The options: keep it; CRITICAL and
HIGH only, the same line `converge` draws; or that plus any regression this run
caused.

Done when both items state the rule he picks.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T21:05Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T21:06Z doing→done — verify exit 0 @ 9789158+9

## comments
- 2026-12-24T21:05Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] RULED (Jon, 2026-12-24, in session). Asked what should send a final sweep back to the fix loop, with the suggestion 'the same line again: only a CRITICAL or user-reachable HIGH', and told the catch: a small regression caused by the run's own fixes could then ship as an open MEDIUM or LOW. His words: 'agree with your suggestion.'
