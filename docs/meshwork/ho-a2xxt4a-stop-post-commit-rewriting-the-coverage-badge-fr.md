---
id: ho-a2xxt4a
title: Stop post-commit rewriting the coverage badge from a .coverage database older than the tree
status: doing
category: fixes
verify: contains tests/test_commit_msg_hook.py /def test_.*coverage_badge/
docs:
  - CLAUDE.md#standing-traps
seq: 36
created: 2026-10-27T23:21Z
claimed-by: claude (5d9e7fa6-7a3e-4163-a747-c8adfa47b414)
handoff: |
  Started 2026-10-27 and claimed. No code or tests written yet; the tree
  is clean.
  
  **Proven.** `.coverage` is dated 2026-10-20 17:23. Today's four `fix:`
  commits moved the badge 90 → 89 → 88 → 89 → 85, with no coverage
  run.
  `coverage json -q -o -` (coverage 7.15.0 in .venv) prints the report's
  own
  population, `[tool.coverage.report] include` applied. Today 2 of its 49
  files
  are newer than `.coverage`: `enforcement/hooks/_sahjhan_bootstrap.py`
  and
  `post_tool_hook.py`.
  
  **Design (not yet built).** In `git-hooks/post-commit`'s coverage block,
  move
  the badge only when no file in `coverage json`'s `files` is newer than
  `.coverage`. Leave the TOTAL extraction (`coverage report | grep
  '^TOTAL' |
  awk int($NF)`) alone; its rounding is ruling ho-jb2pkyj's. The hook runs
  under
  `set -euo pipefail`, so a `X=$(… | …)` that can fail needs `||
  true`.
  
  **Test shape.** In tests/test_commit_msg_hook.py (the verify wants
  `def test_.*coverage_badge`):
  - a tmp repo from `_setup_git_repo`, a README with both badges, and
  `.venv/bin/python` symlinked to `sys.executable`, because the hook uses
  `.venv/bin/python` when it exists and system python3 has no coverage;
  - a real `.coverage` from `python -m coverage run` on a two-function
  module;
  - `os.utime` to order the mtimes;
  - a fresh database moves the badge, and a source file newer than it
  leaves
  the badge alone. RED first.
  
  **Trap to clear before writing it.** `git-hooks/pre-commit` runs pytest
  with
  git's hook environment exported (GIT_DIR, GIT_INDEX_FILE; memory
  git-hook-env-leaks-into-test-subprocesses), and it does not scrub it.
  This
  test's commit fires the tmp repo's post-commit, which runs `git add
  README.md`
  and `git commit --amend`. With a leaked GIT_INDEX_FILE those touch
  holtz's
  own index. Pass `scrubbed_env()` (tests/git_env.py) to every git call
  the
  test makes, including the commit. Check whether the existing helpers
  here
  (`_make_commit`, unscrubbed) are already exposed.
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
