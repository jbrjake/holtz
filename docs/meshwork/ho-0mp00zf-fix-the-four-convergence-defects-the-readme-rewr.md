---
id: ho-0mp00zf
title: Fix the four convergence defects the README rewrite turned up
status: open
category: fixes
discovered-from: ho-xegeyr9
verify: "all(absent docs/meshwork/ho-341g7s6-put-step-16-s-final-sweep-where-its-findings-can.md, absent docs/meshwork/ho-hf99yex-redraw-phase-fix-loop-md-s-convergence-diagram-t.md, absent docs/meshwork/ho-8ycw2ke-make-converge-s-two-config-comments-say-what-its.md, absent docs/meshwork/ho-pzd5q77-teach-when-to-record-iteration-complete-which-ev.md)"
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
