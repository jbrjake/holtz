---
id: ho-eyqqmc0
title: Make verify_suite's affected scope narrow
category: fixes
parent: ho-tk3yh0c
seq: 41
verify: "all(contains tests/test_verify_suite.py /def test_[a-z0-9_]*python_files/, contains tests/test_verify_suite.py /def test_[a-z0-9_]*worktree_graph/)"
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f8-the-affected-scope-never-narrows
status: open
created: 2026-12-23T18:06Z
handoff: | # 2026-12-24T20:26Z claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
  Not started. No ruling needed. Both causes are in
  `enforcement/scripts/verify_suite.py`.
  
  **Graph from a worktree.** `_load_graph(cwd)` opens
  `cwd/docs/holtz/impact-graph.json`.
  A fixer's worktree has none when the project does not track
  `docs/holtz`, so
  `select_affected` widens to the full suite every time.
  `_project_anchor(cwd)` in the
  same file already finds the audited checkout. `impact_graph.py` has the
  same fix
  (`_find_graph`); its test
  `test_cli_reads_the_audited_checkouts_graph_from_a_fixers_worktree` is
  the shape to
  copy. `suite_courier.py` calls `select_affected` too, outside the
  sandbox, so one
  change covers the run and the recorder, and they have to agree.
  
  **Test file names.** `_TEST_FILE_RE` hardcodes pytest's defaults. tqdm
  sets
  `python_files` to `tests_*.py`-style names, so a changed test file reads
  as source
  with no `tests` edge. Read the setting from the project's own config
  (`pyproject.toml`, `pytest.ini`, `tox.ini`, `setup.cfg`); do not run
  pytest to ask,
  because the courier runs this too.
  
  **Weigh first.** Once this narrows, an `affected` green can miss tests
  for code the
  run added after recon, because the graph is written on day one
  (ho-wj3a708). `full`
  is still demanded at `iteration_boundary`, so the miss is caught there,
  later. Every
  uncertainty must keep widening to full.
  
  **Measure it** on the tqdm transcripts: 0 of 228 affected runs narrowed
  in run 2.
  Say how many would.
  
  Both files are in `trusted-callers.toml`: run `bash
  scripts/hash-trusted-callers.sh`
  before any courier test. The courier refuses a script whose hash is off,
  and that
  reads like a broken recorder.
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
- 2026-12-24T20:22Z handoff by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T20:26Z handoff by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
