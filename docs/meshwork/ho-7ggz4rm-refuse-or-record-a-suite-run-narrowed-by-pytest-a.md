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
status: blocked
created: 2026-12-23T18:06Z
blocked-reason: a question for the director
director-question: "PYTEST_ADDOPTS can narrow a suite run so that a failing test goes unseen and the run still records as a full green. Refuse the variable and have recon record any deselect, as it does for the lint command and the interpreter? Or allow it and record how many tests were deselected and which?"
handoff: | # 2026-12-24T15:20Z claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
  Not started; the body and the postmortem section it links are the brief.
  The
  courier for a suite run is `suite_courier.py`; the script is
  `verify_suite.py`.
  
  To put a test's run in the fix loop, use the `seeded_daemon` fixture and
  `tests/seeded_plugin.py`. sahjhan 0.29.2 holds a run to the config it
  was made
  under.
  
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
- 2026-12-24T15:20Z handoff by claude (35c7172b-0ecd-4a5e-abcc-67544e0f2ea5)
- 2026-12-24T18:04Z open→blocked — a question for the director: PYTEST_ADDOPTS can narrow a suite run so that a failing test goes unseen and the run still records as a full green. Refuse the variable and have recon record any deselect, as it does for the lint command and the interpreter? Or allow it and record how many tests were deselected and which?
