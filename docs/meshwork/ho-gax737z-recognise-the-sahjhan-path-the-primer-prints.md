---
id: ho-gax737z
title: Recognise the sahjhan path the primer prints
category: fixes
parent: ho-zbavnmz
seq: 26
verify: contains tests/test_tdd_courier.py /def test_[a-z0-9_]*platform_binary_name/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f22-the-primer-prints-a-command-the-tdd-courier-ignores
status: open
created: 2026-12-23T18:06Z
---
The primer prints `…/bin/sahjhan-aarch64-apple-darwin`.
`_extract_sahjhan_subcmd` returns `None` for that name, so a
`test_failed_before_fix` typed with it is recorded and yields no `tdd_evidence`,
and the fixer's next edit is refused. Check what else keys on the same function.

Done when the event typed with each vendored binary name yields evidence.

## log
- 2026-12-23T18:06Z created
