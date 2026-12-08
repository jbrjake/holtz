---
id: ho-t7ez9z9
title: Make the coverage gate's rounding agree with its summary line
category: fixes
seq: 120
discovered-from: ho-jb2pkyj
docs:
  - docs/superpowers/plans/2026-08-27-release-worklist.md#w28--items-12--16-readme-contradiction-then-the-changelog
verify: contains pyproject.toml /precision = 2/
status: done
created: 2026-11-17T23:28Z
---
From ho-jb2pkyj's decision (2026-11-17). pytest-cov fails the run only below
79.5% (`should_fail_under(total, 80, precision=0)`) while its summary line
compares the raw number, so it can print FAIL over an exit 0. Set
`[tool.coverage.report] precision = 2` so both read 80.00%. Check first that
the post-commit coverage badge and `scripts/pre-release-check.sh` still read
the total they expect.

## log
- 2026-11-17T23:28Z created
- 2026-11-17T23:37Z open→doing — claimed by claude (6c8e018e-40c8-49dd-bb34-6b7fd76d83b9)
- 2026-11-17T23:43Z doing→done — verify exit 0 @ 2d4c23f+1
