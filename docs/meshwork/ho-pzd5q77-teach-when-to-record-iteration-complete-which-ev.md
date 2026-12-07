---
id: ho-pzd5q77
title: "Teach when to record iteration_complete, which every lens's completion needs twice"
category: fixes
discovered-from: ho-xegeyr9
seq: 8
docs:
  - skills/holtz/references/phase-fix-loop.md#step-14-lens-rotation
verify: contains skills/holtz/references/phase-fix-loop.md iteration_complete
status: open
created: 2026-12-07T15:44Z
parent: ho-0mp00zf
---
`set complete perspective` (`enforcement/transitions.toml:538-539`) requires
at least two `iteration_complete` events for the lens, and 120 s since the
last one. The only place any skill file names the event is the
quick-reference example at `skills/holtz/SKILL.md:171`. No phase document says
what counts as an iteration or when to record one; the run learns it from the
gate's refusal ("two clean iterations required for stability — record each
with `sahjhan event iteration_complete`").

Checked with `git grep iteration_complete -- skills agents enforcement/scripts
enforcement/hooks hooks commands`: one hit, `SKILL.md:171`.

What an iteration *is* (one fix batch per lens? one `/clear` window?) is not
written down anywhere this session found. Read `git log -S iteration_complete`
for the intent before teaching it, and put any ambiguity to the owner.

## log
- 2026-12-07T15:44Z created
