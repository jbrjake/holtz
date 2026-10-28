---
id: ho-a2xxt4a
title: Stop post-commit rewriting the coverage badge from a .coverage database older than the tree
status: done
category: fixes
verify: contains tests/test_commit_msg_hook.py /def test_.*coverage_badge/
docs:
  - CLAUDE.md#standing-traps
seq: 36
created: 2026-10-27T23:21Z
relates: [ho-jb2pkyj]
---

`git-hooks/post-commit` rewrites README's coverage badge on every commit from
whatever `.coverage` database is on disk: `coverage report | grep '^TOTAL'`.
It never checks that the database measured the tree being committed.
coverage.py maps a stale run's line numbers onto the current source, so every
statement added since then counts as missed.

Observed on 2026-10-27. `.coverage` was dated 2026-10-20 17:23, the
v0.170.16 release run. Two `fix:` commits that each added tested code moved
the badge 90% → 89% (f3564c6) and 89% → 88% (c50d908). Neither commit ran
coverage. `coverage report` on the first showed `post_tool_hook.py` at 57%,
measured against lines that had shifted.

So the badge claims a measurement nobody took, and it drifts down with every
source edit until the next `--cov` run. The badge is a gated derived number
(CLAUDE.md, "Standing traps").

Shape: a post-commit test in `tests/test_commit_msg_hook.py`. A `.coverage`
older than the committed source leaves the badge alone, and a fresh one still
updates it. Run it RED first. The test badge half of the hook is not part of
this: it collects from the committed tree.

## log
- 2026-10-27T23:21Z created
- 2026-10-27T23:51Z open→doing — claimed by claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)
- 2026-10-27T23:52Z handoff by claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)
- 2026-10-28T17:17Z doing→done — verify exit 0 @ 01b7511+1

## comments
- 2026-10-28T17:17Z [claude (cd1d3326-43d1-4d8b-a276-33c92bd6d6ba)] Fixed in 01b7511. post-commit moves the coverage badge only when no tracked .py file in the report's population ([tool.coverage.report] include via coverage's config; every tracked .py when unset) is newer than .coverage. The population comes from git ls-files rather than coverage json's measured files, the handoff's design, because a file added after the run is absent from the database and its report. Five tests in TestCoverageBadge, RED first, four one-line mutations each failing the predicted tests. Observed live on its own commit: 'coverage badge unchanged: .coverage is older than 2 source file(s), enforcement/hooks/_sahjhan_bootstrap.py first'. README's coverage badge still reads 85%, unmeasured, until the next --cov run.
