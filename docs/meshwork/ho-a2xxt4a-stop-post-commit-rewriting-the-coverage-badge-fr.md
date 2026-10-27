---
id: ho-a2xxt4a
title: Stop post-commit rewriting the coverage badge from a .coverage database older than the tree
status: open
category: fixes
verify: contains tests/test_commit_msg_hook.py /def test_.*coverage_badge/
docs:
  - CLAUDE.md#standing-traps
seq: 36
created: 2026-10-27T23:21Z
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
