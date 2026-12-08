---
id: ho-0mp00zf
title: Fix the convergence defects the README rewrite turned up
status: done
category: fixes
discovered-from: ho-xegeyr9
verify: "all(absent docs/meshwork/ho-341g7s6-put-step-16-s-final-sweep-where-its-findings-can.md, absent docs/meshwork/ho-hf99yex-redraw-phase-fix-loop-md-s-convergence-diagram-t.md, absent docs/meshwork/ho-8ycw2ke-make-converge-s-two-config-comments-say-what-its.md, absent docs/meshwork/ho-pzd5q77-teach-when-to-record-iteration-complete-which-ev.md, absent docs/meshwork/ho-384pnec-return-a-blocked-converge-to-fix-loop-before-ste.md)"
docs:
  - README.md#convergence
seq: 1
created: 2026-12-07T18:17Z
---

Four defects found on 2026-12-07 while checking the README's Convergence
section (ho-xegeyr9) against the tree. The README now describes the
`converge` gate, but the skill files and config comments still disagree
with it in four places.

Owner, 2026-12-07, verbatim: "OH MY GOD WHY DID YOU BURY THIS STUFF INSTEAD
OF FIXING IT????? I WAS ABOUT TO TELL YOU TO DRAFT RELEASE NOTES! MAKE SURE
THEY ARE IN A TREE AND ARE THE PRIORITY FOR NEXT SESSION."

- ho-341g7s6: Step 16's resweep is taught after `confirm_convergence`, so
  its findings cannot send the run back. Needs the owner's call on the fix.
- ho-hf99yex: `phase-fix-loop.md`'s own convergence diagram still teaches the
  old lens-clean rule.
- ho-8ycw2ke: two `converge` comments describe conjuncts that are gone.
- ho-pzd5q77: `iteration_complete` is required twice per lens and taught
  nowhere.

## log
- 2026-12-07T18:17Z created
- 2026-12-07T19:03Z open→done — verify exit 0 @ a9c0913+3

## comments
- 2026-12-07T18:38Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] Fifth child ho-384pnec added on the owner's word, 2026-12-07, in session: "Doc fix now (Recommended)" for Step 15 item 7 (iteration_boundary taught from final_sweep). Verify extended to it; title drops the count.
- 2026-12-07T19:03Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] All five children done: ho-341g7s6 (8e845fb), ho-384pnec (432e689), ho-hf99yex (945839b), ho-8ycw2ke (180b108), ho-pzd5q77 (a9c0913). v0.170.42 through v0.170.46 on dev, not pushed. Full suite and CI not run at the time of this close.
