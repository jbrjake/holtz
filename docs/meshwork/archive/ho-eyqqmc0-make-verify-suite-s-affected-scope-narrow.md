---
id: ho-eyqqmc0
title: Make verify_suite's affected scope narrow
category: fixes
parent: ho-tk3yh0c
seq: 41
verify: "all(contains tests/test_verify_suite.py /def test_[a-z0-9_]*python_files/, contains tests/test_verify_suite.py /def test_[a-z0-9_]*worktree_graph/)"
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f8-the-affected-scope-never-narrows
status: done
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
- 2026-12-24T20:22Z handoff by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-24T20:26Z handoff by claude (b6c1a3ae-7068-40cb-907b-8122f61ae3a5)
- 2026-12-25T00:47Z open→doing — claimed by claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)
- 2026-12-25T00:49Z doing→done — verify exit 0 @ ef42d04+6

## comments
- 2026-12-25T00:49Z [claude (0f64638f-0bdf-4348-a3e9-916e5c1f43be)] Measured on tqdm run 2 by replaying its recorded greens through `select_affected`: 208 asked for `affected` and have both commits on record; 0 narrowed with the old code and 76 with the new, most to between 1 and 8 of 23 test files. The replay counts committed changes only and uses the graph as it stands now.
  
  Both causes were real and each alone was enough: tqdm's `python_files` is `["tests_*.py", "tests_*.ipynb"]`, and a fixer's worktree has no graph.
  
  What still widens the other 132: `.meta/.readme.rst` 64, `README.rst` 36, `tqdm/contrib/discord.py` 21, `tqdm/contrib/telegram.py` 4, `pyproject.toml` 4, `tqdm/autonotebook.py` 3. None has a `tests` edge. The first two are prose and are a question for the owner; the .py files are ho-wj3a708's.
  
  A pattern that names no tests (`*.py`, `tests/*.py`, `t*.py`) is ignored, because a source file that selected itself would run nothing and leave its covering tests out of the green.
  
  Weighed, as the handoff asked: an `affected` green can still miss a test for code added after recon, if that test is older than the last full green and has no edge. `iteration_boundary` takes `full` only, so the miss lasts at most until the next one.
