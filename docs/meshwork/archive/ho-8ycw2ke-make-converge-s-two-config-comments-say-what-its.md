---
id: ho-8ycw2ke
title: Make converge's two config comments say what its gates check
category: fixes
discovered-from: ho-xegeyr9
seq: 6
docs:
  - docs/design/convergence-speed-status.md#tier-0
verify: "all(lacks enforcement/transitions.toml /the MEDIUM budget must be spent/, lacks enforcement/protocol.toml /The fourth is a .file_exists/)"
status: done
created: 2026-12-07T15:44Z
parent: ho-0mp00zf
---
Two comments describe `converge` conjuncts the gate list does not carry.

- `enforcement/transitions.toml:590-593`: "D5 keeps the 50% cap
  load-bearing: the MEDIUM budget must be spent … Same query as
  `pattern_done`'s escape, same spelling for "spent"." `ca29f69` (W05 / item
  2, D-a) dropped `medium_deferral_budget` from `converge`; the gate list
  below the comment has no budget conjunct.
- `enforcement/protocol.toml:502-505`: "The fourth is a `file_exists` gate on
  the transition, and the MEDIUM budget is `medium_deferral_budget` with
  `expect = "false"`". D-b replaced the `file_exists` with
  `deferral_record_complete` (its own comment, `protocol.toml:90-114`, says
  so), and D-a removed the budget.

Comment-only; no predicate changes. Check whether `scripts/enforcement_contract.py
--check` still passes after the edit, and regenerate it with `--write` in the
same commit if it does not.

## log
- 2026-12-07T15:44Z created
- 2026-12-07T18:48Z open→doing — claimed by claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)
- 2026-12-07T18:49Z doing→done — verify exit 0 @ 180b108+1

## comments
- 2026-12-07T18:49Z [claude (5fbf7242-c9d0-4166-b748-dfb35dfc9a19)] Done in 180b108 (v0.170.45), comment lines only. Also fixed a third clause in the same protocol.toml block that the filing did not list: 'built as written … under D5's constraint that converging still requires the MEDIUM budget spent'. enforcement_contract --check stayed current; no regeneration. Full suite and CI not run.
