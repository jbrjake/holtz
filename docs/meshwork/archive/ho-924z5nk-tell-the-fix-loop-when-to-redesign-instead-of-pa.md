---
id: ho-924z5nk
title: Tell the fix loop when to redesign instead of patching again
category: fixes
parent: ho-epbm8fs
seq: 38
verify: contains skills/holtz/references/phase-fix-loop.md /same (fix )?commit/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f13-fixes-breed-findings-and-nothing-says-to-redesign
status: done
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
- 2026-12-24T21:05Z open→doing — claimed by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T21:13Z doing→done — verify exit 0 @ 773b3c7+7

## comments
- 2026-12-24T21:05Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] RULED (Jon, 2026-12-24, in session). Asked when the fix loop should redesign instead of patching again, with the suggestion 'when two open findings trace to the same fix commit, one fixer redesigns that change'. His word: 'sure'. Not asked: a field for the causing commit with a gate that counts it, or converge naming regressions.
- 2026-12-24T21:13Z [claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)] Built: a finding whose defect one of the run's own fixes introduced ends its description with 'caused by <hash>', and findings.py by-cause lists the fix commits that caused two or more open user_reachable findings. No schema field and no gate. Measured on run 2, by the looser test of a description naming a fix commit for any reason: 57 commits, 162 findings, one group of 34. That is why the phrase has to say caused by. The next run should show how often it really fires.
