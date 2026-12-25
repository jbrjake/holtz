---
id: ho-mhjja4c
title: Stop the script guard reading a redirect or a set variable as a script
category: fixes
parent: ho-zbavnmz
seq: 62
verify: contains tests/test_bootstrap_read_guard.py /def test_[a-z0-9_]*redirect_is_not_a_script/
docs:
  - docs/superpowers/plans/2026-12-23-tqdm-run-2-postmortem.md#f24-the-script-guard-reads-a-redirect-as-a-script
status: done
created: 2026-12-23T18:06Z
---
`_script_path_from_command("/usr/bin/python3 --version 2>&1")` returns `2>&1`, and
`python3 -V 2>/dev/null` returns `2>/dev/null`. `P=…/findings.py; python3 $P` is
refused although the assignment is on the same line and `resolve_indirection`
already resolves that shape for writes.

Done when the named test passes, along with one for the same-line variable.
Differential-test the parser before and after.

## log
- 2026-12-23T18:06Z created
- 2026-12-25T06:02Z open→doing — claimed by claude (cab6a435-0819-4f94-abd6-012c3cb511f6)
- 2026-12-25T06:02Z doing→done — verify exit 0 @ b70e3f8+6
