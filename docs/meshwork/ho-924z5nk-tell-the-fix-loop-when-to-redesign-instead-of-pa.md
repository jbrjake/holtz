---
id: ho-924z5nk
title: Tell the fix loop when to redesign instead of patching again
category: fixes
parent: ho-epbm8fs
seq: 38
verify: contains skills/holtz/references/phase-fix-loop.md /same (fix )?commit/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f13-fixes-breed-findings-and-nothing-says-to-redesign
status: open
created: 2026-12-23T18:06Z
---
About half of what tqdm run 2 filed after the audit names an earlier fix as the
cause. Per-finding fixers stacked mechanisms on mechanisms until the agent, on
its own, grouped findings by the commit that caused them and replaced three
designs: 24 findings closed, 417 fewer lines. The skill has no such step.

Open, the owner's call: the rule (for example, two open findings naming one fix
commit go to one redesign fixer), whether a finding records its causing commit as
a field so a gate can count them, and whether `converge` should name regressions
the run caused at any severity.

Done when the fix loop teaches the rule he picks.

## log
- 2026-12-23T18:06Z created
