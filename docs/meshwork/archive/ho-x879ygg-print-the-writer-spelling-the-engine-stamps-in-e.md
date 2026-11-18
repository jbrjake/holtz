---
id: ho-x879ygg
title: Print the writer spelling the engine stamps in ENFORCEMENT-CONTRACT.md
category: fixes
seq: 124
discovered-from: ho-8pgmnbn
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w28--items-12--16-readme-contradiction-then-the-changelog
verify: lacks docs/ENFORCEMENT-CONTRACT.md /hook:enforcement\/hooks\//
status: done
created: 2026-11-17T23:28Z
---
From ho-8pgmnbn's decision (2026-11-17): no new lint. `events.toml` declares
producers as `hook:enforcement/hooks/<x>.py` (H2 checks that path against the
filesystem) and `engine:emits:<t>`, while the engine stamps
`hook:hooks/<x>.py` and `engine:emit:<t>`. The generated contract prints the
declared spelling, which matches no ledger row. Make it print the stamped
one, derived the way the daemon keys the manifest (the config-dir prefix
stripped), with `scripts/enforcement_contract.py --write` in the same commit.

## log
- 2026-11-17T23:28Z created
- 2026-11-18T00:33Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-18T00:40Z doing→done — verify exit 0 @ be29b93+1
