---
id: ho-7ggz4rm
title: Refuse or record a suite run narrowed by PYTEST_ADDOPTS
category: fixes
parent: ho-ws1mcvk
seq: 14
relates: [ho-skmgw1p]
verify: contains tests/test_verify_suite.py /def test_[a-z0-9_]*addopts/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f9-a-full-green-can-hide-a-failing-test
status: open
created: 2026-12-23T18:06Z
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
