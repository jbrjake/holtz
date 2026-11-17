---
id: ho-h6tj6ra
title: Rule on the __pycache__ tree-hash hazard
category: rulings
labels: [owner-call]
seq: 130
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w18--items-36--33-courier-triggers-and-the-suite-marker
status: done
created: 2026-10-20T19:35Z
verify: contains docs/meshwork/ho-h6tj6ra-rule-on-the-pycache-tree-hash-hazard.md /^- 2026-\d\d-\d\d owner ruled/
---
Recorded in W18: a project that does not ignore `__pycache__` changes its own
tree hash by running its suite. Pre-existing; not fixed.

Closes on a dated line the owner appends to this file.

- 2026-11-17 owner ruled: delegated, "they seem like decisions you can make, some of them?" (session `6c8e018e`). Decided by the session: a known residual, no change until an audited project hits it.

## log
- 2026-10-20T19:35Z created
- 2026-11-17T23:28Z open→done — verify exit 0 @ 9ba246d+23
