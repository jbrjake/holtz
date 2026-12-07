---
id: ho-hf99yex
title: Redraw phase-fix-loop.md's convergence diagram to the lens-clean rule the gates check
category: fixes
discovered-from: ho-xegeyr9
seq: 4
docs:
  - skills/holtz/references/phase-fix-loop.md#step-14-lens-rotation
verify: "all(lacks skills/holtz/references/phase-fix-loop.md /zero OPEN items/, lacks skills/holtz/references/phase-fix-loop.md /3 consecutive LOW/)"
status: done
created: 2026-12-07T15:44Z
parent: ho-0mp00zf
---
The `dot` block in `skills/holtz/references/phase-fix-loop.md` labels lens
completion "zero OPEN items AND no new items (2 iters) AND suite stable?"
(`:276`) and lens switching "(COMPLETE OR 3 consecutive LOW)" (`:278`).

`set complete perspective` (`enforcement/transitions.toml:514-546`) checks
`lens_critical_resolved` and `lens_user_reachable_high_closed`, plus two
`iteration_complete` events for the lens, the quiz, a full-suite green and the
linter. The prose at `phase-fix-loop.md:242` already says this ("A lens passes
clean when every CRITICAL and every `user_reachable` HIGH filed under that lens
is resolved or deferred"); the diagram under it contradicts it. Nothing in the
tree teaches a "3 consecutive LOW" switch.

The diagram is in a plugin-vended skill file, so the change is `fix:`.
The README's copy, `docs/diagrams/holtz-convergence.dot`, was redrawn in the
working tree under ho-xegeyr9 and left uncommitted for the owner's review; it
can serve as the label text, minus its README-only styling.

## log
- 2026-12-07T15:44Z created
- 2026-12-07T18:44Z open→doing — claimed by claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)
- 2026-12-07T18:47Z doing→done — verify exit 0 @ 945839b+1

## comments
- 2026-12-07T18:47Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] Done in 945839b (v0.170.44): lens-clean label and the final-sweep tail redrawn from docs/diagrams/holtz-convergence.dot's label text; the switch and reset nodes are gone; sweep-strategy branch and iteration_boundary node kept. Contract test tests/test_convergence_diagram.py, 9 of 10 RED on the unmodified doc. graphviz renders it. Full suite and CI not run.
