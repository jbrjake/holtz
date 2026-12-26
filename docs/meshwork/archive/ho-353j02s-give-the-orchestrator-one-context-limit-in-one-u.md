---
id: ho-353j02s
title: "Give the orchestrator one context limit, in one unit"
category: fixes
parent: ho-epbm8fs
seq: 63
verify: lacks skills/holtz/references/phase-fix-loop.md /exceeds 60%/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f27-the-context-limit-has-two-values
status: done
created: 2026-12-23T18:40Z
---
`SKILL.md:236` sets a soft ceiling of about 300K tokens. `phase-fix-loop.md:260`
says to wrap up past 60% of the window, which is 600K where the window is 1M.
Windows in tqdm run 2 ended between 313K and 421K, and nothing told one that
crossed 300K. `justine-skill.md:320` has the 60% rule too; judge it separately.

Done when the fix loop states SKILL.md's ceiling and no other.

## log
- 2026-12-23T18:40Z created
- 2026-12-26T01:48Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-26T01:48Z doing→done — verify exit 0 @ c936dbc+11
