---
id: ho-eyqqmc0
title: Make verify_suite's affected scope narrow
category: fixes
parent: ho-ws1mcvk
seq: 41
verify: "all(contains tests/test_verify_suite.py /def test_[a-z0-9_]*python_files/, contains tests/test_verify_suite.py /def test_[a-z0-9_]*worktree_graph/)"
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f8-the-affected-scope-never-narrows
status: open
created: 2026-12-23T18:06Z
---
0 of 228 affected runs narrowed in tqdm run 2. Two causes:

- `_TEST_FILE_RE` (`verify_suite.py:177`) hardcodes pytest's default names. Read
  the project's `python_files`.
- `GRAPH_PATH` is relative to the cwd, and a fixer's worktree has no
  `docs/holtz/`. Find the graph where the audit lives, as the ledger is found.

The graph was last written on day one, so an affected green can miss tests for
code the run added. Weigh that before relying on it.

Done when both named tests pass: a changed `tests_x.py` selects itself under a
matching `python_files`, and a run from a worktree reads the project's graph.

## log
- 2026-12-23T18:06Z created
