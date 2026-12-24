---
id: ho-7ggz4rm
title: Refuse or record a suite run narrowed by PYTEST_ADDOPTS
category: fixes
parent: ho-tk3yh0c
seq: 14
relates: [ho-skmgw1p]
verify: contains tests/test_verify_suite.py /def test_[a-z0-9_]*addopts/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f9-a-full-green-can-hide-a-failing-test
status: open
created: 2026-12-23T18:06Z
handoff: | # 2026-12-24T02:14Z claude (f2ede077-1ebe-481a-b054-b895568764e4)
  Next of the holes that let a run look finished when it is not. Not
  started; the
  body and postmortem F-section it links are the brief.
  
  The tree it starts from: sahjhan 0.29.1 is pinned, completing a lens
  runs its
  gates, and the Bash guard sees through `timeout`, `command`, `env -u`
  and the
  rest (`_RUNNERS` in `_sahjhan_bootstrap.py`). The courier for a suite
  run is
  `suite_courier.py`; the script is `verify_suite.py`.
  
  To put a test's run in the fix loop, use the `seeded_daemon` fixture and
  `tests/seeded_plugin.py`. `sahjhan event state_transition` no longer
  works.
  
  Use the repo's venv (`scripts/venv-run.sh`); a bare `python3` may be
  another
  project's.
  
  The tqdm transcripts expire around 2027-01-07.
---
`PYTEST_ADDOPTS="-k test_ok" verify_suite.py --record --scope full` prints
`PASS: suite green scope=full` in a repo whose other test fails (reproduced on
6fcd85e). `suite_green` keeps the plain command and the passed count, so the
ledger cannot tell it from a full run. `HOLTZ_PYTEST` is already refused for this
reason (`verify_suite.py:704`).

A target may need a deselect: tqdm's `test_process_map` cannot run in the
sandbox. Pytest config (`addopts` in the project's own files) is the project's
business and stays.

Open, the owner's call: refuse the variable and have recon record any deselect,
as ho-skmgw1p does for lint and the interpreter; or allow it and record the
deselected count and ids, so the gates and STATUS.md show them.

Done when a test sets `PYTEST_ADDOPTS` to skip a failing test and finds no plain
`scope=full` green.

## log
- 2026-12-23T18:06Z created
- 2026-12-24T02:14Z handoff by claude (f2ede077-1ebe-481a-b054-b895568764e4)
